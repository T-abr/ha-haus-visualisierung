"""Briefkasten „Post ist da“ (ausgewertet über alerts.py, Regel „post“).

Erkennung (wie `postSensors` in frontend/modules/alarmsensoren.js): binäre Sensoren mit Briefkasten, Postkasten,
Mailbox … im Namen oder Label „Haus Briefkasten“ (`haus_briefkasten`). Heißt einer davon nach der Entnahme
(Entnahme, Tür, geleert …), zählt er als Entnahmeklappe: Öffnen setzt „Post ist da“ zurück.

Öffnet die Einwurfklappe (aus → an), gilt „Post ist da“ mit Uhrzeit, bis jemand in der Kopfzeile auf „Geleert“
tippt (Befehl `haus_visualisierung/post_clear`), die Entnahmeklappe öffnet oder der Tag vorbei ist. Der Zeitpunkt
wird gespeichert (`.storage/haus_visualisierung.briefkasten`), damit die Meldung einen Neustart übersteht.
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable

from homeassistant.core import HomeAssistant, State
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN

POST_RE = re.compile(r"(briefkasten|briefeinwurf|postkasten|mailbox|letter ?box|post ?box)", re.IGNORECASE)
CLEAR_RE = re.compile(r"(entnahme|entleer|geleert|leerung|t(ü|ue)r\b|door|retriev|empt)", re.IGNORECASE)
ON = {"on", "open", "opening", "detected"}


def _label(st: State) -> str:
    return f"{st.entity_id} {st.attributes.get('friendly_name') or ''}"


def post_sensors(states: list[State], labelled: set[str]) -> tuple[list[str], list[str]]:
    """(Einwurf, Entnahme): binäre Sensoren des Briefkastens nach Name oder Label „Haus Briefkasten“."""
    found = sorted(st.entity_id for st in states if st.entity_id in labelled or POST_RE.search(_label(st)))
    by_id = {st.entity_id: st for st in states}
    clear = [e for e in found if CLEAR_RE.search(_label(by_id[e]))]
    return [e for e in found if e not in clear], clear


class Mailbox:
    """Merkt sich, seit wann Post im Briefkasten liegt."""

    def __init__(self, hass: HomeAssistant, changed: Callable[[], None]) -> None:
        self.hass = hass
        self._changed = changed
        self._store: Store = Store(hass, 1, f"{DOMAIN}.briefkasten")
        self.since: float = 0
        self.by: str = ""        # Sensor, der die Post gemeldet hat
        self.clear_ids: list[str] = []

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.since = float(data.get("since") or 0)
        self.by = str(data.get("by") or "")

    def _save(self) -> None:
        self._store.async_delay_save(lambda: {"since": self.since, "by": self.by}, 1)

    def on_state(self, eid: str, inserts: list[str], old: State | None, new: State | None) -> None:
        """Einwurf öffnet → Post ist da; Entnahme öffnet → geleert."""
        if new is None or new.state not in ON or (old is not None and old.state in ON):
            return
        if old is None or old.state in ("unavailable", "unknown"):
            return  # Sensor meldet sich nur wieder an
        if eid in self.clear_ids:
            self.clear()
        elif eid in inserts:
            self.since, self.by = time.time(), eid
            self._save()
            self._changed()

    def clear(self) -> bool:
        if not self.since:
            return False
        self.since, self.by = 0, ""
        self._save()
        self._changed()
        return True

    def active(self, now: float | None = None) -> bool:
        """Post da? Am nächsten Tag ist die Meldung von selbst weg."""
        if not self.since:
            return False
        today = dt_util.as_local(dt_util.utcnow() if now is None else dt_util.utc_from_timestamp(now)).date()
        if dt_util.as_local(dt_util.utc_from_timestamp(self.since)).date() != today:
            self.since, self.by = 0, ""
            self._save()
            return False
        return True

    def alert(self) -> tuple[str, str, float] | None:
        """(Titel, Detail, Zeitpunkt) der Meldung oder None."""
        if not self.active():
            return None
        at = dt_util.as_local(dt_util.utc_from_timestamp(self.since)).strftime("%H:%M")
        return "Post ist da", f"eingeworfen um {at}", self.since
