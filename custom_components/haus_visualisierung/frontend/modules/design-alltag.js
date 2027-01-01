/* Haus Visualisierung – Musik, Kalender und Listen im Design „3D-Haus“, jede Seite mit einem Bild aus dem Hauspaket:
 * Musik: der Raum, in dem es spielt, mit Schallringen an den Lautsprechern; daneben Player, Mitspieler und Favoriten.
 * Kalender: das Haus von außen, am Vorabend der Abfuhr stehen die passenden Mülltonnen davor; daneben Monat, Woche oder Liste.
 * Listen: die Küche mit dem Einkauf (Korb = abgehakt), die Einkaufsliste und angepinnte Zettel.
 * Essensplan (Umschalter der Listen): dieselbe Küche mit dem Wochenplan (essen.js), rechts „Neue Ideen“ (rezeptideen.js).
 * Gleiche Aktionen und Daten wie die bisherigen Seiten (musik.js, kalender.js, listen.js), die darunter stehen. */

import { esc, icon, NF0, setHidden, setHtml, setText } from "./grundlagen.js";
import { ansicht, buehneHTML, setzeEbene, zeigeTonnen } from "./buehne.js";
import { buehnenSeite, ersteAnsicht, kopfHTML, mitte, rahmenHTML, schildHTML, segHTML, setzeSchild } from "./design-rahmen.js";
import { gross } from "./design-seiten.js";
import { raumBild } from "./design-raum.js";
import { raumBereich } from "./hauspaket.js";
import { addDays, colorOf, hm, kalCals, kalLeeren, kalRange, kalState, lastDay, monday, onDay, rangeEvents, wholeDay, ymd } from "./kalender.js";
import { esPlanHTML, esSeg } from "./essen.js";
import { ideenHTML } from "./rezeptideen.js";
import { addHTML, doneOf, dueText, lsItems, lsLists, NOTE, openOf } from "./listen.js";
import { dsOn } from "./durchsage.js";
import { msMusic, msPlayers, partnersOf, stageHTML, stageOf } from "./musik.js";
import { aussenWahl } from "./design.js";
import { defCss, useCss } from "./stile.js";
import { midnight, termSummary, termWatch } from "./termine.js";

