"""Wanddisplay: Inhalte der Seiten (Raumbezug, Kopfzeile, Kacheln, Bildschirmschoner, Hinweis, Energie).

Teil von ``DisplayHub`` (``display_hub.py``).
"""

from __future__ import annotations

import logging
import time
from typing import Any

from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .alerts import UNAV, is_on, num
from .display_musik import STATE_TXT as MUSIK_TXT, meta as musik_meta
from .const import DEFAULT_LAYOUT, DOMAIN
from .display import (
    C_ACCENT,
    C_ALERT,
    C_COOL,
    C_DIM,
    C_GRID,
    C_HEAT,
    C_OK,
    C_TEXT,
    C_WARM,
    CUSTOM_PAGES,
    CUSTOM_TILES,
    DISPLAY_ICONS,
    LV_MODES,
    MODE_INFO,
    ST_STATUS,
    TILES,
    W_COND,
    bin_of,
    de,
    display_icon,
    kw,
    pct,
    rc,
    st_entities,
    stell_info,
    tap_service,
)
from .lueftung import VENT_INTENSIVE, VENT_NORMAL, mode_call, vent_entities, vent_mode
from .luft import air_cfg, co2_level

_LOGGER = logging.getLogger(__name__)


class InhalteMixin:
    """Wanddisplay: Inhalte der Seiten (Raumbezug, Kopfzeile, Kacheln, Bildschirmschoner, Hinweis, Energie)."""

    # ---------- Raumbezug (Backlog 28): Seite eines Bereichs als erste eigene Seite ----------
    def mode_entity(self) -> str | None:
        """Auswahl-Entität des Hausmodus (select.py), auch nach dem Umbenennen; None, wenn der Hausmodus aus ist."""
        if (self.layout.get("house_mode") or {}).get("enabled") is False:
            return None
        e = next((e for e in er.async_get(self.hass).entities.values()
                  if e.platform == DOMAIN and e.domain == "select" and str(e.unique_id).endswith("_hausmodus")), None)
        return e.entity_id if e else None

    def _mode_target(self) -> str:
        """Tipp auf die Hausmodus-Kachel: Zuhause ↔ Nacht; aus Abwesend/Urlaub zurück nach Zuhause."""
        return "nacht" if self._mode() == "zuhause" else "zuhause"

    def room_scenes(self, aid: str) -> list[str]:
        """Eigene Szenen (scene.haus_*) des Bereichs, in der Reihenfolge der Einstellungen."""
        reg = er.async_get(self.hass)
        order = list((self.layout.get("scenes") or {}))
        out = []
        for e in reg.entities.values():
            if e.platform != DOMAIN or e.domain != "scene" or e.area_id != aid:
                continue
            st = self.hass.states.get(e.entity_id)
            sid = st.attributes.get("haus_szene") if st else None
            if sid in order:
                out.append((order.index(sid), e.entity_id))
        return [e for _i, e in sorted(out)]

    def room_page(self, d: dict) -> dict | None:
        """Raumklima, Hausmodus, Szenen, Licht und Rollos des Bereichs, ohne Kacheln von Hand (höchstens sechs Kacheln)."""
        aid = d.get("area")
        r = next((r for r in self.monitor._rooms if r.area_id == aid), None) if aid else None
        if r is None:
            return None
        tiles: list[dict] = []
        if r.temp_id:  # Temperatur mit Feuchte darunter in einer Kachel
            tiles.append({"entity": r.temp_id, "name": "Raumklima", "icon": "thermometer", "sub": r.hum_id or ""})
        elif r.hum_id:
            tiles.append({"entity": r.hum_id, "name": "Feuchte", "icon": "water-percent"})
        if me := self.mode_entity():
            tiles.append({"entity": me, "name": "Hausmodus", "icon": ""})
        tiles += [{"entity": e, "name": "", "icon": ""} for e in self.room_scenes(aid)[:2]]
        lights, covers = r.groups.get("light", []), r.groups.get("cover", [])
        free = CUSTOM_TILES - len(tiles)
        nc = min(len(covers), free // 2)       # Rollos höchstens die Hälfte, wenn es genug Lichter gibt
        nl = min(len(lights), free - nc)
        nc = min(len(covers), free - nl)
        tiles += [{"entity": e, "name": "", "icon": ""} for e in lights[:nl] + covers[:nc]]
        area = ar.async_get(self.hass).async_get_area(aid)
        ic = str((area.icon if area else "") or "").removeprefix("mdi:")
        return {"name": r.name[:20], "icon": ic if ic in DISPLAY_ICONS else "home-variant", "tiles": tiles,
                "co2": r.co2_id or ""}

    def room_air(self, pg: dict) -> dict | None:
        """CO₂-Ampel im Kopf der Raumseite (Firmware ab 0.12.0): Farbe wie in der Visualisierung (luft.py), sonst None."""
        v = num(self.hass.states.get(pg["co2"])) if pg.get("co2") else None
        lv = co2_level(v, air_cfg(self.layout))
        if lv is None:
            return None
        return {"i": "molecule-co2", "f": (C_OK, C_WARM, C_ALERT)[lv], "v": f"{de(v, 0)} ppm"}

    def pages(self, d: dict) -> list[dict]:
        """Eigene Seiten am Gerät: zuerst die Raumseite (wenn eingestellt), dann die eigenen, zusammen höchstens drei."""
        rp = self.room_page(d)
        return ([rp] if rp else []) + list(d.get("custom", []))[:CUSTOM_PAGES - (1 if rp else 0)]

    # ---------- Inhalte ----------
    def _mode(self) -> str:
        return self.monitor.house.mode

    def _alerts(self) -> list[dict]:
        order = {"alarm": 0, "warn": 1, "info": 2}
        al = [a for a in self.monitor.book.alarms.values() if a.get("status") != "stumm"]
        return sorted(al, key=lambda a: (order.get(a.get("level"), 3), -float(a.get("since") or 0)))

    def alarm(self) -> dict | None:
        """Alarm-Vollbild: wichtigste Meldung der Stufe „Alarm“, die weder quittiert noch stumm ist."""
        al = [a for a in self._alerts() if a.get("level") == "alarm" and a.get("status") == "neu"]
        if not al:
            return None
        a = al[0]
        since = dt_util.as_local(dt_util.utc_from_timestamp(float(a.get("since") or time.time()))).strftime("%H:%M")
        icon = str(a.get("icon") or "").removeprefix("mdi:") or "alarm-light"
        return {"k": a["key"], "t": str(a.get("title", "")), "s": " · ".join(p for p in (str(a.get("detail") or ""), f"seit {since}") if p),
                "i": icon if icon in DISPLAY_ICONS else "alarm-light", "mehr": len(al) - 1}

    def _done_appliances(self) -> list[str]:
        return [r["name"] for r in self.monitor.appliances.snapshot() if r.get("state") == "fertig"]

    def kopf(self) -> dict:
        get = self.hass.states.get
        out: dict[str, Any] = {}
        eid = self.weather_eid()
        if eid and (st := get(eid)) is not None:
            txt, ic = W_COND.get(st.state, (st.state, "weather-partly-cloudy"))
            # Temperatur jetzt vom Außenfühler (wie im Panel), sonst von der Wetter-Entität
            t = num(get(self.monitor._outdoor.get("temperature", "")))
            if t is None:
                t = st.attributes.get("temperature")
            days = self._weather["days"] if self._weather["eid"] == eid else []
            tomorrow = days[1] if len(days) > 1 else None
            out["wetter"] = {"i": ic, "t": f"{de(float(t), 0)}°" if isinstance(t, (int, float)) else "–", "txt": txt,
                             "morgen": f"morgen {de(float(tomorrow['temperature']), 0)}°" if tomorrow and isinstance(tomorrow.get("temperature"), (int, float)) else ""}
        m = self._mode()
        n, i, f = MODE_INFO.get(m, (m, "home", C_DIM))
        out["modus"] = {"k": m, "n": n, "i": i, "f": f}
        return out

    def tile(self, key: str) -> dict:
        get = self.hass.states.get
        base = {"k": key, "i": "help-circle-outline", "f": C_DIM, "n": TILES.get(key, key), "v": "–", "vf": "", "s": "", "b": -1, "bf": "", "u": "", "hot": False}
        if key == "pv_jetzt":
            F = self.energy_now()
            if F:
                net = F["grid"]
                netz = f"{'−' if net is not None and net < 0 else ''}{kw(abs(net))}" if net is not None else ""
                base.update(i="solar-power-variant", f=C_WARM, v=kw(F["pv"]), vf=C_WARM,
                            s=f"Haus {kw(F['home'])}" + (f" · Netz {netz}" if net is not None else ""),
                            sr=f"Haus {rc(kw(F['home']), C_COOL)}" + (f" · Netz {rc(netz, C_GRID)}" if net is not None else ""))
                if F["soc"] is not None:
                    base.update(b=round(F["soc"]), bf=C_OK, u=f"Akku {round(F['soc'])} %")
        elif key == "energie_heute":
            D = self.energy_day()
            base.update(n="Heute", i="chart-donut", f=C_OK, v=f"{de(D['pv'] / 1000, 1)} kWh", s="PV seit Mitternacht")
            if D["autark"] is not None:
                base.update(s=f"Autarkie {pct(D['autark'])}", sr=f"Autarkie {rc(pct(D['autark']), C_TEXT)}", b=round(D["autark"] * 100), bf=C_WARM)
            fc = (self.layout.get("forecast") or {}).get("solar_tomorrow")
            if fc and (v := num(get(fc))) is not None:
                base["u"] = f"morgen {de(v, 1)} kWh"
        elif key == "klima_mittel":
            K = self.climate()
            base.update(n="Haus Ø", i="thermometer", f=C_HEAT)
            if K["t"] is not None:
                base["v"] = f"{de(K['t'], 1)}°" + (f"  {round(K['h'])} %" if K["h"] is not None else "")
                base["vr"] = f"{de(K['t'], 1)}°" + ("  " + rc(f"{round(K['h'])} %", C_DIM) if K["h"] is not None else "")
            if K["vent"]:
                base.update(s=f"{K['vent'][0]} lüften", sr=rc(f"{K['vent'][0]} lüften", C_COOL), vf="")
            if K["out"] is not None:
                base["u"] = f"Außen {de(K['out'], 1)}°"
        elif key == "morgen":
            T = self.termine()
            base.update(n="Termine", i="calendar", f=C_COOL, v="Nichts geplant")
            if T and T["waste"]:
                color, ic = bin_of(T["waste"][0])
                base.update(n=T["waste_word"], i=ic, f=color, v=", ".join(T["waste"]), hot=T["hot"])
                if T["events"]:
                    base["s"] = T["events"][0]
            elif T and T["events"]:
                base.update(n="Nächster Termin", i="calendar-clock", v=T["events"][0], s=" · ".join(T["events"][1:2]))
        elif key == "wetter":
            K = self.kopf().get("wetter")
            if K:
                base.update(i=K["i"], f=C_WARM, v=K["t"], s=K["txt"], u=K["morgen"])
        elif key == "meldungen":
            al = self._alerts()
            lvl = al[0].get("level") if al else None
            base.update(i="bell-alert" if al else "shield-check", f=C_ALERT if lvl == "alarm" else C_WARM if al else C_OK,
                        v=str(len(al)) if al else "Alles ruhig", s=str(al[0].get("title", "")) if al else "")
        elif key == "geraete":
            done = self._done_appliances()
            run = sum(1 for r in self.monitor.appliances.snapshot() if r.get("state") == "laeuft")
            base.update(n="Geräte", i="washing-machine", f=C_OK if done else C_COOL,
                        v=f"{len(done)} fertig" if done else f"{run} läuft" if run else "Aus", s=", ".join(done[:2]))
        elif key == "strompreis":
            ct = self.price_ct()
            base.update(n="Strompreis", i="currency-eur", f=C_WARM, v=f"{de(ct, 1)} ct" if ct is not None else "–", s="pro kWh jetzt")
        elif key == "heizung":
            self._tile_heat(base)
        elif key == "lueftung":
            self._tile_vent(base)
        elif key == "wasser":
            self._tile_water(base)
        elif key == "kameras":
            self._tile_cams(base)
        elif key == "musik":
            self._tile_musik(base)
        elif key.startswith("entity:"):
            eid = key[7:]
            st = get(eid)
            name, room = self._short(eid)
            base.update(n=name, s=room, i=display_icon(None, eid, st))
            if st is not None:
                v = num(st)
                unit = st.attributes.get("unit_of_measurement")
                base["v"] = (de(v, 1).removesuffix(",0") + (f" {unit}" if unit else "")) if v is not None else \
                    {"on": "an", "off": "aus", "open": "offen", "closed": "zu", "unavailable": "nicht erreichbar"}.get(st.state, st.state)
                base["f"] = C_WARM if is_on(st) else C_DIM
                if st.domain == "media_player":  # Titel statt Zustand
                    title, sub = musik_meta(st)
                    base.update(v=title or MUSIK_TXT.get(st.state, st.state), u=sub, f=C_WARM if st.state == "playing" else C_DIM)
            if eid.startswith("alarm_control_panel."):
                self.anlage_tile(base, st)
            # Bedienung am Display: a = Tipp schaltet (sofort „…“ als Rückmeldung), w/wa = per langem Tippen stellbar
            if tap_service(eid, st):
                base["a"] = True
            if eid.startswith("light.") and is_on(st):
                base["an"] = True  # Firmware ab 0.16.0: Kachel in Warm
            if info := stell_info(st):
                base["w"], base["wa"] = info
        return base

    # ---------- Kacheln für Heizung, Lüftung, Wasser, Kameras (wie die Karten der Übersicht im Panel) ----------
    def heat_tanks(self) -> list[str]:
        """Speicherfühler oben und unten: aus der Solarthermie, sonst aus Einstellungen → Heizung."""
        get = self.hass.states.get
        S = st_entities(self.hass)
        status = get(S["status"]) if S.get("status") else None
        src = (status.attributes.get("anlage_entities") or {}) if status else {}
        tank = [e for e in (src.get("tank_top"), src.get("tank_middle"), src.get("tank_bottom")) if e and get(e)]
        if not tank:
            H = {**DEFAULT_LAYOUT["heating"], **(self.layout.get("heating") or {})}
            tank = [e for e in (H.get("tank") or []) if isinstance(e, str) and get(e)]
        return tank[:1] + tank[-1:] if len(tank) > 1 else tank

    def _tile_heat(self, base: dict) -> None:
        """Speicher oben/unten, Solar, Vorlauf; Quelle Solarthermie, sonst die Felder der Heizungskarte (Einstellungen)."""
        get = self.hass.states.get
        S = st_entities(self.hass)
        status = get(S["status"]) if S.get("status") else None
        H = {**DEFAULT_LAYOUT["heating"], **(self.layout.get("heating") or {})}
        src = (status.attributes.get("anlage_entities") or {}) if status else {}
        tank = self.heat_tanks()
        vals = [num(get(e)) for e in tank]
        base.update(n="Heizung", i="radiator", f=C_HEAT)
        if vals and vals[0] is not None:
            base["v"] = f"{de(vals[0], 0)}°" + (f" / {de(vals[1], 0)}°" if len(vals) > 1 and vals[1] is not None else "")
            base["vr"] = f"{de(vals[0], 0)}°" + ("  " + rc(f"/ {de(vals[1], 0)}°", C_DIM) if len(vals) > 1 and vals[1] is not None else "")
            base["s"] = "Speicher oben/unten" if len(vals) > 1 else "Speicher"
        if status is not None:
            p = num(get(S["solar_power"])) if S.get("solar_power") else None
            txt = ST_STATUS.get(status.state, status.state)
            on = status.state == "charging" or (p is not None and p > 0)
            base["s"] = f"Solar {de(p, 1)} kW · {txt}" if on and p is not None else f"Solar: {txt}"
            if on:
                base["sr"] = f"Solar {rc(f'{de(p, 1)} kW', C_WARM)} · {txt}" if p is not None else rc(f"Solar: {txt}", C_WARM)
        soll_e = S.get("flow_target") or H.get("curve") or ""
        ist_e = src.get("heating_flow_temp") or H.get("flow") or ""
        soll, ist = num(get(soll_e)) if soll_e else None, num(get(ist_e)) if ist_e else None
        if ist is not None or soll is not None:
            base["u"] = f"Vorlauf {de(ist if ist is not None else soll, 0)}°" + (f" · Soll {de(soll, 0)}°" if ist is not None and soll is not None else "")
        if S.get("problem") and is_on(get(S["problem"])):
            base.update(hot=True, s="Störung", sr=rc("Störung", C_ALERT))

    def _tile_vent(self, base: dict) -> None:
        """Modus mit Stellwert, Außenluft, Filter; Tipp wechselt Normal ↔ Intensiv."""
        get = self.hass.states.get
        V = vent_entities(self.hass)
        base.update(n="Lüftung", i="fan", f=C_COOL)
        ms, cur, _mp = vent_mode(self.hass, V)
        if ms is None:
            return
        pct_v = num(get(V["stellwert"])) if V.get("stellwert") else None
        if pct_v is None and ms.entity_id.startswith("fan.") and ms.state == "on":
            pct = ms.attributes.get("percentage")
            pct_v = float(pct) if isinstance(pct, (int, float)) else None
        name = LV_MODES.get(cur, cur) if ms.state not in UNAV else ms.state
        base["v"] = name + (f" {round(pct_v)} %" if pct_v is not None else "")
        base["vr"] = name + ("  " + rc(f"{round(pct_v)} %", C_DIM) if pct_v is not None else "")
        base["f"] = C_DIM if cur == "aus" else C_COOL
        out = num(get(V["temperatur_aussenluft"])) if V.get("temperatur_aussenluft") else None
        if out is not None:
            base["s"] = f"Außenluft {de(out, 1)}°"
        fh = num(get(V["filter_laufzeit"])) if V.get("filter_laufzeit") else None
        fmax = num(get(V["filter_wechselintervall"])) if V.get("filter_wechselintervall") else None
        if V.get("filter_wechseln") and is_on(get(V["filter_wechseln"])):
            base["u"] = "Filter wechseln"
        elif fh is not None and fmax:
            base["u"] = f"Filter noch {de(max(0.0, fmax - fh), 0)} h"
        if V.get("storung_abluftlufter") and is_on(get(V["storung_abluftlufter"])):
            base.update(hot=True, s="Störung Abluftlüfter", sr=rc("Störung Abluftlüfter", C_ALERT))
        if ms.state not in UNAV:
            base["a"] = True

    def vent_target(self) -> tuple[str, str, dict] | None:
        """Tipp auf die Lüftungskachel: Dienstaufruf (Domäne, Dienst, Daten) für Normal ↔ Intensiv."""
        st, cur, mp = vent_mode(self.hass)
        if st is None or st.state in UNAV:
            return None
        opt = mp.get(VENT_INTENSIVE if cur == VENT_NORMAL else VENT_NORMAL)
        return mode_call(st, opt) if opt else None

    def _tile_water(self, base: dict) -> None:
        """Verbrauch seit Mitternacht, Dauerfluss-Warnung, Hauptventil."""
        get = self.hass.states.get
        base.update(i="water", f=C_COOL)
        meter = self.water_meter()
        st = get(meter) if meter else None
        ch = self._water["change"] if self._water["eid"] == meter else None
        if st is not None and isinstance(ch, (int, float)):
            unit = str(st.attributes.get("unit_of_measurement") or "")
            liters = ch * 1000 if unit == "m³" else ch if unit == "L" else None
            base["v"] = (f"{de(liters, 0)} L" if liters < 10000 else f"{de(liters / 1000, 1)} m³") if liters is not None else f"{de(ch, 2)} {unit}"
        valve = self.water_valve()
        if valve and (vs := get(valve)) is not None:
            shut = vs.state in ("closed", "closing", "off")
            base["s"] = f"Hauptventil {'zu' if shut else 'offen'}"
            if shut:
                base["sr"] = rc(base["s"], C_WARM)
        flow = next((a for a in self._alerts() if str(a.get("key", "")).startswith("water_flow:")), None)
        if flow:
            base.update(hot=True, s="Dauerfluss", sr=rc("Dauerfluss", C_ALERT), f=C_ALERT)
        if st is not None:
            unit = str(st.attributes.get("unit_of_measurement") or "")
            if (v := num(st)) is not None:
                base["u"] = f"Zähler {de(v, 1)} {unit}".strip()

    def _tile_cams(self, base: dict) -> None:
        """Kameras online/offline, letzte Erkennung, Privatsphäre-Modus."""
        get = self.hass.states.get
        P = self.protect()
        cams = P.get("cameras") or []
        base.update(i="cctv", f=C_OK)
        if not cams:
            return
        down = [c for c in cams if (st := get(c)) is not None and st.state == "unavailable"]
        if down:
            base.update(v=f"{len(down)} offline", vf=C_ALERT, f=C_ALERT, hot=True)
        else:
            base["v"] = "Alle online" if len(cams) > 1 else "Online"
        det = self._last_det
        if det is None:  # nach dem Start: letzte Erkennung aus den Zuständen (Ende der Erkennung)
            cand = [(st.last_changed.timestamp(), k, c) for e, (k, c) in (P.get("detect") or {}).items()
                    if (st := get(e)) is not None and st.state not in UNAV]
            if cand:
                at, k, c = max(cand)
                det = {"kind": k, "cam": c, "at": at}
        if det:
            when = dt_util.as_local(dt_util.utc_from_timestamp(det["at"]))
            day = "" if when.date() == dt_util.now().date() else when.strftime("%d.%m. ")
            base["s"] = f"{det['kind']} · {self._cam_name(det['cam'])} {day}{when.strftime('%H:%M')}"
        priv = [s for c, s in (P.get("privacy") or {}).items() if is_on(get(s))]
        if priv:
            base["u"] = f"Privatsphäre {len(priv)} von {len(cams)}"

    def schoner(self) -> dict:
        """Bildschirmschoner wie am Wandpanel: Wetter, PV, morgen, Hausmodus; Müll und Termine; fertige Geräte; Meldungen."""
        W = {**DEFAULT_LAYOUT["wallpanel"], **(self.layout.get("wallpanel") or {})}
        K = self.kopf()
        zeile = []
        w = K.get("wetter")
        if w and W["sv_weather"]:
            zeile.append({"i": w["i"], "t": w["t"]})
        if (inn := self._indoor_temp(W["sv_indoor"])) is not None:
            zeile.append({"i": "home-thermometer", "t": f"{de(inn, 1)}°"})
        F = self.energy_now() if W["sv_pv"] else None
        if F and F["pv"] is not None and F["pv"] > 50:
            zeile.append({"i": "solar-power-variant", "t": kw(F["pv"])})
        if w and w["morgen"] and W["sv_forecast"]:
            zeile.append({"i": "calendar", "t": w["morgen"][:1].upper() + w["morgen"][1:]})
        if W["sv_mode"]:
            zeile.append({"i": K["modus"]["i"], "t": K["modus"]["n"]})
            if an := self.anlage_zeile():
                zeile.insert(0, an)  # vorne, damit sie nicht hinter den ersten vier wegfällt
        termine = []
        # Briefkasten: „Post ist da“ vorneweg (Symbol Glocke, bis die Firmware einen Briefkasten kennt)
        post = self.monitor.book.alarms.get("post")
        if post and post.get("status") != "stumm" and self.monitor.post.since:
            at = dt_util.as_local(dt_util.utc_from_timestamp(self.monitor.post.since)).strftime("%H:%M")
            termine.append({"i": "bell", "f": C_ACCENT, "t": f"Post ist da · {at}", "hot": True})
        T = self.termine() if (self.layout.get("termine") or {}).get("saver", True) is not False else None
        if T:
            if T["waste"]:
                color, ic = bin_of(T["waste"][0])
                termine.append({"i": ic, "f": color, "t": f"{T['waste_word']}: {', '.join(T['waste'])}", "hot": T["hot"]})
            termine += [{"i": "calendar-clock", "f": C_DIM, "t": e, "hot": False} for e in T["events"][:3 - len(termine)]]
        done = self._done_appliances() if W["sv_appl"] else []
        al = self._alerts()
        lvl = al[0].get("level") if al else None
        status = None if not W["sv_status"] else ({"i": "alarm-light" if lvl == "alarm" else "bell-alert", "f": C_ALERT if lvl == "alarm" else C_WARM,
                   "t": str(al[0].get("title", "")) if len(al) == 1 else f"{len(al)} Meldungen · {al[0].get('title', '')}"}
                  if al else {"i": "shield-check", "f": C_OK, "t": "Alles in Ordnung"})
        return {"zeile": zeile[:4], "termine": termine,
                "hinweis": {"i": "check-circle-outline", "t": " · ".join(f"{x} fertig" for x in done[:2])} if done else None,
                "status": status}

    def _indoor_temp(self, which: str) -> float | None:
        """Innentemperatur für den Schoner: "avg" = Haus Ø (Innenräume), sonst Bereichs-ID; "" = aus."""
        if not which:
            return None
        get = self.hass.states.get
        if which == "avg":
            ts = [t for r in self.monitor._rooms if r.indoor and r.temp_id and (t := num(get(r.temp_id))) is not None]
            return sum(ts) / len(ts) if ts else None
        r = next((r for r in self.monitor._rooms if r.area_id == which), None)
        return num(get(r.temp_id)) if r and r.temp_id else None

    def custom_tile(self, t: dict) -> dict:
        """Kachel einer eigenen Seite: wie eine entity:-Kachel, mit eigenem Namen und Symbol."""
        if t["entity"] == self.mode_entity():
            # Hausmodus der Raumseite: Tipp wechselt Zuhause ↔ Nacht (aus Abwesend/Urlaub zurück nach Zuhause)
            m = self._mode()
            n, i, f = MODE_INFO.get(m, (m, "home", C_DIM))
            return {"i": i, "f": f, "n": t["name"] or "Hausmodus", "v": n, "vf": "", "a": True,
                    "s": f"Tippen: {MODE_INFO[self._mode_target()][0]}"}
        x = self.tile(f"entity:{t['entity']}")
        out = {"i": display_icon(t["icon"], t["entity"], self.hass.states.get(t["entity"])), "f": x["f"],
               "n": t["name"] or x["n"], "v": x["v"], "vf": x["vf"], "s": x["s"]}
        if t.get("sub") is not None:  # Raumseite: Feuchte statt Raumname unter der Temperatur
            hum = num(self.hass.states.get(t["sub"])) if t["sub"] else None
            out["s"] = f"Feuchte {round(hum)} %" if hum is not None else ""
        out.update({k: x[k] for k in ("a", "w", "wa", "an") if k in x})
        return out

    def hinweis(self, items: list[dict]) -> dict | None:
        al = self._alerts()
        if al and al[0].get("level") == "alarm":
            return {"i": "alarm-light", "f": C_ALERT, "n": str(al[0].get("title", "")), "s": str(al[0].get("detail", "")), "knopf": "", "ziel": ""}
        if an := self.anlage_hinweis():
            return an  # Alarmanlage scharf/Countdown: „Unscharf“ immer erreichbar, vor allen übrigen Hinweisen
        hm = self.layout.get("house_mode") or {}
        hour = dt_util.now().hour
        end = int(str(hm.get("night_end", "06:30")).split(":")[0])
        if items and self._mode() not in ("nacht", "abwesend", "urlaub") and (hour >= 20 or hour < end):
            n = len(items)
            return {"i": "weather-night", "f": C_WARM, "n": "Gute Nacht", "s": f"{n} {'Punkt' if n == 1 else 'Punkte'} offen",
                    "knopf": "Prüfen", "ziel": "seite:gute_nacht"}
        if al:
            return {"i": "bell-alert", "f": C_WARM, "n": str(al[0].get("title", "")), "s": str(al[0].get("detail", "")), "knopf": "", "ziel": ""}
        if sg := self.sauger_hinweis():
            return sg
        done = self._done_appliances()
        if done:
            return {"i": "check-circle-outline", "f": C_OK, "n": f"{done[0]} fertig", "s": "", "knopf": "OK", "ziel": "geraet_ok"}
        # Sonst eine ruhige Zeile, damit die Startseite wie im Entwurf aussieht (keine leere Fläche unter den Kacheln)
        return {"i": "shield-check", "f": C_OK, "n": "Alles in Ordnung", "s": "Keine offenen Meldungen", "knopf": "", "ziel": ""}

    def sauger_hinweis(self) -> dict | None:
        """Saugroboter unterwegs: „Robbi saugt · Küche, Flur“ mit Knopf „Station“ (Ziel ``sauger:home``)."""
        S = self.monitor.sauger
        for eid in S.ents():
            st = self.hass.states.get(eid)
            if st is None or st.state not in ("cleaning", "returning", "paused"):
                continue
            g = next((x for x in S.snapshot().get("geraete", []) if x["eid"] == eid), {})
            raeume = ", ".join(S._area_name(a) for a in (g.get("jetzt") and [g["jetzt"]] or g.get("ziel") or [])[:3])
            name = str(st.attributes.get("friendly_name") or "Saugroboter")
            txt = {"cleaning": "saugt", "returning": "fährt zur Station", "paused": "pausiert"}[st.state]
            return {"i": "robot-vacuum", "f": C_ACCENT, "n": f"{name} {txt}", "s": raeume,
                    "knopf": "Station" if st.state != "returning" else "", "ziel": f"sauger:{eid}" if st.state != "returning" else ""}
        return None

    def energie(self) -> dict:
        F, D = self.energy_now(), self.energy_day()
        if F is None:
            return {}
        net, bat = F["grid"], F["bat"]
        ct = self.price_ct()
        preis = ["Preis jetzt", f"{de(ct, 1)} ct" if ct is not None else "–"]
        auto = self.auto_knoten()
        return {
            "pv": kw(F["pv"]), "haus": kw(F["home"]),
            "netz": kw(abs(net)) if net is not None else "", "netz_n": "Bezug" if (net or 0) > 0 else "Einspeisung" if net else "Netz",
            "akku": f"{round(F['soc'])} %" if F["soc"] is not None else (kw(abs(bat)) if bat is not None else ""),
            "akku_n": ("lädt " if (bat or 0) > 0 else "entlädt " if bat else "") + (kw(abs(bat)) if bat else "Akku"),
            "fluss": {"pv": 1 if (F["pv"] or 0) > 20 else 0, "netz": (1 if net > 20 else -1 if net < -20 else 0) if net is not None else 0,
                      "akku": (1 if bat > 20 else -1 if bat < -20 else 0) if bat is not None else 0, "haus": 1},
            "kpi": [["Autarkie heute", pct(D["autark"])], ["Eigenverbrauch", pct(D["own"])],
                    preis],
            # Firmware ab 0.16.0: Autarkie jetzt im Kopf, Mengen des Tages statt der Anteile, Auto als fünfter Knoten
            "jetzt": f"{pct(F['autark'])} autark" if F["autark"] is not None else "",
            "tag": [["Erzeugt", f"{de(D['pv'] / 1000, 1)} kWh"], ["Verbraucht", f"{de(D['use'] / 1000, 1)} kWh"], preis],
            **({"auto": auto} if auto else {}),
        }
