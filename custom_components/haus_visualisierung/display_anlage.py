"""Wanddisplay: Alarmanlage (Alarmo) mit den vorhandenen Bereichen, ohne neue Firmware.

- Hinweiszeile: „Wird scharf · noch 25 s“ (Knopf „Abbrechen“), „Eingangsverzögerung“ (Knopf „Unscharf“), scharf
  (Knopf „Unscharf“), jeweils vor Meldungen, Gute Nacht und Geräten (nur ein Alarm geht vor); Fehler beim Scharfschalten kommen als Warnung aus alerts.py.
- Eingangsverzögerung: weckt alle Displays (Bereich ``wecken``) und öffnet eine Detailkarte mit Knopf „Unscharf“.
- Bildschirmschoner: „Scharf · Nacht“ in der Zeile; Kachel einer Alarmanlage: Tippen schaltet unscharf bzw. scharf (Abwesend).
- Ziele ``anlage:aus`` (unscharf) und ``anlage:an`` (scharf, Abwesend) über ``alarmanlage.py``; die PIN fragt das
  Tastenfeld vorher ab (Schutzart „Alarm aus“ bzw. „Abwesend/Urlaub“, pin.py).

Teil von ``DisplayHub`` (``display_hub.py``).
"""

from __future__ import annotations

import time
from typing import Any

from homeassistant.core import State

from .alarmanlage import STATE_TXT, countdown, is_armed
from .display import C_ALERT, C_DIM, C_OK, C_WARM

ANLAGE_WAKE_S = 60
TICK_S = 5            # so oft kommt die Restzeit während eines Countdowns neu


def _gross(t: str) -> str:
    return t[:1].upper() + t[1:]


class AnlageMixin:
    """Wanddisplay: Alarmanlage."""

    def _anlage(self) -> tuple[str | None, State | None]:
        eid = self.monitor.anlage.main()
        return eid, (self.hass.states.get(eid) if eid else None)

    def anlage_check(self) -> None:
        """Vor jedem Aufbau: Eingangsverzögerung beginnt → wecken und Karte öffnen; endet → Karte schließen."""
        _eid, st = self._anlage()
        pending = st is not None and st.state == "pending"
        if pending and not self._an_pending:
            left = countdown(st)
            for d in self.displays:
                self._wake_n += 1
                h = max(d["bright_day"], 60)
                self._an_wake[d["id"]] = {"n": self._wake_n, "h": h, "s": ANLAGE_WAKE_S, "bis": time.time() + ANLAGE_WAKE_S}
                self._detail_n += 1
                self._details[d["id"]] = {
                    "n": self._detail_n, "i": "shield-lock", "f": C_ALERT, "t": "Alarmanlage ist scharf",
                    "v": f"{left} s" if left else "", "s": "Eingangsverzögerung – jetzt unscharf schalten",
                    "b": [], "k": [], "z": ["Sonst löst der Alarm aus."], "knopf": [["Unscharf", "anlage:aus"]], "at": time.time(),
                    "anlage": True,
                }
        elif not pending and self._an_pending:
            self._an_wake.clear()
            for did in [k for k, v in self._details.items() if v.get("anlage")]:
                self._details.pop(did, None)
        self._an_pending = pending
        if st is not None and st.state in ("arming", "pending"):
            self.schedule(TICK_S)  # Restzeit in der Hinweiszeile weiterzählen

    def anlage_wake(self, d: dict) -> dict | None:
        w = self._an_wake.get(d["id"])
        if not w or time.time() > w["bis"]:
            return None
        return {k: w[k] for k in ("n", "h", "s")}

    def anlage_hinweis(self) -> dict | None:
        """Hinweiszeile: Countdown bzw. „Scharf“ mit Knopf, Vorrang vor allem außer einem Alarm."""
        eid, st = self._anlage()
        if st is None:
            return None
        left = countdown(st)
        if st.state == "pending":
            return {"i": "shield-lock", "f": C_ALERT, "n": "Eingangsverzögerung", "s": f"noch {left} s – unscharf schalten" if left else "unscharf schalten",
                    "knopf": "Unscharf", "ziel": "anlage:aus"}
        if st.state == "arming":
            return {"i": "shield-lock", "f": C_WARM, "n": "Alarmanlage wird scharf", "s": f"noch {left} s" if left else "",
                    "knopf": "Abbrechen", "ziel": "anlage:aus"}
        if is_armed(st.state):
            return {"i": "shield-lock", "f": C_OK, "n": _gross(STATE_TXT.get(st.state, "scharf")), "s": self.monitor.anlage._name(eid),
                    "knopf": "Unscharf", "ziel": "anlage:aus"}
        return None

    def anlage_zeile(self) -> dict | None:
        """Bildschirmschoner: „Scharf · Nacht“, solange die Anlage scharf ist."""
        _eid, st = self._anlage()
        if st is None or not (is_armed(st.state) or st.state == "arming"):
            return None
        return {"i": "shield-lock", "t": _gross(STATE_TXT.get(st.state, "scharf"))}

    def anlage_tile(self, base: dict[str, Any], st: State | None) -> None:
        """Kachel einer Alarmanlage: Zustand, Farbe und was ein Tipp tut."""
        if st is None:
            return
        on = is_armed(st.state) or st.state in ("arming", "pending", "triggered")
        left = countdown(st)
        base.update(i="shield-lock" if on else "shield-home", f=C_ALERT if st.state in ("pending", "triggered") else C_OK if on else C_DIM,
                    v=STATE_TXT.get(st.state, st.state) + (f" · {left} s" if left else ""),
                    s="Tippen: unscharf" if on else "Tippen: scharf (Abwesend)", a=True)

    @staticmethod
    def anlage_target(st: State | None) -> str:
        """Ziel eines Tipps auf die Kachel der Anlage."""
        on = st is not None and (is_armed(st.state) or st.state in ("arming", "pending", "triggered"))
        return "anlage:aus" if on else "anlage:an"

    async def anlage_tap(self, d: dict, ziel: str, eid: str | None = None) -> None:
        eid = eid or self.monitor.anlage.main()
        if not eid:
            return
        action = "disarm" if ziel == "anlage:aus" else "arm_away"
        res = await self.monitor.anlage.schalten(eid, action, f"Display {d['name']}")
        if action == "disarm":
            for did in [k for k, v in self._details.items() if v.get("anlage")]:
                self._details.pop(did, None)
        if not res.get("ok"):
            # Fehler zeigt die Warnung „Scharfschalten fehlgeschlagen“ (alerts.py); falscher Code o. Ä. kommt ins Protokoll
            if res.get("reason") not in ("open_sensors",):
                self.monitor.book.note(f"Alarmanlage nicht geschaltet (Display {d['name']})", str(res.get("text", ""))[:120])
        self.update()
