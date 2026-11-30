"""Paket 6: Fabrikhalle 2D/3D, Ansichten mit Navigation und Diagramme nach K4.

Nur Darstellung. Die Fachlogik bleibt unverändert: Fahrräder und Stapler werden nur mit `jumpTo` (kein Ereignis) versetzt.
Die Fahrt auf Schiene bzw. Fahrgasse ist ein reiner Form-Versatz aus der Zeit (`fahrtVersatz`, `staplerVersatz`), die
Dauer bleibt die Vorgabe der Aufgabenstellung, unabhängig von der gezeichneten Weglänge. Diagramme lesen nur Zustände.
Abnahme: Ereignisprotokoll und Kennzahlen je Startwert identisch zum Modell ohne Halle.

Koordinaten der Halle stehen nur hier (Python) und werden als Java-Felder ins Modell geschrieben.
"""
from __future__ import annotations

import copy
import shutil
from pathlib import Path

from lxml import etree as E

from gruppenprojekt.modell import build_modell as bm
from gruppenprojekt.referenz.des import d

# ---------------------------------------------------------------------------- Vorlagen und Reihenfolgen
UI3D: Path = next(bm.PLUGINS.glob("com.anylogic.ui_*")) / "resources/3d"
JOBSHOP: Path = bm.JOBSHOP
DAE: dict[str, tuple[str, str]] = {  # Datei: (AxisOrder, Rotation) wie in der Mehrheit der Herstellerbeispiele
    "bicycle": ("XYZ_AXIS_ORDER", "0.0"), "worker": ("YZX_AXIS_ORDER", "0.0"), "forklift": ("YZX_AXIS_ORDER", "0.0"),
    "pallet": ("YZX_AXIS_ORDER", "0.0"), "box_closed": ("XYZ_AXIS_ORDER", "0.0"), "table_2": ("XYZ_AXIS_ORDER", "0.0"),
}

# Tag-Reihenfolgen aus allen Herstellerbeispielen abgeleitet (AnyLogic liest Elemente positionsabhängig)
ORDNUNG: dict[str, list[str]] = {
    "Rectangle": ["Id", "Name", "Description", "ExcludeFromBuild", "X", "Y", "Label", "PublicFlag", "PresentationFlag",
                  "ShowLabel", "Lock", "DrawMode", "XCode", "YCode", "VisibleCode", "ReplicationCode", "OnClickCode",
                  "EmbeddedIcon", "Z", "ZCode", "ZHeight", "ZHeightCode", "LineWidth", "LineWidthCode", "LineColor",
                  "LineColorCode", "LineMaterial", "LineStyle", "Width", "Height", "WidthCode", "HeightCode", "Rotation",
                  "FillColor", "FillColorCode", "FillMaterial"],
    "Text": ["Id", "Name", "ExcludeFromBuild", "Description", "X", "Y", "Label", "PublicFlag", "PresentationFlag",
             "ShowLabel", "Lock", "DrawMode", "XCode", "YCode", "VisibleCode", "ReplicationCode", "OnClickCode",
             "EmbeddedIcon", "Z", "ZCode", "Rotation", "RotationCode", "Color", "ColorCode", "Text", "TextCode", "Font",
             "Alignment"],
    "Figure3D": ["Id", "Name", "ExcludeFromBuild", "X", "Y", "Label", "PublicFlag", "PresentationFlag", "ShowLabel",
                 "Lock", "DrawMode", "Z", "ResourceReference", "ColorTable", "AutoScale", "Scale", "Rotation",
                 "AxisOrder", "SelectedAnimationPose", "AnimationPose", "ApplyShading", "InternalLighting",
                 "IgnoreSceneLights", "XCode", "YCode", "ZCode", "VisibleCode", "SelectedAnimationPoseCode",
                 "ReplicationCode", "ScaleCode", "UsdIgnoreGeneratedObject"],
    "Oval": ["Id", "Name", "ExcludeFromBuild", "X", "Y", "Label", "PublicFlag", "PresentationFlag", "ShowLabel",
             "DrawMode", "XCode", "YCode", "VisibleCode", "OnClickCode", "ReplicationCode", "EmbeddedIcon", "Z", "ZCode",
             "ZHeight", "ZHeightCode", "LineWidth", "LineWidthCode", "LineColor", "LineColorCode", "LineMaterial",
             "LineStyle", "Circle", "RadiusX", "RadiusXCode", "RadiusY", "RadiusYCode", "Rotation", "FillColor",
             "FillColorCode", "FillMaterial"],
    "Line": ["Id", "Name", "ExcludeFromBuild", "X", "Y", "Label", "PublicFlag", "PresentationFlag", "ShowLabel", "Lock",
             "DrawMode", "XCode", "YCode", "VisibleCode", "ReplicationCode", "OnClickCode", "EmbeddedIcon", "Z", "ZCode",
             "ZHeight", "ZHeightCode", "LineWidth", "LineWidthCode", "LineColor", "LineColorCode", "LineMaterial",
             "LineStyle", "LineStyleCode", "BeginArrowSize", "BeginArrowStyle", "EndArrowSize", "EndArrowStyle",
             "RotationCode", "Dx", "DxCode", "Dy", "DyCode", "Dz", "DzCode"],
    "Group": ["Id", "Name", "ExcludeFromBuild", "X", "Y", "Label", "PublicFlag", "PresentationFlag", "ShowLabel",
              "Lock", "DrawMode", "XCode", "YCode", "VisibleCode", "ReplicationCode", "OnClickCode", "EmbeddedIcon", "Z",
              "ZCode", "OnDrawCode", "Rotation", "RotationCode", "RotationXCode", "RotationYCode", "ScaleXCode",
              "ScaleYCode", "ScaleZCode", "Presentation"],
}


def setze(el: E._Element, tag: str, wert: str, cdata: bool = False) -> None:
    """Kindelement setzen oder an der von AnyLogic erwarteten Stelle einfügen."""
    alt = el.find(tag)
    if alt is None:
        alt = E.Element(tag)
        folge = ORDNUNG[el.tag]
        nachher = folge[folge.index(tag) + 1:]
        ziel = next((c for c in el if c.tag in nachher), None)
        if ziel is None:
            el.append(alt)
        else:
            ziel.addprevious(alt)
    if tag == "ReplicationCode":  # einziges Code-Feld in der Form <ReplicationCode Class="CodeValue"><Code>…
        alt.set("Class", "CodeValue")
        E.SubElement(alt, "Code").text = E.CDATA(wert)
        return
    alt.text = E.CDATA(wert) if cdata else wert


def farbe(hex_: str, alpha: int = 255) -> str:
    """#RRGGBB → vorzeichenbehaftete ARGB-Ganzzahl wie in AnyLogic-Dateien."""
    v = (alpha << 24) | int(hex_.lstrip("#"), 16)
    return str(v - (1 << 32) if v >= 1 << 31 else v)


def jfarbe(hex_: str) -> str:
    return f"new java.awt.Color(0x{hex_.lstrip('#')})"


SKU_FARBE: dict[str, str] = {"city": "#2E9E4F", "mtb": "#9C5A2B", "ebike": "#2F6FD0"}
LACK_FARBE: str = "#6D28D9"
LINIE_STATION: dict[str, str] = {s: k for k, route in d.ROUTEN.items() for s in route if s != "S11"}

# ---------------------------------------------------------------------------- Layout der Halle (Pixel, 10 px = 1 m)
HX: float = 0.0
HY: float = 1250.0           # Ursprung der Halle unterhalb des Flussdiagramms
REL: dict[str, tuple[float, float]] = {  # Anordnung wie im Beispiellayout der Aufgabenstellung (Anhang, Abb. 1)
    "S1": (220, 200), "S2": (440, 200), "S3": (1040, 200),
    "S4": (220, 380), "S5": (440, 380), "S6": (1040, 380),
    "S7": (220, 560), "S8": (440, 560), "S9": (1040, 560), "S10": (1200, 560),
    "S11": (760, 770),
}
SAMMEL_X: dict[str, float] = {"S2": 630, "S5": 615, "S8": 600}     # senkrechte Schienen hinunter zur Lackiererei
VERTEIL_X: dict[str, float] = {"S3": 885, "S6": 900, "S9": 915}    # senkrechte Schienen hinauf zu den Linien
FWL_REL: dict[str, tuple[float, float]] = {"city": (1320, 200), "mtb": (1320, 380), "ebike": (1320, 560)}
PARK_REL: tuple[float, float] = (340, 905)
PAUSE_REL: tuple[float, float] = (1190, 840)
# Fahrgassen des Staplers (nur Animation, die Fahr- und Umschlagzeiten kommen aus DB Folie 3)
LADE_REL: tuple[float, float] = (160, 800)     # Ladestelle vor den Regalen des Zentrallagers
GASSE_SUED_Y: float = 800                      # Parkplatz ↔ Ladestelle ↔ Westgasse
GASSE_WEST_X: float = 54                       # am Westrand, kreuzt keine Schiene
GASSE_OST_X: float = 1270                      # zwischen den Linienenden und dem Fertigwarenlager
GASSE_LINIE_Y: dict[float, float] = {200: 115, 380: 290, 560: 470}  # Gasse oberhalb der Puffer je Linie
GASSE_BREITE: float = 22
QUEUE_SLOTS: int = 8    # Warteplätze je Reihe, weitere Fahrräder in Reihen dahinter


