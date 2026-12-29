"""Wanddisplays: Einstellungen, Entität je Display (Protokoll v1), Inhalte und Tippen (pytest tests/backend)."""
import json
import time
from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed, async_mock_service
from test_push import _ent, _setup, _tick
from test_push import _house as _house_alarm

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.display import PROTOCOL, bin_of, de, device_service, kw, sanitize_displays
from custom_components.haus_visualisierung.store import sanitize

PWR = {"device_class": "power", "unit_of_measurement": "W"}


def test_sanitize() -> None:
    assert sanitize({})["displays"] == []
    out = sanitize({"displays": [
        {"name": "Flur Oben", "pages": ["klima", "haus", "unsinn", "klima"], "tiles": ["pv_jetzt", "x", "entity:light.flur", "entity:<b>"],
         "bright_day": 500, "bright_night": -3, "hint": False, "dock_n": 9, "dock": ["haus", "unsinn", "eigen:1", "haus", "energie", 3]},
        {"name": "Flur Oben", "custom": [
            {"name": "Wohnzimmer mit sehr langem Namen", "icon": "mdi:sofa", "tiles": [
                {"entity": "light.decke", "name": "Decke", "icon": "mdi:ceiling-light"}, {"entity": "<b>"}, "x",
                {"entity": "scene.abend", "icon": "mdi:gibtsnicht"}] + [{"entity": f"light.l{i}"} for i in range(8)]},
            {}, "kaputt", {"name": "B"}, {"name": "C"}, {"name": "D"}]}, "kaputt", {"id": "!!"},
    ] + [{"name": f"d{i}"} for i in range(9)]})["displays"]
    a, b, c = out[:3]
    assert a == {"id": "flur_oben", "name": "Flur Oben", "pages": ["start", "klima", "haus"], "dock_n": 5, "dock": ["haus", "eigen:1"], "tiles": ["pv_jetzt", "entity:light.flur"],
                 "hint": False, "bright_day": 100, "bright_night": 0, "wake": True, "device": "", "custom": [],
                 "saver": False, "saver_min": 5, "saver_bright": 20, "bell": True, "alarm": True,
                 "area": "", "motion": "", "popup": True, "typ": "", "start": "kacheln",
                 "np": {"tor": "", "kontakt": "", "sirene": "", "taste_l": "", "taste_r": "", "toene": True, "klick": True, "laut": 100}}
    assert b["id"] == "flur_oben_2" and b["dock_n"] == 4 and b["dock"] == [] and b["tiles"] == ["pv_jetzt", "energie_heute", "klima_mittel", "morgen"] and b["pages"] == ["start"]
    wz, leer, b3 = b["custom"]
    assert wz["name"] == "Wohnzimmer mit sehr" and wz["icon"] == "sofa" and len(wz["tiles"]) == 6
    assert wz["tiles"][:2] == [{"entity": "light.decke", "name": "Decke", "icon": "ceiling-light"}, {"entity": "scene.abend", "name": "", "icon": ""}]
    assert leer == {"name": "Seite 2", "icon": "view-dashboard", "tiles": []} and b3["name"] == "B"
    assert c["id"] == "display"
    assert len(out) == 6


def test_format() -> None:
    assert de(-0.2, 0) == "0" and de(-0.04, 1) == "0,0" and de(-1.4, 0) == "-1" and de(-1234.5, 1) == "-1.234,5"
    assert de(1234.56, 1) == "1.234,6" and kw(612) == "612 W" and kw(3240) == "3,2 kW" and kw(None) == "–"
    assert bin_of("Gelbe Tonne")[1] == "recycle" and bin_of("Restmüll")[1] == "trash-can-outline"


async def _house(hass: HomeAssistant) -> dict:
    areas = ar.async_get(hass)
    kueche, schlaf, garage = (areas.async_create(n).id for n in ("Küche", "Schlafzimmer", "Garage"))
    reg = er.async_get(hass)
    return {
        "licht": _ent(hass, reg, kueche, "light", "kueche_licht", "on", {"friendly_name": "Küche Licht"}),
        "kaffee": _ent(hass, reg, kueche, "switch", "kaffeemaschine", "on", {"friendly_name": "Kaffeemaschine"}),
        "temp_k": _ent(hass, reg, kueche, "sensor", "kueche_temp", "21.0", {"device_class": "temperature", "unit_of_measurement": "°C"}),
        "temp_s": _ent(hass, reg, schlaf, "sensor", "schlaf_temp", "19.0", {"device_class": "temperature", "unit_of_measurement": "°C"}),
        "hum_s": _ent(hass, reg, schlaf, "sensor", "schlaf_feuchte", "50", {"device_class": "humidity", "unit_of_measurement": "%"}),
        "fenster": _ent(hass, reg, schlaf, "binary_sensor", "schlafzimmer_fenster", "on", {"device_class": "window", "friendly_name": "Schlafzimmer Fenster"}),
        "tor": _ent(hass, reg, garage, "cover", "garagentor", "open", {"device_class": "garage", "friendly_name": "Garagentor"}),
    }


def _attr(hass: HomeAssistant, eid: str, key: str):
    return json.loads(hass.states.get(eid).attributes[key])


