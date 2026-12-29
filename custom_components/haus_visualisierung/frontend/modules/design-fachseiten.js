/* Haus Visualisierung – Klima, Energie und Sicherheit in den neuen Designs („3D-Haus“, „Dunkel“).
 * Aufbau wie Übersicht und Licht (design-seiten.js): eine Bühne füllt den Bildschirm, darunter folgt die bisherige Seite.
 * 3D-Haus: Klima zeigt die Etage, eingefärbt nach der Abweichung vom Soll; Energie die Außenansicht „energie“ mit laufenden
 * Linien zwischen PV, Akku, Haus und Wallbox; Sicherheit die Ansicht „sicherheit“ mit Fenstern, Türen und Kameras (Punkte des
 * Hauspakets). Fehlt dem Paket die Ansicht, gilt der Aufbau von „Dunkel“: Karten ohne Bild.
 * Gibt es zu einer Seite keine Daten, bleibt nur die bisherige. */

import { dc, entName, esc, HOUSE_MODES, icon, isOn, MODE_NAME, NF0, NF1, num, setHidden, setHtml, setText } from "./grundlagen.js";
import { anInfo, anMain, anWatch } from "./alarmanlage.js";
import { ansicht, autoStand, autoWatch, buehneHTML, ladeText, setzeBoden } from "./buehne.js";
import { aussenWahl, designOf } from "./design.js";
import { energieLage, etagenHTML, etageVon, gross, grundStil, leer, mehrHTML, menuKnopf, sollHTML, sollRaeume, sollRaum, spalten, STILL_W, tagKurve, wartet, warnHTML } from "./design-seiten.js";
import { energyCost, energyFlowHTML, energyNow, energyToday, energyWatch, kwhTxt, kwTxt } from "./energie.js";
import { ewData } from "./grundlast.js";
import { paketHaus, raumBereich } from "./hauspaket.js";
import { heatSideWatch } from "./heizung.js";
import { oneCamPerDevice, protectCams, pvPanel, pvPath } from "./kameras.js";
import { climLoad, climRooms, humRooms, outdoorClim, outdoorTemp, outdoorTempId, roomTarget, tempDev, trendSeries } from "./klima.js";
import { airCfg, airRooms, roomAir } from "./luft.js";
import { LV_MODES, ventMode, ventPct, ventWatch } from "./lueftung.js";
import { ctTxt, drawBars, eurTxt, priceInfo, windowTxt } from "./strompreis.js";
import { trendPath } from "./verlauf.js";
import { curMode } from "./warnungen.js";
import { zlNeueste } from "./zeitleiste.js";
import { defCss, useCss } from "./stile.js";

