"""Verbundene Geräte: jeder Browser mit dem Panel (iPad, Wandpanel, Echo Show …) meldet sich mit einer Geräte-ID an.

Die Geräte-ID erzeugt der Browser einmal und merkt sie sich (localStorage „hv-client-id“). Die Liste liegt getrennt vom
Layout in `.storage/haus_visualisierung.geraete`: {id: {name, ua, user, first, last, local, role, cfg}}.

- Anmelden (`client_subscribe`) darf jeder angemeldete Benutzer; das Abo schickt dem Gerät seine Vorgaben und bei
  Bedarf den Befehl zum Neuladen. Solange das Abo offen ist, gilt das Gerät als verbunden.
- Ändern, Neuladen und Entfernen (`clients`, `client_set`, `client_reload`, `client_delete`) nur Administratoren.
- Vorgaben vom Admin gewinnen: `role` None heißt „nicht festgelegt“, dann gilt, was der Browser selbst gewählt hat
  (`local`, z. B. ?wandpanel=1 oder die Silk-Erkennung). So ändert sich für bestehende Geräte nichts, bis der Admin etwas setzt.
- Neue Geräte erscheinen von selbst, alte bleiben, bis sie von Hand entfernt werden.
- „Zuletzt gesehen“ wird nur beim Anmelden und Trennen gespeichert (verzögert), nicht laufend.
- Diagnose-Protokoll (`log`, nur Echo Show): das Gerät meldet Starts (neu geöffnet / neu geladen samt Grund und
  letztem Zustand vorher), verdeckte Zeiten und angehaltene Audio-Schleife (`client_log`), das Backend ergänzt
  Anmelden und Trennen (meldet es sich binnen LOG_SHORT wieder an, wird daraus ein Eintrag „kurz getrennt“). Die letzten
  LOG_MAX Einträge bleiben, angezeigt in den Einstellungen beim Gerät.
- Silk-Wächter (nur Echo Show mit `cfg.silk_player`): ist das Gerät SILK_WAIT getrennt, schickt Home Assistant über
  den Alexa Media Player den Befehl „öffne Silk“ (wie ein gesprochener Befehl) und wiederholt das alle SILK_EVERY,
  bis sich das Gerät wieder meldet. Notlösung, wenn Silk eingefroren, beendet oder von Alexa verdeckt ist.
"""

from __future__ import annotations

import copy
import re
import time
from collections.abc import Callable
from datetime import datetime
from functools import partial
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.storage import Store

from .akku import sanitize_akku
from .const import DOMAIN

STORAGE_KEY = f"{DOMAIN}.geraete"
STORAGE_VERSION = 1
SAVE_DELAY = 30
MAX_CLIENTS = 100
ID_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")
ROLES = ("normal", "wall", "echo")
DESIGNS = ("haus3d", "dunkel", "bisher")  # Design je Gerät (fehlt = Standard, siehe design.js)
# „batterien“ und „wartung“ sind seit der Seite „Pflege“ nur noch Weiterleitungen (bleiben gültig für Gespeichertes)
VIEWS = ("overview", "licht", "beschattung", "klima", "energie", "sicherheit", "alarme", "pflege", "batterien", "kalender", "listen", "wartung", "grundriss")
# Abweichungen vom Wandpanel je Gerät (fehlt = wie für alle Wandpanels eingestellt)
WALL_NUM = {"saver_min": 240, "black_min": 600, "return_min": 240}
WALL_BOOL = ("night_dim", "big_font")
LOG_MAX = 80                   # Einträge im Diagnose-Protokoll je Gerät
LOG_KINDS = ("start", "verbunden", "getrennt", "verdeckt", "audio", "info", "eingefroren", "netz", "waechter", "panel")
LOG_SHORT = 30                 # Trennen und erneutes Anmelden binnen so vieler Sekunden: ein Eintrag „kurz getrennt“
SILK_WAIT = 180                # Silk-Wächter: so lange getrennt (s), dann „öffne Silk“ schicken
SILK_EVERY = 900               # danach höchstens alle 15 min wiederholen, bis das Gerät wieder verbunden ist
SILK_CMD = "öffne Silk"
ENTITY_RE = re.compile(r"^[a-z_]+\.[a-z0-9_]+$")
WALL_STR = ("wake_entity",)


