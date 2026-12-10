"""Anbindung von UniFi Protect / Protect Visualisierung und beliebiger Kameras ohne Protect: Erkennung, Warnregel „Kameras“,
Hausmodus, Zeitleiste (pytest tests/backend)."""
from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service
from test_push import _setup, _tick

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.kameras import cam_entities, protect_entities
from custom_components.haus_visualisierung.store import sanitize
from custom_components.haus_visualisierung.zeitleiste import build_events, timeline_entities


def _kamera(hass, entry, name: str, mac: str, area_id: str | None = None) -> dict[str, str]:
    """Protect-Kamera wie die Kern-Integration: Kanäle hoch/mittel/Paket, Privatsphäre-Schalter, Erkennung Person."""
    dev = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={("unifiprotect", mac)}, name=name)
    if area_id:
        dr.async_get(hass).async_update_device(dev.id, area_id=area_id)
    reg, slug, ids = er.async_get(hass), name.lower(), {}
    for key, domain, uid, tk, obj, state, attrs in (
        ("medium", "camera", f"{mac}_1", None, f"{slug}_medium_resolution_channel", "idle", {}),
        ("cam", "camera", f"{mac}_0", None, f"{slug}_high_resolution_channel", "idle", {}),
        ("insecure", "camera", f"{mac}_0_insecure", None, f"{slug}_high_resolution_channel_insecure", "idle", {}),
        ("package", "camera", f"{mac}_3", None, f"{slug}_package_camera", "idle", {}),
        ("privacy", "switch", f"{mac}_privacy_mode", "privacy_mode", f"{slug}_privacy_mode", "on", {}),
        ("person", "binary_sensor", f"{mac}_smart_obj_person", "person_detected", f"{slug}_person_detected", "off", {}),
    ):
        e = reg.async_get_or_create(domain, "unifiprotect", uid, suggested_object_id=obj, config_entry=entry,
                                    device_id=dev.id, translation_key=tk)
        hass.states.async_set(e.entity_id, state, attrs)
        ids[key] = e.entity_id
    return ids


def _protect(hass, area_id: str | None = None):
    entry = MockConfigEntry(domain="unifiprotect", title="Konsole")
    entry.add_to_hass(hass)
    a = _kamera(hass, entry, "Flur", "AA01", area_id)
    b = _kamera(hass, entry, "Einfahrt", "AA02", area_id)
    nvr = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={("unifiprotect", "NVR")}, name="UNVR")
    disk = er.async_get(hass).async_get_or_create("binary_sensor", "unifiprotect", "NVR_disk_health_0", suggested_object_id="unvr_disk_1",
                                                  config_entry=entry, device_id=nvr.id)
    hass.states.async_set(disk.entity_id, "off", {"device_class": "problem"})
    return a, b, disk.entity_id


def test_einstellungen_bereinigt() -> None:
    out = sanitize({"kameras": {"house_mode": True, "privacy": ["camera.flur", "switch.x", 3]}, "alerts": {"builtin": {"kameras": False}}})
    assert out["kameras"] == {"enabled": True, "house_mode": True, "privacy": ["camera.flur"], "switches": {}}
    assert out["alerts"]["builtin"]["kameras"] is False
    assert sanitize({})["kameras"] == {"enabled": True, "house_mode": False, "privacy": [], "switches": {}}
    sw = sanitize({"kameras": {"switches": {"camera.flur": "switch.flur_privat", "camera.x": "light.y", "sensor.z": "switch.a", "camera.y": 3}}})
    assert sw["kameras"]["switches"] == {"camera.flur": "switch.flur_privat"}
    # alter Standard-Link zeigte ins Leere: Panel der Protect Visualisierung liegt unter /protect
    links = sanitize({"links": [{"title": "Kameras", "path": "/protect-visualisierung"}, {"title": "X", "path": "/x"}]})["links"]
    assert [link["path"] for link in links] == ["/protect", "/x"]
    assert any(link["path"] == "/protect" for link in sanitize({})["links"])


async def test_erkennung(hass: HomeAssistant) -> None:
    assert protect_entities(hass)["cameras"] == []
    a, b, disk = _protect(hass)
    p = protect_entities(hass)
    assert p["cameras"] == sorted([a["cam"], b["cam"]])  # hohe Auflösung, ohne Paketkamera und insecure
    assert p["privacy"] == {a["cam"]: a["privacy"], b["cam"]: b["privacy"]}
    assert p["detect"][a["person"]] == ("Person", a["cam"])
    assert p["disks"] == [disk]


