"""Wanddisplay: Musik (Seite „Musik“ mit Bereich ``musik`` und Kachel ``musik``, Firmware ab 0.13.0).

Player wie die Seite „Musik“ im Panel (``musik.py``: Music Assistant zuerst, Zwillinge zusammengefasst, nur Musik,
keine Fernseher). Gezeigt wird je Display der gewählte Player, sonst der passende (läuft im Raum des Displays > läuft >
im Raum > Pause > an > erster). Das Cover liefert ``musik.CoverView`` verkleinert als JPEG.

Ab Firmware 0.15.1 großes Cover mit Akzentfarbe (``farbe``, aus dem Cover, ``musik.async_cover``), Fortschritt
(``pos``/``dur``, die Firmware zählt nur die Sekunden weiter) und Blatt mit Favoriten bzw. Playern (``pl``, mit Gruppen).

Ziele (``display_tap``): ``musik:play``, ``musik:weiter``, ``musik:zurueck``, ``musik:wechseln`` (nächster Player),
``musik:wahl:<entity_id>`` (Player aus ``pl``), ``musik:vol:<0–100>``, ``musik:leiser``/``musik:lauter`` (``VOL_STEP``),
``musik:fav:<i>`` (Favorit i aus ``f``); die Kachel ``musik`` schaltet Play/Pause und stellt die Lautstärke per langem
Tippen (``wa`` = ``vol``).
"""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import State
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.util import dt as dt_util

from .display import C_ACCENT, C_DIM
from .musik import (
    F_NEXT,
    F_PAUSE,
    F_PLAY,
    F_PREVIOUS,
    UNAV,
    async_cover,
    cover_cached,
    cover_key,
    cover_token,
    fav_call,
    fav_user,
    favorites_cached,
    feat,
    is_playing,
    music_players,
    pick,
    volume_call,
    volume_pct,
)

_LOGGER = logging.getLogger(__name__)

FAV_ROWS = 8   # Favoriten im Blatt (Firmware bis 0.15.0 zeigt die ersten 4)
PLAYER_ROWS = 8  # Player im Blatt
VOL_STEP = 2   # Lautstärke-Stufe in % je Druck auf − / + (wie VOL_STEP in modules/basis.js)
STATE_TXT = {"playing": "spielt", "buffering": "lädt …", "paused": "Pause", "idle": "bereit", "on": "an", "off": "aus",
             "standby": "Standby", "unavailable": "nicht erreichbar", "unknown": "unbekannt"}


def meta(st: State | None) -> tuple[str, str]:
    """Titel und Zeile darunter (Interpret · Album bzw. Sender/Quelle)."""
    if st is None or st.state in UNAV or st.state == "off":
        return "", ""
    a = st.attributes
    title = a.get("media_title") or a.get("media_channel") or a.get("source") or a.get("app_name") or ""
    sub = " · ".join(str(x) for x in (a.get("media_artist") or a.get("media_album_artist") or a.get("media_series_title"),
                                      a.get("media_album_name")) if x)
    return str(title)[:60], sub[:60]


def progress(st: State | None) -> tuple[int, int]:
    """Position und Länge des Titels in Sekunden (-1 = unbekannt, z. B. Radio); beim Abspielen hochgerechnet."""
    a = st.attributes if st is not None and st.state not in UNAV and st.state != "off" else {}
    dur, pos = a.get("media_duration"), a.get("media_position")
    if not isinstance(dur, (int, float)) or dur <= 0 or not isinstance(pos, (int, float)):
        return -1, -1
    at = a.get("media_position_updated_at")
    if is_playing(st) and hasattr(at, "timestamp"):
        pos += max(0.0, dt_util.utcnow().timestamp() - at.timestamp())
    return int(min(max(pos, 0), dur)), int(dur)


