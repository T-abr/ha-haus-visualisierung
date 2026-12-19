"""Wartungsplaner: wiederkehrende Aufgaben (Filter, Rauchmelder, Kaminkehrer …) und wann sie erledigt wurden.

Die Aufgaben selbst (Titel, Intervall, Startdatum) stehen im Layout und werden in den Einstellungen gepflegt.
Wann eine Aufgabe zuletzt erledigt wurde, liegt getrennt davon in `.storage/haus_visualisierung.wartung`:
„Erledigt“ darf jeder Benutzer drücken, und ein offener Entwurf in den Einstellungen überschreibt es nicht.
Im selben Speicher stehen Batteriewechsel je Gerät (Schlüssel `batt:<entity_id>`), quittiert auf der Batterieseite.

Betriebsstunden: Eine Aufgabe ist nach Zeit (`mode` „zeit“), nach Betriebsstunden („stunden“) oder nach beidem fällig,
je nachdem, was zuerst eintritt („beides“). Die Stunden liefert ein vorhandener Stundenzähler (`sensor`, zählt immer
weiter); „Erledigt“ merkt sich den Zählerstand (`hours`), bis dahin gilt der Stand aus den Einstellungen (`since_hours`).
Der Filter der Lüftung CW300 ist eine feste Aufgabe (Schlüssel `cw300`, Schalter `maintenance.cw300`): Laufzeit und
Intervall zählt die Lüftung selbst, „Erledigt“ setzt dort die Filterlaufzeit zurück (websocket.py).
"""

from __future__ import annotations

import calendar
import copy
from collections.abc import Callable
from datetime import date, timedelta
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store

from .const import DOMAIN

STORAGE_KEY = f"{DOMAIN}.wartung"
STORAGE_VERSION = 1
UNITS = ("tage", "wochen", "monate", "jahre")
HISTORY = 10  # so viele Erledigt-Einträge je Aufgabe aufheben
BATT = "batt:"  # Schlüssel-Präfix für Batteriewechsel je Gerät (keine Aufgabe im Layout)
MODES = ("zeit", "stunden", "beides")
CW300 = "cw300"  # feste Aufgabe: Filter der Lüftung CW300 (keine Aufgabe im Layout)


def parse_date(raw: Any) -> date | None:
    try:
        return date.fromisoformat(str(raw)[:10]) if raw else None
    except ValueError:
        return None


def add_interval(d: date, n: int, unit: str) -> date:
    """Datum plus Intervall; Monate und Jahre bleiben am selben Tag (31. → Monatsende)."""
    if unit == "tage":
        return d + timedelta(days=n)
    if unit == "wochen":
        return d + timedelta(weeks=n)
    months = d.month - 1 + n * (12 if unit == "jahre" else 1)
    y, m = d.year + months // 12, months % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def last_done(task: dict, state: dict) -> date | None:
    """Zuletzt erledigt: das spätere von „Erledigt“ und dem Datum aus den Einstellungen."""
    dates = [d for d in (parse_date((state.get(task.get("id")) or {}).get("last")), parse_date(task.get("since"))) if d]
    return max(dates) if dates else None


def due_info(task: dict, state: dict, today: date) -> tuple[date | None, int | None]:
    """(fällig am, Tage bis dahin). Noch nie erledigt und ohne Startdatum: (None, None) – gilt als fällig."""
    last = last_done(task, state)
    if last is None:
        return None, None
    due = add_interval(last, int(task.get("interval") or 1), task.get("unit") or "monate")
    return due, (due - today).days


def counter(get, eid: str | None) -> float | None:
    """Zählerstand eines Stundenzählers; None ohne Sensor oder ohne gültigen Wert."""
    st = get(eid) if eid else None
    try:
        return float(st.state) if st is not None else None
    except (TypeError, ValueError):
        return None


def hours_base(task: dict, state: dict) -> float | None:
    """Zählerstand beim letzten Erledigt: aus „Erledigt“, außer das Datum in den Einstellungen ist später."""
    s = state.get(task.get("id")) or {}
    done_h, set_h = s.get("hours"), task.get("since_hours")
    done_d, since_d = parse_date(s.get("last")), parse_date(task.get("since"))
    if isinstance(done_h, (int, float)) and (set_h is None or (done_d and (since_d is None or done_d >= since_d))):
        return float(done_h)
    return float(set_h) if isinstance(set_h, (int, float)) else None


