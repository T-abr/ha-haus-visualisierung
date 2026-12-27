/* Haus Visualisierung – gemeinsame Stile (CSS), Nachladen der Stile je Modul und Logo.
 * Hier steht nur, was überall gebraucht wird (Rahmen, Navigation, Kacheln, Räume, Übersicht, Warnungen, Handy).
 * Stile einzelner Seiten und Karten stehen im jeweiligen Modul (`const STIL = defCss(…)`) und kommen erst in die
 * Seite, wenn das Modul etwas anzeigt (`useCss(STIL)` in den Funktionen, die HTML bauen). */

import { HV_BLUR, hvThemeCss } from "./grundlagen.js";

/* ------------------------------------------------------------------------ */
/*  Stile                                                                    */
/* ------------------------------------------------------------------------ */
const STYLES = `
:host{display:block;height:100%;
  --hv-accent:var(--primary-color,#5aa0ff);--hv-text:#eef2f8;--hv-dim:rgba(238,242,248,.64);--hv-faint:rgba(238,242,248,.55);
  --hv-glass:rgba(16,22,34,.58);--hv-surface:rgba(255,255,255,.055);--hv-surface-2:rgba(255,255,255,.1);--hv-line:rgba(255,255,255,.09);
  --hv-warm:#ffc457;--hv-alert:#ff6b5b;--hv-ok:#4fd18b;--hv-cool:#63c7ff;--hv-heat:#ff8a3d;--hv-r:20px;
  color:var(--hv-text);font-family:var(--ha-font-family-body,var(--paper-font-body1_-_font-family,Roboto,system-ui,sans-serif));
  -webkit-font-smoothing:antialiased}
:host(.card){height:auto;--hv-text:var(--primary-text-color);--hv-dim:var(--secondary-text-color);--hv-faint:color-mix(in srgb,var(--secondary-text-color) 85%,transparent);
  --hv-surface:rgba(127,127,127,.1);--hv-surface-2:rgba(127,127,127,.18);--hv-line:var(--divider-color,rgba(127,127,127,.2));
  --hv-glass:rgba(127,127,127,.05);--hv-lower:rgba(127,127,127,.1);--hv-pill:rgba(127,127,127,.14);--hv-out:rgba(110,200,120,.1)}
*{box-sizing:border-box}[hidden]{display:none!important}
button{font:inherit;color:inherit;border:0;background:none;cursor:pointer;padding:0}
ha-icon{--mdc-icon-size:20px;display:inline-flex;align-items:center;justify-content:center;flex:none;width:var(--mdc-icon-size);height:var(--mdc-icon-size);line-height:0;vertical-align:middle}
.app{position:relative;display:flex;height:calc(100vh - var(--hv-top,0px));height:calc(100dvh - var(--hv-top,0px));overflow:hidden}
.rail{height:100%}
.bg{position:absolute;inset:0;z-index:0;background:var(--hv-bg,radial-gradient(1100px 650px at 12% -8%,#2a3e66 0%,transparent 62%),radial-gradient(900px 600px at 108% 6%,#3a2a58 0%,transparent 55%),radial-gradient(800px 500px at 60% 120%,#123a3a 0%,transparent 60%),linear-gradient(160deg,#0c111d,#111a2c 50%,#0a0e17));background-size:cover;background-position:center}
.glass{background:var(--hv-glass);border:1px solid var(--hv-line);border-radius:var(--hv-r)}
.blur .glass,.blur .rail{-webkit-backdrop-filter:blur(18px) saturate(140%);backdrop-filter:blur(18px) saturate(140%)}
/* Navigation */
.rail{position:relative;z-index:2;width:88px;flex:none;display:flex;flex-direction:column;align-items:center;gap:4px;padding:14px 0 12px;background:rgba(8,12,20,.55);border-right:1px solid var(--hv-line);overflow-y:auto;scrollbar-width:none}
.logo{display:flex;flex-direction:column;align-items:center;gap:2px;margin-bottom:12px}
.logo svg{width:40px;height:40px}.logo small{font-size:12px;color:var(--hv-faint);letter-spacing:.04em}
.nav{width:72px;padding:9px 0 7px;border-radius:16px;display:flex;flex-direction:column;align-items:center;gap:4px;color:var(--hv-dim);font-size:12px;line-height:1.1;text-align:center;transition:background .2s,color .2s}
.nav:hover{background:rgba(255,255,255,.05)}
.nav.active{background:rgba(255,255,255,.1);color:var(--hv-text)}.nav.active ha-icon{color:var(--hv-accent)}
.nav ha-icon{--mdc-icon-size:22px}
.rail hr{width:44px;border:0;border-top:1px solid var(--hv-line);margin:8px 0}
.rail .grow{flex:1}
.main{position:relative;z-index:1;flex:1;overflow-y:auto;overflow-x:hidden;padding:22px 28px 48px}
.wrap{width:100%;margin:0}
/* Niedriges Fenster am Computer: Leiste enger; „Einstellungen“ bleibt unten immer erreichbar */
.app:not(.narrow) .rail:not(.wnav) .nend{position:sticky;bottom:-12px;z-index:1;flex:none;background:#121826}
.app:not(.narrow) .rail:not(.wnav) .nend.active{background:#2a3040}
@media (max-height:980px){
.app:not(.narrow):not(.dense) .rail:not(.wnav){gap:1px;padding-top:8px}
.app:not(.narrow):not(.dense) .rail:not(.wnav) .nav{padding:6px 0 5px;gap:2px}
.app:not(.narrow) .rail:not(.wnav) .logo{margin-bottom:4px}.app:not(.narrow) .rail:not(.wnav) .logo svg{width:32px;height:32px}
.app:not(.narrow) .rail:not(.wnav) hr{margin:4px 0}
}
/* Kopfzeile */
.top{display:flex;align-items:flex-end;gap:18px;flex-wrap:wrap}
.menu{display:none;width:40px;height:40px;border-radius:12px;align-items:center;justify-content:center;background:var(--hv-surface)}
.greet{font-size:14px;color:var(--hv-dim)}
.clock{font-size:46px;font-weight:300;line-height:1;letter-spacing:-.02em;font-variant-numeric:tabular-nums}
.date{font-size:14px;color:var(--hv-dim);margin-top:4px}
.top .sp{flex:1}
.weather{display:flex;align-items:center;gap:10px;padding:10px 16px;border-radius:18px}
.weather ha-icon{--mdc-icon-size:30px;color:var(--hv-warm)}.weather .wt{font-size:24px;font-weight:300}.weather .wc{font-size:12px;color:var(--hv-dim)}
.persons{display:flex;gap:6px}
.person{width:40px;height:40px;border-radius:50%;display:grid;place-items:center;font-size:14px;font-weight:600;background:var(--hv-surface-2);border:2px solid rgba(255,255,255,.15);overflow:hidden;opacity:.6}
.person.home{border-color:var(--hv-ok);opacity:1}.person img{width:100%;height:100%;object-fit:cover}
.person{position:relative}.person .eta{position:absolute;left:0;right:0;bottom:0;font-size:12px;line-height:13px;font-weight:700;text-align:center;background:var(--hv-accent);color:#fff}
.person .ortq{position:absolute;left:0;right:0;bottom:0;font-size:12px;line-height:13px;font-weight:700;text-align:center;background:var(--hv-warm);color:#14100a}
.person:has(.eta){opacity:1}.person .eta.soon{background:var(--hv-ok)}
.notice{margin:0 0 14px;padding:10px 14px;border-radius:14px;background:rgba(255,196,87,.14);border:1px solid rgba(255,196,87,.35);font-size:13px}
/* Status-Chips */
.chips{display:flex;gap:8px;flex-wrap:wrap;margin:18px 0 20px}
.chip{display:flex;align-items:center;gap:8px;padding:6px 14px 6px 6px;border-radius:999px;background:var(--hv-glass);border:1px solid var(--hv-line);font-size:13px;transition:transform .15s}
.chip:active{transform:scale(.97)}
.chip .ic{width:28px;height:28px;border-radius:50%;display:grid;place-items:center;background:var(--hv-surface-2)}
.chip .ic ha-icon{--mdc-icon-size:17px}
.chip.warm .ic{background:rgba(255,196,87,.2);color:var(--hv-warm)}.chip.alert .ic{background:rgba(255,107,91,.2);color:var(--hv-alert)}
.chip.ok .ic{background:rgba(79,209,139,.18);color:var(--hv-ok)}.chip.heat .ic{background:rgba(255,138,61,.2);color:var(--hv-heat)}
.chip.dim{color:var(--hv-dim)}
/* Handy, „Komfort“: Auffälliges oben, der Rest in einer Zeile zum Wischen */
.chips.auf{margin:14px 0 8px}.chips.auf .chip.ok{display:none}
.chips.wisch{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;margin:0 -12px 14px 0;padding-right:28px;-webkit-mask-image:linear-gradient(90deg,#000 88%,transparent);mask-image:linear-gradient(90deg,#000 88%,transparent)}
.chips.wisch .chip{flex:none}
.chip.alert{border-color:rgba(255,107,91,.35)}
/* Hausschnitt */
.house{position:relative;margin:0 auto}
.roof{position:relative;height:110px;margin:0 2px -1px;cursor:pointer}
.roof>svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
.roof .shape{fill:rgba(255,255,255,.045);stroke:var(--hv-line);stroke-width:1.2;vector-effect:non-scaling-stroke}
.roof .pv{fill:rgba(99,150,255,.16);stroke:rgba(140,180,255,.35);stroke-width:1;vector-effect:non-scaling-stroke;transition:fill .6s}
.roof .pvl{stroke:rgba(140,180,255,.25);stroke-width:1;vector-effect:non-scaling-stroke}
.roof.producing .pv{fill:rgba(120,180,255,.42);filter:drop-shadow(0 0 6px rgba(120,180,255,.55))}
.roof .sun{position:absolute;left:6%;top:-6px;color:var(--hv-faint);transition:color .6s}
.roof .sun ha-icon{--mdc-icon-size:30px}
.roof.producing .sun{color:var(--hv-warm);filter:drop-shadow(0 0 10px rgba(255,196,87,.7))}
.energy{position:absolute;left:0;right:0;bottom:10px;display:flex;justify-content:center;gap:8px;flex-wrap:wrap;padding:0 18%}
.ep{display:flex;align-items:center;gap:6px;padding:5px 11px;border-radius:999px;background:var(--hv-pill,rgba(0,0,0,.38));border:1px solid var(--hv-line);font-size:12px;color:var(--hv-dim);white-space:nowrap}
.ep b{color:var(--hv-text);font-weight:600;font-variant-numeric:tabular-nums}.ep ha-icon{--mdc-icon-size:16px}
.ep-pv ha-icon{color:var(--hv-warm)}.ep-battery ha-icon{color:var(--hv-ok)}.ep-power ha-icon{color:var(--hv-cool)}
.roof .rtitle{position:absolute;left:0;right:0;top:60px;text-align:center;font-size:12px;letter-spacing:.2em;text-transform:uppercase;color:var(--hv-faint)}
.frame{border:1px solid var(--hv-line);border-radius:0 0 6px 6px;overflow:hidden}
.frame.lower{border-radius:0 0 22px 22px;border-top:0;background:var(--hv-lower,rgba(0,0,0,.22))}
.floor{display:flex;background:var(--hv-glass)}
.floor+.floor{border-top:1px dashed var(--hv-line)}
.flabel{width:60px;flex:none;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;padding:12px 0;border-right:1px solid var(--hv-line);color:var(--hv-dim)}
.fname{writing-mode:vertical-rl;transform:rotate(180deg);font-size:12px;letter-spacing:.16em;text-transform:uppercase;font-weight:600;color:var(--hv-text);white-space:nowrap;max-height:180px;overflow:hidden;text-overflow:ellipsis}
.fstat{display:flex;flex-direction:column;align-items:center;gap:6px;font-size:12px;font-variant-numeric:tabular-nums}
.fl-lw{display:flex;flex-direction:column;align-items:center;gap:1px}.fl-lw ha-icon{--mdc-icon-size:16px}.fl-lw.on{color:var(--hv-warm)}
.rooms{flex:1;display:grid;grid-template-columns:repeat(auto-fill,minmax(172px,1fr));gap:12px;padding:14px}
.ground{position:relative;height:16px;margin:0 -18px}
.ground::before{content:"";position:absolute;left:0;right:0;top:6px;height:4px;border-radius:2px;background:linear-gradient(90deg,transparent,rgba(110,200,120,.55) 12%,rgba(110,200,120,.55) 88%,transparent)}
.outdoor{margin-top:22px}
.outdoor .floor{border-radius:22px;border:1px solid rgba(110,200,120,.22);background:linear-gradient(180deg,var(--hv-out,rgba(40,80,50,.28)),var(--hv-glass))}
.outdoor .flabel{border-right-color:rgba(110,200,120,.2)}
.secttitle{display:flex;align-items:center;gap:10px;margin:28px 2px 12px;font-size:15px;font-weight:600}
.secttitle ha-icon{color:var(--hv-dim)}.secttitle .sp{flex:1}
/* Raumkachel */
.room{position:relative;min-height:132px;border-radius:18px;padding:12px 13px;background:linear-gradient(160deg,rgba(255,255,255,.09),rgba(255,255,255,.025));border:1px solid var(--hv-line);overflow:hidden;cursor:pointer;display:flex;flex-direction:column;transition:box-shadow .5s,border-color .5s,transform .15s}
:host(.card) .room{background:var(--hv-surface)}
.room:active{transform:scale(.985)}
.room .pic{position:absolute;inset:0;background-size:cover;background-position:center;opacity:.5}
.room .pic::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(8,12,20,.25),rgba(8,12,20,.88))}
.room::before{content:"";position:absolute;left:-20%;right:-20%;top:-60%;height:130%;background:radial-gradient(closest-side,rgba(255,196,87,.32),transparent);opacity:0;transition:opacity .6s;pointer-events:none}
.room.lit{border-color:rgba(255,196,87,.42);box-shadow:0 10px 30px -14px rgba(255,196,87,.55)}
.room.lit::before{opacity:1}
.room-head{position:relative;display:flex;align-items:center;gap:7px}
.room-head .ri{--mdc-icon-size:18px;color:var(--hv-dim)}.room.lit .ri{color:var(--hv-warm)}
.rname{font-size:14px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.room-alerts{margin-left:auto;display:flex;align-items:center;gap:4px}
.al{display:flex;align-items:center;gap:1px;font-size:12px}.al ha-icon{--mdc-icon-size:16px}
.al-win{color:var(--hv-alert)}.al-heat{color:var(--hv-heat)}
.pulse{display:block;width:8px;height:8px;border-radius:50%;background:var(--hv-accent);box-shadow:0 0 0 0 rgba(90,160,255,.6);animation:pulse 2s infinite}
/* Dauerhafte Animationen ruhen, solange sie niemand sieht (Klasse „still“: bisherige Seite unterhalb des Bildschirms, Bildschirmschoner);
   sonst zeichnet der Browser ununterbrochen neu. Nur Zierde aufzählen: Alarme und einmalige Übergänge laufen weiter. */
.still :is(.pulse,.efd,.wbic,.flame,.pump em,.gpmot,.gpflow path,.dzep .f,.dnring,.dzw>i){animation-play-state:paused!important}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(90,160,255,.55)}70%{box-shadow:0 0 0 8px rgba(90,160,255,0)}100%{box-shadow:0 0 0 0 rgba(90,160,255,0)}}
.room-clim{position:relative;margin-top:auto;display:flex;align-items:baseline;gap:10px;padding-top:10px}
.rt{font-size:28px;font-weight:300;letter-spacing:-.02em;font-variant-numeric:tabular-nums}.rh{font-size:12px;color:var(--hv-dim)}
.room-foot{position:relative;display:flex;gap:6px;margin-top:8px;min-height:0}
.mini{white-space:nowrap;display:flex;align-items:center;gap:4px;padding:4px 9px;border-radius:999px;background:rgba(0,0,0,.28);border:1px solid var(--hv-line);font-size:12px;color:var(--hv-dim);font-variant-numeric:tabular-nums}
:host(.card) .mini{background:var(--hv-surface)}
.mini ha-icon{--mdc-icon-size:15px}.mini.on{background:rgba(255,196,87,.18);color:var(--hv-warm);border-color:rgba(255,196,87,.38)}
/* Seiten */
.ptitle{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin-bottom:18px}
.ptitle h1{margin:0;font-size:30px;font-weight:400;letter-spacing:-.01em}
.ptitle .psub{color:var(--hv-dim);font-size:14px}.ptitle .sp{flex:1}
.pbtn{display:inline-flex;align-items:center;gap:7px;padding:9px 15px;border-radius:12px;background:var(--hv-surface-2);border:1px solid var(--hv-line);font-size:13px;white-space:nowrap}
.pbtn:hover{background:rgba(255,255,255,.15)}.pbtn.on{background:rgba(255,196,87,.2);color:var(--hv-warm);border-color:rgba(255,196,87,.38)}
.pbtn.primary{background:var(--hv-accent);color:#fff;border-color:transparent}
.pbtn ha-icon{--mdc-icon-size:18px}
.iconbtn{width:40px;height:40px;border-radius:12px;display:grid;place-items:center;background:rgba(0,0,0,.3);border:1px solid var(--hv-line)}
.fhead{display:flex;align-items:center;gap:10px;margin:26px 2px 12px;font-size:13px;letter-spacing:.14em;text-transform:uppercase;color:var(--hv-dim);font-weight:600}
.fhead .sp{flex:1;height:1px;background:var(--hv-line)}
.fhead .pbtn{letter-spacing:0;text-transform:none;font-weight:400}
/* Raumseite */
.hero{position:relative;overflow:hidden;padding:16px 20px 18px;min-height:190px;display:flex;flex-direction:column;margin-bottom:18px}
.hero .pic{position:absolute;inset:0;background-size:cover;background-position:center;opacity:.55}
.hero .pic::after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(8,12,20,.9),rgba(8,12,20,.45) 60%,rgba(8,12,20,.7))}
.hero>*{position:relative}
.hero-top{display:flex;align-items:center;gap:10px}.hero-top .crumb{font-size:13px;color:var(--hv-dim);letter-spacing:.1em;text-transform:uppercase}.hero-top .sp{flex:1}
.hero-main{display:flex;align-items:flex-end;gap:18px;flex-wrap:wrap;margin-top:auto;padding-top:22px}
.hero h1{margin:0;font-size:38px;font-weight:400;letter-spacing:-.01em;display:flex;align-items:center;gap:12px}
.hero h1 ha-icon{--mdc-icon-size:34px;color:var(--hv-dim)}
.hero-clim{display:flex;gap:16px;margin-top:6px;color:var(--hv-dim);font-size:15px;font-variant-numeric:tabular-nums}.hero-clim .ht{color:var(--hv-text);font-size:22px;font-weight:300}
.hero-badges{display:flex;gap:6px;flex-wrap:wrap;margin-top:12px}
.badge{display:inline-flex;align-items:center;gap:6px;padding:5px 11px;border-radius:999px;font-size:12px;background:var(--hv-surface-2)}
.badge ha-icon{--mdc-icon-size:15px}.badge.alert{background:rgba(255,107,91,.2);color:#ffb0a6}.badge.acc{background:rgba(90,160,255,.2)}.badge.heat{background:rgba(255,138,61,.2);color:#ffc29a}
.hero-acts{display:flex;gap:8px;flex-wrap:wrap;margin-left:auto}
.sections{columns:360px;column-gap:16px}
.sgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(340px,100%),1fr));gap:16px;align-items:start}
.sgrid>*{min-width:0}
.sgrid .section{margin-bottom:0}
.narrow .sgrid{grid-template-columns:minmax(0,1fr)}
/* Große Monitore (Klasse w2 am Rahmen, ab 1500 px Inhaltsbreite, gesetzt in panel.js): Seiten zweispaltig.
   .p2 = Hauptspalte .p2l und Seitenspalte .p2r; .p2x reicht über beide Zeilen. Darunter untereinander in Quelltext-Reihenfolge. */
.p2{display:flex;flex-direction:column;gap:16px}
.p2>*{min-width:0}.p2>*>:first-child{margin-top:0}.p2>*>:last-child{margin-bottom:0}.p2>*>.section{display:block}
.p2r{display:flex;flex-direction:column;gap:16px}.p2r>*{margin-top:0!important;margin-bottom:0!important}
.dense .p2,.dense .p2r{gap:12px}.dense .pcards{gap:12px;margin-bottom:12px}
.w2 .p2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);grid-template-rows:auto 1fr;align-items:start}
.w2 .p2.breit{grid-template-columns:minmax(0,3fr) minmax(0,2fr)}
.w2 .p2>.p2l{grid-column:1}.w2 .p2>.p2r{grid-column:2}.w2 .p2>.p2x{grid-row:1/span 2}
/* Karten paarweise (Energie): breite Karten .voll über alle Spalten; sehr breite Monitore bekommen eine dritte Spalte */
.pcards{display:grid;grid-template-columns:minmax(0,1fr);gap:16px;align-items:start;margin-bottom:16px}
.pcards>*,.pcards>.voll>*,.pstapel>*{margin:0!important}
.pstapel{display:flex;flex-direction:column;gap:16px;min-width:0}.dense .pstapel{gap:12px}
/* Klima: Luftqualität und Lüftung nebeneinander, wenn der Platz reicht */
.kpaar{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:16px;margin-bottom:16px}
.dense .kpaar{gap:12px;margin-bottom:12px}.kpaar>*{margin:0!important}
.sgrid+.sgrid{margin-top:16px}
.w2 .pcards{grid-template-columns:repeat(auto-fill,minmax(min(100%,720px),1fr));grid-auto-flow:row dense}
.w2 .pcards>.voll{grid-column:1/-1}
/* Etagen nebeneinander (Licht, Beschattung, Kontakte), ab ca. 2200 px drei */
.w2 .etagen.multi{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,720px),1fr));gap:0 16px;align-items:start}
.w2 .etagen.multi>.etage{min-width:0}
.section{break-inside:avoid;margin-bottom:16px;display:inline-block;width:100%}
.shead{display:flex;align-items:center;gap:10px;padding:13px 16px 4px}
.shead ha-icon{color:var(--hv-dim);--mdc-icon-size:19px}
.shead .st{font-size:15px;font-weight:600}.shead .gc{font-size:12px;color:var(--hv-dim)}.shead .sp{flex:1}
.shead.alert .gc{color:var(--hv-alert)}
.gbtn{display:inline-flex;align-items:center;gap:5px;padding:5px 10px;border-radius:10px;background:var(--hv-surface-2);font-size:12px}
.gbtn ha-icon{--mdc-icon-size:16px}
.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(146px,1fr));gap:8px;padding:8px 12px 14px}
/* Kacheln */
.tile{position:relative;display:flex;flex-direction:column;gap:3px;padding:11px 12px 12px;border-radius:16px;background:var(--hv-surface);border:1px solid transparent;cursor:pointer;overflow:hidden;min-height:84px;user-select:none;-webkit-user-select:none;transition:background .25s,border-color .25s,transform .12s}
.tile:active{transform:scale(.98)}
.tile.wide{grid-column:span 2}
.tile.on{background:var(--hv-surface-2)}
.tile.unavail{opacity:.42}
.trow{position:relative;z-index:1;display:flex;align-items:center;gap:8px;margin-bottom:5px}
.tic{width:36px;height:36px;flex:none;border-radius:12px;display:grid;place-items:center;background:var(--hv-surface-2);transition:background .25s,color .25s}
.tname{position:relative;z-index:1;font-size:13px;font-weight:500;line-height:1.25;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
.tsub{position:relative;z-index:1;font-size:12px;color:var(--hv-faint)}
.tstate,.tmeta{position:relative;z-index:1;font-size:12px;color:var(--hv-dim);font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tmeta{color:var(--hv-text)}
.tbig{margin-left:auto;font-size:20px;font-weight:300;font-variant-numeric:tabular-nums;white-space:nowrap}
.sp{flex:1}
.fill{position:absolute;left:0;top:0;bottom:0;width:0;pointer-events:none;transition:width .45s ease}
.tile.light .fill{background:linear-gradient(90deg,rgba(255,196,87,.24),rgba(255,196,87,.07))}
.tile.light.on{border-color:rgba(255,196,87,.32)}
.tile.light.on .tic{color:var(--lc,var(--hv-warm));background:rgba(255,196,87,.18)}
.tile.switch.on .tic{color:var(--hv-accent);background:rgba(90,160,255,.2)}
.tile.cover .cfill{background:linear-gradient(90deg,rgba(99,199,255,.16),rgba(99,199,255,.04))}
.tile.cover.on .tic{color:var(--hv-cool);background:rgba(99,199,255,.18)}
.tile.climate.heating .tic{color:var(--hv-heat);background:rgba(255,138,61,.2)}
.tile.climate.heating{border-color:rgba(255,138,61,.3)}
.tile.media.on .tic{color:var(--hv-accent);background:rgba(90,160,255,.2)}
.tile.media .tic{position:relative;overflow:hidden}
.tile.media .tic .mcov{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.tile.media [hidden]{display:none}
.mvol{position:relative;z-index:2;display:flex;align-items:center;gap:6px;margin-top:8px;color:var(--hv-dim)}
.mvol .mvv{min-width:44px;text-align:center;font-size:13px;color:var(--hv-text);font-variant-numeric:tabular-nums}
.tile.alert{border-color:rgba(255,107,91,.42)}
.tile.alert .tic{color:var(--hv-alert);background:rgba(255,107,91,.2)}
.tile.presence.on .tic{color:var(--hv-accent);background:rgba(90,160,255,.2)}
.tile.scene .tic{color:#c79bff}
.tile.flash{animation:flash .7s}
@keyframes flash{0%{background:rgba(199,155,255,.35)}100%{background:var(--hv-surface)}}
.tile.batt .bar{position:relative;z-index:1;height:5px;border-radius:3px;background:var(--hv-surface-2);overflow:hidden;margin-top:6px}
.tile.batt .bar i{display:block;height:100%;background:var(--hv-ok);border-radius:3px}
.tile.batt.low .bar i{background:var(--hv-warm)}.tile.batt.crit .bar i{background:var(--hv-alert)}
.tile.batt.crit .tic{color:var(--hv-alert)}.tile.batt.low .tic{color:var(--hv-warm)}
.ctrls{position:relative;z-index:1;display:flex;gap:6px;margin-top:8px}
.btn{flex:1;height:34px;border-radius:10px;background:rgba(255,255,255,.08);display:grid;place-items:center;transition:background .15s}
:host(.card) .btn{background:var(--hv-surface-2)}
.btn:hover{background:rgba(255,255,255,.16)}.btn:active{background:rgba(255,255,255,.24)}
.btn.sm{flex:none;width:34px;height:34px}
.btn ha-icon{--mdc-icon-size:18px}
.crow{position:relative;z-index:1;display:flex;align-items:center;gap:6px;margin-top:6px}
.ttarget{min-width:52px;text-align:center;font-size:16px;font-variant-numeric:tabular-nums}
.lockbtn{position:relative;z-index:1;flex:none;margin-top:8px;height:32px;padding:0 12px;font-size:12px}
.slider{position:relative;z-index:2;width:100%;margin:8px 0 0;height:22px;accent-color:var(--hv-warm);cursor:pointer}
.tile.camera{padding:0;min-height:0}
.cam{position:relative;aspect-ratio:16/9;background:#05070c}
.cam img{width:100%;height:100%;object-fit:cover;display:block;opacity:0;transition:opacity .3s}
.cam img.ready{opacity:1}
.camname{position:absolute;left:10px;bottom:8px;display:flex;align-items:center;gap:6px;font-size:12px;padding:4px 9px;border-radius:999px;background:rgba(0,0,0,.55)}
.camname ha-icon{--mdc-icon-size:15px}
.empty{padding:40px 20px;text-align:center;color:var(--hv-dim)}
.empty ha-icon{--mdc-icon-size:42px;display:block;margin:0 auto 10px;color:var(--hv-faint)}
/* Einstellungen */
.set{padding:18px 20px;margin-bottom:16px}
.set h2{margin:0 0 4px;font-size:17px;font-weight:600;display:flex;align-items:center;gap:8px}
.set h2 ha-icon{color:var(--hv-accent)}
.set p.hint{margin:0 0 14px;color:var(--hv-dim);font-size:13px;line-height:1.45}
.srow{display:flex;align-items:center;gap:10px;padding:8px 0;border-top:1px solid var(--hv-line);flex-wrap:wrap}
.srow:first-of-type{border-top:0}
.srow .lbl{flex:1;min-width:160px;font-size:14px}.srow .lbl small{display:block;color:var(--hv-dim);font-size:12px;margin-top:2px}
.srow.sub{padding-left:34px}
.inp{background:rgba(0,0,0,.3);border:1px solid var(--hv-line);border-radius:10px;color:var(--hv-text);padding:9px 11px;font:inherit;font-size:13px;min-width:0}
.inp.w{width:280px;max-width:100%}.inp.s{width:90px}
.sbtn{width:34px;height:34px;border-radius:10px;display:grid;place-items:center;background:var(--hv-surface-2)}
.sbtn:hover{background:rgba(255,255,255,.18)}.sbtn:disabled{opacity:.28;cursor:default;background:var(--hv-surface)}.sbtn.on{color:var(--hv-accent)}.sbtn.danger:hover{background:rgba(255,107,91,.3)}
.sbtn ha-icon{--mdc-icon-size:18px}
.pins{display:flex;flex-wrap:wrap;gap:6px;width:100%;padding-left:34px}
.simlist{margin:4px 0 0;padding:0;list-style:none;display:grid;gap:2px;font-size:12px;color:var(--hv-dim)}.simlist b{font-variant-numeric:tabular-nums;margin-right:6px;color:inherit;font-weight:600}.simlist .err{color:#ff8a7a}.simlist .skip{opacity:.65}.simmore summary{cursor:pointer;font-size:12px;color:var(--hv-dim);margin-top:4px}
.pin{display:inline-flex;align-items:center;gap:4px;padding:4px 4px 4px 10px;border-radius:999px;background:var(--hv-surface-2);font-size:12px}
.pin button{width:22px;height:22px;border-radius:50%;display:grid;place-items:center}.pin button:hover{background:rgba(255,107,91,.35)}
.pin ha-icon{--mdc-icon-size:14px}
/* Einstellungen: Seitenleiste mit Bereichen und Abschnitten, rechts ein Abschnitt; am Handy Liste → Abschnitt */
/* nur die Einstellungen (slist/sdetail): sonst galt die Seitenleiste mit 260 px für jedes Raster .sgrid (Sicherheit, Licht, Batterien) */
.sgrid.slist,.sgrid.sdetail{grid-template-columns:260px minmax(0,1fr);gap:18px}
.stab .tprob{min-width:18px;height:18px;padding:0 5px;border-radius:9px;background:var(--hv-warm);color:#1a1205;font-size:12px;line-height:18px;text-align:center;letter-spacing:0}
.narrow .sgrid{grid-template-columns:minmax(0,1fr)}
.sadv{border-top:1px solid var(--hv-line)}
.sadv>summary{display:flex;align-items:center;gap:6px;padding:9px 0;cursor:pointer;list-style:none;font-size:13px;color:var(--hv-dim)}
.sadv>summary::-webkit-details-marker{display:none}
.sadv>summary ha-icon{--mdc-icon-size:16px}
.sadv>.srow:first-of-type{border-top:1px solid var(--hv-line)}
.fl-title{margin:14px 0 2px;font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--hv-dim);display:flex;align-items:center;gap:8px}
.tgl{position:relative;width:44px;height:26px;flex:none}
.tgl input{opacity:0;width:0;height:0}
.tgl span{position:absolute;inset:0;border-radius:13px;background:var(--hv-surface-2);transition:background .2s;cursor:pointer}
.tgl span::after{content:"";position:absolute;left:3px;top:3px;width:20px;height:20px;border-radius:50%;background:#fff;transition:transform .2s}
.tgl input:checked+span{background:var(--hv-accent)}.tgl input:checked+span::after{transform:translateX(18px)}
.instant{display:inline-flex;align-items:center;gap:2px;margin-left:6px;padding:1px 7px 1px 4px;border-radius:999px;font-size:12px;font-weight:500;line-height:16px;vertical-align:middle;white-space:nowrap;color:#ffc457;background:rgba(255,196,87,.12);border:1px solid rgba(255,196,87,.3)}
.instant ha-icon{--mdc-icon-size:12px}
.toast{position:fixed;left:50%;bottom:28px;transform:translateX(-50%);padding:10px 16px;border-radius:12px;background:rgba(20,24,34,.95);border:1px solid var(--hv-line);font-size:13px;z-index:20;box-shadow:0 10px 30px rgba(0,0,0,.4)}
/* ====== Kompakt-Modus ====== */
.dense .main{padding:14px 20px 32px}
.dense:not(.narrow) .rail{width:66px;padding-top:10px}
.dense:not(.narrow) .nav{width:50px;padding:11px 0;gap:0}
.dense:not(.narrow) .nav span{display:none}
.dense .logo{margin-bottom:8px}.dense .logo svg{width:34px;height:34px}
.dtop{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin-bottom:12px}
.dtop .clockbox{display:flex;flex-direction:column;justify-content:center;line-height:1.05;min-width:90px;min-height:var(--dtop-h)}
/* Wetter/Personen oben halten, auch wenn die Chips mehrzeilig umbrechen: gleiche Höhe wie die Uhr, oben ausgerichtet */
.dtop{--dtop-h:48px}.dtop .hright{align-self:flex-start;min-height:var(--dtop-h)}
.dtop .clock{font-size:30px}.dtop .date{font-size:12px;margin-top:3px;white-space:nowrap}
.dtop .chips{margin:0;gap:6px;flex:0 1 auto}
.dtop .chip{padding:3px 11px 3px 3px;font-size:12.5px;gap:6px}.dtop .chip .ic{width:24px;height:24px}.dtop .chip .ic ha-icon{--mdc-icon-size:15px}
.dtop .weather{padding:5px 12px 5px 8px;border-radius:999px;gap:6px}.dtop .weather ha-icon{--mdc-icon-size:22px}.dtop .weather .wt{font-size:16px}
.dtop .person{width:32px;height:32px;font-size:12px}
.roofc{position:relative;height:40px;margin:0 2px -1px;cursor:pointer}
.roofc>svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
.roofc .shape{fill:rgba(255,255,255,.04);stroke:var(--hv-line);stroke-width:1.2;vector-effect:non-scaling-stroke}
.roofc .energy{bottom:6px;padding:0 10%;gap:6px}
.roofc .sun{position:absolute;left:5%;bottom:6px;color:var(--hv-faint);transition:color .6s}.roofc .sun ha-icon{--mdc-icon-size:20px}
.roofc.producing .sun{color:var(--hv-warm);filter:drop-shadow(0 0 8px rgba(255,196,87,.7))}
.dense .ep{padding:3px 10px;font-size:12px;background:rgba(10,14,22,.7)}
.dense .flabel{width:38px;gap:6px;padding:8px 0}
.dense .fname{font-size:12px;letter-spacing:.12em}
.dense .fl-t{display:none}
.fbody{flex:1;min-width:0;display:flex;flex-direction:column;gap:8px;padding:10px}
.dense .rooms{padding:0;gap:8px;grid-template-columns:repeat(auto-fill,minmax(150px,1fr))}
/* Cockpit: Kacheln füllen die Zeile. Wunschbreite = Platz durch Anzahl der Räume (--n), mindestens 200 px (Namen passen), höchstens 300 px */
.app:not(.narrow) .cmain .rooms{grid-template-columns:repeat(auto-fill,minmax(max(200px,min(300px,(100% - (var(--n,6) - 1)*8px)/var(--n,6) - 1px)),1fr))}
.dense .room{min-height:0;padding:9px 11px 9px;border-radius:14px}
.dense .room-head .ri{--mdc-icon-size:16px}.dense .rname{font-size:13px}
.dense .room-clim{padding-top:4px;gap:8px}.dense .rt{font-size:23px}
.dense .room-foot{margin-top:5px}.dense .room-foot:not(:has(:not([hidden]))){display:none}
.dense .mini.ml:not(.on){padding:4px 6px}
.rchips{display:flex;flex-wrap:wrap;gap:6px}
.rchip{position:relative;display:inline-flex;align-items:center;gap:7px;min-height:34px;padding:3px 4px 3px 10px;border-radius:11px;background:var(--hv-surface);border:1px solid var(--hv-line);cursor:pointer;transition:border-color .4s,background .4s}
.rchip:not(:has(.ml)){padding-right:11px}
.rchip .ri{--mdc-icon-size:16px;color:var(--hv-dim)}
.rchip .rname{font-size:12.5px;font-weight:500}
.rchip .rt{font-size:12px;color:var(--hv-dim);font-weight:400;letter-spacing:0}
.rchip .room-alerts{margin-left:0}.rchip .room-alerts:not(:has(:not([hidden]))){display:none}
.rchip .mini{padding:3px 6px;background:transparent;border-color:transparent}.rchip .mini.on{background:rgba(255,196,87,.18);border-color:rgba(255,196,87,.38)}
.rchip.lit{border-color:rgba(255,196,87,.42);background:rgba(255,196,87,.09)}.rchip.lit .ri{color:var(--hv-warm)}
.dense .outdoor{margin-top:12px}.dense .outdoor .floor{border-radius:16px;align-items:center}
.dense .outdoor .flabel{width:auto;padding:0 2px 0 14px;border-right:0}
.dense .outdoor .fname{writing-mode:horizontal-tb;transform:none}
.dense .outdoor .fstat{display:none}
.dense .ground{height:12px}.dense .ground::before{top:4px}
.dense .frame.lower{border-radius:0 0 16px 16px}
.house.tabs .flabel{display:none}
.house.tabs .frame{border-radius:0 0 16px 16px}.house.tabs .frame.out .floor{background:linear-gradient(180deg,var(--hv-out,rgba(40,80,50,.28)),var(--hv-glass))}
.ftabs{display:flex;gap:6px;overflow-x:auto;margin:8px 0;scrollbar-width:none}
.ftab{padding:6px 14px;border-radius:999px;background:var(--hv-surface);border:1px solid var(--hv-line);font-size:13px;white-space:nowrap;color:var(--hv-dim)}
.ftab.active{background:var(--hv-surface-2);color:var(--hv-text);border-color:rgba(255,255,255,.28)}
.house.tabs .roofc{margin-bottom:0}
.dense .secttitle{margin:18px 2px 8px;font-size:14px}
.rows.favrows{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:6px;padding:10px}
.hero.slim{min-height:0;padding:9px 12px;margin-bottom:10px;border-radius:16px}
.hrow{position:relative;display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.hero.slim h1{font-size:22px;gap:8px;white-space:nowrap}.hero.slim h1 ha-icon{--mdc-icon-size:22px}
.hero.slim .hero-clim{margin:0;font-size:13px;gap:8px;align-items:baseline}.hero.slim .hero-clim .ht{font-size:17px}
.hero.slim .crumb{font-size:12px;letter-spacing:.12em;color:var(--hv-faint)}
.hero.slim .hero-badges{margin:0}
.hero.slim .iconbtn{width:34px;height:34px;border-radius:10px}
.hero.slim .pbtn{padding:6px 10px;font-size:12.5px;border-radius:10px}
.schip{display:inline-flex;align-items:center;gap:5px;padding:5px 11px 5px 8px;border-radius:999px;background:rgba(199,155,255,.13);color:#dcc8ff;font-size:12px;border:1px solid rgba(199,155,255,.24)}
.schip ha-icon{--mdc-icon-size:15px}.schip.flash{animation:flash .7s}
.hero .schip{cursor:pointer}.schip.szadd{background:var(--hv-surface);color:var(--hv-dim);border-color:var(--hv-line)}
.szbar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:12px}
.vstrip{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 12px}
.vchip{display:inline-flex;align-items:center;gap:6px;padding:3px 11px 3px 3px;border-radius:999px;background:var(--hv-glass);border:1px solid var(--hv-line);font-size:12.5px;color:var(--hv-dim)}
.vchip .tic{width:24px;height:24px;border-radius:50%}.vchip .tic ha-icon{--mdc-icon-size:15px}
.vchip .tname{display:inline;font-size:12.5px;font-weight:400;-webkit-line-clamp:unset}
.vchip .tval,.vchip .tstate{position:static;color:var(--hv-text);font-weight:500;font-size:12.5px}
.narrow .vstrip{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}
.narrow .vchip{min-width:0}.narrow .vchip .tic{flex:none}.narrow .vchip .tname{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;text-align:left}
.vchip .tval:empty,.vchip .tstate:empty{display:none}
.vchip.on .tic{color:var(--hv-accent);background:rgba(90,160,255,.2)}
.vchip.alert{border-color:rgba(255,107,91,.45)}.vchip.alert .tic{color:var(--hv-alert);background:rgba(255,107,91,.2)}
.vchip.unavail{opacity:.45}
.dense .sections{column-gap:12px}.dense .section{margin-bottom:12px;border-radius:16px}
.dense .sgrid{gap:12px}
.dense .shead{padding:9px 12px 2px}.dense .shead .st{font-size:14px}
summary.shead{list-style:none;cursor:pointer;padding-bottom:9px}
summary.shead::-webkit-details-marker{display:none}
details[open]>summary.shead{padding-bottom:2px}
.chev{transition:transform .2s}details[open] .chev{transform:rotate(180deg)}
.rows{display:flex;flex-direction:column;gap:5px;padding:6px 8px 8px}
.tile.row{flex-direction:row;align-items:center;gap:9px;min-height:46px;padding:5px 8px 5px 5px;border-radius:12px;touch-action:pan-y}
.tile.row .tic{width:34px;height:34px;border-radius:10px}
.tn{position:relative;z-index:1;flex:1;min-width:0;display:flex;flex-direction:column}
.tile.row .tname{font-size:13px;-webkit-line-clamp:1;display:block;white-space:nowrap;text-overflow:ellipsis}
.tile.row .tsub{font-size:12px;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tile.row .tmeta{font-size:12px;color:var(--hv-dim)}
.tile.row .tstate{flex:none;font-size:12px}
/* Rollos: Zustand unter dem Namen */
.tile.row .tn>.tstate{flex:none;max-width:100%;text-align:left;white-space:nowrap}
/* Offene Fenster und Türen stehen in der Liste oben */
.rows>.tile.contact.alert,.tiles>.tile.contact.alert{order:-1}
.tile.row .tval{position:relative;z-index:1;font-size:15px;font-weight:300;font-variant-numeric:tabular-nums;white-space:nowrap}
.rbtns{position:relative;z-index:1;display:flex;align-items:center;gap:4px;flex:none}
.rbtns .btn{width:30px;height:30px;flex:none;border-radius:9px}
.rbtns .ttarget{min-width:44px;text-align:center;font-size:14px;font-variant-numeric:tabular-nums}
.tile.row .pill{position:relative;z-index:1;width:34px;height:20px;border-radius:10px;background:var(--hv-surface-2);flex:none;transition:background .2s}
.tile.row .pill::after{content:"";position:absolute;left:3px;top:3px;width:14px;height:14px;border-radius:50%;background:#c9d1de;transition:transform .2s}
.tile.row.on .pill{background:var(--hv-accent)}.tile.row.on .pill::after{transform:translateX(14px);background:#fff}
.tile.row.switch .tstate,.tile.row.scene .tstate{display:none}
.tile.row.batt .bar{flex:0 0 64px;margin:0}
.tile.row .lockbtn{margin:0;height:30px;flex:none}
.tile.row.dragging,.tile.row.dragging .fill{transition:none}
.tile.row.dragging{border-color:rgba(255,196,87,.6)}
.tile.row.light[data-dim]{cursor:ew-resize}
.rlist{padding:4px 2px;columns:300px;column-gap:0}
.rgroup{break-inside:avoid;display:inline-block;width:100%}
.rsub{display:flex;align-items:center;gap:8px;padding:9px 12px 2px;font-size:13px}
.rsub ha-icon{--mdc-icon-size:17px;color:var(--hv-dim)}.rsub .st{font-weight:600;cursor:pointer}.rsub .gc{font-size:12px;color:var(--hv-dim)}
.rgroup .rows{display:flex;flex-direction:column;gap:5px;padding:5px 10px 8px}
.only-on .tile.row.light:not(.on){display:none}
.only-on .rgroup:not(:has(.tile.light.on)){display:none}
.only-on .rlist:not(:has(.tile.light.on)){display:none}
.only-on .fhead:has(+ .rlist:not(:has(.tile.light.on))){display:none}
/* Breite Monitore: Räume im Raster statt Mehrspaltensatz (der stapelte wenige Räume in 2 Spalten), große Räume doppelt breit */
@media (min-width:1200px){.rlist{columns:auto;display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));align-items:start}
/* Räume rücken auf: Zeilen zu 4 px, jeder Raum belegt so viele, wie er hoch ist (--z = Gerätezeilen); höherer Inhalt dehnt die Zeilen */
.rlist{grid-auto-rows:minmax(4px,auto)}.rgroup{grid-row:span calc(12 + 13*var(--z,1))}.only-on .rgroup{grid-row:auto}
.rgroup.big{grid-column:span 2}.rgroup.big .rows{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}
.sgrid>.section.big{grid-column:span 2}
/* Lange Listen (Klasse lang, ab 8 Einträgen): ganze Breite, Einträge je nach Platz 2- oder 3-spaltig */
.sgrid>.section.lang{grid-column:1/-1}.wgrid:has(>.lang){max-width:none}.wgrid>.auform{max-width:980px}
.section.lang{container-type:inline-size}
@container (min-width:720px){.lang>.rows,.lang>.wlist{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:5px 14px;align-items:start}
.lang>.wlist{gap:0 28px;align-items:stretch}.lang>.wlist>.wrow:nth-child(2){border-top:0}}
@container (min-width:1200px){.lang>.rows,.lang>.wlist{grid-template-columns:repeat(3,minmax(0,1fr))}.lang>.wlist>.wrow:nth-child(3){border-top:0}}}
.ktable{padding:2px 0}
.ktable.withspark .khead,.ktable.withspark .krow{grid-template-columns:minmax(150px,230px) 70px 96px minmax(170px,440px) minmax(250px,1fr)}
.app.f-hoch .ktable.withspark .khead,.app.f-hoch .ktable.withspark .krow{grid-template-columns:minmax(110px,1.2fr) 60px 78px minmax(80px,1fr) 250px}
.kspark{position:relative;display:flex;align-items:center;gap:8px;height:44px;min-width:0;cursor:crosshair;touch-action:pan-y}
.kspark .spw{position:relative;flex:1;min-width:60px;height:38px;display:block}
.kspark svg{display:block;width:100%;height:100%;overflow:visible}
.kspark.none{cursor:default}
.room .kspark{margin:2px 0 4px;position:relative;z-index:1}
.narrow .krow .kna{display:none}
.ctrend{padding:12px 16px 10px;margin-bottom:16px}
.ctwrap{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,460px),1fr));gap:0 16px}.dense .ctwrap{gap:0 12px}
.cts.hot b{color:var(--hv-warm)}.cts.vent b{font-size:15px;line-height:1.45}.cts.vent.gut b{color:var(--hv-ok)}.cts.vent.nicht b{color:var(--hv-warm)}
.weather .wf{font-size:12px;color:var(--hv-dim);white-space:nowrap}.weather .wf:empty{display:none}.narrow .weather .wf,.dtop:not(.hk) .weather .wf,.hbar .weather .wf{display:none}
.weather.hint{box-shadow:inset 0 0 0 1px rgba(255,196,87,.45)}
.termin{display:flex;align-items:center;gap:8px;padding:8px 14px 8px 10px;border-radius:999px;font-size:14px;max-width:min(320px,40vw);min-width:0;flex:0 1 auto;color:inherit}
.termin[hidden]{display:none}.termin ha-icon{--mdc-icon-size:20px;color:var(--tc,var(--hv-dim));flex:none}
.termin .tmt{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.termin.hot{box-shadow:inset 0 0 0 1.5px var(--tc,#ffc457);font-weight:600}
.dtop .termin,.hbar .termin{padding:5px 12px 5px 8px;font-size:13px}
.narrow .termin:not(.hot){display:none}.narrow .termin{padding:5px 8px}.narrow .termin .tmt{display:none}
.shade{padding:14px 16px;margin-bottom:18px}
.fcs{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:8px}.narrow .fcs{gap:5px}.narrow .fc small{font-size:12px;white-space:normal;text-align:center;line-height:1.2}
.fc{display:flex;flex-direction:column;align-items:center;gap:3px;padding:8px 4px;border-radius:12px;background:var(--hv-surface-2);min-width:0}
.fc small{font-size:12px;color:var(--hv-dim);white-space:nowrap}.fc b{font-size:16px;font-weight:600}.fc ha-icon{--mdc-icon-size:24px;color:var(--hv-dim)}
.fc.hot b,.fc.hot ha-icon{color:var(--hv-warm)}.fcnone{color:var(--hv-dim)}
.fcast{padding:10px 12px 12px;margin-bottom:12px}.fcast.side{margin-bottom:0;border-radius:16px}
.fcast .fc{padding:6px 2px;gap:2px}.fcast .fc ha-icon{--mdc-icon-size:22px}.fcast .fc b{font-size:15px}
.fc .frain{color:var(--hv-cool)}
.fcast.side .fcs{gap:4px}.fcast.side .fc small{font-size:12px}
.appl{padding:10px 12px 12px;margin-bottom:12px}.appl.side{margin-bottom:0;border-radius:16px}
@keyframes aplspin{0%,80%{transform:rotate(0)}100%{transform:rotate(360deg)}}
.set p.hint.warn{color:var(--hv-warm)}
.svcal .svwaste ha-icon{color:var(--tc)}.svcal .svwaste.hot{padding:6px 14px;border-radius:999px;background:rgba(255,255,255,.07);box-shadow:inset 0 0 0 1.5px var(--tc);color:#fff;font-weight:600}
.cktog{display:inline-flex;align-items:center;gap:6px}.cktog small{font-size:12px;color:var(--hv-dim);margin-right:2px}
.khum{display:flex;flex-direction:column;min-width:0;line-height:1.2}.rdp{font-size:12px;color:var(--hv-faint);white-space:nowrap;font-variant-numeric:tabular-nums}
.room-clim:has(.rdp){flex-wrap:wrap}.room-clim .rdp{flex-basis:100%;margin:0}
.cty span{white-space:nowrap}.k-h .ctc{margin-left:42px}.narrow .k-h .ctc{margin-left:38px}
.dense .ctrend{padding:9px 12px 8px;margin-bottom:12px;border-radius:16px}
.ctl{display:inline-flex;align-items:baseline;gap:6px;font-size:13px;color:var(--hv-dim)}
.ctl i{width:14px;height:3px;border-radius:2px;align-self:center}.ctl.in i{background:#e26a1c}.ctl.out i{background:#2a9ad8}
.ctl b{color:var(--hv-text);font-weight:500;font-size:15px;font-variant-numeric:tabular-nums}
.ctstats{display:flex;flex-wrap:wrap;gap:6px 22px;margin:0 0 10px}
.cts{display:flex;flex-direction:column;min-width:0}.cts small{font-size:12px;color:var(--hv-dim)}
.cts b{font-size:18px;font-weight:400;font-variant-numeric:tabular-nums}.cts em{font-style:normal;font-size:12px;color:var(--hv-faint);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ctc{height:140px;margin:0 40px 18px 34px}.dense .ctc{height:110px}
.ctgrid line{stroke:var(--hv-line);stroke-width:1;vector-effect:non-scaling-stroke}
.cty span{position:absolute;right:calc(100% + 6px);white-space:nowrap;transform:translateY(-50%);font-size:12px;color:var(--hv-faint);font-variant-numeric:tabular-nums}
.trtip .tk{display:inline-flex;align-items:center;gap:5px;color:var(--hv-dim)}.trtip .tk i{width:8px;height:8px;border-radius:50%}.trtip .tk.in i{background:#e26a1c}.trtip .tk.out i{background:#2a9ad8}
.trtip .tk b{color:var(--hv-text);font-weight:500}
.ctrend.nodata .ctc{height:48px}.ctrend.nodata .cty,.ctrend.nodata .trx,.ctrend.nodata .ctend{display:none}
.narrow .ktable.withspark .krow{grid-template-columns:1fr auto auto}.narrow .krow .kspark{grid-column:1/-1;order:5}
.narrow .ctc{margin:0 34px 18px 30px}
.khead,.krow{display:grid;grid-template-columns:minmax(150px,230px) 70px 96px 1fr;align-items:center;gap:10px;padding:6px 14px}
.khead{font-size:12px;color:var(--hv-faint);padding-top:10px;padding-bottom:2px}
.krow+.krow{border-top:1px solid var(--hv-line)}
.kname{display:flex;align-items:center;gap:8px;font-size:13.5px;font-weight:500;cursor:pointer}.kname ha-icon{--mdc-icon-size:18px;color:var(--hv-dim)}
.krow .rt{font-size:18px;font-weight:300}.krow .rh{font-size:13px;color:var(--hv-dim)}
.kna{color:var(--hv-faint)}
.tile.row.kcell{background:none;border:0;min-height:0;padding:0}
.tile.row.kcell .tstate{min-width:56px}
.secsum{display:flex;align-items:center;gap:14px;padding:12px 16px;margin-bottom:12px;border-color:rgba(79,209,139,.3)}
.secsum .ssic{width:44px;height:44px;border-radius:14px;display:grid;place-items:center;background:rgba(79,209,139,.18);color:var(--hv-ok)}
.secsum .ssic ha-icon{--mdc-icon-size:26px}
.secsum .sst{font-size:18px;font-weight:500}.secsum .ssd{font-size:12.5px;color:var(--hv-dim);margin-top:2px}
.secsum.bad{border-color:rgba(255,107,91,.45)}.secsum.bad .ssic{background:rgba(255,107,91,.2);color:var(--hv-alert)}
.dense .ptitle{margin-bottom:10px}.dense .ptitle h1{font-size:24px}
.dense .fhead{margin:16px 2px 8px}
.narrow .khead{display:none}.narrow .krow{grid-template-columns:1fr auto auto}.narrow .krow .kcell,.narrow .krow .kna{grid-column:1/-1}
.narrow.dense .dtop .chips{order:5;width:100%}
.narrow .hero.slim h1{font-size:19px}
.narrow .hero.slim .pn,.narrow .hero.slim .sp{display:none}\n.narrow .hrow{gap:6px}.narrow .schip{padding:5px 9px 5px 7px}.narrow .hero.slim .pbtn{padding:6px 8px}
.narrow .roofc{height:auto;padding-top:16px}
.narrow .roofc .energy{position:relative;bottom:auto;padding:0 4% 6px}
.narrow .roofc .sun{bottom:auto;top:2px}
/* ====== Übersicht-Varianten ====== */
.cfhead{display:flex;align-items:center;gap:10px;padding:10px 14px 0}
.cfn{font-size:12px;letter-spacing:.14em;text-transform:uppercase;font-weight:600}
.cfhead .fstat{flex-direction:row;gap:12px;font-size:12px;color:var(--hv-dim)}
.cfhead .fl-lw{flex-direction:row;gap:3px}
.dense .cfhead .fl-t{display:inline}
.cockpit{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:12px;align-items:start}
.w2 .cockpit{grid-template-columns:minmax(0,1fr) 380px}
.cmain{display:flex;flex-direction:column;gap:12px;min-width:0}
.cfloor{border-radius:16px}
.cfloor .fbody{padding:10px 12px 12px}
.cfloor.out,.fcol.out{border-color:rgba(110,200,120,.22);background:linear-gradient(180deg,var(--hv-out,rgba(40,80,50,.28)),var(--hv-glass))}
.cside{display:flex;flex-direction:column;gap:12px;position:sticky;top:0}
.cside .secsum{margin:0;border-radius:16px;padding:12px 14px}
.cside .secsum .ssic{width:38px;height:38px;border-radius:12px}.cside .secsum .sst{font-size:16px}
.qhead{display:flex;align-items:center;gap:8px;padding:11px 14px 4px;font-size:13px;font-weight:600}
.qhead ha-icon{--mdc-icon-size:17px;color:var(--hv-dim)}
.ecard,.qcard,.sidec{border-radius:16px;padding-bottom:8px}
.ecard,.sidec[data-act]{cursor:pointer}
.ecard .sun{color:var(--hv-faint);transition:color .6s}.ecard.producing .sun{color:var(--hv-warm);filter:drop-shadow(0 0 8px rgba(255,196,87,.7))}
.ecard .sun ha-icon{--mdc-icon-size:18px;color:inherit}
.erow{display:flex;align-items:center;gap:10px;padding:6px 14px;font-size:13px;color:var(--hv-dim)}
.erow b{margin-left:auto;font-size:17px;font-weight:400;color:var(--hv-text);font-variant-numeric:tabular-nums}
.sidec .sides{font-size:12px;font-weight:600;color:var(--hv-alert)}
.erow small{font-size:12px;color:var(--hv-faint)}.erow b small{font-size:13px;color:var(--hv-dim)}
.erow.warn,.erow.warn b,.erow.warn ha-icon{color:var(--hv-alert)}
.erow.hs-tank ha-icon,.erow.hs-fire.on ha-icon,.erow.hs-solar.on ha-icon{color:var(--hv-warm)}.erow.hs-flow ha-icon{color:var(--hv-heat)}.erow.hs-ret ha-icon,.erow.hs-pump.on ha-icon{color:var(--hv-cool)}
.erow ha-icon{--mdc-icon-size:18px}.erow.ep-pv ha-icon{color:var(--hv-warm)}.erow.ep-battery ha-icon{color:var(--hv-ok)}.erow.ep-power ha-icon{color:var(--hv-cool)}
.qbtns{display:flex;flex-direction:column;gap:6px;padding:6px 10px}
.qbtn{display:flex;align-items:center;gap:10px;padding:9px 12px;border-radius:11px;background:var(--hv-surface);font-size:13px;text-align:left}
.qbtn:hover{background:var(--hv-surface-2)}.qbtn ha-icon{--mdc-icon-size:18px;color:var(--hv-dim)}
.qscenes{display:flex;flex-wrap:wrap;gap:6px;padding:4px 10px 4px}
.cside .rows{padding:4px 8px}
.ebar{display:flex;align-items:center;gap:8px;flex-wrap:wrap;padding:7px 10px;border-radius:14px;margin-bottom:12px}
.ebar-e{display:flex;align-items:center;gap:6px;flex-wrap:wrap;cursor:pointer}
.ebar .sun{color:var(--hv-faint);display:flex;transition:color .6s}.ebar .sun ha-icon{--mdc-icon-size:20px}
.ebar-e.producing .sun{color:var(--hv-warm);filter:drop-shadow(0 0 8px rgba(255,196,87,.7))}
.pbtn.sm{padding:5px 10px;font-size:12px;border-radius:999px}.pbtn.sm ha-icon{--mdc-icon-size:16px}
.fcols{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:12px;align-items:start}
.fcol{border-radius:16px;padding-bottom:6px}
.rrows{display:flex;flex-direction:column;padding:6px 6px 2px}
.rrow{position:relative;display:flex;align-items:center;gap:8px;min-height:42px;padding:4px 6px 4px 8px;border-radius:10px;cursor:pointer;border-left:3px solid transparent;transition:background .3s,border-color .4s}
.rrow:hover{background:var(--hv-surface)}
.rrow+.rrow{margin-top:2px}
.rrow .tdot{width:8px;height:8px;border-radius:50%;flex:none}
.rrow .ri{--mdc-icon-size:17px;color:var(--hv-dim)}
.rrow .rname{font-size:13.5px;font-weight:500;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0;flex:0 1 auto}
.rrow .rt{font-size:16px;font-weight:300;letter-spacing:0}.rrow .rh{font-size:12px;color:var(--hv-dim);min-width:30px}
.rrow .room-alerts{margin-left:2px}
.rrow .mini{padding:3px 7px;background:transparent;border-color:transparent}
.rrow .mini.on{background:rgba(255,196,87,.18);border-color:rgba(255,196,87,.38)}
.rrow .mlph{width:30px}
.rrow.lit{border-left-color:var(--hv-warm);background:rgba(255,196,87,.07)}.rrow.lit .ri{color:var(--hv-warm)}
.factive{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px}
.factive .room{min-height:120px}
.ract{position:relative;font-size:12px;color:var(--hv-dim);margin-top:4px;line-height:1.35;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
.room.lit .ract{color:#ffe2a8}
.secttitle .gc{font-size:12px;font-weight:400;color:var(--hv-dim)}
.glass.calm{display:flex;align-items:center;gap:14px;padding:18px 20px;border-radius:16px}
.glass.calm ha-icon{--mdc-icon-size:30px;color:var(--hv-cool)}.glass.calm b{display:block;font-size:17px;font-weight:500}.glass.calm small{color:var(--hv-dim);font-size:13px}
.fcalm{border-radius:16px;padding:6px 12px}
.crow2{display:flex;align-items:center;gap:12px;padding:6px 0}
.crow2+.crow2{border-top:1px solid var(--hv-line)}
.cfl{width:44px;flex:none;font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--hv-dim);font-weight:600}
.narrow .cockpit{grid-template-columns:1fr}.narrow .cside{order:-1;position:static}
.narrow .crow2{flex-direction:column;align-items:flex-start;gap:6px}
/* ====== Warnungen ====== */
.acard{border-radius:16px;overflow:hidden;margin-bottom:12px}
.cside .acard{margin-bottom:0}
.acard.slim.ok{display:none}
.acard.fokus.ok .ahead{padding:8px 12px;gap:10px}.acard.fokus.ok .ssic{width:30px;height:30px;border-radius:10px}.acard.fokus.ok .ssic ha-icon{--mdc-icon-size:18px}
.acard.fokus.ok .sst{font-size:14px}.acard.fokus.ok .ssd{display:none}
.room.rwarn{border-color:rgba(255,160,70,.6);box-shadow:0 0 0 1px rgba(255,160,70,.25) inset}
.room.ralarm{border-color:rgba(255,107,91,.75);box-shadow:0 0 0 1px rgba(255,107,91,.35) inset,0 10px 30px -14px rgba(255,107,91,.6)}
.room.rwarn .ract{color:#ffc08a}.room.ralarm .ract{color:#ffb0a6}
.ahead{display:flex;align-items:center;gap:14px;width:100%;padding:12px 14px;text-align:left}
.ahead[data-act="noop"]{cursor:default}
.ah{display:flex;flex-direction:column;min-width:0}
.acard .ssic{width:40px;height:40px;flex:none;border-radius:12px;display:grid;place-items:center}
.acard .ssic ha-icon{--mdc-icon-size:24px}
.acard .sst{font-size:16px;font-weight:500}.acard .ssd{font-size:12.5px;color:var(--hv-dim);margin-top:2px}.acard .ssd:empty{display:none}
.acard.ok{border-color:rgba(79,209,139,.3)}.acard.ok .ssic{background:rgba(79,209,139,.18);color:var(--hv-ok)}
.acard.info{border-color:rgba(99,199,255,.35)}.acard.info .ssic{background:rgba(99,199,255,.18);color:var(--hv-cool)}
.acard.warn{border-color:rgba(255,160,70,.45)}.acard.warn .ssic{background:rgba(255,160,70,.2);color:#ffa046}
.acard.alarm{border-color:rgba(255,107,91,.6)}.acard.alarm .ssic{background:rgba(255,107,91,.25);color:var(--hv-alert);animation:apulse 1.6s infinite}
@keyframes apulse{0%,100%{box-shadow:0 0 0 0 rgba(255,107,91,.5)}50%{box-shadow:0 0 0 6px rgba(255,107,91,0)}}
.alist{display:flex;flex-direction:column;gap:4px;padding:0 10px 10px}.alist:empty{display:none}
.acard.slim .alist,.acard.wide .alist{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr))}
.aitem{display:grid;grid-template-columns:auto 1fr;grid-template-rows:auto auto;column-gap:10px;align-items:center;padding:7px 10px;border-radius:10px;background:var(--hv-surface);text-align:left;border-left:3px solid transparent}
.aitem ha-icon{grid-row:1/3;--mdc-icon-size:18px}
.aitem .at{font-size:13px;font-weight:500;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.aitem .ad{font-size:12px;color:var(--hv-dim)}.aitem .ad:empty{display:none}
.aitem.alarm{border-left-color:var(--hv-alert)}.aitem.alarm ha-icon{color:var(--hv-alert)}
.aitem.warn{border-left-color:#ffa046}.aitem.warn ha-icon{color:#ffa046}
.aitem.acked{opacity:.72;border-left-style:dashed}
.acard.acked .ssic{animation:none}
.amute{display:flex;align-items:center;gap:6px;justify-content:flex-start}.amute ha-icon{--mdc-icon-size:15px}
.aitem.info{border-left-color:var(--hv-cool)}.aitem.info ha-icon{color:var(--hv-cool)}
.amore{font-size:12px;color:var(--hv-dim);padding:2px 10px}
.kchip.warmalert{color:#ffc08a;border-color:rgba(255,160,70,.45);background:rgba(255,160,70,.12)}.kchip.warmalert ha-icon{color:#ffa046}
.chip.warmalert .ic{background:rgba(255,160,70,.2);color:#ffa046}.chip.warmalert{border-color:rgba(255,160,70,.4)}
.kpi.warmalert .kic{background:rgba(255,160,70,.2);color:#ffa046}.kpi.warmalert .kv{color:#ffc08a}
.emb{display:inline-flex;align-items:center;gap:8px;flex:none;cursor:pointer;font-size:12px;color:var(--hv-dim);margin:0 6px}
.emb .tgl span{pointer-events:none}
.rule{display:flex;align-items:center;gap:8px;flex-wrap:wrap;padding:8px 0;border-top:1px solid var(--hv-line)}
.rule .rl{font-size:12px;color:var(--hv-dim)}
.set .pbtn.sm{padding:5px 10px;font-size:12px}
/* ====== Klingel-Overlay ====== */
.bell{width:min(980px,100%);max-height:100%;display:flex;flex-direction:column;border-radius:22px;overflow:hidden;background:rgba(14,19,30,.95);border-color:rgba(255,196,87,.45);box-shadow:0 24px 80px rgba(0,0,0,.6);animation:mpop .22s ease}
.bell.again{animation:bshake .5s}
@keyframes bshake{20%,60%{transform:translateX(-6px)}40%,80%{transform:translateX(6px)}}
@keyframes bring{0%,100%{transform:rotate(0)}10%{transform:rotate(-14deg)}20%{transform:rotate(12deg)}30%{transform:rotate(-8deg)}40%{transform:rotate(0)}}
/* ====== Abfrage-Dialog ====== */
.mbg{position:fixed;inset:0;z-index:40;display:flex;align-items:center;justify-content:center;padding:20px;background:rgba(4,6,12,.55);-webkit-backdrop-filter:blur(4px);backdrop-filter:blur(4px);animation:mfade .15s ease}
.modal{width:min(380px,100%);padding:22px 22px 18px;border-radius:20px;text-align:center;background:rgba(18,24,38,.94);box-shadow:0 20px 60px rgba(0,0,0,.5);animation:mpop .18s ease}
.mic{width:52px;height:52px;margin:0 auto 12px;border-radius:16px;display:grid;place-items:center;background:var(--hv-surface-2);color:var(--hv-warm)}
.mic ha-icon{--mdc-icon-size:28px}
.mt{font-size:18px;font-weight:500;line-height:1.3}.mx{margin-top:6px;font-size:13.5px;color:var(--hv-dim)}
.mb{display:flex;gap:10px;margin-top:18px}.mb .pbtn{flex:1;justify-content:center;padding:11px 14px;font-size:14px}
@keyframes mfade{from{opacity:0}}@keyframes mpop{from{opacity:0;transform:scale(.95)}}
.tchips{display:flex;flex-wrap:wrap;gap:6px}
.tchip{display:inline-flex;align-items:center;gap:6px;padding:6px 12px 6px 9px;border-radius:999px;background:var(--hv-surface);border:1px solid var(--hv-line);font-size:12.5px;cursor:pointer}
.tchip input{display:none}.tchip ha-icon{--mdc-icon-size:16px;color:var(--hv-dim)}
.tchip.on{background:rgba(90,160,255,.18);border-color:rgba(90,160,255,.5)}.tchip.on ha-icon{color:var(--hv-accent)}
/* ====== Kopfzeilen-Varianten ====== */
.dtop{flex-wrap:wrap}
.app:not(.narrow) .dtop,.app:not(.narrow) .hbar{flex-wrap:nowrap}
.app:not(.narrow) .dtop .chips{flex-wrap:wrap}
.dtop .chips{flex:1 1 auto;min-width:0}
.hright{display:flex;align-items:center;gap:10px;margin-left:auto;flex:none}
.persons.stack{gap:0}
.persons.stack .person{margin-left:-9px;box-shadow:0 0 0 2px rgba(8,12,20,.9)}
.persons.stack .person:first-child{margin-left:0}
.hk .kchips{display:flex;align-items:center;gap:6px;flex:1 1 auto;min-width:0;overflow-x:auto;scrollbar-width:none}
.kchip{display:inline-flex;align-items:center;gap:6px;height:34px;padding:0 13px 0 10px;border-radius:999px;background:var(--hv-glass);border:1px solid var(--hv-line);font-size:14px;font-weight:500;font-variant-numeric:tabular-nums;flex:none;transition:transform .15s}
.kchip:active{transform:scale(.96)}
.kchip ha-icon{--mdc-icon-size:18px;color:var(--hv-dim)}
.kchip.iconly{padding:0 9px}.kchip .ct:empty{display:none}
.kchip.warm,.kchip.warm ha-icon{color:var(--hv-warm)}
.kchip.alert{color:#ffb0a6;border-color:rgba(255,107,91,.45);background:rgba(255,107,91,.12)}.kchip.alert ha-icon{color:var(--hv-alert)}
.kchip.ok ha-icon{color:var(--hv-ok)}.kchip.heat ha-icon{color:var(--hv-heat)}.kchip.heat{color:#ffc29a}
.kchip.dim{color:var(--hv-dim)}
.hs .hsatz{flex:1 1 260px;min-width:0}
.hs .greet{font-size:12px;color:var(--hv-dim)}
.htext{font-size:15px;line-height:1.35;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.hs .alerts{flex:none;margin:0}
.hbar{display:flex;align-items:stretch;flex-wrap:wrap;padding:6px 8px;border-radius:16px;margin-bottom:12px}
.hbar .clockbox{display:flex;flex-direction:column;justify-content:center;line-height:1.05;padding:2px 16px 2px 8px;border-right:1px solid var(--hv-line)}
.hbar .clock{font-size:28px}.hbar .date{font-size:12px;margin-top:3px;color:var(--hv-dim);white-space:nowrap}
.kpis{display:flex;flex:1 1 auto;min-width:0;overflow-x:auto;scrollbar-width:none}
.kpi{display:grid;grid-template-columns:auto auto;grid-template-rows:auto auto;column-gap:9px;align-items:center;padding:4px 16px;border-right:1px solid var(--hv-line);text-align:left;flex:none;border-radius:0}
.kpi:hover{background:rgba(255,255,255,.04)}
.kic{grid-row:1/3;width:32px;height:32px;border-radius:10px;display:grid;place-items:center;background:var(--hv-surface-2)}
.kic ha-icon{--mdc-icon-size:18px}
.kv{font-size:19px;line-height:1.1;font-variant-numeric:tabular-nums}.kl{font-size:12px;color:var(--hv-dim);white-space:nowrap}
.kpi.warm .kic{background:rgba(255,196,87,.2);color:var(--hv-warm)}.kpi.alert .kic{background:rgba(255,107,91,.2);color:var(--hv-alert)}.kpi.alert .kv{color:#ffb0a6}
.kpi.ok .kic{background:rgba(79,209,139,.18);color:var(--hv-ok)}.kpi.heat .kic{background:rgba(255,138,61,.2);color:var(--hv-heat)}.kpi.dim .kv{color:var(--hv-dim)}
.hbar .hright{padding-left:12px}
.hbar .weather{padding:5px 12px 5px 8px;border-radius:999px;gap:6px}.hbar .weather ha-icon{--mdc-icon-size:22px}.hbar .weather .wt{font-size:16px}
.hbar .person{width:32px;height:32px;font-size:12px}
.narrow .dtop .chips,.narrow .hk .kchips,.narrow .hs .alerts{order:5;width:100%;flex-basis:100%}
.narrow .hk .kchips{flex-wrap:wrap;overflow:visible}
.narrow .hs .hsatz{order:4;flex-basis:100%}.narrow .hs .htext{white-space:normal}
.narrow .hbar .kpis{order:5;flex-basis:100%;border-top:1px solid var(--hv-line);margin-top:6px;padding-top:4px}
.narrow .hbar .kpis{-webkit-mask-image:linear-gradient(90deg,#000 85%,transparent);mask-image:linear-gradient(90deg,#000 85%,transparent)}
.narrow .hbar .clockbox{border-right:0}
.narrow .kpi{padding:4px 12px}
/* Handy, Kopfzeile „Kompakt“: Zeile 1 Menü · Uhr · Glocke/Hausmodus/Wetter (einheitlich 34 px), Zeile 2 Badges im Raster
   mit 4 gleich breiten Feldern, Personen als letztes Feld; Badges ohne Handlungsbedarf ausgeblendet, Warnungen vorne */
.narrow .dtop.hk{gap:6px 8px;--dtop-h:40px}
.narrow .dtop.hk .clockbox{min-width:0}
.narrow .dtop.hk .hright{gap:6px;align-self:center;min-height:0}
.narrow .dtop.hk .hvbell,.narrow .dtop.hk .weather{height:34px;border:1px solid var(--hv-line);background:var(--hv-surface)}
.narrow .dtop.hk .weather{padding:0 11px 0 8px}.narrow .dtop.hk .weather ha-icon{--mdc-icon-size:20px}
.narrow .dtop .hvbell.ok,.narrow .hbar .hvbell.ok{color:var(--hv-ok);background:rgba(79,209,139,.14);border-color:rgba(79,209,139,.38)}
.narrow .hk .kchips{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px;overflow:visible}
.narrow .hk .kchip{justify-content:center;padding:0 6px;gap:5px;min-width:0}
.narrow .hk .kchip[data-k=contacts].ok,.narrow .hk .kchip[data-k=unav]{display:none}
.narrow .hk .kchip.alert,.narrow .hk .kchip.warmalert,.narrow .hk .kchip[data-k=batt]{order:-1}
.narrow .hk .kchips .persons{order:99;justify-content:center;align-items:center;gap:4px}
.narrow .hk .kchips .persons.many{grid-column:span 2}
.narrow .hk .kchips .person{width:32px;height:32px}
/* Handy: Karte „Alles in Ordnung“ nur bei Meldungen, sonst zeigt die Glocke das grüne Schild */
.narrow .acard.fokus.ok{display:none}
/* ====== Eingebettete Panels ====== */
.main.ext{padding:0}
.main.ext .wrap{height:100%}
.extwrap.themed{${hvThemeCss(false)}}
.app.blur .extwrap.themed{--ha-card-backdrop-filter:${HV_BLUR}}
.extwrap.themed>:not(.extload):not(.empty):not(iframe){background:transparent!important;--primary-background-color:transparent}
.extwrap{position:relative;height:100%;min-height:100%;contain:layout;isolation:isolate;overflow-x:hidden}
.extwrap>:not(.extload):not(.empty){display:block;height:100%;min-height:100%}
.extframe{width:100%;border:0;background:transparent}
.extload{display:flex;align-items:center;justify-content:center;gap:10px;height:100%;color:var(--hv-dim)}
.spin{animation:spin 1s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}
/* WebKit (iPhone/iPad): Schrift nicht automatisch vergrößern, Texte kürzen statt Symbole zu verschieben */
:host{-webkit-text-size-adjust:100%;text-size-adjust:100%}
.room-head .rname{flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.room-head .ri,.room-alerts,.al,.mini,.rchip .ri,.rchip .mini{flex:none}
.room-clim{min-width:0;flex-wrap:nowrap;white-space:nowrap}
.room-foot{flex-wrap:wrap}
.rchip .rname{white-space:nowrap}
/* Schmal (Handy, kleines Tablet) */
.narrow.app{flex-direction:column}
.narrow .rail{height:auto !important;position:fixed;z-index:10;left:var(--hv-rail-left,0px);width:var(--hv-rail-width,100%);bottom:0;height:auto;flex-direction:row;padding:6px 6px calc(6px + env(safe-area-inset-bottom));border-right:0;border-top:1px solid var(--hv-line);overflow-x:auto;overflow-y:hidden;justify-content:flex-start;background:rgba(8,12,20,.86);-webkit-backdrop-filter:blur(18px) saturate(140%);backdrop-filter:blur(18px) saturate(140%)}
.app.narrow .main{padding-bottom:calc(84px + env(safe-area-inset-bottom))}
.narrow .toast{bottom:calc(86px + env(safe-area-inset-bottom))}
.narrow .rail .logo,.narrow .rail hr,.narrow .rail .grow{display:none}
.narrow .nav{width:auto;min-width:64px;padding:7px 8px 5px;flex:none}
.narrow .main{padding:14px 12px 28px}
.narrow .menu,.sbhide .menu{display:flex}
.narrow .clock{font-size:36px}
.narrow .rooms{grid-template-columns:repeat(auto-fill,minmax(146px,1fr));gap:9px;padding:10px}
.narrow .flabel{width:34px}.narrow .fstat{display:none}
.narrow .roof{height:120px}.narrow .energy{padding:0 4%}
.narrow .hero h1{font-size:30px}
.narrow .sections{columns:1}
.narrow .tiles{grid-template-columns:repeat(2,minmax(0,1fr))}
/* ---------- Hausmodus ---------- */
.hmode{display:inline-flex;align-items:center;gap:6px;height:34px;padding:0 12px 0 9px;border-radius:999px;background:var(--hv-surface);border:1px solid var(--hv-line);font-size:12.5px;white-space:nowrap;flex:none}
.hmode ha-icon{--mdc-icon-size:17px}
.hmode[data-mode=nacht]{background:rgba(154,134,255,.16);border-color:rgba(154,134,255,.35)}.hmode[data-mode=nacht] ha-icon{color:#b8a8ff}
.hmode[data-mode=abwesend]{background:rgba(255,160,70,.14);border-color:rgba(255,160,70,.35)}.hmode[data-mode=abwesend] ha-icon{color:#ffa046}
.hmode[data-mode=urlaub]{background:rgba(99,199,255,.14);border-color:rgba(99,199,255,.35)}.hmode[data-mode=urlaub] ha-icon{color:var(--hv-cool)}
.hmode[data-mode=zuhause] ha-icon{color:var(--hv-ok)}
.narrow .hmode .hml{display:none}.narrow .hmode{padding:0;width:34px;justify-content:center}
.mchips{display:inline-flex;gap:3px;flex:none}
.mchip{width:28px;height:26px;border-radius:8px;display:grid;place-items:center;background:var(--hv-surface);border:1px solid var(--hv-line);color:var(--hv-faint)}
.mchip ha-icon{--mdc-icon-size:15px}.mchip.on{color:var(--hv-text);background:rgba(124,196,255,.16);border-color:rgba(124,196,255,.4)}
.mchips.wrap{flex-wrap:wrap;flex:0 1 auto}.mchip.lbl{width:auto;padding:0 8px;gap:4px;display:inline-flex;align-items:center;font-size:12px}
/* ---------- Aktionen ---------- */
.lgrow.eskaliert ha-icon{color:var(--hv-alert)}.lgrow.aktion ha-icon{color:#c79bff}
/* ---------- Alarmmanager ---------- */
.nav{position:relative}
.nbadge{position:absolute;top:4px;left:calc(50% + 6px);min-width:16px;height:16px;padding:0 4px;border-radius:8px;background:#ffa046;color:#1a1206;font:600 12px/16px var(--hv-font, inherit);font-style:normal;text-align:center;display:none}
.nbadge.on{display:block}.nbadge.alarm{background:var(--hv-alert);color:#fff;animation:apulse 1.6s infinite}
/* Glocke der Alarme (navigation.js bellHTML): Kopfzeile der Übersicht, sonst schwebend oben rechts über dem Seitentitel */
.hvbell{position:relative;flex:none;width:40px;height:40px;border-radius:999px;display:flex;align-items:center;justify-content:center;background:var(--hv-surface);color:var(--hv-dim)}
.hvbell ha-icon{--mdc-icon-size:22px}.hvbell .nbadge{top:-2px;left:auto;right:-4px}
.hvbell.active{color:var(--hv-text);box-shadow:inset 0 0 0 1.5px rgba(124,196,255,.5)}
.dtop .hvbell,.hbar .hvbell,.hero .hvbell{width:34px;height:34px}.dtop .hvbell ha-icon,.hbar .hvbell ha-icon,.hero .hvbell ha-icon{--mdc-icon-size:20px}
.wrap.bp{position:relative}.hvbell.float{position:absolute;top:0;right:0;z-index:2}.wrap.bp>.ptitle{padding-right:52px}
.app:not(.narrow) .rail:not(.wnav) .nhide{display:none}
.altab{display:inline-flex;align-items:center;gap:6px;padding:7px 13px;border-radius:999px;background:var(--hv-surface);border:1px solid var(--hv-line);color:var(--hv-dim);font-size:13px}
.altab ha-icon{--mdc-icon-size:16px}.altab.sm{padding:5px 11px;font-size:12px}
.altab.on{background:rgba(124,196,255,.16);border-color:rgba(124,196,255,.4);color:var(--hv-text)}
.alrow{position:relative;overflow:hidden;border-radius:12px;margin-bottom:6px;cursor:pointer;touch-action:pan-y}
.aldetail{position:relative;display:flex;flex-direction:column;gap:12px;padding:14px}
.aldetail.alarm{border-color:rgba(255,107,91,.45)}.aldetail.warn{border-color:rgba(255,160,70,.35)}
.aldetail.alarm .ssic{background:rgba(255,107,91,.22);color:var(--hv-alert)}.aldetail.warn .ssic{background:rgba(255,160,70,.18);color:#ffa046}.aldetail.info .ssic{background:rgba(99,199,255,.16);color:var(--hv-cool)}
.alt{font-size:16px;font-weight:500;line-height:1.3}
.lvl{font-size:12px;padding:2px 8px;border-radius:999px;background:var(--hv-surface-2)}
.lvl.alarm{background:rgba(255,107,91,.22);color:#ffb3a8}.lvl.warn{background:rgba(255,160,70,.2);color:#ffc890}.lvl.info{background:rgba(99,199,255,.18);color:#a8dcff}
.lgrow{display:flex;align-items:flex-start;gap:8px;padding:6px 2px;border-bottom:1px solid rgba(255,255,255,.05);font-size:12.5px}
.lgrow:last-child{border-bottom:0}
.lgrow .lgt{flex:none;width:40px;color:var(--hv-dim);font-variant-numeric:tabular-nums}
.lgrow ha-icon{--mdc-icon-size:15px;flex:none;margin-top:1px;color:var(--hv-dim)}
.lgrow.neu.alarm ha-icon{color:var(--hv-alert)}.lgrow.neu.warn ha-icon{color:#ffa046}.lgrow.neu.info ha-icon{color:var(--hv-cool)}
.lgrow.behoben ha-icon,.lgrow.quittiert ha-icon{color:var(--hv-ok)}
.lgx{display:flex;flex-direction:column;min-width:0}.lgx b{font-weight:500;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.lgx span{color:var(--hv-dim)}
.alarmo{display:flex;align-items:center;gap:10px;width:100%;padding:9px 10px;border-radius:12px;background:var(--hv-surface);text-align:left;margin-bottom:6px}
.alarmo ha-icon{--mdc-icon-size:20px}.alarmo .an{flex:1;min-width:0;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.alarmo .as{font-size:12px;color:var(--hv-dim)}
.alarmo.st-disarmed ha-icon{color:var(--hv-dim)}.alarmo.st-triggered{background:rgba(255,107,91,.2)}.alarmo.st-triggered ha-icon{color:var(--hv-alert)}
.alarmo[class*="st-armed"] ha-icon{color:var(--hv-ok)}
.narrow .ptitle .altab span{display:inline}
/* Handy: Karten nie breiter als der Bildschirm; lange Zustände zweizeilig statt den Namen zu verdrängen */
.narrow .section,.narrow .rows,.narrow .tile.row{min-width:0;max-width:100%}
.narrow .tile.row .tstate{max-width:46%;white-space:normal;text-align:right;line-height:1.25;overflow-wrap:anywhere}
.narrow .tile.row .tn{flex:1 1 0}
.narrow .tile.row .tn>.tstate{max-width:100%;text-align:left;white-space:nowrap}
.narrow .tile.row.lock .tstate{display:none}
.narrow .ground{margin:0 -8px}
/* Handy: Navigation passt immer in die Breite; bei vielen Einträgen nur Symbole, Beschriftung am aktiven Eintrag */
.narrow .rail{justify-content:space-between;gap:2px}
.narrow .nav{flex:1 1 0;min-width:52px;max-width:104px;padding:7px 2px 5px}
.narrow .nav span{display:block;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:12px}
.narrow .rail.many .nav{min-width:0;padding:9px 0 7px}
.narrow .rail.many .nav span{display:none}
.narrow .rail.many .nav.active{flex-grow:2.2}
.narrow .rail.many .nav.active span{display:block}
/* Handy: feste Seiten unten in gewählter Reihenfolge (navigation.js), die übrigen im Blatt „Mehr“ darüber */
.nmehr,.msheet{display:none}
.narrow .rail .nav{order:var(--o,99)}
.narrow .rail .nav.nmore{display:none}
.narrow .rail .nmehr{display:flex;order:98}
.narrow .rail .nav ha-icon{--mdc-icon-size:24px}
.narrow .msheet{display:block;position:fixed;z-index:9;left:var(--hv-rail-left,0px);width:var(--hv-rail-width,100%);top:var(--hv-top,0px);bottom:0;background:rgba(0,0,0,.5);opacity:0;visibility:hidden;transition:opacity .18s,visibility .18s}
.narrow .msheet.open{opacity:1;visibility:visible}
.mpanel{position:absolute;left:8px;right:8px;bottom:calc(72px + env(safe-area-inset-bottom));max-height:calc(100% - 96px);overflow-y:auto;padding:10px;border-radius:22px;background:rgba(14,19,30,.97);border:1px solid var(--hv-line);box-shadow:0 12px 40px rgba(0,0,0,.5);transform:translateY(14px);transition:transform .18s}
.msheet.open .mpanel{transform:none}
.mgrid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
.mtile{position:relative;min-width:0;display:flex;flex-direction:column;align-items:center;gap:6px;padding:14px 4px 12px;border-radius:16px;background:rgba(255,255,255,.05);font-size:12.5px;line-height:1.15;text-align:center}
.mtile ha-icon{--mdc-icon-size:26px;color:var(--hv-dim)}
.mtile.active{background:rgba(255,255,255,.12)}.mtile.active ha-icon{color:var(--hv-accent)}
.mtile span{max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.mtile .nbadge{top:8px}
@media (prefers-reduced-motion:reduce){.narrow .msheet,.mpanel{transition:none}}
/* Wandpanel (navigation.js, Layout nav_wall): links nur die festen Seiten, darunter „Mehr“, unten „Ruhe“ und kein
   Schnellzugriff; das Blatt „Mehr“ öffnet sich rechts neben der Leiste */
.app:not(.narrow) .rail.wnav .nav{order:var(--o,60)}
.app:not(.narrow) .rail.wnav .nav.nmore:not(.wallbtn),.app:not(.narrow) .rail.wnav hr{display:none}
.app:not(.narrow) .rail.wnav .nmehr{display:flex;order:50}
.app:not(.narrow) .rail.wnav .grow{order:55}
.app:not(.narrow) .rail.wnav .wallbtn{order:70}
.app:not(.narrow) .msheet.wnav{display:block;position:absolute;z-index:9;left:88px;top:0;right:0;bottom:0;background:rgba(0,0,0,.45);opacity:0;visibility:hidden;transition:opacity .18s,visibility .18s}
.dense:not(.narrow) .msheet.wnav{left:66px}
.app:not(.narrow) .msheet.wnav.open{opacity:1;visibility:visible}
.app:not(.narrow) .msheet.wnav .mpanel{left:12px;right:auto;top:12px;bottom:auto;width:min(560px,calc(100% - 24px));max-height:calc(100% - 24px);transform:translateX(-14px)}
.app:not(.narrow) .msheet.wnav.open .mpanel{transform:none}
.app:not(.narrow) .msheet.wnav .mgrid{grid-template-columns:repeat(4,minmax(0,1fr))}
.app:not(.narrow) .msheet.wnav .mruhe{display:none}
@media (prefers-reduced-motion:reduce){.msheet.wnav{transition:none}}
/* Handy: Personen nebeneinander statt überlappend */
.narrow .persons.stack{gap:4px}.narrow .persons.stack .person{margin-left:0;box-shadow:none}
/* Handy: Energieleiste als festes Raster – nichts rutscht beim Umbrechen nach rechts */
.narrow .ebar{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;padding:8px}
.narrow .ebar>.sp,.narrow .ebar .sun{display:none}
.narrow .ebar-e{grid-column:1/-1;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}
.narrow .ebar .ep{min-width:0;overflow:hidden;padding:6px 10px}
.narrow .ebar .ep b{margin-left:auto}
.narrow .ebar .schip,.narrow .ebar .pbtn{display:flex;justify-content:center;min-width:0;overflow:hidden;padding:8px 10px;font-size:12.5px;border-radius:12px}
.narrow .ebar .schip span,.narrow .ebar .pbtn span{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
/* Wandpanel: Bildschirmschoner */
.saver{position:fixed;inset:0;z-index:40;background:#05070c;display:flex;align-items:center;justify-content:center;cursor:none;animation:mfade .6s ease;user-select:none}
@keyframes svpulse{50%{background:rgba(255,80,60,.6)}}
/* Fotos im Schoner: Querformat Vollbild mit Ken-Burns, Hochformat im Rahmen vor weichgezeichnetem Hintergrund */
@keyframes svkb{from{transform:scale(1)}to{transform:scale(1.12)}}
/* Rahmen: Bild endet spätestens bei 49vw, die Infos beginnen bei 53vw (mind. 4vw Abstand auch bei breiten Hochformaten) */
.saver.ph .svstat span,.saver.ph .svcal .svwaste.hot{background:rgba(0,0,0,.35);backdrop-filter:blur(8px)}
/* Wandern (transition) nur ohne Fotos: sonst gleitet die Box 2 s von Rahmen- zu Vollbildlage, und solange sie transformiert ist, hängt die feste Beschriftung an ihr statt oben rechts */
.walldev.on .lbl{color:var(--hv-ok)}
/* Technik: Heizung und Wallbox */
.tech{padding:12px 16px 14px;margin-bottom:16px}
.dense .tech{padding:10px 12px 12px;margin-bottom:12px;border-radius:16px}
/* Kartentitel überall gleich (wie .shead .st, .qhead); Großbuchstaben nur für Etagen */
.techh,.trt{display:flex;align-items:center;gap:8px;font-size:15px;font-weight:600;color:var(--hv-text)}
.dense .techh,.dense .trt{font-size:14px}
.techh{margin-bottom:10px}.trt{margin-right:auto}
.techh ha-icon{--mdc-icon-size:17px;color:var(--hv-heat)}.wb .techh ha-icon{color:var(--hv-ok)}
.techs{margin-left:auto;font-weight:400;font-size:13px;color:var(--hv-text);font-variant-numeric:tabular-nums}
@keyframes hvflame{0%,100%{box-shadow:0 0 0 0 rgba(255,120,50,.0)}50%{box-shadow:0 0 18px 2px rgba(255,120,50,.35)}}
.pump{display:grid;grid-template-columns:auto 1fr auto;align-items:center;gap:8px;font-size:12.5px;color:var(--hv-dim);text-align:left}
.pump span{display:flex;align-items:center;gap:4px}.pump ha-icon{--mdc-icon-size:16px}
.pump i{height:6px;border-radius:3px;background:var(--hv-surface-2);overflow:hidden}.pump em{display:block;height:100%;background:var(--hv-cool);border-radius:3px}
.pump.run em{background:repeating-linear-gradient(90deg,var(--hv-cool) 0 10px,#9adcff 10px 20px);background-size:40px 100%;animation:hvpump 1s linear infinite}
.pump b{color:var(--hv-text);font-weight:500;font-variant-numeric:tabular-nums}
@keyframes hvpump{to{background-position:40px 0}}
.hcc{position:relative;height:150px;margin:2px 30px 16px;cursor:crosshair;touch-action:pan-y}
.dense .hcc{height:120px}
.hcc svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
@keyframes hvcharge{50%{box-shadow:0 0 16px 2px rgba(79,209,139,.35)}}
.socbar{position:relative;height:8px;border-radius:4px;background:var(--hv-surface-2)}
.socbar em{display:block;height:100%;border-radius:4px;background:linear-gradient(90deg,#3fbf7f,var(--hv-ok))}
.socbar u{position:absolute;top:-4px;bottom:-4px;width:2px;margin-left:-1px;background:#fff;border-radius:1px}
.wbmodes{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:10px}
.narrow .techs{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
/* Verlauf 24 h */
.trend{padding:12px 16px 10px;margin-bottom:16px}
.dense .trend{padding:9px 12px 8px;margin-bottom:12px;border-radius:16px}
.trh{display:flex;align-items:center;gap:6px 16px;flex-wrap:wrap;margin-bottom:8px}
.trt ha-icon{--mdc-icon-size:17px;color:var(--hv-dim)}
.trc{position:relative;height:120px;margin:0 34px 18px;touch-action:pan-y;cursor:crosshair}
.dense .trc{height:92px}
.trc svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
.trgrid line{stroke:var(--hv-line);stroke-width:1;vector-effect:non-scaling-stroke}
.ty{position:absolute;white-space:nowrap;font-size:12px;font-variant-numeric:tabular-nums;color:var(--hv-faint);line-height:1}
.ty.t{right:calc(100% + 6px)}.ty.h{left:calc(100% + 6px)}.ty.hi{top:2px}.ty.lo{bottom:2px}
.ty.t{color:rgba(255,138,61,.75)}.ty.h{color:rgba(99,199,255,.75)}
.trx{position:absolute;left:0;right:0;top:calc(100% + 4px);height:12px;font-size:12px;color:var(--hv-faint)}
.trx span{position:absolute;transform:translateX(-50%);white-space:nowrap}.trx .now{right:0;transform:none}
.trcur{position:absolute;top:0;bottom:0;width:1px;background:rgba(255,255,255,.35);display:none;pointer-events:none}
.trcur.on{display:block}
.trcur i{position:absolute;left:-4px;width:9px;height:9px;margin-top:-4.5px;border-radius:50%;border:2px solid #0c111d}
.trcur i.t{background:var(--hv-heat)}.trcur i.h{background:var(--hv-cool)}
.trtip{position:absolute;top:-6px;transform:translate(-50%,-100%);display:none;gap:8px;align-items:baseline;padding:4px 9px;border-radius:9px;background:rgba(10,14,23,.92);border:1px solid var(--hv-line);font-size:12px;white-space:nowrap;pointer-events:none;font-variant-numeric:tabular-nums;z-index:2}
.trtip.on{display:flex}.trtip span{color:var(--hv-dim)}.trtip b.t{color:#ffb27a;font-weight:500}.trtip b.h{color:#8fd6ff;font-weight:500}
.trmsg{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;gap:8px;font-size:13px;color:var(--hv-dim);background:transparent}
.trend.nodata .trc{height:48px}.trend.nodata .ty,.trend.nodata .trx{display:none}
:host(.card) .trtip{background:var(--card-background-color,#222)}
.narrow .trc{margin:0 30px 18px}
/* Energie */
.engrid{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:16px;margin-bottom:16px}
.dense .engrid{gap:12px;margin-bottom:12px}
@keyframes hvflow{to{stroke-dashoffset:-16}}
.enhint{font-size:12px;color:var(--hv-faint)}
.ctl.pv i{background:#ffc457}.ctl.use i{background:#63c7ff}.ctl.grid i{background:#b39cff}
.trcur i.pv{background:#ffc457}.trcur i.use{background:#63c7ff}.trcur i.grid{background:#b39cff}
.trtip .tk.pv i{background:#ffc457}.trtip .tk.use i{background:#63c7ff}.trtip .tk.grid i{background:#b39cff}
.entrend.nodata .enc{height:48px}
/* Zeitraum der Verläufe: 24 h, Woche, Monat, Jahr */
.rng{display:inline-flex;gap:4px;flex-wrap:wrap}.rng .altab.sm{padding:3px 10px;font-size:12px}
.narrow .rng{order:9;flex-basis:100%}
.entrend.long .enc{margin-left:48px}
.entrend.long .trc{cursor:default}.entrend.long .trcur{background:rgba(255,255,255,.18)}
.enprice{padding:12px 16px 14px;margin-bottom:16px;min-width:0}
.dense .enprice{padding:9px 12px 12px;margin-bottom:12px;border-radius:16px}
.enprice .trh+.ctstats{margin-bottom:12px}.enprice .cts b{font-size:20px}
.enprice .cts.plv.billig b,.enprice .cts.saved b{color:var(--hv-ok)}.enprice .cts.best b{color:var(--hv-ok)}
/* Lüftung (Karte auf der Klima-Seite, lueftung.js) */
.lv.fault .techs{color:var(--hv-alert);font-weight:600}
/* Kameras (Karte auf der Seite Sicherheit, kameras.js) */
.kam .shead{flex-wrap:wrap}
.wbprice:empty{display:none}
.wbprice{display:flex;flex-wrap:wrap;gap:6px 16px;margin-top:10px;font-size:12.5px;color:var(--hv-dim)}
/* Rückblick: Monat gegen Vormonat und Vorjahr, Rekorde */
.rback{padding:12px 16px 14px;margin-bottom:16px;min-width:0}
.dense .rback{padding:9px 12px 12px;margin-bottom:12px;border-radius:16px}
.narrow .engrid{grid-template-columns:minmax(0,1fr)}
@media (max-width:1100px){.engrid{grid-template-columns:minmax(0,1fr)}}
/* Wartungsplaner */
.wgrid{display:grid;grid-template-columns:minmax(0,1fr);gap:16px;max-width:980px}.wgrid.wpflege{max-width:none}
.wgrid .section{margin-bottom:0}
/* Große Monitore: Wartung ohne Höchstbreite, Aufgaben links, Batteriewechsel rechts; Automationen zweispaltig */
.w2 .wgrid.wpflege{grid-template-columns:repeat(auto-fill,minmax(min(100%,720px),1fr))}
.w2 .wgrid.wpflege.wzwei{grid-template-columns:minmax(0,1fr) minmax(0,1fr);grid-template-rows:auto auto auto 1fr}
.w2 .wzwei>.wsec{grid-column:1}.w2 .wzwei>.wsec.batt{grid-column:2;grid-row:1/-1}
.w2 .wgrid.wauto{max-width:none}.w2 .wauto>.ausearch{max-width:480px}
.w2 .wauto>.section:not(.lang)>.wlist{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 28px}
.w2 .wauto>.section:not(.lang)>.wlist>.wrow:nth-child(2){border-top:0}
.wlist{padding:4px 8px 10px}
.wrow{display:flex;align-items:center;gap:12px;padding:10px 8px;border-top:1px solid var(--hv-line)}
.wrow:first-child{border-top:0}
.wic{flex:0 0 auto;width:40px;height:40px;border-radius:12px;display:grid;place-items:center;background:var(--hv-surface-2);color:var(--hv-dim)}
.wrow.due .wic{background:rgba(255,160,70,.18);color:#ffa046}
.wtx{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}
.wtx b{font-weight:600;font-size:14.5px;overflow:hidden;text-overflow:ellipsis}
.wtx small{font-size:12px;color:var(--hv-dim);overflow:hidden;text-overflow:ellipsis}
.wbtns{flex:0 0 auto;display:flex;gap:6px;align-items:center}
.narrow .wrow{flex-wrap:wrap}.narrow .wbtns{width:100%;justify-content:flex-end}
/* Barrierearm: sichtbarer Tastaturfokus (:host davor, damit Modul-Stile mit all:unset ihn nicht löschen) */
:host :focus-visible{outline:2px solid var(--hv-accent);outline-offset:2px}
:host .inp:focus-visible,:host input:focus-visible,:host select:focus-visible,:host textarea:focus-visible{outline-offset:0}
.sr{position:absolute!important;width:1px;height:1px;margin:-1px;padding:0;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}
/* „Bewegung reduzieren“ des Systems: alle Animationen und Übergänge aus */
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation-duration:.01ms!important;animation-iteration-count:1!important;animation-delay:0s!important;transition-duration:.01ms!important;transition-delay:0s!important;scroll-behavior:auto!important}}
/* Wandpanel „Große Schrift“: Inhalt der Seiten vergrößert (Leiste und Schoner bleiben) */
.app.big .wrap{zoom:1.15}
`;