const STIL = defCss("design-alltag", `
/* Musik */
.dnh~.dzrest .msstage{display:none}
.app .dnh .msstage.glass{display:flex;flex-direction:column;gap:12px;padding:20px 22px;border-radius:28px;overflow:hidden}.dnh .msstage .msbg,.dnh .msstage .msgrp,.dnh .msstage::after{display:none}
.app:not(.narrow) .dnh .msstage>.mscov{width:100%;height:auto;aspect-ratio:1;max-height:max(120px,calc(100vh - 500px));border-radius:24px;background:linear-gradient(140deg,#4B3CC4,#2B2460);box-shadow:0 20px 50px rgba(60,40,190,.35)}.dnh .msstage>.mscov img{object-fit:cover}
.app .dnh .msstage .mstitle{font-size:25px;font-weight:600;letter-spacing:-.8px;line-height:1.15;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;white-space:normal}.app .dnh .msstage .msartist{font-size:16px}
.dnh .msstage .msfoot{display:flex;flex-direction:column;gap:11px}.dnh .msstage .msrow{display:flex;flex-direction:column;gap:12px}.dnh .msstage .msctl,.dnh .msstage .msvol{justify-content:center}.app:not(.narrow) .dnh .msstage .msctl{gap:6px}.app:not(.narrow) .dnh .msstage .msctl .btn:not(.big){width:46px;height:46px}.app .dnh .msstage .mstime{margin-top:-5px}
.dnring{position:absolute;left:var(--x);top:var(--y);width:var(--r);aspect-ratio:1;border-radius:50%;border:2px solid #B9A8FF;box-sizing:border-box;transform:translate(-50%,-50%) scale(.3);opacity:0;animation:dnwelle 3s linear infinite;pointer-events:none}.dnring:nth-of-type(3n+2){animation-delay:-1s}.dnring:nth-of-type(3n){animation-delay:-2s}
@keyframes dnwelle{from{transform:translate(-50%,-50%) scale(.3);opacity:.9}to{transform:translate(-50%,-50%) scale(1);opacity:0}}.dnringe.aus .dnring{display:none}
@media (prefers-reduced-motion:reduce){.dnring{animation:none;opacity:.5;transform:translate(-50%,-50%) scale(.75)}}
.dnmit{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:8px;margin-top:12px}.dnmit button{display:flex;align-items:center;gap:10px;min-height:58px;padding:8px 14px;border-radius:20px;background:var(--hv-surface-2);text-align:left;line-height:1.25;min-width:0}.dnmit button.an{background:#fff;color:#15162A}.dnmit span{min-width:0}.dnmit b,.dnmit small{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.dnmit b{font-size:16px;font-weight:600}.dnmit small{font-size:14px;opacity:.85}
.app .dnh .dnfav{padding:18px 20px;background:rgba(20,21,38,.52)}.dnfav :is(.mstgt,.mstabs){margin-top:10px}.dnmusik~.dzrest .msfav,.app:not(.narrow) .dnmusik~.dzrest .ptitle :is([data-act=ms-pause-all],[data-act=ds-open]){display:none}.dnfav .msfavs{display:flex;gap:8px;margin-top:12px;overflow:auto hidden;scrollbar-width:none}
.app .dnh .dnfav .msfb{flex:none;display:flex;flex-direction:row;align-items:center;gap:9px;width:auto;max-width:210px;height:52px;padding:0 14px 0 6px;border-radius:17px;background:var(--hv-surface-2);font-size:14px;font-weight:600}.app .dnh .dnfav .msfb .fc{width:40px;height:40px;flex:none;border-radius:12px;aspect-ratio:auto}.dnfav .msfb .fc ha-icon{--mdc-icon-size:20px}.dnfav .msfb .pl,.dnfav .msfb small{display:none}.dnfav .msfb .fn{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.app:not(.narrow) .dnmusik .dnr{justify-content:flex-end;top:auto;max-height:calc(100% - 122px);overflow:visible}.app:not(.narrow) .dnmusik .dnl{bottom:22px}.app:not(.narrow) .dnmusik.viele .dnl{bottom:100px}
.app:is(.narrow,.f-hoch) .dnh .msstage.glass{display:grid;grid-template-columns:84px minmax(0,1fr);align-items:center;padding:16px}.app:is(.narrow,.f-hoch) .dnh .msstage>.mscov{width:84px;height:84px;border-radius:18px;aspect-ratio:1}.app:is(.narrow,.f-hoch) .dnh .msstage .msfoot{grid-column:1/-1}.app.narrow .dnh .msstage .mstitle{font-size:21px}
/* Kalender */
.dnmon{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:2px;margin-top:10px}.dnmon>span{font-size:14px;font-weight:500;color:var(--hv-dim);text-align:center}
.dnmon button{height:var(--th,47px);padding:0;border-radius:16px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;font-size:17px;font-weight:500}.dnmon button.raus{color:var(--hv-faint);font-weight:400}.dnmon button.heute{background:#fff;color:#15162A;font-weight:600}.dnmon button.wahl:not(.heute){box-shadow:inset 0 0 0 2px #fff}.dnmon button.tonne:not(.heute){box-shadow:inset 0 0 0 2px rgba(255,211,122,.9)}
.dnmon i{display:flex;gap:4px;height:6px}.dnmon i u{width:6px;height:6px;border-radius:50%;background:var(--kc)}
.dnag h3{margin:12px 0 2px;font-size:15px;font-weight:600;color:var(--hv-dim)}.dnag h3:first-child{margin-top:0}
.dnev{display:flex;align-items:center;gap:12px;min-height:48px}.dnev time{width:56px;flex:none;font-size:15px;font-weight:600}.dnev i{width:4px;height:34px;border-radius:4px;flex:none;background:var(--kc)}.dnev span{min-width:0;line-height:1.25}.dnev b,.dnev small{display:block;overflow:hidden;text-overflow:ellipsis}.dnev b{font-size:16px;font-weight:600}.dnev small{font-size:14px;color:var(--hv-dim);white-space:nowrap}
.dnkh{display:flex;align-items:center;gap:6px}.dnkh h2{flex:1}.app .dnkh .dnb{width:40px;min-height:40px;padding:0}
.dntf{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:14px}.dntf>*{min-width:0}.dntf .b{grid-column:1/-1}.dntf label{display:flex;flex-direction:column;gap:5px;font-size:14px;color:var(--hv-dim)}.dntf label.q{flex-direction:row;align-items:center;gap:10px;font-size:16px;color:var(--hv-text)}.app .dntf .inp{width:100%;box-sizing:border-box;min-height:46px;font-size:16px;color-scheme:dark}.dntf .u{display:flex;gap:10px}.dntf .u .dnb{flex:1}
.app .dnh .dntonne.dzk{background:var(--hv-warm);color:#1C1608;padding:12px 16px;border-radius:22px}.dntonne small{color:inherit!important}.dntonne .dnz>ha-icon{color:inherit}
@media (max-height:860px){.app:not(.narrow) .dnkal .dnmon{--th:41px}}@media (max-height:720px){.app:not(.narrow) .dnkal .dnmon{--th:34px}}.narrow .dnmon{--th:44px}
/* Listen (stehen alle Zettel oben, entfällt die Pinnwand darunter) */
.dnlisten:has(.dnzet.alle)~.dzrest .lscard.board[data-oben]{display:none}
.dnlisten:has(.dnzet.alle)~.dzrest:not(:has(.lscard:not([data-oben]))) .ptitle h1{visibility:hidden}
.dnit{display:flex;align-items:center;gap:13px;width:100%;min-height:48px;text-align:left;font-size:17px;font-weight:500}.dnit i{width:27px;height:27px;flex:none;box-sizing:border-box;border-radius:50%;border:2px solid rgba(255,255,255,.7);display:grid;place-items:center}.dnit i ha-icon{--mdc-icon-size:18px;color:#0C2418;opacity:0}.dnit.ab i{background:var(--hv-ok);border-color:var(--hv-ok)}.dnit.ab ha-icon{opacity:1}.dnit.ab span{text-decoration:line-through;opacity:.7}.dnit span{flex:1;min-width:0;overflow-wrap:anywhere}.dnit small{flex:none;max-width:45%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:15px;color:var(--hv-dim)}.dnit small.spaet{color:#FFB59E}
.app .dnh .lsadd{margin:14px 0 6px}
.dnzet{position:absolute;z-index:2;right:36px;bottom:26px;display:flex;gap:18px;align-items:flex-end;justify-content:flex-end;max-width:calc(100% - 470px)}.dnzn{position:relative;flex:none;width:152px;min-height:120px;box-sizing:border-box;padding:18px 15px 12px;border-radius:6px 6px 22px 6px;background:var(--nc);color:#241C06;transform:rotate(var(--nr));box-shadow:0 18px 30px rgba(5,6,18,.45);display:flex;flex-direction:column;justify-content:space-between;gap:8px;font-size:16px;line-height:1.3}
.dnzn::before{content:"";position:absolute;left:50%;top:-7px;width:16px;height:16px;margin-left:-8px;border-radius:50%;background:#E4553F;box-shadow:inset -3px -3px 5px rgba(0,0,0,.25),0 4px 6px rgba(5,6,18,.4)}.dnzn b{padding-right:16px;font-weight:600;overflow-wrap:anywhere;display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden}.dnzn small{font-size:14px}.dnzn button{position:absolute;right:2px;top:2px;width:36px;height:36px;display:grid;place-items:center;border-radius:50%;opacity:.6}.dnzn button[data-armed]{opacity:1;background:#E5484D;color:#fff}.dnzn button ha-icon{--mdc-icon-size:18px}
.app:not(.narrow) .dnzk{position:absolute;z-index:3;right:36px;top:100px;width:340px}
.app:is(.narrow,.f-hoch) .dnzet{position:relative;inset:auto;max-width:none;justify-content:center;gap:14px;padding:4px 0 6px}.app:is(.narrow,.f-hoch) .dnzn{flex:1 1 0;width:auto;max-width:180px;min-height:92px;font-size:15px}
`);

