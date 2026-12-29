/* Haus Visualisierung – Pflege, Alarme, Automationen und Einstellungen im Design „3D-Haus“, jede Seite mit einem Bild aus dem
 * Hauspaket: Pflege = Technikraum bzw. Etage mit Schildern an Geräten und schwachen Batterien; Alarme = Haus nach Tageszeit und Wetter, das
 * betroffene Fenster leuchtet; Automationen = Haus im Tageslauf (links Tag, rechts Nacht) mit Zeitleiste; Einstellungen =
 * gestapelte Etagen über „Etagen & Bereiche“ und eine Suche. Aktionen und Daten wie auf den bisherigen Seiten darunter. */

import { entName, esc, HOUSE_MODES, icon, MODE_NAME, NF0, num, setHtml, setText } from "./grundlagen.js";
import { autoItems } from "./automationen.js";
import { ansicht, buehneHTML, setzeBild } from "./buehne.js";
import { designOf } from "./design.js";
import { alltagAktion } from "./design-alltag.js";
import { fachStil, punktEntitaeten } from "./design-fachseiten.js";
import { buehnenSeite, ersteAnsicht, kopfHTML, mitte, raeumeVon, rahmenHTML, rahmenStil, schildHTML, segHTML, setzeSchild } from "./design-rahmen.js";
import { etageVon } from "./design-seiten.js";
import { secIndex } from "./einstellungen.js";
import { paketDa, paketHaus, paketLaden, raumBereich } from "./hauspaket.js";
import { lsItems, openOf, shopList } from "./listen.js";
import { LV_MODES, ventMode } from "./lueftung.js";
import { energySoc } from "./solar.js";
import { defCss, useCss } from "./stile.js";
import { ALARMO_TXT, ALARMS, alertWatch, clockOf, curMode, dayOf, durTxt, evalAlertsAll, LEVEL_ICON, sinceTs, statusTxt } from "./warnungen.js";
import { doneFrage, maintList, statusTxt as faelligTxt } from "./wartung.js";

