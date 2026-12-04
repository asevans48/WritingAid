"""A.17 (4 Dec): voice for a draft, and machine-prose habits. No model.

On A.12's made-up project: the writer is Stevenson (chapters 1-6), the
other writer Austen.
"""

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402

from src.ai import ai_tells, draft_voice as dv  # noqa: E402
from src.data import drafted_text as dt  # noqa: E402


@pytest.fixture(scope="module")
def shaws(tmp_path_factory):
    p = dp.build(tmp_path_factory.mktemp("shaws"))
    return p, dt.own_words(p)


# ── The measure ─────────────────────────────────────────────────────────

def test_the_writers_own_next_chapter_is_yours_and_the_other_writer_is_not(shaws):
    p, own = shaws
    assert dv.measure(dp.real_chapter_7(), own.text).verdict == dv.YOURS
    emma = [dv.measure(x, own.text) for x in dv.passages(dp.other_writer())[:20]]
    assert sum(m.verdict == dv.NOT_YOURS for m in emma) >= 14
    assert all(m.verdict != dv.YOURS for m in emma)


def test_too_short_is_said_not_guessed(shaws):
    _p, own = shaws
    m = dv.measure("I went down to the boat. The tide was out.", own.text)
    assert m.verdict == dv.TOO_SHORT and "400" in m.words
    assert dv.measure(dp.real_chapter_7(), "Too little.").verdict == dv.TOO_SHORT


def _sentences_lengthened(text):
    paras = [p for p in text.split("\n\n") if p.strip()]
    out = []
    for p in paras:
        out.append(re.sub(r"\.\s+(?=[A-Z])", lambda m: ", and then, as it happened, ", p))
    return "\n\n".join(out)


def test_a_difference_points_the_right_way(shaws):
    _p, own = shaws
    longer = _sentences_lengthened(dv.passages(dp.real_chapter_7(), 800)[0])
    m = dv.measure(longer, own.text)
    d = next(d for d in m.differences if d.measure == "sentence_len_mean")
    assert d.this > d.yours and d.words.endswith("shorten them.")
    assert m.verdict != dv.YOURS


def test_dialogue_removed_is_named(shaws):
    _p, own = shaws
    text = dp.real_chapter_7()
    no_talk = "\n\n".join(p for p in text.split("\n\n") if not re.search(r"[\"“]", p))
    with_talk = "\n\n".join([f"“{w}” said he." for w in ["Come here, Davie, and sit by me"] * 200] + [no_talk])
    m = dv.measure(with_talk, own.text, top=8)
    d = next((d for d in m.differences if d.measure == "dialogue_pct"), None)
    assert d is not None and d.this > d.yours and d.words.endswith("less talk.")


def test_a_rough_match_says_how_little_it_rests_on(tmp_path):
    p = dp.build(tmp_path, few_own_words=True)
    own = dt.own_words(p)
    m = dv.measure(dp.real_chapter_7(), own.text)
    assert m.verdict == dv.TOO_SHORT or "rough match" in m.words


def test_the_measure_reads_only_the_writers_own_words(tmp_path):
    p = dp.build(tmp_path, drafted_5_6=True)
    own = dv.own_before(p, p.manuscript.chapters[6])
    assert set(own.text_by_chapter) == {"ch1", "ch2", "ch3", "ch4"}


def test_the_lines_are_set_from_the_measurement():
    assert (dt.THIN_BELOW, dt.ENOUGH_FROM) == (5000, 14000)


# ── The lexicon ─────────────────────────────────────────────────────────

def test_the_lexicon_leaves_out_names_and_story_terms(shaws):
    p, own = shaws
    lx = dv.lexicon(own, p)
    words = [w for w, _n, _r in lx.words]
    assert words, "no favourite words found"
    for name in ("david", "balfour", "ebenezer", "campbell", "hoseason", "cramond", "shaws",
                 "queensferry"):
        assert name not in words
    assert all(r >= 4.0 for _w, _n, r in lx.words)


def test_a_word_used_no_more_than_ordinary_prose_is_not_listed(shaws):
    p, own = shaws
    words = {w for w, _n, _r in dv.lexicon(own, p).words}
    for ordinary in ("house", "man", "time", "came", "good", "know"):
        assert ordinary not in words


