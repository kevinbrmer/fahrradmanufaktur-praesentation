"""Anpassung einer Verteilung an die Messreihe S10 (DB Folie 7).

Vorgehen:
1. Kennzahlen, Trend- und Unabhängigkeitsprüfung der Messreihe.
2. Maximum-Likelihood-Anpassung (MLE) je Kandidat. MLE wählt die Parameter, unter denen die
   beobachteten Werte am wahrscheinlichsten sind.
3. Güte: AIC (Informationskriterium, bestraft zusätzliche Parameter), Kolmogorov-Smirnov (KS,
   größter Abstand der Verteilungsfunktionen), Anderson-Darling (AD, gewichtet die Ränder stärker)
   und Chi-Quadrat über Klassen gleicher Wahrscheinlichkeit.
4. Weil die Parameter aus denselben Daten geschätzt werden, sind die Standard-p-Werte von KS und
   AD zu optimistisch. Die p-Werte kommen deshalb aus einem parametrischen Bootstrap: Stichproben
   aus der angepassten Verteilung ziehen, auf 0,1 min runden wie die Messreihe, neu anpassen und
   die Teststatistik vergleichen.

Aufruf: python3 anpassung_s10.py [--bootstrap 1000] [--seed 20261118]
Schreibt nach ergebnisse/: s10_anpassung.json, s10_histogramm.png, s10_qq.png, s10_cdf.png.
"""
from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy import stats  # noqa: E402

import daten  # noqa: E402

AUSGABE = Path(__file__).resolve().parent / "ergebnisse"


@dataclass(frozen=True)
class Kandidat:
    schluessel: str
    name: str
    verteilung: Any  # scipy.stats rv_continuous
    fest: dict[str, float]  # festgehaltene Parameter, z. B. {"floc": 0}


KANDIDATEN: tuple[Kandidat, ...] = (
    Kandidat("normal", "Normal", stats.norm, {}),
    Kandidat("lognormal", "Lognormal", stats.lognorm, {"floc": 0.0}),
    Kandidat("lognormal_versch", "Lognormal, verschoben", stats.lognorm, {}),
    Kandidat("gamma", "Gamma", stats.gamma, {"floc": 0.0}),
    Kandidat("gamma_versch", "Gamma, verschoben", stats.gamma, {}),
    Kandidat("weibull", "Weibull", stats.weibull_min, {"floc": 0.0}),
    Kandidat("weibull_versch", "Weibull, verschoben", stats.weibull_min, {}),
)


@dataclass
class Ergebnis:
    schluessel: str
    name: str
    parameter: list[float]
    anzahl_parameter: int
    loglik: float
    aic: float
    ks: float
    ks_p_bootstrap: float
    ad: float
    ad_p_bootstrap: float
    chi2: float
    chi2_df: int
    chi2_p: float
    mittel: float
    std: float
    minimum_theoretisch: float
    p_ueber_25: float
    p_ueber_30: float
    quantil_99: float
    anylogic: str | None


def anderson_darling(x_sortiert: np.ndarray, cdf: np.ndarray) -> float:
    """A² = −n − (1/n) Σ (2i−1) [ln F(x_i) + ln(1 − F(x_{n+1−i}))]."""
    n = len(x_sortiert)
    f = np.clip(cdf, 1e-12, 1 - 1e-12)
    i = np.arange(1, n + 1)
    return float(-n - np.sum((2 * i - 1) * (np.log(f) + np.log(1 - f[::-1]))) / n)


def anpassen(k: Kandidat, x: np.ndarray) -> tuple[float, ...]:
    return tuple(float(p) for p in k.verteilung.fit(x, **k.fest))


def statistiken(k: Kandidat, x: np.ndarray, p: tuple[float, ...]) -> tuple[float, float]:
    xs = np.sort(x)
    cdf = k.verteilung.cdf(xs, *p)
    ks = float(stats.kstest(xs, k.verteilung.cdf, args=p).statistic)
    return ks, anderson_darling(xs, cdf)


def chi_quadrat(k: Kandidat, x: np.ndarray, p: tuple[float, ...], klassen: int = 7) -> tuple[float, int, float]:
    """Klassen gleicher Wahrscheinlichkeit, erwartete Häufigkeit n/klassen ≥ 5."""
    grenzen = k.verteilung.ppf(np.linspace(0, 1, klassen + 1), *p)
    beob = np.histogram(x, bins=grenzen)[0]
    erw = np.full(klassen, len(x) / klassen)
    chi2 = float(np.sum((beob - erw) ** 2 / erw))
    df = klassen - 1 - (len(p) - len(k.fest))
    return chi2, df, float(stats.chi2.sf(chi2, df))


