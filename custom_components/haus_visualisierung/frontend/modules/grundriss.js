/* Haus Visualisierung – Grundriss je Etage: Seite „Grundriss“, Variante der Übersicht und Editor (Einstellungen → Haus).
 * Je Etage ein Bild (PNG, JPG, WebP, SVG) oder ein leeres Raster; die Räume sind Flächen darauf (Rechteck oder Vieleck,
 * bei SVG auch per Klick übernommen). Auf dem Plan: Temperatur als Flächenfarbe (Grenzen wie die Klimaseite), offene
 * Fenster, Licht, Bewegung, Kameras. Tipp auf den Raum → Raumseite, aufs Licht → Raumlicht an/aus, auf die Kamera → Livebild.
 * Geräte lassen sich im Editor frei auf den Plan setzen (`items`); nicht platzierte bleiben als Symbolreihe unterm Raumnamen.
 * Bilder liefert grundriss.py (nur angemeldet, daher per fetchWithAuth als Blob). Layout `grundriss`, siehe grundriss.py. */

import { DOMAIN } from "./version.js";
import { DEFAULT_LAYOUT, entName, esc, icon, isOn, NF1, num, setHidden, setText, weit } from "./grundlagen.js";
import { markDirty } from "./einstellungen.js";
import { pvPanel, pvPath } from "./kameras.js";

const IMG_URL = `/api/${DOMAIN}/grundriss`;
const UPLOAD_URL = `/api/${DOMAIN}/grundriss_upload`;
const GRID = [1000, 700];                     // Raster ohne Bild
const LOOKS = [["dim", "Gedimmt"], ["orig", "Original"], ["invert", "Invertiert"]];
const MAX_PTS = 64;

/* ------------------------------------------------------------------------ */
/*  Daten                                                                    */
/* ------------------------------------------------------------------------ */
const gpCfg = (L) => ({ ...DEFAULT_LAYOUT.grundriss, ...((L && L.grundriss) || {}) });
const gpFloorCfg = (L, fid) => (gpCfg(L).floors || {})[fid] || null;
/** Gibt es mindestens eine Etage mit markierten Räumen? (Menüpunkt, Übersicht-Variante) */
const planOn = (L) => Object.values(gpCfg(L).floors || {}).some((f) => f && f.rooms && f.rooms.length);
/** Etagen mit Plan in der Reihenfolge des Hausmodells: [{ f, c }] */
const planFloors = (m, L) => (m ? m.floors : []).map((f) => ({ f, c: gpFloorCfg(L, f.id) })).filter((x) => x.c && x.c.rooms && x.c.rooms.length);

/* Raumfarbe nach Abweichung (Tobias 07.12.: fünf Stufen). Bezug ist das Soll des Thermostats im Raum, ohne Thermostat
 * der Wohlfühlbereich 20–23 °C (Abweichung zur nächsten Grenze). ±0,5° gilt als im Ziel. */
const COMFORT = [20, 23];
const STUFEN = [[-1.5, "#63c7ff", 3], [-0.5, "#5ad1c8", 2], [0.5, "#4fd18b", 1], [1.5, "#f2c94c", 2], [Infinity, "#ff8a3d", 3]];
/** Soll des Raums (erstes Thermostat mit Zieltemperatur) oder null */
function roomTarget(h, a) {
  for (const c of a.climates || []) {
    const st = h.states[c], v = st && (st.attributes.temperature ?? st.attributes.target_temp_low);
    if (st && st.state !== "off" && Number.isFinite(v)) return v;
  }
  return null;
}
/** Abweichung, Stufenfarbe und Stärke (1–3) zur Temperatur t; soll = null → Wohlfühlbereich */
function tempDev(t, soll) {
  if (t === null) return null;
  const d = soll !== null ? t - soll : t < COMFORT[0] ? t - COMFORT[0] : t > COMFORT[1] ? t - COMFORT[1] : 0;
  const [, col, lvl] = STUFEN.find(([lim]) => d < lim || (lim === 0.5 && d <= 0.5));
  return { d: Math.round(d * 10) / 10, col, lvl };
}
const tempColor = (t, soll = null) => { const r = tempDev(t, soll); return r ? r.col : null; };

/* Bilder: einmal je Name laden (Namen ändern sich mit dem Inhalt) */
const _blobs = new Map(), _texts = new Map();
function imgURL(h, name) {
  if (!_blobs.has(name)) {
    _blobs.set(name, h.fetchWithAuth(`${IMG_URL}/${encodeURIComponent(name)}`)
      .then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.blob(); })
      .then((b) => URL.createObjectURL(b))
      .catch((err) => { _blobs.delete(name); throw err; }));
  }
  return _blobs.get(name);
}
function svgText(h, name) {
  if (!_texts.has(name)) {
    _texts.set(name, h.fetchWithAuth(`${IMG_URL}/${encodeURIComponent(name)}`)
      .then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.text(); })
      .catch((err) => { _texts.delete(name); throw err; }));
  }
  return _texts.get(name);
}

/* ------------------------------------------------------------------------ */
/*  Geometrie                                                                */
/* ------------------------------------------------------------------------ */
const ptsAttr = (pts) => pts.map(([x, y]) => `${x},${y}`).join(" ");
function inside(pts, x, y) {
  let r = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const [xi, yi] = pts[i], [xj, yj] = pts[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) r = !r;
  }
  return r;
}
function segDist(px, py, [ax, ay], [bx, by]) {
  const dx = bx - ax, dy = by - ay, l = dx * dx + dy * dy;
  const t = l ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / l)) : 0;
  const x = ax + t * dx, y = ay + t * dy;
  return { d: Math.hypot(px - x, py - y), x, y };
}
const edgeDist = (pts, x, y) => Math.min(...pts.map((p, i) => segDist(x, y, p, pts[(i + 1) % pts.length]).d));
/** Platz für die Beschriftung: Punkt im Inneren mit dem größten Abstand zum Rand (Raster 14 × 14 über dem Rahmen). */
function labelPoint(pts) {
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  let best = [(x0 + x1) / 2, (y0 + y1) / 2], bd = -1;
  const N = 14;
  for (let i = 0; i <= N; i++) for (let j = 0; j <= N; j++) {
    const x = x0 + ((x1 - x0) * i) / N, y = y0 + ((y1 - y0) * j) / N;
    if (!inside(pts, x, y)) continue;
    const d = edgeDist(pts, x, y);
    if (d > bd) { bd = d; best = [x, y]; }
  }
  return best;
}
/** Linienzug vereinfachen (Ramer–Douglas–Peucker) */
function simplify(pts, tol) {
  if (pts.length < 4) return pts;
  const keep = new Uint8Array(pts.length);
  keep[0] = keep[pts.length - 1] = 1;
  const stack = [[0, pts.length - 1]];
  while (stack.length) {
    const [a, b] = stack.pop();
    let md = 0, mi = -1;
    for (let i = a + 1; i < b; i++) { const d = segDist(pts[i][0], pts[i][1], pts[a], pts[b]).d; if (d > md) { md = d; mi = i; } }
    if (md > tol && mi > 0) { keep[mi] = 1; stack.push([a, mi], [mi, b]); }
  }
  return pts.filter((_, i) => keep[i]);
}
const r1 = (v) => Math.round(v * 10) / 10;

