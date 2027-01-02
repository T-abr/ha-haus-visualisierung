/* Haus Visualisierung – Notfall-Ansicht der neuen Designs: Löst ein Rauch-, Gas-, CO-, Hitze- oder Wassermelder aus, legt sie sich
 * auf jeder Seite über das Panel. Die Etage aus dem Hauspaket zeigt den betroffenen Raum rot, daneben stehen die passenden Knöpfe.
 * Ob ein Notfall besteht, entscheidet wie immer das Backend (Regel „safety“ in alerts.py), hier wird nur angezeigt.
 * Von selbst öffnet sie sich für Meldungen, die noch niemand quittiert hat. „Schließen“ gilt nur für dieses Gerät und bis zum
 * nächsten Notfall, „Quittieren“ überall. Wieder öffnen: Warnung in der Kopfzeile oder Seite Alarme (nf-auf).
 * Zustand am Panel: p._nf = { zu (hier geschlossene Meldungen), auf (von Hand geöffnet), etage (gewählt), el, sig, taste }. */

import { ansicht, buehneHTML, setzeBoden } from "./buehne.js";
import { aussenWahl, designOf } from "./design.js";
import { dc, entName, esc, icon, isOn, isUnav, setText } from "./grundlagen.js";
import { paketDa, paketHaus, paketLaden, raumBereich } from "./hauspaket.js";
import { ALARMS, clockOf, evalAlertsAll } from "./warnungen.js";
import { VALVE_SHUT } from "./wasser.js";
import { defCss, useCss } from "./stile.js";

