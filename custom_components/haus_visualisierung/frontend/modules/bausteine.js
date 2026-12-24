/* Haus Visualisierung – HTML-Bausteine: Kacheln, Zeilen, Raumkarten. */

import { dc, dom, entName, esc, icon, isOn, weit } from "./grundlagen.js";
import { CONTACT_DC, GROUP_META, PRESENCE_DC, SAFETY_DC } from "./modell.js";
import { climRowsHTML, sparkHTML } from "./klima.js";
import { airSlotHTML, hintSlotHTML } from "./luft.js";
import { defCss, useCss } from "./stile.js";

/* ------------------------------------------------------------------------ */
/*  HTML-Bausteine                                                           */
/* ------------------------------------------------------------------------ */
function roomTileHTML(a, nav = true, opts = {}) {
  const pic = a.picture ? `<div class="pic" style="background-image:url('${esc(a.picture)}')"></div>` : "";
  return `<div class="room${a.picture ? " has-pic" : ""}" data-u="room" data-area="${esc(a.id)}" tabindex="0" role="button" data-act="nav" data-to="raum/${esc(a.id)}"${nav ? "" : ' data-ext="1"'}>
    ${pic}
    <div class="room-head">${icon(a.icon, "ri")}<span class="rname">${esc(a.name)}</span>
      <span class="room-alerts">
        <span class="al al-win" hidden title="Offen">${icon("mdi:window-open-variant")}<b></b></span>
        <span class="al al-heat" hidden title="Heizt">${icon("mdi:fire")}</span>
        <span class="al al-pres" hidden title="Präsenz"><i class="pulse"></i></span>
      </span></div>
    <div class="room-clim"><span class="rt"></span><span class="rh"></span>${opts.dp ? airSlotHTML(a) : ""}${opts.dp && a.humId && a.tempId ? '<small class="rdp"></small>' : ""}</div>
    ${opts.dp ? hintSlotHTML() : ""}
    ${opts.spark ? sparkHTML(a, opts.kind) : ""}
    ${opts.clim ? climRowsHTML(a, opts.clim) : ""}
    ${opts.act ? '<div class="ract"></div>' : ""}
    <div class="room-foot">
      ${a.lights.length ? `<button class="mini ml" data-act="area-lights" data-area="${esc(a.id)}" aria-label="Licht im Raum schalten" title="Licht schalten">${icon("mdi:lightbulb-group")}<span></span></button>` : ""}
      ${a.covers.length ? `<span class="mini mc">${icon("mdi:window-shutter")}<span></span></span>` : ""}
    </div>
  </div>`;
}