/* ------------------------------------------------------------------------ */
/*  Geräte (frei platzierbar)                                                */
/* ------------------------------------------------------------------------ */
/** Platzierbare Geräte eines Raums: Lichter, Fenster/Türen, Bewegung, Kameras */
function devList(a) {
  const out = [], seen = new Set();
  const add = (list, kind) => (list || []).forEach((e) => { if (!seen.has(e)) { seen.add(e); out.push({ e, kind }); } });
  add(a.lights, "light"); add(a.contacts, "contact"); add(a.presence, "motion"); add(a.groups.camera, "camera");
  return out;
}
const isDoor = (st) => !!st && /door|garage/.test(st.attributes.device_class || "");
function devIcon(h, e, kind, on) {
  if (kind === "light") return on ? "mdi:lightbulb-on" : "mdi:lightbulb-outline";
  if (kind === "contact") return isDoor(h.states[e]) ? (on ? "mdi:door-open" : "mdi:door-closed") : (on ? "mdi:window-open-variant" : "mdi:window-closed-variant");
  if (kind === "motion") return on ? "mdi:motion-sensor" : "mdi:motion-sensor-off";
  return "mdi:cctv";
}
/** Kamera öffnen: Livebild in Protect, sonst Detaildialog */
const camAct = (p, ce) => (pvPanel(p._hass) ? `data-act="link" data-path="${esc(pvPath("live", ce))}"` : `data-act="more" data-eid="${esc(ce)}"`);
/** Platzierte Geräte der Etage, deren Raum auf dem Plan liegt: Map Entität → {x, y, kind, area} */
function placedDevs(m, c) {
  const kinds = new Map();
  for (const r of c.rooms) { const a = m.areas.get(r.area); if (a) devList(a).forEach((d) => kinds.set(d.e, { kind: d.kind, area: a })); }
  const out = new Map();
  for (const it of c.items || []) { const k = kinds.get(it.e); if (k) out.set(it.e, { x: it.x, y: it.y, ...k }); }
  return out;
}

/* ------------------------------------------------------------------------ */
/*  Ansicht                                                                  */
/* ------------------------------------------------------------------------ */
function floorSel(p, list) {
  let id = p._gpFloor;
  if (!id) try { id = localStorage.getItem("hv-gp-floor"); } catch (err) { /* egal */ }
  return list.some((x) => x.f.id === id) ? id : list[0].f.id;
}

/** Ein Plan (eine Etage): SVG mit Bild und Flächen, darüber die Beschriftungen als HTML. */
function planHTML(p, f, c) {
  const W = c.w || GRID[0], H = c.h || GRID[1], m = p._model;
  const rooms = c.rooms.filter((r) => m.areas.has(r.area)), placed = placedDevs(m, c), free = (list) => (list || []).filter((e) => !placed.has(e));
  const polys = rooms.map((r) => `<polygon class="gpr" data-area="${esc(r.area)}" data-act="go" data-to="raum/${esc(r.area)}" points="${ptsAttr(r.pts)}"/>`).join("");
  const lbls = rooms.map((r) => {
    const a = m.areas.get(r.area), [x, y] = labelPoint(r.pts), cams = free(a.groups.camera), lights = free(a.lights);
    // Paketkamera und unsichere Streams nur, wenn es keine andere gibt
    const ce = cams.find((e) => !/package|paket|insecure/i.test(e)) || cams[0];
    const cam = ce ? camAct(p, ce) : "";
    // Symbolreihe nur für Geräte, die nicht frei auf dem Plan sitzen
    return `<div class="gpl" data-area="${esc(a.id)}" data-act="go" data-to="raum/${esc(a.id)}" data-c="${esc(free(a.contacts).join())}" data-m="${esc(free(a.presence).join())}" style="left:${r1((x / W) * 100)}%;top:${r1((y / H) * 100)}%">
      <span class="gpn">${esc(a.name)}</span><span class="gpt"></span><span class="gpdv"></span>
      <span class="gpi">${a.climates.length ? `<span class="gpb gpheat" hidden title="Heizt">${icon("mdi:fire")}</span>` : ""}${lights.length ? `<button class="gpb gpli" data-act="gp-light" data-area="${esc(a.id)}" data-eids="${esc(lights.join())}" title="Licht im Raum an/aus" aria-label="Licht ${esc(a.name)}">${icon("mdi:lightbulb-outline")}</button>` : ""}<span class="gpb gpwin" hidden title="Fenster offen">${icon("mdi:window-open-variant")}<b></b></span><span class="gpb gpmot" hidden title="Bewegung">${icon("mdi:motion-sensor")}</span>${cam ? `<button class="gpb gpcam" ${cam} title="Kamera: Livebild" aria-label="Kamera ${esc(a.name)}">${icon("mdi:cctv")}</button>` : ""}</span></div>`;
  }).join("");
  const devs = [...placed].map(([e, d]) => {
    const pos = `style="left:${r1((d.x / W) * 100)}%;top:${r1((d.y / H) * 100)}%"`, nm = esc(entName(p._hass, e, d.area));
    const act = d.kind === "light" ? `data-act="gp-dev"` : d.kind === "camera" ? camAct(p, e) : `data-act="more"`;
    return `<button class="gpb gpd k-${d.kind}" data-eid="${esc(e)}" data-kind="${d.kind}" ${act} ${pos} title="${nm}" aria-label="${nm}">${icon(devIcon(p._hass, e, d.kind, false))}</button>`;
  }).join("");
  const grid = c.img ? "" : `<rect class="gpgrid" width="${W}" height="${H}"/>`;
  return `<div class="gpwrap"><div class="gpbox" data-u="gplan" data-floor="${esc(f.id)}" style="aspect-ratio:${W}/${H};--gpar:${W / H}">
      <svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">${grid}${c.img ? `<image class="gpimg look-${c.look || "dim"}" width="${W}" height="${H}" preserveAspectRatio="none"/>` : ""}<g>${polys}</g></svg>
      <div class="gpls">${lbls}${devs}</div></div></div>`;
}

/** Seite „Grundriss“ bzw. Variante der Übersicht (ov = true: ohne eigene Überschrift). */
function planPageHTML(p, ov = false) {
  const list = planFloors(p._model, p._layout);
  if (!list.length) {
    return `${ov ? "" : '<div class="ptitle"><h1>Grundriss</h1></div>'}<div class="glass empty">${icon("mdi:floor-plan")}Noch kein Grundriss angelegt.<br>
      <small>Einstellungen → Haus → Grundriss: Bild je Etage hochladen und die Räume markieren.</small></div>${GP_CSS_TAG}`;
  }
  const sel = floorSel(p, list), i = list.findIndex((x) => x.f.id === sel);
  // Breiter Bildschirm: die gewählte und die nächste Etage nebeneinander
  const two = list.length > 1 && !p._isNarrow && weit();
  const shown = two ? [list[i], list[(i + 1) % list.length]] : [list[i]];
  const on = new Set(shown.map((x) => x.f.id));
  const tabs = list.length > 1 ? `<div class="ftabs gptabs">${list.map((x) => `<button class="ftab${on.has(x.f.id) ? " active" : ""}" data-act="gp-floor" data-floor="${esc(x.f.id)}">${esc(x.f.name)}</button>`).join("")}</div>` : "";
  const plans = shown.map((x) => `<div class="gpcol">${two ? `<div class="gpfl">${esc(x.f.name)}</div>` : ""}${planHTML(p, x.f, x.c)}</div>`).join("");
  return `${ov ? tabs : `<div class="ptitle"><h1>Grundriss</h1>${tabs}</div>`}<div class="gpage${two ? " two" : ""}${ov ? " ov" : ""}" data-swipe="gp">${plans}</div>${GP_CSS_TAG}`;
}

