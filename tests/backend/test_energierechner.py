"""Rechen-Sensoren für Energie ohne Solar-Visualisierung (energierechner.py): Netz und Speicher aus getrennten Sensoren,
berechneter Hausverbrauch; bestehende Einstellungen bleiben unverändert (pytest tests/backend)."""

from homeassistant.core import HomeAssistant
from test_push import _setup

from custom_components.haus_visualisierung import energierechner as calc
from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.grundriss import sanitize_grundriss
from custom_components.haus_visualisierung.store import sanitize

W = {"unit_of_measurement": "W", "device_class": "power"}
KW = {"unit_of_measurement": "kW", "device_class": "power"}


def _sensoren(hass: HomeAssistant) -> None:
    hass.states.async_set("sensor.pv", "3000", W)
    hass.states.async_set("sensor.bezug", "0.2", KW)
    hass.states.async_set("sensor.einspeisung", "1200", W)
    hass.states.async_set("sensor.laden", "800", W)
    hass.states.async_set("sensor.entladen", "0", W)


async def _save(hass: HomeAssistant, energy: dict, header: dict | None = None) -> None:
    store = hass.data[DOMAIN]["store"]
    await store.async_save({**store.data, "energy": {**store.data["energy"], **energy}, "header": {**store.data["header"], **(header or {})}})
    await hass.async_block_till_done()


def test_einstellungen_bereinigt() -> None:
    en = sanitize({"energy": {"grid_import": "sensor.bezug", "grid_export": "switch.x", "battery_charge": "sensor.haus_speicherleistung",
                              "battery_discharge": " sensor.entladen ", "house_calc": "ja"}})["energy"]
    assert (en["grid_import"], en["grid_export"], en["battery_charge"], en["battery_discharge"], en["house_calc"]) == \
        ("sensor.bezug", "", "", "sensor.entladen", False)
    assert sanitize({"energy": {"house_calc": True}})["energy"]["house_calc"] is True
    assert sanitize({})["energy"]["grid_import"] == ""


async def test_ohne_einstellung_keine_sensoren(hass: HomeAssistant) -> None:
    """Bestehende Einrichtungen: keine neuen Entitäten, Auswahl wie bisher."""
    _sensoren(hass)
    await _setup(hass)
    assert not any(hass.states.get(e) for e in (calc.GRID_ID, calc.BAT_ID, calc.HOUSE_ID))
    store = hass.data[DOMAIN]["store"]
    await _save(hass, {"battery_power": "sensor.laden", "grid_invert": True}, {"grid": "sensor.bezug", "pv": "sensor.pv"})
    r = calc.resolve(hass, store.data)
    assert (r["pv"], r["grid"], r["bat"], r["house"], r["grid_inv"], r["bat_inv"]) == ("sensor.pv", "sensor.bezug", "sensor.laden", "", True, False)


async def test_getrennte_sensoren_und_hausverbrauch(hass: HomeAssistant) -> None:
    _sensoren(hass)
    await _setup(hass)
    store = hass.data[DOMAIN]["store"]
    await _save(hass, {"grid_import": "sensor.bezug", "grid_export": "sensor.einspeisung", "battery_charge": "sensor.laden",
                       "battery_discharge": "sensor.entladen", "house_calc": True, "grid_invert": True, "battery_invert": True},
                {"pv": "sensor.pv"})
    # Netz: 200 W Bezug (kW umgerechnet) − 1200 W Einspeisung; Speicher: 800 W Laden
    assert float(hass.states.get(calc.GRID_ID).state) == -1000
    assert hass.states.get(calc.GRID_ID).attributes["unit_of_measurement"] == "W"
    assert float(hass.states.get(calc.BAT_ID).state) == 800
    # Hausverbrauch = 3000 + (−1000) − 800; die Umkehr gilt nicht für die eigenen Sensoren
    assert float(hass.states.get(calc.HOUSE_ID).state) == 1200
    assert hass.states.get(calc.HOUSE_ID).attributes["quellen"] == {"pv": "sensor.pv", "netz": calc.GRID_ID, "speicher": calc.BAT_ID}
    r = calc.resolve(hass, store.data)
    assert (r["grid"], r["bat"], r["house"], r["grid_inv"], r["bat_inv"]) == (calc.GRID_ID, calc.BAT_ID, calc.HOUSE_ID, False, False)
    # Wanddisplay und Energiewacht nehmen dieselben Sensoren
    cfg = hass.data[DOMAIN]["displays"].energy_cfg()
    assert (cfg["grid"], cfg["bat"], cfg["house"], cfg["grid_inv"], cfg["bat_inv"]) == (calc.GRID_ID, calc.BAT_ID, calc.HOUSE_ID, False, False)

    # Änderung eines Eingangs → neu gerechnet; fehlt ein Eingang → nicht verfügbar
    hass.states.async_set("sensor.einspeisung", "0", W)
    await hass.async_block_till_done()
    assert float(hass.states.get(calc.GRID_ID).state) == 200
    assert float(hass.states.get(calc.HOUSE_ID).state) == 2400
    hass.states.async_set("sensor.bezug", "unavailable", KW)
    await hass.async_block_till_done()
    assert hass.states.get(calc.GRID_ID).state == "unavailable"
    assert hass.states.get(calc.HOUSE_ID).state == "unavailable"

    # Eingestellter Netz-Sensor geht vor; abwählen entfernt die Rechen-Sensoren
    await _save(hass, {"grid_import": "", "house_calc": False}, {"grid": "sensor.bezug"})
    assert hass.states.get(calc.GRID_ID) is None and hass.states.get(calc.HOUSE_ID) is None
    assert hass.states.get(calc.BAT_ID) is not None
    r = calc.resolve(hass, store.data)
    assert (r["grid"], r["grid_inv"], r["bat"], r["bat_inv"]) == ("sensor.bezug", True, calc.BAT_ID, False)


