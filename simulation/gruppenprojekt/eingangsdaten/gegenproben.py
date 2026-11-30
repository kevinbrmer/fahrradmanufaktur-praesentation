"""Gegenproben Paket 1: Jede Mutation muss mindestens einen Test rot machen.

Kopiert den Ordner in ein Arbeitsverzeichnis, verändert genau eine Stelle, lässt pytest laufen.
Aufruf: python3 gegenproben.py
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HIER = Path(__file__).resolve().parent

MUTATIONEN: list[tuple[str, str, str, str]] = [
    ("AnyLogic-Dreieck mit vertauschtem Modus und Maximum", "daten.py",
     'return f"triangular({self.minimum}, {self.maximum}, {self.modus})"',
     'return f"triangular({self.minimum}, {self.modus}, {self.maximum})"'),
    ("S8 Maximum falsch abgeschrieben (16,8 → 18,6)", "daten.py",
     'Dreieck(8.4, 10.8, 16.8)', 'Dreieck(8.4, 10.8, 18.6)'),
    ("Gemeinkostenfaktor fehlt", "daten.py",
     ") * GEMEINKOSTENFAKTOR\n", ")\n"),
    ("Maschinensatz je Stunde statt je Minute", "daten.py",
     "bearbeitungszeit_min * MASCHINE_EUR_H / 60", "bearbeitungszeit_min * MASCHINE_EUR_H"),
    ("S10 braucht 1 statt 15 Kabel", "daten.py",
     '"M10", 15, 2)', '"M10", 1, 2)'),
    ("S3 Modus ohne Mittelwertkorrektur (Mittel ≠ 6,0)", "verteilungen.py",
     "c = round(3 * mittel - a - b, 1)", "c = round(MUSTER[1] * mittel + 0.2, 1)"),
    ("S10 Gamma mit Rate statt Skala", "verteilungen.py",
     "beta=1.5019,", "beta=1 / 1.5019,"),
    ("Erlang mit Rate statt Skala", "verteilungen.py",
     'f"erlang({m / 2}, 2)"', 'f"erlang({2 / m}, 2)"'),
    ("Prüfhilfe: lognormal-mu als Mittelwert statt Log-Skala", "verteilungen.py",
     "return lo + np.exp(rng.normal(mu, sigma, n))", "return lo + mu + sigma * rng.normal(0, 1, n)"),
    ("Messreihe: ein Wert falsch (28,2 → 22,8)", "daten.py",
     "19.4, 28.2, 18.0", "19.4, 22.8, 18.0"),
]


def main() -> int:
    fehler = 0
    for titel, datei, alt, neu in MUTATIONEN:
        with tempfile.TemporaryDirectory(dir=Path.home() / ".hermes/cache/scratch") as tmp:
            ziel = Path(tmp) / "eingangsdaten"
            shutil.copytree(HIER, ziel, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
            pfad = ziel / datei
            text = pfad.read_text(encoding="utf-8")
            if text.count(alt) != 1:
                print(f"FEHLER  {titel}: Fundstelle {text.count(alt)}× statt 1×")
                fehler += 1
                continue
            pfad.write_text(text.replace(alt, neu), encoding="utf-8")
            r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
                               cwd=ziel, capture_output=True, text=True)
            rot = r.returncode != 0
            letzte = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-200:]
            print(f"{'rot  ' if rot else 'GRÜN '} {titel}: {letzte}")
            fehler += not rot
    print(f"\n{len(MUTATIONEN) - fehler} von {len(MUTATIONEN)} Mutationen erkannt")
    return 1 if fehler else 0


if __name__ == "__main__":
    raise SystemExit(main())
