"""Szenarien von Paket 5: Empfehlung aus der Vorauswahl, Zeilen der Experimente."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from gruppenprojekt.modell import szenarien as sz
from gruppenprojekt.referenz.des import Parameter

VORAUSWAHL = Path(__file__).parents[2] / "referenz/ergebnisse/paket5-v001/vorauswahl.json"


def test_empfehlung_ist_ergebnis_der_vorauswahl() -> None:
    e = json.loads(VORAUSWAHL.read_text(encoding="utf-8"))["empfehlung"]["parameter"]
    p = sz.EMPFEHLUNG
    # Die Vorauswahl lief vor Folie 3 mit Auffüllen in Minute 12, das ist auch jetzt der Standard.
    assert {**asdict(p), "zusatzpersonen": sorted(p.zusatzpersonen), "wip": list(p.wip)} == {"fuell_min": 12.0, **e}


def test_zeilen_eindeutig_mit_gueltigem_bezug() -> None:
    for zeilen in (sz.sollkonzept_zeilen(), sz.sensitivitaet_zeilen()):
        keys = [z[0] for z in zeilen]
        assert len(keys) == len(set(keys))
        assert all(z[3] in keys for z in zeilen)
        assert len({z[1] for z in zeilen}) == len(zeilen)


def test_sollkonzept_aendert_je_zeile_genau_eine_stellgroesse() -> None:
    basis = asdict(sz.EMPFEHLUNG)
    for key, _, p, bezug in sz.sollkonzept_zeilen():
        if bezug == "empfehlung":
            assert sum(basis[k] != w for k, w in asdict(p).items()) == 1, key


def test_sensitivitaet_paart_unter_gleicher_bedingung() -> None:
    zeilen = {z[0]: z for z in sz.sensitivitaet_zeilen()}
    assert len(zeilen) == 2 * len(sz.SENSITIVITAET)
    for k in sz.SENSITIVITAET:
        ist, emp = zeilen[f"ist@{k}"][2], zeilen[f"empfehlung@{k}"][2]
        for feld in ("materialfaktor", "lackfaktor", "s3_s6", "s10"):
            assert getattr(ist, feld) == getattr(emp, feld)
        assert ist != Parameter() and zeilen[f"empfehlung@{k}"][3] == f"ist@{k}"
