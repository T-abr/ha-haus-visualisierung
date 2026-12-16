"""Gemeinsames der Entitäten für Automationen: ein Gerät „Haus Visualisierung“ und berechnete Werte.

Alle Entitäten der Integration (außer den Szenen, die zu ihrem Raum gehören, und den Firmware-Entitäten am Display)
hängen an einem Gerät je Eintrag (``geraet``). Die Werte der neuen Entitäten kommen aus dem Alarmmanager und seinen
Teilen; ``HausWert`` liest sie nach jeder Auswertung, nach jeder Änderung im Alarmbuch (Heimkommen) und im 30-s-Takt
neu und schreibt den Zustand nur, wenn sich etwas geändert hat.

- Binärsensoren (binary_sensor.py): Post ist da, Anwesenheits-Simulation läuft, Wartung fällig, PV-Störung
- Sensoren (sensor.py): Heimkommen je Person (Minuten bis zur Ankunft), Luftqualität je Raum, Grundlast der letzten
  Nacht, PV-Ertrag in % der Prognose
- Knöpfe (button.py): Post geleert, Alarme quittieren
Die Wartungs- und PV-Werte entsprechen den Meldungen (``_maint_alerts``, Regel „PV-Ertrag“); ist die Regel „PV-Ertrag“
aus, bleibt die PV-Störung aus.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfPower, UnitOfTime
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.util import dt as dt_util

from .const import DOMAIN, VERSION
from .luft import air_cfg, co2_level
from .personen import person_id
from .takt import takt

LUFT_STUFEN = ["gut", "mittel", "schlecht"]


def geraet(entry: ConfigEntry) -> DeviceInfo:
    """Das gemeinsame Gerät der Integration (ein Dienst, kein echtes Gerät)."""
    return DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}, name="Haus Visualisierung", manufacturer="Haus Visualisierung",
                      model="Integration", sw_version=VERSION, entry_type=DeviceEntryType.SERVICE)


def monitor(hass: HomeAssistant):
    return hass.data.get(DOMAIN, {}).get("monitor")


class HausWert(Entity):
    """Grundlage der berechneten Entitäten: ``berechnen()`` liefert (Wert, Attribute) oder None (nicht verfügbar)."""

    _attr_has_entity_name = False
    _attr_should_poll = False

    def __init__(self, entry: ConfigEntry, key: str, entity_id: str, name: str) -> None:
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self.entity_id = entity_id
        self._attr_name = name
        self._attr_device_info = geraet(entry)
        self._ergebnis: tuple[Any, dict] | None = None

    def berechnen(self) -> tuple[Any, dict] | None:
        raise NotImplementedError

    @property
    def available(self) -> bool:
        return self._ergebnis is not None

    @property
    def _wert(self) -> Any:
        return self._ergebnis[0] if self._ergebnis else None

    @property
    def extra_state_attributes(self) -> dict:
        return self._ergebnis[1] if self._ergebnis else {}

    async def async_added_to_hass(self) -> None:
        self._ergebnis = self._sicher()
        m = monitor(self.hass)
        if m:
            self.async_on_remove(m.async_add_listener(self.neu))
            self.async_on_remove(m.book.async_add_listener(self._anlass))
        self.async_on_remove(takt(self.hass).anmelden(self._anlass))

    @callback
    def _anlass(self, _arg: Any = None) -> None:
        self.neu()

    def _sicher(self) -> tuple[Any, dict] | None:
        return self.berechnen() if monitor(self.hass) else None

    @callback
    def neu(self) -> None:
        if not self.hass or not self.entity_id:
            return
        res = self._sicher()
        if res != self._ergebnis:
            self._ergebnis = res
            self.async_write_ha_state()


class HausBinaer(HausWert, BinarySensorEntity):
    @property
    def is_on(self) -> bool | None:
        return None if self._ergebnis is None else bool(self._wert)


class HausSensor(HausWert, SensorEntity):
    @property
    def native_value(self) -> Any:
        return self._wert


# ---------- Binärsensoren ----------
class PostDa(HausBinaer):
    def __init__(self, entry: ConfigEntry) -> None:
        super().__init__(entry, "post", "binary_sensor.haus_post", "Haus Post ist da")

    @property
    def icon(self) -> str:
        return "mdi:mailbox-up-outline" if self._wert else "mdi:mailbox-outline"

    def berechnen(self):
        p = monitor(self.hass).post
        if not p.active():
            return False, {}
        return True, {"seit": dt_util.utc_from_timestamp(p.since).isoformat(), "melder": p.by}


class Simulation(HausBinaer):
    _attr_icon = "mdi:home-lightbulb-outline"

    def __init__(self, entry: ConfigEntry) -> None:
        super().__init__(entry, "simulation", "binary_sensor.haus_anwesenheitssimulation", "Haus Anwesenheits-Simulation")

    def berechnen(self):
        s = monitor(self.hass).sim
        return bool(s.active), {"vorlage": s.source.isoformat() if s.source else None, "geplant": len(s.plan)}


class WartungFaellig(HausBinaer):
    _attr_icon = "mdi:wrench-clock"

    def __init__(self, entry: ConfigEntry) -> None:
        super().__init__(entry, "wartung", "binary_sensor.haus_wartung_faellig", "Haus Wartung fällig")

    def berechnen(self):
        faellig = monitor(self.hass)._maint_alerts()  # noqa: SLF001 – dieselbe Rechnung wie die Meldungen
        return bool(faellig), {"aufgaben": [a.title.split(" · ", 1)[-1] for a in faellig]}


class PvStoerung(HausBinaer):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_icon = "mdi:solar-power-variant-outline"

    def __init__(self, entry: ConfigEntry) -> None:
        super().__init__(entry, "pv_stoerung", "binary_sensor.haus_pv_stoerung", "Haus PV-Störung")

    def berechnen(self):
        aktiv = monitor(self.hass)._active  # noqa: SLF001
        art = "liefert_nichts" if "pv_ertrag:tot" in aktiv else "ertrag_niedrig" if "pv_ertrag:niedrig" in aktiv else None
        return art is not None, {"art": art}


# ---------- Sensoren ----------
class Heimkommen(HausSensor):
    """Minuten bis zur geschätzten Ankunft einer Person; ohne Heimfahrt unbekannt."""

    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES

    _attr_icon = "mdi:home-import-outline"

    def __init__(self, entry: ConfigEntry, eid: str, name: str) -> None:
        pid = person_id(eid)
        super().__init__(entry, f"heim_{pid}", f"sensor.haus_heimkommen_{pid}", f"Haus Heimkommen {name}")
        self.person = eid

    def berechnen(self):
        trip = monitor(self.hass).heim.snapshot().get(self.person)
        if not trip:
            return None, {"unterwegs": False}
        minuten = max(0, round((trip["arrive"] - time.time()) / 60))
        return minuten, {"unterwegs": True, "ankunft": dt_util.utc_from_timestamp(trip["arrive"]).isoformat(),
                         "entfernung_km": trip.get("dist"), "gemeldet": trip.get("soon", False),
                         "quelle": trip.get("via", "gps")}


class Luftqualitaet(HausSensor):
    """Ampel der Luftqualität eines Raums (CO₂ wie luft.py); Wert und Fühler als Attribute."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = LUFT_STUFEN

    _attr_icon = "mdi:molecule-co2"

    def __init__(self, entry: ConfigEntry, area_id: str, name: str) -> None:
        super().__init__(entry, f"luft_{area_id}", f"sensor.haus_luft_{area_id}", f"Haus Luftqualität {name}")
        self.area_id = area_id

    def berechnen(self):
        m = monitor(self.hass)
        room = next((r for r in m._rooms if r.area_id == self.area_id and r.co2_id), None)  # noqa: SLF001
        st = self.hass.states.get(room.co2_id) if room else None
        try:
            v = float(st.state)  # type: ignore[union-attr]
        except (AttributeError, TypeError, ValueError):
            return None
        return LUFT_STUFEN[co2_level(v, air_cfg(m.layout))], {"co2": round(v), "fuehler": room.co2_id}