/* =============================== Musik =============================== */
const spieltGerade = (st) => !!st && st.state === "playing";
/** Bild zum Player auf der Bühne: „musik“, wenn der Player in diesem Raum steht, sonst dessen Raum aus der Nähe */
function musikBild(p, haus) {
  const L = p._layout, r = stageOf(p._hass, L), M = ansicht(L, "musik"), hier = M && M.raeume.map((x) => raumBereich(L, x.id)).filter(Boolean);
  if (M && (!r || !r.area || !hier.length || hier.includes(r.area))) return { key: "musik", a: M, fok: { ...mitte((M.punkte || []).find((x) => x.art === "lautsprecher") || { x: M.w / 2, y: M.h / 2 }, M), zh: 1.9 } };
  const b = r && r.area ? raumBild(p, haus, r.area) : null;
  return b || (M ? { key: "musik", a: M, fok: { x: 0.5, y: 0.5 } } : null);
}
/** Lautsprecher im Bild; ohne Angabe die Mitte des Raums */
const lautsprecher = (b) => { const l = (b.a.punkte || []).filter((x) => x.art === "lautsprecher"); return l.length ? l : [{ x: b.fok.x * b.a.w, y: b.fok.y * b.a.h }]; };
function musik3d(p, haus) {
  const h = p._hass, L = p._layout, eng = p._isNarrow, b = musikBild(p, haus);
  if (!b || !msMusic(h, L).length) return "";
  useCss(STIL);
  const tv = msPlayers(h, L).filter((r) => r.kind === "tv"), LS = lautsprecher(b);
  const ringe = `<div class="dnringe aus" data-u="dnmus" data-neu="musik" data-key="${esc(b.key)}">${LS.flatMap((x) => [0, 1, 2].map(() => `<span class="dnring" style="--x:${((x.x / b.a.w) * 100).toFixed(2)}%;--y:${((x.y / b.a.h) * 100).toFixed(2)}%;--r:${LS.length > 1 ? 12 : 16}%"></span>`)).join("")}</div>`;
  const unten = LS.reduce((m, x) => (x.y > m.y ? x : m));
  const mit = '<section class="glass dzk dnmitk" data-u="dnmit" data-neu="musik" hidden><h2>Hier mitspielen</h2><div class="dnmit"></div></section>';
  return rahmenHTML(p, { cls: "dnmusik", fok: b.fok, hoehe: 310, breite: [330, 560],
    kopf: kopfHTML(p, "Musik", '<div data-u="dnmuk" data-neu="musik"></div>', (tv.length ? `<button class="dnb" data-u="dntv" data-neu="musik" data-act="dz-runter">${icon("mdi:television")}<span></span></button>` : "") + `${dsOn(h, L) ? `<button class="dnb" data-act="ds-open">${icon("mdi:bullhorn-outline")}<span>Durchsage</span></button>` : ""}<button class="dnb" data-act="ms-pause-all">${icon("mdi:pause")}<span>Alle pausieren</span></button>`),
    bild: buehneHTML(p, b.key, { schilder: true, raum: () => "", unter: ringe, dazu: schildHTML(unten, b.a, { u: "dnmup", ic: "mdi:speaker", f: "#C9B8FF", daten: 'data-neu="musik"' }) }),
    links: stageHTML(),
    rechts: `${eng ? mit : ""}<section class="glass dzk dnfav" data-u="msfavs"><div class="dnkh"><h2>Favoriten</h2><button class="dnb rund" data-act="ms-reload" title="Favoriten neu laden" aria-label="Favoriten neu laden">${icon("mdi:refresh")}</button></div><div class="mstabs" hidden></div><div class="mstgt"></div><div class="msfavs"></div></section>${eng ? "" : mit}` });
}
const musikSeite = (p, bisher) => buehnenSeite(p, "Musik", "Alle Player", bisher, (haus) => musik3d(p, haus));