const STIL = defCss("design-notfall", `
/* Unter Bildschirmschoner (40), Rückfrage (40) und Klingel (50), über allem anderen */
.nfbg{position:fixed;inset:0;z-index:38;display:grid;grid-template:auto minmax(0,1fr)/minmax(0,1fr) 340px;gap:14px 28px;padding:calc(22px + env(safe-area-inset-top)) 32px calc(22px + env(safe-area-inset-bottom));box-sizing:border-box;overflow:hidden auto;color:#fff;outline:0;
  background:radial-gradient(90% 80% at 36% 56%,rgba(190,38,44,.42),transparent),#15131F}
.nfkopf{grid-column:1/-1;display:flex;align-items:center;gap:18px;min-width:0}.nfkopf>.nfic{flex:none;width:64px;height:64px;border-radius:50%;display:grid;place-items:center;background:#E5484D;animation:nfpuls 1.4s ease-in-out infinite}.nfic ha-icon{--mdc-icon-size:34px}
.nfkopf h1{margin:0;font-size:38px;font-weight:600;letter-spacing:-1px;line-height:1.1}.nfkopf p{margin:4px 0 0;font-size:17px;color:rgba(255,255,255,.78)}.nfkopf>div{flex:1;min-width:0}
.nfkopf .nfx{flex:none;width:52px;height:52px;border-radius:50%;display:grid;place-items:center;background:rgba(255,255,255,.12)}.nfx ha-icon{--mdc-icon-size:26px}
.nfbild{position:relative;container-type:size;display:grid;place-items:center;min-height:0}.nfbild .dzst{width:min(100cqw,calc(100cqh*var(--ar)))}
.nfbild .dzst>.grund{filter:brightness(.72) saturate(.6)}
.nfrot{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;overflow:visible}.nfrot polygon{fill:#FF2D35;fill-opacity:.62;animation:nfpuls 1.4s ease-in-out infinite}
.nfrot.rand polygon{fill:none;stroke:#FF6166;stroke-width:3;vector-effect:non-scaling-stroke;stroke-linejoin:round;animation:none}
.app .nfbild .dzr{cursor:default}.app .nfbild .dzr.nfr{background:#E5484D;color:#fff;height:46px;font-size:17px;font-weight:600;z-index:1}.app .nfbild .dzr.nfr ha-icon{display:block}
.nfet{position:absolute;left:0;top:0;z-index:2;display:flex;gap:4px;padding:5px;border-radius:99px;background:rgba(18,19,36,.74)}.nfet button{min-height:44px;padding:0 18px;border-radius:99px;font-size:16px;font-weight:500}.nfet .an{background:#fff;color:#1A1B2E}
.nfseite{display:flex;flex-direction:column;gap:10px;min-height:0;overflow:hidden auto;align-self:center;max-height:100%}
.nfk{flex:none;display:flex;align-items:center;gap:16px;min-height:76px;padding:10px 20px;border-radius:24px;background:#fff;color:#1A1B2E;text-align:left;width:100%;box-sizing:border-box}.nfk ha-icon{--mdc-icon-size:30px;flex:none}
.nfk span{min-width:0}.nfk b,.nfk small{display:block}.nfk b{font-size:19px;font-weight:600;line-height:1.2}.nfk small{font-size:15px;opacity:.72;margin-top:2px}.nfk small:empty{display:none}
.nfk.leise{background:rgba(255,255,255,.12);color:#fff;min-height:60px}.nfk.fertig{background:rgba(94,227,161,.2);color:#fff;box-shadow:inset 0 0 0 1px rgba(94,227,161,.5)}.nfk.busy{opacity:.7}
.nfrat{margin:0;padding:16px 20px;border-radius:24px;background:rgba(229,72,77,.3);box-shadow:inset 0 0 0 1px rgba(255,97,102,.6);font-size:17px;line-height:1.4}
/* Meldungen („Hauptventil wird geschlossen“) liegen am Panel neben .app */
.app:has(.nfbg)~.toast{z-index:41}
.app.f-hoch .nfbg,.app.narrow .nfbg{grid-template:auto auto auto/minmax(0,1fr);align-content:start}.app.f-hoch .nfbild,.app.narrow .nfbild{container-type:inline-size}.app.f-hoch .nfbild .dzst,.app.narrow .nfbild .dzst{width:min(100cqw,calc(46vh*var(--ar)))}
.app.f-hoch .nfseite,.app.narrow .nfseite{align-self:start;overflow:visible;max-height:none}.app.f-hoch .nfseite,.app.f-breit .nfseite{display:grid;grid-template-columns:1fr 1fr}.app.f-hoch .nfrat,.app.f-breit .nfrat{grid-column:1/-1}
.app.f-hoch .nfet,.app.narrow .nfet{position:relative;justify-self:start;margin-bottom:10px}
.app.narrow .nfbg{padding:calc(14px + env(safe-area-inset-top)) 14px calc(14px + env(safe-area-inset-bottom));gap:14px}
.narrow .nfkopf{gap:12px}.narrow .nfkopf>.nfic{width:48px;height:48px}.narrow .nfic ha-icon{--mdc-icon-size:26px}.narrow .nfkopf h1{font-size:24px;letter-spacing:-.5px}.narrow .nfkopf p{font-size:14px}.narrow .nfkopf .nfx{width:46px;height:46px}
.narrow .nfk{min-height:64px;border-radius:20px}.narrow .nfk b{font-size:17px}.narrow .nfk small{font-size:14px}.narrow .nfk.leise{min-height:52px}.app.narrow .nfbild .dzr.nfr{height:34px;font-size:14px}
@media (max-height:640px){.app:not(.narrow) .nfk{min-height:58px}.app:not(.narrow) .nfkopf h1{font-size:30px}}
@keyframes nfpuls{0%,100%{opacity:1}50%{opacity:.45}}
@media (prefers-reduced-motion:reduce){.nfic,.nfrot polygon{animation:none!important}}
`);

/** Geräteklasse → [Art, Symbol, Wort]; andere Melder der Regel „safety“ (Sabotage, Störung …) sind kein Notfall */
const ARTEN = { gas: ["gas", "mdi:gas-cylinder", "Gas"], smoke: ["rauch", "mdi:fire-alert", "Rauch"], heat: ["rauch", "mdi:fire-alert", "Hitze"],
  carbon_monoxide: ["rauch", "mdi:molecule-co", "Kohlenmonoxid"], moisture: ["wasser", "mdi:water-alert", "Wasser"] };
