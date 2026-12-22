"""The screens as rows of the list (E.2b; docs/publishing/simple_layout.md,
dangers 1, 2, 3, 5, 7 and 17)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))

from test_layout_capabilities import (BEFORE_J, _unstamped, app, lc, main_window)  # noqa: E402,F401

import kind_samples  # noqa: E402
from src.ui import layout_words as words, manuscript_tree as mt, screen_groups as sg  # noqa: E402
from src.ui import screen_rows as sr  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PROJECT = ["characters", "world", "prose_profile", "visuals"]
SUB = ["plot", "revise", "publish", "studio"]
PROSE_SUB = "prose_profile_sub"            # PC.3: Prose Profile of the open subproject, last
SCREEN = {"characters": "characters_widget", "world": "worldbuilding_widget",
          "prose_profile": "prose_profile_widget", "visuals": "image_generator",
          "plot": "story_planning_widget", "revise": "grader_widget",
          "publish": "agent_manager", "studio": "video_studio_widget"}


@pytest.fixture
def win(main_window, tmp_path, app):
    lc.open_sample(main_window, tmp_path / "hybrid")
    _settle(app)
    return main_window


def _settle(app, n=4):
    for _ in range(n):
        app.processEvents()


def _rows(win, kind="screen"):
    """The drawn rows of a kind: the project's own, then the subproject's."""
    rows = lc.Look(win).rows(kind)
    return ([r for r in rows if win.screen_rows.is_projects(r)],
            [r for r in rows if not win.screen_rows.is_projects(r)])


def _row(win, key):
    return lc.Look(win).rows("screen", key)[0]


def _click(win, row):
    tree = row.treeWidget()
    tree.setCurrentItem(row)                       # what the press does
    tree.itemClicked.emit(row, 0)


def _chosen(win):
    """Every row drawn as chosen, by what it is."""
    tree, rows = win.manuscript_editor.manuscript_tree, win.screen_rows
    out = [r.data(0, mt.SCOPE) for r in lc.Look(win).rows("screen") if r.data(0, mt.SCOPE) == rows.front]
    return out + [it.data(0, mt.KIND) for it in tree.selectedItems()]


def _state(win):
    me = win.manuscript_editor
    cur = me.manuscript_tree.currentItem()
    return (cur.data(0, mt.KIND), cur.data(0, mt.CHAPTER), me.chapter_list.currentRow(),
            me._current_chapter_id, win.windowTitle(), win.current_project.active_subproject_id)


# ── The way to every screen ────────────────────────────────────────────

def test_each_screen_is_reached_from_the_list_and_no_tab_is_drawn(app, win):
    project, sub = _rows(win)
    assert [r.data(0, mt.SCOPE) for r in project] == ["characters", "world", "timeline",
                                                      "encyclopedia", "changes",      # PC.8
                                                      "prose_profile", "visuals"]
    assert [r.data(0, mt.SCOPE) for r in sub] == SUB + [PROSE_SUB]
    top = win.manuscript_editor.manuscript_tree.home()
    assert top.text(0) == win.current_project.name                        # E.13: under its row
    assert [r.parent() is top or r.parent().parent() is top for r in project] == [True] * 7
    home = sub[0].parent()
    assert home.parent() is top
    assert [home.child(i).data(0, mt.KIND) for i in range(6)] == ["screen"] * 5 + ["chapter"]
    for key, attr in SCREEN.items():
        _click(win, _row(win, key))
        _settle(app)
        assert sg.current_screen(win) is getattr(win, attr), key
        assert getattr(win, attr).isVisible()
        assert _chosen(win) == [key]
        assert not win.tab_widget.tabBar().isVisible() and not win.screen_lines.row.isVisible()
        assert not win.screen_lines.sub_name.isVisible()
    part = lc.Look(win).rows("chapter")[1]
    _click(win, part)
    _settle(app)
    assert sg.current_screen(win) is win.manuscript_editor
    assert _chosen(win) == ["chapter"]
    assert win.manuscript_editor._current_chapter_id == \
        win.manuscript_editor.manuscript_tree.currentItem().data(0, mt.CHAPTER)
    assert win.tab_widget.count() == 9


def test_timeline_and_encyclopedia_are_worlds_sections(app, win):
    world = win.worldbuilding_widget
    for key, attr in (("timeline", "history_widget"), ("encyclopedia", "encyclopedia_widget"),
                      ("changes", "changes_widget")):                # PC.8
        sg.show(win, win.manuscript_editor)
        _click(win, _row(win, key))
        _settle(app)
        page, target = world.stack.currentWidget(), getattr(world, attr)
        assert sg.current_screen(win) is world
        assert page is target or page.isAncestorOf(target)
        assert _chosen(win) == ["world"]


def test_the_open_subprojects_row_is_write_and_another_one_switches(app, win):
    tree = win.manuscript_editor.manuscript_tree
    sg.show(win, win.story_planning_widget)
    other = win.current_project.subprojects[0].id
    tree.activate(tree.manuscript_item(other))
    _settle(app)
    assert win.current_project.active_subproject_id == other
    assert sg.current_screen(win) is win.story_planning_widget          # Plot follows the switch
    tree.activate(tree.manuscript_item(other))
    _settle(app)
    assert sg.current_screen(win) is win.manuscript_editor


def test_a_key_held_in_one_test_is_let_go_before_the_next_one(app):
    """The click tests above ask for no key held (conftest, ``_no_key_left_held``)."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QWidget
    from tests import conftest
    none = Qt.KeyboardModifier.NoModifier
    assert app.keyboardModifiers() == none
    box = QWidget()
    QTest.keyClick(box, Qt.Key.Key_K, Qt.KeyboardModifier.ControlModifier)
    assert app.keyboardModifiers() != none
    letting_go = conftest._no_key_left_held.__wrapped__()
    next(letting_go)
    assert next(letting_go, "done") == "done" and app.keyboardModifiers() == none
    box.deleteLater()