def test_the_lexicon_has_comparisons_openings_and_its_short_form(shaws):
    p, own = shaws
    lx = dv.lexicon(own, p)
    assert lx.comparisons and lx.opens and lx.closes
    short = lx.short()
    assert short.startswith("Words you favour") and "never lean on them" in short


# ── The brief ───────────────────────────────────────────────────────────

def test_examples_are_only_the_writers_own_words(tmp_path):
    p = dp.build(tmp_path, drafted_5_6=True)
    ch7 = p.manuscript.chapters[6]
    own = dv.own_before(p, ch7)
    ex = dv.choose_examples(p, ch7, own, n=6)
    drafted = p.manuscript.chapters[4].content + p.manuscript.chapters[5].content
    assert len(ex) == 6
    for e in ex:
        assert e[:60] not in drafted


def test_examples_come_from_the_beats_point_of_view_first(tmp_path):
    p = dp.build(tmp_path)
    p.manuscript.chapters[2].planning.pov_character = "Ebenezer Balfour"
    ch7 = p.manuscript.chapters[6]
    own = dv.own_before(p, ch7)
    ex = dv.choose_examples(p, ch7, own, n=2, pov="Ebenezer Balfour")
    ch3 = p.manuscript.chapters[2].content
    assert all(e[:60] in ch3 for e in ex)


def test_the_brief_by_tier_and_room(shaws):
    p, _own = shaws
    ch7 = p.manuscript.chapters[6]
    small = dv.voice_brief(p, ch7, "small", 6000)
    large = dv.voice_brief(p, ch7, "large", 20000)
    assert small.count("\n---\n") == 1 and large.count("\n---\n") == 5
    assert len(dv.voice_brief(p, ch7, "large", 3000)) <= 3000
    for part in ("THE WRITER'S VOICE", "PERSON AND TENSE", "first person, past tense",
                 "never copy a line"):
        assert part in large


def test_a_private_term_never_reaches_the_brief(tmp_path):
    p = dp.build(tmp_path, private_term=True)
    p.manuscript.chapters[3].content += "\n\nI wrote to " + dp.PRIVATE + "."
    b = dv.voice_brief(p, p.manuscript.chapters[6], "large", 200000)
    assert dp.PRIVATE not in b


# ── Machine-prose habits ────────────────────────────────────────────────

MACHINE = ("""It wasn't fear. It was something deeper. She felt a wave of grief wash over her, and she couldn't help but remember. Her eyes widened. She let out a breath she didn't know she was holding.

The room was quiet, still, and cold. In that moment, everything changed. It was not an ending, but a beginning. Her jaw tightened as the silence stretched between them like a wire, like a held note.

He looked at her. He spoke softly. He waited. It was, she realized then, the truth she had always known. A wave of relief, sharp and sweet and strange, settled in her chest.""" + "\n\n") * 2


def test_machine_habits_are_found():
    kinds = {t.kind for t in ai_tells.find(MACHINE)}
    assert {"named_feeling", "eyes_breath", "not_but", "stock"} <= kinds


def test_a_habit_the_writer_has_at_the_same_rate_is_not_flagged():
    baseline = MACHINE * 3
    kinds = {t.kind for t in ai_tells.find(MACHINE, baseline=baseline)}
    assert "eyes_breath" not in kinds and "named_feeling" not in kinds


def test_human_prose_is_rarely_flagged(shaws):
    _p, own = shaws
    flags = sum(len(ai_tells.find(x)) for x in dv.passages(dp.real_chapter_7(), 2000))
    flags += sum(len(ai_tells.find(x)) for x in dv.passages(dp.other_writer(), 2000)[:8])
    assert flags <= 1


def test_a_tells_words_carry_both_rates():
    t = ai_tells.find(MACHINE, baseline="Plain words. " * 300)[0]
    assert "per 1,000 words" in t.words and "you write" in t.words


def test_a_banned_phrase_of_six_words_is_caught():
    from src.data import prose_extras as px
    from src.models.project import ProseProfile
    pp = ProseProfile()
    px.set_rules(pp, ["a breath she didn't know she", "suddenly", "avoid adverbs and long words"])
    text = "She let out a breath she didn’t know\nshe was holding. Suddenly it rained."
    assert dict(px.broken(pp, text)) == {"a breath she didn't know she": 1, "suddenly": 1}