/** Notfall zu einer Meldung: { key, eid, status, since, raum, art, ic, wort } oder null */
function notfallVon(p, a) {
  const st = a.key.startsWith("safety:") && a.eid && p._hass.states[a.eid], x = st && ARTEN[dc(st)];
  return x ? { key: a.key, eid: a.eid, status: a.status, since: a.since, raum: p._model.eidArea.get(a.eid) || null, art: x[0], ic: x[1], wort: x[2] } : null;
}
/** Gibt es die Ansicht auf diesem Gerät? Nur in den neuen Designs und mit Hauspaket. */
const nfMoeglich = (p) => !!designOf(p) && paketDa(p._layout);
const RANG = ["gas", "rauch", "wasser"];
/** Bestehende Notfälle ohne stumm geschaltete, das Gefährlichste zuerst */
const notfaelle = (p) => evalAlertsAll(p._hass, p._model, p._layout).filter((a) => a.status !== "stumm").map((a) => notfallVon(p, a)).filter(Boolean)
  .sort((x, y) => RANG.indexOf(x.art) - RANG.indexOf(y.art) || (x.since || 0) - (y.since || 0));
/** Führt ein Tipp auf diese Meldung zur Notfall-Ansicht? */
const istNotfall = (p, a) => nfMoeglich(p) && a.status !== "stumm" && !!notfallVon(p, a);

/** Rollos im ganzen Haus; Markisen nicht, die führen beim „Öffnen“ aus */
const rollos = (p) => p._model.agg.covers.filter((e) => p._hass.states[e] && dc(p._hass.states[e]) !== "awning");
const ventil = (p) => (p._model.water && p._model.water.valve) || "";
const da = (p, l) => l.filter((e) => p._hass.states[e] && !isUnav(p._hass.states[e]));

/* ---------- Aufbau ---------- */
const etageZu = (p, haus, n) => (n && n.raum ? haus.etagen.find((e) => e.raeume.some((r) => raumBereich(p._layout, r.id) === n.raum.id)) : null);
const ecken = (r) => (r.flaechen || []).map((f) => `<polygon points="${f.map((q) => q.join(",")).join(" ")}"/>`).join("");

function bildHTML(p, l, etagen, e) {
  const betroffen = new Map(l.filter((n) => n.raum).map((n) => [n.raum.id, n]).reverse());
  if (!e) {
    // Raum fehlt im Hauspaket oder ist nicht zugeordnet: das Haus von außen, der Raum steht in der Überschrift
    const key = aussenWahl(p).find((k) => ansicht(p._layout, k));
    return key ? buehneHTML(p, key) : "";
  }
  const rot = e.raeume.filter((r) => betroffen.has(raumBereich(p._layout, r.id))).map(ecken).join("");
  const svg = (cls, u) => `<svg class="nfrot ${cls}"${u} viewBox="0 0 ${e.w} ${e.h}" preserveAspectRatio="none" aria-hidden="true">${rot}</svg>`;
  const raum = (b, stil) => { const n = betroffen.get(b.id); return `<span class="dzr ${n ? "nfr" : "ohne"}" data-area="${esc(b.id)}" style="${stil}">${n ? icon(n.ic) : ""}<span>${esc(b.name)}</span></span>`; };
  const tabs = etagen.length > 1 ? `<div class="nfet" role="group" aria-label="Etage">${etagen.map((x) => `<button data-act="nf-etage" data-v="${esc(x.id)}" class="${x === e ? "an" : ""}" aria-pressed="${x === e}">${esc(x.name)}</button>`).join("")}</div>` : "";
  return `${tabs}${buehneHTML(p, `etage:${e.id}`, { schilder: true, raum, unter: svg(`dzboden${e.boden ? " boden" : ""}`, ' data-u="nfboden"') + svg("rand", "") })}`;
}

