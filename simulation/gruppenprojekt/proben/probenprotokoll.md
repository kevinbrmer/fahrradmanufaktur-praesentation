# Probenprotokoll Paket 0

Stand: 2026-11-17, 12:00 UTC. KI-gestützt erstellt (siehe `doku/ki/anfragen.md`).
Alle Läufe nativ in AnyLogic PLE 8.9.10 auf dem VPS, je Lauf ein eigener Ordner mit
`metadata.json`, `native.log`, Bildschirmfoto und Ergebnisdatei. Nichts wurde überschrieben.

| Probe | Frage | Ergebnis |
|---|---|---|
| P1 | Läuft ein Parameter-Variation-Experiment ohne Bedienung und liefert es je Lauf eine Zeile? | VALIDATED, mit einer Auflage (Startwiederholung) |
| P2 | Läuft ein Modell nur aus Blöcken der Process Modeling Library über 12 Stunden? | VALIDATED, Gegenprobe scheitert wie erwartet bei 5 Stunden |
| P3 | Wo steht der Kommentar eines Blocks in der Modelldatei? | Teilweise belegt, Sichtprüfung in der Oberfläche steht aus |

## P1 · Parameter-Variation ohne Bedienung

Aufbau: Fahrradwerkstatt aus der Vorlesungsübung (nur gelesen) plus zwei Parameter
(`startwert`, `laufIndex`) und ein Experiment `ParameterVariation` mit frei definierten
Parametern. 9 Läufe je 600 Modellminuten: Mechaniker 3, 4, 5 mit je drei Startwerten.
Bauskript `p1-parametervariation/build_p1.py`, Läufer `lauf.py`.

| Lauf | Modus | Ergebnis | Dauer | Zeilen |
|---|---|---|---|---|
| `run-p1-seriell-a0a0c0b5` | seriell | Marker geschrieben | 39,1 s | 9 |
| `run-p1-seriell-2-e1833aee` | seriell, zweiter Kaltstart | Marker geschrieben | 37,3 s | 9 |
| `run-p1-parallel-53100fd3` | parallel | kein Ergebnis, Zeitlimit | 82,9 s | 0 |
| `run-p1-parallel-2-f758e7de` | parallel | Marker geschrieben | 37,3 s | 9 |
| `run-p1-parallel-3-b6c9066f` | parallel | Marker geschrieben | 38,7 s | 9 |

Befunde:

1. Das Experiment startet über `anylogic -r <modell> ParameterVariation` mit `run()` im
   Startcode des Experiments. Fehlerhaken und eigener Klassencode im Experiment kompilieren.
2. `index` in den frei definierten Parametern zählt ab 0, `getCurrentIteration()` ab 1.
3. Startwert je Lauf wirkt und ist reproduzierbar. Lauf 3 (4 Mitarbeiter, 4 Mechaniker,
   Startwert 1) liefert 116 fertige Kunden und 42,37961746168768 Minuten mittlere
   Durchlaufzeit. Das ist auf alle Stellen der Wert des früheren Einzellaufs mit festem
   Startwert 1 (`spikes/anylogic-ple/fahrradwerkstatt/laeufe/v3/run-screen-bb2530f1`).
   Die Läufe 4 und 5 mit Startwert 2 und 3 weichen ab (110 und 115 Kunden).
4. Die vier erfolgreichen Starts liefern Wert für Wert dieselben 9 Zeilen. Parallel kommen
   die Zeilen in anderer Reihenfolge an (zum Beispiel 0, 7, 6, 5, 8, 2, 1, 4, 3).
5. Ein Start von fünf ist gescheitert. Ursache laut `native.log`:
   `ConcurrentModificationException` in `SourceManager.generateAllSources`, also beim
   Erzeugen des Programmcodes in der Entwicklungsumgebung, bevor das Modell läuft.
   Die Ergebnisdatei blieb leer, es gibt keine falschen Zahlen. Der Fehler trat im parallelen
   Modell auf. Ob der Modus etwas damit zu tun hat, ist mit einem Fall nicht entscheidbar.
   Die Stelle im Programm spricht dagegen.

