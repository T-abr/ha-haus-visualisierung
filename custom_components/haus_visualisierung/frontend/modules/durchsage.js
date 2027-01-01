/* Haus Visualisierung – Durchsage (Backend durchsage.py): Megafon-Knopf auf Übersicht und Seite „Musik“, dazu ein Blatt mit
 * Räumen, Textfeld, Schnelltexten und Aufnahme der eigenen Stimme. Die Aufnahme wird im Browser zu WAV (mono, 16 Bit, 24 kHz)
 * umgerechnet und hochgeladen; das Mikrofon geben Browser und App nur über https frei.
 * Das Blatt (p._ds.el) bleibt als Element erhalten und wird nach einem Neuaufbau der Seite wieder eingehängt (dsZeigen),
 * damit Text und laufende Aufnahme nicht verloren gehen. */

import { entName, esc, icon } from "./grundlagen.js";
import { msMusic } from "./musik.js";
import { defCss, useCss } from "./stile.js";
import { curMode } from "./warnungen.js";

const DOMAIN = "haus_visualisierung";
const UPLOAD_URL = `/api/${DOMAIN}/durchsage`;
const RATE = 24000, MAX_S = 60, MAX_TEXT = 300;
const WAHL_KEY = "hv-durchsage-raeume";

const STIL = defCss("durchsage", `
.dsg-btn{display:inline-grid;place-items:center;width:34px;height:34px;flex:none;border-radius:999px;background:var(--hv-surface);border:1px solid var(--hv-line)}.dsg-btn ha-icon{--mdc-icon-size:18px}
.dzpille .dsg-btn{width:40px;height:40px;background:none;border:0}.dzpille .dsg-btn ha-icon{--mdc-icon-size:22px}.dzrest :is(.dtop,.ebar) [data-act=ds-open]{display:none}
.dsg-bg{position:fixed;inset:0;z-index:39;display:flex;align-items:center;justify-content:center;background:rgba(5,8,14,.55);padding:calc(max(var(--hv-top,0px),var(--safe-area-inset-top,env(safe-area-inset-top,0px))) + 16px) 16px calc(env(safe-area-inset-bottom,0px) + 16px)}
.dsg-blatt.glass{background:var(--dz-fest,rgba(18,24,38,.96))}.dsg-blatt{width:min(520px,100%);max-height:100%;box-sizing:border-box;overflow:auto;padding:18px;border-radius:22px;display:flex;flex-direction:column;gap:14px}
.dsg-blatt:focus{outline:none}
.dsg-kopf{display:flex;align-items:center;gap:10px}.dsg-kopf b{flex:1;font-size:18px}
.dsg-chips{display:flex;flex-wrap:wrap;gap:8px}.dsg-chips button{min-height:44px;padding:0 15px;border-radius:999px;background:var(--hv-surface-2);border:1px solid var(--hv-line);font-size:15px}
.dsg-chips button.on{background:var(--hv-text);color:var(--hv-bg,#10131c);border-color:transparent}.dsg-chips button:disabled{opacity:.4}
.dsg-blatt h3{margin:0 0 8px;font-size:13px;font-weight:500;color:var(--hv-dim)}
.dsg-blatt textarea{width:100%;box-sizing:border-box;min-height:76px;resize:none;font-size:17px;line-height:1.35}
.dsg-aufn{display:flex;align-items:center;gap:10px;min-height:48px}.dsg-aufn .pbtn{min-height:48px;font-size:15px}.dsg-aufn .rot{background:var(--hv-alert);color:#fff;border-color:transparent}
.dsg-aufn audio{flex:1;min-width:0;height:40px}.dsg-hint{margin:0;font-size:13px;color:var(--hv-dim)}
.dsg-blatt [data-act=ds-senden]{min-height:52px;justify-content:center;font-size:17px}.dsg-blatt [data-act=ds-senden]:disabled{opacity:.45}
`);

