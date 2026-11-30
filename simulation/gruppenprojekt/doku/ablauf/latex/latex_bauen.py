"""Ablaufbeschreibung als PDF nach der HsH-Leitlinie: Markdown → LaTeX (pandoc) → PDF (LuaLaTeX).

Aufruf: python3 latex_bauen.py ../Ablaufbeschreibung_v007.md ../Ablaufbeschreibung_v007.pdf
Arbeitsdateien entstehen in build/ neben diesem Skript.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

HIER: Path = Path(__file__).resolve().parent
REGELKATALOG: Path = HIER.parents[2] / "quellen" / "regelkatalog.md"


def fundstelle(text: str) -> str:
    """Kürzel des Regelkatalogs in die Belegform der Dokumentation umsetzen."""
    text = re.sub(r"\bDB 3\b", "DBE", text)
    text = re.sub(r"\bDB (\d)\b", r"DBL, Folie \1", text)
    text = re.sub(r"\bAUF (\d)\b", r"AUF, Abschn. \1", text)
    return text.replace("`", "")


def regelkatalog_md() -> str:
    """Tabellen R1–R27 und M1–M8 aus quellen/regelkatalog.md, Spalten Nr., Regel, Fundstelle, Lesart."""
    teile: list[str] = [
        "Die Tabellen fassen jede Regel der Aufgabe genau einmal zusammen, mit Fundstelle und der im "
        "Modell umgesetzten Lesart. Wo die Aufgabe schweigt, verweist die Lesart auf eine Annahme "
        "(Kapitel \\ref{sec:annahmen}).\n"]
    titel = {"Ist-Prozess": "Regeln des Ist-Prozesses",
             "Wirtschaftliche Bewertung": "Regeln der wirtschaftlichen Bewertung",
             "Maßnahmen im Soll-Prozess": "Maßnahmen des Soll-Prozesses"}
    abschnitt: str | None = None
    zeilen: list[str] = []

    def abschliessen() -> None:
        if abschnitt in titel and zeilen:
            teile.append("| Nr. | Regel | Fundstelle | Lesart im Modell |\n"
                         "|----|----------------------|---------------|------------------------------|")
            teile.extend(zeilen)
            teile.append(f"\n: {titel[abschnitt]} \\label{{tab:regeln-{len(teile)}}}\n")

    for zeile in REGELKATALOG.read_text(encoding="utf-8").splitlines():
        if zeile.startswith("## "):
            abschliessen()
            abschnitt, zeilen = zeile[3:].strip(), []
        elif abschnitt in titel and re.match(r"\| [RM]\d", zeile):
            z = [s.strip() for s in zeile.strip("|").split("|")]
            zeilen.append(f"| {z[0]} | {fundstelle(z[1])} | {fundstelle(z[2])} | {fundstelle(z[3])} |")
    abschliessen()
    return "\n".join(teile)


def vorbereiten(md: str) -> str:
    md = md.replace("<!-- REGELKATALOG -->", regelkatalog_md())
    # Tabellen-IDs als \label in den Titel (pandoc 3.1 kennt keine Tabellen-IDs)
    md = re.sub(r"^(: .*?) \{#(tab:[^}]+)\}$", r"\1 \\label{\2}", md, flags=re.M)
    # geschütztes Leerzeichen in Belegen, damit „Abschn. 2“ nicht umbricht
    md = re.sub(r"(Abschn\.|Folie|Kapitel|Abschnitt|Tabelle|Abbildung|Anhang) (\d|\\ref)", "\\1\u00a0\\2", md)
    return md


def titel_nach_unten(tex: str) -> str:
    """Pandoc setzt den Tabellentitel in den Kopf der longtable. Die Leitlinie verlangt ihn darunter."""
    def umsetzen(m: re.Match[str]) -> str:
        block = m.group(0)
        c = re.search(r"\\caption\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\}\\tabularnewline\n", block)
        if not c:
            return block + "\n\\addtocounter{table}{-1}"  # longtable zählt auch ohne Titel
        cap = c.group(0)
        block = block.replace(cap, "", 1)
        return block.replace("\\bottomrule\\noalign{}\n\\endlastfoot",
                             "\\bottomrule\\noalign{}\n" + cap + "\\endlastfoot", 1)
    return re.sub(r"\\begin\{longtable\}.*?\\end\{longtable\}", umsetzen, tex, flags=re.S)


def baue(md: Path, pdf: Path) -> None:
    build = HIER / "build"
    build.mkdir(exist_ok=True)
    quelle = build / "ablauf.md"
    quelle.write_text(vorbereiten(md.read_text(encoding="utf-8")), encoding="utf-8")
    tex = build / "ablauf.tex"
    subprocess.run(["pandoc", str(quelle), "-f", "markdown-implicit_figures+implicit_figures",
                    "--template", str(HIER / "vorlage.tex"), "--top-level-division=chapter",
                    "--columns=40", "-o", str(tex)], check=True, cwd=HIER)
    inhalt = titel_nach_unten(tex.read_text(encoding="utf-8"))
    inhalt = inhalt.replace("\\begin{document}", "\\setlength{\\LTcapwidth}{\\textwidth}\n\\begin{document}", 1)
    tex.write_text(inhalt, encoding="utf-8")
    subprocess.run(["latexmk", "-lualatex", "-interaction=nonstopmode", "-halt-on-error",
                    f"-outdir={build}", str(tex)], check=True, cwd=HIER,
                   stdout=subprocess.DEVNULL)
    shutil.copyfile(build / "ablauf.pdf", pdf)


if __name__ == "__main__":
    baue(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
