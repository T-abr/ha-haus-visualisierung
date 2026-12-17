/* Haus Visualisierung – Karte „Heizungs-Analyse“ auf der Klimaseite: Empfehlungen für Fußbodenheizung oder Heizkörper
 * (Einstellung heating.system) aus Raumabweichungen, Außentemperatur und Nachtpause. Gerechnet wird nur im Backend (heizanalyse.py, Befehl
 * heiz_analyse), ebenso die Hinweise im Alarmmanager (Regel „heizanalyse“); hier wird nur angezeigt. */

import { esc, icon, NF1, setHtml } from "./grundlagen.js";
import { defCss, useCss } from "./stile.js";

const DOMAIN = "haus_visualisierung";
const TTL = 30 * 60000;

/* Stile dieses Moduls (kommen erst in die Seite, wenn es etwas anzeigt) */
const STIL = defCss("heizanalyse", `
.hacard{padding:12px 16px 14px;margin-top:16px}
.dense .hacard{padding:9px 12px 12px;margin-top:12px}
.hasub{font-size:12px;color:var(--hv-faint)}
.harecs{display:flex;flex-direction:column;gap:8px;margin:2px 0 12px}
.harec{display:grid;grid-template-columns:22px minmax(0,1fr);gap:2px 8px;font-size:13px;line-height:1.4}
.harec ha-icon{--mdc-icon-size:20px;color:var(--hv-warm);grid-row:span 2}
.harec b{font-weight:600}
.harec span{color:var(--hv-dim)}
.harec.ok ha-icon{color:var(--hv-ok)}
.habk{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 10px;font-size:12px;color:var(--hv-dim)}
.habk span{padding:3px 9px;border-radius:999px;background:var(--hv-surface-2)}
.habk b{font-weight:500;font-variant-numeric:tabular-nums}
.hatab{width:100%;border-collapse:collapse;font-size:12.5px}
.hatab th{font-weight:400;color:var(--hv-faint);text-align:right;padding:3px 6px;font-size:12px}
.hatab td{text-align:right;padding:4px 6px;border-top:1px solid var(--hv-line);font-variant-numeric:tabular-nums}
.hatab th:first-child,.hatab td:first-child{text-align:left}
.hatab .kalt{color:#6ab7ff}.hatab .warm{color:var(--hv-warm)}
.narrow .hatab .opt{display:none}
.hamsg{display:flex;align-items:center;gap:8px;font-size:12.5px;color:var(--hv-dim);padding:8px 0}
`);

/* ---------- Daten ---------- */
const REC = { at: 0, data: null, loading: false, cbs: new Set() };
/** Daten vom Backend (force = Statistik neu lesen); cb nach dem Laden. Ergebnis: letzter Stand oder null. */
function haData(h, cb, force = false) {
  const now = Date.now();
  if (!REC.loading && (force || !REC.at || now - REC.at > TTL) && h && h.callWS) {
    REC.loading = true;
    REC.at = now;
    h.callWS({ type: `${DOMAIN}/heiz_analyse`, ...(force ? { force: true } : {}) }).then((r) => { REC.data = r || null; }).catch(() => { REC.data = REC.data || null; })
      .finally(() => { REC.loading = false; REC.at = Date.now(); const cbs = [...REC.cbs]; REC.cbs.clear(); cbs.forEach((f) => f()); });
  }
  if (cb && REC.loading) REC.cbs.add(cb);
  return REC.data;
}

const k = (v, sign = true) => (v === null || v === undefined ? "–" : `${sign && v > 0 ? "+" : v < 0 ? "−" : ""}${NF1.format(Math.abs(v))} K`);
const cls = (v) => (v === null || v === undefined ? "" : v <= -0.5 ? "kalt" : v >= 0.5 ? "warm" : "");

/* ---------- Karte ---------- */
function haCardHTML() {
  useCss(STIL);
  return `<div class="glass hacard" data-u="heizanalyse">
    <div class="trh"><span class="trt">${icon("mdi:heating-coil")}Heizungs-Analyse</span><span class="hasub"></span>
      <button class="pbtn sm" data-act="ha-reload" title="Statistik neu auswerten">${icon("mdi:refresh")}<span>Neu</span></button></div>
    <div class="habody"><div class="hamsg">${icon("mdi:loading", "spin")}Werte die letzten Wochen aus …</div></div></div>`;
}

