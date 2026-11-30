"""Prüfung der Maßnahmen und Regeln im AnyLogic-Modell (Paket 4).

1. Szenarioläufe mit Ereignisprotokoll: Regelprüfung je Ereignis, Zwillingslauf gegen die Python-Referenz
   mit denselben Bearbeitungszeiten, gerechnetes Szenario und Maßnahmenkosten aus der Ergebniszeile.
2. Experiment Massnahmenvergleich: Vollständigkeit (Voreinstellung × Startwert), Szenariospalten,
   innere Konsistenz und je Voreinstellung der Mittelwertvergleich mit der Python-Referenz (Welch-t).

Aufruf vom Projektverzeichnis:
    python3 -m gruppenprojekt.modell.verify_massnahmen <bericht.json> --szenarien <ordner@szenario> …
        [--einzel <ordner@szenario@startwert> …] [--vergleich <ordner>] [--personal <ordner>] [--referenz-laeufe 100]
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from statistics import mean, stdev
from typing import Any

from gruppenprojekt.modell import verify as vf
from gruppenprojekt.modell.szenarien import NAMEN, pruefszenarien, voreinstellungen
from gruppenprojekt.referenz.des import Parameter, Simulation

T_975_29: float = 2.045229642132703
GROESSEN: tuple[str, ...] = ("kosten_schicht_db", "produziert_city", "produziert_mtb", "produziert_ebike", "auslastung_S11")


def pruefe_szenariolauf(ordner: Path, p: Parameter) -> dict[str, Any]:
    meta = json.loads((ordner / "metadata.json").read_text(encoding="utf-8"))
    zeilen = vf.lies_csv(ordner / "results.csv")
    fehler: list[str] = [] if meta.get("erfolg") else [f"Lauf ohne Erfolg ({meta.get('ende_grund')})"]
    protokolle: dict[str, dict[str, list[str]]] = {}
    for r in zeilen:
        sw = int(r["startwert"])
        fehler += [f"Startwert {sw}: {x}" for x in vf.pruefe_szenario(r, p) + vf.innere_konsistenz(r, p)]
        pfad = ordner / f"results.csv.protokoll-{sw}.csv"
        if not pfad.exists():
            fehler.append(f"Protokoll {sw} fehlt")
            continue
        pz = vf.lies_csv(pfad)
        protokolle[str(sw)] = {"regeln": vf.pruefe_protokoll(pz, p), "zwilling": vf.zwilling(pz, r, sw, p)}
    ok = bool(zeilen) and not fehler and all(not x["regeln"] and not x["zwilling"] for x in protokolle.values())
    return {"ordner": str(ordner), "modell_sha256": meta.get("modell_sha256"), "zeilen": len(zeilen), "bestanden": ok,
            "fehler": fehler, "protokolle": protokolle}


def welch(a: list[float], b: list[float]) -> float:
    va, vb = (stdev(a) ** 2 if len(a) > 1 else 0.0), (stdev(b) ** 2 if len(b) > 1 else 0.0)
    se = math.sqrt(va / len(a) + vb / len(b))
    return 0.0 if se == 0 else (mean(a) - mean(b)) / se


def ki(x: list[float]) -> tuple[float, float]:
    assert len(x) == 30, "t-Quantil gilt für 30 Replikationen"
    return mean(x), T_975_29 * stdev(x) / math.sqrt(len(x))


def personalzeilen() -> dict[str, Parameter]:
    from gruppenprojekt.modell.build_modell import PERSONAL_POOLS
    return {f"pool{k}": Parameter(pool=k) for k in PERSONAL_POOLS}


def pruefe_vergleich(ordner: Path, n_ref: int, n_rep: int = 30, personal: bool = False) -> dict[str, Any]:
    vs = personalzeilen() if personal else voreinstellungen()
    bezug = f"pool{Parameter().pool}" if personal else "ist"
    anzeige = {k: f"{p.pool} Personen" if personal else NAMEN[k] for k, p in vs.items()}
    return pruefe_tabelle(ordner, n_ref, [(k, anzeige[k], p, bezug) for k, p in vs.items()], n_rep)


def pruefe_tabelle(ordner: Path, n_ref: int, spez: list[tuple[str, str, Parameter, str]], n_rep: int = 30) -> dict[str, Any]:
    """Tabellenexperiment: Vollständigkeit, Szenariospalten, Konsistenz, Konfidenzintervall, gepaarte Δ zur Bezugszeile, Referenzvergleich."""
    meta = json.loads((ordner / "metadata.json").read_text(encoding="utf-8"))
    zeilen = vf.lies_csv(ordner / "results.csv")
    vs = {k: p for k, _, p, _ in spez}
    namen = list(vs)
    bezug_von = {k: b for k, _, _, b in spez}
    anzeige = {k: a for k, a, _, _ in spez}
    fehler: list[str] = [] if meta.get("erfolg") else [f"Lauf ohne Erfolg ({meta.get('ende_grund')})"]
    erwartet = {(i // n_rep, 1 + i % n_rep) for i in range(len(vs) * n_rep)}
    gefunden = {(int(r["lauf_index"]) // n_rep, int(r["startwert"])) for r in zeilen}
    if gefunden != erwartet or len(zeilen) != len(erwartet):
        fehler.append(f"{len(zeilen)} Zeilen, erwartet {len(erwartet)} (Voreinstellung × Startwert)")
    je: dict[str, list[dict[str, str]]] = {k: [] for k in namen}
    for r in zeilen:
        k = namen[int(r["lauf_index"]) // n_rep]
        je[k].append(r)
        fehler += [f"{k} Startwert {r['startwert']}: {x}" for x in vf.pruefe_szenario(r, vs[k]) + vf.innere_konsistenz(r, vs[k])]
    tabelle: dict[str, Any] = {}
    for k in namen:
        ist = {int(r["startwert"]): float(r["kosten_schicht_db"]) for r in je[bezug_von[k]]}
        ref = [vf.referenz_flach(Simulation(s, vs[k]).run()) for s in range(1, n_ref + 1)]
        al = sorted(je[k], key=lambda r: int(r["startwert"]))
        db = [float(r["kosten_schicht_db"]) for r in al]
        diff = [float(r["kosten_schicht_db"]) - ist[int(r["startwert"])] for r in al]
        vgl = {g: {"anylogic": mean(float(r[g]) for r in al), "referenz": mean(x[g] for x in ref),
                   "welch_t": welch([float(r[g]) for r in al], [x[g] for x in ref])} for g in GROESSEN}
        tabelle[k] = {"name": anzeige[k], "bezug": bezug_von[k], "n": len(al), "db_mittel_ki": ki(db),
                      "diff_ist_mittel_ki": ki(diff) if k != bezug_von[k] else (0.0, 0.0),
                      "lauf_index": [int(r["lauf_index"]) for r in al],
                      "kosten_massnahmen": float(al[0]["kosten_zusatz"]), "vergleich_referenz": vgl}
    # Bei 11 × 5 Größen sind einzelne |t| > 2 Zufall. Grenze 3,5 entspricht einer Bonferroni-Korrektur auf 5 %.
    auffaellig = {f"{k}/{g}": round(x["welch_t"], 2) for k, t in tabelle.items() for g, x in t["vergleich_referenz"].items()
                  if abs(x["welch_t"]) > 3.5}
    return {"ordner": str(ordner), "modell_sha256": meta.get("modell_sha256"), "zeilen": len(zeilen), "fehler": fehler,
            "auffaellig": auffaellig, "bestanden": not fehler and not auffaellig, "tabelle": tabelle}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("bericht", type=Path)
    ap.add_argument("--szenarien", nargs="*", default=[], help="ordner@szenario")
    ap.add_argument("--einzel", nargs="*", default=[], help="ordner@szenario@startwert (Startbildschirmweg)")
    ap.add_argument("--vergleich", type=Path)
    ap.add_argument("--personal", type=Path, help="Laufordner des Experiments Personalvergleich")
    ap.add_argument("--referenz-laeufe", type=int, default=100)
    a = ap.parse_args()
    sz = pruefszenarien()
    bericht: dict[str, Any] = {"szenarien": {}, "einzel": {}, "verify_sha256": vf.sha(Path(__file__))}
    for spec in a.szenarien:
        ordner, name = spec.rsplit("@", 1)
        bericht["szenarien"][name] = pruefe_szenariolauf(Path(ordner), sz[name])
    for spec in a.einzel:
        ordner, name, sw = spec.rsplit("@", 2)
        bericht["einzel"][f"{name}@{sw}"] = e = pruefe_szenariolauf(Path(ordner), sz[name])
        # Gleicher Startwert über Startbildschirm und über Experiment muss dieselbe Schicht ergeben
        quelle = bericht["szenarien"].get(name)
        if quelle:
            a_z = vf.lies_csv(Path(ordner) / "results.csv")[0]
            b_z = [r for r in vf.lies_csv(Path(quelle["ordner"]) / "results.csv") if r["startwert"] == sw]
            gleich = len(b_z) == 1 and all(a_z[k] == b_z[0][k] for k in a_z if k != "lauf_index")
            e["gleich_wie_experiment"] = gleich
            e["bestanden"] = e["bestanden"] and gleich
    if a.vergleich:
        bericht["vergleich"] = pruefe_vergleich(a.vergleich, a.referenz_laeufe)
    if a.personal:
        bericht["personal"] = pruefe_vergleich(a.personal, a.referenz_laeufe, personal=True)
    teile = [*bericht["szenarien"].values(), *bericht["einzel"].values()]
    teile += [bericht[k] for k in ("vergleich", "personal") if k in bericht]
    bericht["bestanden"] = bool(teile) and all(x["bestanden"] for x in teile)
    a.bericht.parent.mkdir(parents=True, exist_ok=True)
    with a.bericht.open("x", encoding="utf-8") as fh:
        json.dump(bericht, fh, ensure_ascii=False, indent=2)
    kurz = {"bestanden": bericht["bestanden"],
            "szenarien": {k: (x["bestanden"], x["zeilen"], x["fehler"][:3],
                              sum(len(p["regeln"]) + len(p["zwilling"]) for p in x["protokolle"].values()))
                          for k, x in bericht["szenarien"].items()},
            "einzel": {k: (x["bestanden"], x.get("gleich_wie_experiment")) for k, x in bericht["einzel"].items()}}
    for k in ("vergleich", "personal"):
        if k in bericht:
            v = bericht[k]
            kurz[k] = {"bestanden": v["bestanden"], "zeilen": v["zeilen"], "fehler": v["fehler"][:5], "auffaellig": v["auffaellig"]}
    print(json.dumps(kurz, ensure_ascii=False, indent=1))
    return 0 if bericht["bestanden"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