async def test_display_flow(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(dt_util.start_of_local_day() + timedelta(hours=21, minutes=30))
    ids = await _house(hass)
    hass.states.async_set("sensor.pv", "3240", {**PWR, "friendly_name": "PV Leistung"})
    hass.states.async_set("sensor.netz", "-2400", {**PWR, "friendly_name": "Netz"})
    hass.states.async_set("sensor.haus", "612", {**PWR, "friendly_name": "Hausverbrauch"})
    hass.states.async_set("sensor.akku_soc", "78", {"device_class": "battery", "unit_of_measurement": "%"})
    hass.states.async_set("weather.home", "partlycloudy", {"temperature": 7.2, "friendly_name": "Zuhause"})
    hass.states.async_set("calendar.abfall", "off", {"friendly_name": "Abfallkalender"})
    tomorrow = (dt_util.now().date() + timedelta(days=1)).isoformat()
    async_mock_service(hass, "weather", "get_forecasts", supports_response=SupportsResponse.ONLY,
                       response={"weather.home": {"forecast": [{"temperature": 9}, {"temperature": 15.4}]}})
    async_mock_service(hass, "calendar", "get_events", supports_response=SupportsResponse.ONLY,
                       response={"calendar.abfall": {"events": [{"summary": "Gelbe Tonne", "start": tomorrow, "end": tomorrow}]}})
    lights = async_mock_service(hass, "light", "turn_off")
    covers = async_mock_service(hass, "cover", "close_cover")
    # Die Szenen-Plattform lädt die Kern-Integration „homeassistant“ (wie in echtem HA immer da); erst danach ersetzen
    assert await async_setup_component(hass, "homeassistant", {})
    offs = async_mock_service(hass, "homeassistant", "turn_off")

    monitor = await _setup(hass)
    store = hass.data[DOMAIN]["store"]
    assert hass.states.get("sensor.haus_display_flur") is None
    await store.async_save({
        "header": {"pv": "sensor.pv", "grid": "sensor.netz", "power": "sensor.haus", "battery": "sensor.akku_soc"},
        "displays": [{"name": "Flur", "pages": ["energie", "klima", "haus"], "saver": True, "saver_min": 300}],
    })
    await _tick(hass)
    await _tick(hass)
    eid = "sensor.haus_display_flur"
    st = hass.states.get(eid)
    assert st is not None and st.state == str(PROTOCOL) and st.attributes["protokoll"] == PROTOCOL

    cfg = _attr(hass, eid, "einstellungen")
    assert cfg["seiten"] == ["start", "energie", "klima", "haus"] and cfg["hell_nacht"] == 10 and cfg["nacht"] is False
    assert cfg["schoner"] == 120 and cfg["schoner_hell"] == 20

    sv = _attr(hass, eid, "schoner")
    assert sv["zeile"] == [{"i": "weather-partly-cloudy", "t": "7°"}, {"i": "solar-power-variant", "t": "3,2 kW"},
                           {"i": "calendar", "t": "Morgen 15°"}, {"i": "home-account", "t": "Zuhause"}]
    assert sv["termine"] == [{"i": "recycle", "f": "#f2c230", "t": "Morgen: Gelbe Tonne", "hot": True}]
    assert sv["hinweis"] is None and sv["status"]["i"] in ("bell-alert", "alarm-light")

    kopf = _attr(hass, eid, "kopf")
    assert kopf["wetter"] == {"i": "weather-partly-cloudy", "t": "7°", "txt": "Teils bewölkt", "morgen": "morgen 15°"}
    assert kopf["modus"]["k"] == "zuhause" and kopf["modus"]["n"] == "Zuhause"

    pv, heute, klima, morgen = _attr(hass, eid, "kacheln")
    assert pv["v"] == "3,2 kW" and pv["s"] == "Haus 612 W · Netz −2,4 kW" and pv["b"] == 78 and pv["u"] == "Akku 78 %"
    assert pv["sr"] == "Haus #63c7ff 612 W# · Netz #b39cff −2,4 kW#"
    assert klima["vr"] == "20,0°  #9aa3b2 50 %#"
    assert heute["n"] == "Heute" and heute["v"].endswith("kWh")
    assert klima["v"] == "20,0°  50 %" and klima["u"] == "Außen 7,2°"
    assert morgen["n"] == "Morgen" and morgen["v"] == "Gelbe Tonne" and morgen["i"] == "recycle" and morgen["hot"] is True

    en = _attr(hass, eid, "energie")
    assert en["pv"] == "3,2 kW" and en["netz"] == "2,4 kW" and en["netz_n"] == "Einspeisung" and en["akku"] == "78 %"
    assert en["fluss"]["netz"] == -1

    rooms = _attr(hass, eid, "klima")
    assert [r["n"] for r in rooms] == ["Küche", "Schlafzimmer"] and rooms[1] == {"n": "Schlafzimmer", "t": "19,0°", "h": "50 %", "w": False}

    gn = _attr(hass, eid, "gute_nacht")
    assert gn["n"] == 4 and gn["txt"] == "4 Punkte sind noch offen."
    groups = [p["g"] for p in gn["p"]]
    assert groups == ["Garage & Tore", "Fenster & Türen", "Geräte", "Licht"]
    assert gn["p"][0] == {"g": "Garage & Tore", "i": "garage-open-variant", "n": "Garagentor", "s": "Garage · offen", "knopf": "Schließen", "ziel": f"gn:{ids['tor']}"}
    assert gn["p"][3]["n"] == "Licht" and gn["p"][3]["s"] == "Küche · an"

    hint = _attr(hass, eid, "hinweis")
    assert hint["n"] == "Gute Nacht" and hint["s"] == "4 Punkte offen" and hint["ziel"] == "seite:gute_nacht"

    haus = _attr(hass, eid, "haus")
    assert haus["modus"] == "zuhause" and [m[0] for m in haus["modi"]] == ["zuhause", "nacht", "abwesend", "urlaub"]
    assert any("Fenster" in m["t"] for m in haus["meldungen"])

    # Tippen: ein Punkt, unbekannter Punkt, unbekanntes Display, dann Hausmodus
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "flur", "ziel": f"gn:{ids['licht']}"}, blocking=True)
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "flur", "ziel": "gn:light.gibtsnicht"}, blocking=True)
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "keins", "ziel": "gn_alle"}, blocking=True)
    await hass.async_block_till_done()
    assert [c.data["entity_id"] for c in lights] == [ids["licht"]] and not covers
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "flur", "ziel": "gn_alle"}, blocking=True)
    await hass.async_block_till_done()
    assert [c.data["entity_id"] for c in covers] == [ids["tor"]] and [c.data["entity_id"] for c in offs] == [ids["kaffee"]]
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "flur", "ziel": "modus:nacht"}, blocking=True)
    await _tick(hass)
    assert monitor.house.mode == "nacht"
    assert _attr(hass, eid, "einstellungen")["nacht"] is True
    assert _attr(hass, eid, "kopf")["modus"]["k"] == "nacht"

    # Energie heute: 3,2 kW PV über 10 Minuten ≈ 0,5 kWh
    for _ in range(20):
        freezer.tick(timedelta(seconds=30))
        await _tick(hass, 31)
    heute = _attr(hass, eid, "kacheln")[1]
    assert heute["v"] in ("0,5 kWh", "0,6 kWh")

    # Display entfernen → Entität weg
    await store.async_save({**store.data, "displays": []})
    await _tick(hass)
    assert hass.states.get(eid) is None


def test_tap_service() -> None:
    from homeassistant.core import State
    from custom_components.haus_visualisierung.display import tap_service
    assert tap_service("light.flur", State("light.flur", "on")) == ("homeassistant", "toggle")
    assert tap_service("lock.tuer", State("lock.tuer", "locked")) == ("lock", "unlock")
    assert tap_service("lock.tuer", State("lock.tuer", "unlocked")) == ("lock", "lock")
    assert tap_service("scene.abend", None) == ("scene", "turn_on")
    assert tap_service("button.klingel", None) == ("button", "press")
    assert tap_service("sensor.temp", State("sensor.temp", "20")) is None


def test_device_field() -> None:
    out = sanitize_displays([{"name": "A", "device": "haus-display-a1b2c3"}, {"name": "B", "device": "haus-display-a1b2c3"},
                             {"name": "C", "device": "Böse Name!"}, {"name": "D"}])
    assert [d["device"] for d in out] == ["haus-display-a1b2c3", "", "", ""]
    assert device_service("haus-display-a1b2c3") == "haus_display_a1b2c3_haus_daten"


