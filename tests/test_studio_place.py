"""B.3: Studio second in a series (subproject_studios.md, *The tabs*).
Written before the code.

In a Video series subproject the open subproject's line reads Write ·
Studio · Plot · Revise · Publish; every other kind keeps today's order. The
tab is moved, never built again; every way to a screen still lands; a line
the writer dragged into another order is left alone."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QMainWindow, QMessageBox, QTabWidget, QWidget  # noqa: E402

from src.data import safe_store  # noqa: E402
from src.ui import screen_groups as sg  # noqa: E402
from src.ui import screen_lines as sl  # noqa: E402
from src.ui import studio_place  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_b"
FALL = "c813eea4"
RETURN = "8f435532"

OLD = [("write", "manuscript_editor", "✍️ Write"), ("plot", "story_planning_widget", "📖 Plot"),
       ("characters", "characters_widget", "👥 Characters"),
       ("world", "worldbuilding_widget", "🌍 World"),
       ("attributions", "attributions_tab", "📚 Attributions"),
       ("visuals", "image_generator", "🎨 Visuals"),
       ("prose_profile", "prose_profile_widget", "🎯 Prose Profile"),
       ("critique", "grader_widget", "📊 Critique"),
       ("video_studio", "video_studio_widget", "🎬 Video Studio"),
       ("publishing", "agent_manager", "📧 Publishing")]
TODAY = ["✍️ Write", "📖 Plot", "📊 Revise", "📧 Publish", "🎬 Studio"]
SERIES = ["✍️ Write", "🎬 Studio", "📖 Plot", "📊 Revise", "📧 Publish"]


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _no_boxes(monkeypatch):
    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(
            lambda *a, **k: QMessageBox.StandardButton.No))
    safe_store._reset_for_tests()
    yield
    safe_store._reset_for_tests()


class _Series:
    """Stands for the open subproject's kind."""
    series = False


@pytest.fixture
def kind(monkeypatch):
    k = _Series()
    monkeypatch.setattr(studio_place, "wants_series", lambda project: k.series)
    return k


def _shell(app, lines=True):
    win = QMainWindow()
    win.current_project = None
    win.tab_widget = QTabWidget()
    win.tab_widget.setMovable(True)
    for key, attr, label in OLD:
        w = QWidget()
        w.setObjectName(key)
        setattr(win, attr, w)
        win.tab_widget.addTab(w, label)
    sg.install(win)
    holder = sl.install(win) if lines else None
    win.setCentralWidget(holder or win.tab_widget)
    win.resize(1200, 800)
    win.show()
    app.processEvents()
    return win


def _close(win):
    sg.bring_all_back(win)
    win.close()
    win.deleteLater()


def _line(win):
    bar = win.tab_widget.tabBar()
    return [bar.tabText(i) for i in range(bar.count()) if bar.isTabVisible(i)]


def _pages(win):
    return [QTabWidget.widget(win.tab_widget, i) for i in range(win.tab_widget.count())]


# ── The order ──────────────────────────────────────────────────────────

def test_a_series_puts_studio_second_and_any_other_kind_keeps_todays_order(app, kind):
    win = _shell(app)
    try:
        assert _line(win) == TODAY
        assert studio_place.apply(win) is False          # already right: nothing moves
        kind.series = True
        assert studio_place.apply(win) is True
        assert _line(win) == SERIES
        assert studio_place.apply(win) is False
        kind.series = False
        assert studio_place.apply(win) is True
        assert _line(win) == TODAY
    finally:
        _close(win)


def test_the_tab_is_moved_not_built_and_the_screen_in_front_stays(app, kind):
    win = _shell(app)
    try:
        groups = win.screen_groups
        studio = groups.screens["video_studio"]
        slot, content = studio.slot, studio.content
        pages = set(map(id, _pages(win)))
        for front in (win.video_studio_widget, win.story_planning_widget, win.characters_widget):
            sg.show(win, front)
            app.processEvents()
            for series in (True, False):
                kind.series = series
                studio_place.apply(win)
                app.processEvents()
                assert sg.current_screen(win) is front
                assert win.tab_widget.currentWidget() is front
        assert set(map(id, _pages(win))) == pages
        assert studio.slot is slot and studio.content is content
        assert groups.screens["video_studio"] is studio
        assert win.tab_widget.count() == len(pages)
    finally:
        _close(win)


@pytest.mark.parametrize("series", [False, True])
def test_every_screen_is_reached_by_show_and_by_its_old_number_in_both_orders(app, kind, series):
    win = _shell(app)
    try:
        kind.series = series
        studio_place.apply(win)
        assert _line(win) == (SERIES if series else TODAY)
        for _key, attr, _label in OLD:
            widget = getattr(win, attr)
            sg.show(win, widget)
            app.processEvents()
            assert sg.current_screen(win) is widget, attr
        for old in range(10):
            widget = sg.old_tab(win, old)
            assert widget is getattr(win, OLD[old][1])
            win.screen_groups.show_old_tab(old)
            app.processEvents()
            assert sg.current_screen(win) is widget
    finally:
        _close(win)


@pytest.mark.parametrize("series", [False, True])
def test_the_studio_goes_into_its_own_window_and_comes_back_in_both_orders(app, kind, series):
    win = _shell(app)
    try:
        kind.series = series
        studio_place.apply(win)
        groups = win.screen_groups
        unit = groups.screens["video_studio"]
        groups.detach(unit)
        app.processEvents()
        assert unit.is_out
        # Out: nothing moves, whatever the kind says.
        kind.series = not series
        before = _line(win)
        assert studio_place.apply(win) is False
        assert _line(win) == before
        # Back: in its place for the kind now open.
        groups.bring_back(unit)
        app.processEvents()
        assert not unit.is_out
        assert _line(win) == (TODAY if series else SERIES)
        assert sg.current_screen(win) is win.video_studio_widget
        # Multi-Window Mode's "Create New Window" by the tab's index.
        index = win.tab_widget.indexOf(unit.slot)
        sg.detach_tab(win, index)
        app.processEvents()
        assert unit.is_out
        sg.bring_all_back(win)
        app.processEvents()
        assert not unit.is_out
    finally:
        _close(win)


