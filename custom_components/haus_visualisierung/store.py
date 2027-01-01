"""Speicher für die Layout-Einstellungen (.storage/haus_visualisierung)."""

from __future__ import annotations

import copy
import re
from collections.abc import Callable
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store

from .essen import SLOTS
from .const import (
    ACTION_TYPES,
    ACTION_WHEN,
    ARM_ACTIONS,
    DEFAULT_LAYOUT,
    HOUSE_MODES,
    SENSOR_RULES,
    STORAGE_KEY,
    STORAGE_VERSION,
)
from .aufwachen import sanitize_wecken
from .display import sanitize_displays
from .maintenance import MODES as MAINT_MODES, UNITS as MAINT_UNITS
from .grundriss import sanitize_grundriss
from .hausbau import sanitize_hausbau
from .hauspaket import sanitize_hauspaket
from .lueftung import KEYS as VENT_KEYS, MODES as VENT_MODES
from .personen import PERSON_DEFAULT, TOPIC_IDS, WHERE
from .scenes import sanitize_scenes
from .startklar import DOMAINS as HEAT_DOMAINS

_LIST_OF_STR = (
    "area_order",
    "hidden_areas",
    "floor_order",
    "outdoor_floors",
    "favorites",
    "hidden_entities",
    "hide_labels",
)


def _str_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(v) for v in value if isinstance(v, str) and v][:500]


_OPS = ("on", "off", "eq", "ne", "gt", "lt", "unavailable")
_LEVELS = ("info", "warn", "alarm")


def _int(val: Any, lo: int, hi: int, default: int) -> int:
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        return int(min(max(val, lo), hi))
    return default


def _alerts(raw: dict) -> dict:
    """Warnungen prüfen: feste Regeln (an/aus) und eigene Regeln."""
    out = copy.deepcopy(DEFAULT_LAYOUT["alerts"])
    if isinstance(raw.get("builtin"), dict):
        for key in out["builtin"]:
            if isinstance(raw["builtin"].get(key), bool):
                out["builtin"][key] = raw["builtin"][key]
    out["contacts_min"] = _int(raw.get("contacts_min"), 0, 240, 0)
    out["mold_hum"] = _int(raw.get("mold_hum"), 50, 90, 65)
    out["mold_min"] = _int(raw.get("mold_min"), 0, 240, 30)
    out["flow_from"] = _time(raw.get("flow_from"), out["flow_from"])
    out["flow_to"] = _time(raw.get("flow_to"), out["flow_to"])
    out["flow_min"] = _int(raw.get("flow_min"), 5, 300, 30)
    out["fridge_max"] = _int(raw.get("fridge_max"), 0, 20, 8)
    out["freezer_max"] = _int(raw.get("freezer_max"), -30, 0, -12)
    out["frost_min"] = _int(raw.get("frost_min"), -10, 10, 3)
    out["heat_max"] = _int(raw.get("heat_max"), 20, 45, 28)
    out["temp_min"] = _int(raw.get("temp_min"), 0, 240, 30)
    out["base_pct"] = _int(raw.get("base_pct"), 5, 200, 20)
    out["base_w"] = _int(raw.get("base_w"), 5, 2000, 40)
    out["pv_pct"] = _int(raw.get("pv_pct"), 10, 95, 60)
    out["pv_kwh"] = _int(raw.get("pv_kwh"), 1, 50, 2)
    if isinstance(raw.get("modes"), dict):
        out["modes"] = {k: _modes(v) for k, v in raw["modes"].items() if k in out["builtin"] and isinstance(v, list)}
    rules = []
    for rule in raw.get("rules", [])[:30] if isinstance(raw.get("rules"), list) else []:
        if not isinstance(rule, dict):
            continue
        rules.append(
            {
                "title": str(rule.get("title", ""))[:60],
                "entity": str(rule.get("entity", ""))[:120],
                "op": rule.get("op") if rule.get("op") in _OPS else "on",
                "value": str(rule.get("value", ""))[:40],
                "minutes": _int(rule.get("minutes"), 0, 1440, 0),
                "level": rule.get("level") if rule.get("level") in _LEVELS else "warn",
                "enabled": rule.get("enabled", True) is not False,
                "modes": _modes(rule.get("modes")),
            }
        )
    out["rules"] = rules
    # Sensoren der festen Regeln: abgewählte erkannte (off) und ergänzte (add) Entitäten
    sens = {}
    for key, cfg in (raw.get("sensors") or {}).items() if isinstance(raw.get("sensors"), dict) else []:
        if key not in SENSOR_RULES or not isinstance(cfg, dict):
            continue
        c = {k: [e for e in dict.fromkeys(_str_list(cfg.get(k))) if "." in e][:300] for k in ("off", "add")}
        if c["off"] or c["add"]:
            sens[key] = c
    out["sensors"] = sens
    return out


def _modes(raw) -> list[str]:
    return [m for m in HOUSE_MODES if isinstance(raw, list) and m in raw]


def _time(raw, default: str) -> str:
    try:
        hh, mm = str(raw).split(":")[:2]
        h, m = int(hh), int(mm)
        if 0 <= h < 24 and 0 <= m < 60:
            return f"{h:02d}:{m:02d}"
    except (ValueError, AttributeError):
        pass
    return default


