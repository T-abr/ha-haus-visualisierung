/* Haus Visualisierung – „Heute“: der untere Teil der Übersicht im Design „3D-Haus“, unter den Räumen (design-raeume.js) und im selben
 * Aufbau. Überschrift mit Termin und Regen, darunter was gerade läuft (Musik, Geräte, Essensplan, Einkaufsliste), die Karten Wetter, Unterwegs und
 * Saugroboter (auf dem Etagenbild des Hauspakets), dazu Heizung, Lüftung und Favoriten, zuletzt die Hinweise. Ersetzt dort die Karten,
 * Badges und den Schnellzugriff der bisherigen Übersicht; Daten und Schalter kommen aus den Fachmodulen. */

import { dom, entName, esc, icon, isUnav, NF0, NF1, setHidden, setHtml, setText } from "./grundlagen.js";
import { rowHTML } from "./bausteine.js";
import { buehneHTML } from "./buehne.js";
import { paketHaus, raumBereich } from "./hauspaket.js";
import { condIcon, condName, fcDays, shadeHeadline, shadeHints, weatherIdOf } from "./wetter.js";
import { outdoorTemp } from "./klima.js";
import { fcastShown, fcastWatch, solarCfg, solarVals } from "./prognose.js";
import { pvEcht, pvIstHTML, pvWeicht } from "./grundlast.js";
import { vkCardHTML, vkSnap } from "./verkehr.js";
import { heimWege } from "./heimkommen.js";
import { ortText } from "./standorte.js";
import { sgCanAreas, sgCardHTML, sgDev, sgEnts, sgSnap, sgStatus } from "./saugroboter.js";
import { applList, GERAETE, remainMin } from "./geraete.js";
import { activePlayer, msCardHTML, msWatch, updateHead as musikKopf } from "./musik.js";
import { esCardHTML } from "./essen.js";
import { lsCardHTML, lsItems, openOf, shopList } from "./listen.js";
import { terminBtnHTML, termWatch, updateTermin } from "./termine.js";
import { weckCardHTML } from "./aufwachen.js";
import { postBtnHTML } from "./briefkasten.js";
import { simBtnHTML } from "./anwesenheit.js";
import { heatSideHTML } from "./heizung.js";
import { ventSideHTML } from "./lueftung.js";
import { gwHinweis } from "./gewohnheiten.js";
import { jahrHinweis } from "./rueckblick.js";
import { ALARMS, alertWatch, CHIPS, clockOf, evalAlerts } from "./warnungen.js";
import { defCss, useCss } from "./stile.js";

