"""Energie überwachen: Grundlast nachts, Stromfresser und PV-Ertrag gegen die Prognose (Warnregeln über alerts.py).

Grundlast: je Nacht die ruhigste Stunde zwischen 0 und 5 Uhr. Das Stundenmittel kommt aus der Langzeitstatistik:
mit Energie-Dashboard der Hausverbrauch wie dort (Netzbezug + PV + Entladen − Einspeisung − Laden je Stunde), sonst
der Hausverbrauch-Sensor der Einstellungen, zuletzt PV + Netz − Speicher (Leistungen). Kühlschrank-Zyklen glätten
sich im Stundenmittel aus. Regel „Grundlast“ (Hinweis): die letzten BASE_RECENT Nächte liegen im Schnitt mindestens
`base_pct` % und `base_w` W über dem Mittel der BASE_REF Nächte davor.

Stromfresser: Verbrauch heute und gestern der Geräte aus „Einzelne Geräte“ im Energie-Dashboard; ist dort nichts
eingetragen, die übrigen Energiezähler (kWh, Summe) mit Gerät, ohne die Zähler der Energiequellen. Die größten TOP_N.

PV-Ertrag: Ertrag seit Mitternacht (Solar-Zähler im Energie-Dashboard, sonst Stundenmittel der PV-Leistung) gegen die
Stundenprognose bis jetzt (Forecast.Solar, Solcast … über deren Energie-Plattform, wie das Energie-Dashboard).
Regel „PV-Ertrag“ (Warnung): unter `pv_pct` % der Prognose, sobald bis jetzt mindestens `pv_kwh` kWh erwartet waren;
Entwarnung erst PV_HYST Punkte darüber. „PV liefert nichts“: DEAD_MIN Minuten keine Leistung (≤ DEAD_LOW W bzw. der
Zähler steigt nicht), obwohl für die Stunde über DEAD_W W erwartet sind.
"""

from __future__ import annotations

import logging
import re
import time
from datetime import datetime, timedelta
from typing import Any

from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .energierechner import more as more_energy
from .energierechner import resolve as resolve_energy

_LOGGER = logging.getLogger(__name__)

BASE_FROM, BASE_TO = 0, 5          # Nachtfenster der Grundlast (Stunden, Ortszeit)
BASE_NIGHTS = 30                   # Verlauf auf der Karte
BASE_RECENT, BASE_REF = 3, 28      # Regel: letzte 3 Nächte gegen die 4 Wochen davor
BASE_REF_MIN = 7                   # … mit mindestens so vielen Vergleichsnächten
TOP_N = 5
TOP_TTL = 10 * 60
PV_TTL = 15 * 60                   # Ertrag und Prognose alle 15 min neu
PV_HYST = 10
DEAD_MIN, DEAD_W, DEAD_LOW = 30, 500, 10
ENERGY_UNIT = {"wh": 0.001, "kwh": 1.0, "mwh": 1000.0}
METER_CLASSES = ("total", "total_increasing")
NOT_DEVICE_RE = re.compile(r"(forecast|prognose|production_today|produktion_heute|_cost|kosten|compensation)", re.IGNORECASE)


def _num(st: State | None) -> float | None:
    if st is None:
        return None
    try:
        v = float(st.state)
    except (TypeError, ValueError):
        return None
    return v if v == v and v not in (float("inf"), float("-inf")) else None


def power_w(st: State | None) -> float | None:
    v = _num(st)
    if v is None or st is None:
        return None
    unit = st.attributes.get("unit_of_measurement") or "W"
    return v * 1000 if unit == "kW" else v * 1_000_000 if unit == "MW" else v


def kwh(st: State | None) -> float | None:
    v = _num(st)
    f = ENERGY_UNIT.get(str((st.attributes if st else {}).get("unit_of_measurement") or "").lower())
    return None if v is None or f is None else v * f


def _de(v: float, digits: int = 1) -> str:
    return f"{v:.{digits}f}".replace(".", ",")


