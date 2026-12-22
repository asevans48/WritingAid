"""J.8: the project's timeline ties the subprojects together
(subprojects.md, *The project's timeline*).

The data with no Qt; the boxes and the list on a real main window over
copies of the projects saved before phase J (tests/fixtures/before_phase_j);
no model runs; invented text only."""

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

from src.data import plot_links, safe_store, subproject_store  # noqa: E402
from src.data import timeline_links as tl  # noqa: E402
from src.models import subproject_plots as plots  # noqa: E402
from src.models.project import PlotEvent, Subplot, WriterProject  # noqa: E402
from src.models.worldbuilding_objects import HistoricalEvent  # noqa: E402


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    yield
    safe_store._reset_for_tests()


def _copy(tmp_path, name):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _ids(p):
    fall = next(sp.id for sp in p.subprojects if sp.name == "The Fall")
    series = next(sp.id for sp in p.subprojects if sp.name != "The Fall")
    return fall, series


def _file(path):
    return Path(path).with_name(Path(path).stem + ".subprojects.json")


def _unstamped(path):
    return re.sub(rb',\n  "updated_at": "[^"]*"\n}\s*$', b"\n}", Path(path).read_bytes())


def _summary_free(data):
    """The window writes its project summary's time on each open."""
    return re.sub(rb'"last_updated": "[^"]*"', b'"last_updated": ""', data)


def _world(p):
    """Three invented events on the project's timeline."""
    p.worldbuilding.historical_events = [
        HistoricalEvent(id="h1", name="The flood", date="Year 12", timestamp=12,
                        description="The river rose.", consequences="The pier was lost.",
                        key_figures=["Walt"]),
        HistoricalEvent(id="h2", name="The founding", date="Year 1", timestamp=1,
                        description="The town was made."),
        HistoricalEvent(id="h3", name="The quiet years", date=""),
    ]


def _storm(tmp_path):
    """The hybrid project: The Fall with a plot of its own; the first's
    plot with one event and a subplot; three timeline events."""
    path = _copy(tmp_path, "hybrid")
    p = WriterProject.load_project(str(path))
    fall, series = _ids(p)
    own = plots.give_own(p, fall)
    own.freytag_pyramid.events += [PlotEvent(id="f1", title="The storm breaks", act=1),
                                  PlotEvent(id="f2", title="The pier falls", act=2)]
    own.subplots.append(Subplot(id="fs1", title="The keeper's debt", description=""))
    first = plots.plot_of(p, None)
    first.freytag_pyramid.events.append(PlotEvent(id="m1", title="The first night", act=1))
    _world(p)
    p.save_project(str(path))
    return path, p, fall, series


# ── The data ───────────────────────────────────────────────────────────

def test_no_key_until_a_connection_is_made_and_unknown_keys_kept(tmp_path):
    path, p, fall, series = _storm(tmp_path)
    assert "timeline" not in subproject_store.load(p)
    assert tl.of_event(p, "h1") == [] and tl.for_scope(p, fall) == []
    subproject_store.change(p, lambda d: d.update({"someday": {"x": 1}}))
    assert tl.connect(p, "h1", fall)
    assert tl.connect(p, "h1", None, event="m1")
    assert tl.connect(p, "h2", fall, subplot="fs1")
    data = json.loads(_file(path).read_text())
    assert data["someday"] == {"x": 1}
    assert data["timeline"] == {"h1": [{"scope": fall}, {"scope": "main", "event": "m1"}],
                                "h2": [{"scope": fall, "subplot": "fs1"}]}
    before = tl.stored(p)
    assert tl.disconnect(p, "h2", fall, subplot="fs1")
    assert "h2" not in json.loads(_file(path).read_text())["timeline"]
    assert tl.restore(p, before) and tl.stored(p) == before
    for eid in ("h1",):
        tl.change_event(p, eid, remove=tl.of_event(p, eid, kept=True))
    tl.disconnect(p, "h2", fall, subplot="fs1")
    data = json.loads(_file(path).read_text())
    assert "timeline" not in data and data["someday"] == {"x": 1}   # an empty key goes