const STIL = defCss("design-heute", `
.dzhe{display:flex;flex-direction:column;gap:14px}
.dzhe>header{display:flex;align-items:center;gap:8px 22px;padding:12px 0 6px}.dzhe>header h2{margin:0;font-size:42px;font-weight:500;letter-spacing:-1.8px;line-height:1}
.dzhe .summe{flex:1;min-width:0;font-size:17px;line-height:1.35;font-weight:500}
.app .dzhe .summe .termin{display:flex;gap:6px;max-width:100%;padding:0;border:0;border-radius:0;background:none;box-shadow:none;backdrop-filter:none;-webkit-backdrop-filter:none;font:inherit;text-align:left}.app .dzhe .summe .termin[hidden]{display:none}.app .dzhe .summe .termin .tmt{display:block}
.app .dzhe>header>:is(.hmode,.termin){min-height:44px;font-size:15px}.app .dzhe>header>:is(.hmode,.termin):not([hidden]){display:flex}.app .dzhe>header>.termin .tmt{display:block}
.dhg,.dhl{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:14px}.dhl:not(:has(.dhk:not([hidden]))),.dhg:not(:has(>:not([hidden]))){display:none}
.app .dzhe .glass{background:rgba(9,15,27,.42);border-color:rgba(200,215,240,.16);border-radius:28px;min-width:0}
.dhc{padding:14px 18px 18px;display:flex;flex-direction:column}.dzhe [hidden]{display:none!important}
.dhkopf{display:flex;align-items:center;gap:12px;min-height:44px}.dzhe h3{margin:0;font-size:18px;font-weight:600;letter-spacing:-.3px;white-space:nowrap}
.dhkopf small{flex:1;min-width:0;font-size:15px;color:var(--hv-dim);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.dhkn{flex:none;width:44px;height:44px;border-radius:50%;display:grid;place-items:center;background:rgba(255,255,255,.1);color:inherit}.dhkn ha-icon{--mdc-icon-size:22px}
.dhc .fuell{flex:1}
/* Wetter: Spanne je Tag auf gemeinsamer Skala */
.dhgrad{font-size:32px;font-weight:500;letter-spacing:-1.4px;line-height:1;color:inherit;min-height:44px}
.dhtage{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:4px;margin:12px 0 14px}.dhtag{display:flex;flex-direction:column;align-items:center;gap:6px;font-size:15px;color:var(--hv-dim)}.dhtag>span:first-child{font-weight:500}.dhtag:first-child>span:first-child{color:var(--hv-text);font-weight:600}.dhtag ha-icon{--mdc-icon-size:24px;color:var(--hv-text)}
.dhspan{position:relative;width:100%;height:calc(var(--h)*1px + 62px)}.dhspan>*{position:absolute;left:0;right:0;text-align:center}.dhspan b{top:calc(var(--o)*1px);font-size:17px;font-weight:600;line-height:22px;color:var(--hv-text)}
.dhspan i{top:calc(var(--o)*1px + 26px);left:50%;right:auto;width:10px;height:calc(var(--l)*1px + 10px);margin-left:-5px;border-radius:5px;background:var(--hv-cool)}.dhspan i.weit{background:linear-gradient(var(--hv-warm),var(--hv-cool))}
.dhspan span{top:calc(var(--o)*1px + var(--l)*1px + 39px);line-height:20px}.dhtag .mm{font-size:14px;line-height:18px;height:18px;color:var(--hv-cool);white-space:nowrap}
.dhpv{display:flex;align-items:center;gap:12px;min-height:44px;font-size:17px;font-weight:500}.dhpv .dhkn{background:var(--hv-warm);color:#1C1608}.dhpv span{flex:1;min-width:0}.dhpv small{display:block;font-size:14px;font-weight:400;color:var(--hv-dim)}.dhpv b{font-size:19px;font-weight:600;white-space:nowrap}
.dhpt{font-style:normal}.dhpw table{border-collapse:collapse;font-variant-numeric:tabular-nums;white-space:nowrap}.dhpw th,.dhpw td{padding:1px 0 1px 16px;text-align:right;font-weight:500}.dhpw th{font-size:14px;font-weight:400;color:var(--hv-dim)}.dhpw td:last-child b{color:var(--hv-warm)}
.dhist{display:flex;align-items:center;gap:8px;margin-top:10px;font-size:14px;color:var(--hv-dim)}.dhist:empty{display:none}.dhist ha-icon{--mdc-icon-size:18px;color:var(--hv-ok)}.dhist.low ha-icon{color:var(--hv-alert)}
/* Unterwegs */
.dhziele{flex:1;display:flex;flex-direction:column;justify-content:space-evenly;gap:20px;padding:8px 0}
.dhziel{--f:var(--hv-ok);display:flex;flex-direction:column;gap:10px;width:100%;color:inherit;text-align:left}.dhziel.zaeh{--f:var(--hv-warm)}.dhziel.stau{--f:var(--hv-alert)}.dhziel.leer,.dhziel.weg0{--f:rgba(255,255,255,.3)}.dhziel.heim{--f:var(--hv-cool)}
.dhziel>span{display:flex;align-items:flex-end;gap:10px;width:100%}.dhziel .n{flex:1;min-width:0;font-size:17px;font-weight:500}.dhziel .n>*{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.dhziel small{margin-top:3px;font-size:15px;font-weight:400;color:var(--hv-dim)}
.dhziel .m{font-size:16px;font-weight:500;white-space:nowrap}.dhziel .m b{font-size:32px;font-weight:500;letter-spacing:-1.4px;line-height:1}
.dhziel>.weg{align-items:center;gap:8px;height:22px}.weg ha-icon{--mdc-icon-size:20px;flex:none}.weg .bahn{flex:1;min-width:0;display:flex;align-items:center;gap:6px}.weg .bahn i{width:calc((100% - 26px)*var(--w));height:6px;border-radius:3px;background:var(--f)}.weg .bahn ha-icon{color:var(--f)}.weg em{font-style:normal;font-size:15px;font-weight:500;color:var(--f);white-space:nowrap}.dhziel.leer em{color:var(--hv-dim)}
.dhtext{font-size:15px;line-height:1.4;color:var(--hv-dim)}
/* Saugroboter */
.dhbild{position:relative;width:min(100%,460px);margin:2px auto 12px}.dhbild .dzst{width:100%}.dhweg>svg{position:absolute;inset:0;width:100%;height:100%}.dhbild .da{fill:var(--hv-ok);fill-opacity:.42}.dhbild .jetzt{fill:var(--hv-cool);fill-opacity:.4;stroke:var(--hv-cool);stroke-width:5}
.dhrob{position:absolute;width:34px;height:34px;margin:-17px 0 0 -17px;border-radius:50%;display:grid;place-items:center;background:#fff;color:#10182A;box-shadow:0 4px 14px rgba(0,0,0,.5)}.dhrob.an{background:var(--hv-cool)}.dhrob.error{background:var(--hv-alert)}.dhrob ha-icon{--mdc-icon-size:21px}
.dhkns{display:flex;gap:10px}.dhpi{display:flex;align-items:center;justify-content:center;gap:10px;min-width:0;min-height:48px;padding:0 18px 0 14px;border-radius:99px;background:rgba(255,255,255,.1);box-shadow:inset 0 0 0 1px rgba(255,255,255,.12);color:inherit;font-size:16px;font-weight:500;white-space:nowrap}.dhpi ha-icon{--mdc-icon-size:20px;flex:none}.dhkns .dhpi{flex:1}
.dhnotiz{display:flex;align-items:center;gap:8px;margin-top:10px;font-size:14px;color:var(--hv-dim)}.dhnotiz ha-icon{--mdc-icon-size:18px;flex:none}
/* Was gerade läuft */
.dhk{display:flex;align-items:center;gap:12px;padding:12px 14px;color:inherit;text-align:left}.dhk[data-act]{cursor:pointer}.dhger{display:contents}
.dhk .t{flex:1;min-width:0}.dhk .t>*{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.dhk .t b{font-size:17px;font-weight:600;letter-spacing:-.3px}.dhk .t small{margin-top:2px;font-size:15px;color:var(--hv-dim)}
.dhvorn{position:relative;flex:none;width:52px;height:52px;border-radius:50%;display:grid;place-items:center;background:rgba(255,255,255,.1);color:inherit}.dhvorn ha-icon{--mdc-icon-size:24px}.dhvorn.ring{background:none}.dhvorn.fertig{background:var(--hv-ok);color:#0C2418}.dhvorn.cover{border-radius:14px;overflow:hidden}.dhvorn img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.dhvorn>svg{position:absolute;inset:0;fill:none;stroke-width:5;stroke:rgba(255,255,255,.16)}.dhvorn>svg .w{stroke:var(--hv-ok);stroke-linecap:round}.dhk>ha-icon{--mdc-icon-size:20px;color:var(--hv-faint)}
.app .dhk .btn.dhkn{border:0;padding:0;background:#fff;color:#15162A}
/* Heizung, Lüftung, Favoriten */
.app .dzhe .sidec{padding:14px 18px;margin:0}.dzhe .sidec .qhead{min-height:44px;padding:0;font-size:18px;font-weight:600}.dzhe .sidec .erow{min-height:44px;padding:0;font-size:17px}
.app .dhfav .rows{margin:0}.app .dhfav .tile{background:none;border-color:transparent;padding-left:0;padding-right:0}.dhfav .dhkns{flex-wrap:wrap;margin-top:8px}.dhfav .dhkns .dhpi{flex:none;max-width:100%}
/* Hinweise */
.dhh{padding:14px 18px;display:flex;flex-wrap:wrap;align-items:center;gap:10px}.dhh h3{margin-right:12px}.dhh .dhpi{max-width:100%}.dhh .dhpi>span{overflow:hidden;text-overflow:ellipsis}.dhh .dhpi small{min-width:0;max-width:300px;font-size:15px;color:var(--hv-dim);overflow:hidden;text-overflow:ellipsis}.dhh .dhpi>.pf{display:none}.dhh .info ha-icon{color:var(--hv-cool)}.dhh .warm ha-icon{color:var(--hv-warm)}.dhh .alert ha-icon{color:var(--hv-alert)}
.dhoff{flex:1 0 100%;display:flex;flex-wrap:wrap;gap:8px}.dhoff button{min-height:44px;max-width:100%;padding:0 16px;border-radius:99px;background:rgba(255,255,255,.07);color:inherit;font-size:15px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
/* Handy: alles untereinander, Hinweise als Zeilen */
.narrow .dzhe,.narrow .dhg,.narrow .dhl{gap:10px}.narrow .dzhe>header{flex-wrap:wrap;justify-content:space-between}.narrow .dzhe>header h2{font-size:34px;letter-spacing:-1.4px}.narrow .dzhe .summe{flex:0 1 auto;font-size:14px;text-align:right}.narrow .dzhe .summe .termin{margin-left:auto}
.app.narrow .dzhe .glass{border-radius:24px}.narrow .dhc{padding:10px 14px 14px}
.narrow .dhh{flex-direction:column;align-items:stretch;gap:4px;padding:10px 14px}.narrow .dhh h3{line-height:44px}.narrow .dhh .dhpi{justify-content:flex-start;padding:0;background:none;box-shadow:none}.narrow .dhh .dhpi>ha-icon:first-child{--mdc-icon-size:22px;width:44px;height:44px;align-items:center;justify-content:center;border-radius:50%;background:rgba(255,255,255,.1)}.narrow .dhh .dhpi>span{flex:1;text-align:left}.narrow .dhh .dhpi small{display:none}.narrow .dhh .dhpi>.pf{display:block;color:var(--hv-faint)}
/* Große Monitore: Musik steht schon neben dem Haus */
@media (min-height:931px){.w2 .dzh.d3:has(>.dzgr .mscard)~.dzrest .dhk.musik,.w2 .dzh.d3:has(>.dzgr .msov)~.dzrest .dhk.musik{display:none}}
`);

