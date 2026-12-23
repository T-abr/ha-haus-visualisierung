"""Display-Firmware aus den GitHub-Releases von ha-haus-display (firmware.py): laden, prüfen, zwischenspeichern, ausliefern."""
import hashlib
import json
import threading
from datetime import timedelta

from aiohttp import ClientError
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed
from test_push import _setup

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.display import PROTOCOL
from custom_components.haus_visualisierung.firmware import CHECK, FIRST_CHECK_S, NSPANEL, RELEASES_URL, URL, FirmwareStore, read_all

DL = "https://github.com/T-abr/ha-haus-display/releases/download"


def _release(version: str, protokoll: int = PROTOCOL, bad: str = "", digest: bool = True,
             stem: str = "haus-display", tag: str = "v") -> tuple[dict, dict[str, bytes]]:
    """Release wie vom Workflow „Firmware bauen“ (bzw. „NSPanel bauen“): Dateien und firmware.json mit Prüfsummen."""
    files = {
        "manifest.json": json.dumps({"name": "Haus Display", "version": version, "builds": [{"chipFamily": "ESP32-S3",
                                     "parts": [{"path": f"{stem}.factory.bin", "offset": 0}]}]}).encode(),
        f"{stem}.factory.bin": b"\xe9" + version.encode() * 50,
        f"{stem}.ota.bin": b"\xe9ota" + version.encode() * 20,
    }
    meta = {"version": version, "protokoll": protokoll, "commit": "abc1234",
            "dateien": {n: {"groesse": len(b), "sha256": hashlib.sha256(b).hexdigest()} for n, b in files.items()}}
    if bad:
        files[bad] = files[bad] + b"kaputt"
    files["firmware.json"] = json.dumps(meta).encode()
    assets = [{"name": n, "browser_download_url": f"{DL}/{tag}{version}/{n}",
               **({"digest": f"sha256:{hashlib.sha256(b).hexdigest()}"} if digest and n != "firmware.json" and not bad else {})}
              for n, b in files.items()]
    return {"tag_name": f"{tag}{version}", "draft": False, "prerelease": False, "html_url": f"https://github.com/x/releases/v{version}",
            "body": "Neu: Seite Wetter", "assets": assets}, files


def _mock(aioclient_mock, *releases) -> None:
    aioclient_mock.clear_requests()
    aioclient_mock.get(RELEASES_URL, json=[r for r, _f in releases])
    for rel, files in releases:
        for n, body in files.items():
            aioclient_mock.get(f"{DL}/{rel['tag_name']}/{n}", content=body)


async def test_firmware_from_github(hass: HomeAssistant, aioclient_mock, hass_ws_client, hass_client, tmp_path) -> None:
    await _setup(hass)
    store: FirmwareStore = hass.data[DOMAIN]["firmware_store"]
    store.dir = tmp_path / "firmware"
    ws = await hass_ws_client(hass)

    # Neueste passende Version laden; eine neuere mit anderem Protokoll nur als Hinweis; Entwürfe zählen nicht
    r11, f11 = _release("0.11.0")
    r12, f12 = _release("0.12.0", protokoll=PROTOCOL + 1)
    entwurf, fe = _release("0.13.0")
    entwurf["draft"] = True
    _mock(aioclient_mock, (r11, f11), (r12, f12), (entwurf, fe))
    await ws.send_json({"id": 1, "type": f"{DOMAIN}/display_firmware_check"})
    res = (await ws.receive_json())["result"]
    assert res["version"] == "0.11.0" and res["error"] is None and "0.12.0" in res["note"]
    assert res["manifest"] == f"{URL}/0.11.0/manifest.json" and res["release"].endswith("/v0.11.0") and res["loaded"]
    assert hass.data[DOMAIN]["firmware"] == "0.11.0"
    assert hass.data[DOMAIN]["firmware_md5"] == hashlib.md5(f11["haus-display.ota.bin"]).hexdigest()

    # Ausliefern ohne Anmeldung, nur die aktuelle Version und nur bekannte Dateien
    client = await hass_client()
    r = await client.get(f"{URL}/0.11.0/haus-display.factory.bin")
    assert r.status == 200 and await r.read() == f11["haus-display.factory.bin"]
    assert (await client.get(f"{URL}/0.10.0/haus-display.factory.bin")).status == 404
    assert (await client.get(f"{URL}/0.11.0/secrets.yaml")).status == 404

    # Nichts Neueres: nur die Liste und firmware.json der unpassenden 0.12.0, keine Firmware-Dateien
    _mock(aioclient_mock, (r11, f11), (r12, f12))
    assert (await store.async_check())["version"] == "0.11.0"
    assert [str(c[1]).rsplit("/", 1)[-1] for c in aioclient_mock.mock_calls] == ["releases?per_page=50", "firmware.json"]

    # Neuere Version mit falscher Prüfsumme: Fehler, die bisherige bleibt
    r111, f111 = _release("0.11.1", bad="haus-display.ota.bin")
    _mock(aioclient_mock, (r111, f111), (r11, f11))
    res = await store.async_check()
    assert res["version"] == "0.11.0" and "Prüfsumme" in res["error"]

    # Digest von GitHub passt nicht zur Datei: ebenfalls verworfen
    r112, f112 = _release("0.11.2")
    next(a for a in r112["assets"] if a["name"] == "haus-display.ota.bin")["digest"] = "sha256:" + "0" * 64
    _mock(aioclient_mock, (r112, f112))
    assert "GitHub" in (await store.async_check())["error"]

    # Ohne Internet: Fehler, die bisherige bleibt
    aioclient_mock.clear_requests()
    aioclient_mock.get(RELEASES_URL, exc=ClientError())
    res = await store.async_check()
    assert res["version"] == "0.11.0" and "nicht erreichbar" in res["error"]

    # Nach einem Neustart aus dem Zwischenspeicher
    neu = FirmwareStore(hass)
    neu.dir = store.dir
    await neu.async_load()
    assert neu.version == "0.11.0" and neu.md5 == hashlib.md5(f11["haus-display.ota.bin"]).hexdigest()

    # Neuere gute Version ersetzt die alte vollständig
    r113, f113 = _release("0.11.3")
    _mock(aioclient_mock, (r113, f113), (r11, f11))
    assert (await store.async_check())["version"] == "0.11.3"
    assert (store.dir / "haus-display.ota.bin").read_bytes() == f113["haus-display.ota.bin"]
    assert not (tmp_path / "firmware.neu").exists() and not (tmp_path / "firmware.alt").exists()