/** Etagen-Wechsel (Reiter, Wischen) und Licht im Raum */
function gpAction(p, act, t) {
  if (act === "gp-floor") {
    p._gpFloor = t.dataset.floor;
    try { localStorage.setItem("hv-gp-floor", p._gpFloor); } catch (err) { /* egal */ }
    p._dirty = true; p._flush();
    return;
  }
  if (act === "gp-dev") {
    const e = t.dataset.eid, on = isOn(p._hass.states[e]);
    p._call("light", on ? "turn_off" : "turn_on", { entity_id: e });
    t.classList.remove("tap"); void t.offsetWidth; t.classList.add("tap");
    p._toast(`${entName(p._hass, e)}: ${on ? "aus" : "an"}`);
    return;
  }
  if (act === "gp-light") {
    const a = p._model.areas.get(t.dataset.area);
    // nur die Lichter der Symbolreihe; frei platzierte haben ihr eigenes Symbol
    const ids = t.dataset.eids ? t.dataset.eids.split(",") : a ? a.lights : [];
    if (!a || !ids.length) return;
    const anyOn = ids.some((e) => isOn(p._hass.states[e]));
    p._call("light", anyOn ? "turn_off" : "turn_on", { entity_id: ids });
    t.classList.remove("tap"); void t.offsetWidth; t.classList.add("tap");
    p._toast(`${a.name}: Licht ${anyOn ? "aus" : "an"}`);
  }
}

function gpSwipe(p, el) {
  const page = el.closest("[data-swipe=gp]");
  if (!page || page._sw) return;
  page._sw = true;
  let x0 = null, y0 = 0;
  page.addEventListener("pointerdown", (e) => { if (e.pointerType !== "mouse") { x0 = e.clientX; y0 = e.clientY; } });
  page.addEventListener("pointerup", (e) => {
    if (x0 === null) return;
    const dx = e.clientX - x0, dy = e.clientY - y0;
    x0 = null;
    if (Math.abs(dx) < 60 || Math.abs(dy) > Math.abs(dx) * 0.6) return;
    const list = planFloors(p._model, p._layout);
    if (list.length < 2) return;
    const i = list.findIndex((x) => x.f.id === floorSel(p, list));
    const n = list[(i + (dx < 0 ? 1 : list.length - 1)) % list.length];
    p._suppress = true; setTimeout(() => { p._suppress = false; }, 400);
    gpAction(p, "gp-floor", { dataset: { floor: n.f.id } });
  });
}

const gpWatch = (el, c) => {
  const cfg = gpFloorCfg(c._layout, el.dataset.floor);
  return cfg ? [...new Set(cfg.rooms.flatMap((r) => (c._model.areas.get(r.area) || { watch: [] }).watch))] : [];
};

function updatePlan(el, c) {
  const h = c._hass, m = c._model, cfg = gpCfg(c._layout), fc = cfg.floors[el.dataset.floor];
  if (!fc) return;
  if (!el._img && fc.img) {
    el._img = true;
    const im = el.querySelector(".gpimg");
    imgURL(h, fc.img).then((u) => { if (im) im.setAttribute("href", u); }).catch(() => el.classList.add("gperr"));
  }
  gpSwipe(c, el);
  for (const lb of el.querySelectorAll(".gpl")) {
    const a = m.areas.get(lb.dataset.area);
    if (!a) continue;
    const t = num(h.states[a.tempId]), lit = a.lights.filter((e) => isOn(h.states[e])).length;
    const open = a.contacts.filter((e) => isOn(h.states[e])).length;
    const ids = (k) => (lb.dataset[k] ? lb.dataset[k].split(",") : []);
    // Symbolreihe: nur nicht platzierte Geräte
    const rowOpen = ids("c").filter((e) => isOn(h.states[e])).length, rowPres = ids("m").some((e) => isOn(h.states[e]));
    setText(lb, ".gpt", t !== null ? `${NF1.format(t)}°` : "");
    const soll = roomTarget(h, a), dev = tempDev(t, soll), big = dev && Math.abs(dev.d) > 0.5;
    setText(lb, ".gpdv", big ? `${dev.d > 0 ? "+" : "−"}${NF1.format(Math.abs(dev.d))}°` : "");
    const dv = lb.querySelector(".gpdv");
    if (dv) dv.title = big ? (soll !== null ? `Abweichung vom Soll ${NF1.format(soll)}°` : `außerhalb des Wohlfühlbereichs ${COMFORT[0]}–${COMFORT[1]}°`) : "";
    setHidden(lb.querySelector(".gpheat"), !a.climates.some((c) => h.states[c] && h.states[c].attributes.hvac_action === "heating"));
    const li = lb.querySelector(".gpli");
    if (li) {
      const on = li.dataset.eids.split(",").filter((e) => isOn(h.states[e]));
      li.classList.toggle("on", on.length > 0); setIcon(li, on.length ? "mdi:lightbulb-on" : "mdi:lightbulb-outline");
      li.title = on.length ? `${on.map((e) => entName(h, e, a)).join(", ")} an – tippen zum Ausschalten` : "Licht einschalten";
    }
    const w = lb.querySelector(".gpwin");
    setHidden(w, !rowOpen);
    if (w) setText(w, "b", rowOpen > 1 ? String(rowOpen) : "");
    setHidden(lb.querySelector(".gpmot"), !rowPres);
    const poly = el.querySelector(`.gpr[data-area="${CSS.escape(a.id)}"]`);
    if (poly) {
      const col = cfg.temp_color !== false && dev ? dev.col : null;
      if (poly._c !== col) { poly._c = col; if (col) poly.style.setProperty("--gpc", col); else poly.style.removeProperty("--gpc"); }
      poly.dataset.lvl = col ? dev.lvl : "";
      poly.classList.toggle("tc", !!col);
      poly.classList.toggle("lit", lit > 0);
      poly.classList.toggle("open", open > 0);
    }
  }
  for (const d of el.querySelectorAll(".gpd")) {
    const e = d.dataset.eid, k = d.dataset.kind, st = h.states[e], on = isOn(st);
    if (k === "camera") continue;
    d.classList.toggle("on", on);
    d.classList.toggle("off", !st || st.state === "unavailable");
    setIcon(d, devIcon(h, e, k, on));
    const nm = entName(h, e);
    d.title = k === "light" ? `${nm}: ${on ? "an" : "aus"}` : k === "contact" ? `${nm}: ${on ? "offen" : "zu"}` : `${nm}: ${on ? "Bewegung" : "ruhig"}`;
  }
}
function setIcon(b, want) {
  const ic = b.querySelector("ha-icon");
  if (ic && ic.getAttribute("icon") !== want) ic.setAttribute("icon", want);
}