const fin = (v) => typeof v === "number" && Number.isFinite(v);
const grad = (v) => `${NF0.format(Math.round(v) + 0)}°`;
const kwhTxt = (v) => `${(v >= 100 ? NF0 : NF1).format(v)} kWh`;
const kopf = (titel, cls = "", rechts = "") => `<div class="dhkopf"><h3>${esc(titel)}</h3><small class="${cls}"></small>${rechts}</div>`;
const knopf = (act, ic, t) => `<button class="dhkn" data-act="${act}" aria-label="${t}" title="${t}">${icon(ic)}</button>`;

/* ---------- Aufbau ---------- */
function wetterHTML(p) {
  const h = p._hass, L = p._layout, w = weatherIdOf(h, L);
  if (!fcastShown(h, L)) return "";
  return `<section class="glass dhc" data-u="dhwetter" data-neu="wetter takt" data-eid="${esc(w || "")}">${kopf(w ? "Wetter" : "Solarprognose", "lage", w ? `<button class="dhgrad" data-act="more" data-eid="${esc(w)}" aria-label="Wetter öffnen"></button>` : "")}
    <div class="dhtage"></div><div class="fuell"></div><div class="dhpv" hidden><i class="dhkn">${icon("mdi:solar-power-variant")}</i><span><em class="dhpt">Sonne heute</em><small></small></span><div class="dhpw"></div></div><div class="dhist"></div></section>`;
}
// Ob eine Karte erscheint, entscheiden die Karten der Fachmodule (Einstellungen „Karte auf der Übersicht“)
const verkehrAn = (p) => !!vkCardHTML(p._hass, p._layout);
const personenAn = (p) => !!(p._layout.heim && p._layout.heim.enabled) && Object.keys(p._hass.states).some((e) => e.startsWith("person."));
const verkehrHTML = (p) => (verkehrAn(p) || personenAn(p) ? `<section class="glass dhc" data-u="dhverkehr" data-neu="alarme takt">${kopf("Unterwegs", "stand", verkehrAn(p) ? knopf("vk-refresh", "mdi:refresh", "Verkehr aktualisieren") + knopf("vk-map", "mdi:map-outline", "Live-Karte öffnen") : "")}<div class="dhziele"></div></section>` : "");

