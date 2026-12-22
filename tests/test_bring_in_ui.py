"""B.7: Bring in… on screen, and each place the Studio writes over a file
a card names (subproject_studios.md, *Bring in ▸ Its cards, as a copy*;
danger 8). Written before the code.

On copies of B.1's from-before projects: ``novel_studio`` (one subproject)
and ``hybrid_studio`` (Night Shift with The Fall, The Return and Harbour
Talk), where The Fall is given a Studio of its own. No model, no ffmpeg
(the stitcher and the duration probe are stood in for), no video backend
(a fake writer stands in), no full SettingsDialog; the app is never
started."""

from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.data import safe_store, studio_cards as sc  # noqa: E402
from src.models import subproject_studios as sps  # noqa: E402
from src.models.project import WriterProject  # noqa: E402
from src.ui import studio_own_ui as own  # noqa: E402
from src.ui import studio_series_ui as series  # noqa: E402
from src.ui import studio_words as words  # noqa: E402
from src.ui.video_studio import bring_in_ui as bi  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_b"
FALL = "c813eea4"
B2, B3 = "scene_b00000002", "scene_b00000003"


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    series._HIDDEN.clear()
    bi.forget_notes()
    yield
    safe_store._reset_for_tests()
    series._HIDDEN.clear()
    bi.forget_notes()


def _copy(tmp_path, name="hybrid_studio"):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _load(path):
    return WriterProject.load_project(str(path))


def _root(path):
    return Path(path).with_name(Path(path).stem + "_video_studio")


def _setup(tmp_path):
    """The hybrid, its clips pointed at this copy's files, The Fall given
    its own Studio, saved and reopened."""
    path = _copy(tmp_path)
    p = _load(path)
    root = _root(path)
    for card in sps.all_cards(p):
        for clip in card.clips:
            clip.file_path = str(root / "scenes" / card.id / Path(clip.file_path).name)
    sps.give_own(p, FALL)
    p.save_project(str(path))
    return path, _load(path)


def _tree(folder):
    folder = Path(folder)
    return {str(f.relative_to(folder)): hashlib.sha1(f.read_bytes()).hexdigest()
            for f in sorted(folder.rglob("*")) if f.is_file()}


class _Win:
    def __init__(self, project, sw=None):
        self.current_project = project
        self.video_studio_widget = sw


def _studio(app, p, width=1440):
    from src.ui.video_studio.studio_widget import VideoStudioWidget
    w = VideoStudioWidget()
    w.set_project(p)
    w._bring_in_mw = _Win(p, w)
    bi.install(w._bring_in_mw)
    own.show_on(w, p)
    w.resize(width, 700)
    w.show()
    app.processEvents()
    bi.show(w, p)
    return w


def _view(sw, index, app):
    sw.view_switch.changed.emit(index)
    sw.views.setCurrentIndex(index)
    app.processEvents()
    bi.show(sw, sw._project)


# ── The control ────────────────────────────────────────────────────────

def test_not_shown_in_a_project_with_one_subproject(app, tmp_path):
    p = _load(_copy(tmp_path, "novel_studio"))
    sw = _studio(app, p)
    try:
        btn, entry = bi.controls(sw)
        for view in (0, 1):
            _view(sw, view, app)
            assert not btn.isVisibleTo(sw) and not entry.isVisible()
    finally:
        sw.close()


def test_a_button_beside_more_where_there_is_room_else_an_entry_under_it(app, tmp_path):
    path, p = _setup(tmp_path)
    sw = _studio(app, p, width=1440)
    try:
        btn, entry = bi.controls(sw)
        _view(sw, 1, app)                                   # the Board: on the second row
        assert btn.isVisibleTo(sw) and not entry.isVisible()
        _view(sw, 0, app)                                   # the Studio view, wide
        assert btn.isVisibleTo(sw) and not entry.isVisible()
        sw.resize(480, 700)                                 # narrow: under More ▾
        app.processEvents()
        bi.show(sw, p)
        assert not btn.isVisibleTo(sw) and entry.isVisible()
        acts = sw.more_btn.menu().actions()
        series_entry = series.entries(sw)[0]
        assert acts.index(entry) < acts.index(series_entry)    # B.6's entry stays last
        assert btn.text() == words.BRING_IN and entry.text() == words.BRING_IN
    finally:
        sw.close()


