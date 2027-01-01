"""Durchsage: getippten Text vorlesen oder eine Sprachaufnahme auf den Lautsprechern der gewählten Räume abspielen.

- Ziele (``ziele``): Musik-Player aus ``musik.players`` je Raum, die Medien abspielen können. Nicht dabei sind Fernseher,
  Gruppen-Player von Music Assistant (ihre Lautsprecher stehen einzeln in den Räumen) und Echo-Geräte (spielen keine Adressen ab).
- Text: Sprachausgabe von Home Assistant (``durchsage.tts``, leer = Standard) als WAV; Aufnahme: WAV aus dem Browser
  (``DurchsageUploadView``, jeder angemeldete Benutzer). Davor kommt der Gong, so klingt es auf jedem Lautsprecher gleich.
- Die fertige Durchsage liegt nur kurz in einem eigenen temporären Ordner (``CLIP_TTL``). Lautsprecher bekommen sie über die
  Medienquelle ``media-source://haus_visualisierung/durchsage/<name>`` (``media_source.py``) mit signierter Adresse.
- Lautstärke: Music Assistant und Sonos setzen sie nur für die Durchsage (``extra``) und spielen danach selbst weiter; bei allen
  anderen wird sie gestellt und nach der Durchsage zurückgesetzt (``_RUECK``).
"""

from __future__ import annotations

import array
import asyncio
import io
import logging
import math
import re
import secrets
import shutil
import struct
import sys
import tempfile
import time
import wave
from functools import lru_cache
from http import HTTPStatus
from pathlib import Path
from typing import Any

from aiohttp import web

from homeassistant.components.http import KEY_HASS, HomeAssistantView
from homeassistant.core import CALLBACK_TYPE, HassJob, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later

from .const import DOMAIN
from .grundriss import read_body
from .musik import MA, UNAV, async_call, feat, music_players, volume_call, volume_pct

_LOGGER = logging.getLogger(__name__)

URL = f"/api/{DOMAIN}/durchsage"
RATE = 24000        # Hz, mono, 16 Bit (spielen alle gängigen Lautsprecher)
MAX_S = 60          # längste Aufnahme
MAX_TEXT = 300      # Zeichen
MAX_BYTES = RATE * 2 * (MAX_S + 2)
CLIP_TTL = 600      # s, danach wird die Datei gelöscht
ANTWORT_S = 3       # so lange auf Fehler der Lautsprecher warten, dann gilt die Durchsage als gestartet
F_PLAY_MEDIA = 512
ECHO = ("alexa_media", "alexa_devices")
NAME = re.compile(r"^[0-9a-f]{32}\.(wav|mp3)$")
MIME = {"wav": "audio/wav", "mp3": "audio/mpeg"}

_CLIPS: dict[str, tuple[Path, float, float]] = {}    # Name → (Datei, Ablauf, Dauer in s)
_RUECK: dict[str, tuple[int, float, CALLBACK_TYPE]] = {}  # Player → (Lautstärke vorher, Ende, Abbrechen)


def cfg(layout: dict) -> dict:
    return layout.get("durchsage") or {}


# ---------- Ziele ----------
def ziele(hass: HomeAssistant, layout: dict) -> list[dict]:
    """Räume mit Lautsprechern: [{id, name, eids, ok}]; Lautsprecher ohne Raum einzeln, ok = mindestens einer erreichbar."""
    ent_reg, areas = er.async_get(hass), ar.async_get(hass)
    out: dict[str, dict] = {}
    for r in music_players(hass, layout):
        st, ent = hass.states.get(r["eid"]), ent_reg.async_get(r["eid"])
        if st is None or r.get("grp") or (ent is not None and ent.platform in ECHO):
            continue
        da = st.state not in UNAV
        if da and not feat(st, F_PLAY_MEDIA):
            continue
        area = areas.async_get_area(r["area"]) if r["area"] else None
        z = out.setdefault(area.id if area else r["eid"], {"id": area.id if area else r["eid"], "name": area.name if area else r["name"], "eids": [], "ok": False})
        z["eids"].append(r["eid"])
        z["ok"] = z["ok"] or da
    return sorted(out.values(), key=lambda z: z["name"].lower())


