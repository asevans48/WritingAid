"""D.20: the whole side panel on every screen.

The writer, 30 Nov 2026: "we need to make sure we can open the companion
with the chat window from outside the write module", meaning the whole side
panel, Planner · Feedback · Companion · Chat. Beside Plot, Characters,
World and Revise the panel is the chapter's own panel, moved (never
copied) into the box at the window's right edge, on the tab last used,
under a line naming the chapter with Change ▾. A Planner edit there is the
chapter's own and survives a save; Feedback's and the Companion's answers
write the same stores; what changes the text opens Write first. No model is
run (a fake one answers); nothing new is stored.
"""

import os
import pwd
import shutil
import sys
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest
from src.ui import panel_tabs  # noqa: E402

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from PyQt6.QtWidgets import QLabel, QMessageBox  # noqa: E402

from test_tests_tab import EARLIER, PIER, FakeLLM, _quiet, _with_model  # noqa: E402,F401

ROOT = Path(__file__).resolve().parent.parent
TABS = ["Preview", "Planner", "Feedback", "Chat"]


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _no_boxes(monkeypatch):
    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(
            lambda *a, **k: pytest.fail("a message box was shown")))
    from src.ui import test_result_card
    test_result_card.forget()
    yield
    test_result_card.forget()


def _real_home() -> Path:
    return Path(pwd.getpwuid(os.getuid()).pw_dir)


def _settle(app, n=3):
    for _ in range(n):
        app.processEvents()


def _gone(app, win=None):
    """Delete now what is going (D.18, D.19): a deleteLater left waiting,
    or a window held in a cycle, slows or crashes a later style sheet."""
    import gc
    from PyQt6.QtCore import QEvent
    if win is not None:
        win.deleteLater()
    app.processEvents()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    app.processEvents()
    gc.collect()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    app.processEvents()


def _project(folder):
    from src.models.project import Chapter, Character, Manuscript, WriterProject
    p = WriterProject(name="The Pier", manuscript=Manuscript(title="The Pier"))
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Low Tide", content=EARLIER),
                             Chapter(id="c2", number=2, title="The Pier", content=PIER)]
    p.characters = [Character(id="m", name="Mara", character_type="protagonist",
                              notes="lost her brother at sea"),
                    Character(id="j", name="Jonah", character_type="major")]
    p.save_project(str(folder / "The Pier.writerproj"))
    return folder / "The Pier.writerproj"


@pytest.fixture(scope="module")
def _window(app, tmp_path_factory):
    """One main window for the file (D.19: every window built sets the app's
    style sheet again); deleted for real at the end (D.18)."""
    if Path.home() == _real_home():
        pytest.skip("needs HOME set to a scratch folder (the main window reads settings)")
    mp = pytest.MonkeyPatch()
    import src.utils.proofing as pf
    mp.setattr(pf.LanguageToolEngine, "ensure_started", lambda self: False)
    from PyQt6.QtWidgets import QToolTip
    from src.models.project import WriterProject
    from src.ui import screen_groups as sg
    from src.ui.main_window import MainWindow
    style, tips = app.styleSheet(), QToolTip.palette()
    mp.setattr(MainWindow, "_startup_load_project", lambda self: None)
    mp.setattr(MainWindow, "_confirm_unsaved_changes", lambda self: True)
    _gone(app)
    path = _project(tmp_path_factory.mktemp("away"))
    win = MainWindow()
    win.resize(1440, 900)
    win.show()
    win.current_project = WriterProject.load_project(str(path))
    win.current_project.project_path = str(path)
    win._load_project_into_ui()
    win.project_path = path
    win.manuscript_editor.open_chapter("c2")
    sg.show(win, win.manuscript_editor)
    _settle(app)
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
    mp.undo()


def _fresh(app, win):
    """Write showing, chapter 2 open with its text, Write's panel shut on
    Planner, the panel beside the other screens open."""
    from src.ui import screen_groups as sg
    sg.bring_all_back(win)
    sg.show(win, win.manuscript_editor)
    me = win.manuscript_editor
    ce = me.current_chapter_editor
    if ce is None or ce.chapter.id != "c2":
        me.open_chapter("c2")
        _settle(app)
        ce = me.current_chapter_editor
    if ce.editor.toPlainText() != PIER:
        ce.editor.setPlainText(PIER)
    ce.right_panel.setCurrentWidget(ce.planner_widget)
    ce._hide_right_panel()
    win.chat_side.want_open = True
    _settle(app)


