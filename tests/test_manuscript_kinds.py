"""G.1: a kind for each manuscript (decision 19).

The project's kind stays and is what a manuscript uses until it is given
one of its own (``project_kind.set_manuscript_kind``), kept in
``<project>.kind.json`` under ``"manuscript_kinds"``. One lookup answers
for everything: ``kind_of(project)`` is the open manuscript's kind.
"""

import json
import os
import re
import sys
import threading
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.models import project_kind as pk
from src.models.project import Chapter, Manuscript, WriterProject

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
SCRIPT = ("## Cold open\nHOST: Nobody saw the truck leave the pier that night.\n"
          "[B-ROLL: the pier at night]\nHOST: The call log tells a different story.\n")


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import companion_panel
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)
    pk.set_current(None)
    yield
    pk.set_current(None)
    pk.forget()


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="novel", season=False):
    """A saved project: main manuscript of two chapters and "The Fall"."""
    p = WriterProject(name="Night Shift", manuscript=Manuscript(title="Night Shift"))
    p.project_path = str(tmp_path / "Night Shift.writerproj")
    p.manuscript.chapters = [Chapter(id=f"c{n}", number=n, title=f"Cold Case {n}",
                                     content="Nobody saw the truck leave the pier.\n")
                             for n in (1, 2)]
    sp = p.create_subproject("The Fall")
    sp.manuscript.chapters = [Chapter(id="f1", number=1, title="Low Tide", content=SCRIPT)]
    p._normalize_manuscript_roots()
    pk.set_kind(p, kind)
    p.save_project(p.project_path)
    if season:
        assert pk.set_manuscript_kind(p, sp.id, "podcast")
    return p


def _kind_json(p):
    path = pk.kind_path(p)
    return json.loads(path.read_text()) if path.exists() else None


def _stamped(d):
    """A saved file without its save-time stamps (every save writes those)."""
    if isinstance(d, dict):
        return {k: _stamped(v) for k, v in d.items()
                if not any(w in k for w in ("updated", "modified", "saved"))}
    if isinstance(d, list):
        return [_stamped(v) for v in d]
    return d


def _files(folder):
    out = {}
    for f in sorted(Path(folder).rglob("*")):
        if f.is_file() and not f.name.startswith("backup_"):     # each save keeps one
            try:
                out[str(f.relative_to(folder))] = _stamped(json.loads(f.read_text()))
            except Exception:
                out[str(f.relative_to(folder))] = f.read_bytes()
    return out


# ── Nothing changes without a manuscript kind ──────────────────────────

@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_a_project_with_no_manuscript_kinds_is_as_before(tmp_path, kind):
    p = _project(tmp_path, kind)
    WriterProject.load_project(p.project_path).save_project(p.project_path)   # word counts
    p = WriterProject.load_project(p.project_path)
    before = _files(tmp_path)
    for scope in (None, p.subprojects[0].id):
        p.activate_subproject(scope)
        assert pk.kind_of(p) == kind == pk.kind_of(p, scope) == pk.kind_of(p, pk.PROJECT)
        assert pk.own_kind(p) is None and pk.apart(p) is None
        assert pk.say(p, "Next chapter") == pk.say(p, "Next chapter")
    assert not pk.mixed(p) and pk.manuscript_kinds(p) == {}
    p.activate_subproject(None)
    p.save_project(p.project_path)
    again = WriterProject.load_project(p.project_path)
    again.save_project(p.project_path)
    assert _files(tmp_path) == before                      # nothing new written
    assert _kind_json(p) is None


def test_a_novel_is_unchanged_on_every_screen_word(tmp_path):
    p = _project(tmp_path)
    for text in ("Next chapter", "Critique this novella", "Main Manuscript", "the book"):
        assert pk.say(p, text) == text
    assert pk.unchanged(p) and pk.title_name(p) == "Night Shift"


def test_an_unsaved_project_cannot_keep_a_manuscript_kind(tmp_path):
    p = WriterProject(name="Loose", manuscript=Manuscript(title="Loose"))
    assert not pk.can_have_own(p)
    assert pk.set_manuscript_kind(p, None, "podcast") is False
    assert pk.kind_of(p) == pk.NOVEL


