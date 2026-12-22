"""B.2: every reader, the right Studio (subproject_studios.md, dangers 3 to
7 and 11). Written before the code.

A real main window on a copy of the hybrid project saved before phase B
(tests/fixtures/before_phase_b/hybrid_studio: a Novel, two novellas and a
podcast, cards tied to parts of each), with one Studio of its own added
(The Fall's). No model, no ffmpeg, no video backend runs: the one
"backend" here is a fake that writes nothing."""

from __future__ import annotations

import json
import os
import re
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_b"

from src.data import safe_store  # noqa: E402
from src.models import subproject_studios as studios  # noqa: E402
from src.models.project import WriterProject  # noqa: E402
from src.video_studio.models import Scene  # noqa: E402

FALL = "c813eea4"          # The Fall (f1, f2): given a Studio of its own here
RETURN = "8f435532"        # The Return (r1, r2): shares
TALK = "de8f27d6"          # Harbour Talk, a podcast (e1, e2): shares


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _quiet_store():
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


def _copy(tmp_path, name="hybrid_studio"):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _with_own(tmp_path):
    """The hybrid with The Fall given a Studio of its own, saved."""
    path = _copy(tmp_path)
    p = WriterProject.load_project(str(path))
    studios.give_own(p, FALL)
    p.save_project(str(path))
    return path


def _open(app, win, path):
    win.current_project = WriterProject.load_project(str(path))
    win._load_project_into_ui()
    from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
    app.processEvents()
    return win.current_project


def _switch(app, win, scope):
    win.manuscript_editor.switch_subproject(scope)
    app.processEvents()


def _ids(st):
    return [c.id for c in st.scenes]


def _unstamped(path):
    data = re.sub(rb',\n  "updated_at": "[^"]*"\n}\s*$', b"\n}", Path(path).read_bytes())
    data = re.sub(rb'\n  "project_path": "[^"]*",', b"", data)
    return re.sub(rb'"last_updated": "[^"]*"', b'"last_updated": ""', data)


def _parts(sw):
    """The Studio screen's parts, by identity (none is built on a switch)."""
    return [id(x) for x in (sw, sw._canvas, sw._chapter_combo, getattr(sw, "studio_view", None),
                            getattr(getattr(sw, "studio_view", None), "strip", None),
                            getattr(getattr(sw, "studio_view", None), "inspector", None),
                            getattr(sw, "views", None), getattr(sw, "more_btn", None))]


# ── The screen follows a switch ────────────────────────────────────────

def test_an_own_studio_shows_its_cards_only_and_nothing_is_built(app, main_window, tmp_path):
    from src.ui import studio_follow, subproject_switch as ss
    win = main_window
    p = _open(app, win, _with_own(tmp_path))
    sw = win.video_studio_widget
    shared = studios.of(p, None)
    assert sw._canvas._studio is shared
    parts, n_widgets = _parts(sw), len(sw.findChildren(type(sw._canvas)))
    studio_follow.calls.clear()
    ss.calls.clear()
    _switch(app, win, FALL)
    own = studios.of(p, FALL)
    assert own is not shared and p.video_studio is own
    assert sw._canvas._studio is own
    assert sorted(sw._canvas._cards) == ["scene_b00000002", "scene_b00000003"]
    assert studio_follow.calls == {"load": 1} and ss.calls["video_studio"] == 1
    if sw.views.currentIndex() == 0:                 # the Studio view's strip too
        app.processEvents()
        assert {s.id for s in sw.studio_view.strip.scenes} <= set(_ids(own))
    assert "The Fall's Studio: 2 scene(s)" in sw._status_label.text()
    _switch(app, win, None)
    assert sw._canvas._studio is shared
    assert "scene_b00000002" not in sw._canvas._cards
    assert "scene_b00000001" in sw._canvas._cards
    assert studio_follow.calls == {"load": 2} and ss.calls["video_studio"] == 2
    assert _parts(sw) == parts
    assert len(sw.findChildren(type(sw._canvas))) == n_widgets


def test_two_sharing_subprojects_do_not_reload_or_mark_the_project_changed(app, main_window,
                                                                           tmp_path):
    from src.ui import studio_follow
    win = main_window
    p = _open(app, win, _with_own(tmp_path))
    sw = win.video_studio_widget
    shared = studios.of(p, None)
    assert shared.active_chapter_id == "f1"          # The Fall's part, kept at open
    emitted = []
    sw.contentChanged.connect(lambda: emitted.append(1))
    studio_follow.calls.clear()
    loads = []
    real = sw._canvas.load_studio
    sw._canvas.load_studio = lambda st: (loads.append(st), real(st))
    for scope in (RETURN, TALK, None):
        _switch(app, win, scope)
    assert loads == [] and "load" not in studio_follow.calls
    assert studio_follow.calls["parts"] == 3
    assert emitted == []
    assert shared.active_chapter_id == "f1"
    assert sw._chapter_combo.currentIndex() == 0      # shown as "All"
    assert sw._active_chapter_id() == ""              # so nothing new is tied to f1


