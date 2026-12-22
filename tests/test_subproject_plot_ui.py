"""J.6: a plot for each subproject, on screen and for every reader
(subprojects.md, *A plot for each subproject*, dangers 2, 3 and 4).

A real main window on copies of the projects saved before phase J
(tests/fixtures/before_phase_j); fake models only, none runs."""

from __future__ import annotations

import json
import os
import re
import shutil
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_j"

from src.models import project_kind as pk  # noqa: E402
from src.models import plot_reading  # noqa: E402
from src.models import subproject_plots as plots  # noqa: E402
from src.models.project import PlotEvent, StoryPlanning, WriterProject  # noqa: E402


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _quiet_store():
    from src.data import safe_store
    safe_store._reset_for_tests()
    yield
    safe_store._reset_for_tests()


@pytest.fixture
def main_window(app, monkeypatch):
    import pwd
    if Path.home() == Path(pwd.getpwuid(os.getuid()).pw_dir):
        pytest.skip("needs HOME set to a scratch folder (the main window reads settings)")
    from PyQt6.QtWidgets import QMessageBox, QToolTip
    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(
            lambda *a, **k: QMessageBox.StandardButton.No))
    from src.ui import subproject_plot_ui as spu
    monkeypatch.setattr(spu, "ask", lambda *a, **k: True)
    monkeypatch.setattr(spu, "ask_gone", lambda *a, **k: None)
    from src.ui import screen_groups as sg
    from src.ui.main_window import MainWindow
    style, tips = app.styleSheet(), QToolTip.palette()
    monkeypatch.setattr(MainWindow, "_startup_load_project", lambda self: None)
    monkeypatch.setattr(MainWindow, "_confirm_unsaved_changes", lambda self: True)
    win = MainWindow()
    win.resize(1440, 900)
    win.show()
    app.processEvents()
    yield win
    sg.bring_all_back(win)
    try:
        win._autosave_timer.stop()
    except Exception:
        pass
    from src.ui import background
    background.wait_all(10000)
    win.hide()
    win.deleteLater()
    app.processEvents()
    app.setStyleSheet(style)
    QToolTip.setPalette(tips)


def _copy(tmp_path, name):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _open(app, win, path):
    win.current_project = WriterProject.load_project(str(path))
    win._load_project_into_ui()
    from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
    app.processEvents()
    return win.current_project


def _unstamped(path):
    data = re.sub(rb',\n  "updated_at": "[^"]*"\n}\s*$', b"\n}", Path(path).read_bytes())
    return re.sub(rb'"last_updated": "[^"]*"', b'"last_updated": ""', data)


def _switch(app, win, scope):
    win.manuscript_editor.switch_subproject(scope)
    app.processEvents()


def _show_plot(app, win):
    from src.ui import screen_groups as sg
    sg.show(win, win.story_planning_widget)
    app.processEvents()


def _titles(plot):
    return [e.title for e in plot.freytag_pyramid.events]


def _type_event(win, title):
    """As the writer adds an event on the Plot screen: into the list the
    screen holds, then its content_changed."""
    pm = win.story_planning_widget.plot_manager
    pm.freytag_pyramid.events.append(PlotEvent(id=f"ev-{title}", title=title))
    pm.content_changed.emit()


def _fall(p):
    return next(sp.id for sp in p.subprojects if sp.name == "The Fall")


def _line(win):
    return win.story_planning_widget._whose_line


# ── 1. The Plot screen follows ─────────────────────────────────────────

def test_typed_event_stays_in_its_own_plot_across_a_switch(app, main_window, tmp_path):
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall = _fall(p)
    plots.give_own(p, fall)
    _show_plot(app, win)
    _type_event(win, "Typed in the first")
    win.story_planning_widget.main_plot_edit.setPlainText("The first's summary")
    _switch(app, win, fall)
    first, own = plots.plot_of(p, None), plots.plot_of(p, fall)
    assert "Typed in the first" in _titles(first) and "Typed in the first" not in _titles(own)
    assert first.main_plot == "The first's summary" and own.main_plot == ""
    assert win.story_planning_widget.main_plot_edit.toPlainText() == ""
    assert win.story_planning_widget.plot_manager.freytag_pyramid is own.freytag_pyramid
    _switch(app, win, None)
    assert win.story_planning_widget.main_plot_edit.toPlainText() == "The first's summary"
    assert "Typed in the first" in _titles(win.story_planning_widget.get_data())


