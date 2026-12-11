"""A.44 (5 Dec): versions of a passage under the reply, the one picked
changed in the open draft, highlighted until accepted, put back or rewritten.

The made-up project's chapter editor in a stand-in window (never the app);
fake models; the work runs at once unless a test says otherwise."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402

AGE = dp.PLANTED[7]["faulted"]
V = [AGE.replace("I have never felt", "I never felt"),
     AGE.replace(", though I was but a lad of fourteen myself, and", "; I was but a lad myself, "
                 "and"),
     AGE.replace("was little better than a hell upon the seas", "was no better than a hell "
                 "upon the seas")]


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ai import revise_session
    revise_session.forget_stores()
    yield
    revise_session.forget_stores()


class Fake:
    def __init__(self, replies):
        self.replies = list(replies)
        self.prompts = []
        self.model_name = "fake"

    def generate_text(self, prompt, system_prompt="", **k):
        self.prompts.append(prompt)
        return self.replies.pop(0) if self.replies else ""


def three(*texts):
    return "\n\n".join(f"=== VERSION {i + 1} ===\n{t}" for i, t in enumerate(texts))


class Chat:
    def __init__(self):
        from PyQt6.QtWidgets import QTextBrowser
        self.said = []
        self.chat_history = QTextBrowser()

    def add_message(self, who, words, *a, **k):
        self.said.append(words)


class Stand:
    def __init__(self, ce, project):
        self.manuscript_editor = type("M", (), {"current_chapter_editor": ce})()
        self.current_project = project
        self.chat_widget = Chat()
        self.sent = []

    def _handle_chat_message(self, message, mode="general", insert_mode=""):
        from src.ui import passage_chat, passage_hand
        if passage_hand.at_send(self, message, mode):
            return
        if passage_chat.route(self, message, mode):
            return
        self.sent.append(message)


@pytest.fixture
def made(app, tmp_path, monkeypatch):
    from src.ui import passage_chat
    from src.ui.manuscript_editor import ChapterEditor
    p = dp.build(tmp_path, faulted=True)
    ch = p.manuscript.chapters[4]
    ce = ChapterEditor(ch, project=p)
    ce.resize(1200, 800)
    mw = Stand(ce, p)
    llm = Fake([three(*V)])
    monkeypatch.setattr(passage_chat, "_llm", lambda mw, kind: llm)
    monkeypatch.setattr(passage_chat, "_background", lambda mw, fn, done: done(fn()))
    yield mw, ce, ch, p, llm
    from src.ui import passage_hand
    passage_hand.let_go(mw)
    ce.close()
    ce.deleteLater()
    app.processEvents()


def _select(ce, words):
    from PyQt6.QtGui import QTextCursor
    text = ce.editor.toPlainText()
    a = text.index(words)
    c = ce.editor.textCursor()
    c.setPosition(a)
    c.setPosition(a + len(words), QTextCursor.MoveMode.KeepAnchor)
    ce.editor.setTextCursor(c)


def _last_question(mw):
    from src.ui import chat_confirm
    pending = chat_confirm._pending(mw.chat_widget)
    return len(pending) - 1, pending[-1]


def _follow(mw, app, label):
    from src.ui import chat_confirm
    i, q = _last_question(mw)
    k = q["words"].index(label)
    chat_confirm.on_link(mw.chat_widget, f"confirm:{i}:{k}")
    app.processEvents()
    return mw.chat_widget.said[-1]


def _ask(mw, app, ce):
    _select(ce, "I have never felt such pity for any one")
    mw._handle_chat_message("rephrase this", "chapter_focus")
    app.processEvents()


def test_rephrase_this_shows_three_versions_and_changes_nothing(made, app):
    from src.ui import revise_marks
    mw, ce, ch, p, llm = made
    before = ce.editor.toPlainText()
    _ask(mw, app, ce)
    assert mw.sent == [] and len(llm.prompts) == 1
    assert any(s.startswith("Here are three ways to say your selection") for s in mw.chat_widget.said)
    page = mw.chat_widget.chat_history.toHtml()
    assert page.count("Version") >= 3 and "line-through" in page
    _i, q = _last_question(mw)
    assert q["words"] == ["Use 1", "Use 2", "Use 3", "None", "Open in Improve…"]
    assert ce.editor.toPlainText() == before and not revise_marks.shown(ce.editor)


def test_each_version_shows_the_models_reason_and_the_text_has_none(made, app):
    """9 Dec: the chat says why each change was made, as the model's."""
    mw, ce, ch, p, llm = made
    llm.replies = [three(*(f"{v}\nWHY: Reason number {k + 1}, as you asked."
                           for k, v in enumerate(V)))]
    _ask(mw, app, ce)
    page = mw.chat_widget.chat_history.toPlainText()
    assert page.count("The model's reason:") == 3
    assert all(f"Reason number {k}" in page for k in (1, 2, 3))
    before = ce.editor.toPlainText()
    _follow(mw, app, "Use 1")
    assert "WHY" not in ce.editor.toPlainText() and "Reason number" not in ce.editor.toPlainText()
    assert ce.editor.toPlainText() != before


