"""Changing from one project to another (SP.12). Every screen is filled when a
project opens; what is proved here is that a screen which is **not** filled is
never read back into the project, by any of the ways a project is saved; that
the last project's chapter leaves Write; and that pictures are read after the
screen is there. Invented projects only; nothing is timed."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))

from test_layout_capabilities import app, lc, main_window  # noqa: E402,F401

from src.models.project import Chapter, Character, Manuscript, ManuscriptDraft, WriterProject  # noqa: E402
from src.ui import project_screens as ps, quiet_pictures as qp, save_guard  # noqa: E402

from src.ui.main_window import MainWindow  # noqa: E402

GATHERED = list(ps.SCREENS)
ASKED = MainWindow._confirm_unsaved_changes          # the real question (the fixture answers it)


def _project(tmp_path, name, chapters=2, draft=False):
    """A project with something on every screen, its name in each of them."""
    folder = tmp_path / name
    folder.mkdir()
    p = WriterProject(name=name, manuscript=Manuscript(title=name))
    p.manuscript.chapters = [
        Chapter(id=f"{name}-{n}", number=n, title=f"{name} {n}",
                content=f"{name} chapter {n}. The storm broke at dusk.") for n in range(1, chapters + 1)]
    p.characters = [Character(id=f"{name}-p", name=f"{name} Person", character_type="protagonist")]
    p.worldbuilding = type(p.worldbuilding).model_validate(
        {"places": [{"id": f"{name}-w", "name": f"{name} Harbour", "place_type": "city"}]})
    p.story_planning.main_plot = f"{name} plot"
    p.prose_profile.genre = f"{name} genre"
    if draft:
        p.drafts = [ManuscriptDraft(id=f"{name}-d", name="Second draft", chapters=[
            Chapter(id=f"{name}-dc", number=1, title="One", content=f"{name} draft words.")])]
    path = str(folder / f"{name}.writerproj")
    p.save_project(path)
    return path


def _files(path):
    """Every file of a project, as bytes, but for the moment it was saved
    (and the copies of a chapter kept at each save, named by the moment)."""
    root = Path(path).parent
    return {str(f.relative_to(root)): re.sub(rb'"updated_at": "[^"]*"', b'"updated_at"', f.read_bytes())
            for f in sorted(root.rglob("*")) if f.is_file() and not f.name.startswith("backup_")}


def _settle(app, n=5):  # noqa: F811
    from src.ui import background
    background.wait_all(10000)
    for _ in range(n):
        app.processEvents()


@pytest.fixture
def opens(main_window, monkeypatch, app):  # noqa: F811
    """Choose a project as the File menu does; the summary needs no model."""
    from PyQt6.QtWidgets import QFileDialog
    monkeypatch.setattr(main_window, "_update_project_summary", lambda: None)

    def choose(path):
        monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (path, "")))
        main_window._open_project()
        _settle(app)
        assert str(main_window.current_project.project_path) == path
        return main_window
    return choose


@pytest.fixture
def two(opens, tmp_path):
    """The window with "Ash" open, "Birch" beside it, both saved from it once
    (a project's first save from the window puts its files in today's form)."""
    ash, birch = _project(tmp_path, "Ash", draft=True), _project(tmp_path, "Birch")
    for path in (birch, ash):
        opens(path)._save_project()
    return ash, birch


def _said(monkeypatch):
    from PyQt6.QtWidgets import QMessageBox
    said = []
    monkeypatch.setattr(QMessageBox, "warning", staticmethod(
        lambda _p, title, text, *a: said.append(f"{title}\n{text}")))
    return said


def _breaks(monkeypatch, win, name):
    """That screen cannot be filled."""
    method = {ps.WRITE: "load_manuscript"}.get(name, "load_data")

    def broken(*_a, **_k):
        raise ValueError("a value nobody expected")
    monkeypatch.setattr(getattr(win, ps.SCREENS[name]), method, broken)


# ── Opened, nothing touched, saved ─────────────────────────────────────

def test_changed_both_ways_and_saved_each_file_is_as_it_was(two, opens):
    ash, birch = two
    was = {p: _files(p) for p in two}
    for path in (birch, ash, birch, ash):
        opens(path)._save_project()
        win = opens(path)
        win._auto_save_project()
    assert {p: _files(p) for p in two} == was


def test_every_screen_is_filled_when_the_window_answers(two, opens):
    win = opens(two[1])
    assert all(ps.filled(win, name) for name in GATHERED)
    assert win._screens_held.failed == [] and win._loading_project is False


@pytest.mark.parametrize("name", GATHERED)
def test_a_screen_that_cannot_be_filled_is_said_shut_and_never_saved_from(name, two, opens, monkeypatch):
    ash, birch = two
    was = {p: _files(p) for p in two}
    said = _said(monkeypatch)
    with monkeypatch.context() as broken:
        _breaks(broken, opens(ash), name)
        win = opens(birch)
        assert len(said) == 1 and name in said[0] and "Nothing is saved from them" in said[0]
        assert not ps.filled(win, name)
        assert not getattr(win, ps.SCREENS[name]).isEnabled()
        assert all(ps.filled(win, other) for other in GATHERED if other != name)
        win._save_project()
        win._auto_save_project()                         # it is on: it stayed off before
    assert {p: _files(p) for p in two} == was            # none of Ash in Birch
    win = opens(birch)                                   # and the next time it is filled again
    assert ps.filled(win, name) and getattr(win, ps.SCREENS[name]).isEnabled()
    win._save_project()
    assert {p: _files(p) for p in two} == was


# ── Every way a project is saved, with no screen filled ────────────────

def _empty_hands(win):
    """No screen is filled, and each would answer with the last project's."""
    win._screens_held.filled.clear()
    for name in ("worldbuilding_widget", "characters_widget", "image_generator",
                 "agent_manager", "prose_profile_widget", "story_planning_widget"):
        getattr(win, name).get_data = lambda n=name: pytest.fail(f"{n} was read")


