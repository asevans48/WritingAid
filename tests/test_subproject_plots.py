"""J.5: a plot for each subproject, how it is held and stored
(subprojects.md, *A plot for each subproject*, *Stored*). No Qt."""

from __future__ import annotations

import copy
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_j"

from src.data import plot_store, safe_store  # noqa: E402
from src.models import subproject_plots as plots  # noqa: E402
from src.models.project import (Manuscript, PlotEvent, StoryPlanning,  # noqa: E402
                                WriterProject)


def _copy(tmp_path, name):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _load(path):
    return WriterProject.load_project(str(path))


def _unstamped(path):
    return re.sub(rb',\n  "updated_at": "[^"]*"\n}\s*$', b"\n}", Path(path).read_bytes())


def _event(title, eid=None):
    return PlotEvent(id=eid or f"ev-{title}", title=title)


def _titles(plot):
    return [e.title for e in plot.freytag_pyramid.events]


def _plots_file(path):
    return Path(path).with_name(Path(path).stem + ".plots.json")


def _new(tmp_path, name="Universe"):
    path = tmp_path / "p" / "project.writerproj"
    path.parent.mkdir(parents=True)
    p = WriterProject(name=name, manuscript=Manuscript(title=name))
    p.story_planning.freytag_pyramid.events.append(_event("First"))
    p.save_project(str(path))
    return path, p


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    yield
    safe_store._reset_for_tests()


# ── Nothing changes for a project from before ──────────────────────────

def test_a_novel_without_subprojects_is_byte_for_byte(tmp_path):
    path = _copy(tmp_path, "novel_plain")
    p = _load(path)
    p.save_project(str(path))
    settled = _unstamped(path)
    p = _load(path)
    assert p.subprojects == [] and plots.state(p, None) == plots.FIRST
    p.save_project(str(path))
    assert _unstamped(path) == settled
    assert not _plots_file(path).exists()


def test_novellas_from_before_share_the_first_plot(tmp_path):
    path = _copy(tmp_path, "novel_novellas")
    p = _load(path)
    first = p.story_planning
    for sp in p.subprojects:
        assert plots.state(p, sp.id) == plots.SHARES
        assert plots.plot_of(p, sp.id) is first
    assert plots.plot_of(p, None) is first
    p.activate_subproject(p.subprojects[0].id)
    assert p.story_planning is first
    p.story_planning.freytag_pyramid.events.append(_event("Added in a novella"))
    p.save_project(str(path))
    raw = json.loads(path.read_text())
    assert "Added in a novella" in [e["title"] for e in raw["story_planning"]["freytag_pyramid"]["events"]]
    assert not _plots_file(path).exists()
    for sp in p.subprojects:
        side = json.loads((path.parent / "subprojects" / sp.id / "subproject.json").read_text())
        assert "plot" not in side and "plot_shared" not in side


def test_the_same_edit_is_byte_for_byte_what_the_code_from_before_writes(tmp_path):
    """The code from before phase J (the commit J.1 noted), run in its own
    process on a copy, and this code on another copy: the same edit in a
    novella gives the same project file."""
    made = json.loads((BEFORE / "made.json").read_text())
    old = tmp_path / "old"
    old.mkdir()
    try:
        archive = subprocess.run(["git", "-C", str(ROOT), "archive", made["commit"], "src"],
                                 capture_output=True, check=True).stdout
    except Exception as e:                      # no git here: nothing to compare with
        pytest.skip(f"git archive not available: {e}")
    subprocess.run(["tar", "-x", "-C", str(old)], input=archive, check=True)
    edit = ("p.activate_subproject(p.subprojects[0].id);"
            "p.story_planning.freytag_pyramid.events.append(PlotEvent(id='e9', title='Edit'));"
            "p.story_planning = p.story_planning.model_copy(deep=True);"
            "p.save_project(sys.argv[2])")
    code = ("import sys; sys.path.insert(0, sys.argv[1]);"
            "from src.models.project import WriterProject, PlotEvent;"
            "p = WriterProject.load_project(sys.argv[2]);" + edit)
    written = []
    for code_root in (old, ROOT):                  # the same place, so the same paths
        shutil.rmtree(tmp_path / "novel_novellas", ignore_errors=True)
        path = _copy(tmp_path, "novel_novellas")
        out = subprocess.run([sys.executable, "-c", code, str(code_root), str(path)],
                             capture_output=True, text=True, cwd=str(code_root))
        assert out.returncode == 0, out.stderr[-2000:]
        written.append(_unstamped(path))
    assert written[0] == written[1]
    assert not _plots_file(path).exists()


# ── The six dangers ────────────────────────────────────────────────────

