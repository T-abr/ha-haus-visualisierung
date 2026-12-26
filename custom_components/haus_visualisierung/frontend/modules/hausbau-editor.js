/* Haus Visualisierung – Hausbaukasten, Bedienung (Einstellungen → Haus → Hausbaukasten): drehbare 3D-Vorschau, Eingaben je Schritt
 * (Ablauf, Schritte „Grundriss“ und „Bilder“: hausbau-ablauf.js), Teile
 * antippen und ziehen, Foto als Vorlage unter dem Modell (Punkte setzen, Farben mit der Pipette) und auf Wunsch Auswertung durch eine KI.
 * Alles ändert nur den Entwurf der Einstellungen: `hausbau`, dazu Dachform und Fenster in `grundriss`. */

import { DOMAIN } from "./version.js";
import { DEFAULT_LAYOUT, esc, icon } from "./grundlagen.js";
import { markDirty } from "./einstellungen.js";
import { ROOFS } from "./grundriss.js";
import { edFloors } from "./grundriss-editor.js";
import { LIMITS, MAX_WINS, WIN_KINDS } from "./grundriss-masse.js";
import { abbilden, ANBAUTEN, aufWand, baueHaus, dachBei, dachForm, fensterAusFoto, fensterOrt, flaeche2, hoeheVon, loeseKamera, module, punkte, raste, startKamera, TEILE, wandTreffer } from "./hausbau-form.js";
import { anlegen, ARTEN, artOf, baueEtage, BOEDEN, innenEtagen, MOEBEL, raumBei, TREPPEN, TUER_B, tuerOrt } from "./hausbau-innen.js";
import { ABLAUF_CSS, bilder as bilderStand, bilderFelder, eingabe, klick, leinwandZeigen, planFelder, schritteHTML, zeigeSchritte } from "./hausbau-ablauf.js";
import { autoMass, ladeAnsicht } from "./hausbau-3d.js";

const FOTO_URL = `/api/${DOMAIN}/hausfoto`, UPLOAD_URL = `/api/${DOMAIN}/hausfoto_upload`;
const FOTO_PX = 2000, MAX_FOTOS = 4, MAX = { teile: 40, pv: 8, anbauten: 8, autos: 6 }, MAX_MOEBEL = 40, MAX_TUEREN = 100;
const FARBEN = [["fassade", "Fassade"], ["dach", "Dach"], ["rahmen", "Fensterrahmen"], ["tuer", "Haustür"], ["tor", "Garagentor"], ["sockel", "Sockel"]];
const FASSADEN = [["putz", "Putz"], ["klinker", "Klinker"], ["holz", "Holz"]], EINDECKUNGEN = [["ziegel", "Dachziegel"], ["platten", "Schiefer/Platten"], ["blech", "Blech"]];
const TYPEN = [["klein", "Kleinwagen"], ["kombi", "Kombi"], ["suv", "SUV"]], ANBAUDACH = [["flach", "Flachdach"], ["sattel", "Satteldach"], ["pult", "Pultdach"]];
const SEITEN = [["u", "unten im Plan"], ["r", "rechts im Plan"], ["o", "oben im Plan"], ["l", "links im Plan"]], WINKEL = { u: 0, r: 90, o: 180, l: 270 };
const REITER_VON = { teile: "dach", pv: "dach", anbauten: "anbau", autos: "autos", fenster: "haus", raum: "innen", moebel: "innen", tueren: "innen", treppen: "innen" };
const r2 = (v) => Math.round(v * 100) / 100, NF = new Intl.NumberFormat("de-DE", { maximumFractionDigits: 2 });

const zustand = (p) => (p._hb = p._hb || { tab: "haus", wahl: null, setze: "", foto: 0, modus: "punkte", farbe: "fassade", deck: 65, ki: null, kiAus: new Set(), laeuft: "", etage: "", abend: false, aus: new Set() });
/** Entwurf mit allen Feldern */
function entwurf(p) {
  const L = p._draft, S = DEFAULT_LAYOUT.hausbau;
  if (!L.hausbau) L.hausbau = structuredClone(S);
  for (const k of Object.keys(S)) if (L.hausbau[k] === undefined) L.hausbau[k] = structuredClone(S[k]);
  return L.hausbau;
}
const planOf = (p) => p._draft.grundriss || (p._draft.grundriss = structuredClone(DEFAULT_LAYOUT.grundriss));
const geaendert = (p) => { p._dirtySettings = true; markDirty(p, (k) => p._tabDirty(k)); };
/* Etagen von innen: S.E ist die gerechnete Etage, im Entwurf steht nur, was von der Automatik abweicht */
const istInnen = (p) => zustand(p).tab === "innen";
const tuerListe = (p, floor) => ((planOf(p).floors || {})[floor] || {}).doors || [];
const raumVon = (p, w) => { const E = zustand(p).E; return (E && E.id === w.floor && !E.fehlt && E.raeume.find((r) => r.key === w.key)) || null; };
/** Eintrag eines Raums im Entwurf, bei Bedarf angelegt */
function raumEintrag(p, floor, key) { const I = entwurf(p).innen, e = I.etagen[floor] || (I.etagen[floor] = {}); return e[key] || (e[key] = {}); }
/** Möbel eines Raums im Entwurf; die automatisch gestellten werden dabei übernommen, danach stellt sie nichts mehr um */
function eigeneMoebel(p, w) { const q = raumEintrag(p, w.floor, w.key), r = raumVon(p, w); if (!q.moebel) q.moebel = r ? r.moebel.map((x) => ({ ...x })) : []; return q.moebel; }
/** Gesetzte Treppe mit ihrer gezeigten Lage festhalten, bevor sie geändert wird */
function festeTreppe(p, w) {
  const d = tuerListe(p, w.floor)[w.i], E = zustand(p).E, t = d && [...E.treppen, ...E.ab].find((x) => x.i === w.i);
  if (d && d.r === undefined && t) Object.assign(d, planOrt(E, t.x, t.y), { r: t.r, b: r2(t.b), t: r2(t.t) });
  return d;
}
const planOrt = (E, x, y) => ({ x: Math.round((x * E.ppm + E.cx) * 10) / 10, y: Math.round((y * E.ppm + E.cy) * 10) / 10 });
const da = (S) => (S.tab === "innen" ? !!S.E && !S.E.fehlt : !!S.H && !S.H.fehlt);
/** Gewähltes Teil: Objekt im Entwurf oder null */
function teilVon(p, w) {
  if (!w) return null;
  if (w.art === "fenster") return (((planOf(p).floors || {})[w.floor] || {}).windows || [])[w.i] || null;
  if (w.art === "tueren" || w.art === "treppen") return tuerListe(p, w.floor)[w.i] || null;
  if (w.art === "raum") return raumVon(p, w);
  if (w.art === "moebel") { const r = raumVon(p, w); return (r && r.moebel[w.i]) || null; }
  return entwurf(p)[w.art][w.i] || null;
}
const rechne = (p) => { try { return baueHaus(p._model, p._draft, edFloors(p)); } catch (err) { console.warn("Hausbaukasten:", err); return { fehlt: "Aus diesem Grundriss lässt sich kein Haus bauen. Bitte die Räume und den Maßstab prüfen." }; } };

/* ------------------------------------------------------------------------ */
/*  Eingaben                                                                 */
/* ------------------------------------------------------------------------ */
const zeile = (t, feld, tip = "") => `<div class="srow"><span class="lbl">${t}${tip ? `<small class="st">${tip}</small>` : ""}</span>${feld}</div>`;
const zahl = (k, v, lo, hi, ph = "", einheit = "m", step = 0.05) => `<span class="hbn"><input class="inp" type="number" inputmode="decimal" data-hb="${k}" min="${lo}" max="${hi}" step="${step}" value="${v || v === 0 ? v : ""}" placeholder="${ph}">${einheit}</span>`;
const wahlfeld = (k, v, L) => `<select class="inp" data-hb="${k}">${L.map(([a, t]) => `<option value="${a}" ${a === v ? "selected" : ""}>${t}</option>`).join("")}</select>`;
const farbfeld = (k, v, t) => `<label class="hbf"><input type="color" data-hb="${k}" value="${v}"><span>${t}</span></label>`;
const schalter = (k, v, t) => `<label class="tgl"><input type="checkbox" data-hb="${k}" ${v ? "checked" : ""} aria-label="${esc(t)}"><span></span></label>`;
const knopf = (akt, v, ic, t, cls = "", an) => `<button class="pbtn sm ${cls}" data-hbk="${akt}" data-v="${esc(v)}"${an === undefined ? "" : ` aria-pressed="${an}"`}>${icon(ic)}${t}</button>`;

