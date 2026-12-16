/* Haus Visualisierung – Grundriss in 3D: alle Etagen schräg übereinander, skizziertes Dach (Glas oder Bauplan) mit
 * PV-Modulen und dem Dachboden als Raum im Dach, Linien der Bewegungsspur zwischen den Etagen, Einpassen des Stapels in die Seite.
 * Eigenes Modul, damit das Panel es erst lädt, wenn die 3D-Ansicht gezeigt wird (grundriss.js: load3d). */

import { esc, NF1, powerW } from "./grundlagen.js";
import { svPanel, SV_PANEL } from "./solar.js";
import { defCss, useCss } from "./stile.js";
import { ATTIC, atticArea, azTxt, feat, gpCfg, kwTxt, outdoorIds, planHTML, planView, pvStrings, r1, ROOF_STYLES, ROOFS, shownRooms, timeHass } from "./grundriss.js";

/** Stapel aller Etagen (unten die tiefste, Außen-Etagen ganz unten), darüber das Dach, wenn RF */
function stackHTML(p, list, RF) {
  useCss(STIL);
  // unten die tiefste Etage, Außen-Etagen ganz unten; Tipp holt eine Etage als normalen Plan nach vorn
  const ar = (x) => { const v = planView(p, x.f, x.c); return v[2] / v[3]; };
  const lv = (x) => (x.f.outdoor ? -99 : x.f.level ?? 0);
  let st = [...list].sort((x, y) => lv(x) - lv(y));
  // Dachboden (nur mit Dach): liegt als Raum im Dach; eine Etage nur mit ihm entfällt, auf anderen Etagen wird er nicht gezeichnet
  const att = RF ? atticArea(p._model, p._layout) : null;
  if (att) {
    const rest = st.filter((x) => !x.c.rooms.every((r) => r.area === att.id));
    if (rest.length) st = rest.map((x) => ({ f: x.f, c: { ...x.c, rooms: x.c.rooms.filter((r) => r.area !== att.id) } }));
  }
  // skizziertes Dach als eigene Ebene über der obersten Innen-Etage, darin der Dachboden
  const top = st[st.length - 1], roof = RF && !top.f.outdoor ? roofHTML(p, top.f, top.c) : "";
  const attic = roof && att ? atticHTML(p, top, att) : "";
  const rl = roof ? `<div class="gp3l gp3r${attic ? " att" : ""}"${roof.includes("gppv") ? ' data-u="gproof"' : ""} style="--i:${st.length};--gpar:${ar(top)}">${attic}${roof}</div>` : "";
  // Maßstab und Versatz der letzten Messung übernehmen, damit der Stapel beim Neuaufbau nicht springt (fit3d)
  const F = p._gp3fit || { f: 1, dy: 0, h: 0 };
  return `<div class="gp3d" style="--n:${st.length + (roof ? 1 : 0)};--fit:${F.f};--dy:${F.dy}px${F.h ? `;height:${F.h}px` : ""}">${st.map((x, k) => `<div class="gp3l" data-act="gp-front" data-floor="${esc(x.f.id)}" style="--i:${k};--gpar:${ar(x)}" title="${esc(x.f.name)} öffnen">
    <span class="gp3n">${esc(x.f.name)}</span>${planHTML(p, x.f, x.c)}</div>`).join("")}${rl}</div>`;
}

/** Dachboden als Plan mit einem Raum in der Grundfläche des Dachs (gleicher Ausschnitt wie die oberste Etage, damit er
 *  deckungsgleich unter dem Dach liegt). Live-Werte wie auf den Etagen über updatePlan (Plan in p._gpAttic, Etage ATTIC). */