@pytest.fixture
def window(app, _window):
    _fresh(app, _window)
    yield _window
    _fresh(app, _window)


def _ce(win):
    return win.manuscript_editor.current_chapter_editor


def _tabs(tabs):
    return [tabs.tabText(i).replace(" •", "") for i in range(tabs.count())]


def _screen(win):
    from src.ui import screen_groups as sg
    return sg.current_screen(win)


def _away(app, win, screen=None):
    from src.ui import screen_groups as sg
    sg.show(win, screen if screen is not None else win.characters_widget)
    _settle(app)


def _count(win, class_name):
    from PyQt6.QtWidgets import QWidget
    return sum(1 for w in win.findChildren(QWidget) if w.metaObject().className() == class_name)


# ── Beside every screen: the whole panel, on the tab last used ──────────

def test_plot_characters_world_and_revise_show_the_whole_panel(app, window):
    side, ce = window.chat_side, _ce(window)
    window.chat_widget.add_message("Assistant", "Kept beside every screen.")
    ce._show_right_panel(ce.companion.panel)                           # the tab last used
    _settle(app)
    for screen in (window.story_planning_widget, window.characters_widget,
                   window.worldbuilding_widget, window.grader_widget):
        _away(app, window, screen)
        assert side.box.isVisible() and ce.right_panel.parentWidget() is side.box
        assert ce.right_panel.isVisible() and _tabs(ce.right_panel) == TABS
        assert panel_tabs.in_front(ce, ce.companion.panel)
        assert side.box.name.text() == "Chapter 2 · The Pier"           # the chapter last open
        assert side.box.change.isVisible() and side.box.change.text() == "Change ▾"
        assert window.chat_widget.parentWidget() is ce.chat_page        # Chat goes with it
        assert "Kept beside every screen." in window.chat_widget.chat_history.toPlainText()
        assert _screen(window) is screen
    ce.right_panel.setCurrentWidget(ce.chat_page)                       # chosen away
    _settle(app)
    assert window.chat_widget.isVisible()


def test_back_on_write_the_panel_is_the_chapters_again_one_of_each(app, window):
    from src.ui import screen_groups as sg
    side, ce = window.chat_side, _ce(window)
    _away(app, window)
    ce.right_panel.setCurrentWidget(ce.feedback_widget)                 # chosen beside Characters
    sg.show(window, window.manuscript_editor)
    _settle(app)
    assert ce.right_panel.parentWidget() is ce.main_splitter
    assert not side.box.isVisible()
    assert ce.right_panel.currentWidget() is ce.feedback_widget        # the tab last used
    assert not ce.side_panel_open()                                    # Write's own: shut, as left
    assert not ce._away_note.isVisibleTo(ce)
    _gone(app)
    for name in ("ChapterPlannerWidget", "FeedbackWidget", "CompanionPanel", "ChatWidget",
                 "ChapterEditor"):
        assert _count(window, name) == 1, name                         # no second copy
    _away(app, window)
    _gone(app)
    for name in ("ChapterPlannerWidget", "FeedbackWidget", "CompanionPanel", "ChatWidget"):
        assert _count(window, name) == 1, name


def test_change_switches_the_chapter_without_going_to_write(app, window):
    side, ce = window.chat_side, _ce(window)
    _away(app, window)
    ce._show_right_panel(ce.companion.panel)
    menu = side.box.change.menu()
    menu.aboutToShow.emit()
    acts = menu.actions()
    assert [a.text() for a in acts] == ["Chapter 1 · Low Tide", "Chapter 2 · The Pier"]
    assert [a.isChecked() for a in acts] == [False, True]
    acts[0].trigger()
    _settle(app)
    new = _ce(window)
    assert new is not ce and new.chapter.id == "c1"
    assert _screen(window) is window.characters_widget                 # still beside Characters
    assert new.right_panel.parentWidget() is side.box and side.box.isVisible()
    assert panel_tabs.in_front(new, new.companion.panel)      # the same tab
    assert side.box.name.text() == "Chapter 1 · Low Tide"
    assert window.chat_widget.parentWidget() is new.chat_page
    _gone(app)
    assert _count(window, "CompanionPanel") == 1 and _count(window, "ChapterPlannerWidget") == 1
    assert side.box.panel() is new.right_panel