function updateMusikBild(el, p) {
  const r = stageOf(p._hass, p._layout), an = r && spieltGerade(p._hass.states[r.eid]);
  el.classList.toggle("aus", !an);
  setzeEbene(p, el.closest(".dzst"), "effekt", !!an);
  // Die Musik ist in einen anderen Raum gewechselt: Seite mit dessen Bild neu aufbauen
  const area = r ? r.area || "" : "";
  if (el._area !== undefined && el._area !== area) { p._dirty = true; p._schedule(); }
  el._area = area;
}
const spieler = (p) => msMusic(p._hass, p._layout, false);
function updateMusikKopf(el, p) {
  const l = spieler(p).filter((r) => spieltGerade(p._hass.states[r.eid])), n = new Set(l.map((r) => r.area || r.eid)).size;
  setText(el, null, !n ? "nichts läuft" : `spielt in ${n} ${n === 1 ? "Raum" : "Räumen"}`);
}
function updateMusikSchild(el, p) {
  const h = p._hass, r = stageOf(h, p._layout), st = r && h.states[r.eid], v = st && Number(st.attributes.volume_level);
  el.classList.toggle("weg", !r);
  if (r) setzeSchild(el, { t: r.name, s: !st || ["off", "unavailable", "standby"].includes(st.state) ? "aus" : `${spieltGerade(st) ? "" : "pausiert"}${Number.isFinite(v) ? `${spieltGerade(st) ? "" : ", "}${NF0.format(v * 100)} % laut` : ""}` });
}
function updateMit(el, p) {
  const h = p._hass, rows = spieler(p), r = stageOf(h, p._layout), l = r ? partnersOf(h, rows, r) : [], dabei = r ? (h.states[r.eid].attributes.group_members || []) : [];
  setHidden(el, !l.length);
  if (l.length) setHtml(el.querySelector(".dnmit"), l.slice(0, 8).map((e) => {
    const an = dabei.includes(e);
    return `<button class="${an ? "an" : ""}" data-act="ms-join" data-eid="${esc(r.eid)}" data-m="${esc(e)}" aria-pressed="${an}">${icon("mdi:speaker")}<span><b>${esc((rows.find((x) => x.eid === e) || { name: e }).name)}</b><small>${an ? "spielt mit" : "aus"}</small></span></button>`;
  }).join(""));
}
function updateTv(el, p) {
  const l = msPlayers(p._hass, p._layout, false).filter((r) => r.kind === "tv"), n = l.filter((r) => { const s = p._hass.states[r.eid]; return s && !["off", "standby", "unavailable", "unknown"].includes(s.state); }).length;
  setText(el, "span", l.length === 1 ? `Fernseher ${n ? "an" : "aus"}` : n ? `${n} Fernseher an` : "Fernseher aus");
}

/* =============================== Kalender =============================== */
const WT = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"], KANN_ANLEGEN = 1;
const tagName = (d, jetzt) => { const n = Math.round((midnight(d) - midnight(jetzt)) / 86400000); return n === 0 ? "Heute" : n === 1 ? "Morgen" : d.toLocaleDateString("de-DE", n > 1 && n < 7 ? { weekday: "long" } : { weekday: "short", day: "numeric", month: "long" }); };

