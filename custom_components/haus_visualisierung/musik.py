"""Musik und Medien: Player erkennen (Music Assistant zuerst), Favoriten, Kopplung an Klingel und Hausmodus, Cover fürs Display.

- Erkennung wie ``msPlayers`` in ``frontend/modules/musik.js``: jede ``media_player``-Entität, die nicht versteckt ist.
  Art je Player aus den Einstellungen (``musik.players``: "musik", "tv", "-"), sonst Label ``haus_musik`` (Musik),
  sonst Geräteklasse ``tv`` bzw. Fernseher-Integrationen → "tv", sonst "musik".
- Music Assistant (Plattform ``music_assistant``) legt für jeden Player, den es steuert, eine eigene Entität an. Gibt es
  denselben Player auch direkt (Sonos, Cast, AirPlay …: gleicher Name oder gleiche unique_id), zählt nur der von Music
  Assistant („Zwilling“); er übernimmt den Raum des Zwillings, falls er selbst keinen hat. Ausnahme: der Zwilling ist in
  den Einstellungen ausdrücklich als Musik oder Fernseher eingetragen.
- Favoriten: aus Music Assistant (``music_assistant.get_library`` mit ``favorite``: Sender, Playlists, Alben, Künstler,
  Titel, Podcasts; nur für Player von Music Assistant; ist Music Assistant noch nicht geladen oder schlägt der Abruf fehl,
  wird beim nächsten Mal erneut gefragt statt eine leere Liste zwischenzuspeichern). Seit Music Assistant 2.7 gehören
  Bibliothek und Favoriten einem Benutzer: ``musik.ma_user`` fragt die Favoriten dieses Benutzers ab (``username``),
  sonst die des Benutzers, mit dem Home Assistant angemeldet ist und eigene (``musik.favs``, gespielt per ``media_player.play_media``).
- Klingel (``klingel.py`` ruft ``async_ring``): laufende Musik leiser bzw. pausieren, nach ``bell_s`` wieder wie vorher.
- Hausmodus (``mode.py`` ruft ``apply_house_mode``): in den Modi aus ``pause_modes`` alle laufenden Player pausieren.
- Gruppen: Player von Music Assistant bekommen ``mid`` (Player-ID = unique_id) und ``grp`` (eigener Gruppen-Player,
  ``mass_player_type`` „group“); das Frontend fasst damit Gruppen-Player, gemeinsam spielende Player (gleiche
  ``active_queue``) und gekoppelte Player (``group_members``) zu einem Block zusammen (``groupsOf`` in musik.js).
- ``CoverView``: Cover eines Players verkleinert als JPEG (Wanddisplay, Seite „Musik“), mit dem Zugangsschlüssel der
  Entität wie ``/api/media_player_proxy``; ``async_cover`` bestimmt dabei die Akzentfarbe (``accent``) fürs Display.
"""

from __future__ import annotations

import asyncio
import colorsys
import hmac
import io
import logging
import re
import time
from typing import Any

from aiohttp import web

from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant, State, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later

_LOGGER = logging.getLogger(__name__)

MA = "music_assistant"
LABEL = "haus_musik"
UNAV = ("unavailable", "unknown")
PLAYING = ("playing", "buffering")
# Integrationen, deren Player Fernseher bzw. Mediacenter sind (ohne Geräteklasse)
TV_PLATFORMS = {"webostv", "samsungtv", "androidtv", "androidtv_remote", "bravia", "braviatv", "philips_js", "vizio",
                "panasonic_viera", "roku", "apple_tv", "kodi", "plex", "jellyfin", "emby", "firetv", "lg_netcast", "hisense_aehdtv"}