/** Etage des Pakets, die einen Bereich zeigt */
const etageMit = (p, area) => (area ? paketHaus(p._layout).etagen.find((e) => e.raeume.some((r) => raumBereich(p._layout, r.id) === area)) : null);
const heimat = (p, eid) => (p._model.eidArea.get(eid) || {}).id;
/** Etagenbild zum Sauger: wo er ist, sonst wohin er fährt, sonst seine Station, sonst die Etage mit den meisten Räumen seiner Karte */
function saugerEtage(p, eid) {
  const g = sgDev(eid) || {};
  for (const a of [g.jetzt, ...(g.ziel || []), g.station, heimat(p, eid)]) { const e = etageMit(p, a); if (e) return e.id; }
  const n = (e) => e.raeume.filter((r) => (g.karte || []).includes(raumBereich(p._layout, r.id))).length;
  const e = paketHaus(p._layout).etagen.reduce((b, x) => (n(x) > (b ? n(b) : 0) ? x : b), null);
  return e ? e.id : "";
}
function saugerHTML(p) {
  const h = p._hass, L = p._layout, l = sgCardHTML(h, L) ? sgEnts(h, L) : [];
  return l.map((eid) => {
    const e = saugerEtage(p, eid);
    return `<section class="glass dhc" data-u="dhsauger" data-neu="alarme" data-eid="${esc(eid)}" data-etage="${esc(e)}">${kopf(l.length > 1 ? entName(h, eid) : "Saugroboter", "stand", knopf("more", "mdi:dots-horizontal", "Einzelheiten").replace("<button", `<button data-eid="${esc(eid)}"`))}
      ${e ? `<div class="dhbild">${buehneHTML(p, `etage:${e}`)}<div class="dhweg"></div></div>` : ""}<div class="fuell"></div><div class="dhkns"></div><div class="dhnotizen"></div></section>`;
  }).join("");
}
function favoritenHTML(p) {
  const h = p._hass, fav = (p._layout.favorites || []).filter((e) => h.states[e]), szene = (e) => ["scene", "script"].includes(dom(e));
  if (!fav.length) return "";
  const sz = fav.filter(szene).map((e) => `<button class="dhpi" data-act="run" data-confirm="1" data-eid="${esc(e)}">${icon(dom(e) === "script" ? "mdi:script-text-play" : h.states[e].attributes.icon || "mdi:palette")}<span>${esc(entName(h, e))}</span></button>`).join("");
  return `<section class="glass dhc dhfav">${kopf("Favoriten")}<div class="rows">${fav.filter((e) => !szene(e)).map((e) => rowHTML(h, e, null)).join("")}</div>${sz ? `<div class="dhkns">${sz}</div>` : ""}</section>`;
}
function aktivHTML(p) {
  const h = p._hass, L = p._layout, l = lsCardHTML(h, L) ? shopList(h, L) : null;
  const musik = msCardHTML(h, L) ? `<div class="glass dhk musik" data-u="dhmusik" data-neu="musik" data-act="go" data-to="musik" role="link" tabindex="0" hidden><span class="dhvorn cover"><img alt="" hidden><span class="mshi">${icon("mdi:music")}</span></span><span class="t"><b></b><small class="msht"></small></span>
    <button class="btn dhkn" data-act="media" data-svc="media_play_pause" data-eid="" data-ms="play" title="Wiedergabe oder Pause" aria-label="Wiedergabe oder Pause">${icon("mdi:pause")}</button></div>` : "";
  return `<div class="dhl">${musik}<div class="dhger" data-u="dhgeraete" data-neu="takt"></div>${esCardHTML(h, L, "", true)}${l ? `<button class="glass dhk" data-u="dheinkauf" data-neu="listen" data-eid="${esc(l.eid)}" data-act="go" data-to="listen" hidden><span class="dhvorn">${icon("mdi:cart-outline")}</span><span class="t"><b>${esc(l.name)}</b><small></small></span>${icon("mdi:chevron-right")}</button>` : ""}</div>`;
}
/** Abschnitt „Heute“ (nur mit Hauspaket, folgt auf raeumeHTML) */
function heuteHTML(p) {
  useCss(STIL);
  const h = p._hass, L = p._layout, m = p._model;
  const termin = terminBtnHTML(h, L).replace('data-u="termin"', 'data-u="dhtermin" data-neu="termine takt"');
  return `<section class="dzhe" aria-label="Heute"><header><h2>Heute</h2><div class="summe">${termin}<div data-u="dhaussicht" data-neu="wetter takt"></div></div>${simBtnHTML(L)}${postBtnHTML(h, L)}</header>
    ${weckCardHTML(p)}${aktivHTML(p)}<div class="dhg">${wetterHTML(p)}${verkehrHTML(p)}${saugerHTML(p)}</div>
    <div class="dhg">${heatSideHTML(m.heizung)}${ventSideHTML(m.lueftung, h)}${favoritenHTML(p)}</div>
    <section class="glass dhh" data-u="dhhinweise" data-neu="alarme wetter takt" aria-label="Hinweise" hidden></section></section>`;
}

