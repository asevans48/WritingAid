"""A.11: Write mode and the long-form writer made safe (4 Dec).

Each fault the survey listed is shown here first, on a real window with
a made-up project, then repaired. No model is run: replies are handed to
the reply handler as a model would send them.
"""

import os
import pwd
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))


def _real_home() -> Path:
    return Path(pwd.getpwuid(os.getuid()).pw_dir)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path):
    from src.models.project import Chapter, Manuscript, StoryEvent, WriterProject
    p = WriterProject(name="Pier", manuscript=Manuscript(title="Pier"))
    ch = Chapter(id="c1", number=1, title="The Pier", content="Mara walked the pier.")
    ch.planning.events = [
        StoryEvent(id="e1", text="Arrival", description="Tobin rows in at dusk.", stage="exposition"),
        StoryEvent(id="e2", text="Warning", description="The harbourmaster shouts.", stage="rising")]
    p.manuscript.chapters = [ch, Chapter(id="c2", number=2, title="Two", content="Two.")]
    path = tmp_path / "Pier.writerproj"
    p.save_project(str(path))
    return path


@pytest.fixture
def window(app, monkeypatch, tmp_path):
    if Path.home() == _real_home():
        pytest.skip("needs HOME set to a scratch folder (the main window reads settings)")
    import src.utils.proofing as pf
    monkeypatch.setattr(pf.LanguageToolEngine, "ensure_started", lambda self: False)
    from PyQt6.QtWidgets import QToolTip
    from src.models.project import WriterProject
    from src.ui import screen_groups as sg
    from src.ui.main_window import MainWindow
    style, tips = app.styleSheet(), QToolTip.palette()
    monkeypatch.setattr(MainWindow, "_startup_load_project", lambda self: None)
    monkeypatch.setattr(MainWindow, "_confirm_unsaved_changes", lambda self: True)
    path = _project(tmp_path)
    win = MainWindow()
    win.resize(1440, 900)
    win.show()
    win.current_project = WriterProject.load_project(str(path))
    win._load_project_into_ui()
    win.manuscript_editor.open_chapter("c1")
    app.processEvents()
    win._test_path = path
    yield win
    sg.bring_all_back(win)
    try:
        win._video_studio_autosave_timer.stop()
    except Exception:
        pass
    win.hide()
    win.deleteLater()
    app.processEvents()
    app.setStyleSheet(style)
    QToolTip.setPalette(tips)


def _editor(win):
    return win.manuscript_editor.current_chapter_editor.editor


def _ready(win, insert_mode="append_to_chapter"):
    win._pending_output_mode = "full_text"
    win._pending_insert_mode = insert_mode
    win._pending_target_chapter_id = "c1"
    win._pending_chat_message = "write the next beat"
    win._writer_ready_chapters.add("c1")


# ── The reader ──────────────────────────────────────────────────────────

BROKEN_PROSE = '{"phase": "prose", "prose": "Tobin rowed in.\nThe light was going.", "beat_number": 1,}'


def test_a_prose_reply_with_a_line_break_and_a_trailing_comma_is_read():
    from src.ai import writer_json
    data = writer_json.parse(BROKEN_PROSE)
    assert data and data["phase"] == "prose" and "light was going" in data["prose"]
    assert writer_json.parse("```json\n{'phase': 'questions', 'questions': ['Who?'],}\n```")["questions"] == ["Who?"]
    assert writer_json.parse('{"phase": "beat"}') is None                      # not a writer phase
    assert writer_json.parse('{"phase": "beat"}', writer_json.OUTLINE_PHASES)["phase"] == "beat"


def test_text_that_is_json_is_known_even_when_it_cannot_be_read():
    from src.ai import writer_json
    assert writer_json.looks_like_reply('{"phase": "prose", "prose": "half')
    assert writer_json.looks_like_reply('```json\n{"prose": "x", "beat_number": 2\n```')
    assert not writer_json.looks_like_reply("Tobin rowed in. {He said nothing.}")
    assert not writer_json.looks_like_reply("")


def test_the_main_windows_readers_use_it():
    from src.ui.main_window import MainWindow
    assert MainWindow._parse_writer_json_response(BROKEN_PROSE)["phase"] == "prose"
    assert MainWindow._parse_outline_json_response(
        '{"phase": "beat", "beat": {"title": "A"},}')["phase"] == "beat"


def test_prose_from_json_has_leaked_tokens_taken_out(app, window):
    _ready(window)
    window._handle_writer_response(
        '{"phase": "prose", "prose": "<|channel|>final<|message|>Tobin rowed in.", "beat_number": 1}')
    text = _editor(window).toPlainText()
    assert "Tobin rowed in." in text and "<|" not in text


def test_a_json_reply_that_cannot_be_read_never_reaches_the_chapter(app, window):
    _ready(window)
    before = _editor(window).toPlainText()
    bad = '{"phase": "prose", "prose": "Tobin rowed in." "beat_number": 1 "oops'
    window._handle_writer_response(bad)
    assert _editor(window).toPlainText() == before
    shown = window.chat_widget.chat_history.toPlainText()
    assert "could not be read" in shown


