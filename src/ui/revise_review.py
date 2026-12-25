"""Going through a revision's changes, one at a time (A.30, 4 Dec).

The writer, 4 Dec: "readers would go to each highlighted change and
accept one at a time. the revised text goes into the new draft from the
AI highlighted. unchanged text is not highlighted. the finished draft can
be made the main draft through the tool. we save the old draft once it is
no longer main and allow the user to delete it through the tool".

So the AI's draft is a draft of its own (``revise_draft``), not the main
one, and it is reviewed where the editor already shows a draft that is
not main: the side-by-side view (``ChapterEditor._enter_side_by_side``),
the main draft on one side, untouched, and the AI's draft on the other,
editable, with every change highlighted (``revise_marks``). No new
screen; the Write screen's counts are what they were, since the view is
only there when asked for.

Under the AI draft's heading, one row:

    Change 2 of 9 · was: “I sat by the fire …”   Accept  Put back  Rewrite…  Next
                                                  More ▾  Make it the main draft

* **Accept** clears the highlight; the words stay. No text changes.
* **Put back** puts the writer's words back, one Undo step; Undo brings
  the change back, highlighted.
* **Rewrite…** opens the Improve window on the change with its note as
  the focus; what the writer accepts there replaces it. Typing in a
  highlight is rewriting too: it turns violet and stays until accepted.
* **More ▾**: **Accept all**, **Put all back** (one Undo step each),
  **Delete the old draft…** (after the AI's draft is main; asks first).
* **Make it the main draft**: says first how many changes are still
  highlighted; the draft that was main is kept, named for what it is.

The text in the editor is the truth; the session follows it. The pane's
words are written to the AI draft's own file when the chapter is saved,
when an action is taken and when the view closes.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QMenu, QMessageBox,
                             QPushButton, QSizePolicy, QVBoxLayout, QWidget)

from src.ai import revise_changes as rc, revise_draft, revise_session as rs
from src.ui import revise_marks

ROW_NAME = "revise_review_row"


def _project_dir(ce: Any) -> Optional[Path]:
    try:
        return ce._get_project_dir()
    except Exception:                                       # noqa: BLE001
        return None


def _ask(parent: Any, title: str, text: str) -> bool:
    """Yes or no, guarded for a test that dropped the QApplication."""
    if QApplication.instance() is None:
        return False
    from PyQt6 import sip
    if parent is not None and sip.isdeleted(parent):
        return False
    return QMessageBox.question(parent, title, text,
                                QMessageBox.StandardButton.Yes |
                                QMessageBox.StandardButton.Cancel) == QMessageBox.StandardButton.Yes


class Review:
    """One chapter's AI draft, open beside the main draft."""

    def __init__(self, ce: Any, session: rs.Session, store: Optional[rs.Sessions],
                 number: int, *, ask: Callable[[Any, str, str], bool] = _ask):
        self.ce, self.session, self.store, self.number = ce, session, store, number
        self.ask = ask
        self.changes: List[rc.Change] = session.change_list()
        self.marks: Optional[revise_marks.Marks] = None
        self.pane = None
        self.row: Optional[QWidget] = None
        self.status: Optional[QLabel] = None
        self.index = 0
        self.old_main = int((session.drafts or {}).get("was_main") or 0)
        self.said_lost = False

    # ── Opening ──────────────────────────────────────────────────────

    def open(self) -> bool:
        ce = self.ce
        if getattr(ce, "_reference_revision", None) != self.number or \
                not getattr(ce, "_reference_pane", None):
            ce._enter_side_by_side(self.number)          # dress() runs from its call line
            return getattr(ce, "_revise_review", None) is self
        return self.dress()

    def dress(self) -> bool:
        """The side-by-side's older pane made the AI draft's review."""
        ce = self.ce
        pane = getattr(ce, "_reference_pane", None)
        if pane is None:
            return False
        self.pane = pane
        ce._revise_review = self
        pane.setReadOnly(False)
        btn = getattr(ce, "_ref_edit_btn", None)
        if btn is not None:
            btn.setVisible(False)                        # editable from the start
        wc = getattr(ce, "_ref_wc_label", None)
        if wc is not None:
            wc.setText("The AI's draft: change it freely. The main draft is untouched.")
        self._heading()
        self._build_row()
        self.marks = revise_marks.Marks(pane, self.changes, on_change=self._typed)
        if self.marks.lost and not self.said_lost:
            self.said_lost = True
        self.show(self._next_open(0))
        return True

    def _heading(self) -> None:
        layout = self.pane.parentWidget().layout() if self.pane.parentWidget() else None
        if layout is None or layout.count() == 0:
            return
        head = layout.itemAt(0).layout()
        lab = head.itemAt(0).widget() if head is not None and head.count() else None
        if isinstance(lab, QLabel):
            lab.setText(f"The AI's draft (#{self.number}): its changes highlighted")
            lab.setToolTip("The revision from the critique. The main draft is on the "
                           "other side, untouched, until you make this one the main draft.")

    def _button(self, words: str, tip: str, slot) -> QPushButton:
        from src.ui.ui_kit import plain
        b = QPushButton(words)
        plain(b, 11, "3px 8px")
        b.setToolTip(tip)
        b.clicked.connect(slot)
        return b

    def _build_row(self) -> None:
        layout = self.pane.parentWidget().layout()
        if self.row is not None:
            return
        row = QWidget()
        row.setObjectName(ROW_NAME)
        v = QVBoxLayout(row)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)
        self.status = QLabel("")
        self.status.setWordWrap(True)
        self.status.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        from src.ui.ui_kit import text_style
        self.status.setStyleSheet(text_style("ink_soft", 11, extra="padding: 2px 4px;"))
        v.addWidget(self.status)
        h = QHBoxLayout()
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(4)
        self.accept_btn = self._button("Accept", "Accept: keep the new words; the highlight "
                                       "goes.", lambda: self.accept())
        self.back_btn = self._button("Put back", "Put back: your words return in place of "
                                     "this change (Undo brings it back).",
                                     lambda: self.put_back())
        self.rewrite_btn = self._button("Rewrite…", "Rewrite: open Improve on this change, "
                                        "with its note as the focus. Typing in it works too.",
                                        lambda: self.rewrite())
        self.next_btn = self._button("Next", "Next: the next highlighted change.",
                                     lambda: self.show(self._next_open(self.index + 1)))
        more = self._button("More ▾", "More: accept all, put all back, delete the old "
                            "draft.", lambda: None)
        menu = QMenu(more)
        menu.addAction("Accept all", lambda: self.accept_all())
        menu.addAction("Put all back", lambda: self.put_all_back())
        self.delete_act = menu.addAction("Delete the old draft…", lambda: self.delete_old())
        self.delete_act.setEnabled(bool(self.old_main))
        more.setMenu(menu)
        self.main_btn = self._button("Make it the main draft",
                                     "Make it the main draft: this draft becomes the "
                                     "chapter's; the main draft now is kept as a draft.",
                                     lambda: self.make_main())
        for b in (self.accept_btn, self.back_btn, self.rewrite_btn, self.next_btn):
            h.addWidget(b)
        h.addStretch(1)
        h.addWidget(more)
        h.addWidget(self.main_btn)
        v.addLayout(h)
        layout.insertWidget(1, row)
        self.row = row

    # ── Moving through ────────────────────────────────────────────────

    def open_changes(self) -> List[rc.Change]:
        if self.marks is None:
            return [c for c in self.changes if c.open]
        placed = [c for c, _s, _e in self.marks.live_spans() if c.open]
        return placed

    def _next_open(self, start: int) -> int:
        n = len(self.open_changes())
        return 0 if n == 0 else start % n

    def current(self) -> Optional[rc.Change]:
        live = self.open_changes()
        if not live:
            return None
        return live[min(self.index, len(live) - 1)]

    def show(self, index: int = 0) -> None:
        live = self.open_changes()
        self.index = index if live else 0
        ch = self.current()
        if self.marks is not None:
            self.marks.current = ch.id if ch else ""
            self.marks.paint()
        for b in (getattr(self, n, None) for n in ("accept_btn", "back_btn", "rewrite_btn",
                                                   "next_btn")):
            if b is not None:
                b.setEnabled(ch is not None)
        if self.status is None:
            return
        lost = len(self.marks.lost) if self.marks else 0
        tail = f" {lost} could not be found: their words were changed." if lost else ""
        if ch is None:
            self.status.setText("No changes left to decide." + tail +
                                (" Make it the main draft when you are ready."
                                 if not self.old_main else ""))
            return
        was = " ".join(ch.old.split())
        was = (was[:90] + "…") if len(was) > 90 else was
        what = ("Cut" if ch.kind == "cut" else "Added" if ch.kind == "insert" else "Changed")
        self.status.setText(f"Change {self.index + 1} of {len(live)}. {what}"
                            + (f"; it was: “{was}”" if was else "") + "." + tail)
        sp = self.marks.span(ch) if self.marks else None
        if sp is not None and self.pane is not None:
            c = self.marks.cursors[ch.id]
            view = QTextCursor(c)
            view.setPosition(c.selectionStart())
            self.pane.setTextCursor(view)
            self.pane.ensureCursorVisible()

    # ── The writer's choices ─────────────────────────────────────────

    def accept(self, ch: Optional[rc.Change] = None) -> bool:
        ch = ch or self.current()
        if ch is None:
            return False
        if self.marks is not None and self.marks.typed_in(ch):
            rc.rewritten(ch, ch.anchor)
        how = "rewritten" if ch.state == "rewritten" else "accepted"
        rc.accept(ch)
        self._settle(ch, how)
        if self.marks is not None:
            self.marks.drop(ch)
        self.save()
        self.show(self._next_open(self.index))
        return True

    def put_back(self, ch: Optional[rc.Change] = None) -> bool:
        ch = ch or self.current()
        if ch is None or self.marks is None:
            return False
        c = self.marks.cursors.get(ch.id)
        if c is None:
            return False
        s = QTextCursor(c)
        start_qt = s.selectionStart()
        self.marks._busy = True
        try:
            s.beginEditBlock()
            s.insertText(ch.old)
            s.endEditBlock()
        finally:
            self.marks._busy = False
        from src.ai.passage_critique import qt_to_py_index
        text = self.pane.toPlainText()
        ch.state = "put_back"
        ch.at = qt_to_py_index(text, start_qt)           # where the old words are now
        self._settle(ch, "put_back")
        self.marks.drop(ch)
        self.marks.settle()
        self.save()
        self.show(self._next_open(self.index))
        return True

    def _settle(self, ch: rc.Change, how: str) -> None:
        """A.36: the decided change kept as training data (collection on)."""
        try:
            from src.ai import revise_capture
            revise_capture.settle(getattr(self.ce, "project", None), self.session, ch, how)
        except Exception as e:                              # noqa: BLE001
            print(f"[revise review] capture: {e}")

    def _typed(self) -> None:
        if self.status is not None:
            self.show(min(self.index, max(0, len(self.open_changes()) - 1)))

    def rewrite(self, ch: Optional[rc.Change] = None, *, window_factory=None) -> bool:
        """The Improve window on the change, the note as its focus."""
        ch = ch or self.current()
        if ch is None or self.marks is None:
            return False
        sp = self.marks.span(ch)
        if sp is None:
            return False
        from src.ui import improve
        notes = {n.id: n for n in self.session.note_list()}
        focus = "; ".join(notes[i].fix or notes[i].problem for i in ch.notes if i in notes)
        host = _PaneHost(self)
        text = self.pane.toPlainText()
        tail = len(text) - sp[1]                       # the text after it, unchanged
        ok = improve.open(host, "suggestions", text, sp[0], sp[1], focus=focus,
                          window_factory=window_factory, chapter=self.ce.chapter)
        if ok:
            now = self.pane.toPlainText()               # the words put in replace the span
            self.marks.cursors[ch.id] = self.marks._cursor(sp[0], max(sp[0], len(now) - tail))
            self.marks.settle()
            rc.rewritten(ch, ch.anchor)
            self.accept(ch)
        return ok

    def accept_all(self) -> int:
        n = 0
        for ch in list(self.open_changes()):
            self.accept(ch)
            n += 1
        return n

    def put_all_back(self) -> int:
        """Every open change put back in one Undo step, from the end of the
        text backwards so one does not move another."""
        if self.marks is None:
            return 0
        from src.ai.passage_critique import qt_to_py_index
        spans = sorted(((self.marks.cursors[c.id].selectionStart(),
                         self.marks.cursors[c.id].selectionEnd(), c)
                        for c in self.open_changes()), key=lambda x: x[0])
        if not spans:
            return 0
        self.marks._busy = True
        try:
            edit = QTextCursor(self.pane.document())
            edit.beginEditBlock()
            for qs, qe, ch in reversed(spans):
                edit.setPosition(qs)
                edit.setPosition(qe, QTextCursor.MoveMode.KeepAnchor)
                edit.insertText(ch.old)
            edit.endEditBlock()
        finally:
            self.marks._busy = False
        text = self.pane.toPlainText()
        shift = 0
        for qs, qe, ch in spans:                     # where each one's old words are now
            ch.state = "put_back"
            ch.at = qt_to_py_index(text, qs + shift)
            self._settle(ch, "put_back")
            shift += len(ch.old.encode("utf-16-le")) // 2 - (qe - qs)
            self.marks.drop(ch)
        self.marks.settle()
        self.save()
        self.show(0)
        return len(spans)

    # ── The drafts ────────────────────────────────────────────────────

    def save(self) -> None:
        """The AI draft's words to its file; the changes to the session."""
        if self.marks is not None:
            self.marks.settle()
        ch = getattr(self.ce, "chapter", None)
        if ch is not None and self.pane is not None and self.number != ch.active_revision_number:
            revise_draft.save(ch, self.number, self.pane.toPlainText(), _project_dir(self.ce))
        self.session.set_changes(self.changes)
        left = len([c for c in self.changes if c.open])
        if self.session.stage in ("revising", "review") or self.session.stage == "done":
            self.session.stage = "review" if left else "done"
        if self.store is not None:
            self.store.save()

    def make_main(self) -> bool:
        ce = self.ce
        left = len(self.open_changes())
        if left and not self.ask(ce, "Make it the main draft",
                                 f"{left} change{'s are' if left != 1 else ' is'} still "
                                 "highlighted. Make this the main draft anyway? They stay "
                                 "highlighted in the chapter until you decide them."):
            return False
        self.save()
        project_dir = _project_dir(ce)
        main_text = ce.editor.toPlainText()
        ai_text = self.pane.toPlainText()
        old = revise_draft.make_main(ce.chapter, self.number, main_text, project_dir)
        if not old:
            return False
        self.old_main = old
        self.session.drafts = dict(self.session.drafts or {}, was_main=old)
        if self.marks is not None:
            self.marks.release()
        close = getattr(ce, "_exit_side_by_side", None)
        ce._revise_review = None
        if close is not None:
            close()
        # the AI's draft into the chapter's editor in one edit (never setPlainText)
        cur = QTextCursor(ce.editor.document())
        cur.beginEditBlock()
        cur.select(QTextCursor.SelectionType.Document)
        cur.insertText(ai_text)
        cur.endEditBlock()
        ce.chapter.content = ai_text
        self.session.set_changes(self.changes)
        if self.store is not None:
            self.store.save()
        attach_editor(ce)
        try:
            ce.content_changed.emit()
        except Exception:                                   # noqa: BLE001
            pass
        return True

    def delete_old(self) -> bool:
        ce = self.ce
        if not self.old_main:
            return False
        if not self.ask(ce, "Delete the old draft",
                        f"Delete version #{self.old_main}, the main draft before the revision? "
                        "This cannot be undone."):
            return False
        ok = revise_draft.delete(ce.chapter, self.old_main, _project_dir(ce))
        if ok:
            self.session.drafts = dict(self.session.drafts or {}, was_main=0, deleted=self.old_main)
            self.old_main = 0
            if self.store is not None:
                self.store.save()
            try:
                ce.content_changed.emit()
            except Exception:                               # noqa: BLE001
                pass
        return ok

    def close(self) -> None:
        if self.pane is not None:
            try:
                self.save()
            except RuntimeError:
                pass
        if self.marks is not None:
            self.marks.release()
        self.marks = None


