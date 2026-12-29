"""Wanddisplay: Daten sammeln (Energie heute, Wetter, Kalender, Wasser, Termine, Raumklima, Gute Nacht).

Teil von ``DisplayHub`` (``display_hub.py``).
"""

from __future__ import annotations

import logging
import re
import time
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

from homeassistant.core import callback
from homeassistant.util import dt as dt_util

from .alerts import UNAV, is_on, num
from .const import DEFAULT_LAYOUT, DOMAIN
from .display import (
    BAT_NOT,
    BAT_RE,
    C_ACCENT,
    C_ALERT,
    C_COOL,
    C_WARM,
    CAL_PALETTE,
    CAL_TTL,
    HOT_RE,
    HOURLY_TTL,
    LOS_DELAY,
    LOS_KINDS,
    LOS_MAX,
    LOS_TTL,
    LOS_TYPES,
    PV_MIN_W,
    PV_TTL,
    RAIN_MIN_MM,
    TERMINE_ROWS,
    WASTE_RE,
    WATER_TTL,
    WEATHER_TTL,
    WX_HOURS,
    bin_of,
    de,
    kw,
    power_w,
)
from .energierechner import BAT_ID
from .energierechner import more as more_energy
from .energierechner import resolve as resolve_energy
from .energierechner import soc_mean
from .energierechner import total as energy_total
from .energiewacht import async_pv_forecast
from .erkennung import WASTE_PLATFORMS, labelled, platform_of
from .wasser import is_flow, water_meters
from .zeitleiste import async_fetch, build_events, timeline_entities

_LOGGER = logging.getLogger(__name__)


def _rain(hours: list[tuple[datetime, dict]], rain: list[float | None], now: datetime) -> tuple[float, str]:
    """Regenmenge der Stunden und wann er beginnt („jetzt“, „ab 15 Uhr“; leer = trocken)."""
    total = sum(v for v in rain if v)
    first = next((t for (t, _f), v in zip(hours, rain) if v and v >= 0.1), None)
    if total < 0.1 or first is None:
        return total, ""
    return total, "jetzt" if first <= now else f"ab {first.strftime('%H')} Uhr"


