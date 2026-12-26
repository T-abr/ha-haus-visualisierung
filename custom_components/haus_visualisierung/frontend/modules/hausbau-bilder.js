/* Haus Visualisierung – Hausbaukasten, Schritt „Bilder“: rechnet aus dem 3D-Modell alle Bilder eines Hauspakets (hausbau-rechner.js)
 * und schreibt die Beschreibung haus.json dazu (Aufbau: docs/hauspaket.md). Ergebnis ist dieselbe ZIP, die man auch hochladen könnte.
 * Ansichten: `wand` und `handy` von außen, jede Etage, auf Wunsch jeder Raum aus der Nähe; je Ansicht Tag, Abend, Nacht, dazu je Raum
 * ein Bild nur mit seinem Licht und je Auto eine eigene Ebene. Ebenen werden nur im nötigen Ausschnitt gerechnet.
 * Fertige Bilder merkt sich `merk`; nach einem Abbruch geht es mit denselben Angaben dort weiter. */

import { ladeAnsicht } from "./hausbau-3d.js";
import { baueHaus, module } from "./hausbau-form.js";
import { baueEtage, innenEtagen, raumBei, SCHNITT } from "./hausbau-innen.js";
import { Abbruch, ladeRechner, takt } from "./hausbau-rechner.js";
import { T } from "./hausbau-netz.js";
import { inside } from "./grundriss.js";

const { abs, ceil, cos, floor, hypot, max, min, PI, round, sin, tan } = Math;
/** Qualität: Bildbreite außen und je Etage, Durchläufe je Bild und je Lichtebene */
const STUFEN = { schnell: { name: "Schnell", b: 960, e: 800, p: 24, l: 12 }, normal: { name: "Normal", b: 1920, e: 1250, p: 64, l: 32 }, fein: { name: "Fein", b: 1920, e: 1250, p: 220, l: 96 } };
const ZEITEN = ["tag", "abend", "nacht"], ZEIT = { tag: "Tag", abend: "Abend", nacht: "Nacht" };
const WAND = [1280, 800], HANDY = [390, 520], NAH = [1680, 1050], ETAGE_W = 1250;
/** Bildpunkt-Durchläufe je Sekunde, gemessen mit einem Apple M4: außen, innen */
const TEMPO = { aussen: 0.77e6, innen: 4.8e6 };

/* ------------------------------------------------------------------------ */
/*  Kennungen, Fingerabdruck                                                 */
/* ------------------------------------------------------------------------ */
const kennung = (s) => String(s).toLowerCase().replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue").replace(/ß/g, "ss").replace(/[^a-z0-9_]+/g, "_").slice(0, 40) || "x";
/** Fingerabdruck (FNV-1a) von allem, was die Bilder bestimmt; damit ist zu erkennen, ob ein Paket noch zum Haus passt */
function abdruck(L) {
  const { fotos, paket, ...D } = L.hausbau || {}, G = L.grundriss || {}, F = Object.entries(G.floors || {}).sort((a, b) => (a[0] < b[0] ? -1 : 1));
  // unabhängig von Reihenfolge, Vorgaben und Rundung: der gespeicherte Stand muss denselben Abdruck haben wie der Entwurf
  const rein = (v) => (typeof v === "number" ? round(v * 100) / 100 || undefined : Array.isArray(v) ? v.map((x) => rein(x) ?? 0) : v && typeof v === "object" ? (() => { const e = Object.keys(v).sort().map((k) => [k, rein(v[k])]).filter((x) => x[1] !== undefined); return e.length ? e : undefined; })() : v || undefined);
  const s = JSON.stringify(rein([D, G.dach_form, G.dach_dreh, F.map(([id, c]) => [id, c.w, c.h, c.rooms, c.walls, c.scale, c.rh, c.doors, c.windows, (c.items || []).filter((i) => i.e.startsWith("camera."))])]));
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 0x01000193);
  return (h >>> 0).toString(16).padStart(8, "0");
}

