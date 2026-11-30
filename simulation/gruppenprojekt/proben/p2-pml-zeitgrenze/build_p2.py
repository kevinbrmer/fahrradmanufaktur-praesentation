"""Probe P2 und P3: Läuft ein Modell nur aus Blöcken der Process Modeling Library über 12 Stunden?

Die AnyLogic PLE begrenzt die Modellzeit auf 5 Stunden in allen Bibliotheken außer der
Process Modeling Library (https://www.anylogic.help/anylogic/ui/editions.html).
Die Probe baut zwei Modelle aus Herstellerbeispielen (nur gelesen):

- `pml`: „Choosing Closest Resource“ (nur Process Modeling Library, Zeiteinheit Sekunde).
  Ergänzt um genau die Bausteine, die das Projektmodell braucht: Warteschlange, Sperre (Hold),
  Fahrt mit fester Fahrzeit (MoveTo, Trip time) und bewegliche Ressource. Dazu Beschreibungen
  an Blöcken (Probe P3). Erwartung: Ergebnis bei 43.200 s (12 h).
- `gegenprobe`: „Convey“ (Material Handling Library). Erwartung: Der Lauf erreicht 43.200 s nicht,
  sondern endet an der 5-Stunden-Grenze. Ohne diese Gegenprobe wäre das Ergebnis von `pml` wertlos.

Aufruf: python3 build_p2.py <neuer-ordner>
"""
from __future__ import annotations

import copy
import hashlib
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

from lxml import etree as E

HIER: Path = Path(__file__).resolve().parent
PROJEKT: Path = HIER.parents[2]
SPIKE: Path = PROJEKT / "spikes/anylogic-ple"
EX: Path = next((SPIKE / "runtime-8.9.10/anylogic/plugins").glob("com.anylogic.examples_*"))
PML_VORLAGE: Path = EX / "basicmodels/Choosing Closest Resource/Choosing Closest Resource.alp"
MHL_VORLAGE: Path = EX / "basicmodels/Convey/Convey.alp"
HOLD_VORLAGE: Path = EX / "basicmodels/ConveyorEnter/ConveyorEnter.alp"
QUEUE_VORLAGE: Path = EX / "basicmodels/Bank Office - Phase 1/Bank Office - Phase 1.alp"
EVENT_VORLAGE: Path = EX / "models/Palletizing System with AGV Transportation/Palletizing System with AGV Transportation.alp"
PML: str = "com.anylogic.libraries.processmodeling"
NEXT_ID: int = 1953000000000
HORIZONT_S: int = 43200          # 12 Stunden
HERZSCHLAG_S: int = 600
FAHRZEIT_S: int = 120

BESCHREIBUNG: dict[str, str] = {
    "puffer": "Warteschlange vor der Schiene. Hier warten Aufträge, solange die Sperre geschlossen ist (Probe P3: Umlaute äöüß, \"Anführungszeichen\").",
    "sperre": "Sperre (Hold): lässt genau einen Auftrag durch und schließt dann. Sie öffnet wieder, wenn die Fahrt beendet ist.",
    "moveToExit": "Fahrt über die Schiene mit fester Fahrzeit von 120 Sekunden (Trip time), unabhängig von der gezeichneten Länge.",
    "resourcePool": "Bewegliche Ressource: fünf Transporter mit zwei Heimatknoten.",
}


def uid() -> str:
    global NEXT_ID
    NEXT_ID += 1
    return str(NEXT_ID)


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
    v = E.SubElement(p, "Value", Class="CodeUnitValue" if unit else "CodeValue")
    settext(v, "Code", code)
    if unit:
        u = E.SubElement(v, "Unit", Class=unit[0])
        u.text = E.CDATA(unit[1])


def clear_params(block: E._Element) -> None:
    for p in block.findall("Parameters/Parameter"):
        for alt in list(p):
            if alt.tag != "Name":
                p.remove(alt)