def test_reading_from_both_sides(tmp_path):
    path, p, fall, series = _storm(tmp_path)
    tl.connect(p, "h1", fall)
    tl.connect(p, "h1", fall, event="f2")
    tl.connect(p, "h2", None, event="m1")
    assert [c.kind for c in tl.of_event(p, "h1")] == [tl.WHOLE, tl.EVENT]
    assert [e.id for e in tl.for_scope(p, fall)] == ["h1"]
    assert [e.id for e in tl.for_scope(p, None)] == ["h2"]
    assert [e.id for e in tl.for_plot_item(p, fall, "f2")] == ["h1"]
    assert tl.for_plot_item(p, fall, "f1") == []
    assert tl.scopes_of(p, "h1") == [fall]
    assert tl.counts(p, "h1") == {"events": 1, "subplots": 0, "subprojects": 1}
    assert tl.summary(subproject_store.load(p)) == "3 timeline connection(s) on 2 event(s)"


def test_the_safety_check_counts_them_and_names_nothing():
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import check_project_safety as cps
    line = cps._side_summary("subprojects", {"version": 1, "timeline": {
        "h1": [{"scope": "main"}, {"scope": "a", "event": "e"}]}})
    assert line == "0 group(s), 2 timeline connection(s) on 1 event(s)"


def test_a_linked_item_is_stored_under_its_owner(tmp_path):
    path, p, fall, series = _storm(tmp_path)
    plot_links.link_all(p, None, fall)                  # the first brings in The Fall's plot
    assert tl.connect(p, "h1", None, event="f1")        # seen in the first's plot
    assert tl.stored(p) == {"h1": [{"scope": fall, "event": "f1"}]}
    assert [e.id for e in tl.for_plot_item(p, None, "f1")] == ["h1"]
    assert [e.id for e in tl.for_scope(p, fall)] == ["h1"] and tl.for_scope(p, None) == []
    # A sharing subproject's plot is the first's: its items are the first's.
    assert tl.connect(p, "h2", series, event="m1")
    assert tl.stored(p)["h2"] == [{"scope": "main", "event": "m1"}]


def test_what_is_gone_is_kept_and_not_given(tmp_path):
    path, p, fall, series = _storm(tmp_path)
    tl.connect(p, "h1", fall, event="f2")
    tl.connect(p, "h1", series)
    tl.connect(p, "h9", fall)                            # a timeline event that is gone
    own = plots.plot_of(p, fall)
    own.freytag_pyramid.events = [e for e in own.freytag_pyramid.events if e.id != "f2"]
    assert [c.kind for c in tl.of_event(p, "h1")] == [tl.WHOLE]
    assert [c.here for c in tl.of_event(p, "h1", kept=True)] == [False, True]
    if p.active_subproject_id == series:
        p.activate_subproject(None)
    assert p.delete_subproject(series, project_file=str(path))       # dropped: kept, not given
    assert tl.of_event(p, "h1") == []
    assert [c.here for c in tl.of_event(p, "h1", kept=True)] == [False, False]
    assert [e.id for e in tl.for_scope(p, fall)] == []       # h9 is not on the timeline
    assert len(tl.stored(p)["h1"]) == 2 and "h9" in tl.stored(p)       # all kept
    tl.connect(p, "h1", None)                            # a change keeps what is gone
    assert len(tl.stored(p)["h1"]) == 3
    assert tl.for_model(p, fall) == []


def test_for_model_in_date_order_with_names_only(tmp_path):
    path, p, fall, series = _storm(tmp_path)
    from src.models.project import Character
    p.characters = [Character(id="w", name="Walt", character_type="minor",
                              secret="Lives at 4 Pier Row")]
    tl.connect(p, "h3", fall)
    tl.connect(p, "h1", fall, event="f1")
    tl.connect(p, "h2", fall)
    got = tl.for_model(p, fall)
    assert [g["name"] for g in got] == ["The founding", "The flood", "The quiet years"]
    flood = got[1]
    assert flood["description"] == "The river rose." and flood["consequences"] == \
        "The pier was lost." and flood["date"] == "Year 12"
    assert flood["key_figures"] == ["Walt"] and flood["plot_items"] == ["The storm breaks"]
    assert "Pier Row" not in json.dumps(got)
    assert tl.for_model(p, series) == []
    plot_links.link_items(p, None, fall, events=["f1"])  # the first reads f1 through its link
    assert [g["name"] for g in tl.for_model(p, None)] == ["The flood"]


