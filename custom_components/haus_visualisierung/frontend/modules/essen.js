/* Haus Visualisierung – Essensplan auf der Seite „Listen“ (Adresse listen/essen): Wochenplan und Gerichte-Sammlung (Backend essen.py).
 * Je Tag und eingestellter Mahlzeit ein Gericht oder ein freier Text. „Zutaten einkaufen“ zählt die Zutaten der Woche (ab heute)
 * oder eines Gerichts zusammen, umgerechnet auf die Personenzahl; was schon da ist, hakt man ab, der Rest kommt auf die erste
 * Einkaufsliste (listen.js). Steht dort schon „Nudeln (250 g)“, wird daraus „Nudeln (750 g)“. Danach gilt die Mahlzeit als eingekauft.
 * Beim Anlegen liest „Übernehmen“ Name, Personenzahl und Zutaten aus dem eingefügten Link eines Rezepts (Backend rezeptlink.py).
 * „Vorschlag“ nimmt das Gericht, dessen nächster Termin im Plan am weitesten weg liegt, nie gekochte zuerst.
 * Das heutige Gericht steht auf der Übersicht und im Bildschirmschoner. */

import { esc, icon, setHidden, setHtml, setText } from "./grundlagen.js";
import { DOMAIN } from "./version.js";
import { lsItems, lsOn, shopList } from "./listen.js";
import { addDays, monday, ymd } from "./kalender.js";
import { defCss, useCss } from "./stile.js";

const SLOTS = [["frueh", "Frühstück"], ["mittag", "Mittagessen"], ["abend", "Abendessen"]];
const SLOT_NAME = Object.fromEntries(SLOTS);
const MAX_P = 50;

const STIL = defCss("essen", `
.esgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr));gap:12px;align-items:start}
.eskarte{padding:14px 16px 16px;min-width:0}
.eskopf{display:flex;align-items:center;gap:8px;min-height:44px}.eskopf h2{flex:1;min-width:0;margin:0;font-size:17px;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.eskopf .iconbtn{width:44px;height:44px;flex:none}
.estag{display:flex;gap:12px;padding:6px 0;border-top:1px solid var(--hv-line)}.estag:first-child{border-top:0}.estag.vorbei{opacity:.55}
.estag>.d{width:44px;flex:none;padding-top:9px;line-height:1.2}.estag .d b{display:block;font-size:16px;font-weight:600}.estag .d small{font-size:13px;color:var(--hv-dim)}.estag.heute .d b{color:var(--hv-accent)}
.estag>.m{flex:1;min-width:0;display:flex;flex-direction:column;gap:4px}
.esm{display:flex;align-items:center;gap:10px;width:100%;min-height:46px;padding:6px 12px;border:0;border-radius:14px;background:var(--hv-surface-2);color:var(--hv-text);font:inherit;font-size:16px;text-align:left;cursor:pointer}
.esm.leer{background:none;box-shadow:inset 0 0 0 1px var(--hv-line);color:var(--hv-dim)}.esm span{flex:1;min-width:0;overflow-wrap:anywhere}.esm small{display:block;font-size:13px;color:var(--hv-dim)}.esm ha-icon{--mdc-icon-size:20px;flex:none;color:var(--hv-dim)}.esm ha-icon.da{color:var(--hv-ok)}
.esfuss{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}.esfuss .pbtn{flex:1 1 auto;justify-content:center;min-height:46px;font-size:15px}.esfuss .pbtn[disabled]{opacity:.45}.esfuss a.pbtn{color:inherit;text-decoration:none}
.eshinweis{margin:8px 0;font-size:15px;line-height:1.4;color:var(--hv-dim)}
.esliste{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,210px),1fr));gap:6px}
.estabs{display:flex;gap:6px}.estabs .altab{min-height:40px;font-size:14px}
.esov{display:flex;align-items:center;gap:12px;width:100%;box-sizing:border-box;padding:12px 14px;margin-bottom:12px;color:var(--hv-text);font:inherit;text-align:left;cursor:pointer}.esov[hidden]{display:none}.esov.side{margin-bottom:0;border-radius:16px}
.esov>ha-icon{--mdc-icon-size:22px;flex:none;color:var(--hv-dim)}.esov .t{flex:1;min-width:0}.esov .t>*{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.esov .t b{font-size:15px;font-weight:600}.esov .t small{font-size:13px;color:var(--hv-dim)}
/* Blatt: Gericht wählen, Mahlzeit, Gericht bearbeiten, Zutaten einkaufen (unter der Rückfrage .mbg) */
.esbg{position:fixed;inset:0;z-index:39;display:flex;align-items:center;justify-content:center;padding:16px;background:rgba(4,6,12,.55);-webkit-backdrop-filter:blur(4px);backdrop-filter:blur(4px)}
.app .modal.esblatt{width:min(540px,100%);max-height:min(88vh,760px);box-sizing:border-box;padding:14px 18px 18px;text-align:left;display:flex;flex-direction:column}
.esblatt .rumpf{overflow:hidden auto;min-height:0;display:flex;flex-direction:column;gap:10px;padding:4px 0}.esblatt .rumpf>*{flex:none}
.esblatt .inp{width:100%;box-sizing:border-box;min-height:46px;font-size:16px}.esblatt textarea.inp{min-height:190px;resize:vertical;line-height:1.5}
.esblatt label{display:flex;flex-direction:column;gap:5px;font-size:14px;color:var(--hv-dim)}
.esreihe{display:flex;gap:8px;align-items:center}.esreihe>.inp{flex:1;min-width:0}.esreihe .pbtn{min-height:46px;font-size:15px}.esreihe>span{flex:1;font-size:16px}
.esurl{align-items:flex-end}.esurl label{flex:1;min-width:0}
.eszahl{display:flex;align-items:center;gap:4px;font-size:18px;font-weight:600}.eszahl b{min-width:34px;text-align:center}.eszahl .iconbtn{width:44px;height:44px}
.esz.aus span{text-decoration:line-through;color:var(--hv-dim)}.esz[aria-pressed=true] ha-icon{color:var(--hv-ok)}
.app .dnessen .eskarte{padding:16px 20px 18px}
.app:not(.narrow,.f-hoch) .dnessen .esgrid{grid-template-columns:minmax(0,1fr)}
`);

