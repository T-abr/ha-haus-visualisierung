"""Anzahl aktiver Meldungen (sensor.haus_alarme_aktiv) – z. B. für eine KNX-Statusanzeige –
und Haushaltsgeräte (sensor.haus_geraete): Anzahl fertiger Geräte, Einzelheiten im Attribut „geraete“.
Dazu die Rechen-Sensoren für Energie (energierechner.py: Netz-, Speicherleistung, Hausverbrauch), nur wenn eingestellt,
und die berechneten Werte aus entitaeten.py (Heimkommen je Person, Luftqualität je Raum, Grundlast, PV-Ertrag).
Alle hängen am Gerät „Haus Visualisierung“; die Sensoren der Wanddisplays stehen dort unter „Diagnose“."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfPower
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event

from .const import DOMAIN
from .display import PROTOCOL
from . import energierechner as er_calc
from .entitaeten import Grundlast, PvErtrag, async_je, geraet, heim_wanted, luft_wanted


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([HausAlarmeSensor(entry), HausGeraeteSensor(entry), HausWetterSensor(entry),
                        Grundlast(entry), PvErtrag(entry)])
    async_je(hass, entry, async_add_entities, lambda: heim_wanted(hass, entry))
    async_je(hass, entry, async_add_entities, lambda: luft_wanted(hass, entry))
    await _async_setup_energie(hass, entry, async_add_entities)
    hub = hass.data[DOMAIN].get("displays")
    if hub is None:
        return
    # Wanddisplays: je eingerichtetem Display eine Entität; neue kommen hinzu, gelöschte verschwinden
    known: dict[str, HausDisplaySensor] = {}

    @callback
    def _sync() -> None:
        ids = {d["id"] for d in hub.displays}
        new = [HausDisplaySensor(entry, hub, did) for did in ids if did not in known]
        for ent in new:
            known[ent.display_id] = ent
        if new:
            async_add_entities(new)
        reg = er.async_get(hass)
        for did in [k for k in known if k not in ids]:
            ent = known.pop(did)
            if ent.entity_id and reg.async_get(ent.entity_id):
                reg.async_remove(ent.entity_id)
            elif ent.hass:
                hass.async_create_task(ent.async_remove())

    _sync()
    entry.async_on_unload(hub.async_add_listener(_sync))


async def _async_setup_energie(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    """Rechen-Sensoren für Energie: anlegen bzw. entfernen, sobald sie in den Einstellungen an- oder abgewählt werden."""
    store = hass.data[DOMAIN]["store"]
    known: dict[str, HausEnergieSensor] = {}

    @callback
    def _sync(layout: dict) -> None:
        want = er_calc.wanted(layout)
        new = [HausEnergieSensor(entry, k) for k in sorted(want) if k not in known]
        for ent in new:
            known[ent.kind] = ent
        if new:
            async_add_entities(new)
        for k in [k for k in known if k not in want]:
            ent = known.pop(k)
            reg = er.async_get(hass)
            if ent.entity_id and reg.async_get(ent.entity_id):
                reg.async_remove(ent.entity_id)
            elif ent.hass:
                hass.async_create_task(ent.async_remove())
        for ent in known.values():
            ent.async_relisten()

    _sync(store.data)
    entry.async_on_unload(store.async_add_listener(_sync))


class HausEnergieSensor(SensorEntity):
    """Ein Rechen-Sensor für Energie (energierechner.py); rechnet bei jeder Änderung eines Eingangs neu."""

    _attr_has_entity_name = False
    _attr_should_poll = False
    _attr_device_class = SensorDeviceClass.POWER
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_suggested_display_precision = 0

    def __init__(self, entry: ConfigEntry, kind: str) -> None:
        self.kind = kind
        eid, name, ic = er_calc.KINDS[kind]
        self._attr_unique_id = f"{entry.entry_id}_energie_{kind}"
        self._attr_device_info = geraet(entry)
        self.entity_id = eid
        self._attr_name = name
        self._attr_icon = ic
        self._unsub = None
        self._dash: dict | None = None
        self._val: float | None = None
        self._src: dict = {}

    def _layout(self) -> dict:
        return self.hass.data[DOMAIN]["store"].data

    @property
    def native_value(self) -> float | None:
        return self._val

    @property
    def available(self) -> bool:
        return self._val is not None

    @property
    def extra_state_attributes(self) -> dict:
        return {"quellen": self._src}

    async def async_added_to_hass(self) -> None:
        if "energy" in self.hass.config.components and self.kind == "house":
            from homeassistant.components.energy.data import async_get_manager  # noqa: PLC0415

            manager = await async_get_manager(self.hass)
            self._dash = manager.data or {}

            async def _dash_changed() -> None:
                self._dash = manager.data or {}
                self.async_relisten()

            manager.async_listen_updates(_dash_changed)
            # Der Manager liefert keine Abmeldung: beim Entfernen selbst austragen
            self.async_on_remove(lambda: _dash_changed in manager._update_listeners and manager._update_listeners.remove(_dash_changed))  # noqa: SLF001
        self.async_on_remove(self._stop)
        self.async_relisten()

    @callback
    def _stop(self) -> None:
        if self._unsub:
            self._unsub()
            self._unsub = None

    @callback
    def async_relisten(self) -> None:
        """Eingänge neu abonnieren (Einstellungen oder Energie-Dashboard geändert) und neu rechnen."""
        if not self.hass:
            return
        self._stop()
        ids = er_calc.inputs(self.hass, self._layout(), self._dash) if self.kind == "house" else \
            er_calc.inputs(self.hass, {**self._layout(), "energy": {**(self._layout().get("energy") or {}), "house_calc": False}}, None)
        if ids:
            self._unsub = async_track_state_change_event(self.hass, sorted(ids), self._changed)
        self._update()

    @callback
    def _changed(self, _event: Event) -> None:
        self._update()

    @callback
    def _update(self) -> None:
        val, src = er_calc.compute(self.hass, self._layout(), self.kind, self._dash)
        if val == self._val and src == self._src and self.entity_id:
            return
        self._val, self._src = val, src
        if self.entity_id:
            self.async_write_ha_state()


class HausAlarmeSensor(SensorEntity):
    _attr_has_entity_name = False
    _attr_name = "Haus Alarme aktiv"
    _attr_should_poll = False
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = None

    def __init__(self, entry: ConfigEntry) -> None:
        self._attr_unique_id = f"{entry.entry_id}_alarme_aktiv"
        self._attr_device_info = geraet(entry)
        self.entity_id = "sensor.haus_alarme_aktiv"

    def _alarms(self) -> list[dict]:
        m = self.hass.data[DOMAIN].get("monitor")
        return [a for a in (m.book.alarms.values() if m else []) if a.get("status") != "stumm"]

    @property
    def native_value(self) -> int:
        return len(self._alarms())

    @property
    def icon(self) -> str:
        al = self._alarms()
        if any(a.get("level") == "alarm" for a in al):
            return "mdi:alarm-light"
        return "mdi:bell-alert" if al else "mdi:shield-check"

    @property
    def extra_state_attributes(self) -> dict:
        al = self._alarms()
        m = self.hass.data[DOMAIN].get("monitor")
        return {
            "alarme": sum(1 for a in al if a.get("level") == "alarm"),
            "warnungen": sum(1 for a in al if a.get("level") == "warn"),
            "hinweise": sum(1 for a in al if a.get("level") == "info"),
            "neu": sum(1 for a in al if a.get("status") == "neu"),
            "stumm": sum(1 for a in (m.book.alarms.values() if m else []) if a.get("status") == "stumm"),
            "meldungen": [a.get("title", "") for a in al][:20],
        }

    async def async_added_to_hass(self) -> None:
        m = self.hass.data[DOMAIN].get("monitor")
        if m:
            self.async_on_remove(m.book.async_add_listener(self._changed))

    @callback
    def _changed(self, _snap: dict) -> None:
        self.async_write_ha_state()


class HausGeraeteSensor(SensorEntity):
    """Fertige Haushaltsgeräte; das Panel liest Zustand, Energie und Kosten aus dem Attribut „geraete“."""

    _attr_has_entity_name = False
    _attr_name = "Haus Geräte fertig"
    _attr_should_poll = False
    _attr_native_unit_of_measurement = None
    # Die Liste ändert sich bei laufenden Geräten alle 30 s: nicht in den Recorder
    _unrecorded_attributes = frozenset({"geraete"})

    def __init__(self, entry: ConfigEntry) -> None:
        self._attr_unique_id = f"{entry.entry_id}_geraete"
        self._attr_device_info = geraet(entry)
        self.entity_id = "sensor.haus_geraete"

    def _rows(self) -> list[dict]:
        m = self.hass.data[DOMAIN].get("monitor")
        return m.appliances.snapshot() if m else []

    @property
    def native_value(self) -> int:
        return sum(1 for r in self._rows() if r["state"] == "fertig")

    @property
    def icon(self) -> str:
        rows = self._rows()
        if any(r["state"] == "fertig" for r in rows):
            return "mdi:check-circle-outline"
        return "mdi:washing-machine" if any(r["state"] == "laeuft" for r in rows) else "mdi:washing-machine-off"

    @property
    def extra_state_attributes(self) -> dict:
        rows = self._rows()
        return {
            "laufen": sum(1 for r in rows if r["state"] == "laeuft"),
            "fertig_geraete": [r["name"] for r in rows if r["state"] == "fertig"],
            "geraete": rows,
        }

    async def async_added_to_hass(self) -> None:
        m = self.hass.data[DOMAIN].get("monitor")
        if m:
            self.async_on_remove(m.appliances.async_add_listener(self._changed))

    @callback
    def _changed(self) -> None:
        self.async_write_ha_state()


class HausWetterSensor(SensorEntity):
    """Wetterwarnungen (weather.py): Zustand = Anzahl der Meldungen; DWD-Warnungen, Regen und Sturm als Attribute."""

    _attr_has_entity_name = False
    _attr_name = "Haus Wetterwarnungen"
    _attr_should_poll = False
    _attr_native_unit_of_measurement = None
    _unrecorded_attributes = frozenset({"warnungen", "meldungen", "regen", "wind"})

    def __init__(self, entry: ConfigEntry) -> None:
        self._attr_unique_id = f"{entry.entry_id}_wetter"
        self._attr_device_info = geraet(entry)
        self.entity_id = "sensor.haus_wetter"

    def _info(self) -> dict:
        m = self.hass.data[DOMAIN].get("monitor")
        return m.weather.info if m else {"warnungen": [], "regen": None, "wind": None, "meldungen": []}

    @property
    def native_value(self) -> int:
        return len(self._info()["meldungen"])

    @property
    def icon(self) -> str:
        info = self._info()
        if info["warnungen"]:
            return "mdi:weather-lightning"
        return "mdi:weather-pouring" if info["regen"] else "mdi:weather-partly-cloudy"

    @property
    def extra_state_attributes(self) -> dict:
        return dict(self._info())

    async def async_added_to_hass(self) -> None:
        m = self.hass.data[DOMAIN].get("monitor")
        if m:
            self.async_on_remove(m.weather.async_add_listener(self._changed))

    @callback
    def _changed(self) -> None:
        if self.hass and self.entity_id:
            self.async_write_ha_state()


class HausDisplaySensor(SensorEntity):
    """Inhalte eines Wanddisplays (Protokoll siehe DISPLAY_PROTOKOLL.md): Zustand = Protokollversion,
    Attribute = fertig formatierte JSON-Texte je Bereich."""

    _attr_has_entity_name = False
    _attr_should_poll = False
    _attr_icon = "mdi:tablet-dashboard"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    # Ändert sich laufend und ist nur für das Display gedacht: nicht in den Recorder
    _unrecorded_attributes = frozenset({"einstellungen", "kopf", "kacheln", "hinweis", "energie", "klima", "gute_nacht", "haus"})

    def __init__(self, entry: ConfigEntry, hub, display_id: str) -> None:
        self._hub = hub
        self.display_id = display_id
        self._attr_unique_id = f"{entry.entry_id}_display_{display_id}"
        self._attr_device_info = geraet(entry)
        self.entity_id = f"sensor.haus_display_{display_id}"
        d = next((x for x in hub.displays if x["id"] == display_id), {})
        self._attr_name = f"Haus Display {d.get('name') or display_id}"

    @property
    def native_value(self) -> int:
        return PROTOCOL

    @property
    def available(self) -> bool:
        return self.display_id in self._hub.payloads

    @property
    def extra_state_attributes(self) -> dict:
        return dict(self._hub.payloads.get(self.display_id, {}))

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._hub.async_add_listener(self._changed))

    @callback
    def _changed(self) -> None:
        if self.hass and self.entity_id:
            self.async_write_ha_state()
