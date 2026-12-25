"""E.11: the sweep of phase E (docs/publishing/simple_layout.md; the brief
294-E.11). "We still need all the features and views": every line of the
capability list by the way the design gives it, every control there was before
the phase, every test the phase changed, projects and settings from before,
the older code on this code's settings, and a new writer's first five minutes
by the words on screen. Invented text only; no model runs."""

from __future__ import annotations

import ast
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
for _folder in (ROOT / "tests", ROOT / "scripts"):
    if str(_folder) not in sys.path:
        sys.path.insert(0, str(_folder))

import folder_compare as fc  # noqa: E402
import layout_capabilities as lc  # noqa: E402
from test_layout_capabilities import BEFORE_J, LINES, app, main_window  # noqa: E402,F401
from src.ui import layout_words as words, manuscript_tree as mt, panel_tabs  # noqa: E402
from src.ui import screen_groups as sg  # noqa: E402

TABLE = {"layout/told", "layout/list_open", "layout/project_rows_open", "layout/panel_tab",
         "layout/status_open"}                                  # and preview/look/<kind>
MENUS = ("Review", "Insert", "Draft", "Tests")                   # the pages


def _settle(app, n=4):  # noqa: F811
    from src.ui import background
    for _ in range(n):
        app.processEvents()
    background.wait_all(10000)
    app.processEvents()


def _ce(win):
    return win.manuscript_editor.current_chapter_editor


@pytest.fixture
def win(main_window, tmp_path, app):  # noqa: F811
    lc.open_sample(main_window, tmp_path / "hybrid")
    _settle(app)
    return main_window


# ── 1. Every capability, by the way its line says ──────────────────────

def _paths(look):
    return [tuple(_bare(x) for x in e.path) for e in look.menus()]


def _bare(text):
    return lc._plain(text).rstrip(":…")


def _screen_row(win, look, project, name):
    rows = [r for r in look.rows("screen") if lc._plain(r.text(0)) == lc._plain(name)]
    mine = [r for r in rows if win.screen_rows.is_projects(r) == project]
    return mine[0] if mine else None


