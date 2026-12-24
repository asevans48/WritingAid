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
    return QApplication.instance() or QApplication([])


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
