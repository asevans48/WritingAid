"""A chapter's page is shown first and checked straight after (SP.5).

Opening a chapter checked every paragraph of it before any of it was shown.
Now the paragraphs at the top, a screenful and a little more, are checked as
it opens, and the rest a few thousandths of a second at a time once the page
is there, the part in view first. Headings, bold and a script's cues are
drawn for the whole chapter at once, so nothing moves on the page later: only
the marks under the words arrive.

In the end the marks are the ones there have always been:

* a paragraph that waits is checked as it would have been when the chapter
  opened, by the same counts and the same place in the text, even if the
  writer has typed somewhere else since;
* whoever reads the flags finishes the check first. They are read through
  ``WritingHighlighter._errors``, which does it, so a reader cannot forget;
  ``get_error_at`` checks the one paragraph it is asked about;
* drawing a mark makes Qt say the text changed. Here it is not passed on, so
  a chapter does not look edited because it was looked at.

When a model has judged the flags the chapter is drawn again the same way
(``redraw``), where it was drawn in one go.

``enhanced_text_editor.py``, ``manuscript_editor.py`` and
``companion_panel.py`` hold call lines only.
"""

from __future__ import annotations

import contextlib
import math
import time
from typing import Any, Callable, Iterator, List, Optional, Tuple

from PyQt6.QtCore import QPoint, QTimer
from PyQt6.QtGui import QSyntaxHighlighter, QTextBlock, QTextCursor

SLICE_S = 0.008                 # as long as one look lasts: well under a frame


def _one_check():
    """The paragraphs checked in one go are one check for the book's spelling
    setting: worked out once, not once a paragraph (SP.20)."""
    from src.utils import spelling_auto
    return spelling_auto.one_check()


