/* Haus Visualisierung – Hausbaukasten, Ablauf in Schritten: Reihenfolge, Haken, Weiter/Zurück, Schritt „Grundriss“ (was noch fehlt) und
 * Schritt „Bilder“ (Lichtberechnung starten, anhalten, fortsetzen, ansehen, als Hauspaket übernehmen). Gerechnet wird in hausbau-bilder.js.
 * `ed` = { neu(): Eingaben neu zeichnen, vorschau(): 3D-Vorschau neu holen } kommt vom Editor. */

import { esc, icon } from "./grundlagen.js";
import { edFloors } from "./grundriss-editor.js";
import { floorScale } from "./grundriss-masse.js";
import { bildZu, eigenesPaket } from "./hauspaket.js";
import { Abbruch, abdruck, erzeuge, STUFEN, umfang } from "./hausbau-bilder.js";

/** [Schlüssel, Name, Symbol, Felder unter `hausbau`, an denen man eigene Angaben erkennt] */
const SCHRITTE = [["plan", "Grundriss", "mdi:vector-square"], ["haus", "Haus", "mdi:home-outline", ["fassade", "farben", "sockel", "wand", "rechteck"]], ["dach", "Dach", "mdi:home-roof", ["neigung", "traufe", "ueberstand", "eindeckung", "pult_um", "teile", "pv"]],
  ["anbau", "Anbauten", "mdi:garage-variant", ["anbauten"]], ["garten", "Garten", "mdi:tree-outline", ["umgebung"]], ["autos", "Autos", "mdi:car-side", ["autos"]], ["innen", "Etagen", "mdi:floor-plan", ["innen"]], ["foto", "Foto", "mdi:image-outline", ["fotos"]], ["bilder", "Bilder", "mdi:image-multiple-outline"]];
const ZEITEN = [["morgen", "Morgen"], ["tag", "Tag"], ["abend", "Abend"], ["nacht", "Nacht"]], WETTER = [["", "Klar"], ["bedeckt", "Bedeckt"], ["regen", "Regen"], ["schnee", "Schnee"]];

const bilder = (S) => (S.B = S.B || { stufe: "", nah: false, wetter: true, tonnen: true, merk: new Map(), lauf: null, erg: null, fehler: "", sicht: "wand", zeit: "tag", lage: "", raus: true });
const gleich = (a, b) => JSON.stringify(a) === JSON.stringify(b);

