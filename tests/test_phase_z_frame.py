"""Z.17: phase Z's new kind and new entries sit in the new frame by
themselves (articles_and_papers.md, *Where each thing goes in the new
frame*): every line of ``tests/data/layout_capabilities_z.json`` is in view
or in a menu with its sample open, and an Academic subproject's rows read
its tabs' words. That every line of E.1's file still is reached is
``test_layout_capabilities.py::test_everything_a_writer_could_do_is_within_reach``
(run in the test round, not proved twice).

Written first; run in the test round (phase Z: built first, tested after).
Invented samples (``kind_samples``), ``tmp_path``; no model."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))

from test_layout_capabilities import app, lc, main_window  # noqa: E402,F401

import kind_samples  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
Z_LINES = json.loads((ROOT / "tests" / "data" / "layout_capabilities_z.json")
                     .read_text(encoding="utf-8"))["lines"]
REACHED = (lc.IN_VIEW, lc.IN_A_MENU)


def _settle(app, n=4):
    from src.ui import background
    for _ in range(n):
        background.wait_all(10000)
        app.processEvents()


def _open(win, app, tmp_path, kind):
    from src.data import part_forms
    win.current_project = p = kind_samples.build(kind, tmp_path / kind)
    win._load_project_into_ui()
    _settle(app)
    lc.open_part(win, None)
    _settle(app)
    return p, part_forms


def _shown(win, app, line):
    """The line's screen in front, its part's form set, as it says."""
    from src.ui import screen_groups
    p = win.current_project
    if line.get("form"):
        from src.data import part_forms
        ce = win.manuscript_editor.current_chapter_editor
        part_forms.set_form(p, ce.chapter.id, line["form"])
        lc.open_part(win, None)
    screen = line.get("screen")
    if screen:
        holder = {"prose_profile": "prose_profile_widget", "publish": "agent_manager"}[screen]
        screen_groups.show(win, getattr(win, holder))
    else:
        screen_groups.show(win, win.manuscript_editor)
    if line["find"].get("attr", "").startswith("preview_tab."):    # E.7: built when Preview first shows;
        ce = win.manuscript_editor.current_chapter_editor          # LF.12: the panel opens on Chat, as left
        ce._show_right_panel(ce.preview_tab)
    _settle(app)


@pytest.mark.parametrize("kind", ["journalism", "academic"])
def test_each_line_of_phase_z_is_in_view_or_in_a_menu(app, main_window, tmp_path, kind):
    win = main_window
    _open(win, app, tmp_path, kind)
    mine = [x for x in Z_LINES if x["open"] == kind]
    assert mine
    for line in mine:
        _shown(win, app, line)
        where = lc.reachable(win, line)
        assert where in REACHED, (line["id"], where)
        if line.get("item"):
            w = lc.find_widget(win, line["find"])
            items = ([w.item(i).text() for i in range(w.count())] if w.inherits("QListWidget")
                     else [w.itemText(i) for i in range(w.count())])
            assert any(line["item"] in lc.words(t) for t in items), (line["id"], items)


def test_an_academic_subprojects_rows_by_name(app, main_window, tmp_path):
    """The rows read the tabs' words for the kind (E.2b), each by name."""
    from src.models import project_kind as pk
    from src.ui import manuscript_tree as mt, screen_groups as sg
    win = main_window
    p, _pf = _open(win, app, tmp_path, "academic")
    rows = lc.Look(win).rows("screen")
    mine = [r for r in rows if not win.screen_rows.is_projects(r)]
    theirs = [r for r in rows if win.screen_rows.is_projects(r)]
    from src.ui import screen_rows as sr
    sections = [r for r in theirs if r.data(0, mt.SCOPE) in sr.UNDER_WORLD]   # World's own
    theirs = [r for r in theirs if r not in sections]
    tabs = win.tab_widget
    said = {tabs.tabText(i) for i in range(tabs.count())}
    for r in mine + theirs:
        assert r.text(0) in said, r.text(0)                 # a tab's own words
        assert pk.say(p, r.text(0)) == r.text(0)            # in the kind's words
    for r in sections:                                      # Timeline, Encyclopedia, Changes
        assert pk.say(p, r.text(0)) == r.text(0)
    names = [sg._plain_name(r.text(0)) for r in mine]
    assert names[:3] == ["Plot", "Revise", "Publish"], names
    assert [r.data(0, mt.SCOPE) for r in theirs][:4] == \
        ["characters", "world", "prose_profile", "visuals"]
    assert sg._plain_name(theirs[0].text(0)) == pk.word(p, "characters", True, capital=True)
