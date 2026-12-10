"""Lüftung: Integration „Lüftung CW300“ (eigenes Repository) oder jede andere Lüftung über frei zugeordnete Entitäten.

- Schlüssel der Entitäten sind die festen Schlüssel (translation_key) der CW300-Integration ("modus", "stellwert",
  "temperatur_aussenluft", "storung_abluftlufter", "filter_wechseln" …), siehe `KEYS`. Je Schlüssel gilt:
  eingestellte Entität (Layout `lueftung.ents`) → CW300 (Plattform `lueftung_cw300`, bei echter Anlage und Simulation
  die echte) → Entitäten mit dem Label „Haus Lüftung“ (an Entität oder Gerät; Zuordnung über Domäne, Geräteklasse und
  Namen). Ohne Einstellungen und ohne Label bleibt alles wie bisher mit CW300. Dieselbe Erkennung hat das Panel in
  `modules/lueftung.js`.
- Modus: `select`/`input_select` (Option) oder `fan` (Voreinstellung, aus = Lüfter aus). Die Funktionen arbeiten mit
  den festen Modi der CW300 (`MODES`: aus, abwesend, normal, intensiv, stosslueften); welche Option einer anderen Anlage
  welcher Modus ist, steht in `lueftung.modes`, sonst gilt eine Schätzung nach dem Namen der Option (`MODE_GUESS`).
- Warnregel „Lüftung“ (ausgewertet über alerts.py): Störung als Alarm, sobald sie eine Minute ansteht (wie die
  Integration selbst), fälliger Filterwechsel als Hinweis. Ist der Filter als Aufgabe im Wartungsplaner (Schalter
  `maintenance.cw300`, Standard), meldet ihn die Wartung und diese Regel nur die Störung.
- Hausmodus-Kopplung (Schalter `lueftung.house_mode`): Abwesend/Urlaub stellt die Lüftung auf „Abwesend“ (außer sie
  ist aus), die Rückkehr nach Zuhause/Nacht wieder auf „Normal“, aber nur, wenn sie dann noch auf „Abwesend“ steht.
"""

from __future__ import annotations

import logging
import re

from homeassistant.core import HomeAssistant, State, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN
from .erkennung import labelled

_LOGGER = logging.getLogger(__name__)

PLATFORM = "lueftung_cw300"
PANEL = "lueftung-cw300"
LABEL = "haus_lueftung"
FAULT_DELAY = 60  # Sekunden; so lange muss die Störung anstehen (wie in der Lüftungs-Integration)
AWAY_MODES = ("abwesend", "urlaub")
VENT_AWAY, VENT_NORMAL, VENT_INTENSIVE, VENT_OFF, VENT_BOOST = "abwesend", "normal", "intensiv", "aus", "stosslueften"
MODES = (VENT_OFF, VENT_AWAY, VENT_NORMAL, VENT_INTENSIVE, VENT_BOOST)
# Frei zuordenbare Entitäten (Schlüssel wie in der CW300-Integration)
KEYS = ("modus", "stellwert", "temperatur_aussenluft", "temperatur_abluft", "storung_abluftlufter", "filter_wechseln",
        "filter_laufzeit", "filter_wechselintervall", "filter_zurucksetzen", "stossluften", "stossluften_ende",
        "bypass_offnen")
# Schätzung, welche Option welcher Modus ist (klein geschrieben, genau so; wie MODE_GUESS in modules/lueftung.js)
MODE_GUESS = {
    VENT_OFF: ("aus", "off", "stop", "standby", "stufe 0", "level 0", "0"),
    VENT_AWAY: ("abwesend", "away", "urlaub", "holiday", "vacation", "absent", "low", "niedrig", "eco", "stufe 1",
                "level 1", "1"),
    VENT_NORMAL: ("normal", "auto", "automatik", "home", "zuhause", "medium", "mittel", "stufe 2", "level 2", "2"),
    VENT_INTENSIVE: ("intensiv", "boost", "high", "hoch", "max", "party", "stufe 3", "level 3", "3"),
    VENT_BOOST: ("stosslueften", "stoßlüften", "stosslüften", "stoßlueften"),
}


def _layout(hass: HomeAssistant) -> dict:
    store = (hass.data.get(DOMAIN) or {}).get("store")
    data = store.data if store is not None else {}
    return data.get("lueftung") or {}


def _cw300(hass: HomeAssistant) -> dict[str, str]:
    ent_reg, dev_reg = er.async_get(hass), dr.async_get(hass)
    by_dev: dict[str, dict[str, str]] = {}
    for e in ent_reg.entities.values():
        if e.platform != PLATFORM or e.disabled_by or not e.translation_key:
            continue
        by_dev.setdefault(e.device_id or e.config_entry_id or "", {})[e.translation_key] = e.entity_id
    if not by_dev:
        return {}

    def simulated(dev_id: str) -> bool:
        dev = dev_reg.async_get(dev_id) if dev_id else None
        return bool(dev and dev.model and "Simulation" in dev.model)

    return by_dev[min(by_dev, key=lambda d: (simulated(d), d))]


