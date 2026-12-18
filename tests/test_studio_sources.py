"""B.4: a card's text from any subproject (subproject_studios.md, *Bring in
▸ A part's text*): the note in ``studios.json``, ``part_for`` and
``text_for``, the director reading through them, a moved part's notes. No
Qt, no model (a fake one records what it is sent)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from src.data import adapted_from, chapter_move as cm, safe_store, studio_sources, studio_store
from src.models import subproject_studios as studios
from src.models.project import Chapter, WriterProject
from src.video_studio.models import Scene

from tests.test_chapter_move import saved  # noqa: F401  (the fixture)

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_b"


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
    """The hybrid from before (Night Shift; The Fall, The Return, Harbour
    Talk), copied, with a video series made now holding two empty Videos,
    the first adapted from Night Shift's "Cold Case" (c1)."""
    path = _copy(tmp_path, "hybrid_studio")
    p = WriterProject.load_project(str(path))
    series = p.create_subproject("Shorts")
    series.manuscript.chapters = [Chapter(id="v1", number=1, title="Cold Case"),
                                  Chapter(id="v2", number=2, title="Ash Road")]
    p._normalize_manuscript_roots()
    p.save_project(str(path))
    assert adapted_from.link(p, "v1", "c1")
    return path, p, series.id


class _FakeLLM:
    def __init__(self, reply="[]"):
        self.prompts = []
        self.reply = reply

    def generate_text(self, prompt, system_prompt="", **_k):
        self.prompts.append((system_prompt, prompt))
        return self.reply


# ── part_for: the four steps, in order ────────────────────────────────

def test_an_own_part_with_text_always_wins(tmp_path):
    path, p, sid = _hybrid(tmp_path)
    card = Scene(id="scene_own", name="Own", chapter_id="f1")
    studio_sources.note(p, card.id, "main", "c2")             # a note, but its own part has text
    scope, ch = studio_sources.part_for(p, card)
    assert (scope, ch.id) == (p.subprojects[0].id, "f1")
    assert studio_sources.text_for(p, card) == ch.content and ch.content.strip()


def test_else_the_noted_source_then_adapted_from_then_its_own_empty_part(tmp_path):
    path, p, sid = _hybrid(tmp_path)
    c1 = p.find_chapter("c1")
    card = Scene(id="scene_v1", name="V", chapter_id="v1")    # an empty Video adapted from c1

    # 3. no note: the first Adapted from source
    assert studio_sources.part_for(p, card) == ("main", c1)
    assert studio_sources.text_for(p, card) == c1.content

    # 2. a noted source comes before Adapted from
    studio_sources.note(p, card.id, "c813eea4", "f2")
    scope, ch = studio_sources.part_for(p, card)
    assert (scope, ch.id) == ("c813eea4", "f2")

    # a noted source that is gone falls to the next step (and is kept)
    studio_sources.note(p, card.id, "c813eea4", "gone_part")
    assert studio_sources.part_for(p, card) == ("main", c1)
    assert studio_sources.source_of(p, card) == ("c813eea4", "gone_part")

    # 4. no note, no source: its own part, empty
    other = Scene(id="scene_v2", name="W", chapter_id="v2")
    scope, ch = studio_sources.part_for(p, other)
    assert (scope, ch.id) == (sid, "v2") and studio_sources.text_for(p, other) == ""

    # no part at all
    assert studio_sources.part_for(p, Scene(id="scene_x", name="X")) == (None, None)


def test_a_note_naming_a_subproject_that_is_gone_is_kept_and_ignored(tmp_path):
    path, p, sid = _hybrid(tmp_path)
    card = Scene(id="scene_n", name="N", chapter_id="v2")
    studio_sources.note(p, card.id, "nosuch", "nosuch_part")
    assert studio_sources.part_for(p, card)[1].id == "v2"
    p.save_project(str(path))
    data = json.loads(_studios_file(path).read_text())
    assert data["sources"]["scene_n"] == {"scope": "nosuch", "chapter": "nosuch_part"}


# ── The note in studios.json ──────────────────────────────────────────

def test_a_note_makes_studios_json_only_then_and_forget_takes_it_away(tmp_path):
    path = _copy(tmp_path, "novel_studio")
    p = WriterProject.load_project(str(path))
    f = _studios_file(path)
    assert not f.exists()
    card = p.video_studio.scenes[0]
    own = card.chapter_id
    assert studio_sources.chosen(p, card, own, None) is False     # its own part: nothing written
    assert studio_sources.forget(p, card.id) is True
    assert not f.exists()

    other = Chapter(id="x1", number=1, title="Elsewhere", content="Words from elsewhere.")
    sp = p.create_subproject("Elsewhere")
    sp.manuscript.chapters = [other]
    p._normalize_manuscript_roots()
    assert studio_sources.chosen(p, card, "x1", None) is True       # another subproject's part
    data = json.loads(f.read_text())
    assert data["version"] == 1
    assert data["sources"] == {card.id: {"scope": sp.id, "chapter": "x1"}}
    # the file made here starts with the Studios held (Elsewhere's own)
    assert data["studios"][sp.id]["own"] is True
    assert card.chapter_id == own                                  # the card's tie is left alone

    assert studio_sources.chosen(p, card, own, None) is False       # back to its own: note goes
    assert "sources" not in json.loads(f.read_text())


