"""Rezept per Link übernehmen: die Seite eines Rezepts lesen, dessen Link jemand selbst einfügt (Frontend ``modules/essen.js``).

Gelesen wird nur die maschinenlesbare Rezeptangabe der Seite (schema.org/Recipe als JSON-LD), daraus Name, Portionen und Zutaten;
Zubereitung und Fotos bleiben auf der verlinkten Seite. Je Tipp auf „Übernehmen“ genau ein Abruf, nichts wird vorab geladen oder
gespeichert. Erlaubt eine Seite den Abruf nicht, wird das nicht umgangen: dann trägt man die Zutaten von Hand ein.

Die Adresse ist frei wählbar, deshalb geht der Abruf nur ins Internet, nie ins Heimnetz: ``NurInternet`` prüft die aufgelösten
Adressen, mit denen danach auch verbunden wird, und jede Weiterleitung wird erneut geprüft.

Dazu die „Rezepte des Tages“ für die Karte „Neue Ideen“ (``modules/rezeptideen.js``): Name, Link, Foto-Adresse und Kurztext aus dem
RSS-Feed, den Chefkoch dafür anbietet (meist drei je Tag: klassisch, vegetarisch, vegan). Abgefragt höchstens alle sechs Stunden und nur, wenn jemand die Karte öffnet; ohne Feed fehlen sie.
"""

from __future__ import annotations

import asyncio
import html
import ipaddress
import json
import logging
import re
import socket
import time
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from http import HTTPStatus
from typing import Any
from xml.etree import ElementTree as ET

import voluptuous as vol
from aiohttp import ClientError, ClientSession, ClientTimeout, DummyCookieJar, TCPConnector
from aiohttp.abc import AbstractResolver, ResolveResult
from aiohttp.resolver import ThreadedResolver
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import SERVER_SOFTWARE
from homeassistant.util.ssl import get_default_context
from yarl import URL

from .const import DOMAIN
from .essen import MAX_INGS, MAX_PERSONS
from .rezeptideen import zutat

_LOGGER = logging.getLogger(__name__)

TIMEOUT = ClientTimeout(total=20)
MAX_BYTES = 4 * 1024 * 1024
MAX_URL = 500
WEITER = 5            # höchstens so viele Weiterleitungen
FEED = "https://www.chefkoch.de/rss/rezept-des-tages.php"
FEED_S = 6 * 3600     # so lange gilt die Antwort, auch eine fehlgeschlagene
FEED_ALT = timedelta(days=7)  # ältere Einträge weglassen
FEED_MAX = 30
VON_HAND = "Zutaten bitte dort kopieren und hier einfügen."

_FOTO = re.compile(r"<img\b[^<>]{0,200}?\bsrc=[\"'](https://img\.chefkoch-cdn\.de/[^\"'\s<>]{1,300})")
_SCRIPT = re.compile(r"<script\b[^>]{0,300}ld\+json[^>]{0,300}>", re.IGNORECASE)
_PORTIONEN = re.compile(r"^\D*(\d{1,3})(?:\s*(?:-|–|bis)\s*\d+)?\s*(?:$|pers|portion|serving|people)", re.IGNORECASE)
_ENDUNG = re.compile(r"(?<=[a-zäöüß])(?:\((n|en|er|e|s)\)|/(n|en|er|e)\b)")      # „Zwiebel(n)“, „Dose/n“
_OHNE_MENGE = re.compile(r"^(?:n\.\s?B\.|nach Belieben|etwas)\s+", re.IGNORECASE)


class LinkError(Exception):
    """Rezept nicht lesbar; der Text ist für den Benutzer."""


def im_internet(adresse: str) -> bool:
    """Öffentliche Adresse? Auch in IPv6 verpackte IPv4-Adressen gelten nicht, sie könnten ins Heimnetz zeigen."""
    try:
        ip = ipaddress.ip_address(adresse.split("%", 1)[0])
    except ValueError:
        return False
    if ip.version == 6 and (ip.ipv4_mapped or ip.sixtofour or ip.teredo or ip in ipaddress.ip_network("64:ff9b::/96")):
        return False
    return ip.is_global and not ip.is_multicast


