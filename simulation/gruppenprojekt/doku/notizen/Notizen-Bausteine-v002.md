# Notizen zu den Prozessbausteinen · Stand Modell-v016

Neue Beschreibungen für alle 79 Bausteine im Flussdiagramm, in Prozessreihenfolge. So stehen sie in Modell-v016. Die Fachlogik ist unverändert.

## Linie Citybike

### einsteuerungCity

```
Start Citybike: neue Räder kommen rein
- Rahmen sind unbegrenzt da, von außen kommt nichts an.
- Beim Schichtstart wird die Linie bis zum WIP-Limit gefüllt.
- Ausgelöst per inject() aus startSchicht() und imLager().
- R4: Pro Typ dürfen nur so viele unfertige Räder gleichzeitig unterwegs sein, wie das WIP-Limit erlaubt.
- A7: Sobald ein WIP-Platz frei wird, startet sofort das nächste Rad.
Danach: wipBereichCity.
```

Bisher (216 Zeichen): Modul 1: Einsteuerung Citybike. Rahmen sind unbegrenzt vorhanden. Beim Start und immer wenn ein Fahrrad das Fertigwarenlager erreicht, startet ein neues (R4, A7). Aufruf über inject() in startSchicht() und imLager().

### wipBereichCity

```
WIP-Bereich Citybike beginnt
- Das Limit steht in wipCity, im Ist 3.
- Ist es voll, startet erst wieder ein Rad, wenn eins im Lager ankommt.
- R4: Pro Typ dürfen nur so viele unfertige Räder gleichzeitig unterwegs sein, wie das WIP-Limit erlaubt.
- M6: Das WIP-Limit ist je Typ zwischen 3 und 6 frei einstellbar und kostet nichts.
- A8: Ein Rad zählt als unfertig, bis es im Fertigwarenlager ankommt, also inklusive der letzten Fahrt.
Danach: warteS1.
```

Bisher (199 Zeichen): Modul 1: Beginn des WIP-Bereichs Citybike. Höchstens wipCity Fahrräder dieses Typs gleichzeitig im Prozess (R4, M6). Gezählt bis zum Fertigwarenlager (A8). entitiesInside() liefert den aktuellen WIP.

### warteS1

```
Warteschlange vor S1 (Rahmenbau A)
- Hier stehen die Räder, bis die Station frei ist. Wer zuerst kommt, ist zuerst dran.
- Material pro Rad: 1 Stück M1.
- Die Freigabe steuern anfordern(0) und beginnen(0).
- R7: Die Arbeit startet erst, wenn Platz frei ist, das Material da ist und eine Person frei ist.
- R8: Vor jeder Station gibt es eine unbegrenzte Schlange, abgearbeitet wird nach FIFO.
- A10: Eine Person wird erst angefordert, wenn das Material da ist, sonst stünde sie ohne Material herum.
Danach: belegePersonS1 holt die Person aus dem Pool.
```

Bisher (218 Zeichen): Modul 1–3: Warteschlange vor S1 Rahmenbau A, unbegrenzt (R8). FIFO (R8). Ein Fahrrad wird erst freigegeben, wenn Platz, Material (1 × M1) und Personal da sind (R7, A10, A11). Gesteuert von anfordern(0) und beginnen(0).

### belegePersonS1

```
S1: Person aus dem Pool holen
- Im Ist eine Person, mit Zusatzperson zwei.
- Wer die nächste freie Person kriegt, rechnet personalVerteilen() vorher aus.
- R13: Alle Leute kommen aus einem gemeinsamen Pool und können an jeder Station arbeiten.
- A11: Freie Personen gehen an die Station, die zuerst angefragt hat.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
Danach: bearbeitungS1, die eigentliche Arbeit.
```

Bisher (186 Zeichen): Modul 3: S1 bindet Personen aus dem gemeinsamen Pool, eine im Ist, zwei mit Zusatzperson (R13, M1). Die Zuteilung in Anforderungsreihenfolge rechnet personalVerteilen() vorher aus (A11).

### bearbeitungS1

```
S1 Rahmenbau A: hier wird gearbeitet
- Dauer: Dreieck Min 6,4 / Modus 7,6 / Max 10,0 Minuten.
- Die Zeit zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet sie nur ab. So zählen Auslastung und Personal ab dem Start der Arbeit.
- Beim Start nimmt die Station 1 Stück M1 aus dem Puffer und prüft gleich danach, ob sie nachbestellen muss.
- R9: Die Bearbeitungszeiten sind Dreiecksverteilungen, Min, Modus und Max stehen im Datenblatt.
- R6: Eine Station bearbeitet normalerweise nur ein Rad gleichzeitig.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
- M2: Ein zweiter Arbeitsplatz erlaubt zwei Räder gleichzeitig mit voller Zeit, nur an einer Station und nicht in S11 (4.500 €).
Danach: gibPersonFreiS1.
```

Bisher (556 Zeichen): Modul 1: Bearbeitung an S1 Rahmenbau A. Dauer triangular(6.4, 10.0, 7.6) Minuten (Minimum/Modus/Maximum, R9–R12), mit Zusatzperson × 0,7 (M1). Ein Fahrrad zur Zeit (R6), mit zweitem Arbeitsplatz oder zweiter Kabine zwei (M2, M3). Die Zeit aus dem Datenblatt zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet agent.dauer ab. Grund: Auslastung und Personalbindung werden ab Arbeitsbeginn gebucht, und die Sensitivitätsanalyse schaltet an S3, S6 und S10 zwischen Verteilungen um (A1, A2) und skaliert an S11 mit lackfaktor.

### gibPersonFreiS1

```
S1: Person wieder freigeben
- Die Person geht sofort zurück in den Pool, das Rad fährt ohne sie weiter.
- Direkt danach bekommt die nächste wartende Station ihre Person.
- R14: Eine Person ist nur während der Bearbeitung an eine Station gebunden.
- A6: Personal wechselt ohne Zeitverlust zwischen den Stationen.
Danach: fahrtNachS1, das Rad fährt weiter.
```

Bisher (118 Zeichen): Modul 3: Die Person wird nach der Bearbeitung an S1 sofort wieder frei (R14). Danach werden wartende Anfragen bedient.

### fahrtNachS1

```
Schiene von S1 zu S2 (Komponentenmontage A)
- Fahrzeit 2 Minuten.
- S1 ist wieder frei, sobald das Rad losfährt.
- R15: Die Räder fahren auf Schienen ohne Personal, mit festen Wegezeiten aus dem Datenblatt.
- A12: Auf den Schienen ist unbegrenzt Platz, die Räder behindern sich nicht.
Danach: warteS2.
```

Bisher (132 Zeichen): Modul 1: Schienentransport von S1 zur nächste Station, feste Wegezeit 2 Minuten, ohne Personal und ohne Kapazitätsgrenze (R15, A12).

### warteS2

```
Warteschlange vor S2 (Komponentenmontage A)
- Hier stehen die Räder, bis die Station frei ist. Wer zuerst kommt, ist zuerst dran.
- Material pro Rad: 1 Stück M2.
- Die Freigabe steuern anfordern(1) und beginnen(1).
- R7: Die Arbeit startet erst, wenn Platz frei ist, das Material da ist und eine Person frei ist.
- R8: Vor jeder Station gibt es eine unbegrenzte Schlange, abgearbeitet wird nach FIFO.
- A10: Eine Person wird erst angefordert, wenn das Material da ist, sonst stünde sie ohne Material herum.
Danach: belegePersonS2 holt die Person aus dem Pool.
```

Bisher (227 Zeichen): Modul 1–3: Warteschlange vor S2 Komponentenmontage A, unbegrenzt (R8). FIFO (R8). Ein Fahrrad wird erst freigegeben, wenn Platz, Material (1 × M2) und Personal da sind (R7, A10, A11). Gesteuert von anfordern(1) und beginnen(1).

### belegePersonS2

```
S2: Person aus dem Pool holen
- Im Ist eine Person, mit Zusatzperson zwei.
- Wer die nächste freie Person kriegt, rechnet personalVerteilen() vorher aus.
- R13: Alle Leute kommen aus einem gemeinsamen Pool und können an jeder Station arbeiten.
- A11: Freie Personen gehen an die Station, die zuerst angefragt hat.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
Danach: bearbeitungS2, die eigentliche Arbeit.
```

Bisher (186 Zeichen): Modul 3: S2 bindet Personen aus dem gemeinsamen Pool, eine im Ist, zwei mit Zusatzperson (R13, M1). Die Zuteilung in Anforderungsreihenfolge rechnet personalVerteilen() vorher aus (A11).

### bearbeitungS2