function terminHTML(e, tag) {
  const zeit = wholeDay(e, tag) ? "ganzt." : e.start < tag ? `bis ${hm(e.end)}` : hm(e.start);
  return `<div class="dnev" style="--kc:${colorOf(e)}"><time>${zeit}</time><i></i><span><b>${esc(e.title)}</b><small>${esc([e.cal.name, e.where, lastDay(e) > tag ? `bis ${lastDay(e).toLocaleDateString("de-DE", { day: "numeric", month: "numeric" })}` : ""].filter(Boolean).join(", "))}</small></span></div>`;
}
/** Tage mit Terminen untereinander; leer = Text, wenn nichts ansteht; alle = auch Tage ohne Termine */
function agendaHTML(events, von, tage, jetzt, max, alle, leerTxt = "Keine Termine.") {
  let n = 0, html = "";
  for (let i = 0; i < tage && n < max; i++) {
    const d = addDays(von, i), l = onDay(events, d);
    if (!l.length && !alle && i) continue;
    html += `<h3>${esc(tagName(d, jetzt))}</h3>${l.map((e) => terminHTML(e, d)).join("") || `<p class="dnleer">${i ? "–" : "Keine Termine."}</p>`}`;
    n += l.length;
  }
  return html || `<p class="dnleer">${leerTxt}</p>`;
}
function monatHTML(events, R, S, jetzt, tonnenTag) {
  const heute = ymd(jetzt), wahl = ymd(S.sel);
  return `<div class="dnmon">${WT.map((t) => `<span>${t}</span>`).join("")}${Array.from({ length: R.weeks * 7 }, (_, i) => {
    const d = addDays(R.start, i), k = ymd(d), l = onDay(events, d);
    const farben = [...new Set(l.map(colorOf))].slice(0, 3), cls = [d.getMonth() !== S.ref.getMonth() ? "raus" : "", k === heute ? "heute" : "", k === wahl ? "wahl" : "", k === tonnenTag ? "tonne" : ""].filter(Boolean).join(" ");
    return `<button class="${cls}" data-act="kal-day" data-day="${k}" aria-label="${esc(`${d.toLocaleDateString("de-DE", { weekday: "long", day: "numeric", month: "long" })}: ${l.length ? `${l.length} ${l.length === 1 ? "Termin" : "Termine"}` : "keine Termine"}`)}">${d.getDate()}<i>${farben.map((f) => `<u style="--kc:${f}"></u>`).join("")}</i></button>`;
  }).join("")}</div>`;
}
const anlegbar = (h, cals) => cals.filter((c) => c.kind === "event" && Number((h.states[c.eid] || { attributes: {} }).attributes.supported_features) & KANN_ANLEGEN);
/** Formular „Neuer Termin“; Werte stehen in p._dnTermin und überstehen einen Neuaufbau */
function formularHTML(p, cals) {
  const F = p._dnTermin, feld = (k, t, typ, cls = "") => `<label class="${cls}">${t}<input class="inp" type="${typ}" data-dnf="${k}" value="${esc(F[k])}"${k === "titel" ? ' maxlength="120" placeholder="z. B. Zahnarzt"' : ""}></label>`;
  return `<section class="glass dzk" data-u="dntf"><h2>Neuer Termin</h2><div class="dntf">${feld("titel", "Titel", "text", "b")}
    <label class="b">Kalender<select class="inp" data-dnf="eid">${cals.map((c) => `<option value="${esc(c.eid)}"${c.eid === F.eid ? " selected" : ""}>${esc(c.name)}</option>`).join("")}</select></label>
    ${feld("tag", "Tag", "date", F.ganz ? "" : "b")}${F.ganz ? feld("bisTag", "bis", "date") : feld("von", "von", "time") + feld("bis", "bis", "time")}
    <label class="q b"><input type="checkbox" data-dnf="ganz"${F.ganz ? " checked" : ""}>Ganztägig</label>
    <div class="u b"><button class="dnb" data-act="dn-termin" data-k="zu">Abbrechen</button><button class="dnb hell" data-act="dn-termin" data-k="ok">${icon("mdi:check")}Anlegen</button></div></div></section>`;
}
function kalender3d(p) {
  const h = p._hass, L = p._layout, cals = kalCals(h, L), v = ersteAnsicht(L, "kalender", ...aussenWahl(p));
  if (!v || !cals.length) return "";
  useCss(STIL);
  const [key, a] = v, eng = p._isNarrow, jetzt = new Date(), heute = midnight(jetzt), S = kalState(p), art = p._dnKal || "monat", R = kalRange(S.ref);
  if (!(S.sel >= R.start && S.sel < R.end)) S.sel = new Date(S.ref);
  const wo = monday(S.sel), [von, bis] = art === "liste" ? [heute, addDays(heute, 60)] : art === "woche" ? [wo, addDays(wo, 7)] : [R.start, addDays(R.end, 7)];
  const { events, loading } = rangeEvents(p, cals, von, bis), W = termSummary(h, L).waste, tonnenTag = W ? ymd(addDays(heute, W.day)) : "";
  const kannNeu = anlegbar(h, cals), seg = segHTML([["monat", "Monat"], ["woche", "Woche"], ["liste", "Liste"]].map(([k, t]) => [`data-act="dn-kal" data-m="${k}"`, t, k === art]), "Ansicht");
  const neu = kannNeu.length ? `<button class="dnb hell rund" data-act="dn-termin" data-k="neu" title="Termin anlegen" aria-label="Termin anlegen">${icon("mdi:plus")}</button>` : "";
  const schritt = (d, t) => `<button class="dnb rund" ${art === "woche" ? `data-act="dn-kal" data-d="${d * 7}"` : `data-act="kal-shift" data-d="${d}"`} aria-label="${t}">${icon(d < 0 ? "mdi:chevron-left" : "mdi:chevron-right")}</button>`;
  const titel = art === "woche" ? `${wo.getDate()}.${wo.getMonth() + 1}. bis ${addDays(wo, 6).getDate()}.${addDays(wo, 6).getMonth() + 1}.` : S.ref.toLocaleDateString("de-DE", { month: "long", ...(S.ref.getFullYear() !== jetzt.getFullYear() ? { year: "numeric" } : {}) });
  const kopfK = `<div class="dnkh"><h2>${esc(titel)}</h2>${ymd(S.sel) !== ymd(heute) ? '<button class="dnb" style="width:auto;padding:0 14px" data-act="kal-today">Heute</button>' : ""}${schritt(-1, "zurück")}${schritt(1, "weiter")}</div>`;
  const inhalt = loading && !events.length ? '<p class="dnleer">Lade Termine …</p>' : art === "woche" ? agendaHTML(events, wo, 7, jetzt, 99, true) : art === "liste" ? agendaHTML(events, heute, 60, jetzt, 40, false, "In den nächsten 60 Tagen steht nichts an.") : agendaHTML(events, S.sel, 14, jetzt, eng ? 6 : 12, false);
  const agenda = `<section class="glass dzk fuellt dnag">${art === "woche" ? kopfK : ""}<div class="dnlst">${inhalt}</div></section>`;
  const monat = art === "monat" ? `<section class="glass dzk">${kopfK}${monatHTML(events, R, S, jetzt, tonnenTag)}</section>` : "";
  const form = p._dnTermin && kannNeu.length ? formularHTML(p, kannNeu) : "";
  const erste = (a.tonnen || [])[0], tx = (a.punkte || []).find((x) => x.art === "tor" && /tonne/i.test(x.name)) || (erste ? { x: erste.ebene.x + erste.ebene.w / 2, y: erste.ebene.y } : null);
  const tonnen = tx ? schildHTML(tx, a, { u: "dnton", ic: "mdi:trash-can", f: "var(--hv-warm)", cls: "weg", daten: 'data-neu="termine takt"' }) : "";
  return rahmenHTML(p, { cls: "dnkal", breite: [330, gross(p) ? 460 : 424], hoehe: 290, fok: tx ? { ...mitte(tx, a), zh: 1.8 } : { x: 0.5, y: 0.5, zh: key === "handy" ? 1 : 1.6 },
    kopf: kopfHTML(p, "Kalender", `<div class="date"></div>${eng ? "" : '<div class="clock"></div>'}`, seg + neu),
    bild: buehneHTML(p, key, { schilder: true, raum: () => "", dazu: tonnen }),
    oben: eng ? `<div style="display:flex;gap:8px"><div style="flex:1;min-width:0;display:flex">${seg}</div>${neu}</div>` : "",
    rechts: form || `${eng ? '<section class="glass dzk dntonne" data-u="dnabf" data-neu="termine takt" hidden></section>' : ""}${eng ? agenda + monat : monat + agenda}` });
}
const kalenderSeite = (p, bisher) => buehnenSeite(p, "Kalender", "Alle Termine", bisher, () => kalender3d(p));

