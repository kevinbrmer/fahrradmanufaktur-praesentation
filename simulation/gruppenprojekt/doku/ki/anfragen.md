# KI-Protokoll: Anfragen und Ergebnisse

Projekt: Fahrradmanufaktur Müller GmbH, Modul Simulation ökonomischer Systeme.
Grundlage: Aufgabenstellung Abschnitt 6 („Kennzeichnet ihren Einsatz im Modell und in der Abgabe
und dokumentiert eure Anfragen“) und Hinweis zur Abgabe (Pflichtfolie KI-Nutzung: Werkzeuge,
wofür, Umfang, wie geprüft).

Dieses Protokoll wird bei jeder Anfrage fortgeschrieben. Aus ihm entstehen am Ende das
KI-Dokument im Modell-ZIP und die Pflichtfolie.

## Werkzeug

| Angabe | Wert |
|---|---|
| Werkzeug | Hermes, ein KI-Agent auf einem eigenen Server von Kevin, bedient über Chat |
| Sprachmodell | laut Laufzeitangabe der Sitzung bis Anfrage 7 `claude-fable-5-2-xhigh` über den Anbieter Cursor, ab Anfrage 8 `claude-opus-5-5` über den Anbieter Anthropic |
| Zugriff des Agenten | Projektordner auf dem Server, AnyLogic PLE 8.9.10 auf dem Server, Lesezugriff und neue Ordner im freigegebenen Desktop-Ordner auf Kevins PC, Websuche |
| Kein Zugriff | Moodle, Bedienung der AnyLogic-Oberfläche auf dem PC |

## Wie geprüft wird

- Jede Zahl aus AnyLogic wird gegen eine unabhängige Python-Rechnung derselben Regeln gehalten.
- Das Ist-Modell muss die Kontrollzahlen des Datenblatts treffen (Aufgabe: höchstens 10 %).
- Absichtlich eingebaute Fehler müssen von den Prüfungen erkannt werden.
- Die Gruppe öffnet und startet das Modell unter Windows, nimmt die 3D-Ansicht ab und erklärt
  sich die Module gegenseitig anhand der Modul-Erklärungen.

## Anfragen

Zeiten in UTC. Der Wortlaut ist unverändert aus dem Sitzungsprotokoll übernommen, einschließlich
Tippfehlern. Angehängte Dateien stehen in eckigen Klammern.

### Anfrage 1 · 2026-11-17, 10:28

[Anhänge: `Aufgabenstellung_SöS.pdf`, `Datenblatt_SoeS_Typ_7.pdf`]

> okay wir als Gruppe haben folgende Aufgabe im Modul Simulation ökonomischer Systeme. Ich möchte von dir, dass du die vollständige Simulation in AnyLogic durchführst, sie perfekt strukturierst und dokumentierst, weil wir das am Ende in eine Präsentation überführen müssen. Wenn es geht, strukturiere es modulweise, sodass wir mit vier Leuten unterschiedliche Module aufteilen können und erklären können. Ziel ist es jetzt erst mal, in Anylogic die Simulation vollständig durchführen zu lassen, in einem sehr professionellen Rahmen. Bitte stelle mir weitere Fragen, um das Vorhaben und das Projekt für dieses Modul auf einem 1.0er-Niveau durchführen zu können. Ziel ist es, erstmal einen Durchführungsplan zu erstellen und daraufhin die vollständige Simulation zu erstellen und eine Präsentation anhand dessen abzuleiten. Hier ist es wahrscheinlich sinnvoll, die Projektplanung mit Superpower durchzuführen, also dem Skill.

Ergebnis der KI: Beide PDFs gelesen. Python-Vorprüfung der Regeln geschrieben (400 Replikationen),
sie trifft die Kontrollzahlen des Datenblatts auf rund 0,1 %. Planentwurf mit Modulschnitt.
Neun Rückfragen an die Gruppe (Datenblatt, Termine, Arbeitsteilung, KI-Kennzeichnung,
AnyLogic-Version, 3D-Umfang, Auswertung, Präsentationsformat, mündliche Vorgaben).
Nichts gebaut.