/* ---------- Einstellungen ---------- */
const cfg = (L) => (L && L.essen) || {};
const slotsOf = (L) => { const l = SLOTS.map(([k]) => k).filter((k) => (cfg(L).slots || ["abend"]).includes(k)); return l.length ? l : ["abend"]; };
const personsOf = (L) => Number(cfg(L).persons) || 4;
/** Der Essensplan gehört zur Seite „Listen“ und braucht sie */
const esOn = (h, L) => cfg(L).enabled !== false && lsOn(h, L);

/* ---------- Daten per Abo ---------- */
const S = { data: null, sub: null, err: 0 };
const LISTENERS = new Set();
const notify = () => LISTENERS.forEach((fn) => { try { fn(); } catch (err) { console.warn(err); } });
const esListen = (fn) => LISTENERS.add(fn);
const esUnlisten = (fn) => LISTENERS.delete(fn);
/** { dishes, plan } oder null (lädt noch oder nicht erreichbar). Startet beim ersten Aufruf das Abo. */
function esData(h) {
  const conn = h && h.connection;
  if (!S.sub && conn && typeof conn.subscribeMessage === "function" && Date.now() - S.err > 60000) {
    const sub = S.sub = Promise.resolve().then(() => conn.subscribeMessage((d) => { if (S.sub === sub) { S.data = d; S.err = 0; notify(); } }, { type: `${DOMAIN}/essen_subscribe` }));
    sub.catch(() => { if (S.sub === sub) { S.sub = null; S.err = Date.now(); notify(); } });
  }
  return S.data;
}
/** Abo und offenes Blatt beenden (Panel geschlossen) */
function esStop(p) {
  esZu(p);
  if (S.sub) S.sub.then((un) => un && un()).catch(() => {});
  S.sub = S.data = null; S.err = 0;
}
async function send(p, msg) {
  try { return await p._hass.callWS({ type: `${DOMAIN}/essen`, ...msg }); } catch (err) { p._toast(`Nicht gespeichert: ${err && err.message ? err.message : err}`); return null; }
}

/* ---------- Mengen ---------- */
/* Schreibweisen → [Einheit, Faktor]; Gewicht zählt in g, Flüssiges in ml, „Stück“ ist eine Anzahl ohne Einheit */
const UNIT = {};
for (const [u, f, ...names] of [
  ["g", 1, "g", "gr", "gramm"], ["g", 1000, "kg", "kilo", "kilogramm"], ["ml", 1, "ml", "milliliter"], ["ml", 10, "cl"], ["ml", 100, "dl"], ["ml", 1000, "l", "liter"],
  ["", 1, "stück", "stk", "stck", "st"], ["EL", 1, "el", "esslöffel"], ["TL", 1, "tl", "teelöffel"], ["Msp.", 1, "msp", "messerspitze", "messerspitzen"],
  ["Dose", 1, "dose", "dosen"], ["Packung", 1, "packung", "packungen", "pck", "pckg", "pkg", "pack", "päckchen"], ["Becher", 1, "becher"], ["Bund", 1, "bund"],
  ["Prise", 1, "prise", "prisen"], ["Zehe", 1, "zehe", "zehen"], ["Glas", 1, "glas", "gläser"], ["Scheibe", 1, "scheibe", "scheiben"], ["Tasse", 1, "tasse", "tassen"],
  ["Flasche", 1, "flasche", "flaschen"], ["Beutel", 1, "beutel"], ["Tüte", 1, "tüte", "tüten"], ["Kopf", 1, "kopf", "köpfe"], ["Stange", 1, "stange", "stangen"], ["Würfel", 1, "würfel"],
]) for (const n of names) UNIT[n] = [u, f];
const PLURAL = { Dose: "Dosen", Packung: "Packungen", Prise: "Prisen", Zehe: "Zehen", Glas: "Gläser", Scheibe: "Scheiben", Tasse: "Tassen", Flasche: "Flaschen", Tüte: "Tüten", Kopf: "Köpfe", Stange: "Stangen" };
const BRUCH = { "½": 0.5, "¼": 0.25, "¾": 0.75, "⅓": 1 / 3, "⅔": 2 / 3 };
const unitOf = (w) => UNIT[String(w).toLowerCase().replace(/\.$/, "")];
const ZAHL = /^(?:ca\.?\s*)?(\d+\s*[½¼¾⅓⅔]|[½¼¾⅓⅔]|\d+\s+\d+\/\d+|\d+\/\d+|\d+(?:[.,]\d+)?(?:\s*[-–]\s*\d+(?:[.,]\d+)?)?)\s*(.*)$/i;
/** „1 ½“, „1/2“, „1,5“; bei „1–2“ die größere Zahl */
function zahl(s) {
  const l = s.split(/[-–]/), t = l[l.length - 1].trim().replace(",", ".").replace(/([½¼¾⅓⅔])/, " $1").trim();
  return t.split(/\s+/).reduce((n, x) => { const [a, b] = x.split("/"); return n + (BRUCH[x] || (b ? Number(a) / Number(b) : Number(a))); }, 0);
}
/** Zeile „250 g Nudeln“ → { n, q, u } in Grundeinheit; ohne Menge q = null, leere Zeile null */
function zeileLesen(text) {
  const s = String(text || "").replace(/^[\s\-–•*]+/, "").replace(/\s+/g, " ").trim(), m = ZAHL.exec(s);
  if (!s) return null;
  const q = m ? zahl(m[1]) : 0;
  if (!m || !m[2] || !(q > 0) || !Number.isFinite(q)) return { n: s, q: null, u: "" };
  const [wort, ...rest] = m[2].split(" "), e = rest.length ? unitOf(wort) : null;
  return e ? { n: rest.join(" "), q: q * e[1], u: e[0] } : { n: m[2], q, u: "" };
}
const rund = (v, n = 100) => String(Math.round(v * n) / n).replace(".", ",");
const BRUCH_TEXT = { 0.5: "½", 0.25: "¼", 0.75: "¾" };
function mengeText(q, u) {
  if (u === "g" || u === "ml") return q >= 1000 ? `${rund(q / 1000, 1000)} ${u === "g" ? "kg" : "l"}` : `${q < 10 ? rund(q) : rund(q, 1)} ${u}`;
  return `${BRUCH_TEXT[q] || rund(q)}${u ? ` ${q > 1 && PLURAL[u] ? PLURAL[u] : u}` : ""}`;
}
/** Zutat wieder als Zeile zum Bearbeiten */
const zeileText = (i) => (i.q ? `${mengeText(i.q, i.u)} ${i.n}` : i.n);
/** Zum Einkaufen: Anzahl, Dosen und Packungen ganz, Löffel auf halbe */
const kaufMenge = (q, u) => (u === "g" || u === "ml" ? q : /^(EL|TL|Tasse)$/.test(u) ? Math.ceil(q * 2 - 1e-6) / 2 : Math.ceil(q - 1e-6));

