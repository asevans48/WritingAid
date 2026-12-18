"""B.11 (b): Load storyboard brings a card another Studio holds as a copy
(src/data/studio_load.py). Copies of the hybrid project saved before phase
B (tests/fixtures/before_phase_b) in scratch folders; invented text only; no
model and no ffmpeg."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_b"
sys.path.insert(0, str(Path(__file__).resolve().parent))

import folder_compare as fc  # noqa: E402
from src.data import safe_store, studio_cards, studio_load, studio_store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models import subproject_studios as sps  # noqa: E402
from src.models.project import WriterProject  # noqa: E402
from src.video_studio.models import VideoStudio  # noqa: E402

FALL = "c813eea4"          # The Fall (f1: b2 and a deck; f2: b3; a line b2 → b3)
RETURN = "8f435532"        # The Return (r1: b4)
B = {n: f"scene_b0000000{n}" for n in range(1, 7)}


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)
    yield
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)


def _project(tmp_path, own=(FALL, RETURN)):
    shutil.copytree(BEFORE / "hybrid_studio", tmp_path / "hybrid_studio")
    path = next((tmp_path / "hybrid_studio").glob("*.writerproj"))
    p = WriterProject.load_project(str(path))
    for sid in own:
        sps.give_own(p, sid)
    p.save_project(str(path))
    return WriterProject.load_project(str(path)), path


def _board(studio):
    """What Save storyboard writes, read back as Load storyboard reads it."""
    return VideoStudio.model_validate_json(studio.model_dump_json())


def _load_into(p, scope, board):
    sps.swap(p, scope)
    result = studio_load.prepare(p, board)
    p.video_studio = board
    studio_load.settle(p, result)
    return result


def _ids_by_studio(p):
    return {c.id: s for s, st in sps.every(p) for c in st.scenes}


def test_a_board_from_another_studio_comes_in_as_copies(tmp_path):
    p, path = _project(tmp_path)
    fall = sps.of(p, FALL)
    board = _board(fall)
    assert sorted(c.id for c in board.scenes) == [B[2], B[3]]
    fall_hop = fall.hops[0].id
    r = _load_into(p, RETURN, board)
    assert r.count == 2 and r.untied == 2 and r.decks_left == 1
    new = {c.id for c in sps.of(p, RETURN).scenes}
    assert not new & {B[2], B[3]}
    assert [c.chapter_id for c in sps.of(p, RETURN).scenes] == [None, None]
    assert [c.name for c in sps.of(p, RETURN).scenes] == [c.name for c in fall.scenes]
    hop = sps.of(p, RETURN).hops[0]                 # the line follows the copies
    assert {hop.from_scene_id, hop.to_scene_id} == new and hop.id != fall_hop
    assert sorted(c.id for c in fall.scenes) == [B[2], B[3]]   # The Fall's own, untouched
    assert len(fall.chapter_decks) == 1 and not sps.of(p, RETURN).chapter_decks
    copied = studio_cards.stored(p)
    assert {k: v["from"] for k, v in copied.items()} == {
        new_id: old for old, new_id, _o in r.copies}
    assert all(v["scope"] == FALL for v in copied.values())
    p.save_project(str(path))
    assert not studio_store.problems(p, json.loads(path.read_text()))
    again = WriterProject.load_project(str(path))
    assert _ids_by_studio(again) == _ids_by_studio(p)          # the copies stay in The Return
    assert not studio_store.problems(again, json.loads(path.read_text()))
    ids = [c["id"] for c in json.loads(path.read_text())["video_studio"]["scenes"]]
    assert len(ids) == len(set(ids))
    assert "copies with new ids" in studio_load.line(r) and "tied to no part" in studio_load.line(r)


def test_a_board_loaded_back_into_its_own_studio_is_unchanged(tmp_path):
    p, _path = _project(tmp_path)
    board = _board(sps.of(p, FALL))
    before = board.model_dump()
    r = _load_into(p, FALL, board)
    assert r.count == 0 and r.decks_left == 0 and not r.ids
    assert board.model_dump() == before
    assert studio_load.line(r) == ""
    assert studio_cards.stored(p) == {}


def test_one_studio_loads_as_before_and_writes_nothing(tmp_path):
    p, path = _project(tmp_path, own=())
    board = _board(p.video_studio)
    before = board.model_dump()
    folder = fc.snapshot(path.parent)
    r = studio_load.prepare(p, board)
    assert r.count == 0 and board.model_dump() == before
    assert studio_load.settle(p, r)
    assert fc.snapshot(path.parent) == folder
    assert not list(path.parent.glob("*.studios.json"))


def test_a_shared_board_loaded_into_a_studio_of_its_own(tmp_path):
    """The shared Studio's board (b1, b5, b6, …) loaded into The Fall's:
    each card the shared Studio still has comes in as a copy; a copy tied
    to no part is pinned to The Fall, so it stays there at the next open."""
    p, path = _project(tmp_path)
    shared = sps.of(p, None)
    board = _board(shared)
    r = _load_into(p, FALL, board)
    assert r.count == len(shared.scenes)
    pins = sps.pins(p)
    assert all(pins.get(c.id) == FALL for c in sps.of(p, FALL).scenes)
    p.save_project(str(path))
    again = WriterProject.load_project(str(path))
    assert _ids_by_studio(again) == _ids_by_studio(p)
    assert not studio_store.problems(again, json.loads(path.read_text()))


def test_a_deck_another_studio_holds_but_whose_part_is_here_gets_a_new_id(tmp_path):
    """A deck of The Fall's part whose id The Return's Studio also holds (as
    a board loaded before this fix could leave): loaded into The Fall, it is
    kept with a new id; the cards no other Studio holds load as they were."""
    p, _path = _project(tmp_path)
    fall = sps.of(p, FALL)
    deck = fall.chapter_decks[0]
    sps.of(p, RETURN).chapter_decks = [deck.model_copy(deep=True)]
    board = _board(fall)
    r = _load_into(p, FALL, board)
    assert r.count == 0 and r.decks_left == 0
    assert sorted(c.id for c in board.scenes) == [B[2], B[3]]
    (kept,) = board.chapter_decks
    assert kept.id != deck.id and kept.chapter_id == "f1"
    assert [s.scene_id for s in kept.segments] == [s.scene_id for s in deck.segments]


def test_the_studio_screen_says_so_in_call_lines_only():
    src = (ROOT / "src" / "ui" / "video_studio" / "studio_widget.py").read_text()
    assert src.count("studio_load.") == 3
    assert len((ROOT / "src" / "data" / "studio_load.py").read_text().splitlines()) < 300