WAYS = {
    "save": lambda w: w._save_project(),
    "autosave": lambda w: w._auto_save_project(),
    "collect": lambda w: w._collect_project_data(),
    "checkpoints": lambda w: w._open_project_checkpoints(),
    "studio": lambda w: w._flush_video_studio_autosave(),
    "switch": lambda w: w._on_subproject_about_to_switch(),
    "close": lambda w: w.close(),
}


@pytest.mark.parametrize("way", WAYS)
def test_nothing_is_saved_from_a_screen_that_is_not_filled(way, two, opens, monkeypatch):
    from src.ui import project_checkpoints_dialog as pcd
    ash, _birch = two
    was = _files(ash)
    win = opens(ash)
    monkeypatch.setattr(pcd, "ProjectCheckpointsDialog", lambda *a, **k: NS(exec=lambda: 0))
    monkeypatch.setattr(win.window_manager, "close_all_secondary_windows", lambda: None)   # other tests' windows
    _empty_hands(win)
    WAYS[way](win)
    assert _files(ash) == was
    if way == "save":
        assert "World" in win.statusBar().currentMessage()      # what was kept is said


def test_the_others_who_read_a_screen_leave_one_that_is_not_filled(two, opens):
    from src.ui import chat_reach_ui, project_add_ui, subproject_plot_ui, transcript_ui
    win = opens(two[0])
    p = win.current_project
    held = p.model_dump_json()
    _empty_hands(win)
    project_add_ui.gather_people_and_world(win)
    chat_reach_ui._keep_typing(win, "prose")
    chat_reach_ui.keep_typing(win)
    assert subproject_plot_ui.read_back(win) is False
    transcript_ui._add_people(win.manuscript_editor, p, {})
    win._on_content_changed()                                   # Visuals' list of people
    win._push_characters_to_plot_widget()                       # the Plot screen's
    assert p.model_dump_json() == held
    assert win.image_generator.characters == p.characters
    assert ps.characters(win) == p.characters


