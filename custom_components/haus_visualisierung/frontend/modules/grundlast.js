/* Haus Visualisierung – Karte „Grundlast & Stromfresser“ auf der Energie-Seite und PV-Ertrag gegen die Prognose
 * (Zeile in der Karte „Vorhersage“). Gerechnet wird nur im Backend (energiewacht.py, Befehl energie_wacht), ebenso
 * die Warnregeln „Grundlast“ und „PV-Ertrag“; hier wird nur angezeigt. */

import { esc, icon, NF0, NF1, setHtml } from "./grundlagen.js";
import { priceInfo } from "./strompreis.js";
import { defCss, useCss } from "./stile.js";

const DOMAIN = "haus_visualisierung";
const TTL = 5 * 60000;

/* Stile dieses Moduls (kommen erst in die Seite, wenn es etwas anzeigt) */
const STIL = defCss("grundlast", `
/* Grundlast & Stromfresser */
.ewcard{padding:12px 16px 14px;margin-top:16px}
.dense .ewcard{padding:9px 12px 12px;margin-top:12px}
.ewgrid{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1fr);gap:10px 26px}
.narrow .ewgrid{grid-template-columns:minmax(0,1fr)}
.ewh{display:flex;align-items:center;gap:8px;margin:0 0 6px;font-size:12.5px;color:var(--hv-dim)}
.ewh .sp{flex:1}
.ewch{position:relative;height:90px}
.ewch svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
.ewch rect{fill:rgba(179,156,255,.55)}
.ewch rect.cur{fill:#b39cff}
.ewch rect.hi{fill:var(--hv-warm)}
.ewref{stroke:var(--hv-dim);stroke-width:1;stroke-dasharray:4 4;vector-effect:non-scaling-stroke}
.ewax{display:flex;justify-content:space-between;font-size:12px;color:var(--hv-faint);margin-top:3px}
.ewtop{display:flex;flex-direction:column;gap:7px}
.ewrow{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 10px;align-items:baseline;font-size:13px;background:none;border:0;color:inherit;font:inherit;text-align:left;padding:0;cursor:pointer}
.ewrow span{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.ewrow b{font-weight:500;font-variant-numeric:tabular-nums}
.ewrow em{font-style:normal;color:var(--hv-faint);font-size:12px;margin-left:6px}
.ewbar{grid-column:1/-1;height:4px;border-radius:2px;background:var(--hv-surface-2);overflow:hidden}
.ewbar i{display:block;height:100%;background:#b39cff;border-radius:2px}
.ewmsg{display:flex;align-items:center;gap:8px;font-size:12.5px;color:var(--hv-dim);padding:8px 0}
.cts.more b{color:var(--hv-warm)}
/* Vorhersage: PV-Ertrag gegen Prognose */
.fcist{display:flex;align-items:center;gap:6px;font-size:12.5px;color:var(--hv-dim);margin:-2px 0 8px}
.fcist:empty{display:none}
.fcist b{color:var(--hv-text);font-weight:600}
.fcist ha-icon{--mdc-icon-size:18px;color:var(--hv-faint)}
.fcist.low,.fcist.low b,.fcist.low ha-icon{color:var(--hv-warm)}
`);

/* ---------- Daten (ein Abruf für Karte und Vorhersage) ---------- */
let REC = { at: 0, data: null, loading: false, cbs: new Set() };
/** Daten vom Backend; cb nach dem Laden. Ergebnis: letzter Stand oder null. */
function ewData(h, cb) {
  const now = Date.now();
  if (!REC.loading && (!REC.at || now - REC.at > TTL) && h && h.callWS) {
    REC.loading = true;
    REC.at = now;
    h.callWS({ type: `${DOMAIN}/energie_wacht` }).then((r) => { REC.data = r || null; }).catch(() => { REC.data = REC.data || null; })
      .finally(() => { REC.loading = false; REC.at = Date.now(); const cbs = [...REC.cbs]; REC.cbs.clear(); cbs.forEach((f) => f()); });
  }
  if (cb && REC.loading) REC.cbs.add(cb);  // nur nachladen, solange ein Abruf läuft
  return REC.data;
}