async def test_display_push_and_setup(hass: HomeAssistant, hass_ws_client, monkeypatch) -> None:
    """Firmware 0.2: Gerät finden, übernehmen, zuordnen; Inhalte per Push, „hallo“, Tipp mit Gerätenamen."""
    calls = async_mock_service(hass, "esphome", "haus_display_a1b2c3_haus_daten")
    fremd = async_mock_service(hass, "esphome", "haus_display_ffffff_haus_daten")
    monitor = await _setup(hass)
    store = hass.data[DOMAIN]["store"]
    entry = MockConfigEntry(domain="esphome", title="Haus Display a1b2c3", data={"device_name": "haus-display-a1b2c3", "host": "10.0.0.5"})
    entry.add_to_hass(hass)
    MockConfigEntry(domain="esphome", title="Steckdose", data={"device_name": "steckdose", "host": "10.0.0.6"}).add_to_hass(hass)
    neu = MockConfigEntry(domain="esphome", title="Haus Display b2c3d4", data={"device_name": "haus-display-b2c3d4", "host": "10.0.0.7"})
    monkeypatch.setattr(hass.config_entries.flow, "async_progress_by_handler", lambda handler, **kw: [
        {"flow_id": "f1", "handler": "esphome", "context": {"source": "zeroconf", "title_placeholders": {"name": "Haus Display b2c3d4"}}},
        {"flow_id": "f2", "handler": "esphome", "context": {"source": "zeroconf", "title_placeholders": {"name": "wohnzimmer-licht"}}}])

    async def _configure(flow_id, user_input=None):
        assert flow_id == "f1" and user_input == {}
        neu.add_to_hass(hass)
        return {"type": "create_entry", "result": neu}

    monkeypatch.setattr(hass.config_entries.flow, "async_configure", _configure)

    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": f"{DOMAIN}/display_devices"})
    res = (await ws.receive_json())["result"]
    assert "version" in res["firmware"] and "checked" in res["firmware"]
    devs = {d["name"]: d for d in res["devices"]}
    assert set(devs) == {"haus-display-a1b2c3", "haus-display-b2c3d4"}
    assert devs["haus-display-a1b2c3"]["ready"] is True and devs["haus-display-a1b2c3"]["allowed"] is False
    assert devs["haus-display-b2c3d4"]["flow_id"] == "f1" and devs["haus-display-b2c3d4"]["entry_id"] is None

    # Übernehmen: vorhandenes Gerät (nur Aktionen erlauben) und gefundenes (Erkennung bestätigen)
    await ws.send_json({"id": 2, "type": f"{DOMAIN}/display_adopt", "entry_id": entry.entry_id})
    assert (await ws.receive_json())["result"] == {"ok": True, "entry_id": entry.entry_id, "name": "haus-display-a1b2c3"}
    assert entry.options["allow_service_calls"] is True
    await ws.send_json({"id": 3, "type": f"{DOMAIN}/display_adopt", "flow_id": "f1"})
    assert (await ws.receive_json())["result"]["name"] == "haus-display-b2c3d4"
    assert neu.options["allow_service_calls"] is True
    await ws.send_json({"id": 4, "type": f"{DOMAIN}/display_adopt", "entry_id": "gibtsnicht"})
    assert (await ws.receive_json())["result"]["ok"] is False

    # Zuordnen → alle Bereiche gehen ans Gerät, danach nur Änderungen
    await store.async_save({"displays": [{"name": "Flur", "device": "haus-display-a1b2c3"}]})
    await _tick(hass)
    await _tick(hass)
    sent = {c.data["bereich"]: c.data["daten"] for c in calls}
    assert sent["protokoll"] == str(PROTOCOL) and json.loads(sent["einstellungen"])["name"] == "Flur"
    assert {k: json.loads(sent["einstellungen"])[k] for k in ("dock_n", "dock")} == {"dock_n": 4, "dock": []}
    # leeres Haus ohne Meldungen: ruhige Hinweiszeile statt leerer Fläche
    assert json.loads(sent["hinweis"]) == {"i": "shield-check", "f": "#4fd18b", "n": "Alles in Ordnung", "s": "Keine offenen Meldungen", "knopf": "", "ziel": ""}
    assert set(sent) == {"protokoll", "einstellungen", "kopf", "kacheln", "hinweis", "energie", "klima", "gute_nacht", "schoner", "klingel", "alarm", "pin", "eigene", "haus", "wecken", "popup", "termine", "heute", "wetter", "detail", "einkauf", "musik", "raum", "thermostat", "laden"}
    assert json.loads(sent["schoner"]) is None
    assert json.loads(sent["eigene"]) == []
    assert json.loads(sent["klingel"]) is None
    n = len(calls)
    await _tick(hass, 31)
    assert len(calls) == n

    await ws.send_json({"id": 5, "type": f"{DOMAIN}/display_devices"})
    assert {d["name"]: d["display"] for d in (await ws.receive_json())["result"]["devices"]}["haus-display-a1b2c3"] == "flur"

    # „hallo“ nach dem Verbinden → alles neu; Tipp mit Gerätenamen wirkt auf das zugeordnete Display
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "haus-display-a1b2c3", "ziel": "hallo"}, blocking=True)
    await hass.async_block_till_done()
    assert len(calls) == n + 25
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "haus-display-a1b2c3", "ziel": "modus:abwesend"}, blocking=True)
    await _tick(hass)
    assert monitor.house.mode == "abwesend"
    assert json.loads([c.data["daten"] for c in calls if c.data["bereich"] == "kopf"][-1])["modus"]["k"] == "abwesend"

    # Kachel antippen: entity:-Kachel schaltet, Szene löst aus, Anzeige-Kachel und falsche Nummer tun nichts
    toggles = async_mock_service(hass, "homeassistant", "toggle")
    scenes = async_mock_service(hass, "scene", "turn_on")
    hass.states.async_set("light.flur", "off")
    await store.async_save({**store.data, "displays": [{"name": "Flur", "device": "haus-display-a1b2c3",
                                                         "tiles": ["pv_jetzt", "entity:light.flur", "entity:scene.abend"]}]})
    await _tick(hass)
    for ziel in ("kachel:0", "kachel:1", "kachel:2", "kachel:7", "kachel:x"):
        await hass.services.async_call(DOMAIN, "display_tap", {"display": "haus-display-a1b2c3", "ziel": ziel}, blocking=True)
    await hass.async_block_till_done()
    assert [c.data["entity_id"] for c in toggles] == ["light.flur"] and [c.data["entity_id"] for c in scenes] == ["scene.abend"]

    # Eigene Seite: Kacheln mit eigenem Namen/Symbol, Zustand der Entität, Tipp schaltet
    hass.states.async_set("light.decke", "on", {"friendly_name": "Decke Wohnzimmer", "icon": "mdi:unbekannt"})
    await store.async_save({**store.data, "displays": [{"name": "Flur", "device": "haus-display-a1b2c3", "custom": [
        {"name": "Wohnzimmer", "icon": "sofa", "tiles": [{"entity": "light.decke"}, {"entity": "light.flur", "name": "Gang", "icon": "lamp"}]}]}]})
    await _tick(hass)
    eigene = json.loads([c.data["daten"] for c in calls if c.data["bereich"] == "eigene"][-1])
    assert eigene[0]["n"] == "Wohnzimmer" and eigene[0]["i"] == "sofa"
    assert eigene[0]["k"][0]["i"] == "lightbulb-on" and eigene[0]["k"][0]["n"] == "Decke Wohnzimmer" and eigene[0]["k"][0]["v"] == "an"
    assert eigene[0]["k"][1]["n"] == "Gang" and eigene[0]["k"][1]["i"] == "lamp" and eigene[0]["k"][1]["v"] == "aus"
    for ziel in ("eigen:0:1", "eigen:0:5", "eigen:2:0", "eigen:x"):
        await hass.services.async_call(DOMAIN, "display_tap", {"display": "haus-display-a1b2c3", "ziel": ziel}, blocking=True)
    await hass.async_block_till_done()
    assert [c.data["entity_id"] for c in toggles] == ["light.flur", "light.flur"]
    # Zustand ändert sich → nur der Bereich „eigene“ (und was davon abhängt) geht neu ans Gerät
    m = len(calls)
    hass.states.async_set("light.decke", "off", {"friendly_name": "Decke Wohnzimmer"})
    await _tick(hass)
    assert "eigene" in [c.data["bereich"] for c in calls[m:]]

    # Fremdes Gerät meldet sich → „nicht zugeordnet“; Zuordnung entfernen → Gerät zeigt das wieder
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "haus-display-ffffff", "ziel": "hallo"}, blocking=True)
    await hass.async_block_till_done()
    assert [(c.data["bereich"], c.data["daten"]) for c in fremd] == [("protokoll", "")]
    await store.async_save({**store.data, "displays": [{"name": "Flur"}]})
    await _tick(hass)
    assert (calls[-1].data["bereich"], calls[-1].data["daten"]) == ("protokoll", "")


async def test_display_firmware_update(hass: HomeAssistant, hass_ws_client) -> None:
    """Update über das Netz: Update-Entität je Gerät, „Installieren“ und Websocket schicken Adresse und MD5 ans Gerät."""
    from homeassistant.exceptions import HomeAssistantError
    from homeassistant.helpers import device_registry as dr
    from homeassistant.helpers import entity_registry as er

    hass.config.internal_url = "http://10.0.0.2:8123"
    entry = MockConfigEntry(domain="esphome", title="Haus Display a1b2c3", data={"device_name": "haus-display-a1b2c3", "host": "10.0.0.5"})
    entry.add_to_hass(hass)
    dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, connections={(dr.CONNECTION_NETWORK_MAC, "aa:bb:cc:a1:b2:c3")},
                                           name="Haus Display a1b2c3", sw_version="0.3.0 (ESPHome 2026.11.0)")
    await _setup(hass)
    fw = hass.data[DOMAIN]["firmware_store"]  # wie aus GitHub geladen (firmware.py)
    fw.meta, fw.md5 = {"version": "0.4.0", "protokoll": PROTOCOL}, "0123456789abcdef0123456789abcdef"
    fw._publish()
    await _tick(hass, 31)
    eid = er.async_get(hass).async_get_entity_id("update", DOMAIN, "haus_display_firmware_haus-display-a1b2c3")
    assert eid
    st = hass.states.get(eid)
    assert st.state == "on" and st.attributes["installed_version"] == "0.3.0" and st.attributes["latest_version"] == "0.4.0"

    # Gerät ohne Aktion (Firmware vor 0.3.0 bzw. offline) → verständlicher Fehler
    try:
        await hass.services.async_call("update", "install", {"entity_id": eid}, blocking=True)
        raise AssertionError("Fehler erwartet")
    except HomeAssistantError as err:
        assert "per USB" in str(err)

    calls = async_mock_service(hass, "esphome", "haus_display_a1b2c3_haus_update")
    await hass.services.async_call("update", "install", {"entity_id": eid}, blocking=True)
    assert len(calls) == 1
    assert calls[0].data["adresse"].startswith("http://10.0.0.2:8123/haus_visualisierung_firmware/0.4.0/")
    assert calls[0].data["adresse"].endswith("/haus-display.ota.bin")
    assert calls[0].data["pruefsumme"] == "0123456789abcdef0123456789abcdef"
    assert hass.states.get(eid).attributes["in_progress"] is True

    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": f"{DOMAIN}/display_devices"})
    dev = (await ws.receive_json())["result"]["devices"][0]
    assert dev["update"] is True and dev["ota"] is True and dev["version"] == "0.3.0"
    await ws.send_json({"id": 2, "type": f"{DOMAIN}/display_update", "device": "haus-display-a1b2c3"})
    assert (await ws.receive_json())["result"] == {"ok": True, "version": "0.4.0"}
    await ws.send_json({"id": 3, "type": f"{DOMAIN}/display_update", "device": "haus-display-ffffff"})
    assert (await ws.receive_json())["result"]["ok"] is False
    assert len(calls) == 2


