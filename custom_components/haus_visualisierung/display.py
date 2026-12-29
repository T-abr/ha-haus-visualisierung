"""Wanddisplays (z. B. 4-Zoll-ESP32-S3 mit ESPHome): Inhalte fertig gerechnet als Entität je Display.

Das Display ist ein Client der Visualisierung: Seiten, Kacheln und Helligkeit stehen in den Einstellungen
(Reiter „Displays“, Schlüssel ``displays`` im Layout). Für jedes Display gibt es ``sensor.haus_display_<id>``;
die Attribute sind kurze JSON-Texte, die die Firmware nur noch anzeigt (Texte, Farben, Icons schon formatiert).
Tippen meldet das Display über den Dienst ``haus_visualisierung.display_tap``.

Ab Firmware 0.2 kennt das Gerät seine Kennung nicht mehr: Ein Display hat in den Einstellungen ein Gerät (``device``,
ESPHome-Name wie ``haus-display-a1b2c3``), und die Inhalte gehen per API-Aktion ``esphome.<gerät>_haus_daten``
ans Gerät (nur geänderte Bereiche; nach „hallo“ vom Gerät oder neuer Verbindung alles). Einrichten und Übernehmen
der Geräte: ``display_setup.py``.

Aufteilung: Hier stehen Schnittstelle (``PROTOCOL``, ``DISPLAY_ICONS``), Konstanten, Formatier-Hilfen und das Bereinigen
der Einstellungen. ``display_hub.py`` (``DisplayHub``: Auslöser, Push) mit den Mixins ``display_daten.py``,
``display_inhalte.py``, ``display_regler.py``, ``display_meldungen.py`` und ``display_tippen.py`` rechnet die Inhalte.

Die Schnittstelle ist versioniert (``PROTOCOL``) und in ``DISPLAY_PROTOKOLL.md`` beschrieben; die Firmware liegt im
Repository ha-haus-display. Neue Felder dürfen hinzukommen, ohne die Version zu erhöhen; Umbenennen oder Entfernen
erhöht sie.
"""

from __future__ import annotations

import json
import re
from typing import Any

from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er

from .alerts import UNAV, is_on, num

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
    "musik": "Musik",
}
PAGES = ("start", "energie", "laden", "wetter", "klima", "haus", "termine", "einkauf", "musik")
STARTSEITEN = ("kacheln", "regler")  # Aufbau der Startseite: vier Kacheln oder Regler des Raums (Bereich „raum“)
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
TERMINE_ROWS = 8        # Zeilen der Seite „Heute“ (bis Firmware 0.11.0 „Termine“)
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
    if domain == "media_player" and st is not None and st.state in ("playing", "paused", "buffering"):
        return ("media_player", "media_play_pause")
    if domain == "lock":
        return ("lock", "lock" if st and st.state != "locked" else "unlock")
    if domain in PRESS:
        return PRESS[domain]
    if domain in TOGGLE_DOMAINS:
        return ("homeassistant", "toggle")
    return None


# Symbole, die die Firmware kennt (tools/icons.txt im Repository ha-haus-display); andere zeigt sie als „?“
def stell_info(st: State | None) -> tuple[int, str] | None:
    """Stellbar per langem Tippen am Display? (Wert 0–100, "hell" für dimmbares Licht, "pos" für Rollos mit Position,
    "vol" für die Lautstärke eines Media-Players)."""
    if st is None or st.state in UNAV:
        return None
    if st.domain == "light":
        modes = st.attributes.get("supported_color_modes") or []
        if not any(m != "onoff" for m in modes) and st.attributes.get("brightness") is None:
            return None
        b = st.attributes.get("brightness")
        return (round(b / 255 * 100) if st.state == "on" and isinstance(b, (int, float)) else 0), "hell"
    if st.domain == "media_player" and int(st.attributes.get("supported_features") or 0) & 4:  # VOLUME_SET
        v = st.attributes.get("volume_level")
        return (round(float(v) * 100), "vol") if isinstance(v, (int, float)) and st.state != "off" else None
    if st.domain == "cover" and int(st.attributes.get("supported_features") or 0) & 4:  # SET_POSITION
        pos = st.attributes.get("current_position")
        return (int(pos) if isinstance(pos, (int, float)) else (0 if st.state == "closed" else 100)), "pos"
    return None