const STIL = defCss("design-haus", `
/* Pflege */
.dnz>.dnro{position:relative;width:50px;height:50px;flex:none;display:grid;place-items:center;color:var(--f)}.dnro svg{position:absolute;inset:0}.dnro circle{fill:none;stroke-width:5}.dnro circle:first-child{stroke:var(--hv-surface-2)}.dnro circle+circle{stroke:var(--f);stroke-linecap:round}.dnro ha-icon{--mdc-icon-size:22px}
.dnpflege .dnz{min-height:62px}.dnpflege .dnz small{white-space:nowrap}.narrow .dnpflege .dnseg button{padding:0 9px;gap:5px}
.dnbt{display:flex;align-items:center;gap:12px;width:100%;min-height:48px;text-align:left}.dnbt span{flex:1;min-width:0;line-height:1.25}.dnbt b,.dnbt small{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.dnbt b{font-size:16px;font-weight:600}.dnbt small{font-size:14px;color:var(--hv-dim)}.dnbt u{width:74px;height:8px;flex:none;border-radius:9px;background:var(--hv-surface-2);overflow:hidden}.dnbt u i{display:block;height:100%;border-radius:9px;background:var(--f)}.dnbt em{width:48px;flex:none;text-align:right;font-style:normal;font-size:16px;font-weight:600}
/* Alarme */
.dnglut{position:absolute;left:var(--x);top:var(--y);width:var(--gr,19%);aspect-ratio:1;transform:translate(-50%,-50%);border-radius:50%;mix-blend-mode:screen;pointer-events:none;background:radial-gradient(circle,rgba(255,110,70,.85),rgba(255,110,70,.28) 38%,rgba(255,110,70,0) 70%);animation:dnpuls 2.4s ease-in-out infinite}.dnglut.ruhig{animation:none;opacity:.25}.dnglut.weg{display:none}@keyframes dnpuls{50%{opacity:.35}}
/* Am hellen Tag ginge aufhellendes Leuchten auf der Fassade unter */
.dzst:is([data-zeit=tag],[data-zeit=morgen]) .dnglut{mix-blend-mode:normal}
@media (prefers-reduced-motion:reduce){.dnglut{animation:none}}
.dnrand{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}.dnrand polygon{fill:none;stroke:var(--hv-alert);stroke-width:3;stroke-linejoin:round;vector-effect:non-scaling-stroke}
.dnalk .kopf{display:flex;align-items:center;gap:14px}.dnalk .kopf>span:first-child{width:54px;height:54px;flex:none;border-radius:50%;display:grid;place-items:center;background:var(--f);color:#2A0B05}.dnalk .kopf>span:first-child ha-icon{--mdc-icon-size:28px}.dnalk .kopf>span:last-child{min-width:0;line-height:1.25}.dnalk .kopf b{display:block;font-size:20px;font-weight:600;letter-spacing:-.4px}.dnalk .kopf small{font-size:15px;color:var(--hv-dim)}
.dnalk p{margin:14px 0 0;font-size:16px;line-height:1.45}.dnalk .kn{display:flex;gap:8px;margin-top:16px}.dnalk .kn .dnb{flex:1}.dnalk .mehr{display:flex;flex-direction:column;margin-top:10px;padding-top:6px;border-top:1px solid var(--hv-line)}.dnalk .mehr .dnz{min-height:44px}
.dnmod{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px;margin-top:12px}.dnmod button{min-height:62px;border-radius:18px;background:var(--hv-surface-2);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;font-size:14px;font-weight:600}.dnmod button.an{background:#fff;color:#15162A}.dnmod ha-icon{--mdc-icon-size:22px}.dnmod span{max-width:100%;overflow:hidden;text-overflow:ellipsis}
/* Doppelt: Hausmodus, Reiter und „Neue Automation“ stehen oben */
.dnalarm~.dzrest .ptitle .altabs,.dnalarm:has([data-u=dnmodus])~.dzrest .hmcard,.dnauto~.dzrest .ptitle [data-act=auto-form]{display:none}
/* Automationen */
.app .dzst>.dnzeit{left:0;top:0;width:100%;height:100%;opacity:0;transition:opacity .5s}.app .dzst>.dnzeit.da{opacity:1}.dnzeit.abend{-webkit-mask-image:linear-gradient(100deg,transparent 28%,#000 42%);mask-image:linear-gradient(100deg,transparent 28%,#000 42%)}.dnzeit.nacht{-webkit-mask-image:linear-gradient(100deg,transparent 56%,#000 70%);mask-image:linear-gradient(100deg,transparent 56%,#000 70%)}
.narrow .dnzeit.abend{-webkit-mask-image:linear-gradient(100deg,transparent 36%,#000 48%);mask-image:linear-gradient(100deg,transparent 36%,#000 48%)}.narrow .dnzeit.nacht{-webkit-mask-image:linear-gradient(100deg,transparent 56%,#000 68%);mask-image:linear-gradient(100deg,transparent 56%,#000 68%)}
.app .dnauto .auto,.app .dnauto .dzro,.app .dnauto .licht{display:none}
.dnzl{position:relative;height:86px;padding:0!important;overflow:visible!important}.dnzl .bahn{position:absolute;left:28px;right:28px;top:36px;height:6px;border-radius:9px;background:linear-gradient(90deg,#2E3A78,#8A6BC8 24%,#FFB37A 31%,#BFE3FF 40%,#8CC8FF 60%,#FFB37A 72%,#8A6BC8 80%,#2E3A78)}.dnzl .bahn>*{position:absolute;left:var(--x)}
.dnzl button{top:3px;transform:translate(-50%,-50%);width:38px;height:38px;border-radius:50%;display:grid;place-items:center;background:#fff;color:#15162A;box-shadow:0 6px 16px rgba(5,6,18,.4)}.dnzl button ha-icon{--mdc-icon-size:21px}.dnzl button.aus{opacity:.5}.dnzl small{top:26px;transform:translateX(-50%);font-size:14px;font-weight:600;white-space:nowrap}
.dnzl .jetzt{top:-48px;height:66px;width:3px;margin-left:-1px;border-radius:3px;background:var(--hv-alert)}.dnzl .jetzt b{position:absolute;left:50%;top:-22px;transform:translateX(-50%);padding:3px 10px;border-radius:99px;background:var(--hv-alert);color:#2A0B05;font-size:14px;font-weight:600;white-space:nowrap}
.app:not(.narrow) .dnauto>.dnzl{position:absolute;z-index:2;left:36px;right:444px;bottom:104px}.narrow .dnzl{height:78px}
.app.f-hoch .dnauto>.dnzl{position:relative;inset:auto}
.dnauz{display:flex;align-items:center;gap:13px;min-height:60px}.dnauz>.ic{width:42px;height:42px;flex:none;border-radius:50%;display:grid;place-items:center;background:var(--hv-surface-2);color:var(--f)}.dnauz>.ic ha-icon{--mdc-icon-size:22px}.dnauz>.tx{flex:1;min-width:0;line-height:1.28}.dnauz b,.dnauz small{display:block;overflow:hidden;text-overflow:ellipsis}.dnauz b{font-size:16px;font-weight:600}.dnauz small{font-size:14px;color:var(--hv-dim);white-space:nowrap}.dnauz.aus>.ic,.dnauz.aus>.tx{opacity:.6}
/* Einstellungen */
.dnst{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(280px,1fr);gap:14px 20px;align-items:center;margin-bottom:14px}.dnst{overflow-x:clip}.dnstb{position:relative;padding:6px 0 10px}.dnsf{position:relative;opacity:.42;transition:opacity .4s,transform .4s;pointer-events:none}.dnsf+.dnsf{margin-top:-42%}.dnsf.an{opacity:1;transform:translateX(3%);z-index:5!important}.dnsf .dzst{width:100%}.dnsf .dzst>.grund{filter:brightness(1.1)}
.dnsf svg{position:absolute;inset:0;width:100%;height:100%}.dnsf polygon{fill:transparent;pointer-events:all;cursor:pointer}.dnsf.an polygon.an{fill:rgba(255,255,255,.14)}
.dnstb>.dnb{position:absolute;z-index:9;left:0;transform:translateY(-50%);min-height:44px;padding:0 16px}.dnstb>.dnb.an{background:#fff;color:#15162A}
.app .dnst .dzk{padding:18px 20px 12px;border-radius:28px}.dnst .dnz{min-height:54px}.dnst .dnz.weg{opacity:.55}.dnst p{margin:10px 0 0;font-size:15px;line-height:1.45;color:var(--hv-dim)}.dnst .dnfu{display:flex;gap:8px;margin:12px 0 6px;flex-wrap:wrap}.dnst .dnfu .dnb{flex:1 1 auto}
.dnsu{position:relative}.dnsu label{display:flex;align-items:center;gap:9px;min-height:46px;padding:0 18px 0 14px;border-radius:99px;background:var(--hv-glass);box-shadow:inset 0 0 0 1px var(--hv-line)}.dnsu label ha-icon{--mdc-icon-size:21px;color:var(--hv-dim)}.dnsu input{width:190px;min-width:0;border:0;background:none;color:inherit;font:inherit;font-size:16px;outline:none}.dnsu input::placeholder{color:var(--hv-dim)}.dnsu label:focus-within{box-shadow:inset 0 0 0 2px #fff}
.dnsu>div{position:absolute;z-index:30;right:0;top:54px;width:320px;max-height:420px;overflow:auto;padding:8px;border-radius:22px;background:var(--dz-fest);box-shadow:inset 0 0 0 1px var(--hv-line),0 18px 50px rgba(5,6,18,.5)}.dnsu>div[hidden]{display:none}.dnsu>div button{display:block;width:100%;padding:10px 14px;border-radius:14px;text-align:left;line-height:1.3}.dnsu>div button:hover,.dnsu>div button:focus-visible{background:var(--hv-surface-2)}.dnsu>div b{display:block;font-size:16px;font-weight:600}.dnsu>div small{font-size:14px;color:var(--hv-dim)}.dnsu>div p{margin:8px 12px;font-size:15px;color:var(--hv-dim)}
.app.f-mittel .dnst,.narrow .dnst{grid-template-columns:minmax(0,1fr)}.narrow .dnsu{flex:1 0 100%}.narrow .dnsu>div{left:0;right:0;width:auto}.narrow .dnsu input{width:100%}
`);

const FARBE = { due: "var(--hv-alert)", soon: "var(--hv-warm)", ok: "var(--hv-ok)" };
const ringSVG = (anteil, ic) => `<span class="dnro"><svg viewBox="0 0 50 50" aria-hidden="true"><circle cx="25" cy="25" r="22"/><circle cx="25" cy="25" r="22" pathLength="100" stroke-dasharray="${(Math.max(0.02, Math.min(1, anteil)) * 100).toFixed(1)} 200" transform="rotate(-90 25 25)"/></svg>${icon(ic)}</span>`;

