"""Seite „Automationen“: alle Automationen von Home Assistant auflisten und ein- bzw. ausschalten (nur Administratoren).

Die Liste kommt aus den Zuständen (`automation.*`), ergänzt um Bereich (Entitäts- bzw. Geräteregister), Beschreibung und
feste Zeiten für den Tageslauf (aus der Konfiguration der Automation, soweit Home Assistant sie bereitstellt). Neue Automationen
legt der Editor von Home Assistant an; das Panel springt nur dorthin.
"""

from __future__ import annotations

import re
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN

AUTOMATION = "automation"


def _raw_config(hass: HomeAssistant, entity_id: str) -> dict:
    """Konfiguration der Automation, {} wenn Home Assistant sie nicht (mehr) so bereitstellt."""
    try:
        comp = hass.data.get(AUTOMATION)
        ent = comp.get_entity(entity_id) if comp is not None else None
        raw = getattr(ent, "raw_config", None)
        return raw if isinstance(raw, dict) else {}
    except Exception:  # noqa: BLE001 – nur Zusatzinfo
        return {}


def _description(raw: dict) -> str:
    desc = raw.get("description")
    return str(desc).strip()[:300] if desc else ""


def _minuten(v: Any) -> int | None:
    """Minuten seit Mitternacht aus „7:00“, „07:00:00“ oder Sekunden (YAML liest 7:00:00 als Zahl)."""
    if isinstance(v, int) and not isinstance(v, bool):
        return v // 60 if 0 <= v < 86400 else None
    m = re.match(r"^(\d{1,2}):(\d{2})(:\d{2})?$", str(v).strip())
    return int(m[1]) * 60 + int(m[2]) if m and int(m[1]) < 24 and int(m[2]) < 60 else None


def _versatz(v: Any) -> int:
    """Versatz zu Sonnenauf- oder -untergang in Minuten („-00:30:00“, Sekunden oder {hours, minutes, seconds})."""
    if isinstance(v, dict):
        return round(sum(float(v.get(k) or 0) * f for k, f in (("hours", 60), ("minutes", 1), ("seconds", 1 / 60)) if isinstance(v.get(k) or 0, (int, float))))
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return round(v / 60)
    text = str(v or "").strip()
    m = _minuten(text.lstrip("+-"))
    return 0 if m is None else -m if text.startswith("-") else m


def _zeiten(raw: dict) -> list[dict[str, Any]]:
    """Feste Zeiten im Tageslauf: [{at: Minuten} | {sun: sunrise|sunset, offset: Minuten} | {entity: input_datetime…}]; andere Auslöser zählen nicht."""
    ausloeser = raw.get("triggers", raw.get("trigger"))
    out: list[dict[str, Any]] = []
    for t in ausloeser if isinstance(ausloeser, list) else [ausloeser]:
        if not isinstance(t, dict) or t.get("enabled") is False:
            continue
        art = t.get("trigger", t.get("platform"))
        if art == "time":
            for at in t["at"] if isinstance(t.get("at"), list) else [t.get("at")]:
                if isinstance(at, str) and re.match(r"^input_datetime\.[a-z0-9_]+$", at):
                    out.append({"entity": at})
                elif (m := _minuten(at)) is not None:
                    out.append({"at": m})
        elif art == "sun" and t.get("event") in ("sunrise", "sunset"):
            out.append({"sun": t["event"], "offset": _versatz(t.get("offset"))})
    return out[:6]


def list_automations(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Alle Automationen, sortiert nach Name."""
    ent_reg, dev_reg, area_reg = er.async_get(hass), dr.async_get(hass), ar.async_get(hass)
    out = []
    for st in hass.states.async_all(AUTOMATION):
        entry = ent_reg.async_get(st.entity_id)
        area_id = entry.area_id if entry else None
        if entry and not area_id and entry.device_id and (dev := dev_reg.async_get(entry.device_id)):
            area_id = dev.area_id
        area = area_reg.async_get_area(area_id) if area_id else None
        attrs, raw = st.attributes, _raw_config(hass, st.entity_id)
        out.append({
            "entity_id": st.entity_id,
            "name": attrs.get("friendly_name") or st.object_id,
            "state": st.state,
            "id": attrs.get("id"),  # fehlt bei Automationen aus YAML ohne id: dann nicht im Editor bearbeitbar
            "last_triggered": attrs.get("last_triggered"),
            "mode": attrs.get("mode"),
            "area": area.name if area else "",
            "area_id": area.id if area else "",
            "description": _description(raw),
            "times": _zeiten(raw),
        })
    return sorted(out, key=lambda a: str(a["name"]).casefold())


@callback
def async_register(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_automations)
    websocket_api.async_register_command(hass, ws_automation_set)
    websocket_api.async_register_command(hass, ws_gewohnheiten)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/automations"})
@callback
def ws_automations(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Liste für die Seite „Automationen“."""
    connection.send_result(msg["id"], {"automations": list_automations(hass)})


@websocket_api.require_admin
@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/automation_set",
    vol.Required("entity_id"): vol.All(str, vol.Match(r"^automation\.[a-z0-9_]+$")),
    vol.Required("enabled"): bool,
})
@websocket_api.async_response
async def ws_automation_set(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Automation aktivieren bzw. deaktivieren (wie der Schalter in Home Assistant)."""
    eid = msg["entity_id"]
    if hass.states.get(eid) is None:
        connection.send_error(msg["id"], "not_found", "Automation nicht gefunden")
        return
    await hass.services.async_call(
        AUTOMATION, "turn_on" if msg["enabled"] else "turn_off", {"entity_id": eid},
        blocking=True, context=connection.context(msg),
    )
    st = hass.states.get(eid)
    connection.send_result(msg["id"], {"entity_id": eid, "state": st.state if st else None})


@websocket_api.require_admin
@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/gewohnheiten",
    vol.Optional("erledigt"): str,       # Vorschlag abgelehnt oder angelegt
    vol.Optional("zuruecksetzen"): bool,  # ausgeblendete Vorschläge wieder zulassen
})
@callback
def ws_gewohnheiten(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Vorschläge für Automationen aus Gewohnheiten (gewohnheiten.py)."""
    monitor = hass.data.get(DOMAIN, {}).get("monitor")
    if monitor is None:
        connection.send_result(msg["id"], {"enabled": False, "items": [], "tage": 0, "weg": 0})
        return
    g = monitor.gewohnheiten
    if msg.get("zuruecksetzen"):
        g.zuruecksetzen()
    if (key := msg.get("erledigt")) and not g.erledigt(key):
        connection.send_error(msg["id"], "not_found", "Vorschlag nicht gefunden")
        return
    connection.send_result(msg["id"], g.status())
