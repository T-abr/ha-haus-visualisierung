"""Kosten und Sonnenanteil der Ladungen je Monat (Wallbox-Karte) und je Kalenderjahr (Jahresrückblick), aus den Ladevorgängen von evcc (Integration „evcc☀🚘“).

evcc schreibt zu jedem Ladevorgang Energie, Sonnenanteil und Preis mit (eigener Strom zählt dort mit der entgangenen
Einspeisevergütung). Die Integration hält diese Liste ohnehin im Speicher; hier wird sie nur je Monat zusammengezählt.
Ein laufender Ladevorgang kommt erst dazu, wenn das Laden endet.
"""

from __future__ import annotations

import math
from collections.abc import Iterator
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
    last = now.year * 12 + now.month - 1
    return [{"m": f"{i // 12}-{i % 12 + 1:02d}", **_werte(a)}
            for i, a in sorted(_monate(sessions, last - MONTHS + 1, last, others).items(), reverse=True)]


def jahresbilanz(sessions: list, jahr: int, others: set[str] | None = None) -> dict | None:
    """Ein Kalenderjahr: {n, kwh, sun, cost, ct, best: {m, sun} | None, autos: [{name, n, kwh, sun}]}; None ohne Ladungen.

    ``best`` ist der Monat mit dem höchsten Sonnenanteil, ``autos`` nach Energie sortiert. ``name`` ist leer bei Ladungen, zu denen evcc
    kein Auto kennt.
    """
    monate = _monate(sessions, jahr * 12, jahr * 12 + 11, others)
    if not monate:
        return None
    gesamt = _leer()
    for a in monate.values():
        _dazu(gesamt, a)
    sonnig = [(a["sun"] / a["sun_kwh"], i) for i, a in monate.items() if a["sun_kwh"]]
    autos: dict[str, dict[str, float]] = {}
    for _i, name, werte in _ladungen(sessions, jahr * 12, jahr * 12 + 11, others):
        _dazu(autos.setdefault(name, _leer()), werte)
    return {**_werte(gesamt),
            "best": {"m": max(sonnig)[1] % 12 + 1, "sun": round(max(sonnig)[0])} if sonnig else None,
            "autos": [{"name": n, **{k: v for k, v in _werte(a).items() if k in ("n", "kwh", "sun")}}
                      for n, a in sorted(autos.items(), key=lambda x: -x[1]["kwh"])]}


def _leer() -> dict[str, float]:
    return dict.fromkeys(("n", "kwh", "sun", "sun_kwh", "cost", "cost_kwh"), 0.0)


def _dazu(a: dict[str, float], b: dict[str, float]) -> None:
    for k, v in b.items():
        a[k] += v


def _werte(a: dict[str, float]) -> dict:
    return {"n": int(a["n"]), "kwh": round(a["kwh"], 1),
            "sun": round(a["sun"] / a["sun_kwh"]) if a["sun_kwh"] else None,
            "cost": round(a["cost"], 2) if a["cost_kwh"] else None,
            "ct": round(a["cost"] / a["cost_kwh"] * 100, 1) if a["cost_kwh"] else None}


def _monate(sessions: list, first: int, last: int, others: set[str] | None) -> dict[int, dict[str, float]]:
    """Summen je Monat (Jahr × 12 + Monat − 1)."""
    acc: dict[int, dict[str, float]] = {}
    for i, _name, werte in _ladungen(sessions, first, last, others):
        _dazu(acc.setdefault(i, _leer()), werte)
    return acc


def _ladungen(sessions: list, first: int, last: int, others: set[str] | None) -> Iterator[tuple[int, str, dict[str, float]]]:
    """Gültige Ladevorgänge der Monate first bis last als (Monat, Auto, Werte)."""
    for s in sessions:
        if not isinstance(s, dict) or s.get("loadpoint") in (others or set()):
            continue
        at, kwh = dt_util.parse_datetime(str(s.get("created") or "")), _f(s.get("chargedEnergy"))
        if at is None or not kwh or kwh <= 0:
            continue
        at = dt_util.as_local(at)
        i = at.year * 12 + at.month - 1
        if not first <= i <= last:
            continue
        a = {**_leer(), "n": 1.0, "kwh": kwh}
        if (sun := _f(s.get("solarPercentage"))) is not None:
            a["sun"], a["sun_kwh"] = kwh * sun, kwh
        if (price := _f(s.get("price"))) is not None:
            a["cost"], a["cost_kwh"] = price, kwh
        yield i, str(s.get("vehicle") or "").strip(), a
