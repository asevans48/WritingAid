"""PC.2: Measuring ▾, the breadcrumb and By subproject / By part on Prose
Profile (``src/ui/prose_levels.py``).

The Prose Profile widget in a plain window (never the main window, never
a full SettingsDialog); invented projects in ``tmp_path``; no model; the
runs are waited for with ``background.wait_all`` (a state, never a
sleep). The project's files are the same, byte for byte, after every
entry is used (a test of what is stored)."""

from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

HARBOUR = ("Mara walked to the harbour in the rain. \"Is the ferry running?\" she asked "
           "quietly. The man shook his head slowly and pointed at the broken bridge. ") * 12
LEDGER = ("Tomas counted the boats twice. Nobody had told him the river would rise so "
          "fast. He wrote the number down and crossed it out again. ") * 14
SCRIPT = ("NARRATOR: The tide came in at four. We waited on the pier with the recorder "
          "running. Nobody spoke for a long time. ") * 16


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _fresh():
    from src.ai import prose_scope, prose_snapshot
    prose_scope.stop()
    prose_scope.forget()
    prose_snapshot._CACHE.clear()
    yield
    prose_scope.stop()
    prose_scope.forget()


def _project(tmp_path, name="Harbour"):
    """A novel (c1, c2) and a Video series "The Tapes" (v1), saved."""
    from src.models import project_kind as pk
    from src.models.project import Chapter, Manuscript, WriterProject
    p = WriterProject(name=name, manuscript=Manuscript(title=name))
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="The Rain", content=HARBOUR),
                             Chapter(id="c2", number=2, title="The Count", content=LEDGER)]
    sp = p.create_subproject("The Tapes")
    sp.manuscript.chapters = [Chapter(id="v1", number=1, title="Low Tide", content=SCRIPT)]
    p._normalize_manuscript_roots()
    folder = tmp_path / name
    folder.mkdir(parents=True, exist_ok=True)
    p.project_path = str(folder / f"{name}.writerproj")
    p.save_project(p.project_path)
    assert pk.set_manuscript_kind(p, sp.id, "video_series")
    return p


def _window(app, project, open_text=None):
    """The widget in a plain window, with the panel, and (``open_text``) a
    stand-in for Write with c1 open."""
    from PyQt6.QtWidgets import QMainWindow, QPlainTextEdit
    from src.ui import prose_profile_chapter
    from src.ui.prose_profile_widget import ProseProfileWidget
    win = QMainWindow()
    win.current_project = project
    w = ProseProfileWidget()
    win.setCentralWidget(w)
    win.prose_profile_widget = w
    w.set_project(project)
    w.load_data(project.prose_profile)
    if open_text is not None:
        editor = QPlainTextEdit(win)
        editor.setPlainText(open_text)
        editor.hide()
        ce = SimpleNamespace(chapter=project.manuscript.chapters[0], editor=editor)
        win.manuscript_editor = SimpleNamespace(current_chapter_editor=ce)
    prose_profile_chapter.install(win)
    win.resize(1024, 600)
    win.show()
    app.processEvents()
    return win, w


def _settle(app):
    from src.ui import background
    for _ in range(40):
        background.wait_all(10000)
        app.processEvents()


def _close(app, win):
    from src.ai import prose_scope
    prose_scope.stop()
    _settle(app)
    win.close()
    win.deleteLater()
    app.processEvents()


def _table(w):
    t = w.levels.table
    return [[t.item(r, c).text() for c in range(t.columnCount())] for r in range(t.rowCount())]


# ── Measuring ▾ ────────────────────────────────────────────────────────

def test_each_entry_of_measuring_measures_its_scope(app, tmp_path):
    from src.ai import prose_scope as ps
    from src.ui import prose_levels
    p = _project(tmp_path)
    sid = p.subprojects[0].id
    win, w = _window(app, p)
    lv = w.levels
    codes = [lv.combo.itemData(i) for i in range(lv.combo.count())]
    assert codes == ["open", "project", "sub:main", "part:main:c1", "part:main:c2",
                     f"sub:{sid}", f"part:{sid}:v1"]
    assert lv.combo.itemText(0) == "The part open in Write"
    spoken = len(SCRIPT.split()) - 1      # a video's script: the cue that starts the line is not said
    words = {"project": len(HARBOUR.split()) + len(LEDGER.split()) + spoken,
             "sub:main": len(HARBOUR.split()) + len(LEDGER.split()),
             "part:main:c2": len(LEDGER.split()), f"part:{sid}:v1": spoken}
    for code, n in words.items():
        lv.combo.setCurrentIndex(codes.index(code))
        lv.combo.activated.emit(codes.index(code))
        _settle(app)
        assert prose_levels.encode(lv.scope) == code
        assert w.page.snapshot is not None and w.page.snapshot.words == n, code
        assert w.page.t_measured.note.text() == ps.label(p, lv.scope)
    _close(app, win)


def test_the_breadcrumb_goes_up_and_a_table_row_goes_down(app, tmp_path):
    from src.ai import prose_scope as ps
    from src.ui import prose_levels
    p = _project(tmp_path)
    win, w = _window(app, p)
    lv = w.levels
    prose_levels.show(w, ps.Scope.whole())
    _settle(app)
    assert lv.table.isVisibleTo(w) and lv.table_head.text() == "By subproject"
    assert [r[0] for r in _table(w)] == ["Harbour", "The Tapes"]
    lv._row_chosen(0)                                   # down: the main manuscript
    _settle(app)
    assert prose_levels.encode(lv.scope) == "sub:main"
    assert lv.table_head.text() == "By part"
    assert [r[0] for r in _table(w)] == ["The Rain", "The Count"]
    lv._row_chosen(1)                                   # down: a part
    _settle(app)
    assert prose_levels.encode(lv.scope) == "part:main:c2"
    assert not lv.table.isVisibleTo(w)
    assert "Harbour" in lv.crumb.text() and "The Count" in lv.crumb.text()
    lv._crumb("sub:main")                               # up
    _settle(app)
    assert prose_levels.encode(lv.scope) == "sub:main"
    lv._crumb("project")
    _settle(app)
    assert prose_levels.encode(lv.scope) == "project"
    _close(app, win)


