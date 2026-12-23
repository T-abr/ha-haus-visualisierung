/* Haus Visualisierung – Ladeplan der Wallbox: Abfahrt und Ziel in der Wallbox-Karte, Wochenplan in den Einstellungen.
 * Geplant und in evcc eingetragen wird im Backend (wallbox.py); hier nur Anzeige aus dem Schnappschuss des Alarmmanagers
 * (`wallbox`), das Formular und der Befehl `wallbox`. Ziel in %, wenn evcc Auto und Ladestand kennt, sonst in kWh. */

import { esc, icon, setHtml } from "./grundlagen.js";
import { DOMAIN } from "./version.js";
import { ALARMS } from "./warnungen.js";
import { defCss, useCss } from "./stile.js";

const STIL = defCss("ladeplan", `
.lplan:empty{display:none}
.lplan{margin-top:10px;padding-top:10px;border-top:1px solid var(--hv-line);font-size:13px}
.lpr{display:flex;align-items:center;gap:8px 12px;flex-wrap:wrap}
.lpt{flex:1 1 220px;min-width:0;display:flex;align-items:center;gap:10px}
.lpt ha-icon{--mdc-icon-size:22px;color:var(--hv-dim);flex:none}
.lpt b{font-weight:500}
.lpt small{display:block;font-size:12px;color:var(--hv-dim)}
.lpt small.warn{color:#ffc277}
.lpf{display:flex;align-items:flex-end;gap:8px 10px;flex-wrap:wrap;margin-top:10px}
.lpf label{display:grid;gap:4px;font-size:12px;color:var(--hv-dim)}
.lpf .inp{margin:0}
.lpw{display:grid;gap:6px;margin:6px 0}
.lpwd{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.lpwd .altab{min-width:56px;justify-content:center}
.lpz{display:inline-flex;align-items:center;gap:8px}
.lpz .inp.xs{width:62px}
.narrow .lpz{margin-left:64px}
.lpwd.off .inp,.lpwd.off .rl{opacity:.45}
`);

const DAYS = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"];
const wbSnap = () => (ALARMS && ALARMS.wallbox) || {};
const pad = (n) => String(n).padStart(2, "0");
const uhr = (ts) => { const d = new Date(ts * 1000); return `${pad(d.getHours())}:${pad(d.getMinutes())}`; };
function tag(ts) {
  const d = new Date(ts * 1000), n = new Date(); d.setHours(0, 0, 0, 0); n.setHours(0, 0, 0, 0);
  const k = Math.round((d - n) / 86400000);
  return k === 0 ? "heute" : k === 1 ? "morgen" : DAYS[(d.getDay() + 6) % 7];
}
const ziel = (S, p) => (S.kind === "soc" ? `${p.soc} %` : S.kind === "kwh" ? `${p.kwh} kWh` : `${p.soc} % (sonst ${p.kwh} kWh)`);

/** Voraussichtliche Ladezeit {s, e} in ms für den Strompreis-Verlauf; null = kein Plan oder nichts bekannt. */
function planWindow() {
  const S = wbSnap();
  return (S.plan || S.evcc) && S.start && S.end && S.end * 1000 > Date.now() ? { s: S.start * 1000, e: S.end * 1000 } : null;
}

const ladeplanHTML = () => '<div class="lplan" data-u="lplan"></div>';

function formHTML(S) {
  const P = S.plan, now = new Date(), days = [];
  for (let i = 0; i < 7; i++) {
    const d = new Date(now); d.setDate(now.getDate() + i);
    days.push([`${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`, i === 0 ? "Heute" : i === 1 ? "Morgen" : DAYS[(d.getDay() + 6) % 7]]);
  }
  const at = P ? new Date(P.at * 1000) : null;
  const cur = at ? `${at.getFullYear()}-${pad(at.getMonth() + 1)}-${pad(at.getDate())}` : days[1][0];
  const soc = `<label>Ziel in %<input class="inp s" type="number" data-lp="soc" min="10" max="100" step="5" value="${P ? P.soc : 80}"></label>`;
  const kwh = `<label>${S.kind === "kwh" ? "Laden in kWh" : "sonst kWh"}<input class="inp s" type="number" data-lp="kwh" min="1" max="200" value="${P ? P.kwh : 20}"></label>`;
  return `<div class="lpf"><label>Abfahrt<select class="inp" data-lp="tag">${days.map(([v, t]) => `<option value="${v}" ${v === cur ? "selected" : ""}>${t}</option>`).join("")}</select></label>
    <label>Uhrzeit<input class="inp" type="time" data-lp="zeit" value="${P ? uhr(P.at) : "07:00"}"></label>
    ${S.kind === "kwh" ? "" : soc}${S.kind === "soc" ? "" : kwh}
    <button class="pbtn" data-act="lp-save">${icon("mdi:check")}Übernehmen</button><button class="pbtn" data-act="lp-zu">Abbrechen</button></div>`;
}

