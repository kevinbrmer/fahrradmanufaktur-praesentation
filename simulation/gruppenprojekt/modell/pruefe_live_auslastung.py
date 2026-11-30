"""Prüft die laufende Stationsauslastung der Animation gegen das Ereignisprotokoll.

Die Prüffassung `live:<startwert>[:<szenario>]` schreibt nach jedem Start und Ende einer Bearbeitung
eine Zeile `live` mit dem Wert von `auslastungBisher(station)` ins Protokoll. Die Sollgröße wird hier
unabhängig aus den Start- und Endereignissen rekonstruiert:

    bisher geleistete Bearbeitungsminuten / (Plätze der Station × vergangene Minuten)

Liegt neben dem Protokoll eine `results.csv`, wird zusätzlich die Kennzahl bei Schichtende verglichen.

Aufruf: python3 -m gruppenprojekt.modell.pruefe_live_auslastung <protokoll.csv> [<szenario>]
"""
from __future__ import annotations

import csv
import sys
from dataclasses import dataclass
from pathlib import Path

TOLERANZ: float = 1e-9


@dataclass(frozen=True)
class Befund:
    zeilen: int
    max_wert: float
    max_abweichung: float
    fehler: list[str]


def plaetze(szenario: str | None) -> dict[str, int]:
    """Plätze je Station im geprüften Szenario (R6, M2, M3)."""
    kap = {f"S{i}": 1 for i in range(1, 12)}
    if szenario:
        from gruppenprojekt.modell.build_modell import pruefszenarien
        p = pruefszenarien()[szenario]
        if p.zweiter_arbeitsplatz:
            kap[p.zweiter_arbeitsplatz] = 2
        if p.zweite_kabine:
            kap["S11"] = 2
    return kap


def pruefe(zeilen: list[dict[str, str]], kap: dict[str, int]) -> Befund:
    laufend: dict[tuple[str, str], float] = {}     # (rad, station) -> Startzeit
    fertig: dict[str, float] = {s: 0.0 for s in kap}
    fehler: list[str] = []
    n, max_wert, max_abw = 0, 0.0, 0.0
    for z in zeilen:
        t, art, s = float(z["zeit"]), z["art"], z["station"]
        if art == "start":
            laufend[(z["rad"], s)] = t
        elif art == "ende":
            fertig[s] += t - laufend.pop((z["rad"], s))
        elif art == "live":
            n += 1
            wert = float(z["dauer"])
            if t <= 0:
                soll = 0.0
            else:
                belegt = fertig[s] + sum(t - t0 for (_, st), t0 in laufend.items() if st == s)
                soll = belegt / (kap[s] * t)
            abw = abs(wert - soll)
            max_wert, max_abw = max(max_wert, wert), max(max_abw, abw)
            if wert > 1 + TOLERANZ:
                fehler.append(f"{s} bei Minute {t:.3f}: Auslastung {wert:.4f} über 100 %")
            if abw > TOLERANZ:
                fehler.append(f"{s} bei Minute {t:.3f}: Modell {wert:.6f}, Protokoll {soll:.6f}")
    if n == 0:
        fehler.append("keine live-Zeilen im Protokoll")
    return Befund(n, max_wert, max_abw, fehler)


def schichtwerte(zeilen: list[dict[str, str]], kap: dict[str, int], ende: float = 720.0) -> dict[str, float]:
    """Auslastung je Station bei Schichtende, aus dem Protokoll rekonstruiert (laufende bis `ende` gekappt)."""
    laufend: dict[tuple[str, str], float] = {}
    belegt: dict[str, float] = {s: 0.0 for s in kap}
    for z in zeilen:
        t, art, s = float(z["zeit"]), z["art"], z["station"]
        if art == "start":
            laufend[(z["rad"], s)] = t
        elif art == "ende":
            belegt[s] += t - laufend.pop((z["rad"], s))
    for (_, s), t0 in laufend.items():
        belegt[s] += max(0.0, ende - t0)
    return {s: belegt[s] / (kap[s] * ende) for s in kap}


def vergleiche_schichtende(zeilen: list[dict[str, str]], kap: dict[str, int], ergebnis: dict[str, str]) -> list[str]:
    """Kennzahl der Ergebniszeile gegen die Rekonstruktion aus dem Protokoll."""
    soll = schichtwerte(zeilen, kap)
    return [f"{s} Schichtende: Ergebnis {float(ergebnis[f'auslastung_{s}']):.9f}, Protokoll {w:.9f}"
            for s, w in soll.items() if abs(float(ergebnis[f"auslastung_{s}"]) - w) > TOLERANZ]


def main() -> None:
    pfad = Path(sys.argv[1])
    with pfad.open(encoding="utf-8", newline="") as f:
        zeilen = list(csv.DictReader(f))
    kap = plaetze(sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] else None)
    b = pruefe(zeilen, kap)
    ergebnisdatei = pfad.with_name("results.csv")
    if ergebnisdatei.exists():
        with ergebnisdatei.open(encoding="utf-8", newline="") as f:
            b.fehler.extend(vergleiche_schichtende(zeilen, kap, next(csv.DictReader(f))))
        print("Schichtende mit results.csv verglichen")
    print(f"{pfad}: {b.zeilen} Messpunkte, größter Wert {b.max_wert:.4f}, größte Abweichung {b.max_abweichung:.2e}, "
          f"{len(b.fehler)} Fehler")
    for f in b.fehler[:10]:
        print("  " + f)
    raise SystemExit(1 if b.fehler else 0)


if __name__ == "__main__":
    main()
