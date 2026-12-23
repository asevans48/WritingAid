"""PC.6: marking a point of change, on the two timelines and in a part
(points_of_change.md, *The point of change*). Boxes and the chooser on a
stand-in window that holds the project; no main window."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_j"

from src.data import change_points as cp  # noqa: E402
from src.data import change_store as store  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.models.project import PlotEvent, WriterProject  # noqa: E402
from src.models.worldbuilding_objects import HistoricalEvent  # noqa: E402


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _fresh():
    safe_store._reset_for_tests()
    store._reset_for_tests()
    yield
    safe_store._reset_for_tests()
    store._reset_for_tests()


def _copy(tmp_path, name="novel_novellas"):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _unstamped(path):
    return re.sub(rb'(?m)^  "updated_at": "[^"]*",?\n', b"", path.read_bytes())


class _Plot:
    def __init__(self, pm):
        self.plot_manager = pm


def _host(app, project, with_plot=False):
    """A stand-in for the main window: it holds the project (and the Plot
    screen's plot manager when asked)."""
    from PyQt6.QtWidgets import QWidget

    class Host(QWidget):
        pass
    host = Host()
    host.current_project = project
    if with_plot:
        from src.ui.plot.plot_manager import PlotManagerWidget
        pm = PlotManagerWidget()
        pm.setParent(host)
        pm.freytag_pyramid = project.story_planning.freytag_pyramid.model_copy(deep=True)
        host.story_planning_widget = _Plot(pm)
    return host


def _plot_box(host, event=None, parent=None):
    from src.ui.plot.plot_event_editor import PlotEventEditor
    subplots = host.current_project.story_planning.subplots     # the box keeps those it lists
    return PlotEventEditor(event=event, available_characters=[], available_subplots=subplots,
                           parent=parent or host)


def _world_box(host, event=None):
    from src.ui.worldbuilding.timeline_builder import HistoricalEventEditorDialog
    return HistoricalEventEditorDialog(event=event, parent=host)


# ── The boxes (stored: run) ───────────────────────────────────────────

def test_ticking_and_unticking_in_the_plot_events_box(app, tmp_path):
    p = WriterProject.load_project(str(_copy(tmp_path)))
    host = _host(app, p)
    ev = p.story_planning.freytag_pyramid.events[1]
    box = _plot_box(host, ev)
    assert not box._pc_tick.tick.isChecked() and not box._pc_tick.part.isVisibleTo(box)
    box._pc_tick.tick.setChecked(True)
    box._pc_tick.part.setCurrentIndex(box._pc_tick.part.findData("c2"))
    box._save()
    assert cp.is_marked(p, "plot:main:e2") and cp.part_of(p, "plot:main:e2") == "c2"
    box = _plot_box(host, ev)
    assert box._pc_tick.tick.isChecked() and box._pc_tick.chosen_part() == "c2"
    box._pc_tick.tick.setChecked(False)
    box._save()
    assert not cp.is_marked(p, "plot:main:e2")
    assert json.loads(store.path(p).read_text())["unmarked"] == {"plot:main:e2": {"part": "c2"}}
    host.deleteLater()


def test_ticking_and_unticking_in_the_world_events_box(app, tmp_path):
    p = WriterProject.load_project(str(_copy(tmp_path)))
    p.worldbuilding.historical_events = [HistoricalEvent(id="h1", name="The flood", date="1955")]
    host = _host(app, p)
    box = _world_box(host, p.worldbuilding.historical_events[0])
    box._pc_world[3].setChecked(True)
    box._save_and_accept()
    assert cp.is_marked(p, "world:h1")
    box = _world_box(host, p.worldbuilding.historical_events[0])
    assert box._pc_world[3].isChecked()
    box._pc_world[3].setChecked(False)
    box._save_and_accept()
    assert not cp.is_marked(p, "world:h1")
    host.deleteLater()


def test_a_project_from_before_is_byte_for_byte_after_opening_every_box(app, tmp_path):
    path = _copy(tmp_path, "novel_plain")
    p = WriterProject.load_project(str(path))
    p.save_project(str(path))
    settled = _unstamped(path)
    p = WriterProject.load_project(str(path))
    p.worldbuilding.historical_events = [HistoricalEvent(id="h1", name="The flood", date="1955")]
    host = _host(app, p)
    for ev in p.story_planning.freytag_pyramid.events + [None]:
        box = _plot_box(host, ev)
        box.reject()
    box = _plot_box(host, p.story_planning.freytag_pyramid.events[0])
    box._save()                                     # saved, the tick left off
    for ev in (p.worldbuilding.historical_events[0], None):
        _world_box(host, ev).reject()
    p.worldbuilding.historical_events = []
    p.save_project(str(path))
    assert _unstamped(path) == settled
    assert not store.path(p).exists()
    host.deleteLater()


# ── Mark a point of change here… (stored: run) ────────────────────────

def _accept_with(title):
    def run(box):
        box.title_edit.setText(title)
        box._save()
        return box.result()
    return run


def test_mark_a_point_of_change_here_adds_one_event_placed_and_marked(app, tmp_path, monkeypatch):
    from src.ui import change_points_ui as ui
    from src.ui.plot.plot_event_editor import PlotEventEditor
    p = WriterProject.load_project(str(_copy(tmp_path)))
    host = _host(app, p, with_plot=True)
    pm = host.story_planning_widget.plot_manager
    before = [e.id for e in pm.freytag_pyramid.events]
    monkeypatch.setattr(PlotEventEditor, "exec", _accept_with("The bridge falls"))
    assert ui.mark_here(host, None, "c3")
    added = [e for e in pm.freytag_pyramid.events if e.id not in before]
    assert len(added) == 1 and added[0].title == "The bridge falls"
    assert added[0].act == 1                         # the last act used
    pid = cp.plot_id(None, added[0].id)
    assert cp.is_marked(p, pid) and cp.part_of(p, pid) == "c3"
    assert getattr(pm, "_pc_pending", None) is None
    host.deleteLater()


def test_cancel_adds_nothing_and_writes_no_file(app, tmp_path, monkeypatch):
    from src.ui import change_points_ui as ui
    from src.ui.plot.plot_event_editor import PlotEventEditor
    p = WriterProject.load_project(str(_copy(tmp_path)))
    host = _host(app, p, with_plot=True)
    pm = host.story_planning_widget.plot_manager
    n = len(pm.freytag_pyramid.events)
    monkeypatch.setattr(PlotEventEditor, "exec", lambda box: (box.reject(), box.result())[-1])
    assert not ui.mark_here(host, None, "c3")
    assert len(pm.freytag_pyramid.events) == n
    assert not store.path(p).exists()
    host.deleteLater()


def test_a_shared_plots_part_goes_in_the_plot_it_shares_and_the_box_says_so(app, tmp_path,
                                                                               monkeypatch):
    from src.ui import change_points_ui as ui
    from src.ui.plot.plot_event_editor import PlotEventEditor
    p = WriterProject.load_project(str(_copy(tmp_path)))
    fall = p.subprojects[0]
    p.activate_subproject(fall.id)                   # The Fall shares the first's plot
    host = _host(app, p, with_plot=True)
    seen = {}

    def run(box):
        from PyQt6.QtWidgets import QLabel
        from src.ui.kind_words import kids
        seen["note"] = [w.text() for w in kids(box, QLabel) if "shares" in w.text()]
        box.title_edit.setText("The pier burns")
        box._save()
        return box.result()
    monkeypatch.setattr(PlotEventEditor, "exec", run)
    assert ui.can_mark_here(host, p, fall.id)
    assert ui.mark_here(host, fall.id, "f2")
    assert seen["note"] and "Harbour Light" in seen["note"][0]
    pid = next(k for k in cp.marked(p))
    assert pid.startswith("plot:main:") and cp.part_of(p, pid) == "f2"
    host.deleteLater()


# ── The chooser ───────────────────────────────────────────────────────

def test_the_chooser_lists_the_points_in_order_with_their_groups(app, tmp_path):
    from src.ui import change_points_ui as ui
    p = WriterProject.load_project(str(_copy(tmp_path)))
    fp = p.story_planning.freytag_pyramid
    fp.num_acts, fp.act_names = 2, ["The sale", "The storm"]
    fp.events = [PlotEvent(id="a2", title="The ferry", act=2),
                 PlotEvent(id="a1", title="The audit", act=1),
                 PlotEvent(id="x3", title="Gone act", act=3)]
    p.worldbuilding.historical_events = [HistoricalEvent(id="h1", name="The flood", date="1955")]
    assert ui.entries(p)[-1] == (ui.HEAD, "No point of change yet: tick A point of change in "
                                 "a plot event's box, or a world event's.", "")
    for pid in ("plot:main:a2", "plot:main:a1", "plot:main:x3", "world:h1"):
        assert cp.mark(p, pid)
    got = ui.entries(p)
    assert got == [
        (ui.POINT, "The start", "start"),
        (ui.HEAD, "Harbour Light", ""),
        (ui.HEAD, "The sale", ""), (ui.POINT, "The audit", "plot:main:a1"),
        (ui.HEAD, "The storm", ""), (ui.POINT, "The ferry", "plot:main:a2"),
        (ui.HEAD, "In an act you have taken out", ""), (ui.POINT, "Gone act", "plot:main:x3"),
        (ui.HEAD, "Not in a subproject yet", ""), (ui.POINT, "The flood · 1955", "world:h1")]
    box = ui.Chooser(p)
    assert box.points() == ["start", "plot:main:a1", "plot:main:a2", "plot:main:x3", "world:h1"]
    assert box.point() == "start" and box.set_point("plot:main:a2")
    from PyQt6.QtWidgets import QMenu
    menu = QMenu()
    picked = []
    assert ui.fill_menu(menu, p, picked.append, chosen="plot:main:a1") == 4
    act = next(a for a in menu.actions() if a.data() == "world:h1")
    act.trigger()
    assert picked == ["world:h1"]
    assert next(a for a in menu.actions() if a.data() == "plot:main:a1").isChecked()
    box.deleteLater()
    menu.deleteLater()


# ── The marks drawn ───────────────────────────────────────────────────

def test_the_mark_is_drawn_on_a_marked_card_and_not_on_others(app, tmp_path):
    from src.ui import change_points_ui as ui
    from src.ui.plot.plot_timeline import PlotTimelineWidget
    p = WriterProject.load_project(str(_copy(tmp_path)))
    host = _host(app, p)
    assert cp.mark(p, "plot:main:e2")
    tl = PlotTimelineWidget(host)
    fp = p.story_planning.freytag_pyramid
    tl.set_events(fp.events, fp.num_acts, fp.act_names)
    from PyQt6.QtWidgets import QFrame
    from src.ui.kind_words import kids
    cards = {c.event_id: c for c in kids(tl, QFrame, "plotEventCard")}
    assert set(cards) == {"e1", "e2", "e3"}
    marked = {eid for eid, c in cards.items() if getattr(c, "_pc_mark", None) is not None}
    assert marked == {"e2"}
    menu = ui.card_menu(tl, cards["e3"])
    act = menu.actions()[0]
    assert act.text() == "A point of change" and not act.isChecked()
    act.trigger()
    assert cp.is_marked(p, "plot:main:e3") and cards["e3"]._pc_mark is not None
    menu.deleteLater()
    host.deleteLater()


@pytest.mark.parametrize("marks", [(), ("plot:main:e2",), ("plot:main:e1", "plot:main:e3")])
def test_the_changes_file_is_asked_once_for_each_drawing_of_plot(app, tmp_path, monkeypatch, marks):
    """SP.19: one drawing of Plot ▸ Timeline asks for the changes file once,
    whatever the number of cards (it was once for each card), and the marks
    drawn are the same; each new drawing asks again, so a mark made between
    two drawings is drawn."""
    from PyQt6.QtWidgets import QFrame
    from src.ui.kind_words import kids
    from src.ui.plot.plot_timeline import PlotTimelineWidget
    p = WriterProject.load_project(str(_copy(tmp_path)))
    host = _host(app, p)
    for point in marks:
        assert cp.mark(p, point)
    asked = []
    real = store.read
    monkeypatch.setattr(store, "read", lambda project: asked.append(1) or real(project))
    tl = PlotTimelineWidget(host)
    fp = p.story_planning.freytag_pyramid
    tl.set_events(fp.events, fp.num_acts, fp.act_names)
    cards = {c.event_id: c for c in kids(tl, QFrame, "plotEventCard")}
    assert len(cards) == 3 and len(asked) == 1
    drawn = {eid for eid, c in cards.items() if getattr(c, "_pc_mark", None) is not None}
    assert drawn == {m.rsplit(":", 1)[1] for m in marks}
    monkeypatch.setattr(store, "read", real)
    assert cp.mark(p, "plot:main:e1") or "plot:main:e1" in marks
    monkeypatch.setattr(store, "read", lambda project: asked.append(1) or real(project))
    asked.clear()
    tl.set_events(fp.events, fp.num_acts + 1, list(fp.act_names) + ["More"])   # drawn again
    cards = {c.event_id: c for c in kids(tl, QFrame, "plotEventCard")}
    assert len(asked) == 1
    drawn = {eid for eid, c in cards.items() if getattr(c, "_pc_mark", None) is not None}
    assert drawn == {m.rsplit(":", 1)[1] for m in marks} | {"e1"}
    host.deleteLater()


def test_a_marked_world_row_and_place_it(app, tmp_path):
    from src.ui import change_points_ui as ui
    from src.ui.worldbuilding.timeline_builder import TimelineBuilderWidget
    p = WriterProject.load_project(str(_copy(tmp_path)))
    host = _host(app, p)
    b = TimelineBuilderWidget()
    b.setParent(host)
    b.load_events([HistoricalEvent(id="h1", name="The flood", date="1955"),
                   HistoricalEvent(id="h2", name="The fire", date="1960")])
    assert cp.mark(p, "world:h1")
    b._update_list()
    texts = {b.event_list.item(i).data(0x0100): b.event_list.item(i).text()
             for i in range(b.event_list.count())}
    assert texts["h1"].startswith("◆ ") and not texts["h2"].startswith("◆ ")
    item = next(b.event_list.item(i) for i in range(b.event_list.count())
                if b.event_list.item(i).data(0x0100) == "h1")
    menu = ui.world_menu(b, item)
    assert [a.text() for a in menu.actions()] == ["A point of change", "Place it…"]
    menu.actions()[0].trigger()                     # unmarked from the row
    assert not cp.is_marked(p, "world:h1")
    assert not item.text().startswith("◆ ")
    menu.deleteLater()
    host.deleteLater()
