"""B.7: cards brought in as a copy, the making (subproject_studios.md,
*Bring in ▸ Its cards, as a copy*; dangers 7 and 8). Written before the
code. No Qt widget, no model, no ffmpeg, no video backend.

On copies of B.1's from-before ``hybrid_studio`` (Night Shift, with The
Fall, The Return and the podcast Harbour Talk; every card in one Studio).
The Fall is given a Studio of its own, so its cards b2 and b3 (and the line
between them) are in it; the rest stay in the shared Studio."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from src.data import safe_store, studio_cards as sc, studio_sources, studio_store
from src.models import subproject_studios as sps
from src.models.project import WriterProject
from src.video_studio.models import (ActionImage, Narration, SceneAction, TitleCard,
                                     VideoClip, VoiceoverSegment)

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_b"
FALL = "c813eea4"          # f1, f2: cards b2, b3; a deck on f1
RETURN = "8f435532"        # r1: card b4
B2, B3 = "scene_b00000002", "scene_b00000003"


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


def _root(path):
    return Path(path).with_name(Path(path).stem + "_video_studio")


def _files_real(p, path):
    """Point every clip at its file in this copy's Studio folder (the
    fixtures' paths name the folder they were made in)."""
    root = _root(path)
    for card in sps.all_cards(p):
        for clip in card.clips:
            clip.file_path = str(root / "scenes" / card.id / Path(clip.file_path).name)


def _rich(p, path):
    """b2 given an action with a picture (and a text box on it), a
    narration and a take anchored to the action: ids at every depth, and
    paths to files that are there."""
    root = _root(path) / "scenes" / B2
    (root / "audio").mkdir(parents=True, exist_ok=True)
    (root / "actions").mkdir(parents=True, exist_ok=True)
    (root / "audio" / "narration_say.aiff").write_bytes(b"NAR")
    (root / "audio" / "vo_001.wav").write_bytes(b"VO1")
    (root / "actions" / "slide_001.png").write_bytes(b"PNG")
    _s, card = sps.find_card(p, B2)
    act = SceneAction(name="The wave")
    overlay = TitleCard(role="overlay", title="Low tide")
    from src.video_studio.models import SlideElement
    overlay.elements = [SlideElement(kind="text", text="Low tide")]
    img = ActionImage(file_path=str(root / "actions" / "slide_001.png"), overlay=overlay)
    act.images = [img]
    act.favorite_image_id = img.id
    card.actions = [act]
    card.narration = Narration(audio_path=str(root / "audio" / "narration_say.aiff"))
    card.voiceover_segments = [VoiceoverSegment(audio_path=str(root / "audio" / "vo_001.wav"),
                                                anchored_to_action_id=act.id)]
    card.favorite_clip_id = card.clips[0].id
    return card


def _setup(tmp_path, rich=False):
    """The hybrid, saved, with The Fall's own Studio; reopened."""
    path = _copy(tmp_path)
    p = _load(path)
    _files_real(p, path)
    sps.give_own(p, FALL)
    if rich:
        _rich(p, path)
    p.save_project(str(path))
    return path, _load(path)


def _tree(folder):
    folder = Path(folder)
    return {str(f.relative_to(folder)): hashlib.sha1(f.read_bytes()).hexdigest()
            for f in sorted(folder.rglob("*")) if f.is_file()}


def _values(data, key_test):
    out = []
    if isinstance(data, dict):
        for k, v in data.items():
            if key_test(k) and isinstance(v, str) and v:
                out.append(v)
            out += _values(v, key_test)
    elif isinstance(data, list):
        for v in data:
            out += _values(v, key_test)
    return out


def _ids(card):
    return set(_values(card.model_dump(mode="json"), lambda k: k == "id"))


def _paths(card):
    return _values(card.model_dump(mode="json"), lambda k: k.endswith("path"))


# ── The copy ───────────────────────────────────────────────────────────

