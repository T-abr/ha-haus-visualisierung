/* Haus Visualisierung – Verlauf 24 h auf Raumseiten (Temperatur, Luftfeuchte) aus dem Recorder. */

import { esc, icon, NF0, NF1, num, setHidden, setText } from "./grundlagen.js";
import { defCss, useCss } from "./stile.js";

/* Stile dieses Moduls (kommen erst in die Seite, wenn es etwas anzeigt) */
const STIL = defCss("verlauf", `
/* Verlauf 24 h */
.trl{display:inline-flex;align-items:baseline;gap:6px;font-size:13px;color:var(--hv-dim);padding:2px 4px;border-radius:8px;font-variant-numeric:tabular-nums}
.trl:hover{background:var(--hv-surface)}
.trl i{width:10px;height:3px;border-radius:2px;align-self:center}
.trl.t i{background:var(--hv-heat)}
.trl.h i{background:var(--hv-cool)}
.trl b{color:var(--hv-text);font-weight:500;font-size:15px}
.trl small{font-size:12px;color:var(--hv-faint)}
.trp{fill:none;stroke-width:2;vector-effect:non-scaling-stroke;stroke-linejoin:round;stroke-linecap:round}
.trp.t{stroke:var(--hv-heat)}
.trp.h{stroke:var(--hv-cool);stroke-width:1.6;opacity:.9}
.narrow .trl small{display:none}
`);

/* ------------------------------------------------------------------------ */
/*  Verlauf 24 h auf Raumseiten (Temperatur, Luftfeuchte)                     */
/* ------------------------------------------------------------------------ */
/* Daten kommen einmal beim Öffnen der Raumseite aus dem Recorder: zuerst die 5-Minuten-Statistik
   (fertig gemittelt, 288 Werte je Sensor), für Sensoren ohne Statistik der Verlauf (auf 5 Minuten verdichtet).
   Danach schreibt die Seite neue Werte aus hass.states selbst fort – keine weiteren Abfragen.
   Der Speicher gilt für alle Raumseiten; nach 10 Minuten ohne Anzeige wird neu geladen. */
const TREND_MS = 24 * 3600 * 1000;
const TREND_BUCKET = 5 * 60 * 1000;
const TREND_TTL = 10 * 60 * 1000;
const TREND_GAP = 65 * 60 * 1000;
const TREND = new Map(); // eid → { at, pts: [[ms, wert]], seen }

const finite = (v) => typeof v === "number" && Number.isFinite(v);
const tsMs = (v) => (typeof v === "number" ? (v < 1e11 ? v * 1000 : v) : Date.parse(v));

/** Verlauf (Stufenfunktion) auf 5-Minuten-Mittelwerte verdichten. */
function trendBucket(pts, start, end) {
  const out = [];
  let b = -1, sum = 0, n = 0;
  for (const [t, v] of pts) {
    if (t > end) break;
    const k = Math.floor((Math.max(t, start) - start) / TREND_BUCKET);
    if (k !== b) { if (n) out.push([start + b * TREND_BUCKET + TREND_BUCKET / 2, sum / n]); b = k; sum = 0; n = 0; }
    if (finite(v)) { sum += v; n++; } else if (n) { out.push([start + b * TREND_BUCKET + TREND_BUCKET / 2, sum / n]); out.push([t, NaN]); sum = 0; n = 0; }
  }
  if (n) out.push([start + b * TREND_BUCKET + TREND_BUCKET / 2, sum / n]);
  return out;
}

async function trendFetch(h, eids) {
  const now = Date.now(), start = now - TREND_MS, iso = new Date(start).toISOString();
  const out = {};
  let stats = {};
  try {
    stats = (await h.callWS({ type: "recorder/statistics_during_period", start_time: iso, statistic_ids: eids, period: "5minute", types: ["mean"] })) || {};
  } catch (err) { stats = {}; }
  const miss = [];
  for (const e of eids) {
    const pts = (stats[e] || []).map((r) => [tsMs(r.start) + TREND_BUCKET / 2, r.mean]).filter(([t, v]) => finite(t) && finite(v));
    if (pts.length >= 3) out[e] = pts; else miss.push(e);
  }
  if (miss.length) {
    try {
      const hist = (await h.callWS({ type: "history/history_during_period", start_time: iso, entity_ids: miss, minimal_response: true, no_attributes: true, significant_changes_only: false })) || {};
      for (const e of miss) {
        const raw = (hist[e] || []).map((x) => [tsMs(x.lu ?? x.last_updated ?? x.lc), parseFloat(x.s ?? x.state)]).filter(([t]) => finite(t));
        out[e] = trendBucket(raw, start, now);
      }
    } catch (err) { for (const e of miss) out[e] = []; }
  }
  return out;
}