/* ------------------------------------------------------------------------ */
/*  Himmel, Sonne, Lampen                                                    */
/* ------------------------------------------------------------------------ */
const hash = (x, y) => { const s = sin(x * 127.1 + y * 311.7) * 43758.5453; return s - floor(s); };
const rauschen = (x, y) => { const i = floor(x), j = floor(y), f = x - i, g = y - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g), a = hash(i, j), b = hash(i + 1, j), c = hash(i, j + 1); return a + (b - a) * u + (c - a) * v + (a - b - c + hash(i + 1, j + 1)) * u * v; };
const fbm = (x, y) => { let s = 0, k = 0.5; for (let i = 0; i < 5; i++) { s += k * rauschen(x, y); x *= 2.03; y *= 2.03; k *= 0.5; } return s; };
/** Himmel als Lichtquelle; r = Richtung [x, z] des Abendrots */
function himmel(art, r) {
  const W = 1024, H = 512, d = new Float32Array(W * H * 4), mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const v = (0.5 - (y + 0.5) / H) * PI, u = ((x + 0.5) / W - 0.5) * 2 * PI, D = [cos(v) * cos(u), sin(v), cos(v) * sin(u)], hh = max(0, D[1]);
    let c;
    if (art === "studio") c = mix([0.95, 0.97, 1], [0.8, 0.88, 1.05], hh);
    else {
      const wolken = () => { const k = 1.3 / (hh + 0.16); return min(1, max(0, (fbm(D[0] * k * 1.5 + 9, D[2] * k * 1.5 + 4) - 0.47) * 4.5)) * min(1, hh * 9); };
      if (art === "tag") c = mix(mix([0.72, 0.86, 1.05], [0.17, 0.36, 0.82], hh ** 0.55), [1.25, 1.25, 1.27], wolken() * 0.8);
      else if (art === "abend") { const w = max(0, D[0] * r[0] + D[2] * r[1]); c = mix(mix(mix([0.3, 0.27, 0.42], [1.5, 0.62, 0.3], w ** 2), [0.09, 0.14, 0.36], hh ** 0.42), mix([0.34, 0.24, 0.36], [1.1, 0.42, 0.28], w), wolken() * 0.5); }
      else c = mix([0.05, 0.075, 0.15], [0.012, 0.022, 0.065], hh ** 0.5);
      if (D[1] < 0) c = c.map((q) => q * (1 - 0.65 * min(1, max(0, -D[1] * 6 - 0.6))));
    }
    d.set([...c, 1], ((H - 1 - y) * W + x) * 4);
  }
  const t = new T.DataTexture(d, W, H, T.RGBAFormat, T.FloatType);
  t.mapping = T.EquirectangularReflectionMapping; t.minFilter = t.magFilter = T.LinearFilter; t.wrapS = T.RepeatWrapping; t.needsUpdate = true;
  return t;
}
/** Sonne bzw. Mond als ferne runde Leuchtfläche (weiche Schatten): stelle(Stärke, Farbe, Richtung, Höhe, Breite im Bogenmaß) */
function gestirn(szene) {
  const l = new T.RectAreaLight("#fff", 1, 1, 1); l.isCircular = true; l.visible = false; szene.add(l);
  return (staerke, farbe = "#fff", az = 0, el = 1, breite = 0.05) => {
    const R = 90;
    l.visible = staerke > 0; l.position.set(R * cos(el) * sin(az), R * sin(el), R * cos(el) * cos(az)); l.lookAt(0, 0, 0);
    l.width = l.height = R * breite; l.color.set(farbe); l.intensity = staerke / ((PI * breite * breite) / 4); l.updateMatrixWorld();
  };
}
/** Leuchtflächen eines Raums: bis zu drei große Rechtecke, die in die Fläche passen [x0, z0, x1, z1] */
function leuchtflaechen(P) {
  const X = P.map((q) => q[0]), Y = P.map((q) => q[1]), x0 = min(...X), y0 = min(...Y), z = max(0.2, max(max(...X) - x0, max(...Y) - y0) / 40), nx = max(1, floor((max(...X) - x0) / z)), ny = max(1, floor((max(...Y) - y0) / z)), out = [];
  const frei = Array.from({ length: ny }, (_, j) => Array.from({ length: nx }, (_, i) => inside(P, x0 + (i + 0.5) * z, y0 + (j + 0.5) * z)));
  for (let n = 0; n < 3; n++) {
    let best = null;
    const hoch = Array(nx).fill(0);
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
      hoch[i] = frei[j][i] ? hoch[i] + 1 : 0;
      for (let k = i, h = hoch[i]; k >= 0 && h; h = min(h, hoch[--k] || 0)) if (!best || h * (i - k + 1) > best.F) best = { F: h * (i - k + 1), r: [k, j - h + 1, i + 1, j + 1] };
    }
    if (!best || (n && best.F * z * z < 1.5)) break;
    const [a, b, c, d] = best.r;
    for (let j = b; j < d; j++) for (let i = a; i < c; i++) frei[j][i] = false;
    out.push([x0 + a * z, y0 + b * z, x0 + c * z, y0 + d * z]);
  }
  return out;
}

