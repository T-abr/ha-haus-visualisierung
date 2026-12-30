"""Saugroboter: Melder still mit Nachbarräumen, Alarmanlage umschalten, Räume saugen, Meldungen, Wartung (pytest)."""
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.saugroboter import hours_left, neighbours, pretty, weg
from custom_components.haus_visualisierung.store import sanitize
from hilfen import aenderungen
from test_push import _ent, _setup, _tick

VAC = "vacuum.robbi"
AL = "alarm_control_panel.alarmo"
# Grundriss: Küche | Flur | Bad nebeneinander, Tür Küche–Flur, keine Tür Flur–Bad, Treppe im Flur
PLAN = {"floors": {"eg": {"w": 300, "h": 100, "rooms": [
    {"area": "kuche", "pts": [[0, 0], [100, 0], [100, 100], [0, 100]]},
    {"area": "flur", "pts": [[100, 0], [200, 0], [200, 100], [100, 100]]},
    {"area": "bad", "pts": [[200, 0], [300, 0], [300, 100], [200, 100]]}],
    "doors": [{"x": 100, "y": 50}, {"x": 150, "y": 50, "k": "treppe"}]}}}


def test_helpers() -> None:
    nb = neighbours(PLAN, {"bad": ["schlaf"]})
    assert nb["kuche"] == {"flur"} and nb["flur"] == {"kuche"} and nb["bad"] == {"schlaf"}
    assert neighbours(PLAN, {}, doors=False) == {}
    kette = neighbours(None, {"a": ["b"], "b": ["c", "x"], "c": ["d"]})
    assert weg(kette, "a", "d") == ["a", "b", "c", "d"] and weg(kette, "a", "a") == ["a"] and weg(kette, "a", "fremd") == []
    assert pretty("main_brush_jammed") == "Main brush jammed"

    class S:
        def __init__(self, state, unit):
            self.state, self.attributes = state, {"unit_of_measurement": unit}
    assert hours_left(S("7200", "s")) == (2.0, "h") and hours_left(S("12", "h")) == (12.0, "h")
    assert hours_left(S("40", "%")) == (40.0, "%") and hours_left(S("x", "h")) == (None, "h")


def test_store() -> None:
    s = sanitize({"sauger": {"still": False, "nachlauf": 99, "off": ["vacuum.a", "light.x"], "auto_modes": ["nacht", "urlaub"],
                             "auto_von": "8:00", "auto_bis": "17:30", "nachbarn": {"kuche": ["flur", "kuche", "X!"], "a": []},
                             "auto_raeume": ["kuche", "Böse"], "immer": ["flur", "Böse"]}})["sauger"]
    assert s["still"] is False and s["nachlauf"] == 30 and s["off"] == ["vacuum.a"] and s["auto_modes"] == ["urlaub"]
    assert s["auto_von"] == "09:00" and s["auto_bis"] == "17:30" and s["nachbarn"] == {"kuche": ["flur"]}
    assert s["immer"] == ["flur"]
    assert s["auto_raeume"] == ["kuche"] and s["tueren"] is True and s["alarmo"] is False


async def _haus(hass: HomeAssistant) -> dict:
    areas = ar.async_get(hass)
    for name, aid in (("Küche", "kuche"), ("Flur", "flur"), ("Bad", "bad")):
        a = areas.async_create(name)
        assert a.id == aid
    reg = er.async_get(hass)
    ids = {r: _ent(hass, reg, r, "binary_sensor", f"{r}_bewegung", "off", {"device_class": "motion", "friendly_name": f"{r} Bewegung"})
           for r in ("kuche", "flur", "bad")}
    entry = MockConfigEntry(domain="roborock")
    entry.add_to_hass(hass)
    dev = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={("roborock", "s7")}, name="Robbi")
    dr.async_get(hass).async_update_device(dev.id, area_id="flur")

    def ent(domain, obj, state, attrs, key=None, dc=None):
        e = reg.async_get_or_create(domain, "roborock", obj, suggested_object_id=obj, device_id=dev.id, config_entry=entry,
                                    translation_key=key, original_device_class=dc)
        hass.states.async_set(e.entity_id, state, attrs)
        return e.entity_id

    ent("vacuum", "robbi", "docked", {"friendly_name": "Robbi", "supported_features": 4 | 16 | 8192 | 4096 | 16384})
    reg.async_update_entity_options(VAC, "vacuum", {"area_mapping": {"kuche": ["16"], "flur": ["17"], "bad": ["18"]}})
    ids["akku"] = ent("sensor", "robbi_akku", "88", {"device_class": "battery", "unit_of_measurement": "%"}, dc="battery")
    ids["fehler"] = ent("sensor", "robbi_vacuum_error", "none", {"friendly_name": "Robbi Fehler"}, key="vacuum_error")
    ids["wasser"] = ent("binary_sensor", "robbi_water_shortage", "off", {"friendly_name": "Robbi Wassermangel", "device_class": "problem"},
                        key="water_shortage", dc="problem")
    ids["buerste"] = ent("sensor", "robbi_main_brush_time_left", "12", {"unit_of_measurement": "h"}, key="main_brush_time_left")
    ids["reset"] = ent("button", "robbi_reset_main_brush", "unknown", {}, key="reset_main_brush_consumable")
    return ids


