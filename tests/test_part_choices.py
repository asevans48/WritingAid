"""B.4: the lists of parts Pull from chapter and AI fill offer, grouped
(this Studio's, Adapted from, each other subproject's); choosing notes it;
the slim chapter editor reads another subproject's text read-only; Open in
The Storm. Fake models only (none here: the director's no-model path)."""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.data import adapted_from, safe_store, studio_sources  # noqa: E402
from src.models.project import Chapter, WriterProject  # noqa: E402
from src.video_studio.models import ChapterDeck, Scene  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_b"
FALL, RETURN, TALK = "c813eea4", "8f435532", "de8f27d6"


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    yield
    safe_store._reset_for_tests()


def _copy(tmp_path, name):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _studios_file(path):
    return Path(path).with_name(Path(path).stem + ".studios.json")


def _hybrid(tmp_path):
    """The hybrid from before with a video series made now (two empty
    Videos, the first adapted from Night Shift's c1), opened on it."""
    path = _copy(tmp_path, "hybrid_studio")
    p = WriterProject.load_project(str(path))
    series = p.create_subproject("Shorts")
    series.manuscript.chapters = [Chapter(id="v1", number=1, title="Cold Case"),
                                  Chapter(id="v2", number=2, title="Ash Road")]
    p._normalize_manuscript_roots()
    p.save_project(str(path))
    assert adapted_from.link(p, "v1", "c1")
    p.activate_subproject(series.id)
    return path, p, series.id


def _tree(folder):
    return {str(f.relative_to(folder)): f.read_bytes() for f in sorted(Path(folder).rglob("*"))
            if f.is_file()}


def _old_picker_labels(chapters):
    """The picker's labels as the code before B.4 made them."""
    out = []
    for ch in chapters:
        num = getattr(ch, "number", 0)
        title = getattr(ch, "title", "") or "(untitled)"
        label = f"Ch. {num}: {title}" if num else title
        wc = len((getattr(ch, "content", "") or "").split())
        out.append(label + f"  ·  {wc:,} words")
    return out


def _items(combo):
    return [combo.itemText(i) for i in range(combo.count())]


# ── The list ───────────────────────────────────────────────────────────

def test_the_hybrid_list_is_own_parts_then_adapted_from_then_each_other_subproject(app, tmp_path):
    from src.ui.video_studio import part_choices
    path, p, sid = _hybrid(tmp_path)
    card = Scene(id="scene_v1", name="Cold open", chapter_id="v1")
    choices = part_choices.for_card(p, None, card)
    shown = [("# " if c.heading else "") + c.label for c in choices]
    assert shown == [
        "# Shorts", "Ch. 1: Cold Case", "Ch. 2: Ash Road",
        "# Adapted from", "Night Shift › Chapter 1: Cold Case",
        "# Night Shift", "Chapter 1: Cold Case", "Chapter 2: Ash Road",
        "# The Fall", "Chapter 1: Low Tide", "Chapter 2: The Call",
        "# The Return", "Chapter 1: Low Tide", "Chapter 2: The Call",
        "# Harbour Talk", "Episode 1: Low Tide", "Episode 2: The Call",   # its own words
    ]
    assert [c.group for c in choices if not c.heading][:3] == ["own", "own", "adapted"]
    # AI fill: no card, so no Adapted from
    parts, ai = part_choices.ai_fill_list(p)
    assert "# Adapted from" not in [("# " if c.heading else "") + c.label for c in ai]
    assert [c.id for c in parts][:2] == ["v1", "v2"] and len(parts) == 10


def test_a_one_subproject_project_sees_todays_list_item_for_item(app, tmp_path):
    from src.ui.video_studio import part_choices
    from src.ui.video_studio.chapter_text_picker import ChapterTextPickerDialog
    from src.ui.video_studio.scene_editor import AISceneGenerationDialog
    path = _copy(tmp_path, "novel_studio")
    p = WriterProject.load_project(str(path))
    card = p.video_studio.scenes[0]
    choices = part_choices.for_card(p, None, card)
    assert not any(c.heading for c in choices)
    assert part_choices.parts_of(choices) == list(p.manuscript.chapters)

    new = ChapterTextPickerDialog(chapters=part_choices.parts_of(choices),
                                  initial_chapter_id=card.chapter_id, choices=choices)
    old = ChapterTextPickerDialog(chapters=list(p.manuscript.chapters),
                                  initial_chapter_id=card.chapter_id)
    assert _items(new._chapter_combo) == _items(old._chapter_combo) \
        == _old_picker_labels(p.manuscript.chapters)
    assert new._chapter_combo.currentIndex() == old._chapter_combo.currentIndex()
    assert new._text.toPlainText() == old._text.toPlainText()

    parts, ai = part_choices.ai_fill_list(p)
    a = AISceneGenerationDialog(parts, project=p, choices=ai)
    b = AISceneGenerationDialog(list(p.manuscript.chapters), project=p)
    assert _items(a._chapter_combo) == _items(b._chapter_combo)
    assert a.selected_chapter() is b.selected_chapter()
    for w in (new, old, a, b):
        w.deleteLater()


