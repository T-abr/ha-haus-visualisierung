/* Haus Visualisierung – Wartungsplaner: wiederkehrende Aufgaben mit Intervall und Fälligkeit, Seite „Wartung“,
 * Hinweise für die Meldungen und der Abschnitt in den Einstellungen (Haustechnik).
 * Die Aufgaben stehen im Layout (maintenance.tasks), wann sie erledigt wurden, schickt das Backend getrennt (MAINT).
 * Batteriewechsel je Gerät (quittiert auf der Batterieseite) stehen in MAINT unter „batt:<entity_id>“.
 * Betriebsstunden (wie maintenance.py): fällig nach Zeit, Stunden oder beidem (was zuerst eintritt); die Stunden liefert
 * ein Stundenzähler, „Erledigt“ merkt sich den Zählerstand (MAINT[id].hours). Der Filter der Lüftung CW300 ist eine feste
 * Aufgabe (ID „cw300“, Schalter maintenance.cw300): Laufzeit und Intervall kommen von der Lüftung, „Erledigt“ setzt sie
 * nach einer Rückfrage dort zurück. Verbrauchsteile der Saugroboter (saugroboter.js, „sauger:<sensor>“) sind feste
 * Aufgaben mit der Restlaufzeit vom Sauger; „Erledigt“ drückt dort den Knopf „… zurücksetzen“, falls vorhanden. */

import { DOMAIN } from "./version.js";
import { entName, esc, icon, isOn, NF0, num } from "./grundlagen.js";
import { FILTER_BALD, isCw300, ventEntities } from "./lueftung.js";
import { sgHours, sgTasks } from "./saugroboter.js";
import { langCls } from "./bausteine.js";
import { defCss, useCss } from "./stile.js";

/* Stile dieses Moduls (kommen erst in die Seite, wenn es etwas anzeigt) */
const STIL = defCss("wartung", `
/* Wartungsplaner */
.wrow.soon .wic{color:var(--hv-warm)}
.wrow.due .wdue{color:#ffa046;font-weight:600}
.wrow.soon .wdue{color:var(--hv-warm)}
.wnote{font-style:italic}
.wbar{display:block;height:4px;border-radius:2px;background:var(--hv-surface-2);margin-top:5px;overflow:hidden;max-width:320px}
.wbar i{display:block;height:100%;border-radius:2px;background:var(--hv-ok)}
.wrow.soon .wbar i{background:var(--hv-warm)}
.wrow.due .wbar i{background:#ffa046}
.wrow.due .wdone{background:var(--hv-accent);border-color:transparent;color:#fff}
.wtask .wsi{color:var(--hv-dim);display:inline-flex}
`);

/** {Aufgaben-ID: {last, by, history}} aus dem Backend (Abo …/subscribe, Feld „maintenance“) */
let MAINT = {};
const setMaint = (s) => { MAINT = s && typeof s === "object" ? s : {}; };

const UNITS = [["tage", "Tag", "Tage"], ["wochen", "Woche", "Wochen"], ["monate", "Monat", "Monate"], ["jahre", "Jahr", "Jahre"]];
const EVERY = { tage: "täglich", wochen: "wöchentlich", monate: "monatlich", jahre: "jährlich" };
const MODES = [["zeit", "nach Zeit"], ["stunden", "nach Betriebsstunden"], ["beides", "Zeit oder Stunden (was zuerst)"]];
const CW300 = "cw300";
const SOON_FRAC = 0.1;  // nach Betriebsstunden „demnächst“ in den letzten 10 % des Intervalls
/* Vorlagen: [Schlüssel, Titel, Symbol, Intervall, Einheit] */
const TEMPLATES = [
  ["filter", "Lüftungsfilter wechseln", "mdi:air-filter", 6, "monate"],
  ["rauch", "Rauchmelder testen", "mdi:smoke-detector-variant", 12, "monate"],
  ["kamin", "Kaminkehrer", "mdi:fireplace", 12, "monate"],
  ["heizung", "Heizungswartung", "mdi:water-boiler", 12, "monate"],
  ["wasser", "Wasserfilter tauschen", "mdi:water-check-outline", 6, "monate"],
  ["batterie", "Batterien tauschen", "mdi:battery-sync-outline", 12, "monate"],
  ["auto", "Auto / Wallbox prüfen", "mdi:ev-station", 12, "monate"],
];