/* ------------------------------------------------------------------------ */
/*  Blickfeld: Kamera, Bildgröße, Umrechnung von Metern in Bildpunkte         */
/* ------------------------------------------------------------------------ */
/** Kamera auf der Kugel um einen Punkt (wie in der Vorschau) */
function kameraBei(b, fov, ar) {
  const k = new T.PerspectiveCamera(fov, ar, 1, 400);
  k.position.set(b.x + b.d * cos(b.el) * sin(b.az), b.y + b.d * sin(b.el), b.z + b.d * cos(b.el) * cos(b.az)); k.lookAt(b.x, b.y, b.z); k.updateMatrixWorld(); k.updateProjectionMatrix();
  return k;
}
class Blickfeld {
  /** Bild w × h (Einheiten in haus.json) mit k Bildpunkten je Einheit; voll = [Breite, Höhe, links, oben] des ganzen Kamerabilds in Einheiten */
  constructor(kamera, w, h, k, voll = [w, h, 0, 0]) { Object.assign(this, { kamera, w, h, k, voll, px: [round(w * k), round(h * k)] }); }
  /** Ort in Metern → Einheiten im Bild */
  punkt(p) { this.kamera.clearViewOffset(); const v = new T.Vector3(...p).project(this.kamera), [W, H, x, y] = this.voll; return [((v.x + 1) / 2) * W - x, ((1 - v.y) / 2) * H - y]; }
  /** Rechteck in Bildpunkten um Orte, mit Rand in Metern bzw. Anteil; null, wenn nichts davon im Bild liegt */
  rahmen(P, rand = 0) {
    const Q = P.map((p) => this.punkt(p).map((v) => v * this.k)), g = [0, 1].map((i) => [min(...Q.map((q) => q[i])), max(...Q.map((q) => q[i]))]), r = rand * max(g[0][1] - g[0][0], g[1][1] - g[1][0], 20);
    const x0 = max(0, floor(g[0][0] - r)), y0 = max(0, floor(g[1][0] - r)), x1 = min(this.px[0], ceil(g[0][1] + r)), y1 = min(this.px[1], ceil(g[1][1] + r));
    return x1 - x0 < 4 || y1 - y0 < 4 ? null : { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
  }
  /** Kamera auf einen Ausschnitt in Bildpunkten stellen */
  stelle(r = { x: 0, y: 0, w: this.px[0], h: this.px[1] }) { const [W, H, x, y] = this.voll.map((v) => v * this.k); this.kamera.setViewOffset(W, H, x + r.x, y + r.y, r.w, r.h); return r; }
  /** Ausschnitt in Einheiten fürs Paket */
  einheiten(r) { return Object.fromEntries(Object.entries(r).map(([n, v]) => [n, round((v / this.k) * 10) / 10])); }
  drin([x, y], rand = 0) { return x >= rand && y >= rand && x <= this.w - rand && y <= this.h - rand; }
}
const quader = ([x0, z0, x1, z1], y0, y1) => [y0, y1].flatMap((y) => [[x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1]]);

/* ------------------------------------------------------------------------ */
/*  Bilder                                                                   */
/* ------------------------------------------------------------------------ */
function leinwand(w, h, malen) { const c = document.createElement("canvas"); c.width = w; c.height = h; if (malen) malen(c.getContext("2d", { willReadFrequently: true })); return c; }
const kopie = (von) => leinwand(von.width, von.height, (g) => g.drawImage(von, 0, 0));
const daten = (c) => c.getContext("2d", { willReadFrequently: true }).getImageData(0, 0, c.width, c.height);
/** Als WebP speichern; kann der Browser das nicht (Safari), als JPG bzw. mit Durchsichtigem als PNG */
async function kodiere(c, frei) {
  const als = (typ, q) => new Promise((ok, err) => c.toBlob((b) => (b ? ok(b) : err(new Error("Bild nicht speicherbar"))), typ, q));
  const b = await als("image/webp", 0.88);
  if (b.type === "image/webp") return { b, e: "webp" };
  return frei ? { b: await als("image/png"), e: "png" } : { b: await als("image/jpeg", 0.9), e: "jpg" };
}
/** Lichtebene auf das beschneiden, was leuchtet; null, wenn nichts zu sehen ist */
function beschneide(c, r) {
  const { data, width: W, height: H } = daten(c);
  let x0 = W, y0 = H, x1 = -1, y1 = -1;
  for (let y = 0, i = 0; y < H; y++) for (let x = 0; x < W; x++, i += 4) if (max(data[i], data[i + 1], data[i + 2]) * data[i + 3] > 8 * 255) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  if (x1 - x0 < 4 || y1 - y0 < 4) return null;
  const w = x1 - x0 + 1, h = y1 - y0 + 1;
  return { c: leinwand(w, h, (g) => g.drawImage(c, -x0, -y0)), r: { x: r.x + x0, y: r.y + y0, w, h } };
}
/** Auto als Ebene: deckend, wo die Schablone das Auto zeigt, dazu sein Schatten aus dem Vergleich mit dem Bild ohne Auto */
function autoEbene(ohne, mit, schablone) {
  const A = daten(ohne), B = daten(mit), M = daten(schablone), W = A.width, H = A.height, hell = (d, i) => d[i] * 0.21 + d[i + 1] * 0.72 + d[i + 2] * 0.07, dunkel = new Float32Array(W * H);
  for (let i = 0; i < W * H; i++) dunkel[i] = (hell(A.data, i * 4) - hell(B.data, i * 4)) / (hell(A.data, i * 4) + 12);
  // über 5 × 5 Bildpunkte mitteln, damit Rauschen keinen Schatten ergibt
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    let s = 0, n = 0;
    for (let j = max(0, y - 2); j <= min(H - 1, y + 2); j++) for (let i = max(0, x - 2); i <= min(W - 1, x + 2); i++) if (!M.data[(j * W + i) * 4 + 3]) { s += dunkel[j * W + i]; n++; }
    const i = (y * W + x) * 4, t = min(1, max(0, ((n ? s / n : 0) - 0.05) / 0.12)), rand = min(1, min(x, y, W - 1 - x, H - 1 - y) / 8);
    B.data[i + 3] = max(M.data[i + 3], round(255 * t * t * (3 - 2 * t) * rand));
  }
  return leinwand(W, H, (g) => g.putImageData(B, 0, 0));
}

/* ------------------------------------------------------------------------ */
/*  ZIP (ohne Verdichten, die Bilder sind es schon)                          */
/* ------------------------------------------------------------------------ */
let crcT = null;
function crc32(d) {
  if (!crcT) crcT = Uint32Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n >>> 0; });
  let c = 0xffffffff;
  for (let i = 0; i < d.length; i++) c = crcT[(c ^ d[i]) & 255] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}
/** dateien = [[Name, Blob]] → Blob */
async function zip(dateien) {
  const teile = [], liste = [], jetzt = new Date(), zeit = (jetzt.getHours() << 11) | (jetzt.getMinutes() << 5) | (jetzt.getSeconds() >> 1), tag = ((jetzt.getFullYear() - 1980) << 9) | ((jetzt.getMonth() + 1) << 5) | jetzt.getDate();
  let ort = 0;
  const satz = (felder) => { const b = new DataView(new ArrayBuffer(felder.reduce((s, f) => s + f[0], 0))); let o = 0; for (const [n, v] of felder) { if (n === 4) b.setUint32(o, v, true); else b.setUint16(o, v, true); o += n; } return b.buffer; };
  for (const [name, blob] of dateien) {
    const d = new Uint8Array(await blob.arrayBuffer()), n = new TextEncoder().encode(name), kopf = [[2, 20], [2, 0x800], [2, 0], [2, zeit], [2, tag], [4, crc32(d)], [4, d.length], [4, d.length], [2, n.length], [2, 0]];
    teile.push(satz([[4, 0x04034b50], ...kopf]), n, d);
    liste.push(satz([[4, 0x02014b50], [2, 20], ...kopf, [2, 0], [2, 0], [2, 0], [4, 0], [4, ort]]), n);
    ort += 30 + n.length + d.length;
  }
  const g = liste.reduce((s, x) => s + x.byteLength, 0);
  return new Blob([...teile, ...liste, satz([[4, 0x06054b50], [2, 0], [2, 0], [2, dateien.length], [2, dateien.length], [4, g], [4, ort], [2, 0]])], { type: "application/zip" });
}