# Favoriten aus Music Assistant: diese Arten, je höchstens FAV_MAX
FAV_TYPES = ("radio", "playlist", "album", "artist", "track", "podcast")
FAV_MAX = 12
FAV_TTL = 600  # Sekunden
FAV_RETRY = 60  # Sekunden bis zum nächsten Versuch, wenn der Abruf fehlschlug
COVER_EDGE = 220  # Kantenlänge des Covers am Display (Firmware ab 0.15.1; ältere verkleinern selbst auf 120)
_NORM = re.compile(r"[^a-z0-9]+")
# media_player.supported_features
F_PAUSE, F_VOLUME_SET, F_VOLUME_MUTE, F_PREVIOUS, F_NEXT = 1, 4, 8, 16, 32
F_PLAY_MEDIA, F_VOLUME_STEP, F_SELECT_SOURCE, F_PLAY, F_GROUPING = 512, 1024, 2048, 16384, 524288


def _norm(s: Any) -> str:
    return _NORM.sub("", str(s or "").lower())


def cfg(layout: dict) -> dict:
    return layout.get("musik") or {}


def feat(st: State | None, f: int) -> bool:
    return bool(st is not None and int(st.attributes.get("supported_features") or 0) & f)


def players(hass: HomeAssistant, layout: dict) -> list[dict]:
    """Alle Player mit Art, Raum und Herkunft: [{eid, name, kind, ma, area}] (ohne „-“ und ohne Zwillinge)."""
    C = cfg(layout)
    if C.get("enabled") is False:
        return []
    sets = C.get("players") or {}
    ent_reg, dev_reg = er.async_get(hass), dr.async_get(hass)
    labelled_devs = {d.id for d in dr.async_entries_for_label(dev_reg, LABEL)}
    rows: list[dict] = []
    for st in hass.states.async_all("media_player"):
        ent = ent_reg.async_get(st.entity_id)
        if ent is not None and (ent.hidden_by or ent.disabled_by):
            continue
        dev = dev_reg.async_get(ent.device_id) if ent is not None and ent.device_id else None
        platform = ent.platform if ent is not None else ""
        area = (ent.area_id if ent is not None else None) or (dev.area_id if dev else None) or ""
        kind = sets.get(st.entity_id)
        if kind not in ("musik", "tv", "-"):
            if ent is not None and (LABEL in ent.labels or (dev is not None and dev.id in labelled_devs)):
                kind = "musik"
            elif st.attributes.get("device_class") == "tv" or platform in TV_PLATFORMS:
                kind = "tv"
            else:
                kind = "musik"
        row = {"eid": st.entity_id, "name": str(st.name or st.entity_id), "kind": kind, "ma": platform == MA,
               "area": area, "uid": _norm(ent.unique_id) if ent is not None else "", "set": st.entity_id in sets}
        if platform == MA and ent is not None:
            row["mid"] = str(ent.unique_id)
            if st.attributes.get("mass_player_type") == "group":
                row["grp"] = True
        rows.append(row)
    ma = [r for r in rows if r["ma"]]
    names = {_norm(r["name"]): r for r in ma}
    uids = {r["uid"]: r for r in ma if r["uid"]}
    out = []
    for r in rows:
        twin = None if r["ma"] else (uids.get(r["uid"]) if r["uid"] else None) or names.get(_norm(r["name"]))
        if twin is not None and not r["set"]:
            if not twin["area"]:
                twin["area"] = r["area"]
            continue
        out.append(r)
    out = [r for r in out if r["kind"] != "-"]
    for r in out:
        r.pop("uid", None)
        r.pop("set", None)
    return sorted(out, key=lambda r: (r["kind"] != "musik", r["name"].lower()))


def music_players(hass: HomeAssistant, layout: dict) -> list[dict]:
    return [r for r in players(hass, layout) if r["kind"] == "musik"]


def is_playing(st: State | None) -> bool:
    return st is not None and st.state in PLAYING