/** Liste gesetzter Teile zum Auswählen, darunter die Felder des gewählten */
function teileHTML(p, arten) {
  const S = zustand(p), D = entwurf(p), n = {};
  const L = arten.flatMap((art) => D[art].map((q, i) => { const t = art === "pv" ? "PV-Feld" : art === "autos" ? q.name : (art === "teile" ? TEILE : ANBAUTEN)[q.k][0]; n[t] = (n[t] || 0) + 1; return { art, i, t: art === "autos" ? t : `${t} ${n[t]}` }; }));
  if (!L.length) return "";
  const w = S.wahl, q = w && arten.includes(w.art) ? teilVon(p, w) : null;
  return `<div class="hbliste" role="group" aria-label="Gesetzt">${L.map((x) => knopf("waehle", `${x.art}|${x.i}`, x.art === "pv" ? "mdi:solar-panel" : x.art === "autos" ? "mdi:car-side" : "mdi:cube-outline", esc(x.t), q && w.art === x.art && w.i === x.i ? "primary" : "", !!(q && w.art === x.art && w.i === x.i))).join("")}</div>${q ? teilFelder(p, w, q) : ""}`;
}
function teilFelder(p, w, q) {
  const k = `teil.`, weg = knopf("weg", "", "mdi:delete-outline", "Entfernen", "danger");
  let F = "";
  if (w.art === "teile") F = zeile("Breite", zahl(`${k}b`, q.b, 0.3, 8)) + zeile(q.k === "gaube" ? "Höhe der Fensterwand" : q.k === "kamin" ? "Tiefe" : "Höhe", zahl(`${k}h`, q.h, 0.3, 4));
  else if (w.art === "pv") {
    const S = zustand(p), m = S.H && !S.H.fehlt ? module(S.H, q, entwurf(p).teile) : null, soll = q.reihen * q.spalten, ist = m ? m.orte.length : 0;
    F = zeile("Reihen übereinander", zahl(`${k}reihen`, q.reihen, 1, 12, "", "", 1)) + zeile("Module je Reihe", zahl(`${k}spalten`, q.spalten, 1, 30, "", "", 1), ist < soll ? `${ist} von ${soll} passen auf die Fläche` : `${soll} Module`) + zeile("Module quer", schalter(`${k}quer`, q.quer, "Module quer"));
  } else if (w.art === "anbauten") F = zeile("Breite", zahl(`${k}b`, q.b, 1, 20)) + zeile("Tiefe", zahl(`${k}t`, q.t, 1, 20)) + zeile("Höhe", zahl(`${k}h`, q.h, 1.8, 8)) + zeile("Dach", wahlfeld(`${k}dach`, q.dach, ANBAUDACH)) + zeile("Drehung", zahl(`${k}r`, q.r, 0, 359, "", "°", 5));
  else if (w.art === "autos") F = zeile("Name", `<input class="inp" data-hb="${k}name" maxlength="60" value="${esc(q.name)}">`) + zeile("Typ", wahlfeld(`${k}typ`, q.typ, TYPEN)) + zeile("Farbe", farbfeld(`${k}farbe`, q.farbe, "")) + zeile("Drehung", zahl(`${k}r`, q.r, 0, 359, "", "°", 5));
  else F = zeile("Art", wahlfeld(`${k}k`, q.k, WIN_KINDS)) + zeile("Breite", zahl(`${k}b`, q.b, ...LIMITS.b)) + zeile("Höhe", zahl(`${k}h`, q.h, ...LIMITS.h)) + zeile("Brüstung", zahl(`${k}u`, q.u, ...LIMITS.u));
  return `<div class="hbteil">${F}<div class="hbkn">${weg}</div></div>`;
}
const SETZEN = { fenster: "das Dachfenster", gaube: "die Gaube", kamin: "den Kamin", pv: "das PV-Feld" };

function felder(p) {
  const S = zustand(p), D = entwurf(p), G = planOf(p), { form, neigung } = dachForm(p._draft);
  if (S.tab === "plan") return planFelder(p);
  if (S.tab === "bilder") return bilderFelder(p, S);
  if (S.tab === "haus") {
    const q = S.wahl && S.wahl.art === "fenster" ? teilVon(p, S.wahl) : null;
    return zeile("Fassade", wahlfeld("fassade", D.fassade, FASSADEN)) + `<div class="hbfarben">${FARBEN.filter(([k]) => k !== "dach").map(([k, t]) => farbfeld(`farben.${k}`, D.farben[k], t)).join("")}</div>`
      + zeile("Höhe des Sockels", zahl("sockel", D.sockel, 0, 2), "Fußboden der untersten Etage über dem Gelände")
      + zeile("Dicke der Außenwand", zahl("wand", D.wand, 0, 0.8, "", "m", 0.01), "nur ohne gesetzte Außenmauern im Grundriss")
      + zeile("Umriss als Rechteck", schalter("rechteck", D.rechteck, "Umriss als Rechteck"), "falls nicht alle Räume gezeichnet sind")
      + `<p class="hbh">Fenster und Türen kommen aus dem Grundriss. Antippen wählt eins, Ziehen verschiebt es auf der Wand.</p>${q ? teilFelder(p, S.wahl, q) : ""}`;
  }
  if (S.tab === "dach") return zeile("Dachform", wahlfeld("G.dach_form", form, ROOFS.map(([k, t]) => [k, t])), "gilt auch für die 3D-Ansicht des Grundrisses")
      + (form === "flach" ? "" : zeile("Neigung", zahl("neigung", D.neigung || "", 1, 65, neigung, "°", 1))) + (form === "sattel" || form === "pult" ? zeile("First drehen", schalter("G.dach_dreh", G.dach_dreh, "First drehen")) : "")
      + (form === "pult" ? zeile("Hohe Seite tauschen", schalter("pult_um", D.pult_um, "Hohe Seite tauschen")) : "")
      + zeile("Höhe der Traufe", zahl("traufe", D.traufe || "", 1, 20, S.H && S.H.traufe ? r2(S.H.traufe) : ""), "über dem Gelände; leer = über der obersten Etage") + zeile("Dachüberstand", zahl("ueberstand", D.ueberstand, 0, 2))
      + zeile("Eindeckung", wahlfeld("eindeckung", D.eindeckung, EINDECKUNGEN)) + `<div class="hbfarben">${farbfeld("farben.dach", D.farben.dach, "Dach")}</div>`
      + `<div class="hbkn">${[["fenster", "mdi:window-closed-variant", "Dachfenster"], ["gaube", "mdi:home-variant-outline", "Gaube"], ["kamin", "mdi:fireplace", "Kamin"], ["pv", "mdi:solar-panel", "PV-Feld"]].map(([k, ic, t]) => knopf("setze", k, S.setze === k ? "mdi:cursor-default-click" : ic, t, S.setze === k ? "primary" : "", S.setze === k)).join("")}</div>${teileHTML(p, ["teile", "pv"])}`;
  if (S.tab === "anbau") return `<div class="hbkn">${Object.entries(ANBAUTEN).map(([k, [t]]) => knopf("anbau", k, "mdi:plus", t)).join("")}</div><p class="hbh">Ziehen verschiebt, nah an der Wand rastet der Anbau bündig ein.</p>${teileHTML(p, ["anbauten"])}`;
  if (S.tab === "garten") return zeile("Straße", wahlfeld("umgebung.strasse", D.umgebung.strasse, SEITEN)) + [["weg", "Wege und Einfahrt"], ["baeume", "Bäume"], ["hecke", "Hecke"], ["nachbarn", "Nachbarhäuser"]].map(([k, t]) => zeile(t, schalter(`umgebung.${k}`, D.umgebung[k], t))).join("");
  if (S.tab === "innen") return innenFelder(p);
  if (S.tab === "autos") return `<div class="hbkn">${knopf("auto", "", "mdi:plus", "Auto")}</div><p class="hbh">Autos werden im Hauspaket eine eigene Ebene und sind nur zu sehen, wenn sie da sind.</p>${teileHTML(p, ["autos"])}`;
  return fotoFelder(p);
}