/** Mitte der Fläche eines Raums außen (sein Fenster); x/y wäre die Stelle des Raumschilds neben dem Haus */
function stelle(r) {
  const f = (r.flaechen || [])[0], m = (i) => f.reduce((s, q) => s + q[i], 0) / f.length;
  return f ? { x: m(0), y: m(1) } : r;
}

/* =============================== Pflege =============================== */
/** Gerät im Technikraum zu einer Aufgabe, nach dem Titel */
const GERAET = [["lueftung", /lüft|luft|cw300/i], ["speicher", /speicher|boiler|anode|warmwasser|wasser/i], ["heizung", /heiz|therme|brenner|kessel|wärmepumpe|kamin/i], ["akku", /hausakku|solarakku|akku|batteriespeicher/i], ["melder", /rauch|melder/i]];
const geraetZu = (t) => (t.cw ? "lueftung" : t.vs ? "" : (GERAET.find(([, re]) => re.test(t.title)) || [""])[0]);
const GERAET_BILD = { lueftung: ["mdi:air-filter", "Lüftung"], speicher: ["mdi:water-boiler", "Speicher"], heizung: ["mdi:fire", "Heizung"], akku: ["mdi:home-battery", "Hausakku"] };
const kurz = (i) => faelligTxt(i).split(" · ")[0];
const schwach = (p) => { const B = p._battLists(); return [...B.crit.map((b) => ({ ...b, krit: true })), ...B.low]; };
/** Zeile an einem Gerät: die dringendste Wartung, sonst was das Gerät gerade meldet; null = Schild weglassen */
function geraetStand(p, art) {
  const h = p._hass, i = maintList(p._layout, h).find((x) => geraetZu(x.t) === art), m = p._model;
  if (i && i.status !== "ok") return { s: i.status === "due" ? "Wartung fällig" : kurz(i), f: FARBE[i.status] };
  if (art === "speicher" && m.heizung && m.heizung.tank.length) { const t = num(h.states[m.heizung.tank[0]]); if (t !== null) return { s: `oben ${NF0.format(t)}°`, f: FARBE.ok }; }
  if (art === "akku" && m.energy && m.energy.bats.length) { const v = energySoc(h, m.energy); if (v !== null) return { s: `${NF0.format(v)} % geladen`, f: FARBE.ok }; }
  if (art === "lueftung" && m.lueftung) { const M = ventMode(h, m.lueftung, p._layout); if (M && M.cur) return { s: LV_MODES[M.cur] || M.cur, f: FARBE.ok }; }
  return i ? { s: kurz(i), f: FARBE.ok } : null;
}
function pflege3d(p, haus) {
  const L = p._layout, T = ansicht(L, "pflege"), B = p._battLists(), A = maintList(L, p._hass);
  if (!A.length && !B.list.length) return "";
  useCss(STIL);
  const raumIds = T ? T.raeume.map((r) => r.id) : [], technik = haus.etagen.find((e) => e.raeume.some((r) => raumIds.includes(r.id)));
  const zu = schwach(p), offen = A.filter((i) => i.status !== "ok");
  const inEtage = (e) => { const s = new Set(e.raeume.map((r) => raumBereich(L, r.id)).filter(Boolean)); return zu.filter((b) => s.has(b.areaId)); };
  const zahl = (e) => inEtage(e).length + (e === technik ? offen.length : 0);
  const e = haus.etagen.find((x) => x.id === p._dnPflege) || technik || haus.etagen.reduce((b, x) => (zahl(x) > zahl(b) ? x : b));
  const nah = T && e === technik, key = nah ? "pflege" : `etage:${e.id}`, a = ansicht(L, key), eng = p._isNarrow;
  // Technikraum: Geräte mit Wartung und Stand; sonst (und dazu) Räume mit schwachen Batterien
  const geraete = nah ? (T.punkte || []).map((x) => ({ x, S: GERAET_BILD[x.art] && geraetStand(p, x.art) })).filter((o) => o.S).sort((o, q) => (o.S.f === FARBE.ok) - (q.S.f === FARBE.ok)).slice(0, eng ? 2 : 8).map(({ x }) => schildHTML(x, a, { u: "dngeraet", ic: GERAET_BILD[x.art][0], t: x.name || GERAET_BILD[x.art][1], daten: `data-art="${x.art}" data-neu="takt"` })).join("") : "";
  const batt = nah ? "" : [...new Set(inEtage(e).map((b) => b.areaId))].map((id) => {
    const r = e.raeume.find((x) => raumBereich(L, x.id) === id), l = inEtage(e).filter((b) => b.areaId === id), ar = p._model.areas.get(id);
    return r ? schildHTML(r, a, { ic: "mdi:battery-alert-variant-outline", t: ar ? ar.name : r.name, s: l.length > 1 ? `${l.length} Batterien schwach` : `${entName(p._hass, l[0].eid, ar)}, ${NF0.format(l[0].v)} %`, f: l.some((b) => b.krit) ? FARBE.due : FARBE.soon, attr: `data-act="more" data-eid="${esc(l[0].eid)}"` }) : "";
  }).join("");
  const seg = haus.etagen.length > 1 ? segHTML(haus.etagen.map((x) => { const n = zahl(x), rot = inEtage(x).some((b) => b.krit) || (x === technik && offen.some((i) => i.status === "due")); return [`data-act="dn-pflege" data-v="${esc(x.id)}"`, `${esc(x.name)}${n ? `<i class="${rot ? "rot" : ""}">${n}</i>` : ""}`, x === e]; }), "Etage") : "";
  const shop = zu.length ? shopList(p._hass, L) : null;
  const karten = `${A.length ? `<section class="glass dzk" data-u="dnwart" data-neu="takt"></section>` : ""}${B.list.length ? '<section class="glass dzk" data-u="dnbatt"></section>' : ""}
    ${shop ? `<button class="dnb hell" data-act="dn-batt" data-eid="${esc(shop.eid)}">${icon("mdi:cart-plus")}<span>${zu.length === 1 ? "1 Batterie" : `${zu.length} Batterien`} auf die Einkaufsliste</span></button>` : ""}`;
  return rahmenHTML(p, { cls: "dnpflege", breite: [330, 352], hoehe: 310, fok: nah ? { ...mitte((T.punkte || [])[1] || { x: a.w * 0.4, y: a.h * 0.45 }, a), zh: 1.8 } : { x: 0.5, y: 0.5, z: 0.92, zh: 1.15 },
    kopf: kopfHTML(p, "Pflege", '<div data-u="dnpfk" data-neu="takt"></div>', seg), bild: buehneHTML(p, key, { schilder: true, raum: () => "", dazu: geraete + batt }),
    oben: eng ? seg : "", rechts: karten });
}
const pflegeSeite = (p, bisher) => buehnenSeite(p, "Pflege", "Alle Aufgaben und Batterien", bisher, (haus) => pflege3d(p, haus));