const STIL = defCss("design-fachseiten", `
.dzpille .dzn{display:flex;align-items:center;gap:9px;height:40px;padding:0 10px;font-size:17px;font-weight:500;white-space:nowrap}.dzn ha-icon{--mdc-icon-size:22px;color:var(--f,var(--hv-ok))}
.dzpille .dzn.offen ha-icon{color:var(--hv-alert)}.dzh.dd .dzpille{background:var(--hv-glass);box-shadow:inset 0 0 0 1px var(--hv-line)}
/* Seitenspalten über dem Bild */
.app:not(.narrow) .dzh.d3>.dzseite{position:absolute;z-index:2;right:36px;top:96px;bottom:22px;width:326px;display:flex;flex-direction:column;gap:14px;justify-content:flex-end;pointer-events:none}.dzseite>*{pointer-events:auto}
.app:not(.narrow) .dzh.d3>.dzseite.links{right:auto;left:36px;bottom:112px;width:326px;justify-content:flex-start}
@media (max-width:1500px){.app:not(.narrow) .dzh.d3.viele>.dzseite{bottom:96px}}
.dzseite .dzk{flex:none}
/* Klima */
.dzwaerme{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;mix-blend-mode:color}.dzwaerme:not(.boden){filter:blur(calc(100cqw/110))}.dzwaerme:not(.boden) polygon{transform-box:fill-box;transform-origin:50% 50%;transform:translateY(-10%) scale(.76)}.dzwaerme polygon{fill:transparent;transition:fill .5s;opacity:.8}
.dzst .dzkt{flex-direction:column;align-items:flex-start;gap:0;height:auto;padding:8px 15px 9px;border-radius:20px;line-height:1.2}.dzkt span{font-size:14px;color:var(--hv-dim)}.dzkt b{font-size:21px;letter-spacing:-.5px}.dzkt b i{font-style:normal;font-size:14px;font-weight:500;letter-spacing:0;margin-left:7px;color:var(--f)}
.dzkt.wahl{box-shadow:inset 0 0 0 2px #fff,0 8px 24px rgba(5,6,18,.35)}.dzkt .auf{position:absolute;right:11px;top:11px}
.app.narrow .dzst .dzkt{height:auto;padding:4px 9px 5px;border-radius:13px;gap:0}.narrow .dzkt span{font-size:11px}.narrow .dzkt b{font-size:15px}.narrow .dzkt b i{display:none}
.app.f-mittel .dzh.klima .dzetagen button{padding:0 13px;font-size:15px}.app.f-mittel .dzh.d3 .dzunter{font-size:15px}.app.f-mittel .dzst .dzr.dzkt{height:auto}.app.f-mittel .dzkt b{font-size:18px}
.dzet .platz .dzleg{position:absolute;left:30px;bottom:18px;z-index:2;display:flex;gap:18px;font-size:14px;color:var(--hv-dim)}.dzleg span{display:flex;align-items:center;gap:7px}.dzleg span::before{content:"";width:10px;height:10px;border-radius:50%;background:var(--f)}
.dzet .rechts .dzsoll{flex:none;padding-bottom:16px}.dzet .rechts .dzsoll .rgd{width:190px}
.dzzl{display:flex;flex-direction:column;gap:3px;margin-top:8px}.dzzl .z{display:flex;align-items:center;gap:11px;min-height:34px;font-size:16px;min-width:0}.dzzl .z ha-icon{--mdc-icon-size:21px;color:var(--f,var(--hv-dim))}.dzzl .z span{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.dzzl .z span small{color:var(--hv-dim);font-size:14px}.dzzl .z b{font-weight:600;font-variant-numeric:tabular-nums;white-space:nowrap}
.app .dzh .glass.dzklk{flex:1 1 130px;min-height:110px;max-height:340px;display:flex;flex-direction:column}
.dzklv{flex:1;min-height:70px;display:flex;flex-direction:column;margin-top:10px}.dzklv svg{flex:1;min-height:0;width:100%;display:block;overflow:visible}.dzklv path{fill:none;stroke-width:2.5;vector-effect:non-scaling-stroke;stroke-linejoin:round;stroke-linecap:round}.dzklv .in{stroke:var(--hv-heat)}.dzklv .au{stroke:var(--hv-cool)}.dzklv line{stroke:var(--hv-line);vector-effect:non-scaling-stroke}
.dzklv .achse{position:relative;height:20px;font-size:13px;color:var(--hv-faint)}.dzklv .achse span{position:absolute;bottom:0;transform:translateX(-50%)}
.dzk h2 .fa{display:inline-flex;align-items:center;gap:6px}.dzk h2 .fa+.fa{margin-left:12px}.dzk h2 .fa::before{content:"";width:8px;height:8px;border-radius:50%;background:var(--f)}
.app .dzh .glass.dzkb{flex:1 1 60%;min-height:0;display:flex;flex-direction:column}.dzkbl{flex:1;min-height:0;display:grid;grid-auto-rows:minmax(34px,62px);align-content:space-evenly;gap:4px 30px;margin-top:10px;overflow:auto}.dzkbl.zwei{grid-template-columns:repeat(2,minmax(0,1fr))}
.dzkbz{display:grid;grid-template-columns:minmax(112px,30%) minmax(0,1fr) 50px;align-items:center;gap:12px;font-size:16px;text-align:left;border-radius:14px}.dzkbz>span:first-child{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.dzkbz.wahl>span:first-child{font-weight:600}.dzkbz>b{font-weight:600;font-variant-numeric:tabular-nums;text-align:right}
.dzkbz .bahn{position:relative;height:14px;border-radius:9px;background:var(--hv-surface-2)}.dzkbz .bahn i{position:absolute;left:0;top:0;bottom:0;border-radius:9px;background:var(--f);transition:width .4s}.dzkbz .bahn u{position:absolute;top:-4px;bottom:-4px;width:3px;margin-left:-1.5px;border-radius:2px;background:#fff}
.app .dzh .glass.dzsp{display:flex;flex-direction:row;align-items:center;gap:16px}.dzsp .fass{position:relative;width:44px;height:74px;border-radius:14px;overflow:hidden;background:var(--hv-surface-2);flex:none}.dzsp .fass i{position:absolute;inset:0;background:linear-gradient(var(--o),var(--u))}.dzsp b{display:block;font-size:25px;font-weight:500;letter-spacing:-.8px}.dzsp small{font-size:14px;color:var(--hv-dim)}
/* Energie */
.dzep{display:contents}.dzep>svg{position:absolute;inset:0;width:100%;height:100%;z-index:-1;pointer-events:none;overflow:visible}.dzep>svg path{fill:none;stroke-linecap:round;vector-effect:non-scaling-stroke}
.dzep .b{stroke:rgba(255,255,255,.2);stroke-width:3}.dzep .f{stroke:var(--f);stroke-width:5;stroke-dasharray:1 15;animation:dzfl 1.1s linear infinite;filter:drop-shadow(0 0 5px var(--f))}.dzep .f.rev{animation-direction:reverse}.dzep .f.aus{display:none}
@keyframes dzfl{from{stroke-dashoffset:16}to{stroke-dashoffset:0}}
@media (prefers-reduced-motion:reduce){.dzep .f{animation:none;stroke-dasharray:none;stroke-width:3}}
.dzep .dzl.akku ha-icon{color:var(--hv-ok)}.dzep .dzl.haus ha-icon,.dzep .dzl.wb ha-icon{color:#8CC8FF}.dzep .dzl.speicher ha-icon{color:var(--hv-heat)}
.narrow .dzst .dzl{padding:5px 10px 5px 8px;gap:6px;border-radius:14px}.narrow .dzst .dzl ha-icon{--mdc-icon-size:17px}.narrow .dzst .dzl b{font-size:13px}.narrow .dzst .dzl small{font-size:11px}
.dzheute .w3{display:flex;justify-content:space-between;gap:12px;margin-top:12px}.dzheute .w3 small{display:block;font-size:14px;color:var(--hv-dim)}.dzheute .w3 b{display:block;font-size:21px;font-weight:500;letter-spacing:-.7px;white-space:nowrap}.dzheute .w3 i{font-style:normal;font-size:14px;font-weight:400;letter-spacing:0;color:var(--hv-dim);margin-left:3px}
.dzheute .kurve{height:92px;display:flex;flex-direction:column;margin-top:12px}.dzheute .bz{margin-top:11px;font-size:15px}.dzheute .bz>span{display:flex;justify-content:space-between;gap:10px}.dzheute .bz b{font-weight:600}.dzheute .bz .bahn{display:block;height:9px;border-radius:9px;background:var(--hv-surface-2);margin-top:5px;overflow:hidden}.dzheute .bz .bahn i{display:block;height:100%;border-radius:9px;background:var(--f)}
.dzpreis .enpbars{margin:12px 0 0;padding-bottom:20px}.dzpreis .enpb{height:52px}.dzpreis .enpx span:first-child{transform:translateX(-50%)}.dzpreis p{margin:10px 0 0;font-size:15px;color:var(--hv-dim)}.dzpreis p b{color:var(--hv-text);font-weight:600}.dzpreis h2 .billig{color:var(--hv-ok)}.dzpreis h2 .teuer{color:var(--hv-alert)}
.app .dzgitter .glass.eflow{padding:14px 18px;flex:1 1 58%;min-height:0;display:flex;flex-direction:column;border-radius:28px}.dzgitter .eflow .trh{display:none}.app .dzgitter .eflow .efwrap{flex:1;height:auto;min-height:0;width:100%;max-width:700px}.dzgitter .enode{background:var(--hv-surface)}
.app .dzh.energie .dzgitter .dztag{flex:1 1 36%}.app:not(.narrow) .dzgitter .rest{flex:1;min-height:0;overflow:auto}
/* Sicherheit */
.dzkegel{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}.dzkegel polygon{fill:url(#dzkg);stroke:rgba(140,200,255,.35);stroke-width:1.5;vector-effect:non-scaling-stroke}
.dzpt{position:absolute;transform:translate(-50%,-50%);min-width:36px;height:36px;display:flex;align-items:center;justify-content:center;gap:7px;border-radius:99px;white-space:nowrap;font-size:15px;font-weight:600}.dzpt::before{content:"";width:13px;height:13px;border-radius:50%;background:var(--hv-ok);box-shadow:0 0 0 4px rgba(94,227,161,.26)}.dzpt:not(.offen) span,.dzpt:not(.offen,.kam) ha-icon{display:none!important}
.dzpt.offen{z-index:2;height:42px;padding:0 15px 0 11px;background:var(--hv-alert);color:#2A0B05;box-shadow:0 8px 24px rgba(5,6,18,.4)}.dzpt.offen::before,.dzpt.kam::before{display:none}.dzpt.offen ha-icon{display:inline-flex;--mdc-icon-size:21px}
.dzpt.weg::before{background:var(--hv-dim);box-shadow:none}.dzpt.kam{width:40px;height:40px;background:rgba(18,19,36,.74);box-shadow:inset 0 0 0 1px rgba(255,255,255,.2)}.dzpt.kam ha-icon{display:inline-flex;--mdc-icon-size:21px;color:#8CC8FF}
.narrow .dzpt.offen{height:32px;font-size:13px;padding:0 10px 0 7px}.narrow .dzpt::before{width:9px;height:9px}.narrow .dzpt.offen ha-icon{--mdc-icon-size:17px}
.dzan .st{display:flex;align-items:center;gap:13px;margin-top:0}.dzan .st>span{width:46px;height:46px;flex:none;border-radius:50%;display:grid;place-items:center;background:var(--hv-surface-2);color:var(--f)}.dzan .st b{display:block;font-size:19px;font-weight:600;line-height:1.25}.dzan .st small{display:block;font-size:14px;color:var(--hv-dim)}.dzan .st .ancd{margin-left:auto;font-size:21px;font-weight:600;font-variant-numeric:tabular-nums}
.dzseg{display:flex;gap:3px;margin-top:15px;padding:4px;border-radius:22px;background:var(--hv-surface)}.dzseg button{flex:1 1 0;min-width:0;display:flex;flex-direction:column;align-items:center;gap:4px;padding:9px 2px;border-radius:18px;font-size:12.5px;letter-spacing:-.1px;font-weight:500}.dzseg button span{max-width:100%;overflow:hidden;text-overflow:ellipsis}.dzseg button.an{background:var(--dz-an);color:var(--dz-an-text)}.dzseg ha-icon{--mdc-icon-size:22px}
.dzzu{display:flex;flex-direction:column;min-height:0;overflow:hidden}.app:not(.narrow) .dzseite .dzzu,.app:not(.narrow) .dzgitter .dzzu{flex:0 1 auto}
.dzzu .z{display:flex;gap:12px;margin-top:11px;font-size:15px;line-height:1.3;min-width:0}.dzzu .z time{flex:none;min-width:44px;color:var(--hv-dim);font-variant-numeric:tabular-nums}.dzzu .z span{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.dzzu .z small{display:block;font-size:13px;color:var(--hv-dim);overflow:hidden;text-overflow:ellipsis}.dzzu p{margin:10px 0 0;font-size:15px;color:var(--hv-dim)}
.dzcam{position:relative;display:block;overflow:hidden;border-radius:24px;background:var(--hv-surface);aspect-ratio:16/9;min-width:0;text-align:left;box-shadow:inset 0 0 0 1px var(--hv-line)}.dzcam img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:0;transition:opacity .3s}.dzcam img.ready{opacity:1}.dzcam span{position:absolute;left:10px;bottom:10px;max-width:calc(100% - 20px);display:flex;align-items:center;gap:7px;padding:5px 12px 5px 9px;border-radius:99px;background:rgba(12,13,24,.72);font-size:14px;font-weight:500;overflow:hidden;white-space:nowrap}.dzcam span ha-icon{--mdc-icon-size:17px}
.app:not(.narrow) .dzh.d3>.dzkams{position:absolute;right:36px;bottom:22px;z-index:2;display:flex;gap:14px}.app:not(.narrow) .dzh.d3.viele>.dzkams{bottom:96px}.app:not(.narrow) .dzh.d3>.dzkams .dzcam{width:236px}
.app:not(.narrow) .dzgitter.sicher{grid-template-columns:minmax(290px,340px) minmax(0,1fr)}.app .dzh .glass.dzft{flex:1 1 58%;min-height:0;display:flex;flex-direction:column}
.dzftl{display:grid;grid-template-columns:repeat(auto-fill,minmax(158px,1fr));gap:10px;margin-top:14px;overflow:auto;align-content:start}.dzftl button{display:flex;align-items:center;gap:11px;min-height:60px;padding:8px 13px;border-radius:18px;background:var(--hv-surface);text-align:left;min-width:0}.dzftl button.offen{background:var(--hv-alert);color:#2A0B05}.dzftl ha-icon{--mdc-icon-size:22px;color:var(--hv-ok)}.dzftl .offen ha-icon{color:inherit}.dzftl .weg ha-icon{color:var(--hv-faint)}.dzftl span{min-width:0}.dzftl b,.dzftl small{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.dzftl b{font-size:15px;font-weight:600}.dzftl small{font-size:13px;color:var(--hv-dim)}.dzftl .offen small{color:inherit}
.app:not(.narrow) .dzgitter .dzkams{display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr));gap:14px;flex:1 1 42%;min-height:120px}.app:not(.narrow) .dzgitter .dzcam{aspect-ratio:auto;height:100%}.app:not(.narrow) .dzgitter .dzkams[style*="--n:1"]{max-width:460px}
/* Große Monitore: Karten rechts in zwei Spalten, bis zu vier Kameras */
.w2 .dzh.d3>.dzseite:not(.links){width:var(--dzr)}.w2 .dzh.d3>.dzseite.dzzwei{width:calc(var(--dzr)*2 + 14px);flex-direction:row;align-items:flex-end}.w2 .dzseite.dzzwei>div{pointer-events:none}.w2 .dzseite.dzzwei>div>*{pointer-events:auto}.w2 .dzh.d3>.dzseite.links{width:var(--dzr)}
.w2 .dzh.d3>.dzkams{display:grid;grid-template-columns:repeat(2,300px)}.w2 .dzh.d3>.dzkams[style*="--n:1"]{grid-template-columns:300px}.w2 .dzh.d3>.dzkams .dzcam{width:auto}
.w2 .dzet .dzzwei .dzsoll .rgd{width:210px}.w2 .dzet .dzzwei .dzkb{flex:0 1 auto}.w2 .dzzwei .dzkbl{grid-auto-rows:minmax(34px,46px);align-content:start}
/* Niedrige Bildschirme */
@media (max-height:700px){.app:not(.narrow) .dzh.dd.energie .dztag{display:none}.app:not(.narrow) .dzh.d3 .glass.dzklk{display:none}.app:not(.narrow) .dzet .rechts .dzsoll .rgd{width:150px}.app:not(.narrow) .dzh.d3>.dzseite .kurve{display:none}.app:not(.narrow) .dzseg button{padding:6px 2px}}
/* Hochkant (Tablet): Karten unter dem Bild */
.app.f-hoch .dzh>.dzkopf{flex-wrap:wrap}.app.f-hoch .dzh.klima>.dzkopf .dzunter{order:9;flex:1 0 100%}.app.f-hoch .dzh.d3.energie .dzunter,.app.f-hoch .dzh.d3.sicher .dzunter{display:none}.app.f-hoch .dzkbl.zwei,.app.f-hoch .dzgitter .dzkams{grid-template-columns:minmax(0,1fr)}.app.f-hoch .dzh.d3>.dzseite,.app.f-hoch .dzh.d3>.dzseite.links,.app.f-hoch .dzh.d3>.dzkams{position:static;width:auto;right:auto}.app.f-hoch .dzet .platz .dzleg{left:0;bottom:0}.app.f-hoch .dzet .rechts .dzklk{min-height:180px}
/* Handy */
.narrow .dzseite,.narrow .dzkams{display:flex;flex-direction:column;gap:10px}.narrow .dzet .platz .dzleg{position:static;font-size:13px;gap:12px}.narrow .dzgitter .dzkams{order:9}.app.narrow.f-breit .dzkams{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr))}
.app.narrow .dzet .glass.dzsoll{order:1}.narrow .dzet .rechts .dzklk{order:3}.app.narrow .dzh .glass.dzklk{min-height:170px}
.app.narrow .dzgitter .glass.eflow{padding:10px 8px}.app.narrow .dzgitter .eflow .efwrap{height:310px;flex:none}.app.narrow .dzgitter .eflow .efwrap.tall{height:400px}
.narrow .dzkbl.zwei{grid-template-columns:minmax(0,1fr)}.narrow .dzkbl{overflow:visible}.app.narrow .dzgitter .dzsoll{order:1}.narrow .dzftl{grid-template-columns:repeat(2,minmax(0,1fr))}
.app.narrow .dzpille .dzn{height:36px;font-size:15px}
`);

