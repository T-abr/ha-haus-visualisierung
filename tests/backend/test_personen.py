"""Push-Meldungen je Person mit Ruhezeiten (personen.py, pytest tests/backend)."""
from datetime import datetime, timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.personen import in_window, quiet_payload, topic_of
from hilfen import aenderungen
from test_push import _house, _setup, _tick


def _phone(hass: HomeAssistant, person: str, device: str, state: str = "home") -> str:
    """Person mit Handy aus der Companion-App (Geräte-Tracker von mobile_app)."""
    entry = MockConfigEntry(domain="mobile_app")
    entry.add_to_hass(hass)
    dev = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={("mobile_app", device)}, name=device)
    trk = er.async_get(hass).async_get_or_create("device_tracker", "mobile_app", device, device_id=dev.id, config_entry=entry)
    hass.states.async_set(person, state, {"device_trackers": [trk.entity_id], "friendly_name": person[7:].capitalize()})
    return trk.entity_id


def _hhmm(hours: int) -> str:
    """Uhrzeit in … Stunden (Ortszeit), für Ruhezeiten um „jetzt“ herum."""
    return (dt_util.now() + timedelta(hours=hours)).strftime("%H:%M")


def test_helpers() -> None:
    assert in_window("22:00", "06:30", datetime(2026, 12, 9, 23, 0))
    assert in_window("22:00", "06:30", datetime(2026, 12, 9, 6, 0))
    assert not in_window("22:00", "06:30", datetime(2026, 12, 9, 12, 0))
    assert in_window("13:00", "15:00", datetime(2026, 12, 9, 14, 0)) and not in_window("13:00", "13:00", datetime(2026, 12, 9, 13, 0))
    assert topic_of("contact:binary_sensor.x") == "sicherheit" and topic_of("appliance:1") == "geraete" and topic_of("battery") == "technik"
    q = quiet_payload({"title": "x", "data": {"push": {"interruption-level": "critical", "sound": {"critical": 1}}, "priority": "high"}})
    assert q["data"]["push"] == {"interruption-level": "passive"} and "priority" not in q["data"] and q["data"]["importance"] == "low"


