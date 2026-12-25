"""The page as a white sheet (piece N.6).

The writer, 1 Dec 2026: "for write. i am liking a white page with black text
now. can we round the pages borders?" In Nocturne the annotation margin
and the text sit inside one white sheet with 12 px corners on the dark
window (``wrap``); the text column is at most 720 px wide and centred when
the sheet is wider (``Column``). In Light only the corners change (the
style sheet's ``PAGE_CORNERS``); ``wrap`` and ``Column`` do nothing there.

Nothing here is stored or edited: the column is the editor's viewport
margins, a widget setting; the document is never touched.
"""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import QEvent, QObject, Qt
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLayout, QWidget

from src.ui import fonts, theme
from src.ui.ui_kit import filter_parts      # S.24b: a filter looks first that it is whole
from src.ui.seen import word_ink

MEASURE = 720            # the longest line, in px (DESIGN.md, Layout)
INSET = 6                # children sit inside the rounded edge


class Column(QObject):
    """Keeps the text column at most ``MEASURE`` px wide, centred, with the
    editor's viewport margins: a widget setting, never the document (a
    change to the document would read as an edit to the chapter)."""

    def __init__(self, editor: Any):
        super().__init__(editor)
        self.editor = editor
        self._last = None

    def eventFilter(self, obj, event) -> bool:                  # noqa: N802
        if event.type() == QEvent.Type.Resize and filter_parts(self, obj, "editor") is not None:
            self.fit()
        return False

    def fit(self) -> None:
        try:
            ed = self.editor
            bar = ed.verticalScrollBar()
            room = ed.width() - 2 * ed.frameWidth() - (bar.width() if bar.isVisible() else 0)
            side = max(0, (room - MEASURE) // 2)
            if side == self._last:
                return
            self._last = side
            ed.setViewportMargins(side, 0, side, 0)
        except Exception:
            pass


TALL_ENOUGH = 700       # the line above the page shows from this window height


def part_name(chapter_editor: Any) -> str:
    """The manuscript or novella the open chapter belongs to."""
    project = getattr(chapter_editor, "project", None)
    try:
        active = getattr(project, "active_subproject_id", None)
        if active:
            sub = project.get_subproject(active)
            if sub is not None and sub.name:
                return sub.name
        return project.manuscript.title
    except Exception:
        return ""


class PageHead(QWidget):
    """One line above the page: the part in small capitals, then the
    chapter. A label, not a control; nothing new is stored or measured."""

    def __init__(self, chapter_editor: Any, parent=None):
        super().__init__(parent)
        self.ce = chapter_editor
        row = QHBoxLayout(self)
        row.setContentsMargins(4, 2, 4, 4)
        row.setSpacing(6)
        from src.ui.ui_kit import ElidedLabel
        self.part = ElidedLabel()
        fonts.give(self.part, "eyebrow", f"color: {theme.color('ink_soft')};")
        self.slash = QLabel("/")
        fonts.give(self.slash, "eyebrow", f"color: {word_ink('text-faint')};")
        self.chapter = ElidedLabel()
        fonts.give(self.chapter, "button", f"color: {theme.color('text')};")
        row.addWidget(self.part)
        row.addWidget(self.slash)
        row.addWidget(self.chapter, 1)
        self._watch = None
        self.refresh()

    def refresh(self) -> None:
        ch = getattr(self.ce, "chapter", None)
        part = part_name(self.ce)
        title = getattr(ch, "title", "") or ""
        number = getattr(ch, "number", None)
        self.part.setText(part)
        self.slash.setVisible(bool(part))
        self.chapter.setText(f"{number}. {title}" if number else title)

    def showEvent(self, event) -> None:                          # noqa: N802
        super().showEvent(event)
        self.refresh()
        window = self.window()
        if self._watch is None and window is not None and window is not self:
            self._watch = _Height(self)
            window.installEventFilter(self._watch)
        self.fit_to(window.height() if window is not None else 0)

    def fit_to(self, height: int) -> None:
        self.setVisible(height >= TALL_ENOUGH)


class _Height(QObject):
    def __init__(self, head: PageHead):
        super().__init__(head)
        self.head = head

    def eventFilter(self, obj, event) -> bool:                  # noqa: N802
        if event.type() == QEvent.Type.Resize:
            self.head.fit_to(obj.height())
        return False


def _take_all(layout: QLayout):
    widgets = []
    while layout.count():
        item = layout.takeAt(0)
        w = item.widget()
        if w is not None:
            widgets.append(w)
    return widgets


def wrap(chapter_editor: Any, row: QLayout) -> None:
    """The chapter editor's call line: in Nocturne, the margin and the text
    (everything in ``row``) go inside one white sheet."""
    if not theme.is_nocturne():
        return
    ce = chapter_editor
    try:
        sheet = QFrame()
        sheet.setObjectName("pageSheet")
        sheet.setStyleSheet(
            f"QFrame#pageSheet {{ background: {theme.paper('page')};"
            f" border: 1px solid {theme.paper('border')}; border-radius: 12px; }}")
        inner = QHBoxLayout(sheet)
        inner.setContentsMargins(INSET, INSET, INSET, INSET)
        inner.setSpacing(row.spacing() if row.spacing() >= 0 else 0)
        for w in _take_all(row):
            inner.addWidget(w, 1 if w is getattr(ce, "editor", None) else 0)
        row.addWidget(sheet)
        ce.page_sheet = sheet
        editor = getattr(ce, "editor", None)
        if editor is not None:
            editor.setFrameShape(QFrame.Shape.NoFrame)
            column = Column(editor)
            editor.installEventFilter(column)     # fitted on the first resize, once laid out
            ce.page_column = column
    except Exception as e:                       # never break the page
        print(f"[page sheet] {e}")


def head(chapter_editor: Any, outer: QLayout, row: QLayout) -> None:
    """The chapter editor's second call line, once ``row`` is in ``outer``:
    in Nocturne, the line above the page (question o)."""
    if not theme.is_nocturne():
        return
    try:
        line = PageHead(chapter_editor)
        at = outer.indexOf(row)
        outer.insertWidget(at if at >= 0 else outer.count(), line)
        chapter_editor.page_head = line
    except Exception as e:
        print(f"[page sheet] head: {e}")


def one_row(ribbon: Any) -> None:
    """The ribbon's call line: in Nocturne its tools join the tab names'
    row (DESIGN.md, Screen layouts, Write), after the names and the
    Companion button; the row wraps when narrow, as it always did. The same
    widgets, moved; nothing rebuilt. Done a moment later, once the other
    pieces have added to the row."""
    if not theme.is_nocturne():
        return
    from PyQt6.QtCore import QTimer

    def move() -> None:
        try:
            from PyQt6 import sip
            if sip.isdeleted(ribbon) or sip.isdeleted(ribbon.stack):
                return
            row = ribbon.strip.layout()
            if ribbon.line is not None or ribbon.stack.parentWidget() is ribbon.strip:
                return                           # E.3: the one line holds them
            ribbon.layout().removeWidget(ribbon.stack)
            ribbon.stack.setParent(ribbon.strip)
            row.addWidget(ribbon.stack)
            ribbon.stack.show()
            ribbon.updateGeometry()
        except Exception as e:                   # the tools stay on their own row
            print(f"[page sheet] ribbon: {e}")
    QTimer.singleShot(0, move)
