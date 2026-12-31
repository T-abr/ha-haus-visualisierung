/* Haus Visualisierung – Bühne im Design „3D-Haus“: fertig gerendertes Bild (Außenansicht oder Etage) aus dem Hauspaket mit
 * Ebenen darüber: Licht je Raum (aufhellend, Stärke = Helligkeit der Lampen), Rollos (rollos.js), Autos (nur, wenn sie da sind) und Schilder.
 * Das Grundbild richtet sich nach dem Sonnenstand (Tag, Morgen, Abend, Nacht) und außen nach dem Wetter (bedeckt, Regen, Schnee), soweit
 * das Paket solche Bilder hat; dann fallen auch Regen und Schnee, dazu Nebel und Blitze (wetterlage, .dzw). Geladen wird nur, was zu sehen ist: das Licht eines
 * Raums erst, wenn dort eine Lampe brennt. Dazu das Licht je Raum als ein Wert (raumLicht, setzeRaumLicht) für die
 * Lichtsäulen beider neuen Designs. Herbst, Winter und Weihnachtsbeleuchtung: jahreszeit.js. */

import { esc, icon, isOn, NF0, NF1, num, setHidden, setHtml, setText } from "./grundlagen.js";
import { bildZu, paketBild, paketBildDa, paketHaus, paketId, raumBereich } from "./hauspaket.js";
import { grundBild, jahreszeit, weihnachtAn, weihnachtWatch } from "./jahreszeit.js";
import { lichtAufRollos, lichtRest, rolloEbenen, rolloTippHTML, rolloWatch, updateRollos } from "./rollos.js";
import { homeLoc, sunPos, weatherIdOf } from "./wetter.js";
import { tonnenDraussen } from "./termine.js";
import { ALARMS } from "./warnungen.js";
import { defCss, useCss } from "./stile.js";