function updateGeraet(el, p) { const S = geraetStand(p, el.dataset.art); if (S) setzeSchild(el, S); }
function updatePflegeKopf(el, p) {
  const n = maintList(p._layout, p._hass).filter((i) => i.status === "due").length, B = p._battLists(), k = B.crit.length, s = B.low.length;
  setHtml(el, [n ? `${n} ${n === 1 ? "Aufgabe" : "Aufgaben"} fällig` : "Keine Aufgabe fällig", k ? `${k} ${k === 1 ? "Batterie" : "Batterien"} leer` : s ? `${s} ${s === 1 ? "Batterie" : "Batterien"} schwach` : ""].filter(Boolean).slice(p._isNarrow && (k || s) && !n ? 1 : 0).join("<br>"));
}
function updateWartung(el, p) {
  const l = maintList(p._layout, p._hass);
  setHtml(el, `<h2>Als Nächstes<small>${l.length} geplant</small></h2>${l.slice(0, p._isNarrow ? 3 : 4).map((i) => `<div class="dnz" style="--f:${FARBE[i.status]}">${ringSVG(i.frac, i.t.icon || "mdi:wrench-clock")}<span><b>${esc(i.t.title)}</b><small>${esc(kurz(i))}</small></span>${i.status === "ok" ? "" : `<button class="dnk" data-act="wt-done" data-task="${esc(i.t.id)}"${doneFrage(i.t)} title="Erledigt" aria-label="${esc(i.t.title)} erledigt">${icon("mdi:check")}</button>`}</div>`).join("")}`);
}
function updateBatterien(el, p) {
  const B = p._battLists(), l = B.list.filter((b) => b.v !== null).slice(0, 3), C = (b) => (B.crit.some((x) => x.eid === b.eid) ? FARBE.due : B.low.some((x) => x.eid === b.eid) ? FARBE.soon : FARBE.ok);
  setHtml(el, `<h2>Batterien<small>${B.list.length} Geräte</small></h2>${l.map((b) => { const a = p._model.areas.get(b.areaId); return `<button class="dnbt" style="--f:${C(b)}" data-act="more" data-eid="${esc(b.eid)}"><span><b>${esc(entName(p._hass, b.eid, a))}</b><small>${esc(a ? a.name : "Ohne Bereich")}</small></span><u><i style="width:${Math.max(4, b.v)}%"></i></u><em>${NF0.format(b.v)} %</em></button>`; }).join("")}`);
}
async function battEinkauf(p, eid) {
  const h = p._hass, l = schwach(p).map((b) => { const a = p._model.areas.get(b.areaId), n = entName(h, b.eid, a).replace(/\s*(batterie|battery)(stand|\s*level)?\s*/i, " ").trim(); return [n, a ? a.name : ""].filter(Boolean).join(" "); });
  if (openOf(lsItems(h, eid)).some((i) => /^Batterien?:/.test(i.summary))) { p._toast("Batterien stehen schon auf der Liste"); return; }
  if (await p._call("todo", "add_item", { entity_id: eid, item: `Batterie${l.length > 1 ? "n" : ""}: ${l.join(", ")}`.slice(0, 255) })) p._toast("Auf die Einkaufsliste gesetzt");
}

/* =============================== Alarme =============================== */
const offeneAlarme = (p) => evalAlertsAll(p._hass, p._model, p._layout).filter((a) => a.status !== "stumm");
const aktiverAlarm = (p) => { const l = evalAlertsAll(p._hass, p._model, p._layout); return l.find((a) => a.key === p._alSel) || l.find((a) => a.status !== "stumm") || l[0] || null; };
const alarmBereich = (p, a) => (a.eid ? p._model.eidArea.get(a.eid) : a.to && a.to.startsWith("raum/") ? p._model.areas.get(a.to.slice(5)) : null) || null;
/** Stelle eines Alarms in einer Ansicht: {x, y, ecken (Umriss des Fensters)} oder null */
function alarmOrt(p, v, a) {
  const b = a && alarmBereich(p, a), ids = b ? raeumeVon(p._layout, b.id) : [];
  const pt = a && a.eid ? (v.punkte || []).find((x) => ["fenster", "tuer", "tor"].includes(x.art) && (!x.raum || ids.includes(x.raum)) && punktEntitaeten(p, x).includes(a.eid)) : null;
  const am = (b && ((v.punkte || []).find((x) => ids.includes(x.raum)) || v.raeume.filter((r) => ids.includes(r.id)).map(stelle)[0])) || null;
  const dc = a && a.eid && p._hass.states[a.eid] ? p._hass.states[a.eid].attributes.device_class : "", R = (v.rollos || []).find((r) => ids.includes(r.raum));
  const o = pt || (R ? null : am);
  if (o) return { x: o.x, y: o.y };
  return R ? { x: R.ecken.reduce((s, q) => s + q[0], 0) / 4, y: R.ecken.reduce((s, q) => s + q[1], 0) / 4, ecken: ["window", "opening"].includes(dc) ? R.ecken : null } : null;
}
function alarm3d(p) {
  const L = p._layout, a = aktiverAlarm(p), eng = p._isNarrow;
  const keys = ["wand", "sicherheit"].filter((k) => ansicht(L, k)), key = keys.find((k) => a && alarmOrt(p, ansicht(L, k), a)) || keys[0];
  if (!key) return "";
  useCss(STIL); fachStil();
  const v = ansicht(L, key), o = a && alarmOrt(p, v, a), tab = p._alTab || "leitstelle", hm = (L.house_mode || {}).enabled !== false;
  const seg = segHTML([["leitstelle", "Leitstelle"], ["protokoll", "Protokoll"]].map(([k, t]) => [`data-act="dn-alarm" data-tab="${k}"`, t, k === tab]), "Ansicht");
  const p0 = { x: v.w / 2, y: v.h / 2 };
  return rahmenHTML(p, { cls: "dnalarm", breite: [330, 362], hoehe: 300, fok: { ...mitte(o || p0, v), zh: o ? 2.7 : 1.5 },
    kopf: kopfHTML(p, "Alarme", '<div data-u="dnalz" data-neu="alarme takt"></div>', seg),
    bild: buehneHTML(p, key, { schilder: true, raum: () => "", unter: `<div class="dnglut weg" style="${eng ? "--gr:18%" : ""}"></div><svg class="dnrand" viewBox="0 0 ${v.w} ${v.h}" preserveAspectRatio="none" aria-hidden="true"></svg>`,
      dazu: schildHTML(p0, v, { u: "dnalo", cls: "warnt weg", ic: "mdi:alert", f: "var(--hv-alert)", daten: 'data-neu="alarme takt"' }) }),
    rechts: `<section class="glass dzk dnalk" data-u="dnalk" data-neu="alarme takt"></section>${hm ? '<section class="glass dzk" data-u="dnmodus" data-neu="alarme"></section>' : ""}<section class="glass dzk dzzu" data-u="dzzu" data-n="${eng ? 3 : 4}"><h2>Zuletzt</h2></section>${eng ? seg : ""}` });
}
const alarmSeite = (p, bisher) => buehnenSeite(p, "Alarme", "Leitstelle", bisher, () => alarm3d(p));

