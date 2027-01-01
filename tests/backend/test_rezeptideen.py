"""Neue Ideen für den Essensplan: Koch-Wiki auswerten, Auswahl, Befehl (rezeptideen.py, pytest tests/backend)."""
import json
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from test_push import _setup

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.rezeptideen import API, IdeenError, Rezeptideen, dauer, klartext, rezept, zutat

TEXT = """{{{{Rezept|
 | Menge         = 4–6 Personen
 | Zeit          = Zubereitung: {min} Minuten + Backzeit: 10–15 Minuten
 | Schwierigkeit = leicht
 | Bild          = x.JPG
|}}}}
'''Lauchnudeln''' sind ein Auflauf.

== Zutaten ==
* 400 g [[Zutat:Nudel|Pasta]] aller Art
=== Sauce ===
:* {{{{B|1|2}}}} l [[Zutat:Sahne|Sahne]] ''(süß)''
* 1 Pr frisch geriebene [[Zutat:Muskat|Muskatnuss]]
* frisch gemahlener, weißer oder schwarzer [[Zutat:Pfeffer|Pfeffer]]

== Kochgeschirr ==
* 1 [[Zubereitung:Topf|Topf]]

== Zubereitung ==
* Den Lauch putzen, waschen und in feine Streifen schneiden.
* Alles mischen und im Ofen {{{{Grad|250}}}} überbacken.
"""


def _seite(titel="Lauchnudeln", text=None, kat=("Nudelaufläufe", "Vegetarische Hauptspeise"), bild="https://www.kochwiki.org/images/x.JPG", minuten=15):
    return {"title": titel, "revisions": [{"slots": {"main": {"content": text if text is not None else TEXT.format(min=minuten)}}}],
            "categories": [{"title": f"Kategorie:{k}"} for k in kat], "thumbnail": {"source": bild}}


def test_rezept() -> None:
    assert rezept(_seite("Käse & Lauch")) == {
        "name": "Käse & Lauch", "url": "https://www.kochwiki.org/wiki/K%C3%A4se_%26_Lauch", "bild": "https://www.kochwiki.org/images/x.JPG",
        "portions": 4, "min": 30, "level": "leicht", "veg": True, "kids": False,
        "ings": ["400 g Pasta aller Art", "½ l Sahne", "1 Prise Muskatnuss", "Pfeffer"]}
    # fremde Bildadressen und der Platzhalter bleiben weg
    assert rezept(_seite(bild="https://example.org/x.jpg"))["bild"] == "" and rezept(_seite(bild="https://www.kochwiki.org/images/Kein_Bild.png"))["bild"] == ""


@pytest.mark.parametrize("seite", [
    _seite(kat=["Unvollständig"]), _seite(kat=["Vegetarische Nachspeise"]), _seite(minuten=500), _seite("Äpfel mit Vanilleeis"), _seite(text=""),
    _seite(text=TEXT.format(min=5).replace("4–6 Personen", "16 Stück")), _seite(text=TEXT.format(min=5).split("* Den Lauch")[0] + "folgt"),
    _seite(text=TEXT.format(min=5).replace("Pasta", "Vanillezucker")), {"title": "X", "missing": True}, None,
])
def test_unbrauchbar(seite) -> None:
    assert rezept(seite) is None


def test_reis_ist_kein_eis() -> None:
    assert rezept(_seite("Curry mit Reis"))


def test_zeilen() -> None:
    assert klartext("[[A|B]] {{Alkohol}} [https://x.de Link]<ref>n</ref> ''c'' (d (e))") == "B Link c"
    assert [dauer(x) for x in ("30–40 Minuten", "1 Std.", "20 Min. + {{B|1|2}} Stunde", "Zubereitung: 10 Minuten + ab 2 Tage", "egal")] == [40, 60, 50, 2890, None]
    assert [zutat(x) for x in ("1 –2 TL Kümmel", "ca. 3 bis 4 Zwiebeln", "⅟₂ Bd glatte Petersilie", "½–1 Bund Basilikum", "Meersalz oder grobes [[Salz]] aus der Mühle")] \
        == ["1–2 TL Kümmel", "3–4 Zwiebeln", "½ Bund glatte Petersilie", "1 Bund Basilikum", "Salz"]
    assert len(zutat("250 g " + "sehr langer Käse oder " * 10)) <= 75


