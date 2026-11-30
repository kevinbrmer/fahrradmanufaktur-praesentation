"""Gegenprobe-Vergleich: gleiche Läufe gleich, eine abweichende Zahl oder ein Protokollbyte rot."""
from __future__ import annotations

from pathlib import Path

from gruppenprojekt.modell import vergleich_laeufe as vl


def lege_an(basis: Path, label: str, zeilen: list[str], protokoll: str | None = None) -> None:
    o = basis / f"run-{label}-abc"
    o.mkdir(parents=True)
    (o / "results.csv").write_text("\n".join(zeilen), encoding="utf-8")
    if protokoll is not None:
        (o / "results.csv.protokoll-1.csv").write_text(protokoll, encoding="utf-8")


def satz(basis: Path, db: str = "100.0", prot: str = "t,ereignis\n1,start") -> None:
    for label in vl.LABELS:
        if label == "kaputt":
            (basis / f"run-{label}-abc").mkdir(parents=True)
            continue
        lege_an(basis, label, ["lauf_id,db", f"x-{basis.name},{db}"], prot if label == "einzel1" else None)


def test_gleiche_laeufe_sind_gleich(tmp_path: Path) -> None:
    satz(tmp_path / "alt")
    satz(tmp_path / "neu")
    assert vl.vergleiche(tmp_path / "alt", tmp_path / "neu")["alle_gleich"] is True


def test_abweichende_kennzahl_ist_rot(tmp_path: Path) -> None:
    satz(tmp_path / "alt")
    satz(tmp_path / "neu", db="100.5")
    assert vl.vergleiche(tmp_path / "alt", tmp_path / "neu")["alle_gleich"] is False


def test_abweichendes_protokoll_ist_rot(tmp_path: Path) -> None:
    satz(tmp_path / "alt")
    satz(tmp_path / "neu", prot="t,ereignis\n2,start")
    r = vl.vergleiche(tmp_path / "alt", tmp_path / "neu")
    assert r["alle_gleich"] is False and r["einzel1"]["kennzahlen_gleich"] is True