const norm = (s) => String(s || "").toLowerCase().replace(/[^a-z0-9äöüß]+/g, " ").trim();
const enthaelt = (a, b) => !!(a && b && (` ${a} `.includes(` ${b} `) || ` ${b} `.includes(` ${a} `)));
const grad = (v) => (v === null ? "–" : `${NF1.format(v)}°`);
const zeile = (f, ic, t, w, sub = "") => `<div class="z" style="--f:${f}">${icon(ic)}<span>${esc(t)}${sub ? ` <small>${esc(sub)}</small>` : ""}</span><b>${esc(w)}</b></div>`;
/** Kopfzeile; am Handy ohne das Feld rechts, was dort stünde, zeigen die Karten darunter */
const kopf = (p, titel, unter, rechts = "") => `<header class="dzkopf">${menuKnopf()}<h1>${titel}</h1><div class="dzunter">${unter}</div><span class="sp"></span>${p._isNarrow ? "" : warnHTML() + rechts}</header>`;
/** Am Handy steht die Warnung unter Kopf und Bild */
const warnEng = (p) => (p._isNarrow ? warnHTML() : "");
const ort = (x, a) => `left:${((x.x / a.w) * 100).toFixed(2)}%;top:${((x.y / a.h) * 100).toFixed(2)}%`;
const viele = (p) => (p._wallIsOn() ? "" : " viele");
/** Ansicht für dieses Gerät: am Handy zuerst „handy“, sonst die der Seite */
const sicht = (p, name, ersatz) => aussenWahl(p, name, ...ersatz).find((k) => ansicht(p._layout, k));

/** Seite zusammensetzen: neues Design oben, bisherige Seite darunter; oben() liefert die Bühne. */
function seite(p, name, titel, bisher, da, oben) {
  const d = designOf(p);
  if (!d || !da) return bisher(name);
  grundStil();
  useCss(STIL);
  return `${wartet(p, d) ? leer(p, name) : oben(d === "haus3d")}<div class="dzrest">${bisher(titel)}</div>`;
}

/* ================================ Klima ================================ */
const klimaRaeume = (p) => climRooms(p._model);
/** Tippen auf einen Raum: mit Thermostat an den Drehregler, sonst zur Raumseite */
const raumTipp = (p, a) => (sollRaeume(p).length > 1 && sollRaeume(p).some((x) => x.a.id === a.id) ? `data-act="dz-soll" data-v="${esc(a.id)}"` : `data-act="go" data-to="raum/${esc(a.id)}"`);
const istWahl = (p, a) => { const x = sollRaum(p); return !!x && x.a.id === a.id; };
const klimaUnter = '<div data-u="dzkk"></div>';
const legende = () => `<div class="dzleg"><span style="--f:#63c7ff">kühler als Soll</span><span style="--f:#4fd18b">passt</span><span style="--f:#ff8a3d">wärmer</span></div>`;
const kurveKarte = () => '<section class="glass dzk dzklk"><h2><span class="fa in" style="--f:var(--hv-heat)"></span><span class="fa au" style="--f:var(--hv-cool)" hidden>Außen</span><small>24 h</small></h2><div class="dzklv" data-u="dzklv"></div></section>';
const luftKarte = (p) => (luftZeilen(p).length ? '<section class="glass dzk"><div class="dzzl" style="margin:0" data-u="dzluft"></div></section>' : "");