```
S2 Komponentenmontage A: hier wird gearbeitet
- Dauer: Dreieck Min 5,6 / Modus 6,7 / Max 8,7 Minuten.
- Die Zeit zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet sie nur ab. So zählen Auslastung und Personal ab dem Start der Arbeit.
- Beim Start nimmt die Station 1 Stück M2 aus dem Puffer und prüft gleich danach, ob sie nachbestellen muss.
- R9: Die Bearbeitungszeiten sind Dreiecksverteilungen, Min, Modus und Max stehen im Datenblatt.
- R6: Eine Station bearbeitet normalerweise nur ein Rad gleichzeitig.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
- M2: Ein zweiter Arbeitsplatz erlaubt zwei Räder gleichzeitig mit voller Zeit, nur an einer Station und nicht in S11 (4.500 €).
Danach: gibPersonFreiS2.
```

Bisher (564 Zeichen): Modul 1: Bearbeitung an S2 Komponentenmontage A. Dauer triangular(5.6, 8.7, 6.7) Minuten (Minimum/Modus/Maximum, R9–R12), mit Zusatzperson × 0,7 (M1). Ein Fahrrad zur Zeit (R6), mit zweitem Arbeitsplatz oder zweiter Kabine zwei (M2, M3). Die Zeit aus dem Datenblatt zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet agent.dauer ab. Grund: Auslastung und Personalbindung werden ab Arbeitsbeginn gebucht, und die Sensitivitätsanalyse schaltet an S3, S6 und S10 zwischen Verteilungen um (A1, A2) und skaliert an S11 mit lackfaktor.

### gibPersonFreiS2

```
S2: Person wieder freigeben
- Die Person geht sofort zurück in den Pool, das Rad fährt ohne sie weiter.
- Direkt danach bekommt die nächste wartende Station ihre Person.
- R14: Eine Person ist nur während der Bearbeitung an eine Station gebunden.
- A6: Personal wechselt ohne Zeitverlust zwischen den Stationen.
Danach: fahrtNachS2, das Rad fährt weiter.
```

Bisher (118 Zeichen): Modul 3: Die Person wird nach der Bearbeitung an S2 sofort wieder frei (R14). Danach werden wartende Anfragen bedient.

### fahrtNachS2

```
Schiene von S2 zu der Lackiererei S11
- Fahrzeit 5 Minuten.
- S2 ist wieder frei, sobald das Rad losfährt.
- R15: Die Räder fahren auf Schienen ohne Personal, mit festen Wegezeiten aus dem Datenblatt.
- A12: Auf den Schienen ist unbegrenzt Platz, die Räder behindern sich nicht.
Danach: warteS11.
```

Bisher (132 Zeichen): Modul 1: Schienentransport von S2 zur nächste Station, feste Wegezeit 5 Minuten, ohne Personal und ohne Kapazitätsgrenze (R15, A12).

## Linie Mountainbike

### einsteuerungMtb

```
Start Mountainbike: neue Räder kommen rein
- Rahmen sind unbegrenzt da, von außen kommt nichts an.
- Beim Schichtstart wird die Linie bis zum WIP-Limit gefüllt.
- Ausgelöst per inject() aus startSchicht() und imLager().
- R4: Pro Typ dürfen nur so viele unfertige Räder gleichzeitig unterwegs sein, wie das WIP-Limit erlaubt.
- A7: Sobald ein WIP-Platz frei wird, startet sofort das nächste Rad.
Danach: wipBereichMtb.
```

Bisher (220 Zeichen): Modul 1: Einsteuerung Mountainbike. Rahmen sind unbegrenzt vorhanden. Beim Start und immer wenn ein Fahrrad das Fertigwarenlager erreicht, startet ein neues (R4, A7). Aufruf über inject() in startSchicht() und imLager().

### wipBereichMtb

```
WIP-Bereich Mountainbike beginnt
- Das Limit steht in wipMtb, im Ist 3.
- Ist es voll, startet erst wieder ein Rad, wenn eins im Lager ankommt.
- R4: Pro Typ dürfen nur so viele unfertige Räder gleichzeitig unterwegs sein, wie das WIP-Limit erlaubt.
- M6: Das WIP-Limit ist je Typ zwischen 3 und 6 frei einstellbar und kostet nichts.
- A8: Ein Rad zählt als unfertig, bis es im Fertigwarenlager ankommt, also inklusive der letzten Fahrt.
Danach: warteS4.
```

Bisher (202 Zeichen): Modul 1: Beginn des WIP-Bereichs Mountainbike. Höchstens wipMtb Fahrräder dieses Typs gleichzeitig im Prozess (R4, M6). Gezählt bis zum Fertigwarenlager (A8). entitiesInside() liefert den aktuellen WIP.

### warteS4

```
Warteschlange vor S4 (Rahmenbau B)
- Hier stehen die Räder, bis die Station frei ist. Wer zuerst kommt, ist zuerst dran.
- Material pro Rad: 1 Stück M4.
- Die Freigabe steuern anfordern(3) und beginnen(3).
- R7: Die Arbeit startet erst, wenn Platz frei ist, das Material da ist und eine Person frei ist.
- R8: Vor jeder Station gibt es eine unbegrenzte Schlange, abgearbeitet wird nach FIFO.
- A10: Eine Person wird erst angefordert, wenn das Material da ist, sonst stünde sie ohne Material herum.
Danach: belegePersonS4 holt die Person aus dem Pool.
```

Bisher (218 Zeichen): Modul 1–3: Warteschlange vor S4 Rahmenbau B, unbegrenzt (R8). FIFO (R8). Ein Fahrrad wird erst freigegeben, wenn Platz, Material (1 × M4) und Personal da sind (R7, A10, A11). Gesteuert von anfordern(3) und beginnen(3).

### belegePersonS4

```
S4: Person aus dem Pool holen
- Im Ist eine Person, mit Zusatzperson zwei.
- Wer die nächste freie Person kriegt, rechnet personalVerteilen() vorher aus.
- R13: Alle Leute kommen aus einem gemeinsamen Pool und können an jeder Station arbeiten.
- A11: Freie Personen gehen an die Station, die zuerst angefragt hat.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
Danach: bearbeitungS4, die eigentliche Arbeit.
```

Bisher (186 Zeichen): Modul 3: S4 bindet Personen aus dem gemeinsamen Pool, eine im Ist, zwei mit Zusatzperson (R13, M1). Die Zuteilung in Anforderungsreihenfolge rechnet personalVerteilen() vorher aus (A11).

### bearbeitungS4

```
S4 Rahmenbau B: hier wird gearbeitet
- Dauer: Dreieck Min 7,2 / Modus 8,6 / Max 11,2 Minuten.
- Die Zeit zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet sie nur ab. So zählen Auslastung und Personal ab dem Start der Arbeit.
- Beim Start nimmt die Station 1 Stück M4 aus dem Puffer und prüft gleich danach, ob sie nachbestellen muss.
- R9: Die Bearbeitungszeiten sind Dreiecksverteilungen, Min, Modus und Max stehen im Datenblatt.
- R6: Eine Station bearbeitet normalerweise nur ein Rad gleichzeitig.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
- M2: Ein zweiter Arbeitsplatz erlaubt zwei Räder gleichzeitig mit voller Zeit, nur an einer Station und nicht in S11 (4.500 €).
Danach: gibPersonFreiS4.
```

Bisher (556 Zeichen): Modul 1: Bearbeitung an S4 Rahmenbau B. Dauer triangular(7.2, 11.2, 8.6) Minuten (Minimum/Modus/Maximum, R9–R12), mit Zusatzperson × 0,7 (M1). Ein Fahrrad zur Zeit (R6), mit zweitem Arbeitsplatz oder zweiter Kabine zwei (M2, M3). Die Zeit aus dem Datenblatt zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet agent.dauer ab. Grund: Auslastung und Personalbindung werden ab Arbeitsbeginn gebucht, und die Sensitivitätsanalyse schaltet an S3, S6 und S10 zwischen Verteilungen um (A1, A2) und skaliert an S11 mit lackfaktor.

### gibPersonFreiS4

```
S4: Person wieder freigeben
- Die Person geht sofort zurück in den Pool, das Rad fährt ohne sie weiter.
- Direkt danach bekommt die nächste wartende Station ihre Person.
- R14: Eine Person ist nur während der Bearbeitung an eine Station gebunden.
- A6: Personal wechselt ohne Zeitverlust zwischen den Stationen.
Danach: fahrtNachS4, das Rad fährt weiter.
```

Bisher (118 Zeichen): Modul 3: Die Person wird nach der Bearbeitung an S4 sofort wieder frei (R14). Danach werden wartende Anfragen bedient.

### fahrtNachS4