def test_a_copy_has_new_ids_at_every_depth_the_same_paths_and_the_owner_is_unchanged(tmp_path):
    path, p = _setup(tmp_path, rich=True)
    owner = sps.of(p, FALL)
    before = owner.model_dump(mode="json")
    r = sc.copy_in(p, FALL, [B2, B3], None)
    assert owner.model_dump(mode="json") == before
    assert r.count == 2 and [c.name for c in r.cards] == ["The tide comes in", "The call"]
    for orig_id, copy in zip((B2, B3), r.cards):
        _s, orig = sps.find_card(p, orig_id)
        assert _ids(orig) and not (_ids(orig) & _ids(copy))
        assert _paths(copy) == _paths(orig)
        assert copy in sps.of(p, None).scenes
    rich = r.cards[0]
    act = rich.actions[0]
    assert act.favorite_image_id == act.images[0].id                # references follow
    assert rich.voiceover_segments[0].anchored_to_action_id == act.id
    assert rich.favorite_clip_id == rich.clips[0].id
    assert rich.chapter_id is None and rich.chapter_number is None
    # the line between the two copied cards is copied; the one to b1 is not
    shared = sps.of(p, None)
    new = {c.id for c in r.cards}
    lines = [h for h in shared.hops if h.from_scene_id in new or h.to_scene_id in new]
    assert [(h.from_scene_id, h.to_scene_id) for h in lines] == [(r.cards[0].id, r.cards[1].id)]
    assert r.hops == [lines[0].id]


def test_copies_go_in_the_first_free_squares_of_this_studios_grid(tmp_path):
    path, p = _setup(tmp_path)
    shared = sps.of(p, None)
    taken = {(s.grid_col, s.grid_row) for s in shared.scenes}
    r = sc.copy_in(p, FALL, [B2, B3], None)
    want = []
    for row in range(shared.grid_rows):
        for col in range(shared.grid_cols):
            if (col, row) not in taken:
                want.append((col, row))
    assert [(c.grid_col, c.grid_row) for c in r.cards] == want[:2]


def test_the_folder_beside_the_project_is_byte_for_byte_the_same_after_a_copy_and_a_save(tmp_path):
    path, p = _setup(tmp_path, rich=True)
    before = _tree(_root(path))
    sc.copy_in(p, FALL, [B2, B3], None)
    p.save_project(str(path))
    assert _tree(_root(path)) == before


def test_the_note_of_where_it_came_from_and_its_text_source(tmp_path):
    path, p = _setup(tmp_path)
    r = sc.copy_in(p, FALL, [B2], None)
    new = r.cards[0].id
    data = json.loads(studio_store.path(p).read_text())
    assert data["copied"] == {new: {"from": B2, "scope": FALL}}
    assert data["sources"][new] == {"scope": FALL, "chapter": "f1"}
    assert sc.copied_from(p, r.cards[0]) == (B2, FALL)
    assert sc.copied_from(p, B3) is None
    _s, orig = sps.find_card(p, B2)
    assert studio_sources.text_for(p, r.cards[0]) == studio_sources.text_for(p, orig)
    assert r.noted


def test_decks_are_not_copied(tmp_path):
    path, p = _setup(tmp_path)
    shared = sps.of(p, None)
    decks = (len(shared.chapter_decks), len(shared.slide_decks))
    sc.copy_in(p, FALL, [B2, B3], None)
    assert (len(shared.chapter_decks), len(shared.slide_decks)) == decks
    assert len(sps.of(p, FALL).chapter_decks) == 1               # the owner's, still there


def test_a_copy_tied_to_a_part_shows_under_it_and_one_tied_to_none_reopens_in_this_studio(tmp_path):
    path, p = _setup(tmp_path)
    # into the shared Studio, under the first subproject's chapter c1
    r = sc.copy_in(p, FALL, [B2], None, part_id="c1")
    assert r.cards[0].chapter_id == "c1" and r.cards[0].chapter_number == 1
    from src.ui.video_studio.scene_strip import ordered
    assert r.cards[0].id in [s.id for s in ordered(sps.of(p, None), "c1")]
    # into The Fall's own Studio, tied to no part: pinned there
    p.activate_subproject(FALL)
    r2 = sc.copy_in(p, "main", ["scene_b00000004"], FALL)
    assert r2.cards[0] in sps.of(p, FALL).scenes and r2.pinned == [r2.cards[0].id]
    p.save_project(str(path))
    q = _load(path)
    assert sps.find_card(q, r.cards[0].id)[0] == "main"
    assert sps.find_card(q, r2.cards[0].id)[0] == FALL
    with pytest.raises(sc.CopyError):                           # a part of another subproject
        sc.copy_in(p, "main", ["scene_b00000004"], FALL, part_id="c1")


