/* Haus Visualisierung – Hauspaket fürs Design „3D-Haus“ (Backend: hauspaket.py, Aufbau der ZIP: docs/hauspaket.md).
 * Laden: paketLaden holt die Beschreibung (Etagen, Räume, Ansichten), paketBild einzelne Bilder als Blob-Adresse; beides
 * per fetchWithAuth, die Bilder gibt es nur für angemeldete Benutzer. raumBereich ordnet Räume im Paket den Bereichen zu.
 * Einstellungen → Haus → Hauspaket: hochladen, entfernen, Räume, Rollos und Autos zuordnen, Jahreszeiten, Vorschau je Etage. */

import { DOMAIN } from "./version.js";
import { esc, icon } from "./grundlagen.js";
import { defCss, useCss } from "./stile.js";
import { JAHR, WEIHNACHT, tagLesen, tagText } from "./jahreszeit.js";

const URL_PAKET = `/api/${DOMAIN}/hauspaket`, URL_UPLOAD = `/api/${DOMAIN}/hauspaket_upload`;
const MAX_MB = 100;

/* ---------- Paket und Bilder laden ---------- */
const haeuser = new Map();   // Kennung → Beschreibung, null = auf dem Server nicht vorhanden
const laden = new Map();     // Kennung → laufende Abfrage
const bilder = new Map();    // „Kennung/Bild“ → Versprechen der Blob-Adresse
const fertig = new Map();    // „Kennung/Bild“ → Blob-Adresse, sobald geladen

const paketId = (L) => ((L && L.hauspaket) || {}).id || "";
/** Paket eingestellt und nicht als fehlend bekannt */
const paketDa = (L) => !!paketId(L) && haeuser.get(paketId(L)) !== null;
/** Beschreibung, wenn sie schon geladen ist, sonst null */
const paketHaus = (L) => haeuser.get(paketId(L)) || null;

/** Beschreibung laden; null, wenn es kein Paket gibt oder gerade keine Verbindung (dann beim nächsten Aufruf erneut). */
function paketLaden(h, L) {
  const id = paketId(L);
  if (!id || haeuser.has(id)) return Promise.resolve(haeuser.get(id) || null);
  if (!laden.has(id)) {
    laden.set(id, h.fetchWithAuth(`${URL_PAKET}/${id}`)
      .then(async (r) => {
        if (r.ok) haeuser.set(id, await r.json());
        else if (r.status === 404) haeuser.set(id, null);
        return haeuser.get(id) || null;
      })
      .catch(() => null)
      .finally(() => laden.delete(id)));
  }
  return laden.get(id);
}

/** Adresse eines Bildes. Bilder eines früheren Pakets werden dabei freigegeben. */
function paketBild(h, L, name) {
  const id = paketId(L), key = `${id}/${name}`;
  if (!bilder.has(key)) {
    for (const [k, v] of bilder) if (!k.startsWith(`${id}/`)) { bilder.delete(k); fertig.delete(k); v.then((u) => URL.revokeObjectURL(u)).catch(() => {}); }
    const v = h.fetchWithAuth(`${URL_PAKET}/${id}/${encodeURIComponent(name)}`)
      .then((r) => { if (!r.ok) throw new Error(`Bild ${name}: Fehler ${r.status}`); return r.blob(); })
      .then((b) => URL.createObjectURL(b));
    v.then((u) => { if (bilder.get(key) === v) fertig.set(key, u); }, () => bilder.delete(key));
    bilder.set(key, v);
  }
  return bilder.get(key);
}
/** Adresse eines schon geladenen Bilds, sonst "" */
const paketBildDa = (L, name) => fertig.get(`${paketId(L)}/${name}`) || "";
/** Bildname für eine Tageszeit („tag“, „morgen“, „abend“, „nacht“), auch mit Wetter („tag_regen“). Fehlt das Bild: bei Regen und Schnee
 *  das bedeckte, dann die Tageszeit ohne Wetter, dann der Abend bzw. was da ist. */