_RE = {k: re.compile(v, re.I) for k, v in {
    "modus": r"mod|stufe|level|betrieb|preset",
    "pct_not": r"feucht|humid|filter|bypass|batt",
    "aussen": r"au(ß|ss)en|outdoor|outside|frischluft|fresh|ansaug|intake",
    "abluft": r"abluft|extract|return",
    "fault": r"st(ö|oe)r|fehler|fault|error|alarm",
    "filter": r"filter",
    "interval": r"intervall|interval",
    "remain": r"rest|remain|verbleib|intervall|interval",
    "boost": r"sto(ß|ss)|boost",
    "end": r"ende|end|bis|until",
    "bypass": r"bypass",
}.items()}


def guess_labelled(cands: list[tuple[str, str, dict]]) -> dict[str, str]:
    """Entitäten mit dem Label „Haus Lüftung“ den Schlüsseln zuordnen: (entity_id, Name, Attribute) je Kandidat."""
    out: dict[str, str] = {}

    def take(key: str, ok) -> None:
        if key not in out and (e := next((c[0] for c in cands if c[0] not in out.values() and ok(*c)), None)):
            out[key] = e

    dom = lambda e: e.split(".", 1)[0]  # noqa: E731
    take("modus", lambda e, n, a: dom(e) in ("select", "input_select") and _RE["modus"].search(n))
    take("modus", lambda e, n, a: dom(e) in ("select", "input_select"))
    take("modus", lambda e, n, a: dom(e) == "fan")
    take("storung_abluftlufter", lambda e, n, a: dom(e) == "binary_sensor" and not _RE["filter"].search(n)
         and (a.get("device_class") == "problem" or _RE["fault"].search(n)))
    take("filter_wechseln", lambda e, n, a: dom(e) == "binary_sensor" and _RE["filter"].search(n))
    take("filter_wechselintervall", lambda e, n, a: dom(e) in ("sensor", "number", "input_number")
         and _RE["filter"].search(n) and _RE["interval"].search(n))
    take("filter_laufzeit", lambda e, n, a: dom(e) == "sensor" and _RE["filter"].search(n)
         and a.get("unit_of_measurement") == "h" and not _RE["remain"].search(n))
    take("filter_zurucksetzen", lambda e, n, a: dom(e) in ("button", "input_button") and _RE["filter"].search(n))
    take("stossluften", lambda e, n, a: dom(e) in ("button", "input_button", "script") and _RE["boost"].search(n))
    take("stossluften_ende", lambda e, n, a: dom(e) == "sensor" and a.get("device_class") == "timestamp"
         and (_RE["boost"].search(n) or _RE["end"].search(n)))
    take("bypass_offnen", lambda e, n, a: dom(e) == "binary_sensor" and _RE["bypass"].search(n))
    temp = lambda a: a.get("device_class") == "temperature" or a.get("unit_of_measurement") in ("°C", "°F")  # noqa: E731
    take("temperatur_aussenluft", lambda e, n, a: dom(e) == "sensor" and temp(a) and _RE["aussen"].search(n))
    take("temperatur_abluft", lambda e, n, a: dom(e) == "sensor" and temp(a) and _RE["abluft"].search(n))
    take("stellwert", lambda e, n, a: dom(e) in ("sensor", "number", "input_number") and a.get("unit_of_measurement") == "%"
         and a.get("device_class") not in ("humidity", "battery") and not _RE["pct_not"].search(n))
    return out


def vent_entities(hass: HomeAssistant) -> dict[str, str]:
    """Entitäten der Lüftungsanlage je Schlüssel (z. B. "modus" → select.luftung_modus); leer ohne Anlage."""
    cfg = (_layout(hass).get("ents") or {})
    out = _cw300(hass)
    lab = labelled(hass, LABEL)
    if lab:
        cands = []
        for e in lab:
            st = hass.states.get(e)
            attrs = dict(st.attributes) if st else {}
            cands.append((e, f"{e} {attrs.get('friendly_name') or ''}", attrs))
        for key, eid in guess_labelled(cands).items():
            out.setdefault(key, eid)
    for key in KEYS:
        eid = cfg.get(key)
        if isinstance(eid, str) and eid and hass.states.get(eid) is not None:
            out[key] = eid
    return out


def is_cw300(hass: HomeAssistant, eid: str | None) -> bool:
    """Gehört die Entität zur Integration „Lüftung CW300“?"""
    entry = er.async_get(hass).async_get(eid) if eid else None
    return bool(entry and entry.platform == PLATFORM)


def mode_options(st: State | None) -> list[str]:
    """Wählbare Optionen der Modus-Entität (bei `fan` die Voreinstellungen plus „aus“)."""
    if st is None:
        return []
    if st.entity_id.startswith("fan."):
        return [VENT_OFF, *[str(o) for o in (st.attributes.get("preset_modes") or ())]]
    return [str(o) for o in (st.attributes.get("options") or ())]


