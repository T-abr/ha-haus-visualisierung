"""Hausbaukasten: Beschreibung prüfen, Fotos ablegen und ausliefern, Auswertung durch eine KI (pytest tests/backend).

Das Haus ist erfunden: Echte Hausfotos und Maße gehören nicht ins öffentliche Repository.
"""
import copy
import io
import os
import re
import time
from pathlib import Path

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.setup import async_setup_component
from test_push import _setup

from custom_components.haus_visualisierung import hausbau
from custom_components.haus_visualisierung.const import DEFAULT_LAYOUT, DOMAIN
from custom_components.haus_visualisierung.hausbau import cleanup, default_hausbau, foto_dir, ki_ergebnis, ki_struktur, sanitize_hausbau
from custom_components.haus_visualisierung.store import sanitize

FOTO = "foto-0123456789ab.jpg"
UPLOAD, ABRUF = f"/api/{DOMAIN}/hausfoto_upload", f"/api/{DOMAIN}/hausfoto"


def _jpg(farbe: str = "white") -> bytes:
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (400, 300), farbe).save(buf, "JPEG")
    return buf.getvalue()


def test_vorgabe() -> None:
    """Vorgabe in const.py und hier gleich; Unsinn ergibt die Vorgabe."""
    assert DEFAULT_LAYOUT["hausbau"] == default_hausbau()
    for unsinn in (None, [], "x", {"farben": 3, "teile": "a", "umgebung": [], "blick": 1, "fotos": {}}):
        assert sanitize_hausbau(unsinn) == default_hausbau()
    assert sanitize({})["hausbau"] == default_hausbau()


def test_paket_nur_vollstaendig():
    # Kennung und Fingerabdruck gehören zusammen; Halbes oder Falsches fällt weg
    gut = {"id": "0123456789ab", "stand": "89abcdef"}
    assert sanitize_hausbau({"paket": {**gut, "x": 1}})["paket"] == gut
    for schlecht in ({"id": gut["id"]}, {**gut, "stand": "../x"}, {**gut, "id": 5}, "x", None):
        assert sanitize_hausbau({"paket": schlecht})["paket"] == {"id": "", "stand": ""}


def test_pruefen() -> None:
    """Bekanntes bleibt, Unbekanntes fliegt raus, Zahlen werden begrenzt."""
    roh = {
        "neigung": 38, "traufe": 4.123, "ueberstand": 9, "wand": -1, "pult_um": 1, "rechteck": True, "fassade": "klinker", "eindeckung": "gold",
        "farben": {"dach": "#ABCDEF", "fassade": "rot", "zaun": "#000000"},
        "teile": [{"k": "gaube", "x": 1, "y": 2}, {"k": "ufo", "x": float("nan"), "y": 999, "b": 50}, "x"],
        "pv": [{"x": 1, "y": 1, "reihen": 3.4, "spalten": 99, "quer": True}],
        "anbauten": [{"k": "carport", "x": 5, "y": 0, "r": -90, "dach": "pult"}],
        "autos": [{"id": "auto1", "name": "  ", "farbe": "#112233"}, {"id": "auto1"}, {"id": "../x"}],
        "umgebung": {"strasse": "r", "baeume": False}, "blick": {"az": 1.23456, "el": 9, "d": 20},
        "fotos": [{"img": FOTO, "w": 1600, "h": 1200, "pts": {"b0": [10, 5000], "x": [1, 2], "t1": [1]}, "cam": [1, 2, 3, 4, 5, 6, 0.5]},
                  {"img": "../../secrets.yaml"}, {"img": "foto-0123456789ab.svg"}, {"img": FOTO, "cam": [1, 2]}],
        "fremd": 1,
    }
    h = sanitize_hausbau(roh)
    assert set(h) == set(default_hausbau())
    assert (h["neigung"], h["traufe"], h["ueberstand"], h["wand"], h["pult_um"], h["rechteck"]) == (38, 4.12, 2, 0, False, True)
    assert (h["fassade"], h["eindeckung"], h["farben"]["dach"], h["farben"]["fassade"]) == ("klinker", "ziegel", "#abcdef", default_hausbau()["farben"]["fassade"])
    assert "zaun" not in h["farben"]
    assert h["teile"] == [{"k": "gaube", "x": 1, "y": 2, "b": 2, "h": 1.5}, {"k": "fenster", "x": 0, "y": 60, "b": 8, "h": 1.18}]
    assert h["pv"] == [{"x": 1, "y": 1, "reihen": 3, "spalten": 30, "quer": True}]
    assert h["anbauten"] == [{"k": "carport", "x": 5, "y": 0, "b": 3.2, "t": 5.5, "h": 2.5, "r": 270, "dach": "pult"}]
    assert [(a["id"], a["name"], a["typ"], a["farbe"]) for a in h["autos"]] == [("auto1", "Auto", "kombi", "#112233")]
    assert h["umgebung"] == {"strasse": "r", "weg": True, "baeume": False, "hecke": True, "nachbarn": True}
    assert h["blick"] == {"az": 1.235, "el": 1.5, "d": 20, "x": 0, "y": 0, "z": 0}
    assert h["fotos"] == [{"img": FOTO, "w": 1600, "h": 1200, "pts": {"b0": [10, 2000]}, "cam": [1, 2, 3, 4, 5, 6, 0.5]},
                          {"img": FOTO, "w": 1600, "h": 1200, "pts": {}}]
    # Was gespeichert wurde, kommt unverändert wieder heraus
    assert sanitize_hausbau(copy.deepcopy(h)) == h


