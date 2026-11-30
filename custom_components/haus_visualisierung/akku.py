"""Akku-Schonladen für Wandpanels mit Akku (iPad, Tablet …): lädt nur zwischen zwei Schwellen statt dauernd.

Je verbundenem Gerät (clients.py, Vorgabe `cfg.akku`) stehen ein Akku-Sensor (meist der der HA Companion App,
`sensor.<gerät>_battery_level`; Safari meldet keinen Akkustand) und eine schaltbare Steckdose (`switch.*`), an der das
Netzteil hängt. Unter der Einschaltschwelle (Vorgabe 20 %) wird die Steckdose eingeschaltet, ab der Ausschaltschwelle
(Vorgabe 80 %) ausgeschaltet; dazwischen bleibt sie, wie sie ist (auch von Hand geschaltet).

Sicherheit: Ist der Akku-Sensor nicht verfügbar (App aus, kein WLAN) oder der Akku unter 10 %, wird eingeschaltet,
damit das Panel nie leerläuft.

Warnung „lädt nicht“ (in alerts.py eingehängt): Steckdose seit 30 Minuten an, Akku unter der Ausschaltschwelle und das
Gerät lädt trotzdem nicht. „Lädt“ kommt aus dem Ladezustand-Sensor der Companion App (`…_battery_state`: Charging/Full),
ohne ihn daraus, dass der Akkustand seit dem Einschalten gestiegen ist.

Die Steuerung läuft im Backend, also auch, wenn am Panel kein Browser offen ist.
"""

from __future__ import annotations

import contextlib
import re
import time
from collections.abc import Callable
from datetime import timedelta
from typing import Any

from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import Event, HomeAssistant, State, callback
from homeassistant.helpers.event import async_track_time_interval

from .const import DOMAIN

SAFE_MIN = 10          # darunter immer laden
DEFAULT_ON = 20
DEFAULT_OFF = 80
NO_CHARGE_MIN = 30     # Minuten „Steckdose an, lädt nicht“ bis zur Warnung
CMD_PAUSE = 60         # Sekunden zwischen zwei Schaltbefehlen an dieselbe Steckdose
def _now() -> float:
    return time.time()


UNAV = ("unavailable", "unknown", "none", "")
CHARGING = ("charging", "full", "lädt", "voll", "laden")


def sanitize_akku(raw: Any) -> dict:
    """Vorgabe `cfg.akku` eines Geräts: Sensor, Steckdose, Schwellen (on < off, ganze Prozent)."""
    raw = raw if isinstance(raw, dict) else {}
    out: dict[str, Any] = {}
    for key, dom in (("sensor", ("sensor",)), ("switch", ("switch", "input_boolean"))):
        v = raw.get(key)
        if isinstance(v, str) and re.match(r"^[a-z_]+\.[a-z0-9_]+$", v.strip()) and v.strip().split(".")[0] in dom:
            out[key] = v.strip()
    if not out.get("sensor") or not out.get("switch"):
        return {}
    on, off = raw.get("on"), raw.get("off")
    on = int(on) if isinstance(on, (int, float)) and not isinstance(on, bool) else DEFAULT_ON
    off = int(off) if isinstance(off, (int, float)) and not isinstance(off, bool) else DEFAULT_OFF
    on = max(SAFE_MIN, min(90, on))
    off = max(on + 5, min(100, off))
    out.update(on=on, off=off)
    return out


def level_of(st: State | None) -> float | None:
    if st is None or str(st.state).lower() in UNAV:
        return None
    try:
        return float(st.state)
    except (TypeError, ValueError):
        return None


def state_sensor(level_eid: str) -> str:
    """Ladezustand-Sensor der Companion App zum Akkustand-Sensor (sensor.x_battery_level → sensor.x_battery_state)."""
    return level_eid[: -len("_level")] + "_state" if level_eid.endswith("_battery_level") else ""


def charging_of(st: State | None) -> bool | None:
    if st is None or str(st.state).lower() in UNAV:
        return None
    return str(st.state).lower() in CHARGING


def want(level: float | None, on: int, off: int) -> str | None:
    """Soll-Zustand der Steckdose: "on", "off" oder None (dazwischen: so lassen)."""
    if level is None or level < SAFE_MIN or level <= on:
        return "on"
    if level >= off:
        return "off"
    return None


