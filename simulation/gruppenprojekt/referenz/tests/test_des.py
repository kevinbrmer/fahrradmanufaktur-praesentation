"""Verhaltensprüfungen der unabhängigen Referenzsimulation (kein AnyLogic)."""
from __future__ import annotations

import pytest

from gruppenprojekt.referenz import des


def test_absatzgrenze_und_handrechnung() -> None:
    # 31 Citybikes mit je 30 min, davon nur 30 verkauft. HK 486, DB/Stück 314.
    e = des.bewerten({"city": [30.0] * 31, "mtb": [], "ebike": []},
                     des.Parameter(), abgeschlossene_auftraege=2)
    assert e["verkauft"] == {"city": 30, "mtb": 0, "ebike": 0}
    assert e["erloes"] == 24000
    assert e["herstellkosten"] == pytest.approx(14580)
    assert e["personal"] == 4320
    assert e["logistik"] == 40
    assert e["zusatz"] == 0
    assert e["schicht_db"] == pytest.approx(5060)


def test_deterministischer_durchlauf_und_invarianten() -> None:
    # Großer Pool isoliert die Route, sodass die 43 min von Hand berechenbar sind.
    sim = des.Simulation(1, des.Parameter(pool=20), mittelzeiten=True, protokoll=True)
    e = sim.run()
    assert e["zeit_min"] == 720
    erstes = next(x for x in e["protokoll"] if x["art"] == "fertig" and x["sku"] == "city")
    assert erstes["zeit"] == pytest.approx(43)
    assert erstes["bearbeitungszeit"] == pytest.approx(30)
    assert erstes["durchlaufzeit"] == pytest.approx(43)
    assert e["max_wip"] == {"city": 3, "mtb": 3, "ebike": 3}
    assert all(n <= 1 for n in e["max_station"].values())
    assert e["max_personal"] <= 20
    assert e["min_bestand"] >= 0
    assert e["max_offene_auftraege"] == 1
    # Auslastung zählt nur die bis Schichtende geleistete Zeit, auch angebrochene Arbeit.
    assert sum(e["station_busy_min"].values()) == pytest.approx(e["personal_busy_min"])
    assert all(0 <= u <= 1 for u in e["auslastung_station"].values())
    assert 0 <= e["auslastung_personal"] <= 1
    assert 0 <= e["auslastung_stapler"] <= 1
    for sku in ("city", "mtb", "ebike"):
        assert e["gestartet"][sku] == e["produziert"][sku] + e["wip_ende"][sku]
