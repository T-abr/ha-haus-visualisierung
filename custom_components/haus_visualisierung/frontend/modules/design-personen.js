/* Haus Visualisierung – Übersicht der neuen Designs: wer ist da, und welcher Hausmodus gilt?
 * Personen und Modus stehen in der Kopfzeile (Handy: zwei Felder unter dem Hausbild). Antippen öffnet das Blatt „Wer ist da?“
 * mit dem Stand je Person und den vier Modi; geschaltet wird wie auf der Alarmseite (hm-set samt Check, Rückfrage und PIN). */

import { entName, esc, HOUSE_MODES, icon, MODE_NAME, setHtml } from "./grundlagen.js";
import { heimTrips } from "./heimkommen.js";
import { ortText } from "./standorte.js";
import { defCss, useCss } from "./stile.js";
import { ALARMS, clockOf, curMode } from "./warnungen.js";

const STIL = defCss("design-personen", `
.dpwer{display:flex;align-items:center;gap:14px;min-height:44px;padding:0 10px;flex:none}
.dpwer .person,.dpz .person{width:38px;height:38px;flex:none;font-size:16px;color:#fff;background:#4B4D63;border:0;overflow:visible;opacity:1;box-shadow:0 0 0 2px var(--dz-fest),0 0 0 4px rgba(255,255,255,.28)}
.dpwer .person.home,.dpz .person.home{background:linear-gradient(145deg,#5C7CFA,#3B4FC4);box-shadow:0 0 0 2px var(--dz-fest),0 0 0 4.5px var(--hv-ok)}
.dpwer .person img,.dpz .person img{border-radius:50%}.dpwer .person:not(.home) img,.dpz .person:not(.home) img{filter:grayscale(.85) brightness(.75)}
.dpwer .person .eta,.dpwer .person .ortq{left:50%;right:auto;bottom:-9px;transform:translateX(-50%);padding:0 6px;border-radius:9px;font-size:12px;line-height:17px;font-weight:600;white-space:nowrap;background:#fff;color:#14152A}
.dpwer .person .ortq{background:var(--hv-warm)}.dpz .person>span{display:none}
.dpwer .mehr{font-size:15px;font-weight:600;color:var(--hv-dim);margin-left:-3px}
.dzpille .dptr{width:1px;height:24px;flex:none;background:var(--hv-line)}
.dzpille .hmode ha-icon,.dpfelder .hmode ha-icon{--mdc-icon-size:22px}.dzpille .hmode .pf,.dpfelder .hmode .pf{--mdc-icon-size:18px;color:var(--hv-dim);margin-left:-2px}
/* Neben dem Modus steht die Alarmanlage nur als Symbol; Countdown und Alarm behalten ihren Text */
.dzpille.dpm .anbtn:not(.s-countdown,.s-triggered) .anl{display:none}
.dzpille.dpm{padding:0 6px;flex:none}.app .dzpille.dpm .hmode{padding:0 10px}
.app .dpfelder{display:flex;gap:10px}.app .dpfelder>.glass{flex:1 1 0;min-width:0;height:64px;padding:0 14px;border-radius:22px;display:flex;align-items:center;justify-content:flex-start;gap:12px;text-align:left}
.app .dpfelder .hmode{width:auto;font-size:16px;font-weight:600}.app .dpfelder .hmode .hml{display:block}.dpfelder .hmode div{flex:1;min-width:0}.dpfelder .hmode small{display:block;font-size:13px;font-weight:400;color:var(--hv-dim)}
.dpbg{position:fixed;inset:0;z-index:39;display:flex;align-items:flex-start;justify-content:flex-end;padding:92px 36px 16px;background:rgba(5,8,14,.28)}
.app .dpblatt.glass{width:min(376px,100%);max-height:100%;overflow:auto;box-sizing:border-box;padding:18px 20px 20px;border-radius:28px;background:var(--dz-fest)}
.dpblatt h2{display:flex;align-items:center;min-height:40px;margin:0;font-size:17px;font-weight:600}.dpblatt h2 .iconbtn{margin-left:auto}
.dpblatt .dpz{display:flex;align-items:center;gap:16px;width:100%;min-height:58px;padding:0 4px;text-align:left}.dpz b,.dpz small{display:block}.dpz b{font-size:17px;font-weight:600;line-height:1.25}.dpz small{font-size:15px;line-height:1.3;color:var(--hv-dim)}
.dpmodi{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:4px}.dpmodi button{display:flex;align-items:center;gap:11px;height:58px;padding:0 16px;border-radius:18px;font-size:16px;font-weight:500;background:var(--hv-surface-2)}
.dpmodi ha-icon{--mdc-icon-size:22px}.dpmodi .an{background:var(--dz-an);color:var(--dz-an-text)}.dpinfo{margin-top:12px;font-size:15px;color:var(--hv-dim)}
/* Schmale Bildschirme (iPad quer): Platz für die Warnung lassen */
@media (max-width:1180px){.app:not(.narrow) .dzkopf:has(.dpm){gap:12px 14px}.app:not(.narrow) .dzkopf:has(.dpm) .clock{font-size:60px}.app:not(.narrow) .dzkopf:has(.dpm) .dzunter{flex:none;font-size:16px}.app:not(.narrow) .dzkopf:has(.dpm) .dzunter .clock{font-size:inherit}
  .app:not(.narrow) .dzpille.dpm .pf{display:none}.app:not(.narrow) .dzpille .dpwer{gap:7px;padding:0 6px}.app:not(.narrow) .dzpille .dpwer .person{width:34px;height:34px}.app .dzpille.dpm .hmode,.app .dzpille.dpm .weather{padding:0 7px}.app:not(.narrow) .dzkopf:has(.dpm) .dzwarn{font-size:15px;padding:7px 14px 7px 12px}}
.narrow .dpbg{align-items:flex-end;justify-content:center;padding:12px 12px calc(12px + env(safe-area-inset-bottom))}
`);