class _Wiki:
    """Schnittstelle des Koch-Wikis: 30 Gerichte in jeder Kategorie, jedes zweite mit Foto."""

    def __init__(self, hass) -> None:
        self.hass, self.rufe, self.aus = hass, [], False

    async def get(self, **params):
        self.rufe.append(params)
        if self.aus:
            raise IdeenError("Koch-Wiki nicht erreichbar")
        if params.get("list"):
            return {"query": {"categorymembers": [{"title": f"Gericht {i}"} for i in range(30)]}}
        return {"query": {"pages": [_seite(t, minuten=10 if int(t.split()[1]) < 15 else 60, bild="https://www.kochwiki.org/images/x.JPG" if int(t.split()[1]) % 2 else "")
                                    for t in params["titles"].split("|")]}}


async def test_auswahl(hass: HomeAssistant) -> None:
    ideen, wiki = Rezeptideen(hass), _Wiki(hass)
    with patch.object(ideen, "_get", wiki.get):
        a = await ideen.async_ideen()
        n = len(wiki.rufe)
        assert len(a) == 12 and all(r["bild"] for r in a)  # mit Foto zuerst
        assert await ideen.async_ideen() == a and len(wiki.rufe) == n  # gilt den ganzen Tag, ohne neue Abfrage
        b = await ideen.async_ideen(neu=True)
        assert len(b) == 12 and not {r["name"] for r in a} & {r["name"] for r in b} and await ideen.async_ideen() == b
        assert all(r["min"] <= 30 for r in await ideen.async_ideen("schnell")) and await ideen.async_ideen("kinder") == []
        await ideen.async_ideen(neu=True)
        assert len(await ideen.async_ideen(neu=True)) == 12  # alle gezeigt: von vorn
        assert len(wiki.rufe) == n  # alle 30 Rezepte kamen mit der ersten Abfrage


async def test_ausfall(hass: HomeAssistant) -> None:
    ideen, wiki = Rezeptideen(hass), _Wiki(hass)
    wiki.aus = True
    with patch.object(ideen, "_get", wiki.get), pytest.raises(IdeenError):
        await ideen.async_ideen()
    wiki.aus = False
    with patch.object(ideen, "_get", wiki.get):
        assert await ideen.async_ideen()


async def test_befehl(hass: HomeAssistant, hass_ws_client, hass_read_only_access_token, aioclient_mock) -> None:
    await _setup(hass)
    ws = await hass_ws_client(hass, hass_read_only_access_token)
    aioclient_mock.get(API, status=503)
    await ws.send_json_auto_id({"type": f"{DOMAIN}/rezeptideen"})
    r = await ws.receive_json()
    assert r["error"] == {"code": "unavailable", "message": "Koch-Wiki antwortet mit 503"}
    aioclient_mock.clear_requests()
    # Titel und Seiten in einer Antwort: jede Abfrage nimmt sich ihren Teil
    aioclient_mock.get(API, text=json.dumps({"query": {"categorymembers": [{"title": "Lauchnudeln"}], "pages": [_seite()]}}))
    await ws.send_json_auto_id({"type": f"{DOMAIN}/rezeptideen", "filter": "vegetarisch"})
    r = await ws.receive_json()
    assert r["success"] and [x["name"] for x in r["result"]["items"]] == ["Lauchnudeln"]
    await ws.send_json_auto_id({"type": f"{DOMAIN}/rezeptideen", "filter": "../x"})
    assert (await ws.receive_json())["error"]["code"] == "invalid_format"
    hass.data[DOMAIN]["store"].data["essen"]["ideas"] = False
    await ws.send_json_auto_id({"type": f"{DOMAIN}/rezeptideen"})
    assert (await ws.receive_json())["error"]["code"] == "disabled"