def bootstrap_p(k: Kandidat, p: tuple[float, ...], ks0: float, ad0: float, n: int, b: int,
                rng: np.random.Generator) -> tuple[float, float]:
    ks_hoeher = ad_hoeher = gueltig = 0
    for _ in range(b):
        y = np.round(k.verteilung.rvs(*p, size=n, random_state=rng), 1)
        try:
            q = anpassen(k, y)
            ks, ad = statistiken(k, y, q)
        except Exception:  # noqa: BLE001  seltene Fehlanpassung im Bootstrap überspringen
            continue
        if not (math.isfinite(ks) and math.isfinite(ad)):
            continue
        gueltig += 1
        ks_hoeher += ks >= ks0
        ad_hoeher += ad >= ad0
    return (ks_hoeher + 1) / (gueltig + 1), (ad_hoeher + 1) / (gueltig + 1)


def anylogic_ausdruck(k: Kandidat, p: tuple[float, ...]) -> str | None:
    """Übersetzt scipy-Parameter in die AnyLogic-Signatur (Hilfe, abgerufen 2026-11-18).

    lognormal(mu, sigma, min): mu, sigma der eingeschlossenen Normalverteilung → mu = ln(scale)
    gamma(alpha, beta, min): alpha Form, beta Skala
    weibull(alpha, beta, min): alpha Form, beta Skala
    normal(sigma, mean): AnyLogic-Reihenfolge Streuung vor Mittelwert
    """
    if k.verteilung is stats.lognorm:
        s, loc, scale = p
        return f"lognormal({math.log(scale):.6f}, {s:.6f}, {loc:.6f})"
    if k.verteilung is stats.gamma:
        a, loc, scale = p
        return f"gamma({a:.6f}, {scale:.6f}, {loc:.6f})"
    if k.verteilung is stats.weibull_min:
        c, loc, scale = p
        return f"weibull({c:.6f}, {scale:.6f}, {loc:.6f})"
    if k.verteilung is stats.norm:
        loc, scale = p
        return f"normal({scale:.6f}, {loc:.6f})"
    return None


def kennzahlen(x: np.ndarray) -> dict[str, float]:
    lag1 = float(np.corrcoef(x[:-1], x[1:])[0, 1])
    trend = stats.spearmanr(np.arange(len(x)), x)
    # Wald-Wolfowitz-Lauftest um den Median (Zufälligkeit der Reihenfolge)
    med = float(np.median(x))
    zeichen = [v > med for v in x if v != med]
    laeufe = 1 + sum(a != b for a, b in zip(zeichen, zeichen[1:]))
    n1 = sum(zeichen)
    n2 = len(zeichen) - n1
    mu = 2 * n1 * n2 / (n1 + n2) + 1
    var = (mu - 1) * (mu - 2) / (n1 + n2 - 1)
    z = (laeufe - mu) / math.sqrt(var)
    return {
        "n": float(len(x)),
        "mittel": float(x.mean()),
        "std": float(x.std(ddof=1)),
        "variationskoeffizient": float(x.std(ddof=1) / x.mean()),
        "median": med,
        "minimum": float(x.min()),
        "maximum": float(x.max()),
        "q25": float(np.percentile(x, 25)),
        "q75": float(np.percentile(x, 75)),
        "schiefe": float(stats.skew(x, bias=False)),
        "exzess": float(stats.kurtosis(x, bias=False)),
        "anteil_ueber_25": float(np.mean(x > 25)),
        "autokorrelation_lag1": lag1,
        "spearman_trend_rho": float(trend.statistic),
        "spearman_trend_p": float(trend.pvalue),
        "laeufe": float(laeufe),
        "laeufe_z": float(z),
        "laeufe_p": float(2 * stats.norm.sf(abs(z))),
    }


def auswerten(b: int, seed: int) -> dict[str, Any]:
    x = np.array(daten.S10_MESSREIHE)
    rng = np.random.default_rng(seed)
    ergebnisse: list[Ergebnis] = []
    for k in KANDIDATEN:
        p = anpassen(k, x)
        ll = float(k.verteilung.logpdf(x, *p).sum())
        anz = len(p) - len(k.fest)
        ks, ad = statistiken(k, x, p)
        ks_p, ad_p = bootstrap_p(k, p, ks, ad, len(x), b, rng)
        chi2, df, chi2_p = chi_quadrat(k, x, p)
        ergebnisse.append(Ergebnis(
            schluessel=k.schluessel, name=k.name, parameter=list(p), anzahl_parameter=anz,
            loglik=ll, aic=2 * anz - 2 * ll, ks=ks, ks_p_bootstrap=ks_p, ad=ad, ad_p_bootstrap=ad_p,
            chi2=chi2, chi2_df=df, chi2_p=chi2_p,
            mittel=float(k.verteilung.mean(*p)), std=float(k.verteilung.std(*p)),
            minimum_theoretisch=float(k.verteilung.support(*p)[0]),
            p_ueber_25=float(k.verteilung.sf(25, *p)), p_ueber_30=float(k.verteilung.sf(30, *p)),
            quantil_99=float(k.verteilung.ppf(0.99, *p)),
            anylogic=anylogic_ausdruck(k, p),
        ))
    return {
        "quelle": "Datenblatt_SoeS_Typ_7.pdf, Folie 7",
        "bootstrap": b,
        "seed": seed,
        "kennzahlen": kennzahlen(x),
        "kandidaten": [asdict(e) for e in ergebnisse],
    }


