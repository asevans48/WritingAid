"""Drawing the preview's pages (piece E.7; docs/publishing/simple_layout.md,
*The preview*).

``Sheet`` lays a ``preview_pages.Page`` out in a ``QTextDocument`` of its own
and paints it: the pages of a look with a paper one under another, each a
white sheet (the page's paper colour in both themes) with its running header
or its number, scaled to the width there is; a look with no paper (E-book) as
one column that scrolls. Its words are never under ``LEAST_PX``, the type
scale's smallest size (LF.8b; LF.3 had let them go to about 7). In a narrow
panel the sheet's margins are out of sight first; in one too narrow for a
whole line at that size (under about 420 px), it starts where the lines do
and is moved sideways, with a bar under it, to see their ends.

It is a picture: the text can be selected and copied, nothing can be typed,
no link opens and nothing is loaded.
"""

from __future__ import annotations

import math
from contextlib import contextmanager
from typing import Any, Iterator, List, Optional, Tuple

from PyQt6.QtCore import QEvent, QPointF, QRectF, QSizeF, Qt, pyqtSignal
from PyQt6.QtGui import (QAbstractTextDocumentLayout, QColor, QFont, QKeySequence, QPainter, QPalette,
                         QTextCursor, QTextDocument)
from PyQt6.QtWidgets import QAbstractScrollArea, QApplication, QFrame

from src.export import standard_manuscript as sm
from src.ui import theme

PAD, GAP = 8, 12                 # round the sheets, and between two
LEAST_PX = 10                    # DESIGN.md's smallest; the body's words are 12 points on paper
EDGE = 4                         # beside the lines when the margins are out of sight
BODY_PT = 12
MOST = 1.25                      # no larger than this, however wide the panel
COLUMN = 34 * 16                 # E-book: 34 em of a 16 px font
COLUMN_MARGIN = 18


class _Doc(QTextDocument):
    """Nothing is fetched: a picture or a style sheet it names stays away."""

    def loadResource(self, _kind, _url):                        # noqa: N802
        return None


