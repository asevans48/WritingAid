"""B.1: a Studio for each subproject, how it is held and stored
(subproject_studios.md, *Every card stays in the project file*, *Stored*,
dangers 1, 2, 9, 10 and 12). No Qt."""

from __future__ import annotations

import copy
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_b"
sys.path.insert(0, str(ROOT / "scripts"))

from src.data import safe_store, studio_store  # noqa: E402
from src.models import subproject_studios as studios  # noqa: E402
from src.models.project import Chapter, Manuscript, WriterProject  # noqa: E402
from src.video_studio.models import (CharacterReference, ChapterDeck, Scene,  # noqa: E402
                                     VideoEditorSession, VideoStudio)


def _copy(tmp_path, name):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _load(path):
    return WriterProject.load_project(str(path))


def _unstamped(path):
    raw = Path(path).read_bytes()
    raw = re.sub(rb',\n  "updated_at": "[^"]*"\n}\s*$', b"\n}", raw)
    return re.sub(rb'\n  "project_path": "[^"]*",', b"", raw)


def _studios_file(path):
    return Path(path).with_name(Path(path).stem + ".studios.json")


def _side(path, sid):
    return json.loads((Path(path).parent / "subprojects" / sid / "subproject.json").read_text())


def _ids(studio):
    return [c.id for c in studio.scenes] if studio is not None else []


def _file_ids(path):
    return [c["id"] for c in json.loads(Path(path).read_text())["video_studio"]["scenes"]]


def _new(tmp_path, name="Universe"):
    """A saved project: two chapters, a shared Studio with one card, and a
    subproject made now (so with a Studio of its own) with two parts."""
    path = tmp_path / "p" / "project.writerproj"
    path.parent.mkdir(parents=True)
    p = WriterProject(name=name, manuscript=Manuscript(title=name))
    p.manuscript.chapters = [Chapter(id="m1", number=1, title="One")]
    p.video_studio = VideoStudio(style_preset="noir")
    p.video_studio.add_scene(Scene(id="scene_main1", name="Main", chapter_id="m1"))
    a = p.create_subproject("A")
    a.manuscript.chapters = [Chapter(id="a1", number=1, title="A one"),
                             Chapter(id="a2", number=2, title="A two")]
    p._normalize_manuscript_roots()
    p.save_project(str(path))
    return path, p, a


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    yield
    safe_store._reset_for_tests()


# ── Nothing changes for a project from before ──────────────────────────

@pytest.mark.parametrize("name", ["novel_studio", "hybrid_studio", "novel_no_studio"])
def test_a_project_from_before_opens_saves_and_reopens_byte_for_byte(tmp_path, name):
    path = _copy(tmp_path, name)
    stored = json.loads(path.read_text())["video_studio"]
    p = _load(path)
    p.save_project(str(path))                         # settles, as before phase B
    settled = _unstamped(path)
    p = _load(path)
    p.save_project(str(path))
    assert _unstamped(path) == settled
    assert json.loads(path.read_text())["video_studio"] == (
        None if stored is None else json.loads(settled)["video_studio"])
    assert not _studios_file(path).exists()
    for sp in p.subprojects:
        assert "studio" not in _side(path, sp.id)


def test_the_studio_of_a_project_from_before_is_as_it_was(tmp_path):
    path = _copy(tmp_path, "novel_studio")
    raw = json.loads(path.read_text())["video_studio"]
    p = _load(path)
    assert p.video_studio.model_dump(mode="json") == raw
    assert studios.of(p, None) is p.video_studio
    assert studios.every(p) == [("main", p.video_studio)]


def test_the_hybrids_subprojects_share_one_studio(tmp_path):
    path = _copy(tmp_path, "hybrid_studio")
    p = _load(path)
    shared = p.video_studio
    for sp in p.subprojects:
        assert studios.state(p, sp.id) == studios.SHARES
        assert studios.of(p, sp.id) is shared
    assert studios.state(p, None) == studios.FIRST
    p.activate_subproject(p.subprojects[1].id)
    assert p.video_studio is shared
    p.video_studio.add_scene(Scene(id="scene_novella", name="In a novella", chapter_id="r1"))
    p.save_project(str(path))
    assert "scene_novella" in _file_ids(path)
    assert not _studios_file(path).exists()