const STIL = defCss("buehne", `
.dzst{position:relative;isolation:isolate;aspect-ratio:var(--ar)}
.dzst>img{position:absolute;display:block;height:auto;pointer-events:none;user-select:none;-webkit-user-select:none}
.dzst>.grund{left:0;top:0;width:100%;height:100%;opacity:0;transition:opacity .5s}.dzst>.grund.da{opacity:1}
.dzst>.licht{mix-blend-mode:screen;opacity:0;transition:opacity .35s}
/* Nur auf dem sichtbaren Boden (setzeBoden); solange die Maske lädt, nichts */
.dzboden{pointer-events:none}.boden .dzboden,.boden.dzboden{-webkit-mask:var(--boden,linear-gradient(transparent,transparent)) 0 0/100% 100% no-repeat;mask:var(--boden,linear-gradient(transparent,transparent)) 0 0/100% 100% no-repeat}
.dzst>.auto{transition:opacity .5s}
.dzst>.auto.weg{opacity:0}
/* Schnee und Nebel sind oben hell: dort abdunkeln, damit die weiße Kopfzeile lesbar bleibt */
.dzst[data-wetter~=schnee] .dzw::after,.dzst[data-wetter~=nebel] .dzw::after{content:"";position:absolute;inset:0;background:linear-gradient(rgba(10,14,28,.5),transparent 26%)}
/* Wetter über dem Bild: bewegt wird nur per transform und opacity, ohne passendes Wetter gibt es keine Ebene */
.dzw{position:absolute;inset:0;overflow:hidden;pointer-events:none}.dzw>i{display:none;position:absolute}
.dzw>.wr,.dzw>.ws{inset:-320px -12% -10%}.dzw>.wr2,.dzw>.ws2{opacity:.6}
.dzw>.wr{background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='220' height='300'%3E%3Cg stroke='%23dfe9f5' stroke-width='1.2' stroke-linecap='round'%3E%3Cpath d='M18 20v34M61 118v26M97 44v38M142 190v30M176 82v34M205 236v28M38 222v36M118 262v24' opacity='.55'/%3E%3Cpath d='M80 176v18M160 12v20M12 142v18M190 158v16M130 112v18M60 278v16' opacity='.3'/%3E%3C/g%3E%3C/svg%3E");animation:dzwr .75s linear infinite}.dzw>.wr2{background-size:154px 210px;animation:dzwr2 .85s linear infinite}
.dzw>.ws{background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='260' height='300'%3E%3Cg fill='%23fff'%3E%3Ccircle cx='24' cy='30' r='2.4'/%3E%3Ccircle cx='92' cy='74' r='1.7'/%3E%3Ccircle cx='158' cy='22' r='2'/%3E%3Ccircle cx='226' cy='96' r='2.6'/%3E%3Ccircle cx='54' cy='142' r='2'/%3E%3Ccircle cx='134' cy='168' r='2.7'/%3E%3Ccircle cx='204' cy='204' r='1.8'/%3E%3Ccircle cx='30' cy='236' r='1.6'/%3E%3Ccircle cx='100' cy='258' r='2.3'/%3E%3Ccircle cx='178' cy='276' r='1.6'/%3E%3C/g%3E%3C/svg%3E");animation:dzws 11s linear infinite}.dzw>.ws2{background-size:156px 180px;animation:dzws2 13s linear infinite}
.dzw>.wn{inset:0 -20%;background:radial-gradient(60% 34% at 30% 62%,rgba(222,228,236,.62),transparent),radial-gradient(56% 30% at 74% 46%,rgba(222,228,236,.58),transparent),linear-gradient(rgba(214,221,230,.62),rgba(214,221,230,.42));animation:dzwn 48s ease-in-out infinite alternate}
.dzst[data-zeit=abend] .wn{opacity:.5}.dzst[data-zeit=nacht] .wn{opacity:.24}
.dzw>.wb{inset:0;background:#E8EEFF;opacity:0;animation:dzwb 13s linear infinite}
.dzst[data-wetter~=regen] .wr:not(.wr2),.dzst[data-wetter~=stark] .wr2,.dzst[data-wetter~=schnee] .ws,.dzst[data-wetter~=nebel] .wn,.dzst[data-wetter~=blitz] .wb{display:block}
@keyframes dzwr{from{transform:rotate(7deg)}to{transform:rotate(7deg) translateY(300px)}}
@keyframes dzwr2{from{transform:rotate(7deg)}to{transform:rotate(7deg) translateY(210px)}}
@keyframes dzws{from{transform:none}50%{transform:translate(16px,150px)}to{transform:translateY(300px)}}
@keyframes dzws2{from{transform:none}50%{transform:translate(-12px,90px)}to{transform:translateY(180px)}}
@keyframes dzwn{from{transform:translateX(-8%)}to{transform:translateX(8%)}}
@keyframes dzwb{0%,61%,63.5%,100%{opacity:0}61.6%{opacity:.4}62.4%{opacity:.08}62.8%{opacity:.28}}
.dzsch{position:absolute;z-index:1;inset:0;pointer-events:none}.dzsch>*{pointer-events:auto}
.dzr,.dzl{position:absolute;transform:translate(-50%,-50%);display:flex;align-items:center;white-space:nowrap;color:#fff;background:rgba(18,19,36,.74);box-shadow:inset 0 0 0 1px rgba(255,255,255,.18),0 8px 24px rgba(5,6,18,.35)}
.dzr{height:46px;padding:0 16px 0 12px;gap:8px;border-radius:99px;font-size:16px;font-weight:500;cursor:pointer;transition:background .3s,color .3s}
.dzr ha-icon{--mdc-icon-size:20px;flex:none}.dzr b{font-weight:600;font-variant-numeric:tabular-nums}.dzr b:empty{display:none}
.dzr.an{background:var(--hv-warm);color:#1C1608}
.dzr.ohne{height:32px;padding:0 13px;font-size:14px;background:rgba(18,19,36,.6)}.dzr.ohne ha-icon{display:none}
.dzr .auf{width:9px;height:9px;border-radius:50%;background:var(--hv-alert);box-shadow:0 0 0 2px rgba(18,19,36,.5)}
.dzr.busy{opacity:.7}
.dzl{gap:10px;padding:9px 16px 9px 12px;border-radius:18px;text-align:left;line-height:1.2}
.dzl ha-icon{--mdc-icon-size:24px;flex:none;color:var(--hv-warm)}.dzl.auto ha-icon{color:var(--hv-ok)}
.dzl b{display:block;font-size:16px;font-weight:600}.dzl small{display:block;font-size:14px;color:var(--hv-dim)}.dzl small:empty{display:none}
.narrow .dzst .dzr{height:36px;padding:0 12px 0 9px;gap:6px;font-size:14px}.narrow .dzst .dzr.ohne{height:26px;padding:0 9px;font-size:12px}
.app.f-mittel .dzst .dzr{height:40px;font-size:15px}
@media (prefers-reduced-motion:reduce){.dzst>img{transition:none!important}.dzw>i{animation:none}}
`);

