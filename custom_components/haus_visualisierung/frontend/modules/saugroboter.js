/* Haus Visualisierung – Saugroboter: Karte auf der Übersicht (Status, Akku, Start/Pause/Station, Räume saugen), Knopf
 * „Raum saugen“ auf der Raumseite, Symbol im Grundriss, Zeile im Bildschirmschoner, Verbrauchsteile für die Seite „Pflege“
 * und der Abschnitt in den Einstellungen (Haustechnik). Gerechnet wird im Backend (saugroboter.py): welche Räume gerade
 * still sind, die Zuordnung der Saugerkarte, Alarmanlage und Saugen bei Abwesenheit; hier nur Anzeige aus dem
 * Schnappschuss des Alarmmanagers (ALARMS.sauger) und dem Zustand der vacuum-Entität. */

import { DOMAIN } from "./version.js";
import { entName, esc, icon, NF0, setHidden, setHtml, setText } from "./grundlagen.js";
import { ALARMS } from "./warnungen.js";
import { defCss, useCss } from "./stile.js";

const STIL = defCss("saugroboter", `
.sgov{padding:10px 12px 12px;margin-bottom:12px;display:flex;flex-direction:column;gap:6px}
.sgov.side{margin-bottom:0;border-radius:16px}
.sgov[hidden]{display:none}
.sghd{display:flex;align-items:center;gap:8px;min-height:26px}
.sghd>ha-icon{--mdc-icon-size:20px;color:var(--hv-dim)}
.sghd b{font-size:15px;font-weight:600}
.sghd small{font-size:12.5px;color:var(--hv-dim)}
.sghd .sp{flex:1}
.sgrow{display:flex;align-items:center;gap:10px;padding:6px 8px;border-radius:12px;background:var(--hv-surface-2);flex-wrap:wrap}
.sgic{display:flex;align-items:center;justify-content:center;width:34px;height:34px;flex:none;border:0;border-radius:10px;background:none;color:var(--hv-dim);cursor:pointer}
.sgic ha-icon{--mdc-icon-size:22px}
.sgrow.cleaning .sgic,.sgrow.returning .sgic{color:var(--hv-accent)}
.sgrow.error .sgic{color:var(--hv-alert)}
.sgn{flex:1;min-width:120px;display:flex;flex-direction:column;gap:1px}
.sgn b{font-size:14px;font-weight:600}
.sgn small{font-size:12px;color:var(--hv-dim);overflow-wrap:anywhere}
.sgrow.error .sgn small{color:var(--hv-alert)}
.sgbtns{display:flex;gap:6px;flex-wrap:wrap}
.sgnote{font-size:12px;color:var(--hv-dim);display:flex;align-items:center;gap:6px;padding:0 4px}
.sgnote ha-icon{--mdc-icon-size:16px}
.mbg.sgbg{padding:16px}
.sgsheet{width:min(520px,96vw);max-height:88vh;overflow:auto;padding:14px;display:flex;flex-direction:column;gap:10px}
.sgchips{display:flex;flex-wrap:wrap;gap:8px}
.sgchip{display:inline-flex;align-items:center;gap:6px;padding:8px 12px;border-radius:999px;border:1px solid var(--hv-line);background:var(--hv-surface);color:var(--hv-text);font:inherit;font-size:13.5px;cursor:pointer}
.sgchip.on{background:rgba(120,170,255,.18);border-color:var(--hv-accent);color:var(--hv-text)}
.sgchip ha-icon{--mdc-icon-size:18px}
.sgfoot{display:flex;gap:8px;justify-content:flex-end}
.saver .svsg{white-space:nowrap}
.sgnb{display:flex;gap:8px;align-items:center;margin:4px 0}
.sgnb .inp{flex:1;min-width:0}
`);

const TXT = { cleaning: "saugt", returning: "fährt zur Station", paused: "pausiert", docked: "in der Station", idle: "bereit",
  error: "Störung", off: "aus", unavailable: "nicht erreichbar", unknown: "unbekannt" };
const UNTERWEGS = ["cleaning", "returning", "paused"];
const CLEAN_AREA = 16384;