def test_return_on_a_row_opens_it_and_a_double_click_stays(app, win):
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    for row in (_row(win, "plot"), _row(win, "visuals")):
        view = row.treeWidget()
        view.setCurrentItem(row)
        QTest.keyClick(view, Qt.Key.Key_Return)
        _settle(app)
        assert _chosen(win) == [row.data(0, mt.SCOPE)]
    row = _row(win, "plot")
    _click(win, row)
    row.treeWidget().itemDoubleClicked.emit(row, 0)
    _settle(app)
    assert sg.current_screen(win) is win.story_planning_widget


def test_with_nothing_open_every_screen_is_still_a_row(app, main_window):
    main_window.current_project = None
    tree = main_window.manuscript_editor.manuscript_tree
    tree.rebuild()
    project, sub = _rows(main_window)
    assert [r.data(0, mt.SCOPE) for r in sub] == ["write"] + SUB and len(project) == 7   # PC.8: Changes
    assert not [r for r in project if r.parent() is not None and r.data(0, mt.SCOPE) in PROJECT]
    _click(main_window, _row(main_window, "studio"))
    assert sg.current_screen(main_window) is main_window.video_studio_widget
    _click(main_window, _row(main_window, "write"))
    assert sg.current_screen(main_window) is main_window.manuscript_editor


# ── Danger 3: a click changes nothing else ─────────────────────────────

def test_a_click_on_a_screen_changes_neither_the_open_part_nor_the_project(app, win):
    me = win.manuscript_editor
    me.chapter_list.setCurrentRow(1)
    _settle(app)
    path = Path(win.current_project.project_path)
    told = []
    me.content_changed.connect(lambda *_: told.append(1))
    before, kept = _state(win), path.read_bytes()
    for row in [r.data(0, mt.SCOPE) for r in lc.Look(win).rows("screen")]:
        _click(win, _row(win, row))
        _settle(app)
        assert _state(win) == before, row
    assert not told and path.read_bytes() == kept


