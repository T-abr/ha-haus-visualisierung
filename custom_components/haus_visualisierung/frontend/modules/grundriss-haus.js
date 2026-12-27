/* Haus Visualisierung – Grundriss im Design „3D-Haus“: die Etagen aus dem Hauspaket statt des gezeichneten Plans.
 * hausPlaene baut aus jeder Etage des Pakets einen Plan wie im Layout (`rooms`, `items`, `doors`, `smap`), nur in den
 * Einheiten des gerenderten Bildes. planHTML und updatePlan (grundriss.js) zeichnen ihn wie jeden anderen, daher gelten
 * Temperaturfarbe, Symbole, Bewegungsspur, Energiefluss, Tagesspanne, langer Tipp und Zeitreise auch hier. Das Bild samt
 * Licht je Raum kommt aus buehne.js.
 * Platzierte Geräte, Türen und Treppen stehen nur im gezeichneten Plan. Räume, die es in beiden gibt, liefern die Abbildung
 * (affin, kleinste Quadrate über die Raummitten); passt sie nicht, bleiben die Geräte in der Symbolreihe am Raumnamen. */

import { esc, icon } from "./grundlagen.js";
import { designOf } from "./design.js";
import { grundStil, leer, menuKnopf, wartet, warnHTML } from "./design-seiten.js";
import { paketHaus, raumBereich } from "./hauspaket.js";
import { inside, r1, segDist } from "./grundriss.js";
import { defCss, useCss } from "./stile.js";

const STIL = defCss("grundriss-haus", `
.gpbox.haus{background:none;border:0;overflow:visible}.gpbox.haus.zoomed{overflow:hidden;border-radius:24px}
.gpbox.haus .gpzm>.dzst{position:absolute;inset:0;aspect-ratio:auto}
/* Farbe liegt auf dem sichtbaren Boden (.dzboden, buehne.js); angetippt wird .gphit */
.gpbox.haus .gpfarbe{mix-blend-mode:color}
/* Paket ohne Maske: weich und etwas kleiner als der Raum, damit die vorderen Wände frei bleiben */
.gpbox.haus:not(.boden) .gprs{filter:blur(calc(100cqw/150))}.gpbox.haus:not(.boden) .gpr{transform-box:fill-box;transform-origin:50% 50%;transform:translateY(-10%) scale(.76)}
.gphit{fill:transparent;cursor:pointer}.gpbox.haus .gpr{fill:transparent;stroke:none;pointer-events:none}.gpbox.haus .gpr.tc{fill:color-mix(in srgb,var(--gpc) 75%,transparent)}
.gpbox.haus:has(.gpr.alarm,.gpr.warn,.gpr.pulse) .gpfarbe{mix-blend-mode:normal}
.gpbox.haus:has(.gpr.alarm,.gpr.warn,.gpr.pulse) .gpr.tc:not(.alarm,.warn,.pulse){fill:color-mix(in srgb,var(--gpc) 30%,transparent)}
.gpbox.haus .gpr.warn{fill:rgba(255,159,67,.5)}
/* Licht zeigt das Bild selbst */
.gpbox.haus .gpglr,.gpbox.haus .gpglow{display:none}
.gpbox.haus .gpl{padding:.35em .8em .45em;border-radius:1.1em;background:rgba(18,19,36,.74);box-shadow:inset 0 0 0 1px rgba(255,255,255,.18),0 8px 24px rgba(5,6,18,.35);color:#fff;text-shadow:none;font-size:clamp(9px,1.45cqw,17px)}
.gpbox.haus .gpn{color:rgba(255,255,255,.72)}.gpbox.haus .gpt,.gpbox.haus .gpdv{color:#fff}
.gpbox.haus .gpl .gpb{background:none;color:rgba(255,255,255,.72)}.gpbox.haus .gpl .gpwin{color:var(--hv-alert)}.gpbox.haus .gpl .gpli.on{color:var(--hv-warm);box-shadow:none}.gpbox.haus .gpl .gpmot{color:var(--hv-cool)}.gpbox.haus .gpl .gpheat{color:#ff8a3d}
.gpbox.haus .gpd{background:rgba(18,19,36,.8);color:rgba(255,255,255,.75);box-shadow:inset 0 0 0 1px rgba(255,255,255,.18)}.gpbox.haus .gpd.k-light.on{background:var(--hv-warm);color:#1C1608}
.gpbox.haus .gpzb{right:auto;left:0;bottom:0}.gpbox.haus .gpoff{top:0;right:0}
/* Seite: füllt den Bildschirm */
.dzh.gph{margin-bottom:0}.dzh.gph .gpalarm,.dzh.gph .gptime{position:relative;z-index:3;margin:0}
.dzh.gph .dzetagen{flex:none}.dzh.gph .gptbtn{position:relative;z-index:3;margin:0}
.dzh.gph .gpage{flex:1;min-height:0;container-type:size;align-items:center;gap:24px}
.dzh.gph .gpage .gpcol{flex:none;width:min(100cqw,calc(100cqh*var(--gpar)))}.dzh.gph .gpage .gpbox{width:100%}
.dzh.gph .gpage.alle .gpcol{width:min(calc((100cqw - (var(--n) - 1)*24px)/var(--n)),calc((100cqh - 40px)*var(--gpar)))}
.gph .gpfl{display:block;width:100%;height:32px;margin:0 0 8px;font-size:17px;font-weight:600;color:var(--hv-text);text-align:center}
.gph .gpage.alle .gpdv,.gph .gpage.alle .gppw,.gph .gpage.alle .gpoff{display:none}
/* Knöpfe unten rechts über der freien Ecke des Bildes */
.app:not(.narrow) .dzh.gph .gptbtn{position:absolute;right:36px;bottom:26px}.app:not(.narrow) .dzh.gph.viele{padding-bottom:100px}.app:not(.narrow) .dzh.gph.viele .gptbtn{bottom:104px}
.app.f-hoch .dzh.gph .gpage.alle{flex-wrap:wrap;align-content:center}.app.f-hoch .dzh.gph .gpage.alle .gpcol{width:min(76cqw,calc((100cqh/var(--n) - 64px)*var(--gpar)))}
.app.narrow .dzh.gph .gpage{flex:none;container-type:normal}.app.narrow .dzh.gph .gpage .gpcol{width:calc(100% + 20px);margin:0 -10px}
.app.f-breit .dzh.gph .gpage .gpcol{width:min(100%,calc(66vh*var(--gpar)));margin:0 auto}
.app.narrow .dzh.gph .gptbtn{justify-content:center}.narrow .gpbox.haus .gpl{font-size:10px}.narrow .gpbox.haus .gpl .gpdv,.narrow .gpbox.haus .gpl .gppw{display:none}
.app.narrow .dzh.gph .gpzb{bottom:-6px}
`);