function atticHTML(p, top, a) {
  const R = roofBase(p, top.f, top.c);
  if (!R) return "";
  const [x0, y0, bw, bh] = R, c = top.c;
  p._gpAttic = { w: c.w, h: c.h, view: planView(p, top.f, top.c), rooms: [{ area: a.id, pts: [[x0, y0], [x0 + bw, y0], [x0 + bw, y0 + bh], [x0, y0 + bh]] }], items: [], doors: [] };
  return planHTML(p, { id: ATTIC, name: a.name, level: (top.f.level ?? 0) + 1 }, p._gpAttic);
}
/** Grundfläche des Dachs [x, y, Breite, Höhe]: Rechteck um die Innenräume der Etage (ohne Außenbereiche) */
function roofBase(p, f, c) {
  const m = p._model, out = outdoorIds(m);
  const pts = shownRooms(m, p._layout, f, c).filter((r) => !out.has(r.area)).flatMap((r) => r.pts);
  if (!pts.length) return null;
  const xs = pts.map((q) => q[0]), ys = pts.map((q) => q[1]), x0 = Math.min(...xs), y0 = Math.min(...ys), bw = Math.max(...xs) - x0, bh = Math.max(...ys) - y0;
  return bw > 0 && bh > 0 ? [x0, y0, bw, bh] : null;
}

/* ------------------------------------------------------------------------ */
/*  Skizziertes Dach (3D-Ansicht)                                            */
/* ------------------------------------------------------------------------ */
const pc = (v) => `${(v * 100).toFixed(2)}%`;
/** Dachflächen über einer Box, deren x-Achse der First ist; k = Breite/Tiefe. Je Fläche [CSS, Punkte 0–100, Art, First].
 *  Die Flächen sind an den Traufen angeschlagen und um ihre Kante hochgeklappt (+z = nach oben).
 *  Art: Traufseite der geneigten Fläche (b, t, l, r; bekommt Sparren), f = flache Dachfläche, "" = senkrechte Wand.
 *  First: Linie [x1, y1, x2, y2] der oberen Kante (Bauplan-Stil hebt sie hervor) oder null. */
