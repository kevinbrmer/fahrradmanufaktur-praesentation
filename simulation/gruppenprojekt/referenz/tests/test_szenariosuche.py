"""Tests der Vorauswahl (Paket 5)."""
from __future__ import annotations

from dataclasses import replace

from gruppenprojekt.referenz import szenariosuche as sz
from gruppenprojekt.referenz.des import Parameter


def test_raster_vollstaendig_und_enthaelt_ist() -> None:
    r = sz.raster()
    assert len(r) == 4 * 7 * 2 * 2 * 2 * 2 * 4 ** 3
    assert Parameter() in r and len(set(map(sz.schluessel, r))) == len(r)


def test_schluessel() -> None:
    assert sz.schluessel(Parameter()) == "ist"
    assert sz.schluessel(Parameter(pool=4, zusatzpersonen=frozenset({"S11", "S2"}))) == "pool=4,zusatzpersonen=S11+S2"


def test_nachbarn_genau_eine_aenderung() -> None:
    p = Parameter(pool=5, wip=(3, 6, 4), zusatzpersonen=frozenset({"S11"}), prioritaet="absatz")
    nb = sz.nachbarn(p)
    basis = sz.param_json(p)
    for n in nb:
        assert sum(basis[k] != v for k, v in sz.param_json(n).items()) == 1, sz.schluessel(n)
    # 3 Regeln, 2 Pools, 11 Zusatzpersonen, 10 Arbeitsplätze, 3 Schalter, WIP: City 1, MTB 1, E-Bike 2
    assert len(nb) == 3 + 2 + 11 + 10 + 3 + 4
    assert replace(p, zusatzpersonen=frozenset()) in nb


def test_gepaart() -> None:
    a = [float(i) for i in range(30)]
    assert sz.gepaart([x + 5 for x in a], a)["mittel"] == 5 and sz.gepaart([x + 5 for x in a], a)["halbbreite"] == 0


def test_nulldurchgang() -> None:
    from gruppenprojekt.referenz.kippscan import nulldurchgang
    assert nulldurchgang([0.5, 1.0, 1.5], [10.0, 5.0, -5.0]) == 1.25
    assert nulldurchgang([0.5, 1.0], [1.0, 2.0]) is None
    assert nulldurchgang([0.5, 1.0], [-1.0, 3.0]) == 0.625
