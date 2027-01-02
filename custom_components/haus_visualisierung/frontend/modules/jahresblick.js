/* Haus Visualisierung – Jahresrückblick: das letzte abgeschlossene Jahr bildschirmfüllend in bis zu fünf Kapiteln (Das Jahr, Sonne, Strom,
 * Wärme, Laden), im Design „3D-Haus“ vor dem eigenen Haus in der passenden Jahreszeit. Geladen wird das Modul erst beim Öffnen (jahrOeffnen in
 * rueckblick.js: Knopf in der Karte „Rückblick“, im Januar auch unter „Hinweise“ auf der Übersicht).
 * Zahlen: Langzeitstatistik des Recorders (Tageswerte; für Strom Stundenwerte, damit Bezug und Einspeisung getrennt bleiben und der Preis der
 * Stunde gilt) und die Ladevorgänge von evcc (Befehl `wallbox_monate` mit `jahr`). Ist ein Leistungssensor jünger als das Jahr, füllen die
 * übrigen Sensoren (Verbrauch = PV + Netz − Akku) und die Zähler des Energie-Dashboards die Zeit davor. Ein Kapitel ohne Sensoren fehlt.
 * Lücken stehen dabei, mit dem Vorjahr verglichen wird nur, wenn beide Jahre fast vollständig sind. */

import { blattAuf, blattWeg } from "./blatt.js";
import { esc, icon, NF0, NF1, setHtml } from "./grundlagen.js";
import { ansicht } from "./buehne.js";
import { aussenWahl, designOf } from "./design.js";
import { bildZu, paketBild, paketLaden } from "./hauspaket.js";
import { energyPrefs, energyPrefsDa } from "./erkennung.js";
import { heatSideCfg } from "./heizung.js";
import { advent } from "./jahreszeit.js";
import { climRooms } from "./klima.js";
import { rbCfg } from "./rueckblick.js";
import { finite, tsMs } from "./verlauf.js";
import { DOMAIN } from "./version.js";
import { defCss, useCss } from "./stile.js";

const STIL = defCss("jahresblick", `
.jb{position:absolute;inset:0;z-index:36;overflow:hidden;container-type:size;color:#fff;background:linear-gradient(#333A66,#1B1F3A 48%,#12142A);font-variant-numeric:tabular-nums;
  --hv-text:#fff;--hv-dim:rgba(255,255,255,.82);--hv-faint:rgba(255,255,255,.7);--hv-line:rgba(255,255,255,.13);--hv-surface-2:rgba(255,255,255,.16);--hv-ok:#5EE3A1;--hv-warm:#FFD37A;--hv-cool:#8CC8FF;--hv-heat:#FF9D66}
.jbst{position:absolute;left:0;top:50%;transform:translateY(-50%);width:max(100cqw,calc(100cqh*var(--arn)));aspect-ratio:var(--arn)}
.jbst img{position:absolute;display:block;opacity:0;transition:opacity .5s}.jbst img.da{opacity:1}.jbst .voll{inset:0;width:100%;height:100%}.jbst .kette{mix-blend-mode:screen}
.jb::before{content:"";position:absolute;inset:0;z-index:1;pointer-events:none;background:linear-gradient(rgba(12,13,30,.5),transparent 20%,transparent 78%,rgba(12,13,30,.45)),linear-gradient(90deg,rgba(12,13,30,.1) 40%,rgba(12,13,30,.45))}
.jbg{background:rgba(20,21,38,.72);box-shadow:inset 0 0 0 1px var(--hv-line);border-radius:28px}
.app.blur .jbg{background:rgba(20,21,38,.6);-webkit-backdrop-filter:blur(28px) saturate(1.5);backdrop-filter:blur(28px) saturate(1.5)}
.jbkopf{position:absolute;z-index:3;left:36px;right:36px;top:28px;display:flex;align-items:center;gap:20px;text-shadow:0 1px 14px rgba(5,6,18,.55)}
.jbkopf h1{margin:0;font-size:46px;font-weight:500;letter-spacing:-2px;line-height:1}.jbkopf p{flex:1;min-width:0;margin:0;font-size:18px;line-height:1.35;font-weight:500}.jbkopf p small{display:block;font-size:14px;font-weight:400}
.jbkopf button{width:52px;height:52px;flex:none;border-radius:50%;display:grid;place-items:center}
.jbnav{position:absolute;z-index:3;left:36px;bottom:22px;display:flex;gap:4px;padding:6px;border-radius:99px}
.jbnav button{display:flex;align-items:center;gap:9px;height:48px;padding:0 17px;border-radius:99px;font-size:16px;font-weight:500}.jbnav button[aria-current]{background:#fff;color:#14162a}.jbnav ha-icon{--mdc-icon-size:21px}
.jb button:focus-visible{outline:2px solid #fff;outline-offset:2px}
.jbin{position:absolute;z-index:2;right:36px;top:100px;bottom:22px;width:min(500px,calc(100% - 72px));display:flex;flex-direction:column;gap:14px;overflow:hidden auto;scrollbar-width:none;border-radius:28px}.jbin::before{content:"";margin-top:auto}
.jbin.titel{left:36px;width:auto;bottom:94px;top:auto;display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr))}.jbin.titel::before{display:none}
.jbk{flex:none;padding:20px 22px;min-width:0}.jbk h2{margin:0;font-size:17px;font-weight:600;display:flex;align-items:center;gap:10px}.jbk h2 small{margin-left:auto;font-size:14px;font-weight:400;color:var(--hv-dim);display:flex;align-items:center;gap:7px;text-align:right}
.jbk h2 small i{width:74px;height:8px;border-radius:8px;background:linear-gradient(90deg,rgba(255,211,122,.1),#FFD37A)}
.jbgr{font-size:64px;font-weight:500;letter-spacing:-3px;line-height:1}.jbgr i{font-style:normal;font-size:24px;letter-spacing:-.5px;margin-left:8px}.jbk p{margin:7px 0 0;font-size:15px;line-height:1.35;color:var(--hv-dim)}.jbk p b{color:#fff;font-weight:600}
.titel .jbgr{font-size:32px;letter-spacing:-1.3px;margin-top:12px;white-space:nowrap}.titel .jbk p{margin-top:3px}
.jbw{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}.jbw small{display:block;font-size:14px;color:var(--hv-dim)}.jbw b{display:block;font-size:22px;font-weight:500;letter-spacing:-.7px;margin-top:3px;white-space:nowrap}.jbw em{display:block;font-style:normal;font-size:14px;color:var(--hv-faint);margin-top:2px}
.jbk svg{display:block;width:100%;margin-top:14px;overflow:visible;touch-action:pan-y}.jbk svg text{fill:rgba(255,255,255,.76);font-size:12.5px}
.jbb{margin-top:14px;font-size:16px}.jbb span{display:flex;justify-content:space-between;gap:10px}.jbb b{font-weight:600;white-space:nowrap}.jbb u{display:block;height:12px;border-radius:9px;background:var(--hv-surface-2);margin-top:7px;overflow:hidden}.jbb i{display:block;height:100%;border-radius:9px;background:var(--f)}
.jbz{display:flex;align-items:center;gap:14px;padding:11px 0;border-top:1px solid var(--hv-line);font-size:16px}.jbz:first-of-type{border:0}.jbz:last-child{padding-bottom:0}.jbz>i{width:42px;height:42px;border-radius:50%;display:grid;place-items:center;background:var(--hv-surface-2);flex:none;color:var(--f,#fff)}
.jbz span{min-width:0}.jbz small{display:block;color:var(--hv-dim);font-size:14px;margin-top:1px}.jbz>b{margin-left:auto;font-size:20px;font-weight:500;letter-spacing:-.5px;white-space:nowrap}
.jbring{display:flex;align-items:center;gap:24px}.jbk.jbring svg{width:132px;flex:none;margin:0}.jbk.jbring svg text{font-size:30px;font-weight:500;letter-spacing:-1px;fill:#fff}.jbring .jbgr{font-size:52px}
.jbwart{display:flex;align-items:center;gap:10px;font-size:16px}
@container (max-width:980px){.jbnav button:not([aria-current]) span{display:none}}
/* Hochkant und Handy: Bild oben, Karten unten darüber */
@container (max-aspect-ratio:1/1){.jbst{top:0;transform:none;width:max(100cqw,calc(62cqh*var(--arn)));-webkit-mask:linear-gradient(#000 70%,transparent);mask:linear-gradient(#000 70%,transparent)}
.jb::after{content:"";position:absolute;inset:0;z-index:1;pointer-events:none;background:linear-gradient(transparent 35%,#1B1E38 70%)}
.jbin:not(.titel){left:24px;right:24px;width:auto;top:38cqh;bottom:94px}}
.narrow .jbkopf{left:18px;right:14px;top:calc(14px + env(safe-area-inset-top));gap:12px}.narrow .jbkopf h1{font-size:34px}.narrow .jbkopf p{font-size:14px}.narrow .jbkopf p small{font-size:12.5px}.narrow .jbkopf button{width:44px;height:44px}
.narrow .jbin,.narrow .jbin:not(.titel){left:12px;right:12px;width:auto;top:calc(110px + env(safe-area-inset-top));bottom:calc(88px + env(safe-area-inset-bottom));gap:10px;border-radius:22px}.narrow .jbin.titel{top:auto;grid-template-columns:1fr 1fr}
.narrow .jbg{border-radius:22px}.narrow .jbk{padding:16px}.narrow .jbnav{left:12px;right:12px;bottom:calc(16px + env(safe-area-inset-bottom));justify-content:space-between;border-radius:99px}.narrow .jbnav button{padding:0 15px;height:46px}
.narrow .jbgr{font-size:50px}.narrow .jbgr i{font-size:18px}.narrow .titel .jbgr{font-size:24px;letter-spacing:-1px;margin-top:8px}.narrow .jbk h2{font-size:15px}.narrow .jbk h2 small{font-size:12.5px}.narrow .jbk p{font-size:13.5px}
.narrow .jbw{gap:8px}.narrow .jbw b{font-size:18px}.narrow .jbw small,.narrow .jbw em{font-size:12.5px}.narrow .jbring{gap:16px}.narrow .jbk.jbring svg{width:104px}.narrow .jbring .jbgr{font-size:38px}
@media (prefers-reduced-motion:reduce){.jbst img{transition:none}}
`);