def pick(hass: HomeAssistant, rows: list[dict], area: str = "") -> dict | None:
    """Player für Mini-Player, Kachel und Display: läuft im Raum > läuft > im Raum > an > erster."""
    def st(r: dict) -> State | None:
        return hass.states.get(r["eid"])
    tests = [lambda r: is_playing(st(r)) and area and r["area"] == area, lambda r: is_playing(st(r)),
             lambda r: area and r["area"] == area, lambda r: (s := st(r)) is not None and s.state == "paused",
             lambda r: (s := st(r)) is not None and s.state not in UNAV]
    for t in tests:
        hit = next((r for r in rows if t(r)), None)
        if hit:
            return hit
    return rows[0] if rows else None


# ---------- Favoriten ----------
_FAV: dict[str, Any] = {"at": 0.0, "items": [], "task": None, "user": "", "ok": False}


def _user(layout: dict) -> str:
    return str(cfg(layout).get("ma_user") or "").strip()


def fav_user(layout: dict) -> str:
    """Benutzer in Music Assistant, aus dessen Bibliothek die Favoriten stammen (leer = Standard)."""
    return _user(layout)


def _check_user(layout: dict) -> None:
    """Anderer Benutzer in den Einstellungen: Zwischenspeicher verwerfen."""
    if _FAV["user"] != _user(layout):
        _FAV.update(at=0.0, items=[], user=_user(layout), ok=False)


def fav_info() -> dict:
    """Stand der Favoriten aus Music Assistant fürs Panel (Hinweis bei leerer Liste)."""
    return {"ma": _FAV["ok"], "n": len(_FAV["items"]), "user": _FAV["user"]}


def favorites_cached(hass: HomeAssistant, layout: dict) -> list[dict]:
    """Favoriten ohne zu warten (Displays): Music Assistant aus dem Zwischenspeicher (holt bei Bedarf im Hintergrund
    neu), dann die eigenen."""
    C = cfg(layout)
    _check_user(layout)
    if C.get("ma_favs", True) and time.time() - _FAV["at"] > FAV_TTL and not _FAV["task"]:
        _FAV["at"] = time.time()
        _FAV["task"] = hass.async_create_background_task(_async_load_ma(hass, _FAV["user"]), "haus_musik_favoriten")
    ma = _FAV["items"] if C.get("ma_favs", True) else []
    return [*ma, *own_favorites(layout)]


def own_favorites(layout: dict) -> list[dict]:
    return [{"n": f["n"], "id": f["id"], "t": f.get("t") or "music", "q": "ha", "bild": ""} for f in cfg(layout).get("favs") or []]


async def async_favorites(hass: HomeAssistant, layout: dict, neu: bool = False) -> list[dict]:
    """Favoriten fürs Panel (wartet auf Music Assistant, höchstens einmal je FAV_TTL)."""
    C = cfg(layout)
    _check_user(layout)
    if C.get("ma_favs", True) and (neu or time.time() - _FAV["at"] > FAV_TTL):
        _FAV["at"] = time.time()
        await _async_load_ma(hass, _FAV["user"])
    return [*(_FAV["items"] if C.get("ma_favs", True) else []), *own_favorites(layout)]


async def _async_load_ma(hass: HomeAssistant, user: str = "") -> None:
    try:
        entries = [e for e in hass.config_entries.async_entries(MA) if e.state.value == "loaded"]
        if not entries or not hass.services.has_service(MA, "get_library"):
            # Music Assistant (noch) nicht geladen, z. B. kurz nach dem Start: nichts merken, beim nächsten Mal neu fragen
            _FAV.update(items=[], at=0.0, ok=False)
            return

        async def lesen(typ: str) -> list[dict] | None:
            try:
                res = await hass.services.async_call(MA, "get_library", {
                    "config_entry_id": entries[0].entry_id, "media_type": typ, "favorite": True, "limit": FAV_MAX,
                    "order_by": "name", **({"username": user} if user else {})}, blocking=True, return_response=True)
            except Exception as err:  # noqa: BLE001 – ältere Music-Assistant-Versionen, Server weg
                _LOGGER.debug("Music Assistant: Favoriten (%s) nicht lesbar: %s", typ, err)
                return None
            out: list[dict] = []
            for it in (res or {}).get("items") or []:
                if isinstance(it, dict) and it.get("uri") and it.get("name"):
                    img = it.get("image")
                    out.append({"n": str(it["name"])[:60], "id": str(it["uri"]), "t": typ, "q": "ma",
                                "bild": img if isinstance(img, str) else ""})
            return out

        teile = await asyncio.gather(*(lesen(t) for t in FAV_TYPES))
        if all(t is None for t in teile):
            _LOGGER.warning("Music Assistant: Favoriten nicht lesbar, neuer Versuch in %s s", FAV_RETRY)
            _FAV["at"] = time.time() - FAV_TTL + FAV_RETRY
            return  # bisherige Liste behalten
        _FAV["items"] = [f for t in teile for f in t or []]
        _FAV["ok"] = True
    finally:
        _FAV["task"] = None


