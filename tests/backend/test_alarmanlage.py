"""Alarmanlage (Alarmo): Schalten mit hinterlegtem Code, Fehler beim Scharfschalten, Protokoll, Zeitleiste, Display."""
import json

from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import async_mock_service
from test_push import _setup, _tick

from custom_components.haus_visualisierung import pin as pn
from custom_components.haus_visualisierung.alarmanlage import countdown, pin_kind

DOMAIN = "haus_visualisierung"
AL = "alarm_control_panel.alarmo"


def _alarmo(hass: HomeAssistant, state: str = "disarmed", **attrs) -> None:
    reg = er.async_get(hass)
    reg.async_get_or_create("alarm_control_panel", "alarmo", "area_1", suggested_object_id="alarmo")
    hass.states.async_set(AL, state, {"friendly_name": "Alarmanlage", "supported_features": 2 | 4 | 32, **attrs})


def test_helpers() -> None:
    assert pin_kind("disarm") == "disarm" and pin_kind("arm_away") == "arm" and pin_kind("arm_vacation") == "arm"
    assert pin_kind("arm_night") is None and pin_kind("arm_home") is None and pin_kind("sofort") is None


async def test_schalten_fehler_protokoll(hass: HomeAssistant, hass_ws_client, hass_admin_user) -> None:
    _alarmo(hass)
    hass.states.async_set("binary_sensor.kueche_fenster", "on", {"device_class": "window", "friendly_name": "Küchenfenster"})
    calls: list[ServiceCall] = []

    @callback
    def _arm(call: ServiceCall) -> None:
        calls.append(call)
        if not call.data.get("force"):
            hass.bus.async_fire("alarmo_failed_to_arm", {"entity_id": AL, "area_id": 1, "reason": "open_sensors",
                                                        "sensors": ["binary_sensor.kueche_fenster"], "command": "arm_away"})
        else:
            hass.states.async_set(AL, "arming", {**hass.states.get(AL).attributes, "delay": 30, "arm_mode": "armed_away"})

    hass.services.async_register("alarmo", "arm", _arm)
    disarm = async_mock_service(hass, "alarmo", "disarm")
    skip = async_mock_service(hass, "alarmo", "skip_delay")
    monitor = await _setup(hass)
    monitor.book.set_code("4711")
    ws = await hass_ws_client(hass)

    # Offene Sensoren: Fehler zurück, Warnung im Alarmmanager, Status im Schnappschuss
    await ws.send_json({"id": 1, "type": f"{DOMAIN}/anlage", "action": "arm_away"})
    res = (await ws.receive_json())["result"]
    assert res["ok"] is False and res["reason"] == "open_sensors" and res["names"] == ["Küchenfenster"]
    assert res["text"] == "Küchenfenster offen"
    assert calls[-1].data == {"entity_id": AL, "code": "4711", "mode": "away", "force": False}
    await _tick(hass)
    al = monitor.book.alarms.get(f"alarmfail:{AL}")
    assert al and al["level"] == "warn" and al["detail"] == "Küchenfenster offen"
    st = monitor.house.status()["anlage"]
    assert st["alarmo"] == [AL] and st["fehler"][AL]["names"] == ["Küchenfenster"]

    # Trotzdem scharf: force, Countdown läuft, Fehler weg sobald scharf
    await ws.send_json({"id": 2, "type": f"{DOMAIN}/anlage", "action": "arm_away", "force": True})
    assert (await ws.receive_json())["result"] == {"ok": True}
    assert calls[-1].data["force"] is True
    assert 28 <= countdown(hass.states.get(AL)) <= 30
    await ws.send_json({"id": 3, "type": f"{DOMAIN}/anlage", "action": "sofort"})
    assert (await ws.receive_json())["result"] == {"ok": True}
    assert skip[-1].data == {"entity_id": AL}
    hass.states.async_set(AL, "armed_away", {**hass.states.get(AL).attributes, "changed_by": "Alarmo-Benutzer"})
    await _tick(hass)
    assert f"alarmfail:{AL}" not in monitor.book.alarms and not monitor.anlage.fehler
    log = [e for e in monitor.book.log if e["type"] == "anlage"]
    assert [e["state"] for e in log] == ["arming", "armed_away"]
    assert log[-1]["title"] == "Alarmanlage: scharf · Abwesend" and log[-1]["user"] == hass_admin_user.name

    # Unscharf mit Code
    await ws.send_json({"id": 4, "type": f"{DOMAIN}/anlage", "action": "disarm"})
    assert (await ws.receive_json())["result"]["ok"] is True
    assert disarm[-1].data == {"entity_id": AL, "code": "4711"}

    # Zeitleiste zeigt scharf/unscharf als eigene Art
    hass.states.async_set(AL, "disarmed", hass.states.get(AL).attributes)
    await _tick(hass)
    await ws.send_json({"id": 5, "type": f"{DOMAIN}/zeitleiste", "days": 1})
    ev = [e for e in (await ws.receive_json())["result"]["events"] if e["typ"] == "anlage"]
    assert ev[0]["text"] == "Alarmanlage: unscharf" and ev[0]["state"] == "disarmed"


