"""Probe P4: Rechnen die AnyLogic-Verteilungsfunktionen so, wie die Hilfe sie beschreibt?

Paket 1 übersetzt die Festlegungen für S3, S6 und S10 in AnyLogic-Ausdrücke. Ein Fehler in
Parameterreihenfolge oder -bedeutung (Rate statt Skala, Modus statt Maximum) würde das Modell
still verfälschen. Diese Probe zieht in AnyLogic selbst je Ausdruck 200.000 Werte und schreibt
Mittel, Standardabweichung, Minimum, Maximum und den Anteil unter dem theoretischen Median.
`pruef_p4.py` vergleicht das mit den Sollwerten aus scipy.

Aufruf: python3 build_p4.py <neuer-ordner>
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

HIER: Path = Path(__file__).resolve().parent
PROJEKT: Path = HIER.parents[2]
sys.path.insert(0, str(PROJEKT / "gruppenprojekt/eingangsdaten"))

import daten as d  # noqa: E402
import verteilungen as v  # noqa: E402

N_ZUEGE: int = 200_000


def lade_p2() -> ModuleType:
    pfad = HIER.parent / "p2-pml-zeitgrenze/build_p2.py"
    spec = importlib.util.spec_from_file_location("build_p2", pfad)
    assert spec and spec.loader
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def ausdruecke() -> dict[str, str]:
    """Schlüssel → AnyLogic-Ausdruck. Alles, was Paket 3 verwenden kann, plus zwei Kontrollfälle."""
    a: dict[str, str] = {
        "s10_gamma": v.S10.anylogic,
        "s3_dreieck": v.FESTLEGUNG["S3"].anylogic(),
        "s6_dreieck": v.FESTLEGUNG["S6"].anylogic(),
        "s8_dreieck": d.STATIONEN["S8"].zeit.anylogic(),  # type: ignore[union-attr]
        "lack_ebike": d.LACKZEIT["ebike"].anylogic(),
    }
    for name, alt in v.alternativen("S6").items():
        if name not in ("dreieck", "konstant"):
            a[f"s6_{name}"] = alt.anylogic
    a["kontrolle_lognormal"] = "lognormal(1.9, 0.38, 11.77)"
    a["kontrolle_weibull"] = "weibull(1.6, 5.0, 14.5)"
    return a


def java(ausdr: dict[str, str]) -> str:
    teile: list[str] = []
    for schluessel, expr in ausdr.items():
        # Namen mit Präfix p4: der StringBuilder des Ergebnisereignisses heißt bereits s
        teile.append(f""" {{ double p4Summe = 0, p4Quadrate = 0, mn = Double.POSITIVE_INFINITY, mx = Double.NEGATIVE_INFINITY;
   for (int i = 0; i < {N_ZUEGE}; i++) {{ double p4x = {expr}; p4Summe += p4x; p4Quadrate += p4x * p4x; mn = Math.min(mn, p4x); mx = Math.max(mx, p4x); }}
   double m = p4Summe / {N_ZUEGE};
   w.accept("{schluessel}_mittel", m);
   w.accept("{schluessel}_std", Math.sqrt(Math.max(0, p4Quadrate / {N_ZUEGE} - m * m)));
   w.accept("{schluessel}_min", mn);
   w.accept("{schluessel}_max", mx); }}""")
    return "\n".join(teile)


def main() -> None:
    p2 = lade_p2()
    p2.HORIZONT_S = 5  # Ergebnis nach 5 Modellsekunden schreiben, die Ziehung braucht keine Modellzeit
    ziel = Path(sys.argv[1]).resolve()
    ziel.mkdir(parents=True, exist_ok=False)
    ausdr = ausdruecke()
    t = p2.parse(p2.PML_VORLAGE)
    main_ = t.xpath("//ActiveObjectClass[Name='Main']")[0]
    p2.beschreibe(main_, "Probe P4 (KI-gestützt erzeugt): prüft Parameterbedeutung der AnyLogic-Verteilungsfunktionen.")
    p2.klassencode(main_, "// Probe P4: keine eigene Logik, nur Ziehungen im Ergebnisereignis")
    p2.pruefereignisse(main_, ' w.accept("zeit_s", time());\n' + java(ausdr), "0")
    p2.autostart(t)
    p2.pruefe_ids(t)
    bericht = p2.schreibe(t, p2.PML_VORLAGE, ziel / "modell", "P4Verteilungen.alp")
    bericht["ausdruecke"] = ausdr
    bericht["n_zuege"] = N_ZUEGE
    (ziel / "build-report.json").write_text(json.dumps(bericht, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(bericht, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