/* ---------- Datum (lokal, ohne Uhrzeit) ---------- */
const pad = (n) => String(n).padStart(2, "0");
const isoDay = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const today = () => isoDay(new Date());
function parseDay(s) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(s || ""));
  return m ? new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3])) : null;
}
const fmtDay = (s) => { const d = parseDay(s); return d ? d.toLocaleDateString("de-DE", { day: "2-digit", month: "2-digit", year: "numeric" }) : ""; };
const dayDiff = (a, b) => Math.round((parseDay(a) - parseDay(b)) / 86400000);
/** Datum plus Intervall; Monate und Jahre bleiben am selben Tag (31. → Monatsende), wie maintenance.py */
function addInterval(s, n, unit) {
  const d = parseDay(s);
  if (!d) return "";
  if (unit === "tage" || unit === "wochen") { d.setDate(d.getDate() + n * (unit === "wochen" ? 7 : 1)); return isoDay(d); }
  const months = d.getMonth() + n * (unit === "jahre" ? 12 : 1), y = d.getFullYear() + Math.floor(months / 12), m = months % 12;
  return isoDay(new Date(y, m, Math.min(d.getDate(), new Date(y, m + 1, 0).getDate())));
}

/* ---------- Fälligkeit ---------- */
const maintEnabled = (L) => !L.maintenance || L.maintenance.enabled !== false;
/** Feste Aufgabe „Lüftungsfilter (CW300)“, wenn die Lüftung erkannt ist und der Schalter an ist */
function cwTask(h, L) {
  if (!h || !h.states || !maintEnabled(L) || (L.maintenance && L.maintenance.cw300 === false)) return null;
  const E = ventEntities(h, L);
  if (!E.filter_laufzeit || !h.states[E.filter_laufzeit]) return null;
  return { id: CW300, title: isCw300(h, E.filter_laufzeit) ? "Lüftungsfilter (CW300)" : "Lüftungsfilter", icon: "mdi:air-filter", mode: "stunden", cw: E, note: "Filterlaufzeit zählt die Lüftung" };
}
/** Alle Aufgaben: aus den Einstellungen plus die feste CW300-Aufgabe und die Verbrauchsteile der Saugroboter */
const allTasks = (L, h) => (maintEnabled(L) ? [...((L.maintenance && L.maintenance.tasks) || []), ...[cwTask(h, L)].filter(Boolean), ...sgTasks(h, L)] : []);
const maintOn = (L, h) => allTasks(L, h).length > 0;
const BATT = "batt:";
const battKeys = () => Object.keys(MAINT).filter((k) => k.startsWith(BATT) && parseDay(MAINT[k].last));
/** Seite „Wartung“ in der Navigation: Aufgaben vorhanden oder schon ein Batteriewechsel quittiert */
const maintVisible = (L, h) => maintOn(L, h) || maintEnabled(L) && battKeys().length > 0;
/** Zuletzt erledigt: das spätere von „Erledigt“ und dem Datum aus den Einstellungen */
function lastDone(t) {
  const s = MAINT[t.id] || {}, a = parseDay(s.last) ? s.last : "", b = parseDay(t.since) ? t.since : "";
  return a > b ? { date: a, by: s.by || "" } : { date: b, by: b && b === a ? s.by || "" : "" };
}
/** Zählerstand beim letzten Erledigt: aus „Erledigt“, außer das Datum in den Einstellungen ist später (wie maintenance.py) */
function hoursBase(t) {
  const s = MAINT[t.id] || {}, dh = typeof s.hours === "number" ? s.hours : null, sh = typeof t.since_hours === "number" ? t.since_hours : null;
  if (dh !== null && (sh === null || (parseDay(s.last) && (!parseDay(t.since) || s.last >= t.since)))) return dh;
  return sh;
}
/** Stand nach Betriebsstunden: {used, limit, rest, status} bzw. null ohne Zähler */
function hoursInfo(t, h) {
  if (t.vs) return sgHours(t, h);
  if (t.cw) {
    const used = num(h && h.states[t.cw.filter_laufzeit]), limit = num(h && h.states[t.cw.filter_wechselintervall]);
    if (used === null) return { off: true };
    const flag = isOn(h.states[t.cw.filter_wechseln]), rest = limit ? limit - used : null;
    return { used, limit, rest, status: flag || (rest !== null && rest <= 0) ? "due" : rest !== null && rest <= limit * FILTER_BALD ? "soon" : "ok" };
  }
  const now = num(h && t.sensor ? h.states[t.sensor] : null), limit = Math.max(1, Number(t.hours) || 1), base = hoursBase(t);
  if (now === null) return { off: true, limit };
  if (base === null) return { never: true, limit, status: "due" };
  const used = now >= base ? now - base : now, rest = limit - used;
  return { used, limit, rest, status: rest <= 0 ? "due" : rest <= limit * SOON_FRAC ? "soon" : "ok" };
}
const RANK = { due: 0, soon: 1, ok: 2 };
function taskInfo(t, L, h, now = today()) {
  useCss(STIL);
  const mode = t.mode || "zeit", byTime = mode !== "stunden", byHours = mode !== "zeit";
  const last = lastDone(t), n = Math.max(1, Number(t.interval) || 1), unit = t.unit || "monate";
  const due = byTime && last.date ? addInterval(last.date, n, unit) : "";
  const days = due ? dayDiff(due, now) : null;
  const lead = (L.maintenance && L.maintenance.lead_days) ?? 14;
  const tStatus = !byTime ? "ok" : days === null || days <= 0 ? "due" : days <= lead ? "soon" : "ok";
  const span = due ? dayDiff(due, last.date) : 0;
  const tFrac = !byTime ? 0 : !due ? 1 : span > 0 ? Math.min(1, Math.max(0, 1 - days / span)) : 1;
  const hrs = byHours ? hoursInfo(t, h) : null, hStatus = hrs && hrs.status ? hrs.status : "ok";
  const hFrac = hrs && hrs.used !== undefined && hrs.limit ? Math.min(1, Math.max(0, hrs.used / hrs.limit)) : hrs && (hrs.never || (hrs.vs && hrs.status === "due")) ? 1 : 0;
  const status = RANK[hStatus] < RANK[tStatus] ? hStatus : tStatus;
  const s = MAINT[t.id] || {};
  return { t, last, due, days: byTime ? days : undefined, hrs, status, tStatus, hStatus, frac: Math.max(tFrac, hFrac), undo: s.last === now && (s.history || []).length > 0 };
}
const intervalTxt = (t) => {
  const n = Math.max(1, Number(t.interval) || 1), u = UNITS.find(([k]) => k === t.unit) || UNITS[2];
  const time = n === 1 ? EVERY[u[0]] : `alle ${n} ${u[2]}`, hrs = `alle ${NF0.format(Math.max(1, Number(t.hours) || 1))} h`;
  if (t.cw) return "Wechselintervall der Lüftung";
  if (t.vs) return "Restlaufzeit meldet der Saugroboter";
  return t.mode === "stunden" ? hrs : t.mode === "beides" ? `${time} oder ${hrs.replace("alle ", "")}` : time;
};
function dueTxt(i) {
  if (i.days === null) return "noch nie erledigt";
  if (i.days === 0) return "heute fällig";
  if (i.days < 0) return `seit ${-i.days} ${i.days === -1 ? "Tag" : "Tagen"} fällig`;
  if (i.days === 1) return `morgen fällig · ${fmtDay(i.due)}`;
  return `fällig in ${i.days} Tagen · ${fmtDay(i.due)}`;
}
function hoursTxt(x) {
  if (x.off) return "Stundenzähler nicht verfügbar";
  if (x.vs) return x.status === "due" ? "jetzt tauschen bzw. reinigen" : `noch ${NF0.format(x.rest)} ${x.unit === "%" ? "%" : "h"}${x.limit && x.unit !== "%" ? ` von ${NF0.format(x.limit)} h` : ""}`;
  if (x.never) return "noch nie erledigt";
  const of = x.limit ? `${NF0.format(x.used)} von ${NF0.format(x.limit)} h` : `${NF0.format(x.used)} h gelaufen`;
  if (x.status === "due") return `fällig · ${of}`;
  return x.rest !== null && x.rest !== undefined ? `noch ${NF0.format(x.rest)} h · ${of}` : of;
}
/** Text zur Fälligkeit: nach Zeit, nach Stunden oder beides (das Dringendere zuerst) */
function statusTxt(i) {
  const time = i.days !== undefined ? dueTxt(i) : "", hrs = i.hrs ? hoursTxt(i.hrs) : "";
  return (i.hStatus !== i.tStatus && i.hStatus === i.status ? [hrs, time] : [time, hrs]).filter(Boolean).join(" · ");
}
const maintList = (L, h) => allTasks(L, h).map((t) => taskInfo(t, L, h))
  .sort((a, b) => RANK[a.status] - RANK[b.status] || (a.days ?? (a.days === null ? -1e9 : 1e9)) - (b.days ?? (b.days === null ? -1e9 : 1e9))
    || String(a.t.title).localeCompare(String(b.t.title), "de"));
