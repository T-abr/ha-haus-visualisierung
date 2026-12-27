/* Haus Visualisierung – Rahmen der Alltagsseiten im Design „3D-Haus“ (Raum, Musik, Kalender, Listen, Pflege, Alarme,
 * Automationen): Bild aus dem Hauspaket über die ganze Bühne, Karten links und rechts, Schilder an Punkten im Bild; am Handy
 * der passende Ausschnitt oben, die Karten darunter. Unter der Bühne folgt wie überall die bisherige Seite.
 * Fehlt das Bild im Paket oder gilt ein anderes Design, bleibt es bei der bisherigen Seite allein. */

import { esc, icon } from "./grundlagen.js";
import { ansicht } from "./buehne.js";
import { designOf, formIst } from "./design.js";
import { grundStil, leer, mehrHTML, menuKnopf, wartet } from "./design-seiten.js";
import { paketHaus } from "./hauspaket.js";
import { defCss, useCss } from "./stile.js";

const STIL = defCss("design-rahmen", `
/* Bild: --z vergrößert, --fx/--fy = Mitte des Ausschnitts (Anteil am Bild); --sl/--st = Lage der Bühne, auch für die Schilder */
.app .dnh .dzbild .dzst{--W:calc(max(100cqw,100cqh*var(--ar))*var(--z,1));--sl:calc((100cqw - var(--W))/2);--st:calc((100cqh - var(--W)/(var(--ar)))/2);position:absolute;width:var(--W);left:var(--sl);top:var(--st)}
.app .dnh .dzbild.fok .dzst{--sl:calc((100cqw - var(--dnr,0px))/2 - var(--fx)*var(--W));--st:calc(54cqh - var(--fy)*var(--W)/(var(--ar)))}
.dnl,.dnr{position:absolute;z-index:2;top:100px;bottom:22px;display:flex;flex-direction:column;gap:12px;pointer-events:none;overflow:hidden auto;scrollbar-width:none;border-radius:28px}
.dnl>*,.dnr>*{pointer-events:auto;flex:none}.dnl{left:36px;width:var(--dnl,330px)}.dnr{right:36px;width:var(--dnr,334px)}
.dnh.viele .dnl{bottom:100px}
/* Unter 1500 px reicht die Navigation unten bis unter die rechten Karten */
@media (max-width:1500px){.app:not(.narrow) .dnh.viele .dnr{bottom:100px}}
.dnl .fuellt,.dnr .fuellt{flex:0 1 auto;min-height:0;display:flex;flex-direction:column}.fuellt>.dnlst{overflow:hidden auto;min-height:0;scrollbar-width:none}
.dnl::-webkit-scrollbar,.dnr::-webkit-scrollbar,.dnlst::-webkit-scrollbar{display:none}
/* Schild an einem Punkt: Punkt genau an der Stelle, Beschriftung darüber und immer im sichtbaren Teil */
.dnpp{position:absolute;inset:0;pointer-events:none}
.dnpp>i{position:absolute;left:var(--x);top:var(--y);width:10px;height:10px;margin:-5px 0 0 -5px;border-radius:50%;background:var(--f,#fff);box-shadow:0 0 0 4px rgba(255,255,255,.25)}
.dnpp>i::before{content:"";position:absolute;left:4px;bottom:12px;width:2px;height:16px;background:linear-gradient(rgba(255,255,255,.85),rgba(255,255,255,.25))}
.dnpl{position:absolute;pointer-events:auto;transform:translateX(-50%);left:clamp(calc(var(--dnli,0px) + 100px - var(--sl)),var(--x),calc(100cqw - var(--dnre,0px) - 100px - var(--sl)));top:max(calc(104px - var(--st)),calc(var(--y) - 76px));min-height:46px;max-width:240px;padding:7px 15px 7px 11px;border-radius:18px;display:flex;align-items:center;gap:9px;text-align:left;color:#fff;line-height:1.2;background:rgba(18,19,36,.76);box-shadow:inset 0 0 0 1px rgba(255,255,255,.18),0 8px 24px rgba(5,6,18,.4)}
.dnpl ha-icon{--mdc-icon-size:22px;flex:none;color:var(--f,#fff)}.dnpl span{min-width:0}.dnpl b,.dnpl small{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.dnpl b{font-size:16px;font-weight:600}.dnpl small{font-size:14px;color:var(--hv-dim)}.dnpl small:empty{display:none}
.dnpp.warnt .dnpl{background:var(--hv-alert);color:#2A0B05}.dnpp.warnt .dnpl ha-icon,.dnpp.warnt .dnpl small{color:inherit}.dnpp.weg{display:none}
/* Bausteine */
.dnb{display:flex;align-items:center;justify-content:center;gap:8px;min-height:50px;padding:0 20px 0 15px;border-radius:99px;font-size:16px;font-weight:600;white-space:nowrap;background:rgba(20,21,38,.62);box-shadow:inset 0 0 0 1px rgba(255,255,255,.13)}.dnb ha-icon{--mdc-icon-size:22px;flex:none}.dnb.hell{background:#fff;color:#15162A}.dnb.gelb{background:var(--hv-warm);color:#1C1608}.dnb[hidden]{display:none}
.dnb.rund{width:50px;padding:0;flex:none}
.dzk .dnb{background:var(--hv-surface-2);box-shadow:none;min-height:46px}.dzk .dnb.hell{background:#fff}
.dnseg{display:flex;gap:2px;padding:4px;border-radius:99px;background:rgba(20,21,38,.62);box-shadow:inset 0 0 0 1px rgba(255,255,255,.13);overflow:auto hidden;scrollbar-width:none}.dnseg button{flex:none;display:flex;align-items:center;gap:8px;height:42px;padding:0 16px;border-radius:99px;font-size:15px;font-weight:600;white-space:nowrap}.dnseg button.an{background:var(--dz-an);color:var(--dz-an-text)}
.dnseg i{min-width:22px;height:22px;padding:0 5px;border-radius:99px;display:grid;place-items:center;font-style:normal;font-size:14px;background:var(--hv-warm);color:#1C1608}.dnseg i.rot{background:var(--hv-alert)}
.dnz{display:flex;align-items:center;gap:13px;min-height:52px;text-align:left;width:100%}.dnz>ha-icon{--mdc-icon-size:23px;flex:none;color:var(--f,var(--hv-dim))}.dnz>span{flex:1;min-width:0;line-height:1.28}.dnz b,.dnz small{display:block;overflow:hidden;text-overflow:ellipsis}.dnz b{font-size:16px;font-weight:600}.dnz small{font-size:14px;color:var(--hv-dim)}
.dnz .dnk{flex:none;width:44px;height:44px;border-radius:50%;display:grid;place-items:center;background:var(--hv-surface-2)}.dnk ha-icon{--mdc-icon-size:22px}
.dnleer{margin:8px 0 0;font-size:15px;color:var(--hv-dim)}
.dnh .dzkopf .dnseg{max-width:min(560px,46vw)}
/* Gewählte Karten schmaler auf kleinen, breiter auf großen Bildschirmen */
.app.f-mittel .dnh{--dnk:.88}.app.f-mittel .dnh .dnr{width:min(var(--dnr,334px),40vw)}.app.f-mittel .dnh .dnl{width:min(var(--dnl,330px),32vw)}
@media (min-width:2200px) and (min-height:1100px){.w2 .dnh .dnr{width:calc(var(--dnr,334px) + 60px)}.w2 .dnh .dnl{width:calc(var(--dnl,330px) + 60px)}}
/* Hochkant (Tablet): Bild oben, Karten darunter */
.app.f-hoch .dzh.dnh{height:auto;padding-bottom:112px}.app.f-hoch .dnh .dzkopf{flex-wrap:wrap}.app.f-hoch .dnh .dzkopf .dnseg{max-width:100%}.app.f-hoch .dnh .dzbild{position:relative;inset:auto;height:62vw;height:min(62vw,54vh);flex:none;margin:-94px -36px 0}.app.f-hoch .dnh .dnl,.app.f-hoch .dnh .dnr{position:static;width:auto;--dnr:0px;--dnl:0px;overflow:visible}.app.f-hoch .dnh .dnpl{--dnre:0px;--dnli:0px}
/* Handy */
.app.narrow .dnh .dzbild{position:relative;inset:auto;flex:none;height:var(--dnbh,320px);margin:-68px -14px -52px;-webkit-mask-image:linear-gradient(#000 74%,transparent);mask-image:linear-gradient(#000 74%,transparent)}
.app.narrow .dnh .dzbild .dzst,.app.narrow .dnh .dzbild.fok .dzst{--W:calc(100cqw*var(--zh,2.1));--sl:clamp(100cqw - var(--W),50cqw - var(--fx,.5)*var(--W),0px);--st:clamp(var(--dnbh,320px) - var(--W)/(var(--ar)),calc(var(--dnbh,320px)*.54) - var(--fy,.5)*var(--W)/(var(--ar)),0px)}
.app.narrow .dnh>*:not(.dzbild){position:relative;z-index:1}.app.narrow .dnh .dnl,.app.narrow .dnh .dnr{position:relative;inset:auto;width:auto;overflow:visible;gap:10px}
.app.narrow .dnh>.dzkopf{z-index:3;flex-wrap:nowrap}.narrow .dnh .dzkopf h1{font-size:32px;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;line-height:1.15}.narrow .dnraum .dzkopf h1,.narrow .dnauto .dzkopf h1{font-size:27px}.narrow .dnh .dzkopf .dzunter{margin-left:auto;text-align:right;flex:none;max-width:46%}
.narrow .dnpl{left:clamp(calc(93px - var(--sl)),var(--x),calc(100cqw - 93px - var(--sl)));top:max(calc(66px - var(--st)),calc(var(--y) - 60px));min-height:36px;max-width:170px;padding:5px 12px 5px 9px;gap:7px;border-radius:14px}.narrow .dnpl b{font-size:14px}.narrow .dnpl small{font-size:12px}.narrow .dnpl ha-icon{--mdc-icon-size:19px}
.narrow .dnseg{align-self:stretch}.narrow .dnseg button{flex:1 0 auto;justify-content:center;height:40px;padding:0 12px;font-size:14px}.narrow .dnb{min-height:48px;font-size:15px;padding:0 16px 0 12px}.narrow .dnb.rund{width:48px;padding:0}
`);

