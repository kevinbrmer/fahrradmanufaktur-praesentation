"""Gemeinsame Testvorgaben: Modellbau mit festem Platzhalter statt des gespeicherten Suchergebnisses.

Das echte gespeicherte Ergebnis der Kombinationssuche entsteht erst aus dem stundenlangen AnyLogic-Lauf. Die
Strukturtests sollen davon unabhängig sein, deshalb zeigt szenarien.GESPEICHERT hier auf eine Testdatei.
"""
from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

import pytest

from gruppenprojekt.modell import szenarien as sz

GESPEICHERT_TEST: dict[str, object] = {
    "datum": "01.12.2026", "stunden": 3.1, "tab1": [["1", "Pool 7 · Absatzgrenze", "32.544"]], "fazit1": "Fazit eins",
    "tab2": [["Ist-Zustand", "22.686 ± 120", "—"]], "fazit2": "Fazit zwei",
    "tab3": [["Regel FIFO", "-500 ± 80", "gesichert schlechter"]], "fazit3": "Fazit drei"}


@pytest.fixture(scope="session", autouse=True)
def gespeichertes_suchergebnis_fuer_tests(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Path]:
    datei = tmp_path_factory.mktemp("suche") / "gespeichert.json"
    datei.write_text(json.dumps(GESPEICHERT_TEST, ensure_ascii=False), encoding="utf-8")
    alt = sz.GESPEICHERT
    sz.GESPEICHERT = datei
    yield datei
    sz.GESPEICHERT = alt
