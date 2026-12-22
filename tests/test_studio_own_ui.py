"""B.3: a Studio of its own, on screen (subproject_studios.md, *A Studio of
its own for a subproject from before*). Written before the code.

On copies of the projects saved before phase B
(tests/fixtures/before_phase_b): the hybrid (Night Shift, a Novel, with
The Fall and The Return, novellas, and Harbour Talk, a podcast; cards tied
to parts of each) and the Novel. No model, no ffmpeg, no video backend."""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.data import safe_store  # noqa: E402
from src.models import subproject_studios as sps  # noqa: E402
from src.models.project import WriterProject  # noqa: E402
from src.ui import studio_own_ui as own  # noqa: E402
from src.ui import studio_words as words  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_b"
FALL = "c813eea4"          # f1, f2: cards b2, b3; a deck on f1
RETURN = "8f435532"        # r1: card b4
TALK = "de8f27d6"          # e1: cards b5 and its own video


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    yield
    safe_store._reset_for_tests()


def _copy(tmp_path, name="hybrid_studio"):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _load(path):
    return WriterProject.load_project(str(path))


def _ids(st):
    return [c.id for c in st.scenes]


def _unstamped(path):
    data = re.sub(rb',\n  "updated_at": "[^"]*"\n}\s*$', b"\n}", Path(path).read_bytes())
    data = re.sub(rb'\n  "project_path": "[^"]*",', b"", data)
    return re.sub(rb'"last_updated": "[^"]*"', b'"last_updated": ""', data)


# ── The line ───────────────────────────────────────────────────────────

def test_the_line_is_in_a_from_before_novellas_studio_and_the_podcasts(tmp_path):
    p = _load(_copy(tmp_path))
    assert own.line_words(p) == ""                       # the first subproject: no line
    for sid, name in ((FALL, "The Fall"), (RETURN, "The Return"), (TALK, "Harbour Talk")):
        p.activate_subproject(sid)
        text = own.line_words(p)
        assert text.startswith(f"{name} shares Night Shift's Studio.")
        assert "<a href='give'>Give it a Studio of its own…</a>" in text
    p.activate_subproject(None)
    assert own.line_words(p) == ""


def test_no_line_in_an_own_studio_with_cards_nor_in_a_one_subproject_project(tmp_path):
    p = _load(_copy(tmp_path))
    sps.give_own(p, FALL)
    p.activate_subproject(FALL)
    assert _ids(sps.of(p, FALL)) and own.line_words(p) == ""
    n = _load(_copy(tmp_path, "novel_studio"))
    assert not n.subprojects and own.line_words(n) == ""
    assert own.whose(n) == ""


def test_an_empty_own_studio_says_whose_it_is(tmp_path):
    p = _load(_copy(tmp_path))
    sps.give_own(p, RETURN)
    p.activate_subproject(RETURN)
    sps.of(p, RETURN).scenes.clear()                     # its one card, for the test
    sps.of(p, RETURN).hops.clear()
    assert own.line_words(p) == "The Return's Studio. Its cards are its own."
    made = p.create_subproject("Ferry Lights")           # made now: its own, empty
    p.activate_subproject(made.id)
    assert sps.state(p, made.id) == sps.OWN
    assert own.line_words(p) == "Ferry Lights's Studio. Its cards are its own."


def test_whose_studio_heads_the_status_line(tmp_path):
    p = _load(_copy(tmp_path))
    assert own.whose(p) == ""                            # the first, one Studio: as before
    p.activate_subproject(FALL)
    assert own.whose(p) == "Shared with Night Shift"
    sps.give_own(p, FALL)
    assert own.whose(p) == "The Fall's Studio"
    p.activate_subproject(None)
    assert own.whose(p) == "Night Shift's Studio"        # B.2's, where there are two


def test_the_words_follow_the_open_subprojects_kind(tmp_path):
    p = _load(_copy(tmp_path))
    p.activate_subproject(TALK)
    text = words.give_text(p, "Harbour Talk", "Night Shift", 1, 0, 6, 0)
    assert "tied to its episodes goes with it" in text
    p.activate_subproject(FALL)
    text = words.give_text(p, "The Fall", "Night Shift", 2, 1, 5, 2)
    assert text.startswith("The Fall will have a Studio of its own. 2 scene cards and 1 deck "
                           "tied to its chapters go with it; the other 5 scene cards stay in "
                           "Night Shift's Studio.")
    assert "No file is moved, copied or renamed." in text
    assert "2 lines between a card that goes and one that stays" in text


# ── What goes with it, and the Undo ────────────────────────────────────

def test_the_preview_counts_what_goes_what_stays_and_the_lines(tmp_path):
    p = _load(_copy(tmp_path))
    assert own.preview(p, FALL) == {"cards": 2, "decks": 1, "stay": 5, "lines": 2}
    assert own.preview(p, RETURN) == {"cards": 1, "decks": 0, "stay": 6, "lines": 1}


def test_give_own_moves_the_cards_tied_to_its_parts_and_nothing_else(tmp_path):
    path = _copy(tmp_path)
    p = _load(path)
    shared = sps.of(p, None)
    others = {i for i in _ids(shared) if i not in ("scene_b00000002", "scene_b00000003")}
    before_files = sorted(str(x.relative_to(tmp_path)) for x in tmp_path.rglob("*"))
    snap = own.snapshot(p, FALL)
    sps.give_own(p, FALL)
    assert _ids(sps.of(p, FALL)) == ["scene_b00000002", "scene_b00000003"]
    assert set(_ids(shared)) == others
    assert [d.chapter_id for d in sps.of(p, FALL).chapter_decks] == ["f1"]
    assert not shared.chapter_decks
    assert sorted(str(x.relative_to(tmp_path)) for x in tmp_path.rglob("*")) == before_files
    own.put_back(p, FALL, snap)
    assert sps.state(p, FALL) == sps.SHARES
    assert FALL not in sps.entries(p) and FALL not in p._studios


