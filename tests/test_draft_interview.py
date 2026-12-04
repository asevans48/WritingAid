"""A.21 (4 Dec): the questions and the payoff. A fake model and none.

On A.12's made-up project, chapter 7.
"""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402

from src.ai import draft_interview as di, draft_payoff as dpay  # noqa: E402


def _iv(p, session=None, tier="mid"):
    from src.ai import draft_brief
    return di.Interview(draft_brief.brief_for(p, p.manuscript.chapters[6]), session, tier=tier)


# ── The loop ────────────────────────────────────────────────────────────

def test_the_loop_never_ends_with_a_must_have_open(tmp_path):
    p = dp.build(tmp_path)
    iv = _iv(p)
    for _ in range(12):
        r = iv.next_round()
        assert not r.done or not iv.must_open()
        if r.done:
            break
        # answer everything except the payoff's moment
        lines = [("I don't know" if q.key == "payoff_moment" else "skip"
                  if q.weight == "should" else "He learns he was sold.") for q in r.questions]
        iv.read("\n".join(f"{i}. {x}" for i, x in enumerate(lines, 1)))
    assert "payoff_moment" in iv.must_open() and not iv.done()
    assert not iv.may_go_on("go ahead")


def test_round_sizes_by_tier(tmp_path):
    p = dp.build(tmp_path, no_pov=True)
    p.manuscript.chapters[2].planning.pov_character = "Ebenezer Balfour"
    assert len(_iv(p, tier="small").next_round().questions) <= 3
    assert len(_iv(p, tier="large").next_round().questions) <= 6


def test_a_declined_should_have_is_recorded_as_assumed(tmp_path):
    p = dp.build(tmp_path)
    iv = _iv(p)
    iv.answers.update({"payoff_turns": "He learns he was sold.", "payoff_moment": "Riach tells him."})
    r = iv.next_round()
    should = [q for q in r.questions if q.weight == "should"]
    assert should
    iv.read("\n".join(f"{i}. skip" for i in range(1, len(r.questions) + 1)))
    assert should[0].key in iv.assumed
    assert iv.answers[should[0].key] == {"status": "declined"}


def test_a_must_have_cannot_be_declined(tmp_path):
    p = dp.build(tmp_path)
    iv = _iv(p)
    r = iv.next_round()
    assert r.questions[0].key == "payoff_turns"
    iv.read("\n".join(f"{i}. skip" for i in range(1, len(r.questions) + 1)))
    assert "payoff_turns" in iv.must_open()


def test_the_third_asking_is_choices_and_then_it_says_it_cannot_go_on(tmp_path):
    p = dp.build(tmp_path)
    iv = _iv(p)
    for _ in range(2):
        r = iv.next_round()
        iv.read("")                                       # no answer
    r = iv.next_round()
    q = next(q for q in r.questions if q.key == "payoff_turns")
    assert q.choices and all(c["rests_on"] for c in q.choices)
    iv.read("")
    r = iv.next_round()
    assert "payoff_turns" in r.stuck and "cannot go on without" in r.words()


def test_unsure_brings_choices_and_a_choice_not_picked_is_never_saved(tmp_path):
    p = dp.build(tmp_path)
    iv = _iv(p)
    iv.answers.update({"payoff_turns": "He learns he was sold."})
    r = iv.next_round()
    assert r.questions[0].key == "payoff_moment"
    iv.read("1. I don't know, you choose")
    assert "payoff_moment" not in iv.answers
    r = iv.next_round()
    q = r.questions[0]
    assert q.key == "payoff_moment" and q.choices
    assert "payoff_moment" not in iv.answers and "payoff_moment" in iv.must_open()
    iv.read("1. b")
    assert iv.answers["payoff_moment"] == q.choices[1]["text"]


def test_nothing_is_saved_to_the_project_without_save(tmp_path):
    p = dp.build(tmp_path, no_pov=True)
    p.manuscript.chapters[2].planning.pov_character = "Ebenezer Balfour"
    before = json.dumps(p.model_dump(mode="json"), sort_keys=True, default=str)
    iv = _iv(p)
    r = iv.next_round()
    iv.read("\n".join(f"{i}. David Balfour" for i in range(1, len(r.questions) + 1)))
    assert iv.answers.get("pov") == "David Balfour"
    assert json.dumps(p.model_dump(mode="json"), sort_keys=True, default=str) == before
    calls = []
    words = iv.save(lambda tag, data: calls.append((tag, data)) or "Planner: done.")
    assert calls and calls[0][0] == "update_chapter_plan"
    assert calls[0][1]["pov_character"] == "David Balfour" and words == "Planner: done."


