/* Haus Visualisierung – Seite Beschattung in den neuen Designs („3D-Haus“, „Dunkel“).
 * 3D-Haus: Außenansicht mit den Rollos in ihrer Stellung, je Raum ein Schild mit Hoch und Runter (beim Fahren Stopp),
 * dazu Rollosäulen für alle Räume, auch für die ohne Fenster im Bild. Dunkel: Rollosäulen ohne Bild. Am Handy das Bild oben,
 * Säulen und Knöpfe darunter. Unten folgt die bisherige Seite. Stand und Fahren: rollos.js. */

import { esc, icon, setHtml, setText } from "./grundlagen.js";
import { ansicht, buehneHTML, updateBuehne } from "./buehne.js";
import { aussenWahl, designOf, formIst } from "./design.js";
import { bildFokus, grundStil, leer, mehrHTML, menuKnopf, wartet, warnHTML } from "./design-seiten.js";
import { reglerAn, reglerSetzen, rolloHTML } from "./regler.js";
import { fahreRollos, position, rolloRaeume, rolloStand, rolloVorschau, standText } from "./rollos.js";
import { shadeHeadline, shadeHints, shadeWatch } from "./wetter.js";
import { defCss, useCss } from "./stile.js";

const STIL = defCss("design-rollos", `
.dzrs{cursor:default}.app .dzst .dzrs{height:48px;padding:0 4px 0 14px;gap:4px;font-size:15px}.dzrs .n{line-height:1.15;margin-right:4px;cursor:pointer;text-align:left;color:inherit}.dzrs .n b{display:block;font-weight:600}.dzrs .n small{display:block;font-size:13px;font-weight:400;color:var(--hv-dim)}
.dzrs .k{width:40px;height:40px;flex:none;border-radius:50%;display:grid;place-items:center;color:inherit}.dzrs .k:hover{background:rgba(255,255,255,.14)}.dzrs .k ha-icon{--mdc-icon-size:22px}.dzrs .k.halt{background:var(--hv-warm);color:#1C1608}
.app .dzh .glass.dzrkarte .dzs{grid-template-columns:repeat(var(--n),minmax(0,1fr));flex:none;grid-auto-rows:auto}.dzrkarte .dzs .saeule{height:136px;flex:none}
.app:not(.narrow) .dzh.d3>.dzrkarte{position:absolute;z-index:2;left:36px;bottom:112px;width:min(calc(var(--n)*76px + 32px),46%)}
.w2 .dzh.d3>.dzrkarte .dzs .saeule{height:180px}
.dzh.dd.rollos>.dzschnell{align-self:flex-start}.narrow .dzh.rollos>.dzschnell{align-self:stretch}
.app:not(.narrow) .dzh.dd.rollos .dzs{grid-template-columns:repeat(auto-fit,minmax(92px,190px));justify-content:center;gap:14px 20px}
.dzhint{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.dzhint:empty{display:none}
@media (max-height:700px){.app:not(.narrow) .dzh.d3>.dzrkarte .dzs .saeule{height:84px}}
.app.f-hoch .dzh.d3>.dzrkarte{position:static;width:auto}
/* iPad quer mit vielen Räumen: zwei Reihen, sonst bleiben von den Namen nur zwei Buchstaben */
.app.f-mittel:not(.f-hoch):not(.narrow) .dzh.d3>.glass.dzrkarte.lang{width:46%;padding:16px}.app.f-mittel:not(.f-hoch):not(.narrow) .dzh.d3>.dzrkarte.lang .dzs{grid-template-columns:repeat(var(--halb),minmax(0,1fr));gap:12px 8px;margin-top:10px}
.app.f-mittel:not(.f-hoch):not(.narrow) .dzh.d3>.dzrkarte.lang .dzs .saeule{height:64px;min-height:0;border-radius:18px}.app.f-mittel:not(.f-hoch):not(.narrow) .dzrkarte.lang .rgs b{margin-top:6px;font-size:13px}.app.f-mittel:not(.f-hoch):not(.narrow) .dzrkarte.lang .rgs small{font-size:13px}
.app.narrow .dzh .glass.dzrkarte .dzs{grid-template-columns:repeat(auto-fit,minmax(64px,1fr))}.app.narrow .dzrkarte .dzs .saeule{height:112px}
`);