async def test_hausverbrauch_aus_label_und_energie_dashboard(hass: HomeAssistant) -> None:
    from homeassistant.helpers import entity_registry as er
    from homeassistant.helpers import label_registry as lr

    _sensoren(hass)
    hass.states.async_set("sensor.netz", "500", W)
    await _setup(hass)
    reg = er.async_get(hass)
    lab = lr.async_get(hass).async_create("Haus PV")
    ent = reg.async_get_or_create("sensor", "test", "pv1", suggested_object_id="wr_pv")
    reg.async_update_entity(ent.entity_id, labels={lab.label_id})
    hass.states.async_set(ent.entity_id, "2000", W)
    dash = {"energy_sources": [{"type": "grid", "stat_rate": "sensor.netz", "flow_from": [], "flow_to": []}]}
    store = hass.data[DOMAIN]["store"]
    layout = {**store.data, "energy": {**store.data["energy"], "house_calc": True}}
    val, src = calc.compute(hass, layout, "house", dash)
    assert (val, src) == (2500, {"pv": ent.entity_id, "netz": "sensor.netz", "speicher": ""})
    # ohne Netz kein Hausverbrauch
    assert calc.compute(hass, layout, "house", {})[0] is None
    # Speicher aus dem Energie-Dashboard (positiv = Entladen): automatisch umgekehrt, solange nichts eingestellt ist
    hass.states.async_set("sensor.speicher", "300", W)
    dash["energy_sources"].append({"type": "battery", "stat_rate": "sensor.speicher"})
    r = calc.resolve(hass, layout, dash)
    assert (r["bat"], r["bat_inv"]) == ("sensor.speicher", True)
    assert calc.compute(hass, layout, "house", dash)[0] == 2800  # 2000 + 500 − (−300)
    for setting in (False, True):
        lay = {**layout, "energy": {**layout["energy"], "battery_invert": setting}}
        assert calc.resolve(hass, lay, dash)["bat_inv"] is setting


def test_grundriss_eigene_strings() -> None:
    g = sanitize_grundriss({"pv_strings": [{"e": "sensor.pv1", "kwp": 5.55}, {"e": "Sensor kaputt", "kwp": 300}], "pv_seite": ["o", "w", "s"]})
    assert g["pv_strings"] == [{"e": "sensor.pv1", "kwp": 5.5}, {"e": "", "kwp": 100}, {"e": "", "kwp": 0}, {"e": "", "kwp": 0}]
    assert g["pv_seite"] == ["o", "w", "s", "auto"]
    # vom Formular als Objekt, wenn die Liste fehlte
    assert sanitize_grundriss({"pv_strings": {"2": {"e": "sensor.pv3", "kwp": 3}}})["pv_strings"][2] == {"e": "sensor.pv3", "kwp": 3.0}


