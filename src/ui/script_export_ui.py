"""The Export menu's Script and Transcript (piece F.11): Publisher Ready's
place for a Video series and a Podcast; and the Article (F.12) for an
Editorial series and Journalism (``article_export_ui``).

``install`` relabels the one existing entry as the menu opens; ``takes``
and ``export`` are the main window's two call lines in
``_export_manuscript`` (the menu entry and the toolbar's Export both go
there). A Novel's entry, its text and what it does are exactly as before.
"""

from __future__ import annotations

from typing import Any, Optional

from src.export import script_export as se

_ORIGINAL = "script_export_original"


def relabel(action: Any, project: Any) -> None:
    """Publisher Ready's entry as the kind's export, or back as it was."""
    try:
        what = se.entry(project)
        if what:
            if action.property(_ORIGINAL) is None:
                action.setProperty(_ORIGINAL, [action.text(), action.toolTip()])
            action.setText(se.MENU[what])
            action.setToolTip(se.TIPS[what])
        else:
            old = action.property(_ORIGINAL)
            if old is not None:
                action.setText(old[0])
                action.setToolTip(old[1])
                action.setProperty(_ORIGINAL, None)
    except Exception as e:                       # a label never breaks the menu
        print(f"[script export] {e}")


def install(main_window: Any, menu: Any, action: Any) -> None:
    """Connected before 9.2's ordering, so it always sees Publisher Ready's
    own text for a Novel."""
    menu.aboutToShow.connect(
        lambda: relabel(action, getattr(main_window, "current_project", None)))


def takes(project: Any, format_type: str) -> bool:
    """Publisher Ready is the Script or the Transcript for this project."""
    return format_type == "publisher" and se.entry(project) is not None


def export(main_window: Any, path: str = "", fmt: str = "", shots: bool = False) -> bool:
    """The Script or the Transcript: what to export (F.14's box, with
    novellas), the save box, then the file. For the Script the save box
    offers "Word, also the shot list" (G.3; ``shots`` when a path is given),
    and for both the teleprompter and the captions (G.4)."""
    from PyQt6.QtWidgets import QFileDialog, QMessageBox
    from src.ui import export_choice, notify
    project = getattr(main_window, "current_project", None)
    what = se.entry(project)
    if what is None:
        return False
    if what == se.ARTICLE:                       # F.12: its own box and formats
        from src.ui import article_export_ui
        return article_export_ui.export(main_window, path, fmt)
    if what == se.PAPER:                         # Z.14: the paper's own
        from src.ui import paper_export_ui
        return paper_export_ui.export(main_window, path, fmt)
    if not export_choice.has_content(project):
        QMessageBox.warning(main_window, "No Content", "No manuscript content to export.")
        return False
    try:
        main_window._collect_project_data()
    except Exception as e:
        print(f"[script export] {e}")
    choice = export_choice.choose(main_window, project, what)
    if choice is None:
        return False
    name = se.LABELS[what]
    types = se.save_types(what)
    if not path:
        path, chosen = QFileDialog.getSaveFileName(
            main_window, f"Export {name}", f"{choice.title} - {name}.docx",
            ";;".join(t[0] for t in types))
        if not path:
            return False
        fmt, shots = next(((k, also) for v, k, also in types if v == chosen), ("", False))
    fmt = fmt or (path.rsplit(".", 1)[-1].lower() if "." in path else "docx")
    fmt = {"html": "prompter_html"}.get(fmt, fmt)      # G.4: a typed .html, .srt, .vtt
    if not se.known(fmt):
        fmt = "docx"
    ext = se.extension(fmt)
    if not path.lower().endswith("." + ext):
        path += "." + ext
    try:
        ok = se.export(project, choice.manuscript, path, fmt, what,
                       shots=shots and what == se.SCRIPT)
    except Exception as e:
        print(f"[script export] {e}")
        ok = False
    if ok:
        from src.export import prompter_export as pe
        done = pe.done_line(project, fmt) or f"{name} exported."
        notify.done(main_window, "Export Successful", f"{done}\n\nFile: {path}", path=path)
    else:
        QMessageBox.critical(main_window, "Export Failed",
                             f"Failed to export the {name.lower()}. Nothing was changed.")
    return ok


def label(project: Any) -> Optional[str]:
    what = se.entry(project)
    return se.LABELS[what] if what else None