def stimme(hass: HomeAssistant, layout: dict) -> str:
    """Sprachausgabe: die eingestellte, sonst der Standard von Home Assistant; leer = keine vorhanden."""
    eid = cfg(layout).get("tts") or ""
    if eid and hass.states.get(eid) is not None:
        return eid
    if "tts" not in hass.config.components:
        return ""
    from homeassistant.components import tts
    return tts.async_default_engine(hass) or ""


# ---------- Ton ----------
@lru_cache(maxsize=1)
def gong() -> bytes:
    """Zweiklang (e'' – c'') mit Ausklang, rund 1,3 s."""
    n = int(RATE * 1.3)
    buf = array.array("h", bytes(n * 2))
    for start, f in ((0.0, 659.25), (0.4, 523.25)):
        s0 = int(start * RATE)
        for i in range(s0, n):
            t = (i - s0) / RATE
            huelle = min(1.0, t / 0.008) * math.exp(-3.2 * t) * min(1.0, (n - i) / (0.05 * RATE))
            v = huelle * (math.sin(2 * math.pi * f * t) + 0.25 * math.sin(4 * math.pi * f * t))
            buf[i] = max(-32767, min(32767, buf[i] + int(v * 9500)))
    return _le(buf)


def _le(a: array.array) -> bytes:
    if sys.byteorder == "big":
        a.byteswap()
    return a.tobytes()


