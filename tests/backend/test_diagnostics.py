"""Diagnose für Fehlerberichte (diagnostics.py): Inhalt und geschwärzte Geheimnisse."""
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.haus_visualisierung.const import DOMAIN, VERSION
from custom_components.haus_visualisierung.diagnostics import async_get_config_entry_diagnostics
from custom_components.haus_visualisierung.pin import make_hash

LINK = "https://photos.icloud.com/shared/album/GeheimerSchluessel123"
CID = "a" * 20


async def test_diagnose(hass: HomeAssistant, hass_ws_client) -> None:
    assert await async_setup_component(hass, "http", {})
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    await hass.config_entries.flow.async_configure(result["flow_id"], {"name": "Haus", "icon": "mdi:home", "require_admin": False})
    await hass.async_block_till_done()
    entry = hass.config_entries.async_entries(DOMAIN)[0]

    client = await hass_ws_client(hass)
    # Link direkt setzen (über „save“ würde das Album abgerufen)
    hass.data[DOMAIN]["store"].data["wallpanel"]["photos"] = LINK
    await client.send_json({"id": 2, "type": f"{DOMAIN}/client_subscribe", "client": CID, "ua": "Testbrowser", "local": {}})
    assert (await client.receive_json())["success"]
    book = hass.data[DOMAIN]["monitor"].book
    book.pin = make_hash("1234")
    book.code = "9876"

    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["version"]["backend"] == VERSION and diag["version"]["frontend"] == VERSION
    assert diag["options"]["name"] == "Haus"
    assert diag["layout"]["wallpanel"]["photos"] == "**REDACTED**"
    assert diag["layout"]["camera_interval"] == 10
    geraet = next(g for g in diag["geraete"] if g["id"] == CID)
    assert geraet["ua"] == "Testbrowser" and geraet["online"] is True and geraet["user"] == "**REDACTED**"
    assert diag["displays"]["firmware"] is not None and diag["displays"]["geraete"] == []
    assert isinstance(diag["meldungen"]["protokoll"], list)
    text = repr(diag)
    assert "GeheimerSchluessel" not in text and "9876" not in text and book.pin["hash"] not in text
    # Original-Layout unverändert
    assert hass.data[DOMAIN]["store"].data["wallpanel"]["photos"] == LINK