def test_use_2_is_one_undo_step_highlighted_and_undo_takes_it_back(made, app):
    from src.ui import revise_marks
    mw, ce, ch, p, llm = made
    before = ce.editor.toPlainText()
    _ask(mw, app, ce)
    words = _follow(mw, app, "Use 2")
    now = ce.editor.toPlainText()
    assert words.startswith("Changed your selection") and now != before
    assert "I was but a lad myself" in now
    marks = revise_marks.shown(ce.editor)
    assert marks and all(t == revise_marks.NEW for _a, _b, t in marks)
    _i, q = _last_question(mw)
    assert q["words"] == ["Accept", "Put back", "Rewrite…"]
    ce.editor.undo()
    app.processEvents()
    assert ce.editor.toPlainText() == before and not revise_marks.shown(ce.editor)


def test_accept_keeps_the_words_and_clears_the_highlight(made, app):
    from src.ui import revise_marks
    mw, ce, ch, p, llm = made
    _ask(mw, app, ce)
    _follow(mw, app, "Use 1")
    now = ce.editor.toPlainText()
    assert _follow(mw, app, "Accept").startswith("Accepted")
    assert ce.editor.toPlainText() == now and not revise_marks.shown(ce.editor)
    from src.ai import revise_session as rs
    s = rs.for_draft(p, ch.id, ch.active_revision_number)
    assert s.in_place and s.stage == "done"


def test_put_back_restores_the_writers_words_in_one_undo_step(made, app):
    from src.ui import revise_marks
    mw, ce, ch, p, llm = made
    before = ce.editor.toPlainText()
    _ask(mw, app, ce)
    _follow(mw, app, "Use 3")
    changed = ce.editor.toPlainText()
    assert _follow(mw, app, "Put back").startswith("Put back")
    assert ce.editor.toPlainText() == before and not revise_marks.shown(ce.editor)
    ce.editor.undo()
    app.processEvents()
    assert ce.editor.toPlainText() == changed and revise_marks.shown(ce.editor)


class Window:
    def __init__(self, text, start, end, *a, **kw):
        self.span, self.replacement, self.tool = (start, end), "I pitied him.", ""
        Window.focus = kw.get("focus")
        Window.words = text[start:end]

    def exec(self):
        from PyQt6.QtWidgets import QDialog
        return QDialog.DialogCode.Accepted


def test_rewrite_opens_improve_on_the_change_with_the_request_as_focus(made, app):
    from src.ui import passage_changes
    mw, ce, ch, p, llm = made
    _ask(mw, app, ce)
    _follow(mw, app, "Use 1")
    ids = list(mw._passage_job.made) if hasattr(mw, "_passage_job") else None
    ids = ids or _job_ids(mw)
    out = passage_changes.decide(mw, ce.editor, ids, "rewrite", window_factory=Window)
    assert out.startswith("Rewritten") and Window.focus == "rephrase this"
    assert "I pitied him." in ce.editor.toPlainText()


def _job_ids(mw):
    from src.ui import chat_confirm
    _i, q = _last_question(mw)
    assert q["words"] == ["Accept", "Put back", "Rewrite…"]
    m = mw.manuscript_editor.current_chapter_editor._revise_marks[0]
    return [c.id for c in m.changes if c.open]


def _menu_words(ce, at):
    from PyQt6.QtWidgets import QMenu
    from src.ui import passage_changes
    from PyQt6.QtWidgets import QApplication
    from src.ai.passage_critique import py_to_qt_index
    ce.show()                                       # laid out, so a point maps to a place
    QApplication.processEvents()
    text = ce.editor.toPlainText()
    c = ce.editor.textCursor()
    c.setPosition(py_to_qt_index(text, at))
    pos = ce.editor.cursorRect(c).center()
    menu = QMenu(ce.editor)
    menu.addAction("Paste")
    passage_changes.menu_for(ce, menu, pos)
    return [a.text() for a in menu.actions() if a.text()], menu