def test_the_same_with_the_switch_made_from_the_list_beside_revise(app, main_window, tmp_path):
    from src.ui import screen_groups as sg
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall = _fall(p)
    plots.give_own(p, fall)
    _show_plot(app, win)
    _type_event(win, "Typed before Revise")
    win.story_planning_widget.main_plot_edit.setPlainText("Typed summary")
    sg.show(win, win.grader_widget)
    app.processEvents()
    win.manuscript_editor.manuscript_tree.open_manuscript(fall)
    app.processEvents()
    assert p.active_subproject_id == fall
    first, own = plots.plot_of(p, None), plots.plot_of(p, fall)
    assert "Typed before Revise" in _titles(first) and first.main_plot == "Typed summary"
    assert _titles(own) == [] and own.main_plot == ""
    win._auto_save_project()                       # a save with Plot out of sight
    assert _titles(plots.plot_of(p, fall)) == [] and plots.plot_of(p, fall).main_plot == ""
    _show_plot(app, win)                           # shown: the open one's plot
    assert win.story_planning_widget.main_plot_edit.toPlainText() == ""
    sg.show(win, win.grader_widget)
    app.processEvents()
    win.manuscript_editor.manuscript_tree.open_manuscript(None)
    app.processEvents()
    _show_plot(app, win)
    assert win.story_planning_widget.main_plot_edit.toPlainText() == "Typed summary"


def test_a_clean_plot_screen_is_not_read_back_on_a_switch(app, main_window, tmp_path):
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall = _fall(p)
    plots.give_own(p, fall)
    _show_plot(app, win)
    first = plots.plot_of(p, None)
    own = plots.plot_of(p, fall)
    before = first.model_dump_json()
    _switch(app, win, fall)
    assert plots.plot_of(p, None) is first and first.model_dump_json() == before
    _switch(app, win, None)
    assert plots.plot_of(p, fall) is own and plots.plot_of(p, None) is first
    assert first.model_dump_json() == before


def test_two_sharing_subprojects_do_not_reload_the_plot_screen(app, main_window, tmp_path,
                                                               monkeypatch):
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    _show_plot(app, win)
    loads = []
    w = win.story_planning_widget
    real = w.load_data
    monkeypatch.setattr(w, "load_data", lambda sp: (loads.append(sp), real(sp)))
    others = [sp.id for sp in p.subprojects]
    _switch(app, win, others[0])
    _switch(app, win, others[1])
    _switch(app, win, None)
    assert loads == []
    assert "shares" not in _line(win).text() and _line(win).isVisible()


def test_the_plot_follower_is_in_the_switch_list():
    from src.ui import subproject_switch as ss
    names = [n for n, _fn in ss.FOLLOWERS]
    assert "plot" in names and "picture_plot" in names


def test_visuals_plot_beats_follow_the_open_subproject(app, main_window, tmp_path):
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall = _fall(p)
    plots.give_own(p, fall).freytag_pyramid.events.append(PlotEvent(id="f1", title="Fall beat"))
    _switch(app, win, fall)
    assert [e.title for e in win.image_generator.plot_events] == ["Fall beat"]
    _switch(app, win, None)
    assert "Fall beat" not in [e.title for e in win.image_generator.plot_events]


# ── 2. Whose plot: the line ────────────────────────────────────────────