def test_a_novel_project_is_byte_for_byte(tmp_path):
    path = _copy(tmp_path, "novel_plain")
    p = WriterProject.load_project(str(path))
    p.save_project(str(path))
    settled = _unstamped(path)
    p = WriterProject.load_project(str(path))
    assert tl.for_model(p, None) == [] and tl.of_event(p, "x") == []
    p.save_project(str(path))
    assert _unstamped(path) == settled
    assert not _file(path).exists()


def test_the_remove_sentence():
    from src.ui import subproject_words as sw
    assert sw.tl_remove_note(3, 0, 2) == \
        "Connected to 3 plot events in 2 subprojects. They are not deleted."
    assert sw.tl_remove_note(1, 1, 1) == \
        "Connected to 1 plot event and 1 subplot in 1 subproject. They are not deleted."
    assert sw.tl_remove_note(0, 0, 2) == "Appears in 2 subprojects. Nothing in them is deleted."
    assert sw.tl_remove_note(0, 0, 0) == ""


# ── On screen ──────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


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


def _open(app, win, path):
    win.current_project = WriterProject.load_project(str(path))
    win._load_project_into_ui()
    from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
    app.processEvents()
    return win.current_project


def _builder(win):
    return win.worldbuilding_widget.history_widget


def _event_box(win, eid=None):
    from src.ui.worldbuilding.timeline_builder import HistoricalEventEditorDialog
    b = _builder(win)
    ev = next(e for e in b.events if e.id == eid) if eid else None
    return HistoricalEventEditorDialog(event=ev, parent=b)


def _plot_box(win, eid=None):
    from src.ui.plot.plot_event_editor import PlotEventEditor
    pm = win.story_planning_widget.plot_manager
    ev = next(e for e in pm.freytag_pyramid.events if e.id == eid) if eid else None
    return PlotEventEditor(event=ev, available_characters=[], available_subplots=pm.subplots,
                           parent=pm)


def _show_plot(app, win):
    from src.ui import screen_groups as sg
    sg.show(win, win.story_planning_widget)
    app.processEvents()


def _storm_window(app, win, tmp_path):
    path, p, fall, series = _storm(tmp_path)
    p = _open(app, win, path)
    return path, p, fall, series


def _row_texts(b):
    from PyQt6.QtCore import Qt
    return {b.event_list.item(i).data(Qt.ItemDataRole.UserRole): b.event_list.item(i).text()
            for i in range(b.event_list.count())}


def test_a_novel_is_byte_for_byte_after_opening_the_two_boxes(app, main_window, tmp_path):
    win = main_window
    path = _copy(tmp_path, "novel_plain")
    p = WriterProject.load_project(str(path))
    _world(p)
    p.story_planning.freytag_pyramid.events.append(PlotEvent(id="n1", title="The arrival"))
    p.save_project(str(path))
    p = _open(app, win, path)
    _show_plot(app, win)
    win._auto_save_project()                      # settled by the screens (a sort order)
    settled = _unstamped(path)
    p = _open(app, win, path)
    _show_plot(app, win)
    box = _event_box(win, "h1")
    state = box._tl_appears
    assert state.button.text() == "Change… ▾" and state.button.isEnabled()
    from src.ui import timeline_links_ui as tlu
    lst = tlu.change_list(state)                         # one subproject: that one and its plot
    texts = [b.text() for b in state.boxes]
    assert texts[0] == "Harbour Light" and "The arrival" in texts
    assert len([b for b in state.boxes if not b.conn.item]) == 1
    lst.deleteLater()
    box.reject()
    pbox = _plot_box(win, "n1")
    assert pbox._tl_on.label.text() == "Not on the project's timeline yet."
    pbox.reject()
    assert not _builder(win)._tl_filter.isVisibleTo(win)            # one subproject: no filter
    win._auto_save_project()
    assert _summary_free(_unstamped(path)) == _summary_free(settled)
    assert not _file(path).exists()


