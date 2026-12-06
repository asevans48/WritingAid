"""A.30 (4 Dec): a revision's changes highlighted in the AI's draft, beside the
main draft; accepted, put back, rewritten; made the main draft. No model."""

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    from src.ui.styles import get_modern_style
    a = QApplication.instance() or QApplication([])
    before = a.styleSheet()
    a.setStyleSheet(get_modern_style())
    yield a
    a.setStyleSheet(before)       # 5 Dec: left set, it moved later files' rows (whose_head)


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ai import revise_session
    revise_session.forget_stores()
    yield
    revise_session.forget_stores()


_OPEN = []


@pytest.fixture(autouse=True)
def _close():
    yield
    from PyQt6.QtCore import QThread
    while _OPEN:
        ed = _OPEN.pop()
        for t in ed.findChildren(QThread):
            t.wait(5000)
        ed.close()
        ed.deleteLater()


WRITER = ("He came to the door. The dog barked at him loudly and very fiercely.\n\n"
          "She waited by the fire. The night was cold. He sat down beside her.\n\n"
          "Nothing more was said that night.")
AI = ("He came to the door. The dog barked at him.\n\n"
      "She waited by the fire. He sat down beside her.\n\n"
      "Nothing more was said that night. In the morning the rain had stopped.")


def _setup(tmp_path, app, writer=WRITER, ai=AI):
    """A saved project whose chapter 1 holds ``writer``; the AI's draft (not
    main) holds ``ai``; a session in review with the changes between them."""
    from src.models.project import Chapter, Manuscript, WriterProject
    from src.ai import revise_changes as rc, revise_draft, revise_session as rs
    from src.ui.manuscript_editor import ChapterEditor
    p = WriterProject(name="R", manuscript=Manuscript(title="R"))
    ch = Chapter(id="c1", number=1, title="One", folder_root=p.manuscript.folder_root)
    ch.content = writer
    p.manuscript.chapters.append(ch)
    path = tmp_path / "R.writerproj"
    p.save_project(str(path))
    p = WriterProject.load_project(str(path))
    p.project_path = str(path)
    ch = p.manuscript.chapters[0]
    rev = revise_draft.add(ch, ai, tmp_path)
    st = rs.store_for(p)
    s = st.start(ch)
    s.set_changes(rc.between(writer, ai))
    s.drafts = {"revised": rev.revision_number}
    s.stage = "review"
    st.save()
    ce = ChapterEditor(ch, project=p)
    _OPEN.append(ce)
    return p, ch, ce, s, rev.revision_number


def _open(ce, s, n):
    from src.ui import revise_review
    rev = revise_review.open_review(ce, s, n)
    assert rev is not None and rev.pane is ce._reference_pane
    return rev


def test_the_ai_draft_is_not_main_and_the_main_is_untouched(tmp_path, app):
    p, ch, ce, s, n = _setup(tmp_path, app)
    assert ch.active_revision_number != n
    rev = _open(ce, s, n)
    assert ce.editor.toPlainText() == WRITER
    assert rev.pane.toPlainText() == AI and not rev.pane.isReadOnly()


def test_three_changes_are_highlighted_at_their_spans(tmp_path, app):
    from src.ui import revise_marks
    p, ch, ce, s, n = _setup(tmp_path, app)
    rev = _open(ce, s, n)
    kinds = sorted(c.kind for c in rev.changes)
    assert kinds == ["cut", "insert", "replace"]
    shown = revise_marks.shown(rev.pane)
    assert len(shown) == 3
    text = rev.pane.toPlainText()
    for c in rev.changes:
        sp = rev.marks.span(c)
        assert sp is not None and text[sp[0]:sp[1]] == c.new


def test_typing_above_moves_them_and_typing_inside_tints_one(tmp_path, app):
    from PyQt6.QtGui import QTextCursor
    from src.ui import revise_marks
    p, ch, ce, s, n = _setup(tmp_path, app)
    rev = _open(ce, s, n)
    cur = QTextCursor(rev.pane.document())
    cur.setPosition(0)
    cur.insertText("A new first line.\n\n")
    text = rev.pane.toPlainText()
    for c in rev.changes:
        sp = rev.marks.span(c)
        assert text[sp[0]:sp[1]] == c.new
    rep = next(c for c in rev.changes if c.kind == "replace")
    sp = rev.marks.span(rep)
    cur.setPosition(sp[0] + 5)
    cur.insertText("big ")
    assert rev.marks.typed_in(rep)
    sp = rev.marks.span(rep)
    assert "big " in rev.pane.toPlainText()[sp[0]:sp[1]]
    assert any(t == revise_marks.TYPED for *_x, t in revise_marks.shown(rev.pane))


