"""Wanddisplay: Wecken über Bewegungsmelder, Popups, Erkennungen von UniFi Protect und Klingel.

Teil von ``DisplayHub`` (``display_hub.py``).
"""

from __future__ import annotations

import logging
import time
from typing import Any

from homeassistant.core import State, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.util import dt as dt_util

from .alerts import UNAV, is_on
from .display import (
    BELL_IMG,
    C_ACCENT,
    C_ALERT,
    C_OK,
    C_WARM,
    DETECT_POPUP,
    DISPLAY_ICONS,
    POPUP_MAX,
    POPUP_S,
    WAKE_S,
)
from .kameras import cam_entities
from .klingel import find_bell, find_bell_camera

_LOGGER = logging.getLogger(__name__)


class MeldungenMixin:
    """Wanddisplay: Wecken über Bewegungsmelder, Popups, Erkennungen von UniFi Protect und Klingel."""

    # ---------- Wecken über Bewegungsmelder (Backlog 26) ----------
    def _wake_display(self, d: dict) -> None:
        self._wake_n += 1
        # nachts die Nacht-Helligkeit (mindestens 10 %, sonst bliebe es dunkel), sonst die Tag-Helligkeit
        h = max(d["bright_night"], 10) if self._mode() == "nacht" else d["bright_day"]
        self._wake[d["id"]] = {"n": self._wake_n, "h": h, "s": WAKE_S}

    @callback
    def _motion(self, eid: str, on: bool) -> None:
        for d in self.displays:
            if d.get("motion") != eid:
                continue
            if on:
                self._wake_display(d)
            else:
                self._wake.pop(d["id"], None)
        self.schedule(0)

    def wecken(self, d: dict) -> dict | None:
        """Bereich `wecken`: solange der Bewegungsmelder an ist; ein neues `n` weckt das Display.
        Die Eingangsverzögerung der Alarmanlage weckt jedes Display (display_anlage.py)."""
        if (w := self.anlage_wake(d)) is not None:
            return w
        if not d.get("motion") or not is_on(self.hass.states.get(d["motion"])):
            self._wake.pop(d["id"], None)
            return None
        if d["id"] not in self._wake:
            self._wake_display(d)
        return self._wake[d["id"]]

    # ---------- Popups (Backlog 27): kurze Meldungen mit „OK“ ----------
    def _popup_sources(self) -> dict[str, dict[str, Any]]:
        """Was als Popup erscheinen darf: neue Meldungen (Alarme nur ohne Vollbild), fertige Haushaltsgeräte, Heimkommen."""
        out: dict[str, dict[str, Any]] = {}
        for a in self._alerts():
            lvl = a.get("level")
            if a.get("status") != "neu" or lvl not in ("alarm", "warn", "info"):
                continue
            ic = str(a.get("icon") or "").removeprefix("mdi:")
            out[f"m:{a['key']}"] = {"lvl": lvl, "i": ic if ic in DISPLAY_ICONS else ("alarm-light" if lvl == "alarm" else "bell-alert"),
                                    "f": C_ALERT if lvl == "alarm" else C_WARM if lvl == "warn" else C_ACCENT,
                                    "t": str(a.get("title", "")), "s": str(a.get("detail") or "")}
        for r in self.monitor.appliances.snapshot():
            if r.get("state") == "fertig":
                ic = str(r.get("icon") or "").removeprefix("mdi:")
                out[f"g:{r['id']}"] = {"lvl": "geraet", "i": ic if ic in DISPLAY_ICONS else "check-circle-outline", "f": C_OK,
                                       "t": f"{r['name']} fertig", "s": ""}
        # Heimkommen: „Tobias kommt heim“, sobald die Ankunft in den eingestellten Minuten liegt (bis zur Ankunft)
        for eid, h in self.monitor.heim.snapshot().items():
            if h.get("soon"):
                mins = max(1, round((h["arrive"] - time.time()) / 60))
                out[f"h:{eid}:{h['n']}"] = {"lvl": "heim", "i": "home-account", "f": C_OK, "t": f"{h['name']} kommt heim",
                                           "s": f"in etwa {mins} min"}
        now = time.time()
        for k, p in list(self._det_popups.items()):
            if now - p["at"] >= POPUP_S:
                del self._det_popups[k]
            else:
                out[k] = p
        return out

    # ---------- Kameras (UniFi Protect oder allgemein): Erkennungen (letzte für die Kachel, an der Klingel als Popup) ----------
    def protect(self) -> dict[str, Any]:
        """Kameras (cam_entities: Protect oder allgemein), höchstens jede Minute neu aus der Registrierung."""
        if time.time() - self._protect["at"] > 60:
            self._protect = {"at": time.time(), "ents": cam_entities(self.hass, self.layout)}
        return self._protect["ents"]

    def _cam_name(self, cam: str) -> str:
        st = self.hass.states.get(cam) if cam else None
        return str((st.name if st else "") or cam or "Kamera")

    @callback
    def _detection(self, eid: str, old: State | None, new: State | None) -> None:
        if not is_on(new) or is_on(old) or (old is not None and old.state in UNAV):
            return
        kind, cam = self.protect()["detect"][eid]
        self._last_det = {"kind": kind, "cam": cam, "at": time.time()}
        bell_cam = self.bell_camera() if any(d.get("popup", True) for d in self.displays) else None
        if kind in DETECT_POPUP and cam and cam == bell_cam:
            self._det_n += 1
            self._det_popups[f"k:{self._det_n}"] = {"lvl": "kamera", "i": "doorbell-video", "f": C_ACCENT, "at": time.time(),
                                                   "t": f"{DETECT_POPUP[kind]} an der Tür", "s": self._cam_name(cam)}
        self.schedule(0.5)

    def _update_popups(self) -> None:
        src = self._popup_sources()
        now = time.time()
        if self._popup_seen is None:  # nach dem Start: Bestehendes nicht als Popup zeigen
            self._popup_seen = set(src)
            return
        new = [k for k in src if k not in self._popup_seen]
        self._popup_seen = set(src)
        for d in self.displays:
            if not d.get("popup", True):
                self._popups.pop(d["id"], None)
                continue
            # erledigte (Meldung weg, Gerät quittiert) und zu alte Popups fallen weg
            q = [p for p in self._popups.get(d["id"], []) if p["key"] in src and now - p["at"] < POPUP_S]
            for k in new:
                if src[k]["lvl"] == "alarm" and d["alarm"]:
                    continue  # Alarme zeigt das Vollbild
                self._popup_n += 1
                q.append({"key": k, "at": now, "n": self._popup_n, **{x: src[k][x] for x in ("i", "f", "t", "s")}})
            self._popups[d["id"]] = q[-POPUP_MAX:]

    def popup(self, d: dict) -> dict | None:
        """Bereich `popup`: ältestes wartendes Popup; ein neues `n` zeigt es (und weckt außer nachts)."""
        q = self._popups.get(d["id"]) or []
        if not q:
            return None
        p = q[0]
        when = dt_util.as_local(dt_util.utc_from_timestamp(p["at"])).strftime("%H:%M")
        return {"n": p["n"], "i": p["i"], "f": p["f"], "t": p["t"], "s": " · ".join(x for x in (p["s"], when) if x),
                "mehr": len(q) - 1, "wecken": self._mode() != "nacht"}

    # ---------- Klingel (Einstellungen → Klingel, wie das Overlay im Panel) ----------
    def bell_entity(self) -> str | None:
        if not any(d.get("bell", True) and d.get("device") for d in self.displays):
            return None
        return find_bell(self.hass, self.layout.get("doorbell") or {})

    def bell_camera(self) -> str | None:
        """Kamera der Klingel; bei UniFi Protect die Kamera-Entität desselben Geräts, die protect_entities wählt
        (Hauptkanal, nicht Paketkamera oder „insecure“), damit Standbild und Erkennungen zur selben Kamera gehören."""
        cam = find_bell_camera(self.hass, self.layout.get("doorbell") or {}, self.bell_entity())
        cams = self.protect().get("cameras") or []
        if cam and cams and cam not in cams:
            reg = er.async_get(self.hass)
            dev = (e := reg.async_get(cam)) and e.device_id
            same = [c for c in cams if dev and (x := reg.async_get(c)) and x.device_id == dev]
            if same:
                return same[0]
        return cam

    @callback
    def start_ring(self, test: bool = False) -> None:
        cfg = self.layout.get("doorbell") or {}
        again = self.ring is not None
        self._ring_n += 1
        self.ring = {"n": self._ring_n, "again": again, "test": test, "at": dt_util.now().strftime("%H:%M"),
                     "cam": self.bell_camera(), "offen": False}
        self._ring_until(int(cfg.get("timeout") or 60))
        if not test:
            self._los_soon()
        self.update()

    def _ring_until(self, secs: int) -> None:
        if self._ring_timer:
            self._ring_timer()

        @callback
        def _end(_now: Any) -> None:
            self._ring_timer = None
            self.ring = None
            self.update()

        self.ring["bis"] = int(time.time()) + secs
        self._ring_timer = async_call_later(self.hass, secs, _end)

    def klingel(self) -> dict | None:
        """Klingel-Overlay: Titel, Kamera und Zeit, Adresse eines verkleinerten Kamerabilds, Türöffner ja/nein."""
        r = self.ring
        if not r:
            return None
        cfg = self.layout.get("doorbell") or {}
        cam = r["cam"]
        st = self.hass.states.get(cam) if cam else None
        bild = ""
        if st and st.attributes.get("access_token"):
            try:
                base = get_url(self.hass, allow_external=False, allow_cloud=False, prefer_external=False)
                bild = f"{base}/api/camera_proxy/{cam}?token={st.attributes['access_token']}&width={BELL_IMG[0]}&height={BELL_IMG[1]}"
            except NoURLAvailableError:
                pass
        name = (st.name if st else "") or "Haustür"
        titel = "Test: Es klingelt" if r["test"] else "Es klingelt erneut" if r["again"] else "Es klingelt"
        lock = cfg.get("lock") or ""
        return {"n": r["n"], "t": titel, "s": f"{name} · {r['at']}", "bild": bild,
                "tuer": bool(lock and self.hass.states.get(lock)), "offen": r["offen"], "bis": r["bis"]}

    async def _open_door(self) -> None:
        """Türöffner wie „Tür öffnen“ im Panel (panel-klingel.js _openDoor)."""
        cfg = self.layout.get("doorbell") or {}
        eid = cfg.get("lock") or ""
        st = self.hass.states.get(eid)
        if not st:
            return
        d = st.domain
        if d == "lock":
            await self.hass.services.async_call("lock", "open" if int(st.attributes.get("supported_features") or 0) & 1 else "unlock",
                                                {"entity_id": eid}, blocking=True)
        elif d in ("button", "input_button"):
            await self.hass.services.async_call(d, "press", {"entity_id": eid}, blocking=True)
        elif d in ("script", "scene"):
            await self.hass.services.async_call(d, "turn_on", {"entity_id": eid}, blocking=True)
        else:
            svc = d if d in ("switch", "input_boolean", "light") else "homeassistant"
            await self.hass.services.async_call(svc, "turn_on", {"entity_id": eid}, blocking=True)
            pulse = cfg.get("pulse", 2)
            if isinstance(pulse, (int, float)) and pulse > 0:
                async def _off(_now: Any) -> None:
                    await self.hass.services.async_call(svc, "turn_off", {"entity_id": eid}, blocking=False)
                async_call_later(self.hass, pulse, _off)