def test_connect_from_the_timeline_and_the_plot_shows_it(app, main_window, tmp_path):
    from src.ui import timeline_links_ui as tlu
    win = main_window
    path, p, fall, series = _storm_window(app, win, tmp_path)
    box = _event_box(win, "h1")
    state = box._tl_appears
    area = tlu.change_list(state)
    by_text = {b.text(): b for b in state.boxes}
    assert {"The Fall", "The storm breaks", "Subplot: The keeper's debt", "The first night",
            "Night Shift: the series"} <= set(by_text)
    shares = [b for b in state.boxes if b.text() == "Night Shift: the series"]
    assert shares                                     # a sharing one: the subproject only
    by_text["The Fall"].setChecked(True)
    by_text["The storm breaks"].setChecked(True)
    assert [c.text() for c in state.chips] == ["The Fall", "The Fall · The storm breaks"]
    assert "timeline" not in subproject_store.load(p)   # kept only on Save
    box._save_and_accept()
    assert tl.stored(p) == {"h1": [{"scope": fall}, {"scope": fall, "event": "f1"}]}
    _builder(win)._update_list()                  # as Edit does after the box
    rows = _row_texts(_builder(win))
    assert rows["h1"].startswith("The flood")
    lst = _builder(win).event_list
    item = next(lst.item(i) for i in range(lst.count()) if lst.item(i).data(0x0100) == "h1")
    assert item.data(tlu.CHIPS) == ["The Fall"] and "The Fall" in item.toolTip()
    # The plot side: The Fall's event shows it.
    win.manuscript_editor.switch_subproject(fall)
    _show_plot(app, win)
    pbox = _plot_box(win, "f1")
    assert "The flood · Year 12" in pbox._tl_on.label.text()
    # Disconnect from the plot side.
    menu = pbox._tl_on.menu
    tlu.fill_connect_menu(pbox._tl_on, menu)
    assert [a.text() for a in menu.actions()] == ["The founding · Year 1", "The flood · Year 12",
                                                  "The quiet years"]
    flood = next(a for a in menu.actions() if a.text().startswith("The flood"))
    assert flood.isChecked()
    flood.setChecked(False)
    founding = next(a for a in menu.actions() if a.text().startswith("The founding"))
    founding.setChecked(True)
    pbox._save()
    assert tl.stored(p) == {"h1": [{"scope": fall}], "h2": [{"scope": fall, "event": "f1"}]}
    box2 = _event_box(win, "h2")
    assert [c.text() for c in box2._tl_appears.chips] == ["The Fall · The storm breaks"]
    box2.reject()


def test_the_list_chips_the_filter_and_the_drawn_timeline(app, main_window, tmp_path):
    from src.ui import timeline_links_ui as tlu
    win = main_window
    path, p, fall, series = _storm_window(app, win, tmp_path)
    tl.connect(p, "h1", fall)
    tl.connect(p, "h2", None)
    tl.connect(p, "h2", series)
    b = _builder(win)
    b._update_list()
    combo = b._tl_filter
    assert combo.isVisibleTo(win.worldbuilding_widget) or not combo.isHidden()
    assert [combo.itemText(i) for i in range(combo.count())] == \
        ["All", "Night Shift", "The Fall", "Night Shift: the series"]
    combo.setCurrentIndex(combo.findData(fall))
    assert list(_row_texts(b)) == ["h1"]
    assert [e.id for e in b.timeline_viz.events] == ["h1"]
    combo.setCurrentIndex(0)
    assert set(_row_texts(b)) == {"h1", "h2", "h3"} and len(b.timeline_viz.events) == 3
    assert b.event_list.itemDelegate() is b._tl_delegate        # the chips' painter
    from src.ui import timeline_links_ui as tlu2
    lst = b.event_list
    chips = {lst.item(i).data(0x0100): lst.item(i).data(tlu2.CHIPS) for i in range(lst.count())}
    assert chips == {"h1": ["The Fall"], "h2": ["Night Shift", "Night Shift: th…"],
                     "h3": None}
    assert not lst.grab().isNull()
    assert tlu.chips_for(["A", "B", "C"]) == ["A", "B", "C"]
    assert tlu.chips_for(["A", "B", "C", "D", "E"]) == ["A", "B", "C", "+2"]
    assert tlu.chips_for(["A very long subproject name"]) == ["A very long sub…"]


