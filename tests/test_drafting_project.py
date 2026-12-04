"""A.12: the made-up project the drafting pieces test on (4 Dec).

It opens and saves; each fault changes only what it says; and its two
authors measure as two voices on the app's own voice measure, while two
halves of the first measure as one. No model.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402


def _chunks(text, words=300):
    w = text.split()
    return [" ".join(w[i:i + words]) for i in range(0, len(w) - words + 1, words)]


def _vectors(text):
    from src.ai.voice_fingerprint import vector_of
    return [v for v in (vector_of(c) for c in _chunks(text)) if v is not None]


def test_it_opens_and_saves_unchanged(tmp_path):
    from src.models.project import WriterProject
    p = dp.build(tmp_path)
    path = Path(p.project_path)
    import json

    def strip(o):
        if isinstance(o, dict):
            return {k: strip(v) for k, v in o.items() if k not in ("updated_at", "modified_at", "project_path")}
        return [strip(v) for v in o] if isinstance(o, list) else o
    before = strip(json.loads(path.read_text()))
    q = WriterProject.load_project(str(path))
    q.save_project(str(path))
    assert strip(json.loads(path.read_text())) == before          # only the save time moves
    assert [c.number for c in q.manuscript.chapters] == list(range(1, 8))
    assert q.manuscript.chapters[6].content == ""
    assert len(q.manuscript.chapters[6].planning.events) == 4
    assert sum(len(c.content.split()) for c in q.manuscript.chapters) > 12000


@pytest.mark.parametrize("fault", dp.FAULTS)
def test_each_fault_changes_only_what_it_says(tmp_path, fault):
    clean = dp.build(tmp_path / "clean")
    bad = dp.build(tmp_path / "bad", **{fault: True})
    c7, b7 = clean.manuscript.chapters[6].planning, bad.manuscript.chapters[6].planning
    if fault == "dead_in_plan":
        assert "Jennet Clouston" in b7.characters_featured
        assert dp.DEATH_LINE in bad.manuscript.chapters[4].content
    elif fault == "no_pov":
        assert b7.pov_character == "" and c7.pov_character
    elif fault == "unknown_place":
        assert "Port Glasgow Quay" in b7.locations
    elif fault == "repeated_beat":
        assert b7.events[0].text == clean.manuscript.chapters[5].planning.events[0].text
    elif fault == "private_term":
        from src.data import private_terms
        assert dp.PRIVATE in private_terms.terms(bad)
        assert dp.PRIVATE not in private_terms.terms(clean)
    elif fault == "few_own_words":
        assert sum(len(c.content.split()) for c in bad.manuscript.chapters) < 1100
    elif fault == "stored_check":
        from src.data import readiness_state as rs
        assert rs.stored_chapter(bad, None, "ch3")["results"]["continuity"]["items"]
        assert "continuity:ch2:road" in rs.dismissed_keys(bad)
        assert rs.stored_chapter(clean, None, "ch3") == {}
    # Nothing else differs: the other chapters' text and the records.
    if fault not in ("dead_in_plan", "few_own_words"):
        assert [c.content for c in bad.manuscript.chapters] == [c.content for c in clean.manuscript.chapters]
    assert [c.name for c in bad.characters] == [c.name for c in clean.characters]


def test_the_two_authors_are_two_voices_and_one_author_is_one():
    from src.ai.voice_groups import APART, SAME, separation
    writer = "\n\n".join(dp.chapter_text(n) for n in range(1, 7))
    other = dp.other_writer()
    w = _vectors(writer)
    half = len(w) // 2
    within = separation(w[:half:1], w[half:])
    apart = separation(w, _vectors(other))
    assert within <= SAME, within
    assert apart >= APART, apart


def test_the_payoffs_are_there_for_the_payoff_pieces():
    assert set(dp.PAYOFFS) == {"good", "flat", "already_paid"}
    assert dp.PAYOFFS["flat"]["turns"] == dp.PAYOFFS["flat"]["moment"]
    assert "Carolinas" in dp.real_chapter_7()
