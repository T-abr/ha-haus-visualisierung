/* Haus Visualisierung – Hausbaukasten, Morgen, Wetter und Mülltonnen fürs Rechnen der Außenbilder (hausbau-bilder.js):
 * Lagen (Himmel, Sonne, Belichtung), nasser Boden (Werkstoffe dunkler und glatt, Pfützen), Schneedecke auf allem, was von oben frei
 * liegt, und die vier Mülltonnen samt Platz auf dem Grundstück. Die 3D-Vorschau zeigt davon nichts.
 * Schlüssel der Lagen wie in haus.json: „morgen“, „tag_regen“ … (docs/hauspaket.md). */

import { grundstueck } from "./hausbau-3d.js";
import { ecken } from "./hausbau-form.js";
import { Bau, einmal, muster, rgb, T } from "./hausbau-netz.js";

const { abs, atan2, floor, max, min, PI, sin, cos } = Math;

/* ------------------------------------------------------------------------ */
/*  Lagen                                                                    */
/* ------------------------------------------------------------------------ */
/** Himmel: [Höhe 0 … 1, Farbe] vom Horizont zum Zenit, Stärke, Anteil Wolkenstruktur. Dazu Belichtung, Lampen an den Türen und Boden */
const LAGEN = {
  morgen: { name: "Morgen", himmel: [[0, "#ffd2a0"], [0.05, "#fbc3a0"], [0.14, "#e3bfc4"], [0.32, "#a9bfe0"], [0.65, "#7ba3d8"], [1, "#5684c4"]], staerke: 1.1, wolken: 0, belichtung: 0.62, sonne: [6, "#ffc48a", 0.75, 0.3, 0.04], lampen: 0, boden: "" },
  tag_bedeckt: { name: "Tag, bedeckt", himmel: [[0, "#c9ced4"], [0.1, "#bcc3ca"], [0.35, "#a7afb8"], [1, "#98a1ac"]], staerke: 1.3, wolken: 0.35, belichtung: 1.15, lampen: 0, boden: "" },
  abend_bedeckt: { name: "Abend, bedeckt", himmel: [[0, "#8e93a3"], [0.1, "#7c8396"], [0.35, "#5f687e"], [1, "#495269"]], staerke: 1, wolken: 0.35, belichtung: 1.7, lampen: 0.3, boden: "" },
  tag_regen: { name: "Tag, Regen", himmel: [[0, "#a9b1ba"], [0.1, "#99a2ad"], [0.35, "#828c98"], [1, "#717b88"]], staerke: 1.3, wolken: 0.45, belichtung: 1.45, lampen: 0, boden: "nass" },
  abend_regen: { name: "Abend, Regen", himmel: [[0, "#6f7688"], [0.1, "#5f677b"], [0.35, "#475066"], [1, "#363f55"]], staerke: 1, wolken: 0.45, belichtung: 2.6, lampen: 0.3, boden: "nass" },
  nacht_regen: { name: "Nacht, Regen", himmel: [[0, "#262c40"], [0.1, "#1f2538"], [0.35, "#161b2b"], [1, "#0e1220"]], staerke: 1.4, wolken: 0.3, belichtung: 7, lampen: 0.14, boden: "nass" },
  tag_schnee: { name: "Tag, Schnee", himmel: [[0, "#dde2e8"], [0.1, "#d0d7df"], [0.35, "#bac4cf"], [1, "#a8b3c1"]], staerke: 1, wolken: 0.3, belichtung: 1.15, lampen: 0, boden: "schnee" },
  abend_schnee: { name: "Abend, Schnee", himmel: [[0, "#9ba2b8"], [0.1, "#858ea8"], [0.35, "#66708e"], [1, "#4e5877"]], staerke: 0.8, wolken: 0.3, belichtung: 1.1, lampen: 0.3, boden: "schnee" },
  nacht_schnee: { name: "Nacht, Schnee", himmel: [[0, "#2c3550"], [0.1, "#252d47"], [0.35, "#1a2138"], [1, "#11172b"]], staerke: 1.2, wolken: 0.2, belichtung: 2.6, lampen: 0.14, boden: "schnee" },
};
/** Farbverlauf einer Lage als Funktion der Höhe 0 … 1, linear gerechnet */
function verlauf(J) {
  const S = J.himmel.map(([h, f]) => [h, rgb(f).map((v) => v * J.staerke)]);
  return (h) => { let i = 0; while (i < S.length - 2 && h > S[i + 1][0]) i++; const [a, A] = S[i], [b, B] = S[i + 1], t = min(1, max(0, (h - a) / (b - a))); return A.map((v, k) => v + (B[k] - v) * t); };
}

