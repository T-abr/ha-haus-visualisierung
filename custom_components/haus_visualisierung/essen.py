"""Essensplan: Gerichte-Sammlung und Wochenplan (Frontend ``modules/essen.js``, Seite „Listen“ → „Essensplan“).

Gerichte: Name, Portionen, Zutaten ({n: Name, q: Menge oder None, u: Einheit}; Gramm und Milliliter als Grundeinheit) und
auf Wunsch ein Link zum Rezept. Plan: je Tag und Mahlzeit (``SLOTS``) ein Gericht oder ein freier Text („Reste“), dazu die
Personenzahl, falls sie vom Standard abweicht, und ``done``, sobald die Zutaten auf der Einkaufsliste stehen.

Ändern darf jeder angemeldete Benutzer (wie die Einkaufsliste), deshalb liegen die Daten nicht im Layout, sondern in
``.storage/haus_visualisierung.essen``. Die Einkaufsliste selbst füllt das Frontend über die Dienste ``todo.*``.
"""

from __future__ import annotations

import copy
import math
import re
import uuid
from collections.abc import Callable
from datetime import date, timedelta
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN

SLOTS = ("frueh", "mittag", "abend")
MAX_DISHES = 500
MAX_INGS = 60
MAX_PERSONS = 50
KEEP_DAYS = 400       # so lange bleibt der Plan, damit „länger nicht gegessen“ stimmt
AHEAD_DAYS = 400
_ID = re.compile(r"^[0-9a-f]{8}$")


def _text(val: Any, size: int) -> str:
    return " ".join(val.split())[:size] if isinstance(val, str) else ""


def _count(val: Any) -> int | None:
    return val if isinstance(val, int) and not isinstance(val, bool) and 1 <= val <= MAX_PERSONS else None


def _day(val: Any) -> date | None:
    """Datum genau in der Form 2027-01-31 (sie ist auch der Schlüssel im Plan)."""
    try:
        day = date.fromisoformat(val)
    except (TypeError, ValueError):
        return None
    return day if day.isoformat() == val else None


def clean_dish(raw: Any) -> dict | None:
    """Gericht prüfen; None ohne Namen."""
    if not isinstance(raw, dict) or not (name := _text(raw.get("name"), 80)):
        return None
    url = raw.get("url").strip() if isinstance(raw.get("url"), str) else ""
    ings = []
    for i in raw["ings"][:MAX_INGS] if isinstance(raw.get("ings"), list) else []:
        if not isinstance(i, dict) or not (n := _text(i.get("n"), 80)):
            continue
        q = i.get("q")
        ok = isinstance(q, (int, float)) and not isinstance(q, bool) and math.isfinite(q) and 0 < q <= 1_000_000
        ings.append({"n": n, "q": q if ok else None, "u": _text(i.get("u"), 20) if ok else ""})
    return {"name": name, "portions": _count(raw.get("portions")) or 4, "ings": ings,
            "url": url if re.match(r"^https?://\S+$", url) and len(url) <= 500 else ""}


def clean_entry(raw: Any, dishes: dict[str, dict]) -> dict | None:
    """Eintrag im Plan prüfen: bekanntes Gericht oder freier Text, sonst None."""
    if not isinstance(raw, dict):
        return None
    out: dict[str, Any] = {}
    if isinstance(raw.get("dish"), str) and raw["dish"] in dishes:
        out["dish"] = raw["dish"]
    elif text := _text(raw.get("text"), 80):
        out["text"] = text
    else:
        return None
    if persons := _count(raw.get("persons")):
        out["persons"] = persons
    if raw.get("done") is True:
        out["done"] = True
    return out


