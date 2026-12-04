"""D.18: Chat joins the side panel, and the separate sidebar goes.

On Write the side panel has four tabs, Planner · Feedback · Companion ·
Chat; on every other screen the same panel shows Chat alone. There is one
chat: moving between screens keeps its conversation and where it is
scrolled to. A reply while Chat is out of sight marks its tab. Every older
way in (Ctrl+B, the toolbar's Chat, Ctrl+\\, ✨ on a beat, Ask About This,
🎤 Interview…, the draft window's Ask AI) opens the panel at Chat. Also the
fix for the chat's focused-beat reply, which a save used to undo. No model
is run (a fake one answers); nothing is stored.
"""

import ast
import os
import pwd
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))                          # test_project_compat
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from PyQt6.QtWidgets import QMessageBox  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TABS = ["Planner", "Feedback", "Companion", "Chat"]
OUTLINE = ("## [ ] Beat 1: Arrival\n\nMara counts the boats.\n\n"
           "## [x] Beat 2: Warning\n\nThe tide won't wait.\n")


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _no_boxes(monkeypatch):
    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(
            lambda *a, **k: pytest.fail("a message box was shown")))


def _real_home() -> Path:
    return Path(pwd.getpwuid(os.getuid()).pw_dir)


def _chapter():
    from src.models.project import Chapter, StoryEvent
    ch = Chapter(id="c1", number=1, title="The Pier", content="Mara walked the pier.")
    ch.planning.outline = OUTLINE
    ch.planning.events = [
        StoryEvent(id="e1", text="Arrival", description="Mara counts.", stage="exposition",
                   arc_position=10),
        StoryEvent(id="e2", text="Warning", description="The tide.", completed=True,
                   stage="climax", arc_position=55)]
    return ch


def _settle(app, n=3):
    for _ in range(n):
        app.processEvents()


@pytest.fixture
def window(app, monkeypatch, tmp_path):
    if Path.home() == _real_home():
        pytest.skip("needs HOME set to a scratch folder (the main window reads settings)")
    import src.utils.proofing as pf
    monkeypatch.setattr(pf.LanguageToolEngine, "ensure_started", lambda self: False)
    from PyQt6.QtWidgets import QToolTip
    from src.models.project import Chapter, Character, Manuscript, WriterProject
    from src.ui import screen_groups as sg
    from src.ui.main_window import MainWindow
    style, tips = app.styleSheet(), QToolTip.palette()
    monkeypatch.setattr(MainWindow, "_startup_load_project", lambda self: None)
    monkeypatch.setattr(MainWindow, "_confirm_unsaved_changes", lambda self: True)
    p = WriterProject(name="Pier", manuscript=Manuscript(title="Pier"))
    p.manuscript.chapters = [_chapter(), Chapter(id="c2", number=2, title="Two", content="Two.")]
    p.characters = [Character(id="mara", name="Mara", character_type="major")]
    p.save_project(str(tmp_path / "Pier.writerproj"))
    win = MainWindow()
    win.resize(1440, 900)
    win.show()
    win.current_project = WriterProject.load_project(str(tmp_path / "Pier.writerproj"))
    win._load_project_into_ui()
    win.manuscript_editor.open_chapter("c1")
    sg.show(win, win.manuscript_editor)
    _settle(app)
    win.project_path = tmp_path / "Pier.writerproj"
    yield win
    sg.bring_all_back(win)
    try:
        win._video_studio_autosave_timer.stop()
    except Exception:
        pass
    win.hide()
    _gone(app, win)
    app.setStyleSheet(style)
    QToolTip.setPalette(tips)


def _gone(app, win):
    """Delete the window now (``processEvents`` alone leaves a deleteLater
    waiting, and every window left alive slows the next style sheet)."""
    from PyQt6.QtCore import QEvent
    win.deleteLater()
    app.processEvents()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    app.processEvents()


def _ce(win):
    return win.manuscript_editor.current_chapter_editor


def _tabs(tabs):
    return [tabs.tabText(i) for i in range(tabs.count())]


def _showing_chat(win):
    return win.chat_widget.isVisible()


