"""E.10: the harness's screen for Find anything, "export" typed.

The box as Ctrl+K opens it over a stand-in main window that has the app's own
menu bar (``MainWindow._create_menus``, its work left out) and list. Drawn,
not counted.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Dict, Tuple

SCREENS: Dict[str, Tuple[str, str]] = {
    "find_anything": ("dialog", "Find anything (Ctrl+K), with “export” typed (E.10)")}


def build(h: Any, name: str, project: Any):
    """(window, focus) for the screen; ``h`` is the harness module."""
    from PyQt6.QtWidgets import QApplication, QMenuBar
    from src.ui import find_anything
    from src.ui.main_window import MainWindow
    win = h._main_tabs(project, placeholders=True)
    win.chat_side = SimpleNamespace(write_out=lambda: False, current_editor=lambda: None, chat=None)

    class _Bar(type(win)):                       # what the menus call, and nothing done
        def __getattr__(self, name):
            if callable(getattr(MainWindow, name, None)):
                return lambda *a, **k: None
            raise AttributeError(name)
    win.__class__ = _Bar
    win.setMenuBar(QMenuBar(win))
    MainWindow._create_menus(win)
    h._show_full(win)
    box = find_anything.show(win)
    box.line.setText("export")
    QApplication.processEvents()
    box._keep = win
    return box, box
