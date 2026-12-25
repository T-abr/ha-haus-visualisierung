"""Grundriss je Etage: Layout prüfen, Bilder hochladen, ausliefern und aufräumen (pytest tests/backend)."""
import io
import os
import time

from homeassistant.core import HomeAssistant
from test_push import _setup

from custom_components.haus_visualisierung.const import DEFAULT_LAYOUT, DOMAIN
from custom_components.haus_visualisierung.grundriss import FEATURES, cleanup, default_grundriss, img_dir, sanitize_grundriss
from custom_components.haus_visualisierung.store import sanitize

SVG = b'<?xml version="1.0"?><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 500"><rect width="800" height="500"/></svg>'


def test_measures() -> None:
    """Maßstab, Raumhöhe und Fenster: begrenzt, Unbrauchbares entfällt, ohne Angaben kein Schlüssel."""
    room = [{"area": "flur", "pts": [[0, 0], [900, 0], [900, 600]]}]
    f = sanitize_grundriss({"floors": {
        "eg": {"rooms": room, "scale": {"a": [0, 0], "b": [1200, 0], "m": 10.804}, "rh": 2.456,
               "windows": [{"x": 100.04, "y": -3, "k": "tor", "b": 99, "h": 2.104, "u": 0, "e": "binary_sensor.tor"},
                           {"x": 5, "y": 5, "k": "luke", "e": "light.x"}, {"x": 6, "y": 6, "e": "binary_sensor.tor"}, "x"]},
        "og": {"rooms": room, "scale": {"a": [0, 0], "b": [1, 0], "m": 5}, "rh": 0.5, "windows": {"x": 1}},   # Linie zu kurz
        "kg": {"rooms": room, "scale": {"a": [0, 0], "b": "x", "m": 5}, "rh": True},
        "dg": {"rooms": room, "scale": {"a": [0, 0], "b": [500, 0], "m": 0}},
    }})["floors"]
    assert f["eg"]["scale"] == {"a": [0, 0], "b": [1000, 0], "m": 10.8} and f["eg"]["rh"] == 2.46
    assert f["eg"]["windows"] == [{"x": 100, "y": 0, "k": "tor", "b": 10, "h": 2.1, "u": 0, "e": "binary_sensor.tor"},
                                  {"x": 5, "y": 5, "k": "fenster", "b": 1.2, "h": 1.4, "u": 0},
                                  {"x": 6, "y": 6, "k": "fenster", "b": 1.2, "h": 1.4, "u": 0}]
    for k in ("og", "kg", "dg"):
        assert not {"scale", "rh", "windows"} & set(f[k])


def test_doors() -> None:
    """Innentüren und Treppen: Maße nur, wenn gesetzt; Unbrauchbares entfällt."""
    f = sanitize_grundriss({"floors": {"eg": {"rooms": [{"area": "flur", "pts": [[0, 0], [900, 0], [900, 600]]}], "doors": [
        {"x": 10, "y": 20}, {"x": 10, "y": 20, "b": 1.604, "o": True, "s": 2, "f": "u", "r": 90}, {"x": 1, "y": 2, "b": 0.1, "o": "ja", "s": 9},
        {"x": 5, "y": 5, "k": "treppe"}, {"x": 5, "y": 5, "k": "treppe", "f": "wendel", "b": 1.8, "t": 1.8, "r": -90, "o": True},
        {"x": 5, "y": 5, "k": "treppe", "f": "leiter", "t": 0.2, "r": True}]}}})["floors"]["eg"]["doors"]
    assert f == [{"x": 10, "y": 20}, {"x": 10, "y": 20, "b": 1.6, "o": True, "s": 2}, {"x": 1, "y": 2},
                 {"x": 5, "y": 5, "k": "treppe"}, {"x": 5, "y": 5, "k": "treppe", "f": "wendel", "b": 1.8, "t": 1.8, "r": 270},
                 {"x": 5, "y": 5, "k": "treppe"}]


def _png(w: int, h: int) -> bytes:
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (w, h), "white").save(buf, "PNG")
    return buf.getvalue()