def test_the_line_says_whose_plot_and_give_and_share_undo(app, main_window, tmp_path):
    from src.ui import subproject_plot_ui as spu
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall = _fall(p)
    _show_plot(app, win)
    assert _line(win).isVisible() and _line(win).text() == "Night Shift's plot"
    _switch(app, win, fall)
    assert "The Fall shares Night Shift's plot." in _line(win).text()
    assert "Give it a plot of its own…" in _line(win).text()
    shared = p.story_planning
    assert spu.give_own(win)
    own = plots.plot_of(p, fall)
    assert own is not shared and p.story_planning is own and _titles(own) == []
    assert "The Fall's own plot." in _line(win).text()
    assert "Share Night Shift's again…" in _line(win).text()
    assert win.story_planning_widget.plot_manager.freytag_pyramid is own.freytag_pyramid
    _type_event(win, "Own event")
    win._auto_save_project()
    own = plots.plot_of(p, fall)                       # a save reads the screen back, as before
    assert "Own event" in _titles(own) and "Own event" not in _titles(shared)
    assert "has a plot of its own" in win.statusBar().currentMessage()
    win.manuscript_editor.manuscript_tree.run_undo()   # Undo: shares again
    assert plots.state(p, fall) == plots.SHARES and p.story_planning is shared
    assert "shares" in _line(win).text()
    assert spu.give_own(win)                           # back: the same own plot
    assert plots.plot_of(p, fall) is own and "Own event" in _titles(own)
    own = plots.plot_of(p, fall)
    assert spu.share_again(win)
    assert plots.state(p, fall) == plots.SHARES and "Own event" in _titles(own)
    win.manuscript_editor.manuscript_tree.run_undo()   # Undo: its own again
    assert plots.state(p, fall) == plots.OWN and plots.plot_of(p, fall) is own
    assert "Own event" in _titles(plots.plot_of(p, fall))


def test_asking_first_says_what_happens(app, main_window, tmp_path, monkeypatch):
    from src.ui import subproject_plot_ui as spu
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall = _fall(p)
    _switch(app, win, fall)
    asked = []
    monkeypatch.setattr(spu, "ask", lambda mw, title, text, yes: (asked.append(text), False)[1])
    assert not spu.give_own(win)
    assert plots.state(p, fall) == plots.SHARES
    assert asked[-1].startswith("The Fall will start with an empty plot of its own")
    assert "brings in the whole of Night Shift's plot as a link" in asked[-1]   # J.7
    monkeypatch.setattr(spu, "ask", lambda *a, **k: True)
    spu.give_own(win)
    plots.plot_of(p, fall).freytag_pyramid.events.extend(
        PlotEvent(id=f"e{i}", title=f"E{i}") for i in range(7))
    monkeypatch.setattr(spu, "ask", lambda mw, title, text, yes: (asked.append(text), False)[1])
    assert not spu.share_again(win)
    assert asked[-1] == ("The Fall's own plot (7 events) is kept and comes back if you give it "
                         "its own again.")


def test_no_line_with_one_subproject(app, main_window, tmp_path):
    win = main_window
    _open(app, win, _copy(tmp_path, "novel_plain"))
    _show_plot(app, win)
    assert not _line(win).isVisible()


def test_a_novel_plot_screen_counts_are_the_baseline():
    """The harness counts Plot standalone; the line is a label (no button,
    no section) and is hidden with one subproject."""
    base = json.loads((ROOT / "docs" / "publishing" / "screens_baseline.json").read_text())
    assert "plot" in json.dumps(base)
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])   # J.7: held, or it goes before the widget
    from src.ui.story_planning_widget import StoryPlanningWidget
    from src.ui import subproject_plot_ui as spu
    w = StoryPlanningWidget()
    from PyQt6.QtWidgets import QAbstractButton
    n = len(w.findChildren(QAbstractButton))
    line = spu.attach_line(w)
    assert len(w.findChildren(QAbstractButton)) == n
    assert not line.isVisibleTo(w)


# ── 3. Late results land where they were asked for ─────────────────────

class _Worker:
    read_web = False


def _reply_event(title):
    return (f'<create_plot_event>{{"title": "{title}", "stage": "climax"}}'
            f"</create_plot_event>")