async def test_offline_und_festplatte(hass: HomeAssistant, freezer) -> None:
    area = ar.async_get(hass).async_create("Technik").id
    a, b, disk = _protect(hass, area)
    monitor = await _setup(hass)
    await _tick(hass)
    assert disk not in monitor.sensors("safety")  # Festplatte meldet die Regel „Kameras“, nicht „Melder“

    hass.states.async_set(a["cam"], "unavailable", {"friendly_name": "Flur"})
    await _tick(hass)
    key = f"kameras:{a['cam']}"
    assert key not in monitor._active  # erst nach fünf Minuten
    freezer.tick(timedelta(minutes=5, seconds=1))
    await _tick(hass, 31)
    await _tick(hass)
    al = monitor._active[key]
    assert al.level == "warn" and al.to == "sicherheit" and "Flur" in al.title

    # alle weg: eine Meldung statt einer je Kamera
    hass.states.async_set(b["cam"], "unavailable")
    freezer.tick(timedelta(minutes=5, seconds=1))
    await _tick(hass, 31)
    await _tick(hass)
    cams = [k for k in monitor._active if k.startswith("kameras:")]
    assert cams == ["kameras:alle"] and "nicht erreichbar" in monitor._active["kameras:alle"].title

    hass.states.async_set(a["cam"], "idle")
    hass.states.async_set(b["cam"], "idle")
    hass.states.async_set(disk, "on", {"device_class": "problem"})
    await _tick(hass)
    assert [k for k in monitor._active if k.startswith("kameras:")] == [f"kameras:{disk}"]
    assert not [k for k in monitor._active if k.startswith("safety:")]

    await hass.data[DOMAIN]["store"].async_patch([{"path": ["alerts", "builtin", "kameras"], "value": False}])
    await _tick(hass)
    assert not [k for k in monitor._active if k.startswith("kameras:")]


async def test_hausmodus_privatsphaere(hass: HomeAssistant) -> None:
    a, b, _disk = _protect(hass)
    monitor = await _setup(hass)
    off = async_mock_service(hass, "switch", "turn_off")
    on = async_mock_service(hass, "switch", "turn_on")
    house = monitor.house

    # Standard: aus, nichts passiert
    house.set_mode("abwesend", "Tobias")
    await hass.async_block_till_done()
    house.set_mode("zuhause", "Tobias")
    await hass.async_block_till_done()
    assert off == [] and on == []

    await hass.data[DOMAIN]["store"].async_patch([{"path": ["kameras"], "value": {"enabled": True, "house_mode": True, "privacy": [a["cam"]]}}])
    await hass.async_block_till_done()
    house.set_mode("urlaub", "Tobias")
    await hass.async_block_till_done()
    assert off[-1].data == {"entity_id": [a["privacy"]]}  # nur die gewählte Kamera

    hass.states.async_set(a["privacy"], "off")
    house.set_mode("nacht", "Tobias")
    await hass.async_block_till_done()
    assert on[-1].data == {"entity_id": [a["privacy"]]}

    # schon im gewünschten Zustand: kein Aufruf
    hass.states.async_set(a["privacy"], "on")
    house.set_mode("zuhause", "Tobias")
    await hass.async_block_till_done()
    assert len(on) == 1


async def test_zeitleiste_erkennung(hass: HomeAssistant) -> None:
    a, _b, _disk = _protect(hass)
    info = timeline_entities(hass, {})
    assert info[a["person"]]["kind"] == "kamera" and info[a["person"]]["cam"] == a["cam"]
    t0 = dt_util.utcnow()
    from homeassistant.core import State

    def st(state, sec):
        return State(a["person"], state, last_changed=t0 + timedelta(seconds=sec), last_updated=t0 + timedelta(seconds=sec))

    hist = {a["person"]: [st("off", 0), st("on", 10), st("off", 20), st("on", 60), st("off", 70)]}
    ev = build_events(info, hist, [], [], t0.timestamp(), t0.timestamp() + 100)
    assert len(ev) == 1
    assert ev[0]["typ"] == "kamera" and ev[0]["text"] == "Person" and ev[0]["cam"] == a["cam"] and ev[0]["n"] == 2


