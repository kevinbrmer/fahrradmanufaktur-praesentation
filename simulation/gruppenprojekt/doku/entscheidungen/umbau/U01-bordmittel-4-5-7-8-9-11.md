# U01 · Bordmittel statt Klassencode (Bereiche 4, 5, 7, 8, 9, 11)

Stand 30.11.2026, Modell-v011 (Build v025). Reiner Umbau, die Ergebnisse sind gleich wie in Modell-v010.

## Was sich geändert hat

Bis v010 stand fast die ganze Logik als Java-Text im Klassencode von Main (558 Zeilen). Im Editor war davon nichts zu sehen. Jetzt stehen die Bereiche 4, 5, 7, 8, 9 und 11 als eigene AnyLogic-Elemente links neben dem Flussdiagramm, jede Spalte mit Überschrift. Jedes Element hat eine Beschreibung im Eigenschaftenfenster. Der Klassencode ist auf 294 Zeilen geschrumpft.

| Bereich | Vorher | Jetzt im Editor |
|---|---|---|
| #8 Stammdaten | Java-Konstanten | 21 Variablen (konstant), z. B. `MENGE`, `PREIS`, `STAPLER_AUFTRAG_MIN` |
| #7 Maßnahmen und Eingabeprüfung | Konstanten und Prüffunktionen im Code, alle Parameter als Textfeld | 14 Variablen und 6 Funktionen. Parameter mit Auswahl: `regel`, `s3s6`, `s10` als Optionsfelder, `zweiterArbeitsplatz` als Liste S1 bis S10, Maßnahmen als Kontrollkästchen, WIP-Limits als Schieberegler 3 bis 6 |
| #9 Zustand und Kennzahlen | Java-Felder | 38 Variablen, die zwei Warteschlangen `anfragen` und `wartendeBestellungen` als Collection |
| #4 Einsteuerung und WIP | eigener WIP-Zähler `wip[]` im Code | je Typ ein Block `RestrictedAreaStart` (Kapazität = WIP-Limit) und `RestrictedAreaEnd` vor dem Fertigwarenlager. Dazu 6 Funktionen |
| #5 Material und Logistik | Funktionen im Code | 4 Funktionen im Editor. Der Staplerweg war schon vorher ein Blockfluss |
| #11 Diagramme | Funktionen im Code | 5 Funktionen und 2 Variablen im Editor. Die Diagramme selbst waren schon AnyLogic-Diagramme |

## Warum so und nicht anders

- WIP-Limit (#4): `RestrictedAreaStart` ist genau der AnyLogic-Baustein für „höchstens n gleichzeitig in diesem Abschnitt“. Der Bereich endet erst vor dem Fertigwarenlager, weil ein Fahrrad laut Annahme A8 bis dahin im Prozess zählt. Die Einsteuerung bleibt ein manueller `Source` mit `inject()`, weil ein Fahrrad nach A7 genau dann startet, wenn eines fertig wird. Eine Quelle mit Ankunftsrate hätte den Ablauf verändert.
- Nachbestellen (#5): Ein bedingungsgesteuertes Ereignis wäre möglich, prüft seine Bedingung in AnyLogic aber erst nach dem auslösenden Ereignis. Die Bestellung käme dann in einer anderen Reihenfolge, und die Ergebnisse würden sich verschieben. Deshalb bleibt `bestellen()` eine Funktion, die bei der Materialentnahme aufgerufen wird.
- Zusätzliche Personen (#7): bleibt ein Textfeld wie „S8;S11“. AnyLogic hat keine Mehrfachauswahl für einen Parameter. Die Alternative wären elf Ja/Nein-Parameter. Das hätte die Schnittstelle zu allen Experimenten und zur Python-Referenz verändert und ist eine offene Entscheidung für die Gruppe.
- Laufende Werte für die Diagramme (#11): bleiben Funktionen. AnyLogic würde die Auslastung mit `utilization()` anders zählen als unsere Schichtrechnung (siehe N01). Zwei verschiedene Definitionen im selben Modell wollten wir vermeiden.
- Personalpool: bleibt ein Textfeld, weil jede Größe ab 1 zulässig ist. Ein Schieberegler hätte eine willkürliche Obergrenze gebraucht.

## Was gleich geblieben ist

Die Kennzahlen aller Prüfläufe sind byte-gleich mit v010: Einzellauf, drei Läufe mit laufender Auslastung (Ist, alle Maßnahmen, knappes Personal), Sollkonzept (450 Zeilen), Sensitivität (600), Maßnahmenvergleich (330), Personalvergleich (210). Auch das Ereignisprotokoll ist gleich, bis auf eine Spalte: Beim Füllen der Linie in Minute 0 zeigte die WIP-Spalte bisher bei jedem Fahrrad schon den Endwert (zum Beispiel 4, 4, 4, 4). Jetzt steht dort die tatsächliche Zahl beim Eintritt (1, 2, 3, 4). Ab Minute 0 gibt es keinen Unterschied mehr.

## Noch offen

- Bereiche 1 (Stationssteuerung), 2 (Lackierregel), 3 (Bearbeitungszeiten), 6 (Bewertung), 10 (Halle) und 12 (Startwerte) sind noch Klassencode. Sie werden einzeln geprüft, weil ein Umbau dort die Ergebnisse verändern kann.
- Darstellung im AnyLogic-Editor unter Windows ist noch nicht angesehen worden. Das bleibt bei der Gruppe.