class _PaneHost:
    """What ``improve.open`` needs of its host, for the AI draft's pane:
    its ``_apply_to_draft`` branch checks the text did not change, puts the
    accepted words in through a cursor and calls ``_set_dirty``."""

    def __init__(self, review: Review):
        self.review = review
        self.editor = review.pane
        self.project = getattr(review.ce, "project", None)
        self.chapter = getattr(review.ce, "chapter", None)

    def window(self):
        return self.review.ce.window()

    def _set_dirty(self, _on: bool = True) -> None:
        self.review.save()


# ── Call lines ────────────────────────────────────────────────────────

def _store(ce: Any) -> Optional[rs.Sessions]:
    return rs.store_for(getattr(ce, "project", None))


def dress(ce: Any, number: int) -> Optional[Review]:
    """The call line at the end of ``_enter_side_by_side``: when the draft
    shown is a revision's AI draft, it becomes its review."""
    try:
        chapter = getattr(ce, "chapter", None)
        project = getattr(ce, "project", None)
        if chapter is None or project is None:
            return None
        s = rs.for_draft(project, chapter.id, number)
        if s is None:
            return None
        rev = getattr(ce, "_revise_review", None)
        if rev is None or rev.number != number or rev.session is not s:
            rev = Review(ce, s, _store(ce), number)
        rev.dress()
        return rev
    except Exception as e:                                  # noqa: BLE001
        print(f"[revise review] {e}")
        return None


