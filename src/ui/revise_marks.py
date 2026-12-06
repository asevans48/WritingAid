"""A revision's changes, highlighted over the text (A.30, 4 Dec).

Drawn, never written: each open change holds a ``QTextCursor`` over its
words, which Qt moves as the writer types, and is painted as an extra
selection (tagged with ``_MINE`` so other painters' selections are kept,
as ``listen_mark`` does). The text itself never holds a mark, so the
chapter's file never does either.

* the revision's new words: ``diff-added`` behind them;
* a cut (no new words): a ``warning_border`` underline on the join;
* words the writer has typed into: ``violet_tint`` (theirs now, still to
  be accepted).

Colours are the page's (``theme.paper``): the page is white in both
themes. :class:`Marks` works on any ``QTextEdit``: the side-by-side pane
where the AI's draft is reviewed, or the chapter's editor once that draft
is the main one with changes still open.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Tuple

from PyQt6.QtGui import QColor, QTextCharFormat, QTextCursor, QTextFormat
from PyQt6.QtWidgets import QTextEdit

from src.ai import revise_changes as rc
from src.ui import theme as _theme

_MINE = int(QTextFormat.Property.UserProperty) + 73     # tags our extra selections
NEW = "diff-added"
TYPED = "violet_tint"
CUT = "warning_border"
CURRENT = "warning_border"


def _plain(cursor: QTextCursor) -> str:
    return cursor.selectedText().replace(" ", "\n").replace(" ", "\n")


class Marks:
    """The open changes of one text, drawn over it."""

    def __init__(self, edit: QTextEdit, changes: List[rc.Change],
                 on_change: Optional[Callable[[], None]] = None):
        self.edit = edit
        self.changes = changes
        self.cursors: Dict[str, QTextCursor] = {}
        self.lost: List[rc.Change] = []
        self.current: str = ""
        self.visible = True
        self.on_change = on_change
        self._busy = False
        self.attach()
        edit.textChanged.connect(self._changed)

    # ── Placing ───────────────────────────────────────────────────────

    def _cursor(self, start: int, end: int) -> QTextCursor:
        from src.ai.passage_critique import py_to_qt_index
        text = self.edit.toPlainText()
        c = QTextCursor(self.edit.document())
        c.setPosition(py_to_qt_index(text, start))
        if end > start:
            c.setPosition(py_to_qt_index(text, end), QTextCursor.MoveMode.KeepAnchor)
        return c

    def attach(self) -> None:
        """A cursor for each open change found in the text; the rest are
        listed as lost (said once by the caller, never guessed)."""
        text = self.edit.toPlainText()
        self.cursors, self.lost = {}, []
        for ch in self.changes:
            if not ch.open:
                continue
            hit = rc.find(ch, text)
            if hit is None:
                self.lost.append(ch)
                continue
            rc.track(ch, text)
            self.cursors[ch.id] = self._cursor(*hit)
        self.paint()

    def place(self, ch: rc.Change) -> bool:
        """(Again) a cursor for ``ch``: after Undo brought it back."""
        text = self.edit.toPlainText()
        hit = rc.find(ch, text)
        if hit is None:
            return False
        rc.track(ch, text)
        self.cursors[ch.id] = self._cursor(*hit)
        return True

    def drop(self, ch: rc.Change) -> None:
        self.cursors.pop(ch.id, None)
        if self.current == ch.id:
            self.current = ""
        self.paint()

    def span(self, ch: rc.Change) -> Optional[Tuple[int, int]]:
        """(start, end) in Python indices of the text as it is now."""
        c = self.cursors.get(ch.id)
        if c is None:
            return None
        from src.ai.passage_critique import qt_to_py_index
        text = self.edit.toPlainText()
        return qt_to_py_index(text, c.selectionStart()), qt_to_py_index(text, c.selectionEnd())

    def live_spans(self) -> List[Tuple[rc.Change, int, int]]:
        out = []
        for ch in self.changes:
            sp = self.span(ch)
            if sp is not None:
                out.append((ch, sp[0], sp[1]))
        return sorted(out, key=lambda x: x[1])

    def at(self, qt_pos: int) -> Optional[rc.Change]:
        for ch in self.changes:
            c = self.cursors.get(ch.id)
            if c is not None and c.selectionStart() <= qt_pos <= max(c.selectionEnd(),
                                                                     c.selectionStart() + 1):
                return ch
        return None

    # ── Following the text ────────────────────────────────────────────

    def typed_in(self, ch: rc.Change) -> bool:
        c = self.cursors.get(ch.id)
        return c is not None and bool(ch.new) and _plain(c) != ch.new

    def settle(self) -> None:
        """Each change takes its words as they stand (its anchor and place)."""
        text = self.edit.toPlainText()
        for ch in self.changes:
            sp = self.span(ch)
            if sp is None:
                continue
            s, e = sp
            ch.at, ch.anchor = s, text[s:e]
            ch.before, ch.after = text[max(0, s - rc.CONTEXT):s], text[e:e + rc.CONTEXT]

    @staticmethod
    def _back_again(ch: rc.Change, text: str) -> Optional[int]:
        """Where a put-back change's new words are again (Undo), with the
        text before them as it was; None while the writer's words stand."""
        if text[ch.at:ch.at + len(ch.old)] == ch.old and ch.old:
            return None
        lead = ch.before[-12:]
        for m in __import__("re").finditer(__import__("re").escape(ch.new), text):
            if not lead or text[:m.start()].endswith(lead):
                return m.start()
        return None

    @staticmethod
    def _join_again(ch: rc.Change, text: str) -> Optional[int]:
        """Where a put-back cut's join is again (Undo): the text before it
        and after it meet with the writer's words gone from between."""
        import re as _re
        lead, tail = ch.before[-12:], ch.after[:12]
        if not ch.old or not (lead or tail):
            return None
        hits = [m.start() + len(lead) for m in _re.finditer(_re.escape(lead + tail), text)]
        if not hits:
            return None
        return min(hits, key=lambda h: abs(h - ch.at))

    def _changed(self) -> None:
        if self._busy:
            return
        self._busy = True
        try:
            text = self.edit.toPlainText()
            # a change put back, then brought back by Undo, is open again
            for ch in self.changes:
                if ch.state != "put_back" or ch.id in self.cursors:
                    continue
                if not ch.new:                           # a cut: the join is back
                    at = self._join_again(ch, text)
                    if at is not None:
                        ch.state = "pending"
                        ch.at = at
                        self.cursors[ch.id] = self._cursor(at, at)
                    continue
                at = self._back_again(ch, text)
                if at is not None:
                    ch.state = "pending"
                    self.cursors[ch.id] = self._cursor(at, at + len(ch.new))
            self.settle()
            self.paint()
            if self.on_change is not None:
                self.on_change()
        finally:
            self._busy = False

    # ── Drawing ───────────────────────────────────────────────────────

    def _selection(self, cursor: QTextCursor, token: str, underline: bool = False,
                   current: bool = False) -> QTextEdit.ExtraSelection:
        sel = QTextEdit.ExtraSelection()
        sel.cursor = cursor
        fmt = QTextCharFormat()
        if underline:
            fmt.setUnderlineStyle(QTextCharFormat.UnderlineStyle.SingleUnderline)
            fmt.setUnderlineColor(QColor(_theme.paper(token)))
        else:
            fmt.setBackground(QColor(_theme.paper(token)))
        if current:
            fmt.setUnderlineStyle(QTextCharFormat.UnderlineStyle.SingleUnderline)
            fmt.setUnderlineColor(QColor(_theme.paper("warning_ink")))
        fmt.setProperty(_MINE, True)
        sel.format = fmt
        return sel

    def selections(self) -> List[QTextEdit.ExtraSelection]:
        mine = []
        if not self.visible:
            return mine
        for ch in self.changes:
            c = self.cursors.get(ch.id)
            if c is None or not ch.open:
                continue
            cur = ch.id == self.current
            if c.hasSelection():
                token = TYPED if self.typed_in(ch) else NEW
                mine.append(self._selection(QTextCursor(c), token, current=cur))
            else:                                    # a cut: the join, one character
                j = QTextCursor(c)
                if j.position() > 0:
                    j.setPosition(c.position() - 1)
                    j.setPosition(c.position(), QTextCursor.MoveMode.KeepAnchor)
                else:
                    j.movePosition(QTextCursor.MoveOperation.NextCharacter,
                                   QTextCursor.MoveMode.KeepAnchor)
                mine.append(self._selection(j, CUT, underline=True, current=cur))
        return mine

    def paint(self) -> None:
        try:
            others = [s for s in self.edit.extraSelections() if not s.format.property(_MINE)]
            self.edit.setExtraSelections(others + self.selections())
        except RuntimeError:
            pass

    def set_visible(self, on: bool) -> None:
        self.visible = bool(on)
        self.paint()

    def release(self) -> None:
        try:
            self.edit.textChanged.disconnect(self._changed)
        except (TypeError, RuntimeError):
            pass
        self.visible = False
        self.paint()


