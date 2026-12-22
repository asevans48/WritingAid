"""J.12: add a project as a subproject, the writing, the plans, the plot
(subprojects.md, *Add a project as a subproject*).

Copies of the projects saved before phase J (tests/fixtures/before_phase_j)
in scratch folders; invented text only; no model runs."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_j"

from src.data import adapted_from, plot_links, project_add as pa, safe_store  # noqa: E402
from src.data import subproject_store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models import subproject_plots as plots  # noqa: E402
from src.models.project import ManuscriptDraft, WriterProject  # noqa: E402


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    pk.forget()
    yield
    safe_store._reset_for_tests()
    pk.forget()


def _copy(tmp_path, name, as_name=None):
    dest = tmp_path / (as_name or name)
    shutil.copytree(BEFORE / name, dest)
    return next(dest.glob("*.writerproj"))


def _load(path):
    return WriterProject.load_project(str(path))


def _snapshot(folder):
    return {str(p.relative_to(folder)): hashlib.sha1(p.read_bytes()).hexdigest()
            for p in sorted(Path(folder).rglob("*")) if p.is_file()}


def _unstamped(data: bytes) -> bytes:
    return re.sub(rb'"updated_at": "[^"]*"', b'"updated_at": ""', data)


def _plans(ch):
    d = ch.planning.model_dump()
    for n in d["subplot_notes"]:
        n.pop("subplot_id")
    return d


def _rich_source(tmp_path, name="novel_novellas"):
    """A copy of a project from before with more in it: an outline and a
    second saved draft on its first part, a whole draft, and an Adapted from
    link from a novella's part to it. Written with this code, in a copy."""
    path = _copy(tmp_path, name, "source")
    p = _load(path)
    folder = path.parent
    c1 = p.get_main_manuscript().chapters[0]
    c1.planning.outline = "The keeper climbs the lighthouse stair and counts the steps."
    c1.add_revision(notes="Second take", content="A second take on the pier at dawn.",
                    project_dir=folder)
    c1.content = "A second take on the pier at dawn."
    d = p.create_draft_from_current("Harbour rewrite", source=p.get_main_manuscript())
    d.id = "d1"
    p.save_project(str(path))
    if p.subprojects:
        assert adapted_from.link(p, p.subprojects[0].manuscript.chapters[0].id, "c1")
    return path


def _target(tmp_path, name="hybrid"):
    """A copy of a project from before, opened and saved once (a save
    rewrites the recovery copies and chapter entries as it always does)."""
    path = _copy(tmp_path, name, "target")
    p = _load(path)
    p.save_project(str(path))
    return path, _load(path)


def _add(target, source_path, keep=None):
    source, scratch = pa.read(source_path, target)
    plan = pa.plan(source, target, scratch)
    if keep is not None:
        for part, k in zip(plan.parts, keep):
            part.keep = k
    try:
        return plan, pa.apply(plan)
    finally:
        pa.discard(scratch)


# ── The other project is never changed ─────────────────────────────────

def test_the_other_project_is_untouched_through_read_preview_add_and_undo(tmp_path):
    src = _copy(tmp_path, "podcast", "source")                # with Video Studio media beside
    raw = json.loads(src.read_text())
    raw["manuscript"]["chapters"][1]["number"] = 7            # load_project would repair this
    src.write_text(json.dumps(raw, indent=2))
    before = _snapshot(src.parent)
    path, target = _target(tmp_path)
    source, scratch = pa.read(src, target)
    assert source.get_main_manuscript().chapters[1].number == 2      # repaired, in the copy
    copied = [p for p in scratch.rglob("*") if p.is_file()]
    assert any(p.name == "revision_001.md" for p in copied)
    assert not any("_video_studio" in str(p) or p.suffix == ".mp4" for p in copied)
    plan = pa.plan(source, target, scratch)
    assert _snapshot(src.parent) == before
    added = pa.apply(plan)
    pa.discard(scratch)
    assert not scratch.exists()
    assert _snapshot(src.parent) == before
    assert pa.undo(target, added)[0]
    assert _snapshot(src.parent) == before


