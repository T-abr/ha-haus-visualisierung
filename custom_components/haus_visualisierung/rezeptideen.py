"""Neue Ideen für den Essensplan: Rezepte aus dem Koch-Wiki (Frontend ``modules/rezeptideen.js``, Karte „Neue Ideen“).

Quelle ist https://www.kochwiki.org (Texte CC BY-SA 3.0) über die offene MediaWiki-Schnittstelle. Andere Rezeptseiten wie
Chefkoch untersagen das automatische Auslesen, deshalb gibt es dorthin nur einen Link. Übernommen werden Name, Portionen,
Dauer und Zutaten; die Zubereitung steht auf der verlinkten Seite.

Abgefragt wird nur, wenn jemand die Karte öffnet: die Titel der Kategorien höchstens einmal je Woche, dazu je Auswahl einige
zufällige Rezepte. Die Auswahl gilt einen Tag für alle Geräte, „neu“ holt eine andere. Nichts davon wird gespeichert.
"""

from __future__ import annotations

import asyncio
import html
import json
import logging
import random
import re
import time
from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import voluptuous as vol
from aiohttp import ClientError, ClientTimeout
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

API = "https://www.kochwiki.org/w/api.php"
SEITE = "https://www.kochwiki.org/wiki/"
BILDER = "https://www.kochwiki.org/images/"
TIMEOUT = ClientTimeout(total=20)
MAX_BYTES = 4 * 1024 * 1024
TITEL_S = 7 * 86400   # so lange gelten die Titel der Kategorien
JE_ABRUF = 40         # Rezepte je Abfrage (die Schnittstelle erlaubt 50)
RUNDEN = 3            # höchstens so viele Abfragen je Auswahl
ANZAHL = 12           # so viele Ideen je Auswahl
MAX_MERKEN = 600      # ausgewertete Rezepte im Speicher
SCHNELL_MIN = 30
MAX_MIN = 240         # Marinieren über Nacht und Ähnliches ist nichts für den Abend

VEGETARISCH = ("Vegetarische Hauptspeise", "Vegane Hauptspeisen")
KINDER = ("Kinderküche",)
WEITERE = ("Hauptspeisen", "Aufläufe", "Bratkartoffeln", "Burger", "Eintöpfe", "Fisch", "Fleisch", "Nasi Goreng", "Nudeln", "Paella",
           "Ragouts", "Risotto", "Schnitzel", "Spaghetti")
KATEGORIEN = (*VEGETARISCH, *KINDER, *WEITERE)
FILTER = ("alle", "schnell", "vegetarisch", "kinder")
# Kategorien, an denen kein Abendessen hängt: Süßes, Beilagen, Saucen, Grundrezepte, Getränke
KEIN_ESSEN = re.compile(r"unvollständig|süß|nachspeise|dessert|kuchen|torte|gebäck|plätzchen|backwaren|brote?$|brötchen|getränk|cocktail|eiscreme|speiseeis"
                        r"|chutney|relish|sauce|soße|pesto|dips?$|aufstrich|marinade|konfitüre|marmelade|butter$|teig$|basisrezept|grundrezept"
                        r"|beilage|snacks|milchreis|milchsuppe|fruchtsuppe|crumble|schmarren|pfannkuchen|tiramisu|mehlspeise|^brei$|frühstück|sülzen|kompott", re.IGNORECASE)

SUESS = re.compile(r"vanille|puderzucker|staubzucker|schokolad|kuvertüre|kakao|kondensmilch", re.IGNORECASE)  # als Zutat
SUESS_NAME = re.compile(r"(?:(?<!r)eis|pudding|kuchen|kompott|gelee)$", re.IGNORECASE)

_BRUCH = {"1/2": "½", "1/4": "¼", "3/4": "¾", "1/3": "⅓", "2/3": "⅔"}
# Abkürzungen im Koch-Wiki → Schreibweisen, die zeileLesen in essen.js kennt
_EINHEIT = {"pr": "Prise", "bd": "Bund", "ta": "Tasse", "fl": "Flasche", "esslöffel": "EL", "teelöffel": "TL"}
# Füllwörter, die auf einer Einkaufsliste nur stören
_FUELL = re.compile(r"\b(?:frisch(?:e[rsn]?)?,? )?(?:fein ?)?ge(?:mahlene|riebene)[rsn]?,? |,? oder (?:ein )?(?:gutes )?Fertigprodukt(?: aus dem Handel)?| aus der Mühle"
                    r"| aus dem Handel|(?:schwarzer|weißer)(?:,? oder (?:schwarzer|weißer))? (?=Pfeffer)|Meersalz oder (?:grobes )?(?=Salz)", re.IGNORECASE)