```
Schiene von S4 zu S5 (Komponentenmontage B)
- Fahrzeit 2 Minuten.
- S4 ist wieder frei, sobald das Rad losfährt.
- R15: Die Räder fahren auf Schienen ohne Personal, mit festen Wegezeiten aus dem Datenblatt.
- A12: Auf den Schienen ist unbegrenzt Platz, die Räder behindern sich nicht.
Danach: warteS5.
```

Bisher (132 Zeichen): Modul 1: Schienentransport von S4 zur nächste Station, feste Wegezeit 2 Minuten, ohne Personal und ohne Kapazitätsgrenze (R15, A12).

### warteS5

```
Warteschlange vor S5 (Komponentenmontage B)
- Hier stehen die Räder, bis die Station frei ist. Wer zuerst kommt, ist zuerst dran.
- Material pro Rad: 1 Stück M5.
- Die Freigabe steuern anfordern(4) und beginnen(4).
- R7: Die Arbeit startet erst, wenn Platz frei ist, das Material da ist und eine Person frei ist.
- R8: Vor jeder Station gibt es eine unbegrenzte Schlange, abgearbeitet wird nach FIFO.
- A10: Eine Person wird erst angefordert, wenn das Material da ist, sonst stünde sie ohne Material herum.
Danach: belegePersonS5 holt die Person aus dem Pool.
```

Bisher (227 Zeichen): Modul 1–3: Warteschlange vor S5 Komponentenmontage B, unbegrenzt (R8). FIFO (R8). Ein Fahrrad wird erst freigegeben, wenn Platz, Material (1 × M5) und Personal da sind (R7, A10, A11). Gesteuert von anfordern(4) und beginnen(4).

### belegePersonS5

```
S5: Person aus dem Pool holen
- Im Ist eine Person, mit Zusatzperson zwei.
- Wer die nächste freie Person kriegt, rechnet personalVerteilen() vorher aus.
- R13: Alle Leute kommen aus einem gemeinsamen Pool und können an jeder Station arbeiten.
- A11: Freie Personen gehen an die Station, die zuerst angefragt hat.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
Danach: bearbeitungS5, die eigentliche Arbeit.
```

Bisher (186 Zeichen): Modul 3: S5 bindet Personen aus dem gemeinsamen Pool, eine im Ist, zwei mit Zusatzperson (R13, M1). Die Zuteilung in Anforderungsreihenfolge rechnet personalVerteilen() vorher aus (A11).

### bearbeitungS5

```
S5 Komponentenmontage B: hier wird gearbeitet
- Dauer: Dreieck Min 6,4 / Modus 7,6 / Max 10,0 Minuten.
- Die Zeit zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet sie nur ab. So zählen Auslastung und Personal ab dem Start der Arbeit.
- Beim Start nimmt die Station 1 Stück M5 aus dem Puffer und prüft gleich danach, ob sie nachbestellen muss.
- R9: Die Bearbeitungszeiten sind Dreiecksverteilungen, Min, Modus und Max stehen im Datenblatt.
- R6: Eine Station bearbeitet normalerweise nur ein Rad gleichzeitig.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
- M2: Ein zweiter Arbeitsplatz erlaubt zwei Räder gleichzeitig mit voller Zeit, nur an einer Station und nicht in S11 (4.500 €).
Danach: gibPersonFreiS5.
```

Bisher (565 Zeichen): Modul 1: Bearbeitung an S5 Komponentenmontage B. Dauer triangular(6.4, 10.0, 7.6) Minuten (Minimum/Modus/Maximum, R9–R12), mit Zusatzperson × 0,7 (M1). Ein Fahrrad zur Zeit (R6), mit zweitem Arbeitsplatz oder zweiter Kabine zwei (M2, M3). Die Zeit aus dem Datenblatt zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet agent.dauer ab. Grund: Auslastung und Personalbindung werden ab Arbeitsbeginn gebucht, und die Sensitivitätsanalyse schaltet an S3, S6 und S10 zwischen Verteilungen um (A1, A2) und skaliert an S11 mit lackfaktor.

### gibPersonFreiS5

```
S5: Person wieder freigeben
- Die Person geht sofort zurück in den Pool, das Rad fährt ohne sie weiter.
- Direkt danach bekommt die nächste wartende Station ihre Person.
- R14: Eine Person ist nur während der Bearbeitung an eine Station gebunden.
- A6: Personal wechselt ohne Zeitverlust zwischen den Stationen.
Danach: fahrtNachS5, das Rad fährt weiter.
```

Bisher (118 Zeichen): Modul 3: Die Person wird nach der Bearbeitung an S5 sofort wieder frei (R14). Danach werden wartende Anfragen bedient.

### fahrtNachS5

```
Schiene von S5 zu der Lackiererei S11
- Fahrzeit 5 Minuten.
- S5 ist wieder frei, sobald das Rad losfährt.
- R15: Die Räder fahren auf Schienen ohne Personal, mit festen Wegezeiten aus dem Datenblatt.
- A12: Auf den Schienen ist unbegrenzt Platz, die Räder behindern sich nicht.
Danach: warteS11.
```

Bisher (132 Zeichen): Modul 1: Schienentransport von S5 zur nächste Station, feste Wegezeit 5 Minuten, ohne Personal und ohne Kapazitätsgrenze (R15, A12).

## Linie E-Bike

### einsteuerungEbike

```
Start E-Bike: neue Räder kommen rein
- Rahmen sind unbegrenzt da, von außen kommt nichts an.
- Beim Schichtstart wird die Linie bis zum WIP-Limit gefüllt.
- Ausgelöst per inject() aus startSchicht() und imLager().
- R4: Pro Typ dürfen nur so viele unfertige Räder gleichzeitig unterwegs sein, wie das WIP-Limit erlaubt.
- A7: Sobald ein WIP-Platz frei wird, startet sofort das nächste Rad.
Danach: wipBereichEbike.
```

Bisher (214 Zeichen): Modul 1: Einsteuerung E-Bike. Rahmen sind unbegrenzt vorhanden. Beim Start und immer wenn ein Fahrrad das Fertigwarenlager erreicht, startet ein neues (R4, A7). Aufruf über inject() in startSchicht() und imLager().

### wipBereichEbike

```
WIP-Bereich E-Bike beginnt
- Das Limit steht in wipEbike, im Ist 3.
- Ist es voll, startet erst wieder ein Rad, wenn eins im Lager ankommt.
- R4: Pro Typ dürfen nur so viele unfertige Räder gleichzeitig unterwegs sein, wie das WIP-Limit erlaubt.
- M6: Das WIP-Limit ist je Typ zwischen 3 und 6 frei einstellbar und kostet nichts.
- A8: Ein Rad zählt als unfertig, bis es im Fertigwarenlager ankommt, also inklusive der letzten Fahrt.
Danach: warteS7.
```

Bisher (198 Zeichen): Modul 1: Beginn des WIP-Bereichs E-Bike. Höchstens wipEbike Fahrräder dieses Typs gleichzeitig im Prozess (R4, M6). Gezählt bis zum Fertigwarenlager (A8). entitiesInside() liefert den aktuellen WIP.

### warteS7

```
Warteschlange vor S7 (Rahmenbau C)
- Hier stehen die Räder, bis die Station frei ist. Wer zuerst kommt, ist zuerst dran.
- Material pro Rad: 1 Stück M7.
- Die Freigabe steuern anfordern(6) und beginnen(6).
- R7: Die Arbeit startet erst, wenn Platz frei ist, das Material da ist und eine Person frei ist.
- R8: Vor jeder Station gibt es eine unbegrenzte Schlange, abgearbeitet wird nach FIFO.
- A10: Eine Person wird erst angefordert, wenn das Material da ist, sonst stünde sie ohne Material herum.
Danach: belegePersonS7 holt die Person aus dem Pool.
```

Bisher (218 Zeichen): Modul 1–3: Warteschlange vor S7 Rahmenbau C, unbegrenzt (R8). FIFO (R8). Ein Fahrrad wird erst freigegeben, wenn Platz, Material (1 × M7) und Personal da sind (R7, A10, A11). Gesteuert von anfordern(6) und beginnen(6).

### belegePersonS7

```
S7: Person aus dem Pool holen
- Im Ist eine Person, mit Zusatzperson zwei.
- Wer die nächste freie Person kriegt, rechnet personalVerteilen() vorher aus.
- R13: Alle Leute kommen aus einem gemeinsamen Pool und können an jeder Station arbeiten.
- A11: Freie Personen gehen an die Station, die zuerst angefragt hat.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
Danach: bearbeitungS7, die eigentliche Arbeit.
```

