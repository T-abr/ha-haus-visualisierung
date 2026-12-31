"""Fahrten aus dem Kalender für den Ladeplan der Wallbox (wallbox.py, Einstellungen → Energie → Wallbox).

Termine mit Uhrzeit und Ort aus den gewählten Kalendern werden zu Abfahrten: Beginn minus Fahrzeit minus Puffer. Die Fahrzeit
kommt von Waze (wie auf der Karte „Verkehr“, ab zuhause): bis kurz vor der Abfahrt die übliche, in den letzten Stunden die
mit Live-Verkehr. Gelesen wird alle 15 Minuten, je Ort fragt die Visu Waze höchstens zweimal am Tag (kurz vor der Fahrt öfter).
Ohne Fahrzeit (Ort nicht gefunden, kein Waze) entsteht keine Abfahrt; die Karte weist darauf hin.

Die Fahrten werden gespeichert: Nach einem Neustart gilt der Plan weiter, bis die Kalender wieder gelesen sind.
"""

from __future__ import annotations

import logging
import math
import time
from collections.abc import Callable
from datetime import timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util

from .takt import takt

if TYPE_CHECKING:
    from .alerts import AlertMonitor

_LOGGER = logging.getLogger(__name__)

DAYS = 7                  # so weit im Voraus
MAX_TRIPS = 12            # höchstens so viele Termine mit Ort je Durchgang
USUAL_S = 12 * 3600       # übliche Fahrzeit je Ort so lange merken
FAIL_S = 6 * 3600         # Ort nicht gefunden: erst dann erneut fragen
LIVE_S = 3 * 3600         # ab so kurz vor der Abfahrt mit Live-Verkehr
LIVE_EVERY_S = 14 * 60    # Live-Fahrzeit höchstens je Durchgang
GRID_S = 300              # Abfahrt auf fünf Minuten abrunden, damit der Plan nicht bei jeder Minute Stau wechselt


def place(location: Any) -> str:
    """Ort eines Termins als eine Zeile; leer bei Online-Terminen."""
    loc = ", ".join(p.strip() for p in str(location or "").splitlines() if p.strip())
    return "" if "://" in loc else loc[:200]


def events_of(eid: str, raw: list, now: float) -> list[dict]:
    """Kommende Termine mit Uhrzeit und Ort: [{key, eid, title, start, loc}]."""
    out = []
    for ev in raw or []:
        start, loc = str(ev.get("start") or ""), place(ev.get("location"))
        when = dt_util.parse_datetime(start) if len(start) > 10 else None  # nur Datum = ganztägig
        if when is None or not loc:
            continue
        ts = dt_util.as_utc(when).timestamp()
        if ts > now:
            title = str(ev.get("summary") or "").strip()[:60] or "Termin"
            out.append({"key": f"{eid}|{round(ts)}|{title}", "eid": eid, "title": title, "start": ts, "loc": loc})
    return out


