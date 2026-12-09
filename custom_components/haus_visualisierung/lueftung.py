"""Lüftung: Anbindung an die Integration „Lüftung CW300“ (eigenes Repository, falls installiert).

- Erkennung über die Plattform `lueftung_cw300` und die festen Schlüssel (translation_key) der Entitäten, also auch
  nach dem Umbenennen von Entitäts-IDs. Mehrere Einträge (echte Anlage und Simulation): die echte Anlage zuerst.
  Dieselbe Erkennung hat das Panel in `modules/lueftung.js`.
- Warnregel „Lüftung“ (ausgewertet über alerts.py): Störung des Abluftlüfters als Alarm, sobald sie eine Minute
  ansteht (wie die Integration selbst), fälliger Filterwechsel als Hinweis. Ist der Filter als Aufgabe im
  Wartungsplaner (Schalter `maintenance.cw300`, Standard), meldet ihn die Wartung und diese Regel nur die Störung.
- Hausmodus-Kopplung (Schalter `lueftung.house_mode`): Abwesend/Urlaub stellt die Lüftung auf „Abwesend“ (außer sie
  ist aus), die Rückkehr nach Zuhause/Nacht wieder auf „Normal“, aber nur, wenn sie dann noch auf „Abwesend“ steht.
"""

from __future__ import annotations

import logging

from homeassistant.core import HomeAssistant, State, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

_LOGGER = logging.getLogger(__name__)

PLATFORM = "lueftung_cw300"
PANEL = "lueftung-cw300"
FAULT_DELAY = 60  # Sekunden; so lange muss die Störung anstehen (wie in der Lüftungs-Integration)
AWAY_MODES = ("abwesend", "urlaub")
VENT_AWAY, VENT_NORMAL, VENT_OFF = "abwesend", "normal", "aus"


def vent_entities(hass: HomeAssistant) -> dict[str, str]:
    """Entitäten der Lüftungsanlage je Schlüssel (z. B. "modus" → select.luftung_modus); leer ohne Integration."""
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


def vent_alerts(get, ents: dict[str, str], now: float, filter_due: bool = True) -> list[tuple]:
    """Meldungen (key, level, title, detail, icon, eid, fmt) für alerts.py; `filter_due` = auch den Filterwechsel melden."""
    out: list[tuple] = []
    fault = ents.get("storung_abluftlufter")
    st: State | None = get(fault) if fault else None
    if st is not None and st.state == "on" and now - st.last_changed.timestamp() >= FAULT_DELAY:
        out.append((f"lueftung:{fault}", "alarm", "Lüftung · Störung Abluftlüfter",
                    "Fehlercode an der Bedientafel ablesen", "mdi:fan-alert", fault, "since"))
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
    sel = vent_entities(hass).get("modus")
    st = hass.states.get(sel) if sel else None
    if st is None:
        return None
    target = None
    if mode in AWAY_MODES and old not in AWAY_MODES and st.state not in (VENT_OFF, VENT_AWAY):
        target = VENT_AWAY
    elif mode not in AWAY_MODES and old in AWAY_MODES and st.state == VENT_AWAY:
        target = VENT_NORMAL
    if target is None or target not in (st.attributes.get("options") or ()):
        return None
    _LOGGER.debug("Hausmodus %s → Lüftung %s", mode, target)
    hass.async_create_task(hass.services.async_call("select", "select_option", {"entity_id": sel, "option": target}))
    return target
