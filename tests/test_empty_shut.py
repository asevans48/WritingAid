"""E.4b: a section of Feedback with nothing in it is shut, and opens when
something arrives. Shown, never saved. Fake models only; invented text."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
for folder in ("tests", "scripts"):
    sys.path.insert(0, str(ROOT / folder))

from src.ai import chapter_stages as cst, story_memory  # noqa: E402
from src.ai.companion import Note, ReaderReport  # noqa: E402
from src.data import companion_state as cs  # noqa: E402
from src.ui import empty_shut, feedback_sources as fs, ui_kit  # noqa: E402
from test_feedback_whole import FITS  # noqa: E402
from test_left_off_feedback import (  # noqa: E402,F401
    TEXT, _Version, _Window, _done, _editor, _project, _settle, _store_readiness, app,
    fresh_session, no_languagetool)

NOTE = Note("pov", "The point of view slips.", 2, "very cold")


@pytest.fixture
def opened(app, tmp_path):  # noqa: F811
    made = []

    def go(stage="", before=None, folder="p"):
        (tmp_path / folder).mkdir(exist_ok=True)
        p = _project(tmp_path / folder)
        p.manuscript.chapters[0].planning.events.clear()    # its next beat is something to say
        if stage:
            cst.set_stage(p, None, ["m1"], stage)
        if before is not None:
            before(p)
        w = _editor(app, p, session=False)
        made.append(w)
        ce = w.current_chapter_editor
        ce._show_right_panel(ce.feedback_widget)
        _settle(app)
        return p, ce
    yield go
    for w in made:
        _done(app, w)


def _open(ce):
    return {k for k, s in ce.companion.panel.sections.items() if s.is_open()}


def _ui(p):
    path = cs.state_path(p)
    return json.loads(path.read_text()).get("ui") if path.exists() else None


# ── On first open ──────────────────────────────────────────────────────

def test_on_first_open_only_what_has_something_is_open(opened):
    _p, ce = opened()
    assert _open(ce) == {"fixes"}                        # its card and the one main button
    assert [s for s in ce.feedback_sources.sections.values() if s.is_open()] == []
    for s in ce.companion.panel.sections.values():       # one line each, words and all
        assert s.header.text().strip("▸▾ ")


@pytest.mark.parametrize("stage, key", [("structure", "memory"), ("copyedit", "style_sheet")])
def test_one_with_a_row_is_open_if_its_stage_has_it_open(opened, stage, key):
    from src.ai import style_sheet

    def fill(p):
        story_memory.add(p, "Tobin never learns of the letter")
        style_sheet.add(p, "prefer grey over gray")
    assert key not in _open(opened(stage, folder="empty")[1])
    assert key in _open(opened(stage, fill, folder="full")[1])
    other = {"memory": "style_sheet", "style_sheet": "memory"}[key]
    assert other not in _open(opened(stage, fill, folder="full2")[1])    # the stage shuts it


def test_where_you_left_off_opens_when_it_says_something(opened):
    _p, ce = opened()
    assert "left_off" not in _open(ce)
    _p, ce = opened(before=lambda p: cs.record_session(p, "m1", 10, 160, "Mara watched."),
                    folder="again")
    assert "left_off" in _open(ce)


# ── Something arrives ──────────────────────────────────────────────────

def test_it_opens_when_something_arrives_and_stays_as_the_writer_puts_it(app, opened):  # noqa: F811
    p, ce = opened()
    panel = ce.companion.panel
    section = panel.sections["notes"]
    panel.set_notes([NOTE])
    assert section.is_open() and panel.notes_list.isVisible()
    panel.set_notes([])                                  # it empties: shut again
    assert not section.is_open()
    panel.set_notes([NOTE])
    section.header.click()                               # the writer shuts it
    panel.set_notes([NOTE, Note("voice", "Formal.", 0, "Mara")])
    assert not section.is_open() and "(2)" in section.header.text()
    section.header.click()                               # and opens it
    panel.set_notes([])
    ce.companion.panel.set_chapter(ce.chapter, TEXT)
    assert section.is_open()                             # theirs, empty or not


def test_each_section_opens_at_what_fills_it(opened):
    p, ce = opened("scene")
    panel = ce.companion.panel
    assert "reader" not in _open(ce)
    panel.set_reader_busy(True)
    assert "reader" in _open(ce)
    panel.set_reader_report(None, "Couldn't read the chapter.")
    assert "reader" in _open(ce)                         # it says why
    panel.set_recap("Mara waits on the pier.")
    assert "left_off" in _open(ce)
    story_memory.add(p, "Tobin never learns of the letter")
    panel.refresh_memory()
    assert "memory" in _open(ce)


def test_one_filled_leaves_the_others_where_they_are(opened):
    _p, ce = opened()
    panel = ce.companion.panel
    ce._show_right_panel(panel.sections["style_sheet"])  # landed on: open for now
    panel.set_notes([NOTE])
    assert panel.sections["style_sheet"].is_open()


# ── What the writer chose ──────────────────────────────────────────────

def test_touched_ones_and_files_from_before_are_as_stored(opened):
    def touched(p):
        cs.set_section_collapsed(p, "reader", False)
        cs.set_section_collapsed(p, "fixes", True)
    _p, ce = opened("copyedit", touched)
    assert "reader" in _open(ce) and "fixes" not in _open(ce)

    def old(p):
        data = cs.load(p)
        data["ui"] = {"collapsed": ["notes"]}
        cs.save(p, data)
    for stage in ("", "copyedit"):
        p, ce = opened(stage, old, folder="old" + stage)
        panel = ce.companion.panel
        assert _open(ce) == set(panel.sections) - {"notes"}
        panel.set_notes([NOTE])
        panel.set_notes([])
        assert _open(ce) == set(panel.sections) - {"notes"}
        assert _ui(p) == {"collapsed": ["notes"]}


# ── Nothing is written ─────────────────────────────────────────────────

def test_nothing_is_written_until_a_heading_is_clicked(app, opened, monkeypatch):  # noqa: F811
    saved = []
    real = cs.set_section_collapsed
    monkeypatch.setattr(cs, "set_section_collapsed", lambda *a: saved.append(a) or real(*a))
    p, ce = opened()
    before = cs.state_path(p).read_bytes()               # opening a part notes the time, as always
    panel, view = ce.companion.panel, ce.feedback_sources
    panel.set_notes([NOTE])
    panel.set_reader_report(ReaderReport(dips=[("burned the letter", "Rushed.")]))
    fs.remember_improve(_Window(p, ce.chapter, "Mara watched the boats.", [_Version("She did.")]), 0)
    view.refresh()
    panel.set_notes([])
    ce._show_right_panel(panel.sections["memory"])
    ce._show_right_panel(ce.planner_widget)
    _settle(app)
    assert saved == [] and cs.state_path(p).read_bytes() == before and _ui(p) is None
    assert ui_kit._settings().value(fs.CLOSED_KEY) is None
    panel.sections["notes"].header.click()
    view.sections[fs.CRITIQUE].header.click()            # opened by hand
    view.sections[fs.CRITIQUE].header.click()            # and shut
    assert len(saved) == 1 and _ui(p)["touched"] == ["notes"]
    assert ui_kit._settings().value(fs.CLOSED_KEY) == "critique"


# ── Feedback's own headings ────────────────────────────────────────────

def test_an_empty_heading_opens_when_it_has_something(app, opened):  # noqa: F811
    p, ce = opened()
    view = ce.feedback_sources
    section = view.sections[fs.CRITIQUE]
    assert not section.is_open()
    _store_readiness(p, "m1", TEXT)
    view.refresh()
    assert section.is_open() and section.isVisible()
    section.header.click()                               # in the shut list now
    _store_readiness(p, "m1", TEXT.replace("Rain", "Snow"))
    view.refresh()
    assert not section.is_open() and "(1)" in section.header.text()


def test_land_opens_one_that_is_empty(app, opened):  # noqa: F811
    p, ce = opened()
    panel = ce.companion.panel
    assert panel.sections["reader"].isHidden()           # LF.5: with nothing in it, not drawn
    ce._show_right_panel(panel.sections["reader"])
    _settle(app)
    header = panel.sections["reader"].header
    assert panel.sections["reader"].is_open() and not header.visibleRegion().isEmpty()


def test_what_counts_as_something(app):  # noqa: F811
    from PyQt6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QListWidget, QPushButton
    s = ui_kit.CollapsibleSection("A later piece's", "later")
    assert empty_shut.is_empty(s)
    row = QHBoxLayout()
    row.addWidget(QPushButton("Do it"))
    row.addWidget(QLineEdit("typed"))
    s.body_layout.addLayout(row)
    s.body_layout.addWidget(empty_shut.standing(QLabel("Nothing yet.")))
    rows = QListWidget()
    s.body_layout.addWidget(rows)
    assert empty_shut.is_empty(s)
    s.set_open(False)                                    # shut or open makes no difference
    rows.addItem("One")
    assert not empty_shut.is_empty(s)
    rows.clear()
    words = QLabel("Found two.")
    row.addWidget(words)
    assert not empty_shut.is_empty(s)
    words.hide()
    assert empty_shut.is_empty(s)
    assert not empty_shut.is_empty(object())             # not sure: open, as before


def test_a_late_reply_after_the_panel_has_gone(app, tmp_path):  # noqa: F811
    import threading
    from src.ui import background, companion_panel as cp
    w = _editor(app, _project(tmp_path))
    ce = w.current_chapter_editor
    panel, gate, errors = ce.companion.panel, threading.Event(), []
    was, sys.excepthook = sys.excepthook, lambda *a: errors.append(a)
    try:
        cp.run_background(lambda: gate.wait(5) and "Mara waits.", lambda r, _e: panel.set_recap(r))
        w.close()
        w.deleteLater()
        from PyQt6.QtCore import QCoreApplication, QEvent
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        gate.set()
        background.wait_all(10000)
        _settle(app, 6)
    finally:
        sys.excepthook = was
    assert errors == []


# ── Fits ───────────────────────────────────────────────────────────────

@pytest.mark.parametrize("scale", ["1", "1.5"])
@pytest.mark.parametrize("theme", ["light", "nocturne"])
def test_the_tab_fits_with_the_empty_ones_shut(tmp_path, theme, scale):
    import subprocess
    (tmp_path / "settings").mkdir()
    env = dict(os.environ, WRITINGAID_THEME=theme, QT_SCALE_FACTOR=scale, HOME=str(tmp_path),
               WRITINGAID_SCRATCH_SETTINGS=str(tmp_path / "settings"))
    run = subprocess.run([sys.executable, "-c", FITS.replace(
        "ce.companion.panel.set_all_open(True)", "pass"), str(ROOT), str(tmp_path)], cwd=str(ROOT),
        env=env, capture_output=True, text=True, timeout=240)
    assert run.returncode == 0, run.stderr[-2500:]
    for where, (sideways, over, _scrolls, room) in json.loads(
            run.stdout.strip().splitlines()[-1]).items():
        assert sideways == 0 and over <= 0 and room > 300, where
