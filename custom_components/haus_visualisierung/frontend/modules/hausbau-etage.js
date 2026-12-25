/* Haus Visualisierung – Hausbaukasten, 3D-Modell einer aufgeschnittenen Etage: baut aus der Rechnung in hausbau-innen.js Wände, Böden,
 * Türen, Fenster, Treppen und Möbel. Jeder Raum hat eigene Werkstoffe mit eigenem Licht: Die Vorschau lässt damit einzelne Räume leuchten,
 * ohne dass Licht durch Wände fällt (Annäherung; durch offene Türen fällt es erst im fertig gerechneten Bild).
 * Wählbare Teile tragen userData.wahl = { art: "raum"|"moebel"|"tueren"|"treppen", floor, key?, i? }. */

import { drehe, SCHNITT } from "./hausbau-innen.js";
import { moebelGruppe } from "./hausbau-moebel.js";
import { Bau, einmal, grau, muster, rnd, saeen, T, zw } from "./hausbau-netz.js";
import { inside } from "./grundriss.js";

const { ceil, cos, hypot, max, min, PI, round, sin, sqrt } = Math;
const PLATTE = 0.3, TIEF = 0.75;    // Dicke der Bodenplatte; so tief ist ein Treppenloch zu sehen
const dielen = (h, s, l) => muster([1024, 1024], [1.6, 1.6], (g) => {
  for (let r = 0; r < 8; r++) for (let k = -1; k < 2; k++) {
    const x = k * 640 + ((r * 397) % 640), y = r * 128, t = rnd();
    g.fillStyle = `hsl(${h + t * 5} ${s + t * 8}% ${l + t * 9}%)`; g.fillRect(x, y, 640, 128);
    for (let i = 0; i < 30; i++) { g.strokeStyle = `rgba(60,35,12,${0.04 + rnd() * 0.09})`; const q = y + rnd() * 128; g.beginPath(); g.moveTo(x, q); g.bezierCurveTo(x + 200, q + zw(-6, 6), x + 420, q + zw(-6, 6), x + 640, q); g.stroke(); }
    g.fillStyle = "rgba(40,22,8,.5)"; g.fillRect(x, y, 2, 128); g.fillRect(x, y, 640, 2);
  }
});
const platten = (n, m, fuge, hell, streu) => muster([512, 512], [m, m], (g) => { g.fillStyle = fuge; g.fillRect(0, 0, 512, 512); const w = 512 / n; for (let i = 0; i < n * n; i++) { g.fillStyle = hell(zw(-streu, streu)); g.fillRect((i % n) * w + 1.5, Math.floor(i / n) * w + 1.5, w - 3, w - 3); } });
const koernung = (v0, v1, m) => muster([256, 256], [m, m], (g) => { g.fillStyle = grau(v1); g.fillRect(0, 0, 256, 256); for (let i = 0; i < 9000; i++) { g.fillStyle = grau(zw(v0, v1)); g.fillRect(rnd() * 256, rnd() * 256, 3, 1.5); } });
/** Böden: [Muster, Rauheit] */
const BODEN = {
  eiche: [() => dielen(29, 40, 56), 0.5], nuss: [() => dielen(22, 34, 26), 0.5], fliese: [() => platten(2, 0.9, "#b9bab8", (v) => grau(228 + v), 7), 0.3],
  stein: [() => platten(2, 1.4, "#77736c", (v) => `rgb(${168 + v},${162 + v},${152 + v})`, 6), 0.55], teppich: [() => koernung(165, 205, 0.5), 1], beton: [() => koernung(140, 165, 1.8), 0.9],
};

