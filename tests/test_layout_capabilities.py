"""Phase E's ground (E.1): everything a writer could do from the tabs, the
ribbon, the side panel, the chat, the list and the status line on 19 Dec
(tests/data/layout_capabilities.json), each still within reach. Every later
piece of the phase runs this file; docs/publishing/simple_layout.md."""

from __future__ import annotations

import ast
import copy
import json
import os
import re
import shutil
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import layout_capabilities as lc  # noqa: E402

BEFORE_J = ROOT / "tests" / "fixtures" / "before_phase_j"
DATA = json.loads(lc.LINES.read_text(encoding="utf-8"))
LINES = DATA["lines"]
PIECES = {"E.2", "E.2b", "E.3", "E.4", "E.4b", "E.5", "E.6", "E.7", "E.7b", "E.8", "E.9", "E.10",
          "PC.2", "PC.3", "PC.8", "PC.11", "LF.6", "LF.8", "LF.8c", "LF.24",
          lc.UNCHANGED}


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance()


@pytest.fixture
def main_window(app, monkeypatch):
    """As tests/test_subproject_switch.py makes it."""
    import pwd
    if Path.home() == Path(pwd.getpwuid(os.getuid()).pw_dir):
        pytest.skip("needs HOME set to a scratch folder (the main window reads settings)")
    from PyQt6.QtWidgets import QMessageBox, QToolTip
    import src.utils.proofing as pf
    monkeypatch.setattr(pf.LanguageToolEngine, "ensure_started", lambda self: False)
    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(
            lambda *a, **k: QMessageBox.StandardButton.No))
    from src.ui import background, screen_groups as sg
    from src.ui.main_window import MainWindow
    style, tips = app.styleSheet(), QToolTip.palette()
    monkeypatch.setattr(MainWindow, "_startup_load_project", lambda self: None)
    monkeypatch.setattr(MainWindow, "_confirm_unsaved_changes", lambda self: True)
    win = MainWindow()
    win.resize(1440, 900)
    win.show()
    app.processEvents()
    yield win
    sg.bring_all_back(win)
    for timer in ("_autosave_timer", "_video_studio_autosave_timer"):
        try:
            getattr(win, timer).stop()
        except Exception:
            pass
    background.wait_all(10000)
    win.hide()
    win.deleteLater()
    app.processEvents()
    app.setStyleSheet(style)
    QToolTip.setPalette(tips)


def _line(**find):
    return {"id": "x", "after": "", "find": find}


# ── The list itself ────────────────────────────────────────────────────

def test_every_line_says_where_it_goes_and_who_moves_it():
    assert len(LINES) > 200
    ids = [x["id"] for x in LINES]
    assert len(set(ids)) == len(ids)
    for x in LINES:
        assert x["after"] and x["today"] and x["open"], x["id"]
        assert x["piece"] in PIECES, x["id"]
        assert x["id"] == lc._id(x["find"]), x["id"]
    assert {x["area"] for x in LINES} == {"tabs", "ribbon", "panel", "chat", "list", "status"}


def test_a_test_a_line_names_exists():
    for x in LINES:
        if not x["test"]:
            continue
        name, _, function = x["test"].partition("::")
        tree = ast.parse((ROOT / name).read_text(encoding="utf-8"))
        assert function in {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}, x["id"]


def test_the_callers_are_written_down():
    assert set(DATA["callers"]) == set(lc.CALLS)
    assert all(DATA["callers"].values())
    assert lc.callers() == lc.callers()


# ── The app, held to the list ──────────────────────────────────────────

def test_everything_a_writer_could_do_is_within_reach(main_window, tmp_path):
    lc.open_sample(main_window, tmp_path / "hybrid")
    answers = lc.check(main_window, LINES)
    assert len(answers) == len(LINES)
    lost = [f"{line['id']}: {answer}" for line, answer in answers
            if answer not in (lc.IN_VIEW, lc.IN_A_MENU)
            and not (answer == lc.HIDDEN and line["after"] == lc.NOT_DRAWN)]
    assert not lost, "\n".join(lost)


def test_reachable_tells_hidden_and_gone(app, main_window, tmp_path):
    win = main_window
    lc.open_sample(win, tmp_path / "hybrid")
    assert lc.reachable(win, _line(what="widget", on="editor", attr="no_such_btn")) == lc.GONE
    assert lc.reachable(win, _line(what="tab", of="main", key="no_such_tab")) == lc.GONE
    assert lc.reachable(win, _line(what="action", path=["Review", "No such thing"])) == lc.GONE
    ce = win.manuscript_editor.current_chapter_editor
    checks = _line(what="widget", on="editor", attr="checks_btn")
    spelling = _line(what="action", path=["Checks", "Spelling"],
                     button={"on": "editor", "attr": "checks_btn"})
    assert lc.reachable(win, checks) == lc.IN_VIEW            # on the line itself (LF.6)
    assert lc.reachable(win, spelling) == lc.IN_A_MENU
    ce.checks_btn.hide()
    assert lc.reachable(win, checks) == lc.HIDDEN
    assert lc.reachable(win, spelling) == lc.HIDDEN
    # ...and in a menu once a drawn button's menu holds it (how E.3 draws it)
    ce.draft_btn.menu().addMenu(ce.checks_btn.menu()).setText("Other words")
    assert lc.reachable(win, checks) == lc.IN_A_MENU
    assert lc.reachable(win, spelling) == lc.IN_A_MENU
    # ...or an entry says which button it stands for (E.5)
    clear = _line(what="widget", on="chat", attr="clear_btn")
    win.chat_widget.clear_btn.hide()
    assert lc.reachable(win, clear) == lc.HIDDEN
    ce.draft_btn.menu().addAction("Start again").setProperty("standsFor", win.chat_widget.clear_btn)
    assert lc.reachable(win, clear) == lc.IN_A_MENU
    # a line of tabs that is hidden takes its tabs with it, until rows hold them
    plot = _line(what="tab", of="main", key="plot")
    assert lc.reachable(win, plot) == lc.IN_VIEW              # its row (E.2b)
    for row in lc.Look(win).rows("screen", "plot"):
        row.setHidden(True)
    assert lc.reachable(win, plot) == lc.HIDDEN
    win.tab_widget.tabBar().show()
    assert lc.reachable(win, plot) == lc.IN_VIEW


