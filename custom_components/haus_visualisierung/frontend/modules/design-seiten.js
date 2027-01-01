/* Haus Visualisierung – Seiten der neuen Designs („3D-Haus“, „Dunkel“): Übersicht und Licht; Klima, Energie und
 * Sicherheit stehen in design-fachseiten.js, Beschattung in design-rollos.js.
 * Jede Seite beginnt mit einer Bühne, die den Bildschirm füllt; darunter folgt beim Scrollen die bisherige Seite mit allen
 * weiteren Karten (panel-ansichten.js, panel-kompakt.js), es geht also nichts verloren. Ohne neues Design liefern
 * uebersichtSeite und lichtSeite nur die bisherige Seite.
 * 3D-Haus: Bild aus dem Hauspaket mit Schildern (buehne.js), am Handy das Bild oben und Knöpfe darunter. Fehlt dem Paket die
 * Ansicht, gilt der Aufbau von „Dunkel“. Dunkel: Karten mit Lichtsäulen, Tagesverlauf und Drehregler. */

import { dom, entName, esc, icon, NF0, NF1, num, setHidden, setHtml, setText } from "./grundlagen.js";
import { anBtnHTML, anMain } from "./alarmanlage.js";
import { ansicht, buehneHTML, buehneVorschau, ladeText, lichtAnzahl, raumLicht, raumSchild, setzeRaumLicht, zeigeTonnen } from "./buehne.js";
import { aussenWahl, designOf, formIst } from "./design.js";
import { istNotfall } from "./design-notfall.js";
import { felderHTML, pilleHTML } from "./design-personen.js";
import { tagKnopf, tagLeiste } from "./design-tag.js";
import { heuteHTML } from "./design-heute.js";
import { raeumeHTML } from "./design-raeume.js";
import { areaPath, energyNow, energyToday, energyWatch, kwhTxt, kwTxt } from "./energie.js";
import { checkOn } from "./gutenacht.js";
import { paketDa, paketHaus, paketLaden } from "./hauspaket.js";
import { roomTarget } from "./klima.js";
import { dsBtnHTML } from "./durchsage.js";
import { msCardHTML } from "./musik.js";
import { dialHTML, reglerAn, reglerSetzen, ringHTML, saeuleHTML } from "./regler.js";
import { energySoc } from "./solar.js";
import { trendPath } from "./verlauf.js";
import { evalAlerts } from "./warnungen.js";
import { termWatch } from "./termine.js";
import { weatherIdOf } from "./wetter.js";
import { defCss, useCss } from "./stile.js";