const GP_CSS = `
.gpage{display:flex;gap:18px;align-items:flex-start;justify-content:center;touch-action:pan-y}
.gpage .gpcol{flex:1 1 0;min-width:0}.gpfl{font-size:13px;color:var(--hv-dim);margin:0 0 6px 4px}
.gptabs{margin:0}
.gpwrap{display:flex;justify-content:center}
.gpbox{position:relative;width:min(100%,calc((100vh - 190px) * var(--gpar)));container-type:inline-size;border-radius:var(--hv-r);overflow:hidden;background:var(--hv-surface);border:1px solid var(--hv-line)}
.gpage.ov .gpbox{width:min(100%,calc((100vh - 260px) * var(--gpar)))}
.narrow .gpbox{width:100%}
.gpbox svg{position:absolute;inset:0;width:100%;height:100%;display:block}
.gpgrid{fill:none}
.gpbox:has(.gpgrid){background-image:linear-gradient(rgba(127,127,127,.08) 1px,transparent 1px),linear-gradient(90deg,rgba(127,127,127,.08) 1px,transparent 1px);background-size:5% calc(5% * var(--gpar))}
.gpimg.look-dim{opacity:.55}.gpimg.look-invert{filter:invert(1) hue-rotate(180deg);opacity:.8}
.gpr{fill:rgba(255,255,255,.04);stroke:rgba(255,255,255,.35);stroke-width:2;vector-effect:non-scaling-stroke;cursor:pointer;transition:fill .3s}
.gpr.tc{fill:color-mix(in srgb,var(--gpc) 22%,transparent);stroke:color-mix(in srgb,var(--gpc) 70%,transparent)}
.gpr.tc[data-lvl="2"]{fill:color-mix(in srgb,var(--gpc) 32%,transparent)}
.gpr.tc[data-lvl="3"]{fill:color-mix(in srgb,var(--gpc) 44%,transparent)}
.gpr.lit{stroke:#ffc457;filter:drop-shadow(0 0 6px rgba(255,196,87,.5))}
.gpr.open{stroke:var(--hv-alert);stroke-dasharray:6 4}
.gpr:hover{fill:color-mix(in srgb,var(--gpc,#ffffff) 42%,transparent)}
.gpls{position:absolute;inset:0;pointer-events:none}
.gpl{position:absolute;transform:translate(-50%,-50%);display:flex;flex-direction:column;align-items:center;gap:1px;text-align:center;pointer-events:auto;cursor:pointer;
  font-size:clamp(9px,1.5cqw,14px);line-height:1.15;text-shadow:0 1px 3px rgba(0,0,0,.7);max-width:24cqw}
.gpn{color:var(--hv-dim);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%}
.gpt{font-size:1.45em;font-weight:500;color:var(--hv-text)}.gpt:empty{display:none}
.gpdv{font-size:.9em;font-weight:600;color:var(--hv-text);opacity:.85}.gpdv:empty{display:none}
.gpheat{color:#ff8a3d;cursor:default}
.gpi{display:flex;gap:2px;justify-content:center}.gpi:empty{display:none}
.gpb{display:inline-flex;align-items:center;gap:1px;border:0;background:rgba(0,0,0,.35);color:var(--hv-dim);border-radius:999px;padding:2px 4px;font:inherit;cursor:pointer}
.gpb ha-icon{--mdc-icon-size:max(14px,1.7cqw)}.gpb b{font-size:.85em;font-weight:600}
.gpb[hidden]{display:none}
.gpli.on{color:#ffc457;box-shadow:0 0 10px rgba(255,196,87,.55)}
.gpwin{color:var(--hv-alert)}
.gpmot{color:var(--hv-cool);animation:gppuls 1.6s ease-in-out infinite}
.gpcam{color:var(--hv-text)}
.gpd{position:absolute;transform:translate(-50%,-50%);pointer-events:auto;padding:3px;background:rgba(0,0,0,.45)}
.gpd.off{opacity:.45}
.gpd.k-light.on{color:#ffc457;box-shadow:0 0 10px rgba(255,196,87,.55)}
.gpd.k-contact.on{color:var(--hv-alert);background:color-mix(in srgb,var(--hv-alert) 22%,rgba(0,0,0,.45))}
.gpd.k-motion.on{color:var(--hv-cool);animation:gppuls 1.6s ease-in-out infinite}
.gpd.k-camera{color:var(--hv-text)}
.gpb.tap{animation:gptap .5s ease-out}
@keyframes gppuls{0%,100%{opacity:1}50%{opacity:.35}}
@keyframes gptap{0%{transform:scale(1)}40%{transform:scale(1.35)}100%{transform:scale(1)}}
.gperr::after{content:"Bild nicht gefunden";position:absolute;left:12px;bottom:10px;font-size:12px;color:var(--hv-dim)}
@media (prefers-reduced-motion:reduce){.gpmot,.gpd,.gpb.tap{animation:none}}
`;
const GP_CSS_TAG = `<style>${GP_CSS}</style>`;

/* ------------------------------------------------------------------------ */
/*  Editor (Einstellungen → Haus → Grundriss)                                */
/* ------------------------------------------------------------------------ */
/** SVG für den Editor entschärfen: keine Skripte, keine Ereignis-Attribute, keine fremden Verweise. */
function cleanSvg(text) {
  const doc = new DOMParser().parseFromString(text, "image/svg+xml");
  const svg = doc.documentElement;
  if (!svg || svg.nodeName.toLowerCase() !== "svg" || doc.querySelector("parsererror")) return null;
  svg.querySelectorAll("script,foreignObject,iframe,object,embed,animate,animateMotion,animateTransform,set,audio,video").forEach((n) => n.remove());
  for (const n of [svg, ...svg.querySelectorAll("*")]) {
    for (const a of [...n.attributes]) {
      const k = a.name.toLowerCase(), v = a.value.trim().toLowerCase();
      if (k.startsWith("on") || ((k === "href" || k === "xlink:href") && !v.startsWith("#") && !v.startsWith("data:image/"))) n.removeAttribute(a.name);
    }
  }
  return svg;
}

const edState = (p) => (p._gpEd = p._gpEd || { floor: null, tool: "rect", area: null, dev: null, draft: [], snap: true, msg: "" });

function edFloors(p) {
  return p._model ? p._model.floors : [];
}

/** Abschnitt „Grundriss“ in Einstellungen → Haus */
function planSettingsHTML(p, D) {
  const G = D.grundriss || (D.grundriss = structuredClone(DEFAULT_LAYOUT.grundriss));
  return `<div class="set glass"><h2>${icon("mdi:floor-plan")}Grundriss</h2>
    <p class="hint">Je Etage ein Bild des Grundrisses hochladen (PNG, JPG, WebP oder SVG, höchstens 8 MB) oder ohne Bild auf dem Raster zeichnen, dann die Räume als Flächen markieren: Raum links wählen, Rechteck aufziehen oder beim Vieleck die Ecken nacheinander antippen (erste Ecke oder „Fertig“ schließt). Bei einem SVG übernimmt „Aus SVG“ eine Fläche per Klick. Ecken eines markierten Raums lassen sich verschieben. Der Plan erscheint als Seite „Grundriss“ und lässt sich unter Darstellung als Übersicht wählen.</p>
    <div class="srow"><span class="lbl">Temperatur als Farbe<small>Raumflächen nach Abweichung vom Soll des Thermostats (ohne Thermostat: 20–23°): grün im Ziel (±0,5°), türkis/blau zu kühl, gelb/orange zu warm</small></span><label class="tgl"><input type="checkbox" data-set="grundriss.temp_color" data-bool="1" ${G.temp_color !== false ? "checked" : ""}><span></span></label></div>
    <div class="gped" data-u="gpedit"></div>
    ${GP_CSS_TAG}<style>${ED_CSS}</style></div>`;
}

function edDirty(p) {
  p._dirtySettings = true;
  const msg = p.shadowRoot.querySelector(".savebar .msg");
  if (msg) msg.textContent = "Ungespeicherte Änderungen";
  const bar = p.shadowRoot.querySelector(".savebar");
  if (bar) bar.classList.add("dirty");
  const rs = p.shadowRoot.querySelector('.savebar [data-act="s-reset"]');
  if (rs) rs.disabled = false;
  markDirty(p, (k) => p._tabDirty(k));
}

/** Etage im Entwurf (angelegt bei Bedarf) */
function edFloor(p, fid, create) {
  const G = p._draft.grundriss || (p._draft.grundriss = structuredClone(DEFAULT_LAYOUT.grundriss));
  G.floors = G.floors || {};
  if (!G.floors[fid] && create) G.floors[fid] = { img: "", w: GRID[0], h: GRID[1], look: "dim", rooms: [], items: [] };
  return G.floors[fid] || null;
}
/** Leere Etagen (kein Bild, keine Räume) entfernt das Backend; im Entwurf gleich mit, damit „ungespeichert“ stimmt */
function edPrune(p, fid) {
  const G = p._draft.grundriss, f = G && G.floors && G.floors[fid];
  if (f && !f.img && !f.rooms.length) delete G.floors[fid];
}
/** Gerät auf den Plan setzen (bzw. verschieben) oder mit pt = null zurück in die Symbolreihe */
function setItem(p, fid, e, pt) {
  const c = edFloor(p, fid, true);
  c.items = (c.items || []).filter((it) => it.e !== e);
  if (pt) c.items.push({ e, x: pt[0], y: pt[1] });
  edDirty(p);
}

