/* Haus Visualisierung – Grundriss je Etage: Seite „Grundriss“, Variante der Übersicht und Editor (Einstellungen → Haus).
 * Je Etage ein Bild (PNG, JPG, WebP, SVG) oder ein leeres Raster; die Räume sind Flächen darauf (Rechteck oder Vieleck,
 * bei SVG auch per Klick übernommen). Auf dem Plan: Temperatur als Flächenfarbe (Grenzen wie die Klimaseite), offene
 * Fenster, Licht, Bewegung, Kameras, Saugroboter unterwegs. Tipp auf den Raum → Raumseite, aufs Licht → Raumlicht an/aus, auf die Kamera → Livebild.
 * Geräte lassen sich im Editor frei auf den Plan setzen (`items`); nicht platzierte bleiben als Symbolreihe unterm Raumnamen.
 * Türen und Treppen (`doors`, Treppe mit k: "treppe") setzt das Werkzeug „Türen“ (Türen bei SVG-Plänen erkannt und vorgeschlagen);
 * die Bewegungsspur läuft durch die Türen und beim Etagenwechsel zur Treppe.
 * Live: offene platzierte Fenster als Kantenstück, Lichtschein, Bewegung pulsiert, Warnung/Alarm färbt den Raum (Banner).
 * Weitere Gerätearten: Rollläden, Rauch-/Wassermelder, Steckdosen, Heizkreise. Zeitreise: Verlauf der letzten 24 h.
 * Wandpanel: neuer Alarm → Sprung auf den Grundriss (gpAlarmJump, gerufen aus panel-alarmseite.js).
 * Erweiterungen, je einzeln abschaltbar (Layout grundriss.<schalter>, FEATS): Außenbereiche (Bereiche einer Außen-Etage auf
 * dem Plan, PV/Speicher/Wallbox als Symbole), Verbrauch je Raum, Energiefluss von PV/Speicher zu den Räumen, Tagesspanne
 * (Max − Min der letzten 24 h), langer Tipp (Szenen des Raums), „Alles aus“ je Etage, Bewegungsspur, gestapelte 3D-Ansicht mit skizziertem Dach.
 * Bilder liefert grundriss.py (nur angemeldet, daher per fetchWithAuth als Blob). Layout `grundriss`, siehe grundriss.py.
 * Design „3D-Haus“: Etagen aus dem Hauspaket statt des gezeichneten Plans (grundriss-haus.js, plaene()).
 * 3D-Ansicht (grundriss-3d.js) und Editor (grundriss-editor.js) lädt das Panel erst bei Bedarf (load3d, mountEditor). */

import { DOMAIN } from "./version.js";
import { DEFAULT_LAYOUT, dc, entName, esc, icon, isOn, NF0, NF1, num, powerW, setHidden, setText, weit } from "./grundlagen.js";
import { pvPanel, pvPath } from "./kameras.js";
import { svPanel, SV_PANEL } from "./solar.js";
import { alertsByArea, ALARMS, evalAlerts } from "./warnungen.js";
import { isPower, sameDevice } from "./erkennung.js";
import { COMFORT, roomTarget, tempDev } from "./klima.js";
import { buehneHTML, setzeBoden, updateBuehne } from "./buehne.js";
import { hausAn, hausPlaene, hausSeite, hausStil, hausWartet } from "./grundriss-haus.js";
import { sgAreas, sgCanAreas, sgEnts, sgStatus, sgWatch } from "./saugroboter.js";

const IMG_URL = `/api/${DOMAIN}/grundriss`;
const GRID = [1000, 700];                     // Raster ohne Bild
// „Nur Mauern“: Helligkeit wird zu Durchsichtigkeit (Weiß und fast Weiß ab 92 % verschwinden), was bleibt,
// bekommt die Textfarbe des Themas (.gpwf). Durchsichtige Stellen des Bildes bleiben durchsichtig.
const wallsFilter = (id) => `<filter id="${id}" color-interpolation-filters="sRGB"><feColorMatrix type="matrix" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 -.2551 -.8582 -.0866 0 1.1" result="m"/><feComposite in="m" in2="SourceAlpha" operator="in" result="a"/><feFlood class="gpwf"/><feComposite in2="a" operator="in"/></filter>`;
const lookCls = (c) => `look-${c.look || "dim"}`;
const lookFx = (c, id) => (c.look === "walls" ? ` filter="url(#${id})"` : "");

/* ------------------------------------------------------------------------ */
/*  Daten                                                                    */
/* ------------------------------------------------------------------------ */
const gpCfg = (L) => ({ ...DEFAULT_LAYOUT.grundriss, ...((L && L.grundriss) || {}) });
const gpFloorCfg = (L, fid) => (gpCfg(L).floors || {})[fid] || null;
/** Gibt es mindestens eine Etage mit markierten Räumen? (Menüpunkt, Übersicht-Variante) */
const planOn = (L) => Object.values(gpCfg(L).floors || {}).some((f) => f && f.rooms && f.rooms.length);
/** Etagen mit Plan in der Reihenfolge des Hausmodells: [{ f, c }] */
const planFloors = (m, L) => (m ? m.floors : []).map((f) => ({ f, c: gpFloorCfg(L, f.id) })).filter((x) => x.c && x.c.rooms && x.c.rooms.length);

/** Pläne, die dieses Gerät zeigt: die Etagen aus dem Hauspaket (Design „3D-Haus“), nach „Plan“ (p._gpArt = "flach") und sonst die gezeichneten */
function plaene(p) {
  const gez = planFloors(p._model, p._layout);
  const haus = p._gpArt !== "flach" && hausAn(p) ? hausPlaene(p._model, p._layout, gez) : [];
  return haus.length ? haus : gez;
}

const tempColor = (t, soll = null) => { const r = tempDev(t, soll); return r ? r.col : null; };

/** Schalter der Erweiterungen (Einstellungen → Haus → Grundriss), Standard an */
const FEATS = [
  ["aussen", "Außenbereich", "Bereiche der Außen-Etage (Garten, Carport …) lassen sich auf den Plan zeichnen; schraffiert, ohne Temperaturfarbe"],
  ["verbrauch", "Verbrauch je Raum", "Summe der Leistungssensoren des Raums unter der Temperatur (ab 5 W)"],
  ["fluss", "Energiefluss", "Linien von PV bzw. Speicher (als Symbol auf dem Plan) zu Räumen über 100 W; am Wandpanel unbewegt"],
  ["spanne", "Tagesspanne", "Knopf „Spanne“ auf der Seite Grundriss: Max − Min der letzten 24 h je Raum statt der Abweichung"],
  ["langtipp", "Langer Tipp auf einen Raum", "Menü mit den Szenen des Raums, „Licht aus“ und „Raum öffnen“"],
  ["alles_aus", "„Alles aus“ je Etage", "Knopf oben rechts im Plan: schaltet alle Lichter der Etage aus (mit Rückfrage wie im Schnellzugriff)"],
  ["spur", "Bewegungsspur", "Die letzten Bewegungen (15 min, höchstens 8 Schritte) als verblassende Spur von Melder zu Melder, durch die Türen und beim Etagenwechsel zur Treppe (Werkzeug „Türen“ im Editor; ein Raum ganz ohne gesetzte Tür wird über die Mitte seiner gemeinsamen Wände erreicht)"],
  ["drei_d", "3D-Ansicht", "Auf breiten Bildschirmen (nicht am Wandpanel) Standard: alle Etagen schräg übereinander, Tipp zeigt eine Etage allein"],
  ["dach", "Dach in der 3D-Ansicht", "Dach (Glasdach oder Bauplan) über der obersten Etage (umschließendes Rechteck der Räume), in der 3D-Ansicht per Knopf „Dach“ ein- und ausblendbar"],
  ["sauger_karte", "Karte des Saugroboters", "Karte des Saugroboters (z. B. Roborock: Wände, gefahrener Weg, Roboter) als Ebene auf einer Etage; ausrichten im Editor mit dem Werkzeug „Saugerkarte“. Was die Karte zeigt, stellt man in den Optionen der Saugroboter-Integration ein"],
  ["pv_dach", "PV-Anlage auf dem Dach", "Module je String auf der passenden Dachfläche (Strings aus der Solar-Visualisierung, sonst ein Feld mit der PV-Leistung); leuchten nach aktueller Leistung, Tipp öffnet die Solar-Visualisierung"],
];
/** Erweiterungen im eigenen Abschnitt „Dach und 3D-Ansicht“ */
const FEATS_3D = ["drei_d", "dach", "pv_dach"];
/** Dachformen der 3D-Ansicht: Name, Neigung in Grad */
const ROOFS = [["sattel", "Satteldach", 35], ["walm", "Walmdach", 35], ["pult", "Pultdach", 12], ["flach", "Flachdach", 0]];
/** Darstellung des Dachs: Glas (Standard) oder Bauplan */
const ROOF_STYLES = [["glas", "Glasdach (bläulich durchsichtig, leuchtende Kanten)"], ["plan", "Bauplan (Linien mit Sparren und First)"]];
const feat = (L, k) => gpCfg(L)[k] !== false;

/** Bereiche der Außen-Etagen (Garten, Carport …) */
const outdoorIds = (m) => m._gpOut || (m._gpOut = new Set((m.outdoor || []).flatMap((f) => f.areas.map((a) => a.id))));
/** Räume eines Plans, die gezeigt werden: Außenbereiche auf Innen-Etagen nur mit Schalter „Außenbereich“ */
const shownRooms = (m, L, f, c) => {
  const out = outdoorIds(m), aussen = feat(L, "aussen") || f.outdoor;
  return c.rooms.filter((r) => m.areas.has(r.area) && (aussen || !out.has(r.area)));
};

/** Rechteck der Außenmauern [x0, y0, x1, y1]: im Editor gesetzt (walls), sonst das umschließende Rechteck der Innenräume.
 *  Außen-Etagen ohne gesetzten Rahmen haben keins (werden nicht ausgerichtet). */
function wallRect(m, L, f, c) {
  if (c.walls && c.walls.length === 4) return c.walls;
  if (!m || f.outdoor) return null;
  const out = outdoorIds(m), pts = shownRooms(m, L, f, c).filter((r) => !out.has(r.area)).flatMap((r) => r.pts);
  if (!pts.length) return null;
  const xs = pts.map((q) => q[0]), ys = pts.map((q) => q[1]), r = [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
  return r[2] - r[0] > 0 && r[3] - r[1] > 0 ? r : null;
}
/** Ausschnitt je Etage [x, y, w, h] in Bildpunkten der Etage: Alle Etagen mit Außenmauern bekommen denselben Maßstab und dieselbe
 *  Lage der Mauern (Bezug = erste Etage) und einen gemeinsamen Rahmen um alles, was auf irgendeiner Etage gezeichnet ist (Räume,
 *  Außenbereiche, platzierte Geräte), plus Rand. Dadurch sind die Pläne nebeneinander, beim Wechseln und in 3D gleich groß und
 *  deckungsgleich. Etagen ohne Mauern zeigen wie bisher das ganze Bild. */
function planViews(m, L) {
  const G = gpCfg(L), key = G.floors;
  if (_views.key === key && _views.m === m && _views.aussen === feat(L, "aussen")) return _views.map;
  const map = new Map(), al = [];
  for (const { f, c } of planFloors(m, L)) {
    const W = c.w || GRID[0], H = c.h || GRID[1], r = wallRect(m, L, f, c);
    map.set(f.id, [0, 0, W, H]);
    if (r) al.push({ f, c, r });
  }
  if (al.length) {
    const R = al[0].r, rw = R[2] - R[0], rh = R[3] - R[1], rx = (R[0] + R[2]) / 2, ry = (R[1] + R[3]) / 2;
    // Abbildung Etage → Bezug: Mitte der Mauern auf Mitte, Maßstab aus Breite und Höhe gemittelt
    for (const a of al) {
      a.s = (rw / (a.r[2] - a.r[0]) + rh / (a.r[3] - a.r[1])) / 2;
      a.cx = (a.r[0] + a.r[2]) / 2; a.cy = (a.r[1] + a.r[3]) / 2;
    }
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    const add = (a, x, y) => {
      const u = (x - a.cx) * a.s + rx, v = (y - a.cy) * a.s + ry;
      x0 = Math.min(x0, u); y0 = Math.min(y0, v); x1 = Math.max(x1, u); y1 = Math.max(y1, v);
    };
    for (const a of al) {
      add(a, a.r[0], a.r[1]); add(a, a.r[2], a.r[3]);
      for (const r of shownRooms(m, L, a.f, a.c)) for (const q of r.pts) add(a, q[0], q[1]);
      for (const it of a.c.items || []) add(a, it.x, it.y);
    }
    const pad = Math.max(x1 - x0, y1 - y0) * 0.04;
    x0 -= pad; y0 -= pad; x1 += pad; y1 += pad;
    for (const a of al) map.set(a.f.id, [(x0 - rx) / a.s + a.cx, (y0 - ry) / a.s + a.cy, (x1 - x0) / a.s, (y1 - y0) / a.s].map(r1));
  }
  Object.assign(_views, { key, m, aussen: feat(L, "aussen"), map });
  return map;
}
const _views = { key: null, m: null, aussen: null, map: null };
/** Ausschnitt einer Etage (siehe planViews) */
const planView = (p, f, c) => c.view || planViews(p._model, p._layout).get(f.id) || [0, 0, c.w || GRID[0], c.h || GRID[1]];

/** Dachboden der 3D-Ansicht: Raum aus `grundriss.dachboden` (nur Innenräume); als eigener Plan im Dach mit dieser Etagen-ID.
 *  Den Plan dazu (Fläche = Grundfläche des Dachs) legt grundriss-3d.js beim Aufbau in p._gpAttic ab. */
const ATTIC = "_dachboden";
function atticArea(m, L) {
  const id = gpCfg(L).dachboden, a = id && m ? m.areas.get(id) : null;
  return a && !outdoorIds(m).has(id) ? a : null;
}
/** Plan einer Etage aus dem Layout bzw. der Dachboden */
const floorPlan = (c, fid) => (fid === ATTIC ? c._gpAttic || null : (plaene(c).find((x) => x.f.id === fid) || {}).c || gpFloorCfg(c._layout, fid));

/** Energie-Symbole (frei platzierbar, gehören zu keinem Raum): PV, Speicher, Wallbox */
function energyDevs(m) {
  const E = m && m.energy;
  if (!E) return [];
  return [[E.pv, "pv"], [E.bat, "bat"], [E.wb, "wb"]].filter(([e]) => e).map(([e, kind]) => ({ e, kind }));
}
/** Saugroboter (frei platzierbar, z. B. an der Station; gehören zu keinem Raum) */
const vacDevs = (h, L) => sgEnts(h, L).map((e) => ({ e, kind: "vac" }));
/** Alle frei platzierbaren Geräte ohne Raum (Editor-Gruppe „Ohne Raum“) */
const freeDevs = (m, h, L) => [...energyDevs(m), ...vacDevs(h, L)];

/** Karte des Saugroboters: image-Entitäten am Gerät eines Saugers (Roborock: eine je Saugerkarte), sonst alle image.* */
function smapEnts(h, L) {
  if (!h || !h.states) return [];
  const own = [...new Set(sgEnts(h, L).flatMap((v) => sameDevice(h, v).filter((e) => e.startsWith("image."))))];
  return (own.length ? own : Object.keys(h.states).filter((e) => e.startsWith("image."))).sort();
}
/** Adresse des Kartenbilds; der Zustand (Zeit der letzten Änderung) hängt dran, damit ein neues Bild nicht aus dem Cache kommt */
function smapURL(h, eid) {
  const st = h && h.states[eid], pic = st && st.attributes.entity_picture;
  if (!pic || isUnavSt(st)) return "";
  if (!pic.startsWith("/")) return pic;
  const u = typeof h.hassUrl === "function" ? h.hassUrl(pic) : pic;
  return `${u}${u.includes("?") ? "&" : "?"}v=${encodeURIComponent(st.state)}`;
}
/** Lage der Karte als CSS (Prozent des Ausschnitts V = [x, y, w, h]) */
const smapCss = (sm, V) => `left:${r1(((sm.cx - V[0]) / V[2]) * 100)}%;top:${r1(((sm.cy - V[1]) / V[3]) * 100)}%;width:${r1((sm.s / V[2]) * 100)}%;transform:translate(-50%,-50%) ${sm.m ? `matrix(${sm.m.map((v) => v.toFixed(5)).join(",")},0,0) ` : ""}rotate(${sm.r || 0}deg);opacity:${sm.o ?? 0.8}`;
const kwTxt = (w) => (Math.abs(w) >= 1000 ? `${NF1.format(w / 1000)} kW` : `${NF0.format(Math.round(w))} W`);
/** Leistung eines Energie-Symbols in W; Speicher: positiv = lädt, negativ = entlädt (wie die Energieseite) */
function enPower(h, m, e, kind) {
  const w = powerW(h.states[e]);
  if (w === null) return null;
  return kind === "bat" && m.energy && m.energy.batInv ? -w : w;
}

/** Leistungssensoren je Raum (einer je Gerät; ohne PV/Netz/Haus/Speicher/Wallbox): Map Bereich → [Entitäten] */
let _pow = { ents: null, m: null, map: new Map() };
const PHASE_RE = /\b(l[123]|phase)\b/i;
function areaPower(h, m) {
  const ents = h.entities || {};
  if (_pow.ents === ents && _pow.m === m) return _pow.map;
  const E = m.energy || {}, skip = new Set([E.pv, E.grid, E.house, E.bat, E.wb].filter(Boolean)), devs = h.devices || {};
  const byDev = new Map();
  for (const [e, r] of Object.entries(ents)) {
    if (!e.startsWith("sensor.") || r.hidden || r.hidden_by || r.disabled_by || r.entity_category || skip.has(e)) continue;
    const st = h.states[e];
    if (!st || !isPower(st) || dc(st) === "energy") continue;
    const area = r.area_id || (r.device_id && devs[r.device_id] && devs[r.device_id].area_id) || null;
    if (!area || !m.areas.has(area)) continue;
    const key = r.device_id || e, old = byDev.get(key);
    // je Gerät ein Sensor, die Summe statt einzelner Phasen
    if (!old || (PHASE_RE.test(old.e) && !PHASE_RE.test(e))) byDev.set(key, { e, area });
  }
  const map = new Map();
  for (const { e, area } of byDev.values()) { if (!map.has(area)) map.set(area, []); map.get(area).push(e); }
  _pow = { ents, m, map };
  return map;
}
const roomWatt = (h, list) => {
  let sum = null;
  for (const e of list || []) { const w = powerW(h.states[e]); if (w !== null && w > 0) sum = (sum || 0) + w; }
  return sum;
};

/* Bilder: einmal je Name laden (Namen ändern sich mit dem Inhalt) */
const _blobs = new Map(), _urls = new Map();
function imgURL(h, name) {
  if (!_blobs.has(name)) {
    _blobs.set(name, h.fetchWithAuth(`${IMG_URL}/${encodeURIComponent(name)}`)
      .then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.blob(); })
      .then((b) => { const u = URL.createObjectURL(b); _urls.set(name, u); return u; })
      .catch((err) => { _blobs.delete(name); throw err; }));
  }
  return _blobs.get(name);
}