def _close_chapter(app, win):
    """No chapter open (as before any is opened this session)."""
    me = win.manuscript_editor
    me.chapter_list.blockSignals(True)
    me.chapter_list.setCurrentRow(-1)
    me.chapter_list.blockSignals(False)
    me.current_chapter_editor = None
    me._current_chapter_id = None
    me._clear_editor()
    _settle(app)
    _gone(app)


def test_with_no_chapter_open_the_panel_says_how_and_the_companion_shows_whole_book(app, window):
    from src.ui import companion_views as cv, panel_away
    side = window.chat_side
    side.holder.setCurrentWidget(side.holder.feedback_page)       # E.4: the Companion is in it
    _close_chapter(app, window)
    _away(app, window)
    assert _ce(window) is None
    assert side.box.isVisible() and side.holder.isVisible() and _tabs(side.holder) == TABS
    assert side.box.name.text() == panel_away.NONE_OPEN and side.box.change.isEnabled()
    for page in (side.holder.planner_page, side.holder.feedback_page):
        assert page.label.text() == "Open a chapter here, or in Write"
    book = side.book_panel
    assert book is not None and book.isVisible()
    assert book.views.current() == cv.BOOK                             # Whole book, from the project
    assert not book.views.bar.isTabEnabled(cv.CHAPTER)
    assert book.chapter_label.text() == "Open a chapter here, or in Write"
    book.memory_edit.setText("Tobin never learns of the letter")
    book._add_memory()                                                 # the project's own memory
    assert any("Tobin never learns" in e.text for e in window.current_project.story_memory)
    assert window.chat_widget.parentWidget() is side.holder.page
    # Change ▾: a chapter opens here; its own panel takes the box's place.
    side.box.change.menu().aboutToShow.emit()
    side.box.change.menu().actions()[1].trigger()
    _settle(app)
    ce = _ce(window)
    assert ce is not None and ce.right_panel.parentWidget() is side.box
    assert panel_tabs.in_front(ce, ce.companion.panel)        # the tab last used
    assert side.book_panel is None and not side.holder.isVisible()
    _gone(app)
    assert _count(window, "CompanionPanel") == 1                       # one Companion
    assert _screen(window) is window.characters_widget


# ── A Planner edit away from Write is the chapter's own ─────────────────

def test_a_planner_edit_away_from_write_is_in_write_and_survives_save_and_reopen(app, window):
    from src.models.project import WriterProject
    from src.ui import screen_groups as sg
    ce = _ce(window)
    _away(app, window, window.characters_widget)
    pl = ce.planner_widget
    assert pl.window() is window and ce.right_panel.parentWidget() is window.chat_side.box
    pl.add_event_from_external("Arrival", "Mara reaches the pier.", "exposition")
    pl.add_event_from_external("Storm", "The squall breaks.", "climax")
    _settle(app)
    cards = pl.outline_panel.cards()
    assert [c.title_input.text() for c in cards] == ["Arrival", "Storm"]
    cards[0].checkbox.setChecked(True)                                 # tick
    cards[1].up_btn.click()                                            # move
    _settle(app)
    pl.description_editor.setPlainText("Goal: get Mara off the pier.")  # the goal
    _settle(app)
    sg.show(window, window.manuscript_editor)
    _settle(app)
    back = _ce(window)
    assert back is ce and back.planner_widget is pl                    # one Planner
    texts = [e["text"] for e in pl.get_planning_data()["events"]]
    assert texts == ["Storm", "Arrival"]
    window._save_project()
    _settle(app)
    q = WriterProject.load_project(str(window.project_path))
    ch = next(c for c in q.manuscript.chapters if c.id == "c2")
    assert [e.text for e in ch.planning.events] == ["Storm", "Arrival"]
    assert [e.completed for e in ch.planning.events] == [False, True]
    assert "Goal: get Mara off the pier." in ch.planning.description


