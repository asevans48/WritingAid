"""The claims report on screen (piece F.8): call lines for the Critique.

* **Reports to run** gain a **Claims** tick box for a true story, in the
  same grid as the others (a tick box, not a button). It joins
  ``report_checkboxes`` only while claims apply, so All, None, the chat's
  critique and every run take it like any report; for any other project,
  and above all a Novel, it is hidden and out of the list, so a Novel's
  reports and runs are as before. It starts ticked where the claims check
  starts ticked (Journalism, Editorial series: ``project_kind.CLAIMS_ON``)
  and unticked for a true-story video, podcast or novel, and follows a
  kind change by F.2's rule (a box still at the old kind's start takes the
  new kind's; one the writer set stays).
* **Copy the claims list** and **Export the claims list…** are links at
  the top of the report's tab (no new button): every chapter's claims,
  their sources and the open ones, as Markdown for an editor or a lawyer,
  with the line that the app never says a claim is true.
* **G.9:** the tab's top line, **View: Claims · Quotes**, shows the quote
  ledger in the same place (``quote_ledger_ui``). The export's save box
  gains the **fact-check sheet** (Word, web page, CSV) after its Markdown
  and text: every claim and quotation of the manuscript, its source's
  public details and its state (``quote_ledger.sheet_rows``,
  ``src/export/fact_check_export.py``).

The report itself is ``src/ai/claims_report.py``.
"""

from __future__ import annotations

from typing import Any, List, Optional

from src.models import project_kind as pk

TICKS_FOR = "_claims_ticks_for"
TIP = ("Every claim the scan finds in each {chapter} (figures, dates, quotes, claims "
       "credited in the text, superlatives, allegations against named people) and whether a "
       "source is attached: sourced, still open, or answered. The app never says whether a "
       "claim is true. A model adds claims in plain sentences. Copy or export the list for "
       "an editor or a lawyer.")


def _starts_on(project: Any, kind: Optional[str] = None) -> bool:
    k = kind or (pk.kind_of(project) if project is not None else pk.NOVEL)
    return "claim" in pk.starts_on(k, "style")


