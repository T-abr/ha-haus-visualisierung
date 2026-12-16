"""Energie-Rechner: Leistungssensoren, die eine Anlage nicht fertig liefert (für Systeme ohne Solar-Visualisierung).

- ``sensor.haus_netzleistung``: Netz mit Vorzeichen (Bezug positiv, Einspeisung negativ) aus zwei getrennten Sensoren
  (``energy.grid_import`` − ``energy.grid_export``), wie viele Wechselrichter und Zähler sie melden.
- ``sensor.haus_speicherleistung``: Speicher mit Vorzeichen (Laden positiv) aus ``energy.battery_charge`` −
  ``energy.battery_discharge``.
- ``sensor.haus_hausverbrauch``: PV + Netz − Speicher (Schalter ``energy.house_calc``), für Anlagen ohne eigenen
  Verbrauchssensor. Quellen je Wert: Einstellung, dann die beiden Sensoren oben, dann Label (``haus_pv``, ``haus_netz``,
  ``haus_akku_leistung``), zuletzt die Leistung aus dem Energie-Dashboard; Vorzeichen wie auf der Seite „Energie“
  (``energy.grid_invert``/``battery_invert`` gelten nicht für die eigenen Sensoren oben; ``battery_invert`` = None heißt
  automatisch: an für die Speicherleistung aus dem Energie-Dashboard, dort ist Entladen positiv). Die genutzten Sensoren stehen
  im Attribut ``quellen``. Weitere PV-Anlagen und Akkus (``energy.pvs``/``energy.bats`` ab Eintrag 2, sonst automatisch
  aus derselben Quelle wie die erste Anlage, siehe ``more``) zählen in der Summe mit.

Einen Sensor gibt es nur, solange er eingestellt ist; ohne Einstellung wird er entfernt. Bestehende Einrichtungen
(Solar-Visualisierung, Sensoren mit Vorzeichen) bleiben so unverändert. Das Panel (solar.js, energie.js), die
Wanddisplays (display_daten.py) und die Energiewacht nehmen die Sensoren automatisch, wenn nichts anderes eingestellt
ist. Alle Werte in W; fehlt ein Eingang, ist der Sensor „nicht verfügbar“.
"""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant, State

from .erkennung import labelled

GRID_ID = "sensor.haus_netzleistung"
BAT_ID = "sensor.haus_speicherleistung"
HOUSE_ID = "sensor.haus_hausverbrauch"
# Schlüssel → (Entitäts-ID, Name, Symbol)
KINDS = {
    "grid": (GRID_ID, "Haus Netzleistung", "mdi:transmission-tower"),
    "bat": (BAT_ID, "Haus Speicherleistung", "mdi:home-battery-outline"),
    "house": (HOUSE_ID, "Haus Hausverbrauch", "mdi:home-lightning-bolt-outline"),
}


def _ok(hass: HomeAssistant, e: Any) -> str:
    return e if isinstance(e, str) and e.startswith("sensor.") and hass.states.get(e) else ""


def wanted(layout: dict) -> set[str]:
    """Welche Sensoren eingestellt sind (grid, bat, house)."""
    E = layout.get("energy") or {}
    out = set()
    if E.get("grid_import") and E.get("grid_export"):
        out.add("grid")
    if E.get("battery_charge") and E.get("battery_discharge"):
        out.add("bat")
    if E.get("house_calc"):
        out.add("house")
    return out


def own(hass: HomeAssistant, layout: dict, kind: str) -> str:
    """Eigener Sensor, falls eingestellt (für die automatische Auswahl), sonst leer."""
    return KINDS[kind][0] if kind in wanted(layout) else ""


