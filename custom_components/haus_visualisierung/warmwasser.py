"""Warmwasser-Reichweite („reicht für etwa 3 Duschen“) und Hinweis, ob sich der Kamin heute lohnt.

Reichweite: Der Speicher wird in Schichten geteilt (je Fühler eine, mindestens drei). Trinkwasser läuft durch eine
Rohrschlange bzw. Frischwasserstation von unten nach oben und nimmt in jeder Schicht denselben Anteil des
Temperaturunterschieds auf. Dieser Anteil ist so gewählt, dass ein üblich geschichteter Speicher mit `ww.min` °C oben
(Mitte 15 K, unten 20 K kühler) gerade noch WARM °C liefert. Gezählt werden Duschen (`ww.dusche` Liter mit WARM °C), bis oben weniger herauskommt; Nachheizen ist
nicht eingerechnet. Gibt es nur Fühler in der Mitte oder unten, gilt oben mindestens `ww.gas` (so warm hält die Therme
den Speicher dort, gemessen mit ihrem eigenen Fühler), bis ein Fühler oben dazukommt.

Hinweis: verglichen wird der Zeitraum bis morgen END_H Uhr.
- Vorrat: Wärme im Speicher über der Temperatur, ab der nachgeheizt wird (`ww.gas`, 0 = keine Nachheizung, dann `ww.min`).
- Bedarf: mittlere Abkühlung des Speichers in Stunden ohne Aufheizen (DAYS_USE Tage Stundenstatistik; enthält
  Warmwasser, Heizung und Verluste), mindestens `ww.bedarf` Duschen am Tag.
- Sonne: Solarstrom-Prognose, angepasst an den tatsächlichen Ertrag (solarertrag.py: Wetterlage, Jahreszeit, heute bisher),
  × Solarwärme je kWh Solarstrom an Tagen mit ähnlichem Ertrag (letzte DAYS_SUN Tage, Statistik der Solarleistung).
Reicht der Vorrat: „vorrat“, mit Sonne: „sonne“, sonst „kamin“. Ohne Kamin gibt es nur die Reichweite. Regel „kamin“
(Vorgabe aus) meldet „Kamin lohnt sich heute“ zwischen PUSH_FROM und PUSH_TO Uhr.
"""

from __future__ import annotations

import logging
import re
import time
from datetime import datetime, timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .const import DEFAULT_LAYOUT
from .energiewacht import async_pv_forecast, expected_until
from .erkennung import labelled
from .solarertrag import sun_heat

_LOGGER = logging.getLogger(__name__)

WARM, COLD = 40.0, 10.0            # °C an der Dusche, Kaltwasser
KWH = 1.163 / 1000                 # kWh je Liter und K
MAX_SHOWERS = 20
END_H = 18                         # „bis morgen Abend“
DAYS_USE, DAYS_SUN = 10, 21
MIN_HOURS = 24                     # Stunden ohne Aufheizen, ab denen der Verbrauch gilt
MIN_SUN_DAYS, MIN_PV = 5, 5.0      # Tage bzw. kWh Solarstrom, ab denen das Verhältnis gilt
TTL = 2 * 3600
PUSH_FROM, PUSH_TO = 14, 20
# wie TANK_RE/STOVE_RE in modules/technik.js
TANK_RE = re.compile(r"(speicher|puffer|boiler|tank)", re.I)
STOVE_RE = re.compile(r"(kamin|ofen|stove|holz)", re.I)
TOP_RE = re.compile(r"(oben|top|ober)", re.I)
LOW_RE = re.compile(r"(mitte|middle|mid|unten|bottom|unter)", re.I)
SOLL_RE = re.compile(r"(soll|target)", re.I)


def layers(temps: list[float]) -> list[float]:
    """Schichten von oben nach unten (warm schwimmt oben), mindestens drei."""
    t = sorted(temps, reverse=True)
    if len(t) == 1:
        return t * 3
    if len(t) == 2:
        return [t[0], (t[0] + t[1]) / 2, t[1]]
    return t


def _out(t: list[float], eff: float) -> tuple[float, list[float]]:
    """Auslauftemperatur und Erwärmung des Trinkwassers je Schicht (von unten nach oben)."""
    w, rise = COLD, [0.0] * len(t)
    for i in range(len(t) - 1, -1, -1):
        rise[i] = max(0.0, t[i] - w) * eff
        w += rise[i]
    return w, rise


