/* Haus Visualisierung – Alarmanlage (Alarmo oder jedes alarm_control_panel):
 * - Schild in der Kopfzeile (grün scharf, orange mit Sekunden beim Countdown, rot bei Alarm), Tippen = Bedienblatt
 * - Banner beim Scharfwerden und in der Eingangsverzögerung; am Wandpanel als Vollbild, das den Schoner weckt
 * - Bedienblatt und Karte „Alarmanlage“ auf der Seite Sicherheit: Zustand, seit wann, von wem, offene und überbrückte
 *   Sensoren, Knöpfe je Modus und Unscharf; bei offenen Sensoren „Trotzdem scharf (überbrücken)“
 * - Räume und Grundriss: offene Fenster/Türen werden markiert, solange die Anlage scharf ist; Zeile im Schoner
 * Zustand, Countdown (delay + last_changed), offene/überbrückte Sensoren liest das Panel aus der Entität. Schalten und
 * Fehler beim Scharfschalten laufen über das Backend (alarmanlage.py, Befehl …/anlage, Schnappschuss mode.anlage):
 * Vorher fragt die Visu ihre PIN ab (pin.js, „Alarm aus“ bzw. „Abwesend/Urlaub“), geschaltet wird mit dem hinterlegten Code.
 * Alles hängt an einer Bindung (data-u="anlage", Element .anhost auf jeder Seite, panel.js). */

import { blattAuf, blattWeg } from "./blatt.js";
import { DOMAIN } from "./version.js";
import { entName, esc, icon } from "./grundlagen.js";
import { ALARMO_TXT, ALARMS, clockOf, dayOf } from "./warnungen.js";
import { pinOk } from "./pin.js";
import { defCss, useCss } from "./stile.js";

const DOM = "alarm_control_panel.";
// Aktion, Name, Symbol, Bit in supported_features
const MODES = [["arm_home", "Zuhause", "mdi:home-lock", 1], ["arm_night", "Nacht", "mdi:weather-night", 4],
  ["arm_away", "Abwesend", "mdi:home-export-outline", 2], ["arm_vacation", "Urlaub", "mdi:airplane", 32], ["arm_custom_bypass", "Eigene", "mdi:shield-edit-outline", 16]];
const MODE_TXT = Object.fromEntries(MODES.map(([k, t]) => [k, t]));
const armed = (s) => typeof s === "string" && s.startsWith("armed_");
const pinKind = (act) => (act === "disarm" ? "disarm" : act === "arm_away" || act === "arm_vacation" ? "arm" : null);