def resolve(hass: HomeAssistant, layout: dict, dash: dict | None = None) -> dict:
    """Leistungssensoren der Seite „Energie“ im Backend: eingestellt, sonst die eigenen Sensoren.

    Ergebnis {pv, grid, house, bat, grid_inv, bat_inv, pv_more, bat_more}; die Umkehr gilt nicht für die eigenen Sensoren
    (schon richtig). Mit ``dash`` (Energie-Dashboard) und für den Hausverbrauch kommen Label und Energie-Dashboard dazu.
    """
    H, E = layout.get("header") or {}, layout.get("energy") or {}
    grid, bat = _ok(hass, H.get("grid")), _ok(hass, E.get("battery_power"))
    grid_own = not grid and own(hass, layout, "grid")
    bat_own = not bat and own(hass, layout, "bat")
    out = {"pv": _ok(hass, H.get("pv")), "grid": grid or grid_own, "house": _ok(hass, H.get("power")), "bat": bat or bat_own,
           "grid_inv": bool(E.get("grid_invert")) and not grid_own, "bat_inv": E.get("battery_invert") is True and not bat_own}
    if not out["house"]:
        out["house"] = own(hass, layout, "house")
    if dash is not None:
        rate = _dash_rates(hass, dash)
        lab = lambda lid: next((e for e in labelled(hass, lid, ("sensor",)) if _is_power(hass.states.get(e))), "")  # noqa: E731
        out["pv"] = out["pv"] or lab("haus_pv") or rate.get("solar", "")
        out["grid"] = out["grid"] or lab("haus_netz") or rate.get("grid", "")
        if not out["bat"]:
            out["bat"] = lab("haus_akku_leistung") or rate.get("battery", "")
            # Energie-Dashboard: positiv = Entladen → umkehren, solange der Nutzer nichts anderes eingestellt hat
            if out["bat"] and out["bat"] == rate.get("battery") and not isinstance(E.get("battery_invert"), bool):
                out["bat_inv"] = True
    out.update(more(hass, layout, out, dash))
    return out


def _labelled_power(hass: HomeAssistant, lid: str) -> list[str]:
    return [e for e in labelled(hass, lid, ("sensor",)) if _is_power(hass.states.get(e))]


def more(hass: HomeAssistant, layout: dict, r: dict, dash: dict | None = None) -> dict:
    """Weitere PV-Anlagen und Akkus (je bis zu 2) zur ersten Anlage aus ``resolve``: {pv_more: [e], bat_more: [(e, umkehren)]}.

    Eingestellt (``energy.pvs``/``energy.bats`` Eintrag 1 und 2) geht vor. Sonst, mit ``dash``, automatisch die übrigen
    Sensoren derselben Quelle wie die erste Anlage (alle mit Label ``haus_pv`` bzw. ``haus_akku_leistung`` oder alle
    Quellen im Energie-Dashboard; dort ist Entladen positiv). Aus einer anderen Quelle nie, sonst zählte eine Anlage doppelt.
    """
    E = layout.get("energy") or {}
    first_pv, first_bat = r.get("pv") or "", r.get("bat") or ""
    pvs = [e for it in (E.get("pvs") or [])[1:3] if isinstance(it, dict) and (e := _ok(hass, it.get("e"))) and e != first_pv]
    bats = [(e, it.get("invert") is True) for it in (E.get("bats") or [])[1:3]
            if isinstance(it, dict) and (e := _ok(hass, it.get("power"))) and e != first_bat]
    if dash is not None:
        rates = _dash_all(hass, dash)
        if not pvs and first_pv:
            for cand in (_labelled_power(hass, "haus_pv"), rates["solar"]):
                if first_pv in cand:
                    pvs = [e for e in cand if e != first_pv]
                    break
        if not bats and first_bat:
            # Umkehren wie bei der ersten Anlage: eingestellt gilt, sonst Energie-Dashboard an (Entladen positiv), Label aus
            for cand, inv in ((_labelled_power(hass, "haus_akku_leistung"), False), (rates["battery"], True)):
                if first_bat in cand:
                    inv = E["battery_invert"] if isinstance(E.get("battery_invert"), bool) else inv
                    bats = [(e, inv) for e in cand if e != first_bat]
                    break
    return {"pv_more": list(dict.fromkeys(pvs))[:2], "bat_more": bats[:2]}


def power_w(st: State | None) -> float | None:
    """Leistung in W (Einheit W, kW oder MW); None = unbekannt. Wie display.power_w (hier eigen, sonst Importkreis)."""
    if st is None:
        return None
    try:
        v = float(st.state)
    except (TypeError, ValueError):
        return None
    unit = st.attributes.get("unit_of_measurement") or "W"
    return v * 1000 if unit == "kW" else v * 1_000_000 if unit == "MW" else v


def _is_power(st: State | None) -> bool:
    return bool(st) and st.attributes.get("unit_of_measurement") in ("W", "kW", "MW")