def test_the_same_edit_is_byte_for_byte_what_the_code_from_before_writes(tmp_path):
    """make_before_phase_b.py made the edit with the code from before phase
    B and kept the file (expected/); this code makes it on a copy."""
    import make_before_phase_b as before
    path = _copy(tmp_path, "hybrid_studio")
    before.the_edit(str(path))
    assert _unstamped(path) == _unstamped(BEFORE / "expected" / "hybrid_studio_after_edit.writerproj")
    assert not _studios_file(path).exists()


def test_a_novel_that_never_opened_the_studio_still_has_none(tmp_path):
    path = _copy(tmp_path, "novel_no_studio")
    p = _load(path)
    assert p.video_studio is None and studios.of(p, None) is None
    p.save_project(str(path))
    p = _load(path)
    assert p.video_studio is None
    assert json.loads(path.read_text())["video_studio"] is None


# ── The dangers ────────────────────────────────────────────────────────

def test_a_save_with_an_own_studio_open_writes_every_card(tmp_path):
    path, p, a = _new(tmp_path)
    p.activate_subproject(a.id)
    assert p.video_studio is studios.of(p, a.id) is not studios.of(p, None)
    p.video_studio.add_scene(Scene(id="scene_a1", name="A's", chapter_id="a1"))
    p.video_studio.add_scene(Scene(id="scene_loose", name="Tied to none"))
    p.save_project(str(path))
    assert _file_ids(path) == ["scene_main1", "scene_a1", "scene_loose"]
    again = _load(path)
    assert _ids(studios.of(again, None)) == ["scene_main1"]
    assert _ids(studios.of(again, a.id)) == ["scene_a1", "scene_loose"]
    assert json.loads(_studios_file(path).read_text())["cards"] == {"scene_loose": a.id}
    assert again.active_subproject_id == a.id and again.video_studio is studios.of(again, a.id)


def test_assigning_a_new_studio_replaces_the_open_ones_only(tmp_path):
    path, p, a = _new(tmp_path)
    shared = studios.of(p, None)
    p.activate_subproject(a.id)
    fresh = VideoStudio()
    p.video_studio = fresh                        # set_project, chat_reach, Load a storyboard
    assert studios.of(p, a.id) is fresh
    assert studios.of(p, None) is shared and _ids(shared) == ["scene_main1"]
    assert fresh.character_references is shared.character_references


def test_another_scopes_studio_is_refused(tmp_path, capsys):
    path, p, a = _new(tmp_path)
    shared = studios.of(p, None)
    own = studios.of(p, a.id)
    p.activate_subproject(a.id)
    p.video_studio = shared
    assert studios.of(p, a.id) is own
    assert p.video_studio is own
    assert "Refusing another subproject's Studio" in capsys.readouterr().out


def test_a_swap_after_an_unsynced_assignment_loses_nothing(tmp_path):
    path, p, a = _new(tmp_path)
    p.activate_subproject(a.id)
    fresh = VideoStudio()
    fresh.add_scene(Scene(id="scene_fresh", chapter_id="a2"))
    p.video_studio = fresh
    p.activate_subproject(None)                   # no sync in between
    assert _ids(p.video_studio) == ["scene_main1"]
    assert studios.of(p, a.id) is fresh
    p.save_project(str(path))
    assert _file_ids(path) == ["scene_main1", "scene_fresh"]


def test_a_line_between_two_studios_is_kept_aside_and_comes_back(tmp_path):
    path, p, a = _new(tmp_path)
    shared = studios.of(p, None)
    shared.add_scene(Scene(id="scene_m2", chapter_id="m1"))
    shared.add_scene(Scene(id="scene_a2", chapter_id="a2"))     # made in the shared one
    hop = shared.add_hop("scene_main1", "scene_a2")
    studios.resplit(p)                                           # its card goes to A by its part
    assert _ids(studios.of(p, a.id)) == ["scene_a2"]
    assert hop not in shared.hops and hop not in studios.of(p, a.id).hops
    assert p._loose_hops == [hop]
    p.save_project(str(path))
    assert hop.id in [h["id"] for h in json.loads(path.read_text())["video_studio"]["hops"]]
    again = _load(path)
    assert [h.id for h in again._loose_hops] == [hop.id]
    assert studios.share_again(again, a.id)
    assert hop.id in [h.id for h in studios.of(again, None).hops]
    assert again._loose_hops == []


