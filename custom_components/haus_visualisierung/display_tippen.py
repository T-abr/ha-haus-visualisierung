"""Wanddisplay: Tippen ausführen und PIN-Abfrage am Display.

Teil von ``DisplayHub`` (``display_hub.py``).
"""

from __future__ import annotations

import logging
import secrets
import time

from homeassistant.core import ServiceCall, callback
from homeassistant.helpers.event import async_call_later

from .display import (
    BELL_AFTER_DOOR,
    C_WARM,
    DEVICE_RE,
    LOCKED_NOTE_S,
    MODE_INFO,
    PIN_ASK_S,
    PIN_KEY_LEN,
    PIN_UNLOCK_S,
    stell_info,
    tap_service,
)
from .gewohnheiten import HAND
from .pin import KIND_TXT as PIN_TXT
from .pin import LOCK_S as PIN_LOCK_S
from .pin import mode_kind, verify
from .pin import needs as pin_needs

_LOGGER = logging.getLogger(__name__)


class TippenMixin:
    """Wanddisplay: Tippen ausführen und PIN-Abfrage am Display."""

    # ---------- PIN ----------
    def _pin_kind(self, d: dict, ziel: str) -> str | None:
        """Schutzart eines Tipps: Tür öffnen, Alarm aus, Abwesend/Urlaub (pin.py)."""
        if ziel == "klingel:tuer":
            return "door"
        if ziel.startswith("wert:"):
            return self._pin_kind(d, ziel[5:].rsplit(":", 1)[0])
        if ziel.startswith("modus:"):
            return mode_kind(self._mode(), ziel[6:])
        if ziel in ("anlage:aus", "anlage:an"):
            return "disarm" if ziel == "anlage:aus" else "arm"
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
        if eid.startswith("alarm_control_panel."):
            return self._pin_kind(d, self.anlage_target(self.hass.states.get(eid)))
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
        """Geschützter Tipp: Tastenfeld am Display öffnen."""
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
        marke = HAND.set(True)  # am Display getippt = von Hand geschaltet (gewohnheiten.py)
        try:
            await self._tap(str(call.data.get("display", "")), str(call.data.get("ziel", "")))
        finally:
            HAND.reset(marke)

    async def _tap(self, did: str, ziel: str) -> None:
        # Firmware ab 0.2 meldet ihren Gerätenamen, 0.1 die Kennung
        d = next((x for x in self.displays if x["id"] == did), None) or next((x for x in self.displays if did and x.get("device") == did), None)
        if ziel == "hallo":
            self.hello[did] = time.time()
            if d is not None and d.get("device") == did:
                self._sent.pop(did, None)
                self._thermo.pop(d["id"], None)
                self._details.pop(d["id"], None)  # nach einem Neustart keine alte Detailansicht
                self._push()
            elif d is None and DEVICE_RE.match(did):
                self._send(did, {"protokoll": ""})
            return
        if d is None:
            _LOGGER.warning("Display %s ist nicht eingerichtet", did)
            return
        if ziel.startswith("np:"):
            await self.np_tap(d, ziel)  # NSPanel als Alarm-Panel (display_nspanel.py)
            return
        if ziel.startswith("pin:"):
            await self._pin_answer(d, ziel[4:])
            return
        if ziel.startswith("detail:"):
            await self.open_detail(d, ziel[7:])
            return
        if (kind := self._pin_kind(d, ziel)) and pin_needs(self.layout.get("pin") or {}, kind, True) \
                and self.monitor.book.pin.get("hash") and self._unlocked.get(d["id"], 0.0) <= time.time():
            # Mit PIN geschützt: nicht ausführen, sondern das Tastenfeld am Display öffnen
            self._pin_start(d, did, ziel, kind)
            return
        if ziel.startswith("thermo:"):
            self.thermo_open(d, ziel[7:])
            return
        if ziel in ("anlage:aus", "anlage:an"):
            await self.anlage_tap(d, ziel)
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
            if key == "musik":
                await self.musik_tile_tap()
                self.schedule(0.5)
                return
            if key.startswith("entity:alarm_control_panel."):
                await self.anlage_tap(d, self.anlage_target(self.hass.states.get(key[7:])), key[7:])
                return
            if key == "lueftung" and (vt := self.vent_target()):
                try:
                    await self.hass.services.async_call(*vt, blocking=False)
                except Exception as err:  # noqa: BLE001
                    _LOGGER.warning("Display %s: Lüftung nicht umgestellt: %s", did, err)
            if key != "lueftung" and not (key.startswith("entity:") and tap_service(key[7:], self.hass.states.get(key[7:]))):
                # Kachel ohne Schaltfunktion (und ohne eigene Seite am Display): Detailansicht mit Verlauf
                await self.open_detail(d, ziel)
                return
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
            elif eid.startswith("alarm_control_panel."):
                await self.anlage_tap(d, self.anlage_target(self.hass.states.get(eid)), eid)
                return
            elif not tap_service(eid, self.hass.states.get(eid)):
                await self.open_detail(d, ziel)  # Sensor: Detailansicht mit Verlauf
                return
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
                    if key == "musik":
                        await self.musik_tile_tap(v)
                        return
                    eid = key[7:] if key.startswith("entity:") else ""
                elif inner.startswith("raum:"):
                    eid = inner[5:] if inner[5:] in self.raum_saeulen(d) else ""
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
            elif info[1] == "vol":
                call = ("media_player", "volume_set", {"entity_id": eid, "volume_level": round(v / 100, 2)})
            else:
                call = ("cover", "set_cover_position", {"entity_id": eid, "position": v})
            try:
                await self.hass.services.async_call(*call, blocking=False)
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Display %s: %s nicht gestellt: %s", did, eid, err)
        elif ziel.startswith("raum:"):
            await self.raum_tap(d, ziel[5:])
        elif ziel.startswith("soll:"):
            await self.soll_tap(d, ziel[5:])
        elif ziel.startswith("laden:"):
            await self.laden_tap(d, ziel[6:])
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
        elif ziel == "lueftung" and (vt := self.vent_target()):
            # Knopf „Lüftung intensiv/normal“ in der Detailansicht eines Raums
            try:
                await self.hass.services.async_call(*vt, blocking=False)
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Display %s: Lüftung nicht umgestellt: %s", did, err)
        elif ziel.startswith("musik:"):
            # Seite „Musik“: Play/Pause, Titel, Lautstärke, Favorit, anderer Player
            await self.musik_tap(d, ziel)
            if ziel == "musik:wechseln" or ziel.startswith("musik:wahl:"):
                self.update()
            else:
                self.schedule(0.5)
            return
        elif ziel.startswith("einkauf:"):
            try:
                await self.shop_done(ziel[8:])
            except Exception as err:  # noqa: BLE001 – Liste nicht erreichbar: beim nächsten Abruf stimmt es wieder
                _LOGGER.warning("Display %s: Eintrag nicht abgehakt: %s", did, err)
            self.update()
            return
        elif ziel.startswith("sauger:"):
            # Hinweis „… saugt“: zurück zur Station
            await self.monitor.sauger.befehl(ziel[7:], "home")
            self.schedule(0.5)
            return
        elif ziel == "geraet_ok":
            for r in self.monitor.appliances.snapshot():
                if r.get("state") == "fertig":
                    self.monitor.appliances.ack(r["id"])
        self.schedule(0.5)
