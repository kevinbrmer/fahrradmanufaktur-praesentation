"""Baut das Ist-Modell der Fahrradmanufaktur Müller GmbH als native AnyLogic-Datei (Paket 3).

Alle Zahlen stammen aus `eingangsdaten/daten.py` und
`eingangsdaten/verteilungen.py`. Regeln: `quellen/regelkatalog.md`, Annahmen A1–A12.

Strukturvorlagen sind Herstellerbeispiele der installierten AnyLogic PLE 8.9.10 (nur gelesen):
Bank Office Phase 4 (Modellgerüst, Source, Sink, ResourcePool), Palletizing (Queue, Hold,
Parameter, Ereignis), Activity Based Costing (Seize, Release), Beer Distribution (Delay),
Job Shop (SelectOutput5), Convey (Text, Rechteck), Write Experiment Parameters (Parameter-
Variation), Restaurant-Lösungsmodell der Übung (Agentenvariable).

Entscheidungen: E1 nur Process Modeling Library, E2 flaches Flussdiagramm in vier Bereichen,
E3 fünf Agententypen. Schienenfahrten sind in Paket 3 feste Verzögerungen (Delay). Paket 6
ersetzt sie für die 3D-Ansicht und muss dabei bei gleichem Startwert dieselben Zahlen liefern.

Aufruf vom Projektverzeichnis:
    python3 -m gruppenprojekt.modell.build_modell <neuer-ordner> [fall ...]
Fälle: lieferung (immer), pv:<startwert>:<anzahl>[:<szenario>], pvprot:<startwert>:<anzahl>[:<szenario>],
einzel:<startwert>[:<szenario>], mutante-wip4:<startwert>:<anzahl>, kaputt.
Szenarien: modell/szenarien.py (Voreinstellungen und Prüfkombinationen). Das Experiment
Massnahmenvergleich der Prüffassung (audit/pruef) startet selbst, wenn ANYLOGIC_RESULT_PATH gesetzt ist.
Die Lieferung entsteht daraus mit `fuer_lieferung` ohne jeden Prüfcode.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

from lxml import etree as E

from gruppenprojekt.modell.notizen import alle_notizen
from gruppenprojekt.modell.szenarien import (NAMEN, REGEL_KURZ, anylogic_werte, gespeichertes_suchergebnis,
                                             pruefszenarien, sensitivitaet_zeilen, sollkonzept_zeilen, voreinstellungen,
                                             zusatz_text)
from gruppenprojekt.referenz.des import Parameter, d, v

HIER: Path = Path(__file__).resolve().parent
PROJEKT: Path = HIER.parents[1]
SPIKE: Path = PROJEKT / "spikes/anylogic-ple"
PLUGINS: Path = SPIKE / "runtime-8.9.10/anylogic/plugins"
EX: Path = next(PLUGINS.glob("com.anylogic.examples_*"))
BANK: Path = EX / "basicmodels/Bank Office - Phase 4/Bank Office - Phase 4.alp"
PALLET: Path = EX / "models/Palletizing System with AGV Transportation/Palletizing System with AGV Transportation.alp"
ABC: Path = EX / "models/Activity Based Costing Analysis/Activity Based Costing Analysis.alp"
BEER: Path = EX / "models/Beer Distribution Game/Beer Distribution Game.alp"
JOBSHOP: Path = EX / "models/Job Shop/Job Shop.alp"
CONVEY: Path = EX / "basicmodels/Convey/Convey.alp"
PV_VORLAGE: Path = EX / "basicmodels/Write Experiment Parameters to New File/Write Experiment Parameters to New File.alp"
KITCHEN: Path = EX / "basicmodels/AnyKitchen/AnyKitchen.alp"
INTERAKTIV: Path = EX / "basicmodels/Basic Functionality (Interactive)/Basic Functionality (Interactive).alp"
NETZ: Path = EX / "basicmodels/Agent Network and Layouts Demo/Agent Network and Layouts Demo.alp"
RESTAURANT: Path = SPIKE / "restaurant/quelle/zip1/loesung/Restaurant - Lösungsmodell/Restaurant.alp"
VORLAGEN: tuple[Path, ...] = (BANK, PALLET, ABC, BEER, JOBSHOP, CONVEY, PV_VORLAGE, RESTAURANT, KITCHEN, INTERAKTIV, NETZ)

# Maßnahmenvergleich im Modell: Replikationen je Voreinstellung, gemeinsame Startwerte 1..N für alle
VERGLEICH_REPLIKATIONEN: int = 30
PERSONAL_POOLS: tuple[int, ...] = (2, 3, 4, 5, 6, 7, 8)  # Personal-Sweetspot, sonst Ist-Einstellungen
KOPFZEILE_ENDE: str = ",materialfaktor,lackfaktor,s3_s6,s10"  # Sensitivitätsspalten (Paket 5)
IST_SENSITIVITAET: dict[str, str] = {"materialfaktor": "1.0", "lackfaktor": "1.0", "s3s6": '"dreieck"', "s10": '"gamma"'}
T_975: float = 2.045229642132703  # t-Quantil 97,5 % bei 29 Freiheitsgraden (scipy.stats.t.ppf(0.975, 29))
T_975_99: float = 1.9842169515864174  # t-Quantil 97,5 % bei 99 Freiheitsgraden (Suche Stufe 2 und 3)
SUCHE_MAX_NACHBARN: int = 36  # Höchstzahl Einzeländerungen einer Rasterkombination (3 + 2 + 11 + 10 + 3 + 6 + 1 Reserve)

PKG: str = "fahrradmanufaktur"
PML: str = "com.anylogic.libraries.processmodeling"
MODELLNAME: str = "Fahrradmanufaktur"
ID_BASIS: int = 1954000000000
NEXT_ID: int = ID_BASIS
# Elemente, deren <Id> auf ein anderes Element verweist statt selbst eines zu definieren
ID_VERWEISE: frozenset[str] = frozenset({"FreeformParamValue", "RangeVariationParamValue"})

STATIONEN: list[str] = list(d.STATIONEN)
SKU_KLASSE: dict[str, str] = {"city": "City", "mtb": "Mtb", "ebike": "Ebike"}

# Portlagen relativ zur Blockposition, ausgezählt an allen Verbindern der Herstellerbeispiele
PORT: dict[str, dict[str, tuple[int, int]]] = {
    "Source": {"out": (30, 10)}, "Sink": {"in": (0, 10)},
    "Queue": {"in": (0, 20), "out": (40, 20)}, "Seize": {"in": (0, 20), "out": (40, 20)},
    "Delay": {"in": (0, 20), "out": (40, 20)}, "Release": {"in": (0, 20), "out": (40, 20)},
    "Hold": {"in": (0, 10), "out": (20, 10)}, "Wait": {"in": (0, 20), "out": (40, 20)},
    "SelectOutput5": {"in": (10, 10), "out1": (30, 10), "out2": (30, 30), "out3": (30, 50)},
    "RestrictedAreaStart": {"in": (0, 20), "out": (20, 20)}, "RestrictedAreaEnd": {"in": (0, 20), "out": (20, 20)},
}
SCHRITT: int = 85  # Abstand der fünf Bausteine einer Station im Flussdiagramm (Modell-v017)
BLOCKHOEHE: dict[str, int] = {"Hold": 20, "Source": 20, "Sink": 20, "SelectOutput5": 60}
BREITE: dict[str, int] = {"Source": 30, "Sink": 20, "Queue": 40, "Wait": 40, "Seize": 40, "Delay": 40, "Release": 40, "Hold": 20,
                          "SelectOutput5": 30, "RestrictedAreaStart": 20, "RestrictedAreaEnd": 20}


def splitmix64(s: int) -> int:
    """Python-Gegenstück zu `mischeStartwert` im Modell (Ergebnis ohne Vorzeichen)."""
    m = (1 << 64) - 1
    z = (s + 0x9E3779B97F4A7C15) & m
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & m
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & m
    return z ^ (z >> 31)


def uid() -> str:
    global NEXT_ID
    NEXT_ID += 1
    return str(NEXT_ID)


def ids_ab(t: E._ElementTree) -> None:
    """Zähler hinter die höchste vorhandene ID setzen: Prüffassungen erhalten neue, kollisionsfreie IDs."""
    global NEXT_ID
    NEXT_ID = max(int(x) for x in t.xpath("//Id/text()") if x.strip().isdigit())


def parse(pfad: Path) -> E._ElementTree:
    return E.parse(str(pfad), E.XMLParser(strip_cdata=False, huge_tree=True))


def settext(knoten: E._Element, pfad: str, wert: str) -> None:
    kind = knoten.find(pfad)
    if kind is None:
        eltern = knoten
        for teil in pfad.split("/"):
            nxt = eltern.find(teil)
            eltern = nxt if nxt is not None else E.SubElement(eltern, teil)
        kind = eltern
    kind.text = E.CDATA(wert)


def clone(knoten: E._Element) -> E._Element:
    ergebnis = copy.deepcopy(knoten)
    for el in ergebnis.iter("Id"):
        el.text = uid()
    return ergebnis


def param(obj: E._Element, name: str, code: str | None, unit: tuple[str, str] | None = None) -> None:
    gefunden = obj.xpath("Parameters/Parameter[Name=$n]", n=name)
    if not gefunden:
        raise ValueError(f"{obj.findtext('Name')}: unbekannter Parameter {name}")
    p = gefunden[0]
    for alt in list(p):
        if alt.tag != "Name":
            p.remove(alt)
    if code is None:
        return
    wert = E.SubElement(p, "Value", Class="CodeUnitValue" if unit else "CodeValue")
    settext(wert, "Code", code)
    if unit:
        u = E.SubElement(wert, "Unit", Class=unit[0])
        u.text = E.CDATA(unit[1])


def clear_params(block: E._Element, keep: tuple[str, ...] = ()) -> None:
    for p in block.findall("Parameters/Parameter"):
        if p.findtext("Name") in keep:
            continue
        for alt in list(p):
            if alt.tag != "Name":
                p.remove(alt)


def set_generic(block: E._Element, typen: list[str]) -> None:
    gps = block.findall("GenericParameterSubstitute")
    assert len(gps) == len(typen), (block.findtext("Name"), len(gps), typen)
    for g, typ in zip(gps, typen):
        alt = g.find("GenericParameterSubstituteValue")
        if alt is not None:
            g.remove(alt)
        wert = E.SubElement(g, "GenericParameterSubstituteValue", Class="CodeValue")
        settext(wert, "Code", typ)


NOTIZEN: dict[str, str] = alle_notizen()


def beschreibe(element: E._Element, text: str) -> None:
    """Kommentar direkt nach dem Namen (Stelle aus den Herstellerbeispielen, Probe P3)."""
    alt = element.find("Description")
    if alt is not None:
        element.remove(alt)
    b = E.Element("Description")
    b.text = E.CDATA(text)
    element.find("Name").addnext(b)


def entity_value(vorlage: E._Element, cls: E._Element) -> E._Element:
    """newEntity/newUnit-Wert auf einen eigenen Agententyp umbiegen (Muster Fahrradwerkstatt)."""
    wert = clone(vorlage)
    eo = wert.find("EntityEmbeddedObject")
    settext(eo, "ActiveObjectClass/PackageName", PKG)
    settext(eo, "ActiveObjectClass/ClassName", cls.findtext("Name"))
    ref = eo.find("GenericParameterSubstitute/GenericParameterSubstituteReference")
    settext(ref, "PackageName", PKG)
    settext(ref, "ClassName", cls.findtext("Name"))
    settext(ref, "ItemName", cls.findtext("GenericParameter/Id"))
    ps = eo.find("Parameters")
    for p in list(ps):
        ps.remove(p)
    return wert


def set_entity_param(block: E._Element, name: str, wert: E._Element) -> None:
    p = block.xpath("Parameters/Parameter[Name=$n]", n=name)[0]
    for alt in list(p):
        if alt.tag != "Name":
            p.remove(alt)
    p.append(wert)


# Eingabeelemente der Parameter im AnyLogic-Editor (Bereich #7): Auswahl statt Freitext, wo die Werte feststehen.
# Nur Darstellung im Eigenschaftenfenster, Typ und Werte der Parameter bleiben gleich.
_STATIONEN_ZWEITER: list[tuple[str, str]] = [("keiner", '""')] + [(s, f'"{s}"') for s in list(d.STATIONEN)[:10]]
EDITOR: dict[str, tuple[str, list[tuple[str, str]] | tuple[int, int] | None]] = {
    "wipCity": ("SLIDER", (3, 6)), "wipMtb": ("SLIDER", (3, 6)), "wipEbike": ("SLIDER", (3, 6)),
    "regel": ("RADIO_BUTTONS", [("FIFO (Ist)", '"fifo"'), ("kürzeste Lackierzeit zuerst", '"kuerzeste"'),
                                ("höchster DB je Lackierminute", '"db_lackminute"'),
                                ("DB je Lackierminute mit Absatzgrenze", '"absatz"')]),
    "zweiterArbeitsplatz": ("COMBO", _STATIONEN_ZWEITER),
    "zweiteKabine": ("CHECK_BOX", None), "zweiterStapler": ("CHECK_BOX", None), "puffer10": ("CHECK_BOX", None),
    "s3s6": ("RADIO_BUTTONS", [(n, f'"{n}"') for n in ("dreieck", "konstant", "gleichverteilt", "erlang2", "exponentiell")]),
    "s10": ("RADIO_BUTTONS", [(n, f'"{n}"') for n in ("gamma", "empirisch", "konstant")]),
}


def editor(p: E._Element, art: str, werte: list[tuple[str, str]] | tuple[int, int] | None) -> None:
    """ParameterEditor wie in den Herstellerbeispielen (Shopping Mall, Supply Chain Optimizer)."""
    ed = p.find("Properties/ParameterEditor")
    ed.find("EditorContolType").text = art
    for alt in ed.findall("PredefParamValue"):
        ed.remove(alt)
    anker = ed.find("EditorContolType")
    if isinstance(werte, list):
        for name, code in werte:
            pv = E.Element("PredefParamValue")
            E.SubElement(pv, "Id").text = uid()
            E.SubElement(pv, "Name").text = E.CDATA(name)
            wert = E.SubElement(pv, "Value", Class="CodeValue")
            settext(wert, "Code", code)
            anker.addnext(pv)
            anker = pv
    elif isinstance(werte, tuple):
        settext(ed, "MinSliderValue", str(werte[0]))
        settext(ed, "MaxSliderValue", str(werte[1]))


def plain_variable(vorlage: E._Element, name: str, typ: str, init: str, x: int, y: int, text: str) -> E._Element:
    var = clone(vorlage)
    settext(var, "Name", name)
    var.find("X").text = str(x)
    var.find("Y").text = str(y)
    props = var.find("Properties")
    for c in list(props):
        props.remove(c)
    settext(props, "Type", typ)
    iv = E.SubElement(props, "InitialValue", Class="CodeValue")
    settext(iv, "Code", init)
    beschreibe(var, text)
    return var


def text_shape(vorlage: E._Element, name: str, text: str, x: float, y: float, size: int = 12,
               bold: bool = False, color: str = "-16777216", code: str | None = None) -> E._Element:
    t = clone(vorlage)
    settext(t, "Name", name)
    t.find("X").text = f"{x:g}"
    t.find("Y").text = f"{y:g}"
    settext(t, "Text", text)
    t.find("Color").text = color
    t.find("Font/Size").text = str(size)
    t.find("Font/Style").text = "1" if bold else "0"
    for tc in t.findall("TextCode"):
        t.remove(tc)
    if code is not None:
        tc = E.Element("TextCode")
        tc.text = E.CDATA(code)
        t.insert(list(t).index(t.find("Text")) + 1, tc)
    return t


def rect_shape(vorlage: E._Element, name: str, x: float, y: float, w: float, h: float, fill: str) -> E._Element:
    r = clone(vorlage)
    settext(r, "Name", name)
    for tag, wert in (("X", x), ("Y", y), ("Width", w), ("Height", h)):
        r.find(tag).text = f"{wert:g}"
    r.find("Lock").text = "true"
    r.find("Z").text = "0"
    r.find("ZHeight").text = "0"
    r.find("LineColor").text = "-6250336"
    r.find("LineWidth").text = "1"
    r.find("FillColor").text = fill
    return r


# ---------------------------------------------------------------------------- Java-Code von Main
def java_liste(werte: list[object]) -> str:
    return "{" + ", ".join(str(w) for w in werte) + "}"


def eur(massnahme: str) -> str:
    """Betrag aus DB Folie 6 für Beschriftungen, deutsch formatiert (4.500 €)."""
    return f"{d.MASSNAHMEN_EUR[massnahme]:,.0f} €".replace(",", ".")


def java_text(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def mittel_auf_route(sku: str, station: str) -> float:
    """Mittlere Bearbeitungszeit wie in der Referenz-Regel (des.Simulation.waehlen), 0 abseits der Route."""
    if station not in d.ROUTEN[sku]:
        return 0.0
    if station == "S11":
        return float(d.LACKZEIT[sku].mittel)  # type: ignore[index]
    if station in ("S3", "S6"):
        return float(d.STATIONEN[station].mittel_vorgabe)  # type: ignore[arg-type]
    if station == "S10":
        return float(v.S10.mittel)
    return float(d.STATIONEN[station].zeit.mittel)  # type: ignore[union-attr]


def voreinstellungen_java() -> str:
    vs = voreinstellungen()
    zeilen = ["/** Voreinstellungen für Startbildschirm und Maßnahmenvergleich (Reihenfolge = Experiment) */"]
    werte: dict[str, tuple[str, list[str]]] = {
        "VORGABE_NAME": ("String[]", [java_text(NAMEN[k]) for k in vs]),
        "VORGABE_KUERZEL": ("String[]", [java_text(k) for k in vs]),
        "VORGABE_POOL": ("int[]", [str(p.pool) for p in vs.values()]),
        "VORGABE_WIP": ("int[][]", [java_liste(list(p.wip)) for p in vs.values()]),
        "VORGABE_REGEL": ("String[]", [java_text(p.prioritaet) for p in vs.values()]),
        "VORGABE_ZUSATZ": ("String[]", [java_text(zusatz_text(p)) for p in vs.values()]),
        "VORGABE_ZWEITER": ("String[]", [java_text(p.zweiter_arbeitsplatz or "") for p in vs.values()]),
        "VORGABE_KABINE": ("boolean[]", [str(p.zweite_kabine).lower() for p in vs.values()]),
        "VORGABE_STAPLER": ("boolean[]", [str(p.zweiter_stapler).lower() for p in vs.values()]),
        "VORGABE_PUFFER": ("boolean[]", [str(p.puffer_10).lower() for p in vs.values()]),
    }
    for name, (typ, liste) in werte.items():
        zeilen.append(f"public static final {typ} {name} = {java_liste(liste)};")
    return "\n".join(zeilen)


def zeit_ausdruck(station: str) -> str:
    if station in v.FESTLEGUNG:
        return v.FESTLEGUNG[station].anylogic()
    if station == "S10":
        return v.S10.anylogic
    z = d.STATIONEN[station].zeit
    assert z is not None
    return z.anylogic()


def klassencode() -> str:
    menge = [st.menge for st in d.STATIONEN.values()]
    weg = [float(st.wegezeit) for st in d.STATIONEN.values()]
    material = [float(d.materialkosten(s)) for s in d.SKUS]
    preis = [float(d.PREIS[s]) for s in d.SKUS]
    faelle: list[str] = []
    for i, s in enumerate(STATIONEN):
        if s == "S11":
            lack = d.LACKZEIT
            faelle.append(f"    case {i}: return (sku == 0 ? {lack['city'].anylogic()} : sku == 1 ? "
                          f"{lack['mtb'].anylogic()} : {lack['ebike'].anylogic()}) * lackfaktor; // S11 je Typ (DB Folie 2), "
                          "Sensitivität × lackfaktor")
        elif s in ("S3", "S6"):
            m = float(d.STATIONEN[s].mittel_vorgabe)  # type: ignore[arg-type]
            faelle.append(f"    case {i}: switch (s3s6) {{ // {s} {d.STATIONEN[s].bezeichnung}, Annahme A1, Sensitivität\n"
                          f'      case "konstant": return {m!r};\n'
                          f'      case "gleichverteilt": return uniform({0.8 * m!r}, {1.2 * m!r});\n'
                          f'      case "erlang2": return gamma(2.0, {m / 2!r}, 0.0);\n'
                          f'      case "exponentiell": return exponential(1.0 / {m!r});\n'
                          f"      default: return {zeit_ausdruck(s)};\n    }}")
        elif s == "S10":
            faelle.append(f"    case {i}: switch (s10) {{ // S10 {d.STATIONEN[s].bezeichnung}, Annahme A2, Sensitivität\n"
                          f'      case "konstant": return {statistics.fmean(d.S10_MESSREIHE)!r};\n'
                          '      case "empirisch": return S10_MESSREIHE[uniform_discr(0, S10_MESSREIHE.length - 1)];\n'
                          f"      default: return {zeit_ausdruck(s)};\n    }}")
        else:
            herkunft = {"S3": "Annahme A1", "S6": "Annahme A1", "S10": "Annahme A2"}.get(s, "DB Folie 2")
            faelle.append(f"    case {i}: return {zeit_ausdruck(s)}; // {s} {d.STATIONEN[s].bezeichnung}, {herkunft}")

    def weiche(rueck: str, name: str, praefix: str) -> str:
        zeilen = [f"public {rueck} {name}(int s) {{", "  switch (s) {"]
        zeilen += [f"    case {i}: return {praefix}{s};" for i, s in enumerate(STATIONEN)]
        zeilen += ["    default: throw new IllegalArgumentException(\"Station \" + s);", "  }", "}"]
        return "\n".join(zeilen)

    return f"""
