"""J.7: linked plots, the data (subprojects.md, *Linked plots*). No Qt.

Copies of the projects saved before phase J (tests/fixtures/before_phase_j);
invented text only."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_j"

from src.data import plot_links, safe_store  # noqa: E402
from src.models import plot_reading  # noqa: E402
from src.models import subproject_plots as plots  # noqa: E402
from src.models.project import (PlotEvent, StoryPromise, Subplot,  # noqa: E402
                                WriterProject)


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    yield
    safe_store._reset_for_tests()


def _copy(tmp_path, name):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _load(path):
    return WriterProject.load_project(str(path))


def _ids(p):
    fall = next(sp.id for sp in p.subprojects if sp.name == "The Fall")
    series = next(sp.id for sp in p.subprojects if sp.name != "The Fall")
    return fall, series


def _storm(tmp_path):
    """The hybrid project: The Fall with a plot of its own (two events, a
    subplot, a promise), the series with an empty one of its own."""
    path = _copy(tmp_path, "hybrid")
    p = _load(path)
    fall, series = _ids(p)
    own = plots.give_own(p, fall)
    own.freytag_pyramid.events += [PlotEvent(id="f1", title="The storm breaks", act=1),
                                  PlotEvent(id="f2", title="The pier falls", act=2)]
    own.subplots.append(Subplot(id="fs1", title="The keeper's debt", description=""))
    own.promises.append(StoryPromise(id="fp1", promise_type="plot", title="The pier is rebuilt"))
    plots.give_own(p, series)
    p.save_project(str(path))
    return path, p, fall, series


def _file(path):
    return Path(path).with_name(Path(path).stem + ".subprojects.json")


def _dumps(p):
    return [x.model_dump_json() for x in plots.all_plots(p)]


def _titles(items):
    return [x.title for x in items]


# ── Stored as subprojects.md shows ─────────────────────────────────────

def test_no_key_until_a_link_is_made_and_unknown_keys_kept(tmp_path):
    path, p, fall, series = _storm(tmp_path)
    assert not _file(path).exists()
    assert plot_links.links(p, series) == [] and plot_links.linked(p, series) == []
    assert plot_links.with_linked(p, series) is plots.plot_of(p, series)
    _file(path).write_text(json.dumps({"version": 1, "later": {"x": 1},
                                       "plot_links": {"zz": [{"from": "main", "all": True,
                                                              "note": "kept"}]}}))
    assert plot_links.link_all(p, series, fall)
    data = json.loads(_file(path).read_text())
    assert data["later"] == {"x": 1}
    assert data["plot_links"]["zz"] == [{"from": "main", "all": True, "note": "kept"}]
    assert data["plot_links"][series] == [{"from": fall, "all": True}]


def test_link_all_link_chosen_parts_and_unlink(tmp_path):
    path, p, fall, series = _storm(tmp_path)
    assert plot_links.link_all(p, series, None)
    assert plot_links.link_items(p, series, fall, events=["f2"], subplots=["fs1"],
                                 promises=["fp1"])
    stored = json.loads(_file(path).read_text())["plot_links"][series]
    assert stored == [{"from": "main", "all": True},
                      {"from": fall, "events": ["f2"], "subplots": ["fs1"], "promises": ["fp1"]}]
    assert json.loads(_file(path).read_text())["version"] == 1
    # One item away from a chosen-parts link; the rest stay.
    assert plot_links.unlink(p, series, fall, events=["f2"])
    assert plot_links.links(p, series)[1] == {"from": fall, "subplots": ["fs1"],
                                              "promises": ["fp1"]}
    # An all-link goes whole, even when one item is named.
    assert plot_links.unlink(p, series, None, events=["anything"])
    assert [e["from"] for e in plot_links.links(p, series)] == [fall]
    assert plot_links.unlink(p, series, fall)
    assert "plot_links" not in json.loads(_file(path).read_text())
    assert not plot_links.unlink(p, series, fall)          # nothing left: nothing changed


def test_chosen_parts_replace_and_none_chosen_removes(tmp_path):
    path, p, fall, series = _storm(tmp_path)
    plot_links.link_items(p, series, fall, events=["f1"])
    plot_links.link_items(p, series, fall, events=["f2", "f2"])
    assert plot_links.links(p, series) == [{"from": fall, "events": ["f2"]}]
    plot_links.link_all(p, series, fall)
    assert plot_links.links(p, series) == [{"from": fall, "all": True}]
    plot_links.link_items(p, series, fall)
    assert plot_links.links(p, series) == []


def test_undo_puts_the_key_back(tmp_path):
    path, p, fall, series = _storm(tmp_path)
    before = plot_links.stored(p)
    assert before is None
    plot_links.link_all(p, series, fall)
    plot_links.restore(p, before)
    assert "plot_links" not in json.loads(_file(path).read_text())


# ── Read live ──────────────────────────────────────────────────────────

def test_linked_items_follow_the_owner(tmp_path):
    path, p, fall, series = _storm(tmp_path)
    plot_links.link_all(p, series, fall)
    plot_links.link_items(p, None, fall, events=["f1", "f2"])
    own = plots.plot_of(p, fall)
    own.freytag_pyramid.events[0].title = "The storm breaks early"
    own.freytag_pyramid.events.append(PlotEvent(id="f3", title="The lanterns go out"))
    whole, chosen = plot_links.linked(p, series)[0], plot_links.linked(p, None)[0]
    assert _titles(whole.events) == ["The storm breaks early", "The pier falls",
                                     "The lanterns go out"]
    assert _titles(chosen.events) == ["The storm breaks early", "The pier falls"]   # no addition
    own.freytag_pyramid.events = [e for e in own.freytag_pyramid.events if e.id != "f2"]
    whole, chosen = plot_links.linked(p, series)[0], plot_links.linked(p, None)[0]
    assert "The pier falls" not in _titles(whole.events) + _titles(chosen.events)
    assert chosen.gone == {"events": ["f2"]} and plot_links.gone(p, None) == 1
    assert plot_links.gone(p, series) == 0
    assert plot_links.links(p, None) == [{"from": fall, "events": ["f1", "f2"]}]   # kept


def test_no_chains(tmp_path):
    path, p, fall, series = _storm(tmp_path)
    plot_links.link_all(p, fall, None)          # The Fall brings in the first's
    plot_links.link_all(p, series, fall)        # the series brings in The Fall's
    got = plot_links.with_linked(p, series)
    titles = _titles(got.freytag_pyramid.events)
    assert "The storm breaks" in titles
    assert "The pier is sold" not in titles     # the first's, which The Fall links: not given


def test_the_owner_plot_is_never_changed(tmp_path):
    path, p, fall, series = _storm(tmp_path)
    before = _dumps(p)
    steps = [lambda: plot_links.link_all(p, series, fall),
             lambda: plot_links.link_items(p, None, fall, events=["f1"], promises=["fp1"]),
             lambda: plot_links.linked(p, series),
             lambda: plot_links.with_linked(p, series, marked=True),
             lambda: plot_links.with_linked(p, None),
             lambda: plot_reading.plot_for(p, series, marked=True),
             lambda: plot_reading.plot_here(p),
             lambda: plot_links.gone(p, None),
             lambda: plot_links.borrowers(p, fall),
             lambda: plot_links.unlink(p, None, fall, events=["f1"]),
             lambda: plot_links.unlink(p, series, fall)]
    for step in steps:
        step()
        assert _dumps(p) == before


def test_with_linked_marks_each_item_with_its_owner(tmp_path):
    path, p, fall, series = _storm(tmp_path)
    plot_links.link_all(p, series, fall)
    whole = plot_links.with_linked(p, series)
    assert whole is not plots.plot_of(p, series)
    assert [plot_links.owner_of(e) for e in whole.freytag_pyramid.events] == [fall, fall]
    assert plot_links.owner_of(whole.subplots[0]) == fall
    assert plot_links.owner_of(whole.promises[0]) == fall
    marked = plot_links.with_linked(p, series, marked=True)
    assert _titles(marked.freytag_pyramid.events) == ["The storm breaks (from The Fall)",
                                                      "The pier falls (from The Fall)"]
    assert marked.subplots[0].title == "The keeper's debt (from The Fall)"
    assert plots.plot_of(p, fall).subplots[0].title == "The keeper's debt"
    # Its own items first, then the linked ones.
    plots.plot_of(p, series).freytag_pyramid.events.append(PlotEvent(id="s1", title="Mine"))
    assert _titles(plot_links.with_linked(p, series).freytag_pyramid.events)[0] == "Mine"
    assert plot_links.owner_of(plots.plot_of(p, series).freytag_pyramid.events[0]) is None


def test_every_reader_gets_the_whole_plot_and_nothing_changes_without_links(tmp_path):
    path, p, fall, series = _storm(tmp_path)
    own = plots.plot_of(p, series)
    assert plot_reading.plot_for(p, series) is own
    assert plot_reading.plot_for(p, series, marked=True) is own
    p.activate_subproject(series)
    assert plot_reading.plot_here(p) is p.story_planning
    plot_links.link_items(p, series, fall, subplots=["fs1"])
    sub_ids = [s.id for s in plot_reading.plot_for(p, series).subplots]
    assert "fs1" in sub_ids                     # a chapter's subplot note naming it resolves
    assert "fs1" in [s.id for s in plot_reading.plot_here(p).subplots]
    from src.models import project_kind as pk
    with pk.as_manuscript(p, fall):
        assert plot_reading.plot_here(p) is plots.plot_of(p, fall)


def test_readiness_reads_the_linked_subplot(tmp_path):
    path, p, fall, series = _storm(tmp_path)
    plot_links.link_items(p, series, fall, subplots=["fs1"])
    from src.ai import readiness
    book = readiness.Book(p, series)
    ctx = readiness.BookContext(p, series, book, [], route=None, genre=None)
    assert "fs1" in [s.id for s in ctx.planning.subplots]
    assert book.planning_hash() != readiness.Book(p, fall).planning_hash()


def test_who_may_link(tmp_path):
    path, p, fall, series = _storm(tmp_path)
    assert plot_links.why_not(p, series, series) == "self"
    assert not plot_links.link_all(p, series, series)
    plots.share_again(p, series)
    assert plot_links.why_not(p, series, fall) == "shares"
    assert not plot_links.link_all(p, series, fall)
    assert plot_links.owners(p, fall) == [None]          # the series shares: not an owner
    plots.give_own(p, series)
    assert plot_links.owners(p, fall) == [None, series]
    unsaved = WriterProject(name="Unsaved")
    assert plot_links.why_not(unsaved, None) == "one"
    p.project_path = ""
    assert plot_links.why_not(p, series, fall) == "unsaved"


def test_a_sharing_subproject_shows_the_firsts_links(tmp_path):
    path, p, fall, series = _storm(tmp_path)
    plot_links.link_all(p, None, fall)
    plots.share_again(p, series)
    assert "The storm breaks" in _titles(plot_links.with_linked(p, series).freytag_pyramid.events)


def test_an_owner_set_to_share_again_resolves_to_the_plot_it_uses(tmp_path):
    path, p, fall, series = _storm(tmp_path)
    plot_links.link_all(p, series, fall)
    plots.share_again(p, fall)
    got = plot_links.linked(p, series)[0]
    assert got.here and "The pier is sold" in _titles(got.events)
    plot_links.link_all(p, None, series)
    plots.give_own(p, fall)
    plot_links.link_all(p, fall, None)
    plots.share_again(p, fall)
    # The first linking a subproject now sharing the first's: nothing doubled.
    assert all(link.count() == 0 for link in plot_links.linked(p, None)
               if link.owner == fall)


def test_a_dropped_owner_keeps_its_links(tmp_path):
    path, p, fall, series = _storm(tmp_path)
    plot_links.link_items(p, series, fall, events=["f1", "f2"])
    plot_links.link_all(p, None, fall)
    assert sorted(n for _s, n in plot_links.borrowers(p, fall)) == [2, 4]
    p.delete_subproject(fall, project_file=str(path))
    got = plot_links.linked(p, series)[0]
    assert not got.here and got.count() == 0 and got.owner == fall
    assert plot_links.name_of(p, fall) == "The Fall"     # read from its archived folder
    assert plot_links.links(p, series) == [{"from": fall, "events": ["f1", "f2"]}]
    assert plot_links.gone(p, series) == 0


def test_the_safety_check_summary():
    assert plot_links.summary({"plot_links": {"a": [{"from": "main", "all": True}]}}) == \
        "1 plot link(s) in 1 subproject(s)"
    assert plot_links.summary({}) == ""


# ── Saved here, opened by the code from before phase J ─────────────────

def _unstamped(path):
    return re.sub(rb',\n  "updated_at": "[^"]*"\n}\s*$', b"\n}", Path(path).read_bytes())


def test_a_novel_project_is_byte_for_byte(tmp_path):
    path = _copy(tmp_path, "novel_plain")
    p = _load(path)
    p.save_project(str(path))
    settled = _unstamped(path)
    p = _load(path)
    assert plot_links.with_linked(p, None) is p.story_planning
    assert plot_reading.plot_here(p) is p.story_planning
    p.save_project(str(path))
    assert _unstamped(path) == settled
    assert not _file(path).exists()


def test_files_saved_here_open_in_the_code_from_before(tmp_path):
    path, p, fall, series = _storm(tmp_path)
    plot_links.link_all(p, series, fall)
    plot_links.link_items(p, None, fall, events=["f1"])
    p.save_project(str(path))
    made = json.loads((BEFORE / "made.json").read_text())
    old = tmp_path / "old"
    old.mkdir()
    try:
        archive = subprocess.run(["git", "-C", str(ROOT), "archive", made["commit"], "src"],
                                 capture_output=True, check=True).stdout
    except Exception as e:
        pytest.skip(f"git archive not available: {e}")
    subprocess.run(["tar", "-x", "-C", str(old)], input=archive, check=True)
    code = ("import sys, json; sys.path.insert(0, sys.argv[1]);"
            "from src.models.project import WriterProject;"
            "p = WriterProject.load_project(sys.argv[2]);"
            "print(json.dumps([e.title for e in p.story_planning.freytag_pyramid.events]))")
    out = subprocess.run([sys.executable, "-c", code, str(old), str(path)],
                         capture_output=True, text=True, cwd=str(old))
    assert out.returncode == 0, out.stderr[-2000:]
    titles = json.loads(out.stdout.strip().splitlines()[-1])
    assert titles == _titles(plots.plot_of(p, None).freytag_pyramid.events)
