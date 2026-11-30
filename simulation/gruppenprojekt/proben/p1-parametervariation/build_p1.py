"""Probe P1: Läuft ein Parameter-Variation-Experiment der AnyLogic PLE ohne Bedienung auf dem VPS?

Ausgangsmodell ist die gelieferte Fahrradwerkstatt aus der Vorlesungsübung
(`spikes/anylogic-ple/fahrradwerkstatt/build-v3/lieferung`, nur gelesen). Die Probe ergänzt:

- zwei Parameter in Main: `startwert` (Zufallsstartwert) und `laufIndex`,
- ein Experiment `ParameterVariation` mit frei definierten Parametern (Freeform):
  Mechaniker 3, 4, 5 mit je drei Startwerten, also 9 Läufe,
- Ergebniszeile je Lauf und Fertig-Marker nach dem letzten Lauf.

Die Struktur des Experiments stammt aus dem Herstellerbeispiel
„Write Experiment Parameters to New File“ (nur gelesen).

Aufruf: python3 build_p1.py <neuer-ordner> [--parallel]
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
BASIS: Path = SPIKE / "fahrradwerkstatt/build-v3/lieferung/Fahrradwerkstatt.alp"
PV_VORLAGE: Path = EX / "basicmodels/Write Experiment Parameters to New File/Write Experiment Parameters to New File.alp"
NEXT_ID: int = 1952000000000
LAEUFE: int = 9
STOPPZEIT_MIN: float = 600.0


def uid() -> str:
    global NEXT_ID
    NEXT_ID += 1
    return str(NEXT_ID)


def parse(pfad: Path) -> E._ElementTree:
    return E.parse(str(pfad), E.XMLParser(strip_cdata=False, huge_tree=True))


def cdata(knoten: E._Element, tag: str, text: str) -> E._Element:
    kind = knoten.find(tag)
    if kind is None:
        kind = E.SubElement(knoten, tag)
    kind.text = E.CDATA(text)
    return kind


KLASSENCODE: str = f"""
// Probe P1 (KI-gestützt erzeugt): Ergebniszeile je Lauf, Marker nach dem letzten Lauf.
private int probeGeschrieben = 0;

public synchronized void probeZeile(String zeile) {{
  String ziel = System.getenv("ANYLOGIC_RESULT_PATH");
  if (ziel == null) return;
  try {{
    java.nio.file.Path p = java.nio.file.Paths.get(ziel);
    if (probeGeschrieben == 0) java.nio.file.Files.writeString(p,
        "lauf_index,iteration,mitarbeiter,mechaniker,startwert,zeit_min,fertig,durchlaufzeit_mittel\\n",
        java.nio.file.StandardOpenOption.CREATE_NEW);
    java.nio.file.Files.writeString(p, zeile + "\\n", java.nio.file.StandardOpenOption.APPEND);
    probeGeschrieben++;
    if (probeGeschrieben == {LAEUFE}) java.nio.file.Files.writeString(java.nio.file.Paths.get(ziel + ".done"),
        System.getenv("ANYLOGIC_RUN_ID"), java.nio.file.StandardOpenOption.CREATE_NEW);
  }} catch (Exception e) {{ throw new RuntimeException(e); }}
}}

private void probeFehler(Throwable error) {{
  error.printStackTrace();
  String ziel = System.getenv("ANYLOGIC_RESULT_PATH");
  if (ziel == null) return;
  try {{
    java.io.StringWriter sw = new java.io.StringWriter();
    error.printStackTrace(new java.io.PrintWriter(sw));
    java.nio.file.Files.writeString(java.nio.file.Paths.get(ziel + ".error"), sw.toString(),
        java.nio.file.StandardOpenOption.CREATE, java.nio.file.StandardOpenOption.APPEND);
  }} catch (Exception ignored) {{ ignored.printStackTrace(); }}
}}

