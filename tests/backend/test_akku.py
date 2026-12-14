"""Akku-Schonladen (akku.py): Schwellen, Sicherheit, Warnung „lädt nicht“, Vorgabe je Gerät (pytest tests/backend)."""
import time

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import async_mock_service
from test_push import _setup, _tick

from custom_components.haus_visualisierung import akku as akku_mod
from custom_components.haus_visualisierung.akku import sanitize_akku, state_sensor, want
from custom_components.haus_visualisierung.clients import sanitize_cfg
from custom_components.haus_visualisierung.const import DOMAIN

CID = "a1b2c3d4-e5f6-7890"
LVL, CHG, SW = "sensor.kueche_ipad_battery_level", "sensor.kueche_ipad_battery_state", "switch.ipad_netzteil"


def test_vorgabe_und_schwellen() -> None:
    assert sanitize_akku({"sensor": LVL, "switch": SW}) == {"sensor": LVL, "switch": SW, "on": 20, "off": 80}
    assert sanitize_akku({"sensor": LVL, "switch": SW, "on": 3, "off": 12}) == {"sensor": LVL, "switch": SW, "on": 10, "off": 15}
    assert sanitize_akku({"sensor": LVL}) == {}
    assert sanitize_akku({"sensor": "light.x", "switch": SW}) == {}
    assert sanitize_cfg({"akku": {"sensor": LVL, "switch": SW, "on": 30, "off": 70}})["akku"]["off"] == 70
    assert state_sensor(LVL) == CHG and state_sensor("sensor.akku") == ""
    assert want(None, 20, 80) == "on" and want(5, 20, 80) == "on" and want(20, 20, 80) == "on"
    assert want(50, 20, 80) is None and want(80, 20, 80) == "off"


async def _geraet(hass, hass_ws_client, akku: dict) -> None:
    dev = await hass_ws_client(hass)
    await dev.send_json({"id": 1, "type": f"{DOMAIN}/client_subscribe", "client": CID, "ua": "iPad", "local": {}})
    assert (await dev.receive_json())["success"]
    await dev.receive_json()
    await dev.send_json({"id": 2, "type": f"{DOMAIN}/client_set", "client": CID, "name": "Küche iPad", "cfg": {"akku": akku}})
    res = await dev.receive_json()
    while res.get("type") == "event":  # neue Vorgaben gehen zuerst ans angemeldete Gerät
        res = await dev.receive_json()
    assert res["success"]
    await hass.async_block_till_done()


async def test_schalten_nach_schwellen(hass: HomeAssistant, hass_ws_client, monkeypatch) -> None:
    on, off = async_mock_service(hass, "switch", "turn_on"), async_mock_service(hass, "switch", "turn_off")
    hass.states.async_set(LVL, "85", {"unit_of_measurement": "%", "device_class": "battery"})
    hass.states.async_set(SW, "on")
    monitor = await _setup(hass)
    t = [time.time()]
    monkeypatch.setattr(akku_mod, "_now", lambda: t[0])
    await _geraet(hass, hass_ws_client, {"sensor": LVL, "switch": SW})
    assert len(off) == 1 and off[0].data["entity_id"] == SW
    hass.states.async_set(SW, "off")
    # Zwischen den Schwellen: nichts schalten
    hass.states.async_set(LVL, "50")
    await hass.async_block_till_done()
    assert not on
    # Unter 20 % einschalten
    t[0] += 120
    hass.states.async_set(LVL, "19")
    await hass.async_block_till_done()
    assert len(on) == 1
    hass.states.async_set(SW, "on")
    # Sicherheit: Sensor nicht verfügbar → einschalten (Steckdose wieder aus, z. B. von Hand)
    hass.states.async_set(SW, "off")
    t[0] += 120
    hass.states.async_set(LVL, "unavailable")
    await hass.async_block_till_done()
    assert len(on) == 2
    # Warnung: Steckdose an, Ladezustand „Not Charging“ seit über 30 min
    hass.states.async_set(SW, "on")
    hass.states.async_set(CHG, "Not Charging")
    hass.states.async_set(LVL, "40")
    await hass.async_block_till_done()
    assert not monitor.akku.alerts()
    t[0] += 31 * 60
    await _tick(hass, 31)
    await _tick(hass, 61)  # Akku läuft in jedem zweiten Schlag des Takts (60 s)
    alerts = monitor.akku.alerts()
    assert [a[1] for a in alerts] == ["Küche iPad lädt nicht"] and "40 %" in alerts[0][2]
    await _tick(hass, 2)
    assert any(a.key == f"akku:{CID}" for a in monitor.evaluate())
    # Lädt wieder → Warnung weg
    hass.states.async_set(CHG, "Charging")
    await hass.async_block_till_done()
    assert not monitor.akku.alerts()


async def test_ohne_ladezustand_steigender_akku(hass: HomeAssistant, hass_ws_client, monkeypatch) -> None:
    async_mock_service(hass, "switch", "turn_on")
    async_mock_service(hass, "switch", "turn_off")
    hass.states.async_set("sensor.flur_akku", "30", {"unit_of_measurement": "%", "device_class": "battery"})
    hass.states.async_set(SW, "on")
    monitor = await _setup(hass)
    t = [time.time()]
    monkeypatch.setattr(akku_mod, "_now", lambda: t[0])
    await _geraet(hass, hass_ws_client, {"sensor": "sensor.flur_akku", "switch": SW, "on": 25, "off": 75})
    t[0] += 31 * 60
    hass.states.async_set("sensor.flur_akku", "36")
    await hass.async_block_till_done()
    assert not monitor.akku.alerts()  # gestiegen → lädt
    hass.states.async_set("sensor.flur_akku", "29")
    await hass.async_block_till_done()
    assert monitor.akku.alerts()
