/* Haus Visualisierung – Hausbaukasten, Rechnung für die Etagen von innen: aus Grundriss (Räume, Türen, Treppen, Fenster, Maßstab) und
 * Layout `hausbau.innen` die aufgeschnittene Etage: Wände als Flächen, Öffnungen, Treppen, Böden und Möbel je Raum.
 * Reine Rechnung ohne 3D-Bibliothek und ohne DOM; gezeichnet wird in hausbau-etage.js, bedient in hausbau-editor.js.
 * Maße in Metern, Ursprung = Mitte der Außenmauern wie beim Haus von außen, x nach rechts, z nach unten im Plan, Fußboden = y 0. */

import { inside, labelPoint } from "./grundriss.js";
import { outerWall, ROOM_H, wallDepth } from "./grundriss-masse.js";
import { abstand, box, DECKE, ecken, flaeche2, grundflaeche, versetze } from "./hausbau-form.js";

const { abs, atan2, ceil, cos, hypot, max, min, PI, round, sin } = Math;
const SCHNITT = 1.25;               // Höhe, in der die Etage aufgeschnitten ist
const INNENWAND = 0.12, AUSSENWAND = 0.3;   // mindestens so dick, wenn im Plan Raum an Raum bzw. bis zur Außenkante gezeichnet ist
const TUER_B = 0.9, TREPPEN = { gerade: ["Gerade", 1, 3.4], u: ["Zweiläufig mit Podest", 2.1, 2.6], wendel: ["Wendeltreppe", 1.8, 1.8] };

/* ------------------------------------------------------------------------ */
/*  Raumarten, Böden, Möbel                                                  */
/* ------------------------------------------------------------------------ */
const BOEDEN = [["eiche", "Eiche"], ["nuss", "Dunkles Holz"], ["fliese", "Helle Fliesen"], ["stein", "Steinfliesen"], ["teppich", "Teppichboden"], ["beton", "Beton"]];
/** Raumarten: Schlüssel, Name, üblicher Boden, Erkennung am Namen (die erste passende zählt) */
const ARTEN = [
  ["garage", "Garage", "beton", /garage|carport/i],
  ["wc", "Gäste-WC", "fliese", /\bwc\b|gäste-?wc|toilette|klo\b/i],
  ["bad", "Bad", "fliese", /bad\b|badezimmer|dusch|bath/i],
  ["kueche", "Küche", "stein", /küche|kueche|kitchen|koch/i],
  ["essen", "Esszimmer", "eiche", /ess(zimmer|platz|bereich)|\bessen\b|dining/i],
  ["kind", "Kinderzimmer", "eiche", /kind|baby|jugend/i],
  ["schlafen", "Schlafzimmer", "eiche", /schlaf|eltern|bedroom/i],
  ["gast", "Gästezimmer", "eiche", /gast|gäste/i],
  ["buero", "Arbeitszimmer", "eiche", /büro|buero|arbeit|office|studio/i],
  ["technik", "Technikraum", "beton", /technik|heiz|haustechnik|server/i],
  ["hwr", "Hauswirtschaftsraum", "fliese", /hwr|hauswirtschaft|wasch|trocken/i],
  ["lager", "Abstell-, Lagerraum", "beton", /abstell|lager|keller|speise|vorrat|dachboden|spitzboden|werkstatt|hobby/i],
  ["flur", "Flur, Treppenhaus", "stein", /flur|diele|gang\b|treppe|eingang|windfang|galerie|foyer|hall/i],
  ["wohnen", "Wohnzimmer", "eiche", /wohn|living|stube|lounge|kamin/i],
  ["leer", "Ohne Möbel", "eiche", null],
];
const artVon = (name) => (ARTEN.find((a) => a[3] && a[3].test(name)) || ["leer"])[0];
const artOf = (k) => ARTEN.find((a) => a[0] === k) || ARTEN[ARTEN.length - 1];
/** Möbel: Name, übliche Breite, Tiefe, Höhe, freier Platz davor. Maße wie in hausbau.py; Breite entlang der Wand, vorn = Raumseite. */
const MOEBEL = {
  sofa: ["Sofa", 2.2, 0.95, 0.8, 0.5], sessel: ["Sessel", 0.85, 0.85, 0.8, 0.3], couchtisch: ["Couchtisch", 1, 0.6, 0.4, 0], tv: ["Fernseher", 1.7, 0.42, 1.2, 0.5],
  esstisch: ["Esstisch mit Stühlen", 1.8, 2.1, 0.8, 0], kueche: ["Küchenzeile", 3, 0.62, 0.9, 0.8], insel: ["Kochinsel", 1.6, 0.95, 0.9, 0],
  doppelbett: ["Doppelbett", 2.6, 2.1, 0.6, 0.4], einzelbett: ["Einzelbett", 1, 2.05, 0.6, 0.2], schrank: ["Schrank", 2, 0.6, 2.1, 0.5], kommode: ["Kommode", 1.1, 0.45, 0.85, 0.5],
  schreibtisch: ["Schreibtisch mit Stuhl", 1.5, 1.35, 0.75, 0], regal: ["Regal", 1.2, 0.35, 1.9, 0.5], garderobe: ["Garderobe", 1.2, 0.38, 1.8, 0.5],
  wc: ["WC", 0.4, 0.65, 0.45, 0.45], waschtisch: ["Waschtisch", 0.9, 0.48, 0.9, 0.5], dusche: ["Dusche", 0.9, 0.9, 1.9, 0.3], wanne: ["Badewanne", 1.75, 0.78, 0.6, 0.3],
  waschmaschine: ["Waschmaschine", 0.62, 0.62, 0.85, 0.5], kessel: ["Heizung, Speicher", 0.7, 0.7, 1.8, 0.5], werkbank: ["Werkbank", 1.8, 0.65, 0.9, 0.6],
  teppich: ["Teppich", 2.4, 1.7, 0.02, 0], pflanze: ["Pflanze", 0.5, 0.5, 1.2, 0],
};
/** Einrichtung je Raumart: [Möbel, Breiten zur Auswahl (die größte passende), Platz, ab m²]. Platz: mitte/ecke/fenster = an der Wand,
 *  frei = mitten im Raum, vor/drunter/gegenueber/neben = bezogen aufs erste Möbel */
