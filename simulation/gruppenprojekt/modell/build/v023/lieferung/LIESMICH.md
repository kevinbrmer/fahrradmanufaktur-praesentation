# Fahrradmanufaktur Müller GmbH · Simulationsmodell (Modell-v009)

Stand 23.11.2026. AnyLogic-Modell der Ist-Produktion mit Maßnahmenvergleich und Fabrikhalle in 2D und 3D.

## Inhalt

- `Fahrradmanufaktur.alp`: das Modell.
- `3d/`: 3D-Objekte (Fahrrad, Person, Stapler, Palette, Kiste, Tisch aus der AnyLogic-Bibliothek).
  Der Ordner muss neben `Fahrradmanufaktur.alp` liegen.
- `bilder/`: zwei Ansichten aus einem Lauf mit Startwert 1 (Halle 2D bei Minute 160, Diagramme am Schichtende).

## Öffnen und starten

1. `Fahrradmanufaktur.alp` in AnyLogic öffnen.
2. Experiment `Simulation` starten. Der Startbildschirm prüft alle Eingaben vor dem Lauf.
3. Über das Menü oben rechts zwischen den Ansichten wechseln: Gesamt, M1 Fluss, M2 Logistik,
   M3 Ressourcen, Diagramme, Halle 2D, Halle 3D.

## Ansichten

- Halle 2D (Maßstab 10 px = 1 m) nach dem Beispiellayout der Aufgabenstellung: drei farbige Linien
  (grün City, braun MTB, blau E-Bike), rechtwinklige Schienen zur gemeinsamen Lackiererei S11 und zurück,
  Fertigwarenlager je Typ, Zentrallager mit Regalen, Stapler-Parkplatz, Personalbereich. Pufferlager je
  Station mit Füllstandsbalken, orange ab Bestellpunkt. Zweite Kabine und zweiter Arbeitsplatz erscheinen,
  wenn die Maßnahme aktiv ist.
- Bewegung: Fahrräder fahren auf den Schienen, Personen stehen an der Station, solange sie bearbeiten,
  sonst im Personalbereich. Der Gabelstapler fährt auf gelb markierten Fahrgassen vom Parkplatz zum
  Zentrallager (1 min beladen), weiter zum Puffer der Station (1 min entladen) und zurück. Die Zeiten folgen dem Datenblatt
  (5 + 1 + 5 + 1 + 5 = 17 Minuten, Folie 3), die gezeichnete Weglänge hat keinen Einfluss auf die Rechnung.
- Halle 3D: dieselbe Halle mit 3D-Objekten, fünf Kameras per Knopf (Übersicht, Linien, Lackiererei,
  Logistik, Fertigwarenlager). Mit der Maus frei drehbar.
- Diagramme (K4): Ausbringung je Typ, mittlere Durchlaufzeit je Typ, Auslastung je Station, Personal,
  Gabelstapler, Kostenarten, Schicht-DB, dazu ein Abgleich mit den Kontrollzahlen des Datenblatts.
  Am Schichtende ist die Summe der Kostenarten gleich der Schicht-DB.

## Experimente

- `Simulation`: eine Schicht (720 Minuten) mit Animation.
- `Massnahmenvergleich`, `Personalvergleich`, `Sollkonzept`, `Sensitivitaet`: je Variante 30 Schichten
  mit denselben Startwerten 1–30. Die Tabelle zeigt die Schicht-DB mit 95-%-Konfidenzintervall und den
  gepaarten Unterschied zur Bezugszeile. Ein Intervall ohne 0 bedeutet eine gesicherte Änderung.

Kontrollwert: `Sollkonzept` ergibt 32.567 ± 99 € Schicht-DB.
