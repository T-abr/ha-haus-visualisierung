/* Haus Visualisierung – Push-Meldungen je Person (Einstellungen → Benachrichtigen → Push-Benachrichtigungen).
 * Wer was bekommt, entscheidet das Backend (personen.py); hier nur die Einstellungen je Person und die weiteren
 * Empfänger. Die Personen (erkannte Handys, Ruhezeit jetzt) kommen über `push_info`. */

import { esc, icon } from "./grundlagen.js";
import { advanced } from "./einstellungen.js";
import { defCss, useCss } from "./stile.js";

const STIL = defCss("personen", `
.pperson{border:1px solid rgba(255,255,255,.08);border-radius:12px;padding:6px 10px;margin:6px 0}
.pperson.off{opacity:.55}
.pperson .pphead{display:flex;align-items:center;gap:10px;font-weight:600;padding:4px 0;flex-wrap:wrap}
.pperson .pphead small{font-weight:400;color:var(--hv-dim)}
.pperson .pphead .sp{flex:1}
.pperson .ppq{font-size:12px;color:#ffc277;font-weight:500}
`);

/* wie personen.py (PERSON_DEFAULT, TOPICS) */
const PERSON_DEFAULT = { enabled: true, targets: [], levels: { alarm: true, warn: true, info: true }, where: "immer",
  quiet: false, quiet_from: "22:00", quiet_to: "06:30", quiet_night: false, topics_off: [] };
const TOPICS = [["sicherheit", "Sicherheit"], ["klima", "Klima und Lüftung"], ["wetter", "Wetter"], ["geraete", "Haushaltsgeräte"],
  ["technik", "Technik und Wartung"], ["eigene", "Eigene Regeln"]];
const LEVELS = [["alarm", "Alarme"], ["warn", "Warnungen"], ["info", "Hinweise"]];
const WHERE = [["immer", "immer"], ["zuhause", "nur wenn zuhause"], ["unterwegs", "nur wenn unterwegs"]];

const personCfg = (D, id) => {
  const c = (D.push.persons || {})[id] || {};
  return { ...PERSON_DEFAULT, ...c, levels: { ...PERSON_DEFAULT.levels, ...(c.levels || {}) } };
};
const ensure = (D, id) => {
  D.push.persons = D.push.persons || {};
  return (D.push.persons[id] = { ...structuredClone(PERSON_DEFAULT), ...(D.push.persons[id] || {}) });
};

/** Früher gewählte Empfänger (push.targets) einmalig auf Personen und weitere Empfänger umstellen (im Entwurf). */
function migrate(p, D, info) {
  if (!info || !info.persons || !(D.push.targets || []).length) return false;
  for (const x of info.persons) if (!(D.push.persons || {})[x.id]) ensure(D, x.id).enabled = !!x.enabled;
  D.push.extra = [...new Set([...(D.push.extra || []), ...(info.extra || [])])];
  D.push.targets = [];
  p._dirtySettings = true;
  return true;
}