function tileHTML(h, eid, area, opts = {}) {
  const st = h.states[eid];
  const d = dom(eid), c = dc(st);
  const name = esc(opts.name || entName(h, eid, area));
  const sub = opts.sub ? `<span class="tsub">${esc(opts.sub)}</span>` : "";
  const base = (cls, inner, act = "more") =>
    `<div class="tile ${cls}" data-u="tile" data-eid="${esc(eid)}" tabindex="0" role="button" data-act="${act}" data-long="1">${inner}</div>`;
  const head = (extra = "") => `<div class="trow"><span class="tic">${icon("mdi:circle-medium")}</span>${extra}</div>`;

  switch (d) {
    case "light": {
      const dim = st && (st.attributes.supported_color_modes || []).some((m) => m !== "onoff");
      return base("light", `<span class="fill"></span>${head()}<span class="tname">${name}</span>${sub}<span class="tstate"></span>
        ${dim ? `<input class="slider" type="range" min="1" max="100" step="1" data-act="noop" data-bri="${esc(eid)}" aria-label="Helligkeit">` : ""}`, "toggle");
    }
    case "switch": case "input_boolean": case "fan": case "siren":
      return base("switch", `${head()}<span class="tname">${name}</span>${sub}<span class="tstate"></span>`, "toggle");
    case "cover":
      return base("cover", `<span class="fill cfill"></span>${head()}<span class="tname">${name}</span>${sub}<span class="tstate"></span>
        <div class="ctrls">
          <button class="btn" data-act="cover" data-svc="open_cover" data-eid="${esc(eid)}" aria-label="Öffnen" title="Öffnen">${icon("mdi:arrow-up")}</button>
          <button class="btn" data-act="cover" data-svc="stop_cover" data-eid="${esc(eid)}" aria-label="Stopp" title="Stopp">${icon("mdi:stop")}</button>
          <button class="btn" data-act="cover" data-svc="close_cover" data-eid="${esc(eid)}" aria-label="Schließen" title="Schließen">${icon("mdi:arrow-down")}</button>
        </div>`);
    case "climate": case "water_heater":
      return base("climate wide", `${head(`<span class="tbig tval"></span>`)}<span class="tname">${name}</span>${sub}
        <div class="crow"><span class="tstate"></span><span class="sp"></span>
          <button class="btn sm" data-act="clim" data-step="-1" data-eid="${esc(eid)}" aria-label="Kälter" title="Kälter">${icon("mdi:minus")}</button>
          <span class="ttarget"></span>
          <button class="btn sm" data-act="clim" data-step="1" data-eid="${esc(eid)}" aria-label="Wärmer" title="Wärmer">${icon("mdi:plus")}</button></div>`);
    case "media_player":
      // Cover im Symbolfeld, Zurück und Lautstärke (musik.room; aktualisierer.js blendet aus, was der Player nicht kann)
      return base("media wide", `<div class="trow"><span class="tic">${icon("mdi:circle-medium")}<img class="mcov" alt="" hidden></span><span class="sp"></span>
          <button class="btn sm" data-act="media" data-svc="media_previous_track" data-ms="prev" data-eid="${esc(eid)}" title="Vorheriger Titel" aria-label="Vorheriger Titel" hidden>${icon("mdi:skip-previous")}</button>
          <button class="btn sm" data-act="media" data-svc="media_play_pause" data-ms="play" data-eid="${esc(eid)}" title="Wiedergabe oder Pause" aria-label="Wiedergabe oder Pause">${icon("mdi:play-pause")}</button>
          <button class="btn sm" data-act="media" data-svc="media_next_track" data-ms="next" data-eid="${esc(eid)}" title="Nächster Titel" aria-label="Nächster Titel">${icon("mdi:skip-next")}</button></div>
        <span class="tname">${name}</span>${sub}<span class="tmeta"></span><span class="tstate"></span>
        <div class="mvol" hidden>${icon("mdi:volume-high")}<button class="btn sm" data-act="vol" data-d="-1" data-vol="${esc(eid)}" title="Leiser" aria-label="Lautstärke leiser">${icon("mdi:minus")}</button><span class="mvv"></span><button class="btn sm" data-act="vol" data-d="1" data-vol="${esc(eid)}" title="Lauter" aria-label="Lautstärke lauter">${icon("mdi:plus")}</button></div>`);
    case "lock":
      return base("lock", `${head()}<span class="tname">${name}</span>${sub}<span class="tstate"></span>
        <button class="btn lockbtn" data-act="lock" data-eid="${esc(eid)}"></button>`);
    case "camera":
      return base("camera wide", `<div class="cam"><img data-cam="${esc(eid)}" alt="" loading="lazy"><span class="camname">${icon("mdi:cctv")} ${name}</span></div>`);
    case "scene": case "script": case "button": case "input_button":
      return base("scene", `${head()}<span class="tname">${name}</span>${sub}<span class="tstate"></span>`, "run");
    case "sensor":
      if (c === "battery") return base("sensor batt", `${head(`<span class="tbig tval"></span>${opts.btn || ""}`)}<span class="tname">${name}</span>${sub}<span class="bar"><i></i></span>`);
      return base("sensor", `${head(`<span class="tbig tval"></span>`)}<span class="tname">${name}</span>${sub}`);
    case "binary_sensor": {
      const k = CONTACT_DC.has(c) ? "contact" : PRESENCE_DC.has(c) ? "presence" : SAFETY_DC.has(c) ? "safety" : c === "battery" ? "safety" : "bin";
      return base(`bin ${k}`, `${head(c === "battery" && opts.btn ? `<span class="sp"></span>${opts.btn}` : "")}<span class="tname">${name}</span>${sub}<span class="tstate"></span>`);
    }
    default:
      return base("other", `${head()}<span class="tname">${name}</span>${sub}<span class="tstate"></span>`);
  }
}