function roofFaces(form, k) {
  const deg = (ROOFS.find((r) => r[0] === form) || ROOFS[0])[2], t = (deg * Math.PI) / 180, R = "0,0 100,0 100,100 0,100";
  const front = (h, pts, rf) => [`left:0;bottom:0;width:100%;height:${h}%;transform-origin:50% 100%;transform:rotateX(${-deg}deg)`, pts, "b", rf || null];
  const back = (h, pts, rf) => [`left:0;top:0;width:100%;height:${h}%;transform-origin:50% 0;transform:rotateX(${deg}deg)`, pts, "t", rf || null];
  const side = (w, a, right, pts, kind = "") => [`${right ? "right" : "left"}:0;top:0;width:${w}%;height:100%;transform-origin:${right ? 100 : 0}% 50%;transform:rotateY(${right ? a : -a}deg)`, pts, kind, null];
  if (form === "walm") {
    const s = 50 / Math.cos(t), hx = Math.min(50, 50 / k);
    return [front(s, `${hx},0 ${100 - hx},0 100,100 0,100`, hx < 50 ? [hx, 0, 100 - hx, 0] : null), back(s, `0,0 100,0 ${100 - hx},100 ${hx},100`),
      side(s / k, deg, false, "0,0 100,50 0,100", "l"), side(s / k, deg, true, "100,0 0,50 100,100", "r")];
  }
  if (form === "pult") {
    // hohe Seite hinten: Fläche von der vorderen Traufe nach hinten, Rückwand und zwei Dreiecke senkrecht
    const r = 100 * Math.tan(t);
    return [front(100 / Math.cos(t), R, [0, 0, 100, 0]), [`left:0;top:0;width:100%;height:${r}%;transform-origin:50% 0;transform:rotateX(90deg)`, R, "", null],
      side(r / k, 90, false, "0,0 100,0 0,100"), side(r / k, 90, true, "100,0 0,0 100,100")];
  }
  if (form === "flach") {
    // Dachfläche mit niedriger Attika ringsum
    const a = 4;
    return [["left:0;top:0;width:100%;height:100%", R, "f", null], [`left:0;bottom:0;width:100%;height:${a}%;transform-origin:50% 100%;transform:rotateX(-90deg)`, R, "", null],
      [`left:0;top:0;width:100%;height:${a}%;transform-origin:50% 0;transform:rotateX(90deg)`, R, "", null], side(a / k, 90, false, R), side(a / k, 90, true, R)];
  }
  // Satteldach: zwei Dachflächen, senkrechte Giebeldreiecke an den Enden
  const s = 50 / Math.cos(t), g = (50 * Math.tan(t)) / k;
  return [front(s, R, [0, 0, 100, 0]), back(s, R), side(g, 90, false, "0,0 100,50 0,100"), side(g, 90, true, "100,0 0,50 100,100")];
}
/** Sparren einer geneigten Fläche: Linien quer zur Traufe im Abstand von 1/12 der Firstlänge, auf das (konvexe) Vieleck beschnitten */
function roofRafters(pts, eave, k) {
  const P = pts.split(" ").map((q) => q.split(",").map(Number)), across = eave === "b" || eave === "t";
  const step = across ? 100 / 12 : (100 * k) / 12, out = [];
  for (let v = step; v < 100 - step / 3; v += step) {
    // Schnitt der Linie x = v (bzw. y = v) mit den Kanten
    const hit = [];
    P.forEach((a, i) => {
      const b = P[(i + 1) % P.length], [a0, a1] = across ? a : [a[1], a[0]], [b0, b1] = across ? b : [b[1], b[0]];
      if ((a0 - v) * (b0 - v) <= 0 && a0 !== b0) hit.push(a1 + ((v - a0) / (b0 - a0)) * (b1 - a1));
    });
    if (hit.length < 2) continue;
    const lo = Math.min(...hit), hi = Math.max(...hit);
    if (hi - lo < 1) continue;
    const r = (x) => +x.toFixed(2);
    out.push(across ? `M${r(v)} ${r(lo)}V${r(hi)}` : `M${r(lo)} ${r(v)}H${r(hi)}`);
  }
  return out.length ? `<path class="gp3sp" d="${out.join("")}"/>` : "";
}
/** Dachflächen, auf denen Module liegen können: je Fläche (Index wie roofFaces) Normale in der Innenbox (x = First),
 *  Traufseite (b unten, t oben, l links, r rechts) und Größe als Anteil der Innenbox (Breite, Höhe) */
function roofPvFaces(form, k) {
  const deg = (ROOFS.find((r) => r[0] === form) || ROOFS[0])[2], t = (deg * Math.PI) / 180;
  if (form === "flach") return [{ f: 0, n: [0, 0], eave: "b", w: 1, h: 1 }];
  if (form === "pult") return [{ f: 0, n: [0, 1], eave: "b", w: 1, h: 1 / Math.cos(t) }];
  const s = 0.5 / Math.cos(t), out = [{ f: 0, n: [0, 1], eave: "b", w: 1, h: s }, { f: 1, n: [0, -1], eave: "t", w: 1, h: s }];
  if (form === "walm") out.push({ f: 2, n: [-1, 0], eave: "l", w: s / k, h: 1 }, { f: 3, n: [1, 0], eave: "r", w: s / k, h: 1 });
  return out;
}

/** Dach über dem Rechteck, das die Innenräume der Etage umschließt; First entlang der längeren Seite
 *  (Satteldach/Pultdach mit „First drehen“ entlang der kürzeren) */
