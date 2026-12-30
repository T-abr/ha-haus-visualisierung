"""Saugroboter (jede ``vacuum.*``, getestet mit Roborock): Status, Räume saugen, Melder still, Alarmanlage, Abwesenheit.

- Räume saugen über ``vacuum.clean_area`` (die Räume der Saugerkarte ordnet man einmal im HA-Dialog des Saugers den
  HA-Bereichen zu; die Zuordnung steht in den Optionen des Entitätsregisters unter ``vacuum.area_mapping``).
- Melder still (Layout ``sauger.still``): Solange ein Sauger unterwegs ist, kommen Meldungen der Regel „Bewegung bei
  Abwesenheit“ aus den Räumen, die er gerade reinigt, nur still ins Alarmbuch (kein Push, keine Eskalation), dazu die
  direkt angrenzenden Räume mit Tür (Türen im Grundriss bzw. ``sauger.nachbarn``), weil die Melder ihn durch die offene
  Tür sehen, und die fest gewählten Räume ``sauger.immer`` (still während jeder Fahrt). Nach dem Andocken gilt ``sauger.nachlauf`` Minuten weiter. Welche Räume: der aktuelle Raum, wenn der Sauger
  ihn meldet (Sensor „aktueller Raum“), sonst die Räume der Reinigung (``clean_area`` aus der Visu) bzw. alle Räume
  seiner Karte, sonst seine Etage – jeweils mit dem Raum der Station und den Räumen auf dem Weg dorthin (kürzester Weg
  durch die Türen), denn beim Losfahren und auf der Rückfahrt fährt er dort durch, und der gemeldete Raum hinkt nach.
- Alarmanlage (``sauger.alarmo``): Startet ein Sauger, während die Anlage „Abwesend“ oder „Urlaub“ scharf ist, schaltet
  die Visu sie in den Alarmo-Modus „Benutzerdefiniert“ (dort nur Türen und Fenster scharf, in Alarmo einzurichten) und
  nach dem Andocken plus Nachlauf zurück. Startet die Visu selbst, schaltet sie vorher um. Der Zustand wird gespeichert
  (Neustart mitten im Saugen).
- Saugen bei Abwesenheit (``sauger.auto``): einmal je Abwesenheit, nach Wartezeit, im Zeitfenster, frühestens
  ``auto_tage`` Tage nach dem letzten Saugen.
- Meldungen (Regel ``sauger``): Störung (Zustand ``error`` und Fehler-Sensoren), Probleme der Station (Problem-Sensoren
  am Gerät), steht außerhalb der Station, „Saugen fertig“; Verbrauchsteile (Restlaufzeit-Sensoren) als Wartung.
- Protokoll: jede Fahrt als Eintrag ``sauger`` (Zeitleiste), Zustand für Panel und Displays im Schnappschuss ``sauger``.
"""

from __future__ import annotations

import contextlib
import logging
import re
import time
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import Event, HomeAssistant, State, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .takt import takt
from .verkehr import in_window

if TYPE_CHECKING:
    from .alerts import AlertMonitor

_LOGGER = logging.getLogger(__name__)

STORAGE_KEY = f"{DOMAIN}.sauger"
UNTERWEGS = ("cleaning", "returning", "paused", "error")  # Fahrt läuft (Melder still); endet in der Station oder bereit
FAEHRT = ("cleaning", "returning")
ENDE = ("docked", "idle", "off")
STATE_TXT = {"cleaning": "saugt", "returning": "fährt zur Station", "paused": "pausiert", "docked": "in der Station",
             "idle": "bereit", "error": "Störung", "off": "aus", "unavailable": "nicht erreichbar"}