def beschreibe(element: E._Element, text: str) -> None:
    """Beschreibung direkt nach dem Namen einfügen (Stelle aus den Herstellerbeispielen belegt)."""
    b = E.Element("Description")
    b.text = E.CDATA(text)
    element.find("Name").addnext(b)


def klassencode(main: E._Element, code: str) -> None:
    ac = main.find("AdditionalClassCode")
    if ac is None:
        ac = E.Element("AdditionalClassCode")
        ac.text = E.CDATA("")
        anker = main.find("Variables")
        (anker if anker is not None else main.find("ConnectionsId")).addnext(ac)
    ac.text = E.CDATA((ac.text or "") + "\n" + code + "\n")


def pruefereignisse(main: E._Element, ergebnis_java: str, herzschlag_java: str) -> None:
    """Zwei Ereignisse nur für die VPS-Prüfung: Herzschlag und Ergebnis am Horizont."""
    vorlage = parse(EVENT_VORLAGE).xpath("//Event")[0]
    events = main.find("Events")
    if events is None:
        events = E.Element("Events")
        main.find("AdditionalClassCode").addnext(events)
    ende = clone(vorlage)
    settext(ende, "Name", "probeErgebnis")
    ende.find("Properties").set("Mode", "occuresOnce")
    settext(ende, "Properties/OccurrenceTime/Code", str(HORIZONT_S))
    settext(ende, "Properties/OccurrenceTime/Unit", "SECOND")
    settext(ende, "Action", f'''if (System.getenv("ANYLOGIC_RESULT_PATH") != null) {{
try {{
 StringBuilder s = new StringBuilder("kennzahl,wert\\n");
 java.util.function.BiConsumer<String,Double> w = (k, x) -> s.append(k).append(',').append(x).append('\\n');
{ergebnis_java}
 java.nio.file.Path p = java.nio.file.Paths.get(System.getenv("ANYLOGIC_RESULT_PATH"));
 java.nio.file.Files.writeString(p, s.toString(), java.nio.file.StandardOpenOption.CREATE_NEW);
 getEngine().pause();
 java.nio.file.Files.writeString(java.nio.file.Paths.get(p + ".done"), System.getenv("ANYLOGIC_RUN_ID"), java.nio.file.StandardOpenOption.CREATE_NEW);
}} catch (Exception e) {{ throw new RuntimeException(e); }}
}}''')
    beschreibe(ende, "Nur für die Prüfung auf dem VPS: schreibt die Kennzahlen am Ende des Horizonts.")
    events.append(ende)
    takt = clone(vorlage)
    settext(takt, "Name", "probeHerzschlag")
    settext(takt, "Properties/OccurrenceTime/Code", "1")
    settext(takt, "Properties/OccurrenceTime/Unit", "SECOND")
    settext(takt, "Properties/RecurrenceCode/Code", str(HERZSCHLAG_S))
    settext(takt, "Properties/RecurrenceCode/Unit", "SECOND")
    settext(takt, "Action", 'if (System.getenv("ANYLOGIC_RESULT_PATH") != null) { try { java.nio.file.Files.writeString('
            'java.nio.file.Paths.get(System.getenv("ANYLOGIC_RESULT_PATH") + ".herzschlag"), '
            f'time() + "," + {herzschlag_java} + "\\n", '
            'java.nio.file.StandardOpenOption.CREATE, java.nio.file.StandardOpenOption.APPEND); } catch (Exception e) { throw new RuntimeException(e); } }')
    events.append(takt)