def test_the_pickers_headings_cannot_be_chosen(app, tmp_path):
    from PyQt6.QtCore import Qt
    from src.ui.video_studio import part_choices
    from src.ui.video_studio.chapter_text_picker import ChapterTextPickerDialog
    path, p, sid = _hybrid(tmp_path)
    card = Scene(id="scene_v1", name="Cold open", chapter_id="v1")
    choices = part_choices.for_card(p, None, card)
    dlg = ChapterTextPickerDialog(chapters=part_choices.parts_of(choices),
                                  initial_chapter_id=part_choices.initial_for(p, card),
                                  choices=choices)
    combo = dlg._chapter_combo
    model = combo.model()
    for i, c in enumerate(choices):
        flags = model.item(i).flags()
        assert bool(flags & Qt.ItemFlag.ItemIsSelectable) is (not c.heading)
        assert bool(flags & Qt.ItemFlag.ItemIsEnabled) is (not c.heading)
    # it opens on the part the card reads: the Adapted from source
    assert combo.currentData() == "c1"
    assert dlg._text.toPlainText() == p.find_chapter("c1").content
    episode = next(i for i, c in enumerate(choices) if c.chapter_id == "e2")
    combo.setCurrentIndex(episode)
    assert dlg._text.toPlainText() == p.find_chapter("e2").content
    assert "words" in combo.itemText(episode)
    dlg.deleteLater()


# ── Choosing notes it ──────────────────────────────────────────────────

def _pull(monkeypatch, dlg_cls, chapter_id, text="Some words."):
    from PyQt6.QtWidgets import QDialog

    def exec_(self):
        self._selected_text = text
        self._selected_chapter_id = chapter_id
        return QDialog.DialogCode.Accepted
    monkeypatch.setattr(dlg_cls, "exec", exec_)


def test_pulling_from_another_subproject_notes_it_and_from_its_own_writes_nothing(
        app, tmp_path, monkeypatch):
    from src.ui.video_studio.chapter_text_picker import ChapterTextPickerDialog
    from src.ui.video_studio.scene_editor import SceneEditorDialog
    path = _copy(tmp_path, "novel_studio")
    p = WriterProject.load_project(str(path))
    card = p.video_studio.scenes[0]
    own = card.chapter_id
    f = _studios_file(path)

    dlg = SceneEditorDialog(card, project=p, project_dir=str(path))
    _pull(monkeypatch, ChapterTextPickerDialog, own)
    dlg._on_pull_from_chapter()
    assert card.source_prose == "Some words."
    assert not f.exists()                                    # its own part: nothing written
    dlg.reject()

    sp = p.create_subproject("Elsewhere")
    sp.manuscript.chapters = [Chapter(id="x1", number=1, title="Far", content="Far words.")]
    p._normalize_manuscript_roots()
    dlg = SceneEditorDialog(card, project=p, project_dir=str(path))
    _pull(monkeypatch, ChapterTextPickerDialog, "x1", "Far words.")
    dlg._on_pull_from_chapter()
    assert card.chapter_id == own                            # it stays where it is
    assert card.source_prose == "Far words."                 # the excerpt is a copy, as today
    assert json.loads(f.read_text())["sources"] == {card.id: {"scope": sp.id, "chapter": "x1"}}

    _pull(monkeypatch, ChapterTextPickerDialog, own)          # back to its own part
    dlg._on_pull_from_chapter()
    assert "sources" not in json.loads(f.read_text())
    dlg.reject()


def test_from_before_pull_from_its_own_part_then_save_leaves_no_studios_file(
        app, tmp_path, monkeypatch):
    from src.ui.video_studio.chapter_text_picker import ChapterTextPickerDialog
    from src.ui.video_studio.scene_editor import SceneEditorDialog
    for name in ("novel_studio", "hybrid_studio"):
        path = _copy(tmp_path, name)
        p = WriterProject.load_project(str(path))
        card = next(c for c in p.video_studio.scenes
                    if c.chapter_id and any(ch.id == c.chapter_id for ch in p.manuscript.chapters))
        dlg = SceneEditorDialog(card, project=p, project_dir=str(path))
        _pull(monkeypatch, ChapterTextPickerDialog, card.chapter_id)
        dlg._on_pull_from_chapter()
        dlg._on_save()
        p.save_project(str(path))
        assert not _studios_file(path).exists()
        reopened = WriterProject.load_project(str(path))
        assert next(c for c in reopened.video_studio.scenes if c.id == card.id).chapter_id \
            == card.chapter_id


# ── AI fill from another subproject ────────────────────────────────────