def guess_name(ua: str) -> str:
    """Kurzer Name aus der Kennung des Browsers, z. B. „iPad (Safari)“ oder „Echo Show (Silk)“."""
    ua = ua or ""
    if "Silk/" in ua:
        return "Echo Show (Silk)"
    if "Home Assistant/" in ua or "HomeAssistant/" in ua:
        app = "Companion-App"
    elif "Edg/" in ua:
        app = "Edge"
    elif "Firefox/" in ua:
        app = "Firefox"
    elif "Fully" in ua:
        app = "Fully Kiosk"
    elif "Chrome/" in ua or "CriOS/" in ua:
        app = "Chrome"
    elif "Safari/" in ua or "AppleWebKit/" in ua:
        app = "Safari"
    else:
        app = "Browser"
    for key, dev in (("iPad", "iPad"), ("iPhone", "iPhone"), ("Android", "Android"), ("Macintosh", "Mac"),
                     ("Windows", "Windows-PC"), ("Linux", "Linux-PC")):
        if key in ua:
            # iPadOS meldet sich als Mac; Touch erkennt erst der Browser selbst (siehe Frontend „tablet“)
            return f"{dev} ({app})"
    return app


def sanitize_cfg(raw: Any) -> dict:
    """Vorgaben eines Geräts: Startseite, Design, Standard-Dashboard, Abweichungen vom Wandpanel und Akku-Schonladen (akku.py)."""
    raw = raw if isinstance(raw, dict) else {}
    out: dict[str, Any] = {}
    if raw.get("start") in VIEWS:
        out["start"] = raw["start"]
    if raw.get("design") in DESIGNS:
        out["design"] = raw["design"]
    if isinstance(raw.get("std"), bool):
        out["std"] = raw["std"]
    w_raw = raw.get("wallpanel") if isinstance(raw.get("wallpanel"), dict) else {}
    wall: dict[str, Any] = {}
    for key, mx in WALL_NUM.items():
        v = w_raw.get(key)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            wall[key] = max(0, min(mx, int(v)))
    for key in WALL_BOOL:
        if isinstance(w_raw.get(key), bool):
            wall[key] = w_raw[key]
    for key in WALL_STR:
        v = w_raw.get(key)
        if isinstance(v, str) and v.strip() and re.match(r"^[a-z_]+\.[a-z0-9_]+$", v.strip()):
            wall[key] = v.strip()
    if wall:
        out["wallpanel"] = wall
    if akku := sanitize_akku(raw.get("akku")):
        out["akku"] = akku
    sp = raw.get("silk_player")
    if isinstance(sp, str) and sp.strip().startswith("media_player.") and ENTITY_RE.match(sp.strip()):
        out["silk_player"] = sp.strip()
    return out


def sanitize_log(raw: Any) -> list[dict]:
    """Diagnose-Protokoll: [{ts, kind, text}], älteste zuerst, höchstens LOG_MAX."""
    out = []
    for e in raw if isinstance(raw, list) else []:
        if not isinstance(e, dict) or e.get("kind") not in LOG_KINDS:
            continue
        try:
            ts = float(e.get("ts") or 0)
        except (TypeError, ValueError):
            continue
        out.append({"ts": ts, "kind": e["kind"], "text": str(e.get("text") or "")[:300]})
    return out[-LOG_MAX:]


def _local(raw: Any) -> dict:
    raw = raw if isinstance(raw, dict) else {}
    return {"wall": bool(raw.get("wall")), "echo": bool(raw.get("echo")), "std": bool(raw.get("std"))}