Bisher (186 Zeichen): Modul 3: S7 bindet Personen aus dem gemeinsamen Pool, eine im Ist, zwei mit Zusatzperson (R13, M1). Die Zuteilung in Anforderungsreihenfolge rechnet personalVerteilen() vorher aus (A11).

### bearbeitungS7

```
S7 Rahmenbau C: hier wird gearbeitet
- Dauer: Dreieck Min 8,8 / Modus 10,5 / Max 13,7 Minuten.
- Die Zeit zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet sie nur ab. So zählen Auslastung und Personal ab dem Start der Arbeit.
- Beim Start nimmt die Station 1 Stück M7 aus dem Puffer und prüft gleich danach, ob sie nachbestellen muss.
- R9: Die Bearbeitungszeiten sind Dreiecksverteilungen, Min, Modus und Max stehen im Datenblatt.
- R6: Eine Station bearbeitet normalerweise nur ein Rad gleichzeitig.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
- M2: Ein zweiter Arbeitsplatz erlaubt zwei Räder gleichzeitig mit voller Zeit, nur an einer Station und nicht in S11 (4.500 €).
Danach: gibPersonFreiS7.
```

Bisher (557 Zeichen): Modul 1: Bearbeitung an S7 Rahmenbau C. Dauer triangular(8.8, 13.7, 10.5) Minuten (Minimum/Modus/Maximum, R9–R12), mit Zusatzperson × 0,7 (M1). Ein Fahrrad zur Zeit (R6), mit zweitem Arbeitsplatz oder zweiter Kabine zwei (M2, M3). Die Zeit aus dem Datenblatt zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet agent.dauer ab. Grund: Auslastung und Personalbindung werden ab Arbeitsbeginn gebucht, und die Sensitivitätsanalyse schaltet an S3, S6 und S10 zwischen Verteilungen um (A1, A2) und skaliert an S11 mit lackfaktor.

### gibPersonFreiS7

```
S7: Person wieder freigeben
- Die Person geht sofort zurück in den Pool, das Rad fährt ohne sie weiter.
- Direkt danach bekommt die nächste wartende Station ihre Person.
- R14: Eine Person ist nur während der Bearbeitung an eine Station gebunden.
- A6: Personal wechselt ohne Zeitverlust zwischen den Stationen.
Danach: fahrtNachS7, das Rad fährt weiter.
```

Bisher (118 Zeichen): Modul 3: Die Person wird nach der Bearbeitung an S7 sofort wieder frei (R14). Danach werden wartende Anfragen bedient.

### fahrtNachS7

```
Schiene von S7 zu S8 (Motorinstallation)
- Fahrzeit 2 Minuten.
- S7 ist wieder frei, sobald das Rad losfährt.
- R15: Die Räder fahren auf Schienen ohne Personal, mit festen Wegezeiten aus dem Datenblatt.
- A12: Auf den Schienen ist unbegrenzt Platz, die Räder behindern sich nicht.
Danach: warteS8.
```

Bisher (132 Zeichen): Modul 1: Schienentransport von S7 zur nächste Station, feste Wegezeit 2 Minuten, ohne Personal und ohne Kapazitätsgrenze (R15, A12).

### warteS8

```
Warteschlange vor S8 (Motorinstallation)
- Hier stehen die Räder, bis die Station frei ist. Wer zuerst kommt, ist zuerst dran.
- Material pro Rad: 1 Stück M8.
- Die Freigabe steuern anfordern(7) und beginnen(7).
- R7: Die Arbeit startet erst, wenn Platz frei ist, das Material da ist und eine Person frei ist.
- R8: Vor jeder Station gibt es eine unbegrenzte Schlange, abgearbeitet wird nach FIFO.
- A10: Eine Person wird erst angefordert, wenn das Material da ist, sonst stünde sie ohne Material herum.
Danach: belegePersonS8 holt die Person aus dem Pool.
```

Bisher (224 Zeichen): Modul 1–3: Warteschlange vor S8 Motorinstallation, unbegrenzt (R8). FIFO (R8). Ein Fahrrad wird erst freigegeben, wenn Platz, Material (1 × M8) und Personal da sind (R7, A10, A11). Gesteuert von anfordern(7) und beginnen(7).

### belegePersonS8

```
S8: Person aus dem Pool holen
- Im Ist eine Person, mit Zusatzperson zwei.
- Wer die nächste freie Person kriegt, rechnet personalVerteilen() vorher aus.
- R13: Alle Leute kommen aus einem gemeinsamen Pool und können an jeder Station arbeiten.
- A11: Freie Personen gehen an die Station, die zuerst angefragt hat.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
Danach: bearbeitungS8, die eigentliche Arbeit.
```

Bisher (186 Zeichen): Modul 3: S8 bindet Personen aus dem gemeinsamen Pool, eine im Ist, zwei mit Zusatzperson (R13, M1). Die Zuteilung in Anforderungsreihenfolge rechnet personalVerteilen() vorher aus (A11).

### bearbeitungS8

```
S8 Motorinstallation: hier wird gearbeitet
- Dauer: Dreieck Min 8,4 / Modus 10,8 / Max 16,8 Minuten.
- Die Zeit zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet sie nur ab. So zählen Auslastung und Personal ab dem Start der Arbeit.
- Beim Start nimmt die Station 1 Stück M8 aus dem Puffer und prüft gleich danach, ob sie nachbestellen muss.
- R9: Die Bearbeitungszeiten sind Dreiecksverteilungen, Min, Modus und Max stehen im Datenblatt.
- R6: Eine Station bearbeitet normalerweise nur ein Rad gleichzeitig.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
- M2: Ein zweiter Arbeitsplatz erlaubt zwei Räder gleichzeitig mit voller Zeit, nur an einer Station und nicht in S11 (4.500 €).
Danach: gibPersonFreiS8.
```

Bisher (563 Zeichen): Modul 1: Bearbeitung an S8 Motorinstallation. Dauer triangular(8.4, 16.8, 10.8) Minuten (Minimum/Modus/Maximum, R9–R12), mit Zusatzperson × 0,7 (M1). Ein Fahrrad zur Zeit (R6), mit zweitem Arbeitsplatz oder zweiter Kabine zwei (M2, M3). Die Zeit aus dem Datenblatt zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet agent.dauer ab. Grund: Auslastung und Personalbindung werden ab Arbeitsbeginn gebucht, und die Sensitivitätsanalyse schaltet an S3, S6 und S10 zwischen Verteilungen um (A1, A2) und skaliert an S11 mit lackfaktor.

### gibPersonFreiS8

```
S8: Person wieder freigeben
- Die Person geht sofort zurück in den Pool, das Rad fährt ohne sie weiter.
- Direkt danach bekommt die nächste wartende Station ihre Person.
- R14: Eine Person ist nur während der Bearbeitung an eine Station gebunden.
- A6: Personal wechselt ohne Zeitverlust zwischen den Stationen.
Danach: fahrtNachS8, das Rad fährt weiter.
```

Bisher (118 Zeichen): Modul 3: Die Person wird nach der Bearbeitung an S8 sofort wieder frei (R14). Danach werden wartende Anfragen bedient.

### fahrtNachS8

```
Schiene von S8 zu der Lackiererei S11
- Fahrzeit 5 Minuten.
- S8 ist wieder frei, sobald das Rad losfährt.
- R15: Die Räder fahren auf Schienen ohne Personal, mit festen Wegezeiten aus dem Datenblatt.
- A12: Auf den Schienen ist unbegrenzt Platz, die Räder behindern sich nicht.
Danach: warteS11.
```

Bisher (132 Zeichen): Modul 1: Schienentransport von S8 zur nächste Station, feste Wegezeit 5 Minuten, ohne Personal und ohne Kapazitätsgrenze (R15, A12).

## Lackiererei S11 (gemeinsam)

### warteS11

```
Warteschlange vor S11 (Lackiererei)
- Hier laufen alle drei Linien zusammen, das ist unser Engpass.
- Wer als Nächstes lackiert wird, entscheidet der Parameter regel, im Ist FIFO (Logik in waehleLack()).
- Material braucht S11 nicht.
- Die Freigabe steuern anfordern(10) und beginnen(10).
- R7: Die Arbeit startet erst, wenn Platz frei ist, das Material da ist und eine Person frei ist.
- R8: Vor jeder Station gibt es eine unbegrenzte Schlange, abgearbeitet wird nach FIFO.
- M7: In der Lackiererei kann statt FIFO eine andere Reihenfolge gelten.
Danach: belegePersonS11 holt die Person aus dem Pool.
```

Bisher (308 Zeichen): Modul 1–3: Warteschlange vor S11 Lackiererei, unbegrenzt (R8). Welches Fahrrad als nächstes lackiert wird, bestimmt der Parameter regel (M7, waehleLack). Ein Fahrrad wird erst freigegeben, wenn Platz, Material (kein Material) und Personal da sind (R7, A10, A11). Gesteuert von anfordern(10) und beginnen(10).

