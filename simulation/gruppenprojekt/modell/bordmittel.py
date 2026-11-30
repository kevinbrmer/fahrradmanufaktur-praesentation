"""Klassencode von Main in AnyLogic-Editorelemente überführen (Variable, Collection, Funktion).

Der Generator schreibt die Fachlogik zunächst als Java-Klassencode. Dieses Modul nimmt danach
ausgewählte Bereiche heraus und legt sie als sichtbare, beschriebene Elemente im Editor an.
Der erzeugte Java-Code bleibt inhaltlich gleich: AnyLogic macht aus einer Funktion eine Methode,
aus einer Variablen ein Feld. Ergebnisse müssen daher identisch bleiben (Prüfung: Vergleich gegen v010).

Bereiche (Nummern wie in der Übersicht Custom Code gegen Bordmittel):
  #4 Einsteuerung und WIP, #5 Material und Logistik, #7 Maßnahmen und Eingabeprüfung,
  #8 Stammdaten, #9 Zustand und Kennzahlen, #11 Diagramme.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from lxml import etree as E

from gruppenprojekt.modell import build_modell as bm


@dataclass
class Glied:
    """Ein Element des Klassencodes auf oberster Ebene (Feld oder Methode) mit Kommentar."""
    text: str
    kommentar: str = ""
    art: str = ""               # "feld" | "methode" | "rest"
    namen: list[str] = field(default_factory=list)


def zerlege(code: str) -> list[Glied]:
    """Klassencode in Felder, Methoden und Restzeilen (Kommentare, Leerzeilen) zerlegen."""
    glieder: list[Glied] = []
    i, n = 0, len(code)
    kommentar: list[str] = []
    while i < n:
        # Leerraum und Kommentare vor einem Element sammeln
        if code[i] in " \t":
            i += 1
            continue
        if code[i] == "\n":
            if kommentar and code.rfind("\n", 0, i) >= 0 and code[code.rfind("\n", 0, i) + 1:i].strip() == "":
                # Leerzeile trennt Kommentarblock vom nächsten Element: als Rest stehen lassen
                glieder.append(Glied("\n".join(kommentar) + "\n", art="rest"))
                kommentar = []
            i += 1
            continue
        if code.startswith("//", i):
            ende = code.find("\n", i)
            ende = n if ende < 0 else ende
            kommentar.append(code[i:ende])
            i = ende
            continue
        if code.startswith("/*", i):
            ende = code.find("*/", i) + 2
            kommentar.append(code[i:ende])
            i = ende
            continue
        # Element bis ';' (Feld) oder bis zur passenden '}' (Methode) lesen
        start, tiefe, klammer_seit_gleich = i, 0, False
        gleich = False
        while i < n:
            c = code[i]
            if c == '"' or c == "'":
                q = c
                i += 1
                while code[i] != q:
                    i += 2 if code[i] == "\\" else 1
            elif code.startswith("//", i) and tiefe > 0:
                i = code.find("\n", i)
                continue
            elif c == "=" and tiefe == 0:
                gleich = True
            elif c in "({[":
                if c == "{" and tiefe == 0 and not gleich:
                    klammer_seit_gleich = True
                tiefe += 1
            elif c in ")}]":
                tiefe -= 1
                if tiefe == 0 and c == "}" and klammer_seit_gleich:
                    i += 1
                    break
            elif c == ";" and tiefe == 0:
                i += 1
                break
            i += 1
        text = code[start:i]
        # Kommentar am Zeilenende gehört zum Element
        zeilenende = code.find("\n", i)
        zeilenende = n if zeilenende < 0 else zeilenende
        rest = code[i:zeilenende]
        if rest.strip().startswith("//"):
            kommentar.append(rest.strip())
            i = zeilenende
        art = "methode" if klammer_seit_gleich else "feld"
        kopf, eigen = _kopf_trennen(kommentar)
        if kopf:
            glieder.append(Glied("\n".join(kopf) + "\n", art="rest"))
        glieder.append(Glied(text, "\n".join(eigen), art, namen_von(text, art)))
        kommentar = []
    if kommentar:
        glieder.append(Glied("\n".join(kommentar) + "\n", art="rest"))
    return glieder


KOPF = re.compile(r"^//\s*[-=]{5,}")


def _kopf_trennen(kommentar: list[str]) -> tuple[list[str], list[str]]:
    """Abschnittsüberschriften (// ---- … ----, // ==== Kasten) vom Kommentar des Elements trennen."""
    letzte = max((i for i, z in enumerate(kommentar) if KOPF.match(z.strip())), default=-1)
    return kommentar[:letzte + 1], kommentar[letzte + 1:]


FELD = re.compile(r"^(?:@\w+\([^)]*\)\s*)?(?:public|private|protected)?\s*(static\s+)?(final\s+)?(.+?)\s+(\w+(?:\s*,\s*\w+)*)\s*(?:=\s*(.*))?;$",
                  re.S)
METHODE = re.compile(r"^(?:public|private|protected)?\s*(static\s+)?(.+?)\s+(\w+)\s*\((.*?)\)\s*\{(.*)\}$", re.S)


def namen_von(text: str, art: str) -> list[str]:
    if art == "methode":
        m = METHODE.match(text.strip())
        return [m.group(3)] if m else []
    m = FELD.match(text.strip())
    return [x.strip() for x in m.group(4).split(",")] if m else []


def beschreibung(kommentar: str) -> str:
    """Kommentar ohne Kommentarzeichen, als Fließtext für die Beschreibung im Editor."""
    zeilen = []
    for z in kommentar.splitlines():
        z = z.strip()
        z = re.sub(r"^(/\*\*?|\*/|\*|//)\s?", "", z)
        z = z.removesuffix("*/").strip()
        if z and not set(z) <= set("-= "):
            zeilen.append(z)
    return " ".join(zeilen)


def _einruecken_weg(body: str) -> str:
    zeilen = body.strip("\n").splitlines()
    return "\n".join(z[2:] if z.startswith("  ") else z for z in zeilen).strip() + "\n"


def _parameter(signatur: str) -> list[tuple[str, str]]:
    teile, tiefe, akt = [], 0, ""
    for c in signatur:
        if c == "<":
            tiefe += 1
        elif c == ">":
            tiefe -= 1
        if c == "," and tiefe == 0:
            teile.append(akt)
            akt = ""
        else:
            akt += c
    if akt.strip():
        teile.append(akt)
    erg = []
    for t in teile:
        typ, name = t.strip().rsplit(None, 1)
        erg.append((name, typ))
    return erg


@dataclass
class Bereich:
    nummer: int
    titel: str
    namen: list[str]
    x: int


BEREICHE: list[Bereich] = [
    Bereich(8, "Stammdaten aus dem Datenblatt (Konstanten)", [
        "STATION_NAME", "SKU_NAME", "MENGE", "WEGEZEIT", "MATERIAL_EUR", "PREIS", "SCHICHT_MIN", "PUFFER_ZYKLEN",
        "BESTELLPUNKT_ZYKLEN", "ABSATZGRENZE", "STAPLER_AUFTRAG_MIN", "MASCHINE_EUR_H", "GEMEINKOSTENFAKTOR",
        "PERSONAL_EUR_H", "LOGISTIK_EUR_AUFTRAG", "ZUSATZPERSON_FAKTOR", "S10_MESSREIHE", "MASSNAHME_EUR",
        "LACK_MITTEL", "MITTEL_SUMME", "MITTEL_AUF_ROUTE"], -3100),
    Bereich(7, "Maßnahmen, Voreinstellungen und Eingabeprüfung", [
        "REGELN", "REGEL_NAME", "S3S6_VERTEILUNGEN", "S10_VERTEILUNGEN",
        "VORGABE_NAME", "VORGABE_KUERZEL", "VORGABE_POOL", "VORGABE_WIP", "VORGABE_REGEL", "VORGABE_ZUSATZ",
        "VORGABE_ZWEITER", "VORGABE_KABINE", "VORGABE_STAPLER", "VORGABE_PUFFER",
        "stationIndex", "zusatzStationen", "zusatzText", "pruefeEingaben", "pruefeSensitivitaet", "massnahmenKosten"],
        -2800),
    Bereich(9, "Zustand und Kennzahlen (Variablen und Collections)", [
        "bestand", "auftragOffen", "kapazitaet", "bedarf", "pufferZyklen", "staplerZahl", "personFrei", "reserviert",
        "inBearbeitung", "anfragen", "schlange", "lackGestartet", "deckung", "gestartet", "maxWip",
        "radNummer", "wartendeBestellungen", "stationBelegtMin", "stationFertigMin", "laufendStartSumme",
        "personalBelegtMin", "staplerBelegtMin", "auftraegeAbgeschlossen", "maxPersonal", "fertigBearbeitung",
        "fertigDurchlauf", "schichtAbgeschlossen", "zeitSchichtende", "verkauft", "erloes", "herstellkosten",
        "personalkosten", "logistikkosten", "zusatzkosten", "schichtDB", "engineAuslastungPersonal",
        "engineAuslastungStapler", "protokollText"], -2500),
    Bereich(4, "Modul 1: Einsteuerung und WIP", [
        "wipLimit", "wipBereich", "startSchicht", "einsteuerung", "neuesFahrrad", "imLager"], -2200),
    Bereich(1, "Modul 1 und 3: Stationen, Personal, Lackierwahl", [
        "warteschlange", "ankunft", "anfordern", "personalVerteilen", "waehleLack", "beginnen", "arbeitsende",
        "personFreigegeben"], -1900),
    Bereich(3, "Bearbeitungszeiten und Zufall", ["ziehBearbeitungszeit", "mischeStartwert"], -1600),
    Bereich(5, "Modul 2: Material und Logistik", ["bestellen", "staplerStart", "auffuellen", "auftragAbschliessen"],
            -1300),
    Bereich(6, "Modul 4: Bewertung am Schichtende", ["schichtAbschliessen", "mittel"], -1000),
    Bereich(11, "Modul 4: Werte für die Diagramme", [
        "durchlaufBisher", "auslastungBisher", "kostenBisher", "dbBisher", "abgleich", "ERWARTUNG", "SKU_ANZEIGE"],
        -700),
]

# Beschreibung im Editor je Element. Ergänzt den Code-Kommentar, wenn dieser fehlt oder nur eine Regelnummer nennt.
BESCHREIBUNG: dict[str, str] = {
    # #8 Stammdaten
    "STATION_NAME": "Kurzname der elf Stationen, Index 0 = S1 bis 10 = S11 (Datenblatt Folie 2).",
    "SKU_NAME": "Interner Name der drei Fahrradtypen, Index 0 = Citybike, 1 = Mountainbike, 2 = E-Bike.",
    "SCHICHT_MIN": "Länge der Schicht in Minuten, 12 Stunden (R1). Danach wird abgerechnet.",
    "PUFFER_ZYKLEN": "Pufferlager je Station fasst Material für 5 Fahrräder (R16). Maßnahme M5 erhöht auf 10.",
    "BESTELLPUNKT_ZYKLEN": "Nachbestellen, sobald nur noch Material für 2 Fahrräder im Puffer liegt (R18).",
    "ABSATZGRENZE": "Höchstens 30 Fahrräder je Typ und Schicht werden verkauft (R22), der Rest bringt keinen Erlös.",
    "STAPLER_AUFTRAG_MIN": "Dauer eines Nachschubauftrags des Staplers in Minuten (R19, Datenblatt Folie 3: 5+1+5+1+5).",
    "MASCHINE_EUR_H": "Maschinenkosten je Bearbeitungsstunde in Euro (R23).",
    "GEMEINKOSTENFAKTOR": "Aufschlag auf Material- und Maschinenkosten für Gemeinkosten, Faktor 1,2 (R23).",
    "PERSONAL_EUR_H": "Personalkosten je Person und Stunde in Euro (R25), für den ganzen Pool über die ganze Schicht.",
    "LOGISTIK_EUR_AUFTRAG": "Logistikkosten je abgeschlossenem Staplerauftrag in Euro (R26).",
    "ZUSATZPERSON_FAKTOR": "Maßnahme M1: Mit zusätzlicher Person sinkt die Bearbeitungszeit auf 70 % (Annahme A5).",
    "LACK_MITTEL": "Mittlere Lackierzeit je Typ in Minuten, Grundlage der Lackierregeln (M7).",
    # #7 Maßnahmen und Eingabeprüfung
    "REGELN": "Gültige Werte des Parameters regel für die Lackiererei (M7). Reihenfolge wie REGEL_NAME.",
    "REGEL_NAME": "Anzeigenamen der Lackierregeln für Startbildschirm und Ergebnistabellen, gleiche Reihenfolge wie REGELN.",
    "S3S6_VERTEILUNGEN": "Gültige Verteilungen für S3 und S6 in der Sensitivitätsanalyse (Annahme A1), dreieck = Ist.",
    "S10_VERTEILUNGEN": "Gültige Verteilungen für S10 in der Sensitivitätsanalyse (Annahme A2), gamma = Ist.",
    "VORGABE_KUERZEL": "Voreinstellungen: Kurzname je Variante, erscheint in den Ergebnisdateien.",
    "VORGABE_POOL": "Voreinstellungen: Größe des Personalpools je Variante.",
    "VORGABE_WIP": "Voreinstellungen: WIP-Limits je Variante, je Typ Citybike, Mountainbike, E-Bike.",
    "VORGABE_REGEL": "Voreinstellungen: Lackierregel je Variante (Werte aus REGELN).",
    "VORGABE_ZUSATZ": "Voreinstellungen: Stationen mit zusätzlicher Person je Variante (M1), Text wie S8;S11.",
    "VORGABE_ZWEITER": "Voreinstellungen: Station mit zweitem Arbeitsplatz je Variante (M2), leer = keiner.",
    "VORGABE_KABINE": "Voreinstellungen: zweite Lackierkabine je Variante (M3).",
    "VORGABE_STAPLER": "Voreinstellungen: zweiter Stapler je Variante (M4).",
    "VORGABE_PUFFER": "Voreinstellungen: Pufferlager für 10 Zyklen je Variante (M5).",
    "stationIndex": "Wandelt einen Stationsnamen wie S8 in den Index 0 bis 10 um, −1 bei unbekanntem Namen.",
    "zusatzText": "Schreibt die Stationen mit zusätzlicher Person wieder als Text, z. B. S8;S11 (für Ergebnisdateien).",
    # #9 Zustand und Kennzahlen
    "auftragOffen": "Je Station: true, solange ein Nachschubauftrag läuft. Verhindert doppelte Bestellungen (R18).",
    "kapazitaet": "Plätze je Station: 1 (R6), mit zweitem Arbeitsplatz (M2) oder zweiter Kabine (M3) 2.",
    "bedarf": "Personen je Bearbeitung und Station: 1, mit zusätzlicher Person (M1) 2.",
    "pufferZyklen": "Größe des Pufferlagers in Fahrrad-Zyklen für diese Schicht: 5 (R16) oder 10 mit M5.",
    "staplerZahl": "Anzahl Stapler in dieser Schicht: 1 (R19) oder 2 mit Maßnahme M4.",
    "inBearbeitung": "Je Station die Zahl der Fahrräder, die gerade bearbeitet werden.",
    "anfragen": "Collection: Stationen, die auf Personal warten, in Reihenfolge der Anforderung (A11).",
    "schlange": "Je Station die wartenden Fahrräder in Ankunftsfolge (R8). Daraus wählt die Station das nächste.",
    "lackGestartet": "Je Typ die Zahl der begonnenen Lackierungen. Nötig für die Lackierregel mit Absatzgrenze (M7).",
    "deckung": "Je Typ der negative Deckungsbeitrag je Lackierminute, kleiner = wichtiger (Lackierregeln M7).",
    "gestartet": "Je Typ die Zahl der eingesteuerten Fahrräder dieser Schicht (Kennzahl gestartet_*).",
    "maxWip": "Je Typ der höchste gleichzeitige WIP der Schicht. Prüfwert: darf das WIP-Limit nie übersteigen.",
    "radNummer": "Laufende Nummer des zuletzt eingesteuerten Fahrrads, für das Protokoll.",
    "wartendeBestellungen": "Collection: Stationen mit Nachbestellung, die noch auf einen Stapler warten, in Bestellfolge.",
    "personalBelegtMin": "Summe der Personenminuten in Bearbeitung, bis Minute 720 gekappt. Grundlage der Personalauslastung.",
    "staplerBelegtMin": "Summe der Staplerminuten in Aufträgen, bis Minute 720 gekappt. Grundlage der Staplerauslastung.",
    "auftraegeAbgeschlossen": "Zahl der abgeschlossenen Staplerfahrten. Zählt erst bei Rückkehr zum Parkplatz (R26).",
    "maxPersonal": "Höchste Zahl gleichzeitig arbeitender Personen in der Schicht (Prüfwert).",
    "fertigBearbeitung": "Je Typ die Bearbeitungszeiten der fertigen Fahrräder. Anzahl = produzierte Fahrräder (R3).",
    "fertigDurchlauf": "Je Typ die Durchlaufzeiten der fertigen Fahrräder von Einsteuerung bis Fertigwarenlager.",
    "schichtAbgeschlossen": "true, sobald die Schicht bei Minute 720 abgerechnet ist. Verhindert doppelte Abrechnung.",
    "zeitSchichtende": "Modellzeit der Abrechnung, Prüfwert (soll 720 sein).",
    "verkauft": "Je Typ verkaufte Fahrräder: produziert, höchstens Absatzgrenze (R22).",
    "erloes": "Erlös der Schicht in Euro: verkaufte Fahrräder × Preis (R22).",
    "herstellkosten": "Herstellkosten der verkauften Fahrräder in Euro: Material und Maschine mal Gemeinkostenfaktor (R23, R27).",
    "personalkosten": "Personalkosten der Schicht in Euro: Pool × 60 €/h × 12 h (R25).",
    "logistikkosten": "Logistikkosten der Schicht in Euro: abgeschlossene Staplerfahrten × 20 € (R26).",
    "zusatzkosten": "Kosten der gewählten Maßnahmen je Schicht in Euro (Datenblatt Folie 6).",
    "schichtDB": "Deckungsbeitrag der Schicht: Erlös minus alle Kostenarten. Hauptkennzahl des Vergleichs.",
    "engineAuslastungPersonal": "Auslastung des Personalpools laut AnyLogic (utilization), nur zum Gegenprüfen.",
    "engineAuslastungStapler": "Auslastung des Staplerpools laut AnyLogic (utilization), nur zum Gegenprüfen.",
    "protokollText": "Ereignisprotokoll als CSV-Text, nur gefüllt wenn Parameter protokoll = 1. Ändert am Ablauf nichts.",
    # #1 Stationssteuerung (Entscheidung U02: Fahrrad wird erst beim Arbeitsbeginn gewählt)
    "warteschlange": "Liefert den Warteblock warte<S> der Station s (0 = S1 bis 10 = S11).",
    "ankunft": "Fahrrad kommt an einer Station an: hinten in die Warteschlange (R8), dann Personal anfordern, falls möglich.",
    "anfordern": "Station meldet Personalbedarf an, je freiem Platz mit ausreichend Material (R7, A10). Danach Personal verteilen.",
    "personalVerteilen": "Freie Personen in Reihenfolge der Anforderungen vergeben (A11). Eine Anforderung über zwei Personen (M1) wartet, bis zwei frei sind.",
    "waehleLack": "Lackiererei S11: wählt beim Arbeitsbeginn das nächste Fahrrad nach Parameter regel (M7), bei Gleichstand FIFO. Begründung U02.",
    "beginnen": "Person ist zugeteilt: Fahrrad wählen (S11 über waehleLack), Material entnehmen (R17), Zeit ziehen, Bestellpunkt prüfen (R18), Fahrrad freigeben.",
    "arbeitsende": "Bearbeitung beendet: Station zählt das Fahrrad aus und bucht die Auslastung (N01).",
    "personFreigegeben": "Personen gehen zurück in den Pool (R14). Danach wartende Anforderungen bedienen und für diese Station neu anfordern.",
    # #3 Bearbeitungszeiten und Zufall
    "ziehBearbeitungszeit": "Zieht die Bearbeitungszeit für Station s und Typ sku aus der Verteilung des Datenblatts (R9–R12), mit Sensitivitätsvarianten (A1, A2).",
    "mischeStartwert": "Mischt den Startwert (SplitMix64), damit Startwerte 1, 2, 3 … unabhängige Zufallsfolgen liefern (E5).",
    # #6 Bewertung
    "schichtAbschliessen": "Abrechnung bei Minute 720 (R22–R27): Absatz, Erlös, alle Kostenarten und Deckungsbeitrag der Schicht.",
    "mittel": "Mittelwert einer Liste, 0 bei leerer Liste. Für Durchlauf- und Bearbeitungszeiten.",
    # #4 Einsteuerung und WIP
    "wipLimit": "Gibt das WIP-Limit des Typs zurück (Parameter wipCity, wipMtb, wipEbike).",
    "startSchicht": "Schichtbeginn (R2): Maßnahmen übernehmen, Eingaben prüfen, Puffer füllen, Linie bis zum WIP-Limit füllen.",
    # #5 Material und Logistik
    "bestellen": "Nachbestellen, wenn der Puffer den Bestellpunkt erreicht und kein Auftrag offen ist (R18). Startet den Staplerauftrag.",
    "staplerStart": "Stapler übernimmt den Auftrag: Staplerminuten buchen (bis 720 gekappt) und protokollieren (R19).",
    "auffuellen": "Stapler ist an der Station: Puffer vollständig auffüllen (R19) und wartende Bearbeitung anstoßen.",
    "auftragAbschliessen": "Stapler zurück am Parkplatz: Auftrag zählen (R26), Station wieder bestellbereit, Bestellpunkt erneut prüfen.",
    # #11 Diagramme
    "durchlaufBisher": "Mittlere Durchlaufzeit der bisher fertigen Fahrräder eines Typs, für das Diagramm.",
    "dbBisher": "Deckungsbeitrag bis jetzt: Erlös minus Kosten aus kostenBisher(), für das Diagramm.",
    "abgleich": "Text zum Abgleich: produzierte Fahrräder je Typ gegen den Erwartungswert des Datenblatts.",
    "ERWARTUNG": "Erwartete Stückzahl je Typ bei FIFO laut Datenblatt, für den Abgleich in der Anzeige.",
    "SKU_ANZEIGE": "Anzeigenamen der drei Fahrradtypen für Diagramme und Texte.",
}
MINDESTLAENGE: int = 20


def text_fuer(name: str, kommentar: str) -> str:
    """Beschreibung für den Editor: eigener Text, sonst der Code-Kommentar."""
    eigen = beschreibung(kommentar)
    if name in BESCHREIBUNG:
        return BESCHREIBUNG[name] if len(eigen) < MINDESTLAENGE else f"{eigen} {BESCHREIBUNG[name]}"
    assert len(eigen) >= MINDESTLAENGE, f"{name}: Beschreibung fehlt"
    return eigen


# Collections statt Java-Felder: Warteschlangen in Reihenfolge (LinkedList hat dieselben Methoden wie ArrayDeque)
COLLECTIONS: dict[str, str] = {"anfragen": "Integer", "wartendeBestellungen": "Integer"}


@dataclass
class Vorlagen:
    variable: E._Element
    collection: E._Element
    funktion: E._Element
    text: E._Element


def vorlagen() -> Vorlagen:
    pallet = bm.parse(bm.PALLET)
    conv = bm.parse(bm.CONVEY)
    return Vorlagen(
        variable=pallet.xpath("//Variable[@Class='PlainVariable'][Name='selectedViewArea']")[0],
        collection=pallet.xpath("//Variable[@Class='CollectionVariable']")[0],
        funktion=pallet.xpath("//Function[Parameter]")[0],
        text=conv.xpath("//ActiveObjectClass[Name='Main']//Text[Name='text1']")[0],
    )


def _position(el: E._Element, x: int, y: int) -> None:
    el.find("X").text = str(x)
    el.find("Y").text = str(y)


def variable(v: Vorlagen, text: str, kommentar: str, name: str, x: int, y: int) -> E._Element:
    m = FELD.match(text.strip())
    assert m, text
    statisch, final, typ, _namen, init = m.group(1), m.group(2), m.group(3).strip(), m.group(4), m.group(5)
    if name in COLLECTIONS:
        el = bm.clone(v.collection)
        bm.settext(el, "Name", name)
        props = el.find("Properties")
        bm.settext(props, "CollectionClass", "LinkedList")
        bm.settext(props, "ElementClass", COLLECTIONS[name])
        vec = props.find("ValueElementClass")
        if vec is not None:
            props.remove(vec)
    else:
        el = bm.clone(v.variable)
        bm.settext(el, "Name", name)
        props = el.find("Properties")
        for c in list(props):
            props.remove(c)
        props.attrib.clear()
        props.set("SaveInSnapshot", "true")
        props.set("Constant", "true" if final else "false")
        props.set("AccessType", "public")
        props.set("StaticVariable", "true" if statisch else "false")
        bm.settext(props, "Type", typ)
        if init is not None:
            init = init.strip()
            if init.startswith("{"):
                init = f"new {typ} {init}"   # Array-Initialisierer ist nur in einer Deklaration erlaubt
            iv = E.SubElement(props, "InitialValue", Class="CodeValue")
            bm.settext(iv, "Code", init)
    _position(el, x, y)
    bm.beschreibe(el, text_fuer(name, kommentar))
    return el


def funktion(v: Vorlagen, text: str, kommentar: str, x: int, y: int) -> E._Element:
    m = METHODE.match(text.strip())
    assert m, text[:80]
    statisch, rueck, name, sig, body = m.groups()
    el = bm.clone(v.funktion)
    el.set("AccessType", "public")
    el.set("StaticFunction", "true" if statisch else "false")
    bm.settext(el, "Name", name)
    rueck = rueck.strip()
    el.find("ReturnModificator").text = "VOID" if rueck == "void" else "RETURNS_VALUE"
    el.find("ReturnType").text = "double" if rueck == "void" else rueck
    for p in el.findall("Parameter"):
        el.remove(p)
    anker = el.find("ShowLabel")
    for pname, ptyp in _parameter(sig):
        p = E.Element("Parameter")
        E.SubElement(p, "Name").text = E.CDATA(pname)
        E.SubElement(p, "Type").text = E.CDATA(ptyp)
        anker.addnext(p)
        anker = p
    body_el = el.find("Body")
    body_el.text = E.CDATA(_einruecken_weg(body))
    _position(el, x, y)
    bm.beschreibe(el, text_fuer(name, kommentar))
    return el


ABSTAND: int = 25


def ueberfuehren(main: E._Element, bereiche: list[Bereich] = BEREICHE) -> dict[str, list[str]]:
    """Ausgewählte Glieder aus dem Klassencode entfernen und als Editorelemente anlegen.

    Rückgabe: je Bereichstitel die angelegten Namen (für Tests und Doku).
    """
    v = vorlagen()
    ac = main.find("AdditionalClassCode")
    glieder = zerlege(ac.text)
    gesucht = {n: b for b in bereiche for n in b.namen}
    gefunden: dict[str, Glied] = {}
    bleibt: list[Glied] = []
    for g in glieder:
        if g.art in ("feld", "methode") and g.namen and all(n in gesucht for n in g.namen):
            for n in g.namen:
                gefunden[n] = g
        else:
            bleibt.append(g)
    fehlt = [n for n in gesucht if n not in gefunden]
    assert not fehlt, f"im Klassencode nicht gefunden: {fehlt}"

    variablen = main.find("Variables")
    funktionen = main.find("Functions")
    if funktionen is None:
        funktionen = E.Element("Functions")
        main.find("Events").addnext(funktionen)
    praes = main.find("Presentation/Level/Presentation")
    angelegt: dict[str, list[str]] = {}
    for b in bereiche:
        praes.append(bm.text_shape(v.text, f"titelBordmittel{b.nummer}", f"#{b.nummer} {b.titel}", b.x, 20, 12, True))
        y = 50
        angelegt[b.titel] = []
        for n in b.namen:
            g = gefunden[n]
            if g.art == "methode":
                funktionen.append(funktion(v, g.text, g.kommentar, b.x, y))
            elif len(g.namen) > 1:
                # „public double a, b, c;“ wird zu einzelnen Variablen gleichen Typs
                m = FELD.match(g.text.strip())
                assert m and m.group(5) is None, g.text
                variablen.append(variable(v, f"public {m.group(3).strip()} {n};", g.kommentar, n, b.x, y))
            else:
                variablen.append(variable(v, g.text, g.kommentar, n, b.x, y))
            angelegt[b.titel].append(n)
            y += ABSTAND
    nummern = ", ".join(f"#{b.nummer}" for b in sorted(bereiche, key=lambda b: b.nummer))
    hinweis = (f"\n// Konstanten, Zustandsvariablen und Funktionen der Bereiche {nummern} stehen als eigene Elemente\n"
               "// im Editor links neben dem Flussdiagramm (Variablen, Collections, Funktionen). Hier im Klassencode\n"
               "// bleiben nur Kontrollprotokoll, Ergebniszeile für die Experimente und die Animation der Halle.\n")
    ac.text = E.CDATA(_zusammensetzen(bleibt) + hinweis)
    return angelegt


def java_gesamt(main: E._Element) -> str:
    """Java-Quelltext von Main wie vor der Überführung: Klassencode plus Variablen und Funktionen des Editors.

    Für Prüfungen, die Konstanten oder Funktionsrümpfe im Code suchen, egal wo sie im Editor stehen.
    """
    teile = [main.findtext("AdditionalClassCode") or ""]
    for v in main.findall("Variables/Variable"):
        props, name = v.find("Properties"), v.findtext("Name")
        if v.get("Class") == "PlainVariable":
            mod = ("static " if props.get("StaticVariable") == "true" else "") + ("final " if props.get("Constant") == "true" else "")
            typ, init = props.findtext("Type"), props.findtext("InitialValue/Code")
            if init and init.startswith(f"new {typ} {{"):
                init = init[len(f"new {typ} "):]
            teile.append(f"public {mod}{typ} {name}" + (f" = {init};" if init else ";"))
        elif v.get("Class") == "CollectionVariable":
            el = props.findtext("ElementClass")
            teile.append(f"public java.util.{props.findtext('CollectionClass')}<{el}> {name} = new java.util."
                         f"{props.findtext('CollectionClass')}<{el}>();")
    for f in main.findall("Functions/Function"):
        rueck = "void" if f.findtext("ReturnModificator") == "VOID" else f.findtext("ReturnType")
        mod = "static " if f.get("StaticFunction") == "true" else ""
        sig = ", ".join(f"{p.findtext('Type')} {p.findtext('Name')}" for p in f.findall("Parameter"))
        teile.append(f"public {mod}{rueck} {f.findtext('Name')}({sig}) {{\n{f.findtext('Body')}}}")
    return "\n".join(teile)


def _zusammensetzen(glieder: list[Glied]) -> str:
    teile: list[str] = []
    for g in glieder:
        if g.art == "rest":
            teile.append(g.text.rstrip("\n"))
        else:
            teile.append((g.kommentar + "\n" if g.kommentar else "") + g.text)
    text = "\n".join(teile)
    # Abschnittsüberschriften ohne Inhalt entfernen
    text = re.sub(r"\n// -{5,}[^\n]*-{5,}(?=\n(?:// -{5,}|\Z))", "", text + "\n")
    return re.sub(r"\n{3,}", "\n\n", text)
