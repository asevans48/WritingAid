"""SP.7: Plot's cards are built when what they show has changed, and kept when
it has not. Every input of the stamp is changed once, and the list is then
held to one built afresh. Cards are counted; nothing here asserts a time."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, List

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
for folder in (ROOT / "scripts", ROOT / "tests"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from measure_speed import count_calls  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models import subproject_plots as plots  # noqa: E402
from src.models.project import PlotEvent, WriterProject  # noqa: E402
from test_plot_links_ui import (  # noqa: E402,F401  (a real main window, hybrid projects)
    _copy, _fall_with_a_plot, _groups, _ids, _open, _pm, _quiet_store, _show_plot, _switch, _texts,
    app, main_window)

ACTS = ["Act I", "Act II", "Act III"]


def _events() -> List[PlotEvent]:
    return [PlotEvent(id="a", title="The lamp goes out", description="At nine.", act=1,
                      stage="exposition", sort_order=1, intensity=20),
            PlotEvent(id="b", title="The boat is late", description="No word.", act=1,
                      stage="rising_action", sort_order=1, intensity=40),
            PlotEvent(id="c", title="The keeper lies", description="Twice.", act=1,
                      stage="rising_action", sort_order=2, intensity=50),
            PlotEvent(id="d", title="The pier falls", description="", act=2,
                      stage="climax", sort_order=1, intensity=90)]


@pytest.fixture
def timeline(app):
    """A shown Timeline with four events, as its host fills it."""
    from src.ui.plot.plot_timeline import PlotTimelineWidget
    before = pk.current()
    pk.set_current(None)
    tl = PlotTimelineWidget()
    tl.resize(700, 800)
    tl.show()
    tl.given = [_events(), 3, list(ACTS)]
    tl.set_events(*tl.given)
    app.processEvents()
    yield tl
    tl.hide()
    tl.deleteLater()
    pk.set_current(before)


@pytest.fixture
def built():
    from src.ui.plot import plot_timeline
    with count_calls(plot_timeline, "_EventCard") as calls:
        yield calls


def _in(layout: Any) -> List[Any]:
    """Every widget in ``layout``, in order, those inside widgets after them."""
    found = []
    for i in range(layout.count()):
        item = layout.itemAt(i)
        if item.widget() is not None:
            found.append(item.widget())
            if item.widget().layout() is not None:
                found += _in(item.widget().layout())
        elif item.layout() is not None:
            found += _in(item.layout())
    return found


def drawn(tl: Any) -> List[Any]:
    """What the list shows, in order: words, looks, what can be pressed."""
    from PyQt6.QtWidgets import QApplication
    QApplication.processEvents()                         # a widget just added is shown a turn later
    out = []
    for w in _in(tl._content_layout):
        words = w.text() if hasattr(w, "text") else ""
        out.append((type(w).__name__, words, w.isEnabled(), w.isHidden(), w.toolTip(),
                    w.styleSheet(), w.font().toString(), getattr(w, "event_id", "")))
    return out


def afresh(tl: Any) -> List[Any]:
    """The same events in a list built from nothing, as wide."""
    from src.ui.plot.plot_timeline import PlotTimelineWidget
    new = PlotTimelineWidget()
    new.resize(tl.size())
    new.show()
    new.set_events(list(tl._events), tl._num_acts, list(tl._act_names))
    got = drawn(new)
    new.hide()
    new.deleteLater()
    return got


def settle(app: Any, tl: Any) -> None:
    """Until the width has settled and the list has been laid out for it."""
    end = time.monotonic() + 10
    while True:
        app.processEvents()
        if not tl._settled.isActive():
            return
        assert time.monotonic() < end
        time.sleep(0.005)


# ── Nothing changed ────────────────────────────────────────────────────

def test_the_same_plot_given_again_builds_nothing(timeline, built):
    cards = [id(w) for w in _in(timeline._content_layout)]
    timeline.set_events(*timeline.given)
    timeline.set_events(_events(), 3, list(ACTS))        # equal, not the same objects
    timeline._render()
    assert built.total == 0
    assert [id(w) for w in _in(timeline._content_layout)] == cards


def test_an_empty_plot_is_drawn_and_kept(timeline, built):
    timeline.set_events([], 2, ["One", "Two"])
    first = drawn(timeline)
    kept = _in(timeline._content_layout)[0]
    timeline.set_events([], 2, ["One", "Two"])
    assert built.total == 0 and _in(timeline._content_layout)[0] is kept
    assert "No plot events yet" in first[0][1] and drawn(timeline) == afresh(timeline) == first


# ── Each input ─────────────────────────────────────────────────────────

def _title(given):
    given[0][0].title = "The lamp is lit"


def _text(given):
    given[0][0].description = "At ten."


def _act(given):
    given[0][0].act = 2


def _stage(given):
    given[0][1].stage = "climax"


def _order(given):
    given[0][1].sort_order, given[0][2].sort_order = 2, 1


def _order_of_two_alike(given):
    given[0][1].sort_order = given[0][2].sort_order      # two alike stand as they are listed
    given[0][1], given[0][2] = given[0][2], given[0][1]


def _intensity(given):
    given[0][3].intensity = 10


def _id(given):
    given[0][0].id = "z"


def _added(given):
    given[0].append(PlotEvent(id="e", title="Morning", act=3, stage="resolution"))


def _removed(given):
    del given[0][0]


def _act_renamed(given):
    given[2][0] = "The Harbour"


def _another_act(given):
    given[1] = 4


CHANGES = [_title, _text, _act, _stage, _order, _order_of_two_alike, _intensity, _id, _added,
           _removed, _act_renamed, _another_act]


@pytest.mark.parametrize("change", CHANGES, ids=lambda c: c.__name__[1:])
def test_each_input_changed_draws_the_list_again_once(timeline, built, change):
    if change is _order_of_two_alike:
        timeline.given[0][1].sort_order = timeline.given[0][2].sort_order
        timeline.set_events(*timeline.given)
        built.clear()
    before = drawn(timeline)
    change(timeline.given)                               # in place, as the screens do it
    timeline.set_events(*timeline.given)
    assert built.total == len(timeline.given[0])
    now = drawn(timeline)
    assert now != before and now == afresh(timeline)
    built.clear()
    timeline.set_events(*timeline.given)
    assert built.total == 0 and drawn(timeline) == now


def test_an_event_changed_in_place_is_seen_at_the_next_drawing(timeline, built):
    """The pyramid's own popup changes the words and does not tell the list."""
    timeline.given[0][0].description = "At midnight."
    timeline._render()
    assert built.total == 4 and drawn(timeline) == afresh(timeline)


