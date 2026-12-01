"""Die Beschreibungen der Prozessbausteine kommen aus notizen.py (Modell-v016)."""
from __future__ import annotations

from lxml import etree as E

from gruppenprojekt.modell import build_modell as bm
from gruppenprojekt.modell import notizen


def bausteine(baum: E._ElementTree) -> dict[str, str]:
    return {e.findtext("Name"): e.findtext("Description") or ""
            for e in baum.xpath("//ActiveObjectClass[Name='Main']/EmbeddedObjects/EmbeddedObject")}


def test_jeder_baustein_traegt_seine_notiz() -> None:
    ist = bausteine(bm.build())
    soll = notizen.alle_notizen()
    assert set(soll) <= set(ist), set(soll) - set(ist)
    abweichend = [n for n, t in soll.items() if ist[n] != t]
    assert not abweichend, abweichend


def test_notizen_format() -> None:
    for name, text in notizen.alle_notizen().items():
        zeilen = text.split("\n")
        assert zeilen[-1].startswith(("Danach: ", "Genutzt von ")), name
        assert all(z.startswith("- ") for z in zeilen[1:-1]), name
        assert "→" not in text and "->" not in text, name