def fav_call(hass: HomeAssistant, eid: str, fav: dict, is_ma: bool, user: str = "") -> tuple[str, str, dict] | None:
    """Dienstaufruf, der einen Favoriten auf einem Player startet (None = passt nicht zu diesem Player).

    Music Assistant ab 2.7 hat eine Bibliothek je Benutzer: ``library://…`` gilt nur für den Benutzer, aus dessen
    Bibliothek der Favorit stammt. Ohne ``username`` spielt Music Assistant für den aufrufenden HA-Benutzer, beim
    Wanddisplay also für keinen (Standardkonto) – der Favorit war dann nicht auffindbar und es passierte nichts."""
    if fav.get("q") == "ma":
        if not is_ma:
            return None
        data = {"entity_id": eid, "media_id": fav["id"]}
        if fav.get("t"):
            data["media_type"] = fav["t"]
        if user:
            data["username"] = user
        return (MA, "play_media", data)
    return ("media_player", "play_media", {"entity_id": eid, "media_content_id": fav["id"],
                                           "media_content_type": fav.get("t") or "music"})


# ---------- Bedienung (Display, Klingel, Hausmodus) ----------
async def async_call(hass: HomeAssistant, domain: str, service: str, data: dict) -> None:
    data = {k: v for k, v in data.items() if v is not None}
    try:
        await hass.services.async_call(domain, service, data, blocking=False)
    except Exception as err:  # noqa: BLE001
        _LOGGER.warning("Musik: %s.%s für %s fehlgeschlagen: %s", domain, service, data.get("entity_id"), err)


def volume_call(st: State, pct: int) -> tuple[str, str, dict] | None:
    if not feat(st, F_VOLUME_SET):
        return None
    return ("media_player", "volume_set", {"entity_id": st.entity_id, "volume_level": round(max(0, min(100, pct)) / 100, 2)})


def volume_pct(st: State | None) -> int:
    """Lautstärke 0–100, -1 = nicht stellbar."""
    if st is None or st.state in UNAV or not feat(st, F_VOLUME_SET):
        return -1
    v = st.attributes.get("volume_level")
    return round(float(v) * 100) if isinstance(v, (int, float)) else -1


_RING: dict[str, Any] = {"prev": {}, "undo": None}


