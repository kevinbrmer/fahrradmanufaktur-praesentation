"""Prüft daten.py gegen das Datenblatt (DB) und die Aufgabenstellung (AUF).

Jeder Sollwert ist von Hand aus den Quell-PDFs abgeschrieben, nicht aus daten.py abgeleitet.
"""
from __future__ import annotations

import math

import pytest

import daten as d


# --- Bearbeitungszeiten (DB Folie 2) -------------------------------------------------------

DREIECKE_LAUT_DATENBLATT: dict[str, tuple[float, float, float]] = {
    "S1": (6.4, 7.6, 10.0),
    "S2": (5.6, 6.7, 8.7),
    "S4": (7.2, 8.6, 11.2),
    "S5": (6.4, 7.6, 10.0),
    "S7": (8.8, 10.5, 13.7),
    "S8": (8.4, 10.8, 16.8),
    "S9": (7.2, 8.6, 11.2),
}
MITTEL_LAUT_HANDRECHNUNG: dict[str, float] = {
    "S1": 8.0, "S2": 7.0, "S4": 9.0, "S5": 8.0, "S7": 11.0, "S8": 12.0, "S9": 9.0,
}


@pytest.mark.parametrize("station", sorted(DREIECKE_LAUT_DATENBLATT))
def test_dreieck_je_station_wie_datenblatt(station: str) -> None:
    z = d.STATIONEN[station].zeit
    assert isinstance(z, d.Dreieck)
    assert (z.minimum, z.modus, z.maximum) == DREIECKE_LAUT_DATENBLATT[station]
    assert z.mittel == pytest.approx(MITTEL_LAUT_HANDRECHNUNG[station])


def test_lackzeit_je_sku() -> None:
    soll = {"city": (8.1, 9.0, 9.9), "mtb": (10.8, 12.0, 13.2), "ebike": (13.5, 15.0, 16.5)}
    for sku, (a, m, b) in soll.items():
        z = d.LACKZEIT[sku]
        assert (z.minimum, z.modus, z.maximum) == (a, m, b)
    assert d.LACKZEIT["city"].mittel == pytest.approx(9.0)
    assert d.LACKZEIT["mtb"].mittel == pytest.approx(12.0)
    assert d.LACKZEIT["ebike"].mittel == pytest.approx(15.0)


def test_anylogic_dreieck_parameterreihenfolge_min_max_modus() -> None:
    # AnyLogic: triangular(min, max, mode). Vertauschen ist der häufigste Fehler.
    assert d.STATIONEN["S8"].zeit.anylogic() == "triangular(8.4, 16.8, 10.8)"  # type: ignore[union-attr]


def test_dreieck_lehnt_ungueltige_reihenfolge_ab() -> None:
    with pytest.raises(ValueError):
        d.Dreieck(10.0, 7.6, 6.4)


def test_s3_s6_s10_haben_keine_vorgegebene_verteilung() -> None:
    assert d.STATIONEN["S3"].zeit is None and d.STATIONEN["S3"].mittel_vorgabe == 6.0
    assert d.STATIONEN["S6"].zeit is None and d.STATIONEN["S6"].mittel_vorgabe == 8.0
    assert d.STATIONEN["S10"].zeit is None and d.STATIONEN["S10"].mittel_vorgabe is None


# --- Routen, Wege, Material (DB Folien 1 und 2) --------------------------------------------

def test_routen() -> None:
    assert d.ROUTEN == {
        "city": ("S1", "S2", "S11", "S3"),
        "mtb": ("S4", "S5", "S11", "S6"),
        "ebike": ("S7", "S8", "S11", "S9", "S10"),
    }


def test_wegezeiten() -> None:
    soll = {"S1": 2, "S2": 5, "S3": 1, "S4": 2, "S5": 5, "S6": 1,
            "S7": 2, "S8": 5, "S9": 2, "S10": 2, "S11": 5}
    assert {s: d.STATIONEN[s].wegezeit for s in soll} == soll


def test_material_je_station() -> None:
    for i in range(1, 10):
        st = d.STATIONEN[f"S{i}"]
        assert (st.material, st.menge) == (f"M{i}", 1)
    assert (d.STATIONEN["S10"].material, d.STATIONEN["S10"].menge) == ("M10", 15)
    assert d.STATIONEN["S11"].material is None and d.STATIONEN["S11"].menge == 0