// =====================================================================================
// Fahrradmanufaktur Müller GmbH · Ist-Modell
// Regelnummern R.. und Annahmen A.. wie in unserer Ablaufbeschreibung.
// Index der Stationen: 0 = S1 … 10 = S11. Index der Typen: 0 = Citybike, 1 = Mountainbike, 2 = E-Bike.
// =====================================================================================

// ---------- Stammdaten aus dem Datenblatt ----------
public static final String[] STATION_NAME = {java_liste([f'"{s}"' for s in STATIONEN])};
public static final String[] SKU_NAME = {{"city", "mtb", "ebike"}};
public static final int[] MENGE = {java_liste(menge)};          // Materialbedarf je Fahrrad (R17)
public static final double[] WEGEZEIT = {java_liste(weg)};      // Schienenfahrt nach der Station (R15)
public static final double[] MATERIAL_EUR = {java_liste(material)}; // Materialsumme je Typ (R27)
public static final double[] PREIS = {java_liste(preis)};        // Verkaufspreis je Typ (DB Folie 5)
public static final double SCHICHT_MIN = {float(d.SCHICHT_MIN)!r};            // R1
public static final int PUFFER_ZYKLEN = {d.PUFFER_ZYKLEN};                 // R16
public static final int BESTELLPUNKT_ZYKLEN = {d.BESTELLPUNKT_ZYKLEN};           // R18
public static final int ABSATZGRENZE = {d.ABSATZGRENZE};                 // R22
public static final double STAPLER_AUFTRAG_MIN = {float(d.STAPLER_AUFTRAG_MIN)!r};    // R19
public static final double MASCHINE_EUR_H = {float(d.MASCHINE_EUR_H)!r};          // R23
public static final double GEMEINKOSTENFAKTOR = {float(d.GEMEINKOSTENFAKTOR)!r};      // R23
public static final double PERSONAL_EUR_H = {float(d.PERSONAL_EUR_H)!r};          // R25
public static final double LOGISTIK_EUR_AUFTRAG = {float(d.LOGISTIK_EUR_AUFTRAG)!r};    // R26

// ---------- Maßnahmen und Regeln (Modul 3, DB Folie 6, Regeln M1–M8) ----------
public static final double ZUSATZPERSON_FAKTOR = {d.ZUSATZPERSON_FAKTOR!r};     // M1: Bearbeitungszeit −30 %
public static final double[] S10_MESSREIHE = {java_liste([float(x) for x in d.S10_MESSREIHE])};   // Messreihe S10 (Sensitivität „empirisch“)
public static final String[] S3S6_VERTEILUNGEN = {{"dreieck", "konstant", "gleichverteilt", "erlang2", "exponentiell"}};
public static final String[] S10_VERTEILUNGEN = {{"gamma", "empirisch", "konstant"}};
/** Kosten je Schicht: Zusatzperson je Station, zweiter Arbeitsplatz, zweite Kabine, zweiter Stapler, Puffer 10 Zyklen */
public static final double[] MASSNAHME_EUR = {java_liste([float(d.MASSNAHMEN_EUR[k]) for k in ("zusatzperson", "zweiter_arbeitsplatz", "zweite_kabine", "zweiter_stapler", "puffer_10")])};
public static final String[] REGELN = {{"fifo", "kuerzeste", "db_lackminute", "absatz"}}; // M7
public static final String[] REGEL_NAME = {{"FIFO (Ist)", "kürzeste Lackierzeit zuerst", "höchster DB je Lackierminute", "DB je Lackierminute mit Absatzgrenze"}};
public static final double[] LACK_MITTEL = {java_liste([d.LACKZEIT[s].mittel for s in d.SKUS])};   // mittlere Lackierzeit je Typ
/** Mittlere Bearbeitungszeit je Typ entlang der Route (S3 6, S6 8, S10 Gamma-Mittel), Grundlage der Regeln */
public static final double[] MITTEL_SUMME = {java_liste([d.mittlere_bearbeitungszeit(s, s3_mittel=6, s6_mittel=8, s10_mittel=v.S10.mittel) for s in d.SKUS])};
/** [Typ][Station] mittlere Zeit, 0 = Station liegt nicht auf der Route */
public static final double[][] MITTEL_AUF_ROUTE = {{{", ".join(java_liste([mittel_auf_route(k, s) for s in STATIONEN]) for k in d.SKUS)}}};
{voreinstellungen_java()}

public static int stationIndex(String name) {{
  for (int i = 0; i < STATION_NAME.length; i++) if (STATION_NAME[i].equals(name.trim())) return i;
  return -1;
}}

/** Liest die Stationen mit zusätzlicher Person, z. B. "S8;S11" (auch mit Komma oder Leerzeichen getrennt). */
public static boolean[] zusatzStationen(String text) {{
  boolean[] z = new boolean[11];
  for (String t : text.split("[;, ]+")) if (!t.isEmpty() && stationIndex(t) >= 0) z[stationIndex(t)] = true;
  return z;
}}

public static String zusatzText(boolean[] z) {{
  StringBuilder b = new StringBuilder();
  for (int s = 0; s < 11; s++) if (z[s]) b.append(b.length() > 0 ? ";" : "").append(STATION_NAME[s]);
  return b.toString();
}}

/** Eingabeprüfung für Startbildschirm und jeden Modellstart: null = in Ordnung, sonst die Meldung. */
public static String pruefeEingaben(int pool, int wipC, int wipM, int wipE, String regel, String zusatz, String zweiter) {{
  if (pool < 1) return "Personalpool: mindestens eine Person.";
  for (int w : new int[] {{wipC, wipM, wipE}}) if (w < 3 || w > 6) return "WIP-Limit: je Typ 3 bis 6 Fahrräder.";
  if (!java.util.Arrays.asList(REGELN).contains(regel)) return "Unbekannte Regel für die Lackiererei: " + regel;
  for (String t : zusatz.split("[;, ]+")) if (!t.isEmpty() && stationIndex(t) < 0) return "Zusätzliche Person: unbekannte Station " + t;
  if (!zweiter.isEmpty() && (stationIndex(zweiter) < 0 || stationIndex(zweiter) == 10))
    return "Zweiter Arbeitsplatz: genau eine Station S1 bis S10. Für S11 gibt es die zweite Lackierkabine.";
  return null;
}}

/** Sensitivitätsparameter: null = in Ordnung, sonst die Meldung. */
public static String pruefeSensitivitaet(double material, double lack, String s3s6, String s10) {{
  if (!(material >= 0.5 && material <= 1.5)) return "Materialfaktor: 0,5 bis 1,5.";
  if (!(lack >= 0.5 && lack <= 1.5)) return "Lackierfaktor: 0,5 bis 1,5.";
  if (!java.util.Arrays.asList(S3S6_VERTEILUNGEN).contains(s3s6)) return "Unbekannte Verteilung S3/S6: " + s3s6;
  if (!java.util.Arrays.asList(S10_VERTEILUNGEN).contains(s10)) return "Unbekannte Verteilung S10: " + s10;
  return null;
}}

/** Kostenart „Maßnahmen“ je Schicht (DB Folie 6, Annahme A5: Zusatzperson je Station). */
public static double massnahmenKosten(String zusatz, String zweiter, boolean kabine, boolean stapler2, boolean puffer) {{
  int n = 0;
  for (boolean b : zusatzStationen(zusatz)) if (b) n++;
  return n * MASSNAHME_EUR[0] + (zweiter.isEmpty() ? 0 : MASSNAHME_EUR[1]) + (kabine ? MASSNAHME_EUR[2] : 0)
       + (stapler2 ? MASSNAHME_EUR[3] : 0) + (puffer ? MASSNAHME_EUR[4] : 0);
}}

// ---------- Zustand (Lager dürfen Variablen sein, R21) ----------
public int[] bestand = new int[11];            // Pufferlager je Station in Stück
public boolean[] auftragOffen = new boolean[11];
public int[] kapazitaet = new int[11];         // R6: ein Fahrrad zur Zeit, M2/M3: zwei
public int[] bedarf = new int[11];             // Personen je Bearbeitung, M1: zwei
public int pufferZyklen;                       // R16, M5
public int staplerZahl;                        // R19, M4
public int personFrei;                         // freie Personen (eigene Zählung, A11)
public int[] reserviert = new int[11];         // Plätze mit Material, die auf eine Person warten
public int[] inBearbeitung = new int[11];
public java.util.ArrayDeque<Integer> anfragen = new java.util.ArrayDeque<Integer>();  // Personalanfragen in Reihenfolge
@SuppressWarnings("unchecked")
public java.util.ArrayList<Fahrrad>[] schlange = new java.util.ArrayList[11];        // wartende Fahrräder in Ankunftsfolge
public int[] lackGestartet = new int[3];       // für die Absatzregel
public double[] deckung = new double[3];       // −DB je Lackierminute je Typ, kleiner = wichtiger
public int[] gestartet = new int[3];
public int[] maxWip = new int[3];
public int radNummer = 0;
public java.util.ArrayDeque<Integer> wartendeBestellungen = new java.util.ArrayDeque<Integer>();

// ---------- Kennzahlen ----------
public double[] stationBelegtMin = new double[11];   // Kennzahl Schichtende: Dauer beim Start gebucht, bis 720 gekappt
public double[] stationFertigMin = new double[11];   // laufende Anzeige: Minuten abgeschlossener Bearbeitungen (N01)
public double[] laufendStartSumme = new double[11];  // laufende Anzeige: Summe der Startzeiten laufender Bearbeitungen (N01)
public double personalBelegtMin = 0;
public double staplerBelegtMin = 0;
public int auftraegeAbgeschlossen = 0;
public int maxPersonal = 0;
@SuppressWarnings("unchecked")
public java.util.ArrayList<Double>[] fertigBearbeitung = new java.util.ArrayList[] {{
    new java.util.ArrayList<Double>(), new java.util.ArrayList<Double>(), new java.util.ArrayList<Double>() }};
@SuppressWarnings("unchecked")
public java.util.ArrayList<Double>[] fertigDurchlauf = new java.util.ArrayList[] {{
    new java.util.ArrayList<Double>(), new java.util.ArrayList<Double>(), new java.util.ArrayList<Double>() }};
public boolean schichtAbgeschlossen = false;
public double zeitSchichtende = -1;
public int[] verkauft = new int[3];
public double erloes, herstellkosten, personalkosten, logistikkosten, zusatzkosten, schichtDB;
public double engineAuslastungPersonal, engineAuslastungStapler;
public StringBuilder protokollText = new StringBuilder("zeit,art,rad,sku,station,dauer,personen,bestand,wip\\n");

// ---------- Bearbeitungszeiten (R9–R12). AnyLogic: triangular(min, max, mode), gamma(alpha, beta, min) ----------
public double ziehBearbeitungszeit(int s, int sku) {{
  switch (s) {{
{chr(10).join(faelle)}
    default: throw new IllegalArgumentException("Station " + s);
  }}
}}

/** SplitMix64. java.util.Random liefert bei Startwerten 1, 2, 3 … fast dieselbe erste Zufallszahl.
 *  Der gemischte Startwert macht die Replikationen unabhängig und bleibt reproduzierbar. */
public static long mischeStartwert(long s) {{
  long z = s + 0x9E3779B97F4A7C15L;
  z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L;
  z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL;
  return z ^ (z >>> 31);
}}

public int wipLimit(int sku) {{ return sku == 0 ? wipCity : sku == 1 ? wipMtb : wipEbike; }}

// ---------- Ereignisprotokoll zur Kontrolle (nur wenn Parameter protokoll = 1) ----------
public void protokolliere(String art, int rad, int sku, int s, String dauer, String personen, String bestandText, String wipText) {{
  if (protokoll != 1) return;
  protokollText.append(time()).append(',').append(art).append(',').append(rad < 0 ? "" : String.valueOf(rad)).append(',')
    .append(sku < 0 ? "" : SKU_NAME[sku]).append(',').append(s < 0 ? "" : STATION_NAME[s]).append(',')
    .append(dauer).append(',').append(personen).append(',').append(bestandText).append(',').append(wipText).append('\\n');
}}

// ---------- Modul 1: Einsteuerung und WIP (R4, A7, A8) ----------
public void startSchicht() {{
  String fehler = pruefeEingaben(pool, wipCity, wipMtb, wipEbike, regel, zusatzpersonen, zweiterArbeitsplatz);
  if (fehler == null) fehler = pruefeSensitivitaet(materialfaktor, lackfaktor, s3s6, s10);
  if (fehler != null) throw new IllegalArgumentException("Eingabe ungültig: " + fehler);
  boolean[] z = zusatzStationen(zusatzpersonen);
  for (int s = 0; s < 11; s++) {{
    bedarf[s] = z[s] ? 2 : 1;                                                       // M1
    kapazitaet[s] = (s == 10 ? zweiteKabine : STATION_NAME[s].equals(zweiterArbeitsplatz)) ? 2 : 1;  // M2, M3
    schlange[s] = new java.util.ArrayList<Fahrrad>();
  }}
  pufferZyklen = puffer10 ? 10 : PUFFER_ZYKLEN;                                     // M5
  staplerZahl = zweiterStapler ? 2 : 1;                                            // M4
  personFrei = pool;
  for (int k = 0; k < 3; k++) {{                                                    // M7: Kennzahl der DB-Regeln
    double zeit = MITTEL_SUMME[k] + LACK_MITTEL[k] * (lackfaktor - 1);           // Sensitivität: Lackierzeit
    for (int s = 0; s < 11; s++) if (z[s]) zeit -= MITTEL_AUF_ROUTE[k][s] * (s == 10 ? lackfaktor : 1) * (1 - ZUSATZPERSON_FAKTOR);
    double db = PREIS[k] - (MATERIAL_EUR[k] * materialfaktor + zeit * MASCHINE_EUR_H / 60) * GEMEINKOSTENFAKTOR;
    deckung[k] = -db / (LACK_MITTEL[k] * lackfaktor * (z[10] ? ZUSATZPERSON_FAKTOR : 1));
  }}
  for (int s = 0; s < 11; s++) bestand[s] = pufferZyklen * MENGE[s];   // R2: volle Puffer
  for (int k = 0; k < 3; k++)                                           // R2: leere Linie, sofort bis zum WIP-Limit füllen
    for (int i = 0; i < wipLimit(k); i++) einsteuerung(k).inject(1);
}}

/** Quelle der Einsteuerung je Typ (Source-Block, Ankunft per inject()). */
public Source<Fahrrad> einsteuerung(int sku) {{
  return sku == 0 ? einsteuerungCity : sku == 1 ? einsteuerungMtb : einsteuerungEbike;
}}

/** WIP-Bereich je Typ (RestrictedAreaStart). Kapazität = WIP-Limit, entitiesInside() = Fahrräder im Prozess. */
public RestrictedAreaStart<Fahrrad> wipBereich(int sku) {{
  return sku == 0 ? wipBereichCity : sku == 1 ? wipBereichMtb : wipBereichEbike;
}}