const maintDueCount = (L, h) => maintList(L, h).filter((i) => i.status === "due").length;

/* ---------- Seite „Wartung“ ---------- */
/** Rückfrage am Knopf „Erledigt“, wenn er auch am Gerät etwas zurücksetzt */
const doneFrage = (t) => (t.cw ? ` data-confirm="always" data-ctitle="Lüftungsfilter gewechselt?" data-ctext="Setzt auch die Filterlaufzeit an der Lüftung auf 0 zurück." data-cok="Erledigt" data-cicon="mdi:air-filter"` : t.vs && t.vs.reset ? ` data-confirm="always" data-ctitle="${esc(t.title)} erledigt?" data-ctext="Setzt auch die Restlaufzeit am Saugroboter zurück." data-cok="Erledigt" data-cicon="mdi:robot-vacuum"` : "");
function rowHTML(i) {
  useCss(STIL);
  const t = i.t, last = i.last.date ? `zuletzt ${fmtDay(i.last.date)}${i.last.by ? ` · ${esc(i.last.by)}` : ""}` : "";
  return `<div class="wrow ${i.status}" data-task="${esc(t.id)}">
    <span class="wic">${icon(t.icon || "mdi:wrench-clock")}</span>
    <span class="wtx"><b>${esc(t.title || "Aufgabe")}</b><small class="wdue">${esc(statusTxt(i))}</small>
      <small>${esc(intervalTxt(t))}${last ? ` · ${last}` : ""}</small>${t.note ? `<small class="wnote">${esc(t.note)}</small>` : ""}
      <span class="wbar"><i style="width:${Math.round(i.frac * 100)}%"></i></span></span>
    <span class="wbtns">${i.undo ? `<button class="pbtn sm" data-act="wt-undo" data-task="${esc(t.id)}" title="Letztes „Erledigt“ zurücknehmen">${icon("mdi:undo")}<span>Rückgängig</span></button>` : ""}
      <button class="pbtn wdone" data-act="wt-done" data-task="${esc(t.id)}"${doneFrage(t)}>${icon("mdi:check")}<span>Erledigt</span></button></span></div>`;
}
/* ---------- Batteriewechsel (Batterieseite → Wartung) ---------- */
const battOf = (eid) => { const s = MAINT[BATT + eid]; return s && parseDay(s.last) ? s : null; };
/** Dauer zwischen zwei Tagen: „12 Tagen“, „5 Monaten“ (Dativ für „seit …“) bzw. „12 Tage“, „5 Monate“ (acc) */
function spanTxt(from, to, acc = false) {
  const d = Math.max(0, dayDiff(to, from)), pl = (n, one, many) => `${String(n).replace(".", ",")} ${n === 1 ? one : many + (acc ? "" : "n")}`;
  if (d < 60) return pl(d, "Tag", "Tage");
  const m = Math.round(d / 30.44);
  return m < 24 ? pl(m, "Monat", "Monate") : pl(Math.round(d / 365.25 * 10) / 10, "Jahr", "Jahre");
}
/** Zusatz für die Unterzeile einer Batterie-Kachel */
function battSub(eid) {
  const s = battOf(eid);
  return s ? `gewechselt ${fmtDay(s.last)}` : "";
}
/** Knopf in der Batterie-Kachel: „Gewechselt“ (nur bei schwach/kritisch) bzw. heute quittiert → Rückgängig */
function battBtnHTML(eid, low) {
  const s = battOf(eid), e = esc(eid);
  if (s && s.last === today()) return `<button class="btn sm bchg" data-act="batt-undo" data-eid="${e}" aria-label="Batteriewechsel von heute zurücknehmen" title="Batteriewechsel von heute zurücknehmen">${icon("mdi:undo")}</button>`;
  return low ? `<button class="btn sm bchg" data-act="batt-done" data-eid="${e}" aria-label="Batterie gewechselt – in der Wartung festhalten" title="Batterie gewechselt – in der Wartung festhalten">${icon("mdi:battery-sync-outline")}</button>` : "";
}
/** Batterie-Kachel: Unterzeile mit letztem Wechsel, Knopf „Gewechselt“ bei schwach/kritisch (Wartung) */
function battOpts(b, room, L) {
  const w = battSub(b.eid);
  return { sub: w ? `${room} · ${w}` : room, btn: battBtnHTML(b.eid, b.v !== null && b.v < L.battery_low) };
}
function battSectionHTML(h, m) {
  useCss(STIL);
  const now = today();
  const items = battKeys().map((k) => ({ eid: k.slice(BATT.length), s: MAINT[k] })).sort((a, b) => (b.s.last > a.s.last ? 1 : b.s.last < a.s.last ? -1 : 0));
  if (!items.length) return "";
  const rows = items.map(({ eid, s }) => {
    const area = m && m.eidArea ? m.eidArea.get(eid) : null, hist = (s.history || []).filter((x) => parseDay(x.date));
    const prev = hist.length > 1 ? `vorige Batterie hielt ${spanTxt(hist[hist.length - 2].date, hist[hist.length - 1].date, true)}` : "";
    const name = h && h.states[eid] ? entName(h, eid, area) : eid;
    return `<div class="wrow ok brow" data-batt="${esc(eid)}">
    <span class="wic">${icon("mdi:battery-sync-outline")}</span>
    <span class="wtx"><b>${esc(name)}</b><small class="wdue">gewechselt ${fmtDay(s.last)}${s.by ? ` · ${esc(s.by)}` : ""} · ${s.last === now ? "heute" : `seit ${spanTxt(s.last, now)}`}</small>
      ${area || prev ? `<small>${[area ? esc(area.name) : "", prev].filter(Boolean).join(" · ")}</small>` : ""}</span>
    <span class="wbtns">${s.last === now ? `<button class="pbtn sm" data-act="batt-undo" data-eid="${esc(eid)}" title="Batteriewechsel von heute zurücknehmen">${icon("mdi:undo")}<span>Rückgängig</span></button>` : ""}</span></div>`;
  }).join("");
  return `<div class="section glass wsec batt${langCls(items)}"><div class="shead">${icon("mdi:battery-sync-outline")}<span class="st">Batteriewechsel</span><span class="gc">${items.length}</span></div>
    <div class="wlist">${rows}</div></div>`;
}