/** Stile der Bühnenseiten, auch für die Einstellungen */
const rahmenStil = () => { grundStil(); useCss(STIL); };

const zurueckKnopf = () => `<button class="dnb rund" data-act="go" data-to="" title="Übersicht" aria-label="Zurück zur Übersicht">${icon("mdi:arrow-left")}</button>`;
/** Kopfzeile: vorn das Menü (oder ein eigener Knopf), Titel, zwei Zeilen daneben, rechts Knöpfe (nicht am Handy, wenn eng = false) */
const kopfHTML = (p, titel, unter, rechts = "", o = {}) => `<header class="dzkopf">${menuKnopf()}${o.vorn || ""}<h1>${esc(titel)}</h1><div class="dzunter">${unter}</div>${p._isNarrow ? "" : `<span class="sp"></span>${rechts}`}</header>`;

/** Bühne mit Karten. o: { cls, kopf, bild (buehneHTML …), links, rechts (HTML), breite: [links, rechts] in px,
 *  fok: { x, y, z (Vergrößerung am Bildschirm, ohne = ganzes Bild), zh (am Handy) } (Mitte des Ausschnitts, Anteile 0–1), hoehe (Bild am Handy) } */
function rahmenHTML(p, o) {
  const [bl, br] = o.breite || [330, 334], F = o.fok || {}, eng = p._isNarrow, breit = formIst(p, "f-breit");
  const stil = [`--dnl:${bl}px;--dnr:${br}px;--dnli:${o.links && !eng ? bl + 36 : 0}px;--dnre:${o.rechts && !eng ? br + 36 : 0}px`,
    F.x !== undefined ? `--fx:${F.x.toFixed(4)};--fy:${F.y.toFixed(4)}` : "", F.z ? `--z:${F.z}` : "", F.zh ? `--zh:${breit ? Math.max(1, F.zh * 0.55).toFixed(2) : F.zh}` : "", o.hoehe ? `--dnbh:${breit ? "clamp(220px,min(46vw,56vh),520px)" : `${o.hoehe}px`}` : ""].filter(Boolean).join(";");
  return `<section class="dzh d3 dnh ${o.cls || ""}${p._wallIsOn() ? "" : " viele"}" style="${stil}">${o.kopf}<div class="dzbild${F.z ? " fok" : ""}">${o.bild}</div>
    ${o.oben || ""}${o.links ? `<div class="dnl">${o.links}</div>` : ""}${o.rechts ? `<div class="dnr">${o.rechts}</div>` : ""}${mehrHTML(p)}</section>`;
}