def test_prose_profiles_rows_open_it_at_their_level(app, win):
    """PC.3: the project's row opens Prose Profile on the whole project, the
    row under the open subproject on that subproject; neither changes the
    open part or "modified"; the row is put back after a rebuild and a switch
    of subproject; Find anything's way opens it as PC.2 left it."""
    from src.ai import prose_scope
    from src.ui import background, prose_levels
    me, w = win.manuscript_editor, win.prose_profile_widget
    before = _state(win)
    _click(win, _row(win, "prose_profile"))
    _settle(app)
    assert sg.current_screen(win) is w
    assert prose_levels.encode(w.levels.scope) == "project"
    _click(win, _row(win, PROSE_SUB))
    _settle(app)
    assert sg.current_screen(win) is w
    assert prose_levels.encode(w.levels.scope) == "sub:main"
    assert _state(win) == before
    win.screen_rows.open("prose_profile")              # Find anything's way: as it was left
    _settle(app)
    assert prose_levels.encode(w.levels.scope) == "sub:main"
    me.manuscript_tree.rebuild()
    _settle(app)
    assert lc.Look(win).rows("screen", PROSE_SUB)
    sp = win.current_project.subprojects[0]
    me.switch_subproject(sp.id)
    _settle(app)
    _click(win, _row(win, PROSE_SUB))
    _settle(app)
    assert prose_levels.encode(w.levels.scope) == f"sub:{sp.id}"
    prose_scope.stop()
    background.wait_all(10000)
    _settle(app)


def test_a_parts_right_click_opens_prose_profile_on_that_part(app, win):
    """PC.3: Prose Profile of this part, on the open subproject's part and on
    a part of another (the short menu): nothing is switched."""
    from PyQt6.QtCore import QPoint
    from src.ai import prose_scope
    from src.ui import background, beside_window, prose_levels
    me, w, p = win.manuscript_editor, win.prose_profile_widget, win.current_project
    cid = me.current_chapter_editor.chapter.id
    before = _state(win)
    menu = lc._right_clicks(win)["a part"]()
    act = next(a for a in menu.actions() if a.text().startswith("Prose Profile of this "))
    assert act.text() == "Prose Profile of this chapter"
    act.trigger()
    _settle(app)
    assert sg.current_screen(win) is w
    assert prose_levels.encode(w.levels.scope) == f"part:main:{cid}"
    assert _state(win) == before
    sp = p.subprojects[0]
    other = sp.manuscript.chapters[0].id

    def choose(m):
        return next(a for a in m.actions() if a.text().startswith("Prose Profile of this "))
    assert beside_window.other_part_menu(me.manuscript_tree, sp.id, other, QPoint(0, 0),
                                         choose=choose)
    _settle(app)
    assert prose_levels.encode(w.levels.scope) == f"part:{sp.id}:{other}"
    assert p.active_subproject_id is None and _state(win) == before
    prose_scope.stop()
    background.wait_all(10000)
    _settle(app)


# ── Danger 1: a screen's row is no part ────────────────────────────────

def test_the_parts_answer_as_they_do_without_the_rows(app, win):
    from PyQt6.QtWidgets import QAbstractItemView, QMenu
    me, tree = win.manuscript_editor, win.manuscript_editor.manuscript_tree
    P = QAbstractItemView.DropIndicatorPosition

    def answers():
        home = tree.manuscript_item(None)
        parts = [home.child(i) for i in range(home.childCount())
                 if home.child(i).data(0, mt.KIND) == mt.CH]
        out = [tree.where(p) for p in parts]
        out += [tree.drop_target(p, at) for p in parts for at in (P.AboveItem, P.BelowItem, P.OnItem)]
        out += [tree.drop_target(home, at) for at in (P.AboveItem, P.BelowItem, P.OnItem)]
        out.append(home.text(1))
        tree.selectAll()
        out.append(tree.selected_chapters())
        tree.clearSelection()
        me.chapter_list.setCurrentRow(0)
        for step in (me._go_next_chapter, me._go_next_chapter, me._go_prev_chapter,
                     me._move_chapter_down, me._move_chapter_up):
            step()
            _settle(app)
            out.append((me._current_chapter_id, me.chapter_list.currentRow(),
                        tree.currentItem().data(0, mt.CHAPTER)))
        menu = QMenu()
        tree._menu_chapters = [(None, me._current_chapter_id)]
        out.append([a.text() for a in tree.fill_move_menu(menu).actions()])
        tree._menu_chapters = None
        tree.reorder([me._current_chapter_id], None, 0)
        out.append([c.id for c in win.current_project.manuscript.chapters])
        tree.reorder([out[-1][0]], None, 2)
        out.append([c.id for c in win.current_project.manuscript.chapters])
        return out

    ids = [c.id for c in win.current_project.manuscript.chapters]
    with_rows = answers()
    tree.reorder([ids[0]], None, 0)
    if [c.id for c in win.current_project.manuscript.chapters] != ids:
        for n, cid in enumerate(ids):
            tree.reorder([cid], None, n)
    assert [c.id for c in win.current_project.manuscript.chapters] == ids
    rows, tree._screen_rows = tree._screen_rows, None
    tree.rebuild()
    assert not lc.Look(win).rows("screen")
    assert answers() == with_rows
    tree._screen_rows = rows


