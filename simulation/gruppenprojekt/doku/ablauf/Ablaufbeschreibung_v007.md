---
title: "Simulation der Fertigung der Fahrradmanufaktur Müller GmbH"
subtitle: "Ablaufbeschreibung und Dokumentation des AnyLogic-Modells"
kurztitel: "Fahrradmanufaktur Müller GmbH · Ablaufbeschreibung"
art: "Modelldokumentation zur Gruppenprüfungsleistung"
fakultaet: "Fakultät IV – Wirtschaft und Informatik"
abteilung: "Abteilung Wirtschaftsinformatik"
modul: "Simulation ökonomischer Systeme (MDT-303-01)"
semester: "Wintersemester 2026/27"
pruefer: "Prof. Dr. Christoph von Viebahn"
gruppe: "\\platzhalter{Gruppe}"
verfasser: "\\platzhalter{Vor- und Nachname, Matrikelnummer je Gruppenmitglied}"
autor: "Projektgruppe Fahrradmanufaktur"
abgabe: "01.12.2026"
modellstand: "Modell-v015, Datei \\texttt{Fahrradmanufaktur.alp}"
---

# Abkürzungsverzeichnis {.unnumbered}

| Abkürzung | Bedeutung |
|-----------|--------------------------------------------------------------|
| A1–A12 | Annahmen dieser Dokumentation (Kapitel \ref{sec:annahmen}) |
| AUF | Aufgabenstellung zur Projektaufgabe (Quellenverzeichnis) |
| DB | Deckungsbeitrag |
| DBE | Ergänzung zum Datenblatt, Folie 3 (Quellenverzeichnis) |
| DBL | Datenblatt zur Simulationsstudie (Quellenverzeichnis) |
| E1–E9 | Modellentscheidungen dieser Dokumentation (Kapitel \ref{sec:entscheidungen}) |
| FIFO | First in, first out |
| HIN | Hinweis zur Abgabe der Prüfungsleistung (Quellenverzeichnis) |
| HK | Herstellkosten |
| KI | Künstliche Intelligenz |
| M1–M8 | Maßnahmen des Soll-Prozesses (Anhang \ref{sec:regelkatalog}) |
| PLE | Personal Learning Edition (kostenlose Ausgabe von AnyLogic) |
| R1–R27 | Regeln des Ist-Prozesses und der Bewertung (Anhang \ref{sec:regelkatalog}) |
| S1–S11 | Stationen der Fertigung, S11 = gemeinsame Lackiererei |
| SKU | Stock Keeping Unit, hier: Fahrradtyp |
| WIP | Work in Progress, unfertige Fahrräder je Typ im Prozess |

```{=latex}
\listoffigures
\listoftables
```

# Kurzfassung {.unnumbered}

Die Fahrradmanufaktur Müller GmbH fertigt in Hannover Citybikes, Mountainbikes und E-Bikes auf
drei Linien, die sich eine Lackiererei (S11) teilen. Gesucht sind der Deckungsbeitrag einer
Schicht von 720 Minuten im Ist-Zustand (Schicht-DB) und Maßnahmen, die ihn steigern (AUF,
Abschn. 1). Das vorliegende AnyLogic-Modell bildet den Ist-Prozess nach allen Regeln der
Aufgabenstellung ab, enthält alle Maßnahmen des Datenblatts als Parameter und trifft die
Kontrollzahlen des Datenblatts mit einer Abweichung von höchstens 0,17 %.

| | Ist (FIFO, 6 Personen) | Empfehlung |
|---------------------------------|----------------------|----------------------|
| Schicht-DB, Mittel ± Halbbreite 95-%-Konfidenzintervall, je 30 Schichten | 22.623 € ± 102 € | 32.567 € ± 99 € |
| Veränderung zum Ist, gepaart | | +9.944 € ± 157 € |
| Ausbringung Citybike / Mountainbike / E-Bike je Schicht | 21,7 / 20,9 / 14,9 | 15,3 / 31,2 / 30,0 |
| Auslastung Lackiererei / Personal / Stapler | 97 % / 60 % / 98 % | 96 % / 84 % / 65 % |

: Ergebnis im Überblick (Experiment „Sollkonzept“)

Die Empfehlung besteht aus fünf Bausteinen: Personalpool 7, eine zusätzliche Person in der
Lackiererei S11, Pufferlager 10 Zyklen, WIP-Limit 6 / 3 / 5 (Citybike / Mountainbike / E-Bike) und
in der Lackiererei die Regel „DB je Lackierminute mit Absatzgrenze“. Keine der drei Investitionen
(zweite Kabine, zweiter Stapler, zweiter Arbeitsplatz) lohnt sich, auch nicht zusätzlich zur
Empfehlung. Die Empfehlung bleibt unter allen zehn geprüften Sensitivitätsbedingungen gesichert
besser als der Ist-Zustand.

```{=latex}
\clearpage
\pagenumbering{arabic}
```

# Einleitung {#sec:einleitung}

## Ausgangslage und Ziel

Die Projektaufgabe verlangt, die Fertigung der Fahrradmanufaktur Müller GmbH in AnyLogic mit der
Process Modeling Library zu simulieren, den Schicht-DB im Ist-Zustand zu bestimmen und Maßnahmen
zu seiner Steigerung zu bewerten (AUF, Abschn. 1). Grundlage sind die Aufgabenstellung, das
zugeteilte Datenblatt und dessen nachgereichte Folie 3 zur Staplerlogistik.

## Zweck und Aufbau dieser Dokumentation

Laut Hinweis zur Abgabe ist eine gesonderte schriftliche Dokumentation nicht erforderlich, die
Nachvollziehbarkeit soll über die Kommentare in den Blöcken entstehen (HIN). Diese Dokumentation
ergänzt die Blockkommentare. Sie erklärt, wie das Modell zu bedienen ist, wie eine Schicht im
Modell abläuft, welche Annahmen die Aufgabe offenlässt und wie sie festgelegt wurden, warum das
Modell so gebaut ist und welche Ergebnisse es liefert.

Kapitel \ref{sec:anforderungen} ordnet die Anforderungen der Aufgabe den Nachweisen zu.
Kapitel \ref{sec:bedienung} beschreibt die Bedienung, Kapitel \ref{sec:ablauf} den Ablauf einer
Schicht. Kapitel \ref{sec:eingangsdaten} bis \ref{sec:entscheidungen} behandeln Eingangsdaten,
Annahmen und Modellentscheidungen. Kapitel \ref{sec:ergebnisse} enthält die Ergebnisse,
Kapitel \ref{sec:verifikation} die Verifikation und Validierung, Kapitel \ref{sec:grenzen} die
Grenzen des Modells. Kapitel \ref{sec:fazit} fasst die Handlungsempfehlung zusammen und stellt den
Suchweg der Empfehlung als eigenes Experiment vor.

## Quellen und Kennzeichnung