const MON = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"];
const HEIZ = 15;        // Heiztag: Tagesmittel außen darunter (wie im Rückblick, 20/15)
const FREI_WH = 500;    // „fast ohne Netzstrom“: höchstens so viel Bezug am Tag
const VOLL = 0.95;      // ab diesem Anteil aufgezeichneter Tage gilt ein Jahr als vollständig
const grad = (v) => `${NF1.format(v).replace("-", "−")}°`;
const kwh = (wh) => (wh >= 100000 ? NF0 : NF1).format(wh / 1000);
const tagTxt = (t) => { const d = new Date(t); return `${d.getDate()}. ${MON[d.getMonth()]}`; };
const tage = (n) => `${NF0.format(n)} ${n === 1 ? "Tag" : "Tage"}`;
const best = (l, f) => l.reduce((b, x) => (!b || f(x) > f(b) ? x : b), null);
const summe = (l, f) => l.reduce((s, x) => s + f(x), 0);
const mittel = (l, f) => summe(l, f) / l.length;
const tagDes = (t) => { const d = new Date(t); d.setHours(0, 0, 0, 0); return d.getTime(); };

const plus = (v) => Math.max(0, v);

/* ---------- Statistik ---------- */
/** Zeilen je Sensor ab 1. Januar bis Jahresende: Map Zeit → { mean, min, max, std (Stunden) }; mit „change“ (Zähler) → { wh } */
async function statistik(h, ids, jahr, period, types = ["mean"]) {
  const a = new Date(jahr, 0, 1).getTime(), e = new Date(jahr + 1, 0, 1).getTime(), liste = [...new Set(ids.filter(Boolean))], out = {};
  if (!liste.length) return out;
  const r = await h.callWS({ type: "recorder/statistics_during_period", start_time: new Date(a).toISOString(), end_time: new Date(e).toISOString(),
    statistic_ids: liste, period, types, units: types[0] === "change" ? { energy: "Wh" } : { power: "W", temperature: "°C" } });
  for (const id of liste) {
    const m = out[id] = new Map();
    for (const x of (r && r[id]) || []) { const t = tsMs(x.start); if (finite(x.change) && t >= a && t < e) m.set(t, { wh: plus(x.change) }); else if (finite(x.mean) && t >= a && t < e) m.set(t, { mean: x.mean, min: x.min, max: x.max, std: x.end ? (tsMs(x.end) - t) / 3600000 : period === "day" ? 24 : 1 }); }
  }
  return out;
}
/** Summe mehrerer Sensoren je Zeitpunkt; f formt den Mittelwert um. Eine Anlage, die erst später dazukam, zählt ab dann. */
function zusammen(S, quellen) {
  const out = new Map();
  for (const { e, f } of quellen) for (const [t, x] of S[e] || []) { const v = out.get(t) || { w: 0, std: x.std }; v.w += f(x.mean); out.set(t, v); }
  return out;
}
/** Energie je Tag aus Tagesmitteln: [{ t, wh }]. Der erste Tag eines neuen Sensors fällt weg: Sein Mittel gilt nur für die Stunden ab der Einrichtung. */
function jeTag(m, jahr) {
  const l = [...m].map(([t, x]) => ({ t, wh: x.w * x.std })).sort((x, y) => x.t - y.t);
  return l.length && l[0].t > new Date(jahr, 0, 1).getTime() ? l.slice(1) : l;
}
/** Zähler des Energie-Dashboards: { pv, bezug, einsp, raus (aus dem Akku), rein }, auch fremde Statistiken wie „tibber:…“ */
async function zaehler(h) {
  const P = energyPrefsDa() ? energyPrefs(h) : await new Promise((ok) => { energyPrefs(h, () => ok(energyPrefs(h))); });
  const Z = { pv: [], bezug: [], einsp: [], raus: [], rein: [] }, add = (k, e) => { if (typeof e === "string" && e) Z[k].push(e); };
  for (const s of (P && P.energy_sources) || []) {
    if (s.type === "solar") add("pv", s.stat_energy_from);
    if (s.type === "battery") { add("raus", s.stat_energy_from); add("rein", s.stat_energy_to); }
    if (s.type === "grid") { add("bezug", s.stat_energy_from); add("einsp", s.stat_energy_to); (s.flow_from || []).forEach((f) => add("bezug", f.stat_energy_from)); (s.flow_to || []).forEach((f) => add("einsp", f.stat_energy_to)); }
  }
  return Z;
}
/** Summe der Zähler zu einem Zeitpunkt in Wh; null, wenn keiner einen Wert hat. Ohne Zähler: leer */
function zWert(S, l, t, leer = null) {
  if (!l.length) return leer;
  const v = l.map((e) => (S[e] || new Map()).get(t)).filter(Boolean);
  return v.length ? summe(v, (x) => x.wh) : null;
}
const tageIm = (jahr) => Math.round((new Date(jahr + 1, 0, 1) - new Date(jahr, 0, 1)) / 86400000);
const voll = (l, jahr) => l.length >= VOLL * tageIm(jahr);
/** Hinweis bei Lücken: „aufgezeichnet ab 12. März“ oder „an 320 von 365 Tagen aufgezeichnet“; "" = (fast) vollständig */
function luecke(l, jahr) {
  if (!l.length || voll(l, jahr)) return "";
  const n = tageIm(jahr), ab = Math.round((l[0].t - new Date(jahr, 0, 1)) / 86400000);
  return l.length >= VOLL * (n - ab) ? `aufgezeichnet ab ${tagTxt(l[0].t)}` : `an ${NF0.format(l.length)} von ${n} Tagen aufgezeichnet`;
}
/** „4 % mehr als 2025“; "" wenn eines der Jahre Lücken hat */
function gegen(v, alt, L, Lalt, jahr) {
  if (!voll(L, jahr) || !voll(Lalt, jahr - 1) || !(alt > 0)) return "";
  const p = Math.round((v / alt - 1) * 100);
  return p ? `${Math.abs(p)} % ${p > 0 ? "mehr" : "weniger"} als ${jahr - 1}` : `so viel wie ${jahr - 1}`;
}