class MealBook:
    """Gerichte und Plan, mit Abos für offene Panels."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[dict] = Store(hass, 1, f"{DOMAIN}.essen")
        self.dishes: dict[str, dict] = {}
        self.plan: dict[str, dict[str, dict]] = {}
        self._listeners: list[Callable[[dict], None]] = []

    async def async_load(self) -> None:
        raw = await self._store.async_load() or {}
        for did, dish in (raw.get("dishes") or {}).items():
            if _ID.match(did) and (d := clean_dish(dish)):
                self.dishes[did] = d
        for day, slots in (raw.get("plan") or {}).items():
            good = {s: e for s in SLOTS if (e := clean_entry(slots.get(s), self.dishes))} if isinstance(slots, dict) else {}
            if _day(day) and good:
                self.plan[day] = good

    def snapshot(self) -> dict:
        return copy.deepcopy({"dishes": self.dishes, "plan": self.plan})

    @callback
    def async_add_listener(self, cb: Callable[[dict], None]) -> Callable[[], None]:
        self._listeners.append(cb)
        return lambda: self._listeners.remove(cb) if cb in self._listeners else None

    def _changed(self) -> None:
        oldest = (dt_util.now().date() - timedelta(days=KEEP_DAYS)).isoformat()
        self.plan = {d: s for d, s in self.plan.items() if s and d >= oldest}
        self._store.async_delay_save(self.snapshot, 1)
        for cb in list(self._listeners):
            cb(self.snapshot())

    def set_entry(self, day: str, slot: str, entry: dict | None) -> bool:
        """Mahlzeit setzen oder (None) entfernen. Anderes Gericht oder andere Personenzahl: wieder einzukaufen."""
        when, today = _day(day), dt_util.now().date()
        if when is None or slot not in SLOTS or abs((when - today).days) > AHEAD_DAYS:
            return False
        if entry is None:
            self.plan.get(day, {}).pop(slot, None)
        else:
            new = clean_entry({**entry, "done": False}, self.dishes)
            if new is None:
                return False
            old = self.plan.get(day, {}).get(slot) or {}
            if old.get("done") and {k: v for k, v in old.items() if k != "done"} == new:
                new["done"] = True
            self.plan.setdefault(day, {})[slot] = new
        self._changed()
        return True

    def mark_done(self, items: list[list[str]]) -> None:
        """Zutaten dieser Mahlzeiten ([Tag, Mahlzeit]) stehen auf der Einkaufsliste."""
        for item in items:
            if len(item) == 2 and (entry := self.plan.get(item[0], {}).get(item[1])):
                entry["done"] = True
        self._changed()

    def save_dish(self, raw: dict, did: str | None = None) -> str | None:
        """Gericht anlegen (ohne did) oder ändern; liefert die Kennung."""
        dish = clean_dish(raw)
        if dish is None or (did is not None and did not in self.dishes) or (did is None and len(self.dishes) >= MAX_DISHES):
            return None
        did = did or uuid.uuid4().hex[:8]
        self.dishes[did] = dish
        self._changed()
        return did

    def delete_dish(self, did: str) -> bool:
        """Gericht löschen; im Plan bleibt sein Name als freier Text stehen."""
        dish = self.dishes.pop(did, None)
        if dish is None:
            return False
        for slots in self.plan.values():
            for entry in slots.values():
                if entry.get("dish") == did:
                    entry.pop("dish")
                    entry["text"] = dish["name"]
        self._changed()
        return True


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/essen_subscribe"})
@callback
def ws_essen_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Gerichte und Plan: sofort und bei jeder Änderung."""
    book: MealBook = hass.data[DOMAIN]["essen"]
    msg_id = msg["id"]

    @callback
    def _forward(data: dict) -> None:
        connection.send_message(websocket_api.event_message(msg_id, data))

    connection.subscriptions[msg_id] = book.async_add_listener(_forward)
    connection.send_result(msg_id)
    _forward(book.snapshot())


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/essen",
    vol.Required("action"): vol.In(["set", "done", "dish_save", "dish_delete"]),
    vol.Optional("day"): str,
    vol.Optional("slot"): vol.In(SLOTS),
    vol.Optional("entry"): vol.Any(None, dict),
    vol.Optional("items"): vol.All([[str]], vol.Length(max=100)),
    vol.Optional("dish_id"): str,
    vol.Optional("dish"): dict,
})
@callback
def ws_essen(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Plan oder Gerichte ändern. Ergebnis {ok, dish_id?}."""
    book: MealBook = hass.data[DOMAIN]["essen"]
    action, res = msg["action"], {"ok": True}
    if action == "set":
        res["ok"] = book.set_entry(msg.get("day", ""), msg.get("slot", ""), msg.get("entry"))
    elif action == "done":
        book.mark_done(msg.get("items") or [])
    elif action == "dish_save":
        did = book.save_dish(msg.get("dish") or {}, msg.get("dish_id"))
        res = {"ok": did is not None, "dish_id": did}
    else:
        res["ok"] = book.delete_dish(msg.get("dish_id", ""))
    if not res["ok"]:
        connection.send_error(msg["id"], "invalid", "Eingabe unvollständig oder nicht mehr vorhanden")
        return
    connection.send_result(msg["id"], res)


@callback
def async_register(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_essen_subscribe)
    websocket_api.async_register_command(hass, ws_essen)
