# Paket 5 · Szenarien, Sensitivität, Empfehlung · Stand

Stand 2026-11-17. Technisch abgeschlossen (Meilenstein M2). Offen: Lieferung `Modell-v003` auf den
PC (Brücke war beim Abschluss zu), K2 unter Windows.

## Ergebnis

Einzige Zahlenquelle für Doku und Folien: `ergebnisse/paket5-v014/ergebnisse.json`
(AnyLogic-Zahlen unter `experimente`, jede mit Lauf-IDs `<lauf_id>#<lauf_index>`; Referenzzahlen
getrennt unter `referenz`). Modell `build/v014/lieferung` (SHA-256 244e9eed…).

Empfehlung: Pool 7, Zusatzperson S11, Puffer 10, WIP 6/3/5, Regel „absatz“.
Schicht-DB 32.567 ± 99 € gegen Ist 22.623 ± 102 €, gepaart +9.944 ± 157 €. Jede Komponente
gesichert nützlich, keine Zusatzinvestition sinnvoll. Unter allen zehn Sensitivitätsbedingungen
gesichert besser als das Ist (kleinster Abstand Materialpreise +20 %: +2.858 ± 117 €).

## Vorgehen

1. Referenz um `materialfaktor`, `lackfaktor` erweitert (wirkt auch auf die DB-Regel). Alle 13
   Paket-2-Szenarien bitgleich (20 Startwerte).
2. Vorauswahl `referenz/szenariosuche.py`: 28.672 Rasterpunkte × 30 Läufe, Top 25 auf Startwerten
   1001–1100 neu bewertet (Auswahl und Bewertung getrennt), dann 33 Einzeländerungen auf
   2001–2100. Kein Nachbar gesichert besser. Ist auf Rang 5.508.
3. Kippscan `referenz/kippscan.py`: Material- und Lackfaktor 0,5–1,5 in 0,05-Schritten, 100 Läufe.
4. AnyLogic v012 → v014: Sensitivitätsparameter als Main-Parameter (Standard Ist), neue
   Experimente `Sollkonzept` (15 Zeilen) und `Sensitivitaet` (20 Zeilen), allgemeines
   Tabellenexperiment mit Bezugszeile je Zeile.
5. Auswertung `modell/ergebnisse_paket5.py`: KI, gepaarte Differenzen, Kippbedingungen
   (Kostenschwellen), K6-Abdeckung (bricht ab, wenn eine Pflichtposition fehlt).

## Prüfung

| Prüfung | Ergebnis |
|---|---|
| 19 Szenarien mit Protokoll (v012, Main = v014), davon 6 Sensitivität | 0 Regelverstöße, Zwilling identisch |
| Vier Tabellenexperimente, 66 Zeilen gegen je 100 Python-Läufe | max \|t\| = 2,32 |
| Alte Spalten Maßnahmen-/Personalvergleich v012 gegen v011 | identisch |
| v014 gegen v013b (nur Beschriftung geändert) | Ergebnisse identisch |
| Kaputte Fassung | kein Erfolg |
| Tests `eingangsdaten`, `referenz`, `modell` | 195 grün |

## Befunde unterwegs

- systemd-Units finden `numpy` nicht: `python3` ist dort ein anderer Interpreter. Für
  `systemd-run` `/home/kb/.local/venv-werkzeuge/bin/python` angeben.
- `%%` in Werten, die per `%`-Formatierung in Java-Code eingesetzt werden, bleibt doppelt stehen
  (Kopfzeile „95 %% KI“, auch Paket-4-Tabellen in v012/v013b). Test ergänzt, in v014 behoben.
- Fehlender Import `pruefszenarien` in `build_modell.main` (nur CLI-Weg, Tests bauen über
  `build()`). Bau v013 brach ab, v013b korrigiert.
- Referenz-Kippscan: Bei Materialpreisen über +18 % wäre Pool 6 statt 7 besser, über +19 % WIP
  3/3/3, unter 61 % der Lackierzeit lohnt die Zusatzperson S11 nicht. Das sind Referenzzahlen.

## Ordner

`build/v012`–`v014`, `laeufe10` (v012), `laeufe11` (v013b), `laeufe12` (v014). Alle `home/`-Ordner
gelöscht, Belege bleiben. `referenz/ergebnisse/paket5-v001/` (Vorauswahl, Kippscan).
