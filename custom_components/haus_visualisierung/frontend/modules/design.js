/* Haus Visualisierung – Design je Gerät: „3D-Haus“, „Dunkel“ oder das bisherige Design („bisher“).
 * Die Wahl liegt beim Gerät (cfg.design in clients.py, Einstellungen → Darstellung → Design bzw. Verbundene Geräte). Ohne
 * Wahl gilt der Standard: „3D-Haus“, auf dem Echo Show „Dunkel“. Das geltende Design wird im Browser gemerkt
 * (localStorage „hv-design“), damit das Panel gleich richtig startet.
 * „3D-Haus“ braucht ein Hauspaket (hauspaket.js); ohne Paket gilt „Dunkel“.
 * Umgesetzt wird es über das Attribut data-design am Panel: Hier werden die Farbvariablen aus stile.js (--hv-…) neu
 * belegt und Karten, Knöpfe, Felder und Navigation angepasst. Im bisherigen Design lädt davon nichts.
 * Aussehen der übrigen Seiten (Raum, Musik, Kalender, Schoner …): design-weitere.js.
 * Reihenfolge: DESIGN_CSS steht im Panel hinter STYLES und den Stilen der Module. */

import { FRONTEND } from "./version.js";
import { esc, icon, instant } from "./grundlagen.js";
import { paketDa, paketLaden } from "./hauspaket.js";
import { dialHTML, reglerDemo, ringHTML, saeuleHTML } from "./regler.js";
import { defCss, useCss } from "./stile.js";
import { WEITERE_CSS } from "./design-weitere.js";

const MERK = "hv-design";
const DESIGNS = [["haus3d", "3D-Haus", "mdi:home-modern"], ["dunkel", "Dunkel", "mdi:weather-night"], ["bisher", "Bisheriges Design", "mdi:view-dashboard"]];
const DESIGN_TXT = Object.fromEntries(DESIGNS.map(([k, t]) => [k, t]));

function gemerkt() {
  try { const d = localStorage.getItem(MERK); return d in DESIGN_TXT ? d : ""; } catch (err) { return ""; }
}
function merke(d) {
  try { if (gemerkt() !== d) localStorage.setItem(MERK, d); } catch (err) { /* privater Modus */ }
}
/** Gewähltes Design dieses Geräts (Vorgabe aus dem Abo), "" = keine Wahl. */
const designWahl = (p) => { const d = ((p._client || {}).cfg || {}).design; return d in DESIGN_TXT ? d : ""; };
/** Vorgaben des Geräts und Einstellungen sind da, das Design steht fest. */
const bekannt = (p) => !!(p._client && p._serverVersion);
/** Design, das gerade gilt, "" = bisheriges. Bis die Vorgaben da sind, zählt der gemerkte Stand. */
function designOf(p) {
  const d = designWahl(p) || (bekannt(p) ? (p._echoIsOn() ? "dunkel" : "haus3d") : gemerkt() || "dunkel");
  if (d === "bisher") return "";
  return d === "haus3d" && p._serverVersion && !paketDa(p._layout) ? "dunkel" : d;
}

/** Schrift Geist (liegt bei, OFL) erst laden, wenn ein neues Design sie braucht; bis dahin die Systemschrift. */
let schrift = null;
function ladeSchrift() {
  if (schrift || typeof FontFace !== "function") return;
  schrift = new FontFace("Geist", `url("${new URL("schrift/geist-latin.woff2", FRONTEND).href}") format("woff2")`, { weight: "100 900", display: "swap" });
  document.fonts.add(schrift);
  schrift.load().catch((err) => console.warn("Haus Visualisierung: Schrift nicht geladen", err));
}