/* ---------- Geometrie ---------- */
/** Fläche und Schwerpunkt eines Vielecks: [Fläche, x, y] */
function schwerpunkt(pts) {
  let f = 0, x = 0, y = 0;
  pts.forEach(([ax, ay], i) => { const [bx, by] = pts[(i + 1) % pts.length], k = ax * by - bx * ay; f += k; x += (ax + bx) * k; y += (ay + by) * k; });
  return Math.abs(f) < 1e-6 ? [0, pts[0][0], pts[0][1]] : [Math.abs(f) / 2, x / (3 * f), y / (3 * f)];
}
/** Schwerpunkt mehrerer Flächen zusammen */
function mitteVon(flaechen) {
  const s = flaechen.map(schwerpunkt), f = s.reduce((a, x) => a + x[0], 0);
  return f ? [1, 2].map((i) => s.reduce((a, x) => a + x[0] * x[i], 0) / f) : s[0].slice(1);
}
/** Mehrere Teilflächen eines Raums als ein Vieleck: an den nächstgelegenen Ecken durch einen Steg ohne Breite verbunden */
function verbinde(flaechen) {
  let out = flaechen[0];
  for (const f of flaechen.slice(1)) {
    let best = [Infinity, 0, 0];
    out.forEach((a, i) => f.forEach((b, k) => { const d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (d < best[0]) best = [d, i, k]; }));
    const [, i, k] = best;
    out = [...out.slice(0, i + 1), ...f.slice(k), ...f.slice(0, k + 1), ...out.slice(i)];
  }
  return out;
}
/** Größte Abweichung der Raummitten (Anteil an der Bildbreite), bis zu der Plan und Bild als dasselbe Haus gelten */
const MAX_ABW = 0.12;
/** Affine Abbildung Plan → Bild aus Punktpaaren [[x, y], [u, v]]: [a, b, c, d, e, f] mit u = a·x + c·y + e, v = b·x + d·y + f.
 *  null bei weniger als drei Räumen, Räumen in einer Reihe, gespiegeltem Ergebnis oder zu großer Abweichung. */
