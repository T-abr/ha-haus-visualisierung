"""Energie-Überwachung mit echtem Recorder: Grundlast und Stromfresser aus der Langzeitstatistik (pytest tests/backend)."""
from datetime import datetime, timedelta

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry
from test_push import _setup

from custom_components.haus_visualisierung.const import DOMAIN

TZ = dt_util.get_time_zone("Europe/Berlin")
ENERGY = {"device_class": "energy", "unit_of_measurement": "kWh", "state_class": "total_increasing"}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(recorder_mock, enable_custom_integrations):
    """Recorder vor hass einrichten (sonst Reihenfolge-Fehler der Fixtures)."""
    yield


def _meta(sid: str, mean: bool, unit: str) -> dict:
    from homeassistant.components.recorder.models import StatisticMeanType

    return {"mean_type": StatisticMeanType.ARITHMETIC if mean else StatisticMeanType.NONE, "has_sum": not mean,
            "name": None, "source": "recorder", "statistic_id": sid, "unit_class": "power" if mean else "energy",
            "unit_of_measurement": unit}


async def test_grundlast_und_stromfresser(hass: HomeAssistant, freezer) -> None:
    from homeassistant.components.recorder.statistics import async_import_statistics
    from homeassistant.components.recorder.util import get_instance

    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to(datetime(2026, 12, 9, 13, 30, tzinfo=TZ))
    hass.states.async_set("sensor.hausverbrauch", "400", {"device_class": "power", "unit_of_measurement": "W", "state_class": "measurement"})
    # zwei Geräte mit Energiezähler (automatisch erkannt, ohne Energie-Dashboard)
    entry = MockConfigEntry(domain="test")
    entry.add_to_hass(hass)
    devs, ents = dr.async_get(hass), er.async_get(hass)
    for obj, name in (("waschmaschine_energie", "Waschmaschine"), ("trockner_energie", "Trockner")):
        dev = devs.async_get_or_create(config_entry_id=entry.entry_id, identifiers={("test", obj)}, name=name)
        ents.async_get_or_create("sensor", "test", obj, suggested_object_id=obj, device_id=dev.id)
        hass.states.async_set(f"sensor.{obj}", "10", {**ENERGY, "friendly_name": f"{name} Energie"})
    monitor = await _setup(hass)
    hass.data[DOMAIN]["store"].data.setdefault("header", {})["power"] = "sensor.hausverbrauch"

    today = dt_util.start_of_local_day()
    rows = []
    for n in range(33, -1, -1):
        night = today - timedelta(days=n)
        w = 300.0 if n < 3 else 200.0
        for h in range(24):
            t = night + timedelta(hours=h)
            if t >= today + timedelta(hours=13):
                break
            v = w + (40 if h == 2 else 0) if h < 5 else 900.0
            rows.append({"start": dt_util.as_utc(t), "mean": v, "min": v, "max": v})
    async_import_statistics(hass, _meta("sensor.hausverbrauch", True, "W"), rows)
    for sid, per_hour in (("sensor.waschmaschine_energie", 0.5), ("sensor.trockner_energie", 0.2)):
        total, srows = 0.0, []
        for h in range(37):
            t = today - timedelta(days=1) + timedelta(hours=h)
            total += per_hour if (sid.startswith("sensor.trockner") or t >= today) else 0.0
            srows.append({"start": dt_util.as_utc(t), "state": total, "sum": total})
        async_import_statistics(hass, _meta(sid, False, "kWh"), srows)
    await hass.async_block_till_done()
    await get_instance(hass).async_block_till_done()

    freezer.tick(timedelta(minutes=11))  # erster Versuch beim Start fand noch nichts
    info = await monitor.energie.async_info()
    base = info["base"]
    assert base["src"] == "Hausverbrauch" and len(base["nights"]) == 30
    assert base["nights"][-1] == {"d": today.date().isoformat(), "w": 300.0} and base["recent"] == 300.0 and base["ref"] == 200.0
    keys = {a.key: a for a in monitor.evaluate()}
    assert "300 W statt 200 W" in keys["grundlast"].detail

    top = info["top"]
    assert top["src"] == "Energiezähler"
    assert [r["name"] for r in top["today"]] == ["Waschmaschine Energie", "Trockner Energie"]
    assert top["today"][0]["kwh"] == pytest.approx(6.0, abs=0.6)
    assert [r["name"] for r in top["yesterday"]] == ["Trockner Energie"]


async def test_energie_dashboard(hass: HomeAssistant, freezer) -> None:
    """Grundlast wie im Energie-Dashboard (Bezug + PV − Einspeisung) und PV-Ertrag aus dem Solar-Zähler."""
    from homeassistant.components.energy.data import async_get_manager
    from homeassistant.components.recorder.statistics import async_import_statistics
    from homeassistant.components.recorder.util import get_instance
    from homeassistant.setup import async_setup_component

    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to(datetime(2026, 12, 9, 13, 30, tzinfo=TZ))
    assert await async_setup_component(hass, "energy", {})
    monitor = await _setup(hass)
    mgr = await async_get_manager(hass)
    await mgr.async_update({"energy_sources": [
        {"type": "grid", "flow_from": [{"stat_energy_from": "sensor.bezug", "stat_cost": None, "entity_energy_price": None, "number_energy_price": None}],
         "flow_to": [{"stat_energy_to": "sensor.einspeisung", "stat_compensation": None, "entity_energy_price": None, "number_energy_price": None}],
         "cost_adjustment_day": 0},
        {"type": "solar", "stat_energy_from": "sensor.pv_ertrag", "config_entry_solar_forecast": None}]})
    today = dt_util.start_of_local_day()
    series = {"sensor.bezug": [], "sensor.einspeisung": [], "sensor.pv_ertrag": []}
    tot = dict.fromkeys(series, 0.0)
    for k in range(10 * 24 + 13):
        t = today - timedelta(days=10) + timedelta(hours=k)
        h = dt_util.as_local(t).hour
        pv = 1.0 if 10 <= h < 14 else 0.0
        step = {"sensor.bezug": 0.25 if h < 5 else 0.4, "sensor.pv_ertrag": pv, "sensor.einspeisung": pv * 0.5}
        for sid in series:
            tot[sid] += step[sid]
            series[sid].append({"start": dt_util.as_utc(t), "state": tot[sid], "sum": tot[sid]})
    for sid, rows in series.items():
        async_import_statistics(hass, _meta(sid, False, "kWh"), rows)
    await hass.async_block_till_done()
    await get_instance(hass).async_block_till_done()
    freezer.tick(timedelta(minutes=16))
    info = await monitor.energie.async_info()
    assert info["base"]["src"] == "Energie-Dashboard" and info["base"]["nights"][-1]["w"] == pytest.approx(250, abs=1)
    assert info["pv"]["src"] == "Energie-Dashboard" and info["pv"]["actual"] == pytest.approx(3.0, abs=1.01)
