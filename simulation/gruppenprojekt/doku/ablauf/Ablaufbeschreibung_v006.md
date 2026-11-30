---
title: "Fahrradmanufaktur Müller GmbH · Ablaufbeschreibung des Simulationsmodells"
subtitle: "Modell-v013 · Stand 30.11.2026 · Arbeitsunterlage für die Gruppe"
---

# Worum es geht

Die Fahrradmanufaktur Müller GmbH fertigt in Hannover Citybikes, Mountainbikes und E-Bikes auf
drei Linien, die sich eine Lackiererei (S11) teilen. Die Geschäftsführung will wissen, welchen
Deckungsbeitrag eine Schicht von 720 Minuten heute bringt (Schicht-DB) und wie er steigt.

Dieses Dokument erklärt das AnyLogic-Modell so, dass jede Person der Gruppe es öffnen, bedienen
und jeden Teil selbst erklären kann. Es beschreibt den Ablauf im Modell, alle Annahmen mit
Begründung, die Entscheidungen beim Bau und die Ergebnisse. Laut Hinweis zur Abgabe ist eine
gesonderte schriftliche Dokumentation nicht gefordert. Das Dokument ist für uns, nicht für die
Abgabe.

Quellen sind die Aufgabenstellung (im Folgenden AUF), das Datenblatt Typ 7 (DB) und der Hinweis
zur Abgabe (HIN). Alle Zahlen in Abschnitt 8 stammen aus AnyLogic-Läufen. Zahlen aus der Python-Referenzrechnung sind ausdrücklich als
solche markiert.

## Das Ergebnis in Kürze

| | Ist (FIFO, 6 Personen) | Empfehlung |
|---|---|---|
| Schicht-DB, Mittel ± 95-%-Konfidenzintervall, je 30 Schichten | 22.623 € ± 102 € | 32.567 € ± 99 € |
| Veränderung zum Ist, gepaart | | **+9.944 € ± 157 €** |
| Ausbringung City / MTB / E-Bike | 21,7 / 20,9 / 14,9 | 15,3 / 31,2 / 30,0 |
| Auslastung Lackiererei / Personal / Stapler | 97 % / 60 % / 98 % | 96 % / 84 % / 65 % |

Die Empfehlung besteht aus fünf Bausteinen: **Personalpool 7, eine zusätzliche Person in der
Lackiererei S11, Pufferlager 10 Zyklen, WIP-Limit 6 / 3 / 5 (City / MTB / E-Bike) und in der
Lackiererei die Regel „DB je Lackierminute mit Absatzgrenze“**. Keine der drei Investitionen
(zweite Kabine, zweiter Stapler, zweiter Arbeitsplatz) lohnt sich, auch nicht zusätzlich zur
Empfehlung. Die Empfehlung bleibt unter allen zehn geprüften Sensitivitätsbedingungen gesichert
besser als das Ist.

# Ist das Modell vollständig?

**Ja, für den Modellteil.** Alle Anforderungen an das Simulationsmodell aus der
Aufgabenstellung und dem Hinweis zur Abgabe sind umgesetzt und belegt. Offen sind nur die Teile,
die nicht zum Modell gehören (Präsentation, Abgabe-ZIP), und eine formale Startprobe aus der
fertigen ZIP-Datei.

| Anforderung | Quelle | Stand | Beleg |
|---|---|---|---|
| Ist-Prozess nach allen Regeln (Schicht, WIP, Stationen, Personal, Transport, Material, Absatz) | AUF 2 | erfüllt | Regelkatalog R1–R22, jede Regel mit Modellelement und Test |
| Schicht-DB nach Formel | AUF 3 | erfüllt | R23–R27, Rechenbeispiel Citybike 486 € HK nachgerechnet |
| Alle Maßnahmen des Datenblatts einzeln und kombiniert einstellbar | AUF 4 | erfüllt | Parameter M1–M8 im Startbildschirm, Eingabeprüfung |
| Dreiecksverteilungen mit richtiger Parameterreihenfolge | AUF 5 | erfüllt | AnyLogic erwartet `triangular(min, max, modus)`, Test auf Stichprobenmittel |
| Verteilung S3, S6 gewählt und begründet | AUF 5 | erfüllt | Annahme A1, Sensitivität mit vier anderen Verteilungen |
| Verteilung S10 an 50 Messwerte angepasst und begründet | AUF 5 | erfüllt | Annahme A2, drei Anpassungstests |
| Jede Aussage mit ≥ 30 Replikationen, Mittelwert und 95-%-Intervall | AUF 5 | erfüllt | alle Experimente mit 30 Schichten, Intervall in jeder Tabelle |
| Validierung: Ausbringung je Typ höchstens 10 % neben 21,7 / 20,9 / 15,0 | AUF 5, DB 1 | erfüllt, Abweichung höchstens 0,17 % | 400 AnyLogic-Schichten, Abschnitt 9 |
| Diagramme: Ausbringung, Durchlaufzeit je Typ, Auslastung Stationen, Personal, Stapler, Kostenarten, Schicht-DB | AUF 6 | erfüllt | Ansicht „Diagramme“, sieben Diagramme |
| 3D: Logistik, Transport und Produktion erkennbar | AUF 6 | erfüllt | Halle 2D und 3D mit fünf Kameras |
| Szenarien: Ist FIFO, zwei weitere Regeln, Personal-Sweetspot Ist und Soll, drei Investitionen, Sensitivität | AUF 6 | erfüllt, jeweils mehr als gefordert | drei Regeln, Pool 2–8 und 4–9, drei Investitionen einzeln und kombiniert, zehn Bedingungen |
| Kommentar in jedem Block, verständliche Umsetzung | HIN „Nachvollziehbarkeit“ | erfüllt | 71 von 71 Blöcken mit Beschreibung, vier Modulbereiche |
| Modell startet ohne Fehler | HIN | erfüllt | Alle Experimente starten ohne Fehlermeldung |
| Präsentation und Arbeitsteilung | AUF 6, HIN | offen | folgt |