def test_undo_puts_everything_back_byte_for_byte_after_a_save(tmp_path):
    path = _copy(tmp_path)
    p = _load(path)
    p.activate_subproject(FALL)
    p.save_project(str(path))
    want = _unstamped(path)
    snap = own.snapshot(p, FALL)
    sps.give_own(p, FALL)
    p.save_project(str(path))                            # saved in between: the merge
    assert list(path.parent.glob("*.studios.json"))
    own.put_back(p, FALL, snap)
    p.save_project(str(path))
    assert _unstamped(path) == want
    q = _load(path)
    assert sps.state(q, FALL) == sps.SHARES


def test_undo_before_any_save_writes_no_new_file(tmp_path):
    path = _copy(tmp_path)
    p = _load(path)
    p.activate_subproject(FALL)
    p.save_project(str(path))
    want = _unstamped(path)
    snap = own.snapshot(p, FALL)
    sps.give_own(p, FALL)
    own.put_back(p, FALL, snap)
    p.save_project(str(path))
    assert _unstamped(path) == want
    assert not list(path.parent.glob("*.studios.json"))


def test_a_card_added_to_the_own_studio_before_the_undo_is_kept(tmp_path):
    from src.video_studio.models import Scene
    p = _load(_copy(tmp_path))
    snap = own.snapshot(p, FALL)
    sps.give_own(p, FALL)
    sps.of(p, FALL).scenes.append(Scene(id="scene_new0000001", name="New", chapter_id="f2"))
    own.put_back(p, FALL, snap)
    assert "scene_new0000001" in _ids(sps.of(p, None))
    assert _ids(sps.of(p, None))[-1] == "scene_new0000001"


# ── On screen ──────────────────────────────────────────────────────────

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


def _open(app, win, path):
    win.current_project = WriterProject.load_project(str(path))
    win._load_project_into_ui()
    from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
    app.processEvents()
    return win.current_project


def _switch(app, win, scope):
    win.manuscript_editor.switch_subproject(scope)
    app.processEvents()


def test_the_line_sits_above_both_views_and_follows_a_switch(app, main_window, tmp_path):
    win = main_window
    p = _open(app, win, _copy(tmp_path))
    from src.ui import studio_series_ui               # B.6: the offer goes first; Not now
    studio_series_ui.not_now(win)                     # leaves the line to B.3's words
    sw = win.video_studio_widget
    line = sw.own_line
    root = sw.layout()
    assert root.indexOf(line) == root.indexOf(sw.views) - 1    # above Studio and Board
    assert not line.isVisibleTo(sw)
    _switch(app, win, FALL)
    assert line.isVisibleTo(sw) and "The Fall shares Night Shift's Studio." in line.text()
    assert sw._status_label.text().startswith("Shared with Night Shift: ")
    for view in (0, 1):                                        # both views
        sw.views.setCurrentIndex(view)
        app.processEvents()
        assert line.isVisibleTo(sw)
    _switch(app, win, None)
    assert not line.isVisibleTo(sw)
    assert p is win.current_project


def test_give_it_its_own_from_the_line_then_undo(app, main_window, tmp_path, monkeypatch):
    win = main_window
    path = _copy(tmp_path)
    p = _open(app, win, path)
    _switch(app, win, FALL)
    win._auto_save_project()
    app.processEvents()
    want = _unstamped(path)
    sw = win.video_studio_widget
    asked = []
    monkeypatch.setattr(own, "ask", lambda mw, text: asked.append(text) or False)
    sw.own_line.linkActivated.emit("give")                    # Cancel: nothing changes
    assert sps.state(p, FALL) == sps.SHARES and len(asked) == 1
    assert "2 scene cards and 1 deck tied to its chapters go with it" in asked[0]
    monkeypatch.setattr(own, "ask", lambda mw, text: True)
    sw.own_line.linkActivated.emit("give")
    app.processEvents()
    assert sps.state(p, FALL) == sps.OWN
    assert sw._canvas._studio is sps.of(p, FALL)
    assert sorted(sw._canvas._cards) == ["scene_b00000002", "scene_b00000003"]
    assert not sw.own_line.isVisibleTo(sw)                    # an own Studio with cards
    assert sw._status_label.text().startswith("The Fall's Studio: 2 scene(s)")
    assert "The Fall has a Studio of its own." in win.statusBar().currentMessage()
    win.manuscript_editor.manuscript_tree.run_undo()          # Undo on the status bar
    app.processEvents()
    assert sps.state(p, FALL) == sps.SHARES
    assert sw._canvas._studio is sps.of(p, None)
    assert sw.own_line.isVisibleTo(sw)
    win._auto_save_project()
    app.processEvents()
    assert _unstamped(path) == want
    assert not list(path.parent.glob("*.studios.json"))


def test_the_line_wraps_before_it_is_cut(app, main_window, tmp_path):
    win = main_window
    p = _open(app, win, _copy(tmp_path))
    p.subprojects[0].name = "The Fall of the House on the Long Shingle Beach at Low Water"
    _switch(app, win, FALL)
    line = win.video_studio_widget.own_line
    assert line.wordWrap()
    one = line.fontMetrics().height()
    assert line.heightForWidth(300) > one                    # two lines or more at 300 px
    assert line.minimumSizeHint().width() < 300
