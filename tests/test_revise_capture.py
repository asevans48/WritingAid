"""A.36 (4 Dec): a revision kept as training data. No model is run."""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402

from src.ai import (revise_capture as cap, revise_changes as rc, revise_engine as re_,  # noqa: E402
                    revise_session as rs)
from src.data.rephrase_database import RephraseDatabase  # noqa: E402

FIXES = [("though I was but a lad of fourteen myself", "though I was but a lad myself"),
         ("and suddenly a wave of dread washed over me", "and the reasoning came"),
         ("It was a cabin-boy from a ship, Ransome by name",
          "It was a cabin-boy from a ship, one Ransome")]


def _setup(tmp_path, **faults):
    p = dp.build(tmp_path, faulted=True, **faults)
    ch = p.manuscript.chapters[4]
    old = ch.content
    new = old
    done = []
    for i, (q, r) in enumerate(FIXES):
        para = next((x for x in old.split("\n\n") if q in x))
        s = old.index(para)
        req = f"REVISE {i}: {para[:60]} Check the Harbour records."
        chosen = re_.Version(para.replace(q, r), request=req)
        other = re_.Version(para.replace(q, r + " indeed"), request=req)
        failed = re_.Version(para.replace(q, "Suddenly"), [re_.Finding("rewrite", "bad")],
                             request=req)
        done.append(re_.Done(re_.Passage(s, s + len(para), [], para), para.replace(q, r), False,
                             versions=[chosen, other, failed], chosen=chosen))
        new = new.replace(q, r)
    rep = re_.Report(old=old, text=new, done=done)
    store = rs.Sessions(p.project_path)
    sess = store.start(ch)
    sess.set_changes(rc.between(old, new))
    db = RephraseDatabase(tmp_path / "ratings.db")
    return p, ch, store, sess, rep, db


def _rows(db):
    with db._conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM rephrases ORDER BY id").fetchall()]


def _kv(db, row):
    return db._parse_notes_kv(row["notes"])


def test_nothing_is_kept_with_collection_off(tmp_path):
    p, ch, store, s, rep, db = _setup(tmp_path)
    assert not cap.enabled()
    assert cap.capture(p, ch, s, rep, db=db) == 0
    c = s.change_list()[0]
    rc.accept(c)
    assert cap.settle(p, s, c, db=db) == 0
    assert _rows(db) == []


def test_the_three_answers_make_three_kinds_of_row_and_none_is_rated(tmp_path):
    p, ch, store, s, rep, db = _setup(tmp_path)
    assert cap.capture(p, ch, s, rep, db=db, force=True) == 6      # not chosen + failed, ×3
    kinds = sorted(_kv(db, r)["kind"] for r in _rows(db))
    assert kinds == ["failed"] * 3 + ["not_chosen"] * 3
    a, b, c = s.change_list()
    rc.accept(a)
    cap.settle(p, s, a, db=db, force=True)
    b.state = "put_back"
    cap.settle(p, s, b, db=db, force=True)
    rc.rewritten(c, "It was a boy off a ship, Ransome by name")
    cap.settle(p, s, c, db=db, force=True)
    rows = [r for r in _rows(db) if _kv(db, r)["kind"] == "revision_change"]
    hows = {_kv(db, r)["how"]: r for r in rows}
    assert set(hows) == {"accepted", "put_back", "rewritten"}
    assert hows["accepted"]["accepted"] == 1
    assert hows["put_back"]["accepted"] == 0 and hows["rewritten"]["accepted"] == 0
    assert all(r["rating"] == "neutral" for r in _rows(db))
    assert all(r["source_type"] == "long_form" for r in rows)
    assert "long_form" not in RephraseDatabase.USER_VOICE_SOURCES


def test_a_rewrite_makes_one_draft_revision_row_updated_in_place(tmp_path):
    p, ch, store, s, rep, db = _setup(tmp_path)
    cap.capture(p, ch, s, rep, db=db, force=True)
    c = s.change_list()[2]
    rc.rewritten(c, "It was a boy off a ship")
    cap.settle(p, s, c, db=db, force=True)
    rc.rewritten(c, "It was a lad off a brig")
    cap.settle(p, s, c, db=db, force=True)
    revs = [r for r in _rows(db) if r["source_type"] == "draft_revision"]
    assert len(revs) == 1 and revs[0]["output_text"] == "It was a lad off a brig"
    assert "draft_revision" in RephraseDatabase.USER_VOICE_SOURCES
    assert len([r for r in _rows(db) if _kv(db, r).get("kind") == "revision_change"]) == 1