const EINRICHTUNG = {
  wohnen: [["sofa", [2.6, 2.2, 1.7], "mitte"], ["teppich", [2.8, 2], "drunter"], ["couchtisch", [1.1, 0.8], "vor"], ["tv", [1.8, 1.3], "gegenueber"], ["esstisch", [2.2, 1.8, 1.2], "frei", 28], ["sessel", [0.85], "ecke", 18], ["regal", [1.6, 1], "ecke", 16], ["pflanze", [0.55], "ecke"], ["pflanze", [0.5], "ecke", 24]],
  kueche: [["kueche", [3.9, 3.3, 2.7, 2.1, 1.5], "ecke"], ["schrank", [1.8, 1.2], "ecke", 9], ["insel", [2, 1.5], "frei", 17], ["esstisch", [1.8, 1.2], "frei", 12], ["pflanze", [0.4], "ecke", 10]],
  essen: [["esstisch", [2.4, 1.8, 1.2], "frei"], ["kommode", [1.8, 1.2], "mitte"], ["pflanze", [0.55], "ecke"]],
  schlafen: [["doppelbett", [2.8, 2.6, 1.8], "mitte"], ["schrank", [3, 2.4, 1.8, 1.2], "ecke"], ["kommode", [1.2, 0.9], "mitte"], ["pflanze", [0.5], "ecke", 12]],
  kind: [["einzelbett", [1], "ecke"], ["schreibtisch", [1.4, 1.1], "fenster"], ["schrank", [1.6, 1.1], "ecke"], ["teppich", [2, 1.4], "frei"], ["regal", [1, 0.8], "mitte"]],
  gast: [["doppelbett", [2.6, 1.8], "mitte"], ["schrank", [1.6, 1.1], "ecke"], ["kommode", [1, 0.8], "mitte"], ["pflanze", [0.5], "ecke"]],
  buero: [["schreibtisch", [1.8, 1.4, 1.1], "fenster"], ["regal", [2, 1.4, 0.9], "mitte"], ["regal", [1.2, 0.8], "ecke", 11], ["sessel", [0.85], "ecke", 13], ["pflanze", [0.55], "ecke"]],
  bad: [["wanne", [1.75, 1.6], "ecke", 6], ["dusche", [1, 0.8], "ecke"], ["waschtisch", [1.3, 0.9, 0.6], "mitte"], ["wc", [0.4], "ecke"]],
  wc: [["wc", [0.4], "ecke"], ["waschtisch", [0.6, 0.45], "mitte"]],
  flur: [["garderobe", [1.2, 0.8], "mitte"], ["kommode", [1, 0.7], "mitte", 9], ["pflanze", [0.45], "ecke", 7]],
  hwr: [["waschmaschine", [0.62], "ecke"], ["waschmaschine", [0.62], "neben"], ["regal", [1.4, 0.9], "mitte"], ["schrank", [1.2, 0.8], "ecke", 7]],
  technik: [["kessel", [0.7], "ecke"], ["kessel", [0.6], "neben"], ["regal", [1.2, 0.8], "mitte"]],
  lager: [["regal", [2, 1.4, 0.9], "ecke"], ["regal", [2, 1.4, 0.9], "ecke"], ["regal", [1.4, 0.9], "ecke", 9]],
  garage: [["werkbank", [2, 1.4], "mitte"], ["regal", [1.6, 1], "ecke"]],
  leer: [],
};

/* ------------------------------------------------------------------------ */
/*  Flächen                                                                  */
/* ------------------------------------------------------------------------ */
/** Flächen aus Vielecken schneiden: In waagrechten Streifen entsteht aus jeder Stelle, für die gilt(drin[]) wahr ist, ein Trapez
 *  { za, zb, l: [x oben, x unten], r: [x oben, x unten] }; dazu der Rand als Strecken { a, b, n (nach außen) }. */