def test_refused_with_nothing_changed(tmp_path):
    path, p = _setup(tmp_path)
    dump = p.model_dump(mode="json")
    for args in ((FALL, ["scene_gone"], None), (FALL, [], None), ("main", [B2], None)):
        with pytest.raises(sc.CopyError):
            sc.copy_in(p, *args)
    assert p.model_dump(mode="json") == dump


def test_the_studios_a_card_can_come_from(tmp_path):
    path, p = _setup(tmp_path)
    assert [s for s, _st in sc.owners(p)] == [FALL]             # the open one left out
    p.activate_subproject(RETURN)                               # shares: the same Studio as main
    assert [s for s, _st in sc.owners(p)] == [FALL]
    p.activate_subproject(FALL)
    assert [s for s, _st in sc.owners(p)] == ["main"]           # listed once, by the Studio
    owner = sps.of(p, FALL)
    for cid in [c.id for c in owner.scenes]:
        owner.delete_scene(cid)
    p.activate_subproject(None)
    assert sc.owners(p) == []                                   # an owner with no cards: none
    groups = sc.groups(p, sps.of(p, None))
    assert [(k, getattr(ch, "id", None)) for k, ch, _c in groups] == \
        [("main", "c1"), (RETURN, "r1"), ("de8f27d6", "e1"), ("", None)]


def test_unknown_keys_in_the_studios_file_survive(tmp_path):
    path, p = _setup(tmp_path)
    f = studio_store.path(p)
    data = json.loads(f.read_text())
    data["later_key"] = {"keep": [1, 2]}
    data["copied"] = {"scene_older": {"from": "scene_x", "scope": "main", "extra": 1}}
    f.write_text(json.dumps(data))
    r = sc.copy_in(p, FALL, [B2], None)
    p.save_project(str(path))
    data = json.loads(f.read_text())
    assert data["later_key"] == {"keep": [1, 2]}
    assert data["copied"]["scene_older"]["extra"] == 1 and r.cards[0].id in data["copied"]
    sc.undo(p, r)
    data = json.loads(f.read_text())
    assert data["later_key"] == {"keep": [1, 2]} and list(data["copied"]) == ["scene_older"]


def test_undo_takes_the_copies_away_and_deletes_no_file(tmp_path):
    path, p = _setup(tmp_path, rich=True)
    shared = sps.of(p, None)
    dump = shared.model_dump(mode="json")
    side = studio_store.path(p).read_bytes()
    files = _tree(_root(path))
    r = sc.copy_in(p, FALL, [B2, B3], None, part_id="c1")
    assert sc.undo(p, r)
    assert shared.model_dump(mode="json") == dump
    assert studio_store.path(p).read_bytes() == side or \
        json.loads(studio_store.path(p).read_text()) == json.loads(side)
    assert _tree(_root(path)) == files


def test_an_unsaved_project_copies_and_keeps_no_note(tmp_path):
    p = WriterProject(name="Loose")
    sp = p.create_subproject("Other")
    from src.video_studio.models import Scene
    sps.of(p, sp.id).add_scene(Scene(id="scene_other1", name="One"))
    r = sc.copy_in(p, sp.id, ["scene_other1"], None)
    assert r.count == 1 and not r.noted
    assert r.cards[0] in sps.of(p, None).scenes


# ── Deleting a copy or its original (danger 7) ─────────────────────────

class _Sw:
    def __init__(self, project):
        self._project = project
        self.said = []

    def _update_status(self, text):
        self.said.append(text)


def _clip_files(card):
    return [Path(c.file_path) for c in card.clips]


@pytest.mark.parametrize("first", ["original", "copy"])
def test_files_go_only_when_neither_the_copy_nor_its_original_names_them(tmp_path, first):
    from src.ui import studio_follow
    path, p = _setup(tmp_path)
    r = sc.copy_in(p, FALL, [B2], None)
    _s, orig = sps.find_card(p, B2)
    copy = r.cards[0]
    files = _clip_files(orig)
    assert files and all(f.exists() for f in files) and _clip_files(copy) == files
    one, other = (orig, copy) if first == "original" else (copy, orig)
    sw = _Sw(p)
    studio_follow.delete_card(sw, sps.of(p, sps.find_card(p, one.id)[0]), one)
    assert all(f.exists() for f in files)                       # the other still plays
    assert all(f.exists() for f in _clip_files(other))
    assert sw.said and "another card" in sw.said[-1]
    studio_follow.delete_card(sw, sps.of(p, sps.find_card(p, other.id)[0]), other)
    assert not any(f.exists() for f in files)                    # nothing names them now