### belegePersonS11

```
S11: Person aus dem Pool holen
- Im Ist eine Person, mit Zusatzperson zwei.
- Wer die nächste freie Person kriegt, rechnet personalVerteilen() vorher aus.
- R13: Alle Leute kommen aus einem gemeinsamen Pool und können an jeder Station arbeiten.
- A11: Freie Personen gehen an die Station, die zuerst angefragt hat.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
Danach: bearbeitungS11, die eigentliche Arbeit.
```

Bisher (187 Zeichen): Modul 3: S11 bindet Personen aus dem gemeinsamen Pool, eine im Ist, zwei mit Zusatzperson (R13, M1). Die Zuteilung in Anforderungsreihenfolge rechnet personalVerteilen() vorher aus (A11).

### bearbeitungS11

```
S11 Lackiererei: hier wird gearbeitet
- Dauer: je Typ ein Dreieck: Citybike 8,1 / 9,0 / 9,9, Mountainbike 10,8 / 12,0 / 13,2, E-Bike 13,5 / 15,0 / 16,5 Minuten (Min / Modus / Max).
- Die Zeit zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet sie nur ab. So zählen Auslastung und Personal ab dem Start der Arbeit.
- Für die Sensitivitätsanalyse lassen sich die Lackierzeiten mit lackfaktor strecken.
- R10: In der Lackiererei hat jeder Typ seine eigene Bearbeitungszeit.
- R6: Eine Station bearbeitet normalerweise nur ein Rad gleichzeitig.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
- M3: Eine zweite Lackierkabine erlaubt zwei Räder gleichzeitig in S11 (9.000 €).
Danach: gibPersonFreiS11.
```

Bisher (610 Zeichen): Modul 1: Bearbeitung an S11 Lackiererei. Dauer je Typ Citybike 8.1/9.0/9.9, Mountainbike 10.8/12.0/13.2, E-Bike 13.5/15.0/16.5 Minuten (Minimum/Modus/Maximum, R9–R12), mit Zusatzperson × 0,7 (M1). Ein Fahrrad zur Zeit (R6), mit zweitem Arbeitsplatz oder zweiter Kabine zwei (M2, M3). Die Zeit aus dem Datenblatt zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet agent.dauer ab. Grund: Auslastung und Personalbindung werden ab Arbeitsbeginn gebucht, und die Sensitivitätsanalyse schaltet an S3, S6 und S10 zwischen Verteilungen um (A1, A2) und skaliert an S11 mit lackfaktor.

### gibPersonFreiS11

```
S11: Person wieder freigeben
- Die Person geht sofort zurück in den Pool, das Rad fährt ohne sie weiter.
- Direkt danach bekommt die nächste wartende Station ihre Person.
- R14: Eine Person ist nur während der Bearbeitung an eine Station gebunden.
- A6: Personal wechselt ohne Zeitverlust zwischen den Stationen.
Danach: fahrtNachS11, das Rad fährt weiter.
```

Bisher (119 Zeichen): Modul 3: Die Person wird nach der Bearbeitung an S11 sofort wieder frei (R14). Danach werden wartende Anfragen bedient.

### fahrtNachS11

```
Schiene von der Lackiererei zurück
- Fahrzeit 5 Minuten.
- S11 ist wieder frei, sobald das Rad losfährt.
- R15: Die Räder fahren auf Schienen ohne Personal, mit festen Wegezeiten aus dem Datenblatt.
- A12: Auf den Schienen ist unbegrenzt Platz, die Räder behindern sich nicht.
Danach: nachTyp schickt das Rad auf seine eigene Linie zurück.
```

Bisher (133 Zeichen): Modul 1: Schienentransport von S11 zur nächste Station, feste Wegezeit 5 Minuten, ohne Personal und ohne Kapazitätsgrenze (R15, A12).

### nachTyp

```
Weiche nach der Lackiererei
- Ausgang 1: Citybike zu S3. Ausgang 2: Mountainbike zu S6. Ausgang 3: E-Bike zu S9.
- R5: Jeder Typ hat seine eigene Linie, nur die Lackiererei S11 teilen sich alle drei.
Danach: warteS3, warteS6 oder warteS9.
```

Bisher (146 Zeichen): Modul 1: Nach der Lackiererei fährt jedes Fahrrad auf seine eigene Linie zurück: Ausgang 1 Citybike → S3, 2 Mountainbike → S6, 3 E-Bike → S9 (R5).

## Citybike nach der Lackiererei

### warteS3

```
Warteschlange vor S3 (Bremsen & Schaltung)
- Hier stehen die Räder, bis die Station frei ist. Wer zuerst kommt, ist zuerst dran.
- Material pro Rad: 1 Stück M3.
- Die Freigabe steuern anfordern(2) und beginnen(2).
- R7: Die Arbeit startet erst, wenn Platz frei ist, das Material da ist und eine Person frei ist.
- R8: Vor jeder Station gibt es eine unbegrenzte Schlange, abgearbeitet wird nach FIFO.
- A10: Eine Person wird erst angefordert, wenn das Material da ist, sonst stünde sie ohne Material herum.
Danach: belegePersonS3 holt die Person aus dem Pool.
```

Bisher (226 Zeichen): Modul 1–3: Warteschlange vor S3 Bremsen & Schaltung, unbegrenzt (R8). FIFO (R8). Ein Fahrrad wird erst freigegeben, wenn Platz, Material (1 × M3) und Personal da sind (R7, A10, A11). Gesteuert von anfordern(2) und beginnen(2).

### belegePersonS3

```
S3: Person aus dem Pool holen
- Im Ist eine Person, mit Zusatzperson zwei.
- Wer die nächste freie Person kriegt, rechnet personalVerteilen() vorher aus.
- R13: Alle Leute kommen aus einem gemeinsamen Pool und können an jeder Station arbeiten.
- A11: Freie Personen gehen an die Station, die zuerst angefragt hat.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
Danach: bearbeitungS3, die eigentliche Arbeit.
```

Bisher (186 Zeichen): Modul 3: S3 bindet Personen aus dem gemeinsamen Pool, eine im Ist, zwei mit Zusatzperson (R13, M1). Die Zuteilung in Anforderungsreihenfolge rechnet personalVerteilen() vorher aus (A11).

### bearbeitungS3

```
S3 Bremsen & Schaltung: hier wird gearbeitet
- Dauer: Dreieck Min 4,8 / Modus 5,7 / Max 7,5 Minuten (Mittel 6,0).
- Die Zeit zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet sie nur ab. So zählen Auslastung und Personal ab dem Start der Arbeit.
- Beim Start nimmt die Station 1 Stück M3 aus dem Puffer und prüft gleich danach, ob sie nachbestellen muss.
- Für die Sensitivitätsanalyse kann man hier auf konstant oder gleichverteilt umschalten (Parameter s3s6).
- R9: Die Bearbeitungszeiten sind Dreiecksverteilungen, Min, Modus und Max stehen im Datenblatt.
- R11: Für S3 und S6 kennen wir nur den Mittelwert, die Verteilung mussten wir selbst wählen.
- A1: Für S3 und S6 nehmen wir eine Dreiecksverteilung nach dem Muster der anderen Stationen.
- R6: Eine Station bearbeitet normalerweise nur ein Rad gleichzeitig.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
- M2: Ein zweiter Arbeitsplatz erlaubt zwei Räder gleichzeitig mit voller Zeit, nur an einer Station und nicht in S11 (4.500 €).
Danach: gibPersonFreiS3.
```

Bisher (563 Zeichen): Modul 1: Bearbeitung an S3 Bremsen & Schaltung. Dauer triangular(4.8, 7.5, 5.7) Minuten (Minimum/Modus/Maximum, R9–R12), mit Zusatzperson × 0,7 (M1). Ein Fahrrad zur Zeit (R6), mit zweitem Arbeitsplatz oder zweiter Kabine zwei (M2, M3). Die Zeit aus dem Datenblatt zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet agent.dauer ab. Grund: Auslastung und Personalbindung werden ab Arbeitsbeginn gebucht, und die Sensitivitätsanalyse schaltet an S3, S6 und S10 zwischen Verteilungen um (A1, A2) und skaliert an S11 mit lackfaktor.

### gibPersonFreiS3

```
S3: Person wieder freigeben
- Die Person geht sofort zurück in den Pool, das Rad fährt ohne sie weiter.
- Direkt danach bekommt die nächste wartende Station ihre Person.
- R14: Eine Person ist nur während der Bearbeitung an eine Station gebunden.
- A6: Personal wechselt ohne Zeitverlust zwischen den Stationen.
Danach: fahrtNachS3, das Rad fährt weiter.
```

