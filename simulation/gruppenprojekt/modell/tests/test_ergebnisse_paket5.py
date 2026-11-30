"""Ergebnisauswertung Paket 5 mit synthetischem Laufordner (Referenzläufe im AnyLogic-Spaltenschema)."""
from __future__ import annotations

import csv
import json
from dataclasses import replace
from pathlib import Path

import pytest

from gruppenprojekt.modell import ergebnisse_paket5 as ep
from gruppenprojekt.modell import verify as vf
from gruppenprojekt.modell.szenarien import zusatz_text
from gruppenprojekt.referenz.des import Parameter, Simulation


def laufordner(tmp: Path, spez: ep.Spez, n: int = 30, lauf_id: str = "test-123") -> Path:
    zeilen = []
    for i, (_, _, p, _) in enumerate(spez):
        for r in range(n):
            x = vf.referenz_flach(Simulation(r + 1, p).run())
            x |= {"lauf_index": i * n + r, "startwert": r + 1, "pool": p.pool, "regel": p.prioritaet, "zeit_min": 720.0,
                  "zusatzpersonen": zusatz_text(p), "zweiter_arbeitsplatz": p.zweiter_arbeitsplatz or "",
                  "zweite_kabine": str(p.zweite_kabine).lower(), "zweiter_stapler": str(p.zweiter_stapler).lower(),
                  "puffer10": str(p.puffer_10).lower(), "wip_city": p.wip[0], "wip_mtb": p.wip[1], "wip_ebike": p.wip[2],
                  "materialfaktor": repr(float(p.materialfaktor)), "lackfaktor": repr(float(p.lackfaktor)),
                  "s3_s6": p.s3_s6, "s10": p.s10, "engine_auslastung_personal": x["auslastung_personal"],
                  "engine_auslastung_stapler": x["auslastung_stapler"]}
            zeilen.append({k: "" if w is None else str(w) for k, w in x.items()})
    tmp.mkdir()
    with (tmp / "results.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(zeilen[0]))
        w.writeheader()
        w.writerows(zeilen)
    (tmp / "metadata.json").write_text(json.dumps({"erfolg": True, "lauf_id": lauf_id, "experiment": "Test",
                                                   "modell_sha256": "abc"}), encoding="utf-8")
    return tmp


SPEZ: ep.Spez = [("ist", "Ist", Parameter(), "ist"),
                 ("s11", "Zusatzperson S11", Parameter(zusatzpersonen=frozenset({"S11"})), "ist")]


@pytest.fixture(scope="module")
def ausgewertet(tmp_path_factory: pytest.TempPathFactory) -> dict:
    return ep.auswerten(laufordner(tmp_path_factory.mktemp("a") / "lauf", SPEZ), SPEZ, n_ref=40)


def test_jede_zahl_traegt_lauf_ids(ausgewertet: dict) -> None:
    for k, z in ausgewertet["zeilen"].items():
        assert len(z["lauf_ids"]) == 30 and all(x.startswith("test-123#") for x in z["lauf_ids"])
        assert z["kennzahlen"]["kosten_schicht_db"]["n"] == 30
    assert ausgewertet["zeilen"]["ist"]["diff_db_zum_bezug"] is None
    assert ausgewertet["zeilen"]["s11"]["diff_db_zum_bezug"]["unten"] > 0
    assert ausgewertet["pruefung"]["bestanden"], ausgewertet["pruefung"]


def test_gepaarte_differenz_wie_von_hand(ausgewertet: dict) -> None:
    a = [Simulation(s, SPEZ[1][2]).run()["kosten"]["schicht_db"] - Simulation(s).run()["kosten"]["schicht_db"] for s in range(1, 31)]
    assert ausgewertet["zeilen"]["s11"]["diff_db_zum_bezug"]["mittel"] == pytest.approx(sum(a) / 30)


def test_falsches_szenario_faellt_durch(tmp_path: Path) -> None:
    ordner = laufordner(tmp_path / "lauf", SPEZ[:1] + [("s11", "x", Parameter(), "ist")])
    assert not ep.auswerten(ordner, SPEZ, n_ref=40)["pruefung"]["bestanden"]


def test_weniger_als_30_laeufe_werden_abgelehnt(tmp_path: Path) -> None:
    with pytest.raises((ValueError, AssertionError)):
        ep.auswerten(laufordner(tmp_path / "lauf", SPEZ, n=10), SPEZ, n_ref=40, n_rep=10)


def test_kippbedingungen_rechnen_kostenschwelle() -> None:
    def zeile(m: float) -> dict:
        return {"diff_db_zum_bezug": {"n": 30, "mittel": m, "halbbreite": 10.0, "unten": m - 10, "oben": m + 10},
                "lauf_ids": ["x#0"]}
    soll = {"zeilen": {"empfehlung": zeile(0), "ohne_s11": zeile(-3000), "ohne_puffer": zeile(-500), "pool6": zeile(+100)}}
    sens = {"zeilen": {f"{v}@{k}": zeile(50 if k == "lack_120" else 900) for k in ep.SENSITIVITAET for v in ("ist", "empfehlung")}}
    sens["zeilen"]["empfehlung@lack_120"] = zeile(5)
    k = ep.kippbedingungen(soll, sens)
    assert k["komponenten"]["ohne_s11"]["kostenschwelle"]["mittel"] == 900 + 3000
    assert k["komponenten"]["pool6"]["kostenschwelle"]["mittel"] == pytest.approx(720 - 100)
    assert k["sensitivitaet"]["lack_120"]["empfehlung_bleibt_besser"] is False and not k["empfehlung_robust"]


def test_k6_unvollstaendig_wird_gemeldet() -> None:
    leer = {"experimente": {n: {"zeilen": {}} for n in ("Massnahmenvergleich", "Personalvergleich", "Sollkonzept", "Sensitivitaet")}}
    with pytest.raises(ValueError, match="K6"):
        ep.k6_abdeckung(leer)
    assert replace(Parameter(), pool=7).pool == 7
