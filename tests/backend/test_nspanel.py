"""NSPanel EU als Alarm-Panel: Einstellungen, Seiten nach Zustand der Anlage, Tipps, Tasten, Tor, PIN, Töne."""
import json

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service
from test_alarmanlage import AL, _alarmo
from test_push import _setup, _tick

from custom_components.haus_visualisierung import pin as pn
from custom_components.haus_visualisierung.display import PROTOCOL
from custom_components.haus_visualisierung.display import sanitize_displays
from custom_components.haus_visualisierung.display_nspanel import NP_KOMP, NP_SEITEN

DOMAIN = "haus_visualisierung"
DEV = "haus-nspanel-a1b2c3"
TOR = "cover.garagentor"


def _ziel(seite: str, komp: str) -> str:
    return f"np:{NP_SEITEN.index(seite)}:{NP_KOMP[seite].index(komp) + 1}"


def test_knopf_nummern() -> None:
    """Nummern der Knöpfe fest wie in nspanel/alarm.tft (ha-haus-display): vertauscht schaltet „Unscharf“ das Garagentor."""
    knoepfe = {s: {k: i for i, k in enumerate(NP_KOMP[s], 1) if k.startswith("b")} for s in NP_SEITEN}
    assert knoepfe["unscharf"] == {"b_tor": 5, "b_abwesend": 6, "b_nacht": 7}
    assert knoepfe["scharf"] == {"b_tor": 4, "b_unscharf": 5}
    assert knoepfe["offen"] == {"b_abbrechen": 8, "b_torzu": 9, "b_trotzdem": 10}
    assert knoepfe["countdown"] == {"b_abbrechen": 6}
    assert knoepfe["pin"] == {"b_abbrechen": 4, **{f"b{n}": n + 4 for n in range(1, 10)}, "b0": 14, "b_del": 15, "b_ok": 16}
    assert knoepfe["alarm"] == {"b_sirene": 6, "b_unscharf": 7}


def test_sanitize() -> None:
    a, b, c = sanitize_displays([
        {"name": "Garage", "device": DEV, "np": {"tor": TOR, "kontakt": "<b>", "taste_l": "switch.haus_nspanel_relais_1", "toene": False, "laut": 3}},
        {"name": "Flur", "device": "haus-display-ffffff"},
        {"name": "Neu", "typ": "nspanel"},
    ])
    assert a["typ"] == "nspanel" and a["np"] == {"tor": TOR, "kontakt": "", "sirene": "", "taste_l": "switch.haus_nspanel_relais_1",
                                                 "taste_r": "", "toene": False, "klick": True, "laut": 10}
    assert b["np"]["laut"] == 100  # Vorgabe
    assert b["typ"] == "" and c["typ"] == "nspanel"


async def _panel(hass: HomeAssistant, **np) -> tuple:
    calls = async_mock_service(hass, "esphome", "haus_nspanel_a1b2c3_haus_daten")
    monitor = await _setup(hass)
    entry = MockConfigEntry(domain="esphome", title="Haus NSPanel", data={"device_name": DEV, "host": "10.0.0.9"})
    entry.add_to_hass(hass)
    er.async_get(hass).async_get_or_create("sensor", "esphome", "a1b2c3-temperatur", config_entry=entry,
                                           suggested_object_id="haus_nspanel_temperatur")
    hass.states.async_set("sensor.haus_nspanel_temperatur", "21.46", {"device_class": "temperature"})
    store = hass.data[DOMAIN]["store"]
    await store.async_save({**store.data, "displays": [{"name": "Garage", "device": DEV, "np": {"tor": TOR, **np}}]})
    await _tick(hass)
    await _tick(hass)

    def panel() -> dict:
        sent = [c.data for c in calls if c.data["bereich"] == "panel"]
        return json.loads(sent[-1]["daten"])

    async def tap(ziel: str) -> None:
        await hass.services.async_call(DOMAIN, "display_tap", {"display": DEV, "ziel": ziel}, blocking=True)
        await hass.async_block_till_done()
        await _tick(hass)

    return monitor, calls, panel, tap