def autostart(t: E._ElementTree) -> None:
    """Experiment so ergänzen, dass es auf dem VPS ohne Bedienung startet und Fehler in eine Datei schreibt."""
    exp = t.find(".//SimulationExperiment")
    settext(exp, "RandomNumberGenerationType", "fixedSeed")
    exp.find("SeedValue").text = "1"
    code = E.Element("AdditionalClassCode")
    code.text = E.CDATA("""private void probeFehler(Throwable error) {
 error.printStackTrace();
 if (System.getenv("ANYLOGIC_RESULT_PATH") != null) try {
  java.io.StringWriter sw = new java.io.StringWriter(); error.printStackTrace(new java.io.PrintWriter(sw));
  java.nio.file.Files.writeString(java.nio.file.Paths.get(System.getenv("ANYLOGIC_RESULT_PATH") + ".error"), sw.toString(),
      java.nio.file.StandardOpenOption.CREATE, java.nio.file.StandardOpenOption.APPEND);
 } catch (Exception ignored) { ignored.printStackTrace(); }
}
@Override public void onError(Throwable error) { probeFehler(error); }
@Override public void onError(Throwable error, Agent root) { probeFehler(error); }""")
    exp.find("Name").addnext(code)
    setup = E.Element("InitialSetupCode")
    setup.text = E.CDATA('if (System.getenv("ANYLOGIC_RESULT_PATH") != null) { run(); getPresentation().setPresentable( getEngine().getRoot() ); }')
    exp.find("CommandLineArguments").addnext(setup)
    vor = E.Element("BeforeSimulationRunCode")
    vor.text = E.CDATA('if (System.getenv("ANYLOGIC_RESULT_PATH") != null) { getEngine().setRealTimeMode(false); }')
    exp.find("CustomGeneratorCode").addnext(vor)


def verbinder(conns: E._Element, paket: str, name: str, ziel: tuple[str, str, str], quelle: tuple[str, str, str],
              x: float, y: float, dx: float) -> None:
    """Verbinder in der Schreibweise des Beispiels: Source ist der Eingang des Folgeblocks, Target der Ausgang davor."""
    c = E.SubElement(conns, "Connector")
    E.SubElement(c, "Id").text = uid()
    E.SubElement(c, "Name").text = E.CDATA(name)
    E.SubElement(c, "X").text = f"{x:g}"
    E.SubElement(c, "Y").text = f"{y:g}"
    lab = E.SubElement(c, "Label")
    E.SubElement(lab, "X").text = "10"
    E.SubElement(lab, "Y").text = "0"
    E.SubElement(c, "PublicFlag").text = "false"
    E.SubElement(c, "PresentationFlag").text = "true"
    E.SubElement(c, "ShowLabel").text = "false"
    for tag, (block, klasse, port) in (("Source", ziel), ("Target", quelle)):
        r = E.SubElement(c, tag + "EmbeddedObjectReference")
        E.SubElement(r, "PackageName").text = E.CDATA(paket)
        E.SubElement(r, "ClassName").text = E.CDATA("Main")
        E.SubElement(r, "ItemName").text = E.CDATA(block)
        r = E.SubElement(c, tag + "ConnectableItemReference")
        E.SubElement(r, "PackageName").text = E.CDATA(PML)
        E.SubElement(r, "ClassName").text = E.CDATA(klasse)
        E.SubElement(r, "ItemName").text = E.CDATA(port)
    pts = E.SubElement(c, "Points")
    for px in (0.0, dx):
        p = E.SubElement(pts, "Point")
        E.SubElement(p, "X").text = f"{px:g}"
        E.SubElement(p, "Y").text = "0"


def pruefe_ids(t: E._ElementTree) -> None:
    doppelt = [k for k, n in Counter(t.xpath("//Id/text()")).items() if n > 1 and k.startswith("1953")]
    assert not doppelt, doppelt[:5]