def test_a_line_the_writer_dragged_into_another_order_is_left_alone(app, kind):
    win = _shell(app)
    try:
        bar = win.tab_widget.tabBar()
        bar.moveTab(1, 3)                             # Plot dragged after Publish
        dragged = _line(win)
        assert dragged not in (TODAY, SERIES)
        for series in (True, False, True):
            kind.series = series
            assert studio_place.apply(win) is False
            assert _line(win) == dragged
    finally:
        _close(win)


def test_with_one_line_of_tabs_nothing_moves(app, kind):
    win = _shell(app, lines=False)
    try:
        before = _line(win)
        kind.series = True
        assert studio_place.apply(win) is False
        assert _line(win) == before
    finally:
        _close(win)


def test_wants_series_reads_the_open_subprojects_own_kind(tmp_path):
    from src.models import project_kind as pk
    from src.models.project import WriterProject
    shutil.copytree(BEFORE / "hybrid_studio", tmp_path / "h")
    p = WriterProject.load_project(str(next((tmp_path / "h").glob("*.writerproj"))))
    assert pk.set_manuscript_kind(p, RETURN, "video_series")
    assert studio_place.wants_series(p) is False
    p.activate_subproject(RETURN)
    assert studio_place.wants_series(p) is True
    p.activate_subproject(FALL)
    assert studio_place.wants_series(p) is False
    assert studio_place.wants_series(None) is False


# ── In the main window ─────────────────────────────────────────────────

@pytest.fixture
def main_window(app, monkeypatch):
    import pwd
    if Path.home() == Path(pwd.getpwuid(os.getuid()).pw_dir):
        pytest.skip("needs HOME set to a scratch folder (the main window reads settings)")
    from PyQt6.QtWidgets import QToolTip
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
    from src.ui import background
    background.wait_all(10000)
    win.hide()
    win.deleteLater()
    app.processEvents()
    app.setStyleSheet(style)                     # the app's look put back
    QToolTip.setPalette(tips)


def _hybrid(tmp_path, series=RETURN, active=None):
    from src.models import project_kind as pk
    from src.models.project import WriterProject
    shutil.copytree(BEFORE / "hybrid_studio", tmp_path / "hybrid_studio")
    path = next((tmp_path / "hybrid_studio").glob("*.writerproj"))
    if series or active:
        p = WriterProject.load_project(str(path))
        if series:
            assert pk.set_manuscript_kind(p, series, "video_series")
        if active:
            p.activate_subproject(active)
            p.save_project(str(path))
    pk.forget()
    return path


def _open(app, win, path):
    from src.models.project import WriterProject
    win.current_project = WriterProject.load_project(str(path))
    win._load_project_into_ui()
    app.processEvents()
    return win.current_project


def _switch(app, win, scope):
    win.manuscript_editor.switch_subproject(scope)
    app.processEvents()


def test_the_line_follows_a_switch_a_change_of_kind_and_a_project_opened(app, main_window,
                                                                         tmp_path):
    from src.ui import manuscript_kind_ui
    win = main_window
    p = _open(app, win, _hybrid(tmp_path))
    sw = win.video_studio_widget
    groups = win.screen_groups
    slot = groups.screens["video_studio"].slot
    others = {k: (u.slot, u.content) for k, u in groups.screens.items()}
    assert _line(win) == TODAY
    _switch(app, win, RETURN)                        # a Video series
    assert _line(win) == SERIES
    _switch(app, win, FALL)                          # a Novel's novella
    assert _line(win) == TODAY
    _switch(app, win, RETURN)
    assert _line(win) == SERIES
    tree = win.manuscript_editor.manuscript_tree
    assert manuscript_kind_ui.choose(tree, RETURN, None, undo=False)   # Kind ▸ the project's
    app.processEvents()
    assert _line(win) == TODAY
    assert manuscript_kind_ui.choose(tree, RETURN, "video_series", undo=False)
    app.processEvents()
    assert _line(win) == SERIES
    _switch(app, win, None)
    assert _line(win) == TODAY
    # Nothing was built: the Studio, its page and every other screen are the same.
    assert win.video_studio_widget is sw and groups.screens["video_studio"].slot is slot
    assert {k: (u.slot, u.content) for k, u in groups.screens.items()} == others
    assert p is win.current_project


def test_a_project_opened_on_its_series_shows_studio_second(app, main_window, tmp_path):
    win = main_window
    _open(app, win, _hybrid(tmp_path, active=RETURN))
    assert win.current_project.active_subproject_id == RETURN
    assert _line(win) == SERIES


def test_a_novel_from_before_opens_with_todays_order_and_no_new_file(app, main_window, tmp_path):
    from src.models.project import WriterProject
    win = main_window
    shutil.copytree(BEFORE / "novel_studio", tmp_path / "n")
    path = next((tmp_path / "n").glob("*.writerproj"))
    before = path.read_bytes()
    _open(app, win, path)
    assert _line(win) == TODAY
    line = getattr(win.video_studio_widget, "own_line", None)
    assert line is not None and not line.isVisible()
    assert "Studio:" not in win.video_studio_widget._status_label.text().split(" scene")[0]
    win.current_project.save_project(str(path))
    assert not list((tmp_path / "n").glob("*.studios.json"))
    assert WriterProject.load_project(str(path)) is not None
