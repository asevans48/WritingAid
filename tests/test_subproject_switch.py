"""J.3 (10 Dec, the writer): "clicking on the subproject changes the UI to
match instead of completely changing everything. the main projects
worldbuilding, characters, and encyclopedia are still relevant to each
subproject."

Written before the code. A real main window on a copy of the hybrid sample
saved before phase J (tests/fixtures/before_phase_j/hybrid: a Novel, a
Podcast and a Video series); no model runs."""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_j"

from src.models import project_kind as pk  # noqa: E402
from src.models.project import WriterProject  # noqa: E402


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
    style, tips = app.styleSheet(), QToolTip.palette()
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
    app.setStyleSheet(style)
    QToolTip.setPalette(tips)


def _copy(tmp_path, name):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _open(app, win, path):
    win.current_project = WriterProject.load_project(str(path))
    win._load_project_into_ui()
    from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
    app.processEvents()
    return win.current_project


def _unstamped(path):
    """The file's bytes but for the two stamps every save writes: the
    project's ``updated_at`` and its summary's ``last_updated`` (the main
    window regenerates the summary on each save)."""
    data = re.sub(rb',\n  "updated_at": "[^"]*"\n}\s*$', b"\n}", path.read_bytes())
    return re.sub(rb'"last_updated": "[^"]*"', b'"last_updated": ""', data)


def _scopes(p):
    """{kind: scope}: the hybrid's Novel (main), Podcast and Video series."""
    out = {pk.kind_of(p, None): None}
    for sp in p.subprojects:
        out[pk.kind_of(p, sp.id)] = sp.id
    return out


def _switch(app, win, scope):
    win.manuscript_editor.switch_subproject(scope)
    app.processEvents()


def _screens(win):
    """Every top-level screen, its group's pages, the side panel and the
    chapters list, by identity."""
    tw = win.tab_widget
    out = [id(tw.widget(i)) for i in range(tw.count())]
    for w in [tw.widget(i) for i in range(tw.count())]:
        inner = getattr(w, "inner", None)
        if inner is not None and hasattr(inner, "count"):
            out += [id(inner.widget(i)) for i in range(inner.count())]
    out += [id(win.chat_widget), id(win.manuscript_editor.left_panel),
            id(win.characters_widget), id(win.worldbuilding_widget), id(win.agent_manager),
            id(win.grader_widget)]
    return out


def test_a_switch_builds_nothing_and_keeps_the_screen_in_front(app, main_window, tmp_path):
    from src.ui import screen_groups as sg
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    scopes = _scopes(p)
    assert set(scopes) == {"novel", "podcast", "video_series"}
    sg.show(win, win.grader_widget)                      # Revise ▸ Critique
    app.processEvents()
    front, screens = sg.current_screen(win), _screens(win)
    for kind in ("podcast", "video_series", "novel"):
        _switch(app, win, scopes[kind])
        assert pk.kind_of(p) == kind
        # B.3: in a Video series the Studio's tab moves second (moved, not
        # built), so the same pages are compared, not their order.
        assert sorted(_screens(win)) == sorted(screens)
        assert sg.current_screen(win) is front


def test_characters_and_world_are_not_touched(app, main_window, tmp_path, monkeypatch):
    from src.ui import screen_groups as sg
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    scopes = _scopes(p)
    world, people = win.worldbuilding_widget, win.characters_widget
    sg.show(win, world)
    app.processEvents()
    combo = world.section_combo
    combo.setCurrentIndex(min(3, combo.count() - 1))
    app.processEvents()
    section = combo.currentIndex()
    if people.character_list.count():
        people.character_list.setCurrentRow(people.character_list.count() - 1)
    row = people.character_list.currentRow()
    touched = []
    for w, names in ((world, ("set_project", "load_data")), (people, ("set_project",))):
        for name in names:
            real = getattr(w, name)
            monkeypatch.setattr(w, name, lambda *a, _n=name, _r=real, **k:
                                (touched.append(_n), _r(*a, **k))[1])
    for kind in ("podcast", "video_series", "novel"):
        _switch(app, win, scopes[kind])
    assert touched == []
    assert combo.currentIndex() == section and people.character_list.currentRow() == row
    assert sg.current_screen(win) is world


