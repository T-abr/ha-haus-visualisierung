"""Frontend-Updates ohne Neustart (oberflaeche.py): Fingerabdruck, Umstellen, Reparaturhinweis."""
import json
from pathlib import Path

from homeassistant import config_entries
from homeassistant.components import frontend
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component

from custom_components.haus_visualisierung.const import DOMAIN, PANEL_URL_PATH, VERSION
from custom_components.haus_visualisierung.oberflaeche import (
    ISSUE_NEUSTART,
    FrontendTausch,
    cards_url,
    fingerprint,
    frontend_url,
    module_url,
    read_version,
)


def _basis(tmp: Path, version: str = "1.0.0") -> Path:
    (tmp / "frontend" / "modules").mkdir(parents=True)
    (tmp / "translations").mkdir()
    (tmp / "manifest.json").write_text(json.dumps({"domain": DOMAIN, "version": version}))
    (tmp / "const.py").write_text(f'DOMAIN = "x"\nVERSION = "{version}"\nA = 1\n')
    (tmp / "logik.py").write_text("def f():\n    return 1\n")
    (tmp / "translations" / "de.json").write_text("{}")
    (tmp / "frontend" / "haus-visualisierung.js").write_text("// alt")
    (tmp / "frontend" / "modules" / "version.js").write_text(f'const VERSION = "{version}";')
    return tmp


def _neue_version(basis: Path, version: str) -> None:
    (basis / "manifest.json").write_text(json.dumps({"domain": DOMAIN, "version": version}))
    (basis / "const.py").write_text(f'DOMAIN = "x"\nVERSION = "{version}"\nA = 1\n')
    (basis / "frontend" / "modules" / "version.js").write_text(f'const VERSION = "{version}";')


def test_fingerabdruck_ohne_versionsnummer(tmp_path: Path) -> None:
    basis = _basis(tmp_path)
    fp = fingerprint(basis)
    _neue_version(basis, "1.0.1")
    (basis / "frontend" / "haus-visualisierung.js").write_text("// neu")
    assert fingerprint(basis) == fp  # nur Version und Frontend geändert
    assert read_version(basis) == "1.0.1"
    (basis / "const.py").write_text('DOMAIN = "x"\nVERSION = "1.0.1"\nA = 2\n')
    assert fingerprint(basis) != fp
    (basis / "const.py").write_text('DOMAIN = "x"\nVERSION = "1.0.1"\nA = 1\n')
    (basis / "translations" / "de.json").write_text('{"a": 1}')
    assert fingerprint(basis) != fp


async def test_reines_frontend_update_wird_umgestellt(hass: HomeAssistant, hass_client, tmp_path: Path) -> None:
    assert await async_setup_component(hass, "http", {})
    assert await async_setup_component(hass, "frontend", {})
    basis = _basis(tmp_path)
    frontend.add_extra_js_url(hass, cards_url("1.0.0"))
    tausch = FrontendTausch(hass, "1.0.0", basis)
    await tausch.async_start()
    panel_neu = []

    async def _panel() -> None:
        panel_neu.append(tausch.version)

    tausch.panel_neu = _panel
    assert await tausch.async_pruefen() == "gleich"
    _neue_version(basis, "1.0.1")
    assert await tausch.async_pruefen() == "warten"  # erst beim zweiten Mal (Kopieren könnte noch laufen)
    assert await tausch.async_pruefen() == "umgestellt"
    assert tausch.version == "1.0.1" and panel_neu == ["1.0.1"]
    extra = hass.data["frontend_extra_module_url"].urls
    assert cards_url("1.0.1") in extra and cards_url("1.0.0") not in extra
    client = await hass_client()
    r = await client.get(f"{frontend_url('1.0.1')}/modules/version.js")
    assert r.status == 200 and "1.0.1" in await r.text()
    assert await tausch.async_pruefen() == "gleich"
    tausch.async_stop()


async def test_backend_geaendert_meldet_neustart(hass: HomeAssistant, tmp_path: Path) -> None:
    assert await async_setup_component(hass, "http", {})
    basis = _basis(tmp_path)
    tausch = FrontendTausch(hass, "1.0.0", basis)
    await tausch.async_start()
    _neue_version(basis, "1.1.0")
    (basis / "logik.py").write_text("def f():\n    return 2\n")
    assert await tausch.async_pruefen() == "warten"
    assert await tausch.async_pruefen() == "neustart"
    assert tausch.version == "1.0.0" and tausch.neustart_noetig
    issue = ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_NEUSTART)
    assert issue is not None and issue.translation_placeholders == {"alt": "1.0.0", "neu": "1.1.0"}
    tausch.async_stop()


async def test_panel_und_abo_bekommen_neue_version(hass: HomeAssistant, hass_ws_client) -> None:
    assert await async_setup_component(hass, "http", {})
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Haus", "icon": "mdi:home-variant", "require_admin": False}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    tausch = hass.data[DOMAIN]["tausch"]
    assert tausch.version == VERSION

    # Wie HomeAssistantHTTP.start(): Router nicht einfrieren, damit Pfade auch nach dem Start dazukommen dürfen
    hass.http.app._router.freeze = lambda: None
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/subscribe"})
    assert (await client.receive_json())["success"]
    assert (await client.receive_json())["event"]["version"] == VERSION

    await tausch._async_umstellen("99.0.0")
    await hass.async_block_till_done()
    msg = await client.receive_json()
    assert msg["type"] == "event" and msg["event"] == {"version": "99.0.0"}
    panel = hass.data[frontend.DATA_PANELS][PANEL_URL_PATH]
    assert panel.config["_panel_custom"]["module_url"] == module_url("99.0.0")
    assert panel.config["version"] == "99.0.0"
    await client.send_json({"id": 2, "type": f"{DOMAIN}/info"})
    assert (await client.receive_json())["result"]["version"] == "99.0.0"
