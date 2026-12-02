"""View ▸ Theme ▸ Nocturne / Light (piece N.1).

A ticked pair under one submenu. Choosing one remembers it for the next
start (``theme.store_choice``) and says so once in the status bar; nothing
restyles the running window, and nothing is written into a project.
"""

from __future__ import annotations

from typing import Callable, Dict, Optional

from PyQt6.QtGui import QAction, QActionGroup

from src.ui import theme

CHANGES_NEXT_TIME = "The theme changes the next time you open WritingAid."

# The entries, in the order shown, with their words.
ENTRIES = ((theme.NOCTURNE_NAME, "&Nocturne"), (theme.LIGHT_NAME, "&Light"))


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
        else:
            from src.ui import notify as quiet
            quiet.done(parent, "Theme", CHANGES_NEXT_TIME)

    group.triggered.connect(chosen_one)
    menu.theme_actions = actions          # for tests and the harness
    return menu
