/* Haus Visualisierung – Rollos in den neuen Designs: Stand je Rollo und Raum, Fahren auf eine Position und die Rollos am
 * Hausbild (Ebene je Fenster aus dem Hauspaket, von oben so weit zu sehen, wie das Rollo unten ist). Fehlt dem Paket das
 * Bild, werden Lamellen gezeichnet. Ohne eigene Wahl (Einstellungen → Hauspaket) gehören die Rollos des Raums zum Fenster.
 * Werte wie in Home Assistant: 100 = offen, 0 = zu. Die Seite Beschattung steht in design-rollos.js. */

import { dc, esc } from "./grundlagen.js";
import { bildZu, raumBereich } from "./hauspaket.js";
import { wxAuto } from "./wetterwarnung.js";
import { defCss, useCss } from "./stile.js";

const STIL = defCss("rollos", `
.dzro{position:absolute;pointer-events:none;filter:drop-shadow(0 2px 1px rgba(0,0,0,.4))}
.dzro[hidden]{display:none}
.dzro>*{position:absolute;left:0;top:0;width:100%;height:100%;display:block;transition:clip-path .8s linear}
.dzro.zieht>*{transition:none}
.dzro>i{background:repeating-linear-gradient(#a7adb4 0 9%,#7b8188 9% 10%)}
.dzst[data-zeit=abend] .dzro>i{filter:brightness(.62)}.dzst[data-zeit=nacht] .dzro>i{filter:brightness(.32)}
.dzrt{position:absolute;transform:translate(-50%,-50%);min-width:40px;min-height:44px;border-radius:12px}
@media (prefers-reduced-motion:reduce){.dzro>*{transition:none}}
`);

const KEIN_ROLLO = new Set(["garage", "garage_door", "gate", "door", "awning", "damper"]);
const SETZEN = 4;   // supported_features: Position anfahren

const erkannt = new WeakMap();   // Modell → am Namen erkannte Markisen (die Suche geht über alle Entitäten)
function markisen(p) {
  const eigene = (p._layout.weather_alerts || {}).awnings || [];
  if (eigene.length) return eigene;
  if (!erkannt.has(p._model)) erkannt.set(p._model, wxAuto(p._hass).awnings);
  return erkannt.get(p._model);
}
/** Rollos, Jalousien und Vorhänge eines Bereichs, ohne Tore und Markisen */
function raumRollos(p, a) {
  const h = p._hass, M = markisen(p);
  return a.covers.filter((e) => h.states[e] && !KEIN_ROLLO.has(dc(h.states[e])) && !M.includes(e));
}
/** Sichtbare Bereiche mit Rollos: [{ a, eids }] */
const rolloRaeume = (p) => p._model.visibleAreas.map((a) => ({ a, eids: raumRollos(p, a) })).filter((x) => x.eids.length);

/** Position eines Rollos, null = nicht bekannt; ohne Positionsmeldung zählt nur offen oder zu */
function position(st) {
  if (!st || ["unavailable", "unknown"].includes(st.state)) return null;
  const v = st.attributes.current_position;
  return Number.isFinite(v) ? v : st.state === "closed" ? 0 : 100;
}
/** Gemeinsamer Stand mehrerer Rollos: { v: Mittel oder null, faehrt: "auf", "zu" oder "" } */
function rolloStand(h, eids) {
  const st = eids.map((e) => h.states[e]), l = st.map(position).filter((v) => v !== null), ist = (s) => st.some((x) => x && x.state === s);
  return { v: l.length ? Math.round(l.reduce((s, v) => s + v, 0) / l.length) : null, faehrt: ist("opening") ? "auf" : ist("closing") ? "zu" : "" };
}
const standText = ({ v, faehrt }) => (faehrt ? (faehrt === "auf" ? "fährt hoch" : "fährt runter") : v === null ? "–" : v <= 0 ? "zu" : v >= 100 ? "offen" : `${v} % offen`);

/** Rollos auf eine Position fahren; wer das nicht kann, öffnet ab der Hälfte ganz, sonst schließt er. */
function fahreRollos(p, eids, v) {
  const h = p._hass, ruf = (svc, l, mehr) => { if (l.length) p._call("cover", svc, { entity_id: l, ...mehr }); };
  if (v <= 0 || v >= 100) { ruf(v <= 0 ? "close_cover" : "open_cover", eids); return; }
  const kann = (e) => { const t = h.states[e].attributes; return Number.isFinite(t.supported_features) ? (t.supported_features & SETZEN) > 0 : Number.isFinite(t.current_position); };
  ruf("set_cover_position", eids.filter(kann), { position: v });
  ruf(v >= 50 ? "open_cover" : "close_cover", eids.filter((e) => !kann(e)));
}