/* ---------- Live-Stand nach Betriebsstunden (Bindung „wthrs“ in bindungen.js) ---------- */
const hrsSig = (L, h) => maintList(L, h).filter((i) => i.hrs).map((i) => `${i.t.id}:${i.status}:${statusTxt(i)}`).join("|");
/** Entitäten der Aufgaben nach Betriebsstunden: Stundenzähler bzw. Filter der Lüftung */
function wtWatch(L, h) {
  return allTasks(L, h).flatMap((t) => (t.cw ? [t.cw.filter_laufzeit, t.cw.filter_wechselintervall, t.cw.filter_wechseln] : t.vs ? [t.vs.sensor] : (t.mode || "zeit") !== "zeit" && t.sensor ? [t.sensor] : [])).filter(Boolean);
}
/** Zähler geändert: Seite nur neu aufbauen, wenn sich ein Text oder Status wirklich ändert */
function updateWt(el, ctx) {
  const sig = hrsSig(ctx._layout, ctx._hass);
  if (sig !== el.dataset.sig) { el.dataset.sig = sig; ctx._dirty = true; ctx._schedule(); }
}

/** Teil „Wartung“ der Seite „Pflege“: { n, due, edit, html }; html leer, wenn es weder Aufgaben noch quittierte Batteriewechsel gibt */
function maintPartHTML(L, isAdmin, h, m) {
  useCss(STIL);
  const edit = isAdmin ? `<button class="pbtn" data-act="go" data-to="einstellungen/wartungsplaner">${icon("mdi:pencil")}Aufgaben bearbeiten</button>` : "";
  const list = maintEnabled(L) ? maintList(L, h) : [], batt = maintEnabled(L) ? battSectionHTML(h, m) : "";
  const due = list.filter((i) => i.status === "due"), soon = list.filter((i) => i.status === "soon"), ok = list.filter((i) => i.status === "ok");
  const sec = (title, ic, items, cls = "") => items.length ? `<div class="section glass wsec ${cls}${langCls(items)}"><div class="shead${cls === "due" ? " alert" : ""}">${icon(ic)}<span class="st">${title}</span><span class="gc">${items.length}</span></div>
    <div class="wlist">${items.map(rowHTML).join("")}</div></div>` : "";
  const html = list.length || batt ? `<div class="wgrid wpflege${batt ? " wzwei" : ""}" data-u="wthrs" data-sig="${esc(hrsSig(L, h))}">${sec("Fällig", "mdi:wrench-clock", due, "due")}${sec("Demnächst", "mdi:calendar-clock", soon, "soon")}${sec("Später", "mdi:calendar-check", ok)}${batt}</div>` : "";
  return { n: list.length, due: due.length, edit, html };
}