def dash_sources(prefs: dict | None) -> dict[str, Any]:
    """Zähler aus dem Energie-Dashboard: Netzbezug, Einspeisung, PV, Speicher, Geräte (auch die neuere Form des Netzes)."""
    out: dict[str, Any] = {"imp": [], "exp": [], "solar": [], "solar_rate": [], "bat_out": [], "bat_in": [], "devices": []}
    for src in (prefs or {}).get("energy_sources") or []:
        typ = src.get("type")
        if typ == "grid":
            out["imp"] += [f["stat_energy_from"] for f in src.get("flow_from") or [] if f.get("stat_energy_from")]
            out["exp"] += [f["stat_energy_to"] for f in src.get("flow_to") or [] if f.get("stat_energy_to")]
            if src.get("stat_energy_from"):
                out["imp"].append(src["stat_energy_from"])
            if src.get("stat_energy_to"):
                out["exp"].append(src["stat_energy_to"])
        elif typ == "solar" and src.get("stat_energy_from"):
            out["solar"].append(src["stat_energy_from"])
            if src.get("stat_rate"):
                out["solar_rate"].append(src["stat_rate"])
        elif typ == "battery":
            if src.get("stat_energy_from"):
                out["bat_out"].append(src["stat_energy_from"])
            if src.get("stat_energy_to"):
                out["bat_in"].append(src["stat_energy_to"])
    for d in (prefs or {}).get("device_consumption") or []:
        if d.get("stat_consumption"):
            out["devices"].append((d["stat_consumption"], d.get("name") or ""))
    return out