const STIL = defCss("alarmanlage", `
.anbtn{display:inline-flex;align-items:center;gap:6px;height:34px;padding:0 11px 0 9px;border-radius:999px;background:var(--hv-surface);border:1px solid var(--hv-line);font-size:12.5px;white-space:nowrap;flex:none;color:var(--hv-dim)}
.anbtn ha-icon{--mdc-icon-size:18px}.anbtn[hidden]{display:none}
.anbtn.s-armed{color:var(--hv-ok);background:rgba(79,209,139,.14);border-color:rgba(79,209,139,.38)}
.anbtn.s-countdown{color:#ffa046;background:rgba(255,160,70,.16);border-color:rgba(255,160,70,.4);animation:anpulse 1.2s infinite}
.anbtn.s-triggered{color:#fff;background:var(--hv-alert);border-color:var(--hv-alert);animation:anpulse .8s infinite}
.narrow .anbtn .anl{display:none}.narrow .anbtn{padding:0 8px}
.anbtn.float{position:absolute;top:3px;right:48px;z-index:2}.wrap.bp:has(>.anbtn.float:not([hidden]))>.ptitle{padding-right:calc(var(--anw,160px) + 64px)}
@keyframes anpulse{50%{opacity:.55}}
/* Unter Statusleiste/Kamera des Handys bleiben: HA rückt nur das Panel ein, feste Elemente nicht */
.anbar{position:fixed;left:50%;top:calc(max(var(--hv-top,0px),var(--safe-area-inset-top,env(safe-area-inset-top,0px))) + 10px);width:max-content;box-sizing:border-box;transform:translateX(-50%);z-index:900;display:flex;align-items:center;gap:10px;padding:8px 10px 8px 14px;border-radius:16px;max-width:calc(100vw - 24px);
  background:rgba(40,28,10,.92);border:1px solid rgba(255,160,70,.5);box-shadow:0 8px 30px rgba(0,0,0,.4);font-size:14px}
.anbar.pending,.anbar.triggered{background:rgba(60,14,12,.94);border-color:var(--hv-alert)}
.anbar>ha-icon{--mdc-icon-size:22px;color:#ffa046}.anbar.pending>ha-icon,.anbar.triggered>ha-icon{color:var(--hv-alert)}
.anbar .ant{display:flex;flex-direction:column;min-width:0}.anbar .ant b{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.anbar .ant span{font-size:12px;color:var(--hv-dim)}
.narrow .anbar .ant b{white-space:normal}
.anbar .ancd{white-space:nowrap;font:700 20px/1 inherit;font-variant-numeric:tabular-nums;min-width:44px;text-align:right}
.anfull{position:fixed;inset:0;z-index:950;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;text-align:center;background:rgba(40,6,6,.94);padding:24px}
.anfull>ha-icon{--mdc-icon-size:64px;color:var(--hv-alert)}.anfull .aft{font-size:28px;font-weight:700}.anfull .afs{font-size:16px;color:var(--hv-dim)}
.anfull .ancd{font:700 96px/1 inherit;font-variant-numeric:tabular-nums}
.anfull .pbtn.big{font-size:20px;padding:16px 28px;border-radius:18px;background:var(--hv-alert);color:#fff}
.anbg{position:fixed;inset:0;z-index:920;display:flex;align-items:center;justify-content:center;background:rgba(5,8,14,.55);padding:calc(max(var(--hv-top,0px),var(--safe-area-inset-top,env(safe-area-inset-top,0px))) + 16px) 16px calc(env(safe-area-inset-bottom,0px) + 16px)}
.ansheet{width:min(440px,100%);max-height:100%;box-sizing:border-box;overflow:auto;padding:16px;border-radius:22px}
.ansheet .anhd{display:flex;align-items:center;gap:8px;margin-bottom:8px}.ansheet .anhd b{font-size:17px}.ansheet .anhd .sp{flex:1}
.anp+.anp{margin-top:14px;padding-top:12px;border-top:1px solid var(--hv-line)}
.anst{display:flex;align-items:center;gap:10px}.anst>ha-icon{--mdc-icon-size:30px;color:var(--hv-dim)}
.anst.s-armed>ha-icon{color:var(--hv-ok)}.anst.s-countdown>ha-icon{color:#ffa046}.anst.s-triggered>ha-icon{color:var(--hv-alert)}
.anst .ann{font-size:13px;color:var(--hv-dim)}.anst .anv{font-size:17px;font-weight:600}.anst .ancd{margin-left:auto;font:700 22px/1 inherit;font-variant-numeric:tabular-nums}
.anmeta{font-size:12.5px;color:var(--hv-dim);margin:4px 0 0 40px}
.anlist{margin:8px 0 0;padding:8px 10px;border-radius:12px;background:var(--hv-surface);font-size:13px}
.anlist.warn{background:rgba(255,160,70,.12);box-shadow:inset 0 0 0 1px rgba(255,160,70,.35)}
.anlist b{display:flex;align-items:center;gap:6px;font-size:12.5px;margin-bottom:3px}.anlist b ha-icon{--mdc-icon-size:16px}
.anlist div{padding:2px 0 2px 22px}.anlist small{color:var(--hv-dim)}
.anmodes{display:grid;grid-template-columns:repeat(auto-fit,minmax(86px,1fr));gap:8px;margin-top:10px}
.anmodes .anm{display:flex;flex-direction:column;align-items:center;gap:4px;padding:10px 4px;border-radius:14px;background:var(--hv-surface);font-size:12.5px}
.anmodes .anm ha-icon{--mdc-icon-size:22px}.anmodes .anm.on{background:rgba(79,209,139,.18);color:var(--hv-ok);box-shadow:inset 0 0 0 1.5px rgba(79,209,139,.5)}
.anmodes .anm.off{background:rgba(255,107,91,.14)}.anmodes .anm.off ha-icon{color:var(--hv-alert)}
.anacts{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
.ancard .shead{margin-bottom:6px}
[data-u="room"].anopen,.gpl.anopen{box-shadow:inset 0 0 0 2px #ffa046}
.gpl.anopen{border-radius:10px}
.svan{color:var(--hv-ok)}`);