/** Beim Aufbau des Panels: Attribut setzen, Schrift und Paket laden; liefert den <style>-Block (leer im bisherigen Design). */
function designAnwenden(p) {
  const d = designOf(p);
  if (bekannt(p)) merke(d || "bisher");
  if (d) p.dataset.design = d; else delete p.dataset.design;
  // Fehlt das Paket auf dem Server, stellt sich erst beim Laden heraus: dann mit „Dunkel“ neu aufbauen
  if (d === "haus3d") paketLaden(p._hass, p._layout).then(() => { if (designOf(p) !== d) { p._dirty = true; p._schedule(); } });
  if (!d) return "";
  ladeSchrift();
  return `<style data-css="design">${DESIGN_CSS}${WEITERE_CSS}</style>`;
}

const D3 = ":host([data-design=haus3d])", DD = ":host([data-design=dunkel])", N = ":host([data-design])";
const DESIGN_CSS = `
/* Farben */
${N}{--hv-text:#fff;--hv-accent:#8CC8FF;--hv-ok:#5EE3A1;--hv-cool:#8CC8FF;--hv-heat:#FF9D66;--hv-alert:#FF8A65;--hv-r:28px;--hv-font:Geist,"SF Pro Display","Helvetica Neue",Roboto,system-ui,sans-serif;
  --dz-an:#fff;--dz-an-text:#15162A;font-family:var(--hv-font)}
${D3}{--hv-dim:rgba(255,255,255,.82);--hv-faint:rgba(255,255,255,.68);--hv-glass:rgba(20,21,38,.52);--hv-surface:rgba(255,255,255,.09);--hv-surface-2:rgba(255,255,255,.16);--hv-line:rgba(255,255,255,.13);
  --hv-warm:#FFD37A;--hv-lower:rgba(20,21,38,.35);--hv-pill:rgba(18,19,36,.72);--dz-bg:linear-gradient(#333A66,#1B1F3A 48%,#12142A);--dz-fest:#1B1E38}
${DD}{--hv-dim:#A4A9B6;--hv-faint:#9298A6;--hv-glass:#17191F;--hv-surface:#1F222A;--hv-surface-2:#2A2E38;--hv-line:rgba(255,255,255,.07);
  --hv-warm:#FFC95C;--hv-lower:#121419;--hv-pill:#1F222A;--dz-bg:#0B0C10;--dz-fest:#17191F}
${N} .app .bg{background:var(--dz-bg)}
/* Karten: der Weichzeichner lohnt erst mit einem Bild dahinter, hier nur an der schwebenden Leiste */
${N} .app .glass{-webkit-backdrop-filter:none;backdrop-filter:none;box-shadow:inset 0 1px 0 rgba(255,255,255,.05)}
${N} .app .glass:not(.weather,.termin,.hbar,.hero,.savebar){border-radius:var(--hv-r)}
${N} .app.dense .glass:not(.weather,.termin,.hbar,.hero,.savebar){border-radius:24px}
${N} .modal.glass,${N} .pinpad.glass,${N} .mpanel,${N} .savebar.glass{background:var(--dz-fest)}
${N} .app .set.glass{padding:20px 22px}
${N} .set h2{font-size:18px}
${N} .app .room,${N} .app .tile:not(.row){border-radius:20px}
${N} .app .tile.row{border-radius:16px}${N} .app .tic,${N} .app .wic{border-radius:50%}
${N} .app .frame.lower,${N} .app .outdoor .floor{border-radius:0 0 24px 24px}${N} .app .outdoor .floor{border-radius:24px}
/* Schrift */
${N} .ptitle h1{font-size:46px;font-weight:500;letter-spacing:-2px;line-height:1}${N} .app.narrow .ptitle h1{font-size:36px;letter-spacing:-1.5px}
${N} .clock{letter-spacing:-.04em}${N} .app:not(.narrow) .dtop .clockbox{flex:none}
/* Regler, Knöpfe und Felder */
${N} .app .pbtn,${N} .app .gbtn,${N} .app .ftab,${N} .app .altab{border-radius:99px}
${N} .app .pbtn.primary{background:var(--dz-an);color:var(--dz-an-text)}
${N} .app .btn,${N} .app .iconbtn,${N} .app .sbtn{border-radius:99px}
${N} .app .inp{border-radius:14px;background:var(--hv-surface)}${N} .app select.inp option{background:var(--dz-fest);color:#fff}
${N} .app .ptabs{border-radius:99px;border:0}${N} .app .ptab{border-radius:99px}${N} .app .ptab.on{background:var(--dz-an);color:var(--dz-an-text)}
${N} .tgl input:checked+span{background:var(--hv-ok)}${N} .tgl input:checked+span::after{background:#12142A}
${N} .app .tile.row.on .pill{background:var(--hv-ok)}${N} .app .tile.row.on .pill::after{background:#12142A}
/* Eingebettete Panels übernehmen Farben und Karten */
${N} .extwrap.themed{--ha-card-background:var(--hv-glass);--card-background-color:var(--hv-glass);--ha-card-border-color:var(--hv-line);--ha-card-border-radius:var(--hv-r);
  --primary-text-color:var(--hv-text);--secondary-text-color:var(--hv-dim);--divider-color:var(--hv-line);--ha-card-backdrop-filter:none}
/* Navigation: nur Symbole, die gewählte Seite weiß */
${N} .rail .logo,${N} .app .rail hr,${N} .app .rail .grow{display:none}
${N} .app .rail .nav{flex:none;width:52px;min-width:0;max-width:none;height:52px;padding:0;gap:0;justify-content:center;border-radius:50%;color:var(--hv-text)}
${N} .app .rail .nav>span,${N} .app .rail.many .nav.active>span{display:none}
${N} .app .rail .nav ha-icon{--mdc-icon-size:25px}
${N} .app .rail .nav:hover{background:var(--hv-surface-2)}
${N} .app .rail .nav.active,${N} .app:not(.narrow) .rail .nend.active{background:var(--dz-an);color:var(--dz-an-text)}${N} .app .rail .nav.active ha-icon{color:inherit}
${D3} .app:not(.narrow) .rail .nend{position:static;background:none}
${DD} .app:not(.narrow) .rail .nend:not(.active){background:var(--dz-bg)}
/* … 3D-Haus: schwebende Leiste unten links */
${D3} .app:not(.narrow) .rail{position:absolute;left:28px;bottom:22px;width:auto;max-width:calc(100% - 56px);height:auto;flex-direction:row;gap:2px;padding:6px;border:0;border-radius:99px;overflow:auto hidden;
  background:rgba(20,21,38,.62);box-shadow:inset 0 0 0 1px rgba(255,255,255,.13),0 18px 50px rgba(5,6,18,.35)}
${D3} .app.blur:not(.narrow) .rail{-webkit-backdrop-filter:blur(28px) saturate(1.5);backdrop-filter:blur(28px) saturate(1.5)}
/* Schmal: Knöpfe rücken zusammen, damit alle Einträge ohne Wischen zu sehen sind */
${D3} .app.f-hoch .rail{gap:0}${D3} .app.f-hoch .rail .nav{flex:0 1 52px;min-width:38px;height:48px;border-radius:99px}${D3} .app.f-hoch .rail .nav ha-icon{--mdc-icon-size:23px}
${D3} .app:not(.narrow) .main{padding-bottom:112px}
${D3} .app:not(.narrow) .main.ext{padding-bottom:0}${D3} .app:not(.narrow) .main.ext .extwrap{padding-bottom:0}
${D3} .app:not(.narrow) .savebar{bottom:-20px}${D3} .app:not(.narrow) .toast{bottom:104px}
${D3} .app:not(.narrow) .msheet.wnav{left:0}
${D3} .app:not(.narrow) .msheet.wnav .mpanel{left:28px;top:auto;bottom:100px;max-height:calc(100% - 124px);transform:translateY(14px)}
/* … Dunkel: Leiste links ohne Fläche */
${DD} .app:not(.narrow) .rail{width:70px;gap:6px;padding:12px 0;background:none;border:0;-webkit-backdrop-filter:none;backdrop-filter:none}
${DD} .app:not(.narrow) .rail::before,${DD} .app:not(.narrow) .rail::after{content:"";flex:1;order:-1}${DD} .app:not(.narrow) .rail::after{order:99}
${DD} .app:not(.narrow) .rail .nav{width:54px;border-radius:20px}${DD} .app:not(.narrow) .rail .nav:not(.active){color:var(--hv-dim)}
${DD} .app:not(.narrow) .msheet.wnav{left:70px}
@media (max-height:980px){${DD} .app:not(.narrow) .rail{gap:2px}${DD} .app:not(.narrow) .rail .nav{height:46px;border-radius:18px}}
/* … Handy: schwebende Leiste unten */
${N} .app.narrow .rail{left:calc(var(--hv-rail-left,0px) + 12px);width:calc(var(--hv-rail-width,100%) - 24px);bottom:calc(12px + env(safe-area-inset-bottom));padding:6px;gap:0;border:0;border-radius:99px;
  background:var(--dz-fest);box-shadow:inset 0 0 0 1px rgba(255,255,255,.13),0 18px 50px rgba(5,6,18,.45);-webkit-backdrop-filter:none;backdrop-filter:none}
${N} .app.narrow .rail .nav,${N} .app.narrow .rail.many .nav.active{flex:0 1 50px;height:50px;border-radius:99px}
${N} .app.narrow .main{padding-bottom:calc(100px + env(safe-area-inset-bottom))}
${N} .app.narrow .mpanel{left:12px;right:12px;bottom:calc(86px + env(safe-area-inset-bottom));border-radius:28px}
${N} .app.narrow .savebar{bottom:calc(84px + env(safe-area-inset-bottom))}${N} .app.narrow .toast{bottom:calc(98px + env(safe-area-inset-bottom))}
${N} .mtile{border-radius:20px}
`;

