"""A.13: what is known about a chapter, and what is missing (4 Dec).

On A.12's made-up project, no model: each part of the brief is there,
sized and redacted; each gap is found when its field is emptied and gone
when it is filled; nothing is written to the project.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402


def _ch7(p):
    return p.manuscript.chapters[6]


def test_the_brief_holds_every_part(tmp_path):
    from src.ai import draft_brief
    p = dp.build(tmp_path)
    b = draft_brief.brief_for(p, _ch7(p))
    for part in ("plan", "people", "places", "before", "so_far", "story", "voice"):
        assert b.parts.get(part), part
    assert "Bound for the Carolinas" in b.parts["plan"]
    assert "Mr. Riach" in b.parts["people"] and "Mr. Campbell" not in b.parts["people"]
    assert "The brig Covenant" in b.parts["places"]
    assert len(b.parts["before"].split()) <= draft_brief.BEFORE_WORDS + 1
    assert b.parts["so_far"].count("\n") == 5                     # six chapters, a line each
    assert "Who was the elder brother?" in b.parts["story"]
    assert (b.person, b.tense) == ("first", "past")
    assert b.as_words().startswith("What I know for chapter 7: 4 people, 1 place, 4 beats")


def test_a_large_model_gets_the_whole_chapter_before(tmp_path):
    from src.ai import draft_brief
    p = dp.build(tmp_path)
    b = draft_brief.brief_for(p, _ch7(p), large=True)
    assert len(b.parts["before"].split()) > 1500


def test_the_prompt_is_sized_and_in_order(tmp_path):
    from src.ai import draft_brief
    p = dp.build(tmp_path)
    b = draft_brief.brief_for(p, _ch7(p))
    text = b.as_prompt(4000)
    assert len(text) < 4600
    assert text.index("THE CHAPTER'S PLAN") < text.index("WHO IS IN IT") < text.index("WHERE")
    only = b.as_prompt(20000, only=("plan",))
    assert "WHO IS IN IT" not in only


def test_a_private_term_never_reaches_the_brief(tmp_path):
    from src.ai import draft_brief
    p = dp.build(tmp_path, private_term=True)
    ch7 = _ch7(p)
    ch7.planning.description += " " + dp.PRIVATE
    b = draft_brief.brief_for(p, ch7)
    whole = b.as_prompt(100000)
    assert dp.PRIVATE not in whole and "[private]" in whole


def test_a_name_with_no_record_is_said(tmp_path):
    from src.ai import draft_brief
    p = dp.build(tmp_path, unknown_place=True)
    b = draft_brief.brief_for(p, _ch7(p))
    assert b.named_places == ["Port Glasgow Quay"]
    assert "Port Glasgow Quay: (no record yet)" in b.parts["places"]


def test_nothing_is_written(tmp_path):
    from src.ai import draft_brief, draft_gaps
    p = dp.build(tmp_path)
    path = Path(p.project_path)
    before = {f.name: f.read_bytes() for f in path.parent.iterdir() if f.is_file()}
    draft_gaps.gaps(draft_brief.brief_for(p, _ch7(p)))
    after = {f.name: f.read_bytes() for f in path.parent.iterdir() if f.is_file()}
    assert after == before


# ── Gaps ────────────────────────────────────────────────────────────────

def _keys(p, answers=None):
    from src.ai import draft_brief, draft_gaps
    return [g.key for g in draft_gaps.gaps(draft_brief.brief_for(p, _ch7(p)), answers)]


def test_the_full_plan_lacks_only_the_payoff_and_the_should_haves(tmp_path):
    from src.ai import draft_brief, draft_gaps
    p = dp.build(tmp_path)
    open_ = draft_gaps.gaps(draft_brief.brief_for(p, _ch7(p)))
    assert [g.key for g in draft_gaps.must_open(open_)] == ["payoff_turns", "payoff_moment"]
    assert open_[0].weight == "must" and open_[-1].weight == "nice"


@pytest.mark.parametrize("field,key", [
    ("description+events", "what_happens"), ("characters_featured", "who"),
    ("locations", "where"), ("timeline_position", "time")])
def test_each_gap_comes_when_its_field_is_emptied(tmp_path, field, key):
    p = dp.build(tmp_path)
    pl = _ch7(p).planning
    assert key not in _keys(p)
    if field == "description+events":
        pl.description, pl.events = "", []
    elif field in ("characters_featured", "locations"):
        setattr(pl, field, [])
        pl.pov_character = "" if field == "characters_featured" else pl.pov_character
    else:
        setattr(pl, field, "")
    assert key in _keys(p)


def test_whose_eyes_is_asked_only_when_the_earlier_chapters_differ(tmp_path):
    p = dp.build(tmp_path, no_pov=True)
    assert "pov" not in _keys(p)                         # chapters 1-6 are all David's
    p.manuscript.chapters[2].planning.pov_character = "Ebenezer Balfour"
    assert "pov" in _keys(p)


def test_a_person_or_place_with_no_page_is_a_should_have(tmp_path):
    p = dp.build(tmp_path, dead_in_plan=True, unknown_place=True)
    p.characters = [c for c in p.characters if c.name != "Jennet Clouston"]
    keys = _keys(p)
    assert "page:Jennet Clouston" in keys and "place:Port Glasgow Quay" in keys


def test_an_answer_closes_its_gap_and_a_declined_one_too(tmp_path):
    p = dp.build(tmp_path)
    keys = _keys(p, {"payoff_turns": "He learns he was sold.",
                     "payoff_moment": {"status": "declined"}})
    assert "payoff_turns" not in keys and "payoff_moment" not in keys


def test_a_chapter_with_text_asks_whether_to_go_on(tmp_path):
    p = dp.build(tmp_path)
    _ch7(p).content = "I came to myself in darkness."
    assert "continue_or_afresh" in _keys(p)


def test_a_featured_person_with_no_want_or_voice_is_asked_about(tmp_path):
    p = dp.build(tmp_path)
    keys = _keys(p)
    assert "want:Mr. Riach" in keys and "voice:Ransome" in keys
    assert "want:David Balfour" not in keys


def test_the_story_outline_asks_for_the_plot_the_end_and_the_leads(tmp_path):
    from src.ai import draft_gaps
    p = dp.build(tmp_path)
    assert [g.key for g in draft_gaps.story_gaps(p) if g.weight == "must"] == []
    p.story_planning.main_plot = ""
    p.story_planning.freytag_pyramid.events = []
    p.characters[0].want = ""
    keys = [g.key for g in draft_gaps.story_gaps(p)]
    assert {"main_plot", "ending", "want:David Balfour"} <= set(keys)


def test_lookup_chapter_now_gives_the_people_places_and_time(tmp_path):
    from src.ai import project_lookup
    p = dp.build(tmp_path)
    out = project_lookup._handle_lookup_chapter({"ref": "7"}, p, None)
    assert "Mr. Riach" in out and "The brig Covenant" in out and "Queensferry" in out