def test_with_write_in_its_own_window_both_show_the_same_edit(app, window):
    groups = window.screen_groups
    ce = _ce(window)
    groups.detach(groups.screen_unit(window.manuscript_editor))
    _settle(app)
    try:
        _away(app, window, window.characters_widget)
        side = window.chat_side
        assert ce.right_panel.parentWidget() is side.box                 # with the main window
        assert ce._away_note.isVisibleTo(ce)                            # Write's window says where
        pl = ce.planner_widget
        pl.add_event_from_external("Rope", "The rope is coiled.", "rising")
        _settle(app)
        ce.save_to_model()                                              # Write's own save
        assert any(e.text == "Rope" for e in ce.chapter.planning.events)
        assert [c.title_input.text() for c in pl.outline_panel.cards()][-1] == "Rope"
        # ◧ Panel in Write's window shows and hides the panel where it is.
        was = side.box.isVisible()
        ce._toggle_side_panel()
        _settle(app)
        assert side.box.isVisible() is not was
        ce._toggle_side_panel()
        _settle(app)
        assert side.box.isVisible() is was
        assert unit_window(groups, window.manuscript_editor).findChild(
            QLabel, "sidePanelWhere") is None                          # Write's says it beside the text
        groups.detach(groups.screen_unit(window.characters_widget))     # another screen out
        _settle(app)
        where = unit_window(groups, window.characters_widget).findChild(QLabel, "sidePanelWhere")
        assert where is not None and "in the main window" in where.text()
    finally:
        groups.bring_all_back()
        _settle(app)
    from src.ui import screen_groups as sg
    sg.show(window, window.manuscript_editor)
    _settle(app)
    assert ce.right_panel.parentWidget() is ce.main_splitter


def unit_window(groups, screen):
    unit = groups.screen_unit(screen)
    group = groups.group_of(unit)
    return unit.window if unit.is_out else group.window


# ── Feedback and Companion answers work in place ───────────────────────

def test_dismiss_right_not_right_and_keep_work_away_from_write(app, window, monkeypatch):
    from src.ai import character_tests as ct
    from src.ai.companion import Note
    from src.data import check_outcomes as co, companion_state as cs
    from src.ui import feedback_sources as fs, tests_cards, tests_tab
    from test_tests_tab import _select, _settle as settle_tests
    llm = FakeLLM("LINE: Not now.\nLINE: Leave it, Jonah.\nLINE: I said I'm fine.\n"
                  "WHY: short and curt, as she is")
    _with_model(monkeypatch, llm)
    ce = _ce(window)
    p = window.current_project
    _select(ce, 0, 20)
    tests_tab.run(ce, ct.TEST, character=p.characters[0], emotion="fear")   # run from Write
    settle_tests(app, ce)
    panel = ce.companion.panel
    res = panel._tests[0]
    # Feedback's Dismiss (an Improve window's note this session) and the
    # Companion's Dismiss on a note, beside Characters.
    fs._SESSION[fs._key(p, ce.chapter)] = [{
        "when": "2026-11-30T10:15:00", "passage": "Jonah stepped back.", "accepted": "",
        "critique": {"issues": ["Show his hurt."], "dialogue": [], "order": [], "works": []}}]
    note = Note("pov", "The point of view slips.", 2, "Jonah stepped back.")
    panel.set_notes([note])
    _away(app, window)
    ce._show_right_panel(ce.feedback_widget)
    _settle(app)
    view = ce.feedback_sources
    view.refresh()
    n = next(i for i, item in enumerate(view.items) if item.text == "Show his hurt.")
    view._link(f"dismiss:{n}")
    assert not any(item.text == "Show his hurt." for item in view.items)
    panel.notes_list.setCurrentRow(0)
    panel._dismiss_note()
    assert note.key in cs.dismissed(p)                                  # the store it always wrote
    # The Companion's Right and Keep on the test's card.
    tests_cards.on_link(panel, f"score:{res['_id']}:lines:right")
    assert co.outcome(p, ct.check_for(res)).accepted == 1
    tests_cards.on_link(panel, f"keep:{res['_id']}")
    assert "Leave it, Jonah." in p.characters[0].notes
    assert _screen(window) is window.characters_widget                 # all in place
    assert ce.editor.toPlainText() == PIER
    fs._SESSION.pop(fs._key(p, ce.chapter), None)