Bisher (118 Zeichen): Modul 3: Die Person wird nach der Bearbeitung an S3 sofort wieder frei (R14). Danach werden wartende Anfragen bedient.

### fahrtNachS3

```
Schiene von S3 zu dem Fertigwarenlager Citybike
- Fahrzeit 1 Minute.
- S3 ist wieder frei, sobald das Rad losfährt.
- R15: Die Räder fahren auf Schienen ohne Personal, mit festen Wegezeiten aus dem Datenblatt.
- A12: Auf den Schienen ist unbegrenzt Platz, die Räder behindern sich nicht.
Danach: wipEndeCity.
```

Bisher (133 Zeichen): Modul 1: Schienentransport von S3 zur Fertigwarenlager, feste Wegezeit 1 Minuten, ohne Personal und ohne Kapazitätsgrenze (R15, A12).

### wipEndeCity

```
WIP-Bereich Citybike endet
- Das Rad ist nach der letzten Fahrt angekommen und gibt seinen WIP-Platz frei.
- A8: Ein Rad zählt als unfertig, bis es im Fertigwarenlager ankommt, also inklusive der letzten Fahrt.
Danach: lagerCity.
```

Bisher (116 Zeichen): Modul 1: Ende des WIP-Bereichs Citybike. Nach der letzten Wegezeit gibt das Fahrrad hier seinen WIP-Platz frei (A8).

### lagerCity

```
Fertigwarenlager Citybike
- Räder, die bei Schichtende noch auf der Schiene sind, zählen nicht.
- imLager() startet sofort das nächste Citybike.
- R3: Gezählt wird nur, was bis Schichtende im Fertigwarenlager ankommt.
- R22: Der Markt nimmt je Typ höchstens 30 Räder pro Schicht ab.
- A7: Sobald ein WIP-Platz frei wird, startet sofort das nächste Rad.
Danach: Für dieses Rad ist hier Schluss.
```

Bisher (153 Zeichen): Modul 1/4: Fertigwarenlager Citybike. Ein Fahrrad zählt erst hier, nach der letzten Wegezeit (R3). imLager() steuert sofort das nächste Fahrrad ein (A7).

## Mountainbike nach der Lackiererei

### warteS6

```
Warteschlange vor S6 (Federung & Bremsen)
- Hier stehen die Räder, bis die Station frei ist. Wer zuerst kommt, ist zuerst dran.
- Material pro Rad: 1 Stück M6.
- Die Freigabe steuern anfordern(5) und beginnen(5).
- R7: Die Arbeit startet erst, wenn Platz frei ist, das Material da ist und eine Person frei ist.
- R8: Vor jeder Station gibt es eine unbegrenzte Schlange, abgearbeitet wird nach FIFO.
- A10: Eine Person wird erst angefordert, wenn das Material da ist, sonst stünde sie ohne Material herum.
Danach: belegePersonS6 holt die Person aus dem Pool.
```

Bisher (225 Zeichen): Modul 1–3: Warteschlange vor S6 Federung & Bremsen, unbegrenzt (R8). FIFO (R8). Ein Fahrrad wird erst freigegeben, wenn Platz, Material (1 × M6) und Personal da sind (R7, A10, A11). Gesteuert von anfordern(5) und beginnen(5).

### belegePersonS6

```
S6: Person aus dem Pool holen
- Im Ist eine Person, mit Zusatzperson zwei.
- Wer die nächste freie Person kriegt, rechnet personalVerteilen() vorher aus.
- R13: Alle Leute kommen aus einem gemeinsamen Pool und können an jeder Station arbeiten.
- A11: Freie Personen gehen an die Station, die zuerst angefragt hat.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
Danach: bearbeitungS6, die eigentliche Arbeit.
```

Bisher (186 Zeichen): Modul 3: S6 bindet Personen aus dem gemeinsamen Pool, eine im Ist, zwei mit Zusatzperson (R13, M1). Die Zuteilung in Anforderungsreihenfolge rechnet personalVerteilen() vorher aus (A11).

### bearbeitungS6

```
S6 Federung & Bremsen: hier wird gearbeitet
- Dauer: Dreieck Min 6,4 / Modus 7,6 / Max 10,0 Minuten (Mittel 8,0).
- Die Zeit zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet sie nur ab. So zählen Auslastung und Personal ab dem Start der Arbeit.
- Beim Start nimmt die Station 1 Stück M6 aus dem Puffer und prüft gleich danach, ob sie nachbestellen muss.
- Für die Sensitivitätsanalyse kann man hier auf konstant oder gleichverteilt umschalten (Parameter s3s6).
- R9: Die Bearbeitungszeiten sind Dreiecksverteilungen, Min, Modus und Max stehen im Datenblatt.
- R11: Für S3 und S6 kennen wir nur den Mittelwert, die Verteilung mussten wir selbst wählen.
- A1: Für S3 und S6 nehmen wir eine Dreiecksverteilung nach dem Muster der anderen Stationen.
- R6: Eine Station bearbeitet normalerweise nur ein Rad gleichzeitig.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
- M2: Ein zweiter Arbeitsplatz erlaubt zwei Räder gleichzeitig mit voller Zeit, nur an einer Station und nicht in S11 (4.500 €).
Danach: gibPersonFreiS6.
```

Bisher (563 Zeichen): Modul 1: Bearbeitung an S6 Federung & Bremsen. Dauer triangular(6.4, 10.0, 7.6) Minuten (Minimum/Modus/Maximum, R9–R12), mit Zusatzperson × 0,7 (M1). Ein Fahrrad zur Zeit (R6), mit zweitem Arbeitsplatz oder zweiter Kabine zwei (M2, M3). Die Zeit aus dem Datenblatt zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet agent.dauer ab. Grund: Auslastung und Personalbindung werden ab Arbeitsbeginn gebucht, und die Sensitivitätsanalyse schaltet an S3, S6 und S10 zwischen Verteilungen um (A1, A2) und skaliert an S11 mit lackfaktor.

### gibPersonFreiS6

```
S6: Person wieder freigeben
- Die Person geht sofort zurück in den Pool, das Rad fährt ohne sie weiter.
- Direkt danach bekommt die nächste wartende Station ihre Person.
- R14: Eine Person ist nur während der Bearbeitung an eine Station gebunden.
- A6: Personal wechselt ohne Zeitverlust zwischen den Stationen.
Danach: fahrtNachS6, das Rad fährt weiter.
```

Bisher (118 Zeichen): Modul 3: Die Person wird nach der Bearbeitung an S6 sofort wieder frei (R14). Danach werden wartende Anfragen bedient.

### fahrtNachS6

```
Schiene von S6 zu dem Fertigwarenlager Mountainbike
- Fahrzeit 1 Minute.
- S6 ist wieder frei, sobald das Rad losfährt.
- R15: Die Räder fahren auf Schienen ohne Personal, mit festen Wegezeiten aus dem Datenblatt.
- A12: Auf den Schienen ist unbegrenzt Platz, die Räder behindern sich nicht.
Danach: wipEndeMtb.
```

Bisher (133 Zeichen): Modul 1: Schienentransport von S6 zur Fertigwarenlager, feste Wegezeit 1 Minuten, ohne Personal und ohne Kapazitätsgrenze (R15, A12).

### wipEndeMtb

```
WIP-Bereich Mountainbike endet
- Das Rad ist nach der letzten Fahrt angekommen und gibt seinen WIP-Platz frei.
- A8: Ein Rad zählt als unfertig, bis es im Fertigwarenlager ankommt, also inklusive der letzten Fahrt.
Danach: lagerMtb.
```

Bisher (120 Zeichen): Modul 1: Ende des WIP-Bereichs Mountainbike. Nach der letzten Wegezeit gibt das Fahrrad hier seinen WIP-Platz frei (A8).

### lagerMtb

```
Fertigwarenlager Mountainbike
- Räder, die bei Schichtende noch auf der Schiene sind, zählen nicht.
- imLager() startet sofort das nächste Mountainbike.
- R3: Gezählt wird nur, was bis Schichtende im Fertigwarenlager ankommt.
- R22: Der Markt nimmt je Typ höchstens 30 Räder pro Schicht ab.
- A7: Sobald ein WIP-Platz frei wird, startet sofort das nächste Rad.
Danach: Für dieses Rad ist hier Schluss.
```

Bisher (157 Zeichen): Modul 1/4: Fertigwarenlager Mountainbike. Ein Fahrrad zählt erst hier, nach der letzten Wegezeit (R3). imLager() steuert sofort das nächste Fahrrad ein (A7).