const cfgOf = (L) => (L && L.sauger) || {};
/** Schnappschuss des Backends: { geraete: [{eid, akku, raeume, jetzt, ziel, karte, flaechen, station, letzte, teile}], still, alarm, nachbarn } */
const snap = () => (ALARMS && ALARMS.sauger) || {};
const devOf = (eid) => (snap().geraete || []).find((g) => g.eid === eid) || null;
const areaName = (h, id) => (h && h.areas && h.areas[id] && h.areas[id].name) || id;
/** Saugroboter, die die Visu zeigt (wie Saugroboter.ents im Backend) */
function sgEnts(h, L) {
  const c = cfgOf(L);
  if (!h || !h.states || c.enabled === false) return [];
  const off = new Set(c.off || []);
  return Object.keys(h.states).filter((e) => e.startsWith("vacuum.") && !off.has(e)).sort();
}
const canAreas = (h, eid) => !!(h.states[eid] && (Number(h.states[eid].attributes.supported_features) & CLEAN_AREA));
const clock = (ts) => new Date(ts * 1000).toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });
function dayTxt(ts) {
  const d = new Date(ts * 1000), now = new Date(), y = new Date(now); y.setDate(now.getDate() - 1);
  if (d.toDateString() === now.toDateString()) return "heute";
  if (d.toDateString() === y.toDateString()) return "gestern";
  return d.toLocaleDateString("de-DE", { day: "2-digit", month: "2-digit" });
}
/** Räume, in denen gerade ein Sauger unterwegs ist (für Grundriss und Raumseite) */
const sgAreas = () => new Set((snap().geraete || []).flatMap((g) => (g.jetzt ? [g.jetzt] : g.raeume || [])));

/* ---------- Karte auf der Übersicht ---------- */
function sgCardHTML(h, L, variant = "") {
  const c = cfgOf(L);
  if (c.card === false || !sgEnts(h, L).length) return "";
  useCss(STIL);
  return `<div class="glass sgov${variant ? ` ${variant}` : ""}" data-u="sauger"><div class="sghd">${icon("mdi:robot-vacuum")}<b>Saugroboter</b><span class="sp"></span><small class="sgsum"></small></div>
    <div class="sgbody"></div></div>`;
}

function btn(act, eid, ic, txt, title = txt) {
  return `<button class="pbtn sm" data-act="${act}" data-eid="${esc(eid)}" title="${esc(title)}">${icon(ic)}${esc(txt)}</button>`;
}

/** Zustand eines Saugers als Text (Zustand, Räume unterwegs) und Akkustand (oder null); auch für das Symbol im Grundriss */
function sgStatus(h, eid) {
  const st = h.states[eid], s = st ? st.state : "unavailable", g = devOf(eid) || {};
  const a = g.akku && h.states[g.akku] ? Number(h.states[g.akku].state) : NaN, akku = Number.isFinite(a) ? a : null;
  const where = g.jetzt ? [areaName(h, g.jetzt)] : (g.ziel || []).map((x) => areaName(h, x));
  const parts = [TXT[s] || s];
  if (UNTERWEGS.includes(s) && where.length) parts.push(where.slice(0, 3).join(", ") + (where.length > 3 ? " …" : ""));
  if (akku !== null) parts.push(`${NF0.format(akku)} %`);
  return { text: parts.join(" · "), akku, parts };
}