_ENDE = re.compile(r"(?:[\s,]+(?:und|oder|mit|vom|von|aus|in|der|dem|ein|eine|frisch\w*|weißer|schwarzer|ersatzweise))+$", re.IGNORECASE)
_ZAHL = r"(\d+(?:[.,]\d+)?\s*[½¼¾⅓⅔]?|[½¼¾⅓⅔])"
_DAUER = re.compile(rf"{_ZAHL}(?:\s*(?:–|-|bis)\s*{_ZAHL})?\s*(Min|Std|Stunde|Tag)", re.IGNORECASE)
_MENGE = re.compile(r"(\d+)(?:\s*(?:–|-|bis)\s*\d+)?\s+(?:kleine\s+|große\s+)?(?:Person|Portion)", re.IGNORECASE)


class IdeenError(Exception):
    """Koch-Wiki nicht erreichbar oder unerwartete Antwort; der Text ist für den Benutzer."""


def _zahl(text: str) -> float:
    """„1 ½“, „1,5“, „½“."""
    wert = 0.0
    for teil in re.findall(r"\d+(?:[.,]\d+)?|[½¼¾⅓⅔]", text):
        wert += {"½": 0.5, "¼": 0.25, "¾": 0.75, "⅓": 1 / 3, "⅔": 2 / 3}.get(teil) or float(teil.replace(",", "."))
    return wert


def klartext(wiki: str) -> str:
    """Wikitext einer Zeile als reiner Text: Verweise, Brüche und Auszeichnung auflösen, Anmerkungen in Klammern weglassen."""
    t = re.sub(r"<!--.*?-->|<ref[^>]*/>|<ref.*?</ref>", "", wiki, flags=re.DOTALL)
    t = re.sub(r"\{\{\s*B\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\}\}", lambda m: " " + _BRUCH.get(f"{m[1]}/{m[2]}", f"{m[1]}/{m[2]}"), t)
    for _ in range(3):  # verschachtelte Vorlagen von innen nach außen
        t = re.sub(r"\{\{[^{}]*\}\}", "", t)
    t = re.sub(r"\[\[(?:Datei|Bild|File|Image|Kategorie):[^\]]*\]\]", "", t, flags=re.IGNORECASE)
    t = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", t)
    t = re.sub(r"\[https?://\S+\s*([^\]]*)\]", r"\1", t)
    t = html.unescape(re.sub(r"<[^>]*>", "", t)).replace("'''", "").replace("''", "")
    for alt, neu in (("⅟₂", "½"), ("⅟₄", "¼"), ("⅟₃", "⅓")):
        t = t.replace(alt, neu)
    for _ in range(2):
        t = re.sub(r"\([^()]*\)", "", t)
    t = re.sub(r"(?<=[\d½¼¾⅓⅔])\s*[–-]\s*(?=[\d½¼¾⅓⅔])", "–", t)
    return re.sub(r"\s+([,;.])", r"\1", " ".join(t.split())).strip(" ,;")


def dauer(wiki: str) -> int | None:
    """Gesamtdauer in Minuten; bei mehreren Schritten die Summe, bei Spannen der größere Wert."""
    summe = 0.0
    for von, bis, einheit in _DAUER.findall(klartext(wiki)):
        summe += _zahl(bis or von) * {"min": 1, "std": 60, "stunde": 60, "tag": 1440}[einheit.lower()]
    return round(summe) or None


def zutat(wiki: str) -> str:
    """Zutatenzeile als Text wie „250 g Nudeln“."""
    t = re.sub(r"^(?:ca\.?|etwa|ungefähr)\s+", "", klartext(wiki), flags=re.IGNORECASE)
    t = re.sub(r"(?<=[\d½¼¾⅓⅔])\s+bis\s+(?=[\d½¼¾⅓⅔])", "–", t)
    # Spannen mit Brüchen („½–1 Bund“) liest das Frontend nicht: wie dort zählt der größere Wert
    if (m := re.match(rf"^{_ZAHL}–{_ZAHL}", t)) and re.search(r"[½¼¾⅓⅔]", m[0]):
        t = m[2] + t[m.end():]
    if m := re.match(rf"^((?:{_ZAHL}|\d+/\d+)(?:\s*[–-]\s*{_ZAHL})?)\s*([A-Za-zÄÖÜäöüß]+)\.?\s+(?=\S)", t):
        if lang := _EINHEIT.get(m[4].lower()):
            t = f"{m[1].strip()} {lang} {t[m.end():]}"
    t = _FUELL.sub("", t)
    if len(t) > 75:  # lange Aufzählungen von Alternativen am letzten Komma oder Wort kürzen
        t = t[:75].rsplit(",", 1)[0] if "," in t[20:75] else t[:75].rsplit(" ", 1)[0]
    return _ENDE.sub("", t).strip(" ,;")


