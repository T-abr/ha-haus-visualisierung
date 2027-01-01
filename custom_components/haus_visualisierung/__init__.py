"""Haus Visualisierung – eigenes Panel, das sich aus Etagen, Bereichen und Geräten aufbaut."""

from __future__ import annotations

import logging
from functools import partial
from pathlib import Path

import voluptuous as vol
from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.helpers import issue_registry as ir
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .alerts import AlertMonitor
from .const import (
    CONF_ICON,
    CONF_NAME,
    CONF_REQUIRE_ADMIN,
    CONF_THEME,
    DEFAULT_ICON,
    DEFAULT_NAME,
    DEFAULT_REQUIRE_ADMIN,
    DEFAULT_THEME,
    DOMAIN,
    PANEL_COMPONENT,
    PANEL_URL_PATH,
    VERSION,
)
from .display import SERVICE_TAP
from .display_hub import DisplayHub
from .display_setup import list_devices
from .durchsage import DurchsageUploadView, DurchsageView
from .firmware import ART, DISPLAY, NSPANEL, FirmwareStore, FirmwareView, store_key
from .backup import BackupBook
from .clients import ClientBook
from .essen import MealBook
from .fotos import FotoView, PhotoAlbum
from .grundriss import GrundrissUploadView, GrundrissView, cleanup as grundriss_cleanup, img_dir as grundriss_dir
from .hausbau import HausfotoUploadView, HausfotoView, cleanup as hausfoto_cleanup, foto_dir
from .hauspaket import (
    HauspaketBildView,
    HauspaketUploadView,
    HauspaketView,
    cleanup as hauspaket_cleanup,
    paket_dir,
)
from .klingel import KlingelBildView, RingBook
from .musik import CoverView
from .maintenance import MaintenanceBook
from .oberflaeche import ISSUE_NEUSTART, FrontendTausch, cards_url, drop_stale_gz, frontend_url, module_url
from .rezeptideen import Rezeptideen
from .rezeptlink import Tagesrezepte
from .store import LayoutStore
from .websocket import async_register_websocket

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
TAP_SCHEMA = vol.Schema({vol.Required("display"): vol.All(str, vol.Length(max=40)), vol.Required("ziel"): vol.All(str, vol.Length(max=200))})
PLATFORMS = ["binary_sensor", "button", "scene", "select", "sensor", "update"]