def test_the_three_on_a_right_click_and_none_away_from_a_highlight(made, app):
    from src.ui import revise_marks
    mw, ce, ch, p, llm = made
    _ask(mw, app, ce)
    _follow(mw, app, "Use 1")
    text = ce.editor.toPlainText()
    on = text.index("I never felt") + 3
    words, menu = _menu_words(ce, on)
    assert words[:3] == ["Accept", "Put back", "Rewrite…"] and words[-1] == "Paste"
    away, _m = _menu_words(ce, text.index("Much rain fell") + 3)
    assert away == ["Paste"]
    menu.actions()[0].trigger()                         # Accept
    app.processEvents()
    assert not revise_marks.shown(ce.editor)


def test_the_write_menu_has_them_on_a_highlight(made, app):
    from src.ui import write_menu
    from src.ai.passage_critique import py_to_qt_index
    mw, ce, ch, p, llm = made
    _ask(mw, app, ce)
    _follow(mw, app, "Use 1")
    ce.show()
    app.processEvents()
    text = ce.editor.toPlainText()
    c = ce.editor.textCursor()
    c.setPosition(py_to_qt_index(text, text.index("I never felt") + 3))
    menu = write_menu.build(ce, ce.editor.cursorRect(c).center())
    assert [a.text() for a in menu.actions()][:3] == ["Accept", "Put back", "Rewrite…"]


def test_a_revision_made_main_has_the_three_too(app, tmp_path):
    from src.ai import revise_changes as rc, revise_session as rs
    from src.ui import revise_review
    from src.ui.manuscript_editor import ChapterEditor
    p = dp.build(tmp_path, faulted=True)
    ch = p.manuscript.chapters[4]
    writer = ch.content
    ai = writer.replace(AGE, V[0])
    ch.content = ai
    st = rs.store_for(p)
    s = st.start(ch)
    s.set_changes(rc.between(writer, ai))
    s.drafts = {"revised": ch.active_revision_number, "was_main": 2}
    s.stage = "review"
    st.save()
    ce = ChapterEditor(ch, project=p)
    try:
        revise_review.attach_editor(ce)
        words, _m = _menu_words(ce, ai.index("I never felt") + 3)
        assert words[:3] == ["Accept", "Put back", "Rewrite…"]
    finally:
        ce.close()
        ce.deleteLater()
        app.processEvents()


def test_typing_in_the_passage_after_the_reply_changes_nothing_and_says_why(made, app):
    from PyQt6.QtGui import QTextCursor
    mw, ce, ch, p, llm = made
    _ask(mw, app, ce)
    text = ce.editor.toPlainText()
    c = QTextCursor(ce.editor.document())
    c.setPosition(text.index("half-witted"))
    c.insertText("poor ")
    typed = ce.editor.toPlainText()
    assert _follow(mw, app, "Use 1") == "That passage has changed since; ask again."
    assert ce.editor.toPlainText() == typed


def test_typing_above_moves_the_passage_and_the_change_still_lands(made, app):
    from PyQt6.QtGui import QTextCursor
    from src.ui import revise_marks
    mw, ce, ch, p, llm = made
    _ask(mw, app, ce)
    c = QTextCursor(ce.editor.document())
    c.setPosition(0)
    c.insertText("A new first line.\n\n")
    assert _follow(mw, app, "Use 1").startswith("Changed")
    now = ce.editor.toPlainText()
    assert now.startswith("A new first line.") and "I never felt" in now
    c.setPosition(0)
    c.insertText("More. ")
    app.processEvents()
    a, b, _t = revise_marks.shown(ce.editor)[0]
    assert "never felt" in now.replace("A new", "More. A new", 1)[a:b] or a > 0


def test_the_chapter_closed_before_the_answer_changes_nothing(made, app):
    from src.ui.manuscript_editor import ChapterEditor
    mw, ce, ch, p, llm = made
    _ask(mw, app, ce)
    other = ChapterEditor(p.manuscript.chapters[3], project=p)
    mw.manuscript_editor.current_chapter_editor = other
    try:
        before = ce.editor.toPlainText()
        assert "no longer open" in _follow(mw, app, "Use 1")
        assert ce.editor.toPlainText() == before
    finally:
        mw.manuscript_editor.current_chapter_editor = ce
        other.close()
        other.deleteLater()
        app.processEvents()


