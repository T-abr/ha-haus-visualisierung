"""Heizungs-Analyse für Fußbodenheizung oder Heizkörper: Raumabweichungen gegen die Außentemperatur und die Nachtpause.

Grundlage sind die Stundenmittel der Langzeitstatistik (Raumtemperatur je Innenraum, Außenfühler) der letzten DAYS
Tage. Gezählt werden nur Heiztage (Außen im Tagesmittel unter HEAT_LIMIT °C). Die Heizpause (`heating.pause_from` bis
`heating.pause_to`, Vorgabe 22–5 Uhr; gleich = keine Pause) teilt jeden Tag:
- Nacht: Auskühlung = Temperatur zu Beginn der Pause − Tiefstwert bis zum Ende der Aufheizphase.
- Aufheizen: Stunden ab Pausenende, bis der Raum wieder im Ziel ist (Soll − TOL). Nicht erreicht = kein Wert.
- Tag: mittlere Abweichung vom Soll, ab SETTLE Stunden nach Pausenende bis zum Beginn der Pause (eingeschwungen).
Soll = Zieltemperatur des Thermostats im Raum (heute), ohne Thermostat der Wohlfühlbereich 20–23 °C wie auf der
Klimaseite (Abweichung zur nächsten Grenze).

Empfehlungen (je ein Hinweis über alerts.py, Regel „heizanalyse“; die Karte auf der Klimaseite zeigt alles):
- Heizkurve: Abweichung des Hauses je Außenklasse. Bei Kälte deutlich kühler als bei mildem Wetter = steiler, umgekehrt
  flacher; überall zu kühl bzw. zu warm = Niveau verschieben (Richtwert LEVEL_PER_K K Vorlauf je K Raum).
- Pause: Aufheizen dauert im Schnitt länger als REC_MAX Stunden = früher einschalten (bei Frost ggf. nur dann);
  kühlt kaum aus und ist sofort im Ziel = Pause kann früher beginnen.
- Abgleich: Räume, die tagsüber mehr als BAL_K vom Hausmittel abweichen = Durchfluss am Heizkreisverteiler ändern
  (Fußbodenheizung) bzw. Thermostatventil/Voreinstellung (Heizkörper).

Heizungsart `heating.system` ("fbh" Vorgabe, "hk" Heizkörper) wählt die Kennwerte aus ART: Heizkörper reagieren
schneller (kürzere Einschwingzeit, Aufheizen in REC_MAX Stunden erwartet) und brauchen mehr Vorlauf je K Raum.
"""

from __future__ import annotations

import logging
import math
import time
from datetime import datetime, timedelta
from statistics import median
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

_LOGGER = logging.getLogger(__name__)

DAYS = 30
TTL = 6 * 3600                     # Statistik alle 6 h neu
HEAT_LIMIT = 15.0                  # Heiztag: Außen im Tagesmittel darunter
COMFORT = (20.0, 23.0)             # ohne Thermostat (wie COMFORT in modules/klima.js)
TOL = 0.5                          # „im Ziel“ (wie tempDev in modules/klima.js)
SETTLE = 4                         # Stunden nach Pausenende, ab denen der Tag zählt (Fußbodenheizung)
MIN_DAYS = 5                       # Heiztage für Empfehlungen
MIN_BUCKET = 2                     # Tage je Außenklasse
COVER = 0.7                        # Anteil vorhandener Stundenwerte je Abschnitt
BUCKETS = ((-99.0, 0.0, "unter 0 °C"), (0.0, 5.0, "0 bis 5 °C"), (5.0, 10.0, "5 bis 10 °C"), (10.0, HEAT_LIMIT, "über 10 °C"))
SLOPE_K = 0.7                      # Unterschied kalt/mild für „steiler/flacher“
LEVEL_K = 0.5                      # überall so weit daneben: Niveau
LEVEL_PER_K = 2.0                  # Richtwert: K Vorlauf (Niveau) je K Raumtemperatur bei Fußbodenheizung
REC_MAX = 3.0                      # Aufheizen länger als … Stunden: Pause früher beenden (Fußbodenheizung)
COOL_MIN = 0.3                     # kühlt weniger als … K aus: Pause wirkt kaum
BAL_K = 0.7                        # Abgleich: Abweichung zum Hausmittel
# Kennwerte je Heizungsart (heating.system): Einschwingen nach der Pause, Aufheizen erwartet in …, K Vorlauf je K Raum
ART = {
    "fbh": {"settle": SETTLE, "rec_max": REC_MAX, "level_per_k": LEVEL_PER_K, "name": "Fußbodenheizung"},
    "hk": {"settle": 2, "rec_max": 1.0, "level_per_k": 3.0, "name": "Heizkörper"},
}


