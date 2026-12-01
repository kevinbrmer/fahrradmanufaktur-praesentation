"""Strukturprüfung des erzeugten AnyLogic-Modells (ohne AnyLogic-Lauf).

Prüft den Modellgraphen unabhängig vom Generator: Routen aus den Verbindern, Zahlen aus
`daten.py`, Kommentare an jedem Block, nur Process Modeling Library, PLE-Grenzen und die
Gleichheit von Liefer- und Prüffassung.
"""
from __future__ import annotations

import re
from collections import defaultdict

import pytest
from lxml import etree as E

from gruppenprojekt.modell import bordmittel
from gruppenprojekt.modell import build_modell as bm
from gruppenprojekt.referenz.des import Parameter, d, v

PML = "com.anylogic.libraries.processmodeling"


@pytest.fixture(scope="module")
def baum() -> E._ElementTree:
    return bm.build()


def main_von(t: E._ElementTree) -> E._Element:
    return t.xpath("//ActiveObjectClass[Name='Main']")[0]


def bloecke(t: E._ElementTree) -> dict[str, E._Element]:
    return {e.findtext("Name"): e for e in main_von(t).findall("EmbeddedObjects/EmbeddedObject")}


def kanten(t: E._ElementTree) -> dict[str, list[str]]:
    """Gerichteter Graph aus den Verbindern. Richtung über die Portnamen (out* → in*)."""
    g: dict[str, list[str]] = defaultdict(list)
    for c in main_von(t).findall("Connectors/Connector"):
        a = (c.findtext("SourceEmbeddedObjectReference/ItemName"), c.findtext("SourceConnectableItemReference/ItemName"))
        b = (c.findtext("TargetEmbeddedObjectReference/ItemName"), c.findtext("TargetConnectableItemReference/ItemName"))
        (von, _), (nach, _) = (a, b) if a[1].startswith("out") else (b, a)
        g[von].append(nach)
    return g


def test_struktur_ohne_befund(baum: E._ElementTree) -> None:
    assert bm.structure(baum) == []


def test_jeder_block_ist_sichtbar_und_beschriftet(baum: E._ElementTree) -> None:
    for n, e in bloecke(baum).items():
        assert e.findtext("PresentationFlag") == "true", n
        assert e.findtext("ShowLabel") == "true", n


def test_nur_process_modeling_library_und_ple_grenzen(baum: E._ElementTree) -> None:
    b = bloecke(baum)
    assert {e.findtext("ActiveObjectClass/PackageName") for e in b.values()} == {PML}
    assert len(b) <= 200
    typen = {c.findtext("Name") for c in baum.xpath("//Model/ActiveObjectClasses/ActiveObjectClass")}
    assert typen == {"Main", "Fahrrad", "Mitarbeiter", "Gabelstapler", "Nachschubauftrag"}


def test_jeder_block_und_jeder_parameter_ist_kommentiert(baum: E._ElementTree) -> None:
    m = main_von(baum)
    for e in (list(m.findall("EmbeddedObjects/EmbeddedObject")) + list(m.findall("Variables/Variable"))
              + list(m.findall("Events/Event")) + list(m.findall("Functions/Function"))):
        assert len((e.findtext("Description") or "").strip()) >= 20, e.findtext("Name")


def test_routen_im_flussdiagramm_entsprechen_dem_datenblatt(baum: E._ElementTree) -> None:
    g = kanten(baum)
    b = bloecke(baum)
    klasse = {n: e.findtext("ActiveObjectClass/ClassName") for n, e in b.items()}
    for sku, quelle in (("city", "einsteuerungCity"), ("mtb", "einsteuerungMtb"), ("ebike", "einsteuerungEbike")):
        pfad: list[str] = []
        knoten = quelle
        schritte = 0
        while klasse[knoten] != "Sink":
            folge = g[knoten]
            if klasse[knoten] == "SelectOutput5":
                folge = [g[knoten][i] for i in range(len(folge))]
                ziel = {"city": "S3", "mtb": "S6", "ebike": "S9"}[sku]
                folge = [f for f in folge if f == f"warte{ziel}"]
            assert len(folge) == 1, (knoten, folge)
            knoten = folge[0]
            if klasse[knoten] == "Delay" and knoten.startswith("bearbeitung"):
                pfad.append(knoten.removeprefix("bearbeitung"))
            schritte += 1
            assert schritte < 200
        assert tuple(pfad) == d.ROUTEN[sku], sku
        assert knoten == "lager" + sku.capitalize()