function knoepfeHTML(p, l) {
  const arten = new Set(l.map((n) => n.art)), m = p._model, v = ventil(p);
  const k = (id, act, ic, t, attr = "", cls = "") => `<button class="nfk ${cls}" data-k="${id}" data-act="${act}" ${attr}>${icon(ic)}<span><b>${t}</b><small></small></span></button>`;
  const neu = l.filter((n) => n.status === "neu"), raum = l[0].raum;
  // Gas: Jeder Schalter kann Funken schlagen, deshalb hier keine Knöpfe für Licht und Rollos
  const strom = arten.has("gas") ? '<p class="nfrat">Keine Schalter betätigen und keine Flamme. Fenster von Hand öffnen, Haus verlassen und von draußen anrufen.</p>'
    : (arten.has("wasser") && v ? k("ventil", "valve-close", "mdi:valve-closed", "Hauptventil zu", `data-eid="${esc(v)}" data-confirm="always"`) : "")
      + (m.agg.lights.length ? k("licht", "nf-licht", "mdi:lightbulb-on", "Alle Lichter an") : "")
      + (arten.has("rauch") && rollos(p).length ? k("rollos", "nf-rollos", "mdi:window-shutter-open", "Rollos hoch") : "");
  return strom + (neu.length ? k("quittieren", "nf-quittieren", "mdi:check", "Quittieren", "", "leise") : "")
    + (raum ? k("raum", "nf-raum", "mdi:floor-plan", "Raum öffnen", `data-to="raum/${esc(raum.id)}"`, "leise") : "");
}

const titelVon = (l) => { const n = l[0], w = [...new Set(l.map((x) => x.wort))]; return l.length > 1 && w.length > 1 ? `${w.slice(0, -1).join(", ")} und ${w[w.length - 1]} erkannt` : l.length > 1 && l.some((x) => x.raum !== n.raum) ? `${n.wort} in ${new Set(l.map((x) => x.raum)).size} Räumen` : n.raum ? `${n.wort}: ${n.raum.name}` : `${n.wort} erkannt`; };
function inhaltHTML(p, l, etagen, e) {
  const name = (n) => `${entName(p._hass, n.eid)}${n.since ? ` seit ${clockOf(n.since)} Uhr` : ""}`;
  return `<header class="nfkopf"><span class="nfic">${icon(l[0].ic)}</span><div role="alert"><h1>${esc(titelVon(l))}</h1><p>${esc(l.map(name).join(", "))}</p></div>
      <button class="nfx" data-act="nf-zu" title="Auf diesem Gerät schließen" aria-label="Auf diesem Gerät schließen">${icon("mdi:close")}</button></header>
    <div class="nfbild">${bildHTML(p, l, etagen, e)}</div><div class="nfseite" data-u="nfseite">${knoepfeHTML(p, l)}</div>`;
}

/* ---------- Öffnen und Schließen ---------- */
function nfWeg(p) {
  const S = p._nf;
  if (!S || !S.el) return;
  S.el.remove(); S.el = null; S.sig = "";
  window.removeEventListener("keydown", S.taste);
}
/** Ansicht nach dem Stand der Meldungen zeigen, auffrischen oder schließen: nach jedem Schnappschuss des Backends und jedem Neuaufbau */
function nfZeigen(p) {
  const S = p._nf ||= { zu: new Set(), auf: false, etage: "", el: null, sig: "" };
  if (!p._model || !p.shadowRoot || !ALARMS) return;
  const l = notfaelle(p), keys = new Set(l.map((n) => n.key));
  for (const k of S.zu) if (!keys.has(k)) S.zu.delete(k);   // behoben: Beim nächsten Mal öffnet sie sich wieder
  if (!l.length) S.auf = false;
  if (!l.length || !nfMoeglich(p) || !(S.auf || l.some((n) => n.status === "neu" && !S.zu.has(n.key)))) { nfWeg(p); return; }
  const haus = paketHaus(p._layout), app = p.shadowRoot.querySelector(".app");
  if (!haus) paketLaden(p._hass, p._layout).then((x) => { if (x) nfZeigen(p); });  // solange ohne Bild, die Knöpfe zählen
  if (!app) return;
  useCss(STIL);
  const etagen = haus ? [...new Set(l.map((n) => etageZu(p, haus, n)).filter(Boolean))] : [];
  const e = etagen.find((x) => x.id === S.etage) || etagen[0] || null;
  const sig = JSON.stringify([l.map((n) => [n.key, n.status, n.since, n.raum && n.raum.name]), e && e.id, !!haus, p._layout.hauspaket, p._isNarrow, p._model.agg.lights.length, rollos(p).length, ventil(p)]);
  if (!S.el) {
    // Weckt das Wandpanel, wenn „Bei neuem Alarm aufwecken“ an ist (_onAlarms); sonst liegt sie unter dem Schoner
    S.el = document.createElement("div");
    S.el.className = "nfbg"; S.el.tabIndex = -1;
    S.el.setAttribute("role", "dialog"); S.el.setAttribute("aria-modal", "true"); S.el.setAttribute("aria-label", "Notfall");
    S.taste = (ev) => { if (ev.key === "Escape" && !ev.hvBlatt && !p.shadowRoot.querySelector(".mbg,.bellbg")) nfAction(p, "nf-zu"); };
    window.addEventListener("keydown", S.taste);
  }
  const neu = S.el.parentNode !== app;
  if (neu) app.appendChild(S.el);   // Ein Neuaufbau der Seite ersetzt .app: dasselbe Element zieht um, die Bilder bleiben
  if (S.sig !== sig) { S.sig = sig; S.el.innerHTML = inhaltHTML(p, l, etagen, e); }
  else if (!neu) return;
  p._binden(S.el);
  if (neu && !p.shadowRoot.activeElement) S.el.focus({ preventScroll: true });
}
/** Offen? Dann kein Bildschirmschoner und keine Rückkehr zur Startseite. */
const nfOffen = (p) => !!(p._nf && p._nf.el);