/** Schild an einem Punkt. o: { u (Bindung), ic, t, s, f (Farbe), cls, attr (Attribute des Knopfs), daten (Attribute der Bindung) } */
function schildHTML(x, a, o) {
  const k = o.attr ? "button" : "div";
  return `<div class="dnpp ${o.cls || ""}"${o.u ? ` data-u="${o.u}"` : ""} ${o.daten || ""} style="--x:${((x.x / a.w) * 100).toFixed(2)}%;--y:${((x.y / a.h) * 100).toFixed(2)}%${o.f ? `;--f:${o.f}` : ""}"><i></i><${k} class="dnpl" ${o.attr || ""}>${icon(o.ic)}<span><b>${esc(o.t || "")}</b><small>${esc(o.s || "")}</small></span></${k}></div>`;
}
/** Mitte des Ausschnitts als Anteil am Bild */
const mitte = (x, a, z, zh) => ({ x: x.x / a.w, y: x.y / a.h, z, zh });
const segHTML = (l, name) => `<div class="dnseg" role="group" aria-label="${esc(name)}">${l.map(([attr, t, an]) => `<button ${attr} class="${an ? "an" : ""}" aria-pressed="${!!an}">${t}</button>`).join("")}</div>`;

/** Seite aus Bühne und bisheriger Seite. bau(haus) liefert die Bühne oder "" (Paket ohne passendes Bild); rest = Überschrift
 *  der bisherigen Seite unter der Bühne, null = unverändert lassen. */
