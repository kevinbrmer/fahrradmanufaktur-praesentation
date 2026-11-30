"""Vorauswahl der Szenarien über die Python-Referenz (Paket 5). KI-gestützt erzeugt (Hermes, Claude).

Ausdrücklich keine AnyLogic-Ergebnisse. Die Suche bestimmt nur, welche Szenarien AnyLogic rechnet.

1. Raster: Regel × Pool 2–8 × Zusatzperson S11 × Kabine × Stapler × Puffer × WIP je Typ 3–6,
   je 30 Läufe mit Startwerten 1–30.
2. Die besten Rasterpunkte erneut mit unabhängigen Startwerten 1001–1100. Das trennt Auswahl und
   Bewertung (sonst überschätzt der Sieger seinen eigenen Glückstreffer).
3. Nachbarschaftssuche um den Sieger mit allen Einzeländerungen, auch solchen außerhalb des Rasters
   (Zusatzperson an jeder Station, zweiter Arbeitsplatz an jeder Station). Bewertet mit Startwerten
   2001–2100, damit die Wahl des Nachbarn nicht auf den Bewertungsläufen beruht.

Vom Projektverzeichnis: python3 -m gruppenprojekt.referenz.szenariosuche <neue-datei.json> [--prozesse 8]
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import statistics
from dataclasses import asdict, replace
from multiprocessing import Pool
from pathlib import Path
from typing import Any

from .auswertung import intervall
from .des import Parameter, Simulation, d

REGELN: tuple[str, ...] = ("fifo", "kuerzeste", "db_lackminute", "absatz")
POOLS: tuple[int, ...] = (2, 3, 4, 5, 6, 7, 8)
WIPS: tuple[int, ...] = (3, 4, 5, 6)
RASTER_SEEDS: range = range(1, 31)
BEWERTUNG_SEEDS: range = range(1001, 1101)
NACHBAR_SEEDS: range = range(2001, 2101)
TOP: int = 25


def raster() -> list[Parameter]:
    return [Parameter(prioritaet=r, pool=p, zusatzpersonen=z, zweite_kabine=k, zweiter_stapler=s, puffer_10=b, wip=w)
            for r, p, z, k, s, b, w in itertools.product(
                REGELN, POOLS, (frozenset(), frozenset({"S11"})), (False, True), (False, True), (False, True),
                itertools.product(WIPS, repeat=3))]


def schluessel(p: Parameter) -> str:
    """Kurzname, eindeutig für alle Felder, die von der Ist-Einstellung abweichen."""
    teile = []
    for k, wert in asdict(p).items():
        if wert != asdict(Parameter())[k]:
            if isinstance(wert, (frozenset, set)):
                wert = "+".join(sorted(wert))
            elif isinstance(wert, tuple):
                wert = "-".join(map(str, wert))
            teile.append(f"{k}={wert}")
    return ",".join(teile) or "ist"


def schicht_db(args: tuple[Parameter, range]) -> list[float]:
    p, seeds = args
    return [Simulation(s, p).run()["kosten"]["schicht_db"] for s in seeds]


def nachbarn(p: Parameter) -> list[Parameter]:
    """Alle Parameter, die sich in genau einer Stellgröße vom Ausgangspunkt unterscheiden."""
    n: list[Parameter] = []
    n += [replace(p, prioritaet=r) for r in REGELN if r != p.prioritaet]
    n += [replace(p, pool=x) for x in (p.pool - 1, p.pool + 1) if x >= 1]
    n += [replace(p, zusatzpersonen=p.zusatzpersonen ^ {s}) for s in d.STATIONEN]
    n += [replace(p, zweiter_arbeitsplatz=s) for s in list(d.STATIONEN)[:-1] if s != p.zweiter_arbeitsplatz]
    if p.zweiter_arbeitsplatz:
        n.append(replace(p, zweiter_arbeitsplatz=None))
    n += [replace(p, zweite_kabine=not p.zweite_kabine), replace(p, zweiter_stapler=not p.zweiter_stapler),
          replace(p, puffer_10=not p.puffer_10)]
    for i in range(3):
        for x in (p.wip[i] - 1, p.wip[i] + 1):
            if 3 <= x <= 6:
                w = list(p.wip)
                w[i] = x
                n.append(replace(p, wip=(w[0], w[1], w[2])))
    return n


def gepaart(a: list[float], b: list[float]) -> dict[str, float | int]:
    return intervall([x - y for x, y in zip(a, b, strict=True)])


def suche(prozesse: int) -> dict[str, Any]:
    kandidaten = raster()
    with Pool(prozesse) as pool:
        werte = pool.map(schicht_db, [(p, RASTER_SEEDS) for p in kandidaten], chunksize=32)
        rang = sorted(range(len(kandidaten)), key=lambda i: -statistics.fmean(werte[i]))
        oben = [kandidaten[i] for i in rang[:TOP]]
        ist = Parameter()
        bew = pool.map(schicht_db, [(p, BEWERTUNG_SEEDS) for p in [ist, *oben]])
        ist_bew, oben_bew = bew[0], dict(zip(map(schluessel, oben), bew[1:]))
        sieger = max(oben, key=lambda p: statistics.fmean(oben_bew[schluessel(p)]))
        verlauf: list[dict[str, Any]] = []
        aktuell = sieger
        for _ in range(6):
            nb = nachbarn(aktuell)
            r = pool.map(schicht_db, [(p, NACHBAR_SEEDS) for p in [aktuell, *nb]])
            basis = r[0]
            diffs = {schluessel(p): gepaart(x, basis) for p, x in zip(nb, r[1:])}
            besser = [(p, diffs[schluessel(p)]) for p in nb if diffs[schluessel(p)]["unten"] > 0]
            verlauf.append({"von": schluessel(aktuell), "nachbarn": len(nb),
                            "bester_nachbar": max(diffs.items(), key=lambda kv: kv[1]["mittel"]),
                            "gesichert_besser": [schluessel(p) for p, _ in besser]})
            if not besser:
                break
            aktuell = max(besser, key=lambda x: x[1]["mittel"])[0]
        final = pool.map(schicht_db, [(aktuell, BEWERTUNG_SEEDS)])[0] if aktuell != sieger else oben_bew[schluessel(sieger)]
    return {
        "quelle": "Python-Referenz, Vorauswahl, kein AnyLogic-Lauf",
        "raster": {"anzahl": len(kandidaten), "seeds": [RASTER_SEEDS.start, RASTER_SEEDS.stop - 1],
                   "regeln": REGELN, "pools": POOLS, "wip_je_typ": WIPS,
                   "top": [{"schluessel": schluessel(kandidaten[i]), "parameter": param_json(kandidaten[i]),
                            "db_mittel_raster": statistics.fmean(werte[i])} for i in rang[:TOP]],
                   "ist_rang": next(j for j, i in enumerate(rang) if kandidaten[i] == Parameter()) + 1,
                   # Mittel aller Kombinationen in Rasterreihenfolge, für den Abgleich mit AnyLogic (Suche1_Raster)
                   "mittel_alle": [statistics.fmean(w) for w in werte]},
        "bewertung": {"seeds": [BEWERTUNG_SEEDS.start, BEWERTUNG_SEEDS.stop - 1], "ist": intervall(ist_bew),
                      "top": {k: {"db": intervall(x), "diff_ist": gepaart(x, ist_bew)} for k, x in oben_bew.items()}},
        "sieger_raster": schluessel(sieger),
        "nachbarschaft": {"seeds": [NACHBAR_SEEDS.start, NACHBAR_SEEDS.stop - 1], "verlauf": verlauf},
        "empfehlung": {"schluessel": schluessel(aktuell), "parameter": param_json(aktuell),
                       "db": intervall(final), "diff_ist": gepaart(final, ist_bew)},
    }


def param_json(p: Parameter) -> dict[str, Any]:
    return {**asdict(p), "zusatzpersonen": sorted(p.zusatzpersonen), "wip": list(p.wip)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("ziel", type=Path)
    ap.add_argument("--prozesse", type=int, default=8)
    a = ap.parse_args()
    erg = suche(a.prozesse)
    erg["datei_sha256"] = {n: hashlib.sha256((Path(__file__).parent / n).read_bytes()).hexdigest()
                           for n in ("szenariosuche.py", "des.py", "auswertung.py")}
    a.ziel.parent.mkdir(parents=True, exist_ok=True)
    with a.ziel.open("x", encoding="utf-8") as f:
        json.dump(erg, f, ensure_ascii=False, indent=2, allow_nan=False)
    print(json.dumps({"raster": erg["raster"]["anzahl"], "ist_rang": erg["raster"]["ist_rang"],
                      "sieger_raster": erg["sieger_raster"], "empfehlung": erg["empfehlung"]["schluessel"],
                      "db": round(erg["empfehlung"]["db"]["mittel"]),
                      "diff_ist": [round(erg["empfehlung"]["diff_ist"][k]) for k in ("mittel", "halbbreite")],
                      "nachbarschaft": [(v["von"], v["gesichert_besser"]) for v in erg["nachbarschaft"]["verlauf"]]},
                     ensure_ascii=False, indent=1))
    assert not math.isnan(erg["empfehlung"]["db"]["mittel"])


if __name__ == "__main__":
    main()