/** Werkstoffe eines Raums; `licht` = { uL: Farbe × Stärke, uP: Ort } gilt nur für sie */
function stoffe(licht) {
  const s = (o) => {
    const m = new T.MeshStandardMaterial({ roughness: 0.8, vertexColors: true, ...o });
    m.onBeforeCompile = (p) => {
      p.uniforms.uL = licht.uL; p.uniforms.uP = licht.uP;
      p.fragmentShader = p.fragmentShader.replace("#include <common>", "#include <common>\nuniform vec3 uL;\nuniform vec3 uP;")
        .replace("#include <lights_fragment_end>", "#include <lights_fragment_end>\n{ vec3 l = (viewMatrix * vec4(uP, 1.0)).xyz + vViewPosition; float q = length(l); reflectedLight.indirectDiffuse += material.diffuseColor * uL * (0.3 + 0.7 * max(dot(normal, l / q), 0.0)) / (1.0 + 0.1 * q * q); }");
    };
    m.customProgramCacheKey = () => "hausbau-raum";
    return m;
  };
  const M = {
    wand: s({ color: "#ebe8e2", roughness: 0.92 }), holz: s({ color: "#8a5a35", roughness: 0.55 }), front: s({ color: "#e3e1da", roughness: 0.45 }), platte: s({ color: "#26282b", roughness: 0.3 }), schirm: s({ color: "#090a0c", roughness: 0.15 }),
    polster: s({ color: "#44696b", roughness: 0.95 }), stoff: s({ color: "#e9e4da", roughness: 1 }), teppich: s({ color: "#cfc8ba", roughness: 1 }), keramik: s({ color: "#f3f3f1", roughness: 0.25 }), metall: s({ color: "#9ea3a7", roughness: 0.35, metalness: 0.6 }),
    kupfer: s({ color: "#b0693f", roughness: 0.4, metalness: 0.5 }), grau: s({ color: "#8d9092", roughness: 0.6 }), dunkel: s({ color: "#26282c", roughness: 0.6 }), farbig: s({ roughness: 0.9 }), blatt: s({ side: T.DoubleSide, roughness: 0.75 }),
    klar: s({ color: "#c4d6de", roughness: 0.08, transparent: true, opacity: 0.28, side: T.DoubleSide, depthWrite: false }), wasser: s({ color: "#a9cdd6", roughness: 0.1 }),
  };
  /** Boden erst anlegen, wenn ein Raum ihn hat */
  M.boden = (k) => M[`boden_${k}`] || (M[`boden_${k}`] = s({ map: einmal(`boden_${k}`, BODEN[k][0]), roughness: BODEN[k][1] }));
  return M;
}

/* ------------------------------------------------------------------------ */
/*  Netze aus den geschnittenen Flächen                                      */
/* ------------------------------------------------------------------------ */
/** Trapeze als waagrechte Fläche in der Höhe y, Muster in Metern */
function decke(b, mat, z, y) {
  for (const t of z.trapeze) {
    const P = [[t.l[0], y, t.za], [t.l[1], y, t.zb], [t.r[1], y, t.zb], [t.r[0], y, t.za]];
    b.netz(mat, P, [[0, 1, 2], [0, 2, 3]].filter((d) => { const [i, j, k] = d.map((q) => P[q]); return hypot(i[0] - j[0], i[2] - j[2]) > 1e-5 && hypot(j[0] - k[0], j[2] - k[2]) > 1e-5 && hypot(i[0] - k[0], i[2] - k[2]) > 1e-5; }), P.map((p) => [p[0], p[2]]));
  }
}
/** Senkrechte Fläche über einer Randstrecke, sichtbar von der Seite n */
function blende(b, mat, q, y0, y1) {
  const l = hypot(q.b[0] - q.a[0], q.b[1] - q.a[1]), um = -(q.b[1] - q.a[1]) * q.n[0] + (q.b[0] - q.a[0]) * q.n[1] < 0, [a, e] = um ? [q.b, q.a] : [q.a, q.b];
  if (l > 1e-4) b.eck(mat, [a[0], y0, a[1]], [e[0], y0, e[1]], [e[0], y1, e[1]], [a[0], y1, a[1]], undefined, [[0, y0], [l, y0], [l, y1], [0, y1]]);
}
/** Lage eines Teils mit Ort und Drehung wie setzeLage in hausbau-3d.js */
const lage = (q, y = 0) => new T.Matrix4().makeRotationY(((q.r || 0) * PI) / 180).setPosition(q.x, y, q.y);
/** Lage einer Öffnung: x entlang der Wand, z aus der Wand heraus (Richtung n) */
const wandLage = (q) => { const x = q.u[1] * q.n[0] - q.u[0] * q.n[1] > 0 ? [-q.u[0], -q.u[1]] : q.u; return new T.Matrix4().makeBasis(new T.Vector3(x[0], 0, x[1]), new T.Vector3(0, 1, 0), new T.Vector3(q.n[0], 0, q.n[1])).setPosition(q.x, 0, q.y); };