class Grundlast(HausSensor):
    """Grundlast der letzten ausgewerteten Nacht (ruhigste Stunde zwischen 0 und 5 Uhr, energiewacht.py)."""

    _attr_device_class = SensorDeviceClass.POWER
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfPower.WATT

    _attr_icon = "mdi:home-lightning-bolt-outline"

    def __init__(self, entry: ConfigEntry) -> None:
        super().__init__(entry, "grundlast", "sensor.haus_grundlast", "Haus Grundlast")

    async def async_added_to_hass(self) -> None:
        if m := monitor(self.hass):
            m.energie.entitaeten = True
        await super().async_added_to_hass()

    def berechnen(self):
        e = monitor(self.hass).energie
        n = e.base["nights"]
        if not n:
            return None
        return n[-1]["w"], {"nacht": n[-1]["d"], "quelle": e.base["src"]}


class PvErtrag(HausSensor):
    """PV-Ertrag seit Mitternacht in % der Prognose bis jetzt (energiewacht.py)."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = PERCENTAGE

    _attr_icon = "mdi:solar-power-variant"

    def __init__(self, entry: ConfigEntry) -> None:
        super().__init__(entry, "pv_ertrag", "sensor.haus_pv_ertrag", "Haus PV-Ertrag zur Prognose")

    async def async_added_to_hass(self) -> None:
        if m := monitor(self.hass):
            m.energie.entitaeten = True
        await super().async_added_to_hass()

    def berechnen(self):
        s = monitor(self.hass).energie.pv_summary()
        a, e = s["actual"], s["expected"]
        if a is None or not e:
            return None
        return round(a / e * 100), {"ertrag_kwh": a, "erwartet_kwh": e, "prognose_tag_kwh": s["day"], "quelle": s["src"]}


# ---------- Je Person bzw. Raum ----------
@callback
def async_je(hass: HomeAssistant, entry: ConfigEntry, add: Callable[[list], None],
             wanted: Callable[[], dict[str, Callable[[], Entity]]]) -> None:
    """Entitäten je Person bzw. Raum anlegen und entfernen, sobald sich ``wanted()`` (Schlüssel → Fabrik) ändert."""
    known: dict[str, Entity] = {}

    @callback
    def _sync(*_args: Any) -> None:
        if monitor(hass) is None:
            return
        want = wanted()
        new = []
        for k, make in want.items():
            if k not in known:
                known[k] = make()
                new.append(known[k])
        if new:
            add(new)
        reg = er.async_get(hass)
        for k in [k for k in known if k not in want]:
            ent = known.pop(k)
            if ent.entity_id and reg.async_get(ent.entity_id):
                reg.async_remove(ent.entity_id)
            elif ent.hass:
                hass.async_create_task(ent.async_remove())

    _sync()
    if m := monitor(hass):
        entry.async_on_unload(m.async_add_listener(_sync))
    entry.async_on_unload(takt(hass).anmelden(_sync, alle=2))


def heim_wanted(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Callable[[], Entity]]:
    """Alle Personen, solange Heimkommen eingeschaltet ist (außer einzeln abgeschalteten)."""
    m = monitor(hass)
    cfg = m.layout.get("heim", {})
    if not cfg.get("enabled"):
        return {}
    persons = cfg.get("persons") or {}
    return {st.entity_id: (lambda st=st: Heimkommen(entry, st.entity_id, st.name))
            for st in hass.states.async_all("person")
            if (persons.get(person_id(st.entity_id)) or {}).get("enabled") is not False}


def luft_wanted(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Callable[[], Entity]]:
    """Innenräume mit CO₂-Fühler (wie die Ampel im Panel)."""
    return {r.area_id: (lambda r=r: Luftqualitaet(entry, r.area_id, r.name))
            for r in monitor(hass)._rooms if r.co2_id and r.indoor}  # noqa: SLF001
