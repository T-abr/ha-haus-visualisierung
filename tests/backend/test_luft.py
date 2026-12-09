"""Luftqualität je Raum: Ampel, Warnregel „Luftqualität“, Kopplung an die Lüftung CW300 (pytest tests/backend)."""
from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import async_mock_service
from test_lueftung import MODES, _anlage
from test_push import _ent, _setup, _tick

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.luft import air_cfg, co2_level, voc_level
from custom_components.haus_visualisierung.store import sanitize

CO2 = {"device_class": "carbon_dioxide", "unit_of_measurement": "ppm", "state_class": "measurement", "friendly_name": "Büro CO₂"}


def test_ampel() -> None:
    cfg = air_cfg({})
    assert [co2_level(v, cfg) for v in (None, 600, 999, 1000, 1400, 1401)] == [None, 0, 0, 1, 1, 2]
    assert co2_level(1100, air_cfg({"luft": {"co2_gelb": 1200}})) == 0
    assert [voc_level(v, "ppb") for v in (100, 301, 1000)] == [0, 1, 2]
    assert [voc_level(v, "µg/m³") for v in (900, 1500, 3000)] == [0, 1, 2]
    assert voc_level(120, None) is None and voc_level(80, "%") is None  # Index ohne Einheit: nur der Wert


def test_einstellungen_bereinigt() -> None:
    out = sanitize({"luft": {"co2_gelb": 1500, "co2_rot": 1200, "alarm_min": 999, "cw300": True, "enabled": "ja"},
                    "alerts": {"builtin": {"luft": False}}})
    assert out["luft"] == {"enabled": True, "co2_gelb": 1500, "co2_rot": 1550, "hinweis": True, "alarm_min": 240, "cw300": True}
    assert out["alerts"]["builtin"]["luft"] is False
    assert sanitize({})["luft"]["cw300"] is False and sanitize({})["alerts"]["builtin"]["luft"] is True


async def _buero(hass: HomeAssistant) -> dict[str, str]:
    area = ar.async_get(hass).async_create("Büro").id
    reg = er.async_get(hass)
    return {
        "co2": _ent(hass, reg, area, "sensor", "buero_co2", "800", CO2),
        "fenster": _ent(hass, reg, area, "binary_sensor", "buero_fenster", "off", {"device_class": "window", "friendly_name": "Büro Fenster"}),
    }


async def test_meldung_nach_15_minuten(hass: HomeAssistant, freezer) -> None:
    ids = await _buero(hass)
    monitor = await _setup(hass)
    await _tick(hass)
    hass.states.async_set(ids["co2"], "1650", CO2)
    await _tick(hass)
    assert not [k for k in monitor._active if k.startswith("luft:")]  # erst nach 15 Minuten
    freezer.tick(timedelta(minutes=15, seconds=1))
    await _tick(hass, 31)
    await _tick(hass)
    a = next(v for k, v in monitor._active.items() if k.startswith("luft:"))
    assert a.level == "info" and "Büro" in a.title and a.detail == "1.650 ppm CO₂ – jetzt lüften" and a.to.startswith("raum/")

    # Fenster offen: es wird schon gelüftet
    hass.states.async_set(ids["fenster"], "on", {"device_class": "window", "friendly_name": "Büro Fenster"})
    await _tick(hass)
    assert not [k for k in monitor._active if k.startswith("luft:")]
    hass.states.async_set(ids["fenster"], "off", {"device_class": "window", "friendly_name": "Büro Fenster"})
    await _tick(hass)
    assert [k for k in monitor._active if k.startswith("luft:")]

    # Entwarnung erst unter Rot − 50 ppm
    hass.states.async_set(ids["co2"], "1380", CO2)
    await _tick(hass)
    assert [k for k in monitor._active if k.startswith("luft:")]
    hass.states.async_set(ids["co2"], "1340", CO2)
    await _tick(hass)
    assert not [k for k in monitor._active if k.startswith("luft:")]

    # Standard nur im Hausmodus Zuhause
    hass.states.async_set(ids["co2"], "1700", CO2)
    await _tick(hass)
    freezer.tick(timedelta(minutes=16))
    await _tick(hass, 31)
    await _tick(hass)
    assert [k for k in monitor._active if k.startswith("luft:")]
    monitor.house.set_mode("nacht", "Tobias")
    await _tick(hass)
    assert not [k for k in monitor._active if k.startswith("luft:")]


async def test_lueftung_koppeln(hass: HomeAssistant, freezer) -> None:
    vent = _anlage(hass, "Lueftung", "CW300")
    ids = await _buero(hass)
    monitor = await _setup(hass)
    calls = async_mock_service(hass, "select", "select_option")
    store = hass.data[DOMAIN]["store"]

    # Standard aus: nichts passiert
    hass.states.async_set(ids["co2"], "1600", CO2)
    await _tick(hass)
    freezer.tick(timedelta(minutes=16))
    await _tick(hass, 31)
    await _tick(hass)
    assert calls == []

    await store.async_patch([{"path": ["luft", "cw300"], "value": True}])
    await _tick(hass)
    assert calls[-1].data == {"entity_id": vent["modus"], "option": "intensiv"}
    hass.states.async_set(vent["modus"], "intensiv", {"options": MODES})
    await _tick(hass)
    n = len(calls)

    # Luft wieder gut: zurück auf Normal
    hass.states.async_set(ids["co2"], "900", CO2)
    await _tick(hass)
    assert calls[-1].data == {"entity_id": vent["modus"], "option": "normal"} and len(calls) == n + 1
    hass.states.async_set(vent["modus"], "normal", {"options": MODES})

    # Von Hand umgestellt (Stoßlüften): bleibt, wie es ist
    hass.states.async_set(ids["co2"], "1600", CO2)
    await _tick(hass)
    freezer.tick(timedelta(minutes=16))
    await _tick(hass, 31)
    await _tick(hass)
    assert calls[-1].data["option"] == "intensiv"
    hass.states.async_set(vent["modus"], "stosslueften", {"options": MODES})
    await _tick(hass)
    n = len(calls)
    hass.states.async_set(ids["co2"], "900", CO2)
    await _tick(hass)
    assert len(calls) == n

    # Abwesend: nicht hochschalten
    hass.states.async_set(vent["modus"], "normal", {"options": MODES})
    monitor.house.set_mode("abwesend", "Tobias")
    await hass.async_block_till_done()
    n = len(calls)
    hass.states.async_set(ids["co2"], "1600", CO2)
    await _tick(hass)
    freezer.tick(timedelta(minutes=16))
    await _tick(hass, 31)
    await _tick(hass)
    assert len(calls) == n
