/* Haus Visualisierung – Hausbaukasten, Werkzeug fürs 3D-Modell: three.js laden, Netze je Werkstoff sammeln (Bau), Muster als Leinwand.
 * Gemeinsam für das Haus von außen (hausbau-3d.js) und die Etagen (hausbau-etage.js, hausbau-moebel.js). */

import { FRONTEND } from "./version.js";

const { abs, cos, min, PI, sin, sqrt } = Math;
let T = null;                       // three.js, nach dem Laden
async function ladeDrei() { if (!T) T = await import(new URL("vendor/three/three.module.min.js", FRONTEND).href); return T; }
/* Zufall mit fester Saat: gleiches Haus, gleiches Bild */
let saat = 7;
const saeen = (n) => { saat = n; };
const rnd = () => { saat = (Math.imul(saat, 1664525) + 1013904223) >>> 0; return saat / 4294967296; };
const zw = (a, b) => a + (b - a) * rnd();
const rgb = (c, streu = 0) => { const f = new T.Color(c); if (streu) f.multiplyScalar(1 + zw(-streu, streu)); return [f.r, f.g, f.b]; };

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
  /** Quader mit runden Kanten (Polster, Keramik) */
  weich(mat, x, y, z, w, h, d, r, col, dreh = 0) {
    const q = min(r, w / 2 - 0.004, d / 2 - 0.004, h / 2 - 0.004), a = w / 2 - q, c = d / 2 - q, s = new T.Shape([[-a, -c], [a, -c], [a, c], [-a, c]].map((p) => new T.Vector2(...p)));
    const g = new T.ExtrudeGeometry(s, { depth: h - 2 * q, bevelEnabled: true, bevelSize: q, bevelThickness: q, bevelSegments: 3 });
    this.add(mat, g, new T.Matrix4().makeRotationY(dreh).setPosition(x, y + q, z).multiply(new T.Matrix4().makeRotationX(-PI / 2)), col);
  }
  /** Senkrechtes Prisma über einem Vieleck [[x, z], …] von y0 bis y1 */
  prisma(mat, P, y0, y1, col) {
    const s = new T.Shape(P.map(([x, z]) => new T.Vector2(x, -z)));
    this.add(mat, new T.ExtrudeGeometry(s, { depth: y1 - y0, bevelEnabled: false }), new T.Matrix4().makeTranslation(0, y0, 0).multiply(new T.Matrix4().makeRotationX(-PI / 2)), col);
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
/*  Muster                                                                   */
/* ------------------------------------------------------------------------ */
/** Muster als Leinwand, wiederholt alle `m` Meter; dient als Farbe und als Relief */
function muster(px, m, malen) {
  const c = document.createElement("canvas"); c.width = px[0]; c.height = px[1];
  malen(c.getContext("2d"), px[0], px[1]);
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = 8; t.repeat.set(1 / m[0], 1 / m[1]);
  return t;
}
const grau = (v) => `rgb(${v | 0},${v | 0},${v | 0})`;
const muster0 = new Map();
/** Muster einmal malen und behalten; malen() liefert die Textur */
const einmal = (k, malen) => { if (!muster0.has(k)) muster0.set(k, malen()); return muster0.get(k); };
const vergissMuster = () => { muster0.forEach((t) => t.dispose()); muster0.clear(); };

export { Bau, einmal, grau, ladeDrei, muster, rgb, rnd, saeen, T, vergissMuster, zw };
