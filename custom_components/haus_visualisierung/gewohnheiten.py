"""Gewohnheiten erkennen: was fast täglich zur gleichen Zeit von Hand geschaltet wird, als Automation vorschlagen.

- Beobachtet Lichter, Rollos und Steckdosen/Schalter. Schlösser, Tore, Türen, Alarmanlage und Kameraschalter nie.
- „Von Hand“ = Bedienung in Visu, App und Wanddisplay sowie Wandschalter. Erkannt am Kontext der Zustandsänderung: Jeder
  Dienstaufruf ohne Benutzer (Automation, Skript, die Visu selbst) wird gemerkt, seine Folgen zählen nicht; eine Änderung
  ganz ohne Dienstaufruf kam vom Gerät, also vom Wandschalter. Szenen und Skripte zählen auch mit Benutzer nicht.
- Eigener Speicher (``haus_visualisierung.gewohnheiten``), höchstens ``TAGE`` Tage: je Tag die Schaltzeiten und die Stunden,
  in denen jemand zu Hause war. Ein Tag „passt“ für eine Uhrzeit nur, wenn dann jemand zu Hause war.
- Gewohnheit (``finde``): an mindestens 8 der letzten 10 passenden Tage, alle Zeiten innerhalb von 20 Minuten, Werktage und
  Wochenende getrennt. Uhrzeit oder Abstand zur Sonne, je nachdem, was besser passt.
- Gleiche Gewohnheiten mehrerer Geräte werden ein Vorschlag. Angelegt wird im Frontend über die Konfigurations-API von
  Home Assistant; die fertige Konfiguration steht im Vorschlag (``config``). Ausgewertet wird nachts und nach dem Start.
"""

from __future__ import annotations

import json
import re
import time
from collections import OrderedDict
from collections.abc import Callable
from contextvars import ContextVar
from datetime import date, datetime, timedelta
from statistics import median
from typing import TYPE_CHECKING, Any

from homeassistant.const import EVENT_CALL_SERVICE, EVENT_STATE_CHANGED
from homeassistant.core import Context, Event, HomeAssistant, State, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store
from homeassistant.helpers.sun import get_astral_event_date
from homeassistant.util import dt as dt_util

from .automations import AUTOMATION, _raw_config, _zeiten
from .const import DOMAIN
from .presence import FAHRT_MAX_S, FAHRT_S, KEIN_ROLLO, _gleich, _norm
from .takt import takt

if TYPE_CHECKING:
    from .alerts import AlertMonitor

DOMAINS = ("light", "cover", "switch")
TAGE = 35                  # so viele vergangene Tage bleiben gespeichert (fünf Wochenenden = 10 Tage)
FENSTER_TAGE = 10          # die letzten … passenden Tage zählen …
TREFFER = 8                # … an so vielen muss es passiert sein
SPANNE_MIN = 20            # alle Zeiten liegen höchstens so weit auseinander
KURZ_MIN = 10              # schneller zurückgeschaltet: kein Bedarf für eine Automation
OFT = 8                    # im Schnitt öfter am Tag geschaltet: Zufallstreffer, kein fester Zeitpunkt
SONNE_MAX = 180            # Abstand zu Sonnenauf- oder -untergang höchstens … Minuten
RUHE_S = 90                # so lange nach einem Schalten ohne Hand zählen Nachmeldungen des Geräts nicht
NAHE_MIN = 60              # abgelehnt oder angelegt: gilt auch für Zeiten in diesem Abstand
GRUPPE_MIN = 10            # Geräte mit kleinerem Abstand werden ein Vorschlag
AUTO_MIN = 30              # vorhandene Automation desselben Geräts in diesem Abstand: kein Vorschlag
MERK_MAX = 500             # so viele Kontexte merken

ART = {"on": "an", "off": "aus", "open": "auf", "closed": "zu"}
TAGE_TXT = {"werktag": "Werktage", "wochenende": "Wochenende", "taeglich": "täglich"}
NIE_RE = re.compile(r"garage|schloss|schlöss|türöffner|tueroeffner|haustür|haustuer|alarm|sirene|\btor\b|hoftor|einfahrtstor|lock\b", re.I)