class Fahrten:
    """Liest die Kalender und hält die Fahrten samt Fahrzeit."""

    def __init__(self, hass: HomeAssistant, monitor: AlertMonitor, changed: Callable[[], None]) -> None:
        self.hass = hass
        self.monitor = monitor
        self._changed = changed
        self.trips: list[dict] = []           # {key, eid, title, start, loc, min?, km?}; min fehlt = Fahrzeit unbekannt
        self.skip: dict[str, float] = {}      # ausgelassene Fahrten: Schlüssel → Beginn
        self._way: dict[tuple[str, bool], dict] = {}  # (Ort, live) → {at, min?, km?}
        self._cals: list[str] = []
        self._busy = False
        self._again = False

    @property
    def cfg(self) -> dict:
        return self.monitor.layout.get("wallbox", {}).get("plan", {}).get("cal", {})

    def cals(self) -> list[str]:
        return list(self.cfg.get("cals") or []) if self.cfg.get("on") else []

    # ---------- Lebenszyklus ----------
    def load(self, d: dict) -> None:
        self.trips, self.skip = list(d.get("trips") or []), dict(d.get("cal_skip") or {})

    def data(self) -> dict:
        return {"trips": self.trips, "cal_skip": self.skip}

    @callback
    def start(self) -> Callable[[], None]:
        return takt(self.hass).anmelden(self.refresh, alle=30)

    @callback
    def rebuild(self) -> None:
        """Einstellungen geändert: neu gewählte Kalender sofort lesen."""
        if self.cals() != self._cals:
            self.refresh()

    @callback
    def refresh(self, _now: Any = None) -> None:
        if not self.hass.is_running:
            return
        if self._busy:
            self._again = True
            return
        self._cals = self.cals()
        if not self._cals:
            return
        self._busy = True
        self.hass.async_create_task(self._async_refresh())

    # ---------- Lesen ----------
    async def _async_refresh(self) -> None:
        try:
            await self._read(self._cals)
        finally:
            self._busy = False
        self._changed()
        if self._again:
            self._again = False
            self.refresh()

    async def _read(self, cals: list[str]) -> None:
        now, start = time.time(), dt_util.now()
        found: list[dict] = []
        for eid in cals:
            try:
                res = await self.hass.services.async_call(
                    "calendar", "get_events", {"entity_id": eid, "start_date_time": start.isoformat(),
                                               "end_date_time": (start + timedelta(days=DAYS)).isoformat()},
                    blocking=True, return_response=True)
                found += events_of(eid, res[eid]["events"], now)  # type: ignore[index, call-overload]
            except Exception as err:  # noqa: BLE001 – Kalender gerade nicht erreichbar: bisherige Fahrten behalten
                _LOGGER.debug("Ladeplan: Kalender %s nicht lesbar: %s", eid, err)
                found += [t for t in self.trips if t["eid"] == eid and t["start"] > now]
        found.sort(key=lambda t: t["start"])
        # Fällt Waze gerade aus, gilt die zuletzt bekannte Fahrzeit weiter
        old = {(t["key"], t["loc"]): {k: t[k] for k in ("min", "km") if k in t} for t in self.trips}
        self.trips = [{**{k: t[k] for k in ("key", "eid", "title", "start", "loc")},
                       **(await self._travel(t, now) or old.get((t["key"], t["loc"]), {}))} for t in found[:MAX_TRIPS]]
        self.skip = {k: at for k, at in self.skip.items() if at > now}
        self._way = {k: w for k, w in self._way.items() if now - w["at"] < USUAL_S}

    async def _travel(self, trip: dict, now: float) -> dict:
        usual = await self._ask(trip["loc"], False, now)
        if "min" not in usual or trip["start"] - usual["min"] * 60 - now > LIVE_S:
            return {k: usual[k] for k in ("min", "km") if k in usual}
        live = await self._ask(trip["loc"], True, now)
        best = live if "min" in live else usual
        return {k: best[k] for k in ("min", "km") if k in best}

    async def _ask(self, loc: str, live: bool, now: float) -> dict:
        w = self._way.get((loc, live))
        if w and now - w["at"] < (LIVE_EVERY_S if live else USUAL_S if "min" in w else FAIL_S):
            return w
        if not self.monitor.verkehr.waze_ok():
            return w or {}
        res = await self.monitor.verkehr.ask(loc, live)
        w = {"at": now, **({"min": res["min"], "km": res["km"]} if res else {})}
        self._way[(loc, live)] = w
        return w

    # ---------- Ausgabe ----------
    def _valid(self, now: float) -> list[dict]:
        cals = self.cals()
        return [t for t in self.trips if t["eid"] in cals and t["start"] > now and t["key"] not in self.skip]

    def next(self, now: float) -> dict | None:
        """Nächste Abfahrt {at, soc, kwh, src, key, title, start, min, km}; kurze Wege zählen nicht."""
        C, best = self.cfg, None
        for t in self._valid(now):
            if "min" not in t or (t.get("km") is not None and t["km"] < C.get("min_km", 5)):
                continue
            at = t["start"] - (math.ceil(t["min"]) + C.get("buffer", 10)) * 60
            at = at // GRID_S * GRID_S
            if at > now and (best is None or at < best["at"]):
                best = {"at": at, "soc": C.get("soc", 80), "kwh": C.get("kwh", 20), "src": "kalender", "key": t["key"],
                        "title": t["title"], "start": t["start"], "min": math.ceil(t["min"]),
                        "km": round(t["km"]) if t.get("km") is not None else None}
        return best

    def unknown(self, now: float) -> str:
        """Titel des nächsten Termins bis morgen Abend, für den die Fahrzeit fehlt."""
        until = dt_util.start_of_local_day(dt_util.now() + timedelta(days=2)).timestamp()
        return next((t["title"] for t in self._valid(now) if "min" not in t and t["start"] < until), "")

    @callback
    def drop(self, trip: dict) -> None:
        self.skip[trip["key"]] = trip["start"]
