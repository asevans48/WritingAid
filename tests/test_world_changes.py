"""PC.7: the world's changes, how they are held (points_of_change.md, *(C)
The world at each point*). ``"world"`` in ``<project>.changes.json``; the
record never writes into the world. No Qt."""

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
from src.data import world_changes as wc  # noqa: E402
from src.models.project import PlotEvent, WriterProject  # noqa: E402
from src.models.worldbuilding_objects import Place, PlaceType  # noqa: E402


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


def _world_bytes(p):
    return json.dumps(p.worldbuilding.model_dump(mode="json"), sort_keys=True).encode()


def _story(p):
    """Three marked points in act order, and a bridge and a ferry."""
    fp = p.story_planning.freytag_pyramid
    fp.events = [PlotEvent(id="p1", title="The flood", act=1, stage="exposition"),
                 PlotEvent(id="p2", title="The fire", act=2, stage="rising_action"),
                 PlotEvent(id="p3", title="The return", act=3, stage="resolution")]
    p.worldbuilding.places = [
        Place(id="bridge", name="The bridge", place_type=PlaceType.NATURAL_LANDMARK,
              description="Stone, three arches.", population=None),
        Place(id="ferry", name="The ferry", place_type=PlaceType.NATURAL_LANDMARK)]
    for e in ("p1", "p2", "p3"):
        assert cp.mark(p, cp.plot_id(None, e))


def test_the_record_never_writes_into_the_world(tmp_path):
    path = _copy(tmp_path)
    p = WriterProject.load_project(str(path))
    _story(p)
    p.save_project(str(path))
    before = _world_bytes(p)
    assert wc.record(p, "plot:main:p2", "places", "bridge", note="The bridge is gone.",
                     fields={"description": "Rubble.", "place_type": PlaceType.RUINS}, gone=False)
    for point in ("start", "plot:main:p1", "plot:main:p2", "plot:main:p3"):
        wc.as_of(p, "places", "bridge", point)
        wc.state_as_of(p, "places", "bridge", point)
    wc.changes_of(p, "places", "bridge")
    wc.at(p, "plot:main:p2")
    assert _world_bytes(p) == before
    p.save_project(str(path))
    p2 = WriterProject.load_project(str(path))
    assert _world_bytes(p2) == before
    stored = json.loads(store.path(p).read_text())["world"]["plot:main:p2"]
    assert stored == [{"section": "places", "id": "bridge", "note": "The bridge is gone.",
                       "fields": {"description": "Rubble.", "place_type": "ruins"},
                       "appears": False, "gone": False}]


def test_as_of_across_three_points_with_appears_and_gone(tmp_path):
    p = WriterProject.load_project(str(_copy(tmp_path)))
    _story(p)
    assert wc.record(p, "plot:main:p1", "places", "bridge", fields={"description": "Cracked."})
    assert wc.record(p, "plot:main:p2", "places", "bridge", note="Burned.", gone=True)
    assert wc.record(p, "plot:main:p2", "places", "ferry", note="The only way across.",
                     appears=True, fields={"population": 12})
    assert wc.record(p, "plot:main:p3", "places", "ferry", fields={"description": "Rusted."})
    start = wc.as_of(p, "places", "bridge", "start")
    assert start.description == "Stone, three arches."
    assert start is not p.worldbuilding.places[0]
    assert wc.as_of(p, "places", "bridge", "plot:main:p1").description == "Cracked."
    st = wc.state_as_of(p, "places", "bridge", "plot:main:p2")
    assert st.status == wc.GONE and st.element is None
    assert [pt.id for pt, _e in st.changes] == ["plot:main:p1", "plot:main:p2"]
    assert wc.state_as_of(p, "places", "ferry", "start").status == wc.NOT_YET
    assert wc.state_as_of(p, "places", "ferry", "plot:main:p1").status == wc.NOT_YET
    assert wc.as_of(p, "places", "ferry", "plot:main:p1") is None
    ferry = wc.as_of(p, "places", "ferry", "plot:main:p3")
    assert ferry.population == 12 and ferry.description == "Rusted."
    assert [pt.id for pt, _e in wc.changes_of(p, "places", "ferry")] == [
        "plot:main:p2", "plot:main:p3"]
    assert p.worldbuilding.places[1].population is None          # the base, as it was


def test_a_deleted_element_and_a_deleted_events_changes_are_kept_not_given(tmp_path):
    p = WriterProject.load_project(str(_copy(tmp_path)))
    _story(p)
    assert wc.record(p, "plot:main:p2", "places", "bridge", note="Burned.")
    assert wc.record(p, "plot:main:p3", "places", "ferry", note="Rusted.")
    p.worldbuilding.places = [pl for pl in p.worldbuilding.places if pl.id != "bridge"]
    assert wc.at(p, "plot:main:p2") == [] and wc.changes_of(p, "places", "bridge") == []
    fp = p.story_planning.freytag_pyramid
    fp.events = [e for e in fp.events if e.id != "p3"]
    assert wc.at(p, "plot:main:p3") == [] and wc.changes_of(p, "places", "ferry") == []
    data = json.loads(store.path(p).read_text())["world"]
    assert data["plot:main:p2"][0]["id"] == "bridge" and data["plot:main:p3"][0]["id"] == "ferry"
    assert cp.unmark(p, "plot:main:p2")                         # unmarked: kept, unshown
    assert json.loads(store.path(p).read_text())["world"]["plot:main:p2"]