/* ---------- Werte je Kapitel ---------- */
const pvQuellen = (c) => (c.pvs && c.pvs.length ? c.pvs : c.pv ? [{ e: c.pv }] : []).map((x) => ({ e: x.e, f: plus }));
const akkuQuellen = (c) => (c.bats && c.bats.length ? c.bats : c.bat ? [{ e: c.bat, inv: c.batInv }] : []).filter((x) => x.e).map((x) => ({ e: x.e, f: (v) => (x.inv ? -v : v) }));
const netzQuelle = (c) => [{ e: c.grid, f: (v) => (c.gridInv ? -v : v) }];
const ids = (...q) => q.flat().map((x) => x.e);

/** PV je Tag aus der Leistung; fehlende Tage aus den Zählern des Energie-Dashboards */
async function pvTage(p, S, q, jahr) {
  const T = jeTag(zusammen(S, q), jahr);
  if (voll(T, jahr)) return T;
  const Z = (await zaehler(p._hass)).pv, da = new Set(T.map((x) => x.t));
  const M = await statistik(p._hass, Z, jahr, "day", ["change"]), neu = new Set(Z.flatMap((e) => [...(M[e] || new Map()).keys()]));
  return [...T, ...[...neu].filter((t) => !da.has(t)).map((t) => ({ t, wh: zWert(M, Z, t) }))].sort((x, y) => x.t - y.t);
}
async function wSonne(p, cfg, jahr) {
  const q = pvQuellen(cfg.c), heiz = (heatSideCfg(p._hass, p._layout, p._model.tech) || {}).power || "";
  const [S, A] = await Promise.all([statistik(p._hass, [...ids(q), cfg.c.house, heiz], jahr, "day"), statistik(p._hass, ids(q), jahr - 1, "day")]);
  const [T, alt] = await Promise.all([pvTage(p, S, q, jahr), pvTage(p, A, q, jahr - 1)]), ges = summe(T, (x) => x.wh);
  if (!(ges > 0)) return null;
  const M = MON.map((name, m) => ({ name, wh: summe(T.filter((x) => new Date(x.t).getMonth() === m), (x) => x.wh) }));
  const haus = cfg.c.house ? jeTag(zusammen(S, [{ e: cfg.c.house, f: plus }]), jahr) : [], waerme = heiz ? jeTag(zusammen(S, [{ e: heiz, f: plus }]), jahr) : [];
  const verbrauch = summe(haus, (x) => x.wh);
  return { T, ges, tag: best(T, (x) => x.wh), monat: best(M, (x) => x.wh), waerme: summe(waerme, (x) => x.wh), haus,
    anteil: verbrauch > 0 && voll(haus, jahr) && voll(T, jahr) ? ges / verbrauch : null, gegen: gegen(ges, summe(alt, (x) => x.wh), T, alt, jahr), luecke: luecke(T, jahr) };
}