DISPLAY_ICONS = frozenset({
    "air-conditioner", "airplane", "alarm-light", "alert", "alert-circle", "arrow-left", "battery", "battery-70",
    "bed", "bell", "bell-alert", "biohazard", "blinds", "bottle-wine-outline", "calendar", "calendar-clock", "car",
    "cart", "cctv", "ceiling-light", "chart-bar", "chart-donut", "check", "check-circle-outline", "circle-outline",
    "close", "coffee", "currency-eur", "desk-lamp", "door", "door-closed", "door-open", "doorbell-video", "dots-horizontal", "eye",
    "fan", "fan-off", "fire", "flash", "floor-lamp", "flower", "garage", "garage-open-variant", "gate", "gauge",
    "gesture-tap-button", "heat-pump", "help-circle-outline", "home", "home-account", "home-export-outline",
    "home-lightning-bolt", "home-thermometer", "home-variant", "information-outline", "lamp", "lan-disconnect",
    "leaf", "led-strip-variant", "lightbulb", "lightbulb-group", "lightbulb-on", "lightbulb-outline",
    "lightning-bolt", "lock", "lock-alert", "lock-open", "lock-open-variant", "minus", "molecule-co2", "motion-sensor",
    "music", "newspaper-variant-outline", "palette", "pause", "play", "plus", "pool", "power", "power-plug",
    "power-plug-outline", "power-socket-eu", "radiator", "recycle", "robot-vacuum", "script-text", "shield-check",
    "shield-home", "shield-lock", "shower", "silverware-fork-knife", "skip-next", "skip-previous", "snowflake",
    "sofa", "sofa-outline", "solar-power-variant", "speaker", "speaker-multiple", "speaker-play", "sprinkler", "star", "string-lights",
    "swap-horizontal", "television", "thermometer", "thermostat", "toggle-switch", "toggle-switch-off-outline",
    "transmission-tower", "trash-can-outline", "tree-outline", "update", "view-dashboard", "volume-high",
    "volume-low", "volume-off", "washing-machine", "water", "water-percent", "weather-cloudy", "weather-fog",
    "weather-hail", "weather-lightning", "weather-lightning-rainy", "weather-night", "weather-partly-cloudy",
    "weather-pouring", "weather-rainy", "weather-snowy", "weather-snowy-rainy", "weather-sunny", "weather-windy",
    "weather-windy-variant", "window-closed", "window-open-variant", "window-shutter", "window-shutter-open"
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


def sanitize_np(raw: Any) -> dict:
    """Einstellungen des NSPanels: Garagentor, Torkontakt, Sirene, was die beiden Tasten schalten, Töne, Lautstärke."""
    r = raw if isinstance(raw, dict) else {}

    def ent(k: str) -> str:
        v = r.get(k)
        return v if isinstance(v, str) and ENTITY_RE.match(v) else ""

    laut = r.get("laut")
    laut = int(min(max(laut, 10), 100)) if isinstance(laut, (int, float)) and not isinstance(laut, bool) else 100
    return {"tor": ent("tor"), "kontakt": ent("kontakt"), "sirene": ent("sirene"), "taste_l": ent("taste_l"),
            "taste_r": ent("taste_r"), "toene": r.get("toene", True) is not False, "klick": r.get("klick", True) is not False,
            "laut": laut}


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
            # Dock wie am Handy: feste Plätze (3–5), übrige Seiten unter „Mehr“; `dock` = Seite je Platz (Rest automatisch)
            "dock_n": _int("dock_n", 3, 5, 4),
            "dock": [k for k in dict.fromkeys(d.get("dock") if isinstance(d.get("dock"), list) else [])
                     if isinstance(k, str) and (k in pages or re.match(r"^eigen:[0-2]$", k))][:5],
            "tiles": tiles,
            "start": d["start"] if d.get("start") in STARTSEITEN else STARTSEITEN[0],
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
            # Sonoff NSPanel als Alarm-Panel (display_nspanel.py): ergibt sich aus dem Gerät haus-nspanel-…
            "typ": "nspanel" if dev.startswith("haus-nspanel") or (not dev and d.get("typ") == "nspanel") else "",
            "np": sanitize_np(d.get("np")),
        })
    return out


def _dumps(v: Any) -> str:
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"))
