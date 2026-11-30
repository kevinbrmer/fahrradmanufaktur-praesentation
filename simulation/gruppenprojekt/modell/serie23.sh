#!/usr/bin/env bash
# Modell-v007 (Build v023): Prüffassung nativ rechnen, Lieferfassung nativ starten.
cd /home/kb/projects/simulation-oekonomischer-systeme
B=gruppenprojekt/modell/build/v023; L=gruppenprojekt/modell/laeufe23; mkdir -p $L
lauf() { python3 gruppenprojekt/proben/lauf.py "$@" > /dev/null 2>&1; echo "$3 rc=$?"; }
lauf $B/audit/einzel-1/Fahrradmanufaktur.alp Simulation einzel1 $L
lauf $B/audit/kaputt/Fahrradmanufaktur.alp Simulation kaputt $L
lauf $B/audit/ansicht-ansichtHalle/Fahrradmanufaktur.alp Simulation ansichtHalle $L
lauf $B/audit/pruef/Fahrradmanufaktur.alp Sollkonzept sollkonzept $L
lauf $B/audit/pruef/Fahrradmanufaktur.alp Sensitivitaet sensitivitaet $L
lauf $B/audit/pruef/Fahrradmanufaktur.alp Massnahmenvergleich vergleich $L
lauf $B/audit/pruef/Fahrradmanufaktur.alp Personalvergleich personal $L
# Lieferfassung ohne Prüfcode: nur Start, Ergebnis = Bildschirmfoto und Protokoll (rc 2 erwartet, kein Marker)
lauf $B/lieferung/Fahrradmanufaktur.alp Simulation lieferung-start $L --timeout 75
lauf $B/lieferung/Fahrradmanufaktur.alp Massnahmenvergleich lieferung-vergleich $L --timeout 75
echo FERTIG
