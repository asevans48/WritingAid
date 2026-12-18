"""J.7: linked plots on the Plot screen (subprojects.md, *Linked plots*).

A real main window on copies of the projects saved before phase J
(tests/fixtures/before_phase_j); no model runs; invented text only."""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_j"

from src.data import plot_links  # noqa: E402
from src.models import plot_reading  # noqa: E402
from src.models import subproject_plots as plots  # noqa: E402
from src.models.project import PlotEvent, StoryPromise, Subplot, SubplotNote, WriterProject  # noqa: E402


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
    app.processEvents()
    return win.current_project


def _switch(app, win, scope):
    win.manuscript_editor.switch_subproject(scope)
    app.processEvents()


def _show_plot(app, win):
    from src.ui import screen_groups as sg
    sg.show(win, win.story_planning_widget)
    app.processEvents()


def _ids(p):
    fall = next(sp.id for sp in p.subprojects if sp.name == "The Fall")
    series = next(sp.id for sp in p.subprojects if sp.name != "The Fall")
    return fall, series


def _pm(win):
    return win.story_planning_widget.plot_manager


def _button(win):
    from src.ui import plot_links_ui
    return plot_links_ui.attach_button(_pm(win))


def _groups(win):
    from src.ui import plot_links_ui
    return plot_links_ui.groups(_pm(win))


class _Box:
    def __init__(self, answer):
        self._answer = answer

    def choose(self):
        return self._answer


def _fall_with_a_plot(p, fall):
    own = plots.give_own(p, fall)
    own.freytag_pyramid.events += [PlotEvent(id="f1", title="The storm breaks", act=1),
                                  PlotEvent(id="f2", title="The pier falls", act=2)]
    own.subplots.append(Subplot(id="fs1", title="The keeper's debt", description="Owed"))
    own.promises.append(StoryPromise(id="fp1", promise_type="plot", title="The pier is rebuilt"))
    return own


def _texts(widget):
    from PyQt6.QtWidgets import QAbstractButton, QLabel
    import re
    return [re.sub(r"<[^>]+>", "", w.text())
            for w in widget.findChildren(QAbstractButton) + widget.findChildren(QLabel)
            if not w.isHidden()]


# ── Bring in ▸ ─────────────────────────────────────────────────────────

def test_bring_in_is_absent_with_one_subproject(app, main_window, tmp_path):
    win = main_window
    _open(app, win, _copy(tmp_path, "novel_plain"))
    _show_plot(app, win)
    assert not _button(win).isVisibleTo(win)
    assert not _pm(win)._links_host.isVisibleTo(win)


def test_bring_in_shows_for_an_own_plot_and_not_for_a_sharing_one(app, main_window, tmp_path):
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall, series = _ids(p)
    _show_plot(app, win)
    btn = _button(win)
    assert btn.isVisibleTo(win) and btn.isEnabled() and btn.text() == "Bring in ▸"
    assert btn.menu() is not None
    from src.ui import plot_links_ui
    plot_links_ui._fill_menu(win, btn.menu())
    assert [a.text() for a in btn.menu().actions()] == ["No other subproject has a plot of its own"]
    _switch(app, win, fall)                     # shares: no button; J.6's line offers its own
    assert not btn.isVisibleTo(win)
    assert not plot_links_ui.bring_in(win, None, box=_Box((True, {})))
    assert "Give it a plot of its own first." in win.statusBar().currentMessage()
    _fall_with_a_plot(p, fall)
    _switch(app, win, None)
    plot_links_ui._fill_menu(win, btn.menu())
    assert [a.text() for a in btn.menu().actions()] == ["The Fall"]


def test_bring_in_the_whole_plot_draws_read_only_cards(app, main_window, tmp_path):
    from PyQt6.QtWidgets import QAbstractButton
    from src.ui import plot_links_ui
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall, series = _ids(p)
    own = _fall_with_a_plot(p, fall)
    before = own.model_dump_json()
    _show_plot(app, win)
    assert plot_links_ui.bring_in(win, fall, box=_Box((True, {})))
    app.processEvents()
    [group] = _groups(win)
    assert group.title_label.text() == "From The Fall · 4"
    words = _texts(group)
    assert "The storm breaks" in words and "The keeper's debt · active" in words
    for card_words in ("Edit", "Delete", "↑", "↓"):
        assert card_words not in [b.text() for b in group.findChildren(QAbstractButton)]
    assert words.count("Open in The Fall") == 4 and words.count("Remove the link") == 4
    beside = [b for b in group.findChildren(QAbstractButton) if b.text() == "Show beside"]
    assert beside and all(b.isEnabled() for b in beside) and beside[0].toolTip()   # J.9: live
    # The screen's own lists hold only the first's items: a save writes nothing linked.
    assert "The storm breaks" not in [e.title for e in _pm(win).freytag_pyramid.events]
    assert [e.title for e in _pm(win).pyramid_visual.linked_events] == ["The storm breaks",
                                                                         "The pier falls"]
    win._auto_save_project()
    assert "The storm breaks" not in [e.title for e in plots.plot_of(p, None).freytag_pyramid.events]
    assert own.model_dump_json() == before
    assert "brings in the whole of The Fall's plot" in win.statusBar().currentMessage()
    win.manuscript_editor.manuscript_tree.run_undo()
    assert plot_links.links(p, None) == [] and not _groups(win)


