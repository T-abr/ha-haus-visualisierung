"""Kameras: Anbindung an UniFi Protect (Kern-Integration) und die Integration „Protect Visualisierung“ (eigenes Repository).

- Erkennung über die Plattform `unifiprotect` und die festen Schlüssel der Entitäten (unique_id bzw. translation_key),
  also auch nach dem Umbenennen von Entitäts-IDs: je Kamera die Kamera-Entität (Kanal mit der kleinsten Nummer,
  ohne Paketkamera und „insecure“), der Schalter Privatsphäre-Modus und die Erkennungen (Person, Fahrzeug, Tier, Paket);
  dazu die Festplatten der Konsole. Dieselbe Erkennung der Kameras hat das Panel in `modules/kameras.js`.
- Warnregel „Kameras“ (ausgewertet über alerts.py): Kamera länger als OFFLINE_DELAY nicht erreichbar (Warnung);
  sind alle Kameras weg, eine einzige Meldung „Protect nicht erreichbar“; Festplatte der Konsole meldet ein Problem.
  Die Protect Visualisierung verschickt selbst keine Meldungen, es gibt also keine Doppelmeldungen.
- Hausmodus-Kopplung (Schalter `kameras.house_mode`, Kameras in `kameras.privacy`): Abwesend/Urlaub schaltet den
  Privatsphäre-Modus dieser Kameras aus (sie zeichnen auf), die Rückkehr nach Zuhause/Nacht schaltet ihn wieder ein.
- Zeitleiste (zeitleiste.py): Erkennungen als eigene Art „Kamera“, mit Sprung auf die Ereignisse der Kamera.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from homeassistant.core import HomeAssistant, State, callback
from homeassistant.helpers import entity_registry as er

_LOGGER = logging.getLogger(__name__)

PLATFORM = "unifiprotect"
PANEL = "protect"  # Panel der Protect Visualisierung
OFFLINE_DELAY = 5 * 60  # Sekunden; kurze Aussetzer (Neustart, Firmware-Update) melden nicht
AWAY_MODES = ("abwesend", "urlaub")
# Erkennungen (translation_key der Binärsensoren) → Text in der Zeitleiste
DETECT_KEYS = {"person_detected": "Person", "vehicle_detected": "Fahrzeug", "animal_detected": "Tier",
               "package_detected": "Paket"}
_CHANNEL = re.compile(r"_(\d+)$")


def protect_entities(hass: HomeAssistant) -> dict[str, Any]:
    """Entitäten von UniFi Protect: {"cameras": [...], "privacy": {Kamera: Schalter}, "detect": {Sensor: (Art, Kamera)},
    "disks": [...]}; leer ohne Integration. Kameras ohne aktivierte Kamera-Entität fehlen."""
    ent_reg = er.async_get(hass)
    cams: dict[str, tuple[int, str]] = {}  # Gerät → (Kanal, Kamera-Entität)
    privacy: dict[str, str] = {}           # Gerät → Schalter
    detect: dict[str, tuple[str, str]] = {}  # Sensor → (Art, Gerät)
    disks: list[str] = []
    for e in ent_reg.entities.values():
        if e.platform != PLATFORM or e.disabled_by:
            continue
        dev = e.device_id or ""
        uid = str(e.unique_id or "")
        if e.domain == "camera":
            m = _CHANNEL.search(uid)
            ch = int(m.group(1)) if m else 9
            if uid.endswith("_insecure") or ch >= 3:  # Kanal 3 = Paketkamera
                continue
            if dev not in cams or ch < cams[dev][0]:
                cams[dev] = (ch, e.entity_id)
        elif e.domain == "switch" and e.translation_key == "privacy_mode":
            privacy[dev] = e.entity_id
        elif e.domain == "binary_sensor" and e.translation_key in DETECT_KEYS:
            detect[e.entity_id] = (DETECT_KEYS[e.translation_key], dev)
        elif e.domain == "binary_sensor" and "_disk_health" in uid:
            disks.append(e.entity_id)
    cam_of = {dev: eid for dev, (_ch, eid) in cams.items()}
    return {
        "cameras": sorted(cam_of.values()),
        "privacy": {cam_of[d]: s for d, s in privacy.items() if d in cam_of},
        "detect": {s: (kind, cam_of.get(d, "")) for s, (kind, d) in detect.items()},
        "disks": sorted(disks),
    }


def cam_alerts(get, ents: dict[str, Any], now: float, name) -> list[tuple]:
    """Meldungen (key, level, title, detail, icon, eid, fmt) für alerts.py; `name(eid)` liefert den Anzeigenamen."""
    out: list[tuple] = []
    cams = ents.get("cameras") or []
    states = {e: get(e) for e in cams}
    down = [e for e, st in states.items() if st is not None and st.state == "unavailable"]
    long = [e for e in down if now - states[e].last_changed.timestamp() >= OFFLINE_DELAY]
    if len(cams) >= 2 and len(down) == len(cams):
        if long:  # Konsole oder Netz weg: eine Meldung statt einer je Kamera
            first = min(long, key=lambda e: states[e].last_changed)
            out.append(("kameras:alle", "warn", "Protect nicht erreichbar", "Alle Kameras offline – Konsole oder Netzwerk prüfen",
                        "mdi:cctv-off", first, "since"))
    else:
        out.extend((f"kameras:{e}", "warn", f"Kamera offline · {name(e)}", "", "mdi:cctv-off", e, "since") for e in long)
    for d in ents.get("disks") or []:
        st = get(d)
        if st is not None and st.state == "on":
            out.append((f"kameras:{d}", "warn", "Protect · Festplatte meldet Fehler", name(d), "mdi:harddisk-remove", d, "since"))
    return out


def cam_watch(ents: dict[str, Any]) -> set[str]:
    """Entitäten, deren Änderung die Warnregel neu auswertet."""
    return set(ents.get("cameras") or []) | set(ents.get("disks") or [])


@callback
def apply_house_mode(hass: HomeAssistant, layout: dict, mode: str, old: str) -> list[tuple[str, str]]:
    """Hausmodus gewechselt: Privatsphäre-Modus der gewählten Kameras nachziehen. Gibt (Schalter, Dienst) zurück (für Tests)."""
    cfg = layout.get("kameras") or {}
    if not cfg.get("house_mode") or not cfg.get("privacy"):
        return []
    if mode in AWAY_MODES and old not in AWAY_MODES:
        want, service = "off", "turn_off"
    elif mode not in AWAY_MODES and old in AWAY_MODES:
        want, service = "on", "turn_on"
    else:
        return []
    switches = protect_entities(hass)["privacy"]
    done: list[tuple[str, str]] = []
    for cam in cfg["privacy"]:
        sw = switches.get(cam)
        st: State | None = hass.states.get(sw) if sw else None
        if st is None or st.state in ("unavailable", "unknown", want):
            continue
        done.append((sw, service))
    if done:
        _LOGGER.debug("Hausmodus %s → Privatsphäre-Modus %s: %s", mode, want, [s for s, _ in done])
        hass.async_create_task(hass.services.async_call("switch", service, {"entity_id": [s for s, _ in done]}))
    return done