function roofHTML(p, f, c) {
  const L = p._layout, G = gpCfg(L), B = roofBase(p, f, c);
  if (!B) return "";
  const [vx, vy, W, H] = planView(p, f, c), [x0, y0, bw, bh] = B;
  const form = ROOFS.some((r) => r[0] === G.dach_form) ? G.dach_form : "sattel";
  const along = form === "walm" ? bw >= bh : (bw >= bh) !== !!G.dach_dreh;
  // Innenbox: x-Achse = First; quer gedreht um 90° um die Mitte
  const inner = along ? "left:0;top:0;width:100%;height:100%"
    : `left:${pc((1 - bh / bw) / 2)};top:${pc((1 - bw / bh) / 2)};width:${pc(bh / bw)};height:${pc(bw / bh)};transform:rotateZ(90deg)`;
  const k = along ? bw / bh : bh / bw, RF = roofFaces(form, k);
  const pv = feat(L, "pv_dach") ? pvRoof(p, RF, roofPvFaces(form, k), k, along) : new Map();
  const stil = ROOF_STYLES.some((r) => r[0] === G.dach_stil) ? G.dach_stil : ROOF_STYLES[0][0];
  const faces = RF.map(([css, pp, kind, rf], i) => {
    const x = pv.get(i) || ["", ""], sp = kind && kind !== "f" ? roofRafters(pp, kind, k) : "";
    const ridge = rf ? `<line class="gp3fi" x1="${rf[0]}" y1="${rf[1]}" x2="${rf[2]}" y2="${rf[3]}"/>` : "";
    return `<div class="gp3f ${kind ? "d" : "w"}"${kind ? ` data-e="${kind}"` : ""} style="${css}"><svg viewBox="0 0 100 100" preserveAspectRatio="none"><polygon points="${pp}"/>${sp}${ridge}${x[0]}</svg>${x[1]}</div>`;
  }).join("");
  return `<div class="gp3rb" data-form="${form}" data-stil="${stil}" style="left:${pc((x0 - vx) / W)};top:${pc((y0 - vy) / H)};width:${pc(bw / W)};height:${pc(bh / H)}"><div class="gp3ri" style="${inner}">${faces}</div></div>`;
}

const MOD_WP = 430;        // Wp je Modul: Anzahl der gezeichneten Module = kWp / 0,43
const PV_REF_KWP = 10;     // Bezug für die Helligkeit ohne bekannte kWp
const PV_ON = 20;          // ab 20 W leuchten die Module
/** Module eines Strings je Fläche in Reihen von der Traufe aus, jede Reihe mittig. Gibt [Reihen-Rechtecke in Flächen-%] je String zurück.
 *  fw, fh = Größe der Fläche in Einheiten der Innenbox-Höhe, L0 = längere Hausseite in denselben Einheiten. */