/** Breite des Inhaltsbereichs, ab der die Seiten zweispaltig werden (Klasse w2) */
const W2_AB = 1550;
const GLAS = "background:rgba(20,21,38,.62);box-shadow:inset 0 0 0 1px rgba(255,255,255,.13),0 18px 50px rgba(5,6,18,.35)";
const STIL = defCss("design-seiten", `
.main{--dz-pt:22px;--dz-px:28px}.dense .main{--dz-pt:14px;--dz-px:20px}.app.narrow .main{--dz-pt:14px;--dz-px:12px}
.wrap{display:flow-root}
/* Bühne: füllt den Bildschirm, darunter die bisherige Seite */
.dzh{position:relative;margin:calc(var(--dz-pt)*-1) calc(var(--dz-px)*-1) 22px;min-height:calc(100vh - var(--hv-top,0px));min-height:calc(100dvh - var(--hv-top,0px));display:flex;flex-direction:column;gap:14px;padding:22px 36px 22px;overflow:hidden}
.app:not(.narrow) .dzh{height:calc(100vh - var(--hv-top,0px));height:calc(100dvh - var(--hv-top,0px));min-height:600px}
.app.big:not(.narrow) .dzh{margin:calc(var(--dz-pt)/-1.15) calc(var(--dz-px)/-1.15) 22px;height:calc((100vh - var(--hv-top,0px))/1.15);height:calc((100dvh - var(--hv-top,0px))/1.15);min-height:520px}
.dzkopf{position:relative;z-index:3;display:flex;align-items:center;gap:12px 20px;min-height:58px}
.dzkopf .clock{font-size:76px;font-weight:300;letter-spacing:-4px;line-height:.95}.dzkopf .date{font-size:inherit;color:inherit;margin:0;white-space:nowrap}
.dzkopf h1{margin:0;font-size:46px;font-weight:500;letter-spacing:-2px;line-height:1}
.dzunter{font-size:18px;line-height:1.4;font-weight:500;min-width:0}.dzunter .clock{font-size:inherit;font-weight:inherit;letter-spacing:0;line-height:inherit}
.dzunter button{display:block;font-size:inherit;font-weight:inherit;text-align:left}
.dzkopf .sp{flex:1}
.dzpille{display:flex;align-items:center;gap:6px;min-height:52px;padding:0 10px;border-radius:99px;${GLAS}}
.dzpille .weather{display:flex;align-items:center;gap:8px;height:40px;padding:0 12px;font-size:17px;font-weight:500;background:none;border:0;border-radius:99px}.dzpille .weather ha-icon{--mdc-icon-size:24px;color:inherit}
.dzpille .anbtn,.dzpille .hmode{height:40px;background:none;border:0;font-size:17px;font-weight:500;padding:0 12px;color:inherit}.dzpille .anbtn ha-icon{--mdc-icon-size:22px;color:var(--hv-ok)}.dzpille .anbtn.s-triggered{background:var(--hv-alert)}
.dzwarn{display:flex;align-items:center;gap:10px;min-height:52px;padding:7px 20px 7px 16px;border-radius:99px;background:var(--hv-alert);color:#2A0B05;font-size:16px;font-weight:600;text-align:left;line-height:1.2;min-width:0}
.dzwarn[hidden]{display:none}.dzwarn.alarm{background:#E5484D;color:#fff}.dzwarn ha-icon{--mdc-icon-size:23px;flex:none}
.dzwarn span{min-width:0;overflow:hidden;text-overflow:ellipsis;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}.dzwarn i{font-style:normal;flex:none;padding:3px 9px;border-radius:99px;background:rgba(0,0,0,.16);font-size:14px}
.app .dzh .glass.dzk{padding:20px 22px;border-radius:28px;min-width:0}
.dzk h2{margin:0;font-size:17px;font-weight:600;display:flex;align-items:baseline;gap:10px}.dzk h2 small{margin-left:auto;font-size:15px;font-weight:400;color:var(--hv-dim)}
.dzmehr{position:absolute;z-index:3;left:50%;bottom:6px;transform:translateX(-50%);width:56px;height:34px;display:grid;place-items:center;color:var(--hv-dim);border-radius:99px}
/* 3D-Haus: Bild hinter allem */
.dzh.d3 .glass,.dzh.d3 .dzpille{background:rgba(20,21,38,.52)}
.app.blur .dzh.d3 .dzk,.app.blur .dzh.d3 .dzpille{-webkit-backdrop-filter:blur(28px) saturate(1.5);backdrop-filter:blur(28px) saturate(1.5)}
.dzbild{position:absolute;inset:0;container-type:size;display:grid;place-items:center;overflow:hidden}
.dzbild::after{content:"";position:absolute;left:0;right:0;top:0;height:190px;background:linear-gradient(rgba(21,22,42,.5),rgba(21,22,42,0));pointer-events:none}
/* Passt das Bild nicht in der Breite, rückt es so weit nach links, dass das äußerste Schild (--rx, Anteil am Bild) zu sehen ist */
.dzbild .dzst{--W:max(100cqw,100cqh*var(--ar));width:var(--W);margin-left:calc(-1*clamp(0px,var(--rx,0)*var(--W) + 132px - 100cqw,var(--W) - 100cqw));flex:none}
.dzen{width:300px}.app:not(.narrow) .dzh.d3 .dzen{position:absolute;left:36px;bottom:112px;z-index:2}
.dzen .oben{display:flex;align-items:center;gap:16px}.dzen .rgr{width:94px;flex:none}.dzen .rgr small{display:none}.dzen .oben b.t{display:block;font-size:19px;font-weight:600;line-height:1.25}.dzen .oben .u{display:block;margin-top:4px;font-size:16px;color:var(--hv-dim)}.dzen .u:empty{display:none}
.dzen .zeilen{margin-top:16px;display:flex;flex-direction:column;gap:7px}.dzen .z{display:flex;align-items:center;gap:12px;font-size:17px;min-height:30px}.dzen .z ha-icon{--mdc-icon-size:21px}.dzen .z b{margin-left:auto;font-weight:600;font-variant-numeric:tabular-nums}
.dzschnell{display:flex;border-radius:99px;padding:6px;${GLAS}}.dzschnell button{display:flex;align-items:center;gap:9px;height:52px;padding:0 20px 0 16px;border-radius:99px;font-size:17px;font-weight:500;white-space:nowrap}.dzschnell button:hover{background:var(--hv-surface-2)}.dzschnell ha-icon{--mdc-icon-size:22px}
.app:not(.narrow) .dzh.d3>.dzschnell{position:absolute;right:36px;bottom:22px;z-index:2}
.app:not(.narrow) .dzh.d3.viele>.dzschnell{bottom:96px}
/* Lichtsäulen */
.dzs{display:grid;grid-template-columns:repeat(auto-fit,minmax(var(--sb,56px),1fr));grid-auto-rows:minmax(0,1fr);gap:14px 12px;flex:1;min-height:0;margin-top:14px}.licht.dd .dzs{--sb:92px}
.dzs .rgs{display:flex;flex-direction:column;min-height:0}.dzs .saeule{flex:1 1 auto;height:auto;min-height:84px}
.dzs .rgs small{font-size:14px}.dzs .rgs b,.dzs .rgs small{flex:none}
/* Dunkel: Karten in zwei Spalten */
.dzh.dd{padding:22px 28px 26px 20px}
.dzh.dd .dzunter{font-weight:400;color:var(--hv-dim);font-size:16px}
.dzgitter{flex:1;min-height:0;display:grid;grid-template-columns:minmax(0,1fr) minmax(270px,318px);gap:14px}
.dzgitter>div{display:flex;flex-direction:column;gap:14px;min-width:0;min-height:0}
.dzgitter .dzk{display:flex;flex-direction:column}.dzgitter .dztag{flex:1 1 44%;min-height:0}.dzgitter .dzlicht{flex:1 1 56%;min-height:0}
.dztag .innen{flex:1;min-height:0;display:flex;gap:22px;margin-top:12px}
.dztag .werte{display:flex;flex-direction:column;justify-content:space-between;gap:8px;flex:none;min-width:130px}
.dztag .w small{display:flex;align-items:center;gap:8px;font-size:15px;color:var(--hv-dim)}.dztag .w small::before{content:"";width:8px;height:8px;border-radius:50%;background:var(--f)}
.dztag .w b{display:block;font-size:31px;font-weight:500;letter-spacing:-1.2px;line-height:1.15;white-space:nowrap}.dztag .w b i{font-style:normal;font-size:16px;font-weight:400;letter-spacing:0;color:var(--hv-dim);margin-left:4px}
.dztag .kurve{flex:1;min-width:0;min-height:90px;display:flex;flex-direction:column}.dztag svg{flex:1;min-height:0;width:100%;display:block;overflow:visible}
.dztag path{fill:none;stroke-width:2.5;vector-effect:non-scaling-stroke;stroke-linejoin:round;stroke-linecap:round}.dztag .pv{stroke:var(--hv-warm)}.dztag .use{stroke:#7DB7FF}.dztag .fl{stroke:none;fill:var(--hv-warm);opacity:.28}.dztag line{stroke:var(--hv-line);vector-effect:non-scaling-stroke}
.dztag .achse{display:flex;justify-content:space-between;font-size:13px;color:var(--hv-faint);padding-top:6px}
.dzsoll{align-items:center}.dzsoll h2{align-self:stretch}.dzsoll select{font:inherit;color:inherit;background:none;border:0;padding:4px 0;margin:-4px 0;max-width:100%;cursor:pointer}.dzsoll select option{background:var(--dz-fest);color:#fff}.dzsoll .rgd{width:min(222px,100%);margin:6px auto 0}
.dzpaar{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:14px}
.app .dzh .dzf{display:flex;flex-direction:column;gap:2px;padding:16px 18px;border-radius:24px;text-align:left;font-size:14px;color:var(--hv-dim);min-width:0}.dzf ha-icon{--mdc-icon-size:24px;margin-bottom:8px;color:var(--hv-ok)}.dzf b{font-size:16px;font-weight:600;color:var(--hv-text)}.dzf b,.dzf span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.dzf span:empty{display:none}
.dzf .gr{position:absolute;right:16px;top:12px;font-size:25px;font-weight:500;letter-spacing:-.8px}.app .dzh .dzf{position:relative}
.app .dzh .dzf.quer{flex-direction:row;align-items:center;gap:12px;min-height:64px}.dzf.quer ha-icon{margin:0;color:#B9A4FF}.dzf.quer b{flex:1}.dzf.quer ha-icon:last-child{color:var(--hv-faint)}
/* Licht: Etage mit Räumen */
.dzet{position:relative;flex:1;min-height:0;display:grid;grid-template-columns:minmax(0,1fr) 326px;gap:14px}
.dzet .platz{position:relative;container-type:size;display:grid;place-items:center;margin:-40px 0 62px -30px}
.dzet .dzst{width:min(100cqw,calc(100cqh*var(--ar)))}
.dzet .rechts{display:flex;flex-direction:column;gap:14px;min-height:0}.dzet .rechts .dzk{display:flex;flex-direction:column}.dzet .rechts .dzlicht{flex:1;min-height:0}
.dzkopf .dzetagen{flex:none}.dzetagen{display:flex;gap:2px;padding:5px;border-radius:99px;overflow:auto hidden;${GLAS}}.dzetagen button{height:44px;padding:0 18px;border-radius:99px;font-size:16px;font-weight:500;white-space:nowrap}.dzetagen button.an{background:var(--dz-an);color:var(--dz-an-text)}
.wrap.bp .dzh .dzkopf{padding-right:48px}.wrap.bp:has(>.anbtn.float:not([hidden])) .dzh .dzkopf{padding-right:calc(var(--anw,160px) + 60px)}
.dzsz{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin-top:14px}.dzsz.lang{grid-template-columns:repeat(auto-fit,minmax(200px,1fr));margin:0}
.dzsz button{display:flex;align-items:center;gap:10px;min-height:56px;padding:0 14px;border-radius:18px;background:var(--hv-surface-2);font-size:16px;font-weight:500;text-align:left;min-width:0}.dzsz.lang button{min-height:78px;padding:0 20px;border-radius:24px;background:var(--hv-glass)}
.dzsz ha-icon{--mdc-icon-size:22px;flex:none}.dd .dzsz ha-icon{color:var(--hv-warm)}.dzsz span{min-width:0}.dzsz b,.dzsz small{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.dzsz b{font-weight:inherit}.dzsz small{font-size:14px;font-weight:400;color:var(--hv-dim)}.d3 .dzsz small{display:none}
.dzh.dd.licht .dzlicht{flex:1;display:flex;flex-direction:column;min-height:0}
/* Doppelt: Was im 3D-Haus oben vollständig steht, entfällt darunter (weitere Regeln in design-alltag.js, design-haus.js, design-raum.js) */
.dzh.d3:has(>.dzschnell)~.dzrest :is(.qbtns,.ebar) :is([data-act=lights-off],[data-svc=close_cover],[data-mode=nacht]){display:none}
@media (min-height:701px){.dzh.d3.ueber:has(>.dzen)~.dzrest .ecard{display:none}}.narrow .dzh.d3.ueber:has(>.dzen)~.dzrest .ecard{display:none}
@media (min-height:931px){.w2 .dzh.d3:has(>.dzgr .mscard)~.dzrest .mscard{display:none}}
/* Licht, Klima: Karten rechts enden über der Navigation, wenn sie bis dorthin reicht */
@media (max-width:1500px){.app:not(.narrow) .dzh.viele .dzet .rechts{padding-bottom:74px}}
/* Bisherige Seite darunter: Uhr, Datum, Menü, Wetter, Personen, Hausmodus und Alarmanlage stehen schon oben */
.dzrest .clock,.dzrest .date,.dzrest .menu,.dzrest .dtop :is(.anbtn,.hmode,.weather,.persons){display:none}.app:not(.narrow) .dzrest .dtop{flex-wrap:wrap}.dzrest .clockbox{min-width:0;padding:0;border:0}
.dzrest>.ptitle h1{font-size:28px;letter-spacing:-.8px}
/* Große Monitore (Klasse w2, siehe gross()): Karten rechts in zwei Spalten, am Hausbild der Übersicht eine Spalte dazu */
.dzzwei{display:flex;gap:14px;min-width:0;min-height:0}.dzgitter>.dzzwei,.dzet>.dzzwei{flex-direction:row}
.dzzwei>div{flex:1 1 0;min-width:0;min-height:0;display:flex;flex-direction:column;gap:14px}
.w2 .dzh{--dzr:330px}.w2 .dzgitter{grid-template-columns:minmax(0,1fr) 380px}.w2 .dzgitter.zwei,.w2 .dzet{grid-template-columns:minmax(0,1fr) calc(var(--dzr)*2 + 14px)}
.w2 .dzh.viele .dzl.auto{--dzunten:calc(100cqh - 200px)}.dzbild:has(~.dzgr) .dzl.auto{--dzmax:calc(100cqw - var(--dzr) - 36px - 118px)}.w2 .dzh.d3>.dzgr{position:absolute;z-index:2;right:36px;top:96px;bottom:100px;width:var(--dzr);display:flex;flex-direction:column;justify-content:flex-end;gap:14px;pointer-events:none}.dzgr>*{pointer-events:auto;flex:none}.w2 .dzh.d3.viele>.dzgr{bottom:176px}
.app.w2 .dzgitter .rest{flex:none}
.app .dzh.d3 .mscard,.app .dzh.dd .mscard{border-radius:28px;padding:18px 20px}
@media (min-width:2200px) and (min-height:1100px){.w2 .dzh{--dzr:390px}.w2 .dzgitter{grid-template-columns:minmax(0,1fr) 430px}.w2 .dzkopf h1{font-size:60px}.w2 .dzkopf .clock{font-size:98px}.w2 .dzunter .clock{font-size:inherit}.w2 .dzunter,.w2 .dzh.dd .dzunter{font-size:21px}
  .w2 .dzen{width:360px}.w2 .dzst .dzr:not(.dzkt),.w2 .dzst .dzl{font-size:18px}.w2 .dzst .dzr:not(.dzkt){height:48px;padding:0 20px 0 14px}}
@media (max-height:930px){.w2 .dzh.d3>.dzgr .mscard{display:none}}@media (max-height:760px){.w2 .dzh.d3>.dzgr{display:none}}
/* Niedrige Bildschirme */
@media (max-height:840px){.app:not(.narrow) .dzh.dd.ueber .dzsoll .rgd{width:166px}}
@media (max-height:700px){.app:not(.narrow) .dzs .saeule{min-height:44px;border-radius:18px}.app:not(.narrow) .dzs .rgs b{margin-top:5px}.app:not(.narrow) .dzkopf .clock{font-size:58px}.app:not(.narrow) .dzunter .clock{font-size:inherit}.dzgitter .dzsoll .rgd{width:170px}.dztag .w b{font-size:21px}.dztag .w small{font-size:13px}.app:not(.narrow) .dzh .msov,.app:not(.narrow) .dzh.d3 .dzen .zeilen{display:none}.app .dzh .dzf ha-icon{margin-bottom:2px}}
/* Hochkant (Tablet): Bild oben, Karten darunter */
.app.f-hoch .dzh.d3.ueber{height:auto;padding-bottom:112px}.app.f-hoch .dzh.d3.ueber .dzbild{position:relative;inset:auto;container-type:normal;margin:18px -36px 0;max-height:56vh;max-height:56dvh;place-items:start;-webkit-mask-image:linear-gradient(transparent,#000 70px);mask-image:linear-gradient(transparent,#000 70px)}.app.f-hoch .dzh.d3.ueber>.dzkopf{position:absolute;left:36px;right:36px;top:22px}.app.f-hoch .dzh.d3.ueber .dzbild .dzst{width:100%;margin-left:0}
  .app.f-hoch .dzh.d3.ueber .dzen,.app.f-hoch .dzh.d3.ueber>.dzschnell{position:static;width:auto}.app.f-hoch .dzh.d3.ueber>.dzschnell{align-self:flex-start}
  .app.f-hoch .dzh.d3:has(>.dzet){height:auto}.app.f-hoch .dzet{grid-template-columns:minmax(0,1fr);grid-template-rows:minmax(max(320px,44vh),1fr) auto}.app.f-hoch .dzet .platz{margin:0}.app.f-hoch .dzet .rechts .dzlicht .dzs{height:260px;flex:none}.app.f-hoch .dzh.d3.licht{padding-bottom:100px}.app.f-hoch .dzh.viele .dzet .rechts{padding-bottom:0}.app.f-hoch .dzst .dzr.ohne{display:none}
/* Handy-Aufbau auf breiter Fläche (iPad hochkant, Handy quer): Bild höchstens so hoch, dass die Karten noch zu sehen sind */
.app.narrow.f-breit .dzh.d3.ueber .dzbild{margin-bottom:-40px;max-height:74vh;max-height:74dvh;overflow:hidden;align-content:center;-webkit-mask-image:linear-gradient(#000 78%,transparent);mask-image:linear-gradient(#000 78%,transparent)}
.app.narrow.f-breit .dzh.d3.ueber .dzbild .dzst{-webkit-mask-image:none;mask-image:none}
.app.narrow.f-breit .dzet .dzst{width:min(100%,calc(66vh*var(--ar)));margin:0 auto}
.app.narrow:not(.f-breit) .dzst .dzr.ohne{display:none}
@media (max-height:500px){.app.f-breit .dzst .dzr.ohne,.app.f-breit .dzst .dzl.speicher{display:none}}
/* Handy */
.app.narrow .dzh{min-height:0;padding:14px 14px 10px;gap:10px;margin-bottom:10px}
.narrow .dzkopf{gap:8px 12px;min-height:44px}.narrow .dzkopf .clock{font-size:54px;letter-spacing:-3px}.narrow .dzkopf h1{font-size:36px;letter-spacing:-1.5px}
.narrow .dzunter,.narrow .dzh.dd .dzunter{font-size:14px;line-height:1.35}.narrow .dzunter .clock{font-size:inherit;letter-spacing:0}.narrow .dzunter button{max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.narrow .dzpille{min-height:44px;padding:0 4px;gap:0}.narrow .dzpille .weather{height:36px;font-size:15px;padding:0 10px}.narrow .dzpille .weather .wf{display:none}
.narrow .dzwarn{border-radius:20px;font-size:15px}
.app.narrow .dzh .glass.dzk{padding:16px;border-radius:24px}
.app.narrow .dzh.d3.ueber .dzbild{position:relative;inset:auto;container-type:normal;margin:-14px -14px -96px;overflow:visible}
.app.narrow .dzh.d3.ueber .dzbild .dzst{width:100%;-webkit-mask-image:linear-gradient(#000 72%,transparent);mask-image:linear-gradient(#000 72%,transparent)}
.app.narrow .dzh.d3.ueber>*:not(.dzbild){position:relative;z-index:1}
.app.narrow .dzh.d3.ueber>.dzkopf{position:absolute;z-index:3;left:14px;right:14px;top:14px;flex-wrap:wrap}.app.narrow .dzh.d3.ueber .dzunter{order:9;flex:1 0 100%;display:flex;gap:12px}
.narrow .dzen{width:auto}.narrow .dzen .rgr{width:62px}.narrow .dzen .rgr b{font-size:15px}.narrow .dzen .rgr .mitte{letter-spacing:0}.narrow .dzen .oben b.t{font-size:16px}.narrow .dzen .oben .u{font-size:14px;margin-top:2px}.narrow .dzen .zeilen{margin-top:10px;gap:2px}.narrow .dzen .z{font-size:15px;min-height:26px}
.dzraeume{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px}
.app .dzraeume .dzr{position:relative;transform:none;height:64px;padding:0 16px;border-radius:22px;display:grid;grid-template-columns:auto minmax(0,1fr);gap:0 10px;align-content:center;background:rgba(255,255,255,.1);box-shadow:inset 0 0 0 1px rgba(255,255,255,.1);font-size:14px}
.app .dzraeume .dzr.an{background:var(--hv-warm)}.dzraeume .dzr ha-icon{grid-row:1/3;align-self:center}.dzraeume .dzr span{overflow:hidden;text-overflow:ellipsis}.dzraeume .dzr b{font-size:17px}.dzraeume .dzr .auf{position:absolute;right:12px;top:12px}
.narrow .dzschnell{justify-content:space-between;border-radius:24px}.narrow .dzschnell button{flex:1;justify-content:center;height:46px;padding:0 6px;gap:6px;font-size:14px}
.narrow .dzgitter{display:flex;flex-direction:column}.narrow .dzgitter>div{display:contents}.narrow .dzgitter .dzlicht{order:-1}.narrow .dzpaar{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.narrow .dzpaar>:last-child:nth-child(odd){grid-column:1/-1}
.app.narrow .dzh .dzs{--sb:64px;grid-auto-rows:auto;gap:12px 10px}.narrow .dzs .saeule{height:var(--sh,128px);flex:none;border-radius:20px}.narrow .dzs .rgs b{font-size:13px;margin-top:7px}.narrow .dzs .rgs small{font-size:13px}
.narrow .dztag .innen{flex-direction:column;gap:12px}.narrow .dztag .werte{flex-direction:row;justify-content:flex-start;gap:26px}.narrow .dztag .w b{font-size:27px}.narrow .dztag .kurve{height:104px;flex:none}.narrow .dztag .w.akku{display:none}
.narrow .dzet{display:flex;flex-direction:column;gap:10px}.narrow .dzet .platz{margin:-8px -10px 0;container-type:normal}.narrow .dzet .dzst{width:100%}.narrow .dzetagen{align-self:stretch;justify-content:center}.narrow .dzetagen button{flex:1;padding:0 8px;height:42px;font-size:14px}
.narrow .dzet .rechts{display:contents}.app.narrow .dzet .glass.dzk{order:2}.narrow .dzet .dzszk{order:3}
`);