def art(system: Any) -> dict:
    """Kennwerte der Heizungsart; Unbekanntes = Fußbodenheizung."""
    return ART.get(system if isinstance(system, str) else "", ART["fbh"])


def _r(v: float | None, d: int = 1) -> float | None:
    return None if v is None else round(v, d)


def _de(v: float, d: int = 1, sign: bool = False) -> str:
    s = f"{abs(v):.{d}f}".replace(".", ",")
    return (("+" if v > 0 else "−" if v < 0 else "±") if sign else ("−" if v < 0 else "")) + s


def deviation(t: float, soll: float | None) -> float:
    """Abweichung vom Soll; ohne Soll zur nächsten Grenze des Wohlfühlbereichs (0 innerhalb)."""
    if soll is not None:
        return t - soll
    return t - COMFORT[0] if t < COMFORT[0] else t - COMFORT[1] if t > COMFORT[1] else 0.0


def bucket_of(t_out: float) -> int:
    return next(i for i, (lo, hi, _) in enumerate(BUCKETS) if lo <= t_out < hi or (i == 0 and t_out < hi))


def _hours(start: datetime, n: int) -> list[float]:
    return [(start + timedelta(hours=k)).timestamp() for k in range(n)]


def _span(a: int, b: int) -> int:
    """Stunden von a bis b Uhr (über Mitternacht)."""
    return (b - a) % 24