function pvModules(pts, eave, fw, fh, list, L0) {
  const vert = eave === "l" || eave === "r", U = vert ? fh : fw;
  const toC = ([x, y]) => (eave === "b" ? [(x / 100) * fw, ((100 - y) / 100) * fh] : eave === "t" ? [(x / 100) * fw, (y / 100) * fh]
    : eave === "l" ? [(y / 100) * fh, (x / 100) * fw] : [(y / 100) * fh, ((100 - x) / 100) * fw]);
  const fromC = (u, v) => (eave === "b" ? [(u / fw) * 100, 100 - (v / fh) * 100] : eave === "t" ? [(u / fw) * 100, (v / fh) * 100]
    : eave === "l" ? [(v / fw) * 100, (u / fh) * 100] : [100 - (v / fw) * 100, (u / fh) * 100]);
  const cp = pts.split(" ").map((q) => toC(q.split(",").map(Number))), vmax = Math.max(...cp.map((q) => q[1]));
  // Breite der Fläche auf Höhe v (konvexes Vieleck)
  const iv = (v) => {
    const xs = [];
    cp.forEach((a, j) => { const b = cp[(j + 1) % cp.length]; if ((a[1] - v) * (b[1] - v) <= 0 && a[1] !== b[1]) xs.push(a[0] + ((v - a[1]) / (b[1] - a[1])) * (b[0] - a[0])); });
    return xs.length ? [Math.min(...xs), Math.max(...xs)] : [0, U];
  };
  const mw = L0 / 11, mh = L0 / 7, gap = mw * 0.08, mar = L0 * 0.02, res = new Map(list.map((x) => [x.i, []]));
  let si = 0, left = list.length ? list[0].n : 0;
  for (let v = mar; si < list.length && v + mh <= vmax - mar; v += mh + gap) {
    const [a1, b1] = iv(v), [a2, b2] = iv(v + mh), lo = Math.max(a1, a2) + mar, hi = Math.min(b1, b2) - mar;
    const fit = Math.floor((hi - lo + gap) / (mw + gap));
    if (fit <= 0) continue;
    const total = list.slice(si).reduce((s0, x, j) => s0 + (j ? x.n : left), 0), cnt = Math.min(fit, total);
    let u = lo + (hi - lo - (cnt * mw + (cnt - 1) * gap)) / 2;
    for (let c0 = 0; c0 < cnt && si < list.length;) {
      const take = Math.min(left, cnt - c0), [x0, y0] = fromC(u, v), [x1, y1] = fromC(u + take * mw + (take - 1) * gap, v + mh);
      res.get(list[si].i).push({ x: Math.min(x0, x1), y: Math.min(y0, y1), w: Math.abs(x1 - x0), h: Math.abs(y1 - y0), n: take, vert });
      u += take * (mw + gap); c0 += take; left -= take;
      if (left <= 0) { si++; left = si < list.length ? list[si].n : 0; }
    }
  }
  return res;
}
/** Modulfelder auf dem Dach: Map Flächen-Index → [SVG im Flächenbild, HTML-Beschriftungen] */
function pvRoof(p, RF, PF, k, along) {
  const h = p._hass, m = p._model, G = gpCfg(p._layout), strs = pvStrings(h, m, p._layout), res = new Map();
  if (!strs.length) return res;
  // Normale in Planrichtung (quer gedrehte Innenbox: x → y), Himmelsrichtung des Strings als Planrichtung (Norden laut Einstellung)
  const nrm = (n) => (along ? n : [-n[1], n[0]]), N = Number(G.nord) || 0;
  const dir = (az) => { const t = ((N + 180 + az) * Math.PI) / 180; return [Math.sin(t), -Math.cos(t)]; };
  const by = new Map();
  for (const st of strs) {
    const d = dir(st.az);
    let best = PF[0], bs = -Infinity;
    for (const f of PF) { const n = nrm(f.n), sc = n[0] * d[0] + n[1] * d[1]; if (sc > bs + 1e-6) { bs = sc; best = f; } }
    if (!by.has(best.f)) by.set(best.f, []);
    by.get(best.f).push({ i: st.i, n: st.kwp > 0 ? Math.max(1, Math.round((st.kwp * 1000) / MOD_WP)) : 999 });
  }
  const act = svPanel(h) ? `data-act="link" data-path="/${SV_PANEL}"` : `data-act="more" data-eid="${esc(strs[0].e)}"`;
  for (const f of PF) {
    const list = by.get(f.f);
    if (!list) continue;
    const mods = pvModules(RF[f.f][1], f.eave, f.w * k, f.h, list, Math.max(k, 1));
    let svg = "", lab = "";
    for (const { i } of list) {
      const rows = mods.get(i) || [];
      if (!rows.length) continue;
      // je Reihe ein Rechteck mit Trennlinien zwischen den Modulen (quer zur Traufe)
      const body = rows.map((r) => {
        const lines = [];
        for (let j = 1; j < r.n; j++) lines.push(r.vert ? `M${r1(r.x)} ${r1(r.y + (r.h * j) / r.n)}h${r1(r.w)}` : `M${r1(r.x + (r.w * j) / r.n)} ${r1(r.y)}v${r1(r.h)}`);
        return `<rect x="${r1(r.x)}" y="${r1(r.y)}" width="${r1(r.w)}" height="${r1(r.h)}"/>${lines.length ? `<path d="${lines.join("")}"/>` : ""}`;
      }).join("");
      svg += `<g class="gppv" data-s="${i}" data-n="${rows.reduce((s0, r) => s0 + r.n, 0)}" ${act}><title></title>${body}</g>`;
      const xs = rows.flatMap((r) => [r.x, r.x + r.w]), ys = rows.flatMap((r) => [r.y, r.y + r.h]);
      lab += `<b class="gppvl" data-s="${i}" style="left:${r1((Math.min(...xs) + Math.max(...xs)) / 2)}%;top:${r1((Math.min(...ys) + Math.max(...ys)) / 2)}%"></b>`;
    }
    res.set(f.f, [svg, lab]);
  }
  return res;
}
/** Leistung und Leuchten der Modulfelder (live und in der Zeitreise) */
function updatePvRoof(el, c) {
  const live = c._hass, h = timeHass(c), m = c._model, E = m.energy || {}, strs = pvStrings(live, m, c._layout);
  const tot = E.pv ? powerW(h.states[E.pv]) : null, sum = strs.reduce((s0, x) => s0 + x.kwp, 0);
  for (const st of strs) {
    let w = st.e ? powerW(h.states[st.e]) : null;
    if (w === null && !st.e && tot !== null) w = sum > 0 ? (tot * st.kwp) / sum : tot;
    const on = w !== null && w >= PV_ON, lvl = on ? Math.min(1, w / (1000 * (st.kwp || PV_REF_KWP))) : 0;
    const txt = w === null ? "" : on ? kwTxt(w) : "";
    const tip = `${st.name}${st.kwp ? ` (${NF1.format(st.kwp)} kWp, ${azTxt(st.az)})` : ""}: ${w === null ? "–" : kwTxt(Math.max(0, w))}`;
    el.querySelectorAll(`.gppv[data-s="${st.i}"]`).forEach((g) => {
      g.classList.toggle("on", on);
      const o = on ? String(r1(0.3 + 0.7 * lvl)) : "";
      if (g._o !== o) { g._o = o; g.style.setProperty("--pvl", o || "0"); }
      const t = g.querySelector("title");
      if (t && t.textContent !== tip) t.textContent = tip;
    });
    el.querySelectorAll(`.gppvl[data-s="${st.i}"]`).forEach((b) => { if (b.textContent !== txt) b.textContent = txt; });
  }
}