def hours_info(task: dict, state: dict, now_h: float | None) -> tuple[float | None, float | None]:
    """(gelaufen seit dem letzten Erledigt, Rest bis fällig) in Stunden; (None, None) ohne Zählerstand."""
    base = hours_base(task, state)
    if now_h is None or base is None:
        return None, None
    used = now_h - base if now_h >= base else now_h  # Zähler zurückgesetzt: zählt wieder ab 0
    return used, float(task.get("hours") or 0) - used


def task_due(task: dict, state: dict, today: date, get) -> tuple[bool, str]:
    """(fällig?, Text für die Meldung) nach Zeit, Betriebsstunden oder beidem (was zuerst eintritt)."""
    mode = task.get("mode") or "zeit"
    texts: list[str] = []
    if mode in ("zeit", "beides"):
        _due, days = due_info(task, state, today)
        if days is None or days <= 0:
            texts.append(due_text(days))
    if mode in ("stunden", "beides") and task.get("sensor"):
        now_h = counter(get, task["sensor"])
        used, rest = hours_info(task, state, now_h)
        if now_h is not None and used is None:
            texts.append("noch nie erledigt")
        elif rest is not None and rest <= 0:
            texts.append(f"{used:.0f} h gelaufen (alle {float(task.get('hours') or 0):.0f} h)")
    return bool(texts), " · ".join(dict.fromkeys(texts))


def due_text(days: int | None) -> str:
    if days is None:
        return "noch nie erledigt"
    if days == 0:
        return "heute fällig"
    n = -days
    return f"seit {n} {'Tag' if n == 1 else 'Tagen'} fällig"


class MaintenanceBook:
    """Hält {Aufgaben-ID: {last, by, history}} und benachrichtigt Panels und Alarmmanager."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[dict] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.data: dict[str, dict] = {}
        self._listeners: set[Callable[[dict], None]] = set()

    async def async_load(self) -> None:
        raw = await self._store.async_load() or {}
        self.data = {k: v for k, v in (raw.get("tasks") or {}).items() if isinstance(k, str) and isinstance(v, dict)}

    def snapshot(self) -> dict:
        return copy.deepcopy(self.data)

    @callback
    def _changed(self) -> None:
        self._store.async_delay_save(lambda: {"tasks": self.data}, 1)
        snap = self.snapshot()
        for cb in list(self._listeners):
            cb(snap)

    @callback
    def async_add_listener(self, cb: Callable[[dict], None]) -> Callable[[], None]:
        self._listeners.add(cb)

        @callback
        def _remove() -> None:
            self._listeners.discard(cb)

        return _remove

    @callback
    def done(self, task_id: str, day: date, user: str | None, hours: float | None = None) -> None:
        """Erledigt; `hours` = Zählerstand dabei (Betriebsstunden) bzw. Filterlaufzeit davor (CW300, für Rückgängig)."""
        entry = self.data.setdefault(task_id, {"history": []})
        hist = [h for h in entry.get("history", []) if isinstance(h, dict)]
        item: dict[str, Any] = {"date": day.isoformat(), "by": user}
        if hours is not None:
            item["hours"] = round(float(hours), 2)
        hist.append(item)
        hist.sort(key=lambda h: str(h.get("date")))
        entry["history"] = hist[-HISTORY:]
        self._last(entry)
        self._changed()

    @staticmethod
    def _last(entry: dict) -> None:
        last = entry["history"][-1]
        entry["last"], entry["by"] = last["date"], last.get("by")
        if "hours" in last:
            entry["hours"] = last["hours"]
        else:
            entry.pop("hours", None)

    @callback
    def undo(self, task_id: str) -> bool:
        """Letztes „Erledigt“ zurücknehmen (z. B. versehentlich getippt)."""
        entry = self.data.get(task_id)
        if not entry or not entry.get("history"):
            return False
        entry["history"] = entry["history"][:-1]
        if entry["history"]:
            self._last(entry)
        else:
            del self.data[task_id]
        self._changed()
        return True

    @callback
    def replace(self, data: dict) -> None:
        """Ganzen Stand ersetzen (Wiederherstellen einer Sicherung)."""
        self.data = copy.deepcopy(data)
        self._changed()

    @callback
    def prune(self, ids: set[str]) -> None:
        """Einträge gelöschter Aufgaben verwerfen (Batteriewechsel, CW300-Filter und Teile der Saugroboter bleiben)."""
        gone = [k for k in self.data if k not in ids and k != CW300 and not k.startswith((BATT, "sauger:"))]
        for k in gone:
            del self.data[k]
        if gone:
            self._changed()