/** Erledigt (heute) bzw. letztes Erledigt zurücknehmen; das Backend schickt den neuen Stand auch an andere Geräte */
async function maintCall(p, task, undo) {
  const t = allTasks(p._layout, p._hass).find((x) => x.id === task);
  try {
    const r = await p._hass.callWS({ type: `${DOMAIN}/maintenance_done`, task, ...(undo ? { undo: true } : {}) });
    setMaint(r && r.maintenance);
    p._dirty = true; p._flush();
    const i = t && taskInfo(t, p._layout, p._hass);
    p._toast(undo ? `Zurückgenommen: ${t ? t.title : task}` : `Erledigt: ${t ? t.title : task}${i && i.due ? ` · nächstes Mal ${fmtDay(i.due)}` : ""}`);
  } catch (err) { p._toast(`Nicht gespeichert: ${err && err.message ? err.message : err}`); }
}

/** Batteriewechsel quittieren bzw. den von heute zurücknehmen (gleicher Befehl, Schlüssel batt:<entity_id>) */
async function battCall(p, eid, undo) {
  const name = p._hass.states[eid] ? entName(p._hass, eid, p._model && p._model.eidArea ? p._model.eidArea.get(eid) : null) : eid;
  try {
    const r = await p._hass.callWS({ type: `${DOMAIN}/maintenance_done`, task: BATT + eid, ...(undo ? { undo: true } : {}) });
    setMaint(r && r.maintenance);
    p._dirty = true; p._flush();
    p._toast(undo ? `Zurückgenommen: ${name}` : `Batteriewechsel festgehalten: ${name}`);
  } catch (err) { p._toast(`Nicht gespeichert: ${err && err.message ? err.message : err}`); }
}