# Am Wanddisplay getippt: Dienstaufrufe daraus haben keinen Benutzer, sind aber von Hand (display_tippen.py)
HAND: ContextVar[bool] = ContextVar("haus_visualisierung_hand", default=False)


# ---------- Auswertung (reine Rechnung) ----------
def _fenster(punkte: list[tuple[int, float]], spanne: float) -> list[tuple[int, float]]:
    """Größte Gruppe von (Tag, Minute) innerhalb der Spanne, je Tag ein Punkt; bei Gleichstand die engere."""
    punkte = sorted(punkte, key=lambda p: p[1])
    best: list[tuple[int, float]] = []
    for i, (_, start) in enumerate(punkte):
        je: dict[int, float] = {}
        for tag, m in punkte[i:]:
            if m - start > spanne:
                break
            je.setdefault(tag, m)
        g = list(je.items())
        if len(g) > len(best) or (len(g) == len(best) and best and _breite(g) < _breite(best)):
            best = g
    return best


def _breite(g: list[tuple[int, float]]) -> float:
    w = [m for _, m in g]
    return max(w) - min(w) if w else 0.0


def _streuung(g: list[tuple[int, float]]) -> float:
    mitte = median(m for _, m in g)
    return sum(abs(m - mitte) for _, m in g) / len(g)


def finde(ereignisse: dict[int, list[tuple[float, str]]], da: dict[int, int], sonne: dict[int, tuple[float | None, float | None]],
          ziel: str) -> list[dict[str, Any]]:
    """Gewohnheiten eines Geräts und Ziels an gleichartigen Tagen.

    ereignisse: Tag → [(Minute, Ziel)]; da: Tag → Bits der Stunden, in denen jemand zu Hause war (nur gleichartige Tage);
    sonne: Tag → (Aufgang, Untergang) in Minuten.
    """
    punkte: list[tuple[int, float]] = []
    for tag in da:
        evs = sorted(ereignisse.get(tag, []))
        for i, (m, z) in enumerate(evs):
            kurz = i + 1 < len(evs) and evs[i + 1][1] != z and evs[i + 1][0] - m < KURZ_MIN
            kurz = kurz or (i > 0 and evs[i - 1][1] != z and m - evs[i - 1][0] < KURZ_MIN)
            if z == ziel and not kurz:
                punkte.append((tag, m))
    if not da or len(punkte) > OFT * len({t for t, _ in punkte}):
        return []
    out = []
    while len({t for t, _ in punkte}) >= TREFFER:
        arten: list[tuple[str, list[tuple[int, float]]]] = [("time", _bewerte(punkte, da, lambda _t: 0.0))]
        for n, name in enumerate(("sunrise", "sunset")):
            rel = [(t, m) for t, m in punkte if (s := sonne.get(t, (None, None))[n]) is not None and abs(m - s) <= SONNE_MAX]
            arten.append((name, _bewerte(rel, da, lambda t, n=n: sonne[t][n] or 0.0)))
        art, g = arten[0]
        for name, h in arten[1:]:
            # Die Sonne muss klar besser passen: in zwei Wochen verschiebt sie sich kaum
            if len(h) > len(g) or (h and len(h) == len(g) and _streuung(h) < 0.7 * _streuung(g) - 0.5):
                art, g = name, h
        if len(g) < TREFFER:
            break
        n = 0 if art == "sunrise" else 1
        uhr = {t: m + (0.0 if art == "time" else sonne[t][n] or 0.0) for t, m in g}
        mitte = median(uhr.values())
        out.append({"trig": "time" if art == "time" else "sun", "sun": "" if art == "time" else art,
                    "wert": median(m for _, m in g), "uhr": mitte, "treffer": len(g), "von": len(_passend(da, mitte))})
        weg = {(t, m) for t, m in punkte if abs(m - mitte) <= NAHE_MIN}
        if not weg:
            break
        punkte = [p for p in punkte if p not in weg]
    return out