function bildZu(b, lage = "abend") {
  if (!b) return "";
  const zeit = lage.split("_")[0];
  return b[lage] || (lage !== zeit && b[`${zeit}_bedeckt`]) || b[zeit] || b.abend || b.tag || b.nacht || "";
}
/** Bereich zu einem Raum im Paket, "" ohne Zuordnung */
const raumBereich = (L, raum) => (((L && L.hauspaket) || {}).raeume || {})[raum] || "";

/* ---------- Räume den Bereichen zuordnen ---------- */
const norm = (s) => String(s || "").toLowerCase().replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue").replace(/ß/g, "ss").replace(/[^a-z0-9]+/g, " ").trim();
/** Vorschlag nach Namen: erst gleiche Namen, dann eindeutige Teilnamen („Bad“ in „Badezimmer“). Jeder Bereich nur einmal,
 *  außer für gleichnamige Räume: das Treppenhaus steht auf mehreren Etagen und ist doch ein Bereich.
 *  `alt` (bisherige Zuordnung) gewinnt, solange es Raum und Bereich noch gibt, auch mit mehreren Räumen je Bereich. */
function ordneZu(haus, areas, alt = {}) {
  const out = {}, da = new Set(areas.map((a) => a.id)), frei = new Map(areas.map((a) => [a.id, norm(a.name)])), offen = [];
  const nimm = (raum, id) => { out[raum] = id; frei.delete(id); };
  const raeume = haus.etagen.flatMap((e) => e.raeume);
  for (const r of raeume) if (da.has(alt[r.id])) nimm(r.id, alt[r.id]); else offen.push(r);
  for (const passt of [(a, b) => a === b, (a, b) => Math.min(a.length, b.length) >= 3 && (a.startsWith(b) || b.startsWith(a))]) {
    for (const r of offen) {
      if (out[r.id]) continue;
      const n = norm(r.name), t = [...frei].filter(([, a]) => a && n && passt(n, a));
      if (t.length === 1) nimm(r.id, t[0][0]);
    }
  }
  for (const r of offen) {
    const g = !out[r.id] && norm(r.name) && raeume.find((x) => out[x.id] && norm(x.name) === norm(r.name));
    if (g) out[r.id] = out[g.id];
  }
  return out;
}

/* ---------- Einstellungen: Abschnitt „Hauspaket“ (Haus) ---------- */
const STIL = defCss("hauspaket", `
.hpup{cursor:pointer}.hpup:focus-within{outline:2px solid var(--hv-accent);outline-offset:2px}
.hpvor{position:relative;max-width:760px;margin:12px auto 4px}
.hpvor .hpb{position:relative;isolation:isolate}
.hpvor img{display:block;width:100%;height:auto}
.hpvor img.licht{position:absolute;mix-blend-mode:screen;opacity:0;transition:opacity .35s;height:auto}.hpvor img.licht.an{opacity:1}
.hpr{position:absolute;transform:translate(-50%,-50%);display:flex;flex-direction:column;padding:5px 12px;border-radius:14px;background:rgba(18,19,36,.8);box-shadow:inset 0 0 0 1px rgba(255,255,255,.16);color:#fff;font-size:13px;font-weight:600;line-height:1.25;white-space:nowrap}
.hpr small{font-weight:400;font-size:12px;opacity:.85}.hpr.leer small{color:#FFB59E;opacity:1}.hpr.an{background:#FFD37A;color:#1C1608}.hpr.an.leer small{color:inherit}
.narrow .hpr{padding:3px 7px;font-size:12px;border-radius:10px}.narrow .hpr small{display:none}.narrow .hpr.leer{box-shadow:inset 0 0 0 1.5px #FFB59E}
`);
const S = { etage: "", an: new Set() };