Prüfung: Vorprüfung gegen die Kontrollzahlen 21,7 / 20,9 / 15,0 (Abweichung +0,1 % / 0,0 % /
−0,1 %). Rechenbeispiel der Aufgabe (486 €, 314 €) nachgerechnet.

### Anfrage 2 · 2026-11-17, 10:46

[Anhang: `Hinweis_Abgabe_Pruefungsleistung.pdf`]

> 1. Das ist unser zugelostes Datenblatt. Gibt es eine Folie 3? Weiß ich nicht, ist bei uns entfernt. Was fehlt denn? Kannst du mal prüfen, ob irgendetwas fehlt, was du brauchst, um die Simulation durchzuführen, oder haben wir alle Zahlen? 2. Nein, am 01.12.2026 ist bereits Abgabe, am 08.12. ist Präsentation. 3. Ja machen wir so: Zwar muss jeder jeden Modulteil erklären können, aber wir erklären uns das dann gegenseitig. Aber einer ist fachlich verantwortlich für je ein Modul quasi. Dementsprechend sollte die Präsentation auch so ein bisschen in diese Richtung geschnitten sein, so dass jeder einen Teil übernehmen kann. 4. Ja dokumentiere bitte Anfragen und KI-Nutzung vollständig als Dokument. Inklusive Kennzeichnung. Zu 5: Ja ich gehe davon aus, wir arbeiten mit meinem Stand jetzt. Das, was wir jetzt haben, ist der Stand, mit dem alle arbeiten. 6. Ja, Bonus mitnehmen, auf jeden Fall so professionell wie möglich. 7. Ja ich würde der Empfehlung folgen. Optimal wäre es, wenn du alles im Modell machen könntest, aber wenn manches nicht geht, ist es natürlich sinnvoll, das außerhalb zu machen, in Python. Wichtig ist, dass alles darstellbar ist in einer HTML-Präsentation, auch mit Animation vielleicht und, und, und. Die Präsentation muss schon sehr professionell sein und punkten. Du kannst hierbei mal in das A-Win-Projekt gucken und dir die Abschlusspräsentation angucken bei A-Win. Die habe ich auch mit HTML gemacht und die ist auch animiert. Den Grad der Professionalität will ich auch in der jetzigen Präsentation dann fortführen. Und wir müssen auch, und das gehört dazu, eine Marke aufbauen. Hier, dieser Fahrradladen Müller GmbH, da müssen wir eine Marke aufbauen. Die Präsentation muss auch so ein bisschen im Brandkit der Marke sein. 8. Siehe hierzu auch die Antwort auf 7. Wir machen HTML und es sollte ... Wir machen keine Live-Demo, wir machen 3D-Clips. Ja wir betten Clips in die Präsentation mit ein. Eine Live-Demo halte ich für nicht sinnvoll. Zu 9: Ja. Hinweise zur Prüfungsleistung habe ich angehängt.

Ergebnis der KI: Vollständigkeitsprüfung der Zahlen (keine Eingangsgröße fehlt, Inhalt der
entfernten Folie 3 unbekannt). Durchführungsplan mit elf Abnahmekriterien, Modulschnitt,
zehn Paketen und Zeitplan auf Abgabe 01.12. und Präsentation 08.12. Lizenzgrenzen der
AnyLogic PLE aus der Herstellerhilfe belegt.

Prüfung: Jeder Verweis der Aufgabenstellung auf das Datenblatt einzeln gegen die vorhandenen
Folien gehalten. Hashes der drei PDFs festgehalten.

### Anfrage 3 · 2026-11-17, 11:01

> zu 1. habe ich bereits abgeklärt: Ist erlaubt. Zu 2: Kannst du mir die mal kurz hier im Chat ausgeben, damit ich prüfen kann, ob das die richtige ist? Und eine zusätzliche Frage: Die Ple-Begrenzung der Modellzeit auf 5 Stunden, ist das ein Problem? Ich habe nicht ganz genau verstanden, warum das so ist. Was ist nochmal die Ple-Version und wie kriegen wir es auf 12 Stunden, also die 12-Stunden-Schicht, wenn wir nur 5 Stunden simulieren können?