def test_a_part_in_no_subproject_is_still_cleared(app, main_window, tmp_path):
    win = main_window
    p = _open(app, win, _with_own(tmp_path))
    sw = win.video_studio_widget
    p.video_studio.active_chapter_id = "gone"
    sw._populate_chapter_combo()
    assert p.video_studio.active_chapter_id == ""


def test_an_edit_then_a_switch_is_saved_in_the_studio_it_was_made_in(app, main_window,
                                                                    tmp_path, monkeypatch):
    win = main_window
    path = _with_own(tmp_path)
    p = _open(app, win, path)
    sw = win.video_studio_widget
    _switch(app, win, FALL)
    flushed = []
    real = win._flush_video_studio_autosave
    monkeypatch.setattr(win, "_flush_video_studio_autosave",
                        lambda: (flushed.append(p.video_studio), real()))
    sw._studio().add_scene(Scene(id="scene_justnow", name="Just now", chapter_id="f2"))
    sw.contentChanged.emit()                         # the 2.5 s autosave is waiting
    _switch(app, win, None)
    assert flushed and flushed[0] is studios.of(p, FALL)   # flushed before the swap
    assert not win._video_studio_autosave_timer.isActive()
    assert "scene_justnow" in _ids(studios.of(p, FALL))
    assert "scene_justnow" not in _ids(studios.of(p, None))
    q = WriterProject.load_project(str(path))
    assert "scene_justnow" in _ids(studios.of(q, FALL))


# ── Late results (danger 5) ────────────────────────────────────────────

def test_a_clip_that_finishes_after_a_switch_lands_on_its_card(app, main_window, tmp_path,
                                                                monkeypatch):
    from src.video_studio.backends.base import GenerationResult
    win = main_window
    p = _open(app, win, _with_own(tmp_path))
    sw = win.video_studio_widget
    _switch(app, win, FALL)
    card = studios.of(p, FALL).get_scene("scene_b00000002")
    card.prompt = "Waves over the sea wall."
    shared_before = studios.of(p, None).model_dump(mode="json")
    clips_before = len(card.clips)

    class Fake:
        name, label = "fake", "Fake"

        def is_installed(self):
            return True

        def generate(self, req):                     # the writer opens another meanwhile
            _switch(app, win, None)
            return GenerationResult(success=True, output_path=Path(req.output_path),
                                    sidecar_path=Path(str(req.output_path) + ".json"),
                                    is_placeholder=True)
    monkeypatch.setattr(sw, "_ensure_resources_for", lambda backend: True)
    monkeypatch.setattr(sw, "_refine_prompt_if_enabled", lambda text, target="video": text)
    sw._current_backend = Fake()
    sw._generate_clip_for_scene("scene_b00000002")
    assert len(card.clips) == clips_before + 1
    assert studios.find_card(p, "scene_b00000002") == (FALL, card)
    assert studios.of(p, None).model_dump(mode="json") == shared_before
    assert sw._canvas._studio is studios.of(p, None)
    assert "scene_b00000002" not in sw._canvas._cards


# ── Editors keep their Studio (danger 4) ───────────────────────────────

def test_a_window_left_open_reads_and_saves_the_parts_it_opened_on(app, main_window, tmp_path):
    from src.ui import studio_follow
    win = main_window
    p = _open(app, win, _with_own(tmp_path))
    sw = win.video_studio_widget
    _switch(app, win, FALL)
    chapters, scenes = studio_follow.kept_providers(sw)
    own = studios.of(p, FALL)
    _switch(app, win, None)
    assert [c[0] for c in chapters()] == ["f1", "f2"]
    assert [s.id for s in scenes()] == _ids(own)
    assert sw._save_chapter_text("f1", "The tide came in.")      # the prose window's save
    assert p.find_chapter_with_scope("f1")[1].content == "The tide came in."


# ── Opening, switching and saving a project from before ────────────────

def _counted(raw):
    """A subproject's word count is written the first time it is opened
    (J.1, before phase B): not the Studio's."""
    return re.sub(rb'"total_word_count": \d+', b'"total_word_count": 0', raw)


@pytest.mark.parametrize("name", ["hybrid_studio", "novel_studio"])
def test_a_project_from_before_switches_each_way_and_saves_unchanged(app, main_window,
                                                                     tmp_path, name):
    win = main_window
    path = _copy(tmp_path, name)
    stored = json.loads(path.read_text())["video_studio"]
    p = _open(app, win, path)
    win._flush_video_studio_autosave()
    saved = _unstamped(path)

    def each_way():
        for sp in list(p.subprojects) + [None]:
            _switch(app, win, getattr(sp, "id", None))
        for sp in reversed(list(p.subprojects)):
            _switch(app, win, sp.id)
        _switch(app, win, None)
        win._flush_video_studio_autosave()
    each_way()
    assert _counted(_unstamped(path)) == _counted(saved)
    assert json.loads(path.read_text())["video_studio"] == stored   # its part last worked on too
    once = _unstamped(path)
    each_way()                                       # the counts are there now: byte for byte
    assert _unstamped(path) == once
    assert not path.with_name(path.stem + ".studios.json").exists()