/** Aktuellen Wert anhängen (nur wenn neu) und Werte älter als 24 h abschneiden. */
function trendPush(rec, st) {
  const v = num(st);
  const t = st ? Date.parse(st.last_updated || st.last_changed) || Date.now() : Date.now();
  const p = rec.pts;
  if (st && rec.seen !== st) {
    rec.seen = st;
    const last = p[p.length - 1];
    if (!last || t > last[0]) {
      // innerhalb von 5 Minuten zusammenfassen, damit schnelle Sensoren die Liste nicht aufblähen
      if (last && finite(last[1]) && last.live && t - last.t0 < TREND_BUCKET) { last[0] = t; last[1] = v === null ? NaN : (last[1] * last.n + v) / (last.n + 1); last.n++; }
      else { const q = [t, v === null ? NaN : v]; q.live = true; q.t0 = t; q.n = 1; p.push(q); }
    }
  }
  const cut = Date.now() - TREND_MS;
  let i = 0;
  while (i < p.length - 1 && p[i + 1][0] < cut) i++;
  if (i) p.splice(0, i);
}

/** Rechte Grenze (Anteil 0–1000) für Stundenbeschriftungen der Zeitachse, damit rechts Platz für „jetzt“ bleibt.
    Abhängig von der Breite in Pixeln: auf dem Handy fällt eine Beschriftung kurz vor „jetzt“ weg. */
const AXIS_NOW_PX = 58;
function axisCut(trx) { const w = trx ? trx.clientWidth : 0; return w ? Math.min(900, 1000 - (AXIS_NOW_PX / w) * 1000) : 860; }
/** Schlüssel für das Neuzeichnen der Zeitachse: neue Stunde oder deutlich andere Breite. */
const axisKey = (trx, hour) => `${hour}|${Math.round((trx ? trx.clientWidth : 0) / 40)}`;

function trendScale(vals, minSpan) {
  let lo = Infinity, hi = -Infinity;
  for (const v of vals) if (finite(v)) { if (v < lo) lo = v; if (v > hi) hi = v; }
  if (lo === Infinity) return null;
  const mid = (lo + hi) / 2, span = Math.max(hi - lo, minSpan) * 1.15;
  return { lo: mid - span / 2, hi: mid + span / 2, min: lo, max: hi };
}

/** SVG-Pfad mit Lücken bei fehlenden Werten oder Ausfällen über 65 Minuten (bzw. gap). */
function trendPath(pts, x, y, gap = TREND_GAP) {
  let d = "", pen = false, lastT = 0;
  for (const [t, v] of pts) {
    if (!finite(v) || (pen && t - lastT > gap)) { pen = false; if (!finite(v)) continue; }
    d += `${pen ? "L" : "M"}${x(t).toFixed(1)} ${y(v).toFixed(1)}`;
    pen = true; lastT = t;
  }
  return d;
}

const TREND_KIND = [["t", "temperature", "Temperatur"], ["h", "humidity", "Luftfeuchte"]];
const trendFmt = (k, v) => (k === "t" ? `${NF1.format(v)}°` : `${NF0.format(v)} %`);

