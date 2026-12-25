"""E.7: the side panel's Preview tab (``preview_tab``, ``preview_sheet``): it
draws the part the panel names, only while it can be seen, and changes nothing
in the editor or the project. Invented text; no model; no dialog is opened."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
for folder in ("tests", "scripts"):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / folder))

from PyQt6.QtCore import QEvent, QPointF, Qt, QUrl  # noqa: E402
from PyQt6.QtGui import QMouseEvent, QTextCursor  # noqa: E402

from test_panel_every_screen import (_away, _ce, _close_chapter, _gone, _no_boxes, _settle,  # noqa: E402,F401
                                     _tabs, _window, app, window)
from src.export import preview_pages as pp  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.ui import panel_tabs, preview_sheet, preview_tab as pt, ui_kit  # noqa: E402

TABS = ["Preview", "Planner", "Feedback", "Chat"]
LONG = "\n\n".join(f"Paragraph {i}. Mara ran to the pier, where Dr. Voss waited with the letter "
                   "and said nothing about the boat." for i in range(120))


@pytest.fixture(autouse=True)
def _no_look_kept():
    for kind in ("novel", "podcast", "journalism"):
        ui_kit._settings().remove(pt.LOOK_KEY + kind)
    yield
    for kind in ("novel", "podcast", "journalism"):
        ui_kit._settings().remove(pt.LOOK_KEY + kind)


@pytest.fixture
def made(monkeypatch):
    """Every page made: (the part's id, the look, its words)."""
    calls, real = [], pp.page

    def page(project, scope, chapter, look):
        calls.append((chapter.id, look, chapter.content))
        return real(project, scope, chapter, look)
    monkeypatch.setattr(pp, "page", page)
    return calls


def _show(app, ce):
    ce._show_right_panel(ce.preview_tab)
    _settle(app)
    return ce.preview_tab


def _drawn(tab) -> str:
    return "\n".join(preview_sheet.words_on(tab.sheet))


def _long(app, ce):
    ce.editor.setPlainText(LONG)
    return _show(app, ce)


def _choose(app, tab, key):
    i = [x.key for x in tab.looks].index(key)
    tab.chooser.setCurrentIndex(i)
    tab.chooser.activated.emit(i)
    _settle(app)


# ── The tab ────────────────────────────────────────────────────────────

def test_preview_is_the_first_of_four_tabs_everywhere(app, window):  # noqa: F811
    ce = _ce(window)
    assert _tabs(ce.right_panel) == TABS == list(panel_tabs.names())
    _away(app, window)
    assert _tabs(ce.right_panel) == TABS == _tabs(window.chat_side.holder)


def test_the_panel_first_opens_on_preview_and_after_that_on_the_last_used(app, window):  # noqa: F811
    ui_kit._settings().remove(panel_tabs.KEY)
    window.manuscript_editor.open_chapter("c1")
    _settle(app)
    ce = _ce(window)
    ce._toggle_side_panel()
    _settle(app)
    assert panel_tabs.current(ce.right_panel) == "Preview" and "Low Tide" in _drawn(ce.preview_tab)
    ce._show_right_panel(ce.planner_widget)
    window.manuscript_editor.open_chapter("c2")
    _settle(app)
    assert panel_tabs.current(_ce(window).right_panel) == "Planner"


def test_another_part_opened_is_the_one_drawn(app, window):  # noqa: F811
    ce = _ce(window)
    assert "The Pier" in _drawn(_show(app, ce))
    window.manuscript_editor.open_chapter("c1")
    _settle(app)
    other = _ce(window)
    assert other is not ce and other.side_panel_open() and other.preview_tab.isVisible()
    assert "Low Tide" in _drawn(other.preview_tab)


def test_change_away_from_write_is_followed(app, window):  # noqa: F811
    _show(app, _ce(window))
    _away(app, window)
    assert "The Pier" in _drawn(_ce(window).preview_tab)
    window.chat_side.change_to("c1")
    _settle(app)
    new = _ce(window)
    assert new.right_panel.parentWidget() is window.chat_side.box
    assert new.preview_tab.isVisible() and "Low Tide" in _drawn(new.preview_tab)


def test_with_no_part_open_one_line_says_how(app, window):  # noqa: F811
    _show(app, _ce(window))
    _close_chapter(app, window)
    _away(app, window)
    holder = window.chat_side.holder
    holder.setCurrentWidget(holder.preview_page)
    _settle(app)
    assert holder.preview_page.label.text() == "Open a chapter to see it here"
    assert holder.preview_page.label.isVisible()


def test_a_subproject_switched_to_is_drawn_in_its_own_kind(app, window, tmp_path, made):  # noqa: F811
    import layout_capabilities as lc
    project, before = window.current_project, window.current_project
    try:
        project = lc.open_sample(window, tmp_path / "hybrid")
        _show(app, _ce(window))
        first = made[-1]
        podcast = project.subprojects[0]                              # kind_samples.HYBRID
        lc.open_part(window, podcast.id)
        ce = _ce(window)
        tab = _show(app, ce)
        assert pk.kind_of(project, podcast.id) == "podcast" and pt.scope_of(ce) == podcast.id and made[-1] != first
        assert made[-1][2] == ce.editor.toPlainText()
        assert [x.name for x in tab.looks] == [x.name for x in pp.looks(project, podcast.id)]
    finally:
        window.current_project = before
        window._load_project_into_ui()
        from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
        _settle(app)


# ── When it is made ────────────────────────────────────────────────────

def test_made_when_shown_and_not_while_hidden(app, window, made):  # noqa: F811
    ce = _ce(window)
    _settle(app)
    made.clear()
    ce.editor.insertPlainText("Hidden words. ")
    _settle(app)
    assert pt.refresh(ce.preview_tab) is False and not made           # shut: nothing
    tab = _show(app, ce)
    assert len(made) == 1 and "Hidden words." in _drawn(tab)
    laid = tab.sheet.laid_out
    ce._show_right_panel(ce.planner_widget)                           # another tab in front
    _settle(app)
    assert pt.refresh(tab) is False and len(made) == 1
    tab = _show(app, ce)
    assert len(made) == 2 and tab.sheet.laid_out == laid                 # the same: not laid out again


def test_nothing_of_the_writers_changes(app, window):  # noqa: F811
    ce = _ce(window)
    ce.editor.insertPlainText("One more. ")
    doc, cursor = ce.editor.document(), ce.editor.textCursor()
    cursor.setPosition(7)
    ce.editor.setTextCursor(cursor)
    me = window.manuscript_editor

    def state():
        return (ce.editor.toPlainText(), ce.editor.textCursor().position(), doc.availableUndoSteps(),
                doc.isModified(), ce.chapter.content, ce.chapter.title,
                getattr(window, "_unsaved_changes", None), window.windowTitle(), me.isWindowModified())
    before = state()
    tab = _show(app, ce)
    for key in ("ebook", "print", "manuscript"):
        _choose(app, tab, key)
    ce._hide_right_panel()
    assert state() == before


def test_a_page_made_again_keeps_its_place(app, window):  # noqa: F811
    ce = _ce(window)
    tab = _long(app, ce)
    bar = tab.sheet.verticalScrollBar()
    assert bar.maximum() > 1500
    bar.setValue(1200)
    end = QTextCursor(ce.editor.document())                           # not where the writer's cursor is
    end.movePosition(QTextCursor.MoveOperation.End)
    end.insertText("\n\nThe end.")
    assert pt.refresh(tab) and bar.value() == 1200 and "The end." in _drawn(tab)
    _choose(app, tab, "ebook")
    assert bar.value() == 0                                           # another look: from its top


# ── The look and the export ────────────────────────────────────────────

def test_each_look_can_be_chosen_and_is_kept_for_the_kind(app, window, monkeypatch):  # noqa: F811
    from src.data import publishing_goal as pg
    ce = _ce(window)
    tab = _show(app, ce)
    assert tab.look().key == "manuscript" and tab.chooser.count() == 3
    monkeypatch.setattr(pg, "route_for", lambda *_a: "self")
    assert pt.refresh(tab) and tab.look().key == "ebook"              # none chosen: the route's
    for key in ("print", "manuscript", "ebook"):
        _choose(app, tab, key)
        assert tab.look().key == key and ui_kit._settings().value(pt.LOOK_KEY + "novel") == key
        assert tab.chooser.toolTip() == tab.look().tip
        assert (tab.sheet.page.paper is None) == (key == "ebook")
    monkeypatch.setattr(pg, "route_for", lambda *_a: "agent")
    window.manuscript_editor.open_chapter("c1")
    _settle(app)
    assert _ce(window).preview_tab.look().key == "ebook"              # kept for the next part


def test_export_calls_what_the_menu_calls(app, window, monkeypatch):  # noqa: F811
    asked = []
    monkeypatch.setattr(type(window), "_export_manuscript", lambda self, what: asked.append(what))
    monkeypatch.setattr(type(window), "_print_current_chapter", lambda self: asked.append("print"))
    tab = _show(app, _ce(window))
    for key, word in (("manuscript", "Export…"), ("ebook", "Export…"), ("print", "Print…")):
        _choose(app, tab, key)
        assert word in tab.export.text()
        tab.export.linkActivated.emit("open")
    assert asked == ["publisher", "kindle", "print"]
    _away(app, window)                                                # the same beside another screen
    _ce(window).preview_tab.export.linkActivated.emit("open")
    assert asked[-1] == "print" and len(asked) == 4


# ── The sheet ──────────────────────────────────────────────────────────

def test_the_pages_have_the_papers_shape_and_the_count_is_honest(app, window):  # noqa: F811
    tab = _long(app, _ce(window))
    sheet = tab.sheet
    size = sheet._sheet()
    assert abs(size.width() / size.height() - 612 / 792) < 0.001
    assert sheet.page_count() > 5 and tab.count.text() == f"page 1 of about {sheet.page_count()}"
    sheet.verticalScrollBar().setValue(sheet.verticalScrollBar().maximum())
    assert tab.count.text() == f"page {sheet.page_count()} of about {sheet.page_count()}"
    _choose(app, tab, "print")
    assert tab.count.text() == f"page 1 of {sheet.page_count()}"
    _choose(app, tab, "ebook")
    assert not tab.count.isVisible() and sheet.page_count() == 0
    for key in ("ebook", "print", "manuscript"):
        _choose(app, tab, key)
        picture = sheet.grab().toImage()
        ink = sum(picture.pixelColor(x, y).lightness() < 90
                  for x in range(20, picture.width() - 20, 3) for y in range(0, picture.height(), 3))
        assert ink > 20, key                                          # words, on the sheet


def test_the_margins_go_first_and_every_line_can_be_reached(app, window):  # noqa: F811
    """LF.3: the margins go before the lines. LF.8b: the words are never under
    10 px, so a panel too narrow for a line starts at the line and says, with
    a bar, that there is more of it to the right."""
    sheet = _long(app, _ce(window)).sheet
    for width in (280, 340, 420, 700, 1400):
        sheet.setFixedWidth(width)
        _settle(app)
        room = sheet.viewport().width()
        lines = 468 * sheet._scale                                    # a line, edge to edge
        assert sheet._scale * 12 >= preview_sheet.LEAST_PX - 1e-6     # never too small to read
        side = sheet.horizontalScrollBar()
        wider = sheet._sheet().width() + 2 * preview_sheet.PAD - room
        assert side.maximum() == max(0, round(wider))
        start = preview_sheet.PAD + 72 * sheet._scale - side.value()
        assert start >= 0                                             # each line begins in sight
        if lines > room:
            assert width < 420 and side.isVisible()                   # and says it goes on
            at = side.value()
            side.setValue(side.maximum())
            assert preview_sheet.PAD + 72 * sheet._scale - side.value() + lines <= room + 1
            side.setValue(at)                                         # back, as the writer would
        else:
            assert not side.isVisible()                               # nothing asks to be scrolled to
            assert start + lines <= room + 1
            assert abs(side.value() - side.maximum() / 2) <= 1        # the two margins are cut alike


def test_text_can_be_selected_and_copied(app, window):  # noqa: F811
    from PyQt6.QtTest import QTest
    tab = _long(app, _ce(window))
    sheet = tab.sheet
    sheet.show_page(sheet.page)
    cursor = sheet.doc.find("Paragraph 9.")
    top, bottom = sheet.block_y(cursor.blockNumber())
    sheet.verticalScrollBar().setValue(int(top) - 60)
    box = sheet.doc.documentLayout().blockBoundingRect(cursor.block())
    y = (top + bottom) / 2 - sheet.verticalScrollBar().value()

    def mouse(kind, x, y, buttons):
        at = QPointF(x, y)
        return QMouseEvent(kind, at, sheet.viewport().mapToGlobal(at), Qt.MouseButton.LeftButton,
                           buttons, Qt.KeyboardModifier.NoModifier)
    assert box.height() > 0
    left, down = Qt.MouseButton.LeftButton, sheet.viewport()
    sheet.mousePressEvent(mouse(QEvent.Type.MouseButtonPress, 5, top - sheet.verticalScrollBar().value() + 3,
                                left))
    sheet.mouseMoveEvent(mouse(QEvent.Type.MouseMove, down.width() - 5, y + 6, left))
    assert sheet.selected().startswith("Paragraph 9. Mara")
    assert tab.ce.editor.textCursor().hasSelection() is False
    QTest.keyClick(sheet, Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier)
    app.processEvents()
    assert app.clipboard().text() == sheet.selected()
    before = _drawn(tab)
    QTest.keyClicks(sheet, "typed")
    assert _drawn(tab) == before


def test_no_link_opens_and_nothing_is_loaded(app, window, monkeypatch):  # noqa: F811
    from PyQt6.QtGui import QDesktopServices
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda *_a: pytest.fail("a link was opened"))
    tab = _show(app, _ce(window))
    sheet = tab.sheet
    page = pp.Page('<html><body><p><a href="https://example.org/x">A link</a> '
                   '<img src="file:///etc/hosts"></p></body></html>', None, None, [0])
    sheet.show_page(page)
    assert sheet.doc.loadResource(2, QUrl("file:///etc/hosts")) is None
    at = QPointF(40, 30)
    for kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease):
        app.sendEvent(sheet.viewport(), QMouseEvent(
            kind, at, sheet.viewport().mapToGlobal(at), Qt.MouseButton.LeftButton,
            Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))
    assert "A link" in "\n".join(preview_sheet.words_on(sheet))
    tab._part = None
    pt.refresh(tab)