def test_a_save_in_the_middle_of_opening_keeps_the_last_project_out(two, opens, monkeypatch):
    ash, birch = two
    was = {p: _files(p) for p in two}
    win = opens(ash)
    reached = []
    for name in GATHERED:
        screen = getattr(win, ps.SCREENS[name])
        method = {ps.WRITE: "load_manuscript"}.get(name, "load_data")
        real = getattr(screen, method)

        def fill(*a, real=real, name=name, **k):
            win._save_project()                                 # before this one holds it
            real(*a, **k)
            win._save_project()                                 # and after
            reached.append(name)
        monkeypatch.setattr(screen, method, fill)
    opens(birch)
    assert set(reached) == set(GATHERED)
    assert {p: _files(p) for p in two} == was


def test_a_window_that_never_opened_a_project_here_is_read_as_before():
    win = NS(current_project=NS(characters=["kept"]),
             characters_widget=NS(get_data=lambda: ["typed"]))
    assert ps.filled(win, ps.CHARACTERS) and ps.characters(win) == ["typed"]
    win._screens_held = ps._Held(object())                      # filled for another project
    win._screens_held.filled.add(ps.CHARACTERS)
    assert not ps.filled(win, ps.CHARACTERS) and ps.characters(win) == ["kept"]


def test_every_screen_the_save_reads_has_its_mark():
    win = NS(current_project=NS())
    assert [name for name, _ in save_guard.parts(win)] == GATHERED


# ── The last project's chapter ─────────────────────────────────────────

def _write(win, app, n=0):  # noqa: F811
    me = win.manuscript_editor
    me.open_chapter(win.current_project.manuscript.chapters[n].id)
    _settle(app)
    return me.current_chapter_editor


def test_the_last_projects_chapter_leaves_write(two, opens, app):  # noqa: F811
    ash, birch = two
    win = opens(ash)
    assert "Ash" in _write(win, app).editor.toPlainText()
    win = opens(birch)
    me = win.manuscript_editor
    assert me.current_chapter_editor is None and me._current_chapter_id is None
    assert win.chat_widget.outline_panel.current_chapter_id() is None
    assert "Ash" not in str(win._build_chat_context(user_message="What happens at dusk?"))
    assert "Ash" not in str(win._build_plot_ai_context("What happens next?"))
    page = _write(win, app)                                     # and this one's opens as ever
    page.editor.insertPlainText("Rain. ")
    win._save_project()
    again = WriterProject.load_project(birch)
    assert again.manuscript.chapters[0].content.startswith("Rain. ")
    assert "Rain. " not in WriterProject.load_project(ash).manuscript.chapters[0].content


def test_what_was_typed_is_kept_with_save_and_left_with_discard(two, opens, app, monkeypatch):  # noqa: F811
    from PyQt6.QtWidgets import QMessageBox
    ash, birch = two
    answer = [QMessageBox.StandardButton.Discard]
    monkeypatch.setattr(MainWindow, "_confirm_unsaved_changes", ASKED)
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **k: answer[0]))
    for choice, kept in ((QMessageBox.StandardButton.Save, True),
                         (QMessageBox.StandardButton.Discard, False)):
        answer[:] = [QMessageBox.StandardButton.Discard]
        win = opens(ash)
        word = f"Word{int(kept)} "
        _write(win, app).editor.insertPlainText(word)
        answer[:] = [choice]
        opens(birch)
        text = WriterProject.load_project(ash).manuscript.chapters[0].content
        assert (word in text) is kept
        assert word not in WriterProject.load_project(birch).model_dump_json()


def _beside(win, app, words):  # noqa: F811
    """The draft beside the chapter, with words typed in it and not saved."""
    _write(win, app)
    me = win.manuscript_editor
    me.compare_drafts_btn.setChecked(True)
    panel = me._split_draft_panel
    assert panel is not None
    panel.editor.insertPlainText(words)
    panel._set_dirty(True)
    return panel