def test_two_walks_write_the_same_lines_and_miss_none(main_window, tmp_path):
    lc.open_sample(main_window, tmp_path / "hybrid")
    first = copy.deepcopy(lc.record(main_window))
    assert first == lc.record(main_window)


# ── The harness's two counts ───────────────────────────────────────────

def test_tabs_are_counted_as_shown_and_the_lists_screen_rows(app, main_window, tmp_path):
    import screen_harness as sh
    base = json.loads(sh.BASELINE.read_text(encoding="utf-8"))["main_window"]
    stand_in = sh._main_tabs(sh._count_project(), placeholders=True)
    assert sh.shown_tabs(stand_in) == base["top_level_tabs"] == 0
    assert sh.list_rows(stand_in) == base["list_rows"] == 12      # PC.3: Prose Profile's row; PC.8: Changes
    stand_in.close()
    stand_in.deleteLater()
    lc.open_sample(main_window, tmp_path / "hybrid")
    assert sh.shown_tabs(main_window) == base["top_level_tabs"]
    assert sh.list_rows(main_window) == base["list_rows"]
    assert main_window.tab_widget.count() == 9
    main_window.screen_lines.set_drawn(True)                  # if the rows cannot be made
    assert sh.shown_tabs(main_window) == 9


# ── From before: the settings and the projects ─────────────────────────

def test_settings_from_before_are_unchanged_by_a_session(app, request, monkeypatch):
    from PyQt6.QtCore import QSettings
    from src.ui import ui_kit
    path = Path(ui_kit._settings().fileName())
    kept = path.read_bytes() if path.exists() else None
    path.parent.mkdir(parents=True, exist_ok=True)

    def values(file):
        s = QSettings(str(file), QSettings.Format.IniFormat)
        return {k: s.value(k) for k in s.allKeys()}
    before = values(lc.SETTINGS)
    assert {"write/ribbon_tab", "feedback/sources_closed", "screen_groups/last/revise",
            "critique_window/geometry"} <= set(before)
    try:
        shutil.copyfile(lc.SETTINGS, path)
        ui_kit._settings().sync()
        assert ui_kit._settings().value("write/ribbon_tab") == before["write/ribbon_tab"]
        from src.ui.window_manager import WindowManager
        monkeypatch.setattr(WindowManager(), "_windows", [])   # other tests' windows, deleted
        win = request.getfixturevalue("main_window")
        win.close()
        app.processEvents()
        ui_kit._settings().sync()
        after = values(path)
        assert {k: after.get(k) for k in before} == before
    finally:
        path.write_bytes(kept) if kept is not None else path.unlink(missing_ok=True)
        ui_kit._settings().sync()


def _unstamped(path):
    """As tests/test_subproject_switch.py: all but the two times a save writes."""
    data = re.sub(rb',\n  "updated_at": "[^"]*"\n}\s*$', b"\n}", path.read_bytes())
    return re.sub(rb'"last_updated": "[^"]*"', b'"last_updated": ""', data)


def _what_differs(first, second):
    """In words, for the day it fails."""
    import difflib
    lines = difflib.unified_diff(first[0].decode().split("\n"), second[0].decode().split("\n"),
                                 "first save", "second save", lineterm="", n=2)
    return "\n".join([f"files that came or went: {sorted(set(first[1]) ^ set(second[1]))}",
                      *(line[:300] for line in list(lines)[:40])])


@pytest.mark.parametrize("name", ["hybrid", "novel_novellas", "novel_plain"])
def test_a_project_from_before_saves_byte_for_byte(app, main_window, tmp_path, name):
    """Settled by one save from the window, as tests/test_subproject_switch.py
    does (a save tidies the text's markup), then opened and saved again. The
    project's summary is made in the background once it is open: a save that
    came before it was done held an empty ``source_hash`` and the next did not
    (the failure of 19 Dec, 4 workers; found in E.11), so it is waited for."""
    from src.models.project import WriterProject
    from src.ui import background
    win = main_window
    shutil.copytree(BEFORE_J / name, tmp_path / name)
    path = next((tmp_path / name).glob("*.writerproj"))
    saved = []
    for _ in range(2):
        p = win.current_project = WriterProject.load_project(str(path))
        win._load_project_into_ui()
        background.wait_all(10000)
        app.processEvents()
        win.manuscript_editor._flush_current_chapter()
        p.save_project(str(path))
        saved.append((_unstamped(path), sorted(f.name for f in path.parent.iterdir())))
    assert saved[0] == saved[1], _what_differs(*saved)
    WriterProject.load_project(str(path)).save_project(str(path))
    assert _unstamped(path) == saved[0][0]