/* ------------------------------------------------------------------------ */
/*  Szenen                                                                   */
/* ------------------------------------------------------------------------ */
/** Werkstoffe fürs Rechnen: echtes Glas statt der durchscheinenden Fläche der Vorschau */
function glas(M) {
  const n = { roughness: 0, metalness: 0, transmission: 1, ior: 1.5, thickness: 0, vertexColors: true, userData: { glas: true } };
  return new Map([[M.glas, new T.MeshPhysicalMaterial({ ...n, color: "#ffffff" })], [M.klar, new T.MeshPhysicalMaterial({ ...n, color: "#e8f0f2", side: T.DoubleSide })]]);
}
/** Alles, was fürs Rechnen gebraucht wird: Haus, Etagen, Blickfelder. Braucht noch keine Lichtberechnung, damit die Bedienung den Umfang kennt. */
function planen(V, q, stufe) {
  const { m, L, floors } = q, D = L.hausbau, s = STUFEN[stufe], H = baueHaus(m, L, floors);
  if (H.fehlt) return H;
  const etagen = innenEtagen(L, floors).map(({ f }) => baueEtage(m, L, floors, f.id)), fehlt = etagen.find((E) => E.fehlt);
  if (fehlt) return fehlt;
  V.D = D; V.H = H;
  // Räume: Kennung = Bereich; kommt er auf einer weiteren Etage vor (Treppenhaus), mit der Etage dahinter
  const raeume = {}, ids = new Map();
  for (const E of etagen) for (const r of E.raeume) if (r.area) { let id = kennung(r.area); if (raeume[id]) id = kennung(`${id.slice(0, 24)}_${kennung(E.id)}`); let n = 2; while (raeume[id]) id = `${kennung(r.area).slice(0, 36)}_${n++}`; raeume[id] = r.area; ids.set(`${E.id}|${r.key}`, id); }
  const raumId = (E, key) => ids.get(`${E && E.id}|${key}`) || "";
  // außen: wie in der Vorschau gemerkt; am Handy dieselbe Richtung, so weit weg, dass das Haus ins Hochformat passt
  const blick = D.blick && D.blick.d ? D.blick : V.standardBlick(), wand = new Blickfeld(kameraBei(blick, 33, 1.6), ...WAND, s.b / WAND[0]);
  const B = [...D.anbauten.map((a) => { const r = hypot(a.b, a.t) / 2; return [a.x - r, a.y - r, a.x + r, a.y + r]; }), H.box].reduce((a, b) => [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]);
  const hb = { ...blick, x: (B[0] + B[2]) / 2, y: H.spitze * 0.42, z: (B[1] + B[3]) / 2 };
  let handy;
  for (let i = 0; i < 6; i++) { handy = new Blickfeld(kameraBei(hb, 33, HANDY[0] / HANDY[1]), ...HANDY, (s.b * 0.5) / HANDY[0]); const P = quader(B, 0, H.spitze).map((p) => handy.punkt(p)), X = P.map((p) => p[0]), Y = P.map((p) => p[1]); hb.d = max(9, hb.d * max((max(...X) - min(...X)) / (HANDY[0] * 0.96), (max(...Y) - min(...Y)) / (HANDY[1] * 0.6))); }
  // Etagen: ein Ausschnitt für alle, damit sie übereinander passen
  const U = etagen.map((E) => E.box).reduce((a, b) => [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]);
  V.kamera.aspect = 1.36; V.E = { box: U };
  const eb = { ...V.standardInnen(), ...((D.innen || {}).blick || {}) }, ek = kameraBei(eb, 17, 1.36), roh = new Blickfeld(ek, 1360, 1000, 1), P = etagen.flatMap((E) => E.U.flat().flatMap(([x, z]) => [-0.3, 1.45].map((y) => roh.punkt([x, y, z]))));
  const [x0, x1, y0, y1] = [min(...P.map((p) => p[0])) - 12, max(...P.map((p) => p[0])) + 12, min(...P.map((p) => p[1])) - 12, max(...P.map((p) => p[1])) + 12], z = ETAGE_W / max(x1 - x0, y1 - y0), ew = round((x1 - x0) * z), eh = round((y1 - y0) * z);
  const etage = new Blickfeld(ek, ew, eh, s.e / ETAGE_W, [1360 * z, 1000 * z, x0 * z, y0 * z]);
  /** Raum aus der Nähe: dieselbe Kamera, der Raum links der Mitte, weil rechts die Karten liegen */
  const nahFeld = (r) => {
    const Q = r.pts.flatMap(([x, y]) => [0, SCHNITT].map((h) => roh.punkt([x, h, y]))), a = [0, 1].map((i) => [min(...Q.map((p) => p[i])), max(...Q.map((p) => p[i]))]), g = min((NAH[0] * 0.58) / (a[0][1] - a[0][0]), (NAH[1] * 0.82) / (a[1][1] - a[1][0]));
    return new Blickfeld(ek, ...NAH, s.b / NAH[0], [1360 * g, 1000 * g, ((a[0][0] + a[0][1]) / 2) * g - NAH[0] * 0.4, ((a[1][0] + a[1][1]) / 2) * g - NAH[1] * 0.5]);
  };
  return { H, D, etagen, raeume, raumId, wand, handy, etage, nahFeld, s, blick, nah: !!q.nah };
}
/** Aufwand in Bildpunkt-Durchläufen { aussen, innen, bilder }; Ausschnitte (Licht in Fenstern, Autos) sind geschätzt */
function aufwand(X) {
  const f = (b) => b.px[0] * b.px[1], { s } = X, raeume = X.etagen.reduce((n, E) => n + E.raeume.filter((r) => r.area).length, 0), n = X.etagen.length, a = X.D.autos.length, nah = X.nah ? raeume : 0;
  const g = f(X.wand) + f(X.handy);
  return { aussen: g * s.p * 3 * (1 + a * 0.08) + g * s.l * raeume * 0.03, innen: f(X.etage) * (n * 3 * s.p + raeume * s.l) + nah * NAH[0] * NAH[1] * X.wand.k ** 2 * 0.58 * (3 * s.p + s.l), bilder: 6 * (1 + a) + n * 4 + raeume * 2 + nah * 4 };
}
/** Geschätzte Dauer in Sekunden auf einem Rechner mit guter Grafikkarte */
const dauer = (X) => { const a = aufwand(X); return a.aussen / TEMPO.aussen + a.innen / TEMPO.innen + 20; };

/** Umfang vorab, ohne die Vorschau V zu verstellen: { dauer in Sekunden, bilder } oder { fehlt } */
function umfang(V, q, stufe) {
  const W = Object.create(V); W.kamera = V.kamera.clone();
  const X = planen(W, q, stufe);
  return X.fehlt ? X : { dauer: dauer(X), bilder: aufwand(X).bilder };
}

