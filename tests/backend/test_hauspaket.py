"""Hauspaket fürs Design „3D-Haus“: Beschreibung prüfen, ZIP hochladen, ausliefern, aufräumen (pytest tests/backend).

Das Beispielhaus ist frei erfunden: Echte Hausbilder und Grundrisse gehören nicht ins öffentliche Repository.
"""
import copy
import io
import json
import os
import shutil
import time
import zipfile

import pytest
from homeassistant.core import HomeAssistant
from test_push import _setup

from custom_components.haus_visualisierung.const import DEFAULT_LAYOUT, DOMAIN
from custom_components.haus_visualisierung.hauspaket import PaketFehler, bildnamen, cleanup, paket_dir, pruefe_haus
from custom_components.haus_visualisierung.store import sanitize

HAUS = {
    "format": 1, "name": "Beispielhaus", "stand": "2026-12-24",
    "etagen": [{"id": "eg", "name": "Erdgeschoss", "w": 400, "h": 300, "bilder": {"abend": "eg.png", "tag": "eg-tag.png"}, "boden": "eg-boden.webp",
                "raeume": [{"id": "wohn", "name": "Wohnzimmer", "x": 100, "y": 90, "flaechen": [[[10, 10], [200, 10], [200, 150]]],
                            "licht": {"bilder": {"abend": "eg-wohn.webp"}, "x": 10, "y": 10, "w": 190, "h": 140}},
                           {"id": "flur", "x": 300, "y": 200}]}],
    "aussen": {"wand": {"w": 640, "h": 400, "bilder": {"abend": "haus.jpg"}, "raeume": [{"id": "wohn", "x": 90, "y": 80}],
                        "autos": [{"id": "auto1", "name": "Auto", "x": 500, "y": 300,
                                   "ebene": {"bilder": {"abend": "auto.png"}, "x": 450, "y": 260, "w": 120, "h": 80}}],
                        "rollos": [{"id": "wohn", "name": "Terrassentür", "raum": "wohn", "ecken": [[10, 10], [60, 12], [60, 90], [10, 88]],
                                    "ebene": {"bilder": {"tag": "rollo.webp"}, "x": 5, "y": 5, "w": 60, "h": 90}},
                                   {"id": "bad", "ecken": [[1, 1], [2, 1], [2, 2]]}, {"id": "wohn", "ecken": [[1, 1], [2, 1], [2, 2], [1, 2]]}],
                        "punkte": [{"art": "kamera", "name": "Einfahrt", "x": 20, "y": 30, "blick": [[20, 30], [0, 400], [9999, 400]]},
                                   {"art": "tuer", "x": 5, "y": 5, "blick": [[1, 1], [2, 2], [3, 1]]}, {"art": "ufo", "x": 1, "y": 1}]}},
}


def _bild(name: str) -> bytes:
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (8, 6), "white").save(buf, {"png": "PNG", "jpg": "JPEG", "webp": "WEBP"}[name.rsplit(".", 1)[1]])
    return buf.getvalue()


def _zip(haus=HAUS, ordner: str = "", ohne: str = "", **mehr: bytes) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(f"{ordner}haus.json", haus if isinstance(haus, (str, bytes)) else json.dumps(haus))
        for n in ("eg-boden.webp", "eg.png", "eg-tag.png", "eg-wohn.webp", "haus.jpg", "auto.png", "rollo.webp"):
            if n != ohne:
                z.writestr(ordner + n, mehr.get(n.split(".")[0], None) or _bild(n))
        z.writestr("../boese.png", _bild("x.png"))
        z.writestr(f"{ordner}notiz.txt", "nicht genannt")
    return buf.getvalue()