/* ---------- Aktualisieren ---------- */
function updateTerminZeile(el, p) {
  updateTermin(el, p);
  const t = el.querySelector(".tmt").textContent;
  setText(el, ".tmt", t.replace(/^Heute:? /, ""));  // steht schon in der Überschrift
}
const versatz = (d) => { const t = new Date(); t.setHours(0, 0, 0, 0); return Math.round((d.date - t) / 86400000); };
/** „Morgen 21 mm Regen“, sonst das Wetter von morgen */
function updateAussicht(el, p) {
  const w = weatherIdOf(p._hass, p._layout), l = w ? fcDays(p._hass, w) : [], [heute, morgen] = [0, 1].map((n) => l.find((d) => versatz(d) === n));
  const nass = (d) => d && d.rain >= 1, menge = (d) => `${NF0.format(d.rain)} mm ${/^snowy$/.test(d.cond) ? "Schnee" : "Regen"}`;
  const x = morgen && fin(morgen.hi) ? `Morgen ${condName(morgen.cond).toLowerCase()}, ${grad(morgen.hi)}` : "";
  setText(el, null, nass(heute) ? menge(heute) : nass(morgen) ? `Morgen ${menge(morgen)}` : x);
}

const MAX_H = 77;  // Höhe der Temperaturskala in px
function updateWetter(el, p) {
  const h = p._hass, L = p._layout, w = el.dataset.eid, st = w && h.states[w];
  if (w) {
    const t = st ? outdoorTemp(h, p._model, L, w) : null;
    setText(el, ".lage", st ? condName(st.state).toLowerCase() : "nicht verfügbar");
    setText(el, ".dhgrad", t === null || t === undefined ? "–" : grad(t));
  }
  const sc = solarCfg(h, L), sv = sc ? solarVals(h, sc) : null;
  const tage = w ? fcDays(h, w).filter((d) => fin(d.hi)).slice(0, 5) : [], tief = (d) => (fin(d.lo) ? d.lo : d.hi);
  const oben = Math.max(...tage.map((d) => d.hi)), unten = Math.min(...tage.map(tief)), px = Math.min(11, MAX_H / Math.max(1, oben - unten));
  setHtml(el.querySelector(".dhtage"), tage.map((d) => {
    const n = versatz(d), pv = sv ? sv.byOffset.get(n) : undefined, spanne = (d.hi - tief(d)) * px;
    return `<div class="dhtag" title="${esc([condName(d.cond), fin(pv) ? `PV ${kwhTxt(pv)}` : ""].filter(Boolean).join(" · "))}"><span>${n === 0 ? "Heute" : d.date.toLocaleDateString("de-DE", { weekday: "short" }).replace(".", "")}</span>${icon(condIcon(d.cond))}
      <div class="dhspan" style="--h:${((oben - unten) * px).toFixed(0)};--o:${((oben - d.hi) * px).toFixed(0)};--l:${spanne.toFixed(0)}"><b>${grad(d.hi)}</b><i${spanne > 14 ? ' class="weit"' : ""}></i><span>${fin(d.lo) ? grad(d.lo) : ""}</span></div>
      ${tage.some((x) => x.rain >= 0.5) ? `<span class="mm">${d.rain >= 0.5 ? `${NF0.format(d.rain)} mm` : ""}</span>` : ""}</div>`;
  }).join("") || (w ? '<span class="dhtext">Vorhersage wird geladen …</span>' : ""));
  const pv = el.querySelector(".dhpv"), da = !!sv && (fin(sv.today) || fin(sv.tomorrow));
  setHidden(pv, !da);
  if (da) {
    // rechts die Prognose, daneben, was nach Erfahrung wirklich kommt (nur bei deutlicher Abweichung, sonst ein Wert)
    const echt = pvEcht(h, sv, () => { if (el.isConnected) updateWetter(el, p); }), eher = (k) => pvWeicht(echt[k], sv[k]);
    const beide = eher("today") || eher("tomorrow"), zahl = (v) => (v >= 100 ? NF0 : NF1).format(v);
    const rest = fin(sv.today) && fin(sv.rest) && sv.rest > 0.05 && sv.rest < sv.today - 0.05 ? `noch ${eher("rest") ? "etwa " : ""}${kwhTxt(echt.rest)}` : "";
    setText(pv, ".dhpt", beide ? "Sonne" : "Sonne heute");
    setText(pv, "small", beide ? rest : [rest, fin(sv.tomorrow) ? `morgen ${kwhTxt(sv.tomorrow)}` : ""].filter(Boolean).join(", "));
    setHtml(pv.querySelector(".dhpw"), beide
      ? `<table><thead><tr><th>kWh</th><th>Prognose</th><th>erwartet</th></tr></thead><tbody>${[["today", "Heute"], ["tomorrow", "Morgen"]].filter(([k]) => fin(sv[k]))
        .map(([k, t]) => `<tr><th>${t}</th><td>${zahl(sv[k])}</td><td><b>${zahl(echt[k])}</b></td></tr>`).join("")}</tbody></table>`
      : `<b>${fin(sv.today) ? kwhTxt(sv.today) : "–"}</b>`);
  }
  // Ertrag bisher gegen die Stundenprognose (Backend, energiewacht.py)
  const ist = sc ? pvIstHTML(h, L, () => { if (el.isConnected) updateWetter(el, p); }) : { html: "", low: false }, z = el.querySelector(".dhist");
  setHtml(z, ist.html);
  z.classList.toggle("low", ist.low);
}