/** Stile dieser Datei auch für die Seiten in design-fachseiten.js */
const grundStil = () => useCss(STIL);

/* ---------- Bausteine ---------- */
/** Großer Monitor? Wie die Klasse w2 (panel.js, _updateW2); vor dem ersten Aufbau aus der Breite geschätzt. Der Wert, mit dem
 *  gebaut wurde, bleibt in _dzGross (Platz neben dem Haus: _dzFrei): Ändert er sich, baut _updateW2 die Seite neu (dzVeraltet). */
function gross(p) {
  p._dzGross = !p._isNarrow && (p._isW2 ?? p.clientWidth - (designOf(p) === "dunkel" ? 70 : 0) >= W2_AB);
  return p._dzGross;
}
/** Übersicht 3D-Haus: Ist rechts neben Haus und Schildern Platz für eine Kartenspalte? Das Bild füllt die Bühne ab links oben (.dzbild),
 *  gerechnet wird mit dem Raum- oder PV-Schild, das am weitesten rechts steht; Autoschilder rücken bei Bedarf nach links (--dzmax) und über die Knöpfe (--dzunten). Kleinere oder hohe Fenster behalten das freie Bild. */
const SCHILD_HALB = 118;
const rechtsAussen = (a) => Math.max(...[...a.raeume, ...(a.punkte || []).filter((q) => q.art === "pv").slice(0, 1)].map((q) => q.x / a.w), 0);
/** Stil fürs Bild: äußerstes Schild rechts, damit es auf schmalen Flächen im Bild bleibt (--rx im CSS oben) */
const bildFokus = (p, key) => (p._isNarrow ? "" : `--rx:${rechtsAussen(ansicht(p._layout, key)).toFixed(4)}`);
function rechtsFrei(p, key) {
  const a = ansicht(p._layout, key), W = p.clientWidth, H = p.clientHeight, spalte = W >= 2200 && H >= 1100 ? 390 : 330;
  return rechtsAussen(a) * Math.max(W, (H * a.w) / a.h) + SCHILD_HALB <= W - 36 - spalte;
}
/** Passt der Aufbau noch zur Fenstergröße? */
const dzVeraltet = (p) => p._dzGross !== undefined && (p._dzGross !== p._isW2 || (p._dzFrei && p._dzFrei.frei !== (p._isW2 && rechtsFrei(p, p._dzFrei.key))));
/** Karten einer Seitenspalte: am großen Monitor zwei Spalten nebeneinander, sonst untereinander; cls = Klasse des Rahmens */
const spalten = (p, a, b, cls = "") => (gross(p) && b ? `<div class="${cls} dzzwei"><div>${a}</div><div>${b}</div></div>` : `<div class="${cls}">${a}${b}</div>`);
const mitLicht = (p) => p._model.visibleAreas.filter((a) => a.lights.length);
/** Räume mit Lampen, beleuchtete zuerst (Reihenfolge steht bis zum nächsten Aufbau der Seite) */
const beleuchtetZuerst = (p) => { const an = (a) => raumLicht(p._hass, a).an > 0, l = mitLicht(p); return [...l.filter(an), ...l.filter((a) => !an(a))]; };