/** Bezug, Einspeisung und Verbrauch je Stunde. Netz: Leistung, sonst Zähler. Verbrauch: eigener Sensor, sonst PV + Netz − Akku aus den
 *  Leistungen, sonst aus den Zählern. Eine Stunde, in der eins davon fehlt, zählt nicht. */
async function stromJahr(p, cfg, jahr, mitPreis) {
  const c = cfg.c, h = p._hass, pv = pvQuellen(c), bat = akkuQuellen(c), stunden = tageIm(jahr) * 24;
  const S = await statistik(h, [c.grid, c.house, mitPreis ? cfg.price : ""], jahr, "hour");
  const netz = zusammen(S, netzQuelle(c)), haus = c.house ? zusammen(S, [{ e: c.house, f: plus }]) : new Map();
  let P = new Map(), B = P, Z = null, M = {};
  // Die übrigen Sensoren und die Zähler nur laden, wenn Stunden fehlen
  if ([...netz.keys()].filter((t) => haus.has(t)).length < VOLL * stunden) {
    Z = await zaehler(h);
    const [L, K] = await Promise.all([statistik(h, ids(pv, bat), jahr, "hour"), statistik(h, Object.values(Z).flat(), jahr, "hour", ["change"])]);
    P = zusammen(L, pv); B = zusammen(L, bat); M = K;
  }
  const preise = (cfg.price && S[cfg.price]) || new Map(), tag = new Map(), R = { imp: 0, exp: 0, use: 0, ohne: 0, kosten: 0, n: 0, festN: 0 };
  const zeiten = new Set([...netz.keys(), ...Object.values(M).flatMap((m) => [...m.keys()])]);
  for (const t of [...zeiten].sort((x, y) => x - y)) {
    const n = netz.get(t), zi = Z && !n ? zWert(M, Z.bezug, t) : null, ze = Z && !n ? zWert(M, Z.einsp, t) : null;
    if (!n && (zi === null || ze === null)) continue;
    const imp = n ? plus(n.w) : zi, exp = n ? plus(-n.w) : ze;
    let u = haus.has(t) ? haus.get(t).w : null;
    if (u === null && P.has(t) && (!bat.length || B.has(t))) u = plus(P.get(t).w + imp - exp - (bat.length ? B.get(t).w : 0));
    if (u === null && Z) {
      const s = zWert(M, Z.pv, t), raus = zWert(M, Z.raus, t, 0), rein = zWert(M, Z.rein, t, 0);
      // ein Akku ohne Zähler im Energie-Dashboard fehlte in der Rechnung
      if (s !== null && raus !== null && rein !== null && (!bat.length || Z.raus.length)) u = plus(s + imp - exp + raus - rein);
    }
    if (u === null) continue;
    const x = preise.get(t), mit = !!x && cfg.pf !== null, preis = mit ? x.mean * cfg.pf + cfg.add : cfg.fixed;
    R.imp += imp; R.exp += exp; R.use += u; R.ohne += (u / 1000) * preis; R.kosten += (imp / 1000) * preis; R.n++; if (!mit) R.festN++;
    const d = tagDes(t), z = tag.get(d) || { t: d, imp: 0, n: 0 };
    z.imp += imp; z.n++; tag.set(d, z);
  }
  R.T = [...tag.values()].filter((z) => z.n >= 20);
  R.autark = R.use > 0 ? Math.max(0, Math.min(1, 1 - R.imp / R.use)) : null;
  return R;
}
async function wStrom(p, cfg, jahr) {
  const [R, A] = await Promise.all([stromJahr(p, cfg, jahr, true), stromJahr(p, cfg, jahr - 1, false)]);
  if (!(R.use > 0)) return null;
  const verguetung = (R.exp / 1000) * cfg.feedIn, frei = MON.map(() => 0);
  for (const z of R.T) if (z.imp < FREI_WH) frei[new Date(z.t).getMonth()]++;
  return { ...R, verguetung, mit: R.kosten - verguetung, gespart: R.ohne - R.kosten + verguetung, frei, freiGes: summe(frei, (x) => x),
    alt: voll(R.T, jahr) && voll(A.T, jahr - 1) ? A.autark : null, luecke: luecke(R.T, jahr), festPreis: cfg.fixed, fest: R.festN === R.n ? "ganz" : R.festN > (1 - VOLL) * R.n ? "teils" : "" };
}

/** Außentemperatur je Tag: [{ t, mean, min, max }]; alte Statistik ohne Tiefst- und Höchstwert nimmt das Mittel */
const aussenTage = (m) => [...(m || [])].map(([t, x]) => ({ t, mean: x.mean, min: finite(x.min) ? x.min : x.mean, max: finite(x.max) ? x.max : x.mean })).sort((x, y) => x.t - y.t);
const heizgrad = (T) => summe(T.filter((x) => x.mean < HEIZ), (x) => 20 - x.mean);
async function wWaerme(p, cfg, jahr) {
  const R = climRooms(p._model), typ = ["mean", "min", "max"];
  const [S, I, A] = await Promise.all([statistik(p._hass, [cfg.out], jahr, "day", typ), statistik(p._hass, R.map((a) => a.tempId), jahr, "day"), statistik(p._hass, [cfg.out], jahr - 1, "day", typ)]);
  const T = aussenTage(S[cfg.out]), alt = aussenTage(A[cfg.out]), ganz = voll(T, jahr) && voll(alt, jahr - 1);
  // Räume nur vergleichen, wenn sie gleich lange aufgezeichnet sind: sonst gewinnt der Raum, dem der Winter fehlt
  const n = Math.max(0, ...R.map((a) => (I[a.tempId] || new Map()).size));
  const raeume = R.map((a) => ({ name: a.name, icon: a.icon, l: [...(I[a.tempId] || new Map()).values()] })).filter((r) => r.l.length && r.l.length >= 0.9 * n)
    .map((r) => ({ name: r.name, icon: r.icon, v: mittel(r.l, (x) => x.mean) })).sort((x, y) => y.v - x.v);
  if (!T.length && !raeume.length) return null;
  const hgt = heizgrad(T), vor = heizgrad(alt), frost = T.filter((x) => x.min < 0);
  return { T, raeume, innen: raeume.length ? mittel(raeume, (r) => r.v) : null, kalt: best(T, (x) => -x.min), warm: best(T, (x) => x.max), frost: frost.length, sommer: T.filter((x) => x.max >= 25).length,
    frostAlt: ganz ? alt.filter((x) => x.min < 0).length : null, heiztage: T.filter((x) => x.mean < HEIZ).length, hgt, hgtAlt: ganz && vor > 0 ? Math.round((hgt / vor - 1) * 100) : null,
    erster: frost.find((x) => new Date(x.t).getMonth() >= 8) || null, luecke: luecke(T, jahr) };
}
async function wLaden(p, jahr) {
  const r = await p._hass.callWS({ type: `${DOMAIN}/wallbox_monate`, jahr });
  return r && r.jahr ? { ...r.jahr, cur: r.cur || "€" } : null;
}
/** Titel: ein Tag je Jahreszeit, aus Sonne und Wärme */
async function wTitel(J) {
  const [s, w] = await Promise.all([J.hole("sonne"), J.hole("waerme")]), adv = advent(J.jahr);
  const imAdvent = s ? s.haus.filter((x) => { const d = new Date(x.t); return `${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}` >= adv; }) : [], viel = best(imAdvent, (x) => x.wh);
  const K = [];
  if (w && w.kalt) K.push(["Winter", "snowflake", grad(w.kalt.min), "kälteste Nacht", tagTxt(w.kalt.t)]);
  if (s) K.push([new Date(s.tag.t).getMonth() < 5 ? "Frühling" : "Sommer", "white-balance-sunny", `${kwh(s.tag.wh)} kWh`, "bester Sonnentag", tagTxt(s.tag.t)]);
  if (w && w.erster) K.push(["Herbst", "leaf", tagTxt(w.erster.t), "erster Frost", `bei ${grad(w.erster.min)}`]);
  if (viel && viel.wh > 0) K.push(["Advent", "pine-tree", `${kwh(viel.wh)} kWh`, "höchster Verbrauch", tagTxt(viel.t)]);
  return K.length ? { K } : null;
}