/* ---------- Kompakt: Zeilen statt Kacheln ---------- */
const CTRL_DOMAINS = new Set(["light", "switch", "input_boolean", "fan", "siren", "cover", "climate", "water_heater", "media_player",
  "lock", "camera", "scene", "script", "button", "input_button", "select", "input_select", "number", "input_number",
  "vacuum", "lawn_mower", "valve", "alarm_control_panel"]);

function rowHTML(h, eid, area, opts = {}) {
  const st = h.states[eid];
  const d = dom(eid), c = dc(st);
  const name = esc(opts.name || entName(h, eid, area));
  const sub = opts.sub ? `<span class="tsub">${esc(opts.sub)}</span>` : "";
  const ic = `<span class="tic">${icon("mdi:circle-medium")}</span>`;
  const nm = `<span class="tn"><span class="tname">${name}</span>${sub}</span>`;
  const e = esc(eid);
  const row = (cls, inner, act = "more", extra = "") =>
    `<div class="tile row ${cls}" data-u="tile" data-eid="${e}" tabindex="0" role="button" data-act="${act}" data-long="1"${extra}>${inner}</div>`;
  const b = (act, attrs, ic2, title) => `<button class="btn" data-act="${act}" ${attrs} data-eid="${e}" aria-label="${title}" title="${title}">${icon(ic2)}</button>`;
  switch (d) {
    case "light": {
      const dim = st && (st.attributes.supported_color_modes || []).some((m) => m !== "onoff");
      return row("light", `<span class="fill"></span>${ic}${nm}<span class="tstate"></span>`, "toggle", dim ? ' data-dim="1"' : "");
    }
    case "switch": case "input_boolean": case "fan": case "siren":
      return row("switch", `${ic}${nm}<span class="tstate"></span><span class="pill"></span>`, "toggle");
    case "cover":
      return row("cover", `<span class="fill cfill"></span>${ic}<span class="tn"><span class="tname">${name}</span>${sub}<span class="tstate"></span></span><span class="rbtns">
        ${b("cover", 'data-svc="open_cover"', "mdi:arrow-up", "Öffnen")}${b("cover", 'data-svc="stop_cover"', "mdi:stop", "Stopp")}${b("cover", 'data-svc="close_cover"', "mdi:arrow-down", "Schließen")}</span>`);
    case "climate": case "water_heater":
      return row("climate", `${ic}${nm}<span class="tval"></span><span class="rbtns">${b("clim", 'data-step="-1"', "mdi:minus", "Kälter")}<span class="ttarget"></span>${b("clim", 'data-step="1"', "mdi:plus", "Wärmer")}</span>`);
    case "media_player":
      return row("media", `<span class="tic">${icon("mdi:circle-medium")}<img class="mcov" alt="" hidden></span><span class="tn"><span class="tname">${name}</span><span class="tmeta"></span></span><span class="tstate"></span><span class="rbtns">
        ${b("media", 'data-svc="media_previous_track" data-ms="prev" hidden', "mdi:skip-previous", "Zurück")}${b("media", 'data-svc="media_play_pause" data-ms="play"', "mdi:play-pause", "Play/Pause")}${b("media", 'data-svc="media_next_track" data-ms="next"', "mdi:skip-next", "Weiter")}</span>`);
    case "lock":
      return row("lock", `${ic}${nm}<span class="tstate"></span><button class="btn lockbtn" data-act="lock" data-eid="${e}"></button>`);
    case "camera":
      return tileHTML(h, eid, area, opts);
    case "sensor":
      if (c === "battery") return row("sensor batt", `${ic}${nm}<span class="bar"><i></i></span><span class="tval"></span>${opts.btn ? `<span class="rbtns">${opts.btn}</span>` : ""}`);
      return row("sensor", `${ic}${nm}<span class="tval"></span>`);
    case "scene": case "script": case "button": case "input_button":
      return row("scene", `${ic}${nm}<span class="tstate"></span>`, "run");
    case "binary_sensor": {
      const k = CONTACT_DC.has(c) ? "contact" : PRESENCE_DC.has(c) ? "presence" : "safety";
      return row(`bin ${k}`, `${ic}${nm}<span class="tstate"></span>${c === "battery" && opts.btn ? `<span class="rbtns">${opts.btn}</span>` : ""}`);
    }
    default:
      return row("other", `${ic}${nm}<span class="tstate"></span>`);
  }
}