# Das Modell öffnen und bedienen

**Voraussetzung:** AnyLogic PLE 8.9 (kostenlose Version). Den Ordner vollständig kopieren. Der
Unterordner `3d` muss neben `Fahrradmanufaktur.alp` liegen, sonst fehlen die 3D-Figuren.

**Öffnen:** `Fahrradmanufaktur.alp` in AnyLogic öffnen. Links im Projektbaum stehen die
Agententypen (`Main`, `Fahrrad`, `Mitarbeiter`, `Gabelstapler`, `Nachschubauftrag`) und fünf
Experimente. Rechtsklick auf ein Experiment, dann „Ausführen“.

## Fünf Experimente: welches wofür

| Experiment | Wofür geeignet | Was man sieht |
|---|---|---|
| `Simulation` | Eine Schicht ansehen, Animation zeigen, eine Maßnahme ausprobieren | Startbildschirm mit Voreinstellungen, danach Fluss, Halle 2D/3D, Diagramme |
| `Massnahmenvergleich` | Ist gegen jede einzelne Maßnahme und gegen die drei anderen Lackierregeln | Tabelle mit 11 Varianten × 30 Schichten, Schicht-DB mit Intervall und Differenz zum Ist |
| `Personalvergleich` | Personal-Sweetspot im Ist | Pool 2 bis 8, sonst Ist, je 30 Schichten |
| `Sollkonzept` | Empfehlung belegen und zerlegen | Empfehlung, Empfehlung ohne je einen Baustein, mit anderem Pool (4–9), mit zusätzlicher Investition |
| `Sensitivitaet` | Kippt die Empfehlung? | Ist und Empfehlung unter zehn veränderten Bedingungen, je 30 Schichten |

Für die Präsentation wichtig: **Die Animation ist zum Verstehen da, die Aussagen kommen aus den
vier Tabellenexperimenten.** Eine einzelne Schicht ist Zufall. Erst 30 Schichten mit Intervall
belegen eine Aussage.

## Startbildschirm (Experiment `Simulation`)

Oben eine Voreinstellung wählen (die elf Varianten des Maßnahmenvergleichs) oder die Werte
einzeln setzen: Poolgröße, WIP je Typ, Lackierregel, Stationen mit zusätzlicher Person (z. B.
`S11` oder `S8;S11`), Station mit zweitem Arbeitsplatz, zweite Kabine, zweiter Stapler,
Puffer 10, Startwert. Eine Eingabeprüfung lehnt unzulässige Werte ab, etwa einen zweiten
Arbeitsplatz in S11 oder ein WIP-Limit über 6.

**Die Empfehlung als Einzelschicht ansehen:** Pool 7, WIP 6 / 3 / 5, Regel `absatz`,
zusätzliche Person `S11`, Puffer 10 an, alles andere aus.

## Ansichten (Menü oben rechts)

| Knopf | Inhalt |
|---|---|
| Gesamt | alle vier Modulbereiche des Flussdiagramms |
| M1 Fluss | Produktionsfluss der drei Linien und der Lackiererei |
| M2 Logistik | Bestellung, Gabelstapler, Bestände je Station |
| M3 Ressourcen | Parameter, Personalpool, Stapler |
| Diagramme | die sieben Pflichtdiagramme |
| Halle 2D | Hallenplan mit Stationen, Schienen, Puffern, Fahrgassen des Staplers |
| Halle 3D | dieselbe Halle in 3D, fünf Kameras |

![Gesamtansicht nach Schichtende, Startwert 1. Oben Modul 1 (Fluss), darunter Modul 2 (Logistik), unten links Modul 3 (Ressourcen und Parameter), unten rechts Modul 4 (Bewertung).](bilder/gesamtansicht.png)

# Der Ablauf im Modell, Schritt für Schritt

## Die vier Module

