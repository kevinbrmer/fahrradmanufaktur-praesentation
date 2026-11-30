"""Voreinstellungen und Prüfszenarien für das AnyLogic-Modell (Paket 4).

Einzige Quelle für Maßnahmen und Regeln ist die Python-Referenz (`referenz/auswertung.py`).
Hier werden sie nur benannt, für AnyLogic übersetzt und um Prüfkombinationen ergänzt.
Paket 5 ergänzt die Sensitivitätsparameter (Materialpreise, Lackierzeit, Verteilungen S3/S6/S10).
"""
from __future__ import annotations

from gruppenprojekt.referenz.auswertung import szenarien
from gruppenprojekt.referenz.des import Parameter, d

# Anzeigenamen für Startbildschirm und Experimente, Reihenfolge = Reihenfolge im Modell
NAMEN: dict[str, str] = {
    "ist": "Ist-Zustand (FIFO)",
    "kuerzeste": "Regel: kürzeste Lackierzeit zuerst",
    "db_lackminute": "Regel: höchster DB je Lackierminute",
    "absatz": "Regel: DB je Lackierminute mit Absatzgrenze",
    "zusatzperson_lack": "Zusätzliche Person Lackiererei S11",
    "zweiter_platz_s8": "Zweiter Arbeitsplatz S8",
    "zweite_kabine": "Zweite Lackierkabine",
    "zweiter_stapler": "Zweiter Gabelstapler",
    "puffer10": "Pufferlager 10 Zyklen",
    "wip6": "WIP-Limit 6 je Typ",
    "pool4": "Personalpool 4",
}

# Nur Prüfung: Kombinationen, die Wechselwirkungen und Grenzfälle der Steuerung erzwingen
PRUEFKOMBINATIONEN: dict[str, Parameter] = {
    "kombi": Parameter(pool=8, wip=(4, 5, 6), zusatzpersonen=frozenset({"S8", "S11"}), zweiter_arbeitsplatz="S9",
                       zweite_kabine=True, zweiter_stapler=True, puffer_10=True, prioritaet="absatz"),
    # Knappes Personal und Doppelbesetzung: Anfragen nach zwei Personen dürfen nicht überholt werden
    "engpass": Parameter(pool=3, wip=(6, 6, 6), zusatzpersonen=frozenset({"S1", "S5", "S9", "S11"}),
                         zweiter_arbeitsplatz="S2", prioritaet="kuerzeste"),
}


# Sensitivität (Paket 5): jede Stellgröße mindestens einmal, kombiniert mit Regeln, deren Reihenfolge davon abhängt
SENSITIVITAETSPRUEFUNG: dict[str, Parameter] = {
    "sens_material": Parameter(materialfaktor=1.2, prioritaet="db_lackminute"),
    "sens_lack": Parameter(lackfaktor=0.8, prioritaet="absatz", zusatzpersonen=frozenset({"S11"})),
    "sens_s3s6_konstant": Parameter(s3_s6="konstant", s10="konstant", lackfaktor=1.2),
    "sens_s3s6_gleich": Parameter(s3_s6="gleichverteilt", s10="empirisch", materialfaktor=0.8),
    "sens_s3s6_erlang": Parameter(s3_s6="erlang2", pool=4),
    "sens_s3s6_exp": Parameter(s3_s6="exponentiell", zusatzpersonen=frozenset({"S3", "S6"})),
}


def voreinstellungen() -> dict[str, Parameter]:
    alle = szenarien()
    erg = {k: alle[k] for k in NAMEN}
    assert all(p.s3_s6 == "dreieck" and p.s10 == "gamma" for p in erg.values())
    return erg


def pruefszenarien() -> dict[str, Parameter]:
    return voreinstellungen() | PRUEFKOMBINATIONEN | SENSITIVITAETSPRUEFUNG


def zusatz_text(p: Parameter) -> str:
    """Stationen mit Zusatzperson in Stationsreihenfolge, getrennt durch Semikolon (CSV-tauglich)."""
    return ";".join(s for s in d.STATIONEN if s in p.zusatzpersonen)