/* ---------- Einstellungen: Abschnitt „Design“ (Darstellung) ---------- */
const STIL = defCss("design-wahl", `
.dzwahl{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:10px 0}
.dzwk{display:flex;flex-direction:column;gap:9px;padding:9px 9px 11px;border-radius:18px;background:var(--hv-surface);border:2px solid transparent;font-size:14px;font-weight:600;text-align:left}
.dzwk.on{border-color:var(--hv-accent)}
.dzwk i{position:relative;display:block;height:84px;border-radius:12px;overflow:hidden}
.dzwk i::before,.dzwk i::after{content:"";position:absolute}
.dzwk .d-bisher{background:linear-gradient(160deg,#1c2a47,#111a2c 50%,#0a0e17)}.dzwk .d-bisher::before{left:0;top:0;bottom:0;width:12px;background:rgba(8,12,20,.8)}.dzwk .d-bisher::after{left:22px;right:10px;top:14px;bottom:14px;border-radius:7px;background:rgba(255,255,255,.12)}
.dzwk .d-haus3d{background:linear-gradient(#333A66,#1B1F3A 48%,#12142A)}.dzwk .d-haus3d::before{left:10px;bottom:9px;width:44%;height:12px;border-radius:9px;background:rgba(255,255,255,.3)}.dzwk .d-haus3d::after{right:10px;top:12px;bottom:12px;width:32%;border-radius:10px;background:rgba(20,21,38,.65)}
.dzwk .d-dunkel{background:#0B0C10}.dzwk .d-dunkel::before{left:7px;top:24px;bottom:24px;width:7px;border-radius:5px;background:#fff}.dzwk .d-dunkel::after{left:22px;right:10px;top:12px;bottom:12px;border-radius:10px;background:#1F222A}
.dzwk span{display:flex;align-items:center;gap:7px;min-width:0}.dzwk ha-icon{--mdc-icon-size:18px;color:var(--hv-dim)}
.narrow .dzwk{font-size:13px}.narrow .dzwk ha-icon{display:none}
.dzv{display:flex;flex-wrap:wrap;gap:20px 28px;align-items:center;padding:12px 0 4px}.dzv .rgs{width:84px}
`);