def test_stationsmuster_warten_belegung_bearbeitung_freigabe_fahrt(baum: E._ElementTree) -> None:
    g = kanten(baum)
    b = bloecke(baum)
    for i, s in enumerate(d.STATIONEN):
        kette = [f"warte{s}", f"belegePerson{s}", f"bearbeitung{s}", f"gibPersonFrei{s}", f"fahrtNach{s}"]
        for a, b2 in zip(kette, kette[1:]):
            assert g[a] == [b2], (a, g[a])
        assert b[f"warte{s}"].findtext("ActiveObjectClass/ClassName") == "Wait"
        menge = b[f"belegePerson{s}"].xpath("Parameters/Parameter[Name='resourceQuantity']/Value/Code")[0].text
        assert menge == f"bedarf[{i}]"


# ------------------------------------------------------------------ Paket 4
def test_massnahmen_sind_parameter_mit_ist_als_standard(baum: E._ElementTree) -> None:
    par = {p.findtext("Name"): p.findtext("Properties/DefaultValue/Code")
           for p in main_von(baum).findall("Variables/Variable[@Class='Parameter']")}
    from gruppenprojekt.modell.szenarien import anylogic_werte
    from gruppenprojekt.referenz.des import Parameter
    assert {k: par[k] for k in anylogic_werte(Parameter())} == anylogic_werte(Parameter())


def test_voreinstellungen_im_java_code_entsprechen_den_szenarien(baum: E._ElementTree) -> None:
    from gruppenprojekt.modell.szenarien import NAMEN, voreinstellungen, zusatz_text
    code = bordmittel.java_gesamt(main_von(baum))
    vs = voreinstellungen()
    assert list(NAMEN) == list(vs) and list(vs)[0] == "ist"
    zeile = re.search(r"VORGABE_ZUSATZ = \{(.*?)\};", code).group(1)
    assert zeile == ", ".join(f'"{zusatz_text(p)}"' for p in vs.values())
    kosten = re.search(r"MASSNAHME_EUR = \{(.*?)\};", code).group(1)
    assert [float(x) for x in kosten.split(",")] == [float(d.MASSNAHMEN_EUR[k]) for k in
                                                    ("zusatzperson", "zweiter_arbeitsplatz", "zweite_kabine", "zweiter_stapler", "puffer_10")]


def test_mittlere_zeiten_der_regel_wie_in_der_referenz() -> None:
    for sku in d.SKUS:
        summe = sum(bm.mittel_auf_route(sku, s) for s in d.STATIONEN)
        assert summe == pytest.approx(d.mittlere_bearbeitungszeit(sku, s3_mittel=6, s6_mittel=8, s10_mittel=v.S10.mittel))


def test_startbildschirm_uebergibt_jeden_parameter_und_startet_nicht_von_selbst(baum: E._ElementTree) -> None:
    exp = baum.find(".//SimulationExperiment")
    assert exp.findtext("BypassInitialScreen") == "false"
    uebergeben = {p.findtext("ParameterName") for p in exp.findall("Parameters/Parameter")}
    assert uebergeben == set(bm.STARTFELDER)
    variablen = {x.findtext("Name") for x in exp.findall("Variables/Variable")}
    namen = {c.findtext("Name") for c in exp.iter("Control")}
    assert {"wahlVorgabe", "eingabePool", "wahlRegel", "eingabeZusatz", "wahlZweiter", "kastenKabine", "kastenStapler",
            "kastenPuffer", "eingabeStart", "startKnopf"} <= namen
    for c in exp.iter("Control"):
        link = c.findtext("ExtendedProperties/Link")
        assert link is None or link in variables_or(variablen), link
    knopf = [c for c in exp.iter("Control") if c.findtext("Name") == "startKnopf"][0]
    assert knopf.findtext("BasicProperties/ActionCode").strip() == "starten();"
    code = exp.findtext("AdditionalClassCode")
    assert "if (f != null) { meldung = f; return; }" in code and code.index("pruefeStart()") < code.index("run();")


def variables_or(menge: set[str]) -> set[str]:
    return menge