def analyse_days(temps: dict[float, float], out: dict[float, float], soll: float | None, days: list[datetime],
                 pause_from: int, pause_to: int, settle: int = SETTLE) -> list[dict]:
    """Je Heiztag eines Raums: Auskühlung, Aufheizstunden, Abweichung tagsüber, Außen-Tagesmittel.

    `days` = Mitternacht (Ortszeit) der Tage, deren Tagesabschnitt ausgewertet wird; die Nacht davor gehört dazu."""
    pause = _span(pause_from, pause_to) if pause_from != pause_to else 0
    res: list[dict] = []
    for d0 in days:
        # Abschnitte in Ortszeit (Rechnen mit Uhrzeiten, die Zeitzone löst die Zeitumstellung auf)
        def at(h: float, base: datetime = d0) -> datetime:
            return base + timedelta(hours=h)

        if pause:
            p0 = at(pause_from - 24 if pause_from > pause_to else pause_from)  # Pausenbeginn (meist am Vorabend)
            p1 = at(pause_to)
            day_end = at(pause_from if pause_from > pause_to else 24)
        else:
            p0 = p1 = at(0)
            day_end = at(24)
        day_start = p1 + timedelta(hours=settle if pause else 0)
        win_out = _hours(p0, int((day_end - p0).total_seconds() // 3600))
        o = [out[t] for t in win_out if t in out]
        if len(o) < COVER * len(win_out) or not o:
            continue
        t_out = sum(o) / len(o)
        if t_out >= HEAT_LIMIT:
            continue
        day_h = _hours(day_start, max(0, int((day_end - day_start).total_seconds() // 3600)))
        dv = [deviation(temps[t], soll) for t in day_h if t in temps]
        if not day_h or len(dv) < COVER * len(day_h):
            continue
        row: dict[str, Any] = {"d": d0.date().isoformat(), "out": round(t_out, 1), "dev": round(sum(dv) / len(dv), 2),
                               "cool": None, "rec": None}
        if pause:
            start_v = temps.get(p0.timestamp())
            after = _hours(p1, int((day_end - p1).total_seconds() // 3600))
            rec = next((k for k, t in enumerate(after) if t in temps and deviation(temps[t], soll) >= -TOL), None)
            night = _hours(p0, pause + (rec if rec is not None else settle) + 1)
            nv = [temps[t] for t in night if t in temps]
            if start_v is not None and len(nv) >= COVER * len(night):
                row["cool"] = round(max(0.0, start_v - min(nv)), 2)
                row["rec"] = rec
        res.append(row)
    return res


def summarize(rows: list[dict]) -> dict:
    """Kennzahlen eines Raums aus den Tageszeilen."""
    if not rows:
        return {"n": 0}
    cool = [r["cool"] for r in rows if r["cool"] is not None]
    nights = [r for r in rows if r["cool"] is not None]
    rec = [r["rec"] for r in nights if r["rec"] is not None]
    by: dict[int, list[float]] = {}
    rec_by: dict[int, list[float]] = {}
    for r in rows:
        by.setdefault(bucket_of(r["out"]), []).append(r["dev"])
        if r["cool"] is not None:
            rec_by.setdefault(bucket_of(r["out"]), []).append(r["rec"] if r["rec"] is not None else 99)
    return {
        "n": len(rows),
        "dev": _r(sum(r["dev"] for r in rows) / len(rows), 2),
        "cool": _r(sum(cool) / len(cool), 2) if cool else None,
        "rec": _r(median(rec), 1) if rec else None,
        "reached": _r(len(rec) / len(nights), 2) if nights else None,
        "buckets": {str(i): _r(sum(v) / len(v), 2) for i, v in by.items() if len(v) >= MIN_BUCKET},
        "rec_buckets": {str(i): _r(median(v), 1) for i, v in rec_by.items() if len(v) >= MIN_BUCKET},
    }


def recommend(rooms: list[dict], pause_from: int, pause_to: int, curve: dict | None, system: str = "fbh") -> list[dict]:
    """Empfehlungen aus den Kennzahlen der Räume: [{key, title, text, icon}]; system = Heizungsart (ART)."""
    A = art(system)
    hk = A is ART["hk"]
    rec_max, per_k = A["rec_max"], A["level_per_k"]
    # Heizkörper: Thermostatventile gleichen eine falsche Kurve aus, solange sie nicht ganz offen sind
    tv = " Thermostatventile dabei weit offen lassen (Stufe 3–4), sonst regeln sie die Änderung weg." if hk else ""
    ok = [r for r in rooms if (r.get("s") or {}).get("n", 0) >= MIN_DAYS]
    out: list[dict] = []
    if not ok:
        return out
    # Hausmittel je Außenklasse (Mittel der Räume)
    house: dict[int, float] = {}
    for i in range(len(BUCKETS)):
        v = [r["s"]["buckets"][str(i)] for r in ok if str(i) in r["s"]["buckets"]]
        if v:
            house[i] = sum(v) / len(v)
    mean = sum(r["s"]["dev"] for r in ok) / len(ok)
    cold = next((house[i] for i in (0, 1) if i in house), None)
    mild = next((house[i] for i in (3, 2) if i in house), None)
    ci = next((i for i in (0, 1) if i in house), None)
    mi = next((i for i in (3, 2) if i in house), None)
    sl = curve.get("slope") if curve else None
    lv = curve.get("level") if curve else None
    step = 0.1 if sl is None or sl < 1 else 0.2
    if cold is not None and mild is not None and ci != mi and abs(mild - cold) >= SLOPE_K:
        steeper = mild > cold
        now = f" von {_de(sl)} auf {_de(round(sl + (step if steeper else -step), 2))}" if sl is not None else " um eine Stufe"
        out.append({"key": "kurve", "icon": "mdi:chart-bell-curve-cumulative",
                    "title": f"Heizkurve {'steiler' if steeper else 'flacher'} stellen",
                    "text": f"Bei {BUCKETS[ci][2]} im Schnitt {_de(cold, 1, True)} K, bei {BUCKETS[mi][2]} {_de(mild, 1, True)} K: "
                            f"Steilheit{now}, dann einige Tage beobachten.{tv}"})
    elif abs(mean) >= LEVEL_K:
        dk = round(-mean * per_k * 2) / 2
        now = f" von {_de(lv, 1, True)} auf {_de(lv + dk, 1, True)} K" if lv is not None else f" um {_de(dk, 1, True)} K"
        out.append({"key": "niveau", "icon": "mdi:arrow-up-down",
                    "title": f"Heizkurve {'anheben' if mean < 0 else 'absenken'}",
                    "text": f"Tagsüber im Schnitt {_de(mean, 1, True)} K vom Soll, unabhängig vom Wetter: Niveau{now} "
                            f"(Richtwert {_de(per_k, 0)} K Vorlauf je K Raum).{tv}"})
    # Pause
    paused = [r for r in ok if r["s"].get("cool") is not None]
    if paused and pause_from != pause_to:
        recs = [r["s"]["rec"] for r in paused if r["s"].get("rec") is not None]
        reached = sum(r["s"].get("reached") or 0 for r in paused) / len(paused)
        rec = sum(recs) / len(recs) if recs else None
        cool = sum(r["s"]["cool"] for r in paused) / len(paused)
        rb: dict[int, list[float]] = {}
        for r in paused:
            for i, v in (r["s"].get("rec_buckets") or {}).items():
                rb.setdefault(int(i), []).append(v)
        rec_cold = next((sum(rb[i]) / len(rb[i]) for i in (0, 1) if i in rb), None)
        rec_mild = next((sum(rb[i]) / len(rb[i]) for i in (3, 2) if i in rb), None)
        if reached >= 0.5 and rec is not None and rec > rec_max:
            early = max(0, math.ceil(rec - rec_max))
            if rec_cold is not None and rec_mild is not None and rec_mild <= rec_max < rec_cold:
                early = math.ceil(rec_cold - rec_max)
                out.append({"key": "pause", "icon": "mdi:clock-start", "title": "Pause bei Frost früher beenden",
                            "text": f"Bei Kälte dauert es nach {pause_to} Uhr rund {_de(rec_cold, 0)} h bis zur Solltemperatur, "
                                    f"bei mildem Wetter {_de(rec_mild, 0)} h: an kalten Tagen schon um {(pause_to - early) % 24} Uhr heizen."})
            else:
                out.append({"key": "pause", "icon": "mdi:clock-start", "title": "Heizpause früher beenden",
                            "text": f"Nach {pause_to} Uhr dauert es im Schnitt {_de(rec, 1)} h, bis die Räume wieder im Ziel sind "
                                    f"(Auskühlung {_de(cool, 1)} K): Heizung um {(pause_to - early) % 24} Uhr einschalten."})
        elif cool < COOL_MIN and rec is not None and rec <= (0 if hk else 1) and mean > -LEVEL_K:
            out.append({"key": "pause", "icon": "mdi:clock-end", "title": "Heizpause kann früher beginnen",
                        "text": f"Nachts kühlen die Räume nur {_de(cool, 1)} K aus und sind morgens gleich im Ziel: "
                                f"Pause ab {(pause_from - 1) % 24} Uhr spart Energie, ohne dass es kühl wird."})
    # Abgleich einzelner Räume gegen das Hausmittel
    if len(ok) >= 3:
        cold_r = [r for r in ok if r["s"]["dev"] - mean <= -BAL_K]
        warm_r = [r for r in ok if r["s"]["dev"] - mean >= BAL_K]
        if cold_r or warm_r:
            def names(rs: list[dict]) -> str:
                return ", ".join(f"{r['name']} ({_de(r['s']['dev'] - mean, 1, True)} K)" for r in rs)

            parts = []
            if hk:
                if cold_r:
                    parts.append("höher stellen: " + names(cold_r))
                if warm_r:
                    parts.append("niedriger: " + names(warm_r))
                out.append({"key": "abgleich", "icon": "mdi:radiator", "title": "Heizkörper angleichen",
                            "text": "Thermostatventil bzw. Soll " + "; ".join(parts) + " gegenüber dem Hausmittel. "
                                    "Bleibt ein Raum trotz offenem Ventil zu kühl: Voreinstellung am Ventil erhöhen "
                                    "(hydraulischer Abgleich) und Heizkörper entlüften."})
            else:
                if cold_r:
                    parts.append("mehr Durchfluss: " + names(cold_r))
                if warm_r:
                    parts.append("weniger: " + names(warm_r))
                out.append({"key": "abgleich", "icon": "mdi:valve", "title": "Heizkreise abgleichen",
                            "text": "Am Heizkreisverteiler " + "; ".join(parts) + " gegenüber dem Hausmittel."})
    return out


def curve_params(hass: HomeAssistant, layout: dict) -> dict | None:
    """Steilheit und Niveau der Heizkurve: Sensor der Einstellungen bzw. erkannt (Attribute slope/level), sonst Handwerte."""
    H = layout.get("heating") or {}
    if H.get("manual_curve"):
        M = H.get("manual") or {}
        return {"slope": float(M.get("slope", 0.3)), "level": float(M.get("level", 0))}
    cands = [H.get("curve")] if H.get("curve") else []
    cands += [s.entity_id for s in hass.states.async_all("sensor") if "slope" in s.attributes
              and ("curve" in s.attributes or "heating_limit" in s.attributes)]
    for e in cands:
        st = hass.states.get(e) if e else None
        try:
            if st is not None and st.attributes.get("slope") is not None:
                return {"slope": float(st.attributes["slope"]), "level": float(st.attributes.get("level") or 0), "entity": e}
        except (TypeError, ValueError):
            continue
    return None


class HeizAnalyse:
    """Lädt die Statistik, rechnet die Kennzahlen und liefert Empfehlungen (Karte und Hinweise)."""

    def __init__(self, hass: HomeAssistant, monitor: Any, schedule) -> None:
        self.hass = hass
        self.monitor = monitor
        self._schedule = schedule
        self.data: dict = {"at": 0.0, "rooms": [], "recs": [], "outdoor": "", "days": 0}
        self._busy = False
        self._try = 0.0

    def _system(self) -> str:
        return "hk" if (self.monitor.layout.get("heating") or {}).get("system") == "hk" else "fbh"

    def _cfg(self) -> tuple[int, int]:
        H = self.monitor.layout.get("heating") or {}
        try:
            return int(H.get("pause_from", 22)) % 24, int(H.get("pause_to", 5)) % 24
        except (TypeError, ValueError):
            return 22, 5

    def _rooms(self) -> list[tuple[str, str, str, float | None]]:
        """(Bereich, Name, Temperaturfühler, Soll) der beheizten Innenräume."""
        get = self.hass.states.get
        out = []
        for r in self.monitor._rooms:
            if not r.indoor or r.frost or not r.temp_id:
                continue
            soll = None
            for c in r.groups.get("climate", []):
                st = get(c)
                v = st and (st.attributes.get("temperature") if st.attributes.get("temperature") is not None else st.attributes.get("target_temp_low"))
                if isinstance(v, (int, float)):
                    soll = float(v)
                    break
            out.append((r.area_id, r.name, r.temp_id, soll))
        return out

    async def _load(self) -> None:
        from homeassistant.components.recorder import get_instance  # noqa: PLC0415
        from homeassistant.components.recorder.statistics import statistics_during_period  # noqa: PLC0415

        pf, pt = self._cfg()
        system = self._system()
        settle = art(system)["settle"]
        rooms = self._rooms()
        outdoor = self.monitor._outdoor.get("temperature", "")
        today = dt_util.start_of_local_day()
        start = today - timedelta(days=DAYS + 1)
        res: dict = {}
        ids = {t for _a, _n, t, _s in rooms} | ({outdoor} if outdoor else set())
        if ids and outdoor:
            res = await get_instance(self.hass).async_add_executor_job(
                statistics_during_period, self.hass, start, None, ids, "hour", {"temperature": "°C"}, {"mean"}) or {}

        def series(e: str) -> dict[float, float]:
            return {self._ts(r["start"]): float(r["mean"]) for r in res.get(e, []) if r.get("mean") is not None}

        out = series(outdoor) if outdoor else {}
        # Tage bis gestern; heute nur, wenn die Pause schon vorbei und der Tagesabschnitt eingeschwungen ist (nicht
        # verlässlich) – daher ohne heute
        days = [dt_util.start_of_local_day(today - timedelta(days=k)) for k in range(DAYS, 0, -1)]
        rows = []
        for area, name, tid, soll in rooms:
            s = summarize(analyse_days(series(tid), out, soll, days, pf, pt, settle)) if out else {"n": 0}
            rows.append({"area": area, "name": name, "eid": tid, "soll": soll, "s": s})
        curve = curve_params(self.hass, self.monitor.layout)
        self.data = {"at": time.time(), "rooms": rows, "recs": recommend(rows, pf, pt, curve, system), "outdoor": outdoor,
                     "days": max((r["s"].get("n", 0) for r in rows), default=0), "pause": [pf, pt], "curve": curve,
                     "house": self._house(rows), "system": system, "settle": settle}

    @staticmethod
    def _house(rows: list[dict]) -> dict:
        ok = [r["s"] for r in rows if r["s"].get("n", 0) >= MIN_DAYS]
        b = {}
        for i in range(len(BUCKETS)):
            v = [s["buckets"][str(i)] for s in ok if str(i) in s.get("buckets", {})]
            if v:
                b[str(i)] = round(sum(v) / len(v), 2)
        return {"buckets": b, "labels": [x[2] for x in BUCKETS]}

    @staticmethod
    def _ts(v: Any) -> float:
        return v.timestamp() if isinstance(v, datetime) else float(v) / (1000 if float(v) > 1e11 else 1)

    def refresh(self, force: bool = False) -> None:
        """Vom Takt des Alarmmanagers: Statistik alle TTL neu (nur mit eingeschalteter Regel bzw. force)."""
        b = (self.monitor.layout.get("alerts") or {}).get("builtin") or {}
        if not (force or b.get("heizanalyse", True)) or self._busy:
            return
        if time.time() - self.data["at"] < TTL or time.time() - self._try < 600:
            return
        self._try = time.time()
        self._busy = True

        async def _run() -> None:
            try:
                await self._load()
            except Exception:  # noqa: BLE001 – ohne Recorder eben ohne Analyse
                _LOGGER.debug("Heizungs-Analyse fehlgeschlagen", exc_info=True)
            finally:
                self._busy = False
                self._schedule()

        self.hass.async_create_task(_run())

    async def async_info(self, force: bool = False) -> dict:
        """Für die Karte: lädt neu, wenn veraltet (oder force), und liefert Kennzahlen und Empfehlungen."""
        if force or time.time() - self.data["at"] > TTL:
            try:
                await self._load()
            except Exception:  # noqa: BLE001
                _LOGGER.debug("Heizungs-Analyse fehlgeschlagen", exc_info=True)
        d = {k: v for k, v in self.data.items() if k != "at"}
        d["min_days"], d["heat_limit"] = MIN_DAYS, HEAT_LIMIT
        d.setdefault("pause", list(self._cfg()))
        d.setdefault("system", self._system())
        d.setdefault("settle", art(d["system"])["settle"])
        return d

    def evaluate(self, on: bool) -> list[tuple[str, str, str, str]]:
        """Hinweise: (Schlüssel, Titel, Text, Symbol)."""
        if not on:
            return []
        return [(f"heizanalyse:{r['key']}", r["title"], r["text"], r["icon"]) for r in self.data.get("recs", [])]
