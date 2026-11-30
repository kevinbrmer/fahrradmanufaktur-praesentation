"""Tests für die Statistikhelfer der Paket-4-Prüfung."""
from __future__ import annotations

import pytest
from scipy import stats

from gruppenprojekt.modell import verify_massnahmen as vm


def test_konfidenzintervall_wie_scipy() -> None:
    x = [float(i % 7) * 3.5 + i * 0.1 for i in range(30)]
    m, h = vm.ki(x)
    lo, hi = stats.t.interval(0.95, 29, loc=m, scale=stats.sem(x))
    assert m - h == pytest.approx(lo) and m + h == pytest.approx(hi)


def test_ki_nur_fuer_30_replikationen() -> None:
    with pytest.raises(AssertionError):
        vm.ki([1.0, 2.0, 3.0])


def test_welch_wie_scipy() -> None:
    a = [1.0, 2.0, 3.5, 4.0, 2.2]
    b = [2.0, 3.1, 4.4, 5.0, 3.3, 4.1]
    assert vm.welch(a, b) == pytest.approx(stats.ttest_ind(a, b, equal_var=False).statistic)
    assert vm.welch([2.0, 2.0], [2.0, 2.0]) == 0.0