def test_each_follower_runs_once_a_switch_and_not_for_the_same_one(app, main_window, tmp_path):
    from src.ui import subproject_switch as ss
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    scopes = _scopes(p)
    names = [name for name, _fn in ss.FOLLOWERS]
    for needed in ("attributions", "video_studio", "outline", "critique", "search_scope",
                   "title_card", "status_line", "publish_package", "publish_route",
                   "prose_chapter", "plot", "picture_plot"):       # J.6: the plot follows
        assert needed in names, needed
    ss.calls.clear()
    _switch(app, win, scopes["podcast"])
    assert all(ss.calls.get(n) == 1 for n in names), ss.calls
    # The side panel (Planner, Feedback, Companion) is the open chapter's:
    # the podcast's first episode is open, so it follows without a follower.
    ce = win.manuscript_editor.current_chapter_editor
    assert ce is not None and ce.chapter.id in {c.id for c in p.manuscript.chapters}
    _switch(app, win, scopes["podcast"])                 # clicked again: nothing
    assert all(ss.calls.get(n) == 1 for n in names), ss.calls
    _switch(app, win, scopes["novel"])
    assert all(ss.calls.get(n) == 2 for n in names), ss.calls


def test_publish_follows_without_a_visit_to_write(app, main_window, tmp_path):
    from src.ui import screen_groups as sg, submission_package_view as spv
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    scopes = _scopes(p)
    am = win.agent_manager
    sg.show(win, am)
    spv.show_in(am, True)
    app.processEvents()
    view = am.package_view
    assert view._media is None                            # the novel's submission package
    _switch(app, win, scopes["podcast"])
    assert sg.current_screen(win) is am
    assert view._media == "podcast"                       # the podcast's own package
    assert win.grader_widget.manuscript_combo.currentData() == scopes["podcast"]
    head = win.manuscript_editor.chapters_head
    assert re.search(r"\bmin\b", head.size.text())
    _switch(app, win, scopes["novel"])
    assert view._media is None and view.scope == (None if view.scope_pick.count() < 2 else
                                                  view.scope_pick.currentData())


def test_publish_out_of_sight_follows_when_shown(app, main_window, tmp_path):
    from src.ui import screen_groups as sg, submission_package_view as spv
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    scopes = _scopes(p)
    am = win.agent_manager
    sg.show(win, am)
    spv.show_in(am, True)
    app.processEvents()
    sg.show(win, win.manuscript_editor)
    app.processEvents()
    view = am.package_view
    _switch(app, win, scopes["video_series"])
    sg.show(win, am)
    app.processEvents()
    assert view._media == "video_series"


def test_a_follower_that_fails_stops_nothing(app, main_window, tmp_path, monkeypatch, capsys):
    from src.ui import subproject_switch as ss
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    scopes = _scopes(p)

    def boom(_mw):
        raise RuntimeError("a follower failed")
    first = ss.FOLLOWERS[0][0]
    monkeypatch.setattr(ss, "FOLLOWERS", [(first, boom)] + list(ss.FOLLOWERS[1:]))
    ss.calls.clear()
    _switch(app, win, scopes["podcast"])
    assert p.active_subproject_id == scopes["podcast"]
    assert all(ss.calls.get(n) == 1 for n, _fn in ss.FOLLOWERS)
    assert "a follower failed" in capsys.readouterr().out


def test_a_novel_with_no_subprojects_runs_no_follower_and_saves_byte_for_byte(app, main_window,
                                                                               tmp_path):
    from src.ui import subproject_switch as ss
    win = main_window
    path = _copy(tmp_path, "novel_plain")
    p = _open(app, win, path)
    win.manuscript_editor._flush_current_chapter()
    p.save_project(str(path))
    settled = _unstamped(path)
    side = sorted(f.name for f in path.parent.iterdir())
    ss.calls.clear()
    p = _open(app, win, path)
    win.manuscript_editor._flush_current_chapter()
    p.save_project(str(path))
    assert ss.calls == {}
    assert _unstamped(path) == settled
    assert sorted(f.name for f in path.parent.iterdir()) == side


def test_the_video_studio_note_names_the_open_manuscript():
    text = (ROOT / "src" / "data" / "chapter_move.py").read_text()
    assert "lists only the main manuscript's chapters" not in text
    assert "lists the open manuscript's chapters" in text
