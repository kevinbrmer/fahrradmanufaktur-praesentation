"""Ergebnisse von Paket 5 aus nativen AnyLogic-Läufen. KI-gestützt erzeugt (Hermes, Claude).

`ergebnisse.json` ist die einzige Zahlenquelle für Modell-Doku und Folien. Jede Kennzahl trägt die
Lauf-IDs der AnyLogic-Läufe (`<lauf_id>#<lauf_index>`), aus denen sie berechnet ist. Referenzzahlen
(Vorauswahl, Kippscan) stehen getrennt unter `referenz` und sind als solche gekennzeichnet.

Vom Projektverzeichnis:
    python3 -m gruppenprojekt.modell.ergebnisse_paket5 <ergebnisse.json> --massnahmen <ordner> --personal <ordner>
        --sollkonzept <ordner> --sensitivitaet <ordner> --vorauswahl <json> --kippscan <json> [--referenz-laeufe 100]
"""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from gruppenprojekt.modell import verify as vf
from gruppenprojekt.modell import verify_massnahmen as vm
from gruppenprojekt.modell.szenarien import (EMPFEHLUNG, NAMEN, SENSITIVITAET, sensitivitaet_zeilen, sollkonzept_zeilen,
                                             voreinstellungen)
from gruppenprojekt.referenz.auswertung import intervall
from gruppenprojekt.referenz.des import Parameter, d

KENNZAHLEN: tuple[str, ...] = (
    "kosten_schicht_db", "kosten_erloes", "kosten_herstellkosten", "kosten_personal", "kosten_logistik", "kosten_zusatz",
    "produziert_city", "produziert_mtb", "produziert_ebike", "durchlaufzeit_city", "durchlaufzeit_mtb", "durchlaufzeit_ebike",
    "auslastung_S11", "auslastung_personal", "auslastung_stapler", "auftraege_abgeschlossen")

Spez = list[tuple[str, str, Parameter, str]]


def param_json(p: Parameter) -> dict[str, Any]:
    return {**asdict(p), "zusatzpersonen": sorted(p.zusatzpersonen), "wip": list(p.wip)}