def mode_map(st: State | None, names: dict | None = None) -> dict[str, str]:
    """Fester Modus → Option der Anlage (eingestellt, sonst geschätzt); jede Option höchstens einmal."""
    opts = mode_options(st)
    names = names if names is not None else {}
    out: dict[str, str] = {}
    for m in MODES:
        if isinstance(names.get(m), str) and names[m] in opts:
            out[m] = names[m]
    for m in MODES:
        if m in out:
            continue
        if st is not None and st.entity_id.startswith("fan.") and m == VENT_OFF:
            out[m] = VENT_OFF
            continue
        low = {o.lower(): o for o in opts if o not in out.values()}
        if hit := next((low[g] for g in MODE_GUESS[m] if g in low), None):
            out[m] = hit
    return out


def current_option(st: State | None) -> str | None:
    """Aktuelle Option der Modus-Entität (bei `fan`: Voreinstellung bzw. „aus“)."""
    if st is None:
        return None
    if st.entity_id.startswith("fan."):
        return VENT_OFF if st.state == "off" else st.attributes.get("preset_mode") or st.state
    return st.state


def vent_mode(hass: HomeAssistant, ents: dict[str, str] | None = None) -> tuple[State | None, str | None, dict[str, str]]:
    """(Zustand der Modus-Entität, aktueller fester Modus oder die Option selbst, Modus → Option)."""
    ents = vent_entities(hass) if ents is None else ents
    st = hass.states.get(ents["modus"]) if ents.get("modus") else None
    mp = mode_map(st, _layout(hass).get("modes") or {})
    cur = current_option(st)
    back = {v: k for k, v in mp.items()}
    return st, back.get(cur, cur) if cur is not None else None, mp


def mode_call(st: State, option: str) -> tuple[str, str, dict]:
    """Dienstaufruf (Domäne, Dienst, Daten), der die Modus-Entität auf die Option stellt."""
    eid = st.entity_id
    if eid.startswith("fan."):
        if option == VENT_OFF:
            return "fan", "turn_off", {"entity_id": eid}
        return "fan", "set_preset_mode", {"entity_id": eid, "preset_mode": option}
    return eid.split(".", 1)[0], "select_option", {"entity_id": eid, "option": option}


@callback
def set_mode(hass: HomeAssistant, st: State, mode: str, mp: dict[str, str]) -> bool:
    """Festen Modus setzen, wenn die Anlage ihn kennt."""
    opt = mp.get(mode)
    if opt is None or opt not in mode_options(st):
        return False
    dom, svc, data = mode_call(st, opt)
    hass.async_create_task(hass.services.async_call(dom, svc, data))
    return True


def vent_alerts(get, ents: dict[str, str], now: float, filter_due: bool = True, cw300: bool = True) -> list[tuple]:
    """Meldungen (key, level, title, detail, icon, eid, fmt) für alerts.py; `filter_due` = auch den Filterwechsel melden."""
    out: list[tuple] = []
    fault = ents.get("storung_abluftlufter")
    st: State | None = get(fault) if fault else None
    if st is not None and st.state == "on" and now - st.last_changed.timestamp() >= FAULT_DELAY:
        out.append((f"lueftung:{fault}", "alarm", "Lüftung · Störung Abluftlüfter" if cw300 else "Lüftung · Störung",
                    "Fehlercode an der Bedientafel ablesen" if cw300 else "Anlage prüfen", "mdi:fan-alert", fault, "since"))
    filt = ents.get("filter_wechseln") if filter_due else None
    st = get(filt) if filt else None
    if st is not None and st.state == "on":
        run = get(ents.get("filter_laufzeit", ""))
        try:
            detail = f"{float(run.state):.0f} h Laufzeit".replace(".", ",") if run else ""
        except (TypeError, ValueError):
            detail = ""
        out.append((f"lueftung:{filt}", "info", "Lüftung · Filter wechseln", detail or "Wechselintervall erreicht",
                    "mdi:air-filter", filt, ""))
    return out


@callback
def apply_house_mode(hass: HomeAssistant, layout: dict, mode: str, old: str) -> str | None:
    """Hausmodus gewechselt: Lüftungsmodus nachziehen. Gibt den gesetzten Lüftungsmodus zurück (für Tests)."""
    if not (layout.get("lueftung") or {}).get("house_mode"):
        return None
    st, cur, mp = vent_mode(hass)
    if st is None:
        return None
    target = None
    if mode in AWAY_MODES and old not in AWAY_MODES and cur not in (VENT_OFF, VENT_AWAY):
        target = VENT_AWAY
    elif mode not in AWAY_MODES and old in AWAY_MODES and cur == VENT_AWAY:
        target = VENT_NORMAL
    if target is None or not set_mode(hass, st, target, mp):
        return None
    _LOGGER.debug("Hausmodus %s → Lüftung %s", mode, target)
    return target
