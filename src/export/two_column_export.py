"""Export the two-column script (piece G.3): Word and HTML, a table of
time, what is said and what is shown.

Written from ``script_columns.rows`` (the one reading of the script); the
script itself is never changed. A script with no cues is written with the
time and the words only, and a line saying so. No Qt.
"""

from __future__ import annotations

import html
from typing import Any, Sequence

from src.data import script_columns as sc

FORMATS = {"docx": "Word (*.docx)", "html": "Web page (*.html)"}


def _cues(r: sc.Row) -> str:
    return "\n".join(sc.cue_words(c) for c in r.shown)


def to_html(project: Any, title: str, rows: Sequence[sc.Row]) -> str:
    shown = sc.has_cues(rows)
    esc = html.escape
    out = ["<!DOCTYPE html>", '<html lang="en"><head><meta charset="utf-8">',
           f"<title>{esc(title or 'Two columns')}</title>",
           "<style>body{font-family:Georgia,serif;max-width:60em;margin:2em auto;"
           "padding:0 1em;line-height:1.45}table{border-collapse:collapse;width:100%}"
           "th,td{border:1px solid #bbb;padding:.35em .6em;vertical-align:top;text-align:left}"
           "td.t{white-space:nowrap;color:#666}td.h{font-weight:bold;background:#f2f2f2}"
           "td.s{font-style:italic;color:#444}</style></head><body>",
           f"<h1>{esc(title or 'Two columns')}</h1>",
           f"<p>{esc(sc.summary(project, rows))}</p>"]
    if not shown:
        out.append(f"<p>{esc(sc.no_cues_line(project))}</p>")
    out.append("<table><thead><tr><th>Time</th><th>Said</th>"
               + ("<th>Shown</th>" if shown else "") + "</tr></thead><tbody>")
    for r in rows:
        if r.is_heading:
            out.append(f'<tr><td class="t">{esc(r.time)}</td>'
                       f'<td class="h" colspan="{2 if shown else 1}">{esc(r.heading)}</td></tr>')
            continue
        said = esc(r.said)
        if r.speaker:
            said = f"<b>{esc(r.speaker)}:</b> {said}"
        row = f'<tr><td class="t">{esc(r.time)}</td><td>{said}</td>'
        if shown:
            row += '<td class="s">' + "<br>".join(esc(sc.cue_words(c)) for c in r.shown) + "</td>"
        out.append(row + "</tr>")
    out.append("</tbody></table></body></html>")
    return "\n".join(out) + "\n"


def to_docx(project: Any, title: str, rows: Sequence[sc.Row], path: str) -> bool:
    from docx import Document
    from docx.shared import Pt
    shown = sc.has_cues(rows)
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(11)
    doc.add_heading(title or "Two columns", 1)
    doc.add_paragraph(sc.summary(project, rows))
    if not shown:
        doc.add_paragraph(sc.no_cues_line(project))
    cols = 3 if shown else 2
    table = doc.add_table(rows=1, cols=cols)
    table.style = "Table Grid"
    for cell, word in zip(table.rows[0].cells, ("Time", "Said", "Shown")):
        cell.text = ""
        cell.paragraphs[0].add_run(word).bold = True
    for r in rows:
        cells = table.add_row().cells
        cells[0].text = r.time
        if r.is_heading:
            merged = cells[1].merge(cells[2]) if shown else cells[1]
            merged.text = ""
            merged.paragraphs[0].add_run(r.heading).bold = True
            continue
        para = cells[1].paragraphs[0]
        if r.speaker:
            para.add_run(f"{r.speaker}: ").bold = True
        para.add_run(r.said)
        if shown:
            cells[2].text = ""
            run = cells[2].paragraphs[0].add_run(_cues(r))
            run.italic = True
    doc.save(path)
    return True


def export(project: Any, title: str, rows: Sequence[sc.Row], path: str, fmt: str) -> bool:
    """Write the two columns to ``path`` as ``docx`` or ``html``."""
    fmt = (fmt or "").lower()
    try:
        if fmt == "html":
            with open(path, "w", encoding="utf-8") as f:
                f.write(to_html(project, title, rows))
            return True
        if fmt == "docx":
            return to_docx(project, title, rows, path)
    except Exception as e:
        print(f"[two columns] export failed: {e}")
        return False
    return False