async def test_display_doorbell(hass: HomeAssistant, hass_ws_client, freezer: FrozenDateTimeFactory) -> None:
    """Klingel wie im Panel: Overlay mit Kamerabild, „Tür öffnen“ mit Impuls, Schließen nach der Zeit, Test aus dem Reiter."""
    calls = async_mock_service(hass, "esphome", "haus_display_a1b2c3_haus_daten")
    on = async_mock_service(hass, "switch", "turn_on")
    off = async_mock_service(hass, "switch", "turn_off")
    hass.config.internal_url = "http://10.0.0.2:8123"
    reg = er.async_get(hass)
    from homeassistant.helpers import device_registry as dr
    cfg_entry = MockConfigEntry(domain="unifiprotect")
    cfg_entry.add_to_hass(hass)
    dev = dr.async_get(hass).async_get_or_create(config_entry_id=cfg_entry.entry_id, identifiers={("unifiprotect", "g4")})
    reg.async_get_or_create("event", "unifiprotect", "g4_ring", suggested_object_id="g4_doorbell", device_id=dev.id)
    reg.async_get_or_create("camera", "unifiprotect", "g4_cam", suggested_object_id="g4_hoch", device_id=dev.id)
    hass.states.async_set("camera.einfahrt", "idle", {"access_token": "falsch"})
    hass.states.async_set("camera.g4_hoch", "idle", {"access_token": "abc", "friendly_name": "Haustür"})
    # nach einem Neustart: Ereignis-Entität „unknown“ bis zum ersten Klingeln
    hass.states.async_set("event.g4_doorbell", "unknown", {"device_class": "doorbell"})
    hass.states.async_set("switch.tueroeffner", "off")
    await _setup(hass)
    store = hass.data[DOMAIN]["store"]
    await store.async_save({"doorbell": {"lock": "switch.tueroeffner", "timeout": 30, "pulse": 2},
                            "displays": [{"name": "Flur", "device": "haus-display-a1b2c3"}, {"name": "Küche", "bell": False}]})
    await _tick(hass)
    last = lambda: json.loads([c.data["daten"] for c in calls if c.data["bereich"] == "klingel"][-1])  # noqa: E731
    assert last() is None
    hub = hass.data[DOMAIN]["displays"]
    assert hub.bell_entity() == "event.g4_doorbell" and hub.bell_camera() == "camera.g4_hoch"

    # Erstes Klingeln nach dem Neustart (unknown → Zeitstempel) → Overlay
    now = lambda: dt_util.utcnow().isoformat()  # noqa: E731
    hass.states.async_set("event.g4_doorbell", now(), {"device_class": "doorbell", "event_type": "ring"})
    await hass.async_block_till_done()
    k = last()
    assert k["t"] == "Es klingelt" and k["s"].startswith("Haustür · ") and k["tuer"] is True and k["offen"] is False
    assert k["bild"] == "http://10.0.0.2:8123/api/camera_proxy/camera.g4_hoch?token=abc&width=432&height=243"
    assert json.loads(hub.payloads["kueche"]["klingel"]) is None
    freezer.tick(timedelta(seconds=10))
    hass.states.async_set("event.g4_doorbell", now(), {"device_class": "doorbell", "event_type": "ring"})
    await hass.async_block_till_done()
    assert last()["t"] == "Es klingelt erneut" and last()["n"] == k["n"] + 1
    n2 = last()["n"]
    # nur Attribute geändert, oder Entität nach Verbindungsabbruch wieder da (alter Zeitstempel) → kein Klingeln
    st = hass.states.get("event.g4_doorbell").state
    hass.states.async_set("event.g4_doorbell", st, {"device_class": "doorbell", "event_type": "ring", "x": 1})
    hass.states.async_set("event.g4_doorbell", "unavailable", {"device_class": "doorbell"})
    hass.states.async_set("event.g4_doorbell", "2026-01-01T00:00:00+00:00", {"device_class": "doorbell", "event_type": "ring"})
    await hass.async_block_till_done()
    assert last()["n"] == n2

    # „Tür öffnen“ vom Display: Schalter ein, nach dem Impuls aus; Overlay bleibt noch kurz offen
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "haus-display-a1b2c3", "ziel": "klingel:tuer"}, blocking=True)
    await hass.async_block_till_done()
    assert [c.data["entity_id"] for c in on] == ["switch.tueroeffner"] and not off and last()["offen"] is True
    freezer.tick(timedelta(seconds=3))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert [c.data["entity_id"] for c in off] == ["switch.tueroeffner"]
    freezer.tick(timedelta(seconds=13))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert last() is None
    # ohne Klingeln tut „Tür öffnen“ nichts
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "haus-display-a1b2c3", "ziel": "klingel:tuer"}, blocking=True)
    await hass.async_block_till_done()
    assert len(on) == 1

    # Test aus dem Reiter Displays; schließt nach der eingestellten Zeit
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": f"{DOMAIN}/display_bell_test"})
    assert (await ws.receive_json())["result"] == {"ok": True}
    await hass.async_block_till_done()
    assert last()["t"] == "Test: Es klingelt"
    freezer.tick(timedelta(seconds=31))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert last() is None
    await store.async_save({**store.data, "displays": [{"name": "Flur", "device": "haus-display-a1b2c3", "bell": False}]})
    await _tick(hass)
    await ws.send_json({"id": 2, "type": f"{DOMAIN}/display_bell_test"})
    assert (await ws.receive_json())["result"]["ok"] is False


async def test_display_stellen_und_rueckmeldung(hass: HomeAssistant) -> None:
    """Kacheln melden, ob ein Tipp schaltet (a) und ob sie per langem Tippen stellbar sind (w/wa); wert:-Tipps stellen."""
    calls = async_mock_service(hass, "esphome", "haus_display_a1b2c3_haus_daten")
    on = async_mock_service(hass, "light", "turn_on")
    off = async_mock_service(hass, "light", "turn_off")
    pos = async_mock_service(hass, "cover", "set_cover_position")
    hass.states.async_set("light.decke", "on", {"supported_color_modes": ["brightness"], "brightness": 128})
    hass.states.async_set("light.flur", "off", {"supported_color_modes": ["onoff"]})
    hass.states.async_set("cover.rollo", "open", {"supported_features": 15, "current_position": 40})
    hass.states.async_set("sensor.temp", "21.5", {"unit_of_measurement": "°C"})
    await _setup(hass)
    store = hass.data[DOMAIN]["store"]
    await store.async_save({"displays": [{"name": "Flur", "device": "haus-display-a1b2c3",
                                          "tiles": ["entity:light.decke", "entity:light.flur", "entity:cover.rollo", "entity:sensor.temp"],
                                          "custom": [{"name": "WZ", "tiles": [{"entity": "cover.rollo"}]}]}]})
    await _tick(hass)
    sent = {c.data["bereich"]: c.data["daten"] for c in calls}
    k = json.loads(sent["kacheln"])
    assert (k[0]["a"], k[0]["w"], k[0]["wa"]) == (True, 50, "hell")
    assert k[1]["a"] is True and "w" not in k[1]
    assert (k[2]["w"], k[2]["wa"]) == (40, "pos")
    assert "a" not in k[3] and "w" not in k[3]
    e = json.loads(sent["eigene"])[0]["k"][0]
    assert (e["a"], e["w"], e["wa"]) == (True, 40, "pos")

    for ziel in ("wert:kachel:0:70", "wert:kachel:0:0", "wert:eigen:0:0:120", "wert:kachel:1:50", "wert:kachel:3:10", "wert:kachel:9:5", "wert:x"):
        await hass.services.async_call(DOMAIN, "display_tap", {"display": "haus-display-a1b2c3", "ziel": ziel}, blocking=True)
    await hass.async_block_till_done()
    assert [c.data for c in on] == [{"entity_id": "light.decke", "brightness_pct": 70}]
    assert [c.data for c in off] == [{"entity_id": "light.decke"}]
    assert [c.data for c in pos] == [{"entity_id": "cover.rollo", "position": 100}]