def pcm(data: bytes) -> bytes | None:
    """Töne einer WAV-Datei (mono, 16 Bit, RATE), None bei anderem Format. Die Längen im Kopf können fehlen (ffmpeg schreibt in eine Pipe)."""
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        return None
    pos, ok = 12, False
    while pos + 8 <= len(data):
        art, n = data[pos:pos + 4], struct.unpack("<I", data[pos + 4:pos + 8])[0]
        pos += 8
        if art == b"fmt ":
            if n < 16 or pos + 16 > len(data):
                return None
            form, kanaele, rate, _, _, bits = struct.unpack("<HHIIHH", data[pos:pos + 16])
            ok = form in (1, 0xFFFE) and kanaele == 1 and rate == RATE and bits == 16
        elif art == b"data":
            raw = data[pos:pos + n]
            return raw[:len(raw) // 2 * 2] if ok and len(raw) > 1 else None
        pos += n + (n & 1)
    return None


def wav(toene: bytes) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(toene)
    return out.getvalue()


def _mische(toene: bytes, mit_gong: bool) -> tuple[bytes, float]:
    """Fertige Durchsage (WAV) und Dauer; kurze Stille vorn und hinten, manche Lautsprecher verschlucken Anfang und Ende."""
    still = bytes(RATE // 5 * 2)
    alles = still + (gong() if mit_gong else b"") + toene + still
    return wav(alles), len(alles) / 2 / RATE


# ---------- Ablage ----------
@lru_cache(maxsize=1)
def _ordner() -> Path:
    # Reste eines früheren Laufs (Neustart innerhalb von CLIP_TTL) entfernen
    for alt in Path(tempfile.gettempdir()).glob("haus_durchsage_*"):
        try:
            if time.time() - alt.stat().st_mtime > 2 * CLIP_TTL:
                shutil.rmtree(alt, ignore_errors=True)
        except OSError:
            continue
    return Path(tempfile.mkdtemp(prefix="haus_durchsage_"))


def _schreibe(name: str, data: bytes) -> Path:
    path = _ordner() / name
    path.write_bytes(data)
    return path


async def async_ablegen(hass: HomeAssistant, data: bytes, ext: str, dauer: float) -> str:
    name = f"{secrets.token_hex(16)}.{ext}"
    path = await hass.async_add_executor_job(_schreibe, name, data)
    _CLIPS[name] = (path, time.monotonic() + CLIP_TTL, dauer)

    async def _weg(_now: Any) -> None:
        _CLIPS.pop(name, None)
        await hass.async_add_executor_job(lambda: path.unlink(missing_ok=True))

    async_call_later(hass, CLIP_TTL, HassJob(_weg, cancel_on_shutdown=True))
    return name


def datei(name: str) -> Path | None:
    c = _CLIPS.get(name) if NAME.match(name) else None
    return c[0] if c and c[1] > time.monotonic() else None


# ---------- Sprachausgabe ----------
def _sprache(hass: HomeAssistant, engine: str) -> str | None:
    """Sprache von Home Assistant in der Schreibweise der Sprachausgabe („de“ → „de-DE“); None = deren Standard."""
    from homeassistant.components.tts.helper import get_engine_instance
    inst = get_engine_instance(hass, engine)
    want = hass.config.language.split("-")[0].lower()
    alle = [str(x) for x in (getattr(inst, "supported_languages", None) or [])]
    std = str(getattr(inst, "default_language", "") or "")
    passt = [x for x in alle if re.split(r"[-_]", x)[0].lower() == want]
    if not passt or std in passt:
        return None
    return next((x for x in passt if x.lower() in (want, f"{want}-{want}", f"{want}_{want}")), passt[0])


async def async_vorlesen(hass: HomeAssistant, layout: dict, text: str) -> tuple[bytes, str]:
    """Text als Ton: (Inhalt, Endung). WAV, sonst (ffmpeg fehlt) das MP3 der Sprachausgabe ohne Gong."""
    from homeassistant.components import tts
    engine = stimme(hass, layout)
    if not engine:
        raise HomeAssistantError("Keine Sprachausgabe (TTS) in Home Assistant eingerichtet")
    sprache = _sprache(hass, engine)
    opts = {tts.ATTR_PREFERRED_FORMAT: "wav", tts.ATTR_PREFERRED_SAMPLE_RATE: RATE, tts.ATTR_PREFERRED_SAMPLE_CHANNELS: 1, tts.ATTR_PREFERRED_SAMPLE_BYTES: 2}
    try:
        _ext, data = await tts.async_get_media_source_audio(hass, tts.generate_media_source_id(hass, text, engine, sprache, opts))
        if (toene := pcm(data)) is not None:
            return toene, "wav"
        _LOGGER.debug("Durchsage: %s liefert kein passendes WAV", engine)
    except Exception as err:  # noqa: BLE001 – je nach Anbieter beliebige Fehler; gleich ohne Umwandlung noch einmal
        _LOGGER.debug("Durchsage: WAV von %s fehlgeschlagen: %s", engine, err)
    try:
        ext, data = await tts.async_get_media_source_audio(hass, tts.generate_media_source_id(hass, text, engine, sprache))
    except Exception as err:  # noqa: BLE001
        raise HomeAssistantError(f"Sprachausgabe fehlgeschlagen: {err}") from err
    if ext != "mp3" or not data:
        raise HomeAssistantError("Sprachausgabe lieferte keinen Ton")
    return data, "mp3"


# ---------- Abspielen ----------
@callback
def _zurueck(hass: HomeAssistant, eid: str, vorher: int, dauer: float) -> None:
    """Lautstärke nach der Durchsage zurücksetzen; eine weitere Durchsage verlängert und behält den ersten Wert."""
    alt = _RUECK.pop(eid, None)
    ende = time.monotonic() + dauer
    if alt:
        alt[2]()
        vorher, ende = alt[0], max(ende, alt[1])

    @callback
    def _jetzt(_now: Any) -> None:
        _RUECK.pop(eid, None)
        st = hass.states.get(eid)
        if st is not None and (call := volume_call(st, vorher)):
            hass.async_create_task(async_call(hass, *call))

    _RUECK[eid] = (vorher, ende, async_call_later(hass, max(0.1, ende - time.monotonic()), HassJob(_jetzt, cancel_on_shutdown=True)))


async def _spiele(hass: HomeAssistant, eid: str, clip: str, vol: int, dauer: float) -> None:
    ent, st = er.async_get(hass).async_get(eid), hass.states.get(eid)
    platform = ent.platform if ent is not None else ""
    data: dict[str, Any] = {"entity_id": eid, "media_content_type": "music", "media_content_id": f"media-source://{DOMAIN}/durchsage/{clip}", "announce": True}
    if platform == MA:
        data["extra"] = {"announce_volume": vol, "use_pre_announce": False}
    elif platform == "sonos":
        data["extra"] = {"volume": vol}
    elif (vorher := volume_pct(st)) >= 0 and (call := volume_call(st, vol)):
        _zurueck(hass, eid, vorher, dauer + 4)
        await hass.services.async_call(*call, blocking=True)
    await hass.services.async_call("media_player", "play_media", data, blocking=True)


async def async_durchsage(hass: HomeAssistant, layout: dict, eids: list[str], text: str = "", clip: str = "") -> dict:
    """Durchsage an die Player: {ok: Anzahl, fehler: [Namen]}. Fehler mit Erklärung als HomeAssistantError."""
    C = cfg(layout)
    if C.get("enabled") is False:
        raise HomeAssistantError("Die Durchsage ist ausgeschaltet")
    bekannt = {e for z in ziele(hass, layout) for e in z["eids"]}
    wahl = [e for e in dict.fromkeys(eids) if e in bekannt]
    if not wahl:
        raise HomeAssistantError("Kein Lautsprecher gewählt")
    if clip:
        path = datei(clip)
        if path is None:
            raise HomeAssistantError("Die Aufnahme ist abgelaufen, bitte noch einmal aufnehmen")
        toene, ext = pcm(await hass.async_add_executor_job(path.read_bytes)) or b"", "wav"
    elif text := " ".join(text.split())[:MAX_TEXT]:
        toene, ext = await async_vorlesen(hass, layout, text)
    else:
        raise HomeAssistantError("Kein Text")
    if ext == "wav":
        data, dauer = await hass.async_add_executor_job(_mische, toene, C.get("gong") is not False)
    else:
        dauer, data = len(text) / 12 + 2, toene
    name = await async_ablegen(hass, data, ext, dauer)

    def heisst(eid: str) -> str:
        st = hass.states.get(eid)
        return str(st.name) if st is not None else eid

    da = [e for e in wahl if (st := hass.states.get(e)) is not None and st.state not in UNAV]
    fehler = [heisst(e) for e in wahl if e not in da]
    tasks = {hass.async_create_background_task(_spiele(hass, e, name, int(C.get("vol", 40)), dauer), f"{DOMAIN} durchsage {e}"): e for e in da}
    for t, e in tasks.items():
        t.add_done_callback(lambda t, e=e: _melden(t, e))
    if tasks:
        fertig, _ = await asyncio.wait(tasks, timeout=ANTWORT_S)
        fehler += [heisst(tasks[t]) for t in fertig if not t.cancelled() and t.exception() is not None]
    return {"ok": len(wahl) - len(fehler), "fehler": fehler}


@callback
def _melden(t: asyncio.Task, eid: str) -> None:
    if not t.cancelled() and (err := t.exception()) is not None:
        _LOGGER.warning("Durchsage auf %s fehlgeschlagen: %s", eid, err)


# ---------- HTTP ----------
class DurchsageView(HomeAssistantView):
    """Fertige Durchsage ausliefern (Lautsprecher über die signierte Adresse)."""

    url = URL + "/{name}"
    name = f"api:{DOMAIN}:durchsage"
    requires_auth = True

    async def get(self, request: web.Request, name: str) -> web.StreamResponse:
        path = datei(name)
        if path is None:
            return web.Response(status=HTTPStatus.NOT_FOUND)
        return web.FileResponse(path, headers={"Cache-Control": "no-store", "Content-Type": MIME[path.suffix[1:]], "X-Content-Type-Options": "nosniff"})

    head = get


class DurchsageUploadView(HomeAssistantView):
    """Sprachaufnahme hochladen: Inhalt = WAV (mono, 16 Bit, RATE), Antwort {clip}."""

    url = URL
    name = f"api:{DOMAIN}:durchsage_upload"
    requires_auth = True

    async def post(self, request: web.Request) -> web.Response:
        hass = request.app[KEY_HASS]
        if cfg(hass.data[DOMAIN]["store"].data).get("enabled") is False:
            return self.json_message("Die Durchsage ist ausgeschaltet", HTTPStatus.FORBIDDEN)
        data = await read_body(request, MAX_BYTES)
        if data is None:
            return self.json_message(f"Aufnahme zu lang (höchstens {MAX_S} s)", HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        toene = pcm(data)
        if toene is None:
            return self.json_message("Unbekanntes Tonformat", HTTPStatus.BAD_REQUEST)
        return self.json({"clip": await async_ablegen(hass, wav(toene), "wav", len(toene) / 2 / RATE)})