def test_the_session_keeps_each_answer_unsaved_until_saved(tmp_path):
    from src.ai import draft_session as ds
    p = dp.build(tmp_path)
    s = ds.Sessions(p.project_path).start(p, p.manuscript.chapters[6])
    iv = _iv(p, s)
    iv.next_round()
    iv.read("1. He goes from trusting his uncle to knowing he was sold.\n2. Riach tells him.")
    a = {x["key"]: x for x in s.answers}
    assert a["payoff_turns"]["saved"] is False and a["payoff_turns"]["field"] == "session.payoff.turns"
    assert s.payoff["turns"].startswith("He goes from trusting")


def test_a_fake_model_words_the_questions_and_its_unfounded_choices_are_dropped(tmp_path):
    p = dp.build(tmp_path)

    class Fake:
        def __init__(self):
            self.prompts = []

        def generate_text(self, prompt, system_prompt=None, **kw):
            self.prompts.append((prompt, system_prompt))
            return json.dumps({"questions": [{
                "gap": "payoff_turns", "ask": "By the end, what has David lost?",
                "why": "the chapter needs a turn",
                "choices": [{"text": "his freedom", "rests_on": "the tension David and his uncle"},
                            {"text": "a dragon egg", "rests_on": ""}]}]})
    fake = Fake()
    iv = _iv(p)
    r = iv.next_round(llm=fake)
    q = r.questions[0]
    assert q.ask == "By the end, what has David lost?" and [c["text"] for c in q.choices] == [
        "his freedom"]
    system = fake.prompts[0][1]
    assert "Do not write the chapter or its outline" in system and "=== HOUSE RULES ===" in system


def test_a_fake_model_reads_the_reply(tmp_path):
    p = dp.build(tmp_path)

    class Fake:
        def generate_text(self, prompt, system_prompt=None, **kw):
            return ('```json\n{"answers": {"payoff_turns": {"status": "given", "answer": '
                    '"He is sold."}, "made_up": {"status": "given", "answer": "x"}}}\n```')
    iv = _iv(p)
    iv.next_round()
    got = iv.read("He is sold, I think.", llm=Fake())
    assert got == {"payoff_turns": {"status": "given", "answer": "He is sold."}}


# ── The writer's own lines ──────────────────────────────────────────────

def test_a_line_is_kept_word_for_word_with_its_beat():
    from src.ai import draft_session as ds
    s = ds.Session()
    got = di.keep_lines(s, 'Yes: “I am a gentleman’s son, and I will not be sold.” And '
                           '"the sea was all the world"')
    assert got == ["I am a gentleman’s son, and I will not be sold.", "the sea was all the world"]
    left = di.place_lines(s, lambda line: "b3" if "sold" in line else "")
    assert s.lines["b3"] == ["I am a gentleman’s son, and I will not be sold."]
    assert left == ["the sea was all the world"]


def test_none_is_an_answer_for_own_lines(tmp_path):
    p = dp.build(tmp_path)
    iv = _iv(p)
    iv.answers.update({"payoff_turns": "x turns", "payoff_moment": "y"})
    iv.asked["own_lines"] = 0
    for _ in range(6):
        r = iv.next_round()
        keys = [q.key for q in r.questions]
        if "own_lines" in keys:
            iv.read("\n".join(f"{i}. {'none' if k == 'own_lines' else 'skip'}"
                              for i, k in enumerate(keys, 1)))
            break
        iv.read("\n".join(f"{i}. skip" for i in range(1, len(keys) + 1)))
    assert iv.answers.get("own_lines") == "none"


# ── The payoff rules ────────────────────────────────────────────────────

def _brief(p):
    from src.ai import draft_brief
    return draft_brief.brief_for(p, p.manuscript.chapters[6])


GOOD_OUTLINE = [
    {"id": "b1", "text": "He wakes bound in the hold", "words": 500, "marks": ["setup"]},
    {"id": "b2", "text": "Mr. Riach tends him", "words": 500, "marks": ["complicates"]},
    {"id": "b3", "text": "Bound for the Carolinas", "words": 600, "payoff": True,
     "description": "Riach tells him the brig's course and the fate of boys sold there."},
    {"id": "b4", "text": "Moved to the forecastle", "words": 300, "marks": ["thread:freedom"],
     "description": "Riach makes the captain move him forward; he meets Ransome."},
]