function edInner(p) {
  const S = edState(p), floors = edFloors(p);
  if (!floors.length) return '<p class="hint">Keine Etagen oder Bereiche vorhanden.</p>';
  if (!floors.some((f) => f.id === S.floor)) S.floor = floors[0].id;
  const f = floors.find((x) => x.id === S.floor), c = edFloor(p, f.id, false) || { img: "", w: GRID[0], h: GRID[1], look: "dim", rooms: [], items: [] };
  const W = c.w, H = c.h, done = new Map(c.rooms.map((r) => [r.area, r]));
  if (!S.area || !f.areas.some((a) => a.id === S.area)) S.area = (f.areas.find((a) => !done.has(a.id)) || f.areas[0] || {}).id || null;
  const svg = !!(c.img && c.img.endsWith(".svg"));
  if (S.tool === "pick" && !svg) S.tool = "rect";
  const devMode = S.tool === "dev", h = p._hass, curArea = S.area ? p._model.areas.get(S.area) : null;
  const items = new Map((c.items || []).map((it) => [it.e, it]));
  const devs = curArea ? devList(curArea) : [];
  if (S.dev && !devs.some((d) => d.e === S.dev)) S.dev = null;
  if (devMode && !S.dev && devs.length) S.dev = (devs.find((d) => !items.has(d.e)) || devs[0]).e;
  const tool = (k, ic, t) => `<button class="pbtn sm${S.tool === k ? " primary" : ""}" data-gpe="tool" data-v="${k}" aria-pressed="${S.tool === k}">${icon(ic)}${t}</button>`;
  const rooms = f.areas.map((a) => `<button class="gper${a.id === S.area ? " on" : ""}${done.has(a.id) ? " ok" : ""}" data-gpe="area" data-v="${esc(a.id)}">${icon(done.has(a.id) ? "mdi:check-circle" : "mdi:circle-outline")}<span>${esc(a.name)}</span></button>`).join("");
  const polys = c.rooms.map((r) => {
    const a = p._model.areas.get(r.area), [x, y] = labelPoint(r.pts);
    return `<polygon class="gpe-r${r.area === S.area ? " sel" : ""}" data-area="${esc(r.area)}" points="${ptsAttr(r.pts)}"/><text class="gpe-t" x="${x}" y="${y}" font-size="${Math.max(W, H) / 55}">${esc(a ? a.name : r.area)}</text>`;
  }).join("");
  const sel = done.get(S.area);
  const handles = sel && S.tool !== "pick" && !devMode ? sel.pts.map(([x, y], i) => `<circle class="gpe-h" data-i="${i}" cx="${x}" cy="${y}" r="${Math.max(W, H) / 110}"/>`).join("") : "";
  const draft = S.draft.length ? `<polyline class="gpe-d" points="${ptsAttr(S.draft)}"/>${S.draft.map(([x, y], i) => `<circle class="gpe-dp${i === 0 ? " first" : ""}" cx="${x}" cy="${y}" r="${Math.max(W, H) / (i === 0 ? 90 : 140)}"/>`).join("")}` : "";
  const curName = S.area ? (p._model.areas.get(S.area) || { name: S.area }).name : "";
  // Geräte-Modus: Liste der Geräte des Raums; platzierte Geräte aller Räume als Symbole auf dem Plan
  const kindOf = new Map();
  for (const a of f.areas) devList(p._model.areas.get(a.id) || a).forEach((d) => kindOf.set(d.e, { kind: d.kind, area: a }));
  const chips = devMode ? `<div class="gpe-devs">${devs.length ? devs.map((d) => `<button class="gpe-dc${d.e === S.dev ? " on" : ""}${items.has(d.e) ? " ok" : ""}" data-gpe="dev" data-v="${esc(d.e)}" title="${esc(d.e)}">${icon(devIcon(h, d.e, d.kind, false))}<span>${esc(entName(h, d.e, curArea))}</span>${items.has(d.e) ? icon("mdi:map-marker-check") : ""}</button>`).join("") : "<small>Keine Lichter, Fenster, Bewegungsmelder oder Kameras in diesem Raum.</small>"}</div>` : "";
  const placedIcons = [...items.values()].filter((it) => kindOf.has(it.e)).map((it) => {
    const k = kindOf.get(it.e);
    return `<span class="gpe-dv${devMode ? " act" : ""}${it.e === S.dev ? " sel" : ""}" data-eid="${esc(it.e)}" data-area="${esc(k.area.id)}" style="left:${r1((it.x / W) * 100)}%;top:${r1((it.y / H) * 100)}%" title="${esc(entName(h, it.e))}">${icon(devIcon(h, it.e, k.kind, false))}</span>`;
  }).join("");
  const devName = S.dev ? entName(h, S.dev, curArea) : "";
  const devMsg = !curName ? "" : !devs.length ? `Keine platzierbaren Geräte: ${curName}` : items.has(S.dev) ? `Symbol ziehen oder neue Stelle antippen: ${devName}` : `Stelle im Plan antippen: ${devName}`;
  return `<div class="srow gpe-top">
      <span class="lbl">Etage</span><select class="inp" data-gpe="floor">${floors.map((x) => `<option value="${esc(x.id)}" ${x.id === f.id ? "selected" : ""}>${esc(x.name)}</option>`).join("")}</select>
      <label class="pbtn sm gpe-up">${icon("mdi:upload")}${c.img ? "Bild ersetzen" : "Bild hochladen"}<input type="file" accept="image/png,image/jpeg,image/webp,image/svg+xml,.svg" data-gpe="file" hidden></label>
      ${c.img ? `<select class="inp" data-gpe="look" title="Darstellung des Bildes">${LOOKS.map(([k, t]) => `<option value="${k}" ${(c.look || "dim") === k ? "selected" : ""}>${t}</option>`).join("")}</select>
        <button class="pbtn sm danger" data-gpe="noimg">${icon("mdi:image-remove")}Bild entfernen</button>` : '<small class="st">ohne Bild: Raster</small>'}
    </div>
    <div class="gpe-grid">
      <div class="gpe-rooms"><small>Räume der Etage</small>${rooms || "<small>Keine Räume.</small>"}</div>
      <div class="gpe-main">
        <div class="gpe-tools">${tool("rect", "mdi:vector-rectangle", "Rechteck")}${tool("poly", "mdi:vector-polygon", "Vieleck")}${svg ? tool("pick", "mdi:cursor-default-click", "Aus SVG") : ""}${tool("dev", "mdi:map-marker-plus-outline", "Geräte")}
          <label class="gpe-snap"><input type="checkbox" data-gpe="snap" ${S.snap ? "checked" : ""}>Einrasten</label>
          <span class="sp"></span>
          ${S.draft.length ? `<button class="pbtn sm primary" data-gpe="finish"${S.draft.length < 3 ? " disabled" : ""}>${icon("mdi:check")}Fertig</button><button class="pbtn sm" data-gpe="cancel">${icon("mdi:close")}Abbrechen</button>` : ""}
          ${devMode ? (S.dev && items.has(S.dev) ? `<button class="pbtn sm" data-gpe="unplace">${icon("mdi:map-marker-remove-outline")}Vom Plan nehmen</button>` : "")
            : sel ? `<button class="pbtn sm danger" data-gpe="del">${icon("mdi:delete-outline")}Fläche löschen</button>` : ""}</div>
        ${chips}
        <div class="gpe-msg">${esc(S.msg || (devMode ? devMsg : curName ? `${sel ? "Ecken ziehen zum Anpassen oder neu zeichnen" : S.tool === "pick" ? "Fläche im SVG anklicken" : S.tool === "poly" ? "Ecken nacheinander antippen" : "Rechteck aufziehen"}: ${curName}` : ""))}</div>
        <div class="gpe-cv${S.tool === "pick" ? " pick" : ""}${devMode ? " dev" : ""}" style="aspect-ratio:${W}/${H}">
          <svg class="gpe-svg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">
            ${c.img ? (svg ? `<g class="gpe-src look-${c.look || "dim"}"></g>` : `<image class="gpimg look-${c.look || "dim"}" width="${W}" height="${H}" preserveAspectRatio="none"/>`) : `<rect width="${W}" height="${H}" class="gpe-bg"/>`}
            ${c.img ? "" : gridLines(W, H)}
            <g class="gpe-rs">${polys}</g><g class="gpe-hs">${handles}</g><g class="gpe-ds">${draft}</g><rect class="gpe-box" style="display:none"/><g class="gpe-hover"></g>
          </svg>
          <div class="gpe-dvs">${placedIcons}</div>
        </div>
      </div>
    </div>`;
}

