"""Heimkommen: „Tobias ist in etwa 10 min zuhause“ (Einstellungen → Sicherheit → Heimkommen).

Erkennen: aus der GPS-Entfernung der Person zum Zuhause (``zone.home``, abzüglich Radius) und wie schnell sie
kleiner wird. Kommt die Person seit mindestens zwei Minuten spürbar näher, gilt sie als „unterwegs nach Hause“;
die Ankunft schätzt das Annäherungstempo. Ist je Person ein Fahrzeit-Sensor eingetragen (z. B. Waze), hat seine
Fahrzeit Vorrang; ob sie unterwegs nach Hause ist, sagt weiterhin das GPS.

Anzeige (Panel, Schoner, Wanddisplay) läuft über den Schnappschuss des Alarmmanagers (``heim``). Erreicht die
geschätzte Ankunft die eingestellten Minuten, passiert einmal je Heimfahrt:
- leise Push-Meldung an alle, die schon zuhause sind (abschaltbar), wird bei der Ankunft wieder entfernt;
- Aktionen der Person: Szenen, Lichter, Schalter oder Skripte einschalten, Lüftung auf einen Modus –
  standardmäßig nur, wenn gerade niemand zuhause ist. Alarmanlage und Türschloss werden nie geschaltet.
"""

from __future__ import annotations

import contextlib
import logging
import math
import time
from collections.abc import Callable
from datetime import timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import Event, HomeAssistant, State, callback
from homeassistant.helpers.event import async_track_time_interval

from .lueftung import vent_entities
from .personen import person_id

if TYPE_CHECKING:
    from .alerts import AlertMonitor

_LOGGER = logging.getLogger(__name__)

WINDOW_S = 15 * 60       # Verlauf der Entfernung, aus dem das Tempo kommt
MIN_SPAN_S = 120         # frühestens nach zwei Minuten Annäherung
MIN_GAIN_KM = 0.3        # … und mindestens 300 m näher
MIN_SPEED = 0.08         # km/min (≈ 5 km/h): langsamer zählt nicht als „unterwegs“
STALE_S = 15 * 60        # ohne neue Annäherung verfällt die Heimfahrt
MAX_ETA_MIN = 180
MAX_DIST_KM = 300
ACT_DOMAINS = ("scene.", "script.", "light.", "switch.", "input_boolean.", "fan.")


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Entfernung zweier Punkte auf der Erde (Haversine)."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def travel_minutes(st: State | None) -> float | None:
    """Fahrzeit eines Sensors in Minuten (Einheit min, h oder s); None, wenn unbrauchbar."""
    if st is None:
        return None
    try:
        v = float(st.state)
    except (TypeError, ValueError):
        return None
    unit = str(st.attributes.get("unit_of_measurement") or "min").lower()
    v = v * 60 if unit in ("h", "std") else v / 60 if unit == "s" else v
    return v if 0 <= v <= MAX_ETA_MIN else None