/** Außenszene: Haus, Anbauten, Autos, Umgebung; Fenster je Raum einzeln beleuchtbar */
function aussenSzene(V, X) {
  V.baue(X.H, X.D);
  const S = new T.Scene(), { H, D } = X, M = V.M, neu = glas(M), licht = new Map(), oben = X.etagen[X.etagen.length - 1], eigene = [...neu.values()];
  const { haus, dazu, umgebung } = V.teile;
  S.add(haus, dazu, umgebung);
  const raumVon = (w) => {
    if (w.art === "fenster") { const E = X.etagen.find((e) => e.id === w.floor), f = E && E.fenster.find((q) => q.i === w.i); return f ? X.raumId(E, f.raum) : ""; }
    if (w.art === "teile" && D.teile[w.i].k === "fenster") { const r = raumBei(oben, D.teile[w.i].x, D.teile[w.i].y); return r ? X.raumId(oben, r.key) : ""; }
    return "";
  };
  for (const g of haus.children) {
    const id = g.userData.wahl ? raumVon(g.userData.wahl) : "";
    if (!id) continue;
    if (!licht.has(id)) {
      const innen = M.innen.clone(), vorhang = M.weiss.clone(); innen.emissive.set("#ffb060"); vorhang.emissive.set("#ffc27c"); innen.emissiveIntensity = vorhang.emissiveIntensity = 0;
      licht.set(id, { innen, vorhang, netze: [] }); eigene.push(innen, vorhang);
    }
    const l = licht.get(id);
    g.traverse((o) => { if (o.isMesh) { if (o.material === M.innen) { o.material = l.innen; l.netze.push(o); } else if (o.material === M.weiss) o.material = l.vorhang; } });
  }
  S.traverse((o) => { if (o.isMesh && neu.has(o.material)) o.material = neu.get(o.material); });
  // Lampe über jeder Haustür
  const lampen = [];
  for (const w of H.etagen[0].waende) for (const f of w.fenster) if (f.k === "haustuer") {
    const u = (f.u0 + f.u1) / 2, l = new T.RectAreaLight("#ffc27a", 1, 0.35, 0.35); l.position.set(w.p[0] + w.d[0] * u + w.n[0] * 0.35, f.y1 + 0.18, w.p[1] + w.d[1] * u + w.n[1] * 0.35); l.lookAt(l.position.x, 0, l.position.z + 0.0001); l.visible = false; lampen.push(l); S.add(l);
  }
  const autos = dazu.children.filter((g) => g.userData.wahl.art === "autos");
  autos.forEach((g) => { g.visible = false; });
  return { szene: S, sonne: gestirn(S), autos, licht,
    lampen: (k) => lampen.forEach((l) => { l.visible = k > 0; l.intensity = k * 60; }),
    fenster: (id) => licht.forEach((l, k) => { l.innen.emissiveIntensity = k === id ? 2.2 : 0; l.vorhang.emissiveIntensity = k === id ? 0.9 : 0; }),
    ende: () => eigene.forEach((x) => x.dispose()) };
}
/** Szene einer Etage: Modell und je Raum eigene Leuchtflächen knapp über den Wänden */
function etagenSzene(V, X, E) {
  const S = new T.Scene();
  V.innen = true; V.baueEtage(E, X.D); S.add(V.teile.etage);
  const g = glas(V.M), eigene = [...g.values()], neu = new Map(), lichter = {};
  S.traverse((o) => { if (o.isMesh && (g.has(o.material) || o.material.transparent)) { if (!neu.has(o.material)) neu.set(o.material, g.get(o.material) || eigene[1]); o.material = neu.get(o.material); } });
  for (const r of E.raeume) lichter[r.key] = leuchtflaechen(r.pts).map(([x0, y0, x1, y1]) => { const l = new T.RectAreaLight("#ffbf78", 5.2, (x1 - x0) * 0.62, (y1 - y0) * 0.62); l.position.set((x0 + x1) / 2, 1.62, (y0 + y1) / 2); l.lookAt(l.position.x, 0, l.position.z + 0.0001); l.visible = false; S.add(l); return l; });
  return { szene: S, sonne: gestirn(S), raum: (key) => Object.entries(lichter).forEach(([k, l]) => l.forEach((x) => { x.visible = k === key; })), ende: () => eigene.forEach((x) => x.dispose()) };
}

