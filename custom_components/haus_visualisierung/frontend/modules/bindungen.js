/* Haus Visualisierung – Tabelle der Bindungen: welcher Aktualisierer auf welche Entitäten hört (data-u). */

import { MODE_ICON, MODE_NAME, setIcon, setText, UPD } from "./grundlagen.js";
import { chipWatch, updateChip, updateFloor, updateFocus, updateGroupCount, updateHero, updateKChip, updateKpi, updatePerson, updateRoof, updateRoom, updateSatz, updateSecSum, updateTile, updateWeather } from "./aktualisierer.js";
import { alertWatch, curMode, navBadge, updateAlerts } from "./warnungen.js";
import { updateTrend } from "./verlauf.js";
import { updateWeck, updateWeckFav } from "./aufwachen.js";
import { updateLadeMonate, updateLadeplan } from "./ladeplan.js";
import { techWatch, updateHeat, updateWallbox } from "./technik.js";
import { climRooms, humRooms, outdoorTempId, updateClimTrend, updateSpark } from "./klima.js";
import { shadeWatch, updateShade } from "./wetter.js";
import { fcastWatch, updateFcast } from "./prognose.js";
import { applWatch, updateAppl } from "./geraete.js";
import { energyIds, energyWatch, updateEnDay, updateEnergy, updateEnPriceCard, updateEnTrend } from "./energie.js";
import { priceWatch, updateWbPrice } from "./strompreis.js";
import { termWatch, updateTermin } from "./termine.js";
import { lsWatch, updateCard as updateLsCard, updateHead as updateLsHead, updateList } from "./listen.js";
import { ES_UPD } from "./essen.js";
import { RI_UPD } from "./rezeptideen.js";
import { updatePost } from "./briefkasten.js";
import { updateSim } from "./anwesenheit.js";
import { updateVerkehr } from "./verkehr.js";
import { anWatch, updateAnlage } from "./alarmanlage.js";
import { sgWatch, updateSauger } from "./saugroboter.js";
import { msAllWatch, msWatch, playerWatch, updateCard as updateMsCard, updateCount as updateMsCount, updateFloorMs, updateStage as updateMsStage, updateFavs as updateMsFavs, updateHead as updateMsHead, updatePlayer as updateMsPlayer } from "./musik.js";
import { updateRback } from "./rueckblick.js";
import { updateZl } from "./zeitleiste.js";
import { headerOf } from "./solar.js";
import { autoWatch, updateAuto, updateAutoSum } from "./automationen.js";
import { updateWater, waterWatch } from "./wasser.js";
import { updateEw } from "./grundlast.js";
import { updateVent, updateVentSide, ventWatch } from "./lueftung.js";
import { airWatch, updateAirCard } from "./luft.js";
import { heatSideWatch, updateHeatSide } from "./heizung.js";
import { updateWt, wtWatch } from "./wartung.js";
import { updateHa } from "./heizanalyse.js";
import { updateOrt } from "./standorte.js";
import { camWatch, updateKam } from "./kameras.js";
import { updateRegler } from "./design.js";
import { buehneWatch, updateBuehne, updateRaumSchild } from "./buehne.js";
import { DF_UPD } from "./design-fachseiten.js";
import { DN_ALLTAG_UPD } from "./design-alltag.js";
import { DN_HAUS_UPD } from "./design-haus.js";
import { DH_UPD } from "./design-heute.js";
import { DE_UPD } from "./design-raeume.js";
import { DN_RAUM_UPD } from "./design-raum.js";
import { DR_UPD } from "./design-rollos.js";
import { NF_UPD } from "./design-notfall.js";
import { DP_UPD } from "./design-personen.js";
import { AM_HAUS, blick, DT_UPD } from "./design-tag.js";
import { DZ_UPD, updateModusFeld, updateWarnPille } from "./design-seiten.js";
import { mountHausbau } from "./hausbau.js";
import { mountHauspaket } from "./hauspaket.js";
import { gpWatch, mountEditor, pvRoofWatch, updateAlarmBanner, updatePlan, updatePvRoof, updateTime } from "./grundriss.js";

