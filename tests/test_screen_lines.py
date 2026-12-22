"""The main tabs on two lines (the writer's request of 11 Dec, decision 37):
the project's (its name, then Characters · World · Prose Profile · Visuals)
above the open subproject's (its name, then Write · Plot · Revise · Publish
· Studio). Plot is on the subproject's line and still shows the shared plot
until J.5 and J.6. Every screen is still reached by its tab, its old number,
``screen_groups.show`` and right-click → its own window; nothing is removed.

Written before the code.
"""

import os
import shutil
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))

from PyQt6.QtWidgets import QMainWindow, QMessageBox, QTabWidget, QWidget  # noqa: E402

from src.ui import screen_groups as sg  # noqa: E402
from src.ui import screen_lines as sl  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_j"

OLD = [("write", "manuscript_editor", "✍️ Write"), ("plot", "story_planning_widget", "📖 Plot"),
       ("characters", "characters_widget", "👥 Characters"),
       ("world", "worldbuilding_widget", "🌍 World"),
       ("attributions", "attributions_tab", "📚 Attributions"),
       ("visuals", "image_generator", "🎨 Visuals"),
       ("prose_profile", "prose_profile_widget", "🎯 Prose Profile"),
       ("critique", "grader_widget", "📊 Critique"),
       ("video_studio", "video_studio_widget", "🎬 Video Studio"),
       ("publishing", "agent_manager", "📧 Publishing")]
LINE_1 = ["👥 Characters", "🌍 World", "🎯 Prose Profile", "🎨 Visuals"]
LINE_2 = ["✍️ Write", "📖 Plot", "📊 Revise", "📧 Publish", "🎬 Studio"]


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _no_boxes(monkeypatch):
    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(
            lambda *a, **k: pytest.fail("a message box was shown")))


class _Sub:
    def __init__(self, sid, name):
        self.id, self.name = sid, name


class _Manuscript:
    def __init__(self, title):
        self.title = title


class _Project:
    """Only what the names read."""

    def __init__(self, name="Teller County", subs=(), active=None, main="The Long Road"):
        self.name = name
        self.subprojects = [_Sub(i, n) for i, n in subs]
        self.active_subproject_id = active
        self._main = _Manuscript(main)

    def get_active_subproject(self):
        return next((s for s in self.subprojects if s.id == self.active_subproject_id), None)

    def get_main_manuscript(self):
        return self._main


def _shell(app, project=None):
    """A main window holding the ten tabs as the main window adds them,
    grouped, with the two lines over them."""
    win = QMainWindow()
    win.current_project = project
    win.tab_widget = QTabWidget()
    for key, attr, label in OLD:
        w = QWidget()
        w.setObjectName(key)
        setattr(win, attr, w)
        win.tab_widget.addTab(w, label)
    sg.install(win)
    holder = sl.install(win)
    win.setCentralWidget(holder)
    win.resize(1200, 800)
    win.show()
    app.processEvents()
    return win


def _close(win):
    sg.bring_all_back(win)
    win.close()
    win.deleteLater()


def _line_1(win):
    bar = win.screen_lines.bar
    return [bar.tabText(i) for i in range(bar.count()) if bar.isTabVisible(i)]


def _line_2(win):
    bar = win.tab_widget.tabBar()
    return [bar.tabText(i) for i in range(bar.count()) if bar.isTabVisible(i)]


def _chosen_1(win):
    bar = win.screen_lines.bar
    i = bar.currentIndex()
    return bar.tabText(i) if i >= 0 and bar.isTabVisible(i) else None


def _chosen_2(win):
    bar = win.tab_widget.tabBar()
    i = bar.currentIndex()
    return bar.tabText(i) if i >= 0 and bar.isTabVisible(i) else None


# ── The two lines ────────────────────────────────────────────────────

def test_the_projects_screens_are_on_line_one_and_the_subprojects_on_line_two(app):
    win = _shell(app, _Project())
    assert _line_1(win) == LINE_1
    assert _line_2(win) == LINE_2
    lines = win.screen_lines
    assert lines.row.geometry().bottom() < win.tab_widget.geometry().top() + 1   # line 1 above
    assert win.tab_widget.cornerWidget(sg.Qt.Corner.TopLeftCorner) is lines.sub_name
    assert win.tab_widget.count() == 9                          # the same pages, one each
    _close(win)


