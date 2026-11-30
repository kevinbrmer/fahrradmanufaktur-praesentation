"""Prüfer der laufenden Auslastung: erkennt die alte Buchung (ganze Dauer beim Start) und fehlende Plätze."""
from __future__ import annotations

from gruppenprojekt.modell.pruefe_live_auslastung import plaetze, pruefe

KAP = plaetze(None)


def z(t: float, art: str, s: str, rad: str = "1", wert: str = "") -> dict[str, str]:
    return {"zeit": str(t), "art": art, "rad": rad, "station": s, "dauer": wert}


def test_richtige_laufende_auslastung_besteht() -> None:
    # Start bei 0, Dauer 10: bei Minute 4 sind 4 von 4 Minuten belegt, nach Ende bei 10 → 10/10
    zeilen = [z(0, "start", "S1"), z(0, "live", "S1", wert="0"), z(4, "start", "S2", "2"), z(4, "live", "S2", "2", "0"),
              z(10, "ende", "S1"), z(10, "live", "S1", wert="1.0")]
    assert pruefe(zeilen, KAP).fehler == []


def test_alte_buchung_beim_start_faellt_durch() -> None:
    # alte Rechnung: Dauer 10 sofort gebucht, bei Minute 2 also 10/2 = 500 %
    zeilen = [z(0, "start", "S1"), z(2, "start", "S1", "2"), z(2, "live", "S1", "2", "5.0")]
    b = pruefe(zeilen, KAP)
    assert any("über 100 %" in f for f in b.fehler)


def test_fehlende_plaetze_im_nenner_fallen_durch() -> None:
    kap = KAP | {"S11": 2}
    # zwei Kabinen 0–10 belegt: richtig 20 / (2 × 10) = 1,0; ohne Platzzahl 2,0
    zeilen = [z(0, "start", "S11", "1"), z(0, "start", "S11", "2"), z(10, "ende", "S11", "1"), z(10, "ende", "S11", "2"),
              z(10, "live", "S11", wert="2.0")]
    assert pruefe(zeilen, kap).fehler
    zeilen[-1] = z(10, "live", "S11", wert="1.0")
    assert pruefe(zeilen, kap).fehler == []


def test_ohne_messpunkte_kein_erfolg() -> None:
    assert pruefe([z(0, "start", "S1")], KAP).fehler == ["keine live-Zeilen im Protokoll"]