/** Neues Fahrrad verlässt die Quelle: Typ, Nummer und Startzeit setzen, Einsteuerung zählen. */
public void neuesFahrrad(Fahrrad f, int sku) {{
  f.sku = sku; f.nummer = ++radNummer; f.tStart = time();
  gestartet[sku]++;
  int imProzess = gestartet[sku] - fertigBearbeitung[sku].size();       // einschließlich dieses Fahrrads
  maxWip[sku] = Math.max(maxWip[sku], imProzess);
  protokolliere("einsteuerung", f.nummer, sku, -1, "", "", "", String.valueOf(imProzess));
}}

/** Fahrrad im Fertigwarenlager (Sink): erst jetzt fertig (R3). Der WIP-Bereich ist schon verlassen, sofort nachsteuern (A7). */
public void imLager(Fahrrad f) {{
  fertigBearbeitung[f.sku].add(f.bearbeitungszeit);                      // R3: zählt erst im Fertigwarenlager
  fertigDurchlauf[f.sku].add(time() - f.tStart);
  protokolliere("fertig", f.nummer, f.sku, -1, "", "", "", "");
  einsteuerung(f.sku).inject(1);                                          // A7: Platz sofort nachbesetzen
}}

// ---------- Modul 1 und 3: Stationssteuerung (R6–R8, R13, R14, A10, A11, M1–M3, M7) ----------
{weiche("Wait<Fahrrad>", "warteschlange", "warte")}

/** Fahrrad kommt an einer Station an und wartet (R8: unbegrenzte Warteschlange). */
public void ankunft(Fahrrad f, int s) {{
  schlange[s].add(f);
  protokolliere("ankunft", f.nummer, f.sku, s, "", "", "", "");
  anfordern(s);
}}

/** Ist ein Platz frei und reicht das Material, fordert die Station eine Person an (R7, A10). */
public void anfordern(int s) {{
  while (inBearbeitung[s] + reserviert[s] < kapazitaet[s] && schlange[s].size() > reserviert[s]) {{
    if (MENGE[s] > 0 && bestand[s] < (reserviert[s] + 1) * MENGE[s]) break;
    reserviert[s]++;
    anfragen.addLast(s);
  }}
  personalVerteilen();
}}

/** Personal in Reihenfolge der Anforderung (A11). Eine Anfrage nach zwei Personen wird nicht überholt (M1). */
public void personalVerteilen() {{
  while (!anfragen.isEmpty() && personFrei >= bedarf[anfragen.peekFirst()]) {{
    int s = anfragen.removeFirst();
    reserviert[s]--;
    personFrei -= bedarf[s];
    beginnen(s);
  }}
}}

/** Lackiererei: welches wartende Fahrrad als nächstes lackiert wird (M7). Gleichstand bleibt FIFO. */
public Fahrrad waehleLack() {{
  java.util.ArrayList<Fahrrad> q = schlange[10];
  if (regel.equals("fifo")) return q.get(0);
  Fahrrad best = null;
  double b1 = 0, b2 = 0;
  for (Fahrrad f : q) {{
    double k1 = regel.equals("absatz") && lackGestartet[f.sku] >= ABSATZGRENZE ? 1 : 0;  // Absatzgrenze erreicht: hinten anstellen
    double k2 = regel.equals("kuerzeste") ? LACK_MITTEL[f.sku] : deckung[f.sku];
    if (best == null || k1 < b1 || (k1 == b1 && k2 < b2)) {{ best = f; b1 = k1; b2 = k2; }}
  }}
  return best;
}}

/** Person ist zugeteilt: Fahrrad wählen, Material entnehmen (R17, A9), Dauer ziehen, Bestellpunkt prüfen (R18). */
public void beginnen(int s) {{
  Fahrrad f = s == 10 ? waehleLack() : schlange[s].get(0);
  schlange[s].remove(f);
  if (s == 10) lackGestartet[f.sku]++;
  inBearbeitung[s]++;
  maxPersonal = Math.max(maxPersonal, pool - personFrei);
  bestand[s] -= MENGE[s];
  double dauer = ziehBearbeitungszeit(s, f.sku);
  if (bedarf[s] == 2) dauer *= ZUSATZPERSON_FAKTOR;                       // M1
  f.dauer = dauer;
  f.bearbeitungszeit += dauer;                                            // A4: tatsächliche Zeiten je Fahrrad
  double anteil = Math.max(0, Math.min(dauer, SCHICHT_MIN - time()));     // Auslastung nur bis Schichtende
  stationBelegtMin[s] += anteil;
  f.tBeginn = time();                                                     // N01: laufende Auslastung
  laufendStartSumme[s] += f.tBeginn;
  personalBelegtMin += bedarf[s] * anteil;
  protokolliere("start", f.nummer, f.sku, s, String.valueOf(dauer), String.valueOf(bedarf[s]), String.valueOf(bestand[s]), "");
  bestellen(s);
  warteschlange(s).free(f);                                               // weiter zur Personalbelegung und Bearbeitung
}}

/** Bearbeitung beendet: der Platz wird frei, die Personen gehen im nächsten Block zurück (R14). */
public void arbeitsende(Fahrrad f, int s) {{
  inBearbeitung[s]--;
  stationFertigMin[s] += time() - f.tBeginn;                              // N01: erst jetzt ganz gebucht
  laufendStartSumme[s] -= f.tBeginn;
  protokolliere("ende", f.nummer, f.sku, s, "", String.valueOf(bedarf[s]), "", "");
}}

/** Personen sind zurück im Pool: zuerst wartende Anfragen bedienen, dann den frei gewordenen Platz neu besetzen. */
public void personFreigegeben(int s) {{
  personFrei += bedarf[s];
  personalVerteilen();
  anfordern(s);
}}

// ---------- Modul 2: Material und Logistik (R16–R20, A3, A9; Zeiten DB Folie 3) ----------
public void bestellen(int s) {{
  if (MENGE[s] > 0 && bestand[s] <= BESTELLPUNKT_ZYKLEN * MENGE[s] && !auftragOffen[s]) {{
    auftragOffen[s] = true;
    protokolliere("bestellung", -1, -1, s, "", "", "", "");
    wartendeBestellungen.addLast(s);
    neuerAuftrag.inject(1);
  }}
}}

public void staplerStart(Nachschubauftrag a) {{
  staplerBelegtMin += Math.max(0, Math.min(STAPLER_AUFTRAG_MIN, SCHICHT_MIN - time()));
  protokolliere("stapler_start", -1, -1, a.station, "", "", "", "");
}}

public void auffuellen(Nachschubauftrag a) {{
  bestand[a.station] = pufferZyklen * MENGE[a.station];                   // R19: vollständig auffüllen
  protokolliere("fuellung", -1, -1, a.station, "", "", String.valueOf(bestand[a.station]), "");
  anfordern(a.station);
}}

public void auftragAbschliessen(Nachschubauftrag a) {{
  auftraegeAbgeschlossen++;                                               // R26: zählt erst am Parkplatz
  auftragOffen[a.station] = false;
  protokolliere("stapler_ende", -1, -1, a.station, "", "", "", "");
  bestellen(a.station);                                                   // Bestellgrenze während der Fahrt erreicht?
}}

// ---------- Modul 4: Bewertung (R22–R27) ----------
public void schichtAbschliessen() {{
  erloes = 0; herstellkosten = 0;
  for (int k = 0; k < 3; k++) {{
    verkauft[k] = Math.min(fertigBearbeitung[k].size(), ABSATZGRENZE);   // R22
    erloes += verkauft[k] * PREIS[k];
    for (int i = 0; i < verkauft[k]; i++)                                // R23 je verkauftem Fahrrad
      herstellkosten += (MATERIAL_EUR[k] * materialfaktor + fertigBearbeitung[k].get(i) * MASCHINE_EUR_H / 60) * GEMEINKOSTENFAKTOR;
  }}
  personalkosten = pool * PERSONAL_EUR_H * SCHICHT_MIN / 60;             // R25
  logistikkosten = auftraegeAbgeschlossen * LOGISTIK_EUR_AUFTRAG;        // R26
  zusatzkosten = massnahmenKosten(zusatzpersonen, zweiterArbeitsplatz, zweiteKabine, zweiterStapler, puffer10);  // Kostenart Maßnahmen
  schichtDB = erloes - herstellkosten - personalkosten - logistikkosten - zusatzkosten;  // R24
  engineAuslastungPersonal = personal.utilization();
  engineAuslastungStapler = stapler.utilization();
  zeitSchichtende = time();
  schichtAbgeschlossen = true;
}}

public double mittel(java.util.List<Double> x) {{
  double s = 0; for (double w : x) s += w; return x.isEmpty() ? Double.NaN : s / x.size();
}}

// ---------- Ergebniszeile für die Experimente (nur Ausgabe, ändert am Ablauf nichts) ----------
/** Eine Ergebniszeile für die Experimente. */
public static final String KOPFZEILE = "lauf_index,startwert,pool,zeit_min"
  + ",produziert_city,produziert_mtb,produziert_ebike,durchlaufzeit_city,durchlaufzeit_mtb,durchlaufzeit_ebike"
  + ",gestartet_city,gestartet_mtb,gestartet_ebike,wip_ende_city,wip_ende_mtb,wip_ende_ebike"
  + ",max_wip_city,max_wip_mtb,max_wip_ebike,max_personal"
  + ",auslastung_S1,auslastung_S2,auslastung_S3,auslastung_S4,auslastung_S5,auslastung_S6,auslastung_S7,auslastung_S8,auslastung_S9,auslastung_S10,auslastung_S11"
  + ",auslastung_personal,auslastung_stapler,engine_auslastung_personal,engine_auslastung_stapler,auftraege_abgeschlossen"
  + ",kosten_erloes,kosten_herstellkosten,kosten_personal,kosten_logistik,kosten_zusatz,kosten_schicht_db"
  + ",regel,zusatzpersonen,zweiter_arbeitsplatz,zweite_kabine,zweiter_stapler,puffer10,wip_city,wip_mtb,wip_ebike"
  + "{KOPFZEILE_ENDE}";

public String ergebniszeile() {{
  if (!schichtAbgeschlossen) throw new IllegalStateException("Schicht nicht abgeschlossen bei t=" + time());
  StringBuilder z = new StringBuilder();
  z.append(laufIndex).append(',').append(startwert).append(',').append(pool).append(',').append(zeitSchichtende);
  for (int k = 0; k < 3; k++) z.append(',').append(fertigBearbeitung[k].size());
  for (int k = 0; k < 3; k++) z.append(',').append(mittel(fertigDurchlauf[k]));
  for (int k = 0; k < 3; k++) z.append(',').append(gestartet[k]);
  for (int k = 0; k < 3; k++) z.append(',').append(wipBereich(k).entitiesInside());
  for (int k = 0; k < 3; k++) z.append(',').append(maxWip[k]);
  z.append(',').append(maxPersonal);
  for (int s = 0; s < 11; s++) z.append(',').append(stationBelegtMin[s] / (kapazitaet[s] * SCHICHT_MIN));
  z.append(',').append(personalBelegtMin / (pool * SCHICHT_MIN)).append(',').append(staplerBelegtMin / (staplerZahl * SCHICHT_MIN));
  z.append(',').append(engineAuslastungPersonal).append(',').append(engineAuslastungStapler).append(',').append(auftraegeAbgeschlossen);
  z.append(',').append(erloes).append(',').append(herstellkosten).append(',').append(personalkosten)
   .append(',').append(logistikkosten).append(',').append(zusatzkosten).append(',').append(schichtDB);
  z.append(',').append(regel).append(',').append(zusatzText(zusatzStationen(zusatzpersonen))).append(',').append(zweiterArbeitsplatz)
   .append(',').append(zweiteKabine).append(',').append(zweiterStapler).append(',').append(puffer10)
   .append(',').append(wipCity).append(',').append(wipMtb).append(',').append(wipEbike);
  z.append(',').append(materialfaktor).append(',').append(lackfaktor).append(',').append(s3s6).append(',').append(s10);
  return z.toString();
}}
"""


EXPORT_CODE: str = """
// Schreibt Ergebniszeilen, Protokolle und Fehler.
private int pruefGeschrieben = 0;

public synchronized void pruefZeile(Main root) {
  String ziel = System.getenv("ANYLOGIC_RESULT_PATH");
  if (ziel == null) return;
  try {
    java.nio.file.Path p = java.nio.file.Paths.get(ziel);
    if (pruefGeschrieben == 0) java.nio.file.Files.writeString(p, Main.KOPFZEILE + "\\n", java.nio.file.StandardOpenOption.CREATE_NEW);
    java.nio.file.Files.writeString(p, root.ergebniszeile() + "\\n", java.nio.file.StandardOpenOption.APPEND);
    if (root.protokoll == 1) java.nio.file.Files.writeString(java.nio.file.Paths.get(ziel + ".protokoll-" + root.startwert + ".csv"),
        root.protokollText.toString(), java.nio.file.StandardOpenOption.CREATE_NEW);
    pruefGeschrieben++;
    if (pruefGeschrieben == PRUEF_ANZAHL) java.nio.file.Files.writeString(java.nio.file.Paths.get(ziel + ".done"),
        System.getenv("ANYLOGIC_RUN_ID"), java.nio.file.StandardOpenOption.CREATE_NEW);
  } catch (Exception e) { throw new RuntimeException(e); }
}

private void pruefFehler(Throwable error) {
  error.printStackTrace();
  String ziel = System.getenv("ANYLOGIC_RESULT_PATH");
  if (ziel == null) return;
  try {
    java.io.StringWriter sw = new java.io.StringWriter();
    error.printStackTrace(new java.io.PrintWriter(sw));
    java.nio.file.Files.writeString(java.nio.file.Paths.get(ziel + ".error"), sw.toString(),
        java.nio.file.StandardOpenOption.CREATE, java.nio.file.StandardOpenOption.APPEND);
  } catch (Exception ignored) { ignored.printStackTrace(); }
}

