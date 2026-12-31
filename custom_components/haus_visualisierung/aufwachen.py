"""Sanft aufwachen: Licht, Rollos und Musik gehen je Schlafzimmer langsam an (Layout ``wecken.rooms.<Bereich>``).

Weckzeit: Wochenplan je Raum. Ein gewählter Kalender weckt vor dem ersten Termin des Tages, aber nur früher als der
Plan, nie später; Tage ohne Weckzeit und ganztägige Termine zählen nicht. Feiertage kommen vom Arbeitstag-Sensor
(Integration „Workday“). Einmalig ändern gilt vor Plan und Kalender, Auslassen für einen Tag.

Ablauf um die Weckzeit T: Licht ab T − light_min warm von 1 % bis light_to; Rollos in vier Schritten in den letzten
cover_min Minuten, mit ``sun`` frühestens ab Sonnenaufgang (dann entsprechend später, auch nach „Bin wach“); Musik ab T
leise und dann lauter. Geräte werden nur heller, lauter und weiter geöffnet, nie zurückgestellt. Wer das Licht von Hand
ausschaltet, beendet das Wecken samt Rollos. „Bin wach“ hält die Musik an und lässt das Licht an, „Noch 10 Minuten“
pausiert die Musik und verschiebt T.

Bei „Abwesend“ und „Urlaub“ wird nicht geweckt. Der Hausmodus selbst bleibt unverändert: „Zuhause“ könnte die
Alarmanlage unscharf schalten.
"""

from __future__ import annotations

import contextlib
import copy
import logging
import re
import time
from collections.abc import Callable
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store
from homeassistant.helpers.sun import get_astral_event_date
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .musik import async_call, fav_call, fav_user, feat, is_playing, music_players, volume_call, volume_pct
from .takt import takt

if TYPE_CHECKING:
    from .alerts import AlertMonitor

_LOGGER = logging.getLogger(__name__)

AWAY = ("abwesend", "urlaub")
SNOOZE_S = 600
AFTER_S = 1800            # so lange nach der Weckzeit bleiben die Knöpfe stehen
EARLIEST = 4              # der Kalender weckt nicht vor 4 Uhr (Termine nach Mitternacht)
CAL_S = 900               # Kalender so oft lesen
STEPS = 4                 # Rollos in so vielen Schritten
WARM = (2200, 2700)       # Lichtfarbe am Anfang und am Ende (Kelvin)
COVER_CLASSES = (None, "blind", "shutter", "shade", "curtain")
F_TRANSITION, F_COVER_POS, F_PAUSE = 32, 4, 1
UNAV = ("unavailable", "unknown")
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")

ROOM: dict[str, Any] = {
    "on": False,
    "week": [{"on": d < 5, "time": "06:30"} for d in range(7)],   # Montag zuerst
    "holiday": True,                                              # an Feiertagen nicht wecken
    "cal": "", "lead": 60,                                        # Kalender, Minuten vor dem ersten Termin
    "light": True, "light_min": 30, "light_to": 60,
    "cover": True, "cover_min": 15, "cover_to": 100, "sun": True,
    "music": True, "player": "", "fav": {}, "vol_from": 5, "vol_to": 20, "vol_min": 5,
    "off": [],                                                    # Lichter und Rollos des Raums, die nicht mitmachen
}
_RANGE = {"lead": (0, 240), "light_min": (5, 90), "light_to": (5, 100), "cover_min": (1, 60), "cover_to": (10, 100),
          "vol_from": (1, 100), "vol_to": (1, 100), "vol_min": (1, 60)}
_HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
_EID = re.compile(r"^(light|cover)\.[a-z0-9_]+$")


def _match(val: Any, pattern: str) -> str:
    return val if isinstance(val, str) and re.fullmatch(pattern, val) else ""


