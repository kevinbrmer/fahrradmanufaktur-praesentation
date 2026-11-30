"""Absichtliche Fehler in isolierten Kopien. Kein Löschen, kein Ändern des Originals.

Aufruf vom Projektverzeichnis:
python3 -m gruppenprojekt.referenz.gegenproben <neuer-ausgabeordner>
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
MUTATIONEN: tuple[tuple[str, str, str], ...] = (
    ("absatzgrenze", "min(len(zeiten[sku]), d.ABSATZGRENZE)", "len(zeiten[sku])"),
    ("gemeinkosten", "* d.GEMEINKOSTENFAKTOR", "* 1.0"),
    ("wip_limit", "limit = self.p.wip[d.SKUS.index(sku)]", "limit = 6"),
    ("materialentnahme", "st.bestand -= d.STATIONEN[st.name].menge", "st.bestand -= 0"),
    ("faktor_zusatzperson", "dauer *= d.ZUSATZPERSON_FAKTOR", "dauer *= 0.5"),
    ("logistik_unabgeschlossen", '"kosten": bewerten(self.fertig_zeiten, self.p, self.abgeschlossen)',
     '"kosten": bewerten(self.fertig_zeiten, self.p, self.abgeschlossen + int(self.stapler_frei < self.staplerzahl))'),
)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("ziel", type=Path)
    a = ap.parse_args()
    a.ziel.mkdir(parents=True, exist_ok=False)
    quelle = (HIER / "des.py").read_text(encoding="utf-8")
    ergebnisse: list[dict[str, object]] = []
    for name, alt, neu in MUTATIONEN:
        assert quelle.count(alt) == 1, (name, quelle.count(alt))
        root = a.ziel / name
        (root / "gruppenprojekt/referenz/tests").mkdir(parents=True)
        (root / "gruppenprojekt/eingangsdaten").mkdir()
        for p in HIER.glob("*.py"):
            shutil.copy2(p, root / "gruppenprojekt/referenz" / p.name)
        for p in (HIER / "tests").glob("*.py"):
            shutil.copy2(p, root / "gruppenprojekt/referenz/tests" / p.name)
        for p in (HIER.parent / "eingangsdaten").glob("*.py"):
            shutil.copy2(p, root / "gruppenprojekt/eingangsdaten" / p.name)
        (root / "gruppenprojekt/referenz/des.py").write_text(quelle.replace(alt, neu), encoding="utf-8")
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "--tb=line", "-p", "no:cacheprovider",
                            "gruppenprojekt/referenz/tests"], cwd=root, capture_output=True, text=True, timeout=60)
        (root / "pytest.txt").write_text(r.stdout + r.stderr, encoding="utf-8")
        erkannt = r.returncode == 1 and " failed" in r.stdout  # Importfehler zählen nicht als entdeckter Fachfehler.
        ergebnisse.append({"name": name, "erkannt": erkannt, "returncode": r.returncode})
        print(name, "ROT erkannt" if erkannt else "NICHT erkannt", flush=True)
    with (a.ziel / "ergebnis.json").open("x", encoding="utf-8") as f:
        json.dump(ergebnisse, f, indent=2, ensure_ascii=False)
    return 0 if all(e["erkannt"] for e in ergebnisse) else 1


if __name__ == "__main__":
    raise SystemExit(main())