function gridLines(W, H) {
  const s = snapStep(W, H) * 5;
  let d = "";
  for (let x = s; x < W; x += s) d += `M${x} 0V${H}`;
  for (let y = s; y < H; y += s) d += `M0 ${y}H${W}`;
  return `<path class="gpe-gl" d="${d}"/>`;
}
const snapStep = (W, H) => { const r = Math.max(W, H) / 100; const e = 10 ** Math.floor(Math.log10(r)); return [1, 2, 5, 10].map((k) => k * e).find((k) => k >= r) || r; };

/** Punkt einrasten: an Ecken anderer Räume, dann an ihre Kanten, sonst ans Raster */
function snapPt(p, c, x, y, skip) {
  const S = edState(p), W = c.w, H = c.h;
  x = Math.max(0, Math.min(W, x)); y = Math.max(0, Math.min(H, y));
  if (!S.snap) return [r1(x), r1(y)];
  const tol = Math.max(W, H) / 70;
  let best = null, bd = tol;
  for (const r of c.rooms) {
    if (r.area === skip) continue;
    for (const q of r.pts) { const d = Math.hypot(q[0] - x, q[1] - y); if (d < bd) { bd = d; best = q; } }
  }
  if (best) return [best[0], best[1]];
  bd = tol * 0.7;
  for (const r of c.rooms) {
    if (r.area === skip) continue;
    r.pts.forEach((q, i) => { const s = segDist(x, y, q, r.pts[(i + 1) % r.pts.length]); if (s.d < bd) { bd = s.d; best = [r1(s.x), r1(s.y)]; } });
  }
  if (best) return best;
  const g = snapStep(W, H);
  return [r1(Math.round(x / g) * g), r1(Math.round(y / g) * g)];
}

function setRoom(p, fid, area, pts) {
  const c = edFloor(p, fid, true);
  const r = c.rooms.find((x) => x.area === area);
  if (r) r.pts = pts; else c.rooms.push({ area, pts });
  const S = edState(p), f = edFloors(p).find((x) => x.id === fid);
  S.draft = []; S.msg = "";
  // weiter zum nächsten noch nicht markierten Raum
  if (!r && f) { const next = f.areas.find((a) => !c.rooms.some((x) => x.area === a.id)); if (next) S.area = next.id; }
  edDirty(p);
}

/** Fläche aus einem SVG-Element: Punkte im Koordinatensystem des Editors */
function shapePts(el, root, c) {
  const toEd = root.getScreenCTM().inverse().multiply(el.getScreenCTM());
  const tr = (x, y) => { const q = new DOMPoint(x, y).matrixTransform(toEd); return [q.x, q.y]; };
  const tag = el.tagName.toLowerCase();
  let pts = [];
  if (tag === "rect") {
    const x = el.x.baseVal.value, y = el.y.baseVal.value, w = el.width.baseVal.value, h = el.height.baseVal.value;
    pts = [tr(x, y), tr(x + w, y), tr(x + w, y + h), tr(x, y + h)];
  } else if ((tag === "polygon" || tag === "polyline") && el.points) {
    pts = [...el.points].map((q) => tr(q.x, q.y));
  } else if (typeof el.getTotalLength === "function") {
    const L = el.getTotalLength(), n = Math.min(400, Math.max(24, Math.round(L / 2)));
    for (let i = 0; i < n; i++) { const q = el.getPointAtLength((L * i) / n); pts.push(tr(q.x, q.y)); }
    pts = simplify(pts, Math.max(c.w, c.h) / 400);
  } else if (typeof el.getBBox === "function") {
    const b = el.getBBox();
    pts = [tr(b.x, b.y), tr(b.x + b.width, b.y), tr(b.x + b.width, b.y + b.height), tr(b.x, b.y + b.height)];
  }
  if (pts.length > MAX_PTS) pts = simplify(pts, Math.max(c.w, c.h) / 150).slice(0, MAX_PTS);
  return pts.map(([x, y]) => [r1(Math.max(0, Math.min(c.w, x))), r1(Math.max(0, Math.min(c.h, y)))]);
}
const GEOM = new Set(["rect", "polygon", "polyline", "path", "circle", "ellipse"]);
/** Kleinste Fläche des SVG unter dem Zeiger (Räume liegen innerhalb der Außenwand) */
function pickShape(p, root, e) {
  const src = root.querySelector(".gpe-src");
  if (!src) return null;
  const stack = (p.shadowRoot.elementsFromPoint ? p.shadowRoot.elementsFromPoint(e.clientX, e.clientY) : [e.target]).filter((n) => src.contains(n) && GEOM.has(n.tagName.toLowerCase()));
  let best = null, ba = Infinity;
  for (const n of stack) {
    const b = n.getBoundingClientRect(), a = b.width * b.height;
    if (a > 4 && a < ba) { ba = a; best = n; }
  }
  return best;
}

function edRender(p, el) {
  el.innerHTML = edInner(p);
  const S = edState(p), c = edFloor(p, S.floor, false);
  if (!c || !c.img) return;
  const h = p._hass;
  if (c.img.endsWith(".svg")) {
    svgText(h, c.img).then((txt) => {
      const g = el.querySelector(".gpe-src");
      if (!g) return;
      const src = cleanSvg(txt);
      if (!src) { S.msg = "SVG lässt sich nicht lesen."; return; }
      const vb = src.getAttribute("viewBox");
      const inner = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      inner.setAttribute("width", c.w); inner.setAttribute("height", c.h);
      inner.setAttribute("preserveAspectRatio", "none");
      if (vb) inner.setAttribute("viewBox", vb);
      else if (src.getAttribute("width") && src.getAttribute("height")) inner.setAttribute("viewBox", `0 0 ${parseFloat(src.getAttribute("width"))} ${parseFloat(src.getAttribute("height"))}`);
      for (const n of [...src.childNodes]) inner.appendChild(document.importNode(n, true));
      g.replaceChildren(inner);
    }).catch(() => { const m = el.querySelector(".gpe-msg"); if (m) m.textContent = "Bild nicht gefunden – bitte neu hochladen."; });
  } else {
    imgURL(h, c.img).then((u) => { const im = el.querySelector(".gpimg"); if (im) im.setAttribute("href", u); })
      .catch(() => { const m = el.querySelector(".gpe-msg"); if (m) m.textContent = "Bild nicht gefunden – bitte neu hochladen."; });
  }
}

