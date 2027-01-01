"""Solarprognose an den tatsächlichen Ertrag anpassen (für Empfehlungen: Kamin-Hinweis, Start-Tipps der Haushaltsgeräte).

Je Tag gespeichert (KEEP Tage): Prognose vom Vorabend, vorhergesagte Wetterlage und tatsächlicher PV-Ertrag. Das Verhältnis
Ertrag ÷ Prognose ist ein gewichtetes Mittel: Tage zur gleichen Jahreszeit zählen mehr (SAISON, auch aus dem Vorjahr), danach
wird es je Wetterlage verfeinert (sonnig, wechselhaft, trüb, Schnee). Wenige Daten ziehen zum allgemeinen Wert bzw. zu 1;
unter MIN_TAGE Tagen gilt die Prognose unverändert. Für den Rest des heutigen Tages zählt zusätzlich, wie viel von der
Prognose heute bisher wirklich kam. Tage ganz ohne Ertrag gelten als Störung und zählen nur bei Schnee.

Solarwärme: `sun_heat` rechnet aus dem angepassten Solarstrom mit dem Verhältnis von Solarwärme zu *tatsächlichem* Solarstrom an Tagen
mit ähnlichem Ertrag (an trüben Tagen liefern Kollektoren überproportional weniger). Die Abweichung der Prognose steckt
damit nur einmal in der Rechnung.
"""

from __future__ import annotations

import logging
import math
import time
from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .energiewacht import expected_until

_LOGGER = logging.getLogger(__name__)

KEEP = 400
OFFEN = 10                 # Tage, in denen der Ertrag aus der Statistik nachgetragen wird
SAISON = 30.0              # Tage Abstand im Jahr, nach denen ein Tag nur noch 1/e zählt
ALT = 0.5                  # Gewicht von Tagen aus dem Vorjahr
MIN_TAGE = 5
K_TAGE = 2.0               # so viele Tage „Prognose stimmt“ bzw. „wie im Schnitt“ zählen mit
K_HEUTE = 2.0              # kWh, mit denen die Erfahrung gegen den heutigen Ertrag zählt
MIN_KWH = 0.3              # Tage mit weniger Prognose sagen nichts aus
AUSFALL = 0.03             # Ertrag unter … der Prognose = Störung
LO, HI = 0.1, 1.5
TTL, RETRY = 30 * 60, 5 * 60
MORGENS = 10               # ohne Prognose vom Vorabend gilt die von heute, bis … Uhr
LAGE = {"sunny": "sonnig", "clear-night": "sonnig", "partlycloudy": "wechselhaft", "windy": "wechselhaft", "windy-variant": "wechselhaft",
        "cloudy": "trüb", "fog": "trüb", "rainy": "trüb", "pouring": "trüb", "hail": "trüb", "lightning": "trüb",
        "lightning-rainy": "trüb", "snowy": "schnee", "snowy-rainy": "schnee"}


def _clamp(v: float) -> float:
    return min(HI, max(LO, v))


def verhaeltnis(tage: dict[str, dict], tag: date, wx: str) -> float | None:
    """Erwarteter Ertrag ÷ Prognose für `tag` mit Wetterlage `wx`; None = zu wenig Daten."""
    rows = []
    for d, r in tage.items():
        fc, pv, alter = r.get("fc"), r.get("pv"), (tag - date.fromisoformat(d)).days
        if fc is None or pv is None or alter <= 0 or fc < MIN_KWH or (pv < fc * AUSFALL and r.get("wx") != "schnee"):
            continue
        im_jahr = alter % 365.25
        w = math.exp(-min(im_jahr, 365.25 - im_jahr) / SAISON) * (ALT if alter > 182 else 1.0)
        rows.append((w, fc, pv, r.get("wx") or ""))
    if len([1 for r in rows if r[0] > 0.1]) < MIN_TAGE:
        return None

    def mittel(sel: list[tuple], basis: float) -> float:
        sw = sum(w for w, *_ in sel)
        if sw <= 0:
            return basis
        f = sum(w * fc for w, fc, _p, _x in sel)
        k = K_TAGE * f / sw
        return (sum(w * pv for w, _f, pv, _x in sel) + k * basis) / (f + k)

    alle = mittel(rows, 1.0)
    return _clamp(mittel([r for r in rows if r[3] == wx], alle) if wx else alle)


def heute(erfahrung: float, ist: float, soll: float, wx: str = "") -> float:
    """Verhältnis für den Rest des Tages: Erfahrung und heutiger Ertrag bis jetzt, je mehr erwartet war, desto mehr zählt heute."""
    if soll > MIN_KWH and ist < soll * AUSFALL and wx != "schnee":
        return erfahrung  # Störung der PV-Anlage
    return _clamp((ist + K_HEUTE * erfahrung) / (soll + K_HEUTE))


def sun_heat(heat: dict[str, float], pv: dict[str, float], want: float) -> float | None:
    """Solarwärme je kWh Solarstrom an einem Tag mit `want` kWh Ertrag: Tage mit ähnlichem Ertrag zählen mehr."""
    w = {d: 0.02 + math.exp(-((math.log((pv[d] + 0.5) / (want + 0.5)) / 0.5) ** 2) / 2) for d in heat.keys() & pv.keys()}
    total = sum(w[d] * pv[d] for d in w)
    return sum(w[d] * heat[d] for d in w) / total if total > 0 else None