def test_beschreibung() -> None:
    """Bekanntes bleibt, Unbekanntes fliegt raus, Koordinaten werden begrenzt."""
    haus = pruefe_haus(copy.deepcopy(HAUS))
    eg, wand = haus["etagen"][0], haus["aussen"]["wand"]
    assert [r["name"] for r in eg["raeume"]] == ["Wohnzimmer", "flur"] and "licht" not in eg["raeume"][1]
    # Blickfeld nur bei Kameras
    assert wand["punkte"] == [{"art": "kamera", "name": "Einfahrt", "x": 20.0, "y": 30.0, "blick": [[20.0, 30.0], [0.0, 400.0], [640.0, 400.0]]},
                              {"art": "tuer", "name": "", "x": 5.0, "y": 5.0}] and wand["autos"][0]["ebene"]["w"] == 120
    assert eg["boden"] == "eg-boden.webp"
    assert "boden" not in pruefe_haus({**HAUS, "etagen": [{**HAUS["etagen"][0], "boden": "../boese.png"}]})["etagen"][0]
    assert bildnamen(haus) == {"eg-boden.webp", "eg.png", "eg-tag.png", "eg-wohn.webp", "haus.jpg", "auto.png", "rollo.webp"}
    # Rollos nur mit vier Ecken, jede Kennung einmal
    assert [(r["id"], r["raum"], r["ecken"][2]) for r in wand["rollos"]] == [("wohn", "wohn", [60.0, 90.0])]

    roh = copy.deepcopy(HAUS)
    roh["etagen"][0]["bilder"] = {"abend": "eg.png", "tag": "../eg.png", "nacht": "eg.svg", "mittag": "eg.png"}
    roh["etagen"][0]["raeume"] = [{"id": "a", "x": 9999, "y": -5, "flaechen": [[[1, 1], [2, 2]], "x"]}, {"id": "a", "x": 1, "y": 1},
                                  {"id": "B B", "x": 1, "y": 1}, {"id": "c", "x": float("nan"), "y": 1}, 7]
    roh["aussen"] = {"dach": HAUS["aussen"]["wand"], "handy": {"w": 0}}
    haus = pruefe_haus(roh)
    assert haus["etagen"][0]["bilder"] == {"abend": "eg.png"} and haus["aussen"] == {}
    assert haus["etagen"][0]["raeume"] == [{"id": "a", "name": "a", "x": 400.0, "y": 0, "flaechen": []}]

    for kaputt in ([], {}, {"format": 2}, {"format": 1}, {"format": 1, "etagen": [{"id": "eg", "w": 400, "h": 300}]}):
        with pytest.raises(PaketFehler):
            pruefe_haus(kaputt)


def test_bilder_morgen_und_wetter() -> None:
    """Neben Tag, Abend und Nacht auch Morgen und Tageszeit mit Wetter; andere Schlüssel fallen weg."""
    wand = {**HAUS["aussen"]["wand"], "bilder": {"tag": "tag.webp", "morgen": "morgen.webp", "tag_regen": "regen.webp", "nacht_schnee": "schnee.webp",
                                                 "tag_hagel": "hagel.webp", "morgen_regen": "x.webp", "abend_bedeckt": "../boese.webp"}}
    haus = pruefe_haus({**HAUS, "aussen": {"wand": wand}})
    assert haus["aussen"]["wand"]["bilder"] == {"tag": "tag.webp", "morgen": "morgen.webp", "tag_regen": "regen.webp", "nacht_schnee": "schnee.webp"}
    assert {"morgen.webp", "regen.webp", "schnee.webp"} <= bildnamen(haus) and "hagel.webp" not in bildnamen(haus)


def test_nahansichten_tonnen_effekt() -> None:
    """Räume aus der Nähe („nah“), Tonnen als Ebenen und der Musik-Effekt; Unbekanntes fällt weg."""
    ebene = {"bilder": {"abend": "x.webp"}, "x": 1, "y": 2, "w": 30, "h": 40}
    sicht = {"w": 640, "h": 400, "bilder": {"tag": "nah.webp"}, "raeume": [], "punkte": [{"art": "lautsprecher", "name": "Regal", "x": 10, "y": 20}, {"art": "ufo", "x": 1, "y": 1}]}
    haus = pruefe_haus({**HAUS, "nah": {"wohn": sicht, "A B": sicht}, "aussen": {
        "kalender": {**sicht, "tonnen": [{"art": "gelb", "ebene": ebene}, {"art": "gelb", "ebene": ebene}, {"art": "lila", "ebene": ebene}]},
        "musik": {**sicht, "effekt": {**ebene, "bilder": {"abend": "ringe.webp"}}}}})
    assert list(haus["nah"]) == ["wohn"] and [p["art"] for p in haus["nah"]["wohn"]["punkte"]] == ["lautsprecher"]
    assert [t["art"] for t in haus["aussen"]["kalender"]["tonnen"]] == ["gelb"] and haus["aussen"]["musik"]["effekt"]["w"] == 30
    assert {"nah.webp", "x.webp", "ringe.webp"} <= bildnamen(haus)