async def test_per_person(hass: HomeAssistant, hass_ws_client) -> None:
    tobias = async_mock_service(hass, "notify", "mobile_app_handy_tobias")
    anna = async_mock_service(hass, "notify", "mobile_app_handy_anna")
    tele = async_mock_service(hass, "notify", "telegram")
    _phone(hass, "person.tobias", "Handy Tobias")
    _phone(hass, "person.anna", "Handy Anna", "not_home")
    ids = await _house(hass)
    monitor = await _setup(hass)
    # automatisch zugeordnet; Telegram gehört niemandem und ist nicht gewählt
    assert sorted(monitor.targets()) == ["mobile_app_handy_anna", "mobile_app_handy_tobias"]
    st = {p["id"]: p for p in monitor.status()["persons"]}
    assert st["tobias"]["auto"] == ["mobile_app_handy_tobias"] and st["anna"]["home"] is False

    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/save", "changes": aenderungen({"push": {
        "extra": ["telegram"],
        "persons": {
            "tobias": {"topics_off": ["sicherheit"], "quiet": True, "quiet_from": _hhmm(2), "quiet_to": _hhmm(3)},
            "anna": {"where": "zuhause", "levels": {"info": False}},
        }}})})
    await client.receive_json()
    await _tick(hass)

    # Fenster offen (Sicherheit, Warnung): Tobias hat das Thema abgewählt, Anna ist unterwegs → nur Telegram
    hass.states.async_set(ids["fenster"], "on", {"device_class": "window", "friendly_name": "Schlafzimmer Fenster"})
    await _tick(hass)
    assert not tobias and not anna and len(tele) == 1
    # Fenster zu → nur dort entfernen, wo die Meldung angekommen ist
    hass.states.async_set(ids["fenster"], "off", {"device_class": "window"})
    await _tick(hass)
    assert tele[-1].data["message"] == "clear_notification" and not tobias and not anna

    # Rauchmelder (Alarm): kommt bei allen an, unabhängig von Thema und Ort
    hass.states.async_set(ids["rauch"], "on", {"device_class": "smoke", "friendly_name": "Wohnzimmer Rauchmelder"})
    await _tick(hass)
    assert len(tobias) == 1 and len(anna) == 1 and tobias[0].data["data"]["push"]["interruption-level"] == "critical"
    hass.states.async_set(ids["rauch"], "off", {"device_class": "smoke"})
    await _tick(hass)

    # Ruhezeit von Tobias: Warnung kommt lautlos, Alarm weiter laut
    await client.send_json({"id": 2, "type": f"{DOMAIN}/save", "changes": [{"path": ["push", "persons", "tobias", "topics_off"], "value": []},
                                                                            {"path": ["push", "persons", "tobias", "quiet_from"], "value": _hhmm(-1)}]})
    await client.receive_json()
    await _tick(hass)
    n = len(tobias)
    hass.states.async_set(ids["badfenster"], "on", {"device_class": "window", "friendly_name": "Bad Fenster"})
    await _tick(hass)
    warn = tobias[n].data
    assert warn["title"] == "🏠 Bad · Fenster offen" and warn["data"]["push"]["interruption-level"] == "passive"
    assert warn["data"]["channel"] == "Haus Ruhezeit"
    hass.states.async_set(ids["rauch"], "on", {"device_class": "smoke", "friendly_name": "Wohnzimmer Rauchmelder"})
    await _tick(hass)
    assert tobias[-1].data["data"]["push"]["interruption-level"] == "critical"

    # Person aus → bekommt nichts mehr, auch keine Testmeldung
    await client.send_json({"id": 3, "type": f"{DOMAIN}/save", "changes": [{"path": ["push", "persons", "anna", "enabled"], "value": False}]})
    await client.receive_json()
    await client.send_json({"id": 4, "type": f"{DOMAIN}/push_test"})
    assert sorted((await client.receive_json())["result"]["targets"]) == ["mobile_app_handy_tobias", "telegram"]


async def test_quiet_in_night_mode(hass: HomeAssistant, hass_ws_client) -> None:
    tobias = async_mock_service(hass, "notify", "mobile_app_handy_tobias")
    _phone(hass, "person.tobias", "Handy Tobias")
    ids = await _house(hass)
    monitor = await _setup(hass)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/save", "changes": aenderungen({"push": {"persons": {"tobias": {"quiet_night": True}}}})})
    await client.receive_json()
    monitor.house.set_mode("nacht", "Test")
    await _tick(hass)
    hass.states.async_set(ids["fenster"], "on", {"device_class": "window", "friendly_name": "Schlafzimmer Fenster"})
    await _tick(hass)
    assert tobias[-1].data["data"]["push"]["interruption-level"] == "passive"


async def test_legacy_targets(hass: HomeAssistant, hass_ws_client) -> None:
    """Früher gewählte Empfänger gelten weiter, bis die Personen eingestellt sind."""
    async_mock_service(hass, "notify", "mobile_app_handy_tobias")
    async_mock_service(hass, "notify", "mobile_app_handy_anna")
    async_mock_service(hass, "notify", "telegram")
    _phone(hass, "person.tobias", "Handy Tobias")
    _phone(hass, "person.anna", "Handy Anna")
    monitor = await _setup(hass)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/save", "changes": aenderungen({"push": {"targets": ["mobile_app_handy_tobias", "telegram"]}})})
    await client.receive_json()
    assert sorted(monitor.targets()) == ["mobile_app_handy_tobias", "telegram"]
    assert monitor.empfaenger.extra() == ["telegram"]


async def test_fallback_without_persons(hass: HomeAssistant) -> None:
    """Ohne Personen mit Handy: wie früher alle Handys der Companion-App."""
    async_mock_service(hass, "notify", "mobile_app_handy")
    hass.states.async_set("person.gast", "home", {})
    monitor = await _setup(hass)
    assert monitor.targets() == ["mobile_app_handy"]
    assert monitor.empfaenger.for_alert("contact:x", "warn") == {"mobile_app_handy": False}