def shown(edit: Any) -> List[Tuple[int, int, str]]:
    """What is drawn on ``edit`` now: (start, end, colour token) in Qt
    positions. For tests and the harness."""
    out = []
    try:
        sels = edit.extraSelections()
    except RuntimeError:
        return out
    for s in sels:
        if not s.format.property(_MINE):
            continue
        token = next((t for t in (NEW, TYPED, CUT) if
                      s.format.background().color().name() == QColor(_theme.paper(t)).name()
                      or (s.format.underlineStyle() != QTextCharFormat.UnderlineStyle.NoUnderline
                          and t == CUT and not s.format.background().style())), "")
        out.append((s.cursor.selectionStart(), s.cursor.selectionEnd(), token))
    return out


def visible_on(edit: Any, on: bool) -> None:
    """The highlighter's hide switch hides a revision's marks too."""
    ce = edit
    for _ in range(6):                       # the chapter editor holding this text
        if ce is None or hasattr(ce, "_revise_marks"):
            break
        ce = ce.parent() if hasattr(ce, "parent") else None
    m = getattr(ce, "_revise_marks", None) if ce is not None else None
    if m:
        m[0].set_visible(on)
    rev = getattr(ce, "_revise_review", None) if ce is not None else None
    if rev is not None and rev.marks is not None:
        rev.marks.set_visible(on)