function designHTML(p) {
  useCss(STIL);
  const wahl = designWahl(p), w = wahl || designOf(p) || "bisher", ohne = w === "haus3d" && !paketDa(p._layout);
  return `<div class="set glass"><h2>${icon("mdi:palette-swatch-outline")}Design ${instant("sofort, ohne Speichern")}</h2>
    <p class="hint">Gilt nur für dieses Gerät. Ohne eigene Wahl zeigt es „3D-Haus“, sobald ein Hauspaket hochgeladen ist, sonst „Dunkel“ (Echo Show immer „Dunkel“). Übersicht, Licht, Klima, Energie und Sicherheit sind neu aufgebaut, die bisherigen Karten stehen darunter. Alle übrigen Seiten behalten ihren Aufbau im neuen Aussehen. Andere Geräte stellst du unter Geräte &amp; Displays → Verbundene Geräte um.</p>
    <div class="dzwahl" role="group" aria-label="Design auf diesem Gerät">${DESIGNS.map(([k, t, i]) => `<button class="dzwk${w === k ? " on" : ""}" data-act="s-cl-design" data-v="${k}" aria-pressed="${w === k}"><i class="d-${k}"></i><span>${icon(i)}${esc(t)}</span></button>`).join("")}</div>
    ${ohne ? `<div class="srow"><span class="lbl">Noch kein Hauspaket<small class="st">Bis dahin zeigt dieses Gerät „Dunkel“.</small></span><button class="pbtn" data-act="go" data-to="einstellungen/hauspaket">${icon("mdi:upload")}Hauspaket hochladen</button></div>` : ""}
    ${wahl ? `<div class="srow"><span class="lbl">Für dieses Gerät gewählt<small class="st">${esc(DESIGN_TXT[wahl])}</small></span><button class="pbtn" data-act="s-cl-design" data-v="">${icon("mdi:restore")}Standard verwenden</button></div>` : ""}
    <div class="fl-title">Neue Regler zum Ausprobieren (schaltet nichts)</div>
    <div class="dzv" data-u="regler">${dialHTML({ id: "demo-soll", v: 21.5, lo: 16, hi: 26, step: 0.5, name: "Solltemperatur", sub: "ist 21,3°" })}
      ${saeuleHTML({ id: "demo-licht", v: 70, name: "Wohnen", icon: "mdi:sofa" })}${saeuleHTML({ id: "demo-licht2", v: 0, name: "Küche", icon: "mdi:stove" })}
      ${ringHTML({ v: 78, name: "Akku", farbe: "var(--hv-ok)" })}</div></div>`;
}