def _house_mode(raw: dict) -> dict:
    out = copy.deepcopy(DEFAULT_LAYOUT["house_mode"])
    for key in ("enabled", "auto_away", "auto_night", "alarmo_sync", "check"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    if "check_devices" in raw:
        out["check_devices"] = [e for e in _str_list(raw["check_devices"]) if "." in e][:30]
    out["away_delay"] = _int(raw.get("away_delay"), 0, 240, out["away_delay"])
    out["night_start"] = _time(raw.get("night_start"), out["night_start"])
    out["night_end"] = _time(raw.get("night_end"), out["night_end"])
    al = str(raw.get("alarmo", ""))[:120]
    out["alarmo"] = al if al == "" or al.startswith("alarm_control_panel.") else ""
    if isinstance(raw.get("arm"), dict):
        for m in HOUSE_MODES:
            if raw["arm"].get(m) in ARM_ACTIONS:
                out["arm"][m] = raw["arm"][m]
    return out


_LEVEL_LIST = ("alarm", "warn", "info")
_GA = re.compile(r"^\d{1,2}/\d{1,2}/\d{1,3}$|^\d{1,2}/\d{1,4}$|^\d{1,5}$")


_SIM_DOMAINS = ("light.", "cover.", "switch.", "input_boolean.")


def _presence_sim(raw: dict) -> dict:
    """Anwesenheits-Simulation: Schalter, Modi, Geräte, Zeitraum und Zufallsversatz."""
    out = copy.deepcopy(DEFAULT_LAYOUT["presence_sim"])
    if isinstance(raw.get("enabled"), bool):
        out["enabled"] = raw["enabled"]
    if isinstance(raw.get("modes"), list):
        out["modes"] = _modes(raw["modes"]) or out["modes"]
    sw = _entity(raw.get("switch"))
    out["switch"] = sw if sw.startswith(("input_boolean.", "switch.")) else ""
    ents = [_entity(e) for e in raw.get("entities", [])] if isinstance(raw.get("entities"), list) else []
    out["entities"] = list(dict.fromkeys(e for e in ents if e.startswith(_SIM_DOMAINS)))[:60]
    out["weeks"] = _int(raw.get("weeks"), 1, 4, out["weeks"])
    out["jitter"] = _int(raw.get("jitter"), 0, 60, out["jitter"])
    for key in ("only_dark", "behind_covers", "safe", "cleanup"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    out["visible"] = list(dict.fromkeys(_str_list(raw.get("visible"))))[:60]
    out["away_h"] = _int(raw.get("away_h"), 0, 48, out["away_h"])
    tv = _entity(raw.get("tv_light"))
    out["tv_light"] = tv if tv.startswith("light.") else ""
    out["tv_from"] = _time(raw.get("tv_from"), out["tv_from"])
    out["tv_to"] = _time(raw.get("tv_to"), out["tv_to"])
    return out


def _escalation(raw: dict) -> dict:
    out = copy.deepcopy(DEFAULT_LAYOUT["escalation"])
    for key in ("enabled", "push_critical"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    out["minutes"] = _int(raw.get("minutes"), 1, 240, out["minutes"])
    if isinstance(raw.get("levels"), list):
        out["levels"] = [lv for lv in _LEVEL_LIST if lv in raw["levels"]]
    return out


def _actions(raw: list) -> list[dict]:
    out = []
    for i, a in enumerate(raw[:20]):
        if not isinstance(a, dict) or a.get("type") not in ACTION_TYPES:
            continue
        scope = str(a.get("scope", "alarm"))
        if scope not in ("alarm", "warn", "all") and not re.match(r"^(b:[a-z_]+|r:\d{1,2})$", scope):
            scope = "alarm"
        ga = str(a.get("address", "")).strip()[:20]
        out.append({
            "id": str(a.get("id") or f"a{i}")[:16],
            "name": str(a.get("name", ""))[:40],
            "type": a["type"],
            "enabled": a.get("enabled", True) is not False,
            "when": a.get("when") if a.get("when") in ACTION_WHEN else "neu",
            "scope": scope,
            "modes": _modes(a.get("modes")),
            "entity": str(a.get("entity", ""))[:120],
            "address": ga if _GA.match(ga) else "",
            "payload": _int(a.get("payload"), 0, 255, 1),
            "reset_payload": _int(a.get("reset_payload"), 0, 255, 0),
            "reset": a.get("reset", True) is not False,
            "tts": str(a.get("tts", ""))[:120],
            "message": str(a.get("message", "{titel}"))[:200],
            "volume": _int(a.get("volume"), 0, 100, 40),
        })
    return out


def _push(raw: dict) -> dict:
    out = copy.deepcopy(DEFAULT_LAYOUT["push"])
    for key in ("enabled", "critical", "persistent"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    if isinstance(raw.get("levels"), dict):
        for lvl in out["levels"]:
            if isinstance(raw["levels"].get(lvl), bool):
                out["levels"][lvl] = raw["levels"][lvl]
    out["targets"] = [t.removeprefix("notify.") for t in _str_list(raw.get("targets"))][:20]
    if raw.get("resolved") in ("clear", "notify", "none"):
        out["resolved"] = raw["resolved"]
    out["cooldown"] = _int(raw.get("cooldown"), 0, 1440, out["cooldown"])
    out["extra"] = list(dict.fromkeys(t.removeprefix("notify.") for t in _str_list(raw.get("extra"))))[:20]
    persons = raw.get("persons") if isinstance(raw.get("persons"), dict) else {}
    out["persons"] = {pid: _push_person(p) for pid, p in list(persons.items())[:30]
                      if isinstance(pid, str) and _PID.match(pid) and isinstance(p, dict)}
    return out


_PID = re.compile(r"^[a-z0-9_]{1,80}$")


def _push_person(raw: dict) -> dict:
    """Push je Person (personen.py): an/aus, Handys, Stufen, Ort, Ruhezeit, abgewählte Themen."""
    out = copy.deepcopy(PERSON_DEFAULT)
    for key in ("enabled", "quiet", "quiet_night"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    out["targets"] = list(dict.fromkeys(t.removeprefix("notify.") for t in _str_list(raw.get("targets"))))[:10]
    if isinstance(raw.get("levels"), dict):
        for lvl in out["levels"]:
            if isinstance(raw["levels"].get(lvl), bool):
                out["levels"][lvl] = raw["levels"][lvl]
    if raw.get("where") in WHERE:
        out["where"] = raw["where"]
    out["quiet_from"] = _time(raw.get("quiet_from"), out["quiet_from"])
    out["quiet_to"] = _time(raw.get("quiet_to"), out["quiet_to"])
    out["topics_off"] = [t for t in TOPIC_IDS if t in _str_list(raw.get("topics_off"))]
    return out


_HEIM_DOMAINS = ("scene.", "script.", "light.", "switch.", "input_boolean.", "fan.")


def _heim(raw: dict) -> dict:
    """Heimkommen (heimkommen.py): Schalter, Minuten, Meldung, Aktionen je Person."""
    out = copy.deepcopy(DEFAULT_LAYOUT["heim"])
    for key in ("enabled", "notify", "only_empty", "waze"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    out["minutes"] = _int(raw.get("minutes"), 1, 60, out["minutes"])
    persons = raw.get("persons") if isinstance(raw.get("persons"), dict) else {}
    for pid, p in list(persons.items())[:30]:
        if not (isinstance(pid, str) and _PID.match(pid) and isinstance(p, dict)):
            continue
        travel = _entity(p.get("travel"))
        ents = [_entity(e) for e in p.get("ents", [])] if isinstance(p.get("ents"), list) else []
        out["persons"][pid] = {
            "enabled": p["enabled"] if isinstance(p.get("enabled"), bool) else True,
            "travel": travel if travel.startswith("sensor.") else "",
            "ents": list(dict.fromkeys(e for e in ents if e.startswith(_HEIM_DOMAINS)))[:12],
            "vent": str(p.get("vent") or "").strip()[:40],
        }
    return out


def _standort(raw: dict) -> dict:
    """Standorte der Personen (standort.py): Schalter, Grenzen, ausgenommene Personen."""
    out = copy.deepcopy(DEFAULT_LAYOUT["standort"])
    for key in ("enabled", "check_away", "ask_push"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    out["stale_h"] = _int(raw.get("stale_h"), 1, 48, out["stale_h"])
    out["ask_min"] = _int(raw.get("ask_min"), 15, 720, out["ask_min"])
    out["off"] = [p for p in _str_list(raw.get("off")) if _PID.match(p)][:30]
    return out


_GKEY = re.compile(r"^[A-Za-z0-9_-]{20,80}$")  # Google-API-Schlüssel (Maps Embed API)
_HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def _verkehr(raw: dict) -> dict:
    """Verkehr (verkehr.py): Ziele (Zone/Entität oder Adresse), Zeitfenster, Abstand, Anzeige, Zoom der Live-Karte."""
    out = copy.deepcopy(DEFAULT_LAYOUT["verkehr"])
    for key in ("enabled", "card", "saver"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    for key in ("von", "bis"):
        v = raw.get(key)
        if isinstance(v, str) and (v == "" or _HHMM.match(v)):
            out[key] = v
    if raw.get("tage") in ("werktags", "alle"):
        out["tage"] = raw["tage"]
    out["every"] = _int(raw.get("every"), 5, 60, out["every"])
    out["zoom"] = _int(raw.get("zoom"), 3, 17, out["zoom"])
    gkey = raw.get("gkey").strip() if isinstance(raw.get("gkey"), str) else ""
    out["gkey"] = gkey if _GKEY.match(gkey) else ""
    ziele = []
    for z in raw.get("ziele", []) if isinstance(raw.get("ziele"), list) else []:
        if not isinstance(z, dict):
            continue
        ziel = " ".join(str(z.get("ziel") or "").split())[:120] if isinstance(z.get("ziel"), str) else ""
        if ziel and ziel not in (x["ziel"] for x in ziele):
            ziele.append({"ziel": ziel, "name": str(z.get("name") or "").strip()[:40] if isinstance(z.get("name"), str) else ""})
    out["ziele"] = ziele[:4]
    return out


_ENTITY = re.compile(r"^[a-z_]+\.[a-z0-9_]+$")
_AREA_ID = re.compile(r"^[a-z0-9_]{1,64}$")


def _sauger(raw: dict) -> dict:
    """Saugroboter (saugroboter.py): Anzeige, Melder still mit Nachbarräumen, Alarmanlage, Saugen bei Abwesenheit."""
    out = copy.deepcopy(DEFAULT_LAYOUT["sauger"])
    for key in ("enabled", "card", "saver", "fertig", "still", "tueren", "alarmo", "auto"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    out["off"] = [e for e in _str_list(raw.get("off")) if e.startswith("vacuum.") and _ENTITY.match(e)][:20]
    out["nachlauf"] = _int(raw.get("nachlauf"), 0, 30, out["nachlauf"])
    out["auto_warten"] = _int(raw.get("auto_warten"), 0, 240, out["auto_warten"])
    out["auto_tage"] = _int(raw.get("auto_tage"), 0, 14, out["auto_tage"])
    if "auto_modes" in raw:
        out["auto_modes"] = [m for m in _modes(raw.get("auto_modes")) if m in ("abwesend", "urlaub")]
    for key in ("auto_von", "auto_bis"):
        v = raw.get(key)
        if isinstance(v, str) and (v == "" or _HHMM.match(v)):
            out[key] = v
    out["immer"] = [a for a in _str_list(raw.get("immer")) if _AREA_ID.match(a)][:40]
    out["auto_raeume"] = [a for a in _str_list(raw.get("auto_raeume")) if _AREA_ID.match(a)][:40]
    nb = raw.get("nachbarn") if isinstance(raw.get("nachbarn"), dict) else {}
    out["nachbarn"] = {a: lst for a, v in list(nb.items())[:60] if isinstance(a, str) and _AREA_ID.match(a)
                       and (lst := [b for b in _str_list(v) if _AREA_ID.match(b) and b != a][:12])}
    return out


_MANUAL = {"slope": (0.1, 3.0), "level": (-15.0, 15.0), "room": (15.0, 28.0), "min": (15.0, 45.0), "max": (25.0, 70.0), "limit": (5.0, 25.0)}


def _entity(val: Any) -> str:
    v = str(val).strip()[:120] if isinstance(val, str) else ""
    return v if _ENTITY.match(v) else ""


def _num(val: Any, lo: float, hi: float, default: float) -> float:
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        return round(float(min(max(val, lo), hi)), 2)
    return default


def _heating(raw: dict) -> dict:
    """Technik: Heizung – Entitäten, Speicher-Grenzen, eigene Heizkurve."""
    out = copy.deepcopy(DEFAULT_LAYOUT["heating"])
    for key in ("enabled", "manual_curve"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    out["area"] = str(raw.get("area", ""))[:60] if isinstance(raw.get("area"), str) else ""
    for key in ("stove", "stove_pump", "curve", "mixer", "flow", "outdoor", "ret", "pump", "solar_status", "solar_power", "solar_fault"):
        out[key] = _entity(raw.get(key))
    out["tank"] = [e for e in (_entity(x) for x in raw.get("tank", []) if isinstance(raw.get("tank"), list)) if e][:8]
    out["tank_min"] = _int(raw.get("tank_min"), 0, 90, out["tank_min"])
    out["tank_max"] = _int(raw.get("tank_max"), 10, 99, out["tank_max"])
    if out["tank_max"] <= out["tank_min"]:
        out["tank_max"] = min(99, out["tank_min"] + 10)
    out["stove_hot"] = _int(raw.get("stove_hot"), 20, 120, out["stove_hot"])
    out["pause_from"] = _int(raw.get("pause_from"), 0, 23, out["pause_from"])  # Heizpause für die Heizungs-Analyse
    out["pause_to"] = _int(raw.get("pause_to"), 0, 23, out["pause_to"])
    out["system"] = raw["system"] if raw.get("system") in ("fbh", "hk") else "fbh"  # Heizungsart (Heizungs-Analyse)
    parts = raw.get("parts") if isinstance(raw.get("parts"), dict) else {}
    out["parts"] = {k: parts[k] if isinstance(parts.get(k), bool) else v for k, v in out["parts"].items()}
    out["extra"] = [e for e in (_entity(x) for x in raw.get("extra", []) if isinstance(raw.get("extra"), list)) if e][:12]
    ww = raw.get("ww") if isinstance(raw.get("ww"), dict) else {}  # Warmwasser-Reichweite
    out["ww"] = {k: _int(ww.get(k), lo, hi, out["ww"][k]) for k, (lo, hi) in
                 {"liter": (50, 5000), "dusche": (10, 200), "min": (41, 65), "gas": (0, 80), "bedarf": (0, 20)}.items()}
    man = raw.get("manual") if isinstance(raw.get("manual"), dict) else {}
    out["manual"] = {k: _num(man.get(k), lo, hi, out["manual"][k]) for k, (lo, hi) in _MANUAL.items()}
    if out["manual"]["max"] <= out["manual"]["min"]:
        out["manual"]["max"] = min(70.0, out["manual"]["min"] + 5)
    return out


def _hhmm(val: Any, default: str) -> str:
    return val if isinstance(val, str) and _HHMM.match(val) else default


def _wallbox(raw: dict) -> dict:
    out = copy.deepcopy(DEFAULT_LAYOUT["wallbox"])
    if isinstance(raw.get("enabled"), bool):
        out["enabled"] = raw["enabled"]
    out["area"] = str(raw.get("area", ""))[:60] if isinstance(raw.get("area"), str) else ""
    for key in ("power", "mode", "soc", "limit", "energy", "connected", "charging", "range"):
        out[key] = _entity(raw.get(key))
    plan = raw.get("plan") if isinstance(raw.get("plan"), dict) else {}
    for key in ("week_on", "pause", "remind", "done"):
        if isinstance(plan.get(key), bool):
            out["plan"][key] = plan[key]
    out["plan"]["remind_at"] = _hhmm(plan.get("remind_at"), out["plan"]["remind_at"])
    week = plan.get("week") if isinstance(plan.get("week"), list) else []
    for day, cur in zip(week, out["plan"]["week"]):
        if isinstance(day, dict):
            cur["on"] = day["on"] if isinstance(day.get("on"), bool) else cur["on"]
            cur["time"] = _hhmm(day.get("time"), cur["time"])
            cur["soc"] = _int(day.get("soc"), 10, 100, cur["soc"])
            cur["kwh"] = _int(day.get("kwh"), 1, 200, cur["kwh"])
    cal, cur = plan.get("cal") if isinstance(plan.get("cal"), dict) else {}, out["plan"]["cal"]
    if isinstance(cal.get("on"), bool):
        cur["on"] = cal["on"]
    ids = [_entity(e) for e in cal["cals"][:20]] if isinstance(cal.get("cals"), list) else []
    cur["cals"] = list(dict.fromkeys(e for e in ids if e.startswith("calendar.")))
    for key, lo, hi in (("buffer", 0, 120), ("min_km", 0, 200), ("soc", 10, 100), ("kwh", 1, 200)):
        cur[key] = _int(cal.get(key), lo, hi, cur[key])
    heat, cur = plan.get("heat") if isinstance(plan.get("heat"), dict) else {}, out["plan"]["heat"]
    if isinstance(heat.get("on"), bool):
        cur["on"] = heat["on"]
    cur["temp"] = _int(heat.get("temp"), -20, 10, cur["temp"])
    cur["lead"] = _int(heat.get("lead"), 5, 60, cur["lead"])
    for car, slot in zip(heat.get("cars") if isinstance(heat.get("cars"), list) else [], cur["cars"]):
        if isinstance(car, dict):
            slot["name"] = car["name"].strip()[:40] if isinstance(car.get("name"), str) else ""
            eid = _entity(car.get("entity"))
            slot["entity"] = eid if eid.split(".", 1)[0] in HEAT_DOMAINS else ""
    names = raw.get("mode_names") if isinstance(raw.get("mode_names"), dict) else {}
    out["mode_names"] = {str(k)[:60]: v.strip()[:30] for k, v in list(names.items())[:20] if isinstance(v, str) and v.strip()}
    return out


def _energy(raw: dict) -> dict:
    """Seite „Energie“: Schalter, Speicher-Leistung (Sensor), Vorzeichen und getrennte Sensoren (energierechner.py)."""
    out = copy.deepcopy(DEFAULT_LAYOUT["energy"])
    for key in ("enabled", "grid_invert", "battery_invert", "house_calc"):  # battery_invert: nur bool, sonst None = automatisch
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    for key in ("battery_power", "grid_import", "grid_export", "battery_charge", "battery_discharge"):
        val = _entity(raw.get(key))
        out[key] = val if val.startswith("sensor.") and not val.startswith(("sensor.haus_netzleistung", "sensor.haus_speicherleistung", "sensor.haus_hausverbrauch")) else ""
    # Bis zu 3 PV-Anlagen und Akkus (Eintrag 0 nutzt die Sensoren oben, hier nur Name und Kapazität)
    def sens(v: Any) -> str:
        e = _entity(v)
        return e if e.startswith("sensor.") else ""

    def name(v: Any) -> str:
        return v.strip()[:24] if isinstance(v, str) else ""

    pvs, bats = raw.get("pvs"), raw.get("bats")
    # auch {"0": …, "1": …} annehmen (Pfad-Eingaben, die eine Liste als Objekt anlegen)
    pvs, bats = ([v.get(str(i)) for i in range(3)] if isinstance(v, dict) else v for v in (pvs, bats))
    for i, it in enumerate((pvs if isinstance(pvs, list) else [])[:3]):
        if isinstance(it, dict):
            out["pvs"][i] = {"name": name(it.get("name")), "e": sens(it.get("e")) if i else ""}
    for i, it in enumerate((bats if isinstance(bats, list) else [])[:3]):
        if isinstance(it, dict):
            kwh = it.get("kwh")
            out["bats"][i] = {"name": name(it.get("name")), "power": sens(it.get("power")) if i else "", "soc": sens(it.get("soc")) if i else "",
                              "kwh": round(float(kwh), 1) if isinstance(kwh, (int, float)) and not isinstance(kwh, bool) and 0 < kwh <= 1000 else 0,
                              "invert": it.get("invert") if i and isinstance(it.get("invert"), bool) else None}
    return out


_FACES = ("N", "NO", "O", "SO", "S", "SW", "W", "NW", "-")


def _shading(raw: dict) -> dict:
    """Beschattung: Schalter, Grenze für heiße Tage und Ausrichtung je Rollo."""
    out = copy.deepcopy(DEFAULT_LAYOUT["shading"])
    if isinstance(raw.get("enabled"), bool):
        out["enabled"] = raw["enabled"]
    out["hot"] = _int(raw.get("hot"), 18, 40, out["hot"])
    facing = raw.get("facing") if isinstance(raw.get("facing"), dict) else {}
    for eid, face in list(facing.items())[:300]:
        e = _entity(eid)
        if e.startswith("cover.") and face in _FACES:
            out["facing"][e] = face
    return out


def _weather_alerts(raw: dict) -> dict:
    """Wetterwarnungen: Schalter, DWD-Sensoren, Grenzen für Regen und Sturm, Regensensor, Markisen."""
    out = copy.deepcopy(DEFAULT_LAYOUT["weather_alerts"])
    for key in ("enabled", "rain", "wind"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    out["dwd"] = [e for e in (_entity(x) for x in raw.get("dwd", []) if isinstance(raw.get("dwd"), list)) if e.startswith("sensor.")][:6]
    out["dwd_min"] = _int(raw.get("dwd_min"), 1, 4, out["dwd_min"])
    out["rain_min"] = _int(raw.get("rain_min"), 15, 240, out["rain_min"])
    out["rain_mm"] = _num(raw.get("rain_mm"), 0.1, 10, out["rain_mm"])
    rs = _entity(raw.get("rain_sensor"))
    out["rain_sensor"] = rs if rs.startswith(("binary_sensor.", "sensor.")) else ""
    out["wind_kmh"] = _int(raw.get("wind_kmh"), 20, 150, out["wind_kmh"])
    out["awnings"] = [e for e in (_entity(x) for x in raw.get("awnings", []) if isinstance(raw.get("awnings"), list)) if e.startswith("cover.")][:20]
    return out


def _forecast(raw: dict) -> dict:
    """Karte „Vorhersage“: Schalter und Sensoren der Solarprognose (Energie)."""
    out = copy.deepcopy(DEFAULT_LAYOUT["forecast"])
    for key in ("enabled", "solar"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    for key in ("solar_today", "solar_tomorrow"):
        e = _entity(raw.get(key))
        out[key] = e if e.startswith("sensor.") else ""
    return out


def _listen(raw: dict) -> dict:
    """Einkauf und Pinnwand: Schalter und Art je To-do-Liste."""
    out = copy.deepcopy(DEFAULT_LAYOUT["listen"])
    for key in ("enabled", "page", "card", "header", "saver"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    lists = raw.get("lists") if isinstance(raw.get("lists"), dict) else {}
    for eid, kind in list(lists.items())[:100]:
        e = _entity(eid)
        if e.startswith("todo.") and kind in ("shop", "board", "list", "-"):
            out["lists"][e] = kind
    return out


def _essen(raw: dict) -> dict:
    """Essensplan: Schalter, geplante Mahlzeiten (mindestens eine) und Personenzahl."""
    out = copy.deepcopy(DEFAULT_LAYOUT["essen"])
    for key in ("enabled", "card", "saver", "ideas"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    if isinstance(raw.get("slots"), list) and (slots := [s for s in SLOTS if s in raw["slots"]]):
        out["slots"] = slots
    persons = raw.get("persons")
    if isinstance(persons, (int, float)) and not isinstance(persons, bool) and 1 <= persons <= 50:
        out["persons"] = int(persons)
    return out


_MEDIA_TYPES = ("music", "playlist", "album", "artist", "track", "radio", "channel", "url", "podcast", "audiobook", "video")


def _musik(raw: dict) -> dict:
    """Musik und Medien: Schalter, Art je Player, eigene Favoriten, Klingel- und Hausmodus-Kopplung."""
    out = copy.deepcopy(DEFAULT_LAYOUT["musik"])
    for key in ("enabled", "page", "mini", "room", "saver", "ma_favs"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    players = raw.get("players") if isinstance(raw.get("players"), dict) else {}
    for eid, kind in list(players.items())[:100]:
        e = _entity(eid)
        if e.startswith("media_player.") and kind in ("musik", "tv", "-"):
            out["players"][e] = kind
    if isinstance(raw.get("ma_user"), str):
        out["ma_user"] = raw["ma_user"].strip()[:60]
    favs = raw.get("favs") if isinstance(raw.get("favs"), list) else []
    for f in favs[:30]:
        if not isinstance(f, dict):
            continue
        cid = str(f.get("id", "")).strip()[:500] if isinstance(f.get("id"), str) else ""
        if not cid:
            continue
        name = str(f.get("n", "")).strip()[:40] if isinstance(f.get("n"), str) else ""
        typ = f.get("t") if f.get("t") in _MEDIA_TYPES else "music"
        out["favs"].append({"n": name or cid[:40], "id": cid, "t": typ})
    if raw.get("bell") in ("leiser", "pause", "aus"):
        out["bell"] = raw["bell"]
    out["bell_vol"] = _int(raw.get("bell_vol"), 0, 50, out["bell_vol"])
    out["bell_s"] = _int(raw.get("bell_s"), 10, 600, out["bell_s"])
    out["pause_modes"] = [m for m in HOUSE_MODES if isinstance(raw.get("pause_modes"), list) and m in raw["pause_modes"]]
    return out


def _durchsage(raw: dict) -> dict:
    """Durchsage: Schalter, Sprachausgabe, Lautstärke, Schnelltexte."""
    out = copy.deepcopy(DEFAULT_LAYOUT["durchsage"])
    for key in ("enabled", "gong", "nacht"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    tts = _entity(raw.get("tts"))
    out["tts"] = tts if tts.startswith("tts.") else ""
    out["vol"] = _int(raw.get("vol"), 5, 100, out["vol"])
    if isinstance(raw.get("texte"), list):
        out["texte"] = [t.strip()[:120] for t in raw["texte"] if isinstance(t, str) and t.strip()][:8]
    return out


def _termine(raw: dict) -> dict:
    """Müllabfuhr und Termine: Schalter, Vorlauf, Vorabend-Stunde, Art, Farbe und Name je Kalender."""
    out = copy.deepcopy(DEFAULT_LAYOUT["termine"])
    for key in ("enabled", "header", "saver", "page"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    out["days"] = _int(raw.get("days"), 1, 14, out["days"])
    out["evening"] = _int(raw.get("evening"), 12, 23, out["evening"])
    cals = raw.get("cals") if isinstance(raw.get("cals"), dict) else {}
    for eid, kind in list(cals.items())[:100]:
        e = _entity(eid)
        if e.startswith("calendar.") and kind in ("waste", "event", "-"):
            out["cals"][e] = kind
    colors = raw.get("colors") if isinstance(raw.get("colors"), dict) else {}
    for eid, color in list(colors.items())[:100]:
        e = _entity(eid)
        if e.startswith("calendar.") and isinstance(color, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", color):
            out["colors"][e] = color.lower()
    names = raw.get("names") if isinstance(raw.get("names"), dict) else {}
    for eid, name in list(names.items())[:100]:
        e = _entity(eid)
        if e.startswith("calendar.") and isinstance(name, str) and name.strip():
            out["names"][e] = name.strip()[:40]
    return out


_KINDS = ("wash", "dry", "dish", "other")
_UML = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})


def _appliances(raw: dict) -> dict:
    """Haushaltsgeräte: Schalter und Geräte mit Leistungs-, Energie-, Status-, Tür- und Restzeit-Entität."""
    out = copy.deepcopy(DEFAULT_LAYOUT["appliances"])
    for key in ("enabled", "auto"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    items, ids = [], set()
    for it in raw.get("items", [])[:12] if isinstance(raw.get("items"), list) else []:
        if not isinstance(it, dict):
            continue
        name = str(it.get("name", ""))[:40].strip() if isinstance(it.get("name"), str) else ""
        item = {
            "name": name,
            "kind": it.get("kind") if it.get("kind") in _KINDS else "",
            "power": _entity(it.get("power")),
            "energy": _entity(it.get("energy")),
            "status": _entity(it.get("status")),
            "door": _entity(it.get("door")),
            "remaining": _entity(it.get("remaining")),
            "start_w": _num(it.get("start_w"), 1, 2000, 10),
            "stop_w": _num(it.get("stop_w"), 0.5, 2000, 5),
            "stop_min": _int(it.get("stop_min"), 1, 60, 5),
        }
        if item["stop_w"] > item["start_w"]:
            item["stop_w"] = item["start_w"]
        base = re.sub(r"[^a-z0-9]+", "_", str(it.get("id") or name or item["power"].split(".")[-1] or "geraet").lower().translate(_UML)).strip("_")[:30] or "geraet"
        aid, n = base, 2
        while aid in ids:
            aid, n = f"{base}_{n}", n + 1
        ids.add(aid)
        items.append({"id": aid, **item})
    out["items"] = items
    return out


def _price(raw: dict) -> dict:
    """Strompreis: Sensor, Schalter und Preise in ct/kWh."""
    out = copy.deepcopy(DEFAULT_LAYOUT["price"])
    sensor = _entity(raw.get("sensor"))
    out["sensor"] = sensor if sensor.startswith("sensor.") else ""
    if isinstance(raw.get("use_sensor"), bool):
        out["use_sensor"] = raw["use_sensor"]
    out["fixed_ct"] = _num(raw.get("fixed_ct"), 0, 200, out["fixed_ct"])
    out["feed_in_ct"] = _num(raw.get("feed_in_ct"), 0, 100, out["feed_in_ct"])
    out["surcharge_ct"] = _num(raw.get("surcharge_ct"), -50, 100, out["surcharge_ct"])
    out["window_h"] = _int(raw.get("window_h"), 1, 12, out["window_h"])
    return out


def _water(raw: dict) -> dict:
    """Wasser & Gas: Zähler, Preise, Hauptventil."""
    out = copy.deepcopy(DEFAULT_LAYOUT["water"])
    if isinstance(raw.get("enabled"), bool):
        out["enabled"] = raw["enabled"]
    for key in ("meter", "gas"):
        e = _entity(raw.get(key))
        out[key] = e if e.startswith("sensor.") else ""
    valve = _entity(raw.get("valve"))
    out["valve"] = valve if valve.split(".")[0] in ("valve", "switch", "input_boolean") else ""
    out["price_m3"] = _num(raw.get("price_m3"), 0, 50, out["price_m3"])
    out["gas_ct"] = _num(raw.get("gas_ct"), 0, 100, out["gas_ct"])
    out["gas_kwh_m3"] = _num(raw.get("gas_kwh_m3"), 1, 20, out["gas_kwh_m3"])
    return out


def _lueftung(raw: dict) -> dict:
    """Lüftung: Karte zeigen, Hausmodus koppeln, Entitäten und Modi frei zuordnen (leer = automatisch)."""
    out = copy.deepcopy(DEFAULT_LAYOUT["lueftung"])
    for key in ("enabled", "house_mode"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    ents = raw.get("ents") if isinstance(raw.get("ents"), dict) else {}
    out["ents"] = {k: e for k in VENT_KEYS if (e := _entity(ents.get(k)))}
    modes = raw.get("modes") if isinstance(raw.get("modes"), dict) else {}
    out["modes"] = {k: v.strip()[:60] for k in VENT_MODES if isinstance(v := modes.get(k), str) and v.strip()}
    return out


def _nav_mobile(raw: dict, key: str = "nav_mobile") -> dict:
    """Feste Seiten auf dem Handy (nav_mobile) bzw. am Wandpanel (nav_wall): Anzahl (4–8) und Reihenfolge."""
    out = copy.deepcopy(DEFAULT_LAYOUT[key])
    count = raw.get("count")
    if isinstance(count, (int, float)) and not isinstance(count, bool):
        out["count"] = max(4, min(8, int(count)))
    if "pages" in raw:
        pages: list[str] = []
        for page in _str_list(raw.get("pages")):
            if page[:300] not in pages:
                pages.append(page[:300])
        out["pages"] = pages[:8]
    return out


def _nav_desktop(raw: dict) -> dict:
    """Leiste am Computer: Reihenfolge und ausgeblendete Einträge (Seiten-Schlüssel oder link:<Pfad>)."""
    out = copy.deepcopy(DEFAULT_LAYOUT["nav_desktop"])
    for key in ("order", "hidden"):
        if key in raw:
            keys: list[str] = []
            for page in _str_list(raw.get(key)):
                if page[:300] not in keys:
                    keys.append(page[:300])
            out[key] = keys[:60]
    return out


def _luft(raw: dict) -> dict:
    """Luftqualität: Schalter, CO₂-Grenzen (gelb unter rot), Minuten bis zur Meldung."""
    out = copy.deepcopy(DEFAULT_LAYOUT["luft"])
    for key in ("enabled", "hinweis", "cw300"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    out["co2_gelb"] = _int(raw.get("co2_gelb"), 400, 5000, out["co2_gelb"])
    out["co2_rot"] = max(out["co2_gelb"] + 50, _int(raw.get("co2_rot"), 450, 5000, out["co2_rot"]))
    out["alarm_min"] = _int(raw.get("alarm_min"), 0, 240, out["alarm_min"])
    return out


def _kameras(raw: dict) -> dict:
    """Kameras: Karte zeigen, Hausmodus koppeln, Kameras für den Privatsphäre-Modus, Schalter ohne Protect."""
    out = copy.deepcopy(DEFAULT_LAYOUT["kameras"])
    for key in ("enabled", "house_mode"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    out["privacy"] = [e for e in _str_list(raw.get("privacy")) if e.startswith("camera.")][:32]
    sw = raw.get("switches") if isinstance(raw.get("switches"), dict) else {}
    out["switches"] = {k: v for k, v in list(sw.items())[:32]
                       if isinstance(k, str) and k.startswith("camera.") and isinstance(v, str) and v.startswith("switch.")}
    return out


_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_TASK_ID = re.compile(r"^[a-z0-9_-]{1,24}$")


def _maintenance(raw: dict) -> dict:
    """Wartungsplaner: Schalter, Vorlauf und Aufgaben mit Intervall und Startdatum."""
    out = copy.deepcopy(DEFAULT_LAYOUT["maintenance"])
    if isinstance(raw.get("enabled"), bool):
        out["enabled"] = raw["enabled"]
    out["lead_days"] = _int(raw.get("lead_days"), 0, 90, out["lead_days"])
    if isinstance(raw.get("cw300"), bool):
        out["cw300"] = raw["cw300"]
    seen: set[str] = set()
    for i, t in enumerate(raw.get("tasks", [])[:50] if isinstance(raw.get("tasks"), list) else []):
        if not isinstance(t, dict):
            continue
        tid = str(t.get("id", "")).lower()
        if not _TASK_ID.match(tid) or tid in seen:
            tid = f"w{i}"
            while tid in seen:
                tid += "x"
        seen.add(tid)
        ic = str(t.get("icon", ""))[:60]
        since = str(t.get("since", ""))[:10]
        sensor = str(t.get("sensor", ""))[:255]
        try:
            since_h = round(float(t["since_hours"]), 2) if t.get("since_hours") not in (None, "") else None
        except (TypeError, ValueError):
            since_h = None
        if since_h is not None and not 0 <= since_h < 1e9:
            since_h = None
        out["tasks"].append({
            "id": tid,
            "title": str(t.get("title", ""))[:60],
            "icon": ic if ic.startswith("mdi:") else "mdi:wrench-clock",
            "interval": _int(t.get("interval"), 1, 120, 12),
            "unit": t.get("unit") if t.get("unit") in MAINT_UNITS else "monate",
            "since": since if _DATE.match(since) else "",
            "note": str(t.get("note", ""))[:200],
            "mode": t.get("mode") if t.get("mode") in MAINT_MODES else "zeit",
            "sensor": sensor if _ENTITY.match(sensor) else "",
            "hours": _int(t.get("hours"), 1, 100000, 1000),
            "since_hours": since_h,
        })
    return out


def _wallpanel(raw: dict) -> dict:
    """Wandpanel: Zeiten in Minuten (0 = nie), Schalter, Wetter und Bewegungsmelder."""
    out = copy.deepcopy(DEFAULT_LAYOUT["wallpanel"])
    out["saver_min"] = _int(raw.get("saver_min"), 0, 240, out["saver_min"])
    out["black_min"] = _int(raw.get("black_min"), 0, 600, out["black_min"])
    out["return_min"] = _int(raw.get("return_min"), 0, 240, out["return_min"])
    for key in ("fullscreen", "hide_sidebar", "wake_alarm", "alarm_plan", "night_dim", "big_font", "wander",
                "sv_date", "sv_weather", "sv_forecast", "sv_pv", "sv_mode", "sv_appl", "sv_shade", "sv_status",
                "photo_caption"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    for key in ("night_from", "night_to"):
        v = str(raw.get(key) or "")
        if re.fullmatch(r"([01]?\d|2[0-3]):[0-5]\d", v):
            out[key] = v.zfill(5)
    if raw.get("clock_size") in ("l", "m", "s"):
        out["clock_size"] = raw["clock_size"]
    ind = str(raw.get("sv_indoor") or "")[:100]
    out["sv_indoor"] = ind if re.fullmatch(r"[a-z0-9_]*", ind) else ""
    w = _entity(raw.get("weather"))
    out["weather"] = w if w.startswith("weather.") else ""
    out["wake_entity"] = _entity(raw.get("wake_entity"))
    link = str(raw.get("photos") or "").strip()[:300]
    out["photos"] = link if re.fullmatch(r"[A-Za-z0-9:/._#;?=&%-]*", link) else ""
    out["photo_sec"] = _int(raw.get("photo_sec"), 5, 3600, out["photo_sec"])
    return out


def _link_mode(link: dict) -> str:
    """theme = Original mit Haus-Farben, embed = Original-Farben, open = eigene Seite."""
    return link["mode"] if link.get("mode") in ("theme", "embed", "open") else "theme"


def sanitize(raw: Any) -> dict:
    """Unbekannte Schlüssel verwerfen, Typen prüfen, Standardwerte ergänzen."""
    result = copy.deepcopy(DEFAULT_LAYOUT)
    if not isinstance(raw, dict):
        return result

    for key in _LIST_OF_STR:
        if key in raw:
            result[key] = _str_list(raw[key])

    if isinstance(raw.get("pins"), dict):
        result["pins"] = {
            str(area): _str_list(ents)
            for area, ents in raw["pins"].items()
            if isinstance(area, str)
        }

    if isinstance(raw.get("header"), dict):
        for key in result["header"]:
            val = raw["header"].get(key, "")
            result["header"][key] = val if isinstance(val, str) else ""

    if isinstance(raw.get("links"), list):
        links = []
        for link in raw["links"][:12]:
            if not isinstance(link, dict) or not isinstance(link.get("path"), str):
                continue
            links.append(
                {
                    "title": str(link.get("title", ""))[:40],
                    "icon": str(link.get("icon", "mdi:link")) or "mdi:link",
                    # Protect Visualisierung liegt unter /protect (alter Standard-Link zeigte ins Leere)
                    "path": "/protect" if link["path"] == "/protect-visualisierung" else link["path"][:200],
                    "embed": _link_mode(link) != "open",
                    "mode": _link_mode(link),
                }
            )
        result["links"] = links

    for key in ("show_energy_sensors", "show_other", "show_trends", "glass"):
        if isinstance(raw.get(key), bool):
            result[key] = raw[key]

    interval = raw.get("camera_interval")
    if isinstance(interval, (int, float)) and not isinstance(interval, bool):
        result["camera_interval"] = int(min(max(interval, 3), 120))

    for key in ("battery_critical", "battery_low"):
        val = raw.get(key)
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            result[key] = int(min(max(val, 1), 99))
    if result["battery_low"] < result["battery_critical"]:
        result["battery_low"] = result["battery_critical"]

    if isinstance(raw.get("alerts"), dict):
        result["alerts"] = _alerts(raw["alerts"])

    if isinstance(raw.get("push"), dict):
        result["push"] = _push(raw["push"])
    if isinstance(raw.get("escalation"), dict):
        result["escalation"] = _escalation(raw["escalation"])
    if isinstance(raw.get("alarm_actions"), list):
        result["alarm_actions"] = _actions(raw["alarm_actions"])
    if isinstance(raw.get("house_mode"), dict):
        result["house_mode"] = _house_mode(raw["house_mode"])
    if isinstance(raw.get("pin"), dict):
        pn = raw["pin"]
        for key in ("door", "disarm", "arm"):
            if isinstance(pn.get(key), bool):
                result["pin"][key] = pn[key]
        if pn.get("scope") in ("wall", "all"):
            result["pin"]["scope"] = pn["scope"]
    if isinstance(raw.get("presence_sim"), dict):
        result["presence_sim"] = _presence_sim(raw["presence_sim"])
    if isinstance(raw.get("heim"), dict):
        result["heim"] = _heim(raw["heim"])
    if isinstance(raw.get("standort"), dict):
        result["standort"] = _standort(raw["standort"])
    if isinstance(raw.get("verkehr"), dict):
        result["verkehr"] = _verkehr(raw["verkehr"])
    if isinstance(raw.get("sauger"), dict):
        result["sauger"] = _sauger(raw["sauger"])
    if isinstance(raw.get("doorbell"), dict):
        db = raw["doorbell"]
        out = copy.deepcopy(DEFAULT_LAYOUT["doorbell"])
        for key in ("enabled", "snapshots"):
            if isinstance(db.get(key), bool):
                out[key] = db[key]
        for key in ("entity", "camera", "lock"):
            if isinstance(db.get(key), str):
                out[key] = db[key].strip()[:120]
        out["timeout"] = _int(db.get("timeout"), 10, 600, out["timeout"])
        out["pulse"] = _int(db.get("pulse"), 0, 30, out["pulse"])
        result["doorbell"] = out
    if isinstance(raw.get("heating"), dict):
        result["heating"] = _heating(raw["heating"])
    if isinstance(raw.get("wallpanel"), dict):
        result["wallpanel"] = _wallpanel(raw["wallpanel"])
    if isinstance(raw.get("gewohnheiten"), dict) and isinstance(raw["gewohnheiten"].get("enabled"), bool):
        result["gewohnheiten"]["enabled"] = raw["gewohnheiten"]["enabled"]
    if isinstance(raw.get("wecken"), dict):
        result["wecken"] = sanitize_wecken(raw["wecken"])
    if isinstance(raw.get("wallbox"), dict):
        result["wallbox"] = _wallbox(raw["wallbox"])
    if isinstance(raw.get("shading"), dict):
        result["shading"] = _shading(raw["shading"])
    if isinstance(raw.get("energy"), dict):
        result["energy"] = _energy(raw["energy"])
    if isinstance(raw.get("forecast"), dict):
        result["forecast"] = _forecast(raw["forecast"])
    if isinstance(raw.get("weather_alerts"), dict):
        result["weather_alerts"] = _weather_alerts(raw["weather_alerts"])
    if isinstance(raw.get("price"), dict):
        result["price"] = _price(raw["price"])
    if isinstance(raw.get("water"), dict):
        result["water"] = _water(raw["water"])
    if isinstance(raw.get("nav_mobile"), dict):
        result["nav_mobile"] = _nav_mobile(raw["nav_mobile"])
    if isinstance(raw.get("nav_wall"), dict):
        result["nav_wall"] = _nav_mobile(raw["nav_wall"], "nav_wall")
    if isinstance(raw.get("nav_desktop"), dict):
        result["nav_desktop"] = _nav_desktop(raw["nav_desktop"])
    if isinstance(raw.get("lueftung"), dict):
        result["lueftung"] = _lueftung(raw["lueftung"])
    if isinstance(raw.get("kameras"), dict):
        result["kameras"] = _kameras(raw["kameras"])
    if isinstance(raw.get("luft"), dict):
        result["luft"] = _luft(raw["luft"])
    if isinstance(raw.get("termine"), dict):
        result["termine"] = _termine(raw["termine"])
    if isinstance(raw.get("listen"), dict):
        result["listen"] = _listen(raw["listen"])
    if isinstance(raw.get("essen"), dict):
        result["essen"] = _essen(raw["essen"])
    if isinstance(raw.get("musik"), dict):
        result["musik"] = _musik(raw["musik"])
    if isinstance(raw.get("durchsage"), dict):
        result["durchsage"] = _durchsage(raw["durchsage"])
    if isinstance(raw.get("appliances"), dict):
        result["appliances"] = _appliances(raw["appliances"])
    if isinstance(raw.get("maintenance"), dict):
        result["maintenance"] = _maintenance(raw["maintenance"])
    if isinstance(raw.get("displays"), list):
        result["displays"] = sanitize_displays(raw["displays"])
    if isinstance(raw.get("scenes"), dict):
        result["scenes"] = sanitize_scenes(raw["scenes"])
    if isinstance(raw.get("grundriss"), dict):
        result["grundriss"] = sanitize_grundriss(raw["grundriss"])
    if isinstance(raw.get("hauspaket"), dict):
        result["hauspaket"] = sanitize_hauspaket(raw["hauspaket"])
    if isinstance(raw.get("hausbau"), dict):
        result["hausbau"] = sanitize_hausbau(raw["hausbau"])
    if isinstance(raw.get("confirm_quick"), bool):
        result["confirm_quick"] = raw["confirm_quick"]
    if isinstance(raw.get("setup"), dict) and isinstance(raw["setup"].get("done"), bool):
        result["setup"]["done"] = raw["setup"]["done"]
    if raw.get("header_style") in ("chips", "kompakt", "satz", "leiste"):
        result["header_style"] = raw["header_style"]
    if raw.get("overview_style") in ("auto", "haus", "cockpit", "spalten", "fokus", "grundriss"):
        result["overview_style"] = raw["overview_style"]
    if raw.get("density") in ("kompakt", "komfort"):
        result["density"] = raw["density"]

    if isinstance(raw.get("start_view"), str):
        result["start_view"] = raw["start_view"][:60]

    return result


class LayoutStore:
    """Hält die Layout-Einstellungen und benachrichtigt offene Panels."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._store: Store[dict] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._data: dict = copy.deepcopy(DEFAULT_LAYOUT)
        self._listeners: set[Callable[[dict], None]] = set()

    async def async_load(self) -> None:
        raw = await self._store.async_load()
        # Installationen von vor dem Einrichtungsassistenten: schon eingerichtet, Assistent nicht ungefragt zeigen
        if isinstance(raw, dict) and raw and "setup" not in raw:
            raw = {**raw, "setup": {"done": True}}
        self._data = sanitize(raw)

    @property
    def data(self) -> dict:
        return self._data

    async def async_patch(self, changes: list[dict]) -> dict:
        """Nur die geänderten Einstellungen in den aktuellen Stand übernehmen.

        Jede Änderung ist ``{"path": [...], "value": x}`` oder ``{"path": [...], "delete": True}``; der Pfad führt
        über Schlüssel von Objekten (Listen werden als Ganzes ersetzt). So überschreibt ein zweites Gerät mit älterem
        Stand nichts, was es selbst nicht angefasst hat.
        """
        data = copy.deepcopy(self._data)
        for change in changes:
            path = change.get("path")
            if not isinstance(path, list) or not path or len(path) > 8 or not all(isinstance(k, str) for k in path):
                continue
            node = data
            for key in path[:-1]:
                if not isinstance(node.get(key), dict):
                    node[key] = {}
                node = node[key]
            if change.get("delete"):
                node.pop(path[-1], None)
            elif "value" in change:
                node[path[-1]] = copy.deepcopy(change["value"])
        return await self.async_save(data)

    async def async_save(self, raw: Any) -> dict:
        self._data = sanitize(raw)
        await self._store.async_save(self._data)
        for listener in list(self._listeners):
            listener(self._data)
        return self._data

    @callback
    def async_add_listener(self, listener: Callable[[dict], None]) -> Callable[[], None]:
        self._listeners.add(listener)

        @callback
        def _remove() -> None:
            self._listeners.discard(listener)

        return _remove