def test_an_unreadable_studios_file_uses_the_recovery_copies(tmp_path):
    path, p, a = _new(tmp_path)
    own = studios.of(p, a.id)
    own.style_preset = "anime"
    own.add_scene(Scene(id="scene_a1", chapter_id="a1"))
    own.add_scene(Scene(id="scene_loose"))
    p.save_project(str(path))
    told = []
    safe_store.set_notifier(told.append)
    _studios_file(path).write_text("{ not json")
    again = _load(path)
    assert studios.state(again, a.id) == studios.OWN
    assert studios.of(again, a.id).style_preset == "anime"
    assert _ids(studios.of(again, a.id)) == ["scene_a1", "scene_loose"]
    assert sorted(_ids(studios.of(again, None)) + _ids(studios.of(again, a.id))) == \
        sorted(_file_ids(path))
    assert list(path.parent.glob("project.studios.json.unreadable*")) or \
        list(path.parent.glob("*studios*unreadable*")) or \
        [f for f in path.parent.iterdir() if "studios" in f.name and f.name != "project.studios.json"]
    assert any("recovery copy: A" in m for m in told)
    again.save_project(str(path))                 # written afresh from what was held
    data = json.loads(_studios_file(path).read_text())
    assert data["studios"][a.id]["own"] is True and data["cards"] == {"scene_loose": a.id}


def test_with_no_studios_file_and_no_copies_every_subproject_shares(tmp_path):
    path, p, a = _new(tmp_path)
    studios.of(p, a.id).add_scene(Scene(id="scene_a1", chapter_id="a1"))
    p.save_project(str(path))
    _studios_file(path).unlink()
    side = _side(path, a.id)
    side.pop("studio")
    (path.parent / "subprojects" / a.id / "subproject.json").write_text(json.dumps(side))
    again = _load(path)
    assert studios.state(again, a.id) == studios.SHARES
    assert _ids(again.video_studio) == ["scene_main1", "scene_a1"]
    assert studios.of(again, a.id) is again.video_studio


def test_a_subproject_dropped_while_open(tmp_path):
    path, p, a = _new(tmp_path)
    p.activate_subproject(a.id)
    p.video_studio.add_scene(Scene(id="scene_a1", chapter_id="a1"))
    p.save_project(str(path))
    assert p.delete_subproject(a.id, project_file=str(path))
    assert p.active_subproject_id is None
    assert _ids(p.video_studio) == ["scene_main1", "scene_a1"]
    assert _file_ids(path) == ["scene_main1", "scene_a1"]
    assert a.id in json.loads(_studios_file(path).read_text())["studios"]
    again = _load(path)
    assert _ids(again.video_studio) == ["scene_main1", "scene_a1"]
    again.save_project(str(path))
    assert a.id in json.loads(_studios_file(path).read_text())["studios"]


def test_a_failed_drop_puts_the_studio_back(tmp_path, monkeypatch):
    path, p, a = _new(tmp_path)
    own = studios.of(p, a.id)
    own.add_scene(Scene(id="scene_a1", chapter_id="a1"))

    def broken(*args, **kwargs):
        raise OSError("disk full")
    monkeypatch.setattr(WriterProject, "save_project", broken)
    with pytest.raises(OSError):
        p.delete_subproject(a.id, project_file=str(path))
    monkeypatch.undo()
    assert studios.of(p, a.id) is own and _ids(own) == ["scene_a1"]