const LOGO = `<svg viewBox="0 0 48 48" aria-hidden="true"><defs><linearGradient id="hvg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7cc4ff"/><stop offset="1" stop-color="#9a86ff"/></linearGradient></defs>
<path d="M5.5 22.5 24 7l18.5 15.5" fill="none" stroke="url(#hvg)" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M11 20v19a2.5 2.5 0 0 0 2.5 2.5h21A2.5 2.5 0 0 0 37 39V20" fill="none" stroke="url(#hvg)" stroke-width="3.4" stroke-linejoin="round"/>
<path d="M11 30.5h26" stroke="url(#hvg)" stroke-width="2" opacity=".55"/>
<rect x="15.5" y="22.5" width="7" height="5" rx="1.3" fill="#ffc457"/><rect x="25.5" y="22.5" width="7" height="5" rx="1.3" fill="url(#hvg)" opacity=".45"/>
<rect x="15.5" y="33.5" width="7" height="5" rx="1.3" fill="url(#hvg)" opacity=".45"/><rect x="25.5" y="33.5" width="7" height="5" rx="1.3" fill="#ffc457"/></svg>`;

/* ------------------------------------------------------------------------ */
/*  Stile je Modul: erst laden, wenn das Modul etwas anzeigt                  */
/* ------------------------------------------------------------------------ */
const TOPIC = new Map();   // Name → CSS (angemeldet beim Laden des Moduls)
const USED = new Set();    // schon gebraucht; bleibt, damit spätere Neuaufbauten es gleich mitbringen
let cssRoot = null;        // Shadow-Root des Panels (für Stile, die zwischen zwei Neuaufbauten dazukommen)

/** CSS eines Moduls anmelden; liefert den Namen für useCss. */
function defCss(name, css) { TOPIC.set(name, css); return name; }

/** CSS eines Moduls in die Seite holen (einmal; billig, wenn schon da). */
function useCss(name) {
  if (USED.has(name)) return;
  USED.add(name);
  if (cssRoot && cssRoot.isConnected !== false) {
    const st = document.createElement("style");
    st.dataset.css = name; st.textContent = TOPIC.get(name) || "";
    cssRoot.appendChild(st);
  }
}

/** Gebrauchte Stile der Module als <style>-Blöcke für den Neuaufbau des Panels. */
const pageCss = () => [...USED].map((n) => `<style data-css="${n}">${TOPIC.get(n) || ""}</style>`).join("");

/** Wohin useCss zwischen zwei Neuaufbauten anhängt (null während des Aufbaus). */
function setCssRoot(root) { cssRoot = root; }

/** Alle angemeldeten Stile (Dashboard-Karten: eigener Shadow-Root, klein genug). */
const allCss = () => STYLES + [...TOPIC.values()].join("\n");

export { allCss, defCss, LOGO, pageCss, setCssRoot, STYLES, useCss };
