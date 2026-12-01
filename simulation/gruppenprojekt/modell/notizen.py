"""Beschreibungen der Prozessbausteine als kurze Arbeitsnotizen (ab Modell-v016, von der Gruppe gegengelesen).

Jede Notiz: Titelzeile, Stichpunkte, Regeln mit einem Satz Erklärung, „Danach:“ in Worten.
Quelle der Fakten: Regelkatalog (R, M) und Annahmen (A) in gruppenprojekt/quellen.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

REGEL: dict[str, str] = {
    "R3": "Gezählt wird nur, was bis Schichtende im Fertigwarenlager ankommt.",
    "R4": "Pro Typ dürfen nur so viele unfertige Räder gleichzeitig unterwegs sein, wie das WIP-Limit erlaubt.",
    "R5": "Jeder Typ hat seine eigene Linie, nur die Lackiererei S11 teilen sich alle drei.",
    "R6": "Eine Station bearbeitet normalerweise nur ein Rad gleichzeitig.",
    "R7": "Die Arbeit startet erst, wenn Platz frei ist, das Material da ist und eine Person frei ist.",
    "R8": "Vor jeder Station gibt es eine unbegrenzte Schlange, abgearbeitet wird nach FIFO.",
    "R9": "Die Bearbeitungszeiten sind Dreiecksverteilungen, Min, Modus und Max stehen im Datenblatt.",
    "R10": "In der Lackiererei hat jeder Typ seine eigene Bearbeitungszeit.",
    "R11": "Für S3 und S6 kennen wir nur den Mittelwert, die Verteilung mussten wir selbst wählen.",
    "R12": "Für S10 haben wir 50 Messwerte, daraus haben wir die Verteilung angepasst.",
    "R13": "Alle Leute kommen aus einem gemeinsamen Pool und können an jeder Station arbeiten.",
    "R14": "Eine Person ist nur während der Bearbeitung an eine Station gebunden.",
    "R15": "Die Räder fahren auf Schienen ohne Personal, mit festen Wegezeiten aus dem Datenblatt.",
    "R16": "Jede Station hat einen Materialpuffer für 5 Zyklen (S10: 75 Kabel, S11 braucht kein Material).",
    "R17": "Das Material wird beim Start der Bearbeitung aus dem Puffer genommen.",
    "R18": "Eine Station bestellt, wenn der Bestand nur noch für 2 Zyklen reicht und noch kein Auftrag offen ist.",
    "R19": "Eine Staplerfahrt Parkplatz, Zentrallager, Station, Parkplatz dauert immer 17 Minuten und füllt den Puffer ganz auf.",
    "R20": "Ist der Stapler unterwegs, warten die Aufträge in der Reihenfolge, in der sie reingekommen sind.",
    "R21": "Das Zentrallager hat unbegrenzt Material.",
    "R22": "Der Markt nimmt je Typ höchstens 30 Räder pro Schicht ab.",
    "R25": "Personalkosten sind Poolgröße mal 60 €/h mal 12 h, egal wie viel die Leute zu tun haben.",
    "R26": "Logistikkosten sind 20 € je abgeschlossenem Nachschubauftrag.",
    "M1": "Eine Zusatzperson an einer Station verkürzt die Zeit um 30 %, bindet dafür zwei Leute und kostet 900 €.",
    "M2": "Ein zweiter Arbeitsplatz erlaubt zwei Räder gleichzeitig mit voller Zeit, nur an einer Station und nicht in S11 (4.500 €).",
    "M3": "Eine zweite Lackierkabine erlaubt zwei Räder gleichzeitig in S11 (9.000 €).",
    "M4": "Ein zweiter Gabelstapler fährt parallel zum ersten (2.500 €).",
    "M5": "Das Pufferlager fasst 10 statt 5 Zyklen, bestellt wird weiter bei 2 Zyklen (1.200 €).",
    "M6": "Das WIP-Limit ist je Typ zwischen 3 und 6 frei einstellbar und kostet nichts.",
    "M7": "In der Lackiererei kann statt FIFO eine andere Reihenfolge gelten.",
    "M8": "Die Poolgröße ist frei wählbar, jede Person kostet 720 € pro Schicht.",
    "A1": "Für S3 und S6 nehmen wir eine Dreiecksverteilung nach dem Muster der anderen Stationen.",
    "A2": "Für S10 passt eine verschobene Gamma-Verteilung am besten zu den 50 Messwerten.",
    "A3": "Der Puffer wird am Ende des Entladens aufgefüllt, abgeschlossen ist der Auftrag erst am Parkplatz.",
    "A6": "Personal wechselt ohne Zeitverlust zwischen den Stationen.",
    "A7": "Sobald ein WIP-Platz frei wird, startet sofort das nächste Rad.",
    "A8": "Ein Rad zählt als unfertig, bis es im Fertigwarenlager ankommt, also inklusive der letzten Fahrt.",
    "A9": "Ob bestellt werden muss, wird direkt nach der Materialentnahme geprüft.",
    "A10": "Eine Person wird erst angefordert, wenn das Material da ist, sonst stünde sie ohne Material herum.",
    "A11": "Freie Personen gehen an die Station, die zuerst angefragt hat.",
    "A12": "Auf den Schienen ist unbegrenzt Platz, die Räder behindern sich nicht.",
}


@dataclass(frozen=True)
class Station:
    nr: int
    name: str
    zeit: str
    weg: int
    ziel: str
    ziel_block: str
    material: str


STATIONEN: dict[int, Station] = {s.nr: s for s in [
    Station(1, "Rahmenbau A", "Dreieck Min 6,4 / Modus 7,6 / Max 10,0 Minuten", 2, "S2 (Komponentenmontage A)", "warteS2", "1 Stück M1"),
    Station(2, "Komponentenmontage A", "Dreieck Min 5,6 / Modus 6,7 / Max 8,7 Minuten", 5, "der Lackiererei S11", "warteS11", "1 Stück M2"),
    Station(3, "Bremsen & Schaltung", "Dreieck Min 4,8 / Modus 5,7 / Max 7,5 Minuten (Mittel 6,0)", 1, "dem Fertigwarenlager Citybike", "wipEndeCity", "1 Stück M3"),
    Station(4, "Rahmenbau B", "Dreieck Min 7,2 / Modus 8,6 / Max 11,2 Minuten", 2, "S5 (Komponentenmontage B)", "warteS5", "1 Stück M4"),
    Station(5, "Komponentenmontage B", "Dreieck Min 6,4 / Modus 7,6 / Max 10,0 Minuten", 5, "der Lackiererei S11", "warteS11", "1 Stück M5"),
    Station(6, "Federung & Bremsen", "Dreieck Min 6,4 / Modus 7,6 / Max 10,0 Minuten (Mittel 8,0)", 1, "dem Fertigwarenlager Mountainbike", "wipEndeMtb", "1 Stück M6"),
    Station(7, "Rahmenbau C", "Dreieck Min 8,8 / Modus 10,5 / Max 13,7 Minuten", 2, "S8 (Motorinstallation)", "warteS8", "1 Stück M7"),
    Station(8, "Motorinstallation", "Dreieck Min 8,4 / Modus 10,8 / Max 16,8 Minuten", 5, "der Lackiererei S11", "warteS11", "1 Stück M8"),
    Station(9, "Batterie", "Dreieck Min 7,2 / Modus 8,6 / Max 11,2 Minuten", 2, "S10 (Verkabelung)", "warteS10", "1 Stück M9"),
    Station(10, "Verkabelung", "verschobene Gamma-Verteilung, mindestens 13,7 Minuten, im Mittel 19,0 Minuten", 2, "dem Fertigwarenlager E-Bike", "wipEndeEbike", "15 Kabel M10"),
    Station(11, "Lackiererei", "je Typ ein Dreieck: Citybike 8,1 / 9,0 / 9,9, Mountainbike 10,8 / 12,0 / 13,2, E-Bike 13,5 / 15,0 / 16,5 Minuten (Min / Modus / Max)", 5, "der eigenen Linie", "nachTyp", ""),
]}

TYPEN: dict[str, tuple[str, str, int, str]] = {
    # Kürzel: (Name, WIP-Variable, erste Station, Lager)
    "City": ("Citybike", "wipCity", 1, "lagerCity"),
    "Mtb": ("Mountainbike", "wipMtb", 4, "lagerMtb"),
    "Ebike": ("E-Bike", "wipEbike", 7, "lagerEbike"),
}


def notiz(titel: str, punkte: list[str], regeln: list[str], danach: str) -> str:
    zeilen = [titel] + [f"- {p}" for p in punkte] + [f"- {r}: {REGEL[r]}" for r in regeln]
    return "\n".join(zeilen + [danach if danach.startswith("Genutzt von") else f"Danach: {danach}"])


def station_notizen(s: Station) -> dict[str, str]:
    n = s.nr
    lack = n == 11
    k = f"S{n}"
    vor = (["Hier laufen alle drei Linien zusammen, das ist unser Engpass.",
            "Wer als Nächstes lackiert wird, entscheidet der Parameter regel, im Ist FIFO (Logik in waehleLack()).",
            "Material braucht S11 nicht."]
           if lack else
           ["Hier stehen die Räder, bis die Station frei ist. Wer zuerst kommt, ist zuerst dran.",
            f"Material pro Rad: {s.material}."])
    warte = notiz(f"Warteschlange vor {k} ({s.name})",
                  vor + [f"Die Freigabe steuern anfordern({n - 1}) und beginnen({n - 1})."],
                  ["R7", "R8", "M7"] if lack else ["R7", "R8", "A10"],
                  f"belegePerson{k} holt die Person aus dem Pool.")
    belege = notiz(f"{k}: Person aus dem Pool holen",
                   [f"Im Ist eine Person, mit Zusatzperson zwei.",
                    "Wer die nächste freie Person kriegt, rechnet personalVerteilen() vorher aus."],
                   ["R13", "A11", "M1"],
                   f"bearbeitung{k}, die eigentliche Arbeit.")
    punkte = [f"Dauer: {s.zeit}."]
    punkte.append("Die Zeit zieht ziehBearbeitungszeit() schon beim Arbeitsbeginn in beginnen(), der Block wartet sie "
                  "nur ab. So zählen Auslastung und Personal ab dem Start der Arbeit.")
    if not lack:
        punkte.append(f"Beim Start nimmt die Station {s.material} aus dem Puffer und prüft gleich danach, "
                      "ob sie nachbestellen muss.")
    if n in (3, 6):
        punkte.append("Für die Sensitivitätsanalyse kann man hier auf konstant oder gleichverteilt umschalten (Parameter s3s6).")
    if n == 10:
        punkte.append("Für die Sensitivitätsanalyse kann man auf die Messwerte selbst oder konstant umschalten (Parameter s10).")
    if lack:
        punkte.append("Für die Sensitivitätsanalyse lassen sich die Lackierzeiten mit lackfaktor strecken.")
    regeln = (["R9", "R11", "A1"] if n in (3, 6) else ["R12", "A2"] if n == 10 else ["R10"] if lack else ["R9"]) \
        + ["R6", "M1", "M3" if lack else "M2"]
    bearbeitung = notiz(f"{k} {s.name}: hier wird gearbeitet", punkte, regeln, f"gibPersonFrei{k}.")
    frei = notiz(f"{k}: Person wieder freigeben",
                 ["Die Person geht sofort zurück in den Pool, das Rad fährt ohne sie weiter.",
                  "Direkt danach bekommt die nächste wartende Station ihre Person."],
                 ["R14", "A6"], f"fahrt{'Nach'}{k}, das Rad fährt weiter.")
    if lack:
        fahrt = notiz("Schiene von der Lackiererei zurück",
                      ["Fahrzeit 5 Minuten.", "S11 ist wieder frei, sobald das Rad losfährt."],
                      ["R15", "A12"], "nachTyp schickt das Rad auf seine eigene Linie zurück.")
    else:
        fahrt = notiz(f"Schiene von {k} zu {s.ziel}",
                      [f"Fahrzeit {s.weg} {'Minute' if s.weg == 1 else 'Minuten'}.",
                       f"{k} ist wieder frei, sobald das Rad losfährt."],
                      ["R15", "A12"], f"{s.ziel_block}.")
    return {f"warte{k}": warte, f"belegePerson{k}": belege, f"bearbeitung{k}": bearbeitung,
            f"gibPersonFrei{k}": frei, f"fahrtNach{k}": fahrt}


def typ_notizen(kurz: str) -> dict[str, str]:
    name, wip, erste, lager = TYPEN[kurz]
    return {
        f"einsteuerung{kurz}": notiz(f"Start {name}: neue Räder kommen rein",
                                     ["Rahmen sind unbegrenzt da, von außen kommt nichts an.",
                                      "Beim Schichtstart wird die Linie bis zum WIP-Limit gefüllt.",
                                      "Ausgelöst per inject() aus startSchicht() und imLager()."],
                                     ["R4", "A7"], f"wipBereich{kurz}."),
        f"wipBereich{kurz}": notiz(f"WIP-Bereich {name} beginnt",
                                   [f"Das Limit steht in {wip}, im Ist 3.",
                                    "Ist es voll, startet erst wieder ein Rad, wenn eins im Lager ankommt."],
                                   ["R4", "M6", "A8"], f"warteS{erste}."),
        f"wipEnde{kurz}": notiz(f"WIP-Bereich {name} endet",
                                ["Das Rad ist nach der letzten Fahrt angekommen und gibt seinen WIP-Platz frei."],
                                ["A8"], f"{lager}."),
        lager: notiz(f"Fertigwarenlager {name}",
                     ["Räder, die bei Schichtende noch auf der Schiene sind, zählen nicht.",
                      f"imLager() startet sofort das nächste {name}."],
                     ["R3", "R22", "A7"], "Für dieses Rad ist hier Schluss."),
    }


def logistik_notizen() -> dict[str, str]:
    return {
        "neuerAuftrag": notiz("Nachschubauftrag entsteht",
                              ["Kommt aus bestellen(), direkt nachdem eine Station Material genommen hat."],
                              ["R18", "A9"], "belegeStapler, der Auftrag wartet auf den Stapler."),
        "belegeStapler": notiz("Auftrag wartet auf den Gabelstapler",
                               ["Ist der Stapler unterwegs, stellen sich die Aufträge hinten an.",
                                "Im Ist gibt es einen Stapler, mit zweitem Stapler zwei."],
                               ["R20", "M4"], "fahrtZumZentrallager."),
        "fahrtZumZentrallager": notiz("Stapler fährt vom Parkplatz zum Zentrallager",
                                      ["Fahrzeit 5 Minuten (Datenblatt Folie 3)."],
                                      ["R19", "R21"], "beladenZentrallager."),
        "beladenZentrallager": notiz("Beladen im Zentrallager",
                                     ["Dauer 1 Minute (Datenblatt Folie 3)."], [], "fahrtZurStation."),
        "fahrtZurStation": notiz("Stapler fährt mit dem Material zur Station",
                                 ["Fahrzeit 5 Minuten, egal welche Station (Datenblatt Folie 3)."], [], "entladenStation."),
        "entladenStation": notiz("Entladen an der Station",
                                 ["Dauer 1 Minute (Datenblatt Folie 3).",
                                  "Danach ist der Puffer wieder voll, im Ist 5 Zyklen, mit großem Puffer 10."],
                                 ["A3", "M5"], "rueckfahrtParkplatz."),
        "rueckfahrtParkplatz": notiz("Stapler fährt zurück zum Parkplatz",
                                     ["Fahrzeit 5 Minuten. Mit allen Schritten sind das 17 Minuten pro Auftrag."],
                                     ["R19"], "gibStaplerFrei."),
        "gibStaplerFrei": notiz("Stapler ist zurück, Auftrag abgeschlossen",
                                ["Erst jetzt darf die Station wieder bestellen.",
                                 "Ist bei Schichtende ein Auftrag noch unterwegs, kostet er nichts."],
                                ["R26", "A3"], "auftragErledigt."),
        "auftragErledigt": notiz("Ende des Nachschubauftrags", ["Hier passiert nichts mehr, der Auftrag ist durch."], [],
                                 "Nichts, der Stapler wartet auf den nächsten Auftrag."),
        "nachTyp": notiz("Weiche nach der Lackiererei",
                         ["Ausgang 1: Citybike zu S3. Ausgang 2: Mountainbike zu S6. Ausgang 3: E-Bike zu S9."],
                         ["R5"], "warteS3, warteS6 oder warteS9."),
        "personal": notiz("Unser Personalpool",
                          ["Im Ist 6 Leute, einstellbar über den Parameter pool."],
                          ["R13", "R14", "A6", "A11", "M8", "R25"], "Genutzt von den belegePerson-Bausteinen."),
        "stapler": notiz("Gabelstapler",
                         ["Im Ist einer, mit zweitem Stapler zwei (Parameter zweiterStapler)."],
                         ["R19", "M4"], "Genutzt von belegeStapler."),
    }


def alle_notizen() -> dict[str, str]:
    d: dict[str, str] = {}
    for kurz in TYPEN:
        d |= typ_notizen(kurz)
    for s in STATIONEN.values():
        d |= station_notizen(s)
    return d | logistik_notizen()


REIHENFOLGE: list[tuple[str, list[str]]] = [
    ("Linie Citybike", ["einsteuerungCity", "wipBereichCity", *[f"{b}S{n}" for n in (1, 2) for b in
                        ("warte", "belegePerson", "bearbeitung", "gibPersonFrei", "fahrtNach")]]),
    ("Linie Mountainbike", ["einsteuerungMtb", "wipBereichMtb", *[f"{b}S{n}" for n in (4, 5) for b in
                            ("warte", "belegePerson", "bearbeitung", "gibPersonFrei", "fahrtNach")]]),
    ("Linie E-Bike", ["einsteuerungEbike", "wipBereichEbike", *[f"{b}S{n}" for n in (7, 8) for b in
                      ("warte", "belegePerson", "bearbeitung", "gibPersonFrei", "fahrtNach")]]),
    ("Lackiererei S11 (gemeinsam)", [f"{b}S11" for b in ("warte", "belegePerson", "bearbeitung", "gibPersonFrei", "fahrtNach")]
     + ["nachTyp"]),
    ("Citybike nach der Lackiererei", [f"{b}S3" for b in ("warte", "belegePerson", "bearbeitung", "gibPersonFrei", "fahrtNach")]
     + ["wipEndeCity", "lagerCity"]),
    ("Mountainbike nach der Lackiererei", [f"{b}S6" for b in ("warte", "belegePerson", "bearbeitung", "gibPersonFrei", "fahrtNach")]
     + ["wipEndeMtb", "lagerMtb"]),
    ("E-Bike nach der Lackiererei", [f"{b}S{n}" for n in (9, 10) for b in
                                     ("warte", "belegePerson", "bearbeitung", "gibPersonFrei", "fahrtNach")]
     + ["wipEndeEbike", "lagerEbike"]),
    ("Materialnachschub mit dem Gabelstapler", ["neuerAuftrag", "belegeStapler", "fahrtZumZentrallager", "beladenZentrallager",
                                                "fahrtZurStation", "entladenStation", "rueckfahrtParkplatz", "gibStaplerFrei",
                                                "auftragErledigt"]),
    ("Ressourcen", ["personal", "stapler"]),
]


def entwurf_md(alt: dict[str, str]) -> str:
    neu = alle_notizen()
    teile = ["# Notizen zu den Prozessbausteinen · Entwurf v001", "",
             "Neue Beschreibungen für alle 79 Bausteine im Flussdiagramm, in Prozessreihenfolge. "
             "Bitte gegenlesen und Änderungen direkt hier eintragen. Danach übernehme ich sie in Modell-v016. "
             "Die Fachlogik bleibt dabei unverändert.", ""]
    for abschnitt, namen in REIHENFOLGE:
        teile += [f"## {abschnitt}", ""]
        for name in namen:
            teile += [f"### {name}", "", "```", neu[name], "```", "",
                      f"Bisher ({len(alt.get(name, ''))} Zeichen): {alt.get(name, '–')}", ""]
    return "\n".join(teile)


if __name__ == "__main__":
    import json
    alt = {r[3]: r[5] for r in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")) if r[1] == "EmbeddedObject"}
    neu = alle_notizen()
    reihe = [n for _, ns in REIHENFOLGE for n in ns]
    assert set(neu) == set(alt) == set(reihe) and len(reihe) == len(set(reihe)) == 79, (set(alt) ^ set(neu), len(reihe))
    Path(sys.argv[2]).write_text(entwurf_md(alt), encoding="utf-8")
    print(len(neu), "Notizen, längste", max(len(t) for t in neu.values()), "Zeichen")