def test_chosen_parts_and_remove_the_link_with_undo(app, main_window, tmp_path):
    from src.ui import plot_links_ui
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall, series = _ids(p)
    _fall_with_a_plot(p, fall)
    _show_plot(app, win)
    assert plot_links_ui.bring_in(win, fall, box=_Box(
        (False, {"events": ["f2"], "subplots": [], "promises": ["fp1"]})))
    [group] = _groups(win)
    assert group.title_label.text() == "From The Fall · 2"
    assert plot_links_ui.remove_link(win, fall, "events", "f2")
    assert plot_links.links(p, None) == [{"from": fall, "promises": ["fp1"]}]
    assert "nothing was deleted" in win.statusBar().currentMessage()
    win.manuscript_editor.manuscript_tree.run_undo()
    assert plot_links.links(p, None)[0]["events"] == ["f2"]
    assert [e.id for e in plots.plot_of(p, fall).freytag_pyramid.events] == ["f1", "f2"]


def test_a_deleted_item_is_counted_and_its_link_kept(app, main_window, tmp_path):
    from src.ui import plot_links_ui
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall, series = _ids(p)
    own = _fall_with_a_plot(p, fall)
    plot_links.link_items(p, None, fall, events=["f1", "f2"])
    own.freytag_pyramid.events = [e for e in own.freytag_pyramid.events if e.id != "f2"]
    _show_plot(app, win)
    plot_links_ui.refresh(win)
    [group] = _groups(win)
    assert any("1 linked event is no longer in The Fall · Remove the link" in t
               for t in _texts(group))
    assert plot_links_ui.remove_gone(win, fall, {"events": ["f2"]})
    assert plot_links.links(p, None) == [{"from": fall, "events": ["f1"]}]


def test_open_in_switches_and_chooses_the_item(app, main_window, tmp_path):
    from src.ui import plot_links_ui
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall, series = _ids(p)
    _fall_with_a_plot(p, fall)
    plot_links.link_all(p, None, fall)
    _show_plot(app, win)
    plot_links_ui.refresh(win)
    assert plot_links_ui.open_in(win, fall, "events", "f2")
    app.processEvents()
    assert p.active_subproject_id == fall
    assert _pm(win).event_timeline.selected_event_id() == "f2"
    assert [e.id for e in _pm(win).freytag_pyramid.events] == ["f1", "f2"]
    assert not _groups(win)                     # The Fall links nothing
    assert plot_links_ui.open_in(win, fall, "subplots", "fs1")
    assert _pm(win).subplot_list.currentItem().text().endswith("The keeper's debt")
    assert _pm(win)._ai_tabs_widget.currentIndex() == 1


# ── Give it a plot of its own… now links what it shared ───────────────

def test_give_own_links_the_whole_shared_plot_and_undo_shares_again(app, main_window, tmp_path,
                                                                    monkeypatch):
    from src.ui import subproject_plot_ui as spu
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall, series = _ids(p)
    chapter = p.get_subproject(fall).manuscript.chapters[0]
    chapter.planning.subplot_notes.append(SubplotNote(title="Walt's debt", subplot_id="s1"))
    shown = plot_reading.plot_for(p, fall)
    events = [e.id for e in shown.freytag_pyramid.events]
    subs = [s.id for s in shown.subplots]
    proms = [x.id for x in shown.promises]
    _switch(app, win, fall)
    _show_plot(app, win)
    asked = []
    monkeypatch.setattr(spu, "ask", lambda mw, title, text, yes: (asked.append(text), True)[1])
    assert spu.give_own(win)
    assert asked[-1].startswith("The Fall will start with an empty plot of its own that brings "
                                "in the whole of Night Shift's plot as a link")
    assert plots.plot_of(p, fall).freytag_pyramid.events == []
    whole = plot_reading.plot_for(p, fall)
    assert [e.id for e in whole.freytag_pyramid.events] == events
    assert [s.id for s in whole.subplots] == subs and [x.id for x in whole.promises] == proms
    assert "s1" in [s.id for s in whole.subplots]          # the chapter's note still resolves
    [group] = _groups(win)
    assert group.title_label.text().startswith("From Night Shift")
    win.manuscript_editor.manuscript_tree.run_undo()
    assert plots.state(p, fall) == plots.SHARES
    assert "plot_links" not in plot_links.store.load(p)
    assert [e.id for e in plot_reading.plot_for(p, fall).freytag_pyramid.events] == events


# ── Dropping an owner ──────────────────────────────────────────────────