const dc = (L) => (L && L.durchsage) || {};
/** Knopf nur mit Lautsprechern im Haus; breit = mit Beschriftung (Titel der Seite „Musik“) */
const dsOn = (h, L) => dc(L).enabled !== false && msMusic(h, L).length > 0;
function dsBtnHTML(h, L, breit = false) {
  if (!dsOn(h, L)) return "";
  useCss(STIL);
  if (breit) return `<button class="pbtn" data-act="ds-open" title="Durchsage">${icon("mdi:bullhorn-outline")}<span>Durchsage</span></button>`;
  return `<button class="dsg-btn" data-act="ds-open" title="Durchsage" aria-label="Durchsage">${icon("mdi:bullhorn-outline")}</button>`;
}

/* ---------- Blatt ---------- */
const mikro = () => !!(window.isSecureContext && navigator.mediaDevices && navigator.mediaDevices.getUserMedia && window.MediaRecorder);
const merken = (S) => { try { localStorage.setItem(WAHL_KEY, JSON.stringify(S.alle ? "alle" : [...S.sel])); } catch (err) { /* privater Modus */ } };
function gemerkt() {
  try { const v = JSON.parse(localStorage.getItem(WAHL_KEY)); return Array.isArray(v) ? v : "alle"; } catch (err) { return "alle"; }
}
const da = (S) => (S.ziele || []).filter((z) => z.ok);
const gewaehlt = (S) => da(S).filter((z) => S.alle || S.sel.has(z.id));

function raeumeHTML(S) {
  if (!S.ziele) return '<p class="dsg-hint">Lautsprecher werden gesucht …</p>';
  if (!da(S).length) return '<p class="dsg-hint">Gerade ist kein Lautsprecher erreichbar.</p>';
  const k = (id, name, on, ok = true) => `<button data-act="ds-raum" data-id="${esc(id)}" aria-pressed="${on}" class="${on ? "on" : ""}"${ok ? "" : ' disabled title="nicht erreichbar"'}>${esc(name)}</button>`;
  return k("", "Alle", S.alle) + S.ziele.map((z) => k(z.id, z.name, !S.alle && z.ok && S.sel.has(z.id), z.ok)).join("");
}
function aufnahmeHTML(S) {
  if (!mikro()) return '<p class="dsg-hint">Die eigene Stimme aufnehmen geht nur, wenn die Visualisierung über https geöffnet ist.</p>';
  if (S.rec) return `<button class="pbtn rot" data-act="ds-stop">${icon("mdi:stop")}Aufnahme beenden</button><span class="dsg-zeit" role="timer">0 s</span>`;
  if (S.clip) return `<audio controls src="${S.clip.url}"></audio><button class="iconbtn" data-act="ds-weg" title="Aufnahme verwerfen" aria-label="Aufnahme verwerfen">${icon("mdi:delete-outline")}</button>`;
  return `<button class="pbtn" data-act="ds-aufnahme"${S.warte ? " disabled" : ""}>${icon("mdi:microphone")}${S.warte ? "Einen Moment …" : "Stimme aufnehmen"}</button>`;
}
/** Räume, Aufnahme und Knopf „Senden“ auf Stand bringen; das Textfeld bleibt unberührt */
function update(p) {
  const S = p._ds, q = (s) => S.el.querySelector(s), setze = (s, html) => { const e = q(s); if (e._h !== html) { e._h = html; e.innerHTML = html; } };
  setze(".dsg-raeume", raeumeHTML(S));
  setze(".dsg-aufn", aufnahmeHTML(S));
  const text = q("textarea");
  q(".dsg-text").hidden = !!(S.rec || S.clip) || S.tts === false;
  q(".dsg-ohne").hidden = S.tts !== false;
  const b = q('[data-act="ds-senden"]');
  b.disabled = !!(S.rec || S.warte || S.sendet) || !gewaehlt(S).length || !(S.clip || (S.tts !== false && text.value.trim()));
  b.querySelector("span").textContent = S.sendet ? "Wird gesendet …" : "Senden";
  // Nachts fragt der Knopf über die gemeinsame Rückfrage des Panels nach (basis.js)
  if (dc(p._layout).nacht !== false && curMode() === "nacht") Object.assign(b.dataset, { confirm: "always", ctitle: "Durchsage in der Nacht?", ctext: `Der Hausmodus steht auf „Nacht“. Zu hören in: ${gewaehlt(S).map((z) => z.name).join(", ")}.`, cok: "Trotzdem senden", cicon: "mdi:weather-night" });
  else ["confirm", "ctitle", "ctext", "cok", "cicon"].forEach((k) => { delete b.dataset[k]; });
}