function updateAlarmKopf(el, p) {
  const n = offeneAlarme(p).length, w = offeneAlarme(p).some((a) => a.level === "alarm");
  setHtml(el, [n ? `${n} ${n === 1 ? (w ? "Alarm" : "Meldung") : "Meldungen"}` : "Alles in Ordnung", p._isNarrow || (p._layout.house_mode || {}).enabled === false ? "" : `Hausmodus ${esc(MODE_NAME[curMode()] || "")}`].filter(Boolean).join("<br>"));
}
/** Schild, Leuchten und Umriss am Haus zum gewählten Alarm */
function updateAlarmOrt(el, p) {
  const st = el.closest(".dzst"), v = ansicht(p._layout, st.dataset.ansicht), a = aktiverAlarm(p), o = a && a.status !== "stumm" ? alarmOrt(p, v, a) : null, G = st.querySelector(".dnglut"), S = st.querySelector(".dnrand");
  el.classList.toggle("weg", !o); G.classList.toggle("weg", !o);
  setHtml(S, o && o.ecken ? `<polygon points="${o.ecken.map((q) => q.join(",")).join(" ")}"/>` : "");
  if (!o) return;
  for (const x of [el, G]) { x.style.setProperty("--x", `${((o.x / v.w) * 100).toFixed(2)}%`); x.style.setProperty("--y", `${((o.y / v.h) * 100).toFixed(2)}%`); }
  G.classList.toggle("ruhig", a.status !== "neu");
  const b = alarmBereich(p, a);
  setzeSchild(el, { t: b ? b.name : a.title, s: a.status === "neu" ? `seit ${durTxt(Date.now() / 1000 - sinceTs(p._hass, a))}` : statusTxt(a), ic: a.icon || LEVEL_ICON[a.level] });
}
function updateAlarmKarte(el, p) {
  const a = aktiverAlarm(p), alle = offeneAlarme(p);
  if (!a) { setHtml(el, `<div class="kopf" style="--f:var(--hv-ok)"><span>${icon("mdi:shield-check")}</span><span><b>Alles in Ordnung</b><small>Keine offenen Meldungen</small></span></div>`); return; }
  const b = alarmBereich(p, a), key = `data-key="${esc(a.key)}"`, neu = a.status === "neu", seit = `seit ${durTxt(Date.now() / 1000 - sinceTs(p._hass, a))}`;
  const k = (act, ic, t, cls = "", mehr = "") => `<button class="dnb ${cls}" data-act="${act}" ${key} ${mehr}>${icon(ic)}${t}</button>`;
  const knoepfe = a.status === "stumm" ? k("al-unmute", "mdi:bell-outline", "Wieder melden", "hell") : (neu ? k("al-ack", "mdi:check", "Quittieren", "hell") : "") + k("al-mute", "mdi:bell-sleep", neu ? "1 Stunde" : "1 Stunde stumm", "", 'data-min="60"');
  setHtml(el, `<div class="kopf" style="--f:${a.level === "alarm" ? "#FF6B5B" : a.level === "info" ? "var(--hv-cool)" : neu ? "var(--hv-alert)" : "var(--hv-warm)"}"><span>${icon(a.icon || LEVEL_ICON[a.level])}</span><span><b>${esc(a.title)}</b><small>${esc([b ? b.name : "", neu ? seit : statusTxt(a)].filter(Boolean).join(", "))}</small></span></div>
    ${a.detail && !/^seit /.test(a.detail) ? `<p>${esc(a.detail)}</p>` : ""}<div class="kn">${knoepfe}</div>
    ${alle.length > 1 ? `<div class="mehr">${alle.filter((x) => x.key !== a.key).slice(0, 3).map((x) => `<button class="dnz" data-act="dn-alarm" data-key="${esc(x.key)}" style="--f:${x.level === "info" ? "var(--hv-cool)" : "var(--hv-alert)"}">${icon(x.icon || LEVEL_ICON[x.level])}<span><b>${esc(x.title)}</b></span>${icon("mdi:chevron-right")}</button>`).join("")}</div>` : ""}`);
}
/** Seit wann und durch wen der Hausmodus gilt, Kopplung mit der Alarmanlage und Automatik */
function modusInfo(p, M, H) {
  const h = p._hass, st = M.panel && h.states[M.panel];
  return [M.since ? `seit ${clockOf(M.since)}${dayOf(M.since) !== "Heute" ? ` (${dayOf(M.since)})` : ""} · ${M.by || "Automatik"}` : "", st ? `${entName(h, M.panel)}: ${ALARMO_TXT[st.state] || st.state}${M.sync ? ", gekoppelt" : ", nicht gekoppelt"}` : "",
    [H.auto_away ? "Abwesend, wenn alle weg sind" : "", H.auto_night ? `Nacht ${H.night_start}–${H.night_end}` : ""].filter(Boolean).join(", ")].filter(Boolean).map((t) => `<p class="dnleer">${esc(t)}</p>`).join("");
}
function updateModus(el, p) {
  const H = p._layout.house_mode || {}, m = curMode(), M = (ALARMS && ALARMS.mode) || {}, scharf = (k) => H.alarmo_sync && /^arm_/.test((H.arm || {})[k] || "");
  setHtml(el, `<h2>Hausmodus<small>${M.away_pending ? "gleich „Abwesend“" : ""}</small></h2><div class="dnmod">${HOUSE_MODES.map(([k, t, i]) => `<button class="${k === m ? "an" : ""}" data-act="hm-set" data-mode="${k}"${scharf(k) && k !== m ? ' data-confirm="1"' : ""} aria-pressed="${k === m}">${icon(i)}<span>${t}</span></button>`).join("")}</div>${modusInfo(p, M, H)}`);
}

