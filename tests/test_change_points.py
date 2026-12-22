"""PC.5: points of change, how they are held (points_of_change.md, *The
point of change*, *Stored*). ``<project>.changes.json`` beside a project,
written only when the writer marks a point. No Qt."""

from __future__ import annotations

import json
import re
import shutil
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_j"

from src.data import change_points as cp  # noqa: E402
from src.data import change_store as store  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.models.project import PlotEvent, WriterProject  # noqa: E402
from src.models.worldbuilding_objects import HistoricalEvent  # noqa: E402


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


def _load(path):
    return WriterProject.load_project(str(path))


def _unstamped(path):
    """The project file without the save's own time (top level only)."""
    return re.sub(rb'(?m)^  "updated_at": "[^"]*",?\n', b"", path.read_bytes())


def _stored(p):
    return json.loads(store.path(p).read_text())


# ── A project from before ─────────────────────────────────────────────

@pytest.mark.parametrize("name", ["novel_plain", "novel_novellas", "hybrid", "podcast"])
def test_a_project_from_before_is_byte_for_byte_and_has_no_file(tmp_path, name):
    path = _copy(tmp_path, name)
    p = _load(path)
    assert cp.in_order(p, None) == [cp.START_POINT]
    assert cp.all_in_order(p) == [] and cp.gone(p) == []
    assert store.state(p) == store.NONE
    p.save_project(str(path))
    settled = _unstamped(path)
    p = _load(path)
    cp.in_order(p, None)
    p.save_project(str(path))
    assert _unstamped(path) == settled
    assert not store.path(p).exists()
    assert not list(path.parent.glob("*.changes.json"))


# ── The file ──────────────────────────────────────────────────────────

def test_the_first_mark_makes_the_file_with_a_version(tmp_path):
    p = _load(_copy(tmp_path))
    assert store.path(p) == Path(p.project_path).with_name("Harbour Light.changes.json")
    assert not store.path(p).exists()
    pid = cp.plot_id(None, "e2")
    assert pid == "plot:main:e2"
    assert cp.mark(p, pid)
    data = _stored(p)
    assert data["version"] == 1 and data["points"] == {pid: {}}
    assert cp.is_marked(p, pid) and store.state(p) == store.OK
    assert not cp.mark(p, pid)                      # marked already: nothing written


def test_unknown_keys_survive_a_change(tmp_path):
    p = _load(_copy(tmp_path))
    store.path(p).write_text(json.dumps({
        "version": 1, "later": {"kept": [1, None]},
        "points": {"plot:main:e1": {"part": "c1", "colour": "red"}, "odd:thing": {"x": 1}},
        "world": {"plot:main:e1": [{"section": "places", "id": "p1"}]}}))
    assert cp.mark(p, cp.plot_id(None, "e3"))
    assert cp.unmark(p, "plot:main:e1")
    data = _stored(p)
    assert data["later"] == {"kept": [1, None]}
    assert data["world"] == {"plot:main:e1": [{"section": "places", "id": "p1"}]}
    assert data["points"]["odd:thing"] == {"x": 1}
    assert data["unmarked"]["plot:main:e1"] == {"part": "c1", "colour": "red"}


def test_an_unreadable_file_is_set_aside_and_never_taken_for_empty(tmp_path):
    p = _load(_copy(tmp_path))
    told = []
    safe_store.set_notifier(told.append)
    store.path(p).write_text('{"version": 1, "points": {"plot:main:e1": {}')   # cut short
    assert cp.in_order(p, None) == [cp.START_POINT]
    assert store.state(p) == store.UNREADABLE       # "could not be read", not "nothing"
    aside = list(Path(p.project_path).parent.glob("Harbour Light.changes.json.unreadable-*"))
    assert len(aside) == 1 and told
    assert aside[0].read_text().startswith('{"version": 1, "points"')
    assert cp.mark(p, cp.plot_id(None, "e2"))       # a fresh file; the set-aside one untouched
    assert aside[0].read_text().startswith('{"version": 1, "points"')
    assert store.state(p) == store.OK


def test_a_file_that_cannot_be_set_aside_is_never_written_over(tmp_path, monkeypatch):
    p = _load(_copy(tmp_path))
    bad = '{"version": 1, "points": '
    store.path(p).write_text(bad)
    import os
    monkeypatch.setattr(safe_store.os, "replace", lambda *a: (_ for _ in ()).throw(OSError("busy")))
    assert cp.in_order(p, None) == [cp.START_POINT]
    monkeypatch.setattr(safe_store.os, "replace", os.replace)
    assert store.state(p) == store.UNREADABLE
    assert not cp.mark(p, cp.plot_id(None, "e2"))
    assert store.path(p).read_text() == bad