async def test_display_push_gedrosselt(hass: HomeAssistant) -> None:
    """Messwerte gehen gebündelt (SENSOR_DELAY) ans Display, Schaltzustände sofort; ein Schalter zieht den Push vor."""
    calls = async_mock_service(hass, "esphome", "haus_display_a1b2c3_haus_daten")
    hass.states.async_set("light.decke", "on", {"supported_color_modes": ["onoff"]})
    hass.states.async_set("sensor.temp", "21.5", {"unit_of_measurement": "°C"})
    await _setup(hass)
    await hass.data[DOMAIN]["store"].async_save({"displays": [{"name": "Flur", "device": "haus-display-a1b2c3",
                                                               "tiles": ["entity:light.decke", "entity:sensor.temp"]}]})
    await _tick(hass)
    hub = hass.data[DOMAIN]["displays"]
    assert "sensor.temp" in hub._watched and "light.decke" in hub._watched

    def kacheln():
        return [json.loads(c.data["daten"]) for c in calls if c.data["bereich"] == "kacheln"]

    n = len(kacheln())
    hass.states.async_set("sensor.temp", "22.5", {"unit_of_measurement": "°C"})
    await _tick(hass, 2)
    assert len(kacheln()) == n                      # Messwert wartet noch
    await _tick(hass, 11)
    assert len(kacheln()) == n + 1 and "22,5" in json.dumps(kacheln()[-1], ensure_ascii=False)

    hass.states.async_set("sensor.temp", "23.5", {"unit_of_measurement": "°C"})
    hass.states.async_set("light.decke", "off", {"supported_color_modes": ["onoff"]})
    await _tick(hass, 2)                            # Licht zieht den Push vor und nimmt den Messwert mit
    assert len(kacheln()) == n + 2 and "23,5" in json.dumps(kacheln()[-1], ensure_ascii=False)
    await _tick(hass, 11)
    assert len(kacheln()) == n + 2                  # kein zweiter Push hinterher


def test_sanitize_wallpanel_saver() -> None:
    wp = sanitize({"wallpanel": {"night_from": "22:30", "night_to": "7:05", "clock_size": "xl", "sv_indoor": "<b>",
                                 "sv_date": False, "sv_status": "nein"}})["wallpanel"]
    assert wp["night_from"] == "22:30" and wp["night_to"] == "07:05" and wp["clock_size"] == "l" and wp["sv_indoor"] == ""
    assert wp["sv_date"] is False and wp["sv_status"] is True and wp["sv_weather"] is True
    wp = sanitize({"wallpanel": {"night_from": "25:00", "clock_size": "s", "sv_indoor": "avg"}})["wallpanel"]
    assert wp["night_from"] == "23:00" and wp["clock_size"] == "s" and wp["sv_indoor"] == "avg"


async def test_schoner_einstellungen_und_aussentemperatur(hass: HomeAssistant) -> None:
    """Außentemperatur vom Außenfühler (nicht Wintergarten), Elemente des Schoners abschaltbar, Innentemperatur."""
    await _house(hass)
    hass.states.async_set("sensor.wintergarten_temperatur", "24.0", {"device_class": "temperature", "unit_of_measurement": "°C"})
    hass.states.async_set("sensor.aussen_temperatur", "3.6", {"device_class": "temperature", "unit_of_measurement": "°C"})
    hass.states.async_set("sensor.pv", "3240", {**PWR, "friendly_name": "PV Leistung"})
    hass.states.async_set("weather.home", "partlycloudy", {"temperature": 7.2, "friendly_name": "Zuhause"})
    async_mock_service(hass, "weather", "get_forecasts", supports_response=SupportsResponse.ONLY,
                       response={"weather.home": {"forecast": [{"temperature": 9}, {"temperature": 15.4}]}})
    monitor = await _setup(hass)
    store = hass.data[DOMAIN]["store"]
    await store.async_save({"header": {"pv": "sensor.pv"}, "displays": [{"name": "Flur", "saver": True}]})
    await _tick(hass)
    await _tick(hass)
    eid = "sensor.haus_display_flur"
    assert monitor._outdoor["temperature"] == "sensor.aussen_temperatur"
    assert _attr(hass, eid, "kopf")["wetter"]["t"] == "4°"
    assert _attr(hass, eid, "schoner")["zeile"][0] == {"i": "weather-partly-cloudy", "t": "4°"}

    await store.async_save({"header": {"pv": "sensor.pv"}, "displays": [{"name": "Flur", "saver": True}],
                            "wallpanel": {"sv_weather": False, "sv_pv": False, "sv_status": False, "sv_indoor": "avg"}})
    await _tick(hass)
    await _tick(hass)
    sv = _attr(hass, eid, "schoner")
    assert sv["zeile"] == [{"i": "home-thermometer", "t": "20,0°"}, {"i": "calendar", "t": "Morgen 15°"}, {"i": "home-account", "t": "Zuhause"}]
    assert sv["status"] is None


async def test_display_alarm_vollbild(hass: HomeAssistant) -> None:
    """Alarm-Vollbild: neuer Alarm → Bereich alarm; Quittieren/1 h stumm am Display; Warnungen und abgeschaltete Displays nicht."""
    async_mock_service(hass, "notify", "persistent_notification")
    calls = async_mock_service(hass, "esphome", "haus_display_a1b2c3_haus_daten")
    ids = await _house_alarm(hass)
    monitor = await _setup(hass)
    store = hass.data[DOMAIN]["store"]
    await store.async_save({"displays": [{"name": "Flur", "device": "haus-display-a1b2c3"}, {"name": "Küche", "alarm": False}]})
    await _tick(hass)
    assert _attr(hass, "sensor.haus_display_flur", "alarm") is None

    # Fenster offen ist nur eine Warnung: kein Vollbild
    hass.states.async_set(ids["fenster"], "on", {"device_class": "window", "friendly_name": "Schlafzimmer Fenster"})
    hass.states.async_set(ids["rauch"], "on", {"device_class": "smoke", "friendly_name": "Wohnzimmer Rauchmelder"})
    await _tick(hass)
    await _tick(hass)
    key = next(k for k, a in monitor.book.alarms.items() if a.get("level") == "alarm")
    al = _attr(hass, "sensor.haus_display_flur", "alarm")
    a = monitor.book.alarms[key]
    assert al["k"] == key and al["t"] == a["title"] and al["mehr"] == 0
    assert al["s"].endswith(f"seit {dt_util.as_local(dt_util.utc_from_timestamp(a['since'])).strftime('%H:%M')}")
    assert al["i"] and _attr(hass, "sensor.haus_display_kueche", "alarm") is None
    assert json.loads({c.data["bereich"]: c.data["daten"] for c in calls}["alarm"])["k"] == key

    # falscher Schlüssel bzw. unbekanntes Ziel ändern nichts
    for ziel in ("alarm:ok:gibtsnicht", "alarm:weg:" + key):
        await hass.services.async_call(DOMAIN, "display_tap", {"display": "haus-display-a1b2c3", "ziel": ziel}, blocking=True)
    assert monitor.book.alarms[key]["status"] == "neu"

    # 1 h stumm am Display → stumm für 60 min, Vollbild weg
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "haus-display-a1b2c3", "ziel": f"alarm:stumm:{key}"}, blocking=True)
    await _tick(hass)
    a = monitor.book.alarms[key]
    assert a["status"] == "stumm" and a["mute_by"] == "Display Flur" and 3500 < a["mute_until"] - time.time() <= 3600
    assert _attr(hass, "sensor.haus_display_flur", "alarm") is None

    # Stummschaltung aufheben → wieder da; Quittieren am Display
    monitor.async_action(key, "unmute")
    await _tick(hass)
    assert _attr(hass, "sensor.haus_display_flur", "alarm")["k"] == key
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "haus-display-a1b2c3", "ziel": f"alarm:ok:{key}"}, blocking=True)
    await _tick(hass)
    assert monitor.book.alarms[key]["status"] == "quittiert" and monitor.book.alarms[key]["ack_by"] == "Display Flur"
    assert _attr(hass, "sensor.haus_display_flur", "alarm") is None


def test_sanitize_raum_bewegung_popup() -> None:
    d = sanitize_displays([{"name": "A", "area": "kueche", "motion": "binary_sensor.flur_bewegung", "popup": False},
                           {"name": "B", "area": "<b>", "motion": "kaputt", "popup": "ja"}])
    assert (d[0]["area"], d[0]["motion"], d[0]["popup"]) == ("kueche", "binary_sensor.flur_bewegung", False)
    assert (d[1]["area"], d[1]["motion"], d[1]["popup"]) == ("", "", True)