function trendCardHTML(a) {
  useCss(STIL);
  if (!a || (!a.tempId && !a.humId)) return "";
  const leg = (k, label, eid) => (eid ? `<button class="trl ${k}" data-act="more" data-eid="${esc(eid)}"><i></i><span>${label}</span><b></b><small></small></button>` : "");
  return `<div class="glass trend" data-u="trend" data-area="${esc(a.id)}">
    <div class="trh"><span class="trt">${icon("mdi:chart-line")}Verlauf 24 h</span>${leg("t", "Temperatur", a.tempId)}${leg("h", "Luftfeuchte", a.humId)}</div>
    <div class="trc"><svg viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true">
      <defs><linearGradient id="trg-${esc(a.id)}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--hv-heat)" stop-opacity=".28"/><stop offset="1" stop-color="var(--hv-heat)" stop-opacity="0"/></linearGradient></defs>
      <g class="trgrid"></g><path class="tra" fill="url(#trg-${esc(a.id)})"/><path class="trp h"/><path class="trp t"/></svg>
      <span class="ty t hi"></span><span class="ty t lo"></span><span class="ty h hi"></span><span class="ty h lo"></span>
      <div class="trx"></div><div class="trcur"><i class="t"></i><i class="h"></i></div><div class="trtip"></div>
      <div class="trmsg">${icon("mdi:loading", "spin")}Lade Verlauf …</div></div></div>`;
}

function updateTrend(el, ctx) {
  useCss(STIL);
  const a = ctx._model.areas.get(el.dataset.area);
  if (!a) return;
  const h = ctx._hass, now = Date.now();
  const ids = [a.tempId, a.humId].filter(Boolean);
  const missing = ids.filter((e) => { const r = TREND.get(e); return !r || (!r.loading && now - r.at > TREND_TTL && !r.live); });
  if (missing.length && h.callWS) {
    for (const e of missing) TREND.set(e, { at: now, pts: [], loading: true, seen: null });
    trendFetch(h, missing).then((res) => {
      for (const e of missing) TREND.set(e, { at: Date.now(), pts: res[e] || [], loading: false, seen: null });
    }).catch(() => { for (const e of missing) TREND.set(e, { at: Date.now(), pts: [], loading: false, seen: null }); })
      .finally(() => { if (el.isConnected) updateTrend(el, ctx); });
  }
  const loading = ids.some((e) => TREND.get(e)?.loading);
  const msg = el.querySelector(".trmsg");
  if (loading) { setHidden(msg, false); return; }
  const start = now - TREND_MS;
  const x = (t) => ((t - start) / TREND_MS) * 1000;
  const S = {};
  for (const [k, , label] of TREND_KIND) {
    const eid = k === "t" ? a.tempId : a.humId;
    const rec = eid && TREND.get(eid);
    if (!rec) continue;
    rec.live = true; rec.at = now;
    const st = h.states[eid];
    const fromRecorder = rec.pts.some((p) => !p.live);
    trendPush(rec, st);
    const cur = num(st);
    const pts = rec.pts.slice();
    if (cur !== null && pts.length && pts[pts.length - 1][0] < now) pts.push([now, cur]);
    const sc = trendScale(pts.filter(([t]) => t >= start).map((p) => p[1]), k === "t" ? 2 : 10);
    // ohne Recorder: erst zeichnen, wenn die Seite selbst mindestens zwei Werte gesammelt hat
    S[k] = { pts, sc: fromRecorder || rec.pts.length >= 2 ? sc : null, cur, label };
  }
  const has = Object.values(S).some((s) => s.sc && s.pts.length > 1);
  if (!has) {
    setHidden(msg, false);
    msg.innerHTML = `${icon("mdi:chart-line-variant")}Noch kein Verlauf aufgezeichnet (Recorder).`;
    el.classList.add("nodata");
    return;
  }
  setHidden(msg, true);
  el.classList.remove("nodata");
  el._trend = { S, start };
  const H = 100, pad = 8;
  for (const [k] of TREND_KIND) {
    const s = S[k], path = el.querySelector(`.trp.${k}`);
    if (!path) continue;
    if (!s || !s.sc) { path.setAttribute("d", ""); continue; }
    const y = (v) => H - pad - ((v - s.sc.lo) / (s.sc.hi - s.sc.lo)) * (H - 2 * pad);
    s.y = y;
    const d = trendPath(s.pts, x, y);
    path.setAttribute("d", d);
    if (k === "t") {
      // Fläche unter der Temperatur nur über das letzte zusammenhängende Stück
      const last = d.lastIndexOf("M"), seg = d.slice(last);
      const m = seg.match(/^M([\d.]+) /), e = seg.match(/L?([\d.]+) [\d.]+$/);
      el.querySelector(".tra").setAttribute("d", m && e ? `${seg}L${e[1]} ${H}L${m[1]} ${H}Z` : "");
    }
    setText(el, `.ty.${k}.hi`, trendFmt(k, s.sc.max));
    setText(el, `.ty.${k}.lo`, trendFmt(k, s.sc.min));
    setText(el, `.trl.${k} b`, s.cur !== null ? trendFmt(k, s.cur) : "–");
    setText(el, `.trl.${k} small`, `${trendFmt(k, s.sc.min)} – ${trendFmt(k, s.sc.max)}`);
  }
  if (!S.t || !S.t.sc) el.querySelector(".tra").setAttribute("d", "");
  // Zeitachse: volle 6 Stunden (0, 6, 12, 18 Uhr)
  const hour = Math.floor(now / 3600000);
  const trx = el.querySelector(".trx"), axk = axisKey(trx, hour);
  if (el._hour !== axk) {
    el._hour = axk;
    const ticks = [];
    const d0 = new Date(start); d0.setMinutes(0, 0, 0);
    for (let t = d0.getTime() + 3600000; t < now; t += 3600000) if (new Date(t).getHours() % 6 === 0) ticks.push(t);
    el.querySelector(".trgrid").innerHTML = ticks.map((t) => `<line x1="${x(t).toFixed(1)}" x2="${x(t).toFixed(1)}" y1="0" y2="${H}"/>`).join("");
    el.querySelector(".trx").innerHTML = ticks.filter((t) => x(t) < axisCut(trx)).map((t) => `<span style="left:${(x(t) / 10).toFixed(2)}%">${new Date(t).getHours()} Uhr</span>`).join("") + `<span class="now">jetzt</span>`;
  }
  if (el._hover !== undefined) trendHover(el, el._hover);
}

