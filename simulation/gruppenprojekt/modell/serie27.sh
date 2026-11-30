#!/usr/bin/env bash
# Modell-v013 (Build v027): Bereiche #1 #3 #6 als Funktionen im Editor (Stufe A). Reiner Umbau,
# Ergebnisse müssen mit v011 (laeufe25) übereinstimmen.
set -u
cd "$(dirname "$0")/../.."
B=gruppenprojekt/modell/build/v027; L=gruppenprojekt/modell/laeufe27; mkdir -p $L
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
