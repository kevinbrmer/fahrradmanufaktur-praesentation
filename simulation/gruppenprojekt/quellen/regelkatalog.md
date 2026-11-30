# Regelkatalog Fahrradmanufaktur Müller GmbH

Stand: 2026-11-17. Zweck: Jede Regel der Aufgabe steht hier genau einmal, mit Fundstelle,
Lesart, dem Modellelement, das sie umsetzt, und dem Test, der sie prüft. Referenz-DES, AnyLogic-
Modell und Präsentation beziehen sich auf diese Nummern.

Quellen (Hashes in `SHA256SUMS`):

- AUF = `Aufgabenstellung_SöS.pdf`, Abschnitt in Klammern
- DB = `Datenblatt_SoeS_Typ_7.pdf`, Foliennummer laut Fußzeile (Folie 3 fehlt in der Datei)
- HIN = `Hinweis_Abgabe_Pruefungsleistung.pdf`

Spalte „Test“ nennt geplante Prüfungen. Sie werden in Paket 2 (Referenz) und Paket 3 (Modell)
angelegt und hier mit Dateinamen nachgetragen. Wo die Aufgabe schweigt, verweist „Lesart“ auf
eine Annahme in `annahmen.md`.

## Ist-Prozess

| Nr. | Regel | Fundstelle | Lesart | Modellelement | Test |
|---|---|---|---|---|---|
| R1 | Ein Lauf ist eine Schicht von 720 Minuten | AUF 2 „Schicht“ | Stoppzeit 720, Modellzeiteinheit Minute | Experiment, Stoppzeit | Lauf endet bei 720,0 |
| R2 | Start mit leerer Linie und vollen Pufferlagern | AUF 2 „Schicht“ | Kein Fahrrad im System, jeder Puffer auf Kapazität | Startwerte der Puffer, Einsteuerung ab Minute 0 | Bestände bei t = 0 gleich Kapazität |
| R3 | Gezählt wird, was bis Schichtende im Fertigwarenlager ankommt | AUF 2 „Schicht“ | Ein Fahrrad zählt erst nach der letzten Wegezeit | Zähler am Fertigwarenlager | Fahrrad auf der letzten Schiene bei t = 720 zählt nicht |
| R4 | Höchstens 3 unfertige Fahrräder je SKU gleichzeitig im Prozess | AUF 2 „WIP-Limit“ | Zählung von Einsteuerung bis Ankunft im Fertigwarenlager (A8). Nachsteuerung sofort, wenn ein Platz frei ist (A7) | Einsteuerung je Linie mit WIP-Zähler | WIP je SKU überschreitet das Limit nie |
| R5 | Drei SKUs mit eigener Linie, nur S11 gemeinsam | AUF 2, DB 1 | Citybike S1→S2→S11→S3, Mountainbike S4→S5→S11→S6, E-Bike S7→S8→S11→S9→S10 | Drei Bahnen im Flussdiagramm, gemeinsame Lackiererei | Stationsfolge je Fahrrad im Ereignisprotokoll |
| R6 | Jede Station bearbeitet ein Fahrrad zur Zeit | AUF 2 „Stationen“ | Kapazität 1 je Station, auch S11 | Stationsplatz mit Kapazität 1 | Nie zwei Fahrräder gleichzeitig in Bearbeitung |
| R7 | Bearbeitung braucht eine Person und das Material der Station | AUF 2 „Stationen“ | Start erst, wenn Platz frei, Material vorhanden und Person verfügbar ist. Person wird erst angefordert, wenn Material da ist (A10) | Materialsperre vor der Personalbelegung | Kein Bearbeitungsstart bei Bestand 0 |
| R8 | Unbegrenzte Warteschlange vor jeder Station | AUF 2 „Stationen“ | FIFO, außer S11 bei anderer Priorisierung | Warteschlange je Station | Reihenfolge an S1 bis S10 gleich Ankunftsreihenfolge |
| R9 | Bearbeitungszeiten als Dreiecksverteilung | AUF 2, AUF 5, DB 2 | Datenblatt gibt Minimum, Modus, Maximum. AnyLogic erwartet `triangular(min, max, mode)` | Bearbeitungszeit je Station | Stichprobenmittel je Station gleich (min + modus + max) / 3 |
| R10 | S11 hat je SKU eine eigene Bearbeitungszeit | DB 2 | Citybike 8,1/9,0/9,9, Mountainbike 10,8/12,0/13,2, E-Bike 13,5/15,0/16,5 | Bearbeitungszeit S11 abhängig vom Typ | Mittel je SKU an S11 |
| R11 | S3 und S6: nur Mittelwert bekannt | AUF 5, DB 2 | Verteilung selbst wählen und begründen (A1). Mittel 6,0 und 8,0 | Bearbeitungszeit S3, S6 | Mittelwert der gewählten Verteilung |
| R12 | S10: Verteilung aus Messreihe mit 50 Werten | AUF 5, DB 7 | Anpassung mit Begründung (A2) | Bearbeitungszeit S10 | Anpassungstests, Mittelwert nahe 19,03 |
| R13 | 6 Personen in einem gemeinsamen Pool, an jeder Station einsetzbar | AUF 2 „Personal“, DB 4 | Ein Pool, keine Qualifikationen | Personalpool | Nie mehr als Poolgröße gleichzeitig gebunden |
| R14 | Person nur während der Bearbeitung gebunden | AUF 2 „Personal“ | Keine Wegezeit für Personal (A6), Zuteilung in Reihenfolge der Anforderung (A11) | Belegung und Freigabe um die Bearbeitung | Auslastung Personal gleich Summe Bearbeitungszeiten / (Pool × 720) |
| R15 | Transport auf Schienen ohne Personal, Wegezeiten laut Datenblatt | AUF 2 „Transport“, DB 2 | Feste Wegezeit nach jeder Station, Station ist ab Bearbeitungsende frei, Schienen ohne Kapazitätsgrenze (A12) | Fahrt mit fester Dauer | Zeit zwischen Bearbeitungsende und Ankunft gleich Wegezeit |
| R16 | Pufferlager für 5 Zyklen je Station | AUF 2 „Material“, DB 2 | S1 bis S9 je 5 Stück, S10 75 Kabel, S11 ohne Material | Puffervariable je Station | Bestand nie über Kapazität |
| R17 | Materialverbrauch je Fahrrad | DB 2 | 1 × M1…M9 an S1…S9, 15 × M10 an S10, Entnahme bei Bearbeitungsbeginn | Entnahme beim Start | Bestand nie negativ |
| R18 | Bestellung, wenn Bestand nur noch für 2 Zyklen reicht und kein Auftrag offen ist | AUF 2 „Material“ | Prüfung nach jeder Entnahme: Bestand ≤ 2 Zyklen und kein offener Auftrag → Auftrag (A9) | Bestellregel | Höchstens ein offener Auftrag je Station |
| R19 | Stapler fährt Parkplatz → Zentrallager → Station → Parkplatz in 17 Minuten und füllt vollständig auf | AUF 2 „Material“, DB 3 | 5 Fahrt + 1 Beladen + 5 Fahrt + 1 Entladen + 5 Rückfahrt = 17 Minuten, unabhängig von der Station. Füllung am Ende des Entladens (A3) | Logistikfluss mit fünf Abschnitten | Bestand nach Füllung gleich Kapazität, Auftragsdauer 17,0 |
| R20 | Ist der Stapler unterwegs, warten Aufträge in Eingangsreihenfolge | AUF 2 „Material“ | FIFO-Auftragsschlange, ein Stapler | Auftragsschlange | Bedienreihenfolge gleich Eingangsreihenfolge |
| R21 | Zentrallager unbegrenzt, Lager dürfen Variablen sein | AUF 2 „Vereinfachungen“ | Kein Bestand im Zentrallager | Variablen statt Lagerblöcken | entfällt |
| R22 | Markt nimmt je Typ höchstens 30 Fahrräder je Schicht ab | AUF 2 „Absatz“, DB 5 | Verkauft = min(produziert, 30) | Bewertung | 31. Fahrrad ändert den Schicht-DB nicht |

