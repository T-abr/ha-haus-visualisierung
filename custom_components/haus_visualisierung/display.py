"""Wanddisplays (z. B. 4-Zoll-ESP32-S3 mit ESPHome): Inhalte fertig gerechnet als Entität je Display.

Das Display ist ein Client der Visualisierung: Seiten, Kacheln und Helligkeit stehen in den Einstellungen
(Reiter „Displays“, Schlüssel ``displays`` im Layout). Für jedes Display gibt es ``sensor.haus_display_<id>``;
die Attribute sind kurze JSON-Texte, die die Firmware nur noch anzeigt (Texte, Farben, Icons schon formatiert).
Tippen meldet das Display über den Dienst ``haus_visualisierung.display_tap``.

Ab Firmware 0.2 kennt das Gerät seine Kennung nicht mehr: Ein Display hat in den Einstellungen ein Gerät (``device``,
ESPHome-Name wie ``haus-display-a1b2c3``), und die Inhalte gehen per API-Aktion ``esphome.<gerät>_haus_daten``
ans Gerät (nur geänderte Bereiche; nach „hallo“ vom Gerät oder neuer Verbindung alles). Einrichten und Übernehmen
der Geräte: ``display_setup.py``.

Die Schnittstelle ist versioniert (``PROTOCOL``) und in ``DISPLAY_PROTOKOLL.md`` beschrieben; die Firmware liegt im
Repository ha-haus-display. Neue Felder dürfen hinzukommen, ohne die Version zu erhöhen; Umbenennen oder Entfernen
erhöht sie.
"""

from __future__ import annotations

import json
import logging
import re
import secrets
import time
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

from homeassistant.const import EVENT_SERVICE_REGISTERED, EVENT_STATE_CHANGED
from homeassistant.core import Event, HomeAssistant, ServiceCall, State, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .alerts import UNAV, is_on, num
from .const import DEFAULT_LAYOUT, DOMAIN
from .erkennung import WASTE_PLATFORMS, labelled, platform_of
from .kameras import protect_entities
from .klingel import find_bell, find_bell_camera, is_ring
from .lueftung import vent_entities
from .pin import KIND_TXT as PIN_TXT
from .pin import LOCK_S as PIN_LOCK_S
from .pin import Throttle, mode_kind, verify
from .pin import needs as pin_needs
from .wasser import is_flow, water_meters
from .zeitleiste import async_fetch, build_events, timeline_entities

_LOGGER = logging.getLogger(__name__)

PROTOCOL = 1
SERVICE_TAP = "display_tap"
SERVICE_DATA = "haus_daten"  # API-Aktion der Firmware (ab 0.2.0)
LOCKED_NOTE_S = 8            # so lange zeigt ein Display „Mit PIN geschützt“ nach einem gesperrten Tipp
PIN_ASK_S = 60               # so lange wartet ein Display-Tastenfeld auf die PIN (Firmware ab 0.7.0)
PIN_UNLOCK_S = 30            # nach richtiger PIN bleibt das Display so lange entsperrt (wie das Panel)
PIN_KEY_LEN = 8              # Länge des Einmalschlüssels = größte PIN-Länge
WAKE_S = 60                  # so lange bleibt ein Display nach Bewegung hell (Firmware ab 0.9.0); solange der Melder an ist, länger
POPUP_S = 300                # so lange bleibt ein Popup ohne „OK“ stehen (Firmware ab 0.9.0)
POPUP_MAX = 5                # höchstens so viele Popups warten je Display
DEVICE_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")

# Kacheln der Startseite (Schlüssel im Layout → Name in den Einstellungen)
TILES = {
    "pv_jetzt": "PV jetzt",
    "energie_heute": "Energie heute",
    "klima_mittel": "Raumklima Ø",
    "morgen": "Müll und Termine",
    "wetter": "Wetter",
    "meldungen": "Meldungen",
    "geraete": "Haushaltsgeräte",
    "strompreis": "Strompreis",
    "heizung": "Heizung",
    "lueftung": "Lüftung",
    "wasser": "Wasser heute",
    "kameras": "Kameras",
}
PAGES = ("start", "energie", "wetter", "klima", "haus", "termine")
DEFAULT_TILES = ["pv_jetzt", "energie_heute", "klima_mittel", "morgen"]

# Farben wie im Panel (stile.js)
C_WARM, C_COOL, C_OK, C_ALERT, C_HEAT, C_ACCENT, C_GRID, C_DIM = (
    "#ffc457", "#63c7ff", "#4fd18b", "#ff6b5b", "#ff8a3d", "#5aa0ff", "#b39cff", "#9aa3b2")
C_TEXT = "#eef2f8"
MODES = [("zuhause", "Zuhause", "home-account", C_OK), ("nacht", "Nacht", "weather-night", C_ACCENT),
         ("abwesend", "Abwesend", "home-export-outline", C_WARM), ("urlaub", "Urlaub", "airplane", C_GRID)]
MODE_INFO = {k: (n, i, f) for k, n, i, f in MODES}

W_COND = {
    "clear-night": ("Klar", "weather-night"), "cloudy": ("Bewölkt", "weather-cloudy"), "fog": ("Nebel", "weather-fog"),
    "hail": ("Hagel", "weather-hail"), "lightning": ("Gewitter", "weather-lightning"),
    "lightning-rainy": ("Gewitter", "weather-lightning-rainy"), "partlycloudy": ("Teils bewölkt", "weather-partly-cloudy"),
    "pouring": ("Starkregen", "weather-pouring"), "rainy": ("Regen", "weather-rainy"), "snowy": ("Schnee", "weather-snowy"),
    "snowy-rainy": ("Schneeregen", "weather-snowy-rainy"), "sunny": ("Sonnig", "weather-sunny"),
    "windy": ("Windig", "weather-windy"), "windy-variant": ("Windig", "weather-windy-variant"), "exceptional": ("Unwetter", "alert"),
}

# Müllabfuhr: wie termine.js
WASTE_RE = re.compile(r"abfall|m(ü|ue|u)ll|waste|tonne|abfuhr|wertstoff|entsorg|recycl|garbage|trash", re.IGNORECASE)
BINS = [
    (re.compile(r"gelb|wertstoff|verpackung|plastik|lvp|recycl", re.IGNORECASE), "#f2c230", "recycle"),
    (re.compile(r"papier|pappe|karton|blau|paper", re.IGNORECASE), "#4b8df8", "newspaper-variant-outline"),
    (re.compile(r"bio|braun|kompost|organic", re.IGNORECASE), "#a8703f", "leaf"),
    (re.compile(r"grün|gruen|garten|baum|laub", re.IGNORECASE), "#4cbf6b", "tree-outline"),
    (re.compile(r"glas|glass", re.IGNORECASE), "#3fae8f", "bottle-wine-outline"),
    (re.compile(r"sperr", re.IGNORECASE), "#e8893a", "sofa-outline"),
    (re.compile(r"schadstoff|problem|sonder", re.IGNORECASE), "#e5534b", "biohazard"),
    (re.compile(r"rest|grau|schwarz|haus|general", re.IGNORECASE), C_DIM, "trash-can-outline"),
]
WEEKDAY = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]

# Gute Nacht: wie gutenacht.js
HOT_RE = re.compile(r"herd|kochfeld|backofen|\bofen\b|bügeleisen|buegeleisen|glätteisen|wasserkocher|kaffeemaschine|"
                    r"heizlüfter|stove|oven|\biron\b|kettle", re.IGNORECASE)
GN_TITLE = {"garage": "Garage & Tore", "contact": "Fenster & Türen", "lock": "Schlösser", "device": "Geräte",
            "light": "Licht", "media": "Medien"}
GN_MAX = 8
BAT_RE = re.compile(r"(akku|batter|battery|hausspeicher|stromspeicher)", re.IGNORECASE)
# Reine Lade-/Entladesensoren (immer >= 0) ausschließen, sonst fehlt eine Flussrichtung
BAT_NOT = re.compile(r"(pv|solar|grid|netz|soc|wallbox|evcc|lade|charg)", re.IGNORECASE)

WEATHER_TTL = 30 * 60
CAL_TTL = 15 * 60
BELL_IMG = (432, 243)  # Kamerabild im Overlay (16:9); die Firmware passt es mit gleichem Seitenverhältnis ein
BELL_AFTER_DOOR = 15   # Sekunden, die das Overlay nach „Tür öffnen“ noch offen bleibt
WATER_TTL = 10 * 60     # Wasser heute aus der Langzeitstatistik höchstens so oft neu holen
DETECT_POPUP = {"Person": "Person", "Paket": "Paket"}  # Erkennungen der Klingelkamera, die als Popup kommen
TERMINE_ROWS = 8        # Zeilen der Seite „Termine“ (Firmware ab 0.10.0)
# Farben der Kalender ohne eigene Einstellung (wie PALETTE in modules/kalender.js)
CAL_PALETTE = ("#5aa0ff", "#f06292", "#4cbf6b", "#ffb74d", "#ba68c8", "#4dd0e1", "#e57373", "#aed581")
# Solarthermie (eigene Integration, Panel /solarthermie): Statustexte wie modules/heizung.js
ST_PLATFORM = "solarthermie"
ST_STATUS = {"no_data": "Keine Daten", "overtemperature": "Übertemperatur", "charging": "Lädt", "tank_full": "Speicher voll",
             "pump_starting": "Pumpe startet", "pump_stalled": "Pumpe steht", "heating_up": "Heizt auf", "idle": "Ruhe"}
LV_MODES = {"aus": "Aus", "abwesend": "Abwesend", "normal": "Normal", "intensiv": "Intensiv", "stosslueften": "Stoßlüften",
            "manuell": "Manuell"}
# Seite „Wetter“ (Firmware ab 0.11.0): Stundenverlauf aus weather.get_forecasts und der Solarprognose des Energie-Dashboards
WX_HOURS = 12           # Stunden je Kurve
HOURLY_TTL = 15 * 60    # stündliche Vorhersage höchstens so oft neu holen
PV_TTL = 30 * 60        # Solarprognose höchstens so oft neu holen
PV_MIN_W = 500          # Maßstab der PV-Säulen mindestens so hoch (sonst sähen 50 W wie Volllast aus)
RAIN_MIN_MM = 1.0       # Maßstab der Regensäulen mindestens so hoch
# „Was war los?“ auf der Seite Haus (Firmware ab 0.11.0): letzte Ereignisse der Zeitleiste (zeitleiste.py)
LOS_MAX = 4
LOS_TTL = 5 * 60        # spätestens so oft neu abfragen (Recorder)
LOS_DELAY = 15          # Sekunden nach Tür, Klingel, Erkennung oder Alarm: dann steht es im Recorder bzw. Protokoll
LOS_KINDS = ("tuer", "schloss", "kamera")   # Bewegung gehört nicht dazu (zu viele Zeilen)
LOS_TYPES = ("klingel", "tuer", "kamera", "alarm")
SENSOR_DELAY = 10     # Sekunden: Messwert-Änderungen gebündelt schicken (Display-Last, siehe CHANGELOG 1.18.1)


# ---------- Formatierung (deutsch) ----------
def de(v: float, digits: int = 1) -> str:
    txt = f"{v:,.{digits}f}"
    if txt.startswith("-") and not txt.strip("-0.,"):  # -0,2 auf 0 Stellen ist „0“, nicht „-0“
        txt = txt[1:]
    return txt.replace(",", " ").replace(".", ",").replace(" ", ".")


def kw(w: float | None) -> str:
    if w is None:
        return "–"
    return f"{de(w / 1000, 1)} kW" if abs(w) >= 1000 else f"{de(w, 0)} W"


def pct(v: float | None) -> str:
    return "–" if v is None else f"{round(v * 100)} %"


def power_w(st: State | None) -> float | None:
    v = num(st)
    if v is None or st is None:
        return None
    unit = st.attributes.get("unit_of_measurement") or "W"
    return v * 1000 if unit == "kW" else v * 1_000_000 if unit == "MW" else v


def bin_of(title: str) -> tuple[str, str]:
    for rx, color, ic in BINS:
        if rx.search(title):
            return color, ic
    return C_DIM, "trash-can-outline"


def slug(value: Any) -> str:
    s = str(value or "").lower().translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}))
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")[:20]


def st_entities(hass: HomeAssistant) -> dict[str, str]:
    """Entitäten der Integration „Solarthermie“ je Schlüssel (translation_key), erste Anlage; wie stEntities in heizung.js."""
    by: dict[str, dict[str, str]] = {}
    for e in er.async_get(hass).entities.values():
        if e.platform == ST_PLATFORM and e.translation_key and not e.disabled_by:
            by.setdefault(e.device_id or e.config_entry_id or "", {})[e.translation_key] = e.entity_id
    return by[min(by)] if by else {}


def device_service(device: str) -> str:
    """Name des ESPHome-Dienstes, über den das Gerät seine Inhalte bekommt (wie ESPHome ihn bildet)."""
    return f"{device.replace('-', '_')}_{SERVICE_DATA}"


TOGGLE_DOMAINS = ("light", "switch", "fan", "input_boolean", "cover", "siren", "humidifier", "media_player", "climate")
PRESS = {"button": ("button", "press"), "input_button": ("input_button", "press"),
         "scene": ("scene", "turn_on"), "script": ("script", "turn_on")}


def rc(text: Any, color: str) -> str:
    """Farbiger Abschnitt für Texte mit LVGL-Recolor („#rrggbb Text#“, Felder sr/vr ab Firmware 0.4.0)."""
    return f"#{color[1:]} {str(text).replace('#', '')}#"


