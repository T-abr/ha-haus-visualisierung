/* Haus Visualisierung – Grundriss-Editor (Einstellungen → Haus → Grundriss): Bild je Etage hochladen, Räume als Rechteck
 * oder Vieleck markieren (bei SVG per Klick übernehmen), Geräte frei platzieren, Türen/Treppen und Außenmauern setzen,
 * Maßstab, Raumhöhe und Fenster (grundriss-masse.js).
 * Eigenes Modul, damit das Panel es erst lädt, wenn der Abschnitt geöffnet wird (grundriss.js: Bindung gpedit → loadEditor). */

import { DOMAIN } from "./version.js";
import { DEFAULT_LAYOUT, entName, esc, icon } from "./grundlagen.js";
import { markDirty } from "./einstellungen.js";
import { buildModel } from "./modell.js";
import { devIcon, devList, doorNodes, edgeDist, feat, freeDevs, GRID, IMG_URL, imgURL, inside, labelPoint, lookCls, lookFx, ptsAttr, r1, segDist, smapCss, smapEnts, smapURL, wallRect, wallsFilter } from "./grundriss.js";
import { floorScale, innerRooms, LIMITS, MASSE_CSS, MAX_WINS, meter, newWin, planMax, scaleBar, scaleSVG, sizesHTML, snapWin, wallLine, winBar, winFields, winsSVG, winSuggest } from "./grundriss-masse.js";

const UPLOAD_URL = `/api/${DOMAIN}/grundriss_upload`;
const LOOKS = [["dim", "Gedimmt"], ["orig", "Original"], ["invert", "Invertiert"], ["walls", "Nur Mauern"]];
const MAX_PTS = 64, MAX_DOORS = 100;
const EN_AREA = "_energie";  // Gruppe „Ohne Raum“: PV, Speicher, Wallbox, Saugroboter
/** Name der Gruppe „Ohne Raum“ nach ihrem Inhalt */
const freeName = (ens) => [ens.some((d) => d.kind !== "vac") ? "PV, Speicher, Wallbox" : "", ens.some((d) => d.kind === "vac") ? "Saugroboter" : ""].filter(Boolean).join(", ");
/* SVG-Quelltext für „Aus SVG“ und die Türerkennung: einmal je Name laden */
const _texts = new Map();
function svgText(h, name) {
  if (!_texts.has(name)) {
    _texts.set(name, h.fetchWithAuth(`${IMG_URL}/${encodeURIComponent(name)}`)
      .then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.text(); })
      .catch((err) => { _texts.delete(name); throw err; }));
  }
  return _texts.get(name);
}
/** Linienzug vereinfachen (Ramer–Douglas–Peucker) */
function simplify(pts, tol) {
  if (pts.length < 4) return pts;
  const keep = new Uint8Array(pts.length);
  keep[0] = keep[pts.length - 1] = 1;
  const stack = [[0, pts.length - 1]];
  while (stack.length) {
    const [a, b] = stack.pop();
    let md = 0, mi = -1;
    for (let i = a + 1; i < b; i++) { const d = segDist(pts[i][0], pts[i][1], pts[a], pts[b]).d; if (d > md) { md = d; mi = i; } }
    if (md > tol && mi > 0) { keep[mi] = 1; stack.push([a, mi], [mi, b]); }
  }
  return pts.filter((_, i) => keep[i]);
}

/* ------------------------------------------------------------------------ */
/*  Editor (Einstellungen → Haus → Grundriss)                                */
/* ------------------------------------------------------------------------ */
/** SVG für den Editor entschärfen: keine Skripte, keine Ereignis-Attribute, keine fremden Verweise. */
function cleanSvg(text) {
  const doc = new DOMParser().parseFromString(text, "image/svg+xml");
  const svg = doc.documentElement;
  if (!svg || svg.nodeName.toLowerCase() !== "svg" || doc.querySelector("parsererror")) return null;
  svg.querySelectorAll("script,foreignObject,iframe,object,embed,animate,animateMotion,animateTransform,set,audio,video").forEach((n) => n.remove());
  for (const n of [svg, ...svg.querySelectorAll("*")]) {
    for (const a of [...n.attributes]) {
      const k = a.name.toLowerCase(), v = a.value.trim().toLowerCase();
      if (k.startsWith("on") || ((k === "href" || k === "xlink:href") && !v.startsWith("#") && !v.startsWith("data:image/"))) n.removeAttribute(a.name);
    }
  }
  return svg;
}

const edState = (p) => (p._gpEd = p._gpEd || { floor: null, tool: "rect", area: null, dev: null, draft: [], snap: true, msg: "" });

/** Etagen für den Editor: alle Bereiche, auch in den Einstellungen ausgeblendete, mit dem Entwurf (Reihenfolge,
 *  Außen-Etagen) wie die Liste „Etagen & Bereiche“; Raum-Objekte aus dem Panel-Modell (Geräte, Werte) */
function edModel(p) {
  const h = p._hass, D = p._draft, m = p._model;
  if (!m || !h || !D) return null;
  const key = JSON.stringify([D.floor_order, D.area_order, D.outdoor_floors]);
  const c = p._gpEdModel;
  if (c && c.m === m && c.areas === h.areas && c.floors === h.floors && c.key === key) return c.full;
  const full = buildModel(h, { ...D, hidden_areas: [] });
  for (const f of full.floors) f.areas = f.areas.map((a) => m.areas.get(a.id) || a);
  full.outdoor = full.floors.filter((f) => f.outdoor);
  p._gpEdModel = { m, areas: h.areas, floors: h.floors, key, full };
  return full;
}
function edFloors(p) {
  const m = edModel(p);
  return m ? m.floors : [];
}

function edDirty(p) {
  p._dirtySettings = true;
  markDirty(p, (k) => p._tabDirty(k));
}

/** Etage im Entwurf (angelegt bei Bedarf) */
function edFloor(p, fid, create) {
  const G = p._draft.grundriss || (p._draft.grundriss = structuredClone(DEFAULT_LAYOUT.grundriss));
  G.floors = G.floors || {};
  if (!G.floors[fid] && create) G.floors[fid] = { img: "", w: GRID[0], h: GRID[1], look: "dim", rooms: [], items: [] };
  return G.floors[fid] || null;
}
/** Leere Etagen (kein Bild, keine Räume) entfernt das Backend; im Entwurf gleich mit, damit „ungespeichert“ stimmt */
function edPrune(p, fid) {
  const G = p._draft.grundriss, f = G && G.floors && G.floors[fid];
  if (f && !f.img && !f.rooms.length) delete G.floors[fid];
}
/** Nächster Punkt auf einer Wand, die zwei Räume trennt (höchstens maxD entfernt): {p, d} oder null */
function wallSnap(rooms, x, y, tol, maxD) {
  let best = null;
  for (const r of rooms) r.pts.forEach((pa, i) => {
    const sd = segDist(x, y, pa, r.pts[(i + 1) % r.pts.length]);
    if (sd.d > maxD || (best && sd.d >= best.d)) return;
    if (rooms.filter((q) => edgeDist(q.pts, sd.x, sd.y) <= tol).length >= 2) best = { p: [r1(sd.x), r1(sd.y)], d: sd.d };
  });
  return best;
}
/** Vorschläge der Türerkennung, die noch nicht als Tür gesetzt sind */
const openSug = (S, c) => { const tol = Math.max(c.w, c.h) / 40; return (S.sug || []).filter((q) => !(c.doors || []).some((d) => Math.hypot(d.x - q.x, d.y - q.y) <= tol)); };
/** Tür setzen bzw. entfernen: Tipp auf einen Vorschlag übernimmt ihn, Tipp nahe einer gesetzten Tür entfernt sie, sonst auf die
 *  nächste Wand einrasten, die zwei Räume trennt */
