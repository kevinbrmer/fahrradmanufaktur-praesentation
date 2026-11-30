# U04 · Suchweg der Empfehlung als Experiment Kombinationssuche

Stand 30.11.2026, Modell-v015 (Build v030). Neues Experiment, die bisherigen Experimente und die Fachlogik sind unverändert.

## Anlass

Die Empfehlung (Pool 7, Absatzgrenze, Zusatzperson S11, Puffer 10, WIP 6/3/5) stammt aus einer dreistufigen Suche über alle 28.672 Kombinationen. Diese Suche lief bisher nur in der Python-Referenz. Im Modell war nur das Ergebnis sichtbar, nicht der Weg dorthin. Wer das Modell öffnet, auch der Prüfer, soll den Suchweg sehen und selbst nachrechnen können.

## Was sich geändert hat

- Neues Experiment `Kombinationssuche` neben Simulation, Massnahmenvergleich, Personalvergleich, Sollkonzept und Sensitivitaet. Ein Start rechnet drei Stufen nacheinander:
  1. Raster: 28.672 Kombinationen × 30 Schichten (Startwerte 1–30).
  2. Nachbewertung: Ist und die 25 besten aus Stufe 1 × 100 Schichten (Startwerte 1001–1100). Die beste ist die Empfehlung.
  3. Gegenprobe: Empfehlung und ihre 33 Einzeländerungen × 100 Schichten (Startwerte 2001–2100).
- Stufe 2 und 3 bestimmt der Java-Code des Experiments aus der Stufe davor. Es gibt keine fest hinterlegte Kandidatenliste.
- Vor dem Start zeigt das Fenster das gespeicherte Ergebnis unseres AnyLogic-Laufs (Tabelle und Fazit je Stufe), dazu eine Warnung zur Laufzeit und einen Fortschrittszähler. Nach einem eigenen Lauf ersetzt das neue Ergebnis jede Stufe, sobald sie fertig ist.
- Der Startbildschirm verweist auf die Kombinationssuche.
- Die Kombination wird aus der Laufnummer abgeleitet (Stellenwertsystem in der Reihenfolge der Python-Suche). 28.672 Literale hätten die 64-KB-Grenze einer Java-Methode gesprengt.

## Entscheidung im Verlauf

Zuerst gebaut waren drei getrennte Experimente (Suche1_Raster, Suche2_Nachbewertung, Suche3_Nachbarn), Stufe 2 mit der Top-25-Liste aus Python. Verworfen, weil der Suchweg damit nicht vollständig aus AnyLogic kam und drei Einträge die Experimentliste unübersichtlich machen. Ersetzt durch ein Experiment, das alle Stufen selbst rechnet.

## Gespeichertes Ergebnis (AnyLogic, 30.11.2026)

| Stufe | Ergebnis |
|---|---|
| 1 | Beste Kombination 32.567 € je Schicht, Ist-Zustand 22.623 € auf Rang 5.426 von 28.672 |
| 2 | Empfehlung 32.530 ± 48 €, Ist 22.689 ± 45 €, Vorteil gepaart +9.841 ± 72 € |
| 3 | Alle 33 Einzeländerungen gesichert schlechter, am knappsten WIP E-Bike 4 (−141 ± 79 €) |

Stufe 1 wurde auf dem Server in 32 Blöcken gerechnet (`nachtlauf_raster.py`), Stufe 2 und 3 danach mit dem Experiment selbst auf Grundlage der Summen aus Stufe 1 (`suche_auswerten.py`). Summierte Rechenzeit rund 3,7 Stunden, dieser Wert steht in der Warnung.

## Prüfung

- Stufe 1 des Experiments rechnet zeilengleich mit dem Nachtlauf (3.457 Läufe verglichen).
- Dieselbe Empfehlung wie die Python-Referenz. Von den 25 besten aus Stufe 1 stimmen 22 überein, die drei übrigen liegen in beiden Rechnungen knapp an Rang 25. AnyLogic und Python ziehen verschiedene Zufallszahlen, deshalb ist der Vergleich statistisch, nicht zeilengenau.
- Der Ist-Wert aus Stufe 1 (22.623 €, Startwerte 1–30) ist identisch mit dem Ist im Experiment Sollkonzept.
- Bisherige Experimente byte-gleich mit Modell-v014 (Serie `serie30.sh`).
- 231 Tests bestanden. Die neuen Tests schlugen gegen Modell-v014 fehl.

## Zurück

Git-Tag `modell-v014`, Desktop-Ordner Modell-v014.
