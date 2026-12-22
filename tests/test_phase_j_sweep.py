"""J.14: the sweep of phase J (subprojects.md; the brief 245-J.14).

Copies of the four projects saved by the code from before phase J
(tests/fixtures/before_phase_j) in scratch folders; invented text only;
no model runs. Each window test puts the app's look back after it."""

from __future__ import annotations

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
sys.path.insert(0, str(Path(__file__).resolve().parent))

import folder_compare as fc  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import WriterProject  # noqa: E402

LEGACY = {"mythology": "The tide-god sleeps under the breakwater.",
          "history": "The village was founded in the year of the long ice.",
          "power_hierarchy": "The harbourmaster answers to the guild.",
          "mythology_elements": {"Tide-god": "Sleeps under the breakwater."},
          "custom_sections": {"Bell lore": "The bell rings once for a drowning."}}
STAR = {"id": "loose-star", "name": "Old Lamp", "star_type": "yellow_dwarf",
        "description": "A star with no system yet."}


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)
    yield
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)


def _copy(tmp_path, name):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _unstamped(path):
    data = re.sub(rb',\n  "updated_at": "[^"]*"\n}\s*$', b"\n}", Path(path).read_bytes())
    return re.sub(rb'"last_updated": "[^"]*"', b'"last_updated": ""', data)


def _with_older_world(path):
    """The project file with the older text sections and a loose star, as a
    project made by an older version of the app may hold them."""
    raw = json.loads(Path(path).read_text())
    raw["worldbuilding"].update(LEGACY)
    raw["worldbuilding"]["stars"] = [STAR]
    Path(path).write_text(json.dumps(raw, indent=2))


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


def _names(app, folder):
    """The files beside a project, once the window's background work is
    done. A safe write's temporary file (``.<name>.<random>.tmp``, swapped in
    a moment later) is not one of them: a readiness file written in the
    background can be half-way through its write as the folder is listed
    (found in B.10's run; B.11)."""
    from src.ui import background
    background.wait_all(10000)
    app.processEvents()
    return sorted(f.name for f in Path(folder).iterdir()
                  if not (f.name.startswith(".") and f.name.endswith(".tmp")))


def _open(app, win, path):
    win.current_project = WriterProject.load_project(str(path))
    win._load_project_into_ui()
    from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
    app.processEvents()
    return win.current_project


def test_the_older_world_sections_are_kept_through_a_save(app, main_window, tmp_path):
    """J.13 (d): the World screen shows none of the older text sections,
    the custom sections or a star outside a system. A save, an autosave or
    a refresh of the search gathers the screens; what World does not show
    is kept, in memory and on disk."""
    win = main_window
    path = _copy(tmp_path, "hybrid")
    _with_older_world(path)
    p = _open(app, win, path)
    win._collect_project_data()                       # what the search refresh and autosave do
    wb = p.worldbuilding
    for name, value in LEGACY.items():
        assert getattr(wb, name) == value, name
    assert [s.id for s in wb.stars] == ["loose-star"]
    win._save_to_path(str(path))
    raw = json.loads(path.read_text())["worldbuilding"]
    for name, value in LEGACY.items():
        assert raw[name] == value, name
    assert [s["id"] for s in raw["stars"]] == ["loose-star"]
    p = _open(app, win, path)                         # and again after reopening
    win._save_to_path(str(path))
    raw = json.loads(path.read_text())["worldbuilding"]
    assert raw["mythology"] == LEGACY["mythology"]
    assert raw["custom_sections"] == LEGACY["custom_sections"]


def test_a_novel_without_them_still_saves_byte_for_byte(app, main_window, tmp_path):
    win = main_window
    path = _copy(tmp_path, "novel_plain")
    _open(app, win, path)
    win._save_to_path(str(path))
    settled = _unstamped(path)
    side = _names(app, path.parent)
    _open(app, win, path)
    win._collect_project_data()
    win._save_to_path(str(path))
    assert _unstamped(path) == settled
    assert _names(app, path.parent) == side


# ── Step 1a: projects from before phase J, opened, looked at, saved ────

FALL, SERIES = "5f3b3a4d", "c4b37cdb"          # the hybrid sample's two subprojects


def _texts(p):
    """Every part's text of every subproject, by scope."""
    return {("main" if s is None else s): [c.content for c in ms.chapters]
            for s, ms in [(None, p.get_main_manuscript())]
            + [(sp.id, sp.manuscript) for sp in p.subprojects]}