CLEAN_AREA = 16384          # VacuumEntityFeature.CLEAN_AREA
AKTIONEN = {"start": "start", "pause": "pause", "home": "return_to_base", "stop": "stop", "locate": "locate"}
ALARM_VON = {"armed_away": "arm_away", "armed_vacation": "arm_vacation"}  # aus diesen Modi wird umgeschaltet
ALARM_MODUS = "arm_custom_bypass"   # Alarmo „Benutzerdefiniert“: dort nur Türen und Fenster scharf
ALARM_STATE = "armed_custom_bypass"
STEHT_S = 30 * 60           # so lange außerhalb der Station ohne Fahrt → Warnung
FERTIG_S = 2 * 3600         # „Saugen fertig“ steht so lange
MIN_RUN_S = 120             # kürzere Fahrten sind keine Reinigung (kein „fertig“, kein Protokoll)
ZIEL_S = 120                # so lange gilt ein Raumauftrag aus der Visu für den nächsten Start
OK_STATES = {"", "none", "ok", "no_error", "noerror", "kein_fehler", "keiner", "normal", "unknown", "unavailable", "0",
             "idle", "none_error", "no error"}
RAUM_RE = re.compile(r"(current_room|current_segment|aktueller_raum|room_name|current_area)", re.I)
FEHLER_RE = re.compile(r"(error|fehler|fault)", re.I)
REST_RE = re.compile(r"(time_left|_left$|remaining|restlaufzeit|verbleib|lebensdauer|_life$)", re.I)
REST_NOT_RE = re.compile(r"(drying|trockn|cleaning_time|progress|area|flaeche|fläche|total|battery|akku)", re.I)
# Verbrauchsteile: Muster, Name, Symbol, Lebensdauer in h (Roborock), Muster des Knopfs „zurücksetzen“
TEILE: list[tuple[re.Pattern, str, str, int | None, str]] = [
    (re.compile(r"main_brush|hauptb", re.I), "Hauptbürste", "mdi:brush", 300, "main_brush"),
    (re.compile(r"side_brush|seitenb", re.I), "Seitenbürste", "mdi:brush-variant", 200, "side_brush"),
    (re.compile(r"maintenance_brush|cleaning_brush|wartungsb", re.I), "Bürste der Station", "mdi:brush-outline", None, "maintenance_brush"),
    (re.compile(r"strainer|sieb", re.I), "Sieb der Station", "mdi:filter-outline", None, "strainer"),
    (re.compile(r"filter", re.I), "Filter", "mdi:air-filter", 150, "filter"),
    (re.compile(r"sensor", re.I), "Sensoren reinigen", "mdi:eye-outline", 30, "sensor"),
    (re.compile(r"mop|pad|wisch", re.I), "Mopp", "mdi:water-outline", None, "mop"),
]
UNIT_H = {"s": 1 / 3600, "min": 1 / 60, "h": 1, "d": 24}


def pretty(state: str) -> str:
    """Fehlerschlüssel lesbar machen: „main_brush_jammed“ → „Main brush jammed“."""
    s = str(state or "").replace("_", " ").strip()
    return s[:1].upper() + s[1:]


def hours_left(st: State | None) -> tuple[float | None, str]:
    """Restlaufzeit in Stunden (bzw. Prozent bei Einheit %), dazu die Einheit "h" oder "%"."""
    if st is None:
        return None, "h"
    try:
        v = float(st.state)
    except (TypeError, ValueError):
        return None, "h"
    unit = str(st.attributes.get("unit_of_measurement") or "h")
    if unit == "%":
        return v, "%"
    return v * UNIT_H.get(unit, 1), "h"