async def _save(hass, ws, i, layout) -> None:
    await ws.send_json({"id": i, "type": f"{DOMAIN}/save", "changes": aenderungen(layout)})
    assert (await ws.receive_json())["success"]


async def test_melder_still_und_alarmanlage(hass: HomeAssistant, hass_ws_client) -> None:
    ids = await _haus(hass)
    reg = er.async_get(hass)
    reg.async_get_or_create("alarm_control_panel", "alarmo", "area_1", suggested_object_id="alarmo")
    hass.states.async_set(AL, "armed_away", {"friendly_name": "Alarmanlage", "supported_features": 2 | 16 | 32})
    arm: list[ServiceCall] = []

    @callback
    def _arm(call: ServiceCall) -> None:
        arm.append(call)
        hass.states.async_set(AL, "armed_" + {"custom": "custom_bypass"}.get(call.data["mode"], call.data["mode"]), hass.states.get(AL).attributes)

    hass.services.async_register("alarmo", "arm", _arm)
    clean = async_mock_service(hass, "vacuum", "clean_area")
    monitor = await _setup(hass)
    ws = await hass_ws_client(hass)
    await _save(hass, ws, 1, {"grundriss": PLAN, "sauger": {"alarmo": True, "nachlauf": 3}})
    monitor.house.set_mode("abwesend", "Tobias")
    await _tick(hass)
    snap = monitor.book.snapshot()["sauger"]
    g = snap["geraete"][0]
    assert g["eid"] == VAC and g["akku"] == ids["akku"] and g["station"] == "flur" and sorted(g["karte"]) == ["bad", "flur", "kuche"]
    assert g["flaechen"] is True and snap["nachbarn"]["kuche"] == ["flur"] and snap["still"] == []

    # Küche saugen: Alarmanlage vorher auf „Benutzerdefiniert“ (ohne Ausgangsverzögerung), dann clean_area
    await ws.send_json({"id": 2, "type": f"{DOMAIN}/sauger", "entity_id": VAC, "action": "clean_area", "areas": ["kuche"]})
    assert (await ws.receive_json())["result"] == {"ok": True}
    assert arm[-1].data["mode"] == "custom" and arm[-1].data["skip_delay"] is True
    assert clean[-1].data == {"entity_id": VAC, "cleaning_area_id": ["kuche"]}
    assert hass.states.get(AL).state == "armed_custom_bypass" and monitor.sauger.data["alarm"] == {AL: "armed_away"}
    hass.states.async_set(VAC, "cleaning", hass.states.get(VAC).attributes)
    await _tick(hass)
    assert monitor.sauger.still() == ["flur", "kuche"]  # Küche + Station im Flur, Flur ist Nachbar mit Tür

    # Bewegung in Küche und Flur: still im Alarmbuch; im Bad (keine Tür zum Flur): Alarm
    for r in ("kuche", "flur", "bad"):
        hass.states.async_set(ids[r], "on", {"device_class": "motion", "friendly_name": f"{r} Bewegung"})
    await _tick(hass)
    assert f"presence:{ids['kuche']}" in monitor._still and f"presence:{ids['flur']}" in monitor._still
    assert f"presence:{ids['bad']}" not in monitor._still and monitor.book.alarms[f"presence:{ids['bad']}"]["level"] == "alarm"
    assert monitor.book.alarms[f"presence:{ids['kuche']}"]["detail"].startswith("Saugroboter unterwegs")

    # Zurück in der Station: Nachlauf, dann Alarmanlage wieder „Abwesend“; Fahrt im Protokoll, „fertig“ als Hinweis
    monitor.sauger.data["laufend"][VAC]["start"] -= 15 * 60  # (ohne freezer: Alarmo-Schalten wartet kurz mit asyncio.sleep)
    hass.states.async_set(VAC, "docked", hass.states.get(VAC).attributes)
    await _tick(hass)
    monitor.sauger._tick()
    await hass.async_block_till_done()
    assert monitor.sauger.still() == ["flur", "kuche"] and hass.states.get(AL).state == "armed_custom_bypass"
    log = [e for e in monitor.book.log if e["type"] == "sauger"]
    assert log and log[-1]["detail"] == "Küche" and log[-1]["min"] == 15 and "gesaugt" in log[-1]["title"]
    assert monitor.book.alarms[f"sauger:{VAC}:fertig"]["level"] == "info"
    monitor.sauger._bis = dict.fromkeys(monitor.sauger._bis, 0.0)  # Nachlauf vorbei
    monitor.sauger._tick()
    await hass.async_block_till_done()
    assert monitor.sauger.still() == [] and arm[-1].data["mode"] == "away" and hass.states.get(AL).state == "armed_away"
    assert monitor.sauger.data["alarm"] == {}
    anlage = [e for e in monitor.book.log if e["type"] == "anlage"]
    assert anlage and anlage[-1]["user"] == "Saugroboter"

    # Fahrt von außen (App) bei scharfer Anlage: umschalten beim Start; ohne Raumauftrag alle Räume der Karte still
    hass.states.async_set(VAC, "cleaning", hass.states.get(VAC).attributes)
    await hass.async_block_till_done()
    assert hass.states.get(AL).state == "armed_custom_bypass" and monitor.sauger.still() == ["bad", "flur", "kuche"]