def test_the_draft_beside_goes_with_its_project_and_writes_nothing(two, opens, app):  # noqa: F811
    ash, birch = two
    win = opens(ash)
    was = _files(ash)
    _beside(win, app, "Not kept. ")
    win = opens(birch)                                          # Discard: the fixture's answer
    assert win.manuscript_editor._split_draft_panel is None
    assert not win.manuscript_editor.compare_drafts_btn.isChecked()
    assert _files(ash) == was                                   # its project was not written
    win = opens(ash)
    _beside(win, app, "Kept. ")
    ps.finish(win)                                              # Save
    win._save_project()
    assert "Kept. " in WriterProject.load_project(ash).drafts[0].chapters[0].content


def _apart(win, app, words, hidden=False):  # noqa: F811
    """A draft in a window of its own, with words typed in it and not saved."""
    from src.ui.draft_editor_window import DraftEditorWindow
    me, p = win.manuscript_editor, win.current_project
    w = DraftEditorWindow(p, initial_draft_id=p.drafts[0].id, parent=me)
    me._draft_windows = [w]
    w.show()
    w.panel.chapter_list.setCurrentRow(0)
    _settle(app)
    w.panel.editor.insertPlainText(words)
    w.panel._set_dirty(True)
    if hidden:
        w.hide()                                                # as with the tray's Hide
    return w


@pytest.mark.parametrize("hidden", [False, True], ids=["on screen", "hidden"])
def test_a_draft_in_its_own_window_is_kept_with_save_and_closes_with_its_project(
        hidden, two, opens, app, monkeypatch):  # noqa: F811
    from PyQt6.QtWidgets import QMessageBox
    ash, birch = two
    win = opens(ash)
    w = _apart(win, app, "Kept apart. ", hidden)
    with monkeypatch.context() as m:
        m.setattr(MainWindow, "_confirm_unsaved_changes", ASKED)
        m.setattr(QMessageBox, "question", staticmethod(lambda *a, **k: QMessageBox.StandardButton.Save))
        win = opens(birch)
    assert not w.isVisible() and not win.manuscript_editor._draft_windows
    assert "Kept apart. " in WriterProject.load_project(ash).drafts[0].chapters[0].content


def test_a_draft_window_let_go_writes_nothing_and_the_same_project_filled_again_keeps_it(
        two, opens, app, monkeypatch):  # noqa: F811
    from PyQt6.QtWidgets import QMessageBox
    ash, birch = two
    win = opens(ash)
    w = _apart(win, app, "Words. ")
    win._load_project_into_ui()                                 # an import into the open project
    assert w.isVisible() and w.panel.is_dirty()
    was = _files(ash)
    win = opens(birch)                                          # Discard: the fixture's answer
    assert not w.isVisible() and _files(ash) == was
    # closed by the writer with Discard: a later Save leaves it out
    win = opens(ash)
    w = _apart(win, app, "Let go. ")
    monkeypatch.setattr(QMessageBox, "question",
                        staticmethod(lambda *a, **k: QMessageBox.StandardButton.Discard))
    w.close()
    assert ps.finish(win) == []
    win._save_project()
    assert "Let go. " not in WriterProject.load_project(ash).drafts[0].chapters[0].content


def test_a_checkpoint_put_back_is_not_written_over_by_the_page_that_was_open(two, opens, app):  # noqa: F811
    ash, _ = two
    win = opens(ash)
    root = Path(ash).parent
    kept = {f: f.read_bytes() for f in root.rglob("*") if f.is_file()}      # the checkpoint
    was = _files(ash)
    _write(win, app).editor.insertPlainText("Later words. ")
    _beside(win, app, "Later draft. ")
    win._save_project()
    win.manuscript_editor._split_draft_panel._set_dirty(True)
    win.chat_widget.outline_panel.set_outline_text("- a beat")
    for f in [f for f in root.rglob("*") if f.is_file() and f not in kept]:
        f.unlink()
    for name, data in kept.items():
        name.write_bytes(data)                                  # as the restore does
    win.chat_widget.outline_panel._source = "- a later beat"
    win.chat_widget.outline_panel._autosave_timer.start()
    win._after_checkpoint_restore()
    _settle(app)
    assert win.manuscript_editor.current_chapter_editor is None
    assert _files(ash) == was
    win._save_project()
    assert _files(ash) == was