/* Einkauf: { name, m: Map(Einheit → Menge) }; als Text „Tomaten (400 g + 2 Dosen)“ */
/** Gleiche Zutat trotz Groß-/Kleinschreibung und Mehrzahl auf -n (Zwiebel, Zwiebeln) */
const schluessel = (n) => n.trim().toLowerCase().replace(/([elr])n$/, "$1");
const kaufText = (w) => { const l = [...w.m].map(([u, q]) => mengeText(q, u)); return (l.length ? `${w.name.slice(0, 180)} (${l.join(" + ")})` : w.name).slice(0, 255); };
/** Eintrag der Einkaufsliste lesen; Klammern ohne Menge („Milch (laktosefrei)“) gehören zum Namen */
function kaufLesen(text) {
  const s = String(text || "").trim(), m = /^(.+?)\s*\(([^()]+)\)$/.exec(s), out = { name: s, m: new Map() };
  if (!m) return out;
  const mengen = new Map();
  for (const teil of m[2].split("+")) {
    const z = ZAHL.exec(teil.trim()), e = z && z[2] ? unitOf(z[2]) : ["", 1];
    if (!z || !e) return out;
    mengen.set(e[0], (mengen.get(e[0]) || 0) + zahl(z[1]) * e[1]);
  }
  return { name: m[1], m: mengen };
}
function dazu(a, b) { const m = new Map(a.m); for (const [u, q] of b.m) m.set(u, (m.get(u) || 0) + q); return { name: a.name, m }; }
/** Zutaten mehrerer Mahlzeiten zusammenzählen: [{ dish, persons }] → [{ name, m }], nach Name sortiert */
function zusammen(teile) {
  const out = new Map();
  for (const { dish, persons } of teile) for (const i of dish.ings) {
    const k = schluessel(i.n), w = out.get(k) || { name: i.n, m: new Map() };
    if (i.n.length > w.name.length) w.name = i.n;  // Mehrzahl
    if (i.q) w.m.set(i.u, (w.m.get(i.u) || 0) + (i.q * persons) / dish.portions);
    out.set(k, w);
  }
  for (const w of out.values()) for (const [u, q] of w.m) w.m.set(u, kaufMenge(q, u));
  return [...out.values()].sort((a, b) => a.name.localeCompare(b.name, "de"));
}
/** Was auf der Liste zu tun ist: null (steht schon so da) oder [Dienst, Daten] für todo.* */
function kaufSchritt(items, w, kannAendern) {
  const k = schluessel(w.name), treffer = (fertig) => (items || []).find((i) => (i.status === "completed") === fertig && schluessel(kaufLesen(i.summary).name) === k);
  const offen = treffer(false), alt = treffer(true);
  if (offen) {
    const neu = kaufText(dazu(kaufLesen(offen.summary), w));
    if (neu === offen.summary) return null;
    if (kannAendern) return ["update_item", { item: offen.uid, rename: neu }];
  } else if (alt && kannAendern) {
    const neu = kaufText(w);
    return ["update_item", { item: alt.uid, status: "needs_action", ...(neu !== alt.summary ? { rename: neu } : {}) }];
  }
  return ["add_item", { item: kaufText(w) }];
}

/* ---------- Plan ---------- */
const eintrag = (d, tag, slot) => ((d && d.plan[tag]) || {})[slot] || null;
const gericht = (d, e) => (e && e.dish && d.dishes[e.dish]) || null;
const nameOf = (d, e) => { const g = gericht(d, e); return g ? g.name : (e && e.text) || ""; };
const datum = (tag) => { const [j, m, t] = tag.split("-").map(Number); return new Date(j, m - 1, t); };
const kurz = (tag) => datum(tag).toLocaleDateString("de-DE", { day: "numeric", month: "numeric" });
const lang = (tag) => datum(tag).toLocaleDateString("de-DE", { weekday: "long", day: "numeric", month: "long" });
const woche = (p) => { const m = addDays(monday(new Date()), 7 * (p._esWoche || 0)); return Array.from({ length: 7 }, (_, i) => ymd(addDays(m, i))); };
/** Gerichte nach Abstand zum nächsten Termin im Plan, am weitesten weg zuerst: [{ id, tage (Infinity = nie), zuletzt }] */
function vorschlaege(d, tag) {
  const ziel = datum(tag).getTime(), heute = ymd(new Date()), A = {};
  for (const [t, slots] of Object.entries(d.plan)) for (const e of Object.values(slots)) if (e.dish) {
    const a = A[e.dish] || (A[e.dish] = { tage: Infinity, zuletzt: "" });
    a.tage = Math.min(a.tage, Math.round(Math.abs(datum(t).getTime() - ziel) / 86400000));
    if (t <= heute && t > a.zuletzt) a.zuletzt = t;
  }
  const weite = (x) => (x.tage === Infinity ? 1e9 : x.tage);
  return Object.keys(d.dishes).map((id) => ({ id, tage: Infinity, zuletzt: "", ...A[id] }))
    .sort((a, b) => weite(b) - weite(a) || d.dishes[a.id].name.localeCompare(d.dishes[b.id].name, "de"));
}
const zuletztText = (x) => (x && x.zuletzt ? `zuletzt ${x.zuletzt === ymd(new Date()) ? "heute" : `am ${kurz(x.zuletzt)}`}` : x && x.tage !== Infinity ? "schon geplant" : "noch nie gekocht");
/** Mahlzeiten mit Zutaten der gezeigten Woche ab heute, die noch nicht eingekauft sind: [[Tag, Mahlzeit]] */
function offeneMahlzeiten(p, d) {
  const heute = ymd(new Date());
  return woche(p).filter((t) => t >= heute).flatMap((t) => slotsOf(p._layout).map((s) => [t, s]))
    .filter(([t, s]) => { const e = eintrag(d, t, s), g = gericht(d, e); return g && g.ings.length && !e.done; });
}