def test_a_save_with_an_own_plot_open_keeps_the_first_in_the_project_file(tmp_path):
    path, p = _new(tmp_path)
    a = p.create_subproject("A")
    p.activate_subproject(a.id)
    assert p.story_planning is not plots.plot_of(p, None)
    p.story_planning.freytag_pyramid.events.append(_event("Own"))
    p.save_project(str(path))
    raw = json.loads(path.read_text())
    assert [e["title"] for e in raw["story_planning"]["freytag_pyramid"]["events"]] == ["First"]
    stored = json.loads(_plots_file(path).read_text())
    assert stored["version"] == 1
    assert stored["plots"][a.id]["shared"] is False
    assert [e["title"] for e in stored["plots"][a.id]["plot"]["freytag_pyramid"]["events"]] == ["Own"]
    side = json.loads((path.parent / "subprojects" / a.id / "subproject.json").read_text())
    assert side["plot_shared"] is False and side["plot"] == stored["plots"][a.id]["plot"]
    again = _load(path)
    assert again.active_subproject_id == a.id
    assert _titles(again.story_planning) == ["Own"]
    assert _titles(plots.plot_of(again, None)) == ["First"]
    assert plots.state(again, a.id) == plots.OWN


def test_assigning_a_new_plot_changes_the_open_ones_only(tmp_path):
    path, p = _new(tmp_path)
    a = p.create_subproject("A")
    p.activate_subproject(a.id)
    first = plots.plot_of(p, None)
    fresh = StoryPlanning()
    fresh.freytag_pyramid.events.append(_event("From the screen"))
    p.story_planning = fresh                     # the Plot screen's get_data()
    assert plots.plot_of(p, a.id) is fresh
    assert plots.plot_of(p, None) is first and _titles(first) == ["First"]
    p.activate_subproject(None)
    assert p.story_planning is first


def test_another_scopes_plot_is_refused(tmp_path, capsys):
    path, p = _new(tmp_path)
    a = p.create_subproject("A")
    first = p.story_planning
    p.activate_subproject(a.id)
    own = p.story_planning
    p.story_planning = first
    plots.sync(p)
    assert p.story_planning is own
    assert plots.plot_of(p, None) is first
    assert "Refusing" in capsys.readouterr().out


def test_a_swap_after_an_unsynced_assignment_loses_nothing(tmp_path):
    path, p = _new(tmp_path)
    a = p.create_subproject("A")
    b = p.create_subproject("B")
    p.activate_subproject(a.id)
    fresh = StoryPlanning()
    fresh.freytag_pyramid.events.append(_event("Typed in A"))
    p.story_planning = fresh
    p.activate_subproject(b.id)                  # no sync in between
    assert _titles(plots.plot_of(p, a.id)) == ["Typed in A"]
    assert _titles(p.story_planning) == []
    p.activate_subproject(None)
    replaced = StoryPlanning()
    replaced.freytag_pyramid.events.append(_event("First, edited"))
    p.story_planning = replaced
    plots.swap(p, a.id)
    assert _titles(plots.plot_of(p, None)) == ["First, edited"]
    assert _titles(p.story_planning) == ["Typed in A"]


def test_an_unreadable_plots_file_uses_the_recovery_copies(tmp_path):
    told = []
    safe_store.set_notifier(told.append)
    path, p = _new(tmp_path)
    a = p.create_subproject("Alpha")
    b = p.create_subproject("Beta")
    plots.plot_of(p, a.id).freytag_pyramid.events.append(_event("A's"))
    plots.plot_of(p, b.id).freytag_pyramid.events.append(_event("B's"))
    plots.share_again(p, b.id)
    p.save_project(str(path))
    _plots_file(path).write_text("{ not json")
    again = _load(path)
    aside = list(path.parent.glob("project.plots.json.unreadable-*"))
    assert len(aside) == 1 and aside[0].read_text() == "{ not json"
    assert _titles(plots.plot_of(again, a.id)) == ["A's"]
    assert plots.state(again, b.id) == plots.SHARES
    assert _titles(again._own_plots[b.id]) == ["B's"]          # kept while sharing
    assert any("Alpha" in m and "Beta" in m for m in told)
    again.save_project(str(path))
    stored = json.loads(_plots_file(path).read_text())
    assert [e["title"] for e in stored["plots"][a.id]["plot"]["freytag_pyramid"]["events"]] == ["A's"]
    assert stored["plots"][b.id]["shared"] is True
    assert [e["title"] for e in stored["plots"][b.id]["plot"]["freytag_pyramid"]["events"]] == ["B's"]
    raw = json.loads(path.read_text())
    assert [e["title"] for e in raw["story_planning"]["freytag_pyramid"]["events"]] == ["First"]


