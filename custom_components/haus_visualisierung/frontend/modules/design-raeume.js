/* Haus Visualisierung – Räume unter dem 3D-Haus der Übersicht: die Etagen des Hauspakets nebeneinander (am Handy eine, mit Reitern),
 * jede mit ihrem Bild (Licht je Raum, buehne.js) und der Liste ihrer Räume. Symbol antippen schaltet das Licht, die Zeile öffnet den
 * Raum. Etagen, die das Paket nicht zeigt (Außen …), stehen darunter als Schilder. Ersetzt den gezeichneten Hausschnitt und die
 * Raumkacheln der bisherigen Übersicht (_vOverview(true)); die Farben folgen dem Hausbild am Tag, am Abend und in der Nacht. */

import { esc, icon, isOn, NF1, num, setHidden, setText } from "./grundlagen.js";
import { buehneHTML, raumLicht, raumSchild, tageszeit } from "./buehne.js";
import { paketHaus } from "./hauspaket.js";
import { defCss, useCss } from "./stile.js";

const STIL = defCss("design-raeume", `
/* Hintergrund in den Farben des Hausbilds (Pflaster), das Bild läuft unten darin aus */
:host([data-design=haus3d]) .app .bg[data-haus]{background:linear-gradient(#25344C,#1C2940 45%,#121B2C)}:host([data-design=haus3d]) .app .bg[data-haus=tag]{background:linear-gradient(#566570,#435260 45%,#33414F)}:host([data-design=haus3d]) .app .bg[data-haus=nacht]{background:linear-gradient(#0F1826,#0C131F 45%,#080D16)}
.app:not(.narrow):not(.f-hoch) .dzh.ueber:has(+.dzrest>.dzrm) .dzbild{-webkit-mask-image:linear-gradient(#000 84%,transparent);mask-image:linear-gradient(#000 84%,transparent)}
.dzrm{display:flex;flex-direction:column;gap:14px;margin-bottom:22px}
.dzrm>header{display:flex;align-items:center;gap:8px 22px;padding:4px 0 6px}.dzrm h2{margin:0;font-size:42px;font-weight:500;letter-spacing:-1.8px;line-height:1}
.dzrm .summe{font-size:17px;line-height:1.35;font-weight:500}
.dzrg{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:14px}
.app .dzrm .glass{background:rgba(9,15,27,.42);border-color:rgba(200,215,240,.16);border-radius:28px;padding:14px 18px;min-width:0}
.dzrm h3{margin:0;font-size:18px;font-weight:600;letter-spacing:-.3px;white-space:nowrap}
.dzrk{display:flex;align-items:center;gap:12px;min-height:44px}.dzrk small{flex:1;min-width:0;font-size:15px;color:var(--hv-dim);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.dzrk button,.dzz .li{flex:none;width:44px;height:44px;border-radius:50%;display:grid;place-items:center;background:rgba(255,255,255,.1);color:inherit}.dzrk ha-icon,.dzz .li ha-icon{--mdc-icon-size:22px}
.dzrg .dzst{width:min(100% + 20px,560px);margin:0 auto 4px;left:50%;transform:translateX(-50%)}
.dzz{display:flex;align-items:center;gap:12px;min-height:48px}.dzz .li{transition:background .3s,color .3s}.dzz.an .li{background:var(--hv-warm);color:#1C1608}.dzz .li.busy{opacity:.7}
.dzz .ra{flex:1;min-width:0;display:flex;align-items:center;gap:10px;height:44px;font-size:17px;font-weight:500;text-align:left;color:inherit}.dzz .ra>span{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.dzz b{font-size:19px;font-weight:600;font-variant-numeric:tabular-nums}.dzz .ra>ha-icon{--mdc-icon-size:20px;color:var(--hv-faint)}
.dzz .auf{flex:none;width:28px;height:28px;border-radius:50%;display:grid;place-items:center;background:var(--hv-alert);color:#2A0B05}.dzz .auf[hidden]{display:none}.dzz .auf ha-icon{--mdc-icon-size:17px}
.app .dzrm .dzra{display:flex;flex-wrap:wrap;align-items:center;gap:10px}.dzra h3{margin-right:12px}
.dzrm .dzra .dzr,.narrow .dzrm .dzra .dzr{position:static;transform:none;height:48px;padding:0 18px 0 14px;font-size:16px;background:rgba(255,255,255,.1);box-shadow:inset 0 0 0 1px rgba(255,255,255,.12)}.dzrm .dzra .dzr.an{background:var(--hv-warm)}
.narrow .dzrm{gap:10px}.narrow .dzrm>header{justify-content:space-between}.narrow .dzrm h2{font-size:34px;letter-spacing:-1.4px}.narrow .dzrm .summe{font-size:14px;text-align:right}
.app.narrow .dzrm .glass{border-radius:24px;padding:10px 14px}.narrow .dzra h3{flex:1 0 100%}
/* Übersicht „Cockpit“ ohne Räume: die Karten der Seitenspalte nebeneinander */
.app:not(.narrow) .cockpit.ohne{display:block}.app:not(.narrow) .cockpit.ohne .cside{position:static;display:block;columns:3 290px;column-gap:14px}.cockpit.ohne .cside>*{break-inside:avoid;margin:0 0 14px!important}
`);