/* ---------- Seite ---------- */
const TEILE = [["listen", "Listen", ""], ["listen/essen", "Essensplan", "essen"]];
const esZeigt = (p) => p._view === "listen" && p._arg === "essen" && esOn(p._hass, p._layout);
/** Umschalter „Listen | Essensplan“ in der Kopfzeile der Seite */
function esTabsHTML(p) {
  if (!esOn(p._hass, p._layout)) return "";
  useCss(STIL);
  return `<div class="estabs" role="group" aria-label="Teil der Seite">${TEILE.map(([to, t, a]) => { const an = (esZeigt(p) ? "essen" : "") === a; return `<button class="altab${an ? " on" : ""}" data-act="go" data-to="${to}" aria-pressed="${an}"><span>${t}</span></button>`; }).join("")}</div>`;
}
/** Dieselben Teile für die Kopfzeile der Bühne: [[Attribute, Text, gewählt]] (segHTML in design-rahmen.js) */
const esSeg = (p) => (esOn(p._hass, p._layout) ? TEILE.map(([to, t, a]) => [`data-act="go" data-to="${to}"`, t, (esZeigt(p) ? "essen" : "") === a]) : []);

function esPlanHTML(cls = "") {
  useCss(STIL);
  const kn = (d, ic, t) => `<button class="iconbtn" data-act="es-woche" data-d="${d}" aria-label="${t}" title="${t}">${icon(ic)}</button>`;
  return `<section class="glass eskarte ${cls}" data-u="esplan" data-neu="listen takt"><div class="eskopf"><h2></h2>${kn(-1, "mdi:chevron-left", "Woche zurück")}${kn(0, "mdi:calendar-today", "Diese Woche")}${kn(1, "mdi:chevron-right", "Woche vor")}</div>
    <div class="dnlst"></div><div class="esfuss"><button class="pbtn" data-act="es-kaufen">${icon("mdi:cart-plus")}Zutaten einkaufen</button></div></section>`;
}
const esSammlungHTML = () => `<section class="glass eskarte" data-u="esgerichte" data-neu="listen"><div class="eskopf"><h2>Gerichte</h2><button class="pbtn" data-act="es-neu">${icon("mdi:plus")}Neues Gericht</button></div><div class="esliste"></div></section>`;
/** oben = Plan steht schon auf der Bühne des 3D-Hauses; ideen = Karte „Neue Ideen“ (rezeptideen.js) */
function esPageHTML(p, oben, ideen = "") {
  useCss(STIL);
  return `<div class="ptitle"><h1>Essensplan</h1><span class="sp"></span>${oben ? "" : esTabsHTML(p)}</div><div class="esgrid">${oben ? "" : esPlanHTML() + ideen}${esSammlungHTML()}</div>`;
}
const wartet = () => `<p class="eshinweis">${S.err ? "Essensplan nicht erreichbar. Nach einem Update Home Assistant einmal neu starten." : "Lade …"}</p>`;
function updatePlan(el, p) {
  const d = esData(p._hass), W = woche(p), heute = ymd(new Date()), slots = slotsOf(p._layout), n = p._esWoche || 0, std = personsOf(p._layout);
  setText(el, "h2", n === 0 ? "Diese Woche" : n === 1 ? "Nächste Woche" : `${kurz(W[0])} – ${kurz(W[6])}`);
  setHtml(el.querySelector(".dnlst"), !d ? wartet() : W.map((t) => `<div class="estag${t === heute ? " heute" : t < heute ? " vorbei" : ""}"><span class="d"><b>${datum(t).toLocaleDateString("de-DE", { weekday: "short" }).replace(".", "")}</b><small>${kurz(t)}</small></span><div class="m">${slots.map((s) => {
    const e = eintrag(d, t, s), g = gericht(d, e), sub = [slots.length > 1 ? SLOT_NAME[s] : "", e && e.persons && e.persons !== std ? `${e.persons} ${e.persons === 1 ? "Person" : "Personen"}` : ""].filter(Boolean).join(" · ");
    return `<button class="esm${e ? "" : " leer"}" data-act="es-tag" data-tag="${t}" data-slot="${s}"><span>${e ? esc(nameOf(d, e)) : "Gericht wählen"}${sub ? `<small>${sub}</small>` : ""}</span>${e && e.done ? icon("mdi:cart-check", "da") : e ? (g && g.ings.length ? icon("mdi:chevron-right") : "") : icon("mdi:plus")}</button>`;
  }).join("")}</div></div>`).join(""));
  el.querySelector('[data-act="es-kaufen"]').disabled = !d || !offeneMahlzeiten(p, d).length;
}
function updateGerichte(el, p) {
  const d = esData(p._hass);
  if (!d) { setHtml(el.querySelector(".esliste"), wartet()); return; }
  const V = Object.fromEntries(vorschlaege(d, ymd(new Date())).map((x) => [x.id, x]));
  const l = Object.entries(d.dishes).sort((a, b) => a[1].name.localeCompare(b[1].name, "de"));
  setText(el, "h2", l.length ? `Gerichte (${l.length})` : "Gerichte");
  setHtml(el.querySelector(".esliste"), l.map(([id, g]) => `<button class="esm" data-act="es-gericht" data-id="${id}"><span>${esc(g.name)}<small>${g.ings.length ? `${g.ings.length} ${g.ings.length === 1 ? "Zutat" : "Zutaten"}` : "ohne Zutaten"} · ${zuletztText(V[id])}</small></span></button>`).join("")
    || '<p class="eshinweis">Noch keine Gerichte. Lege eures Lieblingsessen mit Zutaten an, dann lässt es sich einplanen und einkaufen.</p>');
}