class FirstCheck:
    """What is left to check in one editor, and the timer that does it."""

    def __init__(self, editor: Any) -> None:
        self.editor = editor
        self.hl = editor.writing_highlighter
        self.active = False             # paragraphs are waiting
        self.opening = False            # the pass that leaves them waiting is being drawn
        self.at: Optional[int] = None   # where the paragraph being checked was in the text
        self._turn_of = 0               # this pass; a paragraph left by an older one is not waiting
        self._fresh = False
        self._later: List[Callable[[], None]] = []
        self._timer = QTimer(editor)    # goes when the editor does
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._turn)

    # ── which paragraphs wait ────────────────────────────────────────

    def _leave_waiting(self, blocks: Iterator[QTextBlock]) -> None:
        from src.ui.enhanced_text_editor import BlockData
        self._turn_of += 1
        self._fresh = self.hl._full_text_fresh
        self.active = False
        for block in blocks:
            data = block.userData()
            if data is None:
                data = BlockData()
                block.setUserData(data)
            data.waits = (self._turn_of, block.position())
            self.active = True

    def _waits(self, block: QTextBlock) -> Optional[Tuple[int, int]]:
        mark = getattr(block.userData(), "waits", None)
        return mark if mark is not None and mark[0] == self._turn_of else None

    def passes_over(self, block: QTextBlock) -> bool:
        """The highlighter asks before it looks for flags: True to leave this
        paragraph for later. Any other drawing of a paragraph checks it."""
        if not self.active or self._waits(block) is None:
            return False
        if self.opening:
            return True
        block.userData().waits = None
        return False

    def _waiting(self, first: QTextBlock) -> Iterator[QTextBlock]:
        """The paragraphs left: in view (``first`` is at its top), then
        outward from the view."""
        ed = self.editor
        last = ed.cursorForPosition(QPoint(ed.viewport().width(), ed.viewport().height() - 1)).block()
        down = first
        while down.isValid() and down.blockNumber() <= last.blockNumber():
            if self._waits(down) is not None:
                yield down
            down = down.next()
        up = first.previous()
        while up.isValid() or down.isValid():
            for block in (down, up):
                if block.isValid() and self._waits(block) is not None:
                    yield block
            down = down.next() if down.isValid() else down
            up = up.previous() if up.isValid() else up

    # ── checking them ────────────────────────────────────────────────

    def _lay_out(self) -> None:
        """Qt sets a long page a part at a time, when it needs the part. Draw a
        paragraph below what it has set, and it takes the page for finished:
        those in between get no lines and are not seen. So the page is set to
        its end first (this costs next to nothing when it is)."""
        doc = self.hl.document()
        doc.documentLayout().blockBoundingRect(doc.lastBlock())

    def _check(self, block: QTextBlock) -> None:
        hl, mark = self.hl, self._waits(block)
        if mark is None:
            return
        self._lay_out()
        number = block.blockNumber()
        kept = number in hl._kept_errors     # a key typed above empties it (as it always has)
        fresh, hl._full_text_fresh, self.at = hl._full_text_fresh, self._fresh, mark[1]
        block.userData().waits = None        # its turn has come, whatever happens
        said = self.editor.blockSignals(True)
        try:
            hl.rehighlightBlock(block)
        finally:
            self.editor.blockSignals(said)
            hl._full_text_fresh, self.at = fresh, None
        if not kept:
            hl._kept_errors.pop(number, None)

    @contextlib.contextmanager
    def _page_held(self) -> Iterator[QTextBlock]:
        """A mark can make the paragraph it is in a line longer or shorter
        (rarely: the letters beside it are set apart). Above the view, that
        would move the page under the writer's eyes. Gives the top paragraph.

        The line held is the first one that is whole: with only the foot of a
        line in view, that line growing would push down all that is read."""
        ed, down = self.editor, QTextCursor.MoveOperation.Down
        top = ed.cursorForPosition(QPoint(0, 0))     # it can be the line just out of sight
        while ed.cursorRect(top).bottom() < 0 and top.movePosition(down):
            pass
        held = QTextCursor(top)
        while ed.cursorRect(held).top() < 0 and held.movePosition(down):
            pass
        if ed.cursorRect(held).top() >= ed.viewport().height():
            held = top                               # one line taller than the page
        at = ed.cursorRect(held).top()
        yield top.block()
        moved = ed.cursorRect(held).top() - at
        if moved:
            bar = ed.verticalScrollBar()
            bar.setValue(bar.value() + moved)

    def _turn(self) -> None:
        """One slice, or one of the things that were to follow."""
        try:
            if self.active:
                until = time.perf_counter() + SLICE_S
                with _one_check(), self._page_held() as top:
                    for block in self._waiting(top):
                        self._check(block)
                        if time.perf_counter() >= until:
                            break
                    else:
                        self.active = False
                if not self.active:
                    self._done()
            elif self._later:
                self._later.pop(0)()
        except Exception as e:                       # an exception escaping a slot aborts PyQt6
            print(f"[first check] {e}")
        if self.active or self._later:
            self._timer.start(0)

    def _done(self) -> None:
        self.active = False
        self._keep()
        card = getattr(self.editor, "_error_card", None)
        if card is not None and card.isVisible():    # a model passed the flag it shows
            from src.ui.hover_card import still_flagged
            if not still_flagged(card, self.editor):
                card.hide()

    def finish(self) -> None:
        """Check what is left, now."""
        if not self.active or self.at is not None:
            return
        with _one_check(), self._page_held():
            block = self.hl.document().begin()
            while block.isValid():
                self._check(block)
                block = block.next()
        self._done()

    def drop(self) -> None:
        """The whole chapter is about to be drawn: nothing waits."""
        self.active = False

    def begin(self, waiting: Iterator[QTextBlock], opening: bool) -> None:
        self._leave_waiting(waiting)
        if opening:
            self.opening = True
            try:
                with _one_check():
                    QSyntaxHighlighter.rehighlight(self.hl)
            finally:
                self.opening = False
        if self.active:
            self._timer.start(0)
        else:
            self._keep()                             # nothing waits: checked whole already

    def _keep(self) -> None:
        """Every paragraph is checked: the chapter's marks are kept, in a quiet
        turn, while this editor is still there (SP.14)."""
        try:
            from PyQt6 import sip
            from src.utils import kept_marks
            ed, texts, block = self.editor, [], self.hl.document().begin()
            while block.isValid():
                texts.append(block.text())
                block = block.next()
            kept_marks.keep_later(self.hl, texts, alive=lambda: not sip.isdeleted(ed))
        except Exception as e:
            print(f"[kept marks] {e}")

    def later(self, work: Callable[[], None]) -> None:
        self._later.append(work)
        self._timer.start(0)