/* ------------------------------------------------------------------------ */
/*  Nasser Boden                                                             */
/* ------------------------------------------------------------------------ */
/** Wie nass ein Werkstoff wird: [dunkler auf, Rauheit]; `boden` (Straße, Wege) bekommt dazu Pfützen */
const NASS = { boden: [0.52, 0.5], sockel: [0.62, 0.3], dach: [0.68, 0.38], first: [0.68, 0.35], fassade: [0.88, 0.8], holzbau: [0.7, 0.4], rasen: [0.72, 0.75], farbig: [0.85, 0.7] };
/** Pfützen: Rauheit im Grünkanal, wiederholt sich nahtlos alle 11 m */
const pfuetzen = () => einmal("pfuetzen", () => {
  const N = 256, wert = (k, s) => { const z = Array.from({ length: k * k }, (_, i) => { const v = sin(i * 127.1 + s * 311.7) * 43758.5453; return v - floor(v); }), w = (t) => t * t * (3 - 2 * t); return (x, y) => { const u = (x / N) * k, v = (y / N) * k, i = floor(u), j = floor(v), f = w(u - i), g = w(v - j), a = (p, q) => z[(q % k) * k + (p % k)]; return (a(i, j) * (1 - f) + a(i + 1, j) * f) * (1 - g) + (a(i, j + 1) * (1 - f) + a(i + 1, j + 1) * f) * g; }; };
  const a = wert(7, 1), b = wert(15, 2), c = wert(31, 3);
  const t = muster([N, N], [11, 11], (g) => { const d = g.createImageData(N, N); for (let y = 0, i = 0; y < N; y++) for (let x = 0; x < N; x++, i += 4) { const v = a(x, y) * 0.55 + b(x, y) * 0.3 + c(x, y) * 0.15, q = min(1, max(0, (v - 0.44) / 0.14)); d.data[i] = d.data[i + 2] = 0; d.data[i + 1] = 255 * (1 - 0.88 * q); d.data[i + 3] = 255; } g.putImageData(d, 0, 0); });
  t.colorSpace = T.NoColorSpace;
  return t;
});
/** Werkstoffe M nass machen; die Antwort stellt den trockenen Zustand wieder her */
function naesse(M) {
  const alt = Object.keys(NASS).map((k) => [M[k], M[k].color.clone(), M[k].roughness, M[k].roughnessMap]);
  for (const [k, [f, r]] of Object.entries(NASS)) { M[k].color.multiplyScalar(f); M[k].roughness = r; }
  M.boden.roughnessMap = pfuetzen();
  return () => alt.forEach(([m, c, r, t]) => { m.color.copy(c); m.roughness = r; m.roughnessMap = t; });
}

/* ------------------------------------------------------------------------ */
/*  Schneedecke                                                              */
/* ------------------------------------------------------------------------ */
/** Dicke der Decke je Werkstoff in Metern; was fehlt (Glas, Module, Autos …), bleibt frei. Module liegen 12 cm über dem Dach, die Decke bleibt darunter. */
const DECKE = { dach: 0.07, first: 0.05, sockel: 0.06, fassade: 0.05, holzbau: 0.05, metall: 0.03, farbig: 0.05, boden: 0.045, rasen: 0.075, blatt: 0.012 };
/** Schnee als eigenes Netz: jede Fläche, die nach oben zeigt und frei liegt, angehoben und am Rand nach unten geschlossen.
 *  gruppen = Teile des Modells mit fertigen Lagen, dach = Netze, die Schnee abhalten; schnee = Werkstoff */