function toggleDoor(p, c0, x, y) {
  const S = edState(p), tol = Math.max(c0.w, c0.h) / 40, doors = c0.doors || [];
  const hit = doors.findIndex((d) => Math.hypot(d.x - x, d.y - y) <= tol);
  if (hit >= 0) {
    const c = edFloor(p, S.floor, true);
    c.doors = doors.filter((_, i) => i !== hit); S.msg = "Tür entfernt.";
    S.sug = (S.sug || []).filter((q) => Math.hypot(q.x - doors[hit].x, q.y - doors[hit].y) > tol);
    edDirty(p);
    return;
  }
  if (S.doorKind === "treppe") {
    // Treppe: Punkt im Raum (Treppenhaus) oder an seiner Wand, verbindet die Etagen in der Bewegungsspur
    if (!c0.rooms.some((r) => inside(r.pts, x, y) || edgeDist(r.pts, x, y) <= tol)) { S.msg = "Die Treppe gehört in einen Raum, z. B. ins Treppenhaus."; return; }
    if (doors.length >= MAX_DOORS) { S.msg = `Höchstens ${MAX_DOORS} Türen und Treppen je Etage.`; return; }
    const c = edFloor(p, S.floor, true);
    c.doors = [...doors, { x: r1(x), y: r1(y), k: "treppe" }]; S.msg = "Treppe gesetzt.";
    edDirty(p);
    return;
  }
  const sg = openSug(S, c0).find((q) => Math.hypot(q.x - x, q.y - y) <= tol);
  const w = sg ? { p: [sg.x, sg.y] } : wallSnap(c0.rooms, x, y, tol, tol * 2);
  if (!w) { S.msg = "Eine Tür gehört auf eine Wand zwischen zwei Räumen."; return; }
  if (doors.length >= MAX_DOORS) { S.msg = `Höchstens ${MAX_DOORS} Türen je Etage.`; return; }
  const c = edFloor(p, S.floor, true);
  c.doors = [...doors, { x: w.p[0], y: w.p[1] }]; S.msg = sg ? "Vorschlag übernommen." : "";
  edDirty(p);
}
/** Türen im SVG-Plan erkennen: Elemente mit „Tür“/„door“ in id, class oder Ebenenname und Türbögen (Viertelkreis, Mittelpunkt =
 *  Angel); Ergebnis eingerastet auf Wände zwischen zwei Räumen, als Vorschläge [{x, y}] zum Bestätigen */
function detectDoors(root, c) {
  const src = root.querySelector(".gpe-src svg");
  if (!src || !c.rooms.length) return [];
  const M = Math.max(c.w, c.h), tol = M / 40, base = root.getScreenCTM().inverse(), out = [];
  const add = (w) => { if (w && out.length < MAX_DOORS && !out.some((q) => Math.hypot(q.x - w.p[0], q.y - w.p[1]) < tol * 1.5)) out.push({ x: w.p[0], y: w.p[1] }); };
  for (const el of [...src.querySelectorAll("*")].slice(0, 6000)) {
    if (typeof el.getBBox !== "function" || typeof el.getScreenCTM !== "function") continue;
    let b;
    try { b = el.getBBox(); } catch (err) { continue; }
    if (!b.width && !b.height) continue;
    const m = base.multiply(el.getScreenCTM()), tr = (x, y) => { const q = new DOMPoint(x, y).matrixTransform(m); return [q.x, q.y]; };
    const cs = [tr(b.x, b.y), tr(b.x + b.width, b.y), tr(b.x + b.width, b.y + b.height), tr(b.x, b.y + b.height)];
    const xs = cs.map((q) => q[0]), ys = cs.map((q) => q[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const name = `${el.id || ""} ${el.getAttribute("class") || ""} ${el.getAttribute("inkscape:label") || ""}`;
    if (/t(ü|ue)r|door/i.test(name)) { add(wallSnap(c.rooms, (x0 + x1) / 2, (y0 + y1) / 2, tol, Math.hypot(x1 - x0, y1 - y0) / 2 + tol)); continue; }
    const tag = el.tagName.toLowerCase();
    if ((tag !== "path" && tag !== "polyline") || typeof el.getTotalLength !== "function") continue;
    const w = x1 - x0, h = y1 - y0, r = (w + h) / 2;
    if (!w || !h || w / h < 0.7 || w / h > 1.4 || r < M * 0.012 || r > M * 0.12) continue;
    const L = el.getTotalLength(), mp = el.getPointAtLength(L / 2), mid = tr(mp.x, mp.y);
    // Viertelkreis: die Bildmitte des Bogens liegt r von der Angel (einer Ecke) entfernt und nah an der gegenüberliegenden Ecke
    const box = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]], dist = box.map((q) => Math.hypot(q[0] - mid[0], q[1] - mid[1]));
    const hi = dist.indexOf(Math.max(...dist)), H = box[hi], far = box[(hi + 2) % 4];
    if (dist[hi] < r * 0.75 || dist[hi] > r * 1.15 || Math.hypot(far[0] - mid[0], far[1] - mid[1]) > r * 0.6) continue;
    // Türöffnung = Mitte zwischen Angel und einer der beiden Nachbarecken (die auf der Wand liegt)
    const cand = [box[(hi + 1) % 4], box[(hi + 3) % 4]].map((q) => wallSnap(c.rooms, (H[0] + q[0]) / 2, (H[1] + q[1]) / 2, tol, tol)).filter(Boolean);
    add(cand.sort((a, b2) => a.d - b2.d)[0]);
  }
  return out;
}
/** Gerät auf den Plan setzen (bzw. verschieben) oder mit pt = null zurück in die Symbolreihe */
function setItem(p, fid, e, pt) {
  const c = edFloor(p, fid, true);
  c.items = (c.items || []).filter((it) => it.e !== e);
  if (pt) c.items.push({ e, x: pt[0], y: pt[1] });
  edDirty(p);
}

/* ---- Maße und Fenster (Rechnung und HTML in grundriss-masse.js) ---- */
/** Maßstab der Etage {ppm, from} oder null */
const edScale = (p, f, c) => floorScale(p._model, p._draft, edFloors(p), f, c);
/** Vorschläge für Fenster aus den platzierten Fensterkontakten der Etage */
function edWinSug(p, f, c, ppm) {
  const S = edState(p), h = p._hass, kinds = new Set();
  if (!ppm || S.tool !== "win") return [];
  for (const r of c.rooms) { const a = p._model.areas.get(r.area); if (a) devList(a, h).forEach((d) => { if (d.kind === "contact") kinds.add(d.e); }); }
  const list = (c.items || []).filter((it) => kinds.has(it.e)).map((it) => ({ ...it, dc: ((h.states[it.e] || {}).attributes || {}).device_class || "", name: entName(h, it.e) }));
  return winSuggest(innerRooms(p._model, c), c, list, ppm, S.winNo || new Set());
}
/** Messlinie und Fenster als SVG */
function masseSVG(p, f, c) {
  const S = edState(p), s = f.outdoor ? null : edScale(p, f, c), ppm = s ? s.ppm : 0;
  return winsSVG(innerRooms(p._model, c), c, ppm, S.tool === "win", S.win, edWinSug(p, f, c, ppm)) + (S.tool === "scale" ? scaleSVG(c, S.ms) : "");
}
/** Nur Linie, Fenster und Maße neu zeichnen (beim Ziehen und nach Eingaben, damit das Feld den Fokus behält) */
function masseDraw(p, el) {
  const S = edState(p), f = edFloors(p).find((x) => x.id === S.floor), c = edFloor(p, S.floor, false), g = el.querySelector(".gpe-ws"), z = el.querySelector(".gpe-sizes");
  if (!f || !c) return;
  if (g) g.innerHTML = masseSVG(p, f, c);
  if (z) z.innerHTML = sizesHTML(p._model, p._draft, edFloors(p));
}
/** Fenster anlegen und wählen */
function addWins(p, list) {
  const S = edState(p), c = edFloor(p, S.floor, true), have = c.windows || [], add = list.slice(0, Math.max(0, MAX_WINS - have.length));
  if (!add.length) { S.msg = `Höchstens ${MAX_WINS} Fenster und Außentüren je Etage.`; return; }
  c.windows = [...have, ...add];
  S.win = c.windows.length - 1; S.msg = "";
  edDirty(p);
}
/** Eingabefelder der Maße übernehmen; false = nicht zuständig bzw. nichts geändert */
function masseInput(p, t) {
  const S = edState(p), c = edFloor(p, S.floor, false), k = t.dataset.gpe;
  if (!c) return false;
  if (k === "ms-m") {
    const m = meter("m", t.value), s = S.ms || c.scale;
    if (m === null || !s) { t.value = (s && s.m) || ""; return false; }
    c.scale = { a: s.a, b: s.b, m }; S.ms = null; t.value = m;
  } else if (k === "ms-rh") {
    const v = meter("rh", t.value);
    if (v === null) delete c.rh; else c.rh = v;
    t.value = v ?? "";
  } else {
    const w = (c.windows || [])[S.win], d = k.slice(4);
    if (!w || !LIMITS[d]) return false;
    const v = meter(d, t.value);
    if (v !== null) {
      w[d] = v;
      S.winLast = { ...S.winLast, [w.k]: { b: w.b, h: w.h, u: w.u } };
      if (d === "b") winMove(p, c, w, w.x, w.y);
    }
    t.value = w[d];
  }
  edDirty(p);
  return true;
}
/** Fenster an die nächste Außenwand bei (x, y) legen; bleibt, wo es ist, wenn dort keine ist */
function winMove(p, c, w, x, y) {
  const f = edFloors(p).find((q) => q.id === edState(p).floor), s = f && edScale(p, f, c);
  const q = s && snapWin(innerRooms(p._model, c), x, y, w.b, s.ppm, planMax(c) / 8);
  if (q) [w.x, w.y] = q;
  return !!q;
}
const SCALE_MSG = "Eine Wand antippen oder eine Linie ziehen, deren Länge du kennst, am genauesten die längste, dann die Länge eintragen. Andere Etagen übernehmen den Maßstab über die Außenmauern.";
const WIN_MSG = "Außenwand antippen setzt ein Fenster in der gewählten Art. Antippen wählt es, Ziehen verschiebt es entlang der Außenwände. Neue bekommen die zuletzt eingegebenen Maße.";