function abbildung(paare, breite) {
  const n = paare.length;
  if (n < 3) return null;
  const m = (i, k) => paare.reduce((s, q) => s + q[i][k], 0) / n, mx = m(0, 0), my = m(0, 1), mu = m(1, 0), mv = m(1, 1);
  let xx = 0, xy = 0, yy = 0, xu = 0, yu = 0, xv = 0, yv = 0;
  for (const [[x, y], [u, v]] of paare) {
    const X = x - mx, Y = y - my, U = u - mu, V = v - mv;
    xx += X * X; xy += X * Y; yy += Y * Y; xu += X * U; yu += Y * U; xv += X * V; yv += Y * V;
  }
  const D = xx * yy - xy * xy;
  if (D < 1e-3 * (xx + yy) ** 2) return null;
  const a = (xu * yy - yu * xy) / D, c = (yu * xx - xu * xy) / D, b = (xv * yy - yv * xy) / D, d = (yv * xx - xv * xy) / D;
  const A = [a, b, c, d, mu - a * mx - c * my, mv - b * mx - d * my];
  if (a * d - b * c <= 0) return null;
  return paare.every(([q, z]) => { const [u, v] = wende(A, q); return Math.hypot(u - z[0], v - z[1]) <= breite * MAX_ABW; }) ? A : null;
}
const wende = ([a, b, c, d, e, f], [x, y]) => [a * x + c * y + e, b * x + d * y + f];
/** Punkt ins Vieleck holen: liegt er außerhalb, auf die nächste Kante */
function hinein(pts, [x, y]) {
  if (inside(pts, x, y)) return [x, y];
  const s = pts.map((q, i) => segDist(x, y, q, pts[(i + 1) % pts.length])).reduce((b, z) => (z.d < b.d ? z : b));
  return [s.x, s.y];
}
/** Raum eines Plans an einer Stelle: der, in dem sie liegt, sonst der nächste */
function raumAn(rooms, x, y) {
  let best = null, bd = Infinity;
  for (const r of rooms) {
    if (inside(r.pts, x, y)) return r;
    for (let i = 0; i < r.pts.length; i++) { const { d } = segDist(x, y, r.pts[i], r.pts[(i + 1) % r.pts.length]); if (d < bd) { bd = d; best = r; } }
  }
  return best;
}

/* ---------- Pläne aus dem Paket ---------- */
/** Räume einer Etage des Pakets: je Bereich eine Fläche, `lab` = Platz fürs Schild */
function raeumeVon(L, m, e) {
  const map = new Map();
  for (const r of e.raeume) {
    const id = raumBereich(L, r.id);
    if (!m.areas.has(id) || !(r.flaechen || []).length) continue;
    if (!map.has(id)) map.set(id, { area: id, lab: [r.x, r.y], fl: [] });
    map.get(id).fl.push(...r.flaechen);
  }
  return [...map.values()].map((r) => ({ area: r.area, lab: r.lab, mitte: mitteVon(r.fl), pts: verbinde(r.fl) }));
}
/** Schild vom Platz rücken, wenn dort ein Gerät sitzt: die freieste Stelle rundherum im Raum */
function freiesSchild(r, items, w) {
  const eng = (x, y) => Math.min(...items.map((i) => Math.max(Math.abs(i.x - x) / (w * 0.065), Math.abs(i.y - y) / (w * 0.055))), 1);
  const [x, y] = r.lab;
  let best = [x, y], frei = eng(x, y);
  for (const [dx, dy] of [[0, -1], [0, 1], [-1, 0], [1, 0], [-1, -1], [1, -1], [-1, 1], [1, 1]]) for (const s of [0.04, 0.08]) {
    const q = [x + dx * s * w, y + dy * s * w];
    if (frei < 1 && inside(r.pts, ...q) && eng(...q) > frei) { best = q; frei = eng(...q); }
  }
  return best.map(r1);
}
/** Geräte, Türen, Treppen und Saugerkarte des gezeichneten Plans c in die Etage übertragen */
function uebertrage(c, rooms, e) {
  const ziel = new Map(rooms.map((r) => [r.area, r]));
  const A = abbildung(c.rooms.filter((r) => ziel.has(r.area)).map((r) => [schwerpunkt(r.pts).slice(1), ziel.get(r.area).mitte]), e.w);
  if (!A) return null;
  const items = (c.items || []).map((it) => {
    const r = raumAn(c.rooms, it.x, it.y), q = wende(A, [it.x, it.y]), z = r && ziel.get(r.area);
    const [x, y] = (z ? hinein(z.pts, q) : q).map(r1);
    return { ...it, x, y };
  });
  const doors = (c.doors || []).map((d) => { const [x, y] = wende(A, [d.x, d.y]).map(r1); return { ...d, x, y }; });
  const s = c.smap;
  let smap = null;
  if (s) { const [cx, cy] = wende(A, [s.cx, s.cy]); smap = { ...s, cx, cy, m: A.slice(0, 4) }; }
  return { items, doors, smap };
}

