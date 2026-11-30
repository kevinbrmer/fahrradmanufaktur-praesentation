# Paket 4 · Maßnahmen, Startbildschirm, Experimente · Stand

Stand 2026-11-17. Technisch abgeschlossen. Offen ist Kevins Start unter Windows (K2, ergänzt).

## Ergebnis

Ein einziges Modell für Ist und alle Maßnahmen. Jede Maßnahme M1–M8 ist ein Parameter von
`Main`, Standard ist das Ist. Bei gleichem Startwert rechnet das Ist exakt dieselbe Schicht wie
Paket 3 (Einzellauf über den Startbildschirm bytegleich mit v006 in allen Kennzahlen).

- Lieferung: `build/v011/lieferung/` → Desktop `Gruppenprojekt-Fahrradmanufaktur\Modell-v002\`
  (SHA-256 geprüft). Modell-v001 bleibt unverändert.
- Experimente: `Simulation` (Startbildschirm mit Eingabeprüfung und Voreinstellungen),
  `Massnahmenvergleich` (11 Voreinstellungen × 30 Schichten), `Personalvergleich` (Pool 2–8 × 30).
- Vergleich mit gemeinsamen Zufallszahlen: Jede Variante läuft mit Startwerten 1–30. Der
  Unterschied zum Ist wird je Startwert gepaart gebildet. Das verkleinert das Intervall der
  Differenz deutlich (zweiter Arbeitsplatz S8: ±42 € statt rund ±150 €).

## Modelländerung gegenüber Paket 3

- Stationsmuster jetzt `warte (Wait) → belegePerson (Seize, Menge bedarf[s]) → bearbeitung →
  gibPersonFrei → fahrtNach`. Die Hold-Sperre entfällt. Die Zuteilung rechnet das Modell selbst
  wie die Referenz: Platz und Material reservieren, Anfrage in eine Schlange, Personal in
  Anforderungsreihenfolge ohne Überholen (auch bei zwei Personen, M1), dann wählt `beginnen()`
  das Fahrrad (an S11 nach `regel`) und gibt es aus dem Wait-Block frei. Der Seize-Block findet
  die Personen dann immer frei vor und dient Animation und Engine-Auslastung.
- Eingabeprüfung zweimal: im Startbildschirm vor `run()` und in `startSchicht()` (Ausnahme bei
  ungültigen Parametern, schützt auch Experimente).
- Kostenart „Maßnahmen“ = `massnahmenKosten(...)` aus DB Folie 6 (Beträge aus `daten.py`).

## Prüfung (`ergebnisse/paket4-v011/massnahmen-validierung.json`)

| Prüfung | Ergebnis |
|---|---|
| 13 Szenarien (11 Voreinstellungen + `kombi` + `engpass`), je 5 Protokolle | 0 Regelverstöße, Zwillingslauf identisch |
| Szenariospalten und Maßnahmenkosten je Ergebniszeile | alle richtig |
| Startbildschirm-Weg (`einzel:3:kombi`) gegen Experiment-Weg | gleiche Schicht |
| Maßnahmenvergleich 330 Läufe gegen je 100 Python-Läufe | max \|t\| = 2,06 (Grenze 3,5, Bonferroni) |
| Personalvergleich 210 Läufe gegen je 100 Python-Läufe | max \|t\| = 1,84 |
| Prüfung gegen falsches Szenario (Absatz als DB-Regel, Engpass als Kombi) | rot, 181 bzw. 4.702 Befunde |
| Absichtlich kaputte Fassung | kein Erfolg |
| Tests `eingangsdaten`, `referenz`, `modell` | 145 grün |

## Befunde unterwegs

- v007: Zwei `AdditionalClassCode` im Experiment Simulation, AnyLogic las nur das erste.
  `structure()` meldet doppelte Code-Elemente jetzt, Test dazu.
- v009: `"\n"` im Python-Generator wurde zum echten Zeilenumbruch im Java-Literal. Test
  `test_kein_java_stringliteral_ueber_zeilenende` (rot gegen v009 belegt).
- Die Web-Oberfläche rendert „Monospaced“ nicht als Festbreitenschrift. Tabellen daher als
  getrennte Textspalten.
- Der Runner erlaubt höchstens 90 s. 330 Läufe brauchen 34 s.
- `puffer10` in Serie v008 scheiterte einmal an der bekannten `ConcurrentModificationException`
  beim Generieren (P1), die Wiederholung lief durch.
- Protokollreihenfolge zum Zeitpunkt 0 weicht von v006 ab (drei `start`-Zeilen früher), alle
  Kennzahlen gleich. Ursache: Personal wird jetzt im selben Ereignis zugeteilt.

## Ordner

- `build/v007`–`v011`. v011 ist Lieferung und Prüfstand, v008 hat dieselbe Main-Klasse.
- `laeufe7` (v007–v009), `laeufe8-v010-abgebrochen` (bewusst angehalten, v010 ohne
  Personalvergleich), `laeufe9` (v011). Alle `home/`-Ordner gelöscht (4,1 GB), Belege bleiben.
- Szenarien: `modell/szenarien.py`. Prüfung: `python3 -m gruppenprojekt.modell.verify_massnahmen`.

## Offen

- K2 ergänzt: Startbildschirm und `Massnahmenvergleich` unter Windows (siehe LIESMICH).
- Paket 5 bewertet und empfiehlt. Die Zahlen hier sind Prüfwerte, keine Empfehlung.