function edInner(p) {
  const S = edState(p), floors = edFloors(p);
  if (!floors.length) return '<p class="hint">Keine Etagen oder Bereiche vorhanden.</p>';
  if (!floors.some((f) => f.id === S.floor)) S.floor = floors[0].id;
  const f = floors.find((x) => x.id === S.floor), c = edFloor(p, f.id, false) || { img: "", w: GRID[0], h: GRID[1], look: "dim", rooms: [], items: [] };
  const W = c.w, H = c.h, done = new Map(c.rooms.map((r) => [r.area, r]));
  // Außenbereiche (Bereiche der Außen-Etagen) lassen sich auf jeder Innen-Etage markieren; Energie-Symbole und Saugroboter gehören zu keinem Raum
  const outs = !f.outdoor && feat(p._draft, "aussen") ? ((edModel(p) || {}).outdoor || []).flatMap((x) => x.areas) : [];
  const fAreas = [...f.areas, ...outs], ens = freeDevs(p._model, p._hass, p._draft);
  // Karte des Saugroboters: Werkzeug nur, wenn eingeschaltet und eine Karte (image-Entität) da ist bzw. schon gesetzt
  const smaps = feat(p._draft, "sauger_karte") ? smapEnts(p._hass, p._draft) : [];
  if (S.tool === "smap" && !smaps.length && !c.smap) S.tool = "rect";
  if (S.area === EN_AREA && (S.tool !== "dev" || !ens.length)) S.area = null;
  if (S.area !== EN_AREA && (!S.area || !fAreas.some((a) => a.id === S.area))) S.area = (fAreas.find((a) => !done.has(a.id)) || fAreas[0] || {}).id || null;
  const svg = !!(c.img && c.img.endsWith(".svg"));
  if (S.tool === "pick" && !svg) S.tool = "rect";
  // Maße und Fenster gibt es nur für Innen-Etagen
  if (f.outdoor && (S.tool === "scale" || S.tool === "win")) S.tool = "rect";
  const scaleMode = S.tool === "scale", winMode = S.tool === "win", ppm = winMode ? (edScale(p, f, c) || { ppm: 0 }).ppm : 0, winSug = winMode ? edWinSug(p, f, c, ppm) : [];
  const devMode = S.tool === "dev", h = p._hass, curArea = S.area && S.area !== EN_AREA ? p._model.areas.get(S.area) : null;
  const items = new Map((c.items || []).map((it) => [it.e, it]));
  const devs = S.area === EN_AREA ? ens : curArea ? devList(curArea, h) : [];
  if (S.dev && !devs.some((d) => d.e === S.dev)) S.dev = null;
  if (devMode && !S.dev && devs.length) S.dev = (devs.find((d) => !items.has(d.e)) || devs[0]).e;
  const tool = (k, ic, t) => `<button class="pbtn sm${S.tool === k ? " primary" : ""}" data-gpe="tool" data-v="${k}" aria-pressed="${S.tool === k}">${icon(ic)}${t}</button>`;
  const btn = (a) => `<button class="gper${a.id === S.area ? " on" : ""}${done.has(a.id) ? " ok" : ""}" data-gpe="area" data-v="${esc(a.id)}">${icon(done.has(a.id) ? "mdi:check-circle" : "mdi:circle-outline")}<span>${esc(a.name)}</span></button>`;
  const enDone = ens.some((d) => items.has(d.e));
  const rooms = f.areas.map(btn).join("") + (outs.length ? `<small>Außenbereich</small>${outs.map(btn).join("")}` : "")
    + (ens.length ? `<small>Ohne Raum (nur Geräte)</small><button class="gper${S.area === EN_AREA ? " on" : ""}${enDone ? " ok" : ""}" data-gpe="area" data-v="${EN_AREA}">${icon(ens.some((d) => d.kind !== "vac") ? "mdi:solar-power-variant" : "mdi:robot-vacuum")}<span>${esc(freeName(ens))}</span></button>` : "");
  const polys = c.rooms.map((r) => {
    const a = p._model.areas.get(r.area), [x, y] = labelPoint(r.pts);
    return `<polygon class="gpe-r${r.area === S.area ? " sel" : ""}" data-area="${esc(r.area)}" points="${ptsAttr(r.pts)}"/><text class="gpe-t" x="${x}" y="${y}" font-size="${Math.max(W, H) / 55}">${esc(a ? a.name : r.area)}</text>`;
  }).join("");
  const sel = done.get(S.area);
  const doorMode = S.tool === "door", wallMode = S.tool === "walls", smapMode = S.tool === "smap";
  // Außenmauern: gesetzter Rahmen durchgezogen, Vorschlag aus den Innenräumen gestrichelt (nur im Werkzeug „Außenmauern“)
  const wr = wallMode ? wallRect(p._model, p._draft, f, c) : null;
  const wallSvg = wr ? `<rect class="gpe-wall${c.walls ? "" : " auto"}" x="${wr[0]}" y="${wr[1]}" width="${r1(wr[2] - wr[0])}" height="${r1(wr[3] - wr[1])}"/>` : "";
  const handles = sel && S.tool !== "pick" && !devMode && !doorMode && !wallMode && !scaleMode && !winMode ? sel.pts.map(([x, y], i) => `<circle class="gpe-h" data-i="${i}" cx="${x}" cy="${y}" r="${Math.max(W, H) / 110}"/>`).join("") : "";
  const draft = S.draft.length ? `<polyline class="gpe-d" points="${ptsAttr(S.draft)}"/>${S.draft.map(([x, y], i) => `<circle class="gpe-dp${i === 0 ? " first" : ""}" cx="${x}" cy="${y}" r="${Math.max(W, H) / (i === 0 ? 90 : 140)}"/>`).join("")}` : "";
  const curName = S.area === EN_AREA ? freeName(ens) : S.area ? (p._model.areas.get(S.area) || { name: S.area }).name : "";
  // Geräte-Modus: Liste der Geräte des Raums; platzierte Geräte aller Räume als Symbole auf dem Plan
  const kindOf = new Map();
  for (const a of fAreas) devList(p._model.areas.get(a.id) || a, h).forEach((d) => kindOf.set(d.e, { kind: d.kind, area: a }));
  ens.forEach((d) => kindOf.set(d.e, { kind: d.kind, area: { id: EN_AREA } }));
  const chips = devMode ? `<div class="gpe-devs">${devs.length ? devs.map((d) => `<button class="gpe-dc${d.e === S.dev ? " on" : ""}${items.has(d.e) ? " ok" : ""}" data-gpe="dev" data-v="${esc(d.e)}" title="${esc(d.e)}">${icon(devIcon(h, d.e, d.kind, false))}<span>${esc(entName(h, d.e, curArea || undefined))}</span>${items.has(d.e) ? icon("mdi:map-marker-check") : ""}</button>`).join("") : "<small>Keine Lichter, Fenster, Bewegungsmelder, Kameras, Rollläden, Melder, Steckdosen oder Thermostate in diesem Raum.</small>"}</div>` : "";
  const placedIcons = [...items.values()].filter((it) => kindOf.has(it.e)).map((it) => {
    const k = kindOf.get(it.e);
    return `<span class="gpe-dv${devMode ? " act" : ""}${it.e === S.dev ? " sel" : ""}" data-eid="${esc(it.e)}" data-area="${esc(k.area.id)}" style="left:${r1((it.x / W) * 100)}%;top:${r1((it.y / H) * 100)}%" title="${esc(entName(h, it.e))}">${icon(devIcon(h, it.e, k.kind, false))}</span>`;
  }).join("");
  // Türen: gesetzte als Punkt auf der Wand, im Werkzeug „Türen“ zusätzlich der Ersatz (Mitte gemeinsamer Wände) hohl
  const dR = Math.max(W, H) / 90, setDoors = c.doors || [];
  const autoDoors = doorMode ? doorNodes(c.rooms, setDoors, W, H).filter((d) => !setDoors.some((x) => x.x === d.p[0] && x.y === d.p[1])) : [];
  const sug = doorMode ? openSug(S, c) : [];
  const doorsSvg = sug.map((d) => `<circle class="gpe-door sug" cx="${d.x}" cy="${d.y}" r="${dR * 1.3}"><title>erkannte Tür – antippen übernimmt</title></circle>`).join("")
    + setDoors.map((d) => (d.k === "treppe" ? `<rect class="gpe-stair${doorMode ? " act" : ""}" x="${r1(d.x - dR * 1.3)}" y="${r1(d.y - dR * 1.3)}" width="${r1(dR * 2.6)}" height="${r1(dR * 2.6)}"><title>Treppe</title></rect>` : `<circle class="gpe-door${doorMode ? " act" : ""}" cx="${d.x}" cy="${d.y}" r="${dR}"/>`)).join("")
    + autoDoors.map((d) => `<circle class="gpe-door auto" cx="${d.p[0]}" cy="${d.p[1]}" r="${dR}"><title>Raum ohne gesetzte Tür: Mitte der gemeinsamen Wand</title></circle>`).join("");
  const devName = S.dev ? entName(h, S.dev, curArea || undefined) : "";
  const devMsg = !curName ? "" : !devs.length ? `Keine platzierbaren Geräte: ${curName}` : items.has(S.dev) ? `Symbol ziehen oder neue Stelle antippen: ${devName}` : `Stelle im Plan antippen: ${devName}`;
  return `<div class="srow gpe-top">
      <span class="lbl">Etage</span><select class="inp" data-gpe="floor">${floors.map((x) => `<option value="${esc(x.id)}" ${x.id === f.id ? "selected" : ""}>${esc(x.name)}</option>`).join("")}</select>
      <label class="pbtn sm gpe-up">${icon("mdi:upload")}${c.img ? "Bild ersetzen" : "Bild hochladen"}<input type="file" accept="image/png,image/jpeg,image/webp,image/svg+xml,.svg" data-gpe="file" hidden></label>
      ${c.img ? `<select class="inp" data-gpe="look" title="Darstellung des Bildes">${LOOKS.map(([k, t]) => `<option value="${k}" ${(c.look || "dim") === k ? "selected" : ""}>${t}</option>`).join("")}</select>
        <button class="pbtn sm danger" data-gpe="noimg">${icon("mdi:image-remove")}Bild entfernen</button>` : '<small class="st">ohne Bild: Raster</small>'}
    </div>
    <div class="gpe-grid">
      <div class="gpe-rooms"><small>Räume der Etage</small>${rooms || "<small>Keine Räume.</small>"}</div>
      <div class="gpe-main">
        <div class="gpe-tools">${tool("rect", "mdi:vector-rectangle", "Rechteck")}${tool("poly", "mdi:vector-polygon", "Vieleck")}${svg ? tool("pick", "mdi:cursor-default-click", "Aus SVG") : ""}${tool("dev", "mdi:map-marker-plus-outline", "Geräte")}${tool("door", "mdi:door", "Türen")}${tool("walls", "mdi:wall", "Außenmauern")}${smaps.length || c.smap ? tool("smap", "mdi:robot-vacuum", "Saugerkarte") : ""}${f.outdoor ? "" : tool("scale", "mdi:ruler-square", "Maße") + tool("win", "mdi:window-closed-variant", "Fenster")}</div>
        <div class="gpe-tools gpe-acts"><label class="gpe-snap"><input type="checkbox" data-gpe="snap" ${S.snap ? "checked" : ""}>Einrasten</label>
          <span class="sp"></span>
          ${S.draft.length ? `<button class="pbtn sm primary" data-gpe="finish"${S.draft.length < 3 ? " disabled" : ""}>${icon("mdi:check")}Fertig</button><button class="pbtn sm" data-gpe="cancel">${icon("mdi:close")}Abbrechen</button>` : ""}
          ${scaleMode || winMode ? "" : smapMode ? (c.smap ? `<button class="pbtn sm danger" data-gpe="smap-del">${icon("mdi:map-marker-remove-outline")}Karte entfernen</button>` : "") : wallMode ? (c.walls ? `<button class="pbtn sm" data-gpe="walls-auto">${icon("mdi:auto-fix")}Automatisch</button>` : "") : devMode ? (S.dev && items.has(S.dev) ? `<button class="pbtn sm" data-gpe="unplace">${icon("mdi:map-marker-remove-outline")}Vom Plan nehmen</button>` : "")
            : doorMode ? `<span class="gpe-kind"><button class="pbtn sm${S.doorKind !== "treppe" ? " primary" : ""}" data-gpe="kind" data-v="tuer" aria-pressed="${S.doorKind !== "treppe"}">${icon("mdi:door")}Tür</button><button class="pbtn sm${S.doorKind === "treppe" ? " primary" : ""}" data-gpe="kind" data-v="treppe" aria-pressed="${S.doorKind === "treppe"}">${icon("mdi:stairs")}Treppe</button></span>` + (sug.length ? `<button class="pbtn sm primary" data-gpe="door-all">${icon("mdi:check-all")}Erkannte Türen übernehmen (${sug.length})</button><button class="pbtn sm" data-gpe="door-no">${icon("mdi:close")}Verwerfen</button>` : "") : sel ? `<button class="pbtn sm danger" data-gpe="del">${icon("mdi:delete-outline")}Fläche löschen</button>` : ""}</div>
        ${chips}${smapMode ? smapBar(p, c, smaps) : ""}${scaleMode ? scaleBar(c, S.ms) : winMode && ppm ? winBar(S.winK || "fenster", winSug) : ""}
        <div class="gpe-msg">${esc(S.msg || (scaleMode ? (c.rooms.length || c.img ? SCALE_MSG : "Zuerst Räume zeichnen oder ein Bild hochladen.") : winMode ? (ppm ? WIN_MSG : "Zuerst im Werkzeug „Maße“ den Maßstab festlegen und die Räume zeichnen.") : smapMode ? (c.smap ? "Karte ziehen zum Verschieben, mit den Reglern Größe, Drehung und Deckkraft anpassen, bis Wände und Räume übereinander liegen. Was die Karte zeigt (Weg, Roboter, Räume, Hintergrund), stellt man in den Optionen der Saugroboter-Integration ein." : "Karte des Saugroboters wählen: Sie liegt dann über dieser Etage und lässt sich ausrichten.") : wallMode ? `${c.walls ? "Außenmauern gesetzt (durchgezogen)." : wr ? "Vorschlag aus den Innenräumen (gestrichelt)." : "Noch keine Außenmauern."} Rechteck um die Außenmauern aufziehen, auf jeder Etage um denselben Umriss: Daran werden alle Etagen gleich groß und deckungsgleich ausgerichtet.` : doorMode && S.doorKind === "treppe" ? "Treppe ins Treppenhaus tippen (auf jeder Etage), gesetzte antippen entfernt sie. Die Bewegungsspur läuft beim Etagenwechsel zur Treppe; ohne Treppe steht „↑ OG“ bzw. „von EG“ am Melder." : doorMode ? `${sug.length ? `${sug.length} Türen im Plan erkannt (blau): einzeln antippen oder alle übernehmen. ` : ""}Tür auf die Wand zwischen zwei Räumen tippen, gesetzte Tür antippen entfernt sie (${setDoors.filter((d) => d.k !== "treppe").length} gesetzt). Hohle Kreise: Räume ganz ohne gesetzte Tür erreicht die Bewegungsspur über die Mitte der gemeinsamen Wand.` : devMode ? devMsg : curName ? `${sel ? "Ecken ziehen zum Anpassen oder neu zeichnen" : S.tool === "pick" ? "Fläche im SVG anklicken" : S.tool === "poly" ? "Ecken nacheinander antippen" : "Rechteck aufziehen"}: ${curName}` : ""))}</div>
        ${scaleMode ? `<div class="gpe-sizes">${sizesHTML(p._model, p._draft, floors)}</div>` : ""}
        <div class="gpe-cv${S.tool === "pick" ? " pick" : ""}${devMode ? " dev" : ""}${doorMode ? " door" : ""}${wallMode ? " walls" : ""}${smapMode ? " smap" : ""}" style="aspect-ratio:${W}/${H}">
          <svg class="gpe-svg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">
            ${c.look === "walls" ? `<defs>${wallsFilter("gpe-wm")}</defs>` : ""}
            ${c.img ? (svg ? `<g class="gpe-src ${lookCls(c)}"${lookFx(c, "gpe-wm")}></g>` : `<image class="gpimg ${lookCls(c)}"${lookFx(c, "gpe-wm")} width="${W}" height="${H}" preserveAspectRatio="none"/>`) : `<rect width="${W}" height="${H}" class="gpe-bg"/>`}
            ${c.img ? "" : gridLines(W, H)}
            <g class="gpe-rs">${polys}</g>${wallSvg}<g class="gpe-ws">${masseSVG(p, f, c)}</g><g class="gpe-drs">${doorsSvg}</g><g class="gpe-hs">${handles}</g><g class="gpe-ds">${draft}</g><rect class="gpe-box" style="display:none"/><g class="gpe-hover"></g>
          </svg>
          ${c.smap ? `<img class="gpe-sm${smapMode ? " act" : ""}" alt="" src="${esc(smapURL(h, c.smap.e))}" style="${smapCss(c.smap, [0, 0, W, H])}">` : ""}
          <div class="gpe-dvs">${placedIcons}</div>
        </div>
        ${winMode && ppm ? winFields(c, S.win) : ""}
      </div>
    </div>`;
}