/* ------------------------------------------------------------------------ */
/*  Geometrie                                                                */
/* ------------------------------------------------------------------------ */
const ptsAttr = (pts) => pts.map(([x, y]) => `${x},${y}`).join(" ");
function inside(pts, x, y) {
  let r = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const [xi, yi] = pts[i], [xj, yj] = pts[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) r = !r;
  }
  return r;
}
function segDist(px, py, [ax, ay], [bx, by]) {
  const dx = bx - ax, dy = by - ay, l = dx * dx + dy * dy;
  const t = l ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / l)) : 0;
  const x = ax + t * dx, y = ay + t * dy;
  return { d: Math.hypot(px - x, py - y), x, y };
}
const edgeDist = (pts, x, y) => Math.min(...pts.map((p, i) => segDist(x, y, p, pts[(i + 1) % pts.length]).d));
/** Platz für die Beschriftung: Punkt im Inneren mit dem größten Abstand zum Rand (Raster 14 × 14 über dem Rahmen). */
function labelPoint(pts) {
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  let best = [(x0 + x1) / 2, (y0 + y1) / 2], bd = -1;
  const N = 14;
  for (let i = 0; i <= N; i++) for (let j = 0; j <= N; j++) {
    const x = x0 + ((x1 - x0) * i) / N, y = y0 + ((y1 - y0) * j) / N;
    if (!inside(pts, x, y)) continue;
    const d = edgeDist(pts, x, y);
    if (d > bd) { bd = d; best = [x, y]; }
  }
  return best;
}
/** Platz der Beschriftung eines Raums: vorgegeben (Hauspaket) oder gerechnet */
const labelOf = (r) => r.lab || labelPoint(r.pts);
const r1 = (v) => Math.round(v * 10) / 10;

/* ------------------------------------------------------------------------ */
/*  Geräte (frei platzierbar)                                                */
/* ------------------------------------------------------------------------ */
const SMOKE_DC = new Set(["smoke", "gas", "carbon_monoxide", "heat"]);
const dcOf = (h, e) => ((h.states[e] && h.states[e].attributes.device_class) || "");
/** Platzierbare Geräte eines Raums: Lichter, Fenster/Türen, Bewegung, Kameras, Rollläden, Rauch-/Wassermelder,
 *  Steckdosen (Schalter mit Geräteklasse „outlet“) und Heizkreise (Thermostate) */
function devList(a, h) {
  const out = [], seen = new Set(), g = a.groups || {};
  const add = (list, kind) => (list || []).forEach((e) => { if (!seen.has(e)) { seen.add(e); out.push({ e, kind }); } });
  const safety = (g.safety || []).filter((e) => e.startsWith("binary_sensor."));
  add(a.lights, "light"); add(a.contacts, "contact"); add(a.presence, "motion"); add(g.camera, "camera");
  add(a.covers, "cover");
  add(safety.filter((e) => SMOKE_DC.has(dcOf(h, e))), "smoke"); add(safety.filter((e) => dcOf(h, e) === "moisture"), "water");
  add((g.switch || []).filter((e) => e.startsWith("switch.") && dcOf(h, e) === "outlet"), "outlet");
  add((a.climates || []).filter((e) => e.startsWith("climate.")), "heat");
  return out;
}
/** Leistungssensor am Gerät einer Steckdose (für die Watt-Anzeige) */
const outletPower = (h, e) => sameDevice(h, e).find((x) => x.startsWith("sensor.") && isPower(h.states[x])) || "";
const isDoor = (st) => !!st && /door|garage/.test(st.attributes.device_class || "");
function devIcon(h, e, kind, on) {
  if (kind === "light") return on ? "mdi:lightbulb-on" : "mdi:lightbulb-outline";
  if (kind === "contact") return isDoor(h.states[e]) ? (on ? "mdi:door-open" : "mdi:door-closed") : (on ? "mdi:window-open-variant" : "mdi:window-closed-variant");
  if (kind === "motion") return on ? "mdi:motion-sensor" : "mdi:motion-sensor-off";
  if (kind === "cover") return on ? "mdi:window-shutter-open" : "mdi:window-shutter";
  if (kind === "smoke") return on ? "mdi:smoke-detector-variant-alert" : "mdi:smoke-detector-variant";
  if (kind === "water") return on ? "mdi:water-alert" : "mdi:water-outline";
  if (kind === "outlet") return on ? "mdi:power-socket-de" : "mdi:power-socket-de";
  if (kind === "heat") return "mdi:heating-coil";
  if (kind === "pv") return "mdi:solar-power-variant";
  if (kind === "bat") return on ? "mdi:home-battery" : "mdi:home-battery-outline";
  if (kind === "wb") return on ? "mdi:ev-station" : "mdi:ev-plug-type2";
  if (kind === "vac") return h.states[e] && h.states[e].state === "error" ? "mdi:robot-vacuum-alert" : "mdi:robot-vacuum";
  return "mdi:cctv";
}
/** Kamera öffnen: Livebild in Protect, sonst Detaildialog */
const camAct = (p, ce) => (pvPanel(p._hass) ? `data-act="link" data-path="${esc(pvPath("live", ce))}"` : `data-act="more" data-eid="${esc(ce)}"`);
/** Platzierte Geräte der Etage, deren Raum auf dem Plan liegt: Map Entität → {x, y, kind, area} */
function placedDevs(h, m, c, L) {
  const kinds = new Map();
  for (const r of c.rooms) { const a = m.areas.get(r.area); if (a) devList(a, h).forEach((d) => kinds.set(d.e, { kind: d.kind, area: a })); }
  freeDevs(m, h, L).forEach((d) => kinds.set(d.e, { kind: d.kind, area: null }));
  const out = new Map();
  for (const it of c.items || []) { const k = kinds.get(it.e); if (k) out.set(it.e, { x: it.x, y: it.y, ...k }); }
  return out;
}

/* ------------------------------------------------------------------------ */
/*  Ansicht                                                                  */
/* ------------------------------------------------------------------------ */
function floorSel(p, list) {
  let id = p._gpFloor;
  if (!id) try { id = localStorage.getItem("hv-gp-floor"); } catch (err) { /* egal */ }
  return (list.find((x) => x.f.id === id) || list.find((x) => x.c.haus === "eg") || list[0]).f.id;
}

/** Kantenstück eines offenen Fensters: Stück der nächsten Wand des Raums um die Stelle des Symbols */
function edgeSeg(pts, x, y, len) {
  let best = null;
  pts.forEach((pa, i) => {
    const pb = pts[(i + 1) % pts.length], sd = segDist(x, y, pa, pb);
    if (!best || sd.d < best.d) best = { ...sd, pa, pb };
  });
  if (!best) return null;
  const [ax, ay] = best.pa, [bx, by] = best.pb, L = Math.hypot(bx - ax, by - ay);
  if (!L) return null;
  const t = Math.hypot(best.x - ax, best.y - ay) / L, hw = len / 2 / L;
  const t0 = Math.max(0, t - hw), t1 = Math.min(1, t + hw);
  return [ax + (bx - ax) * t0, ay + (by - ay) * t0, ax + (bx - ax) * t1, ay + (by - ay) * t1].map(r1);
}
const svgId = (fid) => `gp${String(fid).replace(/[^A-Za-z0-9_-]/g, "_")}`;

/** Ein Plan (eine Etage): SVG mit Bild und Flächen, darüber die Beschriftungen als HTML. */
function planHTML(p, f, c, zm = false) {
  const W = c.w || GRID[0], H = c.h || GRID[1], m = p._model, h = p._hass, L = p._layout, gid = svgId(f.id);
  // gemeinsamer Ausschnitt aller Etagen (Außenmauern gleich groß); Beschriftungen in Prozent davon
  const V = planView(p, f, c), vb = V.join(" "), px = (x) => r1(((x - V[0]) / V[2]) * 100), py = (y) => r1(((y - V[1]) / V[3]) * 100);
  const rooms = shownRooms(m, L, f, c), placed = placedDevs(h, m, c, L), free = (list) => (list || []).filter((e) => !placed.has(e));
  const roomIdx = new Map(rooms.map((r, i) => [r.area, i])), out = outdoorIds(m);
  // langer Tipp auf Fläche oder Beschriftung: Szenen des Raums (basis.js ruft gp-menu)
  const long = feat(L, "langtipp") ? ' data-long="gp"' : "";
  const polys = rooms.map((r) => `<polygon class="gpr${out.has(r.area) ? " out" : ""}" data-area="${esc(r.area)}" data-act="go" data-to="raum/${esc(r.area)}"${long}${out.has(r.area) ? ` style="fill:url(#${gid}-ha)"` : ""} points="${ptsAttr(r.pts)}"/>`).join("");
  const hits = `<g>${rooms.map((r) => `<polygon class="gphit" data-area="${esc(r.area)}" data-act="go" data-to="raum/${esc(r.area)}"${long} points="${ptsAttr(r.pts)}"/>`).join("")}</g>`;
  // Lichtschein: über die ganze Fläche (Lichter der Symbolreihe) bzw. um eine platzierte Leuchte, auf den Raum beschnitten
  const clips = rooms.map((r, i) => `<clipPath id="${gid}-c${i}"><polygon points="${ptsAttr(r.pts)}"/></clipPath>`).join("");
  const glowR = rooms.map((r) => `<polygon class="gpglr" data-area="${esc(r.area)}" points="${ptsAttr(r.pts)}" fill="url(#${gid}-rg)"/>`).join("");
  const R = Math.max(W, H) * 0.12, len = Math.max(W, H) * 0.05;
  const fx = [...placed].map(([e, d]) => {
    const i = d.area ? roomIdx.get(d.area.id) : undefined;
    if (i === undefined) return "";
    if (d.kind === "light") return `<circle class="gpglow" data-eid="${esc(e)}" cx="${d.x}" cy="${d.y}" r="${r1(R)}" fill="url(#${gid}-lg)" clip-path="url(#${gid}-c${i})"/>`;
    if (d.kind === "contact") {
      const sg = edgeSeg(rooms[i].pts, d.x, d.y, len);
      return sg ? `<line class="gpedge" data-eid="${esc(e)}" x1="${sg[0]}" y1="${sg[1]}" x2="${sg[2]}" y2="${sg[3]}"/>` : "";
    }
    return "";
  }).join("");
  const defs = `<defs>${clips}<radialGradient id="${gid}-lg"><stop offset="0" stop-color="#ffc457" stop-opacity=".8"/><stop offset=".55" stop-color="#ffb347" stop-opacity=".3"/><stop offset="1" stop-color="#ffb347" stop-opacity="0"/></radialGradient>
    <radialGradient id="${gid}-rg" r=".75"><stop offset="0" stop-color="#ffc457" stop-opacity=".42"/><stop offset="1" stop-color="#ffb347" stop-opacity=".1"/></radialGradient>
    <pattern id="${gid}-ha" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(45) scale(${r1(Math.max(W, H) / 1000)})"><rect width="14" height="14" fill="rgba(110,200,120,.07)"/><line x1="0" y1="0" x2="0" y2="14" stroke="rgba(130,210,140,.28)" stroke-width="3"/></pattern></defs>`;
  const lbls = rooms.map((r) => {
    const a = m.areas.get(r.area), [x, y] = labelOf(r), cams = free(a.groups.camera), lights = free(a.lights);
    // Paketkamera und unsichere Streams nur, wenn es keine andere gibt
    const ce = cams.find((e) => !/package|paket|insecure/i.test(e)) || cams[0];
    const cam = ce ? camAct(p, ce) : "";
    // Rauch-/Wassermelder ohne eigenes Symbol erscheinen nur bei Alarm in der Reihe
    const safe = free(devList(a, h).filter((d) => d.kind === "smoke" || d.kind === "water").map((d) => d.e));
    // Symbolreihe nur für Geräte, die nicht frei auf dem Plan sitzen
    return `<div class="gpl${out.has(a.id) ? " out" : ""}" data-area="${esc(a.id)}" tabindex="0" role="button" data-act="go" data-to="raum/${esc(a.id)}"${long} data-c="${esc(free(a.contacts).join())}" data-m="${esc(free(a.presence).join())}" data-l="${esc(lights.join())}" data-s="${esc(safe.join())}" style="left:${px(x)}%;top:${py(y)}%">
      <span class="gpn">${esc(a.name)}</span><span class="gpt"></span><span class="gpdv"></span>${feat(L, "verbrauch") ? `<span class="gppw" hidden>${icon("mdi:flash")}<b></b></span>` : ""}
      <span class="gpi">${safe.length ? `<span class="gpb gpalm" hidden title="Alarm">${icon("mdi:alarm-light")}</span>` : ""}${a.climates.length ? `<span class="gpb gpheat" hidden title="Heizt">${icon("mdi:fire")}</span>` : ""}${lights.length ? `<button class="gpb gpli" data-act="gp-light" data-area="${esc(a.id)}" data-eids="${esc(lights.join())}" title="Licht im Raum an/aus" aria-label="Licht ${esc(a.name)}">${icon("mdi:lightbulb-outline")}</button>` : ""}<span class="gpb gpwin" hidden title="Fenster offen">${icon("mdi:window-open-variant")}<b></b></span><span class="gpb gpmot" hidden title="Bewegung">${icon("mdi:motion-sensor")}</span><span class="gpb gpvac" hidden title="Saugroboter ist hier unterwegs">${icon("mdi:robot-vacuum")}</span>${cam ? `<button class="gpb gpcam" ${cam} title="Kamera: Livebild" aria-label="Kamera ${esc(a.name)}">${icon("mdi:cctv")}</button>` : ""}</span></div>`;
  }).join("");
  const devs = [...placed].map(([e, d]) => {
    const pos = `style="left:${px(d.x)}%;top:${py(d.y)}%"`, nm = esc(entName(h, e, d.area || undefined));
    const act = d.kind === "light" || d.kind === "outlet" ? `data-act="gp-dev"` : d.kind === "camera" ? camAct(p, e)
      : d.kind === "vac" && sgCanAreas(h, e) ? `data-act="sg-raeume" data-eid="${esc(e)}"` : `data-act="more" data-eid="${esc(e)}"`;
    const pw = d.kind === "outlet" ? outletPower(h, e) : "";
    const val = d.kind === "cover" || pw || d.kind === "pv" || d.kind === "bat" || d.kind === "wb" || d.kind === "vac" ? '<b class="gpv"></b>' : "";
    return `<button class="gpb gpd k-${d.kind}" data-eid="${esc(e)}" data-kind="${d.kind}"${pw ? ` data-pw="${esc(pw)}"` : ""} ${act} ${pos} title="${nm}" aria-label="${nm}">${icon(devIcon(h, e, d.kind, false))}${val}</button>`;
  }).join("");
  // Karte des Saugroboters (Wände, Weg, Roboter, live von der Integration gezeichnet); Bild setzt updatePlan
  const sm = feat(L, "sauger_karte") && c.smap && h.states[c.smap.e] ? c.smap : null;
  const smap = sm ? `<img class="gpsm" data-eid="${esc(sm.e)}" alt="" hidden style="${smapCss(sm, V)}">` : "";
  const grid = c.img || c.haus ? "" : `<rect class="gpgrid" x="${V[0]}" y="${V[1]}" width="${V[2]}" height="${V[3]}"/>`;
  // „Alles aus“: alle Lichter der Etage (Rückfrage wie im Schnellzugriff, basis.js)
  const lights = feat(L, "alles_aus") ? [...new Set(rooms.flatMap((r) => m.areas.get(r.area).lights))] : [];
  const off = lights.length ? `<button class="gpb gpoff" data-act="lights-off" data-confirm="1" data-eids="${esc(lights.join(","))}" title="Alle Lichter der Etage ausschalten">${icon("mdi:lightbulb-group-off-outline")}<span>Alles aus</span></button>` : "";
  // Zoom (nur flache Ansicht der eigenen Seite): Plan in einer Ebene .gpzm, Knöpfe bleiben fest am Rand
  const Z = zm && p._gpZoom && p._gpZoom.f === f.id && p._gpZoom.z > 1 ? p._gpZoom : null;
  const zst = Z ? ` style="${zoomCss(Z)}"` : "";
  const zb = zm ? `<div class="gpzb"><button class="gpb" data-act="gp-zoom" data-z="in" title="Vergrößern" aria-label="Vergrößern">${icon("mdi:plus")}</button><button class="gpb" data-act="gp-zoom" data-z="out" title="Verkleinern" aria-label="Verkleinern"${Z ? "" : " disabled"}>${icon("mdi:minus")}</button><button class="gpb" data-act="gp-zoom" data-z="0" title="Ganze Etage" aria-label="Ganze Etage"${Z ? "" : " hidden"}>${icon("mdi:fit-to-screen-outline")}</button></div>` : "";
  // Etage aus dem Hauspaket: Farbe, Energiefluss und Spur in eigenen Ebenen, damit die Maske des Bodens (setzeBoden) Wände und Möbel frei lässt
  const farbe = `<g class="gprs">${polys}</g>`, wege = `<g class="gpflow"></g><g class="gptrail"></g>`;
  const ebene = (cls, inhalt) => `<svg class="dzboden ${cls}" viewBox="${vb}" preserveAspectRatio="none">${inhalt}</svg>`;
  return `<div class="gpwrap"><div class="gpbox${c.haus ? " haus" : ""}${c.boden ? " boden" : ""}${zm ? " zm" : ""}${Z ? " zoomed" : ""}" data-u="gplan" data-floor="${esc(f.id)}" style="aspect-ratio:${V[2]}/${V[3]};--gpar:${V[2] / V[3]};--z:${Z ? Z.z : 1}">
      <div class="gpzm"${zst}>${c.haus ? buehneHTML(p, `etage:${c.haus}`, { ohneBindung: true }) : c.img ? bgHTML(c, W, H, gid, vb) : ""}${c.haus ? ebene("gpfarbe", farbe) + ebene("gpwege", wege) : ""}<svg viewBox="${vb}" preserveAspectRatio="none">${defs}${grid}${c.haus ? hits : farbe}<g class="gpfx">${glowR}${fx}${c.haus ? '<g class="gptrail gptxt"></g>' : wege}</g></svg>${smap}
      <div class="gpls">${lbls}${devs}</div></div>${off}${zb}</div></div>`;
}