/* ---------- Darstellung ---------- */
const karte = (html, cls = "") => `<section class="jbg jbk${cls ? ` ${cls}` : ""}">${html}</section>`;
const werte = (l) => (l.some(Boolean) ? karte(l.filter(Boolean).map(([a, b, c]) => `<div><small>${a}</small><b>${b}</b><em>${c}</em></div>`).join(""), "jbw") : "");
const zeile = (ic, f, t, sub, v) => `<div class="jbz"><i${f ? ` style="--f:${f}"` : ""}>${icon(ic)}</i><span>${esc(t)}<small>${esc(sub)}</small></span><b>${v}</b></div>`;
const kurz = (m) => MON[m].slice(0, 3);
const euro = (v, cur = "€") => `${NF0.format(Math.round(v)).replace("-", "−")} ${cur}`;

/** Ein Feld je Tag: Monate untereinander, Tage nebeneinander */
function felder(T, top) {
  const B = 456, l = 34, c = (B - l) / 31, r = 13.4, z = r + 2.6, H = 12 * z;
  const f = T.map((x) => { const d = new Date(x.t), px = l + (d.getDate() - 1) * c, py = d.getMonth() * z, da = x === top;
    return `<rect x="${px.toFixed(1)}" y="${py.toFixed(1)}" width="${(c - 2).toFixed(1)}" height="${r}" rx="3.5" fill="#FFD37A" fill-opacity="${(0.07 + 0.93 * (plus(x.wh) / top.wh) ** 1.15).toFixed(2)}"/>${
      da ? `<rect x="${(px - 1.5).toFixed(1)}" y="${(py - 1.5).toFixed(1)}" width="${(c + 1).toFixed(1)}" height="${r + 3}" rx="4.5" fill="none" stroke="#fff" stroke-width="2"/>` : ""}`; }).join("");
  const m = MON.map((_, i) => `<text x="0" y="${(i * z + r / 2 + 4).toFixed(1)}">${kurz(i)}</text>`).join("");
  const t = [1, 10, 20, 31].map((d) => `<text x="${(l + (d - 1) * c + c / 2 - 1).toFixed(1)}" y="${H + 13}" text-anchor="middle">${d}.</text>`).join("");
  return `<svg viewBox="0 0 ${B} ${H + 16}" data-jbz="felder" role="img" aria-label="Solarstrom je Tag">${f}${m}${t}</svg>`;
}
function saeulen(w) {
  const c = 456 / 12, H = 96;
  return `<svg viewBox="0 0 456 ${H + 36}" role="img" aria-label="Tage fast ohne Netzstrom je Monat">${w.map((v, m) => {
    const h = (v / 31) * H, x = (m * c + (c - 20) / 2).toFixed(1), mx = (m * c + c / 2).toFixed(1);
    return `<rect x="${x}" y="18" width="20" height="${H}" rx="6" fill="#fff" fill-opacity=".08"/>${v ? `<rect x="${x}" y="${(18 + H - h).toFixed(1)}" width="20" height="${h.toFixed(1)}" rx="${Math.min(6, h / 2).toFixed(1)}" fill="#5EE3A1"/>` : ""}
      <text x="${mx}" y="11" text-anchor="middle" style="fill:#fff">${v}</text><text x="${mx}" y="${H + 32}" text-anchor="middle">${kurz(m)}</text>`; }).join("")}</svg>`;
}
function temperaturen(W, jahr) {
  const B = 456, l = 34, H = 190, lo = Math.min(-10, Math.floor(W.kalt.min / 10) * 10) - 2, hi = Math.max(30, W.warm.max) + 2, y = (v) => (((hi - v) / (hi - lo)) * H).toFixed(1);
  const a = new Date(jahr, 0, 1).getTime(), c = (B - l) / tageIm(jahr), x = (t) => (l + (Math.round((t - a) / 86400000) + 0.5) * c).toFixed(2);
  const linien = []; for (let v = Math.ceil(lo / 10) * 10; v <= hi; v += 10) linien.push(`<line x1="${l}" x2="${B}" y1="${y(v)}" y2="${y(v)}" stroke="#fff" stroke-opacity="${v ? 0.12 : 0.38}"/><text x="0" y="${Number(y(v)) + 4}">${String(v).replace("-", "−")}°</text>`);
  // userSpaceOnUse: dieselbe Temperatur hat überall dieselbe Farbe
  return `<svg viewBox="0 0 ${B} ${H + 18}" data-jbz="temp" role="img" aria-label="Tiefst- und Höchstwert der Außentemperatur je Tag"><defs><linearGradient id="jbt" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="${y(32)}" y2="${y(-8)}"><stop offset="0" stop-color="#FF9D66"/><stop offset=".35" stop-color="#FFD37A"/><stop offset=".75" stop-color="#8CC8FF"/></linearGradient></defs>${linien.join("")}
    <path fill="none" stroke="url(#jbt)" stroke-width="${(c * 0.98).toFixed(2)}" d="${W.T.map((t) => `M${x(t.t)} ${y(t.max)}V${Math.max(Number(y(t.min)), Number(y(t.max)) + 0.8).toFixed(1)}`).join("")}"/>
    ${[[W.kalt, W.kalt.min], [W.warm, W.warm.max]].map(([t, v]) => `<circle cx="${x(t.t)}" cy="${y(v)}" r="4.5" fill="#fff" stroke="#14162a" stroke-width="2"/>`).join("")}
    ${MON.map((m, i) => `<text x="${(l + ((i + 0.5) * (B - l)) / 12).toFixed(1)}" y="${H + 15}" text-anchor="middle">${m[0]}</text>`).join("")}</svg>`;
}

