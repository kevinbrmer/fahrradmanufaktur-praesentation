# U03 · Stationssteuerung, Bearbeitungszeiten und Bewertung als Funktionen im Editor

Stand 30.11.2026, Modell-v013 (Build v027). Reiner Umbau, die Ergebnisse sind gleich wie in Modell-v011. Modell-v012 war die verworfene Testfassung aus U02 und ist nicht der Vorgänger.

## Was sich geändert hat

Wie in U01 stehen jetzt auch die übrigen Rechenschritte als eigene Funktionen mit Beschreibung im Editor, links neben dem Flussdiagramm. Jede Spalte hat eine Überschrift.

| Bereich | Funktionen |
|---|---|
| #1 Stationen, Personal, Lackierwahl | `warteschlange`, `ankunft`, `anfordern`, `personalVerteilen`, `waehleLack`, `beginnen`, `arbeitsende`, `personFreigegeben` |
| #3 Bearbeitungszeiten und Zufall | `ziehBearbeitungszeit`, `mischeStartwert` |
| #6 Bewertung am Schichtende | `schichtAbschliessen`, `mittel` |

Der Klassencode von Main schrumpft von 294 auf 146 Zeilen. Dort stehen nur noch drei Abschnitte, die den Ablauf nicht bestimmen: das Kontrollprotokoll (nur bei Parameter `protokoll = 1`), die Ergebniszeile für die Experimente und die Animation der Halle.

## Warum diese Teile Funktionen bleiben und keine Blöcke werden

- Stationen und Lackierwahl: Entscheidung U02. Das Fahrrad wird erst gewählt, wenn die Person da ist, wie in einer echten Lackiererei.
- Bearbeitungszeiten: Eine Funktion für alle Stationen, weil S3, S6 und S10 in der Sensitivitätsanalyse zwischen Verteilungen umschalten. Die Verteilungen aus dem Datenblatt stehen darin je Station mit Herkunft.
- Bewertung: Kostenrechnung ist Rechnen. Auch in AnyLogic macht man das in einer Funktion.
- Startwert: Die Mischung des Startwerts ermöglicht den gepaarten Vergleich mit gleichen Zufallszahlen (E5).

## Prüfung

- Alle Prüfläufe laufen nativ wie in v011 (dieselben Rückgabecodes, die absichtlich kaputte Fassung scheitert wie vorgesehen). Der Startbildschirm ist fehlerfrei.
- Die Ergebnisdateien aller Experimente (Einzelschicht, drei Live-Läufe, Sollkonzept, Sensitivität, Maßnahmenvergleich, Personalvergleich) sind byte-gleich mit v011. Auch die Ereignisprotokolle sind byte-gleich.
- Die laufende Auslastung bleibt in den drei Live-Läufen ≤ 100 %, 0 Fehler.
- Ein neuer Test prüft, dass im Klassencode nur noch die drei genannten Abschnitte stehen. Er schlägt an, wenn #1, #3 und #6 nicht verschoben werden.
- 224 Python-Tests bestanden.

Vergleich: `ergebnisse/funktionen-v027/vergleich-v025.json`.