def test_ai_fill_from_another_subprojects_part_makes_cards_in_the_open_studio_each_noted(
        app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QDialog
    from src.ui.video_studio import studio_widget as swm
    path, p, sid = _hybrid(tmp_path)
    source = p.find_chapter("f1")
    seen = {}

    class FakeDialog:
        def __init__(self, chapters, default_count=6, default_duration=8.0, project=None,
                     parent=None, choices=None):
            seen["choices"] = choices

        def exec(self):
            return QDialog.DialogCode.Accepted

        def selected_chapter(self):
            return source

        def scene_count(self):
            return 3

        def duration_seconds(self):
            return 8.0

        def auto_link(self):
            return True

        def use_planned_beats(self):
            return False

    monkeypatch.setattr(swm, "AISceneGenerationDialog", FakeDialog)
    sw = swm.VideoStudioWidget()
    try:
        sw.set_project(p)
        open_studio = p.video_studio
        before = len(open_studio.scenes)
        sw._ai_fill_from_chapter()
        made = open_studio.scenes[before:]
        assert made and seen["choices"] and any(c.heading for c in seen["choices"])
        assert all(c.chapter_id is None for c in made)        # tied to no part here
        stored = json.loads(_studios_file(path).read_text())["sources"]
        for c in made:
            assert stored[c.id] == {"scope": FALL, "chapter": "f1"}
            assert studio_sources.text_for(p, c) == source.content
        p.save_project(str(path))
        q = WriterProject.load_project(str(path))
        q.activate_subproject(sid)
        assert [c.id for c in made] == [c.id for c in q.video_studio.scenes][-len(made):]
    finally:
        sw.deleteLater()
        app.processEvents()


# ── The slim chapter editor: another subproject's text, read-only ─────

def test_the_slim_editor_is_read_only_for_another_subprojects_text(app, tmp_path):
    from src.ui.video_studio import part_choices
    from src.ui.video_studio.chapter_prose_window import ChapterProseWindow
    path, p, sid = _hybrid(tmp_path)
    studio = p.video_studio
    studio.add_scene(Scene(id="scene_v1", name="Cold open", chapter_id="v1"))
    studio.chapter_decks.append(ChapterDeck(id="deck_v1", chapter_id="v1"))
    own_rows = [(c.id, c.title, c.content) for c in p.manuscript.chapters]
    rows = part_choices.editor_rows(p, p.manuscript, studio, own_rows)
    assert [r[0] for r in rows] == ["v1", "v2", "c1"]
    assert rows[2].owner == "Night Shift" and rows[2].stands_for == ("v1",)

    folder = path.parent
    before = _tree(folder)
    saved, opened = [], []
    win = ChapterProseWindow(rows, initial_chapter_id="v1",
                             on_save=lambda cid, text: saved.append(cid) or True,
                             on_open_in_writer=opened.append)
    try:
        assert win._chapter_combo.currentData() == "c1"       # the Video is empty: its source shown
        assert win._text_view.isReadOnly()
        assert not win._save_btn.isEnabled()
        assert win._theirs_label.text() == "This text is Night Shift's."
        assert not win._theirs_label.isHidden()
        assert win._open_writer_btn.text() == "Open in Night Shift"
        win._text_view.setPlainText("Typed over.")            # even if text arrived somehow
        win._on_save_clicked()
        win._dirty_chapter_id = "c1"
        win._save_dirty_chapter(show_errors_modal=False)
        assert saved == []
        assert p.find_chapter("c1").content != "Typed over."
        assert _tree(folder) == before                        # no chapter file changed
        win._on_open_in_writer_clicked()
        assert opened == ["c1"]
    finally:
        win.deleteLater()

    win = ChapterProseWindow(rows, initial_chapter_id="v2",
                             on_save=lambda cid, text: saved.append(cid) or True,
                             on_open_in_writer=opened.append)
    try:                                                      # its own part: as today
        assert win._chapter_combo.currentData() == "v2"
        assert not win._text_view.isReadOnly() and win._save_btn.isEnabled()
        assert win._theirs_label.isHidden()
        assert win._open_writer_btn.text() == "📝 Open in writer"
        win._on_save_clicked()
        assert saved == ["v2"]
    finally:
        win.deleteLater()


def test_a_one_subproject_project_adds_no_row(app, tmp_path):
    from src.ui.video_studio import part_choices
    path = _copy(tmp_path, "novel_studio")
    p = WriterProject.load_project(str(path))
    own = [(c.id, c.title, c.content) for c in p.manuscript.chapters]
    assert part_choices.editor_rows(p, p.manuscript, p.video_studio, own) == own


# ── Open in The Storm ──────────────────────────────────────────────────

def test_open_in_writer_switches_to_the_owner_first(app, tmp_path, monkeypatch):
    from src.ui import beside_window
    from src.ui.video_studio import part_choices
    path, p, sid = _hybrid(tmp_path)
    calls = []
    monkeypatch.setattr(beside_window, "_open_part",
                        lambda mw, scope, cid: calls.append((scope, cid)) or True)

    class Mw:
        def raise_(self):
            pass

        def activateWindow(self):
            pass

    class Sw:
        _project = p
    sw = Sw()
    setattr(sw, part_choices.MW_ATTR, Mw())
    assert part_choices.open_owner(sw, "c1") is True
    assert part_choices.open_owner(sw, "f2") is True
    assert part_choices.open_owner(sw, "v1") is False        # the open subproject's: the old way
    assert calls == [(None, "c1"), (FALL, "f2")]