const menuKnopf = () => `<button class="menu" data-act="menu" title="Menü" aria-label="Menü">${icon("mdi:menu")}</button>`;
const lichtSumme = () => '<button data-u="dzsum" data-act="go" data-to="licht"></button>';
const warnHTML = () => `<button class="dzwarn" data-u="dzwarn" data-act="al-open-page" hidden></button>`;
const mehrHTML = (p) => (p._isNarrow ? "" : `<button class="dzmehr" data-act="dz-runter" title="Weitere Karten" aria-label="Weitere Karten">${icon("mdi:chevron-down")}</button>`);

function wetterHTML(p, lang = false) {
  const w = weatherIdOf(p._hass, p._layout);
  return w ? `<button class="${lang ? "" : "weather"}" data-u="weather" data-eid="${esc(w)}" data-act="more">${lang ? "" : icon("mdi:weather-partly-cloudy")}<span class="wt"></span>${lang ? ' <span class="wc"></span>' : ""}</button>` : "";
}

function schnellHTML(p, mehr = "") {
  const m = p._model, k = (act, ic, t, attr = "") => `<button data-act="${act}" ${attr}>${icon(ic)}<span>${t}</span></button>`;
  const html = (m.agg.lights.length ? k("lights-off", "mdi:lightbulb-outline", "Alles aus", `data-confirm="1" data-eids="${esc(m.agg.lights.join(","))}"`) : "")
    + (m.agg.covers.length ? k("list-covers", "mdi:window-shutter", "Rollos runter", `data-svc="close_cover" data-confirm="1" data-eids="${esc(m.agg.covers.join(","))}"`) : "") + nachtHTML(p, k) + mehr;
  return html ? `<div class="dzschnell">${html}</div>` : "";
}
/** „Gute Nacht“: Check, sonst gleich der Hausmodus; leer, wenn beides aus ist */
const nachtHTML = (p, k) => (checkOn(p._layout) ? k("gn-open", "mdi:weather-night", "Gute Nacht", 'data-mode="nacht"') : (p._layout.house_mode || {}).enabled !== false ? k("hm-set", "mdi:weather-night", "Gute Nacht", 'data-mode="nacht" data-confirm="1"') : "");