function rowHTML(h, eid) {
  const st = h.states[eid], s = st ? st.state : "unavailable", g = devOf(eid) || {};
  const parts = sgStatus(h, eid).parts;
  const L = g.letzte || {};
  if (!UNTERWEGS.includes(s) && L.ende) parts.push(`zuletzt ${dayTxt(L.ende)} ${clock(L.start)}–${clock(L.ende)}`);
  const areas = canAreas(h, eid);
  let btns = "";
  if (s === "cleaning") btns = btn("sg-pause", eid, "mdi:pause", "Pause") + btn("sg-home", eid, "mdi:home-import-outline", "Station");
  else if (s === "returning") btns = btn("sg-pause", eid, "mdi:pause", "Pause");
  else if (s === "paused") btns = btn("sg-start", eid, "mdi:play", "Weiter") + btn("sg-home", eid, "mdi:home-import-outline", "Station");
  else if (s === "error" || s === "idle") btns = btn("sg-home", eid, "mdi:home-import-outline", "Station") + btn("sg-start", eid, "mdi:play", "Alles saugen");
  else if (s !== "unavailable") btns = btn("sg-start", eid, "mdi:play", "Alles saugen");
  if (areas && !["returning", "unavailable"].includes(s)) btns += btn("sg-raeume", eid, "mdi:floor-plan", "Räume", "Einzelne Räume saugen");
  return `<div class="sgrow ${esc(s)}"><button class="sgic" data-act="more" data-eid="${esc(eid)}" aria-label="${esc(entName(h, eid))}" title="${esc(entName(h, eid))}">${icon(s === "error" ? "mdi:robot-vacuum-alert" : "mdi:robot-vacuum")}</button>
    <span class="sgn"><b>${esc(entName(h, eid))}</b><small>${esc(parts.join(" · "))}</small></span><span class="sgbtns">${btns}</span></div>`;
}

function updateSauger(el, ctx) {
  useCss(STIL);
  const h = ctx._hass, ents = sgEnts(h, ctx._layout), S = snap();
  setHidden(el, !ents.length);
  const run = ents.filter((e) => h.states[e] && UNTERWEGS.includes(h.states[e].state)).length;
  setText(el, ".sgsum", run ? `${run} unterwegs` : "");
  const still = (S.still || []).map((a) => areaName(h, a));
  const notes = [still.length ? `<div class="sgnote">${icon("mdi:motion-sensor-off")}<span>Bewegungsmelder still: ${esc(still.join(", "))}</span></div>` : "",
    (S.alarm || []).length ? `<div class="sgnote">${icon("mdi:shield-half-full")}<span>Alarmanlage beim Saugen nur Türen und Fenster</span></div>` : ""].join("");
  setHtml(el.querySelector(".sgbody"), ents.map((e) => rowHTML(h, e)).join("") + notes);
}

const sgWatch = (el, c) => sgEnts(c._hass, c._layout).flatMap((e) => [e, (devOf(e) || {}).akku]).filter(Boolean);

/* ---------- Bildschirmschoner und Raumseite ---------- */
function sgSaverHTML(h, L) {
  if (cfgOf(L).saver === false) return "";
  const parts = sgEnts(h, L).filter((e) => h.states[e] && UNTERWEGS.includes(h.states[e].state)).map((e) => {
    const g = devOf(e) || {}, where = g.jetzt ? [g.jetzt] : g.ziel || [];
    return `<span class="svsg">${esc(entName(h, e))} ${esc(TXT[h.states[e].state])}${where.length ? ` · ${esc(where.slice(0, 2).map((a) => areaName(h, a)).join(", "))}` : ""}</span>`;
  });
  if (!parts.length) return "";
  useCss(STIL);
  return `<span>${icon("mdi:robot-vacuum")}${parts.join(" · ")}</span>`;
}

/** Knopf „Raum saugen“ im Raumkopf: nur, wenn ein Sauger diesen Bereich auf seiner Karte hat. */
function sgRoomChip(h, L, areaId) {
  const g = (snap().geraete || []).find((x) => sgEnts(h, L).includes(x.eid) && x.flaechen && (x.karte || []).includes(areaId));
  if (!g) return "";
  return `<button class="schip szadd" data-act="sg-raum" data-eid="${esc(g.eid)}" data-area="${esc(areaId)}" title="Saugroboter: nur diesen Raum saugen">${icon("mdi:robot-vacuum")}<span>Raum saugen</span></button>`;
}