async def test_display_raumseite_co2(hass: HomeAssistant) -> None:
    """CO₂-Ampel im Kopf der Raumseite (Feld „l“): Farbe nach den Schwellen der Luftqualität, ohne Fühler kein Feld."""
    from custom_components.haus_visualisierung.display import C_ALERT, C_OK, C_WARM

    areas = ar.async_get(hass)
    bad = areas.async_create("Bad").id
    flur = areas.async_create("Flur").id
    reg = er.async_get(hass)
    _ent(hass, reg, bad, "sensor", "bad_temp", "22.5", {"device_class": "temperature", "unit_of_measurement": "°C"})
    co2 = _ent(hass, reg, bad, "sensor", "bad_co2", "1520", {"device_class": "carbon_dioxide", "unit_of_measurement": "ppm"})
    _ent(hass, reg, flur, "sensor", "flur_temp", "20", {"device_class": "temperature", "unit_of_measurement": "°C"})
    await _setup(hass)
    custom = [{"name": "Eins", "tiles": [{"entity": "light.x"}]}]
    await hass.data[DOMAIN]["store"].async_save({"displays": [{"name": "Bad", "area": bad, "custom": custom},
                                                              {"name": "Flur", "area": flur, "custom": custom}]})
    await _tick(hass)
    pages = _attr(hass, "sensor.haus_display_bad", "eigene")
    assert pages[0]["l"] == {"i": "molecule-co2", "f": C_ALERT, "v": "1.520 ppm"} and "l" not in pages[1]
    assert all("l" not in p for p in _attr(hass, "sensor.haus_display_flur", "eigene"))  # Raum ohne CO₂-Fühler
    for val, color in (("1100", C_WARM), ("640", C_OK)):
        hass.states.async_set(co2, val, {"device_class": "carbon_dioxide", "unit_of_measurement": "ppm"})
        await _tick(hass, 15)
        assert _attr(hass, "sensor.haus_display_bad", "eigene")[0]["l"]["f"] == color
    hass.states.async_set(co2, "unavailable", {"device_class": "carbon_dioxide"})
    await _tick(hass, 15)
    assert "l" not in _attr(hass, "sensor.haus_display_bad", "eigene")[0]


async def test_display_raumseite(hass: HomeAssistant) -> None:
    """Raum je Display: erste eigene Seite mit Temperatur, Feuchte, Licht und Rollos des Bereichs; Tipps zählen sie mit."""
    on = async_mock_service(hass, "light", "toggle")
    areas = ar.async_get(hass)
    bad = areas.async_create("Bad", icon="mdi:shower").id
    reg = er.async_get(hass)
    temp = _ent(hass, reg, bad, "sensor", "bad_temp", "22.5", {"device_class": "temperature", "unit_of_measurement": "°C"})
    hum = _ent(hass, reg, bad, "sensor", "bad_feuchte", "61", {"device_class": "humidity", "unit_of_measurement": "%"})
    lights = [_ent(hass, reg, bad, "light", f"bad_licht_{i}", "off", {"friendly_name": f"Bad Licht {i}"}) for i in range(4)]
    covers = [_ent(hass, reg, bad, "cover", f"bad_rollo_{i}", "open", {"friendly_name": f"Bad Rollo {i}"}) for i in range(3)]
    await _setup(hass)
    store = hass.data[DOMAIN]["store"]
    custom = [{"name": n, "tiles": [{"entity": "light.x"}]} for n in ("Eins", "Zwei", "Drei")]
    disp = {"displays": [{"name": "Bad", "area": bad, "custom": custom}, {"name": "Flur", "area": "gibtsnicht", "custom": custom}]}
    await store.async_save(disp)
    await _tick(hass)
    pages = _attr(hass, "sensor.haus_display_bad", "eigene")
    assert [p["n"] for p in pages] == ["Bad", "Eins", "Zwei"] and pages[0]["i"] == "shower"
    k = pages[0]["k"]
    assert [x["n"] for x in k[:2]] == ["Raumklima", "Hausmodus"] and k[0]["v"] == "22,5 °C" and k[0]["s"] == "Feuchte 61 %"
    assert k[1]["v"] == "Zuhause" and k[1]["s"] == "Tippen: Nacht" and k[1]["a"] is True
    assert len(k) == 6 and [x["i"] for x in k[2:]].count("window-shutter") == 2  # zwei Lichter, zwei Rollos
    # ohne gültigen Raum bleiben die drei eigenen Seiten
    assert [p["n"] for p in _attr(hass, "sensor.haus_display_flur", "eigene")] == ["Eins", "Zwei", "Drei"]
    # eigen:0:2 = erstes Licht der Raumseite
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "bad", "ziel": "eigen:0:2"}, blocking=True)
    await hass.async_block_till_done()
    assert [c.data for c in on] == [{"entity_id": [lights[0]]}]
    assert temp and hum and covers
    # eigen:0:1 = Hausmodus: Zuhause → Nacht → Zuhause
    monitor = hass.data[DOMAIN]["monitor"]
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "bad", "ziel": "eigen:0:1"}, blocking=True)
    assert monitor.house.mode == "nacht"
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "bad", "ziel": "eigen:0:1"}, blocking=True)
    assert monitor.house.mode == "zuhause"
    # eigene Szenen des Raums kommen nach dem Hausmodus (höchstens zwei)
    scenes = {"scenes": {sid: {"name": f"Szene {sid}", "icon": "mdi:palette", "area": bad, "ents": {lights[0]: {"on": True}}}
                         for sid in ("abend", "hell", "dritte")}}
    await store.async_save({**disp, **scenes})
    await _tick(hass)
    k = _attr(hass, "sensor.haus_display_bad", "eigene")[0]["k"]
    assert [x["n"] for x in k[2:4]] == ["Szene abend", "Szene hell"] and k[2]["i"] == "palette" and k[2]["a"] is True
    # ohne Hausmodus keine Kachel dafür
    await store.async_save({**disp, **scenes, "house_mode": {"enabled": False}})
    await _tick(hass)
    assert "Hausmodus" not in [x["n"] for x in _attr(hass, "sensor.haus_display_bad", "eigene")[0]["k"]]