/* ---------- Daten ---------- */
function anPanels(h) {
  return Object.keys((h && h.states) || {}).filter((e) => e.startsWith(DOM));
}
/** Die Anlage für Kopfzeile, Banner und Schoner: die gekoppelte (Hausmodus), sonst Alarmo, sonst die einzige. */
function anMain(h) {
  const M = ALARMS && ALARMS.mode, p = M && M.panel;
  if (p && h.states[p]) return p;
  const ids = anPanels(h);
  return ids.find((e) => e.includes("alarmo")) || (ids.length === 1 ? ids[0] : null);
}
const fails = () => (ALARMS && ALARMS.mode && ALARMS.mode.anlage && ALARMS.mode.anlage.fehler) || {};
const isAlarmo = (e) => { const A = ALARMS && ALARMS.mode && ALARMS.mode.anlage; return !!(A && (A.alarmo || []).includes(e)) || e.includes("alarmo"); };

/** Zustand einer Anlage zum Anzeigen. */
function anInfo(h, eid) {
  const st = h.states[eid];
  if (!st) return null;
  const a = st.attributes || {}, s = st.state;
  const delay = Number(a.delay) || 0;
  const end = (s === "arming" || s === "pending") && delay ? Date.parse(st.last_changed) + delay * 1000 : 0;
  const feat = Number(a.supported_features) || 0;
  const list = (x) => (Array.isArray(x) ? x : x && typeof x === "object" ? Object.keys(x) : []).filter((e) => typeof e === "string");
  const cls = s === "triggered" ? "s-triggered" : s === "arming" || s === "pending" ? "s-countdown" : armed(s) ? "s-armed" : "s-off";
  return {
    eid, st, s, cls, end, name: entName(h, eid),
    txt: ALARMO_TXT[s] || s,
    armMode: a.arm_mode || "", next: a.next_state || "",
    modes: MODES.filter(([, , , bit]) => !feat || feat & bit),
    open: list(a.open_sensors), bypassed: list(a.bypassed_sensors),
    by: a.changed_by || "", since: Date.parse(st.last_changed) / 1000,
    fail: fails()[eid] || null, alarmo: isAlarmo(eid),
  };
}
const left = (end) => Math.max(0, Math.round((end - Date.now()) / 1000));
const cdHTML = (end) => (end ? `<span class="ancd" data-ancd="${end}">${left(end)} s</span>` : "");
const modeName = (i) => {
  const k = (i.s === "arming" ? i.next || i.armMode : i.armMode || i.s).replace("armed_", "arm_");
  return MODE_TXT[k] || "";
};

/** Ort eines Sensors: Raum aus dem Modell */
function where(ctx, e) {
  for (const a of (ctx._model && ctx._model.areas && ctx._model.areas.values()) || []) {
    if (a.contacts.includes(e) || a.presence.includes(e) || Object.values(a.groups || {}).some((l) => Array.isArray(l) && l.includes(e))) return a;
  }
  return null;
}
const sensorRows = (ctx, ids) => ids.map((e) => { const a = where(ctx, e); return `<div>${esc(entName(ctx._hass, e, a))}${a ? ` <small>· ${esc(a.name)}</small>` : ""}</div>`; }).join("");

/* ---------- Kopfzeile (A) ---------- */
function anBtnHTML(h, float = false) {
  useCss(STIL);
  const eid = anMain(h);
  if (!eid) return "";
  return `<button class="anbtn${float ? " float" : ""}" data-act="an-open" data-eid="${esc(eid)}" title="Alarmanlage" aria-label="Alarmanlage"${float ? " hidden" : ""}>${icon("mdi:shield-home-outline")}<span class="anl"></span></button>`;
}
function updateBtn(b, h) {
  const i = anInfo(h, b.dataset.eid);
  if (!i) { b.hidden = true; return; }
  if (b.classList.contains("float")) b.hidden = i.s === "disarmed";
  b.className = `anbtn ${i.cls}${b.classList.contains("float") ? " float" : ""}`;
  const ic = i.s === "triggered" ? "mdi:alarm-light" : i.s === "disarmed" ? "mdi:shield-off-outline" : "mdi:shield-lock";
  const hi = b.querySelector("ha-icon");
  if (hi && hi.getAttribute("icon") !== ic) hi.setAttribute("icon", ic);
  const mn = modeName(i);
  const t = i.s === "disarmed" ? "Unscharf" : i.s === "triggered" ? "ALARM" : i.end ? `${left(i.end)} s` : `Scharf${mn ? ` · ${mn}` : ""}`;
  const l = b.querySelector(".anl");
  if (l && l.textContent !== t) l.textContent = t;
  if (i.end) b.querySelector(".anl").dataset.ancd = i.end; else delete b.querySelector(".anl").dataset.ancd;
  b.title = `${i.name}: ${i.txt}`;
  if (b.classList.contains("float")) floatRoom(b, t);
}
/** Schwebendes Schild: Seitentitel hält so viel Abstand, wie das Schild gerade breit ist (Text wechselt je Zustand). */
function floatRoom(b, t) {
  const k = `${b.hidden}|${t.replace(/\d/g, "0")}`;
  if (b._k === k || b.hidden || !b.isConnected) { b._k = k; return; }
  b._k = k;
  const w = b.offsetWidth;
  if (w && b.parentElement) b.parentElement.style.setProperty("--anw", `${w}px`);
}