def test_the_theme_the_font_and_the_kind_are_inputs(app, timeline, built, monkeypatch):
    from PyQt6.QtGui import QFont
    from src.ui import theme
    light = drawn(timeline)
    monkeypatch.setattr(theme, "_active_name", theme.NOCTURNE_NAME)
    timeline._render()
    assert built.total == 4 and drawn(timeline) != light and drawn(timeline) == afresh(timeline)
    monkeypatch.undo()
    timeline._render()
    assert drawn(timeline) == light
    built.clear()
    font = app.font()
    try:
        app.setFont(QFont(font.family(), font.pointSize() + 3))
        timeline._render()
        assert built.total == 4
    finally:
        app.setFont(font)
    timeline._render()
    built.clear()
    p = WriterProject(name="Night Shift")
    pk.set_current(p)
    timeline._render()
    assert built.total == 0                              # a Novel, as with nothing open
    pk.set_kind(p, "podcast")
    timeline._render()
    assert built.total == 4 and drawn(timeline) == afresh(timeline)


def test_a_true_storys_timeline_is_never_kept(timeline, built, tmp_path):
    """Its dates, chapters, sources and warnings are read from elsewhere."""
    from src.data import people_timeline as pt
    p = WriterProject(name="Night Shift")
    p.project_path = str(tmp_path / "n.writerproj")
    pk.set_current(p)
    timeline._render()
    built.clear()
    pk.set_kind(p, "journalism")
    timeline._render()
    timeline._render()
    assert built.total == 8
    pt.set_event(p, "a", date="1962-03-04", chapters=[], sources=[])
    timeline._render()
    assert any("4 March 1962" in row[1] for row in drawn(timeline))
    pk.set_kind(p, "novel")
    timeline._render()
    assert not any("1962" in row[1] for row in drawn(timeline))