/* ------------------------------------------------------------------------ */
/*  Punkte am Haus                                                           */
/* ------------------------------------------------------------------------ */
/** Prüft, ob ein Ort von der Kamera aus zu sehen ist (höchstens 0,6 m davor steht etwas) */
function sichtbar(szene, b) {
  const ray = new T.Raycaster(), von = b.kamera.position;
  return (p) => { const z = new T.Vector3(...p), d = z.distanceTo(von); ray.set(von, z.sub(von).normalize()); ray.far = d - 0.6; return !ray.intersectObject(szene, true).some((h) => h.object.isMesh && h.object.visible); };
}
/** Fenster und Türen je Wand: { id, name, raum, art, ecken (oben links … unten links), mitte, w } */
function oeffnungen(X) {
  const out = [];
  for (const e of X.H.etagen) for (const w of e.waende) for (const f of w.fenster) {
    const E = X.etagen.find((q) => q.id === e.id), g = E && E.fenster.find((q) => q.i === f.i), r = g && E.raeume.find((q) => q.key === g.raum), o = (u, y) => [w.p[0] + w.d[0] * u - w.n[0] * 0.05, y, w.p[1] + w.d[1] * u - w.n[1] * 0.05];
    out.push({ id: kennung(`${kennung(e.id).slice(0, 34)}_${f.i}`), k: f.k, name: r ? r.name : "", raum: r ? X.raumId(E, r.key) : "", ecken: [o(f.u0, f.y1), o(f.u1, f.y1), o(f.u1, f.y0), o(f.u0, f.y0)], mitte: o((f.u0 + f.u1) / 2, (f.y0 + f.y1) / 2), w });
  }
  return out;
}
/** Außenansicht in der Beschreibung, noch ohne Bilder: Fenster, Türen, Tore, Kameras, PV, Akku, Wallbox, Haus und Rollos */
function aussenAngaben(X, b, szene, kameras) {
  const { H, D } = X, sieht = sichtbar(szene, b), punkte = [], O = oeffnungen(X).filter((o) => sieht(o.mitte) && b.drin(b.punkt(o.mitte), 4)), u1 = (v) => round(v * 10) / 10;
  const dazu = (art, name, p, raum) => { const [x, y] = b.punkt(p); if (b.drin([x, y], 4)) punkte.push({ art, name, ...(raum ? { raum } : {}), x: u1(x), y: u1(y) }); };
  const gesehen = new Set();
  for (const o of O) {
    const art = o.k === "haustuer" || o.k === "bodentief" ? "tuer" : o.k === "tor" ? "tor" : "fenster", key = `${art}|${o.raum}`;
    // Haustür und Tor finden ihren Kontakt über den Namen, Fenster über den Raum: je Raum und Art ein Punkt
    if (o.k === "haustuer") dazu("tuer", "Haustür", o.mitte); else if (o.k === "tor" || !gesehen.has(key)) { gesehen.add(key); dazu(art, o.k === "tor" ? "Garagentor" : o.name, o.mitte, o.raum); }
  }
  const vorn = (a, y) => { const r = ((a.r || 0) * PI) / 180; return [a.x + (sin(r) * a.t) / 2, y, a.y + (cos(r) * a.t) / 2]; }, garage = D.anbauten.filter((a) => a.k === "garage" || a.k === "carport");
  for (const a of garage) if (a.k === "garage" && sieht(vorn(a, 1.2))) dazu("tor", "Garagentor", vorn(a, 1.2));
  D.pv.forEach((q, i) => { const g = module(H, q, D.teile); if (g && g.orte.length) { const p = [0, 1, 2].map((k) => g.orte.reduce((s, o) => s + o[k], 0) / g.orte.length); p[1] += 0.2; if (sieht(p)) dazu("pv", D.pv.length > 1 ? `PV-Feld ${i + 1}` : "PV-Anlage", p); } });
  for (const c of kameras) if (sieht(c.p)) dazu("kamera", c.name, c.p);
  // Haus und Akku an die breiteste Wand, die man sieht; Wallbox an Garage, Carport oder die Wand
  const W = H.etagen[0].waende.map((w) => ({ w, ort: (t, y) => [w.p[0] + w.d[0] * w.l * t + w.n[0] * 0.05, y, w.p[1] + w.d[1] * w.l * t + w.n[1] * 0.05] })).filter(({ ort }) => sieht(ort(0.5, 1.6))).map((x) => ({ ...x, br: abs(b.punkt(x.ort(1, 1))[0] - b.punkt(x.ort(0, 1))[0]) })).sort((a, c) => c.br - a.br)[0];
  if (W) { dazu("haus", "Haus", W.ort(0.5, H.etagen[0].y0 + H.etagen[0].h * 0.75)); dazu("akku", "Akku", W.ort(0.15, 0.9)); }
  if (garage.length) dazu("wallbox", "Wallbox", vorn(garage[0], 1.3)); else if (W) dazu("wallbox", "Wallbox", W.ort(0.88, 1.2));
  const raeume = [];
  for (const o of O) if (o.raum && !raeume.some((r) => r.id === o.raum)) { const [x, y] = b.punkt(o.mitte); raeume.push({ id: o.raum, name: o.name, x: u1(x), y: u1(y), flaechen: [] }); }
  const rollos = O.filter((o) => o.raum && (o.k === "fenster" || o.k === "bodentief")).map((o) => {
    const e = o.ecken.map((p) => b.punkt(p).map(u1));
    return { id: o.id, name: o.name, raum: o.raum, ecken: e[0][0] <= e[1][0] ? e : [e[1], e[0], e[3], e[2]] };
  }).filter((r) => r.ecken.every((p) => b.drin(p)));
  return { w: b.w, h: b.h, bilder: {}, raeume, autos: [], rollos, punkte };
}

/* ------------------------------------------------------------------------ */
/*  Ablauf                                                                   */
/* ------------------------------------------------------------------------ */
/** Alle Bilder rechnen und packen. q: { m, L (Entwurf), floors, nah, name, kameras: [{ floor, e, x, y, name }] }, merk = Map für fertige Bilder.
 *  o: { zeige(Leinwand), stand({ text, anteil, rest }), abbruch() }. Antwort { zip, haus, dateien (Name → Blob), raeume (Raum → Bereich), abdruck }. */