/* ---------- Tageszeit ---------- */
/** „tag“, „abend“ (Dämmerung) oder „nacht“ nach der Höhe der Sonne; ohne Standort nach der Uhr. wann = früherer Zeitpunkt (Zeitreise).
 *  morgen: Es gibt ein Morgenbild; dann „morgen“, solange die Sonne vormittags tief steht. */
function tageszeit(h, wann = null, morgen = false) {
  const s = wann ? null : h.states["sun.sun"], loc = homeLoc(h);
  let hoehe = s ? Number(s.attributes.elevation) : NaN, az = s ? Number(s.attributes.azimuth) : NaN;
  if (loc && !Number.isFinite(hoehe)) ({ el: hoehe, az } = sunPos(wann || new Date(), loc.lat, loc.lon));
  if (!Number.isFinite(hoehe)) { const st = (wann || new Date()).getHours(); return st >= 8 && st < 17 ? "tag" : st >= 6 && st < 21 ? "abend" : "nacht"; }
  if (morgen && az < 180 && hoehe > -3 && hoehe <= 8) return "morgen";
  return hoehe > 4 ? "tag" : hoehe > -8 ? "abend" : "nacht";
}

/* ---------- Wetter ---------- */
/** Zustand der Wetter-Entität → [Bild, Ebenen über dem Bild]; bei Sonne und leichter Bewölkung nichts */
const WETTER = { cloudy: ["bedeckt", ""], "windy-variant": ["bedeckt", ""], fog: ["bedeckt", "nebel"], lightning: ["bedeckt", "blitz"], rainy: ["regen", "regen"],
  pouring: ["regen", "regen stark"], hail: ["regen", "regen stark"], "lightning-rainy": ["regen", "regen stark blitz"], snowy: ["schnee", "schnee"], "snowy-rainy": ["regen", "regen schnee"] };
/** Hat die Ansicht Wetterbilder („tag_regen“ …)? */
const mitWetter = (a) => Object.keys(a.bilder).some((k) => k.includes("_"));
/** [Bild, Ebenen] für eine Ansicht; ohne Wetterbilder bleibt es beim klaren Himmel, dazu passt kein Regen */
const wetterlage = (h, L, a) => (mitWetter(a) && WETTER[(h.states[weatherIdOf(h, L)] || {}).state]) || ["", ""];

