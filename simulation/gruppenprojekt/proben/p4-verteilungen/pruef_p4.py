"""Prüft das Ergebnis von Probe P4 gegen die Verteilungsdefinitionen aus der AnyLogic-Hilfe.

Sollwerte: 2 Mio. Ziehungen mit `verteilungen.ziehe_wie_anylogic` (Definition laut Hilfe).
Toleranzen bei 200.000 AnyLogic-Ziehungen: Mittel ±0,5 %, Standardabweichung ±2 %,
Minimum nie unter der Untergrenze, Maximum bei beschränkten Verteilungen nie über der Obergrenze.

Aufruf: python3 pruef_p4.py <laufordner>
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

import numpy as np

HIER: Path = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parents[1] / "eingangsdaten"))
import verteilungen as v  # noqa: E402


def grenzen(expr: str) -> tuple[float, float]:
    f, args = re.match(r"(\w+)\((.*)\)", expr).groups()  # type: ignore[union-attr]
    a = [float(x) for x in args.split(",")]
    if f == "triangular" or f == "uniform":
        return a[0], a[1]
    if f in ("gamma", "lognormal", "weibull"):
        return a[2] if len(a) > 2 else 0.0, float("inf")
    return 0.0, float("inf")


def main() -> int:
    lauf = Path(sys.argv[1])
    werte = {r["kennzahl"]: float(r["wert"]) for r in csv.DictReader((lauf / "results.csv").open(encoding="utf-8"))}
    build = json.loads((HIER / "build" / "build-report.json").read_text(encoding="utf-8"))
    rng = np.random.default_rng(4)
    fehler = 0
    zeilen: list[dict[str, object]] = []
    for schluessel, expr in build["ausdruecke"].items():
        soll = v.ziehe_wie_anylogic(expr, 2_000_000, rng)
        lo, hi = grenzen(expr)
        ist_m, ist_s = werte[f"{schluessel}_mittel"], werte[f"{schluessel}_std"]
        ist_min, ist_max = werte[f"{schluessel}_min"], werte[f"{schluessel}_max"]
        ok_m = abs(ist_m / soll.mean() - 1) <= 0.005
        ok_s = abs(ist_s / soll.std() - 1) <= 0.02
        ok_g = ist_min >= lo - 1e-9 and ist_max <= hi + 1e-9
        ok = ok_m and ok_s and ok_g
        fehler += not ok
        zeilen.append({"schluessel": schluessel, "ausdruck": expr, "soll_mittel": round(float(soll.mean()), 4),
                       "ist_mittel": round(ist_m, 4), "soll_std": round(float(soll.std()), 4), "ist_std": round(ist_s, 4),
                       "untergrenze": lo, "ist_min": round(ist_min, 4), "obergrenze": hi, "ist_max": round(ist_max, 4),
                       "ok": ok})
        print(f"{'ok  ' if ok else 'FEHL'} {schluessel:24s} {expr:34s} Mittel {ist_m:8.4f} / {soll.mean():8.4f}  "
              f"Std {ist_s:7.4f} / {soll.std():7.4f}  Bereich [{ist_min:.3f}, {ist_max:.3f}] in [{lo}, {hi}]")
    (lauf / "pruefung.json").write_text(json.dumps({"fehler": fehler, "zeilen": zeilen}, indent=2, ensure_ascii=False),
                                        encoding="utf-8")
    print(f"\n{len(zeilen) - fehler} von {len(zeilen)} Ausdrücken wie in der Hilfe beschrieben")
    return 1 if fehler else 0


if __name__ == "__main__":
    raise SystemExit(main())
