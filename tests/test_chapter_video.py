"""F.10: a chapter's video in the Studio.

A video added to a chapter (the tree's right-click) is copied into the
project and becomes a Studio card for that chapter; the tree marks the
chapter; the card is refined with the Studio's editors, the chapter-deck
editor among them (kept for this piece, now with a way in). Small made-up
files in ``tmp_path``; ffprobe and every render step are faked; no box
blocks; HOME is a temporary folder (``conftest``).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QMenu, QMessageBox

from src.models import project_kind as pk
from src.models.project import Chapter, Manuscript, WriterProject
from src.video_studio import chapter_video as cv
from src.video_studio.models import Scene, VideoClip, VideoStudio


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    monkeypatch.setattr(cv, "_probe", lambda path: 12.5)       # no ffprobe


class _Shown(list):
    pass


@pytest.fixture
def boxes(monkeypatch):
    """Every box answered at once (Yes to questions unless a test says)."""
    shown = _Shown()
    answer = {"question": QMessageBox.StandardButton.Yes}
    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(
            lambda *a, _n=name, **k: shown.append((_n, a[1] if len(a) > 1 else "",
                                                   a[2] if len(a) > 2 else ""))
            or answer.get(_n, QMessageBox.StandardButton.Ok)))
    shown.answer = answer
    return shown


@pytest.fixture
def notes(monkeypatch):
    from src.ui import notify
    seen = []
    for name in ("empty", "notice", "done"):
        monkeypatch.setattr(notify, name, lambda parent, title, text, *a, _n=name:
                            seen.append((_n, title, text)))
    return seen


def _project(tmp_path, kind="novel", novella=True):
    path = tmp_path / "Saga.writerproj"
    p = WriterProject(name="Saga", manuscript=Manuscript(title="Main Manuscript"))
    p.manuscript.chapters = [Chapter(id=f"m{i}", number=i, title=t, content=f"Main {i}.")
                             for i, t in enumerate(["The Storm", "The Pier", "The Letter"], 1)]
    if novella:
        fall = p.create_subproject("The Fall")
        fall.manuscript.chapters = [Chapter(id=f"f{i}", number=i, title=f"Fall {i}",
                                            content=f"Fall {i}.") for i in (1, 2)]
        p._normalize_manuscript_roots()
    if kind != "novel":
        pk.set_kind(p, kind)
    p.save_project(str(path))
    p.save_project(str(path))
    return p


def _video(tmp_path, name="trailer.mp4", data=b"\x00\x00\x00\x18ftypmp42 not really a video"):
    d = tmp_path / "my videos"
    d.mkdir(exist_ok=True)
    f = d / name
    f.write_bytes(data)
    return f


def _editor(app, p):
    from src.ui.manuscript_editor import ManuscriptEditor
    w = ManuscriptEditor()
    w.set_project(p)
    w.load_manuscript(p.manuscript)
    w.open_chapter(p.manuscript.chapters[0].id)
    w.resize(1440, 900)
    w.show()
    app.processEvents()
    w.manuscript_tree.rebuild()
    return w


def _studio(app, p):
    from src.ui.video_studio.studio_widget import VideoStudioWidget
    sw = VideoStudioWidget()
    sw.set_project(p)
    sw.resize(1024, 560)
    sw.show()
    app.processEvents()
    return sw


class _Host:
    """Stands in for the main window: the windows ``chapter_video_ui``
    looks for (its Studio, its Write screen)."""


def _host(app, p, me=None):
    from PyQt6.QtWidgets import QWidget
    host = QWidget()
    host.video_studio_widget = _studio(app, p)
    host.manuscript_editor = me
    return host


def _chapter_menu(app, w, scope, cid, monkeypatch):
    captured = []
    monkeypatch.setattr(QMenu, "exec", lambda self, *a: captured.append(self))
    tree = w.manuscript_tree
    item = tree.chapter_item(scope, cid)
    tree.chapter_menu(scope, cid, tree.viewport().mapToGlobal(tree.visualItemRect(item).center()))
    return captured[-1]


def _labels(menu):
    return [a.text() for a in menu.actions() if not a.isSeparator()]


def _kind_json(p):
    path = pk.kind_path(p)
    return json.loads(path.read_text()) if path.exists() else None


# ── Adding a video to a chapter ───────────────────────────────────────

def test_add_a_video_makes_a_card_for_the_chapter_marks_it_and_both_survive_a_reopen(
        app, tmp_path, monkeypatch, boxes):
    from src.ui.video_studio import chapter_video_ui as ui
    p = _project(tmp_path)
    src = _video(tmp_path)
    original = src.read_bytes()
    w = _editor(app, p)
    host = _host(app, p, w)
    menu = _chapter_menu(app, w, None, "m2", monkeypatch)
    labels = _labels(menu)
    assert ui.ADD in labels
    assert labels.index("Move to") < labels.index(ui.ADD) < labels.index("Delete Chapter")
    from PyQt6.QtWidgets import QFileDialog
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (str(src), "")))
    next(a for a in menu.actions() if a.text() == ui.ADD).trigger()
    app.processEvents()

    cards = cv.cards(p, "m2")
    assert len(cards) == 1
    card = cards[0]
    assert card.chapter_id == "m2" and card.name == "trailer" and card.chapter_number == 2
    clip = card.favorite_clip()
    copied = Path(clip.file_path)
    assert copied.parent == tmp_path / "Saga_video_studio" / "scenes" / card.id   # the Studio's rule
    assert copied.name.startswith("upload_001_") and copied.read_bytes() == original
    assert src.exists() and src.read_bytes() == original                         # never moved
    assert clip.backend == "upload" and clip.duration_seconds == 12.5
    assert _kind_json(p)["chapter_videos"] == {"m2": [card.id]}
    # The tree marks only that chapter.
    w.manuscript_tree.rebuild()
    tree = w.manuscript_tree
    assert tree.chapter_item(None, "m2").text(1) == "▶"
    assert tree.chapter_item(None, "m1").text(1) == "" and tree.chapter_item(None, "m3").text(1) == ""
    # The Studio opened on it: the chapter chosen, the card selected.
    sw = host.video_studio_widget
    assert sw._chapter_combo.currentData() == "m2"
    assert sw._canvas._cards[card.id].isSelected()
    assert "trailer" in sw._status_label.text()
    # Saved and opened again: both kept; the big file is not in the project file.
    p.save_project(p.project_path)
    assert b"not really a video" not in Path(p.project_path).read_bytes()
    q = WriterProject.load_project(p.project_path)
    assert [s.id for s in cv.cards(q, "m2")] == [card.id]
    assert cv.marks(q) == {"m2": 1}
    host.video_studio_widget.close()
    w.close()


def test_a_second_video_and_removing_a_card_keeps_the_file_and_the_chapter(
        app, tmp_path, monkeypatch, boxes):
    from src.ui.video_studio import chapter_video_ui as ui
    p = _project(tmp_path)
    first, second = _video(tmp_path, "trailer.mp4"), _video(tmp_path, "reading.mov")
    w = _editor(app, p)
    host = _host(app, p, w)
    ch = p.manuscript.chapters[1]
    a = ui.pick_and_add(w, p, ch, None, me=w, path=str(first))
    b = ui.pick_and_add(w, p, ch, None, me=w, path=str(second))
    assert [s.id for s in cv.cards(p, "m2")] == [a.id, b.id]
    menu = _chapter_menu(app, w, None, "m2", monkeypatch)
    sub = next(x.menu() for x in menu.actions() if x.text() == ui.VIDEO_MENU)
    assert ui.ADD not in _labels(menu)                    # one entry either way
    assert _labels(sub) == ["Open “trailer” in the Studio", "Open “reading” in the Studio",
                            ui.ADD_ANOTHER, ui.ARRANGE]
    w.manuscript_tree.rebuild()
    assert "2 videos" in w.manuscript_tree.chapter_item(None, "m2").toolTip(1)
    # The card is removed in the Studio (its own Delete scene, which asks).
    sw = host.video_studio_widget
    sw._delete_scene(a.id)
    assert first.exists() and second.exists()             # the writer's files are kept
    assert [c.id for c in p.manuscript.chapters] == ["m1", "m2", "m3"]
    assert [s.id for s in cv.cards(p, "m2")] == [b.id]
    assert cv.marks(p) == {"m2": 1}
    ui.pick_and_add(w, p, ch, None, me=w, path=str(first))   # writing again tidies the file
    assert a.id not in json.dumps(_kind_json(p))
    sw.close()
    w.close()


def test_nothing_is_overwritten_when_names_meet(tmp_path):
    src = _video(tmp_path)
    dest = tmp_path / "card"
    one = cv.copy_in(src, dest)
    other = dest / one.name.replace("upload_001", "upload_002")
    other.write_bytes(b"kept")
    two = cv.copy_in(src, dest)
    three = cv.copy_in(src, dest)
    assert len({one, two, three, other}) == 4 and other.read_bytes() == b"kept"


def test_what_cannot_be_added_says_so_and_changes_nothing(app, tmp_path, boxes, notes):
    from src.ui.video_studio import chapter_video_ui as ui
    p = _project(tmp_path)
    ch = p.manuscript.chapters[0]
    text = tmp_path / "notes.txt"
    text.write_text("words")
    empty = _video(tmp_path, "empty.mp4", b"")
    for bad in (text, empty, tmp_path / "gone.mp4"):
        assert ui.pick_and_add(None, p, ch, None, path=str(bad)) is None
    assert [b[0] for b in boxes] == ["warning"] * 3
    assert p.video_studio is None and _kind_json(p) is None
    unsaved = WriterProject(name="Unsaved")
    unsaved.manuscript.chapters = [Chapter(id="u1", number=1, title="One")]
    assert ui.pick_and_add(None, unsaved, unsaved.manuscript.chapters[0], None,
                           path=str(_video(tmp_path))) is None
    assert notes and notes[-1][1] == "Save the project first"
    assert unsaved.video_studio is None


def test_a_large_file_asks_first_with_its_size_and_the_free_space(app, tmp_path, boxes, monkeypatch):
    from src.ui.video_studio import chapter_video_ui as ui
    monkeypatch.setattr(cv, "BIG", 10)
    p = _project(tmp_path)
    ch = p.manuscript.chapters[0]
    boxes.answer["question"] = QMessageBox.StandardButton.No
    assert ui.pick_and_add(None, p, ch, None, path=str(_video(tmp_path))) is None
    kind, title, text = boxes[-1]
    assert kind == "question" and "bytes" in text and "free" in text
    assert not (tmp_path / "Saga_video_studio").exists()
    boxes.answer["question"] = QMessageBox.StandardButton.Yes
    assert ui.pick_and_add(None, p, ch, None, path=str(_video(tmp_path))) is not None
    monkeypatch.setattr(cv, "size_and_space", lambda src, root: (100, 10))
    assert ui.pick_and_add(None, p, ch, None, path=str(_video(tmp_path))) is None
    assert boxes[-1][1] == "Not enough space"


# ── A missing file ───────────────────────────────────────────────────

def test_a_missing_file_is_reported_on_the_card_and_nothing_is_lost(app, tmp_path, boxes):
    p = _project(tmp_path)
    card, _ = cv.add_video(p, _video(tmp_path), p.manuscript.chapters[0])
    copied = Path(card.favorite_clip().file_path)
    sw = _studio(app, p)
    item = sw._canvas._cards[card.id]
    assert item._note == ""
    copied.unlink()
    sw._canvas.refresh_all()
    assert sw._canvas._cards[card.id]._note == cv.MISSING_NOTE
    from src.ui.video_studio import chapter_video_ui as ui
    assert ui.open_card(None, sw, card.id)
    assert cv.MISSING_NOTE in sw._status_label.text()
    assert card in p.video_studio.scenes and p.manuscript.chapters[0].id == "m1"
    assert cv.marks(p) == {"m1": 1}
    # An older card that is not a chapter's video shows nothing new.
    old = Scene(name="Storyboard", chapter_id="m1",
                clips=[VideoClip(file_path=str(tmp_path / "nowhere.png"))])
    p.video_studio.add_scene(old)
    sw._canvas.refresh_all()
    assert sw._canvas._cards[old.id]._note == ""
    sw.close()


def test_a_moved_project_folder_finds_the_file_in_its_own_studio_folder(app, tmp_path, boxes):
    p = _project(tmp_path)
    card, _ = cv.add_video(p, _video(tmp_path), p.manuscript.chapters[0])
    saved_at = card.favorite_clip().file_path
    p.save_project(p.project_path)
    moved = tmp_path / "moved"
    moved.mkdir()
    for name in ("Saga.writerproj", "Saga_video_studio", "Saga.kind.json"):
        os.rename(tmp_path / name, moved / name)
    q = WriterProject.load_project(str(moved / "Saga.writerproj"))
    scene = q.video_studio.get_scene(card.id)
    root = cv.studio_root(q)
    assert cv.card_note(q, scene, root) == ""             # found, so not reported
    assert cv.relink(scene, root) == []
    assert scene.favorite_clip().file_path != saved_at
    assert Path(scene.favorite_clip().file_path).exists()


# ── Chapters that move ───────────────────────────────────────────────

def test_moving_the_chapter_to_another_manuscript_keeps_its_video(app, tmp_path, boxes, monkeypatch):
    from src.data import chapter_move as cm
    p = _project(tmp_path)
    card, _ = cv.add_video(p, _video(tmp_path), p.manuscript.chapters[1])
    p.save_project(p.project_path)
    fall = p.subprojects[0].id
    r = cm.move_chapters(p, [(None, "m2")], fall, project_file=p.project_path)
    assert r.moved[0].chapter_id == "m2"
    assert cv.marks(p) == {"m2": 1}
    w = _editor(app, p)
    w.manuscript_tree.rebuild()
    assert w.manuscript_tree.chapter_item(fall, "m2").text(1) == "▶"
    w.close()


def test_after_an_id_clash_the_kind_file_follows_and_undo_puts_it_back(app, tmp_path, boxes):
    from src.data import chapter_move as cm
    p = _project(tmp_path)
    card, _ = cv.add_video(p, _video(tmp_path), p.manuscript.chapters[1])
    fall = p.subprojects[0].id
    p.get_manuscript_for(fall).chapters[0].id = "m2"           # the same id as main's "The Pier"
    p.save_project(p.project_path)
    path = pk.kind_path(p)
    before = path.read_bytes()
    r = cm.move_chapters(p, [(None, "m2")], fall, project_file=p.project_path)
    new = r.moved[0].chapter_id
    assert new != "m2" and card.chapter_id == new
    assert _kind_json(p)["chapter_videos"] == {new: [card.id]}
    assert cv.marks(p) == {new: 1}
    cm.undo(p, r, project_file=p.project_path)
    assert card.chapter_id == "m2" and path.read_bytes() == before


# ── Refining: the chapter-deck editor's way in ───────────────────────

class _Done:
    def __init__(self, ok=True, path=None, error=""):
        self.success, self.output_path, self.error = ok, path, error


def test_the_deck_editor_opens_from_the_chapter_and_from_its_card(app, tmp_path, boxes, monkeypatch):
    from PyQt6.QtWidgets import QDialog
    from src.ui.video_studio import chapter_video_ui as ui
    from src.ui.video_studio.chapter_deck_editor import ChapterDeckEditorDialog
    p = _project(tmp_path)
    w = _editor(app, p)
    host = _host(app, p, w)
    ch = p.manuscript.chapters[1]
    a = ui.pick_and_add(w, p, ch, None, me=w, path=str(_video(tmp_path, "a.mp4")))
    opened = []
    monkeypatch.setattr(ChapterDeckEditorDialog, "exec",
                        lambda self: opened.append(self) or QDialog.DialogCode.Rejected)
    menu = _chapter_menu(app, w, None, "m2", monkeypatch)
    sub = next(x.menu() for x in menu.actions() if x.text() == ui.VIDEO_MENU)
    next(x for x in sub.actions() if x.text() == ui.ARRANGE).trigger()
    dlg = opened[-1]
    assert [s.scene_id for s in dlg._deck.segments] == [a.id]
    assert dlg.minimumWidth() <= 640 and dlg.minimumHeight() <= 480       # fits 1024 × 600
    assert dlg._move_up_btn.text() == "↑ Up" and dlg._move_down_btn.text() == "↓ Down"
    # A second video joins the same deck at the end; nothing already there changes.
    dlg._deck.segments[0].transition_seconds = 1.3
    b = ui.pick_and_add(w, p, ch, None, me=w, path=str(_video(tmp_path, "b.mp4")))
    entries = ui._card_actions(host.video_studio_widget, b.id)
    assert [t for t, _cb in entries] == [ui.ARRANGE]
    entries[0][1]()
    deck = opened[-1]._deck
    assert [s.scene_id for s in deck.segments] == [a.id, b.id]
    assert deck.segments[0].transition_seconds == 1.3
    assert len(p.video_studio.chapter_decks) == 1
    # A card with no chapter has no such entry.
    loose = p.video_studio.add_scene(Scene(name="Loose"))
    assert ui._card_actions(host.video_studio_widget, loose.id) == []
    host.video_studio_widget.close()
    w.close()


def test_the_render_is_faked_and_never_harms_a_file_already_there(app, tmp_path):
    from src.video_studio.models import ChapterDeck, ChapterDeckSegment, VoiceoverSegment
    p = _project(tmp_path)
    a, _ = cv.add_video(p, _video(tmp_path, "a.mp4"), p.manuscript.chapters[0])
    b, _ = cv.add_video(p, _video(tmp_path, "b.mp4"), p.manuscript.chapters[0])
    deck = ChapterDeck(chapter_id="m1")
    cv.add_missing_segments(deck, [a, b])
    deck.segments[1].transition_in, deck.segments[1].transition_seconds = "fade", 0.5
    deck.segments.append(ChapterDeckSegment(custom_path=str(tmp_path / "gone.png"), label="Gone"))
    out = tmp_path / "out" / "deck.mp4"
    out.parent.mkdir()
    out.write_bytes(b"an earlier export")
    calls = {}

    def stitch(paths, output, durations, transitions, **k):
        calls["stitch"] = (paths, durations, transitions)
        output.write_bytes(b"pictures")
        return _Done(True, output)

    def failing(paths, output, *a, **k):
        output.write_bytes(b"half")
        return _Done(False, output, "ffmpeg said no")
    ok, msg, skipped = cv.render_deck(deck, [a, b], out, cv.studio_root(p), stitch=failing)
    assert not ok and "ffmpeg said no" in msg
    assert out.read_bytes() == b"an earlier export"
    assert sorted(x.name for x in out.parent.iterdir()) == ["deck.mp4"]   # nothing left behind
    ok, msg, skipped = cv.render_deck(deck, [a, b], out, cv.studio_root(p), stitch=stitch)
    assert ok and out.read_bytes() == b"pictures" and skipped == ["Gone"]
    paths, durations, transitions = calls["stitch"]
    assert [Path(x).parent.name for x in paths] == [a.id, b.id]
    assert durations == [12.5, 12.5] and transitions == [("cut", 0.0), ("fade", 0.5)]
    assert "own sound" in msg
    # With voice-over: mixed over the whole (24.5 s), then put with the pictures.
    take = tmp_path / "take.wav"
    take.write_bytes(b"RIFF")
    deck.voiceovers = [VoiceoverSegment(audio_path=str(take))]

    def mix(segments, total, output_path=None, **k):
        calls["mix"] = total
        Path(output_path).write_bytes(b"voice")
        return _Done(True, output_path)

    def mux(video, audio, output, **k):
        output.write_bytes(Path(video).read_bytes() + Path(audio).read_bytes())
        return _Done(True, output)
    ok, msg, _ = cv.render_deck(deck, [a, b], out, cv.studio_root(p), stitch=stitch, mix=mix, mux=mux)
    assert ok and calls["mix"] == 24.5 and out.read_bytes() == b"picturesvoice"
    assert sorted(x.name for x in out.parent.iterdir()) == ["deck.mp4"]


def test_the_deck_editor_suggests_a_name_that_is_free(app, tmp_path):
    from src.ui.video_studio.chapter_deck_editor import ChapterDeckEditorDialog
    studio = VideoStudio()
    dlg = ChapterDeckEditorDialog(studio, "c1", "Ch. 1: The Pier", [], tmp_path, lambda **k: None)
    first = dlg._free_name(".mp4")
    first.write_bytes(b"x")
    assert dlg._free_name(".mp4") != first and dlg._free_name(".mp4").name.endswith("_02.mp4")
    dlg.close()


# ── In the Studio ────────────────────────────────────────────────────

def test_the_studios_empty_canvas_offers_add_a_video_for_its_chapter(app, tmp_path, boxes, monkeypatch):
    from PyQt6.QtWidgets import QFileDialog
    from src.ui.video_studio import chapter_video_ui as ui
    p = _project(tmp_path)
    sw = _studio(app, p)
    menu = QMenu()
    sw._canvas._add_project_actions(menu)
    assert _labels(menu) == [ui.ADD]
    src = _video(tmp_path)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (str(src), "")))
    menu.actions()[0].trigger()                          # "All chapters": the project's own
    own = cv.own_cards(p)
    assert len(own) == 1 and own[0].chapter_id is None
    assert _kind_json(p)["project_videos"] == [own[0].id] and cv.marks(p) == {}
    sw._chapter_combo.setCurrentIndex(sw._chapter_combo.findData("m3"))
    menu.actions()[0].trigger()                          # the chapter the Studio is on
    assert len(cv.cards(p, "m3")) == 1
    sw.close()
    # No project: as before (Backend status… and Hints… only, elsewhere).
    bare = _studio(app, None)
    menu = QMenu()
    bare._canvas._add_project_actions(menu)
    assert menu.actions() == []
    bare.close()


def test_a_video_series_says_its_words(app, tmp_path, boxes, monkeypatch):
    from src.ui.video_studio import chapter_video_ui as ui
    p = _project(tmp_path, kind="video_series")
    p.manuscript.chapters[0].content = ("## Cold open\nNARRATOR: Nobody saw the truck.\n"
                                        "[B-ROLL: the pier at night]\n")
    card = ui.pick_and_add(None, p, p.manuscript.chapters[0], None, path=str(_video(tmp_path)))
    assert "B-roll" in card.description and "the pier at night" in card.description
    assert ui.chapter_label(p, p.manuscript.chapters[0]).startswith("Video 1")
    w = _editor(app, p)
    menu = _chapter_menu(app, w, None, "m1", monkeypatch)
    assert ui.VIDEO_MENU in _labels(menu)
    w.close()


def test_off_while_a_draft_is_open(app, tmp_path, monkeypatch):
    from src.ui.video_studio import chapter_video_ui as ui
    p = _project(tmp_path)
    w = _editor(app, p)
    menu = QMenu()
    w._active_draft = object()
    try:
        act = ui.chapter_entry(w, menu, p, p.manuscript.chapters[0], None)
        assert act.text() == ui.ADD and not act.isEnabled()
    finally:
        w._active_draft = None
    w.close()


# ── A Novel project from before ──────────────────────────────────────

def test_a_project_from_before_with_studio_cards_opens_looks_and_saves_unchanged(app, tmp_path, monkeypatch):
    p = _project(tmp_path, novella=False)
    p.video_studio = VideoStudio(scenes=[
        Scene(id="s_old", name="Storyboard", chapter_id="m2",
              clips=[VideoClip(file_path=str(tmp_path / "missing.mp4"), backend="upload")])])
    p.save_project(p.project_path)
    raw = Path(p.project_path).read_bytes()
    q = WriterProject.load_project(p.project_path)
    w = _editor(app, q)
    tree = w.manuscript_tree
    assert all(tree.chapter_item(None, c).text(1) == "" for c in ("m1", "m2", "m3"))
    menu = _chapter_menu(app, w, None, "m2", monkeypatch)
    from src.ui.video_studio import chapter_video_ui as ui
    assert ui.ADD in _labels(menu)                       # offered, never shown as had
    sw = _studio(app, q)
    assert sw._canvas._cards["s_old"]._note == ""         # no new mark on an old card
    assert q.video_studio.get_scene("s_old").clips[0].file_path == str(tmp_path / "missing.mp4")
    assert _kind_json(q) is None and not (tmp_path / "Saga_video_studio").exists()
    q.save_project(q.project_path)
    assert json.loads(Path(q.project_path).read_bytes())["video_studio"] == json.loads(raw)["video_studio"]
    sw.close()
    w.close()


def test_an_older_kind_file_keeps_what_it_had(tmp_path):
    p = _project(tmp_path, kind="podcast")
    from src.data import runtime
    runtime.set_pace(p, 170)
    data = _kind_json(p)
    data["series"] = {"m1": "recorded"}
    pk.kind_path(p).write_text(json.dumps(data))
    card, recorded = cv.add_video(p, _video(tmp_path), p.manuscript.chapters[0])
    after = _kind_json(p)
    assert recorded and after["pace"] == 170 and after["series"] == {"m1": "recorded"}
    assert after["chapter_videos"] == {"m1": [card.id]}
    # A kind file from a newer app is never written: the card is still made.
    after["format_version"] = 99
    pk.kind_path(p).write_text(json.dumps(after))
    frozen = pk.kind_path(p).read_bytes()
    second, recorded = cv.add_video(p, _video(tmp_path, "b.mp4"), p.manuscript.chapters[0])
    assert not recorded and second in p.video_studio.scenes
    assert pk.kind_path(p).read_bytes() == frozen