/* ---------- Heute: Übersicht und Bildschirmschoner ---------- */
/** Heute geplantes Essen als Text; bei mehreren Mahlzeiten mit deren Namen */
function heuteText(h, L) {
  const d = esData(h), slots = slotsOf(L), tag = ymd(new Date());
  return slots.map((s) => [s, nameOf(d, eintrag(d, tag, s))]).filter(([, n]) => n).map(([s, n]) => (slots.length > 1 ? `${SLOT_NAME[s]}: ${n}` : n)).join(" · ");
}
/** Karte „Heute gibt es“; im Abschnitt „Heute“ des 3D-Hauses mit heute = true in dessen Aufbau */
function esCardHTML(h, L, variant = "", heute = false) {
  if (!esOn(h, L) || cfg(L).card === false) return "";
  useCss(STIL);
  const ic = icon("mdi:silverware-fork-knife");
  return `<button class="glass ${heute ? "dhk" : `esov ${variant}`}" data-u="esheute" data-neu="listen takt" data-act="go" data-to="listen/essen" hidden>${heute ? `<span class="dhvorn">${ic}</span>` : ic}<span class="t"><b></b><small>Heute gibt es</small></span>${icon("mdi:chevron-right")}</button>`;
}
function updateHeute(el, p) {
  const t = heuteText(p._hass, p._layout);
  setHidden(el, !t);
  setText(el, ".t b", t);
}
function esSaverHTML(h, L) {
  const t = esOn(h, L) && cfg(L).saver !== false ? heuteText(h, L) : "";
  return t ? `<span>${icon("mdi:silverware-fork-knife")}${esc(`Heute: ${t}`)}</span>` : "";
}

/* ---------- Blatt ---------- */
function esZu(p) {
  if (p._esBlatt) p._esBlatt.remove();
  if (p._esTaste) window.removeEventListener("keydown", p._esTaste);
  p._esBlatt = p._esTaste = null;
}
function blatt(p, titel, rumpf, fuss = "") {
  esZu(p);
  useCss(STIL);
  const m = p._esBlatt = document.createElement("div");
  m.className = "esbg";
  m.innerHTML = `<div class="modal glass esblatt" role="dialog" aria-modal="true" aria-label="${esc(titel)}"><div class="eskopf"><h2>${esc(titel)}</h2><button class="iconbtn" data-act="es-zu" aria-label="Schließen" title="Schließen">${icon("mdi:close")}</button></div>
    <div class="rumpf">${rumpf}</div>${fuss ? `<div class="esfuss">${fuss}</div>` : ""}</div>`;
  m.addEventListener("click", (ev) => { if (ev.target === m && !m.querySelector("textarea")) esZu(p); });  // ein Formular nicht aus Versehen schließen
  p._esTaste = (ev) => { if (ev.key === "Escape" && !p.shadowRoot.querySelector(".mbg")) esZu(p); };
  window.addEventListener("keydown", p._esTaste);
  esHalten(p);
  return m;
}
/** Nach einem Neuaufbau des Panels das offene Blatt samt Eingaben wieder einhängen; auf einer anderen Seite schließen */
function esHalten(p) {
  if (!esZeigt(p)) { p._esWoche = 0; esZu(p); return; }  // beim nächsten Öffnen wieder diese Woche
  if (!p._esBlatt) return;
  (p.shadowRoot.querySelector(".app") || p.shadowRoot).appendChild(p._esBlatt);
}
const knopf = (act, ic, t, attr = "") => `<button class="pbtn" data-act="${act}" ${attr}>${icon(ic)}${t}</button>`;
const ort = (tag, slot) => `data-tag="${esc(tag)}" data-slot="${esc(slot)}"`;
const titelOf = (p, tag, slot) => `${lang(tag)}${slotsOf(p._layout).length > 1 ? `, ${SLOT_NAME[slot]}` : ""}`;

/* Gericht für einen Tag wählen */
function wahlBlatt(p, tag, slot) {
  const m = blatt(p, titelOf(p, tag, slot), `<div class="esreihe"><input class="inp" type="text" maxlength="80" autocomplete="off" enterkeyhint="done" data-es="suche" placeholder="Gericht suchen oder eintragen, z. B. Reste" aria-label="Gericht suchen oder eintragen">${knopf("es-vorschlag", "mdi:lightbulb-on-outline", "Vorschlag")}</div><div class="treffer rumpf"></div>`);
  p._esWahl = { tag, slot, i: -1 };
  const inp = m.querySelector("[data-es=suche]");
  inp.addEventListener("input", () => { p._esWahl.i = -1; wahlListe(p); });
  inp.addEventListener("keydown", (e) => {
    const text = inp.value.trim();
    if (e.key !== "Enter" || e.isComposing || !text) return;
    e.preventDefault();
    const g = Object.entries((esData(p._hass) || { dishes: {} }).dishes).find(([, x]) => x.name.toLowerCase() === text.toLowerCase());
    setzen(p, tag, slot, g ? { dish: g[0] } : { text });
  });
  wahlListe(p);
}
function wahlListe(p) {
  const el = p._esBlatt && p._esBlatt.querySelector(".treffer"), d = esData(p._hass), W = p._esWahl;
  if (!el || !d) return;
  const text = p._esBlatt.querySelector("[data-es=suche]").value.trim(), q = text.toLowerCase(), V = vorschlaege(d, W.tag);
  const zeile = (x, ic = "") => `<button class="esm" data-act="es-nimm" data-id="${x.id}"><span>${esc(d.dishes[x.id].name)}<small>${ic ? "Vorschlag, " : ""}${zuletztText(x)}</small></span>${icon(ic || "mdi:plus")}</button>`;
  const tipp = W.i >= 0 && V.length ? V[W.i % V.length] : null;
  const l = V.filter((x) => x !== tipp && d.dishes[x.id].name.toLowerCase().includes(q)).sort((a, b) => d.dishes[a.id].name.localeCompare(d.dishes[b.id].name, "de"));
  const neu = text && !l.some((x) => d.dishes[x.id].name.toLowerCase() === q);
  setHtml(el, (tipp ? zeile(tipp, "mdi:lightbulb-on-outline") : "")
    + (neu ? `<button class="esm" data-act="es-text"><span>„${esc(text)}“ eintragen<small>nur als Text, ohne Zutaten</small></span>${icon("mdi:text-short")}</button><button class="esm" data-act="es-neu"><span>„${esc(text)}“ als Gericht anlegen<small>mit Zutaten für die Einkaufsliste</small></span>${icon("mdi:pencil-plus-outline")}</button>` : "")
    + l.map((x) => zeile(x)).join("")
    || `<p class="eshinweis">Noch keine Gerichte in der Sammlung.</p>${knopf("es-neu", "mdi:plus", "Neues Gericht")}`);
}
async function setzen(p, tag, slot, entry) {
  if (await send(p, { action: "set", day: tag, slot, entry })) esZu(p);
}

