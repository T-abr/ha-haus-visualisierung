"""Wanddisplay: Regler der Seiten im Design „Dunkel“ (Raumseite mit Säulen, Solltemperatur, Seite „Laden“).

Teil von ``DisplayHub`` (``display_hub.py``). Ältere Firmware ignoriert die Bereiche ``raum``, ``thermostat`` und ``laden``.
"""

from __future__ import annotations

import logging
import time
from datetime import timedelta
from typing import Any

from homeassistant.util import dt as dt_util

from .alerts import UNAV, is_on, num
from .const import DEFAULT_LAYOUT
from .display import (
    C_ALERT,
    C_COOL,
    C_DIM,
    C_HEAT,
    C_OK,
    C_WARM,
    LV_MODES,
    de,
    display_icon,
    kw,
    power_w,
    st_entities,
    stell_info,
    tap_service,
)
from .display_detail import WEEKDAY_SHORT, price_slots, scale
from .lueftung import vent_entities, vent_mode
from .luft import air_cfg, co2_level

_LOGGER = logging.getLogger(__name__)

RAUM_SAEULEN = 4         # Licht- und Rollosäulen der Raumseite
THERMO_S = 180           # so lange bleibt der Drehregler ohne Berührung offen
LADEN_STUNDEN = 16       # Preissäulen der Seite „Laden“
LADEN_FENSTER = 4        # Stunden, die ohne Ladeplan als „günstig“ hervorgehoben werden
LADEN_MODI = 5           # Knöpfe für den Lademodus
# Namen der Lademodi von evcc, wie WB_MODES in modules/technik.js
WB_MODES = {"off": "Aus", "now": "Sofort", "minpv": "Min + PV", "pv": "PV", "smart": "Smart"}


