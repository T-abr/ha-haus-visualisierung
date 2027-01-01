"""Rezept per Link übernehmen: Rezeptangabe lesen, nur ins Internet, Befehl (rezeptlink.py, pytest tests/backend)."""
import json
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
from unittest.mock import AsyncMock, patch

import pytest
from aiohttp import web
from homeassistant.core import HomeAssistant
from test_push import _setup

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.rezeptlink import LinkError, NurInternet, Tagesrezepte, adresse, im_internet, laden, portionen, rezept, tagesrezepte, zeile

LINK = "https://rezepte.example.org/linsen"


def _html(*daten) -> str:
    return "<html>" + "".join(f'<script data-x type="application/ld+json">{d if isinstance(d, str) else json.dumps(d)}</script>' for d in daten) + "</html>"


def _rezept(**mehr) -> dict:
    return {"@type": "Recipe", "name": "Linsen &amp; Spätzle", "recipeYield": "4 Portionen", "recipeIngredient": ["300 g Linsen", "2 Zwiebel(n)", "n. B. Salz"], **mehr}


def test_rezept() -> None:
    soll = {"name": "Linsen & Spätzle", "portions": 4, "ings": ["300 g Linsen", "2 Zwiebeln", "Salz"]}
    assert rezept(_html(_rezept())) == soll
    # kaputte und fremde Angaben davor, Rezept in @graph, mehrere Arten
    assert rezept(_html("{kaputt", {"@type": "WebSite"}, {"@graph": [{"@type": "Person"}, _rezept(**{"@type": ["Thing", "Recipe"]})]})) == soll
    for nichts in ("", "<html></html>", _html({"@type": "Article"}), _html(_rezept(recipeIngredient=[])), _html(_rezept(recipeIngredient="x")), _html("[" * 100000), '<script type="application/ld+json">{'):
        assert rezept(nichts) is None


def test_zeilen() -> None:
    assert [zeile(x) for x in ("1 Zwiebel(n), rot", "2 Dose/n Tomaten", "3 Ei(er)", "etwas\u00a0Öl", "250 g <b>Mehl</b>", None)] \
        == ["1 Zwiebel, rot", "2 Dosen Tomaten", "3 Eier", "Öl", "250 g Mehl", ""]
    assert [portionen(x) for x in (4, "4-6 Personen", ["Blech", "für 2 Personen"], "12 Stück", "999", None, True)] == [4, 4, 2, None, None, None, None]


@pytest.mark.parametrize("url", ["", "chefkoch.de/x", "ftp://example.org/x", "file:///etc/passwd", "http://localhost/x", "http://homeassistant:8123/", "https://example.org:8123/",
                                 "http://192.168.1.1/", "http://8.8.8.8/", "http://[::1]/", "https://a:b@example.org/", "https://example.org/" + "x" * 500, "http://["])
def test_adresse_abgelehnt(url) -> None:
    with pytest.raises(LinkError):
        adresse(url)


def test_im_internet() -> None:
    assert im_internet("93.184.215.14") and im_internet("2606:4700::1111")
    for ip in ("127.0.0.1", "10.0.0.1", "192.168.1.5", "172.16.0.1", "169.254.169.254", "100.64.0.1", "0.0.0.0", "224.0.0.1", "::1", "fe80::1%eth0", "fd00::1",
               "::ffff:192.168.1.5", "2002:c0a8:0105::1", "64:ff9b::c0a8:105", "x"):
        assert not im_internet(ip), ip


async def test_aufloesung() -> None:
    dns, ziel = NurInternet(), lambda *ips: [{"hostname": "x", "host": i, "port": 443, "family": 2, "proto": 0, "flags": 0} for i in ips]
    with patch.object(dns._dns, "resolve", AsyncMock(return_value=ziel("192.168.1.5", "93.184.215.14"))):
        assert [r["host"] for r in await dns.resolve("x")] == ["93.184.215.14"]
    with patch.object(dns._dns, "resolve", AsyncMock(return_value=ziel("192.168.1.5"))), pytest.raises(OSError, match="nicht im Internet"):
        await dns.resolve("x")