def test_add_to_the_project_timeline_and_undo(app, main_window, tmp_path):
    win = main_window
    path, p, fall, series = _storm_window(app, win, tmp_path)
    win.manuscript_editor.switch_subproject(fall)
    _show_plot(app, win)
    pm = win.story_planning_widget.plot_manager
    ev = pm.freytag_pyramid.events[0]
    ev.description, ev.outcome, ev.related_characters = "Waves.", "The pier goes.", ["Walt", "Ada"]
    pbox = _plot_box(win, ev.id)
    pbox._tl_on.add_btn.setChecked(True)
    assert "will be added to the project's timeline when you save" in pbox._tl_on.label.text()
    pbox._save()
    b = _builder(win)
    made = b.events[-1]
    assert (made.name, made.date, made.description, made.consequences, made.key_figures) == \
        ("The storm breaks", "", "Waves.", "The pier goes.", ["Walt", "Ada"])
    assert made.id in _row_texts(b)
    assert tl.stored(p)[made.id] == [{"scope": fall, "event": ev.id}]
    assert "Added “The storm breaks” to the project's timeline" in \
        win.statusBar().currentMessage()
    win.manuscript_editor.manuscript_tree.run_undo()
    assert made.id not in [e.id for e in b.events]
    assert made.id not in (tl.stored(p) or {})
    # Again, then the writer gives it a date: Undo keeps it and says why.
    pbox = _plot_box(win, ev.id)
    pbox._tl_on.add_btn.setChecked(True)
    pbox._save()
    made = b.events[-1]
    made.date = "Year 13"
    win.manuscript_editor.manuscript_tree.run_undo()
    assert made in b.events
    assert "was changed on the project's timeline since it was added, so it was kept" in \
        win.statusBar().currentMessage()
    win._auto_save_project()
    assert made.id in [e.id for e in p.worldbuilding.historical_events]   # the World screen's save


def test_a_new_plot_event_and_a_subplot_connect_on_save(app, main_window, tmp_path):
    from src.ui import timeline_links_ui as tlu
    from src.ui.plot.plot_manager import SubplotEditor
    win = main_window
    path, p, fall, series = _storm_window(app, win, tmp_path)
    win.manuscript_editor.switch_subproject(fall)
    _show_plot(app, win)
    pm = win.story_planning_widget.plot_manager
    pbox = _plot_box(win)
    assert pbox._tl_on.item_id == ""
    pbox.title_edit.setText("The lamp goes out")
    tlu.fill_connect_menu(pbox._tl_on, pbox._tl_on.menu)
    pbox._tl_on.menu.actions()[0].setChecked(True)        # The founding
    pbox._save()
    pm.freytag_pyramid.events.append(pbox.get_event())
    new_id = pbox.get_event().id
    assert tl.stored(p)["h2"] == [{"scope": fall, "event": new_id}]
    app.processEvents()
    assert [c.kind for c in tl.of_event(p, "h2", tlu.live_extra(win, p))] == [tl.EVENT]
    sbox = SubplotEditor(subplot=pm.subplots[0], parent=pm)
    assert sbox._tl_on.label.text() == "Not on the project's timeline yet."
    tlu.fill_connect_menu(sbox._tl_on, sbox._tl_on.menu)
    sbox._tl_on.menu.actions()[1].setChecked(True)        # The flood
    sbox._save()
    assert tl.stored(p)["h1"] == [{"scope": fall, "subplot": "fs1"}]


