"""J.9: Beside, read-only (subprojects.md, *Beside, read-only*).

A real main window on copies of the projects saved before phase J
(tests/fixtures/before_phase_j); no model runs; invented text only."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_j"

from src.data import plot_links  # noqa: E402
from src.models import subproject_plots as plots  # noqa: E402
from src.models.project import (ChapterPlanning, NoteEntry, NoteSubject, PlotEvent,  # noqa: E402
                                StoryEvent, StoryPromise, Subplot, WriterProject)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _quiet_store():
    from src.data import safe_store
    safe_store._reset_for_tests()
    yield
    safe_store._reset_for_tests()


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
    from src.ui import beside_window
    beside_window.close_for(win)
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
    app.processEvents()
    return win.current_project


def _ids(p):
    fall = next(sp.id for sp in p.subprojects if sp.name == "The Fall")
    series = next(sp.id for sp in p.subprojects if sp.name != "The Fall")
    return fall, series


def _files(folder: Path):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(folder.rglob("*")) if f.is_file()}


def _items(box):
    from PyQt6.QtCore import Qt
    return [(box.itemData(i), box.itemText(i), box.itemData(i, Qt.ItemDataRole.ToolTipRole))
            for i in range(box.count())]


# ── A part of another subproject ───────────────────────────────────────

def test_a_part_of_another_subproject_is_shown_read_only(app, main_window, tmp_path):
    from src.ui import beside_window
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall, series = _ids(p)
    me = win.manuscript_editor
    open_id, title = me._current_chapter_id, win.windowTitle()
    fall_ch = p.get_subproject(fall).manuscript.chapters[0]
    fall_ch.planning = ChapterPlanning(
        outline="The caller rings at two.", events=[StoryEvent(id="b1", text="The phone rings")],
        notes=[NoteSubject(id="n", name="Private", entries=[
            NoteEntry(id="e", title="Off the record", content="Never say who called")])])
    want = (Path(p.project_path).parent / fall_ch.folder_path / "revision_001.md").read_text()
    assert want.strip()
    fall_ch.content = ""                         # as a part not yet loaded: read from its file
    bw = beside_window.show_part(win, fall, fall_ch.id)
    app.processEvents()
    assert bw.text.toPlainText() == want
    assert bw.windowTitle() == "Beside: The Fall ▸ 1. Low Tide"
    assert bw.who.currentText() == "The Fall"
    rows = _items(bw.what_box)
    assert rows[0][:2] == ("plot", "Plot")
    assert ("f1", "1. Low Tide", "Episode 1: Low Tide") in rows          # the podcast's word
    assert bw.what_box.currentData() == "f1"
    assert not bw.plan.is_open() and not bw.plan_view.isVisibleTo(bw)    # the fold, closed
    plan = bw.plan_view.toPlainText()
    assert "The caller rings at two." in plan and "The phone rings" in plan
    assert "Never say who called" not in plan and "Off the record" not in plan
    assert bw.open_btn.text() in ("Open in The Fall", "Open")
    from src.ui import ui_kit
    assert not any(b.property("main") for b in bw.findChildren(type(bw.open_btn)))
    # Nothing moved in the main window.
    assert p.active_subproject_id is None and me._current_chapter_id == open_id
    assert win.windowTitle() == title                 # not marked as changed by Beside
    assert fall_ch.content == ""                  # read from its file, not loaded into the project
    # A part of the series, in the video series' words.
    bw.who.setCurrentIndex(bw.who.findData(series))
    bw.who.activated.emit(bw.who.currentIndex())
    assert bw.what_box.currentData() == "v1"
    assert ("v1", "1. Trailer", "Video 1: Trailer") in _items(bw.what_box)
    assert ui_kit.full_text(bw.open_btn) == "Open in Night Shift: the series"


def test_the_box_refuses_typing_paste_and_drop_and_copies(app, main_window, tmp_path):
    from PyQt6.QtCore import QMimeData, QPoint, Qt
    from PyQt6.QtGui import QDropEvent
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication
    from src.ui import beside_window
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall, _series = _ids(p)
    bw = beside_window.show_part(win, fall, "f1")
    box = bw.text
    before = box.toPlainText()
    box.setFocus()
    QTest.keyClicks(box, "typed")
    QTest.keyClick(box, Qt.Key.Key_Backspace)
    assert box.toPlainText() == before and box.isReadOnly()
    QApplication.clipboard().setText("PASTED")
    box.paste()
    mime = QMimeData()
    mime.setText("DROPPED")
    assert not box.canInsertFromMimeData(mime)
    box.insertFromMimeData(mime)
    drop = QDropEvent(QPoint(5, 5).toPointF(), Qt.DropAction.CopyAction, mime,
                      Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    box.dropEvent(drop)
    assert box.toPlainText() == before and not box.acceptDrops()
    box.selectAll()
    box.copy()
    assert QApplication.clipboard().text() == before


def test_the_open_chapter_beside_itself_shows_unsaved_typing(app, main_window, tmp_path):
    from src.ui import beside_window
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    me = win.manuscript_editor
    me.manuscript_tree.open_chapter(None, "c1")
    app.processEvents()
    cid = me._current_chapter_id
    assert cid == "c1" and me.current_chapter_editor is not None
    bw = beside_window.show_part(win, None, cid)
    ed = me.current_chapter_editor.editor
    ed.setPlainText("Fresh words, not saved yet.")
    assert bw.text.toPlainText() != "Fresh words, not saved yet."
    bw.changeEvent(_activation())            # as when the writer comes to the window
    bw.redraw()
    assert bw.text.toPlainText() == "Fresh words, not saved yet."
    assert p.active_subproject_id is None and me._current_chapter_id == cid


def _activation():
    from PyQt6.QtCore import QEvent
    return QEvent(QEvent.Type.ActivationChange)


# ── A plot ─────────────────────────────────────────────────────────────

def _fall_with_a_plot(p, fall):
    own = plots.give_own(p, fall)
    own.main_plot = "A town listens to its own past."
    own.freytag_pyramid.events += [
        PlotEvent(id="f1e", title="The storm breaks", act=1, outcome="The pier is gone",
                  notes="PRIVATE plot note"),
        PlotEvent(id="f2e", title="The pier falls", act=2)]
    own.subplots.append(Subplot(id="fs1", title="The keeper's debt", description="Owed"))
    own.promises.append(StoryPromise(id="fp1", promise_type="plot", title="The pier is rebuilt"))
    return own


def test_a_plot_with_links_shows_its_items_and_from(app, main_window, tmp_path):
    from src.ui import beside_window
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall, series = _ids(p)
    _fall_with_a_plot(p, fall)
    vown = plots.give_own(p, series)
    vown.freytag_pyramid.events = [PlotEvent(id="v1e", title="The drone over the pier", act=1)]
    plot_links.link_all(p, series, fall)
    dumps = [pl.model_dump_json() for pl in plots.all_plots(p)]
    bw = beside_window.show_plot(win, series)
    words = bw.plot_view.toPlainText()
    assert bw.windowTitle() == "Beside: Night Shift: the series ▸ Plot"
    assert "The drone over the pier" in words
    assert "From The Fall" in words and "The storm breaks" in words
    assert "Outcome: The pier is gone" in words
    assert "The keeper's debt" in words and "The pier is rebuilt" in words
    assert words.index("The drone over the pier") < words.index("From The Fall")
    assert "PRIVATE plot note" not in words
    from PyQt6.QtWidgets import QAbstractButton
    assert [b.objectName() for b in bw.findChildren(QAbstractButton)
            if b.isVisibleTo(bw)] == ["besideOpen"]                    # no card has an action
    # The Fall's own plot, with its summary.
    bw.who.setCurrentIndex(bw.who.findData(fall))
    bw.who.activated.emit(bw.who.currentIndex())
    words = bw.plot_view.toPlainText()
    assert "A town listens to its own past." in words and "From" not in words
    assert [pl.model_dump_json() for pl in plots.all_plots(p)] == dumps
    assert p.active_subproject_id is None


def test_a_sharing_subproject_shows_the_plot_it_shares(app, main_window, tmp_path):
    from src.ui import beside_window
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall, _series = _ids(p)
    plots.plot_of(p, None).freytag_pyramid.events.append(PlotEvent(id="m1", title="Main event"))
    bw = beside_window.show_plot(win, fall)
    words = bw.plot_view.toPlainText()
    assert "The Fall shares Night Shift's plot." in words and "Main event" in words


def test_a_linked_card_shows_beside(app, main_window, tmp_path):
    from PyQt6.QtWidgets import QAbstractButton
    from src.ui import beside_window, plot_links_ui
    from src.ui import screen_groups as sg
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall, _series = _ids(p)
    _fall_with_a_plot(p, fall)
    plot_links.link_all(p, None, fall)
    sg.show(win, win.story_planning_widget)
    app.processEvents()
    plot_links_ui.refresh(win)
    [group] = plot_links_ui.groups(win.story_planning_widget.plot_manager)
    beside = [b for b in group.findChildren(QAbstractButton) if b.objectName() == "linkedBeside"]
    assert len(beside) == 4 and all(b.isEnabled() for b in beside)
    assert "Not built yet" not in beside[0].toolTip()
    beside[1].click()
    bw = beside_window.window_of(win)
    assert bw is not None and bw.isVisible()
    assert bw.who.currentData() == fall and bw.what_box.currentData() == "plot"
    assert bw.item == ("events", "f2e")
    assert p.active_subproject_id is None


# ── Nothing is written ─────────────────────────────────────────────────

def test_every_file_is_unchanged_after_browsing_everything(app, main_window, tmp_path):
    from src.ui import beside_window
    win = main_window
    path = _copy(tmp_path, "hybrid")
    p = _open(app, win, path)
    timer = getattr(win, "_autosave_timer", None)
    if timer is not None:
        timer.stop()
    folder = path.parent
    before = _files(folder)
    title = win.windowTitle()
    bw = None
    for scope, ms in p.iter_manuscripts():
        bw = beside_window.show_plot(win, scope)
        app.processEvents()
        for ch in ms.chapters:
            bw = beside_window.show_part(win, scope, ch.id)
            bw.plan.set_open(True)
            bw.changeEvent(_activation())
            app.processEvents()
    beside_window.saved(win)
    bw.close()
    app.processEvents()
    assert beside_window.window_of(win) is None
    assert _files(folder) == before
    assert win.windowTitle() == title
    assert p.active_subproject_id is None


# ── What has gone ──────────────────────────────────────────────────────

def test_parts_renamed_moved_deleted_and_a_subproject_dropped(app, main_window, tmp_path):
    from src.ui import beside_window
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall, series = _ids(p)
    ms = p.get_subproject(fall).manuscript
    bw = beside_window.show_part(win, fall, "f2")
    ms.chapters[1].title = "The Call Log, again"                # renamed
    bw.redraw()
    assert bw.windowTitle() == "Beside: The Fall ▸ 2. The Call Log, again"
    assert ("f2", "2. The Call Log, again", "Episode 2: The Call Log, again") in _items(bw.what_box)
    moved = ms.chapters.pop(1)                                   # moved to the series
    p.get_subproject(series).manuscript.chapters.append(moved)
    bw.redraw()
    assert bw.said.isVisibleTo(bw)
    assert bw.said.text() == ("“The Call Log, again” is no longer in The Fall: it is in "
                              "Night Shift: the series now.")
    assert "f2" not in [r[0] for r in _items(bw.what_box)] and bw.what_box.currentIndex() == -1
    assert not bw.open_btn.isEnabled()
    p.get_subproject(series).manuscript.chapters.remove(moved)  # deleted
    bw.redraw()
    assert bw.said.text() == "“The Call Log, again” is no longer in The Fall."
    bw.show_part(fall, "f1")
    p.subprojects = [sp for sp in p.subprojects if sp.id != fall]   # dropped
    bw.redraw()
    assert bw.said.text() == "The Fall is no longer in the project."
    assert fall not in [r[0] for r in _items(bw.who)] and bw.who.currentIndex() == -1
    assert _items(bw.what_box) == [] and bw.isVisible()


# ── One window; Open in… ───────────────────────────────────────────────

def test_one_window_for_two_requests_and_open_in(app, main_window, tmp_path):
    from src.ui import beside_window
    from src.ui import screen_groups as sg
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall, _series = _ids(p)
    one = beside_window.show_part(win, fall, "f1")
    two = beside_window.show_plot(win, None)
    assert one is two and two.what == "plot" and two.who.currentData() == "main"
    two.show_part(fall, "f2")
    assert two.open_in()
    app.processEvents()
    assert p.active_subproject_id == fall
    assert win.manuscript_editor._current_chapter_id == "f2"
    assert sg.current_screen(win) is win.manuscript_editor
    two.show_plot(None)
    assert two.open_in()
    app.processEvents()
    assert p.active_subproject_id is None
    assert sg.current_screen(win) is win.story_planning_widget


def test_the_sidebar_menus(app, main_window, tmp_path):
    from src.ui import beside_window
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall, _series = _ids(p)
    tree = win.manuscript_editor.manuscript_tree
    # A subproject's right-click: Show its plot beside.
    menu, actions = tree.manuscript_menu(fall)
    act = next(a for a in menu.actions() if a.text() == "Show its plot beside")
    actions[act]()
    bw = beside_window.window_of(win)
    assert bw.who.currentData() == fall and bw.what == "plot"
    # A part of another subproject: a short menu, nothing switches.
    seen = []

    def choose(m):
        seen.append([a.text() for a in m.actions() if not a.isSeparator()])
        return m.actions()[0]
    from PyQt6.QtCore import QPoint
    assert beside_window.other_part_menu(tree, fall, "f2", QPoint(0, 0), choose=choose)
    assert seen[0][:2] == ["Show beside", "Open it and show every entry…"]
    assert len(seen[0]) == 3 and seen[0][2].startswith("Prose Profile of this ")   # PC.3
    assert bw.what == "f2" and p.active_subproject_id is None
    # A part of the open subproject: Show beside heads its own menu.
    assert not beside_window.other_part_menu(tree, None, "c1", QPoint(0, 0), choose=choose)
    from PyQt6.QtWidgets import QMenu
    m = QMenu()
    m.addAction("Rename")
    tree._menu_target = (None, "c2")
    try:
        beside_window.add_to_chapter_menu(win.manuscript_editor, m)
    finally:
        tree._menu_target = None
    assert [a.text() for a in m.actions()][:3] == ["Show beside", "", "Rename"]
    m.actions()[0].trigger()
    assert bw.what == "c2" and bw.key == "main"


def test_one_subproject_has_no_beside_entries(app, main_window, tmp_path):
    from PyQt6.QtCore import QPoint
    from PyQt6.QtWidgets import QMenu
    from src.ui import beside_window
    win = main_window
    p = _open(app, win, _copy(tmp_path, "novel_plain"))
    assert not p.subprojects
    tree = win.manuscript_editor.manuscript_tree
    menu, _actions = tree.manuscript_menu(None)
    assert "Show its plot beside" not in [a.text() for a in menu.actions()]
    m = QMenu()
    m.addAction("Rename")
    beside_window.add_to_chapter_menu(win.manuscript_editor, m)
    assert [a.text() for a in m.actions()] == ["Rename"]
    assert not beside_window.other_part_menu(tree, None, "c1", QPoint(0, 0), choose=lambda m: None)


# ── Fits; goes with its window ─────────────────────────────────────────

def _long_project(tmp_path):
    from src.models.project import Chapter
    p = WriterProject(name="Long")
    long_name = "The Night the Harbour Lanterns Burned Down to the Waterline, Part Two"
    sp = p.create_subproject(long_name)
    sp.manuscript.chapters.append(Chapter(id="L1", number=1, title=long_name,
                                          content="A line of prose.\n\n" * 400))
    p.project_path = str(tmp_path / "Long.writerproj")
    return p, sp.id, long_name


class _Host:
    """Stands for the main window: the project and nothing else."""

    def __init__(self, p):
        self.current_project = p


def test_it_fits_small_screens_scrolls_and_elides(app, monkeypatch, tmp_path):
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QGuiApplication
    from PyQt6.QtWidgets import QApplication
    from src.ui import beside_window, theme
    p, sid, long_name = _long_project(tmp_path)
    avail = QGuiApplication.primaryScreen().availableGeometry()
    for nocturne in (False, True):
        monkeypatch.setattr(theme, "is_nocturne", lambda n=nocturne: n)
        for scale in (1.0, 1.5):
            host = _Host(p)
            bw = beside_window.show_part(host, sid, "L1")
            assert bw.width() <= avail.width() and bw.height() <= avail.height()
            bw.resize(int(1024 / scale), int(600 / scale))
            QApplication.processEvents()
            assert bw.width() <= int(1024 / scale) and bw.height() <= int(600 / scale)
            assert bw.open_btn.isVisible() and bw.open_btn.geometry().right() <= bw.width()
            for box in (bw.who, bw.what_box):
                assert box.isVisible() and box.geometry().right() <= bw.width()
            assert bw.text.verticalScrollBar().maximum() > 0            # long text scrolls
            i = bw.who.findData(sid)
            assert bw.who.itemText(i).endswith("…")
            assert bw.who.itemData(i, Qt.ItemDataRole.ToolTipRole) == long_name
            assert long_name in bw.who.toolTip()
            j = bw.what_box.findData("L1")
            assert bw.what_box.itemText(j).endswith("…")
            assert long_name in bw.what_box.itemData(j, Qt.ItemDataRole.ToolTipRole)
            bw.close()
            QApplication.processEvents()
            assert beside_window.window_of(host) is None


def test_esc_closes_it_and_it_goes_with_the_main_window(app, main_window, tmp_path):
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    from src.ui import beside_window
    win = main_window
    p = _open(app, win, _copy(tmp_path, "hybrid"))
    fall, _series = _ids(p)
    bw = beside_window.show_part(win, fall, "f1")
    assert bw.parent() is win and bw.isWindow()
    QTest.keyClick(bw.text, Qt.Key.Key_Escape)
    app.processEvents()
    assert beside_window.window_of(win) is None
    bw = beside_window.show_plot(win, fall)
    _open(app, win, _copy(tmp_path, "novel_plain"))           # another project: it closes
    assert beside_window.window_of(win) is None


def test_a_novel_project_is_unchanged_byte_for_byte(app, main_window, tmp_path):
    """A Novel with one subproject: nothing of Beside shows, and open, save
    and reopen leave its file as it was (its save stamp aside)."""
    import re
    from src.ui import beside_window

    def unstamped():                             # the save's stamp, and the summary's time
        data = re.sub(rb',\n  "updated_at": "[^"]*"\n}\s*$', b"\n}", path.read_bytes())
        return re.sub(rb'"last_updated": "[^"]*"', b'"last_updated": ""', data)
    win = main_window
    path = _copy(tmp_path, "novel_plain")
    p = _open(app, win, path)
    p.save_project(str(path))                    # settled by the screens, as J.8's test does
    settled = unstamped()
    p = _open(app, win, path)
    assert beside_window.window_of(win) is None
    beside_window.saved(win)
    p.save_project(str(path))
    assert unstamped() == settled
    p = WriterProject.load_project(str(path))
    assert not p.subprojects
