/* Haus Visualisierung – Hausbaukasten, Möbel als 3D-Netze: je Art aus Breite und Tiefe gebaut, Mitte im Ursprung, vorn = +z.
 * Alles bleibt unter der Schnitthöhe der Etage. Aufgerufen aus hausbau-etage.js, Arten und Maße in hausbau-innen.js (MOEBEL). */

import { SCHNITT } from "./hausbau-innen.js";
import { Bau, rgb, rnd, zw } from "./hausbau-netz.js";

const { cos, floor, max, min, PI, round, sin } = Math;
const OBEN = SCHNITT - 0.02;
const BUCH = ["#b4512f", "#2f5b6b", "#d8c8a4", "#3b3f45", "#7d8f5a", "#c99a3e", "#e6e2d8"];

function stuhl(b, M, x, z, dreh, polster = M.polster) {
  const c = cos(dreh), s = sin(dreh), o = (u, v) => [x + u * c + v * s, z - u * s + v * c], q = o(0, -0.2);
  b.weich(polster, x, 0.42, z, 0.44, 0.07, 0.44, 0.03, undefined, dreh); b.weich(polster, q[0], 0.5, q[1], 0.42, 0.4, 0.05, 0.024, undefined, dreh);
  for (const [u, v] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { const p = o(u * 0.18, v * 0.18); b.rohr(M.dunkel, [p[0], 0, p[1]], [p[0], 0.43, p[1]], 0.016, undefined, 0.016, 6); }
}
function tisch(b, M, mat, x, z, w, d, h) {
  b.box(mat, x, h - 0.045, z, w, 0.045, d);
  for (const u of [-1, 1]) for (const v of [-1, 1]) b.box(M.dunkel, x + u * (w / 2 - 0.08), 0, z + v * (d / 2 - 0.08), 0.05, h - 0.045, 0.05);
}
/** Korpus aus Brettern mit Fächern; voll(x, y, Breite) füllt ein Fach */
function faecher(b, mat, B, T, y0, h, reihen, voll) {
  const n = max(1, round(B / 0.7)), w = B / n, s = 0.03;
  for (let i = 0; i <= reihen; i++) b.box(mat, 0, y0 + (i * (h - s)) / reihen, 0, B, s, T);
  for (let i = 0; i <= n; i++) b.box(mat, -B / 2 + s / 2 + (i * (B - s)) / n, y0, 0, s, h, T);
  b.box(mat, 0, y0, -T / 2 + 0.01, B, h, 0.015);
  if (voll) for (let r = 0; r < reihen; r++) for (let i = 0; i < n; i++) voll(-B / 2 + (i + 0.5) * w, y0 + s + (r * (h - s)) / reihen, w - 0.06, (h - s) / reihen - s);
}
function buecher(b, M, x, y, z, w, h) {
  for (let p = -w / 2; p < w / 2 - 0.05;) { const d = zw(0.022, 0.05); if (rnd() > 0.15) b.box(M.farbig, x + p + d / 2, y, z, d - 0.002, min(h - 0.03, zw(0.18, 0.27)), 0.18, rgb(BUCH[floor(rnd() * 7)], 0.15)); p += d; }
}
const schublade = (b, M, B, n, y0, h, z) => { for (let i = 1; i < n; i++) b.box(M.dunkel, -B / 2 + (i * B) / n, y0 + 0.02, z, 0.008, h - 0.04, 0.006); };
function pflanze(b, M, x, y, z, g) {
  b.rohr(M.keramik, [x, y, z], [x, y + 0.32 * g, z], 0.13 * g, undefined, 0.17 * g, 20);
  for (let i = 0; i < 4; i++) b.laub(M, x + zw(-0.1, 0.1) * g, y + (0.52 + i * 0.11) * g, z + zw(-0.1, 0.1) * g, 0.19 * g, 0.16 * g, 0.19 * g, 45, 0.075 * g, "#4c7a3d");
}
function bett(b, M, B, V, breit) {
  b.box(M.holz, 0, 0.06, 0.02, breit, 0.24, V - 0.06); b.box(M.holz, 0, 0.06, -V / 2 + 0.03, breit + 0.04, 0.85, 0.06);
  b.weich(M.stoff, 0, 0.28, 0.03, breit - 0.06, 0.2, V - 0.16, 0.06); b.weich(M.polster, 0, 0.36, V * 0.16, breit + 0.02, 0.17, V * 0.62, 0.07);
  const n = breit > 1.3 ? 2 : 1;
  for (let i = 0; i < n; i++) b.weich(M.stoff, n > 1 ? (i - 0.5) * breit * 0.48 : 0, 0.46, -V / 2 + 0.33, min(0.72, breit / n - 0.12), 0.14, 0.42, 0.06, [1.05, 1.05, 1.05]);
}

/** Bauplan je Art: (Bau, Werkstoffe, Breite, Tiefe) */
const PLAN = {
  sofa(b, M, B, V) {
    const n = max(2, round((B - 0.4) / 0.8)), w = (B - 0.4) / n;
    b.weich(M.polster, 0, 0.08, 0, B, 0.3, V, 0.06); b.weich(M.polster, 0, 0.3, -V / 2 + 0.13, B, 0.5, 0.25, 0.09);
    for (const s of [-1, 1]) b.weich(M.polster, s * (B / 2 - 0.1), 0.2, 0, 0.2, 0.42, V, 0.08);
    for (let i = 0; i < n; i++) b.weich(M.polster, -B / 2 + 0.2 + (i + 0.5) * w, 0.36, 0.1, w - 0.02, 0.15, V - 0.28, 0.05, [1.12, 1.12, 1.12]);
    for (const [u, f] of [[-0.36, "#c98643"], [0.36, "#ddd6c6"]]) b.weich(M.farbig, u * B, 0.48, -V / 2 + 0.34, 0.42, 0.38, 0.13, 0.06, rgb(f), u);
  },
  sessel(b, M, B, V) {
    b.weich(M.polster, 0, 0.12, 0, B, 0.28, V, 0.07); b.weich(M.polster, 0, 0.3, -V / 2 + 0.12, B, 0.5, 0.22, 0.08);
    for (const s of [-1, 1]) b.weich(M.polster, s * (B / 2 - 0.09), 0.25, 0.03, 0.17, 0.34, V - 0.08, 0.07);
    b.weich(M.farbig, 0, 0.42, -V / 2 + 0.3, 0.38, 0.34, 0.12, 0.05, rgb("#c98643"));
  },
  couchtisch(b, M, B, V) { b.box(M.holz, 0, 0.32, 0, B, 0.05, V); b.box(M.dunkel, 0, 0.01, 0, B * 0.6, 0.31, V * 0.55); b.box(M.farbig, -B * 0.16, 0.37, 0.02, 0.3, 0.025, 0.21, rgb("#d8c8a4"), 0.3); b.rohr(M.keramik, [B * 0.25, 0.37, 0], [B * 0.25, 0.46, 0], 0.045, undefined, 0.055); },
  tv(b, M, B, V) { b.box(M.holz, 0, 0.08, 0, B, 0.38, V); schublade(b, M, B, max(2, round(B / 0.6)), 0.08, 0.38, V / 2 + 0.002); b.box(M.dunkel, 0, 0, -0.03, B - 0.2, 0.08, V - 0.15); const w = min(B * 0.85, 1.4); b.box(M.schirm, 0, 0.52, -V / 2 + 0.08, w, min(w * 0.56, OBEN - 0.54), 0.04); b.box(M.dunkel, 0, 0.46, -V / 2 + 0.1, 0.35, 0.07, 0.12); },
  esstisch(b, M, B, V) {
    const d = max(0.7, V - 1.2), n = max(1, floor((B - 0.1) / 0.6));
    tisch(b, M, M.holz, 0, 0, B, d, 0.75);
    for (let i = 0; i < n; i++) for (const s of [-1, 1]) stuhl(b, M, ((i + 0.5) / n - 0.5) * (B - 0.1), s * (d / 2 + 0.2), s < 0 ? 0 : PI);
    b.rohr(M.keramik, [0, 0.75, 0], [0, 0.81, 0], 0.09, undefined, 0.17, 20);
    for (let i = 0; i < 5; i++) b.weich(M.farbig, 0.07 * cos(i * 1.3), 0.79, 0.07 * sin(i * 1.3), 0.085, 0.085, 0.085, 0.036, rgb(["#c4452b", "#d9a12f", "#7a9a3b"][i % 3]));
  },
  kueche(b, M, B, V) {
    // links hoch (Kühlschrank), daneben Unterschränke mit Spüle und Kochfeld
    const hoch = B > 2 ? 0.62 : 0, w = B - hoch, m = hoch / 2, z = V / 2, n = max(1, round(w / 0.6));
    if (hoch) { b.weich(M.front, -B / 2 + hoch / 2, 0.02, 0, hoch - 0.02, OBEN - 0.02, V, 0.01, [0.84, 0.85, 0.87]); b.box(M.metall, -B / 2 + hoch - 0.08, 0.5, z + 0.012, 0.02, 0.6, 0.02); }
    b.box(M.front, m, 0.1, 0, w, 0.77, V - 0.03); b.box(M.dunkel, m, 0, -0.04, w - 0.02, 0.1, V - 0.12); b.box(M.platte, m, 0.87, 0, w, 0.04, V);
    for (let i = 1; i < n; i++) b.box(M.dunkel, m - w / 2 + (i * w) / n, 0.12, z - 0.012, 0.007, 0.73, 0.006);
    for (let i = 0; i < n; i++) b.box(M.metall, m - w / 2 + ((i + 0.5) * w) / n, 0.8, z - 0.005, w / n * 0.5, 0.014, 0.014);
    const s = m - w * 0.25, k = m + w * 0.27;
    b.box(M.metall, s, 0.905, 0, 0.5, 0.01, 0.4); b.box(M.dunkel, s, 0.908, 0.01, 0.42, 0.01, 0.31); b.rohr(M.metall, [s, 0.91, -0.22], [s, 1.18, -0.22], 0.014); b.rohr(M.metall, [s, 1.18, -0.22], [s, 1.15, -0.03], 0.012);
    if (w > 1.4) { b.box(M.schirm, k, 0.908, 0, 0.58, 0.008, 0.5); for (const [u, v, r] of [[-0.14, -0.11, 0.08], [0.14, -0.11, 0.07], [-0.14, 0.12, 0.07], [0.14, 0.12, 0.09]]) b.rohr(M.grau, [k + u, 0.916, v], [k + u, 0.918, v], r, undefined, r, 24); b.rohr(M.metall, [k - 0.14, 0.918, -0.11], [k - 0.14, 1.03, -0.11], 0.09, undefined, 0.09, 24); }
  },
  insel(b, M, B, V) {
    b.box(M.holz, 0, 0.02, -0.12, B - 0.08, 0.85, V - 0.32); b.box(M.platte, 0, 0.87, 0, B, 0.04, V); b.box(M.holz, -B * 0.22, 0.91, -0.1, 0.4, 0.02, 0.28); pflanze(b, M, B * 0.3, 0.91, -0.15, 0.36);
    const n = max(1, floor(B / 0.7)); for (let i = 0; i < n; i++) { const x = ((i + 0.5) / n - 0.5) * B; b.rohr(M.dunkel, [x, 0, V / 2 - 0.05], [x, 0.6, V / 2 - 0.05], 0.022); b.rohr(M.dunkel, [x, 0, V / 2 - 0.05], [x, 0.02, V / 2 - 0.05], 0.16, undefined, 0.16, 20); b.rohr(M.polster, [x, 0.6, V / 2 - 0.05], [x, 0.67, V / 2 - 0.05], 0.17, undefined, 0.17, 20); }
  },
  doppelbett(b, M, B, V) {
    const neben = B >= 2.3 ? 0.45 : 0; bett(b, M, B, V, B - 2 * neben - 0.04);
    if (neben) for (const s of [-1, 1]) { const x = s * (B / 2 - 0.22); b.box(M.holz, x, 0.1, -V / 2 + 0.24, 0.4, 0.36, 0.38); b.rohr(M.metall, [x, 0.46, -V / 2 + 0.22], [x, 0.66, -V / 2 + 0.22], 0.012); b.rohr(M.stoff, [x, 0.62, -V / 2 + 0.22], [x, 0.8, -V / 2 + 0.22], 0.12, undefined, 0.08, 20); }
  },
  einzelbett(b, M, B, V) { bett(b, M, B, V, B - 0.04); },
  schrank(b, M, B, V) { b.box(M.front, 0, 0.04, 0, B, OBEN - 0.04, V); b.box(M.dunkel, 0, 0, 0, B - 0.06, 0.04, V - 0.08); const n = max(2, round(B / 0.55)); schublade(b, M, B, n, 0.04, OBEN - 0.04, V / 2 + 0.002); for (let i = 0; i < n; i++) b.box(M.metall, -B / 2 + ((i + (i % 2 ? 0.12 : 0.88)) * B) / n, 0.75, V / 2 + 0.01, 0.014, 0.28, 0.016); },
  kommode(b, M, B, V) { b.box(M.holz, 0, 0.1, 0, B, 0.72, V); b.box(M.dunkel, 0, 0, 0, B - 0.1, 0.1, V - 0.1); for (const y of [0.34, 0.58]) b.box(M.dunkel, 0, y, V / 2 + 0.002, B - 0.04, 0.008, 0.005); for (const y of [0.22, 0.46, 0.7]) for (const u of [-0.25, 0.25]) b.box(M.metall, u * B, y, V / 2 + 0.01, 0.12, 0.012, 0.014); b.rohr(M.keramik, [-B * 0.28, 0.82, 0], [-B * 0.28, 1.02, 0], 0.06, undefined, 0.04, 16); },
  schreibtisch(b, M, B, V) {
    const z = -V / 2 + 0.37, s = z + 0.72; tisch(b, M, M.holz, 0, z, B, 0.72, 0.74);
    b.box(M.schirm, 0, 0.86, z - 0.2, 0.64, 0.35, 0.025); b.box(M.dunkel, 0, 0.74, z - 0.2, 0.2, 0.015, 0.16); b.box(M.dunkel, 0, 0.75, z - 0.21, 0.03, 0.2, 0.02); b.box(M.front, 0, 0.742, z + 0.1, 0.42, 0.015, 0.14);
    b.rohr(M.dunkel, [0, 0.08, s], [0, 0.45, s], 0.03); for (let i = 0; i < 5; i++) b.rohr(M.dunkel, [0, 0.08, s], [0.26 * cos(i * 1.257), 0.05, s + 0.26 * sin(i * 1.257)], 0.02);
    b.weich(M.dunkel, 0, 0.44, s, 0.5, 0.09, 0.46, 0.04); b.weich(M.dunkel, 0, 0.55, s + 0.22, 0.46, 0.5, 0.07, 0.03);
  },
  regal(b, M, B, V) { faecher(b, M.holz, B, V, 0.02, OBEN - 0.02, 3, (x, y, w, h) => (rnd() > 0.25 ? buecher(b, M, x, y, 0, w, h) : b.box(M.farbig, x, y, 0, w * 0.7, h * 0.7, V * 0.7, rgb(["#b98a5a", "#5f7f88", "#d9d4c8"][floor(rnd() * 3)])))); },
  garderobe(b, M, B, V) {
    b.box(M.holz, 0, 0, 0, B, 0.42, V); b.weich(M.polster, 0, 0.42, 0, B, 0.07, V, 0.03); b.box(M.holz, 0, 0.42, -V / 2 + 0.015, B, OBEN - 0.42, 0.03);
    ["#4a5a6b", "#8a4b38", "#c2b59b"].slice(0, max(1, round(B / 0.45))).forEach((f, i, A) => b.weich(M.farbig, ((i + 0.5) / A.length - 0.5) * B * 0.85, 0.62, -V / 2 + 0.12, 0.32, OBEN - 0.64, 0.14, 0.06, rgb(f)));
  },
  wc(b, M, B, V) { b.box(M.keramik, 0, 0.02, -V / 2 + 0.07, max(B, 0.4) + 0.1, 0.98, 0.14); b.weich(M.keramik, 0, 0.12, 0.05, B, 0.28, V - 0.18, 0.12); b.weich(M.keramik, 0, 0.4, 0.05, B - 0.02, 0.045, V - 0.2, 0.02); b.box(M.metall, 0, 0.82, -V / 2 + 0.145, 0.2, 0.12, 0.01); },
  waschtisch(b, M, B, V) { b.box(M.holz, 0, 0.34, 0, B, 0.42, V - 0.03); const n = B > 1.1 ? 2 : 1; for (let i = 0; i < n; i++) { const x = ((i + 0.5) / n - 0.5) * B; b.weich(M.keramik, x, 0.76, 0.02, min(0.56, B / n - 0.04), 0.13, V - 0.1, 0.05); b.box(M.grau, x, 0.886, 0.03, min(0.44, B / n - 0.14), 0.008, V - 0.22); b.rohr(M.metall, [x, 0.86, -V / 2 + 0.06], [x, 1.03, -V / 2 + 0.06], 0.013); b.rohr(M.metall, [x, 1.03, -V / 2 + 0.06], [x, 1.01, -0.02], 0.011); } },
  dusche(b, M, B, V) { b.box(M.keramik, 0, 0, 0, B, 0.05, V); b.box(M.grau, 0, 0.05, 0, B - 0.1, 0.004, V - 0.1); b.eck(M.klar, [-B / 2, 0.05, V / 2], [B / 2, 0.05, V / 2], [B / 2, OBEN, V / 2], [-B / 2, OBEN, V / 2]); b.eck(M.klar, [B / 2, 0.05, V / 2], [B / 2, 0.05, -V / 2], [B / 2, OBEN, -V / 2], [B / 2, OBEN, V / 2]); b.rohr(M.metall, [-B * 0.2, 0.6, -V / 2 + 0.05], [-B * 0.2, OBEN, -V / 2 + 0.05], 0.014); b.box(M.metall, -B * 0.2, 0.95, -V / 2 + 0.05, 0.24, 0.05, 0.05); },
  wanne(b, M, B, V) { const r = 0.09; b.box(M.keramik, 0, 0, 0, B, 0.2, V); for (const s of [-1, 1]) { b.weich(M.keramik, 0, 0.14, s * (V / 2 - r / 2), B, 0.42, r, 0.03); b.weich(M.keramik, s * (B / 2 - r), 0.14, 0, r * 2, 0.42, V, 0.03); } b.box(M.wasser, 0, 0.2, 0, B - 4 * r + 0.06, 0.2, V - 2 * r + 0.02); b.rohr(M.metall, [B / 2 - 0.09, 0.56, 0], [B / 2 - 0.09, 0.72, 0], 0.016); b.rohr(M.metall, [B / 2 - 0.09, 0.72, 0], [B / 2 - 0.25, 0.7, 0], 0.014); },
  waschmaschine(b, M, B, V) { b.weich(M.keramik, 0, 0.01, 0, B - 0.02, 0.84, V - 0.03, 0.015); b.rohr(M.metall, [0, 0.42, V / 2 - 0.02], [0, 0.42, V / 2 + 0.01], 0.2, undefined, 0.2, 28); b.rohr(M.schirm, [0, 0.42, V / 2 + 0.005], [0, 0.42, V / 2 + 0.018], 0.16, undefined, 0.16, 28); b.box(M.grau, 0, 0.74, V / 2 - 0.012, B - 0.1, 0.06, 0.008); },
  kessel(b, M, B, V) { const r = min(B, V) / 2; b.rohr(M.keramik, [0, 0.05, 0], [0, OBEN, 0], r, undefined, r, 36); b.rohr(M.dunkel, [0, 0, 0], [0, 0.05, 0], r * 0.85, undefined, r * 0.85, 24); for (const y of [0.35, 0.85]) b.rohr(M.kupfer, [0, y, -r + 0.02], [0, y, -V / 2 - 0.02], 0.022); b.box(M.schirm, 0, 0.8, r - 0.005, 0.16, 0.1, 0.02); },
  werkbank(b, M, B, V) { tisch(b, M, M.holz, 0, 0, B, V, 0.88); b.box(M.holz, 0, 0.2, 0, B - 0.12, 0.03, V - 0.12); b.box(M.grau, 0, 0.88, -V / 2 + 0.015, B, OBEN - 0.88, 0.02); b.box(M.farbig, -B * 0.28, 0.88, 0, 0.42, 0.2, 0.24, rgb("#b03a2a")); for (let i = 0; i < 5; i++) b.box(M.metall, -B * 0.1 + i * 0.16, 0.98, -V / 2 + 0.035, 0.025, 0.2, 0.012); b.box(M.farbig, B * 0.25, 0.23, 0, 0.45, 0.3, 0.34, rgb("#5f7f88")); },
  teppich(b, M, B, V) { b.box(M.teppich, 0, 0.003, 0, B, 0.014, V); b.box(M.teppich, 0, 0.017, 0, B - 0.24, 0.002, V - 0.24, [0.82, 0.84, 0.86]); },
  pflanze(b, M, B) { pflanze(b, M, 0, 0, 0, min(1.25, B / 0.42)); },
};
/** Ein Möbel { k, b, t } als Gruppe; M = Werkstoffe des Raums (hausbau-etage.js) */
function moebelGruppe(q, M, wahl) {
  const b = new Bau();
  PLAN[q.k](b, M, q.b, q.t);
  return b.gruppe(wahl);
}

export { moebelGruppe };