/** Bild der Etage als eigene Ebene unter dem Plan: wird bei Zustandsänderungen (Zeitreise, Licht, Farben) nicht neu gezeichnet.
 *  Ein schon geladenes Bild steht gleich im HTML, damit es beim Neuaufbau nicht leer aufblitzt. */
function bgHTML(c, W, H, gid, vb) {
  const u = _urls.get(c.img);
  return `<svg class="gpbg" viewBox="${vb}" preserveAspectRatio="none" aria-hidden="true">${c.look === "walls" ? `<defs>${wallsFilter(`${gid}-wm`)}</defs>` : ""}<image class="gpimg ${lookCls(c)}"${lookFx(c, `${gid}-wm`)}${u ? ` href="${esc(u)}"` : ""} width="${W}" height="${H}" preserveAspectRatio="none"/></svg>`;
}

/** Seite „Grundriss“ bzw. Variante der Übersicht (ov = true: ohne eigene Überschrift). */
/* ------------------------------------------------------------------------ */
/*  PV-Anlage auf dem Dach                                                    */
/* ------------------------------------------------------------------------ */
/** Dachfläche je String: automatisch (nach Ausrichtung) oder Himmelsrichtung; Ausrichtung wie Solar-Visualisierung (0 = Süd, −90 = Ost, 90 = West) */
const PV_SIDES = [["auto", "Automatisch"], ["s", "Süden"], ["w", "Westen"], ["n", "Norden"], ["o", "Osten"]];
const SIDE_AZ = { s: 0, w: 90, n: 180, o: -90 };
/** Richtung Norden im Plan (Grad im Uhrzeigersinn) */
const NORTHS = [[0, "oben"], [90, "rechts"], [180, "unten"], [270, "links"]];
const azTxt = (az) => { const d = ((Math.round(az) % 360) + 540) % 360 - 180; return Math.abs(d) <= 22 ? "Süd" : Math.abs(d) >= 158 ? "Nord" : `${d < 0 ? "Ost" : "West"}${Math.abs(d) < 68 ? " (Süd)" : Math.abs(d) > 112 ? " (Nord)" : ""}`; };

/** PV-Strings: aus der Solar-Visualisierung (kWp, Ausrichtung, Leistung je String), sonst die eigenen Strings
 *  (`grundriss.pv_strings`: Sensor und kWp je String, String 1 mit `pv_kwp`), sonst ein Feld mit der PV-Leistung der Erkennung.
 *  [{ i, kwp, az, e, name }]; e leer = Leistung anteilig aus der Gesamt-PV (fehlender String-Sensor) */
function pvStrings(h, m, L) {
  const G = gpCfg(L), sv = svPanel(h), cfg = (sv && sv.config) || {}, pre = cfg.prefix || "growatt_modbus", side = G.pv_seite || [];
  const az = (i, v) => SIDE_AZ[side[i]] ?? (Number.isFinite(parseFloat(v)) ? parseFloat(v) : 0);
  const out = [];
  (cfg.strings || []).forEach((st, i) => {
    const kwp = Number(st && st.kwp), e = `sensor.${pre}_solar_pv${i + 1}_power`;
    if (kwp > 0) out.push({ i, kwp, az: az(i, st.azimuth), e: h.states[e] ? e : "", name: `String ${i + 1}` });
  });
  if (out.length) return out;
  const E = (m && m.energy) || {}, kwp0 = G.pv_kwp > 0 ? G.pv_kwp : 0;
  const own = (G.pv_strings || []).map((st, i) => {
    const e = st && st.e && h.states[st.e] ? st.e : "", kwp = i === 0 ? kwp0 : Number(st && st.kwp) > 0 ? Number(st.kwp) : 0;
    return { i, e, kwp, set: !!(st && (st.e || kwp > 0)) };
  });
  // mehrere eigene Strings: String 1 immer (ohne Sensor anteilig aus der Gesamt-PV), die übrigen, sobald Sensor oder kWp gesetzt ist
  if (own.slice(1).some((s) => s.set)) {
    return own.filter((s) => (s.i === 0 ? s.e || E.pv : s.set)).map((s) => ({ i: s.i, kwp: s.kwp, az: az(s.i, null), e: s.e, name: `String ${s.i + 1}` }));
  }
  const e0 = (own[0] && own[0].e) || E.pv;
  return e0 ? [{ i: 0, kwp: kwp0, az: az(0, null), e: e0, name: "PV-Anlage" }] : [];
}
/** Sensoren, die das Dach braucht (Bindung, Zeitreise) */
function pvEids(h, m, L) {
  const out = new Set(pvStrings(h, m, L).map((x) => x.e).filter(Boolean)), E = (m && m.energy) || {};
  if (E.pv) out.add(E.pv);
  return [...out];
}
const pvRoofWatch = (el, c) => pvEids(c._hass, c._model, c._layout);

/* ------------------------------------------------------------------------ */
/*  Bei Bedarf geladene Teile: 3D-Ansicht (grundriss-3d.js), Editor          */
/*  (grundriss-editor.js). Das Panel lädt sie erst, wenn sie gezeigt werden. */
/* ------------------------------------------------------------------------ */
let _3d = null, _3dLoad = null, _edLoad = null;
/** 3D-Modul laden; danach baut das Panel die Seite neu auf (bis dahin steht ein leerer Rahmen da) */
function load3d(p) {
  if (!_3dLoad) {
    _3dLoad = import("./grundriss-3d.js").then((m) => {
      _3d = m;
      if (p._view === "grundriss") { p._dirty = true; p._flush(); }
      return m;
    }).catch((err) => { _3dLoad = null; console.warn("Grundriss 3D nicht geladen", err); });
  }
  return _3dLoad;
}
/** Editor laden und am Element einhängen */
function mountEditor(el, p) {
  if (!_edLoad) {
    _edLoad = import("./grundriss-editor.js")
      .catch((err) => { _edLoad = null; console.warn("Grundriss-Editor nicht geladen", err); el.textContent = "Editor konnte nicht geladen werden."; });
  }
  _edLoad.then((m) => { if (m && el.isConnected) m.mountEditor(el, p); });
}
/** Modulfelder auf dem Dach (gibt es nur in der 3D-Ansicht, das Modul ist dann schon geladen) */
const updatePvRoof = (el, c) => { if (_3d) _3d.updatePvRoof(el, c); };

/** Dach sichtbar? (Knopf „Dach“, gemerkt je Browser, Standard sichtbar) */
function roofShown(p) {
  if (p._gpRoof === undefined) { try { p._gpRoof = localStorage.getItem("hv-gp-dach") !== "0"; } catch (err) { p._gpRoof = true; } }
  return p._gpRoof;
}

/** Alle Etagen des Hauspakets nebeneinander: nur auf breiten Bildschirmen */
const alleGeht = (p, list) => list.length > 1 && !p._isNarrow && weit();

function planPageHTML(p, ov = false) {
  const wart = ov ? "" : hausWartet(p);
  if (wart) return wart;
  const list = plaene(p), haus = list.length > 0 && !!list[0].c.haus;
  if (!list.length) {
    return `${ov ? "" : '<div class="ptitle"><h1>Grundriss</h1></div>'}<div class="glass empty">${icon("mdi:floor-plan")}Noch kein Grundriss angelegt.<br>
      <small>Einstellungen → Haus → Grundriss: Bild je Etage hochladen und die Räume markieren.</small></div>${GP_CSS_TAG}`;
  }
  const sel = floorSel(p, list), i = list.findIndex((x) => x.f.id === sel), L = p._layout;
  // 3D: alle Etagen schräg übereinander, nur auf breiten Bildschirmen und nicht am Wandpanel; dort Standard beim Öffnen
  const paket = hausAn(p), can3d = !paket && !ov && list.length > 1 && feat(L, "drei_d") && !p._isNarrow && weit() && !(p._wallIsOn && p._wallIsOn());
  const D3 = can3d && p._gp3d !== false;
  const RF = D3 && feat(L, "dach") && roofShown(p);
  // Breiter Bildschirm ohne 3D: die gewählte und die nächste Etage nebeneinander; mit 3D zeigt der Tipp nur die gewählte
  const alle = haus && !ov && p._gpArt === "alle" && alleGeht(p, list);
  const two = !haus && !can3d && list.length > 1 && !p._isNarrow && weit();
  const shown = alle ? list : two ? [list[i], list[(i + 1) % list.length]] : [list[i]];
  const on = new Set(shown.map((x) => x.f.id));
  const tabs = list.length > 1 ? `<div class="ftabs gptabs">${list.map((x) => `<button class="ftab${on.has(x.f.id) ? " active" : ""}" data-act="gp-floor" data-floor="${esc(x.f.id)}">${esc(x.f.name)}</button>`).join("")}</div>` : "";
  let plans;
  if (D3) {
    // 3D-Ansicht aus grundriss-3d.js, erst beim ersten Bedarf geladen; bis dahin ein leerer Rahmen gleicher Höhe
    plans = _3d ? _3d.stackHTML(p, list, RF) : (load3d(p), '<div class="gp3wait"></div>');
  } else plans = shown.map((x) => `<div class="gpcol">${alle ? `<button class="gpfl" data-act="gp-floor" data-floor="${esc(x.f.id)}">${esc(x.f.name)}</button>` : two ? `<div class="gpfl">${esc(x.f.name)}</div>` : ""}${planHTML(p, x.f, x.c, !ov && !alle)}</div>`).join("");
  // Zeitreise, Tagesspanne und 3D nur auf der eigenen Seite (nicht in der Übersicht-Variante)
  const T = !ov && p._gpTime && p._gpTime.on ? p._gpTime : null;
  const SP = !ov && feat(L, "spanne") && p._gpSpan && p._gpSpan.on;
  const sbtn = ov || !feat(L, "spanne") ? "" : `<button class="pbtn sm gpsbtn${SP ? " primary" : ""}" data-act="gp-span" aria-pressed="${!!SP}" title="${SP ? "Zurück zur Abweichung vom Soll" : "Tagesspanne: Max − Min der letzten 24 Stunden je Raum"}">${icon("mdi:arrow-expand-vertical")}<span>${SP ? "Spanne" : "Abweichung"}</span></button>`;
  const hbtn = !ov && paket ? `<button class="pbtn sm" data-act="gp-3d" title="${haus ? "Gezeichneter Plan" : "Etagen aus dem Hauspaket"}">${icon(haus ? "mdi:floor-plan" : "mdi:cube-outline")}<span>${haus ? "Plan" : "3D"}</span></button>` : "";
  const dbtn = hbtn && (!haus || planOn(L)) ? hbtn : can3d ? `<button class="pbtn sm${D3 ? " primary" : ""}" data-act="gp-3d" aria-pressed="${!!D3}" title="Alle Etagen übereinander">${icon("mdi:layers-triple-outline")}<span>3D</span></button>` : "";
  const rbtn = D3 && feat(L, "dach") ? `<button class="pbtn sm${RF ? " primary" : ""}" data-act="gp-roof" aria-pressed="${!!RF}" title="Dach ein- oder ausblenden">${icon("mdi:home-roof")}<span>Dach</span></button>` : "";
  const tbtn = ov ? "" : `<span class="gptbtn">${sbtn}${dbtn}${rbtn}<button class="pbtn sm${T ? " primary" : ""}" data-act="gp-time" aria-pressed="${!!T}" title="Die letzten 24 Stunden im Plan ablaufen lassen">${icon("mdi:history")}<span>Zeitreise</span></button></span>`;
  const bar = T ? `<div class="glass gptime" data-u="gptime"><button class="pbtn sm gptplay" data-act="gp-play" aria-label="Abspielen">${icon("mdi:play")}</button>
      <div class="gptr"><div class="gptm"></div><input type="range" min="0" max="${TIME_STEPS}" step="1" value="${T.i}" aria-label="Zeitpunkt"></div>
      <span class="gptl"></span><button class="pbtn sm" data-act="gp-time">${icon("mdi:clock-outline")}<span>Jetzt</span></button></div>` : "";
  if (haus) {
    hausStil();
    if (!ov) return hausSeite(p, { reiter: list.map((x) => ({ id: x.f.id, name: x.f.name, an: !alle && on.has(x.f.id) })), alle: alleGeht(p, list) ? alle : null, knoepfe: tbtn, unter: `<div class="gpalarm" data-u="gpalarm" hidden></div>${bar}`,
      plaene: plans, cls: `${alle ? "alle" : ""}${T ? " past" : ""}${p._wallIsOn && p._wallIsOn() ? " still" : ""}`, n: shown.length, ar: shown[0].c.w / shown[0].c.h }) + GP_CSS_TAG;
  }
  return `${ov ? tabs : `<div class="ptitle"><h1>Grundriss</h1>${tabs}${tbtn}</div>`}<div class="gpalarm" data-u="gpalarm" hidden></div>${bar}<div class="gpage${two ? " two" : ""}${ov ? " ov" : ""}${T ? " past" : ""}${D3 ? " d3" : ""}${p._wallIsOn && p._wallIsOn() ? " still" : ""}"${D3 ? "" : ' data-swipe="gp"'}>${plans}</div>${GP_CSS_TAG}`;
}

