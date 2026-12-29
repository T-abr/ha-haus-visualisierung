"""Heimkommen: „Tobias ist in etwa 10 min zuhause“ (Einstellungen → Alltag → Heimkommen).

Erkennen: aus der GPS-Entfernung der Person zum Zuhause (``zone.home``, abzüglich Radius) und wie schnell sie
kleiner wird. Kommt die Person seit mindestens zwei Minuten spürbar näher, gilt sie als „unterwegs nach Hause“;
die Ankunft kommt dann aus der Fahrzeit über die Straße:
1. Fahrzeit-Sensor der Person (falls eingetragen) hat Vorrang;
2. sonst fragt die Visu Waze (Aktion ``waze_travel_time.get_travel_times``, kostenlos, mit Live-Verkehr) mit dem
   GPS-Standort, aber nur während einer Heimfahrt und höchstens alle ``ROUTE_EVERY_S`` Sekunden; dafür muss die
   Waze-Integration in HA eingerichtet sein (Region, Fahrzeug und Mautstraßen kommen aus ihrem Eintrag);
3. Rückfall: Luftlinie geteilt durch das Annäherungstempo.
Ob die Person unterwegs nach Hause ist, sagt immer das GPS.

Karte „Unterwegs“ (``wege``): alle, die nicht zuhause sind, mit der Fahrzeit von ihrem Standort nach Hause, auch ohne
Heimfahrt. Dafür fragt der Takt Waze je Person alle ``ROUTE_EVERY_S`` Sekunden, solange sie sich bewegt, sonst alle
``AWAY_EVERY_S``. Diese Antworten stehen getrennt von der Heimfahrt und lösen nie Meldungen oder Aktionen aus.

Anzeige (Panel, Schoner, Wanddisplay) läuft über den Schnappschuss des Alarmmanagers (``heim``). Erreicht die
geschätzte Ankunft die eingestellten Minuten, passiert einmal je Heimfahrt:
- leise Push-Meldung an alle, die schon zuhause sind (abschaltbar), wird bei der Ankunft wieder entfernt;
- Aktionen der Person: Szenen, Lichter, Schalter oder Skripte einschalten, Lüftung auf einen Modus –
  standardmäßig nur, wenn gerade niemand zuhause ist. Alarmanlage und Türschloss werden nie geschaltet.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import math
import time
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import Event, HomeAssistant, State, callback

from .lueftung import current_option, mode_call, mode_options, vent_entities
from .personen import person_id
from .takt import takt

if TYPE_CHECKING:
    from .alerts import AlertMonitor

_LOGGER = logging.getLogger(__name__)

WINDOW_S = 15 * 60       # Verlauf der Entfernung, aus dem das Tempo kommt
MIN_SPAN_S = 120         # frühestens nach zwei Minuten Annäherung
MIN_GAIN_KM = 0.3        # … und mindestens 300 m näher
MIN_SPEED = 0.08         # km/min (≈ 5 km/h): langsamer zählt nicht als „unterwegs“
ROUTE_EVERY_S = 180      # Waze höchstens alle drei Minuten je Person fragen
ROUTE_MAX_AGE_S = 10 * 60  # ältere Waze-Antworten zählen nicht mehr
ROUTE_TIMEOUT_S = 20
AWAY_EVERY_S = 15 * 60   # Fahrzeit nach Hause ohne Heimfahrt: am selben Ort seltener fragen (nur der Verkehr ändert sich)
AWAY_MOVE_KM = 0.5       # … ab dieser Strecke gilt der Ort als neu
AWAY_MAX_AGE_S = 45 * 60  # ältere Antworten zählen nicht mehr
WAZE = "waze_travel_time"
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


def waze_args(hass: HomeAssistant) -> dict:
    """Region, Fahrzeug und Mautstraßen aus dem Eintrag der Waze-Integration (Region sonst aus dem Land)."""
    entries = hass.config_entries.async_entries(WAZE)
    data = dict(entries[0].data) if entries else {}
    opts = dict(entries[0].options) if entries else {}
    region = str(data.get("region") or "").lower()
    if not region:
        country = (hass.config.country or "").upper()
        region = {"US": "us", "CA": "na", "IL": "il", "AU": "au", "NZ": "au"}.get(country, "eu")
    args = {"region": region, "realtime": opts.get("realtime", True) is not False,
            "vehicle_type": str(opts.get("vehicle_type") or "car").lower()}
    for key in ("avoid_toll_roads", "avoid_subscription_roads", "avoid_ferries"):
        if key in opts:
            args[key] = bool(opts[key])
    return args


class Heimkommen:
    """Beobachtet die Personen und schätzt, wer wann nach Hause kommt."""

    def __init__(self, hass: HomeAssistant, monitor: AlertMonitor) -> None:
        self.hass = hass
        self.monitor = monitor
        self._unsubs: list[Callable[[], None]] = []
        self._track: dict[str, list[tuple[float, float]]] = {}  # Person → [(Zeit, Entfernung km)]
        self.trips: dict[str, dict[str, Any]] = {}  # Person → {arrive, dist, seen, fired, n}
        self._n = 0
        self._route: dict[str, dict[str, Any]] = {}  # Person → {min, km, at, ask, busy}: letzte Waze-Fahrzeit
        self._weg: dict[str, dict[str, Any]] = {}  # Person → {min, km, route, at, ask, busy, pos}: Weg nach Hause ohne Heimfahrt
        self._weg_stand: dict[str, int | None] = {}  # zuletzt gemeldete Personen und Entfernungen
        self.fired: list[dict] = []  # zuletzt ausgelöste Heimfahrten (für Tests)

    @property
    def cfg(self) -> dict:
        return self.monitor.layout.get("heim", {})

    # ---------- Lebenszyklus ----------
    @callback
    def async_start(self) -> None:
        self._unsubs.append(self.hass.bus.async_listen(EVENT_STATE_CHANGED, self._on_state))
        self._unsubs.append(takt(self.hass).anmelden(self._tick))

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
            self._route.pop(eid, None)
            self._weg.pop(eid, None)
            if eid in self._weg_stand:
                del self._weg_stand[eid]
                self.monitor.book._notify()  # steht nicht mehr in der Karte „Unterwegs“
            return
        ort = self._ort(st)
        if ort is None:
            return
        lat, lon, dist = ort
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
        eta, via = None, "gps"
        if pcfg.get("travel"):
            eta, via = travel_minutes(self.hass.states.get(pcfg["travel"])), "sensor"
        elif self._waze_on():
            self._ask_route(eid, lat, lon, now)
            eta, via = self._route_eta(eid, now), "waze"
        if eta is None:
            eta, via = dist / speed, "gps"
        if eta > MAX_ETA_MIN:
            return
        trip = self.trips.get(eid)
        if trip is None:
            self._n += 1
            trip = self.trips[eid] = {"n": self._n, "fired": False, "start": now}
        trip["seen"] = now
        # Erste Waze-Antwort abwarten, damit die Luftlinie nicht vorschnell meldet und schaltet
        trip["wait"] = via == "gps" and bool(self._route.get(eid, {}).get("busy"))
        self._set_arrive(eid, now + eta * 60, dist, via, now)

    def _ort(self, st: State | None) -> tuple[float, float, float] | None:
        """Standort einer Person und Luftlinie zum Zuhause in km (abzüglich Radius); None ohne GPS."""
        home = self.hass.states.get("zone.home")
        try:
            lat, lon = float(st.attributes["latitude"]), float(st.attributes["longitude"])  # type: ignore[union-attr]
            hlat, hlon = float(home.attributes["latitude"]), float(home.attributes["longitude"])  # type: ignore[union-attr]
        except (AttributeError, KeyError, TypeError, ValueError):
            return None
        radius = float(home.attributes.get("radius") or 100) / 1000  # type: ignore[union-attr]
        return lat, lon, max(0.0, distance_km(lat, lon, hlat, hlon) - radius)

    def _set_arrive(self, eid: str, arrive: float, dist: float, via: str, now: float) -> None:
        trip = self.trips[eid]
        if via == "waze":
            dist = self._route[eid].get("km", dist)
        changed = abs(trip.get("arrive", 0) - arrive) >= 30 or trip.get("dist") is None or trip.get("via") != via
        trip.update({"arrive": arrive, "dist": round(dist, 1), "via": via})
        self._check(eid, now)
        if changed:
            self.monitor.book._notify()

    # ---------- Fahrzeit über Waze ----------
    def _waze_on(self) -> bool:
        return self.cfg.get("waze", True) is not False and self.hass.services.has_service(WAZE, "get_travel_times")

    def _route_eta(self, eid: str, now: float) -> float | None:
        """Restliche Fahrzeit laut letzter Waze-Antwort (seitdem vergangene Zeit abgezogen)."""
        r = self._route.get(eid)
        if not r or "min" not in r or now - r["at"] > ROUTE_MAX_AGE_S:
            return None
        return max(0.0, r["min"] - (now - r["at"]) / 60)

    @callback
    def _ask_route(self, eid: str, lat: float, lon: float, now: float) -> None:
        r = self._route.setdefault(eid, {})
        if r.get("busy") or now - r.get("ask", 0) < ROUTE_EVERY_S:
            return
        r.update({"busy": True, "ask": now})
        self.hass.async_create_task(self._fetch_route(eid, lat, lon))

    async def _fetch_route(self, eid: str, lat: float, lon: float) -> None:
        r = self._route.get(eid)
        best = await self._waze_route(eid, lat, lon)
        if r is None or self._route.get(eid) is not r:
            return  # inzwischen zuhause oder abgeschaltet
        r["busy"] = False
        now = time.time()
        trip = self.trips.get(eid)
        if best is None or best["min"] > MAX_ETA_MIN:
            if trip is not None and trip.pop("wait", None):
                self._check(eid, now)  # Rückfall Luftlinie darf jetzt melden
            return
        r.update({"min": best["min"], "route": best["route"], "at": now})
        if best["km"] is not None:
            r["km"] = best["km"]
        if trip is not None:
            trip["wait"] = False
            self._set_arrive(eid, now + best["min"] * 60, trip.get("dist") or 0.0, "waze", now)

    async def _waze_route(self, eid: str, lat: float, lon: float) -> dict | None:
        """Schnellste Route vom Standort nach Hause: {min, km, route}; None, wenn Waze nichts liefert."""
        try:
            data = {"origin": f"{lat},{lon}", "destination": "zone.home", **waze_args(self.hass)}
            async with asyncio.timeout(ROUTE_TIMEOUT_S):
                res = await self.hass.services.async_call(WAZE, "get_travel_times", data, blocking=True,
                                                          return_response=True)
            routes = [x for x in (res or {}).get("routes") or [] if isinstance(x, dict) and x.get("duration") is not None]
            if routes:
                best = min(routes, key=lambda x: float(x["duration"]))
                return {"min": float(best["duration"]), "km": float(best.get("distance") or 0) or None,
                        "route": str(best.get("name") or "")[:60]}
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Heimkommen: Waze-Abfrage für %s fehlgeschlagen: %s", eid, err)
        return None

    # ---------- Weg nach Hause für alle Abwesenden (Karte „Unterwegs“) ----------
    def _abwesend(self) -> dict[str, tuple[float, float, float]]:
        """Personen, die sicher nicht zuhause sind, mit Standort und Luftlinie nach Hause."""
        if not self.cfg.get("enabled"):
            return {}
        out = {}
        for st in self.hass.states.async_all("person"):
            if st.state in ("home", "unknown", "unavailable") or self._person_cfg(st.entity_id).get("enabled") is False:
                continue
            ort = self._ort(st)
            if ort is not None:
                out[st.entity_id] = ort
        return out

    @callback
    def refresh_wege(self) -> None:
        """Fahrzeiten sofort neu holen (Knopf an der Karte)."""
        self._wege_fragen(time.time(), force=True)

    @callback
    def _wege_fragen(self, now: float, force: bool = False) -> bool:
        """Fällige Fahrzeiten bei Waze holen; True, wenn sich Personen oder Entfernungen geändert haben."""
        weg = self._abwesend()
        for eid in [e for e in self._weg if e not in weg]:
            del self._weg[eid]
        for eid, (lat, lon, dist) in weg.items():
            # Heimfahrt und Fahrzeit-Sensor haben ihre eigene Quelle
            if eid in self.trips or self._person_cfg(eid).get("travel") or dist > MAX_DIST_KM or not self._waze_on():
                continue
            r = self._weg.setdefault(eid, {})
            pos = r.get("pos")
            neu = pos is None or distance_km(lat, lon, *pos) >= AWAY_MOVE_KM
            if r.get("busy") or (not force and now - r.get("ask", 0) < (ROUTE_EVERY_S if neu else AWAY_EVERY_S)):
                continue
            r.update({"busy": True, "ask": now, "pos": (lat, lon)})
            self.hass.async_create_task(self._fetch_weg(eid, r, lat, lon))
        stand = {eid: round(ort[2]) for eid, ort in weg.items()}
        changed = stand != self._weg_stand
        self._weg_stand = dict(stand)
        return changed

    async def _fetch_weg(self, eid: str, r: dict, lat: float, lon: float) -> None:
        best = await self._waze_route(eid, lat, lon)
        r["busy"] = False
        if best is None or self._weg.get(eid) is not r:
            return  # keine Antwort oder inzwischen zuhause
        r.update(best, at=time.time())
        self.monitor.book._notify()

    def wege(self) -> list[dict]:
        """Für die Karte „Unterwegs“: [{eid, name, min, km, route, luft, at, arrive}], ``arrive`` nur bei einer Heimfahrt.

        ``luft``: die Entfernung ist nur die Luftlinie; ohne Fahrzeit (kein Waze, zu weit weg) ist ``min`` None.
        """
        now, out = time.time(), []
        for eid, (_lat, _lon, dist) in self._abwesend().items():
            item: dict[str, Any] = {"eid": eid, "name": self._name(eid), "min": None, "km": round(dist, 1), "route": "",
                                    "luft": True, "at": None, "arrive": None}
            trip, sensor, r = self.trips.get(eid), self._person_cfg(eid).get("travel"), self._weg.get(eid) or {}
            if trip and "arrive" in trip:
                route = self._route.get(eid) or {}
                waze = trip.get("via") == "waze"
                item.update({"min": max(1, round((trip["arrive"] - now) / 60)), "arrive": round(trip["arrive"]),
                             "km": trip.get("dist"), "luft": not (waze and "km" in route),
                             "route": route.get("route", "") if waze else ""})
            elif sensor:
                minuten = travel_minutes(self.hass.states.get(sensor))
                item["min"] = None if minuten is None else max(1, round(minuten))
            elif "min" in r and now - r["at"] <= AWAY_MAX_AGE_S:
                item.update({"min": max(1, round(r["min"])), "route": r["route"], "at": round(r["at"])})
                if r["km"] is not None:
                    item.update({"km": round(r["km"], 1), "luft": False})
            out.append(item)
        return sorted(out, key=lambda x: (x["arrive"] is None, x["min"] is None, x["min"] or 0, x["name"]))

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
                self._route.pop(eid, None)
                changed = True
            else:
                changed |= self._check(eid, now)
        changed |= self._wege_fragen(now)
        if changed:
            self.monitor.book._notify()

    def _check(self, eid: str, now: float) -> bool:
        """Ankunft innerhalb der eingestellten Minuten: einmal je Heimfahrt melden und schalten."""
        trip = self.trips.get(eid)
        if trip is None or trip["fired"] or trip.get("wait") or (trip["arrive"] - now) / 60 > self.cfg.get("minutes", 10):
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
        if st is not None and vent in mode_options(st) and current_option(st) != vent:
            out.append(mode_call(st, vent))
        return out

    async def _call(self, domain: str, service: str, data: dict) -> None:
        try:
            await self.hass.services.async_call(domain, service, data, blocking=False)
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Heimkommen: %s.%s fehlgeschlagen: %s", domain, service, err)

    # ---------- Ausgabe ----------
    def snapshot(self) -> dict:
        """Für Panel, Schoner und Wanddisplay: {Person-Entität: {name, arrive, dist, soon, via}}.

        ``via``: woher die Ankunft kommt – ``waze``, ``sensor`` (Fahrzeit-Sensor) oder ``gps`` (Luftlinie).
        """
        if not self.cfg.get("enabled"):
            return {}
        return {eid: {"name": self._name(eid), "arrive": round(t["arrive"]), "dist": t.get("dist"),
                      "soon": bool(t.get("fired")), "n": t["n"], "via": t.get("via", "gps")}
                for eid, t in self.trips.items() if "arrive" in t}
