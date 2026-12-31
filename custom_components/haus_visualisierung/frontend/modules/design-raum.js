/* Haus Visualisierung – Raumseite im Design „3D-Haus“: der Raum aus der Nähe (Hauspaket „nah“, sonst der Ausschnitt des
 * Etagenbilds), dessen Licht mit den Lampen heller und dunkler wird. Schilder an Fenstern, Türen, Meldern und Lautsprechern,
 * daneben Heizung, je Lampe und Rollo eine Säule und der Verlauf der letzten 24 Stunden. Darunter die bisherige Raumseite. */

import { dom, entName, esc, icon, isOn, NF0, NF1, num, setHidden, setHtml, setText } from "./grundlagen.js";
import { ansicht, buehneHTML, buehneVorschau, raumLicht, setzeRaumLicht } from "./buehne.js";
import { weckCardHTML } from "./aufwachen.js";
import { istOffen } from "./design-fachseiten.js";
import { buehnenSeite, kopfHTML, raeumeVon, rahmenHTML, raumAusschnitt, schildHTML, setzeSchild, zurueckKnopf } from "./design-rahmen.js";
import { sollKarte, sollRaeume } from "./design-seiten.js";
import { trendEnsure, trendSeries } from "./klima.js";
import { msPlayers } from "./musik.js";
import { reglerAn, reglerSetzen, rolloHTML, saeuleHTML } from "./regler.js";
import { fahreRollos, position } from "./rollos.js";
import { defCss, useCss } from "./stile.js";
import { trendPath } from "./verlauf.js";

const STIL = defCss("design-raum", `
.dnraum .dnr .dzsoll{padding:16px 22px}.dnraum .dnr .dzsoll .rgd{width:186px;margin-top:2px}
.dnraum .dzs{--sb:46px;gap:12px 9px;grid-auto-rows:auto;grid-template-columns:repeat(var(--n),minmax(0,1fr))}.dnraum .dnr .dzs .saeule{height:128px;flex:none;border-radius:20px}.dnraum .dzs .rgs b{font-size:14px;margin-top:7px}
.dnverl svg{display:block;width:100%;height:52px;margin-top:8px;overflow:visible}.dnverl path{fill:none;stroke:var(--hv-heat);stroke-width:3;vector-effect:non-scaling-stroke;stroke-linecap:round;stroke-linejoin:round}
/* Doppelt: Zurück, Klima und Licht stehen oben, Szenen nur, wenn dort alle Platz haben */
.dnraum~.dzrest .hero :is(.iconbtn[data-to=""],.hero-clim>:is(.ht,.hh),.pbtn.hl),.app:not(.narrow) .dnraum~.dzrest .hero .crumb,.dnraum.alleszenen~.dzrest .hero .schip[data-act=run]{display:none}
.dnspiel{padding:10px 12px 10px 18px!important}
.dnraum .dzkopf .dnb{max-width:190px}.dnraum .dzkopf .dnb span,.dnraumk .dnb span{overflow:hidden;text-overflow:ellipsis}
.dnraumk{display:flex;gap:8px}.dnraumk .dnb{flex:1 1 0;min-width:0}.dnraumk .dnb.rund{flex:none}
@media (max-height:860px){.app:not(.narrow) .dnraum .dnr .dzsoll .rgd{width:164px}.app:not(.narrow) .dnraum .dnr .dzs .saeule{height:104px}}
@media (max-height:730px){.app:not(.narrow) .dnraum .dnverl{display:none}}
`);

/** Lampen und Rollos des Raums, höchstens zehn (alle stehen darunter) */
const regler = (a) => [...a.lights.map((e) => ({ e, licht: true })), ...a.covers.map((e) => ({ e }))].slice(0, 10);
const einLicht = (e) => ({ lights: [e] });
const spieler = (p, a) => { const l = msPlayers(p._hass, p._layout).filter((r) => r.area === a.id && r.kind === "musik"); return l.find((r) => (p._hass.states[r.eid] || {}).state === "playing") || l[0] || null; };
const etageName = (p, a) => { const f = p._model.floors.find((x) => x.areas.includes(a)); return f ? f.name : ""; };

/** Bild zum Raum: { key, a, fok } oder null, wenn der Bereich keinem Raum im Paket zugeordnet ist */
function raumBild(p, haus, area) {
  const id = raeumeVon(p._layout, area).find((r) => ansicht(p._layout, `nah:${r}`));
  if (!id) return raumAusschnitt(p, haus, area);
  const a = ansicht(p._layout, `nah:${id}`), r = a.raeume.find((x) => x.id === id) || { x: a.w * 0.4, y: a.h / 2 };
  return { key: `nah:${id}`, a, fok: { x: r.x / a.w, y: r.y / a.h, zh: 1.6 } };
}

