"""Warmwasser-Reichweite und Kamin-Hinweis (warmwasser.py)."""
from datetime import timedelta

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from test_push import _setup

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.store import sanitize
from custom_components.haus_visualisierung.warmwasser import (
    MAX_SHOWERS, advise, drain_per_hour, heat_above, layers, showers, sun_factor)

T = {"device_class": "temperature", "unit_of_measurement": "°C", "state_class": "measurement"}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(recorder_mock, enable_custom_integrations):
    """Recorder vor hass einrichten (sonst Reihenfolge-Fehler der Fixtures)."""
    yield


def test_reichweite() -> None:
    assert layers([40, 60]) == [60, 50, 40] and layers([50]) == [50, 50, 50]
    assert showers([44.5], 800, 50, 45) == 0 and showers([], 800, 50, 45) == 0
    a, b, c = (showers(t, 800, 50, 45) for t in ([50, 40, 30], [55, 50, 45], [65, 60, 55]))
    assert 0 <= a < b < c <= MAX_SHOWERS
    # Energiebilanz: nie mehr Duschen, als Wärme über Kaltwasser im Speicher steckt
    assert b * 50 * 30 * 1.163 / 1000 < heat_above([55, 50, 45], 800, 10)
    assert showers([55, 50, 45], 400, 50, 45) < b and showers([55, 50, 45], 800, 100, 45) < b
    assert showers([90], 5000, 10, 45) == MAX_SHOWERS


def test_verbrauch_sonne_und_hinweis() -> None:
    assert heat_above([60, 50, 40], 900, 50) == pytest.approx(300 * 10 * 1.163 / 1000)
    # 20 Stunden je 0,5 K kühler, dann 4 Stunden Aufheizen (zählen nicht)
    s, v = {}, 60.0
    for h in range(72):
        s[h * 3600.0] = v
        v += 2.5 if h % 24 >= 20 else -0.5
    assert drain_per_hour([s], 800) == pytest.approx(0.5 * 800 * 1.163 / 1000)
    assert drain_per_hour([dict(list(s.items())[:10])], 800) is None and drain_per_hour([], 800) is None
    days = {f"d{i}": 4.0 for i in range(6)}
    assert sun_factor(days, {k: 8.0 for k in days}) == 0.5
    assert sun_factor(days, {"d1": 8.0}) is None
    assert [advise(10, 8, None), advise(5, 8, 4), advise(5, 8, 2), advise(5, 8, None)] == ["vorrat", "sonne", "kamin", "kamin"]


def test_einstellungen() -> None:
    w = sanitize({"heating": {"ww": {"liter": 1000, "min": 20, "gas": "x", "bedarf": 0}}})["heating"]["ww"]
    assert w == {"liter": 1000, "dusche": 50, "min": 41, "gas": 50, "bedarf": 0}
    assert sanitize({})["alerts"]["builtin"]["kamin"] is False