/* ---------- Einstellungen → Haustechnik ---------- */
/** Betriebsstunden einer Aufgabe: Stundenzähler, Intervall in h, Zählerstand beim letzten Erledigt */
function hoursRowHTML(t, p, h) {
  const now = num(h && t.sensor ? h.states[t.sensor] : null);
  return `<span class="rl">Zähler</span><input class="inp" style="flex:2 1 220px" list="dl-sensor" data-set="${p}.sensor" value="${esc(t.sensor || "")}" placeholder="sensor.…_betriebsstunden" title="Stundenzähler (h), der immer weiter zählt">
      <span class="rl">alle</span><input class="inp s" type="number" min="1" max="100000" data-set="${p}.hours" data-num="1" value="${Number(t.hours) || 1000}"><span class="rl">h</span>
      <span class="rl">Stand zuletzt</span><input class="inp s" type="number" min="0" step="any" data-set="${p}.since_hours" data-num="null" value="${typeof t.since_hours === "number" ? t.since_hours : ""}" title="Zählerstand beim letzten Erledigt (vor dem Wartungsplaner); ab hier zählen die Stunden">
      ${t.sensor ? `<small class="st">${now === null ? "Zähler nicht verfügbar" : `jetzt ${NF0.format(now)} h`}</small>` : ""}`;
}
/** Schalter für die feste Aufgabe „Lüftungsfilter (CW300)“, nur wenn die Lüftung erkannt ist */
function cwRowHTML(M, h) {
  const E = h ? ventEntities(h) : {};
  if (!E.filter_laufzeit) return "";
  return `<div class="srow"><span class="lbl">Lüftungsfilter${isCw300(h, E.filter_laufzeit) ? " (CW300)" : ""}<small>Feste Aufgabe mit Filterlaufzeit und Wechselintervall der Lüftung; „Erledigt“ setzt die Laufzeit an der Lüftung zurück${E.filter_zurucksetzen ? "" : " (dazu unter Haustechnik → Lüftung „Filter zurücksetzen“ zuordnen)"}. Die Meldung „Filter wechseln“ kommt dann aus der Wartung.</small></span><label class="tgl"><input type="checkbox" data-set="maintenance.cw300" data-bool="1" ${M.cw300 !== false ? "checked" : ""}><span></span></label></div>`;
}
function newTask(tpl) {
  const T = TEMPLATES.find(([k]) => k === tpl);
  // Startdatum heute: eine neue Aufgabe ist nicht sofort fällig; das Datum lässt sich anpassen
  return { id: `w${Date.now().toString(36)}`, title: T ? T[1] : "", icon: T ? T[2] : "mdi:wrench-clock", interval: T ? T[3] : 12, unit: T ? T[4] : "monate", since: today(), note: "", mode: "zeit", sensor: "", hours: 1000, since_hours: null };
}
function maintSettingsHTML(D, ruleRow = "", h = null) {
  useCss(STIL);
  const M = D.maintenance || { enabled: true, lead_days: 14, tasks: [] };
  const rows = (M.tasks || []).map((t, i) => {
    const p = `maintenance.tasks.${i}`, s = MAINT[t.id] || {};
    const done = parseDay(s.last) && s.last > (t.since || "") ? `<span class="rl" title="auf der Seite Wartung als erledigt markiert">erledigt ${fmtDay(s.last)}</span>` : "";
    return `<div class="rule wtask">
      <span class="wsi">${icon(t.icon || "mdi:wrench-clock")}</span>
      <input class="inp" style="flex:1 1 200px" data-set="${p}.title" value="${esc(t.title)}" placeholder="Titel, z. B. Lüftungsfilter wechseln">
      <select class="inp" data-set="${p}.mode" title="Wann die Aufgabe fällig ist">${MODES.map(([k, txt]) => `<option value="${k}" ${(t.mode || "zeit") === k ? "selected" : ""}>${txt}</option>`).join("")}</select>
      ${(t.mode || "zeit") !== "stunden" ? `<span class="rl">alle</span><input class="inp s" type="number" min="1" max="120" data-set="${p}.interval" data-num="1" value="${Number(t.interval) || 12}">
      <select class="inp" data-set="${p}.unit">${UNITS.map(([k, , many]) => `<option value="${k}" ${(t.unit || "monate") === k ? "selected" : ""}>${many}</option>`).join("")}</select>` : ""}
      <span class="rl">zuletzt</span><input class="inp" type="date" data-set="${p}.since" value="${esc(t.since || "")}" title="Zuletzt erledigt (vor dem Wartungsplaner); ab hier zählt das Intervall">${done}
      <button class="sbtn danger" data-act="s-wt-del" data-i="${i}" aria-label="Löschen" title="Löschen">${icon("mdi:delete-outline")}</button>
      ${(t.mode || "zeit") !== "zeit" ? hoursRowHTML(t, p, h) : ""}
      <input class="inp" style="flex:1 1 160px" data-set="${p}.icon" value="${esc(t.icon || "")}" placeholder="mdi:wrench-clock" title="Symbol">
      <input class="inp" style="flex:3 1 240px" data-set="${p}.note" value="${esc(t.note || "")}" placeholder="Notiz, z. B. Filter F7, 2 Stück, Firma Müller"></div>`;
  }).join("");
  return `<div class="set glass"><h2>${icon("mdi:wrench-clock")}Wartungsplaner</h2>
    <p class="hint">Wiederkehrende Aufgaben wie Lüftungsfilter, Rauchmelder testen, Kaminkehrer oder Heizungswartung. Die Seite „Wartung“ zeigt, was fällig ist; „Erledigt“ setzt das nächste Datum und darf jeder Benutzer drücken. Fällig wird eine Aufgabe nach Zeit, nach Betriebsstunden (Stundenzähler in h, für Geräte mit Ein/Aus z. B. über den HA-Helfer „Verlaufsstatistik“) oder nach dem, was zuerst eintritt. Fällige Aufgaben erscheinen als <b>Hinweis</b> in den Meldungen (Schalter „Fällige Wartung melden“) und, wenn eingestellt, als Push.</p>
    <div class="srow"><span class="lbl">Wartungsplaner<small>Seite „Wartung“ in der Navigation, sobald es Aufgaben gibt</small></span><label class="tgl"><input type="checkbox" data-set="maintenance.enabled" data-bool="1" ${M.enabled !== false ? "checked" : ""}><span></span></label></div>
    ${cwRowHTML(M, h)}
    <div class="srow"><span class="lbl">Demnächst<small>Tage vor der Fälligkeit, ab denen eine Aufgabe oben unter „Demnächst“ steht</small></span><input class="inp s" type="number" min="0" max="90" data-set="maintenance.lead_days" data-num="1" value="${M.lead_days ?? 14}"></div>
    ${ruleRow}
    <div class="fl-title">Aufgaben</div>
    ${rows || '<p class="hint">Noch keine Aufgaben. Eine Vorlage wählen oder eine eigene Aufgabe anlegen.</p>'}
    <div class="srow"><button class="pbtn" data-act="s-wt-add">${icon("mdi:plus")}Aufgabe hinzufügen</button>
      <span class="lbl" style="flex:0 0 auto;min-width:0"><small>Vorlagen:</small></span>
      ${TEMPLATES.map(([k, title, ic]) => `<button class="pbtn sm" data-act="s-wt-tpl" data-tpl="${k}">${icon(ic)}${esc(title)}</button>`).join("")}</div></div>`;
}

export { addInterval, allTasks, battCall, doneFrage, battOpts, MAINT, maintCall, maintDueCount, maintList, maintOn, maintPartHTML, maintSettingsHTML, maintVisible, newTask, setMaint, statusTxt, taskInfo, updateWt, wtWatch };
