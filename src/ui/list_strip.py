"""The list at the left, closed and opened (piece E.2;
docs/publishing/simple_layout.md, *The list is the way round*).

**‹ List** sits at the list's head, in the project's card, on every screen.
It is the editor's own ``sidebar_toggle_btn`` (◂ Chapters on Write's ribbon
before this piece), moved, and ``ManuscriptEditor._toggle_sidebar`` is still
what a click runs. Closed, the list leaves a narrow **strip** at the window's
left edge on every screen, at start too, with one button, **List ›**: there
is never a window with no way round.

What shows follows the list itself (``left_panel`` hidden or not), whoever
hides it, so the box beside the screens and the strip cannot disagree with
it. The writer's own click is remembered (``layout/list_open``, in the app's
settings); the list closed to make room (``list_room``) is not.
"""

from __future__ import annotations

from typing import Any, Optional

from PyQt6.QtCore import QEvent, QObject, Qt
from PyQt6.QtWidgets import QHBoxLayout, QToolButton, QVBoxLayout, QWidget

from src.ui import layout_words as words

OPEN_KEY = "layout/list_open"


def _deleted(obj: Any) -> bool:
    try:
        from PyQt6 import sip
        return obj is None or sip.isdeleted(obj)
    except Exception:
        return obj is None


# ── Remembered ─────────────────────────────────────────────────────────

def wanted_open() -> bool:
    """Open unless the writer closed it; anything unreadable means open."""
    try:
        from src.ui import ui_kit
        return str(ui_kit._settings().value(OPEN_KEY, "true")).lower() != "false"
    except Exception:
        return True


def remember(is_open: bool) -> None:
    try:
        from src.ui import ui_kit
        s = ui_kit._settings()
        s.setValue(OPEN_KEY, "true" if is_open else "false")
        s.sync()
    except Exception as e:                       # never break a click
        print(f"[list] not remembered: {e}")


# ── The two buttons ────────────────────────────────────────────────────

def _look(btn: QToolButton) -> None:
    from src.ui.ui_kit import PALETTE
    btn.setMinimumSize(0, 0)
    btn.setMaximumSize(16777215, 16777215)
    btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
    btn.setFocusPolicy(Qt.FocusPolicy.TabFocus)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setStyleSheet(
        f"QToolButton {{ border: none; border-radius: 3px; background: transparent;"
        f" color: {PALETTE['ink_soft']}; font-size: 12px; padding: 2px 4px; }}"
        f" QToolButton:hover {{ background: {PALETTE['surface_hover']}; color: {PALETTE['ink']}; }}"
        f" QToolButton:focus {{ border: 2px solid {PALETTE['primary_dark']}; }}")


def _says(btn: QToolButton, text: str, tip: str) -> None:
    btn.setText(text)
    btn.setToolTip(tip)
    btn.setAccessibleName("List")
    btn.setAccessibleDescription(tip.partition(": ")[2])
    btn.setProperty("kind_words_skip", True)


