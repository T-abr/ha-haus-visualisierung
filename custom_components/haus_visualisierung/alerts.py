"""Warnungen im Hintergrund auswerten und als Push-Benachrichtigung verschicken.

Die Regeln stehen nur hier: feste Regeln (Fenster, Fenster beim Heizen, Melder, Schloss, Garagentor,
Batterien, offline, Schimmelrisiko, Kühlgerät, Frost, Hitze, Briefkasten, Geräte, Wartung, Wetter, Grundlast und
PV-Ertrag über energiewacht.py, veraltete Standorte über standort.py, Ladeplan über wallbox.py) und eigene Regeln. Das Panel, das Wandpanel
und die Displays zeigen die aktiven Meldungen nur an (Alarmmanager-Abo, alarms.py). So kommen Meldungen
auch an, wenn kein Panel offen ist.
"""

from __future__ import annotations

import contextlib
import logging
import math
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.persistent_notification import (
    async_create as pn_create,
)
from homeassistant.components.persistent_notification import (
    async_dismiss as pn_dismiss,
)
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED, EVENT_STATE_CHANGED
from homeassistant.core import Event, HomeAssistant, State, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.helpers.event import async_call_later

from .actions import ActionRunner
from .appliances import ApplianceTracker
from .briefkasten import Mailbox, post_sensors
from .alarms import ACKED, MUTED, AlarmBook
from .energiewacht import EnergieWacht
from .heizanalyse import HeizAnalyse
from homeassistant.util import dt as dt_util

from .akku import AkkuLader
from .aufwachen import Aufwachen
from .const import BUILTIN_MODES, DOMAIN, HOUSE_MODE_NAMES, HOUSE_MODES, PANEL_URL_PATH
from .erkennung import labelled
from .kameras import cam_alerts, cam_entities, cam_watch
from .lueftung import is_cw300, vent_alerts, vent_entities
from .luft import AirWatch, air_alert_detail, air_cfg, room_co2
from .maintenance import CW300, counter, task_due
from .heimkommen import Heimkommen
from .verkehr import Verkehr
from .mode import HouseMode
from .alarmanlage import Alarmanlage
from .saugroboter import Saugroboter
from .startklar import ACT_HEAT, KEY_ASK, KEY_FAIL
from .standort import ACT_AWAY, ACT_HOME, Standorte
from .wallbox import Ladeplan
from .personen import Empfaenger, quiet_payload
from .takt import takt
from .gewohnheiten import Gewohnheiten
from .presence import PresenceSimulator
from .temperaturen import FROST_RE, TempWatch, fridge_sensors
from .solarertrag import Solarertrag
from .warmwasser import Warmwasser
from .wasser import FlowWatch, water_meters
from .weather import WeatherWatch

EVENT_NOTIFY_ACTION = "mobile_app_notification_action"
ACT_ACK, ACT_MUTE, ACT_LOCK = "HV_ACK_", "HV_MUTE_", "HV_LOCK_"

_LOGGER = logging.getLogger(__name__)

CONTACT_DC = {"door", "window", "garage_door", "opening"}
PRESENCE_DC = {"motion", "occupancy", "presence"}
SAFETY_DC = {"smoke", "gas", "moisture", "carbon_monoxide", "safety", "tamper", "problem", "heat"}
ROOM_SENSOR_DC = {
    "temperature", "humidity", "illuminance", "carbon_dioxide", "pm25", "pm10",
    "volatile_organic_compounds", "volatile_organic_compounds_parts", "pressure",
    "atmospheric_pressure", "moisture",
}
ENERGY_DC = {"power", "energy", "current", "voltage", "power_factor", "apparent_power", "reactive_power"}
UNAV = {"unavailable", "unknown"}
STATELESS = {"scene", "button", "input_button", "event"}
OUTDOOR_RE = re.compile(r"(au(ß|ss)en|garten|drau(ß|ss)en|outdoor|grundst(ü|ue)ck)", re.IGNORECASE)
# Fühler im Wintergarten oder Gartenhaus messen nicht die Außentemperatur (wie NOT_OUTDOOR_SENSOR_RE im Frontend)
NOT_OUTDOOR_SENSOR_RE = re.compile(r"(winter ?garten|garten ?haus|gartenh(ü|ue)tte)", re.IGNORECASE)
# Technische Fühler zählen nicht als Raumtemperatur, auch nicht Kühl- und Gefriergeräte (wie TECH_RE im Frontend)
TECH_RE = re.compile(r"(vorlauf|r(ü|ue)cklauf|speicher|puffer|kessel|kamin|solar|kollektor|boiler|warmwasser|abgas|cpu"
                     r"|k(ü|ue)hlschrank|k(ü|ue)hltruhe|gefrier|tiefk(ü|ue)hl|fridge|freezer)", re.IGNORECASE)
LEVEL_ORDER = {"alarm": 3, "warn": 2, "info": 1}
LEVEL_NAME = {"alarm": "Alarm", "warn": "Warnung", "info": "Hinweis"}
BATT_ICON = "mdi:battery-alert-variant-outline"
# Zustände, in denen die Alarmanlage für Türen und Bewegung zuständig ist (Meldungen gebündelt, siehe _anlage_buendeln)
ANLAGE_ZUSTAENDIG = ("arming", "pending", "triggered")


def _mdi(icon: str | None) -> str:
    """Symbolname fürs Panel: „mdi:“ ergänzen, falls es fehlt."""
    if not icon:
        return ""
    return icon if ":" in icon else f"mdi:{icon}"


def is_on(st: State | None) -> bool:
    if st is None:
        return False
    d, s = st.domain, st.state
    if d == "cover":
        return s not in ("closed", *UNAV)
    if d == "media_player":
        return s == "playing"
    if d == "lock":
        return s in ("unlocked", "open")
    if d in ("climate", "water_heater"):
        return s not in ("off", *UNAV)
    if d == "alarm_control_panel":
        return s == "triggered"
    if d in ("vacuum", "lawn_mower"):
        return s in ("cleaning", "mowing", "returning")
    if d == "valve":
        return s == "open"
    return s == "on"


def is_unav(st: State | None) -> bool:
    if st is None:
        return True
    return st.state == "unavailable" or (st.state == "unknown" and st.domain not in STATELESS)


def num(st: State | None) -> float | None:
    if st is None:
        return None
    try:
        return float(st.state)
    except (TypeError, ValueError):
        return None


def fmt(st: State) -> str:
    unit = st.attributes.get("unit_of_measurement")
    v = num(st)
    if v is not None:
        txt = f"{v:.1f}".rstrip("0").rstrip(".").replace(".", ",")
        return f"{txt} {unit}" if unit else txt
    return {"on": "an", "off": "aus", "unavailable": "nicht erreichbar", "unknown": "unbekannt"}.get(st.state, st.state)


