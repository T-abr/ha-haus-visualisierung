"""Solarprognose an den tatsächlichen Ertrag anpassen (solarertrag.py)."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.util import dt as dt_util
from test_push import _setup

from custom_components.haus_visualisierung.solarertrag import heute, sun_heat, verhaeltnis

TAG = date(2027, 1, 20)


def _tage(n: int, quote: float, wx: str = "trüb", ab: int = 1, fc: float = 10.0) -> dict:
    return {(TAG - timedelta(days=ab + i)).isoformat(): {"fc": fc, "pv": fc * quote, "wx": wx} for i in range(n)}


def test_verhaeltnis() -> None:
    assert verhaeltnis(_tage(4, 0.5), TAG, "trüb") is None
    # wenige Tage: vorsichtig, viele Tage: nahe am gemessenen Verhältnis
    wenig, viel = verhaeltnis(_tage(5, 0.5), TAG, "trüb"), verhaeltnis(_tage(40, 0.5), TAG, "trüb")
    assert 0.5 < viel < 0.53 < wenig < 0.75
    # je Wetterlage getrennt; unbekannte Lage = Schnitt
    t = {**_tage(10, 0.4), **_tage(10, 1.0, "sonnig", 11)}
    trueb, sonnig, offen = (verhaeltnis(t, TAG, w) for w in ("trüb", "sonnig", ""))
    assert trueb < 0.55 < offen < 0.8 < sonnig
    # Jahreszeit: der Sommer zählt im Januar kaum, der letzte Januar schon
    assert verhaeltnis({**_tage(10, 0.5), **_tage(30, 1.2, ab=170)}, TAG, "trüb") == pytest.approx(verhaeltnis(_tage(10, 0.5), TAG, "trüb"), abs=0.03)
    assert verhaeltnis(_tage(20, 0.5, ab=356), TAG, "trüb") < 0.65
    # Störung zählt nicht, Schnee auf den Modulen schon; der Tag selbst und offene Tage nie
    assert verhaeltnis(_tage(10, 0.0), TAG, "trüb") is None
    assert verhaeltnis(_tage(10, 0.0, "schnee"), TAG, "schnee") < 0.2
    assert verhaeltnis({TAG.isoformat(): {"fc": 5, "wx": ""}, **{k: {"fc": 9, "wx": ""} for k in _tage(9, 1)}}, TAG, "") is None


def test_heute_und_solarwaerme() -> None:
    assert heute(0.8, 0, 0) == pytest.approx(0.8)
    assert heute(1.0, 2, 10) < 0.4 and heute(0.9, 0.0, 5) == 0.9 and heute(0.9, 0.0, 5, "schnee") < 0.4
    # trübe Tage: 2 kWh Strom, kaum Wärme; sonnige: 20 kWh Strom, 10 kWh Wärme
    pv = {f"d{i}": 2.0 if i % 2 else 20.0 for i in range(20)}
    heat = {d: 0.1 if v < 5 else 10.0 for d, v in pv.items()}
    assert sun_heat(heat, pv, 2) < 0.3 and sun_heat(heat, pv, 20) == pytest.approx(0.5, abs=0.02)
    assert sun_heat({}, pv, 2) is None


async def test_lernen_und_anwenden(hass: HomeAssistant, freezer) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to(datetime(2027, 1, 19, 20, 0, tzinfo=ZoneInfo("Europe/Berlin")))
    monitor = await _setup(hass)
    S, E = monitor.ertrag, monitor.energie
    monitor._outdoor["weather"] = "weather.zuhause"
    hass.states.async_set("weather.zuhause", "cloudy", {"supported_features": 1})
    hass.services.async_register("weather", "get_forecasts", lambda c: {"weather.zuhause": {"forecast": [
        {"datetime": "2027-01-19T11:00:00+00:00", "condition": "sunny"}, {"datetime": "2027-01-20T11:00:00+00:00", "condition": "rainy"}]}},
        supports_response=SupportsResponse.ONLY)
    h = lambda tag, std: datetime(2027, 1, tag, std, tzinfo=ZoneInfo("Europe/Berlin")).timestamp()  # noqa: E731
    wh, pv_days = {h(19, 12): 8000.0, h(20, 11): 3000.0, h(20, 12): 6000.0}, {}

    async def lade() -> None:
        E.pv.update(wh=wh, actual=1.0, upto=dt_util.utcnow().timestamp())

    async def tage(start) -> dict:
        return pv_days

    E._load_pv, E.async_pv_days = lade, tage
    E.pv["upto"] = 0.0
    S.tage = {}
    await S.async_update()
    assert S.tage == {"2027-01-20": {"fc": 9.0, "wx": "trüb"}}  # abends nur noch morgen
    # am Tag selbst bleibt die Prognose vom Vorabend, danach kommt der Ertrag dazu
    freezer.move_to(datetime(2027, 1, 20, 12, 0, tzinfo=ZoneInfo("Europe/Berlin")))
    wh[h(20, 12)] = 1000.0
    await S.async_update()
    assert S.tage["2027-01-20"] == {"fc": 9.0, "wx": "trüb"}
    # heute: 1 von 3 kWh bis jetzt; ohne Erfahrung zählt das, für morgen gibt es noch nichts
    assert S.info() == {"today": 0.6, "tomorrow": None}
    S.tage.update({k: v for k, v in _tage(10, 0.5).items()})
    assert 0.3 < S.info()["today"] < 0.55 and 0.5 < S.info()["tomorrow"] < 0.7
    pv_days["2027-01-20"] = 4.123
    freezer.move_to(datetime(2027, 1, 21, 2, 0, tzinfo=ZoneInfo("Europe/Berlin")))
    await S.async_update()
    assert S.tage["2027-01-20"]["pv"] == 4.12

    # Kamin-Hinweis: dieselbe Prognose bringt nach Erfahrung nur etwa die Hälfte Solarwärme (Abweichung nur einmal gerechnet)
    ww, now = monitor.warmwasser, dt_util.now()
    ende = now + timedelta(hours=40)
    ww._wh = {(dt_util.start_of_local_day(now) + timedelta(days=1, hours=11)).timestamp(): 10000.0}
    ww._factor, ww._heat, ww._pv = 0.5, {"a": 5.0}, {"a": 10.0}
    sonne, f = ww._sun(now, ende)
    assert 0.45 < f < 0.7 and sonne == pytest.approx(10 * f * 0.5)
    S.tage = {}
    assert ww._sun(now, ende) == (pytest.approx(5.0), None)