@Override public void onError(Throwable error) { pruefFehler(error); }
@Override public void onError(Throwable error, Agent root) { pruefFehler(error); }
"""


# ---------------------------------------------------------------------------- Modellbau
def build(wip_default: int = d.WIP_LIMIT) -> E._ElementTree:
    global NEXT_ID
    NEXT_ID = ID_BASIS  # gleiche Eingaben ergeben dieselbe Datei
    t = parse(BANK)
    root = t.getroot()
    model = root.find("Model")
    settext(model, "Name", MODELLNAME)
    settext(model, "JavaPackageName", PKG)
    settext(model, "ModelTimeUnit", "Minute")
    for pn in root.iter("PackageName"):
        if pn.text == "bank_4":
            pn.text = E.CDATA(PKG)

    pallet = parse(PALLET)
    abc = parse(ABC)
    beer = parse(BEER)
    rest = parse(RESTAURANT)
    jobshop = parse(JOBSHOP)
    conv = parse(CONVEY)
    var_tpl = rest.xpath("//ActiveObjectClass[Name='Kunde']/Variables/Variable")[0]
    par_tpl = pallet.xpath("//Variable[@Class='Parameter']")[0]
    ev_tpl = pallet.xpath("//Event")[0]
    text_tpl = conv.xpath("//ActiveObjectClass[Name='Main']//Text[Name='text1']")[0]
    rect_tpl = conv.xpath("//ActiveObjectClass[Name='Main']//Rectangle[Name='rectangle']")[0]

    def pml_vorlage(baum: E._ElementTree, klasse: str) -> E._Element:
        return baum.xpath(f"//EmbeddedObject[ActiveObjectClass/ClassName='{klasse}'][ActiveObjectClass/PackageName='{PML}']")[0]

    main = root.xpath("//ActiveObjectClass[Name='Main']")[0]
    customer = root.xpath("//ActiveObjectClass[Name='Customer']")[0]
    teller = root.xpath("//ActiveObjectClass[Name='Teller']")[0]
    bmain = {e.findtext("Name"): e for e in main.findall("EmbeddedObjects/EmbeddedObject")}
    vorlage: dict[str, E._Element] = {
        "Source": bmain["source"], "Sink": bmain["sink"], "ResourcePool": bmain["tellers"],
        "Queue": pml_vorlage(pallet, "Queue"), "Hold": pml_vorlage(pallet, "Hold"),
        "Wait": pml_vorlage(parse(KITCHEN), "Wait"),
        "Seize": pml_vorlage(abc, "Seize"), "Release": pml_vorlage(abc, "Release"),
        "Delay": pml_vorlage(beer, "Delay"), "SelectOutput5": pml_vorlage(jobshop, "SelectOutput5"),
        "RestrictedAreaStart": pml_vorlage(jobshop, "RestrictedAreaStart"),
        "RestrictedAreaEnd": pml_vorlage(jobshop, "RestrictedAreaEnd"),
    }
    vorlage = {k: copy.deepcopy(x) for k, x in vorlage.items()}
    entity_tpl = copy.deepcopy(bmain["source"].xpath("Parameters/Parameter[Name='newEntity']/Value")[0])
    unit_tpl = copy.deepcopy(bmain["tellers"].xpath("Parameters/Parameter[Name='newUnit']/Value")[0])

    # ---------- Agententypen (E3) ----------
    for pn in root.iter("ClassName"):
        if pn.getparent().findtext("PackageName") == PKG:
            if pn.text == "Customer":
                pn.text = E.CDATA("Fahrrad")
            elif pn.text == "Teller":
                pn.text = E.CDATA("Mitarbeiter")
    settext(customer, "Name", "Fahrrad")
    settext(teller, "Name", "Mitarbeiter")
    fahrrad, mitarbeiter = customer, teller
    gabelstapler = clone(teller)
    settext(gabelstapler, "Name", "Gabelstapler")
    auftrag = clone(customer)
    settext(auftrag, "Name", "Nachschubauftrag")
    klassen = root.find("Model/ActiveObjectClasses")
    klassen.append(gabelstapler)
    klassen.append(auftrag)
    for cls in (fahrrad, mitarbeiter, gabelstapler, auftrag):
        pres = cls.find("Presentation/Level/Presentation")
        for c in list(pres):
            pres.remove(c)
    beschreibe(fahrrad, "Modul 1: Ein Fahrrad (Citybike, Mountainbike oder E-Bike) auf seinem Weg durch die Fertigung.")
    beschreibe(mitarbeiter, "Modul 3: Eine Person aus dem gemeinsamen Personalpool. Sie kann an jeder Station arbeiten (R13).")
    beschreibe(gabelstapler, "Modul 2: Der Gabelstapler für den Nachschub vom Zentrallager (R19).")
    beschreibe(auftrag, "Modul 2: Ein Nachschubauftrag einer Station an den Gabelstapler (R18–R20).")

    def add_vars(cls: E._Element, specs: list[tuple[str, str, str, str]]) -> None:
        vs = E.Element("Variables")
        for i, (n, typ, init, text) in enumerate(specs):
            vs.append(plain_variable(var_tpl, n, typ, init, 50, 60 + 25 * i, text))
        cls.find("ConnectionsId").addnext(vs)

    add_vars(fahrrad, [("sku", "int", "0", "Typ des Fahrrads: 0 = Citybike, 1 = Mountainbike, 2 = E-Bike."),
                       ("nummer", "int", "0", "Laufende Nummer in Reihenfolge der Einsteuerung."),
                       ("tStart", "double", "0", "Zeitpunkt der Einsteuerung in Minuten (für die Durchlaufzeit)."),
                       ("bearbeitungszeit", "double", "0", "Summe der tatsächlichen Bearbeitungszeiten, Grundlage der Herstellkosten (A4)."),
                       ("dauer", "double", "0", "Gezogene Bearbeitungszeit an der aktuellen Station in Minuten."),
                       ("tBeginn", "double", "0", "Beginn der aktuellen Bearbeitung in Minuten (laufende Auslastung, N01).")])
    add_vars(auftrag, [("station", "int", "0", "Index der bestellenden Station (0 = S1 … 9 = S10).")])

    res = root.find("Model/ModelResources")
    for r in list(res):
        res.remove(r)
    for fr in root.iter("Frame"):
        settext(fr, "Width", "1600")
        settext(fr, "Height", "1000")

    # ---------- Main säubern ----------
    eos = main.find("EmbeddedObjects")
    for e in list(eos):
        eos.remove(e)
    conns = main.find("Connectors")
    for c in list(conns):
        conns.remove(c)
    pres = main.find("Presentation/Level/Presentation")
    for c in list(pres):
        pres.remove(c)
    beschreibe(main, "Fahrradmanufaktur Müller GmbH, Ist-Prozess einer 12-Stunden-Schicht. Vier Bereiche: "
               "1 Produktionsfluss, 2 Material und Logistik, 3 Ressourcen und Steuerung, 4 Bewertung.")
    ac = E.Element("AdditionalClassCode")
    ac.text = E.CDATA(klassencode())
    main.find("Description").addnext(ac)
    su = E.Element("StartupCode")
    su.text = E.CDATA("getEngine().getDefaultRandomGenerator().setSeed(mischeStartwert(startwert)); // Zufall nur über Parameter startwert\n"
                      "startSchicht(); // R2: Schicht beginnt mit leerer Linie und vollen Puffern")
    ac.addnext(su)

    # ---------- Parameter (Modul 3) ----------
    variablen = E.Element("Variables")
    main.find("ConnectionsId").addnext(variablen)
    parameter = [
        ("pool", "int", str(d.POOL), "Modul 3: Größe des Personalpools (R13, M8). Kostet je Person 60 €/h × 12 h."),
        ("wipCity", "int", str(wip_default), "Modul 1: WIP-Limit Citybike, unfertige Fahrräder gleichzeitig im Prozess (R4, M6)."),
        ("wipMtb", "int", str(wip_default), "Modul 1: WIP-Limit Mountainbike (R4, M6)."),
        ("wipEbike", "int", str(wip_default), "Modul 1: WIP-Limit E-Bike (R4, M6)."),
        ("startwert", "long", "1", "Modul 4: Zufallsstartwert dieses Laufs. Das Modell mischt ihn (SplitMix64) und setzt damit den Zufallsgenerator. "
         "Gleicher Startwert ergibt dieselbe Schicht. Experimente setzen ihn je Replikation."),
        ("laufIndex", "int", "-1", "Modul 4: Nummer der Replikation in einem Experiment (−1 = Einzellauf)."),
        ("protokoll", "int", "0", "Modul 4: 1 = jedes Ereignis zur Kontrolle mitschreiben, 0 = aus. Ändert am Ablauf nichts."),
        ("regel", "String", '"fifo"', "Modul 3: Reihenfolge in der Lackiererei (M7): fifo (Ist), kuerzeste, db_lackminute, absatz."),
        ("zusatzpersonen", "String", '""', "Modul 3: Stationen mit zusätzlicher Person (M1), z. B. S8;S11. Zwei Personen je "
         f"Bearbeitung, Zeit × 0,7, je Station {eur('zusatzperson')} (Annahme A5)."),
        ("zweiterArbeitsplatz", "String", '""', "Modul 3: Station mit zweitem Arbeitsplatz (M2), leer = keiner. Nur S1 bis S10, "
         f"{eur('zweiter_arbeitsplatz')}."),
        ("zweiteKabine", "boolean", "false", f"Modul 3: Zweite Lackierkabine an S11 (M3), {eur('zweite_kabine')}."),
        ("zweiterStapler", "boolean", "false", f"Modul 2: Zweiter Gabelstapler (M4), {eur('zweiter_stapler')}."),
        ("puffer10", "boolean", "false", f"Modul 2: Pufferlager für 10 statt 5 Zyklen (M5), {eur('puffer_10')}."),
        ("materialfaktor", "double", "1.0", "Sensitivität: Materialpreise × Faktor, 1 = Ist, erlaubt 0,5 bis 1,5."),
        ("lackfaktor", "double", "1.0", "Sensitivität: Bearbeitungszeit Lackiererei S11 × Faktor, 1 = Ist."),
        ("s3s6", "String", '"dreieck"', "Sensitivität: Verteilung S3/S6: dreieck (Ist), konstant, gleichverteilt, "
         "erlang2, exponentiell."),
        ("s10", "String", '"gamma"', "Sensitivität: Verteilung S10: gamma (Ist), empirisch, konstant."),
    ]
    for i, (name, typ, default, text) in enumerate(parameter):
        p = clone(par_tpl)
        settext(p, "Name", name)
        # Fünf Spalten zu je vier Zeilen, die Ressourcen-Pools stehen rechts daneben (Paket 6: keine Überlappung)
        p.find("X").text = str(50 + 135 * (i // 4))
        p.find("Y").text = str(895 + 25 * (i % 4))
        settext(p, "Properties/Type", typ)
        settext(p, "Properties/DefaultValue/Code", default)
        beschreibe(p, text)
        editor(p, *EDITOR.get(name, ("TEXT_BOX", None)))
        variablen.append(p)

    # ---------- Ereignis Schichtende (Modul 4) ----------
    events = E.Element("Events")
    conns.addnext(events)
    ende = clone(ev_tpl)
    settext(ende, "Name", "schichtende")
    ende.find("X").text = "1450"
    ende.find("Y").text = "895"
    ende.find("Properties").set("Mode", "occuresOnce")
    settext(ende, "Properties/OccurrenceTime/Code", repr(float(d.SCHICHT_MIN)))
    settext(ende, "Properties/OccurrenceTime/Unit", "MINUTE")
    settext(ende, "Action", "schichtAbschliessen(); // Kennzahlen und Schicht-DB bei Minute 720 (R1, R22–R27)")
    beschreibe(ende, "Modul 4: Bei Minute 720 endet die Schicht. Das Ereignis rechnet Erlös, Herstellkosten, Personal-, "
               "Logistik- und Zusatzkosten sowie den Schicht-DB aus den bis dahin eingelagerten Fahrrädern.")
    events.append(ende)

    # ---------- Flussdiagramm ----------
    bloecke: dict[str, tuple[str, float, float]] = {}

    def add(klasse: str, name: str, x: float, y: float, text: str, typ: str | None = "Fahrrad",
            keep: tuple[str, ...] = (), unten: bool = False) -> E._Element:
        b = clone(vorlage[klasse])
        clear_params(b, keep)
        settext(b, "Name", name)
        b.find("X").text = f"{x:g}"
        b.find("Y").text = f"{y:g}"
        # Einige Vorlagen (Delay aus Beer Distribution) sind unsichtbar gespeichert: immer sichtbar setzen
        b.find("PresentationFlag").text = "true"
        b.find("ShowLabel").text = "true"
        lab = b.find("Label")
        lab.find("X").text = "0"
        # Beschriftung abwechselnd über und unter dem Block, damit lange Namen sich nicht überdecken
        lab.find("Y").text = str(BLOCKHOEHE.get(klasse, 40) + 14) if unten else "-10"
        if typ is not None:
            set_generic(b, [typ] * len(b.findall("GenericParameterSubstitute")))
        # Seit Modell-v016 stehen die Beschreibungen als Arbeitsnotizen in notizen.py, text gilt nur ohne Notiz
        beschreibe(b, NOTIZEN.get(name, text))
        eos.append(b)
        bloecke[name] = (klasse, x, y)
        return b

    kanten: list[tuple[str, str, str, str]] = []

    def verbinde(a: str, pa: str, b: str, pb: str = "in") -> None:
        kanten.append((a, pa, b, pb))

    def station(s: str, x: float, y: float, vorher: tuple[str, str] | None) -> str:
        i = STATIONEN.index(s)
        st = d.STATIONEN[s]
        mat = f"{st.menge} × {st.material}" if st.material else "kein Material"
        regel = ("Welches Fahrrad als nächstes lackiert wird, bestimmt der Parameter regel (M7, waehleLack)."
                 if s == "S11" else "FIFO (R8).")
        b = add("Wait", f"warte{s}", x, y, f"Modul 1–3: Warteschlange vor {s} {st.bezeichnung}, unbegrenzt (R8). {regel} "
                f"Ein Fahrrad wird erst freigegeben, wenn Platz, Material ({mat}) und Personal da sind (R7, A10, A11). "
                f"Gesteuert von anfordern({i}) und beginnen({i}).")
        param(b, "maximumCapacity", "true")
        param(b, "onEnter", f"ankunft(agent, {i}); // {s}")
        b = add("Seize", f"belegePerson{s}", x + SCHRITT, y,
                f"Modul 3: {s} bindet Personen aus dem gemeinsamen Pool, eine im Ist, zwei mit Zusatzperson (R13, M1). "
                "Die Zuteilung in Anforderungsreihenfolge rechnet personalVerteilen() vorher aus (A11).",
                keep=("seizePolicy", "capacity"))
        param(b, "seizeFromOnePool", "true")
        param(b, "resourcePool", "personal")
        param(b, "resourceQuantity", f"bedarf[{i}]")
        param(b, "maximumCapacity", "true")
        param(b, "sendResources", "false")
        zeit = ("je Typ " + ", ".join(f"{d.SKU_NAME[k]} {z.minimum}/{z.modus}/{z.maximum}" for k, z in d.LACKZEIT.items())
                if s == "S11" else zeit_ausdruck(s))
        b = add("Delay", f"bearbeitung{s}", x + 2 * SCHRITT, y, f"Modul 1: Bearbeitung an {s} {st.bezeichnung}. Dauer {zeit} Minuten "
                "(Minimum/Modus/Maximum, R9–R12), mit Zusatzperson × 0,7 (M1). Ein Fahrrad zur Zeit (R6), "
                "mit zweitem Arbeitsplatz oder zweiter Kabine zwei (M2, M3). Die Zeit aus dem Datenblatt zieht "
                "ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet agent.dauer ab. "
                "Grund: Auslastung und Personalbindung werden ab Arbeitsbeginn gebucht, und die Sensitivitätsanalyse "
                "schaltet an S3, S6 und S10 zwischen Verteilungen um (A1, A2) und skaliert an S11 mit lackfaktor.", unten=True)
        param(b, "delayTime", "agent.dauer", ("TimeUnits", "MINUTE"))
        param(b, "maximumCapacity", "true")
        param(b, "onExit", f"arbeitsende(agent, {i}); // {s}")
        b = add("Release", f"gibPersonFrei{s}", x + 3 * SCHRITT, y, f"Modul 3: Die Person wird nach der Bearbeitung an {s} "
                "sofort wieder frei (R14). Danach werden wartende Anfragen bedient.")
        param(b, "onExit", f"personFreigegeben({i}); // {s}")
        ziel = "Fertigwarenlager" if s in ("S3", "S6", "S10") else "nächste Station"
        b = add("Delay", f"fahrtNach{s}", x + 4 * SCHRITT, y, f"Modul 1: Schienentransport von {s} zur {ziel}, feste Wegezeit "
                f"{st.wegezeit} Minuten, ohne Personal und ohne Kapazitätsgrenze (R15, A12).", unten=True)
        param(b, "delayTime", repr(float(st.wegezeit)), ("TimeUnits", "MINUTE"))
        param(b, "maximumCapacity", "true")
        if vorher is not None:
            verbinde(vorher[0], vorher[1], f"warte{s}")
        kette = [f"warte{s}", f"belegePerson{s}", f"bearbeitung{s}", f"gibPersonFrei{s}", f"fahrtNach{s}"]
        for a, b2 in zip(kette, kette[1:]):
            verbinde(a, "out", b2)
        return f"fahrtNach{s}"

    def text(name: str, inhalt: str, x: float, y: float, size: int = 12, bold: bool = False, code: str | None = None,
             farbe: str = "-16777216") -> None:
        pres.append(text_shape(text_tpl, name, inhalt, x, y, size, bold, farbe, code))

    # Bereiche (vier Module)
    for name, label, x, y, w, h, fill in (
        ("bereichProduktion", "Modul 1 · Produktionsfluss (drei Linien, gemeinsame Lackiererei S11)", 20, 40, 1560, 640, "-984833"),
        ("bereichLogistik", "Modul 2 · Material und Logistik (Bestellung, Gabelstapler, Zentrallager)", 20, 695, 1560, 145, "-659201"),
        ("bereichRessourcen", "Modul 3 · Ressourcen und Steuerung", 20, 855, 720, 140, "-1056776"),
        ("bereichBewertung", "Modul 4 · Bewertung (Kennzahlen bei Schichtende)", 760, 855, 820, 140, "-1052689"),
    ):
        pres.append(rect_shape(rect_tpl, name, x, y, w, h, fill))
        text("titel_" + name, label, x + 8, y + 6, 13, True)
    text("titelModell", "Fahrradmanufaktur Müller GmbH · Ist-Prozess (720 Minuten)", 20, 12, 16, True)

    # Linien vor der Lackiererei
    xs = 40
    vorlauf = {"city": ("S1", "S2"), "mtb": ("S4", "S5"), "ebike": ("S7", "S8")}
    zeilen_y = {"city": 100, "mtb": 185, "ebike": 270}
    for sku, (s1, s2) in vorlauf.items():
        y = zeilen_y[sku]
        name = "einsteuerung" + SKU_KLASSE[sku]
        b = add("Source", name, xs, y + 10, f"Modul 1: Einsteuerung {d.SKU_NAME[sku]}. Rahmen sind unbegrenzt vorhanden. "
                "Beim Start und immer wenn ein Fahrrad das Fertigwarenlager erreicht, startet ein neues (R4, A7). "
                "Aufruf über inject() in startSchicht() und imLager().")
        param(b, "arrivalType", "self.MANUAL")
        set_entity_param(b, "newEntity", entity_value(entity_tpl, fahrrad))
        param(b, "onExit", f"neuesFahrrad(agent, {d.SKUS.index(sku)});")
        k_ = SKU_KLASSE[sku]
        b = add("RestrictedAreaStart", "wipBereich" + k_, xs + 40, y, f"Modul 1: Beginn des WIP-Bereichs {d.SKU_NAME[sku]}. "
                f"Höchstens wip{k_} Fahrräder dieses Typs gleichzeitig im Prozess (R4, M6). Gezählt bis zum Fertigwarenlager "
                "(A8). entitiesInside() liefert den aktuellen WIP.", unten=True)
        param(b, "capacity", "wip" + k_)
        verbinde(name, "out", "wipBereich" + k_)
        letzte = station(s1, xs + 120, y, ("wipBereich" + k_, "out"))
        letzte = station(s2, xs + 660, y, (letzte, "out"))
        text("zeile_" + sku, d.SKU_NAME[sku], xs + 1100, y + 14, 12, True, farbe="-12490271")
        kanten.append((letzte, "out", "warteS11", "in"))

    # Lackiererei und Aufteilung nach Typ
    y11 = 365
    text("zeile_lack", "Lackiererei S11 (alle Typen, Reihenfolge nach Parameter regel)", 640, y11 + 5, 12, True, farbe="-12490271")
    nach11 = station("S11", 120, y11, None)
    b = add("SelectOutput5", "nachTyp", 540, y11 + 10, "Modul 1: Nach der Lackiererei fährt jedes Fahrrad auf seine eigene "
            "Linie zurück: Ausgang 1 Citybike → S3, 2 Mountainbike → S6, 3 E-Bike → S9 (R5).")
    param(b, "type", "self.TYPE_EXIT_NUMBER")
    param(b, "exitNumber", "agent.sku + 1")
    verbinde(nach11, "out", "nachTyp")

    # Linien nach der Lackiererei
    nachlauf = {"city": ["S3"], "mtb": ["S6"], "ebike": ["S9", "S10"]}
    for k, (sku, folge) in enumerate(nachlauf.items()):
        y = 455 + 75 * k
        text("zeile_nach_" + sku, d.SKU_NAME[sku] + " nach der Lackiererei", 260, y + 14, 12, True, farbe="-12490271")
        vorher: tuple[str, str] = ("nachTyp", f"out{k + 1}")
        xx = 610
        for s in folge:
            vorher = (station(s, xx, y, vorher), "out")
            xx += 5 * SCHRITT
        lager = "lager" + SKU_KLASSE[sku]
        ende_ = "wipEnde" + SKU_KLASSE[sku]
        b = add("RestrictedAreaEnd", ende_, xx, y, f"Modul 1: Ende des WIP-Bereichs {d.SKU_NAME[sku]}. Nach der letzten Wegezeit "
                "gibt das Fahrrad hier seinen WIP-Platz frei (A8).")
        param(b, "restrictedAreaStart", "wipBereich" + SKU_KLASSE[sku])
        b = add("Sink", lager, xx + 40, y + 10, f"Modul 1/4: Fertigwarenlager {d.SKU_NAME[sku]}. Ein Fahrrad zählt erst hier, nach der "
                "letzten Wegezeit (R3). imLager() steuert sofort das nächste Fahrrad ein (A7).", unten=True)
        param(b, "onEnter", "imLager(agent);")
        verbinde(vorher[0], vorher[1], ende_)
        verbinde(ende_, "out", lager)

    # ---------- Modul 2: Logistik ----------
    yl = 765
    b = add("Source", "neuerAuftrag", 40, yl + 10, "Modul 2: Eine Station hat bestellt (Bestand höchstens 2 Zyklen und kein offener "
            "Auftrag, R18, A9). Der Auftrag reiht sich in die Auftragsschlange ein.", typ="Nachschubauftrag")
    param(b, "arrivalType", "self.MANUAL")
    set_entity_param(b, "newEntity", entity_value(entity_tpl, auftrag))
    param(b, "onExit", "agent.station = wartendeBestellungen.removeFirst();")
    b = add("Seize", "belegeStapler", 150, yl, "Modul 2: Auftrag wartet auf den Gabelstapler. Aufträge werden in Eingangsreihenfolge "
            "bedient (R20).", typ="Nachschubauftrag", keep=("seizePolicy", "capacity"))
    param(b, "seizeFromOnePool", "true")
    param(b, "resourcePool", "stapler")
    param(b, "maximumCapacity", "true")
    param(b, "sendResources", "false")
    param(b, "onExit", "staplerStart(agent);")
    for name, x, minuten, txt in (
        ("fahrtZumZentrallager", 260, 5.0, "Modul 2: Stapler fährt vom Parkplatz zum Zentrallager (5 min, DB Folie 3). Das Zentrallager ist unbegrenzt (R21)."),
        ("beladenZentrallager", 370, 1.0, "Modul 2: Beladen am Zentrallager (1 min, DB Folie 3)."),
        ("fahrtZurStation", 480, 5.0, "Modul 2: Stapler fährt mit dem Material zur Station (5 min, DB Folie 3)."),
        ("entladenStation", 590, 1.0, "Modul 2: Entladen an der Station (1 min, DB Folie 3). Danach ist der Puffer vollständig aufgefüllt (R19, A3)."),
        ("rueckfahrtParkplatz", 700, 5.0, "Modul 2: Stapler fährt zurück zum Parkplatz (5 min, DB Folie 3). Zusammen 17 Minuten je Auftrag (R19)."),
    ):
        b = add("Delay", name, x, yl, txt, typ="Nachschubauftrag", unten=name in ("beladenZentrallager", "entladenStation"))
        param(b, "delayTime", repr(minuten), ("TimeUnits", "MINUTE"))
        param(b, "maximumCapacity", "true")
        if name == "entladenStation":
            param(b, "onExit", "auffuellen(agent);")
    b = add("Release", "gibStaplerFrei", 810, yl, "Modul 2: Der Auftrag ist abgeschlossen, wenn der Stapler am Parkplatz steht "
            "(R26, A3). Erst dann kostet er 20 € und die Station darf neu bestellen.", typ="Nachschubauftrag", unten=True)
    param(b, "onEnter", "auftragAbschliessen(agent);")
    b = add("Sink", "auftragErledigt", 920, yl + 10, "Modul 2: Ende des Nachschubauftrags.", typ="Nachschubauftrag")
    for a, b2 in (("neuerAuftrag", "belegeStapler"), ("belegeStapler", "fahrtZumZentrallager"),
                  ("fahrtZumZentrallager", "beladenZentrallager"), ("beladenZentrallager", "fahrtZurStation"),
                  ("fahrtZurStation", "entladenStation"), ("entladenStation", "rueckfahrtParkplatz"),
                  ("rueckfahrtParkplatz", "gibStaplerFrei"), ("gibStaplerFrei", "auftragErledigt")):
        verbinde(a, "out", b2)
    text("info_logistik", "Bestände je Station (Stück):", 1010, yl - 15, 11, True)
    text("bestaende", "", 1010, yl + 5, 11, code='"S1 " + bestand[0] + "  S2 " + bestand[1] + "  S3 " + bestand[2] + "  S4 " + bestand[3]'
         ' + "  S5 " + bestand[4] + "  S6 " + bestand[5] + "  S7 " + bestand[6] + "  S8 " + bestand[7] + "  S9 " + bestand[8]'
         ' + "  S10 " + bestand[9] + "   ·   abgeschlossene Aufträge: " + auftraegeAbgeschlossen')

    # ---------- Modul 3: Ressourcen ----------
    for name, kap, cls, x, txt in (
        ("personal", "pool", mitarbeiter, 600, "Modul 3: Gemeinsamer Personalpool (R13). Personen sind nur während der Bearbeitung "
         "gebunden (R14), Wechsel ohne Zeitverlust (A6), Zuteilung in Reihenfolge der Anforderung (A11)."),
        ("stapler", "zweiterStapler ? 2 : 1", gabelstapler, 665, "Modul 2/3: Ein Gabelstapler im Ist-Zustand (R19, R20). Maßnahme M4 "
         "(Parameter zweiterStapler) erhöht auf zwei."),
    ):
        b = add("ResourcePool", name, x, 950, txt, typ=None)
        param(b, "type", "self.RESOURCE_STATIC")
        param(b, "capacity", kap)
        set_entity_param(b, "newUnit", entity_value(unit_tpl, cls))
        param(b, "forceStatisticsCollection", "true")

    # ---------- Modul 4: Kennzahlen ----------
    text("kzZeit", "", 780, 885, 12, True, code='"Modellzeit: " + String.format("%.1f", time()) + " min von 720"')
    text("kzFertig", "", 780, 907, 12, code='"Im Fertigwarenlager: Citybike " + fertigBearbeitung[0].size() + " · Mountainbike " '
         '+ fertigBearbeitung[1].size() + " · E-Bike " + fertigBearbeitung[2].size() + "   (Datenblatt im Mittel 21,7 / 20,9 / 15,0)"')
    text("kzAuslastung", "", 780, 929, 12, code='"Auslastung bisher: Personal " + String.format("%.0f", 100 * personal.utilization()) '
         '+ " % · Stapler " + String.format("%.0f", 100 * stapler.utilization()) + " % · Lackiererei " '
         '+ String.format("%.0f", 100 * auslastungBisher(10)) + " %"')
    text("kzDB", "", 780, 951, 12, True, code='schichtAbgeschlossen ? "Schicht-DB: " + String.format("%,.2f", schichtDB) + " €  '
         '(Erlös " + String.format("%,.0f", erloes) + " − HK " + String.format("%,.0f", herstellkosten) + " − Personal " '
         '+ String.format("%,.0f", personalkosten) + " − Logistik " + String.format("%,.0f", logistikkosten) + ")" '
         ': "Schicht-DB: wird bei Minute 720 berechnet"')

    # ---------- Verbinder ----------
    for nr, (a, pa, b2, pb) in enumerate(kanten):
        ka, xa, ya = bloecke[a]
        kb, xb, yb = bloecke[b2]
        x0, y0 = xa + PORT[ka][pa][0], ya + PORT[ka][pa][1]
        x1, y1 = xb + PORT[kb][pb][0], yb + PORT[kb][pb][1]
        c = E.SubElement(conns, "Connector")
        E.SubElement(c, "Id").text = uid()
        E.SubElement(c, "Name").text = E.CDATA(f"verbindung{nr}")
        E.SubElement(c, "X").text = f"{x0:g}"
        E.SubElement(c, "Y").text = f"{y0:g}"
        lab = E.SubElement(c, "Label")
        E.SubElement(lab, "X").text = "10"
        E.SubElement(lab, "Y").text = "0"
        E.SubElement(c, "PublicFlag").text = "false"
        E.SubElement(c, "PresentationFlag").text = "true"
        E.SubElement(c, "ShowLabel").text = "false"
        for tag, item, port, klasse in (("Source", a, pa, ka), ("Target", b2, pb, kb)):
            r = E.SubElement(c, tag + "EmbeddedObjectReference")
            E.SubElement(r, "PackageName").text = E.CDATA(PKG)
            E.SubElement(r, "ClassName").text = E.CDATA("Main")
            E.SubElement(r, "ItemName").text = E.CDATA(item)
            r = E.SubElement(c, tag + "ConnectableItemReference")
            E.SubElement(r, "PackageName").text = E.CDATA(PML)
            E.SubElement(r, "ClassName").text = E.CDATA(klasse)
            E.SubElement(r, "ItemName").text = E.CDATA(port)
        pts = E.SubElement(c, "Points")
        dx, dy = x1 - x0, y1 - y0
        if dy == 0 and dx > 0:
            route = [(0.0, 0.0), (dx, 0.0)]
        elif dx >= 20:
            route = [(0.0, 0.0), (10.0, 0.0), (10.0, dy), (dx, dy)]
        else:  # zurück nach links: zwischen den Zeilen führen
            mitte = 50.0 if dy > 0 else dy / 2
            route = [(0.0, 0.0), (10.0, 0.0), (10.0, mitte), (dx - 10, mitte), (dx - 10, dy), (dx, dy)]
        for px, py in route:
            p = E.SubElement(pts, "Point")
            E.SubElement(p, "X").text = f"{px:g}"
            E.SubElement(p, "Y").text = f"{py:g}"

    # ---------- Experiment Simulation (für Kevin) ----------
    exp = root.find(".//SimulationExperiment")
    settext(exp, "PresentationProperties/Title", "Fahrradmanufaktur : Ist-Prozess")
    exp.find("SelectionModeForSimultaneousEvents").text = "FIFO"
    exp.find("RandomNumberGenerationType").text = "fixedSeed"
    exp.find("SeedValue").text = "1"
    exp.find("BypassInitialScreen").text = "true"
    zeitp = exp.find("ModelTimeProperties")
    settext(zeitp, "StopOption", "Stop at specified time")
    settext(zeitp, "FinalTime", repr(float(d.SCHICHT_MIN)))
    startbildschirm(exp, text_tpl, rect_tpl)
    beschreibe(exp, "Einzelne Schicht über 720 Minuten. Der Startbildschirm setzt Maßnahmen, Regel der Lackiererei und "
               "Startwert und prüft die Eingaben, bevor das Modell startet.")
    rc = root.find("Model/RunConfiguration/ModelTimeProperties")
    settext(rc, "StopOption", "Stop at specified time")
    settext(rc, "FinalTime", repr(float(d.SCHICHT_MIN)))
    root.find("Model/Experiments").append(vergleichsexperiment(t, text_tpl))
    root.find("Model/Experiments").append(vergleichsexperiment(t, text_tpl, personal=True))
    root.find("Model/Experiments").append(tabellen_experiment(
        t, text_tpl, "Sollkonzept", "Sollkonzept", "Variante", sollkonzept_zeilen(),
        "Empfehlung gegen Ist, dann je Zeile eine Stellgröße der Empfehlung verändert (Bestandteile, Regeln, "
        "Personal-Sweetspot Soll, Zusatzinvestitionen).", "Ist (Empfehlung) bzw. Empfehlung (alle anderen)"))
    root.find("Model/Experiments").append(tabellen_experiment(
        t, text_tpl, "Sensitivitaet", "Sensitivität", "Bedingung · Variante", sensitivitaet_zeilen(),
        "Je Bedingung Ist und Empfehlung. Δ der Empfehlung zum Ist unter derselben Bedingung.",
        "Ist unter derselben Bedingung"))
    # Suchweg der Empfehlung (U04): alle drei Stufen der Vorauswahl als ein Experiment, im Modell nachrechenbar
    root.find("Model/Experiments").append(such_experiment(t, text_tpl, gespeichertes_suchergebnis()))
    from gruppenprojekt.modell import halle  # Paket 6: Halle, 3D, Diagramme (nur Darstellung)
    halle.einbauen(t)
    from gruppenprojekt.modell import bordmittel  # Klassencode → Variablen, Collections, Funktionen im Editor
    bordmittel.ueberfuehren(main)
    return t


# ---------------------------------------------------------------------------- Startbildschirm (Paket 4)
STARTFELDER: dict[str, tuple[str, str, str]] = {
    # Main-Parameter: (Variable im Experiment, Typ, Ausdruck für den Parameter)
    "pool": ("ePool", "String", "Integer.parseInt(ePool.trim())"),
    "wipCity": ("eWipCity", "int", "eWipCity"),
    "wipMtb": ("eWipMtb", "int", "eWipMtb"),
    "wipEbike": ("eWipEbike", "int", "eWipEbike"),
    "regel": ("eRegel", "int", "Main.REGELN[eRegel]"),
    "zusatzpersonen": ("eZusatz", "String", "eZusatz.trim()"),
    "zweiterArbeitsplatz": ("eZweiter", "String", "zweiterAusWahl()"),
    "zweiteKabine": ("eKabine", "boolean", "eKabine"),
    "zweiterStapler": ("eStapler", "boolean", "eStapler"),
    "puffer10": ("ePuffer", "boolean", "ePuffer"),
    "startwert": ("eStart", "String", "Long.parseLong(eStart.trim())"),
}


def startwerte(p: Parameter, startwert: int) -> dict[str, str]:
    """Anfangswerte der Startbildschirm-Variablen für ein Szenario (Java-Ausdrücke)."""
    return {"ePool": java_text(str(p.pool)), "eWipCity": str(p.wip[0]), "eWipMtb": str(p.wip[1]), "eWipEbike": str(p.wip[2]),
            "eRegel": str(["fifo", "kuerzeste", "db_lackminute", "absatz"].index(p.prioritaet)),
            "eZusatz": java_text(zusatz_text(p)), "eZweiter": java_text(p.zweiter_arbeitsplatz or "keiner"),
            "eKabine": str(p.zweite_kabine).lower(), "eStapler": str(p.zweiter_stapler).lower(),
            "ePuffer": str(p.puffer_10).lower(), "eStart": java_text(str(startwert)), "meldung": '""'}


STARTCODE: str = """
// Startbildschirm. Prüft alle Eingaben vor dem Start.
public String pruefeStart() {
  int p;
  try { p = Integer.parseInt(ePool.trim()); } catch (NumberFormatException e) { return "Personalpool: bitte eine ganze Zahl eingeben."; }
  try { Long.parseLong(eStart.trim()); } catch (NumberFormatException e) { return "Startwert: bitte eine ganze Zahl eingeben."; }
  return Main.pruefeEingaben(p, eWipCity, eWipMtb, eWipEbike, Main.REGELN[eRegel], eZusatz, zweiterAusWahl());
}

