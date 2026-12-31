/* Haus Visualisierung – Verkehr: Fahrzeit von zuhause zu festen Zielen (z. B. Arbeit) über Waze.
 * Gefragt wird im Backend (verkehr.py), hier nur Anzeige aus dem Schnappschuss des Alarmmanagers: Karte „Verkehr“
 * auf der Übersicht, Zeile im Bildschirmschoner, die Waze-Live-Karte (offizielles Einbetten, embed.waze.com) als
 * Fenster und der Abschnitt in den Einstellungen. Mit eigenem Google-Schlüssel zeigt ein Tipp auf ein Ziel die Route
 * eingebettet, ein Tipp auf eine Person unter „Unterwegs“ die Route von ihrem Standort nach Hause (Maps Embed API,
 * Modus „directions“; Google rechnet die Route selbst). Waze-Fahrzeiten stehen nie auf
 * einer fremden Karte. */

import { DOMAIN } from "./version.js";
import { entName, esc, icon, NF0, NF1, setHidden, setHtml, setText } from "./grundlagen.js";
import { ALARMS } from "./warnungen.js";
import { defCss, useCss } from "./stile.js";

const STIL = defCss("verkehr", `
.vkov{padding:10px 12px 12px;margin-bottom:12px;display:flex;flex-direction:column;gap:6px}
.vkov.side{margin-bottom:0;border-radius:16px}
.vkov[hidden],.vkmap [hidden]{display:none}
.vkhd{display:flex;align-items:center;gap:8px;min-height:26px}
.vkhd>ha-icon{--mdc-icon-size:20px;color:var(--hv-dim)}
.vkhd b{font-size:15px;font-weight:600}
.vkhd small{font-size:12.5px;color:var(--hv-dim)}
.vkhd .sp{flex:1}
.vkhd .iconbtn{width:32px;height:32px}
.vkrow{display:flex;align-items:center;gap:10px;padding:6px 8px;border-radius:10px;background:var(--hv-surface-2);cursor:pointer}
.vkrow .vkn{flex:1;min-width:0}
.vkrow .vkn b{display:block;font-weight:600;font-size:14px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.vkrow .vkn small{display:block;font-size:12px;color:var(--hv-dim);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.vkrow .vkt{text-align:right;font-variant-numeric:tabular-nums}
.vkrow .vkt b{font-size:18px;font-weight:700}
.vkrow .vkt small{display:block;font-size:12px;color:var(--hv-dim)}
.vkrow i{width:8px;height:8px;border-radius:50%;flex:none;background:var(--hv-ok)}
.vkrow.zaeh i{background:var(--hv-warm)}.vkrow.zaeh .vkt small{color:var(--hv-warm)}
.vkrow.stau i{background:var(--hv-alert)}.vkrow.stau .vkt small{color:var(--hv-alert)}
.vkrow.leer i{background:var(--hv-faint)}
.vkhint{font-size:12.5px;color:var(--hv-dim)}
.mbg.vkbg{padding:16px}
.vkmap{width:min(1100px,96vw);height:min(760px,88vh);padding:10px;display:flex;flex-direction:column;gap:8px}
.vkmap .vkhd{padding:0 4px}
.vkmap iframe{flex:1;width:100%;border:0;border-radius:12px;background:#e8e8e8}
.saver .svvk{white-space:nowrap}
.saver .svvk.zaeh b{color:var(--hv-warm)}.saver .svvk.stau b{color:var(--hv-alert)}
.vkziel{display:flex;gap:8px;align-items:center;margin:6px 0}
.vkziel .inp{flex:1;min-width:0}
`);

const LVL_TXT = { ok: "frei", zaeh: "zäh", stau: "Stau" };
const cfgOf = (L) => (L && L.verkehr) || {};
/** Schnappschuss des Backends: { fenster, waze, ziele: [{ name, ziel, min, usual, km, route, at, lvl }] } */
const snap = () => (ALARMS && ALARMS.verkehr) || {};
const plus = (z) => (z.usual && z.min - z.usual >= 1 ? `+${NF0.format(z.min - z.usual)} min` : "");
const clock = (ts) => new Date(ts * 1000).toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });

/** Karte „Verkehr“ auf der Übersicht (Werte setzt updateVerkehr). */
function vkCardHTML(h, L, variant = "") {
  const c = cfgOf(L);
  if (!c.enabled || c.card === false || !(c.ziele || []).length) return "";
  useCss(STIL);
  return `<div class="glass vkov${variant ? ` ${variant}` : ""}" data-u="verkehr">
    <div class="vkhd">${icon("mdi:car-clock")}<b>Verkehr</b><span class="sp"></span><small class="vkat"></small>
      <button class="iconbtn" data-act="vk-refresh" aria-label="Aktualisieren" title="Jetzt bei Waze abfragen">${icon("mdi:refresh")}</button>
      <button class="iconbtn" data-act="vk-map" aria-label="Live-Karte" title="Waze-Live-Karte öffnen">${icon("mdi:map-outline")}</button></div>
    <div class="vkbody"></div></div>`;
}

