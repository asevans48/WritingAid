"""B.5: a video series from the cards, how it is made (subproject_studios.md,
*A video series from today's Studio*): ``candidates``, ``plan``, ``make``
and ``undo`` in ``src/data/studio_series.py``. No Qt, no model, no ffmpeg.
On copies of B.1's from-before projects."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_b"
sys.path.insert(0, str(ROOT / "scripts"))

from src.data import adapted_from, safe_store, studio_series as ss, studio_sources  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models import subproject_studios as sps  # noqa: E402
from src.models.project import WriterProject  # noqa: E402
from src.video_studio import chapter_video  # noqa: E402
from src.video_studio.models import Scene  # noqa: E402

FALL, RETURN, TALK = "c813eea4", "8f435532", "de8f27d6"


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    yield
    safe_store._reset_for_tests()


def _copy(tmp_path, name):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _load(path):
    return WriterProject.load_project(str(path))


def _side(path, kind):
    return Path(path).with_name(Path(path).stem + f".{kind}.json")


def _unstamped(path):
    data = re.sub(rb',\n  "updated_at": "[^"]*"\n}\s*$', b"\n}", Path(path).read_bytes())
    data = re.sub(rb'\n  "project_path": "[^"]*",', b"", data)
    return re.sub(rb'"last_updated": "[^"]*"', b'"last_updated": ""', data)


def _tree(folder):
    """Every file under a folder: name → its bytes' hash."""
    folder = Path(folder)
    return {str(f.relative_to(folder)): hashlib.sha1(f.read_bytes()).hexdigest()
            for f in sorted(folder.rglob("*")) if f.is_file()}


def _dump(p):
    return p.model_dump(mode="json")


def _cards(p):
    return {c.id: c for c in sps.all_cards(p)}


def _saved_once(tmp_path, name):
    """A copy, opened and saved once (the first save of a from-before
    project may write its word counts), and opened again."""
    path = _copy(tmp_path, name)
    p = _load(path)
    p.save_project(str(path))
    return path, _load(path)


# ── What could move ────────────────────────────────────────────────────

def test_candidates_on_the_full_novel(tmp_path):
    p = _load(_copy(tmp_path, "novel_studio"))
    c = ss.candidates(p)
    assert [s.scope for s in c.scopes] == [None]
    assert [(x.chapter_id, x.title, x.cards, x.decks) for x in c.parts()] == [
        ("c1", "The Pier", ["scene_a00000001", "scene_a00000002"], ["deck_c1"]),
        ("c2", "Low Water", ["scene_a00000003"], ["slides_c2"]),
        ("c3", "Ash Road", ["scene_a00000005"], []),
    ]
    assert c.loose == ["scene_a00000004"]
    assert [(x.card_id, x.reason, x.chapter_id) for x in c.not_offered] == \
        [("scene_f0ecade49a", ss.PART_VIDEO, "c2")]               # the chapter video, apart
    assert ss.anything(p) is True


def test_candidates_on_the_hybrid_by_subproject_with_the_episodes_video_apart(tmp_path):
    p = _load(_copy(tmp_path, "hybrid_studio"))
    c = ss.candidates(p)
    assert [(s.scope, s.name) for s in c.scopes] == [
        (None, "Night Shift"), (FALL, "The Fall"), (RETURN, "The Return"), (TALK, "Harbour Talk")]
    assert [(x.chapter_id, x.cards, x.decks) for x in c.parts()] == [
        ("c1", ["scene_b00000001"], []), ("f1", ["scene_b00000002"], ["deck_f1"]),
        ("f2", ["scene_b00000003"], []), ("r1", ["scene_b00000004"], []),
        ("e1", ["scene_b00000005"], [])]
    assert c.loose == ["scene_b00000006"]
    assert [(x.card_id, x.reason) for x in c.not_offered] == [("scene_1b4047e6f1", ss.PART_VIDEO)]


def test_the_empty_novel_has_nothing_to_offer(tmp_path):
    p = _load(_copy(tmp_path, "novel_no_studio"))
    assert ss.anything(p) is False
    assert ss.candidates(p).cards() == []


def test_cards_of_a_subproject_that_is_already_a_video_series_are_not_offered(tmp_path):
    path = _copy(tmp_path, "hybrid_studio")
    p = _load(path)
    assert pk.set_manuscript_kind(p, TALK, ss.SERIES_KIND)
    c = ss.candidates(p)
    assert TALK not in [s.scope for s in c.scopes]
    assert ("scene_b00000005", ss.IN_SERIES) in [(x.card_id, x.reason) for x in c.not_offered]