def test_sanitize() -> None:
    """Unbekanntes fliegt raus, Punkte und Geräte werden begrenzt, leere Etagen entfallen."""
    g = sanitize_grundriss({
        "temp_color": False,
        "floors": {
            "eg": {"img": "eg-0123456789ab.svg", "w": 800, "h": 500, "look": "invert", "x": 1,
                   "rooms": [{"area": "wohnzimmer", "pts": [[0, 0], [900, 0], [900, -5], [0, 500.04]]},
                             {"area": "wohnzimmer", "pts": [[1, 1], [2, 2], [3, 3]]},       # doppelt
                             {"area": "kuche", "pts": [[0, 0], [1, 1]]},                     # zu wenig Ecken
                             {"area": "../x", "pts": [[0, 0], [1, 1], [2, 2]]}],
                   "items": [{"e": "light.decke", "x": 900, "y": 20.04}, {"e": "light.decke", "x": 1, "y": 1},   # doppelt
                             {"e": "kein-entity", "x": 1, "y": 1}, {"e": "camera.flur"}, "x"],
                   "doors": [{"x": 400.04, "y": 900}, "x", {"y": 3, "k": "treppe"}, {"x": 5, "y": 5, "k": "fenster"}],
                   "walls": [900, 480.04, 40, 10]},
            "og": {"img": "../geheim.svg", "rooms": []},                                    # leer → weg
            "kg": {"img": "", "look": "bunt", "w": "x", "walls": [0, 0, 5, 5], "rooms": [{"area": "keller", "pts": [[0, 0], [10, 0], [10, 10]]}]},
            "../böse": {"rooms": [{"area": "a", "pts": [[0, 0], [1, 0], [1, 1]]}]},
        },
    })
    assert g["temp_color"] is False and set(g["floors"]) == {"eg", "kg"}
    eg = g["floors"]["eg"]
    assert eg == {"img": "eg-0123456789ab.svg", "w": 800, "h": 500, "look": "invert",
                  "rooms": [{"area": "wohnzimmer", "pts": [[0, 0], [800, 0], [800, 0], [0, 500]]}],
                  "items": [{"e": "light.decke", "x": 800, "y": 20}, {"e": "camera.flur", "x": 0, "y": 0}],
                  "doors": [{"x": 400, "y": 500}, {"x": 0, "y": 3, "k": "treppe"}, {"x": 5, "y": 5}],
                  "walls": [40, 10, 800, 480]}
    assert g["floors"]["kg"]["items"] == [] and g["floors"]["kg"]["doors"] == []
    assert "walls" not in g["floors"]["kg"]                                                  # zu klein
    assert g["floors"]["kg"]["look"] == "dim" and (g["floors"]["kg"]["w"], g["floors"]["kg"]["h"]) == (1000, 700)
    assert sanitize({})["grundriss"] == default_grundriss() == DEFAULT_LAYOUT["grundriss"]
    # Schalter der Erweiterungen: nur echte Wahrheitswerte, Rest bleibt an
    sw = sanitize_grundriss({"spur": False, "drei_d": "nein", "fluss": 0})
    assert sw["spur"] is False and all(sw[k] is True for k in FEATURES if k != "spur")
    # Dach der 3D-Ansicht: Form nur aus der Liste, Drehen nur als Wahrheitswert
    assert (sw["dach_form"], sw["dach_dreh"]) == ("sattel", False)
    d = sanitize_grundriss({"dach_form": "walm", "dach_dreh": True})
    assert (d["dach_form"], d["dach_dreh"]) == ("walm", True)
    assert sanitize_grundriss({"dach_form": "kuppel", "dach_dreh": 1})["dach_form"] == "sattel"
    # Dachstil: Glas (Standard) oder Bauplan
    assert sw["dach_stil"] == "glas" and sanitize_grundriss({"dach_stil": "plan"})["dach_stil"] == "plan"
    assert sanitize_grundriss({"dach_stil": "ziegel"})["dach_stil"] == "glas"
    # Dachboden: Bereichs-ID oder leer
    assert sw["dachboden"] == "" and sanitize_grundriss({"dachboden": "dachboden"})["dachboden"] == "dachboden"
    assert sanitize_grundriss({"dachboden": "x y"})["dachboden"] == "" and sanitize_grundriss({"dachboden": 3})["dachboden"] == ""
    # PV auf dem Dach: Norden nur in 90°-Schritten, Fläche je String aus der Liste (aufgefüllt), kWp begrenzt
    assert (sw["nord"], sw["pv_seite"], sw["pv_kwp"]) == (0, ["auto"] * 4, 0)
    pv = sanitize_grundriss({"nord": 90, "pv_seite": ["w", "dach", "s"], "pv_kwp": 9.84})
    assert (pv["nord"], pv["pv_seite"], pv["pv_kwp"]) == (90, ["w", "auto", "s", "auto"], 9.8)
    pv = sanitize_grundriss({"nord": 45, "pv_seite": ["o"], "pv_kwp": 500})
    assert (pv["nord"], pv["pv_seite"], pv["pv_kwp"]) == (0, ["o", "auto", "auto", "auto"], 100)
    assert sanitize_grundriss({"nord": True, "pv_kwp": "9"})["nord"] == 0
    assert sanitize({"grundriss": {"floors": {"eg": eg}}})["grundriss"]["floors"]["eg"] == eg
    assert sanitize({"overview_style": "grundriss"})["overview_style"] == "grundriss"
    # Karte des Saugroboters: nur image-Entitäten, Lage auf die Etage begrenzt, Deckkraft 0,1…1
    room = [{"area": "flur", "pts": [[0, 0], [10, 0], [10, 10]]}]
    sm = sanitize_grundriss({"floors": {"eg": {"w": 1000, "h": 700, "rooms": room,
                                               "smap": {"e": "image.robbi_karte", "cx": 1200, "cy": 350.04, "s": 5, "r": 400, "o": 0}}}})
    assert sm["floors"]["eg"]["smap"] == {"e": "image.robbi_karte", "cx": 1000, "cy": 350, "s": 50, "r": 180, "o": 0.1}
    sm = sanitize_grundriss({"floors": {"eg": {"w": 1000, "h": 700, "rooms": room, "smap": {"e": "image.robbi_karte"}}}})
    assert sm["floors"]["eg"]["smap"] == {"e": "image.robbi_karte", "cx": 500, "cy": 350, "s": 1000, "r": 0, "o": 0.8}
    for bad in ({"e": "camera.flur"}, {"e": "image.x; rm"}, "image.robbi", {"cx": 1}):
        assert "smap" not in sanitize_grundriss({"floors": {"eg": {"rooms": room, "smap": bad}}})["floors"]["eg"]


