#!/usr/bin/env bash
# Modell-v010 (Build v024): N01 laufende Auslastung. Prüffassung nativ rechnen, Ergebnisse gegen v023 vergleichen.
set -u
cd /home/kb/projects/simulation-oekonomischer-systeme
B=gruppenprojekt/modell/build/v024; L=gruppenprojekt/modell/laeufe24; mkdir -p $L
timeout 600 python3 -m gruppenprojekt.modell.build_modell $B einzel:1 kaputt ansicht:ansichtHalle live:1 live:1:kombi live:1:engpass > $L/build.log 2>&1; echo "build rc=$?"
lauf() { python3 gruppenprojekt/proben/lauf.py "$@" > /dev/null 2>&1; echo "$3 rc=$?"; }
lauf $B/audit/einzel-1/Fahrradmanufaktur.alp Simulation einzel1 $L
lauf $B/audit/kaputt/Fahrradmanufaktur.alp Simulation kaputt $L
lauf $B/audit/ansicht-ansichtHalle/Fahrradmanufaktur.alp Simulation ansichtHalle $L
lauf $B/audit/live-1/Fahrradmanufaktur.alp Simulation live-1 $L
lauf $B/audit/live-1-kombi/Fahrradmanufaktur.alp Simulation live-1-kombi $L
lauf $B/audit/live-1-engpass/Fahrradmanufaktur.alp Simulation live-1-engpass $L
lauf $B/audit/pruef/Fahrradmanufaktur.alp Sollkonzept sollkonzept $L
lauf $B/audit/pruef/Fahrradmanufaktur.alp Sensitivitaet sensitivitaet $L
lauf $B/audit/pruef/Fahrradmanufaktur.alp Massnahmenvergleich vergleich $L
lauf $B/audit/pruef/Fahrradmanufaktur.alp Personalvergleich personal $L
lauf $B/lieferung/Fahrradmanufaktur.alp Simulation lieferung-start $L --timeout 75
echo FERTIG
