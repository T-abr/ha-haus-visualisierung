"""Ladeplan der Wallbox über evcc (Integration „evcc☀🚘“, Plattform ``evcc_intg``).

evcc regelt das Laden selbst (Überschuss, günstige Stunden, Abfahrt). Hier wird nur geplant, angezeigt und gemeldet:
- Ladeplan: einmalige Abfahrt mit Ziel aus der Wallbox-Karte, sonst die nächste Abfahrt aus dem Wochenplan
  (``wallbox.plan.week``, Montag = 0) oder dem Kalender (``wallbox.plan.cal``, fahrten.py), je nachdem, was früher ist; im
  Hausmodus „Urlaub“ pausieren beide. Die einmalige Fahrt hat Vorrang.
- Einheit: Kennt evcc das Auto und seinen Ladestand, gilt das Ziel in % (Dienst ``set_vehicle_plan``), sonst in kWh für den
  Ladepunkt (``set_loadpoint_plan``). Einen kWh-Plan vergisst evcc beim Abstecken, darum wird er erst beim Anstecken eingetragen.
- Geschrieben wird nur, wenn sich der eigene Plan ändert oder das Auto neu angesteckt wird; gelöscht wird nur ein selbst
  eingetragener Plan. In evcc angelegte Pläne bleiben unberührt, solange hier nichts geplant ist.
- Hausakku schonen: nur der Schalter „Entladesperre“ von evcc; gesperrt wird dort (beim schnellen und geplanten Laden).
- Kosten und Sonnenanteil je Monat aus den Ladevorgängen von evcc (ladebilanz.py).
- Bei Frost vor der Abfahrt vorheizen oder erinnern (startklar.py).
- Warnregel „wallbox“ (alerts.py): nicht angesteckt, Ziel nicht zu schaffen, fertig geladen.

Die Entitäten kommen vom Gerät des Ladepunkts über den ``translation_key`` (unabhängig von Sprache und Entitäts-ID).
"""

from __future__ import annotations

import contextlib
import logging
import time
from collections.abc import Callable, Iterable
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.core import Event, HomeAssistant, State, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .fahrten import Fahrten
from .ladebilanz import bilanz, jahresbilanz
from .startklar import Startklar
from .takt import takt

if TYPE_CHECKING:
    from .alerts import AlertMonitor

_LOGGER = logging.getLogger(__name__)

EVCC = "evcc_intg"
# translation_key der Integration → Rolle
KEYS = {
    "mode": "mode", "vehiclename": "vehicle", "vehiclesoc": "soc", "connected": "connected", "charging": "charging",
    "effectiveplantime": "plan_time", "effectiveplansoc": "plan_soc", "planprojectedstart": "start", "planprojectedend": "end",
    "effectivelimitsoc": "limit", "sessionenergy": "energy",
}
# nur für die Anzeige am Wanddisplay (display_regler.py), ohne Einfluss auf den Ladeplan
MEHR = {"chargepower": "power", "sessionsolarpercentage": "sun"}
# Hausakku in evcc (Gerät der Anlage, nicht des Ladepunkts): Schalter „Entladesperre“ und aktueller Modus
AKKU = {("switch", "batterydischargecontrol"): "sperre", ("select", "batterymode"): "modus"}
UNAV = ("unavailable", "unknown", "none", "null", "")
SOC_WAIT_S = 180        # so lange nach dem Anstecken auf Auto und Ladestand warten, bevor in kWh geplant wird
RETRY_S = 300           # nach einem Fehler frühestens dann erneut an evcc schicken
LATE_S = 300            # Ziel gilt erst nach fünf Minuten als nicht zu schaffen (evcc rechnet nach dem Anstecken neu)
DONE_S = 120            # Laden muss so lange stehen, bevor „fertig“ gilt
SOON_S = 14 * 3600      # „Lademodus aus“ erst in den letzten Stunden vor der Abfahrt melden
ROUND_S = 300           # Anzeige der voraussichtlichen Zeiten auf fünf Minuten


def _val(st: State | None) -> str | None:
    return None if st is None or str(st.state).lower() in UNAV else st.state


def _num(st: State | None) -> float | None:
    try:
        return float(_val(st))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def _ts(st: State | None) -> float | None:
    at = dt_util.parse_datetime(_val(st) or "")
    return at.timestamp() if at is not None and at.year > 2000 else None


def _local(ts: float) -> datetime:
    return dt_util.as_local(dt_util.utc_from_timestamp(ts))


def _clock(ts: float) -> str:
    return f"{_local(ts):%H:%M}"


