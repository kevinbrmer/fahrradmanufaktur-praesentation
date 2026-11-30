# Katalog der Modellentscheidungen

Stand: 30.11.2026. Grundlage: Aufgabenstellung (AUF), Datenblatt Typ 7 (DB), `quellen/regelkatalog.md` (R, M, V, L), `quellen/annahmen.md` (A1–A12) und `doku/ablauf/Ablaufbeschreibung.md`, Abschnitt „Wie und warum das Modell so gebaut ist“ (E1–E8).

Der Katalog listet, was man beim Bau des Modells von Hand hätte entscheiden müssen. „Vorgabe“ heißt, die Aufgabe legt es fest und wir zitieren nur. „offen“ heißt, die Gruppe musste selbst entscheiden und muss die Wahl begründen können. „Lesart“ heißt, die Vorgabe ist da, lässt aber Spielraum bei der Auslegung.

Die Spalte „Heute im Modell“ beschreibt den Stand von Modell-v009. Wer die Entscheidung tatsächlich vorgeschlagen und getroffen hat, steht hier bewusst noch nicht. Das wird je Entscheidung mit Originalbelegen nachgetragen (Muster: `arbeitsfassungen/A3-v001/Fallstudie-A3-v001.md`). Spalte „Doku“ verweist auf die ausgearbeitete Einzeldokumentation, sobald es sie gibt.

## A · Grundsatzentscheidungen

| # | Entscheidung | Spielraum | Heute im Modell | Ref. | Doku |
|---|---|---|---|---|---|
| 1 | Woran wird gemessen? | Vorgabe | Schicht-DB, nicht Auslastung oder Output | AUF 3, 6 | |
| 2 | Mit welcher Methode? | Vorgabe | Ereignisdiskret, AnyLogic Process Modeling Library | AUF 1 | |
| 3 | Ein Modell oder getrennte für Ist und Soll? | offen | Ein Modell, jede Maßnahme ist ein Parameter, Standard = Ist | E1 | |
| 4 | Was gehört in Blöcke, was in Code? | offen | Fluss als Blöcke. Personalzuteilung, Lackierregel, Auswertung als Java-Code in `Main` | E3 | Modularisierung geplant |
| 5 | Wie ist das Modell gegliedert? | offen | Vier Module: Fluss, Logistik, Ressourcen, Bewertung | Ablauf | |
| 6 | Zusätzlich unabhängig rechnen? | offen | Ja, Python-Simulation als zweite Rechnung | E6 | |
| 7 | Wie wird die Empfehlung gefunden? | offen | Vollsuche in Python, Nachbewertung auf neuen Startwerten, dann AnyLogic | E7 | |
| 8 | Statistisches Vorgehen | teils Vorgabe | ≥ 30 Läufe vorgegeben. Gewählt: genau 30, gemeinsame Zufallszahlen, gepaarter Vergleich, gemischte Startwerte | V1, E5 | |
| 9 | Wie wird validiert? | teils Vorgabe | ±10 % vorgegeben. Gewählt: intern 2 %, Regelprüfung aller Ereignisse, absichtlich fehlerhafte Fassung | V2, E6 | |
| 10 | Darstellung und Rechnung trennen? | offen | Ja, Halle, 3D und Diagramme lesen nur | E8 | |

## B · Ist-Prozess

| # | Entscheidung | Spielraum | Heute im Modell | Ref. | Doku |
|---|---|---|---|---|---|
| 11 | Zeiteinheit, Laufende | Vorgabe | Minute, 720 | R1 | |
| 12 | Startzustand, Einschwingphase | Vorgabe | Leer, volle Puffer, keine Einschwingphase | R2 | |
| 13 | Woher kommen neue Fahrräder? | offen | Kein Ankunftsstrom, Start sobald unter WIP-Limit | A7 | |
| 14 | Ab wann ist ein Fahrrad nicht mehr unfertig? | offen | Ab Ankunft im Fertigwarenlager | A8 | |
| 15 | Wann zählt ein Fahrrad als fertig? | Lesart | Erst nach der letzten Wegezeit | R3 | |
| 16 | Stationsfolge je Typ | Vorgabe | Drei Linien, gemeinsame Lackiererei S11 | R5 | |
| 17 | Kapazität, Warteschlange | Vorgabe | 1 Fahrrad je Station, unbegrenzt, FIFO | R6, R8 | |
| 18 | Reihenfolge Platz – Material – Person | offen | Person erst, wenn Platz und Material da sind | A10 | |
| 19 | Wer bekommt eine frei werdende Person? | offen | Anforderungsreihenfolge | A11 | |
| 20 | Wegezeit für Personal? | offen | Keine | A6 | |
| 21 | Dreiecksverteilungen | Vorgabe | AnyLogic-Reihenfolge min, max, Modus | R9, R10 | |
| 22 | Verteilung S3/S6 | offen | Dreieck nach Muster der anderen Stationen | A1 | |
| 23 | Verteilung S10 | offen | Verschobene Gamma nach Anpassungstests | A2 | |
| 24 | Schienen: Kapazität, Freigabe der Station | offen | Unbegrenzt, Station frei bei Bearbeitungsende | A12, R15 | |
| 25 | Lager als Blöcke oder Variablen? | offen (erlaubt) | Variablen | E2, R21 | |
| 26 | Entnahme und Bestellprüfung | offen | Entnahme bei Bearbeitungsbeginn, danach Prüfung | A9, R17, R18 | |
| 27 | Staplerzeiten | Vorgabe (DB Folie 3) | 5 + 1 + 5 + 1 + 5 min | R19 | A3-v001 |
| 28 | Wann ist der Puffer aufgefüllt? | offen | Ende des Entladens, Minute 12 | A3 | A3-v001 |
| 29 | Wann ist ein Auftrag abgeschlossen? | offen | Stapler zurück am Parkplatz, erst dann 20 € | A3, R26 | A3-v001 (Gruppenbeitrag offen) |
| 30 | Wartende Aufträge | Vorgabe | FIFO | R20 | |
| 31 | Absatzgrenze | Vorgabe | min(produziert, 30) | R22 | |