async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Statische Dateien, Karten und Websocket-Befehle einmalig registrieren."""
    data = hass.data.setdefault(DOMAIN, {})

    store = LayoutStore(hass)
    await store.async_load()
    data["store"] = store
    data["options"] = {}
    # Wartungsplaner: wann welche Aufgabe erledigt wurde; gelöschte Aufgaben fallen beim Speichern heraus
    book = MaintenanceBook(hass)
    await book.async_load()
    data["maintenance"] = book
    store.async_add_listener(lambda layout: book.prune({t["id"] for t in layout["maintenance"]["tasks"]}))
    # Sicherungen der Einstellungen (vor Updates, täglich vor dem Speichern, von Hand)
    backups = BackupBook(hass, store, book)
    await backups.async_load()
    data["backups"] = backups
    # Verbundene Geräte (iPad, Wandpanel, Echo …): Liste und Vorgaben je Gerät
    clients = ClientBook(hass)
    await clients.async_load()
    data["clients"] = clients
    hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, callback(lambda _e: clients.async_stop()))
    # Essensplan: Gerichte und Wochenplan
    data["essen"] = essen = MealBook(hass)
    await essen.async_load()
    data["rezeptideen"] = Rezeptideen(hass)
    data["tagesrezepte"] = Tagesrezepte()

    frontend_dir = Path(__file__).parent / "frontend"
    await hass.async_add_executor_job(drop_stale_gz, frontend_dir)
    # Die Adresse enthält die Version, also darf der Browser die Dateien lange zwischenspeichern:
    # Nach einem Update ändert sich die Adresse, alte Stände werden nie ausgeliefert.
    await hass.http.async_register_static_paths(
        [StaticPathConfig(frontend_url(VERSION), str(frontend_dir), True)]
    )
    # Auf jeder Seite nur der kleine Lader der Karten (haus-raum-card, haus-hausschnitt-card); deren Code und
    # das Panel (module_url) lädt der Browser erst, wenn er sie braucht.
    frontend.add_extra_js_url(hass, cards_url(VERSION))
    # Reine Frontend-Updates (HACS) ohne Neustart übernehmen, sonst Reparaturhinweis „Neustart nötig“
    ir.async_delete_issue(hass, DOMAIN, ISSUE_NEUSTART)
    tausch = FrontendTausch(hass, VERSION)
    await tausch.async_start()
    data["tausch"] = tausch
    hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, callback(lambda _e: tausch.async_stop()))

    # Wanddisplays: zuletzt aus GitHub geladene Firmware (Flashen aus dem Browser, Update über das Netz)
    # (Haus Display und NSPanel getrennt, je eigene Releases)
    for art in ART.values():
        firmware = FirmwareStore(hass, art)
        await firmware.async_load()
        data[store_key(art)] = firmware
        hass.http.register_view(FirmwareView(art))

    # Klingel-Standbilder für die Zeitleiste (nur angemeldet bzw. per signierter Adresse)
    hass.http.register_view(KlingelBildView())
    # Fotos des geteilten iCloud-Albums für den Bildschirmschoner
    hass.http.register_view(FotoView())
    # Grundriss je Etage: Bilder hochladen (Admins) und ausliefern
    hass.http.register_view(GrundrissView())
    hass.http.register_view(GrundrissUploadView())
    # Hauspaket fürs Design „3D-Haus“: ZIP hochladen (Admins), Beschreibung und Bilder ausliefern
    hass.http.register_view(HauspaketUploadView())
    hass.http.register_view(HauspaketView())
    hass.http.register_view(HauspaketBildView())
    # Hausbaukasten: Fotos als Vorlage hochladen und ausliefern (nur Admins)
    hass.http.register_view(HausfotoUploadView())
    hass.http.register_view(HausfotoView())
    # Cover der Musik-Player verkleinert fürs Wanddisplay (Zugang mit dem Schlüssel der Entität)
    hass.http.register_view(CoverView())
    # Durchsage: Sprachaufnahme annehmen, fertige Durchsage an die Lautsprecher ausliefern
    hass.http.register_view(DurchsageUploadView())
    hass.http.register_view(DurchsageView())

    async_register_websocket(hass)
    _LOGGER.info("Haus Visualisierung v%s geladen", VERSION)
    return True


def _options(entry: ConfigEntry) -> dict:
    merged = {**entry.data, **entry.options}
    return {
        CONF_NAME: merged.get(CONF_NAME, DEFAULT_NAME),
        CONF_ICON: merged.get(CONF_ICON, DEFAULT_ICON),
        CONF_THEME: merged.get(CONF_THEME, DEFAULT_THEME) or "",
        CONF_REQUIRE_ADMIN: merged.get(CONF_REQUIRE_ADMIN, DEFAULT_REQUIRE_ADMIN),
    }


async def _async_panel(hass: HomeAssistant, neu: bool = False) -> None:
    """Panel anmelden; nach einem Frontend-Update ohne Neustart (neu=True) mit der neuen Adresse ersetzen."""
    opts = hass.data[DOMAIN]["options"]
    version = hass.data[DOMAIN]["tausch"].version
    if neu:
        frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL_PATH,
        webcomponent_name=PANEL_COMPONENT,
        sidebar_title=opts[CONF_NAME],
        sidebar_icon=opts[CONF_ICON],
        module_url=module_url(version),
        embed_iframe=False,
        require_admin=opts[CONF_REQUIRE_ADMIN],
        config={"theme": opts[CONF_THEME], "version": version},
    )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Panel in der Seitenleiste anlegen."""
    opts = _options(entry)
    hass.data[DOMAIN]["options"] = opts

    await _async_panel(hass)
    hass.data[DOMAIN]["tausch"].panel_neu = partial(_async_panel, hass, True)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    # Warnungen im Hintergrund auswerten und per Push melden
    monitor = AlertMonitor(hass, hass.data[DOMAIN]["store"])
    await monitor.async_start()
    hass.data[DOMAIN]["monitor"] = monitor
    entry.async_on_unload(monitor.async_stop)
    # Wanddisplays (ESPHome): Inhalte je Display als sensor.haus_display_<id> und per Push ans Gerät, Tippen über den Dienst
    hub = DisplayHub(hass, monitor)
    await hub.async_start()
    hass.data[DOMAIN]["displays"] = hub
    entry.async_on_unload(hub.async_stop)
    hass.services.async_register(DOMAIN, SERVICE_TAP, hub.async_tap, schema=TAP_SCHEMA)
    entry.async_on_unload(lambda: hass.services.async_remove(DOMAIN, SERVICE_TAP))
    # Zeitleiste: jedes Klingeln mit Standbild merken
    rings = RingBook(hass, lambda: hass.data[DOMAIN]["store"].data)
    await rings.async_load()
    rings.async_start()
    hass.data[DOMAIN]["rings"] = rings
    entry.async_on_unload(rings.async_stop)
    # Bildschirmschoner: Fotos aus dem geteilten iCloud-Album regelmäßig holen
    fotos = PhotoAlbum(hass, lambda: hass.data[DOMAIN]["store"].data)
    await fotos.async_load()
    fotos.async_start(hass.data[DOMAIN]["store"])
    hass.data[DOMAIN]["fotos"] = fotos
    entry.async_on_unload(fotos.async_stop)
    # Display-Firmware: Releases von ha-haus-display regelmäßig prüfen, solange es ein Display oder Gerät gibt
    # (NSPanel-Firmware nur, wenn es ein NSPanel gibt)
    def _nspanel() -> bool:
        return any(d.get("typ") == "nspanel" for d in (*hub.displays, *list_devices(hass)))

    for art, wanted in ((DISPLAY, lambda: bool(hub.displays or list_devices(hass))), (NSPANEL, _nspanel)):
        fw_store: FirmwareStore = hass.data[DOMAIN][store_key(art)]
        fw_store.async_start(wanted)
        entry.async_on_unload(fw_store.async_stop)
    # Grundriss und Hauspaket: nicht mehr genutzte Bilder beim Start aufräumen
    hass.async_add_executor_job(grundriss_cleanup, grundriss_dir(hass), hass.data[DOMAIN]["store"].data)
    hass.async_add_executor_job(hauspaket_cleanup, paket_dir(hass), hass.data[DOMAIN]["store"].data)
    hass.async_add_executor_job(hausfoto_cleanup, foto_dir(hass), hass.data[DOMAIN]["store"].data)
    # Hausmodus (select.hausmodus) und Anzahl aktiver Meldungen (sensor.haus_alarme_aktiv)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Panel entfernen."""
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    frontend.async_remove_panel(hass, PANEL_URL_PATH)
    hass.data[DOMAIN]["tausch"].panel_neu = None
    hass.data[DOMAIN].pop("monitor", None)
    hass.data[DOMAIN].pop("displays", None)
    hass.data[DOMAIN].pop("rings", None)
    hass.data[DOMAIN].pop("fotos", None)
    return ok
