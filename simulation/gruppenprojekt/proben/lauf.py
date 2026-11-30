"""Nativer AnyLogic-Lauf für die Proben aus Paket 0 (begrenzte systemd-Unit, eigener Laufordner).

Nutzt die Befehlszeile des geprüften Runners `spikes/anylogic-ple/runner-package/run_native_v2.py`
(MemoryMax, RuntimeMaxSec, kein Netz, eigenes HOME) und ergänzt zwei Dinge:
den Namen des Experiments und beliebige Begleitdateien des Modells.

Erfolg heißt hier nur: Das Modell hat seine Ergebnisdatei und den Marker mit der Lauf-ID
geschrieben. Ob die Zahlen fachlich stimmen, prüft das Skript der jeweiligen Probe.

Aufruf: python3 lauf.py <modell.alp> <experiment> <label> <laufordner-basis> [--timeout 90]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path
from types import ModuleType

from lxml import etree as E

PROJEKT: Path = Path(__file__).resolve().parents[2]
RUNNER_PFAD: Path = PROJEKT / "spikes/anylogic-ple/runner-package/run_native_v2.py"


def lade_runner() -> ModuleType:
    spec = importlib.util.spec_from_file_location("bounded_runner", RUNNER_PFAD)
    assert spec and spec.loader
    modul: ModuleType = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = modul
    spec.loader.exec_module(modul)
    return modul


def lies_csv(pfad: Path) -> list[dict[str, str]]:
    with pfad.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def bildschirmfoto(laufordner: Path) -> None:
    """Foto des virtuellen Bildschirms dieses Laufs (Beleg, was AnyLogic anzeigt)."""
    for proc in Path("/proc").iterdir():
        if not proc.name.isdigit():
            continue
        try:
            args: list[str] = (proc / "cmdline").read_bytes().decode(errors="replace").split("\0")
            if args and args[0].endswith("Xvfb") and str(laufordner) in " ".join(args):
                env: dict[str, str] = dict(os.environ, DISPLAY=args[1], XAUTHORITY=args[args.index("-auth") + 1])
                subprocess.run(["import", "-window", "root", str(laufordner / "native-screen.png")],
                               env=env, capture_output=True, timeout=10)
        except (OSError, ValueError, subprocess.TimeoutExpired):
            pass


def lauf(modell: Path, experiment: str, label: str, basis: Path, sekunden: float = 90.0,
         nachlauf: float = 3.0) -> dict[str, object]:
    runner: ModuleType = lade_runner()
    laufordner: Path = basis / f"run-{label}-{uuid.uuid4().hex[:8]}"
    laufordner.mkdir(parents=True, exist_ok=False)
    # Begleitdateien des Modells (3D-Objekte, Bilder) neben die Laufkopie legen
    for eintrag in modell.parent.iterdir():
        if eintrag == modell:
            continue
        if eintrag.is_dir():
            shutil.copytree(eintrag, laufordner / eintrag.name)
        else:
            shutil.copy2(eintrag, laufordner / eintrag.name)
    # Das 3D-Fenster lässt JOGL unter Xvfb abstürzen: Laufkopie ohne 3D-Fenster, Logik unverändert
    baum = E.parse(str(modell), E.XMLParser(strip_cdata=False, huge_tree=True))
    entfernt: int = 0
    for fenster in baum.xpath('//Control[@Type="Window3D"]'):
        fenster.getparent().remove(fenster)
        entfernt += 1
    kopie: Path = laufordner / modell.name
    with kopie.open("xb") as f:
        f.write(E.tostring(baum, xml_declaration=True, encoding="UTF-8"))
    (laufordner / "home/workspace").mkdir(parents=True)
    (laufordner / "tmp").mkdir()
    lauf_id: str = f"{label}-{uuid.uuid4().hex}"
    unit: str = "anylogic-probe-" + uuid.uuid4().hex
    argv: list[str] = list(runner.build_native_argv(binary=runner.DEFAULT_BINARY, run_dir=laufordner, model_path=kopie,
                                                   run_id=lauf_id, unit_name=unit, timeout_seconds=sekunden))
    i_exp: int = argv.index(str(kopie)) + 1
    assert argv[i_exp] == "Simulation", argv[i_exp]
    argv[i_exp] = experiment
    i_xvfb: int = argv.index("/usr/bin/xvfb-run")
    argv[i_xvfb:i_xvfb] = ["LIBGL_ALWAYS_SOFTWARE=1", "GALLIUM_DRIVER=llvmpipe"]
    i_env: int = argv.index("/usr/bin/env")
    argv[i_env:i_env] = ["-p", "WorkingDirectory=" + str(laufordner)]
    ergebnis: Path = laufordner / "results.csv"
    marker: Path = laufordner / "results.csv.done"
    fehler: Path = laufordner / "results.csv.error"
    start: float = time.monotonic()
    erfolg: bool = False
    ende_grund: str = "zeitlimit"
    with (laufordner / "native.log").open("xb") as log:
        prozess = subprocess.Popen(argv, cwd=laufordner, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        try:
            while time.monotonic() - start < sekunden - 8:
                if marker.is_file() and marker.read_text() == lauf_id:
                    erfolg = True
                    ende_grund = "marker"
                    time.sleep(nachlauf)
                    break
                if fehler.is_file():
                    ende_grund = "modellfehler"
                    time.sleep(1.0)
                    break
                if prozess.poll() is not None:
                    ende_grund = f"prozessende-{prozess.returncode}"
                    break
                time.sleep(0.3)
        finally:
            bildschirmfoto(laufordner)
            stopp = subprocess.run(["systemctl", "--user", "stop", unit], capture_output=True, text=True)
            try:
                prozess.wait(timeout=10)
            except subprocess.TimeoutExpired:
                prozess.terminate()
                prozess.wait(timeout=5)
    zustand = subprocess.run(["systemctl", "--user", "show", unit, "--property=ActiveState,SubState,MainPID"],
                             capture_output=True, text=True)
    meta: dict[str, object] = {
        "erfolg": erfolg, "ende_grund": ende_grund, "label": label, "lauf_id": lauf_id, "experiment": experiment,
        "unit": unit, "laufordner": str(laufordner), "dauer_sekunden": round(time.monotonic() - start, 1),
        "modell": str(modell), "modell_sha256": hashlib.sha256(modell.read_bytes()).hexdigest(),
        "laufkopie_sha256": hashlib.sha256(kopie.read_bytes()).hexdigest(), "window3d_entfernt": entfernt,
        "unit_zustand": zustand.stdout.strip().splitlines(), "stopp_returncode": stopp.returncode,
        "ergebnis_vorhanden": ergebnis.is_file(), "fehlerdatei": fehler.read_text(errors="replace")[:4000] if fehler.is_file() else None,
    }
    if ergebnis.is_file():
        try:
            meta["zeilen"] = lies_csv(ergebnis)
        except (OSError, csv.Error, UnicodeDecodeError) as exc:
            meta["zeilen_fehler"] = repr(exc)
    herz: Path = laufordner / "results.csv.herzschlag"
    if herz.is_file():
        meta["herzschlag"] = herz.read_text(errors="replace").strip().splitlines()
    with (laufordner / "metadata.json").open("x", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    return meta


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("modell", type=Path)
    p.add_argument("experiment")
    p.add_argument("label")
    p.add_argument("basis", type=Path)
    p.add_argument("--timeout", type=float, default=90.0)
    a = p.parse_args()
    meta = lauf(a.modell.resolve(), a.experiment, a.label, a.basis.resolve(), a.timeout)
    print(json.dumps(meta, indent=2, ensure_ascii=False))
    return 0 if meta["erfolg"] else 2


if __name__ == "__main__":
    sys.exit(main())
