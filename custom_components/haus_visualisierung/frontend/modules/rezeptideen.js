/* Haus Visualisierung – Karte „Neue Ideen“ im Essensplan (essen.js): Rezepte aus dem Koch-Wiki (Backend rezeptideen.py).
 * Vier Ideen auf einmal, „Andere zeigen“ blättert weiter und holt danach neue. Ein Tipp öffnet das Rezept mit Zutaten für die
 * eingestellten Personen; „einplanen“ legt das Gericht mit Link in der Sammlung an und setzt es auf einen freien Tag, „Nur merken“
 * legt es nur an. Von Chefkoch stehen oben die „Rezepte des Tages“ aus dessen RSS-Feed (rezeptlink.py);
 * die Zutaten kommen erst, wenn jemand eines antippt. Sonst dorthin nur ein Link (automatisches Auslesen untersagt);
 * den Link eines dort gefundenen Rezepts übernimmt „Rezept per Link“ (essen.js). */

import { esc, icon, setHtml } from "./grundlagen.js";
import { DOMAIN } from "./version.js";
import { addDays, ymd } from "./kalender.js";
import { defCss, useCss } from "./stile.js";
import { blatt, datum, eintrag, esData, esZu, gerichtBlatt, knopf, MAX_P, mengeText, personsOf, send, SLOT_NAME, slotsOf, zeileLesen } from "./essen.js";

const FILTER = [["alle", "Alle"], ["schnell", "Schnell"], ["vegetarisch", "Vegetarisch"], ["kinder", "Für Kinder"]];
const JE = 4;
const CHEFKOCH = "https://www.chefkoch.de/", LIZENZ = "https://creativecommons.org/licenses/by-sa/3.0/deed.de";

const STIL = defCss("rezeptideen", `
.riliste{min-width:0}
.rifil{display:flex;gap:6px;margin:4px 0 6px;container-type:inline-size}.rifil button{min-height:38px;padding:0 clamp(8px,3.4cqw,13px);border:0;border-radius:19px;background:var(--hv-surface-2);color:var(--hv-text);font:inherit;font-size:14px;white-space:nowrap;cursor:pointer}.rifil button[aria-pressed=true]{background:#fff;color:#14152a;font-weight:600}
.ridee{display:flex;align-items:center;gap:13px;width:100%;padding:8px 0;border:0;border-top:1px solid var(--hv-line);background:none;color:var(--hv-text);font:inherit;text-align:left;cursor:pointer}.ridee:first-child{border-top:0}
.ribild{position:relative;width:88px;height:72px;flex:none;border-radius:14px;overflow:hidden;display:flex;align-items:center;justify-content:center;background:var(--hv-surface-2)}.ribild ha-icon{--mdc-icon-size:30px;color:var(--hv-dim)}.ribild img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.ritext{flex:1;min-width:0;line-height:1.3}.ritext b{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;font-size:16px;font-weight:600;overflow-wrap:anywhere}.ritext small{display:block;margin-top:3px;font-size:13px;color:var(--hv-dim)}
.riplus{width:44px;height:44px;flex:none;border-radius:50%;display:flex;align-items:center;justify-content:center;background:var(--hv-surface-2)}.riplus ha-icon{--mdc-icon-size:22px}.riplus.da{color:var(--hv-ok)}
.riq{margin:10px 0 0;text-align:center;font-size:12.5px;color:var(--hv-dim)}.riq a{color:inherit}
.riliste h3.riq{margin:8px 0 2px;text-align:left;font-weight:500}
.rizut{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,200px),1fr));gap:0 18px;font-size:16px}.rizut div{padding:8px 0;border-top:1px solid var(--hv-line);overflow-wrap:anywhere}.rizut b{font-weight:600}
.ritage{display:flex;gap:6px}.ritage button{flex:1;min-width:0;min-height:52px;padding:4px 0;border:0;border-radius:14px;background:var(--hv-surface-2);color:var(--hv-text);font:inherit;font-size:15px;font-weight:600;cursor:pointer}.ritage small{display:block;font-size:12px;font-weight:400;opacity:.75;overflow:hidden;text-overflow:ellipsis}.ritage button[disabled]{opacity:.45;cursor:default}.ritage button[aria-pressed=true]{background:#fff;color:#14152a}
.esfuss .rihaupt{flex:1 1 100%;background:#fff;color:#14152a;font-weight:600}
`);

const S = { tag: "", art: "alle", je: {} };  // je Filter { items, ab, laedt, err }
const ideenAn = (L) => ((L && L.essen) || {}).ideas !== false;