class _FakeWorker:
    """The chat's background worker, answered at once by a fake model."""
    sent = []

    def __init__(self, message, context, mode):
        from PyQt6.QtCore import QObject, pyqtSignal

        class _S(QObject):
            finished = pyqtSignal(str, str)
            error = pyqtSignal(str)
        self._s = _S()
        self.finished, self.error = self._s.finished, self._s.error
        _FakeWorker.sent.append(message)

    def start(self):
        self.finished.emit("The fake model says: count the boats twice.", "system")

    def isRunning(self):
        return False

    def wait(self, *a):
        return True


# ── Four tabs on Write; Chat alone elsewhere ───────────────────────────

def test_write_has_four_tabs_and_chat_holds_every_control(app, window):
    ce = _ce(window)
    assert _tabs(ce.right_panel) == TABS
    chat = window.chat_widget
    assert chat.parentWidget() is ce.chat_page                          # one chat, in the tab
    assert not window.chat_side.holder.isVisible()                      # no second panel
    ce._show_right_panel(ce.chat_page)
    _settle(app)
    for part in (chat.mode_combo, chat.clear_btn, chat.remember_btn, chat.preview_btn,
                 chat.input_grow_btn, chat.input_shrink_btn, chat.mic_button, chat.input_field,
                 chat.chat_history):
        assert part.isVisibleTo(ce.chat_page), part
    sends = [b for b in chat.findChildren(type(chat.clear_btn)) if b.text() == "Send"]
    assert len(sends) == 1 and sends[0].isVisible()


def test_a_message_reaches_the_fake_model_and_the_reply_shows(app, window, monkeypatch):
    import src.ui.main_window as mw
    monkeypatch.setattr(mw, "ChatWorker", _FakeWorker)
    _FakeWorker.sent = []
    ce = _ce(window)
    ce._show_right_panel(ce.chat_page)
    chat = window.chat_widget
    chat.set_mode("general")
    chat.input_field.setText("How many boats?")
    chat._send_message()
    _settle(app)
    assert any("How many boats?" in m for m in _FakeWorker.sent)
    assert "count the boats twice" in chat.chat_history.toPlainText()


