"""Gemeinsamer Takt des Backends: ein Zeitgeber alle 30 s statt eines eigenen je Modul.

Wer regelmäßig nachsehen muss (Alarmmanager, Wanddisplays, Heimkommen, Akku-Schonladen, Firmware-Entitäten,
Frontend-Tausch), meldet sich mit ``takt(hass).anmelden(fn, alle=n)`` an und wird in jedem n-ten Schlag
aufgerufen (``alle=2`` = jede Minute). Der Zeitgeber läuft nur, solange jemand angemeldet ist. Aufgerufen wird
wie bei ``async_track_time_interval`` (``@callback`` direkt, Coroutinen als Aufgabe); ein Fehler in einem
Teilnehmer hält die anderen nicht auf.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

from homeassistant.core import CALLBACK_TYPE, HassJob, HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_interval

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

SCHLAG = timedelta(seconds=30)


class Takt:
    """Ein Zeitgeber für alle; Teilnehmer bekommen jeden n-ten Schlag."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._teilnehmer: list[tuple[HassJob, int]] = []
        self._zaehler = 0
        self._unsub: CALLBACK_TYPE | None = None

    @property
    def laeuft(self) -> bool:
        return self._unsub is not None

    @property
    def anzahl(self) -> int:
        return len(self._teilnehmer)

    @callback
    def anmelden(self, fn: Callable[[datetime], Any], alle: int = 1) -> CALLBACK_TYPE:
        """``fn(jetzt)`` in jedem ``alle``-ten Schlag aufrufen; liefert die Abmeldung."""
        eintrag = (HassJob(fn, f"haus_visualisierung takt {getattr(fn, '__qualname__', fn)}"), max(1, int(alle)))
        self._teilnehmer.append(eintrag)
        if self._unsub is None:
            self._zaehler = 0
            self._unsub = async_track_time_interval(self.hass, self._schlag, SCHLAG, name="haus_visualisierung takt")

        @callback
        def _abmelden() -> None:
            if eintrag in self._teilnehmer:
                self._teilnehmer.remove(eintrag)
            if not self._teilnehmer and self._unsub is not None:
                self._unsub()
                self._unsub = None

        return _abmelden

    @callback
    def _schlag(self, jetzt: datetime) -> None:
        self._zaehler += 1
        for job, alle in list(self._teilnehmer):
            if self._zaehler % alle:
                continue
            try:
                self.hass.async_run_hass_job(job, jetzt)
            except Exception:  # einer darf die anderen nicht aufhalten
                _LOGGER.exception("Fehler im Takt bei %s", job.name)


@callback
def takt(hass: HomeAssistant) -> Takt:
    """Den gemeinsamen Takt holen (legt ihn beim ersten Mal an)."""
    data = hass.data.setdefault(DOMAIN, {})
    t = data.get("takt")
    if t is None:
        t = data["takt"] = Takt(hass)
    return t