def test_an_import_into_the_open_project_keeps_the_page(two, opens, app):  # noqa: F811
    win = opens(two[0])
    page = _write(win, app)
    win._on_json_imported({})
    assert win.manuscript_editor.current_chapter_editor is page


def test_a_click_in_the_readiness_list_does_its_work_once(two, opens):
    win = opens(two[0])
    issues = win.grader_widget.scorecard.issues
    asked = [win.revision.show_passage, win.revision.open_fixes]
    was = [issues.receivers(issues.show_requested), issues.receivers(issues.companion_requested)]
    for path in two * 2:
        opens(path)
    assert [issues.receivers(issues.show_requested), issues.receivers(issues.companion_requested)] == was
    for signal, slot in zip((issues.show_requested, issues.companion_requested), asked):
        signal.disconnect(slot)                                 # connected, and no second time
        with pytest.raises(TypeError):
            signal.disconnect(slot)


def test_the_window_says_which_project_is_opening_and_takes_it_back(two, opens, monkeypatch):
    from PyQt6.QtWidgets import QFileDialog
    win = opens(two[0])
    said = []
    read = WriterProject.load_project

    def reading(path):
        said.append(win.statusBar().currentMessage())
        return read(path)
    monkeypatch.setattr(WriterProject, "load_project", staticmethod(reading))
    opens(two[1])
    assert said == ["Opening Birch…"] and win.statusBar().currentMessage().startswith("Opened")
    bad = Path(two[1]).with_name("Broken.writerproj")
    bad.write_text("not a project", encoding="utf-8")
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (str(bad), "")))
    was = win.current_project
    win._open_project()
    assert "Opening" not in win.statusBar().currentMessage()
    assert win.current_project is was and ps.filled(win, ps.WORLD)      # the open one goes on


# ── Pictures after the screen ──────────────────────────────────────────

@pytest.fixture
def quiet(app):  # noqa: F811
    qp._waiting.clear()
    qp._unread.clear()
    yield
    qp._waiting.clear()
    qp._unread.clear()


def test_a_picture_is_read_after_the_paint_one_a_turn_and_the_widget_painted_again(app, quiet, tmp_path):  # noqa: F811
    from PyQt6.QtWidgets import QWidget
    files = [tmp_path / f"{n}.png" for n in range(3)]
    cache, read, painted = {}, [], []
    for f in files:
        f.write_bytes(b"x")

    class Box(QWidget):
        def update(self):
            painted.append(len(read))
    box = Box()

    def ask(f):
        def reading():
            read.append(f.name)
            cache[f.name] = f.name
            return f.name
        return qp.get(cache, f.name, str(f), reading, box)
    for f in files * 2:                                         # two paints before any is read
        assert ask(f) is None
    assert read == [] and qp.waiting() == 3
    qp._turn(False)
    assert read == ["2.png"] and painted == [1]                 # one a turn, the last asked first
    _settle(app, 8)
    assert sorted(read) == ["0.png", "1.png", "2.png"] and qp.waiting() == 0
    assert ask(files[0]) == "0.png" and len(read) == 3


def test_no_picture_is_asked_for_once_and_a_widget_that_has_gone_is_passed_over(app, quiet, tmp_path):  # noqa: F811
    from PyQt6 import sip
    from PyQt6.QtWidgets import QWidget
    bad, read = tmp_path / "bad.png", []
    bad.write_bytes(b"not a picture")
    box = QWidget()

    def reading():
        read.append(1)
        return None
    for _ in range(3):
        assert qp.get({}, "bad", str(bad), reading, box) is None
        _settle(app)
    assert read == [1]                                          # not read again at every paint
    bad.write_bytes(b"mended, and longer")
    assert qp.get({}, "bad", str(bad), reading, box) is None and qp.waiting() == 1
    sip.delete(box)
    _settle(app)
    assert read == [1] and qp.waiting() == 0
    assert qp.get({}, "none", str(tmp_path / "none.png"), reading, None) is None
    assert qp.get({}, "", "", reading, None) is None and qp.waiting() == 0