def tap_service(eid: str, st: State | None) -> tuple[str, str] | None:
    """Dienst für einen Tipp auf eine entity:-Kachel (None = nur anzeigen)."""
    domain = eid.split(".", 1)[0]
    if domain == "lock":
        return ("lock", "lock" if st and st.state != "locked" else "unlock")
    if domain in PRESS:
        return PRESS[domain]
    if domain in TOGGLE_DOMAINS:
        return ("homeassistant", "toggle")
    return None


# Symbole, die die Firmware kennt (tools/icons.txt im Repository ha-haus-display); andere zeigt sie als „?“
def stell_info(st: State | None) -> tuple[int, str] | None:
    """Stellbar per langem Tippen am Display? (Wert 0–100, "hell" für dimmbares Licht bzw. "pos" für Rollos mit Position)."""
    if st is None or st.state in UNAV:
        return None
    if st.domain == "light":
        modes = st.attributes.get("supported_color_modes") or []
        if not any(m != "onoff" for m in modes) and st.attributes.get("brightness") is None:
            return None
        b = st.attributes.get("brightness")
        return (round(b / 255 * 100) if st.state == "on" and isinstance(b, (int, float)) else 0), "hell"
    if st.domain == "cover" and int(st.attributes.get("supported_features") or 0) & 4:  # SET_POSITION
        pos = st.attributes.get("current_position")
        return (int(pos) if isinstance(pos, (int, float)) else (0 if st.state == "closed" else 100)), "pos"
    return None


DISPLAY_ICONS = frozenset({
    "air-conditioner", "airplane", "alarm-light", "alert", "alert-circle", "arrow-left", "battery", "battery-70",
    "bed", "bell", "bell-alert", "biohazard", "blinds", "bottle-wine-outline", "calendar", "calendar-clock", "car",
    "cctv", "ceiling-light", "chart-donut", "check", "check-circle-outline", "circle-outline", "close", "coffee",
    "currency-eur", "desk-lamp", "door", "door-closed", "door-open", "doorbell-video", "eye", "fan", "fan-off", "fire",
    "flash", "floor-lamp", "flower", "garage", "garage-open-variant", "gate", "gauge", "gesture-tap-button", "heat-pump",
    "help-circle-outline", "home", "home-account", "home-export-outline", "home-lightning-bolt", "home-thermometer",
    "home-variant", "lamp", "lan-disconnect", "leaf", "led-strip-variant", "lightbulb", "lightbulb-group", "lightbulb-on",
    "lightbulb-outline", "lightning-bolt", "lock", "lock-alert", "lock-open", "lock-open-variant", "motion-sensor",
    "music", "newspaper-variant-outline", "palette", "pool", "power", "power-plug", "power-plug-outline",
    "power-socket-eu", "radiator", "recycle", "robot-vacuum", "script-text", "shield-check", "shield-home",
    "shield-lock", "shower", "silverware-fork-knife", "snowflake", "sofa", "sofa-outline", "solar-power-variant",
    "speaker", "speaker-play", "sprinkler", "star", "string-lights", "television", "thermometer", "thermostat",
    "toggle-switch", "toggle-switch-off-outline", "transmission-tower", "trash-can-outline", "tree-outline",
    "update", "view-dashboard", "washing-machine", "water", "water-percent", "weather-cloudy", "weather-fog",
    "weather-hail", "weather-lightning", "weather-lightning-rainy", "weather-night", "weather-partly-cloudy",
    "weather-pouring", "weather-rainy", "weather-snowy", "weather-snowy-rainy", "weather-sunny", "weather-windy",
    "weather-windy-variant", "window-closed", "window-open-variant", "window-shutter", "window-shutter-open",
})
DOMAIN_ICON = {"light": "lightbulb", "switch": "toggle-switch", "fan": "fan", "cover": "window-shutter", "lock": "lock",
               "climate": "thermostat", "media_player": "television", "scene": "palette", "script": "script-text",
               "button": "gesture-tap-button", "input_button": "gesture-tap-button", "input_boolean": "toggle-switch",
               "binary_sensor": "eye", "sensor": "gauge", "siren": "bell", "humidifier": "water-percent"}
CUSTOM_PAGES, CUSTOM_TILES = 3, 6
AREA_RE = re.compile(r"^[a-z0-9_]{1,64}$")
ENTITY_RE = re.compile(r"^[a-z_]+\.[a-z0-9_]+$")


def display_icon(want: Any, eid: str, st: State | None) -> str:
    """Symbol für das Display: gewünschtes bzw. das der Entität, sonst passend zur Domäne (nur DISPLAY_ICONS)."""
    for cand in (want, st.attributes.get("icon") if st else None):
        name = str(cand or "").removeprefix("mdi:")
        if name in DISPLAY_ICONS:
            return name
    domain = eid.split(".", 1)[0]
    if domain == "light" and st is not None and is_on(st):
        return "lightbulb-on"
    if domain == "lock" and st is not None and st.state == "unlocked":
        return "lock-open"
    return DOMAIN_ICON.get(domain, "circle-outline")


def sanitize_custom(raw: Any) -> list[dict]:
    """Eigene Seiten eines Displays: bis zu drei, je bis zu sechs Entitäten mit eigenem Namen und Symbol."""
    out = []
    for pg in raw[:20] if isinstance(raw, list) else []:
        if not isinstance(pg, dict) or len(out) >= CUSTOM_PAGES:
            continue
        tiles = []
        for t in pg.get("tiles", [])[:30] if isinstance(pg.get("tiles"), list) else []:
            if len(tiles) < CUSTOM_TILES and isinstance(t, dict) and isinstance(t.get("entity"), str) and ENTITY_RE.match(t["entity"]):
                ic = str(t.get("icon") or "").removeprefix("mdi:")
                tiles.append({"entity": t["entity"], "name": str(t.get("name") or "")[:30],
                              "icon": ic if ic in DISPLAY_ICONS else ""})
        ic = str(pg.get("icon") or "").removeprefix("mdi:")
        out.append({"name": str(pg.get("name") or f"Seite {len(out) + 1}")[:20].strip(),
                    "icon": ic if ic in DISPLAY_ICONS else "view-dashboard", "tiles": tiles})
    return out


def sanitize_displays(raw: Any) -> list[dict]:
    """Einstellungen je Display prüfen (für store.sanitize)."""
    out, ids, devices = [], set(), set()
    for d in raw[:20] if isinstance(raw, list) else []:
        if not isinstance(d, dict) or len(out) >= 6:
            continue
        did = slug(d.get("id") or d.get("name")) or "display"
        base, n = did, 2
        while did in ids:
            did, n = f"{base}_{n}", n + 1
        ids.add(did)
        pages = [p for p in d.get("pages", []) if p in PAGES] if isinstance(d.get("pages"), list) else []
        pages = list(dict.fromkeys(["start", *pages]))
        tiles = []
        for t in d.get("tiles", []) if isinstance(d.get("tiles"), list) else []:
            if t in TILES or (isinstance(t, str) and re.match(r"^entity:[a-z_]+\.[a-z0-9_]+$", t)):
                tiles.append(t)
        tiles = (tiles or list(DEFAULT_TILES))[:4]

        dev = d.get("device") if isinstance(d.get("device"), str) and DEVICE_RE.match(d.get("device")) else ""
        if dev in devices:
            dev = ""
        if dev:
            devices.add(dev)

        def _int(key: str, lo: int, hi: int, default: int) -> int:
            v = d.get(key)
            return int(min(max(v, lo), hi)) if isinstance(v, (int, float)) and not isinstance(v, bool) else default

        out.append({
            "id": did,
            "name": str(d.get("name") or did)[:40],
            "pages": pages,
            "tiles": tiles,
            "hint": d.get("hint", True) is not False,
            "bright_day": _int("bright_day", 10, 100, 80),
            "bright_night": _int("bright_night", 0, 100, 10),
            "wake": d.get("wake", True) is not False,
            "device": dev,
            "custom": sanitize_custom(d.get("custom")),
            "saver": d.get("saver") is True,
            "saver_min": _int("saver_min", 1, 120, 5),
            "saver_bright": _int("saver_bright", 0, 100, 20),
            "bell": d.get("bell", True) is not False,
            "alarm": d.get("alarm", True) is not False,
            # Raumbezug: Seite mit Klima, Licht und Rollos dieses Bereichs (belegt die erste eigene Seite)
            "area": d["area"] if isinstance(d.get("area"), str) and AREA_RE.match(d["area"]) else "",
            # Wecken über Bewegungsmelder (Firmware ab 0.9.0)
            "motion": d["motion"] if isinstance(d.get("motion"), str) and ENTITY_RE.match(d["motion"]) else "",
            # Kurze Meldungen als Popup mit „OK“ (Firmware ab 0.9.0)
            "popup": d.get("popup", True) is not False,
        })
    return out


def _dumps(v: Any) -> str:
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"))