## E-Bike nach der Lackiererei

### warteS9

```
Warteschlange vor S9 (Batterie)
- Hier stehen die Räder, bis die Station frei ist. Wer zuerst kommt, ist zuerst dran.
- Material pro Rad: 1 Stück M9.
- Die Freigabe steuern anfordern(8) und beginnen(8).
- R7: Die Arbeit startet erst, wenn Platz frei ist, das Material da ist und eine Person frei ist.
- R8: Vor jeder Station gibt es eine unbegrenzte Schlange, abgearbeitet wird nach FIFO.
- A10: Eine Person wird erst angefordert, wenn das Material da ist, sonst stünde sie ohne Material herum.
Danach: belegePersonS9 holt die Person aus dem Pool.
```

Bisher (215 Zeichen): Modul 1–3: Warteschlange vor S9 Batterie, unbegrenzt (R8). FIFO (R8). Ein Fahrrad wird erst freigegeben, wenn Platz, Material (1 × M9) und Personal da sind (R7, A10, A11). Gesteuert von anfordern(8) und beginnen(8).

### belegePersonS9

```
S9: Person aus dem Pool holen
- Im Ist eine Person, mit Zusatzperson zwei.
- Wer die nächste freie Person kriegt, rechnet personalVerteilen() vorher aus.
- R13: Alle Leute kommen aus einem gemeinsamen Pool und können an jeder Station arbeiten.
- A11: Freie Personen gehen an die Station, die zuerst angefragt hat.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
Danach: bearbeitungS9, die eigentliche Arbeit.
```

Bisher (186 Zeichen): Modul 3: S9 bindet Personen aus dem gemeinsamen Pool, eine im Ist, zwei mit Zusatzperson (R13, M1). Die Zuteilung in Anforderungsreihenfolge rechnet personalVerteilen() vorher aus (A11).

### bearbeitungS9

```
S9 Batterie: hier wird gearbeitet
- Dauer: Dreieck Min 7,2 / Modus 8,6 / Max 11,2 Minuten.
- Die Zeit zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet sie nur ab. So zählen Auslastung und Personal ab dem Start der Arbeit.
- Beim Start nimmt die Station 1 Stück M9 aus dem Puffer und prüft gleich danach, ob sie nachbestellen muss.
- R9: Die Bearbeitungszeiten sind Dreiecksverteilungen, Min, Modus und Max stehen im Datenblatt.
- R6: Eine Station bearbeitet normalerweise nur ein Rad gleichzeitig.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
- M2: Ein zweiter Arbeitsplatz erlaubt zwei Räder gleichzeitig mit voller Zeit, nur an einer Station und nicht in S11 (4.500 €).
Danach: gibPersonFreiS9.
```

Bisher (553 Zeichen): Modul 1: Bearbeitung an S9 Batterie. Dauer triangular(7.2, 11.2, 8.6) Minuten (Minimum/Modus/Maximum, R9–R12), mit Zusatzperson × 0,7 (M1). Ein Fahrrad zur Zeit (R6), mit zweitem Arbeitsplatz oder zweiter Kabine zwei (M2, M3). Die Zeit aus dem Datenblatt zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet agent.dauer ab. Grund: Auslastung und Personalbindung werden ab Arbeitsbeginn gebucht, und die Sensitivitätsanalyse schaltet an S3, S6 und S10 zwischen Verteilungen um (A1, A2) und skaliert an S11 mit lackfaktor.

### gibPersonFreiS9

```
S9: Person wieder freigeben
- Die Person geht sofort zurück in den Pool, das Rad fährt ohne sie weiter.
- Direkt danach bekommt die nächste wartende Station ihre Person.
- R14: Eine Person ist nur während der Bearbeitung an eine Station gebunden.
- A6: Personal wechselt ohne Zeitverlust zwischen den Stationen.
Danach: fahrtNachS9, das Rad fährt weiter.
```

Bisher (118 Zeichen): Modul 3: Die Person wird nach der Bearbeitung an S9 sofort wieder frei (R14). Danach werden wartende Anfragen bedient.

### fahrtNachS9

```
Schiene von S9 zu S10 (Verkabelung)
- Fahrzeit 2 Minuten.
- S9 ist wieder frei, sobald das Rad losfährt.
- R15: Die Räder fahren auf Schienen ohne Personal, mit festen Wegezeiten aus dem Datenblatt.
- A12: Auf den Schienen ist unbegrenzt Platz, die Räder behindern sich nicht.
Danach: warteS10.
```

Bisher (132 Zeichen): Modul 1: Schienentransport von S9 zur nächste Station, feste Wegezeit 2 Minuten, ohne Personal und ohne Kapazitätsgrenze (R15, A12).

### warteS10

```
Warteschlange vor S10 (Verkabelung)
- Hier stehen die Räder, bis die Station frei ist. Wer zuerst kommt, ist zuerst dran.
- Material pro Rad: 15 Kabel M10.
- Die Freigabe steuern anfordern(9) und beginnen(9).
- R7: Die Arbeit startet erst, wenn Platz frei ist, das Material da ist und eine Person frei ist.
- R8: Vor jeder Station gibt es eine unbegrenzte Schlange, abgearbeitet wird nach FIFO.
- A10: Eine Person wird erst angefordert, wenn das Material da ist, sonst stünde sie ohne Material herum.
Danach: belegePersonS10 holt die Person aus dem Pool.
```

Bisher (221 Zeichen): Modul 1–3: Warteschlange vor S10 Verkabelung, unbegrenzt (R8). FIFO (R8). Ein Fahrrad wird erst freigegeben, wenn Platz, Material (15 × M10) und Personal da sind (R7, A10, A11). Gesteuert von anfordern(9) und beginnen(9).

### belegePersonS10

```
S10: Person aus dem Pool holen
- Im Ist eine Person, mit Zusatzperson zwei.
- Wer die nächste freie Person kriegt, rechnet personalVerteilen() vorher aus.
- R13: Alle Leute kommen aus einem gemeinsamen Pool und können an jeder Station arbeiten.
- A11: Freie Personen gehen an die Station, die zuerst angefragt hat.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
Danach: bearbeitungS10, die eigentliche Arbeit.
```

Bisher (187 Zeichen): Modul 3: S10 bindet Personen aus dem gemeinsamen Pool, eine im Ist, zwei mit Zusatzperson (R13, M1). Die Zuteilung in Anforderungsreihenfolge rechnet personalVerteilen() vorher aus (A11).

### bearbeitungS10

```
S10 Verkabelung: hier wird gearbeitet
- Dauer: verschobene Gamma-Verteilung, mindestens 13,7 Minuten, im Mittel 19,0 Minuten.
- Die Zeit zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet sie nur ab. So zählen Auslastung und Personal ab dem Start der Arbeit.
- Beim Start nimmt die Station 15 Kabel M10 aus dem Puffer und prüft gleich danach, ob sie nachbestellen muss.
- Für die Sensitivitätsanalyse kann man auf die Messwerte selbst oder konstant umschalten (Parameter s10).
- R12: Für S10 haben wir 50 Messwerte, daraus haben wir die Verteilung angepasst.
- A2: Für S10 passt eine verschobene Gamma-Verteilung am besten zu den 50 Messwerten.
- R6: Eine Station bearbeitet normalerweise nur ein Rad gleichzeitig.
- M1: Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.
- M2: Ein zweiter Arbeitsplatz erlaubt zwei Räder gleichzeitig mit voller Zeit, nur an einer Station und nicht in S11 (4.500 €).
Danach: gibPersonFreiS10.
```

Bisher (561 Zeichen): Modul 1: Bearbeitung an S10 Verkabelung. Dauer gamma(3.5213, 1.5019, 13.7413) Minuten (Minimum/Modus/Maximum, R9–R12), mit Zusatzperson × 0,7 (M1). Ein Fahrrad zur Zeit (R6), mit zweitem Arbeitsplatz oder zweiter Kabine zwei (M2, M3). Die Zeit aus dem Datenblatt zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet agent.dauer ab. Grund: Auslastung und Personalbindung werden ab Arbeitsbeginn gebucht, und die Sensitivitätsanalyse schaltet an S3, S6 und S10 zwischen Verteilungen um (A1, A2) und skaliert an S11 mit lackfaktor.

### gibPersonFreiS10

```
S10: Person wieder freigeben
- Die Person geht sofort zurück in den Pool, das Rad fährt ohne sie weiter.
- Direkt danach bekommt die nächste wartende Station ihre Person.
- R14: Eine Person ist nur während der Bearbeitung an eine Station gebunden.
- A6: Personal wechselt ohne Zeitverlust zwischen den Stationen.
Danach: fahrtNachS10, das Rad fährt weiter.
```