async def test_nspanel_ablauf(hass: HomeAssistant) -> None:
    _alarmo(hass)
    hass.states.async_set(TOR, "open", {"device_class": "garage", "friendly_name": "Garagentor", "current_position": 100})
    arm: list[ServiceCall] = []

    async def _arm(call: ServiceCall) -> None:
        arm.append(call)
        if not call.data.get("force"):
            hass.bus.async_fire("alarmo_failed_to_arm", {"entity_id": AL, "reason": "open_sensors", "sensors": [TOR]})
        else:
            hass.states.async_set(AL, "arming", {**hass.states.get(AL).attributes, "delay": 30, "arm_mode": "armed_away"})

    hass.services.async_register("alarmo", "arm", _arm)
    disarm = async_mock_service(hass, "alarmo", "disarm")
    covers = async_mock_service(hass, "cover", "toggle")
    close = async_mock_service(hass, "cover", "close_cover")
    relais = async_mock_service(hass, "switch", "toggle")
    hass.states.async_set("switch.haus_nspanel_relais_1", "off", {"friendly_name": "Relais 1"})
    monitor, calls, panel, tap = await _panel(hass, taste_l="switch.haus_nspanel_relais_1", taste_r=TOR, laut=40)

    # Unscharf: kein haus-display-Inhalt, nur Protokoll + Panel
    assert {c.data["bereich"] for c in calls} == {"protokoll", "panel"}
    p = panel()
    assert p["seite"] == "unscharf" and p["t"]["t_tor"].startswith("offen seit") and p["toene"] is True and p["laut"] == 40 and p["ton"][0] == 0
    assert p["t"]["t_zeile1"] == "Garage 21,5 °C"

    # Tor auf/zu am Knopf, Tasten: links Relais, rechts das Tor
    await tap(_ziel("unscharf", "b_tor"))
    await tap("np:taste:l")
    await tap("np:taste:r")
    assert len(covers) == 2 and len(relais) == 1 and relais[0].data["entity_id"] == ["switch.haus_nspanel_relais_1"]

    # Scharf „Abwesend“: Tor offen → Liste offener Sensoren, Fehlerton
    await tap(_ziel("unscharf", "b_abwesend"))
    p = panel()
    assert p["seite"] == "offen" and p["t"]["t_s1"] == "offen" and p["t"]["t_art"] == "Abwesend" and p["ton"][1] == "fehler"
    await tap(_ziel("offen", "b_torzu"))
    assert len(close) == 1

    # „Trotzdem“ → Countdown mit Piepen und Torstellung
    await tap(_ziel("offen", "b_trotzdem"))
    assert arm[-1].data["force"] is True and arm[-1].data["mode"] == "away"
    p = panel()
    assert p["seite"] == "countdown" and p["piep"] == "ausgang" and p["ges"] == 30 and 0 < p["zahl"] <= 30
    assert p["j"]["j_tor"] == 100 and p["ton"][1] == "ok"

    # Scharf: Tor geht weiter (Panel hängt in der Garage), am Knopf und über die Taste, ohne Fehlerton
    hass.states.async_set(AL, "armed_away", {**hass.states.get(AL).attributes})
    await _tick(hass)
    ton = panel()["ton"]
    await tap(_ziel("scharf", "b_tor"))
    await tap("np:taste:r")
    assert len(covers) == 4 and panel()["ton"] == ton and panel()["seite"] == "scharf"

    # Unscharf mit PIN: falsch → Meldung, richtig → disarm
    monitor.book.pin = pn.make_hash("1234")
    await tap(_ziel("scharf", "b_unscharf"))
    assert panel()["seite"] == "pin"
    for k in ("b9", "b9", "b_ok"):
        await tap(_ziel("pin", k))
    assert panel()["t"]["t_grund"] == "Falsche PIN" and not disarm
    for k in ("b1", "b2", "b3", "b5", "b_del", "b4"):
        await tap(_ziel("pin", k))
    assert panel()["t"]["t_pin"] == "* * * *"
    await tap(_ziel("pin", "b_ok"))
    assert len(disarm) == 1 and disarm[0].data["entity_id"] == AL

    # Eingangsverzögerung → PIN-Seite mit Countdown; ausgelöst → Alarm mit Piepen
    hass.states.async_set(AL, "pending", {**hass.states.get(AL).attributes, "delay": 45})
    await _tick(hass)
    p = panel()
    assert p["seite"] == "pin" and p["piep"] == "eingang" and p["ges"] == 45
    hass.states.async_set(AL, "triggered", {**hass.states.get(AL).attributes})
    await _tick(hass)
    p = panel()
    assert p["seite"] == "alarm" and p["piep"] == "alarm" and p["t"]["t_grund"].startswith("Alarmanlage")

    # unbekannte Tipps ändern nichts
    await tap("np:9:1")
    await tap("np:0:99")
    assert panel()["seite"] == "alarm"