def test_a_field_the_element_no_longer_has_is_kept_and_not_applied(tmp_path):
    p = WriterProject.load_project(str(_copy(tmp_path)))
    _story(p)
    store.change(p, lambda d: d.update({"world": {"plot:main:p1": [
        {"section": "places", "id": "bridge", "note": "", "fields": {"tolls": "3d",
                                                                    "size": "long"},
         "appears": False, "gone": False, "colour": "red"}]}}))
    assert wc.as_of(p, "places", "bridge", "plot:main:p1").size == "long"
    assert wc.record(p, "plot:main:p1", "places", "bridge", note="Toll raised.",
                     fields={"size": "longer", "id": "x"})
    e = wc.change_of(p, "plot:main:p1", "places", "bridge")
    assert e["fields"] == {"tolls": "3d", "size": "longer"} and e["colour"] == "red"


def test_pc5s_other_keys_survive_a_change_to_world(tmp_path):
    p = WriterProject.load_project(str(_copy(tmp_path)))
    _story(p)
    assert cp.mark(p, "world:h9")
    store.change(p, lambda d: d.update({"pictures": {"img1": {"notes": "x"}}, "later": [1]}))
    assert wc.record(p, "plot:main:p2", "places", "bridge", note="Burned.")
    assert wc.remove(p, "plot:main:p2", "places", "bridge")
    data = json.loads(store.path(p).read_text())
    assert data["points"]["world:h9"] == {} and data["pictures"] == {"img1": {"notes": "x"}}
    assert data["later"] == [1] and "world" not in data and data["version"] == 1


def test_nothing_is_recorded_at_the_start_or_empty(tmp_path):
    p = WriterProject.load_project(str(_copy(tmp_path)))
    _story(p)
    assert not wc.record(p, "start", "places", "bridge", note="x")
    assert not wc.record(p, "plot:main:p1", "places", "bridge")
    assert "world" not in json.loads(store.path(p).read_text())


@pytest.mark.parametrize("name", ["novel_plain", "novel_novellas", "hybrid", "podcast"])
def test_a_project_from_before_is_byte_for_byte_with_no_file(tmp_path, name):
    path = _copy(tmp_path, name)
    p = WriterProject.load_project(str(path))
    p.save_project(str(path))
    settled = _unstamped(path)
    p = WriterProject.load_project(str(path))
    for section, _word in wc.sections():
        for e in getattr(p.worldbuilding, section):
            wc.as_of(p, section, e.id, "start")
            wc.changes_of(p, section, e.id)
    p.save_project(str(path))
    assert _unstamped(path) == settled and not store.path(p).exists()


def test_add_a_project_brings_its_worlds_changes_and_undo_takes_them_away(tmp_path):
    from src.data import project_add as pa
    from src.models.project import Manuscript
    from src.models.worldbuilding_objects import HistoricalEvent
    folder = tmp_path / "source"
    folder.mkdir()
    src = WriterProject(name="Harrow Road", manuscript=Manuscript(title="Harrow Road"))
    src.project_path = str(folder / "Harrow Road.writerproj")
    src.story_planning.freytag_pyramid.events = [PlotEvent(id="pe1", title="The crossing")]
    src.worldbuilding.places = [Place(id="pl1", name="Low Quay", place_type="port")]
    src.worldbuilding.historical_events = [HistoricalEvent(id="h1", name="The Flood", date="1900")]
    src.save_project(src.project_path)
    assert cp.mark(src, "plot:main:pe1") and cp.mark(src, "world:h1")
    assert wc.record(src, "plot:main:pe1", "places", "pl1", note="Flooded.",
                     fields={"description": "Under water."})
    assert wc.record(src, "world:h1", "places", "pl1", note="The flood came.")
    before = store.path(src).read_bytes()
    shutil.copytree(BEFORE / "hybrid", tmp_path / "target")
    tpath = next((tmp_path / "target").glob("*.writerproj"))
    target = WriterProject.load_project(str(tpath))
    target.save_project(str(tpath))
    target = WriterProject.load_project(str(tpath))
    other, scratch = pa.read(Path(src.project_path), target)
    try:
        added = pa.apply(pa.plan(other, target, scratch))
    finally:
        pa.discard(scratch)
    assert store.path(src).read_bytes() == before                 # never changed
    data = json.loads(store.path(target).read_text())
    new_place = added.world.element_ids["places:pl1"]
    new_event = added.world.event_ids["h1"]
    owner = added.scopes[0]
    world = data["world"]
    plot_point = next(k for k in world if k.startswith(f"plot:{owner}:"))
    assert world[plot_point][0]["id"] == new_place
    assert world[plot_point][0]["fields"] == {"description": "Under water."}
    assert world[f"world:{new_event}"][0]["note"] == "The flood came."
    assert len(added.world_changes) == 2
    assert pa.undo(target, added)[0]
    assert not store.path(target).exists()