def test_cards_an_older_version_added_are_split_by_the_rule(tmp_path):
    path, p, a = _new(tmp_path)
    p.save_project(str(path))
    raw = json.loads(path.read_text())
    for cid, chapter in (("scene_old_a", "a2"), ("scene_old_none", None)):
        raw["video_studio"]["scenes"].append(Scene(id=cid, chapter_id=chapter).model_dump(mode="json"))
    path.write_text(json.dumps(raw, indent=2))
    again = _load(path)
    assert _ids(studios.of(again, a.id)) == ["scene_old_a"]
    assert _ids(studios.of(again, None)) == ["scene_main1", "scene_old_none"]


# ── The states ─────────────────────────────────────────────────────────

def test_a_subproject_made_now_has_an_own_empty_studio_and_its_look_comes_back(tmp_path):
    path, p, a = _new(tmp_path)
    own = studios.of(p, a.id)
    assert studios.state(p, a.id) == studios.OWN
    assert own.scenes == [] and studios.look_of(own) == studios.look_of(VideoStudio())
    own.style_preset = "watercolor"
    own.grid_cols = 9
    assert studios.share_again(p, a.id)
    assert studios.state(p, a.id) == studios.SHARES and studios.of(p, a.id) is studios.of(p, None)
    p.save_project(str(path))
    entry = json.loads(_studios_file(path).read_text())["studios"][a.id]
    assert entry["own"] is False and entry["look"]["style_preset"] == "watercolor"
    again = _load(path)
    back = studios.give_own(again, a.id)
    assert back.style_preset == "watercolor" and back.grid_cols == 9
    assert studios.give_own(p, a.id).style_preset == "watercolor"


def test_give_own_on_a_novella_from_before_takes_its_cards_and_decks(tmp_path):
    path = _copy(tmp_path, "hybrid_studio")
    p = _load(path)
    fall = p.subprojects[0]
    before = sorted(_ids(p.video_studio))
    own = studios.give_own(p, fall.id)
    assert _ids(own) == ["scene_b00000002", "scene_b00000003"]
    assert [d.id for d in own.chapter_decks] == ["deck_f1"]
    assert [h.id for h in own.hops] == ["hop_b00000000"]
    assert "scene_b00000002" not in _ids(studios.of(p, None))
    assert sorted(_ids(studios.of(p, None)) + _ids(own)) == before
    assert {h.id for h in p._loose_hops} == {"hop_b00000001", "hop_b00000002"}
    p.save_project(str(path))
    assert sorted(_file_ids(path)) == before
    assert _side(path, fall.id)["studio"]["cards"] == _ids(own)
    # Nothing under the Studio's folder moved.
    assert sorted(x.name for x in (path.parent / "Night Shift_video_studio" / "scenes").iterdir()) == \
        sorted(x.name for x in (BEFORE / "hybrid_studio" / "Night Shift_video_studio" / "scenes").iterdir())


def test_the_projects_lists_are_one_list_in_every_studio(tmp_path):
    path, p, a = _new(tmp_path)
    p.activate_subproject(a.id)
    p.video_studio.character_references.append(CharacterReference(id="chref_x", name="Mara"))
    p.video_studio.video_editor_sessions.append(VideoEditorSession(id="ves_x", source_path="/x.mp4"))
    p.activate_subproject(None)
    assert [r.id for r in p.video_studio.character_references] == ["chref_x"]
    p.save_project(str(path))
    vs = json.loads(path.read_text())["video_studio"]
    assert [r["id"] for r in vs["character_references"]] == ["chref_x"]
    assert [s["id"] for s in vs["video_editor_sessions"]] == ["ves_x"]
    again = _load(path)
    assert studios.of(again, a.id).character_references is studios.of(again, None).character_references


