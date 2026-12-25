/* Haus Visualisierung – Regler des neuen Designs: Drehregler (Solltemperatur), Lichtsäule (Helligkeit), Rollosäule (Stellung) und Ring (Anteil).
 * Reines HTML/SVG aus Funktionen, bedient über reglerAn(wurzel, fn): fn(id, wert, fertig) wird beim Ziehen laufend
 * (fertig = false) und beim Loslassen, Tippen oder per Pfeiltaste einmal mit fertig = true aufgerufen,
 * nach bloßem Tippen auf eine Säule mit getippt = true als viertem Wert.
 * Farben kommen aus den Variablen --hv-…, die Regler passen also in jedes Design. */

import { esc, icon, NF0, NF1 } from "./grundlagen.js";
import { defCss, useCss } from "./stile.js";

const STIL = defCss("regler", `
.rgd{position:relative;width:222px;max-width:100%;border-radius:32px}
.rgd svg{display:block;width:100%;height:auto;overflow:visible}
.rgd .bahn{fill:none;stroke:var(--hv-surface-2);stroke-width:16;stroke-linecap:round}
.rgd .wert{fill:none;stroke:var(--hv-heat);stroke-width:16;stroke-linecap:round}
.rgd .griff{fill:#fff}
.rgd .fang{fill:none;stroke:transparent;stroke-width:46;pointer-events:stroke;touch-action:none;cursor:pointer}
.rgd .strich{stroke:var(--hv-faint);stroke-width:2;stroke-linecap:round;opacity:.45}
.rgd .mitte{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;padding-bottom:8px;pointer-events:none}
.rgd .mitte b{font-size:50px;font-weight:400;letter-spacing:-3px;line-height:1;font-variant-numeric:tabular-nums}.rgd .mitte small{margin-top:5px;font-size:15px;color:var(--hv-dim)}
.rgd .pm{position:absolute;left:0;right:0;bottom:-2px;display:flex;justify-content:center;gap:12px;pointer-events:none}
.rgb{pointer-events:auto;width:48px;height:48px;border-radius:50%;display:grid;place-items:center;background:var(--hv-surface-2);color:var(--hv-text)}
.rgb ha-icon{--mdc-icon-size:24px}.rgb:active{transform:scale(.95)}
.rgs{min-width:0;text-align:center}
.rgs .saeule{position:relative;height:200px;border-radius:26px;background:var(--hv-surface-2);overflow:hidden;cursor:pointer;touch-action:none;user-select:none;-webkit-user-select:none}
.rgs .stand{position:absolute;left:0;right:0;bottom:0;height:var(--v);background:var(--hv-warm);transition:height .3s}
.rgs.zieht .stand{transition:none}
.rgs .sic{position:absolute;left:0;right:0;bottom:16px;display:flex;justify-content:center;color:var(--hv-text);transition:color .3s}.rgs .sic ha-icon{--mdc-icon-size:28px}
.rgs.an .sic{color:#1C1608}
/* Rollosäule: der Behang hängt von oben herunter, --v = offen */
.rgs.rollo .saeule{background:linear-gradient(rgba(140,200,255,.3),rgba(140,200,255,.12))}
.rgs.rollo .stand{bottom:auto;top:0;height:calc(100% - var(--v));background:repeating-linear-gradient(#D5D9E2 0 9px,#A9AFBC 9px 11px);box-shadow:0 3px 8px rgba(5,6,18,.4)}
.rgs.rollo .sic{color:var(--hv-text)}.rgs.rollo.zu .sic{color:#1C1E2B}.rgs.weg{opacity:.5}
.rgs.ziel .saeule::after{content:"";position:absolute;left:0;right:0;bottom:var(--z);height:3px;margin-bottom:-1px;background:var(--hv-warm)}
.rgs b{display:block;margin-top:10px;font-size:15px;font-weight:600;line-height:1.3;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.rgs small{font-size:15px;color:var(--hv-dim);font-variant-numeric:tabular-nums}
.rgr{position:relative;width:104px}.rgr svg{display:block;width:100%;height:auto}
.rgr circle{fill:none;stroke-width:8}.rgr .bahn{stroke:var(--hv-surface-2)}.rgr .wert{stroke-linecap:round;transition:stroke-dasharray .4s}
.rgr .mitte{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center}
.rgr b{font-size:24px;font-weight:600;letter-spacing:-.8px;line-height:1.1}.rgr small{font-size:13px;color:var(--hv-dim)}
`);

