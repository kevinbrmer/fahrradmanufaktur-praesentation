"""Unabhängige ereignisdiskrete Referenz der Fahrradmanufaktur, Zeiten in echten Minuten.

KI-gestützt erstellt. Kein AnyLogic-Lauf. Regeln: ../quellen/regelkatalog.md.
Zahlen und gewählte Verteilungen werden aus Paket 1 importiert.
"""
from __future__ import annotations

import heapq
import random
import statistics
import sys
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "eingangsdaten"))
import daten as d  # noqa: E402
import verteilungen as v  # noqa: E402


@dataclass(frozen=True)
class Parameter:
    pool: int = d.POOL
    wip: tuple[int, int, int] = (3, 3, 3)
    zusatzpersonen: frozenset[str] = frozenset()
    zweiter_arbeitsplatz: str | None = None
    zweite_kabine: bool = False
    zweiter_stapler: bool = False
    puffer_10: bool = False
    prioritaet: str = "fifo"
    s3_s6: str = "dreieck"
    s10: str = "gamma"
    materialfaktor: float = 1.0   # Sensitivität (Paket 5): Materialpreise × Faktor
    lackfaktor: float = 1.0       # Sensitivität (Paket 5): Bearbeitungszeit S11 × Faktor
    fuell_min: float = 12.0       # DB Folie 3: Auffüllen am Ende des Entladens (5+1+5+1); 11 = zu Beginn

    def __post_init__(self) -> None:
        if type(self.pool) is not int or self.pool < 1:
            raise ValueError("Pool muss eine ganze Zahl ab 1 sein")
        if len(self.wip) != 3 or any(type(w) is not int or not 3 <= w <= 6 for w in self.wip):
            raise ValueError("WIP verlangt je SKU eine ganze Zahl von 3 bis 6")
        if self.zweiter_arbeitsplatz is not None and self.zweiter_arbeitsplatz not in set(d.STATIONEN) - {"S11"}:
            raise ValueError("Zweiter Arbeitsplatz nur S1 bis S10")
        if not self.zusatzpersonen <= set(d.STATIONEN):
            raise ValueError("Unbekannte Station für Zusatzperson")
        if self.prioritaet not in {"fifo", "kuerzeste", "db_lackminute", "absatz"}:
            raise ValueError("Unbekannte Priorität")
        if self.s3_s6 not in {"konstant", "dreieck", "gleichverteilt", "erlang2", "exponentiell"}:
            raise ValueError("Unbekannte S3/S6-Verteilung")
        if self.s10 not in {"gamma", "empirisch", "konstant"}:
            raise ValueError("Unbekannte S10-Verteilung")
        for name in ("materialfaktor", "lackfaktor"):
            wert = getattr(self, name)
            if type(wert) not in (int, float) or not 0.5 <= wert <= 1.5:
                raise ValueError(f"{name} verlangt eine Zahl von 0,5 bis 1,5")

    @property
    def zusatzkosten(self) -> float:
        return (len(self.zusatzpersonen) * d.MASSNAHMEN_EUR["zusatzperson"]
                + (d.MASSNAHMEN_EUR["zweiter_arbeitsplatz"] if self.zweiter_arbeitsplatz else 0)
                + self.zweite_kabine * d.MASSNAHMEN_EUR["zweite_kabine"]
                + self.zweiter_stapler * d.MASSNAHMEN_EUR["zweiter_stapler"]
                + self.puffer_10 * d.MASSNAHMEN_EUR["puffer_10"])


def bewerten(zeiten: dict[str, list[float]], p: Parameter, abgeschlossene_auftraege: int) -> dict[str, Any]:
    """R22–R27: nur die ersten 30 fertigen Fahrräder je SKU tragen Erlös und HK."""
    materialfaktor = p.materialfaktor
    verkauft = {sku: min(len(zeiten[sku]), d.ABSATZGRENZE) for sku in d.SKUS}
    erloes = sum(verkauft[sku] * d.PREIS[sku] for sku in d.SKUS)
    hk = sum((d.materialkosten(sku) * materialfaktor + t * d.MASCHINE_EUR_H / 60)
             * d.GEMEINKOSTENFAKTOR
             for sku in d.SKUS for t in zeiten[sku][:d.ABSATZGRENZE])
    personal = d.personalkosten(p.pool)
    logistik = abgeschlossene_auftraege * d.LOGISTIK_EUR_AUFTRAG
    return {"verkauft": verkauft, "erloes": erloes, "herstellkosten": hk,
            "personal": personal, "logistik": logistik, "zusatz": p.zusatzkosten,
            "schicht_db": erloes - hk - personal - logistik - p.zusatzkosten}