def test_unknown_keys_in_the_studios_file_survive_a_save(tmp_path):
    path, p, a = _new(tmp_path)
    p.save_project(str(path))
    data = json.loads(_studios_file(path).read_text())
    data["sources"] = {"scene_x": {"scope": "main", "chapter": "m1"}}
    data["studios"][a.id]["later"] = 1
    data["studios"][a.id]["look"]["later_look"] = "kept"
    data["studios"]["gone0000"] = {"own": True, "look": {}}
    data["cards"] = {"scene_nobody": "gone0000"}
    _studios_file(path).write_text(json.dumps(data))
    again = _load(path)
    studios.of(again, a.id).style_preset = "ink"
    again.save_project(str(path))
    data = json.loads(_studios_file(path).read_text())
    assert data["sources"] == {"scene_x": {"scope": "main", "chapter": "m1"}}
    assert data["studios"][a.id]["later"] == 1
    assert data["studios"][a.id]["look"]["later_look"] == "kept"
    assert data["studios"][a.id]["look"]["style_preset"] == "ink"
    assert data["studios"]["gone0000"] == {"own": True, "look": {}}
    assert data["cards"] == {"scene_nobody": "gone0000"}


def test_a_newer_apps_file_is_read_and_never_written(tmp_path):
    path, p, a = _new(tmp_path)
    p.save_project(str(path))
    data = json.loads(_studios_file(path).read_text())
    data["version"] = 2
    _studios_file(path).write_text(json.dumps(data))
    text = _studios_file(path).read_text()
    again = _load(path)
    studios.of(again, a.id).style_preset = "ink"
    again.save_project(str(path))
    assert _studios_file(path).read_text() == text


def test_every_dump_and_copy_writes_the_merge(tmp_path):
    path, p, a = _new(tmp_path)
    p.activate_subproject(a.id)
    p.video_studio.add_scene(Scene(id="scene_a1", chapter_id="a1"))
    p.video_studio.chapter_decks.append(ChapterDeck(id="deck_a1", chapter_id="a1"))
    for dump in (p.model_dump(), p.model_dump(mode="json"), json.loads(p.model_dump_json())):
        assert [c["id"] for c in dump["video_studio"]["scenes"]] == ["scene_main1", "scene_a1"]
        assert [d["id"] for d in dump["video_studio"]["chapter_decks"]] == ["deck_a1"]
        assert dump["video_studio"]["style_preset"] == "noir"      # the shared Studio's look
    assert "video_studio" not in p.model_dump(exclude={"video_studio"})
    deep = p.model_copy(deep=True)
    assert deep.video_studio is studios.of(deep, a.id) and _ids(deep.video_studio) == ["scene_a1"]
    assert deep.video_studio is not p.video_studio
    assert (studios.of(deep, a.id).character_references
            is studios.of(deep, None).character_references)
    clone = copy.deepcopy(p)
    assert _ids(studios.of(clone, None)) == ["scene_main1"]
    shallow = p.model_copy(update={"description": "x"})
    assert [c["id"] for c in shallow.model_dump()["video_studio"]["scenes"]] == ["scene_main1", "scene_a1"]
    rebuilt = WriterProject(**json.loads(p.model_dump_json()))
    assert _ids(rebuilt.video_studio) == ["scene_main1", "scene_a1"]   # as an older version sees it
    assert p.create_draft_from_current("D") is not None
    p.save_project(str(path))
    assert _file_ids(path) == ["scene_main1", "scene_a1"]
    sys.path.insert(0, str(ROOT / "scripts"))
    import check_project_safety as safety
    assert safety.describe(p)["sections"]["video_studio"] == \
        safety.describe(_load(path))["sections"]["video_studio"]


def test_an_interrupted_write_leaves_the_old_file_whole(tmp_path, monkeypatch):
    path, p, a = _new(tmp_path)
    p.save_project(str(path))
    before = _studios_file(path).read_bytes()
    studios.of(p, a.id).style_preset = "new look"
    real = os.replace

    def broken(src, dst, *args, **kwargs):
        if str(dst).endswith(".studios.json"):
            raise OSError("disk full")
        return real(src, dst, *args, **kwargs)
    monkeypatch.setattr(os, "replace", broken)
    p.save_project(str(path))                      # never stops the project's save
    monkeypatch.undo()
    assert _studios_file(path).read_bytes() == before
    assert not [f for f in path.parent.iterdir() if f.name.endswith(".tmp")]
    assert _side(path, a.id)["studio"]["look"]["style_preset"] == "new look"
    p.save_project(str(path))
    assert json.loads(_studios_file(path).read_text())["studios"][a.id]["look"]["style_preset"] == "new look"