/** Person mit ihrem Weg nach Hause; veralteter Standort steht statt der Strecke da */
function wegHTML(p, w, max) {
  const st = p._hass.states[w.eid], S = ((ALARMS && ALARMS.standort) || {})[w.eid], da = fin(w.min), km = fin(w.km) ? `${NF0.format(w.km)} km` : "";
  const wo = w.arrive ? "fährt heim" : st && !["not_home", "home"].includes(st.state) ? st.state : "";
  const strecke = S && (S.stale || S.unknown) ? ortText(w.eid) : [km, km && w.luft ? "Luftlinie" : "", w.route ? `über ${w.route}` : ""].filter(Boolean).join(" ");
  const sub = [wo, strecke].filter(Boolean).join(", ");
  return `<button class="dhziel ${w.arrive ? "heim" : da ? "weg0" : "leer"}" data-act="vk-heim" data-eid="${esc(w.eid)}" title="${esc(`${w.name}: ${da ? `${w.min} min bis nach Hause` : "keine Fahrzeit nach Hause"}`)}"><span><span class="n"><span>${esc(w.name)}</span>${sub ? `<small>${esc(sub)}</small>` : ""}</span><span class="m">${da ? `<b>${NF0.format(w.min)}</b> min` : "<b>–</b>"}</span></span>
      <span class="weg">${icon("mdi:account")}<span class="bahn"><i style="--w:${da ? Math.min(1, w.min / max).toFixed(3) : 1}"></i>${icon("mdi:home")}</span><em>${w.arrive ? `an ${clockOf(w.arrive)}` : ""}</em></span></button>`;
}
function updateVerkehrKarte(el, p) {
  const S = verkehrAn(p) ? vkSnap() : {}, l = S.ziele || [], wege = personenAn(p) ? heimWege() : [];
  const stand = Math.max(0, ...l.map((z) => z.at || 0)), max = Math.max(1, ...l.map((z) => z.min || 0), ...wege.map((w) => w.min || 0));
  setHidden(el, !l.length && !wege.length && S.waze !== false);
  setText(el, ".stand", stand ? `Stand ${clockOf(stand)}` : "");
  const html = l.map((z) => {
    const da = z.min !== null && z.min !== undefined, mehr = da && z.usual ? Math.round(z.min - z.usual) : 0;
    const sub = [z.km ? `${NF0.format(z.km)} km` : "", z.route ? `über ${z.route}` : ""].filter(Boolean).join(" ");
    return `<button class="dhziel ${da ? esc(z.lvl || "ok") : "leer"}" data-act="vk-route" data-ziel="${esc(z.ziel)}" data-name="${esc(z.name)}"><span><span class="n"><span>${esc(z.name)}</span>${sub ? `<small>${esc(sub)}</small>` : ""}</span><span class="m">${da ? `<b>${NF0.format(z.min)}</b> min` : "<b>–</b>"}</span></span>
      <span class="weg">${icon("mdi:home")}<span class="bahn"><i style="--w:${da ? (z.min / max).toFixed(3) : 1}"></i>${icon("mdi:map-marker")}</span><em>${mehr >= 1 ? `+${mehr} min` : da && z.usual ? "wie üblich" : ""}</em></span></button>`;
  }).join("");
  setHtml(el.querySelector(".dhziele"), html + wege.map((w) => wegHTML(p, w, max)).join("") + (S.waze === false ? '<div class="dhtext">Waze-Integration nicht eingerichtet: in Home Assistant „Waze Travel Time“ hinzufügen.</div>'
    : l.length && !stand ? `<div class="dhtext">Noch keine Fahrzeiten${S.fenster ? "" : ", abgefragt wird im eingestellten Zeitfenster"}.</div>` : ""));
}