def test_open_in_the_companion_from_feedback_stays_beside_the_screen(app, window):
    from src.ai.companion import Note
    ce = _ce(window)
    panel = ce.companion.panel
    panel.set_notes([Note("pov", "The point of view slips.", 2, "Jonah stepped back.")])
    _away(app, window)
    window.chat_side.hide_holder()
    _settle(app)
    assert not window.chat_side.box.isVisible()
    from src.ui import feedback_sources as fs
    item = next(i for i in fs.companion_items(ce) if "point of view" in i.text)
    fs.open_source(ce, item)                  # E.4: the Companion is in Feedback itself
    _settle(app)
    assert window.chat_side.box.isVisible()
    assert panel_tabs.in_front(ce, panel)
    assert _screen(window) is window.characters_widget


# ── What changes the text happens in Write, through the one path ───────

def _watch(win, ce):
    """The screen showing at each change to the text."""
    seen = []
    ce.editor.document().contentsChange.connect(
        lambda *_a: seen.append(_screen(win)))
    return seen


def test_go_to_and_read_it_aloud_open_write_first(app, window, monkeypatch):
    from src.ai import character_tests as ct
    from src.ui import aloud_card, feedback_sources as fs
    ce = _ce(window)
    _away(app, window)
    assert fs.go_to(ce, "Jonah stepped back.")
    assert _screen(window) is window.manuscript_editor                 # Write, on that chapter
    assert ce.editor.textCursor().selectedText() == "Jonah stepped back."
    assert ce.right_panel.parentWidget() is ce.main_splitter and ce.side_panel_open()
    assert ce.editor.toPlainText() == PIER
    _away(app, window)
    spoke = []
    monkeypatch.setattr(ce, "_tts_speak_chapter", lambda: spoke.append(
        (_screen(window), ce.editor.textCursor().selectedText())), raising=False)
    monkeypatch.setattr(ct, "is_current", lambda res, text: True)
    a = PIER.index("Mara's hands")
    assert aloud_card.read_aloud(ce.companion.panel, ce, {"_id": "r1", "start": a, "end": a + 12})
    assert spoke == [(window.manuscript_editor, "Mara's hands")]


def test_accept_insert_and_fix_all_change_the_text_in_write_and_undo(app, window):
    from src.ui import callbacks_ui, fix_all
    ce = _ce(window)
    seen = _watch(window, ce)
    # Accept (a next fix): the editor's _replace_span.
    _away(app, window)
    fix = SimpleNamespace(paragraph=2, excerpt="Jonah stepped back.",
                          sentence="Jonah stepped back.")
    assert ce.companion.apply_fix(fix, "Jonah stepped away.") is None
    assert seen and set(seen) == {window.manuscript_editor}            # Write first, then the change
    assert "Jonah stepped away." in ce.editor.toPlainText()
    ce.editor.undo()                                                   # Ctrl+Z takes it back
    assert ce.editor.toPlainText() == PIER
    # Insert a callback: the same one path.
    _away(app, window)
    seen.clear()
    panel = ce.companion.panel
    panel._said = {"ce": ce, "chapter_id": ce.chapter.id, "project": window.current_project,
                   "scope": None, "chapter": ce.chapter}
    panel._said_shown = SimpleNamespace(mentions=[SimpleNamespace(
        part=SimpleNamespace(short="Episode 3"), subject="the lighthouse")])
    assert callbacks_ui.insert(panel, 0)
    assert seen and set(seen) == {window.manuscript_editor}
    assert "[callback: Episode 3, the lighthouse]" in ce.editor.toPlainText()
    ce.editor.undo()
    assert ce.editor.toPlainText() == PIER
    panel._said = panel._said_shown = None
    # Fix all (its list): Write shows as the change is made.
    _away(app, window)
    at = PIER.index("rail")
    fix_all.apply(ce.editor, [fix_all.Place(at, at + 4, "rail", "railing", "")])
    _settle(app)
    assert _screen(window) is window.manuscript_editor
    assert "the railing" in ce.editor.toPlainText()
    ce.editor.undo()
    assert ce.editor.toPlainText() == PIER