# ── A Novel project with a podcast season ──────────────────────────────

def test_each_manuscript_has_its_own_kind(tmp_path):
    p = _project(tmp_path, season=True)
    sid = p.subprojects[0].id
    assert _kind_json(p)["manuscript_kinds"] == {sid: "podcast"}
    assert pk.kind_of(p) == pk.NOVEL and pk.say(p, "Next chapter") == "Next chapter"
    p.activate_subproject(sid)
    assert pk.kind_of(p) == "podcast" and pk.kind_of(p, pk.PROJECT) == pk.NOVEL
    assert pk.say(p, "Next chapter") == "Next episode"
    assert pk.apart(p) == "podcast" and pk.mixed(p)
    assert pk.title_name(p) == "Night Shift"               # the project's, whatever is open
    from src.data import runtime, script_marks
    assert runtime.timed(p) and script_marks.applies(p)
    p.activate_subproject(None)
    assert not runtime.timed(p) and pk.kind_of(p, sid) == "podcast"
    with pk.as_manuscript(p, sid):                         # a row of the tree, a part
        assert pk.kind_of(p) == "podcast" and runtime.timed(p)
        with pk.as_manuscript(p, pk.PROJECT):
            assert pk.kind_of(p) == pk.NOVEL
    assert pk.kind_of(p) == pk.NOVEL


def test_the_main_manuscript_can_have_a_kind_and_same_as_the_project_removes_it(tmp_path):
    p = _project(tmp_path, "journalism")
    assert pk.set_manuscript_kind(p, None, "video_series")
    assert _kind_json(p)["manuscript_kinds"] == {"main": "video_series"}
    assert pk.kind_of(p) == "video_series" and not pk.true_story(p)
    assert pk.set_manuscript_kind(p, None, "journalism")     # the project's kind: removed
    assert "manuscript_kinds" not in _kind_json(p)
    assert pk.set_manuscript_kind(p, None, "editorial_series")
    assert pk.true_story(p)                                  # always true, though not ticked
    assert pk.set_manuscript_kind(p, None, None)
    assert "manuscript_kinds" not in _kind_json(p) and pk.kind_of(p) == "journalism"
    with pytest.raises(ValueError):
        pk.set_manuscript_kind(p, None, "opera")


def test_the_kind_survives_save_reopen_rename_and_a_move(tmp_path):
    p = _project(tmp_path, season=True)
    sid = p.subprojects[0].id
    p.rename_subproject(sid, "Season One")
    p.save_project(p.project_path)
    pk.forget()
    again = WriterProject.load_project(p.project_path)
    assert pk.kind_of(again, sid) == "podcast" and pk.kind_of(again) == pk.NOVEL
    from src.data import chapter_move
    chapter_move.move_chapters(again, [(None, "c2")], sid, project_file=again.project_path)
    assert pk.kind_of(again, sid) == "podcast"               # its chapters move, its kind stays


def test_an_older_apps_entries_and_unknown_kinds_are_kept(tmp_path):
    p = _project(tmp_path)
    sid = p.subprojects[0].id
    path = pk.kind_path(p)
    path.write_text(json.dumps({"format_version": 1, "pace": 170, "later_key": {"x": 1},
                                "manuscript_kinds": {"main": "opera", "gone-id": "podcast"}}))
    pk.forget()
    assert pk.kind_of(p) == pk.NOVEL and pk.own_kind(p) == "opera"   # read as the project's
    assert pk.manuscript_kinds(p) == {}
    assert pk.set_manuscript_kind(p, sid, "podcast")
    data = _kind_json(p)
    assert data["later_key"] == {"x": 1} and data["pace"] == 170
    assert data["manuscript_kinds"] == {"main": "opera", "gone-id": "podcast", sid: "podcast"}
    assert pk.set_manuscript_kind(p, sid, None)
    assert _kind_json(p)["manuscript_kinds"] == {"main": "opera", "gone-id": "podcast"}
    path.write_text(json.dumps({"format_version": 1, "manuscript_kinds": ["newer"]}))
    pk.forget()
    assert pk.kind_of(p) == pk.NOVEL
    assert pk.set_manuscript_kind(p, sid, "podcast") is False          # not ours to overwrite
    assert _kind_json(p)["manuscript_kinds"] == ["newer"]