def _de(v: float) -> str:
    return f"{v:.1f}".replace(".", ",").removesuffix(",0")


def _at(day: datetime, hhmm: str) -> datetime:
    h, m = hhmm.split(":")
    return datetime(day.year, day.month, day.day, int(h), int(m), tzinfo=dt_util.get_default_time_zone())


class Ladeplan:
    """Plant Abfahrten, trägt sie in evcc ein und liefert Anzeige und Meldungen."""

    def __init__(self, hass: HomeAssistant, monitor: AlertMonitor) -> None:
        self.hass = hass
        self.monitor = monitor
        self._store: Store = Store(hass, 1, f"{DOMAIN}.wallbox")
        self._unsubs: list[Callable[[], None]] = []
        self._track: Callable[[], None] | None = None
        self.ids: dict[str, str] = {}         # Rolle → Entität des Ladepunkts
        self.mehr: dict[str, str] = {}        # weitere Werte (MEHR)
        self.akku: dict[str, str] = {}        # Hausakku in evcc (AKKU)
        self.fahrten = Fahrten(hass, monitor, self._on_trips)
        self.startklar = Startklar(self)
        self.entry_id = ""                    # Config-Entry von evcc (bei mehreren Instanzen nötig)
        self.lp: int | None = None            # Nummer des Ladepunkts (nur für Pläne in kWh)
        self.manual: dict | None = None       # einmalige Fahrt {at, soc, kwh}
        self.skip: float = 0                  # ausgelassene Abfahrt des Wochenplans (Zeitstempel)
        self.applied: dict | None = None      # in evcc eingetragen: {kind, to, at, val, base}
        self.charged = False                  # seit dem Anstecken geladen
        self.done: dict | None = None         # fertig geladen {ts, soc, kwh}, bis das Auto abgesteckt wird
        self._resend = False
        self._watch: set[str] = set()
        self._was: bool | None = None         # zuletzt angesteckt?
        self._blind = 0.0                     # angesteckt, aber Auto oder Ladestand unbekannt seit
        self._late = 0.0                      # Ziel nicht zu schaffen seit
        self._retry = 0.0
        self._error = ""
        self._busy = False
        self._shown: dict = {}

    # ---------- Lebenszyklus ----------
    async def async_load(self) -> None:
        d = await self._store.async_load() or {}
        self.manual, self.skip, self.applied = d.get("manual"), d.get("skip") or 0, d.get("applied")
        self.charged, self.done = bool(d.get("charged")), d.get("done")
        self.fahrten.load(d)
        self.startklar.load(d)

    def _save(self) -> None:
        self._store.async_delay_save(lambda: {"manual": self.manual, "skip": self.skip, "applied": self.applied,
                                              "charged": self.charged, "done": self.done,
                                              "startklar": self.startklar.cur, **self.fahrten.data()}, 5)

    @callback
    def async_start(self) -> None:
        self._unsubs.append(takt(self.hass).anmelden(self._tick))
        self._unsubs.append(self.fahrten.start())

    @callback
    def async_stop(self) -> None:
        for unsub in [*self._unsubs, *([self._track] if self._track else [])]:
            with contextlib.suppress(Exception):
                unsub()
        self._unsubs.clear()
        self._track = None

    @property
    def cfg(self) -> dict:
        return self.monitor.layout.get("wallbox", {})

    @property
    def plan(self) -> dict:
        return self.cfg.get("plan", {})

    # ---------- Ladepunkt ----------
    @callback
    def rebuild(self) -> None:
        """Ladepunkt suchen (Registry oder Einstellungen geändert): der gewählte, sonst der erste mit Fahrzeugauswahl."""
        reg = er.async_get(self.hass)
        points: dict[str, dict[str, er.RegistryEntry]] = {}
        for e in reg.entities.values():
            key = e.translation_key or ""
            role = KEYS.get(key) or MEHR.get(key)
            if e.platform == EVCC and role and e.device_id and not e.disabled_by:
                points.setdefault(e.device_id, {})[role] = e
        points = {d: p for d, p in points.items() if "mode" in p}
        want = {self.cfg.get(k) for k in ("mode", "power", "soc") if self.cfg.get(k)}
        own = next((e.device_id for e in map(reg.async_get, want) if e is not None and e.device_id in points), None)
        best = own or next(iter(sorted(points, key=lambda d: ("vehicle" not in points[d], points[d]["mode"].entity_id))), None)
        found = points.get(best, {}) if best and self.cfg.get("enabled", True) else {}
        ids = {role: e.entity_id for role, e in found.items() if role not in MEHR.values()}
        self.mehr = {role: e.entity_id for role, e in found.items() if role in MEHR.values()}
        if found:
            mode = found["mode"]
            self.entry_id = mode.config_entry_id or ""
            self.akku = {role: e.entity_id for e in reg.entities.values()
                         if e.platform == EVCC and e.config_entry_id == self.entry_id and not e.disabled_by
                         and (role := AKKU.get((e.domain, e.translation_key or "")))}
            self.lp = self._number(mode, sum(1 for p in points.values() if p["mode"].config_entry_id == mode.config_entry_id))
        else:
            self.akku = {}
        watch = {*ids.values(), *self.akku.values()}
        if ids != self.ids or watch != self._watch:
            self.ids, self._watch = ids, watch
            if self._track:
                self._track()
            self._track = async_track_state_change_event(self.hass, sorted(watch), self._on_state) if ids else None
        if ids:
            self.fahrten.rebuild()
        self.step()

    def _number(self, mode: er.RegistryEntry, count: int) -> int | None:
        """Nummer des Ladepunkts in evcc. Sie steht in keiner Entität, nur in den Daten der Integration."""
        base = mode.unique_id.removesuffix("_mode")
        with contextlib.suppress(Exception):
            points = self.hass.data[EVCC][mode.config_entry_id]._loadpoint  # noqa: SLF001
            hits = [(len(p["id"]), int(n)) for n, p in points.items() if base.endswith(f"_{p['id']}")]
            if hits:
                return max(hits)[1]
        return 1 if count == 1 else None

    def _st(self, role: str) -> State | None:
        return self.hass.states.get(self.ids[role]) if role in self.ids else None

    @property
    def ready(self) -> bool:
        return _val(self._st("mode")) is not None

    @property
    def connected(self) -> bool:
        return _val(self._st("connected")) == "on"

    def _vehicle(self) -> tuple[str, str]:
        """(Kennung in evcc, Name) des Autos am Ladepunkt; leer = evcc kennt es nicht."""
        st = self._st("vehicle")
        if (key := _val(st)) is None:
            return "", ""
        info = st.attributes.get("vehicle")
        return key, str((info if isinstance(info, dict) else {}).get("name") or key)

    def soc(self) -> float | None:
        v = _num(self._st("soc"))
        return v if v else None  # evcc meldet 0, solange der Ladestand unbekannt ist

    def _known(self) -> bool:
        """evcc kennt das Auto samt Ladestand (abgesteckt genügt das Auto, der Ladestand kommt beim Anstecken)."""
        return bool(self._vehicle()[0]) and (self.soc() is not None or not self.connected)

    def kind(self, now: float) -> str:
        """„soc“ (Ziel in %), „kwh“ oder „“ (noch offen: Auto nicht angesteckt oder eben erst)."""
        if self._known():
            return "soc"
        return "kwh" if self.connected and self._blind and now - self._blind >= SOC_WAIT_S else ""

    # ---------- Was soll gelten ----------
    def _week(self, now: float) -> dict | None:
        P = self.plan
        if not P.get("week_on"):
            return None
        today = _local(now)
        for n in range(9):
            day = today + timedelta(days=n)
            e = P["week"][day.weekday()]
            at = _at(day, e["time"]).timestamp()
            if e["on"] and at > now and at != self.skip:
                return {"at": at, "soc": e["soc"], "kwh": e["kwh"], "src": "woche"}
        return None

    def desired(self, now: float) -> dict | None:
        if self.manual and self.manual["at"] > now:
            return {**self.manual, "src": "einmal"}
        if self.plan.get("pause", True) and self.monitor.house.mode == "urlaub":
            return None
        return min((p for p in (self._week(now), self.fahrten.next(now)) if p), key=lambda p: p["at"], default=None)

    # ---------- Ablauf ----------
    @callback
    def _tick(self, _now: Any = None) -> None:
        if self.ids:
            self.fahrten.rebuild()
        self.step()

    @callback
    def _on_trips(self) -> None:
        """Kalender neu gelesen."""
        self._save()
        self.step()
        self.monitor._schedule()  # noqa: SLF001

    @callback
    def _on_state(self, _event: Event) -> None:
        self.step()
        self.monitor._schedule()  # noqa: SLF001

    @callback
    def step(self) -> None:
        now = time.time()
        if self.manual and self.manual["at"] <= now:
            self.manual = None
            self._save()
        if self.ready and self.hass.is_running:
            self._follow(now)
            self._sync(now)
        if self.hass.is_running:
            self.startklar.step(now)
        self._show()

    def _follow(self, now: float) -> None:
        """Anstecken, Abstecken und Ladeende verfolgen."""
        st = self._st("connected")
        if _val(st) is None:
            return
        on, before = self.connected, (self.charged, self.done, self.applied)
        if on and self._was is False:
            self._resend = True  # evcc löscht erreichte Pläne und kWh-Pläne; beim Anstecken neu eintragen
        self._was = on
        self._blind = 0.0 if not on or self._known() else self._blind or now
        if not on:
            self.charged, self.done, self._late = False, None, 0.0
            if self.applied and self.applied["kind"] == "kwh":
                self.applied = None
        else:
            chg = self._st("charging")
            if _val(chg) == "on":
                self.charged = True
            elif self.charged and not self.done and _val(chg) == "off" and now - chg.last_changed.timestamp() >= DONE_S \
                    and self._reached():
                kwh = _num(self._st("energy"))
                self.done = {"ts": now, "soc": self.soc(), "kwh": kwh}
            end, at = _ts(self._st("end")), self._target()[0]
            off = _val(self._st("mode")) == "off" and at is not None and at - now <= SOON_S and not self._full()
            late = at is not None and at > now and (off or (end is not None and end > at + LATE_S))
            self._late = (self._late or now) if late else 0.0
        if before != (self.charged, self.done, self.applied):
            self._save()

    def _target(self) -> tuple[float | None, float | None]:
        """(Abfahrt, Ziel in %) des Plans, der gerade gilt: laut evcc, sonst der eigene."""
        at, soc = _ts(self._st("plan_time")), _num(self._st("plan_soc")) or None
        if at is None and (des := self.desired(time.time())):
            at, soc = des["at"], des["soc"] if self._known() else None
        return at, soc

    def _full(self) -> bool:
        soc, goal = self.soc(), self._target()[1]
        return soc is not None and goal is not None and soc >= goal

    def _reached(self) -> bool:
        """Laden steht: Ziel erreicht oder nur Pause (Wolken, teure Stunde)?"""
        ap = self.applied or {}
        if (soc := self.soc()) is not None:
            goals = [g for g in (ap.get("val") if ap.get("kind") == "soc" else None, _num(self._st("limit"))) if g]
            return soc >= min(goals, default=100) - 1
        if ap.get("kind") == "kwh":
            kwh = _num(self._st("energy"))
            return kwh is not None and kwh - ap.get("base", 0) >= ap["val"] - 0.3
        return _val(self._st("mode")) == "now"

    def _sync(self, now: float) -> None:
        """Eigenen Plan mit evcc abgleichen (höchstens ein Auftrag gleichzeitig)."""
        if self._busy or now < self._retry:
            return
        des, ap, kind = self.desired(now), self.applied, self.kind(now)
        if ap and ap["at"] <= now:
            ap = self.applied = None  # vorbei: evcc räumt selbst auf
            self._save()
        if des is None:
            if ap:
                self._send(ap, None)
            else:
                self._error = ""
            return
        if not kind:
            if ap and (ap["at"], ap["val"]) != (des["at"], des[ap["kind"]]):
                self._send(ap, None)
            return
        want = {"kind": kind, "to": self._vehicle()[0] if kind == "soc" else self.lp, "at": des["at"], "val": des[kind]}
        if want["to"] is None:
            self._error = "Ladepunkt nicht eindeutig"
            return
        if ap and {k: ap[k] for k in want} == want and not self._resend:
            return
        other = ap if ap and (ap["kind"], ap["to"]) != (kind, want["to"]) else None
        self._send(other, want)

    @callback
    def _send(self, old: dict | None, new: dict | None) -> None:
        self._busy = True
        self.hass.async_create_task(self._async_send(old, new))

    async def _async_send(self, old: dict | None, new: dict | None) -> None:
        try:
            if old:
                await self._call("del", old)
                self.applied = None
            if new:
                await self._call("set", new)
                self.applied = {**new, "base": _num(self._st("energy")) or 0}
                self._resend = False
            self._error, self._retry = "", 0.0
        except Exception as err:  # noqa: BLE001 – jede Störung von evcc nur anzeigen und später erneut versuchen
            _LOGGER.warning("Ladeplan nicht an evcc übertragen: %s", err)
            self._error, self._retry = "evcc hat den Ladeplan nicht angenommen", time.time() + RETRY_S
        finally:
            self._busy = False
        self._save()
        # Inzwischen geändert (z. B. zweimal schnell geplant)? Dann gleich weiter
        self.step()

    async def _call(self, what: str, p: dict) -> None:
        soc = p["kind"] == "soc"
        data: dict[str, Any] = {"vehicle": p["to"]} if soc else {"loadpoint": p["to"]}
        if self.entry_id:
            data["config_entry_id"] = self.entry_id
        if what == "set":
            data.update({"startdate": f"{_local(p['at']):%Y-%m-%d %H:%M:%S}", "soc" if soc else "energy": int(p["val"])})
        res = await self.hass.services.async_call(EVCC, f"{what}_{'vehicle' if soc else 'loadpoint'}_plan", data,
                                                  blocking=True, return_response=True)
        inner = res.get("response") if isinstance(res, dict) else None
        bad = [r for r in (res, inner) if isinstance(r, dict) and (r.get("error") or r.get("err") or r.get("success") is False)]
        if bad:
            raise RuntimeError(str(bad[0]))

    # ---------- Bedienung (Befehl „wallbox“) ----------
    @callback
    def command(self, action: str, at: str | None, soc: int | None, kwh: int | None, car: int | None = None) -> dict:
        """„set“ = einmalige Fahrt (``at`` in Ortszeit), „clear“ = nächste Fahrt löschen bzw. auslassen, „heat“ = vorheizen. {ok, text?}."""
        now = time.time()
        if not self.ids:
            return {"ok": False, "text": "Keine Wallbox von evcc gefunden"}
        if action == "heat":
            res = self.startklar.heat(car)
            self._show()
            self.monitor._schedule()  # noqa: SLF001
            return res
        if action == "clear":
            des = self.desired(now)
            if des and des["src"] == "einmal":
                self.manual = None
            elif des and des["src"] == "kalender":
                self.fahrten.drop(des)
            elif des:
                self.skip = des["at"]
        else:
            when = dt_util.parse_datetime(at or "")
            if when is None:
                return {"ok": False, "text": "Abfahrt fehlt"}
            ts = dt_util.as_utc(when).timestamp()  # ohne Zeitzone = Ortszeit von Home Assistant
            if not now < ts < now + 8 * 86400:
                return {"ok": False, "text": "Die Abfahrt muss in den nächsten 7 Tagen liegen"}
            e = self.plan["week"][_local(ts).weekday()]
            self.manual = {"at": ts, "soc": soc or e["soc"], "kwh": kwh or e["kwh"]}
        self._retry = 0.0
        self._save()
        self.step()
        self.monitor._schedule()  # noqa: SLF001
        return {"ok": True}

    # ---------- Warnregel und Anzeige ----------
    def _remind_at(self, at: float) -> float:
        """Letzte Erinnerungszeit mindestens vier Stunden vor der Abfahrt (bei Abfahrt morgens: der Abend davor)."""
        dep = _local(at)
        t = _at(dep, self.plan.get("remind_at", "20:00"))
        if at - t.timestamp() < 4 * 3600:
            t = _at(dep - timedelta(days=1), self.plan.get("remind_at", "20:00"))
        return t.timestamp()

    def alerts(self, now: float) -> Iterable[tuple[str, str, str, str, str]]:
        """(Schlüssel, Stufe, Titel, Text, Symbol)"""
        yield from self.startklar.alerts(now)
        if not self.ready:
            return
        name = self._vehicle()[1] or "Auto"
        des, soc = self.desired(now), self.soc()
        if self.plan.get("remind", True) and des and _val(self._st("connected")) == "off" and now >= self._remind_at(des["at"]) \
                and self.monitor.house.mode in ("zuhause", "nacht") and not (soc is not None and soc >= des["soc"]):
            yield "wallbox:stecker", "warn", f"{name} nicht angesteckt", f"Abfahrt {self._day(des['at'], now)}", "mdi:power-plug-off-outline"
        if self._late and now - self._late >= LATE_S:
            at, goal = self._target()
            end = _ts(self._st("end"))
            if at is not None and at > now:
                text = "Lademodus steht auf „Aus“, der Ladeplan wirkt so nicht" if _val(self._st("mode")) == "off" else \
                    (f"{round(goal)} % " if goal else "") + f"bis {_clock(at)} Uhr geplant" + (f", voraussichtlich erst {_clock(end)} Uhr" if end else "")
                yield "wallbox:ziel", "warn", f"{name}: Ladeziel nicht zu schaffen", text, "mdi:clock-alert-outline"
        if self.done and self.plan.get("done", True):
            parts = [f"{round(self.done['soc'])} %" if self.done.get("soc") else "", f"{_de(self.done['kwh'])} kWh geladen" if self.done.get("kwh") else ""]
            yield "wallbox:fertig", "info", f"{name}: Laden fertig", " · ".join(p for p in parts if p), "mdi:battery-check-outline"

    # ---------- Hausakku und Monate ----------
    def _coordinator(self) -> Any:
        """Daten der evcc-Integration (nicht in Entitäten): None, wenn sie anders aufgebaut ist als erwartet."""
        data = self.hass.data.get(EVCC)
        return data.get(self.entry_id) if isinstance(data, dict) else None

    def _steuerbar(self) -> bool | None:
        """Kann evcc den Hausakku steuern? None = unbekannt."""
        with contextlib.suppress(Exception):
            bat = self._coordinator().data["battery"]
            devs = bat["devices"] if isinstance(bat, dict) else bat
            return any(d.get("controllable") for d in devs)
        return None

    def _battery(self) -> dict | None:
        """Schalter „Hausakku schonen“: {eid, on, hold, ctl}; None ohne Schalter oder solange evcc ihn nicht anbietet."""
        st = self.hass.states.get(self.akku.get("sperre", ""))
        if _val(st) is None:
            return None
        hold = _val(self.hass.states.get(self.akku.get("modus", ""))) == "holddischarge"
        return {"eid": st.entity_id, "on": st.state == "on", "hold": hold, "ctl": self._steuerbar()}  # type: ignore[union-attr]

    async def async_months(self, jahr: int | None = None) -> dict:
        """Kosten und Sonnenanteil je Monat; leer, wenn die Integration keine Ladevorgänge liefert. Mit jahr stattdessen die Bilanz
        dieses Kalenderjahrs unter „jahr“ (None ohne Ladungen)."""
        leer: dict = {"monate": []} if jahr is None else {"jahr": None}
        try:
            co = self._coordinator()
            sessions = await co.bridge.evcc_card_read_sessions_raw()
            others = {p["name"] for n, p in co._loadpoint.items() if self.lp is not None and str(n) != str(self.lp)}  # noqa: SLF001
            own = {p["name"] for n, p in co._loadpoint.items() if str(n) == str(self.lp)}  # noqa: SLF001
            werte = {"monate": bilanz(sessions, dt_util.now(), others - own)} if jahr is None else {"jahr": jahresbilanz(sessions, jahr, others - own)}
            return {**werte, "cur": str(getattr(co, "currency", None) or "€")}
        except Exception as err:  # noqa: BLE001 – ältere oder umgebaute Integration: Zeile bleibt einfach weg
            _LOGGER.debug("Ladevorgänge von evcc nicht lesbar: %s", err)
            return {**leer, "cur": "€"}

    @staticmethod
    def _day(at: float, now: float) -> str:
        n = (_local(at).date() - _local(now).date()).days
        day = {0: "heute", 1: "morgen"}.get(n, f"am {_local(at):%d.%m.}")
        return f"{day} um {_clock(at)} Uhr"

    def snapshot(self) -> dict:
        """Fürs Panel; leer = kein Ladepunkt von evcc."""
        if not self.ids:
            return {}
        now = time.time()
        des, ap = self.desired(now), self.applied

        def rough(ts: float | None) -> int | None:
            return None if ts is None else round(ts / ROUND_S) * ROUND_S

        ext = _ts(self._st("plan_time"))
        ok = bool(des and ap and ap["at"] == des["at"] and ap["val"] == des[ap["kind"]])
        return {
            "ready": self.ready, "kind": self.kind(now), "vehicle": self._vehicle()[1], "connected": self.connected,
            "plan": des, "sent": ok, "error": self._error if des or ap else "",
            # nur in evcc geplant (dort angelegt): anzeigen, aber nicht anfassen
            "evcc": {"at": ext, "soc": _num(self._st("plan_soc")) or None} if ext and ext > now and not des else None,
            "start": rough(_ts(self._st("start"))), "end": rough(_ts(self._st("end"))),
            "off": _val(self._st("mode")) == "off", "akku": self._battery(), "frost": self.startklar.snapshot(),
            "unknown": self.fahrten.unknown(now),  # Termin ohne Fahrzeit
        }

    @callback
    def _show(self) -> None:
        snap = self.snapshot()
        if snap != self._shown:
            self._shown = snap
            self.monitor.book._notify()  # noqa: SLF001
