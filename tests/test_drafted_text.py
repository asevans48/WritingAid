"""A.16 (4 Dec): which text a model wrote, so the voice is measured only
from the writer's own words, and a warning when those are too few.

On A.12's made-up project, no model.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402

from src.data import drafted_text as dt  # noqa: E402


def _ch(p, n):
    return p.manuscript.chapters[n - 1]


def test_a_project_that_never_drafted_has_no_file_and_all_its_words(tmp_path):
    p = dp.build(tmp_path)
    own = dt.own_words(p)
    assert not dt.path_for(p).exists()
    assert len(own.chapters) == 6 and own.drafted_words == 0
    total = sum(dt._count(c.content) for c in p.manuscript.chapters)
    assert own.words == total


def test_a_drafted_paragraph_is_left_out(tmp_path):
    p = dp.build(tmp_path)
    ch = _ch(p, 6)
    drafted = ("The brig lay off the point with her sails loosed, and the boat came for us "
               "across the grey water while the gulls cried over the ebb.")
    ch.content = ch.content + "\n\n" + drafted
    assert dt.record(p, ch.id, drafted, model="gemma", how="writer:full_text:append")
    own = dt.own_words(p, [ch])
    assert drafted not in own.text and own.drafted_words == dt._count(drafted)
    assert own.drafted_chapters == [ch.id]
    saved = json.loads(dt.path_for(p).read_text())
    assert saved["landings"][0]["model"] == "gemma"
    assert saved["landings"][0]["paragraphs"] == [drafted]


def test_lightly_corrected_stays_out_and_rewritten_comes_back(tmp_path):
    p = dp.build(tmp_path)
    ch = _ch(p, 6)
    drafted = ("The brig lay off the point with her sails loosed, and the boat came for us "
               "across the grey water while the gulls cried over the ebb.")
    dt.record(p, ch.id, drafted)
    base = ch.content
    ch.content = base + "\n\n" + drafted.replace("grey", "gray").replace("cried", "wheeled")
    assert dt.own_words(p, [ch]).drafted_words > 0                    # lightly corrected
    mine = ("Out on the firth a ship rode at anchor, canvas half hung; a skiff pulled "
            "toward us, oars dipping, and I watched it come with a sick heart.")
    ch.content = base + "\n\n" + mine
    own = dt.own_words(p, [ch])
    assert own.drafted_words == 0 and mine in own.text                # rewritten past the line


def test_a_chapter_marked_not_the_writers_is_left_out_and_can_be_given_back(tmp_path):
    p = dp.build(tmp_path)
    assert dt.mark_not_mine(p, "ch3")
    own = dt.own_words(p)
    assert "ch3" not in own.chapters and own.not_mine == ["ch3"]
    assert dt.mark_not_mine(p, "ch3", False)
    assert "ch3" in dt.own_words(p).chapters


def test_the_drafted_fault_leaves_chapters_5_and_6_out(tmp_path):
    p = dp.build(tmp_path, drafted_5_6=True)
    own = dt.own_words(p)
    assert own.chapters == ["ch1", "ch2", "ch3", "ch4"]
    assert own.drafted_chapters == ["ch5", "ch6"]


def test_the_three_states_say_their_counts(tmp_path, monkeypatch):
    p = dp.build(tmp_path, drafted_5_6=True)
    r = dt.voice_ready(p)
    own = r.own
    assert f"{own.words:,} of your own words in 4 chapters" in r.words
    assert "chapters 5 and 6 were written by a model or marked not yours" in r.words
    monkeypatch.setattr(dt, "ENOUGH_FROM", own.words + 1)
    monkeypatch.setattr(dt, "THIN_BELOW", own.words - 1)
    thin = dt.voice_ready(p)
    assert thin.state == dt.THIN and "rough match" in thin.words
    monkeypatch.setattr(dt, "THIN_BELOW", own.words + 1)
    low = dt.voice_ready(p)
    assert low.state == dt.NOT_ENOUGH and "paste a sample" in low.words
    monkeypatch.setattr(dt, "ENOUGH_FROM", 10)
    assert dt.voice_ready(p).state == dt.ENOUGH


def test_few_own_words_is_not_enough(tmp_path):
    p = dp.build(tmp_path, few_own_words=True)
    r = dt.voice_ready(p)
    assert r.state == dt.NOT_ENOUGH and "in 6 chapters" in r.words


def test_an_unreadable_record_is_set_aside_and_said(tmp_path):
    from src.data import safe_store
    told = []
    safe_store.set_notifier(told.append)
    try:
        p = dp.build(tmp_path)
        dt.path_for(p).write_text("{not json", encoding="utf-8")
        own = dt.own_words(p)
        assert own.unreadable
        assert list(tmp_path.rglob("*.drafted.json.unreadable-*"))
        assert told and "could not be read" in told[0]
        assert "could not be read" in dt.voice_ready(p, own).words
    finally:
        safe_store.set_notifier(None)


def test_the_project_file_is_not_touched(tmp_path):
    p = dp.build(tmp_path)
    proj = Path(p.project_path)
    before = proj.read_bytes()
    dt.record(p, "ch6", "A drafted line that the model wrote for the test here.")
    dt.mark_not_mine(p, "ch2")
    assert proj.read_bytes() == before


def test_the_window_records_what_it_inserts():
    from types import SimpleNamespace as NS
    from src.ui.main_window import MainWindow
    calls = []
    import src.data.drafted_text as mod
    real = mod.record
    mod.record = lambda project, cid, prose, **kw: calls.append((cid, prose, kw))
    try:
        stand = NS(current_project=object(), _writer_insertions={},
                   _MAX_INSERTIONS_PER_CHAPTER=20, _chat_worker=NS(model_name="gemma-4"))
        MainWindow._record_writer_insertion(stand, "c1", 0, 10, "Some prose.", "go",
                                            "writer:full_text:append")
    finally:
        mod.record = real
    assert calls == [("c1", "Some prose.", {"model": "gemma-4", "how": "writer:full_text:append"})]
    assert stand._writer_insertions["c1"][0]["prose"] == "Some prose."