def test_vergleichsexperiment_nutzt_gemeinsame_startwerte(baum: E._ElementTree) -> None:
    pv = baum.xpath("//ParamVariationExperiment[Name='Massnahmenvergleich']")[0]
    from gruppenprojekt.modell.szenarien import NAMEN
    assert int(pv.findtext("NumberOfRuns")) == len(NAMEN) * bm.VERGLEICH_REPLIKATIONEN
    ids = {p.findtext("Id"): p.findtext("Name") for p in main_von(baum).findall("Variables/Variable[@Class='Parameter']")}
    expr = {ids[f.findtext("Id")]: f.findtext("Expression/Code") for f in pv.findall("FreeformParamValue")}
    assert expr["startwert"] == f"1L + index % {bm.VERGLEICH_REPLIKATIONEN}"
    assert expr["regel"] == f"Main.VORGABE_REGEL[index / {bm.VERGLEICH_REPLIKATIONEN}]"
    assert "db[s][r] - db[BEZUG[s]][r]" in pv.findtext("AdditionalClassCode")
    assert f"public static final int[] BEZUG = {{{', '.join(['0'] * len(bm.NAMEN))}}};" in pv.findtext("AdditionalClassCode")
    codes = [x.findtext("TextCode") for x in pv.iter("Text")]
    assert [f"spalte({k})" for k in range(4)] == [c for c in codes if c and c.startswith("spalte")]
    from scipy import stats
    assert bm.T_975 == pytest.approx(stats.t.ppf(0.975, bm.VERGLEICH_REPLIKATIONEN - 1))


def test_einzellauf_mit_szenario_geht_ueber_den_startbildschirm(baum: E._ElementTree) -> None:
    from gruppenprojekt.modell.szenarien import pruefszenarien
    t = bm.mit_einzellauf(baum, 7, szenario=pruefszenarien()["kombi"])
    exp = t.find(".//SimulationExperiment")
    init = {x.findtext("Name"): x.findtext("Properties/InitialValue/Code") for x in exp.findall("Variables/Variable")}
    assert init["eStart"] == '"7"' and init["eRegel"] == "3" and init["eZusatz"] == '"S8;S11"' and init["eZweiter"] == '"S9"'
    assert init["eKabine"] == init["eStapler"] == init["ePuffer"] == "true"
    texte = " ".join(x.findtext("Text") or "" for x in exp.iter("Text"))
    for k in ("zweite_kabine", "zweiter_stapler", "puffer_10"):
        assert bm.eur(k) in " ".join(c.findtext("ExtendedProperties/LabelText") or "" for c in exp.iter("Control")) + texte
    assert bm.structure(t) == []
    # Fachlogik unverändert
    assert main_von(t).findtext("AdditionalClassCode") == main_von(baum).findtext("AdditionalClassCode")


def test_wegezeiten_und_bearbeitungszeiten_aus_daten(baum: E._ElementTree) -> None:
    b = bloecke(baum)
    code = bordmittel.java_gesamt(main_von(baum))
    for s, st in d.STATIONEN.items():
        wert = b[f"fahrtNach{s}"].xpath("Parameters/Parameter[Name='delayTime']/Value")[0]
        assert float(wert.findtext("Code")) == st.wegezeit
        assert wert.findtext("Unit") == "MINUTE"
    erwartet = {s: st.zeit.anylogic() for s, st in d.STATIONEN.items() if st.zeit is not None}
    erwartet |= {s: z.anylogic() for s, z in v.FESTLEGUNG.items()}
    erwartet["S10"] = v.S10.anylogic
    for s, ausdruck in erwartet.items():
        i = list(d.STATIONEN).index(s)
        muster = rf"default: return {re.escape(ausdruck)};" if s in ("S3", "S6", "S10") else rf"case {i}: return {re.escape(ausdruck)};"
        assert re.search(muster, code), s
    for sku, z in d.LACKZEIT.items():
        assert z.anylogic() in code, sku