function vchipHTML(h, eid, area) {
  return `<button class="vchip" data-u="tile" data-eid="${esc(eid)}" data-act="more" data-long="1"><span class="tic">${icon("mdi:circle-medium")}</span><span class="tname">${esc(entName(h, eid, area))}</span><b class="tval"></b><span class="tstate"></span></button>`;
}

function roomChipHTML(a) {
  return `<div class="rchip" data-u="room" data-area="${esc(a.id)}" tabindex="0" role="button" data-act="nav" data-to="raum/${esc(a.id)}">${icon(a.icon, "ri")}<span class="rname">${esc(a.name)}</span><span class="rt"></span>
    <span class="room-alerts"><span class="al al-win" hidden>${icon("mdi:window-open-variant")}<b></b></span><span class="al al-heat" hidden>${icon("mdi:fire")}</span><span class="al al-pres" hidden><i class="pulse"></i></span></span>
    ${a.lights.length ? `<button class="mini ml" data-act="area-lights" data-area="${esc(a.id)}" aria-label="Licht im Raum schalten" title="Licht schalten">${icon("mdi:lightbulb-outline")}<span></span></button>` : ""}</div>`;
}
function roomRowHTML(a) {
  return `<div class="rrow" data-u="room" data-area="${esc(a.id)}" tabindex="0" role="button" data-act="nav" data-to="raum/${esc(a.id)}"><span class="tdot"></span>${icon(a.icon, "ri")}<span class="rname">${esc(a.name)}</span>
    <span class="room-alerts"><span class="al al-win" hidden>${icon("mdi:window-open-variant")}<b></b></span><span class="al al-heat" hidden>${icon("mdi:fire")}</span><span class="al al-pres" hidden><i class="pulse"></i></span></span>
    <span class="sp"></span><span class="rt"></span>
    ${a.covers.length ? `<span class="mini mc">${icon("mdi:window-shutter")}<span></span></span>` : ""}
    ${a.lights.length ? `<button class="mini ml" data-act="area-lights" data-area="${esc(a.id)}" aria-label="Licht im Raum schalten" title="Licht schalten">${icon("mdi:lightbulb-outline")}<span></span></button>` : '<span class="mlph"></span>'}</div>`;
}
function roomActive(h, a) {
  return a.lights.some((e) => isOn(h.states[e])) || a.contacts.some((e) => isOn(h.states[e])) || a.presence.some((e) => isOn(h.states[e]))
    || a.climates.some((e) => h.states[e] && h.states[e].attributes.hvac_action === "heating") || a.media.some((e) => h.states[e] && h.states[e].state === "playing");
}
/** Lange Liste: ab 1200 px über die ganze Breite, Einträge je nach Platz 2- oder 3-spaltig (CSS `.lang` in stile.js) */
const LANG_AB = 8;
const langCls = (items) => (items.length >= LANG_AB ? " lang" : "");
const isBigRoom = (a) => !!(a.tempId || a.climates.length || a.covers.length || a.lights.length >= 3);

