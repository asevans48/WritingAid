"""E.7b: the preview follows the typing and the cursor (``preview_live``),
from outside the typing's path, and changes nothing. The timers are driven,
never waited for, and nothing here is timed. Invented text; no model."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
for folder in ("tests", "scripts"):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / folder))

from PyQt6.QtGui import QTextCursor  # noqa: E402

from test_preview_tab import (LONG, _choose, _drawn, _long, _no_look_kept, _show, made)  # noqa: E402,F401
from test_panel_every_screen import (_away, _ce, _close_chapter, _gone, _no_boxes, _settle,  # noqa: E402,F401
                                     _window, app, window)
from src.export import preview_pages as pp  # noqa: E402
from src.ui import preview_live, preview_tab as pt  # noqa: E402


def _fire(timer) -> None:
    """What Qt does when the time is up."""
    assert timer.isActive()
    timer.stop()
    timer.timeout.emit()


def _to(ce, block: int) -> None:
    ce.editor.setTextCursor(QTextCursor(ce.editor.document().findBlockByNumber(block)))


def _in_view(ce) -> bool:
    sheet = ce.preview_tab.sheet
    top, bottom = sheet.block_y(sheet.page.anchors[ce.editor.textCursor().blockNumber()])
    at = sheet.verticalScrollBar().value()
    return at <= top and bottom <= at + sheet.viewport().height()


@pytest.fixture
def typed(app, window):  # noqa: F811
    """The long part open, Preview showing, the cursor at its start."""
    ce = _ce(window)
    _long(app, ce)
    _to(ce, 0)
    ce.preview_tab.live.stop()
    ce.preview_tab.live.place()
    yield ce


# ── The words ──────────────────────────────────────────────────────────

def test_typing_starts_one_timer_and_makes_one_page(app, typed, made):  # noqa: F811
    from PyQt6.QtTest import QTest
    live = typed.preview_tab.live
    assert live.timer.interval() == 800 and live.timer.isSingleShot()
    made.clear()
    QTest.keyClicks(typed.editor, "Words just typed. ")
    _settle(app)
    assert not made and live.timer.isActive()                         # nothing while typing
    _fire(live.timer)
    assert len(made) == 1 and "Words just typed. Paragraph 0." in _drawn(typed.preview_tab)
    _settle(app)
    assert len(made) == 1 and not live.timer.isActive()


def test_a_slow_page_waits_for_a_longer_stop(app, typed):  # noqa: F811
    from dataclasses import replace
    from src.ui import preview_live
    sheet, live = typed.preview_tab.sheet, typed.preview_tab.live
    sheet.page = replace(sheet.page, slow=True)
    typed.editor.insertPlainText("One. ")
    assert live.timer.isActive() and live.timer.interval() == preview_live.IDLE_MS > 800
    _fire(live.timer)                                                 # a quick page again
    typed.editor.insertPlainText("Two. ")
    assert live.timer.interval() == 800
    _fire(live.timer)
    assert "One. Two. Paragraph 0." in _drawn(typed.preview_tab)


def test_the_title_is_followed(app, typed):  # noqa: F811
    typed.title_edit.setPlainText("The Long Pier")
    _fire(typed.preview_tab.live.timer)
    assert "The Long Pier" in _drawn(typed.preview_tab)


def test_hidden_nothing_waits_and_it_is_made_once_on_showing(app, typed, made):  # noqa: F811
    tab, live = typed.preview_tab, typed.preview_tab.live
    typed.editor.insertPlainText("Before. ")
    assert live.timer.isActive()
    typed._show_right_panel(typed.planner_widget)
    _settle(app)
    assert not live.timer.isActive() and not live.cursor_timer.isActive()
    made.clear()
    typed.editor.insertPlainText("Hidden. ")
    _settle(app)
    assert not live.timer.isActive() and not live.cursor_timer.isActive() and not made
    _show(app, typed)
    assert len(made) == 1 and "Before. Hidden. " in _drawn(tab) and not live.timer.isActive()
    typed._hide_right_panel()
    typed.editor.insertPlainText("Shut. ")
    assert not live.timer.isActive()


def test_nothing_of_the_writers_changes(app, window, typed):  # noqa: F811
    doc = typed.editor.document()
    typed.editor.insertPlainText("One more. ")

    def state():
        return (typed.editor.toPlainText(), typed.editor.textCursor().position(),
                doc.availableUndoSteps(), doc.availableRedoSteps(), doc.isModified(),
                typed.chapter.content, typed.chapter.title, window.windowTitle(),
                typed.editor.verticalScrollBar().value())
    before = state()
    live = typed.preview_tab.live
    _fire(live.timer)
    live.place()
    _settle(app)
    assert state() == before
    doc.undo()
    assert typed.editor.toPlainText().startswith("Paragraph 0.")


# ── The place ──────────────────────────────────────────────────────────

@pytest.mark.parametrize("look", ["manuscript", "ebook", "print"])
def test_the_cursors_paragraph_is_in_view(app, typed, look):  # noqa: F811
    tab = typed.preview_tab
    _choose(app, tab, look)
    for block in (160, 238, 20, 0):
        _to(typed, block)
        _fire(tab.live.cursor_timer)                                  # moved, nothing typed
        assert _in_view(typed), block
    _to(typed, 120)
    typed.editor.insertPlainText("Typed here. ")
    _fire(tab.live.timer)
    assert _in_view(typed) and "Typed here." in _drawn(tab)
    _to(typed, 0)
    _fire(tab.live.cursor_timer if not tab.live.timer.isActive() else tab.live.timer)
    assert tab.sheet.verticalScrollBar().value() == 0                 # the heading with it


def test_what_is_in_view_is_not_moved(app, typed):  # noqa: F811
    tab = typed.preview_tab
    _to(typed, 120)
    _fire(tab.live.cursor_timer)
    at = tab.sheet.verticalScrollBar().value()
    _to(typed, 122)
    _fire(tab.live.cursor_timer)
    typed.editor.insertPlainText("A few words. ")
    _fire(tab.live.timer)
    assert at > 0 and tab.sheet.verticalScrollBar().value() == at


def test_a_scroll_by_the_writer_is_kept_until_another_paragraph(app, typed):  # noqa: F811
    from PyQt6.QtWidgets import QAbstractSlider
    tab = typed.preview_tab
    bar = tab.sheet.verticalScrollBar()
    _to(typed, 120)
    _fire(tab.live.cursor_timer)
    bar.triggerAction(QAbstractSlider.SliderAction.SliderToMaximum)
    chosen = bar.value()
    typed.editor.insertPlainText("Still this paragraph. ")
    _fire(tab.live.timer)
    assert not _in_view(typed) and abs(bar.value() - chosen) < 40     # (the page may be longer)
    _to(typed, 118)
    _fire(tab.live.cursor_timer if not tab.live.timer.isActive() else tab.live.timer)
    assert _in_view(typed)


def test_a_paragraph_taller_than_the_view_shows_the_cursors_part(app, window):  # noqa: F811
    ce = _ce(window)
    ce.editor.setPlainText("Short.\n\n" + "Mara ran to the pier and waited there. " * 900)
    tab = _show(app, ce)
    cursor = ce.editor.textCursor()
    cursor.movePosition(QTextCursor.MoveOperation.End)
    ce.editor.setTextCursor(cursor)
    _fire(tab.live.cursor_timer)
    bar = tab.sheet.verticalScrollBar()
    assert bar.value() > bar.maximum() * 0.8


def test_counts_that_differ_leave_it_where_it_is(app, typed, capsys):  # noqa: F811
    tab = typed.preview_tab
    sheet = tab.sheet
    page = sheet.page
    sheet.page = pp.Page(page.html, page.paper, page.header, page.anchors[:5])
    at = sheet.verticalScrollBar().value()
    _to(typed, 200)
    _fire(tab.live.cursor_timer)
    assert sheet.verticalScrollBar().value() == at and "[preview]" not in capsys.readouterr().out
    sheet.page = page


def test_the_rich_text_kept_is_followed_only_while_it_is_printed(app, typed):  # noqa: F811
    """Printed page: typed words make the kept formatting old, and the lines'
    places go with what is printed (Print's mend of 19 Dec)."""
    tab = typed.preview_tab
    old, typed.chapter.html_content = typed.chapter.html_content, typed.editor.toHtml()
    try:
        _choose(app, tab, "print")
        typed.editor.insertPlainText("New words. ")
        _to(typed, 200)
        _fire(tab.live.timer)
        number = tab.sheet.page.anchors[200]
        assert "New words." in _drawn(tab) and _in_view(typed)
        line = typed.editor.document().findBlockByNumber(200).text()
        assert tab.sheet.doc.findBlockByNumber(number).text() == line and line
    finally:
        typed.chapter.html_content = old


# ── Late and gone ──────────────────────────────────────────────────────

def test_another_part_opened_while_one_waits(app, window, typed, made):  # noqa: F811
    typed.editor.insertPlainText("Left behind. ")
    old = typed.preview_tab
    assert old.live.timer.isActive()
    made.clear()
    window.manuscript_editor.open_chapter("c1")
    _settle(app)
    new = _ce(window)
    assert [m[0] for m in made] == ["c1"] and "Low Tide" in _drawn(new.preview_tab)
    from PyQt6 import sip
    _gone(app)
    assert sip.isdeleted(old) or not old.live.timer.isActive()


def test_the_part_closed_while_one_waits_leaves_no_timer(app, window, typed, capsys):  # noqa: F811
    from PyQt6 import sip
    typed.editor.insertPlainText("Going. ")
    live = typed.preview_tab.live
    timer, cursor_timer = live.timer, live.cursor_timer
    assert timer.isActive()
    _close_chapter(app, window)
    _gone(app)
    _settle(app)
    for t in (timer, cursor_timer):
        assert sip.isdeleted(t) or not t.isActive()
    assert "[preview]" not in capsys.readouterr().out


def test_a_subproject_switched_while_one_waits(app, window, tmp_path, made):  # noqa: F811
    import layout_capabilities as lc
    before = window.current_project
    try:
        project = lc.open_sample(window, tmp_path / "hybrid")
        ce = _ce(window)
        _show(app, ce)
        ce.editor.insertPlainText("Waiting. ")
        assert ce.preview_tab.live.timer.isActive()
        made.clear()
        lc.open_part(window, project.subprojects[0].id)
        _settle(app)
        new = _ce(window)
        assert new.preview_tab.isVisible() and made                   # it stayed open, on the new part
        assert {m[0] for m in made} == {new.chapter.id}
    finally:
        window.current_project = before
        window._load_project_into_ui()
        from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
        _settle(app)


def test_beside_another_screen_it_follows_too(app, window, typed):  # noqa: F811
    _away(app, window)
    tab = typed.preview_tab
    assert tab.isVisible()
    typed.title_edit.setPlainText("Renamed Away")
    _fire(tab.live.timer)
    assert "Renamed Away" in _drawn(tab)


def test_the_wait_is_one_figure():
    assert preview_live.WAIT_MS == 800 and pt.refresh
    assert len(LONG.split("\n")) == 239


# ── Nothing is stored ──────────────────────────────────────────────────

@pytest.mark.parametrize("name", ["hybrid", "novel_novellas", "novel_plain"])
def test_a_project_from_before_is_byte_for_byte_after_following(app, window, tmp_path, name):  # noqa: F811
    """The same words typed and taken out again, with the Preview following and
    with Chat showing: the same file, and no other file made."""
    import shutil
    from src.models.project import WriterProject
    from test_screen_rows import BEFORE_J, _unstamped
    shutil.copytree(BEFORE_J / name, tmp_path / name)
    path = next((tmp_path / name).glob("*.writerproj"))
    before, saved = window.current_project, []
    try:
        for followed in (False, True):
            p = window.current_project = WriterProject.load_project(str(path))
            window._load_project_into_ui()
            from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
            window.manuscript_editor.chapter_list.setCurrentRow(0)
            _settle(app)
            ce = _ce(window)
            ce._show_right_panel(ce.preview_tab if followed else ce.chat_page)
            _settle(app)
            ce.editor.insertPlainText("x")
            if followed:
                _fire(ce.preview_tab.live.timer)
            ce.editor.textCursor().deletePreviousChar()
            if followed:
                _fire(ce.preview_tab.live.timer)
            ce._hide_right_panel()
            window.manuscript_editor._flush_current_chapter()
            p.save_project(str(path))
            saved.append((_unstamped(path), sorted(f.name for f in path.parent.iterdir())))
    finally:
        window.current_project = before
        window._load_project_into_ui()
        from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
        _settle(app)
    assert saved[0] == saved[1]
