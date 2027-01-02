"""Websocket-Befehle für Panel und Karten."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.util import dt as dt_util

from . import automations, clients, display_setup, essen, hausbau, rezeptideen, rezeptlink
from .backup import export_doc, parse_doc
from .pin import PIN_RE, Throttle, make_hash, verify
from .alarmanlage import ACTIONS
from .const import DOMAIN, HOUSE_MODES, VERSION
from .lueftung import PLATFORM as VENT_PLATFORM, vent_entities
from .maintenance import BATT, CW300, counter, parse_date
from .oberflaeche import SIGNAL_VERSION
from .scenes import async_apply, sanitize_scenes
from .durchsage import MAX_TEXT as DS_TEXT, async_durchsage, stimme as ds_stimme, ziele as ds_ziele
from .fotos import IMG_URL as FOTO_URL
from .klingel import IMG_URL
from .musik import async_favorites, fav_info, players as musik_players
from .zeitleiste import MAX_DAYS, async_timeline


@callback
def async_register_websocket(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_info)
    websocket_api.async_register_command(hass, ws_save)
    websocket_api.async_register_command(hass, ws_subscribe)
    websocket_api.async_register_command(hass, ws_push_info)
    websocket_api.async_register_command(hass, ws_push_test)
    websocket_api.async_register_command(hass, ws_alarms_subscribe)
    websocket_api.async_register_command(hass, ws_alarm_action)
    websocket_api.async_register_command(hass, ws_alarm_log)
    websocket_api.async_register_command(hass, ws_set_mode)
    websocket_api.async_register_command(hass, ws_anlage)
    websocket_api.async_register_command(hass, ws_alarm_code)
    websocket_api.async_register_command(hass, ws_action_test)
    websocket_api.async_register_command(hass, ws_presence_sim)
    websocket_api.async_register_command(hass, ws_appliance_ack)
    websocket_api.async_register_command(hass, ws_post_clear)
    websocket_api.async_register_command(hass, ws_maintenance_done)
    websocket_api.async_register_command(hass, ws_pin_set)
    websocket_api.async_register_command(hass, ws_pin_check)
    websocket_api.async_register_command(hass, ws_backup_list)
    websocket_api.async_register_command(hass, ws_backup_create)
    websocket_api.async_register_command(hass, ws_backup_get)
    websocket_api.async_register_command(hass, ws_backup_delete)
    websocket_api.async_register_command(hass, ws_backup_restore)
    websocket_api.async_register_command(hass, ws_export)
    websocket_api.async_register_command(hass, ws_scene_test)
    websocket_api.async_register_command(hass, ws_zeitleiste)
    websocket_api.async_register_command(hass, ws_fotos)
    websocket_api.async_register_command(hass, ws_fotos_refresh)
    websocket_api.async_register_command(hass, ws_energie_wacht)
    websocket_api.async_register_command(hass, ws_heiz_analyse)
    websocket_api.async_register_command(hass, ws_warmwasser)
    websocket_api.async_register_command(hass, ws_musik)
    websocket_api.async_register_command(hass, ws_durchsage_ziele)
    websocket_api.async_register_command(hass, ws_durchsage)
    websocket_api.async_register_command(hass, ws_verkehr_refresh)
    websocket_api.async_register_command(hass, ws_sauger)
    websocket_api.async_register_command(hass, ws_standort)
    websocket_api.async_register_command(hass, ws_wallbox)
    websocket_api.async_register_command(hass, ws_wecken)
    websocket_api.async_register_command(hass, ws_wallbox_monate)
    display_setup.async_register(hass)
    automations.async_register(hass)
    websocket_api.async_register_command(hass, hausbau.ws_hausbau_ki)
    clients.async_register(hass)
    essen.async_register(hass)
    rezeptideen.async_register(hass)
    rezeptlink.async_register(hass)


def _payload(hass: HomeAssistant) -> dict[str, Any]:
    data = hass.data[DOMAIN]
    return {
        "version": data["tausch"].version if "tausch" in data else VERSION,
        "options": data.get("options", {}),
        "layout": data["store"].data,
        "maintenance": data["maintenance"].snapshot() if "maintenance" in data else {},
    }


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/info"})
@callback
def ws_info(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Version, Panel-Optionen und Layout liefern."""
    connection.send_result(msg["id"], _payload(hass))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/save",
        vol.Required("changes"): [dict],
    }
)
@websocket_api.async_response
async def ws_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Layout speichern (nur Administratoren). Vor dem ersten Speichern eines Tages wird der alte Stand gesichert.

    ``changes``: nur die geänderten Einstellungen, der Rest bleibt wie gespeichert.
    """
    if backups := hass.data[DOMAIN].get("backups"):
        backups.before_save()
    store = hass.data[DOMAIN]["store"]
    layout = await store.async_patch(msg["changes"])
    connection.send_result(msg["id"], {"layout": layout})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/subscribe"})
@callback
def ws_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Änderungen am Layout an offene Panels schicken."""
    msg_id = msg["id"]

    @callback
    def _forward(layout: dict) -> None:
        connection.send_message(websocket_api.event_message(msg_id, {"layout": layout}))

    @callback
    def _forward_maint(state: dict) -> None:
        connection.send_message(websocket_api.event_message(msg_id, {"maintenance": state}))

    @callback
    def _forward_version(version: str) -> None:
        connection.send_message(websocket_api.event_message(msg_id, {"version": version}))

    unsubs = [
        hass.data[DOMAIN]["store"].async_add_listener(_forward),
        async_dispatcher_connect(hass, SIGNAL_VERSION, _forward_version),
    ]
    if "maintenance" in hass.data[DOMAIN]:
        unsubs.append(hass.data[DOMAIN]["maintenance"].async_add_listener(_forward_maint))

    @callback
    def _unsub() -> None:
        for u in unsubs:
            u()

    connection.subscriptions[msg_id] = _unsub
    connection.send_result(msg_id)
    connection.send_message(websocket_api.event_message(msg_id, _payload(hass)))


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/push_info"})
@callback
def ws_push_info(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Verfügbare notify-Dienste, aktuell genutzte Ziele und aktive Warnungen."""
    services = sorted(hass.services.async_services().get("notify", {}))
    monitor = hass.data[DOMAIN].get("monitor")
    connection.send_result(
        msg["id"],
        {"services": services, **(monitor.status() if monitor else {"targets": [], "active": []})},
    )


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/push_test"})
@websocket_api.async_response
async def ws_push_test(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Testmeldung an alle Ziele schicken."""
    monitor = hass.data[DOMAIN].get("monitor")
    targets = await monitor.async_test() if monitor else []
    connection.send_result(msg["id"], {"targets": targets})


def _monitor(hass: HomeAssistant):
    return hass.data.get(DOMAIN, {}).get("monitor")


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/alarms_subscribe"})
@callback
def ws_alarms_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Zustände der Meldungen (neu, quittiert, stumm) und das jüngste Protokoll live schicken."""
    msg_id = msg["id"]
    monitor = _monitor(hass)
    if monitor is None:
        connection.send_error(msg_id, "not_ready", "Alarmmanager nicht geladen")
        return

    @callback
    def _forward(snap: dict) -> None:
        connection.send_message(websocket_api.event_message(msg_id, snap))

    connection.subscriptions[msg_id] = monitor.book.async_add_listener(_forward)
    connection.send_result(msg_id)
    connection.send_message(websocket_api.event_message(msg_id, monitor.book.snapshot()))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/alarm_action",
        vol.Required("key"): str,
        vol.Required("action"): vol.In(["ack", "ack_all", "mute", "unmute"]),
        vol.Optional("minutes"): vol.All(int, vol.Range(min=1, max=10080)),
        vol.Optional("until"): vol.In(["resolved", "morning"]),
    }
)
@websocket_api.async_response
async def ws_alarm_action(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Meldung quittieren, stummschalten oder Stummschaltung aufheben."""
    monitor = _monitor(hass)
    if monitor is None:
        connection.send_error(msg["id"], "not_ready", "Alarmmanager nicht geladen")
        return
    user = connection.user.name if connection.user else None
    res = monitor.async_action(msg["key"], msg["action"], user, msg.get("minutes"), msg.get("until"))
    if res is None:
        connection.send_error(msg["id"], "not_found", "Meldung ist nicht mehr aktiv")
        return
    connection.send_result(msg["id"], {"alarm": res})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/alarm_log",
        vol.Optional("days", default=7): vol.All(int, vol.Range(min=1, max=30)),
        vol.Optional("level"): vol.In(["alarm", "warn", "info"]),
        vol.Optional("key"): str,
    }
)
@callback
def ws_alarm_log(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Protokoll der letzten Tage und häufigste Meldungen."""
    monitor = _monitor(hass)
    if monitor is None:
        connection.send_result(msg["id"], {"log": [], "stats": []})
        return
    connection.send_result(msg["id"], {
        "log": monitor.book.query(msg["days"], msg.get("level"), msg.get("key")),
        "stats": monitor.book.stats(msg["days"]),
    })


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/set_mode", vol.Required("mode"): vol.In(HOUSE_MODES)}
)
@callback
def ws_set_mode(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Hausmodus setzen (Zuhause, Nacht, Abwesend, Urlaub)."""
    monitor = _monitor(hass)
    if monitor is None:
        connection.send_error(msg["id"], "not_ready", "Alarmmanager nicht geladen")
        return
    user = connection.user.name if connection.user else None
    monitor.house.set_mode(msg["mode"], user, "manual")
    connection.send_result(msg["id"], monitor.house.status())


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/anlage", vol.Required("action"): vol.In(ACTIONS),
     vol.Optional("entity_id"): str, vol.Optional("force", default=False): bool}
)
@websocket_api.async_response
async def ws_anlage(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Alarmanlage schalten (alarmanlage.py): mit dem hinterlegten Code; die PIN fragt das Panel vorher ab (pin.js)."""
    monitor = _monitor(hass)
    if monitor is None:
        connection.send_error(msg["id"], "not_ready", "Alarmmanager nicht geladen")
        return
    eid = msg.get("entity_id") or monitor.anlage.main()
    if not eid:
        connection.send_error(msg["id"], "not_found", "Keine Alarmanlage gefunden")
        return
    user = connection.user.name if connection.user else None
    connection.send_result(msg["id"], await monitor.anlage.schalten(eid, msg["action"], user, msg["force"]))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/alarm_code", vol.Required("code"): vol.All(str, vol.Length(max=32))}
)
@callback
def ws_alarm_code(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Code der Alarmanlage speichern (bleibt im Backend, wird nie ans Panel geschickt)."""
    monitor = _monitor(hass)
    if monitor is None:
        connection.send_error(msg["id"], "not_ready", "Alarmmanager nicht geladen")
        return
    monitor.book.set_code(msg["code"])
    monitor.book._changed()
    connection.send_result(msg["id"], {"code": bool(msg["code"])})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/action_test", vol.Required("action"): dict}
)
@websocket_api.async_response
async def ws_action_test(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Aktion probehalber ausführen (auch noch nicht gespeicherte); schaltende Aktionen nach 3 s zurück."""
    from .store import _actions
    monitor = _monitor(hass)
    acts = _actions([{**msg["action"], "enabled": True}])
    if monitor is None or not acts:
        connection.send_error(msg["id"], "invalid", "Aktion unvollständig")
        return
    calls = await monitor.runner.async_test(acts[0])
    if not calls:
        connection.send_error(msg["id"], "invalid", "Aktion unvollständig (Entität, Gruppenadresse oder TTS-Dienst fehlt)")
        return
    connection.send_result(msg["id"], {"calls": calls})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/presence_sim", vol.Optional("preview"): bool})
@websocket_api.async_response
async def ws_presence_sim(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Anwesenheits-Simulation: läuft sie, Vorlagetag, nächste Schaltvorgänge und Protokoll."""
    monitor = _monitor(hass)
    if monitor is None:
        connection.send_result(msg["id"], {"active": False, "source": None, "note": "", "next": [], "planned": 0, "log": []})
        return
    sim = monitor.sim
    connection.send_result(msg["id"], await sim.async_preview() if msg.get("preview") else sim.status())


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/appliance_ack", vol.Required("appliance"): str})
@callback
def ws_appliance_ack(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Haushaltsgerät quittieren („fertig“ → „aus“), z. B. nach dem Ausräumen."""
    monitor = _monitor(hass)
    if monitor is None:
        connection.send_error(msg["id"], "not_ready", "Alarmmanager nicht geladen")
        return
    key = f"appliance:{msg['appliance']}"
    if key in monitor.book.alarms:
        monitor.async_action(key, "ack", connection.user.name if connection.user else None)
    elif not monitor.appliances.ack(msg["appliance"]):
        connection.send_error(msg["id"], "not_found", "Gerät ist nicht fertig")
        return
    connection.send_result(msg["id"], {"ok": True})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/musik", vol.Optional("neu", default=False): bool})
@websocket_api.async_response
async def ws_musik(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Seite „Musik“: Player mit Art und Raum (Zwillinge von Music Assistant zusammengefasst) und Favoriten."""
    layout = hass.data[DOMAIN]["store"].data
    favs = await async_favorites(hass, layout, msg["neu"])
    connection.send_result(msg["id"], {"players": musik_players(hass, layout), "favs": favs, "fav_info": fav_info()})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/durchsage_ziele"})
@callback
def ws_durchsage_ziele(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Durchsage: Räume mit Lautsprechern und ob es eine Sprachausgabe für Text gibt."""
    layout = hass.data[DOMAIN]["store"].data
    connection.send_result(msg["id"], {"ziele": ds_ziele(hass, layout), "tts": bool(ds_stimme(hass, layout))})


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/durchsage", vol.Required("eids"): vol.All([str], vol.Length(min=1, max=50)),
    vol.Exclusive("text", "inhalt"): vol.All(str, vol.Length(max=DS_TEXT)), vol.Exclusive("clip", "inhalt"): str,
})
@websocket_api.async_response
async def ws_durchsage(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Durchsage abspielen: getippter Text oder hochgeladene Aufnahme (jeder angemeldete Benutzer)."""
    try:
        res = await async_durchsage(hass, hass.data[DOMAIN]["store"].data, msg["eids"], msg.get("text", ""), msg.get("clip", ""))
    except HomeAssistantError as err:
        connection.send_error(msg["id"], "durchsage", str(err))
        return
    connection.send_result(msg["id"], res)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/post_clear"})
@callback
def ws_post_clear(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Briefkasten geleert: „Post ist da“ zurücksetzen (Knopf in der Kopfzeile)."""
    monitor = _monitor(hass)
    if monitor is None:
        connection.send_error(msg["id"], "not_ready", "Alarmmanager nicht geladen")
        return
    connection.send_result(msg["id"], {"ok": monitor.post.clear()})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/maintenance_done",
        vol.Required("task"): str,
        vol.Optional("date"): str,
        vol.Optional("undo", default=False): bool,
    }
)
@callback
def ws_maintenance_done(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Wartungsaufgabe als erledigt markieren (heute oder an einem Datum) bzw. das letzte „Erledigt“ zurücknehmen.
    `task` = `batt:<entity_id>` quittiert einen Batteriewechsel (Batterieseite), `cw300` den Filter der Lüftung CW300
    (setzt dort die Filterlaufzeit zurück, Rückgängig stellt sie wieder her), `sauger:<sensor>` ein Verbrauchsteil eines
    Saugroboters (drückt dessen Knopf „zurücksetzen“, falls vorhanden). Aufgaben nach Betriebsstunden merken sich
    den Zählerstand. Darf jeder Benutzer, nicht nur Administratoren."""
    data = hass.data[DOMAIN]
    book = data.get("maintenance")
    task = msg["task"]
    cfg = data["store"].data.get("maintenance", {})
    tasks = {t["id"]: t for t in cfg.get("tasks", [])}
    batt = task.startswith(BATT) and hass.states.get(task[len(BATT):]) is not None
    vent = vent_entities(hass) if task == CW300 and cfg.get("enabled", True) and cfg.get("cw300", True) else {}
    cw300 = bool(vent.get("filter_laufzeit"))  # Filter der Lüftung (CW300 oder frei zugeordnet)
    monitor = _monitor(hass)
    teil = monitor.sauger.teil(task) if monitor is not None and task.startswith("sauger:") else None  # Verbrauchsteil
    if book is None or (task not in tasks and not batt and not cw300 and not teil):
        connection.send_error(msg["id"], "not_found", "Aufgabe nicht gefunden")
        return
    get = hass.states.get
    if msg["undo"]:
        hist = (book.data.get(task) or {}).get("history") or []
        before = hist[-1].get("hours") if hist and isinstance(hist[-1], dict) else None
        if not book.undo(task):
            connection.send_error(msg["id"], "not_found", "Nichts zum Zurücknehmen")
            return
        if cw300 and isinstance(before, (int, float)):
            _vent_service(hass, vent, "set_filter_runtime", {"hours": before})
    else:
        today = dt_util.now().date()
        day = parse_date(msg["date"]) if msg.get("date") else today
        if day is None or day > today:
            connection.send_error(msg["id"], "invalid", "Ungültiges Datum")
            return
        t = tasks.get(task) or {}
        hours = (counter(get, vent["filter_laufzeit"]) if cw300
                 else counter(get, t.get("sensor")) if t.get("mode") in ("stunden", "beides") else None)
        book.done(task, day, connection.user.name if connection.user else None, hours)
        if cw300 and (reset := vent.get("filter_zurucksetzen")):
            hass.async_create_task(hass.services.async_call(reset.split(".", 1)[0], "press", {"entity_id": reset}))
        if teil and (reset := teil.get("reset")) and get(reset) is not None:
            # Saugroboter: Restlaufzeit am Gerät zurücksetzen (Knopf „… zurücksetzen“, bei Roborock erst in HA aktivieren)
            hass.async_create_task(hass.services.async_call("button", "press", {"entity_id": reset}))
    connection.send_result(msg["id"], {"maintenance": book.snapshot()})


@callback
def _vent_service(hass: HomeAssistant, vent: dict[str, str], service: str, data: dict) -> None:
    """Dienst der Lüftung CW300 für genau die Anlage aufrufen, deren Entitäten erkannt wurden."""
    entry = er.async_get(hass).async_get(vent["filter_laufzeit"])
    if not entry or entry.platform != VENT_PLATFORM:
        return  # andere Lüftung: kein Dienst zum Zurückstellen der Laufzeit
    extra = {"config_entry_id": entry.config_entry_id} if entry.config_entry_id else {}
    if hass.services.has_service(VENT_PLATFORM, service):
        hass.async_create_task(hass.services.async_call(VENT_PLATFORM, service, {**data, **extra}))


# ---------- Sicherungen (backup.py) ----------
def _backups(hass: HomeAssistant):
    return hass.data.get(DOMAIN, {}).get("backups")


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/backup_list"})
@callback
def ws_backup_list(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Gespeicherte Sicherungen (jüngste zuerst) ohne Inhalt."""
    b = _backups(hass)
    connection.send_result(msg["id"], {"items": b.listing() if b else []})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/backup_create"})
@callback
def ws_backup_create(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Jetzt sichern."""
    b = _backups(hass)
    if b is None:
        connection.send_error(msg["id"], "not_ready", "Sicherungen nicht geladen")
        return
    item = b.create("manuell", connection.user.name if connection.user else "")
    connection.send_result(msg["id"], {"id": item["id"], "items": b.listing()})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/backup_get", vol.Required("backup"): str})
@callback
def ws_backup_get(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Inhalt einer Sicherung als Datei (zum Herunterladen)."""
    b = _backups(hass)
    item = b.get(msg["backup"]) if b else None
    if item is None:
        connection.send_error(msg["id"], "not_found", "Sicherung nicht gefunden")
        return
    connection.send_result(msg["id"], b.doc(item))


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/backup_delete", vol.Required("backup"): str})
@callback
def ws_backup_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    b = _backups(hass)
    if b is None or not b.delete(msg["backup"]):
        connection.send_error(msg["id"], "not_found", "Sicherung nicht gefunden")
        return
    connection.send_result(msg["id"], {"items": b.listing()})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/export"})
@callback
def ws_export(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Aktueller Stand als Datei: Layout und Wartungsstand, ohne Alarmcode und PIN."""
    data = hass.data[DOMAIN]
    connection.send_result(msg["id"], export_doc(data["store"].data, data["maintenance"].snapshot() if "maintenance" in data else {}))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/backup_restore",
        vol.Exclusive("backup", "quelle"): str,
        vol.Exclusive("data", "quelle"): dict,
        vol.Optional("maintenance", default=True): bool,
    }
)
@websocket_api.async_response
async def ws_backup_restore(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Sicherung oder hochgeladene Datei übernehmen; der bisherige Stand wird vorher gesichert."""
    b = _backups(hass)
    if b is None:
        connection.send_error(msg["id"], "not_ready", "Sicherungen nicht geladen")
        return
    if "backup" in msg:
        item = b.get(msg["backup"])
        if item is None:
            connection.send_error(msg["id"], "not_found", "Sicherung nicht gefunden")
            return
        layout, maint, reason = item["layout"], item.get("maintenance"), "wiederherstellen"
    elif "data" in msg:
        parsed = parse_doc(msg["data"])
        if parsed is None:
            connection.send_error(msg["id"], "invalid", "Keine Sicherung der Haus Visualisierung")
            return
        (layout, maint), reason = parsed, "import"
    else:
        connection.send_error(msg["id"], "invalid", "Sicherung oder Datei fehlt")
        return
    saved = await b.async_restore(layout, maint if msg["maintenance"] else None, reason)
    connection.send_result(msg["id"], {"layout": saved, "items": b.listing()})


# ---------- PIN für heikle Aktionen (pin.py) ----------
_THROTTLE = Throttle()


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/pin_set", vol.Required("pin"): vol.All(str, vol.Length(max=8))}
)
@callback
def ws_pin_set(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """PIN setzen (4–8 Ziffern) oder mit leerem Wert löschen; gespeichert wird nur ein Hash."""
    monitor = _monitor(hass)
    if monitor is None:
        connection.send_error(msg["id"], "not_ready", "Alarmmanager nicht geladen")
        return
    pin = msg["pin"].strip()
    if pin and not PIN_RE.match(pin):
        connection.send_error(msg["id"], "invalid", "Die PIN braucht 4 bis 8 Ziffern")
        return
    monitor.book.pin = make_hash(pin) if pin else {}
    monitor.book._changed()
    connection.send_result(msg["id"], {"pin": bool(pin)})


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/pin_check", vol.Required("pin"): vol.All(str, vol.Length(max=16))}
)
@callback
def ws_pin_check(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """PIN prüfen (jeder Benutzer). Nach 5 Fehlversuchen eine Minute gesperrt."""
    monitor = _monitor(hass)
    if monitor is None or not monitor.book.pin.get("hash"):
        connection.send_result(msg["id"], {"ok": True, "pin": False})
        return
    src = f"user:{connection.user.id}" if connection.user else "anon"
    wait = _THROTTLE.locked_for(src)
    if wait:
        connection.send_result(msg["id"], {"ok": False, "wait": wait})
        return
    if verify(monitor.book.pin, msg["pin"]):
        _THROTTLE.ok(src)
        connection.send_result(msg["id"], {"ok": True})
        return
    _THROTTLE.fail(src)
    connection.send_result(msg["id"], {"ok": False, "wait": _THROTTLE.locked_for(src)})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/scene_test", vol.Required("ents"): dict})
@websocket_api.async_response
async def ws_scene_test(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Szene aus dem Editor ausprobieren, ohne sie zu speichern."""
    sc = sanitize_scenes({"test": {"name": "Test", "ents": msg["ents"]}}).get("test")
    calls = await async_apply(hass, sc["ents"]) if sc else 0
    connection.send_result(msg["id"], {"calls": calls})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/zeitleiste",
        vol.Optional("days", default=3): vol.All(int, vol.Range(min=1, max=MAX_DAYS)),
    }
)
@websocket_api.async_response
async def ws_zeitleiste(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Zeitleiste „Was war los?“: Türen, Klingel (Standbild als signierte Adresse), Bewegung, Modus, Alarme."""
    from homeassistant.components.http.auth import async_sign_path

    data = hass.data.get(DOMAIN, {})
    monitor, rings = data.get("monitor"), data.get("rings")
    since = dt_util.start_of_local_day(dt_util.now() - timedelta(days=msg["days"] - 1)).timestamp()
    res = await async_timeline(hass, data["store"].data, rings.query(since) if rings else [],
                               monitor.book.query(MAX_DAYS) if monitor else [], msg["days"])
    for e in res["events"]:
        if e.get("bild"):
            e["bild"] = async_sign_path(hass, f"{IMG_URL}/{e['bild']}", timedelta(hours=2),
                                        refresh_token_id=connection.refresh_token_id)
    connection.send_result(msg["id"], res)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/fotos"})
@callback
def ws_fotos(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Fotos des geteilten iCloud-Albums für den Bildschirmschoner (signierte Adressen, 24 h gültig)."""
    from homeassistant.components.http.auth import async_sign_path

    album = hass.data.get(DOMAIN, {}).get("fotos")
    if album is None:
        connection.send_result(msg["id"], {"photos": [], "count": 0, "updated": 0, "error": "", "busy": False})
        return
    photos = [{"url": async_sign_path(hass, f"{FOTO_URL}/{p['file']}", timedelta(hours=24),
                                      refresh_token_id=connection.refresh_token_id),
               "w": p.get("w"), "h": p.get("h"), "caption": p.get("caption", ""), "date": p.get("date", ""),
               "place": p.get("place", "")}
              for p in album.photos]
    connection.send_result(msg["id"], {**album.status(), "photos": photos})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/fotos_refresh"})
@websocket_api.async_response
async def ws_fotos_refresh(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Album sofort neu lesen (Knopf „Jetzt laden“ in den Einstellungen); antwortet nach dem Abruf mit dem Stand."""
    album = hass.data.get(DOMAIN, {}).get("fotos")
    if album is None:
        connection.send_error(msg["id"], "not_ready", "Fotos nicht eingerichtet")
        return
    await album.async_refresh()
    connection.send_result(msg["id"], album.status())


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/energie_wacht"})
@websocket_api.async_response
async def ws_energie_wacht(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Grundlast der letzten Nächte, Stromfresser heute/gestern und PV-Ertrag gegen die Prognose (energiewacht.py)."""
    monitor = _monitor(hass)
    if monitor is None:
        connection.send_error(msg["id"], "not_ready", "Alarmmanager nicht bereit")
        return
    connection.send_result(msg["id"], {**await monitor.energie.async_info(), "ertrag": monitor.ertrag.info()})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/heiz_analyse", vol.Optional("force"): bool})
@websocket_api.async_response
async def ws_heiz_analyse(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Heizungs-Analyse: Kennzahlen je Raum und Empfehlungen (heizanalyse.py); force = Statistik neu lesen."""
    monitor = _monitor(hass)
    if monitor is None:
        connection.send_error(msg["id"], "not_ready", "Alarmmanager nicht bereit")
        return
    connection.send_result(msg["id"], await monitor.heizung.async_info(bool(msg.get("force"))))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/warmwasser"})
@websocket_api.async_response
async def ws_warmwasser(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Warmwasser-Reichweite in Duschen und Kamin-Hinweis (warmwasser.py)."""
    monitor = _monitor(hass)
    if monitor is None:
        connection.send_error(msg["id"], "not_ready", "Alarmmanager nicht bereit")
        return
    connection.send_result(msg["id"], await monitor.warmwasser.async_info())


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/verkehr_refresh"})
@callback
def ws_verkehr_refresh(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Karte „Verkehr“: Fahrzeiten sofort bei Waze abfragen (auch außerhalb des Zeitfensters, höchstens einmal je
    Minute); die Antwort kommt über den Schnappschuss des Alarmmanagers."""
    monitor = _monitor(hass)
    if monitor is None:
        connection.send_error(msg["id"], "not_ready", "Alarmmanager nicht bereit")
        return
    ok = monitor.verkehr.refresh()
    if ok:
        monitor.heim.refresh_wege()  # Karte „Unterwegs“ zeigt auch die Personen
    connection.send_result(msg["id"], {"ok": ok})


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/sauger",
    vol.Required("entity_id"): str,
    vol.Required("action"): vol.In(["start", "pause", "home", "stop", "locate", "clean_area"]),
    vol.Optional("areas"): [str],
})
@websocket_api.async_response
async def ws_sauger(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Saugroboter bedienen (saugroboter.py): Start/Pause/Zur Station/Stopp/Finden oder Räume saugen; vor dem Start
    schaltet die Visu ggf. die Alarmanlage um. Ergebnis {ok, text?}."""
    monitor = _monitor(hass)
    if monitor is None:
        connection.send_error(msg["id"], "not_ready", "Alarmmanager nicht bereit")
        return
    connection.send_result(msg["id"], await monitor.sauger.befehl(msg["entity_id"], msg["action"], msg.get("areas")))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/standort", vol.Optional("person"): str})
@callback
def ws_standort(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Standort jetzt abfragen (standort.py): eine Person oder alle überwachten. Ergebnis {asked, skipped} (Namen)."""
    monitor = _monitor(hass)
    if monitor is None:
        connection.send_error(msg["id"], "not_ready", "Alarmmanager nicht bereit")
        return
    connection.send_result(msg["id"], monitor.standort.request(msg.get("person")))


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/wallbox",
    vol.Required("action"): vol.In(["set", "clear", "heat"]),
    vol.Optional("at"): str,
    vol.Optional("car"): vol.All(int, vol.Range(min=0, max=9)),
    vol.Optional("soc"): vol.All(int, vol.Range(min=10, max=100)),
    vol.Optional("kwh"): vol.All(int, vol.Range(min=1, max=200)),
})
@callback
def ws_wallbox(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Ladeplan der Wallbox (wallbox.py): einmalige Fahrt planen, die nächste löschen/auslassen oder das Auto vorheizen. Ergebnis {ok, text?}."""
    monitor = _monitor(hass)
    if monitor is None:
        connection.send_error(msg["id"], "not_ready", "Alarmmanager nicht bereit")
        return
    connection.send_result(msg["id"], monitor.wallbox.command(msg["action"], msg.get("at"), msg.get("soc"), msg.get("kwh"),
                                                                  msg.get("car")))


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/wallbox_monate",
    vol.Optional("jahr"): vol.All(int, vol.Range(min=2000, max=2100)),
})
@websocket_api.async_response
async def ws_wallbox_monate(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Kosten und Sonnenanteil der Ladungen je Monat (ladebilanz.py). Ergebnis {monate: […], cur}, mit jahr {jahr: {…}, cur}."""
    monitor = _monitor(hass)
    if monitor is None:
        connection.send_error(msg["id"], "not_ready", "Alarmmanager nicht bereit")
        return
    connection.send_result(msg["id"], await monitor.wallbox.async_months(msg.get("jahr")))


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/wecken",
    vol.Required("area"): str,
    vol.Required("action"): vol.In(["set", "skip", "reset", "awake", "snooze"]),
    vol.Optional("at"): str,
})
@callback
def ws_wecken(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Sanft aufwachen (aufwachen.py): nächste Weckzeit ändern/auslassen, „Bin wach“, „Noch 10 Minuten“. Ergebnis {ok, text?}."""
    monitor = _monitor(hass)
    if monitor is None:
        connection.send_error(msg["id"], "not_ready", "Alarmmanager nicht bereit")
        return
    connection.send_result(msg["id"], monitor.wecken.command(msg["area"], msg["action"], msg.get("at")))