def test_cancel_at_the_preview_changes_nothing(tmp_path):
    path, target = _target(tmp_path)
    before = _snapshot(path.parent)
    source, scratch = pa.read(_rich_source(tmp_path), target)
    pa.plan(source, target, scratch)
    pa.discard(scratch)
    assert _snapshot(path.parent) == before
    assert [sp.name for sp in target.subprojects] == ["The Fall", "Night Shift: the series"]


# ── A Novel with two novellas into the hybrid sample ───────────────────

def test_a_novel_with_two_novellas_comes_in_whole(tmp_path):
    src = _rich_source(tmp_path)
    path, target = _target(tmp_path)
    source = _load(src)
    plan, added = _add(target, src)
    assert len(added.scopes) == 3
    names = [target.get_subproject(s).name for s in added.scopes]
    assert names == ["Harbour Light", "The Fall (Harbour Light)", "The Return"]
    # one group, named after the project, with the three in it
    groups = subproject_store.groups(target)
    assert [g["name"] for g in groups] == ["Harbour Light"]
    assert groups[0]["members"] == added.scopes
    record = subproject_store.load(target)["added"]
    assert record[0]["from"] == src.name and record[0]["scope"] == added.scopes[0]
    folder = path.parent
    pairs = [(None, added.scopes[0])] + [(sp.id, new) for sp, new in
                                         zip(source.subprojects, added.scopes[1:])]
    for old_scope, new in pairs:
        ms_old = source.get_manuscript_for(old_scope)
        sp = target.get_subproject(new)
        assert [c.title for c in sp.manuscript.chapters] == [c.title for c in ms_old.chapters]
        for old, ch in zip(ms_old.chapters, sp.manuscript.chapters):
            assert ch.content == old.content
            assert _plans(ch) == _plans(old)            # subplot ids renewed: see below
            assert len(ch.revisions) == len(old.revisions)
            assert ch.folder_path.startswith(f"subprojects/{new}/chapters/")
            for f in sorted((src.parent / old.folder_path).iterdir()):   # every file, equal
                copied = folder / ch.folder_path / f.name
                assert copied.read_bytes() == f.read_bytes(), copied
        assert pk.kind_of(target, new) == "novel"
    # the plot: the first one's own; the two novellas link the whole of it
    first = added.scopes[0]
    assert plots.state(target, first) == plots.OWN
    assert [e.title for e in plots.plot_of(target, first).freytag_pyramid.events] == \
        [e.title for e in source.story_planning.freytag_pyramid.events]
    for sid in added.scopes[1:]:
        assert plots.state(target, sid) == plots.OWN
        assert plot_links.links(target, sid) == [{"from": first, "all": True}]
        shown = plot_links.with_linked(target, sid)
        assert [e.title for e in shown.freytag_pyramid.events] == \
            [e.title for e in source.story_planning.freytag_pyramid.events]
    # the whole draft came with its subproject
    drafts = target.drafts_for_scope(first)
    assert [d.name for d in drafts] == ["Harbour rewrite"]
    assert drafts[0].chapters[0].content == source.drafts[0].chapters[0].content


def test_it_opens_again_as_it_was_saved(tmp_path):
    src = _rich_source(tmp_path)
    path, target = _target(tmp_path)
    _plan, added = _add(target, src)
    again = _load(path)
    assert [sp.name for sp in again.subprojects][2:] == \
        ["Harbour Light", "The Fall (Harbour Light)", "The Return"]
    first = added.scopes[0]
    assert plots.state(again, first) == plots.OWN
    assert plot_links.links(again, added.scopes[1]) == [{"from": first, "all": True}]
    assert again.get_subproject(first).manuscript.chapters[0].content == \
        "A second take on the pier at dawn."