/** Bedienleiste der Saugerkarte: Auswahl der Karte, Größe (in % der Planbreite), Drehung, Deckkraft */
function smapBar(p, c, smaps) {
  const sm = c.smap, h = p._hass, list = sm && !smaps.includes(sm.e) ? [sm.e, ...smaps] : smaps;
  const rng = (k, t, min, max, step, v, unit) => `<label class="gpe-rg"><span>${t}</span><input type="range" data-gpe="smap-${k}" min="${min}" max="${max}" step="${step}" value="${v}"><b>${v}${unit}</b></label>`;
  return `<div class="gpe-smb"><select class="inp" data-gpe="smap-e" aria-label="Karte des Saugroboters"><option value="">– keine Karte –</option>${list.map((e) => `<option value="${esc(e)}" ${sm && sm.e === e ? "selected" : ""}>${esc(entName(h, e))}</option>`).join("")}</select>
    ${sm ? rng("s", "Größe", 5, 400, 0.5, r1((sm.s / c.w) * 100), " %") + rng("r", "Drehung", -180, 180, 1, sm.r || 0, "°") + rng("o", "Deckkraft", 10, 100, 5, Math.round((sm.o ?? 0.8) * 100), " %") : ""}</div>`;
}
/** Karte setzen bzw. entfernen; neue Karte mittig auf den Außenmauern (bzw. der Etage) in deren Breite */
function setSmap(p, fid, e) {
  const c = edFloor(p, fid, true);
  if (!e) { delete c.smap; edDirty(p); return; }
  if (c.smap) { c.smap = { ...c.smap, e }; edDirty(p); return; }
  const f = edFloors(p).find((x) => x.id === fid), wr = f ? wallRect(p._model, p._draft, f, c) : null;
  const [x0, y0, x1, y1] = wr || [0, 0, c.w, c.h];
  c.smap = { e, cx: r1((x0 + x1) / 2), cy: r1((y0 + y1) / 2), s: r1(x1 - x0), r: 0, o: 0.8 };
  edDirty(p);
}
/** Regler der Saugerkarte in den Entwurf übernehmen (live beim Ziehen, ohne Neuaufbau) */
function smapInput(p, el, t) {
  const c = edFloor(p, edState(p).floor, false), sm = c && c.smap, k = t.dataset.gpe.slice(5), v = Number(t.value);
  if (!sm || !Number.isFinite(v)) return false;
  if (k === "s") sm.s = r1((v / 100) * c.w);
  else if (k === "r") sm.r = v;
  else if (k === "o") sm.o = v / 100;
  else return false;
  const b = t.parentElement.querySelector("b");
  if (b) b.textContent = `${v}${k === "r" ? "°" : " %"}`;
  const im = el.querySelector(".gpe-sm");
  if (im) im.setAttribute("style", smapCss(sm, [0, 0, c.w, c.h]));
  return true;
}