/* ------------------------------------------------------------------------ */
/*  Schritte                                                                 */
/* ------------------------------------------------------------------------ */
/** Was im Grundriss je Etage da ist: [{ f, raeume, massstab, fenster, tueren }] */
function planStand(p) {
  const L = p._draft, F = (L.grundriss || {}).floors || {}, floors = edFloors(p);
  return floors.filter((f) => !f.outdoor).map((f) => {
    const c = F[f.id], da = !!c && c.rooms.length > 0;
    return { f, raeume: da ? c.rooms.length : 0, massstab: da ? floorScale(p._model, L, floors, f, c) : null, fenster: ((c && c.windows) || []).length, tueren: ((c && c.doors) || []).filter((d) => !d.k).length };
  });
}
/** Stand des eingestellten Hauspakets: "" keins, "fremd" hochgeladen, "alt" Haus seitdem geändert, "da" passt */
function paketStand(p) {
  const id = (p._draft.hauspaket || {}).id, q = p._draft.hausbau.paket || {};
  return !id ? "" : q.id !== id ? "fremd" : q.stand === abdruck(p._draft) ? "da" : "alt";
}
/** Zeichen eines Schritts: "ok" erledigt, "warn" Hinweis offen, "" noch nicht angesehen */
function zeichen(p, S, k, standard) {
  const D = p._draft.hausbau, fehlt = !S.H || S.H.fehlt;
  if (k === "plan") return fehlt ? "warn" : planStand(p).every((x) => !x.raeume || (x.massstab && ((x.f.level ?? 0) < 0 || x.fenster))) ? "ok" : "warn";
  if (k === "bilder") return paketStand(p) === "da" ? "ok" : paketStand(p) === "alt" ? "warn" : "";
  if (fehlt) return "";
  if ((k === "haus" && S.H.warn.length) || (k === "innen" && S.E && (S.E.fehlt || S.E.warn.length))) return "warn";
  return (S.gesehen && S.gesehen.has(k) && k !== "foto") || (SCHRITTE.find((x) => x[0] === k)[3] || []).some((f) => !gleich(D[f], standard[f])) || (k === "dach" && p._draft.grundriss.dach_form !== undefined && p._draft.grundriss.dach_form !== "sattel") ? "ok" : "";
}
const schritteHTML = () => `<div class="ftabs hbtabs" role="group" aria-label="Schritte">${SCHRITTE.map(([k, t, ic], i) => `<button class="ftab" data-hbk="tab" data-v="${k}">${icon(ic)}<span>${i + 1}. ${t}</span><i class="hbz"></i></button>`).join("")}</div>`;
/** Haken und Hinweiszeichen, gewählter Schritt, Weiter/Zurück */
function zeigeSchritte(p, S, el, standard) {
  const rechnet = !!bilder(S).lauf;
  el.querySelectorAll(".hbtabs button").forEach((b) => {
    const an = b.dataset.v === S.tab, z = zeichen(p, S, b.dataset.v, standard), i = b.querySelector(".hbz");
    b.classList.toggle("active", an); b.setAttribute("aria-pressed", an); b.disabled = rechnet && !an;
    if (i.dataset.z !== z) { i.dataset.z = z; i.innerHTML = z ? icon(z === "ok" ? "mdi:check-circle" : "mdi:alert-circle-outline") : ""; b.title = z === "ok" ? "Erledigt" : z ? "Hier ist noch etwas offen" : ""; }
    if (an && S.sichtbar !== S.tab) { const r = b.parentElement; r.scrollLeft = b.offsetLeft - (r.clientWidth - b.offsetWidth) / 2; S.sichtbar = S.tab; }
  });
  const n = SCHRITTE.findIndex((s) => s[0] === S.tab), [vor, nach] = [SCHRITTE[n - 1], SCHRITTE[n + 1]];
  el.querySelector(".hbnav").innerHTML = rechnet ? "" : `${vor ? `<button class="pbtn sm" data-hbk="gehe" data-v="${vor[0]}">${icon("mdi:arrow-left")}Zurück</button>` : "<span></span>"}${nach ? `<button class="pbtn sm primary" data-hbk="gehe" data-v="${nach[0]}">Weiter: ${nach[1]}${icon("mdi:arrow-right")}</button>` : ""}`;
}

/** Schritt „Grundriss“ */
function planFelder(p) {
  const L = planStand(p), zeile = (ok, t) => `<li class="${ok ? "ok" : ""}">${icon(ok ? "mdi:check" : "mdi:circle-outline")}${t}</li>`;
  return `<p class="hbh">Der Baukasten übernimmt Räume, Maße, Fenster und Türen aus dem Abschnitt „Grundriss“. Was dort noch fehlt, steht hier.</p>
    ${L.map((x) => `<b class="hbet">${esc(x.f.name)}</b><ul class="hbck">${zeile(x.raeume, x.raeume ? `${x.raeume} ${x.raeume === 1 ? "Raum" : "Räume"} gezeichnet` : "Räume zeichnen (nur, wenn die Etage ins Haus soll)")}${x.raeume ? zeile(x.massstab, x.massstab ? `Maßstab${x.massstab.from ? ` von „${esc(x.massstab.from)}“ übernommen` : " eingetragen"}` : "Maßstab: mit dem Werkzeug „Maße“ eine bekannte Länge eintragen")
      + zeile(x.fenster, x.fenster ? `${x.fenster} Fenster und Außentüren` : "Fenster und Außentüren setzen") + (x.raeume > 1 ? zeile(x.tueren, x.tueren ? `${x.tueren} ${x.tueren === 1 ? "Innentür" : "Innentüren"}` : "Innentüren setzen, hier unter „Etagen“ oder im Grundriss") : "") : ""}</ul>`).join("")}
    <div class="hbkn"><button class="pbtn sm" data-act="s-go" data-tab="raeume" data-sk="grundriss">${icon("mdi:pencil-ruler")}Grundriss öffnen</button></div>`;
}