def _dash_rates(hass: HomeAssistant, dash: dict) -> dict[str, str]:
    """Leistung je Quelle aus dem Energie-Dashboard (stat_rate; bei zwei Sensoren legt HA selbst einen an)."""
    out: dict[str, str] = {}
    for src in dash.get("energy_sources") or []:
        typ = src.get("type")
        rates = [src.get("stat_rate")] + [p.get("stat_rate") for p in (src.get("power") or []) if isinstance(p, dict)]
        rate = next((r for r in rates if isinstance(r, str) and _is_power(hass.states.get(r))), "")
        if typ in ("solar", "grid", "battery") and rate and typ not in out:
            out[typ] = rate
    return out


def _dash_all(hass: HomeAssistant, dash: dict) -> dict[str, list[str]]:
    """Alle Leistungssensoren je Quelle aus dem Energie-Dashboard (mehrere PV-Anlagen bzw. Akkus)."""
    out: dict[str, list[str]] = {"solar": [], "battery": []}
    for src in dash.get("energy_sources") or []:
        if (typ := src.get("type")) not in out:
            continue
        rates = [src.get("stat_rate")] + [p.get("stat_rate") for p in (src.get("power") or []) if isinstance(p, dict)]
        rate = next((r for r in rates if isinstance(r, str) and _is_power(hass.states.get(r))), "")
        if rate and rate not in out[typ]:
            out[typ].append(rate)
    return out


def total(hass: HomeAssistant, first: str, more_: list, inv: bool = False) -> float | None:
    """Summe in W über die erste Anlage und die weiteren (Liste von Sensoren oder (Sensor, umkehren)); None = keiner bekannt."""
    vals = []
    for e, i in [(first, inv)] + [(m, False) if isinstance(m, str) else m for m in more_]:
        v = power_w(hass.states.get(e)) if e else None
        if v is not None:
            vals.append(-v if i else v)
    return sum(vals) if vals else None


def soc_mean(vals: list[tuple[float | None, float]]) -> float | None:
    """Gesamt-Ladestand aus (Ladestand %, Kapazität kWh): nach Kapazität gewichtet, wenn alle eine haben, sonst Mittelwert."""
    v = [(s, k) for s, k in vals if s is not None]
    if not v:
        return None
    if all(k > 0 for _s, k in v):
        return sum(s * k for s, k in v) / sum(k for _s, k in v)
    return sum(s for s, _k in v) / len(v)


def compute(hass: HomeAssistant, layout: dict, kind: str, dash: dict | None) -> tuple[float | None, dict]:
    """Wert in W und genutzte Quellen."""
    E = layout.get("energy") or {}
    W = lambda e: power_w(hass.states.get(e)) if e else None  # noqa: E731
    if kind in ("grid", "bat"):
        a, b = (E.get("grid_import"), E.get("grid_export")) if kind == "grid" else (E.get("battery_charge"), E.get("battery_discharge"))
        va, vb = W(a), W(b)
        src = {"plus": a, "minus": b}
        return (None if va is None or vb is None else round(abs(va) - abs(vb), 1)), src
    r = resolve(hass, {**layout, "energy": {**E, "house_calc": False}}, dash)
    grid = W(r["grid"])
    pv_vals = [v for e in [r["pv"], *r["pv_more"]] if (v := W(e)) is not None]
    pv = sum(max(0.0, v) for v in pv_vals) if pv_vals else None
    bat = total(hass, r["bat"], r["bat_more"], r["bat_inv"])
    src = {"pv": ", ".join(filter(None, [r["pv"], *r["pv_more"]])), "netz": r["grid"],
           "speicher": ", ".join(filter(None, [r["bat"], *(e for e, _i in r["bat_more"])]))}
    if grid is None:
        return None, src
    if r["grid_inv"]:
        grid = -grid
    return round(max(0.0, max(0.0, pv or 0.0) + grid - (bat or 0.0)), 1), src


def inputs(hass: HomeAssistant, layout: dict, dash: dict | None) -> set[str]:
    """Alle Eingänge der eingestellten Sensoren (für das Abo auf Zustandsänderungen)."""
    E = layout.get("energy") or {}
    out = {e for e in (E.get("grid_import"), E.get("grid_export"), E.get("battery_charge"), E.get("battery_discharge")) if e}
    if E.get("house_calc"):
        r = resolve(hass, {**layout, "energy": {**E, "house_calc": False}}, dash)
        out |= {r["pv"], r["grid"], r["bat"], *r["pv_more"], *(e for e, _i in r["bat_more"])} - {""}
    return out