const abfuhr = (p) => { const w = termSummary(p._hass, p._layout).waste; return w ? { ...w, t: w.day ? "Morgen raus" : "Heute Abfuhr", s: w.titles.join(", ") } : null; };
function updateTonnen(el, p) {
  const w = abfuhr(p), st = el.closest(".dzst"), a = ansicht(p._layout, st.dataset.ansicht), gezeigt = zeigeTonnen(p, st);
  el.classList.toggle("weg", !gezeigt.length);
  if (!gezeigt.length) return;
  // Schild über der Mitte der Tonnen, die gerade dastehen
  const x = gezeigt.reduce((s, e) => s + e.x + e.w / 2, 0) / gezeigt.length, y = Math.min(...gezeigt.map((e) => e.y));
  el.style.setProperty("--x", `${((x / a.w) * 100).toFixed(2)}%`); el.style.setProperty("--y", `${((y / a.h) * 100).toFixed(2)}%`);
  setzeSchild(el, { t: w.t, s: w.s });
}
function updateAbfuhr(el, p) {
  const w = abfuhr(p);
  setHidden(el, !w);
  if (w) setHtml(el, `<div class="dnz" style="min-height:0">${icon("mdi:trash-can")}<span><b>${esc(w.t)}</b><small>${esc(w.s)}</small></span></div>`);
}
function updateFormular(el, p) {
  if (el._verdrahtet) return;
  el._verdrahtet = true;
  const merke = (e) => {
    const k = e.target.dataset && e.target.dataset.dnf;
    if (!k || !p._dnTermin) return;
    p._dnTermin[k] = k === "ganz" ? e.target.checked : e.target.value;
    if (k === "ganz") { p._dirty = true; p._schedule(); }
  };
  el.addEventListener("input", merke); el.addEventListener("change", merke);
}
/** Termin anlegen über den Dienst calendar.create_event */
async function terminAnlegen(p) {
  const F = p._dnTermin, titel = String(F.titel || "").trim();
  if (!titel) { p._toast("Bitte einen Titel eingeben"); return; }
  if (!/^\d{4}-\d\d-\d\d$/.test(F.tag)) { p._toast("Bitte einen Tag wählen"); return; }
  let zeit;
  if (F.ganz) {
    const [j, m, t] = (F.bisTag && F.bisTag >= F.tag ? F.bisTag : F.tag).split("-").map(Number);
    zeit = { start_date: F.tag, end_date: ymd(new Date(j, m - 1, t + 1)) };  // Ende zählt nicht mehr dazu
  } else {
    if (!F.von || !F.bis || F.bis <= F.von) { p._toast("Das Ende muss nach dem Beginn liegen"); return; }
    zeit = { start_date_time: `${F.tag} ${F.von}:00`, end_date_time: `${F.tag} ${F.bis}:00` };
  }
  if (!(await p._call("calendar", "create_event", { entity_id: F.eid, summary: titel, ...zeit }))) return;
  p._dnTermin = null; kalLeeren(); p._toast("Termin angelegt"); p._dirty = true; p._schedule();
}
function kalenderAktion(p, act, t) {
  const S = kalState(p);
  if (act === "dn-termin") {
    const k = t.dataset.k;
    if (k === "ok") { terminAnlegen(p); return; }
    const c = anlegbar(p._hass, kalCals(p._hass, p._layout))[0], std = String(Math.min(22, new Date().getHours() + 1)).padStart(2, "0");
    p._dnTermin = k === "neu" && c ? { titel: "", eid: c.eid, tag: ymd(S.sel), bisTag: ymd(S.sel), von: `${std}:00`, bis: `${String(Number(std) + 1).padStart(2, "0")}:00`, ganz: false } : null;
  } else if (t.dataset.m) p._dnKal = t.dataset.m;
  else { S.sel = addDays(S.sel, Number(t.dataset.d) || 0); S.ref = new Date(S.sel.getFullYear(), S.sel.getMonth(), 1); }
  p._dirty = true; p._schedule();
}