def test_accept_clears_one_and_changes_no_text(tmp_path, app):
    from src.ui import revise_marks
    p, ch, ce, s, n = _setup(tmp_path, app)
    rev = _open(ce, s, n)
    before = rev.pane.toPlainText()
    first = rev.current()
    assert rev.accept()
    assert rev.pane.toPlainText() == before and first.state == "accepted"
    assert len(revise_marks.shown(rev.pane)) == 2
    from src.ai import revise_session as rs
    again = rs.Sessions(p.project_path).get(s.id)
    assert next(c for c in again.change_list() if c.id == first.id).state == "accepted"


def test_put_back_is_one_undo_step_and_undo_brings_it_back(tmp_path, app):
    p, ch, ce, s, n = _setup(tmp_path, app)
    rev = _open(ce, s, n)
    rep = next(c for c in rev.changes if c.kind == "replace")
    assert rev.put_back(rep)
    assert rep.old in rev.pane.toPlainText() and rep.state == "put_back"
    rev.pane.undo()
    assert rep.new in rev.pane.toPlainText() and rep.state == "pending"
    assert rep.id in rev.marks.cursors


def test_rewrite_puts_in_what_improve_returned(tmp_path, app):
    p, ch, ce, s, n = _setup(tmp_path, app)
    rev = _open(ce, s, n)
    rep = next(c for c in rev.changes if c.kind == "replace")

    class Window:
        def __init__(self, text, start, end, *a, **kw):
            self.span, self.replacement, self.tool = (start, end), "The dog growled.", ""
            Window.focus = kw.get("focus")

        def exec(self):
            from PyQt6.QtWidgets import QDialog
            return QDialog.DialogCode.Accepted

    assert rev.rewrite(rep, window_factory=Window)
    assert "The dog growled." in rev.pane.toPlainText()
    assert rep.state == "accepted" and rep.anchor == "The dog growled."


def test_accept_all_and_put_all_back_are_one_undo_step_each(tmp_path, app):
    p, ch, ce, s, n = _setup(tmp_path, app)
    rev = _open(ce, s, n)
    assert rev.put_all_back() == 3
    assert " ".join(rev.pane.toPlainText().split()) == " ".join(WRITER.split())
    rev.pane.undo()
    assert rev.pane.toPlainText() == AI
    assert len(rev.open_changes()) == 3
    text = rev.pane.toPlainText()
    assert rev.accept_all() == 3 and rev.pane.toPlainText() == text
    assert rev.open_changes() == []


def test_the_saved_files_hold_no_mark_and_the_ai_draft_keeps_its_words(tmp_path, app):
    from PyQt6.QtGui import QTextCursor
    p, ch, ce, s, n = _setup(tmp_path, app)
    rev = _open(ce, s, n)
    cur = QTextCursor(rev.pane.document())
    cur.movePosition(QTextCursor.MoveOperation.End)
    cur.insertText(" The end.")
    ce.save_to_model()
    assert ch.content == ce.editor.toPlainText() == WRITER
    f = tmp_path / next(r.file_path for r in ch.revisions if r.revision_number == n)
    assert f.read_text(encoding="utf-8") == rev.pane.toPlainText()
    assert "<" not in f.read_text(encoding="utf-8")


def test_after_closing_and_opening_pending_marks_come_back(tmp_path, app):
    from src.ui import revise_marks, revise_review
    from src.ai import revise_session as rs
    p, ch, ce, s, n = _setup(tmp_path, app)
    rev = _open(ce, s, n)
    rev.accept(rev.current())
    ce._exit_side_by_side()
    rs.forget_stores()
    ce._enter_side_by_side(n)
    again = ce._revise_review
    assert again is not None and len(revise_marks.shown(again.pane)) == 2


