"""Bereiche #4, #5, #7, #8, #9, #11: Klassencode als Editorelemente, WIP über RestrictedArea."""
from __future__ import annotations

import re

import pytest
from lxml import etree as E

from gruppenprojekt.modell import bordmittel as bmi
from gruppenprojekt.modell import build_modell as bm


@pytest.fixture(scope="module")
def baum() -> E._ElementTree:
    return bm.build()


def main_von(t: E._ElementTree) -> E._Element:
    return t.xpath("//ActiveObjectClass[Name='Main']")[0]


def test_zerlegen_verliert_kein_zeichen() -> None:
    code = ("// ---------- Kopf ----------\n/** Doku */\npublic static final int[] A = {1, 2};  // R1\n"
            "public void f(int x) {\n  if (x > 0) { g(\"}\"); }\n}\npublic double a, b;\n")
    gl = bmi.zerlege(code)
    assert [(g.art, g.namen) for g in gl] == [("rest", []), ("feld", ["A"]), ("methode", ["f"]), ("feld", ["a", "b"])]
    assert gl[1].kommentar == "/** Doku */\n// R1"
    rest = "".join(g.text if g.art == "rest" else g.kommentar + g.text for g in gl)
    assert sorted(re.sub(r"\s", "", rest)) == sorted(re.sub(r"\s", "", code))


def test_jedes_element_der_bereiche_steht_im_editor_und_nicht_mehr_im_klassencode(baum: E._ElementTree) -> None:
    m = main_von(baum)
    variablen = {v.findtext("Name") for v in m.findall("Variables/Variable")}
    funktionen = {f.findtext("Name") for f in m.findall("Functions/Function")}
    rest = bmi.zerlege(m.findtext("AdditionalClassCode"))
    im_code = {n for g in rest for n in g.namen}
    for b in bmi.BEREICHE:
        for n in b.namen:
            assert n in variablen | funktionen, n
            assert n not in im_code, n


def test_warteschlangen_sind_collections(baum: E._ElementTree) -> None:
    m = main_von(baum)
    for n, el in bmi.COLLECTIONS.items():
        v = m.xpath("Variables/Variable[@Class='CollectionVariable'][Name=$n]", n=n)[0]
        assert v.findtext("Properties/CollectionClass") == "LinkedList"
        assert v.findtext("Properties/ElementClass") == el


def test_wip_ueber_restricted_area_je_typ(baum: E._ElementTree) -> None:
    m = main_von(baum)
    eos = {e.findtext("Name"): e for e in m.findall("EmbeddedObjects/EmbeddedObject")}
    for k in ("City", "Mtb", "Ebike"):
        start, ende = eos["wipBereich" + k], eos["wipEnde" + k]
        assert start.findtext("ActiveObjectClass/ClassName") == "RestrictedAreaStart"
        assert start.xpath("Parameters/Parameter[Name='capacity']/Value/Code/text()") == ["wip" + k]
        assert ende.xpath("Parameters/Parameter[Name='restrictedAreaStart']/Value/Code/text()") == ["wipBereich" + k]
    code = bmi.java_gesamt(m)
    assert "public int[] wip " not in code and "wip[" not in code
    assert "wipBereich(k).entitiesInside()" in code


def test_parameter_mit_auswahl_im_editor(baum: E._ElementTree) -> None:
    par = {p.findtext("Name"): p for p in main_von(baum).findall("Variables/Variable[@Class='Parameter']")}
    regel = par["regel"].find("Properties/ParameterEditor")
    assert regel.findtext("EditorContolType") == "RADIO_BUTTONS"
    werte = [x.findtext("Value/Code") for x in regel.findall("PredefParamValue")]
    assert werte == ['"fifo"', '"kuerzeste"', '"db_lackminute"', '"absatz"']
    assert par["zweiteKabine"].findtext("Properties/ParameterEditor/EditorContolType") == "CHECK_BOX"
    wip = par["wipCity"].find("Properties/ParameterEditor")
    assert (wip.findtext("EditorContolType"), wip.findtext("MinSliderValue"), wip.findtext("MaxSliderValue")) == ("SLIDER", "3", "6")
    zweiter = [x.findtext("Value/Code") for x in par["zweiterArbeitsplatz"].findall("Properties/ParameterEditor/PredefParamValue")]
    assert zweiter[0] == '""' and '"S11"' not in zweiter and len(zweiter) == 11


def test_auswahlwerte_entsprechen_den_gueltigen_werten_im_modell(baum: E._ElementTree) -> None:
    code = bmi.java_gesamt(main_von(baum))
    for param, konst in (("regel", "REGELN"), ("s3s6", "S3S6_VERTEILUNGEN"), ("s10", "S10_VERTEILUNGEN")):
        gueltig = re.search(rf"{konst} = \{{(.*?)\}};", code).group(1).split(", ")
        assert [c for _, c in bm.EDITOR[param][1]] == gueltig, param


def test_klassencode_enthaelt_nur_noch_pruefung_und_halle(baum: E._ElementTree) -> None:
    code = main_von(baum).findtext("AdditionalClassCode")
    abschnitte = re.findall(r"^// -{5,} (.*?) -{5,}$", code, re.M)
    assert abschnitte == ["Ereignisprotokoll zur Kontrolle (nur wenn Parameter protokoll = 1)",
                          "Ergebniszeile für die Experimente (nur Ausgabe, ändert am Ablauf nichts)",
                          "Halle (nur Animation, keine Fachlogik)"]
    for n in ("anfordern", "personalVerteilen", "waehleLack", "beginnen", "ziehBearbeitungszeit", "schichtAbschliessen"):
        assert not re.search(rf"public \S+ {n}\(", code), n


def test_bearbeitungsbloecke_nennen_herkunft_der_zeit(baum: E._ElementTree) -> None:
    for s in range(1, 12):
        block = main_von(baum).xpath(f"EmbeddedObjects/EmbeddedObject[Name='bearbeitungS{s}']")[0]
        text = block.findtext("Description")
        assert "ziehBearbeitungszeit()" in text and "beginnen()" in text, s