def _room(raw: dict) -> dict:
    out = copy.deepcopy(ROOM)
    for key, cur in ROOM.items():
        if isinstance(cur, bool) and isinstance(raw.get(key), bool):
            out[key] = raw[key]
    for key, (lo, hi) in _RANGE.items():
        val = raw.get(key)
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            out[key] = int(max(lo, min(hi, val)))
    out["vol_to"] = max(out["vol_from"], out["vol_to"])
    week = raw.get("week") if isinstance(raw.get("week"), list) else []
    for day, cur in zip(week, out["week"]):
        if isinstance(day, dict):
            cur["on"] = day["on"] if isinstance(day.get("on"), bool) else cur["on"]
            cur["time"] = day["time"] if isinstance(day.get("time"), str) and _HHMM.match(day["time"]) else cur["time"]
    out["cal"] = _match(raw.get("cal"), r"calendar\.[a-z0-9_]+")
    out["player"] = _match(raw.get("player"), r"media_player\.[a-z0-9_]+")
    fav = raw.get("fav")
    if isinstance(fav, dict) and isinstance(fav.get("id"), str) and fav["id"].strip():
        out["fav"] = {"id": fav["id"].strip()[:500], "n": str(fav.get("n") or "")[:60], "t": str(fav.get("t") or "music")[:20],
                      "q": "ma" if fav.get("q") == "ma" else "ha"}
    off = raw.get("off") if isinstance(raw.get("off"), list) else []
    out["off"] = [e for e in off if isinstance(e, str) and _EID.match(e)][:60]
    return out


def sanitize_wecken(raw: dict) -> dict:
    rooms = raw.get("rooms") if isinstance(raw.get("rooms"), dict) else {}
    return {"rooms": {a: _room(r) for a, r in list(rooms.items())[:20] if isinstance(a, str) and 0 < len(a) <= 80 and isinstance(r, dict)}}


def _local(ts: float) -> datetime:
    return dt_util.as_local(dt_util.utc_from_timestamp(ts))


def _at(day: date, hhmm: str) -> float:
    h, m = hhmm.split(":")
    return datetime(day.year, day.month, day.day, int(h), int(m), tzinfo=dt_util.get_default_time_zone()).timestamp()


def _part(now: float, start: float, end: float) -> float:
    return 1.0 if end <= start else max(0.0, min(1.0, (now - start) / (end - start)))


