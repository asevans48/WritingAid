"""9 Dec: the revision chat says why the model made each change.

The model is asked to end each version with "WHY: …"; the line is taken
off before the version is checked or used, and the chat shows it as the
model's reason. Fake models; no real model."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402

from src.ai import change_reason as cr, passage_ref as pr, passage_work as pw  # noqa: E402
from src.ai import revise_engine as re_  # noqa: E402

from test_passage_work import ADVERBS, GOOD, Fake, three  # noqa: E402

WHY = "Cut “quickly” and “happily”, as you asked; the rest is word for word."


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    p = dp.build(tmp_path_factory.mktemp("why"), faulted=True)
    ch = p.manuscript.chapters[4]
    return p, ch, ch.content


def _ref(text, para):
    a = text.index(para)
    return pr.at(text, a, a + len(para), "place")


# ── Reading the line ──────────────────────────────────────────────────

def test_the_why_line_at_the_end_is_taken_off():
    text, why = cr.split(f"{GOOD[0]}\n\nWHY: {WHY}")
    assert text == GOOD[0] and why == WHY


@pytest.mark.parametrize("line", [f"**Why:** {WHY}", f"Why: {WHY}", f"Reason: {WHY}",
                                  f"What I changed: {WHY}", f"*WHY*: {WHY}"])
def test_the_ways_a_model_writes_it(line):
    text, why = cr.split(f"{GOOD[0]}\n---\n{line}")
    assert text == GOOD[0] and why == WHY.replace("*", "")


def test_a_why_put_first_is_read_too():
    text, why = cr.split(f"WHY: {WHY}\n\n{GOOD[1]}")
    assert text == GOOD[1] and why == WHY


def test_no_line_leaves_the_text_whole():
    assert cr.split(GOOD[2]) == (GOOD[2], "")


def test_why_in_the_prose_is_not_taken():
    prose = "“Why?” she asked.\nWhy — he could not say. Why, indeed, had he come at all?"
    assert cr.split(prose) == (prose, "")


def test_a_cannot_reply_is_left_whole():
    raw = '{"cannot": "his age is not given"}\nWHY: nothing'
    assert cr.split(raw) == (raw, "")


def test_a_long_reason_is_cut_at_a_sentence():
    long = "I cut the adverbs. " * 40
    _t, why = cr.split(f"{GOOD[0]}\nWHY: {long}")
    assert len(why) <= cr.MOST and why.endswith(".")


# ── Revise and rephrase ───────────────────────────────────────────────

def test_a_revision_asks_why_and_keeps_the_reason_off_the_text(made):
    p, ch, t = made
    llm = Fake([f"{g}\n\nWHY: {WHY}" for g in GOOD])
    res = pw.run(p, ch, _ref(t, ADVERBS), "revise",
                 "cut every adverb and every 'very' in this paragraph", llm=llm)
    assert res.versions, res.left_out
    assert all(v.reason == WHY and "WHY" not in v.text for v in res.versions)
    # X.12: the ask is the format's, said once and last in the request
    assert all("WHY:" in s + q for s, q in zip(llm.systems, llm.prompts))
    assert all("WHY:" in q.rsplit("\n\n", 1)[-1] for q in llm.prompts)


def test_a_revision_without_a_why_still_comes(made):
    p, ch, t = made
    llm = Fake(list(GOOD))
    res = pw.run(p, ch, _ref(t, ADVERBS), "revise",
                 "cut every adverb and every 'very' in this paragraph", llm=llm)
    assert res.versions and all(v.reason == "" for v in res.versions)


def test_a_rephrasing_reads_a_why_under_each_version(made):
    p, ch, t = made
    whys = ["Plainer: dropped “all”.", "Kept the rhythm, cut “civilly”.", "Set him at liberty."]
    llm = Fake([three(*(f"{g}\nWHY: {w}" for g, w in zip(GOOD, whys)))])
    res = pw.run(p, ch, _ref(t, ADVERBS), "rephrase", "plainer", llm=llm)
    assert len(res.versions) == 3, res.left_out
    assert sorted(v.reason for v in res.versions) == sorted(whys)
    assert all("WHY" not in v.text for v in res.versions)
    assert "WHY:" in llm.prompts[0] and "WHY:" in llm.prompts[0].rsplit("=== THE WRITER", 1)[-1]


def test_the_whole_chapter_revision_is_not_asked_why():
    eng = re_.Engine(None, None, None, llm=None)
    assert eng.explain is False
    passage = re_.Passage(0, 5, [], "Hello")
    eng.text = "Hello there."
    assert eng.request(passage).endswith(
        "Reply with the revised passage only, as plain paragraphs, no commentary.")
    assert "WHY" not in eng.request(passage)


# ── On screen ─────────────────────────────────────────────────────────

def test_the_chat_shows_the_models_reason_or_says_there_is_none():
    from src.ui.passage_changes import _reason_html
    assert "The model's reason:</i> Cut" in _reason_html(pw.Version(text="x", reason=WHY),
                                                         "Version")
    assert "gave no reason" in _reason_html(pw.Version(text="x"), "Version")
    assert _reason_html(pw.Version(text="x"), "Suggestion") == ""
    assert "&lt;b&gt;" in _reason_html(pw.Version(text="x", reason="<b>"), "Version")


# ── Two versions run together (Gemma 4, 9 Dec) ────────────────────────

def test_a_garbled_heading_still_splits_the_versions():
    raw = (f"=== VERSION 1 ===\n{GOOD[0]}\n\nWHY: one.\n\n=== VERSION �2 ===\n{GOOD[1]}\n"
           f"WHY: two.\n\n=== VERSION 3 ===\n{GOOD[2]}\nWHY: three.")
    assert pw.split_versions(raw) == [f"{GOOD[0]}\n\nWHY: one.", f"{GOOD[1]}\nWHY: two.",
                                      f"{GOOD[2]}\nWHY: three."]


def test_a_why_line_with_prose_after_it_ends_a_version():
    raw = f"{GOOD[0]}\n\nWHY: one.\n\n=== VERSI0N two ===\n{GOOD[1]}\nWHY: two."
    assert cr.split_all(raw) == [(GOOD[0], "one."), (GOOD[1], "two.")]
    assert cr.split_all(f"{GOOD[0]}\nWHY: one.") == [(GOOD[0], "one.")]
    assert cr.split_all(GOOD[0]) == [(GOOD[0], "")]


def test_a_why_put_first_in_a_run_belongs_to_its_version():
    raw = f"WHY: one.\n\n{GOOD[0]}\n\nWHY: two.\n\n{GOOD[1]}"
    assert cr.split_all(raw) == [(GOOD[0], "one."), (GOOD[1], "two.")]


def test_a_rephrasing_with_two_versions_run_together_offers_both_clean(made):
    p, ch, t = made
    whys = ["one.", "two.", "three."]
    raw = (f"=== VERSION 1 ===\n{GOOD[0]}\nWHY: one.\n\n=== VERSI0N 2 ===\n{GOOD[1]}\n"
           f"WHY: two.\n\n=== VERSION 3 ===\n{GOOD[2]}\nWHY: three.")
    res = pw.run(p, ch, _ref(t, ADVERBS), "rephrase", "plainer", llm=Fake([raw]))
    assert len(res.versions) == 3, res.left_out
    assert sorted(v.reason for v in res.versions) == sorted(whys)
    assert all("WHY" not in v.text and "VERSI" not in v.text for v in res.versions)