const FAHRT = ["cleaning", "returning", "paused"];
function updateSaugerKarte(el, p) {
  const eid = el.dataset.eid, h = p._hass, st = h.states[eid], s = st ? st.state : "unavailable", g = sgDev(eid) || {}, unterwegs = FAHRT.includes(s);
  // Etagenwechsel: anderes Bild, dafür die Seite einmal neu aufbauen
  const etage = saugerEtage(p, eid);
  if (etage !== el.dataset.etage) { el.dataset.etage = etage; p._dirty = true; p._schedule(); return; }
  const text = sgStatus(h, eid).parts.join(", ").replace(/^saugt, (?!\d+\s%$)/, "saugt ");
  setText(el, ".stand", text);
  const zuletzt = !unterwegs && g.letzte && g.letzte.ende ? `Zuletzt ${clockOf(g.letzte.start)}–${clockOf(g.letzte.ende)} Uhr${(g.letzte.raeume || []).length ? `: ${g.letzte.raeume.join(", ")}` : ""}` : "";
  if (el.title !== zuletzt) el.title = zuletzt;
  const weg = el.querySelector(".dhweg"), e = weg && paketHaus(p._layout).etagen.find((x) => x.id === etage);
  if (e) {
    const raeume = (a) => e.raeume.filter((r) => a && raumBereich(p._layout, r.id) === a);
    // Fläche auf dem Boden: etwas kleiner und höher als der Umriss, der an den Wänden liegt
    const flaeche = (r, cls) => (r.flaechen || []).map((f) => {
      const cx = f.reduce((n, q) => n + q[0], 0) / f.length, cy = f.reduce((n, q) => n + q[1], 0) / f.length;
      return `<polygon class="${cls}" points="${f.map(([x, y]) => `${(cx + (x - cx) * 0.84).toFixed(0)},${(cy + (y - cy) * 0.84 - e.h * 0.017).toFixed(0)}`).join(" ")}"/>`;
    }).join("");
    const jetzt = unterwegs ? g.jetzt : "", fertig = unterwegs ? (g.besucht || []).filter((a) => a !== jetzt) : [];
    const ort = [jetzt, ...(unterwegs ? g.ziel || [] : []), g.station, heimat(p, eid)].map((a) => raeume(a)[0]).find(Boolean);
    setHtml(weg, `<svg viewBox="0 0 ${e.w} ${e.h}" aria-hidden="true">${fertig.flatMap(raeume).map((r) => flaeche(r, "da")).join("")}${raeume(jetzt).map((r) => flaeche(r, "jetzt")).join("")}</svg>${ort ? `<span class="dhrob${s === "error" ? " error" : unterwegs ? " an" : ""}" style="left:${((ort.x / e.w) * 100).toFixed(1)}%;top:${((ort.y / e.h) * 100).toFixed(1)}%" role="img" aria-label="Saugroboter: ${esc(ort.name)}">${icon(s === "error" ? "mdi:robot-vacuum-alert" : "mdi:robot-vacuum")}</span>` : ""}`);
  }
  const k = (act, ic, t) => `<button class="dhpi" data-act="${act}" data-eid="${esc(eid)}">${icon(ic)}<span>${t}</span></button>`;
  const heim = k("sg-home", "mdi:home-import-outline", "Zur Station"), alles = k("sg-start", "mdi:play", "Alles saugen");
  setHtml(el.querySelector(".dhkns"), s === "cleaning" ? k("sg-pause", "mdi:pause", "Pause") + heim : s === "returning" ? k("sg-pause", "mdi:pause", "Pause") : s === "paused" ? k("sg-start", "mdi:play", "Weiter") + heim
    : s === "error" ? heim + alles : s === "unavailable" ? "" : alles + (sgCanAreas(h, eid) ? k("sg-raeume", "mdi:floor-plan", "Räume") : s === "idle" ? heim : ""));
  const S = sgSnap(), still = (S.still || []).map((a) => (h.areas && h.areas[a] && h.areas[a].name) || a), notiz = (ic, t) => `<div class="dhnotiz">${icon(ic)}<span>${esc(t)}</span></div>`;
  setHtml(el.querySelector(".dhnotizen"), unterwegs ? (still.length ? notiz("mdi:motion-sensor-off", `Bewegungsmelder still: ${still.join(", ")}`) : "") + ((S.alarm || []).length ? notiz("mdi:shield-half-full", "Alarmanlage beim Saugen nur Türen und Fenster") : "") : "");
}