function updateVerkehr(el) {
  const S = snap(), list = S.ziele || [];
  setHidden(el, !list.length && S.waze !== false);
  const last = Math.max(0, ...list.map((z) => z.at || 0));
  setText(el, ".vkat", last ? `Stand ${clock(last)}` : "");
  const rows = list.map((z) => {
    const has = z.min != null, lvl = has ? z.lvl || "ok" : "leer";
    const sub = [z.route ? `über ${z.route}` : "", z.km ? `${NF1.format(z.km)} km` : ""].filter(Boolean).join(" · ");
    const note = has ? plus(z) || (z.usual ? "wie üblich" : "") : "";
    return `<div class="vkrow ${lvl}" data-act="vk-route" data-ziel="${esc(z.ziel)}" data-name="${esc(z.name)}" role="button" tabindex="0" title="${esc(has ? `${z.name}: ${z.min} min, ${LVL_TXT[lvl] || ""}${z.usual ? `, üblich ${z.usual} min` : ""}` : z.name)}">
      <i></i><span class="vkn"><b>${esc(z.name)}</b>${sub ? `<small>${esc(sub)}</small>` : ""}</span>
      <span class="vkt"><b>${has ? `${NF0.format(z.min)} min` : "–"}</b>${note ? `<small>${esc(note)}</small>` : ""}</span></div>`;
  }).join("");
  const hint = S.waze === false ? '<div class="vkhint">Waze-Integration nicht eingerichtet: in Home Assistant „Waze Travel Time“ hinzufügen.</div>'
    : list.length && !last ? `<div class="vkhint">Noch keine Fahrzeiten${S.fenster ? "" : " – abgefragt wird im eingestellten Zeitfenster"}.</div>` : "";
  setHtml(el.querySelector(".vkbody"), rows + hint);
}

/** Zeile im Bildschirmschoner (nur im Zeitfenster): „🚗 Arbeit 25 min (+8)“. */
function vkSaverHTML(L) {
  const c = cfgOf(L), S = snap();
  if (!c.enabled || c.saver === false || !S.fenster) return "";
  const parts = (S.ziele || []).filter((z) => z.min != null)
    .map((z) => `<span class="svvk ${z.lvl || "ok"}">${esc(z.name)} <b>${NF0.format(z.min)} min</b>${plus(z) ? ` (${esc(plus(z))})` : ""}</span>`);
  if (!parts.length) return "";
  useCss(STIL);
  return `<span>${icon("mdi:car-clock")}${parts.join(" · ")}</span>`;
}

