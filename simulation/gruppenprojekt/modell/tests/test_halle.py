"""Paket 6: Halle, Ansichten, Diagramme. Struktur und Geometrie, ohne AnyLogic."""
from __future__ import annotations

import math
from pathlib import Path

import pytest
from lxml import etree as E

from gruppenprojekt.modell import build_modell as bm
from gruppenprojekt.modell import halle
from gruppenprojekt.referenz.des import d


@pytest.fixture(scope="module")
def modell() -> E._ElementTree:
    return bm.build()


def test_halle_struktur_ohne_befund(modell: E._ElementTree) -> None:
    assert halle.pruefe_halle(modell) == []
    assert bm.structure(modell) == []


def test_alle_k4_diagramme_lesen_nur_zustaende(modell: E._ElementTree) -> None:
    main = modell.xpath("//ActiveObjectClass[Name='Main']")[0]
    ausdruecke = [x.text or "" for x in main.xpath(".//TimePlot//Expression2 | .//BarChart/DataItem/Expression")]
    assert len(ausdruecke) >= 7
    for a in ausdruecke:  # keine Zuweisungen oder Aufrufe mit Seiteneffekt
        assert "=" not in a.replace("==", "").replace("<=", "").replace(">=", ""), a
        assert not any(w in a for w in ("remove(", "add(", "inject(", "jumpTo(", "moveTo")), a


def test_schienen_rechtwinklig_und_verbunden() -> None:
    for k in d.SKUS:
        for s in d.ROUTEN[k]:
            pts = halle.schiene(s, k)
            assert pts[0] == halle.ausgang(s)
            z = halle.ziel(s, k)
            assert pts[-1] == (halle.queue_entry(z) if z else halle.p(*halle.FWL_REL[k]))
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                assert x0 == x1 or y0 == y1, (s, k, pts)


def test_kamera_blickt_auf_ziel() -> None:
    for _k, ziel_rel, abstand, hoehe, von in halle.KAMERAS.values():
        w = halle.kamera_winkel(ziel_rel, abstand, hoehe, von)
        zx, zy = halle.p(*ziel_rel)
        # Konvention Job Shop: RotationZ = atan2(Kamera − Ziel) − 180°, also Blick von der Kamera zum Ziel
        blick = math.radians(w["RotationZ"] + 180)
        assert math.isclose(w["X"] - zx, abstand * math.cos(blick), abs_tol=1e-6)
        assert math.isclose(w["Y"] - zy, abstand * math.sin(blick), abs_tol=1e-6)
        assert 0 < w["RotationX"] < 90


def test_menue_knoepfe_zeigen_auf_vorhandene_ansichten(modell: E._ElementTree) -> None:
    areas = {a.findtext("Name") for a in modell.xpath("//ActiveObjectClass[Name='Main']/Areas/Area")}
    klicks = [c.text for c in modell.xpath("//Group[Name='menue']//OnClickCode")]
    assert len(klicks) == 2 * len(halle.ANSICHTEN)
    for k in klicks:
        assert k.startswith("navigiere(") and k[len("navigiere("):-2] in areas, k


def test_begleitdateien_wie_ressourcen(tmp_path: Path, modell: E._ElementTree) -> None:
    halle.begleitdateien(tmp_path)
    assert sorted(p.name for p in (tmp_path / "3d").iterdir()) == sorted(f"{a}.dae" for a in halle.DAE)


def test_alter_bau_mit_replikationsfehler_wird_erkannt() -> None:
    """Gegenprobe: der erste Bau v015b (ReplicationCode als Text) kompilierte nicht und muss rot sein."""
    alt = Path(__file__).resolve().parents[1] / "build/v015b/lieferung/Fahrradmanufaktur.alp"
    if not alt.exists():
        pytest.skip("Bau v015b nicht vorhanden")
    befunde = halle.pruefe_halle(bm.parse(alt))
    assert any("ReplicationCode" in b for b in befunde)