def test_unknown_keys_in_studios_json_survive_a_note_and_a_save(tmp_path):
    path, p, sid = _hybrid(tmp_path)
    f = _studios_file(path)
    data = json.loads(f.read_text())
    data["later_piece"] = {"keep": [1, 2]}
    data["sources"] = {"scene_old": {"scope": "main", "chapter": "c1", "why": "kept"}}
    f.write_text(json.dumps(data))
    studio_sources.note(p, "scene_old", "c813eea4", "f1")
    studio_sources.note(p, "scene_new", "main", "c2")
    p.save_project(str(path))
    after = json.loads(f.read_text())
    assert after["later_piece"] == {"keep": [1, 2]}
    assert after["sources"]["scene_old"] == {"scope": "c813eea4", "chapter": "f1", "why": "kept"}
    assert after["sources"]["scene_new"] == {"scope": "main", "chapter": "c2"}
    assert after["studios"][sid]["own"] is True                    # B.1's keys as before


def test_an_unsaved_project_and_an_unreadable_file_are_never_written(tmp_path):
    p = WriterProject(name="Unsaved")
    assert studio_sources.note(p, "scene_a", "main", "c1") is False
    path, p, sid = _hybrid(tmp_path)
    f = _studios_file(path)
    f.write_text("{ not json")
    assert studio_sources.note(p, "scene_a", "main", "c1") is False
    assert not f.exists() or f.read_text() == "{ not json"          # set aside, never overwritten blind


def test_a_newer_apps_file_is_read_and_not_written(tmp_path):
    path, p, sid = _hybrid(tmp_path)
    f = _studios_file(path)
    f.write_text(json.dumps({"version": 9, "sources": {"scene_a": {"scope": "main", "chapter": "c1"}}}))
    before = f.read_bytes()
    assert studio_sources.source_of(p, "scene_a") == ("main", "c1")
    assert studio_sources.note(p, "scene_b", "main", "c2") is False
    assert f.read_bytes() == before


# ── The director reads through it ─────────────────────────────────────

def test_the_directors_prompt_for_a_card_under_an_empty_video_holds_its_chapters_text(tmp_path):
    from src.video_studio import ai_director
    path, p, sid = _hybrid(tmp_path)
    p.activate_subproject(sid)
    card = Scene(id="scene_v1", name="Cold open", description="A cold case reopens.",
                 prompt="night, rain", chapter_id="v1")
    p.video_studio.add_scene(card)
    text = p.find_chapter("c1").content.strip()
    assert text

    llm = _FakeLLM('{"actions": []}')
    ai_director.extract_actions_from_scene(scene=card, chapter_text="", project=p, llm=llm)
    assert llm.prompts and text[:60] in llm.prompts[-1][1]

    llm = _FakeLLM("{}")
    chapter = studio_sources.part_for(p, card)[1]                  # what _find_chapter_for_scene gives
    ai_director.rewrite_scene(card, chapter, p, llm)
    assert text[:60] in llm.prompts[-1][1]


def test_the_director_finds_settings_from_the_part_the_card_reads(tmp_path, monkeypatch):
    from src.video_studio import ai_director
    path, p, sid = _hybrid(tmp_path)
    seen = []
    monkeypatch.setattr(ai_director, "_summarize_settings",
                        lambda project, ch: seen.append(getattr(ch, "id", None)) or "")
    card = Scene(id="scene_v1", name="Cold open", chapter_id="v1")
    ai_director.extract_actions_from_scene(scene=card, chapter_text="", project=p,
                                           llm=_FakeLLM("{}"))
    assert seen == ["c1"]


# ── A moved part's notes follow it; Undo brings them back ─────────────

def test_a_moved_parts_notes_follow_it_and_undo_brings_them_back(saved):  # noqa: F811
    d, path, p, fall, _ash = saved
    p.get_manuscript_for(fall).chapters[0].id = "m2"     # an id clash with main's "The Pier"
    p.save_project(str(path))
    studio_sources.note(p, "scene_a", "main", "m2")
    studio_sources.note(p, "scene_b", "main", "m1")
    f = _studios_file(path)

    r = cm.move_chapters(p, [(None, "m2")], fall, project_file=str(path))
    new = r.moved[0].chapter_id
    assert new != "m2"
    stored = json.loads(f.read_text())["sources"]
    assert stored["scene_a"] == {"scope": fall, "chapter": new}
    assert stored["scene_b"] == {"scope": "main", "chapter": "m1"}

    cm.undo(p, r, project_file=str(path))
    stored = json.loads(f.read_text())["sources"]
    assert stored["scene_a"]["chapter"] == "m2"
    assert stored["scene_b"] == {"scope": "main", "chapter": "m1"}
    assert studio_sources.part_for(p, Scene(id="scene_a", name="A"))[1].id == "m2"


def test_a_move_without_notes_writes_no_studios_file(tmp_path):
    path = _copy(tmp_path, "hybrid_studio")
    p = WriterProject.load_project(str(path))
    p.get_manuscript_for("c813eea4").chapters[0].id = "c2"
    r = cm.move_chapters(p, [(None, "c2")], "8f435532", project_file=str(path))
    assert r.moved
    assert not _studios_file(path).exists()


# ── From before: a project that uses none of it ───────────────────────

@pytest.mark.parametrize("name", ["novel_studio", "hybrid_studio"])
def test_from_before_own_part_chosen_and_saved_leaves_no_studios_file(tmp_path, name):
    path = _copy(tmp_path, name)
    p = WriterProject.load_project(str(path))
    for card in studios.all_cards(p):
        if card.chapter_id and p.find_chapter(card.chapter_id) is not None:
            scope = studio_sources._find(p, card.chapter_id)[0]
            p.activate_subproject(None if scope == "main" else scope)
            assert studio_sources.chosen(p, card, card.chapter_id, None) is False
            studio_sources.part_for(p, card)
    p.save_project(str(path))
    assert not _studios_file(path).exists()