/** Etagen-Wechsel (Reiter, Wischen), Licht im Raum, Steckdosen, Zeitreise */
function gpAction(p, act, t, ev) {
  if (act === "gp-time") { timeToggle(p); return; }
  if (act === "gp-span") { spanToggle(p); return; }
  if (act === "gp-menu") { gpMenu(p, t, ev); return; }
  if (act === "gp-roof") {
    p._gpRoof = !roofShown(p);
    try { localStorage.setItem("hv-gp-dach", p._gpRoof ? "1" : "0"); } catch (err) { /* egal */ }
    p._dirty = true; p._flush();
    return;
  }
  if (act === "gp-zoom") { zoomStep(p, t); return; }
  if (act === "gp-alle") { p._gpArt = "alle"; p._dirty = true; p._flush(); return; }
  if (act === "gp-3d" && hausAn(p)) { p._gpArt = p._gpArt === "flach" ? undefined : "flach"; p._gpZoom = null; p._dirty = true; p._flush(); return; }
  if (act === "gp-3d" || act === "gp-front") {
    if (act === "gp-front") {
      p._gpFloor = t.dataset.floor;
      try { localStorage.setItem("hv-gp-floor", p._gpFloor); } catch (err) { /* egal */ }
    }
    p._gp3d = act === "gp-3d" ? p._gp3d === false : false;
    p._dirty = true; p._flush();
    return;
  }
  if (act === "gp-play") { timePlay(p); return; }
  if (act === "gp-floor") {
    // Reiter aus der 3D-Ansicht: diese Etage allein zeigen
    p._gp3d = false;
    if (p._gpArt === "alle") p._gpArt = undefined;
    p._gpFloor = t.dataset.floor;
    try { localStorage.setItem("hv-gp-floor", p._gpFloor); } catch (err) { /* egal */ }
    p._dirty = true; p._flush();
    return;
  }
  if (act === "gp-dev") {
    const e = t.dataset.eid, on = isOn(p._hass.states[e]);
    p._call(e.split(".")[0] === "switch" ? "switch" : "light", on ? "turn_off" : "turn_on", { entity_id: e }, t);
    t.classList.remove("tap"); void t.offsetWidth; t.classList.add("tap");
    p._toast(`${entName(p._hass, e)}: ${on ? "aus" : "an"}`);
    return;
  }
  if (act === "gp-light") {
    const a = p._model.areas.get(t.dataset.area);
    // nur die Lichter der Symbolreihe; frei platzierte haben ihr eigenes Symbol
    const ids = t.dataset.eids ? t.dataset.eids.split(",") : a ? a.lights : [];
    if (!a || !ids.length) return;
    const anyOn = ids.some((e) => isOn(p._hass.states[e]));
    p._call("light", anyOn ? "turn_off" : "turn_on", { entity_id: ids }, t);
    t.classList.remove("tap"); void t.offsetWidth; t.classList.add("tap");
    p._toast(`${a.name}: Licht ${anyOn ? "aus" : "an"}`);
  }
}

/* ------------------------------------------------------------------------ */
/*  Zoom in der Etage: Rad, zwei Finger, Doppeltipp, Knöpfe; gezoomt Ziehen   */
/*  verschiebt. Zustand p._gpZoom = {f, z, x, y} (x/y in Prozent der Box).   */
/* ------------------------------------------------------------------------ */
const ZMAX = 5;
const zoomCss = (Z) => `transform:translate(${r1(Z.x)}%,${r1(Z.y)}%) scale(${Z.z})`;
/** Zoom auf Stufe z um den Punkt (u, v) der Box (0–1) setzen und Ausschnitt in der Box halten */
function zoomTo(p, box, z, u, v) {
  const f = box.dataset.floor, o = p._gpZoom && p._gpZoom.f === f ? p._gpZoom : { f, z: 1, x: 0, y: 0 };
  z = Math.min(ZMAX, Math.max(1, z));
  // Punkt unter (u, v) bleibt stehen
  let x = u * 100 - ((u * 100 - o.x) / o.z) * z, y = v * 100 - ((v * 100 - o.y) / o.z) * z;
  const lim = (a) => Math.min(0, Math.max((1 - z) * 100, a));
  x = lim(x); y = lim(y);
  zoomSet(p, box, { f, z, x, y });
}
function zoomPan(p, box, dx, dy) {
  const Z = p._gpZoom;
  if (!Z || Z.f !== box.dataset.floor || Z.z <= 1) return;
  const lim = (a) => Math.min(0, Math.max((1 - Z.z) * 100, a));
  zoomSet(p, box, { ...Z, x: lim(Z.x + dx), y: lim(Z.y + dy) });
}
function zoomSet(p, box, Z) {
  if (Z.z <= 1.001) Z = { f: Z.f, z: 1, x: 0, y: 0 };
  p._gpZoom = Z;
  const zl = box.querySelector(".gpzm");
  if (zl) zl.style.transform = Z.z > 1 ? `translate(${r1(Z.x)}%,${r1(Z.y)}%) scale(${Z.z})` : "";
  box.style.setProperty("--z", Z.z);
  box.classList.toggle("zoomed", Z.z > 1);
  const out = box.querySelector('.gpzb [data-z="out"]'), fit = box.querySelector('.gpzb [data-z="0"]');
  if (out) out.disabled = Z.z <= 1;
  if (fit) fit.hidden = Z.z <= 1;
}
function zoomStep(p, t) {
  const box = t.closest(".gpbox");
  if (!box) return;
  const Z = p._gpZoom && p._gpZoom.f === box.dataset.floor ? p._gpZoom : { z: 1 };
  const k = t.dataset.z;
  zoomTo(p, box, k === "0" ? 1 : Z.z * (k === "in" ? 1.5 : 1 / 1.5), 0.5, 0.5);
}
/** Gesten am Plan (einmal je Box) */
function gpZoomBind(p, box) {
  if (box._zm) return;
  box._zm = true;
  const pts = new Map();
  let pinch = null, drag = null;
  const rel = (e) => { const r = box.getBoundingClientRect(); return [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height, r]; };
  box.addEventListener("wheel", (e) => {
    e.preventDefault();
    const [u, v] = rel(e), Z = p._gpZoom && p._gpZoom.f === box.dataset.floor ? p._gpZoom.z : 1;
    zoomTo(p, box, Z * Math.exp(-Math.max(-100, Math.min(100, e.deltaY)) * 0.004), u, v);
  }, { passive: false });
  box.addEventListener("pointerdown", (e) => {
    if (e.target.closest(".gpzb, .gpoff, .gpmenu")) return;
    pts.set(e.pointerId, [e.clientX, e.clientY]);
    if (pts.size === 2) {
      // zwei Finger: Abstand und Mitte merken, langen Tipp abbrechen
      clearTimeout(p._longT); p._downAt = null;
      const [a, b] = [...pts.values()], Z = p._gpZoom && p._gpZoom.f === box.dataset.floor ? p._gpZoom.z : 1;
      pinch = { d: Math.hypot(a[0] - b[0], a[1] - b[1]) || 1, z: Z, m: [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2] };
      p._gpPinch = true; drag = null;
    } else if (pts.size === 1) drag = { x: e.clientX, y: e.clientY, moved: false };
  });
  box.addEventListener("pointermove", (e) => {
    if (!pts.has(e.pointerId)) return;
    pts.set(e.pointerId, [e.clientX, e.clientY]);
    if (pinch && pts.size >= 2) {
      const [a, b] = [...pts.values()], r = box.getBoundingClientRect(), m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
      const z = pinch.z * (Math.hypot(a[0] - b[0], a[1] - b[1]) / pinch.d);
      zoomTo(p, box, z, (m[0] - r.left) / r.width, (m[1] - r.top) / r.height);
      zoomPan(p, box, ((m[0] - pinch.m[0]) / r.width) * 100, ((m[1] - pinch.m[1]) / r.height) * 100);
      pinch.m = m; pinch.d = Math.hypot(a[0] - b[0], a[1] - b[1]) || 1; pinch.z = z;
      return;
    }
    if (!drag || !box.classList.contains("zoomed")) return;
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (!drag.moved && Math.hypot(dx, dy) < 6) return;
    drag.moved = true;
    const r = box.getBoundingClientRect();
    zoomPan(p, box, (dx / r.width) * 100, (dy / r.height) * 100);
    drag.x = e.clientX; drag.y = e.clientY;
  });
  const up = (e) => {
    if (!pts.delete(e.pointerId)) return;
    // nach Verschieben oder Zoomen keinen Tipp auslösen
    if ((drag && drag.moved) || pinch) { p._suppress = true; setTimeout(() => { p._suppress = false; }, 350); }
    if (pts.size < 2) { if (pinch) setTimeout(() => { p._gpPinch = false; }, 50); pinch = null; }
    if (!pts.size) drag = null;
  };
  box.addEventListener("pointerup", up);
  box.addEventListener("pointercancel", up);
  // Doppeltipp/Doppelklick: Stelle vergrößern bzw. zurück auf die ganze Etage
  box.addEventListener("dblclick", (e) => {
    if (e.target.closest(".gpzb, .gpoff, button")) return;
    const [u, v] = rel(e), Z = p._gpZoom && p._gpZoom.f === box.dataset.floor ? p._gpZoom.z : 1;
    zoomTo(p, box, Z > 1 ? 1 : 2.5, u, v);
  });
}

function gpSwipe(p, el) {
  const page = el.closest("[data-swipe=gp]");
  if (!page || page._sw) return;
  page._sw = true;
  let x0 = null, y0 = 0;
  page.addEventListener("pointerdown", (e) => { if (e.pointerType !== "mouse") { x0 = e.clientX; y0 = e.clientY; } });
  page.addEventListener("pointerup", (e) => {
    if (x0 === null) return;
    const dx = e.clientX - x0, dy = e.clientY - y0;
    x0 = null;
    // gezoomt verschiebt das Wischen den Ausschnitt, zwei Finger zoomen
    if (e.target.closest && e.target.closest(".gpbox.zoomed") || p._gpPinch) return;
    if (Math.abs(dx) < 60 || Math.abs(dy) > Math.abs(dx) * 0.6) return;
    const list = plaene(p);
    if (list.length < 2) return;
    const i = list.findIndex((x) => x.f.id === floorSel(p, list));
    const n = list[(i + (dx < 0 ? 1 : list.length - 1)) % list.length];
    p._suppress = true; setTimeout(() => { p._suppress = false; }, 400);
    gpAction(p, "gp-floor", { dataset: { floor: n.f.id } });
  });
}

/* ------------------------------------------------------------------------ */
/*  Langer Tipp: Szenen des Raums                                            */
/* ------------------------------------------------------------------------ */
function gpMenuClose(p) {
  const M = p._gpMenu;
  if (!M) return;
  p._gpMenu = null;
  M.el.remove();
  p.shadowRoot.removeEventListener("pointerdown", M.down, true);
}
/** Kleines Menü an der Stelle des Tipps: Szenen (scene.* des Raums), Licht aus, Raum öffnen */
function gpMenu(p, t, ev) {
  const m = p._model, h = p._hass, a = m && m.areas.get(t.dataset.area), box = t.closest(".gpbox");
  if (!a || !box || box.closest(".past")) return;
  gpMenuClose(p);
  const scenes = p._roomSceneIds ? p._roomSceneIds(a) : [];
  const lit = a.lights.filter((e) => isOn(h.states[e]));
  const r = box.getBoundingClientRect();
  const x = ev && Number.isFinite(ev.clientX) ? ev.clientX - r.left : r.width / 2, y = ev && Number.isFinite(ev.clientY) ? ev.clientY - r.top : r.height / 2;
  const el = document.createElement("div");
  el.className = "gpmenu";
  el.setAttribute("role", "menu");
  el.innerHTML = `<div class="gpmt">${esc(a.name)}</div>
    ${scenes.map((e) => `<button class="gpmi" role="menuitem" data-act="run" data-eid="${esc(e)}">${icon((h.states[e] && h.states[e].attributes.icon) || "mdi:palette")}<span>${esc(entName(h, e, a))}</span></button>`).join("")}
    ${scenes.length ? "" : '<small class="gpme">Keine Szenen in diesem Raum</small>'}
    ${a.lights.length ? `<button class="gpmi" role="menuitem" data-act="lights-off" data-eids="${esc(a.lights.join(","))}"${lit.length ? "" : " disabled"}>${icon("mdi:lightbulb-off-outline")}<span>Licht aus</span></button>` : ""}
    <button class="gpmi" role="menuitem" data-act="go" data-to="raum/${esc(a.id)}">${icon("mdi:arrow-right")}<span>Raum öffnen</span></button>`;
  // im Plan halten: nach links/oben ausweichen, wenn es rechts/unten nicht passt
  el.style.left = `${Math.round(x)}px`; el.style.top = `${Math.round(y)}px`;
  box.appendChild(el);
  const w = el.offsetWidth, hh = el.offsetHeight;
  if (x + w > r.width - 4) el.style.left = `${Math.max(4, Math.round(x - w))}px`;
  if (y + hh > r.height - 4) el.style.top = `${Math.max(4, Math.round(y - hh))}px`;
  // Tipp außerhalb schließt; ein Eintrag schließt nach seiner Aktion
  const down = (e2) => { if (!e2.composedPath().includes(el)) gpMenuClose(p); };
  el.addEventListener("click", (e2) => { if (e2.target.closest("[data-act]")) setTimeout(() => gpMenuClose(p), 0); });
  p.shadowRoot.addEventListener("pointerdown", down, true);
  p._gpMenu = { el, down };
}