/** Lichtsäulen für Räume (Kennung = Bereich) */
const saeulenHTML = (p, areas) => `<div class="dzs" data-u="dzs">${areas.map((a) => saeuleHTML({ id: a.id, v: raumLicht(p._hass, a).pct, name: a.name, icon: a.icon })).join("")}</div>`;

/** Szenen: Favoriten zuerst, dann die der genannten Räume; dazu „Alles aus“ */
function szenenHTML(p, areas, n = 3, lang = false) {
  const h = p._hass, ist = (e) => ["scene", "script"].includes(dom(e)) && h.states[e];
  const raum = (e) => p._model.eidArea && p._model.eidArea.get(e);
  const l = [...new Set([...(p._layout.favorites || []).filter(ist), ...areas.flatMap((a) => (a.groups.scene || []).filter(ist))])].slice(0, n);
  const k = (attr, ic, t, sub) => `<button ${attr}>${icon(ic)}<span><b>${esc(t)}</b><small>${esc(sub)}</small></span></button>`;
  const html = l.map((e) => { const a = raum(e); return k(`data-act="run" data-confirm="1" data-eid="${esc(e)}"`, h.states[e].attributes.icon || (dom(e) === "script" ? "mdi:script-text-play" : "mdi:palette"), entName(h, e, a), a ? a.name : "Szene"); }).join("")
    + k(`data-act="lights-off" data-confirm="1" data-eids="${esc(p._model.agg.lights.join(","))}"`, "mdi:lightbulb-outline", "Alles aus", "ganzes Haus");
  return `<div class="dzsz${lang ? " lang" : ""}">${html}</div>`;
}

/* ---------- Übersicht ---------- */
const uhrHTML = (unter) => `<div class="clock"></div><div class="dzunter">${unter}</div>`;

function ueber3d(p, key) {
  const eng = p._isNarrow, hoch = formIst(p, "f-hoch"), rest = wetterHTML(p) + anBtnHTML(p._hass) + dsBtnHTML(p._hass, p._layout);
  const bild = `<div class="dzbild" style="${bildFokus(p, key)}">${buehneHTML(p, key, { schilder: !eng, rolloTipp: true, tonnen: true, dazu: eng ? "" : pvSchild(p, key) })}</div>`;
  const kopf = `<header class="dzkopf">${menuKnopf()}${uhrHTML(`<div class="date"></div>${lichtSumme()}`)}<span class="sp"></span>${eng || hoch ? "" : warnHTML()}${eng ? (rest ? `<div class="dzpille">${rest}</div>` : "") : pilleHTML(p, rest)}</header>`;
  const en = p._model.energy ? '<section class="glass dzk dzen" data-u="dzen" aria-label="Energie"></section>' : "";
  const frei = gross(p) && rechtsFrei(p, key);
  p._dzFrei = { key, frei };
  const rechts = frei ? `<div class="dzgr">${sollHTML(p)}<div class="dzpaar">${paarHTML(p)}</div>${msCardHTML(p._hass, p._layout, "side")}</div>` : "";
  if (!eng) return `<section class="dzh d3 ueber${p._wallIsOn() ? "" : " viele"}">${bild}${kopf}${hoch ? tagLeiste(p) + warnHTML() : ""}${en}${rechts}${hoch ? "" : tagLeiste(p)}${schnellHTML(p, tagKnopf())}${mehrHTML(p)}</section>`;
  const raeume = beleuchtetZuerst(p).slice(0, 4);
  return `<section class="dzh d3 ueber">${kopf}${bild}${tagLeiste(p)}${felderHTML(p)}${warnHTML()}${raeume.length ? `<div class="dzraeume">${raeume.map((a) => raumSchild(p, a)).join("")}</div>` : ""}${en}${schnellHTML(p, tagKnopf())}</section>`;
}
/** Schild an der PV-Anlage: erste Stelle der Art „pv“ */
function pvSchild(p, key) {
  const a = ansicht(p._layout, key), s = (a.punkte || []).find((x) => x.art === "pv");
  if (!s || !p._model.energy || !p._model.energy.pvs.length) return "";
  return `<button class="dzl" data-u="dzpv" data-act="go" data-to="energie" style="left:${((s.x / a.w) * 100).toFixed(2)}%;top:${((s.y / a.h) * 100).toFixed(2)}%">${icon("mdi:solar-power-variant")}<span><b></b><small></small></span></button>`;
}

const SOLL_KEY = "hv-dz-raum";
/** Räume mit Thermostat, das eine Solltemperatur hat: [{a, eid}] */
const sollRaeume = (p) => p._model.visibleAreas.map((a) => ({ a, eid: a.climates.find((e) => dom(e) === "climate" && p._hass.states[e] && Number.isFinite(p._hass.states[e].attributes.temperature)) })).filter((x) => x.eid);
function sollRaum(p) {
  const l = sollRaeume(p);
  let g = ""; try { g = localStorage.getItem(SOLL_KEY) || ""; } catch (err) { /* privater Modus */ }
  return l.find((x) => x.a.id === g) || l.find((x) => /wohn|living/i.test(x.a.name)) || l[0] || null;
}
function sollHTML(p) {
  const l = sollRaeume(p), x = sollRaum(p);
  if (!x) return "";
  return sollKarte(p, x, l.length > 1
    ? `<select aria-label="Raum für die Solltemperatur">${l.map((r) => `<option value="${esc(r.a.id)}"${r === x || r.a.id === x.a.id ? " selected" : ""}>${esc(r.a.name)}</option>`).join("")}</select>` : esc(x.a.name));
}
/** Drehregler für ein Thermostat x = {a, eid} mit eigener Überschrift */
function sollKarte(p, x, titel) {
  const t = p._hass.states[x.eid].attributes;
  return `<section class="glass dzk dzsoll" data-u="dzsoll" data-area="${esc(x.a.id)}" data-eid="${esc(x.eid)}"><h2>${titel}</h2>
    ${dialHTML({ id: x.eid, v: t.temperature, lo: Math.max(5, t.min_temp ?? 5), hi: Math.min(35, t.max_temp ?? 30), step: t.target_temp_step || 0.5, name: `Solltemperatur ${x.a.name}`, sub: " " })}</section>`;
}

