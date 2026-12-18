"""Wanddisplay: Detailansicht mit Statistik (Bereich ``detail``, Firmware ab 0.12.0) und Seite „Einkauf“ (Bereich ``einkauf``).

Ein Tipp auf ein Element (Energiefluss, Raum, Meldung, Termin, Sensor-Kachel …) schickt ``detail:<schlüssel>``. Erst
dann holt die Integration die Werte (Recorder-Statistik je Stunde bzw. Tag, Vorhersagen) und schickt eine Karte mit
Titel, Wert, Säulen, drei Kennzahlen und bis zu zwei Knöpfen. Im Normalbetrieb kostet das weder Display noch Recorder
etwas. Die Karte verschwindet nach ``DETAIL_S`` von selbst oder mit ``detail:zu``.
"""

from __future__ import annotations

import logging
import re
import time
from datetime import datetime, timedelta
from typing import Any

from homeassistant.util import dt as dt_util

from .alerts import UNAV, num
from .display import (
    C_ACCENT,
    C_ALERT,
    C_COOL,
    C_DIM,
    C_GRID,
    C_HEAT,
    C_OK,
    C_WARM,
    DISPLAY_ICONS,
    W_COND,
    de,
    display_icon,
    kw,
    pct,
    power_w,
    tap_service,
)
from .energiewacht import dash_sources
from .lueftung import VENT_INTENSIVE, vent_mode
from .luft import air_cfg, co2_level

_LOGGER = logging.getLogger(__name__)

DETAIL_S = 180           # so lange bleibt eine Detailansicht ohne Berührung offen
DETAIL_HOURS = 24        # Säulen der Stundenverläufe
DETAIL_DAYS = 14         # Säulen im Rückblick
EINKAUF_ROWS = 8         # Zeilen der Seite „Einkauf“
EINKAUF_TTL = 5 * 60     # Einträge spätestens so oft neu holen (sonst bei Änderung der Liste)
SHOP_RE = re.compile(r"einkauf|shopping|grocer|besorg|supermarkt|bring", re.IGNORECASE)  # wie listen.js
WEEKDAY_SHORT = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]

# Strompreis-Vorschau aus den Attributen wie priceSlots in modules/strompreis.js
LIST_KEYS = ("raw_today", "raw_tomorrow", "data", "prices", "forecast", "prices_today", "prices_tomorrow", "today", "tomorrow")
TIME_KEYS = ("start", "start_time", "startsAt", "starts_at", "from", "time", "datetime", "hour")
VAL_KEYS = (("price_ct_per_kwh", 1.0), ("price_eur_per_mwh", 0.1), ("price_per_kwh", None), ("total", None),
            ("value", None), ("price", None), ("marketprice", None))


def scale(vals: list[float | None], lo: float | None = None, span_min: float = 0.0, signed: bool = False) -> list[int]:
    """Werte auf Säulenhöhen: 0–100 (−1 = fehlt), mit ``signed`` −100…100 (Vorzeichen = zweite Farbe)."""
    have = [v for v in vals if v is not None]
    if not have:
        return []
    if signed:
        top = max(max(abs(v) for v in have), span_min) or 1.0
        return [-1000 if v is None else round(v / top * 100) for v in vals]
    base = min(have) if lo is None else lo
    top = max(max(have) - base, span_min) or 1.0
    return [-1 if v is None else max(0, min(100, round((v - base) / top * 100))) for v in vals]


def hour_labels(start: datetime, n: int, every: int = 6) -> list[str]:
    """Achse: Stunde an jeder ``every``-ten Säule (Firmware verteilt die Beschriftungen gleichmäßig)."""
    return [f"{(start + timedelta(hours=i)).hour:02d}" for i in range(0, n, every)]