function zonen(polys, gilt) {
  const K = [], Z = [];
  polys.forEach((P, p) => P.forEach((a, i) => {
    const b = P[(i + 1) % P.length];
    Z.push(a[1]);
    if (abs(a[1] - b[1]) > 1e-6) K.push(a[1] < b[1] ? { p, x0: a[0], z0: a[1], x1: b[0], z1: b[1] } : { p, x0: b[0], z0: b[1], x1: a[0], z1: a[1] });
  }));
  for (const k of K) k.s = (k.x1 - k.x0) / (k.z1 - k.z0);
  const xBei = (k, z) => k.x0 + (z - k.z0) * k.s;
  // Schnittpunkte schräger Kanten teilen die Streifen
  K.forEach((a, i) => { for (let j = i + 1; j < K.length; j++) { const b = K[j], ds = a.s - b.s; if (abs(ds) < 1e-9) continue; const z = (b.x0 - b.z0 * b.s - a.x0 + a.z0 * a.s) / ds; if (z > max(a.z0, b.z0) && z < min(a.z1, b.z1)) Z.push(z); } });
  const Y = Z.sort((a, b) => a - b).filter((v, i, A) => !i || v - A[i - 1] > 1e-5), trapeze = [], rand = [], streifen = [];
  for (let i = 1; i < Y.length; i++) {
    const za = Y[i - 1], zb = Y[i], zm = (za + zb) / 2, drin = polys.map(() => false), out = [];
    const L = K.filter((k) => k.z0 < zm && k.z1 > zm).map((k) => ({ k, x: xBei(k, zm) })).sort((a, b) => a.x - b.x);
    let auf = null;
    for (let j = 0; j < L.length; j++) {
      drin[L[j].k.p] = !drin[L[j].k.p];
      if (j + 1 < L.length && L[j + 1].x - L[j].x < 1e-4) continue;      // aufeinanderliegende Kanten zählen gemeinsam
      const g = gilt(drin), x = [xBei(L[j].k, za), xBei(L[j].k, zb)];
      if (g && !auf) auf = x; else if (!g && auf) { out.push({ za, zb, l: auf, r: x }); auf = null; }
    }
    streifen.push(out); trapeze.push(...out);
    for (const t of out) for (const [x, s] of [[t.l, -1], [t.r, 1]]) { const dx = x[1] - x[0], dz = zb - za, h = hypot(dx, dz); rand.push({ a: [x[0], za], b: [x[1], zb], n: [(s * dz) / h, (-s * dx) / h] }); }
  }
  // waagrechter Rand: was nur auf einer Seite der Linie liegt
  for (let i = 0; i <= streifen.length; i++) {
    const oben = (streifen[i - 1] || []).map((t) => [t.l[1], t.r[1]]), unten = (streifen[i] || []).map((t) => [t.l[0], t.r[0]]), z = Y[i];
    for (const [A, B, n] of [[oben, unten, 1], [unten, oben, -1]]) for (const q of A) {
      let R = [q];
      for (const b of B) R = R.flatMap(([u, v]) => [[u, min(v, b[0])], [max(u, b[1]), v]].filter(([s, e]) => e - s > 1e-4));
      for (const [u, v] of R) rand.push({ a: [u, z], b: [v, z], n: [0, n] });
    }
  }
  return { trapeze, rand };
}
const mitte2 = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
/** Rechteck um einen Ort: entlang u ± b/2, quer dazu von q0 bis q1 (Richtung n) */
const riegel = (p, u, n, b, q0, q1) => [[-b / 2, q0], [b / 2, q0], [b / 2, q1], [-b / 2, q1]].map(([i, j]) => [p[0] + u[0] * i + n[0] * j, p[1] + u[1] * i + n[1] * j]);
const strecken = (a, b, c, d) => { const k = (p, q, r) => (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]); return k(a, b, c) * k(a, b, d) < 0 && k(c, d, a) * k(c, d, b) < 0; };
const kanten = (P) => P.map((a, i) => [a, P[(i + 1) % P.length]]);
/** Zwei Rechtecke (Ecken) überdecken sich um mehr als eps */
function ueberdeckt(A, B, eps = 0.02) {
  for (const P of [A, B]) for (const i of [0, 1]) {
    const [a, b] = [P[i], P[i + 1]], l = hypot(b[0] - a[0], b[1] - a[1]) || 1, n = [(b[0] - a[0]) / l, (b[1] - a[1]) / l], w = (Q) => Q.map((q) => q[0] * n[0] + q[1] * n[1]);
    const u = w(A), v = w(B);
    if (min(...u) > max(...v) - eps || min(...v) > max(...u) - eps) return false;
  }
  return true;
}
/** Liegt ein Rechteck ganz im Raum? */
function imRaum(P, E) {
  const m = mitte2(E[0], E[2]), k = E.map((e) => [e[0] + (m[0] - e[0]) * 0.01, e[1] + (m[1] - e[1]) * 0.01]);
  return k.every((e) => inside(P, e[0], e[1])) && !kanten(P).some(([a, b]) => kanten(k).some(([c, d]) => strecken(a, b, c, d)));
}
/** Vieleck ohne doppelte und auf einer Geraden liegende Ecken, mit positiver Fläche */
function sauber(P) {
  let Q = P.filter((a, i) => { const b = P[(i + 1) % P.length]; return hypot(a[0] - b[0], a[1] - b[1]) > 0.01; });
  Q = Q.filter((a, i) => abstand(a[0], a[1], Q[(i + Q.length - 1) % Q.length], Q[(i + 1) % Q.length]) > 0.005);
  return flaeche2(Q) < 0 ? Q.reverse() : Q;
}

