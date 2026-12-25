/* Haus Visualisierung – Hausbaukasten, Rechnung: aus Grundriss (Räume, Maßstab, Fenster) und Layout `hausbau` (hausbau.py) das Haus
 * von außen: Umriss je Etage, Wände mit Fenstern, Dachflächen; dazu die Lage der Kamera eines Fotos aus gesetzten Punkten.
 * Reine Rechnung ohne 3D-Bibliothek und ohne DOM; gezeichnet wird in hausbau-3d.js, bedient in hausbau-editor.js.
 * Maße in Metern, Ursprung = Mitte der Außenmauern am Boden, x nach rechts, z nach unten im Plan, y nach oben. */

import { floorScale, innerRooms, outerWall, ROOM_H, snapWin, wallDepth } from "./grundriss-masse.js";
import { gpCfg, inside, wallRect } from "./grundriss.js";

const { abs, atan, cos, hypot, max, min, sin, tan, PI } = Math;
const DECKE = 0.3;                  // Decke zwischen zwei Etagen
const DACH_D = 0.22;                // Dicke des Dachs
const NEIGUNG = { sattel: 35, walm: 35, pult: 12, flach: 0 };
const MODUL = [1.13, 1.72, 0.02];   // PV-Modul: Breite, Höhe, Abstand
/* Übliche Maße wie in hausbau.py: Breite, Tiefe, Höhe */
const ANBAUTEN = { garage: ["Garage", 3.2, 6, 2.7], carport: ["Carport", 3.2, 5.5, 2.5], anbau: ["Anbau", 4, 3, 2.8], terrasse: ["Terrassendach", 4, 3, 2.6] };
const TEILE = { fenster: ["Dachfenster", 0.78, 1.18], gaube: ["Gaube", 2, 1.5], kamin: ["Kamin", 0.6, 0.6] };

/* ------------------------------------------------------------------------ */
/*  Vielecke                                                                 */
/* ------------------------------------------------------------------------ */
const flaeche2 = (P) => P.reduce((s, a, i) => { const b = P[(i + 1) % P.length]; return s + a[0] * b[1] - b[0] * a[1]; }, 0);
const box = (P) => [min(...P.map((q) => q[0])), min(...P.map((q) => q[1])), max(...P.map((q) => q[0])), max(...P.map((q) => q[1]))];
const abstand = (x, y, a, b) => { const dx = b[0] - a[0], dy = b[1] - a[1], t = max(0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy || 1))); return hypot(x - a[0] - t * dx, y - a[1] - t * dy); };
/** Offenen Linienzug vereinfachen (Ramer–Douglas–Peucker) */
function rdp(P, tol) {
  if (P.length < 3) return P;
  let w = 0, k = 0;
  for (let i = 1; i < P.length - 1; i++) { const d = abstand(P[i][0], P[i][1], P[0], P[P.length - 1]); if (d > w) { w = d; k = i; } }
  return w <= tol ? [P[0], P[P.length - 1]] : [...rdp(P.slice(0, k + 1), tol).slice(0, -1), ...rdp(P.slice(k), tol)];
}
/** Vieleck je Kante um d(Normale, Nummer) nach außen verschieben; P läuft mit positiver Fläche (flaeche2) */
function versetze(P, d) {
  const L = P.map((a, i) => {
    const b = P[(i + 1) % P.length], l = hypot(b[0] - a[0], b[1] - a[1]) || 1, n = [(b[1] - a[1]) / l, (a[0] - b[0]) / l], k = typeof d === "function" ? d(n, i) : d;
    return { n, c: n[0] * a[0] + n[1] * a[1] + k, k };
  });
  return P.map((a, i) => {
    const p = L[(i + P.length - 1) % P.length], q = L[i], det = p.n[0] * q.n[1] - p.n[1] * q.n[0];
    return abs(det) < 0.05 ? [a[0] + q.n[0] * q.k, a[1] + q.n[1] * q.k] : [(p.c * q.n[1] - q.c * p.n[1]) / det, (p.n[0] * q.c - q.n[0] * p.c) / det];
  });
}
/** Konvexes Vieleck auf a·x + b·z + c ≥ 0 beschneiden */
function schneide(P, a, b, c) {
  const out = [], f = (q) => a * q[0] + b * q[1] + c;
  P.forEach((p, i) => {
    const q = P[(i + 1) % P.length], u = f(p), v = f(q);
    if (u >= -1e-9) out.push(p);
    if ((u > 1e-9 && v < -1e-9) || (u < -1e-9 && v > 1e-9)) { const t = u / (u - v); out.push([p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t]); }
  });
  return out;
}

const ZELLE = 0.05, FUGE = 0.3;     // Raster des Umrisses; Lücken bis 2 × FUGE zwischen Räumen gelten als Innenwand
/** Umriss der Räume (Vielecke in m): Innenwände schließen, Rand ablaufen, an die gezeichneten Kanten anlegen. Mehrere bei getrennten Teilen.
 *  Die Antwort trägt `hohl`: Flächen ab 1 m² im Haus, zu denen kein Raum gezeichnet ist. Mit `innen` (Rechteck in den Außenwänden) auch solche am Rand. */