/* =============================== Automationen =============================== */
const ART = [[/roll|jalous|beschatt|markise/i, "mdi:blinds-open", "var(--hv-cool)"], [/garage|tor\b/i, "mdi:garage", "var(--hv-ok)"], [/gute.?nacht|schlaf|nacht/i, "mdi:weather-night", "#C9B8FF"], [/licht|lampe|beleucht/i, "mdi:lightbulb-on-outline", "var(--hv-warm)"], [/wallbox|laden|auto\b|e-auto/i, "mdi:ev-station", "var(--hv-ok)"],
  [/heiz|temperatur|klima|wärm/i, "mdi:thermometer", "var(--hv-heat)"], [/lüft/i, "mdi:fan", "var(--hv-cool)"], [/musik|radio|laut/i, "mdi:volume-high", "#C9B8FF"], [/klingel|tür/i, "mdi:doorbell", "var(--hv-warm)"], [/wecker|morgen|aufsteh/i, "mdi:weather-sunset-up", "var(--hv-warm)"], [/müll|tonne/i, "mdi:trash-can", "var(--hv-warm)"], [/fenster/i, "mdi:window-open-variant", "var(--hv-cool)"], [/saug/i, "mdi:robot-vacuum", "var(--hv-ok)"], [/wasser|bewässer/i, "mdi:water", "var(--hv-cool)"]];
const artVon = (a) => { const t = `${a.name} ${a.description || ""}`; return ART.find(([re]) => re.test(t)) || [0, "mdi:robot-outline", "var(--hv-dim)"]; };
const uhr = (min) => `${Math.floor(min / 60)}:${String(min % 60).padStart(2, "0")}`;
/** Minuten seit Mitternacht einer Angabe des Backends, null wenn gerade unbekannt */
function minuten(h, t) {
  if (Number.isFinite(t.at)) return t.at;
  if (t.entity) { const s = h.states[t.entity], m = s && /(\d{2}):(\d{2})(:\d{2})?$/.exec(s.state); return m ? +m[1] * 60 + +m[2] : null; }
  const s = h.states["sun.sun"], d = s && new Date(s.attributes[t.sun === "sunrise" ? "next_rising" : "next_setting"]);
  return d && !Number.isNaN(d.getTime()) ? (((d.getHours() * 60 + d.getMinutes() + (t.offset || 0)) % 1440) + 1440) % 1440 : null;
}
const wann = (t, min) => (t.sun ? `${uhr(min)} Uhr, ${t.offset ? `${Math.abs(t.offset)} min ${t.offset < 0 ? "vor" : "nach"} ` : "bei "}Sonnen${t.sun === "sunrise" ? "aufgang" : "untergang"}` : `${uhr(min)} Uhr`);
/** Automationen mit fester Zeit, je Uhrzeit ein Eintrag, nach der Uhrzeit sortiert: [{a, t, min}] */
const tageslauf = (h, items) => items.flatMap((a) => (a.times || []).map((t) => ({ a, t, min: minuten(h, t) }))).filter((x) => x.min !== null).sort((x, y) => x.min - y.min);
const istAn = (h, a) => (h.states[a.entity_id] || a).state === "on";
function autoZeile(h, a, sub) {
  const [, ic, f] = artVon(a), an = istAn(h, a);
  return `<div class="dnauz${an ? "" : " aus"}" data-u="dnaz" data-eid="${esc(a.entity_id)}" style="--f:${f}"><span class="ic">${icon(ic)}</span><span class="tx"><b>${esc(a.name)}</b><small>${esc(sub)}</small></span><label class="tgl"><input type="checkbox" data-act="auto-set" data-eid="${esc(a.entity_id)}" aria-label="${esc(a.name)} an oder aus"${an ? " checked" : ""}><span></span></label></div>`;
}
function auto3d(p) {
  const v = ersteAnsicht(p._layout, "wand", "handy"), items = autoItems();
  if (!v) return "";
  useCss(STIL);
  const [key, a] = v, h = p._hass, eng = p._isNarrow, T = tageslauf(h, items || []), mit = new Set(T.map((x) => x.a.entity_id)), rest = (items || []).filter((x) => !mit.has(x.entity_id)), n = eng ? 5 : 6;
  // Eng beieinander liegende Zeiten auf der Leiste etwas auseinanderziehen
  const abstand = eng ? 14 : 6.5, punkte = T.slice(0, eng ? 7 : 12).map((x) => ({ ...x, pos: (x.min / 1440) * 100 }));
  punkte.forEach((x, i) => { x.pos = Math.max(x.pos, i ? punkte[i - 1].pos + abstand : 1); });
  for (let i = punkte.length - 1; i >= 0; i--) punkte[i].pos = Math.min(punkte[i].pos, i === punkte.length - 1 ? 99 : punkte[i + 1].pos - abstand);
  const leiste = T.length ? `<section class="glass dzk dnzl" data-u="dnzl" data-neu="takt" aria-label="Tageslauf"><div class="bahn">${punkte.map((x) => { const [, ic] = artVon(x.a); return `<button class="${istAn(h, x.a) ? "" : "aus"}" style="--x:${x.pos.toFixed(1)}%" data-act="more" data-eid="${esc(x.a.entity_id)}" title="${esc(x.a.name)}" aria-label="${esc(`${x.a.name}, ${uhr(x.min)} Uhr`)}">${icon(ic)}</button><small style="--x:${x.pos.toFixed(1)}%">${uhr(x.min)}</small>`; }).join("")}${eng ? "" : '<span class="jetzt"><b></b></span>'}</div></section>` : "";
  // Schilder am Haus: Automationen, deren Raum außen zu sehen ist, je Raum eine
  const seen = new Set(), schilder = eng ? "" : T.map((x) => {
    const r = x.a.area_id && !seen.has(x.a.area_id) && a.raeume.find((q) => raumBereich(p._layout, q.id) === x.a.area_id);
    if (!r || seen.size >= 3) return "";
    seen.add(x.a.area_id);
    const [, ic, f] = artVon(x.a);
    return schildHTML(stelle(r), a, { ic, f, t: x.a.name, s: `${uhr(x.min)} Uhr`, attr: `data-act="more" data-eid="${esc(x.a.entity_id)}"` });
  }).join("");
  const karte = items === null ? '<section class="glass dzk"><h2>Im Tageslauf</h2><p class="dnleer">Lade Automationen …</p></section>'
    : `${T.length ? `<section class="glass dzk fuellt"><h2>Im Tageslauf</h2><div class="dnlst">${T.slice(0, eng ? 6 : 12).map((x) => autoZeile(h, x.a, wann(x.t, x.min))).join("")}</div></section>` : ""}
      ${rest.length ? `<section class="glass dzk"><h2>Wenn etwas passiert</h2>${rest.slice(0, T.length ? 3 : n).map((x) => autoZeile(h, x, x.description || x.area || "auf ein Ereignis hin")).join("")}${rest.length > (T.length ? 3 : n) ? `<button class="dnleer" data-act="dz-runter">und ${rest.length - (T.length ? 3 : n)} weitere</button>` : ""}</section>` : ""}
      ${items.length ? "" : '<section class="glass dzk"><h2>Noch keine Automation</h2><p class="dnleer">Mit „Neue Automation“ legst du die erste an.</p></section>'}`;
  const neu = `<button class="dnb hell" data-act="auto-form" data-open="1">${icon("mdi:plus")}Neue Automation</button>`;
  return rahmenHTML(p, { cls: "dnauto", breite: [330, 372], hoehe: 270, fok: { x: 0.5, y: 0.5, zh: 1.7 }, kopf: kopfHTML(p, "Automationen", '<div data-u="dnauk" data-neu="takt"></div>', neu),
    bild: buehneHTML(p, key, { schilder: true, raum: () => "", zeit: "tag", unter: `<span data-u="dntz" hidden></span><img class="dnzeit abend" alt=""><img class="dnzeit nacht" alt="">`, dazu: schilder }),
    oben: leiste, rechts: karte + (eng ? neu : "") });
}
const automationenSeite = (p, bisher) => buehnenSeite(p, "Automationen", "Alle Automationen", bisher, () => auto3d(p));
/** Abend und Nacht über dem Tagesbild, nur wenn das Paket sie hat */
function updateZeiten(el, p) {
  const st = el.closest(".dzst"), b = ansicht(p._layout, st.dataset.ansicht).bilder;
  for (const z of ["abend", "nacht"]) if (b[z] && b.tag) setzeBild(p, st.querySelector(`.dnzeit.${z}`), b[z]);
}
function updateAutoKopf(el, p) {
  const h = p._hass, l = autoItems();
  if (!l) { setText(el, null, "Lade …"); return; }
  const jetzt = new Date(), min = jetzt.getHours() * 60 + jetzt.getMinutes(), T = tageslauf(h, l).filter((x) => istAn(h, x.a)), n = T.find((x) => x.min > min) || T[0];
  if (!l.length) { setText(el, null, "noch keine angelegt"); return; }
  const an = l.filter((a) => istAn(h, a)).length;
  setHtml(el, [p._isNarrow ? `${an} aktiv` : `${an} von ${l.length} aktiv`, n && !p._isNarrow ? `Nächste um ${uhr(n.min)} Uhr` : ""].filter(Boolean).join("<br>"));
}
function updateLeiste(el) {
  const j = el.querySelector(".jetzt"), d = new Date(), min = d.getHours() * 60 + d.getMinutes();
  if (!j) return;
  j.style.setProperty("--x", `${((min / 1440) * 100).toFixed(1)}%`);
  setText(j, "b", `jetzt ${uhr(min)}`);
}
function updateAutoZeile(el, p) {
  const st = p._hass.states[el.dataset.eid], cb = el.querySelector("input");
  if (!st) return;
  el.classList.toggle("aus", st.state !== "on");
  if (!cb._busy) { cb.checked = st.state === "on"; cb.disabled = st.state === "unavailable"; }
}