Folgen für das Projekt:

- Replikationen und Szenarien laufen über ein Experiment mit frei definierten Parametern.
  Die Auswertung ordnet Zeilen über `lauf_index` zu, nie über die Reihenfolge.
- Der Läufer für die Experimente wiederholt einen Start ohne Ergebnis in einem neuen
  Laufordner (höchstens drei Versuche) und protokolliert jeden Versuch.
- Vollständigkeit wird geprüft: genau eine Zeile je `lauf_index`, sonst gilt der Lauf als
  gescheitert.

Offen: Der Startwert wird vor dem Lauf gesetzt (`BeforeSimulationRunCode`). Für das
Projektmodell wiederhole ich den Kreuzvergleich (Experimentlauf gegen Einzellauf mit festem
Startwert), weil ein Modell schon beim Aufbau Zufallszahlen ziehen könnte.

## P2 · Modellzeit 12 Stunden nur mit der Process Modeling Library

Aufbau: Herstellerbeispiel „Choosing Closest Resource“ (nur gelesen, Zeiteinheit Sekunde),
ergänzt um die Bausteine des Projektmodells: Warteschlange, Sperre (`Hold`, schließt nach
einem Auftrag), Fahrt mit fester Fahrzeit von 120 s (`MoveTo`, Trip time) und bewegliche
Ressource. Ergebnis bei 43.200 s, Herzschlag alle 600 s. Bauskript
`p2-pml-zeitgrenze/build_p2.py`.

| Lauf | Modell | Ergebnis |
|---|---|---|
| `run-p2-pml-3f0a7604` | nur Process Modeling Library | Ergebnis bei 43.200 s, 72 Herzschläge, 27,9 s Rechenzeit |
| `run-p2-gegenprobe-f6d3048e` | „Convey“ mit Förderband (Material Handling Library) | Abbruch, letzter Herzschlag bei 18.001 s |
| `run-p2-mutante-3d72d0d1` | wie Lauf 1, aber Sperre schließt nie und Fahrt ohne feste Fahrzeit | Ergebnis bei 43.200 s, Prüfgrößen weichen ab |

Kennzahlen:

| Kennzahl | PML-Modell | Mutante |
|---|---|---|
| Modellzeit am Ende | 43.200 s | 43.200 s |
| angekommen, fertig, Fahrten | 313, 313, 313 | 313, 313, 313 |
| Fahrzeit Mittel | 120,0 s | 1,02 s |
| Fahrzeit kleinste und größte | 120,0 s (Abweichung unter 10⁻¹² s) | 0,30 s und 1,21 s |
| höchstens gleichzeitig auf der Schiene | 1 | 2 |

Fehlermeldung der Gegenprobe (Datei `results.csv.error` und Bildschirmfoto):
„Material Handling Library in Anylogic Personal Learning Edition allows simulation of 5 hours
only. Please specify simulation stop time.“

Befunde:

1. Die 5-Stunden-Grenze ist in dieser Installation aktiv und greift bei Blöcken der
   Material Handling Library.
2. Ein Modell aus `Source`, `Queue`, `Hold`, `Seize`, `Delay`, `Release`, `MoveTo`, `Sink` und
   `ResourcePool` mit beweglichen Ressourcen und Netzwerk läuft über 12 Stunden.
3. Die feste Fahrzeit gilt unabhängig von der gezeichneten Länge. Die Sperre hält die
   Belegung bei einem Auftrag. Beides zeigt die Mutante: Ohne die beiden Einstellungen kippen
   die Prüfgrößen.

Grenze der Aussage: Die Mutante ändert beide Einstellungen zugleich. Geprüft ist der
Blocksatz, nicht das Projektmodell. Der Lauf des Ist-Modells über 720 Minuten bleibt
Abnahmekriterium in Paket 3.

## P3 · Kommentar an Blöcken