function fensterNetz(b, M, w) {
  b.lage = wandLage(w);
  const B = w.b, z = w.dick / 2, y0 = min(w.unten, SCHNITT), y1 = min(w.oben, SCHNITT - 0.01), t = 0.06;
  if (w.k === "tor") { const h = y1 - 0.01; for (let i = 0; i < 3; i++) b.box(M.tor, 0, 0.01 + (i * h) / 3, w.dick - 0.1, B, h / 3 - 0.012, 0.06); b.box(M.dunkel, 0, 0.01, w.dick - 0.14, B, h, 0.02); }
  else if (w.k === "haustuer") { const tb = min(B, 1.1); b.box(M.rahmen, 0, 0, z, B, 0.02, 0.09); for (const s of [-1, 1]) b.box(M.rahmen, s * (B / 2 - t / 2), 0, z, t, y1, 0.1); b.box(M.tuer, -B / 2 + tb / 2, 0.02, z, tb - 2 * t, y1 - 0.02, 0.07); if (B > 1.45) b.box(M.glas, tb / 2, 0.05, z, B - tb - t, y1 - 0.06, 0.02); b.rohr(M.metall, [-B / 2 + tb - 0.14, 0.75, z + 0.08], [-B / 2 + tb - 0.14, y1, z + 0.08], 0.016); }
  else {
    const n = max(1, round(B / (w.k === "bodentief" ? 1.1 : 0.95)));
    b.box(M.rahmen, 0, y0, z, B, t, 0.09); for (let i = 0; i <= n; i++) b.box(M.rahmen, max(-B / 2 + t / 2, min(B / 2 - t / 2, -B / 2 + (i * B) / n)), y0, z, i % n ? 0.09 : t, y1 - y0, 0.09);
    b.eck(M.glas, [-B / 2, y0 + t, z], [B / 2, y0 + t, z], [B / 2, y1, z], [-B / 2, y1, z]);
    if (y0 > 0.02) b.box(M.rahmen, 0, y0, w.dick / 4 - 0.02, B, 0.025, w.dick / 2);
  }
  b.lage = null;
}
/** Türblatt, weit geöffnet; s: 0/1 = Seite, dazu 2 = Anschlag am anderen Ende */
function tuerNetz(b, M, t) {
  b.lage = wandLage(t);
  for (const s of [-1, 1]) b.box(M.front, s * (t.b / 2 - 0.02), 0, 0, 0.04, SCHNITT - 0.008, t.dick + 0.03);
  if (!t.offen) {
    // z > 0 = Raum „nach“
    const seite = t.s & 1 ? 1 : -1, ende = t.s & 2 ? 1 : -1, br = t.b - 0.06, w = 1.4, x = ende * (t.b / 2 - 0.03), z = seite * (t.dick / 2 + 0.02);
    b.lage = b.lage.multiply(new T.Matrix4().makeRotationY(ende * seite * w).setPosition(x, 0, z));
    b.box(M.front, (-ende * br) / 2, 0.01, 0, br, SCHNITT - 0.03, 0.04);
    for (const s of [-1, 1]) b.rohr(M.metall, [-ende * (br - 0.07), 1.03, s * 0.05], [-ende * (br - 0.19), 1.03, s * 0.05], 0.011);
  }
  b.lage = null;
}
/** Stufen einer Treppe: hinauf bis zur Schnitthöhe bzw. im Loch hinunter, so weit man sieht */
function treppeNetz(b, M, t, ab) {
  const n = max(6, round(t.h / 0.18)), h = t.h / n, B = t.b / 2, V = t.t / 2;
  b.lage = lage(t);
  const stufe = (x, z, w, l, y) => { b.box(M.wand, x, ab ? -TIEF : 0, z, w, (ab ? TIEF : 0) + y - 0.035, l); b.box(M.holz, x, y - 0.035, z, w + 0.01, 0.035, l + 0.02); };
  if (t.f === "wendel") {
    const d = (2 * PI) / n, keil = (a) => [[0, 0], ...[0, 0.5, 1].map((k) => [cos(a + k * d) * (B - 0.03), sin(a + k * d) * (B - 0.03)])];
    b.rohr(M.dunkel, [0, ab ? -TIEF : 0, 0], [0, SCHNITT - 0.01, 0], 0.06, undefined, 0.06, 20);
    for (let i = 0; i < n; i++) { const y = ab ? -(i + 1) * h : (i + 1) * h; if (ab ? y < -TIEF + 0.05 : y > SCHNITT) break; b.prisma(M.holz, keil(ab ? 2 * PI - (i + 1) * d : i * d), y - 0.05, y); }
  } else {
    const u = t.f === "u", m = u ? ceil(n / 2) : n, l = (u ? max(0.8, t.t - B) : t.t) / m, w = u ? B - 0.04 : t.b;
    for (let i = 0; i < m; i++) {
      const y = ab ? -(i + 1) * h : (i + 1) * h;
      if (ab ? y < -TIEF + 0.05 : y > SCHNITT) break;
      stufe(u ? (ab ? B / 2 : -B / 2) : 0, ab && !u ? -V + (i + 0.5) * l : V - (i + 0.5) * l, w, l, y);
    }
    if (u && !ab) b.box(M.wand, 0, 0, V - t.t * 0.36, 0.06, SCHNITT - 0.01, t.t * 0.72);
  }
  b.lage = null;
}
/** Geländer am Rand eines Lochs, wo dahinter Boden ist; der Zugang bleibt frei */
function gelaender(b, M, E, t, P) {
  const im = (Q, x, z) => inside(Q, x, z);
  P.forEach((a, i) => {
    const e = P[(i + 1) % P.length], l = hypot(e[0] - a[0], e[1] - a[1]), n = [(e[1] - a[1]) / l, (a[0] - e[0]) / l], m = [(a[0] + e[0]) / 2 + n[0] * 0.12, (a[1] + e[1]) / 2 + n[1] * 0.12];
    const zugang = t.f === "gerade" ? i === 0 : t.f === "u" ? i === 2 : t.ueber ? i === P.length - 1 || i > P.length - 6 : i > P.length - 5;
    if (zugang || !E.raeume.some((r) => im(r.pts, ...m)) || E.treppen.some((q) => im(drehe(q, [[-q.b / 2, -q.t / 2], [q.b / 2, -q.t / 2], [q.b / 2, q.t / 2], [-q.b / 2, q.t / 2]]), ...m))) return;
    const k = max(1, ceil(l / 0.14)), o = (s, y) => [a[0] + (e[0] - a[0]) * s + n[0] * 0.03, y, a[1] + (e[1] - a[1]) * s + n[1] * 0.03];
    b.rohr(M.holz, o(0, 0.92), o(1, 0.92), 0.022);
    for (let j = 0; j <= k; j++) b.rohr(M.dunkel, o(j / k, 0), o(j / k, 0.92), 0.008, undefined, 0.008, 5);
  });
}

