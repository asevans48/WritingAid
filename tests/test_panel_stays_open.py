"""LF.12: the panel stays open when a chapter is chosen.

The writer, 24 Dec: "1) open app -> 2) click write [chat appears] -> 3) click a
chapter (chat closes here). if the user leaves the chat open, we need it to stay
open." The panel is open until the writer closes it, and closed until the writer
opens it; choosing a chapter, Next, Previous and coming back to Write change
neither that nor the tab in front. Invented text; no model; nothing stored.
"""

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))                              # test_panel_every_screen
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))  # layout_capabilities

from src.ui import list_room, panel_tabs, panel_width, screen_groups as sg  # noqa: E402

from test_panel_every_screen import (  # noqa: E402,F401  (fixtures)
    _away, _ce, _close_chapter, _gone, _no_boxes, _project, _real_home, _settle, _window, app, window)

TABS = ["Preview", "Planner", "Feedback", "Chat"]


@pytest.fixture
def started(app, tmp_path, monkeypatch):  # noqa: F811
    """A window just started on a saved project: no chapter opened yet."""
    if Path.home() == _real_home():
        pytest.skip("needs HOME set to a scratch folder (the main window reads settings)")
    from PyQt6.QtWidgets import QToolTip
    from src.models.project import WriterProject
    from src.ui.main_window import MainWindow
    from src.utils import proofing
    monkeypatch.setattr(proofing.LanguageToolEngine, "ensure_started", lambda self: False)
    monkeypatch.setattr(MainWindow, "_startup_load_project", lambda self: None)
    monkeypatch.setattr(MainWindow, "_confirm_unsaved_changes", lambda self: True)
    style, tips = app.styleSheet(), QToolTip.palette()
    _gone(app)
    win = MainWindow()
    win.resize(1440, 900)
    win.show()
    _load(app, win, _project(tmp_path))
    yield win
    sg.bring_all_back(win)
    win._video_studio_autosave_timer.stop()
    from src.ui import background
    background.wait_all(10000)
    win.hide()
    _gone(app, win)
    app.setStyleSheet(style)
    QToolTip.setPalette(tips)


def _load(app, win, path):  # noqa: F811
    from src.models.project import WriterProject
    win.current_project = WriterProject.load_project(str(path))
    win.current_project.project_path = str(path)
    win._load_project_into_ui()
    win.project_path = path
    _settle(app)


def _click(app, win, chapter="", scope=None):  # noqa: F811
    """A row of the list, as a click opens it: Write's own, or a chapter's."""
    tree = win.manuscript_editor.manuscript_tree
    row = tree.chapter_item(scope, chapter) if chapter else tree.manuscript_item(scope)
    assert row is not None
    tree.activate(row)
    _settle(app)
    assert list_room.on_write(win)


def _look(win):
    """The tab in front of the panel the writer can see, or "" when it is shut."""
    side, ce = win.chat_side, _ce(win)
    if ce is not None and list_room.on_write(win):
        assert side.box.isHidden()                             # never two panels
        assert ce.toggle_planner_btn.isChecked() == ce.side_panel_open()
        return panel_tabs.current(ce.right_panel) if ce.side_panel_open() else ""
    tabs = ce.right_panel if ce is not None else side.holder
    return panel_tabs.current(tabs) if side.box.isVisible() and tabs.isVisible() else ""


def _open_at(app, win, name):  # noqa: F811
    """The writer opens the chapter's panel at that tab, or shuts it ("")."""
    ce = _ce(win)
    ce._show_right_panel()
    panel_tabs.show(ce.right_panel, name or "Planner")
    if not name:
        ce.close_panel_btn.click()                             # Hide ✕
    _settle(app)
    assert _look(win) == name


# ── The writer's three steps ───────────────────────────────────────────

@pytest.mark.parametrize("name", ["Chat", "Preview", "Planner", "Feedback"])
def test_open_the_app_click_write_click_a_chapter(app, started, name):  # noqa: F811
    _click(app, started)                                       # Write, no chapter open
    assert _ce(started) is None and _look(started) == "Chat"   # Chat has appeared
    panel_tabs.show(started.chat_side.holder, name)
    _settle(app)
    _click(app, started, "c1")
    ce = _ce(started)
    assert ce.chapter.id == "c1" and _look(started) == name
    assert ce.main_splitter.sizes()[1] == panel_width.start(ce)
    assert started.chat_widget.parentWidget() is ce.chat_page
    _click(app, started, "c2")
    assert _look(started) == name


def _hide(side):
    side.holder.close_btn.click()


def _key(side):
    side.panel_shortcut.activated.emit()


def _chat_key(side):
    side.toggle_chat()


@pytest.mark.parametrize("shut", [_hide, _key, _chat_key])
def test_shut_before_any_chapter_it_stays_shut(app, started, shut):  # noqa: F811
    _click(app, started)
    shut(started.chat_side)
    _settle(app)
    assert _look(started) == ""
    _click(app, started, "c1")
    assert _look(started) == ""
    _click(app, started, "c2")
    assert _look(started) == ""