/* ------------------------------------------------------------------------ */
/*  Etagen von innen                                                         */
/* ------------------------------------------------------------------------ */
const moebelName = (q) => (MOEBEL[q.k] || [q.k])[0];
function innenFelder(p) {
  const S = zustand(p), E = S.E, F = innenEtagen(p._draft, edFloors(p)), w = S.wahl, r = w && raumVon(p, w), q = w && teilVon(p, w);
  const kopf = `<div class="hbkn" role="group" aria-label="Etage">${F.map(({ f }) => knopf("etage", f.id, "mdi:layers-outline", esc(f.name), f.id === S.etage ? "primary" : "", f.id === S.etage)).join("")}</div>`;
  if (!E || E.fehlt) return kopf;
  const licht = `<div class="hbkn" role="group" aria-label="Licht">${knopf("zeit", "", "mdi:white-balance-sunny", "Tag", S.abend ? "" : "primary", !S.abend)}${knopf("zeit", "1", "mdi:lightbulb-on-outline", "Abend", S.abend ? "primary" : "", S.abend)}${S.abend ? knopf("alleaus", "", "mdi:lightbulb-group-outline", S.aus.size ? "Alle an" : "Alle aus") : ""}</div>`;
  const zurueck = (t) => `<div class="hbkn">${knopf("waehle", "", "mdi:arrow-left", t)}</div>`;
  let R;
  if (r && w.art === "moebel" && q) {
    R = `<div class="hbkn">${knopf("waehle", `raum||${w.key}`, "mdi:arrow-left", esc(r.name))}</div><b>${moebelName(q)}</b>${zeile("Breite", zahl("teil.b", q.b, 0.3, 6))}${zeile("Tiefe", zahl("teil.t", q.t, 0.3, 6))}${zeile("Drehung", zahl("teil.r", q.r, 0, 359, "", "°", 5))}
      <div class="hbkn">${knopf("dreh", "", "mdi:rotate-right", "Um 90° drehen")}${knopf("weg", "", "mdi:delete-outline", "Entfernen", "danger")}</div>`;
  } else if (r) {
    const an = !S.aus.has(r.key), eintrag = ((entwurf(p).innen.etagen[S.etage] || {})[r.key]) || {};
    R = `${zurueck("Alle Räume")}<b>${esc(r.name)}</b>${zeile("Raumart", wahlfeld("raum.art", eintrag.art || "", [["", `Automatisch (${artOf(r.art0)[1]})`], ...ARTEN]), "bestimmt Möbel und Boden")}${zeile("Boden", wahlfeld("raum.boden", eintrag.boden || "", [["", `Üblich (${BOEDEN.find((b) => b[0] === artOf(r.art)[2])[1]})`], ...BOEDEN]))}
      ${S.abend ? zeile("Licht", schalter("raumlicht", an, "Licht")) : ""}
      ${r.moebel.length ? `<div class="hbliste" role="group" aria-label="Möbel">${r.moebel.map((x, i) => knopf("waehle", `moebel|${i}|${r.key}`, "mdi:sofa-outline", moebelName(x))).join("")}</div>` : ""}
      ${zeile("Dazustellen", `<select class="inp" data-hb="neu" aria-label="Möbel dazustellen"><option value="">wählen …</option>${Object.entries(MOEBEL).map(([k, [t]]) => `<option value="${k}">${t}</option>`).join("")}</select>`)}
      ${r.eigen ? `<div class="hbkn">${knopf("auto-moebel", "", "mdi:auto-fix", "Automatisch einrichten")}</div>` : ""}`;
  } else if (q && w.art === "tueren") {
    const t = E.tueren.find((x) => x.i === w.i) || {};
    R = `${zurueck("Alle Räume")}<b>Tür</b>${zeile("Breite", zahl("teil.b", q.b || TUER_B, 0.4, 12), t.b && t.b < (q.b || TUER_B) - 0.01 ? `auf dieser Wand passen ${NF.format(t.b)} m` : "")}${zeile("Offener Durchgang", schalter("teil.o", q.o, "Offener Durchgang"), "ohne Türblatt, z. B. zwischen Wohnen und Essen")}
      <div class="hbkn">${q.o ? "" : knopf("anschlag", "", "mdi:door-open", "Anschlag wechseln")}${knopf("weg", "", "mdi:delete-outline", "Entfernen", "danger")}</div>`;
  } else if (q && w.art === "treppen") {
    const t = [...E.treppen, ...E.ab].find((x) => x.i === w.i) || q;
    R = `${zurueck("Alle Räume")}<b>Treppe</b>${zeile("Form", wahlfeld("teil.f", t.f || "gerade", Object.entries(TREPPEN).map(([k, [n]]) => [k, n])))}${t.f === "wendel" ? zeile("Durchmesser", zahl("teil.b", r2(t.b), 1.2, 4)) : zeile("Breite", zahl("teil.b", r2(t.b), 0.6, 5)) + zeile("Länge", zahl("teil.t", r2(t.t), 1, 8))}${zeile("Drehung", zahl("teil.r", t.r, 0, 359, "", "°", 5))}
      <div class="hbkn">${knopf("dreh", "", "mdi:rotate-right", "Um 90° drehen")}${knopf("weg", "", "mdi:delete-outline", "Entfernen", "danger")}</div>`;
  } else {
    R = `<p class="hbh">Räume, Fenster und Treppen kommen aus dem Grundriss, die Möbel stellt der Baukasten nach der Raumart auf. Raum, Möbel, Tür oder Treppe antippen zum Ändern, Möbel ziehen zum Umstellen.</p>
      <div class="hbliste" role="group" aria-label="Räume">${E.raeume.map((x) => knopf("waehle", `raum||${x.key}`, "mdi:floor-plan", esc(x.name))).join("")}</div>
      <div class="hbkn">${knopf("setze", "tuer", S.setze === "tuer" ? "mdi:cursor-default-click" : "mdi:door", "Tür setzen", S.setze === "tuer" ? "primary" : "", S.setze === "tuer")}</div>${E.oben ? "" : '<p class="hbh">Eine Treppe setzt im Abschnitt „Grundriss“ das Werkzeug „Türen“. Auf der Etage darüber erscheint sie von selbst.</p>'}`;
  }
  return `${kopf}${licht}${R}`;
}
/** Wert eines Möbels übernehmen; runde und quadratische bleiben es */
function moebelTeil(p, w, k, v) { const q = teilVon(p, w); if (k === "b" && ["pflanze", "kessel"].includes(q.k)) eigeneMoebel(p, w)[w.i].t = v; return v; }
/** Neues Möbel in die Mitte des Raums stellen */
function neuesMoebel(p, k) {
  const S = zustand(p), w = S.wahl, r = w && raumVon(p, w);
  if (!r || !MOEBEL[k]) return;
  const L = eigeneMoebel(p, w), [, b, t] = MOEBEL[k];
  if (L.length >= MAX_MOEBEL) { p._toast(`Höchstens ${MAX_MOEBEL} Möbel je Raum`); return; }
  L.push({ k, x: r2(r.mitte[0]), y: r2(r.mitte[1]), b, t, r: 0 });
  S.wahl = { art: "moebel", floor: w.floor, key: w.key, i: L.length - 1 };
}
/** Nach dem Ziehen gehört ein Möbel zu dem Raum, in dem es steht */
function umziehen(p) {
  const S = zustand(p), w = S.wahl, q = w && w.art === "moebel" && teilVon(p, w), r = q && raumBei(S.E, q.x, q.y);
  if (!r || r.key === w.key) return;
  const L = eigeneMoebel(p, w), N = eigeneMoebel(p, { ...w, key: r.key });
  if (N.length >= MAX_MOEBEL) return;
  N.push(...L.splice(w.i, 1)); S.wahl = { ...w, key: r.key, i: N.length - 1 };
}

/* ------------------------------------------------------------------------ */
/*  Foto als Vorlage, KI                                                     */
/* ------------------------------------------------------------------------ */
const bilder = new Map();           // Name → Versprechen eines geladenen <img>
function fotoBild(h, name) {
  if (!bilder.has(name)) {
    const v = h.fetchWithAuth(`${FOTO_URL}/${encodeURIComponent(name)}`).then((r) => { if (!r.ok) throw new Error(`Fehler ${r.status}`); return r.blob(); })
      .then((b) => new Promise((ok, err) => { const i = new Image(); i.onload = () => ok(i); i.onerror = err; i.src = URL.createObjectURL(b); }));
    v.catch(() => bilder.delete(name));
    bilder.set(name, v);
  }
  return bilder.get(name);
}
/** Foto verkleinern und neu speichern; dabei fallen Aufnahmeort und andere Angaben der Kamera weg */
async function verkleinern(datei) {
  const b = await createImageBitmap(datei, { imageOrientation: "from-image" }), k = Math.min(1, FOTO_PX / Math.max(b.width, b.height)), c = document.createElement("canvas");
  c.width = Math.round(b.width * k); c.height = Math.round(b.height * k); c.getContext("2d").drawImage(b, 0, 0, c.width, c.height);
  return new Promise((ok, err) => c.toBlob((x) => (x ? ok(x) : err(new Error("Bild nicht lesbar"))), "image/jpeg", 0.88));
}
async function ladeHoch(p, el, dateien) {
  const S = zustand(p), D = entwurf(p);
  for (const d of [...dateien].slice(0, MAX_FOTOS - D.fotos.length)) {
    try {
      const body = await verkleinern(d).catch(() => { throw new Error("Bild nicht lesbar, bitte als JPG, PNG oder WebP"); });
      const r = await p._hass.fetchWithAuth(UPLOAD_URL, { method: "POST", body, headers: { "Content-Type": "image/jpeg" } }), res = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(res.message || `Fehler ${r.status}`);
      if (!p._draft || p._draft.hausbau !== D) return;
      if (!D.fotos.some((f) => f.img === res.name)) D.fotos.push({ img: res.name, w: res.w, h: res.h, pts: {} });
      S.foto = D.fotos.findIndex((f) => f.img === res.name); S.modus = "punkte"; geaendert(p);
    } catch (err) { p._toast(`Hochladen fehlgeschlagen: ${err.message || err}`); }
  }
  if (el.isConnected) alles(p, el);
}
const fotoJetzt = (p) => { const S = zustand(p), F = entwurf(p).fotos; return S.tab === "foto" ? F[Math.min(S.foto, F.length - 1)] || null : null; };
const kamera = (p, f) => f.cam || startKamera(zustand(p).H, entwurf(p).umgebung.strasse, f.w / f.h);
/** Merkpunkte, die von der Kamera aus zu sehen sein können, und alle gesetzten */
function sichtbar(p, f) {
  const H = zustand(p).H, cam = kamera(p, f), U = H.etagen[H.etagen.length - 1].umrisse[0], n = U.length;
  const vorn = (i) => { const a = U[i], b = U[(i + 1) % n]; return (cam[0] - a[0]) * (b[1] - a[1]) + (cam[2] - a[1]) * (a[0] - b[0]) > 0; };
  return punkte(H).filter((q) => f.pts[q.k] || q.k[0] === "f" || vorn(Number(q.k.slice(1))) || vorn((Number(q.k.slice(1)) + n - 1) % n));
}
function loese(p, f, mass, schnell) {
  const S = zustand(p), D = entwurf(p), P = punkte(S.H), pts = f.pts, n = P.filter((q) => pts[q.k]).length;
  if (!n) { delete f.cam; return null; }
  // Beim Ziehen nur von der letzten Lage aus weiterrechnen, beim Loslassen alle Richtungen probieren
  const r = loeseKamera(S.H, P, pts, f.w / f.h, schnell || n < 4 || mass ? kamera(p, f) : null, mass) || null;
  if (!r) return null;
  f.cam = r.cam.map((v) => Math.round(v * 1e5) / 1e5);
  if (mass) { D.traufe = r2(r.traufe); if (S.H.form !== "flach") D.neigung = Math.round(Math.max(1, Math.min(65, r.neigung)) * 10) / 10; }
  return r;
}
/** Mittlere Abweichung der gesetzten Punkte in Prozent der Bildhöhe */
function abweichung(p, f) {
  const H = zustand(p).H, L = punkte(H).filter((q) => f.pts[q.k]);
  if (!L.length || !f.cam) return null;
  return 100 * Math.sqrt(L.reduce((s, q) => { const [x, y] = abbilden(f.cam, f.w / f.h, q.x, hoeheVon(q, H.traufe, H.t), q.z), [a, b] = f.pts[q.k]; return s + (((x - a / 1000) * f.w) / f.h) ** 2 + (y - b / 1000) ** 2; }, 0) / L.length);
}
const kiEntitaeten = (h) => Object.keys(h.states).filter((e) => e.startsWith("ai_task.") && (Number(h.states[e].attributes.supported_features) & 3) === 3).sort();

