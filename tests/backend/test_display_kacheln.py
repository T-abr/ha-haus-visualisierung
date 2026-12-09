"""Wanddisplay: Kacheln Heizung, Lüftung, Wasser, Kameras; Erkennungen der Klingelkamera als Popup; Seite „Termine“ (pytest tests/backend)."""
import json
from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service
from test_kameras import _kamera
from test_lueftung import _anlage
from test_push import _setup, _tick

from custom_components.haus_visualisierung.const import DOMAIN


def _attr(hass: HomeAssistant, key: str, eid: str = "sensor.haus_display_flur"):
    return json.loads(hass.states.get(eid).attributes[key])


def _tiles(hass: HomeAssistant) -> dict:
    return {t["k"]: t for t in _attr(hass, "kacheln")}


def _solarthermie(hass: HomeAssistant) -> dict[str, str]:
    entry = MockConfigEntry(domain="solarthermie", title="Solar")
    entry.add_to_hass(hass)
    dev = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={("solarthermie", "1")}, name="Solar")
    reg, ids = er.async_get(hass), {}
    hass.states.async_set("sensor.speicher_oben", "58.4", {"unit_of_measurement": "°C"})
    hass.states.async_set("sensor.speicher_unten", "31.6", {"unit_of_measurement": "°C"})
    hass.states.async_set("sensor.vorlauf", "34.2", {"unit_of_measurement": "°C"})
    for domain, key, state, attrs in (
        ("sensor", "status", "charging", {"anlage_entities": {"tank_top": "sensor.speicher_oben", "tank_bottom": "sensor.speicher_unten",
                                                               "heating_flow_temp": "sensor.vorlauf"}}),
        ("sensor", "solar_power", "2.14", {"unit_of_measurement": "kW"}),
        ("sensor", "flow_target", "35", {"unit_of_measurement": "°C"}),
        ("binary_sensor", "problem", "off", {}),
    ):
        e = reg.async_get_or_create(domain, "solarthermie", f"st_{key}", suggested_object_id=f"solarthermie_{key}",
                                    config_entry=entry, device_id=dev.id, translation_key=key)
        hass.states.async_set(e.entity_id, state, attrs)
        ids[key] = e.entity_id
    return ids


async def test_kacheln_heizung_lueftung_wasser_kameras(hass: HomeAssistant) -> None:
    st = _solarthermie(hass)
    lv = _anlage(hass, "Lueftung", "CW300")
    hass.states.async_set(lv["filter_laufzeit"], "1000", {"unit_of_measurement": "h"})
    reg = er.async_get(hass)
    lv_dev = reg.async_get(lv["modus"])
    for key, state in (("stellwert", "45"), ("temperatur_aussenluft", "7.24"), ("filter_wechselintervall", "4380")):
        e = reg.async_get_or_create("sensor", "lueftung_cw300", f"lv_{key}", suggested_object_id=f"lueftung_{key}", translation_key=key,
                                    device_id=lv_dev.device_id, config_entry=hass.config_entries.async_get_entry(lv_dev.config_entry_id))
        hass.states.async_set(e.entity_id, state)
    hass.states.async_set("sensor.wasserzaehler", "123.456", {"device_class": "water", "state_class": "total_increasing", "unit_of_measurement": "m³"})
    hass.states.async_set("valve.hauptventil", "open")
    pentry = MockConfigEntry(domain="unifiprotect", title="Protect")
    pentry.add_to_hass(hass)
    tuer = _kamera(hass, pentry, "Haustuer", "AA11")
    garten = _kamera(hass, pentry, "Garten", "BB22")
    await _setup(hass)
    selects = async_mock_service(hass, "select", "select_option")  # nach dem Einrichten, sonst ersetzt die Plattform den Dienst
    hub = hass.data[DOMAIN]["displays"]
    store = hass.data[DOMAIN]["store"]
    await store.async_save({"displays": [{"name": "Flur", "tiles": ["heizung", "lueftung", "wasser", "kameras"]}],
                            "water": {"valve": "valve.hauptventil"}})
    hub._water = {"at": 9e12, "eid": "sensor.wasserzaehler", "change": 0.1234}  # Langzeitstatistik: 123,4 L seit Mitternacht
    await _tick(hass)
    T = _tiles(hass)
    h = T["heizung"]
    assert h["n"] == "Heizung" and h["v"] == "58° / 32°" and h["s"] == "Solar 2,1 kW · Lädt" and h["u"] == "Vorlauf 34° · Soll 35°"
    v = T["lueftung"]
    assert v["v"] == "Normal 45 %" and v["s"] == "Außenluft 7,2°" and v["u"] == "Filter noch 3.380 h" and v["a"] is True
    w = T["wasser"]
    assert w["v"] == "123 L" and w["s"] == "Hauptventil offen" and w["u"] == "Zähler 123,5 m³" and w["hot"] is False
    k = T["kameras"]
    assert k["v"] == "Alle online" and k["u"] == "Privatsphäre 2 von 2"
    # Störung der Solarthermie, Filter fällig, Kamera offline
    hass.states.async_set(st["problem"], "on")
    hass.states.async_set(lv["filter_wechseln"], "on")
    hass.states.async_set(garten["cam"], "unavailable")
    hass.states.async_set("valve.hauptventil", "closed")
    await _tick(hass)
    T = _tiles(hass)
    assert T["heizung"]["hot"] is True and T["heizung"]["s"] == "Störung"
    assert T["lueftung"]["u"] == "Filter wechseln"
    assert T["kameras"]["v"] == "1 offline" and T["kameras"]["hot"] is True
    assert T["wasser"]["s"] == "Hauptventil zu"
    # Tipp auf die Lüftung: Normal → Intensiv
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "flur", "ziel": "kachel:1"}, blocking=True)
    await hass.async_block_till_done()
    assert [c.data for c in selects] == [{"entity_id": lv["modus"], "option": "intensiv"}]
    assert tuer