function gridLines(W, H) {
  const s = snapStep(W, H) * 5;
  let d = "";
  for (let x = s; x < W; x += s) d += `M${x} 0V${H}`;
  for (let y = s; y < H; y += s) d += `M0 ${y}H${W}`;
  return `<path class="gpe-gl" d="${d}"/>`;
}
const snapStep = (W, H) => { const r = Math.max(W, H) / 100; const e = 10 ** Math.floor(Math.log10(r)); return [1, 2, 5, 10].map((k) => k * e).find((k) => k >= r) || r; };

/** Punkt einrasten: an Ecken anderer Räume, dann an ihre Kanten, sonst ans Raster */
function snapPt(p, c, x, y, skip) {
  const S = edState(p), W = c.w, H = c.h;
  x = Math.max(0, Math.min(W, x)); y = Math.max(0, Math.min(H, y));
  if (!S.snap) return [r1(x), r1(y)];
  const tol = Math.max(W, H) / 70;
  let best = null, bd = tol;
  for (const r of c.rooms) {
    if (r.area === skip) continue;
    for (const q of r.pts) { const d = Math.hypot(q[0] - x, q[1] - y); if (d < bd) { bd = d; best = q; } }
  }
  if (best) return [best[0], best[1]];
  bd = tol * 0.7;
  for (const r of c.rooms) {
    if (r.area === skip) continue;
    r.pts.forEach((q, i) => { const s = segDist(x, y, q, r.pts[(i + 1) % r.pts.length]); if (s.d < bd) { bd = s.d; best = [r1(s.x), r1(s.y)]; } });
  }
  if (best) return best;
  const g = snapStep(W, H);
  return [r1(Math.round(x / g) * g), r1(Math.round(y / g) * g)];
}

function setRoom(p, fid, area, pts) {
  const c = edFloor(p, fid, true);
  const r = c.rooms.find((x) => x.area === area);
  if (r) r.pts = pts; else c.rooms.push({ area, pts });
  const S = edState(p), f = edFloors(p).find((x) => x.id === fid);
  S.draft = []; S.msg = "";
  // weiter zum nächsten noch nicht markierten Raum
  if (!r && f) { const next = f.areas.find((a) => !c.rooms.some((x) => x.area === a.id)); if (next) S.area = next.id; }
  edDirty(p);
}

/** Fläche aus einem SVG-Element: Punkte im Koordinatensystem des Editors */
function shapePts(el, root, c) {
  const toEd = root.getScreenCTM().inverse().multiply(el.getScreenCTM());
  const tr = (x, y) => { const q = new DOMPoint(x, y).matrixTransform(toEd); return [q.x, q.y]; };
  const tag = el.tagName.toLowerCase();
  let pts = [];
  if (tag === "rect") {
    const x = el.x.baseVal.value, y = el.y.baseVal.value, w = el.width.baseVal.value, h = el.height.baseVal.value;
    pts = [tr(x, y), tr(x + w, y), tr(x + w, y + h), tr(x, y + h)];
  } else if ((tag === "polygon" || tag === "polyline") && el.points) {
    pts = [...el.points].map((q) => tr(q.x, q.y));
  } else if (typeof el.getTotalLength === "function") {
    const L = el.getTotalLength(), n = Math.min(400, Math.max(24, Math.round(L / 2)));
    for (let i = 0; i < n; i++) { const q = el.getPointAtLength((L * i) / n); pts.push(tr(q.x, q.y)); }
    pts = simplify(pts, Math.max(c.w, c.h) / 400);
  } else if (typeof el.getBBox === "function") {
    const b = el.getBBox();
    pts = [tr(b.x, b.y), tr(b.x + b.width, b.y), tr(b.x + b.width, b.y + b.height), tr(b.x, b.y + b.height)];
  }
  if (pts.length > MAX_PTS) pts = simplify(pts, Math.max(c.w, c.h) / 150).slice(0, MAX_PTS);
  return pts.map(([x, y]) => [r1(Math.max(0, Math.min(c.w, x))), r1(Math.max(0, Math.min(c.h, y)))]);
}
const GEOM = new Set(["rect", "polygon", "polyline", "path", "circle", "ellipse"]);
/** Kleinste Fläche des SVG unter dem Zeiger (Räume liegen innerhalb der Außenwand) */
function pickShape(p, root, e) {
  const src = root.querySelector(".gpe-src");
  if (!src) return null;
  const stack = (p.shadowRoot.elementsFromPoint ? p.shadowRoot.elementsFromPoint(e.clientX, e.clientY) : [e.target]).filter((n) => src.contains(n) && GEOM.has(n.tagName.toLowerCase()));
  let best = null, ba = Infinity;
  for (const n of stack) {
    const b = n.getBoundingClientRect(), a = b.width * b.height;
    if (a > 4 && a < ba) { ba = a; best = n; }
  }
  return best;
}