# ── The chat's reach says which Studio ─────────────────────────────────

def test_the_chats_reach_works_on_the_open_studio_and_says_so(tmp_path):
    from src.ai import chat_reach
    path = _with_own(tmp_path)
    p = WriterProject.load_project(str(path))
    p.activate_subproject(FALL)
    change = chat_reach.create_scene(p, "f1", {"name": "Sea wall"})
    assert "It is in The Fall's Studio." in change.note
    sid = change.extra["scene_id"]
    assert studios.find_card(p, sid)[0] == FALL
    q = WriterProject.load_project(str(_copy(tmp_path / "plain")))
    plain = chat_reach.create_scene(q, "c1", {"name": "Office"})
    assert plain.note.endswith("when you are ready.")                 # one Studio: as before


# ── Files go only when no Studio names them (danger 7) ─────────────────

def test_a_file_two_studios_name_goes_only_with_the_second_card(tmp_path):
    from src.ui import studio_follow
    from src.video_studio.models import VideoClip
    path = _with_own(tmp_path)
    p = WriterProject.load_project(str(path))
    shared, own = studios.of(p, None), studios.of(p, FALL)
    clip = tmp_path / "shared_clip.mp4"
    clip.write_bytes(b"abc")
    a = shared.get_scene("scene_b00000001")
    b = own.get_scene("scene_b00000002")
    for card in (a, b):
        card.clips = [VideoClip(file_path=str(clip), sidecar_path="", backend="upload")]
    said = []
    sw = SimpleNamespace(_project=p, _update_status=said.append)
    deleted, kept = studio_follow.delete_card(sw, shared, a)
    assert clip.exists() and kept == [str(clip)] and deleted == []
    assert said and "another card still uses" in said[0]
    assert shared.get_scene(a.id) is None
    deleted, kept = studio_follow.delete_card(sw, own, b)
    assert not clip.exists() and deleted == [str(clip)]


def test_an_editor_keeps_a_file_another_studio_names(tmp_path):
    from src.video_studio.models import VideoClip
    from src.video_studio.pending_removals import PendingRemovals
    path = _with_own(tmp_path)
    p = WriterProject.load_project(str(path))
    picture = tmp_path / "still.png"
    picture.write_bytes(b"png")
    studios.of(p, FALL).get_scene("scene_b00000002").clips = [
        VideoClip(file_path=str(picture), sidecar_path="", backend="upload")]
    pending = PendingRemovals()
    pending.add(str(picture))
    removed, left = pending.finish(True, studios.of(p, None), p)   # the shared Studio's editor
    assert picture.exists() and left == [str(picture)] and removed == []
    pending.add(str(picture))
    removed, _left = pending.finish(True, studios.of(p, None))     # the one-Studio check, as before
    assert removed == [str(picture)]


# ── After a checkpoint is restored ─────────────────────────────────────

def test_a_restored_checkpoint_splits_afresh_and_the_screen_shows_the_open_one(app, main_window,
                                                                              tmp_path):
    win = main_window
    path = _with_own(tmp_path)
    p = _open(app, win, path)
    _switch(app, win, FALL)
    win._flush_video_studio_autosave()
    win._after_checkpoint_restore()                  # reads the project again from disk
    app.processEvents()
    q = win.current_project
    assert q is not p
    sw = win.video_studio_widget
    assert sw._project is q
    assert q.active_subproject_id == FALL
    assert sw._canvas._studio is studios.of(q, FALL) is q.video_studio
    assert sorted(_ids(studios.of(q, FALL))) == ["scene_b00000002", "scene_b00000003"]
    assert "scene_b00000002" not in _ids(studios.of(q, None))


def test_a_restored_checkpoint_reloads_every_screen_not_only_the_studio(app, main_window,
                                                                       tmp_path):
    """B.2 (a), mended 17 Dec: after a restore, Write, World and Characters
    show the project read again (as opening it does), not the one from
    before; the Studio still shows the open subproject's."""
    win = main_window
    path = _with_own(tmp_path)
    p = _open(app, win, path)
    _switch(app, win, FALL)
    win._flush_video_studio_autosave()
    win._after_checkpoint_restore()
    app.processEvents()
    q = win.current_project
    assert q is not p
    assert win.manuscript_editor.project is q
    assert win.characters_widget._project is q
    assert win.video_studio_widget._project is q
    assert q.active_subproject_id == FALL
    assert win.video_studio_widget._canvas._studio is studios.of(q, FALL)