function schneedecke(M, gruppen, dach, schnee) {
  const art = new Map(Object.keys(DECKE).map((k) => [M[k], k])), b = new Bau(), strahl = new T.Raycaster(), hoch = new T.Vector3(0, 1, 0), P = [0, 1, 2].map(() => new T.Vector3()), n = new T.Vector3(), u = new T.Vector3(), m = new T.Vector3(), pos = [], nor = [], col = [];
  const dreieck = (A, B, C, f) => { u.subVectors(C, A); n.subVectors(B, A).cross(u).normalize(); for (const v of [A, B, C]) { pos.push(v.x, v.y, v.z); nor.push(n.x, n.y, n.z); col.push(...f); } };
  const netz = (o) => {
    const k = art.get(o.material);
    if (!k) return;
    const G = o.geometry.attributes, laub = k === "blatt", d = DECKE[k], kanten = new Map(), ort = (v) => `${Math.round(v.x * 500)},${Math.round(v.y * 500)},${Math.round(v.z * 500)}`;
    for (let i = 0; i < G.position.count; i += 3) {
      P.forEach((v, j) => v.fromBufferAttribute(G.position, i + j).applyMatrix4(o.matrixWorld));
      u.subVectors(P[2], P[0]); n.subVectors(P[1], P[0]).cross(u);
      if (n.lengthSq() < 1e-12) continue;
      n.normalize();
      if ((laub ? abs(n.y) : n.y) < (laub ? 0.5 : 0.4)) continue;
      if (!laub && k !== "farbig") { m.copy(P[0]).add(P[1]).add(P[2]).divideScalar(3); m.y += 0.03; strahl.set(m, hoch); if (strahl.intersectObjects(dach, true).length) continue; }
      // Straße und Wege bleiben unter der dünneren Decke als Spur zu erkennen
      const f = k === "boden" ? [0, 1, 2].map((j) => 0.72 + 0.28 * G.color.getComponent(i, j)) : [1, 1, 1], Q = P.map((v) => v.clone().setY(v.y + d));
      if (laub && n.y < 0) Q.reverse();
      dreieck(...Q, f);
      if (!laub) for (let j = 0; j < 3; j++) { const a = P[j], c = P[(j + 1) % 3], key = `${ort(a)}|${ort(c)}`, um = `${ort(c)}|${ort(a)}`; if (kanten.has(um)) kanten.delete(um); else kanten.set(key, [a.clone(), c.clone(), f]); }
    }
    for (const [a, c, f] of kanten.values()) { const A = a.clone().setY(a.y + d), C = c.clone().setY(c.y + d); dreieck(a, c, C, f); dreieck(a, C, A, f); }
  };
  gruppen.forEach((g) => g.traverse((o) => { if (o.isMesh) netz(o); }));
  const g = new T.BufferGeometry(); g.setAttribute("position", new T.BufferAttribute(new Float32Array(pos), 3)); g.setAttribute("normal", new T.BufferAttribute(new Float32Array(nor), 3));
  b.add(schnee, g);
  b.m.get(schnee).c = col;
  return b.gruppe();
}

/* ------------------------------------------------------------------------ */
/*  Mülltonnen                                                               */
/* ------------------------------------------------------------------------ */
/** Art wie in haus.json → [Tonne, Deckel] */
const TONNEN = { rest: ["#3a3f45", "#2a2e33"], bio: ["#7a5230", "#5f3e22"], gelb: ["#f2c230", "#e3b01e"], blau: ["#2f6fc4", "#2458a3"] };
const ABSTAND = 0.78;
/** Eine Tonne mit 240 l: unten schmaler, Deckel, Griff und zwei Räder; vorn = +z */
function tonne(mat, [farbe, deckel]) {
  const b = new Bau(), c = rgb(farbe), d = rgb(deckel), schwarz = rgb("#15161a");
  const ring = (y, w, t, r = 0.05) => [[1, 1], [-1, 1], [-1, -1], [1, -1]].flatMap(([i, j], q) => [0, 1, 2, 3].map((k) => { const a = (q + k / 3) * (PI / 2); return [i * (w - r) + cos(a) * r, y, j * (t - r) + sin(a) * r]; }));
  const R = [ring(0.07, 0.2, 0.23), ring(0.1, 0.215, 0.245), ring(0.92, 0.28, 0.34), ring(0.95, 0.295, 0.355)], n = R[0].length;
  for (let k = 0; k < R.length - 1; k++) for (let i = 0; i < n; i++) { const j = (i + 1) % n; b.eck(mat, R[k][j], R[k][i], R[k + 1][i], R[k + 1][j], c); }
  b.netz(mat, R[0], Array.from({ length: n - 2 }, (_, i) => [0, i + 1, i + 2]), undefined, c);
  b.weich(mat, 0, 0.93, 0, 0.62, 0.07, 0.76, 0.03, d); b.weich(mat, 0, 0.99, 0.01, 0.52, 0.05, 0.6, 0.022, d);
  b.rohr(mat, [-0.24, 0.93, -0.42], [0.24, 0.93, -0.42], 0.018, schwarz);
  for (const x of [-1, 1]) { b.box(mat, x * 0.22, 0.91, -0.39, 0.03, 0.04, 0.09, schwarz); b.rohr(mat, [x * 0.2, 0.1, -0.24], [x * 0.27, 0.1, -0.24], 0.1, schwarz, 0.1, 20); }
  return b.gruppe();
}
/** Platz für die vier Tonnen nebeneinander: möglichst an der Straße neben der Einfahrt, frei von Haus, Anbauten, Autos und Zufahrten und in
 *  den Ansichten zu sehen. sichten = [{ b: Blickfeld, sieht(p) }], die erste ist die wichtigste. Antwort [{ art, x, z, r }] oder [] */