const wTxt = (w) => (w === null || w === undefined ? "–" : `${NF0.format(w)} W`);
const kwhTxt = (v) => (v >= 100 ? NF0.format(v) : NF1.format(v));
const NF2 = new Intl.NumberFormat("de-DE", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const dayName = (iso) => new Date(`${iso}T12:00:00`).toLocaleDateString("de-DE", { weekday: "short", day: "numeric", month: "numeric" });

/* ---------- Karte ---------- */
function ewCardHTML() {
  useCss(STIL);
  return `<div class="glass ewcard" data-u="grundlast">
    <div class="trh"><span class="trt">${icon("mdi:home-lightning-bolt-outline")}Grundlast &amp; Stromfresser</span></div>
    <div class="ewbody"><div class="ewmsg">${icon("mdi:loading", "spin")}Lade Grundlast …</div></div></div>`;
}

function baseHTML(B) {
  const n = B.nights || [];
  if (!n.length) return `<div class="ewmsg">${icon("mdi:information-outline")}Noch keine Grundlast: braucht die Langzeitstatistik des Hausverbrauchs (Energie-Dashboard oder Sensor unter Einstellungen → Energie).</div>`;
  const last = n[n.length - 1], pct = B.ref ? Math.round((B.recent / B.ref - 1) * 100) : null;
  const stat = (lbl, val, sub = "", cls = "") => `<span class="cts${cls ? ` ${cls}` : ""}"><small>${lbl}</small><b>${val}</b>${sub ? `<em>${sub}</em>` : ""}</span>`;
  const stats = [stat("Letzte Nacht", wTxt(last.w), `ruhigste Stunde ${B.from}–${B.to} Uhr`),
    stat("Ø 3 Nächte", wTxt(B.recent), pct === null ? "" : pct === 0 ? "wie die 4 Wochen davor" : `${pct > 0 ? "+" : "−"}${Math.abs(pct)} % zu den 4 Wochen davor`, pct !== null && pct >= 20 ? "more" : ""),
    stat("Ø 4 Wochen davor", wTxt(B.ref), `≈ ${NF0.format(((B.ref || 0) * 8.76))} kWh im Jahr`)];
  const hi = Math.max(...n.map((x) => x.w), B.ref || 0) * 1.12 || 1, bw = 1000 / n.length, w = bw * 0.62, y = (v) => 100 - (v / hi) * 100;
  const bars = n.map((x, k) => `<rect class="${k === n.length - 1 ? "cur" : ""}${B.ref && x.w >= B.ref * 1.2 ? " hi" : ""}" x="${(k * bw + (bw - w) / 2).toFixed(1)}" y="${y(x.w).toFixed(1)}" width="${w.toFixed(1)}" height="${(100 - y(x.w)).toFixed(1)}"><title>${esc(dayName(x.d))}: ${esc(wTxt(x.w))}</title></rect>`).join("");
  const ref = B.ref ? `<line class="ewref" x1="0" x2="1000" y1="${y(B.ref).toFixed(1)}" y2="${y(B.ref).toFixed(1)}"/>` : "";
  return `<div><div class="ctstats">${stats.join("")}</div>
    <div class="ewch"><svg viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true">${bars}${ref}</svg></div>
    <div class="ewax"><span>${esc(dayName(n[0].d))}</span><span>${n.length} Nächte · ${esc(B.src || "")}</span><span>${esc(dayName(last.d))}</span></div></div>`;
}

function topHTML(T, day, eur) {
  const rows = (day === "y" ? T.yesterday : T.today) || [], sum = day === "y" ? T.sum_yesterday : T.sum_today;
  const chips = [["t", "Heute"], ["y", "Gestern"]].map(([k, t]) => `<button class="altab sm${k === day ? " on" : ""}" data-act="ew-day" data-d="${k}" aria-pressed="${k === day}"><span>${t}</span></button>`).join("");
  const head = `<div class="ewh">${icon("mdi:fire-circle")}<span>Größte Verbraucher</span><span class="sp"></span><span class="rng" role="group" aria-label="Tag">${chips}</span></div>`;
  if (!T.src) return `<div>${head}<div class="ewmsg">${icon("mdi:information-outline")}Keine Energiezähler je Gerät gefunden. Im Energie-Dashboard unter „Einzelne Geräte“ eintragen.</div></div>`;
  if (!rows.length) return `<div>${head}<div class="ewmsg">${icon("mdi:information-outline")}${day === "y" ? "Gestern" : "Heute"} noch kein Verbrauch gemessen.</div></div>`;
  const max = rows[0].kwh || 1;
  return `<div>${head}<div class="ewtop">${rows.map((r) => `<button class="ewrow" data-act="more" data-eid="${esc(r.eid)}"><span>${esc(r.name)}</span><b>${kwhTxt(r.kwh)} kWh${eur ? `<em>${NF2.format(r.kwh * eur)} €</em>` : ""}</b>
      <span class="ewbar"><i style="width:${Math.max(3, (r.kwh / max) * 100).toFixed(1)}%"></i></span></button>`).join("")}</div>
    ${sum ? `<div class="ewax"><span>alle Geräte ${kwhTxt(sum)} kWh</span><span>${esc(T.src)}</span></div>` : ""}</div>`;
}

let DAY = "t";
function updateEw(el, ctx) {
  useCss(STIL);
  const h = ctx._hass;
  const again = () => { if (el.isConnected) updateEw(el, ctx); };
  const D = ewData(h, again);
  const body = el.querySelector(".ewbody");
  if (D && el._d === D && el._day === DAY) return;  // nichts Neues (die Bindung ruft bei jedem Messwert)
  if (!D) { if (!REC.loading) setHtml(body, `<div class="ewmsg">${icon("mdi:alert-circle-outline")}Grundlast nicht verfügbar.</div>`); return; }
  const P = ctx._model && ctx._model.price ? priceInfo(h, ctx._model.price) : null;
  const eur = P && Number.isFinite(P.cur) && P.cur > 0 ? P.cur : null;
  el._d = D; el._day = DAY;
  setHtml(body, `<div class="ewgrid">${baseHTML(D.base || {})}${topHTML(D.top || {}, DAY, eur)}</div>`);
}
/** Umschalter Heute/Gestern der Stromfresser */
function ewDay(card, ctx, d) {
  DAY = d === "y" ? "y" : "t";
  updateEw(card, ctx);
}

/* ---------- Vorhersage: PV-Ertrag gegen Prognose ---------- */
/** HTML der Zeile „heute bisher … von … kWh laut Prognose“ (leer ohne Daten); cb lädt nach. */
function pvIstHTML(h, L, cb) {
  useCss(STIL);
  const D = ewData(h, cb), P = D && D.pv;
  if (!P || P.actual === null || P.actual === undefined || !P.expected || P.expected < 0.1) return { html: "", low: false };
  const pct = Math.round((P.actual / P.expected) * 100), lim = ((L && L.alerts) || {}).pv_pct ?? 60;
  const low = !!P.low || pct < lim;
  return { low, html: `${icon(low ? "mdi:solar-power-variant-outline" : "mdi:check-circle-outline")}<span>heute bisher <b>${kwhTxt(P.actual)}</b> von ${kwhTxt(P.expected)} kWh laut Prognose <small>(${pct} %)</small></span>` };
}

/* ---------- Solarprognose, angepasst an den tatsächlichen Ertrag (solarertrag.py) ---------- */
/** Erwarteter echter Ertrag in kWh: { today, rest, tomorrow }; ohne Erfahrung wie die Prognose. sv = solarVals(); cb lädt nach. */
function pvEcht(h, sv, cb) {
  const D = ewData(h, cb) || {}, F = D.ertrag || {}, P = D.pv || {}, ok = Number.isFinite;
  const mal = (v, f) => (ok(v) ? v * (ok(f) ? f : 1) : null);
  // heute: bisheriger Ertrag plus angepasster Rest
  const offen = ok(sv.rest) ? sv.rest : ok(P.day) && ok(P.expected) ? Math.max(0, P.day - P.expected) : null;
  const today = ok(sv.today) && ok(F.today) ? (ok(P.actual) && ok(offen) ? P.actual + offen * F.today : sv.today * F.today) : mal(sv.today);
  return { today, rest: mal(sv.rest, F.today), tomorrow: mal(sv.tomorrow, F.tomorrow) };
}
/** Weicht der erwartete Ertrag so deutlich von der Prognose ab, dass er dabeistehen soll? */
const pvWeicht = (v, fc) => Number.isFinite(v) && fc > 0 && Math.abs(v / fc - 1) >= 0.1 && Math.abs(v - fc) >= 0.1;

export { ewCardHTML, ewData, ewDay, pvEcht, pvIstHTML, pvWeicht, updateEw };
