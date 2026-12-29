"""Heimkommen: „ist in 10 min zuhause“ (heimkommen.py, pytest tests/backend)."""
import time
from datetime import timedelta

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.heimkommen import distance_km, travel_minutes
from hilfen import aenderungen
from test_personen import _phone
from test_push import _setup

HOME = (50.0, 8.0)
KM_LAT = 1 / 111.2  # Breitengrade je km


def _at(hass, person, km, state="not_home"):
    attrs = dict(hass.states.get(person).attributes)
    attrs.update({"latitude": HOME[0] + km * KM_LAT, "longitude": HOME[1], "gps_accuracy": 10})
    hass.states.async_set(person, state, attrs)


def test_helpers(hass: HomeAssistant) -> None:
    assert abs(distance_km(50, 8, 50 + 10 * KM_LAT, 8) - 10) < 0.05
    hass.states.async_set("sensor.waze", "0.25", {"unit_of_measurement": "h"})
    assert travel_minutes(hass.states.get("sensor.waze")) == 15
    hass.states.async_set("sensor.waze", "unknown", {})
    assert travel_minutes(hass.states.get("sensor.waze")) is None


async def test_heimkommen(hass: HomeAssistant, hass_ws_client, freezer) -> None:
    hass.states.async_set("zone.home", "0", {"latitude": HOME[0], "longitude": HOME[1], "radius": 100})
    anna = async_mock_service(hass, "notify", "mobile_app_handy_anna")
    async_mock_service(hass, "notify", "mobile_app_handy_tobias")
    hass.states.async_set("scene.ankommen", "scening", {})
    hass.states.async_set("light.flur", "off", {})
    hass.states.async_set("lock.haustuer", "locked", {})
    _phone(hass, "person.tobias", "Handy Tobias", "not_home")
    _phone(hass, "person.anna", "Handy Anna", "home")
    monitor = await _setup(hass)
    heim = monitor.heim
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/save", "changes": aenderungen({"heim": {
        "enabled": True, "minutes": 10, "only_empty": False,
        "persons": {"tobias": {"ents": ["scene.ankommen", "light.flur", "lock.haustuer"]}}}})})
    await client.receive_json()
    await hass.async_block_till_done()

    # 20 km weg, fährt mit 1 km/min nach Hause
    t0 = time.time()
    for km in (20, 18, 16):
        _at(hass, "person.tobias", km)
        await hass.async_block_till_done()
        freezer.tick(timedelta(minutes=2))
    snap = heim.snapshot()["person.tobias"]
    assert round((snap["arrive"] - (t0 + 240)) / 60) == 16 and snap["soon"] is False and snap["dist"] == 15.9
    assert monitor.book.snapshot()["heim"]["person.tobias"]["name"] == "Tobias"
    assert not heim.fired

    # unter 10 Minuten: einmal melden (an Anna, die zuhause ist) und schalten (nie das Schloss)
    for km in (12, 9, 7):
        _at(hass, "person.tobias", km)
        await hass.async_block_till_done()
        freezer.tick(timedelta(minutes=2))
    await hass.async_block_till_done()
    assert len(heim.fired) == 1 and heim.snapshot()["person.tobias"]["soon"] is True
    assert len(anna) == 1 and anna[0].data["title"] == "🏠 Tobias kommt heim"
    assert anna[0].data["data"]["push"]["interruption-level"] == "passive"
    assert heim.fired[0]["calls"] == [("scene", "turn_on", {"entity_id": "scene.ankommen"}),
                                      ("homeassistant", "turn_on", {"entity_id": "light.flur"})]

    # Ankunft: Meldung wieder entfernen, Heimfahrt vorbei
    _at(hass, "person.tobias", 0, "home")
    await hass.async_block_till_done()
    assert heim.snapshot() == {} and anna[-1].data["message"] == "clear_notification"
    assert len(heim.fired) == 1


