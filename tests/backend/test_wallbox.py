"""Ladeplan der Wallbox über evcc: Plan in % oder kWh, Wochenplan, Meldungen (wallbox.py, pytest tests/backend)."""
from datetime import datetime, timedelta

import pytest
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed
from test_push import _setup

from custom_components.haus_visualisierung.ladebilanz import jahresbilanz
from custom_components.haus_visualisierung.store import sanitize

EVCC = "evcc_intg"
AUTO = {"vehicle": {"name": "Ioniq", "capacity": 77}}


class Evcc:
    """Ladepunkt wie von der evcc-Integration angelegt; Entitäts-IDs absichtlich umbenannt."""

    def __init__(self, hass, name="garage", vehicle=True):
        self.hass, self.calls, self.fail = hass, [], False
        entry = MockConfigEntry(domain=EVCC, entry_id=f"evcc_{name}")
        entry.add_to_hass(hass)
        self.entry = entry
        dev = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={(EVCC, name)})
        reg = er.async_get(hass)
        self.ids = {}
        rows = [("select", "mode", "mode"), ("sensor", "vehicleSoc", "vehicle_soc"), ("binary_sensor", "connected", "connected"),
                ("binary_sensor", "charging", "charging"), ("sensor", "effectivePlanTime", "effective_plan_time"),
                ("sensor", "planProjectedStart", "plan_projected_start"), ("sensor", "planProjectedEnd", "plan_projected_end"),
                ("sensor", "effectiveLimitSoc", "effective_limit_soc"), ("sensor", "sessionEnergy", "session_energy")]
        if vehicle:
            rows.append(("select", "vehicleName", "vehicle_name"))
        for dom, key, obj in rows:
            e = reg.async_get_or_create(dom, EVCC, f"evcc_intg.evcc_{name}_{obj}", suggested_object_id=f"umbenannt_{name}_{obj}",
                                        config_entry=entry, device_id=dev.id, translation_key=key.lower())
            self.ids[key] = e.entity_id
        self.set(mode="smart", vehicleSoc="50", connected="on", charging="off", effectivePlanTime="unknown",
                 planProjectedStart="unknown", planProjectedEnd="unknown", effectiveLimitSoc="100", sessionEnergy="0")
        if vehicle:
            self.auto("db:7")

    def set(self, **states):
        for k, v in states.items():
            self.hass.states.async_set(self.ids[k], v)

    def auto(self, key):
        self.hass.states.async_set(self.ids["vehicleName"], key, AUTO if key != "null" else {})

    def dienste(self):
        async def handle(call):
            self.calls.append((call.service, {k: v for k, v in call.data.items() if k != "config_entry_id"}))
            return {"error": "NO or EMPTY response"} if self.fail else {"success": "true", "response": {"ok": 1}}
        for s in ("set_vehicle_plan", "set_loadpoint_plan", "del_vehicle_plan", "del_loadpoint_plan"):
            self.hass.services.async_register(EVCC, s, handle, supports_response=SupportsResponse.OPTIONAL)


@pytest.fixture
async def evcc(hass: HomeAssistant, freezer):
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to(datetime(2026, 3, 4, 12, 0, tzinfo=dt_util.get_time_zone("Europe/Berlin")))  # Mittwoch
    e = Evcc(hass)
    e.dienste()
    return e


async def _weiter(hass, freezer, minutes, step=1):
    for _ in range(int(minutes / step)):
        freezer.tick(timedelta(minutes=step))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()


async def _plan(hass, monitor, **kw):
    monitor.layout["wallbox"]["plan"].update(kw)
    monitor.wallbox.step()
    await hass.async_block_till_done()


def _keys(monitor):
    return {a.key for a in monitor.evaluate() if a.key.startswith("wallbox:")}


def test_sanitize() -> None:
    p = sanitize({"wallbox": {"plan": {"week_on": True, "remind_at": "25:00", "week": [
        {"on": False, "time": "06:15", "soc": 500, "kwh": 0}, "x"]}}})["wallbox"]["plan"]
    assert p["week_on"] is True and p["remind_at"] == "20:00" and len(p["week"]) == 7
    assert p["week"][0] == {"on": False, "time": "06:15", "soc": 100, "kwh": 1}
    assert p["week"][1]["time"] == "07:00" and p["week"][6]["on"] is False


