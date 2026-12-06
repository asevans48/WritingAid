"""A.42 (5 Dec): the passage in hand, shown, kept and given to the model.

A chapter editor of the made-up project in a stand-in window (never the
app); no model is run."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.utils.proofing import LanguageToolEngine
    from src.ui import passage_hand
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    monkeypatch.setattr(passage_hand, "_chat_llm", lambda mw: None)   # A.47: asked at once


class Chat:
    def __init__(self):
        from PyQt6.QtWidgets import QTextBrowser
        self.said = []
        self.chat_history = QTextBrowser()

    def add_message(self, who, words, *a, **k):
        self.said.append(words)


class Stand:
    """What ``passage_hand`` reads of the main window."""

    def __init__(self, ce, project):
        self.manuscript_editor = type("M", (), {"current_chapter_editor": ce})()
        self.current_project = project
        self.chat_widget = Chat()
        self.sent = []

    def _handle_chat_message(self, message, mode="general", insert_mode=""):
        from src.ui import passage_hand
        if passage_hand.at_send(self, message, mode):
            return
        context = {}
        passage_hand.add_to(self, context, mode, insert_mode)
        self.sent.append((message, context))


@pytest.fixture
def made(app, tmp_path):
    from src.ui.manuscript_editor import ChapterEditor
    p = dp.build(tmp_path, faulted=True)
    ch = p.manuscript.chapters[4]
    ce = ChapterEditor(ch, project=p)
    ce.resize(1200, 800)
    mw = Stand(ce, p)
    yield mw, ce, ch, p
    from src.ui import passage_hand
    passage_hand.let_go(mw)
    ce.close()
    ce.deleteLater()
    app.processEvents()


def _select(ce, words, n=None):
    from PyQt6.QtGui import QTextCursor
    text = ce.editor.toPlainText()
    a = text.index(words)
    c = ce.editor.textCursor()
    c.setPosition(a)
    c.setPosition(a + (n or len(words)), QTextCursor.MoveMode.KeepAnchor)
    ce.editor.setTextCursor(c)


def _cursor_to(ce, words):
    c = ce.editor.textCursor()
    c.setPosition(ce.editor.toPlainText().index(words) + 3)
    ce.editor.setTextCursor(c)


def test_a_selection_becomes_the_passage_in_hand_and_reaches_the_model(made):
    from src.ui import passage_hand
    mw, ce, ch, p = made
    _select(ce, "I have never felt such pity for any one")
    mw._handle_chat_message("tighten this", "chapter_focus")
    (message, context), = mw.sent
    pas = context["passage"]
    assert pas["text"].startswith("I have never felt such pity") and pas["label"] == "your selection"
    assert pas["before"].rstrip().endswith("believe him.") or pas["before"]
    assert "Working on your selection of I Go to the Queensferry" in mw.chat_widget.said[0]
    assert "wa-goto:" in mw.chat_widget.said[0]
    assert passage_hand.marked(ce.editor) is not None


def test_the_prompt_has_the_passage_first_and_keeps_it_when_the_chapter_is_shortened(made):
    from src.ui import passage_hand
    mw, ce, ch, p = made
    _cursor_to(ce, "I asked him what trade could be")
    mw._handle_chat_message("make this paragraph angrier", "chapter_focus")
    ctx = mw.sent[-1][1]
    content = ce.editor.toPlainText()
    out = passage_hand.chapter_section(ctx, content, 4000, "mid")
    joined = "\n".join(out)
    assert out[0].lstrip().startswith("=== THE PASSAGE IN HAND: paragraph 38 ===")
    assert ctx["passage"]["text"] in joined.split("=== CURRENT CHAPTER CONTENT")[1]
    # the test that fails before A.42: half and half leaves this paragraph out
    half = 2000
    assert ctx["passage"]["text"] not in content[:half] + content[-half:]


def test_with_nothing_in_hand_the_chapter_is_printed_byte_for_byte_as_before():
    from src.ui import passage_hand
    short = "One. Two.\n\nThree."
    assert passage_hand.chapter_section({}, short, 1000) == [
        f"\n=== CURRENT CHAPTER CONTENT ===\n{short}"]
    long = "x" * 30
    assert passage_hand.chapter_section({}, long, 10) == [
        "\n=== CURRENT CHAPTER CONTENT (abridged — chapter is very long) ==="
        "\nxxxxx\n\n…[middle of chapter omitted for length]…\n\nxxxxx"]


def test_the_worker_prints_the_passage(made, monkeypatch):
    from src.ui.main_window import ChatWorker
    mw, ce, ch, p = made
    _select(ce, "I have never felt such pity for any one")
    mw._handle_chat_message("rephrase this", "chapter_focus")
    ctx = dict(mw.sent[-1][1])
    ctx["current_chapter_content"] = ce.editor.toPlainText()
    ctx["current_chapter_title"] = ch.title                  # the chapter section needs its title
    worker = ChatWorker("rephrase this", ctx, "chapter_focus")
    worker._room = 1.0
    prompt = worker._build_context_prompt()
    assert "=== THE PASSAGE IN HAND: your selection ===" in prompt
    assert prompt.index("THE PASSAGE IN HAND") < prompt.index("CURRENT CHAPTER CONTENT")


def test_a_private_term_in_the_passage_is_taken_out(made, monkeypatch):
    from src.ai import privacy
    mw, ce, ch, p = made
    monkeypatch.setattr(privacy, "terms", lambda project: ["Ransome"])
    _cursor_to(ce, "Uncle Ebenezer trudged")
    mw._handle_chat_message("tighten this paragraph", "chapter_focus")
    pas = mw.sent[-1][1]["passage"]
    assert "Ransome" not in pas["text"] + pas["before"] + pas["after"]
    assert privacy.MARK in pas["text"]


def test_an_unsure_place_is_asked_and_the_pick_goes_on(made):
    from src.ui import chat_confirm, passage_hand
    mw, ce, ch, p = made
    msg = "tighten the part where my uncle gives me the letter from Hoseason"
    mw._handle_chat_message(msg, "chapter_focus")
    assert mw.sent == []                                   # nothing sent while asked
    pending = chat_confirm._pending(mw.chat_widget)
    q = pending[-1]
    assert 3 <= len(q["words"]) <= 4 and q["words"][-1] == "None of these"
    chat_confirm.choose(mw.chat_widget, len(pending) - 1, 1)
    assert len(mw.sent) == 1 and mw.sent[0][0] == msg
    hand = passage_hand.current(mw)
    assert hand is not None and mw.sent[0][1]["passage"]["label"] == hand.label


def test_none_of_these_sends_it_about_the_whole_text(made):
    from src.ui import chat_confirm, passage_hand
    mw, ce, ch, p = made
    msg = "tighten the part where my uncle gives me the letter from Hoseason"
    mw._handle_chat_message(msg, "chapter_focus")
    pending = chat_confirm._pending(mw.chat_widget)
    chat_confirm.choose(mw.chat_widget, len(pending) - 1, len(pending[-1]["words"]) - 1)
    assert len(mw.sent) == 1 and "passage" not in mw.sent[0][1]
    assert passage_hand.current(mw) is None


def test_the_next_message_uses_the_same_passage_moved_with_typing(made):
    from PyQt6.QtGui import QTextCursor
    mw, ce, ch, p = made
    _cursor_to(ce, "I asked him what trade could be")
    mw._handle_chat_message("make this paragraph angrier", "chapter_focus")
    first = mw.sent[-1][1]["passage"]["text"]
    c = QTextCursor(ce.editor.document())
    c.setPosition(0)
    c.insertText("A new first line.\n\n")
    c.setPosition(0)
    ce.editor.setTextCursor(c)                          # the cursor moved away
    n = len(mw.chat_widget.said)
    mw._handle_chat_message("shorter, please", "chapter_focus")
    assert mw.sent[-1][1]["passage"]["text"] == first
    assert len(mw.chat_widget.said) == n                # not said again


def test_done_lets_it_go_and_the_mark_goes(made):
    from src.ui import passage_hand
    mw, ce, ch, p = made
    _cursor_to(ce, "I asked him what trade could be")
    mw._handle_chat_message("make this paragraph angrier", "chapter_focus")
    n = len(mw.sent)
    mw._handle_chat_message("done", "chapter_focus")
    assert len(mw.sent) == n and mw.chat_widget.said[-1].startswith("Done with paragraph 38")
    assert passage_hand.current(mw) is None and passage_hand.marked(ce.editor) is None


def test_another_chapter_lets_it_go(made, app):
    from src.ui import passage_hand
    from src.ui.manuscript_editor import ChapterEditor
    mw, ce, ch, p = made
    _cursor_to(ce, "I asked him what trade could be")
    mw._handle_chat_message("make this paragraph angrier", "chapter_focus")
    other = ChapterEditor(p.manuscript.chapters[3], project=p)
    mw.manuscript_editor.current_chapter_editor = other
    try:
        assert passage_hand.current(mw) is None
        assert passage_hand.marked(ce.editor) is None
    finally:
        other.close()
        other.deleteLater()
        app.processEvents()


def test_the_mark_and_a_revisions_highlights_keep_each_other(made):
    from src.ai import revise_changes as rc
    from src.ui import passage_hand, revise_marks
    mw, ce, ch, p = made
    text = ce.editor.toPlainText()
    old = "a bitter\nwintry wind"
    change = rc.Change(old=old, new=old, kind="replace", anchor=old, at=text.index(old),
                       before=text[text.index(old) - 20:text.index(old)],
                       after=text[text.index(old) + len(old):text.index(old) + len(old) + 20])
    marks = revise_marks.Marks(ce.editor, [change])
    _cursor_to(ce, "I asked him what trade could be")
    mw._handle_chat_message("make this paragraph angrier", "chapter_focus")
    assert revise_marks.shown(ce.editor) and passage_hand.marked(ce.editor)
    marks.paint()
    assert passage_hand.marked(ce.editor) is not None
    passage_hand.let_go(mw)
    assert revise_marks.shown(ce.editor)
    marks.release()


def test_write_mode_sees_the_words_it_replaces_and_holds_no_passage(made):
    from src.ui import passage_hand
    mw, ce, ch, p = made
    _select(ce, "I have never felt such pity for any one")
    mw._handle_chat_message("make this angrier", "writer", "replace_selection")
    ctx = mw.sent[-1][1]
    assert "passage" not in ctx and ctx["replacing_text"].startswith("I have never felt")
    assert passage_hand.current(mw) is None and mw.chat_widget.said == []
    out = passage_hand.chapter_section(ctx, "Some text.", 1000)
    assert out[-1].startswith("\n=== THE TEXT YOU ARE REPLACING")
    mw._handle_chat_message("write on", "writer", "insert_at_cursor")
    assert "replacing_text" not in mw.sent[-1][1]


@pytest.mark.parametrize("message", ["what happens in chapter 3?", "write the next chapter",
                                     "hello there"])
def test_a_message_not_about_a_piece_goes_on_as_before(made, message):
    mw, ce, ch, p = made
    _cursor_to(ce, "I asked him what trade could be")
    mw._handle_chat_message(message, "chapter_focus")
    assert mw.sent == [(message, {})] and mw.chat_widget.said == []


def test_main_window_has_the_three_call_lines():
    src = (Path(__file__).resolve().parents[1] / "src" / "ui" / "main_window.py").read_text()
    assert src.count("passage_hand.at_send(self, message, mode)") == 1
    assert src.count("passage_hand.add_to(self, context, mode, insert_mode)") == 1
    assert src.count("passage_hand.chapter_section(self.context, content") == 1
