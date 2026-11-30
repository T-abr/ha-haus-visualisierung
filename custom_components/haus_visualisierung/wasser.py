"""Wasser: Warnregel „Dauerfluss nachts“ (ausgewertet über alerts.py) und Erkennung der Wasserzähler.

Ein Zählerstand (m³, L; state_class total/total_increasing) gilt als „Wasser läuft“, solange er spätestens alle
FLOW_GAP Sekunden steigt; ein Durchflusssensor (l/min, m³/h …), solange er über 0 liegt. Läuft im Nachtfenster
(Standard 0–5 Uhr) mindestens `flow_min` Minuten am Stück Wasser, meldet die Regel eine Warnung. Sie bleibt, bis
das Wasser steht, auch wenn das Fenster inzwischen vorbei ist. Der Beginn eines Laufs steht nur im Speicher;
nach einem Neustart zählt die Dauer neu. Die Erkennung entspricht `waterMeters` in frontend/modules/wasser.js.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Any

from homeassistant.core import HomeAssistant, State

FLOW_GAP = 5 * 60
METER_CLASSES = ("total", "total_increasing")
FLOW_UNIT_RE = re.compile(r"/\s*(s|min|h)$", re.IGNORECASE)


def _num(st: State | None) -> float | None:
    if st is None:
        return None
    try:
        v = float(st.state)
    except (TypeError, ValueError):
        return None
    return v if v == v and v not in (float("inf"), float("-inf")) else None


def is_flow(st: State) -> bool:
    """Durchflusssensor statt Zählerstand?"""
    unit = str(st.attributes.get("unit_of_measurement") or "")
    return st.attributes.get("device_class") == "volume_flow_rate" or bool(FLOW_UNIT_RE.search(unit))


def water_meters(hass: HomeAssistant, layout: dict) -> list[str]:
    """Wasserzähler für die Regel: eingestellter Zähler, sonst alle Sensoren mit Geräteklasse „water“ und Summe."""
    meter = ((layout.get("water") or {}).get("meter") or "").strip()
    if meter:
        return [meter] if hass.states.get(meter) else []
    return sorted(st.entity_id for st in hass.states.async_all("sensor")
                  if st.attributes.get("device_class") == "water" and st.attributes.get("state_class") in METER_CLASSES)


def _hm(s: Any, default: str) -> tuple[int, int]:
    try:
        h, m = str(s or default).split(":")[:2]
        return max(0, min(23, int(h))), max(0, min(59, int(m)))
    except (TypeError, ValueError):
        h, m = default.split(":")
        return int(h), int(m)


def window_start(now: datetime, start: str, end: str) -> datetime | None:
    """Beginn des laufenden Nachtfensters (Ortszeit) oder None, wenn gerade keins läuft. Auch über Mitternacht."""
    (sh, sm), (eh, em) = _hm(start, "00:00"), _hm(end, "05:00")
    s = now.replace(hour=sh, minute=sm, second=0, microsecond=0)
    e = now.replace(hour=eh, minute=em, second=0, microsecond=0)
    if s == e:
        return None
    if s < e:
        return s if s <= now < e else None
    if now >= s:
        return s
    return s - timedelta(days=1) if now < e else None


class FlowWatch:
    """Läufe je Sensor: {since, last, val, hit}."""

    def __init__(self) -> None:
        self._runs: dict[str, dict[str, Any]] = {}

    def clear(self) -> None:
        self._runs.clear()

    def _observe(self, eid: str, st: State | None, now: float) -> dict | None:
        """Lauf fortschreiben; Ergebnis: der Lauf, solange Wasser fließt, sonst None."""
        v = _num(st)
        if st is None or v is None:
            self._runs.pop(eid, None)
            return None
        r = self._runs.get(eid)
        if is_flow(st):
            if v <= 0:
                self._runs.pop(eid, None)
                return None
            if r is None or r.get("since") is None:
                r = self._runs[eid] = {"since": now, "last": now, "val": v}
            r["last"] = now
            return r
        t = st.last_changed.timestamp()
        if r is None:
            # erster Blick auf den Zähler: ob gerade Wasser läuft, zeigt erst der nächste Anstieg
            self._runs[eid] = {"since": None, "last": None, "val": v}
            return None
        if v > r["val"]:
            if r["last"] is None or t - r["last"] > FLOW_GAP:
                r["since"], r["hit"] = t, False
            r["last"], r["val"] = t, v
        elif v < r["val"]:
            r["val"] = v  # Zähler zurückgesetzt (z. B. Tageszähler um Mitternacht)
        if r["last"] is None or now - r["last"] > FLOW_GAP:
            r["since"], r["last"], r["hit"] = None, None, False
            return None
        return r

    def alerts(self, eids: list[str], get, cfg: dict, now: float, local: datetime) -> list[tuple[str, float]]:
        """Sensoren mit Dauerfluss als (Entität, Beginn des Laufs)."""
        out: list[tuple[str, float]] = []
        minutes = max(1, int(cfg.get("flow_min") or 30))
        ws = window_start(local, cfg.get("flow_from") or "00:00", cfg.get("flow_to") or "05:00")
        for e in eids:
            r = self._observe(e, get(e), now)
            if r is None or r.get("since") is None:
                continue
            if not r.get("hit") and ws is not None and now - max(r["since"], ws.timestamp()) >= minutes * 60:
                r["hit"] = True
            if r.get("hit"):
                out.append((e, r["since"]))
        for e in [e for e in self._runs if e not in eids]:
            self._runs.pop(e, None)
        return out