function stand(art = S.art) {
  const heute = ymd(new Date());
  if (S.tag !== heute) { S.tag = heute; S.je = {}; }  // morgens eine neue Auswahl
  return S.je[art] || (S.je[art] = { items: null, ab: 0, laedt: false, err: "", um: 0 });
}
const zeigen = (p) => p.shadowRoot.querySelectorAll('[data-u="esideen"]').forEach((el) => updateIdeen(el, p));
async function laden(p, neu = false) {
  const art = S.art, x = stand(art);
  if (x.laedt) return;
  x.laedt = true; x.um = Date.now();
  try {
    const r = await p._hass.callWS({ type: `${DOMAIN}/rezeptideen`, filter: art, neu });
    Object.assign(x, { items: r.items, ab: 0, err: "" });
  } catch (err) {
    x.err = err && err.code === "unknown_command" ? "Nach dem Update Home Assistant einmal neu starten." : (err && err.message) || "Koch-Wiki nicht erreichbar";
    if (x.items) p._toast(x.err);
  }
  x.laedt = false;
  zeigen(p);
}

/** Rezepte des Tages von Chefkoch, drei auf einmal; ohne Antwort fehlen sie einfach */
const T = { um: 0, tag: "", items: [], ab: 0 };
const JE_CK = 3;
async function tagLaden(p) {
  T.um = Date.now(); T.tag = ymd(new Date());
  try { T.items = (await p._hass.callWS({ type: `${DOMAIN}/tagesrezepte` })).items; } catch { T.items = []; }
  T.ab = 0;
  zeigen(p);
}
const tagAuswahl = () => (S.art === "alle" ? T.items : S.art === "vegetarisch" ? T.items.filter((r) => r.veg) : []);
/** Angetipptes Rezept: Zutaten von dessen Seite holen und wie eine Idee zeigen; klappt das nicht, von Hand im Formular */
async function tagAuf(p, r) {
  const d = esData(p._hass), da = bekannt(d, r);
  if (da) { gerichtBlatt(p, da); return; }
  blatt(p, r.name, '<p class="eshinweis" role="status">Lese das Rezept …</p>');
  const m = p._esBlatt;
  let z = null, fehler = "";
  try { z = await p._hass.callWS({ type: `${DOMAIN}/rezept_link`, url: r.url }); } catch (err) { fehler = (err && err.message) || "Die Seite ist nicht erreichbar."; }
  if (p._esBlatt !== m) return;  // inzwischen geschlossen
  if (z && z.portions) rezeptBlatt(p, { ...r, portions: z.portions, ings: z.ings, chefkoch: true });
  else gerichtBlatt(p, null, { name: r.name, url: r.url, ings: z ? z.ings : [], hinweis: fehler || "Für wie viele Personen die Mengen reichen, steht nicht dabei. Bitte prüfen." });
}

/** Karte; cls für die Bühne des 3D-Hauses */
function ideenHTML(p, cls = "") {
  if (!ideenAn(p._layout)) return "";
  useCss(STIL);
  return `<section class="glass eskarte ${cls}" data-u="esideen" data-neu="listen"><div class="eskopf"><h2>Neue Ideen</h2><button class="iconbtn" data-act="es-ri-andere" aria-label="Andere zeigen" title="Andere zeigen">${icon("mdi:refresh")}</button></div>
    <div class="rifil" role="group" aria-label="Auswahl">${FILTER.map(([k, t]) => `<button data-act="es-ri-filter" data-k="${k}">${t}</button>`).join("")}</div><div class="dnlst riliste" aria-live="polite"></div>
    <div class="esfuss"><a class="pbtn" href="${CHEFKOCH}" target="_blank" rel="noopener noreferrer">${icon("mdi:open-in-new")}Auf Chefkoch stöbern</a>${knopf("es-neu", "mdi:link-variant-plus", "Rezept per Link")}</div>
    <p class="riq">Rezepte aus dem Koch-Wiki, <a href="${LIZENZ}" target="_blank" rel="noopener noreferrer">CC BY-SA 3.0</a></p></section>`;
}
const dauerText = (min) => (min < 90 ? `${min} Min.` : `${String(Math.round(min / 30) / 2).replace(".", ",")} Std.`);
const infoText = (r) => (r.chefkoch ? [r.art, r.info] : [dauerText(r.min), r.level, r.veg ? "vegetarisch" : ""]).filter(Boolean);
/** Kennung des Gerichts, wenn das Rezept schon in der Sammlung steht */
const bekannt = (d, r) => (d && (Object.entries(d.dishes).find(([, g]) => g.url === r.url) || [])[0]) || "";

