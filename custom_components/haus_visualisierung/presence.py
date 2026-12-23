"""Anwesenheits-Simulation: Lichter und Rollos schalten wie an einem echten Tag der letzten Wochen.

- Läuft in den eingestellten Hausmodi (Standard: Urlaub) oder solange ein Schalter (input_boolean/switch) an ist.
  Bei „Abwesend“ erst nach ``away_h`` Stunden und bei Dunkelheit (0 = sofort), dann bis zum Ende des Modus.
- Vorlage ist ein Tag, an dem jemand zu Hause war und die Simulation nicht lief, bevorzugt derselbe Wochentag. Gute Tage
  liegen dauerhaft im eigenen Speicher (der Recorder hält standardmäßig nur 10 Tage).
- Schaltzeiten werden je Raum gemeinsam zufällig um bis zu ± „jitter“ Minuten verschoben, die Reihenfolge bleibt.
- Vor jedem Schalten prüft ``_sperre``: Licht nur bei Dunkelheit und nicht hinter geschlossenen Rollos (Ausnahme je Raum
  ``visible``), Rollos nicht bei Sturm und nicht nach unten bei offenem Fenster. Ausgelassenes merkt sich ``_pause`` und
  holt der Takt nach, sobald der Grund wegfällt; umgekehrt geht Licht aus, wenn die Rollos danach schließen.
- Geplant wird bis Mitternacht, danach der nächste Tag. Endet der Modus (z. B. Rückkehr → Zuhause), stoppt die Simulation
  sofort und schaltet auf Wunsch die Lichter aus, die sie eingeschaltet hat; Rollos bleiben, wie sie sind.
- Optional ahmt eine Lampe abends einen Fernseher nach (``tv_light``).
"""

from __future__ import annotations

import contextlib
import logging
import random
import time
from collections.abc import Callable
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.const import EVENT_HOMEASSISTANT_STARTED, EVENT_STATE_CHANGED
from homeassistant.core import Event, HomeAssistant, State, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later, async_track_point_in_time, async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.helpers.sun import get_astral_location
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .takt import takt
from .weather import AWNING_RE

if TYPE_CHECKING:
    from .alerts import AlertMonitor

_LOGGER = logging.getLogger(__name__)

DOMAINS = ("light", "cover", "switch", "input_boolean")
LOG_MAX = 100
TAGE_MAX = 28              # so viele gute Vorlagetage bleiben gespeichert
SIM_MAX = 60               # so viele simulierte Tage merken (keine Vorlage)
MIN_ZUHAUSE_S = 4 * 3600   # so lange muss am Vorlagetag (ab 6 Uhr) jemand zu Hause gewesen sein
DUNKEL_GRAD = 2.0          # Sonnenhöhe, ab der Licht im Haus auffällt
ZU_PCT = 5                 # Rollo bis zu dieser Position gilt als geschlossen
BLOCK_S = 30 * 60          # Schaltvorgänge eines Raums mit kleinerem Abstand werden gemeinsam verschoben
FAHRT_S = 90               # Rollo: Meldungen mit kleinerem Abstand gehören zu einer Fahrt …
FAHRT_MAX_S = 300          # … nach „fährt gerade“ darf die nächste so lange auf sich warten lassen
STAND = 2                  # Stand des eigenen Speichers (2 = Rollofahrten zusammengefasst)
KEIN_ROLLO = {"garage", "gate", "door", "awning", "damper"}
ACTION_TXT = {"on": "an", "off": "aus", "open": "auf", "closed": "zu"}


def _norm(st: State | Any) -> tuple[str, int | None] | None:
    """Zustand aus dem Verlauf → (Ziel, Position bzw. Helligkeit) oder None (nicht verwertbar)."""
    s = getattr(st, "state", None)
    eid = getattr(st, "entity_id", "")
    attrs = getattr(st, "attributes", {}) or {}
    if eid.startswith("cover."):
        pos = attrs.get("current_position")
        if s in ("open", "opening", "closed", "closing"):
            target = "closed" if s in ("closed", "closing") else "open"
            if isinstance(pos, (int, float)):
                return target, int(pos)
            return target, None
        return None
    if s in ("on", "off"):
        bri = attrs.get("brightness") if s == "on" else None
        return s, int(bri) if isinstance(bri, (int, float)) else None
    return None


def _gleich(a: tuple[str, int | None], b: tuple[str, int | None] | None) -> bool:
    """Gleicher Rollostand? Abweichungen bis 2 % sind Ungenauigkeit des Antriebs."""
    if b is None or a[0] != b[0]:
        return False
    return a[1] == b[1] or (a[1] is not None and b[1] is not None and abs(a[1] - b[1]) <= 2)