function fotoFelder(p) {
  const S = zustand(p), D = entwurf(p), f = fotoJetzt(p), n = f ? Object.keys(f.pts).length : 0, a = f && S.H && !S.H.fehlt ? abweichung(p, f) : null;
  const up = D.fotos.length < MAX_FOTOS ? `<label class="pbtn sm hbup">${icon("mdi:upload")}Foto hochladen<input type="file" class="sr" accept="image/*" multiple data-hb="datei"></label>` : "";
  const kopf = `<div class="hbkn">${D.fotos.map((_, i) => knopf("foto", i, "mdi:image-outline", `Foto ${i + 1}`, D.fotos[i] === f ? "primary" : "", D.fotos[i] === f)).join("")}${up}</div>`;
  if (!f) return `${kopf}<p class="hbh">Dieser Schritt ist freiwillig. Ein Foto des Hauses liegt dann unter dem Modell, damit du Dach, Fenster und Farben daran ausrichten kannst. Am besten schräg von vorn, sodass zwei Hausseiten zu sehen sind. Fotos bleiben in deinem Home Assistant, der Aufnahmeort wird vor dem Hochladen entfernt.</p>`;
  const M = [["punkte", "mdi:vector-point", "Punkte"], ["teile", "mdi:cursor-move", "Teile ziehen"], ["pipette", "mdi:eyedropper", "Pipette"]].map(([k, ic, t]) => knopf("modus", k, ic, t, S.modus === k ? "primary" : "", S.modus === k)).join("");
  let R = "";
  if (S.modus === "punkte") R = `<p class="hbh">Die Punkte am Modell auf dieselben Stellen im Foto ziehen, mindestens vier an zwei Hausseiten. Antippen bestätigt einen Punkt, der schon passt, und löst einen gesetzten wieder.</p>
      ${zeile("Gesetzt", `<b>${n}</b>`, a === null ? "" : `Abweichung ${NF.format(Math.round(a * 10) / 10)} % der Bildhöhe`)}
      <div class="hbkn"><button class="pbtn sm" data-hbk="mass"${n >= 5 ? "" : " disabled"}>${icon("mdi:auto-fix")}Traufe${S.H && S.H.form !== "flach" ? " und Neigung" : ""} aus dem Foto</button>${n ? knopf("lose", "", "mdi:restart", "Punkte lösen") : ""}</div>${n >= 5 ? "" : '<p class="hbh">Traufe und Neigung lassen sich ab fünf Punkten bestimmen, darunter ein Ende vom First.</p>'}`;
  else if (S.modus === "pipette") R = `<p class="hbh">Farbe wählen, dann die Stelle im Foto antippen. Schatten vermeiden.</p><div class="hbkn">${FARBEN.map(([k, t]) => `<button class="pbtn sm${S.farbe === k ? " primary" : ""}" data-hbk="farbe" data-v="${k}" aria-pressed="${S.farbe === k}"><i class="hbp" style="background:${D.farben[k]}"></i>${t}</button>`).join("")}</div>`;
  else { const w = S.wahl, q = teilVon(p, w); R = `<p class="hbh">Fenster, Dachfenster, Gauben, Module und Anbauten antippen und an ihren Platz im Foto ziehen.</p>${q ? teilFelder(p, w, q) : ""}`; }
  return `${kopf}<div class="hbkn" role="group" aria-label="Werkzeug">${M}</div>${zeile("Deckkraft des Modells", `<input type="range" min="0" max="100" step="5" value="${S.deck}" data-hb="deck" aria-label="Deckkraft des Modells">`)}${R}
    <div class="hbkn">${knopf("fotoweg", "", "mdi:delete-outline", "Foto entfernen", "danger")}</div>${kiHTML(p)}`;
}
function kiHTML(p) {
  const S = zustand(p), E = kiEntitaeten(p._hass), D = entwurf(p);
  if (!E.length) return `<div class="hbki"><b>Auswertung durch eine KI (freiwillig)</b><p class="hbh">Dafür braucht Home Assistant einen KI-Dienst mit „AI Task“, der Bilder versteht. Zurzeit ist keiner eingerichtet; alles lässt sich auch von Hand angeben.</p></div>`;
  if (!E.includes(S.kiE)) S.kiE = E[0];
  return `<div class="hbki"><b>Auswertung durch eine KI (freiwillig)</b><p class="hbh">Schickt ${D.fotos.length === 1 ? "das Foto" : `alle ${D.fotos.length} Fotos`} an den gewählten Dienst. Bei einem Cloud-Anbieter verlassen die Fotos dabei dein Haus. Das Ergebnis ist ein Vorschlag, übernommen wird nur, was du auswählst.</p>
    <div class="hbkn"><select class="inp" data-hb="kiE" aria-label="KI-Dienst">${E.map((e) => `<option value="${e}" ${e === S.kiE ? "selected" : ""}>${esc(p._hass.states[e].attributes.friendly_name || e)}</option>`).join("")}</select>
    <button class="pbtn sm" data-hbk="ki"${S.laeuft ? " disabled" : ""}>${icon("mdi:creation-outline")}${S.laeuft ? "Wertet aus …" : "Fotos senden und auswerten"}</button></div>${S.ki ? kiVorschlag(p) : ""}</div>`;
}
/** Vorschläge der KI als Liste [Schlüssel, Text, übernehmen()] */
function kiListe(p) {
  const S = zustand(p), D = entwurf(p), G = planOf(p), k = S.ki, H = S.H, L = [], name = (A, v) => (A.find((x) => x[0] === v) || ["", v])[1];
  const richtung = { vorn: 0, rechts: 90, hinten: 180, links: 270 }, zu = (s) => { const w = ((WINKEL[D.umgebung.strasse] + richtung[s]) * Math.PI) / 180; return [Math.sin(w), Math.cos(w)]; };
  if (k.dachform) L.push(["dachform", `Dachform: ${name(ROOFS, k.dachform)}`, () => { G.dach_form = k.dachform; }]);
  if (k.neigung && k.dachform !== "flach") L.push(["neigung", `Dachneigung: ${NF.format(k.neigung)}°`, () => { D.neigung = k.neigung; }]);
  if (k.traufe) L.push(["traufe", `Höhe der Traufe: ${NF.format(k.traufe)} m`, () => { D.traufe = k.traufe; }]);
  if (k.eindeckung) L.push(["eindeckung", `Eindeckung: ${name(EINDECKUNGEN, k.eindeckung)}`, () => { D.eindeckung = k.eindeckung; }]);
  if (k.fassade) L.push(["fassade", `Fassade: ${name(FASSADEN, k.fassade)}`, () => { D.fassade = k.fassade; }]);
  if (k.farben) L.push(["farben", `Farben: ${FARBEN.filter(([f]) => k.farben[f]).map(([f, t]) => `<i class="hbp" style="background:${k.farben[f]}"></i>${t}`).join(" ")}`, () => { Object.assign(D.farben, k.farben); }]);
  if (k.anbau && !D.anbauten.some((a) => a.k === "garage" || a.k === "carport")) L.push(["anbau", `${ANBAUTEN[k.anbau.k][0]} ${k.anbau.seite} vom Haus`, () => { D.anbauten.push(neuerAnbau(p, k.anbau.k, k.anbau.seite)); }]);
  if (k.pv && !D.pv.length) L.push(["pv", `PV-Module ${k.pv.seite}: ${k.pv.reihen} × ${k.pv.spalten}`, () => {
    // nach dem Übernehmen der Dachform neu gerechnet, damit das Feld auf der richtigen Fläche liegt
    const N = rechne(p), d = zu(k.pv.seite), F = (N.flaechen || []).map((f) => ({ f, w: -(f.a * d[0] + f.b * d[1]) / (Math.hypot(f.a, f.b) || 1), g: Math.abs(flaeche2(f.poly)) })).sort((a, b) => (b.w > 0.7) - (a.w > 0.7) || b.g - a.g)[0];
    if (F) { const P = F.f.poly, x = P.reduce((s, q) => s + q[0], 0) / P.length, y = P.reduce((s, q) => s + q[1], 0) / P.length; D.pv.push({ x: r2(x), y: r2(y), reihen: k.pv.reihen, spalten: k.pv.spalten, quer: false }); }
  }]);
  const W = k.fenster && H && !H.fehlt ? fensterAusFoto(H, S.kiFotos.map((n) => D.fotos.find((f) => f.img === n)), k.fenster) : [];
  if (W.length) L.push(["fenster", `${W.length} neue Fenster und Türen im Grundriss: ${[...new Set(W.map((w) => w.name))].map((n) => `${W.filter((w) => w.name === n).length} × ${esc(n)}`).join(", ")}`, () => { for (const w of W) { const c = G.floors[w.floor]; if ((c.windows || []).length < MAX_WINS) c.windows = [...(c.windows || []), w.win]; } }]);
  return { L, info: k.fenster && !W.length ? (S.kiFotos.some((n) => (D.fotos.find((f) => f.img === n) || {}).cam) ? `${k.fenster.length} Fenster und Türen erkannt, keine neuen gegenüber dem Grundriss.` : `${k.fenster.length} Fenster und Türen erkannt. Übernehmen geht erst, wenn im Foto die Punkte gesetzt sind.`) : "" };
}
function kiVorschlag(p) {
  const S = zustand(p), { L, info } = kiListe(p);
  if (!L.length) return `<p class="hbh">${info || "Die KI hat nichts erkannt, was sich übernehmen lässt."}</p>`;
  return `<div class="hbvor">${L.map(([k, t]) => `<label><input type="checkbox" data-hb="kiv" data-v="${k}" ${S.kiAus.has(k) ? "" : "checked"}><span>${t}</span></label>`).join("")}${info ? `<p class="hbh">${info}</p>` : ""}</div>
    <div class="hbkn">${knopf("kiok", "", "mdi:check", "Ausgewählte übernehmen", "primary")}${knopf("kino", "", "mdi:close", "Verwerfen")}</div>`;
}
async function kiFragen(p, el) {
  const S = zustand(p), fotos = entwurf(p).fotos.map((f) => f.img);
  S.laeuft = "ki"; S.ki = null; zeigeFelder(p, el);
  try { S.ki = await p._hass.callWS({ type: `${DOMAIN}/hausbau_ki`, fotos, entity_id: S.kiE }); S.kiFotos = fotos; S.kiAus = new Set(); }
  catch (err) { p._toast(`Auswertung fehlgeschlagen: ${(err && err.message) || err}`); }
  S.laeuft = "";
  if (p._draft && el.isConnected) zeigeFelder(p, el);
}

