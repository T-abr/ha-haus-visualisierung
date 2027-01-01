"""Hauspaket: gerenderte Hausbilder mit Positionen für das Design „3D-Haus“ hochladen, prüfen und ausliefern.

Ein Hauspaket ist eine ZIP-Datei mit ``haus.json`` (Etagen, Räume, Ansichten, Punkte) und den Bildern daneben; Aufbau in
``docs/hauspaket.md``. Es zeigt das echte Haus und liegt deshalb nur in Home Assistant, nie in der Integration.

- Ablage: /config/haus_visualisierung/hauspaket/<kennung>/ (Kennung = Prüfsumme der ZIP, jedes Paket hat also neue Adressen
  und Browser dürfen die Bilder lange zwischenspeichern). Landet in der HA-Sicherung.
- Hochladen: POST /api/haus_visualisierung/hauspaket_upload mit der ZIP als Inhalt (nur Administratoren), Antwort
  {id, haus}. Erst „Speichern“ in den Einstellungen übernimmt die Kennung ins Layout (``hauspaket``).
- Ausliefern: GET /api/haus_visualisierung/hauspaket/<kennung> (geprüfte Beschreibung) und …/<kennung>/<bild>, beides
  nur für angemeldete Benutzer (das Panel lädt per fetchWithAuth).
- Ausgepackt wird nur, was ``haus.json`` nennt: Bildnamen ohne Ordner, Inhalt muss ein Rasterbild sein, Größe begrenzt.
  ``haus.json`` bleibt im Original liegen und wird bei jedem Lesen geprüft; so kann eine spätere Version mehr daraus lesen.
- Aufräumen: Pakete, die das Layout nicht nennt, werden nach einem Tag beim Start gelöscht (wie beim Grundriss).

Layout ``hauspaket``: {id: <kennung> oder "", raeume: {<Raum im Paket>: <Bereich>}, autos: {<Auto>: {soc, da}},
rollos: {<Rollo im Paket>: <cover-Entität>}}, dazu nur bei Abweichung vom Üblichen (Vorgaben in modules/jahreszeit.js):
jahr: {an, herbst, winter, ende} und weihnacht: {an, von, bis, schalter}, Tage als „MM-TT“.
"""

from __future__ import annotations

import hashlib
import io
import json
import logging
import re
import shutil
import tempfile
import time
import zipfile
from http import HTTPStatus
from pathlib import Path
from typing import Any

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant, valid_entity_id
from homeassistant.helpers.http import KEY_HASS

from .const import DOMAIN
from .grundriss import CTYPE, ID_RE, KEEP_UNUSED, detect, read_body

_LOGGER = logging.getLogger(__name__)

PAKET_URL = f"/api/{DOMAIN}/hauspaket"
UPLOAD_URL = f"/api/{DOMAIN}/hauspaket_upload"
FORMAT = 1
BESCHREIBUNG = "haus.json"
MB = 1024 * 1024
MAX_ZIP, MAX_BILD, MAX_GESAMT, MAX_JSON = 100 * MB, 12 * MB, 150 * MB, 2 * MB
MAX_BILDER, MAX_ETAGEN, MAX_RAEUME, MAX_PUNKTE, MAX_AUTOS, MAX_ROLLOS, MAX_ECKEN, MAX_FLAECHEN = 1000, 10, 60, 200, 10, 60, 64, 20
PAKET_RE = re.compile(r"^[0-9a-f]{12}$")
BILD_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,79}\.(png|jpg|webp)$")
KEY_RE = re.compile(r"^[a-z0-9_]{1,40}$")
ZEITEN = ("tag", "abend", "nacht")
WETTER = ("bedeckt", "regen", "schnee")
# Schlüssel in „bilder“: Tageszeit, Morgen (tiefe Sonne von der anderen Seite) und Tageszeit mit Wetter, z. B. „tag_regen“
JAHRESZEITEN = ("herbst", "winter")  # eigene Grundbilder je Außenansicht, sonst gilt „bilder“ (grün)
TAG_RE = re.compile(r"^(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$")
LAGEN = (*ZEITEN, "morgen", *(f"{z}_{w}" for z in ZEITEN for w in WETTER))
ANSICHTEN = ("wand", "handy", "energie", "sicherheit", "kalender", "musik", "listen", "pflege")
PUNKTE = ("fenster", "tuer", "tor", "kamera", "pv", "akku", "wallbox", "speicher", "haus", "licht",
          "lautsprecher", "melder", "heizung", "lueftung", "korb")