async def test_einmal_prozent(hass: HomeAssistant, evcc) -> None:
    monitor = await _setup(hass)
    wb = monitor.wallbox
    assert wb.ids["mode"] == evcc.ids["mode"] and not evcc.calls  # ohne Plan wird evcc nicht angefasst
    assert wb.command("set", "2026-03-04T11:00:00", 80, None)["ok"] is False  # vorbei
    assert wb.command("set", "2026-03-05T06:30:00", 90, None) == {"ok": True}
    await hass.async_block_till_done()
    assert evcc.calls == [("set_vehicle_plan", {"vehicle": "db:7", "startdate": "2026-03-05 06:30:00", "soc": 90})]
    snap = wb.snapshot()
    assert snap["kind"] == "soc" and snap["sent"] and snap["vehicle"] == "Ioniq" and snap["plan"]["src"] == "einmal"
    wb.step()
    await hass.async_block_till_done()
    assert len(evcc.calls) == 1
    # neu angesteckt: evcc könnte den erreichten Plan gelöscht haben
    evcc.set(connected="off")
    await hass.async_block_till_done()
    evcc.set(connected="on")
    await hass.async_block_till_done()
    assert len(evcc.calls) == 2
    wb.command("clear", None, None, None)
    await hass.async_block_till_done()
    assert evcc.calls[-1] == ("del_vehicle_plan", {"vehicle": "db:7"}) and wb.applied is None


async def test_unbekanntes_auto_in_kwh(hass: HomeAssistant, evcc, freezer) -> None:
    evcc.auto("null")
    evcc.set(vehicleSoc="0", connected="off")
    monitor = await _setup(hass)
    wb = monitor.wallbox
    wb.command("set", "2026-03-05T06:30:00", 80, 25)
    await hass.async_block_till_done()
    assert not evcc.calls and wb.snapshot()["kind"] == ""  # wartet aufs Anstecken
    evcc.set(connected="on")
    await _weiter(hass, freezer, 2)
    assert not evcc.calls  # evcc sucht das Auto noch
    await _weiter(hass, freezer, 3)
    assert evcc.calls == [("set_loadpoint_plan", {"loadpoint": 1, "startdate": "2026-03-05 06:30:00", "energy": 25})]
    # Auto wird doch noch erkannt: in % umstellen, kWh-Plan entfernen
    evcc.auto("db:7")
    evcc.set(vehicleSoc="40")
    await hass.async_block_till_done()
    assert [c[0] for c in evcc.calls[1:]] == ["del_loadpoint_plan", "set_vehicle_plan"] and evcc.calls[-1][1]["soc"] == 80


async def test_kwh_nach_abstecken_neu(hass: HomeAssistant, evcc, freezer) -> None:
    evcc.auto("null")
    evcc.set(vehicleSoc="unknown")
    monitor = await _setup(hass)
    monitor.wallbox.command("set", "2026-03-05T06:30:00", None, 25)
    await _weiter(hass, freezer, 5)
    assert len(evcc.calls) == 1
    evcc.set(connected="off")
    await hass.async_block_till_done()
    assert monitor.wallbox.applied is None and len(evcc.calls) == 1  # evcc vergisst den kWh-Plan selbst
    evcc.set(connected="on")
    await _weiter(hass, freezer, 5)
    assert len(evcc.calls) == 2


async def test_wochenplan(hass: HomeAssistant, evcc, freezer) -> None:
    monitor = await _setup(hass)
    wb = monitor.wallbox
    await _plan(hass, monitor, week_on=True)
    assert evcc.calls[-1][1]["startdate"] == "2026-03-05 07:00:00" and evcc.calls[-1][1]["soc"] == 80
    wb.command("clear", None, None, None)  # nächste Fahrt auslassen
    await hass.async_block_till_done()
    assert evcc.calls[-1] == ("set_vehicle_plan", {"vehicle": "db:7", "startdate": "2026-03-06 07:00:00", "soc": 80})
    wb.command("set", "2026-03-07T10:00:00", 100, None)  # einmalig geht vor
    await hass.async_block_till_done()
    assert evcc.calls[-1][1] == {"vehicle": "db:7", "startdate": "2026-03-07 10:00:00", "soc": 100}
    freezer.move_to(datetime(2026, 3, 7, 10, 1, tzinfo=dt_util.get_time_zone("Europe/Berlin")))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert evcc.calls[-1][1]["startdate"] == "2026-03-09 07:00:00"  # Wochenende aus → Montag
    n = len(evcc.calls)
    monitor.house.set_mode("urlaub")  # im Urlaub ausgesetzt
    wb.step()
    await hass.async_block_till_done()
    assert evcc.calls[n:] == [("del_vehicle_plan", {"vehicle": "db:7"})]


