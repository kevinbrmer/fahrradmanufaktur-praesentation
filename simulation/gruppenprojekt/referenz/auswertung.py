"""Replikationen und 95-%-t-Intervalle der Referenz, ausdrücklich keine AnyLogic-Ergebnisse.

Vom Projektverzeichnis: python3 -m gruppenprojekt.referenz.auswertung <neuer-ausgabeordner>
Jeder Szenariolauf speichert Einzelwerte und die ausgewerteten Kennzahlen. Dateien create-only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
from dataclasses import asdict
from pathlib import Path
from typing import Any

from scipy.stats import t

from .des import Parameter, Simulation, d


def intervall(x: list[float]) -> dict[str, float | int]:
    if len(x) < 30:
        raise ValueError("Mindestens 30 unabhängige Replikationen erforderlich")
    m = statistics.fmean(x)
    halb = float(t.ppf(0.975, len(x) - 1)) * statistics.stdev(x) / math.sqrt(len(x))
    return {"n": len(x), "mittel": m, "halbbreite": halb, "unten": m - halb, "oben": m + halb}


def replizieren(n: int, p: Parameter | None = None, startseed: int = 1,
                ziel: Path | None = None) -> dict[str, Any]:
    if n < 30:
        raise ValueError("Mindestens 30 Läufe")
    p = p or Parameter()
    runs = [Simulation(seed, p).run() for seed in range(startseed, startseed + n)]
    gruppen = {"produziert": d.SKUS, "durchlaufzeit_mittel": d.SKUS,
               "auslastung_station": tuple(d.STATIONEN),
               "kosten": ("erloes", "herstellkosten", "personal", "logistik", "zusatz", "schicht_db")}
    erg: dict[str, Any] = {"quelle": "Python-Referenz, kein AnyLogic-Lauf", "n": n,
        "seed_von": startseed, "seed_bis": startseed + n - 1,
        "parameter": {**asdict(p), "zusatzpersonen": sorted(p.zusatzpersonen)}}
    for gruppe, keys in gruppen.items():
        erg[gruppe] = {key: intervall([r[gruppe][key] for r in runs])
                      if all(r[gruppe][key] is not None for r in runs) else None for key in keys}
    for key in ("auslastung_personal", "auslastung_stapler", "auftraege_abgeschlossen"):
        erg[key] = intervall([r[key] for r in runs])
    if ziel is not None:
        ziel.mkdir(parents=True, exist_ok=False)
        for name, daten in (("einzellaeufe.json", runs), ("auswertung.json", erg)):
            with (ziel / name).open("x", encoding="utf-8") as f:
                json.dump(daten, f, ensure_ascii=False, indent=2, allow_nan=False)
    return erg


def szenarien() -> dict[str, Parameter]:
    return {
        "ist": Parameter(),
        "kuerzeste": Parameter(prioritaet="kuerzeste"),
        "db_lackminute": Parameter(prioritaet="db_lackminute"),
        "absatz": Parameter(prioritaet="absatz"),
        "zusatzperson_lack": Parameter(zusatzpersonen=frozenset({"S11"})),
        "zweiter_platz_s8": Parameter(zweiter_arbeitsplatz="S8"),
        "zweite_kabine": Parameter(zweite_kabine=True),
        "zweiter_stapler": Parameter(zweiter_stapler=True),
        "puffer10": Parameter(puffer_10=True),
        "wip6": Parameter(wip=(6, 6, 6)),
        "pool4": Parameter(pool=4),
        "s3_s6_exp": Parameter(s3_s6="exponentiell"),
        "s10_empirisch": Parameter(s10="empirisch"),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("ziel", type=Path)
    ap.add_argument("--replikationen", type=int, default=400)
    args = ap.parse_args()
    args.ziel.mkdir(parents=True, exist_ok=False)
    manifest: dict[str, Any] = {"quelle": "Python-Referenz", "datei_sha256": {
        str(p.relative_to(Path(__file__).parents[1])): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (Path(__file__), Path(__file__).with_name("des.py"),
                  Path(d.__file__), Path(__file__).parents[1] / "eingangsdaten/verteilungen.py")}}
    for name, p in szenarien().items():
        e = replizieren(args.replikationen, p, ziel=args.ziel / name)
        print(name, {sku: round(e["produziert"][sku]["mittel"], 3) for sku in d.SKUS},
              "DB", round(e["kosten"]["schicht_db"]["mittel"], 2), flush=True)
    with (args.ziel / "manifest.json").open("x", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