def _way(win, look, line):
    """None when the line's thing is where its ``after`` says, in the words on
    screen; else what is there instead."""
    after, find, ce = line["after"], line["find"], _ce(win)
    here = lc.reachable(win, line, look)
    if after == lc.NOT_DRAWN:
        return None if here == lc.HIDDEN else here
    if here not in (lc.IN_VIEW, lc.IN_A_MENU):
        return here
    start, _, name = after.partition(": ")
    if start.startswith("A row of the list, under the"):
        row = _screen_row(win, look, "project's card" in start, name)
        return None if row is not None else f"no row says {name}"
    if start.startswith("The open subproject's row"):
        return None if look.rows("chapter") and look.rows("manuscript") else "no part is listed"
    if start == "On the line above the page":        # LF.6: Checks and Read aloud
        said = name.split(" ▸ ")
        button = ce.write_ribbon.line.buttons[said[0]]
        if not button.isVisible() or lc._plain(button.text()) != lc._plain(said[0]):
            return f"{said[0]} is not on the line"
        want = tuple(_bare(x) for x in said)
        return None if len(want) == 1 or want in _paths(look) else f"not under {want}"
    if start == "Feedback ▸ More reports ▾":         # LF.6: what was Analyze and Tests
        more = ce.feedback_one_way.head.more_btn
        want = tuple(_bare(x) for x in ("More reports", *name.split(" ▸ ")))
        if lc._plain(more.text()) != "more reports" or not look.drawn(more):
            return "no More reports ▾"
        return None if name == "More reports" or any(p[:len(want)] == want for p in _paths(look)) \
            else f"not under {want}"
    if start.endswith("▾, above the page"):
        menu = start.split(" ▾")[0]
        button = ce.write_ribbon.line.buttons[menu]
        if not button.isVisible() or button.text() != f"{menu} ▾":
            return f"{menu} ▾ is not on the line"
        if find["what"] == "tab":
            return None
        want = (lc._plain(menu),) + tuple(_bare(x) for x in name.split(" ▸ "))
        # A part's choices (a test's name) can be deeper.
        return None if any(p[:len(want)] == want for p in _paths(look)) else f"not under {want}"
    if after == "On the one line of tools, always":
        line_of = ce.write_ribbon.line
        w = line_of if find["what"] == "tab" else lc.find_widget(win, find)
        return None if w.isVisible() and (w is line_of or line_of.isAncestorOf(w)) else "not on the line"
    if after.startswith("Right-click its row"):
        key = find["path"][1][4:]
        key = {"publishing": "publish", "video_studio": "studio"}.get(key, key)
        if key == "write":                           # its row is the open subproject's
            return None if look.rows("manuscript") else "no row"
        menu = win.screen_rows.menu(key)
        said = [lc.words(a.text()) for a in menu.actions() if not a.isSeparator()] if menu else []
        return None if set(line["entries"]) <= set(said) and look.rows("screen", key) else said
    if after in ("The side panel's Feedback tab, with the Companion inside it",
                 "Inside the side panel's Feedback tab"):
        page = lc._attr(ce if find["of"] == "panel" else win.chat_side.holder, find["key"])
        tabs = ce.right_panel if find["of"] == "panel" else win.chat_side.holder
        at = panel_tabs.page_of(tabs, page)
        return None if at is not None and panel_tabs.name_at(tabs, tabs.indexOf(at)) == "Feedback" \
            else "not in Feedback"
    if after == "The chat's More ▾":
        more = win.chat_widget.more_btn
        more.menu().aboutToShow.emit()
        if find["what"] == "action":                 # LF.8: Clear, which is New chat
            return None if not more.isHidden() and tuple(find["path"][1:]) in [
                p for p, _a in lc.entries(more.menu())] else "not in More ▾"
        want = lc._addr(lc.find_widget(win, find))
        return None if not more.isHidden() and want in [
            lc._addr(a.property("standsFor")) for _p, a in lc.entries(more.menu())] else "not in More ▾"
    if after.startswith("‹ List"):
        btn = win.manuscript_editor.sidebar_toggle_btn
        return None if btn.isVisible() and btn.text() == words.LIST_SHUT else btn.text()
    if after == "The list's tooltip":
        return None if find["name"] in lc.words(win.manuscript_editor.manuscript_tree.toolTip()) \
            else "not in the list's tooltip"
    if after.startswith("Set a daily target…"):
        foot = win.manuscript_editor.goal_foot
        return None if foot.isVisible() else "no foot"
    if after.startswith("The status line"):
        return None if ce.status_line.isVisible() else "no status line"
    if after in ("Where it is today", "Unchanged, inside Revise", "The side panel's tab of the same name"):
        return None                                  # in view or in a menu, as asked above
    return f"a way nobody reads: {after}"


def test_each_thing_is_reached_the_way_the_design_says(app, win):  # noqa: F811
    from src.models import project_kind as pk
    assert all(x["test"] for x in LINES), [x["id"] for x in LINES if not x["test"]]
    p, wrong, seen = win.current_project, [], 0
    for scope in [None] + [s.id for s in p.subprojects]:
        lc.open_part(win, scope)
        look = lc.Look(win)
        for line in LINES:
            if line["open"] == pk.kind_of(p, scope):
                seen += 1
                said = _way(win, look, line)
                if said is not None:
                    wrong.append(f"{line['id']} ({line['after']}): {said}")
    assert seen == len(LINES)
    assert not wrong, "\n".join(wrong)
    lc.open_part(win, None)


def test_each_line_s_own_test_is_one_that_runs():
    """No line rests on a test that is skipped or marked to fail."""
    for name in sorted({x["test"] for x in LINES}):
        file, _, function = name.partition("::")
        text = (ROOT / file).read_text(encoding="utf-8")
        head = text[:text.index(f"def {function}(")].rsplit("\n\n", 1)[-1]
        assert not re.search(r"mark\.(skip|xfail)", head), name


# ── 3. Every test the phase changed ────────────────────────────────────

CHANGED = json.loads((ROOT / "tests" / "data" / "phase_e_changed_tests.json").read_text(encoding="utf-8"))