def test_a_recovered_orphan_gets_its_sidecars_studio(tmp_path):
    path, p, a = _new(tmp_path)
    studios.of(p, a.id).add_scene(Scene(id="scene_orphan"))
    p.save_project(str(path))
    raw = json.loads(path.read_text())
    raw["subprojects"] = []                        # an older app saved it
    path.write_text(json.dumps(raw))
    _studios_file(path).unlink()
    again = _load(path)
    assert [sp.id for sp in again.subprojects] == [a.id]
    assert _ids(studios.of(again, a.id)) == ["scene_orphan"]


def test_the_holder_follows_when_the_open_subproject_leaves_the_list(tmp_path):
    path, p, a = _new(tmp_path)
    p.activate_subproject(a.id)
    p.video_studio.add_scene(Scene(id="scene_a1", chapter_id="a1"))
    p.subprojects = []
    studios.sync(p)
    assert p.video_studio is studios.of(p, None)
    assert "scene_a1" in _ids(p.video_studio)           # folded back, never lost


def test_card_lookup_reads_every_studio(tmp_path):
    path, p, a = _new(tmp_path)
    studios.of(p, a.id).add_scene(Scene(id="scene_a1", chapter_id="a1"))
    assert studios.find_card(p, "scene_a1")[0] == a.id
    assert studios.find_card(p, "scene_main1")[0] == "main"
    assert studios.find_card(p, "nope") == (None, None)
    assert sorted(c.id for c in studios.all_cards(p)) == ["scene_a1", "scene_main1"]
    card = studios.find_card(p, "scene_a1")[1]
    assert studios.scope_of(p, card) == a.id
    card.chapter_id = "m1"
    assert studios.scope_of(p, card) == "main"
    studios.pins(p)[card.id] = a.id
    assert studios.scope_of(p, card) == a.id


# ── The older code ─────────────────────────────────────────────────────

def test_a_project_with_two_own_studios_opens_in_the_older_code(tmp_path):
    """The code at the fixtures' commit (from before phase B), in its own
    process: its one Studio holds every card."""
    made = json.loads((BEFORE / "made.json").read_text())
    old = tmp_path / "old"
    old.mkdir()
    try:
        archive = subprocess.run(["git", "-C", str(ROOT), "archive", made["commit"], "src"],
                                 capture_output=True, check=True).stdout
    except Exception as e:                      # no git here: nothing to compare with
        pytest.skip(f"git archive not available: {e}")
    subprocess.run(["tar", "-x", "-C", str(old)], input=archive, check=True)
    path, p, a = _new(tmp_path)
    b = p.create_subproject("B")
    b.manuscript.chapters = [Chapter(id="b1", number=1, title="B one")]
    p._normalize_manuscript_roots()
    studios.of(p, a.id).add_scene(Scene(id="scene_a1", chapter_id="a1"))
    studios.of(p, b.id).add_scene(Scene(id="scene_b1", chapter_id="b1"))
    studios.of(p, b.id).add_scene(Scene(id="scene_b_loose"))
    p.save_project(str(path))
    code = ("import sys, json; sys.path.insert(0, sys.argv[1]);"
            "from src.models.project import WriterProject;"
            "p = WriterProject.load_project(sys.argv[2]);"
            "print(json.dumps(sorted(s.id for s in p.video_studio.scenes)))")
    out = subprocess.run([sys.executable, "-c", code, str(old), str(path)],
                         capture_output=True, text=True, cwd=str(old))
    assert out.returncode == 0, out.stderr[-2000:]
    assert json.loads(out.stdout.strip().splitlines()[-1]) == \
        ["scene_a1", "scene_b1", "scene_b_loose", "scene_main1"]


# ── The safety check ───────────────────────────────────────────────────

def test_the_safety_check_reads_the_studios_file(tmp_path, capsys):
    import check_project_safety as safety
    path = _copy(tmp_path, "hybrid_studio")
    assert safety.check(path) is True
    p = _load(path)
    studios.give_own(p, p.subprojects[0].id)
    p.save_project(str(path))
    capsys.readouterr()
    before = safety.snapshot(path.parent)
    assert safety.check(path) is True
    out = capsys.readouterr().out
    assert "studios.json: 1 Studio(s) of their own, 0 sharing again, 0 card(s) placed by name" in out
    assert "Studios: 2 (1 of their own); every card in one Studio" in out
    assert safety.snapshot(path.parent) == before