STATIONEN_MIT_PUFFER = [s for s, st in d.STATIONEN.items() if st.menge]
GASSE_HALB = 11  # halbe Breite der Fahrgasse in px


def _rechtwinklig(pts: list[tuple[float, float]]) -> bool:
    return all(x0 == x1 or y0 == y1 for (x0, y0), (x1, y1) in zip(pts, pts[1:]))


def _hindernisse() -> dict[str, tuple[float, float, float, float]]:
    """Tische, Lackierkabinen und Puffer als Rechtecke (x0, y0, x1, y1), absolut."""
    h: dict[str, tuple[float, float, float, float]] = {}
    for s in d.STATIONEN:
        x, y = halle.p(*halle.REL[s])
        h[f"tisch {s}"] = (x - 30, y - 22, x + 100, y + 22) if s == "S11" else (x - 30, y - 12, x + 40, y + 12)
    for s in STATIONEN_MIT_PUFFER:
        px, py = halle.puffer(s)
        h[f"puffer {s}"] = (px - 20, py + 8, px + 20, py + 18)
    return h


def _beruehrt(a: tuple[float, float], e: tuple[float, float], r: tuple[float, float, float, float]) -> bool:
    x0, x1 = sorted((a[0], e[0]))
    y0, y1 = sorted((a[1], e[1]))
    return x0 - GASSE_HALB < r[2] and x1 + GASSE_HALB > r[0] and y0 - GASSE_HALB < r[3] and y1 + GASSE_HALB > r[1]


def test_staplerwege_verbunden_und_rechtwinklig() -> None:
    park, lade = halle.p(*halle.PARK_REL), halle.p(*halle.LADE_REL)
    hin = halle.stapler_hin()
    assert hin[0] == park and hin[-1] == lade and _rechtwinklig(hin)
    for s in STATIONEN_MIT_PUFFER:
        zu, zurueck = halle.stapler_zu(s), halle.stapler_zurueck(s)
        assert zu[0] == lade and zu[-1] == halle.stapler_halt(s) and _rechtwinklig(zu), s
        assert zurueck[0] == zu[-1] and zurueck[-1] == park and _rechtwinklig(zurueck), s


def test_staplerwege_fahren_nicht_durch_linien() -> None:
    """Keine Fahrgasse berührt Tische, Kabinen oder Puffer. Schienen werden nur rechtwinklig gekreuzt."""
    wege = [halle.stapler_hin()] + [w for s in STATIONEN_MIT_PUFFER for w in (halle.stapler_zu(s), halle.stapler_zurueck(s))]
    for weg in wege:
        for a, e in zip(weg, weg[1:]):
            for name, r in _hindernisse().items():
                assert not _beruehrt(a, e, r), (name, a, e)
            for s in d.STATIONEN:
                for k in d.SKUS:
                    if s not in d.ROUTEN[k]:
                        continue
                    sch = halle.schiene(s, k)
                    for ra, re in zip(sch, sch[1:]):
                        gasse_waagrecht, schiene_waagrecht = a[1] == e[1], ra[1] == re[1]
                        if gasse_waagrecht == schiene_waagrecht:  # parallel: dürfen sich nicht überdecken
                            assert not _beruehrt(a, e, (min(ra[0], re[0]), min(ra[1], re[1]),
                                                        max(ra[0], re[0]), max(ra[1], re[1]))), (s, k, a, e)


def test_stapler_dreht_in_fahrtrichtung(modell: E._ElementTree) -> None:
    pres = modell.xpath("//ActiveObjectClass[Name='Nachschubauftrag']/Presentation/Level/Presentation")[0]
    g = pres.xpath("Group[Name='staplerFahrt']")[0]
    assert "staplerWinkel" in g.findtext("RotationCode") and "staplerVersatz" in g.findtext("XCode")
    assert {c.findtext("Name") for c in g.find("Presentation")} >= {"stapler2d", "stapler3d", "ladung3d"}