/** Kleine Felder nebeneinander: Raumtemperatur (x, nur am Handy), Alarmanlage oder Warnungen, Auto */
function paarHTML(p, x = null) {
  const h = p._hass, feld = (u, ic, attr) => `<button class="glass dzf" data-u="${u}" ${attr}>${icon(ic)}<i class="gr" style="font-style:normal"></i><b></b><span></span></button>`;
  return (x ? feld("dztemp", "mdi:thermometer", `data-act="go" data-to="klima" data-area="${esc(x.a.id)}"`) : "")
    + (anMain(h) ? feld("dzanlage", "mdi:shield-check", `data-act="an-open" data-eid="${esc(anMain(h))}"`) : feld("dzmodus", "mdi:home-account", 'data-act="go" data-to="alarme"'))
    + (p._model.tech.wb ? feld("dzauto", "mdi:car-electric", 'data-act="go" data-to="energie"') : "");
}
const szenenKarte = (p, areas, n) => `<section class="glass dzk dzszk"><h2>Szenen</h2>${szenenHTML(p, areas, n)}</section>`;

function ueberDunkel(p) {
  const h = p._hass, eng = p._isNarrow, m = p._model, raeume = beleuchtetZuerst(p).slice(0, eng ? 4 : 6), x = eng ? sollRaum(p) : null;
  const k = (act, ic, t, attr = "") => `<button class="glass dzf quer" data-act="${act}" ${attr}>${icon(ic)}<b>${t}</b>${icon("mdi:chevron-right")}</button>`;
  const licht = raeume.length ? `<section class="glass dzk dzlicht"><h2>Licht<small data-u="dzsum" data-kurz="1"></small></h2>${saeulenHTML(p, raeume)}</section>` : "";
  return `<section class="dzh dd ueber"><header class="dzkopf">${menuKnopf()}${uhrHTML(`<div class="date"></div>${wetterHTML(p, true)}`)}<span class="sp"></span>${eng ? dsBtnHTML(h, p._layout) : warnHTML() + pilleHTML(p, dsBtnHTML(h, p._layout))}</header>${eng ? felderHTML(p) + warnHTML() : ""}
    <div class="dzgitter${gross(p) ? " zwei" : ""}"><div>${m.energy ? '<section class="glass dzk dztag" data-u="dztag" tabindex="0" role="button" data-act="roof" aria-label="Energie heute"></section>' : ""}${licht}</div>
    ${spalten(p, `${eng ? "" : sollHTML(p)}<div class="dzpaar">${paarHTML(p, x)}</div>${nachtHTML(p, k)}`, msCardHTML(h, p._layout, "side") + (gross(p) ? szenenKarte(p, m.visibleAreas, 5) : ""))}</div>${mehrHTML(p)}</section>`;
}

/** Bis die Beschreibung des Pakets da ist, zeigt die Bühne nur den Hintergrund; danach einmal neu aufbauen. */
function warteAufPaket(p) {
  if (p._dzWart) return;
  p._dzWart = true;
  paketLaden(p._hass, p._layout).then((haus) => {
    const neu = () => { p._dzWart = false; p._dirty = true; p._schedule(); };
    if (haus || !paketDa(p._layout)) neu(); else setTimeout(neu, 10000);  // keine Verbindung: später noch einmal
  });
}
const wartet = (p, d) => d === "haus3d" && paketDa(p._layout) && !paketHaus(p._layout);
const leer = (p, titel) => { warteAufPaket(p); return `<section class="dzh d3"><header class="dzkopf">${menuKnopf()}${titel ? `<h1>${titel}</h1>` : uhrHTML('<div class="date"></div>')}</header></section>`; };

/** Übersicht; bisher() baut die bisherige Seite. Unter dem 3D-Haus stehen stattdessen die Räume je Etage (design-raeume.js) und
 *  „Heute“ (design-heute.js), außer der Grundriss ist als Übersicht gewählt oder noch kein Raum zugeordnet. */
function uebersichtSeite(p, bisher) {
  const d = designOf(p);
  if (!d) return bisher();
  useCss(STIL);
  let oben, raeume = "";
  if (wartet(p, d)) oben = leer(p);
  else {
    const key = d === "haus3d" ? aussenWahl(p).find((k) => ansicht(p._layout, k)) : "";
    oben = key ? ueber3d(p, key) : ueberDunkel(p);
    if (key && !p._ovPlan()) raeume = raeumeHTML(p);
  }
  return `${oben}<div class="dzrest">${raeume ? raeume + heuteHTML(p) : bisher()}</div>`;
}

/* ---------- Licht ---------- */
/** Gewählte Etage; ohne Wahl nach Licht (licht = false: das Erdgeschoss) */
function etageVon(p, haus, licht = true) {
  const Z = (p._layout.hauspaket || {}).raeume || {}, an = (e) => e.raeume.filter((r) => { const a = p._model.areas.get(Z[r.id]); return a && raumLicht(p._hass, a).an; }).length;
  const gewaehlt = haus.etagen.find((e) => e.id === p._dzEtage);
  if (gewaehlt) return gewaehlt;
  // Ohne Wahl die Etage mit den meisten beleuchteten Räumen, sonst das Erdgeschoss; bleibt dann stehen
  const eg = haus.etagen.find((x) => x.id === "eg") || haus.etagen[0];
  if (!licht) return eg;
  const e = haus.etagen.reduce((b, x) => (an(x) > an(b) ? x : b), eg);
  p._dzEtage = e.id;
  return e;
}
const etagenHTML = (haus, e) => (haus.etagen.length > 1 ? `<div class="dzetagen" role="group" aria-label="Etage">${haus.etagen.map((x) => `<button class="${x.id === e.id ? "an" : ""}" data-act="dz-etage" data-v="${esc(x.id)}" aria-pressed="${x.id === e.id}">${esc(x.name)}</button>`).join("")}</div>` : "");
function licht3d(p, haus) {
  const e = etageVon(p, haus), Z = (p._layout.hauspaket || {}).raeume || {};
  const areas = [...new Set(e.raeume.map((r) => p._model.areas.get(Z[r.id])).filter(Boolean))], hell = areas.filter((a) => a.lights.length);
  const tabs = etagenHTML(haus, e), G = gross(p), sonst = G ? beleuchtetZuerst(p).filter((a) => !areas.includes(a)).slice(0, 8) : [];
  const hier = hell.length ? `<section class="glass dzk dzlicht"><h2>Helligkeit</h2>${saeulenHTML(p, hell)}</section>` : "";
  const uebrige = sonst.length ? `<section class="glass dzk dzlicht"><h2>Übriges Haus</h2>${saeulenHTML(p, sonst)}</section>` : "";
  return `<section class="dzh d3 licht${p._wallIsOn() ? "" : " viele"}"><header class="dzkopf">${menuKnopf()}<h1>Licht</h1><div class="dzunter">${p._isNarrow ? "" : '<div class="clock"></div>'}<div data-u="dzsum"></div></div><span class="sp"></span>${p._isNarrow ? "" : tabs}</header>
    <div class="dzet"><div class="platz">${buehneHTML(p, `etage:${e.id}`, { schilder: true, ohneTemp: true })}</div>${p._isNarrow ? tabs : ""}
      ${spalten(p, hier, uebrige + szenenKarte(p, areas, G ? 5 : 3), "rechts")}</div>${mehrHTML(p)}</section>`;
}
function lichtDunkel(p) {
  const raeume = beleuchtetZuerst(p);
  return `<section class="dzh dd licht"><header class="dzkopf">${menuKnopf()}<h1>Licht</h1><div class="dzunter">${p._isNarrow ? "" : '<div class="clock"></div>'}<div data-u="dzsum"></div></div></header>
    <section class="glass dzk dzlicht"><h2>Helligkeit je Raum</h2>${saeulenHTML(p, raeume)}</section>${szenenHTML(p, p._model.visibleAreas, 3, true)}${mehrHTML(p)}</section>`;
}
/** Seite Licht; bisher(titel) baut die bisherige Seite, im neuen Design steht sie als „Alle Lampen“ darunter. */
function lichtSeite(p, bisher) {
  const d = designOf(p);
  if (!d || !p._model.agg.lights.length) return bisher("Licht");
  useCss(STIL);
  const haus = d === "haus3d" ? paketHaus(p._layout) : null;
  return `${wartet(p, d) ? leer(p, "Licht") : haus ? licht3d(p, haus) : lichtDunkel(p)}<div class="dzrest">${bisher("Alle Lampen")}</div>`;
}