def test_the_studio_check_finds_a_card_in_two_studios(tmp_path):
    path, p, a = _new(tmp_path)
    card = studios.of(p, None).scenes[0]
    studios.of(p, a.id).scenes.append(card)
    raw = json.loads(path.read_text())
    found = studio_store.problems(p, raw)
    assert any("in two Studios" in x for x in found)


# ── J.12: a project added as subprojects, and its Undo ─────────────────

def test_an_added_projects_studios_go_with_its_undo_and_its_rollback(tmp_path, monkeypatch):
    from src.data import project_add as pa
    j = ROOT / "tests" / "fixtures" / "before_phase_j"
    shutil.copytree(j / "hybrid", tmp_path / "target")
    shutil.copytree(j / "novel_novellas", tmp_path / "source")
    path = next((tmp_path / "target").glob("*.writerproj"))
    target = _load(path)
    target.save_project(str(path))
    target = _load(path)
    assert not _studios_file(path).exists()
    assert studio_store.path(target) in pa._side_paths(target)
    source, scratch = pa.read(next((tmp_path / "source").glob("*.writerproj")), target)
    try:
        added = pa.apply(pa.plan(source, target, scratch))
    finally:
        pa.discard(scratch)
    assert added.scopes and all(studios.state(target, sid) == studios.OWN for sid in added.scopes)
    assert set(json.loads(_studios_file(path).read_text())["studios"]) == set(added.scopes)
    done, _said = pa.undo(target, added)
    assert done
    assert not _studios_file(path).exists()
    assert not set(target._studios) & set(added.scopes)
    assert not set(studios.entries(target)) & set(added.scopes)
    # A failure half way: nothing of the add is held.
    source, scratch = pa.read(next((tmp_path / "source").glob("*.writerproj")), target)
    plan = pa.plan(source, target, scratch)
    monkeypatch.setattr(target, "save_project", lambda *a, **k: (_ for _ in ()).throw(OSError("no")))
    with pytest.raises(pa.AddFailed):
        pa.apply(plan)
    pa.discard(scratch)
    assert set(target._studios) <= {sp.id for sp in target.subprojects}
    assert not _studios_file(path).exists()


# ── B.2: every reader, the right Studio ────────────────────────────────

TALK = "de8f27d6"          # the hybrid's podcast (e1 has an episode's own video)
FALL = "c813eea4"
RETURN = "8f435532"


def _talk_own(tmp_path):
    path = _copy(tmp_path, "hybrid_studio")
    p = _load(path)
    studios.give_own(p, TALK)
    p.save_project(str(path))
    return path, _load(path)


def test_a_video_note_is_kept_while_another_subproject_is_open(tmp_path):
    from src.video_studio import chapter_video as cv
    path, p = _talk_own(tmp_path)
    assert p.active_subproject_id is None
    assert "scene_1b4047e6f1" in _ids(studios.of(p, TALK))
    assert p.video_studio.get_scene("scene_1b4047e6f1") is None      # not in the open one
    kind = path.with_name(path.stem + ".kind.json")
    assert cv.record(p, "scene_b00000001", "c1")                    # a note saved in the main
    data = json.loads(kind.read_text())
    assert data["chapter_videos"]["e1"] == ["scene_1b4047e6f1"]       # the podcast's kept
    assert data["chapter_videos"]["c1"] == ["scene_b00000001"]
    assert cv.follow_cards(p) is None                                # nothing to tidy away
    assert cv.record_manuscript(p, "scene_b00000006", None)
    assert json.loads(kind.read_text())["chapter_videos"]["e1"] == ["scene_1b4047e6f1"]