/** Karte „Räume“: Balken je Raum mit Strich fürs Soll; ab 8 Räumen zweispaltig, wenn der Platz reicht (breit) */
function raeumeKarte(p, breit) {
  const l = klimaRaeume(p);
  const balken = l.map((a) => `<button class="dzkbz${istWahl(p, a) ? " wahl" : ""}" data-area="${esc(a.id)}" ${raumTipp(p, a)}><span>${esc(a.name)}</span><span class="bahn"><i></i><u hidden></u></span><b></b></button>`).join("");
  return `<section class="glass dzk dzkb" data-u="dzkb"><h2>Räume<small>Strich = Solltemperatur</small></h2><div class="dzkbl${breit && l.length > 7 ? " zwei" : ""}">${balken}</div></section>`;
}
const speicherKarte = (p) => (p._model.heizung && p._model.heizung.tank.length ? '<section class="glass dzk dzsp" data-u="dzsp"></section>' : "");
function klima3d(p, haus) {
  const G = gross(p), e = etageVon(p, haus, false), key = `etage:${e.id}`, tabs = etagenHTML(haus, e), da = new Set(klimaRaeume(p).map((a) => a.id));
  const flaechen = e.raeume.flatMap((r) => { const b = raumBereich(p._layout, r.id); return da.has(b) ? r.flaechen.map((f) => `<polygon data-area="${esc(b)}" points="${f.map((x) => x.map((v) => v.toFixed(1)).join(",")).join(" ")}"/>`) : []; }).join("");
  const schild = (a, stil) => (da.has(a.id) ? `<div class="dzr dzkt${istWahl(p, a) ? " wahl" : ""}" data-u="dzkt" data-area="${esc(a.id)}" data-long="raum" role="button" tabindex="0" ${raumTipp(p, a)} style="${stil}"><span>${esc(a.name)}</span><b></b><i class="auf" hidden title="Fenster oder Tür offen"></i></div>` : "");
  const bild = buehneHTML(p, key, { schilder: true, raum: schild, unter: `<svg class="dzwaerme dzboden${e.boden ? " boden" : ""}" data-u="dzwaerme" viewBox="0 0 ${e.w} ${e.h}" preserveAspectRatio="none" aria-hidden="true">${flaechen}</svg>` });
  return `<section class="dzh d3 klima${viele(p)}">${kopf(p, "Klima", klimaUnter, tabs)}${warnEng(p)}
    <div class="dzet"><div class="platz">${bild}${legende()}</div>${p._isNarrow ? tabs : ""}${spalten(p, sollHTML(p) + luftKarte(p) + (G ? speicherKarte(p) : ""), (G ? raeumeKarte(p, false) : "") + kurveKarte(), "rechts")}</div>${mehrHTML(p)}</section>`;
}
function klimaDunkel(p) {
  return `<section class="dzh dd klima">${kopf(p, "Klima", klimaUnter)}${warnEng(p)}
    <div class="dzgitter"><div>${raeumeKarte(p, true)}${kurveKarte()}</div>
    <div>${sollHTML(p)}${luftKarte(p)}${speicherKarte(p)}</div></div>${mehrHTML(p)}</section>`;
}
/** Seite Klima; bisher(titel) baut die bisherige Seite. */
const klimaSeite = (p, bisher) => seite(p, "Klima", "Räume und Verläufe", bisher, klimaRaeume(p).length > 0, (d3) => {
  const haus = d3 ? paketHaus(p._layout) : null;
  return haus && haus.etagen.length ? klima3d(p, haus) : klimaDunkel(p);
});

const raumLage = (p, a) => { const t = num(p._hass.states[a.tempId]), soll = roomTarget(p._hass, a); return { t, soll, dev: tempDev(t, soll) }; };
function updateKlimaKopf(el, p) {
  const h = p._hass, t = klimaRaeume(p).map((a) => num(h.states[a.tempId])).filter((v) => v !== null), aus = outdoorTemp(h, p._model, p._layout);
  const innen = t.length ? `innen im Schnitt ${grad(t.reduce((s, v) => s + v, 0) / t.length)}` : "";
  setText(el, null, [aus === null ? "" : `Draußen ${grad(aus)}`, innen].filter(Boolean).join(", ").replace(/^i/, "I"));
}
function updateKlimaSchild(el, p) {
  const a = p._model.areas.get(el.dataset.area);
  if (!a) return;
  const { t, soll, dev } = raumLage(p, a), auf = a.contacts.some((e) => isOn(p._hass.states[e]));
  el.style.setProperty("--f", dev ? dev.col : "var(--hv-dim)");
  setHtml(el.querySelector("b"), `${grad(t)}${dev && soll !== null && Math.abs(dev.d) >= 0.1 ? `<i>${dev.d > 0 ? "+" : "−"}${NF1.format(Math.abs(dev.d))}</i>` : ""}`);
  setHidden(el.querySelector(".auf"), !auf);
  el.setAttribute("aria-label", `${a.name}, ${grad(t)}${soll === null ? "" : `, Soll ${grad(soll)}`}${auf ? ", Fenster oder Tür offen" : ""}`);
}
function updateWaerme(el, p) {
  setzeBoden(p, el, el.closest(".dzst").dataset.ansicht);
  el.querySelectorAll("polygon").forEach((x) => { const a = p._model.areas.get(x.dataset.area), d = a && raumLage(p, a).dev; x.style.fill = d ? d.col : "transparent"; });
}
const LO = 15, HI = 26, skala = (v) => Math.min(100, Math.max(2, ((v - LO) / (HI - LO)) * 100));
function updateBalken(el, p) {
  el.querySelectorAll(".dzkbz").forEach((z) => {
    const a = p._model.areas.get(z.dataset.area);
    if (!a) return;
    const { t, soll, dev } = raumLage(p, a), u = z.querySelector("u");
    z.style.setProperty("--f", dev ? dev.col : "transparent");
    z.querySelector(".bahn i").style.width = t === null ? "0" : `${skala(t).toFixed(1)}%`;
    setHidden(u, soll === null);
    if (soll !== null) u.style.left = `${skala(soll).toFixed(1)}%`;
    setText(z, ":scope > b", grad(t));
    z.title = soll === null ? a.name : `${a.name}: Soll ${grad(soll)}`;
  });
}
/** Höchstens vier Zeilen: Feuchte, Lüftung, Vorlauf und die schlechteste Luft (CO₂/VOC) */
function luftZeilen(p) {
  const h = p._hass, m = p._model, out = [], f = humRooms(m).map((a) => num(h.states[a.humId])).filter((v) => v !== null);
  if (f.length) out.push(zeile("var(--hv-cool)", "mdi:water-percent", "Luftfeuchte", `${NF0.format(f.reduce((s, v) => s + v, 0) / f.length)} %`));
  if (m.lueftung) {
    const M = ventMode(h, m.lueftung, p._layout), pct = ventPct(h, m.lueftung);
    if (M.cur || pct !== null) out.push(zeile("var(--hv-ok)", "mdi:fan", "Lüftung", M.cur ? LV_MODES[M.cur] || M.cur : `${NF0.format(pct)} %`, M.cur && pct !== null ? `${NF0.format(pct)} %` : ""));
  }
  const H = m.heizung, vl = H ? num(h.states[H.ist]) ?? num(h.states[H.soll]) : null;
  if (vl !== null) out.push(zeile("var(--hv-heat)", "mdi:thermometer-water", "Vorlauf", grad(vl)));
  const C = airCfg(p._layout), luft = C.enabled === false ? [] : airRooms(m).map((a) => [a, roomAir(h, a, C)]).filter(([, x]) => x.txt).sort((x, y) => (y[1].lvl ?? -1) - (x[1].lvl ?? -1) || (y[1].co2 ?? 0) - (x[1].co2 ?? 0));
  if (luft.length) out.push(zeile(["var(--hv-ok)", "var(--hv-warm)", "var(--hv-alert)"][luft[0][1].lvl] || "var(--hv-dim)", "mdi:molecule-co2", luft[0][0].name, luft[0][1].txt));
  return out;
}
const updateLuft = (el, p) => setHtml(el, luftZeilen(p).join(""));
function luftWatch(el, p) {
  const m = p._model, H = m.heizung;
  return [...humRooms(m).map((a) => a.humId), ...ventWatch(m.lueftung), ...(H ? [H.ist, H.soll] : []), ...airRooms(m).flatMap((a) => [a.co2Id, a.vocId])].filter(Boolean);
}
/** Verlauf der letzten 24 Stunden: Raum am Drehregler (sonst der erste) und Außentemperatur */
const kurvenRaum = (p) => { const x = sollRaum(p), l = klimaRaeume(p); return (x && l.find((a) => a.id === x.a.id)) || l[0]; };
function updateKlimaKurve(el, p) {
  const h = p._hass, a = kurvenRaum(p), karte = el.closest(".dzklk"), aId = outdoorTempId(h, p._model, p._layout);
  if (!a) return;
  setText(karte, ".fa.in", a.name);
  if (climLoad(p)) return;
  const jetzt = Date.now(), von = jetzt - 86400000, reihe = (e) => (e && trendSeries(h, e) || []).filter((x) => x[0] >= von), I = reihe(a.tempId), A = reihe(aId);
  setHidden(karte.querySelector(".fa.au"), !A.length);
  const w = I.concat(A).map((x) => x[1]).filter(Number.isFinite);
  if (!w.length) { setHtml(el, ""); return; }
  const lo = Math.min(...w) - 1, hi = Math.max(...w) + 1, x = (t) => ((t - von) / 86400000) * 1000, y = (v) => 97 - ((v - lo) / (hi - lo)) * 94;
  const s = new Date(von); s.setMinutes(0, 0, 0); const marken = [];
  for (let t = s.getTime() + 3600000; t < jetzt; t += 3600000) { const st = new Date(t).getHours(), l = x(t) / 10; if (st % 6 === 0 && l > 3 && l < 97) marken.push(`<span style="left:${l.toFixed(1)}%">${st}</span>`); }
  setHtml(el, `<svg viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true"><line x1="0" x2="1000" y1="99" y2="99"/><path class="au" d="${trendPath(A, x, y)}"/><path class="in" d="${trendPath(I, x, y)}"/></svg><div class="achse">${marken.join("")}</div>`);
}
/** Warmwasser: Temperaturen oben und unten als Verlauf im Speicher */
const waerme = (t) => (t === null ? "var(--hv-surface-2)" : `hsl(${Math.round(210 - Math.min(1, Math.max(0, (t - 20) / 45)) * 195)} 80% 62%)`);
function updateSpeicher(el, p) {
  const v = p._model.heizung.tank.map((e) => num(p._hass.states[e])), o = v[0], u = v.length > 1 ? v[1] : o;
  setHtml(el, `<div class="fass" style="--o:${waerme(o)};--u:${waerme(u)}"><i></i></div><div><small>Warmwasser</small><b>${grad(o)}</b>${v.length > 1 ? `<small>unten ${grad(u)}</small>` : ""}</div>`);
}

