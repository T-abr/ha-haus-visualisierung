"""Essensplan: Einstellungen, Gerichte, Wochenplan und Websocket-Befehle (essen.py, pytest tests/backend)."""
from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from test_push import _setup

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.essen import MealBook, clean_dish
from custom_components.haus_visualisierung.store import sanitize

NUDELN = {"name": " Spaghetti  Bolognese ", "portions": 2, "url": "https://example.org/r", "ings": [{"n": "Nudeln", "q": 250, "u": "g"}, {"n": "Salz"}]}


def _tag(n=0):
    return (dt_util.now().date() + timedelta(days=n)).isoformat()


def test_einstellungen() -> None:
    std = {"enabled": True, "card": True, "saver": True, "ideas": True, "slots": ["abend"], "persons": 4}
    assert sanitize({})["essen"] == std
    assert sanitize({"essen": {"enabled": "ja", "slots": [], "persons": 0, "evil": 1}})["essen"] == std
    es = sanitize({"essen": {"saver": False, "slots": ["abend", "mittag", "x"], "persons": 3}})["essen"]
    assert es["saver"] is False and es["slots"] == ["mittag", "abend"] and es["persons"] == 3


def test_gericht_geprueft() -> None:
    d = clean_dish(NUDELN)
    assert d["name"] == "Spaghetti Bolognese" and d["ings"] == [{"n": "Nudeln", "q": 250, "u": "g"}, {"n": "Salz", "q": None, "u": ""}]
    assert clean_dish({"name": "  "}) is None and clean_dish("x") is None
    d = clean_dish({"name": "A", "portions": 0, "url": "javascript:alert(1)", "ings": [{"n": ""}, 3, {"n": "Ei", "q": float("inf")}, {"n": "Öl", "q": -1, "u": "ml"}]})
    assert d == {"name": "A", "portions": 4, "url": "", "ings": [{"n": "Ei", "q": None, "u": ""}, {"n": "Öl", "q": None, "u": ""}]}


async def test_plan(hass: HomeAssistant) -> None:
    book = MealBook(hass)
    did = book.save_dish(NUDELN)
    assert book.set_entry(_tag(), "abend", {"dish": did}) and book.set_entry(_tag(1), "abend", {"text": "Reste"})
    assert not book.set_entry(_tag(), "abend", {"dish": "00000000"}) and not book.set_entry("20270101", "abend", {"text": "x"})
    assert not book.set_entry("2001-01-01", "abend", {"text": "x"})
    # eingekauft bleibt, solange sich Gericht und Personen nicht ändern
    book.mark_done([[_tag(), "abend"], ["kaputt"], [_tag(5), "abend"]])
    book.set_entry(_tag(), "abend", {"dish": did})
    assert book.plan[_tag()]["abend"] == {"dish": did, "done": True}
    book.set_entry(_tag(), "abend", {"dish": did, "persons": 6})
    assert book.plan[_tag()]["abend"] == {"dish": did, "persons": 6}
    # gelöschtes Gericht bleibt als Text im Plan, leere Tage fallen heraus
    assert book.delete_dish(did) and not book.delete_dish(did)
    assert book.plan[_tag()]["abend"] == {"text": "Spaghetti Bolognese", "persons": 6}
    book.set_entry(_tag(), "abend", None)
    assert list(book.plan) == [_tag(1)]


async def test_speichern_und_laden(hass: HomeAssistant, hass_storage) -> None:
    did = "0a1b2c3d"
    hass_storage[f"{DOMAIN}.essen"] = {"version": 1, "key": f"{DOMAIN}.essen", "data": {
        "dishes": {did: NUDELN, "../x": NUDELN, "11111111": {}},
        "plan": {_tag(): {"abend": {"dish": did}, "nachts": {"text": "x"}}, _tag(1): {"abend": {"dish": "weg"}}, "x": {"abend": {"text": "y"}}}}}
    book = MealBook(hass)
    await book.async_load()
    assert list(book.dishes) == [did] and book.plan == {_tag(): {"abend": {"dish": did}}}


async def test_befehle_ohne_admin(hass: HomeAssistant, hass_ws_client, hass_read_only_access_token) -> None:
    await _setup(hass)
    ws = await hass_ws_client(hass, hass_read_only_access_token)
    await ws.send_json({"id": 1, "type": f"{DOMAIN}/essen_subscribe"})
    assert (await ws.receive_json())["success"]
    assert (await ws.receive_json())["event"] == {"dishes": {}, "plan": {}}
    await ws.send_json({"id": 2, "type": f"{DOMAIN}/essen", "action": "dish_save", "dish": NUDELN})
    ev, res = await ws.receive_json(), await ws.receive_json()
    did = res["result"]["dish_id"]
    assert ev["event"]["dishes"][did]["portions"] == 2
    await ws.send_json({"id": 3, "type": f"{DOMAIN}/essen", "action": "set", "day": _tag(), "slot": "abend", "entry": {"dish": did}})
    ev, res = await ws.receive_json(), await ws.receive_json()
    assert ev["event"]["plan"] == {_tag(): {"abend": {"dish": did}}} and res["result"] == {"ok": True}
    await ws.send_json({"id": 4, "type": f"{DOMAIN}/essen", "action": "dish_save", "dish_id": "ffffffff", "dish": NUDELN})
    assert (await ws.receive_json())["error"]["code"] == "invalid"