/* ---------- Banner und Vollbild (B) ---------- */
function bannerHTML(ctx, i) {
  if (!i) return "";
  const wall = !!(ctx._wallIsOn && ctx._wallIsOn());
  const mn = modeName(i);
  if (i.s === "pending" && wall) {
    return `<div class="anfull" role="alertdialog" aria-label="Eingangsverzögerung">${icon("mdi:shield-alert")}
      <div class="aft">Alarmanlage ist scharf</div><div class="afs">Jetzt unscharf schalten, sonst löst der Alarm aus</div>
      ${i.end ? `<div class="ancd" data-ancd="${i.end}">${left(i.end)}</div>` : ""}
      <button class="pbtn big" data-act="an-set" data-eid="${esc(i.eid)}" data-action="disarm">${icon("mdi:shield-off-outline")}Unscharf schalten</button></div>`;
  }
  if (i.s === "arming") {
    return `<div class="anbar arming" role="status">${icon("mdi:shield-lock-outline")}<span class="ant"><b>Wird scharf${mn ? ` · ${esc(mn)}` : ""}</b><span>${esc(i.name)}</span></span>${cdHTML(i.end)}
      ${i.alarmo ? `<button class="pbtn sm" data-act="an-set" data-eid="${esc(i.eid)}" data-action="sofort">Sofort</button>` : ""}
      <button class="pbtn sm" data-act="an-set" data-eid="${esc(i.eid)}" data-action="disarm">Abbrechen</button></div>`;
  }
  if (i.s === "pending" || i.s === "triggered") {
    return `<div class="anbar ${i.s}" role="alert">${icon(i.s === "triggered" ? "mdi:alarm-light" : "mdi:shield-alert")}<span class="ant"><b>${i.s === "triggered" ? "Alarm ausgelöst" : "Eingangsverzögerung"}</b><span>${esc(i.name)}${i.s === "pending" ? " · jetzt unscharf schalten" : ""}</span></span>${cdHTML(i.end)}
      <button class="pbtn sm" data-act="an-set" data-eid="${esc(i.eid)}" data-action="disarm">Unscharf</button></div>`;
  }
  return "";
}