def test_a_list_that_has_gone_while_its_pictures_waited_is_not_painted(app, quiet, tmp_path):  # noqa: F811
    """Qt makes a list's viewport, so PyQt cannot say whether it is still
    there: kept and painted, it stopped the app (20 Dec, in a full run)."""
    from PyQt6 import sip
    from PyQt6.QtGui import QColor, QImage
    from PyQt6.QtWidgets import QListWidget, QListWidgetItem
    from src.ui import characters_page as cp
    pic = str(tmp_path / "face.png")
    im = QImage(90, 90, QImage.Format.Format_RGB32)
    im.fill(QColor("#00ff00"))
    im.save(pic)
    cp._AVATARS.clear()

    def people():
        lst = QListWidget()
        lst.setItemDelegate(cp.RowDelegate(lambda _id: NS(image_path=pic, name="Ana Shaw"), lst))
        lst.addItem(QListWidgetItem("Ana Shaw"))
        lst.resize(200, 120)
        return lst
    lst = people()
    lst.grab()
    assert qp.waiting() == 1
    asked = next(iter(qp._waiting.values()))[1]
    assert not any(type(w).__name__ == "QWidget" for w in asked)        # never a viewport
    sip.delete(lst)                                             # gone before its turn
    _settle(app)
    assert qp.waiting() == 0
    lst = people()                                              # one that is there is painted again
    lst.grab()
    _settle(app)
    shown = lst.grab().toImage()
    at = lst.visualItemRect(lst.item(0)).center()
    assert shown.pixelColor(28, at.y() + 1) == QColor("#00ff00")
    lst.deleteLater()


def test_the_people_and_the_studios_cards_come_with_their_pictures(app, quiet, tmp_path, monkeypatch):  # noqa: F811
    from PyQt6.QtGui import QColor, QImage
    from src.ui import characters_page as cp
    from src.ui.video_studio import scene_strip as ss
    from src.video_studio import models as vm
    pic = str(tmp_path / "pic.png")
    im = QImage(200, 120, QImage.Format.Format_RGB32)
    im.fill(QColor("#ff00ff"))
    im.save(pic)
    cp._AVATARS.clear()
    ss._THUMBS.clear()
    monkeypatch.setattr(ss, "still_path", lambda _s: pic)
    chip = ss.SceneChip(vm.Scene(id="s", name="The dock"))
    first = chip.grab().toImage().pixelColor(60, 40)
    assert qp.waiting() == 1 and first != QColor("#ff00ff")
    _settle(app)
    assert chip.grab().toImage().pixelColor(60, 40) == QColor("#ff00ff")
    assert ss.thumb(pic, 48, 28) is not None and cp.avatar(pic, 88) is not None   # these read at once
    chip.deleteLater()


# ── The measuring script's own steps ───────────────────────────────────

def test_the_script_times_a_change_of_project_step_by_step(main_window, app, tmp_path, monkeypatch):  # noqa: F811
    sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
    import measure_speed as ms
    import speed_change
    from PyQt6.QtWidgets import QFileDialog
    from src.ui import subproject_plot_ui
    first, second = (Path(_project(tmp_path, n)) for n in ("Ash", "Birch"))
    monkeypatch.setattr(speed_change, "LOOK_S", 0.05)
    monkeypatch.setattr(speed_change, "AFTER_S", 0.05)
    was = QFileDialog.getOpenFileName, subproject_plot_ui.load
    run = ms.Run(app, after_s=0.05, still_s=0.02, most_s=2.0)
    speed_change.drive(run, main_window, first, second)
    assert run.failed == {}
    assert [s for s, _ in speed_change.STEPS if s not in run.figures] == []
    parts = run.figures["change_open"]
    assert {"part_read", "part_world", "part_characters", "part_plot", "part_write", "part_studio",
            "part_else", "part_events"} <= set(parts)
    assert (QFileDialog.getOpenFileName, subproject_plot_ui.load) == was
