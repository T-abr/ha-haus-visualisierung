/* Haus Visualisierung – Warmwasser-Reichweite („reicht für etwa 3 Duschen“) und Kamin-Hinweis in den Heizungskarten (Übersicht:
 * heizung.js, Raumseite: technik.js). Gerechnet wird nur im Backend (warmwasser.py, Befehl warmwasser), ebenso die Meldung am
 * Nachmittag (Regel „kamin“); hier wird nur angezeigt. */

import { esc, icon, NF0 } from "./grundlagen.js";
import { defCss, useCss } from "./stile.js";

const TTL = 5 * 60000;
const STIL = defCss("warmwasser", `
.erow.ww-zeile ha-icon{color:var(--hv-cool)}
.ww-hinweis{align-items:flex-start;line-height:1.35}
.ww-hinweis .ww-txt{display:flex;flex-direction:column;color:var(--hv-text);min-width:0}
.ww-hinweis.kamin ha-icon{color:var(--hv-heat)}.ww-hinweis.sonne ha-icon{color:var(--hv-warm)}.ww-hinweis.vorrat ha-icon{color:var(--hv-ok)}
.wwpanel .erow{padding:2px 0}
`);
const ICONS = { kamin: "mdi:fireplace", sonne: "mdi:weather-sunny", vorrat: "mdi:check-circle-outline" };

const REC = { at: 0, key: "", data: null, loading: false, n: 0, cbs: new Map() };
/** Letzter Stand vom Backend oder null; cb läuft nach dem Laden (je Element el nur einmal). Im Tagesrückblick immer null. */
function wwData(ctx, el, cb) {
  const h = ctx._hass, H = (ctx._layout || {}).heating || {};
  if (ctx._damals || !h || !h.callWS || (H.parts || {}).ww === false) return null;
  const key = JSON.stringify(H);
  if (!REC.loading && (key !== REC.key || Date.now() - REC.at > TTL)) {
    REC.loading = true; REC.key = key; REC.at = Date.now();
    h.callWS({ type: "haus_visualisierung/warmwasser" }).then((r) => { REC.data = r && r.showers !== undefined ? r : null; }).catch(() => { REC.data = null; })
      .finally(() => { REC.loading = false; REC.n += 1; const cbs = [...REC.cbs]; REC.cbs.clear(); cbs.forEach(([e, f]) => e.isConnected && f()); });
  }
  if (REC.loading) REC.cbs.set(el, cb);
  return REC.data;
}
/** Ändert sich mit jedem neuen Stand (für die Signatur der Karten). */
const wwSig = (d) => (d ? REC.n : "");

const duschen = (d) => (d.more ? `über ${d.showers} Duschen` : d.showers < 1 ? "unter 1 Dusche" : `etwa ${d.showers} ${d.showers === 1 ? "Dusche" : "Duschen"}`);

/** Zeilen für die Heizungskarten: Reichweite, darunter der Hinweis (nicht, solange der Kamin schon heizt). */
function wwRows(d) {
  if (!d) return "";
  useCss(STIL);
  const t = d.hint;
  return `<div class="erow ww-zeile">${icon("mdi:shower-head")}<span class="el">Warmwasser${d.top ? ` <small>oben ${NF0.format(d.top)}° angenommen</small>` : ""}</span><b>${duschen(d)}</b></div>${!t || !ICONS[t.state] ? ""
    : `<div class="erow ww-hinweis ${t.state}">${icon(ICONS[t.state])}<span class="ww-txt">${esc(t.title)}<small>${esc(t.text)}</small></span></div>`}`;
}
/** Baustein der Heizungskarte auf der Raumseite, über die ganze Breite. */
const wwPanelHTML = (d) => (d ? `<div class="hpanel hextra wwpanel"><div class="hpt">${icon("mdi:water-thermometer-outline")}Warmwasser</div>${wwRows(d)}</div>` : "");

export { wwData, wwPanelHTML, wwRows, wwSig };