def test_a_screens_row_is_neither_dragged_nor_dropped_on(app, win):
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QAbstractItemView
    P = QAbstractItemView.DropIndicatorPosition
    tree = win.manuscript_editor.manuscript_tree
    for row in lc.Look(win).rows("screen"):
        assert not row.flags() & (Qt.ItemFlag.ItemIsDragEnabled | Qt.ItemFlag.ItemIsDropEnabled
                                  | Qt.ItemFlag.ItemIsEditable)
    rows = _rows(win)[1]
    for row in rows:
        assert tree.drop_target(row, P.OnItem) is None and tree.drop_target(row, P.AboveItem) is None
    assert tree.drop_target(rows[0], P.BelowItem) is None
    assert tree.drop_target(rows[-1], P.BelowItem) == ("into", None, 0)  # the gap above the first part
    tree.setCurrentItem(rows[0])
    assert tree.selected_chapters() == []


# ── Danger 2: there once, after every rebuild ──────────────────────────

def _once(win):
    tree = win.manuscript_editor.manuscript_tree
    home = tree.manuscript_item(tree._active())
    inside = [home.child(i).data(0, mt.SCOPE) for i in range(home.childCount())
              if home.child(i).data(0, mt.KIND) == "screen"]
    keys = [r.data(0, mt.SCOPE) for r in _rows(win)[1]]
    return sorted(inside) == sorted(SUB + [PROSE_SUB]) and keys == inside and home.isExpanded() \
        and home.child(3).data(0, mt.KIND) == "screen"


def test_the_rows_are_put_back_after_everything_that_builds_the_tree(app, win):
    from src.data import subproject_store as store
    me, tree, p = win.manuscript_editor, win.manuscript_editor.manuscript_tree, win.current_project
    assert _once(win)
    tree.rebuild()
    tree.rebuild()
    assert _once(win)
    for scope in [p.subprojects[0].id, p.subprojects[1].id, None]:
        me.switch_subproject(scope)
        _settle(app)
        assert _once(win), scope
    made = p.create_subproject("Another", "")
    me._refresh_subproject_tabs()
    _settle(app)
    me.switch_subproject(made.id)                                         # with no part yet
    _settle(app)
    assert _once(win)
    me.switch_subproject(None)
    tree.rename_chapter(None, p.manuscript.chapters[0].id, "Other Words")
    _settle(app)
    assert _once(win)
    tree.reorder([p.manuscript.chapters[0].id], None, 2)
    _settle(app)
    assert _once(win)
    assert tree.move_to([(None, p.manuscript.chapters[0].id)], p.subprojects[0].id)
    _settle(app)
    assert _once(win)
    store.put(p, None, store.new_group(p, "Season two"))
    tree.rebuild()
    assert _once(win)


# ── The rows are the tabs ──────────────────────────────────────────────

def _same_as_tabs(win):
    from src.ui import studio_place
    tabs = win.tab_widget
    text = {studio_place._keys(win.screen_groups)[i]: tabs.tabText(i) for i in range(tabs.count())}
    order = [k for k in studio_place.line(win.screen_groups) if k != "write"]
    project, sub = _rows(win)
    assert sub[-1].data(0, mt.SCOPE) == PROSE_SUB          # PC.3: Prose Profile of it, last
    sub = sub[:-1]
    assert [r.text(0) for r in sub] == [text[k] for k in order]
    assert [r.text(0) for r in project if r.data(0, mt.SCOPE) not in sr.UNDER_WORLD] == \
        [text[k] for k in PROJECT]
    return [r.text(0) for r in project], [r.text(0) for r in sub]


def test_the_rows_follow_each_subproject_and_come_back(app, win):
    me, p = win.manuscript_editor, win.current_project
    first = _same_as_tabs(win)
    for sp in p.subprojects:
        me.switch_subproject(sp.id)
        _settle(app)
        _, sub = _same_as_tabs(win)
        series = sp.id == p.subprojects[-1].id
        assert [sg._plain_name(t) for t in sub][0 if series else -1] == "Studio"       # B.3
    me.switch_subproject(None)
    _settle(app)
    assert _same_as_tabs(win) == first