/** Autos aller Außenansichten, jedes einmal: [{id, name}] */
const autosOf = (haus) => [...new Map(Object.values(haus.aussen || {}).flatMap((a) => a.autos || []).map((a) => [a.id, { id: a.id, name: a.name }])).values()];
/** Zwei Felder je Auto: Ladestand und „zuhause?“ */
function autosHTML(h, D, haus) {
  const autos = autosOf(haus), Z = (D.hauspaket || {}).autos || {};
  if (!autos.length) return "";
  const ids = Object.keys(h.states).sort(), opt = (e) => `<option value="${esc(e)}">${esc(h.states[e].attributes.friendly_name || e)}</option>`;
  const feld = (a, k, dl, ph, lbl) => `<input class="inp" list="${dl}" data-hp="auto" data-auto="${esc(a.id)}" data-k="${k}" value="${esc((Z[a.id] || {})[k] || "")}" placeholder="${ph}" aria-label="${esc(a.name)}: ${lbl}">`;
  return `<div class="fl-title">Autos</div>
    <p class="hint">Mit „zuhause“ ist das Auto im Bild nur zu sehen, wenn es da ist; ohne Angabe steht es immer da. Der Ladestand steht am Auto.</p>
    <datalist id="dl-hpsoc">${ids.filter((e) => /^(sensor|number|input_number)\./.test(e) && h.states[e].attributes.unit_of_measurement === "%").map(opt).join("")}</datalist>
    <datalist id="dl-hpda">${ids.filter((e) => /^(device_tracker|person|binary_sensor|input_boolean)\./.test(e)).map(opt).join("")}</datalist>
    ${autos.map((a) => `<div class="srow"><span class="lbl">${esc(a.name)}</span>${feld(a, "soc", "dl-hpsoc", "Ladestand (sensor.…)", "Ladestand")}${feld(a, "da", "dl-hpda", "zuhause (device_tracker.…)", "zuhause")}</div>`).join("")}`;
}

/** Je Fenster mit Rollo im Bild ein Feld; leer = die Rollos des Raums */
function rollosHTML(h, D, haus) {
  const l = [...new Map(Object.values(haus.aussen || {}).flatMap((a) => a.rollos || []).map((r) => [r.id, r])).values()], Z = (D.hauspaket || {}).rollos || {};
  if (!l.length) return "";
  const ids = Object.keys(h.states).filter((e) => e.startsWith("cover.")).sort();
  return `<div class="fl-title">Rollos am Haus</div>
    <p class="hint">Jedes Fenster zeigt die Rollos seines Raums. Hat der Raum mehrere, hier das Rollo dieses Fensters wählen.</p>
    ${l.map((r) => `<div class="srow"><span class="lbl">${esc(r.name)}</span><select class="inp" data-hp="rollo" data-rollo="${esc(r.id)}" aria-label="Rollo ${esc(r.name)}"><option value="">Rollos des Raums</option>${[...new Set([...ids, ...(Z[r.id] ? [Z[r.id]] : [])])].map((e) => `<option value="${esc(e)}" ${Z[r.id] === e ? "selected" : ""}>${esc(h.states[e] ? h.states[e].attributes.friendly_name || e : e)}</option>`).join("")}</select></div>`).join("")}`;
}