class AkkuLader:
    """Schaltet die Ladesteckdosen der Geräte und liefert die Warnungen „lädt nicht“."""

    def __init__(self, hass: HomeAssistant, changed: Callable[[], None]) -> None:
        self.hass = hass
        self._changed = changed
        self._unsubs: list[Callable[[], None]] = []
        self._watch: set[str] = set()
        self._last_cmd: dict[str, float] = {}
        self._ref: dict[str, tuple[float, float | None]] = {}  # Gerät → (an seit, Akkustand beim Einschalten)
        self._alerts: list[tuple[str, str, str, str]] = []
        self._started = _now()

    def _book(self):
        return self.hass.data.get(DOMAIN, {}).get("clients")

    def jobs(self) -> list[tuple[str, str, dict]]:
        book = self._book()
        if book is None:
            return []
        out = []
        for cid, c in book.data.items():
            a = sanitize_akku((c.get("cfg") or {}).get("akku"))
            if a:
                out.append((cid, c.get("name") or "Wandpanel", a))
        return out

    @callback
    def async_start(self) -> None:
        self._started = _now()
        self._unsubs.append(self.hass.bus.async_listen(EVENT_STATE_CHANGED, self._on_state))
        self._unsubs.append(async_track_time_interval(self.hass, self._on_tick, timedelta(seconds=60)))
        book = self._book()
        if book is not None and hasattr(book, "async_add_listener"):
            self._unsubs.append(book.async_add_listener(self.step))
        self.step()

    @callback
    def async_stop(self) -> None:
        for unsub in self._unsubs:
            with contextlib.suppress(Exception):
                unsub()
        self._unsubs.clear()

    @callback
    def _on_tick(self, _now: Any) -> None:
        # Muss ein @callback sein (eine lambda liefe in einem Hintergrund-Thread)
        self.step()

    @callback
    def _on_state(self, event: Event) -> None:
        if event.data.get("entity_id") in self._watch:
            self.step()

    @callback
    def step(self) -> None:
        get, now = self.hass.states.get, _now()
        watch: set[str] = set()
        alerts: list[tuple[str, str, str, str]] = []
        for cid, name, a in self.jobs():
            sensor, switch = a["sensor"], a["switch"]
            ssens = state_sensor(sensor)
            watch.update((sensor, switch, ssens) if ssens else (sensor, switch))
            level, sw = level_of(get(sensor)), get(switch)
            if sw is None or sw.state in ("unavailable", "unknown"):
                self._ref.pop(cid, None)
                continue
            soll = want(level, a["on"], a["off"])
            if soll and sw.state != soll and now - self._last_cmd.get(switch, 0) >= CMD_PAUSE:
                self._last_cmd[switch] = now
                self.hass.async_create_task(self.hass.services.async_call(
                    switch.split(".")[0], f"turn_{soll}", {"entity_id": switch}, blocking=False))
            # Warnung: Steckdose lange an, Akku nicht voll, lädt trotzdem nicht
            if sw.state != "on":
                self._ref.pop(cid, None)
                continue
            since = max(sw.last_changed.timestamp(), self._started)
            ref = self._ref.get(cid)
            if ref is None or ref[0] != since:
                ref = self._ref[cid] = (since, level)
            if level is None or level >= a["off"] - 2:
                continue
            chg_st = get(ssens) if ssens else None
            charging = charging_of(chg_st)
            if charging is None:
                charging = ref[1] is not None and level > ref[1]
            elif chg_st is not None:
                since = max(since, chg_st.last_changed.timestamp())
            if not charging and now - since >= NO_CHARGE_MIN * 60:
                alerts.append((f"akku:{cid}", f"{name} lädt nicht",
                               f"Ladesteckdose an, Akku {round(level)} %", sensor))
        self._watch = watch
        if alerts != self._alerts:
            self._alerts = alerts
            self._changed()

    def alerts(self) -> list[tuple[str, str, str, str]]:
        """(Schlüssel, Titel, Text, Akku-Sensor) je Gerät, das trotz eingeschalteter Steckdose nicht lädt."""
        return list(self._alerts)