def classify(eid: str, st: State, layout: dict, pinned: bool) -> str | None:
    """Wie classify() im Panel."""
    d = eid.split(".", 1)[0]
    dc = st.attributes.get("device_class") or ""
    if d == "light":
        return "light"
    if d == "cover":
        return "cover"
    if d in ("climate", "water_heater", "humidifier"):
        return "climate"
    if d in ("fan", "switch", "input_boolean"):
        return "switch"
    if d == "media_player":
        return "media"
    if d == "lock":
        return "lock"
    if d == "camera":
        return "camera"
    if d in ("scene", "script"):
        return "scene"
    if d in ("alarm_control_panel", "siren"):
        return "safety"
    if d in ("vacuum", "lawn_mower"):
        return "device"
    if d == "binary_sensor":
        if dc == "battery":
            return "battery"
        if dc in CONTACT_DC:
            return "contact"
        if dc in PRESENCE_DC:
            return "presence"
        if dc in SAFETY_DC:
            return "safety"
        return "sensor" if pinned else None
    if d == "sensor":
        if dc == "battery":
            return "battery"
        if dc in ROOM_SENSOR_DC:
            return "sensor"
        if dc in ENERGY_DC:
            return "energy" if layout.get("show_energy_sensors") else ("sensor" if pinned else None)
        return "sensor" if pinned else None
    if d in ("select", "input_select", "number", "input_number", "button", "input_button", "valve"):
        return "other" if (layout.get("show_other") or pinned) else None
    return "other" if pinned else None


# Feuchte: Magnus-Formel über Wasser (Sonntag 1990) – dieselben Formeln wie im Panel
MAG_A, MAG_B, MOLD_HYST = 17.62, 243.12, 3


def dew_point(t: float | None, rh: float | None) -> float | None:
    if t is None or rh is None or rh <= 0:
        return None
    g = math.log(min(rh, 100) / 100) + MAG_A * t / (MAG_B + t)
    return MAG_B * g / (MAG_A - g)


def abs_hum(t: float | None, rh: float | None) -> float | None:
    """Absolute Feuchte in g/m³."""
    if t is None or rh is None or rh < 0:
        return None
    return 216.7 * (min(rh, 100) / 100) * 6.112 * math.exp(MAG_A * t / (MAG_B + t)) / (273.15 + t)


def vent_advice(t_in: float | None, rh_in: float | None, t_out: float | None, rh_out: float | None) -> str | None:
    """gut (lohnt sich), wenig oder nicht (draußen feuchter) – nach absoluter Feuchte."""
    a, b = abs_hum(t_in, rh_in), abs_hum(t_out, rh_out)
    if a is None or b is None:
        return None
    d = a - b
    return "gut" if d >= 2 else "wenig" if d >= 0.5 else "nicht"


def _de(v: float, digits: int) -> str:
    return f"{v:.{digits}f}".replace(".", ",")


@dataclass
class Alert:
    key: str
    level: str
    title: str
    detail: str = ""
    path: str = "sicherheit"   # Ziel der Push-Nachricht
    # Nur fürs Panel: Symbol (leer = Symbol der Entität), Entität, Ziel im Panel (leer = Details der Entität)
    # und wie das Panel den Untertitel live bildet: "state" Zustand, "since" „seit …“, "ago" „vor …“ (leer = detail)
    icon: str = ""
    eid: str = ""
    to: str = ""
    fmt: str = ""
    ts: float = 0              # Zeitpunkt für "since"/"ago" (0 = letzte Änderung der Entität)
    # Still: nur im Alarmbuch, ohne Push, Aktionen und Eskalation (Tür/Bewegung, solange die Alarmanlage zuständig ist)
    still: bool = False


@dataclass
class _Room:
    area_id: str
    name: str
    groups: dict[str, list[str]]
    temp_id: str | None = None
    hum_id: str | None = None
    co2_id: str | None = None
    indoor: bool = True
    frost: bool = False        # frostgefährdet (Garage, Keller … oder Label „Haus Frost“), Regel „Frostgefahr“