def auswerten(ordner: Path, spez: Spez, n_ref: int, n_rep: int = 30) -> dict[str, Any]:
    """Prüfung (wie Paket 4) plus Kennzahlen mit KI und Lauf-IDs je Zeile."""
    pruef = vm.pruefe_tabelle(ordner, n_ref, spez, n_rep)
    meta = json.loads((ordner / "metadata.json").read_text(encoding="utf-8"))
    rohe = vf.lies_csv(ordner / "results.csv")
    keys = [k for k, _, _, _ in spez]
    je: dict[str, list[dict[str, str]]] = {k: [] for k in keys}
    for r in rohe:
        je[keys[int(r["lauf_index"]) // n_rep]].append(r)
    zeilen: dict[str, Any] = {}
    for k, name, p, bezug in spez:
        al = sorted(je[k], key=lambda r: int(r["startwert"]))
        bz = {int(r["startwert"]): float(r["kosten_schicht_db"]) for r in je[bezug]}
        kz: dict[str, Any] = {}
        for g in KENNZAHLEN:
            werte = [float(r[g]) for r in al if r[g] not in ("", "NaN")]
            kz[g] = intervall(werte) if len(werte) == len(al) else {"n": len(werte), "hinweis": "nicht in jedem Lauf definiert"}
        zeilen[k] = {"name": name, "parameter": param_json(p), "bezug": bezug,
                     "lauf_ids": [f"{meta['lauf_id']}#{r['lauf_index']}" for r in al],
                     "startwerte": [int(r["startwert"]) for r in al], "kennzahlen": kz,
                     "diff_db_zum_bezug": None if bezug == k else
                     intervall([float(r["kosten_schicht_db"]) - bz[int(r["startwert"])] for r in al])}
    t_max = max(abs(x["welch_t"]) for z in pruef["tabelle"].values() for x in z["vergleich_referenz"].values())
    return {"lauf_id": meta["lauf_id"], "experiment": meta["experiment"], "modell_sha256": meta["modell_sha256"],
            "laufordner": str(ordner), "pruefung": {"bestanden": pruef["bestanden"], "fehler": pruef["fehler"],
                                                    "auffaellig": pruef["auffaellig"], "max_welch_t_gegen_referenz": t_max},
            "zeilen": zeilen}


def kippbedingungen(soll: dict[str, Any], sens: dict[str, Any]) -> dict[str, Any]:
    """Schwellenwerte aus AnyLogic: bis zu welchen Kosten lohnt jede Komponente, gilt die Empfehlung unter jeder Bedingung?"""
    z = soll["zeilen"]

    def nutzen(ohne: str) -> dict[str, float | int]:
        # Δ Ohne − Empfehlung ist negativ, wenn die Komponente nützt. Nutzen = −Δ (KI gespiegelt)
        x = z[ohne]["diff_db_zum_bezug"]
        return {"n": x["n"], "mittel": -x["mittel"], "halbbreite": x["halbbreite"], "unten": -x["oben"], "oben": -x["unten"]}

    kosten = {"ohne_s11": d.MASSNAHMEN_EUR["zusatzperson"], "ohne_puffer": d.MASSNAHMEN_EUR["puffer_10"],
              "pool6": d.personalkosten(1)}
    schwellen = {}
    for ohne, eur in kosten.items():
        n = nutzen(ohne)
        schwellen[ohne] = {"kosten_heute": eur, "nutzen_netto": n,
                           "kostenschwelle": {"mittel": eur + n["mittel"], "unten": eur + n["unten"], "oben": eur + n["oben"]},
                           "lauf_ids": z[ohne]["lauf_ids"] + z["empfehlung"]["lauf_ids"]}
    bedingungen = {}
    for k in SENSITIVITAET:
        e = sens["zeilen"][f"empfehlung@{k}"]
        bedingungen[k] = {"name": SENSITIVITAET[k][0], "diff_empfehlung_minus_ist": e["diff_db_zum_bezug"],
                          "empfehlung_bleibt_besser": e["diff_db_zum_bezug"]["unten"] > 0,
                          "lauf_ids": e["lauf_ids"] + sens["zeilen"][f"ist@{k}"]["lauf_ids"]}
    return {"komponenten": schwellen, "sensitivitaet": bedingungen,
            "empfehlung_robust": all(b["empfehlung_bleibt_besser"] for b in bedingungen.values())}


def k6_abdeckung(erg: dict[str, Any]) -> dict[str, list[str]]:
    """Welche Zeilen welche Pflichtposition K6 belegen (Prüfung auf Vollständigkeit)."""
    m, s = erg["experimente"]["Massnahmenvergleich"]["zeilen"], erg["experimente"]["Sollkonzept"]["zeilen"]
    abd = {"fifo_baseline": ["Massnahmenvergleich/ist"] if "ist" in m else [],
           "weitere_regeln": [f"Massnahmenvergleich/{k}" for k in ("kuerzeste", "db_lackminute", "absatz") if k in m],
           "personal_sweetspot_ist": [f"Personalvergleich/{k}" for k in erg["experimente"]["Personalvergleich"]["zeilen"]],
           "personal_sweetspot_soll": [f"Sollkonzept/{k}" for k in s if k.startswith("pool") or k == "empfehlung"],
           "investitionen": [f"Massnahmenvergleich/{k}" for k in ("zweite_kabine", "zweiter_stapler", "zweiter_platz_s8") if k in m],
           "sensitivitaet": [f"Sensitivitaet/{k}" for k in erg["experimente"]["Sensitivitaet"]["zeilen"]]}
    mindest = {"fifo_baseline": 1, "weitere_regeln": 2, "personal_sweetspot_ist": 3, "personal_sweetspot_soll": 3,
               "investitionen": 3, "sensitivitaet": 6}
    fehlt = [k for k, n in mindest.items() if len(abd[k]) < n]
    if fehlt:
        raise ValueError(f"K6 unvollständig: {fehlt}")
    return abd


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("ziel", type=Path)
    for k in ("massnahmen", "personal", "sollkonzept", "sensitivitaet", "vorauswahl", "kippscan"):
        ap.add_argument(f"--{k}", type=Path, required=True)
    ap.add_argument("--referenz-laeufe", type=int, default=100)
    a = ap.parse_args()
    vs = voreinstellungen()
    pers = vm.personalzeilen()
    spezen: dict[str, tuple[Path, Spez]] = {
        "Massnahmenvergleich": (a.massnahmen, [(k, NAMEN[k], p, "ist") for k, p in vs.items()]),
        "Personalvergleich": (a.personal, [(k, f"{p.pool} Personen", p, f"pool{d.POOL}") for k, p in pers.items()]),
        "Sollkonzept": (a.sollkonzept, sollkonzept_zeilen()),
        "Sensitivitaet": (a.sensitivitaet, sensitivitaet_zeilen()),
    }
    erg: dict[str, Any] = {"hinweis": "Einzige Zahlenquelle für Doku und Folien. AnyLogic-Zahlen unter experimente, "
                                      "Python-Referenz nur unter referenz.",
                           "empfehlung": param_json(EMPFEHLUNG), "experimente": {}}
    for name, (ordner, spez) in spezen.items():
        erg["experimente"][name] = auswerten(ordner, spez, a.referenz_laeufe)
    shas = {x["modell_sha256"] for x in erg["experimente"].values()}
    erg["modell_sha256"] = sorted(shas)
    erg["kippbedingungen"] = kippbedingungen(erg["experimente"]["Sollkonzept"], erg["experimente"]["Sensitivitaet"])
    erg["k6"] = k6_abdeckung(erg)
    vor = json.loads(a.vorauswahl.read_text(encoding="utf-8"))
    kipp = json.loads(a.kippscan.read_text(encoding="utf-8"))
    erg["referenz"] = {"quelle": "Python-Referenz, kein AnyLogic-Lauf",
                       "vorauswahl": {k: vor[k] for k in ("raster", "bewertung", "nachbarschaft", "empfehlung", "sieger_raster")},
                       "kippscan": kipp}
    erg["skripte_sha256"] = {n: vf.sha(Path(__file__).parent / n) for n in
                             ("ergebnisse_paket5.py", "verify_massnahmen.py", "verify.py", "szenarien.py", "build_modell.py")}
    erg["bestanden"] = len(shas) == 1 and all(x["pruefung"]["bestanden"] for x in erg["experimente"].values())
    a.ziel.parent.mkdir(parents=True, exist_ok=True)
    with a.ziel.open("x", encoding="utf-8") as f:
        json.dump(erg, f, ensure_ascii=False, indent=2, allow_nan=False)
    print(json.dumps({"bestanden": erg["bestanden"], "modell": erg["modell_sha256"],
                      "pruefung": {k: x["pruefung"] for k, x in erg["experimente"].items()},
                      "robust": erg["kippbedingungen"]["empfehlung_robust"]}, ensure_ascii=False, indent=1))
    return 0 if erg["bestanden"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
