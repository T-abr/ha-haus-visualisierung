"""Luftqualität je Raum: CO₂-/VOC-Ampel, Warnregel „Luftqualität“ und Kopplung an die Lüftung CW300.

- Ampel (Layout `luft`): CO₂ grün unter `co2_gelb`, gelb bis `co2_rot`, rot darüber (ppm). VOC nur bei Fühlern mit
  Einheit ppb (grün bis 300, rot ab 1.000) oder µg/m³ (1.000/3.000), sonst ohne Ampel. Dieselbe Rechnung hat das
  Panel in `modules/luft.js` (Raumkacheln, Raumseite, Kopfkarte „Luftqualität“, Hinweis „Jetzt lüften“).
- Je Raum zählt der erste CO₂-Fühler nach Namen (wie im Panel), nur Innenräume.
- Warnregel „Luftqualität“ (`alerts.builtin.luft`, Standard nur im Hausmodus Zuhause): CO₂ mindestens
  `luft.alarm_min` Minuten rot → Hinweis, nicht bei offenem Fenster im Raum; Entwarnung erst unter Rot − 50 ppm.
- Kopplung an die Lüftung CW300 (Schalter `luft.cw300`, lueftung.py findet die Anlage): ist ein Raum so lange rot,
  stellt sie von „Normal“ auf „Intensiv“ (nur in Zuhause und Nacht). Ist kein Raum mehr rot, zurück auf „Normal“, aber
  nur, wenn sie noch auf „Intensiv“ steht und von hier umgestellt wurde. Andere Modi (Aus, Abwesend, Stoßlüften,
  Manuell) bleiben unberührt.
"""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import HomeAssistant

from .const import DEFAULT_LAYOUT

_LOGGER = logging.getLogger(__name__)

CO2_HYST = 50  # ppm unter Rot, bis ein roter Raum wieder als gut gilt
VOC_LIMITS = {"ppb": (300, 1000), "µg/m³": (1000, 3000), "μg/m³": (1000, 3000), "ug/m3": (1000, 3000)}
VENT_NORMAL, VENT_INTENSIVE = "normal", "intensiv"
BOOST_MODES = ("zuhause", "nacht")


def air_cfg(layout: dict) -> dict:
    """Einstellungen der Luftqualität mit Standardwerten."""
    return {**DEFAULT_LAYOUT["luft"], **(layout.get("luft") or {})}


def co2_level(v: float | None, cfg: dict) -> int | None:
    """0 grün, 1 gelb, 2 rot; None ohne Wert."""
    if v is None:
        return None
    return 2 if v > cfg["co2_rot"] else 1 if v >= cfg["co2_gelb"] else 0


def voc_level(v: float | None, unit: str | None) -> int | None:
    """Ampel für VOC, nur bei bekannter Einheit (ppb, µg/m³); sonst None."""
    lim = VOC_LIMITS.get(unit or "")
    if v is None or lim is None:
        return None
    return 2 if v >= lim[1] else 1 if v > lim[0] else 0


def _de0(v: float) -> str:
    return f"{v:,.0f}".replace(",", ".")


class AirWatch:
    """Merkt sich je Raum, seit wann CO₂ rot ist, und schaltet bei Bedarf die Lüftung."""

    def __init__(self) -> None:
        self._red: dict[str, dict] = {}  # area_id → {"since": Zeitpunkt über Rot, "on": lange genug rot}
        self.boosted = False             # Lüftung wurde von hier auf Intensiv gestellt

    def update(self, rooms: list[tuple[str, float | None]], cfg: dict, now: float) -> set[str]:
        """rooms: (area_id, CO₂). Gibt die Räume zurück, die mindestens alarm_min Minuten rot sind."""
        red, wait, out, seen = cfg["co2_rot"], cfg["alarm_min"] * 60, set(), set()
        for area_id, v in rooms:
            prev = self._red.get(area_id)
            active = bool(prev and prev["on"])
            if v is None or not (v > red or (active and v > red - CO2_HYST)):
                continue
            since = prev["since"] if prev else now
            on = active or now - since >= wait
            self._red[area_id] = {"since": since, "on": on}
            seen.add(area_id)
            if on:
                out.add(area_id)
        for area_id in [k for k in self._red if k not in seen]:
            del self._red[area_id]
        return out

    def since(self, area_id: str) -> float:
        prev = self._red.get(area_id)
        return prev["since"] if prev else 0

    def couple(self, hass: HomeAssistant, cfg: dict, sel: str | None, any_red: bool, mode: str) -> str | None:
        """Lüftung nachziehen. Gibt den gesetzten Modus zurück (für Tests)."""
        st = hass.states.get(sel) if sel else None
        if st is None:
            self.boosted = False
            return None
        if self.boosted and st.state != VENT_INTENSIVE:
            self.boosted = False  # von Hand oder vom Hausmodus umgestellt: nicht mehr zurückstellen
        target = None
        if cfg.get("cw300") and any_red and mode in BOOST_MODES and st.state == VENT_NORMAL:
            target, self.boosted = VENT_INTENSIVE, True
        elif self.boosted and (not any_red or not cfg.get("cw300")):
            target, self.boosted = VENT_NORMAL, False
        if target is None or target not in (st.attributes.get("options") or ()):
            return None
        _LOGGER.debug("Luftqualität → Lüftung %s", target)
        hass.async_create_task(hass.services.async_call("select", "select_option", {"entity_id": sel, "option": target}))
        return target


def air_alert_detail(v: float) -> str:
    """Untertitel der Meldung, z. B. „1.650 ppm CO₂ – jetzt lüften“."""
    return f"{_de0(v)} ppm CO₂ – jetzt lüften"


def room_co2(get: Any, sensors: list[str]) -> str | None:
    """Erster CO₂-Fühler des Raums (Liste schon nach Namen sortiert)."""
    return next((e for e in sensors if (s := get(e)) and s.attributes.get("device_class") == "carbon_dioxide"), None)