async function edUpload(p, el, file) {
  const S = edState(p);
  if (!file) return;
  if (file.size > 8 * 1024 * 1024) { p._toast("Bild zu groß (höchstens 8 MB)"); return; }
  const m = el.querySelector(".gpe-msg");
  if (m) m.textContent = "Lade hoch …";
  try {
    const r = await p._hass.fetchWithAuth(`${UPLOAD_URL}/${encodeURIComponent(S.floor)}`, { method: "POST", body: file, headers: { "Content-Type": file.type || "application/octet-stream" } });
    const res = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(res.message || `Fehler ${r.status}`);
    const c = edFloor(p, S.floor, true);
    // Vorhandene Flächen mitskalieren, damit sie relativ zum Bild bleiben
    const kx = res.w / c.w, ky = res.h / c.h;
    if (c.rooms.length && (kx !== 1 || ky !== 1)) c.rooms.forEach((rm) => { rm.pts = rm.pts.map(([x, y]) => [r1(x * kx), r1(y * ky)]); });
    if (kx !== 1 || ky !== 1) (c.items || []).forEach((it) => { it.x = r1(it.x * kx); it.y = r1(it.y * ky); });
    Object.assign(c, { img: res.name, w: res.w, h: res.h });
    S.msg = c.rooms.length ? "Bild hochgeladen. Prüfe, ob die Flächen noch passen." : "Bild hochgeladen. Jetzt die Räume markieren.";
    edDirty(p);
    edRender(p, el);
  } catch (err) {
    p._toast(`Hochladen fehlgeschlagen: ${err && err.message ? err.message : err}`);
    if (m) m.textContent = "";
  }
}

/** Editor verdrahten (einmal je Element; das Element entsteht bei jedem Neuaufbau der Einstellungen neu) */
function mountEditor(el, p) {
  if (el._gp) return;
  el._gp = true;
  edRender(p, el);
  const S = edState(p);
  const cur = () => edFloor(p, S.floor, false) || { img: "", w: GRID[0], h: GRID[1], look: "dim", rooms: [], items: [] };
  const svgPt = (e) => {
    const svg = el.querySelector(".gpe-svg"), q = new DOMPoint(e.clientX, e.clientY).matrixTransform(svg.getScreenCTM().inverse());
    return [q.x, q.y];
  };
  el.addEventListener("click", (e) => {
    const b = e.target.closest("[data-gpe]");
    if (!b || b.tagName === "SELECT" || b.tagName === "INPUT") return;
    e.preventDefault();
    const v = b.dataset.v;
    switch (b.dataset.gpe) {
      case "tool": S.tool = v; S.draft = []; S.msg = ""; break;
      case "area": S.area = v; S.dev = null; S.draft = []; S.msg = ""; break;
      case "dev": S.dev = v; S.msg = ""; break;
      case "unplace": if (S.dev) setItem(p, S.floor, S.dev, null); break;
      case "cancel": S.draft = []; break;
      case "finish": if (S.draft.length >= 3 && S.area) setRoom(p, S.floor, S.area, S.draft); break;
      case "del": { const c = edFloor(p, S.floor, false); if (c) { c.rooms = c.rooms.filter((r) => r.area !== S.area); edPrune(p, S.floor); edDirty(p); } break; }
      case "noimg": { const c = edFloor(p, S.floor, false); if (c) { c.img = ""; edPrune(p, S.floor); edDirty(p); } break; }
      default: return;
    }
    edRender(p, el);
  });
  el.addEventListener("change", (e) => {
    const t = e.target;
    switch (t.dataset.gpe) {
      case "floor": S.floor = t.value; S.area = null; S.dev = null; S.draft = []; S.msg = ""; break;
      case "look": { const c = edFloor(p, S.floor, false); if (c) { c.look = t.value; edDirty(p); } break; }
      case "snap": S.snap = t.checked; return;
      case "file": edUpload(p, el, t.files && t.files[0]); return;
      default: return;
    }
    edRender(p, el);
  });
  // Zeichnen: Rechteck aufziehen, Vieleck antippen, Ecken ziehen, SVG-Fläche wählen
  let drag = null;
  el.addEventListener("pointerdown", (e) => {
    const dv = S.tool === "dev" && e.button <= 0 && e.target.closest(".gpe-dv");
    if (dv) {
      // platziertes Gerät (auch eines anderen Raums) wählen und ziehen
      if (dv.dataset.area !== S.area || dv.dataset.eid !== S.dev) { S.area = dv.dataset.area; S.dev = dv.dataset.eid; edRender(p, el); }
      const cv = el.querySelector(".gpe-cv"), d = el.querySelector(`.gpe-dv[data-eid="${CSS.escape(S.dev)}"]`);
      drag = { kind: "d", el: d };
      cv.setPointerCapture(e.pointerId); e.preventDefault();
      return;
    }
    const svg = e.target.closest(".gpe-svg");
    if (!svg || e.button > 0 || !S.area) return;
    const c = cur(), [x, y] = svgPt(e);
    const hnd = e.target.closest(".gpe-h");
    if (hnd) { drag = { kind: "h", i: Number(hnd.dataset.i), el: hnd }; svg.setPointerCapture(e.pointerId); e.preventDefault(); return; }
    if (S.tool === "rect") { drag = { kind: "r", a: snapPt(p, c, x, y, S.area) }; svg.setPointerCapture(e.pointerId); e.preventDefault(); }
  });
  el.addEventListener("pointermove", (e) => {
    const svg = el.querySelector(".gpe-svg");
    if (drag && drag.kind === "d") {
      const c = cur(), q = snapPt(p, c, ...svgPt(e), null);
      drag.pt = q;
      if (drag.el) { drag.el.style.left = `${(q[0] / c.w) * 100}%`; drag.el.style.top = `${(q[1] / c.h) * 100}%`; }
      return;
    }
    if (!svg || !e.target.closest(".gpe-svg")) return;
    const c = cur();
    if (S.tool === "pick" && !drag) {
      const n = pickShape(p, svg, e), hv = svg.querySelector(".gpe-hover");
      if (hv) hv.innerHTML = n ? `<polygon class="gpe-pk" points="${ptsAttr(shapePts(n, svg, c))}"/>` : "";
      return;
    }
    if (!drag) return;
    const [x, y] = svgPt(e);
    if (drag.kind === "r") {
      const b = snapPt(p, c, x, y, S.area), bx = svg.querySelector(".gpe-box");
      drag.b = b;
      bx.style.display = "";
      bx.setAttribute("x", Math.min(drag.a[0], b[0])); bx.setAttribute("y", Math.min(drag.a[1], b[1]));
      bx.setAttribute("width", Math.abs(b[0] - drag.a[0])); bx.setAttribute("height", Math.abs(b[1] - drag.a[1]));
    } else if (drag.kind === "h") {
      const r = c.rooms.find((q) => q.area === S.area);
      if (!r) return;
      r.pts[drag.i] = snapPt(p, c, x, y, S.area);
      drag.moved = true;
      drag.el.setAttribute("cx", r.pts[drag.i][0]); drag.el.setAttribute("cy", r.pts[drag.i][1]);
      const poly = svg.querySelector(`.gpe-r[data-area="${CSS.escape(S.area)}"]`);
      if (poly) poly.setAttribute("points", ptsAttr(r.pts));
    }
  });
  el.addEventListener("pointerup", (e) => {
    const svg = el.querySelector(".gpe-svg");
    if (!svg) return;
    const c = cur();
    if (drag) {
      const d = drag;
      drag = null;
      if (d.kind === "d") { if (d.pt) { setItem(p, S.floor, S.dev, d.pt); edRender(p, el); } return; }
      if (d.kind === "r" && d.b) {
        const [x0, y0] = d.a, [x1, y1] = d.b;
        if (Math.abs(x1 - x0) > c.w / 200 && Math.abs(y1 - y0) > c.h / 200) {
          setRoom(p, S.floor, S.area, [[Math.min(x0, x1), Math.min(y0, y1)], [Math.max(x0, x1), Math.min(y0, y1)], [Math.max(x0, x1), Math.max(y0, y1)], [Math.min(x0, x1), Math.max(y0, y1)]]);
        }
        edRender(p, el);
      } else if (d.kind === "h" && d.moved) { edDirty(p); edRender(p, el); }
      return;
    }
    if (!e.target.closest(".gpe-svg") || !S.area) return;
    if (S.tool === "dev") {
      // Gerät an die angetippte Stelle setzen; Einrasten an Wänden (Kanten der Räume) bzw. Raster
      if (!S.dev) return;
      setItem(p, S.floor, S.dev, snapPt(p, c, ...svgPt(e), null));
      const devs = devList(p._model.areas.get(S.area) || { lights: [], contacts: [], presence: [], groups: {} }), cf = edFloor(p, S.floor, false);
      const next = devs.find((d) => !(cf.items || []).some((it) => it.e === d.e));
      if (next) S.dev = next.e;
      edRender(p, el);
    } else if (S.tool === "poly") {
      const q = snapPt(p, c, ...svgPt(e), S.area), f0 = S.draft[0];
      if (f0 && S.draft.length >= 3 && Math.hypot(q[0] - f0[0], q[1] - f0[1]) < Math.max(c.w, c.h) / 60) setRoom(p, S.floor, S.area, S.draft);
      else if (S.draft.length < MAX_PTS) S.draft = [...S.draft, q];
      edRender(p, el);
    } else if (S.tool === "pick") {
      const n = pickShape(p, svg, e);
      if (!n) { S.msg = "Dort ist keine Fläche im SVG."; edRender(p, el); return; }
      const pts = shapePts(n, svg, c);
      if (pts.length >= 3) setRoom(p, S.floor, S.area, pts); else S.msg = "Diese Form lässt sich nicht übernehmen.";
      edRender(p, el);
    }
  });
  el.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && S.draft.length) { S.draft = []; edRender(p, el); }
    if (e.key === "Enter" && S.draft.length >= 3 && S.area) { setRoom(p, S.floor, S.area, S.draft); edRender(p, el); }
  });
}

