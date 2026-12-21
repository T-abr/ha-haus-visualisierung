"""NSPanel EU als Alarm-Panel: Einstellungen, Seiten nach Zustand der Anlage, Tipps, Tasten, Tor, PIN, Töne."""
import json

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service
from test_alarmanlage import AL, _alarmo
from test_push import _setup, _tick

from custom_components.haus_visualisierung import pin as pn
from custom_components.haus_visualisierung.display import sanitize_displays
from custom_components.haus_visualisierung.display_nspanel import NP_KOMP, NP_SEITEN

DOMAIN = "haus_visualisierung"
DEV = "haus-nspanel-a1b2c3"
TOR = "cover.garagentor"


def _ziel(seite: str, komp: str) -> str:
    return f"np:{NP_SEITEN.index(seite)}:{NP_KOMP[seite].index(komp) + 1}"


def test_sanitize() -> None:
    a, b, c = sanitize_displays([
        {"name": "Garage", "device": DEV, "np": {"tor": TOR, "kontakt": "<b>", "taste_l": "switch.haus_nspanel_relais_1", "toene": False}},
        {"name": "Flur", "device": "haus-display-ffffff"},
        {"name": "Neu", "typ": "nspanel"},
    ])
    assert a["typ"] == "nspanel" and a["np"] == {"tor": TOR, "kontakt": "", "sirene": "", "taste_l": "switch.haus_nspanel_relais_1",
                                                 "taste_r": "", "toene": False, "klick": True}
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
    monitor, calls, panel, tap = await _panel(hass, taste_l="switch.haus_nspanel_relais_1", taste_r=TOR)

    # Unscharf: kein haus-display-Inhalt, nur Protokoll + Panel
    assert {c.data["bereich"] for c in calls} == {"protokoll", "panel"}
    p = panel()
    assert p["seite"] == "unscharf" and p["t"]["t_tor"].startswith("offen seit") and p["toene"] is True and p["ton"][0] == 0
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


async def test_nspanel_kein_firmware_update(hass: HomeAssistant, hass_ws_client) -> None:
    """Das NSPanel bekommt nie die Firmware des 4"-Displays."""
    await _panel(hass)
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": f"{DOMAIN}/display_devices"})
    devs = {d["name"]: d for d in (await ws.receive_json())["result"]["devices"]}
    assert devs[DEV]["typ"] == "nspanel" and devs[DEV]["update"] is False
