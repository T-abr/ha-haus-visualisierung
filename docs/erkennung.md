# Erkennung und Labels

[← zurück zur Übersicht](../README.md)

Wie die Visualisierung Räume, Sensoren und Geräte findet, und wie man mit Labels nachhilft.

Die Visualisierung sucht in dieser Reihenfolge: **Einstellungen → Label → Energie-Dashboard, Integration, Gerät,
Geräteklasse → Name**. Wo die Erkennung nicht trifft, genügt ein Label in Home Assistant (Einstellungen → Bereiche,
Labels & Zonen → Labels) an der Entität, am Gerät oder – bei Räumen – am Bereich. Home Assistant bildet die ID aus dem
Namen: aus „Haus PV“ wird `haus_pv`.

| Label | ID | Bedeutung |
| --- | --- | --- |
| Haus PV | `haus_pv` | PV-Leistung (an bis zu 3 Sensoren: je eine PV-Anlage im Energiefluss) |
| Haus Netz | `haus_netz` | Netz-Leistung (Bezug positiv) |
| Haus Verbrauch | `haus_verbrauch` | Hausverbrauch |
| Haus Akku | `haus_akku` | Akku-Ladestand (mehrere Akkus: Zuordnung über das Gerät) |
| Haus Akku Leistung | `haus_akku_leistung` | Speicher-Leistung (Laden positiv; an bis zu 3 Sensoren: je ein Akku) |
| Haus Strompreis | `haus_strompreis` | Strompreis-Sensor |
| Haus Wallbox | `haus_wallbox` | Wallbox (am Gerät: alle seine Entitäten) |
| Haus Heizung | `haus_heizung` | am Bereich: Heizungsraum; an Entitäten: Baustein „Werte“ der Heizungskarte |
| Haus Speicher | `haus_speicher` | Speicherfühler (oben/mitte/unten nach Namen) |
| Haus Kamin | `haus_kamin` | Kamin-Temperatur |
| Haus Kamin Pumpe | `haus_kamin_pumpe` | Kamin-Pumpe |
| Haus Vorlauf | `haus_vorlauf` | Vorlauf-Temperatur |
| Haus Rücklauf | `haus_ruecklauf` | Rücklauf-Temperatur |
| Haus Heizungspumpe | `haus_heizungspumpe` | Heizungspumpe (Drehzahl oder Schalter) |
| Haus Außen | `haus_aussen` | am Bereich: Außenbereich; an Sensoren: Außenfühler |
| Haus Regensensor | `haus_regensensor` | Regensensor |
| Haus Markise | `haus_markise` | Markise (Sturmwarnung) |
| Haus Klingel | `haus_klingel` | Klingel-Auslöser |
| Haus Müll | `haus_muell` | Kalender der Müllabfuhr |
| Haus Wasser | `haus_wasser` | Wasserzähler (Zählerstand) |
| Haus Gas | `haus_gas` | Gaszähler (Zählerstand) |
| Haus Hauptventil | `haus_hauptventil` | Hauptventil Wasser (`valve`, Schalter) |
| Haus Kühlgerät | `haus_kuehlgeraet` | Temperatur von Kühlschrank oder Gefriergerät (Warnung „zu warm“) |
| Haus Frost | `haus_frost` | am Bereich: frostgefährdeter Raum; an Sensoren: Fühler für „Frostgefahr“ |
| Haus Briefkasten | `haus_briefkasten` | Kontakt am Briefkasten („Post ist da“; Name mit Entnahme/Tür = Entnahmeklappe) |
| Haus Lüftung | `haus_lueftung` | Lüftungsanlage ohne Integration „Lüftung CW300“ (Gerät oder Entitäten; Zuordnung nach Art und Name) |
| Haus Musik | `haus_musik` | Mediaplayer, der als Musik-Player gilt (Seite „Musik“), auch wenn er wie ein Fernseher aussieht; ohne Label erkennt die Visualisierung Fernseher am Gerätetyp bzw. an der Integration |

Entitäten mit dem Label `no_dboard` blendet die Visualisierung aus.