| Modul | Inhalt | Wichtigste Elemente |
|---|---|---|
| 1 · Produktionsfluss | Einsteuerung, WIP-Grenze, Stationen, Schienen, Lackiererei, Fertigwarenlager | `einsteuerung… → wipBereich…`, je Station `warte → belegePerson → bearbeitung → gibPersonFrei → fahrtNach`, `nachTyp`, `wipEnde… → lager…` |
| 2 · Material und Logistik | Bestände, Bestellung, Gabelstapler | `neuerAuftrag → belegeStapler → fahrtZumZentrallager → fahrtZurStation → rueckfahrtParkplatz → gibStaplerFrei → auftragErledigt` |
| 3 · Ressourcen und Steuerung | Personalpool, Stapler, alle Parameter für Maßnahmen und Sensitivität | `personal`, `stapler`, Parameter `pool`, `wip…`, `regel`, `zusatzpersonen` usw. |
| 4 · Bewertung | Kennzahlen, Kostenarten, Schicht-DB bei Schichtende | `schichtende`, Funktion `schichtAbschliessen()` |

Jeder Block trägt im Feld „Beschreibung“ einen Kommentar mit Modulzuordnung, meist mit
Regelnummer (R…, A…, M…). Die Regelnummern verweisen auf den Regelkatalog und die Annahmen unten.

Links neben dem Flussdiagramm stehen alle Daten und Rechenschritte als eigene Elemente, je Spalte
ein Thema mit Überschrift: Stammdaten, Maßnahmen und Eingabeprüfung, Zustand und Kennzahlen,
Einsteuerung, Stationen und Personal, Bearbeitungszeiten, Material und Logistik, Bewertung,
Diagrammwerte. Jede Variable und jede Funktion hat eine Beschreibung im Eigenschaftenfenster. Im
Klassencode von Main stehen nur noch Kontrollprotokoll, Ergebniszeile für die Experimente und die
Animation der Halle, also nichts, was den Ablauf bestimmt.

## Schichtbeginn (Minute 0)

1. Alle Pufferlager sind voll: 5 Zyklen je Station (S10: 75 Kabel). Die Linie ist leer (R2).
2. Je Typ werden sofort so viele Fahrräder eingesteuert, wie das WIP-Limit erlaubt, im Ist also
   je 3 (R4, A7).

## Der Weg eines Fahrrads

Citybike: S1 → S2 → S11 → S3. Mountainbike: S4 → S5 → S11 → S6. E-Bike: S7 → S8 → S11 → S9 →
S10 (R5). An jeder Station passiert dasselbe:

1. **Warten (`warte…`).** Das Fahrrad stellt sich in eine unbegrenzte Warteschlange (R8).
2. **Freigabe prüfen.** Die Station fordert erst dann eine Person an, wenn ein Platz frei ist
   und das Material für ein Fahrrad im Puffer liegt (R7, A10).
3. **Person zuteilen (`belegePerson…`).** Personen werden in der Reihenfolge der Anforderungen
   verteilt (A11). Mit Maßnahme „zusätzliche Person“ braucht die Station zwei Personen gleichzeitig.
4. **Fahrrad wählen.** Erst jetzt, wenn die Person da ist. An S1 bis S10 das vorderste. In der
   Lackiererei entscheidet der Parameter `regel` (E3, E4).
5. **Material entnehmen und Bestand prüfen.** Ein Zyklus wird abgebucht. Reicht der Rest nur noch
   für 2 Zyklen und ist für die Station kein Auftrag offen, bestellt sie beim Stapler (R18, A9).
6. **Bearbeiten (`bearbeitung…`).** Die Dauer wird aus der Verteilung der Station gezogen,
   mit zusätzlicher Person × 0,7 (M1). Sie wird am Fahrrad mitgeschrieben, weil sie später in die
   Herstellkosten eingeht (A4).
7. **Person zurück (`gibPersonFrei…`).** Die Person ist sofort wieder frei, ohne Weg (R14, A6).
   Wartende Anforderungen werden bedient, dann versucht die Station das nächste Fahrrad.
8. **Fahren (`fahrtNach…`).** Feste Wegezeit laut Datenblatt auf der Schiene, ohne Personal und
   ohne Kapazitätsgrenze (R15, A12).

Nach der Lackiererei sortiert `nachTyp` die Fahrräder zurück auf ihre Linie. Mit Ankunft im
Fertigwarenlager (`lagerCity`, `lagerMtb`, `lagerEbike`) zählt das Fahrrad als fertig, verlässt
den WIP und sofort startet ein neues Fahrrad dieses Typs (R3, A7, A8).

## Material und Gabelstapler

1. Eine Bestellung erzeugt einen Nachschubauftrag (`neuerAuftrag`).
2. Ist der Stapler frei, übernimmt er den Auftrag, sonst wartet der Auftrag in
   Eingangsreihenfolge (R20).
3. Fahrt Parkplatz → Zentrallager 5 Minuten, Beladen 1 Minute, Fahrt zur Station 5 Minuten,
   Entladen 1 Minute (DB Folie 3). Am Ende des Entladens, also in Minute 12, ist der Puffer
   vollständig aufgefüllt (R19, A3).
4. Rückfahrt zum Parkplatz 5 Minuten. Erst dort gilt der Auftrag als abgeschlossen und kostet
   20 € (R26). Danach prüft die Station, ob sie inzwischen erneut bestellen muss.

Das Zentrallager ist unbegrenzt, Lager sind Variablen (R21, von AUF 2 erlaubt).

## Schichtende und Bewertung (Minute 720)