function oeffnen(p) {
  useCss(STIL);
  schliessen(p);
  const g = gemerkt(), texte = (dc(p._layout).texte || []).filter(Boolean), el = document.createElement("div");
  const S = p._ds = { el, ziele: null, tts: true, alle: g === "alle", sel: new Set(g === "alle" ? [] : g), rec: null, clip: null, warte: false, sendet: false, getippt: 0 };
  el.className = "dsg-bg";
  el.innerHTML = `<div class="dsg-blatt glass" role="dialog" aria-modal="true" aria-label="Durchsage" tabindex="-1">
    <div class="dsg-kopf">${icon("mdi:bullhorn-outline")}<b>Durchsage</b><button class="iconbtn" data-act="ds-close" aria-label="Schließen">${icon("mdi:close")}</button></div>
    <div><h3>Wo soll es zu hören sein?</h3><div class="dsg-chips dsg-raeume"></div></div>
    <div class="dsg-text"><h3>Text zum Vorlesen</h3><textarea class="inp" maxlength="${MAX_TEXT}" enterkeyhint="send" placeholder="z. B. Essen ist fertig" aria-label="Text der Durchsage"></textarea>
      ${texte.length ? `<div class="dsg-chips" style="margin-top:10px">${texte.map((t) => `<button data-act="ds-text">${esc(t)}</button>`).join("")}</div>` : ""}</div>
    <p class="dsg-hint dsg-ohne" hidden>Für getippten Text fehlt in Home Assistant eine Sprachausgabe (Einstellungen → Geräte &amp; Dienste, z. B. Piper oder Google Translate).</p>
    <div class="dsg-aufn"></div>
    <button class="pbtn primary" data-act="ds-senden">${icon("mdi:send")}<span>Senden</span></button></div>`;
  el.addEventListener("click", (ev) => { if (ev.target === el) schliessen(p); });
  el.addEventListener("input", () => { S.getippt = Date.now(); update(p); });
  el.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape") { ev.stopPropagation(); schliessen(p); }
    if (ev.key === "Enter" && !ev.shiftKey && !ev.isComposing && ev.target.matches("textarea")) { ev.preventDefault(); el.querySelector('[data-act="ds-senden"]').click(); }
  });
  dsZeigen(p);
  el.querySelector(".dsg-blatt").focus();  // für Escape; nicht das Textfeld, sonst klappt am Handy die Tastatur auf
  update(p);
  p._hass.callWS({ type: `${DOMAIN}/durchsage_ziele` }).then((r) => {
    if (p._ds !== S) return;
    S.ziele = r.ziele; S.tts = !!r.tts;
    // gemerkte Räume, die es nicht mehr gibt, zählen nicht; bleibt keiner übrig, gelten alle
    if (!S.alle && !S.ziele.some((z) => S.sel.has(z.id))) S.alle = true;
    update(p);
  }).catch((err) => { if (p._ds === S) { S.ziele = []; update(p); p._toast(`Durchsage nicht möglich: ${err && err.message ? err.message : err}`, true); } });
}
function schliessen(p) {
  const S = p._ds;
  if (!S) return;
  p._ds = null;
  if (S.rec) S.rec.ende(true);
  if (S.clip) URL.revokeObjectURL(S.clip.url);
  S.el.remove();
}
/** Nach jedem Aufbau der Seite: offenes Blatt wieder einhängen */
function dsZeigen(p) {
  const S = p._ds;
  if (!S || S.el.isConnected) return;
  (p.shadowRoot.querySelector(".app") || p.shadowRoot).appendChild(S.el);
  if (Date.now() - S.getippt < 5000) S.el.querySelector("textarea").focus();
}

