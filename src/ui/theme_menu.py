"""View ▸ Theme ▸ Nocturne / Light (piece N.1).

A ticked pair under one submenu. Choosing one remembers it for the next
start (``theme.store_choice``) and says so in the status bar, in a line that
stays until **OK** is clicked or the theme in use is chosen again (E.13: the
writer clicked Nocturne and saw nothing happen). Nothing restyles the running
window, and nothing is written into a project.
"""

from __future__ import annotations

from typing import Callable, Dict, Optional

from PyQt6.QtGui import QAction, QActionGroup

from src.ui import theme

CHANGES_NEXT_TIME = "The theme changes the next time you open WritingAid."

# The entries, in the order shown, with their words.
ENTRIES = ((theme.NOCTURNE_NAME, "&Nocturne"), (theme.LIGHT_NAME, "&Light"))


def waiting(window, name: str) -> bool:
    """The line that says which theme is waiting for the next start, until it
    is dismissed; away when ``name`` is the theme in use. False when there is
    no status bar to put it in."""
    if window is None or not callable(getattr(window, "statusBar", None)):
        return False
    from PyQt6.QtWidgets import QHBoxLayout, QPushButton, QWidget
    from src.ui.ui_kit import ElidedLabel
    line = getattr(window, "_theme_waiting", None)
    if line is None:
        line = window._theme_waiting = QWidget(window)
        line.setObjectName("themeWaiting")
        row = QHBoxLayout(line)
        row.setContentsMargins(0, 0, 0, 0)
        line.label = ElidedLabel()
        line.label.setProperty("kind_words_skip", True)
        line.ok = QPushButton("OK")
        line.ok.setToolTip("OK: put this line away. The theme still changes at the next start.")
        line.ok.setFlat(True)                      # a word, as the status bar's Undo is
        line.ok.setStyleSheet("QPushButton { text-decoration: underline; padding: 0 6px; }")
        line.ok.clicked.connect(line.hide)
        row.addWidget(line.label, 1)
        row.addWidget(line.ok)
        window.statusBar().addPermanentWidget(line, 1)
    words = dict(ENTRIES)[name].replace("&", "")
    line.label.setText(f"{words} is chosen. {CHANGES_NEXT_TIME}")
    line.setVisible(name != theme.active_name())
    return True


def add_theme_menu(view_menu, parent, notify: Optional[Callable[[str], None]] = None):
    """Add the Theme submenu to ``view_menu`` and return it. ``notify`` shows
    one line in the status bar (``src.ui.notify.done`` by default)."""
    menu = view_menu.addMenu("&Theme")
    menu.setToolTipsVisible(True)
    group = QActionGroup(menu)
    group.setExclusive(True)
    chosen = theme.choice()
    actions: Dict[str, QAction] = {}
    for name, words in ENTRIES:
        action = QAction(words, menu)
        action.setCheckable(True)
        action.setChecked(name == chosen)
        action.setData(name)
        action.setToolTip(f"{words.replace('&', '')}: {CHANGES_NEXT_TIME}")
        group.addAction(action)
        menu.addAction(action)
        actions[name] = action

    def chosen_one(action: QAction) -> None:
        name = action.data()
        if name == theme.choice():
            return
        if not theme.store_choice(name):
            return
        if notify is not None:
            notify(CHANGES_NEXT_TIME)
        elif not waiting(parent, name):
            from src.ui import notify as quiet
            quiet.done(parent, "Theme", CHANGES_NEXT_TIME)

    group.triggered.connect(chosen_one)
    menu.theme_actions = actions          # for tests and the harness
    return menu