def base_nights(hours: dict[float, float]) -> list[dict]:
    """Stundenmittel (W, Schlüssel = Stundenbeginn) → je Nacht die ruhigste Stunde im Nachtfenster, älteste zuerst."""
    nights: dict[str, list[float]] = {}
    for ts, w in hours.items():
        d = dt_util.as_local(dt_util.utc_from_timestamp(ts))
        if BASE_FROM <= d.hour < BASE_TO and w >= 0:
            nights.setdefault(d.date().isoformat(), []).append(w)
    # mindestens die Hälfte der Stunden, sonst ist die Nacht nicht aussagekräftig (Lücke, Neustart)
    need = max(1, (BASE_TO - BASE_FROM + 1) // 2)
    return [{"d": d, "w": round(min(v), 1)} for d, v in sorted(nights.items()) if len(v) >= need]


def base_check(nights: list[dict], today: str, pct: float, min_w: float) -> dict | None:
    """Grundlast gestiegen? Mittel der letzten Nächte gegen die davor; die jüngste Nacht muss von heute oder gestern sein."""
    if len(nights) < BASE_RECENT + BASE_REF_MIN:
        return None
    last = datetime.fromisoformat(nights[-1]["d"]).date()
    if (datetime.fromisoformat(today).date() - last).days > 1:
        return None
    recent = [n["w"] for n in nights[-BASE_RECENT:]]
    ref = [n["w"] for n in nights[-BASE_RECENT - BASE_REF:-BASE_RECENT]]
    r, b = sum(recent) / len(recent), sum(ref) / len(ref)
    if b <= 0 or r < b * (1 + pct / 100) or r - b < min_w:
        return None
    return {"recent": r, "ref": b, "pct": round((r / b - 1) * 100)}


def expected_until(wh: dict[float, float], start: float, until: float) -> float:
    """Prognose in kWh von `start` bis `until`, die angebrochene Stunde anteilig."""
    total = 0.0
    for h, v in wh.items():
        if h + 3600 <= start or h >= until:
            continue
        a, b = max(h, start), min(h + 3600, until)
        total += v * (b - a) / 3600
    return total / 1000


async def async_pv_forecast(hass: HomeAssistant) -> dict[float, float]:
    """Solarprognose je Stunde (Wh, Schlüssel = Stundenbeginn) wie im Energie-Dashboard (Forecast.Solar, Solcast …)."""
    wh: dict[float, float] = {}
    if "energy" not in hass.config.components:
        return wh
    from homeassistant.components.energy.data import async_get_manager  # noqa: PLC0415
    from homeassistant.components.energy.websocket_api import async_get_energy_platforms  # noqa: PLC0415

    platforms = await async_get_energy_platforms(hass)
    manager = await async_get_manager(hass)
    ids = [e for src in ((manager.data or {}).get("energy_sources") or []) if src.get("type") == "solar"
           for e in (src.get("config_entry_solar_forecast") or [])]
    # nichts im Energie-Dashboard verknüpft: alle Einträge der Prognose-Integrationen
    ids = ids or [e.entry_id for dom in platforms for e in hass.config_entries.async_entries(dom)]
    for entry_id in dict.fromkeys(ids):
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is None or entry.domain not in platforms:
            continue
        fc = await platforms[entry.domain](hass, entry_id)
        for k, v in ((fc or {}).get("wh_hours") or {}).items():
            t = dt_util.parse_datetime(str(k))
            if t is not None and isinstance(v, (int, float)):
                h = t.timestamp() // 3600 * 3600
                wh[h] = wh.get(h, 0.0) + float(v)
    return wh


class EnergieWacht:
    """Hält Grundlast, Stromfresser und PV-Ertrag bereit und liefert die Meldungen dazu an den Alarmmanager."""

    def __init__(self, hass: HomeAssistant, layout_fn, schedule) -> None:
        self.hass = hass
        self._layout = layout_fn
        self._schedule = schedule
        self._busy: set[str] = set()
        self.base: dict[str, Any] = {"at": 0.0, "day": "", "nights": [], "src": ""}
        self.top: dict[str, Any] = {"at": 0.0, "today": [], "yesterday": [], "src": ""}
        self.pv: dict[str, Any] = {"at": 0.0, "wh": {}, "actual": None, "upto": 0.0, "src": ""}
        self._pv_low = False                     # Regel „PV-Ertrag“ gerade aktiv (für die Entwarnung mit Abstand)
        self._dead_since: float | None = None    # seit wann keine PV-Leistung trotz Prognose
        self._meter: tuple[float, float] | None = None  # (Zählerstand kWh, Zeitpunkt des letzten Anstiegs)
        self._base_try = 0.0
        self._dash: dict | None = None           # Energie-Dashboard, zuletzt geladen (für die Prüfung ohne await)
        self.entitaeten = False                  # Sensoren Grundlast/PV-Ertrag angemeldet: auch ohne Regel laden

    # ---------- Quellen ----------
    async def _prefs(self) -> dict | None:
        if "energy" not in self.hass.config.components:
            return None
        from homeassistant.components.energy.data import async_get_manager  # noqa: PLC0415

        self._dash = (await async_get_manager(self.hass)).data
        return self._dash

    def _sensors(self) -> dict[str, Any]:
        """Leistungssensoren aus den Einstellungen (Kopfzeile, Speicher), wie energy_cfg der Displays."""
        # eingestellt, sonst die Rechen-Sensoren (getrennte Sensoren, Hausverbrauch; energierechner.py)
        r = resolve_energy(self.hass, self._layout())
        S = lambda e: e if e and self.hass.states.get(e) else ""  # noqa: E731
        m = more_energy(self.hass, self._layout(), r, self._dash)  # weitere PV-Anlagen und Akkus (zählen in den Summen mit)
        return {"pv": S(r["pv"]), "grid": S(r["grid"]), "house": S(r["house"]), "bat": S(r["bat"]),
                "grid_inv": r["grid_inv"], "bat_inv": r["bat_inv"],
                "pv_more": [e for e in m["pv_more"] if S(e)], "bat_more": [(e, i) for e, i in m["bat_more"] if S(e)]}

    async def _stats(self, ids: set[str], start: datetime, period: str, types: set[str], units: dict) -> dict:
        from homeassistant.components.recorder import get_instance  # noqa: PLC0415
        from homeassistant.components.recorder.statistics import statistics_during_period  # noqa: PLC0415

        if not ids:
            return {}
        return await get_instance(self.hass).async_add_executor_job(
            statistics_during_period, self.hass, start, None, ids, period, units, types) or {}

    @staticmethod
    def _ts(v: Any) -> float:
        return v.timestamp() if isinstance(v, datetime) else float(v) / (1000 if float(v) > 1e11 else 1)

    def _fetch(self, key: str, coro) -> None:
        if key in self._busy:
            coro.close()
            return
        self._busy.add(key)

        async def _run() -> None:
            try:
                await coro
            except Exception:  # noqa: BLE001 – Recorder oder Energie-Dashboard fehlen: dann eben ohne
                _LOGGER.debug("Energie-Überwachung: %s fehlgeschlagen", key, exc_info=True)
            finally:
                self._busy.discard(key)
                self._schedule()

        self.hass.async_create_task(_run())

    # ---------- Grundlast ----------
    async def _load_base(self) -> None:
        now = dt_util.now()
        start = dt_util.start_of_local_day(now - timedelta(days=BASE_NIGHTS + BASE_RECENT + 2))
        D = dash_sources(await self._prefs())
        hours: dict[float, float] = {}
        src = ""
        if D["imp"]:
            sign = {**{e: 1 for e in D["imp"] + D["solar"] + D["bat_out"]}, **{e: -1 for e in D["exp"] + D["bat_in"]}}
            res = await self._stats(set(sign), start, "hour", {"change"}, {"energy": "kWh"})
            got: dict[float, float] = {}
            imp_hours: set[float] = set()
            for sid, rows in res.items():
                for r in rows:
                    if r.get("change") is None:
                        continue
                    t = self._ts(r["start"])
                    got[t] = got.get(t, 0.0) + sign.get(sid, 0) * float(r["change"]) * 1000
                    if sid in D["imp"]:
                        imp_hours.add(t)
            hours = {t: max(0.0, w) for t, w in got.items() if t in imp_hours}
            src = "Energie-Dashboard"
        if not hours:
            S = self._sensors()
            if S["house"]:
                res = await self._stats({S["house"]}, start, "hour", {"mean"}, {"power": "W"})
                hours = {self._ts(r["start"]): float(r["mean"]) for r in res.get(S["house"], []) if r.get("mean") is not None}
                src = "Hausverbrauch"
            elif S["grid"]:
                bats = [(e, i) for e, i in [(S["bat"], S["bat_inv"]), *S["bat_more"]] if e]
                pvs = [e for e in (S["pv"], *S["pv_more"]) if e]
                ids = {S["grid"], *pvs, *(e for e, _i in bats)}
                res = await self._stats(ids, start, "hour", {"mean"}, {"power": "W"})
                by = {e: {self._ts(r["start"]): float(r["mean"]) for r in res.get(e, []) if r.get("mean") is not None} for e in ids}
                for t, g in by.get(S["grid"], {}).items():
                    g = -g if S["grid_inv"] else g
                    b = sum((-1 if i else 1) * by.get(e, {}).get(t, 0.0) for e, i in bats)
                    hours[t] = max(0.0, sum(max(0.0, by.get(e, {}).get(t, 0.0)) for e in pvs) + g - b)
                src = "PV + Netz − Speicher"
        self.base = {"at": time.time(), "day": now.date().isoformat(), "nights": base_nights(hours)[-BASE_NIGHTS:], "src": src}

    def _base_due(self) -> bool:
        now = dt_util.now()
        if not self.base["at"] or (not self.base["nights"] and time.time() - self.base["at"] > 600):
            return True  # noch nie geladen, oder noch keine Daten (Statistik oder Einstellungen kommen später)
        # einmal am Morgen nach dem Nachtfenster (die Stundenstatistik ist dann fertig), sonst alle 6 h
        return (self.base["day"] != now.date().isoformat() and now.hour >= BASE_TO) or time.time() - self.base["at"] > 6 * 3600

    # ---------- Stromfresser ----------
    def _auto_devices(self, D: dict) -> list[tuple[str, str]]:
        """Ohne Geräte im Energie-Dashboard: Energiezähler mit Gerät, ohne die Geräte der Energiequellen."""
        reg = er.async_get(self.hass)
        src_ids = set(D["imp"] + D["exp"] + D["solar"] + D["bat_out"] + D["bat_in"])
        S = self._sensors()
        src_ids |= {e for e in (S["pv"], S["grid"], S["house"], S["bat"], *S["pv_more"], *(e for e, _i in S["bat_more"])) if e}
        E = self._layout().get("energy") or {}  # getrennte Sensoren der Rechen-Sensoren: deren Geräte sind auch Quellen
        src_ids |= {e for e in (E.get("grid_import"), E.get("grid_export"), E.get("battery_charge"), E.get("battery_discharge")) if e}
        skip_dev = {ent.device_id for e in src_ids if (ent := reg.async_get(e)) and ent.device_id}
        out = []
        for st in self.hass.states.async_all("sensor"):
            a = st.attributes
            if a.get("device_class") != "energy" or a.get("state_class") not in METER_CLASSES or st.entity_id in src_ids:
                continue
            if NOT_DEVICE_RE.search(st.entity_id):
                continue
            ent = reg.async_get(st.entity_id)
            if ent is None or not ent.device_id or ent.device_id in skip_dev or ent.entity_category:
                continue
            out.append((st.entity_id, ""))
        return out

    async def _load_top(self) -> None:
        D = dash_sources(await self._prefs())
        devs, src = D["devices"], "Energie-Dashboard"
        if not devs:
            devs, src = self._auto_devices(D), "Energiezähler"
        names = dict(devs)
        today = dt_util.start_of_local_day()
        yday = today - timedelta(days=1)
        res = await self._stats(set(names), yday, "hour", {"change"}, {"energy": "kWh"})
        sums: dict[str, list[float]] = {}
        cut = today.timestamp()
        for sid, rows in res.items():
            s = sums.setdefault(sid, [0.0, 0.0])
            for r in rows:
                if r.get("change") is not None:
                    s[1 if self._ts(r["start"]) >= cut else 0] += max(0.0, float(r["change"]))

        def name(sid: str) -> str:
            st = self.hass.states.get(sid)
            return names.get(sid) or (st.attributes.get("friendly_name") if st else "") or sid

        def top(k: int) -> list[dict]:
            rows = sorted(((sid, v[k]) for sid, v in sums.items() if v[k] > 0.005), key=lambda x: -x[1])[:TOP_N]
            return [{"eid": sid, "name": name(sid), "kwh": round(v, 3)} for sid, v in rows]

        total = lambda k: round(sum(v[k] for v in sums.values()), 3)  # noqa: E731
        self.top = {"at": time.time(), "today": top(1), "yesterday": top(0), "sum_today": total(1),
                    "sum_yesterday": total(0), "src": src if devs else ""}

    # ---------- PV-Ertrag ----------
    async def _load_pv(self) -> None:
        wh = await async_pv_forecast(self.hass)
        start = dt_util.start_of_local_day()
        D = dash_sources(await self._prefs())
        actual, upto, src = None, time.time(), ""
        if D["solar"]:
            from homeassistant.components.recorder import get_instance  # noqa: PLC0415
            from homeassistant.components.recorder.statistics import statistic_during_period  # noqa: PLC0415

            vals = []
            for sid in D["solar"]:
                r = await get_instance(self.hass).async_add_executor_job(
                    statistic_during_period, self.hass, start, None, sid, {"change"}, {"energy": "kWh"})
                if (r or {}).get("change") is not None:
                    vals.append(float(r["change"]))
            if vals:
                actual, src = max(0.0, sum(vals)), "Energie-Dashboard"
        if actual is None and (pv := self._sensors()["pv"]):
            # Stundenmittel der PV-Leistung (W) = Wh je Stunde, alle PV-Anlagen; verglichen wird bis zum Beginn der laufenden Stunde
            pvs = {pv, *self._sensors()["pv_more"]}
            res = await self._stats(pvs, start, "hour", {"mean"}, {"power": "W"})
            rows = [r for e in pvs for r in res.get(e, []) if r.get("mean") is not None]
            actual = sum(max(0.0, float(r["mean"])) for r in rows) / 1000
            upto, src = time.time() // 3600 * 3600, "PV-Leistung"
        self.pv = {"at": time.time(), "wh": wh, "actual": actual, "upto": upto, "src": src}

    async def async_pv(self) -> None:
        """Ertrag und Prognose laden, wenn der Stand veraltet ist (auch ohne Regel „PV-Ertrag“)."""
        if time.time() - self.pv["upto"] > PV_TTL:
            await self._load_pv()

    async def async_pv_days(self, start: datetime) -> dict[str, float]:
        """PV-Ertrag in kWh je abgeschlossenem Tag ab `start` (Solar-Zähler, sonst Stundenmittel der PV-Leistung)."""
        today = dt_util.start_of_local_day().timestamp()

        async def daily(ids: list[str], col: str, units: dict, scale: float = 1.0) -> dict[str, float]:
            out: dict[str, float] = {}
            for rows in (await self._stats(set(ids), start, "hour", {col}, units)).values():
                for r in rows:
                    if r.get(col) is not None and (t := self._ts(r["start"])) < today:
                        d = dt_util.as_local(dt_util.utc_from_timestamp(t)).date().isoformat()
                        out[d] = out.get(d, 0.0) + max(0.0, float(r[col])) * scale
            return out

        pv = await daily(solar, "change", {"energy": "kWh"}) if (solar := dash_sources(await self._prefs())["solar"]) else {}
        if not pv:
            S = self._sensors()
            pv = await daily([e for e in (S["pv"], *S["pv_more"]) if e], "mean", {"power": "W"}, 0.001)
        return pv

    # ---------- Ablauf ----------
    def refresh(self, force: bool = False) -> None:
        """Vom Takt des Alarmmanagers (30 s): fällige Abfragen anstoßen."""
        b = (self._layout().get("alerts") or {}).get("builtin") or {}
        force = force or self.entitaeten
        if (force or b.get("grundlast", True)) and self._base_due() and time.time() - self._base_try > 600:
            self._base_try = time.time()  # ohne Recorder nicht in jedem Takt erneut versuchen
            self._fetch("base", self._load_base())
        if (force or b.get("pv_ertrag", True)) and time.time() - self.pv["at"] > PV_TTL:
            self.pv["at"] = time.time()
            self._fetch("pv", self._load_pv())

    async def async_info(self) -> dict:
        """Für die Karten im Panel: lädt, was fehlt oder veraltet ist, und liefert alles zusammen."""
        for due, load in ((self._base_due(), self._load_base), (time.time() - self.top["at"] > TOP_TTL, self._load_top),
                          (time.time() - self.pv["at"] > PV_TTL, self._load_pv)):
            if due:
                try:
                    await load()
                except Exception:  # noqa: BLE001 – Recorder oder Energie-Dashboard fehlen
                    _LOGGER.debug("Energie-Überwachung: %s fehlgeschlagen", load.__name__, exc_info=True)
        n = self.base["nights"]
        recent = [x["w"] for x in n[-BASE_RECENT:]]
        ref = [x["w"] for x in n[-BASE_RECENT - BASE_REF:-BASE_RECENT]]
        return {
            "base": {"nights": n, "src": self.base["src"], "from": BASE_FROM, "to": BASE_TO,
                     "recent": round(sum(recent) / len(recent), 1) if recent else None,
                     "ref": round(sum(ref) / len(ref), 1) if ref else None},
            "top": {k: v for k, v in self.top.items() if k != "at"},
            "pv": self.pv_summary(),
        }

    def pv_summary(self) -> dict:
        p = self.pv
        start = dt_util.start_of_local_day().timestamp()
        exp = expected_until(p["wh"], start, p["upto"]) if p["wh"] else None
        day = expected_until(p["wh"], start, start + 86400) if p["wh"] else None
        return {"actual": None if p["actual"] is None else round(p["actual"], 2), "expected": None if exp is None else round(exp, 2),
                "day": None if day is None else round(day, 2), "src": p["src"], "low": self._pv_low}

    # ---------- Regeln ----------
    def evaluate(self, cfg: dict, base_on: bool, pv_on: bool) -> list[tuple[str, str, str, str, str]]:
        """Meldungen: (Schlüssel, Stufe, Titel, Text, Symbol)."""
        out: list[tuple[str, str, str, str, str]] = []
        if base_on:
            hit = base_check(self.base["nights"], dt_util.now().date().isoformat(),
                             float(cfg.get("base_pct", 20)), float(cfg.get("base_w", 40)))
            if hit:
                out.append(("grundlast", "info", "Grundlast gestiegen",
                            f"nachts Ø {hit['recent']:.0f} W statt {hit['ref']:.0f} W (+{hit['pct']} %) – läuft etwas dauerhaft?",
                            "mdi:home-lightning-bolt-outline"))
        if not pv_on:
            self._pv_low, self._dead_since = False, None
            return out
        dead = self._dead_check()
        if dead:
            out.append(("pv_ertrag:tot", "warn", "PV liefert nichts",
                        f"seit {DEAD_MIN} min keine Leistung, erwartet {dead:.0f} W – Wechselrichter, Sicherung oder Schnee?",
                        "mdi:solar-power-variant-outline"))
        s = self.pv_summary()
        pct, min_kwh = float(cfg.get("pv_pct", 60)), float(cfg.get("pv_kwh", 2))
        a, e = s["actual"], s["expected"]
        if a is None or e is None or e < min_kwh:
            self._pv_low = False
        else:
            ratio = a / e * 100
            self._pv_low = ratio < (pct + PV_HYST if self._pv_low else pct)
        if self._pv_low and not dead:
            out.append(("pv_ertrag:niedrig", "warn", "PV-Ertrag zu niedrig",
                        f"heute bisher {_de(a)} von {_de(e)} kWh erwartet ({a / e * 100:.0f} %) – Schnee, Verschattung oder Störung?",
                        "mdi:solar-power-variant-outline"))
        return out

    def _dead_check(self) -> float | None:
        """Erwartete Leistung (W), wenn die Anlage seit DEAD_MIN Minuten nichts liefert, sonst None."""
        now = time.time()
        hour = now // 3600 * 3600
        want = self.pv["wh"].get(hour) or 0.0
        get = self.hass.states.get
        S = self._sensors()
        rate = S["pv"] or next((e for e in dash_sources(self._dash).get("solar_rate", []) if get(e)), "")
        idle: bool | None = None
        if rate:
            w = power_w(get(rate))
            idle = None if w is None else w <= DEAD_LOW
        else:
            meter = next((e for e in dash_sources(self._dash)["solar"] if get(e)), "")
            v = kwh(get(meter)) if meter else None
            if v is not None:
                if self._meter is None or v > self._meter[0] + 1e-6 or v < self._meter[0] - 1e-6:
                    self._meter = (v, now)
                idle = now - self._meter[1] >= DEAD_MIN * 60
                if idle and want >= DEAD_W:
                    return want
                return None
        if idle and want >= DEAD_W:
            self._dead_since = self._dead_since or now
            return want if now - self._dead_since >= DEAD_MIN * 60 else None
        self._dead_since = None
        return None