def p(rx: float, ry: float) -> tuple[float, float]:
    return HX + rx, HY + ry


def slots(s: str) -> list[tuple[float, float]]:
    x, y = p(*REL[s])
    return [(x, y), (x + 70, y)] if s == "S11" else [(x - 8, y), (x + 14, y)]


def queue_entry(s: str) -> tuple[float, float]:
    x, y = p(*REL[s])
    return (x - 55, y) if s == "S11" else (x - 45, y)


def puffer(s: str) -> tuple[float, float]:
    x, y = p(*REL[s])
    return x, y - 62


def ausgang(s: str) -> tuple[float, float]:
    x, y = p(*REL[s])
    return (x + 105, y) if s == "S11" else (x + 35, y)


def schiene(s: str, sku: str) -> list[tuple[float, float]]:
    """Schienenverlauf von Station s zur nächsten Station bzw. ins Fertigwarenlager (rechtwinklig wie die Vorlage)."""
    a = ausgang(s)
    z = ziel(s, sku)
    e = queue_entry(z) if z else p(*FWL_REL[sku])
    if s in SAMMEL_X:                     # Linie → Lackiererei
        c = HX + SAMMEL_X[s]
        return [a, (c, a[1]), (c, e[1]), e]
    if s == "S11":                        # Lackiererei → zweiter Linienteil
        c = HX + VERTEIL_X[z]
        return [a, (c, a[1]), (c, e[1]), e]
    return [a, e]