@Override public void onError(Throwable error) {{ probeFehler(error); }}
@Override public void onError(Throwable error, Agent root) {{ probeFehler(error); }}
"""

NACH_LAUF: str = (
    'probeZeile(root.laufIndex + "," + getCurrentIteration() + "," + root.anzahlMitarbeiter + "," + root.anzahlMechaniker + "," '
    '+ root.startwert + "," + root.time() + "," + root.kundeGeht.count() + "," + root.mittel(root.statDurchlaufzeit));'
)


def build(parallel: bool) -> E._ElementTree:
    t = parse(BASIS)
    root = t.getroot()
    main = root.xpath("//ActiveObjectClass[Name='Main']")[0]

    # Zwei zusätzliche Parameter in Main
    variablen = main.find("Variables")
    vorlage = variablen.xpath("Variable[Name='anzahlMitarbeiter']")[0]
    for i, (name, default) in enumerate((("startwert", "1"), ("laufIndex", "-1"))):
        p = copy.deepcopy(vorlage)
        for el in p.iter("Id"):
            el.text = uid()
        cdata(p, "Name", name)
        p.find("Y").text = str(610 + 25 * i)
        cdata(p.find("Properties/DefaultValue"), "Code", default)
        alt = p.find("Properties/OnChangeCode")
        if alt is not None:
            alt.getparent().remove(alt)
        variablen.append(p)
    param_id: dict[str, str] = {v.findtext("Name"): v.findtext("Id") for v in variablen.xpath("Variable[@Class='Parameter']")}

    # Experiment Parameter-Variation
    pv = copy.deepcopy(parse(PV_VORLAGE).getroot().find(".//ParamVariationExperiment"))
    pv.set("ActiveObjectClassId", main.findtext("Id"))
    pv.find("Id").text = uid()
    cdata(pv, "Name", "ParameterVariation")
    for tag in ("Description", "Import", "Variables", "Functions", "Connectivity", "FreeformParamValue", "RangeVariationParamValue"):
        for el in pv.findall(tag):
            pv.remove(el)
    praes = pv.find("Presentation")
    for el in list(praes):
        praes.remove(el)
    praes.text = None
    code = E.Element("AdditionalClassCode")
    code.text = E.CDATA(KLASSENCODE)
    pv.find("Name").addnext(code)
    setup = E.Element("InitialSetupCode")
    setup.text = E.CDATA('if (System.getenv("ANYLOGIC_RESULT_PATH") != null) { run(); }')
    pv.find("CommandLineArguments").addnext(setup)
    vor = E.Element("BeforeSimulationRunCode")
    vor.text = E.CDATA("root.getEngine().getDefaultRandomGenerator().setSeed(root.startwert);")
    pv.find("CustomGeneratorCode").addnext(vor)
    cdata(pv, "AfterSimulationRunCode", NACH_LAUF)
    pv.find("AllowParallelEvaluations").text = "true" if parallel else "false"
    pv.find("UseFreeformParameters").text = "true"
    pv.find("NumberOfRuns").text = str(LAEUFE)
    ausdruck: dict[str, str] = {
        "anzahlMitarbeiter": "4",
        "anzahlMechaniker": "3 + index / 3",
        "startwert": "1 + index % 3",
        "laufIndex": "index",
    }
    assert set(ausdruck) == set(param_id), (sorted(ausdruck), sorted(param_id))
    anker = pv.find("NumberOfRuns")
    for name, expr in ausdruck.items():
        f = E.Element("FreeformParamValue")
        E.SubElement(f, "Id").text = param_id[name]
        wert = E.SubElement(f, "Expression", Class="CodeValue")
        cdata(wert, "Code", expr)
        anker.addnext(f)
        anker = f
    for name in ausdruck:
        r = E.Element("RangeVariationParamValue")
        E.SubElement(r, "Id").text = param_id[name]
        E.SubElement(r, "Type").text = "FIXED"
        anker.addnext(r)
        anker = r
    zeit = pv.find("ModelTimeProperties")
    cdata(zeit, "StopOption", "Stop at specified time")
    cdata(zeit, "FinalTime", f"{STOPPZEIT_MIN}")
    cdata(pv.find("PresentationProperties"), "Title", "Fahrradwerkstatt : ParameterVariation (Probe P1)")
    root.find("Model/Experiments").append(pv)

    doppelt = [k for k, n in Counter(t.xpath("//Id/text()")).items() if n > 1 and k not in set(param_id.values())]
    assert not doppelt, doppelt[:5]
    return t


def main() -> None:
    ziel = Path(sys.argv[1]).resolve()
    parallel: bool = "--parallel" in sys.argv[2:]
    ziel.mkdir(parents=True, exist_ok=False)
    shutil.copytree(BASIS.parent / "3d", ziel / "3d")
    alp = ziel / "Fahrradwerkstatt.alp"
    with alp.open("xb") as f:
        f.write(E.tostring(build(parallel), xml_declaration=True, encoding="UTF-8"))
    bericht: dict[str, object] = {
        "basis": str(BASIS), "basis_sha256": hashlib.sha256(BASIS.read_bytes()).hexdigest(),
        "pv_vorlage": str(PV_VORLAGE), "pv_vorlage_sha256": hashlib.sha256(PV_VORLAGE.read_bytes()).hexdigest(),
        "modell": str(alp), "modell_sha256": hashlib.sha256(alp.read_bytes()).hexdigest(),
        "laeufe": LAEUFE, "stoppzeit_min": STOPPZEIT_MIN, "parallel": parallel,
    }
    with (ziel / "build-report.json").open("x", encoding="utf-8") as f:
        json.dump(bericht, f, indent=2, ensure_ascii=False)
    print(json.dumps(bericht, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
