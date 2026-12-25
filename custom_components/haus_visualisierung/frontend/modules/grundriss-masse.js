/* Haus Visualisierung – Maße des Hauses im Grundriss-Editor (Grundlage für den Hausbaukasten): Maßstab über eine bekannte
 * Länge, Raumhöhe je Etage, Fenster und Außentüren mit Breite, Höhe und Brüstung auf den Außenwänden.
 * Hier stehen Rechnung und HTML; Zeiger und Eingaben verdrahtet grundriss-editor.js, das dieses Modul mitlädt.
 * Layout je Etage: scale {a, b, m} (Linie im Plan und ihre Länge in m), rh (Raumhöhe in m, fehlt = ROOM_H),
 * windows [{x, y, k, b, h, u, e?}] (Mitte auf der Wand; Art, Breite, Höhe, Brüstung in m; e = Fensterkontakt). */

import { esc, icon } from "./grundlagen.js";
import { GRID, inside, outdoorIds, r1, segDist, wallRect } from "./grundriss.js";

const ROOM_H = 2.5, MAX_WINS = 100;
/** Arten mit üblichen Maßen: Schlüssel, Name, Icon, Breite, Höhe, Brüstung (m) */
const WIN_KINDS = [["fenster", "Fenster", "mdi:window-closed-variant", 1.2, 1.4, 0.9], ["bodentief", "Terrassentür", "mdi:door-sliding", 2, 2.2, 0],
  ["haustuer", "Haustür", "mdi:door-closed", 1.1, 2.2, 0], ["tor", "Garagentor", "mdi:garage-variant", 2.5, 2.1, 0]];