def test_the_part_closed_while_the_tab_shows_raises_nothing(app, window, capsys):  # noqa: F811
    ce = _ce(window)
    tab = _show(app, ce)
    tab.ask()                                                         # and one is waiting
    _close_chapter(app, window)
    _gone(app)
    _settle(app)
    assert pt.refresh(tab) is False
    assert "[preview]" not in capsys.readouterr().out


def test_a_page_that_cannot_be_made_says_so_and_comes_back(app, window, monkeypatch, capsys):  # noqa: F811
    tab = _show(app, _ce(window))

    def broken(*_a):
        raise RuntimeError("invented")
    with monkeypatch.context() as m:
        m.setattr(pp, "page", broken)
        assert pt.refresh(tab) is False
    assert tab.failed.isVisible() and not tab.sheet.isVisible()
    assert "invented" in capsys.readouterr().out
    pt.refresh(tab)
    assert tab.sheet.isVisible() and not tab.failed.isVisible()


@pytest.mark.parametrize("width", [300, 340, 420])
def test_the_head_fits_a_narrow_panel(app, window, width):  # noqa: F811
    ce = _ce(window)
    tab = _show(app, ce)
    ce.right_panel.setFixedWidth(width)
    try:
        _settle(app)
        for key in ("manuscript", "print"):
            _choose(app, tab, key)
            for part in (tab.show_as, tab.export):
                assert part.width() >= part.sizeHint().width() - 1, key
            assert tab.chooser.width() >= tab.chooser.sizeHint().width() - 1
            assert tab.export.geometry().right() <= tab.width()
    finally:
        ce.right_panel.setMinimumWidth(300)
        ce.right_panel.setMaximumWidth(16777215)


# ── Nothing is stored ──────────────────────────────────────────────────

@pytest.mark.parametrize("name", ["hybrid", "novel_novellas", "novel_plain"])
def test_a_project_from_before_is_byte_for_byte_with_the_preview(app, window, tmp_path, name):  # noqa: F811
    """Opened, its first part drawn in each look (or only its panel opened),
    saved: the same file, and no other file made."""
    from src.models.project import WriterProject
    from test_screen_rows import BEFORE_J, _unstamped
    shutil.copytree(BEFORE_J / name, tmp_path / name)
    path = next((tmp_path / name).glob("*.writerproj"))
    before, saved = window.current_project, []
    try:
        for drawn in (False, True):
            p = window.current_project = WriterProject.load_project(str(path))
            window._load_project_into_ui()
            from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
            window.manuscript_editor.chapter_list.setCurrentRow(0)
            _settle(app)
            ce = _ce(window)
            ce._show_right_panel(ce.preview_tab if drawn else ce.chat_page)
            _settle(app)
            if drawn:
                assert _drawn(ce.preview_tab)
                for look in list(ce.preview_tab.looks):
                    _choose(app, ce.preview_tab, look.key)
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
