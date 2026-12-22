"""Export ▸ Export Paper (piece Z.14): Publisher Ready's place for Academic
writing (``script_export_ui`` hands over here; the menu entry and the
toolbar's Export both reach it).

The box is the Article's (``article_export_ui``) with the paper's words:
the open section, the whole paper, or another paper (no compilation), and
one tick, **Number the headings** (off). Then the save box (Markdown, HTML
or Word; it asks before replacing a file), then the file. Only the
sources' public details are handed to the export (``article_sources``).
"""

from __future__ import annotations

import os
from typing import Any, Optional

from src.export import paper_export as pe

NUMBER = "Number the headings"
NUMBER_TIP = ("“1 Introduction”, “1.1 …” for the sections and the headings in them; the "
              "abstract and the references are never numbered.")


def make_box(main_window: Any, project: Any) -> Any:
    """The Article's box with the paper's words and the one tick."""
    from PyQt6.QtWidgets import QCheckBox
    from src.models.project_kind import say
    from src.ui import article_export_ui
    from src.ui.export_choice import ExportChoiceBox
    box = ExportChoiceBox(project, "Paper", main_window, show_call=False,
                          part=article_export_ui.open_chapter(main_window, project))
    w = box.choice_widget
    w.one_radio.setText(say(project, "Another manuscript"))
    w.all_radio.setVisible(False)                 # a paper is never a compilation
    w.comp.setVisible(False)
    box.number_box = QCheckBox(NUMBER)
    box.number_box.setChecked(False)
    box.number_box.setToolTip(NUMBER_TIP)
    lay = box.layout()
    lay.insertWidget(max(0, lay.count() - 1), box.number_box)
    return box


def choose(main_window: Any, project: Any):
    """(what to export, numbered) or None when cancelled."""
    box = make_box(main_window, project)
    if not box.exec():
        return None
    return box.choice_widget.choice(), box.number_box.isChecked()


def export(main_window: Any, path: str = "", fmt: str = "", choice: Any = None,
           numbered: Optional[bool] = None) -> bool:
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
        print(f"[paper export] {e}")
    if choice is None:
        got = choose(main_window, project)
        if got is None:
            return False
        choice, picked = got
        numbered = picked if numbered is None else numbered
    numbered = bool(numbered)
    if not path:
        path, chosen = QFileDialog.getSaveFileName(
            main_window, "Export Paper", f"{choice.title}.docx", ";;".join(
                [pe.FORMATS["docx"]] + [v for k, v in pe.FORMATS.items() if k != "docx"]))
        if not path:
            return False
        fmt = next((k for k, v in pe.FORMATS.items() if v == chosen), "")
    ext = path.rsplit(".", 1)[-1].lower() if "." in path.rsplit("/", 1)[-1] else ""
    fmt = fmt or (ext if ext in pe.FORMATS else "docx")
    if fmt not in pe.FORMATS:
        fmt = "docx"
    if ext != fmt and not (fmt == "html" and ext == "htm"):
        path += "." + fmt
        if os.path.exists(path) and QMessageBox.question(   # the save box asked about another name
                main_window, "Replace the file?",
                f"“{os.path.basename(path)}” already exists. Replace it?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel) != QMessageBox.StandardButton.Yes:
            return False
    try:
        ok = pe.export(project, choice.manuscript, path, fmt, scope=choice.scope,
                       chapter=choice.chapter, sources=article_sources.public_sources(project),
                       numbered=numbered)
    except Exception as e:
        print(f"[paper export] {e}")
        ok = False
    if ok:
        notify.done(main_window, "Export Successful", f"Paper exported.\n\nFile: {path}",
                    path=path)
    else:
        QMessageBox.critical(main_window, "Export Failed",
                             "Failed to export the paper. Nothing was changed.")
    return ok