Quellen sind die Aufgabenstellung (AUF), das Datenblatt (DBL), dessen Ergänzung um Folie 3 (DBE)
und der Hinweis zur Abgabe (HIN). Belege stehen in Klammern im Text, Folien des Datenblatts nach
der Nummer in der Fußzeile. Anhang \ref{sec:regelkatalog} fasst alle Regeln der Aufgabe mit
Fundstelle zusammen. Die Nummern R1–R27 und M1–M8 im Text verweisen dorthin.

Alle Ergebnisse in Kapitel \ref{sec:ergebnisse} stammen aus AnyLogic-Läufen. Zur Kontrolle wurde
das Modell zusätzlich als unabhängige Python-Simulation umgesetzt (E6). Werte aus dieser
Referenzrechnung sind ausdrücklich als solche gekennzeichnet.

# Abdeckung der Anforderungen {#sec:anforderungen}

Alle Anforderungen an das Simulationsmodell aus der Aufgabenstellung und dem Hinweis zur Abgabe
sind umgesetzt. Tabelle \ref{tab:anforderungen} ordnet jeder Anforderung den Nachweis zu.

| Anforderung | Quelle | Stand | Nachweis |
|------------------------------|---------------|-------------|------------------------------|
| Ist-Prozess nach allen Regeln (Schicht, WIP, Stationen, Personal, Transport, Material, Absatz) | AUF, Abschn. 2 | erfüllt | R1–R22, jede Regel mit Modellelement und Test |
| Schicht-DB nach Formel | AUF, Abschn. 3 | erfüllt | R23–R27, Rechenbeispiel Citybike 486 € HK nachgerechnet |
| Alle Maßnahmen einzeln und kombiniert einstellbar | AUF, Abschn. 4 | erfüllt | Parameter M1–M8 im Startbildschirm, Eingabeprüfung |
| Dreiecksverteilungen mit richtiger Parameterreihenfolge | AUF, Abschn. 5 | erfüllt | AnyLogic erwartet `triangular(min, max, modus)`, Test auf Stichprobenmittel |
| Verteilung S3 und S6 gewählt und begründet | AUF, Abschn. 5 | erfüllt | Annahme A1, Sensitivität mit vier anderen Verteilungen |
| Verteilung S10 an 50 Messwerte angepasst und begründet | AUF, Abschn. 5 | erfüllt | Annahme A2, drei Anpassungstests |
| Jede Aussage mit mindestens 30 Replikationen, Mittelwert und 95-%-Intervall | AUF, Abschn. 5 | erfüllt | alle Tabellenexperimente mit mindestens 30 Schichten, Intervall in jeder Tabelle |
| Validierung: Ausbringung je Typ höchstens 10 % neben 21,7 / 20,9 / 15,0 | AUF, Abschn. 5; DBL, Folie 1 | erfüllt, Abweichung höchstens 0,17 % | 400 AnyLogic-Schichten, Kapitel \ref{sec:verifikation} |
| Diagramme: Ausbringung, Durchlaufzeit je Typ, Auslastung Stationen, Personal, Stapler, Kostenarten, Schicht-DB | AUF, Abschn. 6 | erfüllt | Ansicht „Diagramme“, sieben Diagramme |
| 3D: Logistik, Transport und Produktion erkennbar | AUF, Abschn. 6 | erfüllt | Halle 2D und 3D mit fünf Kameras |
| Szenarien: Ist FIFO, zwei weitere Regeln, Personal-Sweetspot Ist und Soll, drei Investitionen, Sensitivität | AUF, Abschn. 6 | erfüllt | drei Regeln, Pool 2–8 und 4–9, drei Investitionen einzeln und kombiniert, zehn Bedingungen |
| Kommentar in jedem Block, verständliche Umsetzung | HIN | erfüllt | jeder Block mit Beschreibung, vier Modulbereiche |
| Modell startet ohne Fehler | HIN | erfüllt | alle Experimente starten ohne Fehlermeldung |

