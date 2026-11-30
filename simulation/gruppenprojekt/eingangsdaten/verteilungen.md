# Verteilungen für S3, S6 und S10

Stand: 2026-11-17. Liefergegenstand zu Regel V3 („Wahl der Verteilungen begründen“).
Zahlen und Diagramme sind reproduzierbar:

- `python3 anpassung_s10.py` erzeugt `ergebnisse/s10_anpassung.json` und drei Diagramme
  (Bootstrap mit 1.000 Wiederholungen, Startwert 20261118, Laufzeit rund 40 Sekunden).
- `python3 -m pytest tests` prüft Zahlen und Festlegungen (37 Tests).
- `python3 gegenproben.py` zeigt, dass die Tests Fehler erkennen (10 von 10 Mutationen rot).
- Probe P4 (`../proben/p4-verteilungen/`) prüft in AnyLogic selbst, dass die Ausdrücke so
  rechnen wie beschrieben.

Kennzeichnung: Auswertung, Skripte und dieser Text sind KI-gestützt erstellt (siehe
`../doku/ki/anfragen.md`). Fakten aus dem Datenblatt sind als solche markiert, alles andere ist
Festlegung der Gruppe.

## Ergebnis

| Station | Festlegung | AnyLogic-Ausdruck | Mittelwert | Grundlage |
|---|---|---|---|---|
| S3 Bremsen & Schaltung | Dreieck 4,8 / 5,7 / 7,5 | `triangular(4.8, 7.5, 5.7)` | 6,0 (exakt) | Muster der Datenblatt-Dreiecke |
| S6 Federung & Bremsen | Dreieck 6,4 / 7,6 / 10,0 | `triangular(6.4, 10.0, 7.6)` | 8,0 (exakt) | Muster der Datenblatt-Dreiecke |
| S10 Verkabelung | Gamma, verschoben: Form 3,52, Skala 1,50, Untergrenze 13,74 | `gamma(3.5213, 1.5019, 13.7413)` | 19,03 | Anpassung an 50 Messwerte |

AnyLogic erwartet beim Dreieck die Reihenfolge Minimum, Maximum, Modus. Das ist der häufigste
Übertragungsfehler und deshalb durch einen eigenen Test abgesichert.

## S3 und S6: Dreieck nach dem Muster des Datenblatts

Fakt aus dem Datenblatt (Folie 2): Für S3 und S6 ist nur der Mittelwert bekannt, 6,0 und
8,0 Minuten. Alle anderen Linienstationen haben eine Dreiecksverteilung.

Befund: Sechs der sieben Linienstationen mit Dreieck folgen demselben Muster. Minimum, Modus
(häufigster Wert) und Maximum liegen bei 0,80, 0,95 und 1,25 × Mittelwert, jeweils auf eine
Abweichung unter 0,01 genau. Das gilt für S1, S2, S4, S5, S7 und S9. Nur S8 Motorinstallation
streut breiter (0,70 / 0,90 / 1,40), die Lackiererei S11 symmetrisch um ±10 %.

| Station | Mittel | Min / Mittel | Modus / Mittel | Max / Mittel |
|---|---|---|---|---|
| S1 | 8,0 | 0,800 | 0,950 | 1,250 |
| S2 | 7,0 | 0,800 | 0,957 | 1,243 |
| S4 | 9,0 | 0,800 | 0,956 | 1,244 |
| S5 | 8,0 | 0,800 | 0,950 | 1,250 |
| S7 | 11,0 | 0,800 | 0,955 | 1,245 |
| S9 | 9,0 | 0,800 | 0,956 | 1,244 |
| S8 (Ausnahme) | 12,0 | 0,700 | 0,900 | 1,400 |

Festlegung: S3 und S6 bekommen dasselbe Muster. Minimum und Maximum werden auf 0,1 Minuten
gerundet wie im Datenblatt, der Modus ist so gesetzt, dass der vorgegebene Mittelwert exakt
erhalten bleibt (S3: 4,8 / 5,7 / 7,5, S6: 6,4 / 7,6 / 10,0).

Begründung:

1. Es sind Montagearbeiten derselben Art wie an den Nachbarstationen, mit einem Normalwert und
   gelegentlichen Verzögerungen. Ein rechtsschiefes Dreieck bildet genau das ab: nie deutlich
   schneller als geplant, manchmal länger.
2. Der Auftraggeber hat bei allen anderen Stationen Dreiecke vorgegeben. Die Gruppe führt damit
   seine eigene Modellierungsregel fort, statt eine neue Annahme einzuführen.
3. Das Dreieck ist beschränkt. Es entstehen keine unrealistisch langen Zeiten wie bei der
   Exponentialverteilung, und die Werte lassen sich mit dem Auftraggeber leicht besprechen.

Alternativen für die Sensitivitätsanalyse (Paket 5), alle mit demselben Mittelwert. Der
Variationskoeffizient (VK, Standardabweichung geteilt durch Mittelwert) misst die Streuung:

