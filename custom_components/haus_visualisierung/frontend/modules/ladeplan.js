/* Haus Visualisierung – Ladeplan der Wallbox: Abfahrt und Ziel in der Wallbox-Karte, Wochenplan in den Einstellungen.
 * Geplant und in evcc eingetragen wird im Backend (wallbox.py); hier nur Anzeige aus dem Schnappschuss des Alarmmanagers
 * (`wallbox`), das Formular und der Befehl `wallbox`. Ziel in %, wenn evcc Auto und Ladestand kennt, sonst in kWh.
 * Dazu „Hausakku schonen“ (Entladesperre von evcc) und Kosten/Sonnenanteil je Monat (Befehl `wallbox_monate`, `data-u="lmon"`). */

import { entName, esc, icon, NF0, NF1, setHtml } from "./grundlagen.js";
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
.lpr+.lpr{margin-top:10px}
.lpmon:empty{display:none}
.lpmon{margin-top:10px;padding-top:10px;border-top:1px solid var(--hv-line);font-size:13px}
.lpmon summary{list-style:none;cursor:pointer;display:flex;align-items:center;gap:10px}
.lpmon summary::-webkit-details-marker{display:none}
.lpmon summary ha-icon:last-child{margin-left:auto;transition:transform .2s}
.lpmon details[open] summary ha-icon:last-child{transform:rotate(180deg)}
.lpmt{width:100%;margin-top:8px;border-collapse:collapse;font-variant-numeric:tabular-nums}
.lpmt th{font-weight:400;font-size:12px;color:var(--hv-dim)}
.lpmt th,.lpmt td{padding:4px 0 4px 8px;text-align:right;white-space:nowrap}
.lpmt th:first-child,.lpmt td:first-child{padding-left:0;text-align:left}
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
const herkunft = (P) => (P.src === "woche" ? "Wochenplan" : P.src === "kalender" ? `Kalender: ${P.title}, ${uhr(P.start)} Uhr · ${P.min} min Fahrt${P.km ? `, ${P.km} km` : ""}` : "einmalig");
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
    sub.push(E ? "in evcc geplant" : herkunft(P));
  } else sub.push("evcc lädt nach Lademodus");
  if (S.unknown && !warn) warn = `Fahrzeit zu „${S.unknown}“ unbekannt, dafür ist nichts geplant`;
  const A = S.akku && S.akku.ctl !== false ? S.akku : null;
  const F = S.frost;
  const frost = F ? `<div class="lpr"><span class="lpt">${icon(F.mode === "heizt" || F.mode === "startet" ? "mdi:car-defrost-front" : "mdi:snowflake-alert")}<span><b>${esc(
    F.mode === "heizt" ? `${F.name} heizt vor` : F.mode === "startet" ? `${F.name}: Vorheizen startet` : F.mode === "fehler" ? "Vorheizen nicht gestartet" : "Frost vor der Abfahrt")}</b>${
    F.error ? `<small class="warn">${esc(F.error)}</small>` : ""}<small>draußen ${NF0.format(F.temp)} °C</small></span></span>
    ${F.buttons.map((b) => `<button class="pbtn sm" data-act="lp-heiz" data-no="${Number(b.no)}">${icon("mdi:car-defrost-front")}${esc(b.text)}</button>`).join("")}</div>` : "";
  setHtml(el, `<div class="lpr"><span class="lpt">${icon("mdi:calendar-clock")}<span><b>${esc(head)}</b>${warn ? `<small class="warn">${esc(warn)}</small>` : ""}<small>${esc(sub.join(" · "))}</small></span></span>
    <button class="pbtn sm" data-act="lp-auf">${icon("mdi:pencil-outline")}${P ? "Ändern" : "Planen"}</button>
    ${P ? `<button class="pbtn sm" data-act="lp-weg">${icon("mdi:close")}${P.src === "einmal" ? "Löschen" : "Auslassen"}</button>` : ""}</div>${frost}
    ${A ? `<div class="lpr"><span class="lpt">${icon("mdi:home-battery-outline")}<span><b>Hausakku schonen</b><small>${A.on && A.hold ? "Entladen ist gerade gesperrt" : "kein Akkustrom beim schnellen und geplanten Laden"}</small></span></span>
      <button class="altab sm${A.on ? " on" : ""}" data-act="lp-akku" aria-pressed="${!!A.on}" aria-label="Hausakku schonen"><span>${A.on ? "An" : "Aus"}</span></button></div>` : ""}`);
}