/* ---------- Räume wählen ---------- */
function openSheet(p, eid) {
  closeSheet(p);
  useCss(STIL);
  const h = p._hass, g = devOf(eid) || {}, karte = g.karte || [];
  p._sgSel = new Set();
  const m = document.createElement("div");
  m.className = "mbg sgbg";
  const chips = karte.map((a) => `<button class="sgchip" data-act="sg-pick" data-area="${esc(a)}" aria-pressed="false">${icon("mdi:checkbox-blank-circle-outline")}${esc(areaName(h, a))}</button>`).join("");
  m.innerHTML = `<div class="modal glass sgsheet" role="dialog" aria-modal="true" aria-label="Räume saugen">
    <div class="sghd">${icon("mdi:robot-vacuum")}<b>Räume saugen</b><small>${esc(entName(h, eid))}</small><span class="sp"></span>
      <button class="iconbtn" data-act="sg-close" aria-label="Schließen" title="Schließen">${icon("mdi:close")}</button></div>
    ${chips ? `<div class="sgchips">${chips}</div>` : `<p class="hint">Noch keine Räume zugeordnet: in Home Assistant den Saugroboter öffnen, im Menü „Bereiche zuordnen“ und die Räume der Saugerkarte den Bereichen zuweisen.</p>`}
    <div class="sgfoot"><button class="pbtn" data-act="sg-close">Abbrechen</button><button class="pbtn on" data-act="sg-go" data-eid="${esc(eid)}" disabled>${icon("mdi:play")}Saugen</button></div></div>`;
  m.addEventListener("click", (ev) => { if (ev.target === m) closeSheet(p); });
  (p.shadowRoot.querySelector(".app") || p.shadowRoot).appendChild(m);
}
function closeSheet(p) {
  const m = p.shadowRoot && p.shadowRoot.querySelector(".sgbg");
  if (m) m.remove();
}
async function call(p, eid, action, areas) {
  try {
    const r = await p._hass.callWS({ type: `${DOMAIN}/sauger`, entity_id: eid, action, ...(areas ? { areas } : {}) });
    if (r && r.ok === false) p._toast(r.text || "Nicht möglich");
    else if (areas) p._toast(`${entName(p._hass, eid)} saugt: ${areas.map((a) => areaName(p._hass, a)).join(", ")}`);
  } catch (err) { p._toast(`Nicht möglich: ${err && err.message ? err.message : err}`); }
}

/* ---------- Pflege: Verbrauchsteile ---------- */
/** Feste Aufgaben der Seite „Pflege“: je Verbrauchsteil {id, title, icon, mode, vs} (Restlaufzeit vom Sauger) */
function sgTasks(h, L) {
  if (cfgOf(L).enabled === false || !h || !h.states) return [];
  return (snap().geraete || []).filter((g) => h.states[g.eid]).flatMap((g) => (g.teile || []).map((t) => ({
    id: t.id, title: `${entName(h, g.eid)}: ${t.name}`, icon: t.icon, mode: "stunden", vs: t, note: t.reset ? "" : "Restlaufzeit in der App bzw. am Sauger zurücksetzen (Knopf „… zurücksetzen“ in Home Assistant aktivieren, dann geht es mit „Erledigt“)",
  })));
}
/** Stand eines Verbrauchsteils wie hoursInfo in wartung.js: {used, limit, rest, unit, status, vs} */
function sgHours(t, h) {
  const st = h && h.states[t.vs.sensor];
  const v = st ? Number(st.state) : NaN;
  if (!Number.isFinite(v)) return { off: true };
  const unit = st.attributes.unit_of_measurement === "%" ? "%" : "h";
  const f = { s: 1 / 3600, min: 1 / 60, h: 1, d: 24 }[st.attributes.unit_of_measurement] ?? 1;
  const rest = unit === "%" ? v : v * f, limit = unit === "%" ? 100 : t.vs.limit || null;
  const soon = limit ? rest <= limit * 0.1 : rest <= 5;
  return { vs: true, unit, rest, limit, used: limit ? Math.max(0, limit - rest) : undefined, status: rest <= 0 ? "due" : soon ? "soon" : "ok" };
}