def test_materialpreise() -> None:
    assert d.MATERIALPREIS == {
        "M1": 120, "M2": 180, "M3": 90, "M4": 150, "M5": 220,
        "M6": 140, "M7": 180, "M8": 400, "M9": 500, "M10": 3,
    }


@pytest.mark.parametrize(("sku", "soll"), [("city", 390), ("mtb", 510), ("ebike", 1125)])
def test_materialkosten_je_fahrrad(sku: str, soll: float) -> None:
    assert d.materialkosten(sku) == pytest.approx(soll)


# --- Rahmen der Aufgabe (AUF 2, DB 4, DB 5) ------------------------------------------------

def test_rahmenwerte() -> None:
    assert d.SCHICHT_MIN == 720
    assert d.WIP_LIMIT == 3
    assert d.POOL == 6
    assert d.PUFFER_ZYKLEN == 5
    assert d.BESTELLPUNKT_ZYKLEN == 2
    assert d.STAPLER_AUFTRAG_MIN == 17
    assert d.ABSATZGRENZE == 30
    assert d.PREIS == {"city": 800, "mtb": 1200, "ebike": 2000}
    assert d.ERWARTUNG_FIFO == {"city": 21.7, "mtb": 20.9, "ebike": 15.0}
    assert d.PERSONAL_EUR_H == 60 and d.MASCHINE_EUR_H == 30
    assert d.LOGISTIK_EUR_AUFTRAG == 20 and d.GEMEINKOSTENFAKTOR == 1.2


def test_personalkosten_ist() -> None:
    assert d.personalkosten(6) == pytest.approx(4320.0)


def test_massnahmenkosten() -> None:
    assert d.MASSNAHMEN_EUR == {
        "zusatzperson": 900, "zweiter_arbeitsplatz": 4500, "zweite_kabine": 9000,
        "zweiter_stapler": 2500, "puffer_10": 1200, "wip": 0, "priorisierung": 0,
    }
    assert d.ZUSATZPERSON_FAKTOR == pytest.approx(0.7)


# --- Rechenbeispiel der Aufgabe (AUF 3) ----------------------------------------------------

def test_rechenbeispiel_citybike_486_und_314() -> None:
    zeit = d.mittlere_bearbeitungszeit("city", s3_mittel=6.0, s6_mittel=8.0, s10_mittel=19.03)
    assert zeit == pytest.approx(30.0)
    assert d.herstellkosten("city", zeit) == pytest.approx(486.0)
    assert d.PREIS["city"] - d.herstellkosten("city", zeit) == pytest.approx(314.0)


def test_herstellkosten_mtb_und_ebike_handrechnung() -> None:
    # MTB: 9 + 8 + 12 + 8 = 37 min, (510 + 18,5) × 1,2 = 634,20
    t_mtb = d.mittlere_bearbeitungszeit("mtb", s3_mittel=6.0, s6_mittel=8.0, s10_mittel=19.03)
    assert t_mtb == pytest.approx(37.0)
    assert d.herstellkosten("mtb", t_mtb) == pytest.approx(634.20)
    # E-Bike: 11 + 12 + 15 + 9 + 19,03 = 66,03 min, (1125 + 33,015) × 1,2 = 1389,618
    t_e = d.mittlere_bearbeitungszeit("ebike", s3_mittel=6.0, s6_mittel=8.0, s10_mittel=19.03)
    assert t_e == pytest.approx(66.03)
    assert d.herstellkosten("ebike", t_e) == pytest.approx(1389.618)


# --- Messreihe S10 (DB Folie 7) ------------------------------------------------------------

def test_messreihe_s10() -> None:
    m = d.S10_MESSREIHE
    assert len(m) == 50
    # Stichproben aus jeder Zeile der Tabelle, Positionen 1, 9, 16, 28, 50
    assert (m[0], m[8], m[15], m[27], m[49]) == (15.0, 28.2, 27.7, 26.6, 17.2)
    assert sum(m) == pytest.approx(951.5)
    assert min(m) == 14.7 and max(m) == 28.2
    assert math.isclose(sum(m) / 50, 19.03)