class Solarertrag:
    """Merkt sich Prognose, Wetterlage und Ertrag je Tag und liefert das Verhältnis für heute und morgen."""

    def __init__(self, hass: HomeAssistant, monitor: Any) -> None:
        self.hass = hass
        self.monitor = monitor
        self._store: Store = Store(hass, 1, f"{DOMAIN}.solarertrag")
        self.tage: dict[str, dict] = {}
        self._next = 0.0
        self._busy = False

    async def async_load(self) -> None:
        raw = await self._store.async_load()
        if isinstance(raw, dict) and isinstance(raw.get("tage"), dict):
            self.tage = raw["tage"]

    def refresh(self) -> None:
        """Vom Takt des Alarmmanagers."""
        if self._busy or time.time() < self._next:
            return
        self._busy, self._next = True, time.time() + TTL

        async def _run() -> None:
            try:
                await self.async_update()
            except Exception:  # noqa: BLE001 – Recorder, Energie-Dashboard oder Wetter fehlen: dann eben ohne
                _LOGGER.debug("Solarertrag: Aktualisieren fehlgeschlagen", exc_info=True)
            finally:
                self._busy = False

        self.hass.async_create_task(_run())

    async def _lagen(self) -> dict[str, str]:
        """Vorhergesagte Wetterlage je Tag."""
        eid = self.monitor.weather.weather_eid()
        st = self.hass.states.get(eid) if eid else None
        if st is None or not int(st.attributes.get("supported_features") or 0) & 1:  # 1 = täglich
            return {}
        res = await self.hass.services.async_call("weather", "get_forecasts", {"entity_id": eid, "type": "daily"},
                                                  blocking=True, return_response=True)
        out = {}
        for f in ((res or {}).get(eid) or {}).get("forecast") or []:
            t = dt_util.parse_datetime(str(f.get("datetime") or ""))
            if t is not None and f.get("condition") in LAGE:
                out.setdefault(dt_util.as_local(t).date().isoformat(), LAGE[f["condition"]])
        return out

    async def async_update(self) -> None:
        E = self.monitor.energie
        await E.async_pv()
        wh = E.pv["wh"]
        if not wh:
            self._next = time.time() + RETRY  # Prognose-Integration noch nicht geladen
        else:
            try:
                lagen = await self._lagen()
            except Exception:  # noqa: BLE001 – ohne Wetterlage zählt nur die Jahreszeit
                _LOGGER.debug("Solarertrag: Wettervorhersage fehlgeschlagen", exc_info=True)
                lagen = {}
            self._merke(wh, lagen, dt_util.now())
        await self._nachtragen(dt_util.now())
        self._store.async_delay_save(lambda: {"tage": self.tage}, 60)

    def _merke(self, wh: dict[float, float], lagen: dict[str, str], now: datetime) -> None:
        """Prognose für morgen laufend überschreiben (es bleibt die vom Vorabend), für heute nur, wenn sie fehlt."""
        for n in (0, 1):
            a = dt_util.start_of_local_day(now + timedelta(days=n))
            b = dt_util.start_of_local_day(now + timedelta(days=n + 1))
            d, fc = a.date().isoformat(), expected_until(wh, a.timestamp(), b.timestamp())
            r = self.tage.get(d) or {}
            if fc > 0 and (n or ("fc" not in r and now.hour < MORGENS)):
                self.tage[d] = {"fc": round(fc, 2), "wx": lagen.get(d) or r.get("wx") or ""}

    async def _nachtragen(self, now: datetime) -> None:
        """Ertrag abgeschlossener Tage aus der Statistik (ab 1 Uhr, dann ist die letzte Stunde fertig)."""
        heute_ = now.date()
        offen = [d for d, r in self.tage.items() if "pv" not in r and 0 < (heute_ - date.fromisoformat(d)).days <= OFFEN]
        if offen and now.hour >= 1:
            pv = await self.monitor.energie.async_pv_days(dt_util.start_of_local_day(date.fromisoformat(min(offen))))
            for d in offen:
                if d in pv:
                    self.tage[d]["pv"] = round(pv[d], 2)
        weg = (heute_ - timedelta(days=KEEP)).isoformat()
        self.tage = {d: r for d, r in self.tage.items() if d >= weg}

    # ---------- Ergebnis ----------
    def faktor(self, tag: date, now: datetime | None = None) -> float | None:
        """Erwarteter Ertrag ÷ Prognose für `tag` (heute: für den Rest des Tages); None = noch keine Erfahrung."""
        now = now or dt_util.now()
        wx = (self.tage.get(tag.isoformat()) or {}).get("wx") or ""
        f = verhaeltnis(self.tage, tag, wx)
        if tag == now.date():
            p = self.monitor.energie.pv
            start = dt_util.start_of_local_day(now).timestamp()
            soll = expected_until(p["wh"], start, p["upto"]) if p["wh"] else 0.0
            # nur ein aktueller Stand von heute; ohne Erfahrung erst, wenn heute schon genug erwartet war
            if p["actual"] is not None and start < p["upto"] and now.timestamp() - p["upto"] < 2 * 3600 and (f is not None or soll >= K_HEUTE):
                return heute(1.0 if f is None else f, p["actual"], soll, wx)
        return f

    def info(self, now: datetime | None = None) -> dict:
        """Für die Tipps im Panel: Faktoren für den Rest von heute und für morgen."""
        now = now or dt_util.now()
        r = lambda v: None if v is None else round(v, 2)  # noqa: E731
        return {"today": r(self.faktor(now.date(), now)), "tomorrow": r(self.faktor(now.date() + timedelta(days=1), now))}