let _merk = {};
/** Etagen des Pakets als Pläne [{ f, c }]; f ist die Etage aus Home Assistant, in der die meisten Räume liegen. gez = gezeichnete Pläne */
function hausPlaene(m, L, gez) {
  const haus = paketHaus(L);
  if (!haus || !m) return [];
  if (_merk.haus === haus && _merk.m === m && _merk.hp === L.hauspaket && _merk.gp === L.grundriss) return _merk.list;
  const list = [], etagen = haus.etagen.map((e) => ({ e, rooms: raeumeVon(L, m, e) })).filter((x) => x.rooms.length);
  // Beste Paare zuerst: ein Bereich auf mehreren Etagen (Treppenhaus) nimmt sonst einer anderen Etage ihren Platz weg
  const paare = etagen.flatMap(({ e, rooms }) => m.floors.map((f) => ({ e, f, n: rooms.filter((r) => f.areas.some((a) => a.id === r.area)).length })))
    .filter((x) => x.n).sort((a, b) => b.n - a.n);
  const zu = new Map(), belegt = new Set();
  for (const { e, f } of paare) if (!zu.has(e) && !belegt.has(f)) { zu.set(e, f); belegt.add(f); }
  for (const { e, rooms } of etagen) {
    const hf = zu.get(e);
    const teile = gez.map((x) => uebertrage(x.c, rooms, e)).filter(Boolean), items = teile.flatMap((t) => t.items);
    rooms.forEach((r) => { r.lab = freiesSchild(r, items, e.w); });
    list.push({
      f: { ...(hf || { id: `paket_${e.id}` }), name: e.name, outdoor: false },
      c: { haus: e.id, boden: e.boden || "", img: "", w: e.w, h: e.h, view: [0, 0, e.w, e.h], rooms, items, doors: teile.flatMap((t) => t.doors), smap: (teile.find((t) => t.smap) || {}).smap || null },
    });
  }
  _merk = { haus, m, hp: L.hauspaket, gp: L.grundriss, list };
  return list;
}

/** Zeigt dieses Gerät die Etagen aus dem Paket? */
const hausAn = (p) => designOf(p) === "haus3d" && !!paketHaus(p._layout);
/** Beschreibung des Pakets lädt noch: Seite nur mit Überschrift, danach baut sie sich neu auf; sonst "" */
function hausWartet(p) {
  if (!wartet(p, designOf(p))) return "";
  grundStil();
  return leer(p, "Grundriss");
}

/** Seite: T = { reiter: [{ id, name, an }], alle: true|false|null (Knopf „Alle“), knoepfe, unter (Banner, Zeitreise), plaene (HTML), cls, n, ar } */
function hausSeite(p, T) {
  grundStil();
  useCss(STIL);
  const k = (attr, an, t) => `<button class="${an ? "an" : ""}" ${attr} aria-pressed="${an}">${t}</button>`;
  const tabs = T.reiter.length > 1 ? `<div class="dzetagen gptabs" role="group" aria-label="Etage">${T.reiter.map((x) => k(`data-act="gp-floor" data-floor="${esc(x.id)}"`, x.an, esc(x.name))).join("")}${T.alle === null ? "" : k('data-act="gp-alle"', T.alle, "Alle")}</div>` : "";
  const eng = p._isNarrow;
  return `<section class="dzh d3 gph${p._wallIsOn() ? "" : " viele"}"><header class="dzkopf">${menuKnopf()}<h1>Grundriss</h1><span class="sp"></span>${eng ? "" : warnHTML() + tabs}</header>${eng ? warnHTML() + tabs : ""}
    ${T.unter}<div class="gpage ${T.cls}" style="--n:${T.n};--gpar:${T.ar}"${T.alle ? "" : ' data-swipe="gp"'}>${T.plaene}</div>${T.knoepfe}</section>`;
}
/** Stile der Pläne aus dem Paket (auch in der Übersicht-Variante) */
const hausStil = () => useCss(STIL);

export { abbildung, hausAn, hausPlaene, hausSeite, hausStil, hausWartet, hinein, verbinde };
