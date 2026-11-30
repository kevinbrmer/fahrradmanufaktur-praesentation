"""Sensitivitätsparameter der Referenz (Paket 5): Materialpreise und Lackierzeit als Faktor."""
from __future__ import annotations

import pytest

from gruppenprojekt.referenz.des import Fahrrad, Parameter, Simulation, d


@pytest.mark.parametrize("kwargs", [
    {"materialfaktor": 0.0}, {"materialfaktor": 0.4}, {"materialfaktor": 1.6}, {"materialfaktor": "1.2"},
    {"lackfaktor": 0.0}, {"lackfaktor": 1.51}, {"lackfaktor": None},
])
def test_ungueltige_faktoren(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        Parameter(**kwargs)


def test_standard_ist_unveraendert() -> None:
    p = Parameter()
    assert (p.materialfaktor, p.lackfaktor) == (1.0, 1.0)
    assert Simulation(7, Parameter(materialfaktor=1, lackfaktor=1)).run()["kosten"] == Simulation(7).run()["kosten"]


def test_materialfaktor_aendert_nur_herstellkosten() -> None:
    ist = Simulation(3).run()
    teuer = Simulation(3, Parameter(materialfaktor=1.2)).run()
    assert teuer["produziert"] == ist["produziert"]
    erwartet = sum(0.2 * d.materialkosten(s) * d.GEMEINKOSTENFAKTOR * min(n, d.ABSATZGRENZE)
                   for s, n in ist["produziert"].items())
    assert teuer["kosten"]["herstellkosten"] - ist["kosten"]["herstellkosten"] == pytest.approx(erwartet)
    assert ist["kosten"]["schicht_db"] - teuer["kosten"]["schicht_db"] == pytest.approx(erwartet)


@pytest.mark.parametrize("faktor", [0.8, 1.2])
def test_lackfaktor_skaliert_nur_s11(faktor: float) -> None:
    a, b = Simulation(5), Simulation(5, Parameter(lackfaktor=faktor))
    for station in ("S11", "S2", "S3", "S10", "S11"):
        za, zb = a.zeit(station, "mtb"), b.zeit(station, "mtb")
        assert zb == pytest.approx(za * (faktor if station == "S11" else 1.0))
    m = Simulation(1, Parameter(lackfaktor=faktor), mittelzeiten=True)
    assert m.zeit("S11", "ebike") == pytest.approx(d.LACKZEIT["ebike"].mittel * faktor)


def test_lackfaktor_wirkt_auf_ausbringung() -> None:
    langsam = Simulation(2, Parameter(lackfaktor=1.2)).run()["produziert"]
    ist = Simulation(2).run()["produziert"]
    assert sum(langsam.values()) < sum(ist.values())


def test_db_regel_nutzt_tatsaechliche_materialpreise() -> None:
    """Bei 50 % teurerem Material sinkt der DB je Lackierminute des teuren E-Bikes am stärksten."""
    q = [Fahrrad(1, "ebike", 0), Fahrrad(2, "mtb", 0), Fahrrad(3, "city", 0)]

    def schluessel(p: Parameter) -> list[str]:
        s = Simulation(1, p)
        reihenfolge = []
        rest = list(q)
        while rest:
            rad = s.waehlen(list(rest))
            reihenfolge.append(rad.sku)
            rest = [r for r in rest if r is not rad]
        return reihenfolge

    normal = schluessel(Parameter(prioritaet="db_lackminute"))
    teuer = schluessel(Parameter(prioritaet="db_lackminute", materialfaktor=1.5))
    assert normal != teuer