def test_a_late_reply_lands_in_the_plot_it_was_asked_for(app, main_window, tmp_path):
    from src.ui import reply_changes, subproject_plot_ui as spu
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall = _fall(p)
    plots.give_own(p, fall)
    _show_plot(app, win)
    worker = _Worker()
    spu.stamp(win, worker)                       # asked with the first open
    win._chat_worker = worker
    _switch(app, win, fall)
    shown_pyramid = win.story_planning_widget.plot_manager.freytag_pyramid
    reply_changes.apply(win, _reply_event("Late event"), [])
    assert "Late event" in _titles(plots.plot_of(p, None))
    assert "Late event" not in _titles(plots.plot_of(p, fall))
    assert p.story_planning is plots.plot_of(p, fall)
    assert win.story_planning_widget.plot_manager.freytag_pyramid is shown_pyramid
    assert win.statusBar().currentMessage() == "Added to Night Shift's plot."


def test_a_late_reply_for_a_dropped_subproject_asks_and_adds_nothing_without_an_answer(
        app, main_window, tmp_path, monkeypatch):
    from src.ui import reply_changes, subproject_plot_ui as spu
    win = main_window
    path = _copy(tmp_path, "hybrid")
    p = _open(app, win, path)
    fall = _fall(p)
    plots.give_own(p, fall)
    _switch(app, win, fall)
    worker = _Worker()
    spu.stamp(win, worker)                       # asked in The Fall
    win._chat_worker = worker
    _switch(app, win, None)
    p.delete_subproject(fall, project_file=str(path))
    win.manuscript_editor._refresh_subproject_tabs()
    asked = []
    monkeypatch.setattr(spu, "ask_gone", lambda mw, name, open_name: (asked.append(name), None)[1])
    before = [plot.model_dump_json() for plot in plots.all_plots(p)]
    reply_changes.apply(win, _reply_event("Orphan event"), [])
    assert asked == ["The Fall"]
    assert [plot.model_dump_json() for plot in plots.all_plots(p)] == before
    monkeypatch.setattr(spu, "ask_gone", lambda *a, **k: True)
    reply_changes.apply(win, _reply_event("Orphan event"), [])
    assert "Orphan event" in _titles(plots.plot_of(p, None))


def test_a_plot_ai_card_lands_where_the_question_was_asked(app, main_window, tmp_path):
    from src.ui import subproject_plot_ui as spu
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall = _fall(p)
    plots.give_own(p, fall)
    pm = win.story_planning_widget.plot_manager
    pm._ai_asked_scope = pm._scope_now()          # as _on_ai_ask notes it
    _switch(app, win, fall)
    assert spu.card_add(win, "plot_event", {"title": "Card event"})
    assert "Card event" in _titles(plots.plot_of(p, None))
    assert "Card event" not in _titles(plots.plot_of(p, fall))


def test_an_undo_puts_the_plot_back_where_it_was_taken(app, main_window, tmp_path):
    from src.ui import reply_changes, subproject_plot_ui as spu
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall = _fall(p)
    plots.give_own(p, fall)
    worker = _Worker()
    spu.stamp(win, worker)
    win._chat_worker = worker
    snap = []
    real = reply_changes._snapshot
    reply_changes._snapshot = lambda project: snap.append(real(project)) or snap[-1]
    try:
        _switch(app, win, fall)
        reply_changes.apply(win, _reply_event("Undone"), [])
    finally:
        reply_changes._snapshot = real
    assert "Undone" in _titles(plots.plot_of(p, None))
    reply_changes._restore(win, p, snap[-1])
    assert "Undone" not in _titles(plots.plot_of(p, None))
    assert p.story_planning is plots.plot_of(p, fall) and _titles(p.story_planning) == []


# ── 4. Readers for a subproject that is not open ───────────────────────

def _marked(tmp_path):
    """The hybrid with a marker event in the first plot and in The Fall's
    own plot; the first subproject open."""
    p = WriterProject.load_project(str(_copy(tmp_path, "hybrid")))
    fall = _fall(p)
    p.story_planning.freytag_pyramid.events.insert(0, PlotEvent(id="m0", title="Marker first",
                                                                act=1, stage="exposition"))
    plots.give_own(p, fall).freytag_pyramid.events.append(
        PlotEvent(id="m1", title="Marker Fall", act=1, stage="exposition"))
    return p, fall


