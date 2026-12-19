"""Alarmanlage (Alarmo oder jedes andere ``alarm_control_panel``): Schalten aus der Visualisierung, Fehler, Protokoll.

- Schalten (Befehl ``haus_visualisierung/anlage``, Displays über ``anlage:*``): Die Visu fragt vorher ihre eigene PIN ab
  (pin.py, Schutzarten „Alarm aus“ und „Abwesend/Urlaub“), geschaltet wird mit dem hinterlegten Code der Anlage
  (``book.code``, Einstellungen → Alarme). Bei Alarmo über ``alarmo.arm`` (mit „trotzdem“ = ``force`` und „sofort“ =
  ``skip_delay``) bzw. ``alarmo.disarm``, sonst über die Dienste von ``alarm_control_panel``.
- Fehler beim Scharfschalten meldet Alarmo als Ereignis ``alarmo_failed_to_arm`` (offene Sensoren, falscher Code,
  nicht erlaubt). Er wird gemerkt, bis die Anlage scharf ist oder ``FAIL_S`` vorbei sind, und erscheint als Warnung
  im Alarmmanager (alerts.py, Regel „Alarmanlage“) und damit auch als Push und am Wanddisplay.
- Jeder Wechsel scharf/unscharf kommt mit Person und Modus ins Protokoll (Eintrag ``anlage``) und damit in die Zeitleiste.
- Zustand, Countdown (``delay`` + ``last_changed``), offene und überbrückte Sensoren liest das Panel direkt aus der
  Entität; hier kommen nur Fehler und die Alarmo-Kennung dazu (``status()``, im Schnappschuss unter ``mode.anlage``).
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import time
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import Event, HomeAssistant, State, callback
from homeassistant.helpers import entity_registry as er

if TYPE_CHECKING:
    from .alerts import AlertMonitor

_LOGGER = logging.getLogger(__name__)

FAIL_S = 30 * 60           # so lange bleibt ein Fehler beim Scharfschalten stehen
BY_S = 20                  # so lange gilt „geschaltet von …“ aus der Visu für den nächsten Zustandswechsel
# Aktion → (Alarmo-Modus, Dienst von alarm_control_panel, Bit in supported_features)
ARM = {
    "arm_home": ("home", "alarm_arm_home", 1),
    "arm_away": ("away", "alarm_arm_away", 2),
    "arm_night": ("night", "alarm_arm_night", 4),
    "arm_custom_bypass": ("custom", "alarm_arm_custom_bypass", 16),
    "arm_vacation": ("vacation", "alarm_arm_vacation", 32),
}
ACTIONS = ("disarm", "sofort", *ARM)
STATE_TXT = {"disarmed": "unscharf", "armed_home": "scharf · Zuhause", "armed_away": "scharf · Abwesend",
             "armed_night": "scharf · Nacht", "armed_vacation": "scharf · Urlaub", "armed_custom_bypass": "scharf · eigene",
             "arming": "wird scharf", "pending": "Eingangsverzögerung", "triggered": "ALARM ausgelöst"}
REASON_TXT = {"open_sensors": "offen", "invalid_code": "Code falsch oder fehlt (Einstellungen → Alarme → Code der Alarmanlage)",
              "not_allowed": "Umschalten gerade nicht erlaubt"}
# Wechsel, die ins Protokoll gehören (ausgelöst steht schon als Alarm drin, Eingangsverzögerung ist nur ein Übergang)
LOG_STATES = ("disarmed", "arming", "armed_home", "armed_away", "armed_night", "armed_vacation", "armed_custom_bypass")


def is_armed(state: str | None) -> bool:
    return bool(state) and str(state).startswith("armed_")


def pin_kind(action: str) -> str | None:
    """Schutzart (pin.py): unscharf = „Alarm aus“, Abwesend/Urlaub = „Abwesend/Urlaub“; Zuhause/Nacht fragt nie."""
    if action == "disarm":
        return "disarm"
    if action in ("arm_away", "arm_vacation"):
        return "arm"
    return None


def countdown(st: State | None, now: float | None = None) -> int:
    """Restsekunden beim Scharfwerden bzw. in der Eingangsverzögerung (0 = keiner läuft)."""
    if st is None or st.state not in ("arming", "pending"):
        return 0
    try:
        delay = float(st.attributes.get("delay") or 0)
    except (TypeError, ValueError):
        return 0
    left = st.last_changed.timestamp() + delay - (time.time() if now is None else now)
    return max(0, round(left))


class Alarmanlage:
    """Schalten, Fehler und Protokoll der Alarmanlage(n)."""

    def __init__(self, hass: HomeAssistant, monitor: AlertMonitor) -> None:
        self.hass = hass
        self.monitor = monitor
        self.fehler: dict[str, dict[str, Any]] = {}   # entity_id → {ts, reason, sensors, mode}
        self._by: dict[str, tuple[str, float]] = {}   # entity_id → (Person, Zeitpunkt) des letzten Schaltens aus der Visu
        self._unsubs: list[Callable[[], None]] = []

    # ---------- Lebenszyklus ----------
    @callback
    def async_start(self) -> None:
        bus = self.hass.bus
        self._unsubs += [bus.async_listen("alarmo_failed_to_arm", self._on_failed),
                         bus.async_listen("alarmo_command_success", self._on_success),
                         bus.async_listen(EVENT_STATE_CHANGED, self._on_state)]

    @callback
    def async_stop(self) -> None:
        for u in self._unsubs:
            with contextlib.suppress(Exception):
                u()
        self._unsubs.clear()

    # ---------- Hilfen ----------
    def is_alarmo(self, eid: str) -> bool:
        entry = er.async_get(self.hass).async_get(eid)
        return bool(entry and entry.platform == "alarmo")

    def main(self) -> str | None:
        """Die Anlage, die Kopfzeile, Bedienblatt und Displays meinen (wie die Kopplung im Hausmodus)."""
        return self.monitor.house.panel()

    def _name(self, eid: str) -> str:
        st = self.hass.states.get(eid)
        return str(st.attributes.get("friendly_name") or eid) if st else eid

    def fails(self) -> dict[str, dict[str, Any]]:
        """Aktuelle Fehler (abgelaufene fallen weg)."""
        now = time.time()
        for e in [e for e, f in self.fehler.items() if now - f["ts"] > FAIL_S]:
            self.fehler.pop(e, None)
        return self.fehler

    def fail_text(self, f: dict[str, Any]) -> str:
        if f.get("reason") == "open_sensors" and f.get("sensors"):
            names = [self._name(s) for s in f["sensors"]]
            return f"{', '.join(names[:3])}{f' und {len(names) - 3} weitere' if len(names) > 3 else ''} offen"
        return REASON_TXT.get(f.get("reason", ""), "Anlage hat abgelehnt")

    def status(self) -> dict[str, Any]:
        """Fürs Panel: Fehler je Anlage (mit Text) und welche Anlagen von Alarmo sind."""
        ids = self.hass.states.async_entity_ids("alarm_control_panel")
        return {
            "fehler": {e: {**f, "text": self.fail_text(f), "names": [self._name(s) for s in f.get("sensors", [])]}
                       for e, f in self.fails().items()},
            "alarmo": [e for e in ids if self.is_alarmo(e)],
        }

    # ---------- Ereignisse ----------
    @callback
    def _on_failed(self, event: Event) -> None:
        eid = str(event.data.get("entity_id") or "")
        if not eid:
            return
        self.fehler[eid] = {"ts": time.time(), "reason": str(event.data.get("reason") or ""),
                            "sensors": [str(s) for s in (event.data.get("sensors") or [])][:12],
                            "mode": str(event.data.get("command") or event.data.get("arm_mode") or "")}
        self.monitor._schedule(0)

    @callback
    def _on_success(self, event: Event) -> None:
        if self.fehler.pop(str(event.data.get("entity_id") or ""), None) is not None:
            self.monitor._schedule(0)

    @callback
    def _on_state(self, event: Event) -> None:
        eid = str(event.data.get("entity_id") or "")
        if not eid.startswith("alarm_control_panel."):
            return
        new, old = event.data.get("new_state"), event.data.get("old_state")
        if new is None or old is None or old.state == new.state or old.state in ("unavailable", "unknown"):
            return
        if (is_armed(new.state) or new.state == "disarmed") and self.fehler.pop(eid, None) is not None:
            self.monitor._schedule(0)
        if new.state not in LOG_STATES:
            return
        by, at = self._by.get(eid, ("", 0.0))
        if time.time() - at > BY_S:
            by = str(new.attributes.get("changed_by") or "")
        name = self._name(eid)
        title = f"{name}: {STATE_TXT.get(new.state, new.state)}"
        if new.state == "disarmed" and old.state in ("pending", "triggered"):
            title += " (nach Alarm)" if old.state == "triggered" else " (beim Heimkommen)"
        self.monitor.book.anlage(title, by or None, eid, new.state)

    # ---------- Schalten ----------
    async def schalten(self, eid: str, action: str, by: str | None = None, force: bool = False,
                       sofort: bool = False) -> dict[str, Any]:
        """Anlage schalten; Ergebnis {ok, reason?, text?, sensors?}. „sofort“ überspringt die laufende Verzögerung,
        ``sofort=True`` beim Scharfschalten mit Alarmo die Ausgangsverzögerung (Saugroboter schaltet um)."""
        st = self.hass.states.get(eid)
        if st is None or not eid.startswith("alarm_control_panel.") or action not in ACTIONS:
            return {"ok": False, "reason": "unknown", "text": "Alarmanlage nicht gefunden"}
        alarmo = self.is_alarmo(eid)
        data: dict[str, Any] = {"entity_id": eid}
        if code := self.monitor.book.code:
            data["code"] = code
        if action == "sofort":
            if not alarmo:
                return {"ok": False, "reason": "unsupported", "text": "Nur mit Alarmo möglich"}
            domain, service, data = "alarmo", "skip_delay", {"entity_id": eid}
        elif action == "disarm":
            domain, service = ("alarmo", "disarm") if alarmo else ("alarm_control_panel", "alarm_disarm")
        elif alarmo:
            domain, service = "alarmo", "arm"
            data.update(mode=ARM[action][0], force=bool(force))
            if sofort:
                data["skip_delay"] = True
        else:
            domain, service = "alarm_control_panel", ARM[action][1]
        failed: list[dict] = []

        @callback
        def _catch(event: Event) -> None:
            if event.data.get("entity_id") == eid:
                failed.append(dict(event.data))

        unsub = self.hass.bus.async_listen("alarmo_failed_to_arm", _catch)
        if by:
            self._by[eid] = (by, time.time())
        try:
            await self.hass.services.async_call(domain, service, data, blocking=True)
            await asyncio.sleep(0.3)  # Alarmo meldet Fehler als Ereignis direkt nach dem Dienst
        except Exception as err:  # noqa: BLE001 – Fehlermeldung ans Panel statt Ausnahme
            _LOGGER.warning("Alarmanlage %s nicht geschaltet (%s): %s", eid, service, err)
            return {"ok": False, "reason": "error", "text": str(err)[:160]}
        finally:
            unsub()
        if failed:
            f = {"reason": str(failed[0].get("reason") or ""), "sensors": [str(s) for s in failed[0].get("sensors") or []]}
            return {"ok": False, **f, "text": self.fail_text(f), "names": [self._name(s) for s in f["sensors"]]}
        return {"ok": True}