Ergebnis der KI: Erklärung der Lizenzgrenze (5 Stunden Modellzeit gelten nur für die
Spezialbibliotheken, nicht für die Process Modeling Library). Ältere Präsentationsdatei als
Referenz vorgelegt und als Zwischenstand erkannt.

Prüfung: Herstellerhilfe zitiert. Früherer Lauf eines Modells aus der Vorlesung über
43.200 Modellminuten in derselben PLE als Beleg herangezogen.

### Anfrage 4 · 2026-11-17, 11:13

[Anhang: `Dashboard_Projekt_AWIN-HSH_4DWW_v2 (5).html`, eine frühere eigene Präsentation von Kevin
aus einem anderen Modul, als Maßstab für die Gestaltung]

> ne, das ist nicht der aktuelle Stand. Ich geb dir mal den aktuellen Stand. Moment

Ergebnis der KI: Datei entpackt und sechs Folien gerendert. Niveau der Referenz beschrieben
(eine HTML-Datei, 13 Hauptfolien mit Unteransichten, interaktive Diagramme). Plan für die
Präsentation angepasst.

Prüfung: Befunde aus dem Quelltext der Datei und aus gerenderten Standbildern.

### Anfrage 5 · 2026-11-17, 11:26

> Ja vorgesehen ist dann nicht so ein Aufbau, wie PowerPoint ihn bietet, bei dem wir auf unserem eigenen Bildschirm vielleicht noch Sprechernotizen sehen können. Stattdessen sind die Sprechernotizen dann über einen Button für den Professor, zum Beispiel so einen Info-Button unten oder so, dort verfügbar. Wir arbeiten quasi ohne Fangnetz, ohne direkte Sprechnotizen für uns, uns durch diese Inhalte durch.

Ergebnis der KI: Plan geändert. Keine Sprechernotizen, stattdessen eine Info-Ebene je Folie
für den Lehrenden.

Prüfung: entfällt, reine Planänderung.

### Anfrage 6 · 2026-11-17, 11:32

> ja, die Planfreigabe gebe ich dir und HTML ist erlaubt.

Ergebnis der KI: Beginn der Umsetzung mit Paket 0 (Quellen mit Hash gesichert, Regelkatalog,
Annahmen, dieses Protokoll, drei technische Proben). Ergebnisse der Proben stehen in
`gruppenprojekt/proben/`.

Prüfung: `gruppenprojekt/proben/probenprotokoll.md`. Acht native Läufe in AnyLogic PLE 8.9.10.
Belege je Lauf im Laufordner (`metadata.json`, `native.log`, Bildschirmfoto, Ergebnisdatei).
Gegenprobe (Förderband-Modell bricht bei 5 Stunden ab) und Mutante (ohne Sperre und ohne feste
Fahrzeit kippen die Prüfgrößen) zeigen, dass die Prüfungen auch scheitern können.
Von der KI erzeugt: `proben/lauf.py`, `proben/p1-parametervariation/build_p1.py`,
`proben/p2-pml-zeitgrenze/build_p2.py`, die daraus gebauten Probemodelle und das Protokoll.
Die Probemodelle sind keine Liefergegenstände.

### Anfrage 7 · 2026-11-17, nach 12:00

> wo stehen wir jetzt hier? Sind wir vollständig fertig? Hast du die Simulation gebaut oder wie sieht's aus? Gib mir mal bitte einen Startpunkt.

Ergebnis der KI: Statusübersicht. Modell noch nicht gebaut, nur Vorarbeit und Proben.

Prüfung: entfällt, reine Auskunft.

### Anfrage 8 · 2026-11-17

> ja okay, zu der 12-Stunden-Schicht hat der Prof. gesagt, wir sollen es dann einfach 3-mal so schnell laufen lassen. Das ist die Lösung dafür. Ja weiter für Paket 1.

Ergebnis der KI: Paket 1 umgesetzt. Alle Zahlen aus Datenblatt und Aufgabe in einer geprüften
Datei (`eingangsdaten/daten.py`). Verteilungen für S3 und S6 nach dem Muster der übrigen
Stationen festgelegt. Für S10 sieben Verteilungen an die 50 Messwerte angepasst und mit drei
Tests geprüft, Entscheidung für eine verschobene Gamma-Verteilung mit Begründung und Grenzen
(`eingangsdaten/verteilungen.md`). Hinweis des Lehrenden zur Zeitstauchung eingeordnet: Mit
der Process Modeling Library nicht nötig, als Rückfall im Plan vermerkt.