/* ---------- Live-Karte von Waze ---------- */
/** Mittelpunkt: Zuhause (zone.home), sonst der Standort aus der HA-Konfiguration. */
function homeOf(h) {
  const z = h.states["zone.home"], a = (z && z.attributes) || {};
  const lat = Number(a.latitude ?? (h.config && h.config.latitude)), lon = Number(a.longitude ?? (h.config && h.config.longitude));
  return Number.isFinite(lat) && Number.isFinite(lon) ? { lat, lon } : null;
}
function mapUrl(h, L) {
  const p = homeOf(h), zoom = Math.min(17, Math.max(3, Number(cfgOf(L).zoom) || 12));
  return p ? `https://embed.waze.com/de/iframe?zoom=${zoom}&lat=${p.lat.toFixed(4)}&lon=${p.lon.toFixed(4)}&pin=1` : "";
}
const koord = (o) => `${o.lat.toFixed(5)},${o.lon.toFixed(5)}`;
/** Standort einer Entität (Zone, Person) oder null */
function ortOf(h, eid) {
  const a = (h.states[eid] || {}).attributes || {}, lat = Number(a.latitude), lon = Number(a.longitude);
  return a.latitude != null && a.longitude != null && Number.isFinite(lat) && Number.isFinite(lon) ? { lat, lon } : null;
}
const embedUrl = (key, origin, destination) => `https://www.google.com/maps/embed/v1/directions?${new URLSearchParams({ key, origin, destination, mode: "driving", language: "de", region: "de" })}`;
/** Route von zuhause zum Ziel als eingebettete Google-Karte (nur mit Schlüssel); Zone → Koordinaten, sonst Adresse. */
function routeUrl(h, L, ziel) {
  const key = String(cfgOf(L).gkey || ""), p = homeOf(h);
  if (!key || !p || !ziel) return "";
  const o = ortOf(h, ziel), dest = o ? koord(o) : ziel;
  if (/^[a-z_]+\.[a-z0-9_]+$/.test(dest)) return "";  // Entität ohne Standort
  return embedUrl(key, koord(p), dest);
}
/** Route vom Standort einer Person nach Hause; leer ohne Schlüssel oder Standort. */
function heimUrl(h, L, eid) {
  const key = String(cfgOf(L).gkey || ""), p = homeOf(h), o = ortOf(h, eid);
  return key && p && o ? embedUrl(key, koord(o), koord(p)) : "";
}
function openMap(p, route) {
  closeMap(p);
  const url = route ? route.url : mapUrl(p._hass, p._layout);
  if (!url) { p._toast("Kein Standort für Zuhause eingestellt"); return; }
  useCss(STIL);
  const m = document.createElement("div");
  m.className = "mbg vkbg";
  const title = route ? route.title : "Verkehr live";
  m.innerHTML = `<div class="modal glass vkmap" role="dialog" aria-modal="true" aria-label="${esc(route ? title : "Verkehr – Waze-Live-Karte")}">
    <div class="vkhd">${icon(route ? "mdi:directions" : "mdi:map-outline")}<b>${esc(title)}</b><small>${route ? "Google Maps" : "Waze"}</small><span class="sp"></span>
      ${route ? `<button class="pbtn sm" data-act="vk-map" title="Waze-Live-Karte mit Staus und Meldungen">${icon("mdi:map-outline")}Verkehr live</button>` : ""}
      <button class="iconbtn" data-act="vk-close" aria-label="Schließen" title="Schließen">${icon("mdi:close")}</button></div>
    <iframe src="${esc(url)}" title="${esc(route ? title : "Waze-Live-Karte")}" allowfullscreen referrerpolicy="${route ? "no-referrer-when-downgrade" : "no-referrer"}"></iframe></div>`;
  m.addEventListener("click", (ev) => { if (ev.target === m) closeMap(p); });
  p._vkKey = (ev) => { if (ev.key === "Escape") closeMap(p); };
  window.addEventListener("keydown", p._vkKey);
  (p.shadowRoot.querySelector(".app") || p.shadowRoot).appendChild(m);
}
function closeMap(p) {
  const m = p.shadowRoot && p.shadowRoot.querySelector(".vkbg");
  if (m) m.remove();  // Rahmen weg = Speicher frei (wichtig am Wandpanel)
  if (p._vkKey) { window.removeEventListener("keydown", p._vkKey); p._vkKey = null; }
}

/* ---------- Einstellungen (Bereich Alltag) ---------- */
function vkSettingsHTML(p, D) {
  useCss(STIL);
  const V = D.verkehr, h = p._hass, ids = Object.keys(h.states);
  const tg = (path, on) => `<label class="tgl"><input type="checkbox" data-set="${path}" data-bool="1" ${on ? "checked" : ""}><span></span></label>`;
  const wazeOk = !!(h.services && h.services.waze_travel_time && h.services.waze_travel_time.get_travel_times);
  const ziele = (V.ziele || []).map((z, i) => `<div class="vkziel">${icon(z.ziel.startsWith("zone.") ? "mdi:map-marker-radius" : "mdi:map-marker")}
      <input class="inp" data-set="verkehr.ziele.${i}.name" value="${esc(z.name || "")}" placeholder="${esc(h.states[z.ziel] ? entName(h, z.ziel) : z.ziel)}" aria-label="Name">
      <small class="st">${esc(z.ziel)}</small>
      <button class="iconbtn" data-act="s-vk-del" data-i="${i}" aria-label="Entfernen" title="Entfernen">${icon("mdi:close")}</button></div>`).join("");
  return `<div class="set glass" data-sec="verkehr"><h2>${icon("mdi:car-clock")}Verkehr</h2>
    <p class="hint">Fahrzeit von zuhause zu deinen Zielen (z. B. Arbeit) mit Live-Verkehr von Waze, verglichen mit der üblichen Fahrzeit. Die Karte „Verkehr“ steht auf der Übersicht, ein Tipp öffnet die Waze-Live-Karte rund um dein Zuhause. Im Zeitfenster zeigt auch der Bildschirmschoner die Fahrzeiten.</p>
    <div class="srow"><span class="lbl">Verkehr anzeigen${wazeOk ? "" : '<small class="st">Waze-Integration nicht eingerichtet: in Home Assistant „Waze Travel Time“ hinzufügen</small>'}</span>${tg("verkehr.enabled", V.enabled)}</div>
    <div class="fl-title">Ziele</div>
    ${ziele || '<p class="hint">Noch keine Ziele. Am einfachsten eine Zone (z. B. „Arbeit“) unter Einstellungen → Bereiche & Zonen anlegen.</p>'}
    ${(V.ziele || []).length < 4 ? `<div class="srow"><input class="inp w" list="dl-vk-ziel" placeholder="zone.arbeit oder Adresse" data-vk-input="1">
      <button class="pbtn sm" data-act="s-vk-add">${icon("mdi:plus")}Hinzufügen</button></div>` : ""}
    <div class="srow"><span class="lbl">Abfragen von – bis<small>leer = rund um die Uhr</small></span><input class="inp s" type="time" data-set="verkehr.von" value="${esc(V.von || "")}"><span class="rl">–</span><input class="inp s" type="time" data-set="verkehr.bis" value="${esc(V.bis || "")}"></div>
    <div class="srow"><span class="lbl">An diesen Tagen</span><select class="inp" data-set="verkehr.tage"><option value="werktags" ${V.tage !== "alle" ? "selected" : ""}>Montag bis Freitag</option><option value="alle" ${V.tage === "alle" ? "selected" : ""}>Jeden Tag</option></select></div>
    <div class="srow"><span class="lbl">Abfrage alle</span><input class="inp s" type="number" min="5" max="60" data-set="verkehr.every" data-num="1" value="${V.every}"><span class="rl">min</span></div>
    <div class="srow"><span class="lbl">Karte auf der Übersicht</span>${tg("verkehr.card", V.card !== false)}</div>
    <div class="srow"><span class="lbl">Im Bildschirmschoner<small>nur im Zeitfenster</small></span>${tg("verkehr.saver", V.saver !== false)}</div>
    <div class="srow"><span class="lbl">Google-Schlüssel für Routen<small>optional: Tipp auf ein Ziel zeigt die Route auf einer Google-Karte, sonst die Waze-Live-Karte; auf eine Person unter „Unterwegs“ ihre Route nach Hause</small>${V.gkey ? '<small class="st">eingetragen</small>' : ""}</span><input class="inp w" data-set="verkehr.gkey" value="${esc(V.gkey || "")}" placeholder="AIza…" autocomplete="off" spellcheck="false"></div>
    <div class="srow"><span class="lbl">Zoom der Live-Karte<small>3 = Land, 17 = Straße</small></span><input class="inp s" type="number" min="3" max="17" data-set="verkehr.zoom" data-num="1" value="${V.zoom}"></div>
    <datalist id="dl-vk-ziel">${ids.filter((e) => e.startsWith("zone.") && e !== "zone.home").map((e) => `<option value="${esc(e)}">${esc(entName(h, e))}</option>`).join("")}</datalist>
  </div>`;
}

