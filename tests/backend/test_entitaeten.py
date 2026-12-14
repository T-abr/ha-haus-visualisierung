"""Entitäten für Automationen (entitaeten.py): Gerät, Binärsensoren, Sensoren, Knöpfe (pytest tests/backend)."""
import time

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from test_push import _ent, _setup, _tick

from custom_components.haus_visualisierung.const import DOMAIN
from hilfen import aenderungen

CO2 = {"device_class": "carbon_dioxide", "unit_of_measurement": "ppm", "friendly_name": "Büro CO₂"}
KLAPPE = {"device_class": "opening", "friendly_name": "Briefkasten Klappe"}


async def test_entitaeten(hass: HomeAssistant, hass_ws_client) -> None:
    reg = er.async_get(hass)
    buero = ar.async_get(hass).async_create("Büro").id
    co2 = _ent(hass, reg, buero, "sensor", "buero_co2", "800", CO2)
    klappe = _ent(hass, reg, None, "binary_sensor", "briefkasten_klappe", "off", KLAPPE)
    hass.states.async_set("person.tobias", "not_home", {"friendly_name": "Tobias"})
    monitor = await _setup(hass)
    await _tick(hass)

    # A: ein Gerät für alle; Display-Sensoren wären „Diagnose“
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    dev = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, entry.entry_id)})
    assert dev and dev.name == "Haus Visualisierung" and dev.entry_type == dr.DeviceEntryType.SERVICE
    for eid in ("select.hausmodus", "sensor.haus_alarme_aktiv", "binary_sensor.haus_post", "sensor.haus_grundlast",
                "button.haus_alarme_quittieren", "sensor.haus_luft_" + buero):
        assert reg.async_get(eid).device_id == dev.id, eid

    # B: Post ist da, Knopf „Post geleert“
    assert hass.states.get("binary_sensor.haus_post").state == "off"
    hass.states.async_set(klappe, "on", KLAPPE)
    await _tick(hass)
    st = hass.states.get("binary_sensor.haus_post")
    assert st.state == "on" and st.attributes["melder"] == klappe
    await hass.services.async_call("button", "press", {"entity_id": "button.haus_post_geleert"}, blocking=True)
    await _tick(hass)
    assert hass.states.get("binary_sensor.haus_post").state == "off" and "post" not in monitor._active

    # E: Alarme quittieren
    hass.states.async_set(klappe, "off", KLAPPE)
    await _tick(hass)
    hass.states.async_set(klappe, "on", KLAPPE)
    await _tick(hass)
    assert monitor.book.alarms["post"]["status"] == "neu"
    await hass.services.async_call("button", "press", {"entity_id": "button.haus_alarme_quittieren"}, blocking=True)
    assert monitor.book.alarms["post"]["status"] == "quittiert"

    # B: Simulation, Wartung, PV-Störung aus
    assert hass.states.get("binary_sensor.haus_anwesenheitssimulation").state == "off"
    assert hass.states.get("binary_sensor.haus_wartung_faellig").state == "off"
    assert hass.states.get("binary_sensor.haus_pv_stoerung").state == "off"

    # C: Luftqualität je Raum
    assert hass.states.get(f"sensor.haus_luft_{buero}").state == "gut"
    hass.states.async_set(co2, "1500", CO2)
    await _tick(hass)
    st = hass.states.get(f"sensor.haus_luft_{buero}")
    assert st.state == "schlecht" and st.attributes["co2"] == 1500 and st.attributes["options"] == ["gut", "mittel", "schlecht"]

    # C: Grundlast und PV-Ertrag aus der Energie-Überwachung
    assert hass.states.get("sensor.haus_grundlast").state == "unavailable"
    monitor.energie.base = {"at": time.time(), "day": "2026-12-14", "nights": [{"d": "2026-12-14", "w": 182.4}], "src": "Test"}
    monitor.energie.pv_summary = lambda: {"actual": 3.0, "expected": 4.0, "day": 9.0, "src": "Test", "low": False}
    await _tick(hass, 31)
    assert hass.states.get("sensor.haus_grundlast").state == "182.4"
    st = hass.states.get("sensor.haus_pv_ertrag")
    assert st.state == "75" and st.attributes["prognose_tag_kwh"] == 9.0

    # C: Heimkommen erst, wenn eingeschaltet; Minuten bis zur Ankunft
    assert hass.states.get("sensor.haus_heimkommen_tobias") is None
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": f"{DOMAIN}/save", "changes": aenderungen({"heim": {"enabled": True}})})
    assert (await ws.receive_json())["success"]
    await _tick(hass, 61)
    assert hass.states.get("sensor.haus_heimkommen_tobias").state == "unknown"
    monitor.heim.trips["person.tobias"] = {"n": 1, "fired": False, "start": time.time(), "arrive": time.time() + 12 * 60,
                                           "dist": 8.5, "seen": time.time()}
    monitor.book._notify()
    await hass.async_block_till_done()
    st = hass.states.get("sensor.haus_heimkommen_tobias")
    assert st.state == "12" and st.attributes["unterwegs"] is True and st.attributes["entfernung_km"] == 8.5