## Wirtschaftliche Bewertung

| Nr. | Regel | Fundstelle | Lesart | Modellelement | Test |
|---|---|---|---|---|---|
| R23 | HK je Fahrrad = (Material + Summe Bearbeitungszeiten × Maschinensatz) × 1,2 | AUF 3 | Maschinensatz 30 €/h = 0,50 €/min. Bearbeitungszeiten des einzelnen Fahrrads (A4) | Kostenrechnung am Fahrrad | Rechenbeispiel Citybike: 486 € bei 30 min |
| R24 | Schicht-DB = Σ (Preis − HK) × verkaufte Stückzahl − Personalkosten − Logistikkosten − Zusatzkosten | AUF 3 | Nur verkaufte Fahrräder tragen HK. Unfertige Fahrräder und Fahrräder über 30 gehen weder mit Erlös noch mit Kosten ein | Kostenarten und Schicht-DB | Handrechnung an einem festen Lauf |
| R25 | Personalkosten = Poolgröße × Stundensatz × 12 h | AUF 3, DB 4 | 60 €/h, unabhängig von der Auslastung. Ist: 6 × 60 × 12 = 4.320 € | Kostenart Personal | 4.320 € im Ist-Zustand |
| R26 | Logistikkosten = abgeschlossene Nachschubaufträge × Satz | AUF 3, DB 3, DB 4 | 20 € je Auftrag. Abgeschlossen heißt Stapler zurück am Parkplatz (A3) | Kostenart Logistik | Auftrag unterwegs bei t = 720 kostet nichts |
| R27 | Materialkosten und Preise | DB 4, DB 5 | M1 120, M2 180, M3 90, M4 150, M5 220, M6 140, M7 180, M8 400, M9 500, M10 3 € je Stück. Preise 800 / 1.200 / 2.000 € | Parameter | Materialsumme Citybike 390 €, Mountainbike 510 €, E-Bike 1.125 € |