async def test_karte_und_meldung(hass: HomeAssistant, hass_ws_client) -> None:
    from homeassistant.components.recorder.models import StatisticMeanType
    from homeassistant.components.recorder.statistics import async_import_statistics
    from homeassistant.components.recorder.util import get_instance

    await hass.config.async_set_time_zone("Europe/Berlin")
    monitor = await _setup(hass)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/warmwasser"})
    assert (await client.receive_json())["result"] == {}  # kein Speicher: nichts anzeigen
    for k, v in (("oben", 56), ("mitte", 48), ("unten", 35)):
        hass.states.async_set(f"sensor.speicher_{k}", str(v), {**T, "friendly_name": f"Speicher {k}"})
    start = dt_util.start_of_local_day() - timedelta(days=5)
    for sid, unit, cls, val in ((*(("sensor.speicher_" + k, "°C", "temperature", lambda h: 60 - 0.5 * (h % 24)) for k in ("oben", "mitte", "unten")),
                                 ("sensor.solarwaerme", "kW", "power", lambda h: 0.5), ("sensor.pv", "W", "power", lambda h: 1000.0))):
        async_import_statistics(hass, {"mean_type": StatisticMeanType.ARITHMETIC, "has_sum": False, "name": None, "source": "recorder",
                                       "statistic_id": sid, "unit_class": cls, "unit_of_measurement": unit},
                                [{"start": dt_util.as_utc(start) + timedelta(hours=h), "mean": val(h), "min": val(h), "max": val(h)} for h in range(120)])
    await hass.async_block_till_done()
    await get_instance(hass).async_block_till_done()
    hass.states.async_set("sensor.solarwaerme", "0", {"device_class": "power", "unit_of_measurement": "kW", "state_class": "measurement"})
    hass.states.async_set("sensor.pv", "0", {"device_class": "power", "unit_of_measurement": "W", "state_class": "measurement"})
    L = hass.data[DOMAIN]["store"].data
    L["heating"]["solar_power"] = "sensor.solarwaerme"
    L["header"]["pv"] = "sensor.pv"
    await client.send_json({"id": 2, "type": f"{DOMAIN}/warmwasser"})
    r = (await client.receive_json())["result"]
    assert r["showers"] >= 1 and r["hint"] is None  # ohne Kamin nur die Reichweite
    ww = monitor.warmwasser
    assert ww._drain == pytest.approx(0.5 * 800 * 1.163 / 1000) and ww._factor == pytest.approx(0.5)

    hass.states.async_set("sensor.kamin_temperatur", "22", {**T, "friendly_name": "Kamin Temperatur"})
    mittag = dt_util.start_of_local_day() + timedelta(hours=15)
    hint = ww.info(mittag)["hint"]
    assert hint["state"] == "kamin" and hint["learned"] and hint["need"] == pytest.approx(0.4652 * 27, abs=0.1) and "Ohne Solarprognose" in hint["text"]
    assert [x[0] for x in ww.evaluate(True, mittag)] == ["kamin"]
    assert not ww.evaluate(False, mittag) and not ww.evaluate(True, mittag + timedelta(hours=6))
    # sonniger Tag morgen: 40 kWh Solarstrom ergeben 20 kWh Solarwärme
    ww._wh = {(mittag + timedelta(hours=20)).timestamp(): 40000.0}
    assert ww.info(mittag)["hint"]["state"] == "sonne" and not ww.evaluate(True, mittag)
    hass.states.async_set("sensor.kamin_temperatur", "70", {**T, "friendly_name": "Kamin Temperatur"})
    assert ww.info(mittag)["hint"]["state"] == "heizt"
    L["heating"]["parts"]["ww"] = False
    assert ww.info(mittag) == {}


async def test_ohne_fuehler_oben(hass: HomeAssistant) -> None:
    """Nur Mitte und unten: oben gilt mindestens die Nachheiz-Temperatur, bis ein Fühler oben dazukommt."""
    monitor = await _setup(hass)
    ww = monitor.warmwasser
    hass.states.async_set("sensor.speicher_mitte", "38", {**T, "friendly_name": "Speicher Mitte"})
    hass.states.async_set("sensor.speicher_unten", "28", {**T, "friendly_name": "Speicher unten"})
    r = ww.info()
    assert r["top"] == 50 and r["showers"] == showers([50, 38, 28], 800, 50, 45) >= 1
    hass.states.async_set("sensor.speicher_mitte", "62", {**T, "friendly_name": "Speicher Mitte"})
    assert ww.info()["top"] == 62  # Kamin oder Sonne: oben nie kälter als darunter
    hass.states.async_set("sensor.speicher_oben", "47", {**T, "friendly_name": "Speicher oben"})
    assert ww.info()["top"] is None
    hass.states.async_remove("sensor.speicher_oben")
    hass.data[DOMAIN]["store"].data["heating"]["ww"]["gas"] = 0
    assert ww.info()["top"] is None  # ohne Nachheizung keine Annahme