Bei Minute 720 rechnet `schichtAbschliessen()` (Modul 4):

- Verkauft je Typ = min(fertig im Lager, 30) (R22).
- HK je Fahrrad = (Material + Summe seiner Bearbeitungszeiten × 0,50 €/min) × 1,2 (R23, A4).
- Personalkosten = Pool × 60 €/h × 12 h, unabhängig von der Auslastung (R25).
- Logistikkosten = abgeschlossene Aufträge × 20 € (R26).
- Zusatzkosten = Pauschalen der gewählten Maßnahmen (DB Folie 6).

Ist, Mittel aus 30 Schichten: Erlös 72.307 € − HK 44.544 € − Personal 4.320 € − Logistik 820 €
= **Schicht-DB 22.623 €**.

## Die Halle (2D und 3D)

Die Halle ist reine Darstellung. Sie liest den Zustand des Modells und verändert ihn nie.
Fahrräder bewegen sich auf den Schienen, der Stapler fährt auf gelb markierten Fahrgassen. Wie lang ein Weg gezeichnet ist, spielt für die Rechnung keine Rolle. Die
Fahrzeiten bleiben die Vorgaben der Aufgabe (Wegezeiten laut Datenblatt, Stapler 5 + 7 + 5
Minuten). Maßstab der Halle: 100 Pixel entsprechen 10 Metern, laut AUF ist Maßstabstreue nicht
nötig.

![Halle 2D bei Minute 160,5 (Startwert 1). Der Stapler ist auf der Nordgasse unterwegs zu S6.](bilder/halle-2d.png)

# Eingangsdaten

Alle Zahlen für Ist und Maßnahmen stehen im Datenblatt (Bearbeitungs- und Wegezeiten Folie 2,
Logistikzeiten des Staplers Folie 3, Kosten Folie 4, Preise und Absatz Folie 5, Maßnahmen Folie 6,
Messreihe S10 Folie 7). Folie 3 haben wir erst nachträglich bekommen. Sie bestätigt unsere
Annahme A3 (siehe dort).

Zum Verständnis der Lackierregeln hilft die eigene Rechnung mit mittleren Bearbeitungszeiten
(Formel aus AUF 3, eigene Herleitung):

| Typ | Material | mittlere Bearbeitungszeit | HK | Preis | DB je Stück | Lackierzeit S11 | DB je Lackierminute |
|---|---|---|---|---|---|---|---|
| Citybike | 390 € | 30,0 min | 486,00 € | 800 € | 314,00 € | 9 min | 34,89 € |
| Mountainbike | 510 € | 37,0 min | 634,20 € | 1.200 € | 565,80 € | 12 min | 47,15 € |
| E-Bike | 1.125 € | 66,0 min | 1.389,62 € | 2.000 € | 610,38 € | 15 min | 40,69 € |

Die Lackiererei ist der Engpass (97 % ausgelastet). Jede Lackierminute ist also knapp. Ein
Mountainbike bringt je Lackierminute am meisten, ein Citybike am wenigsten. Daraus folgt die
Empfehlung bei der Reihenfolge.

# Annahmen: was die Aufgabe offen lässt und wie wir es festgelegt haben

Jede Annahme nennt die Lücke, unsere Festlegung, die Begründung und wie stark sie das Ergebnis
bewegt. „Python-Vorprüfung“ heißt: gemessen mit der unabhängigen Python-Rechnung (400 Schichten
je Variante), nicht in AnyLogic.

**A1 · Verteilung S3 und S6.** *Lücke:* Bekannt ist nur der Mittelwert (6,0 und 8,0 Minuten).
*Festlegung:* Dreiecksverteilung mit Minimum 0,8, Modus 0,95 und Maximum 1,25 × Mittelwert,
also S3 4,8 / 5,7 / 7,5 und S6 6,4 / 7,6 / 10,0. *Warum:* Sechs der sieben übrigen Linienstationen
im Datenblatt folgen genau diesem Muster. Der Mittelwert bleibt exakt erhalten. Eine Bearbeitung
streut realistisch, ist nach unten begrenzt und hat eher Ausreißer nach oben.
*Wirkung (AnyLogic):* Mit konstanter, gleichverteilter, Erlang-2- oder exponentieller Verteilung
liegt der Ist-DB zwischen 22.465 € und 22.673 € (Dreieck: 22.623 €). Der Vorteil der Empfehlung
bleibt zwischen +9.742 € und +9.887 €. Die Wahl ist also unkritisch.

**A2 · Verteilung S10.** *Lücke:* 50 Messwerte, keine Verteilung vorgegeben. *Festlegung:*
verschobene Gamma-Verteilung, Untergrenze 13,74 min, Form 3,52, Skala 1,50 (Mittel ≈ 19,0 min).
*Warum:* Von sieben geprüften Kandidaten der einzige, den alle drei Anpassungstests
(Kolmogorow-Smirnow, Anderson-Darling, Chi-Quadrat, 5-%-Niveau) nicht ablehnen. Die
Untergrenze ist als Mindestdauer plausibel. Schwäche: Der obere Rand wird leicht unterschätzt.
*Wirkung (AnyLogic):* Direkt aus der Messreihe ziehen ergibt +9.761 €, konstanter Mittelwert
+9.885 € Vorteil der Empfehlung (Gamma: +9.944 €). Unkritisch.