def test_reading_follows_the_sidebars_groups(tmp_path):
    from src.data import subproject_store as store
    p = _load(_copy(tmp_path, "hybrid_studio"))
    gid = store.new_group(p, "Season")
    assert store.put(p, FALL, gid) and store.put(p, TALK, gid)
    assert ss.sidebar_order(p) == [None, FALL, TALK, RETURN]
    assert [v.source_id for v in ss.plan(p).videos] == ["c1", "f1", "f2", "e1", "r1"]


# ── The plan ───────────────────────────────────────────────────────────

def test_a_plan_changes_nothing(tmp_path):
    path = _copy(tmp_path, "hybrid_studio")
    p = _load(path)
    before, files = _dump(p), _tree(path.parent)
    pl = ss.plan(p, None, "Shorts")
    assert _dump(p) == before and _tree(path.parent) == files
    assert pl.name == "Shorts"
    assert [(v.title, v.source_id) for v in pl.videos] == [
        ("Cold Case", "c1"), ("Low Tide (The Fall)", "f1"), ("The Call", "f2"),
        ("Low Tide (The Return)", "r1"), ("Low Tide (Harbour Talk)", "e1")]   # a title twice: named
    assert pl.loose == ["scene_b00000006"] and pl.lines_lost == []
    assert ss.plan(p, None, "").name == "Video series 1"          # offered as J.2 offers one


def test_a_plan_says_which_lines_will_no_longer_be_drawn(tmp_path):
    p = _load(_copy(tmp_path, "novel_studio"))
    pl = ss.plan(p, ["c1"], "S")
    assert [v.source_id for v in pl.videos] == ["c1"] and pl.loose == []
    hops = {h.id: (h.from_scene_id, h.to_scene_id) for h in p.video_studio.hops}
    assert sorted(hops[h] for h in pl.lines_lost) == [
        ("scene_a00000002", "scene_a00000003"), ("scene_a00000004", "scene_a00000001")]


# ── The making ─────────────────────────────────────────────────────────

def test_make_a_series_of_the_ticked_parts(tmp_path):
    path = _copy(tmp_path, "novel_studio")
    p = _load(path)
    open_before = p.active_subproject_id
    texts = {ch.id: ch.content for ch in p.manuscript.chapters}
    pl = ss.plan(p, ["c1", "c2", ss.LOOSE], "Harbour Shorts")
    r = ss.make(p, pl)
    sp = p.get_subproject(r.sid)
    assert sp is not None and sp.name == "Harbour Shorts"
    assert pk.kind_of(p, r.sid) == ss.SERIES_KIND
    assert sps.state(p, r.sid) == sps.OWN
    assert p.active_subproject_id == open_before                    # the open one unchanged
    vids = [ch.id for ch in sp.manuscript.chapters]
    assert [ch.title for ch in sp.manuscript.chapters] == ["The Pier", "Low Water"]
    assert all(not ch.content for ch in sp.manuscript.chapters)    # no text
    assert [l.source for v in vids for l in adapted_from.sources(p, v)] == ["c1", "c2"]
    assert r.unlinked == []
    own = sps.of(p, r.sid)
    assert sorted(c.id for c in own.scenes) == [
        "scene_a00000001", "scene_a00000002", "scene_a00000003", "scene_a00000004"]
    cards = _cards(p)
    assert cards["scene_a00000001"].chapter_id == vids[0]
    assert cards["scene_a00000003"].chapter_id == vids[1]
    assert cards["scene_a00000004"].chapter_id is None             # loose: placed by name
    assert [d.id for d in own.chapter_decks] == ["deck_c1"] and own.chapter_decks[0].chapter_id == vids[0]
    assert [d.id for d in own.slide_decks] == ["slides_c2"] and own.slide_decks[0].chapter_id == vids[1]
    shared = sps.of(p, None)
    assert [c.id for c in shared.scenes] == ["scene_a00000005", "scene_f0ecade49a"]   # unticked, the video
    assert cards["scene_a00000005"].chapter_id == "c3"
    assert cards["scene_f0ecade49a"].chapter_id == "c2"            # the chapter video stays
    assert chapter_video.marks(p) == {"c2": 1}                     # and is still marked there
    assert shared.active_chapter_id == ""                          # it named c2, a ticked part
    assert own.style_preset == "noir"                              # the look from the shared one
    assert {ch.id: ch.content for ch in p.manuscript.chapters} == texts   # the parts untouched
    assert [ch.title for ch in p.manuscript.chapters] == ["The Pier", "Low Water", "Ash Road"]