def test_a_newer_file_is_read_and_never_written(tmp_path):
    p = _load(_copy(tmp_path))
    raw = json.dumps({"version": 2, "points": {"plot:main:e1": {}}})
    store.path(p).write_text(raw)
    assert cp.is_marked(p, "plot:main:e1")
    assert store.state(p) == store.NEWER
    assert not cp.mark(p, cp.plot_id(None, "e2"))
    assert not cp.unmark(p, "plot:main:e1")
    assert store.path(p).read_text() == raw


def test_unmark_then_mark_brings_back_the_part(tmp_path):
    p = _load(_copy(tmp_path))
    pid = cp.plot_id(None, "e2")
    assert cp.mark(p, pid, part="c2")
    assert cp.part_of(p, pid) == "c2"
    assert cp.unmark(p, pid)
    assert not cp.is_marked(p, pid)
    assert _stored(p) == {"version": 1, "unmarked": {pid: {"part": "c2"}}}
    assert cp.mark(p, pid)
    assert cp.part_of(p, pid) == "c2" and "unmarked" not in _stored(p)
    assert cp.place_in_part(p, pid, "c3") and cp.part_of(p, pid) == "c3"
    assert cp.place_in_part(p, pid, None) and cp.part_of(p, pid) is None


# ── The order ─────────────────────────────────────────────────────────

def _story(p):
    """Two acts in use and one taken out; events added in memory."""
    fp = p.story_planning.freytag_pyramid
    fp.num_acts, fp.act_names = 2, ["One", "Two"]
    fp.events = [
        PlotEvent(id="a2", title="The ferry", act=2, stage="rising_action", sort_order=0),
        PlotEvent(id="a1b", title="The audit", act=1, stage="climax", sort_order=0),
        PlotEvent(id="a1a", title="The sale", act=1, stage="exposition", sort_order=0),
        PlotEvent(id="a1c", title="Same slot, later part", act=1, stage="climax", sort_order=0),
        PlotEvent(id="gone3", title="In act three", act=3, stage="exposition", sort_order=0),
    ]
    p.worldbuilding.historical_events = [
        HistoricalEvent(id="hw2", name="The storm of 1960", date="1960"),
        HistoricalEvent(id="hw1", name="The flood", date="1955"),
        HistoricalEvent(id="hat", name="The bridge falls", date="1962"),
    ]


def test_the_order_by_act_part_placement_and_the_world(tmp_path):
    p = _load(_copy(tmp_path))
    _story(p)
    for eid in ("a2", "a1b", "a1a", "gone3"):
        assert cp.mark(p, cp.plot_id(None, eid))
    assert cp.mark(p, cp.plot_id(None, "a1c"), part="c1")
    assert cp.place_in_part(p, "plot:main:a1b", "c3")
    for wid in ("hw2", "hw1", "hat"):
        assert cp.mark(p, cp.world_id(wid))
    from src.data import timeline_links
    assert timeline_links.connect(p, "hat", None, event="a1a")
    got = cp.in_order(p, None)
    assert [x.id for x in got] == [
        "start",
        "plot:main:a1a", "world:hat",                # the bridge falls at the sale
        "plot:main:a1c", "plot:main:a1b",            # one slot: part c1 before part c3
        "plot:main:a2",
        "plot:main:gone3",                           # an act taken out
        "world:hw1", "world:hw2"]                    # not placed yet, by date
    groups = {x.id: x.group for x in got}
    assert groups["plot:main:gone3"] == cp.G_TAKEN_OUT
    assert groups["world:hw1"] == cp.G_NOT_PLACED and groups["world:hat"] == cp.G_ACT
    assert next(x for x in got if x.id == "world:hat").at == "plot:main:a1a"
    assert [x.id for x in cp.up_to(p, "plot:main:a1c")] == [
        "start", "plot:main:a1a", "world:hat", "plot:main:a1c"]
    assert cp.up_to(p, cp.START) == [cp.START_POINT]
    whole = cp.all_in_order(p)
    assert [k for k, _pts in whole] == ["main", cp.LOOSE]
    assert [x.id for x in whole[1][1]] == ["world:hw1", "world:hw2"]