/* ------------------------------------------------------------------------ */
/*  Tagesspanne: Max − Min der letzten 24 h je Raum                          */
/* ------------------------------------------------------------------------ */
const SPAN_TTL = 15 * 60000;
const SPAN_COL = ["#4cd38a", "#f5d547", "#ff9f43", "#ff5c5c"];   // < 1°, 1–2°, 2–3°, > 3°
const spanLvl = (d) => (d < 1 ? 0 : d < 2 ? 1 : d < 3 ? 2 : 3);
function planTemps(p) {
  const m = p._model, out = new Set();
  for (const { c } of plaene(p)) for (const r of c.rooms) { const a = m.areas.get(r.area); if (a && a.tempId) out.add(a.tempId); }
  return [...out];
}
async function spanLoad(p) {
  const S = p._gpSpan, end = Date.now(), eids = planTemps(p);
  S.loading = true; S.at = end;
  const hist = eids.length ? await p._hass.callWS({ type: "history/history_during_period", start_time: new Date(end - 86400000).toISOString(), end_time: new Date(end).toISOString(), entity_ids: eids, minimal_response: true, no_attributes: true }).catch(() => null) : {};
  S.loading = false;
  if (p._gpSpan !== S || !S.on) return;
  if (!hist) { S.at = end - SPAN_TTL + 60000; return; }   // Fehler: in einer Minute noch einmal
  const data = new Map();
  for (const e of eids) {
    const v = ((hist || {})[e] || []).map((x) => parseFloat(x.s ?? x.state)).filter(Number.isFinite);
    const cur = num(p._hass.states[e]);
    if (cur !== null) v.push(cur);
    if (v.length) data.set(e, [Math.min(...v), Math.max(...v)]);
  }
  S.data = data;
  gpRefresh(p);
}
function spanToggle(p) {
  const S = p._gpSpan;
  if (S && S.on) p._gpSpan = { ...S, on: false };
  else {
    p._gpSpan = { on: true, data: S && S.data, at: S ? S.at : 0, loading: false };
    if (!S || !S.data || Date.now() - S.at > SPAN_TTL) spanLoad(p);
  }
  p._dirty = true; p._flush();
}

/* ------------------------------------------------------------------------ */
/*  Bewegungsspur: die letzten Bewegungen von Raum zu Raum                   */
/* ------------------------------------------------------------------------ */
const TRAIL_AGE = 15 * 60000, TRAIL_MAX = 8;
const trailState = (p) => (p._gpTrail = p._gpTrail || { ev: [], st: new Map(), loaded: false });
/** Einmal je Sitzung: Bewegungen der letzten 15 min aus dem Verlauf (jeder Wechsel auf „an“ ist ein Schritt) */
async function trailSeed(p) {
  const TS = trailState(p), m = p._model, end = Date.now(), byE = new Map();
  TS.loaded = true;
  for (const { c } of plaene(p)) for (const r of c.rooms) { const a = m.areas.get(r.area); if (a) a.presence.forEach((e) => byE.set(e, a.id)); }
  if (!byE.size) return;
  const hist = await p._hass.callWS({ type: "history/history_during_period", start_time: new Date(end - TRAIL_AGE).toISOString(), end_time: new Date(end).toISOString(), entity_ids: [...byE.keys()], minimal_response: true, no_attributes: true, significant_changes_only: false }).catch(() => null);
  if (!hist) return;
  const ev = [];
  for (const [e, area] of byE) {
    ((hist || {})[e] || []).forEach((x, k) => { const t = tsOf(x); if (k > 0 && (x.s ?? x.state) === "on" && Number.isFinite(t)) ev.push({ a: area, e, t }); });
  }
  TS.ev = [...ev, ...TS.ev].sort((x, y) => x.t - y.t).slice(-50);
  gpRefresh(p);
}
/** Gemeinsames Wandstück zweier Räume (Kanten fast deckungsgleich, mindestens 1,5 × tol lang): Mitte oder null */
function sharedWall(A, B, tol) {
  let best = null;
  A.forEach(([ax, ay], i) => {
    const [bx, by] = A[(i + 1) % A.length], L = Math.hypot(bx - ax, by - ay);
    if (!L) return;
    const ux = (bx - ax) / L, uy = (by - ay) / L;
    B.forEach(([cx, cy], k) => {
      const [dx, dy] = B[(k + 1) % B.length];
      if (Math.abs((cx - ax) * uy - (cy - ay) * ux) > tol || Math.abs((dx - ax) * uy - (dy - ay) * ux) > tol) return;
      const t0 = (cx - ax) * ux + (cy - ay) * uy, t1 = (dx - ax) * ux + (dy - ay) * uy;
      const lo = Math.max(0, Math.min(t0, t1)), hi = Math.min(L, Math.max(t0, t1));
      if (hi - lo < tol * 1.5 || (best && hi - lo <= best.len)) return;
      best = { len: hi - lo, p: [ax + (ux * (lo + hi)) / 2, ay + (uy * (lo + hi)) / 2] };
    });
  });
  return best && best.p;
}
/** Türen der Etage als Wegpunkte {p, areas}: gesetzte Türen (`doors`, verbinden die Räume, an deren Wand sie liegen) und als
 *  Ersatz die Mitte der gemeinsamen Wand, aber nur zu Räumen ohne gesetzte Tür (sonst liefe die Spur durch Wände, z. B. vom
 *  Abstellraum ins WC statt durch die Tür zum Flur) */
function doorNodes(rooms, doors, W, H) {
  const tol = Math.max(W, H) / 40, out = [], withDoor = new Set();
  for (const d of doors || []) {
    if (d.k === "treppe") continue;
    const areas = rooms.filter((r) => edgeDist(r.pts, d.x, d.y) <= tol).map((r) => r.area);
    if (areas.length < 2) continue;
    out.push({ p: [d.x, d.y], areas: new Set(areas) });
    areas.forEach((a) => withDoor.add(a));
  }
  rooms.forEach((r, i) => rooms.slice(i + 1).forEach((q) => {
    if (r.area === q.area || (withDoor.has(r.area) && withDoor.has(q.area))) return;
    const p = sharedWall(r.pts, q.pts, tol);
    if (p) out.push({ p: p.map(r1), areas: new Set([r.area, q.area]) });
  }));
  return out;
}
/** Kürzester Weg von Punkt pa (Raum a) zu pb (Raum b) über Türen (Dijkstra; Türen hängen zusammen, wenn sie einen Raum teilen).
 *  Gleicher Raum: direkt; kein Weg: null */
function doorPath(nodes, a, pa, b, pb) {
  if (a === b) return [pa, pb];
  const n = nodes.length, dist = new Array(n).fill(Infinity), prev = new Array(n).fill(-1), done = new Array(n).fill(false);
  const d = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1]), share = (u, v) => [...nodes[u].areas].some((x) => nodes[v].areas.has(x));
  nodes.forEach((nd, i) => { if (nd.areas.has(a)) dist[i] = d(pa, nd.p); });
  let best = Infinity, last = -1;
  for (;;) {
    let u = -1;
    for (let i = 0; i < n; i++) if (!done[i] && dist[i] < Infinity && (u < 0 || dist[i] < dist[u])) u = i;
    if (u < 0 || dist[u] >= best) break;
    done[u] = true;
    if (nodes[u].areas.has(b)) { const t = dist[u] + d(nodes[u].p, pb); if (t < best) { best = t; last = u; } }
    for (let v = 0; v < n; v++) {
      if (done[v] || !share(u, v)) continue;
      const alt = dist[u] + d(nodes[u].p, nodes[v].p);
      if (alt < dist[v]) { dist[v] = alt; prev[v] = u; }
    }
  }
  if (last < 0) return null;
  const path = [pb];
  for (let u = last; u >= 0; u = prev[u]) path.push(nodes[u].p);
  path.push(pa);
  return path.reverse();
}
/** Treppen der Etage {p, areas}: Räume, in denen der Punkt liegt bzw. an deren Wand er sitzt */
const stairNodes = (rooms, doors, tol) => (doors || []).filter((d) => d.k === "treppe")
  .map((d) => ({ p: [d.x, d.y], areas: rooms.filter((r) => inside(r.pts, d.x, d.y) || edgeDist(r.pts, d.x, d.y) <= tol).map((r) => r.area) }))
  .filter((s0) => s0.areas.length);
/** Etage je Raum, über alle Pläne (für Etagenwechsel der Spur) */
function areaFloors(p) {
  const out = new Map();
  for (const { f, c } of plaene(p)) for (const r of c.rooms) if (!out.has(r.area)) out.set(r.area, f);
  return out;
}
const pathLen = (pts) => pts.reduce((s0, q, i) => (i ? s0 + Math.hypot(q[0] - pts[i - 1][0], q[1] - pts[i - 1][1]) : 0), 0);
/** Spur eines Plans zeichnen: von Melder zu Melder (platzierter Bewegungsmelder, sonst Raummitte) durch die Türen, älter = blasser;
 *  ohne Weg durch Türen gestrichelt direkt. Etagenwechsel unterbrechen die Linie: Weg zur nächsten Treppe (falls gesetzt) mit
 *  „↑ OG 12:03“ beim Verlassen bzw. „von EG“ beim Ankommen, ohne Treppe am Melder. Marken data-ch verbinden die 3D-Ansicht. */
function drawTrail(el, p, f, rooms, W, H, placed, doors) {
  const g = el.querySelector(".gptrail");
  if (!g) return;
  const TS = trailState(p), now = Date.now(), mid = new Map(rooms.map((r) => [r.area, labelOf(r)])), fl = areaFloors(p);
  const steps = [];
  for (const x of TS.ev) {
    if (now - x.t > TRAIL_AGE || !fl.has(x.a)) continue;
    if (steps.length && steps[steps.length - 1].a === x.a) steps[steps.length - 1] = x; else steps.push(x);
  }
  const list = steps.slice(-TRAIL_MAX), key = `${f.id}|${list.map((x) => `${x.a}:${x.e || ""}@${x.t}`).join("|")}|${Math.floor(now / 60000)}`;
  if (g._k === key) return;
  g._k = key;
  const here = (x) => !!x && mid.has(x.a);
  const at = (x) => { const d = x.e && placed.get(x.e); return d && d.kind === "motion" ? [d.x, d.y] : mid.get(x.a); };
  const tol = Math.max(W, H) / 40, nodes = list.length > 1 ? doorNodes(rooms, doors, W, H) : [], stairs = stairNodes(rooms, doors, tol);
  // kürzester Weg vom Melder zu einer Treppe der Etage (oder null)
  const toStair = (x) => {
    let best = null;
    for (const st of stairs) for (const a of st.areas) {
      const pt = doorPath(nodes, x.a, at(x), a, st.p);
      if (pt && (!best || pathLen(pt) < pathLen(best))) best = pt;
    }
    return best;
  };
  const op = (t) => r1(0.15 + 0.85 * Math.max(0, 1 - (now - t) / TRAIL_AGE)), R = Math.max(W, H) / 140, FS = r1(Math.max(W, H) / 45);
  const line = (pts, t, jump) => `<polyline${jump ? ' class="jump"' : ""} points="${ptsAttr(pts.map((pt) => pt.map(r1)))}" style="opacity:${op(t)}"/>`;
  const lv = (x) => (x.outdoor ? -99 : x.level ?? 0);
  const arrow = (o) => (lv(o) > lv(f) ? "↑" : lv(o) < lv(f) ? "↓" : "→");
  const mark = (pt, txt, t, ch) => `<circle class="ch" data-ch="${ch}" cx="${r1(pt[0])}" cy="${r1(pt[1])}" r="${r1(R * 1.2)}" style="opacity:${op(t)}"/><text class="fl" x="${r1(pt[0] + R * 2)}" y="${r1(pt[1] - R * 2)}" font-size="${FS}" style="opacity:${op(t)}">${esc(txt)}</text>`;
  let svg = "";
  list.forEach((x, k) => {
    if (!here(x)) return;
    const [px, py] = at(x), prev = list[k - 1], next = list[k + 1];
    if (prev && here(prev)) {
      const path = doorPath(nodes, prev.a, at(prev), x.a, [px, py]);
      svg += line(path || [at(prev), [px, py]], x.t, !path);
    } else if (prev) {
      // angekommen von einer anderen Etage: von der Treppe zum Melder
      const sp = toStair(x), o = fl.get(prev.a);
      if (sp) svg += line([...sp].reverse(), x.t, false);
      svg += mark(sp ? sp[sp.length - 1] : [px, py], `von ${o.name}`, x.t, k - 1);
    }
    if (next && !here(next)) {
      // Etage verlassen: zum Melder bzw. zur Treppe, Ziel und Uhrzeit
      const sp = toStair(x), o = fl.get(next.a);
      if (sp) svg += line(sp, next.t, false);
      svg += mark(sp ? sp[sp.length - 1] : [px, py], `${arrow(o)} ${o.name} ${hhmm(next.t)}`, next.t, k);
    }
    svg += `<circle cx="${r1(px)}" cy="${r1(py)}" r="${r1(k === list.length - 1 ? R * 1.6 : R)}" style="opacity:${op(x.t)}"${k === list.length - 1 ? ' class="last"' : ""}><title>${esc(hhmm(x.t))}</title></circle>`;
  });
  g.innerHTML = svg;
  // Etage aus dem Hauspaket: Beschriftung über der Maske, sonst schnitten Wände sie an
  const txt = el.querySelector(".gptxt");
  if (txt) txt.replaceChildren(...g.querySelectorAll("text"));
  const d3 = el.closest(".gp3d");
  if (d3 && _3d) _3d.link3d(d3);
}
/* ------------------------------------------------------------------------ */
/*  Energiefluss: von PV bzw. Speicher zu den Räumen über 100 W              */
/* ------------------------------------------------------------------------ */
const FLOW_MIN = 100, SRC_MIN = 50;
function drawFlow(el, p, h, rooms, placed, watts, W, H) {
  const g = el.querySelector(".gpflow");
  if (!g) return;
  const m = p._model, src = [];
  for (const [e, d] of placed) {
    const w = d.kind === "pv" || d.kind === "bat" ? enPower(h, m, e, d.kind) : null;
    if (w === null) continue;
    if (d.kind === "pv" && w > SRC_MIN) src.push({ x: d.x, y: d.y, k: "pv" });
    if (d.kind === "bat" && w < -SRC_MIN) src.push({ x: d.x, y: d.y, k: "bat" });
  }
  const dst = rooms.map((r) => ({ r, w: watts.get(r.area) || 0 })).filter((x) => x.w >= FLOW_MIN);
  const key = `${src.map((s0) => `${s0.k}${s0.x},${s0.y}`).join()}|${dst.map((x) => `${x.r.area}:${Math.round(x.w / 100)}`).join()}`;
  if (g._k === key) return;
  g._k = key;
  let svg = "";
  for (const s0 of src) {
    for (const { r, w } of dst) {
      const [tx, ty] = labelOf(r), dx = tx - s0.x, dy = ty - s0.y, len = Math.hypot(dx, dy);
      if (len < 1) continue;
      // leicht gebogen, damit sich mehrere Linien nicht decken
      const cx = r1((s0.x + tx) / 2 - dy * 0.15), cy = r1((s0.y + ty) / 2 + dx * 0.15);
      const sw = r1(1.5 + Math.min(4, w / 500));
      svg += `<path class="k-${s0.k}" d="M${s0.x} ${s0.y}Q${cx} ${cy} ${tx} ${ty}" style="stroke-width:${sw}px"><title>${esc(kwTxt(w))}</title></path>`;
    }
  }
  g.innerHTML = svg;
}

/* ------------------------------------------------------------------------ */
/*  Zeitreise: die letzten 24 h im Plan (Verlauf aus dem Recorder)            */
/* ------------------------------------------------------------------------ */
const TIME_STEP = 5 * 60000, TIME_STEPS = 288;   // 5-Minuten-Schritte über 24 h
const TIME_TICK = 100;                            // Abspielen: 24 h in knapp 30 s

/** Entitäten aller Pläne, deren Verlauf die Zeitreise braucht */
function timeEids(p) {
  const h = p._hass, m = p._model, out = new Set();
  for (const { c } of plaene(p)) {
    for (const r of c.rooms) {
      const a = m.areas.get(r.area);
      if (!a) continue;
      if (a.tempId) out.add(a.tempId);
      devList(a, h).forEach((d) => { if (d.kind !== "camera") out.add(d.e); });
    }
  }
  // PV auf dem Dach: Leistung je String läuft in der Zeitreise mit
  if (p._gp3d !== false && feat(p._layout, "dach") && feat(p._layout, "pv_dach")) pvEids(h, m, p._layout).forEach((e) => out.add(e));
  return [...out];
}
const tsOf = (x) => (typeof (x.lu ?? x.lc) === "number" ? (x.lu ?? x.lc) * 1000 : Date.parse(x.last_updated || x.last_changed || ""));