async def test_erkennung_klingelkamera_als_popup(hass: HomeAssistant) -> None:
    pentry = MockConfigEntry(domain="unifiprotect", title="Protect")
    pentry.add_to_hass(hass)
    tuer = _kamera(hass, pentry, "Haustuer", "AA11")
    garten = _kamera(hass, pentry, "Garten", "BB22")
    # Klingel am selben Gerät wie die Türkamera
    dev = er.async_get(hass).async_get(tuer["cam"]).device_id
    bell = er.async_get(hass).async_get_or_create("event", "unifiprotect", "AA11_doorbell", suggested_object_id="haustuer_doorbell",
                                                  config_entry=pentry, device_id=dev)
    hass.states.async_set(bell.entity_id, "unknown", {"device_class": "doorbell", "event_types": ["ring"]})
    await _setup(hass)
    hub = hass.data[DOMAIN]["displays"]
    store = hass.data[DOMAIN]["store"]
    await store.async_save({"displays": [{"name": "Flur", "device": "haus-display-a1b2c3", "tiles": ["kameras"]}]})
    await _tick(hass)
    # Klingelkamera = Hauptkanal von Protect, nicht „insecure“ oder Paketkamera
    assert hub.bell_camera() == tuer["cam"]
    assert _attr(hass, "popup") is None
    hass.states.async_set(garten["person"], "on")  # andere Kamera: kein Popup, aber letzte Erkennung
    await _tick(hass)
    assert _attr(hass, "popup") is None and _tiles(hass)["kameras"]["s"].startswith("Person · garten")
    hass.states.async_set(tuer["person"], "on")
    await _tick(hass)
    p = _attr(hass, "popup")
    assert p["t"] == "Person an der Tür" and p["i"] == "doorbell-video" and p["s"].startswith("haustuer")
    # OK schließt es
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "flur", "ziel": f"popup:ok:{p['n']}"}, blocking=True)
    await _tick(hass)
    assert _attr(hass, "popup") is None


async def test_seite_termine(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(dt_util.start_of_local_day() + timedelta(hours=9))
    d = lambda n: (dt_util.now().date() + timedelta(days=n)).isoformat()  # noqa: E731
    at = lambda n, h: (dt_util.start_of_local_day() + timedelta(days=n, hours=h)).isoformat()  # noqa: E731
    hass.states.async_set("calendar.abfall", "off", {"friendly_name": "Abfallkalender"})
    hass.states.async_set("calendar.familie", "off", {"friendly_name": "Familie"})
    hass.states.async_set("calendar.tobias", "off", {"friendly_name": "Tobias privat"})
    async_mock_service(hass, "calendar", "get_events", supports_response=SupportsResponse.ONLY, response={
        "calendar.abfall": {"events": [{"summary": "Gelbe Tonne", "start": d(1), "end": d(2)}]},
        "calendar.familie": {"events": [{"summary": "Geburtstag Oma", "start": d(0), "end": d(1)},
                                        {"summary": "Training", "start": at(1, 18), "end": at(1, 19)}]},
        "calendar.tobias": {"events": [{"summary": "Zahnarzt", "start": at(0, 10), "end": at(0, 11)}]},
    })
    await _setup(hass)
    store = hass.data[DOMAIN]["store"]
    await store.async_save({"displays": [{"name": "Flur", "pages": ["klima", "termine"]}, {"name": "Bad"}],
                            "termine": {"cals": {"calendar.familie": "event", "calendar.tobias": "event"},
                                        "colors": {"calendar.familie": "#ff0000"}, "names": {"calendar.tobias": "Tobias"}}})
    await _tick(hass)
    await hass.data[DOMAIN]["displays"]._load_calendars(hass.data[DOMAIN]["displays"].calendars())
    await _tick(hass)
    assert _attr(hass, "einstellungen")["seiten"] == ["start", "klima", "termine"]
    assert _attr(hass, "termine") == [
        {"z": "ganztags", "t": "Geburtstag Oma", "s": "Familie", "f": "#ff0000"},
        {"z": "10:00", "t": "Zahnarzt", "s": "Tobias", "f": "#4cbf6b"},
        {"k": 1, "t": "Morgen"},
        {"z": "Abfuhr", "t": "Gelbe Tonne", "s": "Müllabfuhr", "f": "#f2c230"},
        {"z": "18:00", "t": "Training", "s": "Familie", "f": "#ff0000"},
    ]
    # ohne Wetter-Entität keine Wetterzeile
    assert _attr(hass, "heute") is None
    # ohne die Seite im Dock kommt nichts
    assert _attr(hass, "termine", "sensor.haus_display_bad") is None
    assert _attr(hass, "heute", "sensor.haus_display_bad") is None