def transfer(tmin: float, n: int) -> float:
    """Anteil je Schicht, bei dem ein Speicher mit `tmin` °C oben (Mitte −15 K, unten −20 K) gerade WARM °C liefert."""
    lo, hi = 0.0, 1.0
    for _ in range(25):
        mid = (lo + hi) / 2
        if _out([tmin, tmin - 15, tmin - 20], mid)[0] < WARM:
            lo = mid
        else:
            hi = mid
    return 1 - (1 - hi) ** (3 / n)  # mehr Fühler = dünnere Schichten


def showers(temps: list[float], liter: float, per: float, tmin: float) -> int:
    """Zahl der vollen Duschen, bis der Speicher kein Wasser mit WARM °C mehr liefert (höchstens MAX_SHOWERS)."""
    if not temps or liter <= 0:
        return 0
    t = layers(temps)
    vol = liter / len(t)
    eff = transfer(max(tmin, WARM + 1), len(t))
    step, n = 0.25, 0.0
    while n < MAX_SHOWERS:
        w, rise = _out(t, eff)
        if w < WARM or t[0] < tmin:
            break
        flow = step * per * (WARM - COLD) / (w - COLD)  # Rest mischt die Armatur kalt dazu
        t = sorted((x - flow * r / vol for x, r in zip(t, rise, strict=True)), reverse=True)
        n += step
    return int(n)


def heat_above(temps: list[float], liter: float, ref: float) -> float:
    """Wärme in kWh über der Temperatur `ref`."""
    t = layers(temps) if temps else []
    return sum(max(0.0, x - ref) for x in t) * liter / len(t) * KWH if t else 0.0


def drain_per_hour(series: list[dict[float, float]], liter: float) -> float | None:
    """Mittlere Wärmeabgabe in kW aus den Stunden, in denen der Speicher nicht wärmer wird; None = zu wenig Daten."""
    if not series:
        return None
    common = set(series[0]).intersection(*series[1:])
    mean = {t: sum(layers([s[t] for s in series])) / max(3, len(series)) for t in common}
    d = [mean[t] - mean[t + 3600] for t in mean if t + 3600 in mean]
    d = [x for x in d if x >= 0]
    return sum(d) / len(d) * liter * KWH if len(d) >= MIN_HOURS else None


def sun_factor(heat: dict[str, float], pv: dict[str, float]) -> float | None:
    """Solarwärme je kWh Solarstrom aus gemeinsamen Tagen."""
    days = heat.keys() & pv.keys()
    total = sum(pv[d] for d in days)
    return sum(heat[d] for d in days) / total if len(days) >= MIN_SUN_DAYS and total >= MIN_PV else None


def advise(reserve: float, need: float, sun: float | None) -> str:
    return "vorrat" if reserve >= need else "sonne" if reserve + (sun or 0.0) >= need else "kamin"


