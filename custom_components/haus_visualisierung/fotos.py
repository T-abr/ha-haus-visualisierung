"""Fotos für den Bildschirmschoner aus einem geteilten iCloud-Album („Öffentliche Website“).

Apple Fotos ist aus dem Browser nicht erreichbar. Ein geteiltes Album mit öffentlichem Link schon: Die Integration
liest es einmal je Nacht (3 Uhr) über dieselbe Schnittstelle wie die Album-Webseite, legt die Bilder unter
/config/haus_visualisierung/fotos ab und gibt sie über eine signierte Adresse ans Panel (FotoView). Videos werden
übersprungen. Zwei Link-Formate:

- neu (``https://photos.icloud.com/shared/album/<Schlüssel>``, geteilte Sammlungen): CloudKit. ``records/resolve``
  liefert Zone, Partition und einen anonymen Zugangs-Token, ``records/query`` die Fotos samt Download-Adressen.
- alt (``https://www.icloud.com/sharedalbum/#<Token>``): sharedstreams, ``webstream`` liefert die Fotos,
  ``webasseturls`` die Download-Adressen.

Link: Einstellungen → Geräte & Displays → Bildschirmschoner → „Fotos aus iCloud-Album“ (``wallpanel.photos``).

Abgelegt wird höchstens MAX_EDGE (1920 px, Full HD) an der langen Kante: geladen wird die kleinste Variante ab dieser
Größe, größere verkleinert Pillow (spart Speicher im Browser, wichtig für den Echo Show mit 2 GB). Aufnahmeort: aus
den GPS-Daten im Bild (EXIF) bzw. dem Feld ``locationEnc`` (CloudKit), als Ortsname über OpenStreetMap Nominatim
(einmal je Ort, zwischengespeichert, höchstens 1 Anfrage/s; Entscheidung Tobias 02.12.2026).
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import io
import json
import logging
import plistlib
import re
import time
from collections.abc import Callable
from datetime import timedelta
from http import HTTPStatus
from pathlib import Path
from typing import Any

import aiohttp
from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_call_later, async_track_time_change
from homeassistant.helpers.http import KEY_HASS
from homeassistant.helpers.storage import Store

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

STORAGE_KEY = f"{DOMAIN}_fotos"
IMG_URL = f"/api/{DOMAIN}/foto"
NAME_RE = re.compile(r"^[A-Za-z0-9-]{1,80}\.jpg$")
TOKEN_RE = re.compile(r"^[A-Za-z0-9]{6,40}$")
CK_KEY_RE = re.compile(r"/shared/album/([A-Za-z0-9_-]{10,80})")
CK_PREFIX = "ck:"   # Kennung für Schlüssel im neuen Format (CloudKit)
BASE62 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"

REFRESH_HOUR = 3               # Album einmal je Nacht um diese Uhrzeit neu lesen (Entscheidung Tobias 17.12.2026)
REFRESH = timedelta(hours=24)  # älterer Stand gilt beim Start als veraltet
MAX_PHOTOS = 300               # neueste Fotos behalten
MAX_EDGE = 1920                # abgelegte Fotos höchstens so groß (lange Kante), größere werden verkleinert
PHOTO_V = 2                    # Stand der Ablage; ältere Stände (bis 2600 px, ohne Ort) werden einmal neu geladen
JPEG_Q = 85
GEO_URL = "https://nominatim.openstreetmap.org/reverse"
GEO_UA = "HausVisualisierung (Home-Assistant-Integration)"
GEO_GAP = 1.1                  # Sekunden zwischen zwei Anfragen (Nutzungsregeln von Nominatim: höchstens 1/s)
GEO_MAX = 60                   # höchstens so viele neue Orte je Abruf (Rest beim nächsten Mal)
MAX_BYTES = 25_000_000
URL_BATCH = 25                 # Fotos je webasseturls-Anfrage
CK_PAGE = 200                  # Datensätze je CloudKit-Abfrage (Foto = Asset + Master)
CK_PAGES = 20                  # höchstens so viele Seiten lesen
CK_BASE = "https://ckdatabasews.icloud.com"
CK_PATH = "/database/1/com.apple.photos.cloud/production"
CK_HEADERS = {"Origin": "https://photos.icloud.com", "Referer": "https://photos.icloud.com/",
              "Content-Type": "text/plain"}
CK_QUERY = "CPLAssetAndMasterByAssetDateWithoutHiddenOrDeleted"
CK_RES = ("resJPEGFull", "resJPEGMed", "resJPEGThumb", "resOriginal")   # Bildvarianten in CloudKit-Datensätzen
CK_KEYS = [f"{r}{k}" for r in CK_RES for k in ("Res", "Width", "Height", "FileType")] + [
    "itemType", "assetDate", "addedDate", "masterRef", "captionEnc", "titleEnc", "isHidden", "locationEnc"]
TIMEOUT = aiohttp.ClientTimeout(total=60)


def album_token(link: str) -> str | None:
    """Token aus dem Album-Link oder der Token selbst.

    Neues Format https://photos.icloud.com/shared/album/<Schlüssel> → ``ck:<Schlüssel>``;
    altes Format https://www.icloud.com/sharedalbum/#B0… → ``B0…``.
    """
    s = (link or "").strip()
    m = CK_KEY_RE.search(s.split("?", 1)[0].split("#", 1)[0])
    if m:
        return CK_PREFIX + m.group(1)
    if "#" in s:
        s = s.split("#", 1)[1]
    s = s.split(";", 1)[0].strip("/ ")
    return s if TOKEN_RE.match(s) else None


def album_host(token: str) -> str:
    """Server des Albums: Partition steckt im Token (A + 1 Zeichen, sonst 2 Zeichen Base62)."""
    if token[0] == "A":
        part = BASE62.index(token[1])
    else:
        part = BASE62.index(token[1]) * 62 + BASE62.index(token[2])
    return f"p{part:02d}-sharedstreams.icloud.com"


def _best(opts: list[tuple]) -> tuple:
    """Kleinste Variante, die mindestens MAX_EDGE groß ist (wird dann verkleinert), sonst die größte."""
    big = [o for o in opts if max(o[0], o[1]) >= MAX_EDGE]
    return min(big, key=lambda o: o[0] * o[1]) if big else max(opts, key=lambda o: o[0] * o[1])


def pick_derivative(derivs: dict) -> dict | None:
    """Bildvariante fürs Verkleinern auf MAX_EDGE (siehe _best)."""
    opts = []
    for d in (derivs or {}).values():
        try:
            w, h = int(d.get("width") or 0), int(d.get("height") or 0)
        except (TypeError, ValueError):
            continue
        if w > 0 and h > 0 and d.get("checksum"):
            opts.append((w, h, d))
    if not opts:
        return None
    w, h, d = _best(opts)
    return {"w": w, "h": h, "checksum": str(d["checksum"])}


def parse_stream(data: dict) -> list[dict]:
    """Fotos aus der webstream-Antwort, neueste zuerst, Videos weggelassen."""
    out = []
    for p in data.get("photos") or []:
        if not isinstance(p, dict) or p.get("mediaAssetType") == "video":
            continue
        guid = re.sub(r"[^A-Za-z0-9-]", "", str(p.get("photoGuid") or ""))[:80]
        der = pick_derivative(p.get("derivatives") or {})
        if not guid or not der:
            continue
        out.append({"id": guid, **der, "caption": str(p.get("caption") or "")[:200],
                    "date": str(p.get("dateCreated") or p.get("batchDateCreated") or "")[:40]})
    out.sort(key=lambda p: p["date"], reverse=True)
    return out[:MAX_PHOTOS]


def asset_urls(data: dict) -> dict[str, str]:
    """checksum → Download-Adresse aus der webasseturls-Antwort."""
    locs = data.get("locations") or {}
    res = {}
    for chk, it in (data.get("items") or {}).items():
        loc, path = it.get("url_location"), it.get("url_path")
        if not loc or not path:
            continue
        info = locs.get(loc) or {}
        host = (info.get("hosts") or [loc])[0]
        res[chk] = f"{info.get('scheme') or 'https'}://{host}{path}"
    return res


def _ck_val(fields: dict, key: str) -> Any:
    v = fields.get(key)
    return v.get("value") if isinstance(v, dict) else None


def _ck_text(fields: dict, key: str) -> str:
    """Text aus einem *Enc-Feld (in geteilten Alben Base64-Text, bei Struktur-Daten eine bplist → leer)."""
    raw = _ck_val(fields, key)
    if not isinstance(raw, str) or not raw:
        return ""
    try:
        b = base64.b64decode(raw, validate=True)
    except ValueError:
        return ""
    if b.startswith(b"bplist"):
        return ""
    try:
        return b.decode("utf-8").strip()
    except UnicodeDecodeError:
        return ""


def ck_variants(fields: dict) -> list[tuple[int, int, str, str]]:
    """JPEG-Varianten eines Datensatzes als (Breite, Höhe, checksum, Adresse)."""
    out = []
    for r in CK_RES:
        res = _ck_val(fields, f"{r}Res")
        if not isinstance(res, dict) or not res.get("downloadURL"):
            continue
        ftype = str(_ck_val(fields, f"{r}FileType") or ("public.jpeg" if r != "resOriginal" else ""))
        if ftype != "public.jpeg":
            continue   # HEIC/PNG-Originale zeigen nicht alle Browser an
        try:
            w, h = int(_ck_val(fields, f"{r}Width") or 0), int(_ck_val(fields, f"{r}Height") or 0)
        except (TypeError, ValueError):
            continue
        if w > 0 and h > 0:
            url = str(res["downloadURL"]).replace("${f}", "foto.jpg")
            out.append((w, h, str(res.get("fileChecksum") or url), url))
    return out


def _is_video(fields: dict) -> bool:
    t = str(_ck_val(fields, "itemType") or "").lower()
    return any(x in t for x in ("movie", "mpeg", "video", "avi")) or bool(_ck_val(fields, "resVidMedRes"))


def parse_ck(records: list[dict]) -> list[dict]:
    """Fotos aus CloudKit-Datensätzen (CPLAsset + CPLMaster), neueste zuerst, Videos weggelassen.

    Bearbeitete Fotos tragen ihre Varianten am Asset, sonst gilt der Master.
    """
    masters = {r.get("recordName"): r.get("fields") or {} for r in records if r.get("recordType") == "CPLMaster"}
    out = []
    for r in records:
        if r.get("recordType") != "CPLAsset" or r.get("deleted"):
            continue
        f = r.get("fields") or {}
        ref = _ck_val(f, "masterRef")
        m = masters.get(ref.get("recordName")) if isinstance(ref, dict) else None
        if m is None or _is_video(m) or _ck_val(f, "isHidden"):
            continue
        opts = ck_variants(f) or ck_variants(m)
        if not opts:
            continue
        w, h, chk, url = _best(opts)
        name = str(r.get("recordName") or "")
        ts = _ck_val(f, "assetDate") or _ck_val(f, "addedDate")
        date = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts / 1000)) if isinstance(ts, (int, float)) else ""
        item = {"id": hashlib.sha1(name.encode()).hexdigest()[:24], "w": w, "h": h, "checksum": chk,
                "url": url, "caption": (_ck_text(f, "captionEnc") or _ck_text(f, "titleEnc"))[:200], "date": date}
        if loc := ck_location(f) or ck_location(m):
            item["lat"], item["lon"] = loc
        out.append(item)
    out.sort(key=lambda p: p["date"], reverse=True)
    return out[:MAX_PHOTOS]


def _latlon(lat: Any, lon: Any) -> tuple[float, float] | None:
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180) or (lat == 0 and lon == 0):
        return None
    return round(lat, 4), round(lon, 4)


def _find_latlon(obj: Any, depth: int = 0) -> tuple[float, float] | None:
    """Breite/Länge in einer entpackten Struktur suchen (Schlüssel lat/latitude und lon/lng/longitude)."""
    if depth > 4:
        return None
    if isinstance(obj, dict):
        low = {str(k).lower(): v for k, v in obj.items()}
        lat = next((low[k] for k in ("lat", "latitude") if k in low), None)
        lon = next((low[k] for k in ("lon", "lng", "long", "longitude") if k in low), None)
        if lat is not None and lon is not None and (res := _latlon(lat, lon)):
            return res
        obj = list(obj.values())
    if isinstance(obj, (list, tuple)):
        for v in obj:
            if res := _find_latlon(v, depth + 1):
                return res
    return None


def ck_location(fields: dict) -> tuple[float, float] | None:
    """Aufnahmeort aus ``locationEnc`` (in geteilten Sammlungen Base64 einer bplist), sonst None."""
    raw = _ck_val(fields, "locationEnc")
    if not isinstance(raw, str) or not raw:
        return None
    try:
        data = plistlib.loads(base64.b64decode(raw, validate=True))
    except (ValueError, plistlib.InvalidFileException):
        return None
    return _find_latlon(data)


def _gps_deg(v: Any) -> float | None:
    try:
        d, m, sec = (float(x) for x in v)
    except (TypeError, ValueError):
        return None
    return d + m / 60 + sec / 3600


def shrink(body: bytes) -> tuple[bytes, int, int, tuple[float, float] | None]:
    """Foto auf höchstens MAX_EDGE verkleinern (Ausrichtung aus EXIF angewandt), dazu GPS-Ort aus EXIF.

    Liefert (JPEG, Breite, Höhe, (Breite°, Länge°) oder None). Nicht lesbare Bilder bleiben unverändert (Größe 0, 0).
    """
    from PIL import Image, ImageOps, UnidentifiedImageError  # pylint: disable=import-outside-toplevel

    try:
        with Image.open(io.BytesIO(body)) as src:
            exif = src.getexif()
            loc = None
            gps = exif.get_ifd(0x8825) if exif else {}
            if gps and (lat := _gps_deg(gps.get(2))) is not None and (lon := _gps_deg(gps.get(4))) is not None:
                loc = _latlon(-lat if gps.get(1) == "S" else lat, -lon if gps.get(3) == "W" else lon)
            turn = exif.get(0x0112, 1) not in (None, 1) if exif else False
            if max(src.size) <= MAX_EDGE and not turn and src.format == "JPEG":
                return body, src.size[0], src.size[1], loc
            icc = src.info.get("icc_profile")
            im = ImageOps.exif_transpose(src)
            im.thumbnail((MAX_EDGE, MAX_EDGE), Image.Resampling.LANCZOS)
            if im.mode not in ("RGB", "L"):
                im = im.convert("RGB")
            out = io.BytesIO()
            im.save(out, "JPEG", quality=JPEG_Q, optimize=True, progressive=True, **({"icc_profile": icc} if icc else {}))
            return out.getvalue(), im.size[0], im.size[1], loc
    except (UnidentifiedImageError, OSError, ValueError) as err:
        _LOGGER.debug("Fotos: Bild nicht verkleinert: %s", err)
        return body, 0, 0, None


def place_name(data: dict, home_country: str | None) -> str:
    """Ortsname aus der Nominatim-Antwort: Stadt/Ort, im Ausland mit Land."""
    a = data.get("address") if isinstance(data, dict) else None
    if not isinstance(a, dict):
        return ""
    city = next((a[k] for k in ("city", "town", "village", "hamlet", "municipality", "suburb", "county", "state")
                 if a.get(k)), "")
    country = a.get("country") or ""
    same = home_country and str(a.get("country_code") or "").lower() == home_country.lower()
    return ", ".join(x for x in (str(city), "" if same else str(country)) if x)[:80]


def _stale(old: dict | None, new: dict) -> bool:
    """Neu laden, wenn unbekannt, geändert oder von einer älteren Ablage gespeichert (abgeschnitten, ohne ``full``,
    noch nicht verkleinert bzw. ohne Ort: PHOTO_V)."""
    return not old or old.get("checksum") != new["checksum"] or not old.get("full") or old.get("v") != PHOTO_V


async def _read_all(r: aiohttp.ClientResponse) -> bytes:
    """Ganze Antwort lesen, höchstens MAX_BYTES + 1 Byte.

    ``r.content.read(n)`` liefert nur, was gerade im Puffer liegt (oft der erste Block), nicht n Byte;
    damit wurden größere Bilder abgeschnitten gespeichert.
    """
    buf = bytearray()
    async for chunk in r.content.iter_chunked(1 << 16):
        buf.extend(chunk)
        if len(buf) > MAX_BYTES:
            break
    return bytes(buf)


class PhotoAlbum:
    """Hält die Fotos des geteilten Albums lokal vor."""

    def __init__(self, hass: HomeAssistant, layout: Callable[[], dict]) -> None:
        self.hass = hass
        self._layout = layout
        self._store: Store = Store(hass, 1, STORAGE_KEY)
        self.dir = Path(hass.config.path(DOMAIN, "fotos"))
        self.token: str | None = None
        self.photos: list[dict[str, Any]] = []
        self.updated: float = 0
        self.error: str = ""
        self.places: dict[str, str] = {}   # „Breite,Länge“ (2 Stellen, ~1 km) → Ortsname
        self._unsubs: list[Callable[[], None]] = []
        self._task: asyncio.Task | None = None

    def link_token(self) -> str | None:
        return album_token((self._layout().get("wallpanel") or {}).get("photos") or "")

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.token = data.get("token")
        self.photos = [p for p in data.get("photos") or [] if isinstance(p, dict) and p.get("file")]
        self.updated = float(data.get("updated") or 0)
        self.error = str(data.get("error") or "")
        self.places = {str(k): str(v) for k, v in (data.get("places") or {}).items()} if isinstance(data.get("places"), dict) else {}

    @callback
    def async_start(self, store) -> None:
        self._unsubs.append(async_track_time_change(self.hass, self._tick, hour=REFRESH_HOUR, minute=0, second=0))
        self._unsubs.append(store.async_add_listener(self._on_layout))
        # Nach dem Start nicht sofort ins Netz, sondern kurz warten; nur wenn der Stand alt ist oder der Link neu
        stale = time.time() - self.updated > REFRESH.total_seconds()
        if self.link_token() != self.token or (self.token and stale):
            self._unsubs.append(async_call_later(self.hass, 30, self._tick))

    @callback
    def _tick(self, _now: Any) -> None:
        # Eigene Callback-Methode statt Lambda: HA führt Nicht-Callbacks im Executor aus, außerhalb der Event-Schleife
        self.async_refresh()

    @callback
    def async_stop(self) -> None:
        for u in self._unsubs:
            u()
        self._unsubs.clear()
        if self._task and not self._task.done():
            self._task.cancel()

    @callback
    def _on_layout(self, _data: dict) -> None:
        if self.link_token() != self.token:
            self.async_refresh()

    @callback
    def async_refresh(self) -> asyncio.Task:
        """Album neu lesen (läuft höchstens einmal gleichzeitig)."""
        if not self._task or self._task.done():
            self._task = self.hass.async_create_background_task(self._refresh(), f"{DOMAIN} fotos")
        return self._task

    def _save(self) -> None:
        self._store.async_delay_save(lambda: {"token": self.token, "photos": self.photos, "updated": self.updated,
                                              "error": self.error, "places": self.places}, 1)

    async def _refresh(self) -> None:
        token = self.link_token()
        if not token:
            link = str((self._layout().get("wallpanel") or {}).get("photos") or "").strip()
            # Link eingetragen, aber nicht als Album-Link erkannt: sagen, statt still nichts zu tun
            error = "Link nicht erkannt – erwartet wird https://photos.icloud.com/shared/album/…" if link else ""
            if self.token or self.photos or self.error != error:
                self.token, self.photos, self.error = None, [], error
                await self.hass.async_add_executor_job(self._clean, set())
                if link:
                    self.updated = time.time()
                self._save()
            return
        try:
            await self._sync(token)
            self.error = ""
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, KeyError, TypeError, AttributeError) as err:
            self.error = f"Album nicht lesbar: {err}"[:200]
            _LOGGER.warning("Fotos: %s", self.error)
        self.updated = time.time()
        self._save()

    async def _post(self, session: aiohttp.ClientSession, host: str, token: str, path: str, body: dict) -> tuple[str, dict]:
        """POST an den Album-Server; folgt einmal der Umleitung auf die richtige Partition (Status 330)."""
        for _ in range(2):
            async with session.post(f"https://{host}/{token}/sharedstreams/{path}", json=body, timeout=TIMEOUT) as r:
                data = await r.json(content_type=None)
                if r.status == 330 and isinstance(data, dict) and data.get("X-Apple-MMe-Host"):
                    host = str(data["X-Apple-MMe-Host"])
                    continue
                if r.status == 404:
                    raise ValueError("Album nicht gefunden – ist „Öffentliche Website“ eingeschaltet?")
                r.raise_for_status()
                return host, data if isinstance(data, dict) else {}
        raise ValueError("zu viele Umleitungen")

    async def _ck_post(self, session: aiohttp.ClientSession, url: str, body: dict, params: dict) -> dict:
        """POST an CloudKit; Fehler mit verständlicher Meldung."""
        async with session.post(url, params={"remapEnums": "true", **params}, data=json.dumps(body),
                                headers=CK_HEADERS, timeout=TIMEOUT) as r:
            data = await r.json(content_type=None)
            if r.status in (401, 403, 404) or (isinstance(data, dict) and data.get("serverErrorCode")):
                code = data.get("serverErrorCode") if isinstance(data, dict) else None
                raise ValueError(f"Album nicht freigegeben ({code or r.status}) – ist „Öffentliche Website“ eingeschaltet?")
            r.raise_for_status()
            return data if isinstance(data, dict) else {}

    async def _ck_list(self, session: aiohttp.ClientSession, key: str) -> list[dict]:
        """Fotos eines Albums im neuen Format (CloudKit, geteilte Sammlung)."""
        res = await self._ck_post(session, f"{CK_BASE}{CK_PATH}/public/records/resolve",
                                  {"shortGUIDs": [{"value": key, "shouldFetchRootRecord": True}]},
                                  {"sharing_url_key": key})
        info = (res.get("results") or [{}])[0]
        access = info.get("anonymousPublicAccess") or {}
        zone, tok = info.get("zoneID"), access.get("token")
        if not zone or not tok:
            raise ValueError("Album nicht freigegeben – ist „Öffentliche Website“ eingeschaltet?")
        part = str(access.get("databasePartition") or CK_BASE).rstrip("/").removesuffix(":443")
        if not re.fullmatch(r"https://[A-Za-z0-9.-]+\.icloud\.com", part):
            part = CK_BASE
        url = f"{part}{CK_PATH}/shared/records/query"
        params = {"sharing_url_key": key, "publicAccessAuthToken": tok}
        query = {"recordType": CK_QUERY, "filterBy": [
            {"fieldName": "startRank", "fieldValue": {"type": "INT64", "value": 0}, "comparator": "EQUALS"},
            {"fieldName": "direction", "fieldValue": {"type": "STRING", "value": "ASCENDING"}, "comparator": "EQUALS"}]}
        records: list[dict] = []
        marker = None
        for _ in range(CK_PAGES):
            body = {"zoneID": zone, "resultsLimit": CK_PAGE, "query": query, "desiredKeys": CK_KEYS}
            if marker:
                body["continuationMarker"] = marker
            data = await self._ck_post(session, url, body, params)
            records.extend(r for r in data.get("records") or [] if isinstance(r, dict))
            marker = data.get("continuationMarker")
            if not marker:
                break
        return parse_ck(records)

    async def _sync(self, token: str) -> None:
        session = async_get_clientsession(self.hass)
        have = {p["id"]: p for p in self.photos} if token == self.token else {}
        urls: dict[str, str] = {}
        if token.startswith(CK_PREFIX):
            wanted = await self._ck_list(session, token[len(CK_PREFIX):])
            urls = {p["checksum"]: p.pop("url") for p in wanted}
            new = [p for p in wanted if _stale(have.get(p["id"]), p)]
        else:
            host, stream = await self._post(session, album_host(token), token, "webstream", {"streamCtag": None})
            wanted = parse_stream(stream)
            new = [p for p in wanted if _stale(have.get(p["id"]), p)]
            for i in range(0, len(new), URL_BATCH):
                _host, data = await self._post(session, host, token, "webasseturls",
                                               {"photoGuids": [p["id"] for p in new[i:i + URL_BATCH]]})
                urls.update(asset_urls(data))
        await self.hass.async_add_executor_job(self.dir.mkdir, 0o755, True, True)
        got: dict[str, dict] = {}
        for p in new:
            url = urls.get(p["checksum"])
            if not url:
                continue
            try:
                async with session.get(url, timeout=TIMEOUT) as r:
                    r.raise_for_status()
                    body = await _read_all(r)
            except (aiohttp.ClientError, asyncio.TimeoutError) as err:
                _LOGGER.debug("Fotos: %s nicht geladen: %s", p["id"], err)
                continue
            if len(body) > MAX_BYTES:
                continue
            body, w, h, loc = await self.hass.async_add_executor_job(shrink, body)
            name = f"{p['id']}.jpg"
            await self.hass.async_add_executor_job((self.dir / name).write_bytes, body)
            item = {**p, "file": name, "full": True, "v": PHOTO_V}
            if w and h:
                item["w"], item["h"] = w, h
            if loc and "lat" not in item:
                item["lat"], item["lon"] = loc
            got[p["id"]] = item
        self.token = token
        self.photos = [got.get(p["id"]) or {**have[p["id"]], "caption": p["caption"]}
                       for p in wanted if p["id"] in got or p["id"] in have]
        await self.hass.async_add_executor_job(self._clean, {p["file"] for p in self.photos})
        await self._places(session)
        _LOGGER.debug("Fotos: %d im Album, %d neu geladen", len(self.photos), len(got))

    async def _places(self, session: aiohttp.ClientSession) -> None:
        """Ortsnamen zu den Koordinaten nachtragen (zwischengespeichert je ~1 km, höchstens GEO_MAX neue je Abruf)."""
        asked, used = 0, set()
        for p in self.photos:
            if "lat" not in p:
                continue
            key = f"{p['lat']:.2f},{p['lon']:.2f}"
            used.add(key)
            if key not in self.places and asked < GEO_MAX:
                if asked:
                    await asyncio.sleep(GEO_GAP)
                asked += 1
                try:
                    async with session.get(GEO_URL, timeout=TIMEOUT, headers={"User-Agent": GEO_UA}, params={
                            "format": "jsonv2", "lat": f"{p['lat']:.4f}", "lon": f"{p['lon']:.4f}", "zoom": "10",
                            "accept-language": "de"}) as r:
                        r.raise_for_status()
                        self.places[key] = place_name(await r.json(content_type=None), self.hass.config.country)
                except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
                    _LOGGER.debug("Fotos: Ort zu %s nicht gefunden: %s", key, err)
                    continue
            if self.places.get(key):
                p["place"] = self.places[key]
        # nur Orte der vorhandenen Fotos behalten
        self.places = {k: v for k, v in self.places.items() if k in used}

    def _clean(self, keep: set[str]) -> None:
        if not self.dir.is_dir():
            return
        for f in self.dir.iterdir():
            if f.is_file() and f.name not in keep:
                try:
                    f.unlink()
                except OSError as err:
                    _LOGGER.debug("Fotos: %s nicht löschbar: %s", f.name, err)

    def status(self) -> dict:
        return {"count": len(self.photos), "updated": self.updated, "error": self.error,
                "busy": bool(self._task and not self._task.done())}

    def image_path(self, name: str) -> Path | None:
        if not NAME_RE.match(name):
            return None
        p = self.dir / name
        return p if p.is_file() else None


class FotoView(HomeAssistantView):
    """Foto aus dem Album ausliefern (nur angemeldet bzw. mit signierter Adresse)."""

    url = IMG_URL + "/{name}"
    name = f"api:{DOMAIN}:foto"
    requires_auth = True

    async def get(self, request: web.Request, name: str) -> web.StreamResponse:
        hass = request.app[KEY_HASS]
        album: PhotoAlbum | None = hass.data.get(DOMAIN, {}).get("fotos")
        path = await hass.async_add_executor_job(album.image_path, name) if album else None
        if path is None:
            return web.Response(status=HTTPStatus.NOT_FOUND)
        return web.FileResponse(path, headers={"Cache-Control": "private, max-age=604800"})