/* ---------- Bedienung (F): Inhalt für Blatt und Karte ---------- */
function bodyHTML(ctx, eid) {
  const h = ctx._hass, i = anInfo(h, eid);
  if (!i) return "";
  const mn = modeName(i);
  const ic = i.s === "triggered" ? "mdi:alarm-light" : i.s === "disarmed" ? "mdi:shield-off-outline" : "mdi:shield-lock";
  const meta = [i.since ? `seit ${clockOf(i.since)}${dayOf(i.since) !== "Heute" ? ` (${dayOf(i.since)})` : ""}` : "", i.by ? `von ${i.by}` : ""].filter(Boolean).join(" · ");
  const F = ctx._anFail && ctx._anFail.eid === eid ? ctx._anFail : null;
  const fail = F ? F.res : i.fail ? { ...i.fail, text: i.fail.text, sensors: i.fail.sensors } : null;
  const failIds = fail && fail.reason === "open_sensors" ? fail.sensors || [] : [];
  const failAct = F ? F.action : fail && fail.mode ? fail.mode : "";
  const force = failIds.length && i.alarmo && MODE_TXT[failAct] ? `<button class="pbtn sm" data-act="an-set" data-eid="${esc(eid)}" data-action="${esc(failAct)}" data-force="1">${icon("mdi:shield-alert-outline")}Trotzdem scharf (überbrücken)</button>` : "";
  const cur = armed(i.s) ? i.s.replace("armed_", "arm_") : i.s === "arming" ? (i.next || i.armMode).replace("armed_", "arm_") : "";
  return `<div class="anp" data-eid="${esc(eid)}">
    <div class="anst ${i.cls}">${icon(ic)}<div><div class="ann">${esc(i.name)}</div><div class="anv">${esc(i.s === "disarmed" ? "Unscharf" : i.s === "triggered" ? "ALARM ausgelöst" : i.s === "arming" ? `Wird scharf${mn ? ` · ${mn}` : ""}` : i.s === "pending" ? "Eingangsverzögerung" : `Scharf${mn ? ` · ${mn}` : ""}`)}</div></div>${cdHTML(i.end)}</div>
    ${meta ? `<div class="anmeta">${esc(meta)}</div>` : ""}
    ${fail ? `<div class="anlist warn"><b>${icon("mdi:shield-alert-outline")}Scharfschalten fehlgeschlagen${MODE_TXT[failAct] ? ` (${esc(MODE_TXT[failAct])})` : ""}</b>${failIds.length ? sensorRows(ctx, failIds) : `<div>${esc(fail.text || "")}</div>`}${force ? `<div class="anacts">${force}</div>` : ""}</div>` : ""}
    ${!fail && i.open.length ? `<div class="anlist warn"><b>${icon("mdi:window-open-variant")}Offen</b>${sensorRows(ctx, i.open)}</div>` : ""}
    ${i.bypassed.length ? `<div class="anlist"><b>${icon("mdi:shield-off-outline")}Überbrückt</b>${sensorRows(ctx, i.bypassed)}</div>` : ""}
    <div class="anmodes">${i.modes.map(([k, t, mi]) => `<button class="anm${cur === k ? " on" : ""}" data-act="an-set" data-eid="${esc(eid)}" data-action="${k}"${cur === k ? ' aria-pressed="true"' : ""}>${icon(mi)}<span>${t}</span></button>`).join("")}
      <button class="anm off" data-act="an-set" data-eid="${esc(eid)}" data-action="disarm"${i.s === "disarmed" ? " disabled" : ""}>${icon("mdi:shield-off-outline")}<span>Unscharf</span></button></div>
  </div>`;
}

/* ---------- Karte auf der Seite Sicherheit (C) ---------- */
function anCardHTML(h) {
  useCss(STIL);
  const ids = anPanels(h);
  if (!ids.length) return "";
  return `<div class="section glass ancard"><div class="shead">${icon("mdi:shield-home-outline")}<span class="st">Alarmanlage</span></div><div class="anbody"></div></div>`;
}

/* ---------- Bindung: alles auf einmal aktualisieren ---------- */
function anWatch(el, ctx) {
  const m = ctx._model;
  return [...anPanels(ctx._hass), ...((m && m.agg && m.agg.contacts) || [])];
}
function updateAnlage(el, ctx) {
  useCss(STIL);
  const h = ctx._hass, root = ctx.shadowRoot, main = anMain(h), i = main ? anInfo(h, main) : null;
  // Banner (B) und Vollbild; Eingangsverzögerung weckt das Wandpanel
  const bn = bannerHTML(ctx, i);
  if (el._h !== bn) { el._h = bn; el.innerHTML = bn; }
  if (i && i.s === "pending" && ctx._wallIsOn && ctx._wallIsOn()) {
    ctx._wallActive = Date.now();
    if (ctx._saverOn && ctx._saverHide) ctx._saverHide();
  }
  root.querySelectorAll(".anbtn").forEach((b) => updateBtn(b, h));
  root.querySelectorAll(".ancard .anbody").forEach((b) => { const x = anPanels(h).map((e) => bodyHTML(ctx, e)).join(""); if (b._h !== x) { b._h = x; b.innerHTML = x; } });
  const sh = root.querySelector(".anbg .anbody");
  if (sh) { const x = bodyHTML(ctx, sh.dataset.eid); if (sh._h !== x) { sh._h = x; sh.innerHTML = x; } }
  // Räume und Grundriss (D): offene Fenster und Türen markieren, solange scharf
  const on = !!i && (armed(i.s) || i.s === "arming"), m = ctx._model;
  root.querySelectorAll('[data-u="room"][data-area], .gpl[data-area]').forEach((r) => {
    const a = on && m && m.areas.get(r.dataset.area);
    const open = !!a && a.contacts.some((e) => { const s = h.states[e]; return s && s.state === "on"; });
    if (r.classList.contains("anopen") !== open) { r.classList.toggle("anopen", open); if (open) r.title = "Offen, obwohl die Alarmanlage scharf ist"; }
  });
  tick(ctx);
}

