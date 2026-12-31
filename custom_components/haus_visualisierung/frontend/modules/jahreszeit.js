/* Haus Visualisierung – Jahreszeit im Design „3D-Haus“: Herbstlaub, kahle Bäume und Weihnachtsbeleuchtung, soweit das Hauspaket
 * Bilder dafür hat (je Außenansicht `jahr.herbst`, `jahr.winter` und `weihnacht`, docs/hauspaket.md). Gewechselt wird an festen Tagen;
 * abweichende stehen im Layout unter hauspaket.jahr und hauspaket.weihnacht (Einstellungen → Haus → Hauspaket). Tage als „MM-TT“. */

import { isOn } from "./grundlagen.js";

/** Übliches: Herbstlaub ab, kahle Bäume von/bis (einschließlich), dazwischen und danach grün */
const JAHR = { an: true, herbst: "10-01", winter: "11-21", ende: "03-20" };
/** von leer = 1. Advent; mit Schalter zählt nur, ob er an ist */
const WEIHNACHT = { an: true, von: "", bis: "01-06", schalter: "" };

const zwei = (n) => String(n).padStart(2, "0");
const tagVon = (d) => `${zwei(d.getMonth() + 1)}-${zwei(d.getDate())}`;
/** Liegt der Tag zwischen von und bis (beide einschließlich), auch über den Jahreswechsel? */
const zwischen = (t, von, bis) => (von <= bis ? t >= von && t <= bis : t >= von || t <= bis);
/** 1. Advent: der Sonntag vor dem 25. Dezember, drei Wochen zurück */
function advent(jahr) {
  const d = new Date(jahr, 11, 24);
  d.setDate(24 - d.getDay() - 21);
  return tagVon(d);
}

/** „herbst“, „winter“ oder "" (grün); wann = früherer Zeitpunkt (Zeitreise) */
function jahreszeit(L, wann = null) {
  const J = { ...JAHR, ...((L && L.hauspaket) || {}).jahr }, t = tagVon(wann || new Date());
  if (!J.an) return "";
  if (zwischen(t, J.winter, J.ende)) return "winter";
  return zwischen(t, J.herbst, J.winter) ? "herbst" : "";
}
/** Grundbild einer Ansicht (oder Ebene eines Rollos) für Jahreszeit und Lage („tag_regen“). Schnee im Herbst: Winterbild. "" = keins, dann gilt das grüne Bild. */
function grundBild(a, zeit, lage) {
  const J = a.jahr || {}, tag = lage.split("_")[0], schnee = lage.endsWith("_schnee");
  const B = (schnee && zeit && !(J[zeit] || {})[lage] ? J.winter : J[zeit]) || {};
  return B[lage] || (!schnee && lage !== tag && B[`${tag}_bedeckt`]) || (schnee ? "" : B[tag]) || "";
}

/** Leuchtet die Weihnachtsbeleuchtung? zeit = Tageszeit im Bild */
function weihnachtAn(h, L, zeit, wann = null) {
  const W = { ...WEIHNACHT, ...((L && L.hauspaket) || {}).weihnacht }, d = wann || new Date();
  if (!W.an) return false;
  if (W.schalter) return isOn(h.states[W.schalter]);
  return (zeit === "abend" || zeit === "nacht") && zwischen(tagVon(d), W.von || advent(d.getFullYear()), W.bis);
}
const weihnachtWatch = (L) => [(((L && L.hauspaket) || {}).weihnacht || {}).schalter].filter(Boolean);

/** „10-01“ → „1.10.“ */
const tagText = (t) => (t ? `${Number(t.slice(3))}.${Number(t.slice(0, 2))}.` : "");
/** „1.10.“ → „10-01“, null, wenn es kein Tag ist */
function tagLesen(text) {
  const m = /^(\d{1,2})\.\s*(\d{1,2})\.?$/.exec(text.trim()), d = m && new Date(2024, m[2] - 1, m[1]);
  return m && d.getMonth() === m[2] - 1 && d.getDate() === Number(m[1]) ? tagVon(d) : null;
}

export { JAHR, WEIHNACHT, advent, grundBild, jahreszeit, tagLesen, tagText, weihnachtAn, weihnachtWatch };