def test_at_a_part_the_page_is_the_parts_open_or_not(app, tmp_path):
    from src.ai import prose_scope as ps
    from src.ui import prose_levels
    p = _project(tmp_path)
    p.manuscript.chapters[1].content = ""               # c2 not in memory: read from its file
    win, w = _window(app, p, open_text=HARBOUR)
    prose_levels.show(w, ps.Scope.of_part(None, "c2"))
    _settle(app)
    assert w.page.snapshot.words == len(LEDGER.split())
    assert "The Count" in w.chapter_panel.title.text()
    assert "Pick a part" not in w.page.notes.text()
    assert p.manuscript.chapters[1].content == ""       # never written back
    prose_levels.show(w, ps.Scope.of_sub(None))
    _settle(app)
    assert "Pick a part" in w.page.notes.text()
    _close(app, win)


def test_the_part_open_in_write_is_todays_page(app, tmp_path):
    from src.ai import prose_scope as ps
    from src.ai import prose_snapshot
    from src.ui import prose_levels
    p = _project(tmp_path)
    win, w = _window(app, p, open_text=HARBOUR)
    panel = w.chapter_panel
    panel.refresh()
    _settle(app)
    want = panel._html(prose_snapshot.measure(p, HARBOUR, "The Rain", None))
    assert panel.body.text() == want
    before = (panel.title.text(), w.page.t_measured.figure.text(), w.page.notes.text())
    prose_levels.show(w, ps.Scope.whole())
    _settle(app)
    assert panel.body.text() != want
    prose_levels.show(w, prose_levels.OPEN)
    _settle(app)
    assert panel.body.text() == want
    assert (panel.title.text(), w.page.t_measured.figure.text(), w.page.notes.text()) == before
    assert not w.levels.table.isVisibleTo(w)
    _close(app, win)


def test_stop_stops_and_a_new_choice_stops_the_old_run(app, tmp_path):
    from src.ai import prose_scope as ps
    from src.ui import prose_levels
    p = _project(tmp_path)
    win, w = _window(app, p)
    prose_levels.show(w, ps.Scope.whole())
    first = ps._RUN[0]
    assert first is not None and w.levels.stop_btn.isVisibleTo(w)
    prose_levels.show(w, ps.Scope.of_sub(None))         # a new choice
    assert first.stopping
    second = ps._RUN[0]
    w.levels.stop()
    assert second.stopping and not ps.running()
    assert not w.levels.stop_btn.isVisibleTo(w)
    _settle(app)
    _close(app, win)


def test_words_follow_each_scopes_kind(app, tmp_path):
    from src.ai import prose_scope as ps
    from src.ui import prose_levels
    p = _project(tmp_path)
    win, w = _window(app, p)
    prose_levels.show(w, ps.Scope.whole())
    _settle(app)
    rows = {r[0]: r for r in _table(w)}
    assert rows["The Tapes"][1] == "VIDEO SERIES" and "min" in rows["The Tapes"][2]
    assert rows["Harbour"][1] == "NOVEL" and rows["Harbour"][2].endswith("words")
    assert "Episode" not in w.levels.combo.itemText(6)  # a part keeps its own title
    _close(app, win)


def test_the_scope_is_kept_in_the_apps_settings_and_falls_back_when_gone(app, tmp_path):
    from src.ai import prose_scope as ps
    from src.ui import prose_levels
    p = _project(tmp_path)
    win, w = _window(app, p)
    prose_levels.show(w, ps.Scope.of_part(None, "c2"))
    _settle(app)
    assert prose_levels.encode(prose_levels.kept(p)) == "part:main:c2"
    p.manuscript.chapters.pop()                         # the part is gone
    assert prose_levels.kept(p) == prose_levels.OPEN
    other = _project(tmp_path, name="Other")
    assert prose_levels.kept(other) == prose_levels.OPEN    # another project's choice
    _close(app, win)


def test_the_project_files_are_byte_for_byte_after_every_entry(app, tmp_path):
    p = _project(tmp_path)
    folder = Path(p.project_path).parent
    before = {f: f.read_bytes() for f in folder.rglob("*") if f.is_file()}
    win, w = _window(app, p, open_text=HARBOUR)
    lv = w.levels
    for i in range(lv.combo.count()):
        lv.combo.setCurrentIndex(i)
        lv.combo.activated.emit(i)
        _settle(app)
    lv._crumb("project")
    _settle(app)
    lv._row_chosen(1)
    _settle(app)
    _close(app, win)
    after = {f: f.read_bytes() for f in folder.rglob("*") if f.is_file()}
    assert after == before


def test_the_screen_hidden_for_long_stops_its_run(app, tmp_path):
    from src.ai import prose_scope as ps
    from src.ui import prose_levels
    p = _project(tmp_path)
    win, w = _window(app, p)
    prose_levels.show(w, ps.Scope.whole())
    task = ps._RUN[0]
    w.levels.hidden_long()                             # shown: nothing is stopped
    assert not task.stopping
    win.hide()
    app.processEvents()
    assert w.levels.away.isActive()                    # the wait has begun
    w.levels.hidden_long()                             # as the wait ends
    assert task.stopping and not ps.running()
    win.show()
    app.processEvents()
    assert not w.levels.away.isActive()
    _close(app, win)