def anylogic_werte(p: Parameter) -> dict[str, str]:
    """Java-Ausdrücke für die Parameter von Main."""
    return {
        "pool": str(p.pool),
        "wipCity": str(p.wip[0]), "wipMtb": str(p.wip[1]), "wipEbike": str(p.wip[2]),
        "regel": f'"{p.prioritaet}"',
        "zusatzpersonen": f'"{zusatz_text(p)}"',
        "zweiterArbeitsplatz": f'"{p.zweiter_arbeitsplatz or ""}"',
        "zweiteKabine": str(p.zweite_kabine).lower(),
        "zweiterStapler": str(p.zweiter_stapler).lower(),
        "puffer10": str(p.puffer_10).lower(),
        "materialfaktor": repr(float(p.materialfaktor)), "lackfaktor": repr(float(p.lackfaktor)),
        "s3s6": f'"{p.s3_s6}"', "s10": f'"{p.s10}"',
    }


# ---------------------------------------------------------------------------- Paket 5
# Ergebnis der Vorauswahl über die Python-Referenz (referenz/ergebnisse/paket5-v001/vorauswahl.json):
# bester Rasterpunkt aus 28.672 Kombinationen, auf unabhängigen Startwerten bestätigt, kein Nachbar gesichert besser.
EMPFEHLUNG: Parameter = Parameter(pool=7, wip=(6, 3, 5), zusatzpersonen=frozenset({"S11"}), puffer_10=True,
                                  prioritaet="absatz")


def _abw(**kw: object) -> Parameter:
    from dataclasses import replace
    return replace(EMPFEHLUNG, **kw)  # type: ignore[arg-type]


Zeile = tuple[str, str, Parameter, str]   # Schlüssel, Anzeigename, Parameter, Schlüssel der Bezugszeile


def sollkonzept_zeilen() -> list[Zeile]:
    """Empfehlung, ihre Bestandteile (je einer zurückgenommen), andere Regeln, Personal-Sweetspot Soll, Zusatzinvestitionen."""
    z: list[Zeile] = [("ist", "Ist-Zustand", Parameter(), "ist"),
                      ("empfehlung", "Empfehlung (Sollkonzept)", EMPFEHLUNG, "ist"),
                      ("ohne_s11", "Empfehlung ohne Zusatzperson S11", _abw(zusatzpersonen=frozenset()), "empfehlung"),
                      ("ohne_puffer", "Empfehlung ohne Puffer 10", _abw(puffer_10=False), "empfehlung"),
                      ("wip_ist", "Empfehlung mit WIP 3/3/3", _abw(wip=(3, 3, 3)), "empfehlung"),
                      ("regel_fifo", "Empfehlung mit FIFO", _abw(prioritaet="fifo"), "empfehlung"),
                      ("regel_kuerzeste", "Empfehlung mit kürzeste Lackierzeit", _abw(prioritaet="kuerzeste"), "empfehlung"),
                      ("regel_db", "Empfehlung mit DB je Lackierminute", _abw(prioritaet="db_lackminute"), "empfehlung")]
    z += [(f"pool{k}", f"Empfehlung mit Pool {k}", _abw(pool=k), "empfehlung") for k in (4, 5, 6, 8, 9)]
    z += [("plus_kabine", "Empfehlung + zweite Lackierkabine", _abw(zweite_kabine=True), "empfehlung"),
          ("plus_stapler", "Empfehlung + zweiter Stapler", _abw(zweiter_stapler=True), "empfehlung")]
    return z


SENSITIVITAET: dict[str, tuple[str, dict[str, object]]] = {
    "material_080": ("Materialpreise −20 %", {"materialfaktor": 0.8}),
    "material_120": ("Materialpreise +20 %", {"materialfaktor": 1.2}),
    "lack_080": ("Lackierzeit S11 −20 %", {"lackfaktor": 0.8}),
    "lack_120": ("Lackierzeit S11 +20 %", {"lackfaktor": 1.2}),
    "s3s6_konstant": ("S3/S6 konstant", {"s3_s6": "konstant"}),
    "s3s6_gleich": ("S3/S6 gleichverteilt ±20 %", {"s3_s6": "gleichverteilt"}),
    "s3s6_erlang": ("S3/S6 Erlang-2", {"s3_s6": "erlang2"}),
    "s3s6_exp": ("S3/S6 exponentiell", {"s3_s6": "exponentiell"}),
    "s10_empirisch": ("S10 empirisch (Messreihe)", {"s10": "empirisch"}),
    "s10_konstant": ("S10 konstant", {"s10": "konstant"}),
}