## C · Bewertung

| # | Entscheidung | Spielraum | Heute im Modell | Ref. | Doku |
|---|---|---|---|---|---|
| 32 | Herstellkosten mit Mittel- oder Istzeiten? | offen | Tatsächlich simulierte Zeiten je Fahrrad | A4 | |
| 33 | Unfertige und überzählige Fahrräder | Lesart | Weder Erlös noch Kosten | R24 | |
| 34 | Personal- und Logistikkosten | Vorgabe | Pool × 60 € × 12 h, 20 € je abgeschlossenem Auftrag | R25, R26 | |

## D · Maßnahmen im Soll

| # | Entscheidung | Spielraum | Heute im Modell | Ref. | Doku |
|---|---|---|---|---|---|
| 35 | Zusatzperson an mehreren Stationen? | offen | Ja, je 900 € | A5 | |
| 36 | Zweiter Arbeitsplatz: Puffer, erlaubte Stationen | teils Vorgabe | Gemeinsamer Puffer, nur eine Station, nicht S11 | M2 | |
| 37 | Größere Puffer: auch Startbestand? | Lesart | Ja, Start mit 10 Zyklen | M5 | |
| 38 | WIP-Limit gemeinsam oder je Typ? | offen | Je Typ | M6 | |
| 39 | Zwei Stapler: eine oder zwei Schlangen? | Lesart | Eine gemeinsame Schlange | M4 | |
| 40 | Welche Lackierregeln, was bei Gleichstand? | offen | Kürzeste Zeit, DB je Lackierminute, mit Absatzgrenze, bei Gleichstand FIFO | E4 | |
| 41 | Eingabeprüfung | offen | Unzulässige Kombinationen werden abgelehnt | Startbildschirm | |

## E · Experimente und Ausgabe

| # | Entscheidung | Spielraum | Heute im Modell | Ref. | Doku |
|---|---|---|---|---|---|
| 42 | Welche Szenarien, welcher Pool-Bereich? | teils Vorgabe | Fünf Experimente, Pool 2–8 (Ist) und 4–9 (Soll) | L3 | |
| 43 | Welche Sensitivitäten, wann kippt die Empfehlung? | teils Vorgabe | Zehn Bedingungen, Kippbedingungen benannt | L3, L4 | |
| 44 | Diagramme | Vorgabe | Ausbringung, Durchlaufzeit, Auslastung, Kostenarten, Schicht-DB | L1 | |
| 45 | Wie ist die laufende Auslastung definiert? | offen | Seit v010: bisher tatsächlich gearbeitete Minuten / (Plätze × vergangene Zeit). In v009 wurde die ganze Dauer schon beim Start gezählt (bis 400 %). | L1 | N01 |
| 46 | Wie ist die Durchlaufzeit definiert? | offen | Einsteuerung bis Fertigwarenlager | L1 | |
| 47 | Detailgrad der 3D-Darstellung | teils Vorgabe | Halle mit Logistik, Transport, Produktion | L2 | |
| 48 | Wo und wie wird KI gekennzeichnet? | Vorgabe, Form offen | Arbeitsfassung A3-v001 trägt einen Hinweis in `Main`. Form für Modell und Abgabe noch festzulegen | L5, L6 | |

## Nachbearbeitungen

| Nr. | Thema | Katalog | Dokument |
|---|---|---|---|
| N01 | Laufende Auslastung korrigiert | #45 | `nachbearbeitung/N01-laufende-auslastung.md` |