/* Geplante Mahlzeit */
function mahlzeitBlatt(p, tag, slot) {
  const d = esData(p._hass), e = eintrag(d, tag, slot), g = gericht(d, e), a = ort(tag, slot);
  if (!e) { wahlBlatt(p, tag, slot); return; }
  const n = e.persons || personsOf(p._layout);
  blatt(p, nameOf(d, e), `<p class="eshinweis">${esc(titelOf(p, tag, slot))}${e.done ? ". Die Zutaten stehen schon auf der Einkaufsliste." : ""}</p>
    ${g ? `<div class="esreihe"><span>Personen</span><div class="eszahl"><button class="iconbtn" data-act="es-pers" data-d="-1" ${a} aria-label="Weniger">${icon("mdi:minus")}</button><b data-es="pers">${n}</b><button class="iconbtn" data-act="es-pers" data-d="1" ${a} aria-label="Mehr">${icon("mdi:plus")}</button></div></div>` : ""}`,
  `${g && g.ings.length ? knopf("es-kaufen", "mdi:cart-plus", "Zutaten einkaufen", a) : ""}${g && g.url ? `<a class="pbtn" href="${esc(g.url)}" target="_blank" rel="noopener noreferrer">${icon("mdi:open-in-new")}Rezept</a>` : ""}
    ${g ? knopf("es-gericht", "mdi:pencil-outline", "Bearbeiten", `data-id="${e.dish}"`) : ""}${knopf("es-anders", "mdi:swap-horizontal", "Anderes Gericht", a)}${knopf("es-weg", "mdi:delete-outline", "Aus dem Plan", a)}`);
}
async function personen(p, t) {
  const { tag, slot } = t.dataset, e = eintrag(esData(p._hass), tag, slot), b = p._esBlatt && p._esBlatt.querySelector("[data-es=pers]");
  if (!e || !b) return;
  const n = Math.min(MAX_P, Math.max(1, Number(b.textContent) + Number(t.dataset.d)));
  b.textContent = String(n);
  await send(p, { action: "set", day: tag, slot, entry: { ...(e.dish ? { dish: e.dish } : { text: e.text }), ...(n === personsOf(p._layout) ? {} : { persons: n }) } });
}

