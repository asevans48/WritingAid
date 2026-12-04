"""A.26 (4 Dec): drafts kept as training data. No model is run."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402

from src.ai import draft_capture as dc  # noqa: E402
from src.ai import draft_engine as de  # noqa: E402
from src.ai import draft_session as ds  # noqa: E402
from src.data.rephrase_database import RephraseDatabase  # noqa: E402

REQ = "THE BEAT: He wakes bound in the hold. Check the Harbour records for the brig."
KEPT = ("David woke in the dark of the hold with his hands bound and his head aching.\n\n"
        "The ship rolled under him and he knew at last that he was at sea.")
OTHER = "He woke. It was dark. He was at sea, and the Harbour records said so."
FAILED = "Suddenly a wave of dread washed over him and then"


def _setup(tmp_path, **faults):
    p = dp.build(tmp_path, **faults)
    ch = p.manuscript.chapters[6]
    store = ds.Sessions(p.project_path)
    s = store.start(p, ch)
    s.drafts = [{"beat": 0, "accepted": KEPT, "how": "edited", "requests": [REQ, REQ]}]
    v1 = de.Version(KEPT, [], 0.42, request=REQ, failed=[FAILED])
    v2 = de.Version(OTHER, [], 1.3, request=REQ)
    rep = de.Report(beats=1, done=[de.Done(0, "He wakes", KEPT, "edited", [v1, v2], [])])
    db = RephraseDatabase(tmp_path / "ratings.db")
    return p, ch, store, s, rep, db


def _rows(db):
    with db._conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM rephrases ORDER BY id").fetchall()]


def test_nothing_is_kept_with_collection_off(tmp_path):
    p, ch, store, s, rep, db = _setup(tmp_path)
    assert not dc.enabled()
    assert dc.capture(p, ch, s, rep, db=db) == 0 and _rows(db) == []
    assert dc.pick_up(p, db=db) == 0


def test_the_rows_kept_and_nothing_rated(tmp_path):
    p, ch, store, s, rep, db = _setup(tmp_path)
    assert dc.capture(p, ch, s, rep, db=db, force=True) == 3
    rows = _rows(db)
    kinds = [db._parse_notes_kv(r["notes"])["kind"] for r in rows]
    assert sorted(kinds) == ["accepted", "failed", "not_chosen"]
    assert all(r["rating"] == "neutral" for r in rows)
    assert {k: r["accepted"] for k, r in zip(kinds, rows)} == {"accepted": 1, "not_chosen": 0,
                                                                "failed": 0}
    assert all(r["source_type"] == "long_form" for r in rows)
    kv = db._parse_notes_kv(rows[0]["notes"])
    assert kv["how"] == "edited" and kv["distance"] == "0.420" and kv["beat"] == "1"
    assert "long_form" not in RephraseDatabase.USER_VOICE_SOURCES


def test_a_private_term_is_redacted(tmp_path):
    p, ch, store, s, rep, db = _setup(tmp_path, private_term=True)
    dc.capture(p, ch, s, rep, db=db, force=True)
    for r in _rows(db):
        assert "Harbour records" not in r["source_text"] + r["output_text"]


def test_a_failed_try_and_the_kept_beat_are_a_pair(tmp_path):
    p, ch, store, s, rep, db = _setup(tmp_path)
    dc.capture(p, ch, s, rep, db=db, force=True)
    assert db.dpo_pairs() == []                          # nothing rated for the writer
    assert dc.rate(s, "Good", db=db) == 1
    pairs = db.dpo_pairs()
    assert len(pairs) == 1 and pairs[0]["matched"] == "failed_check"
    assert pairs[0]["chosen"]["output_text"] == KEPT and pairs[0]["rejected"]["output_text"] == FAILED


def test_an_edited_beat_makes_one_revision_row_updated_on_save(tmp_path):
    p, ch, store, s, rep, db = _setup(tmp_path)
    dc.capture(p, ch, s, rep, db=db, force=True)
    store.save()
    ch.content = KEPT
    assert dc.pick_up(p, db=db, force=True) == 0           # unchanged: nothing
    ch.content = KEPT.replace("aching", "ringing like a bell")
    assert dc.pick_up(p, db=db, force=True) == 1
    revs = [r for r in _rows(db) if r["source_type"] == "draft_revision"]
    assert len(revs) == 1 and "ringing like a bell" in revs[0]["output_text"]
    assert revs[0]["source_text"] == REQ
    ch.content = ch.content.replace("knew at last", "understood")
    assert dc.pick_up(p, db=db, force=True) == 1
    revs = [r for r in _rows(db) if r["source_type"] == "draft_revision"]
    assert len(revs) == 1 and "understood" in revs[0]["output_text"]
    assert "draft_revision" in RephraseDatabase.USER_VOICE_SOURCES


def test_a_deleted_beat_is_marked_rejected(tmp_path):
    p, ch, store, s, rep, db = _setup(tmp_path)
    dc.capture(p, ch, s, rep, db=db, force=True)
    store.save()
    ch.content = "Something else entirely, written by the writer from the first word."
    assert dc.pick_up(p, db=db, force=True) == 1
    first = _rows(db)[0]
    assert first["accepted"] == 0 and "deleted=1" in first["notes"]


def test_a_project_that_keeps_its_ratings_is_not_learned_from_elsewhere(tmp_path):
    from src.ai import voice_examples
    from src.data import ratings_privacy
    p, ch, store, s, rep, db = _setup(tmp_path)
    dc.capture(p, ch, s, rep, db=db, force=True)
    row = _rows(db)[0]
    assert voice_examples.lent_filter("/elsewhere/Other.writerproj")(row)
    assert ratings_privacy.set_private(p.project_path, True)
    assert not voice_examples.lent_filter("/elsewhere/Other.writerproj")(row)
    assert voice_examples.lent_filter(p.project_path)(row)


def test_the_export_filters(tmp_path):
    p, ch, store, s, rep, db = _setup(tmp_path)
    dc.capture(p, ch, s, rep, db=db, force=True)
    store.save()
    ch.content = KEPT.replace("aching", "ringing like a bell")
    dc.pick_up(p, db=db, force=True)
    db.log("plain source", "plain output", source_type="rephrase")
    out = tmp_path / "x.jsonl"

    def outputs(**kw):
        db.export_jsonl(out, only_accepted=True, **kw)
        return [json.dumps(json.loads(l)) for l in out.read_text().splitlines()]
    everything = outputs()
    revised = outputs(only_revised=True)
    assert len(revised) == len(everything) - 1             # the accepted model row is out
    assert any("ringing like a bell" in x for x in revised)
    assert not any("hands bound and his head aching" in x for x in revised)
    near = outputs(max_voice_distance=0.3)
    assert not any("hands bound and his head aching" in x for x in near)
    assert any("hands bound and his head aching" in x for x in outputs(max_voice_distance=0.5))


def test_what_have_you_kept(tmp_path):
    p, ch, store, s, rep, db = _setup(tmp_path)
    assert "kept nothing" in dc.counts_words(p, db)
    dc.capture(p, ch, s, rep, db=db, force=True)
    words = dc.counts_words(p, db)
    assert "1 beat as accepted" in words and "1 try the checks rejected" in words