def _first_plot(path):
    return json.loads(Path(path).read_text())["story_planning"]


@pytest.mark.parametrize("name", ["novel_plain", "novel_novellas", "podcast", "hybrid"])
def test_a_project_from_before_opens_looks_and_saves_as_it_did(app, main_window, tmp_path, name):
    from src.ui import screen_groups as sg
    win = main_window
    path = _copy(tmp_path, name)
    WriterProject.load_project(str(path)).save_project(str(path))   # settled: its own folder and
    raw = _unstamped(path)                                          # word counts, as any save does
    names = _names(app, path.parent)
    want_texts = _texts(WriterProject.load_project(str(path)))
    want_plot = _first_plot(path)
    p = _open(app, win, path)
    for screen in (win.worldbuilding_widget, win.characters_widget, win.grader_widget):
        sg.show(win, screen)                                       # look
        app.processEvents()
    win._save_to_path(str(path))
    if name == "novel_plain":
        # The window's first save fills the project summary and the Video
        # Studio's defaults, as it did before phase J; from then on, the same.
        raw = _unstamped(path)
    p = _open(app, win, path)                                      # reopen
    for screen in (win.worldbuilding_widget, win.characters_widget):
        sg.show(win, screen)
        app.processEvents()
    win._save_to_path(str(path))
    assert _texts(WriterProject.load_project(str(path))) == want_texts
    assert _first_plot(path) == want_plot
    assert not any(n.endswith((".plots.json", ".subprojects.json"))
                   for n in _names(app, path.parent))
    if name == "novel_plain":
        assert _unstamped(path) == raw
        # Only Revise ▸ Critique's readiness results (8.1b, written in the
        # background when it was looked at) may be new beside it.
        assert set(_names(app, path.parent)) - {"Harbour Light.readiness.json"} \
            == set(names)


def _old_code(tmp_path):
    made = json.loads((BEFORE / "made.json").read_text())
    old = tmp_path / "old"
    old.mkdir()
    try:
        archive = subprocess.run(["git", "-C", str(ROOT), "archive", made["commit"], "src"],
                                 capture_output=True, check=True).stdout
    except Exception as e:                      # no git here: nothing to compare with
        pytest.skip(f"git archive not available: {e}")
    subprocess.run(["tar", "-x", "-C", str(old)], input=archive, check=True)
    return old


def _in_old_code(old, tmp_path, code, *args):
    run = subprocess.run([sys.executable, "-c", "import sys, json; sys.path.insert(0, sys.argv[1]);"
                          "from src.models.project import WriterProject;" + code,
                          str(old), *map(str, args)],
                         capture_output=True, text=True, cwd=str(tmp_path),
                         env={**os.environ, "PYTHONPATH": ""})
    assert run.returncode == 0, run.stderr[-2000:]
    return run.stdout


def test_a_novel_saved_now_is_byte_for_byte_what_the_older_code_saves(tmp_path):
    """The same project opened and saved once by the code from before phase
    J and once by this code: the same bytes (but for the folder it is in and
    the save's time stamp), and no file beside it."""
    old = _old_code(tmp_path)
    for name in ("novel_plain", "novel_novellas"):
        then = _copy(tmp_path / "then", name)
        now = _copy(tmp_path / "now", name)
        _in_old_code(old, tmp_path, "p = WriterProject.load_project(sys.argv[2]);"
                     "p.save_project(sys.argv[2])", then)
        WriterProject.load_project(str(now)).save_project(str(now))

        def files(folder):
            """Each file by its name, but a chapter backup by its text: it
            is named by the second of its save (``backup_YYYYMMDD_HHMMSS``),
            and the two saves can fall in different seconds (B.2)."""
            out = {}
            for q in sorted(folder.rglob("*")):
                if q.is_file():
                    key = re.sub(r"backup_\d{8}_\d{6}", "backup_<time>", str(q.relative_to(folder)))
                    out.setdefault(key, []).append(
                        _unstamped(q).replace(str(folder).encode(), b"<folder>"))
            return {k: sorted(v) for k, v in out.items()}
        assert files(now.parent) == files(then.parent), name


# ── Step 1b: a project using every phase J feature, in the older code ──