def test_each_changed_test_is_there_and_proves_a_line():
    """From the Outcomes of E.2 to E.10, read again against the tests as they
    were before the phase (19 Dec). ``now`` is there, under its own name or the
    one it was given; ``line`` is the capability it proves, or ``proves`` says
    what it is about when that is no line of the list."""
    ids, names, seen = {x["id"] for x in LINES}, {}, set()
    for one in CHANGED["tests"]:
        key = (one["file"], one["was"])
        assert key not in seen, key
        seen.add(key)
        if one["file"] not in names:
            tree = ast.parse((ROOT / "tests" / one["file"]).read_text(encoding="utf-8"))
            names[one["file"]] = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
        assert one["now"] in names[one["file"]], key
        assert one["proves"], key
        assert one["line"] is None or one["line"] in ids, key
        assert one["piece"].startswith("E."), key


# ── 2 and 6. Every control there was, and no part twice ────────────────

BEFORE_E = json.loads(lc.WIDGETS.read_text(encoding="utf-8"))
MOVED = json.loads((ROOT / "tests" / "data" / "phase_e_moved.json").read_text(encoding="utf-8"))


def _all(recorded):
    out = {}
    for tree in (*recorded["screens"].values(), recorded["frame"]):
        for key, n in tree.items():
            # The grammar line says whether LanguageTool has been started, which
            # an earlier test in the same process may have done.
            key = re.sub(r"(\| Grammar:).*", r"\1", key)
            out[key] = out.get(key, 0) + n
    return out


def test_every_control_there_was_is_there(win):
    """By class, name and words, anywhere in the window: a control that moved
    is still one. What reads otherwise now is listed with its piece, and what
    it is now is there."""
    lc.record(win)                                               # as E.1 did: each part opened first
    now = lc.widgets(win)
    before, after = _all(BEFORE_E), _all(now)
    gone = {k for k in before if k not in after}
    assert gone == set(MOVED["reads otherwise"]), (sorted(gone - set(MOVED["reads otherwise"])),
                                                   sorted(set(MOVED["reads otherwise"]) - gone),
                                                   "new since", sorted(set(after) - set(before)))
    for key, (piece, is_now) in MOVED["reads otherwise"].items():
        assert piece.startswith(("E.", "S.", "LF.")), key
        assert is_now in after, (key, is_now)
    assert [x for x in BEFORE_E["menu bar"] if x not in now["menu bar"]] == []


def test_no_main_part_is_built_twice(win):
    assert lc.widgets(win)["built"] == BEFORE_E["built"]
    from PyQt6.QtWidgets import QWidget
    for module, name in (("preview_tab", "PreviewTab"), ("screen_rows", "ProjectRows"),
                         ("list_strip", "Strip"), ("write_line", "Line"),
                         ("quiet", "StatusLine")):                            # the phase's own
        found = [w for w in lc.found(win, QWidget) if type(w).__name__ == name
                 and type(w).__module__ == f"src.ui.{module}"]   # PC.12 has a Strip of its own
        assert len({lc._addr(w) for w in found}) == 1, name


# ── 7. What a later piece adds still shows ─────────────────────────────

def test_a_tab_a_tool_a_section_and_an_entry_added_later_show(app, win):  # noqa: F811
    from PyQt6.QtWidgets import QLabel, QToolButton, QWidget
    from src.ui import find_anything as fa
    ce = _ce(win)
    page = QWidget()
    win.tab_widget.addTab(page, "Later")                                   # phase Z adds none; J and B did
    for name in MENUS:
        btn = QToolButton()
        btn.setText(f"Later {name}")
        ce.write_ribbon.add(name, btn)
    panel = ce.companion.panel
    said = QLabel("Later words")
    panel._section(panel.views.pages[0].layout(), "Later section", "later").addWidget(said)
    ce.checks_btn.menu().addAction("Later check")
    win.menuBar().actions()[0].menu().addAction("Later file")
    _settle(app)
    look = lc.Look(win)
    row = next(r for r in look.rows("screen") if r.text(0) == "Later")
    win.screen_rows.open_item(row)
    _settle(app)
    assert page.isVisible()
    win.tab_widget.removeTab(win.tab_widget.indexOf(page))
    lc.open_part(win, None)
    paths = _paths(lc.Look(win))
    for name in MENUS:                               # LF.6: Review's and Tests' are in More reports ▾
        head = {"Review": "more reports", "Tests": "more reports"}.get(name, name.lower())
        assert (head, f"later {name.lower()}") in paths
    assert ("checks", "later check") in paths
    ce._show_right_panel(said)
    _settle(app)
    assert ce.feedback_widget.isAncestorOf(said) and not said.visibleRegion().isEmpty()
    found = {e.name for e in fa.gather(win)}
    assert {"Later Review", "Later check", "Later file"} <= found