def build_pml(mutante: bool = False) -> E._ElementTree:
    """mutante=True: Sperre schließt nie, Fahrt ohne feste Fahrzeit. Die Prüfgrößen müssen dann abweichen."""
    t = parse(PML_VORLAGE)
    main = t.xpath("//ActiveObjectClass[Name='Main']")[0]
    paket: str = str(main.xpath("Connectors/Connector/SourceEmbeddedObjectReference/PackageName/text()")[0])
    eo = main.find("EmbeddedObjects")
    blk: dict[str, E._Element] = {o.findtext("Name"): o for o in eo}

    # Wenige Ankünfte: 0,007 je Sekunde, also rund 300 Aufträge in 12 Stunden
    param(blk["source1"], "rate", "0.004", ("RateUnits", "PER_SECOND"))
    param(blk["source2"], "rate", "0.003", ("RateUnits", "PER_SECOND"))

    # Warteschlange und Sperre zwischen Freigabe des Transporters und der Fahrt zum Ausgang
    puffer = clone(parse(QUEUE_VORLAGE).xpath("//EmbeddedObject[Name='queue']")[0])
    settext(puffer, "Name", "puffer")
    clear_params(puffer)
    param(puffer, "maximumCapacity", "true")
    for wert in puffer.findall("GenericParameterSubstitute/GenericParameterSubstituteValue"):
        wert.getparent().remove(wert)
    puffer.find("X").text, puffer.find("Y").text = "600", "100"
    sperre = clone(parse(HOLD_VORLAGE).xpath("//EmbeddedObject[Name='hold']")[0])
    settext(sperre, "Name", "sperre")
    clear_params(sperre)
    if not mutante:
        param(sperre, "mode", "self.BLOCK_AFTER_N_ENTITIES")
        param(sperre, "nEntitiesForSelfBlock", "1")
    sperre.find("X").text, sperre.find("Y").text = "700", "110"
    anker = blk["releaseTransporter"]
    anker.addnext(puffer)
    puffer.addnext(sperre)
    blk["puffer"], blk["sperre"] = puffer, sperre

    # Fahrt mit fester Fahrzeit, Zähler für die Prüfung, Sperre nach der Fahrt wieder öffnen
    fahrt = blk["moveToExit"]
    if not mutante:
        param(fahrt, "movementType", "self.MOVE_TRIP_TIME")
        param(fahrt, "tripTime", str(FAHRZEIT_S), ("TimeUnits", "SECOND"))
    param(fahrt, "onEnter", "aufSchiene++; maxAufSchiene = Math.max(maxAufSchiene, aufSchiene); fahrtStart = time();")
    param(fahrt, "onExit", "double dauer = time() - fahrtStart;\nfahrzeitSumme += dauer; fahrzeitMin = Math.min(fahrzeitMin, dauer); fahrzeitMax = Math.max(fahrzeitMax, dauer);\n"
                           "fahrten++; aufSchiene--;\nsperre.unblock();")
    fahrt.find("X").text = "780"
    blk["sink"].find("X").text = "880"

    conns = main.find("Connectors")
    for c in list(conns):
        ziel = c.findtext("SourceEmbeddedObjectReference/ItemName")
        quelle = c.findtext("TargetEmbeddedObjectReference/ItemName")
        if {ziel, quelle} in ({"moveToExit", "releaseTransporter"}, {"moveToExit", "sink"}):
            conns.remove(c)
    verbinder(conns, paket, "verbindungPuffer", ("puffer", "Queue", "in"), ("releaseTransporter", "Release", "out"), 600, 120, -50)
    verbinder(conns, paket, "verbindungSperre", ("sperre", "Hold", "in"), ("puffer", "Queue", "out"), 700, 120, -60)
    verbinder(conns, paket, "verbindungFahrt", ("moveToExit", "MoveTo", "in"), ("sperre", "Hold", "out"), 780, 120, -60)
    verbinder(conns, paket, "verbindungSenke", ("sink", "Sink", "in"), ("moveToExit", "MoveTo", "out"), 880, 120, -60)

    for name, text in BESCHREIBUNG.items():
        beschreibe(blk[name], text)
    beschreibe(main, "Probe P2 und P3 (KI-gestützt erzeugt): Minimodell nur aus Blöcken der Process Modeling Library.")

    klassencode(main, """// Probe P2: Zähler für die Prüfung von Sperre und fester Fahrzeit
public int aufSchiene = 0;
public int maxAufSchiene = 0;
public int fahrten = 0;
public double fahrtStart = 0;
public double fahrzeitSumme = 0;
public double fahrzeitMin = Double.POSITIVE_INFINITY;
public double fahrzeitMax = 0;""")
    pruefereignisse(main, ''' w.accept("zeit_s", time());
 w.accept("angekommen", (double) (source1.count() + source2.count()));
 w.accept("fertig", (double) sink.count());
 w.accept("fahrten", (double) fahrten);
 w.accept("fahrzeit_mittel_s", fahrten > 0 ? fahrzeitSumme / fahrten : 0);
 w.accept("fahrzeit_min_s", fahrzeitMin);
 w.accept("fahrzeit_max_s", fahrzeitMax);
 w.accept("max_auf_schiene", (double) maxAufSchiene);
 w.accept("auf_schiene_jetzt", (double) aufSchiene);
 w.accept("puffer_jetzt", (double) puffer.size());
 w.accept("sperre_geschlossen", sperre.isBlocked() ? 1.0 : 0.0);
 w.accept("transporter", (double) resourcePool.size());
 w.accept("auslastung_transporter", resourcePool.utilization());''', "sink.count()")
    autostart(t)
    pruefe_ids(t)
    return t