async def test_nspanel_eigene_firmware(hass: HomeAssistant, hass_ws_client) -> None:
    """Das NSPanel bekommt nur seine eigene Firmware (Releases nspanel-v…), nie die des 4"-Displays."""
    from homeassistant.helpers import device_registry as dr
    from homeassistant.helpers import entity_registry as er

    hass.config.internal_url = "http://10.0.0.2:8123"
    await _panel(hass)
    entry = hass.config_entries.async_entries("esphome")[0]
    dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, connections={(dr.CONNECTION_NETWORK_MAC, "aa:bb:cc:a1:b2:c3")},
                                           name="Haus NSPanel", sw_version="0.1.0 (ESPHome 2026.12.0)")
    disp = hass.data[DOMAIN]["firmware_store"]  # neuere Firmware des Haus Displays: zählt fürs NSPanel nicht
    disp.meta, disp.md5 = {"version": "9.0.0", "protokoll": PROTOCOL}, "f" * 32
    disp._publish()
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": f"{DOMAIN}/display_devices"})
    res = (await ws.receive_json())["result"]
    dev = {d["name"]: d for d in res["devices"]}[DEV]
    assert dev["typ"] == "nspanel" and dev["update"] is False and dev["fw"] is None and "firmware_nspanel" in res

    nsp = hass.data[DOMAIN]["firmware_store_nspanel"]  # wie aus GitHub geladen
    nsp.meta, nsp.md5 = {"version": "0.2.0", "protokoll": PROTOCOL}, "0123456789abcdef0123456789abcdef"
    nsp._publish()
    await ws.send_json({"id": 2, "type": f"{DOMAIN}/display_devices"})
    dev = {d["name"]: d for d in (await ws.receive_json())["result"]["devices"]}[DEV]
    assert dev["update"] is True and dev["fw"] == "0.2.0"

    await _tick(hass, 31)
    eid = er.async_get(hass).async_get_entity_id("update", DOMAIN, f"haus_display_firmware_{DEV}")
    assert eid
    st = hass.states.get(eid)
    assert st.attributes["installed_version"] == "0.1.0" and st.attributes["latest_version"] == "0.2.0"
    assert st.attributes["title"] == "Haus NSPanel"

    calls = async_mock_service(hass, "esphome", "haus_nspanel_a1b2c3_haus_update")
    await hass.services.async_call("update", "install", {"entity_id": eid}, blocking=True)
    assert len(calls) == 1
    assert calls[0].data["adresse"] == "http://10.0.0.2:8123/haus_visualisierung_firmware_nspanel/0.2.0/haus-nspanel.ota.bin"
    assert calls[0].data["pruefsumme"] == "0123456789abcdef0123456789abcdef"