/* =============================== Energie =============================== */
const energieUnter = '<div data-u="dzel"></div>';
const netzPille = (c) => (c.grid ? '<div class="dzpille"><span class="dzn" data-u="dznetz"></span></div>' : "");
const heuteKarte = (p, art) => `<section class="glass dzk dzheute${art === "balken" ? " rest" : ""}" data-u="dzheute" data-art="${art}"><h2>Heute</h2></section>`;
const preisKarte = (p) => (p._model.price && p._model.price.sensor ? '<section class="glass dzk dzpreis" data-u="dzpreis"><h2>Strompreis<small></small></h2><div class="enpbars" hidden><div class="enpb"></div><div class="enpx"></div></div><p></p></section>' : "");

/** Stellen im Bild mit ihren Daten: [{k, art, x, y, ic, name, i}]; i = PV-Anlage (−1 = Summe) */
function energiePunkte(p, key) {
  const a = ansicht(p._layout, key), c = p._model.energy, P = a.punkte || [], out = [], pvs = P.filter((x) => x.art === "pv");
  const eine = (art, ic, k = art) => { const x = P.find((q) => q.art === art); if (x) out.push({ ...x, k, ic }); };
  if (c.pvs.length) {
    // Anlage zum Punkt: gleicher Name, sonst bei gleicher Anzahl nach der Reihe, sonst die Summe am ersten Punkt
    const nach = pvs.map((x) => c.pvs.findIndex((v) => enthaelt(norm(v.name), norm(x.name))));
    const Z = c.pvs.length > 1 && nach.some((i) => i >= 0) && new Set(nach).size === nach.length ? nach : c.pvs.length > 1 && c.pvs.length === pvs.length ? pvs.map((_, i) => i) : null;
    pvs.forEach((x, i) => { if (Z ? Z[i] >= 0 : i === 0) out.push({ ...x, k: `pv${i}`, ic: "mdi:solar-power-variant", i: Z ? Z[i] : -1 }); });
  }
  if (c.bats.length) eine("akku", "mdi:battery-high");
  eine("haus", "mdi:home-lightning-bolt-outline");
  if ((p._model.tech || {}).wb) eine("wallbox", "mdi:ev-station", "wb");
  if (p._model.heizung && p._model.heizung.tank.length) eine("speicher", "mdi:water-boiler");
  return { a, l: out };
}
function flussHTML(p, key) {
  const { a, l } = energiePunkte(p, key), haus = l.find((x) => x.k === "haus");
  const bogen = (x) => { const mx = (x.x + haus.x) / 2, my = (x.y + haus.y) / 2, dx = haus.x - x.x, dy = haus.y - x.y; return `M${x.x} ${x.y}Q${(mx + dy * 0.16).toFixed(1)} ${(my - dx * 0.16).toFixed(1)} ${haus.x} ${haus.y}`; };
  const farbe = { pv: "var(--hv-warm)", akku: "var(--hv-ok)", wallbox: "#8CC8FF" };
  const linien = haus ? l.filter((x) => farbe[x.art]).map((x) => { const d = bogen(x); return `<path class="b" d="${d}"/><path class="f aus" data-k="${x.k}" style="--f:${farbe[x.art]}" d="${d}"/>`; }).join("") : "";
  const schild = (x) => {
    const eid = x.k === "akku" ? p._model.energy.bats[0].soc || p._model.energy.bats[0].e : x.art === "pv" ? p._model.energy.pvs[Math.max(0, x.i)].e : x.k === "wb" ? p._model.tech.wb.power : x.art === "speicher" ? p._model.heizung.tank[0] : p._model.energy.house || p._model.energy.grid || "";
    return `<button class="dzl ${x.k === "wb" ? "wb" : x.art}" data-k="${x.k}" data-art="${x.art}" data-i="${x.i ?? -1}" ${eid ? `data-act="more" data-eid="${esc(eid)}"` : ""} style="${ort(x, a)}">${icon(x.ic)}<span><b></b><small></small></span></button>`;
  };
  return `<div class="dzep" data-u="dzep"><svg viewBox="0 0 ${a.w} ${a.h}" preserveAspectRatio="none" aria-hidden="true">${linien}</svg>${l.map(schild).join("")}</div>`;
}
function energie3d(p, key) {
  const c = p._model.energy, eng = p._isNarrow;
  return `<section class="dzh d3 ueber energie${viele(p)}">${kopf(p, "Energie", energieUnter, netzPille(c))}<div class="dzbild">${buehneHTML(p, key, { schilder: true, raum: () => "", dazu: flussHTML(p, key) })}</div>
    ${warnEng(p)}${eng ? `<section class="glass dzk dzen" data-u="dzen" aria-label="Energie"></section>` : ""}${spalten(p, gross(p) ? heuteKarte(p, "einzeln") : "", heuteKarte(p, "kurve") + preisKarte(p), "dzseite")}${mehrHTML(p)}</section>`;
}
function energieDunkel(p) {
  const c = p._model.energy;
  return `<section class="dzh dd energie">${kopf(p, "Energie", energieUnter, netzPille(c))}${warnEng(p)}
    <div class="dzgitter"><div>${energyFlowHTML(c)}<section class="glass dzk dztag" data-u="dztag"></section></div><div>${heuteKarte(p, "balken")}${preisKarte(p)}</div></div>${mehrHTML(p)}</section>`;
}
/** Seite Energie */
const energieSeite = (p, bisher) => seite(p, "Energie", "Energie im Detail", bisher, !!p._model.energy, (d3) => {
  const key = d3 ? sicht(p, "energie", ["wand"]) : "";
  return key ? energie3d(p, key) : energieDunkel(p);
});

