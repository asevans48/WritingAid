"""A.45 (5 Dec): the model's tools for a passage: passage_in_hand,
find_passage, and propose_change landing in the open draft. Fake models
only; the made-up project's chapter editor in a stand-in window."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402

from src.ai import (model_tier, passage_tools as pt, project_lookup,  # noqa: E402
                    revise_notes as rn, revise_session as rs, revise_tools as rt)

GOOD = {"chapter": "5", "quote": "though I was but a lad of fourteen myself",
        "new": "though I was but a lad myself", "note": "his age agrees with his page"}


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    rs.forget_stores()
    rn._KEPT.clear()
    pt.forget()
    yield
    rs.forget_stores()
    rn._KEPT.clear()
    pt.forget()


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


@pytest.fixture
def made(app, tmp_path):
    from src.ui.manuscript_editor import ChapterEditor
    p = dp.build(tmp_path, faulted=True)
    rn.keep(p, dp.critique_report())
    ch = p.manuscript.chapters[4]
    ce = ChapterEditor(ch, project=p)
    mw = Stand(ce, p)
    yield mw, ce, ch, p
    from src.ui import passage_hand
    passage_hand.let_go(mw)
    ce.close()
    ce.deleteLater()
    app.processEvents()


def _hold(mw, ce, words):
    """The writer's selection made the passage in hand, and the message's
    context built (what the window does at send)."""
    from PyQt6.QtGui import QTextCursor
    from src.ui import passage_hand
    text = ce.editor.toPlainText()
    a = text.index(words)
    c = ce.editor.textCursor()
    c.setPosition(a)
    c.setPosition(a + len(words), QTextCursor.MoveMode.KeepAnchor)
    ce.editor.setTextCursor(c)
    passage_hand.at_send(mw, "tighten this", "chapter_focus")
    context = {}
    passage_hand.add_to(mw, context, "chapter_focus")
    return context


def _run(tool, params, project):
    return project_lookup.dispatch_lookups([{"tool": tool, "params": params}], project)[0][
        "result"]


# ── Reading the tags ─────────────────────────────────────────────────

@pytest.mark.parametrize("form", [
    "<passage_in_hand/>", "<passage_in_hand></passage_in_hand>",
    "<passage_in_hand>{}</passage_in_hand>", "<passage_in_hand>```json\n{}\n```</passage_in_hand>"])
def test_passage_in_hand_is_read_in_every_form(form):
    calls = project_lookup.extract_lookup_calls("Let me look. " + form)
    assert [c["tool"] for c in calls] == ["passage_in_hand"]


@pytest.mark.parametrize("form", [
    '<find_passage>{"quote": "a b"}</find_passage>',
    "<find_passage>{'quote': 'a b',}</find_passage>",
    '<find_passage>```json\n{"quote": "a b"}\n```</find_passage>',
    "<find_passage>{“quote”: “a b”}</find_passage>"])
def test_find_passage_is_read_in_every_form(form):
    calls = project_lookup.extract_lookup_calls(form)
    assert calls and calls[0]["tool"] == "find_passage" and calls[0]["params"] == {"quote": "a b"}


# ── passage_in_hand ──────────────────────────────────────────────────

def test_with_nothing_in_hand_it_says_so(made):
    mw, ce, ch, p = made
    from src.ui import passage_hand
    passage_hand.add_to(mw, {}, "chapter_focus")
    assert "no passage is in hand" in _run("passage_in_hand", {}, p)


def test_with_one_it_gives_the_passage_its_label_and_the_kept_note(made):
    mw, ce, ch, p = made
    _hold(mw, ce, "I have never felt such pity for any one")
    out = _run("passage_in_hand", {}, p)
    assert out.startswith("THE PASSAGE IN HAND: your selection of the chapter")
    assert "lad of fourteen" in out and "JUST BEFORE IT" in out
    assert "KEPT CRITIQUE NOTES THAT TOUCH IT" in out and "seventeen" in out
    assert "tattoo" not in out.split("KEPT CRITIQUE NOTES")[1]        # only notes on it


def test_a_private_term_is_taken_out(made, monkeypatch):
    from src.ai import privacy
    mw, ce, ch, p = made
    _hold(mw, ce, "I have never felt such pity for any one")
    monkeypatch.setattr(privacy, "terms", lambda project: ["half-witted"])
    out = _run("passage_in_hand", {}, p)
    assert "half-witted" not in out and privacy.MARK in out


# ── find_passage ─────────────────────────────────────────────────────

def test_find_by_quote_is_one_sure_place(made):
    mw, ce, ch, p = made
    _hold(mw, ce, "I have never felt such pity for any one")
    out = _run("find_passage", {"quote": "a bitter wintry wind out of the north-west"}, p)
    assert "(one, sure)" in out and "Much rain fell" in out


def test_find_by_description_gives_up_to_three_and_only_the_chapters_words(made):
    mw, ce, ch, p = made
    _hold(mw, ce, "I have never felt such pity for any one")
    out = _run("find_passage", {"about": "my uncle gives me the letter from Hoseason"}, p)
    rows = [line for line in out.splitlines() if line[:2] in ("1.", "2.", "3.", "4.")]
    assert 1 <= len(rows) <= 3
    text = ce.editor.toPlainText()
    for row in rows:
        first = row.split("“", 1)[1].rsplit("”", 1)[0].rstrip("…")
        assert " ".join(first.split()) in " ".join(text.split())
    nothing = _run("find_passage", {"quote": "the dragon flew over the castle"}, p)
    assert nothing.startswith("(find_passage: no place")


def test_a_found_place_is_not_taken_as_the_passage_in_hand(made):
    from src.ui import passage_hand
    mw, ce, ch, p = made
    passage_hand.add_to(mw, {}, "chapter_focus")
    _run("find_passage", {"quote": "a bitter wintry wind out of the north-west"}, p)
    assert passage_hand.current(mw) is None


# ── propose_change into the open draft ───────────────────────────────

def _answer_yes(mw, app):
    from src.ui import chat_confirm
    app.processEvents()
    pending = chat_confirm._pending(mw.chat_widget)
    chat_confirm.on_link(mw.chat_widget, f"confirm:{len(pending) - 1}:yes")
    app.processEvents()
    return mw.chat_widget.said[-1]


def test_with_no_ai_draft_it_lands_highlighted_in_the_open_draft_after_yes(made, app):
    from src.ui import revise_marks, revise_tools_ui as rtu
    mw, ce, ch, p = made
    drafts = len(ch.revisions)
    before = ce.editor.toPlainText()
    _shown, words = rtu.take(mw, f"<propose_change>{json.dumps(GOOD)}</propose_change>")
    assert "waiting for your answer" in words[0]
    assert ce.editor.toPlainText() == before                         # nothing before yes
    said = _answer_yes(mw, app)
    assert said.startswith("Changed “though I was but a lad of fourteen")
    now = ce.editor.toPlainText()
    assert "though I was but a lad myself" in now and "fourteen" not in now
    assert len(revise_marks.shown(ce.editor)) == 1
    assert len(ch.revisions) == drafts and rt.ai_draft(p, ch)[1] == 0   # no draft made
    ce.editor.undo()
    app.processEvents()
    assert ce.editor.toPlainText() == before


def test_with_an_ai_draft_under_review_it_lands_there_as_before(made, app):
    from src.ai import revise_draft
    from src.ui import revise_tools_ui as rtu
    mw, ce, ch, p = made
    home = Path(p.project_path).parent
    rev = revise_draft.add(ch, ch.content, home)
    st = rs.store_for(p)
    s = st.start(ch)
    s.drafts = {"revised": rev.revision_number}
    s.stage = "review"
    st.save()
    before = ce.editor.toPlainText()
    rtu.take(mw, f"<propose_change>{json.dumps(GOOD)}</propose_change>")
    said = _answer_yes(mw, app)
    assert said.startswith(f"Changed in the AI draft (#{rev.revision_number})")
    assert ce.editor.toPlainText() == before
    assert "lad myself" in revise_draft.text_of(ch, rev.revision_number, home)


def test_for_a_chapter_that_is_not_open_the_open_one_is_never_changed(made, app):
    from src.ui import revise_tools_ui as rtu
    mw, ce, ch, p = made
    other = p.manuscript.chapters[3]
    from src.ui.manuscript_editor import ChapterEditor
    open_other = ChapterEditor(other, project=p)
    mw.manuscript_editor.current_chapter_editor = open_other
    try:
        before = open_other.editor.toPlainText()
        rtu.take(mw, f"<propose_change>{json.dumps(GOOD)}</propose_change>")
        said = _answer_yes(mw, app)
        assert open_other.editor.toPlainText() == before
        assert said.startswith("Changed in the AI draft")              # A.35's way, kept
    finally:
        mw.manuscript_editor.current_chapter_editor = ce
        open_other.close()
        open_other.deleteLater()
        app.processEvents()


def test_the_chapter_closed_before_yes_changes_nothing_and_says_to_open_it(made, app):
    from src.ui import revise_tools_ui as rtu
    mw, ce, ch, p = made
    before = ce.editor.toPlainText()
    rtu.take(mw, f"<propose_change>{json.dumps(GOOD)}</propose_change>")
    from src.ui.manuscript_editor import ChapterEditor
    other = ChapterEditor(p.manuscript.chapters[3], project=p)
    mw.manuscript_editor.current_chapter_editor = other
    try:
        said = _answer_yes(mw, app)
        assert said.startswith("Open chapter 5 to make this change")
        assert ce.editor.toPlainText() == before
    finally:
        mw.manuscript_editor.current_chapter_editor = ce
        other.close()
        other.deleteLater()
        app.processEvents()


# ── When the tools are offered ───────────────────────────────────────

def test_the_tools_are_offered_with_a_passage_in_hand_and_for_a_piece():
    assert rt.wanted("shorter, please", "chapter_focus", {"passage": {"text": "x"}})
    assert rt.wanted("tighten the paragraph where Mara counts the boats", "general")
    assert not rt.wanted("what's the weather like in Edinburgh in 1751?", "general")
    assert not rt.wanted("tighten the paragraph where Mara counts the boats", "writer")
    assert not rt.wanted("shorter, please", "writer", {"passage": {"text": "x"}})


def test_a_small_models_documentation_names_each_new_tool_in_one_line():
    small = rt.doc(model_tier.SMALL).splitlines()
    for name in ("passage_in_hand", "find_passage"):
        rows = [line for line in small if name in line]
        assert len(rows) == 1 and rows[0].startswith(f"<{name}>")


def test_main_window_passes_the_context_to_wanted():
    src = (Path(__file__).resolve().parents[1] / "src" / "ui" / "main_window.py").read_text()
    assert src.count("revise_tools.wanted(self.message, self.mode, self.context)") == 1