def _every_feature(tmp_path):
    """A copy of the hybrid sample with a group, a plot of its own linked to
    the first, a timeline connection, a Reads from tick and a project added
    (Harbour Light, with its two novellas), saved by this code."""
    from src.data import plot_links, project_add as pa, subproject_store as st
    from src.data import timeline_links as tl
    from src.ai import subproject_context as sc
    from src.models import subproject_plots as spp
    from src.models.worldbuilding_objects import HistoricalEvent
    path = _copy(tmp_path, "hybrid")
    p = WriterProject.load_project(str(path))
    p.worldbuilding.historical_events.append(
        HistoricalEvent(id="ev-flood", name="The flood", date="Year 12", description="The harbour floods."))
    p.save_project(str(path))
    st.put(p, FALL, st.new_group(p, "Night Shift"))
    spp.give_own(p, FALL)
    plot_links.link_all(p, FALL, "main")
    p.save_project(str(path))
    tl.connect(p, "ev-flood", FALL)
    sc.set_reads(p, SERIES, FALL, True)
    (tmp_path / "other").mkdir()
    src = _copy(tmp_path / "other", "novel_novellas")
    source, scratch = pa.read(src, p)
    plan = pa.plan(source, p, scratch)
    added = pa.apply(plan)
    pa.discard(scratch)
    return path, p, added


def test_a_project_using_every_phase_j_feature_opens_in_the_code_from_before(tmp_path):
    path, p, _added = _every_feature(tmp_path)
    data = json.loads((path.parent / "Night Shift.subprojects.json").read_text())
    assert {"groups", "plot_links", "timeline", "reads", "added"} <= set(data)
    assert (path.parent / "Night Shift.plots.json").exists()
    made = json.loads((BEFORE / "made.json").read_text())
    old = tmp_path / "old"
    old.mkdir()
    try:
        archive = subprocess.run(["git", "-C", str(ROOT), "archive", made["commit"], "src"],
                                 capture_output=True, check=True).stdout
    except Exception as e:                      # no git here: nothing to compare with
        pytest.skip(f"git archive not available: {e}")
    subprocess.run(["tar", "-x", "-C", str(old)], input=archive, check=True)
    p = WriterProject.load_project(str(path))
    want = {"texts": [[c.content for c in ms.chapters]
                      for ms in [p.get_main_manuscript()] + [sp.manuscript for sp in p.subprojects]],
            "plot": [e.title for e in _plots_first(p).freytag_pyramid.events]}
    code = ("import sys, json; sys.path.insert(0, sys.argv[1]);"
            "from src.models.project import WriterProject;"
            "p = WriterProject.load_project(sys.argv[2]);"
            "mss = [p.get_main_manuscript()] + [sp.manuscript for sp in p.subprojects];"
            "print(json.dumps({'texts': [[c.content for c in ms.chapters] for ms in mss],"
            " 'plot': [e.title for e in p.story_planning.freytag_pyramid.events]}))")
    run = subprocess.run([sys.executable, "-c", code, str(old), str(path)],
                         capture_output=True, text=True, cwd=str(tmp_path),
                         env={**os.environ, "PYTHONPATH": ""})
    assert run.returncode == 0, run.stderr[-2000:]
    got = json.loads(run.stdout.strip().splitlines()[-1])
    assert got == want
    assert len(got["texts"]) == 6 and all(all(t for t in texts) for texts in got["texts"])
    assert got["plot"]


def _plots_first(p):
    from src.models import subproject_plots as spp
    return spp.plot_of(p, None)


# ── Step 1c: every phase J action against a folder comparison ──────────

def _fresh(tmp_path, name="hybrid"):
    """A copy settled by one save (a save rewrites the recovery copies as
    it always has), then opened again."""
    path = _copy(tmp_path, name)
    WriterProject.load_project(str(path)).save_project(str(path))
    return path, WriterProject.load_project(str(path))


def _act_group(path, p):
    from src.data import subproject_store as st
    st.put(p, FALL, st.new_group(p, "Night Shift"))


def _act_give_own(path, p):
    from src.data import plot_links
    from src.models import subproject_plots as spp
    spp.give_own(p, FALL)
    plot_links.link_all(p, FALL, "main")           # Give links what it shared (J.7)
    p.save_project(str(path))


def _act_link(path, p):
    from src.data import plot_links
    from src.models import subproject_plots as spp
    spp.give_own(p, FALL)
    p.save_project(str(path))
    before = fc.snapshot(path.parent, unstamped=True)
    plot_links.link_items(p, FALL, "main", events=[
        e.id for e in spp.plot_of(p, None).freytag_pyramid.events][:1])
    return before


