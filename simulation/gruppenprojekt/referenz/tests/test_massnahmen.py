from __future__ import annotations

import statistics

import pytest

from gruppenprojekt.referenz.des import Fahrrad, Parameter, Simulation


@pytest.mark.parametrize("kwargs", [
    {"pool": 0}, {"pool": 1.5}, {"wip": (2, 3, 3)}, {"wip": (3, 7, 3)},
    {"wip": (3, 3)}, {"zweiter_arbeitsplatz": "S11"},
    {"zweiter_arbeitsplatz": "S99"}, {"zusatzpersonen": frozenset({"S99"})},
    {"prioritaet": "zufall"}, {"s3_s6": "falsch"}, {"s10": "falsch"},
])
def test_ungueltige_parameter(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        Parameter(**kwargs)


def test_zusatzkosten_vollstaendig() -> None:
    p = Parameter(zusatzpersonen=frozenset({"S3", "S6"}), zweiter_arbeitsplatz="S8",
                  zweite_kabine=True, zweiter_stapler=True, puffer_10=True)
    assert p.zusatzkosten == 19000


@pytest.mark.parametrize(("regel", "erwartet"), [
    ("fifo", "ebike"), ("kuerzeste", "city"), ("db_lackminute", "mtb"),
    ("absatz", "city"),
])
def test_lackprioritaet_konstruiert(regel: str, erwartet: str) -> None:
    s = Simulation(1, Parameter(prioritaet=regel))
    q = [Fahrrad(1, "ebike", 0), Fahrrad(2, "mtb", 0), Fahrrad(3, "city", 0)]
    if regel == "absatz":
        # MTB und E-Bike haben ihre Absatzgrenze erreicht, City noch nicht.
        s.lack_gestartet["ebike"] = 30
        s.lack_gestartet["mtb"] = 30
    assert s.waehlen(q).sku == erwartet


@pytest.mark.parametrize("art", ["konstant", "dreieck", "gleichverteilt", "erlang2", "exponentiell"])
def test_s3_s6_alternativen_werden_wirklich_gewaehlt(art: str) -> None:
    s = Simulation(17, Parameter(s3_s6=art))
    x = [s.zeit("S3", "city") for _ in range(10000)]
    assert statistics.fmean(x) == pytest.approx(6, rel=0.03)
    if art == "konstant":
        assert set(x) == {6.0}
    elif art == "dreieck":
        assert min(x) >= 4.8 and max(x) <= 7.5
    elif art == "gleichverteilt":
        assert min(x) >= 4.8 and max(x) <= 7.2
    else:
        assert max(x) > 15


def test_s10_empirisch_und_konstant() -> None:
    a = Simulation(1, Parameter(s10="empirisch"))
    b = Simulation(1, Parameter(s10="konstant"))
    assert {b.zeit("S10", "ebike") for _ in range(50)} == {19.03}
    assert all(x in a_messreihe() for x in [a.zeit("S10", "ebike") for _ in range(100)])


def a_messreihe() -> tuple[float, ...]:
    from gruppenprojekt.referenz.des import d
    return d.S10_MESSREIHE