const KONTAKT = { fenster: { ic: ["mdi:window-closed-variant", "mdi:window-open-variant"], dc: ["window", "opening"], t: "Fenster" },
  tuer: { ic: ["mdi:door-closed", "mdi:door-open"], dc: ["door", "opening"], t: "Tür" }, tor: { ic: ["mdi:garage-variant", "mdi:garage-open-variant"], dc: ["garage_door", "garage", "gate"], t: "Tor" } };
/** Schilder: je Punkt ein eigener Kontakt der passenden Art, solange es welche gibt */
function schilder(p, a, bild) {
  const h = p._hass, frei = [...a.contacts, ...a.covers.filter((e) => ["garage", "gate"].includes(h.states[e] && h.states[e].attributes.device_class))];
  const rauch = (a.groups.safety || []).find((e) => ["smoke", "gas", "carbon_monoxide"].includes(h.states[e] && h.states[e].attributes.device_class)), M = spieler(p, a);
  const mehr = (e) => `data-act="more" data-eid="${esc(e)}"`;
  return (bild.a.punkte || []).map((x) => {
    const K = KONTAKT[x.art];
    if (K) {
      const i = frei.findIndex((e) => K.dc.includes((h.states[e] || { attributes: {} }).attributes.device_class));
      if (i < 0) return "";
      const [e] = frei.splice(i, 1);
      return schildHTML(x, bild.a, { u: "dnkon", ic: K.ic[0], t: x.name || entName(h, e, a) || K.t, daten: `data-eid="${esc(e)}" data-art="${x.art}"`, attr: mehr(e) });
    }
    if (x.art === "melder" && rauch) return schildHTML(x, bild.a, { u: "dnmel", ic: "mdi:smoke-detector-variant", t: "Rauchmelder", daten: `data-eid="${esc(rauch)}"`, attr: mehr(rauch) });
    if (x.art === "lautsprecher" && M) return schildHTML(x, bild.a, { u: "dnlaut", ic: "mdi:speaker", t: M.name, f: "#C9B8FF", daten: `data-area="${esc(a.id)}"`, attr: 'data-act="go" data-to="musik"' });
    return "";
  }).join("");
}

function raum3d(p, haus, a) {
  const bild = raumBild(p, haus, a.id);
  if (!bild) return "";
  useCss(STIL);
  const h = p._hass, eng = p._isNarrow, id = esc(a.id), heiz = sollRaeume(p).find((x) => x.a.id === a.id), R = regler(a), hatPunkt = (bild.a.punkte || []).some((x) => x.art === "lautsprecher");
  const alleSzenen = [...a.pins, ...(a.groups.scene || [])].filter((e) => ["scene", "script"].includes(dom(e)) && h.states[e]), szenen = alleSzenen.slice(0, eng ? 2 : 3);
  const knoepfe = szenen.map((e) => `<button class="dnb" data-act="run" data-eid="${esc(e)}">${icon(h.states[e].attributes.icon || (dom(e) === "script" ? "mdi:script-text-play" : "mdi:palette"))}<span>${esc(entName(h, e, a))}</span></button>`).join("")
    + (a.lights.length ? `<button class="dnb${eng && szenen.length ? " rund" : ""}" data-u="dnlicht" data-act="area-lights" data-area="${id}" data-kurz="${eng && szenen.length ? 1 : ""}">${icon("mdi:lightbulb-group")}<span></span></button>` : "");
  const saeulen = R.length ? `<section class="glass dzk"><h2>${a.lights.length && a.covers.length ? "Licht und Rollos" : a.lights.length ? "Licht" : "Rollos"}</h2><div class="dzs" data-u="dnsaeul" data-area="${id}" style="--n:${Math.max(3, Math.min(5, R.length))}">${R.map(({ e, licht }) => {
    const name = entName(h, e, a);
    return licht ? saeuleHTML({ id: e, v: raumLicht(h, einLicht(e)).pct, name, icon: h.states[e].attributes.icon }) : rolloHTML({ id: e, v: position(h.states[e]) ?? 100, name });
  }).join("")}</div></section>` : "";
  const verlauf = a.tempId ? `<section class="glass dzk dnverl" data-u="dnverl" data-area="${id}"><h2>Letzte 24 Stunden<small></small></h2><svg viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true"><path d=""/></svg></section>` : "";
  const musik = spieler(p, a) && (eng || !hatPunkt) ? `<section class="glass dzk dnspiel" data-u="dnspiel" data-area="${id}" hidden></section>` : "";
  return rahmenHTML(p, { cls: `dnraum${szenen.length === alleSzenen.length ? " alleszenen" : ""}`, fok: bild.fok, hoehe: 330,
    kopf: kopfHTML(p, a.name, `<div data-u="dnrkl" data-area="${id}"></div>${eng ? "" : `<div>${esc(etageName(p, a))}</div>`}`, knoepfe, { vorn: zurueckKnopf() }),
    bild: buehneHTML(p, bild.key, { schilder: true, raum: () => "", dazu: schilder(p, a, bild) }),
    oben: eng && knoepfe ? `<div class="dnraumk">${knoepfe}</div>` : "",
    rechts: `${weckCardHTML(p, a.id)}${eng ? saeulen : ""}${heiz ? sollKarte(p, heiz, "Heizung") : ""}${eng ? "" : saeulen}${musik}${verlauf}` });
}
/** Raumseite; bisher() baut die bisherige Seite */
function raumSeite(p, id, bisher) {
  const a = p._model.areas.get(id);
  return a ? buehnenSeite(p, a.name, null, bisher, (haus) => raum3d(p, haus, a)) : bisher();
}