# ── The width ──────────────────────────────────────────────────────────

def test_a_width_that_comes_and_goes_builds_nothing_and_one_that_stays_does(
        app, timeline, built, monkeypatch):
    from src.ui import theme
    monkeypatch.setattr(theme, "_active_name", theme.NOCTURNE_NAME)
    timeline._render()
    built.clear()
    timeline.resize(1100, 800)                           # as Plot is shown: the whole window …
    timeline.resize(700, 800)                            # … then its place beside the list
    settle(app, timeline)
    assert built.total == 0 and timeline._across == 1
    timeline.resize(1100, 800)
    settle(app, timeline)
    assert built.total == 4 and timeline._across == 2 and drawn(timeline) == afresh(timeline)
    built.clear()
    timeline.resize(700, 800)
    settle(app, timeline)
    assert built.total == 4 and timeline._across == 1 and drawn(timeline) == afresh(timeline)


# ── Cards that were kept ───────────────────────────────────────────────

def test_kept_cards_still_work(app, timeline, built):
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QPushButton
    from src.ui.plot.plot_timeline import _EventCard
    heard = []
    for name in ("edit_event_requested", "delete_event_requested", "move_event_up_requested",
                 "move_event_down_requested", "event_selected", "add_event_requested"):
        getattr(timeline, name).connect(lambda v, n=name: heard.append((n, v)))
    timeline.set_events(*timeline.given)
    assert built.total == 0
    card = next(c for c in timeline.findChildren(_EventCard) if c.event_id == "c")
    for text in ("Edit", "↑", "Delete"):
        next(b for b in card.findChildren(QPushButton) if b.text() == text).click()
    card = next(c for c in timeline.findChildren(_EventCard) if c.event_id == "b")
    next(b for b in card.findChildren(QPushButton) if b.text() == "↓").click()
    QTest.mouseClick(card.badge, Qt.MouseButton.LeftButton)
    next(b for b in timeline.findChildren(QPushButton) if b.text().startswith("+ Add event to Act II")
         ).click()
    assert heard == [("edit_event_requested", "c"), ("move_event_up_requested", "c"),
                     ("delete_event_requested", "c"), ("move_event_down_requested", "b"),
                     ("event_selected", "b"), ("add_event_requested", 2)]
    assert timeline.selected_event_id() == "b"


def test_kept_words_are_as_tall_as_a_labels_whatever_changes(app):
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import QLabel
    from src.ui.plot.kept_words import KeptWords
    words = "She had counted the boats twice, and there was one too few. " * 3
    plain, kept = QLabel(words), KeptWords(words)
    plain.setWordWrap(True)

    def same():
        for width in (90, 200, 400, 200, 90):
            assert kept.heightForWidth(width) == plain.heightForWidth(width)
        return kept.heightForWidth(200)
    heights = [same()]
    for change in (lambda w: w.show(), lambda w: w.setText(words * 2),
                   lambda w: w.setFont(QFont(w.font().family(), 24)),
                   lambda w: w.setStyleSheet("font-size: 9px; padding: 8px;"),
                   lambda w: w.setStyleSheet("font-size: 19px;"),
                   lambda w: w.setContentsMargins(20, 30, 20, 30),
                   lambda w: w.setMargin(12), lambda w: w.setIndent(40),
                   lambda w: w.setText("<b>Bold.</b><br/>" + words),
                   lambda w: w.setMinimumHeight(900), lambda w: w.setWordWrap(False),
                   lambda w: w.setText("")):
        for w in (plain, kept):
            change(w)
        app.processEvents()
        heights.append(same())
    assert len(set(heights)) > 8                         # each change made a difference
    with count_calls(QLabel, "heightForWidth") as asked:
        before = len(kept._heights)
        kept.heightForWidth(200)
        assert asked.total == 0 and len(kept._heights) == before
    plain.hide()
    kept.hide()


# ── In the window ──────────────────────────────────────────────────────

def _events_shown(win) -> List[str]:
    return [row[7] for row in drawn(_pm(win).event_timeline) if row[0] == "_EventCard"]


def _away(app, win) -> None:
    from src.ui import screen_groups as sg
    sg.show(win, win.manuscript_editor)
    app.processEvents()