function updateIdeen(el, p) {
  const x = stand(), d = esData(p._hass);
  el.querySelectorAll("[data-act=es-ri-filter]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.k === S.art)));
  el.querySelector("[data-act=es-ri-andere]").disabled = x.laedt;
  if (!x.items && !x.laedt && (!x.err || Date.now() - x.um > 300000)) laden(p);
  if (T.tag !== ymd(new Date()) || Date.now() - T.um > 6 * 3600000) tagLaden(p);
  const reihe = (r, attr, sub) => {
    const da = bekannt(d, r);
    return `<button class="ridee" ${attr}><span class="ribild">${icon("mdi:silverware-fork-knife")}${r.bild ? `<img src="${esc(r.bild)}" alt="" loading="lazy" referrerpolicy="no-referrer">` : ""}</span>
      <span class="ritext"><b>${esc(r.name)}</b><small>${esc(da ? "schon in eurer Sammlung" : sub)}</small></span><span class="riplus${da ? " da" : ""}">${icon(da ? "mdi:check" : "mdi:plus")}</span></button>`;
  };
  const l = (x.items || []).slice(x.ab, x.ab + JE), ck = tagAuswahl().slice(T.ab, T.ab + JE_CK);
  const wiki = l.map((r, i) => reihe(r, `data-act="es-ri-auf" data-i="${x.ab + i}"`, infoText(r).filter((t, n) => n !== 1 || !r.veg).join(" · "))).join("")
    || `<p class="eshinweis">${x.laedt ? "Suche Rezepte …" : x.err ? esc(x.err) : "Gerade nichts Passendes gefunden."}</p>`;
  setHtml(el.querySelector(".riliste"), ck.length ? `<h3 class="riq">Rezepte des Tages von Chefkoch</h3>${ck.map((r) => reihe(r, `data-act="es-ri-tagesrezept" data-url="${esc(r.url)}"`, [r.art, r.info].filter(Boolean).join(" · "))).join("")}<h3 class="riq">Aus dem Koch-Wiki</h3>${wiki}` : wiki);
}

/* ---------- Rezept ---------- */
const tage = () => Array.from({ length: 7 }, (_, i) => ymd(addDays(new Date(), i)));
const ersterFreier = (d, slot) => tage().find((t) => !eintrag(d, t, slot)) || "";
function rezeptBlatt(p, r) {
  const d = esData(p._hass), slots = slotsOf(p._layout), slot = slots.find((s) => s === "abend") || slots[0];
  p._esIdee = { r, slot, tag: ersterFreier(d, slot), persons: personsOf(p._layout) };
  blatt(p, r.name, `<p class="eshinweis" style="margin:0">${esc(infoText(r).join(" · "))}</p>
    <div class="esreihe"><span>Zutaten für</span><div class="eszahl"><button class="iconbtn" data-act="es-ri-pers" data-d="-1" aria-label="Weniger">${icon("mdi:minus")}</button><b data-es="rip"></b><button class="iconbtn" data-act="es-ri-pers" data-d="1" aria-label="Mehr">${icon("mdi:plus")}</button></div></div>
    <div class="rizut"></div><p class="eshinweis" style="margin:6px 0 0">Wann kochen?</p>
    ${slots.length > 1 ? `<div class="rifil">${slots.map((s) => `<button data-act="es-ri-slot" data-k="${s}">${SLOT_NAME[s]}</button>`).join("")}</div>` : ""}<div class="ritage"></div>`,
  `<button class="pbtn rihaupt" data-act="es-ri-plan"></button>${knopf("es-ri-merken", "mdi:bookmark-plus-outline", "Nur merken")}<a class="pbtn" href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">${icon("mdi:open-in-new")}Rezept öffnen</a>`);
  const q = document.createElement("p");
  q.className = "riq";
  q.innerHTML = r.chefkoch ? "Von Chefkoch, Zubereitung dort. Mengen umgerechnet." : `Aus dem Koch-Wiki, <a href="${LIZENZ}" target="_blank" rel="noopener noreferrer">CC BY-SA 3.0</a>. Mengen umgerechnet.`;
  p._esBlatt.querySelector(".esblatt").appendChild(q);
  rezeptZeigen(p);
}
const gerundet = (q, u) => (u === "g" || u === "ml" ? q : Math.max(0.25, Math.round(q * 4) / 4));
function rezeptZeigen(p) {
  const I = p._esIdee, m = p._esBlatt, d = esData(p._hass);
  if (!m || !m.querySelector(".rizut")) return;
  m.querySelector("[data-es=rip]").textContent = String(I.persons);
  setHtml(m.querySelector(".rizut"), I.r.ings.map(zeileLesen).filter(Boolean).map((z) => `<div>${z.q ? `<b>${esc(mengeText(gerundet((z.q * I.persons) / I.r.portions, z.u), z.u))}</b> ` : ""}${esc(z.n)}</div>`).join(""));
  m.querySelectorAll("[data-act=es-ri-slot]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.k === I.slot)));
  setHtml(m.querySelector(".ritage"), tage().map((t, i) => { const voll = !!eintrag(d, t, I.slot); return `<button data-act="es-ri-tag" data-tag="${t}" aria-pressed="${t === I.tag}"${voll ? " disabled" : ""}>${datum(t).toLocaleDateString("de-DE", { weekday: "short" }).replace(".", "")}<small>${voll ? "geplant" : i ? "frei" : "heute"}</small></button>`; }).join(""));
  const b = m.querySelector("[data-act=es-ri-plan]"), w = I.tag && (I.tag === ymd(new Date()) ? "heute" : datum(I.tag).toLocaleDateString("de-DE", { weekday: "long" }));
  b.disabled = !I.tag;
  setHtml(b, `${icon("mdi:calendar-plus")}${w ? `Für ${w} einplanen` : "In den nächsten Tagen ist alles geplant"}`);
  const k = m.querySelector("[data-act=es-ri-merken]"), da = bekannt(d, I.r);
  k.disabled = !!da;
  setHtml(k, da ? `${icon("mdi:bookmark-check-outline")}Schon gemerkt` : `${icon("mdi:bookmark-plus-outline")}Nur merken`);
}
/** In die Sammlung aufnehmen; liefert die Kennung oder "" */
async function merken(p, r) {
  const da = bekannt(esData(p._hass), r);
  if (da) return da;
  const res = await send(p, { action: "dish_save", dish: { name: r.name, portions: r.portions, url: r.url, ings: r.ings.map(zeileLesen).filter(Boolean) } });
  return res ? res.dish_id : "";
}
async function sichern(p, planen) {
  const I = p._esIdee;
  if (I.laeuft) return;
  I.laeuft = true;
  const id = await merken(p, I.r);
  const ok = id && (!planen || await send(p, { action: "set", day: I.tag, slot: I.slot, entry: { dish: id, ...(I.persons === personsOf(p._layout) ? {} : { persons: I.persons }) } }));
  I.laeuft = false;
  if (!ok) return;
  if (p._esIdee === I) esZu(p);
  p._toast(planen ? `„${I.r.name}“ ist eingeplant` : `„${I.r.name}“ steht in eurer Sammlung`);
}

function ideenAction(p, act, t) {
  const D = t.dataset, x = stand(), I = p._esIdee;
  if (act === "es-ri-filter") { S.art = D.k; T.ab = 0; stand().um = 0; zeigen(p); }
  else if (act === "es-ri-andere") {
    T.ab = T.ab + JE_CK < tagAuswahl().length ? T.ab + JE_CK : 0;
    if (x.items && x.ab + JE < x.items.length) { x.ab += JE; zeigen(p); } else { laden(p, !!x.items); zeigen(p); }
  } else if (act === "es-ri-auf") { const r = (x.items || [])[Number(D.i)]; if (r) rezeptBlatt(p, r); }
  else if (act === "es-ri-tagesrezept") { const r = T.items.find((y) => y.url === D.url); if (r) tagAuf(p, r); }
  else if (act === "es-ri-pers") { I.persons = Math.min(MAX_P, Math.max(1, I.persons + Number(D.d))); rezeptZeigen(p); }
  else if (act === "es-ri-slot") { I.slot = D.k; I.tag = ersterFreier(esData(p._hass), I.slot); rezeptZeigen(p); }
  else if (act === "es-ri-tag") { I.tag = D.tag; rezeptZeigen(p); }
  else if (act === "es-ri-plan") sichern(p, true);
  else if (act === "es-ri-merken") sichern(p, false);
}

const RI_UPD = { esideen: { watch: () => [], run: updateIdeen } };

export { ideenAction, ideenHTML, RI_UPD, tagLaden };
