"""Lüftung: Integration „Lüftung CW300“ und frei zugeordnete Anlagen – Erkennung, Warnregel, Hausmodus (pytest tests/backend)."""
from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service
from test_push import _setup, _tick

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.lueftung import guess_labelled, mode_map, vent_alerts, vent_entities
from custom_components.haus_visualisierung.store import sanitize

MODES = ["aus", "abwesend", "normal", "intensiv", "stosslueften", "manuell"]


def _anlage(hass, title: str, model: str, area_id: str | None = None) -> dict[str, str]:
    """Gerät mit den Entitäten der Lüftungs-Integration anlegen (Plattform lueftung_cw300, feste Schlüssel)."""
    entry = MockConfigEntry(domain="lueftung_cw300", title=title)
    entry.add_to_hass(hass)
    dev = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={("lueftung_cw300", entry.entry_id)},
                                                  name=title, model=model)
    if area_id:
        dr.async_get(hass).async_update_device(dev.id, area_id=area_id)
    reg, slug, ids = er.async_get(hass), title.lower(), {}
    for domain, key, state, attrs in (
        ("select", "modus", "normal", {"options": MODES}),
        ("binary_sensor", "storung_abluftlufter", "off", {"device_class": "problem"}),
        ("binary_sensor", "filter_wechseln", "off", {"device_class": "problem"}),
        ("sensor", "filter_laufzeit", "120.5", {"unit_of_measurement": "h"}),
        ("number", "filter_wechselintervall", "4000", {"unit_of_measurement": "h"}),
        ("button", "filter_zurucksetzen", "unknown", {}),
    ):
        e = reg.async_get_or_create(domain, "lueftung_cw300", f"{entry.entry_id}_{key}", suggested_object_id=f"{slug}_{key}",
                                    config_entry=entry, device_id=dev.id, translation_key=key)
        hass.states.async_set(e.entity_id, state, attrs)
        ids[key] = e.entity_id
    return ids


def test_einstellungen_bereinigt() -> None:
    out = sanitize({"lueftung": {"house_mode": True, "enabled": "ja", "foo": 1}, "alerts": {"builtin": {"lueftung": False}}})
    assert out["lueftung"] == {"enabled": True, "house_mode": True, "ents": {}, "modes": {}}
    assert out["alerts"]["builtin"]["lueftung"] is False
    assert sanitize({})["lueftung"] == {"enabled": True, "house_mode": False, "ents": {}, "modes": {}}
    out = sanitize({"lueftung": {"ents": {"modus": "select.kwl", "stellwert": "kein id", "foo": "sensor.x"},
                                 "modes": {"abwesend": " Away ", "normal": 3, "turbo": "x"}}})["lueftung"]
    assert out["ents"] == {"modus": "select.kwl"} and out["modes"] == {"abwesend": "Away"}


async def test_erkennung_echte_anlage_zuerst(hass: HomeAssistant) -> None:
    assert vent_entities(hass) == {}
    _anlage(hass, "Simu", "CW300 (baugleich CWL-300 B) – Simulation")
    echt = _anlage(hass, "Lueftung", "CW300 (baugleich CWL-300 B)")
    assert vent_entities(hass)["modus"] == echt["modus"]


async def test_stoerung_und_filter(hass: HomeAssistant, freezer) -> None:
    # Im Bereich, damit die Melder-Regel sie sehen würde: Störung und Filter dürfen dort nicht doppelt erscheinen
    area = ar.async_get(hass).async_create("Technik").id
    ids = _anlage(hass, "Lueftung", "CW300", area)
    monitor = await _setup(hass)
    await _tick(hass)
    assert ids["storung_abluftlufter"] not in monitor.sensors("safety")
    hass.states.async_set(ids["storung_abluftlufter"], "on", {"device_class": "problem"})
    await _tick(hass)
    key = f"lueftung:{ids['storung_abluftlufter']}"
    assert key not in monitor._active  # erst nach einer Minute
    freezer.tick(timedelta(seconds=61))
    await _tick(hass, 31)
    await _tick(hass)
    a = monitor._active[key]
    assert a.level == "alarm" and a.to == "klima" and "Störung" in a.title
    assert not [k for k in monitor._active if k.startswith("safety:")]

    # Filter ist feste Aufgabe im Wartungsplaner: Meldung aus der Wartung, nicht doppelt aus der Regel „Lüftung“
    hass.states.async_set(ids["filter_wechseln"], "on", {"device_class": "problem"})
    await _tick(hass)
    f = monitor._active["maint:cw300"]
    assert f.level == "info" and f.detail == "120 h Laufzeit" and f.path == "wartung" and "Lüftungsfilter" in f.title
    assert f"lueftung:{ids['filter_wechseln']}" not in monitor._active
    # Schalter aus → wieder über die Regel „Lüftung“
    await hass.data[DOMAIN]["store"].async_patch([{"path": ["maintenance", "cw300"], "value": False}])
    await _tick(hass)
    f = monitor._active[f"lueftung:{ids['filter_wechseln']}"]
    assert f.level == "info" and f.detail == "120 h Laufzeit" and "maint:cw300" not in monitor._active

    hass.states.async_set(ids["storung_abluftlufter"], "off", {"device_class": "problem"})
    await _tick(hass)
    assert key not in monitor._active

    # Regel aus: keine Meldungen mehr
    await hass.data[DOMAIN]["store"].async_patch([{"path": ["alerts", "builtin", "lueftung"], "value": False}])
    await _tick(hass)
    assert not [k for k in monitor._active if k.startswith("lueftung:")]