function edRender(p, el) {
  el.innerHTML = edInner(p);
  const S = edState(p), c = edFloor(p, S.floor, false);
  if (!c || !c.img) return;
  const h = p._hass;
  if (c.img.endsWith(".svg")) {
    svgText(h, c.img).then((txt) => {
      const g = el.querySelector(".gpe-src");
      if (!g) return;
      const src = cleanSvg(txt);
      if (!src) { S.msg = "SVG lässt sich nicht lesen."; return; }
      const vb = src.getAttribute("viewBox");
      const inner = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      inner.setAttribute("width", c.w); inner.setAttribute("height", c.h);
      inner.setAttribute("preserveAspectRatio", "none");
      if (vb) inner.setAttribute("viewBox", vb);
      else if (src.getAttribute("width") && src.getAttribute("height")) inner.setAttribute("viewBox", `0 0 ${parseFloat(src.getAttribute("width"))} ${parseFloat(src.getAttribute("height"))}`);
      for (const n of [...src.childNodes]) inner.appendChild(document.importNode(n, true));
      g.replaceChildren(inner);
      const key = `${S.floor}|${c.img}|${JSON.stringify(c.rooms)}`;
      if (S.tool === "door" && S.sugKey !== key) {
        S.sugKey = key; S.sug = detectDoors(el.querySelector(".gpe-svg"), c);
        if (S.sug.length) edRender(p, el);
      }
    }).catch(() => { const m = el.querySelector(".gpe-msg"); if (m) m.textContent = "Bild nicht gefunden – bitte neu hochladen."; });
  } else {
    imgURL(h, c.img).then((u) => { const im = el.querySelector(".gpimg"); if (im) im.setAttribute("href", u); })
      .catch(() => { const m = el.querySelector(".gpe-msg"); if (m) m.textContent = "Bild nicht gefunden – bitte neu hochladen."; });
  }
}

async function edUpload(p, el, file) {
  const S = edState(p);
  if (!file) return;
  if (file.size > 8 * 1024 * 1024) { p._toast("Bild zu groß (höchstens 8 MB)"); return; }
  const m = el.querySelector(".gpe-msg");
  if (m) m.textContent = "Lade hoch …";
  try {
    const r = await p._hass.fetchWithAuth(`${UPLOAD_URL}/${encodeURIComponent(S.floor)}`, { method: "POST", body: file, headers: { "Content-Type": file.type || "application/octet-stream" } });
    const res = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(res.message || `Fehler ${r.status}`);
    const c = edFloor(p, S.floor, true);
    // Vorhandene Flächen mitskalieren, damit sie relativ zum Bild bleiben
    const kx = res.w / c.w, ky = res.h / c.h;
    if (c.rooms.length && (kx !== 1 || ky !== 1)) c.rooms.forEach((rm) => { rm.pts = rm.pts.map(([x, y]) => [r1(x * kx), r1(y * ky)]); });
    if (kx !== 1 || ky !== 1) [...(c.items || []), ...(c.doors || [])].forEach((it) => { it.x = r1(it.x * kx); it.y = r1(it.y * ky); });
    if (kx !== 1 || ky !== 1) {
      (c.windows || []).forEach((w) => { w.x = r1(w.x * kx); w.y = r1(w.y * ky); });
      if (c.scale) for (const k of ["a", "b"]) c.scale[k] = [r1(c.scale[k][0] * kx), r1(c.scale[k][1] * ky)];
      S.ms = null;
    }
    if (c.walls && (kx !== 1 || ky !== 1)) c.walls = c.walls.map((v, i) => r1(v * (i % 2 ? ky : kx)));
    Object.assign(c, { img: res.name, w: res.w, h: res.h });
    S.msg = c.rooms.length ? "Bild hochgeladen. Prüfe, ob die Flächen noch passen." : "Bild hochgeladen. Jetzt die Räume markieren.";
    edDirty(p);
    edRender(p, el);
  } catch (err) {
    p._toast(`Hochladen fehlgeschlagen: ${err && err.message ? err.message : err}`);
    if (m) m.textContent = "";
  }
}