TONNEN = ("rest", "bio", "gelb", "blau")


class PaketFehler(ValueError):
    """Paket unbrauchbar; der Text geht an den Benutzer."""


def paket_dir(hass: HomeAssistant) -> Path:
    return Path(hass.config.path(DOMAIN, "hauspaket"))


# ---------- Beschreibung prüfen ----------

def _zahl(v: Any, lo: float, hi: float) -> float | None:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v:
        return None
    return round(min(max(float(v), lo), hi), 1)


def _text(v: Any, default: str = "") -> str:
    return v.strip()[:60] if isinstance(v, str) and v.strip() else default


def _liste(v: Any, n: int) -> list[dict]:
    return [x for x in v[:n] if isinstance(x, dict)] if isinstance(v, list) else []


def _bilder(v: Any) -> dict[str, str]:
    """Bild je Tageszeit und Wetter; was fehlt, ersetzt das Panel durch das ähnlichste vorhandene."""
    v = v if isinstance(v, dict) else {}
    return {z: v[z] for z in LAGEN if isinstance(v.get(z), str) and BILD_RE.match(v[z])}


def _jahr(v: Any) -> dict[str, dict[str, str]]:
    """Eigene Bilder für Herbst und Winter, je Tageszeit und Wetter."""
    v = v if isinstance(v, dict) else {}
    return {z: b for z in JAHRESZEITEN if (b := _bilder(v.get(z)))}


def _ort(v: dict, w: float, h: float) -> dict | None:
    x, y = _zahl(v.get("x"), 0, w), _zahl(v.get("y"), 0, h)
    return None if x is None or y is None else {"x": x, "y": y}


def _ebene(v: Any, w: float, h: float) -> dict | None:
    """Bild, das über dem Grundbild liegt: linke obere Ecke und Größe in Punkten des Grundbilds."""
    if not isinstance(v, dict) or not (bilder := _bilder(v.get("bilder"))) or not (ort := _ort(v, w, h)):
        return None
    bw, bh = _zahl(v.get("w"), 1, w), _zahl(v.get("h"), 1, h)
    return None if bw is None or bh is None else {"bilder": bilder, **ort, "w": bw, "h": bh}


def _flaechen(v: Any, w: float, h: float) -> list[list[list[float]]]:
    out = []
    for poly in v[:MAX_FLAECHEN] if isinstance(v, list) else []:
        ecken = []
        for p in poly[:MAX_ECKEN] if isinstance(poly, list) else []:
            if isinstance(p, list) and len(p) == 2:
                x, y = _zahl(p[0], 0, w), _zahl(p[1], 0, h)
                if x is not None and y is not None:
                    ecken.append([x, y])
        if len(ecken) >= 3:
            out.append(ecken)
    return out


def _raeume(v: Any, w: float, h: float) -> list[dict]:
    out, seen = [], set()
    for r in _liste(v, MAX_RAEUME):
        rid, ort = r.get("id"), _ort(r, w, h)
        if not isinstance(rid, str) or not KEY_RE.match(rid) or rid in seen or not ort:
            continue
        seen.add(rid)
        raum = {"id": rid, "name": _text(r.get("name"), rid), **ort, "flaechen": _flaechen(r.get("flaechen"), w, h)}
        if licht := _ebene(r.get("licht"), w, h):
            raum["licht"] = licht
        out.append(raum)
    return out