async def test_fehler_und_neuer_versuch(hass: HomeAssistant, evcc, freezer) -> None:
    monitor = await _setup(hass)
    evcc.fail = True
    monitor.wallbox.command("set", "2026-03-05T06:30:00", 90, None)
    await hass.async_block_till_done()
    snap = monitor.wallbox.snapshot()
    assert len(evcc.calls) == 1 and snap["error"] and not snap["sent"]
    evcc.fail = False
    await _weiter(hass, freezer, 6)
    assert len(evcc.calls) == 2 and monitor.wallbox.snapshot()["sent"] and not monitor.wallbox.snapshot()["error"]


async def test_nicht_erreichbar(hass: HomeAssistant, evcc, freezer) -> None:
    """evcc beim Start nicht da: nichts senden, nichts melden, Plan behalten."""
    evcc.set(mode="unavailable", connected="unavailable")
    monitor = await _setup(hass)
    monitor.wallbox.command("set", "2026-03-05T06:30:00", 90, None)
    await hass.async_block_till_done()
    assert not evcc.calls and not _keys(monitor)
    evcc.set(mode="smart", connected="on")
    await hass.async_block_till_done()
    assert len(evcc.calls) == 1


async def test_meldung_stecker(hass: HomeAssistant, evcc, freezer) -> None:
    evcc.set(connected="off")
    monitor = await _setup(hass)
    await _plan(hass, monitor, week_on=True)
    assert not _keys(monitor)
    freezer.move_to(datetime(2026, 3, 4, 20, 1, tzinfo=dt_util.get_time_zone("Europe/Berlin")))
    a = next(a for a in monitor.evaluate() if a.key == "wallbox:stecker")
    assert a.title == "Ioniq nicht angesteckt" and a.detail == "Abfahrt morgen um 07:00 Uhr"
    evcc.set(vehicleSoc="85")
    assert not _keys(monitor)  # Ziel schon erreicht
    evcc.set(vehicleSoc="50", connected="on")
    assert not _keys(monitor)


async def test_meldung_ziel(hass: HomeAssistant, evcc, freezer) -> None:
    monitor = await _setup(hass)
    evcc.set(effectivePlanTime="2026-03-04T14:00:00+01:00", planProjectedEnd="2026-03-04T15:20:00+01:00")
    await _weiter(hass, freezer, 2)
    assert not _keys(monitor)
    await _weiter(hass, freezer, 5)
    a = next(a for a in monitor.evaluate() if a.key == "wallbox:ziel")
    assert a.detail == "bis 14:00 Uhr geplant, voraussichtlich erst 15:20 Uhr"
    evcc.set(planProjectedEnd="2026-03-04T13:30:00+01:00")
    await _weiter(hass, freezer, 1)
    assert not _keys(monitor)
    evcc.set(mode="off")
    await _weiter(hass, freezer, 7)
    assert "Aus" in next(a for a in monitor.evaluate() if a.key == "wallbox:ziel").detail


async def test_meldung_fertig(hass: HomeAssistant, evcc, freezer) -> None:
    monitor = await _setup(hass)
    evcc.set(charging="on", effectiveLimitSoc="80")
    await _weiter(hass, freezer, 2)
    evcc.set(charging="off", vehicleSoc="65")
    await _weiter(hass, freezer, 5)
    assert not _keys(monitor)  # nur eine Pause
    evcc.set(charging="on")
    await _weiter(hass, freezer, 1)
    evcc.set(charging="off", vehicleSoc="80", sessionEnergy="23.4")
    await _weiter(hass, freezer, 3)
    a = next(a for a in monitor.evaluate() if a.key == "wallbox:fertig")
    assert a.title == "Ioniq: Laden fertig" and a.detail == "80 % · 23,4 kWh geladen" and a.level == "info"
    evcc.set(connected="off")
    await hass.async_block_till_done()
    assert not _keys(monitor)