/* ------------------------------------------------------------------------ */
/*  Schritt „Bilder“                                                         */
/* ------------------------------------------------------------------------ */
const zeitText = (s) => (s < 90 ? "rund 1 Minute" : s < 3600 ? `rund ${Math.round(s / 60)} Minuten` : `rund ${Math.floor(s / 3600)} Std. ${Math.round((s % 3600) / 60)} Min.`);
/** Eingaben für die Rechnung; Kameras stehen im Grundriss als platzierte Geräte */
function auftrag(p, { nah, wetter, tonnen }) {
  const L = structuredClone(p._draft), h = p._hass, name = (e) => ((h.states[e] || {}).attributes || {}).friendly_name || "Kamera";
  const kameras = Object.entries((L.grundriss || {}).floors || {}).flatMap(([floor, c]) => (c.items || []).filter((i) => i.e.startsWith("camera.")).map((i) => ({ floor, x: i.x, y: i.y, name: name(i.e) })));
  return { m: p._model, L, floors: edFloors(p), nah, wetter, tonnen, name: "Mein Haus", kameras };
}
const schalter = (B, k, t, st) => `<div class="srow"><span class="lbl">${t}<small class="st">${st}</small></span><label class="tgl"><input type="checkbox" data-hbb="${k}" ${B[k] ? "checked" : ""} aria-label="${t}"><span></span></label></div>`;
function bilderFelder(p, S) {
  const B = bilder(S), l = B.lauf;
  if (!S.H || S.H.fehlt) return `<p class="hbh">Zuerst den Schritt „Grundriss“ abschließen, dann lassen sich die Bilder rechnen.</p>`;
  if (l) return `<b>${esc(STUFEN[B.stufe].name)}: Bilder werden gerechnet</b><progress class="hbbal" max="1" value="${l.anteil}" aria-label="Fortschritt"></progress><p class="hbh hblt" role="status">${laufText(l)}</p>
      <div class="hbkn"><button class="pbtn sm" data-hbk="halt"${l.stop ? " disabled" : ""}>${icon("mdi:pause")}${l.stop ? "Hält an …" : "Anhalten"}</button></div>
      <p class="hbh">Diese Seite geöffnet und den Rechner wach lassen. Fertige Bilder bleiben erhalten, solange die Visualisierung offen ist; nach dem Anhalten geht es dort weiter.</p>`;
  if (!B.stufe) B.stufe = (p._draft.hausbau.paket || {}).id ? "normal" : "schnell";
  const X = S.V ? Object.fromEntries(Object.keys(STUFEN).map((k) => [k, umfang(S.V, auftrag(p, B), k)])) : null, x = X && X[B.stufe], stand = paketStand(p), weiter = B.angefangen && B.merk.size > 0 && !B.erg;
  if (x && x.fehlt) return `<p class="hbh">${esc(x.fehlt)}</p>`;
  const wahl = Object.entries(STUFEN).map(([k, q]) => `<label class="hbst2"><input type="radio" name="hbstufe" value="${k}" data-hbb="stufe" ${k === B.stufe ? "checked" : ""}><span><b>${q.name}</b><small>${{ schnell: "zum Ausprobieren", normal: "scharf auf großen Bildschirmen", fein: "am wenigsten Rauschen" }[k]}${X ? `, ${zeitText(X[k].dauer)}` : ""}</small></span></label>`).join("");
  const lage = { da: "Das eingestellte Hauspaket passt zu diesem Haus.", alt: "Am Haus hat sich seit den letzten Bildern etwas geändert.", fremd: "Zurzeit ist ein hochgeladenes Hauspaket eingestellt. Es bleibt, bis du die neuen Bilder übernimmst.", "": "" }[stand];
  return `${B.erg ? ergebnisHTML(p, B, stand) : ""}<p class="hbh">Aus dem Modell entstehen die fertigen Bilder fürs Design „3D-Haus“: von außen, jede Etage, jeweils Tag, Abend und Nacht, dazu das Licht jedes Raums und jedes Auto. Gerechnet wird in diesem Browser, nichts verlässt dein Haus.</p>
    ${lage ? `<p class="hbh hblage">${icon(stand === "da" ? "mdi:check-circle" : "mdi:information-outline")}<span>${lage}</span></p>` : ""}
    <fieldset class="hbstw"><legend>Qualität</legend>${wahl}</fieldset>
    ${schalter(B, "wetter", "Morgen und Wetter", "außen auch Morgensonne, bedeckt, Regen und Schnee; dauert außen etwa viermal so lange")}
    ${schalter(B, "tonnen", "Mülltonnen", "stehen vor der Abfuhr vor dem Haus")}
    ${schalter(B, "nah", "Räume aus der Nähe", "je Raum vier Bilder mehr, für die Raumseiten")}
    <p class="hbh">${x ? `${x.bilder} Bilder. ` : ""}Die Zeiten gelten für einen Rechner mit guter Grafikkarte (gemessen mit einem Apple M4), sonst dauert es deutlich länger. Am Handy oder Wandpanel besser nicht starten. Der Blick von außen ist der, den du mit „Blickwinkel fürs Bild merken“ festgelegt hast.</p>
    ${B.fehler ? `<p class="hbh hblage warn">${icon("mdi:alert-outline")}<span>${esc(B.fehler)}</span></p>` : ""}
    <div class="hbkn"><button class="pbtn sm ${B.erg ? "" : "primary"}" data-hbk="start">${icon("mdi:play")}${weiter ? "Weiterrechnen" : B.erg ? "Neu rechnen" : "Bilder rechnen"}</button></div>`;
}
const laufText = (l) => `${esc(l.text)}<br>${Math.round(l.anteil * 100)} %${l.rest ? `, noch ${zeitText(l.rest / 1000)}` : ""}`;