def _rollos(v: Any, w: float, h: float) -> list[dict]:
    """Fenster mit Rollo: vier Ecken (oben links, oben rechts, unten rechts, unten links), dazu das Bild des geschlossenen Rollos."""
    out, seen = [], set()
    for r in _liste(v, MAX_ROLLOS):
        rid, raum, ecken = r.get("id"), r.get("raum"), _flaechen([r.get("ecken")], w, h)
        if not isinstance(rid, str) or not KEY_RE.match(rid) or rid in seen or not ecken or len(ecken[0]) != 4:
            continue
        seen.add(rid)
        rollo = {"id": rid, "name": _text(r.get("name"), rid), "ecken": ecken[0]}
        if isinstance(raum, str) and KEY_RE.match(raum):
            rollo["raum"] = raum
        if ebene := _ebene(r.get("ebene"), w, h):
            # Steht vor dem Fenster etwas, das sich mit der Jahreszeit ändert (Strauch), braucht das Rollo eigene Bilder
            if jahr := _jahr(r["ebene"].get("jahr")):
                ebene["jahr"] = jahr
            rollo["ebene"] = ebene
        out.append(rollo)
    return out


def _grund(v: Any) -> dict | None:
    """Gemeinsames einer Etage oder Ansicht: Größe, Grundbilder, Räume."""
    if not isinstance(v, dict):
        return None
    w, h, bilder = _zahl(v.get("w"), 0, 20000), _zahl(v.get("h"), 0, 20000), _bilder(v.get("bilder"))
    if not w or not h or w < 100 or h < 100 or not bilder:
        return None
    return {"w": w, "h": h, "bilder": bilder, "raeume": _raeume(v.get("raeume"), w, h)}


def _ansicht(v: Any) -> dict | None:
    """Ansicht mit Autos, Rollos, Punkten, Mülltonnen und Zusatzbild (außen oder ein Raum aus der Nähe)."""
    if not (grund := _grund(v)):
        return None
    w, h = grund["w"], grund["h"]
    autos = []
    for a in _liste(v.get("autos"), MAX_AUTOS):
        if isinstance(a.get("id"), str) and KEY_RE.match(a["id"]) and (ort := _ort(a, w, h)):
            auto = {"id": a["id"], "name": _text(a.get("name"), a["id"]), **ort}
            if ebene := _ebene(a.get("ebene"), w, h):
                auto["ebene"] = ebene
            autos.append(auto)
    punkte = []
    for p in _liste(v.get("punkte"), MAX_PUNKTE):
        if p.get("art") in PUNKTE and (ort := _ort(p, w, h)):
            raum = p.get("raum")
            blick = _flaechen([p.get("blick")], w, h) if p["art"] == "kamera" else []
            punkte.append({"art": p["art"], "name": _text(p.get("name")), **ort,
                           **({"raum": raum} if isinstance(raum, str) and KEY_RE.match(raum) else {}),
                           **({"blick": blick[0]} if blick else {})})
    out = {**grund, "autos": autos, "rollos": _rollos(v.get("rollos"), w, h), "punkte": punkte}
    # Mülltonnen, die am Vorabend der Abfuhr vor dem Haus stehen; je Art höchstens ein Bild
    tonnen = {t["art"]: {"art": t["art"], "ebene": e} for t in _liste(v.get("tonnen"), 2 * len(TONNEN)) if t.get("art") in TONNEN and (e := _ebene(t.get("ebene"), w, h))}
    if tonnen:
        out["tonnen"] = list(tonnen.values())
    # aufhellendes Bild, das nur zeitweise zu sehen ist (leuchtender Bildschirm, solange Musik läuft)
    if effekt := _ebene(v.get("effekt"), w, h):
        out["effekt"] = effekt
    # Grundbilder für Herbst und Winter, dazu die Weihnachtsbeleuchtung als aufhellendes Bild
    if jahr := _jahr(v.get("jahr")):
        out["jahr"] = jahr
    if weihnacht := _ebene(v.get("weihnacht"), w, h):
        out["weihnacht"] = weihnacht
    return out


