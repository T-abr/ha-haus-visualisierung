"""Standorte der Personen: Alter überwachen, veraltete abfragen (Einstellungen → Sicherheit → Standorte der Personen).

Hausmodus und Alarmanlage hängen an ``person.*``. Meldet sich ein Handy nicht mehr, bleibt dort der letzte Ort stehen.
- Alter: letzte Meldung der GPS-Tracker einer Person. Gezählt werden Zustandsänderungen und unveränderte Meldungen
  (``state_reported``), nicht das Wiederherstellen nach einem Neustart; darum eigener Speicher. Ein Router-Tracker, der
  die Person zuhause sieht, gilt als sicher. Personen ohne GPS-Tracker werden nicht überwacht.
- Stille Abfrage: ``request_location_update`` an die Companion-App, wenn das Handy ``ask_min`` Minuten schweigt, höchstens
  einmal pro Stunde. Ob das Handy antwortet, ist nicht garantiert (vor allem iOS).
- Hängt „Abwesend“ davon ab (mode.py), wird sofort gefragt: Der Hausmodus wartet auf veraltete Handys höchstens
  ``WAIT_S``; umgekehrt wird gefragt, wenn nur noch veraltete „zuhause“ das Umschalten verhindern.
- Rückfrage: Bleibt das Handy still, kommt einmal „Bist du zuhause?“ mit zwei Knöpfen. Die Antwort gilt, bis sich das
  Handy wieder meldet, höchstens ``ANSWER_S``. Sie schaltet die Alarmanlage nie unscharf.
- Warnregel „standort“: Hinweis, wenn der Standort trotz Abfrage veraltet bleibt.
"""

from __future__ import annotations

import contextlib
import logging
import time
from collections.abc import Callable, Iterable
from typing import TYPE_CHECKING, Any

from homeassistant.core import CoreState, Event, HomeAssistant, State, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event, async_track_state_report_event
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN, PANEL_URL_PATH
from .personen import person_id, quiet_payload
from .takt import takt

if TYPE_CHECKING:
    from .alerts import AlertMonitor

_LOGGER = logging.getLogger(__name__)

UNAV = ("unavailable", "unknown")
EVERY_S = 3600          # stille Abfrage höchstens einmal pro Stunde
GAP_S = 60              # dringende Abfragen und Knopf: Mindestabstand
WAIT_S = 300            # so lange wartet „Abwesend“ auf veraltete Handys; danach gilt ein Handy als stumm
ASK_FAST_S = 60         # dringend: nach einer Minute ohne Antwort beim Menschen nachfragen
ANSWER_S = 12 * 3600    # Antwort der Person gilt höchstens so lange
SEEN_STEP_S = 600       # Anzeige des Alters höchstens alle zehn Minuten nachziehen
ACT_HOME, ACT_AWAY = "HV_ORT_HOME_", "HV_ORT_WEG_"


