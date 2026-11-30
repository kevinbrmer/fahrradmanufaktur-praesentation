# Paket 3 · Ist-Modell in AnyLogic · Stand 17.11.2026

Status: technisch abgeschlossen. Offen ist nur K2, also Kevins Start unter Windows.

## Ergebnis

`build_modell.py` erzeugt `Fahrradmanufaktur.alp` ausschließlich aus Blöcken der Process
Modeling Library (82 Blöcke, fünf Agententypen, vier Modulbereiche, jeder Block und Parameter
kommentiert). Strukturvorlagen sind Herstellerbeispiele der installierten PLE 8.9.10, ihre
Hashes stehen in `build/v006/build-report.json`.

Stationsmuster: `warte` (Queue) → `materialSperre` (Hold) → `belegePerson` (Seize) →
`bearbeitung` (Delay) → `gibPersonFrei` (Release) → `fahrtNach` (Delay). Die Sperre öffnet
erst, wenn Platz und Material reichen, danach wird eine Person angefordert (A10).
Logistik als eigener Fluss mit dem Agenten `Nachschubauftrag` und einem Gabelstapler-Pool.

Lieferung: `build/v006/lieferung/` und auf dem PC unter
`Gruppenprojekt-Fahrradmanufaktur\Modell-v001\` (Hashes zurückgelesen, identisch).

## Validierung (Ergebnisse `ergebnisse/paket3-v005/`)

| Prüfung | Ergebnis |
|---|---|
| K1, 400 native Replikationen | 21,688 ± 0,048 / 20,900 ± 0,034 / 14,975 ± 0,020 gegen 21,7 / 20,9 / 15,0, höchstens 0,17 % daneben |
| 29 Kennzahlen gegen 400 Python-Läufe | alle bestanden, größte Abweichung \|t\| = 2,03 (auslastung_S9) |
| Ereignisprotokolle (11 Läufe) | 0 Regelverstöße bei Bestand, WIP, FIFO, Wege- und Staplerzeiten, Untätigkeit |
| Zwillingslauf (11 Läufe) | Python-Referenz mit AnyLogics Ziehungen: alle Ereignisse und Kennzahlen identisch |
| Mutante WIP 4 | fällt durch (18 Größen rot, K1 21,10 / 20,73 / 15,63) |
| Absichtlich kaputte Fassung | kein Erfolg, javac zeigt genau den eingebauten Fehler |
| Kaltstart | `results.csv` bytegleich |
| Einzellauf gegen Replikation mit Startwert 1 | alle Kennzahlen gleich |
| Layoutänderung v005 → v006 | XML-Diff nur eine Beschriftungsposition, Ergebnis und Protokoll bytegleich |

Schwellen vorab festgelegt in `verify.py` (`KRITERIEN`): K1 intern 2 %, Vergleich bestanden bei
\|t\| ≤ 3,29 oder relativer Abweichung ≤ 0,5 %.

## Befund und Korrektur: Startwerte

v004 bestand zwar alle Kriterien, Stapler- und S11-Auslastung lagen aber mit \|t\| = 9,3 und 6,9
systematisch neben der Referenz. Logik und Verteilungen waren nachweislich gleich (Zwillingslauf,
eine Million Ziehungen je Verteilung über `com.anylogic.engine.Utilities`). Ursache:
`java.util.Random` liefert für die Startwerte 1 bis 400 als erste Zahl fast immer 0,731
(Varianz 0,0001 statt 0,083). Die Replikationen waren dadurch nicht unabhängig.
Korrektur: Das Modell mischt `startwert` mit SplitMix64 (`mischeStartwert`) und setzt damit den
Generator im Startcode. Danach größte Abweichung \|t\| = 2,03, Stapler und S11 bei −0,8.
Das gilt für alle späteren Experimente in AnyLogic.

## Lauf und Diagnose

- Läufe: `python3 gruppenprojekt/proben/lauf.py <alp> <Simulation|Replikationen> <label> <ordner>`,
  höchstens 185 Replikationen je Lauf (rund 31 s).
- Prüfung: `python3 -m gruppenprojekt.modell.verify <bericht.json> --laeufe <ordner@start@anzahl> … --protokolle …`
- Compilerfehler: `gruppenprojekt/modell/javac_diagnose.sh <laufordner>` (vor dem Löschen von `home/`).
- Ein Lauf (`laeufe5/run-pvprot1-10-…`) scheiterte an der bekannten
  `ConcurrentModificationException` der Entwicklungsumgebung aus P1, ohne Ergebnisdatei.
  Die Wiederholung mit derselben Datei lief durch.
- Tests: `python3 -m pytest -q gruppenprojekt/eingangsdaten/tests gruppenprojekt/referenz/tests gruppenprojekt/modell/tests`
  → 103 grün. Ein pauschales `pytest gruppenprojekt` sammelt die archivierten Mutanten unter
  `referenz/ergebnisse/gegenproben-v001` ein und bricht ab.
- Die `home/`-Ordner aller 27 Läufe sind nach der Prüfung gelöscht (2,7 GB), Belege bleiben.

## Ordner

- `build/v001`–`v006`: Bauschritte. v005 ist die validierte Fassung, v006 die Lieferung.
- `laeufe` (v001), `laeufe3` (v003), `laeufe4` (v004, Startwertbefund), `laeufe5` (v005), `laeufe6` (v006).
- `ergebnisse/paket3-v001`, `paket3-v004`: Vorläufe. Maßgeblich ist `paket3-v005`.

## Offen

- K2: Kevin öffnet `Modell-v001` unter Windows und vergleicht mit den Zahlen im LIESMICH.
- P3: Sichtprüfung der Blockkommentare in der Oberfläche.
- Paket 4 baut darauf auf (Startbildschirm, Maßnahmen, Experimente).