@pytest.mark.parametrize("kind", kind_samples.KINDS)
def test_each_kinds_rows_say_what_its_tabs_say(app, main_window, tmp_path, kind):
    from src.models import project_kind as pk
    win = main_window
    win.current_project = p = kind_samples.build(kind, tmp_path / kind)
    win._load_project_into_ui()
    from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
    _settle(app)
    project, _sub = _same_as_tabs(win)
    assert (sg._plain_name(project[0]) == "People") == (kind in kind_samples.TRUE_STORIES
                                                           or kind in pk.ALWAYS_TRUE)   # Z.11: a paper
    for row in lc.Look(win).rows("screen"):
        assert pk.say(p, row.text(0)) == row.text(0)                      # no other kind's word


def test_a_tab_added_or_renamed_is_a_row_added_or_renamed(app, win):
    from PyQt6.QtWidgets import QWidget
    from src.ui import screen_lines
    extra = QWidget()
    win.tab_widget.addTab(extra, "Extra")
    _settle(app)
    row = next(r for r in _rows(win)[1] if r.text(0) == "Extra")
    _click(win, row)
    _settle(app)
    assert extra.isVisible() and _chosen(win) == [row.data(0, mt.SCOPE)]
    win.tab_widget.removeTab(win.tab_widget.indexOf(extra))
    _settle(app)
    assert not [r for r in _rows(win)[1] if r.text(0) == "Extra"]
    win.tab_widget.setTabText(5, "Cast")
    screen_lines.retitle(win, "characters", "Cast", "Cast")
    assert _row(win, "characters").text(0) == "Cast"


# ── In its own window ──────────────────────────────────────────────────

def test_a_row_opens_its_screen_in_a_window_raises_it_and_brings_it_back(app, win):
    unit = win.screen_groups.screens["plot"]
    screen = win.story_planning_widget

    def choose(start):
        menu = win.screen_rows.menu("plot")
        next(a for a in menu.actions() if a.text().startswith(start)).trigger()
        _settle(app)
    choose("Open")
    assert unit.is_out and screen.window() is unit.window
    row = _row(win, "plot")
    assert row.data(0, sr.OUT) and "in its own window" in row.toolTip(0)
    raised = []
    unit.raise_window = lambda: raised.append(1)
    _click(win, row)
    assert raised
    del unit.raise_window
    choose("Bring")
    assert not unit.is_out and win.story_planning_widget is screen and screen.window() is win
    assert not _row(win, "plot").data(0, sr.OUT)
    write = win.screen_groups.screens["write"]
    win.screen_groups.detach(write)
    _settle(app)
    _click(win, lc.Look(win).rows("chapter")[0])
    _settle(app)
    assert write.is_out and win.manuscript_editor.isVisible()


# ── The project's rows ─────────────────────────────────────────────────

def _root_is_chosen(win):
    """Whether the project's row is painted as a chosen row is."""
    from PyQt6.QtGui import QImage, QPainter
    from PyQt6.QtWidgets import QStyleOptionViewItem
    tree = win.manuscript_editor.manuscript_tree
    img = QImage(200, 28, QImage.Format.Format_ARGB32)
    painter, opt = QPainter(img), QStyleOptionViewItem()
    opt.rect, opt.widget = img.rect(), tree
    try:
        return sr.paint(tree.itemDelegateForColumn(0), painter, opt, tree.indexFromItem(tree.home(), 0))
    finally:
        painter.end()


def test_the_projects_rows_open_and_close_and_are_remembered(app, win):
    from src.ui import ui_kit
    rows, head = win.screen_rows, win.manuscript_editor.chapters_head
    try:
        assert not head.links.isVisible() and not head.menu_button.isVisible()
        _click(win, _row(win, "visuals"))
        assert not head.chosen
        tree = win.manuscript_editor.manuscript_tree
        own = [r for r in tree.rows() if rows.is_projects(r)]
        rows.button.click()
        assert len(own) == 4 and all(r.isHidden() for r in own) and not rows.list.isVisible()
        assert sr.stored_open() is False and not head.chosen and _root_is_chosen(win)
        tree.rebuild()
        assert all(r.isHidden() for r in tree.rows() if rows.is_projects(r))
        own = [r for r in tree.rows() if rows.is_projects(r)]
        assert rows.button.text() == words.ROWS_SHUT
        line = {"find": {"what": "tab", "of": "main", "key": "visuals"}}
        assert lc.reachable(win, line) == lc.IN_VIEW                      # a click away, as the panel is
        rows.button.click()
        assert not any(r.isHidden() for r in own) and sr.stored_open() is True
        assert not head.chosen and not _root_is_chosen(win)
    finally:
        ui_kit._settings().remove(sr.OPEN_KEY)


