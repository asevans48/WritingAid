"""The preview follows the writer (piece E.7b; docs/publishing/simple_layout.md,
*The preview*).

``Live`` belongs to a Preview tab (``preview_tab``), made when the tab is first
shown:

* **The words.** ``WAIT_MS`` after the last change to the text or the title the
  page is made again, by ``preview_tab.refresh``. While typing goes on, all that
  happens is that a timer starts again; with the tab hidden, not even that
  (showing the tab makes the page).
* **The place.** A page just made, or the cursor come to another paragraph,
  puts the cursor's paragraph in view (``Page.anchors``), moving nothing when it
  is in view already. A writer who has scrolled the preview keeps it where it
  is until the cursor is in another paragraph.

It reads the editor and never touches it. The page is made in one go, between
two of Qt's events, so it cannot come late for a part that has gone: the
timers are the tab's own and go with it. (A 10,000-word part takes about 15 ms,
made, laid out and painted: the figures are in the piece's Outcome.) A long
Two columns is one table, which Qt lays out whole, in over 50 ms: it waits for
``IDLE_MS`` with nothing typed (E.11).
"""

from __future__ import annotations

from typing import Any, Optional

from PyQt6.QtCore import QObject, QTimer

WAIT_MS = 800                    # after the last change (question E (s))
IDLE_MS = 2500                   # the same, for a page that takes long to lay out (``Page.slow``)
CURSOR_MS = 150                  # after the cursor last moved
EDGE = 8                         # px kept clear above and below the paragraph


class Live(QObject):
    def __init__(self, tab: Any):
        super().__init__(tab)
        self.tab = tab
        self.editor = tab.ce.editor
        self.timer = self._timer(WAIT_MS, self._again)
        self.cursor_timer = self._timer(CURSOR_MS, self._moved)
        self._shown: Any = None              # the part and look last placed
        self._block = -1                     # the cursor's paragraph last placed
        self._kept: Optional[int] = None     # scrolled by the writer with the cursor in this one
        self.editor.textChanged.connect(self._typed)
        tab.ce.title_edit.textChanged.connect(self._typed)
        self.editor.cursorPositionChanged.connect(self._cursor)
        tab.sheet.by_hand.connect(self._scrolled)

    def _timer(self, ms: int, work: Any) -> QTimer:
        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.setInterval(ms)
        timer.timeout.connect(work)
        return timer

    # ── In the typing's path: a timer started, nothing more ──────────

    def _typed(self) -> None:
        if self.tab.isVisible():
            page = self.tab.sheet.page
            self.timer.start(IDLE_MS if page is not None and page.slow else WAIT_MS)

    def _cursor(self) -> None:
        if self.tab.isVisible():
            self.cursor_timer.start()

    def stop(self) -> None:
        """The tab is hidden: showing it makes the page."""
        self.timer.stop()
        self.cursor_timer.stop()

    # ── After a pause ────────────────────────────────────────────────

    def _again(self) -> None:
        from src.ui import preview_tab
        preview_tab.refresh(self.tab)

    def _moved(self) -> None:
        try:
            if self.timer.isActive():        # the page is about to be made, and will place it
                return
            if self.editor.textCursor().blockNumber() != self._block:
                self.place()
        except Exception as e:               # never escape a timer
            print(f"[preview] cursor: {e}")

    def _scrolled(self) -> None:
        self._kept = self.editor.textCursor().blockNumber()

    def place(self) -> None:
        """The cursor's paragraph in view, unless the writer chose the place."""
        tab, sheet = self.tab, self.tab.sheet
        if not tab.isVisible() or sheet.page is None:
            return
        cursor = self.editor.textCursor()
        self._block = number = cursor.blockNumber()
        if tab._part != self._shown:         # another look: nothing in it is chosen yet
            self._shown, self._kept = tab._part, None
        if self._kept == number:
            return
        self._kept = None
        anchors = sheet.page.anchors
        if len(anchors) != self.editor.document().blockCount():
            return                           # nothing to go by: where it was
        there = sheet.block_y(anchors[number])
        if there is None:
            return
        top, bottom = there
        room = sheet.viewport().height()
        if bottom - top > room - 4 * EDGE:   # taller than the view: the part the cursor is in
            length = max(1, cursor.block().length())
            top += (bottom - top) * cursor.positionInBlock() / length
            bottom = top + 4 * EDGE
        at = sheet.verticalScrollBar().value()
        if top - EDGE >= at and bottom + EDGE <= at + room:
            return
        sheet.go_to(0 if bottom + EDGE <= room else round(top - room / 3))