@pytest.mark.parametrize(("pfad", "text"), [("/gut", None), ("/weiter", None), ("/intern", "kein Link"), ("/kreis", "zu oft"), ("/gesperrt", "erlaubt den Abruf nicht"), ("/weg", "kein Rezept mehr")])
async def test_laden(pfad, text, socket_enabled) -> None:
    """Echter Abruf gegen einen Testserver; nur die Verbindung wird dorthin umgebogen, Prüfung und Weiterleitungen laufen echt."""
    def umleiten(ziel):
        async def antwort(_):
            raise web.HTTPFound(ziel)
        return antwort

    async def gut(_):
        return web.Response(text=_html(_rezept()), content_type="text/html")

    async def gesperrt(_):
        return web.Response(status=403)

    app = web.Application()
    app.add_routes([web.get("/gut", gut), web.get("/weiter", umleiten("/gut")), web.get("/intern", umleiten("http://192.168.1.1/")), web.get("/kreis", umleiten("/kreis")), web.get("/gesperrt", gesperrt)])
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]

    class Dorthin(NurInternet):
        async def resolve(self, host, port_=0, family=0):
            return [{"hostname": host, "host": "127.0.0.1", "port": port, "family": 2, "proto": 0, "flags": 0}]

    try:
        with patch("custom_components.haus_visualisierung.rezeptlink.NurInternet", Dorthin):
            if text is None:
                assert rezept(await laden(f"http://rezepte.example.org{pfad}"))["portions"] == 4
            else:
                with pytest.raises(LinkError, match=text):
                    await laden(f"http://rezepte.example.org{pfad}")
    finally:
        await runner.cleanup()


async def test_heimnetz_nicht_erreichbar(socket_enabled) -> None:
    """Ein Name, der auf eine interne Adresse zeigt, wird nicht verbunden."""
    intern = [{"hostname": "x", "host": "127.0.0.1", "port": 80, "family": 2, "proto": 0, "flags": 0}]
    with patch("aiohttp.resolver.ThreadedResolver.resolve", AsyncMock(return_value=intern)), pytest.raises(LinkError, match="nicht erreichbar"):
        await laden("http://rezepte.example.org/")


def _feed(*items) -> str:
    """Aufbau wie im echten Feed: Foto als HTML in der Beschreibung, dahinter „Art - Kurztext“."""
    return '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Chefkoch.de: Rezepte des Tages</title>' + "".join(
        f'<item><title>{n}</title><link>{u}</link><description><![CDATA[<img src="https://img.chefkoch-cdn.de/rezepte/1/crop-960x540/x.jpg" class="webfeedsFeaturedVisual"/>{text}]]></description>'
        f"<pubDate>{format_datetime(datetime.now(UTC) - timedelta(days=t))}</pubDate></item>" for n, u, text, t in items) + "</channel></rss>"


CK = "https://www.chefkoch.de/rezepte/1/x.html"


def test_feed() -> None:
    l = tagesrezepte(_feed(("Gestern", CK, "Vegan - vegan", 1), ("K&#228;se &amp; Lauch", CK, "Vegetarisch - Super schnell", 0), ("Fremd", "https://chefkoch.de.example.org/", "Klassisch", 0), ("Alt", CK, "Klassisch", 30)))
    assert l == [{"name": "Käse & Lauch", "url": CK, "bild": "https://img.chefkoch-cdn.de/rezepte/1/crop-960x540/x.jpg", "art": "Vegetarisch", "info": "Super schnell", "veg": True},
                 {"name": "Gestern", "url": CK, "bild": l[0]["bild"], "art": "Vegan", "info": "", "veg": True}]
    gut = _feed(("X", CK, "Klassisch", 0))
    assert tagesrezepte(gut.replace("img.chefkoch-cdn.de", "example.org"))[0]["bild"] == ""
    for nichts in (_feed(("X", "javascript:alert(1)", "", 0)), _feed(), "<html>", "", "<!DOCTYPE x [<!ENTITY a 'b'>]>" + gut, gut.replace("pubDate", "x")):
        assert tagesrezepte(nichts) == []


async def test_feed_sparsam() -> None:
    """Sechs Stunden eine Abfrage, auch wenn sie fehlschlägt."""
    for antwort, n in (({"return_value": _feed(("A", CK, "", 0))}, 1), ({"side_effect": LinkError("x")}, 0)):
        tag = Tagesrezepte()
        with patch("custom_components.haus_visualisierung.rezeptlink.laden", AsyncMock(**antwort)) as ruf:
            assert len(await tag.async_get()) == n and len(await tag.async_get()) == n and ruf.await_count == 1


async def test_befehl(hass: HomeAssistant, hass_ws_client) -> None:
    await _setup(hass)
    ws = await hass_ws_client(hass)
    pfad = "custom_components.haus_visualisierung.rezeptlink.laden"
    with patch(pfad, AsyncMock(return_value=_html(_rezept()))):
        await ws.send_json_auto_id({"type": f"{DOMAIN}/rezept_link", "url": LINK})
        r = await ws.receive_json()
    assert r["success"] and r["result"]["ings"][0] == "300 g Linsen"
    with patch(pfad, AsyncMock(return_value=_feed(("A", CK, "", 0)))):
        await ws.send_json_auto_id({"type": f"{DOMAIN}/tagesrezepte"})
        assert (await ws.receive_json())["result"]["items"][0]["name"] == "A"
    with patch(pfad, AsyncMock(return_value="<html></html>")):
        await ws.send_json_auto_id({"type": f"{DOMAIN}/rezept_link", "url": LINK})
        r = await ws.receive_json()
    assert not r["success"] and "kein lesbares Rezept" in r["error"]["message"]