const TOR = ["garage", "gate"], dc = (st) => (st && st.attributes.device_class) || "";
/** Offene Kontakte und Tore eines Raums */
const offen = (h, a) => [...a.contacts.filter((e) => isOn(h.states[e])), ...tore(h, a).filter((e) => ["open", "opening"].includes(h.states[e].state))];
const tore = (h, a) => a.covers.filter((e) => TOR.includes(dc(h.states[e])));

/** Etagen des Pakets mit ihren Bereichen und der Rest des Hauses: { etagen: [{ e, areas }], rest: [{ id, name, areas }] }.
 *  Zu jeder Etage im Bild gehört die Etage in Home Assistant, auf der die meisten ihrer zugeordneten Räume liegen; so stehen auch Räume
 *  in der Liste, die das Paket nicht kennt. Jeder Bereich erscheint nur einmal. */
function verteile(p, haus) {
  const Z = (p._layout.hauspaket || {}).raeume || {}, m = p._model, da = new Set(), frei = m.floors.filter((f) => !f.virtual && !f.outdoor);
  const etagen = haus.etagen.map((e) => ({ e, zu: [...new Set(e.raeume.map((r) => m.areas.get(Z[r.id])).filter((a) => a && m.visibleAreas.includes(a)))], areas: [] }));
  const paare = etagen.flatMap((x) => frei.map((f) => ({ x, f, n: x.zu.filter((a) => f.areas.includes(a)).length }))).filter((q) => q.n).sort((a, b) => b.n - a.n);
  const nimm = (x, l) => l.forEach((a) => { if (!da.has(a.id)) { da.add(a.id); x.areas.push(a); } });
  const vergeben = new Set();
  for (const { x, f } of paare) if (!x.f && !vergeben.has(f)) { x.f = f; vergeben.add(f); nimm(x, f.areas); }
  etagen.forEach((x) => nimm(x, x.zu));
  return { etagen: etagen.filter((x) => x.areas.length), rest: m.floors.map((f) => ({ id: `ha:${f.id}`, name: f.name, areas: f.areas.filter((a) => !da.has(a.id)) })).filter((f) => f.areas.length) };
}

const zeileHTML = (a) => `<div class="dzz" data-u="dzzeile" data-area="${esc(a.id)}">${a.lights.length ? `<button class="li" data-act="area-lights" data-area="${esc(a.id)}">${icon(a.icon)}</button>` : `<span class="li">${icon(a.icon)}</span>`}
  <button class="ra" data-act="go" data-to="raum/${esc(a.id)}"><span>${esc(a.name)}</span><i class="auf" hidden>${icon("mdi:window-open-variant")}</i><b></b>${icon("mdi:chevron-right")}</button></div>`;

function kopfHTML(name, areas) {
  const l = areas.flatMap((a) => a.lights);
  return `<div class="dzrk"><h3>${esc(name)}</h3><small${l.length ? ` data-u="dzzahl" data-areas="${esc(areas.map((a) => a.id).join(","))}"` : ""}></small>${l.length ? `<button data-act="lights-off" data-eids="${esc(l.join(","))}" title="Etage aus" aria-label="${esc(name)}: alle Lichter aus">${icon("mdi:lightbulb-off-outline")}</button>` : ""}</div>`;
}
const etageHTML = (p, { e, areas }) => `<section class="glass">${kopfHTML(e.name, areas)}${buehneHTML(p, `etage:${e.id}`)}${areas.map(zeileHTML).join("")}</section>`;
const restHTML = (p, f, titel = true) => `<section class="glass dzra">${titel ? `<h3>${esc(f.name)}</h3>` : ""}${f.areas.map((a) => raumSchild(p, a)).join("")}</section>`;

