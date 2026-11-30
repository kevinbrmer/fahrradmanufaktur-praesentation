"""Fachliche Prüfung nativer AnyLogic-Läufe der Fahrradmanufaktur (Paket 3).

Zwei voneinander unabhängige Wege:

1. Ereignisprotokoll: Bestände, Belegungen, WIP, Routen, Wege- und Staplerzeiten, FIFO und
   „keine Untätigkeit“ werden aus den protokollierten Einzelereignissen nachgerechnet.
   Die Prüfung ist an der Python-Referenz geeicht (Tests) und muss Manipulationen finden.
2. Replikationen: Ausbringung gegen die Kontrollzahlen (K1) und alle Kennzahlen gegen die
   Python-Referenz mit vorab festgelegten Schwellen (siehe `KRITERIEN`).

Aufruf vom Projektverzeichnis:
python3 -m gruppenprojekt.modell.verify <bericht.json> --laeufe <laufordner@startwert@anzahl> ...
    [--referenz <einzellaeufe.json>] [--protokolle <laufordner> ...]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

from scipy.stats import t as student_t

from gruppenprojekt.referenz.des import Parameter, Simulation, d, v

PROTOKOLL_SPALTEN: list[str] = ["zeit", "art", "rad", "sku", "station", "dauer", "personen", "bestand", "wip"]
EPS: float = 1e-6

# Vorab festgelegt (vor dem ersten nativen Vergleich, 17.11.2026):
KRITERIEN: dict[str, Any] = {
    "k1_intern_relativ": 0.02,        # Ziel laut Plan
    "k1_offiziell_relativ": 0.10,     # Aufgabe 5
    "vergleich_t_grenze": 3.29,       # zweiseitig 99,9 %, Welch
    "vergleich_relativ_toleranz": 0.005,
    "mindestlaeufe": 30,
}

SKUS: tuple[str, ...] = d.SKUS
STATIONEN: tuple[str, ...] = tuple(d.STATIONEN)


# ------------------------------------------------------------------ Ereignisprotokoll
def grenzen(station: str, sku: str, p: Parameter | None = None) -> tuple[float, float]:
    """Wertebereich der Bearbeitungszeit (Verteilung je Szenario, mit Zusatzperson × 0,7, Lackfaktor)."""
    p = p or Parameter()
    f = d.ZUSATZPERSON_FAKTOR if station in p.zusatzpersonen else 1.0
    if station == "S11":
        z = d.LACKZEIT[sku]  # type: ignore[index]
        f *= p.lackfaktor
    elif station in v.FESTLEGUNG and p.s3_s6 != "dreieck":
        m = float(d.STATIONEN[station].mittel_vorgabe)  # type: ignore[arg-type]
        return {"konstant": (m * f, m * f), "gleichverteilt": (0.8 * m * f, 1.2 * m * f)}.get(p.s3_s6, (0.0, math.inf))
    elif station in v.FESTLEGUNG:
        z = v.FESTLEGUNG[station]
    elif station == "S10":
        if p.s10 == "konstant":
            m = statistics.fmean(d.S10_MESSREIHE)
            return (m * f, m * f)
        if p.s10 == "empirisch":
            return (min(d.S10_MESSREIHE) * f, max(d.S10_MESSREIHE) * f)
        return (v.S10.minimum * f, math.inf)
    else:
        z = d.STATIONEN[station].zeit
    assert z is not None
    return (z.minimum * f, z.maximum * f)


def kapazitaet_von(p: Parameter, station: str) -> int:
    return 2 if station == p.zweiter_arbeitsplatz or (station == "S11" and p.zweite_kabine) else 1


def bedarf_von(p: Parameter, station: str) -> int:
    return 2 if station in p.zusatzpersonen else 1


def pruefe_protokoll(zeilen: list[dict[str, str]], p: Parameter | None = None) -> list[str]:
    """Rekonstruiert den Ablauf aus dem Protokoll und liefert alle Regelverstöße (leer = in Ordnung)."""
    p = p or Parameter()
    pool = p.pool
    puffer = 10 if p.puffer_10 else d.PUFFER_ZYKLEN
    stapler = 2 if p.zweiter_stapler else 1
    kap = {s: kapazitaet_von(p, s) for s in STATIONEN}
    bedarf = {s: bedarf_von(p, s) for s in STATIONEN}
    wip_limit = dict(zip(SKUS, p.wip))
    fehler: list[str] = []

    def f(text: str) -> None:
        if len(fehler) < 50:
            fehler.append(text)

    aktiv: dict[str, set[str]] = defaultdict(set)
    warte: dict[str, list[str]] = defaultdict(list)
    bestand = {s: x.menge * puffer for s, x in d.STATIONEN.items()}
    offen: set[str] = set()
    fahrten: dict[str, float] = {}
    bestellungen: list[str] = []
    wip = dict.fromkeys(SKUS, 0)
    route: dict[str, list[str]] = defaultdict(list)
    sku_von: dict[str, str] = {}
    enden: dict[str, tuple[float, str]] = {}
    starts: dict[str, tuple[float, float]] = {}
    personal = 0
    letzte_zeit = -math.inf

    def untaetig(zeit: float) -> None:
        """Am Ende eines Zeitpunkts: Wartet ein Fahrrad, obwohl alles für den Start bereitsteht?"""
        # Anfragen werden ohne Überholen bedient: Untätigkeit ist erst ein Fehler, wenn die freien
        # Personen für jede startbereite Station reichen würden.
        bereit = [s for s, q in warte.items() if q and len(aktiv[s]) < kap[s] and bestand[s] >= d.STATIONEN[s].menge]
        if bereit and pool - personal >= max(bedarf[s] for s in bereit):
            f(f"t={zeit}: {bereit} untätig trotz Platz, Material und freier Person")
        if bestellungen and len(fahrten) < stapler:
            f(f"t={zeit}: Auftrag wartet trotz freiem Stapler")

    for nr, x in enumerate(zeilen):
        zeit = float(x["zeit"])
        if zeit < letzte_zeit - EPS:
            f(f"Zeile {nr}: Zeit läuft rückwärts")
        if zeit > letzte_zeit + EPS and nr > 0:
            untaetig(letzte_zeit)
        letzte_zeit = max(letzte_zeit, zeit)
        art, s, rad = x["art"], x.get("station", ""), x.get("rad", "")
        if art == "einsteuerung":
            sku_von[rad] = x["sku"]
            wip[x["sku"]] += 1
            if wip[x["sku"]] > wip_limit[x["sku"]]:
                f(f"Zeile {nr}: WIP {x['sku']} = {wip[x['sku']]}")
        elif art == "ankunft":
            warte[s].append(rad)
            if rad in enden:
                t0, vorher = enden.pop(rad)
                if abs(zeit - t0 - d.STATIONEN[vorher].wegezeit) > EPS:
                    f(f"Zeile {nr}: Wegezeit nach {vorher} = {zeit - t0}")
            elif route[rad]:
                f(f"Zeile {nr}: Ankunft ohne vorheriges Bearbeitungsende")
        elif art == "start":
            if rad not in warte[s]:
                f(f"Zeile {nr}: Start an {s} ohne Ankunft")
            elif (s != "S11" or p.prioritaet == "fifo") and warte[s][0] != rad:
                f(f"Zeile {nr}: {s} nicht FIFO")
            if rad in warte[s]:
                warte[s].remove(rad)
            aktiv[s].add(rad)
            personal += int(x["personen"])
            if int(x["personen"]) != bedarf[s]:
                f(f"Zeile {nr}: {s} mit {x['personen']} statt {bedarf[s]} Personen")
            if len(aktiv[s]) > kap[s]:
                f(f"Zeile {nr}: {s} mit {len(aktiv[s])} Fahrrädern")
            if personal > pool:
                f(f"Zeile {nr}: {personal} Personen gebunden")
            bestand[s] -= d.STATIONEN[s].menge
            if bestand[s] < 0:
                f(f"Zeile {nr}: Bestand {s} negativ")
            if int(x["bestand"]) != bestand[s]:
                f(f"Zeile {nr}: Bestand {s} gemeldet {x['bestand']}, nachgerechnet {bestand[s]}")
            dauer = float(x["dauer"])
            lo, hi = grenzen(s, sku_von.get(rad, x["sku"]), p)
            if not lo - EPS <= dauer <= hi + EPS:
                f(f"Zeile {nr}: Dauer {s} = {dauer} außerhalb [{lo}, {hi}]")
            starts[rad] = (zeit, dauer)
            route[rad].append(s)
        elif art == "ende":
            if rad not in aktiv[s]:
                f(f"Zeile {nr}: Ende an {s} ohne Start")
            aktiv[s].discard(rad)
            personal -= int(x["personen"]) if x.get("personen") else bedarf.get(s, 1)
            t0, dauer = starts.pop(rad, (math.nan, math.nan))
            if not abs(zeit - t0 - dauer) <= EPS:
                f(f"Zeile {nr}: Bearbeitung {s} dauerte {zeit - t0} statt {dauer}")
            enden[rad] = (zeit, s)
        elif art == "bestellung":
            if s in offen:
                f(f"Zeile {nr}: zweite offene Bestellung {s}")
            if bestand[s] > d.BESTELLPUNKT_ZYKLEN * d.STATIONEN[s].menge:
                f(f"Zeile {nr}: Bestellung {s} bei Bestand {bestand[s]}")
            offen.add(s)
            bestellungen.append(s)
        elif art == "stapler_start":
            if not bestellungen or s != bestellungen[0]:
                f(f"Zeile {nr}: Stapler bedient {s} nicht in Eingangsreihenfolge")
            if s in bestellungen:
                bestellungen.remove(s)
            fahrten[s] = zeit
            if len(fahrten) > stapler:
                f(f"Zeile {nr}: {len(fahrten)} Stapler unterwegs")
        elif art == "fuellung":
            if s not in fahrten or s not in offen:
                f(f"Zeile {nr}: Füllung {s} ohne Fahrt")
            elif abs(zeit - fahrten[s] - 12.0) > EPS:
                f(f"Zeile {nr}: Füllung {s} nach {zeit - fahrten[s]} min")
            bestand[s] = puffer * d.STATIONEN[s].menge
            if int(x["bestand"]) != bestand[s]:
                f(f"Zeile {nr}: Füllstand {s} gemeldet {x['bestand']}")
        elif art == "stapler_ende":
            t0 = fahrten.pop(s, math.nan)
            if not abs(zeit - t0 - d.STAPLER_AUFTRAG_MIN) <= EPS:
                f(f"Zeile {nr}: Staplerauftrag {s} dauerte {zeit - t0}")
            offen.discard(s)
        elif art == "fertig":
            sku = x["sku"]
            wip[sku] -= 1
            if tuple(route[rad]) != d.ROUTEN[sku]:  # type: ignore[index]
                f(f"Zeile {nr}: Route {route[rad]} für {sku}")
            t0, vorher = enden.pop(rad, (math.nan, ""))
            if not vorher or abs(zeit - t0 - d.STATIONEN[vorher].wegezeit) > EPS:
                f(f"Zeile {nr}: letzte Wegezeit falsch")
        else:
            f(f"Zeile {nr}: unbekannte Art {art}")
    if zeilen:
        untaetig(letzte_zeit)
    return fehler


# ------------------------------------------------------------------ Zwillingslauf
def zwilling(zeilen: list[dict[str, str]], kennzahlen: dict[str, str], startwert: int,
             p: Parameter | None = None) -> list[str]:
    """Rechnet die Python-Referenz mit den im Protokoll gezogenen Bearbeitungszeiten nach.

    Bei gleicher Fachlogik müssen alle Ereignisse (Zeit, Art, Fahrrad, Station) und alle
    Kennzahlen der Schicht übereinstimmen. Zufall spielt dabei keine Rolle mehr.
    """
    p = p or Parameter()
    dauern: dict[str, list[float]] = defaultdict(list)
    for x in zeilen:
        if x["art"] == "start":
            # Protokolliert ist die tatsächliche Dauer. Die Referenz kürzt bei Zusatzperson selbst um 30 %.
            faktor = d.ZUSATZPERSON_FAKTOR if x["station"] in p.zusatzpersonen else 1.0
            dauern[x["station"]].append(float(x["dauer"]) / faktor)
    zaehler: dict[str, int] = defaultdict(int)
    fehler: list[str] = []

    class Nachrechnung(Simulation):
        def zeit(self, station: str, sku: str) -> float:
            i = zaehler[station]
            zaehler[station] += 1
            if i >= len(dauern[station]):
                fehler.append(f"Referenz braucht mehr Starts an {station} als protokolliert")
                return 1.0
            return dauern[station][i]

    erg = Nachrechnung(startwert, p, protokoll=True).run()

    def schluessel(x: dict[str, Any]) -> tuple[float, str, str, str]:
        rad = x.get("rad")
        return (round(float(x["zeit"]), 6), str(x["art"]), "" if rad in (None, "") else str(rad), str(x.get("station") or ""))

    a = sorted(schluessel(x) for x in zeilen)
    b = sorted(schluessel(x) for x in erg["protokoll"])
    if a != b:
        nur_a = sorted(set(a) - set(b))[:3]
        nur_b = sorted(set(b) - set(a))[:3]
        fehler.append(f"Ereignisse weichen ab: {len(a)} gegen {len(b)}, nur AnyLogic {nur_a}, nur Referenz {nur_b}")
    for k, wert in referenz_flach(erg).items():
        if k not in kennzahlen:
            continue
        leer_al = kennzahlen[k] in ("", "None", "NaN")
        if leer_al or wert is None:  # Durchlaufzeit ohne fertiges Fahrrad
            if leer_al != (wert is None):
                fehler.append(f"Kennzahl {k}: AnyLogic {kennzahlen[k]}, Nachrechnung {wert}")
            continue
        if abs(float(kennzahlen[k]) - wert) > 1e-6:
            fehler.append(f"Kennzahl {k}: AnyLogic {kennzahlen[k]}, Nachrechnung {wert}")
    return fehler


# ------------------------------------------------------------------ Replikationen
def intervall(x: list[float]) -> dict[str, float]:
    if len(x) < KRITERIEN["mindestlaeufe"]:
        raise ValueError("Mindestens 30 unabhängige Replikationen erforderlich")
    m = statistics.fmean(x)
    s = statistics.stdev(x)
    halb = float(student_t.ppf(0.975, len(x) - 1)) * s / math.sqrt(len(x))
    return {"n": len(x), "mittel": m, "std": s, "halbbreite": halb, "unten": m - halb, "oben": m + halb}


def k1(laeufe: list[dict[str, float]]) -> dict[str, Any]:
    erg: dict[str, Any] = {"je_sku": {}}
    ok = True
    for sku in SKUS:
        iv = intervall([float(r[f"produziert_{sku}"]) for r in laeufe])
        soll = d.ERWARTUNG_FIFO[sku]  # type: ignore[index]
        rel = (iv["mittel"] - soll) / soll
        erg["je_sku"][sku] = iv | {"soll": soll, "abweichung_relativ": rel,
                                   "intern_2_prozent": abs(rel) <= KRITERIEN["k1_intern_relativ"],
                                   "offiziell_10_prozent": abs(rel) <= KRITERIEN["k1_offiziell_relativ"]}
        ok = ok and abs(rel) <= KRITERIEN["k1_intern_relativ"]
    erg["bestanden"] = ok
    return erg


def vergleiche(al: list[dict[str, float]], ref: list[dict[str, float]], schluessel: list[str]) -> dict[str, dict[str, Any]]:
    erg: dict[str, dict[str, Any]] = {}
    for k in schluessel:
        a = [float(r[k]) for r in al]
        b = [float(r[k]) for r in ref]
        ma, mb = statistics.fmean(a), statistics.fmean(b)
        sa, sb = statistics.stdev(a), statistics.stdev(b)
        se = math.sqrt(sa ** 2 / len(a) + sb ** 2 / len(b))
        tw = (ma - mb) / se if se > 0 else (0.0 if ma == mb else math.inf)
        rel = (ma - mb) / mb if mb else (0.0 if ma == mb else math.inf)
        ok = abs(tw) <= KRITERIEN["vergleich_t_grenze"] or abs(rel) <= KRITERIEN["vergleich_relativ_toleranz"]
        erg[k] = {"anylogic": ma, "referenz": mb, "differenz": ma - mb, "relativ": rel, "welch_t": tw,
                  "n_anylogic": len(a), "n_referenz": len(b), "bestanden": ok}
    return erg


def pruefe_vollstaendig(zeilen: list[dict[str, str]], basis: int, n: int) -> list[str]:
    fehler: list[str] = []
    gesehen: dict[int, int] = defaultdict(int)
    for z in zeilen:
        i = int(z["lauf_index"])
        gesehen[i] += 1
        if int(z["startwert"]) != basis + i:
            fehler.append(f"lauf_index {i}: startwert {z['startwert']} statt {basis + i}")
    for i in range(n):
        if gesehen.get(i, 0) != 1:
            fehler.append(f"lauf_index {i}: {gesehen.get(i, 0)} Zeilen")
    fehler += [f"unerwarteter lauf_index {i}" for i in gesehen if not 0 <= i < n]
    return fehler


def referenz_flach(r: dict[str, Any]) -> dict[str, float]:
    """Python-Referenzlauf in das Spaltenschema des AnyLogic-Modells übertragen."""
    x: dict[str, float] = {}
    for sku in SKUS:
        x[f"produziert_{sku}"] = r["produziert"][sku]
        x[f"durchlaufzeit_{sku}"] = r["durchlaufzeit_mittel"][sku]
        x[f"gestartet_{sku}"] = r["gestartet"][sku]
        x[f"wip_ende_{sku}"] = r["wip_ende"][sku]
    for s in STATIONEN:
        x[f"auslastung_{s}"] = r["auslastung_station"][s]
    x["auslastung_personal"] = r["auslastung_personal"]
    x["auslastung_stapler"] = r["auslastung_stapler"]
    x["auftraege_abgeschlossen"] = r["auftraege_abgeschlossen"]
    for k in ("erloes", "herstellkosten", "personal", "logistik", "zusatz", "schicht_db"):
        x[f"kosten_{k}"] = r["kosten"][k]
    return x


VERGLEICHSGROESSEN: list[str] = (
    [f"produziert_{s}" for s in SKUS] + [f"durchlaufzeit_{s}" for s in SKUS] + [f"gestartet_{s}" for s in SKUS]
    + [f"auslastung_{s}" for s in STATIONEN] + ["auslastung_personal", "auslastung_stapler", "auftraege_abgeschlossen"]
    + [f"kosten_{k}" for k in ("erloes", "herstellkosten", "personal", "logistik", "schicht_db")]
)


def lies_csv(pfad: Path) -> list[dict[str, str]]:
    with pfad.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def pruefe_szenario(r: dict[str, str], p: Parameter) -> list[str]:
    """Hat AnyLogic wirklich das beabsichtigte Szenario gerechnet? (Spalten der Ergebniszeile)"""
    from gruppenprojekt.modell.szenarien import zusatz_text
    soll = {"regel": p.prioritaet, "zusatzpersonen": zusatz_text(p), "zweiter_arbeitsplatz": p.zweiter_arbeitsplatz or "",
            "zweite_kabine": str(p.zweite_kabine).lower(), "zweiter_stapler": str(p.zweiter_stapler).lower(),
            "puffer10": str(p.puffer_10).lower(), "pool": str(p.pool),
            "wip_city": str(p.wip[0]), "wip_mtb": str(p.wip[1]), "wip_ebike": str(p.wip[2]),
            "materialfaktor": repr(float(p.materialfaktor)), "lackfaktor": repr(float(p.lackfaktor)),
            "s3_s6": p.s3_s6, "s10": p.s10}
    return [f"{k}: {r.get(k)!r} statt {w!r}" for k, w in soll.items() if r.get(k) != w]


def innere_konsistenz(r: dict[str, str], p: Parameter | None = None) -> list[str]:
    """Kosten aus den Zählern nachrechnen und Engine-Auslastung gegen eigene Zählung halten."""
    fehler: list[str] = []
    verk = [min(int(float(r[f"produziert_{s}"])), d.ABSATZGRENZE) for s in SKUS]
    erloes = sum(n * d.PREIS[s] for n, s in zip(verk, SKUS))  # type: ignore[index]
    if abs(erloes - float(r["kosten_erloes"])) > 1e-6:
        fehler.append("Erlös")
    if abs(float(r["kosten_personal"]) - d.personalkosten(int(float(r["pool"])))) > 1e-6:
        fehler.append("Personalkosten")
    if abs(float(r["kosten_logistik"]) - float(r["auftraege_abgeschlossen"]) * d.LOGISTIK_EUR_AUFTRAG) > 1e-6:
        fehler.append("Logistikkosten")
    if p is not None and abs(float(r["kosten_zusatz"]) - p.zusatzkosten) > 1e-6:
        fehler.append(f"Maßnahmenkosten {r['kosten_zusatz']} statt {p.zusatzkosten}")
    db = (float(r["kosten_erloes"]) - float(r["kosten_herstellkosten"]) - float(r["kosten_personal"])
          - float(r["kosten_logistik"]) - float(r["kosten_zusatz"]))
    if abs(db - float(r["kosten_schicht_db"])) > 1e-6:
        fehler.append("Schicht-DB")
    for eigen, engine in (("auslastung_personal", "engine_auslastung_personal"), ("auslastung_stapler", "engine_auslastung_stapler")):
        if abs(float(r[eigen]) - float(r[engine])) > 1e-6:
            fehler.append(f"{eigen} {r[eigen]} ≠ Engine {r[engine]}")
    if abs(float(r["zeit_min"]) - d.SCHICHT_MIN) > 1e-9:
        fehler.append(f"Schichtende bei {r['zeit_min']}")
    return fehler


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("bericht", type=Path)
    ap.add_argument("--laeufe", nargs="+", required=True, help="laufordner@startwert@anzahl")
    ap.add_argument("--referenz", type=Path,
                    default=Path(__file__).resolve().parents[1] / "referenz/ergebnisse/paket2-v001/ist/einzellaeufe.json")
    ap.add_argument("--protokolle", nargs="*", default=[], type=Path)
    a = ap.parse_args()
    zeilen: list[dict[str, str]] = []
    quellen: list[dict[str, Any]] = []
    fehler: list[str] = []
    for spec in a.laeufe:
        ordner_s, basis_s, n_s = spec.rsplit("@", 2)
        ordner = Path(ordner_s)
        meta = json.loads((ordner / "metadata.json").read_text(encoding="utf-8"))
        z = lies_csv(ordner / "results.csv")
        voll = pruefe_vollstaendig(z, int(basis_s), int(n_s))
        fehler += [f"{ordner.name}: {x}" for x in voll]
        if not meta.get("erfolg"):
            fehler.append(f"{ordner.name}: Lauf ohne Erfolg ({meta.get('ende_grund')})")
        for r in z:
            fehler += [f"{ordner.name} Lauf {r['lauf_index']}: {x}" for x in innere_konsistenz(r)]
        zeilen += z
        quellen.append({"ordner": str(ordner), "lauf_id": meta.get("lauf_id"), "modell_sha256": meta.get("modell_sha256"),
                        "results_sha256": sha(ordner / "results.csv"), "zeilen": len(z), "startwert_von": int(basis_s)})
    startwerte = [int(r["startwert"]) for r in zeilen]
    if len(set(startwerte)) != len(startwerte):
        fehler.append("Startwerte doppelt über Läufe hinweg")
    al = [{k: float(x) for k, x in r.items() if x not in ("",)} for r in zeilen]
    ref = [referenz_flach(r) for r in json.loads(a.referenz.read_text(encoding="utf-8"))]
    kk = k1(al)
    vg = vergleiche(al, ref, VERGLEICHSGROESSEN)
    protokoll: dict[str, list[str]] = {}
    zwillinge: dict[str, list[str]] = {}
    for p in a.protokolle:
        name = f"{p.parent.name}/{p.name}"
        pz = lies_csv(p)
        protokoll[name] = pruefe_protokoll(pz)
        sw = int(p.name.removesuffix(".csv").rsplit("-", 1)[1])
        zeile = [r for r in lies_csv(p.parent / "results.csv") if int(r["startwert"]) == sw]
        zwillinge[name] = zwilling(pz, zeile[0], sw) if len(zeile) == 1 else [f"{len(zeile)} Ergebniszeilen für Startwert {sw}"]
    bestanden = (not fehler and kk["bestanden"] and all(x["bestanden"] for x in vg.values())
                 and all(not x for x in protokoll.values()) and all(not x for x in zwillinge.values()))
    bericht: dict[str, Any] = {"bestanden": bestanden, "kriterien": KRITERIEN, "quellen": quellen,
                               "referenz": {"pfad": str(a.referenz), "sha256": sha(a.referenz), "n": len(ref)},
                               "n_anylogic": len(al), "formfehler": fehler, "k1": kk, "vergleich": vg,
                               "protokollpruefung": protokoll, "zwillingspruefung": zwillinge,
                               "verify_sha256": sha(Path(__file__))}
    a.bericht.parent.mkdir(parents=True, exist_ok=True)
    with a.bericht.open("x", encoding="utf-8") as fh:
        json.dump(bericht, fh, ensure_ascii=False, indent=2)
    print(json.dumps({"bestanden": bestanden, "n": len(al), "formfehler": fehler[:10],
                      "k1": {s: round(kk["je_sku"][s]["mittel"], 3) for s in SKUS},
                      "abweichungen": {k: round(x["welch_t"], 2) for k, x in vg.items() if not x["bestanden"]},
                      "protokoll": {k: len(x) for k, x in protokoll.items()},
                      "zwilling": {k: len(x) for k, x in zwillinge.items()}}, ensure_ascii=False, indent=2))
    return 0 if bestanden else 1


if __name__ == "__main__":
    raise SystemExit(main())