function umrisse(raeume, innen) {
  const B = box([...raeume.flat(), ...(innen ? [[innen[0] - 0.2, innen[1] - 0.2], [innen[2] + 0.2, innen[3] + 0.2]] : [])]), r = Math.round(FUGE / ZELLE), rand = r + 2, z = max(ZELLE, max(B[2] - B[0], B[3] - B[1]) / 1200);
  const W = Math.ceil((B[2] - B[0]) / z) + 2 * rand, H = Math.ceil((B[3] - B[1]) / z) + 2 * rand, x0 = B[0] - rand * z, y0 = B[1] - rand * z;
  let g = new Uint8Array(W * H);
  for (const P of raeume) {
    const b = box(P), i0 = Math.floor((b[0] - x0) / z), i1 = Math.ceil((b[2] - x0) / z), j0 = Math.floor((b[1] - y0) / z), j1 = Math.ceil((b[3] - y0) / z);
    for (let j = j0; j < j1; j++) for (let i = i0; i < i1; i++) if (!g[j * W + i] && inside(P, x0 + (i + 0.5) * z, y0 + (j + 0.5) * z)) g[j * W + i] = 1;
  }
  if (innen) for (let j = rand; j < H - rand; j++) for (let i = rand; i < W - rand; i++) { const x = x0 + (i + 0.5) * z, y = y0 + (j + 0.5) * z; if (x < innen[0] || x > innen[2] || y < innen[1] || y > innen[3]) g[j * W + i] = 1; }
  // Schließen: um r Zellen ausdehnen, dann wieder zusammenziehen (je Richtung einzeln)
  const lauf = (q, wert, n, m, idx) => {
    const o = new Uint8Array(q);
    for (let a = 0; a < n; a++) { let letzte = -1e9; for (let b = 0; b < m; b++) { if (q[idx(a, b)] === wert) letzte = b; if (b - letzte <= r) o[idx(a, b)] = wert; } letzte = 1e9; for (let b = m - 1; b >= 0; b--) { if (q[idx(a, b)] === wert) letzte = b; if (letzte - b <= r) o[idx(a, b)] = wert; } }
    return o;
  };
  const zeile = (a, b) => a * W + b, spalte = (a, b) => b * W + a;
  g = lauf(lauf(g, 1, H, W, zeile), 1, W, H, spalte);
  g = lauf(lauf(g, 0, H, W, zeile), 0, W, H, spalte);
  // Rand ablaufen: Kanten mit gefüllter Zelle rechts der Laufrichtung (y nach unten), also positive Fläche
  const an = (i, j) => i >= 0 && j >= 0 && i < W && j < H && g[j * W + i], K = new Map(), key = (i, j) => j * (W + 1) + i;
  const kante = (a, b) => { const k = key(...a); if (!K.has(k)) K.set(k, []); K.get(k).push([a, b]); };
  for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) {
    if (!an(i, j)) continue;
    if (!an(i, j - 1)) kante([i, j], [i + 1, j]);
    if (!an(i + 1, j)) kante([i + 1, j], [i + 1, j + 1]);
    if (!an(i, j + 1)) kante([i + 1, j + 1], [i, j + 1]);
    if (!an(i - 1, j)) kante([i, j + 1], [i, j]);
  }
  const xs = raeume.flat().map((q) => q[0]), ys = raeume.flat().map((q) => q[1]), out = [], hohl = [];
  const nah = (v, L) => { let b = v, d = z * 1.3; for (const q of L) if (abs(q - v) < d) { d = abs(q - v); b = q; } return b; };
  for (const liste of K.values()) while (liste.length) {
    const start = liste.pop(), P = [start[0]];
    let e = start;
    while (key(...e[1]) !== key(...start[0])) {
      const L = K.get(key(...e[1])), dx = e[1][0] - e[0][0], dy = e[1][1] - e[0][1];
      // an einer Berührungsecke rechts abbiegen, dann bleiben die Teile getrennt
      let k = L.findIndex(([a, b]) => b[0] - a[0] === -dy && b[1] - a[1] === dx);
      if (k < 0) k = 0;
      const n = L.splice(k, 1)[0];
      if (n[1][0] - n[0][0] !== dx || n[1][1] - n[0][1] !== dy) P.push(n[0]);
      e = n;
    }
    let Q = P.map(([i, j]) => [x0 + i * z, y0 + j * z]);
    const loch = flaeche2(Q) < 0;                                 // nicht gezeichneter Raum innen
    if (abs(flaeche2(Q)) < 2 * (loch ? 1 : 4)) continue;          // Reste
    if (loch) Q.reverse();
    // an einer sicheren Ecke beginnen: am weitesten von der Mitte, das Ende ihr gegenüber
    const m = Q.reduce((s, q) => [s[0] + q[0] / Q.length, s[1] + q[1] / Q.length], [0, 0]), fern = (p) => Q.reduce((b, q, i) => (hypot(q[0] - p[0], q[1] - p[1]) > hypot(Q[b][0] - p[0], Q[b][1] - p[1]) ? i : b), 0);
    const a = fern(m); Q = [...Q.slice(a), ...Q.slice(0, a)];
    const b = fern(Q[0]);
    Q = [...rdp(Q.slice(0, b + 1), z * 1.8).slice(0, -1), ...rdp([...Q.slice(b), Q[0]], z * 1.8).slice(0, -1)].map((q) => [nah(q[0], xs), nah(q[1], ys)]);
    Q = Q.filter((q, i) => { const v = Q[(i + Q.length - 1) % Q.length], n = Q[(i + 1) % Q.length]; return abstand(q[0], q[1], v, n) > 0.01; });
    if (Q.length >= 3) (loch ? hohl : out).push(Q);
  }
  const nach = (p, q) => flaeche2(q) - flaeche2(p);
  return Object.assign(out.sort(nach), { hohl: hohl.sort(nach) });
}