Prüfung: 37 Tests mit von Hand aus den PDFs abgeschriebenen Sollwerten, darunter das
Rechenbeispiel der Aufgabe (486 € und 314 €). 10 absichtlich eingebaute Fehler (vertauschte
Dreieckswerte, fehlender Gemeinkostenfaktor, Rate statt Skala usw.) werden alle erkannt.
Probe P4 zeigt in AnyLogic selbst, dass die Verteilungsausdrücke wie beschrieben rechnen.
Von der KI erzeugt: `eingangsdaten/daten.py`, `verteilungen.py`, `anpassung_s10.py`,
`gegenproben.py`, `tests/`, `verteilungen.md`, `ergebnisse/`, `proben/p4-verteilungen/`.

### Anfragen 9–13 · 2026-11-17, Fortsetzung

Die folgenden Nutzertexte stammen aus dem sichtbaren Chatverlauf. Uhrzeiten sind nicht für
alle Nachrichten verfügbar und werden deshalb nicht geschätzt.

> zu 1: Was bewirkt denn die Stauchung? Erklär mir mal bitte ganz kurz in zwei, drei Sätzen, was der Unterschied in dem Fall ist. Zu 2 Ja, dürftest du

> ja, macht doch dann Sinn, oder, für eins, wenn das das Problem löst mit den 12 Stunden, die auf 5 Stunden irgendwie gestaucht werden müssen.

> warum haben wir GPT Astra nicht in der Liste? Warum machen wir einen Fallback auf GPT 6.1 Soul? Wir haben doch GPT Astra verfügbar, oder nicht?

> ja dann nutz jetzt bitte Astra-900k

> okay fahre bitte fort.

Es sind fünf wörtliche Nutzeranfragen in diesem Nachtrag. Die Überschrift übernimmt keine
vermutete Nummerierung weiterer nicht vorliegender Nachrichten.

Ergebnis: Zeitstauchung erklärt, Löschung der ausdrücklich benannten `home/`-Arbeitsordner
nach Läufen freigegeben. Im Rahmen von Paket 2 wurden keine AnyLogic-Arbeitsordner gelöscht.
Modellfrage von der Projektumsetzung getrennt. Die aktuelle Laufzeitmeldung bei der Fortsetzung
nennt `claude-opus-5-5-medium` über Cursor. Ein Astra-Livewechsel ist hier nicht belegt.

Paket 2 umgesetzt: unabhängige Python-Referenz mit allen Maßnahmen, Prioritäten,
Kostenarten, Ereignisprotokoll und Replikationsauswertung. 13 Varianten mit je 400 Läufen.
Ist-Ausbringung 21,695 / 20,875 / 14,985, Schicht-DB 22.630,17 €.

Prüfung: 78 Tests einschließlich 37 Paket-1-Tests grün. Sechs fachliche Mutationen erkannt.
Protokollreihenfolge der Materialentnahme korrigiert, zwei fehlerhafte Testhandrechnungen
berichtigt. Details und Nachweise in `referenz/PAKET2-STAND.md`.

Review: Ein direkt angeforderter Sonnet-Lauf scheiterte mit „No Anthropic credentials found“.
Anschließend über Cursor als Sonnet angefragt, laut zurückgelesenen Sessiondaten aber tatsächlich
`gpt-6.1-sol` / `openai-codex` (`20261117_171917_36bd76`). Statisches Review ohne gemeldeten
Logikfehler, kein Sonnet-Nachweis und keine unabhängige Testausführung.

Von der KI erzeugt: `referenz/des.py`, `referenz/auswertung.py`, `referenz/gegenproben.py`,
`referenz/tests/`, `referenz/ergebnisse/paket2-v001/`, `referenz/ergebnisse/gegenproben-v001/`,
Reviewanfrage/-antwort und `referenz/PAKET2-STAND.md`. Diese Ergebnisse sind Python-Ausgaben,
keine AnyLogic-Ausgaben. Modell, Marke, 3D und Präsentation sind damit nicht fertig.