/** Wert an einer Stelle (0…1) suchen – binäre Suche je Reihe. */
function trendAt(pts, t, gap = TREND_GAP) {
  let lo = 0, hi = pts.length - 1;
  if (hi < 0) return null;
  while (lo < hi) { const mid = (lo + hi) >> 1; if (pts[mid][0] < t) lo = mid + 1; else hi = mid; }
  const a = pts[Math.max(0, lo - 1)], b = pts[lo];
  const p = Math.abs(a[0] - t) < Math.abs(b[0] - t) ? a : b;
  return Math.abs(p[0] - t) <= gap && finite(p[1]) ? p : null;
}

function trendHover(el, frac) {
  const T = el._trend, tip = el.querySelector(".trtip"), cur = el.querySelector(".trcur");
  if (!T || frac === null) { el._hover = undefined; cur.classList.remove("on"); tip.classList.remove("on"); return; }
  el._hover = frac;
  const t = T.start + frac * TREND_MS;
  const parts = [];
  for (const [k] of TREND_KIND) {
    const s = T.S[k], dot = cur.querySelector(`i.${k}`);
    const p = s && s.sc ? trendAt(s.pts, t) : null;
    if (!p) { dot.style.display = "none"; continue; }
    dot.style.display = "";
    dot.style.top = `${s.y(p[1])}%`;
    parts.push(`<b class="${k}">${trendFmt(k, p[1])}</b>`);
  }
  const clock = new Date(t).toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });
  tip.innerHTML = `<span>${clock}</span>${parts.join("")}`;
  cur.style.left = `${frac * 100}%`;
  tip.style.left = `${Math.min(Math.max(frac * 100, 12), 88)}%`;
  cur.classList.add("on"); tip.classList.add("on");
}


/* ------------------------------------------------------------------------ */
/*  Zeiträume: 24 h, Woche, Monat, Jahr                                      */
/* ------------------------------------------------------------------------ */
/* 24 h kommt wie bisher aus der 5-Minuten-Statistik (TREND). Längere Zeiträume kommen aus der
   Langzeitstatistik des Recorders: 7 und 30 Tage als Stundenmittel, 12 Monate als Tagesmittel.
   Langzeitstatistik gibt es nur für Sensoren mit state_class (measurement); sie bleibt dauerhaft erhalten.
   Die Wahl gilt je Karte und wird im Browser gemerkt. */