# ── 4. Projects from before, after a look at everything ────────────────

def _unstamped(path):
    """All but the two times a save writes; the project's own stands anywhere
    at the top level (a podcast's kind is written after it)."""
    data = re.sub(rb'\n  "updated_at": "[^"]*"', b'\n  "updated_at": ""', path.read_bytes())
    return re.sub(rb'"last_updated": "[^"]*"', b'"last_updated": ""', data)


def _open(app, win, path):  # noqa: F811
    from src.models.project import WriterProject
    win.current_project = WriterProject.load_project(str(path))
    win._load_project_into_ui()
    _settle(app)
    if win.manuscript_editor.chapter_list.count():
        win.manuscript_editor.chapter_list.setCurrentRow(0)
    _settle(app)
    return win.current_project


def _use_the_frame(app, win):  # noqa: F811
    """Every row, every menu of the line, every tab of the panel, every look of
    the preview, the list shut and opened, the status line too."""
    from src.ui import list_strip, quiet
    me = win.manuscript_editor
    for key in [r.data(0, mt.SCOPE) for r in lc.Look(win).rows("screen")]:
        win.screen_rows.open(key)
        _settle(app, 2)
    sg.show(win, me)
    ce = _ce(win)
    if ce is None:
        return
    lc.Look(win).menus()                                         # each menu read, as it opens
    for name in panel_tabs.names():
        ce._show_right_panel(ce.planner_widget)
        assert panel_tabs.show(ce.right_panel, name)
        _settle(app, 2)
        if name == "Preview":
            tab = ce.preview_tab
            first = tab.chooser.currentIndex()
            for i in [*range(tab.chooser.count()), first]:
                tab.chooser.setCurrentIndex(i)
                tab.chooser.activated.emit(i)
                _settle(app, 2)
            assert tab.sheet.doc is not None
    for _ in range(2):
        list_strip.toggle(me)
        quiet.toggle(ce)
        _settle(app, 2)


@pytest.mark.parametrize("name", ["novel_plain", "novel_novellas", "podcast", "hybrid"])
def test_a_project_from_before_is_the_same_after_everything_is_used(app, main_window, tmp_path,  # noqa: F811
                                                                    name):
    """Settled by one opening and save, as the older sweeps do. Then all of the
    frame used in each subproject, saved: every file under the project's folder
    as it was, but for the save's two times and a dated backup's name."""
    win = main_window
    shutil.copytree(BEFORE_J / name, tmp_path / name)
    path = next((tmp_path / name).glob("*.writerproj"))
    _open(app, win, path)
    sg.show(win, win.grader_widget)                              # Revise writes what it read
    _settle(app)
    sg.show(win, win.manuscript_editor)
    for scope in [*[s.id for s in win.current_project.subprojects], None]:
        win.manuscript_editor.switch_subproject(scope)           # each counts its words when first opened,
        _settle(app)                                             # as before the phase
    win._save_to_path(str(path))
    _settle(app)

    def files():
        return {re.sub(r"backup_\d{8}_\d{6}", "backup_<time>", k): v
                for k, v in fc.snapshot(path.parent, unstamped=True).items()}
    raw, before = _unstamped(path), files()
    p = _open(app, win, path)
    for scope in [None, *[s.id for s in p.subprojects], None]:
        if (p.active_subproject_id or None) != scope:
            win.manuscript_editor.switch_subproject(scope)
            _settle(app)
            if win.manuscript_editor.chapter_list.count():
                win.manuscript_editor.chapter_list.setCurrentRow(0)
            _settle(app)
        _use_the_frame(app, win)
    win._save_to_path(str(path))
    _settle(app)
    assert _unstamped(path).decode().split("\n") == raw.decode().split("\n")
    made = fc.diff(before, files())
    assert made.removed == [] and _only_readings(made.added) and _only_readings(made.changed), made