def test_every_cards_dump_is_the_same_but_for_its_tie(tmp_path):
    p = _load(_copy(tmp_path, "novel_studio"))
    before = {cid: c.model_dump(mode="json") for cid, c in _cards(p).items()}
    ss.make(p, ss.plan(p, None, "S"))
    after = {cid: c.model_dump(mode="json") for cid, c in _cards(p).items()}
    assert after.keys() == before.keys()
    for cid in before:
        a = {k: v for k, v in after[cid].items() if k not in ("chapter_id", "chapter_number")}
        b = {k: v for k, v in before[cid].items() if k not in ("chapter_id", "chapter_number")}
        assert a == b, cid
    assert after["scene_f0ecade49a"] == before["scene_f0ecade49a"]


def test_the_studio_folder_is_untouched_by_a_make_and_a_save(tmp_path):
    path = _copy(tmp_path, "hybrid_studio")
    folder = path.parent / f"{path.stem}_video_studio"
    want = _tree(folder)
    p = _load(path)
    ss.make(p, ss.plan(p, None, "S"))
    p.save_project(str(path))
    assert _tree(folder) == want


def test_a_moved_card_reads_the_chapter_it_came_from(tmp_path):
    p = _load(_copy(tmp_path, "hybrid_studio"))
    r = ss.make(p, ss.plan(p, None, "S"))
    for cid, source in (("scene_b00000001", "c1"), ("scene_b00000003", "f2")):
        card = sps.find_card(p, cid)[1]
        assert studio_sources.text_for(p, card) == p.find_chapter(source).content
        assert p.find_chapter(source).content.strip()
        assert studio_sources.source_of(p, card)[1] == source
    assert sps.find_card(p, "scene_b00000003")[0] == r.sid


def test_a_card_with_a_note_keeps_it(tmp_path):
    p = _load(_copy(tmp_path, "hybrid_studio"))
    p.save_project(p.project_path)
    studio_sources.note(p, "scene_b00000001", FALL, "f2")
    r = ss.make(p, ss.plan(p, ["c1"], "S"))
    assert studio_sources.source_of(p, "scene_b00000001") == (FALL, "f2")
    assert "scene_b00000001" not in r.notes
    ss.undo(p, r)
    assert studio_sources.source_of(p, "scene_b00000001") == (FALL, "f2")


def test_a_line_between_a_card_that_moved_and_one_that_stayed(tmp_path):
    path, p = _saved_once(tmp_path, "novel_studio")
    hop = next(h for h in p.video_studio.hops
               if (h.from_scene_id, h.to_scene_id) == ("scene_a00000002", "scene_a00000003"))
    r = ss.make(p, ss.plan(p, ["c1"], "S"))
    assert hop.id in [h.id for h in p._loose_hops]
    for _scope, st in sps.every(p):
        assert hop.id not in [h.id for h in st.hops]               # drawn in neither
    p.save_project(str(path))
    assert hop.id in [h["id"] for h in json.loads(path.read_text())["video_studio"]["hops"]]
    ok, _msg = ss.undo(p, r)
    assert ok
    assert hop.id in [h.id for h in sps.of(p, None).hops] and p._loose_hops == []


def test_a_video_that_cannot_be_linked_is_still_made(tmp_path, monkeypatch):
    p = _load(_copy(tmp_path, "novel_studio"))
    real = adapted_from.can_link
    monkeypatch.setattr(adapted_from, "can_link",
                        lambda proj, a, s: False if s == "c2" else real(proj, a, s))
    r = ss.make(p, ss.plan(p, ["c1", "c2"], "S"))
    assert [s for _v, s in r.unlinked] == ["c2"] and [s for _v, s in r.linked] == ["c1"]
    assert len(p.get_subproject(r.sid).manuscript.chapters) == 2


@pytest.mark.parametrize("step", ["link", "part"])
def test_a_step_that_fails_leaves_the_project_as_it_was(tmp_path, monkeypatch, step):
    path, p = _saved_once(tmp_path, "hybrid_studio")
    before, files = _dump(p), _tree(path.parent)
    calls = []
    if step == "link":
        def broken(proj, v, s):
            calls.append(s)
            if len(calls) == 3:
                raise OSError("disk full")
            return adapted_from.link(proj, v, s)
        monkeypatch.setattr(ss, "_link", broken)
    else:
        real = ss._add_part

        def broken(ms, title):
            calls.append(title)
            if len(calls) == 2:
                raise OSError("no room")
            return real(ms, title)
        monkeypatch.setattr(ss, "_add_part", broken)
    with pytest.raises(ss.SeriesError):
        ss.make(p, ss.plan(p, None, "S"))
    assert _dump(p) == before
    assert _tree(path.parent) == files                     # kind.json, studios.json: as they were
    assert len(sps.every(p)) == 1
    p.save_project(str(path))
    assert _load(path).subprojects and len(_load(path).subprojects) == 3