def test_on_write_the_guard_does_nothing(app, window):
    ce = _ce(window)
    _away(app, window)
    from src.ui import screen_groups as sg
    sg.show(window, window.manuscript_editor)
    _settle(app)
    seen = _watch(window, ce)
    text = ce.editor.toPlainText()
    assert ce._replace_span(text, 0, 4, "Mara", "test")
    assert set(seen) == {window.manuscript_editor}
    ce.editor.undo()


# ── Ways in ─────────────────────────────────────────────────────────────

def test_ctrl_b_backslash_and_hide_work_beside_any_screen(app, window):
    side, ce = window.chat_side, _ce(window)
    _away(app, window, window.worldbuilding_widget)
    assert side.box.isVisible()
    side.toggle_chat()                                                 # Ctrl+Shift+C: Chat
    _settle(app)
    if not window.chat_widget.isVisible():
        side.toggle_chat()
        _settle(app)
    assert ce.right_panel.currentWidget() is ce.chat_page and side.box.isVisible()
    side.toggle_chat()                                                 # Chat showing: hidden
    _settle(app)
    assert not side.box.isVisible()
    side.panel_shortcut.activated.emit()                               # Ctrl+\\
    _settle(app)
    assert side.box.isVisible() and ce.right_panel.currentWidget() is ce.chat_page
    ce.close_panel_btn.click()                                         # Hide ✕
    _settle(app)
    assert not side.box.isVisible()
    _away(app, window, window.characters_widget)
    assert not side.box.isVisible()                                    # stays as left
    side.show_chat()
    _settle(app)
    assert side.box.isVisible()


# ── Nothing raised when things have gone ────────────────────────────────

def test_a_closed_chapter_editor_or_a_lost_application_raises_nothing(app, window, monkeypatch):
    from PyQt6 import sip
    from src.ui import panel_away
    ce = _ce(window)
    _away(app, window)
    replace, after = ce._replace_span, ce._away_after
    window.manuscript_editor.open_chapter("c1")                         # c2's editor goes
    _settle(app)
    _gone(app)
    assert sip.isdeleted(ce)
    assert replace(PIER, 0, 4, "Mara", "test") is None                 # nothing raised
    after()
    panel_away.bring(ce)
    window.chat_side.place()
    import PyQt6.QtWidgets as qw
    monkeypatch.setattr(qw.QApplication, "instance", staticmethod(lambda: None))
    panel_away.bring(_ce(window))                                      # no application: nothing
    window.chat_side.reply_landed()


# ── It fits ─────────────────────────────────────────────────────────────

@pytest.mark.parametrize("size,scale", [((1024, 600), 1.0), ((960, 600), 1.5)])
def test_the_panel_beside_a_screen_fits(app, window, size, scale):
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import QScrollArea
    from src.ui import panel_away
    side, ce = window.chat_side, _ce(window)
    ce.right_panel.setCurrentWidget(ce.planner_widget)
    old = QFont(app.font())
    font = QFont(app.font())
    try:
        font.setPointSizeF(app.font().pointSizeF() * scale)
        window.setFont(font)
        window.resize(*size)
        for screen in (window.story_planning_widget, window.characters_widget,
                       window.worldbuilding_widget, window.grader_widget):
            _away(app, window, screen)
            side.place()
            if side.box.isHidden():              # E.2: no room for the list too, so the list stayed
                side.toggle_panel()
            _settle(app, 4)
            box = side.box
            assert box.width() >= panel_away.LEAST_W and box.isVisible()
            bar = ce.right_panel.tabBar()
            bar.ensurePolished()
            for i in range(bar.count()):                                # the four names whole
                assert bar.fontMetrics().horizontalAdvance(bar.tabText(i)) <= bar.tabRect(i).width()
            btn = box.change
            btn.ensurePolished()
            assert btn.width() >= btn.sizeHint().width()                # Change ▾ whole
            assert btn.mapTo(box, btn.rect().topRight()).x() <= box.width()
            for area in ce.planner_widget.findChildren(QScrollArea):    # nothing sideways
                if area.isVisible():
                    assert not area.horizontalScrollBar().isVisible()
            beside = window.main_splitter.widget(2)                     # keeps its least width (E.2: after the list)
            beside.ensurePolished()
            assert beside.width() >= beside.minimumSizeHint().width()
        ce.chapter.title = "The Pier at the End of the Longest Night of the Whole Year"
        side.place()                                                   # a long name: elided
        _settle(app, 4)
        assert side.box.name.is_cut()
        assert side.box.name.toolTip().startswith("Chapter 2 · The Pier at the End")
    finally:
        ce.chapter.title = "The Pier"
        window.setFont(old)
        window.resize(1440, 900)
        from src.ui import list_strip
        list_strip.set_open(window.manuscript_editor, True)
        _settle(app)


