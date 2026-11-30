"""Kombinationssuche als eigenes Experiment im Modell (U04).

Ob Java und Python dieselben Kombinationen wählen (Top 25, Empfehlung, Nachbarn), prüft suche_auswerten.auswerten()
am echten AnyLogic-Lauf Zeile für Zeile. Hier wird der Aufbau des Experiments geprüft.
"""
from __future__ import annotations

import re

import pytest
from lxml import etree as E

from gruppenprojekt.modell import build_modell as bm
from gruppenprojekt.modell import szenarien as sz
from gruppenprojekt.referenz import szenariosuche as su
from gruppenprojekt.referenz.des import Parameter

@pytest.fixture(scope="module")
def baum() -> E._ElementTree:
    return bm.build()   # gespeichertes Suchergebnis aus conftest.GESPEICHERT_TEST


def suche(t: E._ElementTree) -> E._Element:
    (pv,) = t.xpath("//Experiments/ParamVariationExperiment[Name='Kombinationssuche']")
    return pv


def zahl(code: str, name: str) -> int:
    return int(re.search(rf"\b{name} = (\d+)", code).group(1))


def liste(code: str, name: str) -> str:
    return re.search(rf"\b{name} = \{{(.*?)\}};", code).group(1)


def test_eigenes_experiment_neben_den_bisherigen(baum: E._ElementTree) -> None:
    namen = [e.findtext("Name") for e in baum.xpath("//Experiments/*")]
    assert namen == ["Simulation", "Massnahmenvergleich", "Personalvergleich", "Sollkonzept", "Sensitivitaet",
                     "Kombinationssuche"]


def test_raster_zaehlwerk_trifft_jede_kombination_der_python_suche(baum: E._ElementTree) -> None:
    """Die Java-Zerlegung der Kombinationsnummer, nachgebildet in Python, ergibt genau das Raster der Vorauswahl."""
    code = suche(baum).findtext("AdditionalClassCode")
    stellen = [int(x) for x in liste(code, "STELLEN").split(",")]
    pools = [int(x) for x in liste(code, "POOLS").split(",")]
    wips = [int(x) for x in liste(code, "WIPS").split(",")]
    regeln = re.findall(r'"(\w+)"', liste(code, "REGELN"))

    def stelle(kombi: int, k: int) -> int:
        teiler = 1
        for s in stellen[k + 1:]:
            teiler *= s
        return (kombi // teiler) % stellen[k]

    nachbau = [Parameter(prioritaet=regeln[stelle(i, 0)], pool=pools[stelle(i, 1)],
                         zusatzpersonen=frozenset({"S11"}) if stelle(i, 2) else frozenset(),
                         zweite_kabine=stelle(i, 3) == 1, zweiter_stapler=stelle(i, 4) == 1, puffer_10=stelle(i, 5) == 1,
                         wip=(wips[stelle(i, 6)], wips[stelle(i, 7)], wips[stelle(i, 8)]))
               for i in range(zahl(code, "KOMBINATIONEN"))]
    assert nachbau == su.raster() and nachbau[zahl(code, "IST")] == Parameter()


def test_drei_stufen_mit_getrennten_startwerten(baum: E._ElementTree) -> None:
    pv = suche(baum)
    code = pv.findtext("AdditionalClassCode")
    n = {k: zahl(code, k) for k in ("N1", "START1", "N2", "START2", "N3", "START3", "TOP", "MAX_NACHBARN")}
    assert (n["START1"], n["N1"]) == (su.RASTER_SEEDS.start, len(su.RASTER_SEEDS))
    assert (n["START2"], n["N2"]) == (su.BEWERTUNG_SEEDS.start, len(su.BEWERTUNG_SEEDS))
    assert (n["START3"], n["N3"]) == (su.NACHBAR_SEEDS.start, len(su.NACHBAR_SEEDS))
    assert n["TOP"] == su.TOP and n["MAX_NACHBARN"] >= len(su.nachbarn(sz.EMPFEHLUNG))
    laeufe = len(su.raster()) * n["N1"] + (n["TOP"] + 1) * n["N2"] + (n["MAX_NACHBARN"] + 1) * n["N3"]
    assert int(pv.findtext("NumberOfRuns")) == laeufe


def test_nachbarn_mit_denselben_grenzen_und_texten_wie_python() -> None:
    rumpf = bm.SUCHCODE[bm.SUCHCODE.index("nachbarn(int[] k)"):bm.SUCHCODE.index("private static Object[] neu")]
    for stueck in ('"Regel "', '"Pool "', '" Zusatzperson "', '"zweiter Arbeitsplatz "', '"zweiter Arbeitsplatz keiner"',
                   '"mit zweiter Kabine"', '"mit zweitem Stapler"', '"mit Puffer 10"', '"WIP "', "w >= 3 && w <= 6",
                   "i < 10", "p >= 1"):
        assert stueck in rumpf, stueck
    texte = [sz.aenderung(sz.EMPFEHLUNG, p) for p in su.nachbarn(sz.EMPFEHLUNG)]
    assert texte[:5] == ["Regel FIFO", "Regel kürzeste", "Regel DB/Lackminute", "Pool 6", "Pool 8"]


def test_warnung_gespeichertes_ergebnis_und_startbildschirm(baum: E._ElementTree) -> None:
    pv = suche(baum)
    warnung = next(t for t in (x.findtext("Text") or "" for x in pv.iter("Text")) if t.startswith("Achtung"))
    assert "rund 3,1 Stunden" in warnung and "gespeicherte Ergebnis" in warnung
    assert "ACHTUNG" in pv.findtext("Description")
    code = pv.findtext("AdditionalClassCode")
    assert 'G_DATUM = "01.12.2026"' in code and '"Fazit drei"' in code and '{"1", "Pool 7 · Absatzgrenze", "32.544"}' in code
    start = E.tostring(baum.find(".//SimulationExperiment"), encoding="unicode")
    assert "„Kombinationssuche“" in start


def test_lieferfassung_ohne_pruefcode(baum: E._ElementTree) -> None:
    code = suche(bm.fuer_lieferung(baum)).findtext("AdditionalClassCode")
    assert "PRUEF_ANZAHL" not in code and "G_TAB1" in code