def _allgemein(hass, name: str, area_id: str | None, privacy: str | None = "privacy") -> dict[str, str]:
    """Kamera einer anderen Integration (z. B. Reolink, Frigate): Kamera, optional Schalter, Bewegungsmelder am Gerät."""
    entry = MockConfigEntry(domain="reolink", title=name)
    entry.add_to_hass(hass)
    dev = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={("reolink", name)}, name=name)
    if area_id:
        dr.async_get(hass).async_update_device(dev.id, area_id=area_id)
    reg, slug, ids = er.async_get(hass), name.lower(), {}
    rows = [("cam", "camera", f"{name}_main", f"{slug}", "idle", {}),
            ("sub", "camera", f"{name}_sub", f"{slug}_sub", "idle", {}),
            ("motion", "binary_sensor", f"{name}_motion", f"{slug}_bewegung", "off", {"device_class": "motion"}),
            ("licht", "switch", f"{name}_ir", f"{slug}_ir_licht", "on", {})]
    if privacy:
        rows.append(("privacy", "switch", f"{name}_{privacy}", f"{slug}_{privacy}_mode", "on", {}))
    for key, domain, uid, obj, state, attrs in rows:
        e = reg.async_get_or_create(domain, "reolink", uid, suggested_object_id=obj, config_entry=entry, device_id=dev.id)
        hass.states.async_set(e.entity_id, state, attrs)
        ids[key] = e.entity_id
    return ids


async def test_allgemein_erkennung(hass: HomeAssistant) -> None:
    area = ar.async_get(hass).async_create("Garten").id
    a = _allgemein(hass, "Garten", area)
    b = _allgemein(hass, "Hof", area, privacy=None)
    _ohne_raum = _allgemein(hass, "Lose", None)
    c = cam_entities(hass, {})
    assert c["protect"] is False and c["cameras"] == sorted([a["cam"], b["cam"]])  # nur Kameras in Räumen, je Gerät eine
    assert c["privacy"] == {a["cam"]: a["privacy"]}  # automatisch über den Namen, IR-Licht nicht
    assert c["detect"] == {a["motion"]: ("Bewegung", a["cam"]), b["motion"]: ("Bewegung", b["cam"])}
    assert c["disks"] == []
    # Schalter frei gewählt; ausgeblendete Kamera und Raum fallen weg
    c = cam_entities(hass, {"kameras": {"switches": {b["cam"]: b["licht"]}}, "hidden_entities": [a["cam"], a["sub"]]})
    assert c["cameras"] == [b["cam"]] and c["privacy"] == {b["cam"]: b["licht"]}
    assert cam_entities(hass, {"hidden_areas": [area]})["cameras"] == []
    # mit Protect gilt nur Protect (wie bisher)
    p, _q, _disk = _protect(hass, area)
    c = cam_entities(hass, {})
    assert c["protect"] is True and a["cam"] not in c["cameras"] and p["cam"] in c["cameras"]


async def test_allgemein_offline_hausmodus_zeitleiste(hass: HomeAssistant, freezer) -> None:
    area = ar.async_get(hass).async_create("Garten").id
    a = _allgemein(hass, "Garten", area)
    b = _allgemein(hass, "Hof", area, privacy=None)
    monitor = await _setup(hass)
    await _tick(hass)

    hass.states.async_set(a["cam"], "unavailable")
    hass.states.async_set(b["cam"], "unavailable")
    freezer.tick(timedelta(minutes=5, seconds=1))
    await _tick(hass, 31)
    await _tick(hass)
    cams = [k for k in monitor._active if k.startswith("kameras:")]
    assert cams == ["kameras:alle"] and monitor._active["kameras:alle"].title == "Kameras nicht erreichbar"
    hass.states.async_set(b["cam"], "idle")
    await _tick(hass)
    assert [k for k in monitor._active if k.startswith("kameras:")] == [f"kameras:{a['cam']}"]

    off = async_mock_service(hass, "switch", "turn_off")
    await hass.data[DOMAIN]["store"].async_patch([{"path": ["kameras"], "value": {
        "enabled": True, "house_mode": True, "privacy": [a["cam"], b["cam"]], "switches": {b["cam"]: b["licht"]}}}])
    await hass.async_block_till_done()
    monitor.house.set_mode("abwesend", "Tobias")
    await hass.async_block_till_done()
    assert sorted(off[-1].data["entity_id"]) == sorted([a["privacy"], b["licht"]])

    info = timeline_entities(hass, {})
    assert info[a["motion"]]["kind"] == "kamera" and info[a["motion"]]["what"] == "Bewegung" and info[a["motion"]]["cam"] == a["cam"]