def test_one_line_shows_a_chosen_tab_at_a_time(app):
    win = _shell(app, _Project())
    assert _chosen_2(win) == "✍️ Write" and _chosen_1(win) is None      # it starts on Write
    bar = win.screen_lines.bar
    bar.setCurrentIndex(_line_1(win).index("🌍 World") + 1)              # click World
    app.processEvents()
    assert sg.current_screen(win) is win.worldbuilding_widget
    assert win.worldbuilding_widget.isVisibleTo(win)
    assert _chosen_1(win) == "🌍 World" and _chosen_2(win) is None
    win.tab_widget.tabBar().setCurrentIndex(1)                          # click Plot
    app.processEvents()
    assert sg.current_screen(win) is win.story_planning_widget
    assert _chosen_1(win) is None and _chosen_2(win) == "📖 Plot"
    _close(win)


@pytest.mark.parametrize("key,attr,_label", OLD)
def test_every_screen_is_reached_by_name_and_its_line_follows(app, key, attr, _label):
    win = _shell(app, _Project())
    widget = getattr(win, attr)
    sg.show(win, widget)
    app.processEvents()
    assert sg.current_screen(win) is widget and widget.isVisibleTo(win)
    if key in sl.PROJECT_LINE:
        assert _chosen_1(win) is not None and _chosen_2(win) is None
    else:
        assert _chosen_1(win) is None and _chosen_2(win) is not None
    _close(win)


@pytest.mark.parametrize("old", range(10))
def test_old_tab_numbers_still_open_the_screen_they_meant(app, old):
    win = _shell(app, _Project())
    win.screen_groups.show_old_tab(old)
    assert sg.current_screen(win) is getattr(win, OLD[old][1])
    _close(win)


def test_a_project_screen_goes_into_its_own_window_from_line_one(app, monkeypatch):
    from PyQt6.QtWidgets import QMenu
    win = _shell(app, _Project())
    menus = []
    monkeypatch.setattr(QMenu, "exec", lambda self, *a, **k: menus.append(self))
    bar = win.screen_lines.bar
    world = _line_1(win).index("🌍 World") + 1
    win.screen_lines._menu(bar.tabRect(world).center())
    assert [a.text() for a in menus[-1].actions()] == ["Open “World” in Its Own Window"]
    menus[-1].actions()[0].trigger()
    unit = win.screen_groups.screens["world"]
    assert unit.is_out and win.worldbuilding_widget.window() is unit.window
    win.screen_lines._menu(bar.tabRect(world).center())
    assert [a.text() for a in menus[-1].actions()] == ["Bring “World” Back"]
    menus[-1].actions()[0].trigger()
    assert not unit.is_out and win.worldbuilding_widget.window() is win
    _close(win)


# ── The names ────────────────────────────────────────────────────────

def test_a_project_with_one_manuscript_shows_its_name_and_no_subprojects_name(app):
    win = _shell(app, _Project())
    lines = win.screen_lines
    assert lines.project_name.text() == "Teller County" and lines.project_name.isVisibleTo(win)
    assert lines.sub_name.text() == ""                        # one manuscript: no second name
    assert lines.sub_name.width() == lines.project_name.width()     # the room kept blank
    bar1 = lines.bar
    first_1 = bar1.mapTo(win, bar1.tabRect(1).topLeft()).x()
    bar2 = win.tab_widget.tabBar()
    first_2 = bar2.mapTo(win, bar2.tabRect(0).topLeft()).x()
    assert abs(first_1 - first_2) <= 2                         # the tabs start in one column
    _close(win)


def test_the_open_subprojects_name_heads_line_two(app):
    project = _Project(subs=[("p1", "Night Shift (podcast)")], active=None)
    win = _shell(app, project)
    lines = win.screen_lines
    assert lines.sub_name.text() == "The Long Road" and lines.sub_name.isVisibleTo(win)
    project.active_subproject_id = "p1"
    sl.refresh(win)
    assert lines.sub_name.text() == "Night Shift (podcast)"
    assert lines.sub_name.width() == lines.project_name.width()
    assert lines.sub_name.property("kind_words_skip") is True    # a name: never relabelled
    assert lines.project_name.property("kind_words_skip") is True
    _close(win)


def test_no_project_open_shows_no_names(app):
    win = _shell(app, None)
    lines = win.screen_lines
    assert not lines.project_name.isVisibleTo(win) and not lines.sub_name.isVisibleTo(win)
    assert _line_1(win) == LINE_1 and _line_2(win) == LINE_2       # the tabs are there
    _close(win)


def test_a_long_name_is_elided_not_widening_the_window(app):
    name = "The Pier at the End of the Longest Night of the Whole Year, a Tale"
    win = _shell(app, _Project(name=name))
    label = win.screen_lines.project_name
    assert label.width() <= sl.NAME_W
    assert label.toolTip().startswith(name)
    _close(win)


# ── Never lose a tab ─────────────────────────────────────────────────