def test_a_deleted_events_entry_is_kept_and_not_given_out(tmp_path):
    p = _load(_copy(tmp_path))
    _story(p)
    assert cp.mark(p, cp.plot_id(None, "a2"), part="c2")
    assert cp.mark(p, cp.world_id("hw1"))
    fp = p.story_planning.freytag_pyramid
    fp.events = [e for e in fp.events if e.id != "a2"]
    p.worldbuilding.historical_events = [e for e in p.worldbuilding.historical_events
                                         if e.id != "hw1"]
    assert [x.id for x in cp.in_order(p, None)] == ["start"]
    assert sorted(cp.gone(p)) == ["plot:main:a2", "world:hw1"]
    assert _stored(p)["points"]["plot:main:a2"] == {"part": "c2"}
    fp.events.append(PlotEvent(id="a9", title="New", act=1))
    assert cp.mark(p, cp.plot_id(None, "a9"))      # a new event: its own entry
    assert _stored(p)["points"]["plot:main:a2"] == {"part": "c2"}
    assert _stored(p)["points"]["plot:main:a9"] == {}


# ── Carried ───────────────────────────────────────────────────────────

def test_save_as_carries_the_file_and_never_writes_over_one(tmp_path):
    path = _copy(tmp_path)
    p = _load(path)
    assert cp.mark(p, cp.plot_id(None, "e2"))
    before = store.path(p).read_bytes()
    new = tmp_path / "elsewhere" / "Copy.writerproj"
    new.parent.mkdir()
    p.save_project(str(new))
    assert new.with_name("Copy.changes.json").read_bytes() == before
    assert path.with_name("Harbour Light.changes.json").read_bytes() == before   # left
    other = tmp_path / "third" / "Third.writerproj"
    other.parent.mkdir()
    other.with_name("Third.changes.json").write_text('{"version": 1, "mine": true}')
    p.save_project(str(other))
    assert json.loads(other.with_name("Third.changes.json").read_text()) == {
        "version": 1, "mine": True}


def test_an_unsaved_projects_file_follows_it_at_the_first_save(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    from src.models.project import Manuscript
    p = WriterProject(name="Loose Ends", manuscript=Manuscript(title="Loose Ends"))
    scratch = store.path(p)
    assert str(scratch).startswith(str(tmp_path / "home"))
    assert cp.mark(p, cp.world_id("h1"))
    target = tmp_path / "saved" / "Loose Ends.writerproj"
    target.parent.mkdir()
    p.save_project(str(target))
    assert json.loads(target.with_name("Loose Ends.changes.json").read_text())["points"] == {
        "world:h1": {}}
    assert not scratch.exists()


def test_a_checkpoint_carries_the_file(tmp_path):
    from src.services import project_checkpoint as pc
    path = _copy(tmp_path)
    p = _load(path)
    assert cp.mark(p, cp.plot_id(None, "e1"))
    for video in (True, False):                     # the writing-only checkpoint too
        info = pc.create_checkpoint(path.parent, "with points", include_video_studio=video)
        with zipfile.ZipFile(info.zip_path) as zf:
            assert "Harbour Light.changes.json" in zf.namelist()


def test_the_safety_check_lists_the_file_by_counts(tmp_path):
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import check_project_safety as cps
    assert "changes" in dict(cps.SIDE_FILES)
    assert store.summary({"version": 1, "points": {"a": {"note": "secret"}},
                          "unmarked": {"b": {}}}) == "1 point(s) of change, 1 unmarked and kept"


def test_add_a_project_as_a_subproject_brings_its_points_and_undo_takes_them_away(tmp_path):
    from src.data import project_add as pa
    src = _copy(tmp_path, "novel_novellas")
    source = _load(src)
    assert cp.mark(source, cp.plot_id(None, "e2"), part="c2")
    assert cp.unmark(source, cp.plot_id(None, "e2")) and cp.mark(source, cp.plot_id(None, "e3"))
    shutil.copytree(BEFORE / "hybrid", tmp_path / "target")
    tpath = next((tmp_path / "target").glob("*.writerproj"))
    target = _load(tpath)
    target.save_project(str(tpath))
    target = _load(tpath)
    before = src.with_name("Harbour Light.changes.json").read_bytes()
    other, scratch = pa.read(src, target)
    try:
        added = pa.apply(pa.plan(other, target, scratch))
    finally:
        pa.discard(scratch)
    assert src.with_name("Harbour Light.changes.json").read_bytes() == before   # never changed
    data = _stored(target)
    owner = added.scopes[0]                          # the other's first subproject holds its plot
    marks = list(data["points"])
    assert len(marks) == 1 and marks[0].startswith(f"plot:{owner}:")
    (unmarked_id, entry), = data["unmarked"].items()
    assert unmarked_id.startswith(f"plot:{owner}:")
    assert entry["part"] == added.chapter_ids[(None, "c2")]
    assert sorted(added.points) == sorted(marks + [unmarked_id])
    assert pa.undo(target, added)[0]
    assert not store.path(target).exists()           # it had none before the add