# ── The box ────────────────────────────────────────────────────────────

def test_the_box_lists_the_other_studios_cards_in_story_order_grouped_by_part(app, tmp_path):
    path, p = _setup(tmp_path)
    box = bi.BringInBox(None, p)
    try:
        assert [box.source.itemText(i) for i in range(box.source.count())] == ["The Fall"]
        heads = [box.tree.topLevelItem(i).text(0) for i in range(box.tree.topLevelItemCount())]
        fall = p.get_subproject(FALL).manuscript.chapters
        assert heads == [f"Chapter 1: {fall[0].title}", f"Chapter 2: {fall[1].title}"]
        assert list(box.items) == [B2, B3]
        assert box.items[B2].text(0).startswith("The tide comes in")
        assert not box.copy_btn.isEnabled()                     # nothing ticked
        box.all.setChecked(True)
        assert box.ticked() == [B2, B3] and box.copy_btn.isEnabled()
        assert box.line.text() == ("Copies are yours to change. Their files are shared with "
                                   "The Fall until you change one.")
        main = p.get_main_manuscript().chapters
        assert [box.under.itemText(i) for i in range(box.under.count())] == \
            ["No chapter"] + [f"Chapter {c.number}: {c.title}" for c in main]
    finally:
        box.deleteLater()


def test_the_box_lists_nothing_for_an_owner_with_no_cards(app, tmp_path):
    path, p = _setup(tmp_path)
    owner = sps.of(p, FALL)
    for cid in [c.id for c in owner.scenes]:
        owner.delete_scene(cid)
    box = bi.BringInBox(None, p)
    try:
        assert box.source.count() == 0 and not box.items
        assert box.none.isVisibleTo(box) and box.none.text() == words.BRING_NONE
        assert not box.tree.isVisibleTo(box) and not box.under.isVisibleTo(box)
        assert not box.copy_btn.isEnabled()
    finally:
        box.deleteLater()


def test_cancel_changes_nothing(app, tmp_path, monkeypatch):
    path, p = _setup(tmp_path)
    dump, files = p.model_dump(mode="json"), _tree(path.parent)
    shown = []
    monkeypatch.setattr(bi, "run_box", lambda box: shown.append(box) or False)
    assert bi.open_box(_Win(p)) is False and shown
    assert p.model_dump(mode="json") == dump and _tree(path.parent) == files


def test_opening_the_box_makes_no_studio_where_the_project_had_none(app):
    from src.video_studio.models import Scene
    p = WriterProject(name="No Studio")
    sp = p.create_subproject("Other")                 # its own Studio, with a card
    sps.of(p, sp.id).add_scene(Scene(id="scene_other1", name="One"))
    assert sps.of(p, None) is None
    box = bi.BringInBox(None, p)
    try:
        assert list(box.items) == ["scene_other1"]
        assert sps.of(p, None) is None and p.video_studio is None
    finally:
        box.deleteLater()


def test_the_box_fits_1024_by_600_and_150_percent_in_both_themes(app, tmp_path, monkeypatch):
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import QApplication, QLabel
    from src.ui import theme
    path, p = _setup(tmp_path)
    base = QFont(app.font())
    try:
        for nocturne in (False, True):
            monkeypatch.setattr(theme, "is_nocturne", lambda n=nocturne: n)
            for scale in (1.0, 1.5):
                font = QFont(base)
                font.setPointSizeF(base.pointSizeF() * scale)
                app.setFont(font)
                box = bi.BringInBox(None, p)
                box.resize(min(box.width(), 1024), min(box.height(), int(600 / scale)))
                box.show()
                QApplication.processEvents()
                assert box.width() <= 1024 and box.height() <= int(600 / scale)
                for b in (box.copy_btn, box.cancel_btn):
                    assert b.isVisible() and not box.area.isAncestorOf(b)
                    assert b.geometry().bottom() <= box.height()
                    assert b.width() >= b.fontMetrics().horizontalAdvance(b.text())
                for lab in box.findChildren(QLabel):
                    if lab.isVisible() and len(lab.text()) > 48:
                        assert lab.wordWrap(), lab.text()
                box.close()
                box.deleteLater()
    finally:
        app.setFont(base)