def test_startwerte_und_kostensaetze_im_modell(baum: E._ElementTree) -> None:
    code = bordmittel.java_gesamt(main_von(baum))
    param = {p.findtext("Name"): p.findtext("Properties/DefaultValue/Code") for p in main_von(baum).findall("Variables/Variable")}
    assert param["pool"] == str(d.POOL)
    assert (param["wipCity"], param["wipMtb"], param["wipEbike"]) == ("3", "3", "3")
    assert param["protokoll"] == "0"
    for name, wert in (("SCHICHT_MIN", d.SCHICHT_MIN), ("PUFFER_ZYKLEN", d.PUFFER_ZYKLEN),
                       ("BESTELLPUNKT_ZYKLEN", d.BESTELLPUNKT_ZYKLEN), ("ABSATZGRENZE", d.ABSATZGRENZE),
                       ("MASCHINE_EUR_H", d.MASCHINE_EUR_H), ("GEMEINKOSTENFAKTOR", d.GEMEINKOSTENFAKTOR),
                       ("PERSONAL_EUR_H", d.PERSONAL_EUR_H), ("LOGISTIK_EUR_AUFTRAG", d.LOGISTIK_EUR_AUFTRAG)):
        treffer = re.search(rf"\b{name} = ([0-9.]+);", code)
        assert treffer and float(treffer.group(1)) == float(wert), name
    assert "MATERIAL_EUR = {390.0, 510.0, 1125.0}" in code
    assert "PREIS = {800.0, 1200.0, 2000.0}" in code
    assert "MENGE = {1, 1, 1, 1, 1, 1, 1, 1, 1, 15, 0}" in code


STAPLER_SCHRITTE = ("fahrtZumZentrallager", "beladenZentrallager", "fahrtZurStation", "entladenStation",
                    "rueckfahrtParkplatz")


def test_stapler_zeiten_nach_folie_3(baum: E._ElementTree) -> None:
    """DB Folie 3: 5 Fahrt + 1 Beladen + 5 Fahrt + 1 Entladen + 5 Rückfahrt = 17 Minuten."""
    b = bloecke(baum)
    zeiten = [float(b[n].findtext("Parameters/Parameter[Name='delayTime']/Value/Code")) for n in STAPLER_SCHRITTE]
    assert zeiten == [5.0, 1.0, 5.0, 1.0, 5.0]
    assert sum(zeiten) == 17.0


def test_auffuellen_am_ende_des_entladens(baum: E._ElementTree) -> None:
    b = bloecke(baum)
    aufrufe = {n: b[n].findtext("Parameters/Parameter[Name='onExit']/Value/Code") or "" for n in STAPLER_SCHRITTE}
    assert [n for n, c in aufrufe.items() if "auffuellen(" in c] == ["entladenStation"]


def kanonisch(t: E._ElementTree) -> list[bytes]:
    return [E.tostring(c, method="c14n") for c in t.xpath("//Model/ActiveObjectClasses/ActiveObjectClass")]


def test_pruef_fassungen_haben_identische_fachlogik(baum: E._ElementTree) -> None:
    for fassung in (bm.mit_replikationen(baum, 1, 5), bm.mit_einzellauf(baum, 7, protokoll=True)):
        assert kanonisch(fassung) == kanonisch(baum)
        assert bm.structure(fassung) == []


def test_mutante_wip4_unterscheidet_sich_nur_in_den_wip_startwerten(baum: E._ElementTree) -> None:
    mut = bm.build(wip_default=4)
    alt, neu = kanonisch(baum), kanonisch(mut)
    assert alt != neu
    diff = [i for i, (a, b) in enumerate(zip(alt, neu)) if a != b]
    assert len(diff) == 1
    param = {p.findtext("Name"): p.findtext("Properties/DefaultValue/Code") for p in main_von(mut).findall("Variables/Variable")}
    assert (param["wipCity"], param["wipMtb"], param["wipEbike"]) == ("4", "4", "4")


def test_kaputte_fassung_enthaelt_genau_einen_syntaxfehler(baum: E._ElementTree) -> None:
    kaputt = bm.kaputt(baum)
    assert "int kompilierFehler = ;" in main_von(kaputt).findtext("AdditionalClassCode")
    assert "int kompilierFehler = ;" not in main_von(baum).findtext("AdditionalClassCode")