/**
 * 3D-Ansicht: Rahmen bis zum unteren Rand der Seite strecken und den Stapel (Etagen, Dach, Beschriftungen) so
 * verkleinern und verschieben, dass er vollständig hineinpasst (nie vergrößern). Gemessen wird nach dem Aufbau
 * und bei jeder Größenänderung; Maßstab und Versatz merkt sich das Panel für den nächsten Aufbau.
 */
function fit3d(d3, p) {
  if (d3._ft) return;
  d3._ft = requestAnimationFrame(() => {
    d3._ft = 0;
    if (!d3.isConnected) return;
    const main = d3.closest("main");
    if (!d3._ro) {
      d3._ro = new ResizeObserver(() => fit3d(d3, p)); d3._ro.observe(d3); if (main) d3._ro.observe(main);
      // die Perspektive verzerrt etwas: nach dem Übergang nachmessen, bis es passt
      d3.addEventListener("transitionend", (ev) => { if (ev.propertyName === "transform" && ev.target.classList.contains("gp3l") && !ev.target.matches(":hover")) fit3d(d3, p); });
    }
    if (main) {
      const mr = main.getBoundingClientRect(), top = d3.getBoundingClientRect().top - mr.top + main.scrollTop;
      const h = Math.max(420, Math.floor(main.clientHeight - top - (parseFloat(getComputedStyle(main).paddingBottom) || 0)));
      if (Math.abs(h - d3.offsetHeight) > 1) d3.style.height = `${h}px`;
    }
    const box = d3.getBoundingClientRect();
    if (!box.height || !box.width) return;
    const st = d3.style, f0 = parseFloat(st.getPropertyValue("--fit")) || 1, y0 = parseFloat(st.getPropertyValue("--dy")) || 0;
    const cx = box.left + box.width / 2, cy = box.top + box.height / 2;
    let t = Infinity, b = -Infinity, l = Infinity, r = -Infinity;
    for (const e of d3.querySelectorAll(".gp3l .gpbox, .gp3n, .gp3f")) {
      const q = e.getBoundingClientRect();
      if (!q.width && !q.height) continue;
      t = Math.min(t, q.top); b = Math.max(b, q.bottom); l = Math.min(l, q.left); r = Math.max(r, q.right);
    }
    if (!(b > t)) return;
    // auf Maßstab 1 ohne Versatz zurückrechnen (jede Ebene skaliert um die Mitte des Rahmens)
    const un = (v, c, d) => (v - c - d) / f0 + c;
    t = un(t, cy, y0); b = un(b, cy, y0); l = un(l, cx, 0); r = un(r, cx, 0);
    const pad = 24; // Luft für das Anheben beim Darüberfahren und den Schatten
    const f = Math.min(1, (box.height - 2 * pad) / (b - t), (box.width - 2 * pad) / (r - l));
    const dy = Math.round(-f * ((t + b) / 2 - cy));
    const F = { f: Math.round(f * 1000) / 1000, dy, h: d3.offsetHeight };
    p._gp3fit = F;
    if (Math.abs(F.f - f0) < 0.005 && Math.abs(dy - y0) < 2) return;
    st.setProperty("--fit", String(F.f)); st.setProperty("--dy", `${dy}px`);
  });
}
/** 3D-Ansicht: senkrechte, gestrichelte Linien zwischen den Marken eines Etagenwechsels (gleiches data-ch auf zwei Etagen) */
function link3d(d3) {
  if (d3._lk) return;
  d3._lk = requestAnimationFrame(() => {
    d3._lk = 0;
    if (!d3.isConnected) return;
    if (!d3._lkOn) { d3._lkOn = true; d3.addEventListener("transitionend", (ev) => { if (ev.propertyName === "transform" && ev.target.classList.contains("gp3l")) link3d(d3); }); }
    let ov = d3.querySelector(":scope > .gp3v");
    if (!ov) { ov = document.createElementNS("http://www.w3.org/2000/svg", "svg"); ov.setAttribute("class", "gp3v"); d3.appendChild(ov); }
    const box = d3.getBoundingClientRect(), by = new Map();
    for (const c0 of d3.querySelectorAll(".gp3l .gptrail [data-ch]")) {
      const b = c0.getBoundingClientRect(), l = c0.closest(".gp3l");
      const list = by.get(c0.dataset.ch) || [];
      list.push({ x: b.left + b.width / 2 - box.left, y: b.top + b.height / 2 - box.top, l });
      by.set(c0.dataset.ch, list);
    }
    let out = "";
    for (const [, v] of by) if (v.length === 2 && v[0].l !== v[1].l) out += `<line x1="${r1(v[0].x)}" y1="${r1(v[0].y)}" x2="${r1(v[1].x)}" y2="${r1(v[1].y)}"/>`;
    const vb = `0 0 ${r1(box.width)} ${r1(box.height)}`;
    if (ov.getAttribute("viewBox") !== vb) ov.setAttribute("viewBox", vb);
    if (ov._h !== out) { ov._h = out; ov.innerHTML = out; }
  });
}