**A3 · Fahrt des Staplers.** Ohne Folie 3 kannten wir nur die 17 Minuten insgesamt. Wir hatten
5 min zum Zentrallager, 7 min zur Station, Auffüllen in Minute 12 und 5 min zurück angenommen.
Folie 3 bestätigt das: 5 min Fahrt, 1 min Beladen, 5 min Fahrt, 1 min Entladen, 5 min Rückfahrt.
Unsere 7 Minuten waren also Beladen, Fahrt und Entladen zusammen. Das Modell hat jetzt die fünf
Schritte einzeln. *Was offen bleibt:* „Beim Entladen wird aufgefüllt“ lässt Anfang oder Ende des
Entladens zu. Wir füllen am Ende auf (Minute 12), weil die Ware dann abgeladen ist. Auffüllen schon
in Minute 11 ändert den Schicht-DB nicht gesichert
(Python-Referenz, 400 Schichten gepaart: Ist +17 ± 21 €, Empfehlung −1 ± 7 €). Abgeschlossen ist der Auftrag weiterhin
am Parkplatz, weil die Fahrt erst dort endet. Erst dann kostet er 20 € und die Station darf neu
bestellen.

**A4 · Bearbeitungszeiten in den Herstellkosten.** *Lücke:* Das Rechenbeispiel nutzt
Mittelwerte, die Formel spricht von der „Summe der Bearbeitungszeiten“. *Festlegung:* Jedes
Fahrrad trägt seine tatsächlich gezogenen Zeiten. *Warum:* entspricht der Formel und macht
sichtbar, dass eine zusätzliche Person auch Maschinenzeit spart. *Wirkung:* keine auf die
Ausbringung, auf den DB nur Zufallsschwankung.

**A5 · Zusätzliche Person an mehreren Stationen.** *Lücke:* erlaubt? *Festlegung:* ja, je
Station 900 €. Der zweite Arbeitsplatz dagegen nur an einer Station und nie in S11. *Warum:*
Nur beim zweiten Arbeitsplatz steht die Einschränkung ausdrücklich im Text. *Wirkung:* nur in
Soll-Szenarien. Die Empfehlung nutzt eine einzige Zusatzperson.

**A6 · Wege des Personals.** *Festlegung:* Eine Person wechselt ohne Zeitverlust die Station.
*Warum:* „Eine Person ist nur während der Bearbeitung an eine Station gebunden“ (AUF 2).

**A7 · Nachschub an Rahmen (Ankunftsprozess).** *Lücke:* Die Aufgabe nennt keine Ankünfte.
*Festlegung:* Rahmen sind unbegrenzt vorhanden. Sobald je Typ weniger Fahrräder als das
WIP-Limit im Prozess sind, startet sofort ein neues an der ersten Station. *Warum:* die einzige
Lesart, bei der das WIP-Limit die Linie steuert. *Wirkung:* Grundlage der Validierung, trifft
die Kontrollzahlen auf 0,2 %.

**A8 · Ende des WIP.** *Festlegung:* Ein Fahrrad zählt bis zur Ankunft im Fertigwarenlager zum
WIP, also einschließlich der letzten Wegezeit. *Warum:* „Unfertig“ endet dort, wo gezählt wird.
*Wirkung (Python-Vorprüfung):* Freigabe schon am Ende der letzten Station ändert weniger als 0,1 %.

**A9 · Zeitpunkt der Bestellung.** *Festlegung:* Material wird zu Beginn der Bearbeitung
entnommen. Direkt danach gilt: Bestand ≤ 2 Zyklen und kein offener Auftrag → Bestellung. Nach
Abschluss eines Auftrags wird erneut geprüft. *Warum:* wörtliche Umsetzung von „Reicht der
Bestand nur noch für 2 Zyklen, bestellt die Station“.

**A10 · Erst Material, dann Person.** *Festlegung:* Die Station fordert erst eine Person an,
wenn Platz und Material da sind. *Warum:* Sonst stünde eine Person an einer Station ohne
Material, obwohl sie laut Aufgabe nur während der Bearbeitung gebunden ist. *Wirkung:* im Ist
keine (Personal zu 60 % ausgelastet), wichtig bei kleinem Pool.

**A11 · Wer bekommt eine frei werdende Person?** *Festlegung:* die Station, die zuerst
angefordert hat (FIFO). Eine Anforderung über zwei Personen wird nicht überholt. *Warum:*
einfachste Regel ohne Bevorzugung, entspricht dem Standard des AnyLogic-Ressourcenpools.
*Wirkung:* erst bei knappem Personal spürbar.

**A12 · Schienen.** *Festlegung:* unbegrenzte Kapazität, Fahrräder behindern sich nicht.
*Warum:* Die Aufgabe nennt nur Wegezeiten.

# Wie und warum das Modell so gebaut ist