async def test_mehrere_ladepunkte(hass: HomeAssistant, evcc) -> None:
    zwei = Evcc(hass, "carport")
    monitor = await _setup(hass)
    wb = monitor.wallbox
    assert wb.ids["mode"] == zwei.ids["mode"]  # ohne Auswahl der erste nach Entitäts-ID
    monitor.layout["wallbox"]["mode"] = evcc.ids["mode"]
    wb.rebuild()
    assert wb.ids["mode"] == evcc.ids["mode"] and wb.lp == 1

    class Koordinator:
        _loadpoint = {"1": {"id": "heizstab"}, "2": {"id": "garage"}}

    hass.data[EVCC] = {evcc.entry.entry_id: Koordinator()}
    wb.rebuild()
    assert wb.lp == 2


async def test_befehl(hass: HomeAssistant, evcc, hass_ws_client) -> None:
    monitor = await _setup(hass)
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": "haus_visualisierung/wallbox", "action": "set", "at": "2026-03-05T06:30:00", "soc": 70})
    assert (await ws.receive_json())["result"] == {"ok": True}
    assert monitor.book.snapshot()["wallbox"]["plan"]["soc"] == 70
    await ws.send_json({"id": 2, "type": "haus_visualisierung/wallbox", "action": "set", "soc": 700})
    assert (await ws.receive_json())["success"] is False


def _termin(start, ort, titel="Zahnarzt"):
    return {"start": start, "end": start, "summary": titel, **({"location": ort} if ort else {})}


@pytest.fixture
def kalender(hass: HomeAssistant):
    """Kalender und Waze zum Einstellen: {events, wege (Ort → (min, km)), fragen, kaputt}."""
    k = {"events": [], "wege": {}, "fragen": [], "kaputt": False}

    async def events(call):
        if k["kaputt"]:
            raise RuntimeError("offline")
        return {call.data["entity_id"]: {"events": k["events"]}}

    async def waze(call):
        k["fragen"].append((call.data["destination"], call.data["realtime"]))
        weg = k["wege"].get(call.data["destination"])
        return {"routes": [{"duration": weg[0], "distance": weg[1], "name": "B8"}] if weg else []}

    hass.services.async_register("calendar", "get_events", events, supports_response=SupportsResponse.ONLY)
    hass.services.async_register("waze_travel_time", "get_travel_times", waze, supports_response=SupportsResponse.ONLY)
    return k


async def _kalender_an(hass, monitor, **kw):
    monitor.layout["wallbox"]["plan"]["cal"].update({"on": True, "cals": ["calendar.familie"], **kw})
    monitor.wallbox.rebuild()
    await hass.async_block_till_done()


def test_sanitize_kalender() -> None:
    c = sanitize({"wallbox": {"plan": {"cal": {"on": True, "cals": ["calendar.a", "sensor.b", "calendar.a", 3], "buffer": 500, "soc": 90}}}})["wallbox"]["plan"]["cal"]
    assert c == {"on": True, "cals": ["calendar.a"], "buffer": 120, "min_km": 5, "soc": 90, "kwh": 20}
    assert sanitize({"wallbox": {"plan": {"cal": "x"}}})["wallbox"]["plan"]["cal"]["on"] is False


