/* Haus Visualisierung – Hausbaukasten, 3D-Modell: baut aus der Rechnung in hausbau-form.js die Szene (Haus, Dach, Anbauten, Garten,
 * Autos) und zeigt sie als drehbare Vorschau oder mit der Kamera eines Fotos. three.js liegt unter vendor/three und wird erst mit
 * diesem Modul geladen (ladeAnsicht). Gezeichnet wird nur bei Bedarf (zeichne), nicht laufend.
 * Wählbare Teile tragen userData.wahl = { art: "fenster"|"teile"|"pv"|"anbauten"|"autos", i, floor? }. */

import { FRONTEND } from "./version.js";
import { achsen, DACH_D, dachBei, ecken, flaeche2, module, versetze } from "./hausbau-form.js";

const { abs, ceil, cos, hypot, max, min, PI, sin, sqrt, tan } = Math;
let T = null;                       // three.js, nach dem Laden
let saat = 7;
const rnd = () => { saat = (Math.imul(saat, 1664525) + 1013904223) >>> 0; return saat / 4294967296; };
const zw = (a, b) => a + (b - a) * rnd();
const rgb = (c, streu = 0) => { const f = new T.Color(c); if (streu) f.multiplyScalar(1 + zw(-streu, streu)); return [f.r, f.g, f.b]; };
/** Umriss des Autos von der Seite je Typ: Länge, Breite, Höhe, Dachlinie als Anteile [von vorn, Höhe] */
const AUTO = {
  klein: [3.8, 1.72, 1.5, [[0, 0.34], [0.02, 0.5], [0.2, 0.62], [0.36, 0.97], [0.5, 1], [0.86, 0.95], [0.98, 0.6], [1, 0.36]]],
  kombi: [4.7, 1.84, 1.47, [[0, 0.32], [0.02, 0.48], [0.24, 0.62], [0.4, 0.97], [0.52, 1], [0.88, 0.93], [0.985, 0.62], [1, 0.36]]],
  suv: [4.6, 1.9, 1.68, [[0, 0.36], [0.015, 0.54], [0.23, 0.66], [0.36, 0.97], [0.48, 1], [0.9, 0.96], [0.985, 0.62], [1, 0.36]]],
};
const autoMass = (typ) => ({ b: AUTO[typ][1], t: AUTO[typ][0] });

/* ------------------------------------------------------------------------ */
/*  Netze sammeln: je Werkstoff ein großes statt vieler kleiner              */
/* ------------------------------------------------------------------------ */
class Bau {
  constructor() { this.m = new Map(); this.lage = null; }
  add(mat, geo, mx, col = [1, 1, 1]) {
    const g = geo.index ? geo.toNonIndexed() : geo;
    if (mx) g.applyMatrix4(mx);
    if (this.lage) g.applyMatrix4(this.lage);
    let t = this.m.get(mat);
    if (!t) this.m.set(mat, t = { p: [], n: [], u: [], c: [] });
    const P = g.attributes.position.array, N = g.attributes.normal.array, U = g.attributes.uv ? g.attributes.uv.array : null;
    for (let i = 0; i < P.length; i++) { t.p.push(P[i]); t.n.push(N[i]); }
    for (let i = 0; i < P.length / 3; i++) { t.u.push(U ? U[2 * i] : 0, U ? U[2 * i + 1] : 0); t.c.push(col[0], col[1], col[2]); }
  }
  /** Ebenes Vieleck in Dreiecken [[a, b, c], …] der Punkte, Normale aus der Reihenfolge */
  netz(mat, pts, drei, uv, col) {
    const p = [], u = [];
    for (const d of drei) for (const i of d) { p.push(...pts[i]); u.push(...(uv ? uv[i] : [pts[i][0], pts[i][2]])); }
    const g = new T.BufferGeometry();
    g.setAttribute("position", new T.BufferAttribute(new Float32Array(p), 3)); g.setAttribute("uv", new T.BufferAttribute(new Float32Array(u), 2));
    g.computeVertexNormals(); this.add(mat, g, null, col);
  }
  eck(mat, a, b, c, d, col, uv) { this.netz(mat, [a, b, c, d], [[0, 1, 2], [0, 2, 3]], uv, col); }
  /** Quader: Mitte der Unterseite, Maße; UV in Metern */
  box(mat, x, y, z, w, h, d, col, dreh = 0) {
    const g = new T.BoxGeometry(w, h, d), P = g.attributes.position, N = g.attributes.normal, U = g.attributes.uv;
    for (let i = 0; i < P.count; i++) U.setXY(i, abs(N.getX(i)) > 0.5 ? P.getZ(i) : P.getX(i), abs(N.getY(i)) > 0.5 ? P.getZ(i) : P.getY(i) + h / 2);
    this.add(mat, g, new T.Matrix4().makeRotationY(dreh).setPosition(x, y + h / 2, z), col);
  }
  rohr(mat, a, b, r, col, r2 = r, n = 12) {
    const A = new T.Vector3(...a), d = new T.Vector3(...b).sub(A), l = d.length();
    if (l < 1e-4) return;
    this.add(mat, new T.CylinderGeometry(r2, r, l, n), new T.Matrix4().compose(A.addScaledVector(d, 0.5), new T.Quaternion().setFromUnitVectors(new T.Vector3(0, 1, 0), d.normalize()), new T.Vector3(1, 1, 1)), col);
  }
  /** Seitenprofil (Punkte [z, y]) quer zur x-Achse mit der Breite b */
  profil(mat, pts, b, col, x = 0) {
    const s = new T.Shape(pts.map(([z, y]) => new T.Vector2(-z, y)));
    this.add(mat, new T.ExtrudeGeometry(s, { depth: b, bevelEnabled: false }), new T.Matrix4().makeRotationY(PI / 2).setPosition(x - b / 2, 0, 0), col);
  }
  laub(M, x, y, z, rx, ry, rz, n, gr, farbe) {
    this.add(M.farbig, new T.IcosahedronGeometry(1, 1), new T.Matrix4().makeScale(rx * 0.78, ry * 0.78, rz * 0.78).setPosition(x, y, z), rgb(farbe).map((v) => v * 0.35));
    for (let i = 0; i < n; i++) {
      const v = zw(-0.8, 1), a = rnd() * 2 * PI, q = sqrt(1 - v * v), f = zw(0.74, 1.06);
      this.blatt(M, [x + q * cos(a) * rx * f, y + v * ry * f, z + q * sin(a) * rz * f], gr * zw(0.7, 1.3), rgb(farbe, 0.3));
    }
  }
  blatt(M, p, g, col) {
    const a = new T.Vector3(zw(-1, 1), zw(-1, 1), zw(-1, 1)).normalize().multiplyScalar(g), b = new T.Vector3(zw(-1, 1), zw(-0.4, 1), zw(-1, 1)).cross(a).normalize().multiplyScalar(g * 0.5);
    this.eck(M.blatt, [p[0] - a.x, p[1] - a.y, p[2] - a.z], [p[0] - b.x, p[1] - b.y, p[2] - b.z], [p[0] + a.x, p[1] + a.y, p[2] + a.z], [p[0] + b.x, p[1] + b.y, p[2] + b.z], col);
  }
  gruppe(wahl) {
    const g = new T.Group();
    for (const [mat, t] of this.m) {
      const geo = new T.BufferGeometry();
      for (const [k, a, s] of [["position", t.p, 3], ["normal", t.n, 3], ["uv", t.u, 2], ["color", t.c, 3]]) geo.setAttribute(k, new T.BufferAttribute(new Float32Array(a), s));
      const m = new T.Mesh(geo, mat); m.castShadow = !mat.transparent; m.receiveShadow = true; g.add(m);
    }
    if (wahl) g.userData.wahl = wahl;
    return g;
  }
}