Bisher (119 Zeichen): Modul 3: Die Person wird nach der Bearbeitung an S10 sofort wieder frei (R14). Danach werden wartende Anfragen bedient.

### fahrtNachS10

```
Schiene von S10 zu dem Fertigwarenlager E-Bike
- Fahrzeit 2 Minuten.
- S10 ist wieder frei, sobald das Rad losfährt.
- R15: Die Räder fahren auf Schienen ohne Personal, mit festen Wegezeiten aus dem Datenblatt.
- A12: Auf den Schienen ist unbegrenzt Platz, die Räder behindern sich nicht.
Danach: wipEndeEbike.
```

Bisher (134 Zeichen): Modul 1: Schienentransport von S10 zur Fertigwarenlager, feste Wegezeit 2 Minuten, ohne Personal und ohne Kapazitätsgrenze (R15, A12).

### wipEndeEbike

```
WIP-Bereich E-Bike endet
- Das Rad ist nach der letzten Fahrt angekommen und gibt seinen WIP-Platz frei.
- A8: Ein Rad zählt als unfertig, bis es im Fertigwarenlager ankommt, also inklusive der letzten Fahrt.
Danach: lagerEbike.
```

Bisher (114 Zeichen): Modul 1: Ende des WIP-Bereichs E-Bike. Nach der letzten Wegezeit gibt das Fahrrad hier seinen WIP-Platz frei (A8).

### lagerEbike

```
Fertigwarenlager E-Bike
- Räder, die bei Schichtende noch auf der Schiene sind, zählen nicht.
- imLager() startet sofort das nächste E-Bike.
- R3: Gezählt wird nur, was bis Schichtende im Fertigwarenlager ankommt.
- R22: Der Markt nimmt je Typ höchstens 30 Räder pro Schicht ab.
- A7: Sobald ein WIP-Platz frei wird, startet sofort das nächste Rad.
Danach: Für dieses Rad ist hier Schluss.
```

Bisher (151 Zeichen): Modul 1/4: Fertigwarenlager E-Bike. Ein Fahrrad zählt erst hier, nach der letzten Wegezeit (R3). imLager() steuert sofort das nächste Fahrrad ein (A7).

## Materialnachschub mit dem Gabelstapler

### neuerAuftrag

```
Nachschubauftrag entsteht
- Kommt aus bestellen(), direkt nachdem eine Station Material genommen hat.
- R18: Eine Station bestellt, wenn der Bestand nur noch für 2 Zyklen reicht und noch kein Auftrag offen ist.
- A9: Ob bestellt werden muss, wird direkt nach der Materialentnahme geprüft.
Danach: belegeStapler, der Auftrag wartet auf den Stapler.
```

Bisher (150 Zeichen): Modul 2: Eine Station hat bestellt (Bestand höchstens 2 Zyklen und kein offener Auftrag, R18, A9). Der Auftrag reiht sich in die Auftragsschlange ein.

### belegeStapler

```
Auftrag wartet auf den Gabelstapler
- Ist der Stapler unterwegs, stellen sich die Aufträge hinten an.
- Im Ist gibt es einen Stapler, mit zweitem Stapler zwei.
- R20: Ist der Stapler unterwegs, warten die Aufträge in der Reihenfolge, in der sie reingekommen sind.
- M4: Ein zweiter Gabelstapler fährt parallel zum ersten (2.500 €).
Danach: fahrtZumZentrallager.
```

Bisher (99 Zeichen): Modul 2: Auftrag wartet auf den Gabelstapler. Aufträge werden in Eingangsreihenfolge bedient (R20).

### fahrtZumZentrallager

```
Stapler fährt vom Parkplatz zum Zentrallager
- Fahrzeit 5 Minuten (Datenblatt Folie 3).
- R19: Eine Staplerfahrt Parkplatz, Zentrallager, Station, Parkplatz dauert immer 17 Minuten und füllt den Puffer ganz auf.
- R21: Das Zentrallager hat unbegrenzt Material.
Danach: beladenZentrallager.
```

Bisher (113 Zeichen): Modul 2: Stapler fährt vom Parkplatz zum Zentrallager (5 min, DB Folie 3). Das Zentrallager ist unbegrenzt (R21).

### beladenZentrallager

```
Beladen im Zentrallager
- Dauer 1 Minute (Datenblatt Folie 3).
Danach: fahrtZurStation.
```

Bisher (53 Zeichen): Modul 2: Beladen am Zentrallager (1 min, DB Folie 3).

### fahrtZurStation

```
Stapler fährt mit dem Material zur Station
- Fahrzeit 5 Minuten, egal welche Station (Datenblatt Folie 3).
Danach: entladenStation.
```

Bisher (72 Zeichen): Modul 2: Stapler fährt mit dem Material zur Station (5 min, DB Folie 3).

### entladenStation

```
Entladen an der Station
- Dauer 1 Minute (Datenblatt Folie 3).
- Danach ist der Puffer wieder voll, im Ist 5 Zyklen, mit großem Puffer 10.
- A3: Der Puffer wird am Ende des Entladens aufgefüllt, abgeschlossen ist der Auftrag erst am Parkplatz.
- M5: Das Pufferlager fasst 10 statt 5 Zyklen, bestellt wird weiter bei 2 Zyklen (1.200 €).
Danach: rueckfahrtParkplatz.
```

Bisher (109 Zeichen): Modul 2: Entladen an der Station (1 min, DB Folie 3). Danach ist der Puffer vollständig aufgefüllt (R19, A3).

### rueckfahrtParkplatz

```
Stapler fährt zurück zum Parkplatz
- Fahrzeit 5 Minuten. Mit allen Schritten sind das 17 Minuten pro Auftrag.
- R19: Eine Staplerfahrt Parkplatz, Zentrallager, Station, Parkplatz dauert immer 17 Minuten und füllt den Puffer ganz auf.
Danach: gibStaplerFrei.
```

Bisher (102 Zeichen): Modul 2: Stapler fährt zurück zum Parkplatz (5 min, DB Folie 3). Zusammen 17 Minuten je Auftrag (R19).

### gibStaplerFrei

```
Stapler ist zurück, Auftrag abgeschlossen
- Erst jetzt darf die Station wieder bestellen.
- Ist bei Schichtende ein Auftrag noch unterwegs, kostet er nichts.
- R26: Logistikkosten sind 20 € je abgeschlossenem Nachschubauftrag.
- A3: Der Puffer wird am Ende des Entladens aufgefüllt, abgeschlossen ist der Auftrag erst am Parkplatz.
Danach: auftragErledigt.
```

Bisher (147 Zeichen): Modul 2: Der Auftrag ist abgeschlossen, wenn der Stapler am Parkplatz steht (R26, A3). Erst dann kostet er 20 € und die Station darf neu bestellen.

### auftragErledigt

```
Ende des Nachschubauftrags
- Hier passiert nichts mehr, der Auftrag ist durch.
Danach: Nichts, der Stapler wartet auf den nächsten Auftrag.
```

Bisher (36 Zeichen): Modul 2: Ende des Nachschubauftrags.

## Ressourcen

### personal

```
Unser Personalpool
- Im Ist 6 Leute, einstellbar über den Parameter pool.
- R13: Alle Leute kommen aus einem gemeinsamen Pool und können an jeder Station arbeiten.
- R14: Eine Person ist nur während der Bearbeitung an eine Station gebunden.
- A6: Personal wechselt ohne Zeitverlust zwischen den Stationen.
- A11: Freie Personen gehen an die Station, die zuerst angefragt hat.
- M8: Die Poolgröße ist frei wählbar, jede Person kostet 720 € pro Schicht.
- R25: Personalkosten sind Poolgröße mal 60 €/h mal 12 h, egal wie viel die Leute zu tun haben.
Genutzt von den belegePerson-Bausteinen.
```

Bisher (177 Zeichen): Modul 3: Gemeinsamer Personalpool (R13). Personen sind nur während der Bearbeitung gebunden (R14), Wechsel ohne Zeitverlust (A6), Zuteilung in Reihenfolge der Anforderung (A11).

### stapler

```
Gabelstapler
- Im Ist einer, mit zweitem Stapler zwei (Parameter zweiterStapler).
- R19: Eine Staplerfahrt Parkplatz, Zentrallager, Station, Parkplatz dauert immer 17 Minuten und füllt den Puffer ganz auf.
- M4: Ein zweiter Gabelstapler fährt parallel zum ersten (2.500 €).
Genutzt von belegeStapler.
```

Bisher (110 Zeichen): Modul 2/3: Ein Gabelstapler im Ist-Zustand (R19, R20). Maßnahme M4 (Parameter zweiterStapler) erhöht auf zwei.