# ── Nothing changes for a project, or for what is stored ───────────────

def test_moving_the_panel_stores_nothing(app, window):
    from PyQt6.QtCore import QSettings
    from src.ui import background, screen_groups as sg
    background.wait_all(5000)                                          # earlier work landed
    _settle(app)
    folder = Path(window.project_path).parent
    before = {f.name: f.read_bytes() for f in folder.rglob("*") if f.is_file()}
    sg.show(window, window.characters_widget)                          # J.1's project_title/last:
    _settle(app)                                                       # the screen, not the panel
    keys = sorted(QSettings("WritingAid", "WritingAid").allKeys())
    for screen in (window.story_planning_widget, window.characters_widget,
                   window.manuscript_editor, window.worldbuilding_widget, window.manuscript_editor):
        sg.show(window, screen)
        _settle(app)
    assert {f.name: f.read_bytes() for f in folder.rglob("*") if f.is_file()} == before
    assert sorted(QSettings("WritingAid", "WritingAid").allKeys()) == keys


class Frozen(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 30, 9, 0, 0)


def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file() and "backup_" not in f.name}


def _open_away_and_save(app, path, kind_module=None):
    """Open each of two chapters, move its panel beside another screen and
    back (as D.20 does), save."""
    from PyQt6.QtCore import QObject
    from src.models.project import WriterProject
    from src.ui import chat_side, panel_away
    from src.ui.manuscript_editor import ChapterEditor

    class _Side(QObject):
        def __init__(self):
            super().__init__()
            self.holder = chat_side.Holder()
            self.box = panel_away.Box(self.holder)
            self.away_ce = self.away_role = self.book_panel = self.mw = None
            self.write_open, self.write_sizes, self.write_tip = False, [], ""
            self.want_open = True

    q = WriterProject.load_project(str(path))
    if kind_module is not None:
        kind_module.set_current(q)
    side = _Side()
    side.box.show()
    for ch in q.manuscript.chapters[:2]:
        ed = ChapterEditor(ch, project=q)
        ed.show()
        ed.right_panel.setCurrentWidget(ed.planner_widget)
        panel_away.take(side, ed)
        app.processEvents()
        assert ed.right_panel.parentWidget() is side.box
        panel_away.give_back(side, leaving=True)
        assert ed.right_panel.parentWidget() is ed.main_splitter
        ed.save_to_model()
        ed.close()
        ed.deleteLater()
        app.processEvents()
    side.box.deleteLater()
    side.deleteLater()
    _gone(app)
    q.save_project(str(path))
    if kind_module is not None:
        kind_module.set_current(None)


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        _open_away_and_save(app, path)                                 # one open and save first
        first = _files(Path(path).parent)
        _open_away_and_save(app, path)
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
    _open_away_and_save(app, path, pk)
    before = _files(folder)
    _open_away_and_save(app, path, pk)
    assert _files(folder) == before


# ── The harness and the counts ──────────────────────────────────────────

def test_the_harness_draws_the_panel_away_and_records_the_four_tabs():
    import json
    import screen_harness as h
    import harness_panel_away as pa
    for name in ("panel_away_planner", "panel_away_companion", "panel_away_chat"):
        assert name in h.SCREENS and name in pa.SCREENS                # drawn, not counted
    for kind in pa.KINDS:
        assert f"panel_away_companion_{kind}" in h.SCREENS
    assert "D.20" in h.SCREENS["assistant"][1]
    base = json.loads((ROOT / "docs/publishing/screens_baseline.json").read_text())
    assert "D.20" in base["_about"] and "1 tab to 4" in base["_about"]
    assert base["screens"]["assistant"]["buttons"] == 3    # E.5: 11, the rest in More ▾
    assert "A.10" in base["_about"]
    assert not any(name.startswith("panel_away") for name in base["screens"])