const STIL = defCss("grundriss-3d", `
.gp3v{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:99}.gp3v line{stroke:var(--hv-cool);stroke-width:2.5;stroke-dasharray:4 6;stroke-linecap:round}
.gp3d{position:relative;flex:1 1 auto;width:100%;display:grid;grid-template:100% / 100%;place-items:center;height:calc(100vh - 120px);min-height:420px;perspective:2400px;overflow:hidden;--gap:calc(min(62vh,560px) / var(--n))}
.gp3l{grid-area:1/1;position:relative;z-index:var(--i);width:min(50%,calc((100vh - 320px) * var(--gpar)));cursor:pointer;
  transform:translateY(var(--dy,0px)) scale3d(var(--fit,1),var(--fit,1),var(--fit,1)) translateY(calc(((var(--n) - 1) / 2 - var(--i)) * var(--gap))) rotateX(55deg) rotateZ(-30deg);transition:transform .35s}
.gp3l:hover{transform:translateY(var(--dy,0px)) scale3d(var(--fit,1),var(--fit,1),var(--fit,1)) translateY(calc(((var(--n) - 1) / 2 - var(--i)) * var(--gap) - 14px)) rotateX(55deg) rotateZ(-30deg)}
.gp3l{transform-style:preserve-3d}
.gp3r{pointer-events:none;aspect-ratio:var(--gpar)}
.gp3r .gpwrap{position:absolute;inset:0}.gp3r .gpbox{height:100%;background:none;border:0;box-shadow:none}
.gp3r .gpbox .gpr,.gp3r .gpbox .gpl{pointer-events:auto}
.gp3rb,.gp3ri{position:absolute;transform-style:preserve-3d}
.gp3f{position:absolute}.gp3f svg{display:block;width:100%;height:100%;overflow:visible}
.gp3f polygon{stroke-linejoin:round;vector-effect:non-scaling-stroke}.gp3sp,.gp3fi{fill:none;vector-effect:non-scaling-stroke}
[data-stil=glas] .gp3f polygon{fill:rgba(110,190,255,.1);stroke:rgba(120,220,255,.95);stroke-width:1.6;filter:drop-shadow(0 0 3px rgba(80,200,255,.85))}
[data-stil=glas] .gp3f.d polygon{fill:rgba(130,205,255,.2)}[data-stil=glas] .gp3f[data-e=t] polygon{fill:rgba(110,190,255,.12)}
[data-stil=glas] .gp3sp{stroke:rgba(140,220,255,.28);stroke-width:1}[data-stil=glas] .gp3fi{stroke:rgba(150,230,255,.95);stroke-width:2}
[data-stil=plan] .gp3f polygon{fill:rgba(205,218,238,.05);stroke:rgba(240,244,252,.9);stroke-width:1.4}[data-stil=plan] .gp3f.w polygon{fill:rgba(205,218,238,.03)}
[data-stil=plan] .gp3sp{stroke:rgba(240,244,252,.35);stroke-width:1}[data-stil=plan] .gp3fi{stroke:#fff;stroke-width:2.6}
.gp3r:hover{transform:translateY(var(--dy,0px)) scale3d(var(--fit,1),var(--fit,1),var(--fit,1)) translateY(calc(((var(--n) - 1) / 2 - var(--i)) * var(--gap))) rotateX(55deg) rotateZ(-30deg)}
.gppv{pointer-events:auto;cursor:pointer;--pvl:0}
.gppv rect{fill:#1d2f55;stroke:#7d93bd;stroke-width:1;vector-effect:non-scaling-stroke;transition:fill .4s}.gppv path{fill:none;stroke:#7d93bd;stroke-width:.8;vector-effect:non-scaling-stroke}
.gppv.on rect{fill:color-mix(in srgb,#ffd166 calc(var(--pvl) * 100%),#1d2f55);stroke:#ffe9a8}.gppv.on path{stroke:rgba(90,70,20,.55)}
.gppv.on{filter:drop-shadow(0 0 calc(var(--pvl) * 8px) rgba(255,209,102,.7))}
.gppvl{position:absolute;transform:translate(-50%,-50%);font-size:12px;font-weight:700;color:#fff;background:rgba(0,0,0,.55);padding:1px 6px;border-radius:8px;white-space:nowrap;pointer-events:none}.gppvl:empty{display:none}
.gp3l .gpbox{width:100%;box-shadow:0 30px 60px rgba(0,0,0,.45)}
.gp3l .gpwrap,.gp3l .gpwrap *{pointer-events:none}
.gp3l .gpoff{display:none}
.gp3n{position:absolute;left:0;top:-1.6em;font-size:15px;font-weight:600;color:var(--hv-text);text-shadow:0 1px 3px rgba(0,0,0,.7)}
`);

export { fit3d, link3d, stackHTML, updatePvRoof };