/* ------------------------------------------------------------------------ */
/*  Dach                                                                     */
/* ------------------------------------------------------------------------ */
/** Rechtwinkligen Umriss in Hauptrechteck und Flügel zerlegen; Flügel reichen bis unter das Dach des Hauptteils (Seite `an` = angebaut) */
function zerlege(P, dreh) {
  const B = box(P), gerade = P.every((a, i) => { const b = P[(i + 1) % P.length]; return abs(a[0] - b[0]) < 0.02 || abs(a[1] - b[1]) < 0.02; });
  const teil = (r, quer, an = "") => ({ x0: r[0], z0: r[1], x1: r[2], z1: r[3], quer, an });
  const laengs = (r) => (r[2] - r[0] >= r[3] - r[1]) === !!dreh;   // quer = First entlang z
  if (!gerade || P.length <= 4) return [teil(B, laengs(B))];
  const eind = (L) => [...L].sort((a, b) => a - b).filter((v, i, A) => !i || v - A[i - 1] > 0.02), X = eind(P.map((q) => q[0])), Z = eind(P.map((q) => q[1]));
  const nx = X.length - 1, nz = Z.length - 1, innen = [], frei = [];
  for (let j = 0; j < nz; j++) { innen.push([]); frei.push([]); for (let i = 0; i < nx; i++) { innen[j][i] = inside(P, (X[i] + X[i + 1]) / 2, (Z[j] + Z[j + 1]) / 2); frei[j][i] = innen[j][i]; } }
  const groesstes = (M) => {
    let best = null;
    for (let j0 = 0; j0 < nz; j0++) for (let i0 = 0; i0 < nx; i0++) for (let j1 = j0; j1 < nz; j1++) for (let i1 = i0; i1 < nx; i1++) {
      let ok = true;
      for (let j = j0; ok && j <= j1; j++) for (let i = i0; ok && i <= i1; i++) ok = M[j][i];
      const F = ok ? (X[i1 + 1] - X[i0]) * (Z[j1 + 1] - Z[j0]) : 0;
      if (ok && (!best || F > best.F)) best = { F, r: [X[i0], Z[j0], X[i1 + 1], Z[j1 + 1]], c: [i0, j0, i1, j1] };
    }
    if (best) for (let j = best.c[1]; j <= best.c[3]; j++) for (let i = best.c[0]; i <= best.c[2]; i++) frei[j][i] = false;
    return best;
  };
  const h = groesstes(innen).r, H = teil(h, laengs(h)), out = [H], mx = (h[0] + h[2]) / 2, mz = (h[1] + h[3]) / 2;
  for (let n = 0; n < 6; n++) {
    const w = groesstes(frei);
    if (!w || w.F < 0.5) break;
    const r = [...w.r], q = (a, b) => abs(a - b) < 0.03;
    // bis zum First des Hauptteils verlängern; quer zum First reicht der Giebel
    if (q(r[1], h[3])) { r[1] = H.quer ? h[3] - 0.01 : mz; out.push(teil(r, true, "o")); }
    else if (q(r[3], h[1])) { r[3] = H.quer ? h[1] + 0.01 : mz; out.push(teil(r, true, "u")); }
    else if (q(r[0], h[2])) { r[0] = H.quer ? mx : h[2] - 0.01; out.push(teil(r, false, "l")); }
    else if (q(r[2], h[0])) { r[2] = H.quer ? mx : h[0] + 0.01; out.push(teil(r, false, "r")); }
    else out.push(teil(r, laengs(r)));
  }
  return out;
}
/** Dachflächen [{ poly: [[x, z]], a, b, c }] mit y = a·x + b·z + c (Unterseite) und Punkt-Funktion `hoehe` für die Oberkante der Wände */
function dach(U, form, t, traufe, ue, dreh, um) {
  const F = [], teile = [];
  for (const P of U) {
    if (form === "flach" || form === "pult") {
      const B = box(P), quer = (B[2] - B[0] >= B[3] - B[1]) === !!dreh, s = um ? -1 : 1;
      // hohe Seite wie in der 3D-Ansicht des Grundrisses: oben im Plan, mit quer liegendem First rechts
      const a = form === "pult" && quer ? s * t : 0, b = form === "pult" && !quer ? -s * t : 0;
      const c = traufe - min(a * B[0], a * B[2]) - min(b * B[1], b * B[3]);
      F.push({ poly: versetze(P, form === "flach" ? min(ue, 0.25) : ue), a, b, c, frei: true });
      continue;
    }
    for (const T of zerlege(P, dreh)) {
      teile.push(T);
      const o = { l: T.an === "l" ? 0 : ue, r: T.an === "r" ? 0 : ue, o: T.an === "o" ? 0 : ue, u: T.an === "u" ? 0 : ue };
      const X0 = T.x0 - o.l, X1 = T.x1 + o.r, Z0 = T.z0 - o.o, Z1 = T.z1 + o.u, R = [[X0, Z0], [X1, Z0], [X1, Z1], [X0, Z1]], E = [];
      const walm = form === "walm";
      if (T.quer || walm) { if (T.an !== "l") E.push([t, 0, traufe - t * T.x0]); if (T.an !== "r") E.push([-t, 0, traufe + t * T.x1]); }
      if (!T.quer || walm) { if (T.an !== "o") E.push([0, t, traufe - t * T.z0]); if (T.an !== "u") E.push([0, -t, traufe + t * T.z1]); }
      const flaechen = E.map(([a, b, c], i) => ({ poly: E.reduce((Q, [d, e, f], j) => (i === j ? Q : schneide(Q, d - a, e - b, f - c)), R), a, b, c })).filter((q) => q.poly.length >= 3 && flaeche2(q.poly) > 0.05);
      F.push(...flaechen);
    }
  }
  const hoehe = (x, z) => { let y = null; for (const f of F) if (inside(f.poly, x, z)) y = max(y ?? -1e9, f.a * x + f.b * z + f.c); return y ?? traufe; };
  return { F, teile, hoehe };
}
/** Achsen einer Dachfläche an einem Ort: quer (Traufe entlang), auf (die Schräge hoch), n (Normale), s = Verhältnis Schräge zu Grundriss */
function achsen(f) {
  const g = hypot(f.a, f.b), k = 1 / hypot(1, g), n = [-f.a * k, k, -f.b * k], auf = g < 0.01 ? [0, 0, -1] : [(f.a / g) * k, g * k, (f.b / g) * k];
  return { auf, n, quer: [auf[1] * n[2] - auf[2] * n[1], auf[2] * n[0] - auf[0] * n[2], auf[0] * n[1] - auf[1] * n[0]], k, g };
}

