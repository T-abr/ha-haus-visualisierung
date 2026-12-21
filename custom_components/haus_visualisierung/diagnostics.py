"""Diagnose für Fehlerberichte (Home Assistant → Geräte & Dienste → Haus Visualisierung → „Diagnose herunterladen“).

Enthält, was beim Nachvollziehen eines Fehlers hilft: Version von Backend und ausgeliefertem Frontend, Einstellungen
der Integration und das Layout, Wanddisplays samt Firmware, verbundene Geräte (Browser) und den Stand der Meldungen.
Geheimes fällt heraus (`async_redact_data`): PIN (nur Prüfsumme gespeichert, trotzdem nicht weitergeben), Code der
Alarmanlage, Link des iCloud-Albums, Benutzernamen der Geräte. Entitäten-IDs bleiben, ohne sie lässt sich nichts prüfen.
Das Protokoll der Meldungen nur gekürzt (Zeit, Art, Regel, Stufe), keine Texte.
"""

from __future__ import annotations

import time
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN, VERSION
from .display_setup import list_devices

# Schlüssel, deren Werte in der Diagnose durch „**REDACTED**“ ersetzt werden (auf jeder Ebene)
TO_REDACT = {"pin", "code", "photos", "user", "token", "password", "api_key", "ziel", "gkey"}  # ziel/gkey: Verkehr (Adressen, Google-Schlüssel)
LOG_MAX = 50      # letzte Einträge des Meldungs-Protokolls


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    """Diagnose der (einzigen) Konfiguration."""
    data: dict[str, Any] = hass.data.get(DOMAIN, {})
    return async_redact_data({
        "version": _version(data),
        "options": dict(data.get("options") or {}),
        "layout": data["store"].data if data.get("store") else None,
        "meldungen": _meldungen(data),
        "displays": _displays(hass, data),
        "geraete": _geraete(data),
        "sonstiges": _sonstiges(data),
    }, TO_REDACT)


def _version(data: dict) -> dict:
    tausch = data.get("tausch")
    return {
        "backend": VERSION,
        # nach einem reinen Frontend-Update ohne Neustart weicht die ausgelieferte Version ab
        "frontend": getattr(tausch, "version", None),
        "neustart_noetig": bool(getattr(tausch, "neustart_noetig", False)),
    }


def _meldungen(data: dict) -> dict | None:
    monitor = data.get("monitor")
    if not monitor:
        return None
    book = monitor.book
    snap = book.snapshot()
    return {
        "aktiv": [{k: a.get(k) for k in ("key", "title", "level", "since", "status")} for a in book.alarms.values()],
        "heute": snap.get("today"),
        "hausmodus": snap.get("mode"),
        "protokoll": [{k: e.get(k) for k in ("ts", "type", "key", "level")} for e in book.log[-LOG_MAX:]],
    }


def _displays(hass: HomeAssistant, data: dict) -> dict:
    fw, nsp = data.get("firmware_store"), data.get("firmware_store_nspanel")
    hub = data.get("displays")
    return {
        "firmware": fw.status() if fw else None,
        "firmware_nspanel": nsp.status() if nsp else None,
        "geraete": list_devices(hass),
        # je Display: Anzahl Bereiche des letzten Push (zeigt, ob überhaupt Daten fließen)
        "inhalte": {dev: len(items) for dev, items in (getattr(hub, "_sent", None) or {}).items()},
        "hallo": sorted(getattr(hub, "hello", None) or {}),
    }


def _geraete(data: dict) -> list[dict] | None:
    clients = data.get("clients")
    if not clients:
        return None
    now = time.time()
    out = []
    for c in clients.listing():
        c["zuletzt_vor_s"] = round(now - c["last"]) if c.get("last") else None
        out.append(c)
    return out


def _sonstiges(data: dict) -> dict:
    backups = data.get("backups")
    book = data.get("maintenance")
    return {
        "sicherungen": len(getattr(backups, "items", None) or []) if backups else None,
        "wartung_erledigt": len(getattr(book, "data", None) or {}) if book else None,
    }