function updateLadeplan(el) {
  useCss(STIL);
  const S = wbSnap();
  if (!S.ready) { if (!el._offen) setHtml(el, ""); return; }
  if (el._offen) return; // Eingaben nicht überschreiben
  const P = S.plan, E = S.evcc, p = P || E;
  let head = "Kein Ladeplan", sub = [], warn = "";
  if (p) {
    head = `Abfahrt ${tag(p.at)} ${uhr(p.at)} Uhr · Ziel ${P ? ziel(S, P) : p.soc ? `${Math.round(p.soc)} %` : "laut evcc"}`;
    if (S.error) warn = `${S.error} – neuer Versuch folgt`;
    else if (S.off) warn = "Lademodus „Aus“: Der Plan wirkt so nicht";
    else if (P && !S.connected) sub.push(S.sent ? "wartet auf das Anstecken" : "wird beim Anstecken eingetragen");
    else if (S.start && S.end) sub.push(`lädt voraussichtlich ${tag(S.start)} ${uhr(S.start)} bis ${uhr(S.end)} Uhr`);
    sub.push(E ? "in evcc geplant" : P.src === "woche" ? "Wochenplan" : "einmalig");
  } else sub.push("evcc lädt nach Lademodus");
  setHtml(el, `<div class="lpr"><span class="lpt">${icon("mdi:calendar-clock")}<span><b>${esc(head)}</b>${warn ? `<small class="warn">${esc(warn)}</small>` : ""}<small>${esc(sub.join(" · "))}</small></span></span>
    <button class="pbtn sm" data-act="lp-auf">${icon("mdi:pencil-outline")}${P ? "Ändern" : "Planen"}</button>
    ${P ? `<button class="pbtn sm" data-act="lp-weg">${icon("mdi:close")}${P.src === "woche" ? "Auslassen" : "Löschen"}</button>` : ""}</div>`);
}

async function send(p, msg, text) {
  try {
    const r = await p._hass.callWS({ type: `${DOMAIN}/wallbox`, ...msg });
    p._toast(r.ok ? text : r.text);
    return r.ok;
  } catch (err) { p._toast(`Ladeplan nicht gespeichert: ${err && err.message ? err.message : err}`); return false; }
}

/** Klicks im Ladeplan der Karte. */
async function lpAction(p, act, t) {
  const el = t.closest(".lplan");
  if (!el) return;
  if (act === "lp-auf") { el._offen = true; setHtml(el, formHTML(wbSnap())); return; }
  if (act === "lp-weg") { await send(p, { action: "clear" }, "Fahrt gestrichen"); return; }
  if (act === "lp-save") {
    const v = (k) => { const i = el.querySelector(`[data-lp="${k}"]`); return i ? i.value : ""; };
    if (!v("zeit")) { p._toast("Uhrzeit fehlt"); return; }
    const msg = { action: "set", at: `${v("tag")}T${v("zeit")}:00` };
    for (const [k, lo, hi] of [["soc", 10, 100], ["kwh", 1, 200]]) {
      const n = Math.round(Number(v(k)));
      if (v(k) && n) msg[k] = Math.min(hi, Math.max(lo, n));
    }
    if (!(await send(p, msg, "Ladeplan gespeichert"))) return;
  }
  el._offen = false;
  updateLadeplan(el);
}

/** Einstellungen → Energie → Wallbox: Wochenplan und Meldungen. */
function lpSettingsHTML(p, D, ruleRow) {
  useCss(STIL);
  const P = D.wallbox.plan, S = wbSnap();
  const row = (lbl, key, on, small = "") => `<div class="srow"><span class="lbl">${lbl}${small ? `<small>${small}</small>` : ""}</span><label class="tgl"><input type="checkbox" data-set="wallbox.plan.${key}" data-bool="1" ${on ? "checked" : ""}><span></span></label></div>`;
  const num = (i, key, v, min, max) => `<input class="inp xs" type="number" min="${min}" max="${max}" data-set="wallbox.plan.week.${i}.${key}" data-num="1" value="${v}" aria-label="${DAYS[i]}: Ziel in ${key === "soc" ? "%" : "kWh"}">`;
  return `<div class="fl-title">Ladeplan (evcc)</div>
    <p class="hint">Trägt Abfahrt und Ziel in evcc ein; evcc lädt dann selbst mit Überschuss und in den günstigsten Stunden. Das Ziel gilt in %, wenn evcc das Auto und seinen Ladestand kennt, sonst in kWh. Einzelne Fahrten planst du direkt in der Wallbox-Karte, sie gehen dem Wochenplan vor.</p>
    ${S.ready === undefined ? '<p class="hint">Kein Ladepunkt der Integration „evcc☀🚘“ gefunden; der Ladeplan braucht sie.</p>' : ""}
    ${row("Wochenplan verwenden", "week_on", P.week_on)}
    <div class="lpw">${P.week.map((d, i) => `<div class="lpwd${d.on ? "" : " off"}"><button class="altab sm${d.on ? " on" : ""}" data-act="s-lp-tag" data-i="${i}" aria-pressed="${!!d.on}" aria-label="${DAYS[i]}"><span>${DAYS[i].slice(0, 2)}</span></button>
      <input class="inp" type="time" data-set="wallbox.plan.week.${i}.time" value="${esc(d.time)}" aria-label="${DAYS[i]}: Abfahrt"><span class="lpz">${num(i, "soc", d.soc, 10, 100)}<span class="rl">% bzw.</span>${num(i, "kwh", d.kwh, 1, 200)}<span class="rl">kWh</span></span></div>`).join("")}</div>
    ${row("Im Urlaub aussetzen", "pause", P.pause)}
    ${ruleRow}
    <div class="srow"><span class="lbl">Erinnern, wenn nicht angesteckt</span><input class="inp" type="time" data-set="wallbox.plan.remind_at" value="${esc(P.remind_at)}" aria-label="Erinnern ab"><label class="tgl"><input type="checkbox" data-set="wallbox.plan.remind" data-bool="1" ${P.remind ? "checked" : ""}><span></span></label></div>
    ${row("„Laden fertig“ melden", "done", P.done)}`;
}

function lpSetAction(p, act, t) {
  const D = p._draft;
  if (act !== "s-lp-tag" || !D) return false;
  const d = D.wallbox.plan.week[Number(t.dataset.i)];
  d.on = !d.on;
  p._dirtySettings = true;
  p._rerenderSettings();
  return true;
}

export { ladeplanHTML, lpAction, lpSetAction, lpSettingsHTML, planWindow, updateLadeplan };
