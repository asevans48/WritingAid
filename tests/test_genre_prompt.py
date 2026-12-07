"""A.50 (6 Dec): the critique reads the genre's card. Fake models only.

The prompts of a project with no card are byte for byte what they were
before the piece (tests/fixtures/genre_prompts_before.json, made from
tests/genre_prompt_cases.py before any prompt changed)."""

import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import genre_prompt_cases as cases  # noqa: E402

from src.ai import genre_prompt as gp  # noqa: E402
from src.data import genre_cards as gc  # noqa: E402
from src.data import prose_extras as px  # noqa: E402

BEFORE = json.loads((HERE / "fixtures" / "genre_prompts_before.json").read_text(encoding="utf-8"))

@pytest.fixture(autouse=True)
def every_use_on(monkeypatch):
    """These tests prove what each use does when on (A.53 turned some off)."""
    monkeypatch.setattr(gc, "OFF", ())



@pytest.fixture(autouse=True)
def none_of_mine(tmp_path, monkeypatch):
    monkeypatch.setattr(gc, "own_folder", lambda: tmp_path / "genre_cards")
    gc._PROBLEMS.clear()


def _all(p, genre_text):
    return {"four": cases.four_prompts(p, genre_text), "passage": cases.passage_prompt(p),
            "passage_compact": cases.passage_prompt(p, compact=True)}


# ── No card: byte for byte ────────────────────────────────────────────

def test_no_genre_gives_todays_prompts():
    assert _all(cases.project(""), "") == BEFORE[""]


def test_a_podcast_gives_the_prompts_it_had(monkeypatch):
    """A podcast's prompts differ from a Novel's in their kind's words, so
    they are compared with the same podcast's prompts built with no genre
    part at all; the no-genre test above proves that path is today's."""
    from src.models import project_kind as pk
    p = cases.project("mystery")
    pk.set_kind(p, "podcast")
    got = _all(p, "mystery")
    monkeypatch.setattr(gc, "for_task", lambda *a, **k: "")
    assert got == _all(p, "mystery")
    assert "THE GENRE" not in json.dumps(got)


def test_the_use_turned_off_gives_todays_prompts(monkeypatch):
    monkeypatch.setattr(gc, "OFF", ("critique",))
    assert _all(cases.project("mystery"), "mystery") == BEFORE["mystery"]


def test_the_letter_is_unchanged_with_no_card():
    assert gp.join("SYSTEM", cases.project(""), None) == "SYSTEM"


# ── With a card ───────────────────────────────────────────────────────

def _pacing(p, genre_text="mystery", llm=None):
    from src.ai import chapter_analysis_agent as caa
    genre = caa.resolve_genre_profile(genre_text)
    a = caa.PacingAnalyzer(project=p, manuscript=p.manuscript)
    a._llm = llm
    section = a.run(cases.TEXT, "One", 1, genre, "", "", None, None)
    return a._build_prompt(cases.TEXT, section, genre, "", "", None)[0]


def test_a_mystery_prompt_asks_each_standing_question_and_never_says_must():
    p = cases.project("mystery")
    prompt = _pacing(p)
    card = gc.load("mystery")
    assert card.promise in prompt
    for c in card.conventions:
        assert c.question in prompt
    part = gc.for_task(p, "critique", "large")
    assert not re.search(r"\bmust\b", part, re.I)
    assert prompt.startswith(BEFORE["mystery"]["four"]["PacingAnalyzer"][0].split("Target")[0]
                             .rstrip("\n"))


def test_a_convention_broken_on_purpose_is_read_for_whether_it_lands():
    p = cases.project("mystery")
    px.set_purposes(p.prose_profile, ["the culprit is never named"])
    prompt = _pacing(p)
    seen = gc.load("mystery").convention("culprit_seen")
    assert seen.question not in prompt
    assert "whether it lands" in prompt and f"- {seen.name}" in prompt


def test_a_small_model_gets_the_short_card_and_at_most_120_more_words():
    p = cases.project("mystery")
    before = BEFORE["mystery"]["four"]["PacingAnalyzer"][0]
    from src.ai import chapter_analysis_agent as caa
    genre = caa.resolve_genre_profile("mystery")
    a = caa.PacingAnalyzer(project=p, manuscript=p.manuscript)
    a.compact = True
    section = a.run(cases.TEXT, "One", 1, genre, "", "", None, None)
    a.compact = True
    prompt = a._build_prompt(cases.TEXT, section, genre, "", "", None)[0]
    assert gc.load("mystery").short in prompt
    assert gc.load("mystery").convention("fair_play").question not in prompt
    # the excerpt is the same either way; only the genre part is added
    assert len(prompt.split()) - len(before.split()) <= 120