class NurInternet(AbstractResolver):
    """Namensauflösung, die nur öffentliche Adressen herausgibt."""

    def __init__(self) -> None:
        self._dns = ThreadedResolver()

    async def resolve(self, host: str, port: int = 0, family: socket.AddressFamily = socket.AF_INET) -> list[ResolveResult]:
        gut = [r for r in await self._dns.resolve(host, port, family) if im_internet(r["host"])]
        if not gut:
            raise OSError(f"{host} liegt nicht im Internet")
        return gut

    async def close(self) -> None:
        await self._dns.close()


def adresse(text: str) -> URL:
    """Link prüfen: nur http(s) mit Namen und üblichem Port. IP-Adressen gehen an der Namensauflösung vorbei und sind deshalb tabu."""
    try:
        url = URL(text.strip())
        ok = url.scheme in ("http", "https") and url.host and "." in url.host and url.port in (80, 443) and not url.user and len(text) <= MAX_URL
    except ValueError:
        ok = False
    if ok:
        try:
            ipaddress.ip_address(url.host)
            ok = False
        except ValueError:
            pass
    if not ok:
        raise LinkError("Das ist kein Link zu einer Internetseite")
    return url.with_fragment(None)


async def laden(text: str, accept: str = "text/html") -> str:
    """HTML der Seite; folgt Weiterleitungen selbst, damit jedes Ziel geprüft wird."""
    url = adresse(text)
    try:
        async with ClientSession(connector=TCPConnector(resolver=NurInternet(), ssl=get_default_context()), timeout=TIMEOUT, cookie_jar=DummyCookieJar(),
                                 headers={"User-Agent": SERVER_SOFTWARE, "Accept": accept}) as session, asyncio.timeout(TIMEOUT.total):
            for _ in range(WEITER + 1):
                async with session.get(url, allow_redirects=False) as resp:
                    if resp.status in (301, 302, 303, 307, 308) and (ziel := resp.headers.get("Location")):
                        url = adresse(str(url.join(URL(ziel))))
                        continue
                    if resp.status in (HTTPStatus.NOT_FOUND, HTTPStatus.GONE):
                        raise LinkError("Unter diesem Link gibt es kein Rezept mehr")
                    if resp.status != HTTPStatus.OK:
                        raise LinkError(f"Die Seite erlaubt den Abruf nicht ({resp.status}). {VON_HAND}")
                    buf = bytearray()
                    async for teil in resp.content.iter_chunked(1 << 16):
                        buf.extend(teil)
                        if len(buf) > MAX_BYTES:
                            raise LinkError(f"Die Seite ist zu groß. {VON_HAND}")
                    art = re.search(rb"(?:encoding|charset)\s*=\s*[\"']?([\w-]{1,20})", bytes(buf[:1024]))
                    try:
                        return buf.decode(resp.charset or (art[1].decode("ascii", "replace") if art else "utf-8"), "replace")
                    except LookupError:
                        return buf.decode("utf-8", "replace")
    except (ClientError, TimeoutError, OSError, ValueError) as err:
        raise LinkError(f"Die Seite ist nicht erreichbar. {VON_HAND}") from err
    raise LinkError("Der Link leitet zu oft weiter")


def _klar(val: Any) -> str:
    return " ".join(re.sub(r"<[^<>]*>", " ", html.unescape(val[:600])).split()) if isinstance(val, str) else ""


def zeile(val: Any) -> str:
    """Zutat als Zeile wie „2 Zwiebeln“: Endungen zum Auswählen auflösen, „n. B.“ weglassen."""
    t = _klar(val)
    eins = re.match(r"^1\s", t)
    return zutat(_OHNE_MENGE.sub("", _ENDUNG.sub(lambda m: "" if eins else m[1] or m[2], t))[:300])


def portionen(val: Any) -> int | None:
    """„4 Portionen“, 4 oder ["4", "4 Portionen"]; „12 Stück“ sagt nichts über die Personen."""
    for x in val if isinstance(val, list) else [val]:
        if (m := _PORTIONEN.match(str(x)[:60])) and 1 <= int(m[1]) <= MAX_PERSONS:
            return int(m[1])
    return None