def test_the_notice_is_said_once(app, win):
    from src.ui import notify, ui_kit
    s = ui_kit._settings()
    kept = s.value(sr.TOLD_KEY)
    try:
        s.remove(sr.TOLD_KEY)
        s.sync()
        notify.clear()
        assert sr.tell(win, "tabs", words.TOLD_TABS)
        assert win.statusBar().currentMessage() == words.TOLD_TABS
        assert not sr.tell(win, "tabs", words.TOLD_TABS)
        assert [m.text for m in notify.recent()] == [words.TOLD_TABS]
    finally:
        s.setValue(sr.TOLD_KEY, kept) if kept is not None else s.remove(sr.TOLD_KEY)
        s.sync()


# ── Danger 5: the rows cannot be made ──────────────────────────────────

def _tabs_are_back(app, win):
    _settle(app)
    assert getattr(win, "screen_rows", None) is None
    assert win.tab_widget.tabBar().isVisible() and win.screen_lines.row.isVisible()
    assert not lc.Look(win).rows("screen")
    for i, key in enumerate(win.screen_lines.keys, 1):
        win.screen_lines.bar.setCurrentIndex(i)
        assert sg.current_screen(win) is getattr(win, SCREEN[key])
    for i in range(win.tab_widget.count()):
        if win.tab_widget.tabBar().isTabVisible(i):
            win.tab_widget.setCurrentIndex(i)
            assert sg.current_screen(win).isVisible()


@pytest.mark.parametrize("at", ["_button", "refresh"])
def test_if_they_cannot_be_made_the_tabs_are_drawn(app, monkeypatch, request, at):
    def broken(*_a):
        raise RuntimeError("no rows today")
    monkeypatch.setattr(sr.ScreenRows, at, broken)
    _tabs_are_back(app, request.getfixturevalue("main_window"))


def test_if_they_break_later_the_tabs_come_back(app, win, monkeypatch):
    def broken(*_a):
        raise RuntimeError("no rows any more")
    monkeypatch.setattr(sr.ScreenRows, "_fill_tree", broken)
    win.manuscript_editor.manuscript_tree.rebuild()
    _tabs_are_back(app, win)
    assert win.manuscript_editor.chapters_head.links.isVisible()          # J.1's links too


# ── It fits ────────────────────────────────────────────────────────────

WALK = """
import json, os, sys, tempfile
from pathlib import Path
theme = os.environ["WRITINGAID_THEME"]
sys.path[:0] = ["scripts", "tests", "."]
import conftest
os.environ["WRITINGAID_THEME"] = theme
import layout_capabilities as lc
from PyQt6.QtWidgets import QApplication
app = QApplication([])
from src.ui import fonts, icons, theme as ui_theme
from src.ui.styles import get_modern_style
icons.load()
if ui_theme.is_nocturne():
    fonts.apply(app)
app.setStyleSheet(get_modern_style())
import src.utils.proofing as pf
pf.LanguageToolEngine.ensure_started = lambda self: False
from src.ui import list_room
from src.ui.main_window import MainWindow
MainWindow._startup_load_project = lambda self: None
MainWindow._confirm_unsaved_changes = lambda self: True
win = MainWindow(); win.resize(1024, 600); win.show()
lc.open_sample(win, Path(tempfile.mkdtemp()) / "hybrid")
rows, tree = win.screen_rows, win.manuscript_editor.manuscript_tree
def settle():
    for _ in range(5): app.processEvents()
def cut(view):
    out = []
    for r in lc.Look(win).rows("screen"):
        if r.treeWidget() is view:
            view.scrollToItem(r, view.ScrollHint.PositionAtCenter); settle()   # the list scrolls (E.13)
            box = view.visualItemRect(r)
            if not view.viewport().rect().contains(box) or view.sizeHintForIndex(view.indexFromItem(r)).width() > box.width():
                out.append(r.text(0))
    return out
def whole():                                        # each of the project's rows in view at once
    tree.verticalScrollBar().setValue(0); settle()
    return all(tree.viewport().rect().contains(tree.visualItemRect(r))
               for r in lc.Look(win).rows("screen") if rows.is_projects(r))
seen = []
for size in ((1024, 600), (960, 600), (1440, 900)):
    win.resize(*size); settle()
    started = rows.is_open()
    rows.set_open(False); settle()
    tree.verticalScrollBar().setValue(0); settle()
    first = tree.visualItemRect(lc.Look(win).rows("chapter")[0])
    closed = tree.viewport().rect().contains(first)
    rows.set_open(True); settle()
    win._list_width = win.chapters_away.minimumWidth()             # dragged as narrow as it goes
    list_room._share(win); settle()
    narrow = rows.button.width() >= rows.button.sizeHint().width() and \
        rows.me.sidebar_toggle_btn.width() >= rows.me.sidebar_toggle_btn.sizeHint().width()
    least = win.chapters_away.width()
    win._list_width = 250
    list_room._share(win); settle()
    seen.append(dict(size=size, window=[win.width(), win.height()], started=started, first=closed,
                     cut=cut(tree), narrow=narrow, least=least, eyebrow=win.manuscript_editor.chapters_head.eyebrow.isVisible(),
                     whole=whole(),
                     button=rows.button.width() >= rows.button.sizeHint().width()))
    rows.set_open(started)
print("WALKED" + json.dumps(seen), flush=True)
os._exit(0)
"""


