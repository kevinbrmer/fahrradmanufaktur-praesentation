# Wann darf die Station das neue Material verwenden?
Arbeitsfassung A3-v001 · Modell-v009 / Gruppenpaket-v005 · keine neue Abgabe

## Was die Gruppe noch bestätigen kann
1. Hat jemand zusätzlich zur dokumentierten KI-Umsetzung einen bestimmten Block oder eine Codezeile selbst verändert? Wenn ja: Person, Version, Stelle, Änderung. Sonst bleibt es bei „kein eigener Programmierschritt belegt“.
2. Hat ein Gruppenmitglied den Zeitpunkt des Auffüllens oder der Freigabe selbst geprüft? Wenn ja: Wer, an welcher Version, mit welcher Beobachtung? Das Öffnen der Animation ist kein Test des Pufferbestands.
3. Gab es damals einen weiteren Vorschlag der Gruppe oder eine begründete Entscheidung zum Auftragsabschluss? Falls nur heute erinnert: als heutigen Nachtrag aufnehmen, nicht als damaligen Protokolleintrag.

## Vorgabe und Entscheidung
Die nachgereichte Datenblattfolie 3/7 gibt fünf Zeiten vor, unabhängig von der Zielstation. Die Minuten zählen ab Beginn der Bedienung durch den Stapler, nicht ab Bestellung. Wartezeit auf einen belegten Stapler kommt vorher.

| Minute | Vorgang | Was sich für die Station ändert |
|---|---|---|
| 0–5 | Parkplatz → Zentrallager | Noch kein neues Material |
| 5–6 | Beladen | Material ist noch am Lager |
| 6–11 | Fahrt zur Station | Material ist unterwegs |
| 11–12 | Entladen | Am Ende wird der Puffer vollständig aufgefüllt |
| 12–17 | Rückfahrt | Die Station kann das Material schon nutzen. Der Stapler ist noch belegt. |

Vor Folie 3 war die Aufteilung 5/7/5 eine Annahme. Die sieben Minuten fassten das Beladen, die Fahrt und das Entladen zusammen. Die Folie ersetzt diese Annahme, legt mit „Beim Entladen“ aber keinen eindeutigen Buchungszeitpunkt fest. Die KI stellte Minute 11 (Beginn) und Minute 12 (Ende) gegenüber und empfahl Minute 12: Erst dann ist die Ware abgeladen. Damit bleibt auch der bisherige Buchungszeitpunkt erhalten. Kevin stimmte dieser Empfehlung zu. Das ist eine fachliche Auswahl, keine eigenhändige Programmierung. Die Regel, den Auftrag erst am Parkplatz abzuschließen, blieb bestehen. Folie 3 nennt 20 € pro abgeschlossenem Auftrag, nicht den Zeitpunkt des Abschlusses.

## Wer hat was getan? Originalanfragen und Fundstellen
Quelle: Sitzungsverlauf `20261117_175713_b89fd6`, Nachrichten-IDs unten. Die Zitate sind wörtlich, keine neu formulierten Arbeitsaufträge.

| Beitrag | Urheber und Beleg |
|---|---|
| Gesamtauftrag | Kevin, Nachricht 1635306, Auszug: „Baue jetzt das native AnyLogic-Ist-Modell und validiere es gegen die Referenz.“ Der frühere Auftrag in `gruppenprojekt/doku/ki/anfragen.md`, Anfrage 1, verlangt die vollständige Simulation und eine für vier Personen erklärbare Modulstruktur. Das Protokoll allein enthält den späteren A3-Dialog nicht. |
| Anlass und Änderungsauftrag | Kevin, Nachricht 1675464, Nachrichtentext ohne Anhang: „wir haben jetzt noch das fehlende Datenblatt aus der Präsentation bekommen, und zwar Folie 3, und dort stehen die Zeiten drauf, die wir jetzt angenommen haben. Heißt: Wir müssen unsere Simulation noch mal anpassen anhand der Daten, die wir jetzt bekommen haben. Ganz wichtig. Kannst du mir auch noch mal sagen, was jetzt angepasst werden muss und wie unsere Annahmen in diese Richtung waren?“ |
| Vorschlag | Hermes, Nachricht 1675479: „Meine Empfehlung ist am Ende des Entladens, also in Minute 12.“ |
| Entscheidung | Kevin, Nachricht 1675480: „ja, passt so. Auch der Entscheidung folge ich deiner Empfehlung.“ |
| Umsetzung | Hermes meldet in Nachricht 1675538 den Umbau und die Lieferung. Die fünf getrennten Bausteine und die Aktion am Ausgang sind in v009 nachprüfbar. Eine manuelle Eingabe dieser Bausteine durch Kevin oder andere Gruppenmitglieder ist nicht belegt. |
| Prüfung | Historischer KI-Bericht 1675538 und gespeicherte Python-Rechnung, siehe unten. Die vorliegende Dokumentation und die statische Kontrolle der Modellkopie stammen ebenfalls von Hermes. Keine unabhängige Gruppenprüfung damit behauptet. |