/** Ansichten des Ergebnisses: [Schlüssel, Name, Ansicht] */
const sichten = ({ haus }, namen = {}) => [["wand", "Außen", haus.aussen.wand], ["handy", "Handy", haus.aussen.handy], ...haus.etagen.map((e) => [`e:${e.id}`, e.name, e]), ...Object.entries(haus.nah).map(([k, n]) => [`n:${k}`, namen[k] || (n.raeume[0] || {}).name || k, n])];
/** Gewählte Ansicht; Morgen und Wetter gibt es nur außen, sonst gilt der Tag */
const gezeigt = (B, L) => (L.find((x) => x[0] === B.sicht) || L[0])[2];
const zeitVon = (B, v) => (B.zeit === "morgen" && !v.bilder.morgen ? "tag" : B.zeit);
function ergebnisHTML(p, B, stand) {
  const passt = B.erg.abdruck === abdruck(p._draft), L = sichten(B.erg), v = gezeigt(B, L), zeit = zeitVon(B, v), b = (akt, v, t, an) => `<button class="pbtn sm${an ? " primary" : ""}" data-hbk="${akt}" data-v="${esc(v)}" aria-pressed="${an}">${esc(t)}</button>`, ist = B.erg.id && B.erg.id === (p._draft.hauspaket || {}).id;
  return `<div class="hberg"><b>Ergebnis ansehen</b><div class="hbkn" role="group" aria-label="Ansicht">${L.map(([k, t]) => b("sicht", k, t, k === B.sicht)).join("")}</div>
    <div class="hbkn" role="group" aria-label="Tageszeit">${ZEITEN.filter(([k]) => k !== "morgen" || v.bilder.morgen).map(([k, t]) => b("ezeit", k, t, k === zeit)).join("")}</div>
    ${v.bilder.tag_regen && zeit !== "morgen" ? `<div class="hbkn" role="group" aria-label="Wetter">${WETTER.map(([k, t]) => b("elage", k, t, k === B.lage)).join("")}</div>` : ""}
    ${(v.tonnen || []).length ? `<div class="hbkn">${b("etonnen", "", "Mülltonnen", B.raus)}</div>` : ""}
    ${passt ? "" : `<p class="hbh hblage warn">${icon("mdi:alert-outline")}<span>Das Haus hat sich seitdem geändert, diese Bilder zeigen den Stand davor.</span></p>`}
    ${ist ? `<p class="hbh hblage">${icon("mdi:check-circle")}<span>Übernommen. Mit „Speichern“ gilt das neue Hauspaket; Räume, Rollos und Autos ordnest du im Abschnitt „Hauspaket“ zu.</span></p>` : stand === "fremd" ? '<p class="hbh">Übernehmen ersetzt das hochgeladene Hauspaket. Hebe dessen ZIP-Datei auf, falls du zurück möchtest.</p>' : ""}
    <div class="hbkn">${ist ? `<button class="pbtn sm" data-act="s-go" data-tab="raeume" data-sk="hauspaket">${icon("mdi:home-export-outline")}Zum Hauspaket</button>` : `<button class="pbtn sm primary" data-hbk="nimm"${B.laedt ? " disabled" : ""}>${icon("mdi:check")}${B.laedt ? "Übernimmt …" : "Als Hauspaket übernehmen"}</button>`}<button class="pbtn sm" data-hbk="zip">${icon("mdi:download")}ZIP speichern</button></div></div>`;
}