async def test_besuchte_raeume(hass: HomeAssistant, hass_ws_client) -> None:
    """Räume, in denen er saugt, sammeln sich für das Etagenbild; auf der Rückfahrt kommt keiner dazu."""
    await _haus(hass)
    dev = er.async_get(hass).async_get(VAC).device_id
    raum = er.async_get(hass).async_get_or_create("sensor", "roborock", "robbi_current_room", suggested_object_id="robbi_current_room", device_id=dev).entity_id
    hass.states.async_set(raum, "unknown")
    monitor = await _setup(hass)
    attrs = hass.states.get(VAC).attributes
    geraet = lambda: monitor.book.snapshot()["sauger"]["geraete"][0]
    for state, name in (("cleaning", "Küche"), ("cleaning", "Bad"), ("returning", "Flur")):
        hass.states.async_set(VAC, state, attrs)
        await hass.async_block_till_done()
        hass.states.async_set(raum, name)
        await _tick(hass)
    assert geraet()["besucht"] == ["kuche", "bad"] and geraet()["jetzt"] == "flur"
    hass.states.async_set(VAC, "docked", attrs)
    await _tick(hass)
    assert geraet()["besucht"] == []


async def test_weg_zur_station_still(hass: HomeAssistant, hass_ws_client) -> None:
    """Meldet der Sauger seinen Raum, bleiben auch die Station und die Räume auf dem Weg dorthin still (Treppenhaus)."""
    await _haus(hass)
    areas, reg = ar.async_get(hass), er.async_get(hass)
    for name in ("Treppenhaus", "Diele", "Schlafzimmer"):
        areas.async_create(name)
    melder = {"device_class": "motion", "friendly_name": "Treppenhaus Bewegung"}
    treppe = _ent(hass, reg, "treppenhaus", "binary_sensor", "treppenhaus_bewegung", "off", melder)
    dev = reg.async_get(VAC).device_id
    raum = reg.async_get_or_create("sensor", "roborock", "robbi_current_room", suggested_object_id="robbi_current_room", device_id=dev).entity_id
    hass.states.async_set(raum, "Bad")
    monitor = await _setup(hass)
    ws = await hass_ws_client(hass)
    # Bad – Diele – Treppenhaus – Küche – Flur (Station); das Schlafzimmer liegt abseits an der Diele
    await _save(hass, ws, 1, {"sauger": {"nachbarn": {"bad": ["diele"], "diele": ["treppenhaus", "schlafzimmer"],
                                                      "treppenhaus": ["kuche"], "kuche": ["flur"]}}})
    monitor.house.set_mode("abwesend", "Tobias")
    hass.states.async_set(VAC, "cleaning", hass.states.get(VAC).attributes)
    await _tick(hass)
    assert monitor.sauger.still() == ["bad", "diele", "flur", "kuche", "treppenhaus"]
    hass.states.async_set(treppe, "on", melder)
    await _tick(hass)
    assert f"presence:{treppe}" in monitor._still
    # Im Protokoll der Fahrt stehen weiter nur gesaugte Räume
    assert monitor.sauger.data["laufend"][VAC]["raeume"] == ["bad"]


