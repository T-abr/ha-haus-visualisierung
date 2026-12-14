"""Knöpfe für Automationen, Taster oder NFC-Marken: „Post geleert“ und „Alarme quittieren“."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entitaeten import geraet, monitor


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([PostGeleert(entry), AlarmeQuittieren(entry)])


class _Knopf(ButtonEntity):
    _attr_has_entity_name = False
    _attr_should_poll = False

    def __init__(self, entry: ConfigEntry, key: str, entity_id: str, name: str, icon: str) -> None:
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self.entity_id = entity_id
        self._attr_name = name
        self._attr_icon = icon
        self._attr_device_info = geraet(entry)


class PostGeleert(_Knopf):
    """Wie „Geleert“ in der Kopfzeile: „Post ist da“ zurücksetzen."""

    def __init__(self, entry: ConfigEntry) -> None:
        super().__init__(entry, "post_geleert", "button.haus_post_geleert", "Haus Post geleert", "mdi:mailbox-open-outline")

    async def async_press(self) -> None:
        if m := monitor(self.hass):
            m.post.clear()


class AlarmeQuittieren(_Knopf):
    """Alle offenen Meldungen quittieren (wie „Alle quittieren“ auf der Alarmseite)."""

    def __init__(self, entry: ConfigEntry) -> None:
        super().__init__(entry, "alarme_quittieren", "button.haus_alarme_quittieren", "Haus Alarme quittieren", "mdi:bell-check-outline")

    async def async_press(self) -> None:
        if m := monitor(self.hass):
            m.async_action("", "ack_all", "Knopf")
