"""Einzige Zahlenquelle der Fahrradmanufaktur Müller GmbH.

Alle Werte stammen aus dem Datenblatt Typ 7 (DB, Foliennummer laut Fußzeile) oder der
Aufgabenstellung (AUF, Abschnitt). Referenz-DES, Modellgenerator und Auswertung lesen nur von
hier. Eigene Festlegungen der Gruppe stehen nicht hier, sondern in `verteilungen.py` und
`../quellen/annahmen.md`.

Zeiten in Minuten, Geld in Euro.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal

Sku = Literal["city", "mtb", "ebike"]
SKUS: Final[tuple[Sku, ...]] = ("city", "mtb", "ebike")
SKU_NAME: Final[dict[Sku, str]] = {"city": "Citybike", "mtb": "Mountainbike", "ebike": "E-Bike"}


@dataclass(frozen=True)
class Dreieck:
    """Dreiecksverteilung mit Minimum, Modus (häufigster Wert) und Maximum."""

    minimum: float
    modus: float
    maximum: float

    def __post_init__(self) -> None:
        if not self.minimum <= self.modus <= self.maximum:
            raise ValueError(f"Dreieck verlangt min ≤ modus ≤ max, erhalten {self}")

    @property
    def mittel(self) -> float:
        return (self.minimum + self.modus + self.maximum) / 3

    def anylogic(self) -> str:
        """AnyLogic-Ausdruck. Achtung: AnyLogic erwartet triangular(min, max, mode)."""
        return f"triangular({self.minimum}, {self.maximum}, {self.modus})"


@dataclass(frozen=True)
class Station:
    name: str
    bezeichnung: str
    zeit: Dreieck | None          # None: Verteilung legt die Gruppe fest (S3, S6, S10) bzw. je SKU (S11)
    mittel_vorgabe: float | None  # nur S3, S6: vom Auftraggeber genannter Mittelwert
    material: str | None
    menge: int                    # Materialbedarf je Fahrrad
    wegezeit: float               # Wegezeit zur nächsten Station bzw. zum Fertigwarenlager


# DB Folie 2
STATIONEN: Final[dict[str, Station]] = {
    s.name: s
    for s in (
        Station("S1", "Rahmenbau A", Dreieck(6.4, 7.6, 10.0), None, "M1", 1, 2),
        Station("S2", "Komponentenmontage A", Dreieck(5.6, 6.7, 8.7), None, "M2", 1, 5),
        Station("S3", "Bremsen & Schaltung", None, 6.0, "M3", 1, 1),
        Station("S4", "Rahmenbau B", Dreieck(7.2, 8.6, 11.2), None, "M4", 1, 2),
        Station("S5", "Komponentenmontage B", Dreieck(6.4, 7.6, 10.0), None, "M5", 1, 5),
        Station("S6", "Federung & Bremsen", None, 8.0, "M6", 1, 1),
        Station("S7", "Rahmenbau C", Dreieck(8.8, 10.5, 13.7), None, "M7", 1, 2),
        Station("S8", "Motorinstallation", Dreieck(8.4, 10.8, 16.8), None, "M8", 1, 5),
        Station("S9", "Batterie", Dreieck(7.2, 8.6, 11.2), None, "M9", 1, 2),
        Station("S10", "Verkabelung", None, None, "M10", 15, 2),
        Station("S11", "Lackiererei", None, None, None, 0, 5),
    )
}

# DB Folie 2, S11 je SKU
LACKZEIT: Final[dict[Sku, Dreieck]] = {
    "city": Dreieck(8.1, 9.0, 9.9),
    "mtb": Dreieck(10.8, 12.0, 13.2),
    "ebike": Dreieck(13.5, 15.0, 16.5),
}

# DB Folie 1
ROUTEN: Final[dict[Sku, tuple[str, ...]]] = {
    "city": ("S1", "S2", "S11", "S3"),
    "mtb": ("S4", "S5", "S11", "S6"),
    "ebike": ("S7", "S8", "S11", "S9", "S10"),
}
ERWARTUNG_FIFO: Final[dict[Sku, float]] = {"city": 21.7, "mtb": 20.9, "ebike": 15.0}

# DB Folie 4
MATERIALPREIS: Final[dict[str, float]] = {
    "M1": 120, "M2": 180, "M3": 90, "M4": 150, "M5": 220,
    "M6": 140, "M7": 180, "M8": 400, "M9": 500, "M10": 3,
}
PERSONAL_EUR_H: Final[float] = 60
MASCHINE_EUR_H: Final[float] = 30
LOGISTIK_EUR_AUFTRAG: Final[float] = 20
GEMEINKOSTENFAKTOR: Final[float] = 1.2

# DB Folie 5
PREIS: Final[dict[Sku, float]] = {"city": 800, "mtb": 1200, "ebike": 2000}
ABSATZGRENZE: Final[int] = 30

# DB Folie 6
MASSNAHMEN_EUR: Final[dict[str, float]] = {
    "zusatzperson": 900,           # je Station (Annahme A5)
    "zweiter_arbeitsplatz": 4500,  # nur eine Station, nicht S11
    "zweite_kabine": 9000,
    "zweiter_stapler": 2500,
    "puffer_10": 1200,
    "wip": 0,
    "priorisierung": 0,
}
ZUSATZPERSON_FAKTOR: Final[float] = 0.7  # Bearbeitungszeit sinkt um 30 %

# DB Folie 7, Messreihe S10 in Reihenfolge Nr. 1 bis 50
S10_MESSREIHE: Final[tuple[float, ...]] = (
    15.0, 20.8, 17.4, 19.9, 16.8, 16.3, 22.9, 19.4, 28.2, 18.0,
    18.6, 15.1, 18.7, 15.8, 15.9, 27.7, 14.7, 18.3, 18.1, 17.4,
    17.8, 18.5, 17.8, 22.4, 19.4, 22.4, 20.7, 26.6, 18.0, 18.2,
    19.6, 18.8, 22.4, 19.3, 16.8, 18.8, 19.6, 19.4, 20.4, 18.9,
    21.2, 18.6, 16.1, 17.3, 19.3, 18.2, 15.0, 19.4, 18.4, 17.2,
)

# AUF 2
SCHICHT_MIN: Final[float] = 720
WIP_LIMIT: Final[int] = 3
POOL: Final[int] = 6
PUFFER_ZYKLEN: Final[int] = 5
BESTELLPUNKT_ZYKLEN: Final[int] = 2
STAPLER_AUFTRAG_MIN: Final[float] = 17


def materialkosten(sku: Sku) -> float:
    return sum(
        MATERIALPREIS[st.material] * st.menge
        for st in (STATIONEN[s] for s in ROUTEN[sku])
        if st.material is not None
    )


def herstellkosten(sku: Sku, bearbeitungszeit_min: float) -> float:
    """AUF 3: HK = (Material + Summe Bearbeitungszeiten × Maschinensatz) × 1,2."""
    return (materialkosten(sku) + bearbeitungszeit_min * MASCHINE_EUR_H / 60) * GEMEINKOSTENFAKTOR


def personalkosten(pool: int) -> float:
    """AUF 3: Poolgröße × Stundensatz × 12 h, unabhängig von der Auslastung."""
    return pool * PERSONAL_EUR_H * SCHICHT_MIN / 60


def mittlere_bearbeitungszeit(sku: Sku, *, s3_mittel: float, s6_mittel: float, s10_mittel: float) -> float:
    """Summe der mittleren Bearbeitungszeiten entlang der Route (Rechenbeispiel AUF 3)."""
    frei = {"S3": s3_mittel, "S6": s6_mittel, "S10": s10_mittel}
    summe = 0.0
    for s in ROUTEN[sku]:
        if s == "S11":
            summe += LACKZEIT[sku].mittel
        elif s in frei:
            summe += frei[s]
        else:
            zeit = STATIONEN[s].zeit
            assert zeit is not None
            summe += zeit.mittel
    return summe