function updateEnergieKopf(el, p) { const E = energieLage(p._hass, p._model.energy); setText(el, null, [E.titel, E.sub].filter(Boolean).join(/^mit /.test(E.sub) ? " " : ", ")); }
function updateNetz(el, p) {
  const g = energyNow(p._hass, p._model.energy).grid, raus = g !== null && g < -STILL_W, rein = g !== null && g > STILL_W;
  el.style.setProperty("--f", rein ? "#B9A4FF" : "var(--hv-ok)");
  setHtml(el, `${icon(raus ? "mdi:transmission-tower-export" : rein ? "mdi:transmission-tower-import" : "mdi:transmission-tower")}<span>${g === null ? "Netz –" : raus ? `Ins Netz ${kwTxt(-g)}` : rein ? `Aus dem Netz ${kwTxt(g)}` : "Ohne Netzstrom"}</span>`);
}
const fahrzeugAmKabel = (p, el) => { const st = el.closest(".dzst"), a = st && ansicht(p._layout, st.dataset.ansicht); return !!a && (a.autos || []).some((x) => autoStand(p, x).sub); };
function updateFluss(el, p) {
  const h = p._hass, c = p._model.energy, F = energyNow(h, c), soc = energieLage(h, c).soc, fl = {};
  el.querySelectorAll(".dzl").forEach((s) => {
    const { k, art } = s.dataset, i = +s.dataset.i;
    let t = "", u = "", weg = false;
    if (art === "pv") { const w = i < 0 ? F.pv : F.pvs[i], an = (w || 0) > 5; t = w === null ? "PV" : an ? kwTxt(w) : "PV ruht"; u = i < 0 ? (c.pvs.length > 1 ? "alle Anlagen" : "") : c.pvs[i].name || `PV ${i + 1}`; fl[k] = w; }
    else if (k === "akku") { const b = F.bat; t = soc === null ? kwTxt(b === null ? null : Math.abs(b)) : `Akku ${NF0.format(soc)} %`; u = b === null || Math.abs(b) <= STILL_W ? "ruht" : `${b > 0 ? "lädt" : "entlädt"} mit ${kwTxt(Math.abs(b))}`; fl[k] = b === null ? null : -b; }
    else if (k === "haus") { t = kwTxt(F.home); u = "Verbrauch"; }
    else if (art === "speicher") { const v = p._model.heizung.tank.map((e) => num(h.states[e])); t = grad(v[0]); u = v.length > 1 ? `Warmwasser, unten ${grad(v[1])}` : "Warmwasser"; }
    else if (k === "wb") {
      const txt = ladeText(p); fl[k] = F.wb === null ? null : -F.wb;
      // Steht das Auto mit seinem Schild da, sagt das schon, was die Wallbox macht
      weg = !txt || fahrzeugAmKabel(p, el); t = "Wallbox"; u = txt;
    }
    setHidden(s, weg); setText(s, "b", t); setText(s, "small", u);
  });
  el.querySelectorAll(".f").forEach((l) => { const w = fl[l.dataset.k], an = !!w && Math.abs(w) > STILL_W; l.classList.toggle("aus", !an); l.classList.toggle("rev", an && w < 0); });
}
const PV_FARBE = ["var(--hv-warm)", "#FF9D66", "#FFE7B0"];
/** Karte „Heute“ („einzeln“: am großen Monitor daneben dasselbe in Balken): neben dem Hausbild mit Kurve, im Design „Dunkel“ als Balken je Anlage mit Kosten und Grundlast */
function updateHeute(el, p) {
  const c = p._model.energy, T = energyToday(el, p), D = T ? T.day : {}, K = T ? energyCost(p) : null, da = (v) => (T && v !== null && v !== undefined ? kwhTxt(v) : "–");
  const autark = `<h2>Heute${T && D.autark !== null ? `<small>${NF0.format(D.autark * 100)} % eigener Strom</small>` : ""}</h2>`;
  if (el.dataset.art === "kurve") {
    const w = (t, v) => `<div><small>${t}</small><b>${esc(v).replace(/ (\S+)$/, "<i>$1</i>")}</b></div>`;
    setHtml(el, `${autark}<div class="w3">${c.pvs.length ? w("Erzeugt", da(D.pv)) : ""}${w("Verbraucht", da(D.use))}${K ? w("Kosten", eurTxt(K.cost)) : ""}</div><div class="dztag kurve">${tagKurve(T)}</div>`);
    return;
  }
  const W = p._layout.show_trends === false ? null : ewData(p._hass, () => { if (el.isConnected) updateHeute(el, p); }), recent = W && W.base ? W.base.recent : null;
  const teile = c.pvs.length > 1 && T && D.pvs.length === c.pvs.length ? c.pvs.map((x, i) => [x.name || `PV ${i + 1}`, D.pvs[i], PV_FARBE[i]]) : c.pvs.length ? [["Solar", D.pv, PV_FARBE[0]]] : [];
  const alle = [...teile, ["Verbrauch", D.use, "#7DB7FF"]], max = Math.max(1, ...alle.map((x) => x[1] || 0));
  setHtml(el, `${el.dataset.art === "einzeln" ? "<h2>Im Einzelnen</h2>" : autark}${alle.map(([t, v, f]) => `<div class="bz" style="--f:${f}"><span>${esc(t)}<b>${da(v)}</b></span><span class="bahn"><i style="width:${(((v || 0) / max) * 100).toFixed(1)}%"></i></span></div>`).join("")}
    <div class="dzzl">${K ? zeile("#B9A4FF", "mdi:currency-eur", "Kosten", eurTxt(K.cost)) + (K.saved > 0.005 ? zeile("var(--hv-ok)", "mdi:piggy-bank-outline", "Gespart", eurTxt(K.saved)) : "") : ""}${Number.isFinite(recent) ? zeile("var(--hv-dim)", "mdi:sleep", "Grundlast", `${NF0.format(recent)} W`) : ""}</div>`);
}
function updatePreis(el, p) {
  const info = priceInfo(p._hass, p._model.price);
  setHtml(el.querySelector("h2 small"), `<b class="${esc(info.level || "")}">${ctTxt(info.cur)}</b>`);
  drawBars(el.querySelector(".enpbars"), info, Date.now());
  setHtml(el.querySelector("p"), info.best ? `Am günstigsten: <b>${esc(windowTxt(info.best))}</b>` : "");
}

/* ============================== Sicherheit ============================== */
const TOR_DC = new Set(["garage", "garage_door", "gate"]);
const schloesser = (p) => p._model.visibleAreas.flatMap((a) => (a.groups.lock || []));
const kontakte = (p) => p._model.visibleAreas.flatMap((a) => a.contacts.map((e) => ({ a, e })));
const kameras = (p) => { const h = p._hass, l = protectCams(h); return l.length ? l : oneCamPerDevice(h, p._model.visibleAreas.flatMap((a) => a.groups.camera || [])); };
const tore = (p) => p._model.visibleAreas.flatMap((a) => a.covers.filter((e) => TOR_DC.has(dc(p._hass.states[e]))).map((e) => ({ a, e })));
const hatSicherheit = (p) => !!(anMain(p._hass) || p._model.agg.contacts.length || schloesser(p).length || kameras(p).length);
/** Schloss: offen heißt nicht verriegelt; Tor (cover): offen, solange es nicht zu ist */
function istOffen(st) {
  if (!st || ["unavailable", "unknown"].includes(st.state)) return null;
  const d = st.entity_id.split(".")[0];
  return d === "lock" ? st.state !== "locked" : d === "cover" ? st.state !== "closed" : isOn(st);
}

