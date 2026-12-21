"""Wanddisplay: Sonoff NSPanel EU als reines Alarm-Panel (Firmware ``haus-nspanel`` im Repository ha-haus-display).

Die Oberfläche ist eine fertige Nextion-Datei (``nspanel/alarm.tft``) mit sechs Seiten; die Integration schickt nur den
Bereich ``panel`` (DISPLAY_PROTOKOLL.md, Abschnitt „NSPanel“): welche Seite, alle Texte, Balken, Countdown, Töne und
Helligkeit. Die Seite folgt der Alarmanlage (``Alarmanlage.main()``):

- ``unscharf`` / ``scharf``: Zustand, Hausmodus, Uhrzeit, Garagentor (Knopf auf/zu, gesperrt solange scharf),
  Temperatur am Panel, was noch offen ist; „Abwesend“/„Nacht“ schalten scharf, „Unscharf“ öffnet das PIN-Feld
- ``offen``: Alarmo lehnt wegen offener Sensoren ab → Liste, „Tor zu“, „Trotzdem“ (``force``), „Abbrechen“
- ``countdown``: Ausgangsverzögerung mit Torzustand; „Abbrechen“ schaltet ohne PIN unscharf
- ``pin``: Eingangsverzögerung oder „Unscharf“ – geprüft gegen die PIN der Visu (pin.py, mit Sperre nach Fehlversuchen),
  geschaltet mit dem hinterlegten Code der Anlage; ohne PIN in der Visu schaltet ✓ direkt
- ``alarm``: ausgelöst, mit den letzten Ereignissen („Was war los?“); „Sirene aus“ schaltet die eingestellte Sirene aus

Tipps kommen als ``np:<seite>:<komponente>`` (Nummern der Nextion-Datei, ``NP_KOMP``) und ``np:taste:l|r`` (Tasten
unter der Anzeige). Teil von ``DisplayHub`` (``display_hub.py``).
"""

from __future__ import annotations

import logging
import time
from typing import Any

from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .alarmanlage import countdown, is_armed
from .alerts import is_on
from .display import MODE_INFO, PROTOCOL, _dumps, de, tap_service
from .pin import verify

_LOGGER = logging.getLogger(__name__)

# Seiten und Komponenten in der Reihenfolge der Nextion-Datei (Seite 0–5, Komponente 1 … = Anlegereihenfolge)
NP_SEITEN = ("unscharf", "scharf", "offen", "countdown", "pin", "alarm")
NP_KOMP = {
    "unscharf": ("t_modus", "t_zeit", "t_hinweis", "t_tor", "b_tor", "b_abwesend", "b_nacht", "t_zeile1", "t_zeile2"),
    "scharf": ("t_modus", "t_zeit", "t_art", "t_tor", "b_tor", "b_unscharf", "t_zeile1", "t_zeile2"),
    "offen": ("t_art", "t_n1", "t_s1", "t_n2", "t_s2", "t_n3", "t_s3", "b_abbrechen", "b_torzu", "b_trotzdem"),
    "countdown": ("t_count", "j_count", "t_art", "t_tor", "j_tor", "b_abbrechen", "t_hinweis"),
    "pin": ("t_count", "t_pin", "t_grund", "b_abbrechen", "b1", "b2", "b3", "b4", "b5", "b6", "b7", "b8", "b9", "b0",
            "b_del", "b_ok"),
    "alarm": ("t_grund", "t_zeile1", "t_zeile2", "t_zeile3", "t_zeile4", "b_sirene", "b_unscharf"),
}
NP_MODUS = {"arm_away": "Abwesend", "arm_night": "Nacht", "armed_away": "Abwesend", "armed_night": "Nacht",
            "armed_home": "Zuhause", "armed_vacation": "Urlaub", "armed_custom_bypass": "Eigene"}
NP_SICHT_S = 60      # so lange bleiben PIN-Feld und Liste offener Sensoren ohne Berührung stehen
NP_PIN_MAX = 8


def _uhr(ts: float, sek: bool = False) -> str:
    return dt_util.as_local(dt_util.utc_from_timestamp(ts)).strftime("%H:%M:%S" if sek else "%H:%M")


