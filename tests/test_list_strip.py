"""‹ List, List › and the room for the list, a screen and the side panel
(E.2; docs/publishing/simple_layout.md, dangers 4 and 16)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))

from test_layout_capabilities import app, lc, main_window  # noqa: E402,F401

from src.ui import layout_words as words, list_room, list_strip  # noqa: E402

AWAY = ("story_planning_widget", "characters_widget", "worldbuilding_widget", "prose_profile_widget",
        "image_generator", "grader_widget", "agent_manager", "video_studio_widget")


def _settle(app, n=4):
    for _ in range(n):
        app.processEvents()


def _open(win, tmp_path):
    lc.open_sample(win, tmp_path / "hybrid")
    return win.manuscript_editor


def test_list_button_is_at_the_lists_head_and_not_on_the_ribbon(app, main_window, tmp_path):
    me = _open(main_window, tmp_path)
    btn, ce = me.sidebar_toggle_btn, me.current_chapter_editor
    assert me.chapters_head.isAncestorOf(btn) and btn.isVisible()
    assert not ce.write_ribbon.isAncestorOf(btn) and not me.write_header.isAncestorOf(btn)
    assert btn.text() == words.LIST_SHUT == "‹ List"
    assert btn.toolTip().startswith("List: ") and btn.accessibleName() == "List"
    assert btn.width() >= btn.sizeHint().width()
    assert me.list_strip.button.text() == words.LIST_OPEN == "List ›"
    assert me.list_strip.button.toolTip().startswith("List: ")
    assert me.current_chapter_editor.status_line.isVisible()           # the total, in one text (E.9)


def test_the_one_caller_of_toggle_sidebar_closes_and_opens_it(app, main_window, tmp_path):
    from src.ui import ui_kit
    me = _open(main_window, tmp_path)
    assert all("ManuscriptEditor" in c or "list_strip" in c for c in lc.callers()["_toggle_sidebar"])
    me.sidebar_toggle_btn.click()
    assert me.left_panel.isHidden() and main_window.chapters_away.isHidden()
    assert me.list_strip.isVisible()
    assert str(ui_kit._settings().value(list_strip.OPEN_KEY)) == "false"
    line = next(x for x in lc.json.loads(lc.LINES.read_text(encoding="utf-8"))["lines"]
                if x["id"] == "widget:write:sidebar_toggle_btn")
    assert lc.reachable(main_window, line) == lc.IN_VIEW               # List › opens what holds it
    me.list_strip.button.click()
    assert me.left_panel.isVisible() and me.list_strip.isHidden()
    assert str(ui_kit._settings().value(list_strip.OPEN_KEY)) == "true"


def test_hidden_by_anything_else_the_strip_still_comes(app, main_window, tmp_path):
    me = _open(main_window, tmp_path)
    me.left_panel.setVisible(False)
    assert me.list_strip.isVisible() and main_window.chapters_away.isHidden()
    me.left_panel.setVisible(True)
    assert me.list_strip.isHidden() and main_window.chapters_away.isVisible()


def test_closed_at_the_last_use_the_strip_is_there_at_start(app, request):
    list_strip.remember(False)
    win = request.getfixturevalue("main_window")
    me = win.manuscript_editor
    assert me.left_panel.isHidden() and me.list_strip.isVisible()
    me.list_strip.button.click()
    assert me.left_panel.isVisible() and me.left_panel.parentWidget() is win.chapters_away


def test_an_unreadable_setting_means_open(monkeypatch):
    from src.ui import ui_kit

    def broken():
        raise OSError("no settings")
    monkeypatch.setattr(ui_kit, "_settings", broken)
    assert list_strip.wanted_open()
    list_strip.remember(False)                                         # says so, raises nothing


def test_it_cannot_be_dragged_to_nothing(app, main_window):
    split = main_window.main_splitter
    assert not split.isCollapsible(split.indexOf(main_window.chapters_away))
    assert not split.isCollapsible(split.indexOf(main_window.manuscript_editor.list_strip))


def test_no_room_for_both_the_one_opened_last_wins(app, main_window, tmp_path):
    from src.ui import screen_groups as sg
    win, me = main_window, _open(main_window, tmp_path)
    side = win.chat_side
    for name in AWAY:
        win.resize(960, 600)                     # 960: in Light all three fit at 1024
        sg.show(win, getattr(win, name))
        _settle(app)
        side.hide_chat()
        if me.left_panel.isHidden():
            me.list_strip.button.click()
        _settle(app)
        side.show_chat()
        _settle(app)
        assert side.box.isVisible() and me.left_panel.isHidden() and me.list_strip.isVisible(), name
        me.list_strip.button.click()
        _settle(app)
        assert me.left_panel.isVisible() and side.box.isHidden(), name
        side.toggle_panel()                      # Ctrl+\\
        _settle(app)
        assert side.box.isVisible() and me.left_panel.isHidden(), name
        win.resize(1440, 900)                    # wide again: nothing opens by itself
        _settle(app)
        assert me.left_panel.isHidden(), name
        assert list_strip.wanted_open()          # closed to make room is not remembered


def test_with_no_part_open_the_rule_is_the_same(app, main_window):
    from src.ui import screen_groups as sg
    win, me, side = main_window, main_window.manuscript_editor, main_window.chat_side
    win.resize(960, 600)
    sg.show(win, win.characters_widget)
    _settle(app)
    assert me.left_panel.isVisible() and side.box.isHidden()           # come to with both: the list stays
    side.toggle_panel()
    _settle(app)
    assert side.box.isVisible() and me.left_panel.isHidden()


def test_never_on_write(app, main_window, tmp_path):
    win, me = main_window, _open(main_window, tmp_path)
    win.resize(960, 600)
    me.current_chapter_editor._show_right_panel()
    _settle(app)
    assert me.left_panel.isVisible() and me.current_chapter_editor.right_panel.isVisible()
    list_room.settle(win, list_room.PANEL)
    assert me.left_panel.isVisible() and me.current_chapter_editor.right_panel.isVisible()


def test_the_width_the_writer_gave_it_is_kept(app, main_window, tmp_path):
    from src.ui import screen_groups as sg
    win, me = main_window, _open(main_window, tmp_path)
    split, box = win.main_splitter, win.chapters_away
    sizes = split.sizes()
    at = split.indexOf(box)
    sizes[at + 1] += sizes[at] - 180
    sizes[at] = 180
    split.setSizes(sizes)
    split.splitterMoved.emit(180, at + 1)        # what a drag sends
    for name in AWAY[:3] + ("manuscript_editor",):
        sg.show(win, getattr(win, name))
        _settle(app)
        assert box.width() == 180, name
    me.sidebar_toggle_btn.click()
    me.list_strip.button.click()
    _settle(app)
    assert box.width() == 180


def test_write_on_its_own_has_a_strip_too(app):
    from src.ui.manuscript_editor import ManuscriptEditor
    me = ManuscriptEditor()
    me.resize(1000, 600)
    me.show()
    try:
        me.sidebar_toggle_btn.click()
        assert me.left_panel.isHidden() and me.list_strip.isVisible()
        me.list_strip.button.click()
        assert me.left_panel.isVisible() and me.list_strip.isHidden()
    finally:
        me.close()
        me.deleteLater()
        app.processEvents()