/** Entitäten zu einem Punkt des Hauspakets: über den Raum und die Art, ohne Raum oder ohne Treffer über den Namen */
function punktEntitaeten(p, x) {
  const h = p._hass, b = x.raum ? p._model.areas.get(raumBereich(p._layout, x.raum)) : null, art = (e) => dc(h.states[e]), n = norm(x.name);
  const passt = { fenster: (e) => ["window", "opening"].includes(art(e)), tuer: (e) => ["door", "opening"].includes(art(e)), tor: (e) => TOR_DC.has(art(e)) }[x.art];
  if (b) {
    const k = [...b.contacts, ...(x.art === "tor" ? b.covers : [])], l = k.filter(passt);
    if (l.length || x.art !== "tor") return l.length ? l : b.contacts;
  }
  if (!n && x.art !== "tor") return [];  // ohne Raum und Namen gehört der Punkt zu nichts, sonst passte jeder Kontakt
  const alle = [...kontakte(p).map((k) => k.e), ...tore(p).map((k) => k.e)], heisst = (e) => !!n && (enthaelt(norm(entName(h, e)), n) || norm(e.split(".")[1]).replace(/ /g, "").includes(n.replace(/ /g, "").replace(/ä/g, "a").replace(/ö/g, "o").replace(/ü/g, "u")));
  const l = alle.filter(heisst);
  if (!l.length && x.art === "tuer") return schloesser(p).filter(heisst);
  return l.length || x.art !== "tor" ? l : alle.filter(passt);
}
function kameraZu(p, x, i, n) {
  const l = kameras(p), h = p._hass, name = norm(x.name);
  return (name && l.find((e) => enthaelt(norm(entName(h, e)), name) || norm(e.split(".")[1]).includes(name))) || (l.length === n ? l[i] : "");
}
const PT_IC = { fenster: "mdi:window-open-variant", tuer: "mdi:door-open", tor: "mdi:garage-open-variant" };
function sicherPunkte(p, key) {
  const a = ansicht(p._layout, key), kam = a.punkte.filter((x) => x.art === "kamera");
  return a.punkte.map((x) => {
    if (x.art === "kamera") {
      const e = kameraZu(p, x, kam.indexOf(x), kam.length), pv = pvPanel(p._hass);
      return `<button class="dzpt kam" ${pv ? `data-act="link" data-path="${esc(pvPath("live", e || ""))}"` : e ? `data-act="more" data-eid="${esc(e)}"` : ""} title="Kamera ${esc(x.name)}" aria-label="Kamera ${esc(x.name)}" style="${ort(x, a)}">${icon("mdi:cctv")}</button>`;
    }
    if (!PT_IC[x.art]) return "";
    const l = punktEntitaeten(p, x);
    return l.length ? `<button class="dzpt" data-u="dzpt" data-eids="${esc(l.join(","))}" data-name="${esc(x.name)}" data-act="more" data-eid="${esc(l[0])}" style="${ort(x, a)}">${icon(PT_IC[x.art])}<span>${esc(x.name)}</span></button>` : "";
  }).join("");
}
function kegelHTML(p, key) {
  const a = ansicht(p._layout, key), l = a.punkte.filter((x) => x.blick);
  return l.length ? `<svg class="dzkegel" viewBox="0 0 ${a.w} ${a.h}" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="dzkg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8CC8FF" stop-opacity=".5"/><stop offset="1" stop-color="#8CC8FF" stop-opacity=".08"/></linearGradient></defs>${l.map((x) => `<polygon points="${x.blick.map((q) => q.join(",")).join(" ")}"/>`).join("")}</svg>` : "";
}
function kamerasHTML(p, max) {
  const h = p._hass, pv = pvPanel(h), l = kameras(p).slice(0, max);
  return l.length ? `<div class="dzkams" style="--n:${l.length}">${l.map((e) => `<button class="dzcam" ${pv ? `data-act="link" data-path="${esc(pvPath("live", e))}"` : `data-act="more" data-eid="${esc(e)}"`}><img data-cam="${esc(e)}" alt="" loading="lazy"><span>${icon("mdi:cctv")}${esc(entName(h, e))}</span></button>`).join("")}</div>` : "";
}
const tuerPille = (p) => (kontakte(p).length || schloesser(p).length ? '<div class="dzpille"><span class="dzn" data-u="dztp"></span></div>' : "");
const anlageKarte = (p) => (anMain(p._hass) || (p._layout.house_mode || {}).enabled !== false ? '<section class="glass dzk dzan" data-u="dzan"></section>' : "");
const zuletztKarte = (p, n) => `<section class="glass dzk dzzu" data-u="dzzu" data-n="${p._isNarrow ? 3 : n}"><h2>Zuletzt</h2></section>`;
const sicherUnter = '<div data-u="dzsi"></div>';

function sicher3d(p, key) {
  return `<section class="dzh d3 ueber sicher${viele(p)}">${kopf(p, "Sicherheit", sicherUnter, tuerPille(p))}<div class="dzbild">${buehneHTML(p, key, { schilder: true, raum: () => "", unter: kegelHTML(p, key), dazu: sicherPunkte(p, key) })}</div>
    ${warnEng(p)}<div class="dzseite links">${anlageKarte(p)}${zuletztKarte(p, gross(p) ? 9 : 5)}</div>${kamerasHTML(p, gross(p) ? 4 : 2)}${mehrHTML(p)}</section>`;
}
function sicherDunkel(p) {
  const n = kontakte(p).length + tore(p).length + schloesser(p).length;
  return `<section class="dzh dd sicher">${kopf(p, "Sicherheit", sicherUnter, tuerPille(p))}${warnEng(p)}
    <div class="dzgitter sicher"><div>${anlageKarte(p)}${zuletztKarte(p, 9)}</div><div>${n ? '<section class="glass dzk dzft" data-u="dzft"><h2>Fenster und Türen<small></small></h2><div class="dzftl"></div></section>' : ""}${kamerasHTML(p, gross(p) ? 4 : 3)}</div></div>${mehrHTML(p)}</section>`;
}
/** Seite Sicherheit */
const sicherSeite = (p, bisher) => seite(p, "Sicherheit", "Alles zur Sicherheit", bisher, hatSicherheit(p), (d3) => {
  const key = d3 ? sicht(p, "sicherheit", []) : "";
  return key ? sicher3d(p, key) : sicherDunkel(p);
});