# ── The call lines ─────────────────────────────────────────────────────

def _after_the_first_screen(editor: Any) -> Iterator[QTextBlock]:
    """The paragraphs below the first screenful. The page has no size yet
    while its chapter is opened, so a screenful is the window's height: more
    than the page will show."""
    from src.ui import page_sheet, theme
    window, letters = editor.window(), editor.fontMetrics()
    width = min(window.width(), page_sheet.MEASURE) if theme.is_nocturne() else window.width()
    across = max(1, width // max(1, letters.averageCharWidth()))
    room = window.height() // max(1, letters.lineSpacing())
    block = editor.document().begin()
    while block.isValid():
        if room <= 0:
            yield block
        room -= max(1, math.ceil(block.length() / across))
        block = block.next()


def _all(editor: Any) -> Iterator[QTextBlock]:
    block = editor.document().begin()
    while block.isValid():
        yield block
        block = block.next()


def _chapter_id(editor: Any) -> str:
    """The id of the chapter whose editor holds ``editor`` ("" when none)."""
    part = editor
    for _ in range(8):
        part = part.parent() if part is not None else None
        if part is None:
            return ""
        chapter = getattr(part, "chapter", None)
        if chapter is not None and getattr(chapter, "id", None):
            return str(chapter.id)
    return ""


def open_chapter(editor: Any) -> None:
    """``EnhancedTextEditor.do_initial_check`` for a chapter just opened: the
    first screenful now, the rest once the page is shown."""
    text, hl = editor.toPlainText(), editor.writing_highlighter
    editor.overuse_detector.update_cache(text)
    hl.update_full_text(text)
    from src.utils import kept_marks                 # SP.14: its marks, if kept and still right
    kept_marks.opening(hl, getattr(hl, "project", None), _chapter_id(editor))
    editor.first_check.begin(_after_the_first_screen(editor), opening=True)
    hl.request_grammar_check()
    editor._last_text_hash = hash(text)
    editor._review_timer.start()


def redraw(editor: Any) -> None:
    """The same flags judged again: every paragraph drawn anew, the part in
    view first. What is there stays until its paragraph's turn."""
    editor.first_check.begin(_all(editor), opening=False)


def finish(highlighter: Any) -> None:
    """Every reader of the flags: nothing is left to check after this."""
    if highlighter.first_check is not None:
        highlighter.first_check.finish()


def waits(editor: Any) -> bool:
    """Something is left to do for this page (SP.6: the index comes after it)."""
    check = getattr(editor, "first_check", None)
    return check is not None and (check.active or bool(check._later))


def paragraph(highlighter: Any, number: int) -> None:
    """A reader of one paragraph's flags."""
    check = highlighter.first_check
    if check is not None and check.active:
        block = highlighter.document().findBlockByNumber(number)
        if block.isValid():
            check._check(block)


def passes_over(highlighter: Any, block: QTextBlock) -> bool:
    check = highlighter.first_check
    return check is not None and check.passes_over(block)


def place(highlighter: Any, block: QTextBlock) -> int:
    """Where the paragraph is in the text the repeats were counted in."""
    check = highlighter.first_check
    return block.position() if check is None or check.at is None else check.at


# ── The Companion's first look ─────────────────────────────────────────

class _Look:
    def __init__(self, panel: Any, look: Callable[[], None]) -> None:
        self.panel, self.look = panel, look

    def __call__(self) -> None:
        if self.panel.look_waiting is self:          # else done, or another took its place
            self.panel.look_waiting = None
            self.look()


def look_later(panel: Any, editor: Any, look: Callable[[], None]) -> None:
    """``look`` fills a list in ``panel`` once the chapter is shown and
    checked; ``look_now`` is called by whoever needs the list before."""
    panel.look_waiting = waiting = _Look(panel, look)
    editor.first_check.later(waiting)


def look_now(panel: Any) -> None:
    if panel.look_waiting is not None:
        panel.look_waiting()