def test_a_private_term_in_on_purpose_is_redacted(monkeypatch):
    from src.ai import privacy
    monkeypatch.setattr(privacy, "terms", lambda project: ["Hollowmere"])
    p = cases.project("mystery")
    px.set_purposes(p.prose_profile, ["the Hollowmere chapters run backwards"])
    for tier in ("small", "large"):
        part = gc.for_task(p, "critique", tier)
        assert "Hollowmere" not in part and privacy.MARK in part


def test_the_passage_gets_the_genre_under_its_own_heading():
    p = cases.project("mystery")
    prompt = cases.passage_prompt(p)
    assert "=== THE GENRE (questions, not rules) ===" in prompt
    assert gc.load("mystery").promise in prompt
    assert "=== THE GENRE: Mystery" not in prompt          # one heading, not two


# ── Too long for the model ────────────────────────────────────────────

class _Small:
    """A model with a known, small room."""
    provider = "chatgpt"
    model = "gpt-4o"


def test_a_prompt_beyond_the_models_room_loses_the_genre_part_first(monkeypatch):
    from src.ai import model_room as mr
    from src.ai import model_tier as mt
    monkeypatch.setattr(mt, "tier_of", lambda llm: mt.LARGE)
    p = cases.project("mystery")
    text = cases.TEXT
    full = gc.for_task(p, "critique", "large")
    short = gc.for_task(p, "critique", "small")
    base = mr.tokens(text) + 1000 + gp.OTHER_PROMPT_TOKENS

    def room(tokens):
        monkeypatch.setattr(mr, "room", lambda llm: mr.Room(tokens, 1000, True))
        return gp.critique_part(p, _Small(), False, text)
    assert room(10 ** 6) == full
    assert room(int((base + mr.tokens(short) + 5) / 0.9)) == short
    assert room(base) == ""


# ── Reading the mark ──────────────────────────────────────────────────

def test_a_marked_note_is_shown_as_the_models_with_the_conventions_name():
    words = "The killer's alibi rests on a train time the reader never sees. (genre: fair play)"
    clean, card, conv = gp.convention_of(words)
    assert conv.id == "fair_play" and card.key == "mystery"
    assert clean == "The killer's alibi rests on a train time the reader never sees."
    out = gp.shown(words)
    assert "(genre:" not in out
    assert out.endswith("(The model's reading, from the genre's convention: Fair play.)")


def test_a_mark_naming_no_convention_is_left_as_plain_words():
    words = "Too many adverbs here. (genre: cozy tea scenes)"
    assert gp.convention_of(words) == (words, None, None)
    assert gp.shown(words) == words


def test_the_marks_spelling_is_forgiven():
    for mark in ("(Genre:  FAIR PLAY)", "(genre: the fair-play)", "(genre:fair_play)."):
        assert gp.convention_of(f"A note. {mark}")[2].id == "fair_play", mark


def test_a_report_note_from_a_convention_is_the_models_and_waits_for_the_writer():
    from src.ai import revise_notes as rn
    from src.ai import chapter_analysis_agent as caa
    section = caa.ReportSection(report_type=caa.ReportType.PACING, chapter_title="One",
                                narrative="", major_issues=[
                                    "The alibi rests on a train time never shown. "
                                    "(genre: fair play)"],
                                minor_issues=[], suggestions=[])
    gp.show_section(section)
    assert "(genre:" not in section.major_issues[0]
    report = NS(chapters=[NS(chapter_title="One", sections=[section])])
    notes = rn.from_report(report, "One")
    note = next(n for n in notes if "alibi" in n.problem)
    assert note.source == "genre:fair_play" and note.weight == "minor"
    assert "from the genre's convention: Fair play" in note.problem
    assert gp.asks_tick(note) and note.state == "open"


def test_do_them_all_passes_over_a_genre_note():
    from src.ai import revise_notes as rn
    from src.ai import revise_talk as rt
    plain = rn.Note(problem="A slow middle.", weight="major", found="exact", start=0, end=4,
                    by="model", source="critique:pacing")
    genre = rn.Note(problem="No clue shown.", weight="major", found="exact", start=0, end=4,
                    by="model", source="genre:fair_play")
    talk = rt.Talk([plain, genre], None, tier="large", text="Some text.")
    assert rt._named_only(genre) and not rt._named_only(plain)
    talk.offered = [plain.id, genre.id]
    answers = talk.read("do all the major ones", None)
    taken = {a.note_id for a in answers if a.state == "taken"}
    assert plain.id in taken and genre.id not in taken