async def test_immer_still(hass: HomeAssistant, hass_ws_client) -> None:
    """Fest gewählte Räume sind während jeder Fahrt still, auch ohne Tür zum Sauger; in der Station melden sie wie immer."""
    ids = await _haus(hass)
    monitor = await _setup(hass)
    ws = await hass_ws_client(hass)
    dr.async_get(hass).async_update_device(er.async_get(hass).async_get(VAC).device_id, area_id="kuche")
    er.async_get(hass).async_update_entity_options(VAC, "vacuum", {"area_mapping": {"kuche": ["16"]}})
    await _save(hass, ws, 1, {"sauger": {"immer": ["bad"], "nachlauf": 0}})
    monitor.house.set_mode("abwesend", "Tobias")
    await _tick(hass)
    assert monitor.sauger.still() == []
    hass.states.async_set(VAC, "cleaning", hass.states.get(VAC).attributes)
    await hass.async_block_till_done()
    assert set(monitor.sauger._bis) == {"kuche", "bad"}
    monitor.sauger._bis.clear()
    hass.states.async_set(VAC, "docked", hass.states.get(VAC).attributes)
    await _tick(hass)
    monitor.sauger._bis.clear()
    hass.states.async_set(ids["bad"], "on", {"device_class": "motion", "friendly_name": "bad Bewegung"})
    await _tick(hass)
    assert f"presence:{ids['bad']}" in monitor.book.alarms and f"presence:{ids['bad']}" not in monitor._still


async def test_meldungen_und_wartung(hass: HomeAssistant, hass_ws_client) -> None:
    ids = await _haus(hass)
    monitor = await _setup(hass)
    press = async_mock_service(hass, "button", "press")  # nach dem Einrichten (die Integration lädt button)
    ws = await hass_ws_client(hass)
    hass.states.async_set(ids["fehler"], "main_brush_jammed", {"friendly_name": "Robbi Fehler"})
    hass.states.async_set(ids["wasser"], "on", {"friendly_name": "Robbi Wassermangel", "device_class": "problem"})
    hass.states.async_set(ids["buerste"], "0", {"unit_of_measurement": "h"})
    await _tick(hass)
    al = monitor.book.alarms
    assert al[f"sauger:{VAC}:fehler"]["detail"] == "Main brush jammed" and al[f"sauger:{VAC}:fehler"]["level"] == "warn"
    assert al[f"sauger:{ids['wasser']}"]["title"] == "Robbi: Wassermangel"
    assert al[f"maint:sauger:{ids['buerste']}"]["title"] == "Wartung fällig · Robbi: Hauptbürste"
    teile = monitor.book.snapshot()["sauger"]["geraete"][0]["teile"]
    assert teile == [{"id": f"sauger:{ids['buerste']}", "sensor": ids["buerste"], "name": "Hauptbürste", "icon": "mdi:brush",
                      "limit": 300, "reset": ids["reset"], "rest": 0.0, "unit": "h"}]
    # Erledigt drückt den Knopf „zurücksetzen“
    await ws.send_json({"id": 1, "type": f"{DOMAIN}/maintenance_done", "task": f"sauger:{ids['buerste']}"})
    assert (await ws.receive_json())["success"]
    await hass.async_block_till_done()
    assert press[-1].data == {"entity_id": ids["reset"]}

    # Regel aus: keine Störungen mehr (Wartung bleibt)
    await _save(hass, ws, 2, {"alerts": {"builtin": {"sauger": False}}})
    await _tick(hass)
    assert f"sauger:{VAC}:fehler" not in monitor.book.alarms and f"maint:sauger:{ids['buerste']}" in monitor.book.alarms

    # Unbekannte Bereiche lehnt „Räume saugen“ ab
    await ws.send_json({"id": 3, "type": f"{DOMAIN}/sauger", "entity_id": VAC, "action": "clean_area", "areas": ["garten"]})
    res = (await ws.receive_json())["result"]
    assert res["ok"] is False and "Nicht zugeordnet" in res["text"]


async def test_saugen_bei_abwesenheit(hass: HomeAssistant, hass_ws_client, freezer) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    await _haus(hass)
    start = async_mock_service(hass, "vacuum", "start")
    monitor = await _setup(hass)
    ws = await hass_ws_client(hass)
    freezer.move_to("2026-12-14 10:00:00+01:00")  # nach der Anmeldung am Websocket
    await _save(hass, ws, 1, {"sauger": {"auto": True, "auto_warten": 10, "auto_von": "09:00", "auto_bis": "18:00"}})
    monitor.house.set_mode("abwesend", "Tobias")
    monitor.sauger._tick()
    await hass.async_block_till_done()
    assert not start  # erst nach der Wartezeit
    freezer.tick(11 * 60)
    monitor.sauger._tick()
    await hass.async_block_till_done()
    assert len(start) == 1 and start[0].data == {"entity_id": VAC}
    freezer.tick(60)
    monitor.sauger._tick()
    await hass.async_block_till_done()
    assert len(start) == 1  # einmal je Abwesenheit