function bodyHTML(D) {
  const [pf, pt] = D.pause || [22, 5], pause = pf !== pt;
  if (!D.outdoor) return `<div class="hamsg">${icon("mdi:information-outline")}Kein Außenfühler gefunden: unter Einstellungen → Haustechnik → Heizung „Außentemperatur“ eintragen (Sensor mit Langzeitstatistik).</div>`;
  const rooms = (D.rooms || []).filter((r) => r.s && r.s.n);
  if (!rooms.length || (D.days || 0) < (D.min_days || 5)) {
    return `<div class="hamsg">${icon("mdi:information-outline")}Noch zu wenig Heiztage (${D.days || 0} von ${D.min_days || 5}): gezählt werden Tage mit Außen im Mittel unter ${NF1.format(D.heat_limit || 15)} °C und Raumtemperaturen in der Langzeitstatistik.</div>`;
  }
  const recs = D.recs || [];
  const recHTML = recs.length
    ? recs.map((r) => `<div class="harec">${icon(r.icon || "mdi:lightbulb-on-outline")}<b>${esc(r.title)}</b><span>${esc(r.text)}</span></div>`).join("")
    : `<div class="harec ok">${icon("mdi:check-circle-outline")}<b>Keine Änderung nötig</b><span>Die Räume liegen bei jedem Wetter im Ziel${pause ? ", die Nachtpause passt" : ""}.</span></div>`;
  const H = D.house || {}, B = H.buckets || {}, L = H.labels || [];
  const bk = Object.keys(B).length ? `<div class="habk">${L.map((l, i) => (B[i] === undefined ? "" : `<span>${esc(l)} <b class="${cls(B[i])}">${k(B[i])}</b></span>`)).join("")}</div>` : "";
  const when = (s) => (s.reached !== null && s.reached !== undefined && s.reached < 0.5 ? "selten" : s.rec === null || s.rec === undefined ? "–" : `${(pt + Math.round(s.rec)) % 24} Uhr`);
  const rows = rooms.map((r) => `<tr><td>${esc(r.name)}</td><td class="opt">${r.soll === null ? "20–23 °C" : `${NF1.format(r.soll)} °C`}</td>
    <td class="${cls(r.s.dev)}">${k(r.s.dev)}</td>${pause ? `<td>${r.s.cool === null || r.s.cool === undefined ? "–" : k(-r.s.cool)}</td><td>${when(r.s)}</td>` : ""}<td class="opt">${r.s.n}</td></tr>`).join("");
  return `<div class="harecs">${recHTML}</div>${bk}
    <table class="hatab"><thead><tr><th>Raum</th><th class="opt">Soll</th><th title="mittlere Abweichung vom Soll, ab ${D.settle || 4} h nach der Pause">tagsüber</th>${pause ? `<th title="Abkühlung in der Heizpause">nachts</th><th title="wieder im Ziel (Soll − 0,5 K), Median">im Ziel ab</th>` : ""}<th class="opt">Tage</th></tr></thead><tbody>${rows}</tbody></table>`;
}

function updateHa(el, ctx, force = false) {
  useCss(STIL);
  const again = () => { if (el.isConnected) updateHa(el, ctx); };
  const D = haData(ctx._hass, again, force);
  if (D && el._d === D) return;  // nichts Neues
  const body = el.querySelector(".habody"), sub = el.querySelector(".hasub");
  if (!D) { if (!REC.loading) setHtml(body, `<div class="hamsg">${icon("mdi:alert-circle-outline")}Heizungs-Analyse nicht verfügbar.</div>`); return; }
  el._d = D;
  const [pf, pt] = D.pause || [22, 5];
  if (sub) sub.textContent = `${D.days || 0} Heiztage · ${D.system === "hk" ? "Heizkörper · " : ""}${pf === pt ? "ohne Nachtpause" : `Pause ${pf}–${pt} Uhr`}`;
  setHtml(body, bodyHTML(D));
}

/** Knopf „Neu“: Statistik im Backend neu auswerten */
function haReload(card, ctx) {
  card._d = undefined;
  updateHa(card, ctx, true);
}

export { haCardHTML, haData, haReload, updateHa };
