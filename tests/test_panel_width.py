"""S.27: the side panel opens at 20 % of the window (``src/ui/panel_width.py``),
never under its 300 px minimum; the page gets the rest; a width the writer
drags is kept while the app is open. Counted, never timed; invented text."""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

TEXT = "Mara Venn walked to the harbour. The rain came in slow and grey across the water."


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance()


@pytest.fixture
def editor(app, monkeypatch):
    from src.utils import proofing
    monkeypatch.setattr(proofing.LanguageToolEngine, "ensure_started", lambda self: False)
    from src.models.project import Chapter, WriterProject
    from src.ui.manuscript_editor import ChapterEditor
    project = WriterProject(name="Sample")
    project.manuscript.chapters.append(Chapter(id="c1", number=1, title="Chapter 1", content=TEXT))
    ce = ChapterEditor(project.manuscript.chapters[0], project=project)
    yield ce
    from PyQt6 import sip
    if not sip.isdeleted(ce):
        ce.close()
        sip.delete(ce)


def _open_at(app, ce, width):
    ce.resize(width, 600 if width == 1024 else 900)
    ce.show()
    app.processEvents()
    ce._show_right_panel(ce.chat_page)
    app.processEvents()
    return ce.main_splitter.sizes()


@pytest.mark.parametrize("width", [1024, 1440, 1920])
def test_the_panel_opens_at_a_fifth_of_the_window_or_its_minimum(app, editor, width):
    splitter = editor.main_splitter
    page, panel = _open_at(app, editor, width)
    assert editor.right_panel.minimumWidth() == 300
    assert panel == max(300, round(width * 0.20))         # 1024: 300; 1440: 300; 1920: 384
    assert page + panel + splitter.handleWidth() == splitter.width()   # the page has the rest


def test_a_width_the_writer_drags_is_kept_when_the_panel_reopens(app, editor):
    splitter = editor.main_splitter
    page, panel = _open_at(app, editor, 1920)
    assert panel == 384
    splitter.moveSplitter(splitter.width() - 600 - splitter.handleWidth(), 1)   # dragged wider
    app.processEvents()
    dragged = splitter.sizes()[1]
    assert dragged == 600
    editor._show_right_panel(editor.planner_widget)       # another tab, already open: no jump
    assert splitter.sizes()[1] == dragged
    editor._hide_right_panel()
    assert not editor.side_panel_open()
    editor._toggle_side_panel()                           # ◧ Panel reopens it at the dragged width
    app.processEvents()
    assert editor.side_panel_open() and splitter.sizes()[1] == dragged


def test_dragged_shut_is_not_kept_as_a_width(app, editor):
    _open_at(app, editor, 1920)
    editor.main_splitter.setSizes([1920, 0])              # dragged all the way shut
    editor._on_splitter_moved()
    assert not editor.side_panel_open()
    editor._show_right_panel()
    app.processEvents()
    assert editor.main_splitter.sizes()[1] == 384         # the start again, not 0


# ── S.27b: the width is the window's, from chapter to chapter and project to project ──

def _settle(app, n=4):
    for _ in range(n):
        app.processEvents()


def _gone(app, win=None):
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


def _saved(folder, name, n=3):
    from src.models.project import Chapter, Manuscript, WriterProject
    p = WriterProject(name=name, manuscript=Manuscript(title=name))
    p.manuscript.chapters = [Chapter(id=f"c{i}", number=i, title=f"Part {i}", content=TEXT)
                             for i in range(1, n + 1)]
    path = folder / f"{name}.writerproj"
    p.save_project(str(path))
    return path


def _load(app, win, path):
    from src.models.project import WriterProject
    win.current_project = WriterProject.load_project(str(path))
    win.current_project.project_path = str(path)
    win._load_project_into_ui()
    win.project_path = path
    _settle(app)


@pytest.fixture
def window(app, tmp_path, monkeypatch):
    import pwd
    from pathlib import Path
    if Path.home() == Path(pwd.getpwuid(os.getuid()).pw_dir):
        pytest.skip("needs HOME set to a scratch folder (the main window reads settings)")
    from PyQt6.QtWidgets import QMessageBox, QToolTip
    from src.ui import screen_groups as sg
    from src.ui.main_window import MainWindow
    from src.utils import proofing
    monkeypatch.setattr(proofing.LanguageToolEngine, "ensure_started", lambda self: False)
    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(
            lambda *a, **k: QMessageBox.StandardButton.No))
    monkeypatch.setattr(MainWindow, "_startup_load_project", lambda self: None)
    monkeypatch.setattr(MainWindow, "_confirm_unsaved_changes", lambda self: True)
    monkeypatch.setattr(MainWindow, "_update_project_summary", lambda self: None)
    style, tips = app.styleSheet(), QToolTip.palette()
    _gone(app)
    win = MainWindow()
    win.resize(1920, 1080)
    win.show()
    _load(app, win, _saved(tmp_path, "Harbour"))
    win.manuscript_editor.open_chapter("c1")
    sg.show(win, win.manuscript_editor)
    _settle(app)
    yield win
    sg.bring_all_back(win)
    for timer in ("_autosave_timer", "_video_studio_autosave_timer"):
        try:
            getattr(win, timer).stop()
        except Exception:
            pass
    from src.ui import background
    background.wait_all(10000)
    win.hide()
    _gone(app, win)
    app.setStyleSheet(style)
    QToolTip.setPalette(tips)