class Aufwachen:
    """Plant die Weckzeiten der Räume und führt das Wecken aus."""

    def __init__(self, hass: HomeAssistant, monitor: AlertMonitor) -> None:
        self.hass = hass
        self.monitor = monitor
        self._store: Store = Store(hass, 1, f"{DOMAIN}.aufwachen")
        self._unsubs: list[Callable[[], None]] = []
        self.once: dict[str, float] = {}      # Raum → einmalige Weckzeit
        self.skip: dict[str, list[str]] = {}  # Raum → ausgelassene Tage
        self.done: dict[str, str] = {}        # Raum → Tag, an dem schon geweckt wurde (Plan nicht noch einmal)
        self.runs: dict[str, dict] = {}       # Raum → laufendes Wecken
        self.covers: dict[str, dict] = {}     # Raum → Rollos, die noch öffnen {start, end, step}
        self._events: dict[str, dict[str, tuple[float, str]]] = {}  # Kalender → {Tag: (erster Termin, Titel)}
        self._free: set[str] = set()          # Feiertage laut Arbeitstag-Sensor
        self._read = 0.0
        self._bad: set[str] = set()           # beim letzten Lesen nicht erreichbar
        self._reading = False
        self._key: tuple = ()
        self._shown: dict = {}

    # ---------- Lebenszyklus ----------
    async def async_load(self) -> None:
        d = await self._store.async_load() or {}
        for key in ("once", "skip", "done", "runs", "covers"):
            if isinstance(d.get(key), dict):
                setattr(self, key, d[key])

    def _save(self) -> None:
        self._store.async_delay_save(lambda: {k: getattr(self, k) for k in ("once", "skip", "done", "runs", "covers")}, 2)

    @callback
    def async_start(self) -> None:
        self._unsubs += [takt(self.hass).anmelden(self._tick), self.hass.bus.async_listen(EVENT_STATE_CHANGED, self._on_state),
                         self.monitor.store.async_add_listener(lambda _l: self.step())]

    @callback
    def async_stop(self) -> None:
        for unsub in self._unsubs:
            with contextlib.suppress(Exception):
                unsub()
        self._unsubs.clear()

    # ---------- Einstellungen und Geräte ----------
    @property
    def rooms(self) -> dict[str, dict]:
        return {a: r for a, r in ((self.monitor.layout.get("wecken") or {}).get("rooms") or {}).items() if r.get("on")}

    def devices(self, area: str, domain: str, off: list[str]) -> list[str]:
        ents, devs = er.async_get(self.hass), dr.async_get(self.hass)
        out = []
        for st in self.hass.states.async_all(domain):
            e = ents.async_get(st.entity_id)
            if e is None or e.hidden_by or e.disabled_by or st.entity_id in off or st.state in UNAV:
                continue
            dev = devs.async_get(e.device_id) if e.device_id else None
            if (e.area_id or (dev.area_id if dev else None)) != area:
                continue
            if domain == "cover" and st.attributes.get("device_class") not in COVER_CLASSES:
                continue  # Garagentor, Tür, Markise …
            out.append(st.entity_id)
        return out

    def _player(self, area: str, room: dict) -> dict | None:
        rows = music_players(self.hass, self.monitor.layout)
        if room["player"]:
            return next((r for r in rows if r["eid"] == room["player"]), None)
        return next((r for r in rows if r["area"] == area), None)

    # ---------- Kalender und Feiertage ----------
    def _refresh(self, now: float) -> None:
        cals = tuple(sorted({r["cal"] for r in self.rooms.values() if r["cal"]}))
        key = (cals, any(r["holiday"] for r in self.rooms.values()), _local(now).date().isoformat())
        if not self.rooms or self._reading or (key == self._key and now - self._read < CAL_S):
            return
        self._key, self._read, self._reading = key, now, True
        self.hass.async_create_background_task(self._async_read(list(cals), key[1], _local(now).date()), "haus_aufwachen_lesen")

    async def _async_read(self, cals: list[str], holidays: bool, today: date) -> None:
        bad: set[str] = set()
        try:
            for eid in cals:
                try:
                    self._events[eid] = await self._async_events(eid, today)
                except Exception as err:  # noqa: BLE001 – Kalender weg: letzten Stand behalten
                    self._unreadable(bad, eid, f"Kalender {eid}", err)
            if holidays:
                try:
                    self._free = await self._async_free(today)
                except Exception as err:  # noqa: BLE001
                    self._unreadable(bad, "workday", "Arbeitstag-Sensor", err)
        finally:
            self._bad = bad
            if bad:
                self._read -= CAL_S - 60  # in einer Minute noch einmal, egal wie viele fehlen
            self._reading = False
        self.step()

    def _unreadable(self, bad: set[str], key: str, name: str, err: Exception) -> None:
        """Merken und nur beim ersten Mal warnen; ein gelöschter Kalender fehlt sonst jede Minute im Protokoll."""
        bad.add(key)
        _LOGGER.log(logging.DEBUG if key in self._bad else logging.WARNING, "Aufwachen: %s nicht lesbar: %s", name, err)

    async def _async_events(self, eid: str, today: date) -> dict[str, tuple[float, str]]:
        start = dt_util.start_of_local_day(today)
        res = await self.hass.services.async_call("calendar", "get_events", {
            "entity_id": eid, "start_date_time": start.isoformat(), "end_date_time": (start + timedelta(days=8)).isoformat()},
            blocking=True, return_response=True)
        out: dict[str, tuple[float, str]] = {}
        for ev in ((res or {}).get(eid) or {}).get("events") or []:
            raw = str(ev.get("start") or "")
            when = dt_util.parse_datetime(raw) if len(raw) > 10 else None  # nur Datum = ganztägig
            if when is None:
                continue
            ts = dt_util.as_utc(when).timestamp()
            day = _local(ts).date().isoformat()
            if _local(ts).hour >= EARLIEST and (day not in out or ts < out[day][0]):
                out[day] = (ts, str(ev.get("summary") or "Termin").strip()[:80])
        return out

    async def _async_free(self, today: date) -> set[str]:
        """Freie Tage unter denen, die der Arbeitstag-Sensor sonst als Arbeitstag führt (Samstag ist kein Feiertag)."""
        reg = er.async_get(self.hass)
        ent = next((e for e in reg.entities.values() if e.platform == "workday" and e.domain == "binary_sensor" and not e.disabled_by), None)
        if ent is None or not self.hass.services.has_service("workday", "check_date"):
            return set()
        entry = self.hass.config_entries.async_get_entry(ent.config_entry_id) if ent.config_entry_id else None
        work = (entry.options.get("workdays") if entry else None) or DAYS[:5]
        free = set()
        for day in (today + timedelta(days=n) for n in range(8)):
            if DAYS[day.weekday()] not in work:
                continue
            res = await self.hass.services.async_call("workday", "check_date", {"entity_id": ent.entity_id, "check_date": day.isoformat()},
                                                      blocking=True, return_response=True)
            if ((res or {}).get(ent.entity_id) or {}).get("workday") is False:
                free.add(day.isoformat())
        return free

    # ---------- Nächste Weckzeit ----------
    def next(self, area: str, room: dict, now: float) -> dict | None:
        """{at, src: plan | kalender | einmal, title?} – die nächste Weckzeit, die noch nicht begonnen hat."""
        once = self.once.get(area)
        once_day = _local(once).date().isoformat() if once else ""
        today, plan = _local(now).date(), None
        for n in range(8):
            day = today + timedelta(days=n)
            iso, entry = day.isoformat(), room["week"][day.weekday()]
            if not entry["on"] or iso in (once_day, self.done.get(area)) or iso in self.skip.get(area, []) or (room["holiday"] and iso in self._free):
                continue
            at, src, title = _at(day, entry["time"]), "plan", ""
            first = self._events.get(room["cal"], {}).get(iso) if room["cal"] else None
            # schon vorbei (Termin kam erst eben dazu): dann zur Zeit des Plans
            if first and now < (early := max(first[0] - room["lead"] * 60, _at(day, f"{EARLIEST:02d}:00"))) < at:
                at, src, title = early, "kalender", first[1]
            if at > now:
                plan = {"at": at, "src": src, **({"title": title} if title else {})}
                break
        if once and once > now and (plan is None or once < plan["at"]):
            return {"at": once, "src": "einmal"}
        return plan

    # ---------- Ablauf ----------
    @callback
    def _tick(self, _now: Any = None) -> None:
        self.step()

    @callback
    def step(self) -> None:
        if not self.hass.is_running:
            return  # beim Start fehlen noch Geräte
        now, rooms = time.time(), self.rooms
        self._refresh(now)
        away = self.monitor.house.mode in AWAY
        today = _local(now).date().isoformat()
        for area in [a for a, ts in self.once.items() if ts < now - 60 and a not in self.runs]:
            self.once.pop(area)  # verpasst, z. B. abwesend
            self._save()
        for area, days in list(self.skip.items()):
            if left := [d for d in days if d >= today]:
                self.skip[area] = left
            else:
                self.skip.pop(area)
        for area in list(self.runs):
            if area not in rooms or away:
                self.end(area, covers=False)
            elif now > self.runs[area]["at"] + AFTER_S:
                self.end(area, music=False)
        # aus, niemand da oder Home Assistant war lange weg (nicht abends öffnen)
        for area in [a for a, c in self.covers.items() if away or a not in rooms or not rooms[a]["cover"] or now > c["end"] + 3600]:
            self.covers.pop(area)
            self._save()
        if not away:
            for area, room in rooms.items():
                if area not in self.runs:
                    self._begin(area, room, now)
                if area in self.runs:
                    self._light(area, room, now)
                    self._music(area, room, now)
                if area in self.covers:
                    self._cover(area, room, now)
        self._show()

    def _begin(self, area: str, room: dict, now: float) -> None:
        # 15 s Vorlauf: Der Takt kommt alle 30 s, so beginnt es höchstens 15 s neben der Zeit
        nxt = self.next(area, room, now)
        if nxt is None:
            return
        lead = max(room["light_min"] if room["light"] else 0, room["cover_min"] if room["cover"] else 0) * 60
        if now < nxt["at"] - lead - 15:
            return
        at = nxt["at"]
        self.runs[area] = {"at": at, "start": max(now, at - room["light_min"] * 60), "src": nxt["src"], "lit": [], "music": "", "vol": -1}
        self.done[area] = _local(at).date().isoformat()
        if nxt["src"] == "einmal":
            self.once.pop(area, None)
        if room["cover"]:
            self._plan_covers(area, room, at, now)
        self._save()

    def _plan_covers(self, area: str, room: dict, at: float, now: float) -> None:
        start = max(now, at - room["cover_min"] * 60)
        if room["sun"]:
            rise = get_astral_event_date(self.hass, "sunrise", _local(at).date())
            if rise is not None and rise.timestamp() > start:
                start = rise.timestamp()
        self.covers[area] = {"start": start, "end": max(at, start + room["cover_min"] * 60), "step": self.covers.get(area, {}).get("step", 0)}

    def _call(self, domain: str, service: str, data: dict) -> None:
        self.hass.async_create_task(async_call(self.hass, domain, service, data))

    def _light(self, area: str, room: dict, now: float) -> None:
        run = self.runs[area]
        if not room["light"] or now < run["start"] - 15 or run.get("full"):
            return
        p = _part(now, run["start"], run["at"])
        pct = max(1, round(1 + (room["light_to"] - 1) * p))
        for eid in self.devices(area, "light", room["off"]):
            if eid in run.get("aus", []):
                continue  # von Hand ausgeschaltet
            st = self.hass.states.get(eid)
            modes = set(st.attributes.get("supported_color_modes") or [])
            data: dict[str, Any] = {"entity_id": eid}
            if not modes - {"onoff"}:
                if now < run["at"] - 15 or st.state == "on":
                    continue  # nicht dimmbar: erst zur Weckzeit
            else:
                if st.state == "on" and round((st.attributes.get("brightness") or 0) / 2.55) >= pct:
                    continue  # schon so hell oder heller
                data["brightness_pct"] = pct
                if modes - {"onoff", "brightness", "white"}:
                    data["color_temp_kelvin"] = round(max(WARM[0] + (WARM[1] - WARM[0]) * p, st.attributes.get("min_color_temp_kelvin") or 0))
                if int(st.attributes.get("supported_features") or 0) & F_TRANSITION:
                    data["transition"] = 2 if st.state != "on" else 25
            if eid not in run["lit"]:
                run["lit"].append(eid)
                self._save()
            self._call("light", "turn_on", data)
        if p >= 1:
            run["full"] = True
            self._save()

    def _cover(self, area: str, room: dict, now: float) -> None:
        job = self.covers[area]
        if now < job["start"] - 15:
            return
        step = min(STEPS, 1 + int(_part(now + 15, job["start"], job["end"]) * (STEPS - 1)))
        if step <= job["step"]:
            return
        pos = round(room["cover_to"] * step / STEPS)
        for eid in self.devices(area, "cover", room["off"]):
            st = self.hass.states.get(eid)
            if int(st.attributes.get("supported_features") or 0) & F_COVER_POS:
                if (st.attributes.get("current_position") or 0) < pos:
                    self._call("cover", "set_cover_position", {"entity_id": eid, "position": pos})
            elif step == STEPS and st.state != "open":
                self._call("cover", "open_cover", {"entity_id": eid})
        job["step"] = step
        if step == STEPS:
            self.covers.pop(area)
        self._save()

    def _music(self, area: str, room: dict, now: float) -> None:
        run = self.runs[area]
        if not room["music"] or now < run["at"] - 15 or run.get("still"):
            return
        row = self._player(area, room)
        st = self.hass.states.get(row["eid"]) if row else None
        if st is None or st.state in UNAV:
            return
        if not run["music"]:
            if is_playing(st):
                run["still"] = True  # läuft schon etwas: nicht unterbrechen
                self._save()
                return
            run.update(music=row["eid"], since=now, vol=room["vol_from"])
            if call := volume_call(st, room["vol_from"]):
                self._call(*call)
            fav = room["fav"]
            call = fav_call(self.hass, row["eid"], fav, row["ma"], fav_user(self.monitor.layout)) if fav and not run.get("paused") else None
            self._call(*(call or ("media_player", "media_play", {"entity_id": row["eid"]})))
            self._save()
            return
        have, soll = volume_pct(st), round(room["vol_from"] + (room["vol_to"] - room["vol_from"]) * _part(now, run["since"], run["since"] + room["vol_min"] * 60))
        if now - run["since"] > 60 and (not is_playing(st) or abs(have - run["vol"]) > 3):
            run["still"] = True  # von Hand angehalten oder Lautstärke geändert: nicht mehr eingreifen
            self._save()
        elif soll > run["vol"] and (call := volume_call(st, soll)):
            run["vol"] = soll
            self._call(*call)

    @callback
    def _on_state(self, event: Event) -> None:
        eid = event.data.get("entity_id")
        old, new = event.data.get("old_state"), event.data.get("new_state")
        if not self.runs or not eid.startswith("light.") or old is None or new is None or old.state != "on" or new.state != "off":
            return
        for area, run in list(self.runs.items()):
            if eid in run["lit"]:
                run["lit"].remove(eid)
                run.setdefault("aus", []).append(eid)
                self._save()
                if not run["lit"]:
                    self.end(area, covers=False)
                    self._show()

    def _pause(self, run: dict) -> None:
        st = self.hass.states.get(run["music"]) if run["music"] else None
        if is_playing(st):
            self._call("media_player", "media_pause" if feat(st, F_PAUSE) else "media_stop", {"entity_id": run["music"]})

    @callback
    def end(self, area: str, music: bool = True, covers: bool = True) -> None:
        """Wecken beenden; music = Musik anhalten, covers = wartende Rollos noch öffnen."""
        run = self.runs.pop(area, None)
        if run and music:
            self._pause(run)
        if not covers:
            self.covers.pop(area, None)
        self._save()

    # ---------- Bedienung (Befehl „wecken“) ----------
    @callback
    def command(self, area: str, action: str, at: str | None = None) -> dict:
        """set (einmalig ``at`` in Ortszeit), skip, reset (Änderung zurücknehmen), awake, snooze. Ergebnis {ok, text?}."""
        now, room, run = time.time(), self.rooms.get(area), self.runs.get(area)
        if room is None:
            return {"ok": False, "text": "Für diesen Raum ist kein Wecken eingerichtet"}
        if action in ("awake", "snooze") and run is None:
            return {"ok": False, "text": "Es wird gerade nicht geweckt"}
        if action == "awake":
            self.end(area)
        elif action == "snooze":
            self._pause(run)
            run.update(at=max(now, run["at"]) + SNOOZE_S, paused=bool(run["music"]) or run.get("paused", False), music="", vol=-1)
            run.pop("still", None)
            if area in self.covers:
                self._plan_covers(area, room, run["at"], now)
        elif action == "skip":
            nxt = self.next(area, room, now)
            if nxt and nxt["src"] == "einmal":
                self.once.pop(area, None)
            if nxt:
                self.skip[area] = sorted({*self.skip.get(area, []), _local(nxt["at"]).date().isoformat()})
        elif action == "reset":
            self.once.pop(area, None)
            self.skip.pop(area, None)
        elif action == "set":
            when = dt_util.parse_datetime(at or "")
            ts = dt_util.as_utc(when).timestamp() if when else 0  # ohne Zeitzone = Ortszeit
            if not now < ts < now + 8 * 86400:
                return {"ok": False, "text": "Die Weckzeit muss in den nächsten 7 Tagen liegen"}
            self.once[area] = ts
        self._save()
        self.step()
        return {"ok": True}

    # ---------- Anzeige ----------
    def snapshot(self) -> dict:
        """Fürs Panel: {Bereich: {next, run, skip, once, away}} für Räume mit eingeschaltetem Wecken."""
        now, out = time.time(), {}
        mode = self.monitor.house.mode
        for area, room in self.rooms.items():
            run = self.runs.get(area)
            out[area] = {"next": self.next(area, room, now), "run": {"at": run["at"], "snooze": bool(run.get("paused") and not run["music"])} if run else None,
                         "skip": self.skip.get(area, []), "once": area in self.once, "away": mode if mode in AWAY else ""}
        return out

    @callback
    def _show(self) -> None:
        snap = self.snapshot()
        if snap != self._shown:
            self._shown = snap
            self.monitor.book._notify()  # noqa: SLF001