def test_a_podcast_project_comes_in_as_a_podcast(tmp_path):
    path, target = _target(tmp_path)
    _plan, added = _add(target, _copy(tmp_path, "podcast", "source"))
    assert [target.get_subproject(s).name for s in added.scopes] == \
        ["Night Shift 2", "The Fall (Night Shift)"]
    for sid in added.scopes:
        assert pk.kind_of(target, sid) == "podcast"
        assert pk.own_kind(target, sid) == "podcast"
    assert pk.kind_of(target, pk.PROJECT) == "novel"           # the project's own: unchanged
    target.activate_subproject(added.scopes[0])
    assert pk.kind_of(target) == "podcast"
    assert pk.word(target, "chapter", capital=True) == "Episode"


# ── Ids ────────────────────────────────────────────────────────────────

def test_clashing_ids_are_renewed_and_every_reference_resolves(tmp_path):
    src = _rich_source(tmp_path)
    path, target = _target(tmp_path)
    target.drafts.append(ManuscriptDraft(id="d1", name="Mine"))   # a draft id the copy uses
    target.save_project(str(path))
    mine_chapters = {c.id for _s, ms in target.iter_manuscripts() for c in ms.chapters}
    mine_plot = {i.id for i in pa._plot_items(target.story_planning)}
    assert {"c1", "c2", "c3"} <= mine_chapters and {"e1", "s1", "pr1"} <= mine_plot
    source = _load(src)
    _plan, added = _add(target, src)
    first = added.scopes[0]
    new_chapters = [c for sid in added.scopes for c in
                    target.get_subproject(sid).manuscript.chapters]
    assert not {c.id for c in new_chapters} & mine_chapters        # a chapter
    plot = plots.plot_of(target, first)
    ids = {i.id for i in pa._plot_items(plot)}
    assert not ids & mine_plot                                      # an event, a subplot
    assert [d.id for d in target.drafts_for_scope(first)] != ["d1"]  # a draft
    assert "d1" in {d.id for d in target.drafts}                     # mine kept its own
    # every reference inside the copy still resolves, to the same thing
    old_subplots = {s.id: s.title for s in source.story_planning.subplots}
    new_subplots = {s.id: s.title for s in plot.subplots}
    noted = 0
    for sid in added.scopes:
        shown = plot_links.with_linked(target, sid)
        here = {s.id for s in shown.subplots}
        for ch in target.get_subproject(sid).manuscript.chapters:
            for note in ch.planning.subplot_notes:
                if note.subplot_id:
                    noted += 1
                    assert note.subplot_id in here, note.subplot_id
    assert noted
    for ev in plot.freytag_pyramid.events:
        for s in ev.related_subplots:
            assert s in new_subplots
    assert sorted(new_subplots.values()) == sorted(old_subplots.values())
    # the Adapted from link between the copied parts uses the new ids
    links = adapted_from.all_links(target)
    fall_part = target.get_subproject(added.scopes[1]).manuscript.chapters[0].id
    c1_new = target.get_subproject(first).manuscript.chapters[0].id
    assert any(l.adaptation == fall_part and l.source == c1_new for l in links)
    # and the open project's own plot, chapters and draft are as they were
    assert {i.id for i in pa._plot_items(target.story_planning)} == mine_plot


# ── Nothing of the open project changes ────────────────────────────────

def _mine(target, path, mine=None):
    scopes = [None] + (mine if mine is not None else [sp.id for sp in target.subprojects])
    out = {"chapters": {}, "plots": {}, "kinds": {}}
    for s in scopes:
        ms = target.get_manuscript_for(s)
        out["chapters"][s] = [c.model_dump(mode="json", exclude={"updated_at"})
                              for c in ms.chapters]
        for d in out["chapters"][s]:                  # a save fills these in memory
            for rev in d["revisions"]:
                rev.pop("content")
        out["plots"][s] = plots.plot_of(target, s).model_dump(mode="json")
        out["kinds"][s] = pk.own_kind(target, s)
    folder = path.parent
    out["files"] = {k: v for k, v in _snapshot(folder).items()
                    if not k.endswith(".writerproj") and not k.startswith("subprojects/")
                    and ".subprojects.json" not in k and ".kind.json" not in k
                    and ".plots.json" not in k
                    and ".studios.json" not in k}         # B.1: the added ones' own Studios
    out["own_folders"] = {k: v for k, v in _snapshot(folder).items()
                          if any(k.startswith(f"subprojects/{sid}/chapters/") for sid in scopes
                                 if sid)}
    return out


