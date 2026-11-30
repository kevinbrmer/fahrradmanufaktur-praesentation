"""Prüft die Festlegungen der Gruppe für S3, S6 und S10 (Annahmen A1, A2)."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

import daten as d
import verteilungen as v


def test_muster_der_datenblatt_dreiecke() -> None:
    """A1 stützt sich darauf, dass sechs von sieben Linienstationen dem Muster folgen."""
    folgen = v.stationen_im_muster(toleranz=0.01)
    assert folgen == ["S1", "S2", "S4", "S5", "S7", "S9"]


@pytest.mark.parametrize(("station", "mittel"), [("S3", 6.0), ("S6", 8.0)])
def test_s3_s6_dreieck_trifft_vorgegebenen_mittelwert(station: str, mittel: float) -> None:
    z = v.FESTLEGUNG[station]
    assert isinstance(z, d.Dreieck)
    assert z.mittel == pytest.approx(mittel, abs=1e-9)


def test_s3_s6_konkrete_werte() -> None:
    assert v.FESTLEGUNG["S3"] == d.Dreieck(4.8, 5.7, 7.5)
    assert v.FESTLEGUNG["S6"] == d.Dreieck(6.4, 7.6, 10.0)
    assert v.FESTLEGUNG["S3"].anylogic() == "triangular(4.8, 7.5, 5.7)"  # type: ignore[union-attr]


def test_alternativen_s3_s6_haben_alle_denselben_mittelwert() -> None:
    for station, mittel in (("S3", 6.0), ("S6", 8.0)):
        for name, alt in v.alternativen(station).items():
            assert alt.mittel == pytest.approx(mittel), name


def test_alternativen_streuung_geordnet() -> None:
    """konstant < Dreieck < gleichverteilt < Erlang-2 < exponentiell (Variationskoeffizient)."""
    alt = v.alternativen("S3")
    vk = [alt[n].vk for n in ("konstant", "dreieck", "gleichverteilt", "erlang2", "exponentiell")]
    assert vk == sorted(vk)
    assert alt["konstant"].vk == 0
    assert alt["exponentiell"].vk == pytest.approx(1.0)


def test_alternativen_anylogic_ausdruecke() -> None:
    alt = v.alternativen("S6")
    assert alt["konstant"].anylogic == "8.0"
    assert alt["gleichverteilt"].anylogic == "uniform(6.4, 9.6)"
    assert alt["exponentiell"].anylogic == "exponential(0.125)"
    # AnyLogic-Hilfe: erlang(beta, m), beta ist Skala (Mittel je Phase) → Mittel = m × beta
    assert alt["erlang2"].anylogic == "erlang(4.0, 2)"


# --- S10 ----------------------------------------------------------------------------------

def test_s10_festlegung_trifft_messmittel() -> None:
    s10 = v.S10
    assert s10.mittel == pytest.approx(19.03, rel=0.01)
    assert s10.std == pytest.approx(2.91, rel=0.10)


def test_s10_festlegung_entspricht_gespeicherter_anpassung() -> None:
    erg = json.loads((Path(v.__file__).parent / "ergebnisse" / "s10_anpassung.json").read_text(encoding="utf-8"))
    gamma = next(k for k in erg["kandidaten"] if k["schluessel"] == "gamma_versch")
    alpha, minimum, beta = gamma["parameter"]  # scipy-Reihenfolge: Form, loc, Skala
    assert (v.S10.alpha, v.S10.beta, v.S10.minimum) == pytest.approx((alpha, beta, minimum), abs=5e-5)
    assert v.S10.anylogic == "gamma(3.5213, 1.5019, 13.7413)"


def test_s10_gewaehlte_verteilung_besteht_alle_tests_auf_5_prozent() -> None:
    erg = json.loads((Path(v.__file__).parent / "ergebnisse" / "s10_anpassung.json").read_text(encoding="utf-8"))
    gamma = next(k for k in erg["kandidaten"] if k["schluessel"] == "gamma_versch")
    assert gamma["ks_p_bootstrap"] > 0.05
    assert gamma["ad_p_bootstrap"] > 0.05
    assert gamma["chi2_p"] > 0.05


def test_s10_anylogic_parameter_erzeugen_dieselbe_verteilung() -> None:
    """Zieht nach der AnyLogic-Definition (Hilfe) aus dem AnyLogic-Ausdruck und vergleicht."""
    rng = np.random.default_rng(1)
    zug = v.ziehe_wie_anylogic(v.S10.anylogic, 200_000, rng)
    assert zug.mean() == pytest.approx(v.S10.mittel, rel=0.005)
    assert zug.std() == pytest.approx(v.S10.std, rel=0.02)
    assert zug.min() >= v.S10.minimum - 1e-9


def test_s10_unterer_rand_plausibel() -> None:
    """Untergrenze unter dem kleinsten Messwert, aber deutlich über null."""
    assert 10.0 < v.S10.minimum < min(d.S10_MESSREIHE)


def test_ziehe_wie_anylogic_lognormal_mu_ist_log_der_skala() -> None:
    rng = np.random.default_rng(2)
    zug = v.ziehe_wie_anylogic("lognormal(2.0, 0.1, 5.0)", 200_000, rng)
    assert zug.mean() == pytest.approx(5.0 + math.exp(2.0 + 0.005), rel=0.003)