/* =============================== Listen =============================== */
const wahlListe = (p) => { const l = lsLists(p._hass, p._layout).filter((x) => x.kind !== "board"); return l.find((x) => x.eid === p._dnListe) || l[0] || null; };
const bretter = (p) => lsLists(p._hass, p._layout).filter((x) => x.kind === "board");
/** Bild der Listen: eigene Ansicht des Pakets oder die Küche aus der Nähe */
function kuechenBild(p, haus) {
  const kue = (haus.nah && Object.keys(haus.nah).find((k) => /kueche|kitchen/.test(k))) || "";
  return ersteAnsicht(p._layout, "listen", kue && `nah:${kue}`);
}
/** Umschalter „Listen | Essensplan“ auf der Bühne */
const teilSeg = (p) => { const l = esSeg(p); return l.length ? segHTML(l, "Teil der Seite") : ""; };
function listen3d(p, haus) {
  const h = p._hass, L = p._layout, eng = p._isNarrow, alle = lsLists(h, L).filter((x) => x.kind !== "board"), l = wahlListe(p), B = bretter(p)[0];
  const v = kuechenBild(p, haus), teil = teilSeg(p);
  if (!v || !(l || B)) return "";
  useCss(STIL);
  const [key, a] = v, korb = (a.punkte || []).find((x) => x.art === "korb"), can = B ? addHTML(h, B) : "";
  const seg = alle.length > 1 ? segHTML(alle.slice(0, 6).map((x) => [`data-act="dn-liste" data-eid="${esc(x.eid)}"`, esc(x.name), l && x.eid === l.eid]), "Liste") : "";
  const zettel = can ? `<button class="dnb hell${eng ? "" : " rund"}" data-act="dn-zettel" title="Zettel anpinnen" aria-label="Zettel anpinnen" aria-expanded="${!!p._dnZettel}">${icon("mdi:note-plus-outline")}${eng ? "Zettel" : ""}</button>` : "";
  const karte = l ? `<section class="glass dzk fuellt" data-u="dnliste" data-neu="listen" data-eid="${esc(l.eid)}"><h2>${esc(l.name)}<small></small></h2>${addHTML(h, l)}<div class="dnlst"></div></section>` : "";
  const schild = korb && l ? schildHTML(korb, a, { u: "dnkorb", ic: l.kind === "shop" ? "mdi:basket" : "mdi:check-circle-outline", f: "var(--hv-ok)", daten: `data-neu="listen" data-eid="${esc(l.eid)}"`, attr: `data-act="ls-clear" data-confirm="1" data-eid="${esc(l.eid)}"` }) : "";
  const neu = p._dnZettel && can ? `<section class="glass dzk dnzk"><h2>Neuer Zettel</h2>${can}</section>` : "";
  return rahmenHTML(p, { cls: "dnlisten", breite: [370, 334], hoehe: 290, fok: korb ? { ...mitte(korb, a), zh: 1.9 } : { x: 0.45, y: 0.5, zh: 1.9 },
    kopf: kopfHTML(p, "Listen", '<div data-u="dnlsk" data-neu="listen"></div>', teil + seg + zettel),
    bild: buehneHTML(p, key, { schilder: true, raum: () => "", dazu: schild }),
    oben: `${eng ? teil : ""}${eng && (seg || zettel) ? `<div style="display:flex;gap:8px"><div style="flex:1;min-width:0;display:flex">${seg}</div>${zettel}</div>` : ""}${neu}${B ? `<div class="dnzet" data-u="dnzet" data-neu="listen" data-eid="${esc(B.eid)}"></div>` : ""}`,
    links: karte });
}
/** Die oben gezeigte Liste entfällt darunter, außer dort lässt sich mehr tun (Erledigte entfernen, wenn das Bild keinen Korb hat);
 *  die Pinnwand bekommt data-oben, updateZettel blendet sie aus, solange oben alle Zettel Platz haben */
function listenSeite(p, bisher) {
  let oben = {};
  return buehnenSeite(p, "Listen", "Alle Listen", () => bisher(oben), (haus) => {
    const html = listen3d(p, haus), l = wahlListe(p), B = bretter(p)[0];
    if (html) oben = { liste: l && html.includes('data-u="dnkorb"') ? l.eid : "", brett: B ? B.eid : "" };
    return html;
  });
}

function essenSeite(p, bisher) {
  let oben = false;
  return buehnenSeite(p, "Essensplan", "Gerichte", () => bisher(oben), (haus) => {
    const v = kuechenBild(p, haus);
    if (!v) return "";
    useCss(STIL);
    oben = true;
    const teil = teilSeg(p);
    return rahmenHTML(p, { cls: "dnessen", breite: [430, 400], hoehe: 240, fok: { x: 0.45, y: 0.5, zh: 1.9 }, kopf: kopfHTML(p, "Essensplan", "", teil),
      bild: buehneHTML(p, v[0], { schilder: true, raum: () => "" }), oben: p._isNarrow ? teil : "", links: esPlanHTML("dzk fuellt"), rechts: ideenHTML(p, "dzk fuellt") });
  });
}

