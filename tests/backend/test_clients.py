"""Verbundene Geräte (clients.py): Anmelden, Vorgaben vom Admin, Neuladen, Entfernen, Schutz (pytest tests/backend)."""
from homeassistant.core import HomeAssistant
from test_push import _setup

from custom_components.haus_visualisierung.clients import guess_name, sanitize_cfg
from custom_components.haus_visualisierung.const import DOMAIN

CID = "a1b2c3d4-e5f6-7890"
IPAD = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15 iPad"


def test_namensvorschlag_und_vorgaben() -> None:
    assert guess_name(IPAD) == "iPad (Safari)"
    assert guess_name("Mozilla/5.0 (Linux; Android 9; KFMAWI) AppleWebKit/537.36 Silk/120.3 Chrome/120 Safari/537.36") == "Echo Show (Silk)"
    assert guess_name("Mozilla/5.0 (iPhone) Home Assistant/2025.1") == "iPhone (Companion-App)"
    assert sanitize_cfg({"start": "klima", "std": True, "x": 1,
                         "wallpanel": {"saver_min": 9999, "black_min": "5", "night_dim": False, "wake_entity": "binary_sensor.flur",
                                       "fullscreen": False}}) == {
        "start": "klima", "std": True, "wallpanel": {"saver_min": 240, "night_dim": False, "wake_entity": "binary_sensor.flur"}}
    assert sanitize_cfg({"start": "einstellungen", "std": "ja", "wallpanel": {"wake_entity": "kein entity"}}) == {}


async def test_anmelden_vorgaben_und_admin(hass: HomeAssistant, hass_ws_client, hass_read_only_access_token) -> None:
    await _setup(hass)
    # Gerät ohne Admin-Zugang meldet sich an und bekommt seine (leeren) Vorgaben
    dev = await hass_ws_client(hass, hass_read_only_access_token)
    await dev.send_json({"id": 1, "type": f"{DOMAIN}/client_subscribe", "client": CID, "ua": IPAD, "local": {"wall": True}})
    assert (await dev.receive_json())["success"]
    ev = await dev.receive_json()
    assert ev["event"]["config"] == {"id": CID, "name": "iPad (Safari)", "role": None, "cfg": {}}
    # … darf aber weder die Liste lesen noch etwas ändern
    await dev.send_json({"id": 2, "type": f"{DOMAIN}/clients"})
    assert (await dev.receive_json())["error"]["code"] == "unauthorized"
    await dev.send_json({"id": 3, "type": f"{DOMAIN}/client_set", "client": CID, "role": "normal"})
    assert (await dev.receive_json())["error"]["code"] == "unauthorized"
    # Ungültige Geräte-ID wird abgewiesen
    await dev.send_json({"id": 4, "type": f"{DOMAIN}/client_subscribe", "client": "x"})
    assert not (await dev.receive_json())["success"]

    admin = await hass_ws_client(hass)
    await admin.send_json({"id": 1, "type": f"{DOMAIN}/clients"})
    items = (await admin.receive_json())["result"]["clients"]
    assert len(items) == 1 and items[0]["id"] == CID and items[0]["online"] and items[0]["local"] == {"wall": True, "echo": False, "std": False}
    assert items[0]["role"] is None and items[0]["user"]

    # Vorgabe setzen: geht sofort an das Gerät
    await admin.send_json({"id": 2, "type": f"{DOMAIN}/client_set", "client": CID, "name": "Flur", "role": "echo",
                           "cfg": {"start": "klima", "wallpanel": {"saver_min": 3}}})
    res = await admin.receive_json()
    assert res["success"] and res["result"]["clients"][0]["name"] == "Flur"
    ev = await dev.receive_json()
    assert ev["event"]["config"] == {"id": CID, "name": "Flur", "role": "echo", "cfg": {"start": "klima", "wallpanel": {"saver_min": 3}}}
    # Rolle zurück auf „am Gerät gewählt“, Vorgaben bleiben
    await admin.send_json({"id": 3, "type": f"{DOMAIN}/client_set", "client": CID, "role": None})
    assert (await admin.receive_json())["success"]
    ev = await dev.receive_json()
    assert ev["event"]["config"]["role"] is None and ev["event"]["config"]["cfg"]["start"] == "klima"

    # Neu laden
    await admin.send_json({"id": 4, "type": f"{DOMAIN}/client_reload", "client": CID})
    assert (await admin.receive_json())["result"] == {"online": True}
    assert (await dev.receive_json())["event"] == {"reload": True}

    # Unbekanntes Gerät
    await admin.send_json({"id": 5, "type": f"{DOMAIN}/client_set", "client": "gibtsnicht1", "role": "wall"})
    assert (await admin.receive_json())["error"]["code"] == "not_found"

    # Trennen: bleibt in der Liste, nicht mehr verbunden
    await dev.send_json({"id": 9, "type": "unsubscribe_events", "subscription": 1})
    await dev.receive_json()
    await admin.send_json({"id": 6, "type": f"{DOMAIN}/clients"})
    items = (await admin.receive_json())["result"]["clients"]
    assert len(items) == 1 and not items[0]["online"] and items[0]["last"] > 0

    # Entfernen (nur von Hand)
    await admin.send_json({"id": 7, "type": f"{DOMAIN}/client_delete", "client": CID})
    assert (await admin.receive_json())["result"]["clients"] == []
    await admin.send_json({"id": 8, "type": f"{DOMAIN}/client_delete", "client": CID})
    assert (await admin.receive_json())["error"]["code"] == "not_found"