def test_nothing_of_the_open_project_changes(tmp_path):
    path, target = _target(tmp_path)
    mine = [sp.id for sp in target.subprojects]
    before = _mine(target, path)
    kinds_before = dict(pk.stored_manuscript_kinds(target))
    _add(target, _rich_source(tmp_path))
    after = _mine(target, path, mine)
    for key in ("chapters", "plots", "kinds"):
        assert {k: v for k, v in after[key].items() if k is None or k in mine} == before[key]
    assert after["files"] == before["files"]
    assert after["own_folders"] == before["own_folders"]
    kinds_after = pk.stored_manuscript_kinds(target)
    assert {k: v for k, v in kinds_after.items() if k in kinds_before} == kinds_before


def test_a_failure_half_way_leaves_the_project_as_it_was(tmp_path, monkeypatch):
    path, target = _target(tmp_path)
    before = _snapshot(path.parent)
    names = [sp.name for sp in target.subprojects]
    source, scratch = pa.read(_rich_source(tmp_path), target)
    plan = pa.plan(source, target, scratch)
    calls = []
    real = pa._copy_file

    def flaky(a, b):
        calls.append(a)
        if len(calls) == 4:
            raise OSError("the disk said no")
        real(a, b)
    monkeypatch.setattr(pa, "_copy_file", flaky)
    with pytest.raises(pa.AddFailed, match="the disk said no"):
        pa.apply(plan)
    pa.discard(scratch)
    assert len(calls) == 4
    assert _snapshot(path.parent) == before                    # no folder left behind
    assert [sp.name for sp in target.subprojects] == names
    assert set(target._own_plots) <= {sp.id for sp in target.subprojects}
    again = _load(path)
    assert [sp.name for sp in again.subprojects] == names


# ── Undo ───────────────────────────────────────────────────────────────

def test_undo_before_a_save_takes_everything_away(tmp_path):
    path, target = _target(tmp_path)
    before = _snapshot(path.parent)
    project_file = path.read_bytes()
    _plan, added = _add(target, _rich_source(tmp_path))
    done, said = pa.undo(target, added)
    assert done and said == "“Harbour Light” was taken away again."
    after = _snapshot(path.parent)
    rel = path.name
    assert {k: v for k, v in after.items() if k != rel} == \
        {k: v for k, v in before.items() if k != rel}
    assert _unstamped(path.read_bytes()) == _unstamped(project_file)
    assert [sp.name for sp in target.subprojects] == ["The Fall", "Night Shift: the series"]


def test_undo_after_a_change_inside_keeps_it_and_says_why(tmp_path):
    path, target = _target(tmp_path)
    _plan, added = _add(target, _rich_source(tmp_path))
    sp = target.get_subproject(added.scopes[1])
    sp.manuscript.chapters[0].content += " One more line, written since."
    done, said = pa.undo(target, added)
    assert not done
    assert said.startswith("“Harbour Light” was kept: it has changed since it was added")
    assert "The Fall (Harbour Light): its writing, plans or plot" in said
    assert len(target.subprojects) == 5
    assert (path.parent / "subprojects" / sp.id).is_dir()


# ── Refusals ───────────────────────────────────────────────────────────

def test_the_refusals_each_say_why_and_change_nothing(tmp_path):
    path, target = _target(tmp_path)
    before = _snapshot(path.parent)
    with pytest.raises(pa.Refused, match="is the project that is open"):
        pa.read(path, target)
    bad = tmp_path / "bad" / "Broken.writerproj"
    bad.parent.mkdir()
    bad.write_text("{ not json")
    with pytest.raises(pa.Refused, match="“Broken” could not be read, so nothing was added"):
        pa.read(bad, target)
    newer = _copy(tmp_path, "novel_plain", "newer")
    raw = json.loads(newer.read_text())
    raw["schema_version"] = 99
    newer.write_text(json.dumps(raw))
    with pytest.raises(pa.Refused, match="saved by a newer version of the app"):
        pa.read(newer, target)
    unsaved = WriterProject(name="Unsaved")
    with pytest.raises(pa.Refused, match="Save this project first"):
        pa.read(_copy(tmp_path, "novel_plain", "other"), unsaved)
    assert _snapshot(path.parent) == before