## Maßnahmen im Soll-Prozess

| Nr. | Regel | Fundstelle | Lesart | Modellelement | Test |
|---|---|---|---|---|---|
| M1 | Zusätzliche Person an einer Station: Bearbeitungszeit −30 %, beide Personen aus dem Pool, Pauschale 900 € | AUF 4, DB 6 | Station bleibt bei einem Fahrrad zur Zeit, bindet zwei Personen. An mehreren Stationen möglich, je 900 € (A5) | Schalter je Station | Zeit × 0,7, zwei Personen gebunden, Kosten 900 € je Station |
| M2 | Zweiter Arbeitsplatz: zwei Fahrräder gleichzeitig mit voller Zeit, 4.500 € | AUF 4, DB 6 | Nur an einer Station, nicht S11. Zweite Person aus dem Pool, ein gemeinsamer Materialpuffer | Stationskapazität 2 an einer wählbaren Station | Eingabeprüfung lehnt S11 und zweite Station ab |
| M3 | Zweite Lackierkabine: wie M2 in S11, 9.000 € | AUF 4, DB 6 | Kapazität S11 gleich 2 | Schalter | Zwei Fahrräder gleichzeitig in S11 |
| M4 | Zweiter Gabelstapler, 2.500 € | AUF 4, DB 6 | Zwei Stapler bedienen dieselbe Auftragsschlange | Staplerzahl | Zwei Aufträge gleichzeitig unterwegs |
| M5 | Pufferlager 10 statt 5 Zyklen, Nachschub weiter bei 2 Zyklen, 1.200 € | AUF 4, DB 6 | Gilt für alle Stationen mit Material, Startbestand 10 Zyklen | Pufferkapazität | Füllung auf 10 Zyklen |
| M6 | WIP-Limit 3 bis 6 je SKU, kostenlos | AUF 4, DB 6 | Ein Wert für alle SKUs oder je SKU einzeln einstellbar | Parameter | Eingabeprüfung 3 bis 6 |
| M7 | Andere Priorisierung in S11, kostenlos | AUF 4, DB 6 | Mindestens zwei Regeln neben FIFO | Auswahlregel der Lackierschlange | Reihenfolge an einem konstruierten Fall |
| M8 | Poolgröße frei wählbar, jede Person kostet Stundensatz × 12 h | AUF 4 | Ganzzahl ab 1 | Parameter | Personalkosten gleich Pool × 720 € |

## Statistik und Validierung

| Nr. | Regel | Fundstelle | Lesart | Nachweis |
|---|---|---|---|---|
| V1 | Jede Aussage mit mindestens 30 Replikationen, Mittelwert und 95-%-Konfidenzintervall | AUF 5 | Unabhängige Läufe mit unterschiedlichen Zufallsstartwerten, t-Intervall | Auswertung erzwingt n ≥ 30 |
| V2 | Ist-Modell validiert, wenn mittlere Ausbringung je SKU höchstens 10 % neben 21,7 / 20,9 / 15,0 liegt | AUF 5, DB 1 | Zielwert intern 2 % | Verifikationslauf im Modell |
| V3 | Wahl der Verteilungen S3, S6, S10 begründen | AUF 5 | Sensitivität der Empfehlung gegen andere Wahl | `eingangsdaten/verteilungen.md` |
| V4 | Modell muss ohne Fehler starten | HIN | Start aus frisch entpacktem ZIP unter Windows | Starttest durch Kevin |
| V5 | Kommentarfunktion in den Blöcken nutzen | HIN | Jeder Block trägt eine Beschreibung | Strukturprüfung der Modelldatei |

## Liefergegenstände

| Nr. | Regel | Fundstelle |
|---|---|---|
| L1 | Diagramme zu Ausbringung und Durchlaufzeit je SKU, Auslastung von Stationen, Personal und Gabelstapler, Kostenarten, Schicht-DB | AUF 6 |
| L2 | 3D-Visualisierung, in der Logistik, Transport und Produktion erkennbar sind | AUF 6 |
| L3 | Szenarien: Ist (FIFO), zwei andere Priorisierungsregeln, Personal-Sweetspot für Ist und Soll, drei Investitionsszenarien, Sensitivitätsanalyse | AUF 6 |
| L4 | Präsentation 15 bis 20 Minuten: Modellaufbau, Veränderung des Schicht-DB in Euro mit Konfidenzintervall, Empfehlung, Kippbedingungen | AUF 6, HIN |
| L5 | KI-Einsatz im Modell und in der Abgabe kennzeichnen, Anfragen dokumentieren | AUF 6, HIN |
| L6 | Zwei Pflichtfolien am Ende: KI-Nutzung und Arbeitsteilung | HIN |