async function erzeuge(q, stufe, merk, o) {
  const V = await ladeAnsicht(), ab = abdruck(q.L);
  let R = null, S = null;
  try {
    const X = planen(V, q, stufe);
    if (X.fehlt) throw new Error(X.fehlt);
    o.stand({ text: "Himmel und Licht werden vorbereitet …", anteil: 0 }); await takt();
    R = await ladeRechner(V.r);
    const { s } = X, vor = `${ab}|${stufe}|`, dateien = new Map(), ziel = X.blick.az, himmelNach = {}, H = (art) => himmelNach[art] || (himmelNach[art] = himmel(art, [-sin(ziel - 0.45), -cos(ziel - 0.45)]));
    for (const k of [...merk.keys()]) if (!k.startsWith(vor)) merk.delete(k);
    const A = aufwand(X), summe = A.aussen / TEMPO.aussen + A.innen / TEMPO.innen;
    let weg = 0, gerechnet = 0, start = 0;
    const last = (a) => (a.w * a.h * a.proben) / (a.frei ? TEMPO.innen : TEMPO.aussen);
    /** Ein Bild rechnen; danach steht es auf der Leinwand, die zurückkommt */
    const rechne = async (text, b, r, a) => {
      a = { ...a, w: r.w, h: r.h }; b.stelle(r);
      let c = null;
      const l = last(a);
      await R.bild(a, { abbruch: o.abbruch, zeige: (x) => { c = x; o.zeige(x); }, stand: (t) => {
        if (t.phase === "vorbereiten") { o.stand({ text: "Grafikkarte wird vorbereitet, einmalig …", anteil: min(0.99, weg / summe) }); return; }
        start = start || performance.now();
        const jetzt = gerechnet + l * t.anteil, ms = performance.now() - start;
        o.stand({ text, anteil: min(0.99, (weg + l * t.anteil) / summe), rest: jetzt > summe * 0.01 && ms > 4000 ? (ms / jetzt) * max(0, summe - weg - l * t.anteil) : null });
      } });
      gerechnet += l; weg += l;
      return kopie(c);
    };
    /** Gemerktes Bild nehmen oder machen(); { c: Leinwand (nur wenn halten), b, e, r } oder null (nichts zu sehen) */
    const bild = async (name, frei, machen, halten) => {
      const k = vor + name;
      if (!merk.has(k)) { if (o.abbruch()) throw new Abbruch("abgebrochen"); const x = await machen(); merk.set(k, x && { ...(await kodiere(x.c, frei)), r: x.r, l: x.l || 0, ...(halten ? { c: x.c } : {}) }); } else if (merk.get(k)) weg += merk.get(k).l;
      const x = merk.get(k);
      if (!x) return null;
      dateien.set(`${name}.${x.e}`, x.b);
      return { ...x, name: `${name}.${x.e}` };
    };
    const ganz = (b) => ({ x: 0, y: 0, w: b.px[0], h: b.px[1] }), mitLast = (c, r, a) => ({ c, r, l: last({ ...a, w: r.w, h: r.h }) });
    const haus = { format: 1, name: q.name || "Mein Haus", stand: new Date().toLocaleDateString("sv-SE"), etagen: [], aussen: {}, nah: {} };

    // ---------- außen ----------
    o.stand({ text: "3D-Modell wird für die Lichtberechnung vorbereitet …", anteil: 0 }); await takt();
    S = aussenSzene(V, X);
    const AUSSEN = {
      tag: { umgebung: H("tag"), belichtung: 0.52, setzen: () => { S.lampen(0); S.sonne(9, "#ffe9cc", ziel - 0.95, 0.85, 0.03); } },
      abend: { umgebung: H("abend"), belichtung: 1.3, setzen: () => { S.lampen(0.3); S.sonne(0); } },
      nacht: { umgebung: H("nacht"), belichtung: 2.6, setzen: () => { S.lampen(0.14); S.sonne(0.07, "#a9c0ff", ziel + 0.5, 0.8, 0.05); } },
    };
    /** Szene und Kamera für die Lichtberechnung bereitstellen; neu sortiert wird nur eine andere Szene */
    let geladen = "", mitKamera = null;
    const laden = (id, szene, kamera) => {
      if (geladen !== id) R.lade(szene, kamera); else if (mitKamera !== kamera) R.pt.setCamera(kamera);
      R.szene = szene; R.kamera = mitKamera = kamera; geladen = id;
    };
    const kameras = (q.kameras || []).flatMap((c) => { const E = X.etagen.find((e) => e.id === c.floor), h = X.H.etagen.find((e) => e.id === c.floor); return E && h ? [{ name: c.name, p: [(c.x - E.cx) / E.ppm, h.y0 + 2.3, (c.y - E.cy) / E.ppm] }] : []; });
    const sichten = [["wand", "Außen", X.wand], ["handy", "Außen fürs Handy", X.handy]];
    for (const [key, name, b] of sichten) {
      b.kamera.clearViewOffset(); S.szene.updateMatrixWorld(true);
      const a = haus.aussen[key] = aussenAngaben(X, b, S.szene, kameras);
      for (const z of ZEITEN) {
        const J = AUSSEN[z], w = { ...J, hintergrund: true, proben: s.p };
        const x = await bild(`${key}-${z}`, false, async () => { laden("aussen", S.szene, b.kamera); S.fenster(null); J.setzen(); return mitLast(await rechne(`${name}, ${ZEIT[z]}`, b, ganz(b), w), ganz(b), w); }, true);
        a.bilder[z] = x.name;
      }
      // Licht je Raum: nur um seine Fenster herum
      for (const [id, l] of S.licht) {
        const P = l.netze.flatMap((n) => { n.geometry.computeBoundingBox(); const g = n.geometry.boundingBox; return quader([g.min.x, g.min.z, g.max.x, g.max.z], g.min.y, g.max.y); }), r = b.rahmen(P, 0.5), w = { belichtung: 1.1, proben: s.l };
        const x = r && a.raeume.some((q) => q.id === id) && await bild(`${key}-licht-${id}`, false, async () => { laden("aussen", S.szene, b.kamera); S.lampen(0); S.sonne(0); S.fenster(id); const c = beschneide(await rechne(`${name}, Licht in den Fenstern`, b, r, w), r); return c && { ...c, l: last({ ...w, ...r }) }; });
        if (x) a.raeume.find((q) => q.id === id).licht = { bilder: { abend: x.name }, ...b.einheiten(x.r) };
      }
    }
    // Autos: je Auto eine eigene Szene, gerechnet nur der Ausschnitt um das Auto und seinen Schatten
    for (const g of S.autos) {
      const auto = X.D.autos[g.userData.wahl.i], id = kennung(auto.id);
      S.autos.forEach((x) => { x.visible = x === g; }); S.szene.updateMatrixWorld(true);
      const k = new T.Box3().setFromObject(g);
      for (const [key, name, b] of sichten) {
        const r = b.rahmen([...quader([k.min.x - 1.5, k.min.z - 1.5, k.max.x + 1.5, k.max.z + 1.5], 0, 0.02), ...quader([k.min.x, k.min.z, k.max.x, k.max.z], 0, k.max.y)]);
        if (!r) continue;
        let M = null;
        const schablone = () => { if (!M) { R.szene = S.szene; R.kamera = b.kamera; b.stelle(r); M = kopie(R.schablone(r.w, r.h, (n) => n.parent === g)); } return M; }, ebene = { bilder: {} };
        const d = daten(schablone()).data; let n = 0;
        for (let i = 3; i < d.length; i += 4) if (d[i] > 127) n++;
        if (n < 30) continue;                                       // in der Garage oder verdeckt
        for (const z of ZEITEN) {
          const J = AUSSEN[z], w = { ...J, hintergrund: true, proben: s.p }, grund = merk.get(`${vor}${key}-${z}`).c;
          const x = await bild(`${key}-${id}-${z}`, true, async () => { laden(`auto|${id}`, S.szene, b.kamera); S.fenster(null); J.setzen(); const c = await rechne(`${name}, ${auto.name}, ${ZEIT[z]}`, b, r, w); return mitLast(autoEbene(leinwand(r.w, r.h, (q) => q.drawImage(grund, -r.x, -r.y)), c, schablone()), r, w); });
          ebene.bilder[z] = x.name;
        }
        const [x, y] = b.punkt([(k.min.x + k.max.x) / 2, k.max.y + 0.5, (k.min.z + k.max.z) / 2]);
        haus.aussen[key].autos.push({ id, name: auto.name, x: round(max(0, min(b.w, x))), y: round(max(0, min(b.h, y))), ebene: { ...ebene, ...b.einheiten(r) } });
      }
    }
    // Sicherheit zeigt dieselben Bilder, Energie nimmt ohne eigene Ansicht ohnehin „wand“
    haus.aussen.sicherheit = haus.aussen.wand;
    S.ende(); S = null;

    // ---------- Etagen ----------
    for (const E of X.etagen) {
      o.stand({ text: `${E.name} wird vorbereitet …`, anteil: min(0.99, weg / summe) }); await takt();
      S = etagenSzene(V, X, E); S.szene.updateMatrixWorld(true);
      const eid = kennung(E.id), az = ziel - 0.75, INNEN = {
        tag: { umgebung: H("studio"), belichtung: 0.5, setzen: () => S.sonne(2.6, "#fff0dc", az, 0.95, 0.13) },
        abend: { umgebung: H("nacht"), belichtung: 6, setzen: () => S.sonne(0.14, "#a9c0ff", az, 0.9, 0.2) },
        nacht: { umgebung: H("nacht"), belichtung: 2, setzen: () => S.sonne(0.14, "#a9c0ff", az, 0.9, 0.2) },
      };
      const raeume = E.raeume.filter((r) => r.area), angaben = (r, b) => { const [x, y] = b.punkt([r.mitte[0], 0, r.mitte[1]]), f = (v, g) => round(max(0, min(g, v)) * 10) / 10; return { id: X.raumId(E, r.key), name: r.name, x: f(x, b.w), y: f(y, b.h), flaechen: [r.pts.map(([u, v]) => { const p = b.punkt([u, 0, v]); return [f(p[0], b.w), f(p[1], b.h)]; })] }; };
      /** Tag, Abend, Nacht und das Licht der Räume einer Ansicht */
      const ansicht = async (key, name, b, L) => {
        const a = { w: b.w, h: b.h, bilder: {}, raeume: L.map((r) => angaben(r, b)) };
        for (const z of ZEITEN) {
          const J = INNEN[z], w = { ...J, frei: true, proben: s.p };
          a.bilder[z] = (await bild(`${key}-${z}`, true, async () => { laden(E.id, S.szene, b.kamera); S.raum(null); J.setzen(); return mitLast(await rechne(`${name}, ${ZEIT[z]}`, b, ganz(b), w), ganz(b), w); })).name;
        }
        for (const [i, r] of L.entries()) {
          const w = { frei: true, proben: s.l, belichtung: 1 }, x = await bild(`${key}-licht-${a.raeume[i].id}`, true, async () => { laden(E.id, S.szene, b.kamera); S.raum(r.key); S.sonne(0); const c = beschneide(await rechne(`${name}, Licht ${r.name}`, b, ganz(b), w), ganz(b)); return c && { ...c, l: last({ ...w, ...ganz(b) }) }; });
          if (x) a.raeume[i].licht = { bilder: { abend: x.name }, ...b.einheiten(x.r) };
        }
        return a;
      };
      const a = await ansicht(eid, E.name, X.etage, raeume);
      // sichtbarer Boden: Räume weiß, alles andere durchsichtig
      a.boden = (await bild(`${eid}-boden`, true, async () => { R.szene = S.szene; R.kamera = X.etage.kamera; const r = X.etage.stelle(); return { c: kopie(R.schablone(r.w, r.h, (n) => (n.parent.userData.wahl || {}).art === "raum")), r }; })).name;
      haus.etagen.unshift({ id: eid, name: E.name, ...a });
      if (X.nah) for (const r of raeume) {
        const b = X.nahFeld(r), id = X.raumId(E, r.key), n = await ansicht(`nah-${id}`, `${r.name} aus der Nähe`, b, [r]), punkt = (art, name, p) => { const [x, y] = b.punkt(p); return b.drin([x, y], 4) ? [{ art, name, raum: id, x: round(x), y: round(y) }] : []; };
        const laut = r.moebel.find((m) => m.k === "tv") || r.moebel.find((m) => m.k === "regal" || m.k === "kommode");
        haus.nah[id] = { ...n, punkte: [...E.fenster.filter((f) => f.raum === r.key).flatMap((f) => punkt(f.k === "tor" ? "tor" : f.k === "fenster" ? "fenster" : "tuer", f.k === "haustuer" ? "Haustür" : f.k === "tor" ? "Tor" : f.k === "fenster" ? "Fenster" : "Tür", [f.x, min(1.2, f.oben), f.y])), ...(laut ? punkt("lautsprecher", "Musik", [laut.x, 0.9, laut.y]) : [])] };
      }
      S.ende(); S = null;
    }
    o.stand({ text: "Paket wird gepackt …", anteil: 1 });
    return { zip: await zip([["haus.json", new Blob([JSON.stringify(haus)])], ...dateien]), haus, dateien, raeume: X.raeume, abdruck: ab, karte: R.karte };
  } finally { if (S) S.ende(); if (R) R.ende(); V.ende(); }
}

export { Abbruch, abdruck, aufwand, dauer, erzeuge, leuchtflaechen, planen, STUFEN, umfang, zip };
