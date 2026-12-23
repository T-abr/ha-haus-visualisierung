"""Push-Meldungen je Person: wer welche Meldung aufs Handy bekommt (Einstellungen → Benachrichtigen).

- Handy einer Person: automatisch über die Companion-App. Die Person (``person.*``) kennt ihre Geräte-Tracker;
  stammt einer von ``mobile_app``, gehört das Gerät der Person und sein Dienst heißt
  ``notify.mobile_app_<gerätename>``. In den Einstellungen änderbar (``push.persons.<id>.targets``).
- Je Person (``push.persons.<id>``, ``<id>`` = Entität ohne „person.“): an/aus, Stufen, nur wenn zuhause bzw.
  unterwegs, Ruhezeit (von/bis und/oder solange der Hausmodus „Nacht“ ist), abgewählte Themen.
- Ruhezeit: Alarme kommen laut, Warnungen und Hinweise kommen lautlos an und werden nicht nachgereicht.
- Alarme kommen unabhängig von Ort und Thema (nur der Stufen-Schalter der Person zählt).
- Weitere Empfänger (``push.extra``): notify-Dienste ohne Person (z. B. Telegram), bekommen alles nach den
  allgemeinen Stufen.
- Früher gewählte Empfänger (``push.targets``) gelten weiter, bis die Personen eingestellt sind: Personen ohne
  eigene Einstellung bekommen nur dann Meldungen, wenn eines ihrer Handys gewählt war; gewählte Dienste ohne
  Person zählen als weitere Empfänger.
- Ohne jede Zuordnung (keine Person mit Handy, keine weiteren Empfänger): wie früher alle ``mobile_app_*``.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify

LEVELS = ("alarm", "warn", "info")
WHERE = ("immer", "zuhause", "unterwegs")
# Themen nach dem Präfix des Meldungsschlüssels (abwählbar je Person)
TOPICS: list[tuple[str, str, tuple[str, ...]]] = [
    ("sicherheit", "Sicherheit (Fenster, Türen, Schlösser, Kameras, Wasser)",
     ("contact:", "lock:", "garage:", "alarmpanel:", "presence:", "safety:", "kameras:", "water_flow:", "standort:")),
    ("klima", "Klima und Lüftung", ("heat:", "mold:", "lueftung:")),
    ("wetter", "Wetter", ("wx:",)),
    ("geraete", "Haushaltsgeräte und Wallbox", ("appliance:", "wallbox:")),
    ("technik", "Technik und Wartung (Batterien, Geräte offline, Akku)", ("battery", "offline", "akku:", "maint:")),
    ("eigene", "Eigene Regeln", ("rule:",)),
]
TOPIC_IDS = tuple(t[0] for t in TOPICS)
PERSON_DEFAULT: dict[str, Any] = {
    "enabled": True,
    "targets": [],                 # notify-Dienste ohne „notify.“; leer = automatisch (Companion-App)
    "levels": {"alarm": True, "warn": True, "info": True},
    "where": "immer",              # immer | zuhause | unterwegs (gilt nicht für Alarme)
    "quiet": False,                # Ruhezeit nach Uhrzeit …
    "quiet_from": "22:00",
    "quiet_to": "06:30",
    "quiet_night": False,          # … und/oder solange der Hausmodus „Nacht“ ist
    "topics_off": [],              # abgewählte Themen (TOPICS); gilt nicht für Alarme
}


def topic_of(key: str) -> str | None:
    for tid, _name, prefixes in TOPICS:
        if key.startswith(prefixes):
            return tid
    return None


def _minutes(hhmm: str) -> int:
    try:
        h, m = str(hhmm).split(":")[:2]
        return int(h) * 60 + int(m)
    except (ValueError, AttributeError):
        return 0


def in_window(start: str, end: str, now: datetime) -> bool:
    """Liegt ``now`` (Ortszeit) im Zeitfenster von … bis (auch über Mitternacht)?"""
    a, b, t = _minutes(start), _minutes(end), now.hour * 60 + now.minute
    if a == b:
        return False
    return a <= t < b if a < b else t >= a or t < b


def person_id(entity_id: str) -> str:
    return entity_id.removeprefix("person.")


def auto_phones(hass: HomeAssistant, entity_id: str, services: set[str] | None = None) -> list[str]:
    """notify-Dienste der Companion-App-Geräte einer Person (über ihre Geräte-Tracker)."""
    st = hass.states.get(entity_id)
    if st is None:
        return []
    if services is None:
        services = set(hass.services.async_services().get("notify", {}))
    ent_reg, dev_reg = er.async_get(hass), dr.async_get(hass)
    out: list[str] = []
    for tracker in st.attributes.get("device_trackers") or []:
        ent = ent_reg.async_get(tracker) if isinstance(tracker, str) else None
        if ent is None or ent.platform != "mobile_app" or not ent.device_id:
            continue
        dev = dev_reg.async_get(ent.device_id)
        if dev is None or not dev.name:
            continue
        svc = f"mobile_app_{slugify(dev.name)}"
        if svc in services and svc not in out:
            out.append(svc)
    return out


@dataclass
class Person:
    """Eine Person mit ihren Handys und Einstellungen (für einen Versand)."""

    entity_id: str
    name: str
    home: bool
    phones: list[str]
    auto: list[str]
    cfg: dict[str, Any]
    enabled: bool = True
    quiet_now: bool = False

    @property
    def id(self) -> str:
        return person_id(self.entity_id)


class Empfaenger:
    """Ermittelt die Empfänger einer Meldung aus ``layout["push"]`` und den Personen in Home Assistant."""

    def __init__(self, hass: HomeAssistant, get_layout, get_mode) -> None:
        self.hass = hass
        self._layout = get_layout
        self._mode = get_mode

    @property
    def push(self) -> dict:
        return self._layout().get("push", {})

    def _services(self) -> set[str]:
        return set(self.hass.services.async_services().get("notify", {}))

    def persons(self, now: datetime | None = None) -> list[Person]:
        push, services = self.push, self._services()
        conf = push.get("persons") or {}
        legacy = [t for t in push.get("targets") or [] if t in services]
        now = now or dt_util.now()
        night = self._mode() == "nacht"
        out: list[Person] = []
        for st in self.hass.states.async_all("person"):
            pid = person_id(st.entity_id)
            auto = auto_phones(self.hass, st.entity_id, services)
            cfg = {**PERSON_DEFAULT, **(conf.get(pid) or {})}
            phones = [t for t in cfg.get("targets") or [] if t in services] or auto
            if pid in conf:
                enabled = bool(cfg.get("enabled", True))
            else:
                enabled = not legacy or any(p in legacy for p in phones)
            quiet = bool(cfg.get("quiet") and in_window(cfg.get("quiet_from", ""), cfg.get("quiet_to", ""), now)) \
                or bool(cfg.get("quiet_night") and night)
            out.append(Person(st.entity_id, st.name or pid, st.state == "home", phones, auto, cfg, enabled, quiet))
        return out

    def extra(self, persons: list[Person] | None = None) -> list[str]:
        """Weitere Empfänger ohne Person (eingestellt bzw. aus der alten Empfängerliste)."""
        push, services = self.push, self._services()
        persons = self.persons() if persons is None else persons
        mine = {p for x in persons for p in x.phones}
        legacy = [t for t in push.get("targets") or [] if t in services and t not in mine]
        return list(dict.fromkeys([*(t for t in push.get("extra") or [] if t in services), *legacy]))

    def _fallback(self) -> list[str]:
        return sorted(s for s in self._services() if s.startswith("mobile_app_"))

    def for_alert(self, key: str, level: str) -> dict[str, bool]:
        """Ziele einer neuen Meldung → lautlos (Ruhezeit)? Allgemeine Stufen prüft der Aufrufer."""
        persons = self.persons()
        out: dict[str, bool] = {}
        topic = topic_of(key)
        for p in persons:
            if not p.enabled or not p.phones or not (p.cfg.get("levels") or {}).get(level, True):
                continue
            if level != "alarm":
                where = p.cfg.get("where", "immer")
                if (where == "zuhause" and not p.home) or (where == "unterwegs" and p.home):
                    continue
                if topic and topic in (p.cfg.get("topics_off") or []):
                    continue
            quiet = p.quiet_now and level != "alarm"
            for t in p.phones:
                out[t] = out.get(t, True) and quiet
        for t in self.extra(persons):
            out.setdefault(t, False)
        if not out and not any(p.phones for p in persons) and not self.extra(persons):
            out = dict.fromkeys(self._fallback(), False)
        return out

    def everyone(self) -> list[str]:
        """Alle Ziele ohne Filter (Eskalation, Testmeldung): Handys aller eingeschalteten Personen + weitere."""
        persons = self.persons()
        out = [t for p in persons if p.enabled for t in p.phones]
        out += self.extra(persons)
        if not out and not any(p.phones for p in persons):
            out = self._fallback()
        return list(dict.fromkeys(out))

    def at_home(self, without: str = "") -> list[str]:
        """Handys der eingeschalteten Personen, die gerade zuhause sind (z. B. für „kommt heim“)."""
        return list(dict.fromkeys(t for p in self.persons() if p.enabled and p.home and p.entity_id != without
                                  for t in p.phones))

    def status(self) -> list[dict]:
        """Personen für die Einstellungen: erkannte Handys, Ruhezeit jetzt, zuhause."""
        return [{"id": p.id, "entity_id": p.entity_id, "name": p.name, "auto": p.auto, "phones": p.phones,
                 "enabled": p.enabled, "quiet": p.quiet_now, "home": p.home} for p in self.persons()]


def quiet_payload(payload: dict) -> dict:
    """Meldung lautlos zustellen (Ruhezeit): iOS „passiv“, Android eigener Kanal mit geringer Wichtigkeit."""
    data = dict(payload.get("data") or {})
    data["push"] = {k: v for k, v in (data.get("push") or {}).items() if k != "sound"}
    data["push"]["interruption-level"] = "passive"
    data["channel"] = "Haus Ruhezeit"
    data["importance"] = "low"
    data.pop("priority", None)
    return {**payload, "data": data}