function tonnenPlatz(H, D, autos, sichten) {
  const { s, q, vorn } = grundstueck(H, D), L = ([x, z]) => [x * s[0] + z * s[1], x * q[0] + z * q[1]], ort = (a, c) => [s[0] * a + q[0] * c, s[1] * a + q[1] * c], belegt = [];
  const sperre = (P, r) => { const E = P.map(L); belegt.push([0, 1].flatMap((i) => [min(...E.map((e) => e[i])) - r, max(...E.map((e) => e[i])) + r])); return belegt[belegt.length - 1]; };
  const B = H.box;
  sperre([[B[0], B[1]], [B[2], B[3]]], 0.5);
  autos.forEach((a) => sperre(ecken(a), 0.5));
  let neben = 0;                                                   // Zufahrt oder Haustür, neben der die Tonnen stehen sollen
  const zufahrt = (P, r) => { const k = sperre(P, r); k[1] = max(k[1], vorn); neben = (k[2] + k[3]) / 2; };
  for (const w of H.etagen[0].waende) if (w.n[0] * s[0] + w.n[1] * s[1] > 0.5) for (const f of w.fenster) if (f.k === "haustuer" || f.k === "tor") zufahrt([f.u0, f.u1].map((u) => [w.p[0] + w.d[0] * u, w.p[1] + w.d[1] * u]), 0.25);
  for (const a of D.anbauten) if (a.k === "garage" || a.k === "carport") zufahrt(ecken(a), 0.15); else sperre(ecken(a), 0.4);
  const orte = [], breit = 1.5 * ABSTAND;
  for (let a = vorn - 0.6; a > -vorn - 12; a -= 0.5) for (let c = neben - 24; c <= neben + 24; c += 0.4) {
    if (belegt.some((k) => a + 0.4 > k[0] && a - 0.4 < k[1] && c + breit + 0.3 > k[2] && c - breit - 0.3 < k[3])) continue;
    const P = [-1.5, -0.5, 0.5, 1.5].map((i) => ort(a, c + i * ABSTAND)), drin = sichten.map(({ b }) => P.every(([x, z]) => [0, 1.1].every((y) => b.drin(b.punkt([x, y, z]), b.w * 0.05))));
    if (!drin[0]) continue;
    const { b } = sichten[0], mitte = b.punkt([...ort(a, c)].flatMap((v, i) => (i ? [0.5, v] : [v])));
    orte.push({ P, note: (vorn - 0.6 - a) * 0.8 + abs(c - neben) * 0.25 + abs(mitte[0] / b.w - 0.45) * 5 + drin.filter((x) => !x).length * 40 });
  }
  orte.sort((a, b) => a.note - b.note);
  const r = atan2(s[0], s[1]), arten = Object.keys(TONNEN), sieht = (P, v) => P.every(([x, z]) => v.sieht([x, 0.6, z]));
  // Verdeckt etwa das Haus oder eine Hecke die Sicht, den nächsten Platz nehmen; erst einen, der in allen Ansichten zu sehen ist
  const wahl = orte.slice(0, 400).find(({ P }) => sichten.every((v) => sieht(P, v))) || orte.slice(0, 400).find(({ P }) => sieht(P, sichten[0]));
  return wahl ? wahl.P.map(([x, z], i) => ({ art: arten[i], x, z, r: r + [0.07, -0.05, 0.09, -0.04][i] })) : [];
}

export { LAGEN, naesse, schneedecke, tonne, tonnenPlatz, TONNEN, verlauf };