def test_an_unreadable_file_with_no_copies_is_never_written_empty(tmp_path):
    path = _copy(tmp_path, "novel_novellas")
    _plots_file(path).write_text("[1, 2")
    p = _load(path)
    assert all(plots.state(p, sp.id) == plots.SHARES for sp in p.subprojects)
    p.save_project(str(path))
    assert not _plots_file(path).exists()          # nothing to write: no empty plot
    assert list(path.parent.glob("*.plots.json.unreadable-*"))


def test_a_subproject_dropped_while_open(tmp_path):
    path, p = _new(tmp_path)
    a = p.create_subproject("A")
    p.activate_subproject(a.id)
    p.story_planning.freytag_pyramid.events.append(_event("Dropped's"))
    p.save_project(str(path))
    first = plots.plot_of(p, None)
    assert p.delete_subproject(a.id, project_file=str(path))
    assert p.story_planning is first and p.active_subproject_id is None
    p.save_project(str(path))
    stored = json.loads(_plots_file(path).read_text())
    assert [e["title"] for e in stored["plots"][a.id]["plot"]["freytag_pyramid"]["events"]] == ["Dropped's"]
    archived = list((path.parent / "subprojects" / "_deleted").glob(f"{a.id}_*/subproject.json"))
    assert archived and "plot" in json.loads(archived[0].read_text())
    again = _load(path)
    assert again.subprojects == [] and _titles(again.story_planning) == ["First"]
    again.save_project(str(path))
    assert a.id in json.loads(_plots_file(path).read_text())["plots"]   # kept, not loaded


# ── The states ─────────────────────────────────────────────────────────

def test_a_new_subproject_has_its_own_empty_plot_and_comes_back(tmp_path):
    path, p = _new(tmp_path)
    a = p.create_subproject("A")
    assert plots.state(p, a.id) == plots.OWN
    own = plots.plot_of(p, a.id)
    assert _titles(own) == [] and own is not plots.plot_of(p, None)
    own.freytag_pyramid.events.append(_event("Kept"))
    p.activate_subproject(a.id)
    assert plots.share_again(p, a.id)
    assert plots.state(p, a.id) == plots.SHARES
    assert p.story_planning is plots.plot_of(p, None)
    assert plots.give_own(p, a.id) is own
    assert p.story_planning is own and _titles(own) == ["Kept"]
    assert plots.give_own(p, None) is None and not plots.share_again(p, None)


def test_an_older_versions_view_and_back(tmp_path):
    path, p = _new(tmp_path)
    a = p.create_subproject("A")
    plots.plot_of(p, a.id).freytag_pyramid.events.append(_event("Own"))
    p.save_project(str(path))
    held = tmp_path / "held.json"
    shutil.move(str(_plots_file(path)), held)
    older = _load(path)
    assert plots.state(older, a.id) == plots.SHARES
    assert _titles(plots.plot_of(older, a.id)) == ["First"]
    older.save_project(str(path))                  # the recovery copy is kept
    side = json.loads((path.parent / "subprojects" / a.id / "subproject.json").read_text())
    assert [e["title"] for e in side["plot"]["freytag_pyramid"]["events"]] == ["Own"]
    assert not _plots_file(path).exists()
    shutil.move(str(held), _plots_file(path))
    back = _load(path)
    assert plots.state(back, a.id) == plots.OWN
    assert _titles(plots.plot_of(back, a.id)) == ["Own"]
    assert _titles(plots.plot_of(back, None)) == ["First"]


def test_unknown_keys_survive_a_save(tmp_path):
    path, p = _new(tmp_path)
    a = p.create_subproject("A")
    p.save_project(str(path))
    data = json.loads(_plots_file(path).read_text())
    data["future"] = {"x": 1}
    data["plots"][a.id]["colour"] = "teal"
    data["plots"][a.id]["plot"]["newer_field"] = [1, 2]
    data["plots"]["gone1234"] = {"shared": False, "plot": {"main_plot": "elsewhere"}}
    _plots_file(path).write_text(json.dumps(data))
    again = _load(path)
    again.activate_subproject(a.id)
    again.story_planning.main_plot = "changed"
    again.save_project(str(path))
    out = json.loads(_plots_file(path).read_text())
    assert out["future"] == {"x": 1}
    assert out["plots"][a.id]["colour"] == "teal"
    assert out["plots"][a.id]["plot"]["newer_field"] == [1, 2]
    assert out["plots"][a.id]["plot"]["main_plot"] == "changed"
    assert out["plots"]["gone1234"] == {"shared": False, "plot": {"main_plot": "elsewhere"}}


def test_a_newer_apps_file_is_read_and_never_written(tmp_path):
    path, p = _new(tmp_path)
    a = p.create_subproject("A")
    p.save_project(str(path))
    data = json.loads(_plots_file(path).read_text())
    data["version"] = 2
    _plots_file(path).write_text(json.dumps(data))
    before = _plots_file(path).read_bytes()
    again = _load(path)
    assert plots.state(again, a.id) == plots.OWN
    again.save_project(str(path))
    assert _plots_file(path).read_bytes() == before