class ClientBook:
    """Liste der Geräte, wer gerade verbunden ist, und Abos (je Gerät für die Vorgaben, Admins für die Liste)."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[dict] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.data: dict[str, dict] = {}
        self._online: dict[str, int] = {}
        self._subs: dict[str, set[Callable[[dict], None]]] = {}
        self._listeners: list[Callable[[], None]] = []
        self._silk: dict[str, Callable[[], None]] = {}   # laufende Wächter-Zeitgeber je Gerät

    def async_add_listener(self, cb: Callable[[], None]) -> Callable[[], None]:
        """Bei geänderten Vorgaben benachrichtigen (z. B. Akku-Schonladen)."""
        self._listeners.append(cb)
        return lambda: self._listeners.remove(cb) if cb in self._listeners else None

    def _notify(self) -> None:
        for cb in list(self._listeners):
            cb()

    async def async_load(self) -> None:
        raw = await self._store.async_load() or {}
        items = raw.get("clients") if isinstance(raw.get("clients"), dict) else {}
        for cid, c in items.items():
            if not (isinstance(cid, str) and ID_RE.match(cid) and isinstance(c, dict)):
                continue
            self.data[cid] = {
                "name": str(c.get("name") or "")[:60], "ua": str(c.get("ua") or "")[:300],
                "user": str(c.get("user") or "")[:60], "first": float(c.get("first") or 0), "last": float(c.get("last") or 0),
                "local": _local(c.get("local")), "role": c.get("role") if c.get("role") in ROLES else None,
                "cfg": sanitize_cfg(c.get("cfg")), "log": sanitize_log(c.get("log")),
            }

    def _save(self) -> None:
        self._store.async_delay_save(lambda: {"clients": self.data}, SAVE_DELAY)

    def listing(self) -> list[dict]:
        """Für die Einstellungen: alle Geräte, verbundene zuerst, dann zuletzt gesehen."""
        out = [{"id": cid, **copy.deepcopy(c), "online": self._online.get(cid, 0) > 0} for cid, c in self.data.items()]
        out.sort(key=lambda c: (not c["online"], -c["last"]))
        return out

    def config(self, cid: str) -> dict:
        """Was das Gerät übernimmt: Rolle (None = selbst gewählt), Name und Vorgaben."""
        c = self.data.get(cid) or {}
        return {"id": cid, "name": c.get("name", ""), "role": c.get("role"), "cfg": copy.deepcopy(c.get("cfg") or {})}

    @callback
    def connect(self, cid: str, ua: str, user: str, local: Any, cb: Callable[[dict], None]) -> Callable[[], None]:
        now = time.time()
        c = self.data.get(cid)
        if c is None:
            if len(self.data) >= MAX_CLIENTS:
                # Ältestes nicht verbundenes Gerät weicht (Schutz gegen eine endlos wachsende Liste)
                old = min((k for k in self.data if not self._online.get(k)), key=lambda k: self.data[k]["last"], default=None)
                if old:
                    self.data.pop(old)
            c = self.data[cid] = {"name": guess_name(ua), "ua": "", "user": "", "first": now, "last": now,
                                  "local": {}, "role": None, "cfg": {}, "log": []}
        c.update(ua=(ua or "")[:300], user=(user or "")[:60], last=now, local=_local(local))
        self._diag(cid, "verbunden", "")
        self._silk_cancel(cid)
        self._online[cid] = self._online.get(cid, 0) + 1
        self._subs.setdefault(cid, set()).add(cb)
        self._save()

        @callback
        def _gone() -> None:
            self._online[cid] = max(0, self._online.get(cid, 1) - 1)
            subs = self._subs.get(cid)
            if subs:
                subs.discard(cb)
            if cid in self.data:
                self.data[cid]["last"] = time.time()
                self._diag(cid, "getrennt", "")
                self._save()
                if not self._online.get(cid):
                    self._silk_arm(cid, SILK_WAIT)

        return _gone

    # ---------- Silk-Wächter ----------

    def _silk_player(self, cid: str) -> str | None:
        return ((self.data.get(cid) or {}).get("cfg") or {}).get("silk_player") if self._is_echo(cid) else None

    @callback
    def _silk_arm(self, cid: str, delay: float) -> None:
        self._silk_cancel(cid)
        if self._silk_player(cid):
            self._silk[cid] = async_call_later(self.hass, delay, partial(self._silk_fire, cid))

    @callback
    def _silk_cancel(self, cid: str) -> None:
        if unsub := self._silk.pop(cid, None):
            unsub()

    @callback
    def async_stop(self) -> None:
        """Beim Entladen: Wächter-Zeitgeber beenden."""
        for cid in list(self._silk):
            self._silk_cancel(cid)

    @callback
    def _silk_fire(self, cid: str, _now: datetime) -> None:
        self._silk.pop(cid, None)
        player = self._silk_player(cid)
        if not player or self._online.get(cid):
            return
        st = self.hass.states.get(player)
        if st is None or st.state == "unavailable":
            self._diag(cid, "waechter", f"Silk-Wächter: {player} nicht erreichbar, „{SILK_CMD}“ nicht gesendet")
        else:
            self.hass.async_create_task(self.hass.services.async_call(
                "media_player", "play_media", {"entity_id": player, "media_content_type": "custom",
                                               "media_content_id": SILK_CMD}, blocking=False))
            self._diag(cid, "waechter", f"Silk-Wächter: „{SILK_CMD}“ an {player} gesendet")
        self._save()
        self._silk_arm(cid, SILK_EVERY)

    def _is_echo(self, cid: str) -> bool:
        c = self.data.get(cid) or {}
        return c.get("role") == "echo" or (c.get("role") is None and bool((c.get("local") or {}).get("echo")))

    def _diag(self, cid: str, kind: str, text: str, ts: float | None = None) -> None:
        """Eintrag ins Diagnose-Protokoll, nur für Echo-Geräte (Anmelden/Trennen sonst nicht mitschreiben)."""
        c = self.data.get(cid)
        if c is None or not self._is_echo(cid):
            return
        log = c.setdefault("log", [])
        now = ts or time.time()
        # Kurz getrennt (WLAN-Aussetzer, Panel neu eingehängt): Trennen und Anmelden zu einem Eintrag zusammenfassen
        if kind == "verbunden":
            last = next((i for i in range(len(log) - 1, -1, -1) if log[i]["kind"] in ("verbunden", "getrennt")), None)
            if last is not None and log[last]["kind"] == "getrennt" and 0 <= now - log[last]["ts"] <= LOG_SHORT:
                t0 = log[last]["ts"]
                log[last] = {"ts": t0, "kind": "verbunden", "text": f"Kurz getrennt ({round(now - t0)} s), wieder verbunden"}
                return
        log.append({"ts": now, "kind": kind, "text": text[:300]})
        del log[:-LOG_MAX]

    @callback
    def add_log(self, cid: str, events: list[dict]) -> bool:
        """Einträge vom Gerät selbst (Zeitpunkt vom Gerät, höchstens 10 min in der Zukunft)."""
        if cid not in self.data:
            return False
        now = time.time()
        for e in sanitize_log(events):
            self._diag(cid, e["kind"], e["text"], min(e["ts"] or now, now + 600))
        self._save()
        return True

    @callback
    def clear_log(self, cid: str) -> bool:
        c = self.data.get(cid)
        if c is None:
            return False
        c["log"] = []
        self._save()
        return True

    def _push(self, cid: str, msg: dict) -> None:
        for cb in list(self._subs.get(cid, ())):
            cb(msg)

    @callback
    def update(self, cid: str, *, name: str | None = None, role: Any = ..., cfg: Any = None) -> bool:
        c = self.data.get(cid)
        if c is None:
            return False
        if name is not None:
            c["name"] = name.strip()[:60] or c["name"]
        if role is not ...:
            c["role"] = role if role in ROLES else None
        if cfg is not None:
            c["cfg"] = sanitize_cfg(cfg)
        self._save()
        # Wächter neu einstellen (Alexa-Gerät eingetragen bzw. entfernt), falls das Gerät gerade getrennt ist
        if not self._online.get(cid):
            self._silk_arm(cid, SILK_WAIT)
        self._push(cid, {"config": self.config(cid)})
        self._notify()
        return True

    @callback
    def reload(self, cid: str) -> bool:
        if cid not in self.data:
            return False
        self._push(cid, {"reload": True})
        return bool(self._online.get(cid))

    @callback
    def delete(self, cid: str) -> bool:
        if self.data.pop(cid, None) is None:
            return False
        self._silk_cancel(cid)
        self._save()
        self._notify()
        # Ein noch verbundenes Gerät meldet sich beim nächsten Laden neu an (dann ohne Vorgaben)
        self._push(cid, {"config": {"id": cid, "name": "", "role": None, "cfg": {}}})
        return True


# ---------- Websocket ----------

def async_register(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_client_subscribe)
    websocket_api.async_register_command(hass, ws_clients)
    websocket_api.async_register_command(hass, ws_client_set)
    websocket_api.async_register_command(hass, ws_client_reload)
    websocket_api.async_register_command(hass, ws_client_delete)
    websocket_api.async_register_command(hass, ws_client_log)
    websocket_api.async_register_command(hass, ws_client_log_clear)


def _book(hass: HomeAssistant) -> ClientBook | None:
    return hass.data.get(DOMAIN, {}).get("clients")


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/client_subscribe",
    vol.Required("client"): vol.All(str, vol.Match(ID_RE)),
    vol.Optional("ua", default=""): vol.All(str, vol.Length(max=500)),
    vol.Optional("local", default={}): dict,
})
@callback
def ws_client_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Gerät anmelden; schickt sofort und bei jeder Änderung {config}, auf Wunsch des Admins {reload}."""
    book = _book(hass)
    if book is None:
        connection.send_error(msg["id"], "not_ready", "Geräteliste nicht geladen")
        return
    msg_id, cid = msg["id"], msg["client"]

    @callback
    def _forward(data: dict) -> None:
        connection.send_message(websocket_api.event_message(msg_id, data))

    user = connection.user.name if connection.user else ""
    connection.subscriptions[msg_id] = book.connect(cid, msg["ua"], user or "", msg["local"], _forward)
    connection.send_result(msg_id)
    _forward({"config": book.config(cid)})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/clients"})