const SEITEN = {
  titel: (w) => w.K.map(([n, ic, v, a, b]) => karte(`<h2>${icon(`mdi:${ic}`)}${n}</h2><div class="jbgr">${v}</div><p>${a}<br>${b}</p>`)).join(""),
  sonne: (w) => {
    const sub = [w.gegen, w.anteil === null ? "" : `${w.gegen ? "das entspricht" : "Das entspricht"} <b>${NF0.format(Math.round(w.anteil * 100))} %</b> eures Verbrauchs`].filter(Boolean).join(", ");
    return karte(`<div class="jbgr">${kwh(w.ges)}<i>kWh Strom vom Dach</i></div>${sub ? `<p>${sub}</p>` : ""}`)
      + karte(`<h2>Jeder Tag des Jahres<small class="jblese">0<i></i>${NF0.format(w.tag.wh / 1000)} kWh</small></h2>${felder(w.T, w.tag)}`)
      + werte([["Bester Tag", `${kwh(w.tag.wh)} kWh`, tagTxt(w.tag.t)], ["Bester Monat", `${kwh(w.monat.wh)} kWh`, w.monat.name], w.waerme > 0 && ["Solarwärme", `${kwh(w.waerme)} kWh`, "in den Speicher"]]);
  },
  strom: (w) => {
    const mx = Math.max(w.ohne, w.mit, 0.01), b = (t, v, f) => `<div class="jbb" style="--f:${f}"><span>${t}<b>${euro(v)}</b></span><u><i style="width:${Math.max(0, (v / mx) * 100).toFixed(1)}%"></i></u></div>`;
    return (w.gespart > 0 ? karte(`<div class="jbgr">${NF0.format(Math.round(w.gespart))}<i>€ gespart</i></div>${b("Strom ohne Solaranlage", w.ohne, "rgba(255,255,255,.55)")}${b(w.verguetung > 0 ? "Strom mit Solaranlage, Einspeisung abgezogen" : "Strom mit Solaranlage", w.mit, "var(--hv-ok)")}${w.fest ? `<p>${w.fest === "ganz" ? "Gerechnet" : `${NF0.format(Math.round((w.festN / w.n) * 100))} % der Stunden ohne aufgezeichneten Strompreis, dort gerechnet`} mit dem festen Strompreis aus den Einstellungen (${NF1.format(w.festPreis * 100)} ct).</p>` : ""}`) : "")
      + karte(`<h2>${tage(w.freiGes)} fast ohne Netzstrom<small>unter 0,5 kWh</small></h2>${saeulen(w.frei)}`)
      + werte([["Selbst versorgt", `${NF0.format(Math.round(w.autark * 100))} %`, w.alt === null ? "vom Verbrauch" : `${w.vor}: ${NF0.format(Math.round(w.alt * 100))} %`],
        ["Aus dem Netz", `${kwh(w.imp)} kWh`, euro(w.kosten)], ["Eingespeist", `${kwh(w.exp)} kWh`, euro(w.verguetung)]]);
  },
  waerme: (w, jahr) => {
    const hg = w.hgtAlt === null ? "" : w.hgtAlt ? `, ${Math.abs(w.hgtAlt)} % ${w.hgtAlt < 0 ? "milder" : "kälter"} als ${jahr - 1}` : `, wie ${jahr - 1}`;
    const r = w.raeume, a = r[0], z = r.at(-1);
    return (w.T.length ? karte(`<h2>Draußen<small class="jblese">Tiefst- und Höchstwert je Tag</small></h2>${temperaturen(w, jahr)}`)
      + werte([["Kälteste Nacht", grad(w.kalt.min), tagTxt(w.kalt.t)], ["Frosttage", NF0.format(w.frost), w.frostAlt === null ? "unter 0°" : `${jahr - 1}: ${w.frostAlt}`], ["Sommertage", NF0.format(w.sommer), "ab 25°"]]) : "")
      + karte(`<h2>Drinnen${w.innen === null ? "" : `<small>Jahresmittel ${grad(w.innen)}</small>`}</h2><div>${a ? zeile(a.icon || "mdi:thermometer", "var(--hv-heat)", a.name, r.length > 1 ? "wärmster Raum" : "im Mittel", grad(a.v)) : ""}${
        r.length > 1 ? zeile(z.icon || "mdi:thermometer", "var(--hv-cool)", z.name, "kühlster Raum", grad(z.v)) : ""}${w.T.length ? zeile("mdi:radiator", "", "Heiztage", `${NF0.format(w.hgt)} Heizgradtage${hg}`, tage(w.heiztage)) : ""}</div>`);
  },
  laden: (w) => {
    const ring = w.sun === null ? "" : `<svg viewBox="0 0 132 132" role="img" aria-label="Sonnenanteil ${w.sun} %"><circle cx="66" cy="66" r="56" fill="none" stroke="#fff" stroke-opacity=".16" stroke-width="13"/>${
      w.sun > 0 ? `<circle cx="66" cy="66" r="56" fill="none" stroke="#FFD37A" stroke-width="13" stroke-linecap="round" pathLength="100" stroke-dasharray="${w.sun} 100" transform="rotate(-90 66 66)"/>` : ""}<text x="66" y="76" text-anchor="middle">${w.sun} %</text></svg>`;
    const mitName = w.autos.some((x) => x.name);
    return karte(`${ring}<div><div class="jbgr">${NF0.format(w.kwh)}<i>kWh geladen</i></div>${w.sun === null ? "" : `<p>davon <b>${NF0.format((w.kwh * w.sun) / 100)} kWh</b> mit Sonnenstrom</p>`}</div>`, "jbring")
      + werte([["Ladungen", NF0.format(w.n), `im Schnitt ${NF0.format(w.kwh / w.n)} kWh`], w.cost !== null && ["Kosten", euro(w.cost, esc(w.cur)), `${NF1.format(w.ct)} ct je kWh`], w.best && ["Sonnigster Monat", `${w.best.sun} %`, MON[w.best.m - 1]]])
      + (mitName ? karte(`<h2>Nach Auto</h2><div>${w.autos.map((x) => zeile("mdi:car-electric", "var(--hv-warm)", x.name || "Ohne Zuordnung", `${NF0.format(x.n)} ${x.n === 1 ? "Ladung" : "Ladungen"}${x.sun === null ? "" : `, ${x.sun} % Sonne`}`, `${NF0.format(x.kwh)} kWh`)).join("")}</div>`) : "");
  },
};
/** Kapitel: Name, Symbol, Überschrift, Unterzeile, Ansichten im Hauspaket */
const KAPITEL = {
  titel: ["Das Jahr", "mdi:calendar-star", "", "Das Jahr in eurem Haus", ["wand"]],
  sonne: ["Sonne", "mdi:white-balance-sunny", "Sonne", "vom Dach geholt", ["energie", "wand"]],
  strom: ["Strom", "mdi:lightning-bolt", "Strom", "selbst versorgt", ["energie", "wand"]],
  waerme: ["Wärme", "mdi:thermometer", "Wärme", "draußen und drinnen", ["energie", "wand"]],
  laden: ["Laden", "mdi:car-electric", "Laden", "an der Wallbox", ["energie", "wand"]],
};