/* ---------- Aufnahme ---------- */
/** Aufnahme (webm, mp4 …) → WAV, auf gleichmäßige Lautstärke angehoben */
async function zuWav(blob) {
  const ctx = new (window.AudioContext || window.webkitAudioContext)();
  let roh;
  try { roh = await ctx.decodeAudioData(await blob.arrayBuffer()); } finally { ctx.close(); }
  const n = Math.min(MAX_S * RATE, Math.ceil(roh.duration * RATE)), off = new OfflineAudioContext(1, Math.max(1, n), RATE), q = off.createBufferSource();
  q.buffer = roh; q.connect(off.destination); q.start();
  const ton = (await off.startRendering()).getChannelData(0);
  const spitze = ton.reduce((m, x) => Math.max(m, Math.abs(x)), 0), f = spitze > 0.01 ? Math.min(8, 0.9 / spitze) : 1;
  const v = new DataView(new ArrayBuffer(44 + ton.length * 2)), txt = (o, s) => [...s].forEach((c, i) => v.setUint8(o + i, c.charCodeAt(0)));
  txt(0, "RIFF"); v.setUint32(4, 36 + ton.length * 2, true); txt(8, "WAVEfmt "); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
  v.setUint32(24, RATE, true); v.setUint32(28, RATE * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true); txt(36, "data"); v.setUint32(40, ton.length * 2, true);
  ton.forEach((x, i) => v.setInt16(44 + i * 2, Math.max(-1, Math.min(1, x * f)) * 32767, true));
  return new Blob([v], { type: "audio/wav" });
}
async function aufnehmen(p) {
  const S = p._ds;
  S.warte = true; update(p);
  let strom;
  try {
    strom = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
  } catch (err) {
    if (p._ds !== S) return;
    S.warte = false; update(p);
    p._toast(err && err.name === "NotAllowedError" ? "Mikrofon nicht erlaubt, bitte in den Einstellungen von App oder Browser freigeben" : "Kein Mikrofon gefunden", true);
    return;
  }
  const aus = () => strom.getTracks().forEach((t) => t.stop());
  if (p._ds !== S) { aus(); return; }  // inzwischen geschlossen
  const rec = new MediaRecorder(strom), teile = [], ab = Date.now();
  let weg = false;
  const uhr = setInterval(() => {
    const s = Math.floor((Date.now() - ab) / 1000), e = S.el.querySelector(".dsg-zeit");
    if (e) e.textContent = `${s} s`;
    if (s >= MAX_S) S.rec && S.rec.ende();
  }, 250);
  S.rec = { ende: (verwerfen = false) => { weg = verwerfen; clearInterval(uhr); if (rec.state !== "inactive") rec.stop(); } };
  rec.ondataavailable = (ev) => { if (ev.data.size) teile.push(ev.data); };
  rec.onstop = async () => {
    clearInterval(uhr); aus();
    if (weg || p._ds !== S) return;
    S.rec = null; S.warte = true; update(p);
    try {
      const blob = await zuWav(new Blob(teile, { type: rec.mimeType }));
      if (p._ds === S) S.clip = { blob, url: URL.createObjectURL(blob) };
    } catch (err) { p._toast("Aufnahme nicht lesbar, bitte noch einmal versuchen", true); }
    S.warte = false;
    if (p._ds === S) update(p);
  };
  rec.start();
  S.warte = false; update(p);
}

/* ---------- Senden ---------- */
async function senden(p) {
  const S = p._ds, h = p._hass, eids = gewaehlt(S).flatMap((z) => z.eids), text = S.el.querySelector("textarea").value.trim();
  if (S.sendet || !eids.length || !(S.clip || text)) return;
  S.sendet = true; update(p); merken(S);
  try {
    const m = { type: `${DOMAIN}/durchsage`, eids };
    if (S.clip) {
      const r = await h.fetchWithAuth(UPLOAD_URL, { method: "POST", body: S.clip.blob, headers: { "Content-Type": "audio/wav" } }), j = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(j.message || `Fehler ${r.status}`);
      m.clip = j.clip;
    } else m.text = text;
    const res = await h.callWS(m);
    if (res.fehler.length) p._toast(`${res.ok ? "Durchsage läuft, aber nicht auf" : "Keine Durchsage auf"}: ${res.fehler.join(", ")}`, true);
    else p._toast("Durchsage läuft");
    if (res.ok && p._ds === S) { schliessen(p); return; }
  } catch (err) { p._toast(`Durchsage fehlgeschlagen: ${err && err.message ? err.message : err}`, true); }
  S.sendet = false;
  if (p._ds === S) update(p);
}