/* ---------- Kosten und Sonnenanteil je Monat ---------- */
const MON_TTL = 10 * 60000;
const NF2 = new Intl.NumberFormat("de-DE", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
let MON = { at: 0, data: null, busy: false };
const ladeMonateHTML = () => '<div class="lpmon" data-u="lmon"></div>';
const monat = (m, kurz) => new Date(+m.slice(0, 4), +m.slice(5) - 1, 1).toLocaleDateString("de-DE", kurz ? { month: "short", year: "2-digit" } : { month: "long" });

function updateLadeMonate(el, p) {
  useCss(STIL);
  if (!wbSnap().ready) { setHtml(el, ""); return; }
  if (!MON.busy && Date.now() - MON.at > MON_TTL) {
    MON.busy = true;
    p._hass.callWS({ type: `${DOMAIN}/wallbox_monate` }).then((r) => { MON.data = r; }, () => { /* alter Stand bleibt */ }).finally(() => {
      MON.busy = false; MON.at = Date.now();
      p.shadowRoot.querySelectorAll('[data-u="lmon"]').forEach((e) => updateLadeMonate(e, p));
    });
  }
  const L = (MON.data && MON.data.monate) || [], cur = (MON.data && MON.data.cur) || "€";
  if (!L.length) { setHtml(el, ""); return; }
  const eur = (v) => (v === null ? "–" : `${NF2.format(v)} ${cur}`), pct = (v) => (v === null ? "–" : `${NF0.format(v)} %`);
  const n = new Date(), jetzt = `${n.getFullYear()}-${pad(n.getMonth() + 1)}`;
  const M = L.find((x) => x.m === jetzt);
  const text = M ? [`${NF1.format(M.kwh)} kWh`, M.sun === null ? "" : `${pct(M.sun)} Sonne`, M.cost === null ? "" : eur(M.cost)].filter(Boolean).join(" · ") : "noch nichts geladen";
  const auf = !!el.querySelector("details[open]");
  setHtml(el, `<details${auf ? " open" : ""}><summary><span class="lpt">${icon("mdi:chart-bar")}<span><b>${esc(text)}</b><small>geladen im ${esc(monat(jetzt))}</small></span></span>${icon("mdi:chevron-down")}</summary>
    <table class="lpmt"><thead><tr><th>Monat</th><th>kWh</th><th>Sonne</th><th>Kosten</th><th>je kWh</th></tr></thead><tbody>${L.map((x) => `<tr><td>${esc(monat(x.m, true))}</td><td>${NF0.format(x.kwh)}</td><td>${pct(x.sun)}</td><td>${esc(eur(x.cost))}</td><td>${x.ct === null ? "–" : `${NF1.format(x.ct)} ct`}</td></tr>`).join("")}</tbody></table></details>`);
}

async function send(p, msg, text) {
  try {
    const r = await p._hass.callWS({ type: `${DOMAIN}/wallbox`, ...msg });
    p._toast(r.ok ? text : r.text);
    return r.ok;
  } catch (err) { p._toast(`${msg.action === "heat" ? "Vorheizen nicht gestartet" : "Ladeplan nicht gespeichert"}: ${err && err.message ? err.message : err}`); return false; }
}

/** Klicks im Ladeplan der Karte. */
async function lpAction(p, act, t) {
  const el = t.closest(".lplan");
  if (!el) return;
  if (act === "lp-auf") { el._offen = true; setHtml(el, formHTML(wbSnap())); return; }
  if (act === "lp-akku") {
    const A = wbSnap().akku;
    if (!A) return;
    try { await p._hass.callService("switch", A.on ? "turn_off" : "turn_on", { entity_id: A.eid }); p._toast(A.on ? "Hausakku darf das Auto wieder laden" : "Hausakku wird geschont"); }
    catch (err) { p._toast(`Nicht geschaltet: ${err && err.message ? err.message : err}`); }
    return;
  }
  if (act === "lp-heiz") { await send(p, { action: "heat", car: Number(t.dataset.no) }, "Vorheizen startet"); return; }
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

/** Abfahrten aus dem Kalender: Kalender wählen, Puffer, Mindestentfernung, Ziel. */
function calHTML(p, C, row) {
  const h = p._hass, ids = Object.keys(h.states).filter((e) => e.startsWith("calendar.")).sort((a, b) => entName(h, a).localeCompare(entName(h, b), "de"));
  const num = (key, lbl, unit, min, max) => `<div class="srow"><span class="lbl">${lbl}</span><input class="inp s" type="number" min="${min}" max="${max}" data-set="wallbox.plan.cal.${key}" data-num="1" value="${C[key]}" aria-label="${lbl}"><span class="rl">${unit}</span></div>`;
  return `<div class="fl-title">Abfahrten aus dem Kalender</div>
    ${row("Termine mit Ort einplanen", "cal.on", C.on)}
    ${C.on ? `${h.services && !h.services.waze_travel_time ? '<p class="hint">Dafür fehlt die Integration „Waze Travel Time“ in Home Assistant; ohne Fahrzeit entsteht keine Abfahrt.</p>' : ""}
    ${ids.map((e) => `<div class="srow"><span class="lbl">${esc(entName(h, e))}<small class="st">${esc(e)}</small></span><label class="tgl"><input type="checkbox" data-act="s-lp-cal" data-eid="${esc(e)}" ${C.cals.includes(e) ? "checked" : ""}><span></span></label></div>`).join("") || '<p class="hint">Keine Kalender gefunden.</p>'}
    ${num("buffer", "Puffer vor dem Termin", "min", 0, 120)}${num("min_km", "Erst ab Entfernung", "km", 0, 200)}
    ${num("soc", "Ziel", "%", 10, 100)}${num("kwh", "Ziel, wenn evcc das Auto nicht kennt", "kWh", 1, 200)}` : ""}`;
}

/** Auto startklar bei Frost: Temperatur, Vorlauf und je Auto die Entität, die das Vorheizen startet. */
function heatHTML(H, row) {
  const num = (key, lbl, unit, min, max) => `<div class="srow"><span class="lbl">${lbl}</span><input class="inp s" type="number" min="${min}" max="${max}" data-set="wallbox.plan.heat.${key}" data-num="1" value="${H[key]}" aria-label="${lbl}"><span class="rl">${unit}</span></div>`;
  return `<div class="fl-title">Auto startklar bei Frost</div>
    ${row("Vor der Abfahrt vorheizen oder erinnern", "heat.on", H.on)}
    ${H.on ? `${num("temp", "Wenn es draußen kälter ist als", "°C", -20, 10)}${num("lead", "So lange vor der Abfahrt", "min", 5, 60)}
    <p class="hint">Am Kabel heizt das Auto von selbst vor, sonst kommt eine Meldung mit Knopf. Ohne Entität bleibt es beim Hinweis. Passend sind Klima, Schalter, Taste, Skript oder Szene.</p>
    ${H.cars.map((c, i) => `<div class="srow"><span class="lbl">Auto ${i + 1}</span><input class="inp" data-set="wallbox.plan.heat.cars.${i}.name" value="${esc(c.name)}" placeholder="Name wie in evcc" aria-label="Auto ${i + 1}: Name"><input class="inp w" list="dl-all" data-set="wallbox.plan.heat.cars.${i}.entity" value="${esc(c.entity)}" placeholder="Entität zum Vorheizen" aria-label="Auto ${i + 1}: Entität"></div>`).join("")}` : ""}`;
}

/** Hinweis zum Hausakku in den Einstellungen (geschaltet wird in der Karte). */
function akkuHint(A) {
  if (!A) return "Hausakku schonen: evcc bietet die Entladesperre gerade nicht an (kein Speicher in evcc oder der Optimizer steuert ihn).";
  if (A.ctl === false) return "Hausakku schonen: evcc kann den Speicher nicht steuern, darum fehlt der Schalter in der Karte. In evcc muss der Speicher mit aktiver Batteriesteuerung eingerichtet sein.";
  return "Hausakku schonen schaltest du in der Wallbox-Karte. evcc sperrt dann das Entladen beim schnellen und geplanten Laden.";
}

/** Einstellungen → Energie → Wallbox: Wochenplan, Kalender und Meldungen. */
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
    ${P.cal ? calHTML(p, P.cal, row) : ""}
    ${P.heat ? heatHTML(P.heat, row) : ""}
    ${row("Im Urlaub aussetzen", "pause", P.pause)}
    ${S.ready === undefined ? "" : `<p class="hint">${akkuHint(S.akku)}</p>`}
    ${ruleRow}
    <div class="srow"><span class="lbl">Erinnern, wenn nicht angesteckt</span><input class="inp" type="time" data-set="wallbox.plan.remind_at" value="${esc(P.remind_at)}" aria-label="Erinnern ab"><label class="tgl"><input type="checkbox" data-set="wallbox.plan.remind" data-bool="1" ${P.remind ? "checked" : ""}><span></span></label></div>
    ${row("„Laden fertig“ melden", "done", P.done)}`;
}

function lpSetAction(p, act, t) {
  const D = p._draft;
  if (act === "s-lp-cal" && D) {
    const C = D.wallbox.plan.cal, e = t.dataset.eid;
    C.cals = t.checked ? [...new Set([...C.cals, e])] : C.cals.filter((x) => x !== e);
    p._dirtySettings = true;
    p._rerenderSettings();
    return true;
  }
  if (act !== "s-lp-tag" || !D) return false;
  const d = D.wallbox.plan.week[Number(t.dataset.i)];
  d.on = !d.on;
  p._dirtySettings = true;
  p._rerenderSettings();
  return true;
}

export { ladeMonateHTML, ladeplanHTML, lpAction, lpSetAction, lpSettingsHTML, planWindow, updateLadeMonate, updateLadeplan };