/** Vorschau verdrahten: Die Regler folgen dem Finger, geschaltet wird nichts. */
const updateRegler = (el) => reglerDemo(el);

/** Form des Panels als Klassen am Gerüst, gemessen am Panel selbst (Media-Abfragen kennen die Seitenleiste von Home Assistant nicht):
 *  f-hoch  = Tablet hochkant oder schmaler Rest neben der Seitenleiste: Bild oben, Karten darunter
 *  f-mittel = bis 1180 px (iPad quer): engere Kopfzeile und Karten
 *  f-breit = Handy-Aufbau auf breiter Fläche (iPad hochkant, Handy quer): Bilder im Querformat und begrenzt hoch */
function formKlassen(p) {
  const W = p.clientWidth || window.innerWidth, H = p.clientHeight || window.innerHeight;
  if (p._isNarrow) return W >= 600 ? "f-breit" : "";
  return [W <= 1000 || W <= H ? "f-hoch" : "", W <= 1180 ? "f-mittel" : ""].filter(Boolean).join(" ");
}
const formIst = (p, k) => (p._form ?? formKlassen(p)).split(" ").includes(k);
/** Außenansichten in der Reihenfolge der Wahl: das Hochformat „handy“ nur am schmalen Handy */
const aussenWahl = (p, name = "wand", ...ersatz) => (p._isNarrow && !formIst(p, "f-breit") ? ["handy", name] : [name, ...ersatz, ...(p._isNarrow ? ["handy"] : [])]);

export { aussenWahl, formIst, formKlassen, DESIGN_TXT, designAnwenden, designHTML, designOf, DESIGNS, updateRegler };