def test_a_readable_prose_reply_with_a_line_break_lands_as_prose(app, window):
    _ready(window)
    window._handle_writer_response(BROKEN_PROSE)
    text = _editor(window).toPlainText()
    assert "The light was going." in text and '"phase"' not in text


# ── Inserting ───────────────────────────────────────────────────────────

def test_replace_chapter_keeps_the_old_text_as_a_revision_and_can_be_undone(app, window):
    _ready(window, "replace_chapter")
    ch = window.manuscript_editor.current_chapter_editor.chapter
    window._handle_writer_response('{"phase": "prose", "prose": "All new.", "beat_number": 1}')
    ed = _editor(window)
    assert ed.toPlainText() == "All new."
    assert any("Mara walked the pier." in (r.content or "") for r in ch.revisions)
    ed.undo()
    assert "Mara walked the pier." in ed.toPlainText()


def test_the_insert_code_is_one_function_and_its_range_is_the_text():
    import inspect
    from src.ui import writer_insert
    from src.ui.main_window import MainWindow
    for name in ("_handle_writer_json_prose", "_handle_writer_response"):
        src = inspect.getsource(getattr(MainWindow, name))
        assert "writer_insert.insert" in src and "setPlainText" not in src


def test_the_recorded_range_is_the_inserted_text(app, window):
    _ready(window, "insert_at_cursor")
    ed = _editor(window)
    cur = ed.textCursor()
    cur.setPosition(4)
    ed.setTextCursor(cur)
    window._handle_writer_response('{"phase": "prose", "prose": "XYZ", "beat_number": 1}')
    rec = window._writer_insertions["c1"][-1]
    assert ed.toPlainText()[rec["start"]:rec["end"]] == "XYZ"
    assert ed.toPlainText().startswith("MaraXYZ")


# ── Go ahead ────────────────────────────────────────────────────────────

@pytest.mark.parametrize("text,yes", [
    ("proceed", True), ("looks good, go ahead", True), ("no more questions", True),
    ("don't do it", False), ("not approved", False), ("wait, don't proceed", False),
    ("do not write it yet", False), ("I'm not sure this looks good", False),
    ("ship it!", True), ("a" * 70 + " proceed", False)])
def test_go_ahead_knows_no(text, yes):
    from src.ai import go_ahead
    from src.ui.main_window import MainWindow
    assert go_ahead.is_go_ahead(text) is yes
    assert MainWindow._looks_like_proceed_signal(text) is yes


def test_simple_approval_still_takes_the_old_words_and_refuses_a_no():
    from src.ui.main_window import MainWindow
    for s in ("looks good", "ok", "yes", "y", "lgtm", "confirmed", "go ahead", "Perfect!"):
        assert MainWindow._is_simple_approval(s), s
    for s in ("no", "not yet", "don't", "wait"):
        assert not MainWindow._is_simple_approval(s), s


def _send(win, message):
    """The send path up to the model: the worker is replaced by a recorder."""
    sent = []

    class _W:
        def __init__(self, message, context, mode):
            sent.append((message, context, mode))
            from types import SimpleNamespace
            sig = SimpleNamespace(connect=lambda *a, **k: None)
            self.finished = self.error = sig

        def start(self):
            pass
    import src.ui.main_window as mw
    real = mw.ChatWorker
    mw.ChatWorker = _W
    try:
        win._handle_chat_message(message, "writer")
    finally:
        mw.ChatWorker = real
    return sent


def _full_text(win):
    try:
        win.chat_widget.set_mode("writer")
    except Exception:
        pass
    win.chat_widget.get_output_mode = lambda: "full_text"


def test_looks_good_after_the_audit_confirms_it_and_the_first_beat_still_gets_questions(app, window):
    _full_text(window)
    first = _send(window, "write this chapter, keep it tense")
    assert first == []                                          # the audit, shown; no model yet
    assert window._writer_beat_state["c1"]["audit_status"] == "pending_user"
    _send(window, "looks good")
    assert "c1" not in window._writer_ready_chapters           # beat 1 not skipped


def test_the_first_full_text_message_is_kept_and_sent_once_the_audit_is_confirmed(app, window):
    _full_text(window)
    _send(window, "write this chapter, keep it tense")
    sent = _send(window, "looks good")
    assert sent and "keep it tense" in sent[0][0]


# ── State ───────────────────────────────────────────────────────────────

def test_the_writing_state_is_cleared_when_another_project_opens(app, window):
    from src.models.project import WriterProject
    window._writer_beat_state["c1"] = {"in_progress": True, "remaining_beats": [{"text": "x"}]}
    window._writer_qa_log["c1"] = [{"user": "a"}]
    window._writer_ready_chapters.add("c1")
    window._outline_session_state["c1"] = {"staging": [1]}
    window.current_project = WriterProject.load_project(str(window._test_path))
    window._load_project_into_ui()
    assert not window._writer_beat_state and not window._writer_qa_log
    assert not window._writer_ready_chapters and not window._outline_session_state