def test_jahreszeiten() -> None:
    """Herbst, Winter und Weihnachtsbeleuchtung: geprüft, ihre Bilder werden mit ausgepackt; im Layout nur gültige Tage und Entitäten."""
    roh = copy.deepcopy(HAUS)
    roh["aussen"]["wand"] |= {"jahr": {"herbst": {"tag": "h.webp", "tag_regen": "hr.webp", "mittag": "x.webp"}, "winter": {"tag": "../w.webp"}, "sommer": {"tag": "s.webp"}},
                              "weihnacht": {"bilder": {"abend": "kette.webp"}, "x": 1, "y": 2, "w": 30, "h": 40}}
    roh["aussen"]["wand"]["rollos"][0]["ebene"]["jahr"] = {"winter": {"tag": "rw.webp", "nacht": "../n.webp"}, "sommer": {"tag": "s.webp"}}
    haus = pruefe_haus(roh)
    assert haus["aussen"]["wand"]["rollos"][0]["ebene"]["jahr"] == {"winter": {"tag": "rw.webp"}} and "rw.webp" in bildnamen(haus)
    assert haus["aussen"]["wand"]["jahr"] == {"herbst": {"tag": "h.webp", "tag_regen": "hr.webp"}} and haus["aussen"]["wand"]["weihnacht"]["w"] == 30
    assert {"h.webp", "hr.webp", "kette.webp"} <= bildnamen(haus) and not {"s.webp", "x.webp"} & bildnamen(haus)
    raw = {"id": "", "jahr": {"an": False, "herbst": "09-25", "winter": "13-01", "ende": 5}, "weihnacht": {"von": "12-01", "an": "ja", "schalter": "switch.kette"}}
    paket = sanitize({"hauspaket": raw})["hauspaket"]
    assert paket["jahr"] == {"an": False, "herbst": "09-25"} and paket["weihnacht"] == {"von": "12-01", "schalter": "switch.kette"}
    assert "jahr" not in sanitize({"hauspaket": {"jahr": {"herbst": "x"}, "weihnacht": {"schalter": "kaputt"}}})["hauspaket"]


def test_layout() -> None:
    assert sanitize({})["hauspaket"] == DEFAULT_LAYOUT["hauspaket"] == {"id": "", "raeume": {}, "autos": {}, "rollos": {}}
    assert sanitize({"hauspaket": {"id": "0123456789ab", "raeume": {"wohn": "wohnzimmer", "x y": "a", "bad": "", "c": 3},
                                   "autos": {"auto1": {"soc": "sensor.akku", "da": "kaputt", "x": "sensor.y"}, "auto2": {"da": ""}, "a b": {"soc": "sensor.z"}},
                                   "rollos": {"wohn": "cover.wohnzimmer", "bad": "light.bad", "x y": "cover.x"}}})["hauspaket"] == {
        "id": "0123456789ab", "raeume": {"wohn": "wohnzimmer"}, "autos": {"auto1": {"soc": "sensor.akku"}}, "rollos": {"wohn": "cover.wohnzimmer"}}
    assert sanitize({"hauspaket": {"id": "../x", "raeume": [], "autos": 3, "rollos": []}})["hauspaket"] == {"id": "", "raeume": {}, "autos": {}, "rollos": {}}