/** Laufendes bzw. gewähltes Bild über der Vorschau; ohne Ergebnis bleibt das 3D-Modell zu sehen */
function leinwandZeigen(S, el) {
  const B = bilder(S), c = el.querySelector(".hbrc"), an = S.tab === "bilder" && (B.lauf || B.erg);
  c.hidden = !an;
  if (an && !B.lauf) zeigeErgebnis(B, c).catch((err) => console.warn("Hausbaukasten:", err));
}
/** Ansicht wie in der Visualisierung zusammensetzen: Grundbild, Autos, Mülltonnen, abends das Licht aller Räume */
async function zeigeErgebnis(B, c) {
  const { dateien } = B.erg, v = gezeigt(B, sichten(B.erg)), zeit = zeitVon(B, v), lage = B.lage && zeit !== "morgen" ? `${zeit}_${B.lage}` : zeit, nr = (B.nr = (B.nr || 0) + 1), lies = (b) => createImageBitmap(dateien.get(bildZu(b, lage)));
  const E = [[null, await lies(v.bilder)]];
  for (const { ebene } of [...(v.autos || []), ...((B.raus && v.tonnen) || [])]) if (ebene) E.push([ebene, await lies(ebene.bilder)]);
  if (zeit === "abend") for (const r of v.raeume) if (r.licht) E.push([r.licht, await lies(r.licht.bilder), "screen"]);
  if (nr !== B.nr || B.lauf) return;
  const g = c.getContext("2d"), k = E[0][1].width / v.w;
  c.width = E[0][1].width; c.height = E[0][1].height;
  for (const [o, i, art] of E) { g.globalCompositeOperation = art || "source-over"; if (o) g.drawImage(i, o.x * k, o.y * k, o.w * k, o.h * k); else g.drawImage(i, 0, 0); i.close(); }
  c._nr = nr;  // fertig gezeichnet (darauf warten die Bedienprüfungen)
}

/** Rechnen starten bzw. fortsetzen. Die Vorschau gibt ihren Grafikspeicher so lange frei. */
async function starte(p, S, ed) {
  const B = bilder(S);
  if (B.lauf) return;
  const l = B.lauf = { text: "Wird vorbereitet …", anteil: 0, rest: null, stop: false }, q = auftrag(p, B), jetzt = () => performance.now();
  let gesehen = jetzt(), wach = null;
  // Wer die Einstellungen verlässt, hält die Rechnung an; ein Neuaufbau der Seite dauert nur einen Augenblick
  const weg = () => { if (S.el && S.el.isConnected) gesehen = jetzt(); return jetzt() - gesehen > 3000; };
  B.erg = null; B.fehler = ""; B.angefangen = true; S.gibFrei(); ed.neu();
  try { wach = await navigator.wakeLock.request("screen"); } catch { /* nur über HTTPS möglich */ }
  try {
    B.erg = await erzeuge(q, B.stufe, B.merk, {
      abbruch: () => l.stop || weg(),
      zeige: (bild) => { const c = S.el && S.el.querySelector(".hbrc"); if (!c) return; c.width = bild.width; c.height = bild.height; c.getContext("2d").drawImage(bild, 0, 0); },
      stand: (s) => {
        Object.assign(l, s, { rest: s.rest || null });
        const t = S.el && S.el.querySelector(".hblt");
        if (t) { const n = laufText(l); if (t._n !== n) { t._n = n; t.innerHTML = n; } S.el.querySelector(".hbbal").value = l.anteil; }
      },
    });
    B.sicht = "wand"; B.zeit = "tag"; B.lage = ""; B.angefangen = false;
  } catch (err) {
    if (!(err instanceof Abbruch)) { console.warn("Hausbaukasten:", err); B.fehler = `Die Rechnung ist abgebrochen: ${err.message || err} Fertige Bilder sind noch da, „Weiterrechnen“ macht dort weiter.`; }
  } finally { if (wach) wach.release().catch(() => {}); B.lauf = null; }
  if (S.el && S.el.isConnected) { ed.vorschau(); ed.neu(); }
}