class MusikMixin:
    """Teil von DisplayHub: Musik-Seite, Kachel und Tipps."""

    @property
    def _musik_sel(self) -> dict[str, str]:
        return self.__dict__.setdefault("_musik_sel_d", {})

    def musik_on(self) -> bool:
        return any("musik" in d["pages"] or "musik" in d["tiles"] for d in self.displays)

    def musik_rows(self) -> list[dict]:
        return music_players(self.hass, self.layout)

    def musik_player(self, d: dict | None = None) -> dict | None:
        rows = self.musik_rows()
        sel = self._musik_sel.get(d["id"]) if d else None
        hit = next((r for r in rows if r["eid"] == sel), None) if sel else None
        return hit or pick(self.hass, rows, (d or {}).get("area") or "")

    def musik_favs(self, r: dict | None) -> list[dict]:
        if r is None:
            return []
        return [f for f in favorites_cached(self.hass, self.layout) if f.get("q") != "ma" or r["ma"]]

    def _cover_url(self, st: State | None) -> str:
        key = cover_key(st)
        token = cover_token(self.hass, st.entity_id) if key else ""
        if not token:
            return ""
        try:
            base = get_url(self.hass, allow_external=False, allow_cloud=False, prefer_external=False)
        except NoURLAvailableError:
            return ""
        return f"{base}/api/haus_visualisierung/cover/{st.entity_id}?token={token}&c={key}"

    def _musik_farbe(self, st: State | None) -> str:
        """Akzentfarbe aus dem Cover; fehlt sie noch, Cover im Hintergrund holen und danach neu senden."""
        key = cover_key(st)
        if not key or st is None:
            return ""
        if (hit := cover_cached(st.entity_id, key)) is not None:
            return hit[2]
        eid = st.entity_id

        async def _hol() -> None:
            if await async_cover(self.hass, eid) is not None:
                self.schedule(0.2)

        busy = self.__dict__.setdefault("_musik_hol", set())
        if (eid, key) not in busy:  # je Bild nur ein Versuch
            if len(busy) > 64:
                busy.clear()
            busy.add((eid, key))
            self.hass.async_create_background_task(_hol(), f"haus_visualisierung cover {eid}")
        return ""

    def musik_list(self, rows: list[dict], sel: str) -> list[list]:
        """Player fürs Blatt: [Name, Ziel, Zeile darunter, Bits 1 spielt / 2 Gruppe / 4 gewählt]."""
        areas = ar.async_get(self.hass)
        out = []
        for r in rows[:PLAYER_ROWS]:
            st = self.hass.states.get(r["eid"])
            a = areas.async_get_area(r["area"]) if r["area"] else None
            title, _sub = meta(st)
            members = (st.attributes.get("group_members") or []) if st is not None else []
            grp = bool(r.get("grp")) or len(members) > 1
            sub = (f"Gruppe · {len(members)} Lautsprecher" if grp and len(members) > 1 else "Gruppe" if grp
                   else a.name if a is not None and a.name != r["name"] else "")
            if is_playing(st) and title:
                sub = f"{sub} · {title}" if sub else title
            out.append([r["name"][:24], f"musik:wahl:{r['eid']}", sub[:40],
                        (1 if is_playing(st) else 0) | (2 if grp else 0) | (4 if r["eid"] == sel else 0)])
        return out

    def musik(self, d: dict) -> dict:
        """Bereich ``musik``: gewählter Player mit Titel, Zustand, Lautstärke, Cover, Fortschritt, Akzentfarbe,
        Favoriten und den übrigen Playern."""
        rows = self.musik_rows()
        r = self.musik_player(d)
        if r is None:
            return {"n": "Musik", "r": "", "t": "", "s": "", "z": "", "play": False, "vol": -1, "bild": "", "mehr": 0,
                    "knoepfe": 0, "f": [], "pos": -1, "dur": -1, "farbe": "", "pl": [], "leer": "Kein Player gefunden"}
        st = self.hass.states.get(r["eid"])
        title, sub = meta(st)
        a = ar.async_get(self.hass).async_get_area(r["area"]) if r["area"] else None
        room = a.name if a is not None and a.name != r["name"] else ""
        knoepfe = (1 if feat(st, F_PREVIOUS) else 0) | (2 if feat(st, F_PAUSE) or feat(st, F_PLAY) else 0) | (4 if feat(st, F_NEXT) else 0)
        favs = self.musik_favs(r)[:FAV_ROWS]
        pos, dur = progress(st)
        return {"n": r["name"][:24], "r": room[:24], "t": title or ("Nichts läuft" if st is None or not is_playing(st) else ""),
                "s": sub, "z": STATE_TXT.get(st.state if st else "unavailable", st.state if st else ""),
                "play": is_playing(st), "vol": volume_pct(st), "bild": self._cover_url(st), "mehr": max(0, len(rows) - 1),
                "knoepfe": knoepfe if st is not None and st.state not in UNAV else 0,
                "f": [[f["n"][:24], f"musik:fav:{i}"] for i, f in enumerate(favs)], "pos": pos, "dur": dur,
                "farbe": self._musik_farbe(st), "pl": self.musik_list(rows, r["eid"]) if len(rows) > 1 else [], "leer": ""}

    def _tile_musik(self, base: dict) -> None:
        """Kachel „Musik“: Titel des laufenden (bzw. passenden) Players, Tipp Play/Pause, langes Tippen Lautstärke."""
        r = self.musik_player()
        base.update(n="Musik", i="music", f=C_DIM, v="Kein Player")
        if r is None:
            return
        st = self.hass.states.get(r["eid"])
        title, sub = meta(st)
        playing = is_playing(st)
        base.update(n=r["name"][:20], i="speaker-play" if playing else "speaker", f=C_ACCENT if playing else C_DIM,
                    v=title or STATE_TXT.get(st.state if st else "unavailable", ""), vf="" if playing else C_DIM,
                    s=sub, u=STATE_TXT.get(st.state, st.state) if st is not None and title else "")
        if st is not None and st.state not in UNAV and (feat(st, F_PAUSE) or feat(st, F_PLAY)):
            base["a"] = True
        if (v := volume_pct(st)) >= 0:
            base["w"], base["wa"] = v, "vol"

    def musik_watch(self) -> set[str]:
        return {r["eid"] for r in self.musik_rows()} if self.musik_on() else set()

    async def _musik_call(self, call: tuple[str, str, dict] | None) -> None:
        if call is None:
            return
        try:
            await self.hass.services.async_call(*call, blocking=False)
        except Exception as err:  # noqa: BLE001 – Player nicht erreichbar
            _LOGGER.warning("Display: Musik %s.%s fehlgeschlagen: %s", call[0], call[1], err)

    async def musik_tap(self, d: dict | None, ziel: str) -> None:
        """Tipp auf der Seite „Musik“ bzw. auf der Kachel (d = None: Kachel ohne Display-Wahl)."""
        r = self.musik_player(d)
        if r is None:
            return
        eid = r["eid"]
        st = self.hass.states.get(eid)
        cmd = ziel.split(":", 2)
        art = cmd[1] if len(cmd) > 1 else ""
        if art == "wahl" and d is not None:
            if len(cmd) > 2 and any(x["eid"] == cmd[2] for x in self.musik_rows()):
                self._musik_sel[d["id"]] = cmd[2]
            return
        if art == "wechseln" and d is not None:
            rows = self.musik_rows()
            i = next((k for k, x in enumerate(rows) if x["eid"] == eid), -1)
            if rows:
                self._musik_sel[d["id"]] = rows[(i + 1) % len(rows)]["eid"]
            return
        if art == "play":
            await self._musik_call(("media_player", "media_play_pause", {"entity_id": eid}))
        elif art == "weiter":
            await self._musik_call(("media_player", "media_next_track", {"entity_id": eid}))
        elif art == "zurueck":
            await self._musik_call(("media_player", "media_previous_track", {"entity_id": eid}))
        elif art == "vol" and st is not None and len(cmd) > 2 and cmd[2].isdigit():
            await self._musik_call(volume_call(st, int(cmd[2])))
        elif art in ("leiser", "lauter") and (v := volume_pct(st)) >= 0:
            await self._musik_call(volume_call(st, v + (VOL_STEP if art == "lauter" else -VOL_STEP)))
        elif art == "fav" and len(cmd) > 2 and cmd[2].isdigit():
            favs = self.musik_favs(r)
            i = int(cmd[2])
            if i < len(favs):
                await self._musik_call(fav_call(self.hass, eid, favs[i], r["ma"], fav_user(self.layout)))

    async def musik_tile_tap(self, ziel_wert: int | None = None) -> Any:
        """Kachel: Tipp = Play/Pause, Regler = Lautstärke."""
        await self.musik_tap(None, "musik:play" if ziel_wert is None else f"musik:vol:{max(0, min(100, ziel_wert))}")
