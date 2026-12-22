"""Going on from a project only when its writing is kept (20 Dec,
``src/ui/leaving.py``). Save chosen and then nothing saved (the file box
cancelled, the folder question cancelled, the save failing) went on and
dropped the work. Every way out is tried with each of them: a new project,
another one opened, the window closed, the app quit; then the checkpoints and
the launcher. Invented projects only; no file box or message box is drawn."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))

from test_changing_projects import ASKED, _beside, _project, _settle, _write  # noqa: E402
from test_layout_capabilities import app, main_window  # noqa: E402,F401

from src.models.project import WriterProject  # noqa: E402
from src.ui import leaving, new_project_box, save_guard, save_location  # noqa: E402
from src.ui.main_window import MainWindow  # noqa: E402

WORDS = "Nobody else has these words. "


@pytest.fixture
def win(main_window, monkeypatch, app, tmp_path):  # noqa: F811
    """The window with a project never saved, words typed in its chapter, and
    the real question asked. ``win.told`` is what the writer was told."""
    from PyQt6.QtWidgets import QApplication, QFileDialog, QMessageBox
    from src.ui.window_manager import WindowManager
    monkeypatch.setattr(WindowManager(), "_windows", [])        # other tests' windows, deleted
    monkeypatch.setattr(leaving, "ask", lambda _w, *texts: pytest.fail(str(texts)))
    w = main_window
    Buttons = QMessageBox.StandardButton
    w.told, w.answer, w.quits = [], Buttons.Save, []
    monkeypatch.setattr(w, "_update_project_summary", lambda: None)
    monkeypatch.setattr(MainWindow, "_confirm_unsaved_changes", ASKED)
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **k: w.answer))
    monkeypatch.setattr(QMessageBox, "critical", staticmethod(
        lambda _p, title, text, *a: w.told.append(f"{title}\n{text}")))
    monkeypatch.setattr(QApplication, "quit", staticmethod(lambda: w.quits.append(1)))
    monkeypatch.setattr(new_project_box, "ask", lambda _p: ("Birch", "novel"))
    w.save_as = ""                                              # the file box cancelled
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (w.save_as, "")))
    w.other = _project(tmp_path, "Cedar")
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (w.other, "")))
    p = WriterProject.load_project(_project(tmp_path, "Ash"))
    p.project_path = ""
    for ch in p.manuscript.chapters:                            # as made in the window
        ch.folder_path, ch.file_path, ch.revisions = "", "", []
    w.current_project = p
    w._load_project_into_ui()
    _settle(app)
    _write(w, app).editor.insertPlainText(WORDS)
    return w


WAYS = {
    "new": lambda w: w._new_project(),
    "open": lambda w: w._open_project(),
    "close": lambda w: w.close(),
    "quit": lambda w: w._quit_application(),
}


def _went(w, way, project):
    """Whether the window went on from that project."""
    if way == "close":
        return not w.isVisible()
    if way == "quit":
        return bool(w.quits)
    return w.current_project is not project


def _cancelled(w, tmp_path, monkeypatch):
    w.save_as = ""


def _folder_cancelled(w, tmp_path, monkeypatch):
    w.save_as = str(tmp_path / "Cedar" / "Ash.writerproj")
    monkeypatch.setattr(save_location, "ask_where", lambda *a: save_location.CANCEL)


def _fails(w, tmp_path, monkeypatch):
    w.save_as = str(tmp_path / "Out" / "Ash.writerproj")        # the folder is not there: the drive has gone


@pytest.mark.parametrize("how", [_cancelled, _folder_cancelled, _fails])
@pytest.mark.parametrize("way", WAYS)
def test_save_chosen_and_nothing_saved_stays_with_every_word(way, how, win, app, tmp_path, monkeypatch):  # noqa: F811
    project, page = win.current_project, win.manuscript_editor.current_chapter_editor
    how(win, tmp_path, monkeypatch)
    if how is _fails:
        real = WriterProject.save_project

        def full(self, path, *a, **k):
            if self is project:
                raise OSError("No space left on the drive")
            return real(self, path, *a, **k)
        monkeypatch.setattr(WriterProject, "save_project", full)
    WAYS[way](win)
    assert not _went(win, way, project)
    assert win.current_project is project
    assert win.manuscript_editor.current_chapter_editor is page
    assert WORDS in page.editor.toPlainText()
    assert win.told == ([] if how is not _fails else
                        ["Error Saving Project\nFailed to save project:\nNo space left on the drive"])
    if how is _fails:
        monkeypatch.setattr(WriterProject, "save_project", real)
    win.save_as = str(tmp_path / "Kept.writerproj")             # and the next try saves them
    monkeypatch.setattr(save_location, "ask_where", lambda *a: save_location.HERE)
    WAYS[way](win)
    assert _went(win, way, project)
    assert WORDS in WriterProject.load_project(win.save_as).manuscript.chapters[0].content


@pytest.mark.parametrize("way", WAYS)
def test_a_saved_project_whose_save_is_refused_stays(way, win, tmp_path):
    """Two chapters of two manuscripts in one folder: the save refuses."""
    win.save_as = str(tmp_path / "Ash.writerproj")
    assert win._save_project()
    project = win.current_project
    sub = project.create_subproject("Beside")
    from src.models.project import Chapter
    sub.manuscript.chapters.append(Chapter(
        id="twin", number=1, title="Twin", content="x",
        folder_path=project.manuscript.chapters[0].folder_path))
    WAYS[way](win)
    assert not _went(win, way, project)
    assert win.told and win.told[0].startswith("Error Saving Project")


@pytest.mark.parametrize("way", WAYS)
def test_discard_goes_on_unsaved_and_cancel_stays(way, win):
    from PyQt6.QtWidgets import QMessageBox
    project = win.current_project
    win._save_project = lambda: pytest.fail("not asked to save")
    win.answer = QMessageBox.StandardButton.Cancel
    WAYS[way](win)
    assert not _went(win, way, project)
    win.answer = QMessageBox.StandardButton.Discard
    WAYS[way](win)
    assert _went(win, way, project)


@pytest.mark.parametrize("what", ["a closed box", "the plots"])
def test_saved_but_for_a_part_is_told_and_the_writer_chooses(what, win, tmp_path, monkeypatch):
    project, asked = win.current_project, []
    win.save_as = str(tmp_path / "Ash.writerproj")
    if what == "a closed box":
        def closed(_w):
            raise RuntimeError("wrapped C/C++ object of type QLineEdit has been deleted")
        monkeypatch.setattr(save_guard, "_world", closed)
    else:
        from src.data import plot_store
        monkeypatch.setattr(plot_store, "save", lambda *a: False)
    answer = [leaving.STAY]
    monkeypatch.setattr(leaving, "ask", lambda _w, *texts: asked.append(texts) or answer[0])
    win._new_project()
    assert win.current_project is project and len(asked) == 1
    assert ("World (" if what == "a closed box" else "own plots") in asked[0][1]
    answer[0] = leaving.GO_ON
    win._new_project()
    assert win.current_project is not project


def test_a_draft_in_a_window_of_its_own_is_kept_with_save(win, app, tmp_path):  # noqa: F811
    from src.ui.draft_editor_window import DraftEditorWindow
    win.save_as = str(tmp_path / "Ash.writerproj")
    draft = win.current_project.create_draft_from_current("Second")
    apart = DraftEditorWindow(win.current_project, initial_draft_id=draft.id, parent=win)
    win._draft_windows = [apart]
    apart.show()
    apart.panel.chapter_list.setCurrentRow(0)
    _settle(app)
    apart.panel.editor.insertPlainText("Typed apart. ")
    apart.panel._set_dirty(True)
    win._open_project()
    assert win.current_project.name == "Cedar"
    assert "Typed apart. " in WriterProject.load_project(win.save_as).drafts[0].chapters[0].content
    apart.panel._set_dirty(False)
    apart.close()


def test_a_draft_that_could_not_be_taken_holds_the_window(win, app, tmp_path, monkeypatch):  # noqa: F811
    win.save_as = str(tmp_path / "Ash.writerproj")
    win.current_project.create_draft_from_current("Second")
    win.manuscript_editor.set_project(win.current_project)
    panel = _beside(win, app, "Typed beside. ")

    def broken():
        raise ValueError("a value nobody expected")
    monkeypatch.setattr(panel, "_save_current", broken)
    asked = []
    monkeypatch.setattr(leaving, "ask", lambda _w, *texts: asked.append(texts) or leaving.STAY)
    project = win.current_project
    win._open_project()
    assert win.current_project is project and panel.is_dirty()
    assert "the draft beside" in asked[0][1]


# ── The checkpoints: one put back takes the place of what is open ──────

def test_checkpoints_open_only_when_the_words_are_on_disk_or_the_writer_says(win, tmp_path, monkeypatch):
    from src.ui import project_checkpoints_dialog as pcd
    win.save_as = str(tmp_path / "Ash.writerproj")
    assert win._save_project()
    opened, asked, answer = [], [], [leaving.STAY]
    monkeypatch.setattr(pcd, "ProjectCheckpointsDialog",
                        lambda *a, **k: NS(exec=lambda: opened.append(1)))
    monkeypatch.setattr(leaving, "ask", lambda _w, *texts: asked.append(texts) or answer[0])
    win._open_project_checkpoints()
    assert opened == [1] and asked == []
    real = WriterProject.save_project

    def full(self, *a, **k):
        raise OSError("No space left on the drive")
    monkeypatch.setattr(WriterProject, "save_project", full)
    win._open_project_checkpoints()
    assert opened == [1] and "No space left on the drive" in asked[0][1]
    answer[0] = leaving.GO_ON
    win._open_project_checkpoints()
    assert opened == [1, 1]
    monkeypatch.setattr(WriterProject, "save_project", real)


# ── The launcher: the tile of a window that is only hidden ─────────────

def test_the_launcher_shows_the_hidden_window_again(win):
    project = win.current_project
    assert leaving.still_there(win)
    win._toggle_window_visibility()                             # the tray's Show/Hide
    assert not win.isVisible()
    assert leaving.still_there(win) and win.isVisible() and win.current_project is project
    from PyQt6.QtWidgets import QMessageBox
    win.answer = QMessageBox.StandardButton.Discard
    win.close()
    assert not leaving.still_there(win)                         # closed: a new one is made, as before
    src = (Path(__file__).parents[1] / "main.py").read_text(encoding="utf-8")
    start = src.index("def open_tool(")
    assert "leaving.still_there(open_tools[tool_id])" in src[start:src.index("MainWindow()", start)]


# ── The question itself ────────────────────────────────────────────────

@pytest.mark.parametrize("press, says", [("Stay Here", leaving.STAY), ("Go On", leaving.GO_ON),
                                         ("", leaving.STAY)])
def test_the_question_stays_unless_the_other_button_is_pressed(app, press, says, monkeypatch):  # noqa: F811
    from PyQt6.QtWidgets import QMessageBox

    def run(box):
        assert box.defaultButton().text() == box.escapeButton().text() == "Stay Here"
        for b in box.buttons():
            if b.text() == press:
                b.click()
        return 0
    monkeypatch.setattr(QMessageBox, "exec", run)
    assert leaving.ask(None, "Saved, but not all of it.", "More.", "Go On") == says


def test_what_the_save_left_out_is_listed_and_a_shut_screen_is_not(monkeypatch):
    monkeypatch.setattr(save_guard, "LAST", ["Characters (x.py:1)"])
    monkeypatch.setattr(save_guard, "UNFILLED", ["World"])
    w = NS(current_project=NS(_side_not_written=["the subprojects' own plots"]))
    assert leaving.not_kept(w) == ["Characters (x.py:1)", "the subprojects' own plots"]