CRITIQUE = """WHAT WORKS
- The pity is plain.

ISSUES
- His age disagrees with his page.

Suggestion 1 (the age left out):
{a}
Why: the page says seventeen.
"""


def test_suggestions_change_nothing_and_try_shows_a_version(made, app, monkeypatch):
    from src.ui import passage_chat, revise_marks
    mw, ce, ch, p, llm = made
    critic = Fake([CRITIQUE.format(a=V[1])] * 4)
    monkeypatch.setattr(passage_chat, "_llm", lambda mw, kind: critic)
    before = ce.editor.toPlainText()
    _select(ce, "I have never felt such pity for any one")
    mw._handle_chat_message("what would you change here?", "chapter_focus")
    app.processEvents()
    said = "\n".join(mw.chat_widget.said)
    assert "What works" in said and "The issues" in said and "the model's reading" in said
    assert ce.editor.toPlainText() == before
    _i, q = _last_question(mw)
    assert q["words"][0] == "Try 1"
    _follow(mw, app, "Try 1")
    _i, q = _last_question(mw)
    assert q["words"][:2] == ["Make the change", "Leave it"]
    assert ce.editor.toPlainText() == before and not revise_marks.shown(ce.editor)
    _follow(mw, app, "Make the change")
    assert "I was but a lad myself" in ce.editor.toPlainText()


def test_this_paragraph_alone_asks_what_to_do(made, app):
    mw, ce, ch, p, llm = made
    c = ce.editor.textCursor()
    c.setPosition(ce.editor.toPlainText().index("I asked him what trade") + 3)
    ce.editor.setTextCursor(c)
    mw._handle_chat_message("this paragraph", "chapter_focus")
    app.processEvents()
    _i, q = _last_question(mw)
    assert q["words"] == ["Rephrase it", "Revise it", "Suggestions"]


def test_the_highlights_survive_save_close_and_open_and_the_file_holds_none(made, app):
    from src.ui import revise_marks, revise_review
    from src.ai import revise_session as rs
    from src.ui.manuscript_editor import ChapterEditor
    mw, ce, ch, p, llm = made
    _ask(mw, app, ce)
    _follow(mw, app, "Use 1")
    ce.save_to_model()
    assert ch.content == ce.editor.toPlainText()
    p.save_project(p.project_path)
    home = Path(p.project_path).parent
    files = [home / r.file_path for r in ch.revisions if r.file_path]
    active = [home / r.file_path for r in ch.revisions
              if r.revision_number == ch.active_revision_number and r.file_path]
    assert active and active[0].read_text(encoding="utf-8") == ce.editor.toPlainText()
    for f in [Path(p.project_path)] + files:
        if f.exists():
            body = f.read_text(encoding="utf-8")
            assert "diff-added" not in body and "<span" not in body
    rs.forget_stores()
    again = ChapterEditor(ch, project=p)
    try:
        revise_review.attach_editor(again)
        assert revise_marks.shown(again.editor)
    finally:
        again.close()
        again.deleteLater()
        app.processEvents()
    data = json.loads((Path(p.project_path).parent / "Shaws.revising.json").read_text())
    s = data["sessions"][-1]
    assert s["in_place"] is True and s["stage"] == "review"


def test_a_project_that_never_used_it_saves_byte_for_byte(made, app):
    mw, ce, ch, p, llm = made
    raw = Path(p.project_path).read_bytes()
    _ask(mw, app, ce)
    _follow(mw, app, "None")
    ce.save_to_model()
    assert not (Path(p.project_path).parent / "Shaws.revising.json").exists()
    assert Path(p.project_path).read_bytes() == raw


def test_an_old_revising_file_reads_and_saves_unchanged(tmp_path):
    from src.ai import revise_session as rs
    from src.data import safe_store
    path = tmp_path / "Old.revising.json"
    old = {"version": 1, "sessions": [{
        "chapter_id": "c1", "chat_id": "x", "stage": "review", "id": "abc", "created": "t",
        "updated": "t", "notes": [], "plan": {}, "approval": {}, "changes": [],
        "notes_hash": "", "landed_hash": "", "drafts": {"revised": 2}, "capture": {}}]}
    safe_store.save(path, old)
    raw = path.read_bytes()
    st = rs.Sessions(str(tmp_path / "Old.writerproj"))
    assert st.sessions[0].in_place is False and st.sessions[0].open
    assert st.save() and path.read_bytes() == raw