def test_mehrere_anlagen_bereinigt() -> None:
    en = sanitize({"energy": {"pvs": [{"name": " Dach ", "e": "sensor.x"}, {"name": "Carport", "e": "sensor.pv2"}, {"e": "licht.x"}, {"e": "sensor.zu_viel"}],
                              "bats": {"0": {"name": "Keller", "kwh": 10.04, "invert": True}, "1": {"power": "sensor.a2", "soc": "sensor.a2_soc", "kwh": "5", "invert": True}}}})["energy"]
    # Eintrag 0 nutzt die Sensoren aus „Energie“ (hier nur Name und Kapazität), höchstens 3 Einträge
    assert en["pvs"] == [{"name": "Dach", "e": ""}, {"name": "Carport", "e": "sensor.pv2"}, {"name": "", "e": ""}]
    assert en["bats"][0] == {"name": "Keller", "power": "", "soc": "", "kwh": 10.0, "invert": None}
    assert en["bats"][1] == {"name": "", "power": "sensor.a2", "soc": "sensor.a2_soc", "kwh": 0, "invert": True}
    assert sanitize({})["energy"]["bats"][2] == {"name": "", "power": "", "soc": "", "kwh": 0, "invert": None}


async def test_mehrere_anlagen_summen(hass: HomeAssistant) -> None:
    """Weitere PV-Anlagen und Akkus zählen im Hausverbrauch und am Wanddisplay mit; automatisch nur aus derselben Quelle."""
    hass.states.async_set("sensor.netz", "500", W)
    for e, v in (("sensor.pv1", "2000"), ("sensor.pv2", "1"), ("sensor.akku1", "300"), ("sensor.akku2", "-100")):
        hass.states.async_set(e, v, KW if e == "sensor.pv2" else W)
    hass.states.async_set("sensor.akku1_soc", "80", {"unit_of_measurement": "%", "device_class": "battery"})
    hass.states.async_set("sensor.akku2_soc", "20", {"unit_of_measurement": "%", "device_class": "battery"})
    await _setup(hass)
    store = hass.data[DOMAIN]["store"]
    await _save(hass, {"house_calc": True, "battery_power": "sensor.akku1", "battery_invert": False,
                       "pvs": [{"name": "", "e": ""}, {"name": "", "e": "sensor.pv2"}, {"name": "", "e": ""}],
                       "bats": [{"kwh": 15}, {"power": "sensor.akku2", "soc": "sensor.akku2_soc", "kwh": 5, "invert": True}, {}]},
                {"pv": "sensor.pv1", "grid": "sensor.netz", "battery": "sensor.akku1_soc"})
    r = calc.resolve(hass, store.data)
    assert (r["pv_more"], r["bat_more"]) == (["sensor.pv2"], [("sensor.akku2", True)])
    # 2000 + 1000 PV + 500 Netz − (300 Laden + 100 Laden, Akku 2 umgekehrt)
    val, src = calc.compute(hass, store.data, "house", None)
    assert val == 3100 and src["pv"] == "sensor.pv1, sensor.pv2" and src["speicher"] == "sensor.akku1, sensor.akku2"
    assert float(hass.states.get(calc.HOUSE_ID).state) == 3100
    F = hass.data[DOMAIN]["displays"].energy_now()
    assert (F["pv"], F["bat"], F["soc"]) == (3000, 400, 65)  # Ladestand (80·15 + 20·5) / 20
    # automatisch: weitere Quellen aus dem Energie-Dashboard nur, wenn die erste Anlage von dort kommt
    dash = {"energy_sources": [{"type": "solar", "stat_rate": "sensor.pv1"}, {"type": "solar", "stat_rate": "sensor.pv3"},
                               {"type": "battery", "stat_rate": "sensor.akku1"}, {"type": "battery", "stat_rate": "sensor.akku3"}]}
    hass.states.async_set("sensor.pv3", "700", W)
    hass.states.async_set("sensor.akku3", "50", W)
    lay = {**store.data, "energy": {**store.data["energy"], "pvs": [{}, {}, {}], "bats": [{}, {}, {}]}}
    m = calc.more(hass, lay, {"pv": "sensor.pv1", "bat": "sensor.akku1"}, dash)
    assert m == {"pv_more": ["sensor.pv3"], "bat_more": [("sensor.akku3", False)]}  # Umkehren wie eingestellt (aus)
    assert calc.more(hass, lay, {"pv": "sensor.anders", "bat": ""}, dash) == {"pv_more": [], "bat_more": []}