/* ---------- Drehregler: 270° ab unten links ---------- */
const G = 222, M = G / 2, R = M - 16, VON = 135, WEIT = 270;
const kreis = (grad, r = R) => { const w = (grad * Math.PI) / 180; return [(M + r * Math.cos(w)).toFixed(1), (M + r * Math.sin(w)).toFixed(1)]; };
const BOGEN = `M${kreis(VON).join(" ")}A${R} ${R} 0 1 1 ${kreis(VON + WEIT).join(" ")}`;
const STRICHE = Array.from({ length: 41 }, (_, i) => { const w = VON + (WEIT * i) / 40; return `M${kreis(w, R - 20).join(" ")}L${kreis(w, R - 27).join(" ")}`; }).join("");
const zahl = (v) => NF1.format(v);
const klemme = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const raste = (v, lo, hi, step) => klemme(Number((lo + Math.round((v - lo) / step) * step).toFixed(3)), lo, hi);
const anteil = (v, lo, hi) => klemme((v - lo) / (hi - lo), 0, 1);

/** o: { id, v, lo, hi, step, name, sub } */
function dialHTML(o) {
  useCss(STIL);
  const { id, lo = 5, hi = 30, step = 0.5, name = "", sub = "" } = o, v = klemme(Number(o.v) || lo, lo, hi), f = anteil(v, lo, hi), [x, y] = kreis(VON + WEIT * f);
  return `<div class="rgd" data-rg="dial" data-id="${esc(id)}" data-lo="${lo}" data-hi="${hi}" data-step="${step}" data-v="${v}" role="slider" tabindex="0" aria-label="${esc(name)}" aria-valuemin="${lo}" aria-valuemax="${hi}" aria-valuenow="${v}" aria-valuetext="${zahl(v)} Grad">
    <svg viewBox="0 0 ${G} ${G}" aria-hidden="true"><path class="bahn" d="${BOGEN}"/><path class="wert" d="${BOGEN}" pathLength="100" stroke-dasharray="${f * 100} 200"/><path class="strich" d="${STRICHE}"/><circle class="griff" cx="${x}" cy="${y}" r="13"/><path class="fang" d="${BOGEN}"/></svg>
    <div class="mitte"><b>${zahl(v)}°</b>${sub ? `<small>${esc(sub)}</small>` : ""}</div>
    <div class="pm"><button class="rgb" data-rgd="-1" tabindex="-1" aria-label="Kälter">${icon("mdi:minus")}</button><button class="rgb" data-rgd="1" tabindex="-1" aria-label="Wärmer">${icon("mdi:plus")}</button></div></div>`;
}

/** Lichtsäule. o: { id, v (0–100, 0 = aus), name, icon } */
function saeuleHTML(o) {
  useCss(STIL);
  const v = Math.round(klemme(Number(o.v) || 0, 0, 100));
  return `<div class="rgs${v ? " an" : ""}" data-rg="saeule" data-id="${esc(o.id)}" data-lo="0" data-hi="100" data-step="1" data-v="${v}" data-zuletzt="${v || 100}" style="--v:${v}%" role="slider" tabindex="0" aria-orientation="vertical" aria-label="Licht ${esc(o.name)}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${v}" aria-valuetext="${v ? `${v} %` : "aus"}">
    <div class="saeule"><span class="stand"></span><span class="sic">${icon(o.icon || "mdi:lightbulb")}</span></div><b>${esc(o.name)}</b><small>${v ? `${v} %` : "aus"}</small></div>`;
}

/** Rollosäule. o: { id, v (0 = zu, 100 = offen), name, icon } */
const rolloTxt = (v) => (v <= 0 ? "zu" : v >= 100 ? "offen" : `${v} %`);
function rolloHTML(o) {
  useCss(STIL);
  const v = Math.round(klemme(Number(o.v) || 0, 0, 100));
  return `<div class="rgs rollo${v < 20 ? " zu" : ""}" data-rg="rollo" data-id="${esc(o.id)}" data-lo="0" data-hi="100" data-step="5" data-v="${v}" style="--v:${v}%" role="slider" tabindex="0" aria-orientation="vertical" aria-label="Rollo ${esc(o.name)}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${v}" aria-valuetext="${rolloTxt(v)}">
    <div class="saeule"><span class="stand"></span><span class="sic">${icon(o.icon || "mdi:window-shutter")}</span></div><b>${esc(o.name)}</b><small>${rolloTxt(v)}</small></div>`;
}

/** Ring für einen Anteil in %. o: { v, name, farbe } */
function ringHTML(o) {
  useCss(STIL);
  const v = klemme(Number(o.v) || 0, 0, 100);
  return `<div class="rgr" role="img" aria-label="${esc(o.name)} ${NF0.format(v)} %"><svg viewBox="0 0 104 104" aria-hidden="true"><circle class="bahn" cx="52" cy="52" r="46"/><circle class="wert" cx="52" cy="52" r="46" pathLength="100" stroke-dasharray="${v} 200" transform="rotate(-90 52 52)" style="stroke:${esc(o.farbe || "var(--hv-ok)")}"${v ? "" : " hidden"}/></svg>
    <div class="mitte"><b>${NF0.format(v)} %</b><small>${esc(o.name)}</small></div></div>`;
}