**E1 · Ein Modell für Ist und alle Maßnahmen.** Jede Maßnahme ist ein Parameter, der Standardwert
ist immer das Ist. Ein Fehler im Ist wäre damit auch in jedem Soll sichtbar, und Ist und Soll
unterscheiden sich nur in den Parametern. Bei gleichem Startwert rechnet das Ist exakt dieselbe
Schicht wie das reine Ist-Modell.

**E2 · Lager als Variablen.** Puffer und Zentrallager sind Zahlen, keine Lagerblöcke. AUF 2
erlaubt das, und es hält das Flussdiagramm übersichtlich.

**E3 · Personalzuteilung und Lackierwahl beim Arbeitsbeginn.** In einer echten Lackiererei wird
der Lackierer frei, sieht die wartenden Fahrräder und nimmt das nach der Regel wichtigste. Erst
dann kommt das Fahrrad in die Kabine. Ein Fahrrad, das in einer leeren Kabine auf jemanden wartet,
gibt es praktisch nicht. So bildet das Modell es ab: Die Station meldet einen freien Platz mit
Material an (`anfordern()`, A10). Freie Personen werden in Anforderungsfolge vergeben
(`personalVerteilen()`, A11), mit Zusatzperson zwei auf einmal (M1). Erst mit der Person wird das
Fahrrad gewählt, an S11 mit `waehleLack()` (`beginnen()`). Die Blöcke `belegePerson…` und
`gibPersonFrei…` zeigen das im Fluss und liefern Animation und Auslastung.

*Geprüfte Alternative:* Nur mit Standardblöcken (Queue mit Priorität → Hold → Arbeitsplatz → Seize)
wählt die Queue das Fahrrad schon, wenn die Kabine frei wird. Bei knappem Personal wartet es dann in
der Kabine, und ein inzwischen angekommenes wichtigeres Fahrrad ist zu spät. Wir haben diese
Variante vollständig gebaut und gerechnet. Sie hielt alle Regeln ein, kostete aber je Schicht bis zu
858 € Deckungsbeitrag (zweite Kabine), bei der Empfehlung 79 €. Weil sie keinem realen Ablauf
entspricht und das Ergebnis nur durch die Blockreihenfolge verschlechtert, haben wir sie verworfen.

**E4 · Lackierregeln.** Neben FIFO gibt es drei Regeln, bei Gleichstand gilt immer FIFO:

- `kuerzeste`: kürzeste mittlere Lackierzeit zuerst (City vor MTB vor E-Bike).
- `db_lackminute`: höchster Deckungsbeitrag je Lackierminute zuerst (MTB vor E-Bike vor City,
  Tabelle in Abschnitt 5). Die Kennzahl berücksichtigt Zusatzperson und Sensitivität.
- `absatz`: wie `db_lackminute`, aber ein Typ, von dem schon 30 Fahrräder in die Lackierung
  gegangen sind, stellt sich hinten an. *Warum:* Über 30 Stück hinaus bringt ein Fahrrad keinen
  Erlös (R22). Ohne diese Grenze lackiert `db_lackminute` weiter Mountainbikes, die niemand kauft.

**E5 · Zufallszahlen und gepaarter Vergleich.** Jede Variante läuft mit den Startwerten 1 bis 30.
Schicht 7 im Ist und Schicht 7 in der Empfehlung erleben also dieselben Zufallszahlen
(gemeinsame Zufallszahlen). Verglichen wird je Startwert die Differenz. Das macht das Intervall
der Differenz deutlich schmaler, zum Beispiel ±42 € statt rund ±150 € beim zweiten Arbeitsplatz.
Der Startwert wird vor dem Setzen gemischt (SplitMix64), damit aufeinanderfolgende Startwerte
nicht ähnlich beginnende Zufallsfolgen erzeugen. Das Intervall ist ein 95-%-t-Intervall über
30 unabhängige Schichten.

**E6 · Zweite, unabhängige Rechnung.** Alle Regeln sind zusätzlich in einer Python-Simulation
umgesetzt (Referenz). AnyLogic und Referenz werden gegeneinander getestet: Mittelwerte
statistisch (größter t-Wert 2,32 über 66 Tabellenzeilen), und jedes Ereignis einer Schicht wird
protokolliert und gegen alle Regeln geprüft (0 Regelverstöße). Eine absichtlich kaputte
Modellfassung muss bei diesen Prüfungen durchfallen und tut es.

**E7 · Wie die Empfehlung gefunden wurde.** In der Python-Referenz wurden 28.672 Kombinationen
aus Pool (2–8), WIP (3–6 je Typ), Zusatzpersonen, Puffer und Lackierregel mit je 30 Schichten
gerechnet. Die besten 25 wurden auf neuen Startwerten (1001–1100) nachbewertet, damit kein
Glückstreffer gewinnt. Danach wurden alle 33 Einzeländerungen der besten Kombination auf
weiteren neuen Startwerten geprüft: keine ist gesichert besser. Erst dann wurde die Empfehlung in
AnyLogic gerechnet und zerlegt (Experiment `Sollkonzept`). Alle Zahlen der Präsentation kommen
aus AnyLogic.