def test_a_stale_plan_is_refused_and_changes_nothing(tmp_path):
    p = _load(_copy(tmp_path, "novel_studio"))
    pl = ss.plan(p, None, "S")
    sps.find_card(p, "scene_a00000001")[1].chapter_id = "c3"
    before = _dump(p)
    with pytest.raises(ss.SeriesError):
        ss.make(p, pl)
    assert _dump(p) == before


def test_an_unsaved_project_is_refused(tmp_path):
    p = _load(_copy(tmp_path, "novel_studio"))
    pl = ss.plan(p, None, "S")
    p.project_path = ""
    with pytest.raises(ss.SeriesError):
        ss.make(p, pl)


# ── Undo ───────────────────────────────────────────────────────────────

def test_undo_puts_everything_back(tmp_path):
    path, p = _saved_once(tmp_path, "novel_studio")
    want, files = _unstamped(path), _tree(path.parent)
    before = _dump(p)
    r = ss.make(p, ss.plan(p, None, "S"))
    ok, msg = ss.undo(p, r)
    assert ok and msg == "The video series “S” was taken away again."
    assert _dump(p) == before
    assert _tree(path.parent) == files                     # kind.json as it was; no studios.json
    p.save_project(str(path))
    assert _unstamped(path) == want
    assert not _side(path, "studios").exists()
    assert "adapted_from" not in json.loads(_side(path, "kind").read_text())
    assert ss.undo(p, r) == (False, "")                    # once


def test_undo_after_a_save_takes_the_saved_series_away_too(tmp_path):
    path, p = _saved_once(tmp_path, "hybrid_studio")
    want, kind_before = _unstamped(path), _side(path, "kind").read_bytes()
    plots_before = _side(path, "plots").read_bytes()
    before = _dump(p)
    r = ss.make(p, ss.plan(p, None, "S"))
    p.save_project(str(path))
    assert (path.parent / "subprojects" / r.sid).is_dir()
    assert r.sid in json.loads(_side(path, "plots").read_text())["plots"]
    ok, _msg = ss.undo(p, r)
    assert ok
    now = _dump(p)                         # (a save reads the drafts' text into memory)
    assert now["video_studio"] == before["video_studio"]
    assert [sp["id"] for sp in now["subprojects"]] == [sp["id"] for sp in before["subprojects"]]
    assert not (path.parent / "subprojects" / r.sid).exists()   # no orphan for the next open
    p.save_project(str(path))
    assert _unstamped(path) == want
    assert _side(path, "kind").read_bytes() == kind_before
    assert _side(path, "plots").read_bytes() == plots_before
    assert not _side(path, "studios").exists()
    again = _load(path)
    assert [sp.id for sp in again.subprojects] == [FALL, RETURN, TALK]


def test_undo_is_refused_once_a_video_has_a_script(tmp_path):
    path, p = _saved_once(tmp_path, "novel_studio")
    r = ss.make(p, ss.plan(p, None, "S"))
    sp = p.get_subproject(r.sid)
    sp.manuscript.chapters[1].content = "INT. PIER - NIGHT"
    before, files = _dump(p), _tree(path.parent)
    ok, msg = ss.undo(p, r)
    assert not ok and msg == "The video series “S” was kept: “Low Water” has a script now."
    assert _dump(p) == before and _tree(path.parent) == files


def test_undo_is_refused_while_the_series_is_open(tmp_path):
    p = _load(_copy(tmp_path, "novel_studio"))
    r = ss.make(p, ss.plan(p, None, "S"))
    p.activate_subproject(r.sid)
    ok, msg = ss.undo(p, r)
    assert not ok and "open another subproject first" in msg
    p.activate_subproject(None)
    assert ss.undo(p, r)[0]


def test_a_card_added_to_the_series_before_the_undo_is_kept(tmp_path):
    p = _load(_copy(tmp_path, "novel_studio"))
    r = ss.make(p, ss.plan(p, None, "S"))
    sps.of(p, r.sid).add_scene(Scene(id="scene_new", name="New"))
    assert ss.undo(p, r)[0]
    assert sps.find_card(p, "scene_new")[0] == "main"


# ── Saved, reopened, and in the older code ────────────────────────────

