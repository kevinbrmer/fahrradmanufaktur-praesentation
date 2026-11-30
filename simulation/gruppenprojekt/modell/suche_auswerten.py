"""Kombinationssuche (U04): Lauf in AnyLogic zu Ende rechnen und als gespeichertes Ergebnis ins Modell übernehmen.

Ablauf nach dem Nachtlauf (nachtlauf_raster.py, Stufe 1 in 32 Blöcken):
1. stufe1: Schicht-DB je Kombination aus den Block-Ergebnissen summieren, Vollständigkeit prüfen.
2. rest:   Stufe 2 und 3 mit dem Experiment Kombinationssuche selbst rechnen. Dazu bekommt eine Kopie des Prüfmodells
           die Summen aus Stufe 1 vorgegeben und beginnt bei der ersten Laufnummer von Stufe 2. Alles Weitere
           (Rangfolge, Top 25, Empfehlung, Nachbarn) entscheidet der Java-Code des Experiments.
3. auswerten: Tabellen und Fazit je Stufe in derselben Form wie im Experiment nach gespeichert.json schreiben.

Aufruf vom Projektverzeichnis:
  python3 -m gruppenprojekt.modell.suche_auswerten <prüfmodell.alp> <nachtlauf-ordner> <ziel-ordner>
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import statistics
import sys
import time
from pathlib import Path

from lxml import etree as E

from gruppenprojekt.modell import nachtlauf_raster as NL
from gruppenprojekt.modell import szenarien as sz
from gruppenprojekt.proben import lauf as L
from gruppenprojekt.referenz import szenariosuche as su
from gruppenprojekt.referenz.des import Parameter

T99: float = 1.9842169515864174
N1, N2, N3 = len(su.RASTER_SEEDS), len(su.BEWERTUNG_SEEDS), len(su.NACHBAR_SEEDS)
KOMB: int = len(su.raster())
R1: int = KOMB * N1


def zahl(x: float, vorzeichen: bool = False) -> str:
    """Deutsche Tausenderpunkte wie String.format("%,.0f") unter deutschem Gebietsschema."""
    t = f"{x:+,.0f}" if vorzeichen else f"{x:,.0f}"
    return t.replace(",", ".")


def halb(x: list[float]) -> float:
    return T99 * statistics.stdev(x) / len(x) ** 0.5


def stufe1(nacht: Path) -> list[float]:
    """Summe des Schicht-DB über die 30 Startwerte je Rasterkombination, in Rasterreihenfolge."""
    summe = [0.0] * KOMB
    gesehen = [0] * KOMB
    raster = su.raster()
    for datei in sorted((nacht / "fertig").glob("block*.csv")):
        for r in csv.DictReader(datei.open(encoding="utf-8")):
            i = int(r["lauf_index"])
            k = i // N1
            p = raster[k]
            assert int(r["startwert"]) == su.RASTER_SEEDS.start + i % N1 and int(r["pool"]) == p.pool, (datei, i)
            assert r["regel"] == p.prioritaet and [int(r[c]) for c in ("wip_city", "wip_mtb", "wip_ebike")] == list(p.wip)
            summe[k] += float(r["kosten_schicht_db"])
            gesehen[k] += 1
    fehlt = [k for k, g in enumerate(gesehen) if g != N1]
    if fehlt:
        raise SystemExit(f"Stufe 1 unvollständig: {len(fehlt)} Kombinationen ohne {N1} Läufe, erste {fehlt[:5]}")
    return summe


def rest_modell(quelle: Path, summe: list[float], ziel: Path) -> Path:
    """Kopie des Prüfmodells, deren Kombinationssuche mit fertiger Stufe 1 (vorgegebene Summen) bei Stufe 2 beginnt."""
    ordner = ziel / "rest-modell"
    ordner.mkdir(parents=True)
    summen = ordner / "summe1.txt"
    summen.write_text("\n".join(repr(x) for x in summe), encoding="utf-8")
    t = E.parse(str(quelle), E.XMLParser(strip_cdata=False, huge_tree=True))
    (pv,) = t.xpath("//ParamVariationExperiment[Name='Kombinationssuche']")
    for code in [*pv.iter("Code"), pv.find("AfterSimulationRunCode")]:
        if code.text and "index" in code.text:
            code.text = E.CDATA(code.text.replace("index", "(index + R1)"))
    ac = pv.find("AdditionalClassCode")
    text = ac.text
    for alt, neu in (("public double[] summe1 = new double[KOMBINATIONEN];",
                      "public double[] summe1 = ladeSumme1();\n"
                      "private static double[] ladeSumme1() {\n"
                      f"  try {{ return java.nio.file.Files.readAllLines(java.nio.file.Paths.get({json.dumps(str(summen))}))"
                      ".stream().mapToDouble(Double::parseDouble).toArray(); }\n"
                      "  catch (java.io.IOException e) { throw new RuntimeException(e); }\n}"),
                     ("public int fertig = 0;", "public int fertig = R1;")):
        assert text.count(alt) == 1, alt
        text = text.replace(alt, neu)
    gesamt = int(text.split("public static final int PRUEF_ANZAHL = ")[1].split(";")[0])
    text = text.replace(f"PRUEF_ANZAHL = {gesamt};", f"PRUEF_ANZAHL = {gesamt - R1};")
    ac.text = E.CDATA(text)
    pv.find("NumberOfRuns").text = str(gesamt - R1)
    for d in quelle.parent.iterdir():
        if d.is_dir():
            shutil.copytree(d, ordner / d.name)
    (ordner / quelle.name).write_bytes(E.tostring(t, xml_declaration=True, encoding="UTF-8"))
    return ordner / quelle.name


def aus_zeile(r: dict[str, str]) -> Parameter:
    return Parameter(pool=int(r["pool"]), prioritaet=r["regel"],
                     zusatzpersonen=frozenset(x for x in r["zusatzpersonen"].split(";") if x),
                     zweiter_arbeitsplatz=r["zweiter_arbeitsplatz"] or None, zweite_kabine=r["zweite_kabine"] == "true",
                     zweiter_stapler=r["zweiter_stapler"] == "true", puffer_10=r["puffer10"] == "true",
                     wip=(int(r["wip_city"]), int(r["wip_mtb"]), int(r["wip_ebike"])))


def auswerten(summe: list[float], rest_csv: Path) -> dict[str, object]:
    """Tabellen und Fazit je Stufe, nachgerechnet aus den Rohdaten und gegen die Auswahl des Java-Codes geprüft."""
    raster = su.raster()
    rang = sorted(range(KOMB), key=lambda k: -summe[k])           # stabil wie java.util.Arrays.sort
    tab1 = [[str(i + 1), sz.kurzname(raster[k]), zahl(summe[k] / N1)] for i, k in enumerate(rang[:su.TOP])]
    ist = raster.index(Parameter())
    fazit1 = (f"Ist-Zustand auf Rang {zahl(rang.index(ist) + 1)} von {zahl(KOMB)} ({zahl(summe[ist] / N1)} €). "
              f"Spannweite aller Kombinationen: {zahl(summe[rang[-1]] / N1)} € bis {zahl(summe[rang[0]] / N1)} €.")
    zeilen: dict[int, list[dict[str, str]]] = {}
    for r in csv.DictReader(rest_csv.open(encoding="utf-8")):
        zeilen.setdefault(int(r["lauf_index"]), []).append(r)
    r2 = {i - R1: z[0] for i, z in zeilen.items() if i < R1 + (su.TOP + 1) * N2}
    r3 = {i - R1 - (su.TOP + 1) * N2: z[0] for i, z in zeilen.items() if i >= R1 + (su.TOP + 1) * N2}
    db2 = [[float(r2[z * N2 + j]["kosten_schicht_db"]) for j in range(N2)] for z in range(su.TOP + 1)]
    erwartet2 = [Parameter(), *(raster[k] for k in rang[:su.TOP])]
    for z in range(su.TOP + 1):
        assert aus_zeile(r2[z * N2]) == erwartet2[z], ("Stufe 2", z)
        assert int(r2[z * N2]["startwert"]) == su.BEWERTUNG_SEEDS.start
    sieger = max(range(1, su.TOP + 1), key=lambda z: (statistics.fmean(db2[z]), -z))
    empf = erwartet2[sieger]
    tab2 = []
    for z in range(su.TOP + 1):
        d = [a - b for a, b in zip(db2[z], db2[0])]
        tab2.append(["Ist-Zustand" if z == 0 else f"{z}. {sz.kurzname(erwartet2[z])}",
                     f"{zahl(statistics.fmean(db2[z]))} ± {zahl(halb(db2[z]))}",
                     "—" if z == 0 else f"{zahl(statistics.fmean(d), True)} ± {zahl(halb(d))}"])
    fazit2 = f"Empfehlung: {sz.kurzname(empf)}, {zahl(statistics.fmean(db2[sieger]))} € je Schicht."
    nb = su.nachbarn(empf)
    db3 = [[float(r3[z * N3 + j]["kosten_schicht_db"]) for j in range(N3)] for z in range(len(nb) + 1)]
    for z, p in enumerate([empf, *nb]):
        assert aus_zeile(r3[z * N3]) == p, ("Stufe 3", z)
    tab3, besser = [], 0
    for z, p in enumerate(nb, 1):
        d = [a - b for a, b in zip(db3[z], db3[0])]
        m, h = statistics.fmean(d), halb(d)
        besser += m - h > 0
        tab3.append([sz.aenderung(empf, p), f"{zahl(m, True)} ± {zahl(h)}",
                     "gesichert besser" if m - h > 0 else "gesichert schlechter" if m + h < 0 else "nicht unterscheidbar"])
    fazit3 = (f"Keine der {len(nb)} Einzeländerungen ist gesichert besser. Die Empfehlung ist bestätigt." if besser == 0
              else f"{besser} Einzeländerung(en) gesichert besser. Die Suche müsste von dort aus weiterlaufen.")
    return {"tab1": tab1, "fazit1": fazit1, "tab2": tab2, "fazit2": fazit2, "tab3": tab3, "fazit3": fazit3,
            "empfehlung": sz.kurzname(empf), "ist_rang": rang.index(ist) + 1,
            "mittel_alle": [x / N1 for x in summe]}


def laufzeit_stunden(nacht: Path, rest_meta: dict[str, object]) -> float:
    """Rechenzeit, wenn alles in einem Experiment nacheinander läuft: Summe der Blockdauern plus Stufe 2 und 3."""
    s = 0.0
    for z in (nacht / "nachtlauf.log").read_text(encoding="utf-8").splitlines():
        if " Ende marker nach " in z:
            s += float(z.split(" Ende marker nach ")[1].split(" s")[0])
    return (s + float(rest_meta["dauer_sekunden"])) / 3600


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("modell", type=Path)
    ap.add_argument("nacht", type=Path)
    ap.add_argument("ziel", type=Path)
    a = ap.parse_args()
    a.ziel = a.ziel.resolve()  # lauf() findet die Modellkopie nur über den absoluten Pfad
    summe = stufe1(a.nacht)
    a.ziel.mkdir(parents=True, exist_ok=False)
    modell = rest_modell(a.modell.resolve(), summe, a.ziel.resolve())
    L.lade_runner = NL.runner_ohne_90s_grenze
    L.lies_csv = lambda pfad: []
    meta = L.lauf(modell, "Kombinationssuche", "rest", a.ziel / "laeufe", NL.ZEITGRENZE_S)
    if not meta["erfolg"]:
        raise SystemExit(f"Lauf Stufe 2 und 3 fehlgeschlagen: {meta['ende_grund']}")
    erg = auswerten(summe, Path(str(meta["laufordner"])) / "results.csv")
    erg["stunden"] = round(laufzeit_stunden(a.nacht, meta), 1)
    erg["datum"] = time.strftime("%d.%m.%Y")
    (a.ziel / "gespeichert.json").write_text(json.dumps(erg, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: erg[k] for k in ("empfehlung", "ist_rang", "stunden", "fazit1", "fazit2", "fazit3")},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