/* ---------- Aktualisieren ---------- */
function updateSumme(el, p) {
  const n = lichtAnzahl(p);
  setText(el, null, el.dataset.kurz ? (n ? `${n} an` : "alles aus") : n === 0 ? "Alle Lichter aus" : n === 1 ? "1 Raum beleuchtet" : `${n} Räume beleuchtet`);
}
function updateWarnPille(el, p) {
  const l = evalAlerts(p._hass, p._model, p._layout).filter((a) => a.status !== "stumm" && a.level !== "info"), a = l[0];
  setHidden(el, !a);
  if (!a) return;
  el.classList.toggle("alarm", a.level === "alarm");
  el.dataset.key = a.key;
  el.dataset.act = istNotfall(p, a) ? "nf-auf" : "al-open-page";
  setHtml(el, `${icon(a.icon || "mdi:alert")}<span>${esc(a.title)}</span>${l.length > 1 ? `<i>+${l.length - 1}</i>` : ""}`);
}

/* Lichtsäulen: Nach dem Loslassen kommen die Zustände der Lampen nach und nach; so lange gilt der gewählte Wert. */
const HALT_MS = 2000;
function updateSaeulen(el, p) {
  const jetzt = Date.now(), H = el._halt = el._halt || new Map();
  if (!el._verdrahtet) {
    el._verdrahtet = true;
    const vorher = new Map();
    reglerAn(el, (id, wert, fertig) => {
      const a = p._model.areas.get(id), r = el.querySelector(`[data-id="${id}"]`);
      if (!a || !r) return;
      if (!fertig) { vorher.set(id, true); buehneVorschau(p, id, wert); return; }
      const gezogen = vorher.delete(id), war = raumLicht(p._hass, a).pct;
      H.set(id, Date.now() + HALT_MS);
      setTimeout(() => { if (el.isConnected) updateSaeulen(el, p); }, HALT_MS + 50);
      // Aus und nur getippt: einschalten wie zuletzt, die Helligkeit kennt die Lampe selbst
      setzeRaumLicht(p, a, !gezogen && !war && wert === +r.dataset.zuletzt ? null : wert);
    });
  }
  el.querySelectorAll("[data-rg=saeule]").forEach((r) => {
    const a = p._model.areas.get(r.dataset.id);
    if (!a || r.classList.contains("zieht") || (H.get(a.id) || 0) > jetzt) return;
    const v = raumLicht(p._hass, a).pct;
    if (v !== +r.dataset.v) reglerSetzen(r, v);
  });
}

const HHMM = new Intl.DateTimeFormat("de-DE", { hour: "2-digit", minute: "2-digit" });
const STILL_W = 50;  // darunter gilt der Akku als ruhig, das Netz als unbeteiligt
/** Lage in Worten: { ring, name, titel, sub } */
function energieLage(h, c) {
  const F = energyNow(h, c), soc = energySoc(h, c), kap = c.bats.length && c.bats.every((b) => b.kwh > 0) ? c.bats.reduce((s, b) => s + b.kwh, 0) * 1000 : 0;
  const netz = (F.imp || 0) > STILL_W, sonne = (F.pv || 0) > STILL_W, bat = F.bat || 0;
  const um = (wh, w) => { const std = wh / Math.abs(w); return std > 24 ? "länger als einen Tag" : HHMM.format(Date.now() + std * 3600000); };
  let titel = netz ? (sonne ? "Solar und Netz versorgen das Haus" : "Strom aus dem Netz") : sonne ? "Solar versorgt das Haus" : "Haus ist versorgt", sub = "";
  if (soc !== null && bat < -STILL_W) { titel = netz ? "Akku und Netz versorgen das Haus" : sonne ? "Solar und Akku versorgen das Haus" : "Akku versorgt das Haus"; sub = kap ? `reicht bis ${um((soc / 100) * kap, bat)}`.replace("bis länger", "länger") : `gibt ${kwTxt(-bat)} ab`; }
  else if (soc !== null && bat > STILL_W) { titel = sonne ? "Solar lädt den Akku" : "Akku lädt"; sub = kap && soc < 100 ? `voll um ${um((1 - soc / 100) * kap, bat)}`.replace("um länger", "in mehr") : `mit ${kwTxt(bat)}`; }
  return { F, ring: soc !== null ? soc : F.autark === null ? null : F.autark * 100, name: soc !== null ? "Akku" : "Autarkie", soc, titel, sub };
}
function updateEnergieKarte(el, p) {
  const h = p._hass, c = p._model.energy;
  if (!c) return;
  const D = p._damals, E = energieLage(h, c), T = D ? { day: { pv: D.pv } } : energyToday(el, p), z = (ic, f, t, w) => `<div class="z">${icon(ic)}<span>${t}</span><b>${w}</b></div>`.replace("<ha-icon", `<ha-icon style="color:${f}"`);
  const F = E.F, netz = F.grid === null ? "–" : kwTxt(Math.abs(F.grid));
  setHtml(el, `<div class="oben">${E.ring === null ? "" : ringHTML({ v: E.ring, name: E.name })}<div><b class="t">${esc(E.titel)}</b><span class="u">${esc(D ? `um ${HHMM.format(D.wann)}` : E.sub)}</span></div></div>
    <div class="zeilen">${c.pvs.length && !p.shadowRoot.querySelector(".dzh [data-u=dzpv]") ? z("mdi:white-balance-sunny", "var(--hv-warm)", D ? "Solar" : "Solar jetzt", F.pv === null ? "–" : kwTxt(F.pv)) : ""}${z("mdi:home", "#8CC8FF", "Verbrauch", kwTxt(F.home))}${c.pvs.length ? z("mdi:solar-power-variant", "var(--hv-warm)", D ? "Erzeugt" : "Heute erzeugt", T ? kwhTxt(T.day.pv) : "–") : ""}${c.grid ? z("mdi:transmission-tower", "#B9A4FF", F.grid < -STILL_W ? "Einspeisung" : "Netz", netz) : ""}</div>`);
}
function updatePvSchild(el, p) {
  const F = energyNow(p._hass, p._model.energy), an = (F.pv || 0) > 5;
  setText(el, "b", F.pv === null ? "PV" : an ? `PV ${kwTxt(F.pv)}` : "PV ruht");
  setText(el, "small", an && F.exp > STILL_W ? `${kwTxt(F.exp)} ins Netz` : an && F.bat > STILL_W ? `${kwTxt(F.bat)} in den Akku` : "");
}
/** Kurven von Mitternacht bis Mitternacht: Solar gefüllt, Verbrauch als Linie; leer, solange der Verlauf lädt */
function tagKurve(T) {
  if (!T) return "";
  const max = Math.max(500, ...T.pv.concat(T.use).map((x) => x[1]).filter(Number.isFinite)), x = (t) => ((t - T.mid) / 86400000) * 1000, y = (v) => 97 - (Math.max(0, v) / max) * 94;
  return `<svg viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true"><line x1="0" x2="1000" y1="97" y2="97"/><path class="fl" d="${areaPath(T.pv, x, y, 97)}"/><path class="pv" d="${trendPath(T.pv, x, y)}"/><path class="use" d="${trendPath(T.use, x, y)}"/></svg><div class="achse"><span>0</span><span>6</span><span>12</span><span>18</span><span>24</span></div>`;
}
/** Karte „Energie heute“: drei Werte und die Kurven von Mitternacht bis Mitternacht */
function updateTag(el, p) {
  const h = p._hass, c = p._model.energy;
  if (!c) return;
  const E = energieLage(h, c), T = energyToday(el, p), teile = (s) => { const [z, ...e] = s.split(" "); return `${z}<i>${esc(e.join(" "))}</i>`; };
  const w = (f, t, v, cls = "") => `<div class="w ${cls}" style="--f:${f}"><small>${t}</small><b>${v}</b></div>`;
  const kurve = tagKurve(T);
  setHtml(el, `<h2>Energie heute</h2><div class="innen"><div class="werte">${c.pvs.length ? w("var(--hv-warm)", "Solar", teile(T ? kwhTxt(T.day.pv) : "–")) : ""}${w("#7DB7FF", "Haus jetzt", teile(kwTxt(E.F.home)))}${E.soc !== null ? w("var(--hv-ok)", "Akku", `${NF0.format(E.soc)}<i>%${E.sub && E.F.bat < -STILL_W ? `, ${esc(E.sub)}` : ""}</i>`, "akku") : ""}</div><div class="kurve">${kurve}</div></div>`);
}

