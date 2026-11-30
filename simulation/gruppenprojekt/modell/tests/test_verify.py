"""Prüflogik für native Läufe. Die Protokollprüfung wird an der Python-Referenz geeicht."""
from __future__ import annotations

import copy
import random

import pytest

from gruppenprojekt.modell import verify as vf
from gruppenprojekt.modell.szenarien import pruefszenarien
from gruppenprojekt.referenz.des import Parameter, Simulation

SZ = pruefszenarien()


def referenz_protokoll(seed: int, p: Parameter | None = None) -> list[dict[str, str]]:
    """Referenzprotokoll im CSV-Schema des AnyLogic-Modells (alle Felder als Text)."""
    zeilen: list[dict[str, str]] = []
    for x in Simulation(seed, p, protokoll=True).run()["protokoll"]:
        zeilen.append({k: "" if x.get(k) is None else str(x.get(k)) for k in vf.PROTOKOLL_SPALTEN}
                      | {"rad": str(x.get("rad", "")), "personen": str(x.get("personen", ""))})
    return zeilen


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_referenzprotokoll_besteht_die_pruefung(seed: int) -> None:
    assert vf.pruefe_protokoll(referenz_protokoll(seed)) == []


def test_manipulationen_im_protokoll_werden_gefunden() -> None:
    basis = referenz_protokoll(1)
    faelle: dict[str, list[dict[str, str]]] = {}
    # 1) eine Materialentnahme fehlt: gemeldeter Bestand passt nicht mehr
    m = copy.deepcopy(basis)
    i = next(i for i, x in enumerate(m) if x["art"] == "start" and x["station"] == "S1")
    m[i]["bestand"] = str(int(m[i]["bestand"]) + 1)
    faelle["bestand"] = m
    # 2) ein viertes Citybike wird eingesteuert
    m = copy.deepcopy(basis)
    j = next(i for i, x in enumerate(m) if x["art"] == "einsteuerung")
    m.insert(j, dict(m[j], rad="999"))
    faelle["wip"] = m
    # 3) Wegezeit falsch
    m = copy.deepcopy(basis)
    k = next(i for i, x in enumerate(m) if x["art"] == "ankunft" and x["station"] == "S2")
    m[k]["zeit"] = str(float(m[k]["zeit"]) + 0.5)
    faelle["weg"] = m
    # 4) Bearbeitungszeit außerhalb des Dreiecks
    m = copy.deepcopy(basis)
    k = next(i for i, x in enumerate(m) if x["art"] == "start" and x["station"] == "S4")
    m[k]["dauer"] = "20.0"
    faelle["dauer"] = m
    # 5) zweite Bestellung derselben Station, solange die erste offen ist
    m = copy.deepcopy(basis)
    k = next(i for i, x in enumerate(m) if x["art"] == "bestellung")
    m.insert(k + 1, dict(m[k]))
    faelle["bestellung"] = m
    for name, zeilen in faelle.items():
        assert vf.pruefe_protokoll(zeilen), name


def test_intervall_und_mindestzahl() -> None:
    with pytest.raises(ValueError):
        vf.intervall([1.0] * 29)
    e = vf.intervall([float(i) for i in range(30)])
    assert e["mittel"] == pytest.approx(14.5)
    assert e["halbbreite"] == pytest.approx(2.045229642 * (77.5 ** 0.5) / 30 ** 0.5, rel=1e-6)


def laeufe(mittel: dict[str, float], n: int, seed: int) -> list[dict[str, float]]:
    r = random.Random(seed)
    return [{k: m + r.gauss(0, 0.3) for k, m in mittel.items()} for _ in range(n)]


def test_k1_besteht_bei_treffern_und_faellt_bei_abweichung() -> None:
    gut = laeufe({"produziert_city": 21.7, "produziert_mtb": 20.9, "produziert_ebike": 15.0}, 100, 1)
    schlecht = laeufe({"produziert_city": 21.0, "produziert_mtb": 20.9, "produziert_ebike": 15.0}, 100, 2)
    assert vf.k1(gut)["bestanden"] is True
    assert vf.k1(schlecht)["bestanden"] is False


def test_referenzvergleich_erkennt_verschiebung() -> None:
    ref = laeufe({"x": 10.0}, 400, 3)
    gleich = laeufe({"x": 10.0}, 400, 4)
    anders = laeufe({"x": 10.2}, 400, 5)
    assert vf.vergleiche(gleich, ref, ["x"])["x"]["bestanden"] is True
    assert vf.vergleiche(anders, ref, ["x"])["x"]["bestanden"] is False


def test_vollstaendigkeit_der_replikationen() -> None:
    zeilen = [{"lauf_index": str(i), "startwert": str(i + 1)} for i in range(5)]
    assert vf.pruefe_vollstaendig(zeilen, 1, 5) == []
    assert vf.pruefe_vollstaendig(zeilen[:4], 1, 5)
    assert vf.pruefe_vollstaendig(zeilen + [zeilen[0]], 1, 5)


def kennzahlen(seed: int, p: Parameter | None = None) -> dict[str, str]:
    return {k: str(x) for k, x in vf.referenz_flach(Simulation(seed, p).run()).items()}