def test_startwert_wird_vor_dem_setzen_gemischt(baum: E._ElementTree) -> None:
    """java.util.Random liefert bei Startwerten 1, 2, 3 … fast gleiche erste Zahlen (Befund 17.11.2026)."""
    start = main_von(baum).findtext("StartupCode")
    assert start.index("setSeed(mischeStartwert(startwert))") < start.index("startSchicht()")
    assert "public static long mischeStartwert(long s)" in bordmittel.java_gesamt(main_von(baum))
    pv = bm.mit_replikationen(baum, 1, 5).find(".//ParamVariationExperiment")
    assert "setSeed" not in E.tostring(pv).decode()


def test_mischung_entspricht_splitmix64() -> None:
    # Referenzwerte von SplitMix64 (Steele, Lea, Flood 2014) für Zustand 0 → erster Ausgabewert
    assert bm.splitmix64(0) == 0xE220A8397B1DCDAF
    werte = [bm.splitmix64(s) for s in range(1, 401)]
    assert len(set(werte)) == 400


def test_strukturpruefung_findet_doppelten_klassencode(baum: E._ElementTree) -> None:
    import copy
    t = copy.deepcopy(baum)
    exp = t.find(".//SimulationExperiment")
    exp.find("Name").addnext(E.Element("AdditionalClassCode"))
    assert any("AdditionalClassCode mehrfach" in x for x in bm.structure(t))


def test_einzellauf_behaelt_startbildschirm_code(baum: E._ElementTree) -> None:
    exp = bm.mit_einzellauf(baum, 1).find(".//SimulationExperiment")
    code = exp.findtext("AdditionalClassCode")
    assert "public void starten()" in code and "onEngineFinished" in code


def offene_literale(code: str) -> list[str]:
    """Codezeilen mit ungerader Zahl Anführungszeichen (nach Entfernen von Escapes und Zeichenliteralen)."""
    treffer = []
    for zeile in code.splitlines():
        rein = re.sub(r"\\.", "", zeile)
        rein = re.sub(r"'.'", "", rein)
        if rein.count('"') % 2:
            treffer.append(zeile)
    return treffer


def test_kein_java_stringliteral_ueber_zeilenende(baum: E._ElementTree) -> None:
    alle = [el.text or "" for el in baum.iter("AdditionalClassCode", "StartupCode", "ActionCode", "TextCode", "Code")]
    assert [z for c in alle for z in offene_literale(c)] == []
    richtig = r'    b.append("\n").append(1);'
    assert offene_literale(richtig) == []
    assert offene_literale(richtig.replace("\\n", "\n")) != []  # Fehler aus v009: echter Zeilenumbruch im Literal


def test_personalvergleich_variiert_nur_den_pool(baum: E._ElementTree) -> None:
    from gruppenprojekt.modell.szenarien import anylogic_werte
    from gruppenprojekt.referenz.des import Parameter
    pv = baum.xpath("//ParamVariationExperiment[Name='Personalvergleich']")[0]
    n = bm.VERGLEICH_REPLIKATIONEN
    assert int(pv.findtext("NumberOfRuns")) == len(bm.PERSONAL_POOLS) * n
    ids = {p.findtext("Id"): p.findtext("Name") for p in main_von(baum).findall("Variables/Variable[@Class='Parameter']")}
    expr = {ids[f.findtext("Id")]: f.findtext("Expression/Code") for f in pv.findall("FreeformParamValue")}
    ist = anylogic_werte(Parameter())
    assert {k: expr[k] for k in ist if k != "pool"} == {k: w for k, w in ist.items() if k != "pool"}
    pools = [eval(expr["pool"].replace("/", "//"), {"index": i}) for i in range(len(bm.PERSONAL_POOLS) * n)]
    assert sorted(set(pools)) == list(bm.PERSONAL_POOLS) and all(pools.count(k) == n for k in bm.PERSONAL_POOLS)
    code = pv.findtext("AdditionalClassCode")
    i = bm.PERSONAL_POOLS.index(d.POOL)
    assert f"BEZUG = {{{', '.join([str(i)] * len(bm.PERSONAL_POOLS))}}};" in code and '"6 Personen"' in code


