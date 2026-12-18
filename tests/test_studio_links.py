"""B.8: cards linked, the store and what a link shows (subproject_studios.md,
*Bring in ▸ Its cards, linked*). Written before the code. No Qt, no model,
no ffmpeg, no video backend.

On copies of B.1's from-before ``hybrid_studio`` (Night Shift, with The
Fall, The Return and the podcast Harbour Talk). The Fall is given a Studio
of its own (its cards b2 and b3, and the line between them); the rest stay
in the shared Studio ("main")."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from src.data import safe_store, studio_cards as sc, studio_links as sl, studio_store
from src.models import subproject_studios as sps
from src.models.project import WriterProject
from src.video_studio.models import Scene

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_b"
FALL = "c813eea4"          # f1, f2: cards b2, b3
RETURN = "8f435532"        # r1: card b4
B1, B2, B3, B4 = "scene_b00000001", "scene_b00000002", "scene_b00000003", "scene_b00000004"


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    sl.forget_cache()
    yield
    safe_store._reset_for_tests()
    sl.forget_cache()


def _copy(tmp_path, name="hybrid_studio"):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _load(path):
    return WriterProject.load_project(str(path))


def _root(path):
    return Path(path).with_name(Path(path).stem + "_video_studio")


def _setup(tmp_path):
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


def _stored(path):
    return json.loads(studio_store.path_for(str(path)).read_text())


def _names(p, scope=None):
    return [(o, c.name) for o, c in sl.linked(p, scope)]


# ── The store ──────────────────────────────────────────────────────────

def test_a_link_is_stored_under_the_borrowers_studio_and_every_other_key_kept(tmp_path):
    path, p = _setup(tmp_path)
    f = studio_store.path_for(str(path))
    data = json.loads(f.read_text())
    data["later_key"] = {"keep": [1]}
    data["studios"][FALL]["extra"] = 2
    f.write_text(json.dumps(data))
    sl.forget_cache()
    assert sl.link(p, None, FALL)                               # all
    stored = _stored(path)
    assert stored["card_links"] == {"main": [{"from": FALL, "all": True}]}
    assert stored["later_key"] == {"keep": [1]} and stored["studios"][FALL]["extra"] == 2
    assert sl.links(p, None) == [{"from": FALL, "all": True}]


def test_a_sharing_subproject_links_into_the_shared_studio_and_its_link_names_the_owners(
        tmp_path):
    path, p = _setup(tmp_path)
    # The Return shares the shared Studio: its link is the shared Studio's.
    assert sl.studio_key(p, RETURN) == "main" and sl.studio_key(p, FALL) == FALL
    assert sl.link(p, RETURN, FALL, [B2])
    assert _stored(path)["card_links"] == {"main": [{"from": FALL, "cards": [B2]}]}
    assert _names(p, None) == _names(p, RETURN) == [(FALL, "The tide comes in")]
    # From The Fall: the shared Studio, whichever sharing subproject is named.
    assert sl.link(p, FALL, RETURN, [B4])
    assert _stored(path)["card_links"][FALL] == [{"from": "main", "cards": [B4]}]


def test_a_subproject_cannot_link_its_own_or_a_shared_with_studio(tmp_path):
    path, p = _setup(tmp_path)
    assert sl.why_not(p, FALL, FALL) == "self"
    assert sl.why_not(p, None, RETURN) == "self"                # The Return shares main's
    assert sl.why_not(p, RETURN, None) == "self"
    assert sl.link(p, FALL, FALL) is False and sl.link(p, None, RETURN) is False
    assert sl.why_not(p, None, "gone1234") == "owner"
    assert not studio_store.path_for(str(path)).read_text().count("card_links")


def test_refused_with_one_subproject_or_unsaved(tmp_path):
    p = _load(_copy(tmp_path, "novel_studio"))
    assert sl.why_not(p, None) == "one" and sl.link(p, None, "x") is False
    q = WriterProject(name="Unsaved")
    sp = q.create_subproject("Other")
    assert sl.why_not(q, sp.id, None) == "unsaved" and sl.link(q, sp.id, None) is False


def test_ticked_cards_add_to_a_link_and_an_all_link_stays_all(tmp_path):
    path, p = _setup(tmp_path)
    assert sl.link(p, None, FALL, [B3])
    assert sl.link(p, None, FALL, [B2, B3])
    assert sl.links(p, None) == [{"from": FALL, "cards": [B3, B2]}]
    assert _names(p) == [(FALL, "The tide comes in"), (FALL, "The call")]   # story order
    assert sl.link(p, None, FALL)
    assert sl.links(p, None) == [{"from": FALL, "all": True}]
    assert sl.link(p, None, FALL, [B2])
    assert sl.links(p, None) == [{"from": FALL, "all": True}]


# ── It follows its owner ───────────────────────────────────────────────

def test_linked_follows_its_owner_and_nothing_is_copied(tmp_path):
    path, p = _setup(tmp_path)
    shared_before = sps.of(p, None).model_dump(mode="json")
    owner_before = sps.of(p, FALL).model_dump(mode="json")
    assert sl.link(p, None, FALL)
    assert _names(p) == [(FALL, "The tide comes in"), (FALL, "The call")]
    owner = sps.of(p, FALL)
    owner.get_scene(B2).name = "The tide, renamed"                # renamed
    assert _names(p)[0] == (FALL, "The tide, renamed")
    owner.hops = []                                               # re-ordered
    owner.add_hop(B3, B2)
    assert [c.id for _o, c in sl.linked(p, None)] == [B3, B2]
    owner.add_scene(Scene(id="scene_new00001", name="New one", chapter_id="f1"))   # added
    assert "scene_new00001" in [c.id for _o, c in sl.linked(p, None)]
    owner.delete_scene(B2)                                        # deleted
    assert B2 not in [c.id for _o, c in sl.linked(p, None)]
    assert sl.gone(p, None) == 0                                  # an all-link names none
    # The borrower's Studio holds no linked card; the owner's was only read.
    assert sps.of(p, None).model_dump(mode="json") == shared_before
    assert owner_before != sps.of(p, FALL).model_dump(mode="json")   # (the test's own edits)


def test_a_copy_handed_out_never_reaches_the_owners_card(tmp_path):
    path, p = _setup(tmp_path)
    sl.link(p, None, FALL, [B2])
    _o, card = sl.find(p, None, B2)
    card.name = "Changed here"
    card.prompt = "Changed here"
    assert sps.find_card(p, B2)[1].name == "The tide comes in"


def test_a_named_card_the_owner_deleted_is_counted_gone_and_its_id_kept(tmp_path):
    path, p = _setup(tmp_path)
    sl.link(p, None, FALL, [B2, B3])
    sps.of(p, FALL).delete_scene(B3)
    assert _names(p) == [(FALL, "The tide comes in")]
    assert sl.gone(p, None) == 1
    assert sl.links(p, None) == [{"from": FALL, "cards": [B2, B3]}]


def test_a_link_of_a_link_brings_nothing(tmp_path):
    path, p = _setup(tmp_path)
    sps.give_own(p, RETURN)                                        # The Return: its own (b4)
    assert sl.link(p, FALL, None, [B1])                            # The Fall links Night Shift's b1
    assert sl.link(p, RETURN, FALL)                                # The Return links all of The Fall
    shown = [c.id for _o, c in sl.linked(p, RETURN)]
    assert shown == [B2, B3] and B1 not in shown                  # never The Fall's link


def test_unlink_deletes_no_card_and_no_file(tmp_path):
    path, p = _setup(tmp_path)
    files = _tree(_root(path))
    dump = p.model_dump(mode="json")
    sl.link(p, None, FALL, [B2, B3])
    assert sl.unlink(p, None, FALL, [B2])
    assert sl.links(p, None) == [{"from": FALL, "cards": [B3]}]
    assert sl.unlink(p, None, FALL)
    assert "card_links" not in _stored(path)
    sl.link(p, None, FALL)
    assert sl.unlink(p, None, FALL, [B2])                          # an all-link goes whole
    assert sl.links(p, None) == []
    assert p.model_dump(mode="json") == dump and _tree(_root(path)) == files


def test_dropping_the_owner_keeps_the_link_and_shows_it_gone(tmp_path):
    path, p = _setup(tmp_path)
    sl.link(p, None, FALL, [B2])
    p.delete_subproject(FALL)
    links = sl.read(p, None)
    assert [(x.owner, x.here) for x in links] == [(FALL, False)]
    assert sl.linked(p, None) == [] and sl.gone(p, None) == 1
    assert sl.links(p, None) == [{"from": FALL, "cards": [B2]}]    # kept
    # Its cards fell to the shared Studio (B.1): there, as the shared Studio's own.
    assert sps.find_card(p, B2)[0] == "main"


def test_an_owner_set_to_share_again_is_not_here(tmp_path):
    path, p = _setup(tmp_path)
    sl.link(p, None, FALL)
    sps.share_again(p, FALL)
    assert [x.here for x in sl.read(p, None)] == [False] and sl.linked(p, None) == []


def test_unknown_keys_survive_and_a_link_naming_a_gone_subproject_is_kept(tmp_path):
    path, p = _setup(tmp_path)
    f = studio_store.path_for(str(path))
    data = json.loads(f.read_text())
    data["card_links"] = {"main": [{"from": "gone1234", "cards": ["scene_x"], "extra": 1},
                                   "not a link"],
                          "gone5678": [{"from": "main", "all": True}],
                          "_later": 3}
    f.write_text(json.dumps(data))
    sl.forget_cache()
    assert [(x.owner, x.here) for x in sl.read(p, None)] == [("gone1234", False)]
    assert sl.linked(p, None) == []
    assert sl.link(p, None, FALL, [B2])
    p.save_project(str(path))
    after = _stored(path)["card_links"]
    assert after["gone5678"] == [{"from": "main", "all": True}] and after["_later"] == 3
    assert after["main"][0] == {"from": "gone1234", "cards": ["scene_x"], "extra": 1}
    assert after["main"][1] == "not a link"
    assert after["main"][2] == {"from": FALL, "cards": [B2]}


# ── Saved, reopened, and in the older code ─────────────────────────────

def test_save_and_reopen_the_links_are_there_and_no_card_is_held_twice(tmp_path):
    path, p = _setup(tmp_path)
    sl.link(p, None, FALL)
    p.save_project(str(path))
    sl.forget_cache()
    q = _load(path)
    assert _names(q) == [(FALL, "The tide comes in"), (FALL, "The call")]
    raw = json.loads(path.read_text())
    ids = [c["id"] for c in raw["video_studio"]["scenes"]]
    assert len(ids) == len(set(ids)) and ids.count(B2) == 1
    assert not studio_store.problems(q, raw)


def test_deleting_a_card_in_the_borrowers_studio_keeps_a_file_a_linked_card_names(tmp_path):
    path, p = _setup(tmp_path)
    sl.link(p, None, FALL, [B2])
    _s, b2 = sps.find_card(p, B2)
    clip = Path(b2.clips[0].file_path)
    assert clip.exists()
    # A card of the borrower names the same file (as a copy would).
    r = sc.copy_in(p, FALL, [B2], None)
    shared = sps.of(p, None)
    assert sps.still_used_anywhere(str(clip), p, by_name=False, skip=r.cards[0])
    shared.delete_scene(r.cards[0].id)
    assert clip.exists() and sps.find_card(p, B2)[1] is not None


def test_the_older_code_opens_a_project_with_links(tmp_path):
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
    sl.link(p, None, FALL)
    sl.link(p, FALL, None, [B1])
    p.save_project(str(path))
    code = ("import sys, json; sys.path.insert(0, sys.argv[1]);"
            "from src.models.project import WriterProject;"
            "p = WriterProject.load_project(sys.argv[2]);"
            "print(json.dumps([s.id for s in p.video_studio.scenes]))")
    out = subprocess.run([sys.executable, "-c", code, str(old), str(path)],
                         capture_output=True, text=True, cwd=str(old))
    assert out.returncode == 0, out.stderr[-2000:]
    ids = json.loads(out.stdout.strip().splitlines()[-1])
    assert len(ids) == len(set(ids)) and {B1, B2, B3} <= set(ids)


def test_a_novel_from_before_saves_byte_for_byte_with_no_studios_file(tmp_path):
    path = _copy(tmp_path, "novel_studio")
    _load(path).save_project(str(path))
    raw = path.read_bytes()
    p = _load(path)
    assert sl.read(p, None) == [] and sl.linked(p, None) == []
    p.save_project(str(path))
    assert not studio_store.path(p).exists()
    import re
    strip = lambda b: re.sub(rb'"(updated_at|last_updated)": "[^"]*"', b"", b)   # noqa: E731
    assert strip(path.read_bytes()) == strip(raw)
