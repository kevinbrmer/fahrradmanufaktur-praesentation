from __future__ import annotations

from collections import defaultdict
from typing import Any

import pytest

from gruppenprojekt.referenz.des import Fahrrad, Parameter, Simulation, d


VARIANTEN = [Parameter(), Parameter(pool=1), Parameter(wip=(6, 4, 5)),
    Parameter(zweiter_arbeitsplatz="S8", zweite_kabine=True),
    Parameter(zusatzpersonen=frozenset({"S11", "S1"})),
    Parameter(pool=2, zusatzpersonen=frozenset({"S11"})),
    Parameter(zweiter_stapler=True, puffer_10=True),
    Parameter(prioritaet="kuerzeste"), Parameter(prioritaet="db_lackminute"),
    Parameter(prioritaet="absatz")]


@pytest.mark.parametrize("p", VARIANTEN)
def test_unabhaengige_nachrechnung_des_ereignisprotokolls(p: Parameter) -> None:
    sim = Simulation(31, p, protokoll=True)
    e = sim.run()
    aktiv: dict[str, set[int]] = defaultdict(set)
    bestand = {s: x.menge * (10 if p.puffer_10 else 5) for s, x in d.STATIONEN.items()}
    offen: set[str] = set()
    fahrten: set[str] = set()
    bestellungen: list[str] = []
    wip = dict.fromkeys(d.SKUS, 0)
    route: dict[int, list[str]] = defaultdict(list)
    enden: dict[int, tuple[float, str]] = {}
    personal = abgeschlossen = 0
    for x in e["protokoll"]:
        art, s = x["art"], x.get("station")
        if art == "einsteuerung":
            wip[x["sku"]] += 1
            assert wip[x["sku"]] <= p.wip[d.SKUS.index(x["sku"])]
        elif art == "ankunft" and x["rad"] in enden:
            t, vorher = enden[x["rad"]]
            assert x["zeit"] - t == pytest.approx(d.STATIONEN[vorher].wegezeit)
        elif art == "start":
            aktiv[s].add(x["rad"])
            personal += x["personen"]
            cap = 2 if s == p.zweiter_arbeitsplatz or s == "S11" and p.zweite_kabine else 1
            assert len(aktiv[s]) <= cap
            assert personal <= p.pool
            bestand[s] -= d.STATIONEN[s].menge
            assert bestand[s] >= 0
            assert x["bestand"] == bestand[s]
            route[x["rad"]].append(s)
        elif art == "ende":
            aktiv[s].remove(x["rad"])
            personal -= 2 if s in p.zusatzpersonen else 1
            enden[x["rad"]] = (x["zeit"], s)
        elif art == "bestellung":
            assert s not in offen
            assert bestand[s] <= 2 * d.STATIONEN[s].menge
            offen.add(s)
            bestellungen.append(s)
        elif art == "stapler_start":
            assert s == bestellungen.pop(0)
            fahrten.add(s)
            assert len(fahrten) <= (2 if p.zweiter_stapler else 1)
        elif art == "fuellung":
            assert s in fahrten and s in offen
            bestand[s] = (10 if p.puffer_10 else 5) * d.STATIONEN[s].menge
            assert x["bestand"] == bestand[s]
        elif art == "stapler_ende":
            fahrten.remove(s)
            offen.remove(s)
            abgeschlossen += 1
        elif art == "fertig":
            wip[x["sku"]] -= 1
            assert tuple(route[x["rad"]]) == d.ROUTEN[x["sku"]]
            t, vorher = enden[x["rad"]]
            assert x["zeit"] - t == pytest.approx(d.STATIONEN[vorher].wegezeit)
    assert abgeschlossen == e["auftraege_abgeschlossen"]
    assert e["kosten"]["logistik"] == abgeschlossen * 20
    assert wip == e["wip_ende"]
    assert 0 <= e["auslastung_personal"] <= 1
    assert 0 <= e["auslastung_stapler"] <= 1


def test_zusatzperson_halbiert_nicht_sondern_faktor_07_und_bindet_zwei() -> None:
    e = Simulation(1, Parameter(zusatzpersonen=frozenset({"S1"})),
                   mittelzeiten=True, protokoll=True).run()
    x = next(x for x in e["protokoll"] if x["art"] == "start" and x["station"] == "S1")
    assert x["dauer"] == pytest.approx(5.6)
    assert x["personen"] == 2
    assert e["kosten"]["zusatz"] == 900


def test_zweiter_platz_und_zweite_kabine_werden_parallel_genutzt() -> None:
    e = Simulation(1, Parameter(pool=20, wip=(6, 6, 6), zweiter_arbeitsplatz="S8", zweite_kabine=True)).run()
    assert e["max_station"]["S8"] == 2
    assert e["max_station"]["S11"] == 2


class Grenzfall(Simulation):
    """Keine laufende Einsteuerung, nur explizit eingeplante Ereignisse."""
    def einsteuern(self, sku: str) -> None:
        pass


def test_letzte_wegezeit_und_exakte_schichtgrenze() -> None:
    s = Grenzfall(1, protokoll=True)
    st = s.stationen["S3"]
    # Erstes Rad endet Bearbeitung 719 -> Lager 720 zählt. Zweites 720 -> Lager 721 zählt nicht.
    for nummer, ende in [(1, 719), (2, 720)]:
        rad = Fahrrad(nummer, "city", 0, schritt=3, bearbeitungszeit=30)
        s.wip["city"] += 1
        st.aktiv += 1
        s.nach(ende, lambda rad=rad: s.bearbeitet(st, rad, 1))
    e = s.run()
    assert e["produziert"]["city"] == 1
    assert e["wip_ende"]["city"] == 1
    assert e["kosten"]["herstellkosten"] == 486


def test_nachschub_unterwegs_bei_schichtende_kostet_nichts() -> None:
    s = Grenzfall(1)
    st = s.stationen["S1"]
    st.bestand = 2
    s.nach(710, lambda: s.bestellen(st))
    e = s.run()
    assert e["auftraege_abgeschlossen"] == 0
    assert e["kosten"]["logistik"] == 0
    assert e["auslastung_stapler"] == pytest.approx(10 / 720)


def test_gleicher_seed_gleiche_ausgabe_und_keine_zweite_ausfuehrung() -> None:
    s = Simulation(42)
    assert s.run() == Simulation(42).run()
    with pytest.raises(RuntimeError):
        s.run()