def _shown(app, win) -> None:
    _show_plot(app, win)
    settle(app, _pm(win).event_timeline)


def test_opened_and_shown_each_card_is_built_once_and_not_again(app, main_window, built, tmp_path):
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    many = len(plots.plot_of(p, None).freytag_pyramid.events)
    assert many
    for _ in range(3):
        _shown(app, win)
        _away(app, win)
    assert built.total == many


def test_a_change_made_while_plot_is_out_of_sight_shows(app, main_window, built, tmp_path):
    from src.ui import subproject_plot_ui as spu
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    _shown(app, win)
    _away(app, win)
    p.story_planning.freytag_pyramid.events.append(PlotEvent(id="chat", title="From the chat"))
    spu.show_open(win)                                   # as the chat and an import tell it
    _shown(app, win)
    assert "chat" in _events_shown(win)
    assert drawn(_pm(win).event_timeline) == afresh(_pm(win).event_timeline)
    _away(app, win)
    p.story_planning.freytag_pyramid.events[-1].title = "Told to nobody"    # in place, unsaid
    _pm(win).event_timeline._render()
    assert any(row[1] == "Told to nobody" for row in drawn(_pm(win).event_timeline))


def test_another_subproject_and_the_first_again(app, main_window, tmp_path):
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall, _series = _ids(p)
    _fall_with_a_plot(p, fall)
    _shown(app, win)
    first = _events_shown(win)
    _switch(app, win, fall)
    _shown(app, win)
    assert _events_shown(win) == ["f1", "f2"] != first
    assert drawn(_pm(win).event_timeline) == afresh(_pm(win).event_timeline)
    _switch(app, win, None)
    _shown(app, win)
    assert _events_shown(win) == first
    assert drawn(_pm(win).event_timeline) == afresh(_pm(win).event_timeline)


def test_a_link_made_and_a_linked_plot_changed_show(app, main_window, tmp_path):
    from src.data import plot_links
    from src.ui import plot_links_ui
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall, _series = _ids(p)
    _fall_with_a_plot(p, fall)
    _shown(app, win)
    assert not _groups(win)
    plot_links.link_all(p, None, fall)
    plot_links_ui.refresh(win)
    assert "The storm breaks" in _texts(_groups(win)[0])
    _switch(app, win, fall)
    _pm(win).freytag_pyramid.events[0].title = "The storm passes"
    _pm(win)._update_event_list()
    _pm(win).content_changed.emit()
    _switch(app, win, None)
    _shown(app, win)
    words = _texts(_groups(win)[0])
    assert "The storm passes" in words and "The storm breaks" not in words


NOCTURNE = """
import json, os, sys
sys.path[:0] = ['scripts', 'tests']
import measure_speed as ms
from PyQt6.QtWidgets import QMessageBox
ms._isolate()
from src.ui.main_window import MainWindow
MainWindow._startup_load_project = lambda self: None
from src.models.project import WriterProject
from src.ui import screen_groups
from src.ui.plot import plot_timeline
win = MainWindow()
win.resize(%d, 900)
win.show()
app.processEvents()
tl = win.story_planning_widget.plot_manager.event_timeline
from test_plot_shown_again import settle, drawn, afresh
got = []
with ms.count_calls(plot_timeline, "_EventCard") as built:
    win.current_project = WriterProject.load_project(sys.argv[1])
    win._load_project_into_ui()
    app.processEvents()
    got.append(built.total)
    for _ in range(3):
        built.clear()
        screen_groups.show(win, win.story_planning_widget)
        app.processEvents()
        settle(app, tl)
        got.append(built.total)
        screen_groups.show(win, win.manuscript_editor)
        app.processEvents()
print(json.dumps([got, len(tl._events), tl._across, drawn(tl) == afresh(tl)]), flush=True)
os._exit(0)
"""