class DisplayHub:
    """Rechnet die Inhalte aller Displays und führt Tipps aus."""

    def __init__(self, hass: HomeAssistant, monitor) -> None:
        self.hass = hass
        self.monitor = monitor
        self._listeners: set[Callable[[], None]] = set()
        self._unsubs: list[Callable[[], None]] = []
        self._pending: Callable[[], None] | None = None
        self._pending_at = 0.0
        self._watched: set[str] = set()
        self.payloads: dict[str, dict[str, Any]] = {}
        self._weather: dict[str, Any] = {"at": 0.0, "eid": None, "days": []}
        self._cal: dict[str, Any] = {"at": 0.0, "events": []}
        self._fetching: set[str] = set()
        # Energie heute: selbst integriert (Wh seit Mitternacht), überlebt Neustarts
        self._day: dict[str, Any] = {"date": "", "pv": 0.0, "imp": 0.0, "exp": 0.0, "use": 0.0, "last": None}
        self._store: Store[dict] = Store(hass, 1, "haus_visualisierung.display")
        # Push an die Geräte: zuletzt geschickter Stand je Gerät und Bereich; „hallo“ je Gerät (für den Assistenten)
        self._sent: dict[str, dict[str, str]] = {}
        self.hello: dict[str, float] = {}
        # Klingel: läuft gerade (n zählt jedes Klingeln, bis = Zeitpunkt des Schließens)
        self.ring: dict[str, Any] | None = None
        self._ring_n = 0
        self._ring_timer: Callable[[], None] | None = None
        self._bell_eid: str | None = None
        # gesperrte Tipps (PIN): Display → (bis, Aktion) für den Hinweis
        self._locked: dict[str, tuple[float, str]] = {}
        # PIN-Tastenfeld am Display: offene Abfrage je Display, entsperrt bis, Fehlversuche je Display
        self._pin_ask: dict[str, dict[str, Any]] = {}
        self._pin_n = 0
        self._unlocked: dict[str, float] = {}
        self._pin_throttle = Throttle()
        # Wecken über Bewegungsmelder: je Display {"n": zählt jedes Wecken, "h": Helligkeit, "s": Sekunden}, solange der Melder an ist
        self._wake: dict[str, dict[str, int]] = {}
        self._wake_n = 0
        # Popups: bekannte Quellen (Meldungen, fertige Geräte), wartende Popups je Display
        self._popup_seen: set[str] | None = None
        self._popups: dict[str, list[dict[str, Any]]] = {}
        self._popup_n = 0
        # Wasser heute (Langzeitstatistik), Erkennungen von UniFi Protect (zuletzt und als Popup)
        self._water: dict[str, Any] = {"at": 0.0, "eid": None, "change": None}
        self._protect: dict[str, Any] = {"at": 0.0, "ents": {}}
        self._last_det: dict[str, Any] | None = None
        self._det_popups: dict[str, dict[str, Any]] = {}
        self._det_n = 0
        # Seite „Wetter“: stündliche Vorhersage und Solarprognose (Wh je Stunde, Schlüssel = Stundenbeginn als Unix-Zeit)
        self._hourly: dict[str, Any] = {"at": 0.0, "eid": None, "hours": []}
        self._pv: dict[str, Any] = {"at": 0.0, "wh": {}}
        # „Was war los?“: letzte Ereignisse, Entitäten, die eine neue Abfrage auslösen, nächste Abfrage fällig ab
        self._los: dict[str, Any] = {"at": 0.0, "due": 0.0, "events": [], "ents": set()}

    # ---------- Lebenszyklus ----------
    async def async_start(self) -> None:
        data = await self._store.async_load()
        if isinstance(data, dict) and data.get("date") == dt_util.now().date().isoformat():
            self._day.update({k: float(data.get(k) or 0) for k in ("pv", "imp", "exp", "use")}, date=data["date"])
        self._unsubs.append(self.hass.bus.async_listen(EVENT_STATE_CHANGED, self._on_state))
        self._unsubs.append(async_track_time_interval(self.hass, self._on_tick, timedelta(seconds=30)))
        self._unsubs.append(self.monitor.store.async_add_listener(lambda _l: self.schedule(0)))
        self._unsubs.append(self.monitor.book.async_add_listener(lambda _s: (self._los_soon(), self.schedule())))
        self._unsubs.append(self.monitor.appliances.async_add_listener(lambda: self.schedule()))
        self._unsubs.append(self.hass.bus.async_listen(EVENT_SERVICE_REGISTERED, self._on_service))
        self.update()

    @callback
    def async_stop(self) -> None:
        for u in self._unsubs:
            u()
        self._unsubs.clear()
        if self._pending:
            self._pending()
            self._pending = None
        if self._ring_timer:
            self._ring_timer()
            self._ring_timer = None
        self._store.async_delay_save(self._day_data, 0)

    @callback
    def async_add_listener(self, cb: Callable[[], None]) -> Callable[[], None]:
        self._listeners.add(cb)
        return lambda: self._listeners.discard(cb)

    @property
    def layout(self) -> dict:
        return self.monitor.layout

    @property
    def displays(self) -> list[dict]:
        return self.layout.get("displays", [])

    def _day_data(self) -> dict:
        return {k: self._day[k] for k in ("date", "pv", "imp", "exp", "use")}

    # ---------- Auslöser ----------
    @callback
    def _on_state(self, event: Event) -> None:
        if not self.displays:
            return
        eid = event.data.get("entity_id", "")
        if eid.startswith("sensor.haus_display_"):
            return
        if eid == self._bell_eid and is_ring(event.data.get("old_state"), event.data.get("new_state")):
            self.start_ring()
            return
        if eid.startswith("binary_sensor.") and eid in (self.protect().get("detect") or {}):
            self._detection(eid, event.data.get("old_state"), event.data.get("new_state"))
        if eid in self._los["ents"]:
            self._los_soon()
        if any(d.get("motion") == eid for d in self.displays):
            if is_on(event.data.get("new_state")) != is_on(event.data.get("old_state")):
                self._motion(eid, is_on(event.data.get("new_state")))
            return
        if eid in self._watched or eid.startswith(("weather.", "calendar.")):
            # Messwerte (Leistung, Temperatur …) ändern sich ständig: höchstens alle SENSOR_DELAY s schicken,
            # Schaltzustände (Licht, Rollo …) sofort, damit die Rückmeldung am Display flott bleibt
            self.schedule(SENSOR_DELAY if eid.startswith("sensor.") else 1.0)

    @callback
    def _on_service(self, event: Event) -> None:
        """Gerät neu verbunden bzw. übernommen: ESPHome meldet seinen Dienst an → alles neu schicken."""
        if event.data.get("domain") != "esphome" or not str(event.data.get("service", "")).endswith(f"_{SERVICE_DATA}"):
            return
        for d in self.displays:
            if d.get("device") and device_service(d["device"]) == event.data["service"]:
                self._sent.pop(d["device"], None)
                self.schedule(0.5)

    def _watch(self) -> set[str]:
        c = self.energy_cfg()
        ents = {v for v in (c or {}).values() if isinstance(v, str) and "." in v}
        ents |= set(self.monitor._all)
        ents |= {e for k, e in self.monitor._outdoor.items() if k == "temperature"}
        ents |= {e for d in self.displays for t in d["tiles"] if t.startswith("entity:") for e in [t[7:]]}
        ents |= {t["entity"] for d in self.displays for pg in self.pages(d) for t in pg["tiles"]}
        ents |= {t["sub"] for d in self.displays for pg in self.pages(d) for t in pg["tiles"] if t.get("sub")}
        keys = {k for d in self.displays for k in d["tiles"]}
        if "heizung" in keys:
            S = st_entities(self.hass)
            ents |= set(S.values())
            st = self.hass.states.get(S.get("status", ""))
            ents |= {e for e in ((st.attributes.get("anlage_entities") or {}).values() if st else []) if isinstance(e, str)}
            H = self.layout.get("heating") or {}
            ents |= {e for e in [*(H.get("tank") or []), H.get("curve"), H.get("flow")] if isinstance(e, str) and e}
        if "lueftung" in keys:
            ents |= set(vent_entities(self.hass).values())
        if "wasser" in keys:
            ents |= {e for e in (self.water_meter(), self.water_valve()) if e}
        if "kameras" in keys:
            P = self.protect()
            ents |= set(P.get("cameras") or []) | set((P.get("privacy") or {}).values())
        return ents

    @callback
    def _on_tick(self, _now: Any) -> None:
        self._integrate()
        # Melder meldet weiter Bewegung: neu wecken, damit das Display hell bleibt (ein Wecken hält WAKE_S)
        for d in self.displays:
            if d.get("motion") and is_on(self.hass.states.get(d["motion"])):
                self._wake_display(d)
        self.update()

    # ---------- Wecken über Bewegungsmelder (Backlog 26) ----------
    def _wake_display(self, d: dict) -> None:
        self._wake_n += 1
        # nachts die Nacht-Helligkeit (mindestens 10 %, sonst bliebe es dunkel), sonst die Tag-Helligkeit
        h = max(d["bright_night"], 10) if self._mode() == "nacht" else d["bright_day"]
        self._wake[d["id"]] = {"n": self._wake_n, "h": h, "s": WAKE_S}

    @callback
    def _motion(self, eid: str, on: bool) -> None:
        for d in self.displays:
            if d.get("motion") != eid:
                continue
            if on:
                self._wake_display(d)
            else:
                self._wake.pop(d["id"], None)
        self.schedule(0)

    def wecken(self, d: dict) -> dict | None:
        """Bereich `wecken`: solange der Bewegungsmelder an ist; ein neues `n` weckt das Display."""
        if not d.get("motion") or not is_on(self.hass.states.get(d["motion"])):
            self._wake.pop(d["id"], None)
            return None
        if d["id"] not in self._wake:
            self._wake_display(d)
        return self._wake[d["id"]]

    # ---------- Raumbezug (Backlog 28): Seite eines Bereichs als erste eigene Seite ----------
    def mode_entity(self) -> str | None:
        """Auswahl-Entität des Hausmodus (select.py), auch nach dem Umbenennen; None, wenn der Hausmodus aus ist."""
        if (self.layout.get("house_mode") or {}).get("enabled") is False:
            return None
        e = next((e for e in er.async_get(self.hass).entities.values()
                  if e.platform == DOMAIN and e.domain == "select" and str(e.unique_id).endswith("_hausmodus")), None)
        return e.entity_id if e else None

    def _mode_target(self) -> str:
        """Tipp auf die Hausmodus-Kachel: Zuhause ↔ Nacht; aus Abwesend/Urlaub zurück nach Zuhause."""
        return "nacht" if self._mode() == "zuhause" else "zuhause"

    def room_scenes(self, aid: str) -> list[str]:
        """Eigene Szenen (scene.haus_*) des Bereichs, in der Reihenfolge der Einstellungen."""
        reg = er.async_get(self.hass)
        order = list((self.layout.get("scenes") or {}))
        out = []
        for e in reg.entities.values():
            if e.platform != DOMAIN or e.domain != "scene" or e.area_id != aid:
                continue
            st = self.hass.states.get(e.entity_id)
            sid = st.attributes.get("haus_szene") if st else None
            if sid in order:
                out.append((order.index(sid), e.entity_id))
        return [e for _i, e in sorted(out)]

    def room_page(self, d: dict) -> dict | None:
        """Raumklima, Hausmodus, Szenen, Licht und Rollos des Bereichs, ohne Kacheln von Hand (höchstens sechs Kacheln)."""
        aid = d.get("area")
        r = next((r for r in self.monitor._rooms if r.area_id == aid), None) if aid else None
        if r is None:
            return None
        tiles: list[dict] = []
        if r.temp_id:  # Temperatur mit Feuchte darunter in einer Kachel
            tiles.append({"entity": r.temp_id, "name": "Raumklima", "icon": "thermometer", "sub": r.hum_id or ""})
        elif r.hum_id:
            tiles.append({"entity": r.hum_id, "name": "Feuchte", "icon": "water-percent"})
        if me := self.mode_entity():
            tiles.append({"entity": me, "name": "Hausmodus", "icon": ""})
        tiles += [{"entity": e, "name": "", "icon": ""} for e in self.room_scenes(aid)[:2]]
        lights, covers = r.groups.get("light", []), r.groups.get("cover", [])
        free = CUSTOM_TILES - len(tiles)
        nc = min(len(covers), free // 2)       # Rollos höchstens die Hälfte, wenn es genug Lichter gibt
        nl = min(len(lights), free - nc)
        nc = min(len(covers), free - nl)
        tiles += [{"entity": e, "name": "", "icon": ""} for e in lights[:nl] + covers[:nc]]
        area = ar.async_get(self.hass).async_get_area(aid)
        ic = str((area.icon if area else "") or "").removeprefix("mdi:")
        return {"name": r.name[:20], "icon": ic if ic in DISPLAY_ICONS else "home-variant", "tiles": tiles}

    def pages(self, d: dict) -> list[dict]:
        """Eigene Seiten am Gerät: zuerst die Raumseite (wenn eingestellt), dann die eigenen, zusammen höchstens drei."""
        rp = self.room_page(d)
        return ([rp] if rp else []) + list(d.get("custom", []))[:CUSTOM_PAGES - (1 if rp else 0)]

    # ---------- Popups (Backlog 27): kurze Meldungen mit „OK“ ----------
    def _popup_sources(self) -> dict[str, dict[str, Any]]:
        """Was als Popup erscheinen darf: neue Meldungen (Alarme nur ohne Vollbild) und fertige Haushaltsgeräte."""
        out: dict[str, dict[str, Any]] = {}
        for a in self._alerts():
            lvl = a.get("level")
            if a.get("status") != "neu" or lvl not in ("alarm", "warn", "info"):
                continue
            ic = str(a.get("icon") or "").removeprefix("mdi:")
            out[f"m:{a['key']}"] = {"lvl": lvl, "i": ic if ic in DISPLAY_ICONS else ("alarm-light" if lvl == "alarm" else "bell-alert"),
                                    "f": C_ALERT if lvl == "alarm" else C_WARM if lvl == "warn" else C_ACCENT,
                                    "t": str(a.get("title", "")), "s": str(a.get("detail") or "")}
        for r in self.monitor.appliances.snapshot():
            if r.get("state") == "fertig":
                ic = str(r.get("icon") or "").removeprefix("mdi:")
                out[f"g:{r['id']}"] = {"lvl": "geraet", "i": ic if ic in DISPLAY_ICONS else "check-circle-outline", "f": C_OK,
                                       "t": f"{r['name']} fertig", "s": ""}
        now = time.time()
        for k, p in list(self._det_popups.items()):
            if now - p["at"] >= POPUP_S:
                del self._det_popups[k]
            else:
                out[k] = p
        return out

    # ---------- UniFi Protect: Erkennungen (letzte für die Kachel, an der Klingel als Popup) ----------
    def protect(self) -> dict[str, Any]:
        """protect_entities, höchstens jede Minute neu aus der Registrierung."""
        if time.time() - self._protect["at"] > 60:
            self._protect = {"at": time.time(), "ents": protect_entities(self.hass)}
        return self._protect["ents"]

    def _cam_name(self, cam: str) -> str:
        st = self.hass.states.get(cam) if cam else None
        return str((st.name if st else "") or cam or "Kamera")

    @callback
    def _detection(self, eid: str, old: State | None, new: State | None) -> None:
        if not is_on(new) or is_on(old) or (old is not None and old.state in UNAV):
            return
        kind, cam = self.protect()["detect"][eid]
        self._last_det = {"kind": kind, "cam": cam, "at": time.time()}
        bell_cam = self.bell_camera() if any(d.get("popup", True) for d in self.displays) else None
        if kind in DETECT_POPUP and cam and cam == bell_cam:
            self._det_n += 1
            self._det_popups[f"k:{self._det_n}"] = {"lvl": "kamera", "i": "doorbell-video", "f": C_ACCENT, "at": time.time(),
                                                   "t": f"{DETECT_POPUP[kind]} an der Tür", "s": self._cam_name(cam)}
        self.schedule(0.5)

    def _update_popups(self) -> None:
        src = self._popup_sources()
        now = time.time()
        if self._popup_seen is None:  # nach dem Start: Bestehendes nicht als Popup zeigen
            self._popup_seen = set(src)
            return
        new = [k for k in src if k not in self._popup_seen]
        self._popup_seen = set(src)
        for d in self.displays:
            if not d.get("popup", True):
                self._popups.pop(d["id"], None)
                continue
            # erledigte (Meldung weg, Gerät quittiert) und zu alte Popups fallen weg
            q = [p for p in self._popups.get(d["id"], []) if p["key"] in src and now - p["at"] < POPUP_S]
            for k in new:
                if src[k]["lvl"] == "alarm" and d["alarm"]:
                    continue  # Alarme zeigt das Vollbild
                self._popup_n += 1
                q.append({"key": k, "at": now, "n": self._popup_n, **{x: src[k][x] for x in ("i", "f", "t", "s")}})
            self._popups[d["id"]] = q[-POPUP_MAX:]

    def popup(self, d: dict) -> dict | None:
        """Bereich `popup`: ältestes wartendes Popup; ein neues `n` zeigt es (und weckt außer nachts)."""
        q = self._popups.get(d["id"]) or []
        if not q:
            return None
        p = q[0]
        when = dt_util.as_local(dt_util.utc_from_timestamp(p["at"])).strftime("%H:%M")
        return {"n": p["n"], "i": p["i"], "f": p["f"], "t": p["t"], "s": " · ".join(x for x in (p["s"], when) if x),
                "mehr": len(q) - 1, "wecken": self._mode() != "nacht"}

    # ---------- Klingel (Einstellungen → Klingel, wie das Overlay im Panel) ----------
    def bell_entity(self) -> str | None:
        if not any(d.get("bell", True) and d.get("device") for d in self.displays):
            return None
        return find_bell(self.hass, self.layout.get("doorbell") or {})

    def bell_camera(self) -> str | None:
        """Kamera der Klingel; bei UniFi Protect die Kamera-Entität desselben Geräts, die protect_entities wählt
        (Hauptkanal, nicht Paketkamera oder „insecure“), damit Standbild und Erkennungen zur selben Kamera gehören."""
        cam = find_bell_camera(self.hass, self.layout.get("doorbell") or {}, self.bell_entity())
        cams = self.protect().get("cameras") or []
        if cam and cams and cam not in cams:
            reg = er.async_get(self.hass)
            dev = (e := reg.async_get(cam)) and e.device_id
            same = [c for c in cams if dev and (x := reg.async_get(c)) and x.device_id == dev]
            if same:
                return same[0]
        return cam

    @callback
    def start_ring(self, test: bool = False) -> None:
        cfg = self.layout.get("doorbell") or {}
        again = self.ring is not None
        self._ring_n += 1
        self.ring = {"n": self._ring_n, "again": again, "test": test, "at": dt_util.now().strftime("%H:%M"),
                     "cam": self.bell_camera(), "offen": False}
        self._ring_until(int(cfg.get("timeout") or 60))
        if not test:
            self._los_soon()
        self.update()

    def _ring_until(self, secs: int) -> None:
        if self._ring_timer:
            self._ring_timer()

        @callback
        def _end(_now: Any) -> None:
            self._ring_timer = None
            self.ring = None
            self.update()

        self.ring["bis"] = int(time.time()) + secs
        self._ring_timer = async_call_later(self.hass, secs, _end)

    def klingel(self) -> dict | None:
        """Klingel-Overlay: Titel, Kamera und Zeit, Adresse eines verkleinerten Kamerabilds, Türöffner ja/nein."""
        r = self.ring
        if not r:
            return None
        cfg = self.layout.get("doorbell") or {}
        cam = r["cam"]
        st = self.hass.states.get(cam) if cam else None
        bild = ""
        if st and st.attributes.get("access_token"):
            try:
                base = get_url(self.hass, allow_external=False, allow_cloud=False, prefer_external=False)
                bild = f"{base}/api/camera_proxy/{cam}?token={st.attributes['access_token']}&width={BELL_IMG[0]}&height={BELL_IMG[1]}"
            except NoURLAvailableError:
                pass
        name = (st.name if st else "") or "Haustür"
        titel = "Test: Es klingelt" if r["test"] else "Es klingelt erneut" if r["again"] else "Es klingelt"
        lock = cfg.get("lock") or ""
        return {"n": r["n"], "t": titel, "s": f"{name} · {r['at']}", "bild": bild,
                "tuer": bool(lock and self.hass.states.get(lock)), "offen": r["offen"], "bis": r["bis"]}

    async def _open_door(self) -> None:
        """Türöffner wie „Tür öffnen“ im Panel (panel-klingel.js _openDoor)."""
        cfg = self.layout.get("doorbell") or {}
        eid = cfg.get("lock") or ""
        st = self.hass.states.get(eid)
        if not st:
            return
        d = st.domain
        if d == "lock":
            await self.hass.services.async_call("lock", "open" if int(st.attributes.get("supported_features") or 0) & 1 else "unlock",
                                                {"entity_id": eid}, blocking=True)
        elif d in ("button", "input_button"):
            await self.hass.services.async_call(d, "press", {"entity_id": eid}, blocking=True)
        elif d in ("script", "scene"):
            await self.hass.services.async_call(d, "turn_on", {"entity_id": eid}, blocking=True)
        else:
            svc = d if d in ("switch", "input_boolean", "light") else "homeassistant"
            await self.hass.services.async_call(svc, "turn_on", {"entity_id": eid}, blocking=True)
            pulse = cfg.get("pulse", 2)
            if isinstance(pulse, (int, float)) and pulse > 0:
                async def _off(_now: Any) -> None:
                    await self.hass.services.async_call(svc, "turn_off", {"entity_id": eid}, blocking=False)
                async_call_later(self.hass, pulse, _off)

    @callback
    def schedule(self, delay: float = 1.0) -> None:
        """Ein Update vormerken; ein schon vorgemerktes späteres wird vorgezogen, ein früheres bleibt."""
        at = time.monotonic() + delay
        if self._pending:
            if at >= self._pending_at:
                return
            self._pending()

        @callback
        def _run(_now: Any) -> None:
            self._pending = None
            self.update()

        self._pending_at = at
        self._pending = async_call_later(self.hass, delay, _run)

    # ---------- Energie ----------
    def energy_cfg(self) -> dict | None:
        """Wie energyCfg im Panel: Kopfzeilen-Sensoren, Speicher-Leistung (eingestellt oder nach Namen)."""
        get, L = self.hass.states.get, self.layout
        H, E = L.get("header") or {}, L.get("energy") or {}
        if E.get("enabled") is False:
            return None
        S = lambda e: e if e and get(e) else ""
        pv, grid, house, soc = S(H.get("pv")), S(H.get("grid")), S(H.get("power")), S(H.get("battery"))
        bat = S(E.get("battery_power"))
        if not bat:
            for st in self.hass.states.async_all("sensor"):
                lbl = f"{st.entity_id} {st.attributes.get('friendly_name') or ''}"
                if (st.attributes.get("device_class") == "power" and st.entity_id not in (pv, grid, house)
                        and BAT_RE.search(lbl) and not BAT_NOT.search(lbl)):
                    bat = st.entity_id
                    break
        if not (pv or grid or house or bat):
            return None
        return {"pv": pv, "grid": grid, "house": house, "soc": soc, "bat": bat,
                "grid_inv": bool(E.get("grid_invert")), "bat_inv": bool(E.get("battery_invert"))}

    def energy_now(self) -> dict | None:
        c = self.energy_cfg()
        if c is None:
            return None
        get = self.hass.states.get
        W = lambda e: power_w(get(e)) if e else None
        pv, grid, bat, house = W(c["pv"]), W(c["grid"]), W(c["bat"]), W(c["house"])
        if grid is not None and c["grid_inv"]:
            grid = -grid
        if bat is not None and c["bat_inv"]:
            bat = -bat
        p = None if pv is None else max(0.0, pv)
        total = max(0.0, (p or 0) + grid - (bat or 0)) if grid is not None else house
        home = max(0.0, house) if house is not None else total
        imp = None if grid is None else max(0.0, grid)
        exp = None if grid is None else max(0.0, -grid)
        autark = (min(1.0, max(0.0, 1 - imp / total)) if total else 1.0 if total == 0 and imp is not None else None) if imp is not None else None
        own = min(1.0, max(0.0, 1 - exp / p)) if p is not None and p > 50 and exp is not None else None
        soc = num(get(c["soc"])) if c["soc"] else None
        return {"pv": p, "grid": grid, "bat": bat, "home": home, "total": total, "imp": imp, "exp": exp,
                "autark": autark, "own": own, "soc": soc}

    @callback
    def _integrate(self) -> None:
        """Wh seit Mitternacht aufsummieren (alle 30 s, höchstens 5 min Lücke)."""
        now, today = time.time(), dt_util.now().date().isoformat()
        if self._day["date"] != today:
            self._day.update(date=today, pv=0.0, imp=0.0, exp=0.0, use=0.0)
        F = self.energy_now()
        last, self._day["last"] = self._day["last"], now
        if F is None or last is None or now - last > 300:
            return
        h = (now - last) / 3600
        for key, val in (("pv", F["pv"]), ("imp", F["imp"]), ("exp", F["exp"]), ("use", F["total"])):
            if val is not None:
                self._day[key] += val * h
        self._store.async_delay_save(self._day_data, 300)

    def energy_day(self) -> dict:
        d = self._day
        autark = min(1.0, max(0.0, 1 - d["imp"] / d["use"])) if d["use"] > 0 else None
        own = min(1.0, max(0.0, 1 - d["exp"] / d["pv"])) if d["pv"] > 50 else None
        return {"pv": d["pv"], "use": d["use"], "autark": autark, "own": own}

    def price_ct(self) -> float | None:
        P = self.layout.get("price") or {}
        st = self.hass.states.get(P.get("sensor") or "")
        if P.get("use_sensor", True) and st is not None and (v := num(st)) is not None:
            unit = str(st.attributes.get("unit_of_measurement") or "").lower()
            f = 100 if unit.startswith(("eur", "€")) and "mwh" not in unit else 0.1 if "mwh" in unit else 1
            return v * f + float(P.get("surcharge_ct") or 0)
        return float(P.get("fixed_ct") or 0) or None

    # ---------- Wetter und Kalender (asynchron, zwischengespeichert) ----------
    def weather_eid(self) -> str | None:
        w = (self.layout.get("wallpanel") or {}).get("weather")
        if w and self.hass.states.get(w):
            return w
        return next(iter(sorted(self.hass.states.async_entity_ids("weather"))), None)

    def _fetch(self, key: str, coro_fn: Callable[[], Any]) -> None:
        if key in self._fetching:
            return
        self._fetching.add(key)

        async def _run() -> None:
            try:
                await coro_fn()
            except Exception as err:  # noqa: BLE001
                _LOGGER.debug("Display: %s nicht lesbar: %s", key, err)
            finally:
                self._fetching.discard(key)
                self.schedule(0)

        self.hass.async_create_task(_run())

    async def _load_weather(self, eid: str) -> None:
        res = await self.hass.services.async_call("weather", "get_forecasts", {"entity_id": eid, "type": "daily"},
                                                  blocking=True, return_response=True)
        days = ((res or {}).get(eid) or {}).get("forecast") or []
        self._weather = {"at": time.time(), "eid": eid, "days": days}

    def calendars(self) -> list[tuple[str, str]]:
        T = self.layout.get("termine") or {}
        if T.get("enabled") is False:
            return []
        out = []
        waste_lab = set(labelled(self.hass, "haus_muell", ("calendar",)))
        for eid in sorted(self.hass.states.async_entity_ids("calendar")):
            kind = (T.get("cals") or {}).get(eid)
            if kind == "-":
                continue
            if kind not in ("waste", "event"):
                st = self.hass.states.get(eid)
                kind = "waste" if eid in waste_lab or platform_of(self.hass, eid) in WASTE_PLATFORMS or WASTE_RE.search(
                    f"{eid} {(st.attributes.get('friendly_name') if st else '') or ''}") else ""
            if kind:
                out.append((eid, kind))
        return out

    async def _load_calendars(self, cals: list[tuple[str, str]]) -> None:
        start = dt_util.start_of_local_day()
        end = start + timedelta(days=3)
        res = await self.hass.services.async_call(
            "calendar", "get_events", {"entity_id": [e for e, _k in cals], "start_date_time": start.isoformat(),
                                       "end_date_time": end.isoformat()}, blocking=True, return_response=True)
        kinds = dict(cals)
        events = []
        for eid, val in (res or {}).items():
            for ev in (val or {}).get("events", []):
                s, e = str(ev.get("start") or ""), str(ev.get("end") or "")
                all_day = len(s) == 10
                when = dt_util.parse_datetime(s) if not all_day else None
                day = dt_util.parse_date(s[:10]) if all_day else (dt_util.as_local(when).date() if when else None)
                if day is None:
                    continue
                # Ende wie termEvents im Panel: Ganztägige bis Mitternacht des End-Tags (ohne Ende ein Tag), sonst 1 h
                if all_day:
                    end_day = dt_util.parse_date(e[:10]) if len(e) >= 10 else None
                    end_day = end_day if end_day and end_day > day else day + timedelta(days=1)
                    end = dt_util.start_of_local_day(end_day).timestamp()
                else:
                    until = dt_util.parse_datetime(e) if e else None
                    end = until.timestamp() if until and until > when else when.timestamp() + 3600
                events.append({"eid": eid, "kind": kinds.get(eid, "event"), "title": str(ev.get("summary") or "Termin").strip(),
                               "day": day.isoformat(), "end": end,
                               "time": "" if all_day or not when else dt_util.as_local(when).strftime("%H:%M")})
        self._cal = {"at": time.time(), "events": events}

    def _ensure_async(self) -> None:
        eid = self.weather_eid()
        if eid and (self._weather["eid"] != eid or time.time() - self._weather["at"] > WEATHER_TTL):
            self._weather["at"] = time.time()  # nicht in jeder Runde neu versuchen
            self._fetch("weather", lambda: self._load_weather(eid))
        cals = self.calendars()
        if cals and time.time() - self._cal["at"] > CAL_TTL:
            self._cal["at"] = time.time()
            self._fetch("calendar", lambda: self._load_calendars(cals))
        if any("wetter" in d["pages"] for d in self.displays):
            if eid and (self._hourly["eid"] != eid or time.time() - self._hourly["at"] > HOURLY_TTL):
                self._hourly["at"] = time.time()
                self._fetch("hourly", lambda: self._load_hourly(eid))
            if time.time() - self._pv["at"] > PV_TTL:
                self._pv["at"] = time.time()
                self._fetch("pv", self._load_pv)
        L = self._los
        if any("haus" in d["pages"] for d in self.displays) and (
                time.time() - L["at"] > LOS_TTL or (L["due"] and time.time() >= L["due"])):
            L["at"], L["due"] = time.time(), 0.0
            self._fetch("los", self._load_los)
        meter = self.water_meter() if any("wasser" in d["tiles"] for d in self.displays) else None
        if meter and (self._water["eid"] != meter or time.time() - self._water["at"] > WATER_TTL):
            self._water["at"] = time.time()
            self._fetch("water", lambda: self._load_water(meter))

    async def _load_hourly(self, eid: str) -> None:
        st = self.hass.states.get(eid)
        hours: list[dict] = []
        if st is not None and int(st.attributes.get("supported_features") or 0) & 2:  # 2 = stündlich
            res = await self.hass.services.async_call("weather", "get_forecasts", {"entity_id": eid, "type": "hourly"},
                                                      blocking=True, return_response=True)
            hours = list(((res or {}).get(eid) or {}).get("forecast") or [])
        self._hourly = {"at": time.time(), "eid": eid, "hours": hours}

    async def _load_pv(self) -> None:
        """Solarprognose je Stunde wie im Energie-Dashboard (Forecast.Solar, Solcast … über deren Energie-Plattform)."""
        wh: dict[float, float] = {}
        if "energy" in self.hass.config.components:
            from homeassistant.components.energy.data import async_get_manager
            from homeassistant.components.energy.websocket_api import async_get_energy_platforms

            platforms = await async_get_energy_platforms(self.hass)
            manager = await async_get_manager(self.hass)
            ids = [e for src in ((manager.data or {}).get("energy_sources") or []) if src.get("type") == "solar"
                   for e in (src.get("config_entry_solar_forecast") or [])]
            # nichts im Energie-Dashboard verknüpft: alle Einträge der Prognose-Integrationen
            ids = ids or [e.entry_id for dom in platforms for e in self.hass.config_entries.async_entries(dom)]
            for entry_id in dict.fromkeys(ids):
                entry = self.hass.config_entries.async_get_entry(entry_id)
                if entry is None or entry.domain not in platforms:
                    continue
                fc = await platforms[entry.domain](self.hass, entry_id)
                for k, v in ((fc or {}).get("wh_hours") or {}).items():
                    t = dt_util.parse_datetime(str(k))
                    if t is not None and isinstance(v, (int, float)):
                        h = t.timestamp() // 3600 * 3600
                        wh[h] = wh.get(h, 0.0) + float(v)
        self._pv = {"at": time.time(), "wh": wh}

    @callback
    def _los_soon(self) -> None:
        """Tür, Klingel, Erkennung oder Alarm: „Was war los?“ nach LOS_DELAY neu abfragen."""
        if not any("haus" in d["pages"] for d in self.displays):
            return
        if not self._los["due"]:
            self._los["due"] = time.time() + LOS_DELAY
        self.schedule(LOS_DELAY + 0.5)

    async def _load_los(self) -> None:
        """Letzte Ereignisse der Zeitleiste (heute und gestern): Klingel, Türen und Schlösser, Kamera-Erkennungen, Alarme."""
        info = {k: v for k, v in timeline_entities(self.hass, self.layout).items() if v["kind"] in LOS_KINDS}
        now = dt_util.now()
        start_dt = dt_util.start_of_local_day(now - timedelta(days=1))
        start = start_dt.timestamp()
        hist = await async_fetch(self.hass, list(info), start_dt, now)
        rings = self.hass.data.get(DOMAIN, {}).get("rings")
        events = build_events(info, hist or {}, rings.query(start) if rings else [], self.monitor.book.query(2),
                              start, time.time() + 0.1)
        self._los.update(events=[e for e in events if e["typ"] in LOS_TYPES][:LOS_MAX], ents=set(info))

    def los(self) -> list[dict]:
        """Zeilen für „Was war los?“ (Bereich haus, Feld los): Uhrzeit, Symbol, Farbe, Text."""
        today = dt_util.now().date()
        out = []
        for e in self._los["events"]:
            t = dt_util.as_local(dt_util.utc_from_timestamp(e["ts"]))
            day = "" if t.date() == today else "gestern " if t.date() == today - timedelta(days=1) else t.strftime("%d.%m. ")
            typ = e["typ"]
            if typ == "klingel":
                row = ("doorbell-video", C_ACCENT, "Es hat geklingelt")
            elif typ == "tuer":
                ic = ("lock" if e.get("text") == "abgeschlossen" else "lock-open-variant") if e.get("lock") else "door-open"
                row = (ic, C_COOL, f"{e.get('name', '')} {e.get('text', '')}".strip())
            elif typ == "kamera":
                row = ("cctv", C_COOL, " · ".join(p for p in (e.get("text") or "Erkennung", self._cam_name(e.get("cam", ""))) if p))
            else:
                row = ("alert", C_ALERT if e.get("level") == "alarm" else C_WARM, e.get("text", ""))
            out.append({"z": f"{day}{t.strftime('%H:%M')}", "i": row[0], "f": row[1], "t": row[2]})
        return out

    def wetter(self) -> dict:
        """Seite „Wetter“: Temperatur, Regen und PV-Prognose der nächsten WX_HOURS Stunden, Werte schon auf 0–100 skaliert."""
        k = self.kopf().get("wetter") or {}
        eid = self.weather_eid()
        now = dt_util.now()
        hours: list[tuple[datetime, dict]] = []
        for f in self._hourly["hours"] if self._hourly["eid"] == eid else []:
            t = dt_util.parse_datetime(str(f.get("datetime") or ""))
            if t is not None and t > now - timedelta(minutes=59):
                hours.append((dt_util.as_local(t), f))
        hours = sorted(hours, key=lambda x: x[0])[:WX_HOURS]
        out: dict[str, Any] = {"i": k.get("i", "weather-partly-cloudy"), "jetzt": " · ".join(p for p in (k.get("t"), k.get("txt")) if p),
                               "h": [t.strftime("%H") for t, _f in hours]}
        fnum = lambda v: float(v) if isinstance(v, (int, float)) else None  # noqa: E731
        temps = [fnum(f.get("temperature")) for _t, f in hours]
        tv = [v for v in temps if v is not None]
        if tv:
            lo, hi = min(tv), max(tv)
            pad = max(1.0, (4 - (hi - lo)) / 2)
            out["t"] = [-1 if v is None else round((v - lo + pad) / (hi - lo + 2 * pad) * 100) for v in temps]
            out["t_v"] = f"{de(lo, 0)}° bis {de(hi, 0)}°" if round(lo) != round(hi) else f"{de(lo, 0)}°"
        else:
            out["t"], out["t_v"] = [], ""
        rain = [fnum(f.get("precipitation")) for _t, f in hours]
        if any(v is not None for v in rain):
            top = max([RAIN_MIN_MM, *[v for v in rain if v is not None]])
            out["r"] = [-1 if v is None else round(min(v, top) / top * 100) for v in rain]
            total = sum(v for v in rain if v)
            first = next((t for (t, _f), v in zip(hours, rain) if v and v >= 0.1), None)
            when = "" if first is None else "jetzt" if first <= now else f"ab {first.strftime('%H')} Uhr"
            out["r_v"] = "trocken" if total < 0.1 or first is None else f"{de(total, 1)} mm · {when}"
        else:
            out["r"], out["r_v"] = [], "keine Angabe"
        W = self._pv["wh"]
        pv = [W.get(t.timestamp() // 3600 * 3600) for t, _f in hours]
        if any(v is not None for v in pv):
            top = max([PV_MIN_W, *[v for v in pv if v is not None]])
            out["p"] = [-1 if v is None else round(v / top * 100) for v in pv]
            peak = max(v for v in pv if v is not None)
            out["p_v"] = f"{de(sum(v for v in pv if v) / 1000, 1)} kWh · bis {kw(peak)}" if peak > 0 else "kein Ertrag"
        else:
            out["p"], out["p_v"] = [], "keine Prognose"
        return out

    # ---------- Wasser heute (Kachel „Wasser heute“) ----------
    def water_cfg(self) -> dict:
        return {**DEFAULT_LAYOUT["water"], **(self.layout.get("water") or {})}

    def water_meter(self) -> str | None:
        """Wasserzähler wie waterCfg im Panel: Einstellung, Label „Haus Wasser“, sonst der erste Zähler (kein Durchfluss)."""
        W = self.water_cfg()
        if W.get("enabled") is False:
            return None
        if W.get("meter"):
            return W["meter"] if self.hass.states.get(W["meter"]) else None
        cands = labelled(self.hass, "haus_wasser", ("sensor",)) or sorted(water_meters(self.hass, self.layout), key=lambda e: (len(e), e))
        return next((e for e in cands if (st := self.hass.states.get(e)) and not is_flow(st)), None)

    def water_valve(self) -> str | None:
        W = self.water_cfg()
        if W.get("valve") and self.hass.states.get(W["valve"]):
            return W["valve"]
        return next((e for e in labelled(self.hass, "haus_hauptventil") if e.split(".", 1)[0] in ("valve", "switch", "input_boolean")), None)

    async def _load_water(self, eid: str) -> None:
        """Verbrauch seit Mitternacht aus der Langzeitstatistik (wie die Karte Wasser & Gas im Panel)."""
        from homeassistant.components.recorder import get_instance  # noqa: PLC0415 – Recorder ist optional
        from homeassistant.components.recorder.statistics import statistic_during_period  # noqa: PLC0415

        res = await get_instance(self.hass).async_add_executor_job(
            statistic_during_period, self.hass, dt_util.start_of_local_day(), None, eid, {"change"}, None)
        self._water = {"at": time.time(), "eid": eid, "change": (res or {}).get("change")}

    def _soon(self) -> list[dict]:
        """Termine heute und morgen, mit `rel` (0 = heute); wie termEvents im Panel: vorbei ist ein Termin erst mit
        seinem Ende, laufende (mehrtägig, schon begonnen) zählen zu heute, derselbe Termin aus zwei Kalendern nur einmal."""
        now = dt_util.now()
        today = now.date()
        evs, seen = [], set()
        for e in self._cal["events"]:
            rel = max(0, (datetime.fromisoformat(e["day"]).date() - today).days)
            key = (e["kind"], rel, e["title"].lower(), e["time"])
            if e.get("end", float("inf")) > now.timestamp() and rel <= 1 and key not in seen:
                seen.add(key)
                evs.append({**e, "rel": rel})
        return evs

    def cal_style(self) -> dict[str, tuple[str, str]]:
        """Farbe und Name je Kalender wie kalCals im Panel (Einstellungen, sonst feste Farbreihe bzw. Name der Entität)."""
        T = self.layout.get("termine") or {}
        C, N = T.get("colors") or {}, T.get("names") or {}
        out = {}
        for i, (eid, _k) in enumerate(self.calendars()):
            st = self.hass.states.get(eid)
            c = C.get(eid) if re.match(r"^#[0-9a-f]{6}$", str(C.get(eid) or ""), re.I) else CAL_PALETTE[i % len(CAL_PALETTE)]
            out[eid] = (c, str(N.get(eid) or "").strip() or str((st.name if st else "") or eid))
        return out

    def termine_liste(self) -> list[dict]:
        """Seite „Termine“: Zeilen für heute und morgen, je Tag eine Überschrift {k: 1, t}; Termine {z, t, s, f}
        (Uhrzeit bzw. „ganztags“, Titel, Kalender, Farbe), Abfuhren mit der Farbe der Tonne."""
        style = self.cal_style()
        evs = self._soon()
        rows: list[dict] = []
        for day, word in ((0, "Heute"), (1, "Morgen")):
            items = sorted((e for e in evs if e["rel"] == day), key=lambda e: (e["time"] or "", e["kind"] != "waste", e["title"].lower()))
            if not items:
                continue
            rows.append({"k": 1, "t": word})
            for e in items:
                if e["kind"] == "waste":
                    rows.append({"z": "Abfuhr", "t": e["title"], "s": "Müllabfuhr", "f": bin_of(e["title"])[0]})
                else:
                    color, name = style.get(e.get("eid", ""), (C_ACCENT, ""))
                    rows.append({"z": e["time"] or "ganztags", "t": e["title"], "s": name, "f": color})
        return rows[:TERMINE_ROWS]

    def termine(self) -> dict | None:
        """Nächste Abfuhr (heute bis 12 Uhr oder morgen) und Termine heute/morgen – wie termSummary im Panel."""
        now = dt_util.now()
        eve = int((self.layout.get("termine") or {}).get("evening", 17))

        def rel(ev: dict) -> int:
            return ev["rel"]

        evs = self._soon()
        waste_day = next((rel(e) for e in sorted(evs, key=rel) if e["kind"] == "waste"
                          and ((rel(e) == 0 and now.hour < 12) or rel(e) == 1)), None)
        waste = [e["title"] for e in evs if e["kind"] == "waste" and rel(e) == waste_day] if waste_day is not None else []
        events = sorted((e for e in evs if e["kind"] == "event"), key=lambda e: (rel(e), e["time"] or "00:00"))
        if not waste and not events:
            return None
        hot = bool(waste) and (now.hour >= eve if waste_day == 1 else now.hour < 10)
        word = {0: "Heute", 1: "Morgen"}
        return {"waste": list(dict.fromkeys(waste)), "waste_word": word.get(waste_day, ""), "hot": hot,
                "events": [f"{'' if rel(e) == 0 else 'morgen '}{e['time'] + ' ' if e['time'] else ''}{e['title']}" for e in events[:3]]}

    # ---------- Raumklima ----------
    def climate(self) -> dict:
        get = self.hass.states.get
        rooms = []
        for r in self.monitor._rooms:
            if not r.indoor or not r.temp_id:
                continue
            t, h = num(get(r.temp_id)), num(get(r.hum_id)) if r.hum_id else None
            if t is None:
                continue
            mold = bool(self.monitor._mold.get(r.area_id, {}).get("on"))
            rooms.append({"n": r.name, "t": t, "h": h, "w": mold})
        rooms.sort(key=lambda x: x["n"].lower())
        ts = [x["t"] for x in rooms]
        hs = [x["h"] for x in rooms if x["h"] is not None]
        t_out, _rh = self.monitor._outdoor_now()
        return {"rooms": rooms, "t": sum(ts) / len(ts) if ts else None, "h": sum(hs) / len(hs) if hs else None,
                "vent": [x["n"] for x in rooms if x["w"]], "out": t_out}

    # ---------- Gute Nacht (wie checkItems im Panel) ----------
    def _short(self, eid: str) -> tuple[str, str]:
        st = self.hass.states.get(eid)
        room = self.monitor._area_of.get(eid)
        name = str((st.attributes.get("friendly_name") if st else None) or eid)
        if room and name.lower().startswith(room.name.lower() + " ") and len(name) > len(room.name) + 1:
            name = name[len(room.name) + 1:]
        return name[:1].upper() + name[1:], room.name if room else ""

    def check_items(self, mode: str = "nacht") -> list[dict]:
        hm = self.layout.get("house_mode") or {}
        if hm.get("enabled") is False or hm.get("check") is False:
            return []
        get, out, seen = self.hass.states.get, [], set()
        rooms = self.monitor._rooms

        def all_(k: str) -> list[str]:
            return [e for r in rooms for e in r.groups.get(k, [])]

        def add(eid: str, kind: str, ic: str, state: str, act: tuple[str, str, str] | None) -> None:
            if eid in seen:
                return
            seen.add(eid)
            name, room = self._short(eid)
            out.append({"eid": eid, "kind": kind, "i": ic, "n": name, "r": room, "z": state, "act": act})

        garages = [e for e in all_("cover") if (get(e) and get(e).attributes.get("device_class")) in ("garage", "gate")]
        for e in garages:
            st = get(e)
            if is_on(st):
                add(e, "garage", "garage-open-variant", "öffnet" if st.state == "opening" else "offen",
                    ("cover", "close_cover", "Schließen"))
        garage_rooms = {self._short(e)[1] for e in garages}
        for e in all_("contact"):
            st = get(e)
            if not st or st.state != "on":
                continue
            c = st.attributes.get("device_class")
            if c == "garage_door" and self._short(e)[1] in garage_rooms:
                continue
            ic = {"garage_door": "garage-open-variant", "door": "door-open"}.get(c, "window-open-variant")
            add(e, "contact", ic, "offen", None)
        for e in all_("lock"):
            st = get(e)
            if not st or st.state in UNAV or st.state in ("locked", "locking"):
                continue
            jam = st.state == "jammed"
            add(e, "lock", "lock-alert" if jam else "lock-open-variant",
                "klemmt" if jam else "offen" if st.state == "open" else "nicht verriegelt", ("lock", "lock", "Verriegeln"))
        extra = hm.get("check_devices") or []
        for e in [*(x for x in all_("switch") if HOT_RE.search(self._short(x)[0])), *extra]:
            st = get(e)
            if not st or not is_on(st):
                continue
            d = e.split(".", 1)[0]
            act = (("homeassistant", "turn_off", "Ausschalten") if d in ("light", "switch", "fan", "input_boolean", "climate", "media_player", "water_heater", "humidifier")
                   else ("cover", "close_cover", "Schließen") if d == "cover" else ("lock", "lock", "Verriegeln") if d == "lock" else None)
            add(e, "device", "power-plug-outline", "an", act)
        for e in all_("light"):
            if is_on(get(e)):
                add(e, "light", "lightbulb-on", "an", ("light", "turn_off", "Aus"))
        if mode == "abwesend":
            for e in all_("media"):
                st = get(e)
                if st and st.state == "playing":
                    add(e, "media", "speaker-play", "spielt", ("media_player", "media_pause", "Pause"))
        return out

    # ---------- Inhalte ----------
    def _mode(self) -> str:
        return self.monitor.house.mode

    def _alerts(self) -> list[dict]:
        order = {"alarm": 0, "warn": 1, "info": 2}
        al = [a for a in self.monitor.book.alarms.values() if a.get("status") != "stumm"]
        return sorted(al, key=lambda a: (order.get(a.get("level"), 3), -float(a.get("since") or 0)))

    def alarm(self) -> dict | None:
        """Alarm-Vollbild: wichtigste Meldung der Stufe „Alarm“, die weder quittiert noch stumm ist."""
        al = [a for a in self._alerts() if a.get("level") == "alarm" and a.get("status") == "neu"]
        if not al:
            return None
        a = al[0]
        since = dt_util.as_local(dt_util.utc_from_timestamp(float(a.get("since") or time.time()))).strftime("%H:%M")
        icon = str(a.get("icon") or "").removeprefix("mdi:") or "alarm-light"
        return {"k": a["key"], "t": str(a.get("title", "")), "s": " · ".join(p for p in (str(a.get("detail") or ""), f"seit {since}") if p),
                "i": icon if icon in DISPLAY_ICONS else "alarm-light", "mehr": len(al) - 1}

    def _done_appliances(self) -> list[str]:
        return [r["name"] for r in self.monitor.appliances.snapshot() if r.get("state") == "fertig"]

    def kopf(self) -> dict:
        get = self.hass.states.get
        out: dict[str, Any] = {}
        eid = self.weather_eid()
        if eid and (st := get(eid)) is not None:
            txt, ic = W_COND.get(st.state, (st.state, "weather-partly-cloudy"))
            # Temperatur jetzt vom Außenfühler (wie im Panel), sonst von der Wetter-Entität
            t = num(get(self.monitor._outdoor.get("temperature", "")))
            if t is None:
                t = st.attributes.get("temperature")
            days = self._weather["days"] if self._weather["eid"] == eid else []
            tomorrow = days[1] if len(days) > 1 else None
            out["wetter"] = {"i": ic, "t": f"{de(float(t), 0)}°" if isinstance(t, (int, float)) else "–", "txt": txt,
                             "morgen": f"morgen {de(float(tomorrow['temperature']), 0)}°" if tomorrow and isinstance(tomorrow.get("temperature"), (int, float)) else ""}
        m = self._mode()
        n, i, f = MODE_INFO.get(m, (m, "home", C_DIM))
        out["modus"] = {"k": m, "n": n, "i": i, "f": f}
        return out

    def tile(self, key: str) -> dict:
        get = self.hass.states.get
        base = {"k": key, "i": "help-circle-outline", "f": C_DIM, "n": TILES.get(key, key), "v": "–", "vf": "", "s": "", "b": -1, "bf": "", "u": "", "hot": False}
        if key == "pv_jetzt":
            F = self.energy_now()
            if F:
                net = F["grid"]
                netz = f"{'−' if net is not None and net < 0 else ''}{kw(abs(net))}" if net is not None else ""
                base.update(i="solar-power-variant", f=C_WARM, v=kw(F["pv"]), vf=C_WARM,
                            s=f"Haus {kw(F['home'])}" + (f" · Netz {netz}" if net is not None else ""),
                            sr=f"Haus {rc(kw(F['home']), C_COOL)}" + (f" · Netz {rc(netz, C_GRID)}" if net is not None else ""))
                if F["soc"] is not None:
                    base.update(b=round(F["soc"]), bf=C_OK, u=f"Akku {round(F['soc'])} %")
        elif key == "energie_heute":
            D = self.energy_day()
            base.update(n="Heute", i="chart-donut", f=C_OK, v=f"{de(D['pv'] / 1000, 1)} kWh", s="PV seit Mitternacht")
            if D["autark"] is not None:
                base.update(s=f"Autarkie {pct(D['autark'])}", sr=f"Autarkie {rc(pct(D['autark']), C_TEXT)}", b=round(D["autark"] * 100), bf=C_WARM)
            fc = (self.layout.get("forecast") or {}).get("solar_tomorrow")
            if fc and (v := num(get(fc))) is not None:
                base["u"] = f"morgen {de(v, 1)} kWh"
        elif key == "klima_mittel":
            K = self.climate()
            base.update(n="Haus Ø", i="thermometer", f=C_HEAT)
            if K["t"] is not None:
                base["v"] = f"{de(K['t'], 1)}°" + (f"  {round(K['h'])} %" if K["h"] is not None else "")
                base["vr"] = f"{de(K['t'], 1)}°" + ("  " + rc(f"{round(K['h'])} %", C_DIM) if K["h"] is not None else "")
            if K["vent"]:
                base.update(s=f"{K['vent'][0]} lüften", sr=rc(f"{K['vent'][0]} lüften", C_COOL), vf="")
            if K["out"] is not None:
                base["u"] = f"Außen {de(K['out'], 1)}°"
        elif key == "morgen":
            T = self.termine()
            base.update(n="Termine", i="calendar", f=C_COOL, v="Nichts geplant")
            if T and T["waste"]:
                color, ic = bin_of(T["waste"][0])
                base.update(n=T["waste_word"], i=ic, f=color, v=", ".join(T["waste"]), hot=T["hot"])
                if T["events"]:
                    base["s"] = T["events"][0]
            elif T and T["events"]:
                base.update(n="Nächster Termin", i="calendar-clock", v=T["events"][0], s=" · ".join(T["events"][1:2]))
        elif key == "wetter":
            K = self.kopf().get("wetter")
            if K:
                base.update(i=K["i"], f=C_WARM, v=K["t"], s=K["txt"], u=K["morgen"])
        elif key == "meldungen":
            al = self._alerts()
            lvl = al[0].get("level") if al else None
            base.update(i="bell-alert" if al else "shield-check", f=C_ALERT if lvl == "alarm" else C_WARM if al else C_OK,
                        v=str(len(al)) if al else "Alles ruhig", s=str(al[0].get("title", "")) if al else "")
        elif key == "geraete":
            done = self._done_appliances()
            run = sum(1 for r in self.monitor.appliances.snapshot() if r.get("state") == "laeuft")
            base.update(n="Geräte", i="washing-machine", f=C_OK if done else C_COOL,
                        v=f"{len(done)} fertig" if done else f"{run} läuft" if run else "Aus", s=", ".join(done[:2]))
        elif key == "strompreis":
            ct = self.price_ct()
            base.update(n="Strompreis", i="currency-eur", f=C_WARM, v=f"{de(ct, 1)} ct" if ct is not None else "–", s="pro kWh jetzt")
        elif key == "heizung":
            self._tile_heat(base)
        elif key == "lueftung":
            self._tile_vent(base)
        elif key == "wasser":
            self._tile_water(base)
        elif key == "kameras":
            self._tile_cams(base)
        elif key.startswith("entity:"):
            eid = key[7:]
            st = get(eid)
            name, room = self._short(eid)
            base.update(n=name, s=room, i=display_icon(None, eid, st))
            if st is not None:
                v = num(st)
                unit = st.attributes.get("unit_of_measurement")
                base["v"] = (de(v, 1).removesuffix(",0") + (f" {unit}" if unit else "")) if v is not None else \
                    {"on": "an", "off": "aus", "open": "offen", "closed": "zu", "unavailable": "nicht erreichbar"}.get(st.state, st.state)
                base["f"] = C_WARM if is_on(st) else C_DIM
            # Bedienung am Display: a = Tipp schaltet (sofort „…“ als Rückmeldung), w/wa = per langem Tippen stellbar
            if tap_service(eid, st):
                base["a"] = True
            if info := stell_info(st):
                base["w"], base["wa"] = info
        return base

    # ---------- Kacheln für Heizung, Lüftung, Wasser, Kameras (wie die Karten der Übersicht im Panel) ----------
    def _tile_heat(self, base: dict) -> None:
        """Speicher oben/unten, Solar, Vorlauf; Quelle Solarthermie, sonst die Felder der Heizungskarte (Einstellungen)."""
        get = self.hass.states.get
        H = {**DEFAULT_LAYOUT["heating"], **(self.layout.get("heating") or {})}
        S = st_entities(self.hass)
        status = get(S["status"]) if S.get("status") else None
        src = (status.attributes.get("anlage_entities") or {}) if status else {}
        tank = [e for e in (src.get("tank_top"), src.get("tank_middle"), src.get("tank_bottom")) if e and get(e)]
        if not tank:
            tank = [e for e in (H.get("tank") or []) if isinstance(e, str) and get(e)]
        tank = tank[:1] + tank[-1:] if len(tank) > 1 else tank
        vals = [num(get(e)) for e in tank]
        base.update(n="Heizung", i="radiator", f=C_HEAT)
        if vals and vals[0] is not None:
            base["v"] = f"{de(vals[0], 0)}°" + (f" / {de(vals[1], 0)}°" if len(vals) > 1 and vals[1] is not None else "")
            base["vr"] = f"{de(vals[0], 0)}°" + ("  " + rc(f"/ {de(vals[1], 0)}°", C_DIM) if len(vals) > 1 and vals[1] is not None else "")
            base["s"] = "Speicher oben/unten" if len(vals) > 1 else "Speicher"
        if status is not None:
            p = num(get(S["solar_power"])) if S.get("solar_power") else None
            txt = ST_STATUS.get(status.state, status.state)
            on = status.state == "charging" or (p is not None and p > 0)
            base["s"] = f"Solar {de(p, 1)} kW · {txt}" if on and p is not None else f"Solar: {txt}"
            if on:
                base["sr"] = f"Solar {rc(f'{de(p, 1)} kW', C_WARM)} · {txt}" if p is not None else rc(f"Solar: {txt}", C_WARM)
        soll_e = S.get("flow_target") or H.get("curve") or ""
        ist_e = src.get("heating_flow_temp") or H.get("flow") or ""
        soll, ist = num(get(soll_e)) if soll_e else None, num(get(ist_e)) if ist_e else None
        if ist is not None or soll is not None:
            base["u"] = f"Vorlauf {de(ist if ist is not None else soll, 0)}°" + (f" · Soll {de(soll, 0)}°" if ist is not None and soll is not None else "")
        if S.get("problem") and is_on(get(S["problem"])):
            base.update(hot=True, s="Störung", sr=rc("Störung", C_ALERT))

    def _tile_vent(self, base: dict) -> None:
        """Modus mit Stellwert, Außenluft, Filter; Tipp wechselt Normal ↔ Intensiv."""
        get = self.hass.states.get
        V = vent_entities(self.hass)
        base.update(n="Lüftung", i="fan", f=C_COOL)
        ms = get(V["modus"]) if V.get("modus") else None
        if ms is None:
            return
        pct_v = num(get(V["stellwert"])) if V.get("stellwert") else None
        name = LV_MODES.get(ms.state, ms.state)
        base["v"] = name + (f" {round(pct_v)} %" if pct_v is not None else "")
        base["vr"] = name + ("  " + rc(f"{round(pct_v)} %", C_DIM) if pct_v is not None else "")
        base["f"] = C_DIM if ms.state == "aus" else C_COOL
        out = num(get(V["temperatur_aussenluft"])) if V.get("temperatur_aussenluft") else None
        if out is not None:
            base["s"] = f"Außenluft {de(out, 1)}°"
        fh = num(get(V["filter_laufzeit"])) if V.get("filter_laufzeit") else None
        fmax = num(get(V["filter_wechselintervall"])) if V.get("filter_wechselintervall") else None
        if V.get("filter_wechseln") and is_on(get(V["filter_wechseln"])):
            base["u"] = "Filter wechseln"
        elif fh is not None and fmax:
            base["u"] = f"Filter noch {de(max(0.0, fmax - fh), 0)} h"
        if V.get("storung_abluftlufter") and is_on(get(V["storung_abluftlufter"])):
            base.update(hot=True, s="Störung Abluftlüfter", sr=rc("Störung Abluftlüfter", C_ALERT))
        if ms.state not in UNAV:
            base["a"] = True

    def vent_target(self) -> tuple[str, str] | None:
        """Tipp auf die Lüftungskachel: (Auswahl-Entität, neuer Modus)."""
        V = vent_entities(self.hass)
        st = self.hass.states.get(V["modus"]) if V.get("modus") else None
        if st is None or st.state in UNAV:
            return None
        return V["modus"], "intensiv" if st.state == "normal" else "normal"

    def _tile_water(self, base: dict) -> None:
        """Verbrauch seit Mitternacht, Dauerfluss-Warnung, Hauptventil."""
        get = self.hass.states.get
        base.update(i="water", f=C_COOL)
        meter = self.water_meter()
        st = get(meter) if meter else None
        ch = self._water["change"] if self._water["eid"] == meter else None
        if st is not None and isinstance(ch, (int, float)):
            unit = str(st.attributes.get("unit_of_measurement") or "")
            liters = ch * 1000 if unit == "m³" else ch if unit == "L" else None
            base["v"] = (f"{de(liters, 0)} L" if liters < 10000 else f"{de(liters / 1000, 1)} m³") if liters is not None else f"{de(ch, 2)} {unit}"
        valve = self.water_valve()
        if valve and (vs := get(valve)) is not None:
            shut = vs.state in ("closed", "closing", "off")
            base["s"] = f"Hauptventil {'zu' if shut else 'offen'}"
            if shut:
                base["sr"] = rc(base["s"], C_WARM)
        flow = next((a for a in self._alerts() if str(a.get("key", "")).startswith("water_flow:")), None)
        if flow:
            base.update(hot=True, s="Dauerfluss", sr=rc("Dauerfluss", C_ALERT), f=C_ALERT)
        if st is not None:
            unit = str(st.attributes.get("unit_of_measurement") or "")
            if (v := num(st)) is not None:
                base["u"] = f"Zähler {de(v, 1)} {unit}".strip()

    def _tile_cams(self, base: dict) -> None:
        """Kameras online/offline, letzte Erkennung, Privatsphäre-Modus."""
        get = self.hass.states.get
        P = self.protect()
        cams = P.get("cameras") or []
        base.update(i="cctv", f=C_OK)
        if not cams:
            return
        down = [c for c in cams if (st := get(c)) is not None and st.state == "unavailable"]
        if down:
            base.update(v=f"{len(down)} offline", vf=C_ALERT, f=C_ALERT, hot=True)
        else:
            base["v"] = "Alle online" if len(cams) > 1 else "Online"
        det = self._last_det
        if det is None:  # nach dem Start: letzte Erkennung aus den Zuständen (Ende der Erkennung)
            cand = [(st.last_changed.timestamp(), k, c) for e, (k, c) in (P.get("detect") or {}).items()
                    if (st := get(e)) is not None and st.state not in UNAV]
            if cand:
                at, k, c = max(cand)
                det = {"kind": k, "cam": c, "at": at}
        if det:
            when = dt_util.as_local(dt_util.utc_from_timestamp(det["at"]))
            day = "" if when.date() == dt_util.now().date() else when.strftime("%d.%m. ")
            base["s"] = f"{det['kind']} · {self._cam_name(det['cam'])} {day}{when.strftime('%H:%M')}"
        priv = [s for c, s in (P.get("privacy") or {}).items() if is_on(get(s))]
        if priv:
            base["u"] = f"Privatsphäre {len(priv)} von {len(cams)}"

    def schoner(self) -> dict:
        """Bildschirmschoner wie am Wandpanel: Wetter, PV, morgen, Hausmodus; Müll und Termine; fertige Geräte; Meldungen."""
        W = {**DEFAULT_LAYOUT["wallpanel"], **(self.layout.get("wallpanel") or {})}
        K = self.kopf()
        zeile = []
        w = K.get("wetter")
        if w and W["sv_weather"]:
            zeile.append({"i": w["i"], "t": w["t"]})
        if (inn := self._indoor_temp(W["sv_indoor"])) is not None:
            zeile.append({"i": "home-thermometer", "t": f"{de(inn, 1)}°"})
        F = self.energy_now() if W["sv_pv"] else None
        if F and F["pv"] is not None and F["pv"] > 50:
            zeile.append({"i": "solar-power-variant", "t": kw(F["pv"])})
        if w and w["morgen"] and W["sv_forecast"]:
            zeile.append({"i": "calendar", "t": w["morgen"][:1].upper() + w["morgen"][1:]})
        if W["sv_mode"]:
            zeile.append({"i": K["modus"]["i"], "t": K["modus"]["n"]})
        termine = []
        T = self.termine() if (self.layout.get("termine") or {}).get("saver", True) is not False else None
        if T:
            if T["waste"]:
                color, ic = bin_of(T["waste"][0])
                termine.append({"i": ic, "f": color, "t": f"{T['waste_word']}: {', '.join(T['waste'])}", "hot": T["hot"]})
            termine += [{"i": "calendar-clock", "f": C_DIM, "t": e, "hot": False} for e in T["events"][:3 - len(termine)]]
        done = self._done_appliances() if W["sv_appl"] else []
        al = self._alerts()
        lvl = al[0].get("level") if al else None
        status = None if not W["sv_status"] else ({"i": "alarm-light" if lvl == "alarm" else "bell-alert", "f": C_ALERT if lvl == "alarm" else C_WARM,
                   "t": str(al[0].get("title", "")) if len(al) == 1 else f"{len(al)} Meldungen · {al[0].get('title', '')}"}
                  if al else {"i": "shield-check", "f": C_OK, "t": "Alles in Ordnung"})
        return {"zeile": zeile[:4], "termine": termine,
                "hinweis": {"i": "check-circle-outline", "t": " · ".join(f"{x} fertig" for x in done[:2])} if done else None,
                "status": status}

    def _indoor_temp(self, which: str) -> float | None:
        """Innentemperatur für den Schoner: "avg" = Haus Ø (Innenräume), sonst Bereichs-ID; "" = aus."""
        if not which:
            return None
        get = self.hass.states.get
        if which == "avg":
            ts = [t for r in self.monitor._rooms if r.indoor and r.temp_id and (t := num(get(r.temp_id))) is not None]
            return sum(ts) / len(ts) if ts else None
        r = next((r for r in self.monitor._rooms if r.area_id == which), None)
        return num(get(r.temp_id)) if r and r.temp_id else None

    def custom_tile(self, t: dict) -> dict:
        """Kachel einer eigenen Seite: wie eine entity:-Kachel, mit eigenem Namen und Symbol."""
        if t["entity"] == self.mode_entity():
            # Hausmodus der Raumseite: Tipp wechselt Zuhause ↔ Nacht (aus Abwesend/Urlaub zurück nach Zuhause)
            m = self._mode()
            n, i, f = MODE_INFO.get(m, (m, "home", C_DIM))
            return {"i": i, "f": f, "n": t["name"] or "Hausmodus", "v": n, "vf": "", "a": True,
                    "s": f"Tippen: {MODE_INFO[self._mode_target()][0]}"}
        x = self.tile(f"entity:{t['entity']}")
        out = {"i": display_icon(t["icon"], t["entity"], self.hass.states.get(t["entity"])), "f": x["f"],
               "n": t["name"] or x["n"], "v": x["v"], "vf": x["vf"], "s": x["s"]}
        if t.get("sub") is not None:  # Raumseite: Feuchte statt Raumname unter der Temperatur
            hum = num(self.hass.states.get(t["sub"])) if t["sub"] else None
            out["s"] = f"Feuchte {round(hum)} %" if hum is not None else ""
        out.update({k: x[k] for k in ("a", "w", "wa") if k in x})
        return out

    def hinweis(self, items: list[dict]) -> dict | None:
        al = self._alerts()
        if al and al[0].get("level") == "alarm":
            return {"i": "alarm-light", "f": C_ALERT, "n": str(al[0].get("title", "")), "s": str(al[0].get("detail", "")), "knopf": "", "ziel": ""}
        hm = self.layout.get("house_mode") or {}
        hour = dt_util.now().hour
        end = int(str(hm.get("night_end", "06:30")).split(":")[0])
        if items and self._mode() not in ("nacht", "abwesend", "urlaub") and (hour >= 20 or hour < end):
            n = len(items)
            return {"i": "weather-night", "f": C_WARM, "n": "Gute Nacht", "s": f"{n} {'Punkt' if n == 1 else 'Punkte'} offen",
                    "knopf": "Prüfen", "ziel": "seite:gute_nacht"}
        if al:
            return {"i": "bell-alert", "f": C_WARM, "n": str(al[0].get("title", "")), "s": str(al[0].get("detail", "")), "knopf": "", "ziel": ""}
        done = self._done_appliances()
        if done:
            return {"i": "check-circle-outline", "f": C_OK, "n": f"{done[0]} fertig", "s": "", "knopf": "OK", "ziel": "geraet_ok"}
        # Sonst eine ruhige Zeile, damit die Startseite wie im Entwurf aussieht (keine leere Fläche unter den Kacheln)
        return {"i": "shield-check", "f": C_OK, "n": "Alles in Ordnung", "s": "Keine offenen Meldungen", "knopf": "", "ziel": ""}

    def energie(self) -> dict:
        F, D = self.energy_now(), self.energy_day()
        if F is None:
            return {}
        net, bat = F["grid"], F["bat"]
        ct = self.price_ct()
        return {
            "pv": kw(F["pv"]), "haus": kw(F["home"]),
            "netz": kw(abs(net)) if net is not None else "", "netz_n": "Bezug" if (net or 0) > 0 else "Einspeisung" if net else "Netz",
            "akku": f"{round(F['soc'])} %" if F["soc"] is not None else (kw(abs(bat)) if bat is not None else ""),
            "akku_n": ("lädt " if (bat or 0) > 0 else "entlädt " if bat else "") + (kw(abs(bat)) if bat else "Akku"),
            "fluss": {"pv": 1 if (F["pv"] or 0) > 20 else 0, "netz": (1 if net > 20 else -1 if net < -20 else 0) if net is not None else 0,
                      "akku": (1 if bat > 20 else -1 if bat < -20 else 0) if bat is not None else 0, "haus": 1},
            "kpi": [["Autarkie heute", pct(D["autark"])], ["Eigenverbrauch", pct(D["own"])],
                    ["Preis jetzt", f"{de(ct, 1)} ct" if ct is not None else "–"]],
        }

    def build(self, d: dict) -> dict[str, Any]:
        items = self.check_items("nacht")
        K = self.climate()
        mode = self._mode()
        gn_rows = [{"g": GN_TITLE[x["kind"]], "i": x["i"], "n": x["n"], "s": " · ".join(p for p in (x["r"], x["z"]) if p),
                    "knopf": x["act"][2] if x["act"] else "", "ziel": f"gn:{x['eid']}"} for x in items[:GN_MAX]]
        n = len(items)
        return {
            "protokoll": PROTOCOL,
            "einstellungen": _dumps({"name": d["name"], "seiten": d["pages"], "hinweis": d["hint"], "hell_tag": d["bright_day"],
                                     "hell_nacht": d["bright_night"], "wecken": d["wake"], "nacht": mode == "nacht",
                                     "schoner": d["saver_min"] if d["saver"] else 0, "schoner_hell": d["saver_bright"]}),
            "kopf": _dumps(self.kopf()),
            "kacheln": _dumps([self.tile(t) for t in d["tiles"]]),
            "pin": _dumps(self.pin_ask(d["id"])),
            "hinweis": _dumps(self.locked_note(d["id"]) or (self.hinweis(items) if d["hint"] else None)),
            "energie": _dumps(self.energie()),
            "klima": _dumps([{"n": r["n"], "t": f"{de(r['t'], 1)}°", "h": f"{round(r['h'])} %" if r["h"] is not None else "", "w": r["w"]} for r in K["rooms"][:8]]),
            "gute_nacht": _dumps({"n": n, "txt": "Alles zu." if not n else f"{n} {'Punkt ist' if n == 1 else 'Punkte sind'} noch offen.",
                                  "p": gn_rows, "mehr": max(0, n - GN_MAX)}),
            "schoner": _dumps(self.schoner() if d["saver"] else None),
            "klingel": _dumps(self.klingel() if d["bell"] else None),
            "alarm": _dumps(self.alarm() if d["alarm"] else None),
            "eigene": _dumps([{"n": pg["name"], "i": pg["icon"], "k": [self.custom_tile(t) for t in pg["tiles"]]} for pg in self.pages(d)]),
            "termine": _dumps(self.termine_liste() if "termine" in d["pages"] else None),
            "wetter": _dumps(self.wetter() if "wetter" in d["pages"] else None),
            "wecken": _dumps(self.wecken(d)),
            "popup": _dumps(self.popup(d) if d["popup"] else None),
            "haus": _dumps({"modus": mode, "modi": [[k, nm, ic] for k, nm, ic, _f in MODES],
                            "meldungen": [{"l": a.get("level"), "t": a.get("title", "")} for a in self._alerts()[:4]],
                            "geraete": [f"{x} fertig" for x in self._done_appliances()[:3]],
                            "los": self.los() if "haus" in d["pages"] else []}),
        }

    @callback
    def update(self) -> None:
        if not self.displays:
            if self.payloads:
                self.payloads = {}
                self._notify()
            self._push()
            return
        self._ensure_async()
        self._bell_eid = self.bell_entity()
        self._watched = self._watch()
        self._update_popups()
        new = {}
        for d in self.displays:
            try:
                new[d["id"]] = self.build(d)
            except Exception:
                _LOGGER.exception("Display %s: Inhalte nicht berechenbar", d["id"])
        if new != self.payloads:
            self.payloads = new
            self._notify()
        self._push()

    # ---------- Push an die Geräte (Firmware ab 0.2.0) ----------
    @callback
    def _push(self) -> None:
        """Geänderte Bereiche an die zugeordneten Geräte schicken; abgemeldete Geräte zeigen wieder „nicht zugeordnet“."""
        assigned = {d["device"]: d["id"] for d in self.displays if d.get("device")}
        for dev in [x for x in self._sent if x not in assigned]:
            del self._sent[dev]
            self._send(dev, {"protokoll": ""})
        for dev, did in assigned.items():
            payload = self.payloads.get(did)
            if not payload or not self.hass.services.has_service("esphome", device_service(dev)):
                continue
            sent = self._sent.setdefault(dev, {})
            out = {k: str(v) for k, v in payload.items() if sent.get(k) != str(v)}
            if out:
                sent.update(out)
                self._send(dev, out)

    @callback
    def _send(self, dev: str, items: dict[str, str]) -> None:
        if self.hass.services.has_service("esphome", device_service(dev)):
            self.hass.async_create_background_task(self._async_send(dev, items), f"haus_display_{dev}")

    async def _async_send(self, dev: str, items: dict[str, str]) -> None:
        for k, v in items.items():
            try:
                await self.hass.services.async_call("esphome", device_service(dev), {"bereich": k, "daten": v}, blocking=True)
            except Exception as err:  # noqa: BLE001 – Gerät offline: beim nächsten Verbinden kommt alles neu
                _LOGGER.debug("Display-Gerät %s nicht erreichbar: %s", dev, err)
                self._sent.pop(dev, None)
                return

    def _notify(self) -> None:
        for cb in list(self._listeners):
            cb()

    # ---------- PIN ----------
    def _pin_kind(self, d: dict, ziel: str) -> str | None:
        """Schutzart eines Tipps: Tür öffnen, Alarm aus, Abwesend/Urlaub (pin.py)."""
        if ziel == "klingel:tuer":
            return "door"
        if ziel.startswith("wert:"):
            return self._pin_kind(d, ziel[5:].rsplit(":", 1)[0])
        if ziel.startswith("modus:"):
            return mode_kind(self._mode(), ziel[6:])
        eid = ""
        try:
            if ziel.startswith("kachel:"):
                key = d["tiles"][int(ziel[7:])]
                eid = key[7:] if key.startswith("entity:") else ""
            elif ziel.startswith("eigen:"):
                _p, pi, ki = ziel.split(":")
                eid = self.pages(d)[int(pi)]["tiles"][int(ki)]["entity"]
        except (ValueError, IndexError, KeyError):
            return None
        if eid and eid == self.mode_entity():
            return mode_kind(self._mode(), self._mode_target())
        if eid.startswith("lock.") and (st := self.hass.states.get(eid)) is not None and st.state == "locked":
            return "door"
        return None

    def locked_note(self, did: str) -> dict | None:
        until, what = self._locked.get(did, (0.0, ""))
        if until <= time.time():
            self._locked.pop(did, None)
            return None
        return {"i": "lock", "f": C_WARM, "n": f"{what}: mit PIN geschützt", "s": "Am Display, Wandpanel oder Handy mit PIN freigeben",
                "knopf": "", "ziel": ""}

    def pin_ask(self, did: str) -> dict | None:
        """Bereich `pin`: offene PIN-Abfrage des Displays (Tastenfeld) oder None."""
        req = self._pin_ask.get(did)
        if req is None:
            return None
        if req["bis"] <= time.time():
            self._pin_ask.pop(did, None)
            return None
        return {"n": req["n"], "t": req["t"], "k": req["k"], "f": req["f"]}

    def _pin_wait_txt(self, wait: int) -> str:
        return f"Zu viele Versuche – noch {wait} s gesperrt"

    def _pin_new_key(self, req: dict) -> None:
        req["k"] = "".join(secrets.choice("0123456789") for _ in range(PIN_KEY_LEN))

    def _pin_start(self, d: dict, did: str, ziel: str, kind: str) -> None:
        """Geschützter Tipp: Tastenfeld am Display öffnen (neue Firmware), ältere zeigen den Hinweis."""
        self._pin_n += 1
        wait = self._pin_throttle.locked_for(f"display:{d['id']}")
        req = {"n": self._pin_n, "t": PIN_TXT.get(kind, "Aktion"), "f": self._pin_wait_txt(wait) if wait else "",
               "ziel": ziel, "did": did, "bis": time.time() + PIN_ASK_S}
        self._pin_new_key(req)
        self._pin_ask[d["id"]] = req
        self._locked[d["id"]] = (time.time() + LOCKED_NOTE_S, req["t"])
        _LOGGER.info("Display %s: %s braucht die PIN", did, ziel)
        self.update()
        async_call_later(self.hass, LOCKED_NOTE_S + 0.5, callback(lambda _now: self.update()))
        async_call_later(self.hass, PIN_ASK_S + 0.5, callback(lambda _now: self.update()))

    async def _pin_answer(self, d: dict, code: str) -> None:
        """Ziel `pin:<code>` vom Tastenfeld; leer = abgebrochen. Ziffer = (PIN-Ziffer + Schlüsselziffer) mod 10."""
        did = d["id"]
        req = self._pin_ask.get(did)
        if req is None or req["bis"] <= time.time():
            self._pin_ask.pop(did, None)
            self.update()
            return
        if not code:
            self._pin_ask.pop(did, None)
            self._locked.pop(did, None)
            self.update()
            return
        src = f"display:{did}"
        if wait := self._pin_throttle.locked_for(src):
            req["f"] = self._pin_wait_txt(wait)
        else:
            key = req["k"]
            pin = "".join(str((int(c) - int(key[i])) % 10) for i, c in enumerate(code)) \
                if code.isdigit() and len(code) <= len(key) else ""
            ok = bool(pin) and await self.hass.async_add_executor_job(verify, self.monitor.book.pin, pin)
            if ok:
                self._pin_throttle.ok(src)
                self._unlocked[did] = time.time() + PIN_UNLOCK_S
                self._pin_ask.pop(did, None)
                self._locked.pop(did, None)
                self.update()
                await self._tap(req["did"], req["ziel"])
                return
            self._pin_throttle.fail(src)
            wait = self._pin_throttle.locked_for(src)
            req["f"] = self._pin_wait_txt(wait) if wait else "Falsche PIN"
            _LOGGER.info("Display %s: falsche PIN", req["did"])
        # neuer Schlüssel je Versuch: Das Tastenfeld leert sich und zeigt den Fehler
        self._pin_new_key(req)
        req["bis"] = time.time() + PIN_ASK_S
        self.update()
        if wait:
            async_call_later(self.hass, min(wait, PIN_LOCK_S) + 0.5, callback(lambda _now: self._pin_unlock_txt(did)))

    @callback
    def _pin_unlock_txt(self, did: str) -> None:
        """Sperre vorbei: Fehlertext im offenen Tastenfeld entfernen."""
        if (req := self._pin_ask.get(did)) and not self._pin_throttle.locked_for(f"display:{did}"):
            req["f"] = ""
            self._pin_new_key(req)
            self.update()

    # ---------- Tippen ----------
    async def async_tap(self, call: ServiceCall) -> None:
        await self._tap(str(call.data.get("display", "")), str(call.data.get("ziel", "")))

    async def _tap(self, did: str, ziel: str) -> None:
        # Firmware ab 0.2 meldet ihren Gerätenamen, 0.1 die Kennung
        d = next((x for x in self.displays if x["id"] == did), None) or next((x for x in self.displays if did and x.get("device") == did), None)
        if ziel == "hallo":
            self.hello[did] = time.time()
            if d is not None and d.get("device") == did:
                self._sent.pop(did, None)
                self._push()
            elif d is None and DEVICE_RE.match(did):
                self._send(did, {"protokoll": ""})
            return
        if d is None:
            _LOGGER.warning("Display %s ist nicht eingerichtet", did)
            return
        if ziel.startswith("pin:"):
            await self._pin_answer(d, ziel[4:])
            return
        if (kind := self._pin_kind(d, ziel)) and pin_needs(self.layout.get("pin") or {}, kind, True) \
                and self.monitor.book.pin.get("hash") and self._unlocked.get(d["id"], 0.0) <= time.time():
            # Mit PIN geschützt: nicht ausführen, sondern das Tastenfeld am Display öffnen (bzw. Hinweis bei alter Firmware)
            self._pin_start(d, did, ziel, kind)
            return
        if ziel.startswith("gn:") or ziel == "gn_alle":
            items = self.check_items("nacht")
            pick = items if ziel == "gn_alle" else [x for x in items if x["eid"] == ziel[3:]]
            for x in pick:
                if x["act"]:
                    domain, service, _lbl = x["act"]
                    try:
                        await self.hass.services.async_call(domain, service, {"entity_id": x["eid"]}, blocking=False)
                    except Exception as err:  # noqa: BLE001 – die übrigen Punkte trotzdem schließen
                        _LOGGER.warning("Display %s: %s nicht ausgeführt: %s", did, x["eid"], err)
        elif ziel.startswith("modus:") and ziel[6:] in MODE_INFO:
            self.monitor.house.set_mode(ziel[6:], f"Display {d['name']}", "display")
        elif ziel.startswith("kachel:"):
            try:
                key = d["tiles"][int(ziel[7:])]
            except (ValueError, IndexError):
                return
            if key == "lueftung" and (vt := self.vent_target()):
                try:
                    await self.hass.services.async_call("select", "select_option", {"entity_id": vt[0], "option": vt[1]}, blocking=False)
                except Exception as err:  # noqa: BLE001
                    _LOGGER.warning("Display %s: Lüftung nicht umgestellt: %s", did, err)
            if key.startswith("entity:") and (svc := tap_service(key[7:], self.hass.states.get(key[7:]))):
                try:
                    await self.hass.services.async_call(*svc, {"entity_id": key[7:]}, blocking=False)
                except Exception as err:  # noqa: BLE001 – ein falscher Tipp soll die Integration nicht stören
                    _LOGGER.warning("Display %s: %s nicht geschaltet: %s", did, key[7:], err)
        elif ziel.startswith("eigen:"):
            try:
                _p, pi, ki = ziel.split(":")
                eid = self.pages(d)[int(pi)]["tiles"][int(ki)]["entity"]
            except (ValueError, IndexError, KeyError):
                return
            if eid == self.mode_entity():
                self.monitor.house.set_mode(self._mode_target(), f"Display {d['name']}", "display")
            elif svc := tap_service(eid, self.hass.states.get(eid)):
                try:
                    await self.hass.services.async_call(*svc, {"entity_id": eid}, blocking=False)
                except Exception as err:  # noqa: BLE001
                    _LOGGER.warning("Display %s: %s nicht geschaltet: %s", did, eid, err)
        elif ziel.startswith("wert:"):
            # Helligkeit bzw. Rollo-Position vom Regler (langer Druck auf eine Kachel): wert:<kachel:N|eigen:p:k>:<0–100>
            try:
                inner, raw = ziel[5:].rsplit(":", 1)
                v = max(0, min(100, int(raw)))
                if inner.startswith("kachel:"):
                    key = d["tiles"][int(inner[7:])]
                    eid = key[7:] if key.startswith("entity:") else ""
                else:
                    _p, pi, ki = inner.split(":")
                    eid = self.pages(d)[int(pi)]["tiles"][int(ki)]["entity"]
            except (ValueError, IndexError, KeyError):
                return
            info = stell_info(self.hass.states.get(eid))
            if info is None:
                return
            if info[1] == "hell":
                call = ("light", "turn_on", {"entity_id": eid, "brightness_pct": v}) if v > 0 else ("light", "turn_off", {"entity_id": eid})
            else:
                call = ("cover", "set_cover_position", {"entity_id": eid, "position": v})
            try:
                await self.hass.services.async_call(*call, blocking=False)
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Display %s: %s nicht gestellt: %s", did, eid, err)
        elif ziel == "klingel:tuer" and self.ring:
            try:
                await self._open_door()
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Display %s: Tür öffnen fehlgeschlagen: %s", did, err)
                return
            self.ring["offen"] = True
            self._ring_until(BELL_AFTER_DOOR)
            self.update()
            return
        elif ziel.startswith(("alarm:ok:", "alarm:stumm:")):
            # Alarm-Vollbild: genau die angezeigte Meldung quittieren bzw. 1 h stummschalten (wie im Panel)
            act, key = ziel[6:].split(":", 1)
            if self.monitor.book.alarms.get(key) is not None:
                self.monitor.async_action(key, "ack" if act == "ok" else "mute", f"Display {d['name']}", 60 if act == "stumm" else None)
        elif ziel.startswith("popup:ok:"):
            # Popup mit „OK“ geschlossen: nächstes zeigen; ein fertiges Gerät quittieren wie „OK“ in der Hinweiszeile
            q = self._popups.get(d["id"]) or []
            hit = next((p for p in q if str(p["n"]) == ziel[9:]), None)
            if hit is None:
                return
            q.remove(hit)
            if hit["key"].startswith("g:"):
                self.monitor.appliances.ack(hit["key"][2:])
            self.update()
            return
        elif ziel == "geraet_ok":
            for r in self.monitor.appliances.snapshot():
                if r.get("state") == "fertig":
                    self.monitor.appliances.ack(r["id"])
        self.schedule(0.5)
