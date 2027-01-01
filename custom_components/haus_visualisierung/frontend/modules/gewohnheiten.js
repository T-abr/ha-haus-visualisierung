/* Haus Visualisierung – Automationen aus Gewohnheiten: Vorschläge des Backends (gewohnheiten.py) oben auf der Seite „Automationen“,
 * Hinweis unter „Heute“ auf der Übersicht (nur Administratoren) und der Abschnitt in den Einstellungen. Anlegen und Anpassen
 * stehen in automationen.js, hier nur Anzeige, Abruf und „Nicht mehr vorschlagen“. */

import { DOMAIN } from "./version.js";
import { esc, icon } from "./grundlagen.js";
import { defCss, useCss } from "./stile.js";

const STIL = defCss("gewohnheiten", `
.gwv{display:flex;flex-direction:column;gap:4px;padding:12px 0;border-top:1px solid var(--hv-line)}.gwv:first-of-type{border-top:0}
.gwv b{font-size:15px;font-weight:600;overflow-wrap:anywhere}.gwv small{font-size:13px;line-height:1.4;color:var(--hv-dim)}
.gwk{display:flex;flex-wrap:wrap;gap:8px;margin-top:6px}
.gwinn{padding:0 16px 8px}
.dnauto~.dzrest .gwoben{display:none}
/* Neben dem 3D-Haus: bleibt Platz für die Liste darunter, der Rest der Vorschläge ist zu scrollen */
.app:not(.narrow):not(.f-hoch) .dnr>.gwkarte{max-height:55%}
`);

const ALLE_MS = 30 * 60000;
/** Stand vom Backend: { enabled, items, tage, weg } */
let GW = null, AT = 0, LAEDT = false;

const gwAdmin = (p) => !!(p._hass && p._hass.user && p._hass.user.is_admin);
const gwAn = (p) => gwAdmin(p) && (p._layout.gewohnheiten || {}).enabled !== false;
const gwItems = (p) => (gwAn(p) && GW && GW.items) || [];
const gwItem = (key) => ((GW && GW.items) || []).find((v) => v.key === key);

function uebernehmen(p, r) {
  const neu = JSON.stringify(r) !== JSON.stringify(GW);
  GW = r; AT = Date.now();
  if (neu && ["overview", "automationen", "einstellungen"].includes(p._view || "overview")) { p._dirty = true; p._schedule(); }
}
/** Vorschläge holen, höchstens alle 30 Minuten (sie ändern sich nur nachts) */
async function gwLoad(p) {
  if (!gwAdmin(p) || LAEDT || Date.now() - AT < ALLE_MS) return;
  LAEDT = true;
  try { uebernehmen(p, await p._hass.callWS({ type: `${DOMAIN}/gewohnheiten` })); } catch { AT = Date.now(); } finally { LAEDT = false; }
}
/** Vorschlag abgelehnt oder angelegt: Backend merkt es sich */
async function gwErledigt(p, key) {
  uebernehmen(p, await p._hass.callWS({ type: `${DOMAIN}/gewohnheiten`, erledigt: key }));
}

const TAGE = { werktag: "an Werktagen", wochenende: "am Wochenende", taeglich: "jeden Tag" };
function gwZeile(v) {
  const knopf = (act, t, cls = "") => `<button class="pbtn sm ${cls}" data-act="${act}" data-key="${esc(v.key)}">${t}</button>`;
  return `<div class="gwv"><b>${esc(`${v.was} ${v.wohin} ${v.wann}`)}</b>
    <small>${esc(`${TAGE[v.tage]}, bisher an ${v.treffer} von ${v.von} Tagen von Hand${v.zuhause ? "; läuft nur, wenn jemand zu Hause ist" : ""}`)}</small>
    ${v.entities.length > 1 ? `<small>${esc(v.entities.map((e) => e.name).join(", "))}</small>` : ""}
    <div class="gwk">${knopf("gw-add", `${icon("mdi:check")}Anlegen`, "primary")}${knopf("gw-edit", "Anpassen")}${knopf("gw-no", "Nicht mehr vorschlagen")}</div></div>`;
}
/** Vorschläge als Karte, "" ohne Vorschlag; buehne: Karte neben dem 3D-Haus statt auf der bisherigen Seite */
function gwCardHTML(p, buehne = false) {
  gwLoad(p);
  const l = gwItems(p);
  if (!l.length) return "";
  useCss(STIL);
  const titel = l.length === 1 ? "Vorschlag aus deinen Gewohnheiten" : "Vorschläge aus deinen Gewohnheiten", zeilen = l.map(gwZeile).join("");
  return buehne ? `<section class="glass dzk fuellt gwkarte"><h2>${titel}</h2><div class="dnlst">${zeilen}</div></section>`
    : `<div class="section glass gwkarte gwoben"><div class="shead">${icon("mdi:lightbulb-auto-outline")}<span class="st">${titel}</span></div><div class="gwinn">${zeilen}</div></div>`;
}
/** Text für „Hinweise“ unter „Heute“, "" ohne Vorschlag */
function gwHinweis(p) {
  gwLoad(p);
  const n = gwItems(p).length;
  return n ? (n === 1 ? "Vorschlag für eine Automation" : `${n} Vorschläge für Automationen`) : "";
}

async function gwAction(p, act, t) {
  try {
    if (act === "gw-no") { await gwErledigt(p, t.dataset.key); p._toast("Wird nicht mehr vorgeschlagen"); }
    else { uebernehmen(p, await p._hass.callWS({ type: `${DOMAIN}/gewohnheiten`, zuruecksetzen: true })); p._toast("Ausgeblendete Vorschläge sind wieder zugelassen"); }
  } catch (err) { p._toast(`Nicht gespeichert: ${(err && err.message) || err}`); }
}

/** Abschnitt „Gewohnheiten“ in den Einstellungen */
function gwSettingsHTML(p, D) {
  gwLoad(p);
  const an = D.gewohnheiten.enabled !== false, S = GW || { items: [], tage: 0, weg: 0 };
  const stand = !GW ? "Lade …" : `${S.tage} ${S.tage === 1 ? "Tag" : "Tage"} beobachtet, ${S.items.length} offene ${S.items.length === 1 ? "Vorschlag" : "Vorschläge"}`;
  return `<div class="set glass" data-sec="gewohnheiten"><h2>${icon("mdi:lightbulb-auto-outline")}Gewohnheiten</h2>
    <p class="hint">Schaltest du Licht, Rollos oder Steckdosen fast täglich zur gleichen Zeit von Hand, schlägt die Visualisierung auf der Seite „Automationen“ eine Automation vor. Erste Vorschläge kommen nach etwa zwei Wochen, fürs Wochenende nach etwa fünf. Die Schaltzeiten bleiben in Home Assistant und werden nach fünf Wochen gelöscht.</p>
    <div class="srow"><span class="lbl">Automationen vorschlagen<small class="st">${stand}</small></span><label class="tgl"><input type="checkbox" data-set="gewohnheiten.enabled" data-bool="1" ${an ? "checked" : ""}><span></span></label></div>
    ${S.weg ? `<div class="srow"><span class="lbl">Ausgeblendete Vorschläge<small class="st">${S.weg} abgelehnt oder schon angelegt</small></span><button class="pbtn sm" data-act="gw-reset">${icon("mdi:restore")}Wieder zulassen</button></div>` : ""}</div>`;
}

export { gwAction, gwCardHTML, gwErledigt, gwHinweis, gwItem, gwSettingsHTML };