def neighbours(grundriss: dict | None, extra: dict | None = None, doors: bool = True) -> dict[str, set[str]]:
    """Räume mit Tür dazwischen: Türen im Grundriss (die Räume, an deren Wand die Tür liegt, wie ``doorNodes`` im Panel)
    plus von Hand eingetragene Nachbarn ``{Bereich: [Bereiche]}``; Treppen zählen nicht."""
    out: dict[str, set[str]] = {}

    def link(a: str, b: str) -> None:
        if a and b and a != b:
            out.setdefault(a, set()).add(b)
            out.setdefault(b, set()).add(a)

    for f in ((grundriss or {}).get("floors") or {}).values() if doors else []:
        if not isinstance(f, dict):
            continue
        w, h = float(f.get("w") or 1000), float(f.get("h") or 700)
        tol = max(w, h) / 40
        rooms = [r for r in f.get("rooms") or [] if isinstance(r, dict) and r.get("area") and len(r.get("pts") or []) >= 3]
        for d in f.get("doors") or []:
            if not isinstance(d, dict) or d.get("k") == "treppe":
                continue
            x, y = float(d.get("x", 0)), float(d.get("y", 0))
            near = [r["area"] for r in rooms if _edge_dist(r["pts"], x, y) <= tol]
            for i, a in enumerate(near):
                for b in near[i + 1:]:
                    link(a, b)
    for a, lst in (extra or {}).items():
        for b in lst if isinstance(lst, list) else []:
            link(str(a), str(b))
    return out


def weg(nachbarn: dict[str, set[str]], von: str, nach: str) -> list[str]:
    """Räume auf dem kürzesten Weg durch die Türen, mit Start und Ziel; ohne Weg leer."""
    vor: dict[str, str] = {von: ""}
    offen = [von]
    for a in offen:
        if a == nach:
            out = [a]
            while vor[out[-1]]:
                out.append(vor[out[-1]])
            return out[::-1]
        for b in sorted(nachbarn.get(a, ())):
            if b not in vor:
                vor[b] = a
                offen.append(b)
    return []


def _edge_dist(pts: list, x: float, y: float) -> float:
    best = float("inf")
    for i, (ax, ay) in enumerate(pts):
        bx, by = pts[(i + 1) % len(pts)]
        dx, dy = bx - ax, by - ay
        ll = dx * dx + dy * dy
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / ll)) if ll else 0.0
        best = min(best, ((x - ax - t * dx) ** 2 + (y - ay - t * dy) ** 2) ** 0.5)
    return best