def test_adding_the_same_project_twice_is_found(tmp_path):
    path, target = _target(tmp_path)
    src = _copy(tmp_path, "novel_plain", "source")
    assert pa.added_before(target, src) == []
    _add(target, src)
    found = pa.added_before(target, src)
    assert len(found) == 1 and pa.record_line(found[0])
    _plan, again = _add(target, src)
    assert [target.get_subproject(s).name for s in again.scopes] == ["Harbour Light 2"]
    assert len(pa.added_before(target, src)) == 2


def test_a_plain_novel_makes_one_subproject_and_no_group(tmp_path):
    path, target = _target(tmp_path)
    _plan, added = _add(target, _copy(tmp_path, "novel_plain", "source"))
    assert len(added.scopes) == 1 and added.group_id is None
    assert subproject_store.groups(target) == []


def test_leaving_the_main_out_gives_its_plot_to_the_first_that_shared_it(tmp_path):
    path, target = _target(tmp_path)
    src = _rich_source(tmp_path)
    source = _load(src)
    _plan, added = _add(target, src, keep=[False, True, True])
    first, second = added.scopes
    assert plots.state(target, first) == plots.OWN
    assert [e.title for e in plots.plot_of(target, first).freytag_pyramid.events] == \
        [e.title for e in source.story_planning.freytag_pyramid.events]
    assert plot_links.links(target, second) == [{"from": first, "all": True}]


# ── Older versions and the safety check ────────────────────────────────

def test_a_project_saved_after_an_add_opens_in_the_code_from_before_phase_j(tmp_path):
    made = json.loads((BEFORE / "made.json").read_text())
    old = tmp_path / "old"
    old.mkdir()
    try:
        archive = subprocess.run(["git", "-C", str(ROOT), "archive", made["commit"], "src"],
                                 capture_output=True, check=True).stdout
    except Exception as e:                      # no git here: nothing to compare with
        pytest.skip(f"git archive not available: {e}")
    subprocess.run(["tar", "-x", "-C", str(old)], input=archive, check=True)
    path, target = _target(tmp_path)
    _plan, added = _add(target, _rich_source(tmp_path))
    want = [[sp.name, [c.content for c in sp.manuscript.chapters]] for sp in target.subprojects]
    code = ("import sys, json; sys.path.insert(0, sys.argv[1]);"
            "from src.models.project import WriterProject;"
            "p = WriterProject.load_project(sys.argv[2]);"
            "print(json.dumps([[sp.name, [c.content for c in sp.manuscript.chapters]] "
            "for sp in p.subprojects]))")
    run = subprocess.run([sys.executable, "-c", code, str(old), str(path)],
                         capture_output=True, text=True, cwd=str(tmp_path),
                         env={**os.environ, "PYTHONPATH": ""})
    assert run.returncode == 0, run.stderr
    got = json.loads(run.stdout.strip().splitlines()[-1])
    assert got == want
    assert all(all(text for text in texts) for _name, texts in got[2:])


def test_the_safety_check_passes_before_and_after_an_add(tmp_path, capsys):
    sys.path.insert(0, str(ROOT / "scripts"))
    import check_project_safety as cps
    path, target = _target(tmp_path)
    assert cps.check(path)
    _add(target, _rich_source(tmp_path))
    assert cps.check(path)
    out = capsys.readouterr().out
    assert "1 project(s) added" in out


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
    from src.ui import screen_groups as sg
    from src.ui.main_window import MainWindow
    look = (app.styleSheet(), app.font(), app.palette(), QToolTip.palette())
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
    app.setStyleSheet(look[0])
    app.setFont(look[1])
    app.setPalette(look[2])
    QToolTip.setPalette(look[3])