const personenIds = (h) => Object.keys(h.states).filter((e) => e.startsWith("person."));
const modusAn = (p) => (p._layout.house_mode || {}).enabled !== false;

/** Bild oder Anfangsbuchstaben; Zustand und Schilder setzt die Bindung „person“ (aktualisierer.js) */
function bildHTML(h, e) {
  const a = h.states[e].attributes, pic = a.entity_picture;
  const kurz = (a.friendly_name || e.slice(7)).split(/\s+/).map((w) => w[0]).join("").slice(0, 2).toUpperCase();
  return `<span class="person${h.states[e].state === "home" ? " home" : ""}" data-u="person" data-eid="${esc(e)}">${pic ? `<img src="${esc(pic)}" alt="">` : esc(kurz)}</span>`;
}
/** Personen als ein Knopf, höchstens max Bilder, dahinter „+2“ */
function werHTML(p, max, cls = "") {
  const h = p._hass, l = personenIds(h);
  if (!l.length) return "";
  const n = l.length > max ? max - 1 : max;
  return `<button class="dpwer ${cls}" data-u="dpwer" data-act="dp-open" aria-haspopup="dialog">${l.slice(0, n).map((e) => bildHTML(h, e)).join("")}${l.length > n ? `<span class="mehr">+${l.length - n}</span>` : ""}</button>`;
}
const pfeil = () => icon("mdi:chevron-down").replace("<ha-icon", '<ha-icon class="pf"');
const modusHTML = (p, feld = false) => (modusAn(p) ? `<button class="hmode${feld ? " glass" : ""}" data-u="hmode" data-act="dp-open" aria-haspopup="dialog">${icon("mdi:home-account")}${feld ? '<div><span class="hml"></span><small>Hausmodus</small></div>' : '<span class="hml"></span>'}${pfeil()}</button>` : "");

/** Pille der Kopfzeile: Personen, Hausmodus und rest (Wetter, Alarmanlage); leer, wenn es nichts davon gibt */
function pilleHTML(p, rest = "") {
  useCss(STIL);
  const teile = [werHTML(p, 4), modusHTML(p), rest].filter(Boolean);
  return teile.length ? `<div class="dzpille${modusAn(p) ? " dpm" : ""}">${teile.join('<span class="dptr"></span>')}</div>` : "";
}
/** Handy: zwei Felder nebeneinander */
function felderHTML(p) {
  useCss(STIL);
  const html = werHTML(p, 3, "glass") + modusHTML(p, true);
  return html ? `<div class="dpfelder">${html}</div>` : "";
}