async def test_hausmodus_koppeln(hass: HomeAssistant) -> None:
    ids = _anlage(hass, "Lueftung", "CW300")
    monitor = await _setup(hass)
    calls = async_mock_service(hass, "select", "select_option")  # nach dem Einrichten, sonst gilt der echte Dienst
    house = monitor.house

    # Standard: aus, nichts passiert
    house.set_mode("abwesend", "Tobias")
    await hass.async_block_till_done()
    assert calls == []
    house.set_mode("zuhause", "Tobias")

    await hass.data[DOMAIN]["store"].async_patch([{"path": ["lueftung", "house_mode"], "value": True}])
    await hass.async_block_till_done()
    house.set_mode("urlaub", "Tobias")
    await hass.async_block_till_done()
    assert calls[-1].data == {"entity_id": ids["modus"], "option": "abwesend"}

    # zurück: nur wenn die Lüftung noch auf „Abwesend“ steht
    hass.states.async_set(ids["modus"], "abwesend", {"options": MODES})
    house.set_mode("zuhause", "Tobias")
    await hass.async_block_till_done()
    assert calls[-1].data == {"entity_id": ids["modus"], "option": "normal"}
    n = len(calls)
    hass.states.async_set(ids["modus"], "intensiv", {"options": MODES})
    house.set_mode("abwesend", "Tobias")
    await hass.async_block_till_done()
    hass.states.async_set(ids["modus"], "intensiv", {"options": MODES})  # jemand hat von Hand umgestellt
    house.set_mode("zuhause", "Tobias")
    await hass.async_block_till_done()
    assert len(calls) == n + 1  # nur der Wechsel nach „Abwesend“

    # ausgeschaltete Lüftung bleibt aus
    hass.states.async_set(ids["modus"], "aus", {"options": MODES})
    house.set_mode("abwesend", "Tobias")
    await hass.async_block_till_done()
    assert len(calls) == n + 1


def _fremde(hass, label: bool = True, modus: str = "select") -> dict[str, str]:
    """Lüftung einer anderen Integration (Plattform „kwl“), Gerät mit dem Label „Haus Lüftung“."""
    entry = MockConfigEntry(domain="kwl", title="KWL")
    entry.add_to_hass(hass)
    dev_reg, reg = dr.async_get(hass), er.async_get(hass)
    dev = dev_reg.async_get_or_create(config_entry_id=entry.entry_id, identifiers={("kwl", "1")}, name="KWL")
    if label:
        dev_reg.async_update_device(dev.id, labels={"haus_lueftung"})
    ids = {}
    for domain, oid, state, attrs in (
        ("fan", "kwl", "on", {"preset_modes": ["Home", "Away", "Boost"], "preset_mode": "Home", "percentage": 40}) if modus == "fan" else
        ("select", "kwl_betriebsart", "Auto", {"options": ["Off", "Away", "Auto", "Boost"]}),
        ("sensor", "kwl_luefterstufe", "40", {"unit_of_measurement": "%"}),
        ("sensor", "kwl_feuchte", "50", {"unit_of_measurement": "%", "device_class": "humidity"}),
        ("sensor", "kwl_aussenluft", "4.5", {"unit_of_measurement": "°C", "device_class": "temperature"}),
        ("sensor", "kwl_abluft", "21", {"unit_of_measurement": "°C", "device_class": "temperature"}),
        ("binary_sensor", "kwl_fehler", "off", {"device_class": "problem"}),
        ("binary_sensor", "kwl_filter", "off", {}),
        ("sensor", "kwl_filter_betriebsstunden", "100", {"unit_of_measurement": "h"}),
    ):
        e = reg.async_get_or_create(domain, "kwl", oid, suggested_object_id=oid, config_entry=entry, device_id=dev.id)
        hass.states.async_set(e.entity_id, state, attrs)
        ids[oid] = e.entity_id
    return ids


