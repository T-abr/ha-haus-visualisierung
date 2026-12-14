"""Binärsensoren für Automationen: Post ist da, Anwesenheits-Simulation läuft, Wartung fällig, PV-Störung
(Werte in entitaeten.py)."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entitaeten import PostDa, PvStoerung, Simulation, WartungFaellig


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([PostDa(entry), Simulation(entry), WartungFaellig(entry), PvStoerung(entry)])