public String zweiterAusWahl() { return eZweiter.equals("keiner") ? "" : eZweiter; }

public double kostenAusWahl() {
  return pruefeStart() == null ? Main.massnahmenKosten(eZusatz, zweiterAusWahl(), eKabine, eStapler, ePuffer) : Double.NaN;
}

public void starten() {
  String f = pruefeStart();
  if (f != null) { meldung = f; return; }
  meldung = "";
  run();
  getPresentation().setPresentable( getEngine().getRoot() );
}

public void vorgabeSetzen(int i) {
  if (i < 0) return;
  ePool = String.valueOf(Main.VORGABE_POOL[i]); eingabePool.setText(ePool);
  eWipCity = Main.VORGABE_WIP[i][0]; reglerWipCity.setValue(eWipCity);
  eWipMtb = Main.VORGABE_WIP[i][1]; reglerWipMtb.setValue(eWipMtb);
  eWipEbike = Main.VORGABE_WIP[i][2]; reglerWipEbike.setValue(eWipEbike);
  eRegel = java.util.Arrays.asList(Main.REGELN).indexOf(Main.VORGABE_REGEL[i]); wahlRegel.setValue(eRegel);
  eZusatz = Main.VORGABE_ZUSATZ[i]; eingabeZusatz.setText(eZusatz);
  eZweiter = Main.VORGABE_ZWEITER[i].isEmpty() ? "keiner" : Main.VORGABE_ZWEITER[i]; wahlZweiter.setValue(eZweiter);
  eKabine = Main.VORGABE_KABINE[i]; kastenKabine.setSelected(eKabine);
  eStapler = Main.VORGABE_STAPLER[i]; kastenStapler.setSelected(eStapler);
  ePuffer = Main.VORGABE_PUFFER[i]; kastenPuffer.setSelected(ePuffer);
  meldung = "";
}
"""


def _steuerelement(vorlage: E._Element, name: str, x: float, y: float, breite: int, hoehe: int | None = None) -> E._Element:
    c = clone(vorlage)
    settext(c, "Name", name)
    c.find("X").text = f"{x:g}"
    c.find("Y").text = f"{y:g}"
    bp = c.find("BasicProperties")
    bp.set("Width", str(breite))
    if hoehe is not None:
        bp.set("Height", str(hoehe))
    for tag in ("VisibleCode", "EnableExpression", "ActionCode"):
        for el in bp.findall(tag):
            bp.remove(el)
    ext = c.find("ExtendedProperties")
    for tag in ("DefaultValueCode", "Button", "Link", "LinkTo", "Editable", "LabelText", "Orientation", "MinValue", "MaxValue"):
        for el in ext.findall(tag):
            ext.remove(el)
    return c


def _aktion(c: E._Element, code: str) -> None:
    bp = c.find("BasicProperties")
    a = E.SubElement(bp, "ActionCode")
    a.text = E.CDATA(code)


def _verknuepfe(c: E._Element, variable: str) -> None:
    ext = c.find("ExtendedProperties")
    E.SubElement(ext, "LinkTo").text = "true"
    E.SubElement(ext, "Link").text = variable


def startbildschirm(exp: E._Element, text_tpl: E._Element, rect_tpl: E._Element) -> None:
    pallet, conv, kitchen, interaktiv, netz = (parse(x) for x in (PALLET, CONVEY, KITCHEN, INTERAKTIV, NETZ))
    expvar_tpl = pallet.xpath("//SimulationExperiment//Variable[Name='numberOfAVG']")[0]
    slider_tpl = pallet.xpath("//SimulationExperiment//Control[@Type='Slider'][Name='slider']")[0]
    button_tpl = conv.xpath("//ActiveObjectClass[Name='Main']//Control[Name='button']")[0]
    check_tpl = kitchen.xpath("//Control[@Type='CheckBox'][Name='cbOlives']")[0]
    edit_tpl = interaktiv.xpath("//Control[@Type='EditBox'][Name='editbox']")[0]
    combo_tpl = interaktiv.xpath("//Control[@Type='ComboBox'][Name='comboRRVars']")[0]
    radio_tpl = netz.xpath("//Control[@Type='RadioButtons'][Name='radioLayoutType']")[0]

    exp.find("BypassInitialScreen").text = "false"
    ac = exp.find("AdditionalClassCode")
    if ac is None:
        ac = E.Element("AdditionalClassCode")
        exp.find("Name").addnext(ac)
    ac.text = E.CDATA(STARTCODE)
    epres = exp.find("Presentation")
    for c in list(epres):
        epres.remove(c)
    ev = exp.find("Variables")
    if ev is None:
        ev = E.Element("Variables")
        exp.insert(list(exp).index(epres), ev)
    ist = startwerte(Parameter(), 1)
    typen = {v_: typ for v_, typ, _ in STARTFELDER.values()} | {"meldung": "String"}
    for i, (var, init) in enumerate(ist.items()):
        x = clone(expvar_tpl)
        settext(x, "Name", var)
        x.find("X").text = "-260"
        x.find("Y").text = str(60 + 30 * i)
        settext(x, "Properties/Type", typen[var])
        settext(x, "Properties/InitialValue/Code", init)
        ev.append(x)
    eparams = exp.find("Parameters")
    for c in list(eparams):
        eparams.remove(c)
    for name, (_, _, ausdruck) in STARTFELDER.items():
        ep = E.SubElement(eparams, "Parameter")
        settext(ep, "ParameterName", name)
        pv = E.SubElement(ep, "ParameterValue", Class="CodeValue")
        settext(pv, "Code", ausdruck)

    def t(name: str, inhalt: str, x: float, y: float, size: int = 12, bold: bool = False, code: str | None = None,
          farbe: str = "-16777216") -> None:
        epres.append(text_shape(text_tpl, name, inhalt, x, y, size, bold, farbe, code))

    epres.append(rect_shape(rect_tpl, "rahmenStart", 20, 20, 900, 640, "-984833"))
    t("titelStart", "Fahrradmanufaktur Müller GmbH · Maßnahmen und Regeln wählen", 40, 35, 20, True)
    t("hinweisStart", "Eine Schicht über 720 Minuten. Voreinstellung wählen oder Werte einzeln setzen. "
      "Ungültige Eingaben werden vor dem Start gemeldet.", 40, 70, 12)
    t("lVorgabe", "Voreinstellung", 40, 105, 12, True)
    c = _steuerelement(combo_tpl, "wahlVorgabe", 40, 122, 330, 24)
    ext = c.find("ExtendedProperties")
    E.SubElement(ext, "Editable").text = "false"
    for name in NAMEN.values():
        E.SubElement(ext, "Button").text = E.CDATA(name)
    E.SubElement(ext, "LinkTo").text = "false"
    _aktion(c, "vorgabeSetzen(java.util.Arrays.asList(Main.VORGABE_NAME).indexOf(value));")
    epres.append(c)

    # linke Spalte: Personal, WIP, Startwert
    t("lPool", "Personalpool (Personen, je 720 €/Schicht)", 40, 165, 12, True)
    c = _steuerelement(edit_tpl, "eingabePool", 40, 182, 120, 22)
    _verknuepfe(c, "ePool")
    epres.append(c)
    for k, (var, label) in enumerate((("eWipCity", "Citybike"), ("eWipMtb", "Mountainbike"), ("eWipEbike", "E-Bike"))):
        y = 245 + 55 * k
        t("l" + var, f"WIP-Limit {label} (3 bis 6)", 40, y - 18, 12, True)
        c = _steuerelement(slider_tpl, "regler" + var[1:], 40, y, 220, 30)
        ext = c.find("ExtendedProperties")
        E.SubElement(ext, "Orientation").text = "HORIZONTAL"
        E.SubElement(ext, "MinValue").text = "3"
        E.SubElement(ext, "MaxValue").text = "6"
        _verknuepfe(c, var)
        epres.append(c)
        t("w" + var, "", 275, y + 6, 13, True, code=f"String.valueOf({var})")
    t("lStart", "Startwert (ganze Zahl, gleicher Wert = gleiche Schicht)", 40, 412, 12, True)
    c = _steuerelement(edit_tpl, "eingabeStart", 40, 430, 120, 22)
    _verknuepfe(c, "eStart")
    epres.append(c)

    # rechte Spalte: Regel und Maßnahmen
    t("lRegel", "Reihenfolge in der Lackiererei S11 (M7)", 480, 165, 12, True)
    c = _steuerelement(radio_tpl, "wahlRegel", 480, 182, 400, 88)
    ext = c.find("ExtendedProperties")
    E.SubElement(ext, "Orientation").text = "VERTICAL"
    for name in ("FIFO, wer zuerst kommt (Ist)", "kürzeste mittlere Lackierzeit zuerst", "höchster DB je Lackierminute zuerst",
                 "DB je Lackierminute, Typ nach 30 Lackierungen hinten an"):
        E.SubElement(ext, "Button").text = E.CDATA(name)
    _verknuepfe(c, "eRegel")
    epres.append(c)
    t("lZusatz", f"Zusätzliche Person an (M1, je {eur('zusatzperson')}), z. B. S8;S11", 480, 290, 12, True)
    c = _steuerelement(edit_tpl, "eingabeZusatz", 480, 307, 200, 22)
    _verknuepfe(c, "eZusatz")
    epres.append(c)
    t("lZweiter", f"Zweiter Arbeitsplatz (M2, {eur('zweiter_arbeitsplatz')})", 480, 350, 12, True)
    c = _steuerelement(combo_tpl, "wahlZweiter", 480, 367, 120, 24)
    ext = c.find("ExtendedProperties")
    E.SubElement(ext, "Editable").text = "false"
    for name in ["keiner"] + STATIONEN[:10]:
        E.SubElement(ext, "Button").text = E.CDATA(name)
    _verknuepfe(c, "eZweiter")
    epres.append(c)
    for k, (name, var, label) in enumerate((("kastenKabine", "eKabine", f"Zweite Lackierkabine (M3, {eur('zweite_kabine')})"),
                                            ("kastenStapler", "eStapler", f"Zweiter Gabelstapler (M4, {eur('zweiter_stapler')})"),
                                            ("kastenPuffer", "ePuffer", f"Pufferlager 10 statt 5 Zyklen (M5, {eur('puffer_10')})"))):
        c = _steuerelement(check_tpl, name, 480, 410 + 30 * k, 400, 26)
        ext = c.find("ExtendedProperties")
        lt = E.Element("LabelText")
        lt.text = E.CDATA(label)
        ext.find("Font").addnext(lt)
        _verknuepfe(c, var)
        epres.append(c)

    t("kostenStart", "", 40, 520, 13, True,
      code='Double.isNaN(kostenAusWahl()) ? "Maßnahmenkosten je Schicht: Eingabe prüfen" '
           ': "Maßnahmenkosten je Schicht: " + String.format("%,.0f", kostenAusWahl()) + " €"')
    t("meldungStart", "", 40, 545, 13, True, code="meldung", farbe="-3407872")
    c = _steuerelement(button_tpl, "startKnopf", 40, 580, 220, 32)
    ext = c.find("ExtendedProperties")
    lt = E.Element("LabelText")
    lt.text = E.CDATA("Eingaben prüfen und starten")
    ext.find("Font").addnext(lt)
    _aktion(c, "starten();")
    epres.append(c)
    t("hinweisVergleich", "Für den Vergleich aller Voreinstellungen mit Konfidenzintervallen das Experiment "
      "„Massnahmenvergleich“ starten.", 290, 590, 11)
    t("hinweisSuche", "Wie die Empfehlung gefunden wurde: Experiment „Kombinationssuche“ (Ergebnis sofort sichtbar, "
      "eigener Start dauert mehrere Stunden), danach Sollkonzept.", 40, 630, 11)


# ---------------------------------------------------------------------------- Maßnahmenvergleich (Paket 4)
VERGLEICHCODE: str = """
// Maßnahmenvergleich. Jede Voreinstellung läuft mit denselben Startwerten 1..N
// (gemeinsame Zufallszahlen). Der Unterschied zum Ist wird daher je Startwert gepaart ausgewertet.
public static final int N = %(n)d;
public static final String[] ZEILEN = %(zeilen)s;
public static final int[] BEZUG = %(bezug_liste)s;   // Bezugszeile der gepaarten Differenz je Zeile
public static final double T_975 = %(t)r;   // t-Quantil 97,5 %% bei N − 1 Freiheitsgraden
public double[][] db = new double[ZEILEN.length][N];
public double[][] stueck = new double[ZEILEN.length][N];
public int fertigeLaeufe = 0;