/* ---------- Licht je Raum als ein Wert ---------- */
/** { an: Lampen an, pct: mittlere Helligkeit der eingeschalteten (ohne Angabe 100), 0 = alles aus } */
function raumLicht(h, a) {
  const an = a.lights.filter((e) => isOn(h.states[e]));
  if (!an.length) return { an: 0, pct: 0 };
  const hell = (e) => { const b = Number(h.states[e].attributes.brightness); return Number.isFinite(b) && b > 0 ? (b / 255) * 100 : 100; };
  return { an: an.length, pct: Math.max(1, Math.round(an.reduce((s, e) => s + hell(e), 0) / an.length)) };
}
/** Raum dimmen: nur die eingeschalteten Lampen, ist alles aus, alle. pct = null: einschalten wie zuletzt. */
function setzeRaumLicht(p, a, pct) {
  const h = p._hass, an = a.lights.filter((e) => isOn(h.states[e]));
  if (pct === 0) { if (an.length) p._call("light", "turn_off", { entity_id: an }); return; }
  p._call("light", "turn_on", { entity_id: an.length ? an : a.lights, ...(pct === null ? {} : { brightness_pct: pct }) });
}
/** So viele Räume mit Licht */
const lichtAnzahl = (p) => p._model.visibleAreas.filter((a) => a.lights.some((e) => isOn(p._hass.states[e]))).length;

/* ---------- Autos ---------- */
const norm = (s) => String(s || "").toLowerCase().replace(/[^a-z0-9äöüß]+/g, " ").trim();
const UHR = new Intl.DateTimeFormat("de-DE", { hour: "2-digit", minute: "2-digit" });
const DA = new Set(["home", "on", "true", "zuhause"]), WEG = new Set(["not_home", "off", "false"]);
/** Ist ein Auto mit diesem Zustand weg? Unbekannt oder ohne Angabe: Auto zeigen; andere Zonen von device_tracker und person heißen „weg“ */
const autoWeg = (eid, ort) => !DA.has(ort) && (WEG.has(ort) || (/^(device_tracker|person)\./.test(eid) && !["unavailable", "unknown"].includes(ort)));
/** Meldung des Backends zur Wallbox; im Tagesrückblick (design-tag.js) gilt sie nicht, sie kennt nur jetzt */
const wbMeldung = (p) => (!p._damals && ALARMS && ALARMS.wallbox) || {};
/** Zuordnung eines Autos im Paket (Einstellungen → Hauspaket); dazu die Wallbox, wenn evcc gerade dieses Auto meldet. */
function autoStand(p, auto) {
  const h = p._hass, Z = ((p._layout.hauspaket || {}).autos || {})[auto.id] || {}, wb = (p._model.tech || {}).wb;
  const S = wbMeldung(p), v = norm(S.vehicle), n = norm(auto.name);
  const amKabel = !!(wb && v && n && (v.includes(n) || n.includes(v)) && S.connected);
  const st = Z.da && h.states[Z.da], weg = !!st && autoWeg(Z.da, st.state);
  const soc = Z.soc ? num(h.states[Z.soc]) : amKabel ? num(h.states[wb.soc]) : null;
  return { da: amKabel || !weg, soc, eid: Z.soc || (amKabel ? wb.soc : "") || Z.da || "", sub: amKabel ? ladeText(p) : "" };
}
const autoWatch = (p) => {
  const wb = (p._model.tech || {}).wb;
  return [...Object.values((p._layout.hauspaket || {}).autos || {}).flatMap((a) => [a.soc, a.da]), ...(wb ? [wb.soc, wb.power, wb.charging, wb.connected] : [])].filter(Boolean);
};
/** „lädt mit 7,4 kW“, „lädt ab 01:00“, „angesteckt“ oder "" */
function ladeText(p) {
  const wb = (p._model.tech || {}).wb, h = p._hass, S = wbMeldung(p);
  if (!wb) return "";
  const st = wb.power && h.states[wb.power], w = num(st), kw = w === null ? null : st.attributes.unit_of_measurement === "kW" ? w : w / 1000;
  if (wb.charging ? isOn(h.states[wb.charging]) : kw !== null && kw > 0.05) return kw ? `lädt mit ${NF1.format(kw)} kW` : "lädt";
  if (S.start && S.start * 1000 > Date.now()) return `lädt ab ${UHR.format(S.start * 1000)}`;
  return (wb.connected && isOn(h.states[wb.connected])) || S.connected ? "angesteckt" : "";
}

