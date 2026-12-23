"""Firmware der Wanddisplays aus den GitHub-Releases von ha-haus-display (statt mitgeliefert).

Zwei Firmwares im selben Repository, je mit eigenem Zwischenspeicher (``ART``): das Haus Display (Tags ``vX.Y.Z``)
und das NSPanel als Alarm-Panel (Tags ``nspanel-vX.Y.Z``, Workflow „NSPanel bauen“). Die Tags trennen sie; ältere
Integrationen übersehen die NSPanel-Releases, weil ihr Tag nicht mit einer Zahl beginnt.

Ablauf: kurz nach dem Start und dann alle ``CHECK`` (und per Knopf „Nach Firmware suchen“ in Einstellungen → Displays)
die Releases abfragen, ohne Token (das Repository ist öffentlich). Automatisch nur, wenn es ein Display oder ein
Haus-Display-Gerät gibt; der Knopf und der Einrichtungsassistent ohne Firmware fragen immer.

Genommen wird das neueste Release, dessen ``firmware.json`` zum Protokoll der Integration passt (``PROTOCOL`` in
display.py). Ist es neuer als die zwischengespeicherte Firmware, werden alle Dateien geladen und geprüft: Version
(Tag, ``firmware.json``, ``manifest.json``), Größe und SHA-256 aus ``firmware.json`` (dazu der Digest, den GitHub je
Datei angibt). Erst dann wird der Zwischenspeicher ``<config>/haus_visualisierung/firmware/`` ausgetauscht. Ohne
Internet oder bei einem Fehler bleibt die zuletzt geladene Firmware.

Ausgeliefert wird sie ohne Anmeldung unter ``/haus_visualisierung_firmware/<version>/<datei>``: ESP Web Tools lädt im
Browser Manifest und Abbild, das Gerät beim Update über das Netz die OTA-Datei (``display_setup.async_install``).
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import re
import shutil
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta
from http import HTTPStatus
from pathlib import Path
from typing import Any

from aiohttp import ClientError, ClientTimeout, web
from homeassistant.components.http import KEY_HASS, HomeAssistantView
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_call_later, async_track_time_interval

from .const import DOMAIN, VERSION
from .display import PROTOCOL

_LOGGER = logging.getLogger(__name__)

REPO = "T-abr/ha-haus-display"
RELEASE_PAGE = f"https://github.com/{REPO}/releases"
RELEASES_URL = f"https://api.github.com/repos/{REPO}/releases?per_page=50"
URL = "/haus_visualisierung_firmware"
META = "firmware.json"


@dataclass(frozen=True)
class Art:
    """Eine Firmware des Repositorys: Tag-Präfix, Dateien, Zwischenspeicher, Adresse, Schlüssel in hass.data."""

    key: str          # "display" | "nspanel"
    name: str         # für Meldungen
    tag: str          # Präfix vor der Version im Tag
    stem: str         # Dateiname ohne .factory.bin/.ota.bin
    ordner: str       # Zwischenspeicher unter <config>/haus_visualisierung/
    url: str          # Auslieferung /…/<version>/<datei>
    data: str         # hass.data[DOMAIN][data] = Version, [data + "_md5"] = MD5 der OTA-Datei

    @property
    def files(self) -> tuple[str, ...]:
        return ("manifest.json", f"{self.stem}.factory.bin", f"{self.stem}.ota.bin")

    @property
    def ota(self) -> str:
        return f"{self.stem}.ota.bin"

    def version(self, tag: Any) -> tuple[int, ...]:
        """Version aus dem Tag dieser Firmware, () bei einem Tag der anderen."""
        t = str(tag or "").strip()
        if self.tag:
            if not t.startswith(self.tag):
                return ()
            t = t[len(self.tag):]
        m = TAG_RE.fullmatch(t)
        return tuple(int(x) for x in m.groups()) if m else ()


TAG_RE = re.compile(r"v?(\d+)\.(\d+)\.(\d+)")
DISPLAY = Art("display", "Display-Firmware", "", "haus-display", "firmware", URL, "firmware")
NSPANEL = Art("nspanel", "NSPanel-Firmware", "nspanel-", "haus-nspanel", "firmware-nspanel", URL + "_nspanel", "firmware_nspanel")
ART = {a.key: a for a in (DISPLAY, NSPANEL)}
FILES = DISPLAY.files  # Haus Display (Tests, ältere Aufrufer)
OTA = DISPLAY.ota
CHECK = timedelta(hours=6)
FIRST_CHECK_S = 90           # nach dem Start etwas warten (Netz, andere Integrationen)
AUTO_RETRY_S = 10 * 60       # Assistent ohne Firmware: höchstens so oft von selbst nachsehen
MAX_BYTES = 16 * 1024 * 1024
TIMEOUT = ClientTimeout(total=120)
HEADERS = {"Accept": "application/vnd.github+json", "User-Agent": f"haus-visualisierung/{VERSION}"}
VERSION_RE = re.compile(r"\s*v?(\d+)\.(\d+)\.(\d+)")


def vtuple(v: Any) -> tuple[int, ...]:
    """'0.3.0' oder 'v0.3.0' → (0, 3, 0); Unlesbares → ()"""
    m = VERSION_RE.match(str(v or "").strip())
    return tuple(int(x) for x in m.groups()) if m else ()


class FirmwareError(Exception):
    """Release unbrauchbar (Prüfsumme, Version, Download); die bisherige Firmware bleibt."""


def check_meta(meta: Any, version: str, files_: tuple[str, ...] = FILES) -> dict:
    """firmware.json eines Releases prüfen (Version wie im Tag, Protokoll, alle Dateien mit SHA-256)."""
    if not isinstance(meta, dict):
        raise FirmwareError("firmware.json ist kein Objekt")
    if str(meta.get("version")) != version:
        raise FirmwareError(f"firmware.json nennt Version {meta.get('version')}, das Release {version}")
    files = meta.get("dateien")
    if not isinstance(files, dict) or any(not isinstance(files.get(f), dict) or not re.fullmatch(r"[0-9a-f]{64}", str(files[f].get("sha256", "")))
                                          for f in files_):
        raise FirmwareError("firmware.json: Dateien oder Prüfsummen fehlen")
    return meta


def verify_file(name: str, body: bytes, meta: dict, digest: str | None) -> None:
    """Größe und SHA-256 einer geladenen Datei gegen firmware.json (und den Digest von GitHub) prüfen."""
    want = meta["dateien"][name]
    sha = hashlib.sha256(body).hexdigest()
    if sha != want["sha256"]:
        raise FirmwareError(f"{name}: Prüfsumme falsch")
    if isinstance(want.get("groesse"), int) and want["groesse"] != len(body):
        raise FirmwareError(f"{name}: Größe falsch")
    if digest and digest.startswith("sha256:") and digest[7:] != sha:
        raise FirmwareError(f"{name}: Prüfsumme weicht von GitHub ab")


async def read_all(resp: Any) -> bytes:
    """Ganze Antwort lesen, höchstens MAX_BYTES + 1 Byte.

    ``resp.content.read(n)`` liefert nur, was gerade im Puffer liegt (oft der erste Block), nicht n Byte;
    damit wurde die Firmware abgeschnitten und als „Prüfsumme falsch“ verworfen.
    """
    buf = bytearray()
    async for chunk in resp.content.iter_chunked(1 << 16):
        buf.extend(chunk)
        if len(buf) > MAX_BYTES:
            break
    return bytes(buf)


class FirmwareStore:
    """Zwischengespeicherte Firmware und Abfrage der Releases."""

    def __init__(self, hass: HomeAssistant, art: Art = DISPLAY) -> None:
        self.hass = hass
        self.art = art
        self.dir = Path(hass.config.path(DOMAIN, art.ordner))
        self.meta: dict | None = None       # firmware.json der zwischengespeicherten Firmware (+ „geladen“)
        self.md5: str | None = None
        self.checked = 0.0                   # letzte Abfrage (Unix-Zeit)
        self.error: str | None = None        # Fehler der letzten Abfrage
        self.note: str | None = None         # Hinweis, z. B. neuere Firmware braucht neuere Integration
        self._lock = asyncio.Lock()
        self._unsubs: list[Callable[[], None]] = []
        self._listeners: set[Callable[[], None]] = set()

    # ---------- Zwischenspeicher ----------
    @property
    def version(self) -> str | None:
        return str(self.meta["version"]) if self.meta else None

    def _read_cache(self) -> tuple[dict | None, str | None]:
        """Blockierend: firmware.json und MD5 der OTA-Datei, None bei fehlender oder unvollständiger Firmware."""
        try:
            meta = json.loads((self.dir / META).read_text(encoding="utf-8"))
            if not isinstance(meta, dict) or not vtuple(meta.get("version")) or any(not (self.dir / f).is_file() for f in self.art.files):
                return None, None
            md5 = hashlib.md5((self.dir / self.art.ota).read_bytes()).hexdigest()  # noqa: S324 – Prüfsumme fürs Gerät, keine Sicherheit
            return meta, md5
        except (OSError, ValueError):
            return None, None

    def _write_cache(self, meta: dict, files: dict[str, bytes]) -> str:
        """Blockierend: neue Firmware in ein Nachbarverzeichnis schreiben und dann austauschen. Liefert die MD5."""
        tmp = self.dir.with_name(f"{self.dir.name}.neu")
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
        for name, body in files.items():
            (tmp / name).write_bytes(body)
        (tmp / META).write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        old = self.dir.with_name(f"{self.dir.name}.alt")
        shutil.rmtree(old, ignore_errors=True)
        if self.dir.exists():
            self.dir.rename(old)
        tmp.rename(self.dir)
        shutil.rmtree(old, ignore_errors=True)
        return hashlib.md5(files[self.art.ota]).hexdigest()  # noqa: S324

    def path(self, version: str, name: str) -> Path | None:
        if name not in (*self.art.files, META) or version != self.version:
            return None
        return self.dir / name

    async def async_load(self) -> None:
        meta, md5 = await self.hass.async_add_executor_job(self._read_cache)
        # Firmware zu einem anderen Protokoll (z. B. nach einem Update der Integration) gilt nicht mehr
        if meta and meta.get("protokoll") != PROTOCOL:
            _LOGGER.info("Zwischengespeicherte %s %s passt nicht zu Protokoll %s", self.art.name, meta.get("version"), PROTOCOL)
            meta, md5 = None, None
        self.meta, self.md5 = meta, md5
        self._publish()

    def _publish(self) -> None:
        data = self.hass.data.setdefault(DOMAIN, {})
        data[self.art.data], data[f"{self.art.data}_md5"] = self.version, self.md5
        for cb in list(self._listeners):
            cb()

    @callback
    def async_add_listener(self, cb: Callable[[], None]) -> Callable[[], None]:
        self._listeners.add(cb)
        return lambda: self._listeners.discard(cb)

    # ---------- Zeitplan ----------
    @callback
    def async_start(self, wanted: Callable[[], bool]) -> None:
        """Automatisch prüfen (erstmals nach FIRST_CHECK_S, dann alle CHECK), solange wanted() ein Display meldet."""
        @callback  # ohne läuft _auto in einem Worker-Thread, und die Aufgabe startet dort statt in der Ereignisschleife
        def _auto(_now: Any) -> None:
            if wanted():
                self.hass.async_create_background_task(self.async_check(), f"haus_visualisierung_{self.art.data}")

        self._unsubs.append(async_call_later(self.hass, FIRST_CHECK_S, _auto))
        self._unsubs.append(async_track_time_interval(self.hass, _auto, CHECK))

    @callback
    def async_stop(self) -> None:
        for u in self._unsubs:
            u()
        self._unsubs.clear()

    @callback
    def async_want(self) -> None:
        """Assistent geöffnet, aber noch keine Firmware da: selbst nachsehen (höchstens alle AUTO_RETRY_S)."""
        if self.meta is None and not self._lock.locked() and time.time() - self.checked > AUTO_RETRY_S:
            self.hass.async_create_background_task(self.async_check(), f"haus_visualisierung_{self.art.data}")

    # ---------- Abfrage ----------
    async def _get(self, url: str, json_: bool = False) -> Any:
        session = async_get_clientsession(self.hass)
        async with session.get(url, headers=HEADERS if json_ else {"User-Agent": HEADERS["User-Agent"]}, timeout=TIMEOUT) as resp:
            if resp.status != HTTPStatus.OK:
                if resp.status == HTTPStatus.NOT_FOUND and json_:
                    raise FirmwareError("Repository ha-haus-display nicht gefunden (noch privat?)")
                if resp.status in (HTTPStatus.FORBIDDEN, HTTPStatus.TOO_MANY_REQUESTS):
                    raise FirmwareError("GitHub lässt gerade keine Abfrage zu (Limit), später noch einmal")
                raise FirmwareError(f"GitHub antwortet mit {resp.status}")
            body = await read_all(resp)
            if len(body) > MAX_BYTES:
                raise FirmwareError("Datei zu groß")
            return json.loads(body) if json_ else body

    async def async_check(self) -> dict:
        """Releases abfragen, neuere passende Firmware laden. Liefert den Status (wie status())."""
        async with self._lock:
            self.error = None
            try:
                await self._check()
            except FirmwareError as err:
                self.error = str(err)
            except (ClientError, TimeoutError, OSError) as err:
                self.error = f"GitHub nicht erreichbar ({type(err).__name__})"
            except Exception as err:  # noqa: BLE001 – unerwartete Antwort: bisherige Firmware behalten
                self.error = f"Abfrage fehlgeschlagen ({type(err).__name__})"
                _LOGGER.debug("Display-Firmware", exc_info=True)
            if self.error:
                _LOGGER.warning("%s: %s", self.art.name, self.error)
            self.checked = time.time()
            self._publish()
            return self.status()

    async def _check(self) -> None:
        releases = await self._get(RELEASES_URL, json_=True)
        if not isinstance(releases, list):
            raise FirmwareError("Unerwartete Antwort von GitHub")
        cands = sorted(
            ((self.art.version(r.get("tag_name")), r) for r in releases
             if isinstance(r, dict) and not r.get("draft") and not r.get("prerelease") and self.art.version(r.get("tag_name"))),
            key=lambda x: x[0], reverse=True)
        have = vtuple(self.version)
        self.note = None
        if not cands and not self.meta:
            raise FirmwareError(f"Noch keine {self.art.name} veröffentlicht")
        for ver, rel in cands:
            if have and ver <= have:
                return  # die zwischengespeicherte ist die neueste passende
            version = ".".join(map(str, ver))
            assets = {a.get("name"): a for a in rel.get("assets") or [] if isinstance(a, dict)}
            if META not in assets or any(f not in assets for f in self.art.files):
                _LOGGER.debug("Release %s ohne Firmware-Dateien", version)
                continue
            meta = check_meta(json.loads(await self._get(assets[META]["browser_download_url"])), version, self.art.files)
            if meta.get("protokoll") != PROTOCOL:
                if isinstance(meta.get("protokoll"), int) and meta["protokoll"] > PROTOCOL and not self.note:
                    self.note = f"Firmware {version} braucht eine neuere Haus Visualisierung (Protokoll {meta['protokoll']})"
                continue
            files: dict[str, bytes] = {}
            for name in self.art.files:
                body = await self._get(assets[name]["browser_download_url"])
                verify_file(name, body, meta, assets[name].get("digest"))
                files[name] = body
            try:
                manifest = json.loads(files["manifest.json"])
            except ValueError as err:
                raise FirmwareError("manifest.json unlesbar") from err
            if str(manifest.get("version")) != version:
                raise FirmwareError(f"manifest.json nennt Version {manifest.get('version')}, das Release {version}")
            meta = {**meta, "geladen": round(time.time()), "seite": rel.get("html_url") or RELEASE_PAGE,
                    "notizen": str(rel.get("body") or "")[:2000]}
            self.md5 = await self.hass.async_add_executor_job(self._write_cache, meta, files)
            self.meta = meta
            _LOGGER.info("%s %s aus GitHub geladen", self.art.name, version)
            return
        if not self.meta:
            raise FirmwareError(self.note or "Kein Release passt zu dieser Haus Visualisierung")

    def status(self) -> dict:
        """Für den Reiter „Displays“: Version, geladen/geprüft (Unix-Zeit), Fehler, Hinweis, Adressen."""
        v = self.version
        return {
            "version": v, "loaded": (self.meta or {}).get("geladen"), "checked": self.checked or None,
            "error": self.error, "note": self.note, "busy": self._lock.locked(),
            "release": (self.meta or {}).get("seite") or RELEASE_PAGE,
            "manifest": f"{self.art.url}/{v}/manifest.json" if v else None,
            "bin": f"{self.art.url}/{v}/{self.art.stem}.factory.bin" if v else None,
        }


def store_key(art: Art) -> str:
    """Schlüssel des FirmwareStore in hass.data[DOMAIN] (Haus Display wie bisher „firmware_store“)."""
    return "firmware_store" if art is DISPLAY else f"firmware_store_{art.key}"


class FirmwareView(HomeAssistantView):
    """Firmware-Dateien ohne Anmeldung (Browser beim Flashen, Gerät beim Update über das Netz)."""

    requires_auth = False

    def __init__(self, art: Art = DISPLAY) -> None:
        self.art = art
        self.url = art.url + "/{version}/{name}"
        self.name = f"{DOMAIN}:{art.data}"

    async def get(self, request: web.Request, version: str, name: str) -> web.StreamResponse:
        store: FirmwareStore | None = request.app[KEY_HASS].data.get(DOMAIN, {}).get(store_key(self.art))
        path = store.path(version, name) if store else None
        if path is None or not await request.app[KEY_HASS].async_add_executor_job(path.is_file):
            return web.Response(status=HTTPStatus.NOT_FOUND)
        # die Adresse enthält die Version: Inhalt ändert sich nie
        return web.FileResponse(path, headers={"Cache-Control": "public, max-age=31536000, immutable"})