@callback
def ws_clients(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    book = _book(hass)
    connection.send_result(msg["id"], {"clients": book.listing() if book else []})


@websocket_api.require_admin
@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/client_set",
    vol.Required("client"): str,
    vol.Optional("name"): vol.All(str, vol.Length(max=60)),
    vol.Optional("role"): vol.Any(None, vol.In(ROLES)),
    vol.Optional("cfg"): dict,
})
@callback
def ws_client_set(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Name, Rolle (None = das Gerät entscheidet selbst) und Vorgaben eines Geräts setzen; wirkt sofort am Gerät."""
    book = _book(hass)
    if book is None or not book.update(msg["client"], name=msg.get("name"), role=msg["role"] if "role" in msg else ...,
                                       cfg=msg.get("cfg")):
        connection.send_error(msg["id"], "not_found", "Gerät nicht gefunden")
        return
    connection.send_result(msg["id"], {"clients": book.listing()})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/client_reload", vol.Required("client"): str})
@callback
def ws_client_reload(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    book = _book(hass)
    if book is None or msg["client"] not in book.data:
        connection.send_error(msg["id"], "not_found", "Gerät nicht gefunden")
        return
    connection.send_result(msg["id"], {"online": book.reload(msg["client"])})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/client_delete", vol.Required("client"): str})
@callback
def ws_client_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    book = _book(hass)
    if book is None or not book.delete(msg["client"]):
        connection.send_error(msg["id"], "not_found", "Gerät nicht gefunden")
        return
    connection.send_result(msg["id"], {"clients": book.listing()})


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/client_log",
    vol.Required("client"): vol.All(str, vol.Match(ID_RE)),
    vol.Required("events"): vol.All(list, vol.Length(max=20)),
})
@callback
def ws_client_log(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Diagnose-Einträge vom Gerät (jeder angemeldete Benutzer, wie client_subscribe)."""
    book = _book(hass)
    if book is None or not book.add_log(msg["client"], msg["events"]):
        connection.send_error(msg["id"], "not_found", "Gerät nicht gefunden")
        return
    connection.send_result(msg["id"])


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/client_log_clear", vol.Required("client"): str})
@callback
def ws_client_log_clear(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    book = _book(hass)
    if book is None or not book.clear_log(msg["client"]):
        connection.send_error(msg["id"], "not_found", "Gerät nicht gefunden")
        return
    connection.send_result(msg["id"], {"clients": book.listing()})