def cover_moves(states: list) -> list[tuple[datetime, str, int | None]]:
    """Rollo: je Fahrt ein Eintrag (Beginn, Ziel, Endposition).

    Viele Antriebe melden ihre Position schon unterwegs, die erste Meldung oft noch mit der alten Position. Positionen
    ändern nur ``last_updated``, nicht ``last_changed``.
    """
    out: list[tuple[datetime, str, int | None]] = []
    ruhe: tuple[str, int | None] | None = None   # Stand vor der laufenden Fahrt
    last: tuple[str, int | None] | None = None
    last_t: datetime | None = None
    moving = False
    for st in sorted(states, key=lambda s: s.last_updated):
        n = _norm(st)
        if n is None:
            continue
        faehrt = st.state in ("opening", "closing")
        if n == last and faehrt == moving:
            continue  # nur ein anderes Attribut
        t = dt_util.as_local(st.last_updated)
        if last_t is not None and (t - last_t).total_seconds() <= (FAHRT_MAX_S if moving else FAHRT_S):
            start = out.pop()[0] if out else t
        else:
            start, ruhe = t, last
        # Fährt noch, aber die Position ist die alte: das Ziel ist unbekannt, also ganz auf bzw. zu
        stand = (n[0], None) if faehrt and ruhe is not None and n[1] == ruhe[1] else n
        out.append((start, *stand))
        last, last_t, moving = n, t, faehrt
    # Fahrten ohne Ergebnis weglassen
    res: list[tuple[datetime, str, int | None]] = []
    for m in out:
        if not res or not _gleich(m[1:], res[-1][1:]):
            res.append(m)
    return res


def day_events(states: list, day: date) -> list[tuple[float, str, int | None]]:
    """Schaltvorgänge eines Geräts an einem Tag: (Sekunden ab Mitternacht, Ziel, Wert); Ausgangszustand bei 0."""
    start = dt_util.start_of_local_day(day)
    end = start + timedelta(days=1)
    if states and states[0].entity_id.startswith("cover."):
        rows = cover_moves(states)
    else:
        rows = [(dt_util.as_local(st.last_changed), *n) for st in sorted(states, key=lambda s: s.last_changed) if (n := _norm(st))]
    out: list[tuple[float, str, int | None]] = []
    before: tuple[str, int | None] | None = None
    for t, *n in rows:
        n = tuple(n)
        if t < start:
            before = n
            continue
        if t >= end:
            break
        sec = (t - start).total_seconds()
        if out and out[-1][:2] == (sec, n[0]):
            out[-1] = (sec, *n)  # Helligkeit beim Einschalten: nur der letzte Wert zählt
            continue
        if out and out[-1][1:] == n or (not out and before == n):
            continue
        out.append((sec, *n))
    if before is not None:
        out.insert(0, (0.0, before[0], before[1]))
    return out


def fold_moves(evs: list) -> list:
    """Schon gespeicherte Rollo-Schritte (Stand 1) zusammenfassen, falls der Recorder den Tag nicht mehr hat."""
    out: list = []
    prev = None
    for sec, target, val in evs:
        if out and out[-1][0] > 0 and sec - prev <= FAHRT_S:
            out[-1] = [out[-1][0], target, val]
        else:
            out.append([sec, target, val])
        prev = sec
    return out


def home_seconds(persons: dict[str, list], day: date) -> float | None:
    """Wie lange war am Tag ab 6 Uhr jemand zu Hause? None = keine verwertbaren Personen im Verlauf."""
    start = dt_util.start_of_local_day(day)
    lo, hi = start + timedelta(hours=6), start + timedelta(days=1)
    spans: list[tuple[datetime, datetime]] = []
    known = False
    for states in persons.values():
        rows = sorted((s for s in states if s.state not in ("unknown", "unavailable")), key=lambda s: s.last_changed)
        for i, st in enumerate(rows):
            a = max(lo, dt_util.as_local(st.last_changed))
            e = min(hi, dt_util.as_local(rows[i + 1].last_changed)) if i + 1 < len(rows) else hi
            if a >= e:
                continue
            known = True
            if st.state == "home":
                spans.append((a, e))
    if not known:
        return None
    total, end = 0.0, lo
    for a, e in sorted(spans):
        if e > end:
            total += (e - max(a, end)).total_seconds()
            end = e
    return total