def test_the_beat_state_is_checked_again_when_the_beats_change(app, window):
    from src.models.project import StoryEvent
    ch = window.manuscript_editor.current_chapter_editor.chapter
    st = window._ensure_beat_state("c1", ch)
    assert [b["text"] for b in st["remaining_beats"]] == ["Arrival", "Warning"]
    ch.planning.events.append(StoryEvent(id="e3", text="Storm", description="It breaks."))
    st = window._ensure_beat_state("c1", ch)
    assert [b["text"] for b in st["remaining_beats"]] == ["Arrival", "Warning", "Storm"]


def test_a_written_beat_resets_the_questions_and_is_ticked(app, window):
    ch = window.manuscript_editor.current_chapter_editor.chapter
    st = window._ensure_beat_state("c1", ch)
    st["audit_status"] = "confirmed"
    window._writer_qa_log["c1"] = [{"user": "who?", "questions": ["Who rows?"]}]
    _ready(window)
    window._handle_writer_response('{"phase": "prose", "prose": "Tobin rowed in at dusk.", "beat_number": 1}')
    assert not window._writer_qa_log.get("c1")
    assert ch.planning.events[0].completed is True
    assert ch.planning.events[1].completed is False


def test_the_research_pass_runs_once_per_beat():
    from src.ai import research_once
    cache = {}
    ctx = {"_research_cache": cache, "_research_key": ("c1", 1)}
    assert research_once.wanted(ctx, "write the arrival")
    research_once.keep(ctx, "BRIEF")
    assert research_once.cached(ctx) == "BRIEF"
    assert not research_once.wanted(ctx, "proceed")
    assert research_once.cached({"_research_cache": cache, "_research_key": ("c1", 2)}) == ""


def test_the_context_no_longer_speaks_of_context_ready_or_an_audit_turn():
    import inspect
    from src.ui.main_window import ChatWorker
    src = inspect.getsource(ChatWorker._build_context_prompt)
    assert "<context_ready/> already" not in src and "<context_ready/> NOT yet" not in src
    assert 'produce phase=\\"audit\\"' not in src


def test_the_unused_prompts_are_marked_unused():
    from src.ai import prompt_bank
    from src.ui import main_window   # noqa: F401  (registers the chat prompts)
    assert prompt_bank.is_unused("chat.writer")


def test_the_long_form_worker_says_it_uses_the_writing_model():
    from src.ui.main_window import LongFormWriterWorker
    assert "plot-task" not in (LongFormWriterWorker.__doc__ or "")
    assert "Writing" in (LongFormWriterWorker.__doc__ or "")


# ── What had no tests ───────────────────────────────────────────────────

def test_coverage_counts_a_beat_written_and_one_not(app, window):
    ch = window.manuscript_editor.current_chapter_editor.chapter
    ch.content = "The arrival: Tobin rows in at dusk while the gulls circle."
    cov = window._compute_chapter_coverage(ch)
    assert [e["text"] for e in cov["covered_events"]] == ["Arrival"]
    assert [e["text"] for e in cov["remaining_events"]] == ["Warning"]
    assert cov["remaining_events"][0]["id"] == "e2"


def test_the_questions_handler_counts_rounds_and_caps_them(app, window):
    ch = window.manuscript_editor.current_chapter_editor.chapter
    st = window._ensure_beat_state("c1", ch)
    st["audit_status"] = "confirmed"
    for _ in range(st["max_rounds"]):
        window._pending_chat_message = "answer"
        window._handle_writer_json_questions("c1", {"phase": "questions", "questions": ["Who?"]})
    assert st["force_write"] and "c1" in window._writer_ready_chapters


def test_the_audit_handler_ignores_a_model_audit(app, window):
    before = dict(window._writer_beat_state)
    window._handle_writer_json_audit("c1", {"phase": "audit"})
    assert window._writer_beat_state == before


def test_the_long_form_tags_are_found_in_the_order_written():
    from src.ai.long_form_writer_agent import extract_write_tool_calls
    text = ('<continue_from_cursor>{"instructions": "a"}</continue_from_cursor> then '
            '<write_chapter_full>{"instructions": "b"}</write_chapter_full>')
    calls = extract_write_tool_calls(text)
    assert [c["tool"] for c in calls] == ["continue_from_cursor", "write_chapter_full"]
    bad = extract_write_tool_calls("<write_chapter_full>{'instructions': 'c',}</write_chapter_full>")
    assert bad[0]["params"] == {"instructions": "c"}


def test_the_research_agent_falls_back_without_a_model():
    from src.ai.research_agent import ResearchAgent

    class Dead:
        def generate(self, *a, **k):
            raise RuntimeError("no model")
        chat = generate
    brief = ResearchAgent().research("write the arrival", {"previous_chapter_ending": "Rain."}, llm=Dead())
    assert isinstance(brief, str)


def test_edit_insertion_reads_its_tag_and_its_index():
    from src.ai import edit_insertion_tool as eit
    calls = eit.extract_edit_calls('<edit_last_insertion>{"instruction": "shorter"}</edit_last_insertion>')
    assert calls and "shorter" in str(calls[0])
    assert "edit_last_insertion" not in eit.strip_edit_calls(
        'ok <edit_last_insertion>{"instruction": "x"}</edit_last_insertion>')
