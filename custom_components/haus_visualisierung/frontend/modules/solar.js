/* Haus Visualisierung – Anbindung an die Integration „Solar Visualisierung“ (eigenes Repository, falls installiert).
 * Leere Energie-Felder der Einstellungen (PV-Leistung, Akku-Ladestand, Hausverbrauch) füllt sie automatisch (nach Labels, vor Energie-Dashboard und Namen):
 * Hausverbrauch = AC-seitig berechneter Sensor der Solar-Integration, PV und Akku = Growatt-Sensoren mit ihrem Präfix.
 * Netz kommt aus Label oder Energie-Dashboard (Growatt meldet Bezug und Einspeisung getrennt, die Seite braucht einen Sensor mit Vorzeichen).
 * Dazu Sprünge von der Energie-Seite direkt auf die Ansichten der Solar-Visualisierung. */

import { esc, icon, num, powerW } from "./grundlagen.js";
import { energieAuto } from "./erkennung.js";

const SV_PANEL = "solar-visualisierung";
const SV_PLATFORM = "solar_visualisierung";
/* Ansichten, die es in der Solar-Visualisierung immer gibt (Laden und Strompreis nur mit EVCC bzw. Tibber) */
const SV_VIEWS = [["uebersicht", "Übersicht", "mdi:view-dashboard-outline"], ["technik", "Technik", "mdi:chart-areaspline"],
  ["auswertung", "Auswertung", "mdi:chart-timeline-variant-shimmer"], ["steuerung", "Steuerung", "mdi:tune-variant"]];

const svPanel = (h) => (h && h.panels && h.panels[SV_PANEL]) || null;

/* Hausverbrauch-Sensor über die Entitäts-Registry (bleibt gültig, wenn die Entitäts-ID umbenannt wurde) */
let _ents = null, _house = "";
function svHouse(h) {
  if (!h.entities) return "";
  if (h.entities !== _ents) {
    _ents = h.entities;
    const e = Object.values(h.entities).find((x) => x.platform === SV_PLATFORM && x.translation_key === "house_ac_power");
    _house = e ? e.entity_id : "";
  }
  return _house;
}

/* Rechen-Sensoren des Backends (energierechner.py): Netz und Speicher aus getrennten Sensoren, Hausverbrauch = PV + Netz − Speicher.
   Es gibt sie nur, wenn sie eingestellt sind (Einstellungen → Energie). */
const CALC_IDS = { grid: "sensor.haus_netzleistung", bat: "sensor.haus_speicherleistung", house: "sensor.haus_hausverbrauch" };
/** Rechen-Sensor k (grid, bat, house), falls eingestellt und vorhanden, sonst leer. */
function calcOwn(h, L, k) {
  const E = (L && L.energy) || {};
  const on = k === "grid" ? E.grid_import && E.grid_export : k === "bat" ? E.battery_charge && E.battery_discharge : E.house_calc;
  return on && h && h.states && h.states[CALC_IDS[k]] ? CALC_IDS[k] : "";
}

/** Energie-Sensoren der Kopfzeile: eingestellte Werte, leere Felder automatisch – Label, Solar-Integration,
 *  Energie-Dashboard von Home Assistant, zuletzt Namen (nur ohne Solar-Integration, siehe erkennung.js).
 *  `auto: false` im Kopf schaltet das ab (Karte Hausschnitt mit show_energy: false). */
function headerOf(h, L) {
  return headerAuto(h, L).v;
}
/** Wie headerOf, dazu die Herkunft je Feld (für Assistent und Einstellungen). */
function headerAuto(h, L) {
  const H = (L && L.header) || {};
  if (H.auto === false || !h || !h.states) return { v: H, src: {} };
  const src = {};
  const own = (k) => (H[k] ? ((src[k] = "eingestellt"), H[k]) : "");
  if (H.pv && H.battery && H.power && H.grid) return { v: H, src: { pv: "eingestellt", battery: "eingestellt", power: "eingestellt", grid: "eingestellt" } };
  const S = (e) => (e && h.states[e] ? e : "");
  const A = energieAuto(h), p = svPanel(h);
  const pre = (p && p.config && p.config.prefix) || "growatt_modbus";
  const sv = p ? { pv: S(`sensor.${pre}_solar_solar_total_power`), battery: S(`sensor.${pre}_battery_battery_soc`), power: S(svHouse(h)) } : {};
  // Rechen-Sensoren: Netz aus getrennten Sensoren gilt wie eingestellt, der berechnete Hausverbrauch vor den Namen
  const calc = { grid: calcOwn(h, L, "grid"), power: calcOwn(h, L, "house") };
  const pick = (k) => {
    if (H[k]) return own(k);
    const cand = [[k === "grid" && calc.grid, "berechnet"], [A.src[k] === "Label" && A[k], "Label"], [sv[k], "Solar-Visualisierung"], [A.src[k] === "Energie-Dashboard" && A[k], "Energie-Dashboard"],
      [k === "power" && calc.power, "berechnet"], [(!p || k !== "grid") && A.src[k] === "Name" && A[k], "Name"]];
    const hit = cand.find(([e]) => e);
    if (hit) src[k] = hit[1];
    return hit ? hit[0] : "";
  };
  return { v: { ...H, pv: pick("pv"), battery: pick("battery"), power: pick("power"), grid: pick("grid") }, src };
}

/* Summen über mehrere PV-Anlagen und Akkus (c = Energie-Konfiguration aus energyCfg in energie.js); hier, damit
   Kopfzeile und Schoner energie.js nicht laden müssen */
/** Gesamt-Ladestand: nach Kapazität gewichtet, wenn alle Akkus eine haben, sonst Mittelwert; null = unbekannt. */
function energySoc(h, c) {
  const v = c.bats.map((b) => ({ s: b.soc ? num(h.states[b.soc]) : null, k: b.kwh })).filter((x) => x.s !== null);
  if (!v.length) return c.bats.length ? null : c.soc ? num(h.states[c.soc]) : null;
  return v.every((x) => x.k > 0) ? v.reduce((a, x) => a + x.s * x.k, 0) / v.reduce((a, x) => a + x.k, 0) : v.reduce((a, x) => a + x.s, 0) / v.length;
}
/** Summe der PV-Leistung aller Anlagen in W (null = unbekannt), z. B. für Kopfzeile und Schoner. */
function energyPvW(h, c) {
  const v = c.pvs.map((x) => powerW(h.states[x.e])).filter((w) => w !== null);
  return v.length ? v.reduce((a, w) => a + Math.max(0, w), 0) : null;
}

/** Sprungknöpfe auf die Ansichten der Solar-Visualisierung (leer, wenn sie nicht installiert ist). */
function svJumpsHTML(h) {
  if (!svPanel(h)) return "";
  return `<span class="svjump" style="display:flex;flex-wrap:wrap;gap:6px;justify-content:flex-end">${SV_VIEWS.map(([id, t, ic]) => `<button class="pbtn" data-act="link" data-path="/${SV_PANEL}/${id}" title="Solar Visualisierung: ${esc(t)}">${icon(ic)}${esc(t)}</button>`).join("")}</span>`;
}

export { energyPvW, energySoc, CALC_IDS, calcOwn, headerAuto, headerOf, svJumpsHTML, svPanel, SV_PANEL };