/* ------------------------------------------------------------------------ */
/*  Haus                                                                     */
/* ------------------------------------------------------------------------ */
/** Etagen über der Erde, unten die tiefste; ohne Keller, Außen-Etagen und eine Etage, die nur aus dem Dachboden besteht */
function hausEtagen(m, L, floors) {
  const G = gpCfg(L), F = G.floors || {};
  return floors.map((f) => ({ f, c: F[f.id] })).filter(({ f, c }) => !f.outdoor && c && c.rooms.length && !((f.level ?? 0) < 0 || (f.level == null && /keller|\bug\b|\bkg\b/i.test(f.name)))
    && innerRooms(m, c).length && !c.rooms.every((r) => r.area === G.dachboden)).sort((a, b) => (a.f.level ?? 0) - (b.f.level ?? 0));
}
/** Dachform und Neigung in Grad */
function dachForm(L) {
  const G = gpCfg(L), form = NEIGUNG[G.dach_form] === undefined ? "sattel" : G.dach_form;
  return { form, neigung: form === "flach" ? 0 : (L.hausbau || {}).neigung || NEIGUNG[form] };
}
/** Grundfläche einer Etage in Metern: Umriss samt Außenwand, Abbildung M (Plan → Meter), nicht gezeichnete Flächen `hohl`; oder { fehlt: Text } */
function grundflaeche(m, L, floors, f, c) {
  const D = L.hausbau || {};
  const s = floorScale(m, L, floors, f, c), R = wallRect(m, L, f, c);
  if (!s || !R) return { fehlt: `Für „${f.name}“ fehlt der Maßstab: im Abschnitt „Grundriss“ mit dem Werkzeug „Maße“ eine bekannte Länge eintragen.` };
  const cx = (R[0] + R[2]) / 2, cy = (R[1] + R[3]) / 2, M = ([a, b]) => [(a - cx) / s.ppm, (b - cy) / s.ppm], rooms = innerRooms(m, c);
  const r = [M([R[0], R[1]]), M([R[2], R[3]])].flat();
  let U, hohl;
  if (D.rechteck) {
    U = [[[r[0], r[1]], [r[2], r[1]], [r[2], r[3]], [r[0], r[3]]]];
    const w = min(0.36, D.wand ?? 0.36);
    hohl = umrisse(rooms.map((q) => q.pts.map(M)), [r[0] + w, r[1] + w, r[2] - w, r[3] - w]).hohl;
  } else {
    U = umrisse(rooms.map((q) => q.pts.map(M))); hohl = U.hohl;
    const b = U.length ? [min(...U.map((P) => box(P)[0])), min(...U.map((P) => box(P)[1])), max(...U.map((P) => box(P)[2])), max(...U.map((P) => box(P)[3]))] : r, k = (v) => max(0, min(0.9, v));
    // gesetzte Außenmauern sagen, wie weit die Wand vor den Räumen liegt
    const a = c.walls ? [k(b[0] - r[0]), k(b[1] - r[1]), k(r[2] - b[2]), k(r[3] - b[3])] : null;
    U = U.map((P) => versetze(P, a ? (n) => abs(n[0]) * a[n[0] < 0 ? 0 : 2] + abs(n[1]) * a[n[1] < 0 ? 1 : 3] : D.wand ?? 0.36));
  }
  if (!U.length) return { fehlt: `Der Umriss von „${f.name}“ lässt sich nicht bestimmen. Sind die Räume und der Maßstab richtig?` };
  return { U, hohl, M, rooms, ppm: s.ppm, cx, cy };
}
/** Das ganze Haus; { fehlt: Text }, solange der Grundriss dafür nicht reicht */
function baueHaus(m, L, floors) {
  const D = L.hausbau || {}, G = gpCfg(L), warn = [], roh = m ? hausEtagen(m, L, floors) : [];
  if (!roh.length) return { fehlt: "Zuerst im Abschnitt „Grundriss“ mindestens eine Etage über der Erde zeichnen." };
  const etagen = [];
  let y = D.sockel ?? 0.3;
  for (const { f, c } of roh) {
    const q = grundflaeche(m, L, floors, f, c);
    if (q.fehlt) return q;
    const h = c.rh || ROOM_H;
    etagen.push({ id: f.id, name: f.name, c, rooms: q.rooms, ppm: q.ppm, cx: q.cx, cy: q.cy, y0: y, h, umrisse: q.U, waende: [] });
    y += h + DECKE;
  }
  const oben = etagen[etagen.length - 1], { form, neigung } = dachForm(L), t = tan((neigung * PI) / 180);
  const traufe = max(D.traufe || oben.y0 + oben.h, oben.y0 + (etagen.length > 1 ? 0 : 1.8)), X = dach(oben.umrisse, form, t, traufe, D.ueberstand ?? 0.5, G.dach_dreh, D.pult_um);
  if (D.traufe && D.traufe < traufe - 0.01) warn.push(`Die Traufe liegt mindestens auf ${traufe.toFixed(2).replace(".", ",")} m, tiefer beginnt „${oben.name}“.`);
  etagen.forEach((e, i) => {
    e.y1 = i < etagen.length - 1 ? etagen[i + 1].y0 : null;        // null = bis unters Dach
    for (const P of e.umrisse) P.forEach((a, k) => {
      const b = P[(k + 1) % P.length], l = hypot(b[0] - a[0], b[1] - a[1]);
      if (l < 0.05) return;
      // von außen gesehen läuft u von links (b) nach rechts (a)
      const d = [(a[0] - b[0]) / l, (a[1] - b[1]) / l], n = [(b[1] - a[1]) / l, (a[0] - b[0]) / l], N = Math.ceil(l / 0.05), profil = [];
      for (let q = 0; q <= N; q++) { const u = min(l - 0.004, max(0.004, (l * q) / N)); profil.push([(l * q) / N, max(e.y0, e.y1 ?? X.hoehe(b[0] + d[0] * u - n[0] * 0.01, b[1] + d[1] * u - n[1] * 0.01))]); }
      e.waende.push({ p: b, d, n, l, y0: e.y0, oben: rdp(profil, 0.012), fenster: [] });
    });
    setzeFenster(e, warn);
  });
  const alle = X.F.flatMap((q) => q.poly.map(([x, z]) => q.a * x + q.b * z + q.c)), H = { etagen, form, neigung, t, traufe, flaechen: X.F, teile: X.teile, hoehe: X.hoehe, spitze: max(...alle) + DACH_D, warn };
  H.box = [min(...etagen.map((e) => box(e.umrisse.flat())[0])), min(...etagen.map((e) => box(e.umrisse.flat())[1])), max(...etagen.map((e) => box(e.umrisse.flat())[2])), max(...etagen.map((e) => box(e.umrisse.flat())[3]))];
  return H;
}
/** Obere Wandkante an der Stelle u */
const obenBei = (w, u) => { const P = w.oben; for (let i = 1; i < P.length; i++) if (u <= P[i][0]) { const [a, b] = [P[i - 1], P[i]]; return a[1] + ((b[1] - a[1]) * (u - a[0])) / (b[0] - a[0] || 1); } return P[P.length - 1][1]; };
/** Fenster des Grundrisses auf die Wände der Etage legen: { i (Nummer im Grundriss), k, u0, u1, y0, y1 } */
function setzeFenster(e, warn) {
  let ohne = 0, dach2 = 0, ueber = 0;
  (e.c.windows || []).forEach((w, i) => {
    const q = outerWall(e.rooms, w.x, w.y, max(e.c.w, e.c.h) / 200, wallDepth(e.ppm)), x = (w.x - e.cx) / e.ppm, z = (w.y - e.cy) / e.ppm;
    let best = null;
    if (q) {
      const l = hypot(q.b[0] - q.a[0], q.b[1] - q.a[1]), dx = (q.b[0] - q.a[0]) / l, dz = (q.b[1] - q.a[1]) / l;
      for (const W of e.waende) {
        const u = (x - W.p[0]) * W.d[0] + (z - W.p[1]) * W.d[1], a = abs((x - W.p[0]) * W.n[0] + (z - W.p[1]) * W.n[1]);
        if (abs(W.d[0] * dx + W.d[1] * dz) > 0.9 && u > -0.4 && u < W.l + 0.4 && a < 1 && (!best || a < best.a)) best = { W, u, a };
      }
    }
    if (!best) { ohne++; return; }
    const W = best.W, b = min(w.b, W.l - 0.1), m = max(b / 2 + 0.05, min(W.l - b / 2 - 0.05, best.u)), u0 = m - b / 2, u1 = m + b / 2, y0 = W.y0 + w.u;
    const y1 = min(y0 + w.h, min(obenBei(W, u0), obenBei(W, u1)) - 0.08);
    if (y1 - y0 < 0.35 || b < 0.25) { dach2++; return; }
    if (W.fenster.some((f) => u0 < f.u1 + 0.02 && u1 > f.u0 - 0.02 && y0 < f.y1 && y1 > f.y0)) { ueber++; return; }
    W.fenster.push({ i, k: w.k, u0, u1, y0, y1 });
  });
  const zahl = (n) => (n === 1 ? "1 Fenster liegt" : `${n} Fenster liegen`);
  if (ohne) warn.push(`${e.name}: ${zahl(ohne)} auf keiner Außenwand.`);
  if (dach2) warn.push(`${e.name}: ${zahl(dach2)} über der Traufe und ${dach2 === 1 ? "passt" : "passen"} nicht auf die Wand. Als Dachfenster oder Gaube setzen oder die Traufe erhöhen.`);
  if (ueber) warn.push(`${e.name}: ${zahl(ueber)} auf einem anderen.`);
}
/** Dachfläche an einem Ort, die oberste: { f, y } (Oberseite) oder null */
function dachBei(H, x, z) {
  let best = null;
  for (const f of H.flaechen) if (inside(f.poly, x, z)) { const y = f.a * x + f.b * z + f.c; if (!best || y > best.y) best = { f, y }; }
  return best && { f: best.f, y: best.y + DACH_D / achsen(best.f).k };
}
/** Module eines PV-Felds, die ganz auf der Dachfläche liegen und nichts überdecken: Mitten [x, y, z], dazu Achsen und Maße */
function module(H, q, teile) {
  const o = dachBei(H, q.x, q.y);
  if (!o) return null;
  const A = achsen(o.f), [b, h] = q.quer ? [MODUL[1], MODUL[0]] : MODUL, s = MODUL[2], out = [];
  // gleiche Ebene genügt: Flachdächer und Flügel sind in mehrere Flächen zerlegt
  const eben = (x, z) => { const d = dachBei(H, x, z); return !!d && ["a", "b", "c"].every((k) => abs(d.f[k] - o.f[k]) < 1e-3); };
  const ort = (u, v) => [q.x + A.quer[0] * u + A.auf[0] * v, q.y + A.quer[2] * u + A.auf[2] * v];
  const stoert = teile.map((t) => { const dx = t.x - q.x, dz = t.y - q.y, hx = A.auf[0] / A.k, hz = A.auf[2] / A.k; return { u: dx * A.quer[0] + dz * A.quer[2], v: (dx * hx + dz * hz) / (A.g < 0.01 ? 1 : A.k), b: t.b / 2 + 0.1, h: (t.k === "gaube" ? 1.5 : 0.5) * t.h + 0.1, g: t.k === "gaube" }; });
  for (let r = 0; r < q.reihen; r++) for (let c = 0; c < q.spalten; c++) {
    const u = (c - (q.spalten - 1) / 2) * (b + s), v = (r - (q.reihen - 1) / 2) * (h + (A.g < 0.02 ? 0.45 : s));
    const auf = [[-1, -1], [1, -1], [1, 1], [-1, 1]].every(([i, j]) => eben(...ort(u + (i * b) / 2, v + (j * h) / 2)));
    if (!auf || stoert.some((t) => abs(u - t.u) < b / 2 + t.b && abs(v - t.v - (t.g ? t.h / 2 : 0)) < h / 2 + t.h)) continue;
    const [x, z] = ort(u, v);
    out.push([x, o.f.a * x + o.f.b * z + o.f.c + DACH_D / A.k, z]);
  }
  return { orte: out, A, b, h };
}
/** Ecken eines Anbaus bzw. Autos im Plan */
const ecken = (q) => { const r = ((q.r || 0) * PI) / 180, c = cos(r), s = sin(r); return [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([i, j]) => { const u = (i * q.b) / 2, v = (j * q.t) / 2; return [q.x + u * c + v * s, q.y - u * s + v * c]; }); };
/** Anbau bündig ans Haus legen, wenn eine seiner Seiten höchstens 0,5 m von einer Wand entfernt ist */
function raste(H, q) {
  const E = ecken(q), P = H.etagen[0].waende;
  let best = null;
  for (const w of P) {
    const n = E.map((e) => (e[0] - w.p[0]) * w.n[0] + (e[1] - w.p[1]) * w.n[1]), u = E.map((e) => (e[0] - w.p[0]) * w.d[0] + (e[1] - w.p[1]) * w.d[1]), a = min(...n), i = n.indexOf(a);
    // Seite parallel zur Wand und neben ihr
    if (n.filter((v) => v - a < 0.02).length < 2 || abs(a) > 0.5 || max(...u) < 0.1 || min(...u) > w.l - 0.1) continue;
    if (!best || abs(a) < abs(best.a)) best = { a, w, i };
  }
  return best ? { ...q, x: q.x - best.w.n[0] * best.a, y: q.y - best.w.n[1] * best.a } : q;
}