def _only_readings(names):
    """What looking at Revise has always written beside a project (8.1b)."""
    return all(n.endswith((".readiness.json", "companion_state.json", "critique_history.json"))
               for n in names)


# ── 5. Settings, both ways ─────────────────────────────────────────────

def _values(file):
    from PyQt6.QtCore import QSettings
    s = QSettings(str(file), QSettings.Format.IniFormat)
    return {k: s.value(k) for k in s.allKeys()}


#: Written by a session before the phase too, when what they keep is used.
OLDER_KEYS = ("screen_groups/", "screen_windows/", "project_title/", "critique_window/",
              "video_studio/", "chat/", "main_window/", "write/")

OLD_CODE = r"""
import json, sys, tempfile
from pathlib import Path
raised = []
sys.excepthook = lambda *a: raised.append(repr(a[1]))
import layout_capabilities as lc
data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["lines"]
with lc.main_window() as win:
    lc.open_sample(win, Path(tempfile.mkdtemp()) / "hybrid")
    ce = win.manuscript_editor.current_chapter_editor
    ribbon, tabs, lines = ce.write_ribbon, win.tab_widget, win.screen_lines
    print("SAID " + json.dumps({
        "raised": raised,
        "ribbon": [ribbon.bar.tabText(i) for i in range(ribbon.bar.count())],
        "ribbon drawn": ribbon.bar.isVisible(), "in front": ribbon.bar.tabText(ribbon.bar.currentIndex()),
        "panel": [ce.right_panel.tabText(i) for i in range(ce.right_panel.count())],
        "tabs drawn": lines.bar.isVisible() and tabs.tabBar().isVisible(),
        "list": win.manuscript_editor.left_panel.isVisible(),
        "lost": [x["id"] for x, said in lc.check(win, data) if said not in ("in view", "in a menu")],
    }), flush=True)
import os
os._exit(0)
"""


def test_settings_from_before_and_the_older_code_on_ours(app, request, tmp_path):  # noqa: F811
    """The settings saved before the phase: a session that uses all of the
    frame leaves each as it was and adds only the design's own keys. Then the
    code of the branch's first commit opens the sample on them: nothing raises,
    and its tabs, ribbon and panel hold every line as E.1 found them."""
    from src.ui import ui_kit
    path = Path(ui_kit._settings().fileName())
    kept = path.read_bytes() if path.exists() else None
    path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(lc.SETTINGS, path)
    ui_kit._settings().sync()
    try:
        win = request.getfixturevalue("win")
        before = _values(lc.SETTINGS)
        was = win.screen_groups.groups["revise"].inner.currentIndex()
        _use_the_frame(app, win)
        win.screen_groups.groups["revise"].inner.setCurrentIndex(was)
        ui_kit._settings().sync()
        after = _values(path)
        assert {k: after.get(k) for k in before if k != "screen_groups/last/revise"} == \
            {k: v for k, v in before.items() if k != "screen_groups/last/revise"}
        new = set(after) - set(before)
        mine = {k for k in new if k in TABLE or k.startswith("preview/look/")}
        assert {"layout/list_open", "layout/panel_tab", "layout/status_open"} <= mine
        assert all(k.startswith(OLDER_KEYS) for k in new - mine), sorted(new - mine)
        shutil.copyfile(path, tmp_path / "ours.ini")
    finally:
        path.write_bytes(kept) if kept is not None else path.unlink(missing_ok=True)
        ui_kit._settings().sync()
    said = _in_the_older_code(tmp_path, tmp_path / "ours.ini")
    assert said["raised"] == []
    assert said["ribbon"] == ["Home", "Review", "Insert", "Draft", "Tests"] and said["ribbon drawn"]
    assert said["in front"] == "Review"                         # write/ribbon_tab, left in place
    assert [lc.words(t).replace(" •", "") for t in said["panel"]] == ["Planner", "Feedback",
                                                                      "Companion", "Chat"]
    assert said["tabs drawn"] and said["list"]
    assert said["lost"] == []


