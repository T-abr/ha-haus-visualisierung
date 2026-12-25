"""Grundriss je Etage: Bilder ablegen und ausliefern, Raumflächen prüfen.

Je Etage kann ein Bild (PNG, JPG, WebP oder SVG) hochgeladen werden; die Räume werden im Editor (Einstellungen →
Haus → Grundriss) als Rechtecke oder Vielecke darauf markiert. Ohne Bild zeichnet man auf einem Raster.

- Ablage: /config/haus_visualisierung/grundriss/<etage>-<prüfsumme>.<endung> (landet so in der HA-Sicherung und bläht
  die Einstellungsdatei nicht auf). Jede neue Datei hat einen neuen Namen, Browser dürfen sie also lange zwischenspeichern.
- Hochladen: POST /api/haus_visualisierung/grundriss_upload/<etage> mit dem Bild als Inhalt (nur Administratoren),
  Antwort {name, w, h}. Erst „Speichern“ in den Einstellungen übernimmt den Namen ins Layout (``grundriss``).
- Ausliefern: GET /api/haus_visualisierung/grundriss/<name> (angemeldet; das Panel lädt per fetchWithAuth). SVGs gehen
  mit einer strengen Content-Security-Policy raus, eingebettete Skripte laufen also nie.
- Aufräumen: Dateien, die das Layout nicht mehr nennt, werden nach einem Tag gelöscht (frisch hochgeladene, noch nicht
  gespeicherte bleiben so erhalten).

Layout ``grundriss``: {temp_color, <Schalter der Erweiterungen (FEATURES)>, dach_form (ROOFS), dach_stil (ROOF_STYLES), dach_dreh, dachboden (Bereich, der in der 3D-Ansicht als Dachboden im Dach liegt, leer = keiner), nord (NORTH), pv_seite (PV_SIDES je String), pv_kwp (String 1 bzw. ganze Anlage ohne Solar-Visualisierung),
pv_strings ([{e, kwp}] je String ohne Solar-Visualisierung: Leistungssensor, kWp; String 1 nutzt pv_kwp), floors: {<etage>: {img, w, h, look, rooms: [{area, pts: [[x, y], …]}],
items: [{e, x, y}], doors: [{x, y, k?, b?, o?, s?, f?, t?, r?}], walls?: [x0, y0, x1, y1], smap?: {e, cx, cy, s, r, o},
scale?: {a: [x, y], b: [x, y], m}, rh?, windows?: [{x, y, k, b, h, u, e?}]}}}; Koordinaten in Bildpunkten des Bildes (bzw. des Rasters 0…w × 0…h). ``items`` sind frei
platzierte Geräte (Licht, Fenster/Tür, Bewegung, Kamera, auch PV/Speicher/Wallbox und Saugroboter); nicht platzierte erscheinen als
Symbolreihe unter dem Raumnamen. ``doors`` sind Türen auf Wänden zwischen Räumen bzw. mit ``k: "treppe"`` Treppen
(Weg der Bewegungsspur). ``walls`` ist das Rechteck der Außenmauern (im Editor gesetzt); fehlt es, nimmt das Panel das
umschließende Rechteck der Innenräume. Daran richtet es alle Etagen auf denselben Maßstab und dieselbe Lage aus.
Außenbereiche (Bereiche einer Außen-Etage) stehen wie Räume in ``rooms``. ``smap`` legt die Karte eines Saugroboters
(``image.*``-Entität, z. B. von Roborock, mit Wänden, Weg und Roboter) als Ebene auf die Etage: Mitte ``cx``/``cy``,
Breite ``s`` (in Planpunkten), Drehung ``r`` (Grad), Deckkraft ``o`` (0,1…1).
Maße des Hauses (Grundlage für den Hausbaukasten, alle in Metern): ``scale`` ist eine Linie im Plan mit bekannter Länge ``m``
(fehlt sie, gilt über die Außenmauern der Maßstab einer anderen Etage), ``rh`` die Raumhöhe (fehlt = 2,5), ``windows`` Fenster
und Außentüren mit der Mitte auf der Außenwand, Art ``k`` (WIN_KINDS), Breite ``b``, Höhe ``h``, Brüstung ``u`` und optional
dem Fensterkontakt ``e``. Innentüren in ``doors`` haben optional die Breite ``b`` (fehlt = 0,9), ``o`` = Durchgang ohne Türblatt und den Anschlag
``s`` (0…3), Treppen die Form ``f`` (STAIRS), Breite ``b``, Länge ``t`` und Drehung ``r`` in Grad; ohne ``r`` legt das Panel sie selbst in den Raum.
"""

