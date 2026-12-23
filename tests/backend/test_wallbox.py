"""Ladeplan der Wallbox über evcc: Plan in % oder kWh, Wochenplan, Meldungen (wallbox.py, pytest tests/backend)."""
from datetime import datetime, timedelta

import pytest
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed
from test_push import _setup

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