/** Editor verdrahten (einmal je Element; das Element entsteht bei jedem Neuaufbau der Einstellungen neu) */
function mountEditor(el, p) {
  if (el._gp) return;
  el._gp = true;
  // Stil des Editors neben das Element (entsteht mit den Einstellungen neu, der Stil mit ihm)
  el.insertAdjacentHTML("beforebegin", `<style>${ED_CSS}${MASSE_CSS}</style>`);
  edRender(p, el);
  const S = edState(p);
  const cur = () => edFloor(p, S.floor, false) || { img: "", w: GRID[0], h: GRID[1], look: "dim", rooms: [], items: [] };
  const svgPt = (e) => {
    const svg = el.querySelector(".gpe-svg"), q = new DOMPoint(e.clientX, e.clientY).matrixTransform(svg.getScreenCTM().inverse());
    return [q.x, q.y];
  };
  el.addEventListener("click", (e) => {
    const b = e.target.closest("[data-gpe]");
    if (!b || b.tagName === "SELECT" || b.tagName === "INPUT") return;
    e.preventDefault();
    const v = b.dataset.v;
    switch (b.dataset.gpe) {
      case "tool": S.tool = v; S.draft = []; S.msg = ""; S.ms = null; S.win = -1; break;
      case "area": S.area = v; S.dev = null; S.draft = []; S.msg = ""; if (v === EN_AREA) S.tool = "dev"; break;
      case "dev": S.dev = v; S.msg = ""; break;
      case "unplace": if (S.dev) setItem(p, S.floor, S.dev, null); break;
      case "door-all": { const c0 = cur(), add = openSug(S, c0).slice(0, Math.max(0, MAX_DOORS - (c0.doors || []).length)); const c = edFloor(p, S.floor, true); c.doors = [...(c.doors || []), ...add]; S.sug = []; S.msg = `${add.length} Türen übernommen.`; edDirty(p); break; }
      case "kind": S.doorKind = v; S.msg = ""; break;
      case "smap-del": setSmap(p, S.floor, ""); break;
      case "walls-auto": { const c = edFloor(p, S.floor, false); if (c) { delete c.walls; edDirty(p); } break; }
      case "ms-del": { const c = edFloor(p, S.floor, false); if (S.ms) S.ms = null; else if (c && c.scale) { delete c.scale; edDirty(p); } break; }
      case "win-new": S.winK = v; S.win = -1; S.msg = ""; break;
      case "win-all": { const c0 = cur(), s = edScale(p, edFloors(p).find((x) => x.id === S.floor), c0); if (s) addWins(p, edWinSug(p, edFloors(p).find((x) => x.id === S.floor), c0, s.ppm)); break; }
      case "win-no": S.winNo = new Set([...(S.winNo || []), ...(cur().items || []).map((it) => it.e)]); break;
      case "win-del": { const c = edFloor(p, S.floor, false); if (c && (c.windows || [])[S.win]) { if (c.windows[S.win].e) S.winNo = new Set([...(S.winNo || []), c.windows[S.win].e]); c.windows = c.windows.filter((_, i) => i !== S.win); S.win = -1; edDirty(p); } break; }
      case "door-no": S.sug = []; S.msg = "Vorschläge verworfen."; break;
      case "cancel": S.draft = []; break;
      case "finish": if (S.draft.length >= 3 && S.area) setRoom(p, S.floor, S.area, S.draft); break;
      case "del": { const c = edFloor(p, S.floor, false); if (c) { c.rooms = c.rooms.filter((r) => r.area !== S.area); edPrune(p, S.floor); edDirty(p); } break; }
      case "noimg": { const c = edFloor(p, S.floor, false); if (c) { c.img = ""; edPrune(p, S.floor); edDirty(p); } break; }
      default: return;
    }
    edRender(p, el);
  });
  el.addEventListener("change", (e) => {
    const t = e.target;
    switch (t.dataset.gpe) {
      case "floor": S.floor = t.value; S.area = null; S.dev = null; S.draft = []; S.msg = ""; S.sug = []; S.sugKey = ""; S.ms = null; S.win = -1; break;
      case "look": { const c = edFloor(p, S.floor, false); if (c) { c.look = t.value; edDirty(p); } break; }
      case "snap": S.snap = t.checked; return;
      case "smap-e": setSmap(p, S.floor, t.value); break;
      case "smap-s": case "smap-r": case "smap-o": if (smapInput(p, el, t)) edDirty(p); return;
      case "ms-m": case "ms-rh": case "win-b": case "win-h": case "win-u": if (masseInput(p, t)) masseDraw(p, el); return;
      case "win-k": { const c = edFloor(p, S.floor, false), w = c && (c.windows || [])[S.win]; if (w) { Object.assign(w, newWin(t.value, S.winLast)); winMove(p, c, w, w.x, w.y); edDirty(p); } break; }
      case "file": edUpload(p, el, t.files && t.files[0]); return;
      default: return;
    }
    edRender(p, el);
  });
  el.addEventListener("input", (e) => { const t = e.target; if (/^smap-[sro]$/.test(t.dataset.gpe || "")) smapInput(p, el, t); });
  // Zeichnen: Rechteck aufziehen, Vieleck antippen, Ecken ziehen, SVG-Fläche wählen, Saugerkarte verschieben
  let drag = null;
  el.addEventListener("pointerdown", (e) => {
    const dv = S.tool === "dev" && e.button <= 0 && e.target.closest(".gpe-dv");
    if (dv) {
      // platziertes Gerät (auch eines anderen Raums) wählen und ziehen
      if (dv.dataset.area !== S.area || dv.dataset.eid !== S.dev) { S.area = dv.dataset.area; S.dev = dv.dataset.eid; edRender(p, el); }
      const cv = el.querySelector(".gpe-cv"), d = el.querySelector(`.gpe-dv[data-eid="${CSS.escape(S.dev)}"]`);
      drag = { kind: "d", el: d };
      cv.setPointerCapture(e.pointerId); e.preventDefault();
      return;
    }
    const svg = e.target.closest(".gpe-svg");
    if (svg && e.button <= 0 && S.tool === "smap") {
      const sm = (cur().smap || null);
      if (sm) { const [x, y] = svgPt(e); drag = { kind: "m", x, y, cx: sm.cx, cy: sm.cy }; svg.setPointerCapture(e.pointerId); e.preventDefault(); }
      return;
    }
    if (svg && e.button <= 0 && S.tool === "scale") { const q = svgPt(e); if (cur().rooms.length || cur().img) { drag = { kind: "l", q, a: snapPt(p, cur(), ...q, null) }; svg.setPointerCapture(e.pointerId); } e.preventDefault(); return; }
    if (svg && e.button <= 0 && S.tool === "win") {
      const g = e.target.closest(".gpe-win"), c = cur(), f = edFloors(p).find((x) => x.id === S.floor), s = edScale(p, f, c);
      if (!g || !s) return;
      e.preventDefault();
      if (g.dataset.sug) { addWins(p, edWinSug(p, f, c, s.ppm).slice(Number(g.dataset.sug)).slice(0, 1)); drag = { kind: "f" }; edRender(p, el); return; }
      const i = Number(g.dataset.i);
      if (S.win !== i) { S.win = i; S.msg = ""; edRender(p, el); }
      drag = { kind: "f", w: c.windows[i], from: svgPt(e) };
      el.querySelector(".gpe-svg").setPointerCapture(e.pointerId);
      return;
    }
    if (svg && e.button <= 0 && S.tool === "walls") { drag = { kind: "w", a: snapPt(p, cur(), ...svgPt(e), null) }; svg.setPointerCapture(e.pointerId); e.preventDefault(); return; }
    if (!svg || e.button > 0 || !S.area) return;
    const c = cur(), [x, y] = svgPt(e);
    const hnd = e.target.closest(".gpe-h");
    if (hnd) { drag = { kind: "h", i: Number(hnd.dataset.i), el: hnd }; svg.setPointerCapture(e.pointerId); e.preventDefault(); return; }
    if (S.tool === "rect") { drag = { kind: "r", a: snapPt(p, c, x, y, S.area) }; svg.setPointerCapture(e.pointerId); e.preventDefault(); }
  });
  el.addEventListener("pointermove", (e) => {
    const svg = el.querySelector(".gpe-svg");
    if (drag && drag.kind === "d") {
      const c = cur(), q = snapPt(p, c, ...svgPt(e), null);
      drag.pt = q;
      if (drag.el) { drag.el.style.left = `${(q[0] / c.w) * 100}%`; drag.el.style.top = `${(q[1] / c.h) * 100}%`; }
      return;
    }
    if (drag && drag.kind === "m") {
      const c = cur(), sm = c.smap, [x, y] = svgPt(e);
      if (!sm) return;
      sm.cx = r1(Math.max(0, Math.min(c.w, drag.cx + x - drag.x))); sm.cy = r1(Math.max(0, Math.min(c.h, drag.cy + y - drag.y)));
      drag.moved = true;
      const im = el.querySelector(".gpe-sm");
      if (im) im.setAttribute("style", smapCss(sm, [0, 0, c.w, c.h]));
      return;
    }
    if (!svg || !e.target.closest(".gpe-svg")) return;
    const c = cur();
    if (drag && drag.kind === "f") {
      // erst ab einer kleinen Bewegung ziehen, damit ein Tipp nur wählt
      const q = svgPt(e);
      if (!drag.w || (!drag.moved && Math.hypot(q[0] - drag.from[0], q[1] - drag.from[1]) < planMax(c) / 150)) return;
      if (winMove(p, c, drag.w, ...q)) { drag.moved = true; masseDraw(p, el); }
      return;
    }
    if (drag && drag.kind === "l") {
      const b = snapPt(p, c, ...svgPt(e), null);
      if (Math.hypot(b[0] - drag.a[0], b[1] - drag.a[1]) >= planMax(c) / 50) { S.ms = { a: drag.a, b }; drag.moved = true; masseDraw(p, el); }
      return;
    }
    if (S.tool === "pick" && !drag) {
      const n = pickShape(p, svg, e), hv = svg.querySelector(".gpe-hover");
      if (hv) hv.innerHTML = n ? `<polygon class="gpe-pk" points="${ptsAttr(shapePts(n, svg, c))}"/>` : "";
      return;
    }
    if (!drag) return;
    const [x, y] = svgPt(e);
    if (drag.kind === "r" || drag.kind === "w") {
      const b = snapPt(p, c, x, y, drag.kind === "w" ? null : S.area), bx = svg.querySelector(".gpe-box");
      drag.b = b;
      bx.style.display = "";
      bx.setAttribute("x", Math.min(drag.a[0], b[0])); bx.setAttribute("y", Math.min(drag.a[1], b[1]));
      bx.setAttribute("width", Math.abs(b[0] - drag.a[0])); bx.setAttribute("height", Math.abs(b[1] - drag.a[1]));
    } else if (drag.kind === "h") {
      const r = c.rooms.find((q) => q.area === S.area);
      if (!r) return;
      r.pts[drag.i] = snapPt(p, c, x, y, S.area);
      drag.moved = true;
      drag.el.setAttribute("cx", r.pts[drag.i][0]); drag.el.setAttribute("cy", r.pts[drag.i][1]);
      const poly = svg.querySelector(`.gpe-r[data-area="${CSS.escape(S.area)}"]`);
      if (poly) poly.setAttribute("points", ptsAttr(r.pts));
    }
  });
  el.addEventListener("pointerup", (e) => {
    const svg = el.querySelector(".gpe-svg");
    if (!svg) return;
    const c = cur();
    if (drag) {
      const d = drag;
      drag = null;
      if (d.kind === "d") { if (d.pt) { setItem(p, S.floor, S.dev, d.pt); edRender(p, el); } return; }
      if (d.kind === "m") { if (d.moved) edDirty(p); return; }
      if (d.kind === "f") { if (d.moved) edDirty(p); return; }
      if (d.kind === "l") {
        if (!d.moved) { const w = wallLine(c, ...d.q); if (w) S.ms = w; S.msg = w ? "" : "Dort ist keine Wand. Wand antippen oder eine Linie ziehen."; } else S.msg = "";
        edRender(p, el);
        const m = el.querySelector("[data-gpe=ms-m]");
        if (m && S.ms) m.focus({ preventScroll: true });
        return;
      }
      if (d.kind === "r" && d.b) {
        const [x0, y0] = d.a, [x1, y1] = d.b;
        if (Math.abs(x1 - x0) > c.w / 200 && Math.abs(y1 - y0) > c.h / 200) {
          setRoom(p, S.floor, S.area, [[Math.min(x0, x1), Math.min(y0, y1)], [Math.max(x0, x1), Math.min(y0, y1)], [Math.max(x0, x1), Math.max(y0, y1)], [Math.min(x0, x1), Math.max(y0, y1)]]);
        }
        edRender(p, el);
      } else if (d.kind === "w" && d.b) {
        const [x0, y0] = d.a, [x1, y1] = d.b;
        if (Math.abs(x1 - x0) >= c.w / 50 && Math.abs(y1 - y0) >= c.h / 50) {
          const cf = edFloor(p, S.floor, true);
          cf.walls = [Math.min(x0, x1), Math.min(y0, y1), Math.max(x0, x1), Math.max(y0, y1)].map(r1);
          S.msg = ""; edDirty(p);
        }
        edRender(p, el);
      } else if (d.kind === "h" && d.moved) { edDirty(p); edRender(p, el); }
      return;
    }
    if (!e.target.closest(".gpe-svg")) return;
    if (S.tool === "win") {
      const s = edScale(p, edFloors(p).find((x) => x.id === S.floor), c);
      if (!s) return;
      const w = newWin(S.winK || "fenster", S.winLast), q = snapWin(innerRooms(p._model, c), ...svgPt(e), w.b, s.ppm, planMax(c) / 20);
      if (q) addWins(p, [{ x: q[0], y: q[1], ...w }]); else { S.win = -1; S.msg = "Fenster und Außentüren gehören auf eine Außenwand."; }
      edRender(p, el);
      return;
    }
    if (S.tool === "door") { toggleDoor(p, c, ...svgPt(e)); edRender(p, el); return; }
    if (!S.area) return;
    if (S.tool === "dev") {
      // Gerät an die angetippte Stelle setzen; Einrasten an Wänden (Kanten der Räume) bzw. Raster
      if (!S.dev) return;
      setItem(p, S.floor, S.dev, snapPt(p, c, ...svgPt(e), null));
      const devs = S.area === EN_AREA ? freeDevs(p._model, p._hass, p._draft) : devList(p._model.areas.get(S.area) || { lights: [], contacts: [], presence: [], groups: {} }, p._hass), cf = edFloor(p, S.floor, false);
      const next = devs.find((d) => !(cf.items || []).some((it) => it.e === d.e));
      if (next) S.dev = next.e;
      edRender(p, el);
    } else if (S.tool === "poly") {
      const q = snapPt(p, c, ...svgPt(e), S.area), f0 = S.draft[0];
      if (f0 && S.draft.length >= 3 && Math.hypot(q[0] - f0[0], q[1] - f0[1]) < Math.max(c.w, c.h) / 60) setRoom(p, S.floor, S.area, S.draft);
      else if (S.draft.length < MAX_PTS) S.draft = [...S.draft, q];
      edRender(p, el);
    } else if (S.tool === "pick") {
      const n = pickShape(p, svg, e);
      if (!n) { S.msg = "Dort ist keine Fläche im SVG."; edRender(p, el); return; }
      const pts = shapePts(n, svg, c);
      if (pts.length >= 3) setRoom(p, S.floor, S.area, pts); else S.msg = "Diese Form lässt sich nicht übernehmen.";
      edRender(p, el);
    }
  });
  el.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && S.draft.length) { S.draft = []; edRender(p, el); }
    if (e.key === "Enter" && S.draft.length >= 3 && S.area) { setRoom(p, S.floor, S.area, S.draft); edRender(p, el); }
  });
}

