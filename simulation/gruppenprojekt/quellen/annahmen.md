# Annahmen der Gruppe

Stand: 2026-11-17. Hier steht alles, was die Aufgabe offen lässt und was wir deshalb selbst
festlegen. Jede Annahme nennt die Lücke, die Festlegung, die Begründung und wie stark sie das
Ergebnis bewegt. Die Wirkung stammt bisher aus der Python-Vorprüfung
(`spikes/fahrradmanufaktur-vorpruefung/ergebnis-2026-11-17.txt`, 400 Replikationen je Variante),
nicht aus AnyLogic. Sie wird mit der Referenz-DES (Paket 2) und im Modell (Paket 5) nachgezogen.

Status: „vorläufig“ heißt, die Festlegung gilt für den Bau, ist aber noch nicht mit den Tests
aus Paket 1 und 2 belegt.

| Nr. | Lücke in der Aufgabe | Festlegung | Begründung | Wirkung auf die Ausbringung | Status |
|---|---|---|---|---|---|
| A1 | S3 und S6: nur Mittelwert 6,0 und 8,0 Minuten | Dreiecksverteilung nach dem Muster der übrigen Stationen: 0,8 / 0,95 / 1,25 × Mittelwert, also S3 4,8/5,7/7,5 und S6 6,4/7,6/10,0 | Sechs der sieben Linienstationen mit Dreiecksverteilung folgen diesem Muster (S1, S2, S4, S5, S7, S9, gerundet auf eine Nachkommastelle). S8 weicht ab (0,7 / 0,9 / 1,4), S11 streut ±10 %. Der Mittelwert bleibt exakt 6,0 und 8,0 | Noch nicht gemessen. Alternativen (gleichverteilt, Erlang, exponentiell, konstant) in der Sensitivität | festgelegt (`eingangsdaten/verteilungen.md`), Wirkung offen bis Paket 5 |
| A2 | S10: Verteilung aus 50 Messwerten | Verschobene Gamma-Verteilung, `gamma(3.5213, 1.5019, 13.7413)` | Einziger von sieben Kandidaten, den KS, Anderson-Darling (beide mit parametrischem Bootstrap) und Chi-Quadrat auf dem 5-%-Niveau nicht ablehnen. Untergrenze 13,7 min als Mindestdauer plausibel. Oberer Rand wird unterschätzt (3,7 % statt 6 % über 25 min) | Ziehen aus der Messreihe und konstanter Mittelwert liefern in der Vorprüfung dieselbe Ausbringung. Empirische Verteilung als Sensitivität | festgelegt (`eingangsdaten/verteilungen.md`) |
| A3 | Bis 23.11.2026 nur 17 Stapler-Minuten bekannt. Seit DB Folie 3 vorgegeben: 5 Fahrt, 1 Beladen, 5 Fahrt, 1 Entladen, 5 Rückfahrt. Offen bleibt nur: Auffüllen zu Beginn oder am Ende des Entladens, und wann ist ein Auftrag abgeschlossen? | Auffüllung am Ende des Entladens (Minute 12). Abgeschlossen ist der Auftrag, wenn der Stapler wieder am Parkplatz steht | Folie 3: „Beim Entladen wird das Pufferlager wieder vollständig aufgefüllt“. Am Ende ist die Ware abgeladen. Unsere frühere Festlegung (5/7/5, Füllung Minute 12) war damit inhaltlich gleich | Auffüllen in Minute 11 statt 12, 400 Schichten gepaart: Ist +17 ± 21 €, Empfehlung −1 ± 7 € Schicht-DB, kein gesicherter Unterschied (`referenz/folie3_fuellzeitpunkt.py`) | durch DB Folie 3 bestätigt |
| A4 | HK: Rechenbeispiel nutzt mittlere Bearbeitungszeiten, die Formel nennt „Summe der Bearbeitungszeiten“ | Jedes Fahrrad trägt seine tatsächlich simulierten Bearbeitungszeiten | Entspricht der Formel und macht die Wirkung der zusätzlichen Person auf die Maschinenkosten sichtbar | Keine Wirkung auf die Ausbringung. Schicht-DB ändert sich gegenüber Mittelwerten nur um Zufallsschwankung | vorläufig |
| A5 | „Zusätzliche Person an einer Station“: an mehreren Stationen zugleich erlaubt? | Ja, je Station 900 €. Der zweite Arbeitsplatz dagegen nur an einer Station und nicht in S11 | Nur beim zweiten Arbeitsplatz steht die Einschränkung ausdrücklich im Text | Nur Soll-Szenarien | vorläufig |
| A6 | Wechselt Personal mit Zeitverlust zwischen Stationen? | Nein, Wechsel ohne Zeitverbrauch | „Eine Person ist nur während der Bearbeitung an eine Station gebunden“ | Keine | vorläufig |
| A7 | Kein Ankunftsprozess genannt | Rahmen sind unbegrenzt vorhanden. Sobald je SKU weniger als das WIP-Limit im Prozess ist, startet sofort ein neues Fahrrad an der ersten Station | Einzige Lesart, bei der das WIP-Limit die Linie steuert. Sie trifft die Kontrollzahlen auf 0,1 % | Grundlage der Validierung | belegt durch Vorprüfung |
| A8 | Ab wann zählt ein Fahrrad nicht mehr zum WIP? | Mit Ankunft im Fertigwarenlager, also nach der letzten Wegezeit | „Unfertig“ endet dort, wo gezählt wird | Freigabe schon am Ende der letzten Station: Unterschied unter 0,1 % | vorläufig |
| A9 | Zeitpunkt der Bestandsprüfung | Material wird bei Bearbeitungsbeginn entnommen. Direkt danach: Bestand ≤ 2 Zyklen und kein offener Auftrag → Bestellung | „Reicht der Bestand nur noch für 2 Zyklen, bestellt die Station“ | Bestandteil der Basisvariante | vorläufig |
| A10 | Reihenfolge von Material und Person | Eine Station fordert erst dann eine Person an, wenn Platz frei und Material vorhanden ist | Sonst würde eine Person an einer Station ohne Material blockiert, obwohl sie laut Aufgabe nur während der Bearbeitung gebunden ist | Im Ist-Zustand keine (Personal zu 60 % ausgelastet). Wichtig beim Personal-Sweetspot | vorläufig |
| A11 | Welche Station bekommt eine frei werdende Person? | Reihenfolge der Anforderung (FIFO) | Einfachste Regel ohne Bevorzugung, entspricht dem Standard des Ressourcenpools | Erst bei knappem Personal spürbar. Alternative „Lackiererei zuerst“ als Szenario möglich | vorläufig |
| A12 | Kapazität der Schienen | Unbegrenzt, Fahrräder behindern sich nicht | Aufgabe nennt nur Wegezeiten | Keine | vorläufig |

## Was keine Annahme ist

Alle Zahlen für Ist-Modell und Maßnahmen stehen im Datenblatt oder in der Aufgabenstellung
(siehe `regelkatalog.md`). Folie 3 von 7 (Logistikzeiten des Staplers) kam am 23.11.2026 nach. Sie bestätigt A3, siehe dort.
