"""Temperatur-Warnregeln (ausgewertet über alerts.py): „Kühlgerät zu warm“, „Frostgefahr“ und „Hitze im Raum“.

Erkennung (wie `tempDetect` in frontend/modules/alarmsensoren.js):
- Kühlgeräte: Temperatursensoren mit Kühlschrank, Gefrier, Tiefkühl, Truhe … im Namen oder Label „Haus Kühlgerät“
  (`haus_kuehlgeraet`). Gefriergeräte (Gefrier, Tiefkühl, Truhe, Freezer) haben eine eigene Grenze.
- Frost: Raumtemperatur von Räumen wie Garage, Keller, Gartenhaus, Werkstatt (Name) bzw. Bereichen mit Label
  „Haus Frost“ (`haus_frost`), dazu Temperatursensoren mit diesem Label.
- Hitze: Raumtemperatur der Innenräume ohne die Frost-Räume.

Gemeldet wird erst, wenn der Wert `temp_min` Minuten am Stück jenseits der Grenze liegt (Tür kurz offen,
Sonne kurz auf dem Fühler); Entwarnung 1 °C zurück. Der Beginn steht nur im Speicher, nach einem Neustart zählt
die Dauer neu.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

from homeassistant.core import State

FRIDGE_RE = re.compile(
    r"(k(ü|ue)hlschrank|k(ü|ue)hltruhe|k(ü|ue)hlger(ä|ae)t|k(ü|ue)hlbox|k(ü|ue)hlraum|gefrier|tiefk(ü|ue)hl|fridge|freezer|refrigerator)",
    re.IGNORECASE)
FREEZER_RE = re.compile(r"(gefrier|tiefk(ü|ue)hl|truhe|freezer)", re.IGNORECASE)
FROST_RE = re.compile(r"(garage|keller|gartenhaus|gartenh(ü|ue)tte|werkstatt|wintergarten|schuppen|carport|dachboden|abstellraum)",
                      re.IGNORECASE)
HYST = 1.0
# Standardgrenzen in °C (alerts.<Schlüssel>)
LIMITS = {"fridge_max": 8, "freezer_max": -12, "frost_min": 3, "heat_max": 28}


def _num(st: State | None) -> float | None:
    if st is None:
        return None
    try:
        v = float(st.state)
    except (TypeError, ValueError):
        return None
    return v if v == v and v not in (float("inf"), float("-inf")) else None


def _de(v: float) -> str:
    t = f"{v:.1f}"
    return (t[:-2] if t.endswith(".0") else t).replace(".", ",")


def is_freezer(st: State | None, eid: str) -> bool:
    return bool(FREEZER_RE.search(f"{eid} {(st.attributes.get('friendly_name') if st else '') or ''}"))


def fridge_sensors(states: list[State], labelled: set[str]) -> list[str]:
    """Temperatursensoren von Kühl- und Gefriergeräten (Name oder Label „Haus Kühlgerät“)."""
    return sorted(st.entity_id for st in states if st.attributes.get("device_class") == "temperature" and (
        st.entity_id in labelled or FRIDGE_RE.search(f"{st.entity_id} {st.attributes.get('friendly_name') or ''}")))


def limit_of(cfg: dict, key: str) -> float:
    v = cfg.get(key)
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else float(LIMITS[key])


class TempWatch:
    """Merkt sich je Regel und Sensor, seit wann der Wert jenseits der Grenze liegt."""

    def __init__(self) -> None:
        self._runs: dict[str, dict[str, Any]] = {}  # "rule:eid" → {"since": Zeitpunkt, "on": gemeldet}

    def clear(self, rule: str | None = None) -> None:
        if rule is None:
            self._runs.clear()
        else:
            for k in [k for k in self._runs if k.startswith(f"{rule}:")]:
                del self._runs[k]

    def check(self, rule: str, eid: str, value: float | None, limit: float, above: bool, now: float, wait: float) -> bool:
        """True, sobald der Wert `wait` Sekunden jenseits der Grenze liegt; bleibt bis 1 °C zurück."""
        key = f"{rule}:{eid}"
        prev = self._runs.get(key)
        active = bool(prev and prev["on"])
        if value is None:
            self._runs.pop(key, None)
            return False
        beyond = value > limit if above else value < limit
        holding = active and (value > limit - HYST if above else value < limit + HYST)
        if not (beyond or holding):
            self._runs.pop(key, None)
            return False
        since = prev["since"] if prev else now
        on = active or now - since >= wait
        self._runs[key] = {"since": since, "on": on}
        return on

    def alerts(self, rule: str, eids: list[str], get: Callable[[str], State | None], cfg: dict, now: float,
               name: Callable[[str], str], room: Callable[[str], Any]) -> list[tuple]:
        """Meldungen einer Regel: (key, level, title, detail, icon, eid, to)."""
        w = cfg.get("temp_min", 30)
        wait = max(0, w if isinstance(w, (int, float)) and not isinstance(w, bool) else 30) * 60
        out: list[tuple] = []
        seen = set()
        for e in eids:
            st = get(e)
            v = _num(st)
            seen.add(f"{rule}:{e}")
            r = room(e)
            to = f"raum/{r.area_id}" if r else ""
            if rule == "fridge":
                freezer = is_freezer(st, e)
                limit = limit_of(cfg, "freezer_max" if freezer else "fridge_max")
                if self.check(rule, e, v, limit, True, now, wait):
                    out.append((f"fridge:{e}", "warn", f"{'Gefriergerät' if freezer else 'Kühlschrank'} zu warm · {name(e)}",
                                f"{_de(v)} °C, Grenze {_de(limit)} °C", "mdi:fridge-alert-outline", e, to))
            elif rule == "frost":
                limit = limit_of(cfg, "frost_min")
                if self.check(rule, e, v, limit, False, now, wait):
                    title = r.name if r and e == getattr(r, "temp_id", None) else name(e)
                    out.append((f"frost:{e}", "warn", f"Frostgefahr · {title}", f"{_de(v)} °C, unter {_de(limit)} °C",
                                "mdi:snowflake-alert", e, to))
            elif rule == "heat":
                limit = limit_of(cfg, "heat_max")
                if self.check(rule, e, v, limit, True, now, wait):
                    title = r.name if r and e == getattr(r, "temp_id", None) else name(e)
                    out.append((f"hot:{e}", "info", f"Hitze · {title}", f"{_de(v)} °C, über {_de(limit)} °C",
                                "mdi:thermometer-high", e, to))
        for k in [k for k in self._runs if k.startswith(f"{rule}:") and k not in seen]:
            del self._runs[k]
        return out