/* ---------- Aufbau ---------- */
const pz = (v, g) => `${((v / g) * 100).toFixed(2)}%`;
const lage = (o, a) => `left:${pz(o.x, a.w)};top:${pz(o.y, a.h)}`;
/** Ansicht im Paket: „wand“, „handy“ …, „etage:<id>“ oder „nah:<raum>“ (Raum aus der Nähe); null, wenn es sie nicht gibt */
function ansicht(L, key) {
  const haus = paketHaus(L);
  if (!haus) return null;
  if (key.startsWith("etage:")) return haus.etagen.find((e) => e.id === key.slice(6)) || null;
  return (key.startsWith("nah:") ? (haus.nah || {})[key.slice(4)] : (haus.aussen || {})[key]) || null;
}

/** Raumschild: tippen schaltet das Licht, lange tippen öffnet den Raum. Ohne Lampen führt es gleich zum Raum. */
function raumSchild(p, a, o = {}) {
  const mit = a.lights.length > 0;
  return `<div class="dzr${mit ? "" : " ohne"}${o.cls ? ` ${o.cls}` : ""}" data-u="dzraum" data-area="${esc(a.id)}" data-long="raum" role="button" tabindex="0" ${mit ? 'data-act="area-lights"' : `data-act="go" data-to="raum/${esc(a.id)}"`}${o.stil ? ` style="${o.stil}"` : ""}>
    ${icon("mdi:lightbulb")}<span>${esc(a.name)}</span>${o.ohneTemp ? "" : "<b></b>"}<i class="auf" hidden title="Fenster oder Tür offen"></i></div>`;
}
function updateRaumSchild(el, p) {
  const h = p._hass, a = p._model.areas.get(el.dataset.area);
  if (!a) return;
  const an = raumLicht(h, a).an > 0, t = num(h.states[a.tempId]), auf = a.contacts.some((e) => isOn(h.states[e]));
  el.classList.toggle("an", an);
  if (a.lights.length) el.setAttribute("aria-pressed", an);
  setText(el, "b", t === null ? "" : `${NF1.format(t)}°`);
  setHidden(el.querySelector(".auf"), !auf);
  el.setAttribute("aria-label", `${a.name}${t === null ? "" : `, ${NF1.format(t)} Grad`}${a.lights.length ? `, Licht ${an ? "an" : "aus"}` : ""}${auf ? ", Fenster oder Tür offen" : ""}`);
}

/** Bühne; o: { schilder (Räume und Autos), rolloTipp (Fenster führen zur Beschattung), ohneTemp, raum(Bereich, Lage) für eigene Raumschilder ("" = keins),
 *  ohneBindung (nicht selbst aktualisieren, das macht grundriss.js), tonnen (Mülltonnen vor der Abfuhr zeigen, Bindung dzton), unter (HTML zwischen Bild und Schildern), dazu (weiteres HTML bei den Schildern) } */