/** Ergebnis hochladen und in den Entwurf übernehmen */
async function nimm(p, S, ed) {
  const B = bilder(S), e = B.erg;
  if (!e || B.laedt) return;
  B.laedt = true; ed.neu();
  try {
    const id = await eigenesPaket(p, e.zip, e.raeume);
    if (id && p._draft) { e.id = id; p._draft.hausbau.paket = { id, stand: e.abdruck }; ed.geaendert(); p._toast("Hauspaket übernommen, noch speichern"); }
  } catch (err) { p._toast(`Übernehmen fehlgeschlagen: ${err.message || err}`); } finally { B.laedt = false; }
  if (S.el && S.el.isConnected) ed.neu();
}
function zipSpeichern(S) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(bilder(S).erg.zip); a.download = "hauspaket.zip"; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 60000);
}
/** Knöpfe des Schritts; true, wenn einer gemeint war */
function klick(p, S, akt, v, ed) {
  const B = bilder(S);
  switch (akt) {
    case "start": starte(p, S, ed); return true;
    case "halt": if (B.lauf) { B.lauf.stop = true; ed.neu(); } return true;
    case "sicht": B.sicht = v; ed.neu(); return true;
    case "ezeit": B.zeit = v; ed.neu(); return true;
    case "elage": B.lage = v; ed.neu(); return true;
    case "etonnen": B.raus = !B.raus; ed.neu(); return true;
    case "nimm": nimm(p, S, ed); return true;
    case "zip": zipSpeichern(S); return true;
    default: return false;
  }
}
function eingabe(S, t, ed) { const B = bilder(S); const k = t.dataset.hbb; if (k === "stufe") B.stufe = t.value; else B[k] = t.checked; B.erg = null; ed.neu(); }

const ABLAUF_CSS = `
.hbtabs .ftab{display:inline-flex;align-items:center;gap:6px}.hbtabs .ftab:disabled{opacity:.45}.hbtabs{position:relative}
.hbz{display:inline-flex}.hbz:empty{display:none}.hbz ha-icon{--mdc-icon-size:16px;color:var(--hv-ok,#5fcf8a)}.hbz[data-z=warn] ha-icon{color:var(--hv-warn,#ffb020)}
.hbnav{display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px;margin-top:16px;padding-top:12px;border-top:1px solid var(--hv-line,rgba(255,255,255,.14))}.hbnav:empty{display:none}
.hbet{display:block;margin-top:12px}.hbck{list-style:none;margin:4px 0;padding:0;font-size:14px}.hbck li{display:flex;gap:8px;align-items:flex-start;padding:3px 0;color:var(--hv-dim)}.hbck li.ok{color:inherit}.hbck ha-icon{--mdc-icon-size:18px;flex:none}.hbck .ok ha-icon{color:var(--hv-ok,#5fcf8a)}
.hbrc{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;background:#10131f}.hbrc[hidden]{display:none}
.hbstw{border:0;margin:10px 0;padding:0}.hbstw legend{padding:0;font-size:14px}.hbst2{display:flex;gap:10px;align-items:center;min-height:44px;cursor:pointer}.hbst2 b{display:block;font-weight:600;font-size:14px}.hbst2 small{color:var(--hv-dim);font-size:13px}
.hbbal{display:block;width:100%;height:8px;margin:12px 0 6px;accent-color:var(--hv-accent)}.hblt{font-variant-numeric:tabular-nums}
.hberg{border-bottom:1px solid var(--hv-line,rgba(255,255,255,.14));padding-bottom:6px;margin-bottom:12px}
.hblage{display:flex;gap:8px;align-items:flex-start}.hblage ha-icon{--mdc-icon-size:18px;flex:none}.hblage.warn ha-icon{color:var(--hv-warn,#ffb020)}
`;

export { ABLAUF_CSS, bilder, bilderFelder, eingabe, klick, leinwandZeigen, paketStand, planFelder, schritteHTML, zeigeSchritte };
