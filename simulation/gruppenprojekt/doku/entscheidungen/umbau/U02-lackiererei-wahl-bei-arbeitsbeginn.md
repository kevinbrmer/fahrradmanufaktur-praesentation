# U02 · Lackiererei und Personal: Wann wird das nächste Fahrrad gewählt?

Stand 30.11.2026. Entscheidung: Wahl beim Arbeitsbeginn wie in Modell-v011. Die Testfassung Modell-v012 wird nicht übernommen. Aktueller Stand ist Modell-v013 (U03), mit derselben Logik.

## Vorgabe und Annahmen

- M7: Die Lackiererei S11 darf statt FIFO nach einer Regel priorisieren (kürzeste Lackierzeit, Deckungsbeitrag je Lackierminute, Absatzgrenze).
- R14: Eine Person ist nur während der Bearbeitung gebunden.
- A10: Eine Station fordert erst dann eine Person an, wenn Platz und Material da sind.
- A11: Freie Personen werden in der Reihenfolge der Anforderung vergeben.
- Zu welchem Zeitpunkt das nächste Fahrrad gewählt wird, legt die Aufgabe nicht fest. Das ist unsere Entscheidung.

## Erwogene Alternativen

1. **Wahl beim Arbeitsbeginn (Modell-v011).** Die Station meldet einen freien Platz mit Material an. Sobald eine Person zugeteilt ist, wird aus allen wartenden Fahrrädern das nach der Regel wichtigste genommen.
2. **Wahl beim Freiwerden der Kabine (Testfassung v012).** Gebaut nur mit Standardblöcken: Queue mit Priorität → Hold (Material) → Arbeitsplatz → Seize (Personal) → Delay → Release. Die Queue gibt das wichtigste Fahrrad frei, sobald die Kabine leer ist. Danach wartet es in der Kabine auf die Person und ist fest eingeplant.

## Entscheidung und Begründung

Wir bleiben bei Alternative 1, weil sie dem Ablauf in einer echten Lackiererei entspricht. Der Lackierer wird frei, sieht die wartenden Fahrräder und nimmt das wichtigste. Erst dann wird das Fahrrad in die Kabine gebracht und vorbereitet. Ein Fahrrad, das in einer leeren Kabine auf jemanden wartet, gibt es praktisch nicht. Wäre es so, würde man es gegen ein dringenderes tauschen, solange noch nichts daran gemacht ist.

Alternative 2 ist keine bewusste Betriebsregel. Sie entsteht nur durch die Reihenfolge der Blöcke. Sie hätte das Ergebnis verschlechtert, obwohl sich an den Regeln nichts ändert.

## Wie wir das geprüft haben

Alternative 2 wurde vollständig gebaut und mit denselben 30 Startwerten je Variante gerechnet wie v011. Sie war regelkonform: 0 Regelverstöße, Personal streng in Anforderungsfolge, Auslastung nie über 100 %. Der einzige Unterschied war der Zeitpunkt der Wahl.

Beispiel (knappes Personal, Regel „kürzeste Lackierzeit zuerst“): Ein Mountainbike kommt um 212,3 min in die freie Kabine und wartet auf eine Person. Um 213,5 min trifft ein Citybike mit kürzerer Lackierzeit ein. Um 218,1 min ist eine Person frei. Alternative 1 lackiert das Citybike, Alternative 2 das Mountainbike.

Deckungsbeitrag je Schicht, Alternative 2 minus Alternative 1, mit 95-%-Intervall:

| Variante | Differenz |
|---|---|
| Ist (FIFO) und alle FIFO-Varianten | 0 € |
| Empfehlung (7 Personen, Absatzregel) | −79 € ± 78 € |
| Empfehlung mit 4 Personen | −464 € ± 206 € |
| Empfehlung mit zweiter Kabine | −858 € ± 239 € |

Je knapper das Personal, desto öfter wartet ein Fahrrad in der Kabine, und desto größer ist der Verlust. An der Rangfolge der Varianten und damit an der Empfehlung hätte sich nichts geändert.

Zahlen je Variante: `modell/ergebnisse/stationen-v026/db-differenzen.json`.

## Umsetzung im Modell (v011)

In Main, Klassencode, Abschnitt „Modul 1 und 3: Stationssteuerung“:

- `anfordern(s)`: Die Station meldet Bedarf an, wenn Platz und Material da sind (A10).
- `personalVerteilen()`: Freie Personen werden in Anforderungsfolge vergeben (A11), mit Zusatzperson zwei auf einmal (M1).
- `beginnen(s)`: Erst hier wird das Fahrrad gewählt, an S11 mit `waehleLack()` nach dem Parameter `regel`. Dann werden Material entnommen und die Bearbeitung gestartet.

Die Blöcke `warte…`, `belegePerson…`, `bearbeitung…` und `gibPersonFrei…` zeigen diesen Ablauf im Flussdiagramm und liefern Animation und Auslastung. Die Auswahl selbst trifft der Code, weil ein Standardblock die Auswahl beim Arbeitsbeginn nicht abbilden kann.