@dataclass
class Fahrrad:
    nummer: int
    sku: str
    start: float
    schritt: int = 0
    bearbeitungszeit: float = 0.0


@dataclass
class Zustand:
    name: str
    bestand: int
    kapazitaet: int = 1
    aktiv: int = 0
    reserviert: int = 0
    offen: bool = False
    queue: list[Fahrrad] = field(default_factory=list)
    busy: float = 0.0


class Simulation:
    """Ereignisliste statt Zeitraster. Gleichzeitige Ereignisse folgen ihrer Einplanungsfolge.

    Eine Personalanfrage reserviert einen Stationsplatz und Materialverfügbarkeit, verbraucht
    aber noch kein Material. Entnahme und Auswahl des Fahrrads erfolgen erst beim Arbeitsstart.
    Dadurch funktionieren auch zwei Plätze und dynamische Lackprioritäten ohne Überbuchung.
    """

    def __init__(self, seed: int, parameter: Parameter | None = None, *,
                 mittelzeiten: bool = False, protokoll: bool = False) -> None:
        self.p = parameter or Parameter()
        self.seed = seed
        self.rng = random.Random(seed)
        self.mittelzeiten = mittelzeiten
        self.mit_protokoll = protokoll
        self.protokoll: list[dict[str, Any]] = []
        self.t = 0.0
        self.seq = 0
        self.rad_nr = 0
        self.events: list[tuple[float, int, Callable[[], None]]] = []
        self.puffer = 10 if self.p.puffer_10 else d.PUFFER_ZYKLEN
        self.stationen = {name: Zustand(name, st.menge * self.puffer,
            2 if name == self.p.zweiter_arbeitsplatz or name == "S11" and self.p.zweite_kabine else 1)
            for name, st in d.STATIONEN.items()}
        self.lack_gestartet = {sku: 0 for sku in d.SKUS}
        self.wip = {sku: 0 for sku in d.SKUS}
        self.gestartet = {sku: 0 for sku in d.SKUS}
        self.fertig_zeiten: dict[str, list[float]] = {sku: [] for sku in d.SKUS}
        self.durchlaufzeiten: dict[str, list[float]] = {sku: [] for sku in d.SKUS}
        self.person_frei = self.p.pool
        self.anfragen: deque[Zustand] = deque()
        self.staplerzahl = 2 if self.p.zweiter_stapler else 1
        self.stapler_frei = self.staplerzahl
        self.auftraege: deque[Zustand] = deque()
        self.abgeschlossen = 0
        self.personal_busy = 0.0
        self.stapler_busy = 0.0
        self.max_wip = {sku: 0 for sku in d.SKUS}
        self.max_station = {s: 0 for s in self.stationen}
        self.max_personal = 0
        self.min_bestand = self.puffer
        self.max_offen = 0
        self.gelaufen = False

    def log(self, art: str, rad: Fahrrad | None = None, **werte: Any) -> None:
        if self.mit_protokoll:
            self.protokoll.append({"zeit": self.t, "art": art,
                **({"rad": rad.nummer, "sku": rad.sku} if rad else {}), **werte})

    def nach(self, dauer: float, aktion: Callable[[], None]) -> None:
        self.seq += 1
        heapq.heappush(self.events, (self.t + dauer, self.seq, aktion))

    def zeit(self, station: str, sku: str) -> float:
        if station == "S11":
            z = d.LACKZEIT[sku]
            return (z.mittel if self.mittelzeiten else self.rng.triangular(z.minimum, z.maximum, z.modus)) * self.p.lackfaktor
        elif station in ("S3", "S6"):
            m = d.STATIONEN[station].mittel_vorgabe
            assert m is not None
            if self.mittelzeiten or self.p.s3_s6 == "konstant":
                return m
            if self.p.s3_s6 == "gleichverteilt":
                return self.rng.uniform(0.8 * m, 1.2 * m)
            if self.p.s3_s6 == "erlang2":
                return self.rng.gammavariate(2, m / 2)
            if self.p.s3_s6 == "exponentiell":
                return self.rng.expovariate(1 / m)
            z = v.FESTLEGUNG[station]
        elif station == "S10":
            if self.p.s10 == "konstant":
                return statistics.fmean(d.S10_MESSREIHE)
            if self.p.s10 == "empirisch":
                return statistics.fmean(d.S10_MESSREIHE) if self.mittelzeiten else self.rng.choice(d.S10_MESSREIHE)
            return v.S10.mittel if self.mittelzeiten else v.S10.minimum + self.rng.gammavariate(v.S10.alpha, v.S10.beta)
        else:
            z = d.STATIONEN[station].zeit
            assert z is not None
        return z.mittel if self.mittelzeiten else self.rng.triangular(z.minimum, z.maximum, z.modus)

    def einsteuern(self, sku: str) -> None:
        limit = self.p.wip[d.SKUS.index(sku)]
        while self.wip[sku] < limit:
            self.rad_nr += 1
            self.wip[sku] += 1
            self.gestartet[sku] += 1
            self.max_wip[sku] = max(self.max_wip[sku], self.wip[sku])
            rad = Fahrrad(self.rad_nr, sku, self.t)
            self.log("einsteuerung", rad, wip=self.wip[sku])
            self.ankunft(rad)

    def ankunft(self, rad: Fahrrad) -> None:
        st = self.stationen[d.ROUTEN[rad.sku][rad.schritt]]
        st.queue.append(rad)
        self.log("ankunft", rad, station=st.name)
        self.anfordern(st)

    def anfordern(self, st: Zustand) -> None:
        menge = d.STATIONEN[st.name].menge
        while st.aktiv + st.reserviert < st.kapazitaet and len(st.queue) > st.reserviert:
            if menge and st.bestand < (st.reserviert + 1) * menge:
                break
            st.reserviert += 1
            self.anfragen.append(st)
        self.personal_verteilen()

    def personal_verteilen(self) -> None:
        # FIFO ohne Überholen auch bei einer Anfrage nach zwei Personen (M1).
        while self.anfragen:
            st = self.anfragen[0]
            bedarf = 2 if st.name in self.p.zusatzpersonen else 1
            if self.person_frei < bedarf:
                break
            self.anfragen.popleft()
            st.reserviert -= 1
            self.person_frei -= bedarf
            self.beginnen(st, bedarf)

    def waehlen(self, queue: list[Fahrrad]) -> Fahrrad:
        """Dynamische S11-Auswahl bei Arbeitsstart. Gleiche Priorität bleibt FIFO.

        DB je Lackierminute nutzt erwartete, nicht gezogene Bearbeitungszeiten.
        Absatzregel berücksichtigt fertige UND bereits lackierte Fahrräder, damit die
        nachgelagerten Stationen die 30er-Grenze nicht unbemerkt überfüllen.
        """
        def schluessel(rad: Fahrrad) -> tuple[float, float]:
            # Sensitivität: Lackierzeit und Materialpreise gelten auch für die Planung der Reihenfolge.
            m = d.LACKZEIT[rad.sku].mittel * self.p.lackfaktor
            if self.p.prioritaet == "kuerzeste":
                return (0, m)
            zeit = (d.mittlere_bearbeitungszeit(rad.sku, s3_mittel=6, s6_mittel=8, s10_mittel=v.S10.mittel)
                    + d.LACKZEIT[rad.sku].mittel * (self.p.lackfaktor - 1))
            for name in self.p.zusatzpersonen.intersection(d.ROUTEN[rad.sku]):
                if name == "S11":
                    z = m
                elif name in ("S3", "S6"):
                    z = d.STATIONEN[name].mittel_vorgabe
                elif name == "S10":
                    z = v.S10.mittel
                else:
                    z = d.STATIONEN[name].zeit.mittel
                assert z is not None
                zeit -= z * (1 - d.ZUSATZPERSON_FAKTOR)
            db = d.PREIS[rad.sku] - (d.materialkosten(rad.sku) * self.p.materialfaktor
                                     + zeit * d.MASCHINE_EUR_H / 60) * d.GEMEINKOSTENFAKTOR
            lack = m * (d.ZUSATZPERSON_FAKTOR if "S11" in self.p.zusatzpersonen else 1)
            deckung = -db / lack
            if self.p.prioritaet == "absatz":
                return (float(self.lack_gestartet[rad.sku] >= d.ABSATZGRENZE), deckung)
            return (0, deckung)

        if self.p.prioritaet == "fifo":
            return queue.pop(0)
        rad = min(queue, key=schluessel)
        queue.remove(rad)
        return rad

    def beginnen(self, st: Zustand, bedarf: int) -> None:
        rad = self.waehlen(st.queue) if st.name == "S11" else st.queue.pop(0)
        if st.name == "S11":
            self.lack_gestartet[rad.sku] += 1
        st.aktiv += 1
        self.max_station[st.name] = max(self.max_station[st.name], st.aktiv)
        self.max_personal = max(self.max_personal, self.p.pool - self.person_frei)
        st.bestand -= d.STATIONEN[st.name].menge
        self.min_bestand = min(self.min_bestand, st.bestand)
        assert st.bestand >= 0
        dauer = self.zeit(st.name, rad.sku)
        if st.name in self.p.zusatzpersonen:
            dauer *= d.ZUSATZPERSON_FAKTOR
        rad.bearbeitungszeit += dauer
        anteil = max(0.0, min(dauer, d.SCHICHT_MIN - self.t))
        st.busy += anteil
        self.personal_busy += bedarf * anteil
        self.log("start", rad, station=st.name, dauer=dauer, personen=bedarf, bestand=st.bestand)
        self.bestellen(st)
        self.nach(dauer, lambda: self.bearbeitet(st, rad, bedarf))

    def bearbeitet(self, st: Zustand, rad: Fahrrad, bedarf: int) -> None:
        st.aktiv -= 1
        self.person_frei += bedarf
        self.log("ende", rad, station=st.name)
        self.personal_verteilen()
        letzter = rad.schritt == len(d.ROUTEN[rad.sku]) - 1
        weg = d.STATIONEN[st.name].wegezeit
        rad.schritt += 1
        self.nach(weg, lambda: self.im_lager(rad) if letzter else self.ankunft(rad))
        self.anfordern(st)

    def im_lager(self, rad: Fahrrad) -> None:
        self.fertig_zeiten[rad.sku].append(rad.bearbeitungszeit)
        self.durchlaufzeiten[rad.sku].append(self.t - rad.start)
        self.log("fertig", rad, bearbeitungszeit=rad.bearbeitungszeit, durchlaufzeit=self.t - rad.start)
        self.wip[rad.sku] -= 1
        self.einsteuern(rad.sku)

    def bestellen(self, st: Zustand) -> None:
        menge = d.STATIONEN[st.name].menge
        if menge and st.bestand <= d.BESTELLPUNKT_ZYKLEN * menge and not st.offen:
            st.offen = True
            self.max_offen = max(self.max_offen, 1)
            self.auftraege.append(st)
            self.log("bestellung", station=st.name)
            self.stapler_starten()

    def stapler_starten(self) -> None:
        while self.stapler_frei and self.auftraege:
            st = self.auftraege.popleft()
            self.stapler_frei -= 1
            self.stapler_busy += min(d.STAPLER_AUFTRAG_MIN, d.SCHICHT_MIN - self.t)
            self.log("stapler_start", station=st.name)
            self.nach(self.p.fuell_min, lambda st=st: self.fuellen(st))  # DB Folie 3, A3
            self.nach(d.STAPLER_AUFTRAG_MIN, lambda st=st: self.stapler_zurueck(st))

    def fuellen(self, st: Zustand) -> None:
        st.bestand = self.puffer * d.STATIONEN[st.name].menge
        self.log("fuellung", station=st.name, bestand=st.bestand)
        self.anfordern(st)

    def stapler_zurueck(self, st: Zustand) -> None:
        self.abgeschlossen += 1
        self.stapler_frei += 1
        st.offen = False  # Auftrag bleibt bis zur Rückkehr offen, nicht nur bis zum Auffüllen.
        self.log("stapler_ende", station=st.name)
        self.bestellen(st)  # Falls während der Rückfahrt die Bestellgrenze wieder erreicht wurde.
        self.stapler_starten()

    def run(self) -> dict[str, Any]:
        if self.gelaufen:
            raise RuntimeError("Eine Simulation darf nur einmal gestartet werden")
        self.gelaufen = True
        for sku in d.SKUS:
            self.einsteuern(sku)
        while self.events and self.events[0][0] <= d.SCHICHT_MIN:
            self.t, _, aktion = heapq.heappop(self.events)
            aktion()
        self.t = d.SCHICHT_MIN
        return {"seed": self.seed, "zeit_min": self.t,
            "produziert": {s: len(z) for s, z in self.fertig_zeiten.items()},
            "bearbeitungszeiten_fertig": self.fertig_zeiten,
            "durchlaufzeiten": self.durchlaufzeiten,
            "durchlaufzeit_mittel": {s: statistics.fmean(z) if z else None for s, z in self.durchlaufzeiten.items()},
            "gestartet": self.gestartet, "wip_ende": self.wip,
            "max_wip": self.max_wip, "max_station": self.max_station,
            "max_personal": self.max_personal, "min_bestand": self.min_bestand,
            "max_offene_auftraege": self.max_offen,
            "station_busy_min": {s: st.busy for s, st in self.stationen.items()},
            "personal_busy_min": self.personal_busy,
            "auslastung_station": {s: st.busy / (st.kapazitaet * d.SCHICHT_MIN) for s, st in self.stationen.items()},
            "auslastung_personal": self.personal_busy / (self.p.pool * d.SCHICHT_MIN),
            "auslastung_stapler": self.stapler_busy / (self.staplerzahl * d.SCHICHT_MIN),
            "auftraege_abgeschlossen": self.abgeschlossen,
            "kosten": bewerten(self.fertig_zeiten, self.p, self.abgeschlossen),
            "protokoll": self.protokoll}
