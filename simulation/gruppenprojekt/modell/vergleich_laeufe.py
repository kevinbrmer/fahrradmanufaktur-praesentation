"""Gegenprobe Paket 6: Ergebnisse des Modells mit Halle gegen das Modell ohne Halle (gleiche Startwerte).

Aufruf: python3 -m gruppenprojekt.modell.vergleich_laeufe <alt-ordner> <neu-ordner> <ausgabe.json>
Vergleicht je Label (einzel1, kaputt, sollkonzept, sensitivitaet, vergleich, personal) results.csv ab Spalte 2
(Spalte 1 enthält die Lauf-ID) und, falls vorhanden, die Ereignisprotokolle byte-genau.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

LABELS: tuple[str, ...] = ("einzel1", "kaputt", "sollkonzept", "sensitivitaet", "vergleich", "personal")


def lauf(ordner: Path, label: str) -> Path | None:
    kandidaten = sorted(ordner.glob(f"run-{label}-*"), key=lambda p: p.stat().st_mtime)
    return kandidaten[-1] if kandidaten else None


def ohne_lauf_id(csv: Path) -> list[str]:
    return [",".join(z.split(",")[1:]) for z in csv.read_text(encoding="utf-8").splitlines()]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def vergleiche(alt: Path, neu: Path) -> dict[str, object]:
    ergebnis: dict[str, object] = {}
    for label in LABELS:
        a, n = lauf(alt, label), lauf(neu, label)
        eintrag: dict[str, object] = {"alt": a.name if a else None, "neu": n.name if n else None}
        if a is None or n is None:
            eintrag["gleich"] = None
            ergebnis[label] = eintrag
            continue
        ra, rn = a / "results.csv", n / "results.csv"
        if not ra.exists() or not rn.exists():  # Gegenprobe „kaputt“: beide ohne Ergebnis ist der erwartete Zustand
            eintrag["gleich"] = ra.exists() == rn.exists()
            eintrag["ergebnis_vorhanden"] = [ra.exists(), rn.exists()]
            ergebnis[label] = eintrag
            continue
        za, zn = ohne_lauf_id(ra), ohne_lauf_id(rn)
        protokolle = sorted(p.name for p in a.glob("results.csv.protokoll-*.csv"))
        prot_gleich = all((n / p).exists() and sha(a / p) == sha(n / p) for p in protokolle)
        eintrag.update({"zeilen": len(za), "kennzahlen_gleich": za == zn, "protokolle": len(protokolle),
                        "protokolle_gleich": prot_gleich, "gleich": za == zn and prot_gleich})
        ergebnis[label] = eintrag
    ergebnis["alle_gleich"] = all(isinstance(v, dict) and v.get("gleich") is True for v in ergebnis.values())
    return ergebnis


def main() -> None:
    alt, neu, aus = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    ergebnis = vergleiche(alt, neu)
    with aus.open("x", encoding="utf-8") as f:
        json.dump(ergebnis, f, indent=2, ensure_ascii=False)
    print(json.dumps(ergebnis, indent=2, ensure_ascii=False))
    sys.exit(0 if ergebnis["alle_gleich"] else 1)


if __name__ == "__main__":
    main()