def test_the_tree_marks_a_part_whose_video_is_in_a_studio_not_open(tmp_path):
    from src.video_studio import chapter_video as cv
    _path, p = _talk_own(tmp_path)
    assert cv.marks(p) == {"e1": 1}
    assert [c.id for c in cv.cards(p, "e1")] == ["scene_1b4047e6f1"]
    assert [c.id for c in cv.chapter_scenes(p, "e1")] == ["scene_b00000005", "scene_1b4047e6f1"] \
        or {c.id for c in cv.chapter_scenes(p, "e1")} == {"scene_b00000005", "scene_1b4047e6f1"}
    p.activate_subproject(TALK)
    assert cv.marks(p) == {"e1": 1}


def test_a_moved_part_takes_its_cards_to_an_own_studio_and_undo_brings_them_back(tmp_path):
    from src.data import chapter_move as cm
    path = _copy(tmp_path, "hybrid_studio")
    p = _load(path)
    studios.give_own(p, FALL)
    p.save_project(str(path))
    assert "scene_b00000001" in _ids(studios.of(p, None))           # tied to c1, the main's
    r = cm.move_chapters(p, [(None, "c1")], FALL, project_file=str(path))
    assert "scene_b00000001" in _ids(studios.of(p, FALL))
    assert "scene_b00000001" not in _ids(studios.of(p, None))
    q = _load(path)
    assert "scene_b00000001" in _ids(studios.of(q, FALL))
    cm.undo(p, r, project_file=str(path))
    assert "scene_b00000001" in _ids(studios.of(p, None))
    assert "scene_b00000001" not in _ids(studios.of(p, FALL))
    q = _load(path)
    assert "scene_b00000001" in _ids(studios.of(q, None))
    assert sorted(_file_ids(path)) == sorted(_file_ids(BEFORE / "hybrid_studio" / "Night Shift.writerproj"))


def test_a_pinned_card_follows_its_moved_part_and_undo_puts_the_pin_back(tmp_path):
    from src.data import chapter_move as cm
    path = _copy(tmp_path, "hybrid_studio")
    p = _load(path)
    studios.give_own(p, FALL)
    studios.pins(p)["scene_b00000001"] = FALL                       # c1's card, kept in The Fall
    studios.split_loaded(p)                                          # as a stored pin is read
    assert "scene_b00000001" in _ids(studios.of(p, FALL))
    p.save_project(str(path))
    r = cm.move_chapters(p, [(None, "c1")], RETURN, project_file=str(path))
    assert "scene_b00000001" not in studios.pins(p)
    assert "scene_b00000001" in _ids(studios.of(p, None))           # with its part (shares)
    cm.undo(p, r, project_file=str(path))
    assert studios.pins(p).get("scene_b00000001") == FALL
    assert "scene_b00000001" in _ids(studios.of(p, FALL))
    assert json.loads(_studios_file(path).read_text())["cards"]["scene_b00000001"] == FALL


def test_files_named_in_any_studio_are_found(tmp_path):
    path = _copy(tmp_path, "hybrid_studio")
    p = _load(path)
    studios.give_own(p, FALL)
    own_card = studios.of(p, FALL).get_scene("scene_b00000003")
    named = own_card.clips[0].file_path
    assert studios.still_used_anywhere(named, p, by_name=False)
    assert not studios.still_used_anywhere(named, p, by_name=False, skip=own_card)
    assert studios.used_elsewhere(named, p, studios.of(p, None), by_name=False)
    assert not studios.still_used_anywhere(str(tmp_path / "nowhere.mp4"), p, by_name=False)
    assert studios.still_used_anywhere("x.mp4", WriterProject(name="Empty"))   # cannot tell: kept


def test_the_remembered_part_is_kept_when_it_is_another_subprojects(tmp_path):
    path = _copy(tmp_path, "hybrid_studio")
    p = _load(path)
    assert studios.part_elsewhere(p, "f1")             # The Fall's, with the main open
    assert not studios.part_elsewhere(p, "c1")
    assert not studios.part_elsewhere(p, "gone")
    p.activate_subproject(FALL)
    assert not studios.part_elsewhere(p, "f1") and studios.part_elsewhere(p, "c1")
    assert studios.scope_of_part(p, "e1") == TALK and studios.scope_of_part(p, "c2") == "main"