def test_the_link_goes_to_the_event_on_the_project_timeline(app, main_window, tmp_path):
    from src.ui import screen_groups as sg, timeline_links_ui as tlu
    win = main_window
    path, p, fall, series = _storm_window(app, win, tmp_path)
    tl.connect(p, "h3", None, event="m1")
    _show_plot(app, win)
    pbox = _plot_box(win, "m1")
    assert "href='h3'" in pbox._tl_on.label.text()
    b = _builder(win)
    b.filter_sort.filter_edit.setText("flood")             # h3 filtered out
    assert tlu.go_from_box(pbox._tl_on, "h3")
    app.processEvents()
    assert sg.current_screen(win) is win.worldbuilding_widget
    assert b.event_list.currentItem().data(0x0100) == "h3"
    world = win.worldbuilding_widget
    assert world.section_combo.currentText().startswith("History & Timeline")


def test_deleting_a_connected_timeline_event_asks_and_keeps_them(app, main_window, tmp_path,
                                                                monkeypatch):
    from PyQt6.QtWidgets import QMessageBox
    win = main_window
    path, p, fall, series = _storm_window(app, win, tmp_path)
    tl.connect(p, "h1", fall, event="f1")
    tl.connect(p, "h1", fall, event="f2")
    tl.connect(p, "h1", None, event="m1")
    b = _builder(win)
    b._update_list()
    asked = []
    monkeypatch.setattr(QMessageBox, "question", staticmethod(
        lambda *a, **k: (asked.append(a[2]), QMessageBox.StandardButton.Yes)[1]))
    lst = b.event_list
    lst.setCurrentItem(next(lst.item(i) for i in range(lst.count())
                            if lst.item(i).data(0x0100) == "h1"))
    b._remove_event()
    assert asked[-1] == ("Remove event 'The flood'?\n\nConnected to 3 plot events in 2 "
                         "subprojects. They are not deleted.")
    assert "h1" not in [e.id for e in b.events]
    assert len(tl.stored(p)["h1"]) == 3                     # kept, unread
    assert tl.for_scope(p, fall, events=b.events) == []
    assert tl.for_plot_item(p, fall, "f1", events=b.events) == []


def test_unsaved_project_greys_the_buttons(app, main_window):
    win = main_window
    p = WriterProject(name="Scratch")
    win.current_project = p
    win._load_project_into_ui()
    from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
    app.processEvents()
    box = _event_box(win)
    assert not box._tl_appears.button.isEnabled()
    assert "Save the project first" in box._tl_appears.button.toolTip()
    box.reject()


def test_the_boxes_fit_small_screens_in_both_themes(app, main_window, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QApplication
    from src.ui import theme, timeline_links_ui as tlu
    win = main_window
    path, p, fall, series = _storm_window(app, win, tmp_path)
    own = plots.plot_of(p, fall)
    own.freytag_pyramid.events += [PlotEvent(id=f"x{i}", title=f"A long event name number {i} "
                                             f"on the road down to the harbour", act=1)
                                   for i in range(40)]
    for nocturne in (False, True):
        monkeypatch.setattr(theme, "is_nocturne", lambda n=nocturne: n)
        for scale in (1.0, 1.5):
            w, h = int(1024 / scale), int(600 / scale)
            box = _event_box(win, "h1")
            state = box._tl_appears
            for scope in (None, fall, series):
                state.set(tl.Conn(tl._key(scope), tl.WHOLE), True)
            state.set(tl.Conn(fall, tl.EVENT, "f1"), True)
            box.resize(min(box.width(), w), min(box.height(), h))
            box.show()
            QApplication.processEvents()
            assert box.width() <= w and box.height() <= h
            host = state.chips_host
            assert host.width() <= box.width()                # the row wraps
            assert max(c.geometry().right() for c in state.chips) <= host.width()
            area = tlu.change_list(state)
            assert area.height() < sum(b.sizeHint().height() for b in state.boxes)   # scrolls
            area.deleteLater()
            box.reject()
            pbox = _plot_box(win, "m1")
            pbox.resize(min(pbox.width(), w), min(pbox.height(), h))
            pbox.show()
            QApplication.processEvents()
            on = pbox._tl_on
            assert pbox.width() <= w and pbox.height() <= h
            assert on.add_btn.geometry().right() <= on.add_btn.parentWidget().width()
            pbox.reject()