def sensitivitaet_zeilen() -> list[Zeile]:
    """Je Bedingung Ist und Empfehlung. Δ der Empfehlung immer zum Ist unter derselben Bedingung."""
    from dataclasses import replace
    z: list[Zeile] = []
    for k, (name, kw) in SENSITIVITAET.items():
        z.append((f"ist@{k}", f"{name} · Ist", replace(Parameter(), **kw), f"ist@{k}"))  # type: ignore[arg-type]
        z.append((f"empfehlung@{k}", f"{name} · Empfehlung", replace(EMPFEHLUNG, **kw), f"ist@{k}"))  # type: ignore[arg-type]
    return z


# ---------------------------------------------------------------------------- Suchweg der Empfehlung (U04)
# Hilfen für das Experiment Kombinationssuche und seine Auswertung (suche_auswerten.py).
from pathlib import Path  # noqa: E402

REGEL_KURZ: dict[str, str] = {"fifo": "FIFO", "kuerzeste": "kürzeste", "db_lackminute": "DB/Lackminute", "absatz": "Absatzgrenze"}


def kurzname(p: Parameter) -> str:
    """Lesbarer Name einer Kombination, z. B. „Pool 7 · Absatzgrenze · S11 · Puffer 10 · WIP 6/3/5“."""
    teile = [f"Pool {p.pool}", REGEL_KURZ[p.prioritaet]]
    teile += [f"+{s}" for s in d.STATIONEN if s in p.zusatzpersonen]
    teile += [f"2. Platz {p.zweiter_arbeitsplatz}"] if p.zweiter_arbeitsplatz else []
    teile += ["2. Kabine"] * p.zweite_kabine + ["2. Stapler"] * p.zweiter_stapler + ["Puffer 10"] * p.puffer_10
    teile.append("WIP " + "/".join(map(str, p.wip)))
    return " · ".join(teile)


def aenderung(von: Parameter, nach: Parameter) -> str:
    """Die eine Stellgröße, in der sich ein Nachbar von der Empfehlung unterscheidet."""
    if nach.prioritaet != von.prioritaet:
        return f"Regel {REGEL_KURZ[nach.prioritaet]}"
    if nach.pool != von.pool:
        return f"Pool {nach.pool}"
    if nach.zusatzpersonen != von.zusatzpersonen:
        (s,) = nach.zusatzpersonen ^ von.zusatzpersonen
        return f"{'mit' if s in nach.zusatzpersonen else 'ohne'} Zusatzperson {s}"
    if nach.zweiter_arbeitsplatz != von.zweiter_arbeitsplatz:
        return f"zweiter Arbeitsplatz {nach.zweiter_arbeitsplatz or 'keiner'}"
    for feld, mit, ohne in (("zweite_kabine", "mit zweiter Kabine", "ohne zweite Kabine"),
                            ("zweiter_stapler", "mit zweitem Stapler", "ohne zweiten Stapler"),
                            ("puffer_10", "mit Puffer 10", "ohne Puffer 10")):
        if getattr(nach, feld) != getattr(von, feld):
            return mit if getattr(nach, feld) else ohne
    i = next(i for i in range(3) if nach.wip[i] != von.wip[i])
    return f"WIP {('Citybike', 'Mountainbike', 'E-Bike')[i]} {nach.wip[i]}"


# Gespeichertes Ergebnis der Kombinationssuche in AnyLogic (erzeugt von modell/suche_auswerten.py aus unserem Lauf).
GESPEICHERT: Path = Path(__file__).resolve().parent / "ergebnisse/suche-anylogic/gespeichert.json"


def gespeichertes_suchergebnis() -> dict[str, object]:
    """Tabellen und Fazit je Stufe, die das Experiment Kombinationssuche vor einem eigenen Start anzeigt."""
    import json
    if not GESPEICHERT.is_file():
        raise FileNotFoundError(f"{GESPEICHERT} fehlt: erst den Lauf der Kombinationssuche auswerten (suche_auswerten.py)")
    return json.loads(GESPEICHERT.read_text(encoding="utf-8"))