class Heimkommen:
    """Beobachtet die Personen und schätzt, wer wann nach Hause kommt."""

    def __init__(self, hass: HomeAssistant, monitor: AlertMonitor) -> None:
        self.hass = hass
        self.monitor = monitor
        self._unsubs: list[Callable[[], None]] = []
        self._track: dict[str, list[tuple[float, float]]] = {}  # Person → [(Zeit, Entfernung km)]
        self.trips: dict[str, dict[str, Any]] = {}  # Person → {arrive, dist, seen, fired, n}
        self._n = 0
        self.fired: list[dict] = []  # zuletzt ausgelöste Heimfahrten (für Tests)

    @property
    def cfg(self) -> dict:
        return self.monitor.layout.get("heim", {})

    # ---------- Lebenszyklus ----------
    @callback
    def async_start(self) -> None:
        self._unsubs.append(self.hass.bus.async_listen(EVENT_STATE_CHANGED, self._on_state))
        self._unsubs.append(async_track_time_interval(self.hass, self._tick, timedelta(seconds=30)))

    @callback
    def async_stop(self) -> None:
        for unsub in self._unsubs:
            with contextlib.suppress(Exception):
                unsub()
        self._unsubs.clear()

    # ---------- Auswerten ----------
    @callback
    def _on_state(self, event: Event) -> None:
        eid = event.data.get("entity_id", "")
        if not eid.startswith("person."):
            return
        self.update(eid, event.data.get("new_state"))

    def _person_cfg(self, eid: str) -> dict:
        return (self.cfg.get("persons") or {}).get(person_id(eid)) or {}

    @callback
    def update(self, eid: str, st: State | None, now: float | None = None) -> None:
        """Neuer Standort einer Person: Entfernung merken, Heimfahrt erkennen bzw. beenden."""
        now = time.time() if now is None else now
        pcfg = self._person_cfg(eid)
        if not self.cfg.get("enabled") or pcfg.get("enabled") is False or st is None or st.state == "home":
            self._end(eid, arrived=st is not None and st.state == "home")
            self._track.pop(eid, None)
            return
        home = self.hass.states.get("zone.home")
        try:
            lat, lon = float(st.attributes["latitude"]), float(st.attributes["longitude"])
            hlat, hlon = float(home.attributes["latitude"]), float(home.attributes["longitude"])  # type: ignore[union-attr]
        except (AttributeError, KeyError, TypeError, ValueError):
            return
        radius = float(home.attributes.get("radius") or 100) / 1000  # type: ignore[union-attr]
        dist = max(0.0, distance_km(lat, lon, hlat, hlon) - radius)
        track = self._track.setdefault(eid, [])
        if track and track[-1][0] == now:
            track[-1] = (now, dist)
        else:
            track.append((now, dist))
        track[:] = [p for p in track if now - p[0] <= WINDOW_S]
        speed = self._speed(track, now)
        if speed is None or dist > MAX_DIST_KM:
            return
        if speed <= -MIN_SPEED:
            self._end(eid)  # entfernt sich wieder
            return
        if speed < MIN_SPEED:
            return  # steht (Stau, Ampel): Schätzung bleibt, bis sie verfällt
        eta = travel_minutes(self.hass.states.get(pcfg.get("travel") or "")) if pcfg.get("travel") else None
        if eta is None:
            eta = dist / speed
        if eta > MAX_ETA_MIN:
            return
        trip = self.trips.get(eid)
        arrive = now + eta * 60
        if trip is None:
            self._n += 1
            trip = self.trips[eid] = {"n": self._n, "fired": False, "start": now}
        changed = abs(trip.get("arrive", 0) - arrive) >= 30 or trip.get("dist") is None
        trip.update({"arrive": arrive, "dist": round(dist, 1), "seen": now})
        self._check(eid, now)
        if changed:
            self.monitor.book._notify()

    @staticmethod
    def _speed(track: list[tuple[float, float]], now: float) -> float | None:
        """Annäherung in km/min (positiv = kommt näher) über das Zeitfenster; None, wenn zu wenig Verlauf."""
        old = next((p for p in track if now - p[0] >= MIN_SPAN_S), None)
        if old is None:
            return None
        gain = old[1] - track[-1][1]
        if abs(gain) < MIN_GAIN_KM:
            return 0.0
        return gain / ((now - old[0]) / 60)

    @callback
    def _tick(self, _now: Any = None) -> None:
        now = time.time()
        changed = False
        for eid in list(self.trips):
            trip = self.trips[eid]
            if now - trip["seen"] > STALE_S or now - trip["arrive"] > STALE_S:
                self._end(eid, notify=False)
                changed = True
            else:
                changed |= self._check(eid, now)
        if changed:
            self.monitor.book._notify()

    def _check(self, eid: str, now: float) -> bool:
        """Ankunft innerhalb der eingestellten Minuten: einmal je Heimfahrt melden und schalten."""
        trip = self.trips.get(eid)
        if trip is None or trip["fired"] or (trip["arrive"] - now) / 60 > self.cfg.get("minutes", 10):
            return False
        trip["fired"] = True
        self._fire(eid, trip, now)
        return True

    @callback
    def _end(self, eid: str, arrived: bool = False, notify: bool = True) -> None:
        trip = self.trips.pop(eid, None)
        if trip is None:
            return
        if trip.get("fired"):
            # Meldung „kommt heim“ von den Handys nehmen
            payload = {"message": "clear_notification", "data": {"tag": self._tag(eid)}}
            for t in trip.get("sent", []):
                self.hass.async_create_task(self.monitor._call(t, payload))
        if notify:
            self.monitor.book._notify()

    # ---------- Melden und Schalten ----------
    def _name(self, eid: str) -> str:
        st = self.hass.states.get(eid)
        return str((st.name if st else "") or person_id(eid).capitalize())

    @staticmethod
    def _tag(eid: str) -> str:
        return "hv_heim_" + person_id(eid)

    @callback
    def _fire(self, eid: str, trip: dict, now: float) -> None:
        cfg, pcfg = self.cfg, self._person_cfg(eid)
        mins = max(1, round((trip["arrive"] - now) / 60))
        name = self._name(eid)
        sent: list[str] = []
        push = self.monitor.push
        if cfg.get("notify", True) and push.get("enabled", True):
            payload = {"title": f"🏠 {name} kommt heim", "message": f"ist in etwa {mins} min zuhause",
                       "data": {"tag": self._tag(eid), "group": "haus_visualisierung", "channel": "Haus Hinweis",
                                "importance": "default", "push": {"interruption-level": "passive"}}}
            sent = self.monitor.empfaenger.at_home(without=eid)
            for t in sent:
                self.hass.async_create_task(self.monitor._call(t, payload))
        trip["sent"] = sent
        nobody = not any(s.state == "home" for s in self.hass.states.async_all("person"))
        calls: list[tuple[str, str, dict]] = []
        if nobody or not cfg.get("only_empty", True):
            calls = self.services(pcfg)
            for domain, service, data in calls:
                self.hass.async_create_task(self._call(domain, service, data))
        self.fired.append({"person": eid, "minutes": mins, "sent": sent, "calls": calls})
        del self.fired[:-20]
        _LOGGER.debug("Heimkommen: %s in etwa %s min, Meldung an %s, %s Aktionen", name, mins, sent, len(calls))

    def services(self, pcfg: dict) -> list[tuple[str, str, dict]]:
        """Dienstaufrufe der Aktionen einer Person (nie Alarmanlage oder Schloss)."""
        out: list[tuple[str, str, dict]] = []
        for e in pcfg.get("ents") or []:
            if not isinstance(e, str) or not e.startswith(ACT_DOMAINS) or self.hass.states.get(e) is None:
                continue
            dom = e.split(".", 1)[0]
            if dom in ("scene", "script"):
                out.append((dom, "turn_on", {"entity_id": e}))
            else:
                out.append(("homeassistant", "turn_on", {"entity_id": e}))
        vent = pcfg.get("vent") or ""
        sel = vent_entities(self.hass).get("modus") if vent else None
        st = self.hass.states.get(sel) if sel else None
        if st is not None and vent in (st.attributes.get("options") or ()) and st.state != vent:
            out.append(("select", "select_option", {"entity_id": sel, "option": vent}))
        return out

    async def _call(self, domain: str, service: str, data: dict) -> None:
        try:
            await self.hass.services.async_call(domain, service, data, blocking=False)
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Heimkommen: %s.%s fehlgeschlagen: %s", domain, service, err)

    # ---------- Ausgabe ----------
    def snapshot(self) -> dict:
        """Für Panel, Schoner und Wanddisplay: {Person-Entität: {name, arrive, dist, soon}}."""
        if not self.cfg.get("enabled"):
            return {}
        return {eid: {"name": self._name(eid), "arrive": round(t["arrive"]), "dist": t.get("dist"),
                      "soon": bool(t.get("fired")), "n": t["n"]}
                for eid, t in self.trips.items() if "arrive" in t}