async def test_liste_bleibt_nach_neustart(hass: HomeAssistant, hass_ws_client, hass_storage) -> None:
    hass_storage[f"{DOMAIN}.geraete"] = {"version": 1, "key": f"{DOMAIN}.geraete", "data": {"clients": {
        CID: {"name": "Küche", "ua": IPAD, "user": "Tobias", "first": 1.0, "last": 2.0, "local": {"wall": True},
              "role": "wall", "cfg": {"start": "licht", "std": "kaputt"}},
        "kaputt": {"name": "zu kurz"},
    }}}
    await _setup(hass)
    admin = await hass_ws_client(hass)
    await admin.send_json({"id": 1, "type": f"{DOMAIN}/clients"})
    items = (await admin.receive_json())["result"]["clients"]
    assert [c["name"] for c in items] == ["Küche"]
    assert items[0]["role"] == "wall" and items[0]["cfg"] == {"start": "licht"} and not items[0]["online"]


async def test_diagnose_protokoll(hass: HomeAssistant, hass_ws_client, hass_read_only_access_token) -> None:
    await _setup(hass)
    silk = "Mozilla/5.0 (Linux; Android 9; AEOTH) AppleWebKit/537.36 Silk/126.1.1 Chrome/126 Safari/537.36"
    dev = await hass_ws_client(hass, hass_read_only_access_token)
    # Unbekanntes Gerät: abgewiesen
    await dev.send_json({"id": 1, "type": f"{DOMAIN}/client_log", "client": CID, "events": []})
    assert (await dev.receive_json())["error"]["code"] == "not_found"
    await dev.send_json({"id": 2, "type": f"{DOMAIN}/client_subscribe", "client": CID, "ua": silk, "local": {"wall": True, "echo": True}})
    assert (await dev.receive_json())["success"]
    await dev.receive_json()
    # Echo meldet (auch ohne Admin-Zugang); unbekannte Arten fallen weg, Text wird gekürzt
    await dev.send_json({"id": 3, "type": f"{DOMAIN}/client_log", "client": CID, "events": [
        {"ts": 1000.0, "kind": "start", "text": "Silk neu geöffnet"}, {"ts": 1001, "kind": "boese", "text": "x"},
        {"ts": 1002, "kind": "verdeckt", "text": "y" * 500}]})
    assert (await dev.receive_json())["success"]
    await dev.send_json({"id": 4, "type": f"{DOMAIN}/client_log_clear", "client": CID})
    assert (await dev.receive_json())["error"]["code"] == "unauthorized"
    await dev.send_json({"id": 9, "type": "unsubscribe_events", "subscription": 2})
    await dev.receive_json()

    admin = await hass_ws_client(hass)
    await admin.send_json({"id": 1, "type": f"{DOMAIN}/clients"})
    log = (await admin.receive_json())["result"]["clients"][0]["log"]
    assert [e["kind"] for e in log] == ["verbunden", "start", "verdeckt", "getrennt"]
    assert log[1] == {"ts": 1000.0, "kind": "start", "text": "Silk neu geöffnet"} and len(log[2]["text"]) == 300
    # Normales Gerät: kein Protokoll
    await admin.send_json({"id": 2, "type": f"{DOMAIN}/client_set", "client": CID, "role": "wall"})
    assert (await admin.receive_json())["success"]
    await admin.send_json({"id": 3, "type": f"{DOMAIN}/client_log", "client": CID, "events": [{"ts": 5, "kind": "info", "text": "z"}]})
    assert (await admin.receive_json())["success"]
    await admin.send_json({"id": 4, "type": f"{DOMAIN}/clients"})
    assert len((await admin.receive_json())["result"]["clients"][0]["log"]) == 4
    await admin.send_json({"id": 6, "type": f"{DOMAIN}/client_log_clear", "client": CID})
    res = await admin.receive_json()
    assert res["success"] and res["result"]["clients"][0]["log"] == []
