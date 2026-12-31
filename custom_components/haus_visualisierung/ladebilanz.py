"""Kosten und Sonnenanteil der Ladungen je Monat, aus den Ladevorgängen von evcc (Integration „evcc☀🚘“).

evcc schreibt zu jedem Ladevorgang Energie, Sonnenanteil und Preis mit (eigener Strom zählt dort mit der entgangenen
Einspeisevergütung). Die Integration hält diese Liste ohnehin im Speicher; hier wird sie nur je Monat zusammengezählt.
Ein laufender Ladevorgang kommt erst dazu, wenn das Laden endet.
"""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any

from homeassistant.util import dt as dt_util

MONTHS = 12


def _f(v: Any) -> float | None:
    return float(v) if isinstance(v, int | float) and not isinstance(v, bool) and math.isfinite(v) else None


def bilanz(sessions: list, now: datetime, others: set[str] | None = None) -> list[dict]:
    """Letzte zwölf Monate, neuester zuerst: [{m: "2026-12", n, kwh, sun, cost, ct}]; leer ohne Ladungen.

    ``others``: Namen der übrigen Ladepunkte (deren Ladungen zählen nicht; umbenannte frühere schon).
    ``sun`` in % (nach Energie gewichtet), ``cost`` gesamt, ``ct`` je kWh; None, wenn evcc dazu nichts weiß.
    """
    first = now.year * 12 + now.month - 1 - (MONTHS - 1)
    acc: dict[int, dict[str, float]] = {}
    for s in sessions:
        if not isinstance(s, dict) or s.get("loadpoint") in (others or set()):
            continue
        at, kwh = dt_util.parse_datetime(str(s.get("created") or "")), _f(s.get("chargedEnergy"))
        if at is None or not kwh or kwh <= 0:
            continue
        at = dt_util.as_local(at)
        i = at.year * 12 + at.month - 1
        if not first <= i <= first + MONTHS - 1:
            continue
        a = acc.setdefault(i, dict.fromkeys(("n", "kwh", "sun", "sun_kwh", "cost", "cost_kwh"), 0.0))
        a["n"] += 1
        a["kwh"] += kwh
        if (sun := _f(s.get("solarPercentage"))) is not None:
            a["sun"] += kwh * sun
            a["sun_kwh"] += kwh
        if (price := _f(s.get("price"))) is not None:
            a["cost"] += price
            a["cost_kwh"] += kwh
    return [{"m": f"{i // 12}-{i % 12 + 1:02d}", "n": int(a["n"]), "kwh": round(a["kwh"], 1),
             "sun": round(a["sun"] / a["sun_kwh"]) if a["sun_kwh"] else None,
             "cost": round(a["cost"], 2) if a["cost_kwh"] else None,
             "ct": round(a["cost"] / a["cost_kwh"] * 100, 1) if a["cost_kwh"] else None}
            for i, a in sorted(acc.items(), reverse=True)]