async def test_only_when_empty_and_turning_back(hass: HomeAssistant, hass_ws_client, freezer) -> None:
    hass.states.async_set("zone.home", "0", {"latitude": HOME[0], "longitude": HOME[1], "radius": 100})
    async_mock_service(hass, "notify", "mobile_app_handy_tobias")
    hass.states.async_set("scene.ankommen", "scening", {})
    hass.states.async_set("sensor.waze", "8", {"unit_of_measurement": "min"})
    _phone(hass, "person.tobias", "Handy Tobias", "not_home")
    hass.states.async_set("person.anna", "home", {})
    monitor = await _setup(hass)
    heim = monitor.heim
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/save", "changes": aenderungen({"heim": {
        "enabled": True, "persons": {"tobias": {"ents": ["scene.ankommen"], "travel": "sensor.waze"}}}})})
    await client.receive_json()
    await hass.async_block_till_done()
    t0 = time.time()
    # Fahrzeit-Sensor hat Vorrang: 8 min → gleich unter der Schwelle
    for km in (30, 28, 26):
        _at(hass, "person.tobias", km)
        await hass.async_block_till_done()
        freezer.tick(timedelta(minutes=2))
    await hass.async_block_till_done()
    assert len(heim.fired) == 1 and heim.fired[0]["minutes"] == 8
    assert heim.fired[0]["calls"] == []  # Anna ist zuhause → keine Aktionen (Standard „nur wenn niemand zuhause“)
    # dreht um → Heimfahrt endet
    for km in (27, 29, 31):
        _at(hass, "person.tobias", km)
        await hass.async_block_till_done()
        freezer.tick(timedelta(minutes=2))
    assert heim.snapshot() == {}


async def test_waze_fahrzeit(hass: HomeAssistant, hass_ws_client, freezer) -> None:
    """Ohne Fahrzeit-Sensor fragt die Visu Waze (Straße, Verkehr) statt der Luftlinie."""
    from homeassistant.core import ServiceCall, SupportsResponse

    hass.states.async_set("zone.home", "0", {"latitude": HOME[0], "longitude": HOME[1], "radius": 100})
    async_mock_service(hass, "notify", "mobile_app_handy_tobias")
    _phone(hass, "person.tobias", "Handy Tobias", "not_home")
    hass.states.async_set("person.anna", "home", {})
    calls: list[dict] = []
    antwort = {"routes": [{"duration": 21.0, "distance": 14.2, "name": "A5", "street_names": []},
                          {"duration": 18.0, "distance": 12.4, "name": "B3", "street_names": []}]}

    async def waze(call: ServiceCall) -> dict:
        calls.append(dict(call.data))
        if antwort is None:
            raise RuntimeError("Waze nicht erreichbar")
        return antwort

    hass.services.async_register("waze_travel_time", "get_travel_times", waze, supports_response=SupportsResponse.ONLY)
    monitor = await _setup(hass)
    heim = monitor.heim
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/save", "changes": aenderungen({"heim": {
        "enabled": True, "minutes": 10, "persons": {"tobias": {}}}})})
    await client.receive_json()
    await hass.async_block_till_done()

    # Luftlinie 9 → 7 km bei 1 km/min wären 7 min und würden melden; Waze sagt 18 min über die Straße
    for km in (11, 9, 7):
        _at(hass, "person.tobias", km)
        await hass.async_block_till_done()
        freezer.tick(timedelta(minutes=1))
    await hass.async_block_till_done()
    assert len(calls) == 1
    assert calls[0]["destination"] == "zone.home" and calls[0]["region"] == "eu" and calls[0]["realtime"] is True
    lat, lon = (float(x) for x in calls[0]["origin"].split(","))
    assert abs(distance_km(lat, lon, *HOME) - 7) < 0.05
    snap = heim.snapshot()["person.tobias"]
    assert snap["via"] == "waze" and snap["dist"] == 12.4 and not heim.fired

    # nächste Abfrage frühestens nach drei Minuten; bis dahin zählt die Waze-Zeit herunter
    _at(hass, "person.tobias", 6)
    await hass.async_block_till_done()
    assert len(calls) == 1
    freezer.tick(timedelta(minutes=3))
    antwort = {"routes": [{"duration": 9.0, "distance": 6.0, "name": "B3", "street_names": []}]}
    _at(hass, "person.tobias", 4)
    await hass.async_block_till_done()
    assert len(calls) == 2 and len(heim.fired) == 1 and heim.fired[0]["minutes"] == 9

    # Waze nicht erreichbar → Rückfall Luftlinie
    _at(hass, "person.tobias", 0, "home")
    await hass.async_block_till_done()
    antwort = None
    for km in (30, 28, 26):
        freezer.tick(timedelta(minutes=4))
        _at(hass, "person.tobias", km)
        await hass.async_block_till_done()
    assert heim.snapshot()["person.tobias"]["via"] == "gps"