def test_if_the_lines_cannot_be_built_the_tabs_stay_on_one_line(app, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("no")
    monkeypatch.setattr(sl.Lines, "refresh", boom)
    win = QMainWindow()
    win.current_project = None
    win.tab_widget = QTabWidget()
    for key, attr, label in OLD:
        w = QWidget()
        setattr(win, attr, w)
        win.tab_widget.addTab(w, label)
    sg.install(win)
    assert sl.install(win) is None
    win.setCentralWidget(win.tab_widget)
    bar = win.tab_widget.tabBar()
    assert all(bar.isTabVisible(i) for i in range(bar.count()))
    assert win.tab_widget.count() == 9
    _close(win)


# ── The real main window ─────────────────────────────────────────────

@pytest.fixture
def main_window(app, monkeypatch):
    import pwd
    if Path.home() == Path(pwd.getpwuid(os.getuid()).pw_dir):
        pytest.skip("needs HOME set to a scratch folder (the main window reads settings)")
    import src.utils.proofing as pf
    monkeypatch.setattr(pf.LanguageToolEngine, "ensure_started", lambda self: False)
    from PyQt6.QtWidgets import QToolTip
    from src.ui.main_window import MainWindow
    monkeypatch.setattr(QMessageBox, "question", staticmethod(
        lambda *a, **k: QMessageBox.StandardButton.No))
    style, tips = app.styleSheet(), QToolTip.palette()
    monkeypatch.setattr(MainWindow, "_startup_load_project", lambda self: None)
    monkeypatch.setattr(MainWindow, "_confirm_unsaved_changes", lambda self: True)
    win = MainWindow()
    win.resize(1280, 800)
    win.show()
    app.processEvents()
    yield win
    sg.bring_all_back(win)
    for timer in ("_autosave_timer", "_video_studio_autosave_timer"):
        try:
            getattr(win, timer).stop()
        except Exception:
            pass
    from src.ui import background
    background.wait_all(10000)
    win.hide()
    win.deleteLater()
    app.processEvents()
    app.setStyleSheet(style)
    QToolTip.setPalette(tips)


def test_the_main_window_has_both_lines_and_the_names_follow_a_switch(app, main_window,
                                                                      tmp_path):
    import re
    from src.models.project import WriterProject
    win = main_window
    lines = win.screen_lines
    assert lines.holder.parent() is win.main_splitter
    assert [sg._plain_name(t) for t in _line_1(win)] == ["Characters", "World",
                                                         "Prose Profile", "Visuals"]
    assert [sg._plain_name(t) for t in _line_2(win)] == ["Write", "Plot", "Revise",
                                                         "Publish", "Studio"]
    shutil.copytree(BEFORE / "hybrid", tmp_path / "hybrid")
    path = next((tmp_path / "hybrid").glob("*.writerproj"))
    win.current_project = p = WriterProject.load_project(str(path))
    win._load_project_into_ui()
    app.processEvents()
    assert lines.project_name.text() == p.name
    # E.2b: both lines are built, follow as ever, and are not drawn.
    assert not lines.drawn and not lines.row.isVisibleTo(win)
    assert not win.tab_widget.tabBar().isVisibleTo(win) and not lines.sub_name.isVisibleTo(win)
    sp = p.subprojects[0]
    win.manuscript_editor.switch_subproject(sp.id)
    app.processEvents()
    assert lines.sub_name.text() == sp.name
    win.manuscript_editor.switch_subproject(None)
    app.processEvents()
    p.save_project(str(path))              # as the app saves it after a switch (word totals)
    before = path.read_bytes()
    # Every screen still lands, and its line follows.
    for key, attr, _ in OLD:
        sg.show(win, getattr(win, attr))
        app.processEvents()
        assert sg.current_screen(win) is getattr(win, attr)
        assert (_chosen_1(win) is not None) == (key in sl.PROJECT_LINE)
    # The lines write nothing: it saves as before but for its stamps (rule 11).
    sg.show(win, win.manuscript_editor)
    from src.ui import background
    background.wait_all(10000)
    p.save_project(str(path))

    def unstamped(data):
        data = re.sub(rb',\n  "updated_at": "[^"]*"\n}\s*$', b"\n}", data)
        return re.sub(rb'"last_updated": "[^"]*"', b'"last_updated": ""', data)
    assert unstamped(path.read_bytes()) == unstamped(before)


def test_a_renamed_project_screen_is_renamed_on_line_one(app):
    """A true story calls Characters "People" (F.9): line 1 says so too."""
    win = _shell(app, _Project())
    sl.retitle(win, "characters", "👥 People", "People")
    assert _line_1(win)[0] == "👥 People"
    sl.retitle(win, "nothing", "x")                             # an unknown screen: nothing
    assert _line_1(win)[1:] == LINE_1[1:]
    _close(win)