/* ---------- Blatt ---------- */
/** „seit 17:20“, an einem anderen Tag mit Wochentag, nach einer Woche mit Datum */
function seit(ts) {
  if (!Number.isFinite(ts)) return "";
  const d = new Date(ts * 1000), tag = d.toDateString() === new Date().toDateString() ? "" : Date.now() / 1000 - ts < 6 * 86400 ? `${d.toLocaleDateString("de-DE", { weekday: "short" })} ` : `${d.toLocaleDateString("de-DE", { day: "numeric", month: "numeric" })} `;
  return ` seit ${tag}${clockOf(ts)}`;
}
function standText(h, e) {
  const st = h.states[e], heim = heimTrips().find((t) => t.eid === e);
  if (heim) return `in etwa ${heim.min} min zuhause`;
  if (["unknown", "unavailable"].includes(st.state)) return "Standort unbekannt";
  const alt = ((ALARMS && ALARMS.standort) || {})[e];
  return `${st.state === "home" ? "zuhause" : st.state === "not_home" ? "unterwegs" : esc(st.state)}${seit(Date.parse(st.last_changed) / 1000)}${alt && (alt.stale || alt.unknown) ? `<br>${esc(ortText(e))}` : ""}`;
}
function blattHTML(p) {
  const h = p._hass, l = personenIds(h), H = p._layout.house_mode || {}, M = (ALARMS && ALARMS.mode) || {}, m = curMode();
  const scharf = (k) => H.alarmo_sync && ["arm_home", "arm_night", "arm_away", "arm_vacation"].includes((H.arm || {})[k]);
  const zu = `<button class="iconbtn" data-act="dp-close" aria-label="Schließen">${icon("mdi:close")}</button>`;
  return (l.length ? `<h2>Wer ist da?${zu}</h2>${l.map((e) => `<button class="dpz" data-act="more" data-eid="${esc(e)}">${bildHTML(h, e)}<div><b>${esc(entName(h, e))}</b><small>${standText(h, e)}</small></div></button>`).join("")}` : "")
    + (modusAn(p) ? `<h2>Hausmodus${l.length ? "" : zu}</h2><div class="dpmodi" role="group" aria-label="Hausmodus">${HOUSE_MODES.map(([k, t, i]) => `<button data-act="hm-set" data-mode="${k}"${k !== m && scharf(k) ? ' data-confirm="1"' : ""} class="${k === m ? "an" : ""}" aria-pressed="${k === m}">${icon(i)}<span>${t}</span></button>`).join("")}</div>
      <div class="dpinfo">${M.away_pending ? "Alle weg, gleich „Abwesend“" : `${MODE_NAME[m]}${M.since ? seit(M.since) : ""} · ${esc(M.by || "Automatik")}`}</div>` : "");
}
const blatt = (p) => p.shadowRoot.querySelector(".dpblatt");
/** Knopf und offenes Blatt auf Stand bringen (Bindung „dpwer“; auch bei jeder Meldung des Alarmmanagers) */
function updateWer(el, p) {
  const h = p._hass, l = personenIds(h), da = l.filter((e) => h.states[e].state === "home").map((e) => entName(h, e));
  const t = da.length ? `Zuhause: ${da.join(", ")}` : "Niemand zuhause";
  if (el.title !== t) { el.title = t; el.setAttribute("aria-label", t); }
  updateBlatt(p);
}
const updateBlatt = (p) => { const b = blatt(p); if (b) setHtml(b, blattHTML(p)); };
function blattZu(p) {
  const b = p.shadowRoot.querySelector(".dpbg");
  if (b) b.remove();
  if (p._dpKey) { window.removeEventListener("keydown", p._dpKey); p._dpKey = null; }
}
function blattAuf(p) {
  blattZu(p);
  const m = document.createElement("div");
  m.className = "dpbg";
  m.innerHTML = '<div class="dpblatt glass" role="dialog" aria-modal="true" aria-label="Personen und Hausmodus"></div>';
  // Nach der Wahl eines Modus oder einer Person schließt das Blatt; Rückfrage, Check und PIN haben eigene Fenster
  m.addEventListener("click", (ev) => { if (ev.target === m || ev.target.closest('[data-act="hm-set"],[data-act="more"]')) setTimeout(() => blattZu(p)); });
  p._dpKey = (ev) => { if (ev.key === "Escape") blattZu(p); };
  window.addEventListener("keydown", p._dpKey);
  (p.shadowRoot.querySelector(".app") || p.shadowRoot).appendChild(m);
  updateBlatt(p);
  const b = m.querySelector(".iconbtn");
  if (b) b.focus();
}
/** Klick mit data-act="dp-*" */
const dpAction = (p, act) => (act === "dp-open" ? blattAuf(p) : blattZu(p));

const DP_UPD = { dpwer: { watch: (el, p) => personenIds(p._hass), run: updateWer } };

export { DP_UPD, dpAction, felderHTML, pilleHTML, updateBlatt };