/** Wert anzeigen (ohne fn aufzurufen); auch für neue Werte aus Home Assistant. */
function reglerSetzen(el, wert) {
  const lo = +el.dataset.lo, hi = +el.dataset.hi, v = klemme(Number(wert) || 0, lo, hi);
  el.dataset.v = v;
  el.setAttribute("aria-valuenow", v);
  if (el.dataset.rg === "dial") {
    const f = anteil(v, lo, hi), [x, y] = kreis(VON + WEIT * f), g = el.querySelector(".griff");
    el.querySelector(".wert").setAttribute("stroke-dasharray", `${f * 100} 200`);
    g.setAttribute("cx", x); g.setAttribute("cy", y);
    el.querySelector(".mitte b").textContent = `${zahl(v)}°`;
    el.setAttribute("aria-valuetext", `${zahl(v)} Grad`);
    return;
  }
  const n = Math.round(v), rollo = el.dataset.rg === "rollo", txt = rollo ? rolloTxt(n) : n ? `${n} %` : "aus";
  if (n && !rollo) el.dataset.zuletzt = n;
  el.style.setProperty("--v", `${n}%`);
  el.classList.toggle(rollo ? "zu" : "an", rollo ? n < 20 : n > 0);
  el.querySelector("small").textContent = txt;
  el.setAttribute("aria-valuetext", txt);
}

/** Wert unter dem Finger. Drehregler: in der Lücke unten gilt das nähere Ende. */
function wertBei(el, e) {
  const lo = +el.dataset.lo, hi = +el.dataset.hi, step = +el.dataset.step;
  if (el.dataset.rg === "dial") {
    const b = el.querySelector("svg").getBoundingClientRect();
    const w = (Math.atan2(e.clientY - b.top - b.height / 2, e.clientX - b.left - b.width / 2) * 180) / Math.PI;
    const d = (w - VON + 720) % 360;
    return raste(lo + (d <= WEIT ? d / WEIT : d < WEIT + (360 - WEIT) / 2 ? 1 : 0) * (hi - lo), lo, hi, step);
  }
  const b = el.querySelector(".saeule").getBoundingClientRect();
  return raste(hi - ((e.clientY - b.top) / b.height) * (hi - lo), lo, hi, step);
}