def test_undo_of_a_move_that_made_a_novella_keeps_one_given_a_kind_since(tmp_path):
    from src.data import novella_content
    p = _project(tmp_path)
    sp = p.subprojects[0]
    made = novella_content.snapshot(sp)
    assert "a kind of its own" not in novella_content.holds(p, sp.id, None, made)
    pk.set_manuscript_kind(p, sp.id, "podcast")
    assert "a kind of its own" in novella_content.holds(p, sp.id, None, made)
    made["own_kind"] = "podcast"                           # given when it was made
    assert "a kind of its own" not in novella_content.holds(p, sp.id, None, made)


def test_work_in_a_background_thread_uses_its_manuscripts_kind(tmp_path):
    p = _project(tmp_path, season=True)
    sid = p.subprojects[0].id
    seen = {}

    @pk.in_manuscript(lambda project, scope=None: scope)
    def work(project, scope=None):
        seen[scope] = pk.kind_of(project)

    t = threading.Thread(target=lambda: (work(p, sid), work(p, None)))
    t.start()
    t.join()
    assert seen == {sid: "podcast", None: pk.NOVEL}
    from src.data import kind_checks
    from src.ai import readiness as rd
    ch = p.subprojects[0].manuscript.chapters[0]
    assert rd._kind_scope(p, ch) == sid
    with pk.as_manuscript(p, sid):
        assert kind_checks.fingerprint(p) == "kind=podcast"
    assert kind_checks.fingerprint(p) == ""                  # the novel's keys unchanged


def test_check_switches_of_a_season_are_kept_for_its_kind(tmp_path):
    from src.data import check_switches, companion_state, kind_checks
    p = _project(tmp_path, season=True)
    sid = p.subprojects[0].id
    kinds, on = check_switches.resolve(p)
    p.activate_subproject(sid)
    pod_kinds, _ = check_switches.resolve(p)
    assert pod_kinds != kinds                                # the podcast's ear checks
    check_switches.remember(p, pod_kinds - {"breath"}, on)
    kind_checks.set_on(p, "dialogue_fit", False)
    entry = companion_state.load(p)["checks"]
    assert "style_kinds" not in entry and "readiness_off" not in entry
    assert set(entry["kinds"]["podcast"]["style_kinds"]) == pod_kinds - {"breath"}
    assert entry["kinds"]["podcast"]["readiness_off"] == sorted(
        pk.starts_off("podcast") | {"dialogue_fit"})
    p.activate_subproject(None)
    assert check_switches.resolve(p)[0] == kinds and kind_checks.readiness_off(p) == set()
    p.activate_subproject(sid)
    kind_checks.reset(p)
    assert "readiness_off" not in companion_state.load(p)["checks"]["kinds"]["podcast"]


def test_the_projects_length_line_counts_the_open_kinds_manuscripts(tmp_path):
    from src.data import runtime
    p = _project(tmp_path, season=True)
    p.activate_subproject(p.subprojects[0].id)
    line = runtime.project_line(p)
    assert "1 episode" in line and "Night Shift" not in line


def test_a_compilation_heads_each_part_in_its_own_words(tmp_path):
    from src.export import compilation
    p = _project(tmp_path, season=True)
    sid = p.subprojects[0].id
    for ms in (p.manuscript, p.subprojects[0].manuscript):
        for ch in ms.chapters:
            ch.title = ""
    comp = compilation.build(p, [None, sid], "All", "Collection")
    heads = [getattr(c, "title", "") for c in comp.chapters if not compilation.is_part(c)]
    assert heads == ["Chapter 1", "Chapter 2", "Episode 1"]


def test_only_project_kind_reads_the_stored_key():
    key = re.compile(r"""["']manuscript_kinds["']|MANUSCRIPT_KINDS_KEY""")
    found = []
    for folder in ("src", "scripts"):
        for f in (ROOT / folder).rglob("*.py"):
            if f.name == "project_kind.py":
                continue
            if key.search(f.read_text(encoding="utf-8", errors="ignore")):
                found.append(str(f.relative_to(ROOT)))
    assert found == []