/* ---------- Aktualisieren ---------- */
const bereich = (el, p) => p._model.areas.get(el.dataset.area);
function updateKlima(el, p) {
  const a = bereich(el, p), t = a && num(p._hass.states[a.tempId]), f = a && num(p._hass.states[a.humId]);
  setText(el, null, [Number.isFinite(t) ? `${NF1.format(t)}°` : "", Number.isFinite(f) ? `${p._isNarrow ? "" : "Luftfeuchte "}${NF0.format(f)} %` : ""].filter(Boolean).join(p._isNarrow ? "  " : ", "));
}
function updateKontakt(el, p) {
  const o = istOffen(p._hass.states[el.dataset.eid]), K = KONTAKT[el.dataset.art];
  el.classList.toggle("warnt", o === true);
  setzeSchild(el, { s: o === null ? "nicht erreichbar" : o ? "offen" : "geschlossen", ic: K.ic[o ? 1 : 0], f: o ? "var(--hv-alert)" : o === null ? "var(--hv-dim)" : "var(--hv-ok)" });
}
function updateMelder(el, p) {
  const st = p._hass.states[el.dataset.eid], an = isOn(st), weg = !st || st.state === "unavailable";
  el.classList.toggle("warnt", an);
  setzeSchild(el, { s: an ? "Alarm!" : weg ? "nicht erreichbar" : "alles gut", f: an ? "var(--hv-alert)" : weg ? "var(--hv-dim)" : "var(--hv-ok)" });
}
const titelVon = (st) => (st && st.attributes && (st.attributes.media_title || st.attributes.media_channel || st.attributes.source)) || "";
function updateLaut(el, p) {
  const a = bereich(el, p), M = a && spieler(p, a), st = M && p._hass.states[M.eid], an = !!st && st.state === "playing";
  if (M) setzeSchild(el, { t: (an && titelVon(st)) || M.name, s: an ? `${titelVon(st) ? M.name + " spielt" : "spielt"}` : st && st.state === "paused" ? "pausiert" : "aus" });
}
function updateSpieler(el, p) {
  const a = bereich(el, p), M = a && spieler(p, a), st = M && p._hass.states[M.eid], da = !!st && ["playing", "paused", "buffering"].includes(st.state);
  setHidden(el, !da);
  if (da) setHtml(el, `<div class="dnz" style="--f:#C9B8FF">${icon("mdi:speaker")}<span><b>${esc(titelVon(st) || "Musik")}</b><small>${esc(M.name)}</small></span><button class="dnk" data-act="media" data-svc="media_play_pause" data-eid="${esc(M.eid)}" aria-label="Wiedergabe oder Pause">${icon(st.state === "playing" ? "mdi:pause" : "mdi:play")}</button></div>`);
}
function updateLichtKnopf(el, p) {
  const a = bereich(el, p);
  if (!a) return;
  const n = raumLicht(p._hass, a).an;
  el.classList.toggle("gelb", n > 0);
  const t = !n ? "Licht aus" : a.lights.length === 1 ? "Licht an" : `Licht ${n} von ${a.lights.length} an`;
  setText(el, "span", el.dataset.kurz ? "" : t); el.setAttribute("aria-label", t); el.setAttribute("aria-pressed", n > 0);
}
const HALT_MS = 2000;
function updateRegler(el, p) {
  const h = p._hass, a = bereich(el, p), H = el._halt = el._halt || new Map();
  if (!a) return;
  if (!el._verdrahtet) {
    el._verdrahtet = true;
    const zieht = new Set();
    reglerAn(el, (id, wert, fertig, getippt) => {
      const licht = id.startsWith("light.") || a.lights.includes(id), r = el.querySelector(`[data-id="${CSS.escape(id)}"]`);
      if (!fertig) {
        zieht.add(id);
        // Das Bild zeigt das Licht des ganzen Raums: Mittel mit den übrigen Lampen
        if (licht) { const l = a.lights.filter((e) => e !== id).map((e) => raumLicht(p._hass, einLicht(e)).pct).concat(wert).filter(Boolean); buehneVorschau(p, a.id, l.length ? l.reduce((s, v) => s + v, 0) / l.length : 0); }
        return;
      }
      const gezogen = zieht.delete(id), war = licht ? raumLicht(p._hass, einLicht(id)).pct : 0;
      H.set(id, Date.now() + (licht ? HALT_MS : 60000));
      setTimeout(() => { if (el.isConnected) updateRegler(el, p); }, HALT_MS + 50);
      if (licht) setzeRaumLicht(p, einLicht(id), !gezogen && !war && wert === +r.dataset.zuletzt ? null : wert);
      else fahreRollos(p, [id], getippt ? (wert >= 50 ? 100 : 0) : wert);
    });
  }
  el.querySelectorAll("[data-rg]").forEach((r) => {
    const id = r.dataset.id, rollo = r.dataset.rg === "rollo", st = h.states[id];
    const v = rollo ? position(st) : raumLicht(h, einLicht(id)).pct;
    // Rollos fahren langsam: der gewählte Wert bleibt stehen, bis sich das Rollo meldet oder angekommen ist
    if (rollo && st && !["opening", "closing"].includes(st.state) && Math.abs(v - +r.dataset.v) < 3) H.delete(id);
    if ((H.get(id) || 0) > Date.now() || r.classList.contains("zieht")) return;
    if (v !== null && v !== +r.dataset.v) reglerSetzen(r, v);
  });
}
function updateVerlauf(el, p) {
  const h = p._hass, a = bereich(el, p);
  if (!a || trendEnsure(h, [a.tempId], () => { if (el.isConnected) updateVerlauf(el, p); })) return;
  const jetzt = Date.now(), von = jetzt - 86400000, l = (trendSeries(h, a.tempId) || []).filter((x) => x[0] >= von), w = l.map((x) => x[1]).filter(Number.isFinite);
  setHidden(el, !w.length);
  if (!w.length) return;
  const lo = Math.min(...w), hi = Math.max(...w), sp = Math.max(hi - lo, 1);
  setText(el, "h2 small", `${NF1.format(lo)}° bis ${NF1.format(hi)}°`);
  el.querySelector("path").setAttribute("d", trendPath(l, (t) => ((t - von) / 86400000) * 1000, (v) => 94 - ((v - lo) / sp) * 86));
}

const einer = (el) => [el.dataset.eid];
const spielerIds = (el, p) => msPlayers(p._hass, p._layout, false).filter((r) => r.area === el.dataset.area).map((r) => r.eid);
const DN_RAUM_UPD = {
  dnrkl: { watch: (el, p) => { const a = bereich(el, p); return a ? [a.tempId, a.humId].filter(Boolean) : []; }, run: updateKlima },
  dnkon: { watch: einer, run: updateKontakt },
  dnmel: { watch: einer, run: updateMelder },
  dnlaut: { watch: spielerIds, run: updateLaut },
  dnspiel: { watch: spielerIds, run: updateSpieler },
  dnlicht: { watch: (el, p) => (bereich(el, p) || { lights: [] }).lights, run: updateLichtKnopf },
  dnsaeul: { watch: (el, p) => { const a = bereich(el, p); return a ? regler(a).map((x) => x.e) : []; }, run: updateRegler },
  dnverl: { watch: (el, p) => { const a = bereich(el, p); return a ? [a.tempId] : []; }, run: updateVerlauf },
};

export { DN_RAUM_UPD, raumBild, raumSeite };
