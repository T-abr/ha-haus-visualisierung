"""Medienquelle für die Hausfotos des Hausbaukastens (hausbau.py) und die Durchsagen (durchsage.py).

„AI Task“ nimmt Anhänge nur als Medienquelle an, Lautsprecher bekommen so eine signierte Adresse. Aufgelöst werden allein
``hausfoto/<name>`` und ``durchsage/<name>``; im Medien-Browser erscheint die Quelle leer.
"""

from __future__ import annotations

from homeassistant.components.media_player import MediaClass
from homeassistant.components.media_source import BrowseMediaSource, MediaSource, MediaSourceItem, PlayMedia, Unresolvable
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .durchsage import MIME, URL as DURCHSAGE_URL, datei
from .grundriss import CTYPE, NAME_RE
from .hausbau import FOTO_URL, foto_dir


async def async_get_media_source(hass: HomeAssistant) -> MediaSource:
    return HausfotoQuelle(hass)


class HausfotoQuelle(MediaSource):
    name = "Haus Visualisierung"

    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(DOMAIN)
        self.hass = hass

    async def async_resolve_media(self, item: MediaSourceItem) -> PlayMedia:
        art, _, name = item.identifier.partition("/")
        if art == "durchsage":
            if (clip := datei(name)) is None:
                raise Unresolvable("Durchsage nicht gefunden")
            return PlayMedia(f"{DURCHSAGE_URL}/{name}", MIME[clip.suffix[1:]])
        path = foto_dir(self.hass) / name
        if art != "hausfoto" or not NAME_RE.match(name) or not await self.hass.async_add_executor_job(path.is_file):
            raise Unresolvable("Foto nicht gefunden")
        return PlayMedia(f"{FOTO_URL}/{name}", CTYPE[name.rsplit(".", 1)[1]], path=path)

    async def async_browse_media(self, item: MediaSourceItem) -> BrowseMediaSource:
        return BrowseMediaSource(domain=DOMAIN, identifier=None, media_class=MediaClass.DIRECTORY, media_content_type="", title=self.name,
                                 can_play=False, can_expand=True, children=[])