def pruefe_haus(raw: Any) -> dict:
    """Beschreibung prüfen und auf Bekanntes beschränken; PaketFehler, wenn damit nichts anzuzeigen wäre."""
    if not isinstance(raw, dict):
        raise PaketFehler(f"{BESCHREIBUNG} ist kein gültiges Hauspaket")
    if raw.get("format") != FORMAT:
        neuer = isinstance(raw.get("format"), int) and raw["format"] > FORMAT
        raise PaketFehler("Das Paket braucht eine neuere Version der Integration" if neuer else f"In {BESCHREIBUNG} fehlt „format“: {FORMAT}")
    etagen, seen = [], set()
    for e in _liste(raw.get("etagen"), MAX_ETAGEN):
        eid, grund = e.get("id"), _grund(e)
        if grund and isinstance(eid, str) and KEY_RE.match(eid) and eid not in seen:
            seen.add(eid)
            etage = {"id": eid, "name": _text(e.get("name"), eid), **grund}
            # Maske des sichtbaren Bodens: Farbe, Bewegungsspur und Energiefluss lassen Wände und Möbel frei
            if isinstance(e.get("boden"), str) and BILD_RE.match(e["boden"]):
                etage["boden"] = e["boden"]
            etagen.append(etage)
    if not etagen:
        raise PaketFehler("Das Paket enthält keine Etage mit Bild")
    roh = raw.get("aussen") if isinstance(raw.get("aussen"), dict) else {}
    aussen = {key: a for key in ANSICHTEN if (a := _ansicht(roh.get(key)))}
    roh = raw.get("nah") if isinstance(raw.get("nah"), dict) else {}
    nah = {key: a for key, v in list(roh.items())[:MAX_ETAGEN * MAX_RAEUME] if isinstance(key, str) and KEY_RE.match(key) and (a := _ansicht(v))}
    return {"format": FORMAT, "name": _text(raw.get("name"), "Haus"), "stand": _text(raw.get("stand")), "etagen": etagen, "aussen": aussen, "nah": nah}


def bildnamen(haus: dict) -> set[str]:
    """Alle Bilder, die die geprüfte Beschreibung nennt."""
    namen: set[str] = set()
    for teil in (*haus["etagen"], *haus["aussen"].values(), *haus["nah"].values()):
        ebenen = [r["licht"] for r in teil["raeume"] if "licht" in r] + [x["ebene"] for x in (*teil.get("autos", []), *teil.get("rollos", []), *teil.get("tonnen", [])) if "ebene" in x]
        ebenen += [teil[k] for k in ("effekt", "weihnacht") if k in teil]
        ebenen += [{"bilder": b} for x in (teil, *ebenen) for b in x.get("jahr", {}).values()]
        for b in (teil, *ebenen):
            namen.update(b["bilder"].values())
        if "boden" in teil:
            namen.add(teil["boden"])
    return namen


def ohne_bilder(teil: Any, fehlt: set[str]) -> None:
    """Fehlende Bilder aus der geprüften Beschreibung streichen; das Panel nimmt dann das ähnlichste vorhandene."""
    for x in teil if isinstance(teil, list) else teil.values() if isinstance(teil, dict) else []:
        ohne_bilder(x, fehlt)
    if isinstance(teil, dict):
        for k in [k for k, v in teil.items() if isinstance(v, str) and v in fehlt]:
            del teil[k]


# ---------- Ablage (alles im Executor) ----------

def _lies(z: zipfile.ZipFile, name: str, grenze: int) -> bytes:
    """Datei aus der ZIP lesen; die Grenze gilt für den ausgepackten Inhalt, nicht für die Angabe im Kopf."""
    try:
        with z.open(name) as f:
            data = f.read(grenze + 1)
    except KeyError:
        raise PaketFehler(f"Im Paket fehlt {name.rsplit('/', 1)[-1]}") from None
    if len(data) > grenze:
        raise PaketFehler(f"{name.rsplit('/', 1)[-1]} ist zu groß (höchstens {grenze // MB} MB)")
    return data