def test_sensitivitaetsparameter_mit_ist_standard(baum: E._ElementTree) -> None:
    par = {p.findtext("Name"): p for p in main_von(baum).findall("Variables/Variable[@Class='Parameter']")}
    soll = {"materialfaktor": ("double", "1.0"), "lackfaktor": ("double", "1.0"),
            "s3s6": ("String", '"dreieck"'), "s10": ("String", '"gamma"')}
    for name, (typ, wert) in soll.items():
        assert par[name].findtext("Properties/Type") == typ and par[name].findtext("Properties/DefaultValue/Code") == wert
    code = bordmittel.java_gesamt(main_von(baum))
    assert "MATERIAL_EUR[k] * materialfaktor" in code
    assert "pruefeSensitivitaet(materialfaktor, lackfaktor, s3s6, s10)" in code
    assert bm.KOPFZEILE_ENDE == ",materialfaktor,lackfaktor,s3_s6,s10" and bm.KOPFZEILE_ENDE in code


def test_zeitziehung_je_verteilung(baum: E._ElementTree) -> None:
    code = bordmittel.java_gesamt(main_von(baum))
    zieh = code[code.index("public double ziehBearbeitungszeit"):code.index("public static long mischeStartwert")]
    for teil in ('case "konstant": return 6.0', f'case "gleichverteilt": return uniform({0.8 * 6.0!r}, {1.2 * 6.0!r})',
                 'case "erlang2": return gamma(2.0, 3.0, 0.0)', 'case "exponentiell": return exponential(1.0 / 6.0)',
                 'case "konstant": return 8.0', "S10_MESSREIHE[uniform_discr(0, S10_MESSREIHE.length - 1)]",
                 ") * lackfaktor"):
        assert teil in zieh, teil
    assert f"S10_MESSREIHE = {bm.java_liste([float(x) for x in d.S10_MESSREIHE])}" in code


def java_arrays(code: str) -> dict[str, list[str]]:
    """Statische Felder `P_<name> = {…};` als Liste der Java-Ausdrücke (Strings enthalten keine Kommas)."""
    return {m.group(1): [x.strip() for x in m.group(2).split(",")]
            for m in re.finditer(r"public static final \w+\[\] (P_\w+|BEZUG) = \{(.*?)\};", code)}


@pytest.mark.parametrize("name", ["Sollkonzept", "Sensitivitaet"])
def test_paket5_experimente_zeilenweise_wie_szenarien(baum: E._ElementTree, name: str) -> None:
    from gruppenprojekt.modell import szenarien as sz
    zeilen = sz.sollkonzept_zeilen() if name == "Sollkonzept" else sz.sensitivitaet_zeilen()
    pv = baum.xpath(f"//ParamVariationExperiment[Name='{name}']")[0]
    n = bm.VERGLEICH_REPLIKATIONEN
    assert int(pv.findtext("NumberOfRuns")) == len(zeilen) * n
    ids = {p.findtext("Id"): p.findtext("Name") for p in main_von(baum).findall("Variables/Variable[@Class='Parameter']")}
    expr = {ids[f.findtext("Id")]: f.findtext("Expression/Code") for f in pv.findall("FreeformParamValue")}
    code = pv.findtext("AdditionalClassCode")
    arr = java_arrays(code)
    for pname, w in sz.anylogic_werte(Parameter()).items():
        assert expr[pname] == f"P_{pname}[index / {n}]"
        assert arr[f"P_{pname}"] == [sz.anylogic_werte(p)[pname] for _, _, p, _ in zeilen], pname
    keys = [z[0] for z in zeilen]
    assert arr["BEZUG"] == [str(keys.index(z[3])) for z in zeilen]
    assert expr["startwert"] == f"1L + index % {n}" and expr["protokoll"] == "0"
    assert "db[s][r] - db[BEZUG[s]][r]" in code


@pytest.mark.parametrize("name", ["Massnahmenvergleich", "Personalvergleich", "Sollkonzept", "Sensitivitaet"])
def test_tabellenkopf_und_hinweis_lesbar(baum: E._ElementTree, name: str) -> None:
    pv = baum.xpath(f"//ParamVariationExperiment[Name='{name}']")[0]
    code = pv.findtext("AdditionalClassCode")
    kopf = code[code.index("public String spalte"):code.index("for (int s = 0")]
    assert "%%" not in kopf.replace("%%,.0f", "")  # String.format-Muster bleiben, Text im Kopf nicht
    assert "95 % Konfidenz" in kopf
    hinweis = pv.xpath(".//Text[Name='hinweisVergleich']/Text")[0].text
    assert len(hinweis) <= 160, hinweis
    zeilen = int(pv.findtext("NumberOfRuns")) // bm.VERGLEICH_REPLIKATIONEN
    y_hinweis = float(pv.xpath(".//Text[Name='hinweisVergleich']/Y")[0].text)
    assert y_hinweis >= 60 + 15 * (zeilen + 1) + 30


