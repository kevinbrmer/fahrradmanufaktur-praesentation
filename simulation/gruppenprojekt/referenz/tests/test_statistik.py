from __future__ import annotations

import pytest

from gruppenprojekt.referenz import auswertung as a


def test_intervall_nur_ab_30_und_student_t() -> None:
    with pytest.raises(ValueError):
        a.intervall([1.0] * 29)
    x = [float(i) for i in range(1, 31)]
    e = a.intervall(x)
    assert e["n"] == 30
    assert e["mittel"] == 15.5
    # Stichprobenvarianz 77,5. t_0,975;29 = 2,045229642
    assert e["halbbreite"] == pytest.approx(2.045229642 * (77.5 / 30) ** 0.5, rel=1e-8)
    assert e["unten"] == pytest.approx(15.5 - e["halbbreite"])
    assert e["oben"] == pytest.approx(15.5 + e["halbbreite"])


def test_kontrollwerte_innerhalb_zwei_prozent() -> None:
    e = a.replizieren(400)
    for sku, soll in {"city": 21.7, "mtb": 20.9, "ebike": 15.0}.items():
        assert e["produziert"][sku]["mittel"] == pytest.approx(soll, rel=0.02)
        assert e["produziert"][sku]["n"] == 400
    assert e["auslastung_station"]["S11"]["mittel"] > 0.95