def add_box(grader: Any, grid: Any) -> None:
    """One call line in ``GraderWidget``: the box, hidden, after the others."""
    try:
        from PyQt6.QtWidgets import QCheckBox
        box = QCheckBox("Claims")
        box.setChecked(False)
        box.setVisible(False)
        n = len(getattr(grader, "report_checkboxes", {}) or {}) \
            + (1 if getattr(grader, "hook_box", None) is not None else 0)
        grid.addWidget(box, n // 3, n % 3)
        grader.claims_box = box
    except Exception as e:
        print(f"[claims] box not added: {e}")


def follow(grader: Any) -> None:
    """Show, tick and list the box for the project (F.2's §5 rule)."""
    try:
        box = getattr(grader, "claims_box", None)
        boxes = getattr(grader, "report_checkboxes", None)
        if box is None or boxes is None:
            return
        project = getattr(grader, "project", None)
        from src.ai import claims_report
        kind = pk.kind_of(project) if project is not None else pk.NOVEL
        old = getattr(grader, TICKS_FOR, pk.NOVEL)
        setattr(grader, TICKS_FOR, kind)
        if old != kind and box.isChecked() == _starts_on(None, old):
            box.setChecked(_starts_on(None, kind))
        on = project is not None and claims_report.applies(project)
        box.setVisible(on)
        if on:
            box.setToolTip(TIP.format(chapter=pk.word(project, "chapter")))
            boxes[claims_report.KIND] = box
        else:
            boxes.pop(claims_report.KIND, None)
    except Exception as e:
        print(f"[claims] box not set: {e}")


# ── The report's links ─────────────────────────────────────────────────

def _sections(grader: Any) -> List[Any]:
    from src.ai import claims_report
    entry = (getattr(grader, "_report_tabs", None) or {}).get(claims_report.KIND)
    return list(entry[1]) if entry else []


def list_text(grader: Any) -> str:
    from src.ai import claims_report
    sections = _sections(grader)
    if not sections:
        return ""
    return claims_report.export_text(getattr(grader, "project", None), sections)


def copy(grader: Any) -> bool:
    from PyQt6.QtWidgets import QApplication
    text = list_text(grader)
    if not text:
        return False
    QApplication.clipboard().setText(text)
    from src.ui import notify
    notify.done(grader, "Copied", "The claims list is on the clipboard.")
    return True


def ask_path(grader: Any) -> str:
    from PyQt6.QtWidgets import QFileDialog
    project = getattr(grader, "project", None)
    import re
    name = re.sub(r"[^\w -]+", "", getattr(project, "name", "") or "Claims").strip() or "Claims"
    path, _ = QFileDialog.getSaveFileName(grader, "Export the claims list",
                                          f"{name} claims.md", "Markdown (*.md);;Text (*.txt)")
    return path or ""


# G.9: the fact-check sheet's types, after the claims list's own.
SHEET_TYPES = (("Fact-check sheet, Word (*.docx)", "docx"),
               ("Fact-check sheet, web page (*.html)", "html"),
               ("Fact-check sheet, CSV (*.csv)", "csv"))
LIST_TYPES = ("Markdown (*.md)", "Text (*.txt)")


def sheet_format(path: str) -> str:
    """"docx", "html" or "csv" when ``path`` is the fact-check sheet's, else ""."""
    from pathlib import Path
    ext = Path(path or "").suffix.lower().lstrip(".")
    return ext if ext in {f for _l, f in SHEET_TYPES} else ""


def ask_where(grader: Any, sheet: bool = False) -> str:
    """The save box with the claims list's types and the sheet's; the sheet's
    Word type chosen when ``sheet``. The path, its extension added from the
    type chosen when the writer typed none ("" when cancelled)."""
    from PyQt6.QtWidgets import QFileDialog
    import re
    project = getattr(grader, "project", None)
    name = re.sub(r"[^\w -]+", "", getattr(project, "name", "") or "Claims").strip() or "Claims"
    filters = list(LIST_TYPES) + [label for label, _f in SHEET_TYPES]
    first = SHEET_TYPES[0][0] if sheet else LIST_TYPES[0]
    start = f"{name} fact-check.docx" if sheet else f"{name} claims.md"
    path, chosen = QFileDialog.getSaveFileName(grader, "Export the claims list", start,
                                               ";;".join(filters), first)
    if not path:
        return ""
    from pathlib import Path
    if not Path(path).suffix:
        ext = next((f for label, f in SHEET_TYPES if label == chosen), "")
        path += "." + (ext or ("txt" if chosen == LIST_TYPES[1] else "md"))
        import os
        from PyQt6.QtWidgets import QMessageBox
        if os.path.exists(path) and QMessageBox.question(   # the box asked about another name
                grader, "Replace the file?",
                f"“{os.path.basename(path)}” already exists. Replace it?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel) != QMessageBox.StandardButton.Yes:
            return ""
    return path


def export_sheet(grader: Any, path: str) -> str:
    """Write the fact-check sheet to ``path`` (its type from the extension)."""
    from src.data import quote_ledger
    from src.export import fact_check_export
    from src.ui import notify, quote_ledger_ui
    project = getattr(grader, "project", None)
    try:
        rows = quote_ledger.sheet_rows(project, quote_ledger_ui.live_texts(grader))
        fact_check_export.export(rows, path, sheet_format(path),
                                 getattr(project, "name", "") or "")
    except Exception as e:
        notify.notice(grader, "Export failed", f"The fact-check sheet could not be written:\n{e}")
        return ""
    notify.done(grader, "Exported", f"The fact-check sheet ({len(rows)} rows) is in:\n{path}",
                path=path)
    return path


def export(grader: Any, path: str = "", sheet: bool = False) -> str:
    """Write the claims list to a Markdown file the writer chooses, or the
    fact-check sheet when its type is chosen (G.9). Returns the path written
    ("" when cancelled or nothing to export)."""
    from src.ui import notify
    if not path and not sheet and not list_text(grader):
        notify.empty(grader, "No claims list", "Run the Critique with Claims ticked first.")
        return ""
    if not path:
        path = ask_where(grader, sheet)
        if not path:
            return ""
    if sheet_format(path):
        return export_sheet(grader, path)
    text = list_text(grader)
    if not text:
        notify.empty(grader, "No claims list", "Run the Critique with Claims ticked first.")
        return ""
    from pathlib import Path
    try:
        from src.data import safe_store
        safe_store.write_text(Path(path), text)
    except Exception as e:
        notify.notice(grader, "Export failed", f"The claims list could not be written:\n{e}")
        return ""
    notify.done(grader, "Exported", f"The claims list is in:\n{path}", path=path)
    return path


def on_link(grader: Any, action: str, key: str = "") -> bool:
    """``analysis:claims-copy:`` and ``analysis:claims-export:`` (the report's
    two links; ``analysis_menu.on_link`` passes them here); G.9's
    ``claims-quotes`` and ``claims-claims`` (the view), ``claims-qstate``
    (a quotation's state) and ``claims-sheet`` (the fact-check sheet)."""
    if action == "claims-copy":
        return copy(grader)
    if action == "claims-export":
        return bool(export(grader))
    if action in ("claims-quotes", "claims-claims", "claims-qstate"):
        from src.ui import quote_ledger_ui
        if action == "claims-quotes":
            return quote_ledger_ui.show(grader)
        if action == "claims-claims":
            return quote_ledger_ui.show_claims(grader)
        return quote_ledger_ui.set_state(grader, key)
    if action == "claims-sheet":
        return bool(export(grader, sheet=True))
    if action in ("claims-reply", "claims-rinsert"):     # G.10: right of reply
        from src.ui import right_of_reply_ui
        if action == "claims-reply":
            return right_of_reply_ui.show(grader)
        return right_of_reply_ui.insert(grader, key)
    return False