function nfAction(p, act, t) {
  const S = p._nf, l = notfaelle(p), h = p._hass;
  switch (act) {
    case "nf-auf": S.auf = true; S.zu.clear(); nfZeigen(p); return;
    case "nf-zu": l.forEach((n) => S.zu.add(n.key)); S.auf = false; nfZeigen(p); return;
    case "nf-etage": S.etage = t.dataset.v; nfZeigen(p); return;
    case "nf-raum": nfAction(p, "nf-zu"); p._go(t.dataset.to); return;
    case "nf-quittieren": S.auf = false; l.filter((n) => n.status === "neu").forEach((n) => p._alCall({ key: n.key, action: "ack" }, "Quittiert")); return;
    case "nf-licht": { const x = da(p, p._model.agg.lights); if (x.length) p._call("light", "turn_on", { entity_id: x, brightness_pct: 100 }, x.some((e) => !isOn(h.states[e])) ? t : null); return; }
    case "nf-rollos": { const x = da(p, rollos(p)); if (x.length) p._call("cover", "open_cover", { entity_id: x }); return; }
  }
}

/* ---------- Bindungen ---------- */
/** Stand unter den Knöpfen: was schon an, offen oder zu ist */
function updateSeite(el, p) {
  const h = p._hass, setze = (id, txt, fertig) => { const b = el.querySelector(`[data-k=${id}]`); if (b) { setText(b, "small", txt); b.classList.toggle("fertig", fertig); } };
  const L = da(p, p._model.agg.lights), an = L.filter((e) => isOn(h.states[e])).length;
  setze("licht", an === L.length ? "alle an" : `${an} von ${L.length} an`, an === L.length);
  const R = da(p, rollos(p)), offen = (e) => { const v = Number(h.states[e].attributes.current_position); return Number.isFinite(v) && h.states[e].attributes.current_position !== null ? v >= 99 : h.states[e].state === "open"; };
  const auf = R.filter(offen).length;
  setze("rollos", auf === R.length ? "alle oben" : `${auf} von ${R.length} ganz oben`, auf === R.length);
  const v = ventil(p), st = v && h.states[v], b = el.querySelector("[data-k=ventil]");
  if (!b || !st) return;
  const zu = VALVE_SHUT.has(st.state);
  setText(b, "b", zu ? "Hauptventil ist zu" : "Hauptventil zu");
  setze("ventil", zu ? "" : isUnav(st) ? "nicht erreichbar" : "sperrt das Wasser im ganzen Haus", zu);
  b.disabled = zu;
}
const NF_UPD = {
  nfseite: { watch: (el, p) => [...p._model.agg.lights, ...rollos(p), ventil(p)].filter(Boolean), run: updateSeite },
  nfboden: { watch: () => [], run: (el, p) => setzeBoden(p, el, el.closest(".dzst").dataset.ansicht) },
};

export { istNotfall, NF_UPD, nfAction, nfOffen, nfWeg, nfZeigen };