async def test_abfahrt_aus_kalender(hass: HomeAssistant, evcc, kalender) -> None:
    kalender["wege"] = {"Praxis, Hauptstr. 1": (23.4, 31.0), "Bäcker": (4, 1.2)}
    kalender["events"] = [
        _termin("2026-03-04", "Praxis, Hauptstr. 1", "ganztägig"), _termin("2026-03-04T18:00:00+01:00", "", "ohne Ort"),
        _termin("2026-03-04T19:00:00+01:00", "https://meet.example/x", "online"), _termin("2026-03-04T20:00:00+01:00", "Bäcker", "zu nah"),
        _termin("2026-03-05T09:00:00+01:00", "Praxis\nHauptstr. 1"), _termin("2026-03-05T12:00:00+01:00", "Nirgendwo", "Oper")]
    monitor = await _setup(hass)
    wb = monitor.wallbox
    assert not kalender["fragen"]  # aus: weder Kalender noch Waze
    await _kalender_an(hass, monitor)
    # 9:00 − 24 min − 10 min Puffer = 8:26, auf fünf Minuten abgerundet
    assert evcc.calls == [("set_vehicle_plan", {"vehicle": "db:7", "startdate": "2026-03-05 08:25:00", "soc": 80})]
    snap = wb.snapshot()
    assert snap["plan"]["src"] == "kalender" and snap["plan"]["title"] == "Zahnarzt" and (snap["plan"]["min"], snap["plan"]["km"]) == (24, 31)
    assert snap["unknown"] == "Oper"
    n = len(kalender["fragen"])
    wb.fahrten.refresh()
    await hass.async_block_till_done()
    assert len(kalender["fragen"]) == n and len(evcc.calls) == 1  # Fahrzeiten gemerkt, Plan unverändert
    # Die frühere Abfahrt gilt: Wochenplan 7 Uhr vor dem Termin
    await _plan(hass, monitor, week_on=True)
    assert wb.desired(dt_util.utcnow().timestamp())["src"] == "woche"
    await _plan(hass, monitor, week_on=False)
    monitor.house.set_mode("urlaub", "Tobias")
    assert wb.desired(dt_util.utcnow().timestamp()) is None
    monitor.house.set_mode("zuhause", "Tobias")
    # Auslassen gilt nur für diesen Termin und bleibt nach dem nächsten Lesen
    wb.command("clear", None, None, None)
    await hass.async_block_till_done()
    wb.fahrten.refresh()
    await hass.async_block_till_done()
    assert wb.snapshot()["plan"] is None and evcc.calls[-1][0] == "del_vehicle_plan"


async def test_kalender_ausfall_und_stau(hass: HomeAssistant, evcc, kalender, freezer) -> None:
    kalender["wege"] = {"Praxis": (20, 31.0)}
    kalender["events"] = [_termin("2026-03-04T17:00:00+01:00", "Praxis")]
    monitor = await _setup(hass)
    wb = monitor.wallbox
    await _kalender_an(hass, monitor, buffer=0)
    assert kalender["fragen"] == [("Praxis", False)] and evcc.calls[-1][1]["startdate"] == "2026-03-04 16:40:00"
    # Neustart: gespeicherte Fahrten gelten, auch wenn der Kalender noch nicht antwortet
    data = wb.fahrten.data()
    wb.fahrten.trips = []
    wb.fahrten.load(data)
    kalender["kaputt"] = True
    wb.fahrten.refresh()
    await hass.async_block_till_done()
    assert wb.snapshot()["plan"]["min"] == 20 and len(evcc.calls) == 1
    # kurz vorher mit Live-Verkehr
    kalender.update(kaputt=False, wege={"Praxis": (45, 31.0)})
    freezer.move_to(datetime(2026, 3, 4, 15, 0, tzinfo=dt_util.get_time_zone("Europe/Berlin")))
    wb.fahrten.refresh()
    await hass.async_block_till_done()
    assert kalender["fragen"][-1] == ("Praxis", True) and evcc.calls[-1][1]["startdate"] == "2026-03-04 16:15:00"


async def test_hausakku_schonen(hass: HomeAssistant, evcc) -> None:
    reg = er.async_get(hass)
    ids = {k: reg.async_get_or_create(d, EVCC, f"site_{k}", config_entry=evcc.entry, translation_key=k).entity_id
           for d, k in (("switch", "batterydischargecontrol"), ("select", "batterymode"))}
    monitor = await _setup(hass)
    wb = monitor.wallbox
    assert wb.snapshot()["akku"] is None  # evcc bietet den Schalter gerade nicht an
    hass.states.async_set(ids["batterydischargecontrol"], "on")
    hass.states.async_set(ids["batterymode"], "holddischarge")
    assert wb.snapshot()["akku"] == {"eid": ids["batterydischargecontrol"], "on": True, "hold": True, "ctl": None}

    class Koordinator:
        data = {"battery": {"devices": [{"soc": 50, "controllable": False}]}}

    hass.data[EVCC] = {evcc.entry.entry_id: Koordinator()}
    assert wb.snapshot()["akku"]["ctl"] is False
    Koordinator.data["battery"] = [{"controllable": True}]  # ältere Fassung: Liste
    assert wb.snapshot()["akku"]["ctl"] is True