/* ------------------------------------------------------------------------ */
/*  Foto: Kamera aus gesetzten Punkten                                       */
/* ------------------------------------------------------------------------ */
/** Merkpunkte am Haus: { k, name, x, z, c, T, N } mit y = c + T·Traufe + N·tan(Neigung), damit sich beides aus dem Foto schätzen lässt */
function punkte(H) {
  const out = [], P = H.etagen[H.etagen.length - 1].umrisse[0], pult = H.form === "pult";
  P.slice(0, 12).forEach(([x, z], i) => {
    out.push({ k: `b${i}`, name: "Hausecke am Boden", x, z, c: 0, T: 0, N: 0 });
    const f = H.flaechen[0], N = pult && H.t ? (f.a * x + f.b * z + f.c - H.traufe) / H.t : 0;
    out.push({ k: `t${i}`, name: "Hausecke oben an der Wand", x, z, c: 0, T: 1, N });
  });
  const first = new Map(), T = H.teile[0];
  if (T) for (const f of H.flaechen) for (const [x, z] of f.poly) {
    const y = f.a * x + f.b * z + f.c, hoch = H.traufe + (H.t * min(T.quer ? T.x1 - T.x0 : T.z1 - T.z0, H.form === "walm" ? (T.quer ? T.z1 - T.z0 : T.x1 - T.x0) : 1e9)) / 2;
    if (abs(y - hoch) < 0.05) first.set(`${x.toFixed(1)}|${z.toFixed(1)}`, [x, z]);
  }
  [...first.values()].sort((a, b) => a[0] + a[1] - b[0] - b[1]).slice(0, 2).forEach(([x, z], i) => out.push({ k: `f${i}`, name: "Ende vom First", x, z, c: DACH_D * hypot(1, H.t), T: 1, N: H.t ? (H.hoehe(x, z) - H.traufe) / H.t : 0 }));
  return out;
}
const hoeheVon = (q, traufe, t) => q.c + q.T * traufe + q.N * t;
/** Drehung der Kamera als Spalten (rechts, oben, hinten); cam = [x, y, z, Drehung um y, Neigung, Rollen, Bildwinkel senkrecht] */
function kameraAchsen(cam) {
  const [cy, sy, cp, sp, cr, sr] = [cos(cam[3]), sin(cam[3]), cos(cam[4]), sin(cam[4]), cos(cam[5]), sin(cam[5])];
  return [[cy * cr + sy * sp * sr, cp * sr, -sy * cr + cy * sp * sr], [-cy * sr + sy * sp * cr, cp * cr, sy * sr + cy * sp * cr], [sy * cp, -sp, cy * cp]];
}
/** Punkt im Bild, [0…1, 0…1] von links oben, dritter Wert = Abstand vor der Kamera; ar = Breite/Höhe */
function abbilden(cam, ar, x, y, z) {
  const A = kameraAchsen(cam), d = [x - cam[0], y - cam[1], z - cam[2]], dot = (v) => v[0] * d[0] + v[1] * d[1] + v[2] * d[2], w = -dot(A[2]), k = 1 / (2 * tan(cam[6] / 2) * max(w, 0.05));
  return [0.5 + (dot(A[0]) * k) / ar, 0.5 - dot(A[1]) * k, w];
}
/** Sehstrahl zu einer Bildstelle */
function strahl(cam, ar, sx, sy) {
  const A = kameraAchsen(cam), k = 2 * tan(cam[6] / 2), u = (sx - 0.5) * k * ar, v = (0.5 - sy) * k, d = [0, 1, 2].map((i) => A[0][i] * u + A[1][i] * v - A[2][i]);
  return { o: cam.slice(0, 3), d };
}
/** Üblicher Bildwinkel einer Handykamera (26 mm Kleinbild), senkrecht */
const bildwinkel = (ar) => 2 * atan((ar >= 1 ? 18 / ar : 18 * 4 / 3) / 26);
/** Lösung eines kleinen Gleichungssystems (Gauß mit Zeilentausch) */
function loese(M, v) {
  const n = v.length, A = M.map((z, i) => [...z, v[i]]);
  for (let i = 0; i < n; i++) {
    let p = i; for (let j = i + 1; j < n; j++) if (abs(A[j][i]) > abs(A[p][i])) p = j;
    [A[i], A[p]] = [A[p], A[i]];
    if (abs(A[i][i]) < 1e-14) return null;
    for (let j = i + 1; j < n; j++) { const f = A[j][i] / A[i][i]; for (let k = i; k <= n; k++) A[j][k] -= f * A[i][k]; }
  }
  const x = Array(n).fill(0);
  for (let i = n - 1; i >= 0; i--) { x[i] = A[i][n]; for (let k = i + 1; k < n; k++) x[i] -= A[i][k] * x[k]; x[i] /= A[i][i]; }
  return x;
}
/** Kamera (und mit `mass` auch Traufe und Neigung) so bestimmen, dass die Merkpunkte auf den gesetzten Bildstellen liegen
 *  (Levenberg-Marquardt). pts = { k: [x, y] } in Promille. Antwort { cam, fehler (Promille der Bildhöhe), traufe, neigung }. */
