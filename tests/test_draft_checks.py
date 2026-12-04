"""A.18 (4 Dec): checks for a freshly drafted beat. No model.

The clean beat is Stevenson's own chapter 7 (held back from A.12's
project); each check is shown on it with its fault planted and without.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402

from src.ai import draft_checks as dc  # noqa: E402


@pytest.fixture(scope="module")
def ctx(tmp_path_factory):
    from src.ai import draft_brief, draft_voice as dv
    from src.data import prose_extras as px
    p = dp.build(tmp_path_factory.mktemp("shaws"))
    px.set_rules(p.prose_profile, ["suddenly", "a wave of"])
    ch7 = p.manuscript.chapters[6]
    brief = draft_brief.brief_for(p, ch7)
    own = dv.own_before(p, ch7)
    lex = dv.lexicon(own, p)
    ps = dv.passages(dp.real_chapter_7(), 450)
    return dict(p=p, brief=brief, own=own, lex=lex, b1=ps[0], b2=ps[1])


B1 = dict(title="He wakes bound in the hold",
          description="Dark, pain, the noise of the sea; he understands he is at sea.")


def _kinds(ctx, text, beat=None, **kw):
    found = dc.check(text, brief=ctx["brief"], beat=beat or dc.Beat(**B1), own=ctx["own"],
                     lex=ctx["lex"], known_names=kw.pop("names", ["Dysart"]) + [
                         c.name for c in ctx["p"].characters], **kw)
    return {f.kind: f for f in found}


def test_the_clean_beat_has_no_fix(ctx):
    found = _kinds(ctx, ctx["b1"])
    assert not [f for f in found.values() if f.weight == dc.FIX], found


def test_an_unknown_name(ctx):
    text = ctx["b1"].replace("the shrill cries of seamen", "the shrill cries of Fergusson")
    assert "unknown_name" in _kinds(ctx, text)


def test_person_and_tense(ctx):
    third = dp.other_writer()[:3000]                       # Austen: third person
    assert "person" in _kinds(ctx, third)
    assert "person" not in _kinds(ctx, ctx["b1"])
    present = ("I wake in the dark. The ship rolls and I am sick. I hear the sea and I know "
               "where I am. A man comes down with a lantern and looks at me. ") * 6
    assert "tense" in _kinds(ctx, present)
    assert "tense" not in _kinds(ctx, ctx["b1"])


def test_a_banned_phrase(ctx):
    found = _kinds(ctx, ctx["b1"].replace("The whole world", "Suddenly the whole world"))
    assert found["banned"].quote == "suddenly"
    assert "banned" in _kinds(ctx, ctx["b1"] + "\n\nMy heart was hammering in my chest.")


def test_the_beats_people_and_outcome(ctx):
    beat = dc.Beat(title="Mr. Riach tends him", description="The second officer dresses his "
                   "head and speaks kindly.", people=["Mr. Riach"])
    assert "beat_people" in _kinds(ctx, ctx["b1"], beat)
    assert "beat_people" not in _kinds(ctx, ctx["b2"], beat)
    wrong = dc.Beat(title="x", outcome="The captain shoots the cook on the quarterdeck at noon.")
    assert "beat_outcome" in _kinds(ctx, ctx["b1"], wrong)


def test_a_page_fact_that_differs(ctx):
    p = ctx["p"]
    riach = next(c for c in p.characters if c.name == "Mr. Riach")
    riach.physical_description = "Grey eyes, a long face."
    try:
        found = _kinds(ctx, ctx["b2"] + "\n\nMr. Riach looked at me; his green eyes were wet.")
        assert "fact" in found and "green" in found["fact"].instruction
        assert "fact" not in _kinds(ctx, ctx["b2"])
    finally:
        riach.physical_description = ""


def test_the_voice(ctx):
    found = _kinds(ctx, dp.other_writer()[:4000])
    assert found["voice"].weight == dc.FIX


def test_machine_habits_are_a_fix_over_twice_the_writers_rate(ctx):
    machine = (" She felt a wave of grief. Her eyes widened. She let out a breath. "
               "Her breath caught. It wasn't fear. It was something deeper.") * 3
    found = _kinds(ctx, ctx["b1"] + "\n\n" + machine.strip())
    assert found["habit"].weight == dc.FIX


def test_length(ctx):
    beat = dc.Beat(**B1, words=1200)
    assert "length" in _kinds(ctx, ctx["b1"], beat)
    assert "length" not in _kinds(ctx, ctx["b1"], dc.Beat(**B1, words=450))


def test_a_repeat_of_the_beat_before(ctx):
    last = ctx["b1"].split("\n\n")[-1]
    found = _kinds(ctx, ctx["b2"] + "\n\n" + last, before=ctx["b1"])
    assert "repeats" in found


def test_the_writers_own_line_word_for_word(ctx):
    line = "There sounded in my ears a roaring of water as of a huge mill-dam"
    beat = dc.Beat(**B1, lines=[line])
    assert "own_line" not in _kinds(ctx, ctx["b1"], beat)
    altered = ctx["b1"].replace("huge mill-dam", "great mill-dam")
    assert _kinds(ctx, altered, beat)["own_line"].weight == dc.FIX


def test_leaning_on_a_favourite_word(ctx):
    word = ctx["lex"].words[0][0]
    leaned = ctx["b1"] + "\n\n" + " ".join([f"It was {word} and {word} again."] * 5)
    assert _kinds(ctx, leaned)["leans"].weight == dc.NOTE
    assert "leans" not in _kinds(ctx, ctx["b1"])


def test_flat_sentences_and_a_short_plain_one_is_not_marked(ctx):
    flat = (" It was a very difficult time for everyone who was there that day. "
            "Things were not going the way that anyone had hoped they would go. "
            "There was a feeling that something important was about to happen soon. "
            "Everyone knew that it was going to be a very long and hard night.")
    found = _kinds(ctx, ctx["b1"] + "\n\n" + flat.strip())
    assert found["flat"].weight == dc.NOTE
    assert "flat" not in _kinds(ctx, ctx["b1"] + "\n\nI waited. It was dark.")
    assert dc.flat("I waited. It was dark.", ctx["brief"]) == []


def test_broken_output(ctx):
    assert "leftovers" in _kinds(ctx, ctx["b1"] + "\n\n<|im_end|>")
    assert "leftovers" in _kinds(ctx, "[[beat 2]]\n" + ctx["b1"])
    assert "stopped" in _kinds(ctx, ctx["b1"].rstrip(". \n") + " and then the")


def test_a_speakers_line_unlike_their_voice_is_a_note(ctx):
    found = dc._speech(ctx["p"], ctx["b2"])
    assert all(f.weight == dc.NOTE for f in found)


def test_a_private_term_is_a_fix(tmp_path):
    from src.ai import draft_brief
    p = dp.build(tmp_path, private_term=True)
    ch7 = p.manuscript.chapters[6]
    b = draft_brief.brief_for(p, ch7)
    text = dp.real_chapter_7()[:3000] + "\n\nI thought to " + dp.PRIVATE + "."
    kinds = {f.kind for f in dc.check(text, brief=b, beat=dc.Beat(**B1))}
    assert "private" in kinds


def test_the_dead_seen_alive(tmp_path):
    from src.ai import draft_brief
    p = dp.build(tmp_path, dead_in_plan=True)
    b = draft_brief.brief_for(p, p.manuscript.chapters[6])
    text = dp.real_chapter_7()[:2500] + "\n\nJennet Clouston stood by the mast and laughed."
    found = {f.kind: f for f in dc.check(text, brief=b, beat=dc.Beat(**B1))}
    assert "Jennet Clouston" in found["fact"].instruction


# ── The chapter so far ──────────────────────────────────────────────────

def test_it_starts_from_where_the_last_beat_left(ctx):
    so_far = dc.SoFar(text=ctx["b1"], gone=["Mr. Riach"])
    back = "Mr. Riach stood over me again with his lantern. " + ctx["b2"]
    assert "start_state" in _kinds(ctx, back, so_far=so_far)
    assert "start_state" not in _kinds(ctx, ctx["b2"], so_far=dc.SoFar(text=ctx["b1"]))
    moved = dc.SoFar(text=ctx["b1"], place="Queensferry")
    beat = dc.Beat(**B1, place="The brig Covenant")
    assert "start_state" in _kinds(ctx, ctx["b2"], beat, so_far=moved)
    assert "start_state" not in _kinds(ctx, "We sailed out of the firth. " + ctx["b2"], beat,
                                       so_far=moved)


def test_it_ends_where_the_outline_ends_it(ctx):
    beat = dc.Beat(title="t", outcome="He is carried up to the deck and sees the land of Fife.")
    assert "end_state" in _kinds(ctx, ctx["b1"], beat, so_far=dc.SoFar())
    ok = dc.Beat(title="t", outcome="A small man with green eyes stands looking down at him.")
    assert "end_state" not in _kinds(ctx, ctx["b1"], ok, so_far=dc.SoFar())


def test_it_does_not_run_ahead(ctx):
    payoff = "Riach tells him the brig is bound for the Carolinas to sell him."
    text = ctx["b1"] + "\n\nRiach told me the brig was bound for the Carolinas, to sell me there."
    assert "runs_ahead" in _kinds(ctx, text, so_far=dc.SoFar(payoff=payoff))
    assert "runs_ahead" not in _kinds(ctx, ctx["b1"], so_far=dc.SoFar(payoff=payoff))
    payoff_beat = dc.Beat(**B1, is_payoff=True)
    assert "runs_ahead" not in _kinds(ctx, text, payoff_beat, so_far=dc.SoFar(payoff=payoff))


def test_it_pays_a_setup_due_in_it(ctx):
    due = dc.SoFar(due=["The lantern Riach left swings on its hook in the hold."])
    assert "setup_due" in _kinds(ctx, ctx["b1"], so_far=due)
    paid = ctx["b1"] + "\n\nThe lantern Riach had left swung on its hook above me in the hold."
    assert "setup_due" not in _kinds(ctx, paid, so_far=due)


def test_it_contradicts_nothing_said_earlier_in_the_chapter(ctx):
    so_far = dc.SoFar(text="Mr. Riach came down. His eyes were grey and tired.")
    found = _kinds(ctx, ctx["b2"] + "\n\nMr. Riach smiled; his blue eyes were kind.",
                   so_far=so_far)
    assert "contradicts_chapter" in found
    assert "contradicts_chapter" not in _kinds(
        ctx, ctx["b2"] + "\n\nMr. Riach smiled; his grey eyes were kind.", so_far=so_far)


def test_rewrite_checks_still_work():
    from src.ai import rewrite_quality as rq
    c = rq.check_rewrite("She walked to the door and opened it slowly.",
                         "She crossed to the door and opened it.")
    assert c is not None