function updateMusik(el, p) {
  musikKopf(el, p);
  const r = activePlayer(p._hass, p._layout);
  if (r) setText(el, ".t b", r.name);
}
/** Haushaltsgeräte, die laufen (Ring = Fortschritt) oder fertig sind */
function updateGeraete(el, p) {
  const h = p._hass, seit = (ts) => (fin(ts) ? Math.max(0, (Date.now() / 1000 - ts) / 60) : 0);
  const uhr = (min) => (min < 60 ? `${Math.round(min)} min` : `${Math.floor(Math.round(min) / 60)}:${String(Math.round(min) % 60).padStart(2, "0")} h`);
  setHtml(el, applList(h, p._layout).filter((a) => ["laeuft", "fertig"].includes(a.state)).map((a) => {
    const fertig = a.state === "fertig", r = fertig ? null : remainMin(h, a), lauf = seit(a.start || a.since), v = r ? (lauf / Math.max(1, lauf + r.min)) * 100 : 0;
    const ring = r ? `<svg viewBox="0 0 52 52" aria-hidden="true"><circle cx="26" cy="26" r="23"/><circle class="w" cx="26" cy="26" r="23" pathLength="100" stroke-dasharray="${v.toFixed(0)} 200" transform="rotate(-90 26 26)"/></svg>` : "";
    return `<div class="glass dhk" data-id="${esc(a.id)}"><button class="dhvorn${fertig ? " fertig" : r ? " ring" : ""}" data-act="more" data-eid="${esc(a.power || a.status || GERAETE)}" aria-label="${esc(a.name)}">${ring}${icon(a.icon || "mdi:power-plug-outline")}</button>
      <span class="t"><b>${esc(a.name)}</b><small>${fertig ? `fertig seit ${uhr(seit(a.end || a.since))}` : r ? `noch ${r.est ? "etwa " : ""}${uhr(r.min)}` : `läuft seit ${uhr(lauf)}`}</small></span>${fertig ? `<button class="dhkn" data-act="appl-ack" data-id="${esc(a.id)}" aria-label="Erledigt" title="Erledigt">${icon("mdi:check")}</button>` : ""}</div>`;
  }).join(""));
}
function updateEinkauf(el, p) {
  const n = openOf(lsItems(p._hass, el.dataset.eid)).length;
  setHidden(el, !n);
  setText(el, ".t small", `${n} ${n === 1 ? "Eintrag" : "Einträge"} offen`);
}

/** Nur, was zu tun ist: Hinweise des Alarmmanagers (Warnungen stehen oben am Haus), Beschattung, Batterien, nicht erreichbare Geräte */
function updateHinweise(el, p) {
  const h = p._hass, m = p._model, L = p._layout;
  // Post, fertige Geräte und Offline-Meldung haben hier schon ihren eigenen Platz
  const l = evalAlerts(h, m, L).filter((a) => a.level === "info" && !/^(post$|offline$|appliance:)/.test(a.key));
  const z = (cls, attr, ic, t, sub = "", pf = "mdi:chevron-right") => `<button class="dhpi ${cls}" ${attr}>${icon(ic)}<span>${esc(t)}</span>${sub ? `<small>${esc(sub)}</small>` : ""}${icon(pf, "pf")}</button>`;
  const sonne = L.shading && L.shading.enabled !== false ? shadeHeadline(shadeHints(h, m, L)) : "", batt = CHIPS.batt(h, m, L), weg = m.agg.unavailable.filter((e) => isUnav(h.states[e])), auto = gwHinweis(p), jahr = jahrHinweis(p);
  const html = l.map((a) => z("info", `data-act="al-open-page" data-key="${esc(a.key)}" title="${esc(a.detail || a.title)}"`, a.icon, a.title, a.detail)).join("")
    + (sonne ? z("warm", 'data-act="go" data-to="beschattung"', "mdi:sun-angle-outline", sonne) : "")
    + (auto ? z("info", 'data-act="go" data-to="automationen"', "mdi:lightbulb-auto-outline", auto) : "")
    + (jahr ? z("info", 'data-act="jahr-auf"', "mdi:calendar-star", jahr) : "")
    + (batt ? z(batt.c, 'data-act="go" data-to="batterien"', batt.i, batt.t) : "")
    + (weg.length ? z("", `data-act="dh-offline" aria-expanded="${!!p._dhOffline}"`, "mdi:lan-disconnect", `${weg.length} ${weg.length === 1 ? "Gerät" : "Geräte"} offline`, "", p._dhOffline ? "mdi:chevron-up" : "mdi:chevron-down") : "")
    + (weg.length && p._dhOffline ? `<div class="dhoff">${weg.map((e) => `<button data-act="more" data-eid="${esc(e)}">${esc([(m.eidArea.get(e) || {}).name, entName(h, e)].filter(Boolean).join(" · "))}</button>`).join("")}</div>` : "");
  setHidden(el, !html);
  setHtml(el, html ? `<h3>Hinweise</h3>${html}` : "");
}

const DH_UPD = {
  dhtermin: { watch: (el, p) => termWatch(p._hass, p._layout), run: updateTerminZeile },
  dhaussicht: { watch: (el, p) => [weatherIdOf(p._hass, p._layout)].filter(Boolean), run: updateAussicht },
  dhwetter: { watch: fcastWatch, run: updateWetter },
  dhverkehr: { watch: () => [], run: updateVerkehrKarte },
  dhsauger: { watch: (el) => [el.dataset.eid, (sgDev(el.dataset.eid) || {}).akku].filter(Boolean), run: updateSaugerKarte },
  dhmusik: { watch: msWatch, run: updateMusik },
  dhgeraete: { watch: (el, p) => [GERAETE, ...applList(p._hass, p._layout).map((a) => a.remaining)].filter(Boolean), run: updateGeraete },
  dheinkauf: { watch: (el) => [el.dataset.eid], run: updateEinkauf },
  dhhinweise: { watch: (el, p) => [...alertWatch(p._model, p._layout), ...p._model.agg.batteries, ...p._model.agg.unavailable, ...p._model.agg.covers], run: updateHinweise },
};

export { DH_UPD, heuteHTML };