def build_plan(day: dict[str, list], today: date, now: datetime, jitter_min: int, rng: random.Random,
               room_of: Callable[[str], str] = lambda e: e) -> tuple[list[dict], dict[str, dict]]:
    """Plan für den Rest von „today“ nach den Schaltvorgängen des Vorlagetags (``day_events`` je Gerät).

    Geräte eines Raums werden gemeinsam verschoben, damit Licht und Rollo in der echten Reihenfolge bleiben.
    Rückgabe: (geplante Schaltvorgänge ab jetzt, Sollzustand je Gerät jetzt).
    """
    start = dt_util.start_of_local_day(today)
    last_s = (start + timedelta(days=1) - start).total_seconds() - 1
    rooms: dict[str, list[tuple[float, str, str, int | None]]] = {}
    for eid, evs in day.items():
        for sec, target, val in evs:
            rooms.setdefault(room_of(eid), []).append((sec, eid, target, val))
    plan: list[dict] = []
    initial: dict[str, dict] = {}
    for evs in rooms.values():
        evs.sort(key=lambda x: x[0])
        prev, moved, shift = None, 0.0, 0.0
        for sec, eid, target, val in evs:
            if sec > 0:  # Ausgangszustand bleibt bei Mitternacht, alles andere wird verschoben
                if prev is None or sec - prev > BLOCK_S:
                    shift = max(rng.uniform(-jitter_min, jitter_min) * 60, moved + 60 - sec)
                prev = sec
                sec = moved = min(max(sec + shift, moved), last_s)
            when = start + timedelta(seconds=sec)
            item = {"ts": when.timestamp(), "entity": eid, "target": target, "value": val}
            if when <= now:
                initial[eid] = item
            else:
                plan.append(item)
    plan.sort(key=lambda x: x["ts"])
    return plan, initial


def pick_day(days: dict[date, int], today: date, rng: random.Random) -> date | None:
    """Vorlage wählen: derselbe Wochentag mit Schaltvorgängen, sonst irgendein Tag mit Schaltvorgängen."""
    cands = [d for d, n in days.items() if n and d < today]
    same = [d for d in cands if d.weekday() == today.weekday()]
    pool = same or cands
    return rng.choice(sorted(pool)) if pool else None