async def async_ring(hass: HomeAssistant, layout: dict) -> None:
    """Es klingelt: laufende Musik leiser bzw. pausieren, nach bell_s wieder wie vorher (bei erneutem Klingeln länger)."""
    C = cfg(layout)
    how = C.get("bell", "leiser")
    if C.get("enabled") is False or how == "aus":
        return
    prev: dict[str, tuple[str, Any]] = _RING["prev"]
    for r in music_players(hass, layout):
        st = hass.states.get(r["eid"])
        if not is_playing(st) or r["eid"] in prev:
            continue
        if how == "pause" and feat(st, F_PAUSE):
            prev[r["eid"]] = ("play", None)
            await async_call(hass, "media_player", "media_pause", {"entity_id": r["eid"]})
        elif how == "leiser" and (v := volume_pct(st)) > int(C.get("bell_vol", 10)):
            prev[r["eid"]] = ("vol", v)
            call = volume_call(st, int(C.get("bell_vol", 10)))
            if call:
                await async_call(hass, *call)
    if not prev:
        return
    if _RING["undo"]:
        _RING["undo"]()

    @callback
    def _restore(_now: Any) -> None:
        _RING["undo"] = None
        todo, _RING["prev"] = dict(_RING["prev"]), {}
        for eid, (art, val) in todo.items():
            st = hass.states.get(eid)
            if st is None or st.state in UNAV:
                continue
            if art == "play" and st.state == "paused":
                hass.async_create_task(async_call(hass, "media_player", "media_play", {"entity_id": eid}))
            elif art == "vol" and (call := volume_call(st, int(val))):
                hass.async_create_task(async_call(hass, *call))

    _RING["undo"] = async_call_later(hass, int(C.get("bell_s", 60)), _restore)


@callback
def apply_house_mode(hass: HomeAssistant, layout: dict, mode: str, old: str) -> None:
    """Hausmodus gewechselt: in den Modi aus pause_modes alle laufenden Player pausieren (Musik und Fernseher)."""
    C = cfg(layout)
    if C.get("enabled") is False or mode == old or mode not in (C.get("pause_modes") or []):
        return
    for r in players(hass, layout):
        st = hass.states.get(r["eid"])
        if is_playing(st) and feat(st, F_PAUSE):
            hass.async_create_task(async_call(hass, "media_player", "media_pause", {"entity_id": r["eid"]}))
        elif is_playing(st):
            hass.async_create_task(async_call(hass, "media_player", "media_stop", {"entity_id": r["eid"]}))


# ---------- Cover fürs Display ----------
_COVER: dict[str, tuple[str, bytes, str]] = {}  # eid → (Schlüssel, JPEG, Akzentfarbe)
_COVER_BUSY: dict[str, asyncio.Future] = {}     # eid → laufender Abruf (nicht doppelt laden)


def cover_key(st: State | None) -> str:
    """Ändert sich mit dem Bild (Titel bzw. Bild-Hash), leer = kein Bild."""
    if st is None or st.state in UNAV or not st.attributes.get("entity_picture"):
        return ""
    a = st.attributes
    return _norm(a.get("media_image_hash") or a.get("entity_picture_local") or a.get("entity_picture"))[-24:] or "x"


def accent(im: Any) -> str:
    """Akzentfarbe eines Covers als ``#rrggbb``: der kräftigste Farbton (12 Farbkreis-Abschnitte, gewichtet nach
    Sättigung × Helligkeit), aufgehellt, damit Knöpfe und Balken auf dunklem Grund lesbar bleiben; ``""`` = graues Bild."""
    small = im.resize((24, 24))
    bins: list[list[float]] = [[0.0, 0.0, 0.0, 0.0] for _ in range(12)]  # Gewicht, r, g, b
    total = 0.0
    for r, g, b in small.getdata():
        h, sat, val = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        w = sat * val if val > 0.2 and sat > 0.2 else 0.0
        total += 1
        if w:
            k = bins[int(h * 12) % 12]
            k[0] += w
            k[1] += r * w
            k[2] += g * w
            k[3] += b * w
    best = max(bins, key=lambda k: k[0])
    if not total or best[0] / total < 0.04:
        return ""
    h, sat, val = colorsys.rgb_to_hsv(best[1] / best[0] / 255, best[2] / best[0] / 255, best[3] / best[0] / 255)
    r, g, b = colorsys.hsv_to_rgb(h, min(0.75, max(0.4, sat)), max(0.85, val))
    return f"#{round(r * 255):02x}{round(g * 255):02x}{round(b * 255):02x}"