function buehneHTML(p, key, o = {}) {
  useCss(STIL);
  const L = p._layout, a = ansicht(L, key);
  if (!a) return "";
  const bereich = (r) => p._model.areas.get(raumBereich(L, r.id));
  const ebene = (cls, x, id, area = "") => `<img class="${cls}" alt="" data-id="${esc(id)}"${area ? ` data-bereich="${esc(area)}"` : ""} style="${lage(x, a)};width:${pz(x.w, a.w)}">`;
  // Mehrere Räume im Paket können zu einem Bereich gehören: ein Schild je Bereich
  const gezeigt = new Set();
  const schild = (r) => {
    const b = bereich(r);
    if (b && gezeigt.has(b.id)) return "";
    if (b) { gezeigt.add(b.id); return o.raum ? o.raum(b, lage(r, a)) : raumSchild(p, b, { stil: lage(r, a), ohneTemp: o.ohneTemp }); }
    return key.startsWith("etage:") && !o.raum ? `<span class="dzr ohne" style="${lage(r, a)}">${esc(r.name)}</span>` : "";
  };
  const autos = a.autos || [];
  // Autos und Tonnen über allen Lichtebenen: Diese sind ohne sie gerechnet, sonst scheint das angeleuchtete Pflaster durch die Karosserie
  return `<div class="dzst"${o.ohneBindung ? "" : ' data-u="dzst"'} data-ansicht="${esc(key)}" style="--ar:${a.w}/${a.h}"><img class="grund" alt="">
    ${o.tonnen && (a.tonnen || []).length ? '<i data-u="dzton" data-neu="termine takt" hidden></i>' : ""}${a.effekt ? ebene("licht effekt", a.effekt, "effekt") : ""}
    ${a.raeume.filter((r) => r.licht && bereich(r) && bereich(r).lights.length).map((r) => ebene("licht", r.licht, r.id, bereich(r).id)).join("")}
    ${a.weihnacht ? ebene("licht weihnacht", a.weihnacht, "weihnacht") : ""}${rolloEbenen(p, a)}
    ${autos.filter((x) => x.ebene).map((x) => ebene("auto weg", x.ebene, x.id)).join("")}
    ${(a.tonnen || []).map((x) => ebene("auto tonne weg", x.ebene, x.art)).join("")}
    ${mitWetter(a) ? '<div class="dzw" aria-hidden="true"><i class="wr"></i><i class="wr wr2"></i><i class="ws"></i><i class="ws ws2"></i><i class="wn"></i><i class="wb"></i></div>' : ""}${o.unter || ""}${o.rolloTipp ? `<div class="dzsch">${rolloTippHTML(p, a)}</div>` : ""}${o.schilder ? `<div class="dzsch">${a.raeume.map(schild).join("")}${autos.map((x) => `<button class="dzl auto" data-auto="${esc(x.id)}" data-act="more" style="left:min(${pz(x.x, a.w)},var(--dzmax,100%));top:min(${pz(x.y, a.h)},var(--dzunten,100%))" hidden></button>`).join("")}${o.dazu || ""}</div>` : ""}</div>`;
}

/** Lage der Ansicht: { zeit, bild (Schlüssel im Paket, z. B. „tag_regen“), ebenen (Regen, Schnee … darüber) } */
function bildLage(p, a, h = p._hass, wann = null) {
  // Unter Wolken gibt es keine Morgensonne: dann das trübe Bild von Tag oder Abend
  const [wetter, ebenen] = wetterlage(h, p._layout, a), zeit = tageszeit(h, wann, !!a.bilder.morgen && !wetter);
  return { zeit, bild: wetter ? `${zeit}_${wetter}` : zeit, ebenen };
}
/** Bild einsetzen, sobald es geladen ist; ein inzwischen überholtes Bild wird übergangen. */
function setzeBild(p, img, name) {
  if (!name || img._name === name) return;
  img._name = name;
  paketBild(p._hass, p._layout, name).then((u) => { if (img._name === name) { img.src = u; img.classList.add("da"); } })
    .catch((err) => { if (img._name === name) img._name = ""; console.warn("Haus Visualisierung:", err); });
}
/* Neuaufbau derselben Seite (z. B. Termine geladen): Das Panel ersetzt sein ganzes HTML. Neue Bilder wären erst leer und
 * blendeten dann ein, das Hintergrundbild flackerte. Deshalb ziehen die vorhandenen <img> der Bühnen in den neuen Stand um. */
