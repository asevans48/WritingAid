"""The fact-check sheet, written as Word, a web page or CSV (piece G.9).

Revise ▸ Critique, the Claims report's **Export the claims list…** (and the
Quotes view's **Export the fact-check sheet…**) offer the sheet beside the
claims list's Markdown: every claim and quotation of the manuscript in
reading order, one row each, for an editor or a fact checker.

This module is handed the rows (the ledger's ``sheet_rows``): the part, the
type, the sentence, who said it (as the text says), what was found, the
source's public details (F.7's ``public_line``) or "none", and the state.
It reads no project file, no sources list and nothing about People, so how
to reach a source, its notes and an off-the-record name cannot reach it.

No Qt.
"""

from __future__ import annotations

import csv
import html
import io
import time
from typing import Dict, List, Sequence

FORMATS = ("docx", "html", "csv")
COLUMNS = ("Part", "Type", "Sentence", "Said by", "What", "Source", "State")
NOT_TRUE = ("The app never says whether a claim is true or a quote is accurate. It says "
            "whether a source is attached, and what the writer has checked.")


def heading(title: str) -> str:
    return f"Fact-check sheet: {title}" if title else "Fact-check sheet"


def listed() -> str:
    return f"Listed {time.strftime('%d %B %Y')}."


def to_csv(rows: Sequence[Dict[str, str]]) -> str:
    """The rows under a header line (UTF-8; Excel reads it with the mark the
    writer adds)."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(COLUMNS)
    for r in rows:
        w.writerow([r.get(c, "") for c in COLUMNS])
    return buf.getvalue()


def to_html(rows: Sequence[Dict[str, str]], title: str = "") -> str:
    e = html.escape
    out = ["<!DOCTYPE html>", '<html lang="en"><head><meta charset="utf-8">',
           f"<title>{e(heading(title))}</title>",
           "<style>body{font-family:sans-serif;margin:2em;}table{border-collapse:collapse;}"
           "th,td{border:1px solid #bbb;padding:4px 8px;vertical-align:top;text-align:left;}"
           "th{background:#eee;}</style></head><body>",
           f"<h1>{e(heading(title))}</h1>", f"<p><em>{e(NOT_TRUE)}</em></p>",
           f"<p>{e(listed())}</p>"]
    if not rows:
        out.append("<p>No claims or quotations found.</p>")
    else:
        out.append("<table><thead><tr>" + "".join(f"<th>{e(c)}</th>" for c in COLUMNS)
                   + "</tr></thead><tbody>")
        for r in rows:
            out.append("<tr>" + "".join(f"<td>{e(r.get(c, ''))}</td>" for c in COLUMNS)
                       + "</tr>")
        out.append("</tbody></table>")
    out.append("</body></html>")
    return "\n".join(out) + "\n"


def write_docx(rows: Sequence[Dict[str, str]], path: str, title: str = "") -> None:
    from docx import Document
    from docx.enum.section import WD_ORIENT
    from docx.shared import Pt
    doc = Document()
    doc.core_properties.title = heading(title)
    section = doc.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width, section.page_height = section.page_height, section.page_width
    doc.add_heading(heading(title), 1)
    p = doc.add_paragraph()
    p.add_run(NOT_TRUE).italic = True
    doc.add_paragraph(listed())
    if not rows:
        doc.add_paragraph("No claims or quotations found.")
    else:
        table = doc.add_table(rows=1, cols=len(COLUMNS))
        table.style = "Table Grid"
        for cell, name in zip(table.rows[0].cells, COLUMNS):
            cell.text = ""
            cell.paragraphs[0].add_run(name).bold = True
        for r in rows:
            cells = table.add_row().cells
            for cell, name in zip(cells, COLUMNS):
                cell.text = r.get(name, "")
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    for run in para.runs:
                        run.font.size = Pt(9)
    doc.save(path)


def export(rows: List[Dict[str, str]], path: str, fmt: str, title: str = "") -> bool:
    """Write the sheet to ``path`` as ``fmt`` ("docx", "html", "csv")."""
    fmt = (fmt or "").lower()
    if fmt not in FORMATS:
        return False
    if fmt == "docx":
        write_docx(rows, path, title)
        return True
    text = to_csv(rows) if fmt == "csv" else to_html(rows, title)
    with open(path, "w", encoding="utf-8-sig" if fmt == "csv" else "utf-8",
              newline="" if fmt == "csv" else "\n") as f:
        f.write(text)
    return True