async def test_firmware_cache_other_protocol(hass: HomeAssistant, tmp_path) -> None:
    """Zwischengespeicherte Firmware zu einem anderen Protokoll gilt nach einem Update der Integration nicht mehr."""
    await _setup(hass)
    _rel, files = _release("0.9.0", protokoll=PROTOCOL + 1)
    d = tmp_path / "firmware"
    d.mkdir()
    for n, body in files.items():
        (d / n).write_bytes(body)
    store = FirmwareStore(hass)
    store.dir = d
    await store.async_load()
    assert store.version is None and hass.data[DOMAIN]["firmware"] is None


async def test_firmware_none_published(hass: HomeAssistant, aioclient_mock, tmp_path) -> None:
    await _setup(hass)
    store: FirmwareStore = hass.data[DOMAIN]["firmware_store"]
    store.dir = tmp_path / "firmware"
    aioclient_mock.get(RELEASES_URL, status=404)
    res = await store.async_check()
    assert res["version"] is None and "noch privat" in res["error"]


async def test_firmware_read_all_chunks() -> None:
    """Große Dateien kommen in Blöcken: read(n) liefert nur den ersten, read_all() die ganze Datei (3.0.0: „Prüfsumme falsch“)."""
    body = bytes(range(256)) * 8000  # ~2 MB wie haus-display.factory.bin

    class _Content:
        async def read(self, _n: int = -1) -> bytes:
            return body[:65536]

        async def iter_chunked(self, n: int):
            for i in range(0, len(body), 65536):
                yield body[i:i + 65536]

    class _Resp:
        content = _Content()

    assert len(await _Resp.content.read(len(body) + 1)) < len(body)
    assert await read_all(_Resp()) == body


async def test_firmware_nspanel_getrennt(hass: HomeAssistant, aioclient_mock, hass_client, tmp_path) -> None:
    """NSPanel-Releases (nspanel-v…) und die des Haus Displays (v…) liegen im selben Repository, jede Firmware nimmt nur ihre."""
    await _setup(hass)
    disp: FirmwareStore = hass.data[DOMAIN]["firmware_store"]
    nsp: FirmwareStore = hass.data[DOMAIN]["firmware_store_nspanel"]
    disp.dir, nsp.dir = tmp_path / "firmware", tmp_path / "firmware-nspanel"
    rd, fd = _release("0.16.0")
    rn, fn = _release("0.2.0", stem="haus-nspanel", tag="nspanel-v")
    rn9, fn9 = _release("9.0.0", stem="haus-nspanel", tag="nspanel-v", protokoll=PROTOCOL + 1)
    _mock(aioclient_mock, (rn9, fn9), (rn, fn), (rd, fd))
    assert (await disp.async_check())["version"] == "0.16.0"
    res = await nsp.async_check()
    assert res["version"] == "0.2.0" and res["error"] is None and "9.0.0" in res["note"]
    assert res["manifest"] == f"{NSPANEL.url}/0.2.0/manifest.json" and res["bin"].endswith("/haus-nspanel.factory.bin")
    assert hass.data[DOMAIN]["firmware"] == "0.16.0" and hass.data[DOMAIN]["firmware_nspanel"] == "0.2.0"
    assert hass.data[DOMAIN]["firmware_nspanel_md5"] == hashlib.md5(fn["haus-nspanel.ota.bin"]).hexdigest()

    client = await hass_client()
    r = await client.get(f"{NSPANEL.url}/0.2.0/haus-nspanel.ota.bin")
    assert r.status == 200 and await r.read() == fn["haus-nspanel.ota.bin"]
    assert (await client.get(f"{NSPANEL.url}/0.2.0/haus-display.ota.bin")).status == 404
    assert (await client.get(f"{URL}/0.16.0/haus-nspanel.ota.bin")).status == 404

    # Nur Releases des Haus Displays: das NSPanel findet keine
    neu = FirmwareStore(hass, NSPANEL)
    neu.dir = tmp_path / "leer"
    _mock(aioclient_mock, (rd, fd))
    assert (await neu.async_check())["error"] == "Noch keine NSPanel-Firmware veröffentlicht"


async def test_auto_check_in_event_loop(hass: HomeAssistant, monkeypatch) -> None:
    """Die automatische Prüfung startet in der Ereignisschleife. Aus einem Worker-Thread gestartet, verliert HA
    gelegentlich das Aufwachen einer anderen Aufgabe („Cannot enter into task“), und diese hängt für immer."""
    threads = []

    async def _check(self) -> dict:
        threads.append(threading.current_thread())
        return {}

    monkeypatch.setattr(FirmwareStore, "async_check", _check)
    fw = FirmwareStore(hass)
    fw.async_start(lambda: True)
    for wait in (timedelta(seconds=FIRST_CHECK_S + 1), CHECK + timedelta(seconds=1)):
        async_fire_time_changed(hass, dt_util.utcnow() + wait)
        await hass.async_block_till_done()
    fw.async_stop()
    assert threads == [threading.main_thread()] * 2