/* ---------- Rollos am Hausbild ---------- */
/** Entitäten zu einem Rollo des Pakets: eigene Wahl, sonst alle Rollos im Bereich des Raums */
function paketRollo(p, r) {
  const e = ((p._layout.hauspaket || {}).rollos || {})[r.id], a = p._model.areas.get(raumBereich(p._layout, r.raum));
  return e ? (p._hass.states[e] ? [e] : []) : a ? raumRollos(p, a) : [];
}
/** Lage der Ebene; ohne Bild das Rechteck um die vier Ecken */
function rahmen(r) {
  if (r.ebene) return r.ebene;
  const xs = r.ecken.map((q) => q[0]), ys = r.ecken.map((q) => q[1]), x = Math.min(...xs), y = Math.min(...ys);
  return { x, y, w: Math.max(...xs) - x || 1, h: Math.max(...ys) - y || 1 };
}
/** Sichtbarer Teil des geschlossenen Rollos: von den oberen Ecken so weit an den Seiten herunter, wie es zu ist */
function ausschnitt(r, v) {
  const b = rahmen(r), zu = 1 - Math.min(100, Math.max(0, v)) / 100, [lo, ro, ru, lu] = r.ecken;
  const bis = (o, u) => [o[0] + (u[0] - o[0]) * zu, o[1] + (u[1] - o[1]) * zu];
  return `polygon(${[lo, ro, bis(ro, ru), bis(lo, lu)].map(([x, y]) => `${(((x - b.x) / b.w) * 100).toFixed(2)}% ${(((y - b.y) / b.h) * 100).toFixed(2)}%`).join(",")})`;
}
const pz = (v, g) => `${((v / g) * 100).toFixed(2)}%`;
/** Ebenen aller Rollos einer Ansicht, zu denen es Entitäten gibt */
function rolloEbenen(p, a) {
  const l = (a.rollos || []).filter((r) => paketRollo(p, r).length);
  if (l.length) useCss(STIL);
  return l.map((r) => { const b = rahmen(r); return `<span class="dzro" data-rollo="${esc(r.id)}" style="left:${pz(b.x, a.w)};top:${pz(b.y, a.h)};width:${pz(b.w, a.w)};height:${pz(b.h, a.h)}" hidden>${r.ebene ? '<img alt="">' : "<i></i>"}</span>`; }).join("");
}
/** Tippflächen über den Fenstern: öffnen die Seite Beschattung */
function rolloTippHTML(p, a) {
  return (a.rollos || []).filter((r) => paketRollo(p, r).length).map((r) => {
    const xs = r.ecken.map((q) => q[0]), ys = r.ecken.map((q) => q[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    return `<button class="dzrt" data-act="go" data-to="beschattung" title="Rollo ${esc(r.name)}" aria-label="Rollo ${esc(r.name)}: zur Beschattung" style="left:${pz((x0 + x1) / 2, a.w)};top:${pz((y0 + y1) / 2, a.h)};width:${pz(x1 - x0, a.w)};height:${pz(y1 - y0, a.h)}"></button>`;
  }).join("");
}
const rolloWatch = (p, a) => ((a && a.rollos) || []).flatMap((r) => paketRollo(p, r));
/** Rollos der Bühne nachführen; bild(img, name) setzt ein Bild ein (buehne.js) */
function updateRollos(el, p, a, zeit, bild) {
  for (const r of a.rollos || []) {
    const s = el.querySelector(`.dzro[data-rollo="${r.id}"]`);
    if (!s || s.classList.contains("zieht")) continue;
    const { v } = rolloStand(p._hass, paketRollo(p, r));
    s.hidden = v === null;
    if (v === null) continue;
    if (r.ebene && v < 100) bild(s.firstElementChild, bildZu(r.ebene.bilder, zeit));
    s.firstElementChild.style.clipPath = ausschnitt(r, v);
  }
}
/** So viel vom Licht eines Raums bleibt draußen zu sehen: Rollos zu = nichts */
function lichtRest(p, a, raum) {
  const l = (a.rollos || []).filter((r) => r.raum === raum).map((r) => rolloStand(p._hass, paketRollo(p, r)).v).filter((v) => v !== null);
  if (!l.length) return 1;
  const auf = l.reduce((s, v) => s + v, 0) / l.length / 100;
  return auf <= 0.02 ? 0 : 0.5 + auf / 2;
}
/** Beim Ziehen an einer Rollosäule das Bild gleich mitnehmen; v = null: wieder der echte Stand */
function rolloVorschau(p, ansicht, eids, v) {
  p.shadowRoot.querySelectorAll(".dzst").forEach((el) => {
    const a = ansicht(p._layout, el.dataset.ansicht);
    for (const r of (a && a.rollos) || []) {
      const s = el.querySelector(`.dzro[data-rollo="${r.id}"]`);
      if (!s || !paketRollo(p, r).some((e) => eids.includes(e))) continue;
      s.classList.toggle("zieht", v !== null);
      if (v !== null) s.firstElementChild.style.clipPath = ausschnitt(r, v);
    }
  });
}

export { fahreRollos, lichtRest, position, rolloEbenen, rolloRaeume, rolloStand, rolloTippHTML, rolloVorschau, rolloWatch, standText, updateRollos };