def test_the_safety_check_reports_manuscript_kinds(tmp_path):
    import check_project_safety as cps
    p = _project(tmp_path, season=True)
    lines, problems = cps.check_side_files(p, {}, {}, tmp_path)
    assert problems == []
    assert "manuscript kinds: 1 novella Podcast" in lines
    assert "kind.json: manuscript_kinds (1)" in lines


def test_the_hybrid_sample(tmp_path):
    import kind_samples
    p = kind_samples.build_hybrid(tmp_path / "hybrid")
    assert sorted(pk.manuscript_kinds(p).values()) == ["podcast", "video_series"]
    assert pk.kind_of(p) == pk.NOVEL


# ── On screen ──────────────────────────────────────────────────────────

def _editor(app, p):
    from src.ui.manuscript_editor import ManuscriptEditor
    me = ManuscriptEditor()
    me.resize(1300, 800)
    me.set_project(p)
    me.load_manuscript(p.manuscript)
    me.open_chapter("c1")
    me.show()
    app.processEvents()
    return me


def _close(app, me):
    from PyQt6.QtCore import QEvent
    from src.ui import background
    me.close()
    me.deleteLater()
    background.wait_all(10000)
    app.processEvents()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


def _tips(tree):
    return [tree.topLevelItem(i).toolTip(0) for i in range(tree.topLevelItemCount())]


def test_the_tree_shows_each_manuscripts_words_and_switching_keeps_them(app, tmp_path):
    p = _project(tmp_path, season=True)
    sid = p.subprojects[0].id
    pk.set_current(p)
    me = _editor(app, p)
    tree = me.manuscript_tree
    tree.rebuild()
    tips = _tips(tree)
    assert tips[0].startswith("Main manuscript — 2 chapter(s)")
    assert tips[1].startswith("Subproject — 1 episode(s)")  # J.2: was "Season"
    assert "Podcast: its own kind" in tips[1]
    before = [tree.topLevelItem(i).text(0) for i in range(tree.topLevelItemCount())]
    for _ in range(2):
        me.switch_subproject(sid)
        app.processEvents()
        assert pk.kind_of(p) == "podcast"
        me.switch_subproject(None)
        app.processEvents()
    tree.rebuild()
    assert _tips(tree) == tips
    assert [tree.topLevelItem(i).text(0) for i in range(tree.topLevelItemCount())] == before
    menu, _actions = tree.manuscript_menu(sid)
    texts = [a.text() for a in menu.actions() if not a.isSeparator()]
    # J.2 (11 Dec): "subproject" in the sidebar's menus for every kind (was "Critique this season")
    assert any("Critique this subproject" in t for t in texts)
    _close(app, me)


def test_kind_menu_sets_the_kind_and_undo_puts_it_back(app, tmp_path):
    from src.ui import manuscript_kind_ui as mku
    p = _project(tmp_path)
    sid = p.subprojects[0].id
    me = _editor(app, p)
    tree = me.manuscript_tree
    said = []
    tree.announce = lambda text, undo=True, undo_fn=None: said.append((text, undo_fn))
    menu, _ = tree.manuscript_menu(sid)
    sub = next(a.menu() for a in menu.actions() if a.text() == mku.KIND_MENU)
    entries = [a for a in sub.actions() if not a.isSeparator()]
    assert [a.text() for a in entries] == ["Same as the project (Novel)", "Novel", "Video series",
                                           "Podcast", "Editorial series", "Journalism"]
    assert entries[0].isChecked() and all(a.isEnabled() for a in entries)
    entries[3].trigger()
    assert pk.kind_of(p, sid) == "podcast"
    assert said[-1][0] == "“The Fall” is now a Podcast. Its text is unchanged."
    text_before = p.subprojects[0].manuscript.chapters[0].content
    said[-1][1]()                                          # Undo
    assert pk.kind_of(p, sid) == pk.NOVEL and "manuscript_kinds" not in (_kind_json(p) or {})
    assert p.subprojects[0].manuscript.chapters[0].content == text_before
    menu, _ = tree.manuscript_menu(sid)
    sub = next(a.menu() for a in menu.actions() if a.text() == mku.KIND_MENU)
    assert [a.text() for a in sub.actions() if a.isChecked()] == ["Same as the project (Novel)"]
    _close(app, me)