const ED_CSS = `
.gped{margin-top:6px}
.gpe-top{flex-wrap:wrap;gap:8px}.gpe-top .lbl{flex:0 0 auto}
.gpe-up{cursor:pointer}
.gpe-grid{display:grid;grid-template-columns:200px 1fr;gap:14px;margin-top:10px}
.narrow .gpe-grid{grid-template-columns:1fr}
.gpe-rooms{display:flex;flex-direction:column;gap:4px;max-height:560px;overflow:auto}
.narrow .gpe-rooms{flex-direction:row;flex-wrap:wrap;max-height:none}
.gpe-rooms>small{color:var(--hv-dim);margin-bottom:2px;width:100%}
.gper{display:flex;align-items:center;gap:6px;border:1px solid var(--hv-line);background:var(--hv-surface);color:var(--hv-text);border-radius:10px;padding:6px 8px;font:inherit;font-size:13px;cursor:pointer;text-align:left}
.gper ha-icon{--mdc-icon-size:16px;color:var(--hv-dim)}.gper.ok ha-icon{color:var(--hv-ok)}
.gper.on{border-color:var(--hv-accent,#8fd0ff);background:var(--hv-surface-2)}
.gpe-tools{display:flex;flex-wrap:wrap;gap:6px;align-items:center}.gpe-tools .sp{flex:1}
.gpe-snap{display:flex;align-items:center;gap:4px;font-size:13px;color:var(--hv-dim);margin-left:6px}
.gpe-msg{font-size:13px;color:var(--hv-dim);min-height:18px;margin:6px 0}
.gpe-cv{position:relative;width:100%;max-height:70vh;border-radius:12px;overflow:hidden;border:1px solid var(--hv-line);background:var(--hv-surface);touch-action:none}
.gpe-svg{position:absolute;inset:0;width:100%;height:100%;cursor:crosshair;user-select:none}
.gpe-bg{fill:transparent}.gpe-gl{stroke:rgba(127,127,127,.18);stroke-width:1;vector-effect:non-scaling-stroke;fill:none;pointer-events:none}
.gpe-src.look-dim{opacity:.6}.gpe-src.look-invert{filter:invert(1) hue-rotate(180deg)}
.gpe-cv:not(.pick) .gpe-src *{pointer-events:none}.gpe-cv.pick .gpe-src *{pointer-events:all}
.gpe-r{fill:rgba(99,199,255,.16);stroke:rgba(99,199,255,.75);stroke-width:2;vector-effect:non-scaling-stroke;pointer-events:none}
.gpe-r.sel{fill:rgba(255,196,87,.22);stroke:#ffc457}
.gpe-t{fill:var(--hv-text);text-anchor:middle;dominant-baseline:middle;pointer-events:none;paint-order:stroke;stroke:rgba(0,0,0,.6);stroke-width:3px}
.gpe-h{fill:#ffc457;stroke:#000;stroke-width:1;vector-effect:non-scaling-stroke;cursor:move}
.gpe-d{fill:rgba(255,196,87,.12);stroke:#ffc457;stroke-width:2;stroke-dasharray:6 4;vector-effect:non-scaling-stroke;pointer-events:none}
.gpe-dp{fill:#ffc457;pointer-events:none}.gpe-dp.first{fill:#fff;stroke:#ffc457;stroke-width:2;vector-effect:non-scaling-stroke}
.gpe-box{fill:rgba(255,196,87,.15);stroke:#ffc457;stroke-width:2;vector-effect:non-scaling-stroke;pointer-events:none}
.gpe-pk{fill:rgba(255,196,87,.25);stroke:#ffc457;stroke-width:2;vector-effect:non-scaling-stroke;pointer-events:none}
.gpe-devs{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}.gpe-devs small{color:var(--hv-dim)}
.gpe-dc{display:inline-flex;align-items:center;gap:4px;border:1px solid var(--hv-line);background:var(--hv-surface);color:var(--hv-text);border-radius:999px;padding:3px 8px;font:inherit;font-size:12px;cursor:pointer}
.gpe-dc ha-icon{--mdc-icon-size:15px;color:var(--hv-dim)}.gpe-dc.ok ha-icon:last-child{color:var(--hv-ok)}
.gpe-dc.on{border-color:var(--hv-accent,#8fd0ff);background:var(--hv-surface-2)}
.gpe-dvs{position:absolute;inset:0;pointer-events:none}
.gpe-dv{position:absolute;transform:translate(-50%,-50%);display:inline-flex;padding:3px;border-radius:999px;background:rgba(0,0,0,.55);color:var(--hv-text);opacity:.7}
.gpe-dv ha-icon{--mdc-icon-size:16px}
.gpe-dv.act{pointer-events:auto;cursor:move;opacity:1}.gpe-dv.sel{box-shadow:0 0 0 2px #ffc457;color:#ffc457}
`;

export { gpAction, gpCfg, gpWatch, mountEditor, planFloors, planOn, planPageHTML, planSettingsHTML, tempColor, tempDev, updatePlan };