/* =============================== Einstellungen =============================== */
/** Etagen von oben nach unten; Höhe aus den Etagen von Home Assistant, sonst Reihenfolge im Paket */
function vonOben(p, haus) {
  const hoehe = (e) => { for (const r of e.raeume) { const f = p._model.floors.find((x) => x.areas.some((a) => a.id === raumBereich(p._layout, r.id))); if (f && f.level !== null) return f.level; } return null; };
  const l = haus.etagen.map((e, i) => ({ e, i, h: hoehe(e) }));
  return (l.every((x) => x.h !== null) ? l.sort((a, b) => b.h - a.h || a.i - b.i) : l).map((x) => x.e);
}
/** Gestapelte Etagen mit den Räumen der gewählten, über „Etagen & Bereiche“; leer ohne Hauspaket oder in anderen Designs */
function stapelHTML(p) {
  if (designOf(p) !== "haus3d") return "";
  const haus = paketHaus(p._layout);
  if (!haus) { if (paketDa(p._layout)) paketLaden(p._hass, p._layout).then((x) => { if (x) { p._dirty = true; p._schedule(); } }); return ""; }
  rahmenStil(); useCss(STIL);
  const wahl = etageVon(p, haus, false), l = vonOben(p, haus), Z = (e) => [...new Map(e.raeume.map((r) => [raumBereich(p._layout, r.id) || `_${r.id}`, r])).entries()];
  const D = p._draft || p._layout, offen = haus.etagen.flatMap((e) => e.raeume).filter((r) => !raumBereich(p._layout, r.id)).length;
  const etage = (e, i) => `<div class="dnsf${e === wahl ? " an" : ""}" style="z-index:${l.length - i}">${buehneHTML(p, `etage:${e.id}`, {})}<svg viewBox="0 0 ${e.w} ${e.h}" preserveAspectRatio="none" aria-hidden="true">${e.raeume.flatMap((r) => r.flaechen.map((f) => `<polygon data-act="dz-etage" data-v="${esc(e.id)}" points="${f.map((q) => q.join(",")).join(" ")}"/>`)).join("")}</svg></div>`;
  // Namen auf halber Höhe jeder Etage: sie überlappen um 42 % der Breite (siehe .dnsf+.dnsf)
  const hoch = l.map((e) => e.h / e.w), oben = l.map((e, i) => hoch.slice(0, i).reduce((s, x) => s + x - 0.42, 0)), ganz = oben[l.length - 1] + hoch[l.length - 1];
  const namen = l.map((e, i) => `<button class="dnb${e === wahl ? " an" : ""}" style="top:${(((oben[i] + hoch[i] / 2) / ganz) * 100).toFixed(1)}%" data-act="dz-etage" data-v="${esc(e.id)}" aria-pressed="${e === wahl}">${esc(e.name)}</button>`).join("");
  const pl = (n, a, b) => (n ? `${n} ${n === 1 ? a : b}` : "");
  const raeume = Z(wahl).map(([id, r]) => {
    const a = p._model.areas.get(id);
    if (!a) return `<div class="dnz weg">${icon("mdi:help-circle-outline")}<span><b>${esc(r.name)}</b><small>noch kein Bereich zugeordnet</small></span><button class="dnk" data-act="s-go" data-tab="raeume" data-sk="hauspaket" aria-label="${esc(r.name)} zuordnen" title="Zuordnen">${icon("mdi:link-variant")}</button></div>`;
    const weg = (D.hidden_areas || []).includes(id);
    return `<div class="dnz${weg ? " weg" : ""}" style="--f:var(--hv-cool)">${icon(a.icon)}<span><b>${esc(a.name)}</b><small>${esc(weg ? "ausgeblendet" : [pl(a.lights.length, "Licht", "Lichter"), pl(a.covers.length, "Rollo", "Rollos"), pl(a.climates.length, "Heizung", "Heizungen")].filter(Boolean).join(", ") || "keine Geräte")}</small></span><button class="dnk" data-act="dn-raum" data-area="${esc(id)}" aria-label="${esc(a.name)} bearbeiten" title="Bearbeiten">${icon("mdi:pencil")}</button></div>`;
  }).join("");
  return `<div class="dnst"><div class="dnstb">${l.map(etage).join("")}${namen}</div><section class="glass dzk"><h2>${esc(wahl.name)}<small>${Z(wahl).length} Räume</small></h2>${raeume}
    <p>${offen ? `${offen} ${offen === 1 ? "Raum" : "Räume"} im Hauspaket ${offen === 1 ? "hat" : "haben"} noch keinen Bereich.` : "Alle Räume aus dem Hauspaket sind zugeordnet."}</p>
    <div class="dnfu"><button class="dnb" data-act="s-go" data-tab="raeume" data-sk="hauspaket">${icon("mdi:cube-outline")}Zuordnung</button><button class="dnb" data-act="nav-raw" data-path="/config/areas/dashboard">${icon("mdi:plus")}Etage</button></div></section></div>`;
}
/** Suche über alle Abschnitte der Einstellungen (Design „3D-Haus“) */
function sucheHTML(p) {
  if (designOf(p) !== "haus3d") return "";
  useCss(STIL);
  return `<div class="dnsu" data-u="dnsu"><label>${icon("mdi:magnify")}<input type="search" placeholder="Einstellung suchen" aria-label="Einstellung suchen" autocomplete="off"></label><div role="listbox" hidden></div></div>`;
}
const klar = (s) => String(s || "").replace(/<[^>]*>/g, "").replace(/&amp;/g, "&").trim();
function updateSuche(el, p) {
  if (el._verdrahtet) return;
  el._verdrahtet = true;
  const inp = el.querySelector("input"), box = el.querySelector("div");
  const zeige = () => {
    const q = inp.value.trim().toLowerCase();
    box.hidden = !q;
    if (!q) return;
    const l = Object.entries(secIndex(p, p._setTabs())).flatMap(([tab, s]) => s.map((x) => ({ tab, k: x.k, t: klar(x.h2), b: (p._setTabs().find(([k]) => k === tab) || [])[1] }))).filter((x) => `${x.t} ${x.b}`.toLowerCase().includes(q)).slice(0, 12);
    setHtml(box, l.map((x) => `<button role="option" data-act="s-go" data-tab="${x.tab}" data-sk="${x.k}"><b>${esc(x.t)}</b><small>${esc(x.b)}</small></button>`).join("") || "<p>Nichts gefunden.</p>");
  };
  inp.addEventListener("input", zeige);
  inp.addEventListener("keydown", (e) => { if (e.key === "Escape") { inp.value = ""; zeige(); } else if (e.key === "Enter") { const b = box.querySelector("button"); if (b && !box.hidden) b.click(); } });
}