def _abschnitt(text: str, name: str) -> str:
    """Inhalt eines Abschnitts der zweiten Ebene samt Unterabschnitten."""
    m = re.search(rf"^==\s*{name}[^=\n]*==\s*$(.*?)(?=^==[^=]|\Z)", text, re.MULTILINE | re.DOTALL)
    return m[1] if m else ""


def rezept(seite: Any) -> dict | None:
    """Seite der Schnittstelle auswerten; None, wenn kein brauchbares Hauptgericht darauf steht."""
    try:
        titel, text = seite["title"], seite["revisions"][0]["slots"]["main"]["content"]
        kat = [c["title"].split(":", 1)[-1] for c in seite.get("categories") or []]
    except (KeyError, IndexError, TypeError, AttributeError):
        return None
    if not isinstance(titel, str) or not isinstance(text, str) or any(KEIN_ESSEN.search(k) for k in kat):
        return None
    feld = {k.strip().lower(): v for k, v in re.findall(r"^\s*\|\s*(Menge|Zeit|Schwierigkeit)\s*=[ \t]*(.*)$", text, re.MULTILINE)}
    menge, minuten = _MENGE.search(klartext(feld.get("menge", ""))), dauer(feld.get("zeit", ""))
    zutaten = [z for z in (zutat(x) for x in re.findall(r"^[:\s]*\*+\s*(.+)$", _abschnitt(text, "Zutaten"), re.MULTILINE)) if re.search(r"\w", z)]
    schritte = re.findall(r"^[:\s]*[*#]+\s*\w.{15,}$", _abschnitt(text, "Zubereitung"), re.MULTILINE)
    if not menge or not 1 <= int(menge[1]) <= 12 or not minuten or minuten > MAX_MIN or not 3 <= len(zutaten) <= 30 or len(schritte) < 2:
        return None
    if SUESS_NAME.search(titel) or any(SUESS.search(z) for z in zutaten):
        return None
    # Zwei Varianten mit je eigener Zutatenliste auf einer Seite: die Mengen wären doppelt
    mit_menge = [z for z in zutaten if z[0].isdigit() or z[0] in "½¼¾⅓⅔"]
    if len(mit_menge) - len(set(mit_menge)) >= 4:
        return None
    bild = (seite.get("thumbnail") or {}).get("source") if isinstance(seite.get("thumbnail"), dict) else ""
    if not isinstance(bild, str) or not bild.startswith(BILDER) or "kein_bild" in bild.lower():
        bild = ""
    return {"name": titel[:80], "url": SEITE + quote(titel.replace(" ", "_"), safe="/:,()"), "bild": bild, "portions": int(menge[1]),
            "min": minuten, "level": klartext(feld.get("schwierigkeit", ""))[:30], "veg": any(k in (*VEGETARISCH, "Vegetarische Rezepte") for k in kat),
            "kids": any(k in KINDER for k in kat) and "Rezepte mit Alkohol" not in kat, "ings": zutaten}


def passt(r: dict, art: str) -> bool:
    return {"schnell": r["min"] <= SCHNELL_MIN, "vegetarisch": r["veg"], "kinder": r["kids"]}.get(art, True)


