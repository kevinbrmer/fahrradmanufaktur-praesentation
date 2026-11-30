# N01 · Laufende Auslastung der Stationen korrigiert

Nachbearbeitung nach Modell-v009. Neuer Modellstand: Modell-v010 (Build v024). Katalog: Entscheidung #45.

## Kurz gesagt

Während der Schicht zeigte das Modell an einigen Stationen Auslastungen über 100 %, zum Beispiel 170 % oder 400 % im Rahmenbau. Das war ein Rechenfehler in der Anzeige, keine echte Überlastung. Jetzt zählt die Anzeige nur die Minuten, die eine Station bis zum aktuellen Zeitpunkt wirklich gearbeitet hat. Der Produktionsablauf und alle Ergebnisse am Schichtende bleiben gleich.

## Wie es dazu kam

| Schritt | Wer | Beleg |
|---|---|---|
| Fehler bemerkt | Kevin, beim Anschauen der laufenden Simulation | Sitzungsverlauf `20261117_175713_b89fd6`, Nachricht 1699204 (29.11.2026): „Wenn die Simulation startet, haben teilweise die Stationen Rahmenbau […] am Start eine über 100-prozentige Auslastung: teilweise 170 %, teilweise 400 %. Soll das so sein? […] Muss man das behandeln oder ist das einfach der theoretischen Gegebenheit der Simulation geschuldet?“ |
| Ursache gefunden | KI (Hermes) | Nachricht 1699461: Die ganze Bearbeitungsdauer wird schon beim Start gezählt, aber durch die erst vergangene Zeit geteilt. |
| Nachfrage | Kevin | Nachricht 1699468: „Okay was wäre ein Vorschlag, das zu korrigieren? Oder kann man es so lassen und es einfach erklären dann?“ |
| Vorschlag | KI (Hermes) | Nachricht 1699471: nur tatsächlich belegte Minuten zählen, bei zwei Plätzen beide berücksichtigen, nicht bei 100 % abschneiden, Schichtende muss gleich bleiben. Alternative: für die Präsentation unverändert lassen und erklären. |
| Entscheidung | Kevin | Diese Sitzung, Nachricht 1718627 (30.11.2026): „Ich will, dass du zunächst die Auslastung änderst, beziehungsweise den Fehler, den wir gesehen haben, jetzt im Modell korrigierst“ und „Das ist ja eine bewusste Nachbearbeitung.“ |
| Umsetzung und Prüfung | KI (Hermes) | Diese Datei, Generator-Änderung und Prüfläufe unten |

Nicht belegt ist, ob andere Gruppenmitglieder den Fehler ebenfalls bemerkt oder diskutiert haben. Wer das getan hat, bitte mit Datum ergänzen.

## Vorher: wie gerechnet wurde (Modell-v009)

Beim Start einer Bearbeitung schrieb das Modell die gesamte gezogene Bearbeitungszeit sofort auf den Zähler `stationBelegtMin`. Die Anzeige teilte diesen Zähler durch die bisher vergangene Zeit:

> Anzeige = gebuchte Minuten / (Plätze × vergangene Minuten)

Beispiel: Eine Station beginnt in Minute 0 eine Bearbeitung von 20 Minuten. In Minute 5 zeigt die Anzeige 20 / 5 = 400 %. Tatsächlich hat die Station erst 5 Minuten gearbeitet, das sind 100 %.

Am Schichtende stimmte der Wert, weil dann alle Bearbeitungen abgeschlossen oder bei Minute 720 abgeschnitten sind. Darum waren die Ergebniszahlen der Präsentation nie betroffen. Ganz früh im Projekt gab es eine Fassung, die die Anzeige zusätzlich bei 100 % abschnitt. Das hätte den Fehler nur versteckt.

## Erwogene Möglichkeiten

| Möglichkeit | Bewertung |
|---|---|
| Unverändert lassen und im Vortrag erklären | Für einen Termin vertretbar, aber die Beschriftung „Auslastung bisher“ wäre weiter falsch. Verworfen, weil Kevin die Korrektur beauftragt hat. |
| Anzeige bei 100 % abschneiden | Versteckt den Fehler. Zwischen 0 und 100 % blieben die Werte trotzdem zu hoch, zum Beispiel 80 % statt 40 %. Verworfen. |
| AnyLogic-eigene Statistik der Prozessblöcke verwenden | Wäre möglich, misst aber etwas anderes als unsere Schichtkennzahl (z. B. ohne Abschneiden bei Minute 720) und hätte zwei Definitionen nebeneinander erzeugt. Verworfen. |
| Nur tatsächlich gearbeitete Minuten zählen (gewählt) | Abgeschlossene Bearbeitungen voll, laufende Bearbeitungen nur von ihrem Start bis jetzt. Geteilt durch Plätze der Station × vergangene Zeit. Bei Minute 720 identisch mit der bisherigen Schichtkennzahl. |