def _panel(win):
    ce = win.manuscript_editor.current_chapter_editor
    assert ce is not None and ce.side_panel_open()
    return ce.main_splitter.sizes()[1]


@pytest.mark.parametrize("drag", [0, 600])
def test_the_panel_keeps_its_width_from_chapter_to_chapter_and_project_to_project(
        app, window, tmp_path, drag):
    """The writer, 23 Dec: "hitting next or previous causes the chat to
    enlarge." Opened at its start width, or dragged to 600 px, the panel has
    the same width after Next, Prev, another chapter and another project."""
    me = window.manuscript_editor
    ce = me.current_chapter_editor
    ce._show_right_panel(ce.chat_page)
    _settle(app)
    if drag:
        splitter = ce.main_splitter
        splitter.moveSplitter(splitter.width() - drag - splitter.handleWidth(), 1)
        _settle(app)
    width = _panel(window)
    assert width == (drag or 384)                     # 20 % of 1920, or the width dragged
    seen = {}
    me._go_next_chapter(); _settle(app)
    seen["next"] = (me.current_chapter_editor.chapter.id, _panel(window))
    me._go_prev_chapter(); _settle(app)
    seen["prev"] = (me.current_chapter_editor.chapter.id, _panel(window))
    me.open_chapter("c3"); _settle(app)
    seen["another"] = (me.current_chapter_editor.chapter.id, _panel(window))
    _load(app, window, _saved(tmp_path, "Lighthouse"))
    me.open_chapter("c2"); _settle(app)
    ce = me.current_chapter_editor
    if not ce.side_panel_open():                      # a new project: the panel opened again
        ce._show_right_panel(ce.chat_page)
        _settle(app)
    seen["project"] = (ce.chapter.id, _panel(window))
    assert seen == {"next": ("c2", width), "prev": ("c1", width),
                    "another": ("c3", width), "project": ("c2", width)}


# ── LF.13: the dragged width comes back at the app's next start ─────────

def _kept():
    from src.ui import panel_width, ui_kit
    return ui_kit._settings().value(panel_width.KEY)


def _drag(app, ce, width):
    splitter = ce.main_splitter
    splitter.moveSplitter(splitter.width() - width - splitter.handleWidth(), 1)
    keeper = ce.window()._panel_width_keeper
    assert keeper.isActive()
    keeper.stop()
    keeper.timeout.emit()                                 # the divider has come to rest


def _new_editor():
    from src.models.project import Chapter, WriterProject
    from src.ui.manuscript_editor import ChapterEditor
    project = WriterProject(name="Another")
    project.manuscript.chapters.append(Chapter(id="c1", number=1, title="Chapter 1", content=TEXT))
    return ChapterEditor(project.manuscript.chapters[0], project=project)


@pytest.fixture
def next_start(app, editor):
    """Another window, as after the app was closed and opened again."""
    ce = _new_editor()
    yield ce
    ce.close()
    ce.deleteLater()


def test_a_dragged_width_is_there_at_the_next_start(app, editor, next_start):
    _open_at(app, editor, 1920)
    _drag(app, editor, 600)
    editor.close()
    assert _open_at(app, next_start, 1920)[1] == 600


def test_nothing_is_written_until_the_divider_is_dragged(app, editor, next_start):
    from src.ui import panel_width
    _open_at(app, editor, 1920)
    editor._show_right_panel(editor.planner_widget)
    editor._hide_right_panel()
    editor._toggle_side_panel()
    editor.resize(1440, 900)
    app.processEvents()
    editor.close()
    assert _kept() is None and not hasattr(editor, panel_width.KEEPER)
    assert _open_at(app, next_start, 1920)[1] == 384


@pytest.mark.parametrize("width, panel", [
    (1920, 600), (1440, 450), (1024, 320),                # the same share of each: 600 of 1,920
    (900, 300)])                                          # never under its minimum
def test_a_smaller_window_looks_the_same(app, editor, next_start, width, panel):
    _open_at(app, editor, 1920)
    _drag(app, editor, 600)
    assert _open_at(app, next_start, width)[1] == panel