public void sammle(Main m, int index) {
  int sz = index / N, r = index %% N;
  db[sz][r] = m.schichtDB;
  stueck[sz][r] = m.fertigBearbeitung[0].size() + m.fertigBearbeitung[1].size() + m.fertigBearbeitung[2].size();
  fertigeLaeufe++;
}

public static double mittel(double[] x) { double s = 0; for (double a : x) s += a; return s / x.length; }
public static double halbbreite(double[] x) {
  double m = mittel(x), q = 0;
  for (double a : x) q += (a - m) * (a - m);
  return T_975 * Math.sqrt(q / (x.length - 1)) / Math.sqrt(x.length);
}

/** Eine Tabellenspalte als Text mit Zeilenumbrüchen. Spalten statt Leerzeichen, weil die Oberfläche keine Festbreitenschrift garantiert. */
public String spalte(int k) {
  if (fertigeLaeufe < db.length * N) return k == 0 ? "Läufe fertig: " + fertigeLaeufe + " von " + (db.length * N) : "";
  StringBuilder b = new StringBuilder(new String[] {"%(kopf)s", "Schicht-DB € (95 %% Konfidenz)", "Fahrräder", "%(bezug)s"}[k]);
  for (int s = 0; s < db.length; s++) {
    double[] diff = new double[N];
    for (int r = 0; r < N; r++) diff[r] = db[s][r] - db[BEZUG[s]][r];
    b.append("\\n").append(k == 0 ? ZEILEN[s]
      : k == 1 ? String.format("%%,.0f ± %%,.0f", mittel(db[s]), halbbreite(db[s]))
      : k == 2 ? String.format("%%.1f", mittel(stueck[s]))
      : s == BEZUG[s] ? "—" : String.format("%%+,.0f ± %%,.0f", mittel(diff), halbbreite(diff)));
  }
  return b.toString();
}
"""


def vergleichsexperiment(t: E._ElementTree, text_tpl: E._Element, personal: bool = False) -> E._Element:
    """ParameterVariation mit gemeinsamen Startwerten 1..N je Zeile.

    Maßnahmenvergleich: alle Voreinstellungen. Personalvergleich: Pool 2–8, sonst Ist (Personal-Sweetspot).
    """
    root = t.getroot()
    main = root.xpath("//ActiveObjectClass[Name='Main']")[0]
    pids = {p.findtext("Name"): p.findtext("Id") for p in main.findall("Variables/Variable[@Class='Parameter']")}
    n = VERGLEICH_REPLIKATIONEN
    if personal:
        name, titel, kopf = "Personalvergleich", "Personalvergleich", "Personalpool (sonst Ist)"
        zeilen = [f"{k} Personen" for k in PERSONAL_POOLS]
        bezug = PERSONAL_POOLS.index(d.POOL)
        ausdruck = anylogic_werte(Parameter()) | {"pool": f"{PERSONAL_POOLS[0]} + index / {n}"}
        assert list(PERSONAL_POOLS) == list(range(PERSONAL_POOLS[0], PERSONAL_POOLS[-1] + 1))
    else:
        name, titel, kopf = "Massnahmenvergleich", "Maßnahmenvergleich", "Voreinstellung"
        zeilen, bezug = list(NAMEN.values()), 0
        ausdruck = {
            "pool": f"Main.VORGABE_POOL[index / {n}]", "wipCity": f"Main.VORGABE_WIP[index / {n}][0]",
            "wipMtb": f"Main.VORGABE_WIP[index / {n}][1]", "wipEbike": f"Main.VORGABE_WIP[index / {n}][2]",
            "regel": f"Main.VORGABE_REGEL[index / {n}]", "zusatzpersonen": f"Main.VORGABE_ZUSATZ[index / {n}]",
            "zweiterArbeitsplatz": f"Main.VORGABE_ZWEITER[index / {n}]", "zweiteKabine": f"Main.VORGABE_KABINE[index / {n}]",
            "zweiterStapler": f"Main.VORGABE_STAPLER[index / {n}]", "puffer10": f"Main.VORGABE_PUFFER[index / {n}]",
        } | IST_SENSITIVITAET
    ausdruck |= {"startwert": f"1L + index % {n}", "laufIndex": "index", "protokoll": "0"}
    pv = _pv_grundgeruest(main, pids, ausdruck, len(zeilen) * n, name)
    code = pv.find("AdditionalClassCode")
    code.text = E.CDATA(VERGLEICHCODE % {"n": n, "t": T_975, "zeilen": java_liste([java_text(z) for z in zeilen]),
                                         "kopf": kopf, "bezug": f"Δ DB zu „{zeilen[bezug]}“ (95 % Konfidenz)",
                                         "bezug_liste": java_liste([bezug] * len(zeilen))}
                        + f"public static final int PRUEF_ANZAHL = {len(zeilen) * n};\n" + EXPORT_CODE)
    settext(pv, "AfterSimulationRunCode", "sammle(root, root.laufIndex);\npruefZeile(root);")
    settext(pv.find("PresentationProperties"), "Title", f"Fahrradmanufaktur : {titel}")
    beschreibe(pv, f"{len(zeilen)} Zeilen × {n} Replikationen mit gemeinsamen Startwerten 1–{n}. "
               f"Zeigt Schicht-DB mit 95-%-Konfidenzintervall und den gepaarten Unterschied zu „{zeilen[bezug]}“.")
    praes = pv.find("Presentation")
    praes.append(text_shape(text_tpl, "titelVergleich", f"{titel} · {len(zeilen)} Varianten × {n} Schichten, "
                            "gleiche Startwerte für alle", 30, 20, 16, True))
    for k, x in enumerate((30, 360, 540, 640)):
        praes.append(text_shape(text_tpl, f"spalteVergleich{k}", "", x, 60, 12, False, code=f"spalte({k})"))
    praes.append(text_shape(text_tpl, "hinweisVergleich", "Δ: gepaarter Unterschied je Startwert. "
                            "Intervall ohne 0 = gesicherte Änderung.", 30, 95 + 15 * (len(zeilen) + 1), 11))
    return pv


def tabellen_experiment(t: E._ElementTree, text_tpl: E._Element, name: str, titel: str, kopf: str,
                        zeilen: list[tuple[str, str, Parameter, str]], beschreibung: str, bezugstext: str,
                        n: int = VERGLEICH_REPLIKATIONEN, erster_start: int = 1, t975: float = T_975) -> E._Element:
    """Paket 5: beliebige Szenariozeilen × N Replikationen, gemeinsame Startwerte, Δ je Zeile zu ihrer Bezugszeile.

    Startwerte erster_start … erster_start + n − 1 (Suche: neue Startwerte je Stufe, damit Auswahl und Bewertung getrennt sind).

    Die Parameter stehen als Felder P_<parameter>[zeile] im Experiment, der Ausdruck je Lauf ist P_<parameter>[index / N].
    """
    root = t.getroot()
    main = root.xpath("//ActiveObjectClass[Name='Main']")[0]
    params = main.findall("Variables/Variable[@Class='Parameter']")
    pids = {x.findtext("Name"): x.findtext("Id") for x in params}
    typen = {x.findtext("Name"): x.findtext("Properties/Type") for x in params}
    keys = [z[0] for z in zeilen]
    werte = [anylogic_werte(z[2]) for z in zeilen]
    felder = [f"public static final {typen[k]}[] P_{k} = {java_liste([w[k] for w in werte])};" for k in werte[0]]
    ausdruck = {k: f"P_{k}[index / {n}]" for k in werte[0]} | {"startwert": f"{erster_start}L + index % {n}",
                                                               "laufIndex": "index", "protokoll": "0"}
    pv = _pv_grundgeruest(main, pids, ausdruck, len(zeilen) * n, name)
    code = pv.find("AdditionalClassCode")
    code.text = E.CDATA(VERGLEICHCODE % {"n": n, "t": t975, "zeilen": java_liste([java_text(z[1]) for z in zeilen]),
                                         "kopf": kopf, "bezug": "Δ DB zur Bezugszeile (95 % Konfidenz)",
                                         "bezug_liste": java_liste([keys.index(z[3]) for z in zeilen])}
                        + "\n".join(felder) + f"\npublic static final int PRUEF_ANZAHL = {len(zeilen) * n};\n" + EXPORT_CODE)
    settext(pv, "AfterSimulationRunCode", "sammle(root, root.laufIndex);\npruefZeile(root);")
    settext(pv.find("PresentationProperties"), "Title", f"Fahrradmanufaktur : {titel}")
    beschreibe(pv, f"{len(zeilen)} Zeilen × {n} Replikationen mit gemeinsamen Startwerten {erster_start}–{erster_start + n - 1}. "
               f"{beschreibung}")
    praes = pv.find("Presentation")
    praes.append(text_shape(text_tpl, "titelVergleich", f"{titel} · {len(zeilen)} Varianten × {n} Schichten, "
                            "gleiche Startwerte für alle", 30, 20, 16, True))
    for k, x in enumerate((30, 360, 540, 640)):
        praes.append(text_shape(text_tpl, f"spalteVergleich{k}", "", x, 60, 12, False, code=f"spalte({k})"))
    praes.append(text_shape(text_tpl, "hinweisVergleich", f"Δ: gepaarter Unterschied je Startwert zu {bezugstext}. "
                            "Intervall ohne 0 = gesicherte Änderung.", 30, 95 + 15 * (len(zeilen) + 1), 11))
    return pv


def _pv_grundgeruest(main: E._Element, pids: dict[str, str], ausdruck: dict[str, str], anzahl: int, name: str) -> E._Element:
    pv = clone(parse(PV_VORLAGE).getroot().find(".//ParamVariationExperiment"))
    pv.set("ActiveObjectClassId", main.findtext("Id"))
    settext(pv, "Name", name)
    for tag in ("Description", "Import", "Variables", "Functions", "Connectivity", "FreeformParamValue", "RangeVariationParamValue"):
        for el in pv.findall(tag):
            pv.remove(el)
    praes = pv.find("Presentation")
    for el in list(praes):
        praes.remove(el)
    praes.text = None
    code = E.Element("AdditionalClassCode")
    pv.find("Name").addnext(code)
    setup = E.Element("InitialSetupCode")
    setup.text = E.CDATA('if (System.getenv("ANYLOGIC_RESULT_PATH") != null) { run(); }')
    pv.find("CommandLineArguments").addnext(setup)
    pv.find("AllowParallelEvaluations").text = "false"
    pv.find("UseFreeformParameters").text = "true"
    pv.find("NumberOfRuns").text = str(anzahl)
    sel = pv.find("SelectionModeForSimultaneousEvents")
    if sel is not None:
        sel.text = "FIFO"
    assert set(ausdruck) == set(pids), (sorted(ausdruck), sorted(pids))
    anker = pv.find("NumberOfRuns")
    for pname, expr in ausdruck.items():
        f = E.Element("FreeformParamValue")
        E.SubElement(f, "Id").text = pids[pname]
        wert = E.SubElement(f, "Expression", Class="CodeValue")
        settext(wert, "Code", expr)
        anker.addnext(f)
        anker = f
    for pname in ausdruck:
        r = E.Element("RangeVariationParamValue")
        E.SubElement(r, "Id").text = pids[pname]
        E.SubElement(r, "Type").text = "FIXED"
        anker.addnext(r)
        anker = r
    zeitp = pv.find("ModelTimeProperties")
    settext(zeitp, "StopOption", "Stop at specified time")
    settext(zeitp, "FinalTime", repr(float(d.SCHICHT_MIN)))
    return pv


def fuer_lieferung(t: E._ElementTree) -> E._ElementTree:
    """Abgabefassung: Kopie ohne den Prüfcode der Experimente (Ergebnisexport, Autostart, Fehlerdatei).

    Die Modelllogik bleibt unberührt, geändert werden nur die Parametervariations-Experimente.
    """
    lief = copy.deepcopy(t)
    for pv in lief.xpath("//ParamVariationExperiment"):
        code = pv.find("AdditionalClassCode")
        text = code.text
        assert EXPORT_CODE in text, pv.findtext("Name")
        text = text.replace(EXPORT_CODE, "")
        text = re.sub(r"\npublic static final int PRUEF_ANZAHL = \d+;\n", "\n", text)
        code.text = E.CDATA(text.rstrip() + "\n")
        nach = pv.find("AfterSimulationRunCode")
        nach.text = E.CDATA(nach.text.replace("\npruefZeile(root);", ""))
        setup = pv.find("InitialSetupCode")
        if setup is not None:
            pv.remove(setup)
    return lief


# ---------------------------------------------------------------------------- Suchweg der Empfehlung (U04)
SUCHCODE: str = """
// ===== Kombinationssuche: wie die Empfehlung gefunden wurde (drei Stufen in einem Experiment) =====
// Stufe 1 Raster: jede Kombination aus Regel × Pool × Zusatzperson S11 × zweiter Kabine × zweitem Stapler
//   × Puffer 10 × WIP Citybike × WIP Mountainbike × WIP E-Bike, je N1 Schichten (Startwerte 1 bis N1).
// Stufe 2 Nachbewertung: Ist und die TOP besten aus Stufe 1 auf neuen Startwerten. Trennt Auswahl und Bewertung,
//   damit kein Glückstreffer gewinnt. Die beste Kombination wird zur Empfehlung.
// Stufe 3 Nachbarn: jede Kombination, die sich in genau einer Stellgröße von der Empfehlung unterscheidet, auch
//   außerhalb des Rasters (Zusatzperson oder zweiter Arbeitsplatz an jeder Station), wieder auf neuen Startwerten.
// Die Läufe laufen nacheinander. Stufe 2 und 3 werden erst festgelegt, wenn die Stufe davor fertig ist.
public static final String[] REGELN = __REGELN__;
public static final String[] REGEL_NAME = __REGEL_NAME__;
public static final String[] STATION = __STATION__;
public static final java.util.Locale DE = java.util.Locale.GERMANY;   // Tausenderpunkt wie im gespeicherten Ergebnis
public static final String[] TYP = {"Citybike", "Mountainbike", "E-Bike"};
public static final int[] POOLS = __POOLS__;
public static final int[] WIPS = __WIPS__;
public static final int[] STELLEN = __STELLEN__;        // Anzahl der Werte je Stellgröße im Raster
public static final int KOMBINATIONEN = __KOMBINATIONEN__;
public static final int IST = __IST__;                  // Nummer der Ist-Kombination im Raster
public static final int TOP = __TOP__;
public static final int N1 = __N1__, START1 = __START1__, N2 = __N2__, START2 = __START2__, N3 = __N3__, START3 = __START3__;
public static final int MAX_NACHBARN = __MAXNB__;       // Platz für Stufe 3; ungenutzte Zeilen rechnen die Empfehlung
public static final double T99 = __T99__;              // t-Quantil 97,5 % bei 99 Freiheitsgraden
public static final int R1 = KOMBINATIONEN * N1, R2 = (TOP + 1) * N2, R3 = (MAX_NACHBARN + 1) * N3;
public static final int LAEUFE = R1 + R2 + R3;