/** Personen und weitere Empfänger im Abschnitt „Push-Benachrichtigungen“. */
function pushPersonsHTML(p, D, info, services) {
  useCss(STIL);
  if (!info) return '<div class="srow"><span class="lbl"><small>Lade …</small></span></div>';
  const moved = migrate(p, D, info);
  const persons = info.persons || [];
  const phones = services.filter((sv) => sv.startsWith("mobile_app_"));
  const owned = new Set(persons.flatMap((x) => x.phones));
  const tg = (path, on) => `<label class="tgl"><input type="checkbox" data-set="${path}" data-bool="1" ${on ? "checked" : ""}><span></span></label>`;
  const card = (x) => {
    const P = personCfg(D, x.id), base = `push.persons.${x.id}`, mine = P.targets.length ? P.targets : x.auto;
    const tchips = phones.map((sv) => `<label class="tchip${P.targets.includes(sv) ? " on" : ""}"><input type="checkbox" data-push-ptarget="${esc(x.id)}" data-sv="${esc(sv)}" ${P.targets.includes(sv) ? "checked" : ""}>${icon("mdi:cellphone")}${esc(sv)}</label>`).join("");
    const topics = TOPICS.map(([k, t]) => { const on = !P.topics_off.includes(k); return `<button class="altab sm${on ? " on" : ""}" data-act="s-push-topic" data-p="${esc(x.id)}" data-k="${k}" aria-pressed="${on}"><span>${t}</span></button>`; }).join("");
    return `<div class="pperson${P.enabled ? "" : " off"}" data-person="${esc(x.id)}">
      <div class="pphead">${icon(x.home ? "mdi:home-account" : "mdi:account")}<span>${esc(x.name)}</span>
        <small>${mine.length ? mine.map(esc).join(", ") : "kein Handy erkannt"}</small>${x.quiet ? '<span class="ppq">Ruhezeit</span>' : ""}<span class="sp"></span>${tg(`${base}.enabled`, P.enabled)}</div>
      <div class="srow"><span class="lbl">Stufen</span><span class="lvchips">${LEVELS.map(([k, t]) => `<button class="altab sm${P.levels[k] ? " on" : ""}" data-act="s-push-plevel" data-p="${esc(x.id)}" data-lvl="${k}" aria-pressed="${!!P.levels[k]}"><span>${t}</span></button>`).join("")}</span></div>
      <div class="srow"><span class="lbl">Warnungen und Hinweise<small>Alarme kommen immer</small></span><select class="inp" data-set="${base}.where">${WHERE.map(([k, t]) => `<option value="${k}" ${P.where === k ? "selected" : ""}>${t}</option>`).join("")}</select></div>
      <div class="srow"><span class="lbl">Ruhezeit<small>Warnungen und Hinweise kommen dann lautlos, Alarme weiter laut</small></span>
        <input class="inp s" type="time" data-set="${base}.quiet_from" value="${esc(P.quiet_from)}"><span class="rl">bis</span><input class="inp s" type="time" data-set="${base}.quiet_to" value="${esc(P.quiet_to)}">${tg(`${base}.quiet`, P.quiet)}</div>
      <div class="srow"><span class="lbl">Ruhezeit, solange der Hausmodus „Nacht“ ist</span>${tg(`${base}.quiet_night`, P.quiet_night)}</div>
      ${advanced(`<div class="srow"><span class="lbl">Themen<small>abgewählte Themen kommen nicht (Alarme immer)</small></span><span class="lvchips">${topics}</span></div>
      <div class="srow"><span class="lbl">Handys<small>keine Auswahl = automatisch über die Companion-App${x.auto.length ? `: ${x.auto.map(esc).join(", ")}` : ""}</small></span></div>
      <div class="srow"><div class="tchips">${tchips || '<span class="lbl"><small>Keine Handys mit der Companion-App gefunden.</small></span>'}</div></div>`)}
    </div>`;
  };
  const others = services.filter((sv) => !owned.has(sv));
  const extra = D.push.extra || [];
  const echips = others.map((sv) => `<label class="tchip${extra.includes(sv) ? " on" : ""}"><input type="checkbox" data-push-extra="${esc(sv)}" ${extra.includes(sv) ? "checked" : ""}>${icon(sv.startsWith("mobile_app_") ? "mdi:cellphone" : "mdi:bell-outline")}${esc(sv)}</label>`).join("");
  return `${moved ? '<p class="hint">Die bisher gewählten Empfänger sind jetzt den Personen zugeordnet. Bitte speichern.</p>' : ""}
    ${persons.length ? persons.map(card).join("") : '<p class="hint">Keine Personen gefunden. Ohne Personen gehen Meldungen an alle Handys mit der Companion-App.</p>'}
    <div class="fl-title">Weitere Empfänger</div>
    <div class="srow">${echips ? `<div class="tchips">${echips}</div>` : '<span class="lbl"><small>Keine weiteren notify-Dienste.</small></span>'}</div>
    <p class="hint">Dienste ohne Person, z. B. Telegram oder ein Tablet. Sie bekommen alle Meldungen der eingeschalteten Stufen.</p>`;
}

/** Klicks (Stufen, Themen); true = erledigt. */
function pushAction(p, act, t) {
  const D = p._draft;
  if (!D) return false;
  const P = ensure(D, t.dataset.p);
  if (act === "s-push-plevel") {
    P.levels = { ...PERSON_DEFAULT.levels, ...(P.levels || {}) };
    P.levels[t.dataset.lvl] = !P.levels[t.dataset.lvl];
  } else if (act === "s-push-topic") {
    const k = t.dataset.k, off = P.topics_off || [];
    P.topics_off = off.includes(k) ? off.filter((x) => x !== k) : [...off, k];
  } else return false;
  p._rerenderSettings();
  return true;
}

/** Häkchen (Handys einer Person, weitere Empfänger); true = erledigt. */
function pushInput(p, t) {
  const D = p._draft;
  if (!D || !t.dataset) return false;
  const toggle = (list, sv) => (t.checked ? [...new Set([...(list || []), sv])] : (list || []).filter((x) => x !== sv));
  if (t.dataset.pushExtra) D.push.extra = toggle(D.push.extra, t.dataset.pushExtra);
  else if (t.dataset.pushPtarget) { const P = ensure(D, t.dataset.pushPtarget); P.targets = toggle(P.targets, t.dataset.sv); } else return false;
  p._rerenderSettings();
  return true;
}

export { pushAction, pushInput, pushPersonsHTML };