def _in_the_older_code(tmp_path, settings):
    """The commit the branch was made at, unpacked (it reads git and changes
    nothing), run by itself on ``settings``."""
    design = (ROOT / "docs" / "publishing" / "simple_layout.md").read_text(encoding="utf-8")
    commit = re.search(r"`from: ([0-9a-f]{40})`", design).group(1)
    old = tmp_path / "old code"
    old.mkdir()
    try:
        archive = subprocess.run(["git", "-C", str(ROOT), "archive", commit, "src", "scripts"],
                                 capture_output=True, check=True).stdout
    except Exception as e:                                      # no git here
        pytest.skip(f"git archive not available: {e}")
    subprocess.run(["tar", "-x", "-C", str(old)], input=archive, check=True)
    shutil.copyfile(ROOT / "scripts" / "layout_capabilities.py",  # E.1's; it was not committed yet
                    old / "scripts" / "layout_capabilities.py")
    home = tmp_path / "home"
    kept = home / "settings" / "WritingAid" / "WindowGeometry.ini"
    kept.parent.mkdir(parents=True)
    shutil.copyfile(settings, kept)
    then = tmp_path / "lines as E.1 found them.json"            # one word has changed since (E.13)
    # and LF.6 gave many another home: each says how it was found ("was")
    now = Path(lc.LINES).read_text(encoding="utf-8")
    assert now.count('"Kind ▸ Novella"') == 1
    data = json.loads(now.replace('"Kind ▸ Novella"', '"Kind ▸ Novel"'))
    later = ("Prose Profile of this chapter", "Mark a point of change here…")   # PC.3, PC.6
    data["lines"] = [{**x, **x.get("was", {})} for x in data["lines"]]
    data["lines"] = [dict(x, entries=[e for e in x["entries"] if e not in later])
                     if "entries" in x else x
                     for x in data["lines"]                       # added after E: PC, and LF.24's one entry
                     if not x["piece"].startswith("PC.") and x["piece"] != "LF.24"]
    then.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    run = subprocess.run([sys.executable, "-c", OLD_CODE, str(then)], cwd=str(old),
                         capture_output=True, text=True, timeout=240,
                         env={**os.environ, "HOME": str(home), "QT_QPA_PLATFORM": "offscreen",
                              "PYTHONPATH": f"{old}{os.pathsep}{old / 'scripts'}",
                              "WRITINGAID_SCRATCH_SETTINGS": str(home / "settings")})
    said = [x for x in run.stdout.splitlines() if x.startswith("SAID ")]
    assert run.returncode == 0 and said, run.stderr[-3000:]
    return json.loads(said[0][5:])


# ── A project's summary and the next project ───────────────────────────

def test_a_projects_summary_is_kept_until_it_is_made(app, main_window, tmp_path, monkeypatch):  # noqa: F811
    """Found by the byte-for-byte test that failed once: the summary is made on
    a thread of its own. Another project opened while one ran dropped it, and
    Qt ends the app when a running thread is dropped."""
    import threading
    import kind_samples
    from src.ai import project_summarizer as ps
    from src.ui import background
    go, done = threading.Event(), []

    def slow(self, project):
        go.wait(10)
        done.append(project.name)
        return False
    monkeypatch.setattr(ps.ProjectSummarizer, "needs_update", lambda self, project: True)
    monkeypatch.setattr(ps.ProjectSummarizer, "update_project_summary", slow)
    win = main_window
    for n in (1, 2):
        win.current_project = kind_samples.build("novel", tmp_path / str(n))
        win._update_project_summary()
    running = [w for w in background._RUNNING if type(w).__name__ == "_SummaryWorker"]
    assert len(running) == 2 and all(w.isRunning() for w in running)
    go.set()
    background.wait_all(10000)
    app.processEvents()
    assert len(done) == 2


# ── 9. The first five minutes ──────────────────────────────────────────