/* ------------------------------------------------------------------------ */
/*  Neue Teile                                                               */
/* ------------------------------------------------------------------------ */
/** Lage eines neuen Anbaus: neben dem Haus (rechts bzw. links von der Straße aus), Terrassendach und Anbau dahinter */
function neuerAnbau(p, k, seite) {
  const S = zustand(p), D = entwurf(p), [, b, t, h] = ANBAUTEN[k], w = (WINKEL[D.umgebung.strasse] * Math.PI) / 180, s = [Math.round(Math.sin(w)), Math.round(Math.cos(w))], q = [s[1], -s[0]];
  const B = S.H.box, ab = (d) => Math.max(B[0] * d[0], B[2] * d[0]) + Math.max(B[1] * d[1], B[3] * d[1]), minus = (d) => [-d[0], -d[1]], ort = (a, c) => ({ x: r2(s[0] * a + q[0] * c), y: r2(s[1] * a + q[1] * c) });
  if (k === "anbau" || k === "terrasse") return raste(S.H, { k, ...ort(-ab(minus(s)) - t / 2, 0), b, t, h, r: (WINKEL[D.umgebung.strasse] + 180) % 360, dach: k === "terrasse" ? "pult" : "flach" });
  // zweite Garage auf die andere Seite
  const re = seite ? seite === "rechts" : !D.anbauten.some((a) => (a.k === "garage" || a.k === "carport") && a.x * q[0] + a.y * q[1] > 0);
  return { k, ...ort(ab(s) - t / 2 - 0.5, re ? ab(q) + b / 2 : -ab(minus(q)) - b / 2), b, t, h, r: WINKEL[D.umgebung.strasse], dach: "flach" };
}
function neuesAuto(p) {
  const S = zustand(p), D = entwurf(p), w = (WINKEL[D.umgebung.strasse] * Math.PI) / 180, s = [Math.sin(w), Math.cos(w)], B = S.H.box, n = D.autos.length;
  let id = 1; while (D.autos.some((a) => a.id === `auto${id}`)) id++;
  const g = D.anbauten.filter((a) => a.k === "garage" || a.k === "carport")[n], r = g ? (g.r * Math.PI) / 180 : 0, vorn = Math.max(B[0] * s[0], B[2] * s[0]) + Math.max(B[1] * s[1], B[3] * s[1]);
  const o = g ? (g.k === "carport" ? [g.x, g.y] : [g.x + Math.sin(r) * (g.t / 2 + 3), g.y + Math.cos(r) * (g.t / 2 + 3)]) : [s[0] * (vorn + 3) + s[1] * (n * 2.6 - 3), s[1] * (vorn + 3) - s[0] * (n * 2.6 - 3)];
  return { id: `auto${id}`, name: `Auto ${id}`, typ: "kombi", farbe: ["#30507a", "#9aa1a8", "#a8322a"][n % 3], x: r2(o[0]), y: r2(o[1]), r: g ? g.r : WINKEL[D.umgebung.strasse] };
}

/* ------------------------------------------------------------------------ */
/*  Anzeige                                                                  */
/* ------------------------------------------------------------------------ */
/** Modell rechnen und zeichnen; liefert, ob es etwas zu sehen gibt */
function modell(p, el) {
  const S = zustand(p), V = S.V, innen = istInnen(p);
  if (!innen || !S.H) S.H = rechne(p);
  if (innen) {
    const F = innenEtagen(p._draft, edFloors(p));
    if (!F.some((x) => x.f.id === S.etage)) S.etage = ((F.find((x) => (x.f.level ?? 0) >= 0) || F[0] || { f: {} }).f.id) || "";
    try { S.E = baueEtage(p._model, p._draft, edFloors(p), S.etage); } catch (err) { console.warn("Hausbaukasten:", err); S.E = { fehlt: "Aus dieser Etage lässt sich keine Ansicht bauen. Bitte die Räume und den Maßstab prüfen." }; }
    if (S.wahl && !teilVon(p, S.wahl)) S.wahl = null;
  }
  const m = el.querySelector(".hbmsg"), X = innen ? S.E : S.H, warn = X.fehlt ? [X.fehlt] : X.warn;
  m.hidden = !warn.length; m.innerHTML = warn.map((t) => `<div>${icon("mdi:alert-outline")}<span>${esc(t)}</span></div>`).join("");
  el.querySelector(".hbst").classList.toggle("leer", !!X.fehlt);
  if (X.fehlt || !V) return;
  V.innen = innen; V.gewaehlt = S.wahl; if (innen) V.baueEtage(S.E, entwurf(p)); else V.baue(S.H, entwurf(p));
  zeichne(p, el);
}
function zeichne(p, el) {
  const S = zustand(p), V = S.V, f = fotoJetzt(p), st = el.querySelector(".hbst");
  if (!V || !da(S)) return;
  if (V.innen) { V.abend = S.abend; V.licht((k) => !S.aus.has(k)); const b = entwurf(p).innen.blick; if (!V.blickInnen && b && b.el) V.blickInnen = { ...V.standardInnen(), ...b }; }
  V.foto = f ? kamera(p, f) : null; V.canvas.style.opacity = f ? S.deck / 100 : 1;
  st.style.aspectRatio = f ? `${f.w}/${f.h}` : ""; st.classList.toggle("foto", !!f); st.dataset.modus = f ? S.modus : "";
  V.zeichne();
  zeigePunkte(p, el);
}
/** Merkpunkte über dem Foto; verbunden mit ihrer Stelle am Modell, solange beides auseinanderliegt */
function zeigePunkte(p, el) {
  const S = zustand(p), f = fotoJetzt(p), g = el.querySelector(".hbpk");
  if (!f || S.modus !== "punkte" || !da(S)) { g.innerHTML = ""; return; }
  const cam = kamera(p, f), ar = f.w / f.h;
  g.innerHTML = sichtbar(p, f).map((q) => {
    const [x, y, w] = abbilden(cam, ar, q.x, hoeheVon(q, S.H.traufe, S.H.t), q.z), s = f.pts[q.k], [a, b] = s ? [s[0] / 1000, s[1] / 1000] : [x, y];
    return w < 0.5 && !s ? "" : `<button class="hbpt${s ? " an" : ""}" data-pt="${q.k}" style="left:${(a * 100).toFixed(2)}%;top:${(b * 100).toFixed(2)}%" aria-label="${q.name}${s ? ", gesetzt" : ""}" title="${q.name}"></button>`;
  }).join("");
}
function zeigeFelder(p, el) {
  const S = zustand(p), f = el.querySelector(".hbfe"), a = el.getRootNode().activeElement, k = a && f.contains(a) && a.dataset.hb, art = a && f.contains(a) && a.dataset.hbb;
  f.innerHTML = felder(p);
  if (k || art) { const n = f.querySelector(k ? `[data-hb="${k}"]` : `[data-hbb="${art}"]${art === "stufe" ? ":checked" : ""}`); if (n) n.focus(); }
  zeigeSchritte(p, S, el, DEFAULT_LAYOUT.hausbau); leinwandZeigen(S, el);
  el.querySelector(".hbhin").textContent = S.setze === "tuer" ? "Wand zwischen zwei Räumen antippen" : S.setze ? `Stelle auf dem Dach antippen für ${SETZEN[S.setze]}` : S.tab === "foto" && fotoJetzt(p) ? "" : "Ziehen dreht, Mausrad oder zwei Finger zoomen, mit rechter Maustaste oder Umschalt verschieben";
  const fertig = !el.querySelector(".hbrc").hidden;
  el.querySelector(".hbbl").hidden = !!fotoJetzt(p) || fertig; el.querySelector(".hbhin").hidden = fertig;
  // Foto unter das Modell legen
  const fo = fotoJetzt(p), h = el.querySelector(".hbbild");
  h.hidden = !fo;
  if (fo && h.dataset.img !== fo.img) { h.dataset.img = fo.img; h.removeAttribute("src"); fotoBild(p._hass, fo.img).then((i) => { if (h.dataset.img === fo.img) h.src = i.src; }).catch(() => { if (h.dataset.img === fo.img) p._toast("Foto nicht gefunden, bitte neu hochladen"); }); }
}
const alles = (p, el) => { modell(p, el); zeigeFelder(p, el); zeichne(p, el); };
function waehle(p, el, w, tab = true) {
  const S = zustand(p);
  S.wahl = w; if (S.V && da(S)) S.V.waehle(w);
  if (w && tab && S.tab !== "foto") S.tab = REITER_VON[w.art];
  zeigeFelder(p, el); zeichne(p, el);
}

