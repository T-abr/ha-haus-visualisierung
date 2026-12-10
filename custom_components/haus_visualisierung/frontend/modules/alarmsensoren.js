/* Sensoren der festen Warnregeln: automatisch erkannte Sensoren je Regel, in den Einstellungen abwählbar und
   um eigene Entitäten ergänzbar. Gespeichert unter alerts.sensors = {Regel: {off: [erkannt, abgewählt], add: [ergänzt]}}.
   Die Erkennung entspricht AlertMonitor._detected (alerts.py); die Warnregeln selbst rechnet nur das Backend. */

import { dc, dom, entName, esc, hasLabel, icon } from "./grundlagen.js";
import { climRooms, humRooms } from "./klima.js";
import { labelledAreas } from "./erkennung.js";
import { postSensors } from "./briefkasten.js";
import { waterMeters } from "./wasser.js";
import { ventEntities } from "./lueftung.js";

/** Feste Regeln mit Sensoren und ihr Hinweis zur Erkennung */
const SENS_RULES = {
  contacts: "Fenster- und Türkontakte der Räume",
  window_heating: "Fenster- und Türkontakte; gemeldet wird, wenn der Raum dabei heizt",
  safety: "Rauch-, Wasser-, Gas- und andere Melder der Räume",
  locks: "Schlösser der Räume",
  garage: "Garagentore und Tore der Räume",
  battery: "Batterien aller Geräte",
  offline: "alle Geräte der Räume",
  presence_away: "Bewegungs- und Präsenzmelder der Räume",
  alarm_panel: "Alarmanlagen (alarm_control_panel)",
  mold: "Feuchtefühler der Innenräume",
  water_flow: "Wasserzähler (eingestellter oder alle mit Zählerstand); Durchflusssensoren (l/min) lassen sich ergänzen",
  fridge: "Temperaturfühler mit Kühlschrank, Gefrier, Tiefkühl … im Namen oder Label „Haus Kühlgerät“; Gefriergeräte haben eine eigene Grenze",
  frost: "Raumtemperatur von Garage, Keller, Gartenhaus, Werkstatt … bzw. Bereichen und Fühlern mit Label „Haus Frost“",
  heat: "Raumtemperatur der Innenräume (ohne die Räume der Regel „Frostgefahr“)",
  post: "Kontakte mit Briefkasten, Postkasten, Mailbox … im Namen oder Label „Haus Briefkasten“; heißt einer nach der Entnahme (Entnahme, Tür), setzt er „Post ist da“ zurück",
};

/* Temperaturregeln (wie temperaturen.py): Kühlgeräte nach Name/Label, frostgefährdete Räume nach Name/Label */
const FRIDGE_RE = /(k(ü|ue)hlschrank|k(ü|ue)hltruhe|k(ü|ue)hlger(ä|ae)t|k(ü|ue)hlbox|k(ü|ue)hlraum|gefrier|tiefk(ü|ue)hl|fridge|freezer|refrigerator)/i;
const FROST_RE = /(garage|keller|gartenhaus|gartenh(ü|ue)tte|werkstatt|wintergarten|schuppen|carport|dachboden|abstellraum)/i;
function tempDetect(h, m) {
  const temp = (e) => e.startsWith("sensor.") && dc(h.states[e]) === "temperature";
  const fridge = Object.keys(h.states).filter((e) => temp(e) && (hasLabel(h, e, "haus_kuehlgeraet")
    || FRIDGE_RE.test(`${e} ${h.states[e].attributes.friendly_name || ""}`))).sort();
  const frostAreas = new Set(labelledAreas(h, "haus_frost"));
  const isFrost = (a) => FROST_RE.test(a.name) || frostAreas.has(a.id);
  const frost = [...new Set([...m.visibleAreas.filter((a) => a.tempId && isFrost(a)).map((a) => a.tempId),
    ...Object.keys(h.states).filter((e) => temp(e) && hasLabel(h, e, "haus_frost")).sort()])];
  const heat = climRooms(m).filter((a) => !isFrost(a)).map((a) => a.tempId);
  return { fridge, frost, heat };
}