def _auspacken(data: bytes, ziel: Path) -> dict:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        # Beim Packen eines Ordners liegt alles eine Ebene tiefer
        orte = [n for n in z.namelist() if n.rsplit("/", 1)[-1] == BESCHREIBUNG and n.count("/") <= 1]
        if not orte:
            raise PaketFehler(f"In der ZIP fehlt {BESCHREIBUNG}")
        ort = min(orte, key=lambda n: n.count("/"))
        basis = ort[: -len(BESCHREIBUNG)]
        text = _lies(z, ort, MAX_JSON)
        try:
            haus = pruefe_haus(json.loads(text.decode("utf-8-sig")))
        except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
            raise PaketFehler(f"{BESCHREIBUNG} ist nicht lesbar") from None
        namen = sorted(bildnamen(haus))
        if len(namen) > MAX_BILDER:
            raise PaketFehler(f"Zu viele Bilder (höchstens {MAX_BILDER})")
        rest = MAX_GESAMT
        for name in namen:
            bild = _lies(z, basis + name, MAX_BILD)
            rest -= len(bild)
            if rest < 0:
                raise PaketFehler(f"Die Bilder sind zusammen zu groß (höchstens {MAX_GESAMT // MB} MB)")
            typ = detect(bild)
            if typ is None or typ[0] != name.rsplit(".", 1)[1]:
                raise PaketFehler(f"{name} ist kein gültiges Bild")
            (ziel / name).write_bytes(bild)
        (ziel / BESCHREIBUNG).write_bytes(text)
    return haus


def speichere(folder: Path, data: bytes) -> dict:
    """ZIP prüfen und ablegen; Antwort {id, haus}. Bei einem Fehler bleibt nichts liegen."""
    pid = hashlib.sha256(data).hexdigest()[:12]
    ziel = folder / pid
    folder.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="neu-", dir=folder))
    try:
        haus = _auspacken(data, tmp)
        if ziel.exists():      # dasselbe Paket noch einmal: ersetzen (repariert auch fehlende Dateien)
            shutil.rmtree(ziel)
        tmp.replace(ziel)
    except (zipfile.BadZipFile, zipfile.LargeZipFile, RuntimeError, NotImplementedError, EOFError) as err:
        _LOGGER.debug("Hauspaket nicht lesbar: %s", err)
        raise PaketFehler("Die Datei ist keine lesbare ZIP-Datei") from None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return {"id": pid, "haus": haus}


def lade(folder: Path, pid: str) -> dict | None:
    """Geprüfte Beschreibung eines abgelegten Pakets; None, wenn es fehlt oder nicht (mehr) lesbar ist.

    Eine ältere Version packt nur die Bilder aus, die sie kennt. Wer ein neues Paket vor dem Update (oder dem Neustart danach)
    hochlädt, dem fehlen die übrigen: Sie werden gestrichen, `fehlt` nennt ihre Anzahl für den Hinweis in den Einstellungen.
    """
    if not PAKET_RE.match(pid):
        return None
    try:
        haus = pruefe_haus(json.loads((folder / pid / BESCHREIBUNG).read_text(encoding="utf-8-sig")))
        fehlt = bildnamen(haus) - {p.name for p in (folder / pid).iterdir()}
    except (OSError, ValueError, RecursionError):
        return None
    if fehlt:
        ohne_bilder(haus, fehlt)
        haus["fehlt"] = len(fehlt)
    return haus


def cleanup(folder: Path, layout: dict, now: float | None = None) -> None:
    """Nicht genutzte Pakete (und Reste abgebrochener Uploads) löschen, die älter als KEEP_UNUSED sind."""
    if not folder.is_dir():
        return
    keep = (layout.get("hauspaket") or {}).get("id")
    now = now or time.time()
    for d in folder.iterdir():
        try:
            if d.is_dir() and d.name != keep and now - d.stat().st_mtime > KEEP_UNUSED:
                shutil.rmtree(d)
        except OSError as err:
            _LOGGER.debug("Hauspaket: %s nicht löschbar: %s", d.name, err)