const ED_CSS = `
.gpe-top{flex-wrap:wrap;gap:8px}.gpe-top .lbl{flex:0 0 auto}
.gpe-up{cursor:pointer}
.gpe-grid{display:grid;grid-template-columns:200px 1fr;gap:14px;margin-top:10px}
.narrow .gpe-grid{grid-template-columns:1fr}
.gpe-rooms{display:flex;flex-direction:column;gap:4px;max-height:560px;overflow:auto}
.narrow .gpe-rooms{flex-direction:row;flex-wrap:wrap;max-height:none}
.gpe-rooms>small{color:var(--hv-dim);margin-bottom:2px;width:100%}
.gper{display:flex;align-items:center;gap:6px;border:1px solid var(--hv-line);background:var(--hv-surface);color:var(--hv-text);border-radius:10px;padding:6px 8px;font:inherit;font-size:13px;cursor:pointer;text-align:left}
.gper ha-icon{--mdc-icon-size:16px;color:var(--hv-dim)}.gper.ok ha-icon{color:var(--hv-ok)}
.gper.on{border-color:var(--hv-accent,#8fd0ff);background:var(--hv-surface-2)}
.gpe-tools{display:flex;flex-wrap:wrap;gap:6px;align-items:center}.gpe-tools .sp{flex:1}
/* eigene Zeile mit fester Höhe: Knöpfe zur Auswahl dürfen den Plan beim Ziehen nicht verschieben */
.gpe-acts{min-height:36px;margin-top:6px}.gpe-acts .gpe-snap{margin-left:0}
.gpe-snap{display:flex;align-items:center;gap:4px;font-size:13px;color:var(--hv-dim);margin-left:6px}
.gpe-msg{font-size:13px;color:var(--hv-dim);min-height:18px;margin:6px 0}
.gpe-cv{position:relative;width:100%;max-height:70vh;border-radius:12px;overflow:hidden;border:1px solid var(--hv-line);background:var(--hv-surface);touch-action:none}
.gpe-svg{position:absolute;inset:0;width:100%;height:100%;cursor:crosshair;user-select:none}
.gpe-bg{fill:transparent}.gpe-gl{stroke:rgba(127,127,127,.18);stroke-width:1;vector-effect:non-scaling-stroke;fill:none;pointer-events:none}
.gpe-src.look-dim{opacity:.6}.gpe-src.look-invert{filter:invert(1) hue-rotate(180deg)}.gpe-cv .look-walls{opacity:.8}.gpe-cv .gpwf{flood-color:var(--hv-text)}
.gpe-cv:not(.pick) .gpe-src *{pointer-events:none}.gpe-cv.pick .gpe-src *{pointer-events:all}
.gpe-r{fill:rgba(99,199,255,.16);stroke:rgba(99,199,255,.75);stroke-width:2;vector-effect:non-scaling-stroke;pointer-events:none}
.gpe-r.sel{fill:rgba(255,196,87,.22);stroke:#ffc457}
.gpe-t{fill:var(--hv-text);text-anchor:middle;dominant-baseline:middle;pointer-events:none;paint-order:stroke;stroke:rgba(0,0,0,.6);stroke-width:3px}
.gpe-h{fill:#ffc457;stroke:#000;stroke-width:1;vector-effect:non-scaling-stroke;cursor:move}
.gpe-d{fill:rgba(255,196,87,.12);stroke:#ffc457;stroke-width:2;stroke-dasharray:6 4;vector-effect:non-scaling-stroke;pointer-events:none}
.gpe-dp{fill:#ffc457;pointer-events:none}.gpe-dp.first{fill:#fff;stroke:#ffc457;stroke-width:2;vector-effect:non-scaling-stroke}
.gpe-box{fill:rgba(255,196,87,.15);stroke:#ffc457;stroke-width:2;vector-effect:non-scaling-stroke;pointer-events:none}
.gpe-pk{fill:rgba(255,196,87,.25);stroke:#ffc457;stroke-width:2;vector-effect:non-scaling-stroke;pointer-events:none}
.gpe-devs{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}.gpe-devs small{color:var(--hv-dim)}
.gpe-dc{display:inline-flex;align-items:center;gap:4px;border:1px solid var(--hv-line);background:var(--hv-surface);color:var(--hv-text);border-radius:999px;padding:3px 8px;font:inherit;font-size:12px;cursor:pointer}
.gpe-dc ha-icon{--mdc-icon-size:15px;color:var(--hv-dim)}.gpe-dc.ok ha-icon:last-child{color:var(--hv-ok)}
.gpe-dc.on{border-color:var(--hv-accent,#8fd0ff);background:var(--hv-surface-2)}
.gpe-dvs{position:absolute;inset:0;pointer-events:none}
.gpe-door{fill:#ffd166;stroke:rgba(0,0,0,.6);stroke-width:1.5;vector-effect:non-scaling-stroke;opacity:.55;pointer-events:none}.gpe-door.act{opacity:1}
.gpe-door.auto{fill:none;stroke:#ffd166;stroke-dasharray:3 3;opacity:.8}.gpe-stair{fill:#c792ea;stroke:rgba(0,0,0,.6);stroke-width:1.5;vector-effect:non-scaling-stroke;opacity:.55;pointer-events:none}.gpe-stair.act{opacity:1}
.gpe-kind{display:inline-flex;gap:4px}
.gpe-sm{position:absolute;pointer-events:none;transform-origin:50% 50%;height:auto;max-width:none;outline:1px dashed transparent}
.gpe-sm.act{outline-color:var(--hv-accent,#8fd0ff)}.gpe-cv.smap .gpe-svg{cursor:move}
.gpe-smb{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;margin-top:6px}
.gpe-rg{display:flex;align-items:center;gap:6px;font-size:13px;color:var(--hv-dim)}.gpe-rg input{width:140px}.gpe-rg b{min-width:52px;font-weight:500;color:var(--hv-text)}
.gpe-door.sug{fill:rgba(99,199,255,.35);stroke:var(--hv-cool);stroke-width:2;opacity:1}
.gpe-cv.door .gpe-svg{cursor:crosshair}.gpe-cv.walls .gpe-svg{cursor:crosshair}
.gpe-wall{fill:rgba(99,199,255,.08);stroke:var(--hv-cool,#63c7ff);stroke-width:3;vector-effect:non-scaling-stroke;pointer-events:none}.gpe-wall.auto{stroke-dasharray:8 6;fill:none}
.gpe-dv{position:absolute;transform:translate(-50%,-50%);display:inline-flex;padding:3px;border-radius:999px;background:rgba(0,0,0,.55);color:var(--hv-text);opacity:.7}
.gpe-dv ha-icon{--mdc-icon-size:16px}
.gpe-dv.act{pointer-events:auto;cursor:move;opacity:1}.gpe-dv.sel{box-shadow:0 0 0 2px #ffc457;color:#ffc457}
`;

export { edFloors, mountEditor };