/** Jahreszeiten und Weihnachtsbeleuchtung, soweit das Paket Bilder dafür hat */
function jahrHTML(h, D, haus) {
  const l = Object.values(haus.aussen || {}), J = { ...JAHR, ...(D.hauspaket || {}).jahr }, W = { ...WEIHNACHT, ...(D.hauspaket || {}).weihnacht };
  const tag = (teil, k, wert, lbl, ph = "TT.MM.") => `<input class="inp" size="8" data-hp="jahr" data-teil="${teil}" data-k="${k}" value="${esc(tagText(wert))}" placeholder="${ph}" aria-label="${lbl}">`;
  const haken = (teil, an, lbl) => `<label class="srow"><span class="lbl">${lbl}</span><input type="checkbox" data-hp="jahr" data-teil="${teil}" data-k="an" ${an ? "checked" : ""}></label>`;
  let out = "";
  if (l.some((a) => a.jahr)) {
    out += `<div class="fl-title">Jahreszeiten</div>${haken("jahr", J.an, "Herbst und Winter am Haus zeigen")}${J.an ? `
      <div class="srow"><span class="lbl">Herbstlaub ab</span>${tag("jahr", "herbst", J.herbst, "Herbstlaub ab")}</div>
      <div class="srow"><span class="lbl">Kahle Bäume von / bis</span>${tag("jahr", "winter", J.winter, "Kahle Bäume von")}${tag("jahr", "ende", J.ende, "Kahle Bäume bis")}</div>` : ""}`;
  }
  if (l.some((a) => a.weihnacht)) {
    const ids = Object.keys(h.states).filter((e) => /^(switch|light|input_boolean|group|binary_sensor)\./.test(e)).sort();
    out += `<div class="fl-title">Weihnachtsbeleuchtung</div>${haken("weihnacht", W.an, "Weihnachtsbeleuchtung zeigen")}${W.an ? `
      <p class="hint">Ohne Schalter leuchtet sie im Zeitraum, sobald es dämmert. Mit Schalter gilt nur noch, ob er an ist. Geschaltet wird hier nichts.</p>
      <datalist id="dl-hpkette">${ids.map((e) => `<option value="${esc(e)}">${esc(h.states[e].attributes.friendly_name || e)}</option>`).join("")}</datalist>
      <div class="srow"><span class="lbl">Schalter</span><input class="inp" list="dl-hpkette" data-hp="jahr" data-teil="weihnacht" data-k="schalter" value="${esc(W.schalter)}" placeholder="ohne (switch.…)" aria-label="Schalter der Weihnachtsbeleuchtung"></div>
      ${W.schalter ? "" : `<div class="srow"><span class="lbl">Zeitraum von / bis</span>${tag("weihnacht", "von", W.von, "Beleuchtung von", "1. Advent")}${tag("weihnacht", "bis", W.bis, "Beleuchtung bis")}</div>`}` : ""}`;
  }
  return out;
}
/** Eine Angabe daraus in den Entwurf übernehmen; was dem Üblichen entspricht, wird nicht gespeichert. false = Datum unverständlich */
function setzeJahr(H, t) {
  const { teil, k } = t.dataset, std = teil === "jahr" ? JAHR : WEIHNACHT, text = t.value.trim();
  const wert = k === "an" ? t.checked : k === "schalter" ? text : text ? tagLesen(text) : std[k];
  if (wert === null) return false;
  const neu = { ...H[teil], [k]: wert };
  if (wert === std[k]) delete neu[k];
  if (Object.keys(neu).length) H[teil] = neu; else delete H[teil];
  return true;
}

const areasOf = (h) => Object.values((h && h.areas) || {}).map((a) => ({ id: a.area_id, name: a.name || a.area_id })).sort((a, b) => a.name.localeCompare(b.name, "de"));