def test_a_very_wide_panel_leaves_the_page_its_room(app, editor, next_start):
    from src.ui import panel_width
    _open_at(app, editor, 1920)
    _drag(app, editor, 1400)
    page, panel = _open_at(app, next_start, 1024)
    assert panel == 1024 - panel_width.PAGE
    assert page + next_start.main_splitter.handleWidth() == panel_width.PAGE


@pytest.mark.parametrize("nonsense", ["wide", "", "0", 0, -0.3, 1, 600, "nan", "inf", [1, 2], None])
def test_a_figure_that_makes_no_sense_is_ignored(app, editor, nonsense):
    from src.ui import panel_width, ui_kit
    ui_kit._settings().setValue(panel_width.KEY, nonsense)
    assert _open_at(app, editor, 1920)[1] == 384


def test_dragged_shut_leaves_what_was_remembered(app, editor):
    _open_at(app, editor, 1920)
    _drag(app, editor, 600)
    before = _kept()
    editor.main_splitter.moveSplitter(1500, 1)            # on the way to the edge
    editor.main_splitter.setSizes([1920, 0])
    editor._on_splitter_moved()
    assert not editor._panel_width_keeper.isActive() and _kept() == before


def test_the_remembered_width_holds_from_chapter_to_chapter(app, window):
    """The main window, never dragged in this run: the next chapter's editor is asked
    for its width before it has been laid out (S.27b)."""
    from src.ui import panel_width, ui_kit
    me = window.manuscript_editor
    me.current_chapter_editor._hide_right_panel()
    ui_kit._settings().setValue(panel_width.KEY, 600 / 1920)
    me.current_chapter_editor._show_right_panel(me.current_chapter_editor.chat_page)
    _settle(app)
    seen = [_panel(window)]
    for go in (me._go_next_chapter, me._go_prev_chapter, lambda: me.open_chapter("c3")):
        go()
        _settle(app)
        seen.append(_panel(window))
    assert seen == [600] * 4


# ── LF.3: at its narrowest nothing in it is cut off ──────────────────────

@pytest.fixture
def styled(app, monkeypatch):
    """The app's own sheet: without it a button, a field or a frame has none
    of the padding that made the Planner too wide."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    from src.ui import fonts, styles
    from src.utils import proofing
    monkeypatch.setattr(proofing.LanguageToolEngine, "ensure_started", lambda self: False)
    before, font = app.styleSheet(), app.font()
    fonts.apply(app)                                    # as main.py and the harness
    app.setStyleSheet(styles.get_modern_style())
    yield
    app.setStyleSheet(before)
    app.setFont(font)


def _planned(app, height):
    import harness_planner
    from src.models.project import Chapter, WriterProject
    from src.ui.manuscript_editor import ChapterEditor
    project = WriterProject(name="Sample")
    project.manuscript.chapters.append(Chapter(id="c1", number=1, title="Chapter 1", content=TEXT))
    ce = ChapterEditor(harness_planner.chapter(project), project=project)
    ce.resize(1024, height)
    ce.show()
    ce._show_right_panel(ce.planner_widget)
    _settle(app)
    assert ce.right_panel.width() == 300
    return ce


@pytest.mark.parametrize("height", [600, 900])          # with a scroll bar beside it, and without
def test_nothing_in_the_panel_is_cut_off_at_300_px(app, styled, height):
    import harness_panel_fit
    import harness_planner
    from src.ai.companion import Note
    ce = _planned(app, height)
    cut = {}

    def look(name):
        _settle(app)
        found = harness_panel_fit.cut_off(ce.right_panel.currentWidget())
        if found:
            cut[name] = found
    try:
        planner = ce.planner_widget
        seen = set()
        for name in harness_planner.SCREENS:
            harness_planner.show(planner, name)
            seen.add(planner.tab_widget.currentIndex())
            if name == "planner_ask":
                harness_planner.offer(planner)
            look(name)
        assert seen == set(range(planner.tab_widget.count()))            # every tab was looked at
        ce.companion.panel.set_notes([Note("pov", "The point of view slips to Voss here.", 0, "He said.")])
        for name, tab in (("feedback", ce.feedback_widget), ("preview", ce.preview_tab),
                          ("chat", ce.chat_page)):
            ce._show_right_panel(tab)
            look(name)
        assert cut == {}
    finally:
        ce.close()
        ce.deleteLater()
        _settle(app)


@pytest.mark.parametrize("height", [600, 900])
def test_feedback_fits_at_300_px_with_every_section_open(app, styled, monkeypatch, height):
    """LF.13: something in each section, a long suggestion on the card, and all of it
    open: no sideways bar, and no part past the panel's edge. Nocturne's in
    ``test_can_be_seen.py``."""
    import harness_feedback_open as full
    import harness_panel_fit
    from src.ui import companion_views
    ce = _planned(app, height)
    try:
        full.fill(ce, monkeypatch.setattr)
        _settle(app)
        assert ce.right_panel.width() == 300 and full.shut(ce) == []
        seen, cut = [], {}
        for name in full.steps(ce):
            _settle(app)
            seen.append(name)
            found = harness_panel_fit.cut_off(ce.right_panel.currentWidget())
            sideways = ce.feedback_widget.scroll.horizontalScrollBar().maximum()
            if found or sideways:
                cut[name] = (sideways, found)
        assert len(seen) == 4 and cut == {}
        card = ce.companion.queue.card
        assert card.dismiss_btn.text() == "It's fine"               # shorter words, not a wider panel
        assert card.dismiss_btn.toolTip().startswith("Not a problem")
        assert card.option_text() == full.LONG and card.options.lineEdit().cursorPosition() == 0
    finally:
        companion_views.forget()
        ce.close()
        ce.deleteLater()
        _settle(app)


@pytest.mark.parametrize("model", [False, True])
@pytest.mark.parametrize("height", [600, 900])
def test_an_empty_plan_fits_at_300_px_and_can_all_be_seen(app, styled, monkeypatch, height, model):
    """LF.4: the words and the second line are whole. LF.7: and the buttons under
    the list and both sections' names are in view, with nothing to scroll."""
    import harness_panel_fit
    from src.models.project import Chapter, WriterProject
    from src.ui import planner_empty
    from src.ui.manuscript_editor import ChapterEditor
    monkeypatch.setattr(planner_empty, "model_set", lambda _planner: model)
    ce = ChapterEditor(Chapter(id="c1", number=1, title="Chapter 1", content=TEXT * 3),
                       project=WriterProject(name="Sample"))
    try:
        ce.resize(1024, height)
        ce.show()
        ce._show_right_panel(ce.planner_widget)
        _settle(app)
        assert ce.right_panel.width() == 300
        assert harness_panel_fit.cut_off(ce.right_panel.currentWidget()) == []
        empty = planner_empty.shown(ce.planner_widget)
        for part in (empty.what, empty.other):
            assert part.isVisible() and part.height() >= part.heightForWidth(part.width())
        room = ce.planner_widget.outline_panel._checklist_scroll
        assert room.verticalScrollBar().maximum() == 0             # none of it is scrolled away
        planner = ce.planner_widget
        for part in (planner.add_event_btn, planner.outline_from_text_btn, planner.plan_more_btn,
                     planner.arc_section.header, planner.ai_toggle_btn):
            assert part.visibleRegion().boundingRect().size() == part.size(), part.text()
    finally:
        ce.close()
        ce.deleteLater()
        _settle(app)