/* ------------------------------------------------------------------------ */
/*  Etage                                                                    */
/* ------------------------------------------------------------------------ */
/** Alle gezeichneten Innen-Etagen von unten nach oben, auch der Keller */
const innenEtagen = (L, floors) => { const F = (L.grundriss || {}).floors || {}; return floors.map((f) => ({ f, c: F[f.id] })).filter(({ f, c }) => !f.outdoor && c && c.rooms.length).sort((a, b) => (a.f.level ?? 0) - (b.f.level ?? 0)); };
/** Räume in Metern: gezeichnete und nicht gezeichnete Flächen (`hohl`), noch mit den Kanten aus dem Plan */
function rohRaeume(m, q) {
  const out = q.rooms.map((r) => ({ key: r.area, area: r.area, name: (m.areas.get(r.area) || { name: r.area }).name, roh: sauber(r.pts.map(q.M)) }));
  q.hohl.forEach((P, i) => out.push({ key: `frei${i + 1}`, area: "", name: q.hohl.length > 1 ? `Nicht gezeichnet ${i + 1}` : "Nicht gezeichnet", roh: sauber(P) }));
  return out.filter((r) => r.roh.length >= 3);
}
/** Räume so weit verkleinern, dass zwischen ihnen und zur Fassade Platz für eine Wand bleibt */
function verkleinern(raeume, U) {
  const B = raeume.map((r) => box(r.roh)), aussen = (x, z) => !U.some((P) => inside(P, x, z));
  raeume.forEach((r, k) => {
    const P = r.roh, weg = kanten(P).map(([a, b]) => {
      const l = hypot(b[0] - a[0], b[1] - a[1]), n = [(b[1] - a[1]) / l, (a[0] - b[0]) / l];
      let d = 0;
      for (const t of [0.08, 0.3, 0.5, 0.7, 0.92]) {
        const p = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
        raeume.forEach((q, j) => {
          if (j === k || p[0] < B[j][0] - 0.6 || p[0] > B[j][2] + 0.6 || p[1] < B[j][1] - 0.6 || p[1] > B[j][3] + 0.6) return;
          for (let g = -0.4; g < INNENWAND; g += 0.02) if (inside(q.roh, p[0] + n[0] * g, p[1] + n[1] * g)) { d = max(d, (INNENWAND - g) / 2); break; }
        });
        for (let g = 0; g < AUSSENWAND; g += 0.02) if (aussen(p[0] + n[0] * g, p[1] + n[1] * g)) { d = max(d, AUSSENWAND - g); break; }
      }
      return d;
    });
    const Q = versetze(P, (n, i) => -weg[i]);
    r.pts = flaeche2(Q) > 0.6 ? Q : P;
    r.flaeche = abs(flaeche2(r.pts)) / 2; r.mitte = labelPoint(r.pts);
  });
}
const raumBei = (E, x, z) => E.raeume.find((r) => inside(r.pts, x, z)) || null;
/** Nächste Stelle auf einer Wand zwischen zwei Räumen für eine Tür der Breite b; null, wenn dort keine ist */
function tuerOrt(raeume, x, z, b, weit = 0.6) {
  let best = null;
  for (const r of raeume) for (const [a, e] of kanten(r.pts)) {
    const l = hypot(e[0] - a[0], e[1] - a[1]), u = [(e[0] - a[0]) / l, (e[1] - a[1]) / l], n = [u[1], -u[0]], t = (x - a[0]) * u[0] + (z - a[1]) * u[1], d = abs((x - a[0]) * n[0] + (z - a[1]) * n[1]);
    if (t < -0.3 || t > l + 0.3 || d > weit || (best && d >= best.d)) continue;
    // Gegenüber: Raumkante in dieselbe Richtung, höchstens eine dicke Innenwand entfernt
    for (const q of raeume) if (q !== r) for (const [c, f] of kanten(q.pts)) {
      const s = (c[0] - a[0]) * n[0] + (c[1] - a[1]) * n[1], v = [c, f].map((p) => (p[0] - a[0]) * u[0] + (p[1] - a[1]) * u[1]);
      if (abs((f[0] - a[0]) * n[0] + (f[1] - a[1]) * n[1] - s) > 0.05 || s < 0.02 || s > 0.75) continue;
      const lo = max(0, min(...v)), hi = min(l, max(...v)), breit = min(b, hi - lo);
      if (breit < 0.4 || t < lo - 0.3 || t > hi + 0.3) continue;
      const o = max(lo + breit / 2, min(hi - breit / 2, t));
      best = { d, p: [a[0] + u[0] * o + (n[0] * s) / 2, a[1] + u[1] * o + (n[1] * s) / 2], u, n, b: breit, dick: s, von: r, nach: q };
      break;
    }
  }
  return best;
}
/** Treppe mit üblichen Maßen; ohne eigene Angaben an die nächste freie Lage im Raum gerückt */
function treppe(d, i, raeume, M) {
  const [x, y] = M([d.x, d.y]), f = TREPPEN[d.f] ? d.f : "gerade", q = { i, f, x, y, b: d.b || TREPPEN[f][1], t: d.t || TREPPEN[f][2], r: d.r ?? 0 };
  const r = raeume.find((v) => inside(v.pts, x, y)) || [...raeume].sort((a, b) => min(...kanten(a.pts).map(([p, e]) => abstand(x, y, p, e))) - min(...kanten(b.pts).map(([p, e]) => abstand(x, y, p, e))))[0];
  if (!r || d.r !== undefined) return q;
  const [a, e] = kanten(r.pts).sort((p, v) => hypot(v[1][0] - v[0][0], v[1][1] - v[0][1]) - hypot(p[1][0] - p[0][0], p[1][1] - p[0][1]))[0], w0 = (atan2(e[0] - a[0], e[1] - a[1]) * 180) / PI;
  let best = null;
  for (const t of d.t ? [d.t] : [q.t, q.t * 0.85, q.t * 0.7]) {
    for (const w of [0, 90, 180, 270]) for (let u = -12; u <= 12; u++) for (let v = -12; v <= 12; v++) {
      const k = { ...q, t, r: round(((w0 + w + 720) % 360) * 10) / 10, x: x + u * 0.15, y: y + v * 0.15 }, w2 = hypot(u, v) * 0.15 + (w % 180 ? 0.4 : 0) + w * 1e-4;
      if ((!best || w2 < best.w2) && imRaum(r.pts, ecken(k))) best = { w2, k };
    }
    if (best) break;
  }
  return best ? best.k : q;
}
/** Etage aufgeschnitten; { fehlt: Text }, solange der Grundriss dafür nicht reicht */
function baueEtage(m, L, floors, id) {
  const alle = m ? innenEtagen(L, floors) : [], nr = alle.findIndex((x) => x.f.id === id);
  if (nr < 0) return { fehlt: "Zuerst im Abschnitt „Grundriss“ die Räume dieser Etage zeichnen." };
  const { f, c } = alle[nr], g = grundflaeche(m, L, floors, f, c);
  if (g.fehlt) return g;
  const I = ((L.hausbau || {}).innen || {}).etagen || {}, warn = [], raeume = rohRaeume(m, g);
  verkleinern(raeume, g.U);
  const E = { id, name: f.name, U: g.U, ppm: g.ppm, cx: g.cx, cy: g.cy, c, raeume, warn, oben: nr === alle.length - 1, box: box(g.U.flat()) };
  // Treppe von unten: Loch im Boden über der Treppe der Etage darunter; eine nicht gezeichnete Fläche dort gehört zu deren Bereich
  E.ab = [];
  if (nr) {
    const u = alle[nr - 1], gu = grundflaeche(m, L, floors, u.f, u.c);
    if (!gu.fehlt) {
      const ru = rohRaeume(m, gu); verkleinern(ru, gu.U);
      (u.c.doors || []).forEach((d, i) => {
        if (d.k !== "treppe") return;
        const t = { ...treppe(d, i, ru, gu.M), h: (u.c.rh || ROOM_H) + DECKE }, von = ru.find((r) => inside(r.pts, t.x, t.y)), hier = raumBei(E, t.x, t.y);
        E.ab.push(t);
        if (von && von.area && hier && !hier.area && !raeume.some((r) => r.area === von.area)) Object.assign(hier, { key: von.area, area: von.area, name: von.name });
      });
    }
  }
  if (E.ab.some((t) => !g.U.some((P) => inside(P, t.x, t.y)))) warn.push(`${f.name}: Die Treppe von unten endet neben der Etage. Das Treppenhaus im Grundriss auch hier zeichnen oder unter „Haus“ den „Umriss als Rechteck“ einschalten.`);
  const eigen = (c.doors || []).flatMap((d, i) => (d.k === "treppe" ? [{ ...treppe(d, i, raeume, g.M), h: (c.rh || ROOM_H) + DECKE }] : []));
  // auf der obersten Etage ist eine gesetzte Treppe die von unten; eine über der anderen liegt am selben Ort
  if (E.oben && nr) { E.treppen = []; if (!E.ab.length) E.ab = eigen; } else E.treppen = eigen;
  for (const t of E.ab) t.ueber = E.treppen.some((q) => hypot(q.x - t.x, q.y - t.y) < 1.2);
  // Raumart, Boden
  for (const r of raeume) {
    const q = (I[id] || {})[r.key] || {};
    r.art0 = !r.area ? "leer" : artVon(r.name) === "leer" && E.ab.some((t) => inside(r.pts, t.x, t.y)) ? "flur" : artVon(r.name);
    r.art = q.art ? artOf(q.art)[0] : r.art0; r.boden = BOEDEN.some((b) => b[0] === q.boden) ? q.boden : artOf(r.art)[2]; r.eigen = Array.isArray(q.moebel);
    r.moebel = r.eigen ? q.moebel : null;
  }
  // Türen
  E.tueren = [];
  let lose = 0;
  (c.doors || []).forEach((d, i) => {
    if (d.k === "treppe") return;
    const [x, z] = g.M([d.x, d.y]), o = tuerOrt(raeume, x, z, d.b || TUER_B);
    if (!o) { lose++; return; }
    // Blatt schlägt in den Raum auf, der kein Flur ist
    const s = d.s ?? (o.von.art === "flur" ? 1 : 0);
    E.tueren.push({ i, x: o.p[0], y: o.p[1], u: o.u, n: o.n, b: o.b, dick: o.dick, offen: !!d.o, s, von: o.von.key, nach: o.nach.key, riegel: riegel(o.p, o.u, o.n, o.b, -o.dick / 2 - 0.02, o.dick / 2 + 0.02) });
  });
  if (lose) warn.push(`${f.name}: ${lose === 1 ? "1 Tür liegt" : `${lose} Türen liegen`} auf keiner Wand zwischen zwei Räumen.`);
  if (raeume.length > 1 && !E.tueren.length) warn.push(`${f.name}: noch keine Türen. Mit „Tür setzen“ auf eine Wand zwischen zwei Räumen tippen.`);
  const frei = raeume.filter((r) => !r.area).length;
  if (frei) warn.push(`${f.name}: ${frei === 1 ? "Eine Fläche ist" : `${frei} Flächen sind`} im Grundriss nicht als Raum gezeichnet und ${frei === 1 ? "bleibt" : "bleiben"} leer.`);
  // Fenster und Außentüren: `fenster` durchschneiden die aufgeschnittene Wand, `alle` enthält auch die darüber (hohe Brüstung)
  E.fenster = []; E.alle = [];
  (c.windows || []).forEach((w, i) => {
    const q = outerWall(g.rooms, w.x, w.y, max(c.w, c.h) / 200, wallDepth(g.ppm));
    if (!q) return;
    const [a, b, p] = [g.M(q.a), g.M(q.b), g.M([w.x, w.y])], l = hypot(b[0] - a[0], b[1] - a[1]), u = [(b[0] - a[0]) / l, (b[1] - a[1]) / l], R = raeume.find((r) => r.key === q.area);
    let n = [u[1], -u[0]];
    if (!R || l < 0.5) return;
    if (inside(R.roh, (a[0] + b[0]) / 2 + n[0] * 0.05, (a[1] + b[1]) / 2 + n[1] * 0.05)) n = [-n[0], -n[1]];
    const br = min(w.b, l - 0.1), t = max(br / 2 + 0.05, min(l - br / 2 - 0.05, (p[0] - a[0]) * u[0] + (p[1] - a[1]) * u[1])), o = [a[0] + u[0] * t, a[1] + u[1] * t];
    E.alle.push({ i, k: w.k, x: o[0], y: o[1], oben: w.u + w.h, raum: R.key });
    let d = 0; while (d < 1 && g.U.some((P) => inside(P, o[0] + n[0] * d, o[1] + n[1] * d))) d += 0.02;
    if (d < 1 && w.u < SCHNITT - 0.1) E.fenster.push({ i, k: w.k, x: o[0], y: o[1], u, n, b: br, unten: w.u, oben: w.u + w.h, dick: d, raum: R.key, riegel: riegel(o, u, n, br, -0.45, d + 0.05) });
  });
  zerlegen(E);
  for (const r of raeume) if (!r.moebel) r.moebel = einrichten(E, r);
  return E;
}
/** Wandflächen, Brüstungen und Böden schneiden */
function zerlegen(E) {
  const nU = E.U.length, nR = E.raeume.length, O = [...E.tueren.map((t) => t.riegel), ...E.fenster.map((w) => w.riegel)], P = [...E.U, ...E.raeume.map((r) => r.pts), ...O];
  const wand = (d) => { let u = false; for (let i = 0; i < nU; i++) u = u || d[i]; for (let i = nU; u && i < nU + nR; i++) if (d[i]) u = false; return u; };
  const wo = (q) => { const x = (q.a[0] + q.b[0]) / 2 + q.n[0] * 0.015, z = (q.a[1] + q.b[1]) / 2 + q.n[1] * 0.015, r = raumBei(E, x, z); return r ? r.key : E.U.some((u) => inside(u, x, z)) ? "" : "aussen"; };
  const mitRand = (z) => { for (const q of z.rand) q.wo = wo(q); return z; };
  E.wand = mitRand(zonen(P, (d) => wand(d) && !d.slice(nU + nR).some(Boolean)));
  E.fenster.forEach((w) => { const y = min(w.unten, SCHNITT); if (y > 0.02) w.bruestung = { ...mitRand(zonen([...E.U, ...E.raeume.map((r) => r.pts), w.riegel], (d) => wand(d) && d[d.length - 1])), h: y }; });
  // Durchgänge: Boden auf Höhe der Räume
  for (const t of [...E.tueren, ...E.fenster.filter((w) => w.unten < 0.02)]) t.schwelle = zonen([...E.U, ...E.raeume.map((r) => r.pts), t.riegel], (d) => wand(d) && d[d.length - 1]);
  E.loecher = E.ab.map((t) => loch(t));
  for (const r of E.raeume) r.belag = zonen([r.pts, ...E.loecher], (d) => d[0] && !d.slice(1).some(Boolean));
  E.sockel = zonen(E.U, (d) => d.some(Boolean));
  E.platte = zonen([...E.U, ...E.loecher], (d) => d.slice(0, nU).some(Boolean) && !d.slice(nU).some(Boolean));
}
const drehe = (q, P) => { const r = ((q.r || 0) * PI) / 180, c = cos(r), s = sin(r); return P.map(([u, v]) => [q.x + u * c + v * s, q.y - u * s + v * c]); };
/** Umriss des Lochs über einer Treppe. Führt am selben Ort eine weitere Treppe hinauf, bleibt nur der Teil frei, über dem sie schon hoch genug ist. */
function loch(t) {
  const B = t.b / 2, V = t.t / 2;
  if (t.f === "u") return drehe(t, [[t.ueber ? 0.04 : -B, -V], [B, -V], [B, V], [t.ueber ? 0.04 : -B, V]]);
  if (t.f === "wendel") { const n = 24, von = t.ueber ? PI : 0, P = Array.from({ length: n + (t.ueber ? 1 : 0) }, (_, i) => { const w = von + (i * (2 * PI - von)) / n; return [cos(w) * B, sin(w) * B]; }); return drehe(t, P); }
  return drehe(t, [[-B, -V], [B, -V], [B, t.ueber ? V - t.t * min(0.8, SCHNITT / t.h) : V], [-B, t.ueber ? V - t.t * min(0.8, SCHNITT / t.h) : V]]);
}