class Warmwasser:
    """Sucht die Fühler, lädt Statistik und Prognose und liefert Reichweite, Hinweis und Meldung."""

    def __init__(self, hass: HomeAssistant, monitor: Any, schedule) -> None:
        self.hass = hass
        self.monitor = monitor
        self._schedule = schedule
        self._at = 0.0
        self._key: tuple = ()
        self._busy = False
        self._drain: float | None = None
        self._factor: float | None = None
        self._heat: dict[str, float] = {}  # Solarwärme und Solarstrom je Tag (kWh)
        self._pv: dict[str, float] = {}
        self._wh: dict[float, float] = {}

    def _cfg(self) -> tuple[dict, dict]:
        H = {**DEFAULT_LAYOUT["heating"], **(self.monitor.layout.get("heating") or {})}
        return H, {**DEFAULT_LAYOUT["heating"]["ww"], **(H.get("ww") or {})}

    def _active(self, H: dict) -> bool:
        return H.get("enabled") is not False and (H.get("parts") or {}).get("ww") is not False

    def _sources(self, H: dict) -> dict[str, Any]:
        """Speicherfühler, Kamin, Solarleistung: Einstellungen → Solarthermie → Label → Name."""
        from .display import st_entities  # noqa: PLC0415 – display lädt alerts, alerts lädt dieses Modul

        get = self.hass.states.get
        S = st_entities(self.hass)
        status = get(S["status"]) if S.get("status") else None
        src = (status.attributes.get("anlage_entities") or {}) if status else {}
        ok = lambda e: e if isinstance(e, str) and e and get(e) else ""  # noqa: E731

        def by_name(rx: re.Pattern) -> list[str]:
            return [s.entity_id for s in self.hass.states.async_all("sensor")
                    if s.attributes.get("device_class") == "temperature"
                    and rx.search(n := f"{s.entity_id} {s.attributes.get('friendly_name') or ''}") and not SOLL_RE.search(n)]

        def temp(label: str) -> list[str]:
            return [e for e in labelled(self.hass, label, ("sensor",))
                    if (s := get(e)) and s.attributes.get("device_class") == "temperature"]

        tank = ([e for e in H.get("tank") or [] if ok(e)] or [e for k in ("top", "middle", "bottom") if (e := ok(src.get(f"tank_{k}")))]
                or temp("haus_speicher") or by_name(TANK_RE))
        # oben fehlt: nur Fühler, die nach Rolle bzw. Name in der Mitte oder unten sitzen
        names = [f"{e} {get(e).attributes.get('friendly_name') or ''}" for e in tank]
        keys = {src.get(f"tank_{k}"): k for k in ("top", "middle", "bottom") if src.get(f"tank_{k}")}
        pos = [keys.get(e) or ("top" if TOP_RE.search(n) else "low" if LOW_RE.search(n) else "") for e, n in zip(tank, names, strict=True)]
        no_top = bool(pos) and all(p in ("middle", "bottom", "low") for p in pos)
        stove = fire = ""
        if (H.get("parts") or {}).get("stove") is not False:
            fire = ok(S.get("fireplace"))
            stove = ok(H.get("stove")) or ok(src.get("fireplace_temp")) or next(iter(temp("haus_kamin") or by_name(STOVE_RE)), "")
        return {"tank": tank, "no_top": no_top, "stove": stove, "fire": fire, "solar": ok(H.get("solar_power")) or ok(S.get("solar_power"))}

    # ---------- Statistik und Prognose ----------
    async def _load(self, q: dict, liter: float) -> None:
        E = self.monitor.energie
        today = dt_util.start_of_local_day()
        day = lambda r: dt_util.as_local(dt_util.utc_from_timestamp(E._ts(r["start"]))).date().isoformat()  # noqa: E731

        async def daily(ids: list[str], col: str, units: dict, scale: float = 1.0) -> dict[str, float]:
            out: dict[str, float] = {}
            res = await E._stats(set(ids), today - timedelta(days=DAYS_SUN), "hour", {col}, units)
            for rows in res.values():
                for r in rows:
                    if r.get(col) is not None and E._ts(r["start"]) < today.timestamp():
                        out[day(r)] = out.get(day(r), 0.0) + max(0.0, float(r[col])) * scale
            return out

        res = await E._stats(set(q["tank"]), today - timedelta(days=DAYS_USE), "hour", {"mean"}, {"temperature": "°C"})
        series = [{E._ts(r["start"]): float(r["mean"]) for r in res.get(e, []) if r.get("mean") is not None} for e in q["tank"]]
        self._drain = drain_per_hour([s for s in series if s], liter)
        self._factor, self._wh = None, {}
        if not q["solar"]:
            return
        heat = await daily([q["solar"]], "mean", {"power": "kW"})
        pv = await E.async_pv_days(today - timedelta(days=DAYS_SUN))
        self._heat, self._pv = heat, pv
        self._factor = sun_factor(heat, pv)
        if self._factor is not None:
            self._wh = await async_pv_forecast(self.hass)

    async def _ensure(self) -> None:
        """Lädt neu, wenn veraltet oder die Quellen gewechselt haben."""
        H, W = self._cfg()
        q = self._sources(H)
        key = (tuple(q["tank"]), q["solar"], W["liter"])
        if self._busy or not q["tank"] or (key == self._key and time.time() - self._at < TTL):
            return
        self._busy, self._key, self._at = True, key, time.time()
        try:
            await self._load(q, W["liter"])
        except Exception:  # noqa: BLE001 – ohne Recorder oder Prognose eben ohne
            _LOGGER.debug("Warmwasser: Statistik fehlgeschlagen", exc_info=True)
        finally:
            self._busy = False

    def refresh(self) -> None:
        """Vom Takt des Alarmmanagers; nur mit eingeschalteter Regel (die Karte lädt selbst)."""
        b = (self.monitor.layout.get("alerts") or {}).get("builtin") or {}
        if not b.get("kamin") or self._busy or time.time() - self._at < TTL or not self._active(self._cfg()[0]):
            return

        async def _run() -> None:
            await self._ensure()
            self._schedule()

        self.hass.async_create_task(_run())

    # ---------- Ergebnis ----------
    def _sun(self, now: datetime, end: datetime) -> tuple[float, float | None] | None:
        """Erwartete Solarwärme bis `end` in kWh und das Verhältnis Ertrag ÷ Prognose für morgen; None ohne Prognose."""
        if not self._wh or self._factor is None:
            return None
        ertrag, total, f = self.monitor.ertrag, 0.0, None
        for n in (0, 1):
            a, b = (dt_util.start_of_local_day(now + timedelta(days=k)) for k in (n, n + 1))
            f = ertrag.faktor(a.date(), now)
            k = 1.0 if f is None else f
            day = expected_until(self._wh, a.timestamp(), b.timestamp()) * k
            part = expected_until(self._wh, max(a, now).timestamp(), min(b, end).timestamp()) * k
            per = sun_heat(self._heat, self._pv, day)
            total += part * (self._factor if per is None else per)
        return total, f

    def info(self, now: datetime | None = None) -> dict:
        """{showers, more, gas, hint}; leer ohne Speicherfühler. hint = {state, title, text, …} nur mit Kamin."""
        from .alerts import is_on, num  # noqa: PLC0415

        H, W = self._cfg()
        if not self._active(H):
            return {}
        get = self.hass.states.get
        q = self._sources(H)
        temps = [v for e in q["tank"] if (v := num(get(e))) is not None]
        if not temps:
            return {}
        top = max(W["gas"], *temps) if q["no_top"] and W["gas"] else None
        if top is not None:
            temps = [top, *temps]
        n = showers(temps, W["liter"], W["dusche"], W["min"])
        out: dict[str, Any] = {"showers": n, "more": n >= MAX_SHOWERS, "gas": W["gas"], "top": top, "hint": None}
        if not (q["stove"] or q["fire"]):
            return out
        now = now or dt_util.now()
        end = dt_util.start_of_local_day(now + timedelta(days=1)) + timedelta(hours=END_H)
        hours = (end - now).total_seconds() / 3600
        rate = max(self._drain or 0.0, W["bedarf"] * W["dusche"] * (WARM - COLD) * KWH / 24)
        need = rate * hours
        reserve = heat_above(temps, W["liter"], W["gas"] or W["min"])
        sun, ratio = self._sun(now, end) or (None, None)
        st = num(get(q["stove"])) if q["stove"] else None
        burning = bool(q["fire"] and is_on(get(q["fire"]))) or (st is not None and st >= H["stove_hot"])
        state = "heizt" if burning else advise(reserve, need, sun)
        miss = need - reserve - (sun or 0.0)
        kwh = lambda v: f"{max(1, round(v))} kWh"  # noqa: E731
        title, text = {
            "heizt": ("Kamin heizt gerade", "Er lädt den Speicher."),
            "vorrat": ("Vorrat reicht bis morgen Abend", f"Bedarf etwa {kwh(need)}, im Speicher {kwh(reserve)}."),
            "sonne": ("Morgen reicht die Sonne", f"Erwartet werden etwa {kwh(sun or 0)} Solarwärme bis morgen Abend."),
            "kamin": ("Kamin lohnt sich heute", f"Bis morgen Abend fehlen etwa {kwh(miss)}" + (", sonst wird nachgeheizt." if W["gas"] else ".")
                      + ("" if sun is not None else " Ohne Solarprognose gerechnet.")),
        }[state]
        if state in ("sonne", "kamin") and ratio is not None and abs(ratio - 1) >= 0.1:
            text += f" Für morgen mit etwa {round(ratio * 100)} % der Solarprognose gerechnet."
        out["hint"] = {"state": state, "title": title, "text": text, "reserve": round(reserve, 1), "need": round(need, 1),
                       "sun": None if sun is None else round(sun, 1), "learned": self._drain is not None}
        return out

    async def async_info(self) -> dict:
        """Für die Karten im Panel: lädt Statistik und Prognose, wenn veraltet."""
        if self._active(self._cfg()[0]):
            await self._ensure()
        return self.info()

    def evaluate(self, on: bool, now: datetime | None = None) -> list[tuple[str, str, str, str]]:
        """Meldung am Nachmittag: (Schlüssel, Titel, Text, Symbol); erst wenn der Verbrauch aus der Statistik bekannt ist."""
        now = now or dt_util.now()
        if not on or self._drain is None or not PUSH_FROM <= now.hour < PUSH_TO:
            return []
        h = self.info(now).get("hint")
        return [("kamin", h["title"], h["text"], "mdi:fireplace")] if h and h["state"] == "kamin" else []