/** Klicks mit data-act="ds-*" */
function dsAction(p, act, t) {
  if (act === "ds-open") { oeffnen(p); return; }
  const S = p._ds;
  if (!S) return;
  switch (act) {
    case "ds-close": schliessen(p); return;
    case "ds-raum": {
      const id = t.dataset.id;
      if (!id) { S.alle = !S.alle; S.sel.clear(); } else if (S.alle) { S.alle = false; S.sel = new Set([id]); } else if (!S.sel.delete(id)) S.sel.add(id);
      update(p); return;
    }
    case "ds-text": S.el.querySelector("textarea").value = t.textContent; update(p); return;
    case "ds-aufnahme": aufnehmen(p); return;
    case "ds-stop": if (S.rec) S.rec.ende(); return;
    case "ds-weg": if (S.clip) URL.revokeObjectURL(S.clip.url); S.clip = null; update(p); return;
    case "ds-senden": senden(p); return;
    default:
  }
}

/* ---------- Einstellungen → Alltag → Durchsage ---------- */
function dsSettingsHTML(p, D) {
  const h = p._hass, S = D.durchsage || {}, T = S.texte || [], n = Math.min(8, Math.max(4, T.length + 1));
  const tg = (key, label, hint) => `<div class="srow"><span class="lbl">${label}<small>${hint}</small></span><label class="tgl"><input type="checkbox" data-set="durchsage.${key}" data-bool="1" ${S[key] !== false ? "checked" : ""}><span></span></label></div>`;
  const tts = Object.keys(h.states).filter((e) => e.startsWith("tts.")).sort();
  if (S.tts && !tts.includes(S.tts)) tts.push(S.tts);
  return `<div class="set glass" data-sec="durchsage"><h2>${icon("mdi:bullhorn-outline")}Durchsage</h2>
    <p class="hint">Text oder die eigene Stimme auf den Lautsprechern der gewählten Räume, über das Megafon auf der Übersicht und der Seite „Musik“. Welche Lautsprecher es gibt, steht unter „Musik und Medien“.</p>
    ${tg("enabled", "Durchsage anbieten", "Megafon auf Übersicht und Seite „Musik“")}
    <div class="srow"><span class="lbl">Stimme<small>Sprachausgabe für getippten Text</small></span><select class="inp" data-set="durchsage.tts"><option value="">Standard von Home Assistant</option>${tts.map((e) => `<option value="${esc(e)}" ${S.tts === e ? "selected" : ""}>${esc(entName(h, e))}</option>`).join("")}</select></div>
    <div class="srow"><span class="lbl">Lautstärke<small>nur für die Durchsage, danach wieder wie vorher</small></span><input class="inp s" type="number" min="5" max="100" data-set="durchsage.vol" data-num="1" value="${esc(String(S.vol ?? 40))}"><span class="rl">%</span></div>
    ${tg("gong", "Gong vorweg", "kurzer Zweiklang vor jeder Durchsage")}
    ${tg("nacht", "Nachts nachfragen", "Rückfrage vor dem Senden, solange der Hausmodus auf „Nacht“ steht")}
    <div class="fl-title">Schnelltexte</div>
    ${Array.from({ length: n }, (_, i) => `<div class="srow"><input class="inp w" maxlength="120" data-set="durchsage.texte.${i}" value="${esc(T[i] || "")}" placeholder="weiterer Text" aria-label="Schnelltext ${i + 1}"></div>`).join("")}
  </div>`;
}

export { dsAction, dsBtnHTML, dsOn, dsSettingsHTML, dsZeigen };