class Sheet(QAbstractScrollArea):
    moved = pyqtSignal()                     # another page may be in view, or their count changed
    by_hand = pyqtSignal()                   # the writer scrolled it, or took hold of its text

    def __init__(self, parent: Any = None):
        super().__init__(parent)
        self.setObjectName("previewSheet")
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)   # until a line does not fit
        self.viewport().setCursor(Qt.CursorShape.IBeamCursor)
        self.page: Any = None                # what is drawn (``preview_pages.Page``)
        self.doc: Optional[QTextDocument] = None
        self.laid_out = 0                    # how many times: the tests count, never time
        self._k = 1.0                        # the document's units in one point
        self._scale = 1.0                    # px on screen for one point
        self._pages = 0
        self._side = 0                       # where the sideways scroll starts
        self._picked: Optional[QTextCursor] = None
        self._own = 0                        # the sheet is moving itself
        self.verticalScrollBar().valueChanged.connect(self._scrolled)

    def _scrolled(self, _value: int) -> None:
        self.moved.emit()
        if not self._own:
            self.by_hand.emit()

    @contextmanager
    def _itself(self) -> Iterator[None]:
        self._own += 1
        try:
            yield
        finally:
            self._own -= 1

    def go_to(self, value: int) -> None:
        """Scrolled there by the app, not by the writer."""
        with self._itself():
            self.verticalScrollBar().setValue(value)

    # ── What is drawn ────────────────────────────────────────────────

    def show_page(self, page: Any, keep: bool = True) -> bool:
        """Draw ``page``. ``keep``: the place scrolled to stays (the same part
        made again). False when it is what is drawn already."""
        if page is not None and page == self.page:
            return False
        at = self.verticalScrollBar().value() if keep and self.page is not None else 0
        new_look = self.page is None or page is None or page.paper != self.page.paper
        self.page, self._picked = page, None
        self.doc = self._laid_out(page) if page is not None else None
        with self._itself():
            self._measure(centre=new_look)
        self.go_to(at)
        self.viewport().update()
        self.moved.emit()
        return True

    def _laid_out(self, page: Any) -> QTextDocument:
        doc = _Doc(self)
        doc.setUndoRedoEnabled(False)
        self._k = page.per_point(self.logicalDpiY())
        if page.paper is not None:           # the sizes first, so it is laid out once
            doc.setDocumentMargin(page.paper.margin * self._k)
            doc.setPageSize(QSizeF(page.paper.width * self._k, page.paper.height * self._k))
        else:
            doc.setDocumentMargin(COLUMN_MARGIN)
            doc.setTextWidth(self._column())
        doc.setHtml(page.html)
        self._pages = doc.pageCount() if page.paper is not None else 0
        self.laid_out += 1
        old, self._old = getattr(self, "_old", None), doc
        if old is not None:
            old.deleteLater()
        return doc

    def _column(self) -> float:
        return float(max(160, min(COLUMN, self.viewport().width() - 2 * PAD)))

    def page_count(self) -> int:
        """0 for a look with no pages."""
        return self._pages

    def current_page(self) -> int:
        """The page across the middle of what is in view, from 1."""
        if not self._pages:
            return 0
        middle = self.verticalScrollBar().value() + self.viewport().height() / 2 - PAD
        return max(1, min(self._pages, int(middle // (self._sheet().height() + GAP)) + 1))

    # ── Where things are ─────────────────────────────────────────────

    def _sheet(self) -> QSizeF:
        """One sheet on the screen."""
        if self.doc is None:
            return QSizeF(0, 0)
        if self.page.paper is None:
            return self.doc.size()
        return QSizeF(self.page.paper.width * self._scale, self.page.paper.height * self._scale)

    def _measure(self, centre: bool = False) -> None:
        room, high = self.viewport().width(), self.viewport().height()
        bar, side = self.verticalScrollBar(), self.horizontalScrollBar()
        if self.doc is None:
            bar.setRange(0, 0)
            side.setRange(0, 0)
            return
        paper, whole_lines = self.page.paper, True
        if paper is None:
            self._scale = 1.0
        else:
            sheet = (room - 2 * PAD) / paper.width
            self._scale = max(LEAST_PX / BODY_PT, min(MOST, sheet))
            whole_lines = (paper.width - 2 * paper.margin) * self._scale + 2 * EDGE <= room
        size = self._sheet()
        n = max(1, self._pages)
        whole = 2 * PAD + n * size.height() + (n - 1) * GAP
        wide = size.width() + 2 * PAD
        bar.setPageStep(high)
        bar.setSingleStep(24)
        bar.setRange(0, max(0, round(whole - high)))
        untouched = side.maximum() == 0 or side.value() == self._side
        side.setPageStep(room)
        side.setSingleStep(24)
        side.setRange(0, max(0, round(wide - room)))
        self._side = side.maximum() // 2                 # the two margins are cut alike
        if not whole_lines:                              # from the start of the lines
            self._side = min(side.maximum(), round(PAD + paper.margin * self._scale - EDGE))
        self.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff if whole_lines else Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        if centre or untouched:
            side.setValue(self._side)

    def _corner(self, n: int) -> QPointF:
        """Sheet ``n``'s top left corner in the viewport, from 0."""
        size = self._sheet()
        spare = self.viewport().width() - size.width()
        x = max(PAD, spare / 2) - self.horizontalScrollBar().value()
        return QPointF(round(x), round(PAD + n * (size.height() + GAP)
                                       - self.verticalScrollBar().value()))

    def _zoom(self) -> float:
        """Px on screen for one of the document's units."""
        return self._scale / self._k if self.page.paper is not None else 1.0

    def block_y(self, number: int) -> Optional[Tuple[float, float]]:
        """The top and bottom of block ``number``, as the scroll bar counts."""
        if self.doc is None:
            return None
        block = self.doc.findBlockByNumber(number)
        if not block.isValid():
            return None
        box = self.doc.documentLayout().blockBoundingRect(block)
        return self._down(box.top()), self._down(max(box.top(), box.bottom() - 1))

    def _down(self, y: float) -> float:
        if not self._pages:
            return PAD + y * self._zoom()
        high = self.page.paper.height * self._k
        n = min(self._pages - 1, int(y // high))
        return PAD + n * (self._sheet().height() + GAP) + (y - n * high) * self._zoom()

    def _at(self, point: QPointF) -> int:
        """The place in the text under ``point``, the nearest there is."""
        size = self._sheet()
        n = int((point.y() + self.verticalScrollBar().value() - PAD) // (size.height() + GAP))
        n = max(0, min(max(1, self._pages) - 1, n))
        at = (point - self._corner(n)) / self._zoom()
        if self._pages:
            high = self.page.paper.height * self._k
            at.setY(max(0.0, min(high - 1, at.y())) + n * high)
        return self.doc.documentLayout().hitTest(at, Qt.HitTestAccuracy.FuzzyHit)

    # ── Qt's ─────────────────────────────────────────────────────────

    def resizeEvent(self, event) -> None:                       # noqa: N802
        super().resizeEvent(event)
        bar = self.verticalScrollBar()
        share = bar.value() / bar.maximum() if bar.maximum() else 0.0
        if self.doc is not None and self.page.paper is None and self.doc.textWidth() != self._column():
            self.doc.setTextWidth(self._column())
        with self._itself():
            self._measure()
        self.go_to(round(share * bar.maximum()))
        self.moved.emit()

    def paintEvent(self, event) -> None:                        # noqa: N802
        painter = QPainter(self.viewport())
        painter.fillRect(event.rect(), QColor(theme.color("canvas" if theme.is_nocturne() else "elevated")))
        if self.doc is None:
            return
        size = self._sheet()
        for n in range(max(1, self._pages)):
            box = QRectF(self._corner(n), size)
            if box.bottom() < event.rect().top():
                continue
            if box.top() > event.rect().bottom():
                break
            self._paint_sheet(painter, n, box, QRectF(event.rect()))

    def _paint_sheet(self, painter: QPainter, n: int, box: QRectF, seen: QRectF) -> None:
        ink = QColor(self.page.ink) if self.page.ink else theme.paper_qcolor("page-text")
        ground = QColor(self.page.ground) if self.page.ground else theme.paper_qcolor("page")
        painter.save()
        painter.setPen(ground if self.page.ground else theme.paper_qcolor("border"))
        painter.setBrush(ground)
        painter.drawRect(box)
        painter.setRenderHints(QPainter.RenderHint.TextAntialiasing | QPainter.RenderHint.Antialiasing)
        painter.setClipRect(box.intersected(seen))
        painter.translate(box.topLeft())
        paper = self.page.paper
        if paper is not None:
            painter.save()
            painter.scale(self._scale, self._scale)
            self._paint_margins(painter, n + 1, paper, ink)
            painter.restore()
        painter.scale(self._zoom(), self._zoom())
        down = n * paper.height * self._k if paper is not None else 0.0
        painter.translate(0, -down)
        context = QAbstractTextDocumentLayout.PaintContext()
        context.palette = QPalette(self.palette())
        context.palette.setColor(QPalette.ColorRole.Text, ink)
        part = box.intersected(seen).translated(-box.topLeft())
        z = self._zoom()
        context.clip = QRectF(part.x() / z, part.y() / z + down, part.width() / z, part.height() / z)
        if self._picked is not None and self._picked.hasSelection():
            chosen = QAbstractTextDocumentLayout.Selection()
            chosen.cursor = self._picked
            own = self.page.ground is not None       # light words on dark: the two swapped
            chosen.format.setBackground(ink if own else theme.paper_qcolor("selection"))
            chosen.format.setForeground(ground if own else ink)
            context.selections = [chosen]
        painter.setClipRect(context.clip, Qt.ClipOperation.IntersectClip)
        self.doc.documentLayout().draw(painter, context)
        painter.restore()

    def _paint_margins(self, painter: QPainter, number: int, paper: Any, ink: QColor) -> None:
        """The running header with the page's number, or the number alone
        where Qt's printing puts it. In points."""
        painter.setPen(ink)
        if self.page.header is not None:
            font = QFont(sm.FONT)
            font.setPixelSize(round(sm.SIZE.pt))
            painter.setFont(font)
            painter.drawText(QRectF(paper.margin, paper.header, paper.width - 2 * paper.margin, 18),
                             int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop),
                             f"{self.page.header}{number}")
        elif paper.numbered:
            font = QFont(self.doc.defaultFont())
            font.setPixelSize(max(9, round(font.pointSizeF()), math.ceil(LEAST_PX / self._scale)))
            painter.setFont(font)
            painter.drawText(QRectF(paper.margin, paper.height - paper.margin + 5,
                                    paper.width - 2 * paper.margin, 18),
                             int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop), str(number))

    # ── Selecting and copying ────────────────────────────────────────

    def mousePressEvent(self, event) -> None:                   # noqa: N802
        if self.doc is None or event.button() != Qt.MouseButton.LeftButton:
            return
        self._picked = QTextCursor(self.doc)
        self._picked.setPosition(max(0, self._at(event.position())))
        self.by_hand.emit()
        self.viewport().update()

    def mouseMoveEvent(self, event) -> None:                    # noqa: N802
        if self._picked is None or not event.buttons() & Qt.MouseButton.LeftButton:
            return
        y, bar = event.position().y(), self.verticalScrollBar()
        if y < 0 or y > self.viewport().height():               # on past the edge
            bar.setValue(bar.value() + round(y if y < 0 else y - self.viewport().height()))
        self._picked.setPosition(max(0, self._at(event.position())), QTextCursor.MoveMode.KeepAnchor)
        self.viewport().update()

    def mouseDoubleClickEvent(self, event) -> None:             # noqa: N802
        if self.doc is not None:
            self._picked = QTextCursor(self.doc)
            self._picked.setPosition(max(0, self._at(event.position())))
            self._picked.select(QTextCursor.SelectionType.WordUnderCursor)
            self.viewport().update()

    def selected(self) -> str:
        if self._picked is None:
            return ""
        return self._picked.selectedText().replace("\u2029", "\n").replace("\u2028", "\n")

    def event(self, event) -> bool:
        if event.type() == QEvent.Type.ShortcutOverride and (
                event.matches(QKeySequence.StandardKey.Copy)
                or event.matches(QKeySequence.StandardKey.SelectAll)):
            event.accept()                   # its own, before the Edit menu's
            return True
        return super().event(event)

    def keyPressEvent(self, event) -> None:                     # noqa: N802
        if event.matches(QKeySequence.StandardKey.Copy):
            if self.selected():
                QApplication.clipboard().setText(self.selected())
        elif event.matches(QKeySequence.StandardKey.SelectAll) and self.doc is not None:
            self._picked = QTextCursor(self.doc)
            self._picked.select(QTextCursor.SelectionType.Document)
            self.viewport().update()
        else:
            super().keyPressEvent(event)


def words_on(sheet: Sheet) -> List[str]:
    """The lines drawn, for a test or the harness."""
    return sheet.doc.toPlainText().split("\n") if sheet.doc is not None else []