const DAY_MS = 24 * 3600 * 1000;
const RANGES = {
  1: { label: "24 h", chip: "24 h" },
  7: { label: "7 Tage", chip: "Woche", period: "hour", step: 3600000 },
  30: { label: "30 Tage", chip: "Monat", period: "hour", step: 3600000 },
  365: { label: "12 Monate", chip: "Jahr", period: "day", step: DAY_MS },
};
const RANGE = new Map(); // Karte → Tage
function rangeGet(key) {
  if (!RANGE.has(key)) { let v = null; try { v = Number(localStorage.getItem(`hv-range-${key}`)); } catch (err) { /* egal */ } RANGE.set(key, RANGES[v] ? v : 1); }
  return RANGE.get(key);
}
function rangeSet(key, days) {
  const d = RANGES[days] ? days : 1;
  RANGE.set(key, d);
  try { localStorage.setItem(`hv-range-${key}`, String(d)); } catch (err) { /* egal */ }
  return d;
}
/** Umschalter für den Kopf einer Verlaufs-Karte. */
const rangeChips = (key) => {
  const cur = rangeGet(key);
  return `<span class="rng" role="group" aria-label="Zeitraum">${Object.entries(RANGES).map(([d, R]) => `<button class="altab sm${Number(d) === cur ? " on" : ""}" data-act="range" data-rk="${key}" data-r="${d}" aria-pressed="${Number(d) === cur}"><span>${R.chip}</span></button>`).join("")}</span>`;
};
/** Lücke, ab der eine Linie unterbrochen wird: 2,5 Abstände der Werte. */
const rangeGap = (days) => (days > 1 ? RANGES[days].step * 2.5 : TREND_GAP);

const LONG = new Map(); // "period|Tage|eid" → { at, pts, loading }
const LONG_TTL = 30 * 60 * 1000;
const longKey = (period, days, e) => `${period}|${days}|${e}`;

/** Langzeitstatistik (Mittelwerte) für mehrere Sensoren in einer Abfrage; Leistung immer in W. */
async function longFetch(h, eids, days, period, start) {
  const step = period === "day" ? DAY_MS : 3600000, out = {};
  let stats = {};
  try {
    stats = (await h.callWS({ type: "recorder/statistics_during_period", start_time: new Date(start).toISOString(), statistic_ids: eids,
      period, types: ["mean"], units: { power: "W" } })) || {};
  } catch (err) { stats = {}; }
  for (const e of eids) out[e] = (stats[e] || []).map((r) => [tsMs(r.start) + step / 2, r.mean]).filter(([t, v]) => finite(t) && finite(v));
  return out;
}

/** Lädt fehlende Langzeit-Reihen gesammelt; cb läuft nach dem Laden. Ergebnis: true, solange noch geladen wird. */
function longEnsure(h, eids, days, period = RANGES[days].period, start = Date.now() - days * DAY_MS, cb = () => {}) {
  const now = Date.now();
  const missing = eids.filter((e) => { const r = LONG.get(longKey(period, days, e)); return !r || (!r.loading && now - r.at > LONG_TTL); });
  if (missing.length && h.callWS) {
    for (const e of missing) LONG.set(longKey(period, days, e), { at: now, pts: [], loading: true });
    longFetch(h, missing, days, period, start).then((res) => { for (const e of missing) LONG.set(longKey(period, days, e), { at: Date.now(), pts: res[e] || [], loading: false }); })
      .catch(() => { for (const e of missing) LONG.set(longKey(period, days, e), { at: Date.now(), pts: [], loading: false }); })
      .finally(cb);
  }
  return eids.some((e) => { const r = LONG.get(longKey(period, days, e)); return r && r.loading; });
}

/** Langzeit-Reihe eines Sensors; mit live hängt der aktuelle Wert bei „jetzt“ an. */
function longSeries(h, eid, days, period = RANGES[days].period, live = true) {
  const rec = eid && LONG.get(longKey(period, days, eid));
  if (!rec || rec.loading || !rec.pts.length) return rec && !rec.loading ? [] : null;
  const pts = rec.pts.slice(), cur = live ? num(h.states[eid]) : null;
  if (cur !== null && pts[pts.length - 1][0] < Date.now()) pts.push([Date.now(), cur]);
  return pts;
}

/** Stunden hinter einem Tagesmittel: beim Tag des Abrufs nur die bis dahin vollen Stunden (Home Assistant mittelt den
    laufenden Tag schon mit), sonst der ganze Tag, bei der Zeitumstellung 23 oder 25. t = Zeitpunkt in der Tagesmitte. */
