"""N.5: the harness's screens for the chapters list beside every screen.

The Characters screen with Write's chapters list beside it, as away from
Write in Nocturne: the list (``manuscript_editor.left_panel``, dressed by
``write_frame``) moved into the box at the window's left edge
(``chapters_away.Box``) by ``chapters_away.place``, in a stand-in main
window. In Light ``chapters_away`` does nothing, so the screen shows
Characters alone, as today.

* ``chapters_away``: a Novel;
* ``chapters_away_<kind>``: the same for each other kind (its words).

Drawn, not counted: the screen's own counts are Characters', counted as
before; the list's are Write's.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, Tuple

import kind_samples

KINDS = kind_samples.NEW_KINDS
SCREENS: Dict[str, Tuple[str, str]] = {
    "chapters_away": ("page", "Characters with Write's chapters list beside it, as away from "
                              "Write (N.5, Nocturne). Drawn, not counted")}
for _k in KINDS:
    SCREENS[f"chapters_away_{_k}"] = (
        "page", f"The same for a {_k.replace('_', ' ')} sample, its words on screen (N.5). "
                "Drawn, not counted")


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from PyQt6.QtWidgets import QMainWindow, QSplitter, QStackedWidget
    from src.models import project_kind as pk
    from src.ui import chapters_away, kind_words
    kind = name[len("chapters_away_"):] if name.startswith("chapters_away_") else ""
    if kind:
        folder = Path(tempfile.mkdtemp(prefix=f"chaps_{kind}_", dir=os.environ.get("HOME")))
        p = kind_samples.build(kind, folder)
        pk.set_current(p)
        kind_words.install_filter()
    else:
        p = h._sample_project()
    me = h._page("write", p)
    page = h._page("characters", p)
    win = QMainWindow()
    stack = QStackedWidget()
    stack.addWidget(me)
    stack.addWidget(page)
    stack.setCurrentWidget(page)
    win.main_splitter = QSplitter()
    win.main_splitter.addWidget(stack)
    win.setCentralWidget(win.main_splitter)
    win.manuscript_editor = me
    win.screen_groups = SimpleNamespace(current_screen=lambda: page)
    win.chat_side = SimpleNamespace(write_out=lambda: False)
    chapters_away.install(win)
    h._show_full(win)
    chapters_away.place(win)
    if kind:
        kind_words.relabel(win)
        win.setProperty("kinds_project", p)
    win._keep = (me, page)
    return win, page