Object.assign(UPD, {
  // Neues Design: Bühne mit Bild und Schildern (buehne.js), Karten der Seiten (design-seiten.js)
  ...ES_UPD,
  ...RI_UPD,
  ...DZ_UPD,
  ...DE_UPD,
  ...DH_UPD,
  ...DP_UPD,
  ...DF_UPD,
  ...DR_UPD,
  ...DT_UPD,
  ...NF_UPD,
  ...DN_RAUM_UPD,
  ...DN_ALLTAG_UPD,
  ...DN_HAUS_UPD,
  dzst: { watch: buehneWatch, run: updateBuehne },
  dzraum: { watch: (el, c) => { const a = c._model.areas.get(el.dataset.area); return a ? [...a.lights, ...a.contacts, a.tempId].filter(Boolean) : []; }, run: updateRaumSchild },
  dzwarn: { watch: (el, c) => alertWatch(c._model, c._layout), run: updateWarnPille },
  dzmodus: { watch: (el, c) => [...alertWatch(c._model, c._layout), ...Object.keys(c._hass.states).filter((e) => e.startsWith("person."))], run: updateModusFeld },
  alerts: { watch: (el, c) => alertWatch(c._model, c._layout), run: updateAlerts },
  // Hauptventil dazu: „Hauptventil schließen“ verschwindet, sobald es zu ist
  alarmpage: { watch: (el, c) => [...alertWatch(c._model, c._layout), ...(c._model.water && c._model.water.valve ? [c._model.water.valve] : [])], run: (el, c) => c._renderAlarmPage(el) },
  navbadge: { watch: (el, c) => alertWatch(c._model, c._layout), run: navBadge },
  hmode: { watch: () => [], run: (el) => { const md = curMode(); el.dataset.mode = md; setIcon(el, "ha-icon", MODE_ICON[md]); setText(el, ".hml", MODE_NAME[md]); el.title = `Hausmodus: ${MODE_NAME[md]}`; } },
  kchip: { watch: chipWatch, run: updateKChip },
  kpi: { watch: chipWatch, run: updateKpi },
  hsatz: { watch: (el, c) => [...c._model.agg.lights, ...c._model.agg.covers, ...c._model.agg.climates, ...c._model.agg.temps], run: updateSatz },
  focus: { watch: (el, c) => [...c._model.visibleAreas.flatMap((a) => a.watch), ...alertWatch(c._model, c._layout)], run: updateFocus },
  secsum: { watch: (el, c) => [...c._model.agg.contacts, ...c._model.agg.safety], run: updateSecSum },
  tile: { watch: (el) => [el.dataset.eid], run: updateTile },
  room: { watch: (el, c) => (c._model.areas.get(el.dataset.area) || { watch: [] }).watch, run: updateRoom },
  hero: { watch: (el, c) => (c._model.areas.get(el.dataset.area) || { watch: [] }).watch, run: updateHero },
  floor: { watch: (el, c) => (c._model.floors.find((f) => f.id === el.dataset.floor) || { watch: [] }).watch, run: updateFloor },
  chip: { watch: chipWatch, run: updateChip },
  roof: { watch: (el, c) => [...Object.values(headerOf(c._hass, c._layout)).filter((e) => typeof e === "string" && e), ...(c._model && c._model.energy ? energyWatch(c._model.energy) : [])], run: updateRoof },
  weather: { watch: (el, c) => [el.dataset.eid, c._model && c._model._oc && c._model._oc.tId].filter(Boolean), run: updateWeather },
  termin: { watch: (el, c) => termWatch(c._hass, c._layout), run: updateTermin },
  lslist: { watch: lsWatch, run: updateList },
  lscard: { watch: lsWatch, run: updateLsCard },
  lshead: { watch: lsWatch, run: updateLsHead },
  // Musik: je Player, Favoriten (Ziel), Mini-Player in Kopfzeile und Karte auf der Übersicht
  msplayer: { watch: (el, c) => [el.dataset.eid, ...((c._hass.states[el.dataset.eid] || {}).attributes?.group_members || [])], run: updateMsPlayer },
  msfavs: { watch: msWatch, run: updateMsFavs },
  mshead: { watch: msWatch, run: updateMsHead },
  mscard: { watch: msWatch, run: updateMsCard },
  msstage: { watch: msWatch, run: updateMsStage },
  msfloor: { watch: msWatch, run: updateFloorMs },
  mscount: { watch: msAllWatch, run: updateMsCount },
  // Briefkasten: nur über den Alarm-Schnappschuss aktualisiert (_alRefresh)
  sim: { watch: () => [], run: updateSim },
  post: { watch: () => [], run: updatePost },
  verkehr: { watch: () => [], run: updateVerkehr },
  // Alarmanlage: Banner, Schild, Karte, Bedienblatt und Markierung offener Fenster (alarmanlage.js)
  anlage: { watch: anWatch, run: updateAnlage },
  // Saugroboter: Zustand und Akku live, Räume und stille Melder über den Alarm-Schnappschuss (_alRefresh)
  sauger: { watch: sgWatch, run: updateSauger },
  shade: { watch: shadeWatch, run: updateShade },
  fcast: { watch: fcastWatch, run: updateFcast },
  appl: { watch: applWatch, run: updateAppl },
  ort: { watch: (el) => [el.dataset.eid], run: updateOrt },
  person: { watch: (el) => [el.dataset.eid], run: updatePerson },
  gcount: { watch: (el) => (el._eids = (el.dataset.eids || "").split(",").filter(Boolean)), run: updateGroupCount },
  heat: { watch: (el, c) => techWatch(c._model.tech && c._model.tech.heat), run: updateHeat },
  // Ladeplan (evcc): nur über den Alarm-Schnappschuss aktualisiert (_alRefresh)
  // Sanft aufwachen: nur über den Alarm-Schnappschuss; Favoriten-Auswahl in den Einstellungen über die Musik-Daten
  weck: { watch: () => [], run: updateWeck },
  wkfav: { watch: () => [], run: updateWeckFav },
  lplan: { watch: () => [], run: updateLadeplan },
  lmon: { watch: () => [], run: updateLadeMonate },
  wallbox: { watch: (el, c) => techWatch(c._model.tech && c._model.tech.wb), run: updateWallbox },
  energy: { watch: (el, c) => energyWatch(c._model.energy), run: updateEnergy },
  enday: { watch: (el, c) => energyIds(c._model.energy), run: updateEnDay },
  entrend: { watch: (el, c) => energyIds(c._model.energy), run: updateEnTrend },
  enprice: { watch: (el, c) => [...new Set([...energyIds(c._model.energy), ...priceWatch(c._model.price)])], run: updateEnPriceCard },
  water: { watch: (el, c) => waterWatch(c._model.water), run: updateWater },
  // Grundlast & Stromfresser: Daten vom Backend (alle 5 min neu, angestoßen von den Energie-Messwerten)
  grundlast: { watch: (el, c) => energyIds(c._model.energy), run: updateEw },
  lueftung: { watch: (el, c) => ventWatch(c._model.lueftung), run: updateVent },
  // Heizungs-Analyse (Klimaseite): Daten vom Backend, einmal beim Anzeigen (alle 30 min neu)
  heizanalyse: { watch: () => [], run: (el, c) => updateHa(el, c) },
  // Seite „Wartung“: Stundenzähler und Filter der Lüftung
  wthrs: { watch: (el, c) => wtWatch(c._layout, c._hass), run: updateWt },
  luft: { watch: (el, c) => airWatch(c._hass, c._model), run: updateAirCard },
  // Karten rechts in der Übersicht (Heizung, Lüftung)
  heizside: { watch: (el, c) => heatSideWatch(c._model.heizung), run: updateHeatSide },
  lueftside: { watch: (el, c) => ventWatch(c._model.lueftung), run: updateVentSide },
  kameras: { watch: (el, c) => camWatch(el, c._hass), run: updateKam },
  // Grundriss: Plan einer Etage (Temperatur, Licht, Fenster, Bewegung) und Editor in den Einstellungen
  gplan: { watch: gpWatch, run: updatePlan },
  // Grundriss 3D: PV-Module auf dem Dach (Leistung je String)
  gproof: { watch: pvRoofWatch, run: updatePvRoof },
  // Einstellungen: Hauspaket (hochladen, zuordnen, Vorschau) und Regler zum Ausprobieren im Abschnitt „Design“
  hauspaket: { watch: () => [], run: mountHauspaket },
  regler: { watch: () => [], run: updateRegler },
  hausbau: { watch: () => [], run: mountHausbau },
  gpedit: { watch: () => [], run: mountEditor },
  // Grundriss: Alarm-Banner (über Meldungen aktualisiert) und Leiste der Zeitreise (eigener Takt)
  gpalarm: { watch: (el, c) => alertWatch(c._model, c._layout), run: updateAlarmBanner },
  gptime: { watch: () => [], run: updateTime },
  // Rückblick: keine Bindung an Messwerte, gezeichnet beim Aufbau, nach dem Laden und beim Blättern
  rback: { watch: () => [], run: updateRback },
  // Zeitleiste: ebenso ohne Bindung (Abfrage beim Aufbau, beim Filtern und per „Neu laden“)
  zeitl: { watch: () => [], run: updateZl },
  wbprice: { watch: (el, c) => { const m = c._model, e = m.energy; return [...priceWatch(m.price), m.tech && m.tech.wb && m.tech.wb.power, e && e.grid].filter(Boolean); }, run: updateWbPrice },
  climtrend: { watch: (el, c) => (el.dataset.kind === "h"
    ? [...humRooms(c._model).flatMap((a) => [a.humId, a.tempId]), ...(c._model._outClim || [])]
    : [...climRooms(c._model).map((a) => a.tempId), outdoorTempId(c._hass, c._model, c._layout), ...c._model.agg.climates]).filter(Boolean), run: updateClimTrend },
  spark: { watch: (el, c) => { const a = c._model.areas.get(el.dataset.area); return !a ? [] : el.dataset.kind === "h" ? [a.humId].filter(Boolean) : [a.tempId, ...a.climates].filter(Boolean); }, run: updateSpark },
  auto: { watch: (el) => [el.dataset.eid], run: updateAuto },
  autosum: { watch: autoWatch, run: updateAutoSum },
  trend: { watch: (el, c) => { const a = c._model.areas.get(el.dataset.area); return a ? [a.tempId, a.humId].filter(Boolean) : []; }, run: updateTrend },
});

// Tagesrückblick: Haus, Raumschilder und Strom zeigen den gewählten Zeitpunkt, solange die Leiste offen ist
for (const u of AM_HAUS) { const { run } = UPD[u]; UPD[u].run = (el, c) => run(el, blick(c, el)); }