| Alternative | S3 | S6 | VK | Einordnung |
|---|---|---|---|---|
| konstant | `6.0` | `8.0` | 0 | untere Grenze: keine Streuung |
| Dreieck (Festlegung) | `triangular(4.8, 7.5, 5.7)` | `triangular(6.4, 10.0, 7.6)` | 0,09 | wie die Nachbarstationen |
| gleichverteilt ±20 % | `uniform(4.8, 7.2)` | `uniform(6.4, 9.6)` | 0,12 | ohne häufigsten Wert |
| Erlang, 2 Phasen | `erlang(3.0, 2)` | `erlang(4.0, 2)` | 0,71 | stark streuend |
| exponentiell | `exponential(0.16666666666666666)` | `exponential(0.125)` | 1,0 | obere Grenze, für Montage unplausibel |

Die exponentielle Verteilung ist für eine Montagetätigkeit nicht plausibel. Sie macht null
Minuten zum wahrscheinlichsten Wert und erlaubt sehr lange Zeiten (in P4 bis 101 Minuten bei
einem Mittel von 8). Sie dient nur als Extremfall, um zu zeigen, wie stark die Empfehlung von
der Wahl abhängt.

Erwartete Wirkung (eigene Einordnung, wird in Paket 2 und 5 gemessen): S3 und S6 sind die
letzten Stationen ihrer Linie und mit rund 22 und 21 Fahrrädern je Schicht nur zu etwa 18 und
23 % ausgelastet (22 × 6 / 720 und 21 × 8 / 720). Die Wahl der Verteilung dürfte die
Ausbringung deshalb kaum bewegen. Spürbar wird sie erst, wenn Personal knapp ist.

## S10: Anpassung an die Messreihe

Fakt aus dem Datenblatt (Folie 7): 50 Bearbeitungszeiten aus dem laufenden Betrieb, auf
0,1 Minuten gerundet, keine Verteilung vorgegeben.

### Kennzahlen

| Kennzahl | Wert |
|---|---|
| Mittelwert | 19,03 min |
| Standardabweichung | 2,91 min |
| Variationskoeffizient | 0,15 |
| Median | 18,6 min |
| Minimum / Maximum | 14,7 / 28,2 min |
| Quartile (25 % / 75 %) | 17,4 / 19,6 min |
| Schiefe | 1,40 (deutlich rechtsschief) |
| Exzess | 2,69 (schwerere Ränder als die Normalverteilung) |
| Anteil über 25 Minuten | 6 % (3 Werte: 26,6, 27,7, 28,2) |

Voraussetzung jeder Anpassung ist, dass die Werte unabhängig und ohne Trend sind. Beides ist
erfüllt: Autokorrelation zwischen Nachbarwerten −0,12, Rangkorrelation mit der Messnummer
0,06 (p = 0,70), Lauftest um den Median p = 0,24.

### Vorgehen

Sieben Kandidaten wurden per Maximum-Likelihood angepasst, das heißt mit den Parametern, unter
denen die Messwerte am wahrscheinlichsten sind. „Verschoben“ heißt, dass die Untergrenze mit
geschätzt wird, statt bei null zu liegen. Das ist für Bearbeitungszeiten sinnvoll, weil eine
Verkabelung mit 15 Kabeln eine technische Mindestdauer hat.

Gütemaße:

- AIC (Akaike-Informationskriterium): Abwägung zwischen Anpassung und Zahl der Parameter.
  Kleiner ist besser, Unterschiede unter 2 gelten als gleichwertig.
- Kolmogorov-Smirnov (KS): größter Abstand zwischen beobachteter und angepasster
  Verteilungsfunktion.
- Anderson-Darling (AD): wie KS, gewichtet aber die Ränder stärker. Für Bearbeitungszeiten
  wichtig, weil lange Ausreißer die Warteschlangen treiben.
- Chi-Quadrat über sieben Klassen gleicher Wahrscheinlichkeit (je gut 7 erwartete Werte).

Die üblichen p-Werte von KS und AD gelten nur, wenn die Parameter vorher feststehen. Hier
werden sie aus denselben Daten geschätzt, die Standard-p-Werte wären deshalb zu günstig.
Die p-Werte stammen daher aus einem parametrischen Bootstrap: 1.000 künstliche Messreihen aus
der angepassten Verteilung ziehen, wie die Originale auf 0,1 Minuten runden, jeweils neu
anpassen und zählen, wie oft die Teststatistik mindestens so groß ist wie beim Original.

### Ergebnis der Anpassung

| Kandidat | Parameter | AIC | p KS | p AD | p Chi² | Mittel | Std | Untergrenze | P(> 25) |
|---|---|---|---|---|---|---|---|---|---|
| Normal | 2 | 251,6 | 0,001 | 0,002 | 0,074 | 19,03 | 2,88 | keine | 1,9 % |
| Lognormal | 2 | 243,8 | 0,011 | 0,014 | 0,245 | 19,02 | 2,70 | 0 | 2,3 % |
| Lognormal, verschoben | 3 | 241,0 | 0,084 | 0,038 | 0,053 | 19,03 | 2,82 | 11,77 | 3,7 % |
| **Gamma, verschoben** | 3 | 241,4 | 0,116 | 0,072 | 0,053 | 19,03 | 2,82 | 13,74 | 3,7 % |
| Gamma | 2 | 246,0 | 0,007 | 0,008 | 0,221 | 19,03 | 2,74 | 0 | 2,1 % |
| Weibull | 2 | 264,2 | 0,001 | 0,001 | 0,000 | 18,85 | 3,66 | 0 | 3,2 % |
| Weibull, verschoben | 3 | 241,7 | 0,050 | 0,023 | 0,077 | 19,02 | 2,87 | 14,51 | 3,8 % |

