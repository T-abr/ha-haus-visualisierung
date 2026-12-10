"""Kameras: Anbindung an UniFi Protect (Kern-Integration) und die Integration „Protect Visualisierung“ (eigenes Repository),
ohne Protect an beliebige Kameras (`cam_entities`).

- Erkennung über die Plattform `unifiprotect` und die festen Schlüssel der Entitäten (unique_id bzw. translation_key),
  also auch nach dem Umbenennen von Entitäts-IDs: je Kamera die Kamera-Entität (Kanal mit der kleinsten Nummer,
  ohne Paketkamera und „insecure“), der Schalter Privatsphäre-Modus und die Erkennungen (Person, Fahrzeug, Tier, Paket);
  dazu die Festplatten der Konsole. Dieselbe Erkennung der Kameras hat das Panel in `modules/kameras.js`.
- Warnregel „Kameras“ (ausgewertet über alerts.py): Kamera länger als OFFLINE_DELAY nicht erreichbar (Warnung);
  sind alle Kameras weg, eine einzige Meldung „Protect nicht erreichbar“; Festplatte der Konsole meldet ein Problem.
  Die Protect Visualisierung verschickt selbst keine Meldungen, es gibt also keine Doppelmeldungen.
- Hausmodus-Kopplung (Schalter `kameras.house_mode`, Kameras in `kameras.privacy`, ohne Protect Schalter aus `cam_entities`): Abwesend/Urlaub schaltet den
  Privatsphäre-Modus dieser Kameras aus (sie zeichnen auf), die Rückkehr nach Zuhause/Nacht schaltet ihn wieder ein.
- Zeitleiste (zeitleiste.py): Erkennungen als eigene Art „Kamera“, mit Sprung auf die Ereignisse der Kamera.
- Ohne Protect (`generic_entities`): jede Kamera (camera.*) in einem sichtbaren Raum wie auf der Seite Sicherheit, je Gerät
  eine (die kürzeste Entität);
  offline = „nicht verfügbar“; Privatsphäre-Schalter je Kamera aus `kameras.switches`, sonst automatisch ein Schalter
  am selben Gerät mit „privacy“/„privat“ im Namen (an = Privatsphäre); Erkennungen = Bewegungs-/Präsenzmelder am Gerät
  der Kamera (Art „Bewegung“). Festplatten, Person/Tier/Paket und die Sprünge gibt es nur mit Protect.
  Ist Protect da, gilt nur Protect (wie bisher).
"""

from __future__ import annotations

import logging
import re
from typing import Any

from homeassistant.core import HomeAssistant, State, callback
from homeassistant.helpers import device_registry as dr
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
_PRIVACY = re.compile(r"privac|privat", re.I)
MOTION_DC = ("motion", "occupancy", "presence", "moving")


def cam_entities(hass: HomeAssistant, layout: dict) -> dict[str, Any]:
    """Kameras für Warnregel, Hausmodus, Zeitleiste und Displays: mit UniFi Protect wie protect_entities, sonst
    generic_entities. Schlüssel wie protect_entities, dazu "protect" (bool)."""
    P = protect_entities(hass)
    if P["cameras"]:
        return {**P, "protect": True}
    return generic_entities(hass, layout)


def generic_entities(hass: HomeAssistant, layout: dict) -> dict[str, Any]:
    """Kameras ohne Protect: camera.* in sichtbaren Räumen (ohne ausgeblendete), Schalter und Bewegungsmelder am Gerät."""
    ent_reg, dev_reg = er.async_get(hass), dr.async_get(hass)
    hidden_areas = set(layout.get("hidden_areas") or [])
    hide_labels = set(layout.get("hide_labels") or [])
    hidden = set(layout.get("hidden_entities") or [])
    cams: list[str] = []         # Kameras ohne Gerät
    cam_of: dict[str, str] = {}  # Gerät → Kamera (die kürzeste Entität, meist der Hauptstrom vor „_sub“/„_paket“)
    for st in hass.states.async_all("camera"):
        e = ent_reg.async_get(st.entity_id)
        if e is None or e.disabled_by or e.hidden_by or e.entity_category or e.entity_id in hidden:
            continue
        if e.labels and set(e.labels) & hide_labels:
            continue
        area = e.area_id
        if not area and e.device_id and (dev := dev_reg.async_get(e.device_id)):
            area = dev.area_id
        if not area or area in hidden_areas:
            continue
        if not e.device_id:
            cams.append(e.entity_id)
        elif (cur := cam_of.get(e.device_id)) is None or (len(e.entity_id), e.entity_id) < (len(cur), cur):
            cam_of[e.device_id] = e.entity_id
    cams = sorted(cams + list(cam_of.values()))
    privacy: dict[str, str] = {}
    detect: dict[str, tuple[str, str]] = {}
    for e in ent_reg.entities.values():
        if e.disabled_by or not e.device_id or e.device_id not in cam_of:
            continue
        cam = cam_of[e.device_id]
        if e.domain == "switch" and (_PRIVACY.search(e.entity_id) or _PRIVACY.search(str(e.translation_key or ""))):
            if cam not in privacy or e.entity_id < privacy[cam]:
                privacy[cam] = e.entity_id
        elif e.domain == "binary_sensor":
            st = hass.states.get(e.entity_id)
            dc = (st.attributes.get("device_class") if st else None) or e.device_class or e.original_device_class
            if dc in MOTION_DC:
                detect[e.entity_id] = ("Bewegung", cam)
    chosen = ((layout.get("kameras") or {}).get("switches") or {})
    for cam, sw in chosen.items():
        if cam in cams and isinstance(sw, str) and sw.startswith("switch."):
            privacy[cam] = sw
    return {"cameras": cams, "privacy": privacy, "detect": detect, "disks": [], "protect": False}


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
            if ents.get("protect", True):
                out.append(("kameras:alle", "warn", "Protect nicht erreichbar", "Alle Kameras offline – Konsole oder Netzwerk prüfen",
                            "mdi:cctv-off", first, "since"))
            else:
                out.append(("kameras:alle", "warn", "Kameras nicht erreichbar", "Alle Kameras offline – Netzwerk oder Rekorder prüfen",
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
    switches = cam_entities(hass, layout)["privacy"]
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