/* ------------------------------------------------------------------------ */
/*  Werkstoffe                                                               */
/* ------------------------------------------------------------------------ */
/** Muster als Leinwand, wiederholt alle `m` Meter; dient als Farbe und als Relief */
function muster(px, m, malen) {
  const c = document.createElement("canvas"); c.width = px[0]; c.height = px[1];
  malen(c.getContext("2d"), px[0], px[1]);
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = 8; t.repeat.set(1 / m[0], 1 / m[1]);
  return t;
}
const grau = (v) => `rgb(${v | 0},${v | 0},${v | 0})`;
const MUSTER = {
  putz: () => muster([256, 256], [1.2, 1.2], (g, w, h) => { g.fillStyle = grau(245); g.fillRect(0, 0, w, h); for (let i = 0; i < 9000; i++) { g.fillStyle = grau(zw(228, 255)); g.fillRect(rnd() * w, rnd() * h, 2, 2); } }),
  // 2 Steine × 4 Schichten: Läuferverband, 25 × 7,7 cm mit Fuge
  klinker: () => muster([512, 308], [1, 0.616], (g, w, h) => { g.fillStyle = grau(196); g.fillRect(0, 0, w, h); for (let r = 0; r < 8; r++) for (let i = -1; i < 4; i++) { const v = zw(205, 255); g.fillStyle = grau(v); g.fillRect(i * 128 + (r % 2) * 64 + 3, r * 38.5 + 3, 122, 32.5); } }),
  holz: () => muster([512, 256], [1.12, 1.6], (g, w, h) => { for (let i = 0; i < 8; i++) { g.fillStyle = grau(zw(205, 250)); g.fillRect(i * 64, 0, 64, h); for (let k = 0; k < 9; k++) { g.fillStyle = `rgba(60,40,20,${zw(0.03, 0.1)})`; g.fillRect(i * 64 + rnd() * 60, 0, 1.5, h); } g.fillStyle = grau(70); g.fillRect(i * 64, 0, 4, h); } }),
  ziegel: () => muster([256, 256], [0.6, 0.68], (g, w, h) => { for (let r = 0; r < 2; r++) for (let i = 0; i < 2; i++) { const v = zw(200, 235), x = i * 128, y = r * 128, q = g.createLinearGradient(x, 0, x + 128, 0); q.addColorStop(0, grau(v * 0.78)); q.addColorStop(0.35, grau(v)); q.addColorStop(0.6, grau(min(255, v * 1.12))); q.addColorStop(0.9, grau(v * 0.9)); q.addColorStop(1, grau(v * 0.5)); g.fillStyle = q; g.fillRect(x, y, 128, 128); const s = g.createLinearGradient(0, y, 0, y + 128); s.addColorStop(0, "rgba(0,0,0,.0)"); s.addColorStop(0.86, "rgba(0,0,0,.05)"); s.addColorStop(1, "rgba(0,0,0,.6)"); g.fillStyle = s; g.fillRect(x, y, 128, 128); } }),
  platten: () => muster([256, 256], [0.6, 0.6], (g, w, h) => { for (let r = 0; r < 2; r++) for (let i = -1; i < 2; i++) { g.fillStyle = grau(zw(205, 245)); g.fillRect(i * 128 + r * 64, r * 128, 128, 128); g.fillStyle = grau(110); g.fillRect(i * 128 + r * 64, r * 128, 2, 128); g.fillRect(i * 128 + r * 64, r * 128 + 123, 128, 5); } }),
  blech: () => muster([256, 64], [0.55, 1], (g, w, h) => { g.fillStyle = grau(225); g.fillRect(0, 0, w, h); g.fillStyle = grau(255); g.fillRect(0, 0, 9, h); g.fillStyle = grau(120); g.fillRect(9, 0, 7, h); }),
  pv: () => muster([192, 288], [1, 1], (g, w, h) => { g.fillStyle = "#0c1424"; g.fillRect(0, 0, w, h); for (let y = 0; y < 10; y++) for (let x = 0; x < 6; x++) { g.fillStyle = `rgb(${zw(14, 20) | 0},${zw(28, 36) | 0},${zw(62, 74) | 0})`; g.fillRect(6 + x * 30, 6 + y * 27.6, 28.5, 26); } }),
};
const muster0 = new Map();
const tex = (k) => { if (!muster0.has(k)) muster0.set(k, MUSTER[k]()); return muster0.get(k); };

function werkstoffe(D) {
  const C = D.farben, s = (o) => new T.MeshStandardMaterial({ roughness: 0.8, vertexColors: true, ...o }), dach = { ziegel: 1.6, platten: 0.8, blech: 1.2 }[D.eindeckung];
  return {
    fassade: s({ color: C.fassade, map: tex(D.fassade), bumpMap: tex(D.fassade), bumpScale: D.fassade === "putz" ? 0.4 : 1.2, roughness: 0.94 }),
    dach: s({ color: C.dach, map: tex(D.eindeckung), bumpMap: tex(D.eindeckung), bumpScale: dach * 2, roughness: D.eindeckung === "blech" ? 0.45 : 0.75, metalness: D.eindeckung === "blech" ? 0.35 : 0 }),
    first: s({ color: C.dach, roughness: 0.7 }), rahmen: s({ color: C.rahmen, roughness: 0.45 }), tuer: s({ color: C.tuer, roughness: 0.5 }), tor: s({ color: C.tor, roughness: 0.5 }), sockel: s({ color: C.sockel, roughness: 0.95 }),
    weiss: s({ color: "#eceae5", roughness: 0.7 }), metall: s({ color: "#9ea3a7", roughness: 0.35, metalness: 0.8 }), dunkel: s({ color: "#22252a", roughness: 0.5 }), innen: s({ color: "#4a4844", roughness: 1 }),
    glas: s({ color: "#5f7688", roughness: 0.06, metalness: 0.55, transparent: true, opacity: 0.72 }), klar: s({ color: "#b9cbd6", roughness: 0.08, metalness: 0.2, transparent: true, opacity: 0.35, side: T.DoubleSide }),
    pv: s({ map: tex("pv"), roughness: 0.22, metalness: 0.3 }), farbig: s({ roughness: 0.9 }), lack: s({ roughness: 0.28, metalness: 0.35 }), blatt: s({ side: T.DoubleSide, roughness: 0.75 }), boden: s({ roughness: 1 }), holzbau: s({ color: "#9b7550", roughness: 0.75 }),
  };
}