KI_HINWEIS = re.compile(r"KI-gestützt|KI-Dokumentation|Hermes|Claude|Anthropic|OpenAI|GPT|\bKI\b|künstliche Intelligenz", re.I)


def test_modell_enthaelt_keinen_ki_hinweis(baum: E._ElementTree) -> None:
    """Lieferstand ohne jeden Hinweis auf KI-Erstellung (Kennzeichnung folgt später manuell)."""
    text = E.tostring(baum, encoding="unicode")
    treffer = sorted({text[max(0, m.start() - 40):m.end() + 40] for m in KI_HINWEIS.finditer(text)})
    assert not treffer, treffer


UMGEBUNG = re.compile(r"getenv|ANYLOGIC_|pruefZeile|pruefFehler|PRUEF_ANZAHL|VPS|Server|Xvfb|/home/|/tmp/|/mnt/", re.I)


def test_lieferung_ohne_pruefcode_und_umgebungshinweis(baum: E._ElementTree) -> None:
    """Die abgegebene Datei verrät nichts über die Prüfumgebung. Der Prüfcode steckt nur in der Prüffassung."""
    text = E.tostring(bm.fuer_lieferung(baum), encoding="unicode")
    treffer = sorted({text[max(0, m.start() - 50):m.end() + 30] for m in UMGEBUNG.finditer(text)})
    assert not treffer, treffer
    assert not KI_HINWEIS.search(text)


def test_lieferung_unterscheidet_sich_nur_im_pruefcode(baum: E._ElementTree) -> None:
    lief = bm.fuer_lieferung(baum)
    assert "pruefZeile" in E.tostring(baum, encoding="unicode")  # Prüffassung unverändert
    for pv in lief.xpath("//ParamVariationExperiment"):
        assert pv.findtext("AfterSimulationRunCode") == "sammle(root, root.laufIndex);"
        assert "public String spalte" in pv.findtext("AdditionalClassCode")
        assert pv.find("InitialSetupCode") is None
    # Alles außerhalb der Experimente ist identisch
    for a, b in zip(baum.xpath("//ActiveObjectClass"), lief.xpath("//ActiveObjectClass")):
        assert E.tostring(a) == E.tostring(b)


PROJEKTSPUR = re.compile(r"Paket \d|\w+\.py\b|Prüfszenari|Mutante|Zwillingslauf|Python"
                         r"|(?<![\w.])(?:U0\d|N0\d|E\d|K\d)\b|Kevin|Brammer|unserem Rechner|unseres Laufs|unserer Ablauf")


def test_lieferung_ohne_projekt_und_werkzeugspuren(baum: E._ElementTree) -> None:
    """Keine Hinweise auf Arbeitspakete, Erzeugerskripte oder Referenzrechnung in der Abgabedatei."""
    text = E.tostring(bm.fuer_lieferung(baum), encoding="unicode")
    treffer = sorted({text[max(0, m.start() - 50):m.end() + 30] for m in PROJEKTSPUR.finditer(text)})
    assert not treffer, treffer


MOJIBAKE = re.compile("Ã[\u0080-\u00bf]|Â[\u0080-\u00bf]|\ufffd|\\\\u00[c-f][0-9a-f]", re.I)


def test_lieferung_umlaute_unbeschaedigt(tmp_path) -> None:
    """Die Datei ist UTF-8 mit Kopfzeile, Umlaute stehen als echte Zeichen ohne Doppelkodierung."""
    pfad = bm.schreibe(bm.fuer_lieferung(bm.build()), tmp_path / "lieferung")
    roh = pfad.read_bytes()
    assert roh.startswith(b"<?xml version='1.0' encoding='UTF-8'?>")
    text = roh.decode("utf-8")
    assert not MOJIBAKE.search(text), MOJIBAKE.findall(text)[:5]
    for wort in ("Bearbeitungszeit", "Größe", "Fahrräder", "Gleichstand", "für", "Maßnahmen", "Einzeländerung"):
        assert wort in text, wort