class Standorte:
    """Kennt je Person das Alter des Standorts und fragt bei Bedarf nach."""

    def __init__(self, hass: HomeAssistant, monitor: AlertMonitor) -> None:
        self.hass = hass
        self.monitor = monitor
        self._store: Store = Store(hass, 1, f"{DOMAIN}.standort")
        self._unsubs: list[Callable[[], None]] = []
        self._track_unsubs: list[Callable[[], None]] = []
        self._tracked: set[str] = set()
        self.seen: dict[str, float] = {}      # Tracker → letzte echte Meldung
        self.answer: dict[str, dict] = {}     # Person → {home, ts}: Antwort auf die Rückfrage
        self.asked: dict[str, float] = {}     # Person → letzte stille Abfrage
        self.first: dict[str, float] = {}     # Person → erste Abfrage, seit das Handy schweigt
        self.questions: dict[str, dict] = {}  # Person → {ts, to}: offene Rückfrage (einmal, bis sich das Handy meldet)
        self.urgent: dict[str, tuple[str, float]] = {}  # Person → (Grund „weg“/„zuhause“, seit)
        self._shown: dict[str, dict] = {}

    @property
    def cfg(self) -> dict:
        return self.monitor.layout.get("standort", {})

    @property
    def enabled(self) -> bool:
        return self.cfg.get("enabled", True) is not False

    # ---------- Lebenszyklus ----------
    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.seen = {k: float(v) for k, v in (data.get("seen") or {}).items() if isinstance(v, (int, float))}
        self.answer = {k: v for k, v in (data.get("answer") or {}).items() if isinstance(v, dict) and "ts" in v}
        self.first = {k: float(v) for k, v in (data.get("first") or {}).items() if isinstance(v, (int, float))}
        self.questions = {k: v for k, v in (data.get("questions") or {}).items() if isinstance(v, dict) and "ts" in v}

    def _save(self) -> None:
        self._store.async_delay_save(lambda: {"seen": self.seen, "first": self.first, "answer": self.answer,
                                              "questions": self.questions}, 30)

    @callback
    def async_start(self) -> None:
        self._follow()
        self._unsubs.append(takt(self.hass).anmelden(self._tick))

    @callback
    def async_stop(self) -> None:
        for unsub in [*self._unsubs, *self._track_unsubs]:
            with contextlib.suppress(Exception):
                unsub()
        self._unsubs.clear()
        self._track_unsubs.clear()
        self._tracked = set()

    # ---------- Tracker ----------
    def _persons(self) -> list[State]:
        return self.hass.states.async_all("person")

    @staticmethod
    def _trackers(st: State) -> list[str]:
        return [t for t in st.attributes.get("device_trackers") or [] if isinstance(t, str)]

    def _is_gps(self, tracker: str) -> bool:
        st = self.hass.states.get(tracker)
        if st is not None and st.attributes.get("source_type"):
            return st.attributes["source_type"] == "gps"
        ent = er.async_get(self.hass).async_get(tracker)
        return (ent is not None and ent.platform == "mobile_app") or (st is not None and "latitude" in st.attributes)

    @callback
    def _follow(self) -> None:
        """Den GPS-Trackern aller Personen folgen (neu, sobald sich die Zuordnung ändert)."""
        want = {t for p in self._persons() for t in self._trackers(p) if self._is_gps(t)}
        for t in want - set(self.seen):
            st = self.hass.states.get(t)
            self.seen[t] = st.last_reported.timestamp() if st is not None else time.time()
        if want == self._tracked:
            return
        for unsub in self._track_unsubs:
            unsub()
        self._track_unsubs.clear()
        self._tracked = want
        if want:
            self._track_unsubs = [async_track_state_change_event(self.hass, sorted(want), self._on_change),
                                  async_track_state_report_event(self.hass, sorted(want), self._on_report)]

    @callback
    def _on_change(self, event: Event) -> None:
        old, new = event.data.get("old_state"), event.data.get("new_state")
        # Nach einem Neustart oder Neuladen stellt HA nur den alten Ort wieder her: keine Meldung des Handys
        if new is None or new.state in UNAV or old is None or old.state == "unavailable" or self.hass.state is not CoreState.running:
            return
        self._reported(new.entity_id)

    @callback
    def _on_report(self, event: Event) -> None:
        new = event.data.get("new_state")
        if new is None or new.state in UNAV or self.hass.state is not CoreState.running:
            return
        self._reported(new.entity_id)

    @callback
    def _reported(self, tracker: str) -> None:
        self.seen[tracker] = time.time()
        self._save()
        again = False
        for p in self._persons():
            if tracker not in self._trackers(p):
                continue
            eid = p.entity_id
            waiting = eid in self.answer or eid in self.questions or eid in self.urgent
            self.answer.pop(eid, None)
            self.urgent.pop(eid, None)
            waiting = self.first.pop(eid, None) is not None or waiting
            self._clear_question(eid)
            again = again or waiting
        if again:
            # erst die Person nachziehen lassen, dann den Hausmodus neu prüfen
            self.hass.loop.call_soon(self._recheck)

    @callback
    def _recheck(self) -> None:
        self.monitor.house.check_persons()
        self.monitor._schedule()  # noqa: SLF001
        self._show()

    # ---------- Lage ----------
    def info(self, st: State, now: float | None = None) -> dict[str, Any] | None:
        """Lage einer Person: {seen, stale, unknown, sure, answer}; None = nicht überwacht."""
        now = time.time() if now is None else now
        eid, trackers = st.entity_id, self._trackers(st)
        if not self.enabled or person_id(eid) in (self.cfg.get("off") or []):
            return None
        gps = [t for t in trackers if self._is_gps(t)]
        if not gps:
            return None
        sure = any((s := self.hass.states.get(t)) is not None and s.state == "home" for t in trackers if t not in gps)
        # Nur Handys zählen, die den Ort der Person bestätigen (ein Tablet zuhause macht „unterwegs“ nicht aktuell)
        same = [t for t in gps if (s := self.hass.states.get(t)) is not None and s.state == st.state]
        seen = max((self.seen.get(t, 0.0) for t in same or gps), default=0.0)
        answer = self.answer.get(eid)
        if answer and now - answer["ts"] > ANSWER_S:
            answer = None
        unknown = st.state in UNAV and not answer
        stale = not sure and not answer and now - seen >= self.cfg.get("stale_h", 3) * 3600
        return {"seen": seen, "stale": stale, "unknown": unknown, "sure": sure, "answer": answer}

    def place(self, st: State, now: float | None = None) -> str | None:
        """Für den Hausmodus: „home“, „away“, „unknown“ oder None (Person ohne Ortung, zählt nicht)."""
        info = self.info(st, now)
        if info and info["sure"]:
            return "home"
        if info and info["answer"]:
            return "home" if info["answer"].get("home") else "away"
        if st.state in UNAV:
            return "unknown" if self._trackers(st) else None
        return "home" if st.state == "home" else "away"

    # ---------- Hausmodus (mode.py) ----------
    @callback
    def before_away(self) -> float:
        """Alle scheinen weg zu sein: veraltete Handys abfragen. Liefert, wie viele Sekunden „Abwesend“ noch warten soll."""
        if not self.cfg.get("check_away", True):
            return 0
        now, rest = time.time(), 0.0
        for st in self._persons():
            info = self.info(st, now)
            if info and info["stale"] and self.place(st, now) == "away":
                rest = max(rest, WAIT_S - (now - self._press(st, "weg", now)))
        return max(0.0, rest)

    @callback
    def ask_unknown(self) -> None:
        """Niemand ist sicher zuhause, aber der Ort einer Person ist unbekannt: nachfragen."""
        if not self.cfg.get("check_away", True):
            return
        now = time.time()
        for st in self._persons():
            if self.place(st, now) == "unknown" and self.info(st, now):
                self._press(st, "weg", now)

    @callback
    def away_done(self) -> None:
        """„Abwesend“ steht nicht mehr an: nächstes Mal neu fragen und warten."""
        for eid in [e for e, (why, _ts) in self.urgent.items() if why == "weg"]:
            del self.urgent[eid]

    def _press(self, st: State, why: str, now: float) -> float:
        """Dringend abfragen (einmal je Anlass); liefert den Beginn."""
        eid = st.entity_id
        cur = self.urgent.get(eid)
        if cur is None or cur[0] != why:
            self.urgent[eid] = cur = (why, now)
            self._ask(st, now, GAP_S)
        return cur[1]

    def _blocking_home(self, now: float) -> list[State]:
        """Personen, deren veraltetes „zuhause“ als einziges das Umschalten auf „Abwesend“ verhindert."""
        cfg = self.monitor.house.cfg
        if not self.cfg.get("check_away", True) or not cfg.get("enabled", True) or not cfg.get("auto_away", True) \
                or self.monitor.house.mode not in ("zuhause", "nacht"):
            return []
        home, away = [], False
        for st in self._persons():
            where = self.place(st, now)
            if where == "home":
                info = self.info(st, now)
                if not info or not info["stale"]:
                    return []
                home.append(st)
            elif where == "away":
                away = True
        return home if away else []

    # ---------- Abfragen ----------
    def _phones(self, eid: str) -> tuple[Any, list[str]]:
        p = next((x for x in self.monitor.empfaenger.persons() if x.entity_id == eid), None)
        return p, [t for t in ((p.auto or p.phones) if p else []) if t.startswith("mobile_app_")]

    @callback
    def _ask(self, st: State, now: float, gap: float) -> bool:
        """Handy still um einen neuen Standort bitten; False ohne Handy oder zu kurz nach der letzten Abfrage."""
        eid = st.entity_id
        if now - self.asked.get(eid, 0) < gap:
            return False
        _p, phones = self._phones(eid)
        if not phones:
            return False
        self.asked[eid] = now
        if self.first.setdefault(eid, now) == now:
            self._save()
        for t in phones:
            # ttl/priority: weckt Android aus dem Ruhezustand; iOS beachtet sie nicht
            payload = {"message": "request_location_update", "data": {"ttl": 0, "priority": "high"}}
            self.hass.async_create_task(self.monitor._call(t, payload))  # noqa: SLF001
        _LOGGER.debug("Standort von %s abgefragt (%s)", eid, phones)
        return True

    @callback
    def request(self, person: str | None = None) -> dict:
        """Knopf „Jetzt abfragen“: {asked: [Namen], skipped: [Namen ohne Handy oder eben erst gefragt]}."""
        now, asked, skipped = time.time(), [], []
        for st in self._persons():
            if (person and st.entity_id != person) or (not person and self.info(st, now) is None):
                continue
            (asked if self._ask(st, now, GAP_S / 2) else skipped).append(st.name or st.entity_id)
        self._show()
        return {"asked": asked, "skipped": skipped}

    @callback
    def _tick(self, _now: Any = None) -> None:
        self._follow()
        if not self.enabled:
            self._show()
            return
        now = time.time()
        blocking = self._blocking_home(now)
        for eid in [e for e, (why, _ts) in self.urgent.items() if why == "zuhause"]:
            if all(st.entity_id != eid for st in blocking):
                del self.urgent[eid]
        for st in blocking:
            self._press(st, "zuhause", now)
        dropped = False
        for eid in [e for e, a in self.answer.items() if now - a["ts"] > ANSWER_S]:
            del self.answer[eid]
            dropped = True
        for st in self._persons():
            info = self.info(st, now)
            if info is None or info["sure"] or info["answer"]:
                continue
            if info["unknown"] or now - info["seen"] >= self.cfg.get("ask_min", 60) * 60:
                self._ask(st, now, EVERY_S)
            if info["unknown"] or info["stale"]:
                self._maybe_question(st, info, now)
        if dropped:
            self._save()
            self._recheck()
        self._show()

    # ---------- Rückfrage „Bist du zuhause?“ ----------
    def _silent(self, eid: str, info: dict, now: float, wait: float) -> bool:
        """Abgefragt und seit ``wait`` Sekunden ohne Antwort?"""
        start = self.urgent[eid][1] if eid in self.urgent else self.first.get(eid, 0)
        return bool(start) and start > info["seen"] and now - start >= wait

    @callback
    def _maybe_question(self, st: State, info: dict, now: float) -> None:
        eid = st.entity_id
        if not self.cfg.get("ask_push", True) or not self.monitor.push.get("enabled", True) or eid in self.questions:
            return
        why = self.urgent.get(eid, ("", 0))[0]
        if not self._silent(eid, info, now, ASK_FAST_S if why else WAIT_S):
            return
        p, phones = self._phones(eid)
        if not phones or not p.enabled:
            return
        # Nachts und in der Ruhezeit nur fragen, wenn „Abwesend“ gerade davon abhängt
        if why != "weg" and (p.quiet_now or self.monitor.house.mode == "nacht"):
            return
        pid = person_id(eid)
        text = "Der Ort deines Handys ist unbekannt." if info["unknown"] else \
            f"Dein Handy hat seinen Standort zuletzt {self._clock(info['seen'])} gemeldet."
        payload = {"title": "🏠 Bist du zuhause?", "message": text, "data": {
            "tag": self._tag(eid), "group": "haus_visualisierung", "channel": "Haus Hinweis", "importance": "high",
            "push": {"interruption-level": "time-sensitive"},
            "actions": [{"action": ACT_HOME + pid, "title": "Zuhause"}, {"action": ACT_AWAY + pid, "title": "Unterwegs"}]}}
        if p.quiet_now:
            payload = quiet_payload(payload)
        self.questions[eid] = {"ts": now, "to": phones}
        self._save()
        for t in phones:
            self.hass.async_create_task(self.monitor._call(t, payload))  # noqa: SLF001

    @staticmethod
    def _tag(eid: str) -> str:
        return "hv_ort_" + person_id(eid)

    @staticmethod
    def _clock(ts: float) -> str:
        """„um 14:05 Uhr“ bzw. „am 22.12. um 14:05 Uhr“."""
        at = dt_util.as_local(dt_util.utc_from_timestamp(ts))
        day = "" if at.date() == dt_util.now().date() else f"am {at:%d.%m.} "
        return f"{day}um {at:%H:%M} Uhr"

    @callback
    def _clear_question(self, eid: str) -> None:
        q = self.questions.pop(eid, None)
        for t in (q or {}).get("to") or []:
            payload = {"message": "clear_notification", "data": {"tag": self._tag(eid)}}
            self.hass.async_create_task(self.monitor._call(t, payload))  # noqa: SLF001

    @callback
    def on_action(self, action: str) -> bool:
        """Knopf der Rückfrage gedrückt. Ohne offene Rückfrage (Handy hat sich inzwischen gemeldet) zählt sie nicht."""
        home = action.startswith(ACT_HOME)
        eid = "person." + action[len(ACT_HOME if home else ACT_AWAY):]
        q, st = self.questions.get(eid), self.hass.states.get(eid)
        if q is None or st is None:
            return False
        self._clear_question(eid)
        self.urgent.pop(eid, None)
        self.first.pop(eid, None)
        self.answer[eid] = {"home": home, "ts": time.time()}
        self._save()
        self.monitor.book.note(f"{st.name}: {'zuhause' if home else 'unterwegs'}", "Antwort auf die Rückfrage zum Standort")
        if home and self.monitor.house.mode in ("abwesend", "urlaub"):
            # Unscharf schaltet eine Antwort vom Sperrbildschirm nie: nur sagen, wo es geht
            url = f"/{PANEL_URL_PATH}/alarme"
            payload = {"title": "🏠 Haus steht auf „Abwesend“", "message": "Zum Umschalten auf „Zuhause“ hier tippen.", "data": {
                "tag": self._tag(eid), "group": "haus_visualisierung", "url": url, "clickAction": url,
                "channel": "Haus Hinweis", "push": {"interruption-level": "time-sensitive"}}}
            for t in q.get("to") or []:
                self.hass.async_create_task(self.monitor._call(t, payload))  # noqa: SLF001
        self._recheck()
        return True

    # ---------- Warnregel und Anzeige ----------
    def alerts(self, now: float) -> Iterable[tuple[str, str, str, str]]:
        """(Schlüssel, Titel, Detail, Person) je Person, deren Standort trotz Abfrage veraltet bleibt."""
        for st in self._persons():
            info = self.info(st, now)
            if info is None or not (info["stale"] or info["unknown"]):
                continue
            eid = st.entity_id
            if self._phones(eid)[1]:
                if not self._silent(eid, info, now, WAIT_S):
                    continue
            elif not info["stale"]:
                continue
            title = f"Standort von {st.name} " + ("unbekannt" if info["unknown"] else "veraltet")
            yield f"standort:{person_id(eid)}", title, f"letzte Meldung {self._clock(info['seen'])}", eid

    def snapshot(self) -> dict:
        """Fürs Panel: {Person-Entität: {seen, stale, unknown, sure, asked, answer}} (nur überwachte Personen)."""
        out: dict[str, dict] = {}
        for st in self._persons():
            if (i := self.info(st)) is None:
                continue
            out[st.entity_id] = {"seen": round(i["seen"]), "stale": i["stale"], "unknown": i["unknown"], "sure": i["sure"],
                                 "asked": round(self.asked.get(st.entity_id, 0)),
                                 "answer": ("home" if i["answer"].get("home") else "away") if i["answer"] else ""}
        return out

    @callback
    def _show(self) -> None:
        """Panels nur informieren, wenn sich die Anzeige spürbar ändert (nicht bei jeder Meldung eines Handys)."""
        snap = self.snapshot()

        def rough(s: dict) -> dict:
            return {e: {k: v // SEEN_STEP_S if k == "seen" else v for k, v in x.items()} for e, x in s.items()}

        if rough(snap) != rough(self._shown):
            self._shown = snap
            self.monitor.book._notify()  # noqa: SLF001