class AlertMonitor:
    """Beobachtet die beteiligten Entitäten und meldet neue bzw. behobene Warnungen."""

    def __init__(self, hass: HomeAssistant, store) -> None:
        self.hass = hass
        self.store = store
        self._unsubs: list[Callable[[], None]] = []
        self._watch: set[str] = set()
        self._rooms: list[_Room] = []
        self._area_of: dict[str, _Room] = {}
        self._batteries: list[str] = []
        self._panels: list[str] = []
        self._all: set[str] = set()
        self._detected: dict[str, list[str]] = {}  # feste Regel → automatisch erkannte Sensoren
        self._active: dict[str, Alert] = {}
        self._ruht: set[str] = set()  # Schlüssel, deren Regel nur gerade ruht (evaluate → AlarmBook.sync)
        self._nach_auswertung: list[Callable[[], None]] = []  # eigene Entitäten (entitaeten.py)
        self._mold: dict[str, dict] = {}  # area_id bzw. ergänzter Fühler → {"since": Zeitpunkt über der Grenze, "on": gemeldet}
        self._outdoor: dict[str, str] = {}
        self._vent: dict[str, str] = {}  # Lüftungsanlage (lueftung.py): Schlüssel → Entität
        self._cams: dict = {}  # Kameras (kameras.py; UniFi Protect oder allgemein): Kameras, Festplatten …
        self._last_sent: dict[str, float] = {}
        self._still: set[str] = set()  # still aufgetretene Meldungen: kein Push, keine Aktion, keine Eskalation
        self._sent_to: dict[str, list[str]] = {}  # Meldung → Ziele, die sie bekommen haben (für Entwarnen/Entfernen)
        self._baseline_done = False
        self._eval_pending: Callable[[], None] | None = None
        self._rebuild_due = False
        self.sent: list[dict] = []  # zuletzt verschickte Meldungen (für Status/Tests)
        self.book = AlarmBook(hass)
        self.house = HouseMode(hass, self)
        self.anlage = Alarmanlage(hass, self)
        self.sauger = Saugroboter(hass, self)
        self.runner = ActionRunner(hass, self)
        self.sim = PresenceSimulator(hass, self)
        self.appliances = ApplianceTracker(hass, lambda: self.layout, self._schedule)
        self.weather = WeatherWatch(hass, self)
        self.akku = AkkuLader(hass, self._schedule)
        self.flow = FlowWatch()
        self.temps = TempWatch()
        self.post = Mailbox(hass, self._schedule)
        self._post_ids: set[str] = set()  # Einwurf- und Entnahme-Sensoren des Briefkastens
        self._post_clear: list[str] = []
        self.energie = EnergieWacht(hass, lambda: self.layout, self._schedule)
        self.heizung = HeizAnalyse(hass, self, self._schedule)
        self.ertrag = Solarertrag(hass, self)
        self.warmwasser = Warmwasser(hass, self, self._schedule)
        self.empfaenger = Empfaenger(hass, lambda: self.layout, lambda: self.house.mode)
        self.heim = Heimkommen(hass, self)
        self.standort = Standorte(hass, self)
        self.wallbox = Ladeplan(hass, self)
        self.wecken = Aufwachen(hass, self)
        self.gewohnheiten = Gewohnheiten(hass, self)
        self.verkehr = Verkehr(hass, self)
        self.air = AirWatch()

    # ---------- Lebenszyklus ----------
    async def async_start(self) -> None:
        hass = self.hass
        await self.book.async_load()
        await self.appliances.async_load()
        await self.post.async_load()
        await self.sauger.async_load()
        await self.sim.async_load()
        await self.standort.async_load()
        await self.wallbox.async_load()
        await self.wecken.async_load()
        await self.gewohnheiten.async_load()
        await self.ertrag.async_load()
        self.book.mode_info = self.house.status
        self.book.heim_info = self.heim.snapshot
        self.book.wege_info = self.heim.wege
        self.book.standort_info = self.standort.snapshot
        self.book.wallbox_info = self.wallbox.snapshot
        self.book.wecken_info = self.wecken.snapshot
        self.book.verkehr_info = self.verkehr.snapshot
        self.book.sauger_info = self.sauger.snapshot
        self.house.async_start()
        self.anlage.async_start()
        self.sauger.async_start()
        self.sim.async_start()
        self.heim.async_start()
        self.standort.async_start()
        self.wallbox.async_start()
        self.wecken.async_start()
        self.gewohnheiten.async_start()
        self.verkehr.async_start()
        self.akku.async_start()
        self._rebuild()
        self._unsubs.append(hass.bus.async_listen(EVENT_STATE_CHANGED, self._on_state))
        self._unsubs.append(hass.bus.async_listen(EVENT_NOTIFY_ACTION, self._on_notify_action))
        for evt in (er.EVENT_ENTITY_REGISTRY_UPDATED, dr.EVENT_DEVICE_REGISTRY_UPDATED, ar.EVENT_AREA_REGISTRY_UPDATED):
            self._unsubs.append(hass.bus.async_listen(evt, self._on_registry))
        self._unsubs.append(self.store.async_add_listener(lambda _l: self._on_registry(None)))
        if self.maintenance:
            self._unsubs.append(self.maintenance.async_add_listener(lambda _s: self._schedule()))
        self._unsubs.append(takt(hass).anmelden(self._on_tick))
        if hass.is_running:
            self._start_baseline()
        else:
            self._unsubs.append(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, self._on_started))

    @callback
    def async_stop(self) -> None:
        self.house.async_stop()
        self.anlage.async_stop()
        self.sauger.async_stop()
        self.sim.async_stop()
        self.heim.async_stop()
        self.standort.async_stop()
        self.wallbox.async_stop()
        self.wecken.async_stop()
        self.gewohnheiten.async_stop()
        self.verkehr.async_stop()
        self.akku.async_stop()
        for unsub in self._unsubs:
            with contextlib.suppress(Exception):
                unsub()
        self._unsubs.clear()
        if self._eval_pending:
            self._eval_pending()
            self._eval_pending = None

    @callback
    def _on_started(self, _event: Event) -> None:
        # Muss ein @callback sein: Eine einfache lambda führt Home Assistant in einem Hintergrund-Thread aus.
        # Dort brach der Start-Abgleich ab (Sensor-Update außerhalb der Event-Loop), und der Alarmmanager
        # wertete nach einem Neustart keine einzige Regel mehr aus.
        self._start_baseline()

    @callback
    def _start_baseline(self) -> None:
        # Nach dem Start: bestehende Warnungen still übernehmen (keine Push-Flut nach Neustart),
        # Alarme aber trotzdem melden.
        self._rebuild()
        self.appliances.update()
        self.weather.refresh(force=True)
        self.energie.refresh()
        self.heizung.refresh()
        self.ertrag.refresh()
        self.warmwasser.refresh()
        current = {a.key: a for a in self.evaluate()}
        self.book.sync(current, silent_new=True, ruht=self._ruht)
        for alert in current.values():
            if alert.still:
                self._still.add(alert.key)
            elif alert.level == "alarm":
                self._notify_new(alert)
        self._active = current
        self._baseline_done = True

    # ---------- Modell ----------
    @property
    def layout(self) -> dict:
        return self.store.data

    @callback
    def _rebuild(self) -> None:
        self._rebuild_due = False
        hass, layout = self.hass, self.layout
        ent_reg, dev_reg, area_reg = er.async_get(hass), dr.async_get(hass), ar.async_get(hass)
        hidden_areas = set(layout.get("hidden_areas", []))
        hide_labels = set(layout.get("hide_labels", []))
        hidden_ents = set(layout.get("hidden_entities", []))
        pinned_all = {e for lst in layout.get("pins", {}).values() for e in lst} | set(layout.get("favorites", []))
        rooms: dict[str, _Room] = {}
        batteries: list[str] = []
        for st in hass.states.async_all():
            eid = st.entity_id
            entry = ent_reg.async_get(eid)
            if entry is None:
                continue
            dc = st.attributes.get("device_class")
            is_batt = dc == "battery" and st.domain in ("sensor", "binary_sensor")
            pinned = eid in pinned_all
            if not pinned:
                if entry.hidden_by or (entry.entity_category and not is_batt) or eid in hidden_ents:
                    continue
                if entry.labels and set(entry.labels) & hide_labels:
                    continue
            area_id = entry.area_id
            if not area_id and entry.device_id and (dev := dev_reg.async_get(entry.device_id)):
                area_id = dev.area_id
            cat = classify(eid, st, layout, pinned)
            if cat is None:
                continue
            if cat == "battery":
                if not area_id or area_id not in hidden_areas:
                    batteries.append(eid)
                continue
            if not area_id or area_id in hidden_areas:
                continue
            area = area_reg.async_get_area(area_id)
            if area is None:
                continue
            room = rooms.setdefault(area_id, _Room(area_id, area.name, {}))
            room.groups.setdefault(cat, []).append(eid)
        floor_reg = fr.async_get(hass)
        outdoor_floors = set(layout.get("outdoor_floors", []))
        for room in rooms.values():
            area = area_reg.async_get_area(room.area_id)
            room.temp_id, room.hum_id = self._room_climate(room, area)
            room.co2_id = room_co2(hass.states.get, sorted(room.groups.get("sensor", []), key=self._sort_name))
            floor = floor_reg.async_get_floor(area.floor_id) if area and area.floor_id else None
            room.indoor = not OUTDOOR_RE.search(room.name) and not (area and "haus_aussen" in (area.labels or ())) and not (
                floor and (floor.floor_id in outdoor_floors or OUTDOOR_RE.search(floor.name))
            )
            room.frost = bool(FROST_RE.search(room.name)) or bool(area and "haus_frost" in (area.labels or ()))
        self._rooms = list(rooms.values())
        self._outdoor = self._find_outdoor()
        self._batteries = batteries
        self._area_of = {e: r for r in self._rooms for lst in r.groups.values() for e in lst}
        for b in batteries:
            entry = ent_reg.async_get(b)
            aid = entry.area_id if entry else None
            if not aid and entry and entry.device_id and (dev := dev_reg.async_get(entry.device_id)):
                aid = dev.area_id
            if aid in rooms:
                self._area_of[b] = rooms[aid]
        self._all = {e for r in self._rooms for lst in r.groups.values() for e in lst}
        rules = layout.get("alerts", {}).get("rules", [])
        self._panels = hass.states.async_entity_ids("alarm_control_panel")
        self._vent = vent_entities(hass)
        self._cams = cam_entities(hass, layout)
        self._detected = self._detect()
        self.post.clear_ids = self._post_clear
        self._post_ids = set(self.sensors("post")) | set(self._post_clear)
        # Ergänzte Sensoren der festen Regeln: Raum über die Registry, damit Name, Ziel und Heizen passen
        added = {e for c in (layout.get("alerts", {}).get("sensors") or {}).values() if isinstance(c, dict)
                 for e in (c.get("add") or []) if isinstance(e, str) and e}
        for e in added - set(self._area_of):
            entry = ent_reg.async_get(e)
            aid = entry.area_id if entry else None
            if not aid and entry and entry.device_id and (dev := dev_reg.async_get(entry.device_id)):
                aid = dev.area_id
            if aid in rooms:
                self._area_of[e] = rooms[aid]
        self.appliances.rebuild()
        self.wallbox.rebuild()
        self.sauger.rebuild()
        sauger = {e for i in self.sauger._dev.values() for k in ("fehler", "problem") for e in i[k]}
        self._watch = (sauger | self._all | set(batteries) | set(self._panels) | set(self._outdoor.values()) | added
                       | {r.get("entity") for r in rules if r.get("entity")} | self.appliances.watch | self.weather.watch()
                       | set(self.sensors("water_flow")) | self._post_ids
                       | {e for k in ("fridge", "frost", "heat") for e in self.sensors(k)}
                       | {e for k, e in self._vent.items() if k in ("storung_abluftlufter", "filter_wechseln")}
                       | cam_watch(self._cams))

    def _detect(self) -> dict[str, list[str]]:
        """Automatisch erkannte Sensoren je fester Regel (wie detectedSensors in modules/alarmsensoren.js)."""
        get = self.hass.states.get

        def group(cat: str) -> list[str]:
            return [e for r in self._rooms for e in r.groups.get(cat, [])]

        contacts = group("contact")
        inserts, self._post_clear = post_sensors(self.hass.states.async_all("binary_sensor"),
                                                 set(labelled(self.hass, "haus_briefkasten", ("binary_sensor",))))
        # Störung und Filter der Lüftung bzw. Festplatten von Protect meldet die eigene Regel
        vent = set(self._vent.values()) | set(self._cams.get("disks") or [])
        return {
            "contacts": contacts,
            "window_heating": contacts,
            # Geräteklasse „problem“: Lüftung und Protect-Festplatten haben eigene Regeln („Lüftung“, „Kameras“)
            "safety": [e for e in group("safety") if not e.startswith("alarm_control_panel.") and e not in vent],
            "locks": group("lock"),
            "garage": [e for e in group("cover") if (st := get(e)) and st.attributes.get("device_class") in ("garage", "gate")],
            "battery": list(self._batteries),
            "offline": sorted(self._all),
            "presence_away": group("presence"),
            "alarm_panel": list(self._panels),
            "mold": [r.hum_id for r in self._rooms if r.hum_id and r.indoor],
            "water_flow": water_meters(self.hass, self.layout),
            "fridge": fridge_sensors(self.hass.states.async_all("sensor"), set(labelled(self.hass, "haus_kuehlgeraet", ("sensor",)))),
            "frost": list(dict.fromkeys([r.temp_id for r in self._rooms if r.temp_id and r.frost]
                                        + labelled(self.hass, "haus_frost", ("sensor",)))),
            "heat": [r.temp_id for r in self._rooms if r.temp_id and r.indoor and not r.frost],
            "post": inserts,
        }

    def sensors(self, key: str) -> list[str]:
        """Sensoren, die eine feste Regel prüft: erkannte ohne abgewählte, dazu ergänzte (alerts.sensors)."""
        c = (self.layout.get("alerts", {}).get("sensors") or {}).get(key) or {}
        off = set(c.get("off") or [])
        out = [e for e in self._detected.get(key, []) if e not in off]
        out += [e for e in (c.get("add") or []) if isinstance(e, str) and e and e not in off]
        return list(dict.fromkeys(out))

    def _sort_name(self, e: str) -> str:
        st = self.hass.states.get(e)
        return str((st.attributes.get("friendly_name") if st else e) or e).lower()

    def _room_climate(self, room: _Room, area: Any) -> tuple[str | None, str | None]:
        """Temperatur- und Feuchtefühler des Raums – wie im Panel: Vorgabe des Bereichs, sonst der erste passende."""
        get = self.hass.states.get
        sensors = sorted(room.groups.get("sensor", []), key=self._sort_name)
        t_id = getattr(area, "temperature_entity_id", None) if area else None
        h_id = getattr(area, "humidity_entity_id", None) if area else None
        if not t_id or get(t_id) is None:
            t_id = next((e for e in sensors if (s := get(e)) and s.attributes.get("device_class") == "temperature"
                         and not TECH_RE.search(str(s.attributes.get("friendly_name") or e))
                         and ((v := num(s)) is None or v <= 35)), None)
        if not h_id or get(h_id) is None:
            h_id = next((e for e in sensors if (s := get(e)) and s.attributes.get("device_class") == "humidity"), None)
        return t_id, h_id

    def _find_outdoor(self) -> dict[str, str]:
        """Außen: Temperatur (Heizung → Außenfühler oder nach Namen), Feuchte nach Namen, sonst Wetter-Entität."""
        hass, layout = self.hass, self.layout
        out: dict[str, str] = {}
        pick = (layout.get("heating") or {}).get("outdoor")
        # Label „Haus Außen“ vor den Namen
        for e in labelled(hass, "haus_aussen", ("sensor",)):
            dc = (hass.states.get(e).attributes or {}).get("device_class")
            if dc in ("temperature", "humidity") and dc not in out:
                out[dc] = e
        for st in hass.states.async_all("sensor"):
            dc = st.attributes.get("device_class")
            label = f"{st.entity_id} {st.attributes.get('friendly_name') or ''}"
            if dc in ("temperature", "humidity") and dc not in out and OUTDOOR_RE.search(label) and not NOT_OUTDOOR_SENSOR_RE.search(label):
                out[dc] = st.entity_id
        if pick and hass.states.get(pick):
            out["temperature"] = pick
        weather = (layout.get("wallpanel") or {}).get("weather")
        if not weather or hass.states.get(weather) is None:
            weather = next(iter(hass.states.async_entity_ids("weather")), None)
        if weather:
            out["weather"] = weather
        return out

    def _outdoor_now(self) -> tuple[float | None, float | None]:
        get = self.hass.states.get
        t = num(get(self._outdoor.get("temperature", "")))
        rh = num(get(self._outdoor.get("humidity", "")))
        if (w := get(self._outdoor.get("weather", ""))) is not None:
            if t is None and isinstance(w.attributes.get("temperature"), (int, float)):
                t = float(w.attributes["temperature"])
            if rh is None and isinstance(w.attributes.get("humidity"), (int, float)):
                rh = float(w.attributes["humidity"])
        return t, rh

    def _mold_alerts(self, cfg: dict, now: float) -> list[Alert]:
        """Schimmelrisiko: Raumfeuchte ab der Grenze für mindestens … Minuten, Entwarnung 3 Punkte darunter.
        Bei offenem Fenster im Raum wird schon gelüftet: keine Meldung. Geprüft werden die gewählten Feuchtefühler:
        ein erkannter steht für seinen Raum (Schlüssel = Bereich), ein ergänzter für sich (Schlüssel = Entität)."""
        get = self.hass.states.get
        limit = cfg.get("mold_hum") or 65
        wait = cfg.get("mold_min", 30) * 60
        t_out, rh_out = self._outdoor_now()
        out: list[Alert] = []
        seen: set[str] = set()
        by_hum = {r.hum_id: r for r in self._rooms if r.hum_id and r.indoor}
        for hum in self.sensors("mold"):
            r = by_hum.get(hum) or self._area_of.get(hum)
            key = r.area_id if hum in by_hum else hum
            temp_id = r.temp_id if r else None
            rh, t = num(get(hum)), num(get(temp_id)) if temp_id else None
            prev = self._mold.get(key)
            active = bool(prev and prev["on"])
            if rh is None or not (rh >= limit or (active and rh > limit - MOLD_HYST)):
                continue
            since = prev["since"] if prev else now
            on = active or now - since >= wait
            self._mold[key] = {"since": since, "on": on}
            seen.add(key)
            if not on or (r and any(is_on(get(e)) for e in r.groups.get("contact", []))):
                continue
            dp = dew_point(t, rh)
            advice = vent_advice(t, rh, t_out, rh_out) if t is not None else None
            detail = f"{rh:.0f} %" + (f" bei {_de(t, 1)}°" if t is not None else "") + (f" · Taupunkt {_de(dp, 1)}°" if dp is not None else "")
            detail += " – draußen feuchter, besser heizen oder entfeuchten" if advice == "nicht" else " – jetzt lüften"
            path = f"raum/{r.area_id}" if r else ""
            out.append(Alert(f"mold:{key}", "warn", f"Schimmelrisiko · {r.name if r else self._name(hum)}", detail, path,
                             icon="mdi:water-alert", eid=hum, to=path))
        for area_id in [k for k in self._mold if k not in seen]:
            del self._mold[area_id]
        return out

    def _air_alerts(self, rule_on: bool, mode: str, now: float) -> list[Alert]:
        """Luftqualität (luft.py): Räume, deren CO₂ lange rot ist, als Hinweis; dazu die Kopplung an die Lüftung."""
        get = self.hass.states.get
        cfg = air_cfg(self.layout)
        rooms = {r.area_id: r for r in self._rooms if r.co2_id and r.indoor}
        red = self.air.update([(a, num(get(r.co2_id))) for a, r in rooms.items()], cfg, now)
        self.air.couple(self.hass, cfg, self._vent, bool(red), mode)
        out: list[Alert] = []
        if not rule_on:
            return out
        for area_id in sorted(red):
            r = rooms[area_id]
            v = num(get(r.co2_id))
            if v is None or any(is_on(get(e)) for e in r.groups.get("contact", [])):
                continue
            path = f"raum/{area_id}"
            out.append(Alert(f"luft:{area_id}", "info", f"Luft verbraucht · {r.name}", air_alert_detail(v), path,
                             icon="mdi:molecule-co2", eid=r.co2_id, to=path))
        return out

    @property
    def maintenance(self):
        return self.hass.data.get(DOMAIN, {}).get("maintenance")

    def _cw300_task(self) -> bool:
        """Filter der Lüftung (CW300 oder frei zugeordnet) als feste Wartungsaufgabe (dann meldet die Regel „Lüftung“ nur Störungen)."""
        cfg = self.layout.get("maintenance", {})
        return bool(cfg.get("enabled", True) and cfg.get("cw300", True) and self._vent.get("filter_laufzeit"))

    def _maint_alerts(self) -> list[Alert]:
        """Wartungsplaner: fällige Aufgaben als Hinweis (Seite Wartung), nach Zeit und/oder Betriebsstunden."""
        cfg = self.layout.get("maintenance", {})
        if not cfg.get("enabled", True) or not self.maintenance:
            return []
        get, state, today, out = self.hass.states.get, self.maintenance.data, dt_util.now().date(), []
        for t in cfg.get("tasks", []):
            due, text = task_due(t, state, today, get)
            if due:
                out.append(Alert(f"maint:{t['id']}", "info", f"Wartung fällig · {t.get('title') or 'Aufgabe'}", text, "wartung",
                                 icon=_mdi(t.get("icon")) or "mdi:wrench-clock", to="wartung"))
        if self._cw300_task():
            flag = get(self._vent.get("filter_wechseln", ""))
            run, limit = counter(get, self._vent["filter_laufzeit"]), counter(get, self._vent.get("filter_wechselintervall"))
            if (flag is not None and flag.state == "on") or (run is not None and limit and run >= limit):
                text = f"{run:.0f} h Laufzeit" if run is not None else "Wechselintervall erreicht"
                out.append(Alert(f"maint:{CW300}", "info", "Wartung fällig · Lüftungsfilter"
                                 + (" (CW300)" if is_cw300(self.hass, self._vent["filter_laufzeit"]) else ""), text, "wartung",
                                 icon="mdi:air-filter", to="wartung"))
        return out

    # ---------- Auswertung (wie evalAlerts im Panel) ----------
    def _name(self, eid: str) -> str:
        st = self.hass.states.get(eid)
        room = self._area_of.get(eid)
        name = (st.attributes.get("friendly_name") if st else None) or eid
        if room and name.lower().startswith(room.name.lower() + " ") and len(name) > len(room.name) + 1:
            name = name[len(room.name) + 1:]
        name = name[:1].upper() + name[1:]
        return f"{room.name} · {name}" if room else name

    def evaluate(self) -> list[Alert]:
        hass, layout = self.hass, self.layout
        cfg = layout.get("alerts", {})
        b = cfg.get("builtin", {})
        out: list[Alert] = []
        get = hass.states.get
        now = time.time()

        mode = self.house.mode
        self.sauger.update(now)  # Räume, in denen ein Saugroboter unterwegs ist (Bewegung dort still)

        def mode_ok(key: str) -> bool:
            modes = cfg.get("modes", {}).get(key) or BUILTIN_MODES.get(key) or HOUSE_MODES
            return mode in modes

        def minutes_since(st: State) -> float:
            return (now - st.last_changed.timestamp()) / 60

        def heating(room: _Room | None) -> bool:
            return bool(room) and any(
                (s := get(e)) is not None and s.attributes.get("hvac_action") == "heating"
                for e in room.groups.get("climate", [])
            )

        # „Erst melden nach … Minuten“ gilt für alle Meldungen über offene Fenster und Türen,
        # auch für „Fenster offen beim Heizen“, die in heizenden Räumen an ihre Stelle tritt.
        contacts_min = cfg.get("contacts_min", 0)

        def open_long(e: str) -> bool:
            st = get(e)
            return is_on(st) and minutes_since(st) >= contacts_min

        heat_contacts = self.sensors("window_heating")
        heat_set = set(heat_contacts)
        if b.get("contacts", True) and mode_ok("contacts"):
            for e in self.sensors("contacts"):
                if b.get("window_heating", True) and e in heat_set and heating(self._area_of.get(e)):
                    continue
                if open_long(e):
                    out.append(Alert(f"contact:{e}", "warn", f"{self._name(e)} offen", eid=e, fmt="since"))
        if b.get("window_heating", True) and mode_ok("window_heating"):
            for r in self._rooms:
                opened = [e for e in heat_contacts if self._area_of.get(e) is r and open_long(e)]
                if opened and heating(r):
                    names = ", ".join(self._name(e).split(" · ", 1)[-1] for e in opened)
                    out.append(Alert(f"heat:{r.area_id}", "warn", f"Fenster offen beim Heizen · {r.name}",
                                     f"{names} offen – Heizung läuft dagegen", f"raum/{r.area_id}",
                                     icon="mdi:radiator-disabled", to=f"raum/{r.area_id}"))
        if b.get("safety", True) and mode_ok("safety"):
            for e in self.sensors("safety"):
                if e.startswith("alarm_control_panel."):
                    continue  # eigene Regel „Alarmanlage ausgelöst“
                if is_on(get(e)):
                    out.append(Alert(f"safety:{e}", "alarm", self._name(e), "ausgelöst", eid=e, fmt="state"))
        if b.get("alarm_panel", True) and mode_ok("alarm_panel"):
            for e in self.sensors("alarm_panel"):
                st = get(e)
                if st and st.state == "triggered":
                    name = st.attributes.get("friendly_name") or e
                    out.append(Alert(f"alarmpanel:{e}", "alarm", f"{name} ausgelöst", "Alarmanlage", "alarme",
                                     icon="mdi:alarm-light", eid=e))
            # Scharfschalten fehlgeschlagen (Alarmo meldet offene Sensoren, falschen Code …): Warnung mit Push
            for e, f in self.anlage.fails().items():
                st = get(e)
                name = (st.attributes.get("friendly_name") if st else None) or e
                out.append(Alert(f"alarmfail:{e}", "warn", f"{name}: Scharfschalten fehlgeschlagen", self.anlage.fail_text(f),
                                 "sicherheit", icon="mdi:shield-alert-outline", eid=e, to="sicherheit", ts=f["ts"]))
        if b.get("presence_away", True) and mode_ok("presence_away"):
            for e in self.sensors("presence_away"):
                if is_on(get(e)):
                    r = self._area_of.get(e)
                    nm = self._name(e)
                    short = nm.split(" · ", 1)[-1].lower()
                    if r and any(w in short for w in ("beweg", "präsenz", "praesenz", "motion", "presence", "anwesen")):
                        nm = r.name
                    path = f"raum/{r.area_id}" if r else ""
                    a = Alert(f"presence:{e}", "alarm", f"{nm}: Bewegung erkannt",
                              f"während Hausmodus {HOUSE_MODE_NAMES.get(mode, mode.capitalize())}", path,
                              icon="mdi:motion-sensor", eid=e, to=path)
                    if r and self.sauger.stumm(r.area_id):
                        # Saugroboter fährt hier oder nebenan (Tür): nur still ins Alarmbuch
                        a.still, a.detail = True, "Saugroboter unterwegs – nur im Alarmbuch"
                    out.append(a)
        if b.get("locks", True) and mode_ok("locks"):
            for e in self.sensors("locks"):
                if is_on(get(e)):
                    out.append(Alert(f"lock:{e}", "warn", f"{self._name(e)} entriegelt", icon="mdi:lock-open-variant", eid=e, fmt="ago"))
        if b.get("garage", True) and mode_ok("garage"):
            for e in self.sensors("garage"):
                if is_on(get(e)):
                    out.append(Alert(f"garage:{e}", "warn", f"{self._name(e)} offen", eid=e, fmt="ago"))
        if b.get("battery", False) and mode_ok("battery"):
            limit = layout.get("battery_critical", 15)
            crit = []
            for e in self.sensors("battery"):
                st = get(e)
                if st is None:
                    continue
                if st.domain == "binary_sensor":
                    if is_on(st):
                        crit.append(e)
                elif (v := num(st)) is not None and v < limit:
                    crit.append(e)
            if len(crit) == 1:
                out.append(Alert("battery", "warn", f"{self._name(crit[0])} fast leer", fmt(get(crit[0])), "batterien",
                                 icon=BATT_ICON, to="batterien"))
            elif crit:
                out.append(Alert("battery", "warn", f"{len(crit)} Batterien fast leer", f"unter {limit} %", "batterien",
                                 icon=BATT_ICON, to="batterien"))
        if b.get("offline", False) and mode_ok("offline"):
            n = sum(1 for e in self.sensors("offline") if is_unav(get(e)))
            if n:
                out.append(Alert("offline", "info", f"{n} {'Gerät' if n == 1 else 'Geräte'} nicht erreichbar", path="", icon="mdi:lan-disconnect"))
        if b.get("mold", True) and mode_ok("mold"):
            out.extend(self._mold_alerts(cfg, now))
        else:
            self._mold.clear()
        for rule in ("fridge", "frost", "heat"):
            if b.get(rule, True) and mode_ok(rule):
                out.extend(Alert(key, level, title, detail, to, icon=icon, eid=eid, to=to)
                           for key, level, title, detail, icon, eid, to in self.temps.alerts(
                               rule, self.sensors(rule), get, cfg, now, self._name, self._area_of.get))
            else:
                self.temps.clear(rule)
        if b.get("post", True) and mode_ok("post") and (p := self.post.alert()):
            title, detail, since = p
            out.append(Alert("post", "info", title, detail, "", icon="mdi:mailbox-up-outline", eid=self.post.by, ts=since))
        if b.get("water_flow", True) and mode_ok("water_flow"):
            for e, since in self.flow.alerts(self.sensors("water_flow"), get, cfg, now, dt_util.now()):
                out.append(Alert(f"water_flow:{e}", "warn", f"Dauerfluss · {self._name(e)}",
                                 "Wasser läuft nachts ohne Pause – Leck oder offener Hahn?", "energie",
                                 icon="mdi:pipe-leak", eid=e, to="energie", fmt="since", ts=since))
        else:
            self.flow.clear()
        out.extend(self._air_alerts(b.get("luft", True) and mode_ok("luft"), mode, now))
        if b.get("lueftung", True) and mode_ok("lueftung"):
            out.extend(Alert(key, level, title, detail, "klima", icon=icon, eid=eid, to="klima", fmt=fm)
                       for key, level, title, detail, icon, eid, fm in vent_alerts(get, self._vent, now, filter_due=not self._cw300_task(),
                                                                                         cw300=is_cw300(self.hass, self._vent.get("storung_abluftlufter"))))
        if b.get("kameras", True) and mode_ok("kameras"):
            out.extend(Alert(key, level, title, detail, "sicherheit", icon=icon, eid=eid, to="sicherheit", fmt=fm)
                       for key, level, title, detail, icon, eid, fm in cam_alerts(get, self._cams, now, self._name))
        out.extend(Alert(key, level, title, detail, "energie", icon=icon, to="energie")
                   for key, level, title, detail, icon in self.energie.evaluate(
                       cfg, b.get("grundlast", True) and mode_ok("grundlast"), b.get("pv_ertrag", True) and mode_ok("pv_ertrag")))
        heiz_an = b.get("heizanalyse", True)
        out.extend(Alert(key, "info", title, detail, "klima", icon=icon, to="klima")
                   for key, title, detail, icon in self.heizung.evaluate(heiz_an and mode_ok("heizanalyse")))
        # Ruht die Regel nur wegen des Hausmodus, bleiben die Empfehlungen bestehen: Zustand im Alarmbuch merken
        self._ruht = ({k for k, *_ in self.heizung.evaluate(True)}
                      if heiz_an and not mode_ok("heizanalyse") else set())
        out.extend(Alert(key, "info", title, detail, "klima", icon=icon, to="klima")
                   for key, title, detail, icon in self.warmwasser.evaluate(b.get("kamin", False) and mode_ok("kamin")))
        if b.get("appliances", True) and mode_ok("appliances"):
            out.extend(Alert(key, "info", title, detail, "", icon=_mdi(icon) or "mdi:check-circle-outline", eid=eid,
                             fmt="since" if since else "", ts=since)
                       for key, title, detail, icon, eid, since in self.appliances.alerts())
        if b.get("maintenance", True) and mode_ok("maintenance"):
            out.extend(self._maint_alerts())
        out.extend(Alert(key, level, title, detail, to, icon=icon, eid=eid, to=to, fmt=fm, ts=ts)
                   for key, level, title, detail, icon, eid, to, fm, ts in self.sauger.alerts(
                       b.get("sauger", True) and mode_ok("sauger"), b.get("maintenance", True) and mode_ok("maintenance"), now))
        if b.get("standort", True) and mode_ok("standort"):
            out.extend(Alert(key, "info", title, detail, "alarme", icon="mdi:map-marker-question-outline", eid=eid)
                       for key, title, detail, eid in self.standort.alerts(now))
        if b.get("wallbox", True) and mode_ok("wallbox"):
            out.extend(Alert(key, level, title, detail, "energie", icon=icon, to="energie")
                       for key, level, title, detail, icon in self.wallbox.alerts(now))
        if b.get("akku", True):
            out.extend(Alert(key, "warn", title, detail, "", icon="mdi:battery-alert", eid=eid)
                       for key, title, detail, eid in self.akku.alerts())
        if mode_ok("weather"):
            out.extend(Alert(key, level, title, detail, path, icon=_mdi(icon) or "mdi:weather-lightning", to=path)
                       for key, level, title, detail, path, icon in self.weather.evaluate())
        else:
            self.weather.evaluate_off()
        for i, rule in enumerate(cfg.get("rules", [])):
            ent = rule.get("entity")
            if rule.get("enabled") is False or not ent:
                continue
            if rule.get("modes") and mode not in rule["modes"]:
                continue
            st = get(ent)
            if st is None or not _rule_match(st, rule):
                continue
            if rule.get("minutes") and minutes_since(st) < rule["minutes"]:
                continue
            out.append(Alert(f"rule:{i}:{ent}", rule.get("level", "warn"), rule.get("title") or self._name(ent), fmt(st), "",
                             eid=ent, fmt="state"))
        if b.get("alarm_panel", True) and mode_ok("alarm_panel"):
            self._anlage_buendeln(out)
        out.sort(key=lambda a: -LEVEL_ORDER.get(a.level, 0))
        return out

    def _anlage_buendeln(self, out: list[Alert]) -> None:
        """Alarmanlage zuständig (wird scharf, Eingangsverzögerung, ausgelöst): Tür-/Fenster- und Bewegungsmeldungen
        still ins Alarmbuch, ihre Sensoren stehen im Text der einen Meldung „… ausgelöst“ (ein Push, eine Eskalation)."""
        get = self.hass.states.get
        panels = [(e, st) for e in self.sensors("alarm_panel")
                  if (st := get(e)) is not None and st.state in ANLAGE_ZUSTAENDIG]
        if not panels:
            return
        names: list[str] = []
        for a in out:
            if a.key.startswith(("contact:", "presence:")):
                a.still = True
                names.append(self._name(a.eid) if a.eid else a.title)
        for e, st in panels:
            if st.state != "triggered":
                continue
            # Alarmo nennt die auslösenden Sensoren im Attribut open_sensors
            offen = st.attributes.get("open_sensors")
            extra = [self._name(x) for x in offen if isinstance(x, str)] if isinstance(offen, dict) else []
            wer = list(dict.fromkeys([*extra, *names]))
            for a in out:
                if a.key == f"alarmpanel:{e}" and wer:
                    a.detail = "Ausgelöst von " + ", ".join(wer)

    # ---------- Ereignisse ----------
    @callback
    def _on_state(self, event: Event) -> None:
        eid = event.data.get("entity_id")
        new, old = event.data.get("new_state"), event.data.get("old_state")
        if new is not None and (old is None or old.attributes.get("device_class") != new.attributes.get("device_class")):
            # Entität taucht erst nach dem Aufbau auf (z. B. MQTT/Zigbee2MQTT meldet sich nach dem Start)
            # oder bekommt erst jetzt ihre Geräteklasse: Modell neu aufbauen, sonst wird sie nie beobachtet.
            self._rebuild_due = True
            self._schedule()
            return
        if eid in self._watch:
            if eid in self._post_ids:
                self.post.on_state(eid, self.sensors("post"), old, new)
            if eid in self.appliances.watch and self._baseline_done:
                self.appliances.update()
            self._schedule()

    @callback
    def _on_registry(self, _event: Event | None) -> None:
        self._rebuild()
        self._schedule()

    @callback
    def _on_tick(self, _now: Any) -> None:
        # Abgelaufene Stummschaltung: Meldung ist wieder offen → erneut melden
        for key in self.book.expire_mutes():
            if key in self._active and key not in self._still:
                self._last_sent.pop(key, None)
                self._notify_new(self._active[key])
                self.runner.on_new(self._active[key])
        self.runner.check_escalation()
        if self._baseline_done:
            self.appliances.update()
            self.weather.refresh()
            self.energie.refresh()
        self.heizung.refresh()
        self.ertrag.refresh()
        self.warmwasser.refresh()
        self._schedule(0)

    @callback
    def _schedule(self, delay: float = 1.0) -> None:
        """Kurz sammeln, damit z. B. „Alle Rollos zu“ nicht zehn Auswertungen auslöst."""
        if not self._baseline_done or self._eval_pending:
            return

        @callback
        def _run(_now: Any) -> None:
            self._eval_pending = None
            self._process()

        self._eval_pending = async_call_later(self.hass, delay, _run)

    @callback
    def _process(self) -> None:
        if self._rebuild_due:
            self._rebuild()
        current = {a.key: a for a in self.evaluate()}
        self.book.sync(current, ruht=self._ruht)
        for key, alert in current.items():
            if key not in self._active:
                if alert.still or key in self._still:
                    self._still.add(key)  # bleibt still, bis sie behoben ist (auch nach dem Unscharfschalten oder Ruhen)
                    continue
                self._notify_new(alert)
                self.runner.on_new(alert)
        for key, alert in self._active.items():
            if key not in current:
                if key not in self.book.gemerkt:  # ruht nur (Hausmodus), nicht behoben → keine Entwarnung, bleibt ggf. still
                    self._still.discard(key)
                    self._notify_resolved(alert)
                self.runner.on_inactive(key)
        self._active = current
        for cb in list(self._nach_auswertung):
            cb()

    @callback
    def async_add_listener(self, cb: Callable[[], None]) -> Callable[[], None]:
        """``cb()`` nach jeder Auswertung (Entitäten der Integration lesen dann ihren Wert neu)."""
        self._nach_auswertung.append(cb)

        def _remove() -> None:
            if cb in self._nach_auswertung:
                self._nach_auswertung.remove(cb)

        return _remove

    # ---------- Benachrichtigen ----------
    @property
    def push(self) -> dict:
        return self.layout.get("push", {})

    def targets(self) -> list[str]:
        """Alle Ziele ohne Filter (Eskalation, Testmeldung) – siehe personen.py."""
        return self.empfaenger.everyone()

    @callback
    def _notify_new(self, alert: Alert) -> None:
        push = self.push
        if not push.get("enabled", True) or not push.get("levels", {}).get(alert.level, True):
            return
        if self.book.acked_or_muted(alert.key):
            return
        now = time.time()
        cooldown = push.get("cooldown", 10) * 60
        if alert.level != "alarm" and now - self._last_sent.get(alert.key, 0) < cooldown:
            return
        self._last_sent[alert.key] = now
        self._send(alert, resolved=False)

    @callback
    def _notify_resolved(self, alert: Alert) -> None:
        push = self.push
        if not push.get("enabled", True) or not push.get("levels", {}).get(alert.level, True):
            return
        if alert.key not in self._last_sent:
            return  # nie gemeldet (z. B. still übernommen) → nichts zu entwarnen
        mode = push.get("resolved", "clear")
        if mode == "none":
            return
        self._send(alert, resolved=True, clear=(mode == "clear"))

    def payload(self, alert: Alert, resolved: bool = False, clear: bool = False) -> dict:
        tag = "hv_" + "".join(c if c.isalnum() else "_" for c in alert.key)[:60]
        if clear:
            return {"message": "clear_notification", "data": {"tag": tag}}
        url = f"/{PANEL_URL_PATH}/{alert.path}" if alert.path else f"/{PANEL_URL_PATH}"
        title = f"Erledigt: {alert.title}" if resolved else alert.title
        level = "info" if resolved else alert.level
        data: dict[str, Any] = {
            "tag": tag,
            "group": "haus_visualisierung",
            "url": url,            # iOS
            "clickAction": url,    # Android
            "channel": {"alarm": "Haus Alarm", "warn": "Haus Warnung", "info": "Haus Hinweis"}[level],
            "importance": {"alarm": "high", "warn": "high", "info": "default"}[level],
            "push": {"interruption-level": {"alarm": "critical", "warn": "time-sensitive", "info": "passive"}[level]},
        }
        if level == "alarm":
            data["priority"] = "high"
            data["ttl"] = 0
            if self.push.get("critical", True):
                data["push"]["sound"] = {"name": "default", "critical": 1, "volume": 1.0}
                data["channel"] = "alarm_stream"
        if not resolved and alert.key != "test":
            actions = [{"action": ACT_ACK + alert.key, "title": "Quittieren"},
                       {"action": ACT_MUTE + alert.key, "title": "1 h stumm"}]
            if alert.key.startswith("lock:"):
                actions.append({"action": ACT_LOCK + alert.key[5:], "title": "Verriegeln"})
            if alert.key in (KEY_ASK, KEY_FAIL) and (heat := self.wallbox.startklar.buttons()):
                # Android zeigt höchstens drei Knöpfe
                actions = [{"action": f"{ACT_HEAT}{b['no']}", "title": b["text"]} for b in heat] + actions[:1]
            data["actions"] = actions
        message = alert.detail or ("behoben" if resolved else LEVEL_NAME.get(alert.level, ""))
        return {"title": f"🏠 {title}", "message": message, "data": data}

    @callback
    def _send(self, alert: Alert, resolved: bool, clear: bool = False) -> None:
        payload = self.payload(alert, resolved, clear)
        if resolved:
            # Entwarnen bzw. entfernen nur dort, wo die Meldung angekommen ist (lautlos, wie die Meldung selbst)
            targets = dict.fromkeys(self._sent_to.pop(alert.key, []), True)
        else:
            targets = self.empfaenger.for_alert(alert.key, alert.level)
            self._sent_to[alert.key] = list(dict.fromkeys([*self._sent_to.get(alert.key, []), *targets]))
        quiet = quiet_payload(payload) if not clear else payload
        for target, still in targets.items():
            self.hass.async_create_task(self._call(target, quiet if still else payload))
        if self.push.get("persistent", False):
            nid = f"haus_visualisierung_{alert.key}"
            if resolved:
                pn_dismiss(self.hass, nid)
            else:
                pn_create(self.hass, f"{alert.detail or LEVEL_NAME.get(alert.level, '')}", f"{LEVEL_NAME.get(alert.level, '')}: {alert.title}", nid)
        self.sent.append({"key": alert.key, "resolved": resolved, "clear": clear, "payload": payload,
                          "targets": {t: bool(q) for t, q in targets.items()}})
        del self.sent[:-50]

    async def _call(self, target: str, payload: dict) -> None:
        try:
            await self.hass.services.async_call("notify", target, payload, blocking=False)
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Push an notify.%s fehlgeschlagen: %s", target, err)

    # ---------- Alarmmanager: Quittieren, Stummschalten ----------
    @callback
    def async_action(self, key: str, action: str, user: str | None = None,
                     minutes: int | None = None, until: str | None = None) -> dict | None:
        if action == "ack_all":
            done = None
            for k in [k for k, a in self.book.alarms.items() if a["status"] not in (ACKED, MUTED)]:
                done = self.async_action(k, "ack", user)
            return done or {}
        if action == "ack" and key.startswith("appliance:"):
            # Gerät quittiert: zurück auf „aus“, die Meldung verschwindet mit der nächsten Auswertung
            self.appliances.ack(key.split(":", 1)[1])
        a = self.book.action(key, action, user, minutes, until)
        if a is None:
            return None
        if action in ("ack", "mute"):
            self.runner.on_inactive(key)
        elif action == "unmute" and a.get("status") == "neu" and key in self._active and key not in self._still:
            self.runner.on_new(self._active[key])
        alert = self._active.get(key)
        if alert and action in ("ack", "mute") and key in self._last_sent:
            # gesehen bzw. stumm: Meldung von allen Handys nehmen
            self._send(alert, resolved=True, clear=True)
        return a

    @callback
    def _send_escalation(self, alert: Alert) -> None:
        """Erneute, kritische Meldung an alle Empfänger (auch wenn Stufen-Filter oder Sperrzeit greifen)."""
        if not self.push.get("enabled", True):
            return
        esc = Alert(alert.key, "alarm", f"Nicht quittiert: {alert.title}", alert.detail or LEVEL_NAME.get(alert.level, ""), alert.path)
        payload = self.payload(esc)
        payload["data"]["push"]["sound"] = {"name": "default", "critical": 1, "volume": 1.0}
        payload["data"]["channel"] = "alarm_stream"
        targets = self.targets()
        self._sent_to[alert.key] = list(dict.fromkeys([*self._sent_to.get(alert.key, []), *targets]))
        for target in targets:
            self.hass.async_create_task(self._call(target, payload))
        self.sent.append({"key": alert.key, "resolved": False, "clear": False, "payload": payload, "escalation": True,
                          "targets": targets})
        del self.sent[:-50]

    async def _user_name(self, user_id: str | None) -> str | None:
        if not user_id:
            return None
        user = await self.hass.auth.async_get_user(user_id)
        return user.name if user else None

    async def _on_notify_action(self, event: Event) -> None:
        act = str(event.data.get("action") or "")
        if not act.startswith("HV_"):
            return
        user = await self._user_name(event.context.user_id)
        if act.startswith(ACT_ACK):
            self.async_action(act[len(ACT_ACK):], "ack", user or "Push")
        elif act.startswith(ACT_MUTE):
            self.async_action(act[len(ACT_MUTE):], "mute", user or "Push", minutes=60)
        elif act.startswith((ACT_HOME, ACT_AWAY)):
            self.standort.on_action(act)
        elif act.startswith(ACT_HEAT) and act[len(ACT_HEAT):].isdecimal():
            self.wallbox.command("heat", None, None, None, int(act[len(ACT_HEAT):]))
        elif act.startswith(ACT_LOCK):
            eid = act[len(ACT_LOCK):]
            if eid.startswith("lock.") and self.hass.states.get(eid):
                await self.hass.services.async_call("lock", "lock", {"entity_id": eid}, blocking=False)
                if f"lock:{eid}" in self.book.alarms:
                    self.async_action(f"lock:{eid}", "ack", user or "Push")

    async def async_test(self) -> list[str]:
        targets = self.targets()
        alert = Alert("test", "warn", "Testmeldung der Haus Visualisierung", "Push-Benachrichtigungen funktionieren", "")
        payload = self.payload(alert)
        for target in targets:
            await self._call(target, payload)
        return targets

    def status(self) -> dict:
        return {
            "targets": self.targets(),
            "persons": self.empfaenger.status(),
            "extra": self.empfaenger.extra(),
            "active": [{"key": a.key, "level": a.level, "title": a.title} for a in self._active.values()],
        }


def _rule_match(st: State, rule: dict) -> bool:
    op = rule.get("op", "on")
    v = num(st)
    try:
        w = float(str(rule.get("value", "")).replace(",", "."))
    except ValueError:
        w = None
    if op == "gt":
        return v is not None and w is not None and v > w
    if op == "lt":
        return v is not None and w is not None and v < w
    if op == "eq":
        return st.state == str(rule.get("value", ""))
    if op == "ne":
        return st.state != str(rule.get("value", "")) and st.state not in UNAV
    if op == "off":
        return not is_on(st) and st.state not in UNAV
    if op == "unavailable":
        return st.state in UNAV
    return is_on(st)