def rezept(seite: str) -> dict | None:
    """Erste Rezeptangabe der Seite mit Zutaten: {name, portions (None = unbekannt), ings: [Zeile]}."""
    for m in _SCRIPT.finditer(seite):
        ende = seite.find("</script", m.end())
        if ende < 0:
            break
        try:
            offen = [json.loads(seite[m.end():ende], strict=False)]
        except (ValueError, RecursionError):
            continue
        while offen:
            x = offen.pop()
            if isinstance(x, list):
                offen.extend(reversed(x))
            if not isinstance(x, dict):
                continue
            art = x.get("@type")
            roh = x.get("recipeIngredient") or x.get("ingredients")
            if "Recipe" in (art if isinstance(art, list) else [art]) and isinstance(roh, list):
                ings = [z for z in map(zeile, roh[:MAX_INGS]) if re.search(r"\w", z)]
                if ings:
                    return {"name": _klar(x.get("name"))[:80], "portions": portionen(x.get("recipeYield")), "ings": ings}
            offen.extend(v for v in x.values() if isinstance(v, (dict, list)))
    return None


def tagesrezepte(feed: str) -> list[dict]:
    """Einträge des Feeds, neueste zuerst: [{name, url, bild, art („Vegetarisch“), info („Super schnell“), veg}]."""
    if "<!DOCTYPE" in feed or "<!ENTITY" in feed:  # eigene Entitäten braucht kein Feed
        return []
    try:
        items = list(ET.fromstring(feed).iter("item"))
    except (ET.ParseError, ValueError):
        return []
    out: list[tuple[datetime, dict]] = []
    for item in items:
        try:
            um = parsedate_to_datetime(item.findtext("pubDate") or "")
            url = adresse(item.findtext("link") or "")
        except (ValueError, LinkError):
            continue
        um = um if um.tzinfo else um.replace(tzinfo=UTC)
        name, text = _klar(item.findtext("title"))[:80], item.findtext("description") or ""
        if not name or not f".{url.host}".endswith(".chefkoch.de") or datetime.now(UTC) - um > FEED_ALT:
            continue
        art, _, info = _klar(text).partition(" - ")
        foto = _FOTO.search(text)
        out.append((um, {"name": name, "url": str(url), "bild": foto[1] if foto else "", "art": art[:30],
                         "info": "" if info.lower() == art.lower() else info[:80], "veg": art.lower().startswith("veg")}))
    out.sort(key=lambda x: x[0], reverse=True)  # gleicher Tag: Reihenfolge des Feeds
    return [x[1] for x in out[:FEED_MAX]]


class Tagesrezepte:
    """Antwort des Feeds im Arbeitsspeicher, für alle Geräte gemeinsam."""

    def __init__(self) -> None:
        self._stand: tuple[float, list[dict]] | None = None
        self._lock = asyncio.Lock()

    async def async_get(self) -> list[dict]:
        async with self._lock:
            if self._stand is None or time.monotonic() - self._stand[0] > FEED_S:
                items: list[dict] = []
                try:
                    items = tagesrezepte(await laden(FEED, "application/rss+xml, application/xml, text/xml"))
                except LinkError as err:
                    _LOGGER.debug("Rezepte des Tages: %s", err)
                self._stand = (time.monotonic(), items)
            return self._stand[1]


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/tagesrezepte"})
@websocket_api.async_response
async def ws_tagesrezepte(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Rezepte des Tages von Chefkoch: {items: […]}, leer ohne Feed."""
    an = hass.data[DOMAIN]["store"].data["essen"].get("ideas", True)
    connection.send_result(msg["id"], {"items": await hass.data[DOMAIN]["tagesrezepte"].async_get() if an else []})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/rezept_link", vol.Required("url"): str})
@websocket_api.async_response
async def ws_rezept_link(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Rezept hinter einem Link: {name, portions, ings}. Gespeichert wird erst über ``essen``."""
    try:
        r = await hass.async_add_executor_job(rezept, await laden(msg["url"]))
        if r is None:
            raise LinkError(f"Auf der Seite steht kein lesbares Rezept. {VON_HAND}")
    except LinkError as err:
        _LOGGER.debug("Rezept per Link: %s", err)
        connection.send_error(msg["id"], "unavailable", str(err))
        return
    connection.send_result(msg["id"], r)


@callback
def async_register(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_rezept_link)
    websocket_api.async_register_command(hass, ws_tagesrezepte)