/** Sekunden zählen, solange irgendwo ein Countdown steht. */
function tick(ctx) {
  const root = ctx.shadowRoot;
  if (ctx._anTick || !root.querySelector("[data-ancd]")) return;
  ctx._anTick = setInterval(() => {
    const els = root.querySelectorAll("[data-ancd]");
    if (!els.length) { clearInterval(ctx._anTick); ctx._anTick = 0; return; }
    els.forEach((e) => { const n = left(Number(e.dataset.ancd)), t = e.closest(".anfull") ? String(n) : `${n} s`; if (e.textContent !== t) e.textContent = t; });
  }, 1000);
}

/* ---------- Aktionen ---------- */
function openSheet(ctx, eid) {
  useCss(STIL);
  closeSheet(ctx);
  const m = document.createElement("div");
  m.className = "anbg";
  m.innerHTML = `<div class="ansheet glass" role="dialog" aria-modal="true" aria-label="Alarmanlage"><div class="anhd">${icon("mdi:shield-home-outline")}<b>Alarmanlage</b><span class="sp"></span><button class="iconbtn" data-act="an-close" aria-label="Schließen">${icon("mdi:close")}</button></div><div class="anbody" data-eid="${esc(eid)}"></div></div>`;
  m.addEventListener("click", (ev) => { if (ev.target === m) closeSheet(ctx); });
  blattAuf(ctx, m, { zu: () => closeSheet(ctx), neu: () => refresh(ctx) });
  const b = m.querySelector(".anbody");
  b._h = bodyHTML(ctx, eid); b.innerHTML = b._h;
  tick(ctx);
}
function closeSheet(ctx) {
  blattWeg(ctx, ctx.shadowRoot.querySelector(".anbg"));
}
function refresh(ctx) {
  const host = ctx.shadowRoot.querySelector(".anhost");
  if (host) updateAnlage(host, ctx);
}

async function anSet(ctx, eid, action, force) {
  const what = action === "disarm" ? "Alarmanlage unscharf" : action === "sofort" ? "Sofort scharf" : `Scharf · ${MODE_TXT[action] || ""}`;
  if (!(await pinOk(ctx, pinKind(action), what))) return;
  ctx._anFail = null;
  try {
    const res = await ctx._hass.callWS({ type: `${DOMAIN}/anlage`, entity_id: eid, action, force: !!force });
    if (res && res.ok) {
      ctx._toast(action === "disarm" ? "Alarmanlage: unscharf" : action === "sofort" ? "Alarmanlage: sofort scharf" : `Alarmanlage: ${MODE_TXT[action] || "scharf"}`);
      if (action !== "sofort") closeSheet(ctx);
    } else {
      ctx._anFail = { eid, action, res: res || {} };
      ctx._toast(`Nicht geschaltet: ${(res && res.text) || "Anlage hat abgelehnt"}`, true);
      if (!ctx.shadowRoot.querySelector(".anbg")) openSheet(ctx, eid);
    }
  } catch (err) {
    ctx._toast(`Schalten fehlgeschlagen: ${err && err.message ? err.message : err}`, true);
  }
  refresh(ctx);
}

/** Klick mit data-act="an-*": true = erledigt */
async function anAction(ctx, act, t) {
  if (act === "an-open") { ctx._anFail = null; openSheet(ctx, t.dataset.eid || anMain(ctx._hass)); return true; }
  if (act === "an-close") { closeSheet(ctx); return true; }
  if (act === "an-set") { await anSet(ctx, t.dataset.eid, t.dataset.action, t.dataset.force === "1"); return true; }
  return false;
}

/* ---------- Schoner ---------- */
function anSaverHTML(h) {
  useCss(STIL);
  const eid = h && anMain(h), i = eid && anInfo(h, eid);
  if (!i || i.s === "disarmed") return "";
  const mn = modeName(i);
  return `<span class="svan">${icon(i.s === "triggered" ? "mdi:alarm-light" : "mdi:shield-lock")}${esc(i.s === "triggered" ? "ALARM" : i.s === "arming" ? "Wird scharf" : `Scharf${mn ? ` · ${mn}` : ""}`)}</span>`;
}

/** Gerüst je Seite: Bindung für Banner, Schild, Karte, Blatt und Markierungen (nur mit Alarmanlage) */
function anHostHTML(h) {
  useCss(STIL);
  return anPanels(h).length ? `<div class="anhost" data-u="anlage"></div>` : "";
}

export { anAction, anBtnHTML, anCardHTML, anHostHTML, anInfo, anMain, anPanels, anSaverHTML, anWatch, updateAnlage };
