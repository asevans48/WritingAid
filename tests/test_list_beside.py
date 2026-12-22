"""The list beside every screen, in both themes, at every width (E.2;
docs/publishing/simple_layout.md, *The list is the way round*). The walk runs
once in a process of its own for each theme, as the theme is chosen at start.
"""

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

ROOT = Path(__file__).resolve().parent.parent
SCREENS = ("manuscript_editor", "story_planning_widget", "characters_widget", "worldbuilding_widget",
           "prose_profile_widget", "image_generator", "grader_widget", "agent_manager",
           "video_studio_widget")
SIZES = ((1440, 900), (1280, 800), (1279, 800), (1024, 600),
         (960, 600))                     # 1440 × 900 at 150%

WALK = """
import json, os, sys, tempfile
from pathlib import Path
theme = os.environ["WRITINGAID_THEME"]
sys.path[:0] = ["scripts", "tests", "."]
import conftest                                  # every setting in a scratch folder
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
from src.ui import list_room, list_strip, screen_groups as sg
from src.ui.main_window import MainWindow
MainWindow._startup_load_project = lambda self: None
MainWindow._confirm_unsaved_changes = lambda self: True
win = MainWindow(); win.resize(1440, 900); win.show(); app.processEvents()
lc.open_sample(win, Path(tempfile.mkdtemp()) / "hybrid")
me, side, split = win.manuscript_editor, win.chat_side, win.main_splitter
panel, box, strip = me.left_panel, win.chapters_away, me.list_strip
tree = id(me.manuscript_tree)
def settle():
    for _ in range(5): app.processEvents()
def look(name, size):
    screen = split.widget(split.indexOf(box) + 1)
    return dict(screen=name, size=size, nocturne=ui_theme.is_nocturne(), window=[win.width(), win.height()],
        at=panel.mapTo(win, panel.rect().topLeft()).x() if panel.isVisible() else None,
        same=panel.parentWidget() is box and id(me.manuscript_tree) == tree,
        list=panel.isVisible(), width=box.width() if box.isVisible() else 0,
        strip=strip.isVisible() and strip.button.width() >= strip.button.sizeHint().width()
              and strip.mapTo(win, strip.rect().topLeft()).x() == 0,
        panel=side.box.isVisible(), screen_width=screen.width(),
        least=screen.minimumSizeHint().width())
seen = []
for size in SIZES:
    sg.show(win, me); win.resize(*size); settle()
    for name in SCREENS:
        sg.show(win, getattr(win, name)); settle()
        seen.append(look(name, size))
        me.sidebar_toggle_btn.click(); settle()
        seen.append(dict(look(name, size), shut=True))
        strip.button.click(); settle()
        seen.append(dict(look(name, size), again=True))
print("WALKED" + json.dumps(seen), flush=True)
os._exit(0)
"""


@pytest.fixture(scope="module", params=["light", "nocturne"])
def walked(request, tmp_path_factory):
    theme = request.param
    env = dict(os.environ, WRITINGAID_THEME=theme, QT_QPA_PLATFORM="offscreen",
               HOME=str(tmp_path_factory.mktemp("home")))
    code = f"SCREENS, SIZES = {SCREENS!r}, {SIZES!r}\n" + WALK
    out = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT), env=env,
                         capture_output=True, text=True, timeout=240)
    line = next((x for x in out.stdout.splitlines() if x.startswith("WALKED")), None)
    assert line, out.stderr[-3000:]
    return theme, json.loads(line[len("WALKED"):])


def test_the_list_is_beside_every_screen_at_every_width(walked):
    theme, seen = walked
    opened = [x for x in seen if not x.get("shut")]
    assert len(opened) == 2 * len(SCREENS) * len(SIZES)
    for x in opened:
        assert x["nocturne"] == (theme == "nocturne")
        assert x["window"] == list(x["size"]), x                       # it fits: the window did not grow
        assert x["list"] and x["same"] and x["at"] == 0 and not x["strip"], x
    assert len({x["width"] for x in opened}) == 1                      # one width, on every screen
    assert opened[0]["width"] <= 250