def test_dropping_an_owner_asks_first_and_names_the_borrowers(app, main_window, tmp_path,
                                                              monkeypatch):
    from PyQt6.QtWidgets import QDialog, QLabel
    from src.ui import plot_links_ui
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall, series = _ids(p)
    _fall_with_a_plot(p, fall)
    plot_links.link_all(p, None, fall)
    win._auto_save_project()
    seen = []

    def exec_(dlg):
        seen.extend(lb.text() for lb in dlg.findChildren(QLabel))
        return QDialog.DialogCode.Rejected
    monkeypatch.setattr(QDialog, "exec", exec_)
    win.manuscript_editor._delete_subproject(fall)
    assert any("Night Shift brings in 4 items from this plot." in t for t in seen)
    assert p.get_subproject(fall) is not None                   # Cancel: nothing dropped
    monkeypatch.setattr(QDialog, "exec", lambda dlg: QDialog.DialogCode.Accepted)
    win.manuscript_editor._delete_subproject(fall)
    assert p.get_subproject(fall) is None
    assert plot_links.links(p, None) == [{"from": fall, "all": True}]   # kept
    _show_plot(app, win)
    plot_links_ui.refresh(win)
    [group] = _groups(win)
    assert any("The Fall is no longer here · Remove the link" in t for t in _texts(group))


# ── What a model is given ──────────────────────────────────────────────

def test_the_models_plot_context_is_unchanged_without_links_and_marked_with(
        app, main_window, tmp_path, monkeypatch):
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall, series = _ids(p)
    _fall_with_a_plot(p, fall)
    mine = win._build_chat_context(mode="plot", user_message="")
    monkeypatch.setattr(plot_reading, "plot_here", lambda project, marked=False:
                        project.story_planning)
    before = win._build_chat_context(mode="plot", user_message="")
    monkeypatch.undo()
    keys = [k for k in before if k.startswith("plot_")]
    assert keys and all(mine.get(k) == before[k] for k in keys)
    plot_links.link_items(p, None, fall, events=["f1"], subplots=["fs1"])
    ctx = win._build_chat_context(mode="plot", user_message="")
    assert "The storm breaks (from The Fall)" in ctx["plot_events"]
    assert "The keeper's debt (from The Fall)" in ctx["plot_subplots"]
    assert "(from The Fall)" not in json.dumps(p.model_dump(mode="json"))


# ── The box ────────────────────────────────────────────────────────────

def _long(tmp_path):
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import kind_samples
    p = kind_samples.build_hybrid(tmp_path)
    fall = p.subprojects[0].id
    own = plots.plot_of(p, fall) if plots.state(p, fall) == plots.OWN else plots.give_own(p, fall)
    own.freytag_pyramid.events = [PlotEvent(id=f"e{i}", title=f"Event number {i} on the long "
                                                              f"road to the harbour", act=1 + i % 3)
                                  for i in range(30)]
    return p, fall


def test_the_box_fits_small_screens_scrolls_and_finds(app, monkeypatch, tmp_path):
    from PyQt6.QtWidgets import QApplication
    from src.ui import plot_links_ui, theme
    p, fall = _long(tmp_path)
    for nocturne in (False, True):
        monkeypatch.setattr(theme, "is_nocturne", lambda n=nocturne: n)
        for scale in (1.0, 1.5):
            box = plot_links_ui.BringInBox(p, None, fall)
            box.resize(min(box.width(), int(1024 / scale)), min(box.height(), int(600 / scale)))
            box.show()
            QApplication.processEvents()
            assert box.width() <= int(1024 / scale) and box.height() <= int(600 / scale)
            assert box.go.isVisible() and box.go.geometry().bottom() <= box.height()
            assert box.area.verticalScrollBar().maximum() > 0           # the list scrolls
            assert box.find.isVisibleTo(box)                             # past twenty: Find
            assert box.whole.isChecked() and not box.list.isEnabled()
            assert box.answer() == (True, {})
            box.parts.setChecked(True)
            assert box.list.isEnabled() and not box.go.isEnabled()      # nothing ticked yet
            box.find.setText("number 7 ")
            shown = [b for b in box.ticks["events"] if not b.isHidden()]
            assert [b.property("item_id") for b in shown] == ["e7"]
            shown[0].setChecked(True)
            assert box.go.isEnabled()
            assert box.answer() == (False, {"events": ["e7"], "subplots": [], "promises": []})
            assert "These stay The Fall's." in box.say.text()
            assert "nothing is deleted" in box.say.text()
            box.close()
            box.deleteLater()


def test_a_novel_plot_screen_counts_are_the_baseline(app):
    """With one subproject the button is hidden and no group is drawn."""
    from PyQt6.QtWidgets import QAbstractButton
    from src.ui import plot_links_ui
    from src.ui.story_planning_widget import StoryPlanningWidget
    w = StoryPlanningWidget()
    n = len([b for b in w.findChildren(QAbstractButton) if b.isVisibleTo(w)])
    plot_links_ui.draw(w, WriterProject(name="Plain"))
    assert len([b for b in w.findChildren(QAbstractButton) if b.isVisibleTo(w)]) == n
    w.deleteLater()