# ── Copy on first change (danger 8) ────────────────────────────────────

def test_own_before_change_a_new_file_at_a_name_another_card_names_goes_beside_it(tmp_path):
    path, p = _setup(tmp_path)
    r = sc.copy_in(p, FALL, [B2], None)
    _s, orig = sps.find_card(p, B2)
    shared_file = Path(orig.clips[0].file_path)
    bytes_before = shared_file.read_bytes()
    orig.remove_clip(orig.clips[0].id)          # the owner drops it; the copy still has it
    out = sc.own_before_change(p, orig, shared_file, fresh=True)
    assert out != shared_file and out.parent == shared_file.parent and not out.exists()
    assert out.name == f"{shared_file.stem}_2{shared_file.suffix}"
    out.write_bytes(b"NEW")                     # the fake writer
    assert shared_file.read_bytes() == bytes_before
    assert r.cards[0].clips[0].file_path == str(shared_file)


def test_own_before_change_an_unshared_file_is_written_in_place(tmp_path):
    path, p = _setup(tmp_path)
    _s, orig = sps.find_card(p, B3)               # no copy of it
    f = Path(orig.clips[0].file_path)
    assert sc.own_before_change(p, orig, f, fresh=True) == f
    assert sc.own_before_change(p, orig, f) == f
    missing = f.with_name("clip_009_x.mp4")
    assert sc.own_before_change(p, orig, missing, fresh=True) == missing


def test_own_before_change_an_edit_of_a_shared_file_is_made_on_the_cards_own_copy(tmp_path):
    path, p = _setup(tmp_path, rich=True)
    r = sc.copy_in(p, FALL, [B2], None)
    copy = r.cards[0]
    shared = Path(copy.narration.audio_path)          # in b2's folder
    out = sc.own_before_change(p, copy, shared)
    assert out.exists() and out.read_bytes() == b"NAR"
    assert out == _root(path) / "scenes" / copy.id / "audio" / "narration_say.aiff"
    assert copy.narration.audio_path == str(out)     # the card points at its own copy
    out.write_bytes(b"CHANGED")                       # the fake editor
    assert shared.read_bytes() == b"NAR"
    _s, orig = sps.find_card(p, B2)
    assert orig.narration.audio_path == str(shared)
    # a second change: the file is the copy's own now, written in place
    assert sc.own_before_change(p, copy, out) == out


def test_own_before_change_never_copies_over_a_file(tmp_path):
    path, p = _setup(tmp_path, rich=True)
    r = sc.copy_in(p, FALL, [B2], None)
    copy = r.cards[0]
    shared = Path(copy.narration.audio_path)
    there = _root(path) / "scenes" / copy.id / "audio" / "narration_say.aiff"
    there.parent.mkdir(parents=True)
    there.write_bytes(b"MINE")
    out = sc.own_before_change(p, copy, shared)
    assert there.read_bytes() == b"MINE" and out.name == "narration_say_2.aiff"


# ── The older code ─────────────────────────────────────────────────────

def test_the_older_code_opens_the_project_and_shows_the_copies_as_cards(tmp_path):
    made = json.loads((BEFORE / "made.json").read_text())
    old = tmp_path / "old"
    old.mkdir()
    try:
        archive = subprocess.run(["git", "-C", str(ROOT), "archive", made["commit"], "src"],
                                 capture_output=True, check=True).stdout
    except Exception as e:                      # no git here: nothing to compare with
        pytest.skip(f"git archive not available: {e}")
    subprocess.run(["tar", "-x", "-C", str(old)], input=archive, check=True)
    path, p = _setup(tmp_path)
    r = sc.copy_in(p, FALL, [B2, B3], None, part_id="c1")
    p.save_project(str(path))
    code = ("import sys, json; sys.path.insert(0, sys.argv[1]);"
            "from src.models.project import WriterProject;"
            "p = WriterProject.load_project(sys.argv[2]);"
            "print(json.dumps(sorted(s.id for s in p.video_studio.scenes)))")
    out = subprocess.run([sys.executable, "-c", code, str(old), str(path)],
                         capture_output=True, text=True, cwd=str(old))
    assert out.returncode == 0, out.stderr[-2000:]
    ids = json.loads(out.stdout.strip().splitlines()[-1])
    assert {c.id for c in r.cards} <= set(ids) and {B2, B3} <= set(ids)