async def test_upload_and_serve(hass: HomeAssistant, hass_client, hass_admin_user) -> None:
    """Hochladen (Größe aus viewBox bzw. Bild), Ausliefern mit CSP, falsches Format, nur Admins."""
    await _setup(hass)
    client = await hass_client()
    url = f"/api/{DOMAIN}/grundriss_upload/eg"
    resp = await client.post(url, data=SVG)
    res = await resp.json()
    assert resp.status == 200 and res["name"].startswith("eg-") and res["name"].endswith(".svg") and (res["w"], res["h"]) == (800, 500)
    got = await client.get(f"/api/{DOMAIN}/grundriss/{res['name']}")
    assert got.status == 200 and await got.read() == SVG
    assert got.headers["Content-Type"] == "image/svg+xml" and "default-src 'none'" in got.headers["Content-Security-Policy"]

    resp = await client.post(url, data=_png(40, 20))                 # zu klein → auf 100 px hochgerechnet
    res = await resp.json()
    assert res["name"].endswith(".png") and (res["w"], res["h"]) == (200, 100)
    assert (await client.get(f"/api/{DOMAIN}/grundriss/{res['name']}")).headers["Content-Type"] == "image/png"

    # Große Bilder kommen vollständig an (die Anfrage trifft in vielen Teilen ein)
    big = _png(300, 200) + os.urandom(3 * 1024 * 1024)
    res = await (await client.post(url, data=big)).json()
    assert await (await client.get(f"/api/{DOMAIN}/grundriss/{res['name']}")).read() == big
    assert (await client.post(url, data=b"x" * (8 * 1024 * 1024 + 1))).status == 413

    assert (await client.post(url, data=b"kein Bild")).status == 400
    assert (await client.post(f"/api/{DOMAIN}/grundriss_upload/..%2Fx", data=SVG)).status in (400, 404)
    assert (await client.get(f"/api/{DOMAIN}/grundriss/fehlt-0123456789ab.svg")).status == 404
    assert (await client.get(f"/api/{DOMAIN}/grundriss/..%2Fsecret.svg")).status in (400, 404)

    hass_admin_user.groups = []                                       # kein Admin mehr
    assert (await client.post(url, data=SVG)).status == 401


async def test_cleanup(hass: HomeAssistant) -> None:
    """Nicht genannte Bilder verschwinden erst nach einem Tag, genannte bleiben."""
    await _setup(hass)
    folder = img_dir(hass)
    await hass.async_add_executor_job(lambda: folder.mkdir(parents=True, exist_ok=True))
    names = ["eg-000000000001.svg", "eg-000000000002.svg", "eg-000000000003.svg"]
    for n in names:
        await hass.async_add_executor_job((folder / n).write_bytes, SVG)
    old = time.time() - 2 * 86400
    for n in names[:2]:
        os.utime(folder / n, (old, old))
    layout = {"grundriss": {"floors": {"eg": {"img": names[0]}}}}
    await hass.async_add_executor_job(cleanup, folder, layout)
    left = sorted(p.name for p in folder.iterdir() if p.name in names)
    assert left == [names[0], names[2]]