def test_the_good_payoff_and_outline_pass(tmp_path):
    p = dp.build(tmp_path)
    assert dpay.payoff_rules(dp.PAYOFFS["good"], GOOD_OUTLINE, _brief(p)) == []


def _rules(p, payoff, outline=GOOD_OUTLINE):
    return {f.rule for f in dpay.payoff_rules(payoff, outline, _brief(p))}


def test_rule_1_something_turns(tmp_path):
    p = dp.build(tmp_path)
    assert "turns" in _rules(p, dp.PAYOFFS["flat"])
    assert "turns" in _rules(p, dict(dp.PAYOFFS["good"], start="at sea", end="at sea"))


def test_rule_2_shown_in_a_scene(tmp_path):
    p = dp.build(tmp_path)
    none_marked = [dict(b, payoff=False) for b in GOOD_OUTLINE]
    assert "shown" in _rules(p, dp.PAYOFFS["good"], none_marked)
    told = [dict(b, description="Later he learns where the brig is bound.") if b.get("payoff")
            else b for b in GOOD_OUTLINE]
    assert "shown" in _rules(p, dp.PAYOFFS["good"], told)


def test_rule_3_it_comes_late(tmp_path):
    p = dp.build(tmp_path)
    early = [dict(GOOD_OUTLINE[2]), dict(GOOD_OUTLINE[0], marks=["setup"]),
             dict(GOOD_OUTLINE[1]), dict(GOOD_OUTLINE[3])]
    assert "late" in _rules(p, dict(dp.PAYOFFS["good"]), early)


def test_rule_4_it_is_earned(tmp_path):
    p = dp.build(tmp_path)
    no_setup = [dict(b, marks=["complicates"]) if not b.get("payoff") else b for b in GOOD_OUTLINE]
    assert "earned" in _rules(p, dict(dp.PAYOFFS["good"], pays="nothing earlier"), no_setup)
    assert "earned" not in _rules(p, dp.PAYOFFS["good"], no_setup)        # chapter 6 set it up


def test_rule_5_every_beat_does_work(tmp_path):
    p = dp.build(tmp_path)
    idle = GOOD_OUTLINE[:3] + [dict(GOOD_OUTLINE[3], marks=[])]
    found = dpay.payoff_rules(dp.PAYOFFS["good"], idle, _brief(p))
    assert [f.beat for f in found if f.rule == "work"] == ["Moved to the forecastle"]


def test_rule_6_it_does_not_repeat_an_earlier_chapter(tmp_path):
    p = dp.build(tmp_path)
    assert "repeats" in _rules(p, dp.PAYOFFS["already_paid"])


def test_rule_7_it_does_not_pay_now_what_the_plot_keeps_for_later(tmp_path):
    p = dp.build(tmp_path)
    early_end = dict(dp.PAYOFFS["good"], turns="David claims the House of Shaws",
                     moment="Ebenezer is made to pay David two-thirds of the income")
    assert "plot" in _rules(p, early_end)


def test_rule_8_what_it_opens_is_not_closed_in_the_chapter(tmp_path):
    p = dp.build(tmp_path)
    closes = GOOD_OUTLINE[:3] + [dict(GOOD_OUTLINE[3], text="David gets free of the ship",
                                      description="He escapes and is free of the ship.")]
    assert "opens" in _rules(p, dp.PAYOFFS["good"], closes)


def test_each_candidate_names_what_it_rests_on(tmp_path):
    p = dp.build(tmp_path)
    found = dpay.candidates(p, p.manuscript.chapters[6], _brief(p))
    assert 1 <= len(found) <= 3
    assert {c.kind for c in found} <= {"promise", "tension", "arc", "plot", "setup"}
    for c in found:
        assert c.rests_on and c.turns and c.moment
    assert any("David Balfour's page" in c.rests_on for c in found) or any(
        "tension" in c.rests_on or "promise" in c.rests_on for c in found)


def test_the_prompts_are_registered_per_tier():
    from src.ai import draft_prompts, prompt_bank  # noqa: F401
    assert prompt_bank.which("draft.interview", "small") != prompt_bank.which(
        "draft.interview", "large")
    assert "draft.payoff" in prompt_bank.jobs()


def test_the_interview_house_rules():
    from src.ai import house_rules
    lines = house_rules.lines("interview", "mid")
    text = " ".join(lines)
    assert "Do not write the chapter or its outline" in text and "Do not invent" in text
    chat = " ".join(house_rules.lines("chat", "mid"))
    assert "Do not write the chapter or its outline" not in chat