/* ---------- Knöpfe aller Alltagsseiten (panel-aktionen.js leitet „dn-…“ hierher) ---------- */
function dnAction(p, act, t) {
  if (alltagAktion(p, act, t)) return;
  const neu = () => { p._dirty = true; p._schedule(); };
  if (act === "dn-pflege") { p._dnPflege = t.dataset.v; neu(); }
  else if (act === "dn-batt") battEinkauf(p, t.dataset.eid);
  else if (act === "dn-alarm") {
    if (t.dataset.key) { p._alSel = t.dataset.key; neu(); return; }
    p._alTab = t.dataset.tab; neu();
    setTimeout(() => { const r = p.shadowRoot.querySelector(".dzrest"); if (r) r.scrollIntoView({ behavior: "smooth", block: "start" }); }, 250);
  } else if (act === "dn-raum") {
    // Raum in der Liste darunter aufklappen (Pins, Sichtbarkeit) und hinspringen
    p._openArea = t.dataset.area;
    p._setGo("raeume", "etagen-bereiche");
    setTimeout(() => { const r = p.shadowRoot.querySelector(`.sitem[data-sort-id="${CSS.escape(t.dataset.area)}"]`); if (r) r.scrollIntoView({ behavior: "smooth", block: "center" }); }, 250);
  }
}

const alarme = (el, p) => alertWatch(p._model, p._layout), wartIds = (el, p) => maintList(p._layout, p._hass).flatMap((i) => [i.t.sensor, ...(i.t.cw ? Object.values(i.t.cw) : [])]).filter((e) => typeof e === "string" && e);
const autoIds = () => (autoItems() || []).map((a) => a.entity_id);
const DN_HAUS_UPD = {
  dngeraet: { watch: (el, p) => [...wartIds(el, p), ...(p._model.heizung ? p._model.heizung.tank : [])], run: updateGeraet },
  dnpfk: { watch: (el, p) => [...wartIds(el, p), ...p._model.agg.batteries], run: updatePflegeKopf },
  dnwart: { watch: wartIds, run: updateWartung },
  dnbatt: { watch: (el, p) => p._model.agg.batteries, run: updateBatterien },
  dnalz: { watch: alarme, run: updateAlarmKopf },
  dnalo: { watch: alarme, run: updateAlarmOrt },
  dnalk: { watch: alarme, run: updateAlarmKarte },
  dnmodus: { watch: () => [], run: updateModus },
  dntz: { watch: () => [], run: updateZeiten },
  dnauk: { watch: autoIds, run: updateAutoKopf },
  dnzl: { watch: () => [], run: updateLeiste },
  dnaz: { watch: (el) => [el.dataset.eid], run: updateAutoZeile },
  dnsu: { watch: () => [], run: updateSuche },
};

export { alarmSeite, automationenSeite, DN_HAUS_UPD, dnAction, pflegeSeite, stapelHTML, sucheHTML };