// Eine Kombination: {Regel, Pool, Zusatzpersonen als Bitmaske S1..S11, zweiter Arbeitsplatz (-1 = keiner),
//                    zweite Kabine, zweiter Stapler, Puffer 10, WIP Citybike, WIP Mountainbike, WIP E-Bike}
public static final int REGEL = 0, POOL = 1, ZUSATZ = 2, PLATZ = 3, KABINE = 4, STAPLER = 5, PUFFER = 6, WIP = 7;

/** Wert der Stellgröße k (0 = Regel bis 8 = WIP E-Bike) in Rasterkombination kombi, wie ein Zählwerk. */
public static int stelle(int kombi, int k) {
  int teiler = 1;
  for (int j = k + 1; j < STELLEN.length; j++) teiler *= STELLEN[j];
  return (kombi / teiler) % STELLEN[k];
}

public static int[] ausRaster(int kombi) {
  return new int[] {stelle(kombi, 0), POOLS[stelle(kombi, 1)], stelle(kombi, 2) == 1 ? 1 << 10 : 0, -1,
      stelle(kombi, 3), stelle(kombi, 4), stelle(kombi, 5),
      WIPS[stelle(kombi, 6)], WIPS[stelle(kombi, 7)], WIPS[stelle(kombi, 8)]};
}

/** Lesbarer Name, z. B. „Pool 7 · Absatzgrenze · +S11 · Puffer 10 · WIP 6/3/5“. */
public static String name(int[] k) {
  String s = "Pool " + k[POOL] + " · " + REGEL_NAME[k[REGEL]];
  for (int i = 0; i < 11; i++) if ((k[ZUSATZ] >> i & 1) == 1) s += " · +" + STATION[i];
  if (k[PLATZ] >= 0) s += " · 2. Platz " + STATION[k[PLATZ]];
  if (k[KABINE] == 1) s += " · 2. Kabine";
  if (k[STAPLER] == 1) s += " · 2. Stapler";
  if (k[PUFFER] == 1) s += " · Puffer 10";
  return s + " · WIP " + k[WIP] + "/" + k[WIP + 1] + "/" + k[WIP + 2];
}

/** Text für den Parameter zusatzpersonen, z. B. „S8;S11“. */
public static String zusatzText(int maske) {
  String s = "";
  for (int i = 0; i < 11; i++) if ((maske >> i & 1) == 1) s += (s.isEmpty() ? "" : ";") + STATION[i];
  return s;
}

/** Alle Kombinationen, die sich in genau einer Stellgröße von k unterscheiden, mit kurzer Beschreibung. */
public static java.util.List<Object[]> nachbarn(int[] k) {
  java.util.List<Object[]> n = new java.util.ArrayList<>();
  for (int r = 0; r < REGELN.length; r++) if (r != k[REGEL]) n.add(neu(k, REGEL, r, "Regel " + REGEL_NAME[r]));
  for (int p : new int[] {k[POOL] - 1, k[POOL] + 1}) if (p >= 1) n.add(neu(k, POOL, p, "Pool " + p));
  for (int i = 0; i < 11; i++) {
    boolean mit = (k[ZUSATZ] >> i & 1) == 0;
    n.add(neu(k, ZUSATZ, k[ZUSATZ] ^ (1 << i), (mit ? "mit" : "ohne") + " Zusatzperson " + STATION[i]));
  }
  for (int i = 0; i < 10; i++) if (i != k[PLATZ]) n.add(neu(k, PLATZ, i, "zweiter Arbeitsplatz " + STATION[i]));
  if (k[PLATZ] >= 0) n.add(neu(k, PLATZ, -1, "zweiter Arbeitsplatz keiner"));
  n.add(neu(k, KABINE, 1 - k[KABINE], k[KABINE] == 0 ? "mit zweiter Kabine" : "ohne zweite Kabine"));
  n.add(neu(k, STAPLER, 1 - k[STAPLER], k[STAPLER] == 0 ? "mit zweitem Stapler" : "ohne zweiten Stapler"));
  n.add(neu(k, PUFFER, 1 - k[PUFFER], k[PUFFER] == 0 ? "mit Puffer 10" : "ohne Puffer 10"));
  for (int t = 0; t < 3; t++)
    for (int w : new int[] {k[WIP + t] - 1, k[WIP + t] + 1})
      if (w >= 3 && w <= 6) n.add(neu(k, WIP + t, w, "WIP " + TYP[t] + " " + w));
  return n;
}

private static Object[] neu(int[] k, int feld, int wert, String text) {
  int[] x = k.clone();
  x[feld] = wert;
  return new Object[] {x, text};
}

// ---------- Rohdaten dieses Laufs
public double[] summe1 = new double[KOMBINATIONEN];
public double[][] db2 = new double[TOP + 1][N2];
public double[][] db3 = new double[MAX_NACHBARN + 1][N3];
public int fertig = 0;
private int[] rang1 = null;          // Kombinationsnummern nach Schicht-DB in Stufe 1, absteigend
private int sieger2 = -1;            // Zeile in Stufe 2 mit dem höchsten Schicht-DB
private java.util.List<Object[]> nb3 = null;

public int stufe(int index) { return index < R1 ? 1 : index < R1 + R2 ? 2 : 3; }

/** Kombination für Lauf index. Stufe 2 und 3 hängen vom Ergebnis der Stufe davor ab. */
public int[] kombination(int index) {
  if (index < R1) return ausRaster(index / N1);
  if (index < R1 + R2) { int z = (index - R1) / N2; return z == 0 ? ausRaster(IST) : ausRaster(rang1()[z - 1]); }
  int z = (index - R1 - R2) / N3;
  java.util.List<Object[]> nb = nachbarn3();
  return z >= 1 && z <= nb.size() ? (int[]) nb.get(z - 1)[0] : empfehlung();
}

public long startwert(int index) {
  return index < R1 ? START1 + index % N1 : index < R1 + R2 ? START2 + (index - R1) % N2 : START3 + (index - R1 - R2) % N3;
}

public void sammle(Main m, int index) {
  if (index < R1) summe1[index / N1] += m.schichtDB;
  else if (index < R1 + R2) db2[(index - R1) / N2][(index - R1) % N2] = m.schichtDB;
  else db3[(index - R1 - R2) / N3][(index - R1 - R2) % N3] = m.schichtDB;
  fertig = Math.max(fertig, index + 1);
}

public int[] rang1() {
  if (rang1 == null) {
    if (fertig < R1) throw new IllegalStateException("Stufe 1 ist noch nicht fertig");
    Integer[] r = new Integer[KOMBINATIONEN];
    for (int i = 0; i < KOMBINATIONEN; i++) r[i] = i;
    java.util.Arrays.sort(r, (a, b) -> Double.compare(summe1[b], summe1[a]));   // stabil: bei Gleichstand frühere zuerst
    rang1 = new int[KOMBINATIONEN];
    for (int i = 0; i < KOMBINATIONEN; i++) rang1[i] = r[i];
  }
  return rang1;
}

public int sieger2() {
  if (sieger2 < 0) {
    if (fertig < R1 + R2) throw new IllegalStateException("Stufe 2 ist noch nicht fertig");
    sieger2 = 1;
    for (int z = 2; z <= TOP; z++) if (mittel(db2[z]) > mittel(db2[sieger2])) sieger2 = z;
  }
  return sieger2;
}

public int[] empfehlung() { return ausRaster(rang1()[sieger2() - 1]); }

public java.util.List<Object[]> nachbarn3() {
  if (nb3 == null) {
    nb3 = nachbarn(empfehlung());
    if (nb3.size() > MAX_NACHBARN) throw new IllegalStateException("Mehr Nachbarn als vorgesehen: " + nb3.size());
  }
  return nb3;
}

public static double mittel(double[] x) { double s = 0; for (double v : x) s += v; return s / x.length; }

public static double halb(double[] x) {
  double m = mittel(x), q = 0;
  for (double v : x) q += (v - m) * (v - m);
  return T99 * Math.sqrt(q / (x.length - 1)) / Math.sqrt(x.length);
}

public static double[] minus(double[] a, double[] b) {
  double[] d = new double[a.length];
  for (int i = 0; i < a.length; i++) d[i] = a[i] - b[i];
  return d;
}

// ---------- Auswertung je Stufe, gleich aufgebaut für das gespeicherte Ergebnis und für diesen Lauf
public String[][] tab1 = null, tab2 = null, tab3 = null;
public String fazit1 = null, fazit2 = null, fazit3 = null;

public void werteAus() {
  if (tab1 == null && fertig >= R1) {
    int[] r = rang1();
    tab1 = new String[TOP][];
    for (int i = 0; i < TOP; i++)
      tab1[i] = new String[] {String.valueOf(i + 1), name(ausRaster(r[i])), String.format(DE, "%,.0f", summe1[r[i]] / N1)};
    int istRang = 0;
    while (r[istRang] != IST) istRang++;
    fazit1 = String.format(DE, "Ist-Zustand auf Rang %,d von %,d (%,.0f €). Spannweite aller Kombinationen: %,.0f € bis %,.0f €.",
        istRang + 1, KOMBINATIONEN, summe1[IST] / N1, summe1[r[KOMBINATIONEN - 1]] / N1, summe1[r[0]] / N1);
  }
  if (tab2 == null && fertig >= R1 + R2) {
    tab2 = new String[TOP + 1][];
    for (int z = 0; z <= TOP; z++) {
      double[] d = minus(db2[z], db2[0]);
      tab2[z] = new String[] {z == 0 ? "Ist-Zustand" : z + ". " + name(kombination(R1 + z * N2)),
          String.format(DE, "%,.0f ± %,.0f", mittel(db2[z]), halb(db2[z])),
          z == 0 ? "—" : String.format(DE, "%+,.0f ± %,.0f", mittel(d), halb(d))};
    }
    fazit2 = "Empfehlung: " + name(empfehlung()) + String.format(DE, ", %,.0f € je Schicht.", mittel(db2[sieger2()]));
  }
  if (tab3 == null && fertig >= LAEUFE) {
    java.util.List<Object[]> nb = nachbarn3();
    tab3 = new String[nb.size()][];
    int besser = 0;
    for (int z = 1; z <= nb.size(); z++) {
      double[] d = minus(db3[z], db3[0]);
      boolean gesichert = mittel(d) - halb(d) > 0;
      if (gesichert) besser++;
      tab3[z - 1] = new String[] {(String) nb.get(z - 1)[1], String.format(DE, "%+,.0f ± %,.0f", mittel(d), halb(d)),
          gesichert ? "gesichert besser" : mittel(d) + halb(d) < 0 ? "gesichert schlechter" : "nicht unterscheidbar"};
    }
    fazit3 = besser == 0 ? String.format(DE, "Keine der %d Einzeländerungen ist gesichert besser. Die Empfehlung ist bestätigt.", nb.size())
        : besser + " Einzeländerung(en) gesichert besser. Die Suche müsste von dort aus weiterlaufen.";
  }
}

/** Spalte k der Tabelle einer Stufe: dieses Laufs, sobald die Stufe fertig ist, sonst das gespeicherte Ergebnis. */
public String spalte(int stufe, int k) {
  werteAus();
  String[][] t = stufe == 1 ? (tab1 != null ? tab1 : G_TAB1) : stufe == 2 ? (tab2 != null ? tab2 : G_TAB2) : (tab3 != null ? tab3 : G_TAB3);
  String[] kopf = new String[][] {{"Rang", "Kombination", "Schicht-DB € (Mittel)"},
      {"Kombination (Rang aus Stufe 1)", "Schicht-DB € ± 95 %", "Δ zum Ist €"},
      {"Empfehlung, geändert in", "Δ zur Empfehlung €", "Urteil"}}[stufe - 1];
  StringBuilder b = new StringBuilder(kopf[k]);
  for (String[] z : t) b.append("\\n").append(z[k]);
  return b.toString();
}

public String fazit(int stufe) {
  werteAus();
  return stufe == 1 ? (fazit1 != null ? fazit1 : G_FAZIT1) : stufe == 2 ? (fazit2 != null ? fazit2 : G_FAZIT2)
      : (fazit3 != null ? fazit3 : G_FAZIT3);
}

public String herkunft(int stufe) {
  werteAus();
  boolean live = stufe == 1 ? tab1 != null : stufe == 2 ? tab2 != null : tab3 != null;
  return live ? "aus diesem Lauf" : "gespeichertes Ergebnis unseres Laufs (" + G_DATUM + ")";
}