def test_a_change_whose_words_were_deleted_is_listed_as_lost(tmp_path, app):
    from src.ai import revise_draft, revise_session as rs
    p, ch, ce, s, n = _setup(tmp_path, app)
    revise_draft.save(ch, n, AI.replace(" In the morning the rain had stopped.", ""), tmp_path)
    rev = _open(ce, s, n)
    assert len(rev.marks.lost) == 1
    assert "could not be found" in rev.status.text()


def test_the_hide_switch_hides_them(tmp_path, app):
    from src.ui import revise_marks
    p, ch, ce, s, n = _setup(tmp_path, app)
    rev = _open(ce, s, n)
    ce.editor.set_highlights_visible(False)
    assert revise_marks.shown(rev.pane) == []
    ce.editor.set_highlights_visible(True)
    assert len(revise_marks.shown(rev.pane)) == 3


def test_make_it_main_keeps_the_old_draft_and_delete_asks(tmp_path, app):
    p, ch, ce, s, n = _setup(tmp_path, app)
    asked = []
    rev = _open(ce, s, n)
    rev.ask = lambda parent, title, text: asked.append(text) or True
    rev.accept(rev.current())
    old = ch.active_revision_number
    assert rev.make_main()
    assert asked and "2 changes are still highlighted" in asked[0]
    assert ch.active_revision_number == n and ce.editor.toPlainText() == AI
    was = next(r for r in ch.revisions if r.revision_number == old)
    assert was.label.startswith("Main draft before the revision")
    assert (tmp_path / was.file_path).read_text(encoding="utf-8") == WRITER
    # the open changes are drawn in the chapter's editor now
    from src.ui import revise_marks
    assert len(revise_marks.shown(ce.editor)) == 2
    ce.editor.undo()                                    # the switch is one Undo step
    assert ce.editor.toPlainText() == WRITER
    ce.editor.redo()
    asked.clear()
    rev.ask = lambda parent, title, text: asked.append(text) or False
    assert not rev.delete_old()
    assert any(r.revision_number == old for r in ch.revisions)
    rev.ask = lambda parent, title, text: True
    assert rev.delete_old()
    assert not any(r.revision_number == old for r in ch.revisions)
    assert not (tmp_path / was.file_path).exists()


def test_the_main_draft_is_never_deleted():
    from src.models.project import Chapter
    from src.ai import revise_draft
    ch = Chapter(id="c", number=1, title="T", content="Main words.")
    rev = revise_draft.add(ch, "AI words.")
    assert ch.active_revision_number == 1 and rev.revision_number == 2
    assert not revise_draft.delete(ch, 1)
    assert revise_draft.delete(ch, 2)


def test_nothing_uses_set_plain_text():
    for f in ("src/ui/revise_review.py", "src/ui/revise_marks.py", "src/ai/revise_draft.py"):
        src = (Path(__file__).parent.parent / f).read_text(encoding="utf-8")
        assert "setPlainText(" not in src and "setHtml(" not in src


def test_no_colour_written_by_hand():
    for f in ("src/ui/revise_review.py", "src/ui/revise_marks.py"):
        src = (Path(__file__).parent.parent / f).read_text(encoding="utf-8")
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b", src)
        assert "Qt.GlobalColor" not in src


def test_a_project_that_never_revised_saves_byte_for_byte(tmp_path, app):
    p = dp.build(tmp_path)
    raw = Path(p.project_path).read_bytes()
    from src.ui.manuscript_editor import ChapterEditor
    ce = ChapterEditor(p.manuscript.chapters[0], project=p)
    _OPEN.append(ce)
    ce.save_to_model()
    assert getattr(ce, "_revise_marks", None) is None
    assert not (tmp_path / "Shaws.revising.json").exists()
    from src.ai import revise_draft  # noqa: F401
    assert Path(p.project_path).read_bytes() == raw


def test_the_row_fits_at_1024_by_600(tmp_path, app):
    p, ch, ce, s, n = _setup(tmp_path, app)
    ce.resize(1024 - 260, 600 - 120)            # the editor's share of a 1024 × 600 window
    ce.show()
    rev = _open(ce, s, n)
    app.processEvents()
    row = rev.row
    assert row.width() <= ce.width()
    for b in (rev.accept_btn, rev.back_btn, rev.rewrite_btn, rev.next_btn, rev.main_btn):
        b.ensurePolished()
        assert b.isVisible()
        assert b.width() >= b.fontMetrics().horizontalAdvance(b.text()) - 2, b.text()
    assert rev.status.wordWrap()
