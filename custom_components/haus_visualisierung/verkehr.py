"""Verkehr: Fahrzeit von zuhause zu festen Zielen (z. B. Arbeit) über Waze (Einstellungen → Alltag → Verkehr).

Gefragt wird dieselbe Aktion wie beim Heimkommen (``waze_travel_time.get_travel_times``, kostenlos, mit
Live-Verkehr; Region, Fahrzeug und Mautstraßen aus dem Eintrag der Waze-Integration). Je Ziel zwei Werte:
- jetzt (``realtime``: mit aktuellen Staus), höchstens alle ``every`` Minuten und nur im eingestellten Zeitfenster;
- üblich (ohne Live-Verkehr, also die Fahrzeit, die Waze zu dieser Zeit sonst erwartet), höchstens stündlich.
Aus beiden kommt die Stufe ``ok`` / ``zaeh`` / ``stau``; das Panel zeigt nur an (Karte „Verkehr“, Schoner).
Außerhalb des Zeitfensters bleibt die letzte Antwort stehen; ``refresh()`` (Knopf an der Karte) fragt sofort.

Die Werte laufen über den Schnappschuss des Alarmmanagers (``verkehr``) zu Panel, Schoner und später den Displays.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import time
from collections.abc import Callable
from datetime import datetime
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util

from .heimkommen import MAX_ETA_MIN, ROUTE_TIMEOUT_S, WAZE, waze_args
from .takt import takt

if TYPE_CHECKING:
    from .alerts import AlertMonitor

_LOGGER = logging.getLogger(__name__)

USUAL_EVERY_S = 60 * 60   # übliche Fahrzeit ändert sich langsam: höchstens stündlich fragen
REFRESH_GAP_S = 60        # Knopf „Aktualisieren“ höchstens einmal je Minute
ZAEH = (5, 1.15)          # ab 5 min und 15 % länger als üblich: zäh
STAU = (10, 1.4)          # ab 10 min und 40 % länger: Stau


def _minutes(hhmm: str) -> int | None:
    try:
        h, m = (int(x) for x in str(hhmm).split(":", 1))
    except (TypeError, ValueError):
        return None
    return h * 60 + m if 0 <= h < 24 and 0 <= m < 60 else None


def in_window(cfg: dict, now: datetime) -> bool:
    """Liegt ``now`` im Zeitfenster (von/bis, über Mitternacht möglich; ohne Zeiten immer) und am richtigen Tag?"""
    if cfg.get("tage") == "werktags" and now.weekday() >= 5:
        return False
    von, bis = _minutes(cfg.get("von") or ""), _minutes(cfg.get("bis") or "")
    if von is None or bis is None or von == bis:
        return True
    t = now.hour * 60 + now.minute
    return von <= t < bis if von < bis else t >= von or t < bis


def level(minutes: float | None, usual: float | None) -> str:
    """Stufe gegen die übliche Fahrzeit: ``ok``, ``zaeh`` oder ``stau`` (ohne übliche Zeit ``ok``)."""
    if minutes is None or not usual:
        return "ok"
    extra, ratio = minutes - usual, minutes / usual
    if extra >= STAU[0] and ratio >= STAU[1]:
        return "stau"
    if extra >= ZAEH[0] and ratio >= ZAEH[1]:
        return "zaeh"
    return "ok"


class Verkehr:
    """Fragt Waze nach den Fahrzeiten zu den Zielen und hält die letzte Antwort je Ziel."""

    def __init__(self, hass: HomeAssistant, monitor: AlertMonitor) -> None:
        self.hass = hass
        self.monitor = monitor
        self._unsub: Callable[[], None] | None = None
        self._res: dict[str, dict[str, Any]] = {}  # Ziel → {min, km, route, at, usual, usual_at, ask, busy}
        self._refresh_at = 0.0
        self._win: bool | None = None  # Zeitfenster beim letzten Schlag (Wechsel → Anzeige auffrischen)

    @property
    def cfg(self) -> dict:
        return self.monitor.layout.get("verkehr", {})

    def ziele(self) -> list[dict]:
        return [z for z in self.cfg.get("ziele") or [] if isinstance(z, dict) and z.get("ziel")]

    def waze_ok(self) -> bool:
        return self.hass.services.has_service(WAZE, "get_travel_times")

    # ---------- Lebenszyklus ----------
    @callback
    def async_start(self) -> None:
        self._unsub = takt(self.hass).anmelden(self._tick, alle=2)

    @callback
    def async_stop(self) -> None:
        if self._unsub:
            with contextlib.suppress(Exception):
                self._unsub()
            self._unsub = None

    # ---------- Abfragen ----------
    @callback
    def _tick(self, _now: Any = None, force: bool = False) -> None:
        cfg = self.cfg
        if not cfg.get("enabled") or not self.waze_ok():
            return
        now = time.time()
        wanted = {z["ziel"] for z in self.ziele()}
        for key in [k for k in self._res if k not in wanted]:
            del self._res[key]  # Ziel entfernt
        win = in_window(cfg, dt_util.now())
        if win != self._win:
            changed, self._win = self._win is not None, win
            if changed:
                self.monitor.book._notify()  # Schoner zeigt die Fahrzeiten nur im Zeitfenster
        if not force and not win:
            return
        every = max(5, int(cfg.get("every") or 10)) * 60
        for key in wanted:
            r = self._res.setdefault(key, {})
            if r.get("busy") or (not force and now - r.get("ask", 0) < every - 30):
                continue
            r.update({"busy": True, "ask": now})
            self.hass.async_create_task(self._fetch(key, r))

    @callback
    def refresh(self) -> bool:
        """Sofort fragen (Knopf an der Karte), auch außerhalb des Zeitfensters; höchstens einmal je Minute."""
        now = time.time()
        if not self.cfg.get("enabled") or not self.waze_ok() or now - self._refresh_at < REFRESH_GAP_S:
            return False
        self._refresh_at = now
        self._tick(force=True)
        return True

    async def _ask(self, dest: str, realtime: bool) -> dict | None:
        """Schnellste Route von zuhause zum Ziel: {min, km, route} oder None."""
        args = {**waze_args(self.hass), "realtime": realtime}
        data = {"origin": "zone.home", "destination": dest, **args}
        try:
            async with asyncio.timeout(ROUTE_TIMEOUT_S):
                res = await self.hass.services.async_call(WAZE, "get_travel_times", data, blocking=True,
                                                          return_response=True)
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Verkehr: Waze-Abfrage nach %s fehlgeschlagen: %s", dest, err)
            return None
        routes = [x for x in (res or {}).get("routes") or [] if isinstance(x, dict) and x.get("duration") is not None]
        if not routes:
            return None
        best = min(routes, key=lambda x: float(x["duration"]))
        minutes = float(best["duration"])
        if not 0 < minutes <= MAX_ETA_MIN * 2:
            return None
        return {"min": minutes, "km": float(best.get("distance") or 0) or None, "route": str(best.get("name") or "")[:60]}

    async def _fetch(self, dest: str, r: dict) -> None:
        now_r = await self._ask(dest, True)
        usual = None
        if now_r is not None and time.time() - r.get("usual_at", 0) >= USUAL_EVERY_S:
            usual = await self._ask(dest, False)
        r["busy"] = False
        if self._res.get(dest) is not r:
            return  # Ziel inzwischen entfernt
        now = time.time()
        if now_r is not None:
            r.update(now_r, at=now)
        if usual is not None:
            r.update({"usual": usual["min"], "usual_at": now})
        if now_r is not None:
            self.monitor.book._notify()

    # ---------- Ausgabe ----------
    def snapshot(self) -> dict:
        """Für Panel und Schoner: {fenster, ziele: [{name, ziel, min, usual, km, route, at, lvl}]}; leer, wenn aus."""
        cfg = self.cfg
        if not cfg.get("enabled"):
            return {}
        out = []
        for z in self.ziele():
            r = self._res.get(z["ziel"]) or {}
            st = self.hass.states.get(z["ziel"]) if "." in z["ziel"] else None
            name = z.get("name") or (st.name if st else "") or z["ziel"]
            item: dict[str, Any] = {"name": name, "ziel": z["ziel"]}
            if "min" in r:
                usual = r.get("usual")
                item.update({"min": round(r["min"]), "usual": round(usual) if usual else None, "km": r.get("km"),
                             "route": r.get("route") or "", "at": round(r["at"]), "lvl": level(r["min"], usual)})
            out.append(item)
        return {"fenster": in_window(cfg, dt_util.now()), "waze": self.waze_ok(), "ziele": out}