## Im Editor nachvollziehen
`Main` öffnen und den Staplerprozess von `belegeStapler` bis `gibStaplerFrei` verfolgen. Die fünf Zeitbausteine heißen `fahrtZumZentrallager`, `beladenZentrallager`, `fahrtZurStation`, `entladenStation`, `rueckfahrtParkplatz`. In den Eigenschaften von `entladenStation` steht unter der Aktion beim Verlassen `auffuellen(agent);`, nicht beim Betreten. Unter `Main` im zusätzlichen Java-Code stehen `bestellen`, `auffuellen` und `auftragAbschliessen`. So lassen sich Bestellauslösung (Restbestand für zwei Zyklen), Warenverfügbarkeit und Kostenbuchung getrennt zeigen. Quellen: `gruppenprojekt/quellen/Datenblatt_SoeS_Folie3_Ergaenzung.pdf`, `annahmen_vor-folie3.md` und `annahmen.md` jeweils A3, `regelkatalog.md` R18/R19/R26 sowie `gruppenprojekt/doku/ablauf/Ablaufbeschreibung.md`, Abschnitt A3, Zeilen 235–244. Die verkürzte Blockübersicht dort in Zeile 117 ersetzt nicht die fünf tatsächlichen Blöcke.

## Was wurde geprüft?
Die vorhandene Python-Referenz vergleicht Minute 11 mit Minute 12 bei gleichen Startwerten 1 bis 400. Differenz im Schichtdeckungsbeitrag (11 minus 12): Ist +16,61 € ± 21,49 €, empfohlenes Szenario −0,99 € ± 7,06 € (95-%-Konfidenzintervalle). Beide Intervalle enthalten null. Das belegt weder identische Einzelschichten noch einen Vorteil von Minute 12. Quelle: `gruppenprojekt/referenz/folie3_fuellzeitpunkt.py` und `ergebnisse/folie3-fuellzeitpunkt.json`. Hier ausgelesen, nicht neu simuliert. Der historische Vergleich v008/v009 ist kein Test einer künftigen modularisierten Version.

In dieser Arbeitskopie ist ausschließlich die Beschreibung von `Main` um die KI-Kennzeichnung ergänzt. Die Ausgangsdatei aus `build/v023/lieferung` und beide Desktop-Modellstände wurden beim Kopieren verglichen. Die fünf Dauern und die Aktion am Ausgang wurden direkt aus der ALP-Datei gelesen. Kein neuer AnyLogic-Lauf und keine Abnahme der Windows-Oberfläche. Kennzeichnung nach Aufgabenstellung Abschnitt 6: Werkzeug Hermes, Umfang und Prüfung wie oben. Diese Datei gehört zur Modellkopie. Sie ersetzt weder die vollständige KI-Dokumentation der übrigen Regeln noch die Pflichtfolie der späteren Abgabe.

## Nächste Arbeitsfassungen, in dieser Reihenfolge
1. Stationssteuerung: `ankunft`, `anfordern`, `personalVerteilen`, `beginnen`, `arbeitsende` aus dem Sammelfeld in benannte Editorfunktionen überführen. An einer wartenden Station zeigen, wann Platz und Personal reserviert und wieder freigegeben werden. Reihenfolge der Ereignisse unverändert lassen.
2. Lackierregel: `waehleLack` getrennt sichtbar machen. An derselben Warteschlange erklären, welches Fahrrad die jeweilige Regel auswählt und wie Gleichstände behandelt werden. Keine neue Priorität als bloßen Umbau einführen.
3. Auswertung: `schichtAbschliessen` und `ergebniszeile` trennen von der laufenden Anzeige. Für jeden reinen Umbau v009 mit denselben Parametern und Startwerten rechnen: je Schicht Ausbringung je Typ, Kostenarten und Deckungsbeitrag vergleichen, zusätzlich Ereignisreihenfolge prüfen. Bei einer Differenz nicht als verhaltensgleichen Umbau freigeben.
4. Getrennter Fehlerfall Live-Auslastung: Keine Änderung in A3. Laufende Bearbeitungszeiten nur bis zur Beobachtungsminute zählen und verfügbare Stationsplätze im Nenner berücksichtigen. Separat mit leerer Station, halbfertigem Auftrag und zwei gleichzeitig belegten Lackierplätzen prüfen. Anzeigen nicht bloß bei 100 % abschneiden.