/* ---------- Einstellungen (Haustechnik) ---------- */
function sgSettingsHTML(p, D, ruleRow = "") {
  useCss(STIL);
  const h = p._hass, S = D.sauger || {}, all = Object.keys(h.states).filter((e) => e.startsWith("vacuum.")).sort();
  const tg = (path, on) => `<label class="tgl"><input type="checkbox" data-set="${path}" data-bool="1" ${on ? "checked" : ""}><span></span></label>`;
  const sn = snap(), off = new Set(S.off || []);
  const karte = [...new Set((sn.geraete || []).flatMap((g) => g.karte || []))];
  const areas = Object.values(h.areas || {}).sort((a, b) => String(a.name).localeCompare(String(b.name), "de"));
  const door = Object.entries(sn.nachbarn || {}).flatMap(([a, bs]) => bs.filter((b) => a < b && !((S.nachbarn || {})[a] || []).includes(b) && !((S.nachbarn || {})[b] || []).includes(a)).map((b) => `${areaName(h, a)} – ${areaName(h, b)}`));
  const manual = Object.entries(S.nachbarn || {}).flatMap(([a, bs]) => bs.map((b) => `<div class="sgnb">${icon("mdi:door-open")}<span class="lbl">${esc(areaName(h, a))} – ${esc(areaName(h, b))}</span>
      <button class="iconbtn" data-act="s-sg-nbdel" data-a="${esc(a)}" data-b="${esc(b)}" aria-label="Entfernen" title="Entfernen">${icon("mdi:close")}</button></div>`)).join("");
  const opts = areas.map((a) => `<option value="${esc(a.area_id)}">${esc(a.name)}</option>`).join("");
  const panel = Object.keys(h.states).find((e) => e.startsWith("alarm_control_panel.") && e.includes("alarmo"));
  const custom = panel && Number(h.states[panel].attributes.supported_features) & 16;
  const modeChip = (m, t) => { const on = (S.auto_modes || ["abwesend"]).includes(m); return `<button class="sgchip${on ? " on" : ""}" data-act="s-sg-mode" data-m="${m}" aria-pressed="${on}">${esc(t)}</button>`; };
  const immerChips = areas.map((a) => { const on = (S.immer || []).includes(a.area_id); return `<button class="sgchip${on ? " on" : ""}" data-act="s-sg-immer" data-area="${esc(a.area_id)}" aria-pressed="${on}">${esc(a.name)}</button>`; }).join("");
  const roomChips = karte.map((a) => { const on = (S.auto_raeume || []).includes(a); return `<button class="sgchip${on ? " on" : ""}" data-act="s-sg-room" data-area="${esc(a)}" aria-pressed="${on}">${esc(areaName(h, a))}</button>`; }).join("");
  return `<div class="set glass" data-sec="saugroboter"><h2>${icon("mdi:robot-vacuum")}Saugroboter</h2>
    <p class="hint">Status und Bedienung auf der Übersicht, „Raum saugen“ auf der Raumseite. Einzelne Räume saugt die Visu über die Bereiche, die du in Home Assistant der Karte des Saugers zuordnest (Saugroboter öffnen → Menü → „Bereiche zuordnen“).</p>
    <div class="srow"><span class="lbl">Saugroboter einbinden${all.length ? `<small class="st">${esc(all.map((e) => entName(h, e)).join(", "))}</small>` : '<small class="st">kein Saugroboter gefunden</small>'}</span>${tg("sauger.enabled", S.enabled !== false)}</div>
    ${all.length > 1 ? all.map((e) => `<div class="srow"><span class="lbl">${esc(entName(h, e))}<small>${esc(e)}</small></span><label class="tgl"><input type="checkbox" data-act="s-sg-off" data-eid="${esc(e)}" ${off.has(e) ? "" : "checked"}><span></span></label></div>`).join("") : ""}
    <div class="srow"><span class="lbl">Karte auf der Übersicht</span>${tg("sauger.card", S.card !== false)}</div>
    <div class="srow"><span class="lbl">Im Bildschirmschoner<small>solange er unterwegs ist</small></span>${tg("sauger.saver", S.saver !== false)}</div>
    ${ruleRow}
    <div class="srow"><span class="lbl">„Saugen fertig“ melden<small>Hinweis mit Räumen und Dauer, verschwindet nach 2 Stunden</small></span>${tg("sauger.fertig", S.fertig !== false)}</div>
    <div class="fl-title">Bewegungsmelder beim Saugen</div>
    <div class="srow"><span class="lbl">Melder still, wo er saugt<small>Bewegung bei Abwesenheit aus den Räumen, die er gerade reinigt, kommt nur still ins Alarmbuch (kein Push). Andere Räume melden wie immer.</small></span>${tg("sauger.still", S.still !== false)}</div>
    <div class="srow"><span class="lbl">Auch Nachbarräume mit Tür<small>Räume mit Tür zum Raum, den er reinigt, sind auch still (Türen im Grundriss unter Haus → Grundriss oder unten von Hand)</small>${door.length ? `<small class="st">Türen im Grundriss: ${esc(door.join(", "))}</small>` : ""}</span>${tg("sauger.tueren", S.tueren !== false)}</div>
    ${manual}
    <div class="sgnb"><select class="inp" data-sg-nb="a" aria-label="Raum">${opts}</select><span class="rl">–</span><select class="inp" data-sg-nb="b" aria-label="Nachbarraum">${opts}</select>
      <button class="pbtn sm" data-act="s-sg-nbadd">${icon("mdi:plus")}Tür eintragen</button></div>
    <div class="srow"><span class="lbl">Immer still beim Saugen<small>während jeder Fahrt, egal in welchem Raum er gerade ist (z. B. Treppenhaus)</small></span><span class="sgchips">${immerChips}</span></div>
    <div class="srow"><span class="lbl">Nachlauf<small>so lange nach dem Andocken weiter still</small></span><input class="inp s" type="number" min="0" max="30" data-set="sauger.nachlauf" data-num="1" value="${S.nachlauf ?? 3}"><span class="rl">min</span></div>
    <div class="fl-title">Alarmanlage</div>
    <div class="srow"><span class="lbl">Beim Saugen nur Türen und Fenster scharf<small>Ist die Anlage „Abwesend“ oder „Urlaub“, schaltet die Visu vor dem Losfahren auf den Alarmo-Modus „Benutzerdefiniert“ und nach dem Andocken (plus Nachlauf) zurück. In Alarmo „Benutzerdefiniert“ aktivieren und dort nur Tür- und Fensterkontakte eintragen.</small>${panel ? (custom ? "" : '<small class="st">„Benutzerdefiniert“ ist in Alarmo noch nicht aktiviert</small>') : '<small class="st">Alarmo nicht gefunden</small>'}</span>${tg("sauger.alarmo", !!S.alarmo)}</div>
    <div class="fl-title">Saugen bei Abwesenheit</div>
    <div class="srow"><span class="lbl">Automatisch saugen, wenn alle weg sind<small>einmal je Abwesenheit, nur wenn er in der Station steht</small></span>${tg("sauger.auto", !!S.auto)}</div>
    <div class="srow"><span class="lbl">In diesen Hausmodi</span><span class="sgchips">${modeChip("abwesend", "Abwesend")}${modeChip("urlaub", "Urlaub")}</span></div>
    <div class="srow"><span class="lbl">Frühestens nach</span><input class="inp s" type="number" min="0" max="240" data-set="sauger.auto_warten" data-num="1" value="${S.auto_warten ?? 15}"><span class="rl">min</span></div>
    <div class="srow"><span class="lbl">Zwischen<small>leer = jederzeit</small></span><input class="inp s" type="time" data-set="sauger.auto_von" value="${esc(S.auto_von ?? "09:00")}"><span class="rl">–</span><input class="inp s" type="time" data-set="sauger.auto_bis" value="${esc(S.auto_bis ?? "18:00")}"></div>
    <div class="srow"><span class="lbl">Höchstens alle<small>0 = bei jeder Abwesenheit</small></span><input class="inp s" type="number" min="0" max="14" data-set="sauger.auto_tage" data-num="1" value="${S.auto_tage ?? 1}"><span class="rl">Tage</span></div>
    ${roomChips ? `<div class="srow"><span class="lbl">Nur diese Räume<small>nichts gewählt = alles</small></span><span class="sgchips">${roomChips}</span></div>` : ""}
    <p class="hint">Verbrauchsteile (Bürsten, Filter, Sensoren) stehen auf der Seite „Pflege“, sobald der Sauger ihre Restlaufzeit meldet.</p>
  </div>`;
}