def price_slots(st: Any) -> list[tuple[float, float]]:
    """(Beginn als Unix-Zeit, Preis in ct/kWh) aus den Attributen des Preissensors; leer ohne Vorschau."""
    if st is None:
        return []
    unit = str(st.attributes.get("unit_of_measurement") or "").replace(" ", "").lower()
    f = (1.0 if unit.startswith(("ct", "cent", "c/", "¢")) else 100.0) / (1000 if unit.endswith("/mwh") else 1)
    sv = num(st)
    out: dict[float, float] = {}

    def fit(vals: list[float]) -> float:
        """Faktor so, dass Listenwerte zum Zustand passen (manche melden die Liste in €, den Zustand in ct)."""
        v = sorted(x for x in vals if x > 0)
        if not v or not sv or sv <= 0:
            return f
        med = v[len(v) // 2]
        return min((f, 100.0, 1.0, 0.1), key=lambda c: abs((med * c) / (sv * f) - 1))

    for k in LIST_KEYS:
        arr = st.attributes.get(k)
        if not isinstance(arr, list) or not arr:
            continue
        if all(v is None or isinstance(v, (int, float)) for v in arr):
            if k not in ("today", "tomorrow"):
                continue
            day = dt_util.start_of_local_day() + timedelta(days=1 if k == "tomorrow" else 0)
            step = 86400 / len(arr)
            ff = fit([float(v) for v in arr if v is not None])
            for i, v in enumerate(arr):
                if v is not None:
                    out.setdefault(day.timestamp() + i * step, float(v) * ff)
            continue
        items = []
        for o in arr:
            if not isinstance(o, dict):
                continue
            tk = next((x for x in TIME_KEYS if o.get(x) is not None), None)
            t = dt_util.parse_datetime(str(o[tk])) if tk else None
            vk = next(((x, c) for x, c in VAL_KEYS if isinstance(o.get(x), (int, float))), None)
            if t is None or vk is None:
                continue
            items.append((t.timestamp(), float(o[vk[0]]), vk[1]))
        ff = fit([v for _t, v, c in items if c is None])
        for t, v, c in items:
            out.setdefault(t, v * (c if c is not None else ff))
    return sorted(out.items())


class DetailMixin:
    """Detailansicht je Display und Seite „Einkauf“."""

    # ---------- Zustand ----------
    def detail(self, d: dict) -> dict | None:
        x = self._details.get(d["id"])
        if x is None or time.time() - x["at"] > DETAIL_S:
            return None
        return {k: v for k, v in x.items() if k not in ("at", "anlage")}

    async def open_detail(self, d: dict, key: str) -> None:
        """``detail:<schlüssel>`` vom Display: Inhalte holen und schicken; ``zu`` schließt."""
        if key == "zu":
            if self._details.pop(d["id"], None) is not None:
                self.update()
            return
        try:
            info = await self._detail(d, key)
        except Exception:  # noqa: BLE001 – lieber keine Karte als ein Fehler im Tippen
            _LOGGER.exception("Display %s: Detail %s nicht berechenbar", d["id"], key)
            return
        if not info:
            return
        self._detail_n += 1
        out = {"i": "information-outline", "f": C_DIM, "v": "", "s": "", "b": [], "k": [], "z": [], "knopf": [], **info}
        out["k"] = [[str(a), str(b)] for a, b in out["k"] if b not in ("", None, "–")][:3]
        out["z"] = [str(z) for z in out["z"] if z][:4]
        out["knopf"] = out["knopf"][:2]
        if out["i"] not in DISPLAY_ICONS:
            out["i"] = "information-outline"
        self._details[d["id"]] = {"n": self._detail_n, **out, "at": time.time()}
        self.update()

    async def _detail(self, d: dict, key: str) -> dict | None:
        head, _, rest = key.partition(":")
        idx = int(rest) if rest.isdigit() else -1
        if head in ("pv", "netz", "akku", "haus"):
            return await self._d_energy(head)
        if head == "kpi":
            k = self.energie().get("kpi") or []
            name = k[idx][0] if 0 <= idx < len(k) else ""
            return await (self._d_price() if "Preis" in name else self._d_review())
        if head == "preis":
            return await self._d_price()
        if head == "rueckblick":
            return await self._d_review()
        if head == "raum":
            rooms = self.climate()["rooms"][:8]
            return await self._d_room(rooms[idx]) if 0 <= idx < len(rooms) else None
        if head == "wetter":
            return self._d_weather()
        if head == "prognose":
            return await self._d_forecast()
        if head == "meldung":
            al = self._alerts()[:4]
            return self._d_alert(al[idx]) if 0 <= idx < len(al) else None
        if head == "geraete":
            return self._d_appliances()
        if head == "los":
            ev = self.los()
            return self._d_los(ev[idx]) if 0 <= idx < len(ev) else None
        if head == "termin":
            rows = self.termine_rows()
            return self._d_event(*rows[idx]) if 0 <= idx < len(rows) and rows[idx][1] else None
        if head == "kachel" and 0 <= idx < len(d["tiles"]):
            return await self.tile_detail(d["tiles"][idx])
        if head == "eigen":
            try:
                pi, ki = (int(x) for x in rest.split(":"))
                eid = self.pages(d)[pi]["tiles"][ki]["entity"]
            except (ValueError, IndexError, KeyError):
                return None
            return await self._d_entity(eid)
        return None

    async def tile_detail(self, key: str) -> dict | None:
        """Kacheln der Startseite ohne eigene Seite und ohne Schaltfunktion."""
        if key == "heizung":
            return await self._d_heat()
        if key == "wasser":
            return await self._d_water()
        if key == "kameras":
            return self._d_cams()
        if key in ("pv_jetzt",):
            return await self._d_energy("pv")
        if key == "energie_heute":
            return await self._d_review()
        if key == "strompreis":
            return await self._d_price()
        if key == "klima_mittel":
            return await self._d_room_avg()
        if key == "meldungen":
            al = self._alerts()
            return self._d_alert(al[0]) if al else {"i": "shield-check", "f": C_OK, "t": "Meldungen", "v": "Alles ruhig"}
        if key == "geraete":
            return self._d_appliances()
        if key == "wetter":
            return self._d_weather()
        if key.startswith("entity:"):
            return await self._d_entity(key[7:])
        return None

    # ---------- Recorder ----------
    async def stat_hours(self, ids: set[str], hours: int = DETAIL_HOURS, typ: str = "mean") -> tuple[datetime, dict[str, list[float | None]]]:
        """Stundenwerte der letzten ``hours`` Stunden (laufende Stunde zuletzt, noch ohne Statistik: aktueller Wert)."""
        start = dt_util.now().replace(minute=0, second=0, microsecond=0) - timedelta(hours=hours - 1)
        rows = await self._stats(ids, start, "hour", typ)
        out: dict[str, list[float | None]] = {}
        for eid in ids:
            vals: list[float | None] = [None] * hours
            for r in rows.get(eid, []):
                t = r["start"]
                ts = t.timestamp() if isinstance(t, datetime) else float(t) / (1000 if float(t) > 1e11 else 1)
                i = int((ts - start.timestamp()) // 3600)
                if 0 <= i < hours and r.get(typ) is not None:
                    vals[i] = float(r[typ])
            if typ == "mean" and vals[-1] is None:
                vals[-1] = num(self.hass.states.get(eid))
            out[eid] = vals
        return start, out

    async def _stats(self, ids: set[str], start: datetime, period: str, typ: str) -> dict:
        """Langzeitstatistik (ohne Recorder leer)."""
        ids = {e for e in ids if e}
        if not ids or "recorder" not in self.hass.config.components:
            return {}
        from homeassistant.components.recorder import get_instance  # noqa: PLC0415 – Recorder ist optional
        from homeassistant.components.recorder.statistics import statistics_during_period  # noqa: PLC0415

        return await get_instance(self.hass).async_add_executor_job(
            statistics_during_period, self.hass, start, None, ids, period, None, {typ}) or {}

    def _bars(self, start: datetime, vals: list[float | None], **kw_: Any) -> dict:
        b = scale(vals, **kw_)
        return {"b": b, "bx": hour_labels(start, len(vals)), "be": 6} if any(x not in (-1, -1000, 0) for x in b) else {}

    # ---------- Energie ----------
    async def _d_energy(self, which: str) -> dict | None:
        c, F, D = self.energy_cfg(), self.energy_now(), self.energy_day()
        if c is None or F is None:
            return None
        if which == "pv":
            ids = [e for e in (c["pv"], *c["pv_more"]) if e]  # alle PV-Anlagen zusammen
            start, H = await self.stat_hours(set(ids))
            rows = [H.get(e, []) for e in ids]
            vals = [None if all(v is None for v in col) else sum(max(0.0, v) for v in col if v is not None) for col in zip(*rows)] if rows else []
            out = {"i": "solar-power-variant", "f": C_WARM, "t": "PV", "v": kw(F["pv"]), "s": "Leistung je Stunde, letzte 24 h",
                   "bf": C_WARM, **self._bars(start, vals, lo=0)}
            fc = self.monitor.energie.pv_summary()
            out["k"] = [["Heute", f"{de(D['pv'] / 1000, 1)} kWh"],
                        ["Prognose heute", f"{de(fc['day'], 1)} kWh" if fc.get("day") is not None else "–"],
                        ["Eigenverbrauch", pct(D["own"])]]
            return out
        if which == "netz":
            start, H = await self.stat_hours({c["grid"]})
            vals = [None if v is None else (-v if c["grid_inv"] else v) for v in H.get(c["grid"], [])]
            d = self._day
            net = F["grid"]
            out = {"i": "transmission-tower", "f": C_GRID, "t": "Netz", "v": kw(abs(net)) if net is not None else "–",
                   "s": ("Bezug" if (net or 0) > 0 else "Einspeisung" if net else "ruht") + " · oben Bezug, unten Einspeisung",
                   "bf": C_GRID, "bn": C_OK, **self._bars(start, vals, signed=True, span_min=100)}
            ct = self.price_ct()
            out["k"] = [["Bezug heute", f"{de(d['imp'] / 1000, 1)} kWh"], ["Einspeisung heute", f"{de(d['exp'] / 1000, 1)} kWh"],
                        ["Preis jetzt", f"{de(ct, 1)} ct" if ct is not None else "–"]]
            return out
        if which == "akku":
            if c["soc"]:
                start, H = await self.stat_hours({c["soc"]})
                vals = H.get(c["soc"], [])
                bars = self._bars(start, vals, lo=0, span_min=100)
                s = "Ladestand je Stunde, letzte 24 h"
            else:
                start, H = await self.stat_hours({c["bat"]})
                vals = [None if v is None else (-v if c["bat_inv"] else v) for v in H.get(c["bat"], [])]
                bars = self._bars(start, vals, signed=True, span_min=100)
                s = "oben laden, unten entladen"
            have = [v for v in vals if v is not None]
            bat = F["bat"]
            out = {"i": "battery-70", "f": C_OK, "t": "Akku", "v": f"{round(F['soc'])} %" if F["soc"] is not None else kw(abs(bat or 0)),
                   "s": s, "bf": C_OK, "bn": C_WARM, **bars}
            out["k"] = [["Jetzt", ("lädt " if (bat or 0) > 0 else "entlädt " if bat else "") + (kw(abs(bat)) if bat else "ruht")]]
            if c["soc"] and have:
                out["k"] += [["Tief 24 h", f"{round(min(have))} %"], ["Hoch 24 h", f"{round(max(have))} %"]]
            return out
        # Haus: Verbrauch je Stunde (Sensor, sonst PV + Netz − Speicher)
        ids = {c["house"]} if c["house"] else {e for e in (c["pv"], c["grid"], c["bat"]) if e}
        start, H = await self.stat_hours(ids)
        if c["house"]:
            vals = H.get(c["house"], [])
        else:
            vals = []
            for i in range(DETAIL_HOURS):
                g = (H.get(c["grid"]) or [None] * DETAIL_HOURS)[i]
                if g is None:
                    vals.append(None)
                    continue
                g = -g if c["grid_inv"] else g
                p = max(0.0, (H.get(c["pv"]) or [0.0] * DETAIL_HOURS)[i] or 0.0) if c["pv"] else 0.0
                b = (H.get(c["bat"]) or [0.0] * DETAIL_HOURS)[i] or 0.0 if c["bat"] else 0.0
                vals.append(max(0.0, p + g - (-b if c["bat_inv"] else b)))
        nights = self.monitor.energie.base.get("nights") or []
        out = {"i": "home-lightning-bolt", "f": C_COOL, "t": "Haus", "v": kw(F["home"]), "s": "Verbrauch je Stunde, letzte 24 h",
               "bf": C_COOL, **self._bars(start, vals, lo=0)}
        out["k"] = [["Heute", f"{de(D['use'] / 1000, 1)} kWh"], ["Grundlast", kw(nights[-1]["w"]) if nights else "–"],
                    ["Autarkie heute", pct(D["autark"])]]
        return out

    async def _d_price(self) -> dict | None:
        P = self.layout.get("price") or {}
        st = self.hass.states.get(P.get("sensor") or "")
        ct = self.price_ct()
        if ct is None:
            return None
        add = float(P.get("surcharge_ct") or 0) if P.get("use_sensor", True) else 0.0
        now = dt_util.now().replace(minute=0, second=0, microsecond=0)
        slots = price_slots(st) if P.get("use_sensor", True) else []
        out: dict[str, Any] = {"i": "currency-eur", "f": C_WARM, "t": "Strompreis", "v": f"{de(ct, 1)} ct", "bf": C_WARM}
        if slots:
            # nächste 24 Stunden je Stunde gemittelt
            per: dict[int, list[float]] = {}
            for t, p in slots:
                i = int((t - now.timestamp()) // 3600)
                if 0 <= i < DETAIL_HOURS:
                    per.setdefault(i, []).append(p + add)
            vals = [sum(per[i]) / len(per[i]) if i in per else None for i in range(DETAIL_HOURS)]
            have = [(v, i) for i, v in enumerate(vals) if v is not None]
            out.update(s="je Stunde, die nächsten 24 h", **self._bars(now, vals, lo=0))
            if have:
                lo, i = min(have)
                out["k"] = [["Am günstigsten", f"{(now + timedelta(hours=i)).hour} Uhr · {de(lo, 1)} ct"],
                            ["Am teuersten", f"{de(max(have)[0], 1)} ct"], ["Mittel", f"{de(sum(v for v, _ in have) / len(have), 1)} ct"]]
            return out
        if st is None or not P.get("use_sensor", True):
            out.update(s="fester Preis pro kWh")
            return out
        start, H = await self.stat_hours({st.entity_id})
        vals = [None if v is None else v * (ct - add) / (num(st) or 1) + add for v in H.get(st.entity_id, [])] if num(st) else []
        have = [v for v in vals if v is not None]
        out.update(s="je Stunde, letzte 24 h", **self._bars(start, vals, lo=0))
        if have:
            out["k"] = [["Tief 24 h", f"{de(min(have), 1)} ct"], ["Hoch 24 h", f"{de(max(have), 1)} ct"],
                        ["Mittel", f"{de(sum(have) / len(have), 1)} ct"]]
        return out

    async def _d_review(self) -> dict | None:
        """Rückblick: PV bzw. Verbrauch je Tag der letzten 14 Tage, Monat gegen Vormonat (Energie-Dashboard)."""
        D = dash_sources(await self.monitor.energie._prefs())
        if not (D["solar"] or D["imp"]):
            return None
        today = dt_util.start_of_local_day()
        month = today.replace(day=1)
        prev = (month - timedelta(days=1)).replace(day=1)
        start = min(today - timedelta(days=DETAIL_DAYS - 1), prev)
        ids = set(D["solar"] + D["imp"] + D["exp"] + D["bat_in"] + D["bat_out"])
        rows = await self._stats(ids, start, "day", "change")
        days: dict[str, dict[str, float]] = {}
        for sid, rs in rows.items():
            for r in rs:
                t = r["start"]
                ts = t.timestamp() if isinstance(t, datetime) else float(t) / (1000 if float(t) > 1e11 else 1)
                day = dt_util.as_local(dt_util.utc_from_timestamp(ts)).date().isoformat()
                kind = next(k for k in ("solar", "imp", "exp", "bat_in", "bat_out") if sid in D[k])
                days.setdefault(day, {}).setdefault(kind, 0.0)
                days[day][kind] += float(r.get("change") or 0)

        def use(x: dict) -> float:
            return max(0.0, x.get("solar", 0) + x.get("imp", 0) - x.get("exp", 0) + x.get("bat_out", 0) - x.get("bat_in", 0))

        def total(a: datetime, b: datetime, f) -> float:
            return sum(f(x) for k, x in days.items() if a.date().isoformat() <= k < b.date().isoformat())

        pv_on = bool(D["solar"])
        get_v = (lambda x: x.get("solar", 0.0)) if pv_on else use
        seq = [today - timedelta(days=DETAIL_DAYS - 1 - i) for i in range(DETAIL_DAYS)]
        vals = [get_v(days[d.date().isoformat()]) if d.date().isoformat() in days else None for d in seq]
        b = scale(vals, lo=0)
        same = prev + (today + timedelta(days=1) - month)  # Vormonat bis zum gleichen Tag
        m_now, m_prev = total(month, today + timedelta(days=1), get_v), total(prev, min(same, month), get_v)
        u_now, i_now = total(month, today + timedelta(days=1), use), total(month, today + timedelta(days=1), lambda x: x.get("imp", 0))
        word = "PV" if pv_on else "Verbrauch"
        out = {"i": "chart-bar", "f": C_OK, "t": f"Rückblick {word}", "v": f"{de(m_now, 0)} kWh",
               "s": f"{word} je Tag, letzte {DETAIL_DAYS} Tage", "bf": C_WARM if pv_on else C_COOL,
               "b": b, "bx": [f"{d.day}.{d.month}." for d in seq[::4]] if b else [], "be": 4}
        diff = (m_now / m_prev - 1) * 100 if m_prev > 0 else None
        out["k"] = [["Dieser Monat", f"{de(m_now, 0)} kWh"],
                    ["Vormonat bis heute", f"{de(m_prev, 0)} kWh" + (f" ({'+' if diff >= 0 else '−'}{de(abs(diff), 0)} %)" if diff is not None else "")],
                    ["Autarkie Monat", pct(min(1.0, max(0.0, 1 - i_now / u_now))) if u_now > 0 else "–"]]
        return out

    # ---------- Klima ----------
    async def _d_room(self, r: dict) -> dict:
        get = self.hass.states.get
        ids = {e for e in (r["tid"], r["cid"]) if e}
        start, H = await self.stat_hours(ids)
        vals = H.get(r["tid"], [])
        have = [v for v in vals if v is not None]
        out = {"i": "thermometer", "f": C_HEAT, "t": r["n"], "v": f"{de(r['t'], 1)}°",
               "s": "Temperatur je Stunde, letzte 24 h" + (" · bitte lüften" if r["w"] else ""), "bf": C_HEAT,
               **self._bars(start, vals, lo=(min(have) - 0.5) if have else None, span_min=2.0)}
        k = [["Feuchte", f"{round(r['h'])} %" if r["h"] is not None else "–"]]
        co2 = num(get(r["cid"])) if r["cid"] else None
        if co2 is not None:
            k.append(["CO₂", f"{de(co2, 0)} ppm"])
        if have:
            k.append(["24 h", f"{de(min(have), 1)} bis {de(max(have), 1)}°"])
        out["k"] = k
        st, cur, _mp = vent_mode(self.hass)
        if st is not None and st.state not in UNAV and self.vent_target():
            out["knopf"] = [["Lüftung normal" if cur == VENT_INTENSIVE else "Lüftung intensiv", "lueftung"]]
        return out

    async def _d_room_avg(self) -> dict | None:
        K = self.climate()
        if K["t"] is None:
            return None
        rooms = K["rooms"]
        z = [f"{x['n']}: {de(x['t'], 1)}°" + (f" · {round(x['h'])} %" if x["h"] is not None else "") for x in
             sorted(rooms, key=lambda x: -x["t"])[:4]]
        return {"i": "thermometer", "f": C_HEAT, "t": "Raumklima", "v": f"{de(K['t'], 1)}°", "s": "wärmste Räume", "z": z,
                "k": [["Außen", f"{de(K['out'], 1)}°" if K["out"] is not None else "–"],
                      ["Feuchte Ø", f"{round(K['h'])} %" if K["h"] is not None else "–"], ["Lüften", ", ".join(K["vent"][:2])]]}

    def room_dot(self, cid: str) -> str:
        """Farbe des CO₂-Punkts einer Raumzeile auf der Seite Klima (Firmware ab 0.12.0), leer ohne Fühler."""
        lv = co2_level(num(self.hass.states.get(cid)) if cid else None, air_cfg(self.layout))
        return "" if lv is None else (C_OK, C_WARM, C_ALERT)[lv]

    # ---------- Wetter ----------
    def _d_weather(self) -> dict | None:
        days = self._weather["days"] if self._weather["eid"] == self.weather_eid() else []
        days = [x for x in days if isinstance(x.get("temperature"), (int, float))][:7]
        if not days:
            return None
        hi = [float(x["temperature"]) for x in days]
        lo_ = [float(x["templow"]) for x in days if isinstance(x.get("templow"), (int, float))]
        names = []
        for x in days:
            t = dt_util.parse_datetime(str(x.get("datetime") or ""))
            names.append(WEEKDAY_SHORT[dt_util.as_local(t).weekday()] if t else "")
        cond, ic = W_COND.get(str(days[0].get("condition") or ""), ("", "weather-partly-cloudy"))

        def line(x: dict) -> str:
            lo = f"{de(float(x['templow']), 0)}–" if isinstance(x.get("templow"), (int, float)) else ""
            rain = float(x.get("precipitation") or 0)
            return f"{lo}{de(float(x['temperature']), 0)}°" + (f" · {de(rain, 0 if rain >= 10 else 1)} mm" if rain >= 0.1 else "")

        return {"i": ic, "f": C_WARM, "t": "Wetter", "v": f"{de(hi[0], 0)}°", "s": f"{cond} · Höchstwerte der nächsten Tage".lstrip(" ·"),
                "bf": C_WARM, "b": scale(hi, lo=min(lo_ + hi) - 1, span_min=4.0), "bx": names, "be": 1,
                "k": [[n, line(x)] for n, x in zip(["Heute", "Morgen", names[2] if len(names) > 2 else ""], days[:3], strict=False)]}

    async def _d_forecast(self) -> dict | None:
        wh = self._pv["wh"] if self._pv["wh"] else {}
        if not wh:
            return None
        day0 = dt_util.start_of_local_day()
        vals = [wh.get((day0 + timedelta(days=1, hours=h)).timestamp()) for h in range(24)]
        tom = sum(v for v in vals if v)
        today = sum(v for t, v in wh.items() if day0.timestamp() <= t < day0.timestamp() + 86400)
        rest = sum(v for t, v in wh.items() if time.time() - 3600 < t < day0.timestamp() + 86400)
        first = next((i for i, v in enumerate(vals) if v), 6)
        last = max((i for i, v in enumerate(vals) if v), default=20)
        vals = vals[max(0, first - 1):last + 2]
        start = day0 + timedelta(days=1, hours=max(0, first - 1))
        return {"i": "solar-power-variant", "f": C_WARM, "t": "PV-Prognose", "v": f"{de(tom / 1000, 1)} kWh",
                "s": "morgen je Stunde", "bf": C_WARM, "b": scale(vals, lo=0), "bx": hour_labels(start, len(vals), 3), "be": 3,
                "k": [["Heute", f"{de(today / 1000, 1)} kWh"], ["Rest heute", f"{de(rest / 1000, 1)} kWh"],
                      ["Spitze morgen", kw(max((v or 0) for v in vals))]]}

    # ---------- Haus ----------
    def _d_alert(self, a: dict) -> dict:
        since = dt_util.as_local(dt_util.utc_from_timestamp(float(a.get("since") or time.time())))
        icon = str(a.get("icon") or "").removeprefix("mdi:")
        lvl = a.get("level")
        color = C_ALERT if lvl == "alarm" else C_WARM if lvl == "warn" else C_COOL
        status = {"neu": "offen", "quittiert": "quittiert", "stumm": "stumm"}.get(str(a.get("status")), str(a.get("status") or ""))
        knopf = []
        if a.get("status") == "neu":
            knopf.append(["Quittieren", f"alarm:ok:{a['key']}"])
        knopf.append(["1 h stumm", f"alarm:stumm:{a['key']}"])
        return {"i": icon if icon in DISPLAY_ICONS else "bell-alert", "f": color, "t": str(a.get("title") or "Meldung"),
                "v": "", "s": str(a.get("detail") or ""), "z": [f"seit {since.strftime('%H:%M')}" + ("" if since.date() == dt_util.now().date() else since.strftime(" am %d.%m."))],
                "k": [["Stufe", {"alarm": "Alarm", "warn": "Warnung", "info": "Hinweis"}.get(str(lvl), str(lvl or ""))], ["Status", status]],
                "knopf": knopf}

    def _d_appliances(self) -> dict:
        snap = self.monitor.appliances.snapshot()
        done = [r for r in snap if r.get("state") == "fertig"]
        run = [r for r in snap if r.get("state") == "laeuft"]
        z = [f"{r['name']} fertig" for r in done] + [f"{r['name']} läuft" for r in run]
        return {"i": "washing-machine", "f": C_OK if done else C_COOL, "t": "Haushaltsgeräte",
                "v": f"{len(done)} fertig" if done else f"{len(run)} läuft" if run else "Aus", "z": z or ["Kein Gerät läuft"],
                "knopf": [["Quittieren", "geraet_ok"]] if done else []}

    def _d_los(self, e: dict) -> dict:
        return {"i": e["i"], "f": e["f"], "t": "Was war los?", "v": e["z"], "s": e["t"],
                "z": ["Alle Ereignisse auf der Seite „Zeitleiste“ der Visualisierung"]}

    def _d_event(self, row: dict, ev: dict) -> dict:
        if ev["kind"] == "waste":
            return {"i": "trash-can-outline", "f": row["f"], "t": ev["title"], "v": "heute" if ev["rel"] == 0 else "morgen",
                    "s": "Müllabfuhr", "z": ["Tonne am Vorabend rausstellen"]}
        when = "ganztags" if not ev["time"] else ev["time"] + (f" bis {ev['until']}" if ev.get("until") else "")
        z = [x for x in (ev.get("loc"), *(str(ev.get("desc") or "").splitlines()[:3])) if x]
        return {"i": "calendar-clock", "f": row["f"], "t": ev["title"], "v": ("heute " if ev["rel"] == 0 else "morgen ") + when,
                "s": row.get("s", ""), "z": z}

    # ---------- Kacheln ----------
    async def _d_heat(self) -> dict | None:
        tank = self.heat_tanks()
        if not tank:
            return None
        start, H = await self.stat_hours(set(tank))
        vals = H.get(tank[0], [])
        have = [v for v in vals if v is not None]
        get = self.hass.states.get
        k = [["Oben" if i == 0 else "Unten", f"{de(v, 0)}°"] for i, e in enumerate(tank) if (v := num(get(e))) is not None]
        if have:
            k.append(["24 h oben", f"{de(min(have), 0)} bis {de(max(have), 0)}°"])
        return {"i": "radiator", "f": C_HEAT, "t": "Heizung", "v": k[0][1] if k else "–", "s": "Speicher oben je Stunde, letzte 24 h",
                "bf": C_HEAT, **self._bars(start, vals, lo=(min(have) - 2) if have else None, span_min=5.0), "k": k}

    async def _d_water(self) -> dict | None:
        meter = self.water_meter()
        st = self.hass.states.get(meter) if meter else None
        if st is None:
            return None
        unit = str(st.attributes.get("unit_of_measurement") or "")
        f = 1000.0 if unit == "m³" else 1.0 if unit == "L" else None
        start, H = await self.stat_hours({meter}, typ="change")
        vals = [None if v is None else v * (f or 1) for v in H.get(meter, [])]
        u = "L" if f else unit
        today = start + timedelta(hours=DETAIL_HOURS - 1 - dt_util.now().hour)
        t_sum = sum(v for i, v in enumerate(vals) if v and start + timedelta(hours=i) >= today)
        valve = self.water_valve()
        vs = self.hass.states.get(valve) if valve else None
        out = {"i": "water", "f": C_COOL, "t": "Wasser", "v": f"{de(t_sum, 0)} {u}", "s": "Verbrauch je Stunde, letzte 24 h",
               "bf": C_COOL, **self._bars(start, vals, lo=0),
               "k": [["24 h", f"{de(sum(v for v in vals if v), 0)} {u}"], ["Zähler", f"{de(num(st) or 0, 1)} {unit}"],
                     ["Hauptventil", ("zu" if vs.state in ("closed", "closing", "off") else "offen") if vs is not None else "–"]]}
        return out

    def _d_cams(self) -> dict | None:
        get = self.hass.states.get
        cams = self.protect().get("cameras") or []
        if not cams:
            return None
        z = []
        for c in cams[:4]:
            st = get(c)
            z.append(f"{self._cam_name(c) or c}: {'offline' if st is None or st.state == 'unavailable' else 'online'}")
        down = sum(1 for c in cams if (st := get(c)) is None or st.state == "unavailable")
        det = self._last_det
        return {"i": "cctv", "f": C_ALERT if down else C_OK, "t": "Kameras", "v": f"{down} offline" if down else "Alle online", "z": z,
                "k": [["Kameras", str(len(cams))],
                      ["Letzte Erkennung", f"{det['kind']} {dt_util.as_local(dt_util.utc_from_timestamp(det['at'])).strftime('%H:%M')}" if det else "–"]]}

    async def _d_entity(self, eid: str) -> dict | None:
        """Sensor-Kachel: Verlauf je Stunde; schaltbare Entitäten haben keine Detailansicht (Tipp schaltet)."""
        st = self.hass.states.get(eid)
        if st is None or tap_service(eid, st):
            return None
        name, room = self._short(eid)
        unit = str(st.attributes.get("unit_of_measurement") or "")
        v = num(st)
        out: dict[str, Any] = {"i": display_icon(None, eid, st), "f": C_ACCENT, "t": name, "s": room}
        if v is None:
            changed = dt_util.as_local(st.last_changed)
            out.update(v={"on": "an", "off": "aus", "open": "offen", "closed": "zu"}.get(st.state, st.state),
                       z=[f"seit {changed.strftime('%H:%M')}" + ("" if changed.date() == dt_util.now().date() else changed.strftime(" am %d.%m."))])
            return out
        typ = "change" if st.attributes.get("state_class") in ("total", "total_increasing") else "mean"
        start, H = await self.stat_hours({eid}, typ=typ)
        vals = H.get(eid, [])
        have = [x for x in vals if x is not None]
        digits = 0 if abs(v) >= 100 else 1
        out.update(v=f"{de(v, digits).removesuffix(',0')} {unit}".strip(),
                   s=" · ".join(p for p in (room, "Zunahme je Stunde" if typ == "change" else "je Stunde, letzte 24 h") if p),
                   bf=C_ACCENT, **self._bars(start, vals, lo=0 if typ == "change" or (have and min(have) >= 0 and unit in ("W", "kW", "%")) else
                                              ((min(have) - (max(have) - min(have)) * 0.1) if have else None)))
        if have:
            if typ == "change":
                out["k"] = [["24 h", f"{de(sum(have), 1)} {unit}".strip()]]
            else:
                out["k"] = [["Tief 24 h", f"{de(min(have), digits)} {unit}".strip()], ["Hoch 24 h", f"{de(max(have), digits)} {unit}".strip()],
                            ["Mittel", f"{de(sum(have) / len(have), digits)} {unit}".strip()]]
        return out

    # ---------- Seite „Einkauf“ (Firmware ab 0.12.0) ----------
    def shop_list(self) -> str | None:
        """Einkaufsliste wie shopList in modules/listen.js: eingestellt bzw. nach Namen."""
        Lc = self.layout.get("listen") or {}
        if Lc.get("enabled") is False:
            return None
        set_ = Lc.get("lists") or {}
        for st in sorted(self.hass.states.async_all("todo"), key=lambda s: str(s.name).lower()):
            if st.state == "unavailable" or set_.get(st.entity_id) in ("-", "board", "list"):
                continue
            if set_.get(st.entity_id) == "shop" or SHOP_RE.search(f"{st.name} {st.entity_id}"):
                return st.entity_id
        return None

    async def _load_shop(self, eid: str) -> None:
        res = await self.hass.services.async_call("todo", "get_items", {"entity_id": eid, "status": ["needs_action"]},
                                                  blocking=True, return_response=True)
        items = [x for x in ((res or {}).get(eid) or {}).get("items") or [] if isinstance(x, dict) and x.get("uid")]
        st = self.hass.states.get(eid)
        self._shop = {"at": time.time(), "eid": eid, "state": st.state if st else "", "items": items}

    def shop_due(self) -> str | None:
        eid = self.shop_list() if any("einkauf" in d["pages"] for d in self.displays) else None
        st = self.hass.states.get(eid) if eid else None
        S = self._shop
        if st is None:
            return None
        if S["eid"] != eid or S["state"] != st.state or time.time() - S["at"] > EINKAUF_TTL:
            return eid
        return None

    def einkauf(self) -> dict:
        """Bereich ``einkauf``: offene Einträge der Einkaufsliste, Tipp hakt ab (Ziel ``einkauf:<uid>``)."""
        eid = self.shop_list()
        if not eid:
            return {"n": "Einkauf", "p": [], "mehr": 0, "leer": "Keine Einkaufsliste gefunden"}
        items = self._shop["items"] if self._shop["eid"] == eid else []
        st = self.hass.states.get(eid)
        rows = [{"t": str(x.get("summary") or "")[:40], "s": str(x.get("description") or "").split("\n")[0][:40],
                 "ziel": f"einkauf:{x['uid']}"} for x in items[:EINKAUF_ROWS]]
        return {"n": str(st.name if st else "Einkauf")[:24], "p": rows, "mehr": max(0, len(items) - EINKAUF_ROWS),
                "leer": "Alles eingekauft"}

    async def shop_done(self, uid: str) -> None:
        eid = self._shop.get("eid")
        if not eid:
            return
        await self.hass.services.async_call("todo", "update_item", {"entity_id": eid, "item": uid, "status": "completed"},
                                            blocking=True)
        # sofort ohne den Eintrag zeigen; die neue Anzahl der Liste löst danach einen frischen Abruf aus (shop_due)
        self._shop["items"] = [x for x in self._shop["items"] if x.get("uid") != uid]