/* ------------------------------------------------------------------------ */
/*  Haus                                                                     */
/* ------------------------------------------------------------------------ */
/** Lage einer Wand: x von links nach rechts (von außen), y nach oben, z nach außen */
const wandLage = (w) => new T.Matrix4().makeBasis(new T.Vector3(w.d[0], 0, w.d[1]), new T.Vector3(0, 1, 0), new T.Vector3(w.n[0], 0, w.n[1])).setPosition(w.p[0], 0, w.p[1]);
const dreiecke = (P) => T.ShapeUtils.triangulateShape(P.map(([x, z]) => new T.Vector2(x, z)), []);

/** Schmale Enden einer Wand weglassen: Sie lägen an der Hausecke genau in der Fläche der Nachbarwand und flimmerten */
function ohneStirn(geo, l) {
  const g = geo.index ? geo.toNonIndexed() : geo, P = g.attributes.position, da = [];
  for (let i = 0; i < P.count; i += 3) if (![0, l].some((x) => [0, 1, 2].every((k) => abs(P.getX(i + k) - x) < 1e-4))) da.push(i, i + 1, i + 2);
  g.setIndex(da);
  return g;
}
/** Fenster bzw. Tür mit Rahmen und Glas in einer Öffnung; Ebene der Wand = z 0 */
function oeffnung(b, M, f) {
  const w = f.u1 - f.u0, x = (f.u0 + f.u1) / 2, h = f.y1 - f.y0, t = 0.075, z = -0.13;
  b.box(M.innen, x, f.y0, -0.42, w + 0.3, h, 0.02);
  if (f.k === "tor") {
    const n = max(2, Math.round(h / 0.45));
    for (let i = 0; i < n; i++) b.box(M.tor, x, f.y0 + (i * h) / n, -0.14, w, h / n - 0.015, 0.06);
    b.box(M.dunkel, x, f.y0, -0.19, w, h, 0.03);
    return;
  }
  const rahmen = (x0, x1, y0, y1) => { b.box(M.rahmen, x0 + t / 2, y0, z, t, y1 - y0, 0.09); b.box(M.rahmen, x1 - t / 2, y0, z, t, y1 - y0, 0.09); b.box(M.rahmen, (x0 + x1) / 2, y0, z, x1 - x0 - 2 * t, t, 0.09); b.box(M.rahmen, (x0 + x1) / 2, y1 - t, z, x1 - x0 - 2 * t, t, 0.09); };
  if (f.k === "haustuer") {
    const tb = min(w, 1.1), l = f.u0;
    b.box(M.rahmen, x, f.y0, -0.16, w, h, 0.05); b.box(M.tuer, l + tb / 2, f.y0 + 0.03, -0.12, tb - 0.1, h - 0.08, 0.06);
    b.box(M.glas, l + tb * 0.3, f.y0 + h * 0.3, -0.088, 0.14, h * 0.55, 0.01); b.rohr(M.metall, [l + tb - 0.16, f.y0 + 0.75, -0.05], [l + tb - 0.16, f.y0 + 1.45, -0.05], 0.017);
    if (w > 1.45) b.box(M.glas, (l + tb + f.u1) / 2, f.y0 + 0.08, -0.128, f.u1 - l - tb - 0.1, h - 0.16, 0.02);
    b.box(M.sockel, x, max(0, f.y0 - 0.17), 0.45, w + 0.5, 0.17, 0.9);
    return;
  }
  const n = f.k === "bodentief" ? max(1, Math.round(w / 1.1)) : max(1, Math.round(w / 0.95));
  for (let i = 0; i < n; i++) rahmen(f.u0 + (i * w) / n, f.u0 + ((i + 1) * w) / n, f.y0, f.y1);
  b.eck(M.glas, [f.u0, f.y0, z], [f.u1, f.y0, z], [f.u1, f.y1, z], [f.u0, f.y1, z]);
  for (const s of [f.u0 + w * 0.1, f.u1 - w * 0.1]) b.box(M.weiss, s, f.y0, -0.33, w * 0.2, h, 0.02);
  if (f.k === "fenster") b.box(M.metall, x, f.y0 - 0.035, -0.02, w + 0.06, 0.035, 0.22);
}
/** Dachstück als Platte: Oberseite mit Eindeckung (UV entlang der Traufe und die Schräge hoch), Rand und Unterseite */
function platte(b, f, mat, rand, dicke) {
  const P = flaeche2(f.poly) > 0 ? f.poly : [...f.poly].reverse(), A = achsen(f), d = dicke / A.k, y = ([x, z]) => f.a * x + f.b * z + f.c, tri = dreiecke(P);
  const o = P.map((q) => [q[0], y(q) + d, q[1]]), u = P.map((q) => [q[0], y(q), q[1]]), uv = o.map((q) => [q[0] * A.quer[0] + q[1] * A.quer[1] + q[2] * A.quer[2], q[0] * A.auf[0] + q[1] * A.auf[1] + q[2] * A.auf[2]]);
  // Reihenfolge so, dass die Oberseite nach oben zeigt
  const hoch = tri.map(([i, j, k]) => { const s = (P[j][0] - P[i][0]) * (P[k][1] - P[i][1]) - (P[k][0] - P[i][0]) * (P[j][1] - P[i][1]); return s > 0 ? [i, k, j] : [i, j, k]; });
  b.netz(mat, o, hoch, uv); b.netz(rand, u, hoch.map(([i, j, k]) => [i, k, j]));
  P.forEach((_, i) => { const j = (i + 1) % P.length; b.eck(rand, u[j], u[i], o[i], o[j]); });
  return o;
}
function hausGruppe(H, D, M) {
  const g = new T.Group(), b = new Bau(), db = new Bau();
  H.etagen.forEach((e, i) => {
    for (const w of e.waende) {
      const hoch = max(...w.oben.map((q) => q[1]));
      if (hoch - w.y0 < 0.03) continue;
      const s = new T.Shape([new T.Vector2(0, w.y0), new T.Vector2(w.l, w.y0), ...[...w.oben].reverse().map(([u, y]) => new T.Vector2(u, max(y, w.y0 + 0.001)))]);
      for (const f of w.fenster) s.holes.push(new T.Path([[f.u0, max(f.y0, w.y0 + 0.002)], [f.u0, f.y1], [f.u1, f.y1], [f.u1, max(f.y0, w.y0 + 0.002)]].map(([x, y]) => new T.Vector2(x, y))));
      b.lage = wandLage(w);
      b.add(M.fassade, ohneStirn(new T.ExtrudeGeometry(s, { depth: 0.36, bevelEnabled: false }), w.l), new T.Matrix4().makeTranslation(0, 0, -0.36));
      if (!i) b.box(M.sockel, w.l / 2, -0.3, -0.15, w.l + 0.04, w.y0 + 0.3, 0.34);
      for (const f of w.fenster) { const q = new Bau(); q.lage = b.lage; oeffnung(q, M, f); g.add(q.gruppe({ art: "fenster", i: f.i, floor: e.id })); }
      b.lage = null;
    }
    // Decke über einer Etage, die weiter vorsteht als die darüber (Dachterrasse), unter dem Dach nicht zu sehen
    if (e.y1 !== null) for (const P of e.umrisse) platte(b, { poly: versetze(P, -0.04), a: 0, b: 0, c: e.y1 - 0.13 }, M.sockel, M.weiss, 0.13);
  });
  const flach = H.form === "flach", kanten = new Map();
  for (const f of H.flaechen) {
    const o = platte(db, f, flach ? M.sockel : M.dach, M.weiss, flach ? 0.35 : DACH_D), A = achsen(f), tief = min(...o.map((q) => q[1]));
    o.forEach((p, i) => {
      const q = o[(i + 1) % o.length], key = [p, q].map((v) => v.map((x) => x.toFixed(2)).join()).sort().join("|");
      if (kanten.has(key) && !flach) b.rohr(M.first, p, q, 0.1); else kanten.set(key, 1);
      // Regenrinne an der tiefsten waagrechten Kante
      if (A.g > 0.02 && abs(p[1] - q[1]) < 0.01 && p[1] < tief + 0.02) { const x = -f.a / A.g * 0.06, z = -f.b / A.g * 0.06; b.rohr(M.metall, [p[0] + x, p[1] - 0.07, p[2] + z], [q[0] + x, q[1] - 0.07, q[2] + z], 0.065); }
    });
  }
  const dg = db.gruppe(); dg.userData.dach = true;
  g.add(b.gruppe(), dg);
  D.teile.forEach((q, i) => { const t = dachteil(H, D, M, q); if (t) { t.userData.wahl = { art: "teile", i }; g.add(t); } });
  D.pv.forEach((q, i) => {
    const m = module(H, q, D.teile);
    if (!m) return;
    const v = new Bau(), X = new T.Vector3(...m.A.quer), Y = new T.Vector3(...m.A.auf), Z = new T.Vector3(...m.A.n);
    for (const o of m.orte) {
      v.lage = new T.Matrix4().makeBasis(X, Y, Z).setPosition(...o);
      if (m.A.g < 0.02) v.lage.multiply(new T.Matrix4().makeRotationX(0.2).setPosition(0, 0, m.h * 0.1));
      v.add(M.dunkel, new T.BoxGeometry(m.b, m.h, 0.04), new T.Matrix4().makeTranslation(0, 0, 0.1));
      v.eck(M.pv, [-m.b / 2 + 0.015, -m.h / 2 + 0.015, 0.123], [m.b / 2 - 0.015, -m.h / 2 + 0.015, 0.123], [m.b / 2 - 0.015, m.h / 2 - 0.015, 0.123], [-m.b / 2 + 0.015, m.h / 2 - 0.015, 0.123], undefined, q.quer ? [[0, 0], [0, 1], [1, 1], [1, 0]] : [[0, 0], [1, 0], [1, 1], [0, 1]]);
    }
    g.add(v.gruppe({ art: "pv", i }));
  });
  return g;
}
/** Dachfenster, Gaube oder Kamin auf der Dachfläche; null neben dem Dach */
function dachteil(H, D, M, q) {
  const o = dachBei(H, q.x, q.y);
  if (!o) return null;
  const b = new Bau(), A = achsen(o.f);
  if (q.k === "fenster") {
    b.lage = new T.Matrix4().makeBasis(new T.Vector3(...A.quer), new T.Vector3(...A.auf), new T.Vector3(...A.n)).setPosition(q.x, o.y, q.y);
    const w = q.b / 2, h = q.h / 2, r = (x, y, bw, bh) => b.add(M.dunkel, new T.BoxGeometry(bw, bh, 0.14), new T.Matrix4().makeTranslation(x, y, 0.05));
    r(-w + 0.04, 0, 0.08, q.h); r(w - 0.04, 0, 0.08, q.h); r(0, -h + 0.04, q.b, 0.08); r(0, h - 0.04, q.b, 0.08);
    b.add(M.innen, new T.BoxGeometry(q.b - 0.1, q.h - 0.1, 0.02), new T.Matrix4().makeTranslation(0, 0, 0.02));
    b.eck(M.glas, [-w, -h, 0.09], [w, -h, 0.09], [w, h, 0.09], [-w, h, 0.09]);
  } else if (q.k === "kamin") {
    const oben = min(max(o.y + 0.8, H.spitze + 0.45), o.y + 2.6);
    b.box(M.first, q.x, o.y - 0.8, q.y, q.b, oben - o.y + 0.8, q.h, [0.75, 0.72, 0.7]); b.box(M.metall, q.x, oben, q.y, q.b + 0.12, 0.05, q.h + 0.12); b.rohr(M.metall, [q.x, oben, q.y], [q.x, oben + 0.25, q.y], 0.09);
  } else {
    // Gaube mit leicht geneigtem Dach: vorn die Fensterwand, hinten läuft sie ins Dach
    const n = A.g > 0.02 ? [-o.f.a / A.g, -o.f.b / A.g] : [0, 1], s = 0.09, first = max(...o.f.poly.map(([x, y]) => o.f.a * x + o.f.b * y + o.f.c));
    // höchstens so hoch, dass ihr Dach unter dem First bleibt
    const gh = A.g > s + 0.12 ? min(q.h, max(0.5, ((first - o.y - 0.1) * (A.g - s)) / A.g)) : q.h, tief = min(5, gh / max(0.12, A.g - s));
    b.lage = new T.Matrix4().makeBasis(new T.Vector3(n[1], 0, -n[0]), new T.Vector3(0, 1, 0), new T.Vector3(n[0], 0, n[1])).setPosition(q.x, o.y, q.y);
    b.profil(M.fassade, [[0, -0.35], [0, gh], [-tief, gh + s * tief], [-tief, A.g * tief - 0.35]], q.b);
    b.profil(M.dach, [[0.22, gh - s * 0.22], [0.22, gh - s * 0.22 + 0.13], [-tief - 0.2, gh + s * (tief + 0.2) + 0.13], [-tief - 0.2, gh + s * (tief + 0.2)]], q.b + 0.36);
    const f = { k: "fenster", u0: -q.b / 2 + 0.2, u1: q.b / 2 - 0.2, y0: 0.22, y1: gh - 0.15 };
    b.lage = b.lage.clone().multiply(new T.Matrix4().makeTranslation(0, 0, 0.18));
    if (f.u1 - f.u0 > 0.3 && f.y1 - f.y0 > 0.25) { const v = new Bau(); v.lage = b.lage; oeffnung(v, M, f); v.m.delete(M.innen); v.m.delete(M.weiss); for (const [k, t] of v.m) { const alt = b.m.get(k); if (alt) for (const x of "pnuc") for (const y of t[x]) alt[x].push(y); else b.m.set(k, t); } }
  }
  return b.gruppe();
}