**E8 · Darstellung getrennt von der Rechnung.** Halle, 3D und Diagramme lesen nur. Fahrräder
werden in der Halle versetzt, ohne ein Ereignis auszulösen. Nachweis: Ein Modell mit Halle und
eines ohne rechnen in allen fünf Experimenten jede Ergebniszeile und jedes Ereignis identisch.
Deshalb ändern auch die Fahrgassen des Staplers kein Ergebnis.

**E9 · Auslastung nur bis Schichtende.** Eine Bearbeitung, die über Minute 720 hinausläuft, zählt
nur bis 720. Sonst läge die Auslastung über 100 %.

# Ergebnisse und wie man sie liest

Alle Werte: Mittel ± Halbbreite des 95-%-Intervalls aus 30 Schichten. „Differenz“ ist gepaart
gegen die Bezugszeile.

## Lackierregeln und einzelne Maßnahmen (Experiment `Massnahmenvergleich`)

| Variante | Schicht-DB | Differenz zum Ist |
|---|---|---|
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

*Lesart:* Einzeln lohnen sich nur die Zusatzperson in der Lackiererei, die Absatzregel und ein
kleinerer Pool. Die drei Investitionen verlieren deutlich. Die zweite Kabine verdoppelt zwar den
Engpass, kostet aber 9.000 € und bindet eine weitere Person. Der Stapler ist im Ist zu 98 %
ausgelastet, ein zweiter bringt trotzdem keine Mehrausbringung, die seine 2.500 € trägt.

## Personal-Sweetspot

| Pool | Ist: Schicht-DB | Soll (Empfehlung mit diesem Pool) |
|---|---|---|
| 2 | 12.261 ± 136 € | |
| 3 | 19.337 ± 162 € | |
| 4 | **23.577 ± 150 €** | 21.321 ± 157 € |
| 5 | 23.280 ± 85 € | 26.677 ± 145 € |
| 6 | 22.623 ± 102 € | 31.295 ± 189 € |
| 7 | 21.875 ± 101 € | **32.567 ± 99 €** |
| 8 | 21.155 ± 101 € | 32.139 ± 85 € |
| 9 | | 31.419 ± 86 € |

*Lesart:* Im Ist sind 4 Personen am besten, weil die Lackiererei ohnehin bremst und jede weitere
Person 720 € je Schicht kostet. Im Soll braucht die Zusatzperson in S11 zwei Personen gleichzeitig
und die Linien laufen schneller, dann sind 7 Personen am besten. Pool 8 ist gesichert schlechter
(−428 ± 126 €).

## Die Empfehlung zerlegt (Experiment `Sollkonzept`)

| Variante | Differenz zur Empfehlung |
|---|---|
| ohne Zusatzperson S11 | −10.557 ± 145 € |
| ohne Puffer 10 | −5.926 ± 286 € |
| mit WIP 3 / 3 / 3 | −2.634 ± 200 € |
| mit FIFO | −4.719 ± 149 € |
| mit Regel DB je Lackierminute (ohne Absatzgrenze) | −4.425 ± 124 € |
| mit Regel kürzeste Lackierzeit | −19.514 ± 201 € |
| plus zweite Lackierkabine | −6.065 ± 193 € |
| plus zweiter Stapler | −2.526 ± 35 € |

*Lesart:* Jeder Baustein trägt gesichert zum Ergebnis bei. Der Puffer 10 lohnt sich erst in
Kombination (einzeln −638 €): Mit Zusatzperson und höherem WIP laufen mehr Fahrräder durch, dann
spart der größere Puffer Staplerfahrten und Wartezeit auf Material. Genau das meint der Hinweis
der Aufgabe, dass sich viele Maßnahmen erst in Kombination rechnen. Das Citybike hat in der
Empfehlung eine lange Durchlaufzeit (274 statt 93 Minuten), weil es in der Lackiererei hinten
ansteht. Das ist gewollt, es bringt je Lackierminute am wenigsten.

## Sensitivität (Experiment `Sensitivitaet`)

| Bedingung | Ist | Empfehlung | Vorteil der Empfehlung |
|---|---|---|---|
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

## Wann die Empfehlung kippt

- **Preise der Maßnahmen (AnyLogic):** Die Zusatzperson S11 lohnt sich bis zu einer Pauschale von
  rund 11.460 € (heute 900 €), Puffer 10 bis rund 7.130 € (heute 1.200 €), die siebte Person bis
  rund 1.990 € je Schicht (heute 720 €). Hier ist viel Spielraum.
- **Materialpreise:** Bei +20 % schrumpft der Vorteil auf rund 2.860 €, bleibt aber gesichert.
  Laut Python-Referenz wäre ab etwa +18 % Pool 6 statt 7 und ab etwa +19 % WIP 3 / 3 / 3 besser.
  Die Empfehlung bleibt dann besser als das Ist, ist aber nicht mehr die beste Kombination.
- **Lackierzeit:** Laut Python-Referenz lohnt die Zusatzperson in S11 nicht mehr, wenn die
  Lackierung weniger als etwa 61 % der heutigen Zeit braucht. Dann ist S11 kein Engpass mehr.
- **Verteilungswahl S3, S6, S10:** kippt nichts (siehe Tabelle oben).