def test_an_answer_changed_replaces_its_row(tmp_path):
    p, ch, store, s, rep, db = _setup(tmp_path)
    cap.capture(p, ch, s, rep, db=db, force=True)
    c = s.change_list()[0]
    cap.settle(p, s, c, "put_back", db=db, force=True)
    cap.settle(p, s, c, "accepted", db=db, force=True)
    rows = [r for r in _rows(db) if _kv(db, r).get("kind") == "revision_change"]
    assert len(rows) == 1 and _kv(db, rows[0])["how"] == "accepted"


def test_a_private_term_is_redacted(tmp_path):
    p, ch, store, s, rep, db = _setup(tmp_path, private_term=True)
    cap.capture(p, ch, s, rep, db=db, force=True)
    c = s.change_list()[0]
    rc.rewritten(c, "though I was but a lad, as the Harbour records say")
    cap.settle(p, s, c, db=db, force=True)
    assert _rows(db)
    for r in _rows(db):
        assert "Harbour records" not in r["source_text"] + r["output_text"]


def test_a_project_that_keeps_its_ratings_is_not_learned_from_elsewhere(tmp_path):
    from src.ai import voice_examples
    from src.data import ratings_privacy
    p, ch, store, s, rep, db = _setup(tmp_path)
    cap.capture(p, ch, s, rep, db=db, force=True)
    row = _rows(db)[0]
    assert voice_examples.lent_filter("/elsewhere/Other.writerproj")(row)
    assert ratings_privacy.set_private(p.project_path, True)
    assert not voice_examples.lent_filter("/elsewhere/Other.writerproj")(row)


def test_put_back_and_rewritten_feed_the_habits_once(tmp_path):
    from src.ai import draft_habits
    p, ch, store, s, rep, db = _setup(tmp_path)
    before = len((draft_habits._data(p) or {}).get("changes", []))
    a, b, c = s.change_list()
    rc.accept(a)
    cap.settle(p, s, a, db=db)                                       # accepted: not a habit
    b.state = "put_back"
    cap.settle(p, s, b, db=db)
    cap.settle(p, s, b, db=db)                                       # the same answer again
    after = len((draft_habits._data(p) or {}).get("changes", []))
    assert after == before + 1


def test_the_session_keeps_the_capture_and_an_old_file_still_reads(tmp_path):
    p, ch, store, s, rep, db = _setup(tmp_path)
    cap.capture(p, ch, s, rep, db=db, force=True)
    store.save()
    again = rs.Sessions(p.project_path)
    assert again.sessions[0].capture == s.capture
    old = rs.Session.from_dict({"chapter_id": "x", "stage": "notes"})
    assert old.capture == {}


def test_the_scripts_whole_path_runs_with_the_fake(tmp_path):
    root = Path(__file__).resolve().parents[1]
    out = tmp_path / "path.json"
    r = subprocess.run([sys.executable, str(root / "scripts" / "measure_revise.py"), "--fake",
                        "--path", "--out", str(out)], cwd=root, capture_output=True, text=True,
                       timeout=600)
    assert r.returncode == 0, r.stderr[-2000:]
    import json
    data = json.loads(out.read_text())
    assert data["path"]["found"]["planted_found"] == 8
    assert data["path"]["changed"] >= 1


def test_the_scripts_passage_sizes_run_with_the_fake(tmp_path):
    root = Path(__file__).resolve().parents[1]
    out = tmp_path / "sizes.json"
    r = subprocess.run([sys.executable, str(root / "scripts" / "measure_revise.py"), "--fake",
                        "--kinds", "fact,tense", "--sizes", "150,450", "--no-whole",
                        "--out", str(out)], cwd=root, capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-2000:]
    import json
    data = json.loads(out.read_text())
    assert [t["size"] for t in data["table"]] == [150, 450]