function hauspaketHTML(p, D) {
  useCss(STIL);
  const id = paketId(D), haus = paketHaus(D), areas = areasOf(p._hass), Z = (D.hauspaket || {}).raeume || {};
  const up = `<label class="pbtn hpup">${icon("mdi:upload")}${id ? "Neues Paket hochladen" : "Paket hochladen"}<input type="file" class="sr" accept=".zip,application/zip" data-hp="datei"></label>`;
  let stand = "Noch kein Paket", rest = "";
  if (id && !haus) stand = paketDa(D) ? "Lädt …" : "Paket fehlt auf dem Server, bitte erneut hochladen";
  if (haus) {
    const n = haus.etagen.reduce((s, e) => s + e.raeume.length, 0), da = haus.etagen.flatMap((e) => e.raeume).filter((r) => Z[r.id]).length;
    stand = `${haus.name}${haus.stand ? ` · Stand ${haus.stand}` : ""} · ${haus.etagen.length} ${haus.etagen.length === 1 ? "Etage" : "Etagen"} · ${da} von ${n} Räumen zugeordnet${haus.fehlt ? ` · ${haus.fehlt} ${haus.fehlt === 1 ? "Bild fehlt" : "Bilder fehlen"} auf dem Server, bitte das Paket erneut hochladen` : ""}`;
    const et = haus.etagen.find((e) => e.id === S.etage) || haus.etagen[0];
    const wahl = (r) => `<div class="srow"><span class="lbl">${esc(r.name)}</span><select class="inp" data-hp="raum" data-raum="${esc(r.id)}" aria-label="Bereich für ${esc(r.name)}"><option value="">– kein Bereich –</option>${areas.map((a) => `<option value="${esc(a.id)}" ${Z[r.id] === a.id ? "selected" : ""}>${esc(a.name)}</option>`).join("")}</select></div>`;
    const pz = (v, g) => `${((v / g) * 100).toFixed(2)}%`;
    const licht = (r) => (r.licht ? `<img class="licht${S.an.has(r.id) ? " an" : ""}" alt="" data-hpimg="${esc(bildZu(r.licht.bilder))}" data-licht="${esc(r.id)}" style="left:${pz(r.licht.x, et.w)};top:${pz(r.licht.y, et.h)};width:${pz(r.licht.w, et.w)}">` : "");
    const schild = (r) => `<button class="hpr${Z[r.id] ? "" : " leer"}${S.an.has(r.id) ? " an" : ""}" data-hp="licht" data-raum="${esc(r.id)}" aria-pressed="${S.an.has(r.id)}" style="left:${pz(r.x, et.w)};top:${pz(r.y, et.h)}">${esc(r.name)}<small>${esc((areas.find((a) => a.id === Z[r.id]) || {}).name || "nicht zugeordnet")}</small></button>`;
    rest = `<div class="ftabs" role="group" aria-label="Etage">${haus.etagen.map((e) => `<button class="ftab${e.id === et.id ? " active" : ""}" data-hp="etage" data-v="${esc(e.id)}" aria-pressed="${e.id === et.id}">${esc(e.name)}</button>`).join("")}</div>
      <div class="hpvor"><div class="hpb"><img alt="${esc(et.name)}" data-hpimg="${esc(bildZu(et.bilder))}" style="aspect-ratio:${et.w}/${et.h}">${et.raeume.map(licht).join("")}</div>${et.raeume.map(schild).join("")}</div>
      <p class="hint">Tippen auf einen Raum zeigt sein Licht in der Vorschau, geschaltet wird nichts. Ein Bereich darf zu mehreren Räumen gehören, z. B. das Treppenhaus auf jeder Etage.</p>
      ${et.raeume.map(wahl).join("")}${rollosHTML(p._hass, D, haus)}${autosHTML(p._hass, D, haus)}${jahrHTML(p._hass, D, haus)}`;
  }
  return `<div class="set glass"><h2>${icon("mdi:home-export-outline")}Hauspaket</h2>
    <p class="hint">Bilder und Positionen deines Hauses für das Design „3D-Haus“, als eine ZIP-Datei. Das Paket bleibt in deinem Home Assistant und ist nur für angemeldete Benutzer abrufbar.</p>
    <div data-u="hauspaket"><div class="srow"><span class="lbl">Paket<small class="st hpst">${esc(stand)}</small></span>${up}${id ? `<button class="pbtn" data-hp="weg">${icon("mdi:delete-outline")}Entfernen</button>` : ""}</div>${rest}</div></div>`;
}

/** Seite neu aufbauen, ohne dass es als ungespeicherte Änderung zählt (wie _rerenderSettings) */
const neuZeichnen = (p) => { p._dirty = true; p._flush(); };

/** ZIP an das Backend schicken, das sie prüft; Antwort { id, haus } */
async function sende(p, datei) {
  if (datei.size > MAX_MB * 1024 * 1024) throw new Error(`Paket zu groß (höchstens ${MAX_MB} MB)`);
  const r = await p._hass.fetchWithAuth(URL_UPLOAD, { method: "POST", body: datei, headers: { "Content-Type": "application/zip" } });
  const res = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(res.message || `Fehler ${r.status}`);
  haeuser.set(res.id, res.haus);
  return res;
}
/** Paket aus dem Hausbaukasten in den Entwurf übernehmen; die Bereiche der Räume stehen schon fest. Antwort: Kennung oder "" (Einstellungen verlassen) */
async function eigenesPaket(p, zip, raeume) {
  const res = await sende(p, zip), alt = (p._draft || {}).hauspaket || {};
  if (!p._draft) return "";
  p._draft.hauspaket = { ...alt, id: res.id, raeume: { ...raeume }, autos: alt.autos || {}, rollos: alt.rollos || {} };
  S.etage = ""; S.an.clear();
  return res.id;
}