def _passend(da: dict[int, int], minute: float) -> list[int]:
    """Die letzten Tage, an denen zu dieser Uhrzeit jemand zu Hause war."""
    bit = 1 << min(23, max(0, int(minute // 60)))
    return sorted((t for t, bits in da.items() if bits & bit), reverse=True)[:FENSTER_TAGE]


def _bewerte(punkte: list[tuple[int, float]], da: dict[int, int], bezug: Callable[[int], float]) -> list[tuple[int, float]]:
    """Beste Gruppe, nur aus den letzten passenden Tagen; Minuten relativ zum Bezug (0 = Mitternacht)."""
    rel = [(t, m - bezug(t)) for t, m in punkte]
    best: list[tuple[int, float]] = []
    # Stunden mit vielen Ereignissen zuerst als Anhalt für „passende Tage“, dann darin das engste Fenster
    for stunde in {int(m // 60) for _, m in punkte}:
        tage = set(_passend(da, stunde * 60))
        g = _fenster([(t, r) for (t, m), (_, r) in zip(punkte, rel, strict=True) if t in tage and abs(m - stunde * 60 - 30) <= 90], SPANNE_MIN)
        if len(g) > len(best) or (g and len(g) == len(best) and _breite(g) < _breite(best)):
            best = g
    return best


def _runde(m: float, schritt: int = 5) -> int:
    return int(round(m / schritt) * schritt)


def _uhr(m: float) -> str:
    n = _runde(m) % 1440
    return f"{n // 60:02d}:{n % 60:02d}"


def _versatz(m: int) -> str:
    return f"{'-' if m < 0 else ''}{abs(m) // 60:02d}:{abs(m) % 60:02d}:00"


class Gewohnheiten:
    """Sammelt Schaltzeiten von Hand und schlägt Automationen vor."""

    def __init__(self, hass: HomeAssistant, monitor: AlertMonitor) -> None:
        self.hass = hass
        self.monitor = monitor
        self._store: Store = Store(hass, 1, f"{DOMAIN}.gewohnheiten")
        # tage: Datum → {da: Stunden-Bits, ev: {Gerät: [[Minute, Ziel, Position]]}}; weg: abgelehnt oder angelegt
        self.data: dict[str, Any] = {"tage": {}, "weg": []}
        self.vorschlaege: list[dict[str, Any]] = []
        self._unsubs: list[Callable[[], None]] = []
        self._ohne: OrderedDict[str, None] = OrderedDict()  # Kontexte ohne Hand (Automation, Skript, Szene, Visu)
        self._tipp: OrderedDict[str, None] = OrderedDict()  # Kontexte vom Wanddisplay
        self._zuletzt: dict[str, float] = {}                # Gerät → zuletzt ohne Hand geschaltet
        self._fahrt: dict[str, dict[str, Any]] = {}         # Rollo → laufende Fahrt
        self._system: set[str] = set()                      # Systembenutzer (Add-ons wie Node-RED): nicht von Hand
        self._tag = ""

    @property
    def an(self) -> bool:
        return (self.monitor.layout.get("gewohnheiten") or {}).get("enabled", True) is not False

    # ---------- Lebenszyklus ----------
    async def async_load(self) -> None:
        raw = await self._store.async_load()
        if isinstance(raw, dict):
            for k, v in self.data.items():
                if isinstance(raw.get(k), type(v)):
                    self.data[k] = raw[k]

    def _save(self) -> None:
        self._store.async_delay_save(lambda: self.data, 60)

    @callback
    def async_start(self) -> None:
        @callback
        def _filter(data: Any) -> bool:
            return data["entity_id"].split(".", 1)[0] in DOMAINS

        self._unsubs.append(self.hass.bus.async_listen(EVENT_CALL_SERVICE, self._on_call))
        self._unsubs.append(self.hass.bus.async_listen("automation_triggered", self._on_ablauf))
        self._unsubs.append(self.hass.bus.async_listen("script_started", self._on_ablauf))
        self._unsubs.append(self.hass.bus.async_listen(EVENT_STATE_CHANGED, self._on_state, event_filter=_filter))
        self._unsubs.append(takt(self.hass).anmelden(self._tick))
        self.hass.async_create_task(self._benutzer())

    @callback
    def async_stop(self) -> None:
        for u in self._unsubs:
            u()
        self._unsubs.clear()

    async def _benutzer(self) -> None:
        """Systembenutzer merken: Add-ons schalten über sie, das ist nicht von Hand."""
        self._system = {u.id for u in await self.hass.auth.async_get_users() if u.system_generated}

    # ---------- Wer hat geschaltet? ----------
    @staticmethod
    def _merke(d: OrderedDict[str, None], cid: str) -> None:
        d[cid] = None
        while len(d) > MERK_MAX:
            d.popitem(last=False)

    @callback
    def _on_ablauf(self, event: Event) -> None:
        self._merke(self._ohne, event.context.id)

    @callback
    def _on_call(self, event: Event) -> None:
        ctx, d = event.context, event.data
        if HAND.get() and d.get("domain") not in ("scene", "script", "automation"):
            self._merke(self._tipp, ctx.id)
            return
        if ctx.user_id and ctx.user_id not in self._system and d.get("domain") not in ("scene", "script", "automation"):
            return
        self._merke(self._ohne, ctx.id)
        ents = (d.get("service_data") or {}).get("entity_id")
        for e in [ents] if isinstance(ents, str) else ents if isinstance(ents, list) else []:
            if str(e).split(".", 1)[0] in DOMAINS:
                self._zuletzt[e] = time.monotonic()

    def _von_hand(self, eid: str, ctx: Context) -> bool:
        if ctx.id in self._ohne or ctx.user_id in self._system:
            hand = False
        elif ctx.user_id or ctx.id in self._tipp:
            return True
        elif ctx.parent_id:
            hand = False
        else:
            # Kein Dienstaufruf: das Gerät selbst (Wandschalter), außer es meldet nur ein Schalten ohne Hand nach
            return time.monotonic() - self._zuletzt.get(eid, -1e9) > RUHE_S
        self._zuletzt[eid] = time.monotonic()
        return hand

    def _erlaubt(self, st: State) -> bool:
        """Gerät darf beobachtet werden: keine Gruppen, Einstellungs-Schalter, Tore, Schlösser, Alarm- oder Kameraschalter."""
        eid, attrs, layout = st.entity_id, st.attributes, self.monitor.layout
        if isinstance(attrs.get("entity_id"), (list, tuple)) or eid in (layout.get("hidden_entities") or []):
            return False
        if eid.startswith("cover.") and attrs.get("device_class") in KEIN_ROLLO:
            return False
        if NIE_RE.search(f"{eid.split('.', 1)[1].replace('_', ' ')} {attrs.get('friendly_name') or ''}"):
            return False
        if eid in ((layout.get("kameras") or {}).get("switches") or {}).values():
            return False
        ent = er.async_get(self.hass).async_get(eid)
        return not ent or not (ent.entity_category or ent.hidden_by or ent.platform in ("alarmo", "unifiprotect"))

    # ---------- Sammeln ----------
    @callback
    def _on_state(self, event: Event) -> None:
        alt, neu = event.data.get("old_state"), event.data.get("new_state")
        if neu is None or alt is None or not self.an:
            return
        eid = neu.entity_id
        n, v = _norm(neu), _norm(alt)
        if eid.startswith("cover."):
            f = self._fahrt.get(eid)
            if n is None or (v is None and f is None):
                return
            if f is None:
                if n == v and neu.state == alt.state:
                    return
                f = self._fahrt[eid] = {"start": dt_util.now(), "vor": v, "hand": self._von_hand(eid, neu.context)}
            elif neu.context.user_id is None and neu.context.id in self._ohne:
                f["hand"] = False
            f["ziel"], f["t"], f["faehrt"] = n, time.monotonic(), neu.state in ("opening", "closing")
            return
        if n is None or v is None or n[0] == v[0]:
            return
        if self._von_hand(eid, neu.context) and self._erlaubt(neu):
            self._eintrag(eid, dt_util.now(), n[0], None)

    def _eintrag(self, eid: str, wann: datetime, ziel: str, pos: int | None) -> None:
        tag = self.data["tage"].setdefault(wann.date().isoformat(), {"da": 0, "ev": {}})
        tag["ev"].setdefault(eid, []).append([round(wann.hour * 60 + wann.minute + wann.second / 60, 1), ziel, pos])
        self._save()

    def _fahrten(self) -> None:
        """Rollofahrten abschließen: erst wenn das Rollo steht, ist die Endposition bekannt."""
        jetzt = time.monotonic()
        for eid, f in list(self._fahrt.items()):
            if jetzt - f["t"] <= (FAHRT_MAX_S if f["faehrt"] else FAHRT_S):
                continue
            del self._fahrt[eid]
            st = self.hass.states.get(eid)
            if f["hand"] and st and not _gleich(f["ziel"], f["vor"]) and self._erlaubt(st):
                self._eintrag(eid, f["start"], f["ziel"][0], f["ziel"][1])

    def _jemand_da(self) -> bool:
        personen = self.hass.states.async_all("person")
        return not personen or any(p.state == "home" for p in personen)

    @callback
    def _tick(self, _now: datetime) -> None:
        self._fahrten()
        jetzt = dt_util.now()
        heute = jetzt.date().isoformat()
        if self.an and self.hass.is_running and self._jemand_da():
            tag = self.data["tage"].setdefault(heute, {"da": 0, "ev": {}})
            if not tag["da"] & (1 << jetzt.hour):
                tag["da"] |= 1 << jetzt.hour
                self._save()
        if heute != self._tag and self.hass.is_running:
            self._tag = heute
            grenze = (jetzt.date() - timedelta(days=TAGE)).isoformat()
            alt = [t for t in self.data["tage"] if t < grenze]
            for t in alt:
                del self.data["tage"][t]
            if alt:
                self._save()
            self._zuletzt = {e: t for e, t in self._zuletzt.items() if time.monotonic() - t < RUHE_S}
            self.hass.async_create_task(self._benutzer())
            self.auswerten()

    # ---------- Auswerten ----------
    def _sonne(self, tage: list[date]) -> dict[int, tuple[float | None, float | None]]:
        out = {}
        for d in tage:
            zeiten = []
            for art in ("sunrise", "sunset"):
                t = get_astral_event_date(self.hass, art, d)
                t = dt_util.as_local(t) if t else None
                zeiten.append(t.hour * 60 + t.minute + t.second / 60 if t else None)
            out[d.toordinal()] = (zeiten[0], zeiten[1])
        return out

    @callback
    def auswerten(self) -> None:
        """Vorschläge neu berechnen (der heutige Tag zählt noch nicht)."""
        heute = dt_util.now().date()
        tage = {d: v for t, v in self.data["tage"].items() if (d := date.fromisoformat(t)) < heute}
        einzeln: list[dict[str, Any]] = []
        if self.an and len(tage) >= TREFFER:
            sonne = self._sonne(list(tage))
            for eid in sorted({e for v in tage.values() for e in v["ev"]}):
                st = self.hass.states.get(eid)
                if st is None or not self._erlaubt(st):
                    continue
                evs = {d.toordinal(): [(x[0], x[1]) for x in v["ev"].get(eid, [])] for d, v in tage.items()}
                for ziel in sorted({z for l in evs.values() for _, z in l}):
                    je = {}
                    for art in ("werktag", "wochenende"):
                        da = {d.toordinal(): v["da"] for d, v in tage.items() if (d.weekday() >= 5) == (art == "wochenende")}
                        alle = [{**g, "tage": art, "eid": eid, "ziel": ziel} for g in finde(evs, da, sonne, ziel)]
                        je[art] = [g for g in alle if not self._bekannt(g) and not self._automatisiert(g)]
                    for g in _taeglich(je["werktag"], je["wochenende"]):
                        einzeln.append({**g, "pos": self._position(tage, eid, ziel, g["uhr"])})
        self.vorschlaege = [self._vorschlag(g) for g in _gruppen(einzeln)]

    @staticmethod
    def _position(tage: dict[date, dict], eid: str, ziel: str, uhr: float) -> int | None:
        """Übliche Zwischenstellung eines Rollos in Zehnerschritten, None = ganz auf bzw. zu."""
        if not eid.startswith("cover.") or ziel != "open":
            return None
        pos = [x[2] for v in tage.values() for x in v["ev"].get(eid, []) if x[1] == ziel and abs(x[0] - uhr) <= NAHE_MIN and x[2] is not None]
        p = _runde(median(pos), 10) if pos else 100
        return p if 10 <= p <= 90 else None

    def _bekannt(self, g: dict[str, Any]) -> bool:
        """Schon abgelehnt oder angelegt?"""
        for w in self.data["weg"]:
            if g["eid"] not in w["eids"] or w["ziel"] != g["ziel"] or w["tage"] not in (g["tage"], "taeglich"):
                continue
            if abs(w["uhr"] - g["uhr"]) <= NAHE_MIN or (w["sun"] and w["sun"] == g["sun"] and abs(w["wert"] - g["wert"]) <= NAHE_MIN):
                return True
        return False

    def _automatisiert(self, g: dict[str, Any]) -> bool:
        """Schaltet eine aktive Automation das Gerät schon um diese Zeit?"""
        for st in self.hass.states.async_all(AUTOMATION):
            if st.state != "on" or not (raw := _raw_config(self.hass, st.entity_id)):
                continue
            if f'"{g["eid"]}"' not in json.dumps(raw.get("actions", raw.get("action")), default=str):
                continue
            bed = raw.get("conditions", raw.get("condition"))
            wt = next((c["weekday"] for c in (bed if isinstance(bed, list) else [bed]) if isinstance(c, dict) and c.get("weekday")), None)
            if wt and not set([wt] if isinstance(wt, str) else wt) & ({"sat", "sun"} if g["tage"] == "wochenende" else {"mon", "tue", "wed", "thu", "fri"}):
                continue  # läuft nur an den anderen Tagen
            for t in _zeiten(raw):
                if "at" in t:
                    m = t["at"]
                elif "sun" in t:
                    s = self._sonne([dt_util.now().date()]).popitem()[1][0 if t["sun"] == "sunrise" else 1]
                    m = None if s is None else s + t["offset"]
                else:
                    h = self.hass.states.get(t["entity"])
                    x = re.search(r"(\d{2}):(\d{2})(:\d{2})?$", h.state) if h else None
                    m = int(x[1]) * 60 + int(x[2]) if x else None
                if m is not None and abs(m - g["uhr"]) <= AUTO_MIN:
                    return True
        return False

    def _name(self, eid: str) -> str:
        st = self.hass.states.get(eid)
        return str(st.attributes.get("friendly_name") or eid) if st else eid

    def _raum(self, eid: str) -> str:
        ent = er.async_get(self.hass).async_get(eid)
        area = ent.area_id if ent else None
        if ent and not area and ent.device_id and (dev := dr.async_get(self.hass).async_get(ent.device_id)):
            area = dev.area_id
        a = ar.async_get(self.hass).async_get_area(area) if area else None
        return a.name if a else ""

    def _vorschlag(self, gruppe: list[dict[str, Any]]) -> dict[str, Any]:
        g = gruppe[0]
        eids = [x["eid"] for x in gruppe]
        ziel, tage, sonne = g["ziel"], g["tage"], g["sun"]
        wert = median(x["wert"] for x in gruppe)
        uhr = median(x["uhr"] for x in gruppe)
        pos = _runde(median(p), 10) if (p := [x["pos"] for x in gruppe if x["pos"] is not None]) else None
        at, versatz = _uhr(wert), _runde(wert) if sonne else 0
        raeume = {self._raum(e) for e in eids}
        raum = f"{next(iter(raeume))}: " if len(raeume) == 1 and raeume != {""} else ""
        art = {"light": "Lichter", "cover": "Rollos", "switch": "Schalter"}[eids[0].split(".", 1)[0]]
        was = self._name(eids[0]) if len(eids) == 1 else f"{raum}{len(eids)} {art}"
        wohin = f"auf {pos} %" if pos is not None else ART[ziel]
        bei = {"sunrise": "Sonnenaufgang", "sunset": "Sonnenuntergang"}.get(sonne, "")
        wann = f"um {at}" if not sonne else f"bei {bei}" if not versatz else f"{abs(versatz)} min {'vor' if versatz < 0 else 'nach'} {bei}"
        treffer, von = min((x["treffer"], x["von"]) for x in gruppe)
        out = {
            "key": f"{eids[0]}|{ziel}|{tage}|{sonne or 'time'}|{_runde(wert)}", "name": f"{was} {wohin} {wann} ({TAGE_TXT[tage]})",
            "was": was, "wohin": wohin, "wann": wann, "entities": [{"id": e, "name": self._name(e)} for e in eids], "ziel": ziel, "pos": pos,
            "tage": tage, "trig": g["trig"], "sun": sonne, "at": at, "offset": versatz, "uhr": round(uhr, 1), "wert": round(wert, 1),
            "treffer": treffer, "von": max(von, treffer), "zuhause": bool(self.hass.states.async_all("person")),
        }
        out["config"] = _config(out)
        return out

    # ---------- Antworten ----------
    def _merken(self, v: dict[str, Any]) -> None:
        self.data["weg"] = [*self.data["weg"], {"eids": [e["id"] for e in v["entities"]], **{k: v[k] for k in ("ziel", "tage", "sun", "uhr", "wert")}}][-200:]
        self._save()

    @callback
    def erledigt(self, key: str) -> bool:
        """Vorschlag abgelehnt oder als Automation angelegt: nicht mehr zeigen."""
        v = next((x for x in self.vorschlaege if x["key"] == key), None)
        if v is None:
            return False
        self._merken(v)
        self.vorschlaege = [x for x in self.vorschlaege if x["key"] != key]
        return True

    @callback
    def zuruecksetzen(self) -> None:
        """Ausgeblendete Vorschläge wieder zulassen."""
        self.data["weg"] = []
        self._save()
        self.auswerten()

    def status(self) -> dict[str, Any]:
        heute = dt_util.now().date().isoformat()
        return {"enabled": self.an, "items": self.vorschlaege if self.an else [], "tage": sum(1 for t in self.data["tage"] if t < heute),
                "weg": len(self.data["weg"])}


def _taeglich(werktag: list[dict], wochenende: list[dict]) -> list[dict]:
    """Gleiche Gewohnheit an Werktagen und am Wochenende: ein Vorschlag „täglich“."""
    out, rest = [], list(wochenende)
    for g in werktag:
        h = next((x for x in rest if x["sun"] == g["sun"] and abs(x["wert"] - g["wert"]) <= GRUPPE_MIN), None)
        if h is None:
            out.append(g)
            continue
        rest.remove(h)
        out.append({**g, "tage": "taeglich", "wert": (g["wert"] + h["wert"]) / 2, "uhr": (g["uhr"] + h["uhr"]) / 2,
                    "treffer": g["treffer"] + h["treffer"], "von": g["von"] + h["von"]})
    return out + rest


def _gruppen(einzeln: list[dict]) -> list[list[dict]]:
    """Geräte gleicher Art mit derselben Gewohnheit zusammenfassen."""
    out: list[list[dict]] = []
    for g in sorted(einzeln, key=lambda x: (x["uhr"], x["eid"])):
        for gr in out:
            a = gr[0]
            if all(a[k] == g[k] for k in ("ziel", "tage", "sun", "pos")) and a["eid"].split(".", 1)[0] == g["eid"].split(".", 1)[0] \
                    and abs(a["wert"] - g["wert"]) <= GRUPPE_MIN and all(x["eid"] != g["eid"] for x in gr):
                gr.append(g)
                break
        else:
            out.append([g])
    return out


def _config(v: dict[str, Any]) -> dict[str, Any]:
    """Konfiguration der Automation (wie sie der Editor von Home Assistant speichert)."""
    eids = [e["id"] for e in v["entities"]]
    if v["trig"] == "sun":
        ausloeser = {"platform": "sun", "event": v["sun"], **({"offset": _versatz(v["offset"])} if v["offset"] else {})}
    else:
        ausloeser = {"platform": "time", "at": f"{v['at']}:00"}
    bed: list[dict[str, Any]] = []
    if v["tage"] != "taeglich":
        bed.append({"condition": "time", "weekday": ["mon", "tue", "wed", "thu", "fri"] if v["tage"] == "werktag" else ["sat", "sun"]})
    if v["zuhause"]:
        bed.append({"condition": "numeric_state", "entity_id": "zone.home", "above": 0})
    domain = eids[0].split(".", 1)[0]
    if v["pos"] is not None:
        aktion: dict[str, Any] = {"service": "cover.set_cover_position", "target": {"entity_id": eids}, "data": {"position": v["pos"]}}
    else:
        dienst = {"on": "turn_on", "off": "turn_off", "open": "open_cover", "closed": "close_cover"}[v["ziel"]]
        aktion = {"service": f"{domain}.{dienst}", "target": {"entity_id": eids}}
    return {"alias": v["name"], "description": "Aus einer Gewohnheit vorgeschlagen von der Haus Visualisierung", "mode": "single",
            "trigger": [ausloeser], "condition": bed, "action": [aktion]}
