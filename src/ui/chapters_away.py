"""The list beside every screen (pieces N.5 and E.2).

N.5 (the writer's answer to question e, 30 Nov 2026) put the chapters list
beside the other screens in Nocturne, in a window 1280 px wide or more. E.2
(15 Dec, "one list, one page, one panel") has it there always: in both
themes, at every width, beside Write too.

**One list, moved once.** The list is Write's own ``left_panel`` (the
project's card with ‹ List, Prev / Next, the tree, the add and move buttons,
the goal's foot). ``install`` moves it, whole, into the box at the main
window's left edge, and there it stays, at the width the writer gave it.
Nothing is built twice. Closed, it leaves a strip (``list_strip``); where
there is no room for it, a screen and the side panel, ``list_room`` says
which gives way.

* Choosing a chapter in it away from Write opens it, on Write (E.2b: the
  list is the way to every screen, and a part is Write on it). The side
  panel's Change ▾ opens another part and stays on the screen in front.
* With Write in its own window the list stays in the main window.
* A ``ManuscriptEditor`` with no main window (tests, the harness) keeps the
  list in its own splitter.
"""

from __future__ import annotations

from typing import Any, Optional

from PyQt6.QtCore import QEvent, QObject
from PyQt6.QtWidgets import QVBoxLayout, QWidget


def _deleted(obj: Any) -> bool:
    try:
        from PyQt6 import sip
        return obj is None or sip.isdeleted(obj)
    except Exception:
        return obj is None


class Box(QWidget):
    """The left edge's box that holds the list."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("chaptersAway")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.setVisible(False)


class _Watch(QObject):
    """Sees to the room again when the main window changes width."""

    def __init__(self, main_window: Any):
        super().__init__(main_window)
        self.mw = main_window

    def eventFilter(self, obj, event) -> bool:              # noqa: N802
        if event.type() == QEvent.Type.Resize:
            from src.ui.ui_kit import filter_parts       # looks first that it is whole (S.24b)
            parts = filter_parts(self, obj, "mw")
            if parts is not None:
                place(parts[0])
        return False


def install(main_window: Any) -> Optional[Box]:
    """The side panel's call line (``chat_side.install``)."""
    try:
        from src.ui import list_strip
        me = getattr(main_window, "manuscript_editor", None)
        splitter = main_window.main_splitter
        strip, box = list_strip.Strip(me), Box()
        splitter.insertWidget(0, strip)
        splitter.insertWidget(1, box)
        for i, stretch in enumerate((0, 0, 3, 1)):
            if i < splitter.count():
                splitter.setStretchFactor(i, stretch)
        for i in (0, 1):                         # dragged to nothing, it would have no way back
            splitter.setCollapsible(i, False)
        main_window.chapters_away = box
        from src.ui import list_room
        splitter.splitterMoved.connect(lambda *_: list_room.dragged(main_window))
        if me is not None:
            me.list_strip = strip
        main_window._chapters_watch = _Watch(main_window)
        main_window.installEventFilter(main_window._chapters_watch)
        tree = getattr(me, "manuscript_tree", None)
        if tree is not None:
            tree.itemDoubleClicked.connect(lambda item, _c: _is_screen(item) or _to_write(main_window))
        place(main_window)
        if me is not None and not list_strip.wanted_open():
            list_strip.set_open(me, False)       # closed when the app was last used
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
    """Whether the list belongs in the main window's box: whenever there is
    a list (E.2; N.5 asked for Nocturne and 1280 px)."""
    me = getattr(main_window, "manuscript_editor", None)
    return me is not None and not _deleted(getattr(me, "left_panel", None))


def place(main_window: Any) -> None:
    """Put the list in the main window's box (once), and see that there is
    room. Called whenever the side panel is placed, and on a resize."""
    box = getattr(main_window, "chapters_away", None)
    if box is None or _deleted(box) or not wanted_away(main_window):
        return
    me = main_window.manuscript_editor
    panel = me.left_panel
    from src.ui import list_room, list_strip
    if panel.parentWidget() is not box:
        shown = not panel.isHidden()
        try:
            box.layout().addWidget(panel)
            box.setMinimumWidth(panel.minimumSizeHint().width())
            box.setMaximumWidth(panel.maximumWidth())
        except Exception as e:                   # never lose the list: put it back
            print(f"[chapters away] {e}")
            splitter = getattr(me, "_write_splitter", None)
            if not _deleted(splitter) and panel.parentWidget() is box:
                splitter.insertWidget(0, panel)
        panel.setVisible(shown)
        list_strip.sync(me)
    list_room.settle(main_window)


def _is_screen(item: Any) -> bool:
    from src.ui import manuscript_tree, project_root, screen_rows
    return item.data(0, manuscript_tree.KIND) in (screen_rows.SCREEN, project_root.PROJECT)


def _to_write(main_window: Any) -> None:
    """A double-click on a chapter beside another screen goes to Write."""
    box = getattr(main_window, "chapters_away", None)
    me = getattr(main_window, "manuscript_editor", None)
    if box is None or me is None or _deleted(getattr(me, "left_panel", None)):
        return
    if me.left_panel.parentWidget() is not box:
        return
    try:
        from src.ui import list_room, screen_groups
        if not list_room.on_write(main_window):
            screen_groups.show(main_window, me)
    except Exception as e:
        print(f"[chapters away] to Write: {e}")
