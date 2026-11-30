# Paket 2 · Python-Referenzsimulation

Stand: 17.11.2026. Fertig gebaut und ausgeführt. Dies sind Python-Ergebnisse, keine
AnyLogic-Ergebnisse und noch keine Abgabeempfehlung.

## Zweck und Startpunkt

Die Referenz bildet die Fachregeln unabhängig von AnyLogic ab. Paket 3 baut das native Modell
und vergleicht dessen Ausgaben mit dieser Referenz. Die Vorprüfung unter `spikes/` bleibt
unverändert, sie ist kein Liefermodell.

Aus dem Projektverzeichnis starten:

```
python3 -m pytest -q gruppenprojekt/eingangsdaten/tests gruppenprojekt/referenz/tests
python3 -m gruppenprojekt.referenz.auswertung <neuer-ausgabeordner>
python3 -m gruppenprojekt.referenz.gegenproben <neuer-gegenprobenordner>
```

Die Auswertung schreibt ausschließlich in neue Verzeichnisse. Kein Überschreiben und keine
Löschung. Python nutzt `heapq` für die Ereignisliste und `random` für Zufallszahlen. SciPy wird
nur für das t-Konfidenzintervall gebraucht. NumPy wird über Paket 1 importiert.

## Enthalten

- Drei Routen, elf Stationen, WIP-Limit von 3 bis 6 je Typ und 720 echte Minuten je Schicht.
- Gemeinsamer Personalpool, Stations- und Materialreservierung vor Personalbelegung,
  Entnahme erst bei Arbeitsbeginn, Personal nur während der Bearbeitung gebunden.
- Materialbedarf in Stücken einschließlich 15 Kabeln an S10. Nachschub FIFO, Füllung nach
  12 Minuten, Abschluss nach 17 Minuten. Eine Bestellung bleibt bis zur Rückkehr offen.
- Alle acht Maßnahmen des Regelkatalogs. Zweiter Arbeitsplatz nur S1 bis S10, zweite
  Lackierkabine separat, Zusatzperson mit zwei gebundenen Personen und Faktor 0,7.
- Lackprioritäten FIFO, kürzeste Zeit, erwarteter Deckungsbeitrag je Lackierminute und eine
  absatzbewusste Variante. Die letzte zählt bereits begonnene Lackierungen gegen die
  Absatzgrenze, nicht erst eingegangene Fertigprodukte. Gleichstände bleiben FIFO.
- Alternativen für S3/S6 sowie empirische und konstante S10-Zeit zur späteren Sensitivität.
- Alle Kostenarten. Nur die ersten 30 im Fertigwarenlager eingegangenen Fahrräder je Typ
  tragen Erlös und ihre tatsächlichen Herstellkosten. Angefangene Nachschubfahrten kosten
  noch nichts. Personal kostet immer die gesamte Schicht.
- Einzelwerte, Ausbringung, Durchlaufzeiten und Auslastungen. Angebrochene Bearbeitungen und
  Fahrten werden für die Auslastung nur bis Minute 720 gezählt.
- Optional vollständiges Ereignisprotokoll zur unabhängigen Nachrechnung.

## Validierung gegen das Datenblatt

400 unabhängige Replikationen, Zufallsstartwerte 1 bis 400. 95-%-Konfidenzintervalle mit der
t-Verteilung. Sie beschreiben die Genauigkeit des geschätzten Mittelwerts, nicht die Streuung
einer einzelnen Schicht.

| Typ | Datenblatt | Referenz, Mittel | 95-%-Intervall | Abweichung |
|---|---:|---:|---:|---:|
| Citybike | 21,7 | 21,695 | 21,649–21,741 | −0,02 % |
| Mountainbike | 20,9 | 20,875 | 20,836–20,914 | −0,12 % |
| E-Bike | 15,0 | 14,985 | 14,964–15,006 | −0,10 % |

Damit ist das interne 2-%-Ziel erfüllt. Das ersetzt nicht den nativen AnyLogic-Nachweis.

Weitere Ist-Kennzahlen:

- Lackiererei: 96,80 % Auslastung.
- Personal: 60,17 % Auslastung.
- Stapler: 97,80 % Auslastung, 41 abgeschlossene Aufträge je Schicht in allen 400 Läufen.
- Schicht-Deckungsbeitrag: 22.630,17 €, 95-%-Intervall 22.603,46–22.656,89 €.

Wichtig: Der Stapler ist ebenfalls fast voll ausgelastet. Hohe Auslastung allein beweist aber
keinen Durchsatzengpass. Ein zweiter Stapler erhöht hier die Ausbringung kaum. Das spricht
für die Lackiererei als bindenden Engpass. Die native Gegenprüfung steht noch aus.

## Maßnahmen technisch durchgerechnet

Jede Zeile umfasst 400 Läufe. Diese Tabelle ist ein Funktions- und Plausibilitätscheck, keine
fertige Optimierung. Kombinationen, Personal-Sweetspot und Kippbedingungen folgen in Paket 5.