def zeichnen(ergebnis: dict[str, Any], ausgabe: Path) -> None:
    x = np.sort(np.array(daten.S10_MESSREIHE))
    nach_schluessel = {k.schluessel: k for k in KANDIDATEN}
    zeigen = ["normal", "lognormal_versch", "gamma_versch", "weibull_versch"]
    params = {e["schluessel"]: tuple(e["parameter"]) for e in ergebnis["kandidaten"]}
    gitter = np.linspace(12, 32, 400)

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.hist(x, bins=np.arange(14, 29.5, 1.0), density=True, color="#d9d9d9", edgecolor="#555555",
            label="Messreihe S10 (n = 50)")
    for s in zeigen:
        k = nach_schluessel[s]
        ax.plot(gitter, k.verteilung.pdf(gitter, *params[s]), label=k.name, linewidth=1.8)
    ax.set_xlabel("Bearbeitungszeit S10 in Minuten")
    ax.set_ylabel("Dichte")
    ax.set_title("S10 Verkabelung: Histogramm und angepasste Verteilungen")
    ax.legend()
    fig.tight_layout()
    fig.savefig(ausgabe / "s10_histogramm.png", dpi=150)
    plt.close(fig)

    fig, achsen = plt.subplots(1, len(zeigen), figsize=(14, 4), sharex=True, sharey=True)
    pp = (np.arange(1, len(x) + 1) - 0.5) / len(x)
    for ax, s in zip(achsen, zeigen):
        k = nach_schluessel[s]
        q = k.verteilung.ppf(pp, *params[s])
        ax.scatter(q, x, s=12, color="#333333")
        ax.plot([13, 30], [13, 30], color="#c0392b", linewidth=1)
        ax.set_title(k.name, fontsize=10)
        ax.set_xlabel("theoretisches Quantil")
    achsen[0].set_ylabel("Messwert")
    fig.suptitle("QQ-Diagramme S10: Punkte auf der Diagonale = gute Anpassung")
    fig.tight_layout()
    fig.savefig(ausgabe / "s10_qq.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.step(x, np.arange(1, len(x) + 1) / len(x), where="post", color="#333333",
            label="empirisch", linewidth=1.5)
    for s in zeigen:
        k = nach_schluessel[s]
        ax.plot(gitter, k.verteilung.cdf(gitter, *params[s]), label=k.name, linewidth=1.3)
    ax.set_xlabel("Bearbeitungszeit S10 in Minuten")
    ax.set_ylabel("Verteilungsfunktion")
    ax.legend()
    fig.tight_layout()
    fig.savefig(ausgabe / "s10_cdf.png", dpi=150)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bootstrap", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=20261118)
    a = ap.parse_args()
    AUSGABE.mkdir(exist_ok=True)
    erg = auswerten(a.bootstrap, a.seed)
    (AUSGABE / "s10_anpassung.json").write_text(json.dumps(erg, indent=2, ensure_ascii=False), encoding="utf-8")
    zeichnen(erg, AUSGABE)
    print(json.dumps(erg["kennzahlen"], indent=1))
    kopf = f"{'Kandidat':24s} {'k':>2s} {'AIC':>7s} {'KS':>6s} {'p_KS':>6s} {'AD':>6s} {'p_AD':>6s} {'Chi2':>6s} {'df':>2s} {'p_Chi2':>6s} {'Mittel':>6s} {'Std':>5s} {'min':>6s} {'P>25':>6s} {'Q99':>6s}"
    print(kopf)
    for e in erg["kandidaten"]:
        print(f"{e['name']:24s} {e['anzahl_parameter']:2d} {e['aic']:7.2f} {e['ks']:6.3f} {e['ks_p_bootstrap']:6.3f} "
              f"{e['ad']:6.3f} {e['ad_p_bootstrap']:6.3f} {e['chi2']:6.2f} {e['chi2_df']:2d} {e['chi2_p']:6.3f} "
              f"{e['mittel']:6.2f} {e['std']:5.2f} {e['minimum_theoretisch']:6.2f} {e['p_ueber_25']:6.3f} {e['quantil_99']:6.2f}")


if __name__ == "__main__":
    main()