class Walk:
    """A new writer: everything is found by its words on screen and pressed
    there; ``clicks`` counts each press, a menu's opening one, its entry one."""

    def __init__(self, app, win):  # noqa: F811
        self.app, self.win, self.clicks = app, win, 0

    def _pressed(self, *also):
        self.clicks += 1
        _settle(self.app)

    def button(self, text, inside=None):
        from PyQt6.QtCore import Qt
        from PyQt6.QtTest import QTest
        from PyQt6.QtWidgets import QAbstractButton
        found = [b for b in lc.found(inside or self.win, QAbstractButton)
                 if b.isVisible() and lc.words(b.text()).endswith(text) and b.isEnabled()]
        assert len(found) == 1, (text, found)
        if lc._menu_of(found[0]) is not None:                   # its menu comes up: read, not shown
            self.clicks += 1
            return found[0].menu()
        QTest.mouseClick(found[0], Qt.MouseButton.LeftButton)
        self._pressed()
        return found[0]

    def entry(self, menu, text):
        menu.aboutToShow.emit()
        act = next(a for a in menu.actions() if lc._plain(a.text()) == lc._plain(text))
        if act.menu() is not None:
            self.clicks += 1
            act.menu().aboutToShow.emit()
            return act.menu()
        act.trigger()
        self._pressed()
        return act

    def row(self, text):
        from PyQt6.QtCore import Qt
        from PyQt6.QtTest import QTest
        kinds = ("screen", "chapter")
        row = next(r for k in kinds for r in lc.Look(self.win).rows(k) if text in r.text(0))
        tree = row.treeWidget()
        tree.scrollToItem(row)
        QTest.mouseClick(tree.viewport(), Qt.MouseButton.LeftButton,
                         pos=tree.visualItemRect(row).center())
        self._pressed()

    def tab(self, text):
        from PyQt6.QtCore import Qt
        from PyQt6.QtTest import QTest
        bar = _ce(self.win).right_panel.tabBar()
        i = next(n for n in range(bar.count()) if bar.tabText(n).startswith(text))
        QTest.mouseClick(bar, Qt.MouseButton.LeftButton, pos=bar.tabRect(i).center())
        self._pressed()


#: The same steps were 11 clicks before the phase (worked out from E.1's record)
#: and are 10 now (LF.6: Checks ▾ is on the line); the other 3 are Preview and its
#: look, which Write had no view of.
CLICKS = 13


def test_the_first_five_minutes_by_the_words_on_screen(app, win, monkeypatch):  # noqa: F811
    from PyQt6.QtTest import QTest
    import src.ui.main_window as mw
    from test_chat_side_panel import _FakeWorker
    monkeypatch.setattr(mw, "ChatWorker", _FakeWorker)
    _FakeWorker.sent = []
    me, walk = win.manuscript_editor, Walk(app, win)
    _ce(win)._hide_right_panel()
    part = win.current_project.manuscript.chapters[1]
    walk.row(part.title)                                        # a chapter from the list
    ce = _ce(win)
    assert ce.chapter.id == part.id and me.isVisible()
    ce.editor.setFocus()
    QTest.keyClicks(ce.editor, "The gulls had gone. ")          # type
    walk.button("Panel", ce)                                    # ◧ Panel, then Preview
    walk.tab("Preview")
    from src.ui import preview_tab as pt
    from src.ui.preview_sheet import words_on
    pt.refresh(ce.preview_tab)
    assert "The gulls had gone." in " ".join(words_on(ce.preview_tab.sheet))
    look = ce.preview_tab.look().name                           # another look
    chooser = ce.preview_tab.chooser
    i = chooser.findText(words.LOOK_EBOOK)
    walk.clicks += 2                                            # the chooser, and its line
    chooser.setCurrentIndex(i)
    chooser.activated.emit(i)
    _settle(app)
    assert ce.preview_tab.look().name == words.LOOK_EBOOK != look
    walk.row("Plot")
    assert win.story_planning_widget.isVisible() and not me.isVisible()
    walk.row(part.title)                                        # and back to the chapter
    assert me.isVisible() and _ce(win).chapter.id == part.id
    ce = _ce(win)
    checks = walk.button("Checks", ce.write_ribbon)              # LF.6: one click fewer than Review ▾
    checks.aboutToShow.emit()
    assert "spelling" in [lc._plain(a.text()) for a in checks.actions()]
    walk.button("List", me.left_panel)                          # ‹ List, then List ›
    assert not me.left_panel.isVisible()
    walk.button("List ›")
    assert me.left_panel.isVisible()
    walk.tab("Chat")
    chat = win.chat_widget
    chat.input_field.setFocus()
    walk.clicks += 1                                            # the box
    chat.input_field.setText("How many boats?")
    walk.button("Send", chat)
    assert any("How many boats?" in m for m in _FakeWorker.sent)
    assert "count the boats twice" in chat.chat_history.toPlainText()
    assert walk.clicks == CLICKS