def _act_timeline(path, p):
    from src.data import timeline_links as tl
    tl.connect(p, "ev-flood", FALL)


def _act_reads(path, p):
    from src.ai import subproject_context as sc
    assert sc.set_reads(p, SERIES, FALL, True)


def _act_beside(path, p):
    """Beside reads; it writes nothing (J.9)."""
    from src.ui import beside_window as bw
    for key in ("main", FALL, SERIES):
        bw.plot_html(p, key)
        for ch in bw._manuscript(p, key).chapters:
            bw._file_text(p, ch)
            bw.plan_html(ch)


def _act_cancel_add(path, p):
    from src.data import project_add as pa
    src = _copy(path.parent.parent / "other", "novel_novellas")
    source, scratch = pa.read(src, p)
    pa.plan(source, p, scratch)
    pa.discard(scratch)


ACTIONS = {
    # action: (what it does, the files it may write)
    "a group": (_act_group, {"Night Shift.subprojects.json"}),
    "give a plot of its own": (_act_give_own, {"Night Shift.plots.json",
                                               "Night Shift.subprojects.json",
                                               f"subprojects/{FALL}/subproject.json"}),
    "link a plot event": (_act_link, {"Night Shift.subprojects.json"}),
    "connect to the timeline": (_act_timeline, {"Night Shift.subprojects.json"}),
    "Reads from": (_act_reads, {"Night Shift.subprojects.json"}),
    "Beside": (_act_beside, set()),
    "Cancel an add": (_act_cancel_add, set()),
}


@pytest.mark.parametrize("action", list(ACTIONS))
def test_each_action_writes_only_its_own_files(tmp_path, action):
    from src.models.worldbuilding_objects import HistoricalEvent
    path, p = _fresh(tmp_path)
    p.worldbuilding.historical_events.append(HistoricalEvent(id="ev-flood", name="The flood", date="Year 12"))
    p.save_project(str(path))
    (tmp_path / "other").mkdir()
    before = fc.snapshot(path.parent, unstamped=True)
    fn, allowed = ACTIONS[action]
    before = fn(path, p) or before
    d = fc.diff(before, fc.snapshot(path.parent, unstamped=True))
    assert not d.removed
    assert set(d.touched()) <= allowed, d
    if allowed:
        assert d.touched(), "the action stored nothing"


def _source_with_people(tmp_path):
    """An invented project with a character the hybrid has by name, one it
    has not, and a faction."""
    path = _copy(tmp_path / "other", "novel_novellas")
    raw = json.loads(path.read_text())
    raw["characters"] = [
        {"id": "w2", "name": "Walt Ober", "character_type": "supporting", "motivations": "The sea."},
        {"id": "m1", "name": "Mara Voss", "character_type": "protagonist"}]
    raw["worldbuilding"]["factions"] = [{"id": "f1", "name": "The Guild", "faction_type": "guild"}]
    path.write_text(json.dumps(raw, indent=2))
    return path


@pytest.mark.parametrize("people", [False, True])
def test_add_a_project_and_undo_against_both_folders(tmp_path, people):
    from src.data import project_add as pa
    path, p = _fresh(tmp_path)
    (tmp_path / "other").mkdir()
    src = _source_with_people(tmp_path) if people else _copy(tmp_path / "other", "novel_novellas")
    theirs = fc.snapshot(src.parent)
    before = fc.snapshot(path.parent)
    project_file = _unstamped(path)
    source, scratch = pa.read(src, p)
    plan = pa.plan(source, p, scratch)
    if people:
        assert plan.world and plan.world.entries
    added = pa.apply(plan)
    pa.discard(scratch)
    assert fc.snapshot(src.parent) == theirs                  # the other project never changes
    d = fc.diff(before, fc.snapshot(path.parent))
    assert not d.removed
    assert all(f.startswith("subprojects/") or f.startswith("Night Shift.")
               for f in d.touched()), d
    if people:
        assert {c.name for c in p.characters} >= {"Walt Ober", "Mara Voss"}
    done, _said = pa.undo(p, added)
    assert done
    assert fc.snapshot(src.parent) == theirs
    after = fc.snapshot(path.parent)
    rel = path.name
    assert {k: v for k, v in after.items() if k != rel} == \
        {k: v for k, v in before.items() if k != rel}
    assert _unstamped(path) == project_file