async function hochladen(p, el, datei) {
  const st = el.querySelector(".hpst"), alt = st.textContent;
  try {
    st.textContent = "Lade hoch und prüfe …";
    const res = await sende(p, datei);
    // Einstellungen inzwischen verlassen: nichts übernehmen, das Paket räumt das Backend wieder ab
    if (!p._draft) return;
    p._draft.hauspaket = { ...p._draft.hauspaket, id: res.id, raeume: ordneZu(res.haus, areasOf(p._hass), (p._draft.hauspaket || {}).raeume), autos: (p._draft.hauspaket || {}).autos || {}, rollos: (p._draft.hauspaket || {}).rollos || {} };
    S.etage = ""; S.an.clear();
    p._toast("Paket geprüft. Zuordnung ansehen, dann speichern.");
    p._rerenderSettings();
  } catch (err) {
    st.textContent = alt;
    p._toast(`Hochladen fehlgeschlagen: ${err && err.message ? err.message : err}`);
  }
}

/** Abschnitt verdrahten (das Element entsteht bei jedem Neuaufbau neu) und Bilder einsetzen. */
function mountHauspaket(el, p) {
  const D = p._draft || p._layout;
  if (paketId(D) && !paketHaus(D) && paketDa(D)) paketLaden(p._hass, D).then((haus) => { if (el.isConnected && (haus || !paketDa(D))) neuZeichnen(p); });
  el.querySelectorAll("img[data-hpimg]").forEach((img) => {
    if (!img.dataset.hpimg || (img.dataset.licht && !S.an.has(img.dataset.licht))) return;
    paketBild(p._hass, D, img.dataset.hpimg).then((u) => { img.src = u; }).catch((err) => console.warn("Haus Visualisierung:", err));
  });
  if (el._hp) return;
  el._hp = true;
  el.addEventListener("change", (e) => {
    const t = e.target, art = t.dataset.hp;
    if (art === "datei" && t.files[0]) hochladen(p, el, t.files[0]).finally(() => { t.value = ""; });
    if (art === "raum" && p._draft) {
      const R = p._draft.hauspaket.raeume;
      if (t.value) R[t.dataset.raum] = t.value; else delete R[t.dataset.raum];
      p._rerenderSettings();
    }
    if (art === "jahr" && p._draft) {
      if (!setzeJahr(p._draft.hauspaket, t)) p._toast("Datum bitte als Tag.Monat. angeben, z. B. 1.10.");
      p._rerenderSettings();
    }
    if (art === "rollo" && p._draft) {
      const Z = p._draft.hauspaket.rollos = p._draft.hauspaket.rollos || {};
      if (t.value) Z[t.dataset.rollo] = t.value; else delete Z[t.dataset.rollo];
      p._rerenderSettings();
    }
    if (art === "auto" && p._draft) {
      const A = p._draft.hauspaket.autos = p._draft.hauspaket.autos || {}, a = { ...A[t.dataset.auto], [t.dataset.k]: t.value.trim() };
      if (!a[t.dataset.k]) delete a[t.dataset.k];
      if (Object.keys(a).length) A[t.dataset.auto] = a; else delete A[t.dataset.auto];
      p._rerenderSettings();
    }
  });
  el.addEventListener("click", (e) => {
    const t = e.target.closest("button[data-hp]"), art = t && t.dataset.hp;
    if (art === "etage") S.etage = t.dataset.v;
    else if (art === "licht") { if (!S.an.delete(t.dataset.raum)) S.an.add(t.dataset.raum); }
    else if (art === "weg" && p._draft) { p._draft.hauspaket = { id: "", raeume: {}, autos: {}, rollos: {} }; p._rerenderSettings(); return; }
    else return;
    neuZeichnen(p);
  });
}

export { bildZu, eigenesPaket, hauspaketHTML, mountHauspaket, ordneZu, paketBild, paketBildDa, paketDa, paketHaus, paketId, paketLaden, raumBereich };