def _open(app, win, path):
    win.current_project = WriterProject.load_project(str(path))
    win._load_project_into_ui()
    from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
    app.processEvents()
    return win.current_project


def _title_menu(win):
    from src.ui import project_title
    card = win.manuscript_editor.left_panel.findChild(project_title.ProjectTitle)  # the list (E.2)
    assert card is win.manuscript_editor.chapters_head and win.isAncestorOf(card)
    return card.context_menu()


def test_cancel_in_the_window_changes_nothing(app, main_window, tmp_path, monkeypatch):
    from src.ui import project_add_ui as ui
    path = _copy(tmp_path, "hybrid", "target")
    p = _open(app, main_window, path)
    before = _snapshot(path.parent)
    monkeypatch.setattr(ui, "run_dialog", lambda dlg: False)
    assert ui.start(main_window.manuscript_editor, str(_rich_source(tmp_path))) is None
    assert _snapshot(path.parent) == before
    assert len(p.subprojects) == 2


def test_add_opens_the_first_and_undo_is_offered_until_the_save(app, main_window, tmp_path,
                                                                monkeypatch):
    from src.ui import project_add_ui as ui
    me = main_window.manuscript_editor
    path = _copy(tmp_path, "hybrid", "target")
    p = _open(app, main_window, path)
    menu, actions = _title_menu(main_window)
    assert ui.TITLE_ENTRY in [a.text() for a in menu.actions()]
    file_entries = [a.text() for a in main_window.menuBar().actions()[0].menu().actions()]
    assert ui.FILE_ENTRY in file_entries
    monkeypatch.setattr(ui, "run_dialog", lambda dlg: True)
    added = ui.start(me, str(_rich_source(tmp_path)))
    app.processEvents()
    assert added is not None and p.active_subproject_id == added.scopes[0]
    msg = main_window.statusBar().currentMessage()
    assert msg == "Added “Harbour Light” as 3 subprojects"
    menu, actions = _title_menu(main_window)
    undo = [a for a in menu.actions() if a.text() == "Undo adding “Harbour Light”"]
    assert undo and ui.undo_available(me)
    actions[undo[0]]()
    app.processEvents()
    assert [sp.name for sp in p.subprojects] == ["The Fall", "Night Shift: the series"]
    assert main_window.statusBar().currentMessage() == "“Harbour Light” was taken away again."
    assert not (path.parent / "subprojects" / added.scopes[0]).exists()
    # again, then a save: Undo is no longer offered
    added = ui.start(me, str(tmp_path / "source" / "Harbour Light.writerproj"))
    assert added is not None and ui.undo_available(me)
    main_window._save_to_path(str(path))
    assert not ui.undo_available(me)
    menu, _actions = _title_menu(main_window)
    assert not [a for a in menu.actions() if a.text().startswith("Undo adding")]


def test_undo_in_the_window_after_a_change_keeps_it(app, main_window, tmp_path, monkeypatch):
    from src.ui import project_add_ui as ui
    me = main_window.manuscript_editor
    path = _copy(tmp_path, "hybrid", "target")
    p = _open(app, main_window, path)
    monkeypatch.setattr(ui, "run_dialog", lambda dlg: True)
    added = ui.start(me, str(_rich_source(tmp_path)))
    p.get_subproject(added.scopes[2]).manuscript.chapters[0].content += " Written since."
    assert not ui.run_undo(me)
    app.processEvents()
    assert main_window.statusBar().currentMessage().startswith("“Harbour Light” was kept")
    assert len(p.subprojects) == 5


def test_adding_again_asks_first(app, main_window, tmp_path, monkeypatch):
    from src.ui import project_add_ui as ui
    me = main_window.manuscript_editor
    path = _copy(tmp_path, "hybrid", "target")
    p = _open(app, main_window, path)
    src = _copy(tmp_path, "novel_plain", "source")
    monkeypatch.setattr(ui, "run_dialog", lambda dlg: True)
    asked = []
    monkeypatch.setattr(ui, "ask_again", lambda parent, text: asked.append(text) or False)
    assert ui.start(me, str(src)) is not None and not asked
    assert ui.start(me, str(src)) is None
    assert re.match(r"Harbour Light was added on \d+ \w+\. Add it again as new subprojects\?$",
                    asked[0])
    assert len(p.subprojects) == 3