def _shrink(body: bytes) -> tuple[bytes, str]:
    from PIL import Image  # noqa: PLC0415 – nur für Displays gebraucht

    with Image.open(io.BytesIO(body)) as src:
        im = src.convert("RGB")
        w, h = im.size
        s = min(w, h)
        im = im.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s))
        im = im.resize((COVER_EDGE, COVER_EDGE), Image.Resampling.LANCZOS)
        out = io.BytesIO()
        # Grundlinien-JPEG: der Decoder der Firmware kann kein progressives JPEG
        im.save(out, "JPEG", quality=82, progressive=False, optimize=False)
        return out.getvalue(), accent(im)


def _player(hass: HomeAssistant, entity_id: str) -> Any:
    comp = hass.data.get("media_player")
    return comp.get_entity(entity_id) if comp is not None and hasattr(comp, "get_entity") else None


def cover_token(hass: HomeAssistant, entity_id: str) -> str:
    """Zugangsschlüssel des Players für die Cover-Adresse. Mediaplayer zeigen ihn nicht als Attribut (anders als
    Kameras), er steht nur an der Entität (wie bei /api/media_player_proxy); ``""`` = Player nicht geladen."""
    ent = _player(hass, entity_id)
    tok = getattr(ent, "access_token", None) if ent is not None else None
    return tok if isinstance(tok, str) else ""


def cover_cached(entity_id: str, key: str) -> tuple[str, bytes, str] | None:
    """Fertiges Cover (Schlüssel, JPEG, Akzentfarbe), wenn es zum Schlüssel passt."""
    hit = _COVER.get(entity_id)
    return hit if hit is not None and key and hit[0] == key else None


async def async_cover(hass: HomeAssistant, entity_id: str) -> tuple[str, bytes, str] | None:
    """Cover holen, verkleinern und die Akzentfarbe bestimmen (zwischengespeichert, je Player nur ein Abruf)."""
    st = hass.states.get(entity_id)
    key = cover_key(st)
    if not key:
        return None
    if (hit := cover_cached(entity_id, key)) is not None:
        return hit
    if (busy := _COVER_BUSY.get(entity_id)) is not None:
        return await asyncio.shield(busy)
    fut: asyncio.Future = hass.loop.create_future()
    _COVER_BUSY[entity_id] = fut
    hit = None
    try:
        ent = _player(hass, entity_id)
        if ent is not None:
            async with asyncio.timeout(10):
                body, _ctype = await ent.async_get_media_image()
            if body:
                jpg, farbe = await hass.async_add_executor_job(_shrink, body)
                _COVER[entity_id] = hit = (key, jpg, farbe)
                if len(_COVER) > 16:
                    _COVER.pop(next(iter(_COVER)))
    except Exception as err:  # noqa: BLE001 – Bild nicht lesbar: Display zeigt das Symbol
        _LOGGER.debug("Cover von %s nicht lesbar: %s", entity_id, err)
    finally:
        _COVER_BUSY.pop(entity_id, None)
        fut.set_result(hit)
    return hit


class CoverView(HomeAssistantView):
    """Cover eines Players als quadratisches JPEG (``COVER_EDGE``, Wanddisplay). Zugang wie /api/media_player_proxy:
    ?token= der Entität (``cover_token``)."""

    url = "/api/haus_visualisierung/cover/{entity_id}"
    name = "api:haus_visualisierung:cover"
    requires_auth = False

    async def get(self, request: web.Request, entity_id: str) -> web.StreamResponse:
        hass: HomeAssistant = request.app["hass"]
        st = hass.states.get(entity_id)
        token = request.query.get("token", "")
        if st is None or st.domain != "media_player" or not token or not hmac.compare_digest(token, cover_token(hass, entity_id) or "-"):
            return web.Response(status=401)
        if not cover_key(st):
            return web.Response(status=404)
        hit = await async_cover(hass, entity_id)
        if hit is None:
            return web.Response(status=404)
        return web.Response(body=hit[1], content_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})