async def test_ohne_alarmo(hass: HomeAssistant, hass_ws_client) -> None:
    hass.states.async_set("alarm_control_panel.zentrale", "disarmed", {"friendly_name": "Zentrale"})
    night = async_mock_service(hass, "alarm_control_panel", "alarm_arm_night")
    await _setup(hass)
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": f"{DOMAIN}/anlage", "action": "arm_night"})
    assert (await ws.receive_json())["result"] == {"ok": True}
    assert night[-1].data == {"entity_id": "alarm_control_panel.zentrale"}
    await ws.send_json({"id": 2, "type": f"{DOMAIN}/anlage", "action": "sofort"})
    assert (await ws.receive_json())["result"]["ok"] is False


async def test_display(hass: HomeAssistant) -> None:
    _alarmo(hass, "armed_night")
    disarm = async_mock_service(hass, "alarmo", "disarm")
    monitor = await _setup(hass)
    store = hass.data[DOMAIN]["store"]
    await store.async_save({**store.data, "displays": [{"name": "Flur", "saver": True, "tiles": ["entity:" + AL, "pv_jetzt"]}],
                            "pin": {"disarm": True, "scope": "wall"}})
    await _tick(hass)
    eid = "sensor.haus_display_flur"
    attr = lambda k: json.loads(hass.states.get(eid).attributes[k])  # noqa: E731
    assert attr("hinweis")["ziel"] == "anlage:aus" and attr("hinweis")["n"] == "Scharf · Nacht"
    # Eine offene Warnung verdrängt „Unscharf“ auf der Startseite nicht, nur ein Alarm geht vor
    monitor.book.alarms["test:warn"] = {"level": "warn", "title": "Fenster offen", "since": 1}
    hass.data[DOMAIN]["displays"].update()
    await _tick(hass)
    assert attr("hinweis")["ziel"] == "anlage:aus"
    monitor.book.alarms["test:warn"]["level"] = "alarm"
    hass.data[DOMAIN]["displays"].update()
    await _tick(hass)
    assert attr("hinweis")["n"] == "Fenster offen" and attr("hinweis")["ziel"] == ""
    del monitor.book.alarms["test:warn"]
    hass.data[DOMAIN]["displays"].update()
    await _tick(hass)
    assert attr("schoner")["zeile"][0] == {"i": "shield-lock", "t": "Scharf · Nacht"}
    tile = attr("kacheln")[0]
    assert tile["i"] == "shield-lock" and tile["s"] == "Tippen: unscharf" and tile["a"] is True

    # Eingangsverzögerung: weckt, Karte mit „Unscharf“
    hass.states.async_set(AL, "pending", {**hass.states.get(AL).attributes, "delay": 30})
    await _tick(hass)
    assert attr("wecken")["s"] == 60
    det = attr("detail")
    assert det["knopf"] == [["Unscharf", "anlage:aus"]] and "anlage" not in det
    assert attr("hinweis")["n"] == "Eingangsverzögerung"

    # PIN gesetzt: Tipp öffnet erst das Tastenfeld, ohne PIN wird direkt geschaltet
    monitor.book.pin = pn.make_hash("1234")
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "flur", "ziel": "anlage:aus"}, blocking=True)
    await hass.async_block_till_done()
    assert not disarm and attr("pin")["t"] == "Alarm aus"
    monitor.book.pin = {}
    await hass.services.async_call(DOMAIN, "display_tap", {"display": "flur", "ziel": "kachel:0"}, blocking=True)
    await hass.async_block_till_done()
    assert disarm and disarm[-1].data["entity_id"] == AL
    hass.states.async_set(AL, "disarmed", hass.states.get(AL).attributes)
    await _tick(hass)
    assert attr("detail") is None and attr("kacheln")[0]["s"] == "Tippen: scharf (Abwesend)"