class PresenceSimulator:
    """Plant und schaltet die Simulation."""

    def __init__(self, hass: HomeAssistant, monitor: AlertMonitor) -> None:
        self.hass = hass
        self.monitor = monitor
        self.rng = random.Random()
        self._unsubs: list[Callable[[], None]] = []
        self._timers: list[Callable[[], None]] = []
        self._check_pending: Callable[[], None] | None = None
        self.active = False
        self.source: date | None = None
        self.plan: list[dict] = []
        self.log: list[dict] = []
        self.note = ""
        self._key = ""
        self._gen = 0
        self._store: Store = Store(hass, 1, f"{DOMAIN}.simulation")
        # tage: Datum → {Gerät: Schaltvorgänge}; sim: simulierte Tage; an: von der Simulation eingeschaltet; heute: Vorlage
        self.data: dict[str, Any] = {"tage": {}, "sim": [], "an": [], "heute": {}, "stand": STAND}
        self._ready = False
        self._soll: dict[str, dict] = {}                 # Gerät → zuletzt fälliger Schaltvorgang
        self._pause: dict[str, str] = {}                 # Gerät → Grund, warum er noch nicht ausgeführt ist
        self._frist: dict[str, tuple[str, float]] = {}   # Gerät → (Art, Zeitpunkt) kleine Zufallspause vor dem Nachholen
        self._fahrt: dict[str, tuple[bool, float]] = {}  # Rollo → (fährt zu, gilt bis): Stand, solange es noch fährt
        self._tv_timer: Callable[[], None] | None = None
        self._tv_shift = (0.0, 0.0)

    # ---------- Einstellungen ----------
    @property
    def cfg(self) -> dict:
        return self.monitor.layout.get("presence_sim", {})

    def entities(self) -> list[str]:
        tv = self.cfg.get("tv_light") or ""
        return [e for e in self.cfg.get("entities", []) if e.split(".", 1)[0] in DOMAINS and e != tv]

    def should_run(self) -> bool:
        cfg = self.cfg
        if not cfg.get("enabled") or not (self.entities() or cfg.get("tv_light")):
            return False
        sw = cfg.get("switch") or ""
        st = self.hass.states.get(sw) if sw else None
        if st is not None and st.state == "on":
            return True
        mode = self.monitor.house.mode
        if mode not in (cfg.get("modes") or ["urlaub"]):
            return False
        hours = cfg.get("away_h", 2)
        if mode != "abwesend" or self.active or not hours:
            return True
        # Abwesend: erst wenn alle länger weg sind, und erst wenn es dunkel ist
        since = (self.monitor.book.mode or {}).get("since") or 0
        return time.time() - since >= hours * 3600 and self._dunkel()

    # ---------- Lebenszyklus ----------
    async def async_load(self) -> None:
        raw = await self._store.async_load()
        if isinstance(raw, dict):
            for k, v in self.data.items():
                if isinstance(raw.get(k), type(v)):
                    self.data[k] = raw[k]
            self.data["stand"] = raw["stand"] if isinstance(raw.get("stand"), int) else 1
            if self.data["stand"] < STAND:
                for day in self.data["tage"].values():
                    for eid, evs in day.items():
                        if eid.startswith("cover."):
                            day[eid] = fold_moves(evs)

    def _save(self) -> None:
        self._store.async_delay_save(lambda: self.data, 2)

    @callback
    def async_start(self) -> None:
        self._unsubs.append(self.monitor.store.async_add_listener(lambda _l: self.async_check()))
        self._unsubs.append(self.monitor.book.async_add_listener(lambda _s: self.async_check()))
        self._unsubs.append(self.hass.bus.async_listen(EVENT_STATE_CHANGED, self._on_state))
        self._unsubs.append(async_track_time_change(self.hass, self._midnight, hour=0, minute=0, second=5))
        self._unsubs.append(takt(self.hass).anmelden(self._tick, alle=2))
        # Beim Start von Home Assistant warten, bis Geräte und Dienste da sind
        self._ready = self.hass.is_running
        if self._ready:
            self.async_check()
        else:
            self._unsubs.append(self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, self._on_started))

    @callback
    def _on_started(self, _event: Event) -> None:
        self._ready = True
        self.async_check()

    @callback
    def async_stop(self) -> None:
        for u in self._unsubs:
            with contextlib.suppress(Exception):
                u()
        self._unsubs.clear()
        self._cancel()
        if self._check_pending:
            self._check_pending()
            self._check_pending = None

    @callback
    def _on_state(self, event: Event) -> None:
        eid = event.data.get("entity_id")
        if eid and eid == self.cfg.get("switch"):
            self.async_check()
        if eid in self.data["an"] and (new := event.data.get("new_state")) is not None and new.state == "off":
            self._merke_an(eid, False)

    @callback
    def async_check(self) -> None:
        """Nach Änderungen (Modus, Einstellungen, Schalter) kurz gesammelt prüfen."""
        if self._check_pending:
            return

        @callback
        def _run(_now: Any) -> None:
            self._check_pending = None
            self._evaluate()

        self._check_pending = async_call_later(self.hass, 0.5, _run)

    @callback
    def _evaluate(self) -> None:
        if not self._ready:
            return
        run = self.should_run()
        cfg = self.cfg
        key = f"{sorted(self.entities())}|{cfg.get('weeks')}|{cfg.get('jitter')}|{cfg.get('tv_light')}"
        if run and (not self.active or key != self._key):
            why = "Einstellungen geändert" if self.active else self._reason()
            self.active = True
            self._key = key
            self._log("start", f"Simulation gestartet ({why})")
            self.hass.async_create_task(self.async_replan())
            self._melden()
        elif not run and (self.active or self.data["an"]):
            war = self.active
            self.active = False
            self._cancel()
            self.plan = []
            self.source = None
            self._soll.clear()
            self._pause.clear()
            self._frist.clear()
            if war:
                self._log("stop", f"Simulation beendet ({self._reason(stop=True)})")
            self._aufraeumen()
            if war:
                self._melden()

    @callback
    def _melden(self) -> None:
        """Panel (Schild in der Kopfzeile) und Entität auffrischen."""
        self.monitor.book._changed()  # noqa: SLF001
        self.monitor._schedule(0)  # noqa: SLF001

    @callback
    def _aufraeumen(self) -> None:
        """Am Ende: von der Simulation eingeschaltete Lichter aus (Fernseher-Lampe immer)."""
        tv = self.cfg.get("tv_light") or ""
        off = [e for e in self.data["an"] if (self.cfg.get("cleanup", True) or e == tv)
               and (st := self.hass.states.get(e)) is not None and st.state == "on"]
        self.data["an"] = []
        self._save()
        if off:
            self._log("schalten", f"Aufgeräumt: {', '.join(self._name(e) for e in off)} aus")
        for e in off:
            self.hass.async_create_task(self._call(e, "turn_off", {}))

    def _reason(self, stop: bool = False) -> str:
        sw = self.cfg.get("switch") or ""
        st = self.hass.states.get(sw) if sw else None
        if not self.cfg.get("enabled"):
            return "ausgeschaltet"
        if st is not None and st.state == "on" and not stop:
            return f"Schalter {self._name(sw)}"
        from .const import HOUSE_MODE_NAMES
        return f"Hausmodus {HOUSE_MODE_NAMES.get(self.monitor.house.mode, self.monitor.house.mode)}"

    @callback
    def _midnight(self, _now: Any) -> None:
        if self.active:
            self.hass.async_create_task(self.async_replan())
        elif self.cfg.get("enabled") and self.entities():
            # Gestern als mögliche Vorlage sichern, bevor der Recorder den Tag löscht
            self.hass.async_create_task(self._collect(1))

    @callback
    def _cancel(self) -> None:
        self._gen += 1
        for u in self._timers:
            with contextlib.suppress(Exception):
                u()
        self._timers.clear()
        if self._tv_timer:
            self._tv_timer()
            self._tv_timer = None

    # ---------- Räume, Rollos und Tageslicht ----------
    def _area(self, eid: str) -> str:
        entry = er.async_get(self.hass).async_get(eid)
        if entry is None:
            return ""
        if not entry.area_id and entry.device_id and (dev := dr.async_get(self.hass).async_get(entry.device_id)):
            return dev.area_id or ""
        return entry.area_id or ""

    def _group(self, area: str, cat: str) -> list[str]:
        """Geräte einer Art im Raum (Raummodell des Alarmmanagers, ohne Ausgeblendetes)."""
        return next((r.groups.get(cat, []) for r in self.monitor._rooms if r.area_id == area), []) if area else []  # noqa: SLF001

    def _rollos(self, area: str) -> list[str]:
        out = []
        for e in self._group(area, "cover"):
            st = self.hass.states.get(e)
            if (st is not None and st.state not in ("unavailable", "unknown") and st.attributes.get("device_class") not in KEIN_ROLLO
                    and not AWNING_RE.search(f"{e} {st.attributes.get('friendly_name') or ''}")):
                out.append(e)
        return out

    def _zu(self, eid: str) -> bool:
        zu, bis = self._fahrt.get(eid, (False, 0.0))
        if time.time() < bis:
            return zu
        st = self.hass.states.get(eid)
        pos = st.attributes.get("current_position") if st else None
        return pos <= ZU_PCT if isinstance(pos, (int, float)) else bool(st and st.state == "closed")

    def _dunkel(self, at: datetime | None = None) -> bool:
        loc, height = get_astral_location(self.hass)
        return loc.solar_elevation(at or dt_util.utcnow(), height) <= DUNKEL_GRAD

    def _licht_sperre(self, eid: str, at: datetime | None = None, zu: Callable[[str], bool] | None = None) -> str:
        """Warum Licht jetzt (oder in der Vorschau zu ``at``) nicht angehen soll; leer = darf."""
        cfg = self.cfg
        if cfg.get("only_dark", True) and not self._dunkel(at):
            return "noch hell"
        area = self._area(eid)
        if cfg.get("behind_covers", True) and area not in cfg.get("visible", []):
            rollos = self._rollos(area)
            if rollos and all((zu or self._zu)(e) for e in rollos):
                return "Rollo unten" if len(rollos) == 1 else "Rollos unten"
        return ""

    def _sperre(self, item: dict) -> str:
        """Warum ein Schaltvorgang gerade nicht ausgeführt werden soll; leer = darf."""
        eid, target, val = item["entity"], item["target"], item["value"]
        if not eid.startswith("cover."):
            return self._licht_sperre(eid) if target == "on" else ""
        if not self.cfg.get("safe", True):
            return ""
        if self.monitor.weather.info.get("wind"):
            return "Sturm"
        st = self.hass.states.get(eid)
        pos = st.attributes.get("current_position") if st else None
        if target == "closed" or (val is not None and isinstance(pos, (int, float)) and val < pos):
            offen = [c for c in self._group(self._area(eid), "contact") if (cs := self.hass.states.get(c)) and cs.state == "on"]
            if offen:
                return f"{self._name(offen[0])} offen"
        return ""

    # ---------- Planen ----------
    async def async_fetch(self, entity_ids: list[str], start: datetime, end: datetime) -> dict[str, list]:
        """Verlauf aus dem Recorder (in Tests ersetzbar)."""
        if "recorder" not in self.hass.config.components:
            return {}
        from homeassistant.components.recorder import get_instance, history

        # Personen melden laufend neue Standorte: dort nur echte Zustandswechsel lesen
        persons = [e for e in entity_ids if e.startswith("person.")]
        devices = [e for e in entity_ids if e not in persons]

        def _query() -> dict[str, list]:
            out: dict[str, list] = {}
            for ids, nur_wechsel in ((devices, False), (persons, True)):
                if ids:
                    out.update(history.get_significant_states(
                        self.hass, start, end, ids,
                        include_start_time_state=True, significant_changes_only=nur_wechsel, no_attributes=nur_wechsel,
                    ))
            return out

        return await get_instance(self.hass).async_add_executor_job(_query)

    async def _collect(self, days: int) -> None:
        """Gute Tage aus dem Verlauf in den eigenen Speicher übernehmen."""
        ents = self.entities()
        persons = self.hass.states.async_entity_ids("person")
        today = dt_util.now().date()
        first = today - timedelta(days=days)
        try:
            hist = await self.async_fetch([*ents, *persons], dt_util.start_of_local_day(first), dt_util.start_of_local_day(today))
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Anwesenheits-Simulation: Verlauf nicht lesbar: %s", err)
            return
        pers = {e: s for e, s in hist.items() if e.startswith("person.")}
        tage = self.data["tage"]
        for i in range(days):
            d = first + timedelta(days=i)
            key = d.isoformat()
            if key in self.data["sim"]:
                continue
            home = home_seconds(pers, d)
            if home is not None and home < MIN_ZUHAUSE_S:
                continue
            for eid in ents:
                evs = day_events(hist.get(eid, []), d)
                # Alter Stand: Rollofahrten neu aus dem Verlauf lesen, wenn er den ganzen Tag noch hat
                neu = eid.startswith("cover.") and self.data["stand"] < STAND and evs and evs[0][0] == 0
                if evs and (neu or eid not in tage.get(key, {})):
                    tage.setdefault(key, {})[eid] = [list(e) for e in evs]
        for key in sorted(tage)[:-TAGE_MAX]:
            del tage[key]
        if hist and days > 1:
            self.data["stand"] = STAND
        self._save()

    def _vorlagen(self, today: date) -> dict[date, int]:
        """Schaltvorgänge je gespeichertem Tag; nur die letzten „weeks“ Wochen mit Anwesenheit."""
        ents = self.entities()
        counts = {}
        for key, day in self.data["tage"].items():
            n = sum(sum(1 for e in day.get(eid, []) if e[0] > 0) for eid in ents)
            if n and key not in self.data["sim"] and (d := date.fromisoformat(key)) < today:
                counts[d] = n
        return {d: counts[d] for d in sorted(counts)[-int(self.cfg.get("weeks", 2)) * 7:]}

    def _tag(self, source: date) -> dict[str, list]:
        day = self.data["tage"].get(source.isoformat(), {})
        return {e: day[e] for e in self.entities() if e in day}

    def _raum(self, eid: str) -> str:
        return self._area(eid) or eid

    async def async_replan(self) -> None:
        self._cancel()
        gen = self._gen
        cfg = self.cfg
        now = dt_util.now()
        today = now.date()
        key = today.isoformat()
        if key not in self.data["sim"]:
            self.data["sim"] = [*self.data["sim"], key][-SIM_MAX:]
        self._tv_shift = (self.rng.uniform(-15, 15), self.rng.uniform(-15, 15))
        if self.entities():
            await self._collect(int(cfg.get("weeks", 2)) * 7)
        if gen != self._gen or not self.active:
            return
        self._soll.clear()
        self._pause.clear()
        self._frist.clear()
        if not self.entities():  # nur die Fernseher-Lampe
            self.source, self.plan, self.note = None, [], ""
            for eid in [e for e in self.data["an"] if e != cfg.get("tv_light")]:
                await self._call(eid, "turn_off", {})
            self._tv_check()
            return
        days = self._vorlagen(today)
        # Nach einem Neustart am selben Tag bei derselben Vorlage bleiben
        heute = self.data["heute"]
        alt = date.fromisoformat(heute["vorlage"]) if heute.get("tag") == key and heute.get("vorlage") else None
        self.source = alt if alt in days else pick_day(days, today, self.rng)
        if self.source is None:
            self.plan = []
            self.note = "Kein Tag mit Schaltvorgängen gefunden, an dem jemand zu Hause war (Recorder aktiv?)."
            self._log("hinweis", self.note)
            self._tv_check()
            return
        self.data["heute"] = {"tag": key, "vorlage": self.source.isoformat()}
        self._save()
        self.note = ""
        plan, initial = build_plan(self._tag(self.source), today, now, int(cfg.get("jitter", 15)), self.rng, self._raum)
        self.plan = plan
        self._log("plan", f"Vorlage: {self.source.strftime('%d.%m.%Y')}, {len(plan)} Schaltvorgänge bis Mitternacht")
        # Licht vom Vortag, das am Vorlagetag nicht vorkommt, nicht brennen lassen
        for eid in self.data["an"]:
            if eid not in initial and eid != cfg.get("tv_light"):
                initial[eid] = {"ts": now.timestamp(), "entity": eid, "target": "off", "value": None}
        for item in plan:
            self._timers.append(async_track_point_in_time(
                self.hass, self._make_fire(item, gen), dt_util.utc_from_timestamp(item["ts"])))
        # Zustand wie zur selben Uhrzeit am Vorlagetag herstellen (Rollos zuerst, danach richtet sich das Licht)
        for eid, item in sorted(initial.items(), key=lambda x: not x[0].startswith("cover.")):
            if gen != self._gen:
                return
            if eid not in self._soll:
                await self._faellig(item, nur_wenn_anders=True)
        self._tv_check()

    def _make_fire(self, item: dict, gen: int) -> Callable[[datetime], None]:
        @callback
        def _fire(_now: datetime) -> None:
            if gen != self._gen or not self.active:
                return
            with contextlib.suppress(ValueError):
                self.plan.remove(item)
            self.hass.async_create_task(self._faellig(item))
        return _fire

    def _differs(self, eid: str, item: dict) -> bool:
        st = self.hass.states.get(eid)
        if st is None or st.state in ("unavailable", "unknown"):
            return False
        n = _norm(st)
        return n is None or n[0] != item["target"]

    # ---------- Schalten ----------
    async def _faellig(self, item: dict, nur_wenn_anders: bool = False) -> None:
        """Ein Schaltvorgang ist dran: ausführen, oder mit Grund aufschieben."""
        eid = item["entity"]
        self._soll[eid] = item
        self._pause.pop(eid, None)
        self._frist.pop(eid, None)
        if nur_wenn_anders and not self._differs(eid, item):
            return
        st = self.hass.states.get(eid)
        if item["target"] == "off" and st is not None and st.state == "off":
            return  # war ausgelassen oder ist schon aus
        if grund := self._sperre(item):
            if eid in self.data["an"]:
                return  # brennt schon; ausschalten übernimmt der Takt
            self._pause[eid] = grund
            self._log("aus", f"{self._name(eid)} {self._aktion(item)} ausgelassen, {grund}", eid)
            return
        await self._apply(item)

    def _reif(self, eid: str, art: str, lo: float, hi: float) -> bool:
        """Kleine Zufallspause (Minuten), damit nicht alles in derselben Minute schaltet."""
        now = time.time()
        if self._frist.get(eid, ("",))[0] != art:
            self._frist[eid] = (art, now + self.rng.uniform(lo, hi) * 60)
        if now < self._frist[eid][1]:
            return False
        del self._frist[eid]
        return True

    @callback
    def _tick(self, _now: Any) -> None:
        """Jede Minute: Abwesend-Wartezeit, Aufgeschobenes nachholen, Licht hinter geschlossenen Rollos aus."""
        if not self._ready or not self.cfg.get("enabled"):
            return
        if not self.active:
            if self.should_run():
                self.async_check()
            return
        spanne = min(10, int(self.cfg.get("jitter", 15)))
        for eid, item in list(self._soll.items()):
            grund = self._sperre(item)
            if eid in self._pause:
                if grund:
                    self._pause[eid] = grund
                    self._frist.pop(eid, None)
                elif self._reif(eid, "frei", 0, spanne):
                    del self._pause[eid]
                    self.hass.async_create_task(self._apply(item))
            elif item["target"] == "on" and eid in self.data["an"]:
                if not grund:
                    self._frist.pop(eid, None)
                elif self._reif(eid, "sperre", 2, 6):
                    self._pause[eid] = grund
                    self._log("schalten", f"{self._name(eid)} aus, {grund.replace('noch hell', 'es ist hell')}", eid)
                    self.hass.async_create_task(self._call(eid, "turn_off", {}))
        self._tv_check()

    async def _call(self, eid: str, service: str, data: dict[str, Any]) -> bool:
        try:
            await self.hass.services.async_call(eid.split(".", 1)[0], service, {"entity_id": eid, **data}, blocking=True)
        except Exception as err:  # noqa: BLE001
            self._log("fehler", f"{self._name(eid)}: {err}"[:160], eid)
            return False
        if service == "turn_off":
            self._merke_an(eid, False)
        return True

    @callback
    def _merke_an(self, eid: str, an: bool) -> None:
        if (eid in self.data["an"]) != an:
            self.data["an"] = [*self.data["an"], eid] if an else [e for e in self.data["an"] if e != eid]
            self._save()

    async def _apply(self, item: dict) -> None:
        eid, target, val = item["entity"], item["target"], item["value"]
        domain = eid.split(".", 1)[0]
        if not self.active:
            return
        data: dict[str, Any] = {}
        st = self.hass.states.get(eid)
        if domain == "cover":
            self._fahrt[eid] = (self._item_zu(item), time.time() + 180)
            if val is not None and st is not None and "current_position" in st.attributes:
                service, data["position"] = "set_cover_position", val
            else:
                service = "close_cover" if target == "closed" else "open_cover"
        else:
            service = "turn_on" if target == "on" else "turn_off"
            if domain == "light" and target == "on" and val:
                data["brightness"] = val
            if target == "on" and (st is None or st.state != "on"):
                self._merke_an(eid, True)  # vor dem Dienst, damit ein Ende währenddessen das Licht mit aufräumt
        if await self._call(eid, service, data):
            self._log("schalten", f"{self._name(eid)} {self._aktion(item)}", eid)

    # ---------- Fernseher ----------
    def _tv_an(self) -> bool:
        """Soll die Fernseher-Lampe jetzt flackern? Fenster je Abend um bis zu 15 Minuten verschoben."""
        cfg = self.cfg
        eid = cfg.get("tv_light") or ""
        st = self.hass.states.get(eid) if eid else None
        if not self.active or st is None or st.state in ("unavailable", "unknown"):
            return False
        now = dt_util.now()
        t = now.hour * 60 + now.minute
        von, bis = (int(cfg[k][:2]) * 60 + int(cfg[k][3:]) + d for k, d in zip(("tv_from", "tv_to"), self._tv_shift, strict=True))
        if not (von <= t < bis if von < bis else t >= von or t < bis):
            return False
        return self._dunkel() and not self._licht_sperre(eid)

    @callback
    def _tv_check(self) -> None:
        eid = self.cfg.get("tv_light") or ""
        if self._tv_timer is None and self._tv_an():
            self._log("schalten", f"{self._name(eid)}: Fernseher an", eid)
            self._tv_schritt(None)
        elif self._tv_timer is None and eid in self.data["an"]:  # z. B. Neustart nach Ende des Zeitfensters
            self.hass.async_create_task(self._call(eid, "turn_off", {}))

    @callback
    def _tv_schritt(self, _now: Any) -> None:
        self._tv_timer = None
        eid = self.cfg.get("tv_light") or ""
        if not self._tv_an():
            if eid in self.data["an"]:
                self._log("schalten", f"{self._name(eid)}: Fernseher aus", eid)
                self.hass.async_create_task(self._call(eid, "turn_off", {}))
            return
        st = self.hass.states.get(eid)
        modes = (st.attributes.get("supported_color_modes") if st else None) or []
        dimmbar = any(m != "onoff" for m in modes)
        if st is None or st.state != "on" or dimmbar:
            if st is None or st.state != "on":
                self._merke_an(eid, True)
            data = {"brightness_pct": self.rng.randint(15, 55)} if dimmbar else {}
            self.hass.async_create_task(self._call(eid, "turn_on", data))
        self._tv_timer = async_call_later(self.hass, self.rng.uniform(8, 35), self._tv_schritt)

    # ---------- Ausgabe ----------
    def _name(self, eid: str) -> str:
        st = self.hass.states.get(eid)
        return (st.attributes.get("friendly_name") if st else None) or eid

    @callback
    def _log(self, typ: str, text: str, eid: str | None = None) -> None:
        self.log.append({"ts": round(time.time(), 1), "type": typ, "text": text, **({"entity": eid} if eid else {})})
        del self.log[:-LOG_MAX]
        _LOGGER.debug("Anwesenheits-Simulation: %s", text)

    @staticmethod
    def _aktion(item: dict) -> str:
        if item["entity"].startswith("cover.") and item["value"] is not None and 0 < item["value"] < 100:
            return f"auf {item['value']} %"
        return ACTION_TXT.get(item["target"], item["target"])

    def _vorschau(self, plan: list[dict], initial: dict[str, dict] | None = None) -> list[dict]:
        """Plan mit Grund, falls ein Licht voraussichtlich ausgelassen wird (Rollostand läuft im Plan mit)."""
        pos: dict[str, bool] = {}
        for item in (initial or {}).values():
            if item["entity"].startswith("cover."):
                pos[item["entity"]] = self._item_zu(item)
        weg: set[str] = set()
        out = []
        for p in plan:
            eid, grund = p["entity"], ""
            if eid.startswith("cover."):
                pos[eid] = self._item_zu(p)
            elif p["target"] == "on":
                grund = self._licht_sperre(eid, dt_util.utc_from_timestamp(p["ts"]), lambda e: pos.get(e, self._zu(e)))
                (weg.add if grund else weg.discard)(eid)
            elif eid in weg:  # war ausgelassen, also gibt es nichts auszuschalten
                weg.discard(eid)
                continue
            out.append({"ts": p["ts"], "entity": eid, "name": self._name(eid), "action": self._aktion(p), "skip": grund})
        return out[:60]

    @staticmethod
    def _item_zu(item: dict) -> bool:
        return item["value"] <= ZU_PCT if item["value"] is not None else item["target"] == "closed"

    async def async_preview(self) -> dict:
        """Status samt Plan für heute, auch wenn die Simulation gerade nicht läuft (nichts wird geschaltet)."""
        if self.active or not self.entities():
            return self.status()
        await self._collect(int(self.cfg.get("weeks", 2)) * 7)
        now = dt_util.now()
        source = pick_day(self._vorlagen(now.date()), now.date(), self.rng)
        res = self.status()
        if source is None:
            return {**res, "note": "Kein Tag mit Schaltvorgängen gefunden, an dem jemand zu Hause war (Recorder aktiv?)."}
        plan, initial = build_plan(self._tag(source), now.date(), now, int(self.cfg.get("jitter", 15)), self.rng, self._raum)
        rows = self._vorschau(plan, initial)
        return {**res, "preview": True, "source": source.isoformat(), "next": rows, "planned": len(rows)}

    def status(self) -> dict:
        return {
            "active": self.active,
            "source": self.source.isoformat() if self.source else None,
            "note": self.note,
            "preview": False,
            "days": len(self._vorlagen(dt_util.now().date())),
            "next": self._vorschau(self.plan),
            "planned": len(self.plan),
            "waiting": [{"entity": e, "name": self._name(e), "action": self._aktion(self._soll[e]), "why": g}
                        for e, g in self._pause.items() if e in self._soll],
            "log": self.log[-20:],
        }