/** Ansicht holen (ein Grafik-Kontext je Panel) und freigeben, sobald der Abschnitt eine Weile nicht mehr zu sehen ist */
async function ansicht(p, el) {
  const S = zustand(p);
  if (bilderStand(S).lauf) { S.el = el; return; }   // die Lichtberechnung braucht die Grafikkarte
  if (!S.V) S.V = await (S.VL = S.VL || ladeAnsicht().finally(() => { S.VL = null; }));
  if (!el.isConnected) return aufraeumen(p, el);
  const c = S.V.canvas;
  c.className = "hbcv"; c.tabIndex = 0; c.setAttribute("role", "img"); c.setAttribute("aria-label", "3D-Vorschau des Hauses; Pfeiltasten drehen oder verschieben das gewählte Teil");
  el.querySelector(".hbbild").after(c);
  const b = entwurf(p).blick;
  if (!S.V.blick && b && b.d) S.V.blick = { ...b };
  S.el = el; alles(p, el); aufraeumen(p, el);
}
function aufraeumen(p, el) {
  const S = zustand(p);
  clearTimeout(S.uhr);
  S.uhr = setTimeout(() => { if (S.V && S.V.canvas.isConnected) aufraeumen(p, el); else if (S.V) { S.V.ende(); S.V = null; } }, 15000);
}

function setze(p, el, k, v) {
  const S = zustand(p), D = entwurf(p), w = S.wahl;
  let ziel = D, pfad = k.split(".");
  if (pfad[0] === "raum") {
    // leer = Automatik; dann bleibt kein Eintrag zurück
    if (!w) return;
    const q = raumEintrag(p, w.floor, w.key);
    if (v) q[pfad[1]] = v; else delete q[pfad[1]];
    geaendert(p); return;
  }
  if (w && w.art === "moebel") eigeneMoebel(p, w); else if (w && w.art === "treppen") festeTreppe(p, w);
  if (pfad[0] === "G") { ziel = planOf(p); pfad = pfad.slice(1); } else if (pfad[0] === "teil") { ziel = teilVon(p, w); pfad = pfad.slice(1); if (!ziel) return; }
  while (pfad.length > 1) ziel = ziel[pfad.shift()];
  if (pfad[0] === "o" && !v) delete ziel.o; else ziel[pfad[0]] = w && w.art === "moebel" ? moebelTeil(p, w, pfad[0], v) : v;
  // andere Form der Treppe: übliche Maße
  if (w && w.art === "treppen") { if (k === "teil.f") Object.assign(ziel, { b: TREPPEN[v][1], t: TREPPEN[v][2] }); else if (ziel.f === "wendel") ziel.t = ziel.b; }
  // andere Fensterart: übliche Maße dieser Art
  if (w && w.art === "fenster" && k === "teil.k") { const d = WIN_KINDS.find((x) => x[0] === v); Object.assign(ziel, { b: d[3], h: d[4], u: d[5] }); }
  geaendert(p);
}

function mountEditor(el, p) {
  if (el._hb) return;
  el._hb = true;
  const S = zustand(p);
  if (S.wahl && !teilVon(p, S.wahl)) S.wahl = null;
  S.setze = "";
  S.gibFrei = () => { clearTimeout(S.uhr); if (S.V) { S.V.ende(); S.V = null; } };
  const ed = { neu: () => { if (S.el) zeigeFelder(p, S.el); }, vorschau: () => ansicht(p, S.el).catch((err) => console.warn("Hausbaukasten:", err)), geaendert: () => geaendert(p) };
  S.gesehen = S.gesehen || new Set();
  el.innerHTML = `<style>${CSS}${ABLAUF_CSS}</style>${schritteHTML()}
    <div class="hbgr"><div class="hbli"><div class="hbst"><img class="hbbild" alt="" hidden><div class="hbpk"></div><div class="hbladen">3D-Vorschau lädt …</div><canvas class="hbrc" role="img" aria-label="Gerechnetes Bild" hidden></canvas></div>
      <div class="hbun"><span class="hbhin"></span><span class="hbbl">${knopf("merken", "", "mdi:camera-marker-outline", "Blickwinkel fürs Bild merken")}${knopf("standard", "", "mdi:rotate-3d-variant", "Von der Straße")}</span></div><div class="hbmsg" role="status" hidden></div></div><div><div class="hbfe"></div><div class="hbnav"></div></div></div>`;
  modell(p, el);
  if (!S.gesehen.size && S.H.fehlt) S.tab = "plan";
  zeigeFelder(p, el);
  ansicht(p, el).then(() => { const l = el.querySelector(".hbladen"); if (l) l.remove(); })
    .catch((err) => { console.warn("Hausbaukasten:", err); const l = el.querySelector(".hbladen"); if (l) l.textContent = "Dieser Browser kann die 3D-Vorschau nicht zeigen (WebGL 2 fehlt). Bitte am Rechner mit aktuellem Browser öffnen."; });
  const st = el.querySelector(".hbst");
  new ResizeObserver(() => { if (el.isConnected && S.V && S.V.canvas.parentElement === st) S.V.zeichne(); }).observe(st);

  el.addEventListener("click", (e) => {
    const b = e.target.closest("[data-hbk]");
    if (!b || !p._draft) return;
    const v = b.dataset.v, D = entwurf(p);
    if (klick(p, S, b.dataset.hbk, v, ed)) return;
    if (["anbau", "auto", "setze", "merken", "standard", "mass"].includes(b.dataset.hbk) && !da(S)) { p._toast("Zuerst den Grundriss mit Maßstab anlegen"); return; }
    const voll = (art) => { if (D[art].length < MAX[art]) return false; p._toast(`Höchstens ${MAX[art]}`); return true; };
    switch (b.dataset.hbk) {
      case "gehe": case "tab": { S.gesehen.add(S.tab); const wechsel = (S.tab === "innen") !== (v === "innen"); S.tab = v; S.setze = ""; if (S.wahl && REITER_VON[S.wahl.art] !== v && v !== "foto") { S.wahl = null; if (S.V) S.V.waehle(null); } if (wechsel) alles(p, el); else { zeigeFelder(p, el); zeichne(p, el); }
        if (b.dataset.hbk === "gehe") { const t = el.querySelector(".hbtabs .active"); t.focus({ preventScroll: true }); t.scrollIntoView({ block: "nearest", inline: "nearest" }); }
        return; }
      case "etage": S.etage = v; S.wahl = null; S.setze = ""; alles(p, el); return;
      case "zeit": S.abend = !!v; zeigeFelder(p, el); zeichne(p, el); return;
      case "alleaus": S.aus = new Set(S.aus.size ? [] : S.E.raeume.map((r) => r.key)); zeigeFelder(p, el); zeichne(p, el); return;
      case "dreh": { const w = S.wahl, q = w && (w.art === "moebel" ? eigeneMoebel(p, w)[w.i] : festeTreppe(p, w)); if (!q) return; q.r = ((q.r || 0) + 90) % 360; break; }
      case "anschlag": { const q = teilVon(p, S.wahl), t = S.E.tueren.find((x) => x.i === S.wahl.i); if (!q) return; q.s = ((t ? t.s : 0) + 1) % 4; break; }
      case "auto-moebel": delete raumEintrag(p, S.wahl.floor, S.wahl.key).moebel; break;
      case "waehle": { const [art, i, key] = v.split("|"); if (S.tab === "innen") { waehle(p, el, art ? { art, floor: S.etage, key, ...(i ? { i: Number(i) } : {}) } : null); return; } waehle(p, el, S.wahl && S.wahl.art === art && S.wahl.i === Number(i) ? null : { art, i: Number(i) }); return; }
      case "setze": S.setze = S.setze === v ? "" : v; zeigeFelder(p, el); return;
      case "anbau": if (voll("anbauten")) return; D.anbauten.push(neuerAnbau(p, v)); S.wahl = { art: "anbauten", i: D.anbauten.length - 1 }; break;
      case "auto": if (voll("autos")) return; D.autos.push(neuesAuto(p)); S.wahl = { art: "autos", i: D.autos.length - 1 }; break;
      case "weg": { const w = S.wahl, L = w && (w.art === "fenster" ? planOf(p).floors[w.floor].windows : w.art === "moebel" ? eigeneMoebel(p, w) : REITER_VON[w.art] === "innen" ? tuerListe(p, w.floor) : D[w.art]); if (L) L.splice(w.i, 1); S.wahl = w && w.art === "moebel" ? { art: "raum", floor: w.floor, key: w.key } : null; break; }
      case "standard": if (S.V) { S.V[S.V.innen ? "blickInnen" : "blick"] = null; S.V.zeichne(); } return;
      case "merken": if (!S.V) return; if (S.V.innen) D.innen.blick = Object.fromEntries(["az", "el"].map((k) => [k, Math.round(S.V.akt()[k] * 1000) / 1000])); else D.blick = Object.fromEntries(Object.entries(S.V.blick).map(([k, x]) => [k, Math.round(x * 1000) / 1000])); geaendert(p); p._toast("Blickwinkel gemerkt, noch speichern"); return;
      case "foto": S.foto = Number(v); zeigeFelder(p, el); zeichne(p, el); return;
      case "modus": S.modus = v; zeigeFelder(p, el); zeichne(p, el); return;
      case "farbe": S.farbe = v; zeigeFelder(p, el); return;
      case "lose": { const f = fotoJetzt(p); if (f) { f.pts = {}; delete f.cam; } break; }
      case "mass": { const f = fotoJetzt(p); if (!f || !loese(p, f, true)) return; break; }
      case "fotoweg": { const f = fotoJetzt(p); D.fotos = D.fotos.filter((x) => x !== f); S.foto = 0; S.ki = null; break; }
      case "ki": kiFragen(p, el); return;
      case "kino": S.ki = null; zeigeFelder(p, el); return;
      case "kiok": { const { L } = kiListe(p); L.filter(([k]) => !S.kiAus.has(k)).forEach(([, , tu]) => tu()); S.ki = null; break; }
      default: return;
    }
    geaendert(p); alles(p, el);
  });
  let plan = 0;
  const spaeter = () => { if (!plan) plan = requestAnimationFrame(() => { plan = 0; if (p._draft && el.isConnected) modell(p, el); }); };
  el.addEventListener("input", (e) => {
    const t = e.target, k = t.dataset.hb;
    if (k === "deck") { S.deck = Number(t.value); if (S.V) S.V.canvas.style.opacity = S.deck / 100; } else if (t.type === "color") { setze(p, el, k, t.value); spaeter(); }
  });
  el.addEventListener("change", (e) => {
    const t = e.target, k = t.dataset.hb;
    if (t.dataset.hbb) { eingabe(S, t, ed); return; }
    if (!k || k === "deck" || t.type === "color") return;
    if (k === "datei") { ladeHoch(p, el, t.files); return; }
    if (k === "kiE") { S.kiE = t.value; return; }
    if (k === "neu") { if (t.value) { neuesMoebel(p, t.value); geaendert(p); alles(p, el); } return; }
    if (k === "raumlicht") { S.aus[t.checked ? "delete" : "add"](S.wahl.key); zeichne(p, el); return; }
    if (k === "kiv") { S.kiAus[t.checked ? "delete" : "add"](t.dataset.v); return; }
    let v = t.type === "checkbox" ? t.checked : t.value;
    if (t.type === "number") {
      v = Number(String(t.value).replace(",", "."));
      if (t.value.trim() === "" || !Number.isFinite(v)) { if (k !== "neigung" && k !== "traufe") { zeigeFelder(p, el); return; } v = 0; } else v = r2(Math.max(Number(t.min), Math.min(Number(t.max), v)));
      if (/reihen|spalten$/.test(k)) v = Math.round(v);
    }
    if (k === "teil.name" && !v.trim()) { zeigeFelder(p, el); return; }
    setze(p, el, k, v); alles(p, el);
  });
  zeiger(p, el, st, spaeter);
}