async def test_wege_nach_hause(hass: HomeAssistant, hass_ws_client, freezer) -> None:
    """Karte „Unterwegs“: jeder Abwesende mit Fahrzeit nach Hause, auch ohne Heimfahrt; löst nie etwas aus."""
    from homeassistant.core import ServiceCall, SupportsResponse

    hass.states.async_set("zone.home", "0", {"latitude": HOME[0], "longitude": HOME[1], "radius": 100})
    async_mock_service(hass, "notify", "mobile_app_handy_tobias")
    _phone(hass, "person.tobias", "Handy Tobias", "not_home")
    hass.states.async_set("person.anna", "home", {})
    calls: list[dict] = []

    async def waze(call: ServiceCall) -> dict:
        calls.append(dict(call.data))
        return {"routes": [{"duration": 6.0, "distance": 9.4, "name": "B3", "street_names": []}]}

    monitor = await _setup(hass)
    heim = monitor.heim
    client = await hass_ws_client(hass)
    _at(hass, "person.tobias", 8, "Arbeit")

    async def takt():
        heim._tick()
        await hass.async_block_till_done()

    await takt()
    assert heim.wege() == []  # Heimkommen aus
    await client.send_json({"id": 1, "type": f"{DOMAIN}/save", "changes": aenderungen({"heim": {"enabled": True, "minutes": 10}})})
    await client.receive_json()
    await takt()
    w = heim.wege()
    assert len(w) == 1 and w[0]["min"] is None and w[0]["luft"] is True and w[0]["km"] == 7.9  # ohne Waze nur die Luftlinie

    hass.services.async_register("waze_travel_time", "get_travel_times", waze, supports_response=SupportsResponse.ONLY)
    await takt()
    w = monitor.book.snapshot()["wege"]
    assert len(calls) == 1 and calls[0]["destination"] == "zone.home"
    assert (w[0]["eid"], w[0]["min"], w[0]["km"], w[0]["route"], w[0]["luft"], w[0]["arrive"]) == ("person.tobias", 6, 9.4, "B3", False, None)
    assert not heim.fired and heim.snapshot() == {}  # 6 min liegt unter der Schwelle, ist aber keine Heimfahrt

    # am selben Ort erst nach 15 Minuten, nach einer Fahrt schon nach drei
    freezer.tick(timedelta(minutes=5))
    await takt()
    assert len(calls) == 1
    freezer.tick(timedelta(minutes=11))
    await takt()
    assert len(calls) == 2
    freezer.tick(timedelta(minutes=4))
    _at(hass, "person.tobias", 12)
    await takt()
    assert len(calls) == 3
    heim.refresh_wege()
    await hass.async_block_till_done()
    assert len(calls) == 4

    # Heimfahrt: Ankunft statt fester Fahrzeit
    for km in (10, 7):
        freezer.tick(timedelta(minutes=2))
        _at(hass, "person.tobias", km)
        await hass.async_block_till_done()
    w = heim.wege()
    assert w[0]["arrive"] and w[0]["min"] == 4 and w[0]["route"] == "B3"  # Waze: 6 min, vor zwei Minuten

    _at(hass, "person.tobias", 0, "home")
    await hass.async_block_till_done()
    assert heim.wege() == []