function loeseKamera(H, P, pts, ar, start, mass) {
  const L = P.filter((q) => pts[q.k]), f0 = bildwinkel(ar), ziel = [(H.box[0] + H.box[2]) / 2, H.spitze / 2, (H.box[1] + H.box[3]) / 2];
  if (!L.length) return null;
  const rest = (v) => {
    const r = [], T = mass ? v[7] : H.traufe, t = mass ? v[8] : H.t;
    for (const q of L) {
      const [x, y, w] = abbilden(v, ar, q.x, hoeheVon(q, T, t), q.z), [a, b] = pts[q.k];
      r.push((x - a / 1000) * ar, y - b / 1000); if (w < 0.5) r.push(0.5 - w);
    }
    // schwache Annahmen, damit auch wenige Punkte eine vernünftige Lage ergeben: gerade gehalten, Handykamera, Augenhöhe
    r.push(0.02 * v[5], 0.012 * (v[6] - f0), 0.0006 * (v[1] - 1.7));
    if (L.length < 4 && start) for (let i = 0; i < 6; i++) r.push((i < 3 ? 0.002 : 0.02) * (v[i] - start[i]));
    if (mass) r.push(0.0006 * (v[7] - H.traufe), 0.003 * (v[8] - H.t));
    return r;
  };
  const summe = (r) => r.reduce((s, q) => s + q * q, 0);
  const lauf = (v0) => {
    let v = [...v0], r = rest(v), e = summe(r), la = 1e-3;
    for (let n = 0; n < 80; n++) {
      const J = v.map((x, i) => { const h = 1e-5 * max(1, abs(x)), w = [...v]; w[i] += h; const q = rest(w); return q.length === r.length ? q.map((y, k) => (y - r[k]) / h) : r.map(() => 0); });
      const JJ = J.map((a) => J.map((b) => a.reduce((s, y, k) => s + y * b[k], 0))), g = J.map((a) => -a.reduce((s, y, k) => s + y * r[k], 0));
      const dx = loese(JJ.map((z, i) => z.map((y, k) => (i === k ? y * (1 + la) + 1e-12 : y))), g);
      const w = dx && v.map((x, i) => x + dx[i]);
      const ok = w && w[6] > 0.15 && w[6] < 2.2 && abs(w[4]) < 1.5, q = ok ? rest(w) : null, f = q ? summe(q) : Infinity;
      if (f < e) { const fertig = e - f < 1e-12; v = w; r = q; e = f; la = max(1e-9, la / 4); if (fertig) break; } else { la *= 5; if (la > 1e8) break; }
    }
    return { v, e };
  };
  const mehr = mass ? [H.traufe, H.t] : [], starts = start ? [[...start, ...mehr]] : [];
  if (!start || L.length >= 4) for (let i = 0; i < 12; i++) for (const d of [12, 24]) {
    const w = (i * PI) / 6, r = d + hypot(H.box[2] - H.box[0], H.box[3] - H.box[1]) / 3;
    starts.push([ziel[0] + sin(w) * r, 1.7, ziel[2] + cos(w) * r, w, atan((ziel[1] - 1.7) / r), 0, f0, ...mehr]);
  }
  const best = starts.map(lauf).filter((x) => Number.isFinite(x.e)).sort((a, b) => a.e - b.e)[0];
  if (!best) return null;
  const v = best.v, T = mass ? v[7] : H.traufe, t = mass ? v[8] : H.t;
  const fehler = Math.sqrt(L.reduce((s, q) => { const [x, y] = abbilden(v, ar, q.x, hoeheVon(q, T, t), q.z), [a, b] = pts[q.k]; return s + ((x - a / 1000) * ar) ** 2 + (y - b / 1000) ** 2; }, 0) / L.length) * 1000;
  return { cam: v.slice(0, 7), fehler, traufe: T, neigung: (atan(t) * 180) / PI };
}
/** Anfangslage für ein neues Foto: schräg von der Straße aus auf Augenhöhe */
function startKamera(H, seite, ar) {
  const w = { u: 0, r: PI / 2, o: PI, l: -PI / 2 }[seite] + 0.5, f = bildwinkel(ar), g = hypot(H.box[2] - H.box[0], H.box[3] - H.box[1]), r = max(12, (g * 0.75) / tan(min(f, 2 * atan(tan(f / 2) * ar)) / 2));
  return [sin(w) * r, 1.7, cos(w) * r, w, atan((H.spitze / 2 - 1.7) / r), 0, f];
}
/** Vorderste Wand auf einem Strahl: { e (Etage), w (Wand), u, y } oder null */
function wandTreffer(H, { o, d }) {
  let best = null;
  for (const e of H.etagen) for (const w of e.waende) {
    const v = d[0] * w.n[0] + d[2] * w.n[1];
    if (v >= -1e-6) continue;
    const t = ((w.p[0] - o[0]) * w.n[0] + (w.p[1] - o[2]) * w.n[1]) / v, u = (o[0] + d[0] * t - w.p[0]) * w.d[0] + (o[2] + d[2] * t - w.p[1]) * w.d[1], y = o[1] + d[1] * t;
    if (t > 0 && u >= 0 && u <= w.l && y >= w.y0 - (e === H.etagen[0] ? w.y0 : 0) && y <= obenBei(w, u) && (!best || t < best.t)) best = { t, e, w, u, y };
  }
  return best;
}
/** Stelle auf der Ebene einer Wand */
function aufWand(w, { o, d }) {
  const v = d[0] * w.n[0] + d[2] * w.n[1], t = ((w.p[0] - o[0]) * w.n[0] + (w.p[1] - o[2]) * w.n[1]) / (v || -1e-9);
  return { u: (o[0] + d[0] * t - w.p[0]) * w.d[0] + (o[2] + d[2] * t - w.p[1]) * w.d[1], y: o[1] + d[1] * t };
}
/** Fenster des Grundrisses aus einer Lage auf der Wand: { x, y } im Plan, an die gezeichnete Außenwand gelegt; null, wenn dort keine ist */
function fensterOrt(e, w, u, b) {
  const x = w.p[0] + w.d[0] * u, z = w.p[1] + w.d[1] * u, M = max(e.c.w, e.c.h), q = snapWin(e.rooms, x * e.ppm + e.cx, z * e.ppm + e.cy, b, e.ppm, max(M / 60, e.ppm));
  return q && { x: q[0], y: q[1] };
}
/** Von der KI im Foto umrahmte Fenster auf die Wände übertragen (nur Fotos mit bekannter Kamera): neue Fenster je Etage, ohne schon vorhandene */
function fensterAusFoto(H, fotos, liste) {
  const out = [], r2 = (v) => Math.round(v * 100) / 100;
  for (const q of liste) {
    const f = fotos[q.foto];
    if (!f || !f.cam) continue;
    const ar = f.w / f.h, [x0, y0, x1, y1] = q.box.map((v) => v / 1000), S = (x, y) => strahl(f.cam, ar, x, y), T = wandTreffer(H, S((x0 + x1) / 2, (y0 + y1) / 2));
    if (!T) continue;
    const my = (y0 + y1) / 2, mx = (x0 + x1) / 2, a = aufWand(T.w, S(x0, my)).u, b = aufWand(T.w, S(x1, my)).u, o = aufWand(T.w, S(mx, y0)).y, u = aufWand(T.w, S(mx, y1)).y;
    const [u0, u1] = [min(a, b), max(a, b)];
    if (u1 - u0 < 0.3 || u1 - u0 > 6 || o - u < 0.3 || o - u > 4) continue;
    if (T.w.fenster.some((w) => u0 < w.u1 && u1 > w.u0 && u < w.y1 && o > w.y0) || out.some((w) => w.w === T.w && u0 < w.u1 && u1 > w.u0 && u < w.o && o > w.u)) continue;
    const B = r2(u1 - u0), ort = fensterOrt(T.e, T.w, (u0 + u1) / 2, B);
    if (ort) out.push({ w: T.w, u0, u1, u, o, floor: T.e.id, name: T.e.name, win: { ...ort, k: q.k, b: B, h: r2(o - u), u: q.k === "fenster" ? r2(max(0, min(4, u - T.w.y0))) : 0 } });
  }
  return out.map(({ floor, name, win }) => ({ floor, name, win }));
}

export { abbilden, abstand, achsen, ANBAUTEN, baueHaus, box, DECKE, DACH_D, dachBei, dachForm, ecken, fensterAusFoto, fensterOrt, flaeche2, grundflaeche, hoeheVon, loeseKamera, module, obenBei, punkte, raste, startKamera, strahl, TEILE, umrisse, versetze, wandTreffer, aufWand, zerlege };