function updateSoll(el, p) {
  const h = p._hass, st = h.states[el.dataset.eid], a = p._model.areas.get(el.dataset.area), d = el.querySelector("[data-rg=dial]");
  if (!el._verdrahtet) {
    el._verdrahtet = true;
    reglerAn(el, (id, wert, fertig) => {
      clearTimeout(el._t);
      el._halt = Date.now() + 3000;
      if (fertig) el._t = setTimeout(() => { el._halt = Date.now() + HALT_MS; p._call("climate", "set_temperature", { entity_id: id, temperature: wert }); setTimeout(() => { if (el.isConnected) updateSoll(el, p); }, HALT_MS + 50); }, 600);  // mehrere Tipper zusammenfassen
    });
    const w = el.querySelector("select");
    if (w) w.addEventListener("change", () => { try { localStorage.setItem(SOLL_KEY, w.value); } catch (err) { /* privater Modus */ } p._dirty = true; p._schedule(); });
  }
  if (!st || !a || !d) return;
  const ist = num(h.states[a.tempId]) ?? st.attributes.current_temperature ?? null, soll = st.attributes.temperature;
  setText(d, ".mitte small", st.state === "off" ? "aus" : ist === null ? "" : `ist ${NF1.format(ist)}°`);
  if ((el._halt || 0) < Date.now() && Number.isFinite(soll) && soll !== +d.dataset.v) reglerSetzen(d, soll);
}

/** Kleine Felder: Symbolfarbe, Titel und Zeile darunter */
function feld(el, titel, sub, gross = "") { setText(el, "b", titel); setText(el, "span", sub); setText(el, ".gr", gross); }
const zuhause = (h) => { const l = Object.keys(h.states).filter((e) => e.startsWith("person.")); return l.length ? `${l.filter((e) => h.states[e].state === "home").length || "niemand"} zuhause` : ""; };
function updateAnlageFeld(el, p) {
  const s = (p._hass.states[el.dataset.eid] || {}).state, an = /^armed/.test(s);
  feld(el, s === "triggered" ? "Alarm!" : an ? "Alarm scharf" : s === "arming" ? "wird scharf …" : s === "pending" ? "Eingang …" : s === "disarmed" ? "Alarm aus" : "Alarmanlage", zuhause(p._hass));
}
function updateModusFeld(el, p) { const l = evalAlerts(p._hass, p._model, p._layout).filter((a) => a.status !== "stumm" && a.level !== "info").length; feld(el, l ? `${l} ${l === 1 ? "Warnung" : "Warnungen"}` : "Alles in Ordnung", zuhause(p._hass)); }
function updateAutoFeld(el, p) { const soc = num(p._hass.states[p._model.tech.wb.soc]); feld(el, soc === null ? "Wallbox" : `Auto ${NF0.format(soc)} %`, ladeText(p) || "nicht angesteckt"); }
function updateTempFeld(el, p) {
  const a = p._model.areas.get(el.dataset.area), h = p._hass;
  if (!a) return;
  const t = num(h.states[a.tempId]), s = roomTarget(h, a);
  feld(el, a.name, s === null ? "" : `soll ${NF1.format(s)}°`, t === null ? "" : `${NF1.format(t)}°`);
}

const lampen = (p) => p._model.agg.lights, wbIds = (p) => { const w = p._model.tech.wb || {}; return [w.soc, w.power, w.charging, w.connected].filter(Boolean); };
const personen = (p) => Object.keys(p._hass.states).filter((e) => e.startsWith("person."));
const energie = (el, p) => energyWatch(p._model.energy);
/** Bindungen dieses Moduls (bindungen.js nimmt sie in UPD auf) */
const DZ_UPD = {
  dzsum: { watch: (el, p) => lampen(p), run: updateSumme },
  dzs: { watch: (el, p) => lampen(p), run: updateSaeulen },
  dzen: { watch: energie, run: updateEnergieKarte },
  dztag: { watch: energie, run: updateTag },
  dzpv: { watch: energie, run: updatePvSchild },
  dzton: { watch: (el, p) => termWatch(p._hass, p._layout), run: (el, p) => { zeigeTonnen(p, el.closest(".dzst")); } },
  dzsoll: { watch: (el, p) => [el.dataset.eid, (p._model.areas.get(el.dataset.area) || {}).tempId].filter(Boolean), run: updateSoll },
  dztemp: { watch: (el, p) => { const a = p._model.areas.get(el.dataset.area); return a ? [a.tempId, ...a.climates].filter(Boolean) : []; }, run: updateTempFeld },
  dzanlage: { watch: (el, p) => [el.dataset.eid, ...personen(p)], run: updateAnlageFeld },
  dzauto: { watch: (el, p) => wbIds(p), run: updateAutoFeld },
};

export { bildFokus, DZ_UPD, dzVeraltet, energieLage, etagenHTML, etageVon, gross, grundStil, leer, lichtSeite, mehrHTML, menuKnopf, SOLL_KEY, sollHTML, sollKarte, sollRaeume, sollRaum, spalten, STILL_W, tagKurve, uebersichtSeite, updateModusFeld, updateWarnPille, W2_AB, wartet, warnHTML };
