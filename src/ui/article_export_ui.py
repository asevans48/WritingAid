"""Export ▸ Export Article (piece F.12): Publisher Ready's place for an
Editorial series and Journalism (``script_export_ui`` hands over here; the
menu entry and the toolbar's Export both reach it).

One small box asks what to export (F.14's choice, with "The open part"
first): the open part, the whole series, and, in a project with more than
one series, another series or a compilation. Then the save box (Markdown,
HTML or Word; it asks before replacing a file), then the file. Only the
sources' public details are handed to the export (``article_sources``).
"""

from __future__ import annotations

import os
from typing import Any, Optional

from src.export import article_export as ae


def open_chapter(main_window: Any, project: Any) -> Optional[Any]:
    """The chapter open in the editor, if it is in the open manuscript."""
    try:
        cid = main_window._current_chapter_id()
    except Exception:
        cid = ""
    if not cid:
        return None
    for ch in getattr(getattr(project, "manuscript", None), "chapters", None) or []:
        if ch.id == cid:
            return ch
    return None


def choose(main_window: Any, project: Any):
    """What to export (None when cancelled)."""
    from src.ui.export_choice import ExportChoiceBox
    box = ExportChoiceBox(project, "Article", main_window, show_call=False,
                          part=open_chapter(main_window, project))
    if not box.exec():
        return None
    return box.choice_widget.choice()


def export(main_window: Any, path: str = "", fmt: str = "", choice: Any = None) -> bool:
    from PyQt6.QtWidgets import QFileDialog, QMessageBox
    from src.data import article_sources
    from src.ui import export_choice, notify
    project = getattr(main_window, "current_project", None)
    if project is None or not export_choice.has_content(project):
        QMessageBox.warning(main_window, "No Content", "No manuscript content to export.")
        return False
    try:
        main_window._collect_project_data()
    except Exception as e:
        print(f"[article export] {e}")
    if choice is None:
        choice = choose(main_window, project)
    if choice is None:
        return False
    if not path:
        path, chosen = QFileDialog.getSaveFileName(
            main_window, "Export Article", f"{choice.title}.md", ";;".join(ae.FORMATS.values()))
        if not path:
            return False
        fmt = next((k for k, v in ae.FORMATS.items() if v == chosen), "")
    ext = path.rsplit(".", 1)[-1].lower() if "." in path.rsplit("/", 1)[-1] else ""
    fmt = fmt or (ext if ext in ae.FORMATS else "md")
    if fmt not in ae.FORMATS:
        fmt = "md"
    if ext != fmt and not (fmt == "html" and ext == "htm"):
        path += "." + fmt
        if os.path.exists(path) and QMessageBox.question(   # the save box asked about another name
                main_window, "Replace the file?",
                f"“{os.path.basename(path)}” already exists. Replace it?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel) != QMessageBox.StandardButton.Yes:
            return False
    try:
        ok = ae.export(project, choice.manuscript, path, fmt, scope=choice.scope,
                       chapter=choice.chapter, sources=article_sources.public_sources(project))
    except Exception as e:
        print(f"[article export] {e}")
        ok = False
    if ok:
        notify.done(main_window, "Export Successful", f"Article exported.\n\nFile: {path}",
                    path=path)
    else:
        QMessageBox.critical(main_window, "Export Failed",
                             "Failed to export the article. Nothing was changed.")
    return ok