const TIPP = 6;  // bis so viele Pixel ist es ein Tippen, kein Ziehen
/** Bedienung für alle Regler unterhalb von wurzel (einmal je Element). */
function reglerAn(wurzel, fn) {
  if (wurzel._rg) { wurzel._rg.fn = fn; return; }
  const Z = wurzel._rg = { fn, el: null };
  const setze = (el, v, fertig, getippt = false) => { reglerSetzen(el, v); Z.fn(el.dataset.id, +el.dataset.v, fertig, getippt); };
  // Ziel beim Tippen: Licht aus bzw. letzte Helligkeit, Rollo ganz zu bzw. ganz auf
  const tippZiel = (el, v) => (el.dataset.rg === "rollo" ? (v >= 50 ? 0 : 100) : v ? 0 : +el.dataset.zuletzt);
  const schritt = (el, n) => setze(el, raste(+el.dataset.v + n * +el.dataset.step, +el.dataset.lo, +el.dataset.hi, +el.dataset.step), true);
  // Finger auf dem Regler: Browser und HA-App sollen weder scrollen noch „Ziehen zum Aktualisieren“ starten, sonst kommt
  // mitten im Ziehen pointercancel und der Wert springt zurück. touch-action allein genügt nicht (iOS, Pfade im SVG).
  wurzel.addEventListener("touchstart", (e) => { if (e.cancelable && e.target.closest(".fang,.saeule")) e.preventDefault(); }, { passive: false });
  wurzel.addEventListener("pointerdown", (e) => {
    const griff = e.target.closest(".fang,.saeule"), el = griff && griff.closest("[data-rg]");
    if (!el || e.button) return;
    Object.assign(Z, { el, pid: e.pointerId, y: e.clientY, alt: +el.dataset.v, zieht: el.dataset.rg === "dial" });
    try { griff.setPointerCapture(e.pointerId); } catch (err) { /* Zeiger schon weg */ }
    if (Z.zieht) setze(el, wertBei(el, e), false);
  });
  wurzel.addEventListener("pointermove", (e) => {
    if (!Z.el || e.pointerId !== Z.pid) return;
    if (!Z.zieht && Math.abs(e.clientY - Z.y) < TIPP) return;
    Z.zieht = true;
    Z.el.classList.add("zieht");
    const v = wertBei(Z.el, e);
    if (v !== +Z.el.dataset.v) setze(Z.el, v, false);
  });
  const ende = (e) => {
    if (!Z.el || e.pointerId !== Z.pid) return;
    const { el, zieht, alt } = Z;
    Z.el = null;
    el.classList.remove("zieht");
    // Abgebrochen (z. B. Systemgeste): zurück auf den Wert davor
    if (e.type === "pointercancel") { if (zieht) setze(el, alt, true); }
    else if (zieht) setze(el, +el.dataset.v, true);
    else setze(el, tippZiel(el, alt), true, true);
  };
  wurzel.addEventListener("pointerup", ende);
  wurzel.addEventListener("pointercancel", ende);
  wurzel.addEventListener("click", (e) => {
    const b = e.target.closest("[data-rgd]");
    if (b) schritt(b.closest("[data-rg]"), +b.dataset.rgd);
  });
  wurzel.addEventListener("keydown", (e) => {
    const el = e.target.closest("[data-rg]");
    if (!el || e.target !== el) return;
    const saeule = el.dataset.rg !== "dial", weit = el.dataset.rg === "saeule" ? 10 : el.dataset.rg === "rollo" ? 2 : 1;
    const n = { ArrowUp: weit, ArrowRight: weit, ArrowDown: -weit, ArrowLeft: -weit, PageUp: weit * 2, PageDown: -weit * 2 }[e.key];
    if (n) schritt(el, n);
    else if (e.key === "Home" || e.key === "End") setze(el, +el.dataset[e.key === "Home" ? "lo" : "hi"], true);
    else if (saeule && (e.key === "Enter" || e.key === " ")) setze(el, tippZiel(el, +el.dataset.v), true, true);
    else return;
    e.preventDefault();
  });
}

/** Waagerechter Schieber (input type=range) am Touchgerät: Der ganze Balken folgt dem Finger (iOS nimmt sonst nur den
 *  Knopf an), senkrechtes Wischen scrollt weiter die Seite. Löst wie der Browser input und am Ende change aus. */
function schieberTouch(s) {
  if (s._st) return;
  s._st = true;
  let T = null, still = 0;  // bis dahin stammen echte Ereignisse vom eingebauten Verhalten des Browsers, sie kämen doppelt
  const ende = () => { T = null; s._zieht = false; still = Date.now() + 400; };
  for (const t of ["input", "change"]) s.addEventListener(t, (e) => { if (e.isTrusted && Date.now() < still) e.stopImmediatePropagation(); }, true);
  const setze = (x) => {
    const b = s.getBoundingClientRect(), lo = +s.min, hi = +s.max, knopf = 16;  // Knopfbreite: Enden sind erreichbar
    const v = String(raste(lo + anteil(x, b.left + knopf / 2, b.right - knopf / 2) * (hi - lo), lo, hi, +s.step || 1));
    if (v !== s.value) { s.value = v; s.dispatchEvent(new Event("input", { bubbles: true })); }
  };
  s.addEventListener("touchstart", (e) => { const t = e.touches[0]; still = Infinity; T = e.touches.length === 1 && !s.disabled ? { x: t.clientX, y: t.clientY, zieht: false } : null; }, { passive: true });
  s.addEventListener("touchmove", (e) => {
    if (!T) return;
    const t = e.touches[0], dx = Math.abs(t.clientX - T.x), dy = Math.abs(t.clientY - T.y);
    if (!T.zieht && Math.max(dx, dy) < 3) return;  // Richtung noch unklar
    if (!T.zieht && dy > dx) { T = null; return; }
    if (e.cancelable) e.preventDefault();
    T.zieht = s._zieht = true;  // _zieht: neue Werte aus Home Assistant warten (aktualisierer.js)
    setze(t.clientX);
  }, { passive: false });
  s.addEventListener("touchend", (e) => {
    if (!T) { ende(); return; }
    if (e.cancelable) e.preventDefault();
    if (!T.zieht) setze(T.x);
    ende();
    s.dispatchEvent(new Event("change", { bubbles: true }));
  });
  s.addEventListener("touchcancel", ende);
}

/** Ausprobieren ohne Wirkung (Einstellungen → Design). */
const reglerDemo = (el) => reglerAn(el, () => {});

export { dialHTML, reglerAn, reglerDemo, reglerSetzen, ringHTML, rolloHTML, saeuleHTML, schieberTouch };
