"""Auto startklar bei Frost: vorheizen oder erinnern vor der geplanten Abfahrt (startklar.py)."""
from datetime import datetime

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_mock_service
from test_push import _setup
from test_wallbox import evcc  # noqa: F401 – Fixture

from custom_components.haus_visualisierung.startklar import heat_service
from custom_components.haus_visualisierung.store import sanitize

AUTO = {"name": "", "entity": "switch.auto_klima"}


def _uhr(freezer, h, m, tag=5):
    freezer.move_to(datetime(2026, 3, tag, h, m, tzinfo=dt_util.get_time_zone("Europe/Berlin")))


async def _bereit(hass, temp="-4", cars=(AUTO,)):
    hass.states.async_set("sensor.aussen_temperatur", temp, {"device_class": "temperature", "unit_of_measurement": "°C"})
    for c in cars:
        hass.states.async_set(c["entity"], "off")
    monitor = await _setup(hass)
    plan = monitor.layout["wallbox"]["plan"]
    plan["week_on"] = True  # Mo–Fr 07:00
    plan["heat"]["cars"] = list(cars)
    return monitor


async def _schritt(hass, monitor):
    monitor.wallbox.step()
    await hass.async_block_till_done()
    return {a.key: a for a in monitor.evaluate() if a.key in ("wallbox:frost", "wallbox:heizt", "wallbox:heizfehler")}


def test_sanitize() -> None:
    h = sanitize({"wallbox": {"plan": {"heat": {"on": False, "temp": 99, "lead": 1, "cars": [
        {"name": " Leapmotor ", "entity": "climate.auto"}, {"name": 5, "entity": "lock.haustuer"}, AUTO]}}}})["wallbox"]["plan"]["heat"]
    assert h == {"on": False, "temp": 10, "lead": 5, "cars": [{"name": "Leapmotor", "entity": "climate.auto"}, {"name": "", "entity": ""}]}
    assert sanitize({})["wallbox"]["plan"]["heat"]["lead"] == 20


async def test_dienste(hass: HomeAssistant) -> None:
    hass.states.async_set("climate.auto", "off", {"hvac_modes": ["off", "heat_cool"]})
    assert heat_service("climate.auto", hass.states.get("climate.auto")) == ("climate", "set_hvac_mode", {"hvac_mode": "heat_cool"})
    assert heat_service("button.auto", None) == ("button", "press", {})
    assert heat_service("script.auto", None) == ("script", "turn_on", {})


async def test_am_kabel_automatisch_und_nur_einmal(hass: HomeAssistant, evcc, freezer) -> None:  # noqa: F811
    calls = async_mock_service(hass, "switch", "turn_on")
    monitor = await _bereit(hass)
    _uhr(freezer, 6, 39)
    assert not await _schritt(hass, monitor) and not calls
    _uhr(freezer, 6, 41)
    a = (await _schritt(hass, monitor))["wallbox:heizt"]
    assert a.title == "Ioniq heizt vor" and a.level == "info" and a.detail == "Abfahrt heute um 07:00 Uhr, draußen −4 °C"
    assert [c.data["entity_id"] for c in calls] == ["switch.auto_klima"]
    # Abfahrt verschiebt sich etwas: dieselbe Fahrt
    monitor.layout["wallbox"]["plan"]["week"][3]["time"] = "07:10"
    assert "wallbox:heizt" in await _schritt(hass, monitor) and len(calls) == 1
    _uhr(freezer, 7, 11)
    assert not await _schritt(hass, monitor)
    _uhr(freezer, 6, 45, 6)  # nächster Tag
    await _schritt(hass, monitor)
    assert len(calls) == 2


async def test_ohne_kabel_fragen(hass: HomeAssistant, evcc, freezer) -> None:  # noqa: F811
    calls = async_mock_service(hass, "switch", "turn_on")
    evcc.set(connected="off")
    monitor = await _bereit(hass)
    _uhr(freezer, 6, 45)
    a = (await _schritt(hass, monitor))["wallbox:frost"]
    assert a.level == "warn" and not calls
    acts = monitor.payload(a)["data"]["actions"]
    assert acts[0] == {"action": "HV_HEAT_0", "title": "Jetzt vorheizen"}
    hass.bus.async_fire("mobile_app_notification_action", {"action": "HV_HEAT_0"})
    await hass.async_block_till_done()
    assert len(calls) == 1 and "wallbox:heizt" in await _schritt(hass, monitor)
    assert monitor.wallbox.command("heat", None, None, None, 0) == {"ok": True} and len(calls) == 1


async def test_zwei_autos(hass: HomeAssistant, evcc, freezer) -> None:  # noqa: F811
    calls = async_mock_service(hass, "switch", "turn_on")
    monitor = await _bereit(hass, cars=({"name": "Passat", "entity": "switch.passat"}, {"name": "Ioniq 5", "entity": "switch.ioniq"}))
    evcc.auto("null")  # evcc weiß nicht, welches Auto am Kabel hängt
    _uhr(freezer, 6, 45)
    assert "wallbox:frost" in await _schritt(hass, monitor) and not calls
    assert [b["text"] for b in monitor.wallbox.snapshot()["frost"]["buttons"]] == ["Passat vorheizen", "Ioniq 5 vorheizen"]
    evcc.auto("db:7")
    assert monitor.wallbox.startklar.cars() == [(1, "Ioniq 5", "switch.ioniq")]


async def test_nur_hinweis_ohne_entitaet(hass: HomeAssistant, evcc, freezer) -> None:  # noqa: F811
    monitor = await _bereit(hass, cars=())
    _uhr(freezer, 6, 45)
    a = (await _schritt(hass, monitor))["wallbox:frost"]
    assert "Enteisen" in a.title and monitor.payload(a)["data"]["actions"][0]["title"] == "Quittieren"
    assert monitor.wallbox.command("heat", None, None, None)["ok"] is False


@pytest.mark.parametrize("grund", ["warm", "abwesend", "aus"])
async def test_nichts_zu_tun(hass: HomeAssistant, evcc, freezer, grund) -> None:  # noqa: F811
    calls = async_mock_service(hass, "switch", "turn_on")
    monitor = await _bereit(hass, "3" if grund == "warm" else "-4")
    if grund == "abwesend":
        monitor.book.mode = {"mode": "abwesend"}
    if grund == "aus":
        monitor.layout["wallbox"]["plan"]["heat"]["on"] = False
    _uhr(freezer, 6, 45)
    assert not await _schritt(hass, monitor) and not calls


async def test_fehler_und_neustart(hass: HomeAssistant, evcc, freezer) -> None:  # noqa: F811
    monitor = await _bereit(hass)
    hass.states.async_set("switch.auto_klima", "unavailable")
    _uhr(freezer, 6, 45)
    a = (await _schritt(hass, monitor))["wallbox:heizfehler"]
    assert "nicht erreichbar" in a.detail and monitor.payload(a)["data"]["actions"][0]["action"] == "HV_HEAT_0"
    calls = async_mock_service(hass, "switch", "turn_on")
    hass.states.async_set("switch.auto_klima", "off")
    assert monitor.wallbox.command("heat", None, None, None, 0) == {"ok": True}
    await hass.async_block_till_done()
    assert len(calls) == 1
    # Neustart: dieselbe Abfahrt löst nicht noch einmal aus
    sk = monitor.wallbox.startklar
    sk.load({"startklar": {**sk.cur, "mode": "startet"}})
    assert "wallbox:heizt" in await _schritt(hass, monitor) and len(calls) == 1