class ReglerMixin:
    """Raumseite mit Säulen, Drehregler für die Solltemperatur und Seite „Laden“."""

    # ---------- Raumseite (Bereich „raum“) ----------
    def _raum(self, d: dict) -> Any:
        return next((r for r in self.monitor._rooms if r.area_id == d["area"]), None) if d.get("area") else None

    def raum_saeulen(self, d: dict) -> list[str]:
        """Lichter und Rollos des Raums (zusammen höchstens vier, Rollos höchstens die Hälfte, wenn es genug Lichter gibt)."""
        r = self._raum(d)
        if r is None:
            return []
        lights, covers = r.groups.get("light", []), r.groups.get("cover", [])
        nc = min(len(covers), RAUM_SAEULEN // 2)
        nl = min(len(lights), RAUM_SAEULEN - nc)
        nc = min(len(covers), RAUM_SAEULEN - nl)
        return lights[:nl] + covers[:nc]

    def raum(self, d: dict) -> dict | None:
        """Säulen, Klima und zwei Knöpfe der Raumseite; None ohne Raum oder ohne Licht/Rollo (dann Kacheln)."""
        r = self._raum(d)
        if r is None:
            return None
        get = self.hass.states.get
        out: dict[str, Any] = {"n": r.name[:20], "s": [], "k": []}
        for eid in self.raum_saeulen(d):
            st = get(eid)
            info = stell_info(st)
            on = is_on(st)
            pos = eid.startswith("cover.")
            w = info[0] if info else -1
            if st is None or st.state in UNAV:
                v = "–"
            elif pos:
                v = ("zu" if w <= 0 else "offen" if w >= 100 else f"{w} %") if info else "offen" if on else "zu"
            else:
                v = f"{w} %" if info and on else "an" if on else "aus"
            out["s"].append({"i": display_icon(None, eid, st), "n": self._short(eid)[0], "v": v, "w": w,
                             "wa": "pos" if pos else "hell", "an": on, "ziel": f"raum:{eid}"})
        if not out["s"]:
            return None
        t, h = num(get(r.temp_id)) if r.temp_id else None, num(get(r.hum_id)) if r.hum_id else None
        soll = self.soll(r.area_id)
        if t is not None or soll:
            out["klima"] = {"t": f"{de(t, 1)}°" if t is not None else "–",
                            "s": f"Soll {de(soll['v'], 1)}°" if soll else f"Feuchte {round(h)} %" if h is not None else "",
                            "ziel": f"thermo:{r.area_id}" if soll else "eigen:0:0"}
        for eid in self.room_scenes(r.area_id)[:2]:
            out["k"].append({"i": display_icon(None, eid, get(eid)), "n": self._short(eid)[0], "s": "Szene", "ziel": f"raum:{eid}"})
        if len(out["k"]) < 2 and r.groups.get("light"):
            out["k"].append({"i": "power", "n": "Alles aus", "s": "Licht im Raum", "ziel": "raum:aus"})
        return out

    async def raum_tap(self, d: dict, was: str) -> None:
        """``raum:<entity_id>`` schaltet eine Säule bzw. Szene, ``raum:aus`` alle Lichter des Raums aus."""
        r = self._raum(d)
        if r is None:
            return
        if was == "aus":
            ids = [e for e in r.groups.get("light", []) if is_on(self.hass.states.get(e))]
            svc: tuple[str, str] | None = ("light", "turn_off") if ids else None
        else:
            ids = [was] if was in self.raum_saeulen(d) or was in self.room_scenes(r.area_id)[:2] else []
            svc = tap_service(was, self.hass.states.get(was)) if ids else None
        if svc is None:
            return
        await self._rufe(d, *svc, {"entity_id": ids})

    async def _rufe(self, d: dict, domain: str, service: str, data: dict) -> None:
        try:
            await self.hass.services.async_call(domain, service, data, blocking=False)
        except Exception as err:  # noqa: BLE001 – ein Fehler beim Schalten soll die Anzeige nicht stören
            _LOGGER.warning("Display %s: %s.%s nicht ausgeführt: %s", d["name"], domain, service, err)

    # ---------- Solltemperatur (Bereich „thermostat“) ----------
    def soll(self, area_id: str) -> dict | None:
        """Thermostat des Raums mit einer Solltemperatur: {eid, v, min, max, step}."""
        r = next((r for r in self.monitor._rooms if r.area_id == area_id), None)
        for eid in r.groups.get("climate", []) if r else []:
            st = self.hass.states.get(eid)
            if not eid.startswith("climate.") or st is None or st.state in UNAV:
                continue
            A = st.attributes
            if not isinstance(v := A.get("temperature"), (int, float)):
                continue
            zahl = lambda k, d: float(A[k]) if isinstance(A.get(k), (int, float)) else d  # noqa: E731
            return {"eid": eid, "v": float(v), "min": zahl("min_temp", 7.0), "max": zahl("max_temp", 30.0),
                    "step": max(0.1, zahl("target_temp_step", 0.5)), "akt": str(A.get("hvac_action") or "")}
        return None

    def vorlauf(self) -> str:
        """Fühler im Heizungsvorlauf: aus der Solarthermie, sonst aus Einstellungen → Heizung."""
        S = st_entities(self.hass)
        status = self.hass.states.get(S["status"]) if S.get("status") else None
        src = (status.attributes.get("anlage_entities") or {}) if status else {}
        H = {**DEFAULT_LAYOUT["heating"], **(self.layout.get("heating") or {})}
        return str(src.get("heating_flow_temp") or H.get("flow") or "")

    def lueftung_kurz(self) -> dict | None:
        """Lüftung in einem Wort: Modus und Stellwert, wie auf der Kachel „Lüftung“."""
        V = vent_entities(self.hass)
        ms, cur, _mp = vent_mode(self.hass, V)
        if ms is None or ms.state in UNAV:
            return None
        p = num(self.hass.states.get(V["stellwert"])) if V.get("stellwert") else None
        return {"n": LV_MODES.get(cur, cur or ""), "p": f"{round(p)} %" if p is not None else "", "f": C_DIM if cur == "aus" else C_OK}

    def thermostat(self, d: dict) -> dict | None:
        """Drehregler, solange er am Display offen ist (nach einem Tipp mit Ziel ``thermo:<bereich>``)."""
        x = self._thermo.get(d["id"])
        if x is None or time.time() - x["at"] > THERMO_S:
            self._thermo.pop(d["id"], None)
            return None
        s = self.soll(x["area"])
        r = next((r for r in self.monitor._rooms if r.area_id == x["area"]), None)
        if s is None or r is None:
            return None
        get = self.hass.states.get
        rooms = self.climate()["rooms"][:8]
        idx = next((i for i, q in enumerate(rooms) if q["area"] == x["area"]), -1)
        t, h = num(get(r.temp_id)) if r.temp_id else None, num(get(r.hum_id)) if r.hum_id else None
        co2 = num(get(r.co2_id)) if r.co2_id else None
        flow = num(get(e)) if (e := self.vorlauf()) else None
        w = []
        if h is not None:
            w.append(["water-percent", C_COOL, f"{round(h)} %", "Feuchte"])
        if co2 is not None:
            w.append(["molecule-co2", (C_OK, C_WARM, C_ALERT)[co2_level(co2, air_cfg(self.layout)) or 0], de(co2, 0), "ppm CO₂"])
        if flow is not None:
            w.append(["fire", C_HEAT, f"{de(flow, 1)}°", "Vorlauf"])
        if lv := self.lueftung_kurz():
            w.append(["fan", lv["f"], lv["n"], "Lüftung"])
        return {"n": x["n"], "r": x["area"], "t": r.name, "ist": f"ist {de(t, 1)}°" if t is not None else "",
                "soll": round(s["v"] * 10), "min": round(s["min"] * 10), "max": round(s["max"] * 10), "step": max(1, round(s["step"] * 10)),
                "heizt": s["akt"] == "heating", "w": w, "verlauf": f"detail:raum:{idx}" if idx >= 0 else ""}

    def thermo_open(self, d: dict, area: str) -> None:
        """``thermo:<bereich>`` öffnet den Drehregler, ``thermo:zu`` schließt ihn."""
        if area == "zu":
            self._thermo.pop(d["id"], None)
        elif self.soll(area) is not None:
            self._thermo_n += 1
            self._thermo[d["id"]] = {"n": self._thermo_n, "area": area, "at": time.time()}
            self._details.pop(d["id"], None)
        self.update()

    async def soll_tap(self, d: dict, ziel: str) -> None:
        """``soll:<bereich>:<zehntel Grad>``: Solltemperatur setzen, in den Grenzen des Thermostats."""
        area, _, raw = ziel.rpartition(":")
        s = self.soll(area)
        if s is None or not raw.isdigit():
            return
        v = min(max(int(raw) / 10, s["min"]), s["max"])
        if x := self._thermo.get(d["id"]):
            x["at"] = time.time()
        await self._rufe(d, "climate", "set_temperature", {"entity_id": s["eid"], "temperature": round(v, 1)})

    # ---------- Laden (Bereich „laden“) ----------
    def wb_ents(self) -> dict[str, str]:
        """Entitäten der Wallbox: Einstellungen → Wallbox, sonst der Ladepunkt von evcc (wallbox.py)."""
        W = {**DEFAULT_LAYOUT["wallbox"], **(self.layout.get("wallbox") or {})}
        if W.get("enabled") is False:
            return {}
        wb = self.monitor.wallbox
        ids = {**wb.mehr, **wb.ids}
        for k in ("mode", "power", "soc", "limit", "energy", "connected", "charging"):
            if W.get(k) and self.hass.states.get(W[k]):
                ids[k] = W[k]
        return ids if "mode" in ids or "power" in ids else {}

    def wb_now(self) -> dict | None:
        """Stand der Wallbox: Leistung (W), Ladestand, angesteckt, lädt."""
        ids = self.wb_ents()
        if not ids:
            return None
        get = self.hass.states.get
        S = lambda k: get(ids[k]) if k in ids else None  # noqa: E731
        p = power_w(S("power"))
        charging = is_on(S("charging")) if "charging" in ids else bool(p and p > 50)
        connected = (is_on(S("connected")) or charging) if "connected" in ids else None
        soc = num(S("soc"))
        return {"ids": ids, "p": p, "soc": soc or None, "charging": charging, "connected": connected}  # evcc meldet 0 = unbekannt

    def wb_modi(self, st: Any) -> list[list[str]]:
        """Lademodi [Option, Name] wie auf der Karte „Wallbox“ (eigene Namen, „-“ blendet aus)."""
        names = (self.layout.get("wallbox") or {}).get("mode_names") or {}
        opts = [str(o) for o in (st.attributes.get("options") or [])] if st is not None and st.state not in UNAV else []
        out = [[o, names.get(o) or WB_MODES.get(o.lower()) or o] for o in opts]
        return [x for x in out if x[1] != "-"][:LADEN_MODI]

    def auto_knoten(self) -> dict | None:
        """Auto als Knoten im Energiefluss; None ohne Wallbox."""
        B = self.wb_now()
        if B is None:
            return None
        soc = f"{round(B['soc'])} %" if B["soc"] is not None else ""
        if B["charging"]:
            return {"v": kw(B["p"]) if B["p"] is not None else "lädt", "n": f"Auto {soc}".strip(), "an": 1}
        return {"v": soc or ("angesteckt" if B["connected"] else "–"), "n": "Auto", "an": 0}

    def price_hours(self, n: int) -> list[float | None]:
        """Strompreis in ct je Stunde ab der laufenden, leer ohne Vorschau."""
        P = self.layout.get("price") or {}
        if not P.get("use_sensor", True):
            return []
        add = float(P.get("surcharge_ct") or 0)
        t0 = dt_util.now().replace(minute=0, second=0, microsecond=0).timestamp()
        per: dict[int, list[float]] = {}
        for t, p in price_slots(self.hass.states.get(P.get("sensor") or "")):
            if 0 <= (i := int((t - t0) // 3600)) < n:
                per.setdefault(i, []).append(p + add)
        return [sum(per[i]) / len(per[i]) if i in per else None for i in range(max(per) + 1)] if per else []

    def laden(self) -> dict | None:
        """Seite „Laden“: Ladestand, Abfahrt, Preis je Stunde, Lademodus; ``leer`` ohne Wallbox."""
        B = self.wb_now()
        if B is None:
            return {"leer": "Keine Wallbox gefunden"}
        get, ids, now = self.hass.states.get, B["ids"], dt_util.now()
        S = lambda k: get(ids[k]) if k in ids else None  # noqa: E731
        snap = self.monitor.wallbox.snapshot()
        local = lambda ts: dt_util.as_local(dt_util.utc_from_timestamp(ts))  # noqa: E731
        uhr = lambda t: f"{t.hour}:{t.minute:02d}"  # noqa: E731
        plan = snap.get("plan") or snap.get("evcc")
        ziel = (plan or {}).get("soc") if B["soc"] is not None else None
        ziel = ziel or num(S("limit"))
        out: dict[str, Any] = {
            "st": "lädt" if B["charging"] else "angesteckt" if B["connected"] else "nicht angesteckt" if B["connected"] is False else "bereit",
            "f": C_OK if B["charging"] or B["connected"] else C_DIM, "auto": snap.get("vehicle") or "",
            "soc": round(B["soc"]) if B["soc"] is not None else -1, "ziel": f"Ziel {round(ziel)} %" if ziel else "",
            "p": kw(B["p"]) if B["charging"] and B["p"] is not None else "", "ab": "", "ab_s": "", "ab_f": C_DIM}
        if plan:
            at, end = local(plan["at"]), snap.get("end")
            out["ab"] = f"{WEEKDAY_SHORT[at.weekday()]} {uhr(at)}"
            if end and end > now.timestamp():
                late = end > plan["at"] + 300
                out.update(ab_s=f"erst {uhr(local(end))} fertig" if late else f"fertig gegen {uhr(local(end))}", ab_f=C_ALERT if late else C_OK)
            elif B["connected"] is False:
                out["ab_s"] = "bitte anstecken"
        # Preis der nächsten Stunden, hervorgehoben: geplante Ladezeit, sonst die günstigsten vier Stunden am Stück
        vals = self.price_hours(LADEN_STUNDEN)
        have = [v for v in vals if v is not None]
        ct = self.price_ct()
        out.update(pr=scale(vals, lo=min(have) * 0.5) if have else [], pr_an=[-1, -1], pr_t="Strompreis", pr_v=f"{de(ct, 1)} ct" if ct is not None else "–")
        t0 = now.replace(minute=0, second=0, microsecond=0)
        a, b = snap.get("start"), snap.get("end")
        if have and a and b and b > now.timestamp() and plan:
            a = max(a, now.timestamp())
            i, j = (int((x - t0.timestamp()) // 3600) for x in (a, b - 1))
            if i < len(vals):
                out.update(pr_an=[i, min(j, len(vals) - 1)], pr_t=f"Lädt {uhr(local(a))} bis {uhr(local(b))}")
        elif len(vals) >= LADEN_FENSTER * 2 and None not in vals:
            i = min(range(len(vals) - LADEN_FENSTER + 1), key=lambda k: sum(vals[k:k + LADEN_FENSTER]))
            out.update(pr_an=[i, i + LADEN_FENSTER - 1], pr_t="Jetzt günstig" if i == 0 else f"Günstig ab {(t0 + timedelta(hours=i)).hour} Uhr")
        ms = S("mode")
        out.update(modi=self.wb_modi(ms), modus=ms.state if ms is not None else "")
        en, sun = num(S("energy")), num(S("sun"))
        unit = str(S("energy").attributes.get("unit_of_measurement") or "kWh") if en is not None else ""
        out["g"] = f"Geladen {de(en / 1000 if unit == 'Wh' else en, 1)} kWh" if en is not None else ""
        out["g_s"] = f"{round(sun)} % Sonne" if sun is not None and en else ""
        return out

    async def laden_tap(self, d: dict, was: str) -> None:
        """``laden:modus:<option>``: Lademodus umstellen."""
        art, _, opt = was.partition(":")
        eid = self.wb_ents().get("mode", "")
        if art == "modus" and opt in [m[0] for m in self.wb_modi(self.hass.states.get(eid) if eid else None)]:
            await self._rufe(d, eid.split(".", 1)[0], "select_option", {"entity_id": eid, "option": opt})