function buehnenSeite(p, titel, rest, bisher, bau) {
  if (designOf(p) !== "haus3d") return bisher();
  const wart = wartet(p, "haus3d"), haus = paketHaus(p._layout);
  rahmenStil();
  const oben = wart ? leer(p, esc(titel)) : haus ? bau(haus) : "";
  if (!oben) return bisher();
  const html = bisher();
  return `${oben}<div class="dzrest">${rest === null ? html : html.replace(/<h1>[^<]*<\/h1>/, `<h1>${rest}</h1>`)}</div>`;
}
/** Erste vorhandene Ansicht: [Schlüssel, Ansicht] oder null */
const ersteAnsicht = (L, ...keys) => { const k = keys.find((x) => x && ansicht(L, x)); return k ? [k, ansicht(L, k)] : null; };
/** Räume im Paket zu einem Bereich der Visualisierung */
const raeumeVon = (L, area) => Object.entries(((L && L.hauspaket) || {}).raeume || {}).filter(([, b]) => b === area).map(([r]) => r);
/** Etagenbild mit dem Ausschnitt eines Raums (für Pakete ohne Nahansicht): { key, a, fok } oder null */
function raumAusschnitt(p, haus, area) {
  const ids = raeumeVon(p._layout, area);
  for (const e of haus.etagen) {
    const r = e.raeume.find((x) => ids.includes(x.id));
    if (!r) continue;
    const l = r.flaechen.flat(), xs = l.map((q) => q[0]), ys = l.map((q) => q[1]);
    if (!l.length) return { key: `etage:${e.id}`, a: e, fok: mitte(r, e, 1, 2) };
    const b = Math.max(...xs) - Math.min(...xs), h = Math.max(...ys) - Math.min(...ys), g = Math.max(b / e.w, h / e.h);
    const m = { x: (Math.max(...xs) + Math.min(...xs)) / 2, y: (Math.max(...ys) + Math.min(...ys)) / 2 };
    return { key: `etage:${e.id}`, a: e, fok: mitte(m, e, +Math.min(2.4, Math.max(0.8, 0.52 / g)).toFixed(2), +Math.min(3.4, Math.max(1.4, 0.85 / g)).toFixed(2)) };
  }
  return null;
}
/** Zeichen setzen: Titel, Zeile, Symbol und Farbe eines Schilds */
function setzeSchild(el, { t, s, ic, f }) {
  const b = el.querySelector("b"), m = el.querySelector("small"), i = el.querySelector("ha-icon");
  if (t !== undefined && b.textContent !== t) b.textContent = t;
  if (s !== undefined && m.textContent !== s) m.textContent = s;
  if (ic && i.getAttribute("icon") !== ic) i.setAttribute("icon", ic);
  if (f) el.style.setProperty("--f", f);
}

export { buehnenSeite, ersteAnsicht, kopfHTML, mitte, raeumeVon, rahmenHTML, rahmenStil, raumAusschnitt, schildHTML, segHTML, setzeSchild, zurueckKnopf };