def test_the_first_chapter_chosen_beside_another_screen(app, started):  # noqa: F811
    _away(app, started)
    assert _look(started) == "Chat"
    _click(app, started, "c1")
    assert _look(started) == "Chat"


def test_shut_for_want_of_room_is_not_shut_by_the_writer(app, started):  # noqa: F811
    started.resize(960, 600)
    _away(app, started)
    assert _look(started) == ""                                # E.2: the list stays, the panel gives way
    _click(app, started)
    assert _look(started) == "Chat"
    _click(app, started, "c1")
    assert _look(started) == "Chat"


# ── From chapter to chapter ────────────────────────────────────────────

def _drag_shut(app, win):  # noqa: F811
    ce = _ce(win)
    ce._show_right_panel()
    ce.main_splitter.setSizes([1000, 0])
    ce._on_splitter_moved()


@pytest.mark.parametrize("name", TABS + ["", "dragged"])
def test_from_chapter_to_chapter_the_panel_is_as_it_was(app, window, name):  # noqa: F811
    me = window.manuscript_editor
    if name == "dragged":
        _drag_shut(app, window)
        name = ""
    else:
        _open_at(app, window, name)
    seen = []
    for go in (me.prev_chapter_btn.click, me.next_chapter_btn.click,
               lambda: _click(app, window, "c1"),
               lambda: window._navigate_to_passage("c2", "Jonah stepped back.")):
        go()
        _settle(app)
        seen.append((_ce(window).chapter.id, _look(window)))
        if name:
            assert _ce(window).main_splitter.sizes()[1] == panel_width.wanted(_ce(window))
    assert seen == [("c1", name), ("c2", name), ("c1", name), ("c2", name)]


@pytest.mark.parametrize("name", ["Planner", "Chat", ""])
def test_with_no_chapter_between_two_it_is_as_it_was(app, window, name):  # noqa: F811
    """A chapter deleted, a draft dropped, a project closed: Write with none open."""
    _open_at(app, window, name)
    _close_chapter(app, window)
    assert _ce(window) is None and _look(window) == name       # Hide ✕ is not undone by itself
    _click(app, window, "c1")
    assert _look(window) == name


@pytest.mark.parametrize("name", ["Feedback", ""])
def test_another_project_opens_with_the_panel_as_it_was(app, window, tmp_path, name):  # noqa: F811
    before, path = window.current_project, window.project_path
    _open_at(app, window, name)
    try:
        _load(app, window, _project(tmp_path))
        _click(app, window, "c1")
        assert window.current_project is not before and _look(window) == name
    finally:
        _load(app, window, path)


@pytest.mark.parametrize("name", ["Preview", "Chat", ""])
def test_a_chapter_of_another_subproject(app, window, tmp_path, name):  # noqa: F811
    import layout_capabilities as lc
    path = window.project_path
    try:
        project = lc.open_sample(window, tmp_path / "hybrid")
        other = project.subprojects[0]
        _settle(app)
        first = project.get_main_manuscript().chapters[0].id
        _click(app, window, first)
        _open_at(app, window, name)
        cid = other.manuscript.chapters[-1].id
        _click(app, window, cid, other.id)
        assert _ce(window).chapter.id == cid and _look(window) == name
        _click(app, window, first)
        assert _ce(window).chapter.id == first and _look(window) == name
    finally:
        _load(app, window, path)


# ── Away from Write, and back ──────────────────────────────────────────

@pytest.mark.parametrize("name", ["Planner", "Chat", ""])
def test_away_and_back_on_write_it_is_as_it_was(app, window, name):  # noqa: F811
    _open_at(app, window, name)
    _away(app, window)
    window.chat_side.hide_holder()                             # shut there: Write's is its own
    _settle(app)
    _click(app, window)
    assert _look(window) == name


@pytest.mark.parametrize("name", ["Feedback", ""])
def test_change_beside_another_screen_leaves_writes_panel_as_it_was(app, window, name):  # noqa: F811
    _open_at(app, window, name)
    _away(app, window)
    was = _look(window)
    assert was == (name or "Planner")                          # beside a screen it has its own
    window.chat_side.change_to("c1")
    _settle(app)
    assert _ce(window).chapter.id == "c1" and _look(window) == was
    _click(app, window)
    assert _look(window) == name


@pytest.mark.parametrize("chapter", ["c1", "c2"])               # another, and the one open already
def test_a_chapter_chosen_with_the_panel_in_sight_keeps_it_in_sight(app, window, chapter):  # noqa: F811
    _open_at(app, window, "")
    _away(app, window)
    panel_tabs.show(_ce(window).right_panel, "Chat")
    _settle(app)
    assert _look(window) == "Chat"
    _click(app, window, chapter)
    assert _ce(window).chapter.id == chapter and _look(window) == "Chat"


@pytest.mark.parametrize("name", ["Chat", ""])
def test_a_chapter_chosen_with_the_panel_shut_beside_a_screen_opens_as_write_was(app, window, name):  # noqa: F811
    _open_at(app, window, name)
    _away(app, window)
    window.chat_side.hide_holder()
    _settle(app)
    _click(app, window, "c1")
    assert _look(window) == name
