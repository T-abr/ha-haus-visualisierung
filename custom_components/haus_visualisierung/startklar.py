"""Auto startklar bei Frost: kurz vor der geplanten Abfahrt vorheizen oder erinnern (Einstellungen → Energie → Wallbox).

Die Abfahrt kommt vom Ladeplan (wallbox.py: einmalige Fahrt, Wochenplan, Kalender). Ist es ``lead`` Minuten vorher draußen kälter
als ``temp`` °C und jemand zuhause (Hausmodus „Zuhause“ oder „Nacht“), gilt einmal je Abfahrt:
- Auto am Kabel und eindeutig: Die hinterlegte Entität startet von selbst (Meldung „heizt vor“).
- sonst: Meldung mit einem Knopf je Auto, ohne Tipp heizt nichts.
- keine Entität hinterlegt: nur der Hinweis.

Welches Auto fährt, sagt der Name in evcc; er wird mit den Namen in ``cars`` verglichen. Ist nur ein Auto ohne Namen hinterlegt, gilt
es immer. Abgeschaltet wird hier nichts, das macht das Auto selbst.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

from homeassistant.core import State

if TYPE_CHECKING:
    from .wallbox import Ladeplan

_LOGGER = logging.getLogger(__name__)

ACT_HEAT = "HV_HEAT_"     # Knopf in der Push-Meldung, dahinter die Nummer des Autos
KEY_ASK, KEY_FAIL = "wallbox:frost", "wallbox:heizfehler"   # Meldungen mit Knöpfen
SAME_S = 45 * 60          # so weit darf sich dieselbe Abfahrt verschieben (Verkehr), ohne neu auszulösen
PRESS = ("button", "input_button")
SWITCH = ("switch", "input_boolean", "script", "scene")
DOMAINS = (*PRESS, *SWITCH, "climate")
UNAV = ("unavailable", "unknown")


def _norm(name: Any) -> str:
    return "".join(c for c in str(name or "").lower() if c.isalnum())


def heat_service(eid: str, st: State | None) -> tuple[str, str, dict]:
    """(Domäne, Dienst, Daten) zum Starten des Vorheizens."""
    domain = eid.split(".", 1)[0]
    if domain in PRESS:
        return domain, "press", {}
    if domain == "climate":
        modes = (st.attributes.get("hvac_modes") if st else None) or []
        mode = next((m for m in ("heat", "heat_cool", "auto") if m in modes), None)
        if mode:
            return domain, "set_hvac_mode", {"hvac_mode": mode}
    return domain, "turn_on", {}


class Startklar:
    """Eine Abfahrt nach der anderen: {at, temp, mode, name, error}; mode = frage | startet | heizt | fehler."""

    def __init__(self, wallbox: Ladeplan) -> None:
        self.wb = wallbox
        self.hass = wallbox.hass
        self.cur: dict | None = None   # zuletzt ausgelöste Abfahrt (bleibt gemerkt, damit sie nicht doppelt auslöst)
        self.active = False            # sie steht noch bevor

    def load(self, d: dict) -> None:
        self.cur = d.get("startklar")
        if self.cur and self.cur.get("mode") == "startet":
            self.cur["mode"] = "heizt"  # Neustart mitten im Starten: nicht noch einmal auslösen

    @property
    def cfg(self) -> dict:
        return self.wb.plan.get("heat", {})

    def cars(self) -> list[tuple[int, str, str]]:
        """Autos mit Entität, die jetzt infrage kommen: (Nummer, Name, Entität)."""
        cars = [(i, c["name"], c["entity"]) for i, c in enumerate(self.cfg.get("cars", [])) if c["entity"]]
        key, name = self.wb._vehicle()  # noqa: SLF001
        if not key:
            return cars
        v = _norm(name)
        named = [c for c in cars if (n := _norm(c[1])) and (n in v or v in n)]
        # evcc kennt das Auto: nur das passende; eines ohne Namen gilt, wenn keines passt
        return named or [c for c in cars if not _norm(c[1])]

    def _running(self, eid: str) -> bool:
        st = self.hass.states.get(eid)
        return eid.split(".", 1)[0] in ("climate", "switch", "input_boolean") and st is not None and st.state not in ("off", *UNAV)

    # ---------- Ablauf ----------
    def step(self, now: float) -> None:
        des = self.wb.desired(now) if self.cfg.get("on") and self.wb.ids else None
        self.active = bool(des and self.cur and abs(des["at"] - self.cur["at"]) <= SAME_S)
        if des is None:
            return
        if self.active:
            self.cur["at"] = des["at"]  # type: ignore[index]
            return
        if des["at"] - now > self.cfg.get("lead", 20) * 60 or self.wb.monitor.house.mode not in ("zuhause", "nacht"):
            return
        temp = self.wb.monitor._outdoor_now()[0]  # noqa: SLF001
        if temp is None or temp >= self.cfg.get("temp", 3):
            return
        self.cur, self.active = {"at": des["at"], "temp": round(temp), "mode": "frage", "name": "", "error": ""}, True
        cars = self.cars()
        if self.wb.connected and len(cars) == 1:
            self.heat(cars[0][0])
        else:
            self.wb._save()  # noqa: SLF001

    def heat(self, no: int | None) -> dict:
        """Vorheizen starten (automatisch, Knopf in der Meldung oder in der Karte). {ok, text?}"""
        car = next((c for c in self.cars() if no is None or c[0] == no), None)
        if car is None or not self.active or self.cur is None:
            return {"ok": False, "text": "Gerade ist nichts vorzuheizen"}
        if self.cur["mode"] in ("startet", "heizt"):
            return {"ok": True}
        self.cur.update(mode="startet", name=self._name(car), error="")
        self.hass.async_create_task(self._async_heat(self.cur, car[2]))
        self.wb._save()  # noqa: SLF001
        return {"ok": True}

    async def _async_heat(self, cur: dict, eid: str) -> None:
        st = self.hass.states.get(eid)
        try:
            if st is None or st.state == "unavailable":
                raise ValueError("nicht erreichbar")  # noqa: TRY301
            if not self._running(eid):
                domain, service, data = heat_service(eid, st)
                await self.hass.services.async_call(domain, service, {"entity_id": eid, **data}, blocking=True)
            cur["mode"] = "heizt"
        except Exception as err:  # noqa: BLE001 – jede Fahrzeug-Integration meldet Fehler anders
            _LOGGER.warning("Vorheizen über %s nicht gestartet: %s", eid, err)
            cur.update(mode="fehler", error=str(err)[:120])
        self.wb._save()  # noqa: SLF001
        self.wb._show()  # noqa: SLF001
        self.wb.monitor._schedule()  # noqa: SLF001

    # ---------- Ausgabe ----------
    def _name(self, car: tuple[int, str, str]) -> str:
        return car[1] or self.wb._vehicle()[1] or "Auto"  # noqa: SLF001

    def buttons(self) -> list[dict]:
        """Knöpfe [{no, text}], solange nichts heizt."""
        if not self.active or self.cur is None or self.cur["mode"] not in ("frage", "fehler"):
            return []
        cars = self.cars()
        return [{"no": c[0], "text": "Jetzt vorheizen" if len(cars) == 1 else f"{self._name(c)} vorheizen"} for c in cars]

    def alerts(self, now: float) -> Iterable[tuple[str, str, str, str, str]]:
        """(Schlüssel, Stufe, Titel, Text, Symbol)"""
        c = self.cur
        if not self.active or c is None or c["at"] <= now:
            return
        text = f"Abfahrt {self.wb._day(c['at'], now)}, draußen {str(c['temp']).replace('-', '−')} °C"  # noqa: SLF001
        if c["mode"] == "frage":
            title = "Frost: Auto jetzt vorheizen?" if self.cars() else "Frost: Zeit zum Enteisen einplanen"
            yield KEY_ASK, "warn", title, text, "mdi:snowflake-alert"
        elif c["mode"] == "fehler":
            yield KEY_FAIL, "warn", f"{c['name']}: Vorheizen nicht gestartet", f"{c['error']} · {text}", "mdi:snowflake-alert"
        elif c["mode"] == "heizt":
            yield "wallbox:heizt", "info", f"{c['name']} heizt vor", text, "mdi:car-defrost-front"

    def snapshot(self) -> dict | None:
        if not self.active or self.cur is None:
            return None
        return {"mode": self.cur["mode"], "temp": self.cur["temp"], "name": self.cur["name"], "error": self.cur["error"],
                "buttons": self.buttons()}