/* ------------------------------------------------------------------------ */
/*  Anbauten, Autos, Umgebung                                                */
/* ------------------------------------------------------------------------ */
/** Dach eines Anbaus über b × t, Traufe h; vorn = +z */
function anbauDach(b, M, q, mat, ue = 0.12) {
  const B = q.b / 2 + ue, V = q.t / 2 + ue;
  if (q.dach === "sattel") { const s = 0.6, y = q.h - s * ue; platte(b, { poly: [[-B, -V], [0, -V], [0, V], [-B, V]], a: s, b: 0, c: y + s * B }, M.dach, M.weiss, 0.14); platte(b, { poly: [[0, -V], [B, -V], [B, V], [0, V]], a: -s, b: 0, c: y + s * B }, M.dach, M.weiss, 0.14); return s * q.b / 2; }
  if (q.dach === "pult") { platte(b, { poly: [[-B, -V], [B, -V], [B, V], [-B, V]], a: 0, b: -0.14, c: q.h + 0.14 * q.t / 2 }, mat, M.weiss, 0.12); return 0; }
  platte(b, { poly: [[-B, -V], [B, -V], [B, V], [-B, V]], a: 0, b: 0, c: q.h }, mat, M.weiss, 0.16);
  return 0;
}
function anbauGruppe(q, i, M) {
  const b = new Bau(), B = q.b / 2, V = q.t / 2, pult = q.dach === "pult" ? 0.14 * q.t : 0;
  if (q.k === "carport" || q.k === "terrasse") {
    const n = max(2, ceil(q.t / 3.2) + 1), glas = q.k === "terrasse", mat = glas ? M.rahmen : M.holzbau;
    for (const x of [-B + 0.1, B - 0.1]) for (let k = 0; k < n; k++) { const z = -V + 0.1 + ((q.t - 0.2) * k) / (n - 1); b.box(mat, x, 0, z, 0.12, q.h + (pult * (V - z)) / q.t, 0.12); }
    if (glas) { b.box(M.sockel, 0, 0, 0, q.b, 0.08, q.t); for (let x = -B + 0.1; x <= B; x += max(0.6, (q.b - 0.2) / ceil(q.b / 0.9))) b.profil(M.rahmen, [[V, q.h - 0.12], [V, q.h], [-V, q.h + pult], [-V, q.h + pult - 0.12]], 0.07, undefined, x); }
    if (glas && q.dach !== "sattel") b.eck(M.klar, [-B, q.h + 0.01, V], [B, q.h + 0.01, V], [B, q.h + pult + 0.01, -V], [-B, q.h + pult + 0.01, -V]); else anbauDach(b, M, q, M.sockel);
  } else {
    const f = q.k === "garage" ? [{ k: "tor", u0: -min(B - 0.2, q.b > 4.8 ? 2.5 : 1.25), u1: min(B - 0.2, q.b > 4.8 ? 2.5 : 1.25), y0: 0.02, y1: min(q.h - 0.3, 2.15) }]
      : Array.from({ length: max(1, Math.floor(q.b / 1.9)) }, (_, k, n = max(1, Math.floor(q.b / 1.9))) => { const m = -B + (q.b * (k + 0.5)) / n; return { k: "bodentief", u0: m - 0.75, u1: m + 0.75, y0: 0.15, y1: min(q.h - 0.3, 2.35) }; });
    // Wände: vorn mit Öffnungen, die anderen geschlossen; Giebel beim Satteldach
    const s = new T.Shape([[-B, 0], [B, 0], [B, q.h], ...(q.dach === "sattel" ? [[0, q.h + 0.6 * B]] : []), [-B, q.h]].map((p) => new T.Vector2(...p))), hinten = new T.Shape(s.getPoints());
    for (const o of f) s.holes.push(new T.Path([[o.u0, o.y0], [o.u0, o.y1], [o.u1, o.y1], [o.u1, o.y0]].map((p) => new T.Vector2(...p))));
    b.add(M.fassade, new T.ExtrudeGeometry(s, { depth: 0.24, bevelEnabled: false }), new T.Matrix4().makeTranslation(0, 0, V - 0.24));
    b.add(M.fassade, new T.ExtrudeGeometry(hinten, { depth: 0.24, bevelEnabled: false }), new T.Matrix4().makeTranslation(0, 0, -V));
    for (const x of [-B + 0.12, B - 0.12]) b.profil(M.fassade, [[V - 0.24, 0], [V - 0.24, q.h], [-V + 0.24, q.h + pult], [-V + 0.24, 0]], 0.24, undefined, x);
    if (pult) b.box(M.fassade, 0, q.h - 0.01, -V + 0.12, q.b, pult, 0.24);
    b.lage = new T.Matrix4().makeTranslation(0, 0, V);
    for (const o of f) oeffnung(b, M, o);
    b.lage = null;
    anbauDach(b, M, q, M.sockel);
  }
  return setzeLage(b.gruppe({ art: "anbauten", i }), q);
}
const setzeLage = (g, q) => { g.position.set(q.x, 0, q.y); g.rotation.y = ((q.r || 0) * PI) / 180; return g; };
function autoGruppe(q, i, M) {
  const b = new Bau(), [L, B, H, P] = AUTO[q.typ], lack = rgb(q.farbe), z = (v) => L / 2 - v * L, F = 0.62;
  // Karosserie bis zur Fensterlinie, darüber schmaler die Kabine mit dunklen Scheiben
  const unten = [[z(0), H * 0.16], ...P.filter((p) => p[1] <= F + 0.05).map((p) => [z(p[0]), p[1] * H]), [z(1), H * 0.18]];
  const s = new T.Shape(unten.map(([a, y]) => new T.Vector2(-a, y))), r = 0.07;
  b.add(M.lack, new T.ExtrudeGeometry(s, { depth: B - 2 * r, bevelEnabled: true, bevelSize: r * 0.6, bevelThickness: r, bevelSegments: 3 }), new T.Matrix4().makeRotationY(PI / 2).setPosition(-B / 2 + r, 0, 0), lack);
  const O = P.filter((p) => p[1] >= F - 0.02), k = new T.Shape(O.map(([a, y]) => new T.Vector2(-z(a), y * H)));
  b.add(M.dunkel, new T.ExtrudeGeometry(k, { depth: B - 0.42, bevelEnabled: true, bevelSize: 0.03, bevelThickness: 0.08, bevelSegments: 2 }), new T.Matrix4().makeRotationY(PI / 2).setPosition(-(B - 0.42) / 2, 0, 0));
  const oben = P.filter((p) => p[1] > 0.9);
  b.box(M.lack, 0, H * 0.985, (z(oben[0][0]) + z(oben[oben.length - 1][0])) / 2, B - 0.36, 0.05, (oben[oben.length - 1][0] - oben[0][0]) * L, lack);
  for (const v of [0.19, 0.81]) for (const x of [-1, 1]) { b.rohr(M.dunkel, [x * (B / 2 - 0.2), 0.32, z(v)], [x * (B / 2 + 0.03), 0.32, z(v)], 0.32, undefined, 0.32, 22); b.rohr(M.metall, [x * (B / 2 + 0.02), 0.32, z(v)], [x * (B / 2 + 0.045), 0.32, z(v)], 0.21, undefined, 0.19, 16); }
  for (const x of [-1, 1]) { b.box(M.weiss, x * (B / 2 - 0.3), H * 0.42, z(0.004), 0.36, 0.11, 0.08); b.box(M.farbig, x * (B / 2 - 0.24), H * 0.5, z(0.992), 0.26, 0.13, 0.08, rgb("#a51d1d")); b.box(M.lack, x * (B / 2 + 0.07), H * 0.62, z(0.33), 0.18, 0.12, 0.1, lack); }
  return setzeLage(b.gruppe({ art: "autos", i }), q);
}