def test_a_beats_title_has_a_line_of_its_own_only_where_the_card_is_narrow(app, styled):
    import harness_planner
    ce = _planned(app, 900)
    try:
        card = ce.planner_widget.outline_panel.cards()[1]
        title = card.title_input
        assert title.y() > card.up_btn.geometry().bottom() and title.width() > 150
        assert title.is_cut() and title.text() == harness_planner.LONG      # shortened as drawn only
        ce.main_splitter.setSizes([424, 600])
        _settle(app)
        assert title.y() < card.up_btn.geometry().bottom() and title.geometry().right() <= card.up_btn.x()
        assert not title.is_cut()
        ce.main_splitter.setSizes([724, 300])
        _settle(app)
        assert title.y() > card.up_btn.geometry().bottom()
    finally:
        ce.close()
        ce.deleteLater()
        _settle(app)


def test_the_planners_buttons_are_side_by_side_at_300_px_in_whole_words(app, styled):
    """LF.7: three where there were four on two lines; the rest are in More ▾."""
    ce = _planned(app, 900)
    try:
        pl = ce.planner_widget
        ce.editor.setPlainText(TEXT * 6)
        pl._empty_watch.look()
        _settle(app)
        row = [pl.add_event_btn, pl.outline_from_text_btn, pl.plan_more_btn]
        assert [b.text() for b in row] == ["+ Add an event", "Outline from the text", "More ▾"]
        assert all(b.isVisibleTo(pl) for b in row)
        assert len({b.geometry().center().y() // 4 for b in row}) == 1
        assert row[0].x() < row[1].x() < row[2].x()
    finally:
        ce.close()
        ce.deleteLater()
        _settle(app)


def test_a_field_shows_the_start_of_its_words_and_all_of_them_in_its_tooltip(app, styled):
    import harness_planner
    ce = _planned(app, 900)
    try:
        task = ce.planner_widget._todo_widgets[0].text_edit
        harness_planner.show(ce.planner_widget, "planner_todo")
        _settle(app)
        assert task.cursorPosition() == 0 and task.toolTip() == task.text()
        tone = ce.planner_widget.tone_edit
        assert tone.toolTip() == "Emotional quality/mood of the chapter"        # its own, when nothing is cut
    finally:
        ce.close()
        ce.deleteLater()
        _settle(app)
