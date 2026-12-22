"""E.4: Feedback holds the Companion (``feedback_whole``): the same widget,
moved, in the tab's one scroll. Fake models only; invented text."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
for folder in ("tests", "scripts"):
    sys.path.insert(0, str(ROOT / folder))

from src.ai.companion import Note, ReaderReport  # noqa: E402
from src.data import companion_state as cs  # noqa: E402
from src.ui import feedback_sources as fs, feedback_whole, panel_tabs as pt  # noqa: E402
from test_left_off_feedback import (  # noqa: E402,F401
    TEXT, _done, _editor, _feedback, _project, _settle, _store_readiness, app, fresh_session,
    no_languagetool)


@pytest.fixture
def ed(app, tmp_path):  # noqa: F811
    p = _project(tmp_path)
    w = _editor(app, p)
    yield w.current_chapter_editor
    _done(app, w)


def _tops(ce, *widgets):
    from PyQt6.QtCore import QPoint
    return [w.mapTo(ce.feedback_widget.container, QPoint(0, 0)).y() for w in widgets]


def test_the_same_companion_once_inside_feedback(app, tmp_path, monkeypatch):  # noqa: F811
    made, real = [], feedback_whole._build

    def before(ce, panel, fw, tabs):
        made.append((panel, dict(panel.sections), tabs.indexOf(panel)))
        real(ce, panel, fw, tabs)
    monkeypatch.setattr(feedback_whole, "_build", before)
    w = _editor(app, _project(tmp_path))
    ce = w.current_chapter_editor
    (panel, sections, was_a_tab), = made
    assert was_a_tab == 2 and ce.companion.panel is panel and panel.sections == sections
    assert ce.right_panel.indexOf(panel) < 0 and ce.feedback_widget.isAncestorOf(panel)
    from src.ui.companion_panel import CompanionPanel
    assert len(ce.findChildren(CompanionPanel)) == 1
    assert panel.scroll is ce.feedback_widget.scroll         # one scroll for the tab
    assert not panel.own_scroll.isVisibleTo(ce)
    _done(app, w)


def test_the_order_and_one_coloured_button(app, ed):  # noqa: F811
    from PyQt6.QtWidgets import QPushButton
    fw = ed.feedback_widget
    fw._add_feedback_entry()
    ed._show_right_panel(fw)
    _settle(app, 6)
    view = ed.feedback_sources
    tops = _tops(ed, fw._entry_widgets[0]["frame"], ed.companion.panel, view.sections[fs.CRITIQUE],
                 view.sections[fs.IMPROVE], ed.readers_view.import_link, fw.analysis_frame)
    assert tops == sorted(tops) and len(set(tops)) == 6
    assert view.sections[fs.COMPANION].isHidden()            # built, not shown
    from src.ui.ui_kit import PALETTE
    coloured = [b.text() for b in fw.findChildren(QPushButton) if b.isVisible()
                and f"background: {PALETTE['primary']}" in (b.styleSheet() or "").split(":hover")[0]
                and not b.isCheckable()]
    assert len(coloured) <= 1 and not any("Analyze" in t for t in coloured)
    assert fw.analyze_btn.styleSheet() != ed.companion.panel.queue.find_btn.styleSheet() \
        if hasattr(ed.companion.panel.queue, "find_btn") else True


def test_a_new_entry_is_brought_into_view(app, ed):  # noqa: F811
    fw = ed.feedback_widget
    ed._show_right_panel(ed.companion.panel)
    _settle(app)
    fw.scroll.verticalScrollBar().setValue(fw.scroll.verticalScrollBar().maximum())
    fw.add_feedback_btn.click()
    _settle(app, 6)
    assert not fw._entry_widgets[-1]["frame"].visibleRegion().isEmpty()


def test_what_the_first_heading_listed_is_in_the_companion_above(app, ed):  # noqa: F811
    panel = ed.companion.panel
    panel.set_notes([Note("pov", "The point of view slips.", 2, "very cold")])
    ed.companion._notes = {hash("It was very, very cold on the pier."): [
        Note("pov", "The point of view slips.", 2, "very cold")]}
    ed.companion._show_notes()
    panel.set_reader_report(ReaderReport(dips=[("burned the letter", "Rushed.")]))
    ed._show_right_panel(ed.feedback_widget)
    ed.feedback_sources.refresh()
    _settle(app)
    assert not [i for i in ed.feedback_sources.items if i.source == fs.COMPANION]
    assert panel.notes_list.isVisible() and "slips" in panel.notes_list.item(0).text()
    assert "Rushed." in panel.reader_view.toPlainText() and panel.reader_view.isVisible()
    i = ed.right_panel.indexOf(ed.feedback_widget)
    assert ed.right_panel.tabText(i) == "Feedback (1)" and pt.name_at(ed.right_panel, i) == "Feedback"


def test_a_late_reply_lands_on_it(app, ed, monkeypatch):  # noqa: F811
    from src.ui import background, companion_panel
    panel = ed.companion.panel
    ed._show_right_panel(ed.planner_widget)

    class Fake:
        def generate_text(self, *a, **k):
            return "{}"
    monkeypatch.setattr(ed.companion, "_llm", lambda: None)  # the scan answers, off the main thread
    ed.companion.run_reader_pass()
    for t in list(companion_panel._RUNNING):
        t.wait(10000)
    background.wait_all(10000)
    _settle(app, 8)
    assert panel.reader_report is not None
    ed._show_right_panel(panel.sections["reader"])
    _settle(app)
    assert panel.reader_view.isVisible() and panel.reader_btn.isEnabled()


def test_a_section_added_later_is_in_the_tab(app, ed):  # noqa: F811
    from PyQt6.QtWidgets import QLabel
    panel = ed.companion.panel
    lay = panel._section(panel.views.pages[0].layout(), "A later piece's", "later")
    words = QLabel("Something new")
    lay.addWidget(words)
    ed._show_right_panel(words)
    _settle(app)
    assert ed.feedback_widget.isAncestorOf(words) and not words.visibleRegion().isEmpty()


def test_open_and_shut_as_they_were_and_nothing_stored(app, tmp_path):  # noqa: F811
    from src.ui import ui_kit
    p = _project(tmp_path)
    cs.set_section_collapsed(p, "reader", True)
    cs.set_section_collapsed(p, "memory", False)
    s = ui_kit._settings()
    s.setValue(fs.CLOSED_KEY, "companion,critique")
    s.sync()
    w = _editor(app, p)
    ce = w.current_chapter_editor
    path = next(f for f in tmp_path.rglob("*companion_state*"))
    before = path.read_bytes()
    panel = ce.companion.panel
    shut = cs.collapsed_sections(p)
    ce._show_right_panel(panel)
    _settle(app)
    assert {k for k, x in panel.sections.items() if not x.is_open()} == (
        shut & set(panel.sections)) | {"notes"}          # E.4b: empty and never clicked
    assert not ce.feedback_sources.sections[fs.CRITIQUE].is_open()
    for view in (1, 0):
        panel.views.show(view)
    ce._show_right_panel(panel.sections["reader"])
    ce._show_right_panel(ce.planner_widget)
    _settle(app)
    assert path.read_bytes() == before
    assert ui_kit._settings().value(fs.CLOSED_KEY) == "companion,critique"
    _done(app, w)


def test_if_it_cannot_be_moved_it_keeps_its_own_tab(app, tmp_path, monkeypatch):  # noqa: F811
    from src.ui import ui_kit

    def no(*_a):
        raise RuntimeError("x")
    real = feedback_whole._build

    def half(ce, panel, fw, tabs):
        real(ce, panel, fw, tabs)
        raise RuntimeError("at the very end")
    for build in (no, half):
        monkeypatch.setattr(feedback_whole, "_build", build)
        folder = tmp_path / build.__name__
        folder.mkdir()
        w = _editor(app, _project(folder))
        ce = w.current_chapter_editor
        tabs, panel = ce.right_panel, ce.companion.panel
        assert [pt.name_at(tabs, i) for i in range(tabs.count())] == [
            "Preview", "Planner", "Feedback", "Companion", "Chat"]
        ce._show_right_panel(panel.sections["fixes"])
        _settle(app)
        assert tabs.currentWidget() is panel and not panel.sections["fixes"].visibleRegion().isEmpty()
        assert not ce.feedback_sources.sections[fs.COMPANION].isHidden()
        _done(app, w)


FITS = """
import os, sys, json
sys.path[:0] = [sys.argv[1], sys.argv[1] + "/tests"]
from PyQt6.QtWidgets import QApplication
app = QApplication([])
from pathlib import Path
from src.ui.styles import get_modern_style
app.setStyleSheet(get_modern_style())
import src.utils.proofing as pf
pf.LanguageToolEngine.ensure_started = lambda self: False
from test_left_off_feedback import _editor, _project, _settle
w = _editor(app, _project(Path(sys.argv[2])), size=(1024, 600))
ce = w.current_chapter_editor
ce._show_right_panel(ce.companion.panel)
out = {}
for width in (420, 340):
    ce.right_panel.setFixedWidth(width)
    _settle(app, 8)
    scroll = ce.feedback_widget.scroll
    for view in (0, 1):
        ce.companion.panel.views.show(view)
        ce.companion.panel.set_all_open(True)
        _settle(app, 8)
        out[f"{width} {view}"] = [scroll.horizontalScrollBar().maximum(),
                                  scroll.widget().width() - scroll.viewport().width(),
                                  scroll.verticalScrollBar().maximum() > 0,
                                  scroll.viewport().height()]
print(json.dumps(out), flush=True)
os._exit(0)
"""


@pytest.mark.parametrize("scale", ["1", "1.5"])
@pytest.mark.parametrize("theme", ["light", "nocturne"])
def test_the_tab_fits_and_scrolls(tmp_path, theme, scale):
    import json
    import subprocess
    (tmp_path / "settings").mkdir()
    env = dict(os.environ, WRITINGAID_THEME=theme, QT_SCALE_FACTOR=scale, HOME=str(tmp_path),
               WRITINGAID_SCRATCH_SETTINGS=str(tmp_path / "settings"))
    run = subprocess.run([sys.executable, "-c", FITS, str(ROOT), str(tmp_path)], cwd=str(ROOT),
                         env=env, capture_output=True, text=True, timeout=240)
    assert run.returncode == 0, run.stderr[-2500:]
    for where, (sideways, over, scrolls, room) in json.loads(
            run.stdout.strip().splitlines()[-1]).items():
        assert sideways == 0 and over <= 0 and scrolls and room > 300, where
