"""Festlegungen der Gruppe für die Stationen ohne vorgegebene Verteilung (Annahmen A1, A2).

Herleitung und Begründung: `verteilungen.md`. Zahlen der S10-Anpassung: `ergebnisse/s10_anpassung.json`
(erzeugt von `anpassung_s10.py`).
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Final

import numpy as np

import daten as d

# --- S3 und S6 (A1) ------------------------------------------------------------------------

MUSTER: Final[tuple[float, float, float]] = (0.8, 0.95, 1.25)  # min / modus / max als Vielfaches des Mittels


def stationen_im_muster(toleranz: float = 0.01) -> list[str]:
    """Stationen, deren Dreieck dem Muster 0,8 / 0,95 / 1,25 × Mittel folgt (Abweichung je Faktor ≤ toleranz)."""
    treffer: list[str] = []
    for name, st in d.STATIONEN.items():
        z = st.zeit
        if z is None:
            continue
        ist = (z.minimum, z.modus, z.maximum)
        if all(abs(a / z.mittel - f) <= toleranz for a, f in zip(ist, MUSTER)):
            treffer.append(name)
    return sorted(treffer, key=lambda s: int(s[1:]))


def dreieck_nach_muster(mittel: float) -> d.Dreieck:
    a = round(MUSTER[0] * mittel, 1)
    b = round(MUSTER[2] * mittel, 1)
    c = round(3 * mittel - a - b, 1)  # Modus so, dass der Mittelwert exakt erhalten bleibt
    return d.Dreieck(a, c, b)


@dataclass(frozen=True)
class Alternative:
    name: str
    mittel: float
    vk: float  # Variationskoeffizient = Standardabweichung / Mittelwert
    anylogic: str


def _vk_dreieck(z: d.Dreieck) -> float:
    a, c, b = z.minimum, z.modus, z.maximum
    var = (a * a + b * b + c * c - a * b - a * c - b * c) / 18
    return math.sqrt(var) / z.mittel


def alternativen(station: str) -> dict[str, Alternative]:
    """Vergleichsverteilungen mit gleichem Mittelwert für die Sensitivitätsanalyse (V3)."""
    m = d.STATIONEN[station].mittel_vorgabe
    assert m is not None
    dr = dreieck_nach_muster(m)
    return {
        "konstant": Alternative("konstant", m, 0.0, f"{m}"),
        "dreieck": Alternative("Dreieck (Festlegung)", dr.mittel, _vk_dreieck(dr), dr.anylogic()),
        "gleichverteilt": Alternative("gleichverteilt ±20 %", m, 0.4 / math.sqrt(12),
                                      f"uniform({round(0.8 * m, 1)}, {round(1.2 * m, 1)})"),
        "erlang2": Alternative("Erlang, 2 Phasen", m, 1 / math.sqrt(2), f"erlang({m / 2}, 2)"),
        "exponentiell": Alternative("exponentiell", m, 1.0, f"exponential({1 / m})"),
    }


# --- S10 (A2) ------------------------------------------------------------------------------

@dataclass(frozen=True)
class GammaVerschoben:
    """Gamma-Verteilung mit Form alpha, Skala beta und Untergrenze minimum."""

    alpha: float
    beta: float
    minimum: float

    @property
    def mittel(self) -> float:
        return self.minimum + self.alpha * self.beta

    @property
    def std(self) -> float:
        return math.sqrt(self.alpha) * self.beta

    @property
    def anylogic(self) -> str:
        return f"gamma({self.alpha}, {self.beta}, {self.minimum})"


FESTLEGUNG: Final[dict[str, d.Dreieck]] = {
    "S3": dreieck_nach_muster(6.0),
    "S6": dreieck_nach_muster(8.0),
}

# Maximum-Likelihood-Schätzung aus anpassung_s10.py (Seed 20261118), auf 4 Stellen gerundet.
S10: Final[GammaVerschoben] = GammaVerschoben(alpha=3.5213, beta=1.5019, minimum=13.7413)


# --- Ziehen nach AnyLogic-Definition (Prüfhilfe) --------------------------------------------

_AUSDRUCK = re.compile(r"^\s*(\w+)\(([^)]*)\)\s*$")


def ziehe_wie_anylogic(ausdruck: str, n: int, rng: np.random.Generator) -> np.ndarray:
    """Zieht n Werte so, wie die AnyLogic-Hilfe die Funktion definiert.

    Zweck: Parameterreihenfolge und -bedeutung der erzeugten Ausdrücke testen, ohne AnyLogic.
    Dass AnyLogic selbst so rechnet, belegt die native Probe P4.
    """
    t = _AUSDRUCK.match(ausdruck)
    if t is None:
        return np.full(n, float(ausdruck))
    f, args = t.group(1), [float(a) for a in t.group(2).split(",")]
    if f == "triangular":
        lo, hi, mode = args
        return rng.triangular(lo, mode, hi, n)
    if f == "uniform":
        return rng.uniform(args[0], args[1], n)
    if f == "exponential":
        lam = args[0]
        lo = args[1] if len(args) > 1 else 0.0
        return lo + rng.exponential(1 / lam, n)
    if f == "erlang":
        beta, m = args[0], int(args[1])
        lo = args[2] if len(args) > 2 else 0.0
        return lo + rng.gamma(m, beta, n)
    if f == "gamma":
        alpha, beta = args[0], args[1]
        lo = args[2] if len(args) > 2 else 0.0
        return lo + rng.gamma(alpha, beta, n)
    if f == "lognormal":
        mu, sigma, lo = args
        return lo + np.exp(rng.normal(mu, sigma, n))
    if f == "weibull":
        alpha, beta, lo = args
        return lo + beta * rng.weibull(alpha, n)
    raise ValueError(f"unbekannte Verteilung: {ausdruck}")