/** Richtung der Straße im Plan: unten, rechts, oben, links */
const STRASSE = { u: [0, 1], r: [1, 0], o: [0, -1], l: [-1, 0] };
/** Rasen, Straße, Wege, Bäume, Hecke und Nachbarhäuser, je nach Auswahl; frei bleibt, wo Haus, Anbauten und Wege sind */
function umgebungGruppe(H, D, M) {
  saat = 11;
  const b = new Bau(), U = D.umgebung, s = STRASSE[U.strasse], q = [-s[1], s[0]], B = H.box, belegt = [[B[0] - 0.4, B[1] - 0.4, B[2] + 0.4, B[3] + 0.4]];
  const E = [[B[0], B[1]], [B[2], B[1]], [B[2], B[3]], [B[0], B[3]], ...D.anbauten.flatMap(ecken)], ab = (d) => max(...E.map((e) => e[0] * d[0] + e[1] * d[1]));
  const vorn = max(ab(s) + 3.5, max(...[[B[0], B[1]], [B[2], B[3]], [B[0], B[3]], [B[2], B[1]]].map((e) => e[0] * s[0] + e[1] * s[1])) + 6), P = (a, c, y) => [s[0] * a + q[0] * c, y, s[1] * a + q[1] * c];
  const streifen = (a0, a1, c0, c1, y, farbe, mat = M.boden) => b.eck(mat, P(a0, c0, y), P(a0, c1, y), P(a1, c1, y), P(a1, c0, y), rgb(farbe));
  for (const a of D.anbauten) { const k = ecken(a); belegt.push([min(...k.map((e) => e[0])) - 0.4, min(...k.map((e) => e[1])) - 0.4, max(...k.map((e) => e[0])) + 0.4, max(...k.map((e) => e[1])) + 0.4]); }
  b.add(M.boden, new T.CircleGeometry(90, 48), new T.Matrix4().makeRotationX(-PI / 2).setPosition(0, -0.02, 0), rgb("#6d9444"));
  streifen(vorn, vorn + 1.6, -90, 90, 0.012, "#b9b5ac"); streifen(vorn + 1.6, vorn + 7.6, -90, 90, 0.008, "#5b5d61"); b.box(M.sockel, ...P(vorn + 1.6, 0, -0.05), abs(q[0]) ? 180 : 0.14, 0.09, abs(q[0]) ? 0.14 : 180);
  if (U.weg) {
    const weg = (x, z, n, breit, farbe) => {
      // aus der Tür heraus, seitlich am Haus vorbei, falls es im Weg steht, dann gerade zur Straße
      const L = (v) => [v[0] * s[0] + v[1] * s[1], v[0] * q[0] + v[1] * q[1]], [a0, c0] = L([x, z]), [na, nc] = L(n), h = breit / 2, a = a0 + na * (na > 0.5 ? 0 : 1.3 + h), c = c0 + nc * (1.3 + h), y = 0.022;
      let z1 = c;
      if (na < 0.5) {
        const seite = [[B[0], B[1]], [B[2], B[3]]].map((e) => L(e)[1]), lo = min(...seite), hi = max(...seite);
        if (c + h > lo && c - h < hi && a < max(...[[B[0], B[1]], [B[2], B[3]]].map((e) => L(e)[0]))) z1 = c - lo < hi - c ? lo - h - 0.8 : hi + h + 0.8;
        streifen(min(a0, a) - (abs(nc) > 0.5 ? h : 0), max(a0, a) + h, min(c0, c, z1) - h, max(c0, c, z1) + h, y, farbe);
      }
      streifen(na < 0.5 ? a - h : a0, vorn, z1 - h, z1 + h, y, farbe);
      const e = [P(na < 0.5 ? a : a0, z1 - h, 0), P(vorn, z1 + h, 0)];
      belegt.push([min(e[0][0], e[1][0]) - 0.3, min(e[0][2], e[1][2]) - 0.3, max(e[0][0], e[1][0]) + 0.3, max(e[0][2], e[1][2]) + 0.3]);
    };
    for (const w of H.etagen[0].waende) for (const f of w.fenster) if (f.k === "haustuer" || f.k === "tor") { const u = (f.u0 + f.u1) / 2; weg(w.p[0] + w.d[0] * u, w.p[1] + w.d[1] * u, w.n, f.k === "tor" ? f.u1 - f.u0 + 0.5 : 1.5, f.k === "tor" ? "#9b978f" : "#aaa59b"); }
    for (const a of D.anbauten) if (a.k === "garage" || a.k === "carport") { const r = ((a.r || 0) * PI) / 180, n = [sin(r), cos(r)]; weg(a.x + (n[0] * a.t) / 2, a.y + (n[1] * a.t) / 2, n, a.b, "#9b978f"); if (a.k === "carport") { const e = ecken(a); b.eck(M.boden, ...[0, 3, 2, 1].map((i) => [e[i][0], 0.024, e[i][1]]), rgb("#9b978f")); } }
  }
  const frei = (x, z, r) => !belegt.some((k) => x > k[0] - r && x < k[2] + r && z > k[1] - r && z < k[3] + r) && x * s[0] + z * s[1] < vorn - r * 0.7;
  const seite = (d) => max(...E.map((e) => e[0] * d[0] + e[1] * d[1])) + 4.5, hint = seite([-s[0], -s[1]]) + 4, re = seite(q), li = seite([-q[0], -q[1]]);
  const baum = (x, z, h, n) => {
    const r = h * 0.3, f = ["#4f7a36", "#5d8a3c", "#476f33", "#6d9440"][(rnd() * 4) | 0];
    b.rohr(M.farbig, [x, -0.1, z], [x + 0.1, h * 0.6, z], 0.028 * h, rgb("#5b4a3b"), 0.012 * h, 9);
    for (let i = 0; i < 6; i++) { const w = i * 1.05 + x, k = i ? r * 0.55 : 0; b.laub(M, x + cos(w) * k, h * (0.55 + 0.065 * i), z + sin(w) * k, r * zw(0.55, 0.75), r * zw(0.45, 0.6), r * zw(0.55, 0.75), n, h * 0.02, f); }
  };
  if (U.baeume) {
    for (const [a, c, h] of [[-0.75, 0.9, 7], [-1.02, 0.35, 8.5], [-1.05, -0.3, 9.5], [-0.8, -0.95, 8], [-0.2, -1, 5.5]]) { const p = P(a * hint, c * (c > 0 ? re : li), 0); if (frei(p[0], p[2], h * 0.32)) baum(p[0], p[2], h, 130); }
    for (let i = 0; i < 9; i++) { const p = P(-hint - zw(8, 22), (i - 4) * 9 + zw(-2, 2), 0); baum(p[0], p[2], zw(9, 13), 70); }
  }
  if (U.hecke) for (const [a0, a1, c0, c1] of [[-hint - 1, vorn - 0.8, re + 0.6, re + 1.3], [-hint - 1, vorn - 0.8, -li - 1.3, -li - 0.6], [-hint - 1.7, -hint - 1, -li - 1.3, re + 1.3]]) {
    const h = 1.25, m = P((a0 + a1) / 2, (c0 + c1) / 2, 0), la = a1 - a0, lc = c1 - c0, n = 45 * (la * lc + 2 * h * (la + lc));
    b.box(M.farbig, m[0], 0, m[2], abs(s[0]) * la + abs(q[0]) * lc - 0.1, h - 0.06, abs(s[1]) * la + abs(q[1]) * lc - 0.1, rgb("#22381a"));
    for (let i = 0; i < n; i++) { let t = rnd() * (la * lc + 2 * h * (la + lc)), a = zw(a0, a1), c = zw(c0, c1), y = rnd() * h; if ((t -= la * lc) < 0) y = h; else if ((t -= 2 * h * la) < 0) c = rnd() < 0.5 ? c0 : c1; else a = rnd() < 0.5 ? a0 : a1; const p = P(a, c, y); b.blatt(M, p, zw(0.08, 0.14), rgb("#4c7834", 0.3)); }
  }
  if (U.nachbarn) for (const [c, w, h, d, f] of [[re + 12, 9, 3.2, "#5a5552", "#d9d2c2"], [-li - 12.5, 10, 4, "#6e4336", "#dedfdb"]]) {
    const m = P(vorn - 10, c, 0), dreh = Math.atan2(s[0], s[1]);
    b.lage = new T.Matrix4().makeRotationY(dreh).setPosition(m[0], 0, m[2]);
    b.profil(M.farbig, [[4, 0], [4, h], [0, h + 3], [-4, h], [-4, 0]], w, rgb(f));
    for (const v of [-1, 1]) b.profil(M.farbig, [[v * 4.5, h - 0.38], [0, h + 3], [0, h + 3.2], [v * 4.5, h - 0.18]].slice()[v > 0 ? "reverse" : "slice"](), w + 0.8, rgb(d));
    for (const x of [-w / 3.4, 0, w / 3.4]) b.box(M.dunkel, x, 1.1, 4.01, 1.2, 1.3, 0.04);
    b.lage = null;
  }
  return b.gruppe();
}

