"""Wanddisplay: ``DisplayHub`` rechnet die Inhalte aller Displays, schickt sie an die Geräte und führt Tipps aus.

Hier stehen Lebenszyklus, Auslöser und Push; die Themen liegen in Mixins: ``display_daten.py`` (Daten sammeln),
``display_inhalte.py`` (Seiten und Kacheln), ``display_meldungen.py`` (Wecken, Popups, Klingel) und
``display_tippen.py`` (Tippen, PIN), ``display_detail.py`` (Detailansicht, Seite „Einkauf“), ``display_anlage.py`` (Alarmanlage),
``display_nspanel.py`` (Sonoff NSPanel als Alarm-Panel), ``display_regler.py`` (Raumregler, Solltemperatur, Laden). Gemeinsame Konstanten und Hilfen: ``display.py``.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import Any

from homeassistant.const import EVENT_SERVICE_REGISTERED, EVENT_STATE_CHANGED
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .alerts import is_on
from .display import (
    GN_MAX,
    GN_TITLE,
    MODES,
    PROTOCOL,
    SENSOR_DELAY,
    SERVICE_DATA,
    _dumps,
    de,
    device_service,
    st_entities,
)
from .display_anlage import AnlageMixin
from .display_daten import DatenMixin
from .display_detail import DetailMixin
from .display_inhalte import InhalteMixin
from .display_meldungen import MeldungenMixin
from .display_musik import MusikMixin
from .display_nspanel import NSPanelMixin
from .display_regler import ReglerMixin
from .display_tippen import TippenMixin
from .klingel import is_ring
from .lueftung import vent_entities
from .pin import Throttle
from .takt import takt

_LOGGER = logging.getLogger(__name__)


class DisplayHub(MeldungenMixin, DatenMixin, InhalteMixin, TippenMixin, DetailMixin, MusikMixin, AnlageMixin, NSPanelMixin, ReglerMixin):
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
        # Alarmanlage: Wecken in der Eingangsverzögerung je Display, läuft gerade eine (display_anlage.py)
        self._an_wake: dict[str, dict[str, Any]] = {}
        self._an_pending = False
        # NSPanel als Alarm-Panel: je Display Ansicht (PIN, offene Sensoren), eingegebene Ziffern, Töne (display_nspanel.py)
        self._np: dict[str, dict[str, Any]] = {}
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
        # Detailansicht je Display (nach einem Tipp, Firmware ab 0.12.0) und offene Einträge der Einkaufsliste
        self._details: dict[str, dict[str, Any]] = {}
        self._detail_n = 0
        # Drehregler für die Solltemperatur je Display (nach einem Tipp, Firmware ab 0.16.0)
        self._thermo: dict[str, dict[str, Any]] = {}
        self._thermo_n = 0
        self._shop: dict[str, Any] = {"at": 0.0, "eid": None, "state": "", "items": []}

    # ---------- Lebenszyklus ----------
    async def async_start(self) -> None:
        data = await self._store.async_load()
        if isinstance(data, dict) and data.get("date") == dt_util.now().date().isoformat():
            self._day.update({k: float(data.get(k) or 0) for k in ("pv", "imp", "exp", "use")}, date=data["date"])
        self._unsubs.append(self.hass.bus.async_listen(EVENT_STATE_CHANGED, self._on_state))
        self._unsubs.append(takt(self.hass).anmelden(self._on_tick))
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
        ents |= {x if isinstance(x, str) else x[0] for k in ("pv_more", "bat_more", "socs") for x in (c or {}).get(k, [])}
        ents |= set(self.monitor._all)
        ents |= {e for k, e in self.monitor._outdoor.items() if k == "temperature"}
        ents |= {e for d in self.displays for t in d["tiles"] if t.startswith("entity:") for e in [t[7:]]}
        ents |= {t["entity"] for d in self.displays for pg in self.pages(d) for t in pg["tiles"]}
        ents |= {t["sub"] for d in self.displays for pg in self.pages(d) for t in pg["tiles"] if t.get("sub")}
        ents |= {pg["co2"] for d in self.displays for pg in self.pages(d) if pg.get("co2")}
        if any("klima" in d["pages"] for d in self.displays):
            ents |= {r.co2_id for r in self.monitor._rooms if r.co2_id}
        flaeche = [d for d in self.displays if d.get("typ") != "nspanel"]
        if any("klima" in d["pages"] or d.get("area") for d in flaeche):
            ents |= {s["eid"] for r in self.monitor._rooms if (s := self.soll(r.area_id))}
            V = vent_entities(self.hass)
            ents |= {V[k] for k in ("modus", "stellwert") if V.get(k)}
        if self._thermo and (flow := self.vorlauf()):
            ents.add(flow)
        ents |= {e for d in flaeche for e in self.raum_saeulen(d)}
        if any("energie" in d["pages"] or "laden" in d["pages"] for d in flaeche):
            ents |= set(self.wb_ents().values())
        if any("einkauf" in d["pages"] for d in self.displays) and (shop := self.shop_list()):
            ents.add(shop)
        ents |= self.musik_watch()
        ents |= self.np_watch()
        ents |= set(self.monitor._panels)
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

    def build(self, d: dict) -> dict[str, Any]:
        if d.get("typ") == "nspanel":
            return self.build_nspanel(d)
        items = self.check_items("nacht")
        K = self.climate()
        mode = self._mode()
        gn_rows = [{"g": GN_TITLE[x["kind"]], "i": x["i"], "n": x["n"], "s": " · ".join(p for p in (x["r"], x["z"]) if p),
                    "knopf": x["act"][2] if x["act"] else "", "ziel": f"gn:{x['eid']}"} for x in items[:GN_MAX]]
        n = len(items)
        lv = self.lueftung_kurz() if "klima" in d["pages"] else None
        return {
            "protokoll": PROTOCOL,
            "einstellungen": _dumps({"name": d["name"], "seiten": d["pages"], "dock_n": d.get("dock_n", 4), "dock": d.get("dock", []),
                                     "start": d.get("start", "kacheln"),
                                     "hinweis": d["hint"], "hell_tag": d["bright_day"],
                                     "hell_nacht": d["bright_night"], "wecken": d["wake"], "nacht": mode == "nacht",
                                     "schoner": d["saver_min"] if d["saver"] else 0, "schoner_hell": d["saver_bright"]}),
            "kopf": _dumps({**self.kopf(), **({"lueftung": {"f": lv["f"], "t": f"Lüftung {lv['p'] or lv['n']}"}} if lv else {})}),
            "kacheln": _dumps([self.tile(t) for t in d["tiles"]]),
            "pin": _dumps(self.pin_ask(d["id"])),
            "hinweis": _dumps(self.locked_note(d["id"]) or (self.hinweis(items) if d["hint"] else None)),
            "energie": _dumps(self.energie()),
            "klima": _dumps([{"n": r["n"], "t": f"{de(r['t'], 1)}°", "h": f"{round(r['h'])} %" if r["h"] is not None else "", "w": r["w"],
                              **({"c": c} if (c := self.room_dot(r["cid"])) else {}),
                              # Firmware ab 0.16.0: Balken Ist/Soll in Zehntelgrad, Tipp öffnet den Drehregler
                              **({"i": round(r["t"] * 10), "s": round(s["v"] * 10), "z": f"thermo:{r['area']}"} if (s := self.soll(r["area"])) else {})}
                             for r in K["rooms"][:8]]),
            "gute_nacht": _dumps({"n": n, "txt": "Alles zu." if not n else f"{n} {'Punkt ist' if n == 1 else 'Punkte sind'} noch offen.",
                                  "p": gn_rows, "mehr": max(0, n - GN_MAX)}),
            "schoner": _dumps(self.schoner() if d["saver"] else None),
            "klingel": _dumps(self.klingel() if d["bell"] else None),
            "alarm": _dumps(self.alarm() if d["alarm"] else None),
            "eigene": _dumps([{"n": pg["name"], "i": pg["icon"], "k": [self.custom_tile(t) for t in pg["tiles"]],
                               **({"l": la} if (la := self.room_air(pg)) else {})} for pg in self.pages(d)]),
            "raum": _dumps(self.raum(d)),
            "thermostat": _dumps(self.thermostat(d)),
            "laden": _dumps(self.laden() if "laden" in d["pages"] else None),
            "termine": _dumps(self.termine_liste() if "termine" in d["pages"] else None),
            "heute": _dumps(self.heute() if "termine" in d["pages"] else None),
            "wetter": _dumps(self.wetter() if "wetter" in d["pages"] else None),
            "wecken": _dumps(self.wecken(d)),
            "detail": _dumps(self.detail(d)),
            "einkauf": _dumps(self.einkauf() if "einkauf" in d["pages"] else None),
            "musik": _dumps(self.musik(d) if "musik" in d["pages"] else None),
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
        self.anlage_check()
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
