"""Nachtlauf Stufe 1 der Kombinationssuche (U04): alle 28.672 Kombinationen × 30 Schichten in AnyLogic.

Das Raster wird in Blöcke zu je BLOCK Kombinationen geteilt. Jeder Block ist ein eigener, begrenzter AnyLogic-Lauf
(systemd-Unit mit MemoryMax 4G, eigenes Laufverzeichnis) mit dem unveränderten Experiment Kombinationssuche, nur mit
Startversatz und so vielen Läufen, wie der Block hat. Stufe 1 sind die ersten 860.160 Läufe des Experiments. Jeder Lauf hängt nur von Kombination und Startwert ab, deshalb ergibt die Aufteilung dieselben Zahlen
wie ein einziger Lauf. Vorteil: Ein Absturz kostet höchstens einen Block, ein Neustart setzt beim ersten offenen
Block fort.

Schutz gegen Überlastung: höchstens PARALLEL Blöcke gleichzeitig, kein neuer Block unter MIN_FREI_GB freiem Speicher,
je Block Zeitgrenze ZEITGRENZE_S (nur für diesen Nachtlauf über der 90-s-Grenze der Proben), ein Wiederholversuch.
Wächter: Bleibt AnyLogic beim Bauen hängen (ConcurrentModificationException im Codegenerator, bekanntes
IDE-Rennen), entsteht keine results.csv. Nach START_FRIST_S ohne Ergebnisdatei beendet der Wächter die Unit, der
Block startet neu.

Aufruf vom Projektverzeichnis: python3 -m gruppenprojekt.modell.nachtlauf_raster <modell.alp> <ziel> [--bloecke 0-31]
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import ModuleType

from lxml import etree as E

from gruppenprojekt.proben import lauf as L

BLOCK: int = 896              # Kombinationen je Block, 28.672 / 896 = 32 Blöcke
KOMBINATIONEN: int = 28672
N: int = 30
PARALLEL: int = 2
MIN_FREI_GB: float = 6.0
ZEITGRENZE_S: float = 2700.0
START_FRIST_S: float = 300.0
_sperre = threading.Lock()
_lade_runner_original = L.lade_runner


def runner_ohne_90s_grenze() -> ModuleType:
    modul: ModuleType = _lade_runner_original()
    modul.MAX_TIMEOUT_SECONDS = ZEITGRENZE_S  # nur in diesem Prozess
    return modul


def frei_gb() -> float:
    for z in Path("/proc/meminfo").read_text().splitlines():
        if z.startswith("MemAvailable:"):
            return int(z.split()[1]) / 1024 / 1024
    return 0.0


def waechter(ziel: Path, ende: threading.Event) -> None:
    """Beendet AnyLogic-Units dieses Nachtlaufs, die nach START_FRIST_S noch keine Ergebnisdatei geschrieben haben."""
    import subprocess
    while not ende.wait(30):
        units = subprocess.run(["systemctl", "--user", "list-units", "anylogic-probe-*", "--no-legend", "--plain"],
                               capture_output=True, text=True).stdout
        for zeile in units.splitlines():
            if str(ziel) not in zeile or "ANYLOGIC_RESULT_PATH=" not in zeile:
                continue
            unit = zeile.split()[0]
            ergebnis = Path(zeile.split("ANYLOGIC_RESULT_PATH=")[1].split()[0])
            start_us = subprocess.run(["systemctl", "--user", "show", unit, "-p", "ActiveEnterTimestampMonotonic",
                                       "--value"], capture_output=True, text=True).stdout.strip()
            jetzt_s = float(Path("/proc/uptime").read_text().split()[0])
            alter = jetzt_s - int(start_us or 0) / 1e6 if start_us and start_us != "0" else 0.0
            if not ergebnis.exists() and alter > START_FRIST_S:
                protokoll(ziel, f"Wächter: {ergebnis.parent.name} nach {alter:.0f} s ohne Ergebnisdatei, beende {unit}")
                subprocess.run(["systemctl", "--user", "stop", unit])


def protokoll(ziel: Path, text: str) -> None:
    with _sperre, (ziel / "nachtlauf.log").open("a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + text + "\n")


def block_modell(quelle: Path, ziel: Path, b: int) -> Path:
    """Kopie des Prüfmodells, deren Kombinationssuche nur Block b rechnet (Laufnummern um den Versatz verschoben)."""
    ordner: Path = ziel / "modelle" / f"block{b:02d}"
    if (ordner / quelle.name).is_file():
        return ordner / quelle.name
    ordner.mkdir(parents=True)
    t = E.parse(str(quelle), E.XMLParser(strip_cdata=False, huge_tree=True))
    (pv,) = t.xpath("//ParamVariationExperiment[Name='Kombinationssuche']")
    versatz, anzahl = b * BLOCK * N, BLOCK * N
    for code in pv.iter("Code"):
        if code.text and "index" in code.text:
            code.text = E.CDATA(code.text.replace("index", f"(index + {versatz})"))
    pv.find("NumberOfRuns").text = str(anzahl)
    ac = pv.find("AdditionalClassCode")
    ac.text = E.CDATA(re.sub(r"PRUEF_ANZAHL = \d+;", f"PRUEF_ANZAHL = {anzahl};", ac.text, count=1))
    for d in quelle.parent.iterdir():
        if d.is_dir():
            shutil.copytree(d, ordner / d.name)
    with (ordner / quelle.name).open("xb") as f:
        f.write(E.tostring(t, xml_declaration=True, encoding="UTF-8"))
    return ordner / quelle.name


def fertig(ziel: Path, b: int) -> bool:
    return (ziel / "fertig" / f"block{b:02d}.csv").is_file()


def rechne(quelle: Path, ziel: Path, b: int) -> bool:
    for versuch in (1, 2):
        while frei_gb() < MIN_FREI_GB:
            protokoll(ziel, f"block{b:02d} wartet, nur {frei_gb():.1f} GB frei")
            time.sleep(60)
        modell = block_modell(quelle, ziel, b)
        protokoll(ziel, f"block{b:02d} Start Versuch {versuch}, {frei_gb():.1f} GB frei")
        meta = L.lauf(modell, "Kombinationssuche", f"block{b:02d}", ziel / "laeufe", ZEITGRENZE_S)
        ordner = Path(str(meta["laufordner"]))
        zeilen = sum(1 for _ in (ordner / "results.csv").open()) - 1 if (ordner / "results.csv").is_file() else 0
        protokoll(ziel, f"block{b:02d} Ende {meta['ende_grund']} nach {meta['dauer_sekunden']} s, {zeilen} Zeilen")
        if meta["erfolg"] and zeilen == BLOCK * N:
            (ziel / "fertig").mkdir(exist_ok=True)
            shutil.copy2(ordner / "results.csv", ziel / "fertig" / f"block{b:02d}.csv")
            return True
    return False


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("modell", type=Path)
    ap.add_argument("ziel", type=Path)
    ap.add_argument("--bloecke", default=f"0-{KOMBINATIONEN // BLOCK - 1}")
    ap.add_argument("--nur-waechter", action="store_true", help="nur den Wächter für einen laufenden Nachtlauf starten")
    a = ap.parse_args()
    ende = threading.Event()
    if a.nur_waechter:
        waechter(a.ziel.resolve(), ende)
        return 0
    threading.Thread(target=waechter, args=(a.ziel.resolve(), ende), daemon=True).start()
    von, bis = (int(x) for x in a.bloecke.split("-"))
    L.lade_runner = runner_ohne_90s_grenze           # Zeitgrenze nur für diesen Nachtlauf anheben
    L.lies_csv = lambda pfad: []                      # Ergebniszeilen nicht zusätzlich in metadata.json kopieren
    a.ziel.mkdir(parents=True, exist_ok=True)
    offen = [b for b in range(von, bis + 1) if not fertig(a.ziel, b)]
    protokoll(a.ziel, f"Start, offene Blöcke {offen}")
    with ThreadPoolExecutor(PARALLEL) as ex:
        erg = dict(zip(offen, ex.map(lambda b: rechne(a.modell.resolve(), a.ziel.resolve(), b), offen)))
    ende.set()
    fehl = [b for b, ok in erg.items() if not ok]
    protokoll(a.ziel, f"Ende, fehlgeschlagen {fehl}")
    (a.ziel / "status.json").write_text(json.dumps({"fehlgeschlagen": fehl, "fertig": sorted(
        int(p.stem[5:]) for p in (a.ziel / "fertig").glob("block*.csv"))}))
    return 1 if fehl else 0


if __name__ == "__main__":
    sys.exit(main())