/** Räume der Übersicht; "" ohne Hauspaket oder solange keiner seiner Räume zugeordnet ist (dann bleibt die bisherige Übersicht). */
function raeumeHTML(p) {
  const haus = paketHaus(p._layout);
  if (!haus) return "";
  const { etagen, rest } = verteile(p, haus);
  if (!etagen.length) return "";
  useCss(STIL);
  const kopf = `<header><h2>Räume</h2><div class="summe"><div data-u="dzsum"></div><div data-u="dzoffen"></div></div></header>`;
  let html;
  if (p._isNarrow) {
    // Handy: eine Etage, gewählt wie auf der Seite „Licht“; ohne Wahl die mit den meisten beleuchteten Räumen, sonst das Erdgeschoss
    const alle = [...etagen.map((x) => ({ id: x.e.id, name: x.e.name, x })), ...rest.map((f) => ({ id: f.id, name: f.name, f }))], an = (x) => x.areas.filter((a) => raumLicht(p._hass, a).an).length;
    let w = alle.find((t) => t.id === p._dzEtage);
    if (!w) {
      const x = etagen.reduce((b, y) => (an(y) > an(b) ? y : b), etagen.find((y) => y.e.id === "eg") || etagen[0]);
      w = alle.find((t) => t.x === x);
      p._dzEtage = w.id;
    }
    const tabs = alle.length > 1 ? `<div class="dzetagen" role="group" aria-label="Etage">${alle.map((t) => `<button class="${t === w ? "an" : ""}" data-act="dz-etage" data-v="${esc(t.id)}" aria-pressed="${t === w}">${esc(t.name)}</button>`).join("")}</div>` : "";
    html = tabs + (w.x ? etageHTML(p, w.x) : restHTML(p, w.f, false));
  } else html = `<div class="dzrg">${etagen.map((x) => etageHTML(p, x)).join("")}</div>${rest.map((f) => restHTML(p, f)).join("")}`;
  return `<section class="dzrm" data-u="dzrm" aria-label="Räume">${kopf}${html}</section>`;
}

/* ---------- Aktualisieren ---------- */
function updateZeile(el, p) {
  const h = p._hass, a = p._model.areas.get(el.dataset.area);
  if (!a) return;
  const an = raumLicht(h, a).an > 0, t = num(h.states[a.tempId]), auf = offen(h, a), grad = t === null ? "" : `${NF1.format(t)}°`, li = el.querySelector("button.li"), i = el.querySelector(".auf");
  el.classList.toggle("an", an);
  if (li) { li.setAttribute("aria-pressed", an); li.setAttribute("aria-label", `${a.name}: Licht ${an ? "aus" : "an"}schalten`); }
  setText(el, "b", grad);
  setHidden(i, !auf.length);
  if (auf.length) {
    const art = dc(h.states[auf[0]]), ic = TOR.includes(art) || art === "garage_door" ? "mdi:garage-open-variant" : art === "door" ? "mdi:door-open" : "mdi:window-open-variant", s = i.querySelector("ha-icon");
    if (s.getAttribute("icon") !== ic) s.setAttribute("icon", ic);
  }
  el.querySelector(".ra").setAttribute("aria-label", `${a.name}${grad ? `, ${grad}` : ""}${auf.length ? ", offen" : ""}: Raum öffnen`);
}
const bereiche = (el, p) => el.dataset.areas.split(",").map((id) => p._model.areas.get(id)).filter(Boolean);
function updateZahl(el, p) {
  const n = bereiche(el, p).filter((a) => raumLicht(p._hass, a).an).length;
  setText(el, null, n === 0 ? "alles dunkel" : n === 1 ? "1 Raum beleuchtet" : `${n} Räume beleuchtet`);
}
/** „1 Fenster und 2 Türen offen“ */
function updateOffen(el, p) {
  const h = p._hass, l = [...new Set(p._model.visibleAreas.flatMap((a) => offen(h, a)))], z = { f: 0, t: 0, g: 0 };
  l.forEach((e) => { const d = dc(h.states[e]); z[TOR.includes(d) || d === "garage_door" ? "g" : d === "door" ? "t" : "f"]++; });
  const teile = [[z.f, "Fenster", "Fenster"], [z.t, "Tür", "Türen"], [z.g, "Tor", "Tore"]].filter(([n]) => n).map(([n, e, m]) => `${n} ${n === 1 ? e : m}`);
  setText(el, null, teile.length ? `${teile.join(", ").replace(/, ([^,]*)$/, " und $1")} offen` : alleKontakte(p).length ? "Alles geschlossen" : "");
}
const alleKontakte = (p) => p._model.visibleAreas.flatMap((a) => [...a.contacts, ...tore(p._hass, a)]);
/** Hintergrund der Seite in der Tageszeit des Hausbilds; das Panel baut .bg bei jedem Aufbau neu, andere Seiten behalten ihre Farben */
function updateFarbe(el, p) { const bg = p.shadowRoot.querySelector(".bg"); if (bg) bg.dataset.haus = tageszeit(p._hass); }

const DE_UPD = {
  dzrm: { watch: () => ["sun.sun"], run: updateFarbe },
  dzzeile: { watch: (el, p) => { const a = p._model.areas.get(el.dataset.area); return a ? [...a.lights, ...a.contacts, ...tore(p._hass, a), a.tempId].filter(Boolean) : []; }, run: updateZeile },
  dzzahl: { watch: (el, p) => bereiche(el, p).flatMap((a) => a.lights), run: updateZahl },
  dzoffen: { watch: (el, p) => alleKontakte(p), run: updateOffen },
};

export { DE_UPD, raeumeHTML };