1. In den Herstellerbeispielen steht die Beschreibung eines Blocks als
   `<Description><![CDATA[…]]></Description>` direkt nach `<Name>` (11 Vorkommen an Blöcken,
   zum Beispiel „Aircraft Boarding“ Block `flight`). Dieselbe Stelle gilt für Variablen,
   Ereignisse, Funktionen, Agententypen und Experimente.
2. Das P2-Modell trägt Beschreibungen an vier Blöcken, an `Main` und an einem Ereignis, mit
   Umlauten und Anführungszeichen. Es lädt, kompiliert und läuft.

Grenze der Aussage: Punkt 2 beweist nur, dass die Beschreibungen nichts stören. Der Leser der
Modelldatei ist tolerant, ein laufendes Modell belegt nicht, dass das Feld erkannt wird. Im
erzeugten Programmcode tauchen die Texte nicht auf. Der Beleg für die richtige Stelle sind die
Herstellerbeispiele. Die Sichtprüfung im Eigenschaftenfenster (Feld „Beschreibung“) macht
Kevin beim ersten Öffnen des Modells unter Windows (Meilenstein M1).

## P4 · Verteilungsfunktionen in AnyLogic (Paket 1, 2026-11-17)

Frage: Rechnen die AnyLogic-Funktionen mit der Parameterbedeutung aus der Hilfe? Ein Fehler hier
(Rate statt Skala, Modus statt Maximum) würde das Modell still verfälschen.

Aufbau: `p4-verteilungen/build_p4.py` erzeugt ein Modell, das je Ausdruck 200.000 Werte zieht
(S10-Gamma, S3/S6/S8-Dreieck, Lackzeit E-Bike, gleichverteilt, Erlang, exponentiell sowie
Lognormal und Weibull als Kontrolle). `pruef_p4.py` vergleicht mit 2 Mio. Ziehungen nach der
Hilfedefinition.

Ergebnis: VALIDATED. 10 von 10 Ausdrücken innerhalb ±0,5 % Mittel und ±2 % Standardabweichung,
alle Werte innerhalb der Grenzen. Lauf `p4-verteilungen/laeufe/run-p4-4600a2fb/`.

Befund: Der erste Start (`run-p4-04f6557d`) kompilierte nicht. Die Schleifenvariable `s`
überdeckte den StringBuilder `s` im Ergebnisereignis. AnyLogic zeigt dann einen Dialog
„Errors exist in required project(s)“ und wartet. Der Läufer meldet das nur als Zeitlimit.
Folge für Paket 3: Generierter Code nutzt eindeutige Präfixe, und der Läufer erkennt den
Dialog künftig an `1 error(s)` im Bildschirmfoto bzw. am fehlenden Experimentstart im Protokoll.

## Betrieb

- Vom ersten Protokolleintrag bis zum Start des Experiments vergehen 17 s (Modell ohne
  3D-Objekte) bis 30 s (mit 3D-Objekten). Das ist Öffnen, Programmcode erzeugen, Kompilieren.
- Die 9 Läufe über je 600 Minuten brauchten danach 2,0 bis 2,1 s seriell und 1,5 s parallel
  (Zeit vom Experimentstart bis zum Marker, aus `native.log` und dem Zeitstempel der
  Markerdatei). Der Einzellauf über 12 Stunden mit Animation im virtuellen Modus brauchte
  3,7 s.
- Der geprüfte Läufer erlaubt höchstens 90 s je Prozess. Wie viele Replikationen des
  Projektmodells in einen Start passen, misst Paket 3.
- Ein Laufordner belegt rund 108 MB, fast alles davon ist der Arbeitsbereich von AnyLogic
  (`home/`). Stand: 860 MB für 8 Läufe.
- Starts gesamt: 10, davon 1 ohne Ergebnis (siehe P1, Befund 5), 1 erwarteter Abbruch
  (Gegenprobe), 1 Kompilierfehler durch eigenen Code (P4).