def test_with_the_ai_draft_open_a_change_asked_in_the_pane_lands_in_the_pane(app, tmp_path,
                                                                            monkeypatch):
    from PyQt6.QtGui import QTextCursor
    from src.ai import revise_changes as rc, revise_draft, revise_session as rs
    from src.ui import passage_chat, revise_review
    from src.ui.manuscript_editor import ChapterEditor
    p = dp.build(tmp_path, faulted=True)
    ch = p.manuscript.chapters[4]
    writer = ch.content
    ai = writer.replace(dp.PLANTED[1]["faulted"], dp.PLANTED[1]["faulted"].replace(
        "very civilly", "civilly"))
    rev_d = revise_draft.add(ch, ai, tmp_path)
    st = rs.store_for(p)
    s = st.start(ch)
    s.set_changes(rc.between(writer, ai))
    s.drafts = {"revised": rev_d.revision_number}
    s.stage = "review"
    st.save()
    ce = ChapterEditor(ch, project=p)
    mw = Stand(ce, p)
    monkeypatch.setattr(passage_chat, "_llm", lambda mw, kind: Fake([three(*V)]))
    monkeypatch.setattr(passage_chat, "_background", lambda mw, fn, done: done(fn()))
    try:
        rev = revise_review.open_review(ce, s, rev_d.revision_number)
        n_before = len(rev.changes)
        pane = rev.pane
        text = pane.toPlainText()
        a = text.index("I have never felt such pity for any one")
        c = pane.textCursor()
        c.setPosition(a)
        c.setPosition(a + 30, QTextCursor.MoveMode.KeepAnchor)
        pane.setTextCursor(c)
        main_before = ce.editor.toPlainText()
        mw._handle_chat_message("rephrase this", "chapter_focus")
        app.processEvents()
        assert _follow(mw, app, "Use 1").startswith("Changed your selection in the AI draft")
        assert "I never felt" in pane.toPlainText()
        assert ce.editor.toPlainText() == main_before
        assert len(rev.changes) > n_before
    finally:
        from src.ui import passage_hand
        passage_hand.let_go(mw)
        revise_review.closing(ce)
        ce.close()
        ce.deleteLater()
        app.processEvents()


def test_a_running_job_stops_on_stop_and_no_worker_is_left(made, app, monkeypatch):
    from src.ui import passage_chat
    mw, ce, ch, p, llm = made
    monkeypatch.undo()
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    import threading
    gate, entered = threading.Event(), threading.Event()

    class Slow(Fake):
        def generate_text(self, prompt, system_prompt="", **k):
            entered.set()
            gate.wait(5)
            return super().generate_text(prompt, system_prompt, **k)
    slow = Slow([V[0], V[1], V[2]])
    monkeypatch.setattr(passage_chat, "_llm", lambda mw, kind: slow)
    _select(ce, "I have never felt such pity for any one")
    mw._handle_chat_message("make him seventeen, not fourteen", "chapter_focus")
    job = mw._passage_job
    assert job.running and entered.wait(10)          # the first request is with the model
    mw._handle_chat_message("stop", "chapter_focus")
    assert job.stopping and "Stopping" in mw.chat_widget.said[-1]
    gate.set()
    for w in list(getattr(mw, "_draft_workers", [])):
        assert w.wait(10000)
    app.processEvents()
    assert not job.running and len(slow.prompts) == 1
    assert not getattr(mw, "_draft_workers", [])


def test_write_mode_is_never_taken(made, app):
    from src.ui import passage_chat
    mw, ce, ch, p, llm = made
    _select(ce, "I have never felt such pity for any one")
    assert passage_chat.route(mw, "rephrase this", "writer") is False


def test_main_window_has_the_router_after_the_revision_talk():
    src = (Path(__file__).resolve().parents[1] / "src" / "ui" / "main_window.py").read_text()
    assert src.count("passage_chat.route(self, message, mode)") == 1
    assert src.index("revise_chat.route(self, message, mode)") < \
        src.index("passage_chat.route(self, message, mode)")
    menu = (Path(__file__).resolve().parents[1] / "src" / "ui" / "write_menu.py").read_text()
    assert menu.count("passage_changes.menu_for(ce, menu, position)") == 1


def test_no_colour_written_by_hand():
    import re
    for name in ("passage_changes.py", "passage_chat.py"):
        src = (Path(__file__).resolve().parents[1] / "src" / "ui" / name).read_text()
        assert not re.search(r"#[0-9a-fA-F]{6}\b", src), name