public String fortschritt() {
  if (fertig == 0) return "Noch nicht gestartet. Angezeigt wird das gespeicherte Ergebnis unseres Laufs.";
  if (fertig >= LAEUFE) return String.format(DE, "Fertig: %,d Schichten gerechnet.", LAEUFE);
  return String.format(DE, "Stufe %d läuft · %,d von %,d Schichten (%.1f %%)", stufe(fertig), fertig, LAEUFE, 100.0 * fertig / LAEUFE);
}
"""

def _java_tabelle(zeilen: list[list[str]]) -> str:
    return "{" + ", ".join("{" + ", ".join(java_text(x) for x in z) + "}" for z in zeilen) + "}"


def such_experiment(t: E._ElementTree, text_tpl: E._Element, gespeichert: dict[str, object]) -> E._Element:
    """Kombinationssuche (U04): die drei Stufen der Suche in einem Experiment, mit gespeichertem Ergebnis unseres Laufs."""
    from gruppenprojekt.referenz import szenariosuche as su
    root = t.getroot()
    main = root.xpath("//ActiveObjectClass[Name='Main']")[0]
    pids = {p.findtext("Name"): p.findtext("Id") for p in main.findall("Variables/Variable[@Class='Parameter']")}
    stellen = [len(su.REGELN), len(su.POOLS), 2, 2, 2, 2, len(su.WIPS), len(su.WIPS), len(su.WIPS)]
    anzahl = math.prod(stellen)
    assert anzahl == len(su.raster())
    k = "kombination(index)"
    ausdruck = {"regel": f"REGELN[{k}[REGEL]]", "pool": f"{k}[POOL]", "zusatzpersonen": f"zusatzText({k}[ZUSATZ])",
                "zweiterArbeitsplatz": f'{k}[PLATZ] < 0 ? "" : STATION[{k}[PLATZ]]',
                "zweiteKabine": f"{k}[KABINE] == 1", "zweiterStapler": f"{k}[STAPLER] == 1", "puffer10": f"{k}[PUFFER] == 1",
                "wipCity": f"{k}[WIP]", "wipMtb": f"{k}[WIP + 1]", "wipEbike": f"{k}[WIP + 2]"} | IST_SENSITIVITAET | {
                    "startwert": "startwert(index)", "laufIndex": "index", "protokoll": "0"}
    werte = {"__REGELN__": java_liste([java_text(r) for r in su.REGELN]),
             "__REGEL_NAME__": java_liste([java_text(REGEL_KURZ[r]) for r in su.REGELN]),
             "__STATION__": java_liste([java_text(s) for s in d.STATIONEN]),
             "__POOLS__": java_liste(list(su.POOLS)), "__WIPS__": java_liste(list(su.WIPS)),
             "__STELLEN__": java_liste(stellen), "__KOMBINATIONEN__": str(anzahl),
             "__IST__": str(su.raster().index(Parameter())), "__TOP__": str(su.TOP),
             "__N1__": str(len(su.RASTER_SEEDS)), "__START1__": str(su.RASTER_SEEDS.start),
             "__N2__": str(len(su.BEWERTUNG_SEEDS)), "__START2__": str(su.BEWERTUNG_SEEDS.start),
             "__N3__": str(len(su.NACHBAR_SEEDS)), "__START3__": str(su.NACHBAR_SEEDS.start),
             "__MAXNB__": str(SUCHE_MAX_NACHBARN), "__T99__": repr(T_975_99)}
    code = SUCHCODE
    for a, b in werte.items():
        code = code.replace(a, b)
    laeufe = anzahl * len(su.RASTER_SEEDS) + (su.TOP + 1) * len(su.BEWERTUNG_SEEDS) + (SUCHE_MAX_NACHBARN + 1) * len(su.NACHBAR_SEEDS)
    code += ("\n// ---------- Gespeichertes Ergebnis unseres Laufs (angezeigt, bis dieser Lauf die Stufe fertig hat)\n"
             f"public static final String G_DATUM = {java_text(str(gespeichert['datum']))};\n"
             + "".join(f"public static final String[][] G_TAB{i} = {_java_tabelle(gespeichert[f'tab{i}'])};\n"  # type: ignore[arg-type]
                       f"public static final String G_FAZIT{i} = {java_text(str(gespeichert[f'fazit{i}']))};\n" for i in (1, 2, 3))
             + f"public static final int PRUEF_ANZAHL = {laeufe};\n")
    pv = _pv_grundgeruest(main, pids, ausdruck, laeufe, "Kombinationssuche")
    pv.find("AdditionalClassCode").text = E.CDATA(code + EXPORT_CODE)
    settext(pv, "AfterSimulationRunCode", "sammle(root, root.laufIndex);\npruefZeile(root);")
    settext(pv.find("PresentationProperties"), "Title", "Fahrradmanufaktur : Kombinationssuche")
    stunden = f'{float(gespeichert["stunden"]):.1f}'.replace(".", ",")  # type: ignore[arg-type]
    beschreibe(pv, f"Wie die Empfehlung gefunden wurde, in drei Stufen: alle {anzahl:,} Kombinationen".replace(",", ".")
               + f" × {len(su.RASTER_SEEDS)} Schichten, dann die {su.TOP} besten auf neuen Startwerten, dann alle "
               "Einzeländerungen der besten. ACHTUNG: rechnet "
               + f"{laeufe:,}".replace(",", ".") + f" Schichten, Dauer auf unserem Rechner rund {stunden} Stunden, auf "
               "langsameren Rechnern deutlich länger. Vor dem Start ist das "
               "gespeicherte Ergebnis unseres Laufs zu sehen.")
    praes = pv.find("Presentation")
    praes.append(text_shape(text_tpl, "titelSuche", "Kombinationssuche · wie die Empfehlung gefunden wurde", 30, 15, 18, True))
    praes.append(text_shape(text_tpl, "warnungSuche",
                            f"Achtung: Ein Start rechnet {laeufe:,} Schichten. ".replace(",", ".")
                            + f"Dauer auf unserem Rechner rund {stunden} Stunden, auf langsameren Rechnern länger. "
                            + "Zum Ansehen genügt das gespeicherte Ergebnis unten.", 30, 42, 13, True, color="-3407872"))
    praes.append(text_shape(text_tpl, "fortschrittSuche", "", 30, 64, 12, False, code="fortschritt()"))
    stufen = [(1, f"Stufe 1 · Raster: {anzahl:,} Kombinationen × {len(su.RASTER_SEEDS)} Schichten".replace(",", "."), (30, 65, 345)),
              (2, f"Stufe 2 · die {su.TOP} besten auf {len(su.BEWERTUNG_SEEDS)} neuen Schichten", (495, 815, 925)),
              (3, f"Stufe 3 · jede Einzeländerung, {len(su.NACHBAR_SEEDS)} neue Schichten", (1050, 1200, 1320))]
    y_fazit = 140 + 13.5 * (SUCHE_MAX_NACHBARN + 3)
    for st, titel, xs in stufen:
        praes.append(text_shape(text_tpl, f"stufe{st}Titel", titel, xs[0], 100, 13, True))
        praes.append(text_shape(text_tpl, f"stufe{st}Herkunft", "", xs[0], 118, 11, False, code=f"herkunft({st})"))
        for i, x in enumerate(xs):
            praes.append(text_shape(text_tpl, f"stufe{st}Spalte{i}", "", x, 140, 11, False, code=f"spalte({st}, {i})"))
        praes.append(text_shape(text_tpl, f"stufe{st}Fazit", "", 30, y_fazit + 20 * (st - 1), 12, True,
                                code=f'"Stufe {st}: " + fazit({st})'))
    return pv


# ---------------------------------------------------------------------------- Prüffassungen
def mit_replikationen(t: E._ElementTree, basis: int, anzahl: int, protokoll: bool = False,
                      szenario: Parameter | None = None) -> E._ElementTree:
    """Prüffassung: zusätzliches Experiment ParameterVariation, Fachlogik unverändert.

    Ohne Szenario gelten die Standardwerte von Main (Ist oder Mutante), sonst die Werte des Szenarios.
    """
    t = copy.deepcopy(t)
    ids_ab(t)
    root = t.getroot()
    main = root.xpath("//ActiveObjectClass[Name='Main']")[0]
    pids = {p.findtext("Name"): p.findtext("Id") for p in main.findall("Variables/Variable[@Class='Parameter']")}
    defaults = {p.findtext("Name"): p.findtext("Properties/DefaultValue/Code") for p in main.findall("Variables/Variable[@Class='Parameter']")}
    werte = anylogic_werte(szenario) if szenario is not None else {k: defaults[k] for k in anylogic_werte(Parameter())}
    ausdruck = werte | {"startwert": f"{basis}L + index", "laufIndex": "index", "protokoll": "1" if protokoll else "0"}
    pv = _pv_grundgeruest(main, pids, ausdruck, anzahl, "Replikationen")
    pv.find("AdditionalClassCode").text = E.CDATA(f"public static final int PRUEF_ANZAHL = {anzahl};\n" + EXPORT_CODE)
    settext(pv, "AfterSimulationRunCode", "pruefZeile(root);")
    settext(pv.find("PresentationProperties"), "Title", f"Fahrradmanufaktur : Replikationen {basis}–{basis + anzahl - 1} (Prüfung)")
    beschreibe(pv, f"Nur Prüfung: {anzahl} Replikationen mit Startwerten {basis} bis {basis + anzahl - 1}.")
    root.find("Model/Experiments").append(pv)
    return t


def mit_einzellauf(t: E._ElementTree, startwert: int, protokoll: bool = True,
                   szenario: Parameter | None = None) -> E._ElementTree:
    """Prüffassung: Experiment Simulation startet selbst, Ergebnis bei Engine-Ende.

    Die Werte laufen über die Variablen und Parameterausdrücke des Startbildschirms, als hätte Kevin sie
    dort eingetragen. Damit prüft der Einzellauf auch die Übergabe vom Startbildschirm an das Modell.
    """
    t = copy.deepcopy(t)
    exp = t.find(".//SimulationExperiment")
    exp.find("SeedValue").text = str(startwert)
    for var, init in startwerte(szenario or Parameter(), startwert).items():
        settext(exp.xpath("Variables/Variable[Name=$n]", n=var)[0], "Properties/InitialValue/Code", init)
    code = exp.find("AdditionalClassCode")  # Startbildschirm-Code bleibt, Prüfcode kommt dazu (nur ein Element erlaubt)
    code.text = E.CDATA(code.text + "\npublic static final int PRUEF_ANZAHL = 1;\n" + EXPORT_CODE
                        + "\n@Override public void onEngineFinished() { pruefZeile((Main) getEngine().getRoot()); }\n")
    setup = E.Element("InitialSetupCode")
    setup.text = E.CDATA('if (System.getenv("ANYLOGIC_RESULT_PATH") != null) { run(); getPresentation().setPresentable( getEngine().getRoot() ); }')
    exp.find("CommandLineArguments").addnext(setup)
    vor = E.Element("BeforeSimulationRunCode")
    vor.text = E.CDATA('if (System.getenv("ANYLOGIC_RESULT_PATH") != null) { getEngine().setRealTimeMode(false); }')
    exp.find("CustomGeneratorCode").addnext(vor)
    ep = E.SubElement(exp.find("Parameters"), "Parameter")
    settext(ep, "ParameterName", "protokoll")
    pv = E.SubElement(ep, "ParameterValue", Class="CodeValue")
    settext(pv, "Code", "1" if protokoll else "0")
    return t


LIVE_ANKER: str = ".append(wipText).append('\\n');\n}"


def mit_live_messung(t: E._ElementTree) -> E._ElementTree:
    """Prüffassung: nach jedem Start und Ende einer Bearbeitung die laufende Auslastung der Station protokollieren.

    Nur lesend. Geprüft wird mit `pruefe_live_auslastung.py` gegen die Start- und Endereignisse.
    """
    t = copy.deepcopy(t)
    ac = t.xpath("//ActiveObjectClass[Name='Main']/AdditionalClassCode")[0]
    assert ac.text.count(LIVE_ANKER) == 1, "Anker in protokolliere() nicht eindeutig"
    messung = (".append(wipText).append('\\n');\n"
               "  if (s >= 0 && (art.equals(\"start\") || art.equals(\"ende\")))\n"
               "    protokollText.append(time()).append(\",live,,,\").append(STATION_NAME[s]).append(',')"
               ".append(auslastungBisher(s)).append(\",,,\\n\");\n}")
    ac.text = E.CDATA(ac.text.replace(LIVE_ANKER, messung))
    return t


def kaputt(t: E._ElementTree) -> E._ElementTree:
    """Absichtlich unkompilierbar: darf nie als Erfolg gelten."""
    t = copy.deepcopy(t)
    ac = t.xpath("//ActiveObjectClass[Name='Main']/AdditionalClassCode")[0]
    ac.text = E.CDATA(ac.text + "\n// Gegenprobe: absichtlicher Syntaxfehler\nint kompilierFehler = ;\n")
    return t


# ---------------------------------------------------------------------------- Strukturprüfung
def structure(t: E._ElementTree) -> list[str]:
    probleme: list[str] = []
    ids = [el.text for el in t.iter("Id") if el.getparent().tag not in ID_VERWEISE]
    doppelt = [k for k, n in Counter(ids).items() if n > 1]
    for el in t.iter("Id"):
        if el.getparent().tag in ID_VERWEISE and el.text not in ids:
            probleme.append(f"Verweis auf unbekannte ID {el.text}")
    if doppelt:
        probleme.append(f"doppelte IDs: {doppelt[:5]}")
    for el in [*t.iter("ActiveObjectClass"), *t.iter("SimulationExperiment"), *t.iter("ParamVariationExperiment")]:
        for tag in ("AdditionalClassCode", "InitialSetupCode", "StartupCode", "AfterSimulationRunCode", "Parameters", "Variables"):
            if len(el.findall(tag)) > 1:
                probleme.append(f"{el.findtext('Name')}: {tag} mehrfach, AnyLogic liest nur eines")
    for ev in t.iter("Event"):
        if ev.find("Properties/Id") is None:
            probleme.append(f"Ereignis ohne Properties/Id: {ev.findtext('Name')}")
    roh = E.tostring(t).decode()
    for rest in ("bank_4", "Customer", "Teller", "tellers"):
        if rest in roh:
            probleme.append("Rest aus Vorlage: " + rest)
    main = t.xpath("//ActiveObjectClass[Name='Main']")[0]
    namen = {e.findtext("Name"): e for e in main.findall("EmbeddedObjects/EmbeddedObject")}
    for c in main.findall("Connectors/Connector"):
        for tag in ("Source", "Target"):
            if c.findtext(f"{tag}EmbeddedObjectReference/ItemName") not in namen:
                probleme.append(f"Verbinder {c.findtext('Name')}: {tag} fehlt")
    angeschlossen = Counter((c.findtext(f"{tag}EmbeddedObjectReference/ItemName"), c.findtext(f"{tag}ConnectableItemReference/ItemName"))
                            for c in main.findall("Connectors/Connector") for tag in ("Source", "Target"))
    for n, e in namen.items():
        k = e.findtext("ActiveObjectClass/ClassName")
        for port in PORT.get(k, {}):
            if (n, port) not in angeschlossen:
                probleme.append(f"Port offen: {n}.{port}")
        if not (e.findtext("Description") or "").strip():
            probleme.append(f"ohne Kommentar: {n}")
        if e.findtext("PresentationFlag") != "true":
            probleme.append(f"unsichtbar: {n}")
        try:
            x, y = float(e.findtext("X")), float(e.findtext("Y"))
        except (TypeError, ValueError):
            probleme.append(f"ohne Position: {n}")
            continue
        if not (0 <= x <= 1600 and 0 <= y <= 1000):
            probleme.append(f"außerhalb des Rahmens: {n} ({x}, {y})")
    if len(namen) > 200:
        probleme.append("PLE-Grenze 200 Blöcke überschritten")
    if len(t.xpath("//Model/ActiveObjectClasses/ActiveObjectClass")) > 10:
        probleme.append("PLE-Grenze 10 Agententypen überschritten")
    return probleme


def schreibe(t: E._ElementTree, ordner: Path) -> Path:
    ordner.mkdir(parents=True, exist_ok=False)
    ziel = ordner / f"{MODELLNAME}.alp"
    with ziel.open("xb") as f:
        f.write(E.tostring(t, xml_declaration=True, encoding="UTF-8"))
    from gruppenprojekt.modell import halle
    halle.begleitdateien(ordner)  # 3d/*.dae neben die Datei, wie in den Herstellerbeispielen
    return ziel


def main() -> None:
    aus = Path(sys.argv[1]).resolve()
    faelle = sys.argv[2:]
    aus.mkdir(parents=True, exist_ok=False)
    basis = build()
    probleme = structure(basis)
    assert not probleme, probleme
    bericht: dict[str, object] = {
        "vorlagen": {str(p.relative_to(PROJEKT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in VORLAGEN},
        "quellen": {str(p.relative_to(PROJEKT)): hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in (Path(__file__), Path(d.__file__), Path(v.__file__))},
        "bloecke": len(basis.xpath("//ActiveObjectClass[Name='Main']/EmbeddedObjects/EmbeddedObject")),
        "faelle": {},
    }
    erzeugt: dict[str, str] = {}
    lief = schreibe(fuer_lieferung(basis), aus / "lieferung")
    erzeugt["lieferung"] = hashlib.sha256(lief.read_bytes()).hexdigest()
    pruef = schreibe(basis, aus / "audit" / "pruef")
    erzeugt["pruef"] = hashlib.sha256(pruef.read_bytes()).hexdigest()
    for fall in faelle:
        teile = fall.split(":")
        sz = pruefszenarien()
        if teile[0] == "pv":
            baum = mit_replikationen(basis, int(teile[1]), int(teile[2]), szenario=sz[teile[3]] if len(teile) > 3 else None)
        elif teile[0] == "pvprot":
            baum = mit_replikationen(basis, int(teile[1]), int(teile[2]), protokoll=True,
                                     szenario=sz[teile[3]] if len(teile) > 3 else None)
        elif teile[0] == "einzel":
            baum = mit_einzellauf(basis, int(teile[1]), szenario=sz[teile[2]] if len(teile) > 2 else None)
        elif teile[0] == "live":
            baum = mit_einzellauf(mit_live_messung(basis), int(teile[1]), szenario=sz[teile[2]] if len(teile) > 2 else None)
        elif teile[0] == "mutante-wip4":
            baum = mit_replikationen(build(wip_default=4), int(teile[1]), int(teile[2]))
        elif teile[0] == "ansicht":
            from gruppenprojekt.modell import halle
            baum = halle.mit_ansicht(mit_einzellauf(basis, 1), teile[1])
        elif teile[0] == "kaputt":
            baum = mit_einzellauf(kaputt(basis), 1)
        else:
            raise SystemExit(f"Unbekannter Fall {fall}")
        assert not structure(baum), structure(baum)
        pfad = schreibe(baum, aus / "audit" / fall.replace(":", "-"))
        erzeugt[fall] = hashlib.sha256(pfad.read_bytes()).hexdigest()
    bericht["faelle"] = erzeugt
    with (aus / "build-report.json").open("x", encoding="utf-8") as f:
        json.dump(bericht, f, indent=2, ensure_ascii=False)
    print(json.dumps(bericht, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    # Über die importierte Instanz starten: halle.py importiert dieses Modul, ein zweites Exemplar als __main__
    # hätte einen eigenen ID-Zähler und erzeugte doppelte IDs.
    from gruppenprojekt.modell import build_modell as _modul
    _modul.main()