const sicherWatch = (el, p) => [...kontakte(p), ...tore(p)].map((x) => x.e).concat(schloesser(p));
const offene = (p) => [...new Set([...kontakte(p), ...tore(p)].filter((x) => istOffen(p._hass.states[x.e])).map((x) => x.e))];
function updateSicherKopf(el, p) {
  const auf = offene(p), k = kontakte(p).length + tore(p).length, f = auf.filter((e) => dc(p._hass.states[e]) === "window").length, t = auf.length - f;
  const s = p._isNarrow ? schlossTxt(p).txt : "";  // am Handy ohne die Pille rechts
  setText(el, null, [!k ? "" : auf.length ? `${[f ? `${f} Fenster` : "", t ? `${t} ${t === 1 ? "Tür" : "Türen"}` : ""].filter(Boolean).join(" und ")} offen` : "Alle Fenster und Türen zu", s].filter(Boolean).join(", "));
}
/** Schlösser in Worten: { auf: so viele nicht verriegelt, txt } */
function schlossTxt(p) {
  const s = schloesser(p), auf = s.filter((e) => istOffen(p._hass.states[e])).length, eins = s.length === 1;
  return { auf, txt: !s.length ? "" : auf ? `${eins ? "Schloss" : `${auf} von ${s.length} Schlössern`} offen` : `${eins ? "Schloss" : "Schlösser"} verriegelt` };
}
function updateTuerPille(el, p) {
  const S = schlossTxt(p), n = offene(p).length, offen = S.txt ? S.auf > 0 : n > 0;
  el.classList.toggle("offen", offen);
  setHtml(el, `${icon(S.txt ? (offen ? "mdi:lock-open-variant" : "mdi:lock") : offen ? "mdi:door-open" : "mdi:check-circle-outline")}<span>${S.txt || (offen ? `${n} offen` : "Alles zu")}</span>`);
}
function updatePunkt(el, p) {
  const l = el.dataset.eids.split(","), h = p._hass, auf = l.find((e) => istOffen(h.states[e])), weg = l.every((e) => istOffen(h.states[e]) === null);
  el.classList.toggle("offen", !!auf); el.classList.toggle("weg", weg);
  el.dataset.eid = auf || l[0];
  const t = `${el.dataset.name}: ${auf ? "offen" : weg ? "nicht erreichbar" : "zu"}`;
  el.title = t; el.setAttribute("aria-label", t);
}
/** Karte „Alarmanlage“: Zustand und Umschalter; ohne Alarmanlage der Hausmodus */
const AN_KURZ = { arm_home: "Zuhause", arm_night: "Nacht", arm_away: "Abwesend" };
function updateAnlageKarte(el, p) {
  const h = p._hass, eid = anMain(h);
  const seg = (l) => `<div class="dzseg" role="group">${l.map(([attr, ic, t, an]) => `<button ${attr} class="${an ? "an" : ""}" aria-pressed="${an}">${icon(ic)}<span>${t}</span></button>`).join("")}</div>`;
  if (!eid) {
    const m = curMode();
    setHtml(el, `<div class="st" style="--f:var(--hv-ok)"><span>${icon("mdi:home-account")}</span><div><b>${esc(MODE_NAME[m] || "")}</b><small>Hausmodus</small></div></div>${seg(HOUSE_MODES.map(([k, t, i]) => [`data-act="hm-set" data-mode="${k}"${k === "zuhause" ? "" : ' data-confirm="1"'}`, i, t, k === m]))}`);
    return;
  }
  const i = anInfo(h, eid), aus = i.s === "disarmed", unklar = ["unavailable", "unknown"].includes(i.s), f = i.s === "triggered" ? "#FF6B5B" : i.end || i.s === "arming" || i.s === "pending" ? "var(--hv-warm)" : aus || unklar ? "var(--hv-dim)" : "var(--hv-ok)";
  const seit = i.since && Date.now() / 1000 - i.since < 86400 ? `seit ${new Date(i.since * 1000).toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" })} Uhr` : "";
  const akt = (i.s === "arming" ? i.next || i.armMode : i.armMode || i.s).replace("armed_", "arm_");
  setHtml(el, `<div class="st" style="--f:${f}"><span>${icon(aus ? "mdi:shield-off-outline" : i.s === "triggered" ? "mdi:shield-alert" : "mdi:shield-check")}</span><div><b>${esc(i.txt)}</b><small>${esc(["Alarmanlage", seit].filter(Boolean).join(", "))}</small></div>${i.end ? `<span class="ancd" data-ancd="${i.end}" style="width:auto;background:none"></span>` : ""}</div>`
    + seg([[`data-act="an-set" data-eid="${esc(eid)}" data-action="disarm"`, "mdi:shield-off-outline", "Aus", aus], ...i.modes.filter(([k]) => AN_KURZ[k]).map(([k, , ic]) => [`data-act="an-set" data-eid="${esc(eid)}" data-action="${k}"`, ic, AN_KURZ[k], !aus && akt === k])]));
}
function updateZuletzt(el, p) {
  const l = zlNeueste(p._hass, +el.dataset.n, () => { if (el.isConnected) updateZuletzt(el, p); }, ["bewegung", "sauger"]);
  setHtml(el, `<h2>Zuletzt</h2>${l === null ? "<p>Lädt …</p>" : !l ? "<p>Zeitleiste nicht verfügbar.</p>" : l.length ? l.map((e) => `<div class="z"><time>${e.zeit}</time><span>${esc(e.title)}${e.sub ? `<small>${esc(e.sub)}</small>` : ""}</span></div>`).join("") : "<p>Nichts los.</p>"}`);
}
function updateFenster(el, p) {
  const h = p._hass, st = (e) => istOffen(h.states[e]), zahl = p._isNarrow ? 6 : 12;
  const l = [...tore(p), ...kontakte(p), ...p._model.visibleAreas.flatMap((a) => (a.groups.lock || []).map((e) => ({ a, e })))].map((x) => ({ ...x, o: st(x.e) })).sort((x, y) => (y.o === true) - (x.o === true) || (x.o === null) - (y.o === null));
  const max = Math.max(zahl, l.filter((x) => x.o).length), n = l.filter((x) => x.o && !x.e.startsWith("lock.")).length;
  const ic = ({ e, o }) => { const d = dc(h.states[e]); return e.startsWith("lock.") ? (o ? "mdi:lock-open-variant" : "mdi:lock") : TOR_DC.has(d) ? (o ? "mdi:garage-open-variant" : "mdi:garage-variant") : d === "door" ? (o ? "mdi:door-open" : "mdi:door-closed") : o ? "mdi:window-open-variant" : "mdi:window-closed-variant"; };
  setText(el, "h2 small", n ? `${n} offen` : "alles zu");
  setHtml(el.querySelector(".dzftl"), l.slice(0, max).map((x) => `<button class="${x.o ? "offen" : x.o === null ? "weg" : ""}" data-act="more" data-eid="${esc(x.e)}">${icon(ic(x))}<span><b>${esc(entName(h, x.e, x.a))}</b><small>${x.o === null ? "nicht erreichbar, " : x.o ? "offen, " : x.e.startsWith("lock.") ? "verriegelt, " : ""}${esc(x.a.name)}</small></span></button>`).join("")
    + (l.length > max ? `<button data-act="dz-runter">${icon("mdi:dots-horizontal")}<span><b>${l.length - max} weitere</b><small>alle zu</small></span></button>` : ""));
}

/* ---------- Bindungen (bindungen.js nimmt sie in UPD auf) ---------- */
const klimaWatch = (el, p) => klimaRaeume(p).flatMap((a) => [a.tempId, ...a.climates]);
const aussen = (p) => { const o = outdoorClim(p._hass, p._model); return [o.tId, o.wId, outdoorTempId(p._hass, p._model, p._layout)].filter(Boolean); };
const energie = (el, p) => energyWatch(p._model.energy);
const DF_UPD = {
  dzkk: { watch: (el, p) => [...klimaRaeume(p).map((a) => a.tempId), ...aussen(p)], run: updateKlimaKopf },
  dzkt: { watch: (el, p) => { const a = p._model.areas.get(el.dataset.area); return a ? [a.tempId, ...a.climates, ...a.contacts] : []; }, run: updateKlimaSchild },
  dzwaerme: { watch: klimaWatch, run: updateWaerme },
  dzkb: { watch: klimaWatch, run: updateBalken },
  dzluft: { watch: luftWatch, run: updateLuft },
  dzklv: { watch: (el, p) => { const a = kurvenRaum(p); return [a && a.tempId, ...aussen(p)].filter(Boolean); }, run: updateKlimaKurve },
  dzsp: { watch: (el, p) => heatSideWatch(p._model.heizung), run: updateSpeicher },
  dzel: { watch: energie, run: updateEnergieKopf },
  dznetz: { watch: energie, run: updateNetz },
  dzep: { watch: (el, p) => [...energie(el, p), ...autoWatch(p), ...heatSideWatch(p._model.heizung)], run: updateFluss },
  dzheute: { watch: energie, run: updateHeute },
  dzpreis: { watch: (el, p) => [p._model.price.sensor], run: updatePreis },
  dzsi: { watch: sicherWatch, run: updateSicherKopf },
  dztp: { watch: sicherWatch, run: updateTuerPille },
  dzpt: { watch: (el) => el.dataset.eids.split(","), run: updatePunkt },
  dzan: { watch: anWatch, run: updateAnlageKarte },
  dzzu: { watch: sicherWatch, run: updateZuletzt },
  dzft: { watch: sicherWatch, run: updateFenster },
};

/** Stile dieser Datei für Seiten, die Teile davon zeigen (Karte „Zuletzt“) */
const fachStil = () => useCss(STIL);

export { DF_UPD, energieSeite, fachStil, istOffen, klimaSeite, kontakte, punktEntitaeten, sicherSeite, zeile };