/* ---------- Haus im Hintergrund ---------- */
const bildJahr = (a, zeit, ...lagen) => { const B = ((a.jahr || {})[zeit]) || {}; for (const l of lagen) if (B[l]) return B[l]; return ""; };
/** Bilder einer Ansicht: [{ name, cls, stil }] */
function bilder(a, kap) {
  const gruen = bildZu(a.bilder, "tag"), winter = bildJahr(a, "winter", "tag_schnee", "tag") || a.bilder.tag_schnee || "", herbst = bildJahr(a, "herbst", "tag");
  const ganz = (name) => [{ name, cls: "voll" }];
  if (kap === "sonne") return ganz(gruen);
  if (kap === "strom") return ganz(bildZu(a.bilder, "abend"));
  if (kap === "waerme") return ganz(winter || gruen);
  if (kap === "laden") return [...ganz(herbst || gruen), ...(a.autos || []).filter((x) => x.ebene).map((x) => ({ name: bildZu(x.ebene.bilder, "tag"), cls: "",
    stil: `left:${(x.ebene.x / a.w) * 100}%;top:${(x.ebene.y / a.h) * 100}%;width:${(x.ebene.w / a.w) * 100}%;height:${(x.ebene.h / a.h) * 100}%` }))];
  // Titel: dasselbe Haus von links nach rechts durch die Jahreszeiten, soweit das Paket sie hat
  const kette = a.weihnacht ? bildZu(a.weihnacht.bilder, "abend") : "", dunkel = bildJahr(a, "winter", "abend") || (kette ? bildZu(a.bilder, "abend") : "");
  const teile = [[winter, 0], [gruen, 26], [herbst, 47], [dunkel, 66]].filter(([n]) => n), ab = (i) => (i ? teile[i][1] : 0);
  const maske = (v) => (v ? `-webkit-mask:linear-gradient(100deg,transparent ${v - 1.2}%,#000 ${v + 1.2}%);mask:linear-gradient(100deg,transparent ${v - 1.2}%,#000 ${v + 1.2}%)` : "");
  return [...teile.map(([name], i) => ({ name, cls: "voll", stil: maske(ab(i)) })), ...(kette ? [{ name: kette, cls: "voll kette", stil: maske(66) }] : [])];
}
function haus(J) {
  const p = J.p, st = J.el.querySelector(".jbhaus");
  const a = designOf(p) === "haus3d" ? aussenWahl(p, ...KAPITEL[J.kap][4]).map((k) => ansicht(p._layout, k)).find(Boolean) : null;
  if (!a) { st.innerHTML = ""; return; }
  const B = bilder(a, J.kap);
  st.innerHTML = `<div class="jbst" style="--arn:${a.w / a.h}">${B.map((b) => `<img alt="" class="${b.cls}"${b.stil ? ` style="${b.stil}"` : ""}>`).join("")}</div>`;
  st.querySelectorAll("img").forEach((img, i) => paketBild(p._hass, p._layout, B[i].name).then((u) => { img.src = u; img.classList.add("da"); }).catch((err) => console.warn("Haus Visualisierung:", err)));
}

/* ---------- Ablauf ---------- */
function leiste(J) {
  setHtml(J.el.querySelector(".jbnav"), J.da.map((k) => `<button data-jb="${k}"${k === J.kap ? ' aria-current="page"' : ""} aria-label="${KAPITEL[k][0]}">${icon(KAPITEL[k][1])}<span>${KAPITEL[k][0]}</span></button>`).join(""));
}
function zeichne(J) {
  const [, , titel, unter] = KAPITEL[J.kap], w = J.fertig.get(J.kap), kap = J.kap;
  setHtml(J.el.querySelector(".jbkopf h1"), titel || String(J.jahr));
  setHtml(J.el.querySelector(".jbkopf p"), `${titel ? `${J.jahr} ` : ""}${unter}${w && w.luecke ? `<small>${esc(w.luecke)}</small>` : ""}`);
  leiste(J);
  const inn = J.el.querySelector(".jbin");
  inn.classList.toggle("titel", kap === "titel");
  if (w) inn.innerHTML = SEITEN[kap](w, J.jahr);
  else if (J.fertig.has(kap)) inn.innerHTML = karte(`<div class="jbwart">${icon("mdi:chart-line-variant")}<span>${J.fehler.has(kap) ? "Die Werte konnten nicht geladen werden." : `Für ${J.jahr} gibt es hier keine Aufzeichnungen.`}</span></div>`);
  else {
    inn.innerHTML = karte(`<div class="jbwart">${icon("mdi:loading", "spin")}<span>Lade ${J.jahr} …</span></div>`);
    J.hole(kap).then(() => { if (J.el.isConnected && J.kap === kap) zeichne(J); });
  }
}
function wechsle(J, kap) {
  if (!J.da.includes(kap) || kap === J.kap) return;
  // nach einem Fehler beim nächsten Öffnen des Kapitels neu versuchen
  if (J.fehler.delete(kap)) { J.fertig.delete(kap); J.laeuft.delete(kap); }
  J.kap = kap;
  J.el.querySelector(".jbin").scrollTop = 0;
  zeichne(J);
  haus(J);
}
const schritt = (J, d) => wechsle(J, J.da[J.da.indexOf(J.kap) + d]);

