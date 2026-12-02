"""The chapters list beside every screen (piece N.5).

The writer's answer to question e (30 Nov 2026): the chapters list sits at
the left of Story, Revise, Publish and Studio as it does on Write, when
the window is 1280 px wide or more. In Nocturne only: Light is today's app.

**One list, moved** (as D.20 moves the side panel, ``panel_away``). The
list is Write's own ``left_panel`` (the head card, Prev / Next, the tree,
the add and move buttons, the goal's bar). Away from Write it is moved,
whole, into the box at the main window's left edge, and back into Write's
splitter when Write shows, at the width it had. Nothing is built twice.

* Choosing a chapter in it away from Write makes it the open chapter, as
  it always did (the side panel follows, as Change ▾ makes it).
* Double-clicking a chapter there goes to Write on it.
* Below 1280 px wide, with Write in its own window, or when the writer
  hid the list in Write (‹ Chapters), it stays in Write.
"""

from __future__ import annotations

from typing import Any, List, Optional

from PyQt6.QtCore import QEvent, QObject
from PyQt6.QtWidgets import QVBoxLayout, QWidget

from src.ui import theme
from src.ui.styles import T

WIDE_ENOUGH = 1280


def _deleted(obj: Any) -> bool:
    try:
        from PyQt6 import sip
        return obj is None or sip.isdeleted(obj)
    except Exception:
        return obj is None


class Box(QWidget):
    """The left edge's box that holds the list away from Write."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("chaptersAway")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.setVisible(False)


class _Watch(QObject):
    """Places the list again when the main window changes width."""

    def __init__(self, main_window: Any):
        super().__init__(main_window)
        self.mw = main_window

    def eventFilter(self, obj, event) -> bool:              # noqa: N802
        if obj is self.mw and event.type() == QEvent.Type.Resize:
            place(self.mw)
        return False


def install(main_window: Any) -> Optional[Box]:
    """The side panel's call line (``chat_side.install``): Nocturne only."""
    if not theme.is_nocturne():
        return None
    try:
        splitter = main_window.main_splitter
        box = Box()
        splitter.insertWidget(0, box)
        for i, stretch in enumerate((0, 3, 1)):
            if i < splitter.count():
                splitter.setStretchFactor(i, stretch)
        main_window.chapters_away = box
        main_window._chapters_watch = _Watch(main_window)
        main_window.installEventFilter(main_window._chapters_watch)
        tree = getattr(getattr(main_window, "manuscript_editor", None), "manuscript_tree", None)
        if tree is not None:
            tree.itemDoubleClicked.connect(lambda *_: _to_write(main_window))
        return box
    except Exception as e:
        print(f"[chapters away] not installed: {e}")
        return None


def _write_out(main_window: Any) -> bool:
    side = getattr(main_window, "chat_side", None)
    try:
        return bool(side is not None and side.write_out())
    except Exception:
        return False


def _current(main_window: Any) -> Any:
    groups = getattr(main_window, "screen_groups", None)
    if groups is not None:
        try:
            return groups.current_screen()
        except Exception:
            pass
    tabs = getattr(main_window, "tab_widget", None)
    return tabs.currentWidget() if tabs is not None else None


def wanted_away(main_window: Any) -> bool:
    """Whether the list belongs beside the screen now."""
    me = getattr(main_window, "manuscript_editor", None)
    panel = getattr(me, "left_panel", None)
    if me is None or _deleted(panel) or not theme.is_nocturne():
        return False
    return (main_window.width() >= WIDE_ENOUGH and _current(main_window) is not me
            and not _write_out(main_window))


def place(main_window: Any) -> None:
    """Put Write's chapters list where it belongs: beside the screen, or in
    Write. Called whenever the side panel is placed, and on a resize."""
    box = getattr(main_window, "chapters_away", None)
    me = getattr(main_window, "manuscript_editor", None)
    if box is None or _deleted(box) or me is None:
        return
    panel = getattr(me, "left_panel", None)
    splitter = getattr(me, "_write_splitter", None)
    if _deleted(panel) or _deleted(splitter):
        return
    try:
        away = wanted_away(main_window)
        here = panel.parentWidget() is box
        if away and not here:
            if not panel.isVisibleTo(me):          # the writer hid it (‹ Chapters): it stays
                box.setVisible(False)
                return
            me._chapters_sizes = splitter.sizes()
            box.layout().addWidget(panel)
            panel.setVisible(True)
            box.setMinimumWidth(panel.minimumSizeHint().width())
            box.setMaximumWidth(panel.maximumWidth())
            box.setVisible(True)
        elif not away and here:
            splitter.insertWidget(0, panel)
            sizes: List[int] = getattr(me, "_chapters_sizes", []) or []
            if len(sizes) == splitter.count():
                splitter.setSizes(sizes)
            box.setVisible(False)
        elif not away:
            box.setVisible(False)
    except Exception as e:                       # never lose the list: put it back
        print(f"[chapters away] {e}")
        try:
            if panel.parentWidget() is box:
                splitter.insertWidget(0, panel)
            box.setVisible(False)
        except Exception:
            pass


def _to_write(main_window: Any) -> None:
    """A double-click on a chapter beside another screen goes to Write."""
    box = getattr(main_window, "chapters_away", None)
    me = getattr(main_window, "manuscript_editor", None)
    if box is None or me is None or getattr(me, "left_panel", None) is None:
        return
    if me.left_panel.parentWidget() is not box:
        return
    try:
        from src.ui import screen_groups
        screen_groups.show(main_window, me)
    except Exception as e:
        print(f"[chapters away] to Write: {e}")
