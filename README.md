# Fahrradmanufaktur Müller GmbH

Interaktive HTML-Präsentation zum Gruppenprojekt „Simulation ökonomischer Systeme“, Stand v144. Gezeigt werden der Ablauf einer Fertigungsschicht, die gemeinsame Lackiererei und die Berechnung des Deckungsbeitrags.

## Präsentation öffnen

Das Repository über **Code → Download ZIP** herunterladen, entpacken und `index.html` in einem aktuellen Browser öffnen. Die Datei funktioniert auch einzeln offline. Bilder, Schriften und Simulationsausschnitte sind eingebettet.

Mit **↑** vorwärts und **↓** rückwärts blättern. Auf geführten Folien wechseln diese Tasten zunächst den Erklärungsschritt. Die Seitenleiste springt direkt zu einer Folie.

## Bearbeiten und bauen

Python 3.10 oder neuer genügt. Es sind keine Pakete zu installieren. Im Repository-Verzeichnis:

```sh
python3 scripts/build.py
python3 scripts/build.py --check
```

`src/slides/` enthält die einzelnen Folien, `src/css/` das Layout und `src/js/` die Navigation und Animationen. `src/deck.html` legt die Reihenfolge fest. Das Build-Skript setzt die Teile zusammen und bettet die Medien aus `src/assets/` ein. `--check` prüft, ob das Ergebnis bytegenau der mitgelieferten `index.html` entspricht. Die Schriftlizenzen stehen unter `licenses/`.

Die öffentliche Fassung enthält weder persönliche Profildaten noch das AnyLogic-Modell oder Rohaufnahmen.