class DatenMixin:
    """Wanddisplay: Daten sammeln (Energie heute, Wetter, Kalender, Wasser, Termine, Raumklima, Gute Nacht)."""

    # ---------- Energie ----------
    def energy_cfg(self) -> dict | None:
        """Wie energyCfg im Panel: Kopfzeilen-Sensoren, Speicher-Leistung (eingestellt oder nach Namen)."""
        get, L = self.hass.states.get, self.layout
        H, E = L.get("header") or {}, L.get("energy") or {}
        if E.get("enabled") is False:
            return None
        S = lambda e: e if e and get(e) else ""
        # eingestellt, sonst die Rechen-Sensoren (getrennte Sensoren, Hausverbrauch; energierechner.py)
        r = resolve_energy(self.hass, L)
        r.update(more_energy(self.hass, L, r, getattr(self.monitor.energie, "_dash", None)))
        pv, grid, house, soc, bat = S(r["pv"]), S(r["grid"]), S(r["house"]), S(H.get("battery")), S(r["bat"])
        if not bat:
            for st in self.hass.states.async_all("sensor"):
                lbl = f"{st.entity_id} {st.attributes.get('friendly_name') or ''}"
                if (st.attributes.get("device_class") == "power" and st.entity_id not in (pv, grid, house)
                        and BAT_RE.search(lbl) and not BAT_NOT.search(lbl)):
                    bat = st.entity_id
                    break
        if not (pv or grid or house or bat):
            return None
        # weitere PV-Anlagen und Akkus (Summen; Ladestand nur aus den Einstellungen, nach Kapazität gewichtet)
        B = [it if isinstance(it, dict) else {} for it in (E.get("bats") or [])[:3]]
        kwh = lambda i: float(B[i].get("kwh") or 0) if i < len(B) else 0.0  # noqa: E731
        socs = [(soc, kwh(0))] if soc else []
        socs += [(e, kwh(i)) for i in (1, 2) if i < len(B) and (e := S(B[i].get("soc")))]
        return {"pv": pv, "grid": grid, "house": house, "soc": soc, "bat": bat,
                "grid_inv": r["grid_inv"], "bat_inv": E.get("battery_invert") is True and bat != BAT_ID,
                "pv_more": [e for e in r["pv_more"] if S(e)], "bat_more": [(e, i) for e, i in r["bat_more"] if S(e)], "socs": socs}

    def energy_now(self) -> dict | None:
        c = self.energy_cfg()
        if c is None:
            return None
        get = self.hass.states.get
        W = lambda e: power_w(get(e)) if e else None
        grid, house = W(c["grid"]), W(c["house"])
        if grid is not None and c["grid_inv"]:
            grid = -grid
        pvs = [v for e in [c["pv"], *c["pv_more"]] if (v := W(e)) is not None]
        bat = energy_total(self.hass, c["bat"], c["bat_more"], c["bat_inv"])
        p = sum(max(0.0, v) for v in pvs) if pvs else None
        total = max(0.0, (p or 0) + grid - (bat or 0)) if grid is not None else house
        home = max(0.0, house) if house is not None else total
        imp = None if grid is None else max(0.0, grid)
        exp = None if grid is None else max(0.0, -grid)
        autark = (min(1.0, max(0.0, 1 - imp / total)) if total else 1.0 if total == 0 and imp is not None else None) if imp is not None else None
        own = min(1.0, max(0.0, 1 - exp / p)) if p is not None and p > 50 and exp is not None else None
        soc = soc_mean([(num(get(e)), k) for e, k in c["socs"]])
        return {"pv": p, "grid": grid, "bat": bat, "home": home, "total": total, "imp": imp, "exp": exp,
                "autark": autark, "own": own, "soc": soc}

    @callback
    def _integrate(self) -> None:
        """Wh seit Mitternacht aufsummieren (alle 30 s, höchstens 5 min Lücke)."""
        now, today = time.time(), dt_util.now().date().isoformat()
        if self._day["date"] != today:
            self._day.update(date=today, pv=0.0, imp=0.0, exp=0.0, use=0.0)
        F = self.energy_now()
        last, self._day["last"] = self._day["last"], now
        if F is None or last is None or now - last > 300:
            return
        h = (now - last) / 3600
        for key, val in (("pv", F["pv"]), ("imp", F["imp"]), ("exp", F["exp"]), ("use", F["total"])):
            if val is not None:
                self._day[key] += val * h
        self._store.async_delay_save(self._day_data, 300)

    def energy_day(self) -> dict:
        d = self._day
        autark = min(1.0, max(0.0, 1 - d["imp"] / d["use"])) if d["use"] > 0 else None
        own = min(1.0, max(0.0, 1 - d["exp"] / d["pv"])) if d["pv"] > 50 else None
        return {"pv": d["pv"], "use": d["use"], "autark": autark, "own": own}

    def price_ct(self) -> float | None:
        P = self.layout.get("price") or {}
        st = self.hass.states.get(P.get("sensor") or "")
        if P.get("use_sensor", True) and st is not None and (v := num(st)) is not None:
            unit = str(st.attributes.get("unit_of_measurement") or "").lower()
            f = 100 if unit.startswith(("eur", "€")) and "mwh" not in unit else 0.1 if "mwh" in unit else 1
            return v * f + float(P.get("surcharge_ct") or 0)
        return float(P.get("fixed_ct") or 0) or None

    # ---------- Wetter und Kalender (asynchron, zwischengespeichert) ----------
    def weather_eid(self) -> str | None:
        w = (self.layout.get("wallpanel") or {}).get("weather")
        if w and self.hass.states.get(w):
            return w
        return next(iter(sorted(self.hass.states.async_entity_ids("weather"))), None)

    def _fetch(self, key: str, coro_fn: Callable[[], Any]) -> None:
        if key in self._fetching:
            return
        self._fetching.add(key)

        async def _run() -> None:
            try:
                await coro_fn()
            except Exception as err:  # noqa: BLE001
                _LOGGER.debug("Display: %s nicht lesbar: %s", key, err)
            finally:
                self._fetching.discard(key)
                self.schedule(0)

        self.hass.async_create_task(_run())

    async def _load_weather(self, eid: str) -> None:
        res = await self.hass.services.async_call("weather", "get_forecasts", {"entity_id": eid, "type": "daily"},
                                                  blocking=True, return_response=True)
        days = ((res or {}).get(eid) or {}).get("forecast") or []
        self._weather = {"at": time.time(), "eid": eid, "days": days}

    def calendars(self) -> list[tuple[str, str]]:
        T = self.layout.get("termine") or {}
        if T.get("enabled") is False:
            return []
        out = []
        waste_lab = set(labelled(self.hass, "haus_muell", ("calendar",)))
        for eid in sorted(self.hass.states.async_entity_ids("calendar")):
            kind = (T.get("cals") or {}).get(eid)
            if kind == "-":
                continue
            if kind not in ("waste", "event"):
                st = self.hass.states.get(eid)
                kind = "waste" if eid in waste_lab or platform_of(self.hass, eid) in WASTE_PLATFORMS or WASTE_RE.search(
                    f"{eid} {(st.attributes.get('friendly_name') if st else '') or ''}") else ""
            if kind:
                out.append((eid, kind))
        return out

    async def _load_calendars(self, cals: list[tuple[str, str]]) -> None:
        start = dt_util.start_of_local_day()
        end = start + timedelta(days=3)
        res = await self.hass.services.async_call(
            "calendar", "get_events", {"entity_id": [e for e, _k in cals], "start_date_time": start.isoformat(),
                                       "end_date_time": end.isoformat()}, blocking=True, return_response=True)
        kinds = dict(cals)
        events = []
        for eid, val in (res or {}).items():
            for ev in (val or {}).get("events", []):
                s, e = str(ev.get("start") or ""), str(ev.get("end") or "")
                all_day = len(s) == 10
                when = dt_util.parse_datetime(s) if not all_day else None
                day = dt_util.parse_date(s[:10]) if all_day else (dt_util.as_local(when).date() if when else None)
                if day is None:
                    continue
                # Ende wie termEvents im Panel: Ganztägige bis Mitternacht des End-Tags (ohne Ende ein Tag), sonst 1 h
                if all_day:
                    end_day = dt_util.parse_date(e[:10]) if len(e) >= 10 else None
                    end_day = end_day if end_day and end_day > day else day + timedelta(days=1)
                    end = dt_util.start_of_local_day(end_day).timestamp()
                    until = None
                else:
                    until = dt_util.parse_datetime(e) if e else None
                    end = until.timestamp() if until and until > when else when.timestamp() + 3600
                events.append({"eid": eid, "kind": kinds.get(eid, "event"), "title": str(ev.get("summary") or "Termin").strip(),
                               "day": day.isoformat(), "end": end,
                               "time": "" if all_day or not when else dt_util.as_local(when).strftime("%H:%M"),
                               "until": "" if all_day or not until or until <= when else dt_util.as_local(until).strftime("%H:%M"),
                               "loc": str(ev.get("location") or "").strip()[:60], "desc": str(ev.get("description") or "").strip()[:200]})
        self._cal = {"at": time.time(), "events": events}

    def _ensure_async(self) -> None:
        eid = self.weather_eid()
        if eid and (self._weather["eid"] != eid or time.time() - self._weather["at"] > WEATHER_TTL):
            self._weather["at"] = time.time()  # nicht in jeder Runde neu versuchen
            self._fetch("weather", lambda: self._load_weather(eid))
        cals = self.calendars()
        if cals and time.time() - self._cal["at"] > CAL_TTL:
            self._cal["at"] = time.time()
            self._fetch("calendar", lambda: self._load_calendars(cals))
        if any("wetter" in d["pages"] for d in self.displays):
            if time.time() - self._pv["at"] > PV_TTL:
                self._pv["at"] = time.time()
                self._fetch("pv", self._load_pv)
        if any("wetter" in d["pages"] or "termine" in d["pages"] for d in self.displays):  # „Heute“ braucht den Regen
            if eid and (self._hourly["eid"] != eid or time.time() - self._hourly["at"] > HOURLY_TTL):
                self._hourly["at"] = time.time()
                self._fetch("hourly", lambda: self._load_hourly(eid))
        L = self._los
        if any("haus" in d["pages"] or d.get("typ") == "nspanel" for d in self.displays) and (
                time.time() - L["at"] > LOS_TTL or (L["due"] and time.time() >= L["due"])):
            L["at"], L["due"] = time.time(), 0.0
            self._fetch("los", self._load_los)
        if shop := self.shop_due():
            self._shop.update(at=time.time(), eid=shop, state=getattr(self.hass.states.get(shop), "state", ""))
            self._fetch("einkauf", lambda: self._load_shop(shop))
        meter = self.water_meter() if any("wasser" in d["tiles"] for d in self.displays) else None
        if meter and (self._water["eid"] != meter or time.time() - self._water["at"] > WATER_TTL):
            self._water["at"] = time.time()
            self._fetch("water", lambda: self._load_water(meter))

    # ---------- Seite „Wetter“ und „Was war los?“ (Firmware ab 0.11.0) ----------
    async def _load_hourly(self, eid: str) -> None:
        st = self.hass.states.get(eid)
        hours: list[dict] = []
        if st is not None and int(st.attributes.get("supported_features") or 0) & 2:  # 2 = stündlich
            res = await self.hass.services.async_call("weather", "get_forecasts", {"entity_id": eid, "type": "hourly"},
                                                      blocking=True, return_response=True)
            hours = list(((res or {}).get(eid) or {}).get("forecast") or [])
        self._hourly = {"at": time.time(), "eid": eid, "hours": hours}

    async def _load_pv(self) -> None:
        """Solarprognose je Stunde wie im Energie-Dashboard (energiewacht.async_pv_forecast)."""
        wh = await async_pv_forecast(self.hass)
        self._pv = {"at": time.time(), "wh": wh}

    @callback
    def _los_soon(self) -> None:
        """Tür, Klingel, Erkennung oder Alarm: „Was war los?“ nach LOS_DELAY neu abfragen."""
        if not any("haus" in d["pages"] for d in self.displays):
            return
        if not self._los["due"]:
            self._los["due"] = time.time() + LOS_DELAY
        self.schedule(LOS_DELAY + 0.5)

    async def _load_los(self) -> None:
        """Letzte Ereignisse der Zeitleiste (heute und gestern): Klingel, Türen und Schlösser, Kamera-Erkennungen, Alarme."""
        info = {k: v for k, v in timeline_entities(self.hass, self.layout).items() if v["kind"] in LOS_KINDS}
        now = dt_util.now()
        start_dt = dt_util.start_of_local_day(now - timedelta(days=1))
        start = start_dt.timestamp()
        hist = await async_fetch(self.hass, list(info), start_dt, now)
        rings = self.hass.data.get(DOMAIN, {}).get("rings")
        events = build_events(info, hist or {}, rings.query(start) if rings else [], self.monitor.book.query(2),
                              start, time.time() + 0.1)
        self._los.update(events=[e for e in events if e["typ"] in LOS_TYPES][:LOS_MAX], ents=set(info))

    def los(self) -> list[dict]:
        """Zeilen für „Was war los?“ (Bereich haus, Feld los): Uhrzeit, Symbol, Farbe, Text."""
        today = dt_util.now().date()
        out = []
        for e in self._los["events"]:
            t = dt_util.as_local(dt_util.utc_from_timestamp(e["ts"]))
            day = "" if t.date() == today else "gestern " if t.date() == today - timedelta(days=1) else t.strftime("%d.%m. ")
            typ = e["typ"]
            if typ == "klingel":
                row = ("doorbell-video", C_ACCENT, "Es hat geklingelt")
            elif typ == "tuer":
                ic = ("lock" if e.get("text") == "abgeschlossen" else "lock-open-variant") if e.get("lock") else "door-open"
                row = (ic, C_COOL, f"{e.get('name', '')} {e.get('text', '')}".strip())
            elif typ == "kamera":
                row = ("cctv", C_COOL, " · ".join(p for p in (e.get("text") or "Erkennung", self._cam_name(e.get("cam", ""))) if p))
            else:
                row = ("alert", C_ALERT if e.get("level") == "alarm" else C_WARM, e.get("text", ""))
            out.append({"z": f"{day}{t.strftime('%H:%M')}", "i": row[0], "f": row[1], "t": row[2]})
        return out

    def _hours(self, eid: str | None) -> list[tuple[datetime, dict]]:
        """Stündliche Vorhersage ab der laufenden Stunde, nach Zeit sortiert (Ortszeit)."""
        now = dt_util.now()
        hours: list[tuple[datetime, dict]] = []
        for f in self._hourly["hours"] if self._hourly["eid"] == eid else []:
            t = dt_util.parse_datetime(str(f.get("datetime") or ""))
            if t is not None and t > now - timedelta(minutes=59):
                hours.append((dt_util.as_local(t), f))
        return sorted(hours, key=lambda x: x[0])

    def heute(self) -> dict | None:
        """Wetterzeile der Seite „Heute“: Symbol, Temperatur jetzt, Tief/Hoch des Tages und Regen bis Mitternacht."""
        k = self.kopf().get("wetter")
        if not k:
            return None
        eid = self.weather_eid()
        now = dt_util.now()
        days = self._weather["days"] if self._weather["eid"] == eid else []
        today = days[0] if days else {}
        hours = [(t, f) for t, f in self._hours(eid) if t.date() == now.date()]
        hi, lo = today.get("temperature"), today.get("templow")
        temps = [float(f["temperature"]) for _t, f in hours if isinstance(f.get("temperature"), (int, float))]
        if not isinstance(hi, (int, float)) and temps:
            hi = max(temps)
        if not isinstance(lo, (int, float)) and temps:
            lo = min(temps)
        parts = []
        if isinstance(lo, (int, float)) and isinstance(hi, (int, float)) and round(lo) != round(hi):
            parts.append(f"{de(float(lo), 0)}° bis {de(float(hi), 0)}°")
        elif isinstance(hi, (int, float)):
            parts.append(f"bis {de(float(hi), 0)}°")
        rain = [float(f["precipitation"]) if isinstance(f.get("precipitation"), (int, float)) else None for _t, f in hours]
        if any(v is not None for v in rain):
            _total, when = _rain(hours, rain, now)
            parts.append(f"Regen {when}" if when else "trocken")
        return {"i": k["i"], "t": k["t"], "s": " · ".join(parts) or k.get("txt", "")}

    def wetter(self) -> dict:
        """Seite „Wetter“: Temperatur, Regen und PV-Prognose der nächsten WX_HOURS Stunden, Werte schon auf 0–100 skaliert."""
        k = self.kopf().get("wetter") or {}
        eid = self.weather_eid()
        now = dt_util.now()
        hours = self._hours(eid)[:WX_HOURS]
        out: dict[str, Any] = {"i": k.get("i", "weather-partly-cloudy"), "jetzt": " · ".join(p for p in (k.get("t"), k.get("txt")) if p),
                               "h": [t.strftime("%H") for t, _f in hours]}
        fnum = lambda v: float(v) if isinstance(v, (int, float)) else None  # noqa: E731
        temps = [fnum(f.get("temperature")) for _t, f in hours]
        tv = [v for v in temps if v is not None]
        if tv:
            lo, hi = min(tv), max(tv)
            pad = max(1.0, (4 - (hi - lo)) / 2)
            out["t"] = [-1 if v is None else round((v - lo + pad) / (hi - lo + 2 * pad) * 100) for v in temps]
            out["t_v"] = f"{de(lo, 0)}° bis {de(hi, 0)}°" if round(lo) != round(hi) else f"{de(lo, 0)}°"
        else:
            out["t"], out["t_v"] = [], ""
        rain = [fnum(f.get("precipitation")) for _t, f in hours]
        if any(v is not None for v in rain):
            top = max([RAIN_MIN_MM, *[v for v in rain if v is not None]])
            out["r"] = [-1 if v is None else round(min(v, top) / top * 100) for v in rain]
            total, when = _rain(hours, rain, now)
            out["r_v"] = "trocken" if not when else f"{de(total, 1)} mm · {when}"
        else:
            out["r"], out["r_v"] = [], "keine Angabe"
        W = self._pv["wh"]
        pv = [W.get(t.timestamp() // 3600 * 3600) for t, _f in hours]
        if any(v is not None for v in pv):
            top = max([PV_MIN_W, *[v for v in pv if v is not None]])
            out["p"] = [-1 if v is None else round(v / top * 100) for v in pv]
            peak = max(v for v in pv if v is not None)
            out["p_v"] = f"{de(sum(v for v in pv if v) / 1000, 1)} kWh · bis {kw(peak)}" if peak > 0 else "kein Ertrag"
        else:
            out["p"], out["p_v"] = [], "keine Prognose"
        return out

    # ---------- Wasser heute (Kachel „Wasser heute“) ----------
    def water_cfg(self) -> dict:
        return {**DEFAULT_LAYOUT["water"], **(self.layout.get("water") or {})}

    def water_meter(self) -> str | None:
        """Wasserzähler wie waterCfg im Panel: Einstellung, Label „Haus Wasser“, sonst der erste Zähler (kein Durchfluss)."""
        W = self.water_cfg()
        if W.get("enabled") is False:
            return None
        if W.get("meter"):
            return W["meter"] if self.hass.states.get(W["meter"]) else None
        cands = labelled(self.hass, "haus_wasser", ("sensor",)) or sorted(water_meters(self.hass, self.layout), key=lambda e: (len(e), e))
        return next((e for e in cands if (st := self.hass.states.get(e)) and not is_flow(st)), None)

    def water_valve(self) -> str | None:
        W = self.water_cfg()
        if W.get("valve") and self.hass.states.get(W["valve"]):
            return W["valve"]
        return next((e for e in labelled(self.hass, "haus_hauptventil") if e.split(".", 1)[0] in ("valve", "switch", "input_boolean")), None)

    async def _load_water(self, eid: str) -> None:
        """Verbrauch seit Mitternacht aus der Langzeitstatistik (wie die Karte Wasser & Gas im Panel)."""
        from homeassistant.components.recorder import (
            get_instance,  # noqa: PLC0415 – Recorder ist optional
        )
        from homeassistant.components.recorder.statistics import (
            statistic_during_period,  # noqa: PLC0415
        )

        res = await get_instance(self.hass).async_add_executor_job(
            statistic_during_period, self.hass, dt_util.start_of_local_day(), None, eid, {"change"}, None)
        self._water = {"at": time.time(), "eid": eid, "change": (res or {}).get("change")}

    def _soon(self) -> list[dict]:
        """Termine heute und morgen, mit `rel` (0 = heute); wie termEvents im Panel: vorbei ist ein Termin erst mit
        seinem Ende, laufende (mehrtägig, schon begonnen) zählen zu heute, derselbe Termin aus zwei Kalendern nur einmal."""
        now = dt_util.now()
        today = now.date()
        evs, seen = [], set()
        for e in self._cal["events"]:
            rel = max(0, (datetime.fromisoformat(e["day"]).date() - today).days)
            key = (e["kind"], rel, e["title"].lower(), e["time"])
            if e.get("end", float("inf")) > now.timestamp() and rel <= 1 and key not in seen:
                seen.add(key)
                evs.append({**e, "rel": rel})
        return evs

    def cal_style(self) -> dict[str, tuple[str, str]]:
        """Farbe und Name je Kalender wie kalCals im Panel (Einstellungen, sonst feste Farbreihe bzw. Name der Entität)."""
        T = self.layout.get("termine") or {}
        C, N = T.get("colors") or {}, T.get("names") or {}
        out = {}
        for i, (eid, _k) in enumerate(self.calendars()):
            st = self.hass.states.get(eid)
            c = C.get(eid) if re.match(r"^#[0-9a-f]{6}$", str(C.get(eid) or ""), re.I) else CAL_PALETTE[i % len(CAL_PALETTE)]
            out[eid] = (c, str(N.get(eid) or "").strip() or str((st.name if st else "") or eid))
        return out

    def termine_liste(self) -> list[dict]:
        """Seite „Heute“: Zeilen für heute und morgen, vor morgen eine Überschrift {k: 1, t}; Termine {z, t, s, f}
        (Uhrzeit bzw. „ganztags“, Titel, Kalender, Farbe), Abfuhren mit der Farbe der Tonne."""
        return [row for row, _ev in self.termine_rows()]

    def termine_rows(self) -> list[tuple[dict, dict | None]]:
        """Zeilen der Seite „Heute“ mit ihrem Termin (Überschriften ohne); der Index ist das Ziel ``detail:termin:<i>``."""
        style = self.cal_style()
        evs = self._soon()
        rows: list[tuple[dict, dict | None]] = []
        for day, word in ((0, ""), (1, "Morgen")):
            items = sorted((e for e in evs if e["rel"] == day), key=lambda e: (e["time"] or "", e["kind"] != "waste", e["title"].lower()))
            if not items:
                continue
            if word:  # heute ohne Überschrift: die Seite heißt „Heute“ (Firmware ab 0.12.0)
                rows.append(({"k": 1, "t": word}, None))
            for e in items:
                if e["kind"] == "waste":
                    rows.append(({"z": "Abfuhr", "t": e["title"], "s": "Müllabfuhr", "f": bin_of(e["title"])[0]}, e))
                else:
                    color, name = style.get(e.get("eid", ""), (C_ACCENT, ""))
                    rows.append(({"z": e["time"] or "ganztags", "t": e["title"], "s": name, "f": color}, e))
        return rows[:TERMINE_ROWS]

    def termine(self) -> dict | None:
        """Nächste Abfuhr (heute bis 12 Uhr oder morgen) und Termine heute/morgen – wie termSummary im Panel."""
        now = dt_util.now()
        eve = int((self.layout.get("termine") or {}).get("evening", 17))

        def rel(ev: dict) -> int:
            return ev["rel"]

        evs = self._soon()
        waste_day = next((rel(e) for e in sorted(evs, key=rel) if e["kind"] == "waste"
                          and ((rel(e) == 0 and now.hour < 12) or rel(e) == 1)), None)
        waste = [e["title"] for e in evs if e["kind"] == "waste" and rel(e) == waste_day] if waste_day is not None else []
        events = sorted((e for e in evs if e["kind"] == "event"), key=lambda e: (rel(e), e["time"] or "00:00"))
        if not waste and not events:
            return None
        hot = bool(waste) and (now.hour >= eve if waste_day == 1 else now.hour < 10)
        word = {0: "Heute", 1: "Morgen"}
        return {"waste": list(dict.fromkeys(waste)), "waste_word": word.get(waste_day, ""), "hot": hot,
                "events": [f"{'' if rel(e) == 0 else 'morgen '}{e['time'] + ' ' if e['time'] else ''}{e['title']}" for e in events[:3]]}

    # ---------- Raumklima ----------
    def climate(self) -> dict:
        get = self.hass.states.get
        rooms = []
        for r in self.monitor._rooms:
            if not r.indoor or not r.temp_id:
                continue
            t, h = num(get(r.temp_id)), num(get(r.hum_id)) if r.hum_id else None
            if t is None:
                continue
            mold = bool(self.monitor._mold.get(r.area_id, {}).get("on"))
            rooms.append({"n": r.name, "t": t, "h": h, "w": mold, "tid": r.temp_id, "cid": r.co2_id or "", "area": r.area_id})
        rooms.sort(key=lambda x: x["n"].lower())
        ts = [x["t"] for x in rooms]
        hs = [x["h"] for x in rooms if x["h"] is not None]
        t_out, _rh = self.monitor._outdoor_now()
        return {"rooms": rooms, "t": sum(ts) / len(ts) if ts else None, "h": sum(hs) / len(hs) if hs else None,
                "vent": [x["n"] for x in rooms if x["w"]], "out": t_out}

    # ---------- Gute Nacht (wie checkItems im Panel) ----------
    def _short(self, eid: str) -> tuple[str, str]:
        st = self.hass.states.get(eid)
        room = self.monitor._area_of.get(eid)
        name = str((st.attributes.get("friendly_name") if st else None) or eid)
        if room and name.lower().startswith(room.name.lower() + " ") and len(name) > len(room.name) + 1:
            name = name[len(room.name) + 1:]
        return name[:1].upper() + name[1:], room.name if room else ""

    def check_items(self, mode: str = "nacht") -> list[dict]:
        hm = self.layout.get("house_mode") or {}
        if hm.get("enabled") is False or hm.get("check") is False:
            return []
        get, out, seen = self.hass.states.get, [], set()
        rooms = self.monitor._rooms

        def all_(k: str) -> list[str]:
            return [e for r in rooms for e in r.groups.get(k, [])]

        def add(eid: str, kind: str, ic: str, state: str, act: tuple[str, str, str] | None) -> None:
            if eid in seen:
                return
            seen.add(eid)
            name, room = self._short(eid)
            out.append({"eid": eid, "kind": kind, "i": ic, "n": name, "r": room, "z": state, "act": act})

        garages = [e for e in all_("cover") if (get(e) and get(e).attributes.get("device_class")) in ("garage", "gate")]
        for e in garages:
            st = get(e)
            if is_on(st):
                add(e, "garage", "garage-open-variant", "öffnet" if st.state == "opening" else "offen",
                    ("cover", "close_cover", "Schließen"))
        garage_rooms = {self._short(e)[1] for e in garages}
        for e in all_("contact"):
            st = get(e)
            if not st or st.state != "on":
                continue
            c = st.attributes.get("device_class")
            if c == "garage_door" and self._short(e)[1] in garage_rooms:
                continue
            ic = {"garage_door": "garage-open-variant", "door": "door-open"}.get(c, "window-open-variant")
            add(e, "contact", ic, "offen", None)
        for e in all_("lock"):
            st = get(e)
            if not st or st.state in UNAV or st.state in ("locked", "locking"):
                continue
            jam = st.state == "jammed"
            add(e, "lock", "lock-alert" if jam else "lock-open-variant",
                "klemmt" if jam else "offen" if st.state == "open" else "nicht verriegelt", ("lock", "lock", "Verriegeln"))
        extra = hm.get("check_devices") or []
        for e in [*(x for x in all_("switch") if HOT_RE.search(self._short(x)[0])), *extra]:
            st = get(e)
            if not st or not is_on(st):
                continue
            d = e.split(".", 1)[0]
            act = (("homeassistant", "turn_off", "Ausschalten") if d in ("light", "switch", "fan", "input_boolean", "climate", "media_player", "water_heater", "humidifier")
                   else ("cover", "close_cover", "Schließen") if d == "cover" else ("lock", "lock", "Verriegeln") if d == "lock" else None)
            add(e, "device", "power-plug-outline", "an", act)
        for e in all_("light"):
            if is_on(get(e)):
                add(e, "light", "lightbulb-on", "an", ("light", "turn_off", "Aus"))
        if mode == "abwesend":
            for e in all_("media"):
                st = get(e)
                if st and st.state == "playing":
                    add(e, "media", "speaker-play", "spielt", ("media_player", "media_pause", "Pause"))
        return out