const ERLEDIGT_MAX = 6;  // so viele abgehakte Einträge stehen noch unter den offenen; beim Einkauf alle, bis der Korb geleert wird
function updateListe(el, p) {
  const eid = el.dataset.eid, items = lsItems(p._hass, eid), l = wahlListe(p);
  setText(el, "h2 small", items === null ? "" : `${openOf(items).length} offen`);
  const zeile = (it, ab) => { const d = dueText(it.due), s = ab ? "" : [it.description, d.t].filter(Boolean).join(", "); return `<button class="dnit${ab ? " ab" : ""}" data-act="${ab ? "ls-undo" : "ls-done"}" data-eid="${esc(eid)}" data-uid="${esc(it.uid)}" aria-label="${ab ? "Wieder öffnen" : "Abhaken"}: ${esc(it.summary)}"><i>${icon("mdi:check")}</i><span>${esc(it.summary)}</span>${s ? `<small class="${d.late ? "spaet" : ""}">${esc(s)}</small>` : ""}</button>`; };
  setHtml(el.querySelector(".dnlst"), items === null ? '<p class="dnleer">Lade …</p>'
    : openOf(items).map((x) => zeile(x, false)).join("") + doneOf(items).slice(l && l.kind === "shop" ? 0 : -ERLEDIGT_MAX).reverse().map((x) => zeile(x, true)).join("") || `<p class="dnleer">${l && l.kind === "shop" ? "Nichts zu kaufen." : "Alles erledigt."}</p>`);
}
function updateListenKopf(el, p) {
  const l = wahlListe(p), items = l && lsItems(p._hass, l.eid), n = bretter(p).reduce((s, b) => s + openOf(lsItems(p._hass, b.eid)).length, 0);
  setHtml(el, [items ? `${openOf(items).length} offen` : "", n ? `${n} ${n === 1 ? "Zettel" : "Zettel"}` : ""].filter(Boolean).join(p._isNarrow ? ", " : "<br>"));
}
function updateKorb(el, p) {
  const n = doneOf(lsItems(p._hass, el.dataset.eid)).length, shop = (wahlListe(p) || {}).kind === "shop";
  el.classList.toggle("weg", !n);
  setzeSchild(el, { t: shop ? `${n} im Korb` : `${n} erledigt`, s: p._isNarrow ? "" : shop ? "Tippen leert ihn" : "Tippen räumt auf" });
}
function updateZettel(el, p) {
  const h = p._hass, eid = el.dataset.eid, l = openOf(lsItems(h, eid)), n = p._isNarrow ? 2 : gross(p) ? 5 : 3, kann = Number((h.states[eid] || { attributes: {} }).attributes.supported_features) & 2;
  el.classList.toggle("alle", l.length <= n);
  setHtml(el, l.slice(0, n).map((it, i) => `<div class="dnzn" style="--nc:${NOTE[i % NOTE.length]};--nr:${[-3, 2, -2, 3, -1][i % 5]}deg"><b>${esc(it.summary)}</b><small>${esc(it.description || dueText(it.due).t || "")}</small>${kann ? `<button data-act="ls-del" data-confirm="1" data-eid="${esc(eid)}" data-uid="${esc(it.uid)}" aria-label="Zettel entfernen: ${esc(it.summary)}">${icon("mdi:close")}</button>` : ""}</div>`).join(""));
}

/** Knöpfe dieser Seiten (dn-kal, dn-termin, dn-liste, dn-zettel); false, wenn der Knopf nicht hierher gehört */
function alltagAktion(p, act, t) {
  if (act === "dn-kal" || act === "dn-termin") { kalenderAktion(p, act, t); return true; }
  if (act === "dn-liste") p._dnListe = t.dataset.eid; else if (act === "dn-zettel") p._dnZettel = !p._dnZettel; else return false;
  p._dirty = true; p._schedule();
  if (p._dnZettel && act === "dn-zettel") setTimeout(() => { const i = p.shadowRoot.querySelector(".dnzk input"); if (i) i.focus(); }, 300);
  return true;
}

const ms = (el, p) => spieler(p).map((r) => r.eid), liste = (el) => [el.dataset.eid], kal = (el, p) => termWatch(p._hass, p._layout);
const DN_ALLTAG_UPD = {
  dnmus: { watch: ms, run: updateMusikBild },
  dnmuk: { watch: ms, run: updateMusikKopf },
  dnmup: { watch: ms, run: updateMusikSchild },
  dnmit: { watch: ms, run: updateMit },
  dntv: { watch: (el, p) => msPlayers(p._hass, p._layout, false).map((r) => r.eid), run: updateTv },
  dnton: { watch: kal, run: updateTonnen },
  dnabf: { watch: kal, run: updateAbfuhr },
  dntf: { watch: () => [], run: updateFormular },
  dnliste: { watch: liste, run: updateListe },
  dnlsk: { watch: () => [], run: updateListenKopf },
  dnkorb: { watch: liste, run: updateKorb },
  dnzet: { watch: liste, run: updateZettel },
};

export { alltagAktion, DN_ALLTAG_UPD, essenSeite, kalenderSeite, listenSeite, musikSeite };
