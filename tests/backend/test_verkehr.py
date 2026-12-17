"""Verkehr: Fahrzeit zu Zielen über Waze (verkehr.py, pytest tests/backend)."""
from datetime import datetime

from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.store import sanitize
from custom_components.haus_visualisierung.verkehr import in_window, level
from hilfen import aenderungen
from test_push import _setup


def test_fenster_und_stufe() -> None:
    mo8, mo10, sa8 = datetime(2026, 12, 14, 8, 0), datetime(2026, 12, 14, 10, 0), datetime(2026, 12, 19, 8, 0)
    cfg = {"von": "06:00", "bis": "09:00", "tage": "werktags"}
    assert in_window(cfg, mo8) and not in_window(cfg, mo10) and not in_window(cfg, sa8)
    assert in_window({**cfg, "tage": "alle"}, sa8)
    assert in_window({"von": "", "bis": "", "tage": "alle"}, mo10)  # ohne Zeiten immer
    nacht = {"von": "22:00", "bis": "02:00", "tage": "alle"}
    assert in_window(nacht, datetime(2026, 12, 14, 23, 30)) and in_window(nacht, datetime(2026, 12, 14, 1, 0))
    assert not in_window(nacht, datetime(2026, 12, 14, 12, 0))
    assert level(22, 20) == "ok" and level(27, 20) == "zaeh" and level(32, 20) == "stau"
    assert level(14, 10) == "ok"  # 40 % länger, aber nur 4 min
    assert level(30, None) == "ok"


def test_store() -> None:
    v = sanitize({"verkehr": {"enabled": True, "von": "7:00", "bis": "09:30", "tage": "x", "every": 1, "zoom": 30,
                                     "ziele": [{"ziel": "zone.arbeit", "name": "Arbeit"}, {"ziel": "zone.arbeit"},
                                               {"ziel": "  Hauptstraße   1, Musterstadt "}, {"ziel": 5}, "x",
                                               {"ziel": "zone.a"}, {"ziel": "zone.b"}, {"ziel": "zone.c"}]}})["verkehr"]
    assert v["enabled"] is True and v["von"] == "06:00" and v["bis"] == "09:30" and v["tage"] == "werktags"
    assert v["every"] == 5 and v["zoom"] == 17
    assert [z["ziel"] for z in v["ziele"]] == ["zone.arbeit", "Hauptstraße 1, Musterstadt", "zone.a", "zone.b"]
    assert v["ziele"][0]["name"] == "Arbeit" and v["ziele"][1]["name"] == ""
    assert sanitize({"verkehr": {"von": "", "bis": ""}})["verkehr"]["von"] == ""
    assert sanitize({"verkehr": {"gkey": " AIzaSyA-abc_DEF1234567890 "}})["verkehr"]["gkey"] == "AIzaSyA-abc_DEF1234567890"
    assert sanitize({"verkehr": {"gkey": "<script>"}})["verkehr"]["gkey"] == ""


async def test_verkehr(hass: HomeAssistant, hass_ws_client, freezer) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    hass.states.async_set("zone.home", "0", {"latitude": 50.0, "longitude": 8.0, "radius": 100})
    hass.states.async_set("zone.arbeit", "0", {"friendly_name": "Büro", "latitude": 50.1, "longitude": 8.6})
    calls: list[dict] = []
    jetzt = {"routes": [{"duration": 41.0, "distance": 38.5, "name": "A3", "street_names": []},
                        {"duration": 44.0, "distance": 35.0, "name": "B8", "street_names": []}]}
    ueblich = {"routes": [{"duration": 28.0, "distance": 38.5, "name": "A3", "street_names": []}]}

    async def waze(call: ServiceCall) -> dict:
        calls.append(dict(call.data))
        return jetzt if call.data["realtime"] else ueblich

    monitor = await _setup(hass)
    vk = monitor.verkehr
    assert monitor.book.snapshot()["verkehr"] == {}  # aus
    client = await hass_ws_client(hass)
    freezer.move_to("2026-12-14 07:00:00+01:00")  # Montag, im Zeitfenster (nach der Anmeldung am Websocket)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/save", "changes": aenderungen({"verkehr": {
        "enabled": True, "ziele": [{"ziel": "zone.arbeit", "name": ""}]}})})
    await client.receive_json()
    snap = vk.snapshot()
    assert snap["waze"] is False and snap["ziele"] == [{"name": "Büro", "ziel": "zone.arbeit"}]
    vk._tick()
    assert not calls  # ohne Waze-Integration keine Abfrage

    hass.services.async_register("waze_travel_time", "get_travel_times", waze, supports_response=SupportsResponse.ONLY)
    vk._tick()
    await hass.async_block_till_done()
    assert [c["realtime"] for c in calls] == [True, False]
    assert calls[0]["origin"] == "zone.home" and calls[0]["destination"] == "zone.arbeit" and calls[0]["region"] == "eu"
    z = monitor.book.snapshot()["verkehr"]["ziele"][0]
    assert z["min"] == 41 and z["usual"] == 28 and z["km"] == 38.5 and z["route"] == "A3" and z["lvl"] == "stau"

    # nächste Abfrage erst nach dem eingestellten Abstand, die übliche Zeit höchstens stündlich
    vk._tick()
    await hass.async_block_till_done()
    assert len(calls) == 2
    freezer.tick(600)
    jetzt["routes"] = [{"duration": 30.0, "distance": 38.5, "name": "A3"}]
    vk._tick()
    await hass.async_block_till_done()
    assert [c["realtime"] for c in calls[2:]] == [True]
    assert vk.snapshot()["ziele"][0]["lvl"] == "ok"

    # außerhalb des Zeitfensters nur auf Knopfdruck (höchstens einmal je Minute)
    freezer.move_to("2026-12-14 12:00:00+01:00")
    vk._tick()
    await hass.async_block_till_done()
    assert len(calls) == 3 and vk.snapshot()["fenster"] is False
    await client.send_json({"id": 2, "type": f"{DOMAIN}/verkehr_refresh"})
    assert (await client.receive_json())["result"] == {"ok": True}
    await hass.async_block_till_done()
    assert len(calls) == 5  # um 12 Uhr auch die übliche Zeit neu
    await client.send_json({"id": 3, "type": f"{DOMAIN}/verkehr_refresh"})
    assert (await client.receive_json())["result"] == {"ok": False}

    # Ziel entfernt → Ergebnis vergessen
    await client.send_json({"id": 4, "type": f"{DOMAIN}/save", "changes": aenderungen({"verkehr": {"enabled": True, "ziele": []}})})
    await client.receive_json()
    vk._tick()
    assert vk.snapshot()["ziele"] == [] and not vk._res