/** Klicks: Karte, Räume, Raumseite und Einstellungen; true = erledigt. */
function sgAction(p, act, t) {
  const eid = t.dataset.eid;
  if (act === "sg-start") { call(p, eid, "start"); return true; }
  if (act === "sg-pause") { call(p, eid, "pause"); return true; }
  if (act === "sg-home") { call(p, eid, "home"); return true; }
  if (act === "sg-raeume") { openSheet(p, eid); return true; }
  if (act === "sg-close") { closeSheet(p); return true; }
  if (act === "sg-raum") { call(p, eid, "clean_area", [t.dataset.area]); return true; }
  if (act === "sg-pick") {
    const a = t.dataset.area, sel = p._sgSel || (p._sgSel = new Set());
    if (sel.has(a)) sel.delete(a); else sel.add(a);
    const on = sel.has(a);
    t.classList.toggle("on", on); t.setAttribute("aria-pressed", String(on));
    const ic = t.querySelector("ha-icon"); if (ic) ic.setAttribute("icon", on ? "mdi:check-circle" : "mdi:checkbox-blank-circle-outline");
    const go = p.shadowRoot.querySelector('.sgbg [data-act="sg-go"]'); if (go) go.disabled = !sel.size;
    return true;
  }
  if (act === "sg-go") {
    const areas = [...(p._sgSel || [])];
    if (!areas.length) return true;
    closeSheet(p);
    call(p, eid, "clean_area", areas);
    return true;
  }
  const D = p._draft;
  if (!D || !act.startsWith("s-sg-")) return false;
  const S = D.sauger = D.sauger || {};
  if (act === "s-sg-off") {
    const off = new Set(S.off || []);
    if (t.checked) off.delete(eid); else off.add(eid);
    S.off = [...off];
  } else if (act === "s-sg-mode") {
    const cur = S.auto_modes || ["abwesend"], m = t.dataset.m;
    const next = cur.includes(m) ? cur.filter((x) => x !== m) : [...cur, m];
    if (!next.length) { p._toast("Mindestens ein Hausmodus"); return true; }
    S.auto_modes = ["abwesend", "urlaub"].filter((x) => next.includes(x));
  } else if (act === "s-sg-room") {
    const cur = S.auto_raeume || [], a = t.dataset.area;
    S.auto_raeume = cur.includes(a) ? cur.filter((x) => x !== a) : [...cur, a];
  } else if (act === "s-sg-immer") {
    const cur = S.immer || [], a = t.dataset.area;
    S.immer = cur.includes(a) ? cur.filter((x) => x !== a) : [...cur, a];
  } else if (act === "s-sg-nbadd") {
    const a = (p.shadowRoot.querySelector('[data-sg-nb="a"]') || {}).value, b = (p.shadowRoot.querySelector('[data-sg-nb="b"]') || {}).value;
    if (!a || !b || a === b) { p._toast("Zwei verschiedene Räume wählen"); return true; }
    const nb = { ...(S.nachbarn || {}) };
    if ((nb[a] || []).includes(b) || (nb[b] || []).includes(a)) { p._toast("Schon eingetragen"); return true; }
    nb[a] = [...(nb[a] || []), b];
    S.nachbarn = nb;
  } else if (act === "s-sg-nbdel") {
    const nb = { ...(S.nachbarn || {}) }, a = t.dataset.a, b = t.dataset.b;
    nb[a] = (nb[a] || []).filter((x) => x !== b);
    if (!nb[a].length) delete nb[a];
    S.nachbarn = nb;
  } else return false;
  p._rerenderSettings();
  return true;
}

export { devOf as sgDev, snap as sgSnap, canAreas as sgCanAreas, sgAction, sgAreas, sgCardHTML, sgEnts, sgHours, sgRoomChip, sgSaverHTML, sgSettingsHTML, sgStatus, sgTasks, sgWatch, updateSauger };