/** Drehen, Zoomen, Antippen und Ziehen in der Vorschau und über dem Foto */
function zeiger(p, el, st, spaeter) {
  const S = zustand(p), Z = new Map(), an = () => S.V && da(S) && p._draft;
  let zug = null;
  const ort = (e) => { const b = st.getBoundingClientRect(); return [(e.clientX - b.left) / b.width, (e.clientY - b.top) / b.height]; };
  const drehe = (dx, dy, schieben) => {
    const b = S.V.akt(), k = b.d / st.clientHeight * (S.V.innen ? 0.3 : 0.6);
    if (schieben) { b.x -= Math.cos(b.az) * dx * k; b.z += Math.sin(b.az) * dx * k; b.y = Math.max(0, Math.min(15, b.y + dy * k)); } else { b.az -= dx * 0.006; b.el = Math.max(S.V.innen ? 0.7 : 0.03, Math.min(1.45, b.el + dy * 0.005)); }
    S.V.zeichne();
  };
  const zoome = (k) => { const b = S.V.akt(); b.d = Math.max(5, Math.min(S.V.innen ? 160 : 90, b.d * k)); S.V.zeichne(); };
  /** Teil beim Ziehen an die Stelle (x, y) im Bild legen */
  const ziehe = (x, y) => {
    const w = zug.wahl, q = teilVon(p, w), V = S.V;
    if (!q) return;
    if (istInnen(p)) {
      const b = V.aufBoden(x, y);
      if (!b || !zug.b0 || w.art === "raum") return;
      const ort = [zug.q0.x + b[0] - zug.b0[0], zug.q0.y + b[1] - zug.b0[1]];
      if (w.art === "tueren") { const o = tuerOrt(S.E.raeume, ...ort, q.b || TUER_B, 1.5); if (o) { Object.assign(q, planOrt(S.E, ...o.p)); spaeter(); } return; }
      if (!raumBei(S.E, ...ort)) return;
      if (w.art === "treppen") { Object.assign(festeTreppe(p, w), planOrt(S.E, ...ort)); spaeter(); return; }
      const m = eigeneMoebel(p, w)[w.i], a = anlegen(S.E, { ...m, x: ort[0], y: ort[1] });
      Object.assign(m, { x: r2(a.x), y: r2(a.y) }); V.schiebe(w, m); V.zeichne(); return;
    }
    if (w.art === "anbauten" || w.art === "autos") {
      const b = V.aufBoden(x, y);
      if (!b || !zug.b0) return;
      Object.assign(q, { x: zug.q0.x + b[0] - zug.b0[0], y: zug.q0.y + b[1] - zug.b0[1] });
      if (w.art === "anbauten") Object.assign(q, raste(S.H, q));
      q.x = r2(q.x); q.y = r2(q.y); V.schiebe(w, q); V.zeichne();
    } else if (w.art === "fenster") {
      const s = V.blickstrahl(x, y), t = wandTreffer(S.H, s), e = S.H.etagen.find((g) => g.id === w.floor), wand = t && t.e === e ? t.w : zug.wand;
      const o = aufWand(wand, s), f = fensterOrt(e, wand, o.u - (wand === zug.wand ? zug.du : 0), q.b);
      if (f) Object.assign(q, f);
      if (q.k === "fenster") q.u = Math.max(0, Math.min(LIMITS.u[1], Math.round((o.y - zug.dy - wand.y0) * 20) / 20));
      spaeter();
    } else {
      const d = V.aufDach(x, y);
      if (d && dachBei(S.H, d[0] + zug.d[0], d[1] + zug.d[1])) { q.x = r2(d[0] + zug.d[0]); q.y = r2(d[1] + zug.d[1]); spaeter(); }
    }
  };
  st.addEventListener("pointerdown", (e) => {
    if (!an() || (e.pointerType === "mouse" && e.button === 1)) return;
    const [x, y] = ort(e), f = fotoJetzt(p), pt = e.target.closest("[data-pt]");
    Z.set(e.pointerId, [e.clientX, e.clientY]);
    if (Z.size === 2) { if (zug && zug.wahl && zug.weit) fertig(); zug = f ? null : { art: "zoom" }; return; }
    try { st.setPointerCapture(e.pointerId); } catch { /* Zeiger schon weg */ }
    zug = { art: "", x: e.clientX, y: e.clientY, weit: false, schieben: e.shiftKey || e.button === 2 };
    if (pt) { zug.art = "punkt"; zug.k = pt.dataset.pt; zug.alt = f.pts[zug.k]; e.preventDefault(); return; }
    if (f && S.modus !== "teile") return;
    const t = S.setze ? null : S.V.treffer(x, y);
    if (!t || !t.wahl || zug.schieben) { zug.art = f ? "" : "drehen"; return; }
    const q = teilVon(p, t.wahl);
    Object.assign(zug, { art: "teil", wahl: t.wahl, q0: { ...q } });
    if (istInnen(p)) {
      // Auf dem Boden eines Raums dreht Ziehen die Ansicht, ein Tipp wählt ihn
      if (t.wahl.art === "raum") { zug.art = "drehen"; return; }
      const E = S.E, o = t.wahl.art === "moebel" ? q : [...E.tueren, ...E.treppen].find((g) => g.i === t.wahl.i);
      zug.q0 = { x: o.x, y: o.y }; zug.b0 = S.V.aufBoden(x, y); return;
    }
    if (t.wahl.art === "fenster") { const E = S.H.etagen.find((g) => g.id === t.wahl.floor); zug.wand = E.waende.find((w) => w.fenster.some((g) => g.i === t.wahl.i)); const g = zug.wand.fenster.find((h) => h.i === t.wahl.i), o = aufWand(zug.wand, S.V.blickstrahl(x, y)); zug.du = o.u - (g.u0 + g.u1) / 2; zug.dy = o.y - g.y0; }
    else if (t.wahl.art === "teile" || t.wahl.art === "pv") { const d = S.V.aufDach(x, y) || [q.x, q.y]; zug.d = [q.x - d[0], q.y - d[1]]; } else zug.b0 = S.V.aufBoden(x, y);
  });
  st.addEventListener("pointermove", (e) => {
    const vor = Z.get(e.pointerId);
    if (!vor || !an()) return;
    if (Z.size === 2) {
      const [a, b] = [...Z.values()], d0 = Math.hypot(a[0] - b[0], a[1] - b[1]);
      Z.set(e.pointerId, [e.clientX, e.clientY]);
      const [c, d] = [...Z.values()];
      if (zug && zug.art === "zoom") { zoome(d0 / Math.max(20, Math.hypot(c[0] - d[0], c[1] - d[1]))); drehe((e.clientX - vor[0]) / 2, (e.clientY - vor[1]) / 2, true); }
      return;
    }
    Z.set(e.pointerId, [e.clientX, e.clientY]);
    if (!zug) return;
    if (!zug.weit && Math.hypot(e.clientX - zug.x, e.clientY - zug.y) < (e.pointerType === "touch" ? 8 : 4)) return;
    if (!zug.weit) { zug.weit = true; if (zug.art === "teil") { S.wahl = zug.wahl; S.V.waehle(zug.wahl); } }
    if (zug.art === "drehen") drehe(e.clientX - vor[0], e.clientY - vor[1], zug.schieben);
    else if (zug.art === "teil") ziehe(...ort(e));
    else if (zug.art === "punkt") { const f = fotoJetzt(p), [x, y] = ort(e); f.pts[zug.k] = [x, y].map((v) => Math.round(Math.max(-0.3, Math.min(1.3, v)) * 10000) / 10); loese(p, f, false, true); zeichne(p, el); }
  });
  function fertig() { if (istInnen(p)) umziehen(p); geaendert(p); alles(p, el); }
  const los = (e) => {
    if (!Z.delete(e.pointerId) || !zug || !an()) { if (!Z.size) zug = null; return; }
    const z = zug, abbruch = e.type === "pointercancel";
    if (Z.size) return;
    zug = null;
    if (z.art === "punkt") {
      const f = fotoJetzt(p);
      if (abbruch) { if (z.alt) f.pts[z.k] = z.alt; else delete f.pts[z.k]; } else if (!z.weit) {
        // Tipp: gesetzten Punkt lösen, einen schon passenden an seiner Stelle bestätigen
        if (z.alt) delete f.pts[z.k];
        else { const q = punkte(S.H).find((x) => x.k === z.k); f.pts[z.k] = abbilden(kamera(p, f), f.w / f.h, q.x, hoeheVon(q, S.H.traufe, S.H.t), q.z).slice(0, 2).map((v) => Math.round(v * 10000) / 10); }
      }
      loese(p, f); fertig(); return;
    }
    if (z.weit) { if (z.art === "teil") fertig(); return; }
    if (abbruch || z.art === "zoom") return;
    const [x, y] = ort(e), f = fotoJetzt(p);
    if (f && S.modus === "pipette") { pipette(f, x, y); return; }
    if (S.setze === "tuer") {
      const t = S.V.treffer(x, y), o = t && tuerOrt(S.E.raeume, t.p[0], t.p[2], TUER_B), c = planOf(p).floors[S.etage];
      if (!o) { p._toast("Bitte auf eine Wand zwischen zwei Räumen tippen"); return; }
      if ((c.doors || []).length >= MAX_TUEREN) { p._toast(`Höchstens ${MAX_TUEREN} Türen und Treppen je Etage`); return; }
      c.doors = [...(c.doors || []), planOrt(S.E, ...o.p)];
      S.wahl = { art: "tueren", floor: S.etage, i: c.doors.length - 1 }; S.setze = ""; fertig(); return;
    }
    if (S.setze) {
      const d = S.V.aufDach(x, y), D = entwurf(p), art = S.setze === "pv" ? "pv" : "teile";
      if (!d) { p._toast("Bitte auf das Dach tippen"); return; }
      if (D[art].length >= MAX[art]) { p._toast(`Höchstens ${MAX[art]}`); return; }
      const [, b, h] = TEILE[S.setze] || [];
      D[art].push(art === "pv" ? { x: r2(d[0]), y: r2(d[1]), reihen: 2, spalten: 5, quer: false } : { k: S.setze, x: r2(d[0]), y: r2(d[1]), b, h });
      S.wahl = { art, i: D[art].length - 1 }; S.setze = ""; fertig(); return;
    }
    if (!f || S.modus === "teile") waehle(p, el, z.wahl || null);
  };
  st.addEventListener("pointerup", los); st.addEventListener("pointercancel", los);
  st.addEventListener("contextmenu", (e) => e.preventDefault());
  st.addEventListener("wheel", (e) => { if (!an() || fotoJetzt(p)) return; e.preventDefault(); zoome(Math.exp(Math.max(-60, Math.min(60, e.deltaY)) * 0.002)); }, { passive: false });
  st.addEventListener("keydown", (e) => {
    const r = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key], q = S.wahl && S.wahl.art !== "fenster" && REITER_VON[S.wahl.art] !== "innen" ? teilVon(p, S.wahl) : null;
    if (!r || !an() || !e.target.classList.contains("hbcv")) return;
    e.preventDefault();
    if (S.wahl && S.wahl.art === "moebel") { const m = eigeneMoebel(p, S.wahl)[S.wahl.i]; m.x = r2(m.x + r[0] * 0.05); m.y = r2(m.y + r[1] * 0.05); geaendert(p); spaeter(); } else if (q) { q.x = r2(q.x + r[0] * 0.1); q.y = r2(q.y + r[1] * 0.1); geaendert(p); spaeter(); } else if (!fotoJetzt(p)) drehe(-r[0] * 20, -r[1] * 20, e.shiftKey);
  });
  /** Mittlere Farbe um die Stelle im Foto übernehmen */
  async function pipette(f, x, y) {
    const i = await fotoBild(p._hass, f.img).catch(() => null);
    if (!i || !p._draft) return;
    const n = 9, c = document.createElement("canvas"), g = c.getContext("2d", { willReadFrequently: true }); c.width = c.height = n;
    g.drawImage(i, Math.max(0, Math.min(i.naturalWidth - n, x * i.naturalWidth - n / 2)), Math.max(0, Math.min(i.naturalHeight - n, y * i.naturalHeight - n / 2)), n, n, 0, 0, n, n);
    const d = g.getImageData(0, 0, n, n).data, s = [0, 0, 0];
    for (let k = 0; k < d.length; k += 4) for (let j = 0; j < 3; j++) s[j] += d[k + j] / (n * n);
    entwurf(p).farben[S.farbe] = `#${s.map((v) => Math.round(v).toString(16).padStart(2, "0")).join("")}`;
    fertig();
  }
}