const jeSpalte = 9;
const alle = (p) => rolloRaeume(p).flatMap((x) => x.eids);
const saeulen = (p, l) => `<div class="dzs" data-u="dzrol">${l.map(({ a, eids }) => rolloHTML({ id: a.id, v: rolloStand(p._hass, eids).v ?? 100, name: a.name, icon: a.icon })).join("")}</div>`;
const karte = (p, l, cls) => `<section class="glass dzk ${cls}${l.length > 5 ? " lang" : ""}" style="--n:${Math.min(l.length, jeSpalte)};--halb:${Math.ceil(l.length / 2)}"><h2>Rollos</h2>${saeulen(p, l)}</section>`;
const befehle = (p) => { const e = esc(alle(p).join(",")); return [["open_cover", "mdi:arrow-up", "Alle hoch", ' data-confirm="1"'], ["stop_cover", "mdi:stop", "Stopp", ""], ["close_cover", "mdi:arrow-down", "Alle runter", ' data-confirm="1"']].map(([svc, ic, t, c]) => `<button data-act="list-covers" data-svc="${svc}"${c} data-eids="${e}">${icon(ic)}<span>${t}</span></button>`).join(""); };
const kopf = (p, d3 = false) => `<header class="dzkopf">${menuKnopf()}<h1>Beschattung</h1><div class="dzunter"><div data-u="dzrok"></div><div class="dzhint" data-u="dzroh"></div></div><span class="sp"></span>${p._isNarrow || (d3 && formIst(p, "f-hoch")) ? "" : warnHTML()}</header>`;

/** Schild am Haus: Raum mit Stand, hoch und runter */
function schild(p, a, stil) {
  const x = rolloRaeume(p).find((r) => r.a.id === a.id);
  if (!x) return "";
  const k = (svc, ic, t) => `<button class="k" data-act="list-covers" data-svc="${svc}" data-eids="${esc(x.eids.join(","))}" aria-label="${esc(a.name)}: ${t}" title="${t}">${icon(ic)}</button>`;
  return `<div class="dzr dzrs" data-u="dzrs" data-area="${esc(a.id)}" style="${stil}"><button class="n" data-act="go" data-to="raum/${esc(a.id)}"><b>${esc(a.name)}</b><small></small></button>${k("open_cover", "mdi:arrow-up", "Hoch")}${k("close_cover", "mdi:arrow-down", "Runter")}</div>`;
}

function rollos3d(p, key) {
  const eng = p._isNarrow;
  return `<section class="dzh d3 ueber rollos${p._wallIsOn() ? "" : " viele"}">${kopf(p, true)}<div class="dzbild" style="${bildFokus(p, key)}">${buehneHTML(p, key, { schilder: !eng, raum: (a, stil) => schild(p, a, stil) })}</div>
    ${eng || formIst(p, "f-hoch") ? warnHTML() : ""}${karte(p, rolloRaeume(p), "dzrkarte")}<div class="dzschnell">${befehle(p)}</div>${mehrHTML(p)}</section>`;
}
const rollosDunkel = (p) => `<section class="dzh dd licht rollos">${kopf(p)}${p._isNarrow ? warnHTML() : ""}${karte(p, rolloRaeume(p), "dzlicht")}<div class="dzschnell">${befehle(p)}</div>${mehrHTML(p)}</section>`;

/** Seite Beschattung; bisher(titel) baut die bisherige Seite, im neuen Design steht sie als „Alle Rollos“ darunter. */
function rolloSeite(p, bisher) {
  const d = designOf(p);
  if (!d || !rolloRaeume(p).length) return bisher("Beschattung");
  grundStil();
  useCss(STIL);
  const key = d === "haus3d" ? aussenWahl(p).find((k) => ansicht(p._layout, k)) : "";
  return `${wartet(p, d) ? leer(p, "Beschattung") : key ? rollos3d(p, key) : rollosDunkel(p)}<div class="dzrest">${bisher("Alle Rollos")}</div>`;
}