# ── Copy, the cards shown, the tooltip, Undo ───────────────────────────

def test_copy_shows_the_new_cards_chosen_says_where_they_came_from_and_undo_deletes_no_file(
        app, tmp_path, monkeypatch):
    path, p = _setup(tmp_path)
    sw = _studio(app, p)
    win = sw._bring_in_mw
    try:
        files = _tree(_root(path))
        before = sps.of(p, None).model_dump(mode="json")

        def yes(box):
            box.all.setChecked(True)
            return True
        monkeypatch.setattr(bi, "run_box", yes)
        assert bi.open_box(win)
        app.processEvents()
        copies = [c for c in sps.of(p, None).scenes if sc.copied_from(p, c)]
        assert [c.name for c in copies] == ["The tide comes in", "The call"]
        ids = [c.id for c in copies]
        assert sw.studio_view.chosen == ids[0]
        chosen = {cid for cid, card in sw._canvas._cards.items() if card.isSelected()}
        assert chosen == set(ids)
        sw.studio_view.refresh()
        chips = [w for w in sw.studio_view.strip.findChildren(type(_chip(sw))) if
                 getattr(w, "scene_id", "") in ids]
        assert chips and all(w.toolTip().endswith("Copied from The Fall") for w in chips)
        assert sw._canvas._cards[ids[0]].toolTip().endswith("Copied from The Fall")
        orig = sw._canvas._cards.get("scene_b00000001")
        assert orig is not None and orig.toolTip() == ""          # nothing else marks a card
        assert bi.undo_available(win)
        assert bi.run_undo(win)
        app.processEvents()
        assert sps.of(p, None).model_dump(mode="json") == before
        assert _tree(_root(path)) == files
        assert not bi.undo_available(win)
    finally:
        sw.close()


def _chip(sw):
    from src.ui.video_studio.scene_strip import SceneChip
    return SceneChip.__new__(SceneChip)


# ── Each place the Studio writes over a file a card names (danger 8) ───

class _Result:
    def __init__(self, out):
        self.success = True
        self.output_path = out
        self.sidecar_path = out.with_name(out.name + ".json")
        self.is_placeholder = False
        self.error = ""
        self.duration_seconds = 1.0


class _Writer:
    """A fake backend: writes NEW to the path it is given."""
    name = "fake"
    label = "Fake"

    def __init__(self):
        self.wrote = []

    def is_installed(self):
        return True

    def generate(self, req):
        req.output_path.parent.mkdir(parents=True, exist_ok=True)
        req.output_path.write_bytes(b"NEW")
        self.wrote.append(req.output_path)
        return _Result(req.output_path)

    synthesize = generate


def _shared_clip(p, path, name):
    """b2 (The Fall's) holds ``name`` in its own folder, a copy of b2 in
    the shared Studio names it too, and b2 then drops it: the next file b2
    makes is worked out to the same name."""
    _s, orig = sps.find_card(p, B2)
    f = _root(path) / "scenes" / B2 / name
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(b"OLD")
    return orig, f


def _sw_for(app, p, monkeypatch):
    sw = _studio(app, p)
    w = _Writer()
    sw._current_backend = w
    monkeypatch.setattr(sw, "_promote_to_real_image_backend", lambda: w)
    monkeypatch.setattr(sw, "_ensure_resources_for", lambda b: True)
    monkeypatch.setattr(sw, "_refine_prompt_if_enabled", lambda text, target="": text)
    return sw, w