/* ------------------------------------------------------------------------ */
/*  Etage                                                                    */
/* ------------------------------------------------------------------------ */
/** Ganze Etage; A = Werkstoffe des Hauses von außen. Antwort: Gruppe mit userData.lichter { Raum: { uL, uP, flaeche } }, userData.ende() */
function etageGruppe(E, A) {
  saeen(21);
  const g = new T.Group(), lichter = {}, S = {}, aus = { uL: { value: new T.Color(0) }, uP: { value: new T.Vector3(0, 9, 0) } };
  for (const r of E.raeume) lichter[r.key] = { uL: { value: new T.Color(0) }, uP: { value: new T.Vector3(r.mitte[0], 2.1, r.mitte[1]) }, flaeche: r.flaeche };
  const M = (k) => S[k] || (S[k] = stoffe(lichter[k] || aus)), aussen = { ...M(""), ...A }, b = new Bau();
  const flaeche = (z, h) => { decke(b, M("").wand, z, h); for (const q of z.rand) blende(b, q.wo === "aussen" ? A.fassade : M(q.wo).wand, q, 0, h); };
  flaeche(E.wand, SCHNITT);
  for (const w of E.fenster) { if (w.bruestung) flaeche(w.bruestung, w.bruestung.h); fensterNetz(b, aussen, w); if (w.schwelle) decke(b, A.sockel, w.schwelle, 0.004); }
  // Bodenplatte: Rand in Fassadenfarbe, oben nur dort zu sehen, wo kein Belag liegt
  decke(b, A.sockel, E.platte, -0.004); for (const q of E.sockel.rand) blende(b, A.fassade, q, -PLATTE, 0);
  E.ab.forEach((t, i) => {
    const P = E.loecher[i], r = E.raeume.find((q) => inside(q.pts, t.x, t.y)), m = M(r ? r.key : "");
    if (!r) return;                                               // liegt hier in keiner Fläche, dann auch kein Loch
    P.forEach((a, j) => { const e = P[(j + 1) % P.length]; blende(b, m.wand, { a, b: e, n: [a[1] - e[1], e[0] - a[0]] }, -TIEF, 0); });
    b.prisma(m.dunkel, P, -TIEF - 0.02, -TIEF); treppeNetz(b, m, t, true); gelaender(b, m, E, t, P);
  });
  g.add(b.gruppe());
  for (const r of E.raeume) {
    const f = new Bau(); decke(f, M(r.key).boden(r.boden), r.belag, 0);
    g.add(f.gruppe({ art: "raum", floor: E.id, key: r.key }));
    r.moebel.forEach((q, i) => { const o = moebelGruppe(q, M(r.key), { art: "moebel", floor: E.id, key: r.key, i }); o.position.set(q.x, 0, q.y); o.rotation.y = (q.r * PI) / 180; g.add(o); });
  }
  for (const t of E.tueren) { const d = new Bau(), r = E.raeume.find((q) => q.key === (t.s & 1 ? t.nach : t.von)); decke(d, M(r.key).boden(r.boden), t.schwelle, 0.001); tuerNetz(d, M(r.key), t); g.add(d.gruppe({ art: "tueren", floor: E.id, i: t.i })); }
  for (const t of E.treppen) { const d = new Bau(), r = E.raeume.find((q) => inside(q.pts, t.x, t.y)); treppeNetz(d, M(r ? r.key : ""), t, false); g.add(d.gruppe({ art: "treppen", floor: E.id, i: t.i })); }
  g.userData.lichter = lichter;
  g.userData.ende = () => Object.values(S).forEach((m) => Object.values(m).forEach((x) => x.dispose && x.dispose()));
  return g;
}
/** Licht eines Raums in der Vorschau einschalten (an) bzw. löschen; größere Räume leuchten stärker */
function setzeLicht(g, an) { for (const [k, l] of Object.entries(g.userData.lichter)) l.uL.value.set("#ffbf78").multiplyScalar(an(k) ? 1.5 + 0.35 * sqrt(l.flaeche) : 0); }

export { etageGruppe, setzeLicht };
