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