## Nachher: wie jetzt gerechnet wird (Modell-v010)

> Auslastung bisher = (Minuten abgeschlossener Bearbeitungen + Minuten laufender Bearbeitungen bis jetzt) / (Plätze × vergangene Minuten)

Im Modell, Agent `Main`, zusätzlicher Java-Code:

- Neue Felder `stationFertigMin` und `laufendStartSumme`, neue Variable `tBeginn` im Agenten `Fahrrad`.
- `beginnen(s)` merkt sich den Beginn der Bearbeitung (`f.tBeginn`).
- `arbeitsende(f, s)` bucht die tatsächliche Dauer auf `stationFertigMin`.
- `auslastungBisher(s)` rechnet daraus den laufenden Wert. Die laufenden Bearbeitungen ergeben sich als `inBearbeitung[s] × jetzt − Summe der Startzeiten`. Dafür ist keine Liste nötig.

Halle (Text unter jeder Station), Diagramm „Auslastung der Stationen“ und die Lackiererei-Anzeige im Flussdiagramm nutzen jetzt alle dieselbe Funktion. Die Schichtkennzahl `stationBelegtMin` und die Ergebnisspalten `auslastung_S1` … `auslastung_S11` bleiben unverändert. Die Personal- und Stapleranzeigen verwenden die AnyLogic-Statistik der Ressourcen und waren nicht betroffen.

Fundstellen im Generator: `gruppenprojekt/modell/build_modell.py` (Felder, `beginnen`, `arbeitsende`, Variable `tBeginn`, Lackiererei-Text) und `gruppenprojekt/modell/halle.py` (`auslastungBisher`, Diagrammtitel).

## Ändert das etwas an der Modellierung oder an den Ergebnissen?

Nein. Die Korrektur liest nur Zustände und löst kein Ereignis aus. Belegt durch den Vergleich der Prüffassung v024 mit v023, gleiche Startwerte:

| Experiment | Zeilen | Ergebnis |
|---|---:|---|
| Einzelschicht Startwert 1, mit Ereignisprotokoll | 1 | Kennzahlen und Ereignisprotokoll bytegleich |
| Sollkonzept | 450 | gleich |
| Sensitivität | 600 | gleich |
| Maßnahmenvergleich | 330 | gleich |
| Personalvergleich | 210 | gleich |
| absichtlich fehlerhafte Fassung | – | scheitert weiterhin wie vorgesehen |

Quelle: `gruppenprojekt/modell/ergebnisse/n01-v024/vergleich-v023.json`. Die Präsentationszahlen müssen also nicht neu gerechnet werden. Folie 05 zeigt die Werte am Schichtende, die sich nicht ändern.

Was sich sichtbar ändert: Während der Schicht zeigen die Stationen niedrigere und realistische Werte. Kurz nach dem Start stehen beschäftigte Stationen bei 100 %, nicht mehr bei 170 % oder 400 %. Zwischen zwei Ereignissen kann die Anzeige jetzt auch wieder sinken, wenn eine Station wartet.

## Wie geprüft wurde

1. Prüfer geschrieben (`gruppenprojekt/modell/pruefe_live_auslastung.py`). Er rechnet die Auslastung unabhängig aus den Start- und Endzeiten im Ereignisprotokoll nach und vergleicht mit dem Wert des Modells. Seine vier Tests (`tests/test_pruefe_live_auslastung.py`) erkennen die alte Rechnung, eine fehlende Platzzahl und ein leeres Protokoll.
2. Vor der Korrektur, Modell v009 mit Messpunkten: 532 Messpunkte, davon 271 falsch, höchster Wert 210 % an S4 in Minute 8. Der Prüfer schlug also wie erwartet an (`laeufe24-rot`).
3. Nach der Korrektur nativ in AnyLogic gerechnet, drei Szenarien:
   - Ist, Startwert 1: 532 Messpunkte, 0 Fehler, höchster Wert 100 %.
   - „kombi“ mit zweitem Arbeitsplatz S9, zweiter Lackierkabine und allen Maßnahmen: 954 Messpunkte, 0 Fehler. Der zweite Platz wird im Nenner korrekt berücksichtigt.
   - „engpass“ mit Pool 3 und Doppelbesetzungen: 424 Messpunkte, 0 Fehler.
   
   In allen drei Fällen stimmt die Kennzahl am Schichtende mit der Nachrechnung aus dem Protokoll überein.
4. Alle 217 Python-Tests des Projekts sind grün.
5. Die Lieferfassung v010 startet in AnyLogic und zeigt den Startbildschirm.

Nicht geprüft: das Aussehen in AnyLogic unter Windows und die 3D-Ansicht. Das bleibt bei der Gruppe. Die Messpunkte im Protokoll gibt es nur in der internen Prüffassung, nicht in der Lieferfassung.
