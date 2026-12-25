/* Haus Visualisierung – Standorte der Personen: wie alt ist die letzte Meldung des Handys?
 * Überwacht, abgefragt und nachgefragt wird im Backend (standort.py); hier nur Anzeige (Zeichen am Personenbild) aus dem
 * Schnappschuss des Alarmmanagers (`standort`), der Knopf „Jetzt abfragen“ und der Abschnitt in den Einstellungen. */

import { entName, esc, icon, instant, relTime } from "./grundlagen.js";
import { DOMAIN } from "./version.js";
import { ALARMS } from "./warnungen.js";
import { defCss, useCss } from "./stile.js";

const STIL = defCss("standorte", `
.ortst.alt{color:#ffc277}
`);

const infoOf = (eid) => ((ALARMS && ALARMS.standort) || {})[eid];
const ago = (ts) => relTime(new Date(ts * 1000).toISOString());

/** Stand einer Person als Text („vor 4 Std. – veraltet“); leer = nicht überwacht. */
function ortText(eid) {
  const i = infoOf(eid);
  if (!i) return "";
  if (i.answer) return `${i.answer === "home" ? "zuhause" : "unterwegs"} laut eigener Antwort`;
  if (i.sure) return "zuhause laut Router";
  return `Standort ${ago(i.seen)}${i.unknown ? " – unbekannt" : i.stale ? " – veraltet" : ""}`;
}

/** Zeichen „?“ am Personenbild (Kopfzeile), solange der Standort veraltet oder unbekannt ist; liefert den Text für den Titel. */
function ortBadge(el) {
  const i = infoOf(el.dataset.eid), alt = !!i && (i.stale || i.unknown) && !el.querySelector(".eta");
  let b = el.querySelector(".ortq");
  if (alt && !b) { b = document.createElement("span"); b.className = "ortq"; b.textContent = "?"; el.appendChild(b); }
  if (!alt && b) b.remove();
  const t = ortText(el.dataset.eid);
  return t ? ` · ${t}` : "";
}

/** Zeile „Stand“ einer Person in den Einstellungen (Bindung `ort`). */
function updateOrt(el, ctx) {
  const i = infoOf(el.dataset.eid), st = ctx._hass.states[el.dataset.eid];
  const t = ortText(el.dataset.eid) || (st && (st.attributes.device_trackers || []).length ? "wird nicht überwacht" : "kein Handy mit Ortung zugeordnet");
  if (el.textContent !== t) el.textContent = t;
  el.classList.toggle("alt", !!i && (i.stale || i.unknown));
}

/** Abschnitt „Standorte der Personen“ (Bereich Sicherheit, nach dem Hausmodus). */
function ortSettingsHTML(p, D, ruleRow) {
  useCss(STIL);
  const S = D.standort, h = p._hass, off = new Set(S.off || []);
  const persons = Object.keys(h.states).filter((e) => e.startsWith("person."));
  const tg = (path, on) => `<label class="tgl"><input type="checkbox" data-set="${path}" data-bool="1" ${on ? "checked" : ""}><span></span></label>`;
  const nr = (key, min, max, unit) => `<input class="inp s" type="number" min="${min}" max="${max}" data-set="standort.${key}" data-num="1" value="${S[key]}"><span class="rl">${unit}</span>`;
  const row = (eid) => {
    const id = eid.slice(7), on = !off.has(id);
    return `<div class="srow"><span class="lbl">${esc(entName(h, eid))}<small class="st ortst" data-u="ort" data-eid="${esc(eid)}"></small></span>
      <button class="pbtn sm" data-act="s-ort-ask" data-eid="${esc(eid)}">${icon("mdi:crosshairs-gps")}Jetzt abfragen</button>
      <button class="altab sm${on ? " on" : ""}" data-act="s-ort-off" data-p="${esc(id)}" aria-pressed="${on}"><span>überwachen</span></button></div>`;
  };
  return `<div class="set glass" data-sec="standort"><h2>${icon("mdi:map-marker-account-outline")}Standorte der Personen</h2>
    <p class="hint">Hausmodus und Alarmanlage richten sich danach, wer zuhause ist. Meldet sich ein Handy länger nicht, fragt die Visu still über die Companion-App nach. Garantiert ist die Antwort nicht, vor allem auf dem iPhone; dann kommt auf Wunsch die Rückfrage „Bist du zuhause?“. Die Antwort gilt, bis sich das Handy wieder meldet, höchstens 12 Stunden, und schaltet die Alarmanlage nie unscharf.</p>
    <div class="srow"><span class="lbl">Standorte überwachen</span>${tg("standort.enabled", S.enabled !== false)}</div>
    <div class="srow"><span class="lbl">Still abfragen nach<small>ohne Meldung des Handys, höchstens einmal pro Stunde</small></span>${nr("ask_min", 15, 720, "min")}</div>
    <div class="srow"><span class="lbl">Veraltet nach</span>${nr("stale_h", 1, 48, "h")}</div>
    <div class="srow"><span class="lbl">Vor „Abwesend“ prüfen<small>veraltete Handys erst abfragen, höchstens 5 Minuten warten</small></span>${tg("standort.check_away", S.check_away !== false)}</div>
    <div class="srow"><span class="lbl">Rückfrage „Bist du zuhause?“<small>Push mit den Knöpfen „Zuhause“ und „Unterwegs“, wenn das Handy still bleibt</small></span>${tg("standort.ask_push", S.ask_push !== false)}</div>
    ${ruleRow}
    <div class="fl-title">Personen ${instant("„Jetzt abfragen“ wirkt sofort")}</div>
    ${persons.length ? persons.map(row).join("") : '<p class="hint">Keine Personen gefunden. Personen legst du in Home Assistant unter Einstellungen → Personen an.</p>'}
  </div>`;
}

/** Klicks im Abschnitt; true = erledigt. */
async function ortAsk(p, eid) {
  try {
    const r = await p._hass.callWS({ type: `${DOMAIN}/standort`, person: eid });
    p._toast(r.asked.length ? "Standort angefordert – die Antwort kann kurz dauern" : "Nicht abgefragt: eben erst gefragt oder kein Handy mit Companion-App");
  } catch (err) { p._toast(`Abfragen fehlgeschlagen: ${err && err.message ? err.message : err}`); }
}
function ortAction(p, act, t) {
  if (act === "s-ort-ask") { ortAsk(p, t.dataset.eid); return true; }
  const D = p._draft;
  if (act !== "s-ort-off" || !D) return false;
  const id = t.dataset.p, off = D.standort.off || [];
  D.standort.off = off.includes(id) ? off.filter((x) => x !== id) : [...off, id];
  p._rerenderSettings();
  return true;
}

export { ortAction, ortBadge, ortSettingsHTML, ortText, updateOrt };