async def test_display_wecken_bewegung(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Bewegungsmelder je Display: Bewegung → Bereich wecken mit neuem n; bleibt er an, alle 30 s neu; aus → null."""
    calls = async_mock_service(hass, "esphome", "haus_display_a1b2c3_haus_daten")
    hass.states.async_set("binary_sensor.flur_bewegung", "off", {"device_class": "motion"})
    monitor = await _setup(hass)
    store = hass.data[DOMAIN]["store"]
    await store.async_save({"displays": [{"name": "Flur", "device": "haus-display-a1b2c3", "motion": "binary_sensor.flur_bewegung",
                                          "bright_day": 70, "bright_night": 0}, {"name": "Küche"}]})
    await _tick(hass)
    assert _attr(hass, "sensor.haus_display_flur", "wecken") is None
    hass.states.async_set("binary_sensor.flur_bewegung", "on", {"device_class": "motion"})
    await _tick(hass)
    w1 = _attr(hass, "sensor.haus_display_flur", "wecken")
    assert w1["h"] == 70 and w1["s"] == 60 and _attr(hass, "sensor.haus_display_kueche", "wecken") is None
    assert json.loads([c.data["daten"] for c in calls if c.data["bereich"] == "wecken"][-1])["n"] == w1["n"]
    # Melder bleibt an: nach dem 30-s-Takt neues n
    freezer.tick(timedelta(seconds=31))
    await _tick(hass, 0)
    assert _attr(hass, "sensor.haus_display_flur", "wecken")["n"] > w1["n"]
    hass.states.async_set("binary_sensor.flur_bewegung", "off", {"device_class": "motion"})
    await _tick(hass)
    assert _attr(hass, "sensor.haus_display_flur", "wecken") is None
    # nachts mit der Nacht-Helligkeit, mindestens 10 %
    monitor.house.set_mode("nacht", "Test", "test")
    hass.states.async_set("binary_sensor.flur_bewegung", "on", {"device_class": "motion"})
    await _tick(hass)
    assert _attr(hass, "sensor.haus_display_flur", "wecken")["h"] == 10


async def test_display_popup(hass: HomeAssistant, monkeypatch) -> None:
    """Popups: neue Warnung bzw. fertiges Gerät → Bereich popup; OK schließt (Gerät quittiert); Bestehendes beim Start nicht."""
    async_mock_service(hass, "notify", "persistent_notification")
    ids = await _house_alarm(hass)
    hass.states.async_set(ids["badfenster"], "on", {"device_class": "window", "friendly_name": "Bad Fenster"})
    monitor = await _setup(hass)
    store = hass.data[DOMAIN]["store"]
    await store.async_save({"displays": [{"name": "Flur"}, {"name": "Küche", "popup": False}, {"name": "Bad", "alarm": False}]})
    await _tick(hass)
    await _tick(hass)
    assert _attr(hass, "sensor.haus_display_flur", "popup") is None  # Bad-Fenster war schon offen

    hass.states.async_set(ids["fenster"], "on", {"device_class": "window", "friendly_name": "Schlafzimmer Fenster"})
    await _tick(hass)
    await _tick(hass)
    p = _attr(hass, "sensor.haus_display_flur", "popup")
    assert p and "Schlafzimmer" in p["t"] and p["mehr"] == 0 and p["wecken"] is True and p["f"] == "#ffc457"
    assert _attr(hass, "sensor.haus_display_kueche", "popup") is None

    # Alarm: Popup nur am Display ohne Vollbild
    hass.states.async_set(ids["rauch"], "on", {"device_class": "smoke", "friendly_name": "Wohnzimmer Rauchmelder"})
    await _tick(hass)
    await _tick(hass)
    assert _attr(hass, "sensor.haus_display_flur", "popup")["mehr"] == 0
    assert _attr(hass, "sensor.haus_display_bad", "popup")["mehr"] == 1

    # OK schließt; falsches n ändert nichts
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "flur", "ziel": "popup:ok:9999"}, blocking=True)
    assert _attr(hass, "sensor.haus_display_flur", "popup")["n"] == p["n"]
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "flur", "ziel": f"popup:ok:{p['n']}"}, blocking=True)
    await hass.async_block_till_done()
    assert _attr(hass, "sensor.haus_display_flur", "popup") is None

    # erledigte Meldung verschwindet von selbst
    hass.states.async_set(ids["fenster"], "off", {"device_class": "window", "friendly_name": "Schlafzimmer Fenster"})
    await _tick(hass)
    await _tick(hass)
    assert "Wohnzimmer" in _attr(hass, "sensor.haus_display_bad", "popup")["t"]

    # fertiges Gerät: OK quittiert es
    acked = []
    rows = [{"id": "wash", "name": "Waschmaschine", "icon": "mdi:washing-machine", "state": "fertig"}]
    monkeypatch.setattr(monitor.appliances, "snapshot", lambda: rows)
    monkeypatch.setattr(monitor.appliances, "ack", lambda aid: acked.append(aid) or rows.clear() or True)
    hass.data[DOMAIN]["displays"].update()
    p = _attr(hass, "sensor.haus_display_flur", "popup")
    assert p["t"] == "Waschmaschine fertig" and p["i"] == "washing-machine"
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "flur", "ziel": f"popup:ok:{p['n']}"}, blocking=True)
    await hass.async_block_till_done()
    assert acked == ["wash"] and _attr(hass, "sensor.haus_display_flur", "popup") is None


async def test_termine_ganztags_und_uhrzeit(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Nächster Termin: laufende Ganztags-Termine zählen zu heute, begonnene erst mit ihrem Ende vorbei, Doppelte nur einmal."""
    freezer.move_to(dt_util.start_of_local_day() + timedelta(hours=10, minutes=30))
    d = lambda n: (dt_util.now().date() + timedelta(days=n)).isoformat()  # noqa: E731
    at = lambda n, h: (dt_util.start_of_local_day() + timedelta(days=n, hours=h)).isoformat()  # noqa: E731
    hass.states.async_set("calendar.familie", "on", {"friendly_name": "Familie"})
    hass.states.async_set("calendar.tobias", "on", {"friendly_name": "Tobias"})
    async_mock_service(hass, "calendar", "get_events", supports_response=SupportsResponse.ONLY, response={
        "calendar.familie": {"events": [
            {"summary": "Urlaub", "start": d(-2), "end": d(3)},           # läuft seit vorgestern
            {"summary": "Gestern", "start": d(-1), "end": d(0)},          # gestern vorbei
            {"summary": "Zahnarzt", "start": at(0, 10), "end": at(0, 11)},  # hat begonnen, läuft noch
            {"summary": "Frühstück", "start": at(0, 8), "end": at(0, 9)},   # vorbei
            {"summary": "Training", "start": at(1, 18), "end": at(1, 19)},
        ]},
        "calendar.tobias": {"events": [{"summary": "Zahnarzt", "start": at(0, 10), "end": at(0, 11)}]},
    })
    await _setup(hass)
    hub = hass.data[DOMAIN]["displays"]
    store = hass.data[DOMAIN]["store"]
    await store.async_save({"termine": {"cals": {"calendar.familie": "event", "calendar.tobias": "event"}}})
    await hub._load_calendars(hub.calendars())
    assert hub.termine()["events"] == ["Urlaub", "10:00 Zahnarzt", "morgen 18:00 Training"]


async def test_display_wetter_und_was_war_los(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Seite „Wetter“ (Stundenverlauf skaliert auf 0–100) und „Was war los?“ auf der Seite Haus (Firmware ab 0.11.0)."""
    freezer.move_to(dt_util.start_of_local_day() + timedelta(hours=10, minutes=20))
    start = dt_util.start_of_local_day() + timedelta(hours=10)
    hass.states.async_set("weather.home", "rainy", {"friendly_name": "Zuhause", "temperature": 6.4, "supported_features": 3})
    hourly = [{"datetime": (start + timedelta(hours=h)).isoformat(), "temperature": 4 + h, "precipitation": 0.4 if h in (2, 3) else 0}
              for h in range(14)]
    async_mock_service(hass, "weather", "get_forecasts", supports_response=SupportsResponse.ONLY,
                       response={"weather.home": {"forecast": hourly}})
    monitor = await _setup(hass)
    hub = hass.data[DOMAIN]["displays"]
    store = hass.data[DOMAIN]["store"]
    await store.async_save({"displays": [{"name": "Flur", "pages": ["start", "wetter", "haus"]}]})
    await hub._load_hourly("weather.home")
    w = hub.wetter()
    assert w["i"] == "weather-rainy" and w["jetzt"] == "6° · Regen"
    assert w["h"] == [f"{10 + h:02d}" for h in range(12)]
    assert w["t"][0] < w["t"][-1] and min(w["t"]) >= 0 and max(w["t"]) <= 100 and w["t_v"] == "4° bis 15°"
    assert w["r"] == [0, 0, 40, 40] + [0] * 8 and w["r_v"] == "0,8 mm · ab 12 Uhr"
    assert w["p"] == [] and w["p_v"] == "keine Prognose"
    # Wetterzeile der Seite „Heute“: ohne Tagesvorhersage Tief/Hoch aus den restlichen Stunden des Tages
    assert hub.heute() == {"i": "weather-rainy", "t": "6°", "s": "4° bis 17° · Regen ab 12 Uhr"}
    hub._weather = {**hub._weather, "eid": "weather.home", "days": [{"temperature": 9.2, "templow": 1.6}]}
    assert hub.heute()["s"] == "2° bis 9° · Regen ab 12 Uhr"
    # Solarprognose je Stunde (Wh) wie aus dem Energie-Dashboard
    hub._pv["wh"] = {(start + timedelta(hours=h)).timestamp(): v for h, v in ((0, 1200.0), (1, 2400.0), (2, 0.0))}
    w = hub.wetter()
    assert w["p"][:3] == [50, 100, 0] and w["p"][3] == -1 and w["p_v"] == "3,6 kWh · bis 2,4 kW"

    # „Was war los?“: Klingel und Alarm aus Klingel-Protokoll und Alarmprotokoll, neueste zuerst
    now = time.time()
    hass.data[DOMAIN]["rings"].rings.append({"ts": now - 600})
    monitor.book.log.append({"ts": now - 60, "type": "neu", "title": "Wasser im Keller", "level": "alarm", "key": "x"})
    monitor.book.log.append({"ts": now - 30, "type": "modus", "title": "Hausmodus Nacht", "mode": "nacht"})  # gehört nicht dazu
    await hub._load_los()
    los = hub.los()
    assert los == [{"z": "10:19", "i": "alert", "f": "#ff6b5b", "t": "Wasser im Keller"},
                   {"z": "10:10", "i": "doorbell-video", "f": "#5aa0ff", "t": "Es hat geklingelt"}]
    d = hub.displays[0]
    payload = hub.build(d)
    assert json.loads(payload["haus"])["los"] == los and json.loads(payload["wetter"])["h"]
    assert json.loads(hub.build({**d, "pages": ["start"]})["wetter"]) is None


def test_detail_hilfen() -> None:
    """Säulen skalieren und Strompreis-Vorschau aus den Attributen lesen (Detailansicht, Firmware ab 0.12.0)."""
    from custom_components.haus_visualisierung.display_detail import price_slots, scale

    assert scale([]) == [] and scale([None, None]) == []
    assert scale([0, 50, 100, None], lo=0) == [0, 50, 100, -1]
    assert scale([20, 21], span_min=2.0) == [0, 50]
    assert scale([500, -1000, None], signed=True) == [50, -100, -1000]

    class St:
        def __init__(self, state, attrs):
            self.state, self.attributes = state, attrs

    day0 = dt_util.start_of_local_day()
    tib = St("0.30", {"unit_of_measurement": "EUR/kWh", "today": [
        {"startsAt": (day0 + timedelta(hours=h)).isoformat(), "total": 0.2 + h / 100} for h in range(3)]})
    assert [round(p, 1) for _t, p in price_slots(tib)] == [20.0, 21.0, 22.0]
    nord = St("25", {"unit_of_measurement": "ct/kWh", "today": [0.2] * 24})  # Liste in €, Zustand in ct
    slots = price_slots(nord)
    assert len(slots) == 24 and round(slots[0][1], 1) == 20.0 and slots[1][0] - slots[0][0] == 3600
    assert price_slots(St("1", {"unit_of_measurement": "ct/kWh"})) == [] and price_slots(None) == []


async def test_display_detail(hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch) -> None:
    """Tipp auf Raum, Energie, Sensor-Kachel, Meldung und Termin öffnet die Detailansicht mit Stundenwerten; „zu“ schließt."""
    freezer.move_to(dt_util.start_of_local_day() + timedelta(hours=10, minutes=20))
    ids = await _house(hass)
    hass.states.async_set("sensor.pv", "3240", {**PWR, "friendly_name": "PV Leistung"})
    hass.states.async_set("sensor.netz", "-2400", {**PWR, "friendly_name": "Netz"})
    hass.states.async_set("sensor.haus", "612", {**PWR, "friendly_name": "Hausverbrauch"})
    hass.states.async_set("sensor.luftdruck", "1013", {"unit_of_measurement": "hPa", "friendly_name": "Luftdruck",
                                                         "state_class": "measurement"})
    await _setup(hass)
    hub = hass.data[DOMAIN]["displays"]
    store = hass.data[DOMAIN]["store"]
    await store.async_save({
        "header": {"pv": "sensor.pv", "grid": "sensor.netz", "power": "sensor.haus"},
        "displays": [{"name": "Flur", "pages": ["energie", "klima", "haus", "termine"],
                      "tiles": ["pv_jetzt", "entity:sensor.luftdruck", f"entity:{ids['licht']}", "wasser"],
                      "custom": [{"name": "Eins", "tiles": [{"entity": "sensor.luftdruck"}, {"entity": ids["kaffee"]}]}]}],
    })
    await _tick(hass)
    asked: list[tuple[set, str, str]] = []

    async def fake_stats(ids_, start, period, typ):
        asked.append((set(ids_), period, typ))
        return {e: [{"start": start + timedelta(hours=h), typ: 18 + h / 4} for h in range(23)] for e in ids_ if e}

    monkeypatch.setattr(hub, "_stats", fake_stats)
    eid = "sensor.haus_display_flur"

    async def tap(ziel: str) -> dict | None:
        await hass.services.async_call(DOMAIN, "display_tap", {"display": "flur", "ziel": ziel}, blocking=True)
        await _tick(hass)
        return _attr(hass, eid, "detail")

    assert _attr(hass, eid, "detail") is None
    room = await tap("detail:raum:1")  # Schlafzimmer (Räume nach Namen)
    assert room["t"] == "Schlafzimmer" and room["v"] == "19,0°" and len(room["b"]) == 24 and room["be"] == 6
    assert 0 < min(room["b"]) < 20 and max(room["b"]) == 100 and room["bx"][0] == "11"
    assert room["k"][0] == ["Feuchte", "50 %"] and room["k"][-1][0] == "24 h" and room["n"] == 1
    assert asked[-1] == ({ids["temp_s"]}, "hour", "mean")

    pv = await tap("detail:pv")
    assert pv["t"] == "PV" and pv["v"] == "3,2 kW" and pv["n"] == 2 and pv["k"][0][0] == "Heute"
    netz = await tap("detail:netz")
    assert netz["bn"] == "#4fd18b" and netz["v"] == "2,4 kW" and all(-100 <= x <= 100 for x in netz["b"])
    assert (await tap("detail:kpi:0"))["n"] == netz["n"]  # Rückblick ohne Energie-Dashboard: keine neue Karte
    sensor = await tap("kachel:1")  # Sensor-Kachel: Verlauf statt Schalten
    assert sensor["t"] == "Luftdruck" and sensor["v"] == "1.013 hPa" and [k[0] for k in sensor["k"]] == ["Tief 24 h", "Hoch 24 h", "Mittel"]
    assert (await tap("eigen:0:0"))["t"] == "Luftdruck"
    n = _attr(hass, eid, "detail")["n"]
    assert await async_setup_component(hass, "homeassistant", {})
    toggles = async_mock_service(hass, "homeassistant", "toggle")
    assert (await tap("kachel:2"))["n"] == n and len(toggles) == 1  # Licht schaltet weiter, keine neue Karte

    meld = _attr(hass, eid, "haus")["meldungen"]
    if meld:
        al = await tap("detail:meldung:0")
        assert al["t"] == meld[0]["t"] and al["knopf"][-1][0] == "1 h stumm" and al["knopf"][-1][1].startswith("alarm:stumm:")

    # Termin mit Ort und Uhrzeit bis
    start = dt_util.now() + timedelta(hours=2)
    hub._cal = {"at": time.time(), "events": [{"eid": "calendar.familie", "kind": "event", "title": "Zahnarzt", "day": start.date().isoformat(),
                                               "end": start.timestamp() + 3600, "time": start.strftime("%H:%M"), "until": "13:20",
                                               "loc": "Praxis Dr. Weiß", "desc": "Karte mitnehmen"}]}
    tm = await tap("detail:termin:0")
    assert tm["t"] == "Zahnarzt" and tm["v"] == f"heute {start.strftime('%H:%M')} bis 13:20" and tm["z"] == ["Praxis Dr. Weiß", "Karte mitnehmen"]
    assert await tap("detail:termin:5") == tm  # gibt es nicht: alte Karte bleibt

    assert await tap("detail:zu") is None
    await tap("detail:raum:0")
    freezer.tick(timedelta(seconds=200))
    await _tick(hass, 31)
    assert _attr(hass, eid, "detail") is None  # nach DETAIL_S von selbst zu


async def test_display_klima_co2_und_einkauf(hass: HomeAssistant) -> None:
    """Seite Klima mit CO₂-Punkt je Raum und Seite „Einkauf“: offene Einträge, Tipp hakt ab (Firmware ab 0.12.0)."""
    from custom_components.haus_visualisierung.display import C_ALERT

    areas = ar.async_get(hass)
    bad = areas.async_create("Bad").id
    reg = er.async_get(hass)
    _ent(hass, reg, bad, "sensor", "bad_temp", "22.5", {"device_class": "temperature", "unit_of_measurement": "°C"})
    _ent(hass, reg, bad, "sensor", "bad_co2", "1520", {"device_class": "carbon_dioxide", "unit_of_measurement": "ppm"})
    hass.states.async_set("todo.einkaufsliste", "3", {"friendly_name": "Einkaufsliste"})
    hass.states.async_set("todo.pinnwand", "1", {"friendly_name": "Pinnwand"})
    items = [{"uid": f"u{i}", "summary": f"Ding {i}", "status": "needs_action"} for i in range(10)]
    got = async_mock_service(hass, "todo", "get_items", supports_response=SupportsResponse.ONLY,
                             response={"todo.einkaufsliste": {"items": items}})
    done = async_mock_service(hass, "todo", "update_item")
    await _setup(hass)
    store = hass.data[DOMAIN]["store"]
    await store.async_save({"displays": [{"name": "Flur", "pages": ["klima", "einkauf"]}]})
    await _tick(hass)
    await _tick(hass)
    eid = "sensor.haus_display_flur"
    assert _attr(hass, eid, "einstellungen")["seiten"] == ["start", "klima", "einkauf"]
    assert _attr(hass, eid, "klima") == [{"n": "Bad", "t": "22,5°", "h": "", "w": False, "c": C_ALERT}]
    ek = _attr(hass, eid, "einkauf")
    assert got and got[0].data["entity_id"] == "todo.einkaufsliste"
    assert ek["n"] == "Einkaufsliste" and len(ek["p"]) == 8 and ek["mehr"] == 2
    assert ek["p"][0] == {"t": "Ding 0", "s": "", "ziel": "einkauf:u0"}
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "flur", "ziel": "einkauf:u0"}, blocking=True)
    await _tick(hass)
    assert done[0].data == {"entity_id": "todo.einkaufsliste", "item": "u0", "status": "completed"}
    assert _attr(hass, eid, "einkauf")["p"][0]["t"] == "Ding 1"
    await store.async_save({**store.data, "listen": {"lists": {"todo.einkaufsliste": "-"}}})
    await _tick(hass)
    assert _attr(hass, eid, "einkauf")["p"] == []
