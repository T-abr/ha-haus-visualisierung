/* Haus Visualisierung – Seiten der neuen Designs („3D-Haus“, „Dunkel“), deren Aufbau bleibt: Raumseite, Beschattung, Musik,
 * Kalender, Listen, Pflege, Alarme, Automationen, Einstellungen, dazu Bildschirmschoner, Klingel und Alarm am Grundriss.
 * Hier steht nur Aussehen (CSS); design.js hängt es hinter seine Farben und Karten. Die Hauptseiten mit eigener Bühne stehen
 * in design-seiten.js und design-fachseiten.js, darunter gelten diese Regeln für die bisherigen Karten ebenso. */

const N = ":host([data-design])", D3 = ":host([data-design=haus3d])";
/** Gewählt = weiße Fläche mit dunkler Schrift, wie in Navigation und Umschaltern */
const WEISS = "background:var(--dz-an);color:var(--dz-an-text);border-color:transparent";

const WEITERE_CSS = `
/* ---------- Gemeinsam: Überschriften, Zeilen, Knöpfe ---------- */
${N} .app:not(.narrow) .ptitle{min-height:52px;margin-bottom:16px}
${N} .ptitle .psub{font-size:16px}${N} .app.narrow .ptitle .psub{font-size:14px}
${N} .app .fhead{font-size:17px;letter-spacing:-.1px;text-transform:none;color:var(--hv-text)}${N} .app .fhead .sp{height:0}
${N} .app .secttitle{font-size:17px}
${N} .app .shead{padding:14px 16px 4px}${N} .app .shead .st,${N} .app .rsub .st{font-size:16px}${N} .app .shead .gc,${N} .app .rsub .gc,${N} .app .secttitle .gc{font-size:14px}
${N} .app .rsub .gc{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:13px}
${N} .app .pbtn,${N} .app .gbtn,${N} .app .iconbtn{border-color:transparent}${N} .app .iconbtn{background:var(--hv-surface-2)}
${N} .app .pbtn{font-size:14px}
${N} .app .pbtn.on{${WEISS}}
${N} .app .tile.row{min-height:50px;padding:6px 10px 6px 6px;border-color:transparent}
${N} .app .tile.row .tname{font-size:15px}${N} .app .tile.row .tstate,${N} .app .tile.row .tsub,${N} .app .tile.row .tmeta{font-size:13px}
${N} .app .tile.row .tval{font-size:16px;font-weight:500}
${N} .app .tile.row.kcell{min-height:0;padding:0}
/* An = Farbe des Geräts: Füllstand als ruhige Fläche, Symbol voll gefärbt */
${N} .app .tile.light .fill{background:color-mix(in srgb,var(--hv-warm) 30%,transparent)}${N} .app .tile.light.on{border-color:transparent}
${N} .app .tile.light.on .tic{background:var(--lc,var(--hv-warm));color:#1C1608}
${N} .app .tile.cover .cfill{background:color-mix(in srgb,var(--hv-cool) 20%,transparent)}${N} .app .tile.cover.on .tic{background:var(--hv-cool);color:#0C1A28}
${N} .app .tile.climate.heating{border-color:transparent}${N} .app .tile.climate.heating .tic{background:var(--hv-heat);color:#2A1206}
${N} .app .tile.switch.on .tic{background:var(--hv-ok);color:#0C2418}
${N} .app .tile.media.on .tic,${N} .app .tile.presence.on .tic{background:var(--dz-an);color:var(--dz-an-text)}
${N} .app .tile.alert{border-color:transparent;background:color-mix(in srgb,var(--hv-alert) 20%,transparent)}${N} .app .tile.alert .tic{background:var(--hv-alert);color:#2A0B05}
/* ---------- Raumseite ---------- */
${N} .app .hero.slim{border-radius:var(--hv-r);padding:4px 0 8px;overflow:visible;background:none;border-color:transparent;box-shadow:none}
${N} .app .hero.slim:has(>.pic){padding:16px 18px;overflow:hidden;background:var(--hv-glass)}
${N} .app .hero.slim h1{font-size:46px;font-weight:500;letter-spacing:-2px;line-height:1.05;gap:14px}${N} .app .hero.slim h1 ha-icon{--mdc-icon-size:34px;color:var(--hv-text)}
${N} .app .hero.slim .hero-clim{font-size:17px;gap:12px}${N} .app .hero.slim .hero-clim .ht{font-size:27px;font-weight:500;letter-spacing:-.8px}
/* Unter 1400 px zwei Zeilen: Name und Klima, darunter die Knöpfe; die Glocke bleibt oben rechts */
@media (max-width:1399px){${N} .app:not(.narrow) .hero.slim .hrow>.sp{flex:1 0 100%;height:0}${N} .app:not(.narrow) .hero.slim .hvbell{position:absolute;right:0;top:4px}${N} .app:not(.narrow) .hero.slim .hrow{padding-right:52px}}
${N} .app .hero.slim .crumb{font-size:15px;letter-spacing:0;color:var(--hv-dim)}
${N} .app .hero.slim .iconbtn{width:44px;height:44px;border-radius:50%}${N} .app .hero.slim .pbtn{min-height:44px;padding:0 16px;font-size:15px;border-radius:99px}
${N} .app .hero .pbtn.hl.on{background:var(--hv-warm);color:#1C1608}
${N} .app .schip{padding:0 15px 0 11px;min-height:40px;font-size:14px;background:var(--hv-surface-2);color:var(--hv-text);border-color:transparent}${N} .app .schip ha-icon{--mdc-icon-size:18px;color:#B9A4FF}${N} .app .schip.szadd{background:none;box-shadow:inset 0 0 0 1px var(--hv-line)}
${N} .app .vstrip{gap:8px;margin-bottom:16px}${N} .app .vchip{padding:5px 15px 5px 5px;font-size:14px;border-color:transparent}${N} .app .vchip .tic{width:30px;height:30px}${N} .app .vchip .tic ha-icon{--mdc-icon-size:17px}
${N} .app .vchip .tname,${N} .app .vchip .tval,${N} .app .vchip .tstate{font-size:14px}
${N} .app .vchip.alert{background:var(--hv-alert);color:#2A0B05}${N} .app .vchip.alert .tic{background:rgba(0,0,0,.14);color:inherit}${N} .app .vchip.alert .tval,${N} .app .vchip.alert .tstate{color:inherit}
${N} .app.narrow .hero.slim h1{font-size:34px;letter-spacing:-1.4px;gap:9px;white-space:normal;overflow-wrap:anywhere}${N} .app.narrow .hero.slim h1 ha-icon{--mdc-icon-size:26px}
${N} .app.narrow .hero.slim .hero-clim .ht{font-size:21px}${N} .app.narrow .hero.slim .hero-clim{font-size:15px}${N} .app.narrow .hero.slim .pbtn{padding:0 13px}
${N} .app.narrow .vchip{padding-right:12px}
/* ---------- Beschattung, Wetter ---------- */
${N} .app .shd h3{font-size:17px}${N} .app .shint,${N} .app .swarn{border-radius:18px;background:var(--hv-surface)}${N} .app .shint{padding:12px 16px}
${N} .app .shint.jetzt,${N} .app .swarn:not(.info){background:color-mix(in srgb,var(--hv-warm) 18%,transparent)}${N} .app .swarn.severe{background:color-mix(in srgb,var(--hv-alert) 24%,transparent)}
${N} .app .shint b,${N} .app .swarn b{font-size:15px}${N} .app .shint small,${N} .app .swarn small{font-size:14px}
/* ---------- Musik ---------- */
${N} .app .msstage{border-radius:var(--hv-r);padding:24px 26px}${N} .app .msstage::after{background:linear-gradient(90deg,rgba(11,12,24,.72),rgba(11,12,24,.34) 60%,rgba(11,12,24,.55))}
${N} .app .msbg{opacity:.75;filter:blur(44px) saturate(1.5)}
${N} .app .msstage>.mscov{border-radius:24px}${N} .app .mstile .mscov{border-radius:14px}
${N} .app .mscrumb{font-size:15px;letter-spacing:0;text-transform:none}
${N} .app .msstage .mstitle{font-size:40px;font-weight:500;letter-spacing:-1.6px;line-height:1.08}${N} .app .msstage .msartist{font-size:18px}
${N} .app .msprog{height:6px;border-radius:6px}${N} .app .msprog i{background:var(--dz-an);border-radius:6px}${N} .app .mstime{font-size:13px;margin-top:-4px}
${N} .app .msctl .btn.big,${N} .app .mstile.on .mspb{background:var(--dz-an);color:var(--dz-an-text)}${N} .app .msctl .btn.on{${WEISS}}
${N} .app .mschip{padding:0 15px 0 11px;min-height:40px;font-size:14px;border-color:transparent;background:var(--hv-surface)}${N} .app .mschip.on{${WEISS}}${N} .app .mschip.on ha-icon{color:inherit}
${N} .app .mstile{border-radius:22px;padding:14px;background:var(--hv-glass)}${N} .app .mstile.on{background:var(--hv-surface-2);border-color:transparent}${N} .app .mstile.sel{box-shadow:inset 0 0 0 2px var(--dz-an)}
${N} .app .mstile .msname b,${N} .app .msfhd b,${N} .app .mstv>summary b{font-size:16px}${N} .app .msline{font-size:14px}
${N} .app .msgrpb{border:0;border-radius:24px;background:var(--hv-surface)}
${N} .app .msfav{padding:18px 20px 20px}${N} .app .msfb .fc{border-radius:22px}${N} .app .msfb{font-size:14px}
${N} .app.narrow .msstage{padding:18px}${N} .app.narrow .msstage .mstitle{font-size:26px;letter-spacing:-.9px}${N} .app.narrow .msstage .msartist{font-size:15px}
/* ---------- Kalender ---------- */
${N} .app .kwrap{gap:14px;grid-template-columns:minmax(0,1fr) 326px}${N} .app .kmonth{padding:14px;gap:6px}${N} .app .kwds,${N} .app .kwk{column-gap:6px}
${N} .app .kwd{font-size:14px}${N} .app .kleg{font-size:14px}
${N} .app .kcell{border-radius:14px;padding:6px 8px}${N} .app .kcell .kn{display:inline-grid;place-items:center;min-width:20px;height:20px;margin:-3px 0 0 -4px;font-size:13px;border-radius:99px}
${N} .app .kcell.today{box-shadow:none}${N} .app .kcell.today .kn{background:var(--dz-an);color:var(--dz-an-text)}${N} .app .kcell.sel{box-shadow:inset 0 0 0 2px var(--dz-an)}
${N} .app .kev{border-radius:8px;border-left-width:3px;font-size:13px}
${N} .app .kdlist{padding:20px 22px;gap:10px}${N} .app .kdlist h2{font-size:17px;font-weight:600}${N} .app .kdlist h2 small{font-size:14px;color:var(--hv-dim);font-weight:400}
${N} .app .kdi{border-radius:16px;padding:11px 14px;border-left-width:4px;font-size:15px}${N} .app .kdi .kdt,${N} .app .kdi small{font-size:14px}
${N} .app.narrow .kwrap{grid-template-columns:minmax(0,1fr)}${N} .app.narrow .kmonth{padding:10px}${N} .app.narrow .kmini .kcell{padding:5px 3px}
@media (max-width:1100px){${N} .app .kwrap{grid-template-columns:minmax(0,1fr)}}
/* ---------- Listen ---------- */
${N} .app .lscard{padding:18px 20px 20px}${N} .app .lshd b{font-size:17px}${N} .app .lshd small{font-size:14px}
${N} .app .lsadd .inp{border-radius:99px;padding:12px 18px;font-size:16px}${N} .app .lsadd .pbtn{width:48px;height:48px;padding:0;justify-content:center}
${N} .app .lsit{min-height:50px;padding:10px 14px;border-radius:16px;background:var(--hv-surface);font-size:16px}${N} .app .lsit small{font-size:13px}${N} .app .lsov .lsit{min-height:42px;padding:7px 12px;font-size:15px}
${N} .app .lssub{font-size:14px}${N} .app .lssug{padding:0 14px 0 10px;min-height:40px;font-size:14px;border-color:transparent;background:var(--hv-surface)}
${N} .app .lsnote{border-radius:20px;transform:none;padding:16px 40px 18px 18px;font-size:16px;box-shadow:0 8px 24px rgba(5,6,18,.3)}${N} .app .lsnote p{font-size:14px}
/* ---------- Pflege, Automationen (Zeilen wie in Listen) ---------- */
${N} .app .wrow{font-size:15px}${N} .app .wrow.due .wdone{${WEISS}}
${N} .app .wbar{height:8px;border-radius:8px}${N} .app .wbar i{border-radius:8px}
${N} .app .tile.batt .bar{height:8px;border-radius:8px}${N} .app .tile.batt .bar i{border-radius:8px}
/* ---------- Alarme und Hausmodus ---------- */
${N} .app .altab.active,${N} .app .altab.on,${N} .app .ftab.active,${N} .app .ftab.on{${WEISS}}${N} .app .altab.active ha-icon,${N} .app .altab.on ha-icon,${N} .app .ftab.active ha-icon,${N} .app .ftab.on ha-icon{color:inherit}
${N} .app .alcol{padding:18px 20px 20px;border-radius:var(--hv-r)}${N} .app .alh{font-size:17px;font-weight:600;padding:0 0 10px}${N} .app .alh.sub{font-size:15px}
${N} .app .alin{border-color:transparent;border-radius:18px;padding:11px 12px}${N} .app .alic,${N} .app .alq,${N} .app .alclose{border-radius:50%;border-color:transparent}
${N} .app .alrow.alarm .alin{background:color-mix(in srgb,#E5484D 24%,transparent)}${N} .app .alrow.alarm .alic{background:#E5484D;color:#fff}${N} .app .alrow.warn .alic{background:var(--hv-alert);color:#2A0B05}
${N} .app .alrow.sel .alin{border-color:transparent;box-shadow:inset 0 0 0 2px var(--dz-an)}
${N} .app .alti{font-size:15px}${N} .app .alsu{font-size:13px}${N} .app .alinfo{font-size:15px;gap:8px}${N} .app .aldh .ssic{border-radius:50%}
${N} .app .hmseg{gap:3px;padding:4px;border-radius:22px;background:var(--hv-surface)}${N} .app .hmb{border:0;border-radius:18px;background:none;font-size:12.5px;color:var(--hv-text)}
${N} .app .hmcard .hmb.on{background:var(--dz-an);color:var(--dz-an-text)}${N} .app .hmcard .hmb.on ha-icon{color:inherit}
/* ---------- Einstellungen: nur Farben und Schrift ---------- */
${N} .app .stab{font-size:15px;letter-spacing:0;text-transform:none;font-weight:600;border-radius:99px;padding:8px 12px}
${N} .app .snav{font-size:15px;border-radius:99px;padding:8px 14px}${N} .app:not(.narrow) .snav.on{background:var(--dz-an);color:var(--dz-an-text)}${N} .app:not(.narrow) .snav.on .sn ha-icon{color:inherit}
${N} .app:not(.narrow) .snav.on .itip,${N} .app:not(.narrow) .snav.on .smark ha-icon{color:inherit}
${N} .app .fl-title{font-size:15px;letter-spacing:0;text-transform:none;font-weight:600;color:var(--hv-text)}
${N} .app .srow .lbl{font-size:15px}${N} .app .srow .lbl small{font-size:13px}${N} .ipop{border-radius:16px;background:var(--dz-fest);color:var(--hv-text)}
/* ---------- Klingel ---------- */
${N} .app .bellbg .bell.glass{background:var(--dz-fest);border-color:transparent;border-radius:32px;overflow:hidden;box-shadow:inset 0 0 0 1px var(--hv-line),0 30px 80px rgba(0,0,0,.5)}
${N} .bhead{padding:18px 20px;gap:14px}${N} .bic{width:50px;height:50px;border-radius:50%;background:var(--hv-warm);color:#1C1608}
${N} .bt{font-size:25px;font-weight:600;letter-spacing:-.6px}${N} .bs,${N} .bcount{font-size:14px}
${N} .bcam{margin:0 14px;border-radius:22px;overflow:hidden}${N} .bacts{padding:16px 20px 18px;gap:10px}
${N} .app .bacts .pbtn{min-height:52px;padding:0 20px;font-size:16px}${N} .app .bunlock{background:var(--hv-ok);color:#0C2418}${N} .app .bunlock[data-armed="1"]{background:var(--hv-alert);color:#2A0B05}
${N} .app.narrow .bt{font-size:21px}${N} .app.narrow .bacts{padding:14px;gap:7px}${N} .app.narrow .bacts .pbtn{min-height:48px;padding:0 12px;gap:6px;font-size:14px}${N} .app.narrow .bcam{margin:0 10px}
/* ---------- Alarm am Grundriss ---------- */
${N} .app .gpalarm{border:0;border-radius:24px;padding:14px 18px;background:#E5484D;color:#fff}${N} .app .gpalarm>ha-icon,${N} .app .gpalarm .gpat small,${N} .app .gpalarm .gpan{color:#fff}
/* ---------- Bildschirmschoner: bleibt fast schwarz (OLED, Echo Show), ohne Unschärfe ---------- */
${N} .saver{background:#05060C}${D3} .saver:not(.ph){background:radial-gradient(120% 90% at 50% 110%,#14172E,#05060C 62%)}${N} .saver.night,${N} .saver.black{background:#000}
${N} .svbox{color:#fff}${N} .svclock{font-weight:300;letter-spacing:-.055em}${N} .svdate{font-weight:500;color:rgba(255,255,255,.82)}
${N} .svrow{gap:14px 30px;font-weight:500;color:#fff}${N} .svrow ha-icon{color:#8CC8FF}${N} .svcal,${N} .svcal ha-icon{color:rgba(255,255,255,.8)}
${N} .svstat{display:flex;flex-wrap:wrap;gap:8px;justify-content:center}${N} .svstat span{padding:10px 20px 10px 16px;background:rgba(255,255,255,.1);font-weight:500}
${N} .svstat .ok{color:#5EE3A1}${N} .svstat .info{color:#8CC8FF}${N} .svstat .warn{color:#FFB59E;background:rgba(255,138,101,.2)}${N} .svstat .alarm{color:#fff;background:#E5484D}
${N} .saver.ph .svstat{justify-content:inherit}
`;

export { WEITERE_CSS };