const kindOf = (k) => WIN_KINDS.find((x) => x[0] === k) || WIN_KINDS[0];
/** Grenzen wie im Backend (grundriss.py) */
const LIMITS = { b: [0.3, 10], h: [0.3, 6], u: [0, 4], rh: [1.8, 6], m: [0.5, 100] };
const r2 = (v) => Math.round(v * 100) / 100;
const NF2 = new Intl.NumberFormat("de-DE", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
/** Eingabe in Metern auf die Grenzen gebracht, null bei leer/ungültig */
const meter = (k, s) => { const v = Number(String(s).replace(",", ".")); return String(s).trim() === "" || !Number.isFinite(v) ? null : r2(Math.max(LIMITS[k][0], Math.min(LIMITS[k][1], v))); };
const planMax = (c) => Math.max(c.w || GRID[0], c.h || GRID[1]);

/* ------------------------------------------------------------------------ */
/*  Rechnung                                                                 */
/* ------------------------------------------------------------------------ */
const ownScale = (c) => (c && c.scale ? Math.hypot(c.scale.b[0] - c.scale.a[0], c.scale.b[1] - c.scale.a[1]) / c.scale.m : 0);
/** Maßstab einer Etage {ppm: Planpunkte je Meter, from: Name der Etage, von der er stammt, oder ""}; ohne eigene Linie über die
 *  Außenmauern von der ersten Etage mit Maßstab übernommen (wie planViews: alle Etagen haben denselben Umriss). Sonst null. */
function floorScale(m, L, floors, f, c) {
  const own = ownScale(c);
  if (own > 0) return { ppm: own, from: "" };
  const R = wallRect(m, L, f, c), F = (L.grundriss || {}).floors || {};
  if (!R) return null;
  for (const x of floors) {
    const s = x.id !== f.id ? ownScale(F[x.id]) : 0, Q = s > 0 ? wallRect(m, L, x, F[x.id]) : null;
    if (Q) return { ppm: (s * ((R[2] - R[0]) / (Q[2] - Q[0]) + (R[3] - R[1]) / (Q[3] - Q[1]))) / 2, from: x.name };
  }
  return null;
}
/** Innenräume einer Etage (nur sie haben Außenwände) */
const innerRooms = (m, c) => { const out = outdoorIds(m); return c.rooms.filter((r) => !out.has(r.area)); };
/** Nächste Stelle auf einer Außenwand, höchstens maxD entfernt: {x, y, a, b, area, d} mit den Enden a, b der Raumkante, sonst null.
 *  Außenwand = nach außen folgt innerhalb der Prüftiefe `deep` (Dicke einer Innenwand) kein anderer Innenraum. */
function outerWall(rooms, x, y, maxD, deep) {
  let best = null;
  for (const r of rooms) r.pts.forEach((a, i) => {
    const b = r.pts[(i + 1) % r.pts.length], len = Math.hypot(b[0] - a[0], b[1] - a[1]), s = segDist(x, y, a, b);
    if (!len || s.d > maxD || (best && s.d >= best.d)) return;
    let n = [(b[1] - a[1]) / len, (a[0] - b[0]) / len];
    // Richtung nach außen an der Kantenmitte bestimmen, an den Ecken wäre sie nicht eindeutig
    const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2, eps = Math.min(len, deep) / 50;
    if (inside(r.pts, mx + n[0] * eps, my + n[1] * eps)) n = [-n[0], -n[1]];
    const inner = [0.1, 0.4, 0.7, 1].some((k) => rooms.some((q) => q !== r && inside(q.pts, s.x + n[0] * deep * k, s.y + n[1] * deep * k)));
    if (!inner) best = { x: s.x, y: s.y, a, b, area: r.area, d: s.d };
  });
  return best;
}
/** Prüftiefe hinter einer Wand in Planpunkten: 0,5 m */
const wallDepth = (ppm) => ppm * 0.5;
/** Fenster der Breite b (m) an die Außenwand nahe (x, y) legen: Mitte so verschoben, dass es auf die Wand passt. null = keine Wand. */
function snapWin(rooms, x, y, b, ppm, maxD) {
  const w = outerWall(rooms, x, y, maxD, wallDepth(ppm));
  if (!w) return null;
  const len = Math.hypot(w.b[0] - w.a[0], w.b[1] - w.a[1]), half = Math.min(len, b * ppm) / 2;
  const t = Math.max(half, Math.min(len - half, Math.hypot(w.x - w.a[0], w.y - w.a[1]))) / len;
  return [r1(w.a[0] + (w.b[0] - w.a[0]) * t), r1(w.a[1] + (w.b[1] - w.a[1]) * t)];
}
/** Enden eines Fensters auf seiner Wand [[x, y], [x, y]] und ob es breiter als die Wand ist; null, wenn dort keine Außenwand (mehr) ist */
function winLine(rooms, w, ppm, M) {
  const q = outerWall(rooms, w.x, w.y, M / 200, wallDepth(ppm));
  if (!q) return null;
  const len = Math.hypot(q.b[0] - q.a[0], q.b[1] - q.a[1]), ux = (q.b[0] - q.a[0]) / len, uy = (q.b[1] - q.a[1]) / len, d = (w.b * ppm) / 2;
  return { p: [[r1(w.x - ux * d), r1(w.y - uy * d)], [r1(w.x + ux * d), r1(w.y + uy * d)]], area: q.area, wide: w.b * ppm > len + 1 };
}
/** Vorschläge aus platzierten Fensterkontakten, die noch zu keinem Fenster gehören: contacts = [{e, x, y, dc, name}] */
function winSuggest(rooms, c, contacts, ppm, skip) {
  const used = new Set((c.windows || []).map((w) => w.e)), M = planMax(c), out = [];
  for (const q of contacts) {
    if (used.has(q.e) || skip.has(q.e)) continue;
    const k = /garage/.test(q.dc) ? "tor" : q.dc !== "door" ? "fenster" : /haust(ü|ue|u)r|eingang|front.?door/i.test(`${q.name} ${q.e}`) ? "haustuer" : "bodentief";
    const w = newWin(k), p = snapWin(rooms, q.x, q.y, w.b, ppm, M / 12);
    if (p) out.push({ x: p[0], y: p[1], ...w, e: q.e });
  }
  return out;
}
/** Maße eines neuen Fensters: zuletzt für diese Art eingegebene, sonst übliche */
const newWin = (k, last) => { const d = kindOf(k); return { k: d[0], b: d[3], h: d[4], u: d[5], ...((last || {})[d[0]] || {}) }; };
/** Wand unter einem Tipp als Messlinie: nächste Raumkante bzw. Seite der Außenmauern */
function wallLine(c, x, y) {
  const w = c.walls, box = w ? [[[w[0], w[1]], [w[2], w[1]], [w[2], w[3]], [w[0], w[3]]]] : [];
  let best = null;
  for (const pts of [...c.rooms.map((r) => r.pts), ...box]) pts.forEach((a, i) => {
    const b = pts[(i + 1) % pts.length], d = segDist(x, y, a, b).d;
    if (d <= planMax(c) / 25 && (!best || d < best.d)) best = { a: [...a], b: [...b], d };
  });
  return best && Math.hypot(best.b[0] - best.a[0], best.b[1] - best.a[1]) >= planMax(c) / 100 ? { a: best.a, b: best.b } : null;
}

/* ------------------------------------------------------------------------ */
/*  Darstellung                                                              */
/* ------------------------------------------------------------------------ */
/** Messlinie: im Werkzeug „Maße“ die gezogene bzw. gespeicherte Linie mit Länge */
function scaleSVG(c, line) {
  const s = line || c.scale;
  if (!s) return "";
  const [a, b] = [s.a, s.b], M = planMax(c), len = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = ((b[1] - a[1]) / len) * (M / 90), ny = ((a[0] - b[0]) / len) * (M / 90);
  const tick = (q) => `M${r1(q[0] - nx)} ${r1(q[1] - ny)}L${r1(q[0] + nx)} ${r1(q[1] + ny)}`;
  return `<path class="gpe-ml" d="M${a[0]} ${a[1]}L${b[0]} ${b[1]}${tick(a)}${tick(b)}"/>
    <text class="gpe-t" x="${r1((a[0] + b[0]) / 2)}" y="${r1((a[1] + b[1]) / 2)}" font-size="${M / 45}">${s.m ? `${NF2.format(s.m)} m` : "? m"}</text>`;
}
/** Fenster und Außentüren als Strich auf der Wand; ohne Wand (Raum geändert) bzw. ohne Maßstab als Punkt */
function winsSVG(rooms, c, ppm, act, sel, sug) {
  const M = planMax(c);
  const one = (w, attrs, cls, title) => {
    const l = ppm ? winLine(rooms, w, ppm, M) : null;
    if (!l) return `<g class="gpe-win${cls}${ppm ? " lost" : ""}" ${attrs}><title>${esc(ppm ? `${title}: liegt auf keiner Außenwand` : title)}</title><circle cx="${w.x}" cy="${w.y}" r="${M / 110}"/></g>`;
    const d = `M${l.p[0][0]} ${l.p[0][1]}L${l.p[1][0]} ${l.p[1][1]}`;
    return `<g class="gpe-win${cls}${l.wide ? " lost" : ""}" ${attrs}><title>${esc(l.wide ? `${title}: breiter als die Wand` : title)}</title><path class="hit" d="${d}"/><path d="${d}"/></g>`;
  };
  return sug.map((w, i) => one(w, `data-sug="${i}"`, " sug act", "Vorschlag, antippen übernimmt")).join("")
    + (c.windows || []).map((w, i) => one(w, `data-i="${i}"`, `${act ? " act" : ""}${w.k === "fenster" ? "" : " door"}${act && i === sel ? " sel" : ""}`, `${kindOf(w.k)[1]} ${NF2.format(w.b)} × ${NF2.format(w.h)} m`)).join("");
}
const num = (k, t, v, lim, ph = "") => `<label class="gpe-rg"><span>${t}</span><input class="inp" type="number" inputmode="decimal" data-gpe="${k}" min="${lim[0]}" max="${lim[1]}" step="0.01" value="${v ?? ""}" placeholder="${ph}">m</label>`;
/** Leiste des Werkzeugs „Maße“: Länge der Messlinie, Raumhöhe, darunter die Maße aller Etagen zur Kontrolle */
function scaleBar(c, line) {
  const s = line || c.scale;
  return `<div class="gpe-smb">${s ? num("ms-m", "Länge der Linie", s.m, LIMITS.m, "z. B. 10,8") : ""}${num("ms-rh", "Raumhöhe", c.rh, LIMITS.rh, NF2.format(ROOM_H))}
    ${s ? `<button class="pbtn sm danger" data-gpe="ms-del">${icon("mdi:delete-outline")}Linie entfernen</button>` : ""}</div>`;
}
/** Maße je gezeichneter Innen-Etage, damit ein Fehler beim Maßstab auffällt */
function sizesHTML(m, L, floors) {
  const F = (L.grundriss || {}).floors || {};
  return floors.filter((f) => !f.outdoor && F[f.id] && F[f.id].rooms.length).map((f) => {
    const c = F[f.id], s = floorScale(m, L, floors, f, c), R = wallRect(m, L, f, c), n = (c.windows || []).length;
    const size = s && R ? `${c.walls ? "außen" : "innen"} ${NF2.format((R[2] - R[0]) / s.ppm)} × ${NF2.format((R[3] - R[1]) / s.ppm)} m${s.from ? ` (Maßstab von ${s.from})` : ""}` : "noch ohne Maßstab";
    return `<div><b>${esc(f.name)}</b> ${esc(size)}, Raumhöhe ${NF2.format(c.rh || ROOM_H)} m, ${n === 1 ? "1 Fenster/Außentür" : `${n} Fenster/Außentüren`}</div>`;
  }).join("");
}
/** Leiste des Werkzeugs „Fenster“: Art für neue, Vorschläge */
function winBar(kind, sug) {
  return `<div class="gpe-smb"><span class="gpe-kind">${WIN_KINDS.map(([k, t, ic]) => `<button class="pbtn sm${k === kind ? " primary" : ""}" data-gpe="win-new" data-v="${k}" aria-pressed="${k === kind}">${icon(ic)}${t}</button>`).join("")}</span>
    ${sug.length ? `<button class="pbtn sm primary" data-gpe="win-all">${icon("mdi:check-all")}Vorschläge übernehmen (${sug.length})</button><button class="pbtn sm" data-gpe="win-no">${icon("mdi:close")}Verwerfen</button>` : ""}</div>`;
}
/** Maße des gewählten Fensters; stehen unter dem Plan, damit er beim Wählen und Ziehen nicht verrutscht */
function winFields(c, sel) {
  const w = (c.windows || [])[sel];
  return w ? `<div class="gpe-smb gpe-wf"><select class="inp" data-gpe="win-k" aria-label="Art">${WIN_KINDS.map(([k, t]) => `<option value="${k}" ${k === w.k ? "selected" : ""}>${t}</option>`).join("")}</select>
      ${num("win-b", "Breite", w.b, LIMITS.b)}${num("win-h", "Höhe", w.h, LIMITS.h)}${num("win-u", "Brüstung", w.u, LIMITS.u)}
      <button class="pbtn sm danger" data-gpe="win-del">${icon("mdi:delete-outline")}Entfernen</button></div>` : "";
}
const MASSE_CSS = `
.gpe-ml{fill:none;stroke:#ff8fd0;stroke-width:3;vector-effect:non-scaling-stroke;pointer-events:none}
.gpe-win path{fill:none;stroke:#63c7ff;stroke-width:6;vector-effect:non-scaling-stroke}.gpe-win circle{fill:#63c7ff}
.gpe-win.door path{stroke:#7ee0a1}.gpe-win.door circle{fill:#7ee0a1}
.gpe-win{opacity:.55;pointer-events:none}.gpe-win path.hit{stroke:transparent;stroke-width:22}
.gpe-win.act{opacity:1;pointer-events:all;cursor:move}.gpe-win.sug path:not(.hit){stroke-dasharray:5 4}.gpe-win.sug{cursor:pointer}
.gpe-win.lost path:not(.hit){stroke:var(--hv-alert)}.gpe-win.lost circle{fill:var(--hv-alert)}
.gpe-win.sel path:not(.hit){stroke:#ffc457;stroke-width:8}.gpe-win.sel circle{stroke:#ffc457;stroke-width:3;vector-effect:non-scaling-stroke}
.gpe-rg input.inp{width:86px}.gpe-wf{margin-top:10px}
.gpe-sizes{font-size:13px;color:var(--hv-dim);margin-top:6px}.gpe-sizes b{font-weight:500;color:var(--hv-text)}
`;

export { floorScale, innerRooms, LIMITS, MASSE_CSS, MAX_WINS, meter, newWin, outerWall, planMax, ROOM_H, scaleBar, scaleSVG, sizesHTML, snapWin, wallLine, winBar, winFields, winsSVG, WIN_KINDS, winSuggest, wallDepth };
