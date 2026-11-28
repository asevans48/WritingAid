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


def export(grader: Any, path: str = "") -> str:
    """Write the claims list to a Markdown file the writer chooses. Returns
    the path written ("" when cancelled or nothing to export)."""
    text = list_text(grader)
    from src.ui import notify
    if not text:
        notify.empty(grader, "No claims list", "Run the Critique with Claims ticked first.")
        return ""
    path = path or ask_path(grader)
    if not path:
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


def on_link(grader: Any, action: str) -> bool:
    """``analysis:claims-copy:`` and ``analysis:claims-export:`` (the report's
    two links; ``analysis_menu.on_link`` passes them here)."""
    if action == "claims-copy":
        return copy(grader)
    if action == "claims-export":
        return bool(export(grader))
    return False