/** Automatisch erkannte Sensoren je Regel (ohne Auswahl); L für den eingestellten Wasserzähler */
function detectedSensors(h, m, L) {
  const areas = m.visibleAreas, of = (k) => areas.flatMap((a) => a.groups[k] || []), vent = new Set(Object.values(ventEntities(h, L)));
  return {
    contacts: m.agg.contacts, window_heating: m.agg.contacts,
    // Störung und Filter der Lüftung (Geräteklasse „problem“) meldet die eigene Regel „Lüftung“ (wie _detect in alerts.py)
    // … ebenso die Festplatten von UniFi Protect (Regel „Kameras“)
    safety: m.agg.safety.filter((e) => dom(e) !== "alarm_control_panel" && !vent.has(e)
      && !((h.entities || {})[e] && h.entities[e].platform === "unifiprotect" && h.states[e] && h.states[e].attributes.device_class === "problem")),
    locks: of("lock"),
    garage: of("cover").filter((e) => ["garage", "gate"].includes(dc(h.states[e]))),
    battery: m.agg.batteries, offline: m.agg.unavailable,
    presence_away: of("presence"),
    alarm_panel: m._panels || [],
    mold: humRooms(m).map((a) => a.humId),
    water_flow: waterMeters(h, L),
    ...tempDetect(h, m),
    post: postSensors(h).insert,
  };
}

const cfgOf = (L, k) => ((L.alerts && L.alerts.sensors) || {})[k] || {};

/** Sensoren, die eine Regel tatsächlich prüft: erkannte ohne abgewählte, dazu ergänzte */
function chosenSensors(det, L, k) {
  const c = cfgOf(L, k), off = new Set(c.off || []), base = det[k] || [];
  return [...new Set([...base.filter((e) => !off.has(e)), ...(c.add || []).filter((e) => e && !off.has(e))])];
}

/** Auswahl im Entwurf ändern: erkannte ab-/anwählen, ergänzte entfernen oder hinzufügen */
function setSensor(D, k, eid, on, detected) {
  const A = D.alerts, S = A.sensors = { ...(A.sensors || {}) };
  const c = { off: [...((S[k] && S[k].off) || [])], add: [...((S[k] && S[k].add) || [])] };
  if (detected) c.off = on ? c.off.filter((e) => e !== eid) : [...new Set([...c.off, eid])];
  else c.add = on ? [...new Set([...c.add, eid])] : c.add.filter((e) => e !== eid);
  if (c.off.length || c.add.length) S[k] = c; else delete S[k];
}

/** Knopf „Sensoren x/y“ in der Zeile einer festen Regel */
function sensorBtnHTML(h, det, D, k, open) {
  if (!(k in SENS_RULES)) return "";
  const c = cfgOf(D, k), n = chosenSensors(det, D, k).length, mod = (c.off || []).length || (c.add || []).length;
  return `<button class="pbtn sm sensbtn${mod ? " on" : ""}" data-act="s-sens-open" data-k="${k}" title="Sensoren dieser Regel wählen" aria-expanded="${open ? "true" : "false"}">${icon("mdi:access-point")}${n}</button>`;
}

/** Aufgeklappte Auswahl: erkannte Sensoren mit Häkchen, ergänzte dazu, Feld zum Ergänzen */
function sensorListHTML(h, m, det, D, k) {
  const c = cfgOf(D, k), off = new Set(c.off || []), base = det[k] || [];
  const name = (e) => { const a = m.eidArea.get(e); return `${a ? `${a.name} · ` : ""}${h.states[e] ? entName(h, e, a) : e}`; };
  const chip = (e, on, auto) => `<label class="tchip${on ? " on" : ""}" title="${esc(e)}${auto ? "" : " (ergänzt)"}"><input type="checkbox" data-sens-tgl="${k}" data-eid="${esc(e)}" data-det="${auto ? 1 : ""}" ${on ? "checked" : ""}>${icon(auto ? "mdi:auto-fix" : "mdi:plus-circle-outline")}${esc(name(e))}</label>`;
  const extra = (c.add || []).filter((e) => e && !base.includes(e));
  const chips = [...base.map((e) => chip(e, !off.has(e), true)), ...extra.map((e) => chip(e, true, false))].join("");
  return `<div class="srow sub sensrow" data-sens="${k}"><div style="flex:1 1 100%">
      <span class="lbl"><small>Erkannt: ${SENS_RULES[k]}. Häkchen entfernen = Sensor nicht prüfen; neu erkannte Sensoren sind automatisch dabei.</small></span>
      <div class="tchips">${chips || '<span class="lbl"><small>Keine Sensoren erkannt.</small></span>'}</div>
      <div class="srow"><input class="inp w" list="dl-all" placeholder="Sensor ergänzen, z. B. binary_sensor.kellerfenster" data-sens-input="${k}"><button class="pbtn" data-act="s-sens-add" data-k="${k}">${icon("mdi:plus")}Ergänzen</button></div>
    </div></div>`;
}

export { chosenSensors, detectedSensors, SENS_RULES, sensorBtnHTML, sensorListHTML, setSensor };
