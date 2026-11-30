# Simulation der Fahrradmanufaktur

Für die nächste Bearbeitung nutzt die [Arbeitsfassung A3-v001](gruppenprojekt/doku/arbeitsfassungen/A3-v001/). Das Repository vollständig herunterladen oder klonen und `Modell/Fahrradmanufaktur.alp` aus diesem Ordner in AnyLogic öffnen. Den Unterordner `3d` neben der Modelldatei belassen. Die [Fallstudie zu Stapler A3](gruppenprojekt/doku/arbeitsfassungen/A3-v001/Fallstudie-A3-v001.md) erklärt den ersten Fall und die offenen Fragen an die Gruppe.

| Wo? | Was liegt dort? |
|---|---|
| [Modell-v014](gruppenprojekt/modell/build/v028/lieferung/) | Aktueller Stand: v013, die Bearbeitungsblöcke nennen in der Beschreibung, wo die Zeit gezogen wird ([U03, Nachtrag](gruppenprojekt/doku/entscheidungen/umbau/U03-funktionen-stationen-zeiten-bewertung.md)). Ergebnisse identisch. Zurück zum Stand davor: Git-Tag `modell-v013`. |
| [Modell-v013](gruppenprojekt/modell/build/v027/lieferung/) | Vorheriger Stand: v011, zusätzlich Stationssteuerung, Bearbeitungszeiten und Bewertung als beschriebene Funktionen im Editor ([U03](gruppenprojekt/doku/entscheidungen/umbau/U03-funktionen-stationen-zeiten-bewertung.md)). Ergebnisse identisch mit v011. Lackiererei wählt beim Arbeitsbeginn ([U02](gruppenprojekt/doku/entscheidungen/umbau/U02-lackiererei-wahl-bei-arbeitsbeginn.md)), die Testfassung v012 mit reinen Standardblöcken wurde verworfen. Ablaufbeschreibung: [v006](gruppenprojekt/doku/ablauf/Ablaufbeschreibung_v006.pdf). Zurück zum Stand davor: Git-Tag `modell-v011`. |
| [Modell-v011](gruppenprojekt/modell/build/v025/lieferung/) | Vorheriger Stand: v010 mit Konstanten, Zustand und Funktionen als sichtbare AnyLogic-Elemente, WIP-Limit als RestrictedArea ([U01](gruppenprojekt/doku/entscheidungen/umbau/U01-bordmittel-4-5-7-8-9-11.md)). Ergebnisse identisch mit v010. Zurück zum Stand davor: Git-Tag `modell-v010`. |
| [Modell-v010](gruppenprojekt/modell/build/v024/lieferung/) | Vorheriger Stand: v009 plus korrigierte laufende Auslastung ([N01](gruppenprojekt/doku/entscheidungen/nachbearbeitung/N01-laufende-auslastung.md)). Ergebnisse identisch mit v009. Noch ohne KI-Kennzeichnung im Modell, siehe Katalog #48. |
| [Lieferstand v009](gruppenprojekt/modell/build/v023/lieferung/) | Unveränderte Vergleichsbasis. Neue Arbeitsfassungen separat speichern. |
| [Entscheidungskatalog](gruppenprojekt/doku/entscheidungen/Entscheidungskatalog.md) | Alle Modellentscheidungen, Vorgabe oder eigene Wahl, mit Verweis auf die Einzeldokumentation |
| [Ablaufbeschreibung](gruppenprojekt/doku/ablauf/Ablaufbeschreibung.md) | Fachlicher Einstieg in die vier Modellbereiche |
| [Quellen und Annahmen](gruppenprojekt/quellen/) | Aufgabenstellung, Datenblätter einschließlich Folie 3, Regelkatalog und frühere Annahmen. Kursunterlagen für die Projektgruppe, nicht öffentlich weitergeben. |
| [KI-Protokoll](gruppenprojekt/doku/ki/anfragen.md) | Frühere Originalanfragen. Den späteren A3-Dialog dokumentiert die Fallstudie. |
| [Eingangsdaten](gruppenprojekt/eingangsdaten/) und [Referenzrechnung](gruppenprojekt/referenz/) | Verteilungen, Python-Rechnung, Tests und Sensitivität des Auffüllzeitpunkts |
| [Modellbau](gruppenprojekt/modell/) und [Proben](gruppenprojekt/proben/) | Generator, Prüfskripte, Tests, historische Ergebnisse und Versuchsaufbau |
| [Schichtdaten v023](gruppenprojekt/modell/laeufe23/) | Vorhandene Ergebnis-CSV und Ereignisprotokolle für spätere Vergleiche. Keine neu durchgeführten Läufe. |

Für die Bearbeitung im Editor ist kein Generatorlauf nötig. Der historische Modellgenerator erwartet zusätzlich eine lokale AnyLogic-Installation 8.9.10 und Beispielmodelle. Installation, temporäre Laufverzeichnisse, Absturzprotokolle und vollständige private Chats gehören nicht zu dieser Arbeitskopie. Die Präsentation bleibt außerhalb von `simulation/`.