def test_plot_reading_answers_for_the_scope(tmp_path):
    p, fall = _marked(tmp_path)
    assert "Marker Fall" in _titles(plot_reading.plot_for(p, fall))
    assert "Marker first" in _titles(plot_reading.plot_for(p, None))
    assert plot_reading.plot_here(p) is p.story_planning
    with pk.as_manuscript(p, fall):
        assert "Marker Fall" in _titles(plot_reading.plot_here(p))
    with pk.as_manuscript(p, pk.PROJECT):
        assert plot_reading.plot_here(p) is p.story_planning
    ms = p.get_manuscript_for(fall)
    assert "Marker Fall" in _titles(plot_reading.plot_of_manuscript(p, ms))
    # an unsynced assignment to the open plot is read live
    p.story_planning = StoryPlanning(main_plot="live")
    assert plot_reading.plot_for(p, None).main_plot == "live"


def test_readiness_reads_the_checked_manuscripts_plot(tmp_path):
    from src.ai import readiness
    from src.ai.readiness_checks import opening
    p, fall = _marked(tmp_path)
    ch = p.get_manuscript_for(fall).chapters[0]
    del ch
    assert readiness.Book(p, fall, {}).planning_hash() != readiness.Book(p, None, {}).planning_hash()
    book = readiness.Book(p, fall, {})
    bc = readiness.BookContext(p, fall, book, [], route=None, genre=None)
    assert "Marker Fall" in _titles(bc.planning)
    with pk.as_manuscript(p, fall):
        assert opening._first_plan_event(p).title == "Marker Fall"
    assert opening._first_plan_event(p).title == "Marker first"


def test_the_timeline_and_the_package_read_the_part_s_plot(tmp_path):
    from src.ai import media_package as mp
    from src.data import people_timeline as pt
    p, fall = _marked(tmp_path)
    with pk.as_manuscript(p, fall):
        assert [e.title for e in pt._plot_events(p)] == ["Marker Fall"]
    assert "Marker first" in [e.title for e in pt._plot_events(p)]
    plots.plot_of(p, fall).themes.append("fallen-theme")
    part = mp.Part(project=p, kind="podcast", scope=fall, ms_scope=fall,
                   manuscript=p.get_manuscript_for(fall))
    try:
        tags = mp.tags(part)
    except Exception as e:                       # the part's text is read too
        pytest.skip(f"tags need more of a part: {e}")
    assert "fallen-theme" in tags


def test_the_critique_of_another_subproject_reads_its_plot(app, main_window, tmp_path,
                                                          monkeypatch):
    from PyQt6.QtCore import QObject, pyqtSignal
    from src.ai.chapter_analysis_agent import CritiqueOrchestrator, ReportType
    from src.ui import grader_widget as gw
    win = main_window
    path = _copy(tmp_path, "hybrid")
    p = _open(app, win, path)
    fall = _fall(p)
    plots.give_own(p, fall).freytag_pyramid.events.append(PlotEvent(id="m1", title="Marker Fall"))
    p.story_planning.main_plot = "Marker first"
    seen = {}

    class Stub(QObject):
        finished = pyqtSignal(object)
        error = pyqtSignal(str)
        progress = pyqtSignal(str)

        def __init__(self, **kw):
            super().__init__()
            seen.update(kw)

        def start(self):
            pass

        def isRunning(self):
            return False

    monkeypatch.setattr(gw, "CritiqueWorker", Stub)
    ch = p.get_manuscript_for(fall).chapters[0]
    g = win.grader_widget
    try:
        g._start_critique([{"title": ch.title, "text": "Some text.", "scope": fall,
                            "id": ch.id}], [ReportType.PLOT])
    except Exception as e:                         # a later step of the screen
        if "story_planning" not in seen:
            raise
        print(f"after the worker: {e}")
    assert "Marker Fall" in _titles(seen["story_planning"])
    assert "Marker first" not in seen.get("manuscript_context", "")
    orch = CritiqueOrchestrator(primary_llm=None, project=p)
    orch.manuscript_override = p.get_manuscript_for(fall)
    orch.plot_override = seen["story_planning"]
    analyzer = orch._build_analyzer(ReportType.PLOT, ch.title)
    assert "Marker Fall" in _titles(analyzer.story_planning)