def test_save_and_reopen_keeps_everything_as_made(tmp_path):
    path = _copy(tmp_path, "hybrid_studio")
    p = _load(path)
    r = ss.make(p, ss.plan(p, None, "Shorts"))
    held = {sid: sorted(c.id for c in st.scenes) for sid, st in sps.every(p)}
    ties = {c.id: c.chapter_id for c in sps.all_cards(p)}
    p.save_project(str(path))
    q = _load(path)
    assert {sid: sorted(c.id for c in st.scenes) for sid, st in sps.every(q)} == held
    assert {c.id: c.chapter_id for c in sps.all_cards(q)} == ties
    assert pk.kind_of(q, r.sid) == ss.SERIES_KIND
    sp = q.get_subproject(r.sid)
    assert [ch.title for ch in sp.manuscript.chapters] == [t for _v, _s, t in r.videos]
    assert all(not (ch.content or "").strip() for ch in sp.manuscript.chapters)
    card = sps.find_card(q, "scene_b00000002")[1]
    assert studio_sources.text_for(q, card) == q.find_chapter("f1").content
    assert q.find_chapter("f1").content.strip()


def test_the_older_code_opens_it_with_every_card_tied_to_the_new_parts(tmp_path):
    made = json.loads((BEFORE / "made.json").read_text())
    old = tmp_path / "old"
    old.mkdir()
    try:
        archive = subprocess.run(["git", "-C", str(ROOT), "archive", made["commit"], "src"],
                                 capture_output=True, check=True).stdout
    except Exception as e:                      # no git here: nothing to compare with
        pytest.skip(f"git archive not available: {e}")
    subprocess.run(["tar", "-x", "-C", str(old)], input=archive, check=True)
    path = _copy(tmp_path, "novel_studio")
    p = _load(path)
    r = ss.make(p, ss.plan(p, None, "S"))
    p.save_project(str(path))
    code = ("import sys, json; sys.path.insert(0, sys.argv[1]);"
            "from src.models.project import WriterProject;"
            "p = WriterProject.load_project(sys.argv[2]);"
            "print(json.dumps({s.id: s.chapter_id for s in p.video_studio.scenes}))")
    out = subprocess.run([sys.executable, "-c", code, str(old), str(path)],
                         capture_output=True, text=True, cwd=str(old))
    assert out.returncode == 0, out.stderr[-2000:]
    seen = json.loads(out.stdout.strip().splitlines()[-1])
    vids = {src: vid for vid, src, _t in r.videos}
    assert seen == {"scene_a00000001": vids["c1"], "scene_a00000002": vids["c1"],
                    "scene_a00000003": vids["c2"], "scene_a00000004": None,
                    "scene_a00000005": vids["c3"], "scene_f0ecade49a": "c2"}


# ── Twice, and the safety check ───────────────────────────────────────

def test_a_second_series_offers_only_cards_that_appeared_since(tmp_path):
    p = _load(_copy(tmp_path, "novel_studio"))
    r = ss.make(p, ss.plan(p, None, "S"))
    moved = set(r.loose) | {oid for kind, oid, *_ in r.ties if kind == "scenes"}
    assert not set(ss.candidates(p).cards()) & moved
    assert ss.anything(p) is False
    sps.of(p, None).add_scene(Scene(id="scene_later", name="Later", chapter_id="c3"))
    c = ss.candidates(p)
    assert c.cards() == ["scene_later"]
    r2 = ss.make(p, ss.plan(p, None, "S2"))
    assert r2.sid != r.sid and sps.find_card(p, "scene_later")[0] == r2.sid
    # a card tied to a Video of a series is never offered
    sps.of(p, None).add_scene(Scene(id="scene_tied", chapter_id=r.videos[0][0]))
    sps.resplit(p)
    assert "scene_tied" not in ss.candidates(p).cards()


def test_the_safety_check_passes_after_a_make_and_after_its_undo(tmp_path, capsys):
    import check_project_safety as safety
    path, p = _saved_once(tmp_path, "hybrid_studio")
    r = ss.make(p, ss.plan(p, None, "S"))
    p.save_project(str(path))
    assert safety.check(path) is True
    reopened = _load(path)
    assert sps.state(reopened, r.sid) == sps.OWN and ss.anything(reopened) is False
    # the Undo in the same session
    path2, q = _saved_once(tmp_path / "second", "hybrid_studio")
    r2 = ss.make(q, ss.plan(q, None, "S"))
    q.save_project(str(path2))
    assert ss.undo(q, r2)[0]
    q.save_project(str(path2))
    capsys.readouterr()
    assert safety.check(path2) is True


def test_a_novel_from_before_is_unchanged_by_looking(tmp_path):
    path = _copy(tmp_path, "novel_studio")
    files = _tree(path.parent)
    p = _load(path)
    ss.candidates(p), ss.anything(p), ss.plan(p)
    assert _tree(path.parent) == files