@pytest.mark.parametrize("shared", [True, False])
@pytest.mark.parametrize("where", ["clip", "still", "action", "slideshow"])
def test_each_studio_place_never_writes_over_another_cards_file(app, tmp_path, monkeypatch,
                                                                 where, shared):
    from PyQt6.QtWidgets import QMessageBox
    from src.video_studio.models import ActionImage, SceneAction, VideoClip
    monkeypatch.setattr(QMessageBox, "warning", staticmethod(lambda *a, **k: None))
    monkeypatch.setattr(QMessageBox, "question",
                        staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
    path, p = _setup(tmp_path)
    p.activate_subproject(FALL)
    _s, orig = sps.find_card(p, B2)
    orig.prompt = "A wave"
    orig.clips = []
    orig.favorite_clip_id = None
    act = None
    if where == "clip":
        f = _root(path) / "scenes" / B2 / "clip_001_fake.mp4"
    elif where == "still":
        f = _root(path) / "scenes" / B2 / "still_001_fake.png"
    elif where == "slideshow":
        f = _root(path) / "scenes" / B2 / "slideshow_001.mp4"
    else:
        act = SceneAction(name="The wave", description="It breaks")
        orig.actions = [act]
        f = _root(path) / "scenes" / B2 / "actions" / act.id / "slide_001_fake.png"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(b"OLD")
    # the file, named by b2 until now
    if where == "action":
        act.images = [ActionImage(file_path=str(f))]
    else:
        orig.clips = [VideoClip(file_path=str(f), clip_type="slideshow"
                                if where == "slideshow" else "video")]
    if shared:
        sc.copy_in(p, FALL, [B2], "main")
    # b2 drops it (kept on disk); the next one is worked out to its name
    if where == "action":
        act.images = []
    else:
        orig.clips = []
    sw, w = _sw_for(app, p, monkeypatch)
    try:
        if where == "clip":
            sw._generate_clip_for_scene(B2)
        elif where == "still":
            sw._generate_image_for_scene(B2)
        elif where == "action":
            sw._generate_image_for_action(orig, act)
        else:
            slide = _root(path) / "scenes" / B2 / "one.png"
            slide.write_bytes(b"PNG")
            act2 = SceneAction(name="Beat")
            act2.images = [ActionImage(file_path=str(slide))]
            orig.actions = [act2]
            import src.video_studio.stitcher as st

            def fake_stitch(paths, out, clip_durations=None):
                out.write_bytes(b"NEW")
                w.wrote.append(out)
                return _Result(out)
            monkeypatch.setattr(st, "stitch_clips", fake_stitch)
            monkeypatch.setattr(st, "ffmpeg_available", lambda: True)
            sw._stitch_slide_deck_for_scene(B2)
        assert len(w.wrote) == 1
        made = w.wrote[0]
        if shared:
            assert made != f and made.parent == f.parent
            assert f.read_bytes() == b"OLD"                     # the copy's file untouched
        else:
            assert made == f and f.read_bytes() == b"NEW"       # in place, as today
    finally:
        sw.close()


@pytest.mark.parametrize("shared", [True, False])
@pytest.mark.parametrize("where", ["tts", "import"])
def test_the_scene_editors_narration_never_writes_over_another_cards_file(
        app, tmp_path, monkeypatch, where, shared):
    from PyQt6.QtWidgets import QFileDialog, QMessageBox
    from src.ui.video_studio.scene_editor import SceneEditorDialog
    from src.video_studio.models import Narration
    import src.video_studio.tts.base as tts_base
    import src.video_studio.tts.registry as tts_reg
    monkeypatch.setattr(QMessageBox, "warning", staticmethod(lambda *a, **k: None))
    monkeypatch.setattr(tts_base, "probe_audio_duration_seconds", lambda p: 0.0)
    path, p = _setup(tmp_path)
    _s, orig = sps.find_card(p, B2)
    w = _Writer()
    audio = _root(path) / "scenes" / B2 / "audio"
    audio.mkdir(parents=True, exist_ok=True)
    f = audio / ("narration_fake.aiff" if where == "tts" else "narration_imported.wav")
    if where == "tts":
        import sys
        if sys.platform != "darwin":
            f = audio / "narration_fake.wav"
    f.write_bytes(b"OLD")
    orig.narration = Narration(audio_path=str(f))
    if shared:
        sc.copy_in(p, FALL, [B2], "main")
    dlg = SceneEditorDialog(orig, project=p, project_dir=p.project_path)
    try:
        if where == "tts":
            monkeypatch.setattr(tts_reg, "get_tts_backend", lambda name: w)
            dlg._narration_text.setPlainText("The tide comes in.")
            monkeypatch.setattr(dlg._tts_combo, "currentData", lambda *a: "fake")
            dlg._on_generate_tts()
            made = w.wrote[0]
        else:
            src = tmp_path / "take.wav"
            src.write_bytes(b"NEW")
            monkeypatch.setattr(QFileDialog, "getOpenFileName",
                                staticmethod(lambda *a, **k: (str(src), "")))
            dlg._on_import_audio()
            made = Path(orig.narration.audio_path)
        assert Path(orig.narration.audio_path) == made
        if shared:
            assert made != f and made.parent == f.parent and f.read_bytes() == b"OLD"
        else:
            assert made == f and f.read_bytes() == b"NEW"
    finally:
        dlg.deleteLater()


# ── On screen: the status bar, the writer's save ───────────────────────

@pytest.fixture
def main_window(app, monkeypatch):
    import pwd
    if Path.home() == Path(pwd.getpwuid(os.getuid()).pw_dir):
        pytest.skip("needs HOME set to a scratch folder (the main window reads settings)")
    from PyQt6.QtWidgets import QMessageBox, QToolTip
    told = []
    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(
            lambda *a, **k: told.append(a) or QMessageBox.StandardButton.No))
    from src.ui import screen_groups as sg
    from src.ui.main_window import MainWindow
    style, tips = app.styleSheet(), QToolTip.palette()
    monkeypatch.setattr(MainWindow, "_startup_load_project", lambda self: None)
    monkeypatch.setattr(MainWindow, "_confirm_unsaved_changes", lambda self: True)
    win = MainWindow()
    win._told = told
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