def test_every_dump_and_copy_is_canonical(tmp_path):
    path, p = _new(tmp_path)
    a = p.create_subproject("A")
    p.activate_subproject(a.id)
    p.story_planning.freytag_pyramid.events.append(_event("Own"))
    for dump in (p.model_dump(), p.model_dump(mode="json"), json.loads(p.model_dump_json())):
        assert [e["title"] for e in dump["story_planning"]["freytag_pyramid"]["events"]] == ["First"]
    assert "story_planning" not in p.model_dump(exclude={"story_planning"})
    deep = p.model_copy(deep=True)
    assert _titles(deep.story_planning) == ["Own"]
    assert _titles(plots.plot_of(deep, None)) == ["First"]
    assert deep.story_planning is plots.plot_of(deep, a.id)
    assert deep.story_planning is not p.story_planning
    shallow = p.model_copy(update={"description": "x"})
    assert [e["title"] for e in shallow.model_dump()["story_planning"]["freytag_pyramid"]["events"]] == ["First"]
    clone = copy.deepcopy(p)
    assert clone.story_planning is plots.plot_of(clone, a.id)
    rebuilt = WriterProject(**json.loads(p.model_dump_json()))
    assert _titles(rebuilt.story_planning) == ["First"]          # as an older version sees it
    draft = p.create_draft_from_current("D")
    assert draft is not None
    p.save_project(str(path))
    raw = json.loads(path.read_text())
    assert [e["title"] for e in raw["story_planning"]["freytag_pyramid"]["events"]] == ["First"]
    side = json.loads((path.parent / "subprojects" / a.id / "subproject.json").read_text())
    assert [e["title"] for e in side["plot"]["freytag_pyramid"]["events"]] == ["Own"]


def test_an_interrupted_write_leaves_the_old_file_whole(tmp_path, monkeypatch):
    path, p = _new(tmp_path)
    a = p.create_subproject("A")
    p.save_project(str(path))
    before = _plots_file(path).read_bytes()
    plots.plot_of(p, a.id).main_plot = "new words"
    real = os.replace

    def broken(src, dst, *args, **kwargs):
        if str(dst).endswith(".plots.json"):
            raise OSError("disk full")
        return real(src, dst, *args, **kwargs)
    monkeypatch.setattr(os, "replace", broken)
    p.save_project(str(path))                      # never stops the project's save
    monkeypatch.undo()
    assert _plots_file(path).read_bytes() == before
    assert not list(path.parent.glob(".project.plots.json.*.tmp"))
    assert plots.plot_of(p, a.id).main_plot == "new words"
    side = json.loads((path.parent / "subprojects" / a.id / "subproject.json").read_text())
    assert side["plot"]["main_plot"] == "new words"   # the recovery copy has it
    p.save_project(str(path))
    assert json.loads(_plots_file(path).read_text())["plots"][a.id]["plot"]["main_plot"] == "new words"


def test_a_recovered_orphan_gets_its_sidecars_plot(tmp_path):
    path, p = _new(tmp_path)
    a = p.create_subproject("A")
    plots.plot_of(p, a.id).freytag_pyramid.events.append(_event("Orphan's"))
    p.save_project(str(path))
    raw = json.loads(path.read_text())
    raw["subprojects"] = []                        # an older app saved it
    path.write_text(json.dumps(raw))
    _plots_file(path).unlink()
    again = _load(path)
    assert [sp.id for sp in again.subprojects] == [a.id]
    assert _titles(plots.plot_of(again, a.id)) == ["Orphan's"]


def test_the_holder_follows_when_the_open_subproject_leaves_the_list(tmp_path):
    path, p = _new(tmp_path)
    a = p.create_subproject("A")
    p.activate_subproject(a.id)
    own = p.story_planning
    p.subprojects = []
    plots.sync(p)
    assert p.story_planning is plots.plot_of(p, None)
    assert p._own_plots[a.id] is own


def test_the_safety_check_reads_the_plots_file(tmp_path, capsys):
    sys.path.insert(0, str(ROOT / "scripts"))
    import check_project_safety as safety
    path = _copy(tmp_path, "hybrid")
    assert safety.check(path) is True
    p = _load(path)
    sid = p.subprojects[0].id
    plots.give_own(p, sid).freytag_pyramid.events.append(_event("Own"))
    p.save_project(str(path))
    capsys.readouterr()
    before = safety.snapshot(path.parent)
    assert safety.check(path) is True
    out = capsys.readouterr().out
    assert "plots.json: 1 plot(s) of their own, 0 kept while sharing" in out
    assert "Own" not in out
    assert safety.snapshot(path.parent) == before