async function timeLoad(p) {
  const T = p._gpTime, end = Date.now(), start = end - TIME_STEPS * TIME_STEP, eids = timeEids(p);
  T.start = start; T.data = null; T.log = [];
  const [hist, log] = await Promise.all([
    eids.length ? p._hass.callWS({ type: "history/history_during_period", start_time: new Date(start).toISOString(), end_time: new Date(end).toISOString(), entity_ids: eids, minimal_response: true, no_attributes: true, significant_changes_only: false }).catch(() => ({})) : {},
    p._hass.callWS({ type: `${DOMAIN}/alarm_log`, days: 1 }).catch(() => ({})),
  ]);
  if (p._gpTime !== T || !T.on) return;
  const data = new Map();
  for (const e of eids) {
    const pts = ((hist || {})[e] || []).map((x) => [tsOf(x), x.s ?? x.state]).filter(([t, v]) => Number.isFinite(t) && v !== undefined).sort((x, y) => x[0] - y[0]);
    if (pts.length) data.set(e, pts);
  }
  T.data = data;
  T.log = ((log && log.log) || []).filter((x) => x.type === "neu" && x.ts * 1000 >= start);
  timeRefresh(p);
}

/** Zustände zum gewählten Zeitpunkt: Zustand aus dem Verlauf, Attribute (Geräteklasse, Name) vom aktuellen Zustand */
function timeHass(p) {
  const T = p._gpTime, h = p._hass;
  if (!T || !T.on || !T.data) return h;
  if (T.hass && T.hass._i === T.i && T.hass._s === h.states) return T.hass;
  const t = T.start + T.i * TIME_STEP, states = Object.create(h.states);
  for (const [e, pts] of T.data) {
    let lo = 0, hi = pts.length - 1, k = -1;
    while (lo <= hi) { const mid = (lo + hi) >> 1; if (pts[mid][0] <= t) { k = mid; lo = mid + 1; } else hi = mid - 1; }
    const v = k >= 0 ? pts[k][1] : pts[0][1], cur = h.states[e];
    // Helligkeit, Stellung und Heizen kennt der Verlauf ohne Attribute nicht
    const { brightness, current_position, hvac_action, ...attrs } = (cur && cur.attributes) || {};
    states[e] = { entity_id: e, state: v, attributes: attrs, last_changed: new Date(k >= 0 ? pts[k][0] : t).toISOString() };
  }
  T.hass = { ...h, states, _i: T.i, _s: h.states };
  return T.hass;
}

const gpRefresh = (p) => timeRefresh(p);
function timeRefresh(p) {
  const root = p.shadowRoot;
  if (!root) return;
  root.querySelectorAll('[data-u="gplan"]').forEach((el) => updatePlan(el, p));
  root.querySelectorAll('[data-u="gproof"]').forEach((el) => updatePvRoof(el, p));
  root.querySelectorAll('[data-u="gptime"]').forEach((el) => updateTime(el, p));
}

function timeStop(p) {
  const T = p._gpTime;
  if (T && T.timer) { clearInterval(T.timer); T.timer = 0; }
}

function timeToggle(p) {
  const T = p._gpTime;
  timeStop(p);
  if (T && T.on) { p._gpTime = null; }
  else { p._gpTime = { on: true, i: TIME_STEPS, timer: 0, data: null, log: [] }; timeLoad(p); }
  p._dirty = true; p._flush();
}

function timePlay(p) {
  const T = p._gpTime;
  if (!T || !T.on) return;
  if (T.timer) { timeStop(p); timeRefresh(p); return; }
  if (T.i >= TIME_STEPS) T.i = 0;
  T.timer = setInterval(() => {
    // Seite verlassen: anhalten
    if (!p.shadowRoot || !p.shadowRoot.querySelector('[data-u="gptime"]')) { timeStop(p); return; }
    if (!T.data) return;
    T.i = Math.min(TIME_STEPS, T.i + 1);
    if (T.i >= TIME_STEPS) timeStop(p);
    timeRefresh(p);
  }, TIME_TICK);
  timeRefresh(p);
}

const hhmm = (t) => new Date(t).toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });
/** Leiste der Zeitreise: Regler, Uhrzeit, Warnungen als Markierungen */
function updateTime(el, p) {
  const T = p._gpTime;
  if (!T || !T.on) return;
  const rg = el.querySelector("input[type=range]");
  if (!el._w) {
    el._w = true;
    rg.addEventListener("input", () => { timeStop(p); T.i = +rg.value; timeRefresh(p); });
  }
  if (+rg.value !== T.i) rg.value = String(T.i);
  const ld = !T.data;
  const at = T.start + T.i * TIME_STEP;
  setText(el, ".gptl", ld ? "Lade …" : T.i >= TIME_STEPS ? "jetzt" : `${new Date(at).getDate() !== new Date().getDate() ? "gestern " : ""}${hhmm(at)}`);
  setIcon(el.querySelector(".gptplay"), T.timer ? "mdi:pause" : "mdi:play");
  const key = `${T.start}|${T.log.length}`;
  if (el._mk !== key && T.data) {
    el._mk = key;
    const span = TIME_STEPS * TIME_STEP;
    el.querySelector(".gptm").innerHTML = T.log.map((x) => `<i class="lv-${esc(x.level || "warn")}" style="left:${r1(((x.ts * 1000 - T.start) / span) * 100)}%" title="${esc(`${hhmm(x.ts * 1000)} ${x.title || ""}`)}"></i>`).join("");
  }
}

/* ------------------------------------------------------------------------ */
/*  Alarm: Raum hervorheben, Banner, Sprung am Wandpanel                     */
/* ------------------------------------------------------------------------ */
/** Bereich einer Meldung (über die Entität oder den Verweis auf die Raumseite) */
function alarmArea(m, b) {
  if (!b) return null;
  if (b.eid && m.eidArea.get(b.eid)) return m.eidArea.get(b.eid);
  return b.to && b.to.startsWith("raum/") ? m.areas.get(b.to.slice(5)) || null : null;
}
/** Neue Alarme (Stufe „Alarm“, Status „neu“) in einem Stand der Meldungen */
const newAlarms = (snap) => Object.values((snap && snap.alarms) || {}).filter((a) => a.status === "neu" && a.level === "alarm");
/** Offene Alarme, die noch niemand quittiert hat */
const openAlarms = (p) => (p._model ? evalAlerts(p._hass, p._model, p._layout).filter((a) => a.level === "alarm" && a.status === "neu") : []);

/** Wandpanel: bei einem neuen Alarm auf den Grundriss springen, die Etage des Raums wählen. true = gesprungen. */
function gpAlarmJump(p, snap) {
  const m = p._model, L = p._layout;
  if (!m || !p._wallIsOn() || p._wallCfg().alarm_plan === false || !planOn(L)) return false;
  if (p._bell || (p._view === "einstellungen" && p._dirtySettings)) return false;
  const old = new Set(newAlarms(ALARMS).map((a) => a.key));
  const fresh = newAlarms(snap).filter((a) => !old.has(a.key));
  if (!fresh.length) return false;
  if (p._gpArt === "alle") p._gpArt = undefined;
  const floors = plaene(p);
  const hit = fresh.map((a) => alarmArea(m, a)).filter(Boolean).map((a) => floors.find((x) => x.c.rooms.some((r) => r.area === a.id))).find(Boolean);
  if (hit) p._gpFloor = hit.f.id;   // nur diese Sitzung, nicht als gemerkte Etage
  if (p._gpTime) { timeStop(p); p._gpTime = null; }
  if (p._view !== "grundriss") p._go("grundriss"); else { p._dirty = true; p._flush(); }
  return true;
}
/** Wandpanel: solange ein offener Alarm auf dem Grundriss steht, nicht zur Startseite und kein Bildschirmschoner */
const gpAlarmHold = (p) => p._view === "grundriss" && p._wallCfg().alarm_plan !== false && openAlarms(p).length > 0;

/** Banner über dem Plan: offener Alarm mit Raum und „Quittieren“ */
function updateAlarmBanner(el, p) {
  const list = openAlarms(p), top = list[0];
  setHidden(el, !top);
  if (!top) { el._k = ""; return; }
  const a = alarmArea(p._model, top), key = `${list.map((x) => x.key).join("|")}|${top.title}`;
  if (el._k === key) return;
  el._k = key;
  el.innerHTML = `${icon("mdi:alarm-light")}<span class="gpat"><b>${esc(top.title)}</b>${a ? `<small>${esc(a.name)}</small>` : ""}</span>${list.length > 1 ? `<small class="gpan">+${list.length - 1} weitere</small>` : ""}
    <button class="pbtn sm" data-act="al-ack" data-key="${esc(top.key)}">${icon("mdi:check")}<span>Quittieren</span></button>`;
}

/* ------------------------------------------------------------------------ */
/*  Live-Zustände                                                            */
/* ------------------------------------------------------------------------ */
const gpWatch = (el, c) => {
  const cfg = floorPlan(c, el.dataset.floor), h = c._hass;
  if (!cfg) return [];
  const out = new Set();
  for (const r of cfg.rooms) {
    const a = c._model.areas.get(r.area);
    if (!a) continue;
    a.watch.forEach((e) => out.add(e));
    devList(a, h).forEach((d) => { out.add(d.e); if (d.kind === "outlet") { const pw = outletPower(h, d.e); if (pw) out.add(pw); } });
  }
  if (cfg.haus) out.add("sun.sun");
  const L = c._layout;
  if (feat(L, "verbrauch") || feat(L, "fluss")) { const pm = areaPower(h, c._model); for (const r of cfg.rooms) (pm.get(r.area) || []).forEach((e) => out.add(e)); }
  // Bewegungsspur: Melder aller Pläne, damit Etagenwechsel auch auf dieser Etage ankommen
  if (feat(L, "spur")) for (const ar of areaFloors(c).keys()) { const a = c._model.areas.get(ar); ((a && a.presence) || []).forEach((e) => out.add(e)); }
  const its = new Set((cfg.items || []).map((x) => x.e));
  if (sgEnts(h, L).some((e) => its.has(e))) sgWatch(el, c).forEach((e) => out.add(e));
  if (cfg.smap && feat(L, "sauger_karte")) out.add(cfg.smap.e);
  const E = c._model.energy;
  if (E && (cfg.items || []).length) [E.pv, E.bat, E.wb, E.wbOn, E.soc].forEach((e) => { if (e) out.add(e); });
  return [...out];
};

/** Fläche einmal pulsieren lassen; Neustart über zwei Frames statt erzwungenem Layout (ruckelt sonst beim Abspielen) */
function pulse(poly) {
  poly.classList.remove("pulse");
  requestAnimationFrame(() => requestAnimationFrame(() => {
    poly.classList.add("pulse");
    poly.addEventListener("animationend", () => poly.classList.remove("pulse"), { once: true });
  }));
}
const bri = (st) => { const b = st && st.attributes.brightness; return typeof b === "number" ? b / 255 : 1; };
const heating = (st) => !!st && st.attributes.hvac_action === "heating";