from __future__ import annotations

import hashlib
import io
import logging
import math
import re
import time
from http import HTTPStatus
from pathlib import Path
from typing import Any

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.helpers.http import KEY_HASS

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

IMG_URL = f"/api/{DOMAIN}/grundriss"
UPLOAD_URL = f"/api/{DOMAIN}/grundriss_upload"
MAX_BYTES = 8 * 1024 * 1024
KEEP_UNUSED = 86400            # nicht gespeicherte Uploads einen Tag behalten
ID_RE = re.compile(r"^[A-Za-z0-9_]{1,64}$")
NAME_RE = re.compile(r"^[A-Za-z0-9_]{1,64}-[0-9a-f]{12}\.(png|jpg|webp|svg)$")
LOOKS = ("orig", "dim", "invert", "walls")
ENTITY_RE = re.compile(r"^[a-z0-9_]+\.[a-z0-9_]{1,200}$")
IMAGE_RE = re.compile(r"image\.[a-z0-9_]{1,200}")  # Karte des Saugroboters (smap)
MAX_FLOORS, MAX_ROOMS, MAX_PTS, MAX_ITEMS = 20, 80, 64, 300
MAX_DOORS = MAX_WINDOWS = 100
WIN_KINDS = ("fenster", "bodentief", "haustuer", "tor")  # Arten von Fenstern und Außentüren, erste = Standard
STAIRS = ("gerade", "u", "wendel")  # Form einer Treppe: gerade, zweiläufig mit Podest, Wendeltreppe
CONTACT_RE = re.compile(r"binary_sensor\.[a-z0-9_]{1,200}")
SIZE_MIN, SIZE_MAX, SIZE_DEFAULT = 100, 20000, (1000, 700)
CTYPE = {"png": "image/png", "jpg": "image/jpeg", "webp": "image/webp", "svg": "image/svg+xml"}
SVG_CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:"


def img_dir(hass: HomeAssistant) -> Path:
    return Path(hass.config.path(DOMAIN, "grundriss"))


def _num(v: Any, lo: float, hi: float, default: float) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v:
        return default
    return min(max(float(v), lo), hi)


# Erweiterungen, je einzeln abschaltbar (Standard an): Außenbereich, Verbrauch je Raum, Energiefluss, Tagesspanne,
# langer Tipp (Szenen), „Alles aus“ je Etage, Bewegungsspur, 3D-Ansicht, Dach, PV-Anlage auf dem Dach, Karte des Saugroboters
FEATURES = ("aussen", "verbrauch", "fluss", "spanne", "langtipp", "alles_aus", "spur", "drei_d", "dach", "pv_dach", "sauger_karte")
ROOFS = ("sattel", "walm", "pult", "flach")  # Dachformen der 3D-Ansicht, erste = Standard
ROOF_STYLES = ("glas", "plan")  # Darstellung des Dachs: Glasdach oder Bauplan, erste = Standard
NORTH = (0, 90, 180, 270)  # Richtung Norden im Plan (Grad im Uhrzeigersinn, 0 = oben)
PV_SIDES = ("auto", "s", "w", "n", "o")  # Dachfläche je PV-String: automatisch oder Himmelsrichtung
PV_STRINGS = 4  # Strings auf dem Dach (Solar-Visualisierung: 2, ohne sie bis zu 4 eigene)


def _point(v: Any, w: float, h: float) -> list[float] | None:
    """Punkt [x, y] im Plan oder None."""
    if not isinstance(v, (list, tuple)) or len(v) != 2:
        return None
    return [round(_num(v[0], 0, w, 0), 1), round(_num(v[1], 0, h, 0), 1)]


