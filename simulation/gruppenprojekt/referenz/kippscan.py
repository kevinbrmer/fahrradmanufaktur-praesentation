"""Kippbedingungen der Empfehlung über die Python-Referenz (Paket 5). KI-gestützt erzeugt (Hermes, Claude).

Feines Raster über Materialpreis- und Lackierzeitfaktor 0,5–1,5. Je Punkt gepaarte Differenz
Empfehlung − Ist und Empfehlung − bester Nachbar ohne die Komponente, Startwerte 3001–3100
(unabhängig von Vorauswahl und AnyLogic). Ausdrücklich Referenzzahlen, AnyLogic prüft ±20 %.

Vom Projektverzeichnis: python3 -m gruppenprojekt.referenz.kippscan <neue-datei.json> [--prozesse 8]
"""
from __future__ import annotations

import argparse
import json
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path
from typing import Any

from .auswertung import intervall
from .des import Parameter, Simulation

SEEDS: range = range(3001, 3101)
FAKTOREN: tuple[float, ...] = tuple(round(0.5 + 0.05 * i, 2) for i in range(21))


def db(args: tuple[Parameter, range]) -> list[float]:
    p, seeds = args
    return [Simulation(s, p).run()["kosten"]["schicht_db"] for s in seeds]


def varianten(empf: Parameter) -> dict[str, Parameter]:
    """Empfehlung, Ist und die Empfehlung mit je einer zurückgenommenen Komponente."""
    return {"empfehlung": empf, "ist": Parameter(),
            "ohne_s11": replace(empf, zusatzpersonen=frozenset()), "ohne_puffer": replace(empf, puffer_10=False),
            "pool6": replace(empf, pool=Parameter().pool), "fifo": replace(empf, prioritaet="fifo"),
            "wip_ist": replace(empf, wip=Parameter().wip)}


def nulldurchgang(xs: list[float], ys: list[float]) -> float | None:
    """Lineare Interpolation des ersten Vorzeichenwechsels, None wenn keiner im Bereich."""
    for (x0, y0), (x1, y1) in zip(zip(xs, ys), zip(xs[1:], ys[1:])):
        if y0 == 0:
            return x0
        if (y0 > 0) != (y1 > 0):
            return x0 + (x1 - x0) * y0 / (y0 - y1)
    return None


def scan(empf: Parameter, prozesse: int) -> dict[str, Any]:
    ergebnis: dict[str, Any] = {"quelle": "Python-Referenz, Kippbedingungen, kein AnyLogic-Lauf",
                                "seeds": [SEEDS.start, SEEDS.stop - 1], "faktoren": FAKTOREN}
    with Pool(prozesse) as pool:
        for feld in ("materialfaktor", "lackfaktor"):
            jobs = [(f, k, replace(v, **{feld: f})) for f in FAKTOREN for k, v in varianten(empf).items()]
            werte = pool.map(db, [(p, SEEDS) for _, _, p in jobs], chunksize=4)
            tab: dict[float, dict[str, list[float]]] = {}
            for (f, k, _), w in zip(jobs, werte):
                tab.setdefault(f, {})[k] = w
            reihen: dict[str, Any] = {}
            for vergleich, (a, b) in {"empfehlung_minus_ist": ("empfehlung", "ist"),
                                      "nutzen_s11": ("empfehlung", "ohne_s11"),
                                      "nutzen_puffer": ("empfehlung", "ohne_puffer"),
                                      "nutzen_pool7": ("empfehlung", "pool6"),
                                      "nutzen_absatzregel": ("empfehlung", "fifo"),
                                      "nutzen_wip": ("empfehlung", "wip_ist")}.items():
                iv = [intervall([x - y for x, y in zip(tab[f][a], tab[f][b], strict=True)]) for f in FAKTOREN]
                reihen[vergleich] = {"je_faktor": dict(zip(map(str, FAKTOREN), iv)),
                                     "kipppunkt_mittel": nulldurchgang(list(FAKTOREN), [x["mittel"] for x in iv]),
                                     "kipppunkt_obere_grenze": nulldurchgang(list(FAKTOREN), [x["oben"] for x in iv]),
                                     "kipppunkt_untere_grenze": nulldurchgang(list(FAKTOREN), [x["unten"] for x in iv])}
            ergebnis[feld] = reihen
    return ergebnis


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("ziel", type=Path)
    ap.add_argument("--prozesse", type=int, default=8)
    a = ap.parse_args()
    from gruppenprojekt.modell.szenarien import EMPFEHLUNG
    erg = scan(EMPFEHLUNG, a.prozesse)
    with a.ziel.open("x", encoding="utf-8") as f:
        json.dump(erg, f, ensure_ascii=False, indent=2, allow_nan=False)
    for feld in ("materialfaktor", "lackfaktor"):
        for k, r in erg[feld].items():
            print(feld, k, {x: r[x] for x in ("kipppunkt_mittel", "kipppunkt_untere_grenze")},
                  [round(r["je_faktor"][str(f)]["mittel"]) for f in (0.5, 0.8, 1.0, 1.2, 1.5)])


if __name__ == "__main__":
    main()
