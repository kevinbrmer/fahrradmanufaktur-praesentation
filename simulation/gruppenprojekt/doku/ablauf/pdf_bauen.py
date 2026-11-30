"""Ablaufbeschreibung: Markdown → HTML (pandoc) → PDF (Chromium)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

CSS = """
@page { size: A4; margin: 18mm 16mm 18mm 16mm; }
body { font-family: 'DejaVu Sans', Arial, sans-serif; font-size: 10pt; line-height: 1.45; color: #1d2430; }
header#title-block-header { border-bottom: 3px solid #2f5d8a; margin-bottom: 14pt; padding-bottom: 6pt; }
h1.title { font-size: 19pt; margin: 0 0 4pt 0; color: #173a5e; }
p.subtitle { font-size: 11pt; color: #55606e; margin: 0; }
h1 { font-size: 14.5pt; color: #173a5e; margin-top: 20pt; border-bottom: 1px solid #c9d4e0; padding-bottom: 2pt; page-break-after: avoid; }
h2 { font-size: 12pt; color: #2f5d8a; margin-top: 14pt; page-break-after: avoid; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 10pt 0; font-size: 8.8pt; page-break-inside: avoid; }
th, td { border: 1px solid #c9d4e0; padding: 3pt 5pt; vertical-align: top; text-align: left; }
th { background: #e8eef5; }
tr:nth-child(even) td { background: #f7f9fb; }
blockquote { margin: 8pt 0; padding: 6pt 10pt; background: #fff6e0; border-left: 4px solid #e0a800; }
blockquote p { margin: 0; }
figure { margin: 10pt 0; page-break-inside: avoid; }
img { width: 100%; border: 1px solid #c9d4e0; }
figcaption { font-size: 8.5pt; color: #55606e; margin-top: 3pt; }
code { font-size: 8.8pt; background: #eef1f5; padding: 0 2pt; }
nav#TOC { page-break-after: always; }
nav#TOC ul { list-style: none; padding-left: 12pt; }
nav#TOC > ul { padding-left: 0; }
"""


def baue(md: Path, pdf: Path) -> None:
    html = md.with_suffix(".html")
    css = md.parent / "druck.css"
    css.write_text(CSS, encoding="utf-8")
    subprocess.run(
        ["pandoc", str(md), "-s", "--toc", "--toc-depth=2", "-N", "--metadata", "toc-title=Inhalt",
         "-c", css.name, "-o", str(html)],
        check=True, cwd=md.parent)
    with sync_playwright() as p:
        b = p.chromium.launch()
        s = b.new_page()
        s.goto(html.resolve().as_uri())
        s.pdf(path=str(pdf), format="A4", print_background=True,
              display_header_footer=True, header_template="<span></span>",
              footer_template="<div style='font-size:8px;width:100%;text-align:center;color:#777'>"
                              "Fahrradmanufaktur · Ablaufbeschreibung · Seite <span class='pageNumber'></span>"
                              " von <span class='totalPages'></span></div>",
              margin={"top": "16mm", "bottom": "18mm", "left": "16mm", "right": "16mm"})
        b.close()


if __name__ == "__main__":
    baue(Path(sys.argv[1]), Path(sys.argv[2]))