def sanitize_hauspaket(raw: Any) -> dict:
    """Layout „hauspaket“ prüfen: Kennung, Raum im Paket → Bereich, Auto im Paket → Entitäten (Ladestand, zuhause),
    Rollo im Paket → cover-Entität."""
    out: dict = {"id": "", "raeume": {}, "autos": {}, "rollos": {}}
    if not isinstance(raw, dict):
        return out
    if isinstance(raw.get("id"), str) and PAKET_RE.match(raw["id"]):
        out["id"] = raw["id"]
    raeume = raw.get("raeume") if isinstance(raw.get("raeume"), dict) else {}
    for rid, area in list(raeume.items())[: MAX_ETAGEN * MAX_RAEUME]:
        if isinstance(rid, str) and KEY_RE.match(rid) and isinstance(area, str) and ID_RE.match(area):
            out["raeume"][rid] = area
    autos = raw.get("autos") if isinstance(raw.get("autos"), dict) else {}
    for aid, auto in list(autos.items())[:MAX_AUTOS]:
        if isinstance(aid, str) and KEY_RE.match(aid) and isinstance(auto, dict):
            ents = {k: auto[k] for k in ("soc", "da") if isinstance(auto.get(k), str) and valid_entity_id(auto[k])}
            if ents:
                out["autos"][aid] = ents
    rollos = raw.get("rollos") if isinstance(raw.get("rollos"), dict) else {}
    for rid, eid in list(rollos.items())[:MAX_ROLLOS]:
        if isinstance(rid, str) and KEY_RE.match(rid) and isinstance(eid, str) and eid.startswith("cover.") and valid_entity_id(eid):
            out["rollos"][rid] = eid
    for teil, tage in (("jahr", ("herbst", "winter", "ende")), ("weihnacht", ("von", "bis"))):
        roh = raw.get(teil) if isinstance(raw.get(teil), dict) else {}
        werte: dict = {k: roh[k] for k in tage if isinstance(roh.get(k), str) and TAG_RE.match(roh[k])}
        if isinstance(roh.get("an"), bool):
            werte["an"] = roh["an"]
        if teil == "weihnacht" and isinstance(roh.get("schalter"), str) and valid_entity_id(roh["schalter"]):
            werte["schalter"] = roh["schalter"]
        if werte:
            out[teil] = werte
    return out


# ---------- HTTP ----------

class HauspaketView(HomeAssistantView):
    """Beschreibung eines Hauspakets (nur angemeldet)."""

    url = PAKET_URL + "/{pid}"
    name = f"api:{DOMAIN}:hauspaket"
    requires_auth = True

    async def get(self, request: web.Request, pid: str) -> web.Response:
        hass = request.app[KEY_HASS]
        haus = await hass.async_add_executor_job(lade, paket_dir(hass), pid)
        if haus is None:
            return self.json_message("Hauspaket nicht gefunden", HTTPStatus.NOT_FOUND)
        return self.json(haus, headers={"Cache-Control": "no-cache"})


class HauspaketBildView(HomeAssistantView):
    """Bild aus einem Hauspaket (nur angemeldet)."""

    url = PAKET_URL + "/{pid}/{name}"
    name = f"api:{DOMAIN}:hauspaket_bild"
    requires_auth = True

    async def get(self, request: web.Request, pid: str, name: str) -> web.StreamResponse:
        hass = request.app[KEY_HASS]
        path = paket_dir(hass) / pid / name
        if not PAKET_RE.match(pid) or not BILD_RE.match(name) or not await hass.async_add_executor_job(path.is_file):
            return web.Response(status=HTTPStatus.NOT_FOUND)
        return web.FileResponse(path, headers={
            "Cache-Control": "private, max-age=31536000, immutable", "Content-Type": CTYPE[name.rsplit(".", 1)[1]],
            "X-Content-Type-Options": "nosniff"})


class HauspaketUploadView(HomeAssistantView):
    """Hauspaket hochladen (nur Administratoren): Inhalt = ZIP-Datei, Antwort {id, haus}."""

    url = UPLOAD_URL
    name = f"api:{DOMAIN}:hauspaket_upload"
    requires_auth = True

    async def post(self, request: web.Request) -> web.Response:
        hass = request.app[KEY_HASS]
        user = request.get("hass_user")
        if user is None or not user.is_admin:
            return self.json_message("Nur für Administratoren", HTTPStatus.UNAUTHORIZED)
        data = await read_body(request, MAX_ZIP)
        if data is None:
            return self.json_message(f"Paket zu groß (höchstens {MAX_ZIP // MB} MB)", HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        try:
            return self.json(await hass.async_add_executor_job(speichere, paket_dir(hass), data))
        except PaketFehler as err:
            return self.json_message(str(err), HTTPStatus.BAD_REQUEST)