def _measures(f: dict, w: float, h: float) -> dict:
    """Maße einer Etage prüfen: Maßstab, Raumhöhe, Fenster und Außentüren; nur, was gesetzt ist."""
    out: dict = {}
    sc = f.get("scale")
    if isinstance(sc, dict):
        a, b, m = _point(sc.get("a"), w, h), _point(sc.get("b"), w, h), round(_num(sc.get("m"), 0, 100, 0), 2)
        if a and b and m >= 0.5 and math.dist(a, b) >= max(w, h) / 100:
            out["scale"] = {"a": a, "b": b, "m": m}
    if (rh := round(_num(f.get("rh"), 0, 6, 0), 2)) >= 1.8:
        out["rh"] = rh
    wins, used = [], set()
    raw = f.get("windows")
    for q in (raw if isinstance(raw, list) else [])[:MAX_WINDOWS]:
        if not isinstance(q, dict):
            continue
        win = {"x": round(_num(q.get("x"), 0, w, 0), 1), "y": round(_num(q.get("y"), 0, h, 0), 1),
               "k": q.get("k") if q.get("k") in WIN_KINDS else WIN_KINDS[0], "b": round(_num(q.get("b"), 0.3, 10, 1.2), 2),
               "h": round(_num(q.get("h"), 0.3, 6, 1.4), 2), "u": round(_num(q.get("u"), 0, 4, 0), 2)}
        e = q.get("e")
        if isinstance(e, str) and CONTACT_RE.fullmatch(e) and e not in used:
            used.add(e)
            win["e"] = e
        wins.append(win)
    if wins:
        out["windows"] = wins
    return out


def _door(d: dict, w: float, h: float) -> dict:
    """Innentür oder Treppe prüfen; Maße nur, wenn sie gesetzt sind."""
    door: dict = {"x": round(_num(d.get("x"), 0, w, 0), 1), "y": round(_num(d.get("y"), 0, h, 0), 1)}
    treppe = d.get("k") == "treppe"
    if treppe:
        door["k"] = "treppe"
        if d.get("f") in STAIRS:
            door["f"] = d["f"]
        if (t := round(_num(d.get("t"), 0, 8, 0), 2)) >= 1:
            door["t"] = t
        if isinstance(d.get("r"), (int, float)) and not isinstance(d["r"], bool):
            door["r"] = round(_num(d["r"], -360, 360, 0), 1) % 360
    else:
        if d.get("o") is True:
            door["o"] = True
        if d.get("s") in (0, 1, 2, 3) and not isinstance(d["s"], bool):
            door["s"] = d["s"]
    if (b := round(_num(d.get("b"), 0, 5 if treppe else 12, 0), 2)) >= 0.4:
        door["b"] = b
    return door


def default_grundriss() -> dict:
    """Leeres Layout „grundriss“ mit allen Schaltern an."""
    return {"temp_color": True, **{k: True for k in FEATURES}, "dach_form": ROOFS[0], "dach_stil": ROOF_STYLES[0], "dach_dreh": False,
            "dachboden": "", "nord": 0, "pv_seite": ["auto"] * PV_STRINGS, "pv_kwp": 0,
            "pv_strings": [{"e": "", "kwp": 0} for _ in range(PV_STRINGS)], "floors": {}}