def test_an_unsaved_project_is_told_to_save_first(app, main_window, tmp_path, monkeypatch):
    from src.ui import project_add_ui as ui
    main_window.current_project = WriterProject(name="Unsaved")
    main_window._load_project_into_ui()
    from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
    told = []
    monkeypatch.setattr(ui, "tell", lambda parent, text: told.append(text))
    monkeypatch.setattr(ui, "pick_file", lambda parent: pytest.fail("no file is asked for"))
    assert ui.start(main_window.manuscript_editor) is None
    assert told == [ui.UNSAVED]
    menu, _actions = _title_menu(main_window)
    entry = next(a for a in menu.actions() if a.text() == ui.TITLE_ENTRY)
    assert not entry.isEnabled()


def test_a_podcast_added_is_a_podcast_and_its_screens_follow(app, main_window, tmp_path,
                                                            monkeypatch):
    from src.ui import project_add_ui as ui
    path = _copy(tmp_path, "novel_plain", "target")
    p = _open(app, main_window, path)
    monkeypatch.setattr(ui, "run_dialog", lambda dlg: True)
    added = ui.start(main_window.manuscript_editor, str(_copy(tmp_path, "podcast", "source")))
    app.processEvents()
    assert p.active_subproject_id == added.scopes[0]
    assert pk.kind_of(p) == "podcast"
    head = main_window.manuscript_editor.chapters_head
    assert re.search(r"\bmin\b", head.size.text())
    assert main_window.grader_widget.manuscript_combo.currentData() == added.scopes[0]


def test_the_preview_fits_small_screens_scrolls_and_says_what_is_not_brought(app, monkeypatch,
                                                                             tmp_path):
    from PyQt6.QtWidgets import QApplication
    from src.ui import project_add_ui as ui, theme
    path, target = _target(tmp_path)
    src = _rich_source(tmp_path)
    for nocturne in (False, True):
        monkeypatch.setattr(theme, "is_nocturne", lambda n=nocturne: n)
        for scale in (1.0, 1.5):
            source, scratch = pa.read(src, target)
            plan = pa.plan(source, target, scratch)
            dlg = ui.PreviewDialog(None, plan)
            dlg.resize(min(dlg.width(), int(1024 / scale)), min(dlg.height(), int(600 / scale)))
            dlg.show()
            QApplication.processEvents()
            assert dlg.width() <= int(1024 / scale) and dlg.height() <= int(600 / scale)
            assert dlg.add_btn.isVisible() and dlg.add_btn.geometry().bottom() <= dlg.height()
            assert dlg.area.verticalScrollBar().maximum() > 0           # the list scrolls
            assert "under a new group “Harbour Light”" in dlg.about.text()
            texts = " ".join(w.text() for w in dlg.findChildren(type(dlg.about)))
            for line in pa.NOT_BROUGHT + (pa.people_and_world_line(plan),):   # J.13
                assert line in texts
            assert "1. The Pier" in texts and "2 saved drafts" in texts and "outline" in texts
            assert "brings in the whole of “Harbour Light”'s plot" in texts
            dlg.ticks[1].setChecked(False)
            dlg.ticks[2].setChecked(False)
            assert "under a new group" not in dlg.about.text() and dlg.add_btn.isEnabled()
            dlg.ticks[0].setChecked(False)
            assert not dlg.add_btn.isEnabled() and dlg.problem.text()
            dlg.ticks[0].setChecked(True)
            dlg.names[0].setText("The Fall")                           # a name it has
            assert not dlg.add_btn.isEnabled() and "already" in dlg.problem.text()
            dlg.close()
            dlg.deleteLater()
            pa.discard(scratch)