class Saugroboter:
    """Hängt am AlertMonitor (``monitor.sauger``)."""

    def __init__(self, hass: HomeAssistant, monitor: AlertMonitor) -> None:
        self.hass = hass
        self.monitor = monitor
        self._store: Store = Store(hass, 1, STORAGE_KEY)
        self.data: dict[str, Any] = {"letzte": {}, "laufend": {}, "alarm": {}}
        self._unsubs: list[Callable[[], None]] = []
        self._dev: dict[str, dict[str, Any]] = {}   # Sauger → Entitäten am Gerät (Akku, Fehler, Probleme, Teile …)
        self._nachbarn: dict[str, set[str]] = {}
        self._bis: dict[str, float] = {}             # Bereich → still bis (Zeitpunkt)
        self._ziel: dict[str, tuple[list[str], float]] = {}  # Raumauftrag aus der Visu für den nächsten Start
        self._auto_done: float | None = None         # Abwesenheit (Beginn des Hausmodus), für die schon gestartet wurde
        self._sig = ""

    # ---------- Lebenszyklus ----------
    async def async_load(self) -> None:
        raw = await self._store.async_load()
        if isinstance(raw, dict):
            for k in self.data:
                if isinstance(raw.get(k), dict):
                    self.data[k] = raw[k]

    @callback
    def async_start(self) -> None:
        self._unsubs.append(self.hass.bus.async_listen(EVENT_STATE_CHANGED, self._on_state))
        self._unsubs.append(takt(self.hass).anmelden(self._tick, alle=2))

    @callback
    def async_stop(self) -> None:
        for u in self._unsubs:
            with contextlib.suppress(Exception):
                u()
        self._unsubs.clear()

    def _save(self) -> None:
        self._store.async_delay_save(lambda: self.data, 2)

    # ---------- Einstellungen und Erkennung ----------
    @property
    def cfg(self) -> dict:
        return self.monitor.layout.get("sauger") or {}

    def ents(self) -> list[str]:
        cfg = self.cfg
        if cfg.get("enabled") is False:
            return []
        off = set(cfg.get("off") or [])
        return sorted(e for e in self.hass.states.async_entity_ids("vacuum") if e not in off)

    @callback
    def rebuild(self) -> None:
        """Entitäten am Gerät je Sauger und Nachbarräume (nach Registry- oder Einstellungsänderung)."""
        reg = er.async_get(self.hass)
        self._dev = {}
        for eid in self.ents():
            entry = reg.async_get(eid)
            info: dict[str, Any] = {"akku": "", "raum": "", "fehler": [], "problem": [], "teile": [], "knopf": {}}
            if entry and entry.device_id:
                for e in er.async_entries_for_device(reg, entry.device_id):
                    if e.disabled_by or e.entity_id == eid:
                        continue
                    key = f"{e.translation_key or ''} {e.entity_id.split('.', 1)[1]} {e.original_name or ''}".lower()
                    dom = e.domain
                    dc = e.device_class or e.original_device_class
                    if dom == "sensor" and dc == "battery":
                        info["akku"] = e.entity_id
                    elif dom == "sensor" and RAUM_RE.search(key):
                        info["raum"] = e.entity_id
                    elif dom == "sensor" and FEHLER_RE.search(key):
                        info["fehler"].append(e.entity_id)
                    elif dom == "binary_sensor" and dc == "problem":
                        info["problem"].append(e.entity_id)
                    elif dom == "sensor" and REST_RE.search(key) and not REST_NOT_RE.search(key):
                        teil = next((t for t in TEILE if t[0].search(key)), None)
                        if teil:
                            info["teile"].append({"id": f"sauger:{e.entity_id}", "sensor": e.entity_id, "name": teil[1],
                                                  "icon": teil[2], "limit": teil[3], "art": teil[4]})
                    elif dom == "button" and "reset" in key:
                        teil = next((t for t in TEILE if t[0].search(key.replace("reset", ""))), None)
                        if teil:
                            info["knopf"][teil[4]] = e.entity_id
            for t in info["teile"]:
                t["reset"] = info["knopf"].get(t["art"], "")
            self._dev[eid] = info
        cfg = self.cfg
        self._nachbarn = neighbours(self.monitor.layout.get("grundriss"), cfg.get("nachbarn"), cfg.get("tueren", True) is not False)

    def _area(self, eid: str) -> str:
        """Bereich der Entität bzw. ihres Geräts (= Raum der Station)."""
        entry = er.async_get(self.hass).async_get(eid)
        if not entry:
            return ""
        if entry.area_id:
            return entry.area_id
        dev = dr.async_get(self.hass).async_get(entry.device_id) if entry.device_id else None
        return (dev.area_id or "") if dev else ""

    def karte(self, eid: str) -> list[str]:
        """Bereiche, die der Saugerkarte zugeordnet sind (HA-Dialog „Reinigen nach Bereich“)."""
        entry = er.async_get(self.hass).async_get(eid)
        mapping = ((entry.options.get("vacuum") or {}).get("area_mapping") if entry else None) or {}
        areas = ar.async_get(self.hass)
        return [a for a, seg in mapping.items() if seg and areas.async_get_area(a)]

    def kann_raeume(self, eid: str) -> bool:
        st = self.hass.states.get(eid)
        return bool(st and int(st.attributes.get("supported_features") or 0) & CLEAN_AREA)

    def _name(self, eid: str) -> str:
        st = self.hass.states.get(eid)
        return str(st.attributes.get("friendly_name") or eid) if st else eid

    def _area_name(self, aid: str) -> str:
        a = ar.async_get(self.hass).async_get_area(aid)
        return a.name if a else aid

    def _raum_jetzt(self, eid: str) -> str:
        """Aktueller Raum, wenn der Sauger ihn meldet (Name des Raums → Bereich gleichen Namens)."""
        sid = (self._dev.get(eid) or {}).get("raum")
        st = self.hass.states.get(sid) if sid else None
        name = str(st.state).strip().casefold() if st else ""
        if not name or name in OK_STATES:
            return ""
        for a in ar.async_get(self.hass).async_list_areas():
            if a.name.casefold() == name or a.id == name:
                return a.id
        return ""

    def basis(self, eid: str) -> list[str]:
        """Räume, in denen der Sauger gerade unterwegs ist (ohne Nachbarn)."""
        if raum := self._raum_jetzt(eid):
            return [raum]
        lauf = self.data["laufend"].get(eid) or {}
        station = self._area(eid)
        ziel = [a for a in lauf.get("ziel") or [] if a]
        if not ziel:
            ziel = self.karte(eid)
        if not ziel and station:
            # ohne Karte: alle Räume der Etage der Station
            areas = ar.async_get(self.hass)
            st_area = areas.async_get_area(station)
            if st_area and st_area.floor_id:
                ziel = [a.id for a in areas.async_list_areas() if a.floor_id == st_area.floor_id]
        if not ziel:
            ziel = [r.area_id for r in self.monitor._rooms if r.indoor]
        return list(dict.fromkeys([*ziel, *([station] if station else [])]))

    # ---------- Melder still ----------
    @callback
    def update(self, now: float | None = None) -> None:
        """Stille Räume neu bestimmen: unterwegs = jetzt plus Nachlauf; Nachbarräume mit Tür dazu."""
        now = time.time() if now is None else now
        cfg = self.cfg
        # Räume dieser Fahrt, sobald der Sauger seinen Raum selbst meldet (Etagenbild der Übersicht)
        for eid, lauf in self.data["laufend"].items():
            st = self.hass.states.get(eid)
            raum = self._raum_jetzt(eid) if st and st.state == "cleaning" else ""  # auf der Rückfahrt nur durchgefahren
            if raum and raum not in lauf.setdefault("besucht", []):
                lauf["besucht"].append(raum)
        if cfg.get("still", True) is False:
            self._bis.clear()
        else:
            nach = max(0, min(30, int(cfg.get("nachlauf", 3) or 0))) * 60
            for eid in self.ents():
                st = self.hass.states.get(eid)
                if st is None or (st.state not in UNTERWEGS and eid not in self.data["laufend"]):
                    continue
                base = self.basis(eid)
                lauf = self.data["laufend"].get(eid)
                if lauf is not None:
                    gesehen = lauf.setdefault("raeume", [])
                    gesehen.extend(a for a in base if a not in gesehen)
                # Station und Weg dorthin immer dazu, auch wenn der Sauger seinen Raum meldet (basis = nur dieser Raum)
                station = self._area(eid)
                fahrt = {*base, *([station] if station else [])}
                durch = {a for b in base for a in weg(self._nachbarn, b, station)} if station else set()
                for a in {*fahrt, *durch, *(n for b in fahrt for n in self._nachbarn.get(b, ())), *(cfg.get("immer") or [])}:
                    self._bis[a] = now + nach
            for a in [a for a, t in self._bis.items() if t < now]:
                self._bis.pop(a, None)
        sig = "|".join(sorted(self._bis))
        if sig != self._sig:
            self._sig = sig
            self.monitor.book._notify()

    def stumm(self, area_id: str | None) -> bool:
        return bool(area_id) and self._bis.get(area_id, 0) >= time.time()

    def still(self) -> list[str]:
        now = time.time()
        return sorted(a for a, t in self._bis.items() if t >= now)

    # ---------- Ereignisse ----------
    @callback
    def _on_state(self, event: Event) -> None:
        eid = str(event.data.get("entity_id") or "")
        if self.data["laufend"] and any(eid == d["raum"] for d in self._dev.values()):  # nächster Raum: gleich zeigen
            self.update()
            self.monitor.book._notify()
            return
        if not eid.startswith("vacuum.") or eid not in self.ents():
            return
        new, old = event.data.get("new_state"), event.data.get("old_state")
        if new is None:
            return
        was = old.state if old is not None else None
        now = time.time()
        if new.state in UNTERWEGS and eid not in self.data["laufend"] and new.state != "error":
            ziel, at = self._ziel.pop(eid, ([], 0.0))
            self.data["laufend"][eid] = {"start": round(now, 1), "ziel": ziel if now - at <= ZIEL_S else [], "raeume": []}
            self._save()
            if new.state == "cleaning":
                self.hass.async_create_task(self.alarm_aus())
        elif new.state in ENDE and eid in self.data["laufend"] and was not in (None, "unavailable", "unknown"):
            self._ende(eid, now)
        self.update(now)
        self.monitor._schedule(0)
        self.monitor.book._notify()

    def _ende(self, eid: str, now: float) -> None:
        lauf = self.data["laufend"].pop(eid, None) or {}
        start = float(lauf.get("start") or now)
        dauer = now - start
        if dauer >= MIN_RUN_S:
            raeume = [a for a in lauf.get("raeume") or [] if a != self._area(eid) or len(lauf.get("raeume") or []) == 1]
            namen = [self._area_name(a) for a in (lauf.get("ziel") or raeume)]
            self.data["letzte"][eid] = {"start": round(start, 1), "ende": round(now, 1), "raeume": namen[:12]}
            t0 = dt_util.as_local(dt_util.utc_from_timestamp(start)).strftime("%H:%M")
            t1 = dt_util.as_local(dt_util.utc_from_timestamp(now)).strftime("%H:%M")
            self.monitor.book.sauger(f"{self._name(eid)}: {t0}–{t1} gesaugt", ", ".join(namen[:8]), eid, round(dauer / 60))
        self._save()

    @callback
    def _tick(self, _now: Any = None) -> None:
        now = time.time()
        # Fahrt ohne Zustandswechsel beendet (z. B. Neustart in der Station)
        for eid in list(self.data["laufend"]):
            st = self.hass.states.get(eid)
            if st is None or st.state in ENDE:
                self._ende(eid, now)
        self.update(now)
        if self.data["alarm"] and not self.still() and not any(
                (s := self.hass.states.get(e)) is not None and s.state in UNTERWEGS for e in self.ents()):
            self.hass.async_create_task(self.alarm_zurueck())
        self._auto(now)

    # ---------- Alarmanlage ----------
    async def alarm_aus(self) -> None:
        """Anlage „Abwesend/Urlaub“ → Alarmo „Benutzerdefiniert“ (nur Türen und Fenster), Vorzustand merken."""
        if not self.cfg.get("alarmo"):
            return
        anlage = self.monitor.anlage
        panel = anlage.main()
        st = self.hass.states.get(panel) if panel else None
        if st is None or st.state not in ALARM_VON or panel in self.data["alarm"]:
            return
        self.data["alarm"][panel] = st.state
        self._save()
        res = await anlage.schalten(panel, ALARM_MODUS, by="Saugroboter", sofort=True)
        if not res.get("ok"):
            self.data["alarm"].pop(panel, None)
            self._save()
            self.monitor.book.note("Saugroboter: Alarmanlage nicht umgeschaltet", str(res.get("text") or "")[:160])

    async def alarm_zurueck(self) -> None:
        """Nach dem Saugen (plus Nachlauf) zurück in den gemerkten Modus – nur, wenn niemand inzwischen umgeschaltet hat."""
        for panel, prev in list(self.data["alarm"].items()):
            self.data["alarm"].pop(panel, None)
            self._save()
            st = self.hass.states.get(panel)
            if st is None or st.state not in (ALARM_STATE, "arming") or prev not in ALARM_VON:
                continue
            res = await self.monitor.anlage.schalten(panel, ALARM_VON[prev], by="Saugroboter", sofort=True)
            if not res.get("ok"):
                self.monitor.book.note("Saugroboter: Alarmanlage nicht zurückgeschaltet", str(res.get("text") or "")[:160])

    # ---------- Saugen bei Abwesenheit ----------
    def _auto(self, now: float) -> None:
        cfg = self.cfg
        mode = self.monitor.house.mode
        if not cfg.get("auto") or mode not in (cfg.get("auto_modes") or ["abwesend"]):
            self._auto_done = None
            return
        since = float((self.monitor.book.mode or {}).get("since") or 0)
        if self._auto_done == since or now - since < max(0, int(cfg.get("auto_warten", 15))) * 60:
            return
        if not in_window({"von": cfg.get("auto_von", ""), "bis": cfg.get("auto_bis", ""), "tage": "alle"}, dt_util.now()):
            return
        self._auto_done = since
        tage = max(0, int(cfg.get("auto_tage", 1)))
        for eid in self.ents():
            st = self.hass.states.get(eid)
            last = float((self.data["letzte"].get(eid) or {}).get("ende") or 0)
            if st is None or st.state != "docked" or (tage and now - last < tage * 86400 - 3600):
                continue
            raeume = [a for a in cfg.get("auto_raeume") or [] if a in self.karte(eid)] if self.kann_raeume(eid) else []
            self.hass.async_create_task(self.befehl(eid, "clean_area" if raeume else "start", raeume))

    # ---------- Bedienen ----------
    async def befehl(self, eid: str, action: str, areas: list[str] | None = None) -> dict[str, Any]:
        """Start, Pause, Zur Station, Stopp, Finden oder Räume saugen (``clean_area``); Ergebnis {ok, text?}."""
        if eid not in self.ents():
            return {"ok": False, "text": "Saugroboter nicht gefunden"}
        data: dict[str, Any] = {"entity_id": eid}
        if action == "clean_area":
            areas = [a for a in dict.fromkeys(areas or []) if isinstance(a, str) and a]
            if not areas:
                return {"ok": False, "text": "Keine Räume gewählt"}
            if not self.kann_raeume(eid):
                return {"ok": False, "text": "Der Sauger kann keine einzelnen Räume (Home Assistant zu alt?)"}
            missing = [a for a in areas if a not in self.karte(eid)]
            if missing:
                return {"ok": False, "text": "Nicht zugeordnet: " + ", ".join(self._area_name(a) for a in missing)
                        + " (im Sauger-Dialog von Home Assistant „Bereiche zuordnen“)"}
            service, data["cleaning_area_id"] = "clean_area", areas
            self._ziel[eid] = (areas, time.time())
            if eid in self.data["laufend"]:
                self.data["laufend"][eid]["ziel"] = areas
        elif action in AKTIONEN:
            service = AKTIONEN[action]
        else:
            return {"ok": False, "text": "Unbekannte Aktion"}
        if action in ("start", "clean_area"):
            await self.alarm_aus()  # vor dem Losfahren, damit die Melder der Anlage ihn nicht sehen
        try:
            await self.hass.services.async_call("vacuum", service, data, blocking=True)
        except Exception as err:  # noqa: BLE001 – Fehlermeldung ans Panel
            _LOGGER.warning("Saugroboter %s: %s fehlgeschlagen: %s", eid, service, err)
            return {"ok": False, "text": str(err)[:160]}
        return {"ok": True}

    # ---------- Meldungen ----------
    def alerts(self, regel: bool, wartung: bool, now: float | None = None) -> list[tuple]:
        """(key, level, title, detail, icon, eid, to, fmt, ts) für den Alarmmanager."""
        now = time.time() if now is None else now
        out: list[tuple] = []
        get = self.hass.states.get
        cfg = self.cfg
        for eid in self.ents():
            st = get(eid)
            if st is None:
                continue
            name, info = self._name(eid), self._dev.get(eid) or {}
            if regel:
                texte = [pretty(s.state) for f in info.get("fehler", []) if (s := get(f)) is not None
                         and str(s.state).strip().casefold() not in OK_STATES]
                if st.state == "error" or texte:
                    out.append((f"sauger:{eid}:fehler", "warn", f"{name}: Störung", " · ".join(texte) or "Der Sauger meldet einen Fehler",
                                "mdi:robot-vacuum-alert", eid, "", "", 0))
                for p in info.get("problem", []):
                    s = get(p)
                    if s is not None and s.state == "on":
                        pn = str(s.attributes.get("friendly_name") or p)
                        if pn.lower().startswith(name.lower() + " "):
                            pn = pn[len(name) + 1:]
                        out.append((f"sauger:{p}", "warn", f"{name}: {pn[:1].upper() + pn[1:]}", "", "mdi:robot-vacuum-alert", p, "", "", 0))
                if st.state in ("idle", "paused") and now - st.last_changed.timestamp() >= STEHT_S:
                    out.append((f"sauger:{eid}:steht", "warn", f"{name} steht außerhalb der Station", "", "mdi:robot-vacuum-off",
                                eid, "", "since", 0))
                last = self.data["letzte"].get(eid) or {}
                if (cfg.get("fertig", True) is not False and last and eid not in self.data["laufend"]
                        and now - float(last.get("ende") or 0) < FERTIG_S):
                    dauer = round((float(last["ende"]) - float(last["start"])) / 60)
                    detail = " · ".join(x for x in (", ".join(last.get("raeume") or []), f"{dauer} min") if x)
                    out.append((f"sauger:{eid}:fertig", "info", f"{name}: Saugen fertig", detail, "mdi:robot-vacuum", eid, "",
                                "since", float(last["ende"])))
            if wartung:
                for t in info.get("teile", []):
                    rest, _unit = hours_left(get(t["sensor"]))
                    if rest is not None and rest <= 0:
                        out.append((f"maint:{t['id']}", "info", f"Wartung fällig · {name}: {t['name']}",
                                    "jetzt tauschen bzw. reinigen", t["icon"], t["sensor"], "wartung", "", 0))
        return out

    def teil(self, task: str) -> dict | None:
        """Verbrauchsteil zur Wartungsaufgabe ``sauger:<sensor>``."""
        for info in self._dev.values():
            for t in info.get("teile", []):
                if t["id"] == task:
                    return t
        return None

    # ---------- Ausgabe ----------
    def snapshot(self) -> dict:
        ents = self.ents()
        if not ents:
            return {}
        get = self.hass.states.get
        geraete = []
        for eid in ents:
            info = self._dev.get(eid) or {}
            st = get(eid)
            unterwegs = st is not None and st.state in UNTERWEGS
            teile = []
            for t in info.get("teile", []):
                rest, unit = hours_left(get(t["sensor"]))
                teile.append({k: t[k] for k in ("id", "sensor", "name", "icon", "limit", "reset")} | {"rest": rest, "unit": unit})
            lauf = self.data["laufend"].get(eid) or {}
            geraete.append({
                "eid": eid, "akku": info.get("akku", ""), "raeume": self.basis(eid) if unterwegs else [],
                "jetzt": self._raum_jetzt(eid), "ziel": lauf.get("ziel") or [], "start": lauf.get("start"),
                "besucht": lauf.get("besucht") or [],
                "karte": self.karte(eid), "flaechen": self.kann_raeume(eid), "station": self._area(eid),
                "letzte": self.data["letzte"].get(eid) or {}, "teile": teile,
            })
        return {"geraete": geraete, "still": self.still(), "alarm": sorted(self.data["alarm"]),
                "nachbarn": {a: sorted(b) for a, b in self._nachbarn.items()}}