async def test_hochladen_und_ausliefern(hass: HomeAssistant, hass_client, hass_client_no_auth, hass_admin_user) -> None:
    await _setup(hass)
    shutil.rmtree(paket_dir(hass), ignore_errors=True)                # der Testordner bleibt zwischen den Läufen stehen
    client, fremd = await hass_client(), await hass_client_no_auth()
    up, basis = f"/api/{DOMAIN}/hauspaket_upload", f"/api/{DOMAIN}/hauspaket"
    resp = await client.post(up, data=_zip())
    res = await resp.json()
    assert resp.status == 200 and res["haus"]["name"] == "Beispielhaus"
    ordner = paket_dir(hass) / res["id"]
    # nur Genanntes ausgepackt, nichts außerhalb, keine Reste
    assert sorted(p.name for p in ordner.iterdir()) == ["auto.png", "eg-boden.webp", "eg-tag.png", "eg-wohn.webp", "eg.png", "haus.jpg", "haus.json", "rollo.webp"]
    assert [p.name for p in paket_dir(hass).iterdir()] == [res["id"]] and not (paket_dir(hass).parent / "boese.png").exists()

    assert await (await client.get(f"{basis}/{res['id']}")).json() == res["haus"]
    bild = await client.get(f"{basis}/{res['id']}/eg.png")
    assert bild.status == 200 and await bild.read() == _bild("eg.png") and bild.headers["Cache-Control"].startswith("private")
    # mit einer älteren Version hochgeladen, die nicht alle Bilder kannte: ohne sie weiter, mit Hinweis; erneutes Hochladen ergänzt sie
    (ordner / "eg-tag.png").unlink()
    haus = await (await client.get(f"{basis}/{res['id']}")).json()
    assert haus["fehlt"] == 1 and haus["etagen"][0]["bilder"] == {"abend": "eg.png"} and haus["aussen"] == res["haus"]["aussen"]
    assert (await client.post(up, data=_zip())).status == 200 and await (await client.get(f"{basis}/{res['id']}")).json() == res["haus"]
    # ohne Anmeldung nichts
    assert (await fremd.get(f"{basis}/{res['id']}")).status == 401 and (await fremd.get(f"{basis}/{res['id']}/eg.png")).status == 401
    assert (await fremd.post(up, data=_zip())).status == 401
    for weg in ("0123456789ab", "xyz", f"{res['id']}/haus.json", f"{res['id']}/fehlt.png", f"{res['id']}/..%2F..%2Fsecret.png"):
        assert (await client.get(f"{basis}/{weg}")).status in (400, 404)

    # Ordner mitgepackt, großes Paket (kommt in vielen Teilen an)
    gross = _bild("eg.png") + os.urandom(3 * 1024 * 1024)
    resp = await client.post(up, data=_zip(ordner="haus/", eg=gross))
    assert resp.status == 200 and await (await client.get(f"{basis}/{(await resp.json())['id']}/eg.png")).read() == gross

    vorher = sorted(p.name for p in paket_dir(hass).iterdir())
    for data, text in ((b"keine ZIP", "ZIP-Datei"), (_zip(ohne="haus.jpg"), "haus.jpg"), (_zip(eg=b"<svg/>"), "kein gültiges Bild"),
                       (_zip(haus="{"), "nicht lesbar"), (_zip(haus={"format": 9}), "neuere Version"),
                       (_zip(eg=b"\0" * (12 * 1024 * 1024 + 1)), "zu groß")):
        resp = await client.post(up, data=data)
        assert resp.status == 400 and text in (await resp.json())["message"]
    assert sorted(p.name for p in paket_dir(hass).iterdir()) == vorher

    hass_admin_user.groups = []                                       # kein Admin mehr: ansehen ja, hochladen nein
    assert (await client.post(up, data=_zip())).status == 401
    assert (await client.get(f"{basis}/{res['id']}")).status == 200


def test_cleanup(tmp_path) -> None:
    """Nicht genannte Pakete verschwinden erst nach einem Tag, das genutzte bleibt."""
    old = time.time() - 2 * 86400
    for n in ("000000000001", "000000000002", "000000000003"):
        (tmp_path / n).mkdir()
        (tmp_path / n / "haus.json").write_text("{}")
    for n in ("000000000001", "000000000002"):
        os.utime(tmp_path / n, (old, old))
    cleanup(tmp_path, {"hauspaket": {"id": "000000000001"}})
    assert sorted(p.name for p in tmp_path.iterdir()) == ["000000000001", "000000000003"]