@pytest.mark.parametrize("theme", ["light", "nocturne"])
def test_no_row_is_cut_and_a_short_window_starts_with_the_projects_rows_shut(theme, tmp_path):
    env = dict(os.environ, WRITINGAID_THEME=theme, QT_QPA_PLATFORM="offscreen", HOME=str(tmp_path))
    out = subprocess.run([sys.executable, "-c", WALK], cwd=str(ROOT), env=env, capture_output=True,
                         text=True, timeout=120)
    line = next((x for x in out.stdout.splitlines() if x.startswith("WALKED")), None)
    assert line, out.stderr[-3000:]
    for x in json.loads(line[len("WALKED"):]):
        assert x["window"] == x["size"] and x["first"] and not x["cut"] and x["button"], x
        assert x["narrow"] and x["least"] < 250 and x["eyebrow"], x
        assert not x["started"], x                                        # shut at the first start
        assert x["whole"] or x["size"][1] < 700, x


# ── Nothing is stored in a project ─────────────────────────────────────

@pytest.mark.parametrize("name", ["hybrid", "novel_novellas", "novel_plain"])
def test_a_project_from_before_is_byte_for_byte_after_every_row(app, main_window, tmp_path, name):
    from src.models.project import WriterProject
    win = main_window
    shutil.copytree(BEFORE_J / name, tmp_path / name)
    path = next((tmp_path / name).glob("*.writerproj"))
    saved = []                                     # Revise writes its own readings, either way
    for by_row in (False, True):
        p = win.current_project = WriterProject.load_project(str(path))
        win._load_project_into_ui()
        from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
        _settle(app)
        for key in [r.data(0, mt.SCOPE) for r in lc.Look(win).rows("screen")]:
            if by_row:
                _click(win, _row(win, key))
            elif key in SCREEN:
                sg.show(win, getattr(win, SCREEN[key]))
            _settle(app)
        win.manuscript_editor._flush_current_chapter()
        p.save_project(str(path))
        _bg.wait_all(10000)                        # Revise's readings written, not half way (20 Dec)
        saved.append((_unstamped(path), sorted(f.name for f in path.parent.iterdir())))
    assert saved[0] == saved[1]


def test_tabs_not_drawn_take_no_room(app, main_window):  # noqa: F811
    """E.11: Qt adds a hidden tab bar to the least height; it is none now, and
    back when the tabs are."""
    tabs, lines = main_window.tab_widget, main_window.screen_lines
    stack = next(s for s in tabs.children() if s.inherits("QStackedWidget"))

    def over():
        return tabs.minimumSizeHint().height() - stack.minimumSizeHint().height()
    assert over() < 8                                      # a border, no bar
    lines.set_drawn(True)
    try:
        assert over() > 20
    finally:
        lines.set_drawn(False)
    assert over() < 8                                      # a border, no bar