/* ------------------------------------------------------------------------ */
/*  Einrichten                                                               */
/* ------------------------------------------------------------------------ */
/** Möbel eines Raums nach festen Regeln: an Wände und in die Mitte, Türen, Fenster und Treppen bleiben frei. */
function einrichten(E, R) {
  const P = R.pts, out = [], belegt = [], vorne = [], r2 = (v) => round(v * 100) / 100;
  for (const t of E.tueren) if (t.von === R.key || t.nach === R.key) belegt.push(riegel([t.x, t.y], t.u, t.n, t.b + 0.1, -t.dick / 2 - 0.85, t.dick / 2 + 0.85));
  for (const w of E.fenster) if (w.raum === R.key && w.k !== "fenster") belegt.push(riegel([w.x, w.y], w.u, w.n, w.b, -0.8, w.dick));
  const fenster = E.fenster.filter((w) => w.raum === R.key && w.k === "fenster");
  // Vor dem Antritt einer Treppe bleibt Platz zum Gehen
  for (const [L, ab] of [[E.treppen, 0], [E.ab, 1]]) for (const t of L) { const w = (t.r * PI) / 180, d = ab && t.f === "gerade" ? -0.8 : 0.8; belegt.push(ecken(t), ecken({ ...t, x: t.x + sin(w) * d, y: t.y + cos(w) * d })); }
  const mass = (k, b) => { const [, b0, t, h, vor] = MOEBEL[k]; return { k, b: b || b0, t: k === "teppich" ? (b || b0) * 0.68 : k === "pflanze" || k === "dusche" ? b || b0 : k === "kessel" ? b : t, h, vor }; };
  const zone = (q, M) => { const w = (q.r * PI) / 180, n = [sin(w), cos(w)]; return riegel([q.x, q.y], [n[1], -n[0]], n, q.b, q.t / 2, q.t / 2 + M.vor); };
  const passt = (q, M) => {
    const e = ecken(q);
    if (!imRaum(P, e)) return false;
    if (q.k === "teppich") return !belegt.slice(0, belegt.length - out.length).some((b) => ueberdeckt(e, b));
    if (belegt.some((b) => ueberdeckt(e, b)) || vorne.some((b) => ueberdeckt(e, b, 0.05))) return false;
    if (fenster.some((w) => M.h > w.unten + 0.15 && q.k !== "pflanze" && ueberdeckt(e, riegel([w.x, w.y], w.u, w.n, w.b, -0.4, 0.1)))) return false;
    if (!M.vor) return true;
    const z = zone(q, M);
    return imRaum(P, z) && !belegt.some((b) => ueberdeckt(z, b, 0.1));
  };
  const setze = (q, M) => { q = { k: q.k, x: r2(q.x), y: r2(q.y), b: r2(q.b), t: r2(q.t), r: round(((q.r + 720) % 360) * 10) / 10 }; out.push(q); if (q.k !== "teppich") { belegt.push(ecken(q)); if (M.vor) vorne.push(zone(q, M)); } else belegt.push([[1e6, 1e6], [1e6, 1e6], [1e6, 1e6], [1e6, 1e6]]); return true; };
  const waende = kanten(P).map(([a, b]) => { const l = hypot(b[0] - a[0], b[1] - a[1]), u = [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; return { a, u, l, n: [-u[1], u[0]] }; });
  const weite = (p, n) => { let d = 0.2; while (d < 7 && inside(P, p[0] + n[0] * d, p[1] + n[1] * d)) d += 0.2; return d; };
  /** beste Stelle an einer Wand */
  const anWand = (M, platz, erst) => {
    let best = null;
    const e = erst && (erst.r * PI) / 180, en = erst && [sin(e), cos(e)];
    for (const w of waende) {
      if (w.l < M.b + 0.04) continue;
      const lo = M.b / 2 + 0.02, hi = w.l - lo, n = max(1, ceil((hi - lo) / 0.15)), gegen = en ? w.n[0] * en[0] + w.n[1] * en[1] : 0;
      for (let i = 0; i <= n; i++) {
        const t = lo + ((hi - lo) * i) / n, p = [w.a[0] + w.u[0] * t, w.a[1] + w.u[1] * t], ab = M.t / 2 + 0.02, q = { ...M, x: p[0] + w.n[0] * ab, y: p[1] + w.n[1] * ab, r: (atan2(w.n[0], w.n[1]) * 180) / PI };
        let s = min(w.l, 6) * 0.15;
        if (platz === "ecke") s -= min(t - lo, hi - t) * 1.2; else s -= abs(t - w.l / 2) * 0.6;
        if (platz === "mitte") s += min(weite(p, w.n), 5) * 0.35;
        if (platz === "fenster") s += max(0, ...fenster.map((f) => 3 - hypot(f.x - p[0], f.y - p[1])));
        if (platz === "neben" && erst) s = 5 - hypot(q.x - erst.x, q.y - erst.y);
        if (platz === "gegenueber" && erst) { const d = [q.x - erst.x, q.y - erst.y], quer = abs(d[0] * en[1] - d[1] * en[0]), vor = d[0] * en[0] + d[1] * en[1]; s = (gegen < -0.9 ? 4 : 0) - quer * 1.5 - abs(vor - 3) * 0.3; }
        if ((!best || s > best.s) && passt(q, M)) best = { s, q };
      }
    }
    return best && best.q;
  };
  /** Mitte des Raums mit dem meisten Platz ringsum */
  const frei = (M) => {
    const B = box(P), lang = [...waende].sort((a, b) => b.l - a.l)[0], w0 = (atan2(lang.n[0], lang.n[1]) * 180) / PI, wand = M.k === "teppich" ? 0.1 : M.k === "insel" ? 0.9 : 0.35;
    let best = null;
    for (const r of [w0, w0 + 90]) for (let x = B[0]; x <= B[2]; x += 0.2) for (let y = B[1]; y <= B[3]; y += 0.2) {
      const q = { ...M, x, y, r }, weit = { ...q, b: M.b + 2 * wand, t: M.t + 2 * wand };
      if (!imRaum(P, ecken(weit)) || (M.k !== "teppich" && belegt.some((b) => ueberdeckt(ecken({ ...q, b: M.b + 0.5, t: M.t + 0.5 }), b))) || !passt(q, M)) continue;
      const s = min(1.6, ...kanten(P).map(([a, b]) => abstand(x, y, a, b))) + min(2, ...belegt.map((b) => hypot((b[0][0] + b[2][0]) / 2 - x, (b[0][1] + b[2][1]) / 2 - y))) * 0.6;
      if (!best || s > best.s) best = { s, q };
    }
    return best && best.q;
  };
  for (const [k, breiten, platz, ab] of EINRICHTUNG[R.art] || []) {
    if (ab && R.flaeche < ab) continue;
    const erst = out[0];
    for (const b of breiten) {
      const M = mass(k, b);
      let q = null;
      if (platz === "frei") q = frei(M);
      else if (platz === "vor" || platz === "drunter") {
        if (!erst) break;
        const w = (erst.r * PI) / 180, d = platz === "vor" ? erst.t / 2 + 0.35 + M.t / 2 : M.t / 2 + 0.25;
        q = { ...M, vor: 0, x: erst.x + sin(w) * d, y: erst.y + cos(w) * d, r: erst.r };
        // der Tisch darf in den freien Platz vor dem Sofa
        if (platz === "vor" ? !imRaum(P, ecken(q)) || belegt.some((v) => ueberdeckt(ecken(q), v)) : !passt(q, M)) q = null;
      } else q = anWand(M, platz, erst);
      if (q) { setze(q, M); break; }
    }
  }
  return out;
}
/** Möbel beim Ziehen mit dem Rücken an die Wand legen, wenn sie näher als 25 cm ist und parallel verläuft */
function anlegen(E, q) {
  const R = raumBei(E, q.x, q.y);
  if (!R || q.k === "teppich" || q.k === "esstisch" || q.k === "insel" || q.k === "couchtisch") return q;
  let { x, y } = q;
  for (const [a, b] of kanten(R.pts)) {
    const l = hypot(b[0] - a[0], b[1] - a[1]), n = [-(b[1] - a[1]) / l, (b[0] - a[0]) / l], d = ecken({ ...q, x, y }).map((e) => (e[0] - a[0]) * n[0] + (e[1] - a[1]) * n[1]), s = [...d].sort((u, v) => u - v), t = (x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1]);
    if (s[1] - s[0] < 0.03 && abs(s[0]) < 0.25 && t > 0 && t < l * l) { x -= n[0] * (s[0] - 0.02); y -= n[1] * (s[0] - 0.02); }
  }
  return { ...q, x, y };
}

export { anlegen, ARTEN, artOf, baueEtage, BOEDEN, drehe, einrichten, innenEtagen, MOEBEL, raumBei, SCHNITT, TREPPEN, TUER_B, tuerOrt, zonen };