def _ohne_doppel(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    return [q for i, q in enumerate(pts) if i == 0 or q != pts[i - 1]]


def stapler_halt(s: str) -> tuple[float, float]:
    """Haltepunkt in der Gasse direkt oberhalb des Puffers von Station s."""
    return puffer(s)[0], HY + GASSE_LINIE_Y[REL[s][1]]


def stapler_hin() -> list[tuple[float, float]]:
    """Parkplatz → Ladestelle am Zentrallager."""
    park = p(*PARK_REL)
    return [park, (park[0], HY + GASSE_SUED_Y), p(*LADE_REL)]


def stapler_zu(s: str) -> list[tuple[float, float]]:
    """Ladestelle → Westgasse → Gasse der Linie → Puffer. Östlich der Lackier-Schienen über Nord- und Ostgasse."""
    halt = stapler_halt(s)
    west = [p(*LADE_REL), p(GASSE_WEST_X, GASSE_SUED_Y)]
    if REL[s][0] < min(SAMMEL_X.values()):
        return _ohne_doppel(west + [(HX + GASSE_WEST_X, halt[1]), halt])
    nord = HY + min(GASSE_LINIE_Y.values())
    return _ohne_doppel(west + [(HX + GASSE_WEST_X, nord), (HX + GASSE_OST_X, nord), (HX + GASSE_OST_X, halt[1]), halt]
                        if halt[1] != nord else west + [(HX + GASSE_WEST_X, nord), halt])


def stapler_zurueck(s: str) -> list[tuple[float, float]]:
    """Puffer → denselben Weg zurück → Parkplatz."""
    park = p(*PARK_REL)
    return _ohne_doppel(list(reversed(stapler_zu(s))) + [(park[0], HY + GASSE_SUED_Y), park])


def ziel(s: str, sku: str) -> str | None:
    """Station nach s auf der Route des Typs (None = Fertigwarenlager)."""
    r = d.ROUTEN[sku]
    return r[r.index(s) + 1] if r.index(s) + 1 < len(r) else None


def java_code(fahrt: dict[str, float]) -> str:
    """Java-Teil der Halle. `fahrt`: Stapler-Fahrzeiten in Minuten, aus den Delay-Blöcken des Modells gelesen."""
    st = bm.STATIONEN
    fx = lambda xs: bm.java_liste([f"{x:g}" for x in xs])  # noqa: E731
    sl = [slots(s) for s in st]
    q = [queue_entry(s) for s in st]
    pu = [puffer(s) for s in st]
    # Schienen je (Station, Typ): Punkte absolut, leer = Typ fährt hier nicht
    pfade = [[schiene(s, k) if s in d.ROUTEN[k] else [] for k in d.SKUS] for s in st]
    pfad_x = ", ".join("{" + ", ".join(fx([q[0] for q in pf]) for pf in z) + "}" for z in pfade)
    pfad_y = ", ".join("{" + ", ".join(fx([q[1] for q in pf]) for pf in z) + "}" for z in pfade)
    mit_puffer = [d.STATIONEN[s].menge > 0 for s in st]
    zu = [stapler_zu(s) if m else [] for s, m in zip(st, mit_puffer)]
    zurueck = [stapler_zurueck(s) if m else [] for s, m in zip(st, mit_puffer)]
    return f"""
// ---------- Halle (nur Animation, keine Fachlogik) ----------
public static final double[][] SLOT_X = {{{", ".join(fx([a[0] for a in z]) for z in sl)}}};
public static final double[][] SLOT_Y = {{{", ".join(fx([a[1] for a in z]) for z in sl)}}};
public static final double[] Q_X = {fx([a[0] for a in q])}, Q_Y = {fx([a[1] for a in q])};
public static final double[] PUF_X = {fx([a[0] for a in pu])}, PUF_Y = {fx([a[1] for a in pu])};
public static final double[][][] PFAD_X = {{{pfad_x}}}, PFAD_Y = {{{pfad_y}}};

/** Punkt auf der Schiene: Anteil a in [0, 1] der Gesamtlänge, Achse 0 = x, 1 = y. */
public static double schienenpunkt(double[] px, double[] py, double a, int achse) {{
  double gesamt = 0;
  for (int i = 1; i < px.length; i++) gesamt += Math.hypot(px[i] - px[i - 1], py[i] - py[i - 1]);
  double rest = Math.max(0, Math.min(1, a)) * gesamt;
  for (int i = 1; i < px.length; i++) {{
    double l = Math.hypot(px[i] - px[i - 1], py[i] - py[i - 1]);
    if (rest <= l && l > 0) {{
      double q = rest / l;
      return achse == 0 ? px[i - 1] + q * (px[i] - px[i - 1]) : py[i - 1] + q * (py[i] - py[i - 1]);
    }}
    rest -= l;
  }}
  return achse == 0 ? px[px.length - 1] : py[py.length - 1];
}}

/** Versatz der Fahrrad-Form während der Fahrt. Der Agent selbst bleibt am Schienenanfang stehen, nur die Form bewegt sich. */
public static double fahrtVersatz(Fahrrad f, double jetzt, int achse) {{
  if (f.fahrtS < 0) return 0;
  double[] px = PFAD_X[f.fahrtS][f.sku], py = PFAD_Y[f.fahrtS][f.sku];
  double a = (jetzt - f.fahrtT0) / f.fahrtDauer;
  return schienenpunkt(px, py, a, achse) - (achse == 0 ? px[0] : py[0]);
}}
public static final double[] STAPLER_HIN_X = {fx([a[0] for a in stapler_hin()])}, STAPLER_HIN_Y = {fx([a[1] for a in stapler_hin()])};
public static final double[][] STAPLER_ZU_X = {{{", ".join(fx([a[0] for a in w]) for w in zu)}}};
public static final double[][] STAPLER_ZU_Y = {{{", ".join(fx([a[1] for a in w]) for w in zu)}}};
public static final double[][] STAPLER_ZURUECK_X = {{{", ".join(fx([a[0] for a in w]) for w in zurueck)}}};
public static final double[][] STAPLER_ZURUECK_Y = {{{", ".join(fx([a[1] for a in w]) for w in zurueck)}}};

/** Aktueller Fahrweg des Staplers: 1 Parkplatz → Zentrallager, 2 → Station, 3 → Parkplatz. */
public static double[] staplerWeg(Nachschubauftrag a, int achse) {{
  if (a.weg == 1) return achse == 0 ? STAPLER_HIN_X : STAPLER_HIN_Y;
  if (a.weg == 2) return achse == 0 ? STAPLER_ZU_X[a.station] : STAPLER_ZU_Y[a.station];
  return achse == 0 ? STAPLER_ZURUECK_X[a.station] : STAPLER_ZURUECK_Y[a.station];
}}

/** Versatz der Stapler-Form entlang der Fahrgasse, berechnet aus der Zeit. */
public static double staplerVersatz(Nachschubauftrag a, double jetzt, int achse) {{
  if (a.weg == 0) return 0;
  double[] px = staplerWeg(a, 0), py = staplerWeg(a, 1);
  return schienenpunkt(px, py, (jetzt - a.wegT0) / a.wegDauer, achse) - (achse == 0 ? px[0] : py[0]);
}}

/** Fahrtrichtung in Bogenmaß für die Drehung der Stapler-Form. */
public static double staplerWinkel(Nachschubauftrag a, double jetzt) {{
  if (a.weg == 0) return 0;
  double[] px = staplerWeg(a, 0), py = staplerWeg(a, 1);
  double t = Math.min(0.999, Math.max(0, (jetzt - a.wegT0) / a.wegDauer));
  return Math.atan2(schienenpunkt(px, py, t + 0.001, 1) - schienenpunkt(px, py, t, 1),
                    schienenpunkt(px, py, t + 0.001, 0) - schienenpunkt(px, py, t, 0));
}}

public static final double PARK_X = {p(*PARK_REL)[0]:g}, PARK_Y = {p(*PARK_REL)[1]:g};
public static final double PAUSE_X = {p(*PAUSE_REL)[0]:g}, PAUSE_Y = {p(*PAUSE_REL)[1]:g};
public static final double ANIM_ANTEIL = 0.98;  // Ankunft vor dem Logikereignis, nie gleichzeitig
public Fahrrad[][] platz = new Fahrrad[11][2];

/** Wartende Fahrräder vor der Station aufreihen (Reihenfolge der Logik). */
public void animSchlange(int s) {{
  java.util.ArrayList<Fahrrad> q = schlange[s];
  for (int i = 0; i < q.size(); i++) {{
    q.get(i).fahrtS = -1;
    q.get(i).jumpTo(Q_X[s] - 14 * (i % {QUEUE_SLOTS}), Q_Y[s] - 10 * (i / {QUEUE_SLOTS}));
  }}
}}

/** Bearbeitung beginnt: Fahrrad auf einen freien Platz, zugeteilte Personen daneben. */
public void animBearbeitung(Fahrrad f, int s) {{
  int pl = platz[s][0] == null ? 0 : 1;
  platz[s][pl] = f;
  f.fahrtS = -1;
  f.jumpTo(SLOT_X[s][pl], SLOT_Y[s][pl]);
  animSchlange(s);
}}

/** Schienenfahrt zur nächsten Station bzw. ins Fertigwarenlager, Dauer wie die Wegezeit. */
public void animFahrt(Fahrrad f, int s) {{
  for (int k = 0; k < 2; k++) if (platz[s][k] == f) platz[s][k] = null;
  f.jumpTo(PFAD_X[s][f.sku][0], PFAD_Y[s][f.sku][0]);
  f.fahrtS = s; f.fahrtT0 = time(); f.fahrtDauer = WEGEZEIT[s] * ANIM_ANTEIL;
}}

/** Stapler auf einen Fahrweg setzen. Dauer = Fahrzeit laut Datenblatt, die Weglänge ändert daran nichts. */
public void animStaplerWeg(Nachschubauftrag a, int weg, double minuten) {{
  a.faehrt = true; a.weg = weg;
  a.jumpTo(staplerWeg(a, 0)[0], staplerWeg(a, 1)[0]);
  a.wegT0 = time(); a.wegDauer = minuten * ANIM_ANTEIL;
}}
public void animStaplerLos(Nachschubauftrag a) {{ animStaplerWeg(a, 1, {fahrt["fahrtZumZentrallager"]!r}); }}
public void animStaplerZurStation(Nachschubauftrag a) {{ animStaplerWeg(a, 2, {fahrt["fahrtZurStation"]!r}); }}
public void animStaplerZurueck(Nachschubauftrag a) {{ animStaplerWeg(a, 3, {fahrt["rueckfahrtParkplatz"]!r}); }}

/** 3D-Kamera wechseln. */
public void kamera(com.anylogic.engine.presentation.Camera3D c) {{ kameraIn(getPresentationShape(), c); }}
private void kameraIn(com.anylogic.engine.presentation.ShapeGroup g, com.anylogic.engine.presentation.Camera3D c) {{
  for (Object o : g.getShapes()) {{
    if (o instanceof com.anylogic.engine.presentation.ShapeWindow3D) ((com.anylogic.engine.presentation.ShapeWindow3D) o).setCamera(c, true);
    else if (o instanceof com.anylogic.engine.presentation.ShapeGroup) kameraIn((com.anylogic.engine.presentation.ShapeGroup) o, c);
  }}
}}

public void navigiere(ViewArea v) {{ v.navigateTo(); menue.setPos(v.getX() + {MENUE_DX}, v.getY() + 4); }}

// ---------- Diagramme (K4), nur lesend ----------
public double durchlaufBisher(int k) {{ return fertigDurchlauf[k].isEmpty() ? 0 : mittel(fertigDurchlauf[k]); }}
/** Laufende Auslastung (N01): bisher geleistete Bearbeitungsminuten / (Plätze × vergangene Minuten), nie über 100 %. */
public double auslastungBisher(int s) {{
  double t = Math.min(time(), SCHICHT_MIN);
  if (t <= 0) return 0;
  double belegt = stationFertigMin[s] + inBearbeitung[s] * t - laufendStartSumme[s];  // laufende nur bis jetzt
  return belegt / (kapazitaet[s] * t);
}}
/** Kostenarten bis jetzt: Erlös, Herstellkosten, Personal, Logistik, Maßnahmen. Bei Minute 720 gleich der Schlussrechnung. */
public double[] kostenBisher() {{
  double e = 0, hk = 0;
  for (int k = 0; k < 3; k++) {{
    int n = Math.min(fertigBearbeitung[k].size(), ABSATZGRENZE);
    e += n * PREIS[k];
    for (int i = 0; i < n; i++) hk += (MATERIAL_EUR[k] * materialfaktor + fertigBearbeitung[k].get(i) * MASCHINE_EUR_H / 60) * GEMEINKOSTENFAKTOR;
  }}
  double t = Math.min(time(), SCHICHT_MIN);
  return new double[] {{e, hk, pool * PERSONAL_EUR_H * t / 60, auftraegeAbgeschlossen * LOGISTIK_EUR_AUFTRAG,
    massnahmenKosten(zusatzpersonen, zweiterArbeitsplatz, zweiteKabine, zweiterStapler, puffer10) * t / SCHICHT_MIN}};
}}
public double dbBisher() {{ double[] k = kostenBisher(); return k[0] - k[1] - k[2] - k[3] - k[4]; }}
public String abgleich(int k) {{
  int n = fertigBearbeitung[k].size();
  double soll = ERWARTUNG[k], abw = 100.0 * (n - soll) / soll;
  return String.format("%s: Modell %d · Datenblatt %.1f · Abweichung %+.1f %%", SKU_ANZEIGE[k], n, soll, abw);
}}
public static final double[] ERWARTUNG = {bm.java_liste([repr(d.ERWARTUNG_FIFO[k]) for k in d.SKUS])};
public static final String[] SKU_ANZEIGE = {bm.java_liste([bm.java_text(d.SKU_NAME[k]) for k in d.SKUS])};
"""


MENUE_DX: int = 830
ANSICHTEN: list[tuple[str, str, float, float, float, float]] = [  # Name, Knopf, X, Y, Breite, Höhe
    ("ansichtGesamt", "Gesamt", 0, 0, 1600, 1000),
    ("ansichtModul1", "M1 Fluss", 0, 0, 1600, 690),
    ("ansichtModul2", "M2 Logistik", 0, 660, 1600, 190),
    ("ansichtModul3", "M3 Ressourcen", 0, 820, 1600, 185),
    ("ansichtDiagramme", "Diagramme", 1700, 0, 1600, 1000),
    ("ansichtHalle", "Halle 2D", 0, 1210, 1600, 1010),
    ("ansicht3D", "Halle 3D", 1700, 1210, 1600, 1010),
]
KAMERAS: dict[str, tuple[str, tuple[float, float], float, float, float]] = {
    # Name: (Knopf, Ziel relativ zur Halle, Abstand waagrecht, Höhe, Blickwinkel von Süden in Grad)
    "kameraUebersicht": ("Übersicht", (800, 520), 1150, 900, 90),
    "kameraLinien": ("Linien", (650, 380), 520, 380, 100),
    "kameraLack": ("Lackiererei", (760, 770), 260, 200, 70),
    "kameraLogistik": ("Logistik", (250, 860), 330, 240, 120),
    "kameraLager": ("Fertigwarenlager", (1380, 380), 360, 260, 20),
}


# ---------------------------------------------------------------------------- Bausteine
class Bau:
    """Erzeugt Formen aus den geprüften Vorlagen (Convey, Job Shop, Linked Charts, Bus Routing)."""

    def __init__(self) -> None:
        conv = bm.parse(bm.CONVEY)
        job = bm.parse(JOBSHOP)
        self.rect = conv.xpath("//ActiveObjectClass[Name='Main']//Rectangle[Name='rectangle']")[0]
        self.text = conv.xpath("//ActiveObjectClass[Name='Main']//Text[Name='text1']")[0]
        self.oval = job.xpath("//ActiveObjectClass[Name='Main']//Oval")[0]
        self.line = job.xpath("//ActiveObjectClass[Name='Main']/Presentation/Level/Presentation/Line")[0]
        self.gruppe = job.xpath("//Presentation/Level/Presentation/Group[Name='groupMainMenu']")[0]
        self.area = job.xpath("//ActiveObjectClass[Name='Main']/Areas/Area")[0]
        self.window = job.xpath("//Control[@Type='Window3D']")[0]
        self.kamera = job.xpath("//Camera3D[Name='camera']")[0]
        self.timeplot = job.xpath("//TimePlot[Name='forkliftUtilizationByMinutes']")[0]
        self.barchart = bm.parse(bm.PALLET).xpath("//BarChart[ScaleType='FIXED']")[0]
        self.figuren: dict[str, E._Element] = {}
        for f in sorted(bm.EX.glob("**/*.alp")):
            if len(self.figuren) == len(DAE):
                break
            fehlend = [n for n in DAE if n not in self.figuren]
            roh = f.read_bytes()
            if not any(f"{n}.dae".encode() in roh for n in fehlend):
                continue
            for fg in bm.parse(f).iter("Figure3D"):
                n = (fg.findtext("ResourceReference/ClassName") or "").split("/")[-1].removesuffix(".dae")
                if n in fehlend and fg.findtext("AutoScale") == "true" and n not in self.figuren:
                    self.figuren[n] = copy.deepcopy(fg)
        assert set(self.figuren) == set(DAE), set(DAE) - set(self.figuren)

    @staticmethod
    def _basis(el: E._Element, name: str, x: float, y: float) -> E._Element:
        c = bm.clone(el)
        bm.settext(c, "Name", name)
        for xx in c.findall("X"):
            xx.text = f"{x:g}"
        for yy in c.findall("Y"):
            yy.text = f"{y:g}"
        for tag in ("Description", "OnClickCode", "VisibleCode", "ReplicationCode", "XCode", "YCode", "ZCode",
                    "FillColorCode", "LineColorCode", "WidthCode", "HeightCode", "ZHeightCode", "ColorCode", "TextCode"):
            for alt in c.findall(tag):
                c.remove(alt)
        return c

    def rechteck(self, name: str, x: float, y: float, w: float, h: float, fill: str, z: float = 0, zh: float = 0,
                 modus: str = "SHAPE_DRAW_2D3D", linie: str | None = None, **code: str) -> E._Element:
        r = self._basis(self.rect, name, x, y)
        for tag, wert in (("Width", w), ("Height", h), ("Z", z), ("ZHeight", zh)):
            r.find(tag).text = f"{wert:g}"
        r.find("FillColor").text = fill
        lc = r.find("LineColor")
        lc.text = linie
        r.find("DrawMode").text = modus
        r.find("Lock").text = "true"
        for tag, wert in code.items():
            setze(r, tag, wert, cdata=True)
        return r

    def schrift(self, name: str, inhalt: str, x: float, y: float, size: int = 11, bold: bool = False,
                color: str = "-16777216", **code: str) -> E._Element:
        t = bm.text_shape(self.text, name, inhalt, x, y, size, bold, color, code.pop("TextCode", None))
        t.find("DrawMode").text = "SHAPE_DRAW_2D"
        for tag, wert in code.items():
            setze(t, tag, wert, cdata=True)
        return t

    def kreis(self, name: str, x: float, y: float, r: float, fill: str, modus: str = "SHAPE_DRAW_2D",
              **code: str) -> E._Element:
        o = self._basis(self.oval, name, x, y)
        for tag in ("RadiusX", "RadiusY"):
            setze(o, tag, f"{r:g}")
        setze(o, "FillColor", fill)
        o.find("DrawMode").text = modus
        for tag, wert in code.items():
            setze(o, tag, wert, cdata=True)
        return o

    def linie(self, name: str, x0: float, y0: float, x1: float, y1: float, color: str, breite: float = 3,
              z: float = 1) -> E._Element:
        ln = self._basis(self.line, name, x0, y0)
        setze(ln, "Z", f"{z:g}")
        setze(ln, "LineWidth", f"{breite:g}")
        setze(ln, "LineColor", color)
        setze(ln, "Dx", f"{x1 - x0:g}")
        setze(ln, "Dy", f"{y1 - y0:g}")
        setze(ln, "Dz", "0")
        ln.find("DrawMode").text = "SHAPE_DRAW_2D3D"
        return ln

    def figur(self, art: str, name: str, x: float, y: float, z: float = 0, scale: float = 1.0, rotation: float | None = None,
              modus: str = "SHAPE_DRAW_3D", rahmen: str | None = None, **code: str) -> E._Element:
        f = self._basis(self.figuren[art], name, x, y)
        for zz in f.findall("Z"):
            zz.text = f"{z:g}"
        bm.settext(f, "ResourceReference/PackageName", bm.PKG)
        bm.settext(f, "ResourceReference/ClassName", f"3d/{art}.dae")
        f.find("DrawMode").text = modus
        setze(f, "AutoScale", "true")
        setze(f, "Scale", f"{scale:g}")
        setze(f, "AxisOrder", DAE[art][0])
        setze(f, "Rotation", f"{rotation:g}" if rotation is not None else DAE[art][1])
        for m in f.findall("ColorTable/ColorMapping"):
            for c in m.findall("Color"):
                m.remove(c)
            if rahmen is not None and m.findtext("Name") == "frame":
                E.SubElement(m, "Color").text = rahmen
        for tag, wert in code.items():
            setze(f, tag, wert, cdata=True)
        return f


# ---------------------------------------------------------------------------- Halle
def halle_formen(b: Bau) -> list[E._Element]:
    f: list[E._Element] = []
    x0, y0 = p(40, 100)
    f.append(b.schrift("titelHalle", "Halle der Fahrradmanufaktur · 2D-Ansicht (10 px = 1 m, Animation folgt der Simulation)",
                       20, HY - 26, 16, True))
    f.append(b.rechteck("hallenboden", x0, y0, 1520, 880, farbe("#E7E5E0"), z=-1, zh=1, linie=farbe("#8C8C8C")))
    for name, rx, ry, w, h in (("wandNord", 40, 96, 1520, 4), ("wandSued", 40, 980, 1520, 4),
                               ("wandWest", 36, 96, 4, 888), ("wandOst", 1560, 96, 4, 888)):
        f.append(b.rechteck(name, *p(rx, ry), w, h, farbe("#B9B4AA"), zh=40))
    # Bereiche
    for name, label, rx, ry, w, h, col in (
        ("zoneZentrallager", "Zentrallager (Material, unbegrenzt)", 60, 820, 200, 140, "#D9D2C3"),
        ("zoneParkplatz", "Stapler-Parkplatz", 300, 870, 140, 90, "#D7DCE2"),
        ("zonePause", "Personalbereich (freie Personen)", 1160, 800, 260, 160, "#E3DDF0"),
        ("zoneFertigwaren", "Fertigwarenlager", 1300, 110, 240, 530, "#DCE9DD"),
    ):
        f.append(b.rechteck(name, *p(rx, ry), w, h, farbe(col), zh=0.2, linie=farbe("#8C8C8C")))
        f.append(b.schrift("t_" + name, label, *p(rx + 6, ry + 4), 11, True))
    f += fahrgassen(b)
    for i in range(3):  # Regale im Zentrallager
        f.append(b.rechteck(f"regalZL{i}", *p(75 + 60 * i, 845), 45, 90, farbe("#8B6B43"), zh=35))
        for j in range(3):
            f.append(b.figur("box_closed", f"kisteZL{i}_{j}", *p(97 + 60 * i, 860 + 28 * j), z=35, scale=1.0))
    for k, sku in enumerate(d.SKUS):  # Fertigwarenlager je Typ, gefüllte Plätze wachsen mit der Ausbringung
        fx, fy = p(*FWL_REL[sku])
        f.append(b.schrift(f"t_fwl_{sku}", d.SKU_NAME[sku], fx, fy - 52, 11, True, farbe(SKU_FARBE[sku])))
        f.append(b.schrift(f"z_fwl_{sku}", "", fx + 120, fy - 52, 11, False, TextCode=f'fertigBearbeitung[{k}].size() + " Stück"'))
        repl = f"fertigBearbeitung[{k}].size()"
        xc, yc = f"{fx + 10:g} + 22 * (index % 10)", f"{fy - 30:g} + 18 * (index / 10)"
        f.append(b.kreis(f"fwl2d_{sku}", fx, fy, 5, farbe(SKU_FARBE[sku]), ReplicationCode=repl, XCode=xc, YCode=yc))
        f.append(b.figur("bicycle", f"fwl3d_{sku}", fx, fy, rahmen=farbe(SKU_FARBE[sku]), ReplicationCode=repl, XCode=xc, YCode=yc))
    for k, sku in enumerate(d.SKUS):  # Rahmenlager am Linienanfang (Rahmen unbegrenzt, A1)
        sx, sy = p(*REL[d.ROUTEN[sku][0]])
        f.append(b.rechteck(f"rahmenlager_{sku}", 70 + HX, sy - 20, 60, 40, farbe("#CFC6B4"), zh=12))
        f.append(b.schrift(f"t_rahmen_{sku}", "Rahmen", 72 + HX, sy - 34, 10))
    # Stationen, Puffer, Schienen
    for i, s in enumerate(bm.STATIONEN):
        st = d.STATIONEN[s]
        x, y = p(*REL[s])
        col = LACK_FARBE if s == "S11" else SKU_FARBE[LINIE_STATION[s]]
        if s == "S11":
            f.append(b.rechteck("kabine1", x - 30, y - 22, 60, 44, farbe(LACK_FARBE, 150), zh=30, linie=farbe(LACK_FARBE)))
            f.append(b.rechteck("kabine2", x + 40, y - 22, 60, 44, farbe(LACK_FARBE, 150), zh=30, linie=farbe(LACK_FARBE),
                                VisibleCode="zweiteKabine"))
        else:
            f.append(b.rechteck(f"tisch{s}", x - 30, y - 12, 50, 24, farbe(col), zh=9))
            f.append(b.rechteck(f"tisch2{s}", x + 20, y - 12, 20, 24, farbe(col, 160), zh=9,
                                VisibleCode=f'"{s}".equals(zweiterArbeitsplatz)'))
        f.append(b.schrift(f"t_{s}", f"{s} {st.bezeichnung}", x - 30, y + 36, 10, True))
        f.append(b.schrift(f"z_{s}", "", x - 30, y + 49, 9, TextCode=f'"wartend " + schlange[{i}].size() + " · Auslastung " '
                           f'+ String.format("%.0f", 100 * auslastungBisher({i})) + " %"'))
        if st.menge:
            px, py = puffer(s)
            voll = f"(double) bestand[{i}] / Math.max(1, pufferZyklen * MENGE[{i}])"
            f.append(b.rechteck(f"puffer{s}", px - 20, py + 8, 40, 10, farbe("#FFFFFF"), zh=0.5, linie=farbe("#6B6B6B")))
            f.append(b.rechteck(f"pufferStand{s}", px - 20, py + 8, 40, 10, farbe("#3FA34D"), zh=1,
                                WidthCode=f"40 * {voll}", ZHeightCode=f"1 + 14 * {voll}",
                                FillColorCode=f"bestand[{i}] <= BESTELLPUNKT_ZYKLEN * MENGE[{i}] ? "
                                              f"{jfarbe('#E08A1E')} : {jfarbe('#3FA34D')}"))
            f.append(b.figur("pallet", f"palette{s}", px, py + 13, z=0))
            f.append(b.schrift(f"tp_{s}", "", px + 24, py + 7, 9, TextCode=f'"{st.material} " + bestand[{i}]'))
    gezeichnet: set[tuple[tuple[float, float], tuple[float, float]]] = set()
    for s in bm.STATIONEN:
        for k in d.SKUS:
            if s not in d.ROUTEN[k]:
                continue
            pts = schiene(s, k)
            for j, (a, e) in enumerate(zip(pts, pts[1:])):
                if (a, e) in gezeichnet or a == e:
                    continue
                gezeichnet.add((a, e))
                f.append(b.linie(f"schiene_{s}_{k}_{j}", *a, *e, farbe("#7A7A7A")))
    # Personen werden aus dem Zustand gezeichnet (Pool-Einheiten haben keinen Raum, Logik bleibt unberührt)
    for i, s in enumerate(bm.STATIONEN):
        for pl, (sx, sy) in enumerate(slots(s)):
            for j in range(2):
                sicht = f"platz[{i}][{pl}] != null && bedarf[{i}] > {j}"
                px, py = sx - 6 + 12 * j, sy + 24
                f.append(b.kreis(f"person2d_{s}_{pl}_{j}", px, py, 5, farbe("#4A4A4A"), VisibleCode=sicht))
                f.append(b.figur("worker", f"person3d_{s}_{pl}_{j}", px, py, rotation=180, VisibleCode=sicht))
    qx, qy = p(*PAUSE_REL)
    xc, yc = f"{qx:g} + 34 * (index % 6)", f"{qy:g} + 30 * (index / 6)"
    f.append(b.kreis("personFrei2d", qx, qy, 5, farbe("#4A4A4A"), ReplicationCode="personFrei", XCode=xc, YCode=yc))
    f.append(b.figur("worker", "personFrei3d", qx, qy, ReplicationCode="personFrei", XCode=xc, YCode=yc))
    # Parkplatz: freie Stapler stehen dort
    for k in range(2):
        px, py = p(PARK_REL[0] + 50 * k, PARK_REL[1])
        f.append(b.figur("forklift", f"parkStapler{k}", px, py, VisibleCode=f"stapler.idle() > {k}"))
        f.append(b.rechteck(f"parkStapler2d{k}", px - 9, py - 6, 18, 12, farbe("#E08A1E"), modus="SHAPE_DRAW_2D",
                            VisibleCode=f"stapler.idle() > {k}"))
    f.append(b.schrift("legendeHalle", "Punkte: Fahrräder (grün City, braun MTB, blau E-Bike) · grau: Personen · orange: "
                       "Stapler auf gelben Fahrgassen · Balken über der Station: Pufferbestand, orange ab Bestellpunkt", 20, HY + 995, 11))
    return f


def fahrgassen(b: Bau) -> list[E._Element]:
    """Bodenmarkierung der Stapler-Fahrgassen (Vereinigung aller Fahrwege) und Ladestelle."""
    segmente: set[tuple[tuple[float, float], tuple[float, float]]] = set()
    wege = [stapler_hin()] + [w for s, st in d.STATIONEN.items() if st.menge for w in (stapler_zu(s), stapler_zurueck(s))]
    for w in wege:
        for a, e in zip(w, w[1:]):
            segmente.add((min(a, e), max(a, e)))
    f: list[E._Element] = []
    h = GASSE_BREITE / 2
    park_oben = HY + 870  # Gasse endet am Parkplatzrand, die Beschriftung im Parkplatz bleibt frei
    for i, ((x0, y0), (x1, y1)) in enumerate(sorted(segmente)):
        if x0 == x1 == p(*PARK_REL)[0]:
            y1 = min(y1, park_oben - h)
        f.append(b.rechteck(f"gasse{i}", x0 - h, y0 - h, x1 - x0 + 2 * h, y1 - y0 + 2 * h, farbe("#F1E2A6"), zh=0.1,
                            linie=farbe("#D9B526")))
    lx, ly = p(*LADE_REL)
    f.append(b.rechteck("ladestelle", lx - 16, ly - 14, 32, 28, farbe("#E08A1E", 90), zh=0.15, linie=farbe("#E08A1E")))
    f.append(b.schrift("t_ladestelle", "Ladestelle", lx - 24, ly - 30, 9))
    return f


def agentenformen(b: Bau, klassen: dict[str, E._Element]) -> None:
    def setze_formen(cls: E._Element, formen: list[E._Element]) -> None:
        pres = cls.find("Presentation/Level/Presentation")
        for c in formen:
            pres.append(c)

    farbe_sku = " : ".join(f"sku == {k} ? {jfarbe(SKU_FARBE[s])}" for k, s in enumerate(d.SKUS[:-1])) + \
        f" : {jfarbe(SKU_FARBE[d.SKUS[-1]])}"
    vx, vy = "Main.fahrtVersatz(this, time(), 0)", "Main.fahrtVersatz(this, time(), 1)"
    setze_formen(klassen["Fahrrad"], [b.kreis("rad2d", 0, 0, 6, farbe("#888888"), FillColorCode=farbe_sku, XCode=vx, YCode=vy)] +
                 [b.figur("bicycle", f"rad3d_{s}", 0, 0, rahmen=farbe(SKU_FARBE[s]), VisibleCode=f"sku == {k}",
                          XCode=vx, YCode=vy) for k, s in enumerate(d.SKUS)])
    g = b._basis(b.gruppe, "staplerFahrt", 0, 0)
    for c in list(g.find("Presentation")):
        g.find("Presentation").remove(c)
    g.find("DrawMode").text = "SHAPE_DRAW_2D3D"
    for tag, wert in (("XCode", "Main.staplerVersatz(this, time(), 0)"), ("YCode", "Main.staplerVersatz(this, time(), 1)"),
                      ("VisibleCode", "faehrt"), ("RotationCode", "Main.staplerWinkel(this, time())")):
        setze(g, tag, wert, cdata=True)
    for c in (b.rechteck("stapler2d", -9, -6, 18, 12, farbe("#E08A1E"), modus="SHAPE_DRAW_2D"),
              b.rechteck("gabel2d", 9, -4, 6, 8, farbe("#5A5A5A"), modus="SHAPE_DRAW_2D"),
              b.figur("forklift", "stapler3d", 0, 0),
              b.figur("pallet", "ladung3d", 8, 0, z=3)):
        g.find("Presentation").append(c)
    setze_formen(klassen["Nachschubauftrag"], [g])


# ---------------------------------------------------------------------------- Diagramme (K4)
DIAGRAMME_X: float = 1700.0


def zeitreihe(b: Bau, name: str, titel: str, x: float, y: float, reihen: list[tuple[str, str, str]],
              skala: tuple[float, float] | None = None) -> list[E._Element]:
    c = b._basis(b.timeplot, name, x, y + 18)
    bm.settext(c, "RecurrenceProperties/RecurrenceCode/Code", "5")
    bm.settext(c, "RecurrenceProperties/RecurrenceCode/Unit", "MINUTE")
    for tag, wert in (("Width", "500"), ("Height", "250")):
        c.find(tag).text = wert
    bm.settext(c, "ChartArea/Width", "440")
    bm.settext(c, "ChartArea/Height", "170")
    bm.settext(c, "ChartArea/XOffset", "50")
    c.find("ShowLegend").text = "true"
    c.find("TimeWindowUnits").text = "MODEL_TIME_UNIT"
    c.find("TimeWindowExpression").text = "720"
    c.find("SamplesToKeep").text = "200"
    c.find("FillAreaUnderLine").text = "false"
    c.find("LabelFormat").text = "MODEL_TIME_UNITS"
    if skala is None:
        c.find("VerScaleType").text = "AUTO"
    else:
        c.find("VerScaleFromExpression").text, c.find("VerScaleToExpression").text = f"{skala[0]:g}", f"{skala[1]:g}"
    vorlage = c.find("DatasetExpression")
    for i, (t, ausdruck, col) in enumerate(reihen):
        ds = copy.deepcopy(vorlage)
        bm.settext(ds, "Id", bm.uid())
        bm.settext(ds, "Title", t)
        bm.settext(ds, "Expression", f"ds_{name}_{i}")
        bm.settext(ds, "Expression2", ausdruck)
        bm.settext(ds, "Color", col)
        vorlage.addprevious(ds)
    c.remove(vorlage)
    return [b.schrift("titel_" + name, titel, x, y, 12, True), c]


def balken(b: Bau, name: str, titel: str, x: float, y: float, posten: list[tuple[str, str, str]],
           skala: tuple[float, float] | None = None) -> list[E._Element]:
    c = b._basis(b.barchart, name, x, y + 18)
    bm.settext(c, "RecurrenceProperties/OccurrenceTime/Unit", "MINUTE")
    bm.settext(c, "RecurrenceProperties/RecurrenceCode/Code", "5")
    bm.settext(c, "RecurrenceProperties/RecurrenceCode/Unit", "MINUTE")
    c.find("ShowLegend").text = "true"
    c.find("Bars/Direction").text = "UP"
    c.find("Width").text, c.find("Height").text = "500", "250"
    bm.settext(c, "ChartArea/Width", "440")
    bm.settext(c, "ChartArea/Height", "150")
    bm.settext(c, "ChartArea/XOffset", "50")
    bm.settext(c, "Legend/Size", "60")
    vorlage = c.find("DataItem")
    for t, ausdruck, col in posten:
        di = copy.deepcopy(vorlage)
        bm.settext(di, "Id", bm.uid())
        bm.settext(di, "Expression", ausdruck)
        bm.settext(di, "Color", col)
        bm.settext(di, "Title", t)
        vorlage.addprevious(di)
    for alt in c.findall("DataItem")[len(posten):]:
        c.remove(alt)
    if skala is None:
        c.find("ScaleType").text = "AUTO"
    else:
        c.find("ScaleFromExpression").text, c.find("ScaleToExpression").text = f"{skala[0]:g}", f"{skala[1]:g}"
    return [b.schrift("titel_" + name, titel, x, y, 12, True), c]


K4: dict[str, str] = {  # Pflichtdiagramm laut Plan K4 → Name im Modell
    "Ausbringung": "diagrammAusbringung", "Durchlaufzeit je SKU": "diagrammDurchlaufzeit",
    "Auslastung Stationen": "diagrammAuslastung", "Personal": "diagrammPersonal", "Stapler": "diagrammStapler",
    "Kostenarten": "diagrammKosten", "Schicht-DB": "diagrammDB",
}


def diagramm_formen(b: Bau) -> list[E._Element]:
    x0 = DIAGRAMME_X
    sku_reihen = lambda f: [(d.SKU_NAME[s], f(k), farbe(SKU_FARBE[s])) for k, s in enumerate(d.SKUS)]  # noqa: E731
    f: list[E._Element] = [b.schrift("titelDiagramme", "Modul 4 · Bewertung: Diagramme der laufenden Schicht (K4)", x0 + 20, 12, 16, True)]
    spalten, zeilen = (x0 + 20, x0 + 545, x0 + 1070), (45, 345, 645)
    f += zeitreihe(b, K4["Ausbringung"], "Ausbringung: fertige Fahrräder je Typ", spalten[0], zeilen[0],
                   sku_reihen(lambda k: f"fertigBearbeitung[{k}].size()"))
    f += balken(b, K4["Durchlaufzeit je SKU"], "Mittlere Durchlaufzeit je Typ (Minuten, fertige Fahrräder)", spalten[1], zeilen[0],
                sku_reihen(lambda k: f"durchlaufBisher({k})"))
    f += balken(b, K4["Auslastung Stationen"], "Auslastung der Stationen (bisher geleistete Bearbeitungszeit)",
                spalten[2], zeilen[0], [(s, f"auslastungBisher({i})", farbe(LACK_FARBE if s == "S11" else SKU_FARBE[LINIE_STATION[s]]))
                                        for i, s in enumerate(bm.STATIONEN)], skala=(0, 1))
    f += zeitreihe(b, K4["Personal"], "Personal: belegte Personen und Poolgröße", spalten[0], zeilen[1],
                   [("belegt", "pool - personFrei", farbe("#4A4A4A")), ("Pool", "pool", farbe("#B0B0B0")),
                    ("Anfragen offen", "anfragen.size()", farbe("#C0392B"))])
    f += zeitreihe(b, K4["Stapler"], "Gabelstapler: unterwegs und wartende Aufträge", spalten[1], zeilen[1],
                   [("unterwegs", "stapler.busy()", farbe("#E08A1E")), ("wartende Aufträge", "belegeStapler.size()",
                                                                          farbe("#7F8C8D"))])
    f += balken(b, K4["Kostenarten"], "Kostenarten bis jetzt (€, bei 720 gleich der Schlussrechnung)", spalten[2], zeilen[1],
                [(t, f"kostenBisher()[{i}]", farbe(c)) for i, (t, c) in enumerate(
                    (("Erlös", "#2E9E4F"), ("Herstellkosten", "#C0392B"), ("Personal", "#8E44AD"),
                     ("Logistik", "#E08A1E"), ("Maßnahmen", "#7F8C8D")))])
    f += zeitreihe(b, K4["Schicht-DB"], "Schicht-DB bis jetzt (€)", spalten[0], zeilen[2],
                   [("Schicht-DB", "dbBisher()", farbe("#1F3A5F"))])
    # Abgleich mit Kontrollzahlen
    ax, ay = spalten[1], zeilen[2]
    f.append(b.rechteck("rahmenAbgleich", ax, ay, 1025, 270, farbe("#F4F1EA"), zh=0, modus="SHAPE_DRAW_2D", linie=farbe("#8C8C8C")))
    f.append(b.schrift("titelAbgleich", "Abgleich mit den Kontrollzahlen (Datenblatt, FIFO, Mittel je Schicht)", ax + 12, ay + 10, 12, True))
    for k, s in enumerate(d.SKUS):
        f.append(b.schrift(f"abgleich_{s}", "", ax + 12, ay + 40 + 22 * k, 12, False, farbe(SKU_FARBE[s]),
                           TextCode=f"abgleich({k})"))
    f.append(b.schrift("abgleichHinweis", "Validierung: Ist-Modell über 100 Schichten im Rahmen ±10 %. Eine einzelne "
                       "Schicht streut stärker, der Vergleich gilt am Schichtende.", ax + 12, ay + 115, 11))
    f.append(b.schrift("abgleichDB", "", ax + 12, ay + 140, 12, True,
                       TextCode='schichtAbgeschlossen ? "Schicht-DB " + String.format("%,.2f", schichtDB) + " € = Diagramm "'
                                ' + String.format("%,.2f", dbBisher()) + " €" : "Schicht-DB bis jetzt " + String.format("%,.0f", dbBisher()) + " €"'))
    f.append(b.schrift("abgleichPersonal", "", ax + 12, ay + 165, 12, False,
                       TextCode='"Auslastung Personal " + String.format("%.0f", 100 * personal.utilization()) + " % · Stapler "'
                                ' + String.format("%.0f", 100 * stapler.utilization()) + " % · abgeschlossene Aufträge " + auftraegeAbgeschlossen'))
    return f


# ---------------------------------------------------------------------------- Ansichten, Menü, 3D-Fenster
def menue(b: Bau) -> E._Element:
    g = b._basis(b.gruppe, "menue", MENUE_DX, 4)
    pres = g.find("Presentation")
    for c in list(pres):
        pres.remove(c)
    g.find("DrawMode").text = "SHAPE_DRAW_2D"
    breite = 106
    pres.append(b.rechteck("menueGrund", -4, -2, breite * len(ANSICHTEN) + 6, 30, farbe("#1F3A5F"), modus="SHAPE_DRAW_2D"))
    for i, (name, knopf, *_r) in enumerate(ANSICHTEN):
        klick = f"navigiere({name});"
        pres.append(b.rechteck(f"knopf_{name}", i * breite, 0, breite - 4, 26, farbe("#FFFFFF"), modus="SHAPE_DRAW_2D",
                               OnClickCode=klick))
        pres.append(b.schrift(f"knopfText_{name}", knopf, i * breite + 8, 6, 11, True, farbe("#1F3A5F"), OnClickCode=klick))
    return g


def bereiche(b: Bau) -> E._Element:
    areas = E.Element("Areas")
    for name, knopf, x, y, w, h in ANSICHTEN:
        a = b._basis(b.area, name, x, y)
        a.find("Name").text = name
        bm.settext(a, "Title", knopf)
        a.find("Width").text, a.find("Height").text = f"{w:g}", f"{h:g}"
        a.find("PublicFlag").text = "true"
        areas.append(a)
    return areas


def kamera_winkel(ziel_rel: tuple[float, float], abstand: float, hoehe: float, von_grad: float) -> dict[str, float]:
    """Kamera auf einem Kreis um das Ziel, Konvention wie Job Shop: RotationX = Neigung, RotationZ = atan2(dy, dx) − 180°."""
    import math
    zx, zy = p(*ziel_rel)
    a = math.radians(von_grad)
    dx, dy = abstand * math.cos(a), abstand * math.sin(a)
    return {"X": zx + dx, "Y": zy + dy, "Z": hoehe, "RotationX": math.degrees(math.atan2(hoehe, abstand)),
            "RotationZ": math.degrees(math.atan2(dy, dx)) - 180}


def fenster3d(b: Bau) -> list[E._Element]:
    out: list[E._Element] = []
    for name, (_k, ziel_rel, abstand, hoehe, von) in KAMERAS.items():
        c = bm.clone(b.kamera)
        bm.settext(c, "Name", name)
        for tag in ("XCode", "YCode", "RotationXCode", "RotationZCode"):
            for alt in c.findall(tag):
                c.remove(alt)
        for tag, wert in kamera_winkel(ziel_rel, abstand, hoehe, von).items():
            c.find(tag).text = f"{wert:.2f}"
        out.append(c)
    w = bm.clone(b.window)
    bm.settext(w, "Name", "fenster3d")
    w.find("X").text, w.find("Y").text = f"{DIAGRAMME_X:g}", "1250"
    w.find("Width").text, w.find("Height").text = "1580", "950"
    w.find("MakeDefaultViewArea").text = "false"
    w.find("FarClippingDistance").text = "6000"
    w.find("Camera").text = "kameraUebersicht"
    out.append(w)
    out.append(b.schrift("titel3D", "Halle 3D · Kamera:", DIAGRAMME_X + 20, 1222, 12, True))
    for i, (name, (knopf, *_r)) in enumerate(KAMERAS.items()):
        klick = f"kamera({name});"
        out.append(b.rechteck(f"kameraKnopf_{name}", DIAGRAMME_X + 150 + 112 * i, 1216, 106, 24, farbe("#FFFFFF"),
                              modus="SHAPE_DRAW_2D", linie=farbe("#1F3A5F"), OnClickCode=klick))
        out.append(b.schrift(f"kameraText_{name}", knopf, DIAGRAMME_X + 158 + 112 * i, 1221, 11, True, farbe("#1F3A5F"),
                             OnClickCode=klick))
    return out


# ---------------------------------------------------------------------------- Einbau
HAKEN: list[tuple[str, str, str]] = [  # (Block, Parameter, angehängter Aufruf), immer nach der Fachlogik
    *[(f"warte{s}", "onEnter", f"animSchlange({i});") for i, s in enumerate(bm.STATIONEN)],
    *[(f"bearbeitung{s}", "onEnter", f"animBearbeitung(agent, {i});") for i, s in enumerate(bm.STATIONEN)],
    *[(f"fahrtNach{s}", "onEnter", f"animFahrt(agent, {i});") for i, s in enumerate(bm.STATIONEN)],
    ("belegeStapler", "onExit", "animStaplerLos(agent);"),
    ("fahrtZurStation", "onEnter", "animStaplerZurStation(agent);"),
    ("rueckfahrtParkplatz", "onEnter", "animStaplerZurueck(agent);"),
]


def startorte(main: E._Element) -> None:
    """Quellen setzen neue Agenten in den Raum (sonst „Space is not set“ bei jumpTo). Nur Position, keine Zeit."""
    eos = {e.findtext("Name"): e for e in main.findall("EmbeddedObjects/EmbeddedObject")}
    orte = {f"einsteuerung{k.capitalize() if k != 'ebike' else 'Ebike'}": (70 + HX + 30, p(*REL[d.ROUTEN[k][0]])[1])
            for k in d.SKUS}
    orte["neuerAuftrag"] = p(*PARK_REL)
    for name, (x, y) in orte.items():
        bm.param(eos[name], "locationType", "self.LOCATION_XYZ")
        bm.param(eos[name], "locationX", f"{x:g}")
        bm.param(eos[name], "locationY", f"{y:g}")
        bm.param(eos[name], "locationZ", "0")


def stapler_fahrzeiten(main: E._Element) -> dict[str, float]:
    """Fahrzeiten der Stapler-Delays aus dem gebauten Modell, damit die Animation nie davon abweicht."""
    zeiten: dict[str, float] = {}
    for name in ("fahrtZumZentrallager", "fahrtZurStation", "rueckfahrtParkplatz"):
        e = main.xpath("EmbeddedObjects/EmbeddedObject[Name=$n]", n=name)[0]
        assert e.findtext("Parameters/Parameter[Name='delayTime']/Value/Unit") == "MINUTE", name
        zeiten[name] = float(e.findtext("Parameters/Parameter[Name='delayTime']/Value/Code"))
    return zeiten


def haken(main: E._Element) -> None:
    eos = {e.findtext("Name"): e for e in main.findall("EmbeddedObjects/EmbeddedObject")}
    for block, par, aufruf in HAKEN:
        alt = eos[block].xpath("Parameters/Parameter[Name=$n]/Value/Code", n=par)
        bisher = alt[0].text if alt and alt[0].text else ""
        # Neue Zeile: bestehende Werte enden mit einem //-Kommentar
        bm.param(eos[block], par, (bisher + "\n" if bisher else "") + aufruf + " // nur Animation")


def einbauen(t: E._ElementTree) -> None:
    """Halle, Agentenformen, Diagramme, Ansichten und 3D in ein fertig gebautes Modell einsetzen."""
    root = t.getroot()
    main = root.xpath("//ActiveObjectClass[Name='Main']")[0]
    klassen = {c.findtext("Name"): c for c in root.findall("Model/ActiveObjectClasses/ActiveObjectClass")}
    b = Bau()
    # Bestehende Flussdiagramm-Formen nur 2D, damit die 3D-Szene nur die Halle zeigt
    pres = main.find("Presentation/Level/Presentation")
    for c in pres:
        dm = c.find("DrawMode")
        if dm is not None:
            dm.text = "SHAPE_DRAW_2D"
    # 3D-Fenster zuletzt: Formen hinter einem (auf dem VPS abstürzenden) Window3D fehlten in Herstellerproben im Bild
    for c in halle_formen(b) + diagramm_formen(b) + [menue(b)] + fenster3d(b):
        pres.append(c)
    main.append(bereiche(b))
    agentenformen(b, klassen)
    auftrag = klassen["Nachschubauftrag"]
    var_tpl = auftrag.find("Variables/Variable")
    rad = klassen["Fahrrad"].find("Variables")
    for i, (n, typ, init, text) in enumerate((
            ("fahrtS", "int", "-1", "Nur Anzeige. Station, von der das Fahrrad gerade fährt (−1 = steht)."),
            ("fahrtT0", "double", "0", "Nur Anzeige. Abfahrtszeit der aktuellen Schienenfahrt."),
            ("fahrtDauer", "double", "1", "Nur Anzeige. Dauer der Schienenfahrt in der Animation."))):
        rad.append(bm.plain_variable(var_tpl, n, typ, init, 50, 190 + 30 * i, text))
    auftrag.find("Variables").append(bm.plain_variable(var_tpl, "faehrt", "boolean", "false", 50, 110,
                                                       "Nur Anzeige. true, sobald der Stapler für diesen Auftrag fährt."))
    for i, (n, typ, init, text) in enumerate((
            ("weg", "int", "0", "Nur Anzeige. Fahrweg 1 zum Zentrallager, 2 zur Station, 3 zum Parkplatz."),
            ("wegT0", "double", "0", "Nur Anzeige. Beginn des aktuellen Fahrwegs."),
            ("wegDauer", "double", "1", "Nur Anzeige. Dauer des Fahrwegs in der Animation (Fahrzeit laut Datenblatt)."))):
        auftrag.find("Variables").append(bm.plain_variable(var_tpl, n, typ, init, 50, 140 + 30 * i, text))
    ac = main.find("AdditionalClassCode")
    ac.text = E.CDATA(ac.text + java_code(stapler_fahrzeiten(main)))
    haken(main)
    startorte(main)
    res = root.find("Model/ModelResources")
    for art in DAE:
        r = E.SubElement(res, "Resource")
        E.SubElement(r, "Id").text = bm.uid()
        E.SubElement(r, "Path").text = E.CDATA(f"3d/{art}.dae")
        E.SubElement(r, "ReferencedFromUserCode").text = "false"
        E.SubElement(r, "Location").text = "FILE_SYSTEM"
    for fr in root.iter("Frame"):
        bm.settext(fr, "Width", "1600")
        bm.settext(fr, "Height", "1000")


def mit_ansicht(t: E._ElementTree, ansicht: str) -> E._ElementTree:
    """Prüffall: beim Start auf eine Ansicht wechseln, damit der Abschluss-Screenshot sie zeigt."""
    assert ansicht in {a[0] for a in ANSICHTEN}, ansicht
    su = t.xpath("//ActiveObjectClass[Name='Main']/StartupCode")[0]
    su.text = E.CDATA(su.text + f"\nnavigiere({ansicht}); // Prüffall Ansicht\n")
    return t


def pruefe_halle(t: E._ElementTree) -> list[str]:
    """Strukturbefunde zu Paket 6 (leer = in Ordnung)."""
    probleme: list[str] = []
    main = t.xpath("//ActiveObjectClass[Name='Main']")[0]
    namen = {el.findtext("Name") for el in main.iter() if el.find("Name") is not None}
    for titel, name in K4.items():
        if not main.xpath(".//*[self::TimePlot or self::BarChart][Name=$n]", n=name):
            probleme.append(f"K4-Diagramm fehlt: {titel}")
    for r in t.iter("ReplicationCode"):
        if r.get("Class") != "CodeValue" or r.find("Code") is None:
            probleme.append(f"ReplicationCode ohne CodeValue/Code: {r.getparent().findtext('Name')}")
    ac = main.findtext("AdditionalClassCode") or ""
    if "moveTo" in ac:
        probleme.append("Agent wird über die Engine bewegt (moveTo), Darstellung soll nur versetzen")
    eos = {e.findtext("Name"): e for e in main.findall("EmbeddedObjects/EmbeddedObject")}
    for block, par, aufruf in HAKEN:
        code = "".join(eos[block].xpath("Parameters/Parameter[Name=$n]/Value/Code/text()", n=par))
        if code.count("// nur Animation") != 1 or not code.rstrip().endswith(aufruf + " // nur Animation"):
            probleme.append(f"Haken {block}.{par} nicht genau einmal am Ende")
    for name, *_r in ANSICHTEN:
        if name not in namen:
            probleme.append(f"Ansicht fehlt: {name}")
    for k in KAMERAS:
        if k not in namen:
            probleme.append(f"Kamera fehlt: {k}")
    res = {r.findtext("Path") for r in t.iter("Resource")}
    for art in DAE:
        if f"3d/{art}.dae" not in res:
            probleme.append(f"3D-Ressource fehlt: {art}")
    return probleme


def begleitdateien(ordner: Path) -> None:
    """3D-Objekte neben das Modell legen (Pfad 3d/<name>.dae wie in den Herstellerbeispielen)."""
    ziel = ordner / "3d"
    ziel.mkdir(exist_ok=False)
    for art in DAE:
        shutil.copy2(UI3D / f"{art}.dae", ziel / f"{art}.dae")
