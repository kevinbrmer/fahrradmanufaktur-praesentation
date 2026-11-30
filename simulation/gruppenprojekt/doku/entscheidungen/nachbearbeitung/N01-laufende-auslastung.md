# N01 · Laufende Auslastung der Stationen

**Ursprüngliche Entscheidung (bis Modell-v009):** Beim Start einer Bearbeitung wurde die gesamte Bearbeitungszeit sofort als belegte Zeit der Station gebucht. Die laufende Anzeige teilte diese Zeit durch die bisher vergangene Schichtzeit. Am Schichtende ergibt das die richtige Kennzahl, weil dann jede Bearbeitung abgeschlossen oder bei Minute 720 abgeschnitten ist.

**Fehler:** Während der Schicht lagen die Werte zu hoch, im Rahmenbau zeitweise bei 170 % bis 400 %. Ein Beispiel: Eine Bearbeitung von 20 Minuten beginnt in Minute 0. In Minute 5 zeigte die Anzeige 20 / 5 = 400 %. Tatsächlich hatte die Station erst 5 Minuten gearbeitet, das sind 100 %.

**Korrektur (Modell-v010):** Die Anzeige zählt nur die Minuten, die bis zum aktuellen Zeitpunkt wirklich gearbeitet wurden:

> Auslastung bisher = (abgeschlossene Bearbeitungsminuten + laufende Bearbeitungen seit ihrem Start) / (Plätze × vergangene Minuten)

Ein Abschneiden bei 100 % haben wir verworfen, weil es den Fehler nur verdeckt und die Werte unter 100 % trotzdem zu hoch geblieben wären. Halle, Diagramm und die Anzeige der Lackiererei nutzen dieselbe Funktion `auslastungBisher` in `Main`.

**Auswirkung:** Ablauf und Ergebnisse ändern sich nicht. Die Anzeige liest nur Werte und löst kein Ereignis aus. Mit gleichen Startwerten liefern alle Experimente exakt dieselben Ergebnisse wie v009, die Werte am Schichtende sind unverändert. Eine Nachrechnung aus dem Ereignisprotokoll bestätigt, dass kein laufender Wert mehr über 100 % liegt, auch mit zweitem Arbeitsplatz und zweiter Lackierkabine.