@pytest.mark.parametrize("seed", [1, 2])
def test_zwilling_stimmt_mit_der_referenz_ueberein(seed: int) -> None:
    assert vf.zwilling(referenz_protokoll(seed), kennzahlen(seed), seed) == []


def test_zwilling_findet_abweichende_ereignisse_und_kennzahlen() -> None:
    basis = referenz_protokoll(1)
    m = copy.deepcopy(basis)
    k = next(i for i, x in enumerate(m) if x["art"] == "ankunft" and x["station"] == "S5")
    m[k]["zeit"] = str(float(m[k]["zeit"]) + 0.25)
    assert vf.zwilling(m, kennzahlen(1), 1)
    falsch = kennzahlen(1) | {"auslastung_S11": "0.5"}
    assert vf.zwilling(basis, falsch, 1)


# ------------------------------------------------------------------ Paket 4: Maßnahmen und Regeln
@pytest.mark.parametrize("name", sorted(SZ))
def test_referenzprotokoll_jedes_szenarios_besteht(name: str) -> None:
    for seed in (1, 2):
        assert vf.pruefe_protokoll(referenz_protokoll(seed, SZ[name]), SZ[name]) == [], (name, seed)


@pytest.mark.parametrize("name", sorted(SZ))
def test_zwilling_jedes_szenarios(name: str) -> None:
    p = SZ[name]
    assert vf.zwilling(referenz_protokoll(3, p), kennzahlen(3, p), 3, p) == []


def test_szenario_manipulationen_werden_gefunden() -> None:
    kombi = SZ["kombi"]
    basis = referenz_protokoll(1, kombi)
    # Zusatzperson an S8 bindet nur eine Person
    m = copy.deepcopy(basis)
    k = next(i for i, x in enumerate(m) if x["art"] == "start" and x["station"] == "S8")
    m[k]["personen"] = "1"
    assert vf.pruefe_protokoll(m, kombi)
    # Dauer an S8 ohne den Faktor 0,7 (über dem verkürzten Maximum)
    m = copy.deepcopy(basis)
    m[k]["dauer"] = str(d_max("S8") * 0.95)
    assert vf.pruefe_protokoll(m, kombi)
    # Im Ist-Zustand ist ein dritter WIP-Platz die Grenze, im Szenario kombi erst der sechste beim E-Bike
    assert vf.pruefe_protokoll(basis, Parameter())
    # Ein Lauf mit FIFO-Regel darf an S11 nicht überholen
    absatz = referenz_protokoll(1, SZ["absatz"])
    assert vf.pruefe_protokoll(absatz, SZ["absatz"]) == []
    assert any("FIFO" in f for f in vf.pruefe_protokoll(absatz, Parameter()))


def test_zwilling_erkennt_falsches_szenario() -> None:
    p = SZ["zweite_kabine"]
    assert vf.zwilling(referenz_protokoll(1, p), kennzahlen(1, p), 1, Parameter())


def test_szenariospalten_und_zusatzkosten() -> None:
    from gruppenprojekt.modell.szenarien import zusatz_text
    p = SZ["kombi"]
    zeile = {"regel": "absatz", "zusatzpersonen": zusatz_text(p), "zweiter_arbeitsplatz": "S9", "zweite_kabine": "true",
             "zweiter_stapler": "true", "puffer10": "true", "pool": "8", "wip_city": "4", "wip_mtb": "5", "wip_ebike": "6",
             "materialfaktor": "1.0", "lackfaktor": "1.0", "s3_s6": "dreieck", "s10": "gamma"}
    assert vf.pruefe_szenario(zeile, p) == []
    assert vf.pruefe_szenario(zeile | {"materialfaktor": "1.2"}, p)
    assert vf.pruefe_szenario(zeile | {"s10": "empirisch"}, p)
    assert vf.pruefe_szenario(zeile | {"zweite_kabine": "false"}, p)
    assert vf.pruefe_szenario(zeile, Parameter())


def d_max(station: str) -> float:
    from gruppenprojekt.referenz.des import d
    return d.STATIONEN[station].zeit.maximum


def test_grenzen_der_sensitivitaet() -> None:
    assert vf.grenzen("S11", "city", Parameter(lackfaktor=1.2)) == pytest.approx(tuple(x * 1.2 for x in vf.grenzen("S11", "city")))
    assert vf.grenzen("S3", "city", Parameter(s3_s6="konstant")) == (6.0, 6.0)
    assert vf.grenzen("S6", "mtb", Parameter(s3_s6="gleichverteilt")) == pytest.approx((6.4, 9.6))
    assert vf.grenzen("S3", "mtb", Parameter(s3_s6="exponentiell"))[1] == float("inf")
    lo, hi = vf.grenzen("S10", "ebike", Parameter(s10="empirisch"))
    assert lo < hi < 100


def test_falsche_verteilung_faellt_im_protokoll_auf() -> None:
    """Konstante S3-Zeiten im Protokoll, geprüft als Gleichverteilung: muss bestehen. Exponentielle als konstant: Befund."""
    assert vf.pruefe_protokoll(referenz_protokoll(4, SZ["sens_s3s6_konstant"]), SZ["sens_s3s6_konstant"]) == []
    falsch = Parameter(s3_s6="konstant", s10="konstant", lackfaktor=1.2)
    assert vf.pruefe_protokoll(referenz_protokoll(4, SZ["sens_s3s6_exp"]), falsch)