Die Bootstrap-p-Werte sind stabil: Zwei weitere Durchgänge mit je 2.000 Wiederholungen und
anderen Startwerten ergaben für die verschobene Gamma-Verteilung 0,096 und 0,104 (KS) sowie
0,065 und 0,064 (AD).

Diagramme: `ergebnisse/s10_histogramm.png`, `ergebnisse/s10_qq.png`, `ergebnisse/s10_cdf.png`.

### Entscheidung: verschobene Gamma-Verteilung

1. Alle Verteilungen mit Untergrenze null und die Normalverteilung werden von KS und AD auf dem
   5-%-Niveau abgelehnt. Die Messreihe braucht eine Mindestdauer.
2. Die drei verschobenen Kandidaten sind nach AIC gleichwertig (241,0 bis 241,7).
3. Nur die verschobene Gamma-Verteilung wird von keinem der drei Tests auf dem 5-%-Niveau
   abgelehnt. Lognormal und Weibull fallen beim Anderson-Darling-Test durch, also gerade bei den
   Rändern.
4. Die Untergrenze 13,7 Minuten liegt knapp unter dem kleinsten Messwert (14,7) und ist als
   technische Mindestdauer plausibel. Weibull setzt sie mit 14,5 fast auf den kleinsten
   Messwert, Lognormal mit 11,8 deutlich darunter.
5. Gamma ist in der Simulation eine übliche Verteilung für Bearbeitungszeiten und in AnyLogic
   direkt verfügbar.

### Grenzen der Anpassung

- Der Befund ist knapp. Gamma besteht AD mit p = 0,07 und Chi-Quadrat mit p = 0,053, also
  nicht mit großem Abstand. Bei 50 Werten ist das zu erwarten und kein Grund zur Ablehnung,
  sollte aber in der Präsentation ehrlich so benannt werden.
- Alle Kandidaten unterschätzen den oberen Rand. Die drei Werte über 25 Minuten (6 % der
  Messungen) liegen im QQ-Diagramm über der Diagonale, die Gamma-Verteilung erwartet dort nur
  3,7 %. Eigene Einordnung: Die Messreihe sieht aus wie ein Normalbetrieb um 18 bis 19
  Minuten plus gelegentliche Störungen um 27 Minuten. Mit 50 Werten lässt sich ein solches
  Mischmodell aber nicht belastbar schätzen.
- Die Gamma-Verteilung ist nach oben offen. In P4 traten unter 200.000 Ziehungen Einzelwerte bis
  41 Minuten auf, die Wahrscheinlichkeit für mehr als 30 Minuten beträgt 0,3 %. Bei rund 15
  E-Bikes je Schicht ist das im Mittel ein solcher Wert in 22 Schichten. Eine Kappung ist nicht
  vorgesehen, weil die Messreihe selbst schon 28,2 Minuten enthält.

### Wirkung auf das Ergebnis

Eigene Einordnung, wird in Paket 2 (Referenz-DES) und Paket 5 (Sensitivität) gemessen:
S10 ist mit 15 E-Bikes × 19 Minuten / 720 Minuten nur zu rund 40 % ausgelastet und nicht der
Engpass. In der Python-Vorprüfung lieferten das Ziehen direkt aus den 50 Messwerten und ein
konstanter Mittelwert dieselbe Ausbringung. Die Wahl zwischen den verschobenen Kandidaten
dürfte die Empfehlung deshalb nicht verändern. In der Sensitivitätsanalyse wird S10 zusätzlich
mit der empirischen Verteilung der Messwerte gerechnet. Diese Variante kommt ohne jede
Verteilungsannahme aus, reicht aber nicht über 28,2 Minuten hinaus.

## Prüfung in AnyLogic (Probe P4)

Python kann nur zeigen, dass die Ausdrücke der Hilfe entsprechen. Ob AnyLogic sie auch so
rechnet, zeigt Probe P4: ein Modell, das in AnyLogic PLE 8.9.10 je Ausdruck 200.000 Werte zieht.
Ergebnis: 10 von 10 Ausdrücken treffen Mittelwert (±0,5 %) und Standardabweichung (±2 %) der
Hilfedefinition und bleiben in ihren Grenzen. Die Fehllesarten liegen weit daneben, etwa Gamma
mit Rate statt Skala (Mittel 16,1 statt 19,0) oder Erlang mit Rate statt Skala (Mittel 0,5
statt 8,0). Lauf und Prüfung: `../proben/p4-verteilungen/laeufe/run-p4-4600a2fb/`
(`results.csv`, `pruefung.json`).