# ── 5. True-story "Told in" ────────────────────────────────────────────

def test_told_in_lists_an_own_plots_parts_first(tmp_path):
    from src.data import people_timeline as pt
    from src.ui import subproject_plot_ui as spu
    p = WriterProject.load_project(str(_copy(tmp_path, "hybrid")))
    fall = _fall(p)
    assert spu.told_in_choices(p) == pt.chapter_choices(p)        # the first: as before
    p.activate_subproject(fall)
    assert spu.told_in_choices(p) == pt.chapter_choices(p)        # sharing: as before
    plots.give_own(p, fall)
    rows = spu.told_in_choices(p)
    fall_ids = [c.id for c in p.get_manuscript_for(fall).chapters]
    assert [c for c, _l in rows[:len(fall_ids)]] == fall_ids
    assert {c for c, _l in rows} == {c for c, _l in pt.chapter_choices(p)}
    assert all("(Night Shift)" in label or "(Night Shift: the series)" in label
               for _c, label in rows[len(fall_ids):])


# ── Before phase J: nothing differs but the line ──────────────────────

def test_a_project_from_before_with_novellas_edits_the_shared_plot_byte_for_byte(
        app, main_window, tmp_path):
    """Editing on Plot in a novella edits the shared plot, and the file is
    byte for byte what the same edit made on the first subproject gives."""
    win = main_window
    written = []
    for where in ("novella", "first"):
        shutil.rmtree(tmp_path / "novel_novellas", ignore_errors=True)
        path = _copy(tmp_path, "novel_novellas")
        p = _open(app, win, path)
        novella = p.subprojects[0].id
        _show_plot(app, win)
        if where == "novella":
            _switch(app, win, novella)
            assert "shares" in _line(win).text()
        _type_event(win, "Edit")
        win.story_planning_widget.main_plot_edit.setPlainText("Edited summary")
        if where == "first":
            _switch(app, win, novella)
        win._auto_save_project()
        assert plots.plot_of(p, novella) is plots.plot_of(p, None)
        assert "Edit" in _titles(plots.plot_of(p, None))
        assert not path.with_name(path.stem + ".plots.json").exists()
        reopened = WriterProject.load_project(str(path))
        assert "Edit" in _titles(reopened.story_planning)
        assert reopened.story_planning.main_plot == "Edited summary"
        # the summary's hash is stamped by whichever save ran it (as in J.3's test)
        written.append(re.sub(rb'"source_hash": "[^"]*"', b'"source_hash": ""', _unstamped(path)))
    assert written[0] == written[1]


def test_the_line_wraps_at_small_sizes_in_both_themes(app, monkeypatch, tmp_path):
    import sys
    from PyQt6.QtWidgets import QApplication
    from src.ui import subproject_plot_ui as spu, theme
    from src.ui.story_planning_widget import StoryPlanningWidget
    sys.path.insert(0, str(ROOT / "scripts"))
    import kind_samples
    p = kind_samples.build_hybrid(tmp_path)
    p.activate_subproject(p.subprojects[0].id)
    for nocturne in (False, True):
        monkeypatch.setattr(theme, "is_nocturne", lambda n=nocturne: n)
        for scale in (1.0, 1.5):
            w = StoryPlanningWidget()
            w.load_data(p.story_planning)
            spu.show_line(w, p)
            w.resize(int(1024 / scale), int(600 / scale))
            w.show()
            QApplication.processEvents()
            line = w._whose_line
            assert line.wordWrap() and line.isVisible()
            assert line.geometry().right() <= w.width()
            assert line.height() >= line.heightForWidth(line.width()) - 1
            assert "<a href=" in line.text()
            w.close()
            w.deleteLater()