/** Finger oder Maus über einem Diagramm: Wert des Tages oben rechts in der Karte */
function lies(J, ev) {
  const svg = ev.target.closest && ev.target.closest("svg[data-jbz]"), w = J.fertig.get(J.kap);
  if (!svg || !w) return;
  const r = svg.getBoundingClientRect(), B = svg.viewBox.baseVal, x = ((ev.clientX - r.left) / r.width) * B.width - 34, y = ((ev.clientY - r.top) / r.height) * B.height;
  if (x < 0) return;
  let text = "";
  if (svg.dataset.jbz === "felder") {
    const tag = Math.floor(x / (422 / 31)) + 1, mon = Math.floor(y / 16), t = w.T.find((d) => { const z = new Date(d.t); return z.getMonth() === mon && z.getDate() === tag; });
    if (t) text = `${tagTxt(t.t)}: <b>${kwh(t.wh)} kWh</b>`;
  } else {
    const t0 = new Date(J.jahr, 0, 1).getTime(), n = Math.floor(x / (422 / tageIm(J.jahr))), t = w.T.find((d) => Math.round((d.t - t0) / 86400000) === n);
    if (t) text = `${tagTxt(t.t)}: <b>${grad(t.min)} bis ${grad(t.max)}</b>`;
  }
  if (text) setHtml(svg.closest(".jbk").querySelector(".jblese"), text);
}

const LADEN = {
  sonne: (J) => wSonne(J.p, J.cfg, J.jahr), waerme: (J) => wWaerme(J.p, J.cfg, J.jahr), laden: (J) => wLaden(J.p, J.jahr),
  strom: async (J) => { const w = await wStrom(J.p, J.cfg, J.jahr); return w && { ...w, vor: J.jahr - 1 }; }, titel: wTitel,
};
function jahrZu(p) {
  const J = p._jb;
  if (!J) return;
  p._jb = null;
  blattWeg(p, J.el);
  if (J.vorher && J.vorher.isConnected) J.vorher.focus({ preventScroll: true });
}
function jahrAuf(p, jahr) {
  const cfg = rbCfg(p);
  if (!cfg || p._jb) return;
  useCss(STIL);
  const el = document.createElement("div"), c = cfg.c, J = p._jb = { p, el, jahr, cfg, kap: "titel", fertig: new Map(), laeuft: new Map(), fehler: new Set(), vorher: p.shadowRoot.activeElement };
  const sonne = !!c && pvQuellen(c).length > 0, strom = sonne && !!c.grid, waerme = !!(cfg.out || climRooms(p._model).length);
  J.da = ["titel", sonne && "sonne", strom && "strom", waerme && "waerme"].filter(Boolean);
  /** Werte eines Kapitels, einmal geladen; null = keine */
  J.hole = (kap) => {
    if (kap !== "titel" && !J.da.includes(kap)) return Promise.resolve(null);
    if (!J.laeuft.has(kap)) {
      J.laeuft.set(kap, LADEN[kap](J).catch((err) => { console.warn("Jahresrückblick:", err); J.fehler.add(kap); return null; })
        .then((w) => { if (kap === "titel" && !w && ["sonne", "waerme"].some((k) => J.fehler.has(k))) J.fehler.add(kap); J.fertig.set(kap, w); return w; }));
    }
    return J.laeuft.get(kap);
  };
  el.className = "jb";
  el.setAttribute("role", "dialog"); el.setAttribute("aria-modal", "true"); el.setAttribute("aria-label", `Jahresrückblick ${jahr}`);
  el.innerHTML = `<div class="jbhaus" aria-hidden="true"></div><header class="jbkopf"><h1></h1><p></p><button class="jbg" data-jb="zu" aria-label="Schließen" title="Schließen">${icon("mdi:close")}</button></header>
    <div class="jbin" aria-live="polite"></div><nav class="jbnav jbg" aria-label="Kapitel"></nav>`;
  el.addEventListener("click", (ev) => { const b = ev.target.closest("[data-jb]"); if (!b) return; if (b.dataset.jb === "zu") jahrZu(p); else { const k = b.dataset.jb; wechsle(J, k); const n = el.querySelector(`[data-jb="${k}"]`); if (n) n.focus({ preventScroll: true }); } });
  el.addEventListener("pointermove", (ev) => lies(J, ev));
  el.addEventListener("pointerdown", (ev) => lies(J, ev));
  // Wischen: nächstes oder voriges Kapitel
  let x0 = null, y0 = 0;
  el.addEventListener("touchstart", (ev) => { x0 = ev.touches.length === 1 ? ev.touches[0].clientX : null; y0 = ev.touches[0].clientY; }, { passive: true });
  el.addEventListener("touchend", (ev) => {
    if (x0 === null) return;
    const t = ev.changedTouches[0], dx = t.clientX - x0, dy = t.clientY - y0;
    x0 = null;
    if (Math.abs(dx) > 60 && Math.abs(dx) > 2 * Math.abs(dy)) schritt(J, dx < 0 ? 1 : -1);
  }, { passive: true });
  blattAuf(p, el, { zu: () => jahrZu(p), taste: (ev) => { const d = { ArrowRight: 1, ArrowLeft: -1 }[ev.key]; if (d) schritt(J, d); return !!d; } });
  zeichne(J);
  haus(J);
  el.querySelector('[data-jb="zu"]').focus({ preventScroll: true });
  paketLaden(p._hass, p._layout).then(() => { if (p._jb === J && !el.querySelector(".jbst")) haus(J); });
  // „Laden“ erscheint, sobald evcc Ladevorgänge dieses Jahres meldet
  wLaden(p, jahr).then((w) => { if (!w || p._jb !== J) return; J.da.push("laden"); J.fertig.set("laden", w); J.laeuft.set("laden", Promise.resolve(w)); leiste(J); }, () => { /* ohne evcc kein Kapitel */ });
}

export { jahrAuf, jahrZu };