def open_review(ce: Any, session: rs.Session, number: int) -> Optional[Review]:
    rev = Review(ce, session, _store(ce), number)
    ce._revise_review = rev
    ce._enter_side_by_side(number)
    return getattr(ce, "_revise_review", None)


def closing(ce: Any) -> None:
    """The call line at the start of ``_exit_side_by_side``."""
    rev = getattr(ce, "_revise_review", None)
    if rev is not None:
        try:
            rev.close()
        except Exception as e:                              # noqa: BLE001
            print(f"[revise review] {e}")
        ce._revise_review = None


def settle(ce: Any) -> None:
    """The call line in ``save_to_model``: the AI draft's words to its file,
    and the main editor's open changes to the session."""
    rev = getattr(ce, "_revise_review", None)
    if rev is not None and rev.pane is not None:
        try:
            rev.save()
        except Exception as e:                              # noqa: BLE001
            print(f"[revise review] {e}")
    m = getattr(ce, "_revise_marks", None)
    if m is not None:
        try:
            m[0].settle()
            m[1].set_changes(m[0].changes)
            st = _store(ce)
            if st is not None:
                st.save()
        except Exception as e:                              # noqa: BLE001
            print(f"[revise review] {e}")


def attach_editor(ce: Any) -> Optional[revise_marks.Marks]:
    """The call line at chapter load: a revision made main with changes still
    open shows them in the chapter's editor."""
    old = getattr(ce, "_revise_marks", None)
    if old is not None:
        try:
            old[0].release()
        except Exception:                                   # noqa: BLE001
            pass
    ce._revise_marks = None
    try:
        chapter, project = getattr(ce, "chapter", None), getattr(ce, "project", None)
        if chapter is None or project is None or not getattr(project, "project_path", ""):
            return None
        s = rs.for_draft(project, chapter.id, chapter.active_revision_number)
        if s is None:
            return None
        changes = s.change_list()
        if not any(c.open for c in changes):
            return None
        marks = revise_marks.Marks(ce.editor, changes)
        ce._revise_marks = (marks, s)
        return marks
    except Exception as e:                                  # noqa: BLE001
        print(f"[revise marks] {e}")
        return None
