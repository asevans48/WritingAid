"""The chat's prompts for J.10's byte-for-byte test (not a test file).

``capture(folder)`` opens copies of three projects saved before phase J
(tests/fixtures/before_phase_j) in a real main window and builds the
chat's request for each mode as the chat does: the context
(``_build_chat_context``), the context block (``ChatWorker``), and the
system prompt for the mode (``chat_preview.system``). The copies saved
before J.10 are in ``tests/data/j10_chat_before.json``.

* ``novel``: a Novel project with one subproject;
* ``hybrid``: the hybrid project with nothing read (no link, no tick);
* ``novella``: a novel with novellas, a novella open, no links.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_j"
MODES = ("general", "chapter_focus", "plot")
MESSAGE = "What does the keeper know about the storm?"
CASES = (("novel", "novel_plain", False), ("hybrid", "hybrid", False),
         ("novella", "novel_novellas", True))


def window(app: Any, patch: Any) -> Any:
    """A main window with no project; ``patch(obj, name, value)`` sets what
    a test needs (a test's ``monkeypatch.setattr``, undone after it)."""
    from PyQt6.QtWidgets import QMessageBox
    from src.ui.main_window import MainWindow
    for name in ("information", "warning", "critical", "question"):
        patch(QMessageBox, name, staticmethod(lambda *a, **k: QMessageBox.StandardButton.No))
    patch(MainWindow, "_startup_load_project", lambda self: None)
    patch(MainWindow, "_confirm_unsaved_changes", lambda self: True)
    win = MainWindow()
    win.resize(1440, 900)
    win.show()
    app.processEvents()
    return win


def open_copy(app: Any, win: Any, folder: Path, name: str) -> Any:
    from src.models.project import WriterProject
    dest = folder / name
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(BEFORE / name, dest)
    path = next(dest.glob("*.writerproj"))
    win.current_project = WriterProject.load_project(str(path))
    win._load_project_into_ui()
    app.processEvents()
    return win.current_project


def prompts(win: Any) -> Dict[str, str]:
    """{mode: the system prompt and the context block, as the chat sends them}."""
    from src.ai import chat_preview
    from src.ui.main_window import ChatWorker
    out: Dict[str, str] = {}
    for mode in MODES:
        ctx = win._build_chat_context(mode=mode, user_message=MESSAGE)
        ctx["_project"] = win.current_project
        block = ChatWorker(message=MESSAGE, context=ctx, mode=mode)._build_context_prompt() or ""
        system = chat_preview.system(mode, ctx) or ""
        out[mode] = f"{system}\n\n=== CONTEXT ===\n{block}"
    return out


def close(app: Any, win: Any) -> None:
    try:
        win._autosave_timer.stop()
    except Exception:
        pass
    from src.ui import background
    background.wait_all(10000)
    win.hide()
    win.deleteLater()
    app.processEvents()


def capture(folder: Path, patch: Any = None) -> Dict[str, Dict[str, str]]:
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    undo = []

    def keep(obj: Any, name: str, value: Any) -> None:
        undo.append((obj, name, obj.__dict__.get(name, _NONE)))
        setattr(obj, name, value)
    win = window(app, patch or keep)
    out: Dict[str, Dict[str, str]] = {}
    try:
        for key, name, novella in CASES:
            p = open_copy(app, win, folder, name)
            if novella:
                win.manuscript_editor.switch_subproject(p.subprojects[0].id)
                app.processEvents()
            out[key] = prompts(win)
    finally:
        close(app, win)
        for obj, name, was in reversed(undo):
            if was is _NONE:
                delattr(obj, name)
            else:
                setattr(obj, name, was)
    return out


_NONE = object()