function updatePlan(el, c) {
  const live = c._hass, h = timeHass(c), past = h !== live, m = c._model, cfg = gpCfg(c._layout), fc = floorPlan(c, el.dataset.floor);
  if (!fc) return;
  if (!el._img && fc.img) {
    el._img = true;
    const im = el.querySelector(".gpimg");
    if (im && !im.getAttribute("href")) imgURL(live, fc.img).then((u) => im.setAttribute("href", u)).catch(() => el.classList.add("gperr"));
  }
  // Etage aus dem Hauspaket: Bild und Licht; in der Zeitreise mit den Lampen und dem Sonnenstand von damals
  const bu = el.querySelector(".dzst"), T = c._gpTime;
  if (bu) setzeBoden(c, el, bu.dataset.ansicht);
  if (bu) updateBuehne(bu, c, h, past && T.i < TIME_STEPS ? new Date(T.start + T.i * TIME_STEP) : null);
  gpSwipe(c, el);
  if (el.classList.contains("zm")) gpZoomBind(c, el);
  const smi = el.querySelector(".gpsm");
  if (smi) {
    // nur live (die Integration liefert kein früheres Bild); bis zum ersten Laden und bei Fehlern verborgen
    const u = past ? "" : smapURL(live, smi.dataset.eid);
    if (!smi._b) { smi._b = true; smi.addEventListener("load", () => { smi.hidden = !smi._u; }); smi.addEventListener("error", () => { smi.hidden = true; }); }
    if (smi._u !== u) { smi._u = u; if (u) smi.src = u; else smi.hidden = true; }
  }
  const L = c._layout, W = fc.w || GRID[0], H = fc.h || GRID[1];
  // Warnungen je Raum (nur live): Alarm rot pulsierend, Warnung orange
  const byArea = past ? new Map() : alertsByArea(live, m, L);
  const mot = el._mot || (el._mot = new Map()), first = !el._seen, vac = sgAreas();
  el._seen = true;
  if (first && _3d) { const d3 = el.closest(".gp3d"); if (d3) _3d.fit3d(d3, c); }
  // Tagesspanne (nur auf der Seite Grundriss), nach 15 min neu laden
  const SP = feat(L, "spanne") && c._gpSpan && c._gpSpan.on && !el.closest(".ov") ? c._gpSpan : null;
  if (SP && !SP.loading && Date.now() - SP.at > SPAN_TTL) spanLoad(c);
  const spData = SP && SP.data;
  // Verbrauch je Raum (Zeitreise: Verlauf kennt die Leistung nicht → ausblenden)
  const pow = feat(L, "verbrauch") || feat(L, "fluss") ? areaPower(live, m) : null, watts = new Map();
  const spur = feat(L, "spur"), TS = spur ? trailState(c) : null;
  if (spur && !TS.loaded && !past) trailSeed(c);
  // Bewegungsspur: jeder Wechsel eines Melders auf „Bewegung“ ist ein Schritt, in allen Räumen aller Pläne (für Etagenwechsel; nur live)
  if (TS && !past) for (const ar of areaFloors(c).keys()) {
    const a = m.areas.get(ar);
    for (const e of (a && a.presence) || []) {
      const mv = isOn(live.states[e]), was = TS.st.get(e);
      if (mv && was === false) { TS.ev.push({ a: ar, e, t: Date.now() }); if (TS.ev.length > 50) TS.ev.shift(); }
      TS.st.set(e, mv);
    }
  }
  for (const lb of el.querySelectorAll(".gpl")) {
    const a = m.areas.get(lb.dataset.area);
    if (!a) continue;
    const t = num(h.states[a.tempId]);
    const ids = (k) => (lb.dataset[k] ? lb.dataset[k].split(",") : []);
    // Symbolreihe: nur nicht platzierte Geräte
    const rowOpen = ids("c").filter((e) => isOn(h.states[e])).length, rowPres = ids("m").some((e) => isOn(h.states[e]));
    const rowLit = ids("l").filter((e) => isOn(h.states[e])), rowAlarm = ids("s").some((e) => isOn(h.states[e]));
    setText(lb, ".gpt", t !== null ? `${NF1.format(t)}°` : "");
    const isOut = lb.classList.contains("out");
    const soll = roomTarget(h, a), dev = isOut ? null : tempDev(t, soll), big = dev && Math.abs(dev.d) > 0.5;
    const dv = lb.querySelector(".gpdv");
    // Spanne statt Abweichung: „↕ 2,4° · 18,1°“ (Tiefstwert), Farbe in 4 Stufen
    const sp = SP && !isOut && a.tempId && spData ? spData.get(a.tempId) : null, spd = sp ? sp[1] - sp[0] : null;
    if (SP) {
      setText(lb, ".gpdv", sp ? `↕ ${NF1.format(spd)}° · ${NF1.format(sp[0])}°` : "");
      if (dv) dv.title = sp ? `Letzte 24 h: ${NF1.format(sp[0])}° bis ${NF1.format(sp[1])}°` : "";
    } else {
      setText(lb, ".gpdv", big ? `${dev.d > 0 ? "+" : "−"}${NF1.format(Math.abs(dev.d))}°` : "");
      if (dv) dv.title = big ? (soll !== null ? `Abweichung vom Soll ${NF1.format(soll)}°` : `außerhalb des Wohlfühlbereichs ${COMFORT[0]}–${COMFORT[1]}°`) : "";
    }
    if (pow) {
      const w = past ? null : roomWatt(h, pow.get(a.id));
      if (w !== null) watts.set(a.id, w);
      const pe = lb.querySelector(".gppw");
      if (pe) { setHidden(pe, w === null || w < 5); setText(pe, "b", w !== null && w >= 5 ? kwTxt(w) : ""); pe.title = w !== null ? `Verbrauch im Raum: ${kwTxt(w)}` : ""; }
    }
    setHidden(lb.querySelector(".gpheat"), !a.climates.some((e) => heating(h.states[e])));
    setHidden(lb.querySelector(".gpalm"), !rowAlarm);
    const li = lb.querySelector(".gpli");
    if (li) {
      const on = li.dataset.eids.split(",").filter((e) => isOn(h.states[e]));
      li.classList.toggle("on", on.length > 0); setIcon(li, on.length ? "mdi:lightbulb-on" : "mdi:lightbulb-outline");
      li.title = on.length ? `${on.map((e) => entName(h, e, a)).join(", ")} an – tippen zum Ausschalten` : "Licht einschalten";
    }
    const w = lb.querySelector(".gpwin");
    setHidden(w, !rowOpen);
    if (w) setText(w, "b", rowOpen > 1 ? String(rowOpen) : "");
    setHidden(lb.querySelector(".gpmot"), !rowPres);
    setHidden(lb.querySelector(".gpvac"), past || !vac.has(a.id));
    const sel = `[data-area="${CSS.escape(a.id)}"]`, poly = el.querySelector(`.gpr${sel}`);
    // Warmer Schimmer über die Fläche für die Lichter der Symbolreihe, Stärke nach Helligkeit
    const gl = el.querySelector(`.gpglr${sel}`);
    if (gl) { const o = rowLit.length ? r1(0.45 + 0.55 * Math.max(...rowLit.map((e) => bri(h.states[e])))) : 0; if (gl._o !== o) { gl._o = o; gl.style.opacity = String(o); } }
    // Bewegung: einmal pulsieren beim Auslösen (alle Melder des Raums)
    const moving = a.presence.some((e) => isOn(h.states[e]));
    if (poly && moving && !mot.get(a.id) && !first) pulse(poly);
    mot.set(a.id, moving);
    if (poly) {
      const col = SP ? (sp ? SPAN_COL[spanLvl(spd)] : null) : cfg.temp_color !== false && dev ? dev.col : null;
      if (poly._c !== col) { poly._c = col; if (col) poly.style.setProperty("--gpc", col); else poly.style.removeProperty("--gpc"); }
      poly.dataset.lvl = col ? (SP ? String(spanLvl(spd)) : dev.lvl) : "";
      poly.classList.toggle("tc", !!col);
      poly.classList.toggle("open", rowOpen > 0);
      const als = byArea.get(a.id) || [], safetyOn = devList(a, h).some((d) => (d.kind === "smoke" || d.kind === "water") && isOn(h.states[d.e]));
      const alarm = safetyOn || als.some((x) => x.level === "alarm" && x.status !== "quittiert");
      poly.classList.toggle("alarm", alarm);
      poly.classList.toggle("warn", !alarm && als.some((x) => x.level === "alarm" || x.level === "warn"));
    }
  }
  for (const d of el.querySelectorAll(".gpd")) {
    const e = d.dataset.eid, k = d.dataset.kind, st = h.states[e];
    if (k === "camera") continue;
    if (k === "pv" || k === "bat" || k === "wb") { updateEnDev(d, c, live, e, k, past); continue; }
    if (k === "vac") { updateVac(d, h, e); continue; }
    const on = k === "heat" ? heating(st) : isOn(st), nm = entName(h, e);
    d.classList.toggle("on", on);
    d.classList.toggle("off", !st || st.state === "unavailable");
    setIcon(d, devIcon(h, e, k, on));
    if (k === "cover") {
      const pos = st && typeof st.attributes.current_position === "number" ? Math.round(st.attributes.current_position) : on ? 100 : 0;
      d.style.setProperty("--pos", `${pos}%`);
      setText(d, ".gpv", st && !isUnavSt(st) ? `${pos}%` : "");
      d.title = `${nm}: ${pos >= 100 ? "offen" : pos <= 0 ? "zu" : `${pos} % offen`}`;
    } else if (k === "outlet") {
      const w = d.dataset.pw ? num(h.states[d.dataset.pw]) : null;
      setText(d, ".gpv", on && w !== null && w >= 1 ? `${Math.round(w)} W` : "");
      d.title = `${nm}: ${on ? "an" : "aus"}${w !== null && on ? ` · ${Math.round(w)} W` : ""}`;
    } else if (k === "heat") {
      const sp = st ? parseFloat(st.attributes.temperature) : NaN;
      d.title = `${nm}: ${!st || st.state === "off" ? "aus" : on ? "heizt" : "bereit"}${Number.isFinite(sp) ? ` · Soll ${NF1.format(sp)}°` : ""}`;
    } else if (k === "smoke" || k === "water") {
      d.title = `${nm}: ${on ? (k === "smoke" ? "Alarm!" : "Wasser erkannt!") : "ok"}`;
    } else {
      d.title = k === "light" ? `${nm}: ${on ? "an" : "aus"}` : k === "contact" ? `${nm}: ${on ? "offen" : "zu"}` : `${nm}: ${on ? "Bewegung" : "ruhig"}`;
    }
  }
  // Offene Fenster/Türen als Kantenstück an der Wand, Lichtschein um platzierte Leuchten
  for (const ln of el.querySelectorAll(".gpedge")) ln.classList.toggle("on", isOn(h.states[ln.dataset.eid]));
  for (const g of el.querySelectorAll(".gpglow")) {
    const st = h.states[g.dataset.eid], o = isOn(st) ? r1(0.35 + 0.65 * bri(st)) : 0;
    if (g._o !== o) { g._o = o; g.style.opacity = String(o); }
  }
  // Energiefluss und Bewegungsspur nur live
  const f = (plaene(c).find((x) => x.f.id === el.dataset.floor) || {}).f || m.floors.find((x) => x.id === el.dataset.floor) || { outdoor: false };
  const rooms = feat(L, "fluss") || spur ? shownRooms(m, L, f, fc) : [];
  if (feat(L, "fluss") && !past) drawFlow(el, c, live, rooms, placedDevs(live, m, fc, L), watts, W, H);
  else { const g = el.querySelector(".gpflow"); if (g && g._k !== "") { g._k = ""; g.innerHTML = ""; } }
  if (spur && !past) drawTrail(el, c, f, rooms, W, H, placedDevs(live, m, fc, L), fc.doors);
  else { const g = el.querySelector(".gptrail"); if (g && g._k !== "") { g._k = ""; el.querySelectorAll(".gptrail").forEach((x) => x.replaceChildren()); } }
}

/** PV, Speicher, Wallbox: Leistung (Speicher mit Ladestand), aktiv bei mehr als 50 W */
function updateEnDev(d, c, h, e, k, past) {
  const m = c._model, E = m.energy || {}, w = past ? null : enPower(h, m, e, k), nm = entName(h, e);
  let on = w !== null && Math.abs(w) > SRC_MIN, txt = w !== null && on ? kwTxt(Math.abs(w)) : "", title = nm;
  if (k === "pv") title = `${nm}: ${w === null ? "–" : kwTxt(Math.max(0, w))}`;
  if (k === "bat") {
    const soc = E.soc ? num(h.states[E.soc]) : null;
    txt = soc !== null ? `${NF0.format(soc)} %` : txt;
    title = `${nm}: ${w === null || !on ? "ruht" : w > 0 ? `lädt ${kwTxt(w)}` : `entlädt ${kwTxt(-w)}`}${soc !== null ? ` · ${NF0.format(soc)} %` : ""}`;
    d.classList.toggle("dis", on && w < 0);
  }
  if (k === "wb") {
    if (E.wbOn && isOn(h.states[E.wbOn])) on = true;
    title = `${nm}: ${on ? `lädt${w !== null ? ` ${kwTxt(w)}` : ""}` : "lädt nicht"}`;
  }
  d.classList.toggle("on", on);
  d.classList.toggle("off", !h.states[e] || h.states[e].state === "unavailable");
  setIcon(d, devIcon(h, e, k, on));
  setText(d, ".gpv", txt);
  d.title = title;
}
/** Saugroboter: unterwegs hervorgehoben (mit Akkustand), Fehler rot; Titel mit Zustand und Räumen wie die Karte */
function updateVac(d, h, e) {
  const st = h.states[e], s = st ? st.state : "unavailable", t = sgStatus(h, e);
  d.classList.toggle("on", ["cleaning", "returning"].includes(s));
  d.classList.toggle("err", s === "error");
  d.classList.toggle("off", isUnavSt(st));
  setIcon(d, devIcon(h, e, "vac", false));
  setText(d, ".gpv", ["cleaning", "returning", "paused"].includes(s) && t.akku !== null ? `${NF0.format(t.akku)} %` : "");
  d.title = `${entName(h, e)}: ${t.text}`;
}
const isUnavSt = (st) => !st || st.state === "unavailable" || st.state === "unknown";
function setIcon(b, want) {
  const ic = b.querySelector("ha-icon");
  if (ic && ic.getAttribute("icon") !== want) ic.setAttribute("icon", want);
}