def build_gegenprobe() -> E._ElementTree:
    t = parse(MHL_VORLAGE)
    main = t.xpath("//ActiveObjectClass[Name='Main']")[0]
    blk: dict[str, E._Element] = {o.findtext("Name"): o for o in main.find("EmbeddedObjects")}
    param(blk["source"], "rate", "2", ("RateUnits", "PER_MINUTE"))
    klassencode(main, "// Gegenprobe zu P2: Modell mit Förderband aus der Material Handling Library")
    pruefereignisse(main, ''' w.accept("zeit_s", time());
 w.accept("fertig", (double) sink.count());''', "sink.count()")
    autostart(t)
    pruefe_ids(t)
    return t


def schreibe(t: E._ElementTree, vorlage: Path, ordner: Path, dateiname: str) -> dict[str, object]:
    ordner.mkdir(parents=True, exist_ok=False)
    for eintrag in vorlage.parent.iterdir():
        if eintrag == vorlage:
            continue
        if eintrag.is_dir():
            shutil.copytree(eintrag, ordner / eintrag.name)
        else:
            shutil.copy2(eintrag, ordner / eintrag.name)
    alp = ordner / dateiname
    with alp.open("xb") as f:
        f.write(E.tostring(t, xml_declaration=True, encoding="UTF-8"))
    bibliotheken = sorted({o.findtext("ActiveObjectClass/PackageName") for o in t.iter("EmbeddedObject")})
    return {"vorlage": str(vorlage), "vorlage_sha256": hashlib.sha256(vorlage.read_bytes()).hexdigest(),
            "modell": str(alp), "modell_sha256": hashlib.sha256(alp.read_bytes()).hexdigest(),
            "pakete_der_bloecke": bibliotheken, "beschreibungen": len(list(t.iter("Description")))}


def main() -> None:
    ziel = Path(sys.argv[1]).resolve()
    ziel.mkdir(parents=True, exist_ok=False)
    bericht: dict[str, object] = {
        "horizont_s": HORIZONT_S, "herzschlag_s": HERZSCHLAG_S, "fahrzeit_s": FAHRZEIT_S,
        "pml": schreibe(build_pml(), PML_VORLAGE, ziel / "pml", "P2Pml.alp"),
        "gegenprobe": schreibe(build_gegenprobe(), MHL_VORLAGE, ziel / "gegenprobe", "P2Gegenprobe.alp"),
        "pml_mutante": schreibe(build_pml(mutante=True), PML_VORLAGE, ziel / "pml-mutante", "P2PmlMutante.alp"),
    }
    with (ziel / "build-report.json").open("x", encoding="utf-8") as f:
        json.dump(bericht, f, indent=2, ensure_ascii=False)
    print(json.dumps(bericht, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
