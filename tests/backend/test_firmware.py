"""Display-Firmware aus den GitHub-Releases von ha-haus-display (firmware.py): laden, prüfen, zwischenspeichern, ausliefern."""
import hashlib
import json

from aiohttp import ClientError
from homeassistant.core import HomeAssistant
from test_push import _setup

from custom_components.haus_visualisierung.const import DOMAIN
from custom_components.haus_visualisierung.display import PROTOCOL
from custom_components.haus_visualisierung.firmware import RELEASES_URL, URL, FirmwareStore, read_all

DL = "https://github.com/T-abr/ha-haus-display/releases/download"


def _release(version: str, protokoll: int = PROTOCOL, bad: str = "", digest: bool = True) -> tuple[dict, dict[str, bytes]]:
    """Release wie vom Workflow „Firmware bauen“: Dateien und firmware.json mit Prüfsummen."""
    files = {
        "manifest.json": json.dumps({"name": "Haus Display", "version": version, "builds": [{"chipFamily": "ESP32-S3",
                                     "parts": [{"path": "haus-display.factory.bin", "offset": 0}]}]}).encode(),
        "haus-display.factory.bin": b"\xe9" + version.encode() * 50,
        "haus-display.ota.bin": b"\xe9ota" + version.encode() * 20,
    }
    meta = {"version": version, "protokoll": protokoll, "commit": "abc1234",
            "dateien": {n: {"groesse": len(b), "sha256": hashlib.sha256(b).hexdigest()} for n, b in files.items()}}
    if bad:
        files[bad] = files[bad] + b"kaputt"
    files["firmware.json"] = json.dumps(meta).encode()
    assets = [{"name": n, "browser_download_url": f"{DL}/v{version}/{n}",
               **({"digest": f"sha256:{hashlib.sha256(b).hexdigest()}"} if digest and n != "firmware.json" and not bad else {})}
              for n, b in files.items()]
    return {"tag_name": f"v{version}", "draft": False, "prerelease": False, "html_url": f"https://github.com/x/releases/v{version}",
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
    assert [str(c[1]).rsplit("/", 1)[-1] for c in aioclient_mock.mock_calls] == ["releases?per_page=20", "firmware.json"]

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