const GP_CSS = `
.gp3wait{width:100%;height:calc(100vh - 120px);min-height:420px}
.gpage{display:flex;gap:18px;align-items:flex-start;justify-content:center;touch-action:pan-y}
.gpage .gpcol{flex:1 1 0;min-width:0}.gpfl{font-size:13px;color:var(--hv-dim);margin:0 0 6px 4px}
.gptabs{margin:0}
.gpwrap{display:flex;justify-content:center}
.gpbox{position:relative;width:min(100%,calc((100vh - 190px) * var(--gpar)));container-type:inline-size;border-radius:var(--hv-r);overflow:hidden;background:var(--hv-surface);border:1px solid var(--hv-line)}
.gpage.ov .gpbox{width:min(100%,calc((100vh - 260px) * var(--gpar)))}
.narrow .gpbox{width:100%}
.gpzm>svg{position:absolute;inset:0;width:100%;height:100%;display:block}
.gpzm{position:absolute;inset:0;transform-origin:0 0}
.gpbox.zm{touch-action:pan-y}.gpbox.zoomed{touch-action:none}.gpbox.zoomed .gpzm{cursor:grab}
.gpbox.zoomed .gpl,.gpbox.zoomed .gpd{scale:calc(1 / var(--z))}
.gpzb{position:absolute;right:8px;bottom:8px;display:flex;flex-direction:column;gap:4px;z-index:2}
.gpzb .gpb{width:30px;height:30px;justify-content:center;padding:0;color:var(--hv-text);background:rgba(0,0,0,.5)}.gpzb .gpb[disabled]{opacity:.35;cursor:default}.gpzb .gpb[hidden]{display:none}.gpzb ha-icon{--mdc-icon-size:18px}
.gpzm>.gpbg{pointer-events:none;will-change:transform}
.gpgrid{fill:none}
.gpbox:has(.gpgrid){background-image:linear-gradient(rgba(127,127,127,.08) 1px,transparent 1px),linear-gradient(90deg,rgba(127,127,127,.08) 1px,transparent 1px);background-size:5% calc(5% * var(--gpar))}
.gpimg.look-dim{opacity:.55}.gpimg.look-invert{filter:invert(1) hue-rotate(180deg);opacity:.8}.gpimg.look-walls{opacity:.7}.gpwf{flood-color:var(--hv-text)}
.gpr{fill:rgba(255,255,255,.04);stroke:rgba(255,255,255,.35);stroke-width:2;vector-effect:non-scaling-stroke;cursor:pointer;transition:fill .3s}
.gpr.tc{fill:color-mix(in srgb,var(--gpc) 22%,transparent);stroke:color-mix(in srgb,var(--gpc) 70%,transparent)}
.gpr.tc[data-lvl="2"]{fill:color-mix(in srgb,var(--gpc) 32%,transparent)}
.gpr.tc[data-lvl="3"]{fill:color-mix(in srgb,var(--gpc) 44%,transparent)}
.gpr.open{stroke:var(--hv-alert);stroke-dasharray:6 4}
.gpr.warn{stroke:#ff9f43;stroke-width:3}
.gpr.alarm{stroke:var(--hv-alert);stroke-width:4;animation:gpalarm 1.2s ease-in-out infinite}
.gpr.pulse{animation:gpmove 1.6s ease-out 1}
.gpr.alarm.pulse{animation:gpalarm 1.2s ease-in-out infinite}
@keyframes gpalarm{0%,100%{fill:color-mix(in srgb,var(--hv-alert) 18%,transparent)}50%{fill:color-mix(in srgb,var(--hv-alert) 55%,transparent)}}
@keyframes gpmove{0%{fill:color-mix(in srgb,var(--hv-cool) 50%,transparent)}100%{}}
.gpfx{pointer-events:none}
.gpglr,.gpglow{opacity:0;transition:opacity .6s;mix-blend-mode:screen}
.gpedge{stroke:var(--hv-alert);stroke-width:7;stroke-linecap:round;vector-effect:non-scaling-stroke;opacity:0;transition:opacity .3s}
.gpedge.on{opacity:1;filter:drop-shadow(0 0 4px var(--hv-alert))}
.gpalm{color:var(--hv-alert);background:color-mix(in srgb,var(--hv-alert) 25%,rgba(0,0,0,.45));animation:gppuls .8s ease-in-out infinite}
.gpd .gpv{font-size:.8em;margin:0 2px}.gpd .gpv:empty{display:none}
.gpd.k-cover{background:linear-gradient(to top,color-mix(in srgb,var(--hv-text) 22%,transparent) var(--pos,0%),rgba(0,0,0,.45) var(--pos,0%));border-radius:6px}
.gpd.k-outlet.on{color:#7ee0a1}
.gpd.k-heat.on{color:#ff8a3d}
.gpd.k-smoke,.gpd.k-water{opacity:.6}
.gpd.k-smoke.on,.gpd.k-water.on{opacity:1;color:#fff;background:var(--hv-alert);animation:gppuls .8s ease-in-out infinite}
.gptbtn{margin-left:auto}
.gpalarm{display:flex;align-items:center;gap:12px;margin:0 0 12px;padding:10px 14px;border-radius:var(--hv-r);background:color-mix(in srgb,var(--hv-alert) 22%,var(--hv-surface));border:1px solid var(--hv-alert);color:var(--hv-text)}
.gpalarm[hidden]{display:none}
.gpalarm>ha-icon{color:var(--hv-alert);--mdc-icon-size:28px;animation:gppuls 1.2s ease-in-out infinite}
.gpat{display:flex;flex-direction:column;flex:1;min-width:0}.gpat small,.gpan{color:var(--hv-dim)}
.gptime{display:flex;align-items:center;gap:12px;margin:0 0 12px;padding:8px 12px}
.gptr{position:relative;flex:1;min-width:0}
.gptr input{width:100%;accent-color:var(--hv-accent,#63c7ff)}
.gptm{position:absolute;left:0;right:0;top:-4px;height:6px;pointer-events:none}
.gptm i{position:absolute;width:3px;height:8px;margin-left:-1px;border-radius:2px;background:#ff9f43}.gptm i.lv-alarm{background:var(--hv-alert)}.gptm i.lv-info{background:var(--hv-dim)}
.gptl{min-width:84px;text-align:right;font-variant-numeric:tabular-nums;color:var(--hv-text)}
.gpage.past .gpd,.gpage.past .gpb{pointer-events:none}.gpage.past .gpzb .gpb{pointer-events:auto}
.gpage.past .gpbox{border-color:color-mix(in srgb,var(--hv-accent,#63c7ff) 60%,transparent)}
.gpr:hover{fill:color-mix(in srgb,var(--gpc,#ffffff) 42%,transparent)}
.gpls{position:absolute;inset:0;pointer-events:none}
.gpl{position:absolute;transform:translate(-50%,-50%);display:flex;flex-direction:column;align-items:center;gap:1px;text-align:center;pointer-events:auto;cursor:pointer;
  font-size:clamp(9px,1.5cqw,14px);line-height:1.15;text-shadow:0 1px 3px rgba(0,0,0,.7);max-width:24cqw}
.gpn{color:var(--hv-dim);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%}
.gpt{font-size:1.45em;font-weight:500;color:var(--hv-text)}.gpt:empty{display:none}
.gpdv{font-size:.9em;font-weight:600;color:var(--hv-text);opacity:.85}.gpdv:empty{display:none}
.gpheat{color:#ff8a3d;cursor:default}
.gpi{display:flex;gap:2px;justify-content:center}.gpi:empty{display:none}
.gpb{display:inline-flex;align-items:center;gap:1px;border:0;background:rgba(0,0,0,.35);color:var(--hv-dim);border-radius:999px;padding:2px 4px;font:inherit;cursor:pointer}
.gpb ha-icon{--mdc-icon-size:max(14px,1.7cqw)}.gpb b{font-size:.85em;font-weight:600}
.gpb[hidden]{display:none}
.gpli.on{color:#ffc457;box-shadow:0 0 10px rgba(255,196,87,.55)}
.gpwin{color:var(--hv-alert)}
.gpmot{color:var(--hv-cool);animation:gppuls 1.6s ease-in-out infinite}
.gpvac{color:var(--hv-accent)}
.gpcam{color:var(--hv-text)}
.gpd{position:absolute;transform:translate(-50%,-50%);pointer-events:auto;padding:3px;background:rgba(0,0,0,.45)}
.gpd.off{opacity:.45}
.gpd.k-light.on{color:#ffc457;box-shadow:0 0 10px rgba(255,196,87,.55)}
.gpd.k-contact.on{color:var(--hv-alert);background:color-mix(in srgb,var(--hv-alert) 22%,rgba(0,0,0,.45))}
.gpd.k-motion.on{color:var(--hv-cool);animation:gppuls 1.6s ease-in-out infinite}
.gpd.k-camera{color:var(--hv-text)}
.gpb.tap{animation:gptap .5s ease-out}
@keyframes gppuls{0%,100%{opacity:1}50%{opacity:.35}}
@keyframes gptap{0%{transform:scale(1)}40%{transform:scale(1.35)}100%{transform:scale(1)}}
.gpl.out .gpn{color:#9fd8a6}
.gppw{display:inline-flex;align-items:center;gap:1px;font-size:.85em;color:#ffd166}.gppw[hidden]{display:none}.gppw ha-icon{--mdc-icon-size:max(11px,1.2cqw)}.gppw b{font-weight:600}
.gpd.k-pv.on{color:#ffd166;box-shadow:0 0 10px rgba(255,209,102,.5)}
.gpd.k-bat.on{color:#7ee0a1}.gpd.k-bat.dis{color:#63c7ff}
.gpd.k-wb.on{color:#63c7ff;box-shadow:0 0 10px rgba(99,199,255,.5)}
.gpsm{position:absolute;pointer-events:none;transform-origin:50% 50%;height:auto;max-width:none}
.gpd.k-vac.on{color:var(--hv-accent);box-shadow:0 0 10px color-mix(in srgb,var(--hv-accent) 55%,transparent)}
.gpd.k-vac.err{color:#fff;background:var(--hv-alert)}
.gpflow path{fill:none;stroke:#ffd166;stroke-linecap:round;vector-effect:non-scaling-stroke;opacity:.75;stroke-dasharray:2 7;animation:gpflow 1.2s linear infinite}
.gpflow path.k-bat{stroke:#7ee0a1}
.gpage.still .gpflow path{animation:none;stroke-dasharray:none;opacity:.5}
@keyframes gpflow{to{stroke-dashoffset:-18}}
.gptrail polyline{fill:none;stroke:var(--hv-cool);stroke-width:3;stroke-linecap:round;stroke-linejoin:round;vector-effect:non-scaling-stroke}.gptrail polyline.jump{stroke-dasharray:2 7}.gptrail circle.ch{fill:none;stroke:var(--hv-cool);stroke-width:2;vector-effect:non-scaling-stroke}
.gptrail text.fl{fill:var(--hv-cool);font-weight:600;paint-order:stroke;stroke:rgba(0,0,0,.6);stroke-width:3px;stroke-linejoin:round}
.gptrail circle{fill:var(--hv-cool)}.gptrail circle.last{stroke:#fff;stroke-width:2;vector-effect:non-scaling-stroke}
.gptbtn{display:flex;gap:6px;flex-wrap:wrap;justify-content:flex-end}
.gpoff{position:absolute;top:8px;right:8px;pointer-events:auto;padding:4px 10px;gap:4px;font-size:12px;color:var(--hv-text);background:rgba(0,0,0,.5)}
.gpmenu{position:absolute;z-index:5;display:flex;flex-direction:column;gap:2px;min-width:170px;max-width:240px;padding:6px;border-radius:12px;background:var(--hv-surface-2,#2a2f3a);border:1px solid var(--hv-line);box-shadow:0 10px 30px rgba(0,0,0,.45)}
.gpmt{font-size:12px;color:var(--hv-dim);padding:2px 6px 4px}.gpme{color:var(--hv-dim);padding:2px 6px}
.gpmi{display:flex;align-items:center;gap:8px;border:0;background:none;color:var(--hv-text);font:inherit;font-size:14px;padding:7px 8px;border-radius:8px;cursor:pointer;text-align:left}
.gpmi:hover{background:rgba(255,255,255,.07)}.gpmi[disabled]{opacity:.45;cursor:default}.gpmi ha-icon{--mdc-icon-size:18px;color:var(--hv-dim)}
.gperr::after{content:"Bild nicht gefunden";position:absolute;left:12px;bottom:10px;font-size:12px;color:var(--hv-dim)}
@media (prefers-reduced-motion:reduce){.gpmot,.gpd,.gpb.tap,.gpalm,.gpr.pulse,.gpalarm>ha-icon,.gpflow path{animation:none}.gp3l{transition:none}}
`;
const GP_CSS_TAG = `<style>${GP_CSS}</style>`;

/** Abschnitt „Grundriss“ in Einstellungen → Haus */
function planSettingsHTML(p, D) {
  const G = D.grundriss || (D.grundriss = structuredClone(DEFAULT_LAYOUT.grundriss));
  return `<div class="set glass"><h2>${icon("mdi:floor-plan")}Grundriss</h2>
    <p class="hint">Je Etage ein Bild des Grundrisses hochladen (PNG, JPG, WebP oder SVG, höchstens 8 MB) oder ohne Bild auf dem Raster zeichnen, dann die Räume als Flächen markieren: Raum links wählen, Rechteck aufziehen oder beim Vieleck die Ecken nacheinander antippen (erste Ecke oder „Fertig“ schließt). Bei einem SVG übernimmt „Aus SVG“ eine Fläche per Klick. Ecken eines markierten Raums lassen sich verschieben. Mit „Türen“ die Türen auf die Wände setzen (bei einem SVG-Plan werden sie erkannt und zum Übernehmen vorgeschlagen) und die Treppe je Etage markieren; die Bewegungsspur läuft durch die Türen und beim Etagenwechsel zur Treppe. Der Plan erscheint als Seite „Grundriss“ und lässt sich unter Darstellung als Übersicht wählen.</p>
    <div class="srow"><span class="lbl">Temperatur als Farbe<small>Raumflächen nach Abweichung vom Soll des Thermostats (ohne Thermostat: 20–23°): grün im Ziel (±0,5°), türkis/blau zu kühl, gelb/orange zu warm</small></span><label class="tgl"><input type="checkbox" data-set="grundriss.temp_color" data-bool="1" ${G.temp_color !== false ? "checked" : ""}><span></span></label></div>
    <h3 class="gpfh">Erweiterungen</h3>
    ${FEATS.filter(([k]) => !FEATS_3D.includes(k)).map(([k, t, hint]) => `<div class="srow"><span class="lbl">${esc(t)}<small>${esc(hint)}</small></span><label class="tgl"><input type="checkbox" data-set="grundriss.${k}" data-bool="1" ${G[k] !== false ? "checked" : ""}><span></span></label></div>`).join("")}
    <div class="gped" data-u="gpedit"></div>
    ${GP_CSS_TAG}<style>${SET_CSS}</style></div>
  <div class="set glass"><h2>${icon("mdi:home-roof")}Dach und 3D-Ansicht</h2>
    <p class="hint">Die 3D-Ansicht zeigt alle Etagen schräg übereinander, auf Wunsch mit skizziertem Dach und der PV-Anlage darauf. Grundlage sind die Räume, die im Abschnitt „Grundriss“ gezeichnet sind.</p>
    ${FEATS.filter(([k]) => FEATS_3D.includes(k)).map(([k, t, hint]) => `<div class="srow"><span class="lbl">${esc(t)}<small>${esc(hint)}</small></span><label class="tgl"><input type="checkbox" data-set="grundriss.${k}" data-bool="1" ${G[k] !== false ? "checked" : ""}><span></span></label></div>`).join("")}
    ${G.dach !== false && G.drei_d !== false ? `<div class="srow"><span class="lbl">Dachform</span><select class="inp" data-set="grundriss.dach_form">${ROOFS.map(([k, t]) => `<option value="${k}" ${(G.dach_form || "sattel") === k ? "selected" : ""}>${t}</option>`).join("")}</select></div>
    <div class="srow"><span class="lbl">Dachstil</span><select class="inp" data-set="grundriss.dach_stil">${ROOF_STYLES.map(([k, t]) => `<option value="${k}" ${(G.dach_stil || "glas") === k ? "selected" : ""}>${t}</option>`).join("")}</select></div>
    <div class="srow"><span class="lbl">First drehen<small>Satteldach und Pultdach: First bzw. hohe Seite entlang der kürzeren statt der längeren Seite</small></span><label class="tgl"><input type="checkbox" data-set="grundriss.dach_dreh" data-bool="1" ${G.dach_dreh ? "checked" : ""}><span></span></label></div>${atticSettingsHTML(p, G)}${G.pv_dach !== false ? pvSettingsHTML(p, G) : ""}` : ""}
  </div>`;
}

/** Auswahl des Raums, der in der 3D-Ansicht als Dachboden im Dach liegt */
function atticSettingsHTML(p, G) {
  const m = p._model, out = m ? outdoorIds(m) : new Set();
  const list = m ? [...m.areas.values()].filter((a) => !out.has(a.id)).sort((a, b) => a.name.localeCompare(b.name, "de")) : [];
  const cur = G.dachboden || "", miss = cur && !list.some((a) => a.id === cur) ? `<option value="${esc(cur)}" selected>${esc(cur)} (nicht gefunden)</option>` : "";
  return `<div class="srow"><span class="lbl">Dachboden<small>Raum, der in der 3D-Ansicht als Dachboden im Dach liegt (Fläche = Grundfläche des Dachs, mit Temperatur, Licht, Fenstern und Warnungen wie auf den Etagen; Tipp öffnet den Raum). Eine Etage, auf der nur dieser Raum gezeichnet ist, erscheint dann nicht mehr gesondert.</small></span><select class="inp" data-set="grundriss.dachboden"><option value="" ${cur ? "" : "selected"}>Kein Dachboden</option>${list.map((a) => `<option value="${esc(a.id)}" ${a.id === cur ? "selected" : ""}>${esc(a.name)}</option>`).join("")}${miss}</select></div>`;
}

/** Einstellungen der PV auf dem Dach: Norden im Plan, Dachfläche je String; ohne Solar-Visualisierung bis zu vier eigene
 *  Strings (Sensor, kWp, Dachfläche), String 1 ohne Sensor = PV-Leistung gesamt */
function pvSettingsHTML(p, G) {
  const h = p._hass, sv = svPanel(h), svCfg = (sv && sv.config) || {};
  const svStrs = sv && (svCfg.strings || []).some((st) => Number(st && st.kwp) > 0) ? pvStrings(h, p._model, { ...p._layout, grundriss: { ...G, pv_seite: [] } }) : [];
  const side = G.pv_seite || [];
  const opts = (i) => PV_SIDES.map(([k, t]) => `<option value="${k}" ${(side[i] || "auto") === k ? "selected" : ""}>${t}</option>`).join("");
  const sel = (i, hint) => `<div class="srow"><span class="lbl">Dachfläche String ${i + 1}<small>${esc(hint)}</small></span><select class="inp" data-set="grundriss.pv_seite.${i}">${opts(i)}</select></div>`;
  const E = (p._model && p._model.energy) || {};
  const own = () => [0, 1, 2, 3].map((i) => {
    const st = (G.pv_strings || [])[i] || {}, kwp = i === 0 ? G.pv_kwp : st.kwp;
    const hint = i === 0 ? `Sensor leer = PV-Leistung gesamt (${E.pv || "keine erkannt"}); kWp für die Zahl der Module und die Helligkeit, leer = Dachfläche voll; Dachfläche automatisch = nach Süden`
      : "Weitere Dachfläche: Leistungssensor des Strings und kWp; leer = kein weiterer String";
    return `<div class="srow"><span class="lbl">String ${i + 1}<small>${esc(hint)}</small></span><span class="gp-pvs" style="display:flex;flex-wrap:wrap;gap:6px;justify-content:flex-end">
      <input class="inp" list="dl-all" style="width:220px" data-set="grundriss.pv_strings.${i}.e" value="${esc(st.e || "")}" placeholder="sensor.…" aria-label="Leistungssensor String ${i + 1}">
      <input class="inp" type="number" min="0" max="100" step="0.1" style="width:80px" placeholder="kWp" aria-label="kWp String ${i + 1}" data-set="${i === 0 ? "grundriss.pv_kwp" : `grundriss.pv_strings.${i}.kwp`}" data-num="1" value="${kwp > 0 ? kwp : ""}">
      <select class="inp" data-set="grundriss.pv_seite.${i}" aria-label="Dachfläche String ${i + 1}">${opts(i)}</select></span></div>`;
  }).join("");
  const rows = svStrs.length ? svStrs.map((st) => sel(st.i, `${NF1.format(st.kwp)} kWp, Ausrichtung laut Solar-Visualisierung: ${azTxt(st.az)}; automatisch = Dachfläche, die am besten dazu passt`)).join("") : own();
  return `<div class="srow"><span class="lbl">Norden im Plan<small>Für die Ausrichtung der PV-Module auf dem Dach</small></span><select class="inp" data-set="grundriss.nord" data-num="1">${NORTHS.map(([k, t]) => `<option value="${k}" ${(Number(G.nord) || 0) === k ? "selected" : ""}>${t}</option>`).join("")}</select></div>${rows}`;
}


/** Stil des Abschnitts in den Einstellungen; der Editor bringt seinen eigenen mit (grundriss-editor.js) */
const SET_CSS = `.gpfh{font-size:14px;margin:14px 0 4px;color:var(--hv-dim);font-weight:600}.gped{margin-top:6px}`;

// für grundriss-3d.js und grundriss-editor.js
export { ATTIC, atticArea, azTxt, devIcon, devList, doorNodes, edgeDist, energyDevs, feat, freeDevs, GRID, IMG_URL, imgURL, inside, kwTxt, labelPoint, lookCls, lookFx, outdoorIds,
  planHTML, planView, ptsAttr, pvStrings, r1, ROOF_STYLES, ROOFS, segDist, shownRooms, smapCss, smapEnts, smapURL, timeHass, wallRect, wallsFilter };
export { gpAction, gpAlarmHold, gpAlarmJump, gpCfg, gpWatch, mountEditor, planFloors, planOn, planPageHTML, planSettingsHTML, pvRoofWatch, tempColor, tempDev, updateAlarmBanner, updatePlan, updatePvRoof, updateTime };