![Ansicht Diagramme nach Schichtende einer Einzelschicht (Startwert 1).](bilder/diagramme.png)

# Verifikation: Stimmt das Modell?

**Kontrollzahlen (AUF 5, DB Folie 1).** 400 AnyLogic-Schichten im Ist mit FIFO:

| Typ | Soll laut Datenblatt | Modell | Abweichung |
|---|---|---|---|
| Citybike | 21,7 | 21,69 | −0,06 % |
| Mountainbike | 20,9 | 20,90 | 0,00 % |
| E-Bike | 15,0 | 14,98 | −0,17 % |

Erlaubt sind 10 %, unser internes Ziel waren 2 %.

**Weitere Prüfungen:**

- Jede Regel R1–R27 und M1–M8 hat einen Test. Insgesamt 224 automatische Tests, alle grün.
- Ereignisprotokolle von 19 Szenarien gegen alle Regeln geprüft: 0 Verstöße. Beispiele: nie mehr
  als 3 Fahrräder je Typ im Prozess, nie ein Bearbeitungsstart ohne Material, nie mehr Personen
  gebunden als im Pool.
- Alle vier Tabellenexperimente gegen je 100 Läufe der Python-Referenz: kein auffälliger
  Unterschied (größter t-Wert 2,32).
- Absichtlich eingebaute Fehler werden von den Prüfungen erkannt.
- Darstellung ändert nichts: Modell mit und ohne Halle rechnen identisch (E8).

# Arbeitsteilung

Was die Gruppe beiträgt und was laut Aufgabe gilt: „Jeden Modellteil müsst ihr selbst erklären
können.“ Dazu dient dieses Dokument. Die Arbeitsteilung für die Pflichtfolie trägt die Gruppe
selbst ein.

# Grenzen des Modells

Diese Vereinfachungen folgen aus der Aufgabe und sind bei Fragen zu nennen:

- Eine Schicht ohne Vorgeschichte: Jede Schicht beginnt leer mit vollen Puffern.
- Keine Ausfälle, kein Ausschuss, keine Rüstzeiten, keine Pausen.
- Personal ohne Wege und ohne Qualifikationen, Schienen ohne Kapazitätsgrenze.
- Der Markt nimmt bis zu 30 Fahrräder je Typ sicher ab, darüber nichts.

# Zum Selbstcheck vor der Präsentation

1. *Warum ist die Lackiererei der Engpass?* Alle drei Linien teilen sie, sie ist im Ist zu 97 %
   ausgelastet, und die Lackierzeiten (9 / 12 / 15 min) sind lang.
2. *Warum lohnt die zweite Kabine nicht, obwohl S11 der Engpass ist?* Sie kostet 9.000 € und
   braucht eine weitere Person. Die Zusatzperson für 900 € beschleunigt S11
   um 30 % und ist viel günstiger.
3. *Warum werden weniger Citybikes gebaut?* Sie bringen je Lackierminute am wenigsten DB. Die
   Lackierminuten gehen an Mountainbikes und E-Bikes, bis je 30 Stück erreicht sind.
4. *Warum ist die Differenz-Spanne kleiner als die Spanne der einzelnen Werte?* Weil Ist und
   Soll mit denselben Zufallszahlen laufen und wir die Differenz je Schicht bilden (E5).
5. *Was wäre, wenn S3 und S6 anders verteilt wären?* Kaum Änderung, getestet mit vier
   Alternativen (A1).
6. *Woher wissen wir, dass das Modell stimmt?* Kontrollzahlen auf 0,2 % getroffen, unabhängige
   zweite Rechnung, Regelprüfung aller Ereignisse, absichtlicher Fehler wird erkannt.
7. *Wann kippt die Empfehlung?* Bei deutlich teurerem Material wird ein kleinerer Pool besser,
   bei viel schnellerer Lackierung lohnt die Zusatzperson nicht mehr. Besser als das Ist bleibt
   die Empfehlung in allen geprüften Fällen.

# Begriffe

| Begriff | Bedeutung |
|---|---|
| Schicht-DB | Deckungsbeitrag einer Schicht nach der Formel aus AUF 3 |
| HK | Herstellkosten je Fahrrad |
| WIP | Work in Progress, unfertige Fahrräder je Typ im Prozess |
| SKU | Fahrradtyp (Citybike, Mountainbike, E-Bike) |
| FIFO | First in, first out, wer zuerst kommt, wird zuerst bearbeitet |
| Replikation | eine Schicht mit eigenem Zufallsstartwert |
| 95-%-Konfidenzintervall | Bereich, in dem der wahre Mittelwert mit 95 % Sicherheit liegt. „22.623 ± 102 €“ heißt 22.521 € bis 22.725 € |
| gesichert besser | das Intervall der Differenz liegt vollständig über null |
| Engpass | die Station, die die Ausbringung begrenzt |
| Sensitivitätsanalyse | prüft, ob die Empfehlung unter veränderten Annahmen hält |
| Kippbedingung | Bedingung, unter der eine andere Empfehlung besser wäre |
| Zwillingslauf | dieselbe Schicht mit und ohne Animation, Ergebnis muss identisch sein |
