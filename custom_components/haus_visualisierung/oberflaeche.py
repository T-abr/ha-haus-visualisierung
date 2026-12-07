"""Frontend-Updates ohne Neustart von Home Assistant.

HACS (oder ein Kopieren von Hand) ersetzt die Dateien der Integration im laufenden Betrieb. Python-Code wirkt erst nach
einem Neustart, das Frontend liefert der statische Pfad dagegen direkt von der Platte. Weil die Adresse die Version
enthält und Browser sie lange zwischenspeichern, würden sie ohne Umstellen alte und neue Dateien mischen.

Ablauf: alle PRUEF_ABSTAND schauen, ob sich die Version in manifest.json geändert hat. Erst wenn dieselbe neue Version
zweimal hintereinander gelesen wird (Kopieren abgeschlossen), wird der Fingerabdruck des Backends mit dem beim Start
verglichen (alle .py, .json und .yaml außerhalb von frontend/; aus const.py die Zeile VERSION und aus manifest.json
der Eintrag "version" herausgerechnet, die ändern sich bei jedem Release):
- gleich: neuen Pfad /haus_visualisierung_static/<neu> anmelden, Panel und Karten-Lader auf die neue Adresse umstellen
  und offenen Panels die neue Version melden (SIGNAL_VERSION → Abo `subscribe`). Wandpanels laden dann selbst neu,
  andere Browser zeigen einen Hinweis mit Knopf „Neu laden“.
- verschieden: Reparaturhinweis „Neustart nötig“ (Einstellungen → Reparaturen), nichts wird umgestellt.
Alte Pfade bleiben angemeldet (aiohttp kann sie nicht abmelden); sie zeigen auf denselben Ordner.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from pathlib import Path

from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_interval

from .const import DOMAIN, STATIC_URL

_LOGGER = logging.getLogger(__name__)

BASIS = Path(__file__).parent
FRONTEND_DIR = BASIS / "frontend"
PRUEF_ABSTAND = timedelta(seconds=30)
SIGNAL_VERSION = f"{DOMAIN}_frontend_version"
ISSUE_NEUSTART = "neustart_noetig"
_VERSION_ZEILE = re.compile(rb"^VERSION\s*=.*$", re.M)


def frontend_url(version: str) -> str:
    return f"{STATIC_URL}/{version}"


def module_url(version: str) -> str:
    return f"{frontend_url(version)}/haus-visualisierung.js"


def cards_url(version: str) -> str:
    return f"{frontend_url(version)}/karten-loader.js"


def drop_stale_gz(frontend_dir: Path) -> None:
    """Vorgepackte .js.gz (aus dem Release-ZIP) entfernen, wenn die .js daneben neuer ist.

    aiohttp liefert die .gz bevorzugt aus; nach einer Installation ohne ZIP (z. B. Dateien von Hand kopiert)
    bekäme der Browser sonst den alten Stand.
    """
    for gz in frontend_dir.rglob("*.js.gz"):
        js = gz.with_suffix("")
        try:
            if not js.is_file() or js.stat().st_mtime > gz.stat().st_mtime:
                gz.unlink()
        except OSError:
            pass


def read_version(basis: Path = BASIS) -> str | None:
    try:
        return str(json.loads((basis / "manifest.json").read_text(encoding="utf-8"))["version"])
    except (OSError, ValueError, KeyError):
        return None


def fingerprint(basis: Path = BASIS) -> str:
    """Prüfsumme über alles, was nur ein Neustart wirksam macht (Python, Übersetzungen, Dienste, Manifest)."""
    h = hashlib.sha256()
    for p in sorted(basis.rglob("*")):
        rel = p.relative_to(basis)
        if not p.is_file() or rel.parts[0] in ("frontend", "brand") or "__pycache__" in rel.parts:
            continue
        if p.suffix not in (".py", ".json", ".yaml"):
            continue
        data = p.read_bytes()
        if rel.as_posix() == "const.py":
            data = _VERSION_ZEILE.sub(b"", data)
        elif rel.as_posix() == "manifest.json":
            try:
                m = json.loads(data)
                m.pop("version", None)
                data = json.dumps(m, sort_keys=True).encode()
            except ValueError:
                pass
        h.update(rel.as_posix().encode() + b"\0" + data + b"\0")
    return h.hexdigest()


class FrontendTausch:
    """Merkt die ausgelieferte Frontend-Version und stellt nach einem reinen Frontend-Update um."""

    def __init__(self, hass: HomeAssistant, version: str, basis: Path = BASIS) -> None:
        self.hass = hass
        self.version = version
        self.basis = basis
        self.neustart_noetig = False
        self._fp: str | None = None
        self._kandidat: str | None = None
        self._unsub: CALLBACK_TYPE | None = None
        self._busy = False
        # Wird beim Umstellen aufgerufen, um das Panel mit der neuen Adresse anzumelden (setzt __init__.py)
        self.panel_neu: Callable[[], Awaitable[None]] | None = None

    async def async_start(self) -> None:
        self._fp = await self.hass.async_add_executor_job(fingerprint, self.basis)
        self._unsub = async_track_time_interval(self.hass, self._async_tick, PRUEF_ABSTAND)

    @callback
    def async_stop(self) -> None:
        if self._unsub:
            self._unsub()
            self._unsub = None

    async def _async_tick(self, _now: datetime | None = None) -> None:
        if self.neustart_noetig or self._busy:
            return
        self._busy = True
        try:
            await self.async_pruefen()
        finally:
            self._busy = False

    async def async_pruefen(self) -> str:
        """Ein Prüfschritt; Ergebnis für Tests und Protokoll: gleich, warten, neustart, umgestellt."""
        neu = await self.hass.async_add_executor_job(read_version, self.basis)
        if not neu or neu == self.version:
            self._kandidat = None
            return "gleich"
        if self._kandidat != neu:
            self._kandidat = neu  # noch einmal abwarten, falls gerade kopiert wird
            return "warten"
        self._kandidat = None
        fp = await self.hass.async_add_executor_job(fingerprint, self.basis)
        if fp != self._fp:
            self.neustart_noetig = True
            ir.async_create_issue(
                self.hass, DOMAIN, ISSUE_NEUSTART, is_fixable=False, severity=ir.IssueSeverity.WARNING,
                translation_key=ISSUE_NEUSTART, translation_placeholders={"alt": self.version, "neu": neu},
            )
            _LOGGER.info("Haus Visualisierung %s installiert: Backend geändert, Neustart nötig", neu)
            return "neustart"
        await self._async_umstellen(neu)
        return "umgestellt"

    async def _async_umstellen(self, neu: str) -> None:
        alt = self.version
        await self.hass.async_add_executor_job(drop_stale_gz, self.basis / "frontend")
        await self.hass.http.async_register_static_paths(
            [StaticPathConfig(frontend_url(neu), str(self.basis / "frontend"), True)]
        )
        frontend.remove_extra_js_url(self.hass, cards_url(alt))
        frontend.add_extra_js_url(self.hass, cards_url(neu))
        self.version = neu
        if self.panel_neu:
            await self.panel_neu()
        async_dispatcher_send(self.hass, SIGNAL_VERSION, neu)
        _LOGGER.info("Haus Visualisierung: Frontend ohne Neustart von %s auf %s umgestellt", alt, neu)