/* Gericht anlegen oder bearbeiten; vor = Vorgaben für ein neues { name, url, portions, ings: [Zeile], hinweis }; ziel = { tag, slot }: danach gleich einplanen */
function gerichtBlatt(p, id, vor = {}, ziel = null) {
  const g = id ? (esData(p._hass) || { dishes: {} }).dishes[id] : { name: "", url: "", ...vor, portions: vor.portions || personsOf(p._layout), ings: (vor.ings || []).map(zeileLesen).filter(Boolean) };
  if (!g) return;
  p._esForm = { id, ziel };
  const weg = id ? knopf("es-loeschen", "mdi:delete-outline", "Löschen", `data-id="${id}" data-confirm="always" data-ctitle="Gericht löschen?" data-ctext="${esc(`„${g.name}“ verschwindet aus der Sammlung. Im Plan bleibt der Name stehen.`)}" data-cok="Löschen" data-cicon="mdi:delete-outline"`) : "";
  const link = (t) => `<label>${t}<input class="inp" type="url" maxlength="500" autocomplete="off" data-es="url" value="${esc(g.url)}" placeholder="https://…"></label>`;
  const m = blatt(p, id ? "Gericht bearbeiten" : "Neues Gericht", `${id ? "" : `<div class="esreihe esurl">${link("Link zum Rezept, z. B. von Chefkoch (freiwillig)")}${knopf("es-holen", "mdi:download-outline", "Übernehmen")}</div><p class="eshinweis" style="margin:0" data-es="hinweis" aria-live="polite"${vor.hinweis ? "" : " hidden"}>${esc(vor.hinweis || "")}</p>`}<label>Name<input class="inp" type="text" maxlength="80" autocomplete="off" data-es="name" value="${esc(g.name)}"></label>
    <label>Zutaten, eine je Zeile<textarea class="inp" data-es="ings" placeholder="250 g Nudeln&#10;2 Zwiebeln&#10;1 Dose Tomaten&#10;Salz">${esc(g.ings.map(zeileText).join("\n"))}</textarea></label>
    <label>Die Mengen reichen für so viele Personen<input class="inp" type="number" min="1" max="${MAX_P}" inputmode="numeric" data-es="portions" value="${g.portions}"></label>${id ? link("Link zum Rezept (freiwillig)") : ""}`,
  weg + (g.url ? `<a class="pbtn" href="${esc(g.url)}" target="_blank" rel="noopener noreferrer">${icon("mdi:open-in-new")}Rezept öffnen</a>` : "") + knopf("es-speichern", "mdi:check", ziel ? "Speichern und einplanen" : "Speichern"));
  if (!id) m.querySelector("[data-es=url]").addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.isComposing) { e.preventDefault(); rezeptHolen(p); } });
}
/** Rezept hinter dem Link ins Formular übernehmen; gespeichert wird erst danach. Ein schon eingegebener Name bleibt. */
async function rezeptHolen(p) {
  const F = p._esForm, m = p._esBlatt, feld = (k) => m.querySelector(`[data-es=${k}]`), b = m.querySelector("[data-act=es-holen]");
  const url = (/https?:\/\/\S+/.exec(feld("url").value) || [])[0];  // geteilt wird oft „Schau mal: https://…“
  const sag = (t) => { setHidden(feld("hinweis"), !t); setText(m, "[data-es=hinweis]", t); };
  if (b.disabled) return;
  if (!url) { sag("Bitte zuerst den Link eines Rezepts einfügen."); return; }
  feld("url").value = url;
  b.disabled = true; sag("Lese das Rezept …");
  try {
    const r = await p._hass.callWS({ type: `${DOMAIN}/rezept_link`, url });
    if (p._esForm !== F) return;
    if (!feld("name").value.trim()) feld("name").value = r.name;
    feld("ings").value = r.ings.join("\n");
    if (r.portions) feld("portions").value = String(r.portions);
    sag(`${r.ings.length} ${r.ings.length === 1 ? "Zutat" : "Zutaten"} übernommen, bitte kurz prüfen.${r.portions ? "" : " Für wie viele Personen die Mengen reichen, steht nicht dabei."}`);
  } catch (err) {
    sag(err && err.code === "unknown_command" ? "Nach dem Update Home Assistant einmal neu starten." : (err && err.message) || "Die Seite ist nicht erreichbar.");
  }
  b.disabled = false;
}
async function gerichtSpeichern(p) {
  const F = p._esForm, v = (k) => p._esBlatt.querySelector(`[data-es=${k}]`).value.trim(), name = v("name"), url = v("url"), portions = Number(v("portions"));
  if (!name) { p._toast("Bitte einen Namen eingeben"); return; }
  if (!Number.isInteger(portions) || portions < 1 || portions > MAX_P) { p._toast(`Personen: 1 bis ${MAX_P}`); return; }
  if (url && !/^https?:\/\/\S+$/.test(url)) { p._toast("Der Link muss mit https:// beginnen"); return; }
  const ings = v("ings").split("\n").map(zeileLesen).filter(Boolean);
  if (ings.length > 60) { p._toast("Höchstens 60 Zutaten"); return; }
  const r = await send(p, { action: "dish_save", ...(F.id ? { dish_id: F.id } : {}), dish: { name, portions, url, ings } });
  if (!r) return;
  if (F.ziel) await setzen(p, F.ziel.tag, F.ziel.slot, { dish: r.dish_id }); else esZu(p);
}

/* Zutaten einkaufen: liste = [[Tag, Mahlzeit]] */
function kaufBlatt(p, liste) {
  const d = esData(p._hass), L = p._layout;
  if (!shopList(p._hass, L)) { p._toast("Keine Einkaufsliste gefunden"); return; }
  lsItems(p._hass, shopList(p._hass, L).eid);  // Abo der Liste anstoßen
  const teile = liste.map(([t, s]) => eintrag(d, t, s)).filter((e) => gericht(d, e)).map((e) => ({ dish: gericht(d, e), persons: e.persons || personsOf(L), done: e.done }));
  const waren = zusammen(teile);
  if (!waren.length) { p._toast("Keine Zutaten eingetragen"); return; }
  p._esKauf = { liste, waren: waren.map((w) => ({ w, an: true })) };
  blatt(p, "Zutaten einkaufen", `<p class="eshinweis">${esc(teile.map((x) => x.dish.name).join(", "))}<br>${teile.some((x) => x.done) ? "Diese Zutaten standen schon auf der Einkaufsliste und kommen noch einmal dazu. " : ""}Tippe an, was ihr schon dahabt.</p><div class="esliste kauf"></div>`,
    knopf("es-liste", "mdi:cart-plus", "Auf die Einkaufsliste"));
  kaufZeigen(p);
}
function kaufZeigen(p) {
  const K = p._esKauf, m = p._esBlatt, n = K.waren.filter((x) => x.an).length, b = m && m.querySelector("[data-act=es-liste]");
  if (!b) return;
  setHtml(m.querySelector(".kauf"), K.waren.map((x, i) => `<button class="esm esz${x.an ? "" : " aus"}" data-act="es-hab" data-i="${i}" aria-pressed="${x.an}">${icon(x.an ? "mdi:cart-outline" : "mdi:home-check-outline")}<span>${esc(kaufText(x.w))}</span></button>`).join(""));
  setHtml(b, `${icon("mdi:cart-plus")}${n ? `${n} auf die Einkaufsliste` : "Alles schon da"}`);
}
async function einkaufen(p, t) {
  const h = p._hass, K = p._esKauf, l = shopList(h, p._layout), items = l && lsItems(h, l.eid);
  if (!l || !items) { p._toast("Einkaufsliste lädt noch, bitte gleich noch einmal"); return; }
  const ft = Number(h.states[l.eid].attributes.supported_features) || 0, los = K.waren.filter((x) => x.an), stand = structuredClone(items);
  t.disabled = true;
  for (const x of los) {
    const s = kaufSchritt(stand, x.w, !!(ft & 4));
    try { if (s) await h.callService("todo", s[0], { entity_id: l.eid, ...s[1] }); } catch (err) {
      // Was schon auf der Liste steht, nicht noch einmal eintragen
      K.waren = K.waren.filter((y) => !y.drauf);
      t.disabled = false; kaufZeigen(p);
      p._toast(`Nicht alles eingetragen: ${err && err.message ? err.message : err}`);
      return;
    }
    x.drauf = true;
  }
  if (!(await send(p, { action: "done", items: K.liste }))) { t.disabled = false; return; }
  if (p._esKauf === K) esZu(p);
  p._toast(los.length ? `${los.length} ${los.length === 1 ? "Zutat steht" : "Zutaten stehen"} auf „${l.name}“` : "Als eingekauft gemerkt");
}