class NSPanelMixin:
    """Wanddisplay: NSPanel als Alarm-Panel."""

    def _np_state(self, did: str) -> dict[str, Any]:
        S = self._np.setdefault(did, {"sicht": "", "bis": 0.0, "modus": "arm_away", "offen": [], "pin": "", "msg": "", "ton": [0, ""]})
        if S["sicht"] and S["bis"] <= time.time():
            S.update(sicht="", pin="", msg="")
        return S

    def _np_ton(self, S: dict, art: str) -> None:
        S["ton"] = [S["ton"][0] + 1, art]

    # ---------- Garagentor ----------
    def np_tor(self, d: dict) -> dict[str, Any]:
        """Torzustand: offen (True/False/None), Text, Stellung 0–100 (100 = offen)."""
        eid, kid = d["np"]["tor"], d["np"]["kontakt"]
        st = self.hass.states.get(eid) if eid else None
        ks = self.hass.states.get(kid) if kid else None
        if st is None and ks is None:
            return {"offen": None, "t": "nicht eingerichtet" if not eid else "nicht erreichbar", "pos": 0, "zu": False}
        zustand = st.state if st is not None and st.domain == "cover" else ""
        if ks is not None and ks.state in ("on", "off"):
            offen, seit = ks.state == "on", ks.last_changed
        elif zustand in ("open", "opening", "closing", "closed"):
            offen, seit = zustand != "closed", st.last_changed
        else:
            return {"offen": None, "t": "unbekannt", "pos": 0, "zu": False}
        pos = st.attributes.get("current_position") if st is not None and zustand else None
        pos = int(pos) if isinstance(pos, (int, float)) else (100 if offen else 0)
        if zustand == "opening":
            txt = "öffnet ..."
        elif zustand == "closing":
            txt = "schließt ..."
        elif offen:
            mins = int((time.time() - seit.timestamp()) // 60)
            txt = f"offen seit {mins} min" if mins < 120 else f"offen seit {mins // 60} h"
        else:
            txt = "geschlossen"
        return {"offen": offen, "t": txt, "pos": pos, "zu": zustand == "closing"}

    async def _np_tor_tun(self, d: dict, act: str) -> bool:
        """Tor schalten: ``toggle`` oder ``close``. Cover über seine Dienste, sonst ein Impuls (Taster, Schalter, Skript)."""
        eid = d["np"]["tor"]
        st = self.hass.states.get(eid) if eid else None
        if st is None:
            return False
        if act == "close" and self.np_tor(d)["offen"] is False:
            return True
        if st.domain == "cover":
            call = ("cover", "close_cover" if act == "close" else "toggle")
        else:
            call = tap_service(eid, st)
            if call is None:
                return False
        try:
            await self.hass.services.async_call(*call, {"entity_id": eid}, blocking=False)
        except Exception as err:  # noqa: BLE001 – Fehler nur melden, das Panel zeigt den echten Zustand
            _LOGGER.warning("NSPanel %s: Tor nicht geschaltet: %s", d["name"], err)
            return False
        return True

    def np_temp(self, d: dict) -> str | None:
        """Temperatur am Panel (Sensor des ESPHome-Geräts) als Text."""
        if not d.get("device"):
            return None
        reg = er.async_get(self.hass)
        for entry in self.hass.config_entries.async_entries("esphome"):
            if entry.data.get("device_name") != d["device"]:
                continue
            for ent in er.async_entries_for_config_entry(reg, entry.entry_id):
                if ent.domain == "sensor" and (ent.original_device_class == "temperature" or ent.unique_id.endswith("temperatur")):
                    st = self.hass.states.get(ent.entity_id)
                    try:
                        return f"{d['name']} {de(float(st.state), 1)} °C" if st is not None else None
                    except (TypeError, ValueError):
                        return None
        return None

    # ---------- Inhalt ----------
    def _np_offen(self) -> list[dict]:
        return [x for x in self.check_items("nacht") if x["kind"] in ("garage", "contact")]

    def build_nspanel(self, d: dict) -> dict[str, Any]:
        did = d["id"]
        S = self._np_state(did)
        eid, st = self._anlage()
        z = st.state if st is not None else ""
        if S["sicht"] == "offen" and (is_armed(z) or z == "arming"):
            S["sicht"] = ""
        if S["sicht"] == "pin" and z == "disarmed":
            S.update(sicht="", pin="", msg="")
        if z == "triggered":
            seite = "pin" if S["sicht"] == "pin" else "alarm"
        elif z == "pending" or S["sicht"] == "pin":
            seite = "pin"
        elif z == "arming":
            seite = "countdown"
        elif S["sicht"] == "offen":
            seite = "offen"
        else:
            seite = "scharf" if is_armed(z) else "unscharf"
        mode = self._mode()
        nacht = mode == "nacht"
        tor = self.np_tor(d)
        t: dict[str, str] = {}
        j: dict[str, int] = {}
        out: dict[str, Any] = {"seite": seite, "zahl": 0, "ges": 0, "piep": ""}
        if seite in ("unscharf", "scharf"):
            offen = self._np_offen()
            t["t_modus"] = MODE_INFO.get(mode, (mode,))[0]
            t["t_zeit"] = dt_util.now().strftime("%H:%M")
            t["t_tor"] = tor["t"]
            if st is None:
                info = "Keine Alarmanlage gefunden"
            else:
                info = self.np_temp(d) or ""
            t["t_zeile1"] = info
            t["t_zeile2"] = (", ".join(f"{x['n']} {x['z']}" for x in offen[:3]) + (" ..." if len(offen) > 3 else "")) if offen else ""
            if seite == "unscharf":
                t["t_hinweis"] = "Alles zu" if not offen else f"{len(offen)} noch offen"
            else:
                t["t_art"] = f"{NP_MODUS.get(z, 'Scharf')} seit {_uhr(st.last_changed.timestamp())}"
        elif seite == "offen":
            t["t_art"] = NP_MODUS.get(S["modus"], "")
            for i in range(3):
                n, s = S["offen"][i] if i < len(S["offen"]) else ("", "")
                t[f"t_n{i + 1}"], t[f"t_s{i + 1}"] = n, s
        elif seite == "countdown":
            left = countdown(st)
            ges = int(float(st.attributes.get("delay") or 0)) if st is not None else 0
            t["t_count"] = str(left)
            t["t_art"] = NP_MODUS.get(str(st.attributes.get("arm_mode") or st.attributes.get("next_state") or ""), "Scharf")
            t["t_tor"] = f"Tor {tor['t']}" if tor["offen"] is not None else "Kein Tor eingerichtet"
            t["t_hinweis"] = "Ausgangsverzögerung - Abbrechen ohne PIN"
            j["j_count"] = round(left * 100 / ges) if ges else 0
            j["j_tor"] = tor["pos"]
            out.update(zahl=left, ges=ges, piep="ausgang")
        elif seite == "pin":
            pending = z == "pending"
            left = countdown(st) if pending else 0
            t["t_count"] = f"{left // 60}:{left % 60:02d}" if pending else ""
            t["t_pin"] = " ".join("*" * len(S["pin"]))
            if S["msg"]:
                t["t_grund"] = S["msg"]
            elif not self.monitor.book.pin.get("hash"):
                t["t_grund"] = "Keine PIN in der Visu\nHaken schaltet unscharf"
            elif pending:
                t["t_grund"] = "Eingangsverzögerung\nPIN eingeben"
            else:
                t["t_grund"] = "PIN eingeben\nzum Unscharfschalten"
            if pending:
                out.update(zahl=left, ges=int(float(st.attributes.get("delay") or 0)), piep="eingang")
        else:  # alarm
            t["t_grund"] = f"{self.monitor.anlage._name(eid) if eid else 'Alarmanlage'} · {_uhr(st.last_changed.timestamp(), True)}"
            los = self.los()[:4]
            for i in range(4):
                t[f"t_zeile{i + 1}"] = f"{los[i]['z']} {los[i]['t']}" if i < len(los) else ""
            out["piep"] = "alarm"
        out.update(t=t, j=j, ton=S["ton"], hell=d["bright_night"] if nacht else d["bright_day"],
                   ruhe=min(d["saver_bright"], d["bright_night"]) if nacht else d["saver_bright"],
                   ruhe_s=d["saver_min"] * 60, toene=d["np"]["toene"], klick=d["np"]["klick"])
        return {"protokoll": PROTOCOL, "panel": _dumps(out)}

    # ---------- Tippen ----------
    async def np_tap(self, d: dict, ziel: str) -> None:
        did = d["id"]
        S = self._np_state(did)
        eid, st = self._anlage()
        z = st.state if st is not None else ""
        name = f"Display {d['name']}"
        teile = ziel.split(":")
        if teile[1] == "taste":
            await self._np_taste(d, S, teile[2] if len(teile) > 2 else "", z)
            self.update()
            return
        try:
            seite = NP_SEITEN[int(teile[1])]
            komp = NP_KOMP[seite][int(teile[2]) - 1]
        except (ValueError, IndexError):
            _LOGGER.debug("NSPanel %s: unbekannter Tipp %s", d["name"], ziel)
            return
        S["bis"] = time.time() + NP_SICHT_S
        if komp == "b_tor":
            if is_armed(z) or z in ("arming", "pending", "triggered"):
                self._np_ton(S, "fehler")  # solange scharf: Tor gesperrt
            elif not await self._np_tor_tun(d, "toggle"):
                self._np_ton(S, "fehler")
        elif komp == "b_torzu":
            if not await self._np_tor_tun(d, "close"):
                self._np_ton(S, "fehler")
        elif komp in ("b_abwesend", "b_nacht"):
            S["modus"] = "arm_away" if komp == "b_abwesend" else "arm_night"
            await self._np_scharf(d, S, eid, name, False)
        elif komp == "b_trotzdem":
            await self._np_scharf(d, S, eid, name, True)
        elif komp == "b_abbrechen":
            if seite == "countdown" and eid and z == "arming":
                await self.monitor.anlage.schalten(eid, "disarm", name)
            S.update(sicht="", pin="", msg="")
        elif komp in ("b_unscharf", "b_sirene"):
            if komp == "b_sirene" and (sid := d["np"]["sirene"]):
                try:
                    await self.hass.services.async_call("homeassistant", "turn_off", {"entity_id": sid}, blocking=False)
                except Exception as err:  # noqa: BLE001
                    _LOGGER.warning("NSPanel %s: Sirene nicht ausgeschaltet: %s", d["name"], err)
            else:
                S.update(sicht="pin", pin="", msg="")
        elif seite == "pin" and len(komp) == 2 and komp[0] == "b" and komp[1].isdigit():
            if len(S["pin"]) < NP_PIN_MAX:
                S["pin"] += komp[1]
            S["msg"] = ""
        elif komp == "b_del":
            S["pin"] = S["pin"][:-1]
        elif komp == "b_ok":
            await self._np_pin(d, S, eid, name)
        self.update()

    async def _np_scharf(self, d: dict, S: dict, eid: str | None, name: str, force: bool) -> None:
        if not eid:
            self._np_ton(S, "fehler")
            return
        res = await self.monitor.anlage.schalten(eid, S["modus"], name, force=force)
        if res.get("ok"):
            S.update(sicht="", offen=[])
            self._np_ton(S, "ok")
            return
        self._np_ton(S, "fehler")
        if res.get("reason") == "open_sensors":
            names = res.get("names") or []
            S["offen"] = [(n, self._np_zustand(s)) for n, s in zip(names, res.get("sensors") or [])]
            S.update(sicht="offen", bis=time.time() + NP_SICHT_S)
        else:
            self.monitor.book.note(f"Alarmanlage nicht geschaltet ({name})", str(res.get("text", ""))[:120])

    def _np_zustand(self, eid: str) -> str:
        st = self.hass.states.get(eid)
        if st is None:
            return ""
        if st.domain == "cover":
            return {"open": "offen", "opening": "öffnet", "closing": "schließt"}.get(st.state, st.state)
        return "offen" if is_on(st) else st.state

    async def _np_pin(self, d: dict, S: dict, eid: str | None, name: str) -> None:
        src = f"display:{d['id']}"
        if wait := self._pin_throttle.locked_for(src):
            S.update(pin="", msg=f"Zu viele Versuche\nnoch {wait} s gesperrt")
            self._np_ton(S, "fehler")
            return
        stored = self.monitor.book.pin
        ok = not stored.get("hash") or (bool(S["pin"]) and await self.hass.async_add_executor_job(verify, stored, S["pin"]))
        if not ok:
            self._pin_throttle.fail(src)
            S.update(pin="", msg="Falsche PIN")
            self._np_ton(S, "fehler")
            _LOGGER.info("NSPanel %s: falsche PIN", d["name"])
            return
        self._pin_throttle.ok(src)
        S.update(sicht="", pin="", msg="")
        if eid:
            res = await self.monitor.anlage.schalten(eid, "disarm", name)
            self._np_ton(S, "ok" if res.get("ok") else "fehler")

    async def _np_taste(self, d: dict, S: dict, seite: str, z: str) -> None:
        """Taste unter der Anzeige: schaltet die eingestellte Entität; ist es das Tor, gilt dieselbe Sperre wie am Knopf."""
        eid = d["np"]["taste_l" if seite == "l" else "taste_r"]
        if not eid:
            return
        if eid == d["np"]["tor"]:
            if is_armed(z) or z in ("arming", "pending", "triggered") or not await self._np_tor_tun(d, "toggle"):
                self._np_ton(S, "fehler")
            return
        svc = tap_service(eid, self.hass.states.get(eid))
        if svc is None:
            self._np_ton(S, "fehler")
            return
        try:
            await self.hass.services.async_call(*svc, {"entity_id": eid}, blocking=False)
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("NSPanel %s: %s nicht geschaltet: %s", d["name"], eid, err)

    def np_watch(self) -> set[str]:
        """Entitäten, deren Änderung ein NSPanel neu zeichnet."""
        out: set[str] = set()
        if any(d.get("typ") == "nspanel" for d in self.displays) and (eid := self.monitor.anlage.main()):
            out.add(eid)
        for d in self.displays:
            if d.get("typ") == "nspanel":
                out |= {e for e in (d["np"]["tor"], d["np"]["kontakt"]) if e}
        return out