function rowsSectionHTML(h, a, kind, eids, title, ic, opts = {}) {
  const meta = GROUP_META[kind] || {};
  const t = title || meta.t || kind;
  const i = ic || meta.i || "mdi:dots-horizontal";
  const counted = kind === "light" || kind === "cover";
  const list = esc(eids.join(","));
  let actions = "";
  if (kind === "light") actions = `<button class="gbtn" data-act="list-lights" data-eids="${list}">${icon("mdi:lightbulb-group")}<span></span></button>`;
  if (kind === "cover") actions = `<button class="gbtn" data-act="list-covers" data-svc="open_cover" data-eids="${list}" title="Alle öffnen" aria-label="Alle öffnen">${icon("mdi:arrow-up")}</button><button class="gbtn" data-act="list-covers" data-svc="close_cover" data-eids="${list}" title="Alle schließen" aria-label="Alle schließen">${icon("mdi:arrow-down")}</button>`;
  const cnt = counted ? ` data-u="gcount" data-kind="${kind}" data-eids="${list}"` : "";
  // auf großen Monitoren immer offen, ohne Aufklapp-Knopf
  const zu = opts.collapsed && !weit();
  const head = `${icon(i)}<span class="st">${esc(t)}</span><span class="gc">${opts.collapsed ? eids.length : ""}</span><span class="sp"></span>${actions}${zu ? icon("mdi:chevron-down", "chev") : ""}`;
  const rows = `<div class="rows">${eids.map((e) => rowHTML(h, e, a)).join("")}</div>`;
  if (zu) return `<details class="section glass"><summary class="shead">${head}</summary>${rows}</details>`;
  return `<div class="section glass"><div class="shead"${cnt}>${head}</div>${rows}</div>`;
}

/** Seite zweispaltig für große Monitore (CSS `.p2`, Klasse `w2` am Rahmen): Teile `{ html, r, x }` – r = rechte Spalte,
 *  x = über beide Zeilen; leere Teile fallen weg. Darunter stehen die Teile in dieser Reihenfolge untereinander. */
function p2HTML(teile, cls = "") {
  const t = teile.filter((x) => x.html && x.html.trim());
  if (!t.some((x) => x.r) || t.every((x) => x.r)) return t.map((x) => x.html).join("");
  return `<div class="p2${cls ? ` ${cls}` : ""}">${t.map((x) => `<div class="${x.r ? "p2r" : "p2l"}${x.x ? " p2x" : ""}">${x.html}</div>`).join("")}</div>`;
}

const PT_STIL = defCss("reiter", `
.ptabs{display:flex;gap:4px;padding:4px;margin:0 0 12px;border-radius:14px;background:var(--hv-surface);border:1px solid var(--hv-line)}
.ptab{flex:1 1 auto;min-width:0;display:flex;align-items:center;justify-content:center;gap:6px;min-height:38px;padding:0 8px;border-radius:10px;color:var(--hv-dim);font-size:13px;white-space:nowrap}
.ptab ha-icon{--mdc-icon-size:17px}
.ptab.on{background:rgba(124,196,255,.18);color:var(--hv-text)}
`);
/** Lange Seite am Handy in Reiter teilen: `teile` = [{ k, t, i, html }], leere fallen weg. Gebaut wird nur der gewählte
 *  Reiter (gemerkt in ctx._ptab je Seite); ohne Handy-Breite oder bei nur einem Teil kommt null zurück (Seite wie gewohnt). */
function ptabsHTML(ctx, view, teile) {
  if (!ctx._isNarrow) return null;
  const t = teile.filter((x) => x.html && x.html.trim());
  if (t.length < 2) return null;
  useCss(PT_STIL);
  const cur = t.find((x) => x.k === (ctx._ptab || {})[view]) || t[0];
  return `<div class="ptabs" role="group" aria-label="Teile der Seite">${t.map((x) => `<button class="ptab${x === cur ? " on" : ""}" data-act="ptab" data-view="${view}" data-k="${x.k}" aria-pressed="${x === cur}">${icon(x.i)}<span>${x.t}</span></button>`).join("")}</div>${cur.html}`;
}

/** Etagen (je fhead + Inhalt) für große Monitore nebeneinander (CSS `.etagen.multi`); eine Etage bleibt wie bisher */
function etagenHTML(list) {
  return list.length > 1 ? `<div class="etagen multi">${list.map((x) => `<div class="etage">${x}</div>`).join("")}</div>` : list.join("");
}
/** Hülle nur, wenn Inhalt da ist */
const wrapIf = (cls, html) => (html && html.trim() ? `<div class="${cls}">${html}</div>` : "");

export { CTRL_DOMAINS, etagenHTML, isBigRoom, langCls, p2HTML, ptabsHTML, roomActive, roomChipHTML, roomRowHTML, roomTileHTML, rowHTML, rowsSectionHTML, tileHTML, vchipHTML, wrapIf };