/* ---------- Aktionen ---------- */
function esAction(p, act, t) {
  const d = esData(p._hass), D = t.dataset, W = p._esWahl;
  if (act === "es-zu") { esZu(p); return; }
  if (act === "es-woche") {
    const n = Number(D.d);
    p._esWoche = n ? Math.max(-50, Math.min(50, (p._esWoche || 0) + n)) : 0;
    p.shadowRoot.querySelectorAll('[data-u="esplan"]').forEach((el) => updatePlan(el, p));
    return;
  }
  if (!d) { p._toast("Essensplan lädt noch"); return; }
  if (act === "es-tag") mahlzeitBlatt(p, D.tag, D.slot);
  else if (act === "es-anders") wahlBlatt(p, D.tag, D.slot);
  else if (act === "es-weg") setzen(p, D.tag, D.slot, null);
  else if (act === "es-pers") personen(p, t);
  else if (act === "es-nimm") setzen(p, W.tag, W.slot, { dish: D.id });
  else if (act === "es-text") setzen(p, W.tag, W.slot, { text: p._esBlatt.querySelector("[data-es=suche]").value.trim() });
  else if (act === "es-vorschlag") {
    if (!Object.keys(d.dishes).length) { p._toast("Noch keine Gerichte in der Sammlung"); return; }
    W.i += 1; p._esBlatt.querySelector("[data-es=suche]").value = ""; wahlListe(p);
  } else if (act === "es-neu") {
    const s = p._esBlatt && p._esBlatt.contains(t) ? p._esBlatt.querySelector("[data-es=suche]") : null;
    gerichtBlatt(p, null, { name: s ? s.value.trim() : "" }, s ? { tag: W.tag, slot: W.slot } : null);
  } else if (act === "es-gericht") gerichtBlatt(p, D.id);
  else if (act === "es-holen") rezeptHolen(p);
  else if (act === "es-speichern") gerichtSpeichern(p);
  else if (act === "es-loeschen") send(p, { action: "dish_delete", dish_id: D.id }).then((r) => { if (r) esZu(p); });
  else if (act === "es-kaufen") kaufBlatt(p, D.tag ? [[D.tag, D.slot]] : offeneMahlzeiten(p, d));
  else if (act === "es-hab") { const x = p._esKauf.waren[Number(D.i)]; x.an = !x.an; kaufZeigen(p); }
  else if (act === "es-liste") einkaufen(p, t);
}

/* ---------- Einstellungen → Alltag → Essensplan ---------- */
function esSettingsHTML(D) {
  const C = D.essen || {}, slots = slotsOf(D);
  const tg = (key, label, hint) => `<div class="srow"><span class="lbl">${label}${hint ? `<small>${hint}</small>` : ""}</span><label class="tgl"><input type="checkbox" data-set="essen.${key}" data-bool="1" ${C[key] !== false ? "checked" : ""}><span></span></label></div>`;
  return `<div class="set glass" data-sec="essen"><h2>${icon("mdi:silverware-fork-knife")}Essensplan</h2>
    <p class="hint">Gerichte der Woche planen, umschaltbar auf der Seite „Listen“. Zutaten kommen per Knopf auf die erste Einkaufsliste, umgerechnet auf die Personenzahl. Planen darf jeder, der die Visualisierung öffnen kann.</p>
    ${tg("enabled", "Essensplan zeigen", "braucht die Seite „Listen“")}
    <div class="srow"><span class="lbl">Mahlzeiten</span><span class="mchips">${SLOTS.map(([k, t]) => `<button class="altab sm${slots.includes(k) ? " on" : ""}" data-act="s-es-slot" data-k="${k}" aria-pressed="${slots.includes(k)}"><span>${t}</span></button>`).join("")}</span></div>
    <div class="srow"><span class="lbl">Personen</span><input class="inp s" type="number" min="1" max="${MAX_P}" data-set="essen.persons" data-num="1" value="${personsOf(D)}" aria-label="Personen"></div>
    ${tg("ideas", "Neue Ideen zeigen", "Koch-Wiki und Rezepte des Tages von Chefkoch neben dem Wochenplan")}
    ${tg("card", "Heutiges Gericht auf der Übersicht")}
    ${tg("saver", "Im Bildschirmschoner", "„Heute: Spaghetti Bolognese“")}</div>`;
}
function esSetAction(p, act, t) {
  if (act !== "s-es-slot" || !p._draft) return false;
  const cur = slotsOf(p._draft), k = t.dataset.k, neu = cur.includes(k) ? cur.filter((x) => x !== k) : [...cur, k];
  if (!neu.length) { p._toast("Mindestens eine Mahlzeit"); return true; }
  p._draft.essen = { ...(p._draft.essen || {}), slots: SLOTS.map(([s]) => s).filter((s) => neu.includes(s)) };
  p._dirtySettings = true;
  p._rerenderSettings();
  return true;
}

const ES_UPD = {
  esplan: { watch: () => [], run: updatePlan },
  esgerichte: { watch: () => [], run: updateGerichte },
  esheute: { watch: () => [], run: updateHeute },
};

export { blatt, datum, eintrag, ES_UPD, esAction, esCardHTML, esData, esHalten, esListen, esOn, esPageHTML, esPlanHTML, esSaverHTML, esSeg, esSetAction, esSettingsHTML, esStop, esTabsHTML, esUnlisten, esZeigt, esZu, gerichtBlatt, kaufLesen, kaufSchritt, kaufText, knopf, MAX_P, mengeText, personsOf, send, SLOT_NAME, slotsOf, vorschlaege, zeileLesen, zeileText, zusammen };