: Anforderungen der Aufgabe und Nachweis im Modell {#tab:anforderungen}

# Bedienung des Modells {#sec:bedienung}

Voraussetzung ist AnyLogic PLE 8.9. Der Modellordner wird vollständig kopiert, der Unterordner
`3d` muss neben `Fahrradmanufaktur.alp` liegen, sonst fehlen die 3D-Figuren. Nach dem Öffnen der
Datei stehen links im Projektbaum die Agententypen `Main`, `Fahrrad`, `Mitarbeiter`,
`Gabelstapler` und `Nachschubauftrag` sowie sechs Experimente. Ein Experiment startet über
Rechtsklick und „Ausführen“.

## Experimente {#sec:experimente}

| Experiment | Zweck | Inhalt |
|----------------------------|-----------------------------|-------------------------------------|
| `Simulation` | eine Schicht ansehen, Animation, einzelne Maßnahme ausprobieren | Startbildschirm mit Voreinstellungen, danach Fluss, Halle 2D und 3D, Diagramme |
| `Massnahmenvergleich` | Ist gegen jede einzelne Maßnahme und gegen die drei anderen Lackierregeln | 11 Varianten × 30 Schichten, Schicht-DB mit Intervall und Differenz zum Ist |
| `Personalvergleich` | Personal-Sweetspot im Ist | Pool 2 bis 8, sonst Ist, je 30 Schichten |
| `Sollkonzept` | Empfehlung belegen und zerlegen | Empfehlung, Empfehlung ohne je einen Baustein, mit anderem Pool (4–9), mit zusätzlicher Investition |
| `Sensitivitaet` | Stabilität der Empfehlung | Ist und Empfehlung unter zehn veränderten Bedingungen, je 30 Schichten |
| `Kombinationssuche` | Suchweg der Empfehlung nachrechnen | drei Suchstufen über 28.672 Kombinationen, gespeichertes Ergebnis sofort sichtbar, eigener Lauf rund 3,7 Stunden (Abschnitt \ref{sec:suchweg}) |

: Experimente des Modells {#tab:experimente}

Die Animation dient dem Verständnis. Aussagen über Maßnahmen stützen sich ausschließlich auf die
Tabellenexperimente, denn eine einzelne Schicht ist eine Zufallsrealisierung. Erst mindestens
30 Schichten mit Konfidenzintervall belegen eine Aussage (AUF, Abschn. 5).

## Startbildschirm des Experiments `Simulation`

Oben wird eine Voreinstellung gewählt (die elf Varianten des Maßnahmenvergleichs), oder die Werte
werden einzeln gesetzt: Poolgröße, WIP je Typ, Lackierregel, Stationen mit zusätzlicher Person
(z. B. `S11` oder `S8;S11`), Station mit zweitem Arbeitsplatz, zweite Kabine, zweiter Stapler,
Puffer 10 und Startwert. Eine Eingabeprüfung lehnt unzulässige Werte ab, etwa einen zweiten
Arbeitsplatz in S11 oder ein WIP-Limit über 6.

Die Empfehlung als Einzelschicht: Pool 7, WIP 6 / 3 / 5, Regel `absatz`, zusätzliche Person
`S11`, Puffer 10 an, alle übrigen Maßnahmen aus.

## Ansichten

| Schaltfläche | Inhalt |
|----------------|----------------------------------------------------------|
| Gesamt | alle vier Modulbereiche des Flussdiagramms |
| M1 Fluss | Produktionsfluss der drei Linien und der Lackiererei |
| M2 Logistik | Bestellung, Gabelstapler, Bestände je Station |
| M3 Ressourcen | Parameter, Personalpool, Stapler |
| Diagramme | die sieben geforderten Diagramme |
| Halle 2D | Hallenplan mit Stationen, Schienen, Puffern, Fahrgassen des Staplers |
| Halle 3D | dieselbe Halle in 3D, fünf Kameras |

: Ansichten des Experiments „Simulation“ {#tab:ansichten}

Abbildung \ref{fig:gesamtansicht} zeigt die Gesamtansicht nach Schichtende: oben Modul 1 (Fluss), darunter Modul 2 (Logistik), unten links Modul 3 (Ressourcen und Parameter), unten rechts Modul 4 (Bewertung).

![Gesamtansicht des Modells nach Schichtende (Startwert 1)](../bilder/gesamtansicht.png){#fig:gesamtansicht}

# Ablauf einer Schicht im Modell {#sec:ablauf}

## Die vier Module

| Modul | Inhalt | Wichtigste Elemente |
|------------------|------------------------------|--------------------------------------|
| 1 · Produktionsfluss | Einsteuerung, WIP-Grenze, Stationen, Schienen, Lackiererei, Fertigwarenlager | `einsteuerung…` → `wipBereich…`, je Station `warte` → `belegePerson` → `bearbeitung` → `gibPersonFrei` → `fahrtNach`, `nachTyp`, `wipEnde…` → `lager…` |
| 2 · Material und Logistik | Bestände, Bestellung, Gabelstapler | `neuerAuftrag` → `belegeStapler` → `fahrtZumZentrallager` → `fahrtZurStation` → `rueckfahrtParkplatz` → `gibStaplerFrei` → `auftragErledigt` |
| 3 · Ressourcen und Steuerung | Personalpool, Stapler, alle Parameter für Maßnahmen und Sensitivität | `personal`, `stapler`, Parameter `pool`, `wip…`, `regel`, `zusatzpersonen` |
| 4 · Bewertung | Kennzahlen, Kostenarten, Schicht-DB bei Schichtende | `schichtende`, Funktion `schichtAbschliessen()` |

: Module des Flussdiagramms {#tab:module}

Jeder Block trägt im Feld „Beschreibung“ einen Kommentar mit Modulzuordnung, meist mit
Regelnummer (R…, A…, M…). Links neben dem Flussdiagramm stehen alle Daten und Rechenschritte als
eigene Elemente, je Spalte ein Thema mit Überschrift: Stammdaten, Maßnahmen und Eingabeprüfung,
Zustand und Kennzahlen, Einsteuerung, Stationen und Personal, Bearbeitungszeiten, Material und
Logistik, Bewertung, Diagrammwerte. Jede Variable und jede Funktion hat eine Beschreibung im
Eigenschaftenfenster. Im Klassencode von `Main` stehen nur Kontrollprotokoll, Ergebniszeile für
die Experimente und die Animation der Halle, also nichts, was den Ablauf bestimmt.

## Schichtbeginn (Minute 0)

1. Alle Pufferlager sind voll: 5 Zyklen je Station, an S10 75 Kabel. Die Linie ist leer (R2).
2. Je Typ werden sofort so viele Fahrräder eingesteuert, wie das WIP-Limit erlaubt, im Ist also
   je 3 (R4, A7).

## Weg eines Fahrrads

Die Stationsfolgen lauten: Citybike S1 → S2 → S11 → S3, Mountainbike S4 → S5 → S11 → S6, E-Bike
S7 → S8 → S11 → S9 → S10 (R5; DBL, Folie 1). An jeder Station gilt derselbe Ablauf:

1. Warten (`warte…`): Das Fahrrad stellt sich in eine unbegrenzte Warteschlange (R8).
2. Freigabe prüfen: Die Station fordert erst dann eine Person an, wenn ein Platz frei ist und das
   Material für ein Fahrrad im Puffer liegt (R7, A10).
3. Person zuteilen (`belegePerson…`): Personen werden in der Reihenfolge der Anforderungen verteilt
   (A11). Mit der Maßnahme „zusätzliche Person“ braucht die Station zwei Personen gleichzeitig.
4. Fahrrad wählen: erst jetzt, wenn die Person da ist. An S1 bis S10 das vorderste, in der
   Lackiererei nach dem Parameter `regel` (E3, E4).
5. Material entnehmen und Bestand prüfen: Ein Zyklus wird abgebucht. Reicht der Rest nur noch für
   2 Zyklen und ist für die Station kein Auftrag offen, bestellt sie beim Stapler (R18, A9).
6. Bearbeiten (`bearbeitung…`): Die Dauer wird aus der Verteilung der Station gezogen, mit
   zusätzlicher Person mal 0,7 (M1). Sie wird am Fahrrad gespeichert, weil sie in die
   Herstellkosten eingeht (A4).
7. Person freigeben (`gibPersonFrei…`): Die Person ist sofort wieder frei, ohne Weg (R14, A6).
   Wartende Anforderungen werden bedient, danach versucht die Station das nächste Fahrrad.
8. Fahren (`fahrtNach…`): feste Wegezeit laut Datenblatt auf der Schiene, ohne Personal und ohne
   Kapazitätsgrenze (R15, A12).

Nach der Lackiererei sortiert `nachTyp` die Fahrräder zurück auf ihre Linie. Mit der Ankunft im
Fertigwarenlager (`lagerCity`, `lagerMtb`, `lagerEbike`) zählt das Fahrrad als fertig, verlässt
den WIP, und sofort startet ein neues Fahrrad dieses Typs (R3, A7, A8).

## Material und Gabelstapler

1. Eine Bestellung erzeugt einen Nachschubauftrag (`neuerAuftrag`).
2. Ist der Stapler frei, übernimmt er den Auftrag, sonst wartet der Auftrag in
   Eingangsreihenfolge (R20).
3. Fahrt Parkplatz → Zentrallager 5 Minuten, Beladen 1 Minute, Fahrt zur Station 5 Minuten,
   Entladen 1 Minute (DBE). Am Ende des Entladens, also in Minute 12, ist der Puffer vollständig
   aufgefüllt (R19, A3).
4. Rückfahrt zum Parkplatz 5 Minuten. Erst dort gilt der Auftrag als abgeschlossen und kostet
   20 € (R26). Danach prüft die Station, ob sie inzwischen erneut bestellen muss.

Das Zentrallager ist unbegrenzt, Lager sind als Variablen umgesetzt (R21; AUF, Abschn. 2).

## Schichtende und Bewertung (Minute 720)

Bei Minute 720 berechnet `schichtAbschliessen()` in Modul 4:

- verkauft je Typ = min(fertig im Lager, 30) (R22),
- HK je Fahrrad = (Material + Summe seiner Bearbeitungszeiten × 0,50 €/min) × 1,2 (R23, A4),
- Personalkosten = Pool × 60 €/h × 12 h, unabhängig von der Auslastung (R25),
- Logistikkosten = abgeschlossene Aufträge × 20 € (R26),
- Zusatzkosten = Pauschalen der gewählten Maßnahmen (DBL, Folie 6).

Im Ist ergibt sich als Mittel aus 30 Schichten: Erlös 72.307 € − HK 44.544 € − Personal 4.320 €
− Logistik 820 € = Schicht-DB 22.623 €.

## Halle in 2D und 3D

Die Halle ist reine Darstellung. Sie liest den Zustand des Modells und verändert ihn nie (E8).
Fahrräder bewegen sich auf den Schienen, der Stapler fährt auf gelb markierten Fahrgassen. Die
gezeichnete Weglänge spielt für die Rechnung keine Rolle, die Fahrzeiten bleiben die Vorgaben der
Aufgabe. Maßstab: 100 Pixel entsprechen 10 Metern. Maßstabstreue verlangt die Aufgabe nicht.

In Abbildung \ref{fig:halle} ist der Stapler bei Minute 160,5 auf der Nordgasse unterwegs zu S6.

![Halle 2D bei Minute 160,5 (Startwert 1)](../bilder/halle-2d.png){#fig:halle}

# Eingangsdaten {#sec:eingangsdaten}

Alle Zahlen für Ist und Maßnahmen stammen aus dem Datenblatt: Bearbeitungs- und Wegezeiten
(DBL, Folie 2), Logistikzeiten des Staplers (DBE), Kosten (DBL, Folie 4), Preise und Absatz
(DBL, Folie 5), Maßnahmen (DBL, Folie 6) und Messreihe S10 (DBL, Folie 7).

Für das Verständnis der Lackierregeln hilft eine eigene Rechnung mit mittleren
Bearbeitungszeiten nach der Formel aus AUF, Abschn. 3 (Tabelle \ref{tab:dbminute}).

| Typ | Material | mittlere Bearbeitungszeit | HK | Preis | DB je Stück | Lackierzeit S11 | DB je Lackierminute |
|-----------|-----:|------:|-------:|------:|-------:|-----:|------:|
| Citybike | 390 € | 30,0 min | 486,00 € | 800 € | 314,00 € | 9 min | 34,89 € |
| Mountainbike | 510 € | 37,0 min | 634,20 € | 1.200 € | 565,80 € | 12 min | 47,15 € |
| E-Bike | 1.125 € | 66,0 min | 1.389,62 € | 2.000 € | 610,38 € | 15 min | 40,69 € |

: Deckungsbeitrag je Stück und je Lackierminute, eigene Herleitung {#tab:dbminute}

Die Lackiererei ist im Ist zu 97 % ausgelastet und damit der Engpass. Ein Mountainbike bringt je
Lackierminute den höchsten Deckungsbeitrag, ein Citybike den niedrigsten. Daraus leitet sich die
empfohlene Reihenfolge in der Lackiererei ab.

# Annahmen {#sec:annahmen}

Jede Annahme nennt die Lücke in der Aufgabe, die Festlegung, die Begründung und die Wirkung auf
das Ergebnis. „Python-Vorprüfung“ bedeutet: gemessen mit der unabhängigen Python-Rechnung
(400 Schichten je Variante), nicht in AnyLogic.

**A1 · Verteilung S3 und S6.** Lücke: Bekannt ist nur der Mittelwert, 6,0 und 8,0 Minuten
(DBL, Folie 2). Festlegung: Dreiecksverteilung mit Minimum 0,8, Modus 0,95 und Maximum
1,25 × Mittelwert, also S3 4,8 / 5,7 / 7,5 und S6 6,4 / 7,6 / 10,0 Minuten. Begründung: Sechs der
sieben übrigen Linienstationen folgen im Datenblatt genau diesem Muster. Der Mittelwert bleibt
exakt erhalten, die Bearbeitung streut nach unten begrenzt und hat eher Ausreißer nach oben.
Wirkung (AnyLogic): Mit konstanter, gleichverteilter, Erlang-2- oder exponentieller Verteilung
liegt der Ist-DB zwischen 22.465 € und 22.673 € (Dreieck: 22.623 €). Der Vorteil der Empfehlung
bleibt zwischen +9.742 € und +9.887 €. Die Wahl ist unkritisch.

**A2 · Verteilung S10.** Lücke: 50 Messwerte, keine Verteilung vorgegeben (DBL, Folie 7).
Festlegung: verschobene Gamma-Verteilung mit Untergrenze 13,74 min, Form 3,52 und Skala 1,50
(Mittel ≈ 19,0 min). Begründung: Von sieben geprüften Kandidaten ist sie der einzige, den alle
drei Anpassungstests (Kolmogorow-Smirnow, Anderson-Darling, Chi-Quadrat, Niveau 5 %) nicht
ablehnen. Die Untergrenze ist als Mindestdauer plausibel. Schwäche: Der obere Rand wird leicht
unterschätzt. Wirkung (AnyLogic): Direktes Ziehen aus der Messreihe ergibt +9.761 €, ein
konstanter Mittelwert +9.885 € Vorteil der Empfehlung (Gamma: +9.944 €). Unkritisch.

**A3 · Fahrt des Staplers.** Die nachgereichte Folie 3 gliedert die 17 Minuten in 5 Minuten Fahrt,
1 Minute Beladen, 5 Minuten Fahrt, 1 Minute Entladen und 5 Minuten Rückfahrt (DBE). Das Modell
bildet die fünf Schritte einzeln ab. Offen bleibt, ob „beim Entladen wird aufgefüllt“ den Anfang
oder das Ende des Entladens meint. Festlegung: Auffüllen am Ende des Entladens (Minute 12), weil
die Ware dann abgeladen ist. Wirkung (Python-Referenz, 400 Schichten gepaart): Auffüllen schon in
Minute 11 ändert den Schicht-DB nicht gesichert (Ist +17 ± 21 €, Empfehlung −1 ± 7 €).
Abgeschlossen ist der Auftrag am Parkplatz, weil die Fahrt erst dort endet. Erst dann kostet er
20 €, und die Station darf neu bestellen.

**A4 · Bearbeitungszeiten in den Herstellkosten.** Lücke: Das Rechenbeispiel der Aufgabe nutzt
Mittelwerte, die Formel spricht von der „Summe der Bearbeitungszeiten“ (AUF, Abschn. 3).
Festlegung: Jedes Fahrrad trägt seine tatsächlich gezogenen Zeiten. Begründung: Das entspricht
der Formel und macht sichtbar, dass eine zusätzliche Person auch Maschinenzeit spart. Wirkung:
keine auf die Ausbringung, auf den DB nur Zufallsschwankung.

**A5 · Zusätzliche Person an mehreren Stationen.** Lücke: Ist das erlaubt? Festlegung: ja, je
Station 900 €. Der zweite Arbeitsplatz ist dagegen nur an einer Station und nie in S11 möglich.
Begründung: Nur beim zweiten Arbeitsplatz steht die Einschränkung ausdrücklich in der Aufgabe
(AUF, Abschn. 4). Wirkung: nur in Soll-Szenarien, die Empfehlung nutzt eine einzige Zusatzperson.

**A6 · Wege des Personals.** Festlegung: Eine Person wechselt ohne Zeitverlust die Station.
Begründung: „Eine Person ist nur während der Bearbeitung an eine Station gebunden“ (AUF,
Abschn. 2).

**A7 · Nachschub an Rahmen.** Lücke: Die Aufgabe nennt keinen Ankunftsprozess. Festlegung: Rahmen
sind unbegrenzt vorhanden. Sobald je Typ weniger Fahrräder als das WIP-Limit im Prozess sind,
startet sofort ein neues an der ersten Station. Begründung: die einzige Lesart, bei der das
WIP-Limit die Linie steuert. Wirkung: Grundlage der Validierung, die Kontrollzahlen werden auf
0,2 % getroffen.

**A8 · Ende des WIP.** Festlegung: Ein Fahrrad zählt bis zur Ankunft im Fertigwarenlager zum WIP,
also einschließlich der letzten Wegezeit. Begründung: „Unfertig“ endet dort, wo gezählt wird
(R3). Wirkung (Python-Vorprüfung): Freigabe schon am Ende der letzten Station ändert das Ergebnis
um weniger als 0,1 %.

**A9 · Zeitpunkt der Bestellung.** Festlegung: Material wird zu Beginn der Bearbeitung entnommen.
Direkt danach gilt: Bestand höchstens 2 Zyklen und kein offener Auftrag führt zur Bestellung. Nach
Abschluss eines Auftrags wird erneut geprüft. Begründung: wörtliche Umsetzung von „Reicht der
Bestand nur noch für 2 Zyklen, bestellt die Station“ (AUF, Abschn. 2).

**A10 · Erst Material, dann Person.** Festlegung: Die Station fordert erst eine Person an, wenn
Platz und Material vorhanden sind. Begründung: Sonst stünde eine Person an einer Station ohne
Material, obwohl sie laut Aufgabe nur während der Bearbeitung gebunden ist. Wirkung: im Ist keine
(Personal zu 60 % ausgelastet), bei kleinem Pool relevant.

**A11 · Zuteilung einer frei werdenden Person.** Festlegung: Die Station, die zuerst angefordert
hat, erhält die Person (FIFO). Eine Anforderung über zwei Personen wird nicht überholt.
Begründung: einfachste Regel ohne Bevorzugung, entspricht dem Standardverhalten des
AnyLogic-Ressourcenpools. Wirkung: erst bei knappem Personal spürbar.

**A12 · Schienen.** Festlegung: unbegrenzte Kapazität, Fahrräder behindern sich nicht.
Begründung: Die Aufgabe nennt nur Wegezeiten (DBL, Folie 2).

# Modellentscheidungen {#sec:entscheidungen}

**E1 · Ein Modell für Ist und alle Maßnahmen.** Jede Maßnahme ist ein Parameter, dessen
Standardwert das Ist ist. Ein Fehler im Ist wäre damit auch in jedem Soll sichtbar, und Ist und
Soll unterscheiden sich nur in den Parametern.

**E2 · Lager als Variablen.** Puffer und Zentrallager sind Zahlen, keine Lagerblöcke. Die Aufgabe
erlaubt das (AUF, Abschn. 2), und das Flussdiagramm bleibt übersichtlich.

**E3 · Personalzuteilung und Lackierwahl beim Arbeitsbeginn.** In einer realen Lackiererei wird
der Lackierer frei, sieht die wartenden Fahrräder und nimmt das nach der Regel wichtigste. Erst
dann kommt das Fahrrad in die Kabine. So bildet das Modell es ab: Die Station meldet einen freien
Platz mit Material an (`anfordern()`, A10). Freie Personen werden in Anforderungsfolge vergeben
(`personalVerteilen()`, A11), mit Zusatzperson zwei auf einmal (M1). Erst mit der Person wird das
Fahrrad gewählt, an S11 mit `waehleLack()` in `beginnen()`. Die Blöcke `belegePerson…` und
`gibPersonFrei…` zeigen das im Fluss und liefern Animation und Auslastung.

Geprüfte Alternative: Mit reinen Standardblöcken (Warteschlange mit Priorität, dann Belegung des
Arbeitsplatzes und der Person) wählt die Warteschlange das Fahrrad bereits, wenn die Kabine frei
wird. Bei knappem Personal wartet es dann in der Kabine, und ein inzwischen eingetroffenes
wichtigeres Fahrrad kommt zu spät. Diese Variante wurde vollständig gebaut und gerechnet. Sie hielt
alle Regeln ein, kostete aber je Schicht bis zu 858 € Deckungsbeitrag (zweite Kabine), bei der
Empfehlung 79 €. Weil sie keinem realen Ablauf entspricht und das Ergebnis nur durch die
Blockreihenfolge verschlechtert, wurde sie verworfen.

**E4 · Lackierregeln.** Neben FIFO gibt es drei Regeln (M7), bei Gleichstand gilt jeweils FIFO:

- `kuerzeste`: kürzeste mittlere Lackierzeit zuerst (Citybike vor Mountainbike vor E-Bike),
- `db_lackminute`: höchster Deckungsbeitrag je Lackierminute zuerst (Mountainbike vor E-Bike vor
  Citybike, Tabelle \ref{tab:dbminute}). Die Kennzahl berücksichtigt Zusatzperson und
  Sensitivitätsparameter,
- `absatz`: wie `db_lackminute`, aber ein Typ, von dem bereits 30 Fahrräder in die Lackierung
  gegangen sind, stellt sich hinten an. Über 30 Stück hinaus bringt ein Fahrrad keinen Erlös
  (R22). Ohne diese Grenze lackiert `db_lackminute` weiter Mountainbikes, die niemand kauft.

**E5 · Zufallszahlen und gepaarter Vergleich.** Jede Variante läuft mit den Startwerten 1 bis 30.
Schicht 7 im Ist und Schicht 7 in der Empfehlung verwenden also dieselben Zufallszahlen
(gemeinsame Zufallszahlen). Verglichen wird je Startwert die Differenz. Das verkleinert das
Intervall der Differenz deutlich, beim zweiten Arbeitsplatz zum Beispiel auf ±42 € statt rund
±150 €. Der Startwert wird vor dem Setzen gemischt (SplitMix64), damit aufeinanderfolgende
Startwerte keine ähnlich beginnenden Zufallsfolgen erzeugen. Das Intervall ist ein
95-%-t-Intervall über 30 unabhängige Schichten.

**E6 · Zweite, unabhängige Rechnung.** Alle Regeln sind zusätzlich in einer Python-Simulation
umgesetzt (Referenz). AnyLogic und Referenz werden gegeneinander getestet: Mittelwerte statistisch
(größter t-Wert 2,32 über 66 Tabellenzeilen), außerdem wird jedes Ereignis einer Schicht
protokolliert und gegen alle Regeln geprüft (0 Regelverstöße). Eine absichtlich fehlerhafte
Modellfassung fällt bei diesen Prüfungen durch.

**E7 · Systematische Suche der Empfehlung.** Die Empfehlung ist das Ergebnis einer dreistufigen
Suche über 28.672 Kombinationen aus Pool, WIP-Limits, Zusatzpersonen, Puffer und Lackierregel.
Jede Stufe rechnet auf neuen Startwerten, damit Auswahl und Bewertung getrennt sind und kein
Glückstreffer gewinnt. Die Suche ist als Experiment `Kombinationssuche` im Modell enthalten und
in Abschnitt \ref{sec:suchweg} beschrieben.

**E8 · Darstellung getrennt von der Rechnung.** Halle, 3D und Diagramme lesen nur. Fahrräder
werden in der Halle versetzt, ohne ein Ereignis auszulösen. Nachweis: Ein Modell mit Halle und
eines ohne rechnen in allen Experimenten jede Ergebniszeile und jedes Ereignis identisch. Deshalb
ändern auch die Fahrgassen des Staplers kein Ergebnis.

**E9 · Auslastung nur bis Schichtende.** Eine Bearbeitung, die über Minute 720 hinausläuft, zählt
nur bis 720. Sonst läge die Auslastung über 100 %.

# Ergebnisse {#sec:ergebnisse}

Alle Werte sind Mittelwert ± Halbbreite des 95-%-Konfidenzintervalls aus 30 Schichten.
„Differenz“ ist gepaart gegen die Bezugszeile (E5). „Gesichert besser“ heißt, das Intervall der
Differenz liegt vollständig über null.

## Lackierregeln und einzelne Maßnahmen

| Variante | Schicht-DB | Differenz zum Ist |
|----------------------------------------|----------------:|----------------:|
| Ist (FIFO) | 22.623 ± 102 € | |
| Regel kürzeste Lackierzeit | 20.650 ± 117 € | −1.973 ± 170 € |
| Regel DB je Lackierminute | 22.069 ± 198 € | −554 ± 249 € |
| Regel DB je Lackierminute mit Absatzgrenze | 23.654 ± 160 € | +1.032 ± 190 € |
| Zusätzliche Person S11 | 26.512 ± 118 € | +3.890 ± 165 € |
| Zweiter Arbeitsplatz S8 | 18.094 ± 105 € | −4.528 ± 42 € |
| Zweite Lackierkabine | 18.242 ± 119 € | −4.381 ± 163 € |
| Zweiter Gabelstapler | 19.822 ± 71 € | −2.801 ± 94 € |
| Pufferlager 10 Zyklen | 21.985 ± 72 € | −638 ± 94 € |
| WIP-Limit 6 je Typ | 22.410 ± 81 € | −213 ± 126 € |
| Personalpool 4 | 23.577 ± 150 € | +954 ± 162 € |

: Lackierregeln und einzelne Maßnahmen (Experiment „Massnahmenvergleich“) {#tab:massnahmen}

Einzeln lohnen sich nur die Zusatzperson in der Lackiererei, die Absatzregel und ein kleinerer
Pool. Die drei Investitionen verlieren deutlich. Die zweite Kabine verdoppelt zwar den Engpass,
kostet aber 9.000 € und bindet eine weitere Person. Der Stapler ist im Ist zu 98 % ausgelastet,
ein zweiter bringt dennoch keine Mehrausbringung, die seine 2.500 € trägt.

## Personal-Sweetspot

| Pool | Ist: Schicht-DB | Soll: Empfehlung mit diesem Pool |
|------:|----------------:|----------------:|
| 2 | 12.261 ± 136 € | |
| 3 | 19.337 ± 162 € | |
| 4 | **23.577 ± 150 €** | 21.321 ± 157 € |
| 5 | 23.280 ± 85 € | 26.677 ± 145 € |
| 6 | 22.623 ± 102 € | 31.295 ± 189 € |
| 7 | 21.875 ± 101 € | **32.567 ± 99 €** |
| 8 | 21.155 ± 101 € | 32.139 ± 85 € |
| 9 | | 31.419 ± 86 € |

: Personal-Sweetspot im Ist und im Soll (Experimente „Personalvergleich“ und „Sollkonzept“) {#tab:personal}

Im Ist sind 4 Personen am besten, weil die Lackiererei ohnehin bremst und jede weitere Person
720 € je Schicht kostet. Im Soll braucht die Zusatzperson in S11 zwei Personen gleichzeitig, und
die Linien laufen schneller. Dann sind 7 Personen am besten. Pool 8 ist gesichert schlechter
(−428 ± 126 €).

## Zerlegung der Empfehlung

| Variante | Differenz zur Empfehlung |
|----------------------------------------------------|----------------:|
| ohne Zusatzperson S11 | −10.557 ± 145 € |
| ohne Puffer 10 | −5.926 ± 286 € |
| mit WIP 3 / 3 / 3 | −2.634 ± 200 € |
| mit FIFO | −4.719 ± 149 € |
| mit Regel DB je Lackierminute ohne Absatzgrenze | −4.425 ± 124 € |
| mit Regel kürzeste Lackierzeit | −19.514 ± 201 € |
| zusätzlich zweite Lackierkabine | −6.065 ± 193 € |
| zusätzlich zweiter Stapler | −2.526 ± 35 € |

: Beitrag jedes Bausteins der Empfehlung (Experiment „Sollkonzept“) {#tab:zerlegung}

Jeder Baustein trägt gesichert zum Ergebnis bei. Der Puffer 10 lohnt sich erst in Kombination
(einzeln −638 €): Mit Zusatzperson und höherem WIP laufen mehr Fahrräder durch, dann spart der
größere Puffer Staplerfahrten und Wartezeit auf Material. Das bestätigt den Hinweis der Aufgabe,
dass sich viele Maßnahmen erst in Kombination rechnen. Das Citybike hat in der Empfehlung eine
lange Durchlaufzeit (274 statt 93 Minuten), weil es in der Lackiererei hinten ansteht. Das ist
gewollt, denn es bringt je Lackierminute am wenigsten.

## Sensitivität

| Bedingung | Ist | Empfehlung | Vorteil der Empfehlung |
|---------------------------------|----------:|----------:|---------------:|
| Materialpreise −20 % | 31.242 € | 45.635 € | +14.392 ± 209 € |
| Materialpreise +20 % | 14.003 € | 16.861 € | +2.858 ± 117 € |
| Lackierzeit S11 −20 % | 26.731 € | 36.846 € | +10.114 ± 202 € |
| Lackierzeit S11 +20 % | 17.779 € | 26.152 € | +8.374 ± 141 € |
| S3/S6 konstant | 22.673 € | 32.536 € | +9.863 ± 134 € |
| S3/S6 gleichverteilt ±20 % | 22.640 € | 32.528 € | +9.887 ± 151 € |
| S3/S6 Erlang-2 | 22.494 € | 32.236 € | +9.742 ± 169 € |
| S3/S6 exponentiell | 22.465 € | 32.250 € | +9.785 ± 237 € |
| S10 aus der Messreihe | 22.697 € | 32.458 € | +9.761 ± 137 € |
| S10 konstant | 22.702 € | 32.587 € | +9.885 ± 111 € |

: Ist und Empfehlung unter veränderten Bedingungen (Experiment „Sensitivitaet“) {#tab:sensitivitaet}

## Kippbedingungen

- Preise der Maßnahmen (AnyLogic): Die Zusatzperson S11 lohnt sich bis zu einer Pauschale von rund
  11.460 € (heute 900 €), Puffer 10 bis rund 7.130 € (heute 1.200 €), die siebte Person bis rund
  1.990 € je Schicht (heute 720 €).
- Materialpreise: Bei +20 % schrumpft der Vorteil auf rund 2.860 €, bleibt aber gesichert. Laut
  Python-Referenz wäre ab etwa +18 % Pool 6 statt 7 und ab etwa +19 % WIP 3 / 3 / 3 besser. Die
  Empfehlung bleibt dann besser als das Ist, ist aber nicht mehr die beste Kombination.
- Lackierzeit: Laut Python-Referenz lohnt die Zusatzperson in S11 nicht mehr, wenn die Lackierung
  weniger als etwa 61 % der heutigen Zeit braucht. Dann ist S11 kein Engpass mehr.
- Verteilungswahl S3, S6, S10: kippt die Empfehlung nicht (Tabelle \ref{tab:sensitivitaet}).

Abbildung \ref{fig:diagramme} zeigt die geforderten Diagramme für eine Einzelschicht.

![Ansicht „Diagramme“ nach Schichtende einer Einzelschicht (Startwert 1)](../bilder/diagramme.png){#fig:diagramme}

# Verifikation und Validierung {#sec:verifikation}

Validiert wird gegen die Kontrollzahlen des Datenblatts (AUF, Abschn. 5; DBL, Folie 1) mit
400 AnyLogic-Schichten im Ist mit FIFO.

| Typ | Soll laut Datenblatt | Modell | Abweichung |
|------------------|------:|------:|------:|
| Citybike | 21,7 | 21,69 | −0,06 % |
| Mountainbike | 20,9 | 20,90 | 0,00 % |
| E-Bike | 15,0 | 14,98 | −0,17 % |

: Ausbringung je Schicht im Ist gegen die Kontrollzahlen {#tab:validierung}

Zulässig sind 10 % Abweichung, das interne Ziel lag bei 2 %. Weitere Prüfungen der Verifikation:

- Jede Regel R1–R27 und M1–M8 hat einen automatischen Test, insgesamt 231 Tests,
  alle bestanden.
- Die Ereignisprotokolle von 19 Szenarien wurden gegen alle Regeln geprüft, ohne Verstoß. Geprüft
  wird etwa, dass nie mehr als das WIP-Limit je Typ im Prozess ist, keine Bearbeitung ohne
  Material beginnt und nie mehr Personen gebunden sind als im Pool.
- Alle Tabellenexperimente wurden gegen je 100 Läufe der Python-Referenz geprüft, ohne auffälligen
  Unterschied (größter t-Wert 2,32).
- Absichtlich eingebaute Fehler werden von den Prüfungen erkannt.
- Die Darstellung ändert nichts: Modell mit und ohne Halle rechnen identisch (E8).

# Grenzen des Modells {#sec:grenzen}

Folgende Vereinfachungen ergeben sich aus der Aufgabe:

- Jede Schicht beginnt ohne Vorgeschichte, mit leerer Linie und vollen Puffern.
- Es gibt keine Ausfälle, keinen Ausschuss, keine Rüstzeiten und keine Pausen.
- Das Personal hat keine Wege und keine Qualifikationen, die Schienen keine Kapazitätsgrenze.
- Der Markt nimmt bis zu 30 Fahrräder je Typ sicher ab, darüber nichts.

# Fazit und Handlungsempfehlung {#sec:fazit}

## Handlungsempfehlung

Das Modell empfiehlt der Geschäftsführung fünf Bausteine, die nur zusammen ihre volle Wirkung
entfalten:

1. eine zusätzliche Person in der Lackiererei S11 (Pauschale 900 €),
2. die Lackierregel „DB je Lackierminute mit Absatzgrenze“ (kostenlos),
3. das Pufferlager auf 10 Zyklen vergrößern (1.200 €),
4. die WIP-Limits auf 6 / 3 / 5 setzen (kostenlos),
5. den Personalpool auf 7 Personen erhöhen (720 € je Schicht).

Damit steigt der Schicht-DB von 22.623 € auf 32.567 €, gepaart um +9.944 € ± 157 € je Schicht.
Die drei Investitionen zweite Kabine, zweiter Stapler und zweiter Arbeitsplatz sind nicht zu
empfehlen. Die Empfehlung bleibt unter allen geprüften Bedingungen gesichert besser als das Ist.
Erst deutlich teureres Material oder eine viel schnellere Lackierung machen eine andere Kombination
besser.

## Vorschlag: Suchweg der Empfehlung im Modell nachrechnen {#sec:suchweg}

Die Empfehlung stammt nicht aus dem Probieren einzelner Varianten, sondern aus einer
systematischen Suche über alle zulässigen Kombinationen der Maßnahmen (E7). Damit dieser Suchweg
nicht nur behauptet, sondern im Modell selbst nachvollziehbar ist, enthält das Modell das
Experiment `Kombinationssuche`. Es zeigt beim Öffnen das gespeicherte Ergebnis unseres Laufs vom
30.11.2026 und kann jederzeit neu gestartet werden. Ein vollständiger Lauf umfasst
866.460 Läufe zu je einer Schicht und dauerte auf unserem Server rund 3,7 Stunden, auf langsameren Rechnern
deutlich länger. Das Experiment warnt vor dem Start darauf hin.

Die Suche verläuft in drei Stufen. Jede Stufe rechnet auf neuen Startwerten, damit die Auswahl
der Kandidaten und ihre Bewertung getrennt sind und kein zufälliger Ausreißer gewinnt.

| Stufe | Umfang | Startwerte | Ergebnis |
|--------------|--------------------------------|----------------|--------------------------|
| 1 · Raster | alle 28.672 Kombinationen aus Pool 2–8, WIP 3–6 je Typ, vier Lackierregeln sowie mit oder ohne Zusatzperson S11, Puffer 10, zweite Kabine und zweiten Stapler, je 30 Schichten | 1–30 | beste Kombination 32.567 € je Schicht, Ist-Zustand auf Rang 5.426 |
| 2 · Nachbewertung | Ist-Zustand und die 25 besten Kombinationen aus Stufe 1, je 100 Schichten | 1001–1100 | Empfehlung 32.530&nbsp;±&nbsp;48&nbsp;€, Vorteil zum Ist gepaart +9.841&nbsp;±&nbsp;72&nbsp;€ |
| 3 · Gegenprobe | Empfehlung und jede ihrer 33 Einzeländerungen, je 100 Schichten | 2001–2100 | keine Einzeländerung gesichert besser |

: Stufen der Kombinationssuche (Experiment „Kombinationssuche“, Lauf vom 30.11.2026) {#tab:suche}

Stufe 2 und 3 wählt das Experiment selbst aus dem Ergebnis der vorigen Stufe, es gibt keine fest
hinterlegte Kandidatenliste. Die Gegenprobe ändert jeweils genau einen Baustein der Empfehlung:
andere Lackierregel, Pool 6 oder 8, eine weitere Zusatzperson an S1 bis S10 oder keine in S11, zweiter
Arbeitsplatz an einer der Stationen S1 bis S10, zweite Kabine, zweiter Stapler, ohne Puffer 10
oder ein WIP-Limit um eins verändert. Jede dieser Änderungen ist gesichert schlechter, am
knappsten WIP E-Bike 4 (−141 ± 79 €) und Pool 8 (−323 ± 69 €). Die Empfehlung ist damit ein
lokales Optimum und kein Zufallstreffer.

Die gleiche Suche wurde unabhängig mit der Python-Referenz gerechnet (E6). Beide Rechnungen
kommen zur selben Empfehlung. Von den 25 besten Kombinationen der Stufe 1 stimmen 22 überein,
die übrigen drei liegen in beiden Rechnungen knapp an der Grenze zu Rang 25. Das ist bei
unterschiedlichen Zufallszahlenströmen zu erwarten.

Vorschlag: Wer die Herleitung der Empfehlung prüfen möchte, öffnet das Experiment
`Kombinationssuche`. Die drei Tabellen und das Fazit je Stufe sind ohne Rechenzeit sichtbar. Ein
eigener Lauf bestätigt das Ergebnis mit den Mitteln des Modells, ist aber wegen der Laufzeit eher
für eine Nachprüfung über Nacht geeignet als für die Präsentation.

```{=latex}
\anhangbeginnen
```

# Regelkatalog {#sec:regelkatalog}

<!-- REGELKATALOG -->

# Arbeitsteilung {#sec:arbeitsteilung}

Die Gruppe trägt ein, wer welche Aufgaben übernommen hat. Die Angaben stimmen mit der Pflichtfolie
„Arbeitsteilung“ der Präsentation überein (HIN).

| Gruppenmitglied | Aufgaben |
|-------------------------|----------------------------------------------------------|
| \platzhalter{Name} | \platzhalter{Aufgaben} |
| \platzhalter{Name} | \platzhalter{Aufgaben} |
| \platzhalter{Name} | \platzhalter{Aufgaben} |
| \platzhalter{Name} | \platzhalter{Aufgaben} |

: Arbeitsteilung in der Gruppe {#tab:arbeitsteilung}

# Nachweis der KI-Nutzung {#sec:ki}

Die Aufgabenstellung verlangt, den KI-Einsatz im Modell und in der Abgabe zu kennzeichnen und die
Anfragen zu dokumentieren (AUF, Abschn. 6). KI wurde nicht nur zur Formulierung, sondern zur
Erzeugung von Inhalten eingesetzt. Tabelle \ref{tab:ki} nennt Werkzeug, Umfang und Prüfung.

| Angabe | Inhalt |
|-------------------------|----------------------------------------------------------|
| Werkzeug | Hermes, ein KI-Agent auf einem eigenen Server, bedient über Chat |
| Sprachmodelle | `claude-fable-5-2` und `claude-opus-5-5` (Anthropic), für einzelne Prüfungen weitere Modelle |
| Zeitraum | November 2026 |
| Erzeugt mit KI | Modellgenerator und AnyLogic-Modelldatei, Python-Referenzrechnung, automatische Tests, Auswertungen, Entwürfe von Präsentation und Dokumentation einschließlich dieses Dokuments |
| Prüfung | unabhängige Python-Rechnung gegen jede AnyLogic-Zahl, Kontrollzahlen des Datenblatts, Regelprüfung aller Ereignisse, absichtlich eingebaute Fehler, Start und Abnahme des Modells durch die Gruppe unter Windows |
| Protokoll | Wortlaut der Anfragen im Projektarchiv (`doku/ki/anfragen.md`), Modellentscheidungen mit Anlass und Korrektur in `doku/entscheidungen/` |

: Werkzeug, Umfang und Prüfung des KI-Einsatzes {#tab:ki}

# Begriffe {#sec:begriffe}

| Begriff | Bedeutung |
|-------------------------|----------------------------------------------------------|
| Schicht-DB | Deckungsbeitrag einer Schicht nach der Formel aus AUF, Abschn. 3 |
| Replikation | eine Schicht mit eigenem Zufallsstartwert |
| 95-%-Konfidenzintervall | Bereich, der den wahren Mittelwert mit 95 % Sicherheit überdeckt. „22.623 ± 102 €“ heißt 22.521 € bis 22.725 € |
| gesichert besser | das Intervall der Differenz liegt vollständig über null |
| Engpass | die Station, die die Ausbringung begrenzt |
| gemeinsame Zufallszahlen | Varianten werden mit denselben Startwerten gerechnet und je Startwert verglichen |
| Sensitivitätsanalyse | Prüfung, ob die Empfehlung unter veränderten Annahmen hält |
| Kippbedingung | Bedingung, unter der eine andere Empfehlung besser wäre |
| Zwillingslauf | dieselbe Schicht mit und ohne Animation, Ergebnis muss identisch sein |

: Begriffe {#tab:begriffe}

```{=latex}
\clearpage
```

# Quellenverzeichnis {.unnumbered}

```{=latex}
\begin{list}{}{\leftmargin=1.6cm\labelwidth=1.3cm\labelsep=0.3cm\itemsep=0.5\baselineskip\raggedright\renewcommand{\makelabel}[1]{#1\hfil}}
\item[AUF] Hochschule Hannover (2026): Simulation ökonomischer Systeme (SöS) – Projektaufgabe
  Fahrradmanufaktur Müller GmbH, Standort Hannover. Lehrunterlage zum Modul MDT-303-01,
  Wintersemester 2026/27, 4 Seiten, unveröffentlicht.
\item[DBE] Hochschule Hannover (2026): Datenblatt zur Simulationsstudie SöS, Folie 3:
  Logistikzeiten Gabelstapler. Nachgereichte Ergänzung zum Datenblatt, 1 Seite, unveröffentlicht.
\item[DBL] Hochschule Hannover (2026): Fahrradmanufaktur Müller GmbH – Datenblatt zur
  Simulationsstudie SöS. Folien 1, 2 und 4 bis 7 (Foliennummer laut Fußzeile), Lehrunterlage zum
  Modul MDT-303-01, unveröffentlicht.
\item[HIN] Hochschule Hannover (2026): Hinweis zur Abgabe der Prüfungsleistung, Simulation
  ökonomischer Systeme. Lehrunterlage zum Modul MDT-303-01, 1 Seite, unveröffentlicht.
\end{list}
```