/* ------------------------------------------------------------------------ */
/*  Ansicht                                                                  */
/* ------------------------------------------------------------------------ */
class Ansicht {
  constructor() {
    this.r = new T.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
    this.canvas = this.r.domElement;
    this.r.shadowMap.enabled = true; this.r.shadowMap.type = T.PCFSoftShadowMap; this.r.toneMapping = T.AgXToneMapping; this.r.toneMappingExposure = 1.35;
    this.szene = new T.Scene(); this.kamera = new T.PerspectiveCamera(33, 1.6, 0.1, 400);
    this.himmel = new T.Color("#bcd3ea"); this.szene.fog = new T.Fog("#c6d8e8", 60, 170);
    const s = this.sonne = new T.DirectionalLight("#fff0da", 3.2); s.castShadow = true; s.shadow.mapSize.set(2048, 2048); s.shadow.bias = -0.0004; s.shadow.normalBias = 0.04; Object.assign(s.shadow.camera, { left: -24, right: 24, top: 24, bottom: -24, near: 1, far: 120 });
    this.szene.add(s, s.target, new T.HemisphereLight("#d5e4f7", "#7c7a62", 2));
    this.teile = {}; this.gewaehlt = null; this.foto = null; this.blick = null;
  }
  frei(k) { const g = this.teile[k]; if (g) { this.szene.remove(g); g.traverse((o) => o.geometry && o.geometry.dispose()); delete this.teile[k]; } }
  /** Modell neu bauen; nur, was sich gegenüber dem letzten Stand geändert hat */
  baue(H, D) {
    const mk = JSON.stringify([D.farben, D.fassade, D.eindeckung]);
    if (this.mk !== mk) { if (this.M) Object.values(this.M).forEach((m) => m.dispose()); this.M = werkstoffe(D); this.mk = mk; this.uk = ""; }
    this.H = H; this.D = D;
    const neu = (k, g) => { this.frei(k); this.teile[k] = g; this.szene.add(g); };
    neu("haus", hausGruppe(H, D, this.M));
    const dazu = new T.Group(); D.anbauten.forEach((q, i) => dazu.add(anbauGruppe(q, i, this.M))); D.autos.forEach((q, i) => dazu.add(autoGruppe(q, i, this.M))); neu("dazu", dazu);
    const uk = JSON.stringify([D.umgebung, D.anbauten, H.box, H.etagen[0].waende.map((w) => [w.p, w.fenster.filter((f) => f.k === "haustuer" || f.k === "tor")])]);
    if (this.uk !== uk) { neu("umgebung", umgebungGruppe(H, D, this.M)); this.uk = uk; }
    const s = STRASSE[D.umgebung.strasse], w = Math.atan2(s[0], s[1]) + 0.75;
    this.sonne.position.set(sin(w) * 34, 42, cos(w) * 34);
    this.waehle(this.gewaehlt);
  }
  gruppe(w) { let g = null; if (w) for (const k of ["haus", "dazu"]) (this.teile[k] || { children: [] }).children.forEach((o) => { const v = o.userData.wahl; if (v && v.art === w.art && v.i === w.i && (v.floor || "") === (w.floor || "")) g = o; }); return g; }
  /** Gewähltes Teil mit einem Rahmen hervorheben */
  waehle(w) {
    this.gewaehlt = w;
    if (this.rahmen) { this.szene.remove(this.rahmen); this.rahmen.geometry.dispose(); this.rahmen.material.dispose(); this.rahmen = null; }
    const g = this.gruppe(w);
    if (g) { g.updateMatrixWorld(true); this.rahmen = new T.BoxHelper(g, "#ffb020"); this.rahmen.material.depthTest = false; this.rahmen.renderOrder = 9; this.szene.add(this.rahmen); }
  }
  /** Anbau oder Auto beim Ziehen bewegen, ohne das Modell neu zu bauen */
  schiebe(w, q) { const g = this.gruppe(w); if (g) { setzeLage(g, q); if (this.rahmen) this.rahmen.update(); } }
  /** Üblicher Blick: schräg von der Straße */
  standardBlick() {
    const H = this.H, w = { u: 0, r: PI / 2, o: PI, l: -PI / 2 }[this.D.umgebung.strasse], g = hypot(H.box[2] - H.box[0], H.box[3] - H.box[1]);
    return { az: w + 0.6, el: 0.24, d: max(17, g * 1.9 + H.spitze * 0.6), x: 0, y: H.spitze * 0.42, z: 0 };
  }
  zeichne() {
    const c = this.canvas, w = c.clientWidth, h = c.clientHeight, p = min(2, devicePixelRatio || 1);
    if (!w || !h || !this.H) return;
    if (this.bw !== w || this.bh !== h || this.bp !== p) { this.bw = w; this.bh = h; this.bp = p; this.r.setPixelRatio(p); this.r.setSize(w, h, false); }
    const k = this.kamera; k.aspect = w / h;
    if (this.foto) { const f = this.foto; k.fov = (f[6] * 180) / PI; k.position.set(f[0], f[1], f[2]); k.rotation.set(f[4], f[3], f[5], "YXZ"); }
    else { const b = this.blick || (this.blick = this.standardBlick()); k.fov = 33; k.position.set(b.x + b.d * cos(b.el) * sin(b.az), b.y + b.d * sin(b.el), b.z + b.d * cos(b.el) * cos(b.az)); k.lookAt(b.x, b.y, b.z); }
    k.updateProjectionMatrix();
    this.szene.background = this.foto ? null : this.himmel; this.teile.umgebung.visible = !this.foto;
    this.r.setClearColor(0, 0); this.r.render(this.szene, k);
  }
  strahl(x, y) { const s = new T.Raycaster(); this.kamera.updateMatrixWorld(); s.setFromCamera(new T.Vector2(x * 2 - 1, 1 - y * 2), this.kamera); return s; }
  /** Was liegt an der Bildstelle (0…1)? { wahl, p: [x, y, z], dach } oder null; nur Haus, Anbauten und Autos */
  treffer(x, y) {
    const l = this.strahl(x, y).intersectObjects([this.teile.haus, this.teile.dazu], true)[0];
    if (!l) return null;
    let o = l.object, wahl = null, dach = false;
    while (o) { wahl = wahl || o.userData.wahl || null; dach = dach || !!o.userData.dach; o = o.parent; }
    return { wahl, dach, p: l.point.toArray() };
  }
  /** Stelle auf dem Dach, auch hinter Fenstern und Modulen; null daneben */
  aufDach(x, y) { const g = this.teile.haus.children.find((o) => o.userData.dach), l = this.strahl(x, y).intersectObject(g, true).find((q) => q.face.normal.y > 0.2); return l ? [l.point.x, l.point.z] : null; }
  aufBoden(x, y) { const s = this.strahl(x, y).ray, t = s.direction.y < -0.01 ? -s.origin.y / s.direction.y : -1; return t > 0 && t < 200 ? [s.origin.x + s.direction.x * t, s.origin.z + s.direction.z * t] : null; }
  blickstrahl(x, y) { const s = this.strahl(x, y).ray; return { o: s.origin.toArray(), d: s.direction.toArray() }; }
  ende() { Object.keys(this.teile).forEach((k) => this.frei(k)); if (this.M) Object.values(this.M).forEach((m) => m.dispose()); this.r.dispose(); this.r.forceContextLoss(); this.canvas.remove(); muster0.forEach((t) => t.dispose()); muster0.clear(); }
}
/** three.js nachladen und eine Ansicht anlegen; wirft, wenn der Browser kein WebGL 2 hat */
async function ladeAnsicht() {
  if (!T) T = await import(new URL("vendor/three/three.module.min.js", FRONTEND).href);
  return new Ansicht();
}

export { autoMass, ladeAnsicht };