def test_label_zuordnung_und_modi() -> None:
    cands = [(e, e, a) for e, a in (
        ("select.kwl_betriebsart", {"options": ["Off", "Away", "Auto", "Boost"]}),
        ("sensor.kwl_feuchte", {"unit_of_measurement": "%", "device_class": "humidity"}),
        ("sensor.kwl_luefterstufe", {"unit_of_measurement": "%"}),
        ("sensor.kwl_aussenluft", {"device_class": "temperature"}),
        ("binary_sensor.kwl_filter", {}),
        ("binary_sensor.kwl_fehler", {"device_class": "problem"}),
        ("sensor.kwl_filter_restzeit", {"unit_of_measurement": "h"}),
    )]
    g = guess_labelled(cands)
    assert g == {"modus": "select.kwl_betriebsart", "stellwert": "sensor.kwl_luefterstufe", "temperatur_aussenluft": "sensor.kwl_aussenluft",
                 "filter_wechseln": "binary_sensor.kwl_filter", "storung_abluftlufter": "binary_sensor.kwl_fehler"}
    from homeassistant.core import State
    st = State("select.kwl_betriebsart", "Auto", {"options": ["Off", "Away", "Auto", "Boost"]})
    assert mode_map(st) == {"aus": "Off", "abwesend": "Away", "normal": "Auto", "intensiv": "Boost"}
    assert mode_map(st, {"intensiv": "Auto", "normal": "Boost", "aus": "gibt es nicht"})["intensiv"] == "Auto"
    cw = State("select.cw", "normal", {"options": MODES})
    assert mode_map(cw) == {m: m for m in MODES[:5]}  # CW300: Optionen sind die festen Modi


async def test_fremde_lueftung_label_und_einstellungen(hass: HomeAssistant) -> None:
    ids = _fremde(hass)
    await _setup(hass)
    V = vent_entities(hass)
    assert V["modus"] == ids["kwl_betriebsart"] and V["stellwert"] == ids["kwl_luefterstufe"]
    assert V["filter_laufzeit"] == ids["kwl_filter_betriebsstunden"] and V["storung_abluftlufter"] == ids["kwl_fehler"]
    # Eingestellte Entität hat Vorrang; fehlende Entität wird übergangen
    await hass.data[DOMAIN]["store"].async_patch([{"path": ["lueftung", "ents"], "value": {"stellwert": "sensor.kwl_feuchte", "modus": "select.weg"}}])
    V = vent_entities(hass)
    assert V["stellwert"] == "sensor.kwl_feuchte" and V["modus"] == ids["kwl_betriebsart"]
    # CW300 bleibt vorn, das Label ergänzt nur fehlende Schlüssel
    cw = _anlage(hass, "Lueftung", "CW300")
    V = vent_entities(hass)
    assert V["modus"] == cw["modus"] and V["temperatur_aussenluft"] == ids["kwl_aussenluft"]


async def test_fremde_lueftung_hausmodus_und_stoerung(hass: HomeAssistant) -> None:
    ids = _fremde(hass)
    monitor = await _setup(hass)
    calls = async_mock_service(hass, "select", "select_option")
    await hass.data[DOMAIN]["store"].async_patch([{"path": ["lueftung", "house_mode"], "value": True}])
    await hass.async_block_till_done()
    monitor.house.set_mode("abwesend", "Tobias")
    await hass.async_block_till_done()
    assert calls[-1].data == {"entity_id": ids["kwl_betriebsart"], "option": "Away"}
    hass.states.async_set(ids["kwl_betriebsart"], "Away", {"options": ["Off", "Away", "Auto", "Boost"]})
    monitor.house.set_mode("zuhause", "Tobias")
    await hass.async_block_till_done()
    assert calls[-1].data == {"entity_id": ids["kwl_betriebsart"], "option": "Auto"}
    # Störungstext ohne CW300 allgemein
    from homeassistant.core import State
    from homeassistant.util import dt as dt_util
    old = dt_util.utcnow() - timedelta(minutes=5)
    st = State(ids["kwl_fehler"], "on", last_changed=old)
    out = vent_alerts({ids["kwl_fehler"]: st}.get, {"storung_abluftlufter": ids["kwl_fehler"]}, dt_util.utcnow().timestamp(), cw300=False)
    assert out[0][2] == "Lüftung · Störung"


async def test_fremde_lueftung_als_luefter(hass: HomeAssistant) -> None:
    ids = _fremde(hass, modus="fan")
    monitor = await _setup(hass)
    assert vent_entities(hass)["modus"] == ids["kwl"]
    preset = async_mock_service(hass, "fan", "set_preset_mode")
    await hass.data[DOMAIN]["store"].async_patch([{"path": ["lueftung", "house_mode"], "value": True}])
    await hass.async_block_till_done()
    monitor.house.set_mode("urlaub", "Tobias")
    await hass.async_block_till_done()
    assert preset[-1].data == {"entity_id": ids["kwl"], "preset_mode": "Away"}
    # ausgeschalteter Lüfter bleibt aus
    hass.states.async_set(ids["kwl"], "off", {"preset_modes": ["Home", "Away", "Boost"], "preset_mode": None})
    monitor.house.set_mode("zuhause", "Tobias")
    monitor.house.set_mode("abwesend", "Tobias")
    await hass.async_block_till_done()
    assert len(preset) == 1