def test_other_screens_show_chat_alone_with_the_same_conversation(app, window):
    # D.20 (asked for by the writer, 30 Nov): beside the other screens the
    # panel is the whole panel, the chapter's own, on the tab last used
    # (here Feedback), not Chat alone; Chat keeps its conversation.
    from src.ui import screen_groups as sg
    chat, side = window.chat_widget, window.chat_side
    ce = _ce(window)
    for i in range(60):
        chat.add_message("You" if i % 2 else "Assistant", f"Line {i} about the pier.")
    ce._show_right_panel(ce.feedback_widget)                           # Write's last tab: Feedback
    _settle(app)
    sg.show(window, window.story_planning_widget)
    _settle(app)
    bar = chat.chat_history.verticalScrollBar()
    bar.setValue(bar.maximum() // 2)
    kept = bar.value()
    assert kept > 0
    for screen in (window.story_planning_widget, window.characters_widget,
                   window.worldbuilding_widget, window.grader_widget):
        sg.show(window, screen)
        _settle(app)
        assert chat.parentWidget() is ce.chat_page
        assert side.box.isVisible() and ce.right_panel.parentWidget() is side.box
        assert [t.replace(" •", "") for t in _tabs(ce.right_panel)] == TABS   # "Chat •": unread
        assert ce.right_panel.currentWidget() is ce.feedback_widget    # the tab last used
        ce.right_panel.setCurrentWidget(ce.chat_page)
        _settle(app)
        assert _showing_chat(window)
        assert "Line 59 about the pier." in chat.chat_history.toPlainText()
        assert bar.value() == kept                                     # where it was scrolled to
        ce.right_panel.setCurrentWidget(ce.feedback_widget)
    sg.show(window, window.manuscript_editor)
    _settle(app)
    assert chat.parentWidget() is ce.chat_page
    assert not side.box.isVisible() and ce.right_panel.parentWidget() is ce.main_splitter
    assert ce.right_panel.currentWidget() is ce.feedback_widget        # the tab last used
    assert _tabs(ce.right_panel) == TABS
    ce._show_right_panel(ce.chat_page)
    _settle(app)
    assert bar.value() == kept
    assert "Line 0 about the pier." in chat.chat_history.toPlainText()


def test_chat_showing_stays_showing_when_the_chapter_changes(app, window):
    ce = _ce(window)
    ce._show_right_panel(ce.chat_page)
    window.chat_widget.add_message("Assistant", "Kept across chapters.")
    window.manuscript_editor.open_chapter("c2")
    _settle(app)
    ce2 = _ce(window)
    assert ce2 is not ce and _tabs(ce2.right_panel) == TABS
    assert window.chat_widget.parentWidget() is ce2.chat_page
    assert ce2.side_panel_open() and ce2.right_panel.currentWidget() is ce2.chat_page
    assert "Kept across chapters." in window.chat_widget.chat_history.toPlainText()
    # Not showing: the next chapter opens as it always did, panel shut.
    ce2._hide_right_panel()
    window.manuscript_editor.open_chapter("c1")
    _settle(app)
    assert not _ce(window).side_panel_open()
    assert window.chat_widget.parentWidget() is _ce(window).chat_page


def test_write_in_its_own_window_leaves_chat_with_the_main_window(app, window):
    from src.ui import screen_groups as sg
    groups = window.screen_groups
    unit = groups.screen_unit(window.manuscript_editor)
    ce = _ce(window)
    groups.detach(unit)
    _settle(app)
    try:
        # D.20: the whole panel stays with the main window (Chat in it), and
        # Write's own window says where it is.
        assert window.chat_widget.parentWidget() is ce.chat_page
        assert ce.right_panel.parentWidget() is window.chat_side.box
        assert ce._away_note.isVisibleTo(ce)                           # says where the panel is
    finally:
        sg.bring_all_back(window)
        _settle(app)
    assert window.chat_widget.parentWidget() is _ce(window).chat_page


# ── A reply while Chat is out of sight ─────────────────────────────────

def test_a_reply_while_the_companion_shows_marks_chat(app, window):
    from src.ui import chat_side
    ce = _ce(window)
    ce._show_right_panel(ce.companion.panel)
    _settle(app)
    i = ce.right_panel.indexOf(ce.chat_page)
    window.chat_widget.add_message("You", "Anything?")                 # your own words: no mark
    assert ce.right_panel.tabText(i) == "Chat"
    window.chat_widget.add_message("Assistant", "Yes: the tide.")
    assert ce.right_panel.tabText(i) == chat_side.UNREAD
    assert "Yes: the tide." in window.chat_widget.chat_history.toPlainText()
    ce.right_panel.setCurrentWidget(ce.chat_page)                       # looked at
    _settle(app)
    assert ce.right_panel.tabText(i) == "Chat"
    # Seen while showing: no mark.
    window.chat_widget.add_message("Assistant", "And the wind.")
    assert ce.right_panel.tabText(i) == "Chat"


def test_a_reply_with_the_chat_hidden_on_another_screen_marks_it(app, window):
    from src.ui import chat_side, screen_groups as sg
    sg.show(window, window.characters_widget)
    window.chat_side.hide_holder()
    _settle(app)
    window.chat_widget.add_message("Assistant", "Later.")
    rp = _ce(window).right_panel                                       # D.20: the whole panel
    i = rp.indexOf(_ce(window).chat_page)
    assert rp.tabText(i) == chat_side.UNREAD
    chat_side.show_chat(window)
    _settle(app)
    assert rp.tabText(i) == "Chat" and window.chat_side.box.isVisible()


def test_a_reply_after_the_window_closed_raises_nothing(app, monkeypatch, tmp_path):
    if Path.home() == _real_home():
        pytest.skip("needs HOME set to a scratch folder")
    import src.utils.proofing as pf
    monkeypatch.setattr(pf.LanguageToolEngine, "ensure_started", lambda self: False)
    from PyQt6 import sip
    from PyQt6.QtWidgets import QToolTip
    from src.ui.main_window import MainWindow
    style, tips = app.styleSheet(), QToolTip.palette()
    monkeypatch.setattr(MainWindow, "_startup_load_project", lambda self: None)
    monkeypatch.setattr(MainWindow, "_confirm_unsaved_changes", lambda self: True)
    win = MainWindow()
    win._video_studio_autosave_timer.stop()
    chat, side = win.chat_widget, win.chat_side
    land = chat.add_message
    _gone(app, win)
    app.setStyleSheet(style)
    QToolTip.setPalette(tips)
    assert sip.isdeleted(chat)
    assert land("Assistant", "Too late.") is None                     # nothing raised
    side.reply_landed() if not sip.isdeleted(side) else None


# ── Every way in ends with the panel at Chat ───────────────────────────

def _bindings(win):
    from PyQt6.QtWidgets import QToolBar
    acts, todo = [], list(win.menuBar().actions())
    for bar in win.findChildren(QToolBar):
        todo += bar.actions()
    while todo:
        a = todo.pop()
        acts.append(a)
        if a.menu() is not None:
            todo += a.menu().actions()
    return acts


def _ctrl_b(win, app):
    from PyQt6.QtGui import QKeySequence
    for act in _bindings(win):
        if "Chat" in act.text() and act.shortcut().matches(
                QKeySequence("Ctrl+B")) == QKeySequence.SequenceMatch.ExactMatch:
            act.trigger()
            _settle(app)
            return True
    return False


def _toolbar_chat(win):
    from PyQt6.QtWidgets import QToolBar
    for bar in win.findChildren(QToolBar):
        for act in bar.actions():
            if act.text().endswith(" Chat"):
                return act
    return None


def test_ctrl_b_and_the_toolbar_show_chat_or_hide_the_panel(app, window):
    from src.ui import screen_groups as sg
    ce = _ce(window)
    ce._show_right_panel(ce.planner_widget)
    _settle(app)
    assert _ctrl_b(window, app)
    assert ce.side_panel_open() and ce.right_panel.currentWidget() is ce.chat_page
    assert _ctrl_b(window, app)
    assert not ce.side_panel_open()                                    # Chat was showing: hidden
    act = _toolbar_chat(window)
    assert act is not None and act.toolTip() == "Show or hide Chat (Ctrl+B)"
    act.trigger()
    _settle(app)
    assert ce.right_panel.currentWidget() is ce.chat_page and _showing_chat(window)
    sg.show(window, window.story_planning_widget)                       # elsewhere: Chat alone
    _settle(app)
    assert _showing_chat(window)
    act.trigger()
    _settle(app)
    assert not window.chat_side.box.isVisible()
    assert _ctrl_b(window, app)
    assert window.chat_side.box.isVisible() and _showing_chat(window)


def test_ctrl_backslash_shows_and_hides_the_side_panel(app, window):
    from src.ui import screen_groups as sg
    side = window.chat_side
    assert side.panel_shortcut.key().toString() == "Ctrl+\\"
    ce = _ce(window)
    ce._hide_right_panel()
    side.panel_shortcut.activated.emit()
    _settle(app)
    assert ce.side_panel_open()                                        # as ◧ Panel does
    side.panel_shortcut.activated.emit()
    _settle(app)
    assert not ce.side_panel_open()
    sg.show(window, window.worldbuilding_widget)
    _settle(app)
    was = side.box.isVisible()
    side.panel_shortcut.activated.emit()
    _settle(app)
    assert side.box.isVisible() is not was
    side.panel_shortcut.activated.emit()
    _settle(app)
    assert side.box.isVisible() is was
    if not was:
        side.panel_shortcut.activated.emit()
        _settle(app)
    ce.close_panel_btn.click()                                         # Hide ✕ (D.20: the panel's own)
    _settle(app)
    assert not side.box.isVisible()


def test_help_on_a_beat_opens_chat(app, window):
    ce = _ce(window)
    ce._show_right_panel(ce.planner_widget)
    ce.planner_widget.outline_panel.cards()[1].ai_btn.click()
    _settle(app)
    assert ce.right_panel.currentWidget() is ce.chat_page and _showing_chat(window)
    assert window._focused_beat_ai["c1"]["beat_index"] == 1


def test_ask_about_this_in_the_critique_opens_chat(app, window, monkeypatch):
    import src.ui.main_window as mw
    monkeypatch.setattr(mw, "ChatWorker", _FakeWorker)
    from src.ui import screen_groups as sg
    sg.show(window, window.grader_widget)
    window.chat_side.hide_holder()
    _settle(app)
    window.grader_widget.ask_about_suggestion.emit("show_dont_tell", "She was sad.",
                                                   "Show it.", "Telling.")
    _settle(app)
    assert window.chat_side.box.isVisible() and _showing_chat(window)


def test_interview_from_a_characters_page_opens_chat(app, window):
    from src.ui import chat_side, interview_chat, screen_groups as sg
    sg.show(window, window.characters_widget)
    window.chat_side.hide_holder()
    _settle(app)
    character = window.current_project.characters[0]
    chat = interview_chat.open_for(window.characters_widget, character)
    _settle(app)
    assert chat is window.chat_widget
    assert window.chat_side.box.isVisible() and _showing_chat(window)
    assert interview_chat.is_on(chat)
    assert chat_side.show_chat(None) is None                           # no window: nothing


def test_the_draft_windows_ask_ai_and_a_voice_command_open_chat(app, window, monkeypatch):
    import src.ui.main_window as mw
    monkeypatch.setattr(mw, "ChatWorker", _FakeWorker)
    ce = _ce(window)
    ce._hide_right_panel()
    window.manuscript_editor._route_prompt_to_chat("About this passage: the pier.")
    _settle(app)
    assert ce.right_panel.currentWidget() is ce.chat_page and _showing_chat(window)
    assert "the pier" in window.chat_widget.input_field.text()
    ce._hide_right_panel()
    window._handle_voice_result("how long is this chapter")
    _settle(app)
    assert ce.side_panel_open() and _showing_chat(window)


# ── The old sidebar is gone ────────────────────────────────────────────

OLD = ("_SidebarContainer", "sidebar_tabs", "sidebar_container", "sidebarContainer")


def test_no_widget_of_the_old_sidebar_is_left(app, window):
    from PyQt6.QtWidgets import QPushButton, QWidget
    for name in ("sidebar_tabs", "sidebar_container"):
        assert not hasattr(window, name)
    assert window.findChild(QWidget, "sidebarContainer") is None
    strips = [b for b in window.findChildren(QPushButton) if b.text() == "◀\nC\nh\na\nt"
              or b.text() == "▶  Hide"]
    assert strips == []
    splitter = window.main_splitter
    assert splitter.count() == 2 and splitter.widget(1) is window.chat_side.box   # D.20


def _code_names(path):
    """Names and attributes in the code (not its comments or docstrings)."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeDecodeError):
        return []
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            out.append(node.id)
        elif isinstance(node, ast.Attribute):
            out.append(node.attr)
        elif isinstance(node, ast.ClassDef):
            out.append(node.name)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and len(node.value) < 40:
            out.append(node.value)
    return out


def test_nothing_in_src_still_refers_to_the_old_sidebar():
    hits = []
    for path in sorted((ROOT / "src").rglob("*.py")):
        for name in _code_names(path):
            if name in OLD:
                hits.append((path.name, name))
        text = path.read_text(encoding="utf-8", errors="ignore")
        for old in OLD:
            if old in text:
                hits.append((path.name, "text: " + old))
    assert hits == []


# ── Tab names at the panel's least width ───────────────────────────────

def _whole_or_shortened(tabs):
    from PyQt6.QtGui import QFontMetrics
    bar = tabs.tabBar()
    bar.ensurePolished()
    fm = QFontMetrics(bar.font())
    out = []
    for i in range(bar.count()):
        text = bar.tabText(i)
        rect = bar.tabRect(i)
        assert rect.right() <= bar.width() + 1, text                  # not cut by the edge
        assert rect.width() > fm.horizontalAdvance("…") + 8, text      # never an empty tab
        out.append(fm.horizontalAdvance(text) + 8 <= rect.width())   # drawn whole, padding kept
    return out


@pytest.mark.parametrize("size,scale", [((1024, 600), 1.0), ((960, 600), 1.5)])
def test_the_four_names_are_whole_or_shortened(app, window, size, scale):
    from PyQt6.QtGui import QFont
    old = QFont(app.font())
    font = QFont(app.font())
    try:
        font.setPointSizeF(app.font().pointSizeF() * scale)
        window.setFont(font)
        window.resize(*size)
        ce = _ce(window)
        ce._show_right_panel(ce.chat_page)
        ce.main_splitter.setSizes([10_000, 1])                         # the panel at its least
        _settle(app, 5)
        assert ce.right_panel.width() <= ce.right_panel.minimumWidth() + 40
        from PyQt6.QtCore import Qt
        assert ce.right_panel.tabBar().elideMode() == Qt.TextElideMode.ElideRight
        assert ce.right_panel.tabBar().usesScrollButtons() is False   # never hidden behind arrows
        ce.right_panel.setTabText(ce.right_panel.indexOf(ce.companion.panel), "Companion (3)")
        _settle(app)
        assert all(_whole_or_shortened(ce.right_panel))               # whole, all four
        ce.right_panel.setTabText(ce.right_panel.indexOf(ce.companion.panel), "Companion")
        assert ce.right_panel.tabBar().count() == 4
        # Inside Chat, the head's buttons are not cut.
        chat = window.chat_widget
        chat.add_event_btn.setVisible(True)                            # as after a reply
        _settle(app)
        for btn in (chat.clear_btn, chat.add_event_btn, chat.remember_btn):
            btn.ensurePolished()
            fm = btn.fontMetrics()
            assert btn.width() >= fm.horizontalAdvance(btn.text()) + 4, btn.text()   # not cut
            assert btn.geometry().right() <= chat.header_frame.width(), btn.text()
        assert chat.remember_btn.text() in ("📌 Remember", "📌 Keep")
        if chat.remember_btn.text() == "📌 Keep":                       # shorter words, full in the tip
            assert chat.remember_btn.toolTip().startswith("📌 Remember")
        ce.main_splitter.setSizes([1, 10_000])                         # room again: the full words
        _settle(app, 5)
        if chat.header_frame.width() > 420:
            assert chat.remember_btn.text() == "📌 Remember"
            assert chat.add_event_btn.text() == "+ Arc event"
    finally:
        window.setFont(old)
        _settle(app)


# ── The focused beat's reply survives a save (the lost-reply fix) ──────

def test_the_focused_beats_reply_survives_a_save_and_reopen(app, window):
    from src.models.project import WriterProject
    ce = _ce(window)
    ce.planner_widget.outline_panel.cards()[1].ai_btn.click()
    _settle(app)
    assert window._handle_focused_beat_response(
        "c1", {"phase": "beat", "beat": {"title": "Warning",
                                         "what_happens": ["Tobin shouts across the water."]}})
    row = next(w for w in ce.planner_widget._event_widgets if w.get_data()["id"] == "e2")
    assert "Tobin shouts" in row.get_data()["description"]           # the Planner's row knows
    ce.save_to_model()                                                 # the save that undid it
    chapter = window.current_project.manuscript.chapters[0]
    event = next(e for e in chapter.planning.events if e.id == "e2")
    assert "Tobin shouts" in event.description
    assert event.stage == "climax" and event.completed is True        # the rest kept
    window.current_project.save_project(str(window.project_path))
    again = WriterProject.load_project(str(window.project_path)).manuscript.chapters[0]
    assert "Tobin shouts" in next(e for e in again.planning.events if e.id == "e2").description
    assert "Tobin shouts" in again.planning.outline


def test_a_focused_reply_for_a_chapter_not_open_sets_its_event(app):
    from types import SimpleNamespace as NS
    from src.ui import planner_outline
    ch = _chapter()
    host = NS(manuscript_editor=NS(current_chapter_editor=None),
              _find_chapter_by_id=lambda cid: ch if cid == "c1" else None)
    assert planner_outline.beat_text_to_event(host, "c1", 0, "Beat 2: Warning — climax", "New.")
    assert ch.planning.events[1].description == "New."               # by title, not position
    assert planner_outline.beat_text_to_event(host, "c1", 0, "Gone", "Pos.")
    assert ch.planning.events[0].description == "Pos."               # by position, as before
    assert not planner_outline.beat_text_to_event(host, "c9", 0, "x", "y")


# ── Counts and the harness ─────────────────────────────────────────────

def test_the_recorded_counts():
    import json
    base = json.loads((ROOT / "docs/publishing/screens_baseline.json").read_text())
    assert base["main_window"]["side_panel_tabs"] == 4
    assert base["main_window"]["sidebar_tabs"] == 0
    assert base["screens"]["assistant"]["buttons"] == 11   # A.10 (3 Dec): New, Delete, Compact
    assert "A.10" in base["_about"]
    assert "D.18" in base["_about"]


def test_the_side_panel_has_four_tabs_and_the_window_no_sidebar(app, window):
    ce = _ce(window)
    assert ce.right_panel.count() == 4
    holder = window.chat_side.holder
    assert _tabs(holder) == TABS                                       # D.20: no chapter open, its own four


def test_the_harness_draws_chat_alone_and_the_fourth_tab():
    import screen_harness as h
    import harness_kind_sweep as ks
    assert h.SCREENS["assistant"][0] == "page" and "D.18" in h.SCREENS["assistant"][1]
    assert h.SCREENS["chat_panel"][0] == "panel" and "chat_panel" in h.SWEEP_SCREENS
    assert "assistant" in ks.PAGES and "assistant" in ks.MORE_COUNTED


# ── Nothing changes for a project, or for older settings ───────────────

class Frozen(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 29, 9, 0, 0)


def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file() and "backup_" not in f.name}


def _open_with_chat_and_save(app, path, kind_module=None):
    from src.models.project import WriterProject
    from src.ui import chat_side
    from src.ui.chat_widget import ChatWidget
    from src.ui.manuscript_editor import ChapterEditor
    q = WriterProject.load_project(str(path))
    if kind_module is not None:
        kind_module.set_current(q)
    chat = ChatWidget()
    for ch in q.manuscript.chapters[:2]:
        ed = ChapterEditor(ch, project=q)
        ed.show()
        ed.chat_page.take(chat)                                        # Chat in the fourth tab
        ed._show_right_panel(ed.chat_page)
        app.processEvents()
        ed.save_to_model()
        holder = chat_side.ChatPage()
        holder.take(chat)                                              # out before it goes
        ed.close()
        ed.deleteLater()
        app.processEvents()
    chat.deleteLater()
    app.processEvents()
    q.save_project(str(path))
    if kind_module is not None:
        kind_module.set_current(None)


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        _open_with_chat_and_save(app, path)                            # one open and save first
        first = _files(Path(path).parent)
        _open_with_chat_and_save(app, path)
        assert _files(Path(path).parent) == first
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _kinds():
    from src.models import project_kind as pk
    return list(pk.ORDER)


@pytest.mark.parametrize("kind", _kinds())
def test_a_project_of_each_kind_opens_and_saves_unchanged(app, tmp_path, kind, monkeypatch):
    import src.models.project as model
    from kind_samples import build
    from src.models import project_kind as pk
    monkeypatch.setattr(model, "datetime", Frozen)
    folder = tmp_path / kind
    path = build(kind, folder).project_path
    _open_with_chat_and_save(app, path, pk)
    before = _files(folder)
    _open_with_chat_and_save(app, path, pk)
    assert _files(folder) == before


def test_older_settings_open_and_the_chat_keeps_its_own(app, window):
    """The old sidebar's width and fold were never stored (nothing to carry);
    the chat's own setting, its conversation's divider, is read as before
    and kept as it moves."""
    from src.ui import screen_groups as sg
    chat = window.chat_widget
    settings = chat._input_settings
    settings.setValue("chatSplitterSizes", "300,120")
    settings.sync()
    keys = sorted(settings.allKeys())
    for screen in (window.story_planning_widget, window.manuscript_editor,
                   window.characters_widget, window.manuscript_editor):
        sg.show(window, screen)
        _settle(app)
    assert settings.value("chatSplitterSizes", "") in ("300,120", ["300", "120"])  # kept
    assert sorted(settings.allKeys()) == keys                         # nothing new stored
    assert not any("sidebar" in k.lower() for k in keys)
    assert window.chat_side.holder.minimumWidth() == 300