const CSS = `
.hbgr{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:18px;margin-top:10px;align-items:start}
.hbst{position:relative;aspect-ratio:16/10;border-radius:16px;overflow:hidden;background:#bcd3ea;touch-action:none;user-select:none;-webkit-user-select:none}
.hbst.leer{display:none}.hbst.foto{background:#10131f}
.hbcv{position:absolute;inset:0;width:100%;height:100%;display:block;cursor:grab}.hbcv:active{cursor:grabbing}.hbcv:focus-visible{outline:3px solid var(--hv-accent);outline-offset:-3px}
.hbst[data-modus=pipette] .hbcv{cursor:crosshair}.hbst[data-modus=punkte] .hbcv{cursor:default}
.hbbild{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}.hbbild[hidden]{display:none}.hbbild:not([src]){visibility:hidden}
.hbpk{position:absolute;inset:0;pointer-events:none}
.hbpt{position:absolute;width:44px;height:44px;margin:-22px 0 0 -22px;padding:0;border:0;background:none;pointer-events:auto;cursor:move;touch-action:none}
.hbpt::after{content:"";position:absolute;inset:14px;border-radius:50%;border:3px solid #fff;background:rgba(20,24,40,.55);box-shadow:0 0 0 1.5px rgba(0,0,0,.55)}
.hbpt.an::after{background:#ffb020}.hbpt:focus-visible{outline:2px solid #fff;border-radius:50%}
.hbladen{position:absolute;inset:0;display:grid;place-items:center;padding:20px;text-align:center;color:#1d2740}
.hbun{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;justify-content:space-between;margin-top:8px;font-size:13px;color:var(--hv-dim)}.hbbl{display:flex;flex-wrap:wrap;gap:6px}.hbbl[hidden]{display:none}
.hbmsg{margin-top:8px;font-size:14px}.hbmsg div{display:flex;gap:8px;align-items:flex-start;margin-top:4px}.hbmsg ha-icon{color:var(--hv-warn,#ffb020);flex:none}.hbmsg[hidden]{display:none}
.hbfe .srow{gap:10px}.hbfe .inp{width:auto;min-width:0;max-width:190px}.hbn{display:inline-flex;align-items:center;gap:6px;color:var(--hv-dim);font-size:13px}.hbn .inp{width:92px}
.hbfarben{display:flex;flex-wrap:wrap;gap:10px 16px;padding:10px 0}.hbf{display:inline-flex;align-items:center;gap:8px;font-size:14px;cursor:pointer}.hbf input{width:40px;height:32px;padding:2px;border:1px solid var(--hv-line,rgba(255,255,255,.25));border-radius:8px;background:none;cursor:pointer}
.hbkn,.hbliste{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}.hbteil{border-top:1px solid var(--hv-line,rgba(255,255,255,.14));padding-top:4px}
.hbh{font-size:13px;color:var(--hv-dim);margin:8px 0;line-height:1.45}.hbup{cursor:pointer}.hbup:focus-within{outline:2px solid var(--hv-accent);outline-offset:2px}
.hbp{display:inline-block;width:14px;height:14px;border-radius:4px;border:1px solid rgba(255,255,255,.4);vertical-align:-2px;margin-right:5px}
.hbki{border-top:1px solid var(--hv-line,rgba(255,255,255,.14));margin-top:12px;padding-top:12px}.hbki b{font-weight:600}.hbvor label{display:flex;gap:8px;align-items:flex-start;padding:5px 0;font-size:14px;cursor:pointer}
@container (max-width:860px){.hbgr{grid-template-columns:minmax(0,1fr)}}
.hbed{container-type:inline-size}
`;

export { mountEditor };