def test_innen() -> None:
    """Etagen von innen: nur Bekanntes, leere Einträge fallen weg."""
    h = sanitize_hausbau({"innen": {
        "blick": {"az": 0.61234, "el": 0.9, "d": 20},
        "etagen": {
            "eg": {
                "wohnzimmer": {"art": "wohnen", "boden": "lava", "moebel": [{"k": "sofa", "x": 1.234, "y": -2, "r": -90}, {"k": "ufo"}, {"k": ["sofa"]}, "x"]},
                "kuche": {"art": ["x"], "boden": "stein", "fremd": 1}, "flur": {"art": "unsinn"}, "frei0": {"moebel": []}, "../x": {"art": "bad"}},
            "og": {"bad": {}}, "../y": {"bad": {"art": "bad"}}, "kg": 3}}})
    assert h["innen"] == {"blick": {"az": 0.612, "el": 0.9}, "etagen": {"eg": {
        "wohnzimmer": {"art": "wohnen", "moebel": [{"k": "sofa", "x": 1.23, "y": -2, "b": 2.2, "t": 0.95, "r": 270}]},
        "kuche": {"boden": "stein"}, "frei0": {"moebel": []}}}}
    assert sanitize_hausbau(copy.deepcopy(h)) == h
    for unsinn in (None, [], {"etagen": []}, {"blick": 3, "etagen": {"eg": []}}, {"blick": {"el": "x"}}):
        assert sanitize_hausbau({"innen": unsinn})["innen"] == default_hausbau()["innen"]


def test_innen_wie_im_panel() -> None:
    """Raumarten, Böden und Möbel heißen im Panel und hier gleich, sonst ginge beim Speichern etwas verloren."""
    js = (Path(hausbau.__file__).parent / "frontend" / "modules" / "hausbau-innen.js").read_text(encoding="utf-8")

    def block(name: str) -> str:
        return re.search(rf"^const {name} = (?:\[|\{{)\n?(.*?)(?:\]|\}});$", js, re.M | re.S).group(1)

    assert set(re.findall(r'\["(\w+)", "', block("ARTEN"))) == set(hausbau.RAUMARTEN)
    assert set(re.findall(r'\["(\w+)", "', block("BOEDEN"))) == set(hausbau.BOEDEN)
    assert set(re.findall(r'(\w+): \["', block("MOEBEL"))) == set(hausbau.MOEBEL)


def test_aufraeumen(tmp_path) -> None:
    """Nicht mehr genannte Fotos werden gelöscht, frisch hochgeladene bleiben."""
    weg, neu = "foto-aaaaaaaaaaaa.jpg", "foto-bbbbbbbbbbbb.jpg"
    for n in (FOTO, weg, neu):
        (tmp_path / n).write_bytes(b"x")
    for n in (FOTO, weg):
        os.utime(tmp_path / n, (0, time.time() - 30 * 86400))
    cleanup(tmp_path, {"hausbau": {"fotos": [{"img": FOTO}]}})
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted([FOTO, neu])


def test_ki_antwort() -> None:
    """Nur Gültiges aus der Antwort der KI kommt ins Panel."""
    voll = {"dachform": "sattel", "neigung": 38.04, "traufhoehe": 3.2, "eindeckung": "stroh", "fassade": "putz", "farbe_dach": "#8C3F2C", "farbe_tor": "weiß",
            "anbau": "garage", "anbau_seite": "links", "pv_seite": "vorn", "pv_reihen": 2, "pv_spalten": 6.0,
            "fenster": "1; fenster; 100; 200; 150; 260\nFoto 2; Haustuer; 10,5; 20; 30; 90\n3; fenster; 1; 1; 2; 2\n1; fenster; 9; 1; 2; 2\nkeine Ahnung\n1; ufo; 1; 1; 2; 2"}
    assert ki_ergebnis(voll, 2) == {
        "dachform": "sattel", "neigung": 38, "traufe": 3.2, "fassade": "putz", "farben": {"dach": "#8c3f2c"}, "anbau": {"k": "garage", "seite": "links"},
        "pv": {"seite": "vorn", "reihen": 2, "spalten": 6},
        "fenster": [{"foto": 0, "k": "fenster", "box": [100, 200, 150, 260]}, {"foto": 1, "k": "haustuer", "box": [10.5, 20, 30, 90]}]}
    assert ki_ergebnis({"dachform": None, "neigung": 0, "anbau": "keine", "pv_seite": "vorn", "fenster": None, "farbe_dach": 5}, 2) == {}
    with pytest.raises(HomeAssistantError):
        ki_ergebnis("Das ist ein schönes Haus.", 1)
    assert "fenster" in {str(k) for k in ki_struktur().schema}