class Strip(QWidget):
    """The list closed: one button at the window's left edge."""

    def __init__(self, manuscript_editor: Any, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.me = manuscript_editor
        self.setObjectName("listStrip")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        from src.ui import theme
        from src.ui.styles import T
        ground = f" background: {T['panel']};" if theme.is_nocturne() else ""
        self.setStyleSheet(f"QWidget#listStrip {{{ground} border-right: 1px solid "
                           f"{T['border-subtle'] if theme.is_nocturne() else T['border']}; }}")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(2, 8, 3, 8)
        self.button = QToolButton(self)
        _look(self.button)
        _says(self.button, words.LIST_OPEN, words.LIST_OPEN_TIP)
        self.button.clicked.connect(self._open)
        lay.addWidget(self.button, 0, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        lay.addStretch(1)
        self._fit()
        self.setVisible(False)

    def _fit(self) -> None:
        self.button.ensurePolished()
        self.setFixedWidth(self.button.sizeHint().width() + 6)

    def showEvent(self, event):                  # noqa: N802 (Qt)
        self._fit()                              # the app's font may have come since
        super().showEvent(event)

    def _open(self, _checked: bool = False) -> None:
        if not _deleted(self.me):
            self.me._toggle_sidebar()


# ── Installing ─────────────────────────────────────────────────────────

class _Follow(QObject):
    """The list shown or hidden, by anyone: its box and the strip with it."""

    def __init__(self, manuscript_editor: Any):
        super().__init__(manuscript_editor.left_panel)
        self.me, self.panel = manuscript_editor, manuscript_editor.left_panel

    def eventFilter(self, obj, event) -> bool:              # noqa: N802
        if event.type() in (QEvent.Type.ShowToParent, QEvent.Type.HideToParent):
            from src.ui.ui_kit import filter_parts       # looks first that it is whole (S.24b)
            parts = filter_parts(self, obj, "panel", "me")
            if parts is not None:
                sync(parts[1])
        return False


def install(manuscript_editor: Any) -> None:
    """The call line in ``write_frame.dress_chapters``, once the project's
    card is there: ‹ List at the card's head."""
    me = manuscript_editor
    btn = getattr(me, "sidebar_toggle_btn", None)
    if btn is None:
        return
    try:
        _look(btn)
        head = getattr(me, "chapters_head", None)
        eyebrow = getattr(head, "eyebrow", None)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        if eyebrow is not None:
            lay = head.layout()
            at = lay.indexOf(eyebrow)
            lay.removeWidget(eyebrow)
            row.addWidget(eyebrow, 1)
            row.addWidget(btn)
            lay.insertLayout(at, row)
            head.first_line = row                # E.2b puts Screens ▾ in it
        else:                                    # no card: a line of its own
            row.addStretch(1)
            row.addWidget(btn)
            me.left_panel.layout().insertLayout(0, row)
        btn.show()
        me._list_follow = _Follow(me)
        me.left_panel.installEventFilter(me._list_follow)
        sync(me)
    except Exception as e:                       # never break the Write tab
        print(f"[list] ‹ List: {e}")


def strip_of(manuscript_editor: Any) -> Strip:
    """The strip: the main window's (``chapters_away.install``), or, where
    Write is on its own, one at the left of Write's splitter."""
    me = manuscript_editor
    strip = getattr(me, "list_strip", None)
    if _deleted(strip):
        strip = me.list_strip = Strip(me)
        me._write_splitter.insertWidget(0, strip)
    return strip


# ── Open and closed ────────────────────────────────────────────────────

def is_open(manuscript_editor: Any) -> bool:
    panel = getattr(manuscript_editor, "left_panel", None)
    return not _deleted(panel) and not panel.isHidden()


def sync(manuscript_editor: Any) -> None:
    """The box beside the screens and the strip, as the list is."""
    me = manuscript_editor
    try:
        if _deleted(me) or _deleted(getattr(me, "left_panel", None)):
            return
        shown = is_open(me)
        box = me.left_panel.parentWidget()
        if box is not None and box.objectName() == "chaptersAway":
            box.setVisible(shown)
        if not shown or not _deleted(getattr(me, "list_strip", None)):
            if getattr(me, "_write_splitter", None) is None and \
                    _deleted(getattr(me, "list_strip", None)):
                return                           # still being built
            strip = strip_of(me)
            strip.setVisible(not shown)
            for shut in (me.left_panel, box):    # what opens it again (layout_capabilities)
                if shut is not None and (shut is me.left_panel
                                         or box.objectName() == "chaptersAway"):
                    shut.setProperty("openedBy", strip.button)
        btn = getattr(me, "sidebar_toggle_btn", None)
        if not _deleted(btn):
            _says(btn, words.LIST_SHUT, words.LIST_SHUT_TIP)
    except Exception as e:                       # never escape an event
        print(f"[list] {e}")


def set_open(manuscript_editor: Any, shown: bool) -> None:
    """Open or close the list; nothing is remembered."""
    panel = getattr(manuscript_editor, "left_panel", None)
    if not _deleted(panel):
        panel.setVisible(shown)
        sync(manuscript_editor)


def toggle(manuscript_editor: Any) -> None:
    """``ManuscriptEditor._toggle_sidebar``: the writer's own click."""
    me = manuscript_editor
    shown = not is_open(me)
    set_open(me, shown)
    remember(shown)
    if shown:
        from src.ui import list_room
        from src.ui.project_title import main_window_of
        list_room.settle(main_window_of(me), list_room.LIST)