| Variante | City | MTB | E-Bike | Schicht-DB, Mittel |
|---|---:|---:|---:|---:|
| Ist, FIFO | 21,695 | 20,875 | 14,985 | 22.630,17 € |
| Kürzeste Lackzeit | 36,657 | 28,015 | 0,870 | 20.662,04 € |
| DB je Lackierminute | 1,435 | 34,252 | 16,148 | 22.141,44 € |
| Absatzbewusste Priorisierung | 4,973 | 30,567 | 16,930 | 23.729,57 € |
| Zusatzperson Lack | 24,758 | 23,302 | 18,860 | 26.572,39 € |
| Zweiter Arbeitsplatz S8 | 21,663 | 20,892 | 14,990 | 18.133,05 € |
| Zweite Kabine | 24,858 | 23,133 | 18,805 | 18.232,19 € |
| Zweiter Stapler | 21,845 | 21,062 | 14,953 | 19.833,60 € |
| Puffer 10 | 21,845 | 21,062 | 14,953 | 21.998,20 € |
| WIP 6 | 20,477 | 19,832 | 16,060 | 22.314,29 € |
| Personalpool 4 | 21,148 | 20,375 | 14,815 | 23.511,85 € |
| S3/S6 exponentiell | 21,705 | 20,445 | 15,102 | 22.462,88 € |
| S10 empirisch | 21,703 | 20,890 | 15,000 | 22.649,77 € |

Einzelne Prioritäten lassen andere Typen fast verhungern und produzieren über die Absatzgrenze.
Die überzähligen Fahrräder werden gemäß Aufgabenformel nicht wirtschaftlich bewertet.
Solche Regeln werden deshalb nicht schon wegen höherer Stückzahlen empfohlen.

## Tests und Gegenproben

78 Tests grün, davon 41 neue Referenztests und 37 Eingangsdatenprüfungen.

Die Tests rekonstruieren aus dem Ereignisprotokoll Bestände, Personenbelegung, Stationsbelegung,
WIP, Routen, Wegezeiten, FIFO-Nachschub und offene Aufträge unabhängig von den Ergebniszählern.
Zehn Maßnahmenkombinationen werden so durchgespielt. Zusätzlich gibt es Handrechnungen und
Schichtgrenzfälle, etwa Ankunft exakt bei Minute 720 zählt, bei 721 nicht.

Sechs fachliche Mutationen werden durch echte Testfehler erkannt, nicht durch Importfehler:

1. Absatzgrenze aufgehoben.
2. Gemeinkostenfaktor entfernt.
3. WIP-Grenze ignoriert und immer 6 zugelassen.
4. Materialentnahme entfernt.
5. Zusatzperson halbiert Bearbeitungszeit statt Faktor 0,7.
6. Unabgeschlossener Nachschubauftrag verursacht bereits Kosten.

Entwicklung: Zuerst Kostenhandrechnung rot wegen fehlendem Modul, danach grün. Der
Prozesstest war rot wegen fehlender Simulation. Parameterprüfung, Priorisierung und
Verteilungsalternativen waren vor der Ergänzung rot. Die unabhängige Protokollnachrechnung
fand eine falsche Protokollreihenfolge: Bestellung wurde vor der auslösenden Materialentnahme
protokolliert. Die Ereignisfolge im Protokoll ist korrigiert, Tests jetzt grün.
Zwei fehlerhafte Testannahmen wurden korrigiert: Das erste Citybike braucht bei vollem Pool
zusätzliche Wartezeit, deshalb isoliert die 43-Minuten-Handrechnung nun die Route mit großem
Pool. Die t-Intervall-Handrechnung verwendet jetzt direkt den Tabellenwert und die bekannte
Varianz, statt einer falsch vorab ausgerechneten Dezimalzahl.

## Unabhängiges Review und Modellzuordnung

Ein statisches Review von Spezifikation und Codequalität wurde ausgeführt, ohne gemeldeten
Logikfehler. Der Reviewer hat keine Tests selbst ausgeführt. Seine Antwort ist kein zusätzlicher
Laufnachweis.

Der gewünschte direkte Sonnet-Aufruf scheiterte mit „No Anthropic credentials found“.
Der anschließende Cursor-Aufruf war als `claude-sonnet-5-5` angefordert, die zurückgelesene
Session `20261117_171917_36bd76` nennt aber `gpt-6.1-sol` / `openai-codex`.
Daher ausdrücklich kein belegtes Sonnet-Review. Die Antwort liegt in
`review-antwort-cursor-v001.txt`, die eingebetteten Quelltexte in `review-anfrage-v001.txt`.
Die globale Modellkonfiguration wurde nicht verändert.

## Belegpfade

- `ergebnisse/paket2-v001/`: 13 Szenarien × 400 = 5.200 Schichten, je Einzelwerte und Auswertung.
- `ergebnisse/paket2-v001/manifest.json`: SHA-256 der verwendeten Quellen.
- `ergebnisse/gegenproben-v001/`: sechs erhaltene Mutanten mit Prüfprotokollen und Ergebnis-JSON.
- `tests/`: wiederholbare Verhaltensprüfungen.

## Noch nicht fertig

Das native Produktionsmodell der Fahrradmanufaktur ist noch nicht gebaut. Die 12-Stunden-Proben
und die Verteilungsprobe aus Paket 0/1 sind nicht dieses Modell. Nächster Meilenstein ist
Paket 3 mit mindestens 30 nativen Replikationen und anschließendem Windows-Starttest durch Kevin.
Marke, 3D-Clips, Präsentation und finale KI-Dokumentation bleiben nachgelagerte Pakete.