def test_the_open_manuscripts_kind_change_redraws_everything_once(app, tmp_path):
    from src.ui import manuscript_kind_ui as mku
    p = _project(tmp_path)
    me = _editor(app, p)
    calls = []
    me._kind_redraw = lambda: calls.append(pk.kind_of(p))
    me.manuscript_tree.announce = lambda *a, **k: None
    mku.choose(me.manuscript_tree, p.subprojects[0].id, "podcast")   # not the open one
    assert calls == []
    mku.choose(me.manuscript_tree, None, "video_series")             # the open one
    assert calls == ["video_series"]
    _close(app, me)


def test_switching_manuscripts_redraws_only_when_the_kind_differs(app, tmp_path):
    from src.ui import manuscript_kind_ui as mku
    from PyQt6.QtCore import QObject, pyqtSignal

    class Win(QObject):
        project_changed = pyqtSignal()

    class Profile(QObject):
        kind_changed = pyqtSignal()

        def set_project(self, project):
            pass

    p = _project(tmp_path, season=True)
    me = _editor(app, p)
    win = Win()
    win.current_project, win.manuscript_editor = p, me
    win.prose_profile_widget = Profile()
    fired = []
    win.prose_profile_widget.kind_changed.connect(lambda: fired.append(pk.kind_of(p)))
    mku.install(win)
    win.project_changed.emit()
    me.switch_subproject(p.subprojects[0].id)
    me.switch_subproject(None)
    assert fired == ["podcast", pk.NOVEL]
    q = p.create_subproject("Plain")                         # the project's kind: no redraw
    me.switch_subproject(q.id)
    assert fired == ["podcast", pk.NOVEL]
    _close(app, me)


def test_new_novella_offers_the_kind_beside_the_name(app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QDialog, QInputDialog
    from src.ui import manuscript_kind_ui as mku
    p = _project(tmp_path)
    p.manuscript.chapters = []                              # no "move existing chapters?" box
    me = _editor(app, p)
    box = mku.NameAndKind(me, "New Novella", "Name it.", "Novella 2", p)
    assert box.kind() == pk.NOVEL and box.kind_combo.count() == 5
    assert box.kind_combo.isVisibleTo(box)

    def exec_(dlg):
        dlg.name_edit.setText("Tide")
        dlg.kind_combo.setCurrentIndex(dlg.kind_combo.findData("podcast"))
        return QDialog.DialogCode.Accepted
    monkeypatch.setattr(mku.NameAndKind, "exec", exec_)
    monkeypatch.setattr(QInputDialog, "getMultiLineText", staticmethod(lambda *a, **k: ("", True)))
    me._create_subproject()
    sp = next(s for s in p.subprojects if s.name == "Tide")
    assert pk.kind_of(p, sp.id) == "podcast" and sp.kind == "novella"
    assert p.active_subproject_id == sp.id and pk.kind_of(p) == "podcast"
    _close(app, me)


def test_the_prose_profiles_kind_row_is_the_projects_and_names_the_open_ones(app, tmp_path):
    from src.ui.project_kind_row import KindRow
    p = _project(tmp_path, season=True)
    row = KindRow()
    row.set_project(p)
    assert row.kind_combo.currentData() == pk.NOVEL and not row.own_line.isVisibleTo(row)
    assert row.words_head.text() == "Words"
    p.activate_subproject(p.subprojects[0].id)
    row.set_project(p)
    assert row.kind_combo.currentData() == pk.NOVEL
    assert "“The Fall”, open in Write, is a Podcast" in row.own_line.text()
    assert row.words_head.text() == "Words (Podcast)"
    assert row.words_label.text().startswith("Episode")
    row.kind_combo.setCurrentIndex(row.kind_combo.findData("journalism"))   # the project's
    assert pk.kind_of(p, pk.PROJECT) == "journalism" and pk.kind_of(p) == "podcast"
    row.undo()
    assert pk.kind_of(p, pk.PROJECT) == pk.NOVEL
    row.deleteLater()