async def test_monate(hass: HomeAssistant, evcc, hass_ws_client) -> None:
    def s(created, kwh, sun=None, price=None, lp="Garage"):
        return {"created": created, "chargedEnergy": kwh, "solarPercentage": sun, "price": price, "loadpoint": lp}

    monitor = await _setup(hass)
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": "haus_visualisierung/wallbox_monate"})
    assert (await ws.receive_json())["result"] == {"monate": [], "cur": "€"}  # Integration liefert nichts

    class Bruecke:
        async def evcc_card_read_sessions_raw(self):
            return [s("2026-02-28T23:30:00Z", 10, 100, 0.8),  # Ortszeit: 1. März
                    s("2026-03-03T10:00:00+01:00", 30, 20, 7.2), s("2026-03-03T10:00:00+01:00", 99, 0, 30, "Heizstab"),
                    s("2026-01-10T10:00:00+01:00", 5, lp="Früherer Name"), s("2025-03-10T10:00:00+01:00", 50), s("kaputt", 5), "x"]

    class Koordinator:
        _loadpoint = {"1": {"id": "heizstab", "name": "Heizstab"}, "2": {"id": "garage", "name": "Garage"}}
        bridge, currency = Bruecke(), "€"

    hass.data[EVCC] = {evcc.entry.entry_id: Koordinator()}
    monitor.wallbox.rebuild()
    await ws.send_json({"id": 2, "type": "haus_visualisierung/wallbox_monate"})
    assert (await ws.receive_json())["result"]["monate"] == [
        {"m": "2026-03", "n": 2, "kwh": 40.0, "sun": 40, "cost": 8.0, "ct": 20.0},
        {"m": "2026-01", "n": 1, "kwh": 5.0, "sun": None, "cost": None, "ct": None}]
    # Jahresrückblick: ein Kalenderjahr, auch wenn es länger als zwölf Monate her ist
    await ws.send_json({"id": 3, "type": "haus_visualisierung/wallbox_monate", "jahr": 2025})
    assert (await ws.receive_json())["result"] == {"cur": "€", "jahr": {
        "n": 1, "kwh": 50.0, "sun": None, "cost": None, "ct": None, "best": None, "autos": [{"name": "", "n": 1, "kwh": 50.0, "sun": None}]}}
    await ws.send_json({"id": 4, "type": "haus_visualisierung/wallbox_monate", "jahr": 2024})
    assert (await ws.receive_json())["result"] == {"cur": "€", "jahr": None}


async def test_jahresbilanz(hass: HomeAssistant):
    """Kalenderjahr in Ortszeit, Summen, sonnigster Monat und Aufteilung nach Auto."""
    await hass.config.async_set_time_zone("Europe/Berlin")

    def s(at, kwh, sun=None, price=None, auto=None, lp="Garage"):
        return {"created": at, "chargedEnergy": kwh, "solarPercentage": sun, "price": price, "vehicle": auto, "loadpoint": lp}

    alle = [s("2025-12-31T23:30:00Z", 10, 0, 3, "Kombi"),  # Ortszeit: 1. Januar 2026
            s("2026-06-10T10:00:00+02:00", 30, 90, 3, "Kombi"), s("2026-06-20T10:00:00+02:00", 10, 50, 2, "Stadtauto"),
            s("2026-07-01T10:00:00+02:00", 50, auto=None), s("2026-07-02T10:00:00+02:00", 99, lp="Heizstab"),
            s("2026-12-31T23:30:00Z", 70, 100, 1, "Kombi")]  # Ortszeit: 1. Januar 2027
    assert jahresbilanz(alle, 2026, {"Heizstab"}) == {
        "n": 4, "kwh": 100.0, "sun": 64, "cost": 8.0, "ct": 16.0, "best": {"m": 6, "sun": 80},
        "autos": [{"name": "", "n": 1, "kwh": 50.0, "sun": None}, {"name": "Kombi", "n": 2, "kwh": 40.0, "sun": 68},
                  {"name": "Stadtauto", "n": 1, "kwh": 10.0, "sun": 50}]}
    assert jahresbilanz(alle, 2024) is None