def sanitize_grundriss(raw: Any) -> dict:
    """Layout „grundriss“ prüfen: Schalter, Etagen, Bildname, Größe, Darstellung, Raumflächen, platzierte Geräte, Türen."""
    out: dict = default_grundriss()
    if not isinstance(raw, dict):
        return out
    if raw.get("dach_form") in ROOFS:
        out["dach_form"] = raw["dach_form"]
    if raw.get("dach_stil") in ROOF_STYLES:
        out["dach_stil"] = raw["dach_stil"]
    if isinstance(raw.get("dachboden"), str) and ID_RE.match(raw["dachboden"]):
        out["dachboden"] = raw["dachboden"]
    if raw.get("nord") in NORTH and not isinstance(raw.get("nord"), bool):
        out["nord"] = raw["nord"]
    sides = raw.get("pv_seite")
    if isinstance(sides, list):
        out["pv_seite"] = [(v if v in PV_SIDES else "auto") for v in (sides + ["auto"] * PV_STRINGS)[:PV_STRINGS]]
    out["pv_kwp"] = round(_num(raw.get("pv_kwp"), 0, 100, 0), 1)
    strs = raw.get("pv_strings")
    if isinstance(strs, dict):  # vom Formular, wenn die Liste fehlte: {"1": {...}}
        strs = [strs.get(str(i)) for i in range(PV_STRINGS)]
    if isinstance(strs, list):
        for i, st in enumerate(strs[:PV_STRINGS]):
            if isinstance(st, dict):
                e = st.get("e")
                out["pv_strings"][i] = {"e": e.strip() if isinstance(e, str) and re.fullmatch(r"sensor\.[a-z0-9_]+", e.strip()) else "",
                                        "kwp": round(_num(st.get("kwp"), 0, 100, 0), 1)}
    for k in ("temp_color", "dach_dreh", *FEATURES):
        if isinstance(raw.get(k), bool):
            out[k] = raw[k]
    floors = raw.get("floors")
    if not isinstance(floors, dict):
        return out
    for fid, f in list(floors.items())[:MAX_FLOORS]:
        if not isinstance(fid, str) or not ID_RE.match(fid) or not isinstance(f, dict):
            continue
        img = f.get("img") if isinstance(f.get("img"), str) and NAME_RE.match(f.get("img")) else ""
        w = round(_num(f.get("w"), SIZE_MIN, SIZE_MAX, SIZE_DEFAULT[0]))
        h = round(_num(f.get("h"), SIZE_MIN, SIZE_MAX, SIZE_DEFAULT[1]))
        rooms, seen = [], set()
        for r in f.get("rooms") or []:
            if not isinstance(r, dict) or not isinstance(r.get("area"), str) or not ID_RE.match(r["area"]) or r["area"] in seen:
                continue
            pts = []
            for p in (r.get("pts") or [])[:MAX_PTS]:
                if isinstance(p, (list, tuple)) and len(p) == 2:
                    pts.append([round(_num(p[0], 0, w, 0), 1), round(_num(p[1], 0, h, 0), 1)])
            if len(pts) >= 3:
                seen.add(r["area"])
                rooms.append({"area": r["area"], "pts": pts})
            if len(rooms) >= MAX_ROOMS:
                break
        if not img and not rooms:
            continue
        items, used = [], set()
        for it in f.get("items") or []:
            if not isinstance(it, dict) or not isinstance(it.get("e"), str) or not ENTITY_RE.match(it["e"]) or it["e"] in used:
                continue
            used.add(it["e"])
            items.append({"e": it["e"], "x": round(_num(it.get("x"), 0, w, 0), 1), "y": round(_num(it.get("y"), 0, h, 0), 1)})
            if len(items) >= MAX_ITEMS:
                break
        doors = []
        for d in (f.get("doors") or [])[:MAX_DOORS]:
            if isinstance(d, dict):
                doors.append(_door(d, w, h))
        out["floors"][fid] = {"img": img, "w": w, "h": h, "look": f.get("look") if f.get("look") in LOOKS else "dim",
                              "rooms": rooms, "items": items, "doors": doors, **_measures(f, w, h)}
        wl = f.get("walls")
        if isinstance(wl, (list, tuple)) and len(wl) == 4:
            x0, x1 = sorted(round(_num(v, 0, w, 0), 1) for v in (wl[0], wl[2]))
            y0, y1 = sorted(round(_num(v, 0, h, 0), 1) for v in (wl[1], wl[3]))
            if x1 - x0 >= w / 50 and y1 - y0 >= h / 50:
                out["floors"][fid]["walls"] = [x0, y0, x1, y1]
        sm = f.get("smap")
        if isinstance(sm, dict) and isinstance(sm.get("e"), str) and IMAGE_RE.fullmatch(sm["e"]):
            out["floors"][fid]["smap"] = {"e": sm["e"], "cx": round(_num(sm.get("cx"), 0, w, w / 2), 1),
                                          "cy": round(_num(sm.get("cy"), 0, h, h / 2), 1),
                                          "s": round(_num(sm.get("s"), w / 20, w * 4, w), 1),
                                          "r": round(_num(sm.get("r"), -180, 180, 0), 1), "o": round(_num(sm.get("o"), 0.1, 1, 0.8), 2)}
    return out


def _svg_size(text: str) -> tuple[float, float] | None:
    """Größe eines SVG aus viewBox bzw. width/height (ohne Einheiten außer px)."""
    head = text[: text.find(">", text.find("<svg")) + 1] if "<svg" in text else ""
    m = re.search(r'viewBox\s*=\s*["\']\s*[-\d.e]+[\s,]+[-\d.e]+[\s,]+([\d.e]+)[\s,]+([\d.e]+)', head)
    if m:
        return float(m.group(1)), float(m.group(2))
    w = re.search(r'\swidth\s*=\s*["\']\s*([\d.]+)(px)?\s*["\']', head)
    h = re.search(r'\sheight\s*=\s*["\']\s*([\d.]+)(px)?\s*["\']', head)
    if w and h:
        return float(w.group(1)), float(h.group(1))
    return None