@pytest.mark.parametrize("width, first", [(1440, 0), (2200, 1)])
def test_in_nocturne_the_moment_at_full_width_builds_nothing(tmp_path, width, first):
    """Plot is given the chapters list's room for a moment at each showing. In
    a wide window two cards stand side by side: built so at the first showing,
    the one time its width is known."""
    from test_story_look import HEAD
    home = tmp_path / "home"
    (home / "settings").mkdir(parents=True)
    env = dict(os.environ, WRITINGAID_THEME="nocturne", HOME=str(home),
               WRITINGAID_SCRATCH_SETTINGS=str(home / "settings"))
    out = subprocess.run([sys.executable, "-c", HEAD + NOCTURNE % width,
                          str(_copy(tmp_path, "hybrid"))], cwd=str(ROOT), env=env,
                         capture_output=True, text=True, timeout=240)
    assert out.returncode == 0, out.stderr[-2500:]
    built, many, across, right = json.loads(out.stdout.strip().splitlines()[-1])
    assert many and right and across == 1 + first
    assert built == [many, many * first, 0, 0]


def test_the_acts_number_and_names_show_in_the_timeline_at_once(app, main_window, tmp_path, monkeypatch):
    """Round 244: before, the Timeline kept the old acts until the plot was
    loaded again."""
    from PyQt6.QtWidgets import QDialog
    from src.ui.plot import plot_manager
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    _shown(app, win)
    pm = _pm(win)
    events = [e.model_dump() for e in p.story_planning.freytag_pyramid.events]
    shown = _events_shown(win)
    pm.num_acts_spin.setValue(pm.num_acts_spin.value() + 1)
    assert pm.event_timeline._num_acts == pm.num_acts_spin.value()
    assert _events_shown(win) == shown
    assert drawn(pm.event_timeline) == afresh(pm.event_timeline)
    names = [f"Part {i}" for i in range(pm.num_acts_spin.value())]

    class Named:
        def __init__(self, *_a, **_k): ...
        def exec(self): return QDialog.DialogCode.Accepted
        def get_act_names(self): return list(names)
    monkeypatch.setattr(plot_manager, "ActNamesDialog", Named)
    pm._edit_act_names()
    assert pm.event_timeline._act_names == names
    assert drawn(pm.event_timeline) == afresh(pm.event_timeline)
    assert [e.model_dump() for e in pm.freytag_pyramid.events] == events     # no event is touched


def _labels(pm):
    from PyQt6.QtWidgets import QLabel
    from src.ui.kind_words import kids
    return [x.text() for x in kids(pm.event_timeline._content, QLabel) if not x.isHidden()]


def test_events_of_an_act_taken_out_are_listed_and_not_changed(app, main_window, tmp_path):
    """S.6 (a): with fewer acts than the events are in, the Timeline lists
    them under a heading of their own; before, they were shown nowhere."""
    from PyQt6.QtWidgets import QPushButton
    from src.ui.kind_words import kids
    from src.ui.plot.plot_event_editor import PlotEventEditor
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    _shown(app, win)
    pm = _pm(win)
    tl = pm.event_timeline
    pm.num_acts_spin.setValue(5)
    evs = pm.freytag_pyramid.events
    evs[0].act, evs[1].act = 4, 5
    pm._update_event_list()
    before = [e.model_dump() for e in evs]
    heading = "In an act you have taken out"

    def shown():
        return sorted(i for i in _events_shown(win) if i)
    all_shown = sorted(e.id for e in evs)
    assert shown() == all_shown and not any(heading in t for t in _labels(pm))
    pm.num_acts_spin.setValue(3)
    assert shown() == all_shown                                  # none seems lost
    assert sum(heading in t for t in _labels(pm)) == 1           # one heading for both acts
    assert any("Act 4 · " in t for t in _labels(pm)) and any("Act 5 · " in t for t in _labels(pm))
    assert not any("+ Add event" in b.text() and heading in b.text()
                   for b in kids(tl._content, QPushButton))
    assert drawn(tl) == afresh(tl)
    assert [e.model_dump() for e in p.story_planning.freytag_pyramid.events] == before
    for ev in evs[:2]:                                           # opened and saved: still there
        box = PlotEventEditor(event=ev.model_copy(), num_acts=3, act_names=["I", "II", "III"])
        box._save()
        assert box.get_event().act == ev.act
        box.deleteLater()
    pm.num_acts_spin.setValue(5)
    assert shown() == all_shown and not any(heading in t for t in _labels(pm))
    assert [e.model_dump() for e in pm.freytag_pyramid.events] == before