def test_closed_it_leaves_the_strip_on_every_screen(walked):
    shut = [x for x in walked[1] if x.get("shut")]
    assert len(shut) == len(SCREENS) * len(SIZES)
    for x in shut:
        assert x["strip"] and not x["list"], x


def test_no_screen_is_left_too_narrow(walked):
    for x in walked[1]:
        assert x["screen_width"] >= x["least"], x
        if x["panel"] and x["list"] and x["screen"] != "manuscript_editor":
            assert x["screen_width"] >= 420, x


# ── In the running window ──────────────────────────────────────────────

def _settle(app, n=4):
    for _ in range(n):
        app.processEvents()


def test_a_part_chosen_away_from_write_opens_on_write(app, main_window, tmp_path):
    from src.ui import manuscript_tree as mt, screen_groups as sg
    win = main_window
    lc.open_sample(win, tmp_path / "hybrid")
    me = win.manuscript_editor
    sg.show(win, win.characters_widget)
    _settle(app)
    part = lc.Look(win).rows("chapter")[1]
    tree = me.manuscript_tree
    tree.setCurrentItem(part)
    tree.itemClicked.emit(part, 0)
    _settle(app)
    assert me.current_chapter_editor.chapter.id == part.data(0, mt.CHAPTER)
    assert sg.current_screen(win) is me                                # E.2b: a part is Write
    tree.itemDoubleClicked.emit(part, 0)
    _settle(app)
    assert sg.current_screen(win) is me


def test_the_list_stays_in_the_main_window_whatever_is_out(app, main_window, tmp_path):
    from src.ui import screen_groups as sg
    win = main_window
    lc.open_sample(win, tmp_path / "hybrid")
    me = win.manuscript_editor
    for out in (win.characters_widget, me):
        unit = win.screen_groups.screen_unit(out)
        sg.show(win, out)
        win.screen_groups.detach(unit)
        _settle(app)
        assert out.window() is not win
        assert me.left_panel.window() is win and me.left_panel.isVisible()
        me._toggle_sidebar()
        assert me.list_strip.isVisible() and me.list_strip.window() is win
        me.list_strip.button.click()
        assert me.left_panel.isVisible()
        sg.bring_all_back(win)
        _settle(app)
        assert me.left_panel.parentWidget() is win.chapters_away


def test_split_view_still_shares_the_page(app, main_window, tmp_path):
    from PyQt6.QtWidgets import QWidget
    from src.ui import list_room
    lc.open_sample(main_window, tmp_path / "hybrid")
    me = main_window.manuscript_editor
    beside = QWidget()
    me._write_splitter.addWidget(beside)
    list_room.share_split(me, beside)
    _settle(app)
    page, draft = me.editor_container.width(), beside.width()
    assert page > draft > 300
    beside.setParent(None)
    beside.deleteLater()


@pytest.mark.parametrize("name", ["hybrid", "novel_novellas", "novel_plain"])
def test_a_project_from_before_is_byte_for_byte_after_the_list_is_used(app, main_window, tmp_path, name):
    """Saved from the window untouched, then again after the list was closed
    and opened on two screens: the same bytes, and no new file."""
    from src.models.project import WriterProject
    from src.ui import screen_groups as sg
    win, me = main_window, main_window.manuscript_editor
    shutil.copytree(BEFORE_J / name, tmp_path / name)
    path = next((tmp_path / name).glob("*.writerproj"))
    saved = []
    for use in (False, True):
        p = win.current_project = WriterProject.load_project(str(path))
        win._load_project_into_ui()
        from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
        _settle(app)
        if use:
            for screen in (win.worldbuilding_widget, me):
                sg.show(win, screen)
                me._toggle_sidebar()
                me.list_strip.button.click()
                _settle(app)
        me._flush_current_chapter()
        p.save_project(str(path))
        saved.append((_unstamped(path), sorted(f.name for f in path.parent.iterdir())))
    assert saved[0] == saved[1]