async def test_fotos(hass: HomeAssistant, hass_client, hass_client_no_auth, hass_read_only_access_token, tmp_path) -> None:
    """Hochladen und Abrufen nur für Administratoren, nur Bilder."""
    hass.config.config_dir = str(tmp_path)
    await _setup(hass)
    client, gast = await hass_client(), await hass_client_no_auth()
    r = await client.post(UPLOAD, data=_jpg())
    res = await r.json()
    assert r.status == 200 and (res["w"], res["h"]) == (400, 300) and (foto_dir(hass) / res["name"]).is_file()
    r = await client.get(f"{ABRUF}/{res['name']}")
    assert r.status == 200 and r.headers["Content-Type"] == "image/jpeg" and "private" in r.headers["Cache-Control"]
    assert (await client.get(f"{ABRUF}/{FOTO}")).status == 404
    assert (await client.get(f"{ABRUF}/..%2F..%2Fsecrets.yaml")).status in (400, 404)
    for falsch in (b"kein Bild", b"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 9 9'></svg>"):
        assert (await client.post(UPLOAD, data=falsch)).status == 400
    lesen = {"Authorization": f"Bearer {hass_read_only_access_token}"}
    assert (await gast.get(f"{ABRUF}/{res['name']}")).status == 401 and (await gast.post(UPLOAD, data=_jpg())).status == 401
    assert (await gast.get(f"{ABRUF}/{res['name']}", headers=lesen)).status == 401 and (await gast.post(UPLOAD, data=_jpg(), headers=lesen)).status == 401


async def test_ki_ohne_dienst(hass: HomeAssistant, hass_ws_client) -> None:
    """Ohne AI Task eine verständliche Meldung; fremde Dateinamen und Entitäten werden abgelehnt."""
    await _setup(hass)
    ws = await hass_ws_client(hass)
    await ws.send_json_auto_id({"type": f"{DOMAIN}/hausbau_ki", "fotos": [FOTO], "entity_id": "ai_task.test"})
    r = await ws.receive_json()
    assert not r["success"] and r["error"]["code"] == "keine_ki"
    for falsch in ({"fotos": ["../secrets.yaml"]}, {"fotos": []}, {"fotos": [FOTO] * 5}, {"entity_id": "light.test"}):
        await ws.send_json_auto_id({"type": f"{DOMAIN}/hausbau_ki", "fotos": [FOTO], "entity_id": "ai_task.test", **falsch})
        assert (await ws.receive_json())["error"]["code"] == "invalid_format"


async def test_ki_mit_dienst(hass: HomeAssistant, hass_client, hass_ws_client, tmp_path) -> None:
    """Über das echte AI Task mit erfundener Entität: Fotos kommen als Anhang an, die Antwort geprüft zurück."""
    from homeassistant.components import ai_task
    from homeassistant.helpers.entity_component import DATA_INSTANCES

    hass.config.config_dir = str(tmp_path)
    await _setup(hass)
    assert await async_setup_component(hass, "homeassistant", {}) and await async_setup_component(hass, "ai_task", {})
    await hass.async_block_till_done()
    aufgaben = []

    class Ki(ai_task.AITaskEntity):
        _attr_name = "Test"
        _attr_unique_id = "test"
        _attr_supported_features = ai_task.AITaskEntityFeature.GENERATE_DATA | ai_task.AITaskEntityFeature.SUPPORT_ATTACHMENTS
        antwort: object = {"dachform": "walm", "neigung": 30, "farbe_dach": "#333333"}

        async def _async_generate_data(self, task, chat_log):
            aufgaben.append(task)
            return ai_task.GenDataTaskResult(conversation_id=chat_log.conversation_id, data=self.antwort)

    ki = Ki()
    await hass.data[DATA_INSTANCES]["ai_task"].async_add_entities([ki])
    name = (await (await (await hass_client()).post(UPLOAD, data=_jpg())).json())["name"]
    ws = await hass_ws_client(hass)

    async def frage(foto: str) -> dict:
        await ws.send_json_auto_id({"type": f"{DOMAIN}/hausbau_ki", "fotos": [foto], "entity_id": ki.entity_id})
        return await ws.receive_json()

    r = await frage(name)
    assert r["success"] and r["result"] == {"dachform": "walm", "neigung": 30, "farben": {"dach": "#333333"}}
    assert [(a.path, a.mime_type) for a in aufgaben[0].attachments] == [(foto_dir(hass) / name, "image/jpeg")] and aufgaben[0].structure is not None
    # Foto fehlt bzw. Antwort ohne Felder: Fehler statt Absturz
    r = await frage(FOTO)
    assert not r["success"] and r["error"]["code"] == "ki_fehler" and len(aufgaben) == 1
    ki.antwort = "Ein Haus"
    assert (await frage(name))["error"]["code"] == "ki_fehler"