/** Klicks: Karte (Live-Karte, Aktualisieren) und Einstellungen (Ziel hinzufügen/entfernen); true = erledigt. */
function vkAction(p, act, t) {
  if (act === "vk-map") { openMap(p); return true; }
  if (act === "vk-route") {
    // Mit Google-Schlüssel die Route, sonst die Waze-Live-Karte
    const url = routeUrl(p._hass, p._layout, t.dataset.ziel);
    openMap(p, url ? { url, title: `Route nach ${t.dataset.name || t.dataset.ziel}` } : null);
    return true;
  }
  if (act === "vk-heim") {
    // Ohne Google-Schlüssel oder Standort das Fenster der Person
    const eid = t.dataset.eid, url = heimUrl(p._hass, p._layout, eid);
    if (url) openMap(p, { url, title: `${entName(p._hass, eid)}: Route nach Hause` }); else p._more(eid);
    return true;
  }
  if (act === "vk-close") { closeMap(p); return true; }
  if (act === "vk-refresh") {
    p._hass.callWS({ type: `${DOMAIN}/verkehr_refresh` })
      .then((r) => p._toast(r && r.ok ? "Fahrzeiten werden abgefragt" : "Gerade erst abgefragt – bitte kurz warten"))
      .catch(() => p._toast("Abfrage nicht möglich"));
    return true;
  }
  const D = p._draft;
  if (!D || !act.startsWith("s-vk-")) return false;
  const V = D.verkehr;
  if (act === "s-vk-add") {
    const inp = p.shadowRoot.querySelector("[data-vk-input]"), v = inp ? inp.value.trim().replace(/\s+/g, " ") : "";
    if (!v) return true;
    if (/^[a-z_]+\.[a-z0-9_]+$/.test(v) && !p._hass.states[v]) { p._toast(`Entität ${v} nicht gefunden`); return true; }
    if ((V.ziele || []).some((z) => z.ziel === v)) { p._toast("Ziel ist schon eingetragen"); return true; }
    V.ziele = [...(V.ziele || []), { ziel: v.slice(0, 120), name: "" }].slice(0, 4);
  } else if (act === "s-vk-del") {
    V.ziele = (V.ziele || []).filter((_, i) => i !== Number(t.dataset.i));
  } else return false;
  p._rerenderSettings();
  return true;
}

export { snap as vkSnap, closeMap as vkCloseMap, mapUrl as vkMapUrl, routeUrl as vkRouteUrl, vkAction, vkCardHTML, vkSaverHTML, vkSettingsHTML, updateVerkehr };
