"""A.14: what must be fixed before a chapter is drafted (4 Dec).

On A.12's made-up project, no model, and no book check is ever run here.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402


def _blocks(p, **kw):
    from src.ai import draft_blocks
    return draft_blocks.blocks(p, p.manuscript.chapters[6], **kw)


def _kinds(p):
    return [b.kind for b in _blocks(p)]


def test_a_clean_project_has_only_the_never_checked_note(tmp_path):
    p = dp.build(tmp_path)
    found = _blocks(p)
    assert [b.kind for b in found] == ["never_checked"]
    assert found[0].weight == "note"


def test_a_person_in_the_plan_who_died_earlier_stops_it(tmp_path):
    from src.ai import draft_blocks
    p = dp.build(tmp_path, dead_in_plan=True)
    found = _blocks(p)
    dead = [b for b in found if b.kind == "dead_in_plan"]
    assert dead and dead[0].weight == "stop" and dead[0].chapter_id == "ch5"
    assert "buried her" in dead[0].quote and "Jennet Clouston" in dead[0].words
    assert found[0] is dead[0] and draft_blocks.stops(found)


def test_an_unknown_place_and_a_repeated_beat_are_notes(tmp_path):
    p = dp.build(tmp_path, unknown_place=True, repeated_beat=True)
    found = {b.kind: b for b in _blocks(p)}
    assert found["unknown_place"].weight == "note"
    assert found["repeated_beat"].chapter_id == "ch6"


def test_a_pov_not_among_the_people_is_a_note(tmp_path):
    p = dp.build(tmp_path)
    p.manuscript.chapters[6].planning.characters_featured = ["Mr. Riach"]
    assert "pov_absent" in _kinds(p)


def test_time_running_backwards(tmp_path):
    p = dp.build(tmp_path)
    p.manuscript.chapters[5].planning.timeline_position = "June 1751"
    p.manuscript.chapters[6].planning.timeline_position = "May 1750"
    assert "time_backwards" in _kinds(p)


def test_the_stored_book_check_before_this_chapter_is_read_and_a_dismissed_one_is_not(tmp_path):
    p = dp.build(tmp_path, stored_check=True)
    found = _blocks(p)
    model = [b for b in found if b.source == "model"]
    assert [b.chapter_id for b in model] == ["ch3"]                     # ch2's was dismissed
    assert model[0].weight == "stop" and "seventeen" in model[0].words
    assert "the model's reading" in model[0].words
    changed = [b for b in found if b.kind == "changed_since_check"]
    assert changed and "4 has not been checked since" in changed[0].words
    assert not [b for b in found if b.kind == "never_checked"]


def test_findings_in_later_chapters_are_not_read(tmp_path):
    from src.ai import draft_blocks
    p = dp.build(tmp_path, stored_check=True)
    found = draft_blocks.blocks(p, p.manuscript.chapters[2])            # chapter 3
    assert not [b for b in found if b.source == "model"]


def test_not_a_problem_dismisses_as_the_book_check_does(tmp_path):
    from src.ai import draft_blocks
    from src.data import readiness_state as rs
    p = dp.build(tmp_path, stored_check=True)
    b = next(b for b in _blocks(p) if b.source == "model")
    assert draft_blocks.dismiss(p, b)
    assert b.key in rs.dismissed_keys(p)
    assert not [x for x in _blocks(p) if x.source == "model"]


def test_passed_keys_are_left_out(tmp_path):
    p = dp.build(tmp_path, dead_in_plan=True)
    key = next(b.key for b in _blocks(p) if b.kind == "dead_in_plan")
    assert "dead_in_plan" not in [b.kind for b in _blocks(p, passed=[key])]


def test_no_book_check_is_run(tmp_path, monkeypatch):
    from src.ai import readiness
    monkeypatch.setattr(readiness, "chapter_report", lambda *a, **k: (_ for _ in ()).throw(AssertionError("run")))
    monkeypatch.setattr(readiness, "book_report", lambda *a, **k: (_ for _ in ()).throw(AssertionError("run")))
    p = dp.build(tmp_path, stored_check=True, dead_in_plan=True)
    assert _blocks(p)