def detect(data: bytes) -> tuple[str, tuple[float, float]] | None:
    """Bildtyp und Größe; None bei unbekanntem Format."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        ext = "png"
    elif data[:3] == b"\xff\xd8\xff":
        ext = "jpg"
    elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        ext = "webp"
    else:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            return None
        if "<svg" not in text[:4096]:
            return None
        return "svg", _svg_size(text) or SIZE_DEFAULT
    try:
        from PIL import Image  # noqa: PLC0415 – nur beim Hochladen gebraucht

        with Image.open(io.BytesIO(data)) as im:
            return ext, (float(im.width), float(im.height))
    except Exception:  # noqa: BLE001 – kaputtes Bild
        return None


def save_image(folder: Path, floor: str, data: bytes) -> dict | None:
    """Bild ablegen (im Executor). Größe wird auf SIZE_MIN…SIZE_MAX begrenzt, Seitenverhältnis bleibt."""
    found = detect(data)
    if not found:
        return None
    ext, (w, h) = found
    if w <= 0 or h <= 0:
        w, h = SIZE_DEFAULT
    k = max(SIZE_MIN / min(w, h), 1) if min(w, h) < SIZE_MIN else min(SIZE_MAX / max(w, h), 1)
    w, h = round(w * k), round(h * k)
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{floor}-{hashlib.sha256(data).hexdigest()[:12]}.{ext}"
    path = folder / name
    if not path.exists():
        path.write_bytes(data)
    return {"name": name, "w": max(SIZE_MIN, min(SIZE_MAX, w)), "h": max(SIZE_MIN, min(SIZE_MAX, h))}


def cleanup(folder: Path, layout: dict, now: float | None = None) -> None:
    """Bilder löschen, die das Layout nicht nennt und die älter als KEEP_UNUSED sind (im Executor)."""
    aufraeumen(folder, {f.get("img") for f in ((layout.get("grundriss") or {}).get("floors") or {}).values()}, now)


def aufraeumen(folder: Path, keep: set, now: float | None = None) -> None:
    """Dateien löschen, die nicht in ``keep`` stehen und älter als KEEP_UNUSED sind (auch für die Fotos in hausbau.py)."""
    if not folder.is_dir():
        return
    now = now or time.time()
    for f in folder.iterdir():
        try:
            if f.is_file() and f.name not in keep and now - f.stat().st_mtime > KEEP_UNUSED:
                f.unlink()
        except OSError as err:
            _LOGGER.debug("%s nicht löschbar: %s", f.name, err)


async def read_body(request: web.Request, limit: int) -> bytes | None:
    """Ganzen Inhalt einer Anfrage lesen, None über ``limit`` Bytes. (``content.read(n)`` liefert nur, was schon da ist.)"""
    data = bytearray()
    async for chunk in request.content.iter_any():
        data += chunk
        if len(data) > limit:
            return None
    return bytes(data)


class GrundrissView(HomeAssistantView):
    """Grundriss-Bild ausliefern (nur angemeldet)."""

    url = IMG_URL + "/{name}"
    name = f"api:{DOMAIN}:grundriss"
    requires_auth = True

    async def get(self, request: web.Request, name: str) -> web.StreamResponse:
        hass = request.app[KEY_HASS]
        path = img_dir(hass) / name
        if not NAME_RE.match(name) or not await hass.async_add_executor_job(path.is_file):
            return web.Response(status=HTTPStatus.NOT_FOUND)
        ext = name.rsplit(".", 1)[1]
        headers = {"Cache-Control": "private, max-age=31536000, immutable", "Content-Type": CTYPE[ext],
                   "X-Content-Type-Options": "nosniff"}
        if ext == "svg":
            headers["Content-Security-Policy"] = SVG_CSP
        return web.FileResponse(path, headers=headers)


class GrundrissUploadView(HomeAssistantView):
    """Grundriss-Bild hochladen (nur Administratoren): Inhalt = Bilddatei, Antwort {name, w, h}."""

    url = UPLOAD_URL + "/{floor}"
    name = f"api:{DOMAIN}:grundriss_upload"
    requires_auth = True

    async def post(self, request: web.Request, floor: str) -> web.Response:
        hass = request.app[KEY_HASS]
        user = request.get("hass_user")
        if user is None or not user.is_admin:
            return self.json_message("Nur für Administratoren", HTTPStatus.UNAUTHORIZED)
        if not ID_RE.match(floor):
            return self.json_message("Ungültige Etage", HTTPStatus.BAD_REQUEST)
        data = await read_body(request, MAX_BYTES)
        if data is None:
            return self.json_message("Bild zu groß (höchstens 8 MB)", HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        res = await hass.async_add_executor_job(save_image, img_dir(hass), floor, data)
        if res is None:
            return self.json_message("Unbekanntes Bildformat (PNG, JPG, WebP oder SVG)", HTTPStatus.BAD_REQUEST)
        return self.json(res)