/** Bilder aller Bühnen unter root: Map Platz → <img>. Platz = Paket, Ansicht, Ebene; gleiche Plätze werden durchgezählt. */
function buehnenBilder(root, L) {
  const m = new Map();
  root.querySelectorAll(".dzst img").forEach((img) => {
    const rollo = img.closest(".dzro"), art = img.className.split(" ").filter((c) => c !== "da" && c !== "weg").join(" ");
    const platz = [paketId(L), img.closest(".dzst").dataset.ansicht, art, img.dataset.id || "", img.dataset.bereich || "", rollo ? rollo.dataset.rollo : ""].join("|");
    let n = 0;
    while (m.has(`${platz}|${n}`)) n++;
    m.set(`${platz}|${n}`, img);
  });
  return m;
}
/** Vorhandene Bilder (buehnenBilder vor dem Neuaufbau) anstelle der neuen einsetzen; den Stand führen danach die Bindungen nach. */
function bilderUebernehmen(root, L, alt) {
  if (alt.size) for (const [k, neu] of buehnenBilder(root, L)) if (alt.has(k)) neu.replaceWith(alt.get(k));
}
/** Sichtbarer Boden der Etage (Paket: `boden`) als Maske: el bekommt --boden und, sobald das Bild da ist, wirkt sie auf alle
 *  .dzboden darin; bis dahin bleiben sie leer. Ohne Bild im Paket oder bei einem Fehler entfällt die Klasse „boden“. */
function setzeBoden(p, el, key) {
  const name = (ansicht(p._layout, key) || {}).boden;
  if (!name || el._boden === name) return;
  el._boden = name;
  const setze = (u) => { el.style.setProperty("--boden", `url("${u}")`); el.classList.add("boden"); };
  const da = paketBildDa(p._layout, name);
  if (da) { setze(da); return; }  // schon geladen: gleich setzen, sonst blinkt der Boden bei jedem Neuaufbau der Seite
  paketBild(p._hass, p._layout, name).then(setze)
    .catch((err) => { el._boden = ""; el.classList.remove("boden"); console.warn("Haus Visualisierung:", err); });
}
/** Zusatzbild einer Bühne (Mülltonne, leuchtender Bildschirm) zeigen oder ausblenden; wann, weiß die Seite. */
function setzeEbene(p, el, art, an) {
  const a = ansicht(p._layout, el.dataset.ansicht), effekt = art === "effekt", x = a && (effekt ? a.effekt : ((a.tonnen || []).find((t) => t.art === art) || {}).ebene);
  const img = x && el.querySelector(effekt ? ".effekt" : `.tonne[data-id="${art}"]`);
  if (!img) return;
  if (an) setzeBild(p, img, bildZu(x.bilder, bildLage(p, a).bild));
  if (effekt) img.style.opacity = an ? 1 : 0; else img.classList.toggle("weg", !an);
}
/** Mülltonnen einer Bühne nach dem Abfuhrkalender zeigen oder ausblenden; liefert die Ebenen der gezeigten. */
function zeigeTonnen(p, st) {
  const l = (ansicht(p._layout, st.dataset.ansicht) || {}).tonnen || [], da = l.length ? tonnenDraussen(p._hass, p._layout) : new Set();
  for (const t of l) setzeEbene(p, st, t.art, da.has(t.art));
  return l.filter((t) => da.has(t.art)).map((t) => t.ebene);
}
/** Deckkraft einer Lichtebene: schon schwaches Licht ist zu sehen, am Tag fällt es weniger auf. */
const staerke = (pct, zeit) => (pct <= 0 ? 0 : (0.4 + (0.6 * pct) / 100) * (zeit === "tag" ? 0.7 : 1));