function dayHours(eid, days, t) {
  const rec = LONG.get(longKey("day", days, eid)), a = new Date(t); a.setHours(0, 0, 0, 0);
  const b = new Date(a); b.setDate(a.getDate() + 1);
  const at = rec ? rec.at : Date.now();
  if (at >= b.getTime()) return Math.round((b - a) / 3600000);
  // die Statistik einer Stunde schreibt Home Assistant erst einige Sekunden nach der vollen Stunde
  return Math.max(1, Math.floor((at - 15000 - a) / 3600000));
}

const WD = ["So", "Mo", "Di", "Mi", "Do", "Fr", "Sa"];
const MON = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"];
const dm = (d) => `${d.getDate()}.${d.getMonth() + 1}.`;
/** Zeitpunkt für den Zeiger: Uhrzeit (24 h), Tag und Stunde (Woche, Monat) oder Datum (Jahr). */
function rangeClock(t, days) {
  const d = new Date(t);
  if (days === 1) return d.toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });
  if (days === 7) return `${WD[d.getDay()]} ${d.getHours()} Uhr`;
  if (days === 30) return `${WD[d.getDay()]} ${dm(d)} ${d.getHours()} Uhr`;
  return `${dm(d)}${d.getFullYear()}`;
}
/** Teilstriche der Zeitachse: 24 h alle 6 Stunden, Woche je Tag, Monat je Montag, Jahr je Monatsanfang. */
function rangeTicks(start, now, days) {
  const out = [], d = new Date(start);
  if (days === 1) {
    d.setMinutes(0, 0, 0);
    for (let t = d.getTime() + 3600000; t < now; t += 3600000) if (new Date(t).getHours() % 6 === 0) out.push([t, `${new Date(t).getHours()} Uhr`]);
    return out;
  }
  if (days === 365) {
    d.setDate(1); d.setHours(0, 0, 0, 0);
    for (d.setMonth(d.getMonth() + 1); d.getTime() < now; d.setMonth(d.getMonth() + 1)) out.push([d.getTime(), d.getMonth() ? MON[d.getMonth()] : String(d.getFullYear())]);
    return out;
  }
  d.setHours(0, 0, 0, 0);
  for (d.setDate(d.getDate() + 1); d.getTime() < now; d.setDate(d.getDate() + 1)) {
    if (days === 7) out.push([d.getTime(), WD[d.getDay()]]);
    else if (d.getDay() === 1) out.push([d.getTime(), dm(d)]);
  }
  return out;
}
/** Zeitachse zeichnen (Gitter im SVG und Beschriftung darunter); nur bei neuer Stunde, Breite oder Zeitraum. */
function rangeAxis(el, start, now, days, x, H = 100) {
  const trx = el.querySelector(".trx"), key = `${days}|${axisKey(trx, Math.floor(now / 3600000))}`;
  if (el._hour === key) return;
  el._hour = key;
  const tk = rangeTicks(start, now, days), cut = axisCut(trx);
  el.querySelector(".trgrid").innerHTML = tk.map(([t]) => `<line x1="${x(t).toFixed(1)}" x2="${x(t).toFixed(1)}" y1="0" y2="${H}"/>`).join("");
  // Woche: Wochentag mittig über dem Tag; sonst am Teilstrich. Beschriftungen mit zu wenig Abstand fallen weg.
  const w = trx ? trx.clientWidth : 0, minGap = w ? (34 / w) * 1000 : 0;
  let last = -1e9;
  const lab = [];
  for (const [t, txt] of tk) {
    const p = days === 7 ? x(Math.min(t + DAY_MS / 2, now)) : x(t);
    if (p >= cut || p - last < minGap) continue;
    last = p; lab.push(`<span style="left:${(p / 10).toFixed(2)}%">${txt}</span>`);
  }
  trx.innerHTML = lab.join("") + `<span class="now">jetzt</span>`;
}

export { axisCut, DAY_MS, dayHours, longEnsure, longSeries, rangeAxis, rangeChips, rangeClock, rangeGap, rangeGet, RANGES, rangeSet, rangeTicks, axisKey, finite, TREND, TREND_BUCKET, TREND_GAP, TREND_MS, TREND_TTL, trendAt, trendCardHTML, trendFetch, trendHover, trendPath, trendPush, trendScale, tsMs, updateTrend };