def test_in_the_window_the_status_bar_says_it_with_undo_until_the_writers_save(
        app, main_window, tmp_path, monkeypatch):
    win = main_window
    path, _p = _setup(tmp_path)
    win.current_project = WriterProject.load_project(str(path))
    win._load_project_into_ui()
    from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
    app.processEvents()
    p = win.current_project
    sw = win.video_studio_widget
    btn, entry = bi.controls(sw)
    assert btn.isVisibleTo(sw) or entry.isVisible()

    def yes(box):
        box.all.setChecked(True)
        return True
    monkeypatch.setattr(bi, "run_box", yes)
    (btn.click() if btn.isVisibleTo(sw) else entry.trigger())
    app.processEvents()
    assert win.statusBar().currentMessage().startswith("Copied 2 cards from The Fall")
    copies = [c for c in sps.of(p, None).scenes if sc.copied_from(p, c)]
    assert len(copies) == 2
    tree = win.manuscript_editor.manuscript_tree
    tree.run_undo()                                           # Undo on the status bar
    app.processEvents()
    assert not [c for c in sps.of(p, None).scenes if c.id in {x.id for x in copies}]
    bi.open_box(win)                                          # again, then the writer saves
    app.processEvents()
    assert bi.undo_available(win)
    win._save_project()
    app.processEvents()
    assert not bi.undo_available(win)
    assert not win._told


def test_a_novel_from_before_saves_byte_for_byte_with_no_studios_file(app, tmp_path):
    path = _copy(tmp_path, "novel_studio")
    _load(path).save_project(str(path))         # saved once by this code (as B.6's test)
    raw = path.read_bytes()
    p = _load(path)
    sw = _studio(app, p)
    try:
        btn, entry = bi.controls(sw)
        assert not btn.isVisibleTo(sw) and not entry.isVisible()
    finally:
        sw.close()
    p.save_project(str(path))
    from src.data import studio_store
    assert not studio_store.path(p).exists()
    assert _unstamped(path.read_bytes()) == _unstamped(raw)


def _unstamped(data):
    import re
    data = re.sub(rb',\n  "updated_at": "[^"]*"\n}\s*$', b"\n}", data)
    data = re.sub(rb'\n  "project_path": "[^"]*",', b"", data)
    return re.sub(rb'"last_updated": "[^"]*"', b'"last_updated": ""', data)