function buehneWatch(el, p) {
  const a = ansicht(p._layout, el.dataset.ansicht), wetter = a && mitWetter(a) ? weatherIdOf(p._hass, p._layout) : "";
  const ids = [...el.querySelectorAll("[data-bereich]")].flatMap((i) => (p._model.areas.get(i.dataset.bereich) || { lights: [] }).lights);
  return ["sun.sun", ...(wetter ? [wetter] : []), ...(a && a.weihnacht ? weihnachtWatch(p._layout) : []), ...new Set([...ids, ...rolloWatch(p, a)]), ...(el.querySelector("[data-auto],.auto") ? autoWatch(p) : [])];
}
/** h und wann: Zustände und Zeitpunkt der Zeitreise am Grundriss; im Tagesrückblick der Übersicht stecken beide in p (design-tag.js) */
function updateBuehne(el, p, h = p._hass, wann = p._damals ? p._damals.wann : null) {
  const a = ansicht(p._layout, el.dataset.ansicht);
  if (!a) return;
  const { zeit, bild, ebenen } = bildLage(p, a, h, wann);
  el.dataset.zeit = zeit;
  if ((el.dataset.wetter || "") !== ebenen) el.dataset.wetter = ebenen;
  setzeBild(p, el.querySelector(".grund"), grundBild(a, jahreszeit(p._layout, wann), bild) || bildZu(a.bilder, bild));
  const kette = a.weihnacht && el.querySelector(".weihnacht");
  if (kette) {
    const an = weihnachtAn(h, p._layout, zeit, wann);
    const name = an ? bildZu(a.weihnacht.bilder, bild) : "", s = an ? (zeit === "tag" || zeit === "morgen" ? 0.6 : 1) : 0;
    if (an) setzeBild(p, kette, name);
    kette.style.opacity = s;
    lichtAufRollos(el, p, a, name, s);
  }
  el.querySelectorAll(".licht[data-bereich]").forEach((img) => {
    const area = p._model.areas.get(img.dataset.bereich), r = a.raeume.find((x) => x.id === img.dataset.id);
    const s = area && r ? staerke(raumLicht(h, area).pct, zeit) * lichtRest(p, a, r.id) : 0;
    if (s) setzeBild(p, img, bildZu(r.licht.bilder, bild));
    img.style.opacity = s;
  });
  // Mülltonnen vor der Abfuhr: welche zu sehen sind, bestimmt der Kalender (setzeEbene), das Bild folgt hier der Lage
  for (const t of a.tonnen || []) { const img = el.querySelector(`.tonne[data-id="${t.art}"]`); if (img && !img.classList.contains("weg")) setzeBild(p, img, bildZu(t.ebene.bilder, bild)); }
  updateRollos(el, p, a, bild, wann, (img, name) => setzeBild(p, img, name));
  for (const x of a.autos || []) {
    const S = autoStand(p, x), img = el.querySelector(`img.auto[data-id="${x.id}"]`), sch = el.querySelector(`[data-auto="${x.id}"]`);
    if (img) { if (S.da) setzeBild(p, img, bildZu(x.ebene.bilder, bild)); img.classList.toggle("weg", !S.da); }
    if (!sch) continue;
    setHidden(sch, !S.da || (S.soc === null && !S.sub));
    sch.dataset.eid = S.eid;
    setHtml(sch, `${icon("mdi:car-electric")}<span><b>${esc(x.name)}${S.soc === null ? "" : ` ${NF0.format(S.soc)} %`}</b><small>${esc(S.sub)}</small></span>`);
  }
}
/** Beim Ziehen an einer Lichtsäule das Bild gleich mitnehmen */
function buehneVorschau(p, areaId, pct) {
  p.shadowRoot.querySelectorAll(`.dzst .licht[data-bereich="${areaId}"]`).forEach((img) => { if (img.src) img.style.opacity = staerke(pct, img.parentNode.dataset.zeit); });
}

export { ansicht, autoStand, autoWatch, autoWeg, bilderUebernehmen, buehneHTML, buehnenBilder, buehneVorschau, buehneWatch, ladeText, lichtAnzahl, raumLicht, raumSchild, setzeBild, setzeBoden, setzeEbene, setzeRaumLicht, tageszeit, updateBuehne, updateRaumSchild, zeigeTonnen };