# ── Step 7: the safety check counts what phase J stores ────────────────

def test_the_safety_check_counts_links_connections_reads_and_adds(tmp_path, capsys):
    sys.path.insert(0, str(ROOT / "scripts"))
    import check_project_safety as cps
    path, p, _added = _every_feature(tmp_path)
    assert cps.check(path)
    out = capsys.readouterr().out
    line = next(l for l in out.splitlines() if "subprojects.json" in l)
    for want in ("group(s)", "plot link(s)", "timeline connection(s)",
                 "Reads from changed in 1 subproject(s)", "1 project(s) added"):
        assert want in line, line
    assert ", reads" not in line and "Night Shift" not in line.split(":", 1)[1]
    assert "plots.json: " in out


# ── Steps 1 (the style) and 5 (the words) ──────────────────────────────

J_UI = ("project_title", "subproject_words", "subproject_switch", "subproject_groups_ui",
        "subproject_plot_ui", "plot_links_ui", "timeline_links_ui", "beside_window",
        "reads_from_ui", "project_add_ui", "manuscript_kind_ui")


def test_every_phase_j_screen_module_is_under_the_colour_guard():
    """test_hand_colours walks every file under src/ui; each phase J module
    is there and none holds a colour written by hand."""
    hexes = re.compile(r"#[0-9a-fA-F]{6}\b|['\":\s]#[0-9a-fA-F]{3}\b")
    for name in J_UI:
        f = ROOT / "src" / "ui" / f"{name}.py"
        assert f.exists(), name
        assert not [l for l in f.read_text().splitlines()
                    if hexes.search(l) and not l.lstrip().startswith("#")], name


def test_the_texts_found_by_the_sweep_follow_the_kind(tmp_path):
    """Beside's list tooltip and the Turn main box's title said "chapters"
    and "Manuscript" in a podcast or a video series."""
    from src.ui import beside_window as bw, subproject_words as sw
    p = WriterProject.load_project(str(_copy(tmp_path, "hybrid")))
    assert "chapters" in bw._say(p, "main", sw.BESIDE_WHAT_TIP)
    assert "episodes" in bw._say(p, FALL, sw.BESIDE_WHAT_TIP)
    assert "videos" in bw._say(p, SERIES, sw.BESIDE_WHAT_TIP)
    text = (ROOT / "src" / "ui" / "manuscript_editor.py").read_text()
    assert "_ask_novella_name_and_description(sw.TURN_MAIN_TITLE)" not in text
    assert text.count("sw.say(sw.TURN_MAIN_TITLE, self.project)") == 2
    novel = WriterProject.load_project(str(_copy(tmp_path, "novel_plain")))
    assert sw.say(sw.TURN_MAIN_TITLE, novel) == sw.TURN_MAIN_TITLE     # a Novel's is as it was


def test_the_unused_chapters_head_is_gone_and_the_title_card_is_there():
    from src.ui import project_title, write_frame
    assert not hasattr(write_frame, "ChaptersHead")
    assert hasattr(project_title, "ProjectTitle")


def test_the_model_wait_line_lets_go_of_a_window_without_a_slot_on_it(app, capsys):
    """A.53 (e): no slot on the window's ``destroyed``; a wait after the
    window is gone is said on the console and the notifier let go."""
    from PyQt6 import sip
    from PyQt6.QtCore import QEvent
    from PyQt6.QtWidgets import QMainWindow
    from src.ai import device_lock
    from src.ui import model_wait_notice as mwn
    before = device_lock._notifier
    try:
        win = QMainWindow()
        # Counted before, not taken as 0: with a Python event filter on the
        # application (kind_words' filter, installed once a podcast or any
        # other kind is opened, as the podcast test above does), PyQt itself
        # puts one receiver on a new widget's ``destroyed`` (B.11).
        theirs = win.receivers(win.destroyed)
        mwn.install(win)
        assert device_lock._notifier is mwn._notify
        assert win.receivers(win.destroyed) == theirs
        win.deleteLater()
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
        assert sip.isdeleted(win)
        device_lock._say("waiting", {})
        assert device_lock._notifier is None and mwn._bridge is None
        assert "Waiting for it to finish" in capsys.readouterr().out
    finally:
        device_lock.set_notifier(before)