class Rezeptideen:
    """Titel, ausgewertete Rezepte und die Auswahl des Tages je Filter, nur im Arbeitsspeicher."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._titel: dict[str, list[str]] = {}
        self._stand = 0.0
        self._kennt: dict[str, dict | None] = {}
        self._wahl: dict[str, tuple[str, list[dict]]] = {}
        self._gezeigt: dict[str, set[str]] = {}
        self._lock = asyncio.Lock()

    async def _get(self, **params: str) -> dict:
        fest = {"action": "query", "format": "json", "formatversion": "2"}
        try:
            async with async_get_clientsession(self.hass).get(API, params={**fest, **params}, timeout=TIMEOUT) as resp:
                if resp.status != HTTPStatus.OK:
                    raise IdeenError(f"Koch-Wiki antwortet mit {resp.status}")
                buf = bytearray()
                async for teil in resp.content.iter_chunked(1 << 16):
                    buf.extend(teil)
                    if len(buf) > MAX_BYTES:
                        raise IdeenError("Antwort des Koch-Wikis zu groß")
            data = json.loads(bytes(buf))
        except (ClientError, TimeoutError, OSError) as err:
            raise IdeenError("Koch-Wiki nicht erreichbar") from err
        except ValueError as err:
            raise IdeenError("Unerwartete Antwort vom Koch-Wiki") from err
        if not isinstance(data, dict) or not isinstance(data.get("query"), dict):
            raise IdeenError("Unerwartete Antwort vom Koch-Wiki")
        return data

    async def _titel_laden(self) -> None:
        if self._titel and time.monotonic() - self._stand < TITEL_S:
            return
        neu: dict[str, list[str]] = {}
        try:
            for kat in KATEGORIEN:
                weiter: dict[str, str] = {}
                neu[kat] = []
                for _ in range(4):
                    d = await self._get(list="categorymembers", cmtitle=f"Kategorie:{kat}", cmtype="page", cmnamespace="0", cmlimit="500", **weiter)
                    neu[kat] += [x["title"] for x in d["query"].get("categorymembers") or [] if isinstance(x, dict) and isinstance(x.get("title"), str)]
                    w = d.get("continue")
                    if not isinstance(w, dict) or not isinstance(w.get("cmcontinue"), str):
                        break
                    weiter = {"cmcontinue": w["cmcontinue"]}
        except IdeenError:
            if self._titel:  # die alten Titel tun es auch
                return
            raise
        if not any(neu.values()):
            raise IdeenError("Im Koch-Wiki keine Rezepte gefunden")
        self._titel, self._stand = neu, time.monotonic()

    async def _rezepte_laden(self, titel: list[str]) -> None:
        d = await self._get(prop="revisions|categories|pageimages", rvprop="content", rvslots="main", cllimit="max", piprop="thumbnail",
                            pithumbsize="320", pilimit="50", titles="|".join(titel))
        if len(self._kennt) > MAX_MERKEN:
            self._kennt.clear()
        self._kennt.update(dict.fromkeys(titel))  # auch Unbrauchbares merken, damit es nicht noch einmal geladen wird
        for seite in d["query"].get("pages") or []:
            if r := rezept(seite):
                self._kennt[seite["title"]] = r

    async def async_ideen(self, art: str = "alle", neu: bool = False) -> list[dict]:
        """Auswahl des Tages; neu = eine andere, möglichst ohne schon Gezeigtes."""
        async with self._lock:
            heute = dt_util.now().date().isoformat()
            if not neu and (w := self._wahl.get(art)) and w[0] == heute:
                return w[1]
            await self._titel_laden()
            kats = {"vegetarisch": VEGETARISCH, "kinder": KINDER}.get(art, KATEGORIEN)
            alle = list({t for k in kats for t in self._titel.get(k, [])})
            random.shuffle(alle)
            gezeigt = self._gezeigt.setdefault(art, set())

            def treffer() -> list[str]:
                l = [t for t in alle if t not in gezeigt and (r := self._kennt.get(t)) and passt(r, art)]
                return sorted(l, key=lambda t: not self._kennt[t]["bild"])  # mit Foto zuerst

            for _ in range(RUNDEN):
                offen = [t for t in alle if t not in self._kennt][:JE_ABRUF]
                if len(treffer()) >= ANZAHL or not offen:
                    break
                try:
                    await self._rezepte_laden(offen)
                except IdeenError:
                    if treffer():
                        break
                    raise
            wahl = treffer()[:ANZAHL]
            if not wahl and gezeigt:  # einmal durch: von vorn
                gezeigt.clear()
                wahl = treffer()[:ANZAHL]
            gezeigt.update(wahl)
            out = [self._kennt[t] for t in wahl]
            if out:
                self._wahl[art] = (heute, out)
            return out


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/rezeptideen",
    vol.Optional("filter", default="alle"): vol.In(FILTER),
    vol.Optional("neu", default=False): bool,
})
@websocket_api.async_response
async def ws_rezeptideen(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Ideen für neue Gerichte: {items: [{name, url, bild, portions, min, level, veg, kids, ings}]}."""
    if not hass.data[DOMAIN]["store"].data["essen"].get("ideas", True):
        connection.send_error(msg["id"], "disabled", "Neue Ideen sind ausgeschaltet")
        return
    try:
        items = await hass.data[DOMAIN]["rezeptideen"].async_ideen(msg["filter"], msg["neu"])
    except IdeenError as err:
        _LOGGER.debug("Rezeptideen: %s", err)
        connection.send_error(msg["id"], "unavailable", str(err))
        return
    connection.send_result(msg["id"], {"items": items})


@callback
def async_register(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_rezeptideen)