/* ---------- Aktualisieren ---------- */
function updateKopf(el, p) {
  const l = alle(p).map((e) => position(p._hass.states[e])).filter((v) => v !== null), zu = l.filter((v) => v <= 0).length, halb = l.filter((v) => v > 0 && v < 100).length;
  setText(el, null, !l.length ? "Rollos nicht erreichbar" : zu === l.length ? "Alle Rollos zu" : zu ? `${zu} von ${l.length} Rollos zu` : halb ? `${halb} von ${l.length} Rollos teilweise offen` : "Alle Rollos offen");
}
const updateHinweis = (el, p) => setText(el, null, shadeHeadline(shadeHints(p._hass, p._model, p._layout)));

function updateSchild(el, p) {
  const x = rolloRaeume(p).find((r) => r.a.id === el.dataset.area);
  if (!x) return;
  const S = rolloStand(p._hass, x.eids);
  setText(el, "small", standText(S));
  el.querySelectorAll(".k").forEach((k, i) => {
    // Beim Fahren hält der Knopf der Richtung das Rollo an
    const halt = S.faehrt === (i ? "zu" : "auf"), t = halt ? "Stopp" : i ? "Runter" : "Hoch";
    k.dataset.svc = halt ? "stop_cover" : i ? "close_cover" : "open_cover";
    k.classList.toggle("halt", halt);
    k.title = t; k.setAttribute("aria-label", `${x.a.name}: ${t}`);
    setHtml(k, icon(halt ? "mdi:stop" : i ? "mdi:arrow-down" : "mdi:arrow-up"));
  });
}

const ZIEL_MS = 90000;   // so lange bleibt der Strich am Ziel, falls das Rollo es nicht erreicht
function updateSaeulen(el, p) {
  const Z = el._ziele = el._ziele || new Map(), R = new Map(rolloRaeume(p).map((x) => [x.a.id, x.eids]));
  if (!el._verdrahtet) {
    el._verdrahtet = true;
    reglerAn(el, (id, wert, fertig, getippt) => {
      const x = rolloRaeume(p).find((r) => r.a.id === id);
      if (!x) return;
      if (!fertig) { rolloVorschau(p, ansicht, x.eids, wert); return; }
      rolloVorschau(p, ansicht, x.eids, null);
      // Tippen auf ein fahrendes Rollo hält es an
      if (getippt && rolloStand(p._hass, x.eids).faehrt) { Z.delete(id); p._call("cover", "stop_cover", { entity_id: x.eids }); }
      else { Z.set(id, { v: wert, bis: Date.now() + ZIEL_MS }); fahreRollos(p, x.eids, wert); }
      updateSaeulen(el, p);
      p.shadowRoot.querySelectorAll(".dzst").forEach((b) => updateBuehne(b, p));
    });
  }
  el.querySelectorAll("[data-rg=rollo]").forEach((r) => {
    const eids = R.get(r.dataset.id);
    if (!eids || r.classList.contains("zieht")) return;
    const S = rolloStand(p._hass, eids), z = Z.get(r.dataset.id);
    if (S.v !== null) reglerSetzen(r, S.v);
    setText(r, "small", S.faehrt ? "fährt …" : standText(S).replace(" offen", ""));
    r.classList.toggle("weg", S.v === null);
    if (z && (S.v === null || Math.abs(S.v - z.v) <= 2 || Date.now() > z.bis)) Z.delete(r.dataset.id);
    const da = Z.get(r.dataset.id);
    r.classList.toggle("ziel", !!da);
    if (da) r.style.setProperty("--z", `${da.v}%`);
  });
}

/** Bindungen dieses Moduls (bindungen.js nimmt sie in UPD auf) */
const DR_UPD = {
  dzrok: { watch: (el, p) => alle(p), run: updateKopf },
  dzroh: { watch: shadeWatch, run: updateHinweis },
  dzrs: { watch: (el, p) => (p._model.areas.get(el.dataset.area) || { covers: [] }).covers, run: updateSchild },
  dzrol: { watch: (el, p) => alle(p), run: updateSaeulen },
};

export { DR_UPD, rolloSeite };
