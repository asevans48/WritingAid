"""A.22 (4 Dec): ideas, the outline and the approval. Fake models only."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402

from src.ai import draft_engine as de  # noqa: E402
from src.ai import draft_ideas as di  # noqa: E402
from src.ai import draft_session as ds  # noqa: E402
from src.ai.draft_brief import brief_for  # noqa: E402


class Fake:
    """Answers each call with the next reply; keeps the prompts."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.prompts = []
        self.systems = []

    def generate_text(self, prompt, system_prompt="", **kw):
        self.prompts.append(prompt)
        self.systems.append(system_prompt)
        r = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        return r if isinstance(r, str) else json.dumps(r)


GOOD = {"kind": "subtext", "text": "Ransome boasts of life aboard while hiding the scars on "
        "his arms; David sees them only when he is moved forward.",
        "rests_on": "Ransome", "serves": "the payoff: what becomes of boys at sea"}


def _setup(tmp_path, **faults):
    p = dp.build(tmp_path, **faults)
    ch = p.manuscript.chapters[6]
    store = ds.Sessions(p.project_path)
    s = store.start(p, ch)
    return p, ch, brief_for(p, ch), store, s


# ── Ideas ──────────────────────────────────────────────────────────────

def test_an_unfit_idea_is_dropped_and_not_replaced(tmp_path):
    p, ch, brief, store, s = _setup(tmp_path, dead_in_plan=True)
    ideas = [GOOD,
             {"kind": "reversal", "text": "Uncle Ebenezer takes David to the Queensferry and "
              "they walk to the Hawes Inn.", "rests_on": "chapter 6", "serves": "the plot"},
             {"kind": "complication", "text": "David overhears the captain and Mr. Riach "
              "plotting at the cabin door.", "rests_on": "Captain Elias Hoseason",
              "serves": "the payoff"},
             {"kind": "unused", "text": "Jennet Clouston is waiting on the deck to curse him "
              "again.", "rests_on": "Jennet Clouston", "serves": "the curse thread"},
             {"kind": "image", "text": "A brass compass that will not settle.", "rests_on": "",
              "serves": "the payoff"},
             {"kind": "staging", "text": "The lighthouse keeper's diary falls open at the "
              "page about slaves.", "rests_on": "the lighthouse keeper's diary",
              "serves": "the payoff"}]
    llm = Fake({"ideas": ideas})
    offer = di.for_chapter(llm, brief, s, tier="large")
    assert [i.text for i in offer.ideas] == [GOOD["text"]]
    why = {d.text[:20]: w for d, w in offer.dropped}
    assert "the story has done this" in why["Uncle Ebenezer takes"]
    assert "worn device" in why["David overhears the "]
    assert "dead" in why["Jennet Clouston is w"]
    assert why["A brass compass that"] == "it rests on nothing"
    assert "not in the project" in why["The lighthouse keepe"]
    assert "ideas" in llm.systems[0] and "An idea is an offer" in llm.systems[0]
    # Offered ideas are kept so they are not offered again.
    assert [i["text"] for i in s.ideas] == [GOOD["text"]]
    again = di.for_chapter(Fake({"ideas": [GOOD]}), brief, s, tier="large")
    assert not again.ideas and "the story has done this" in again.dropped[0][1]


def test_one_idea_of_a_kind_and_new_names_are_listed(tmp_path):
    p, ch, brief, store, s = _setup(tmp_path)
    second = dict(GOOD, text="Mr. Riach will not say what happened to the last cabin boy, "
                             "and Tom Gimlet the cook laughs.", rests_on="Mr. Riach")
    other = dict(second, kind="complication")
    offer = di.for_chapter(Fake({"ideas": [GOOD, second, other]}), brief, s, tier="large")
    assert [i.kind for i in offer.ideas] == ["subtext", "complication"]
    assert offer.dropped[0][1] == "a second of the same kind"
    assert "Tom Gimlet" in offer.ideas[1].adds
    shown = offer.words()
    assert "This would add: Tom Gimlet" in shown and "Use 1 · Use 2 · None of these · More" in shown


def test_a_worn_device_the_project_uses_may_be_offered(tmp_path):
    p, ch, brief, store, s = _setup(tmp_path)
    assert di.worn("He overhears them at the door.", p) == "the overheard conversation"
    p.story_planning.main_plot += " David overhears his uncle's plan."
    assert di.worn("He overhears them at the door.", p) == ""


def test_an_idea_not_taken_never_reaches_the_outline(tmp_path):
    p, ch, brief, store, s = _setup(tmp_path)
    second = dict(GOOD, kind="image", text="The lantern swinging over the hold marks the "
                  "hours David cannot count.", rests_on="The brig Covenant")
    offer = di.for_chapter(Fake({"ideas": [GOOD, second]}), brief, s, tier="large")
    assert len(offer.ideas) == 2
    verb, n, how = di.read_choice("the second, but he counts by the bells", offer)
    assert (verb, n, how) == ("use", 1, "he counts by the bells")
    di.take(s, offer.ideas[n], how)
    llm = Fake({"beats": [{"title": "He wakes", "happens": "The lantern swinging."}]})
    de.outline(llm, brief, s, tier="large")
    assert "The lantern swinging over the hold" in llm.prompts[0]
    assert "Ransome boasts" not in llm.prompts[0]
    assert "IDEAS THE WRITER TOOK" in llm.prompts[0]


def test_read_choice(tmp_path):
    offer = di.Offer([di.Idea("a"), di.Idea("b"), di.Idea("c")])
    assert di.read_choice("None of these", offer)[0] == "none"
    assert di.read_choice("use 3", offer)[:2] == ("use", 2)
    assert di.read_choice("more like the first", offer)[:2] == ("more", 0)
    assert di.read_choice("more", offer)[:2] == ("more", None)
    assert di.read_choice("the last one", offer)[:2] == ("use", 2)
    assert di.wants_ideas("Give me ideas") and di.wants_ideas("more like the second")
    assert not di.wants_ideas("He had an idea of the sea")


def test_a_no_to_ideas_is_remembered(tmp_path):
    p, ch, brief, store, s = _setup(tmp_path)
    assert di.may_offer(s)
    di.decline(s)
    store.save()
    back = ds.Sessions(p.project_path).for_chapter(ch.id)
    assert not di.may_offer(back)


def test_no_model_no_chapter_ideas_but_the_story_findings(tmp_path):
    p, ch, brief, store, s = _setup(tmp_path)
    offer = di.for_chapter(None, brief, s)
    assert not offer.ideas and "need a model" in offer.words()
    story = di.for_story(p, ch, None, s, brief=brief)
    words = story.words()
    assert story.ideas and "Who was the elder brother?" in words
    assert all(i.finding for i in story.ideas) and len(story.ideas) <= 3
    # Not offered twice.
    assert not any(i.finding == story.ideas[0].finding
                   for i in di.for_story(p, ch, None, s, brief=brief).ideas)


def test_story_findings_name_what_they_found(tmp_path):
    from src.models.project import CharacterTension
    p, ch, brief, store, s = _setup(tmp_path)
    p.story_planning.tensions.append(CharacterTension(
        id="t2", title="Mr. Campbell's doubts", characters_involved=["Mr. Campbell"],
        stakes="whether David was wise to go", current_state="open"))
    found = {f.key.split(":")[0]: f.words for f in di.story_findings(p, ch)}
    assert found["subplot"] == "No chapter has touched the subplot “Who was the elder brother?” yet."
    assert "Mr. Campbell's doubts" in found["tension"]
    # David and his uncle are in every recent chapter: not quiet.
    assert not any("David and his uncle" in w for w in found.values())
    assert "<built-in" not in " ".join(found.values())


# ── The outline ───────────────────────────────────────────────────────

def _agreed_payoff(s):
    s.agree_payoff(dp.PAYOFFS["good"])


def test_a_chapter_with_beats_is_still_asked_for_agreement(tmp_path):
    p, ch, brief, store, s = _setup(tmp_path)
    _agreed_payoff(s)
    out = de.outline(None, brief, s)
    assert out.from_plan and [b["text"] for b in out.beats[:4]] == [
        "He wakes bound in the hold", "Mr. Riach tends him", "Bound for the Carolinas",
        "Moved to the forecastle"]
    assert not s.may_draft()[0] and "Use this outline · Change it · Stop here" in out.words()
    assert any(b.get("payoff") for b in out.beats)               # the moment found in beat 3
    de.agree(s, out.beats)
    assert s.outline["agreed"]


def _beats(**over):
    base = [
        {"title": "He wakes bound in the hold", "happens": "Dark and pain; he knows he is at "
         "sea.", "who": ["David Balfour"], "where": "The brig Covenant", "when": "night",
         "work": "setup", "end": "David awake in the hold", "words": 700},
        {"title": "Mr. Riach tends him", "happens": "Riach dresses his head and speaks kindly.",
         "who": ["David Balfour", "Mr. Riach"], "where": "The brig Covenant", "when": "morning",
         "work": "complicates", "end": "David knows he is at sea", "words": 700},
        {"title": "Bound for the Carolinas", "happens": "Mr. Riach tells him the brig is bound "
         "for the Carolinas and what becomes of boys sold there.", "who": ["David Balfour",
         "Mr. Riach"], "where": "The brig Covenant", "when": "afternoon", "work": "delivers",
         "payoff": True, "end": "David knows he was sold", "words": 900},
        {"title": "Moved to the forecastle", "happens": "He is moved forward and meets the crew "
         "and Ransome; whether he can get free of the ship is open.",
         "outcome": "David knows he was sold to the ship and is bound for slavery in the "
         "Carolinas", "who": ["David Balfour", "Ransome"], "where": "The brig Covenant",
         "when": "evening", "work": "thread:the crew", "words": 700},
    ]
    for i, b in over.items():
        base[int(i[1:])].update(b)
    return [de.beat_from(b, i) for i, b in enumerate(base)]


def _kinds(found):
    return {f.rule for f in found}


def test_a_good_outline_passes(tmp_path):
    p, ch, brief, store, s = _setup(tmp_path)
    _agreed_payoff(s)
    s.answer("length", "How long?", "about 3,000 words")
    assert de.check_outline(_beats(), brief, s) == []


def test_each_outline_check_catches_its_fault(tmp_path):
    p, ch, brief, store, s = _setup(tmp_path)
    _agreed_payoff(s)
    s.answer("length", "How long?", "about 3,000 words")
    s.answer("who", "Who is in it?", "David Balfour, Mr. Riach, Captain Elias Hoseason")
    assert "answers" in _kinds(de.check_outline(_beats(), brief, s))
    s.answer("who", "Who is in it?", "David Balfour, Mr. Riach")
    di.take(s, di.Idea("The lantern swinging over the hold marks the hours", rests_on="x",
                       serves="y"))
    assert "ideas" in _kinds(de.check_outline(_beats(), brief, s))
    s.ideas.clear()
    s.answers = [a for a in s.answers if not a["key"].startswith("idea_")]
    # Payoff rules: no beat delivers.
    assert "shown" in _kinds(de.check_outline(_beats(b2={"work": "setup", "payoff": False}),
                                              brief, s))
    # A person who left is back without a word.
    found = de.check_outline(_beats(b1={"end": "Riach leaves him"},
                                    b2={"who": ["David Balfour", "Mr. Riach"],
                                        "start": "after Riach left"}), brief, s)
    assert "state" in _kinds(found)
    # Time runs back.
    assert "time" in _kinds(de.check_outline(_beats(b3={"when": "dawn"}), brief, s))
    # A person the project does not hold.
    found = de.check_outline(_beats(b1={"who": ["David Balfour", "Tom Gimlet"]}), brief, s)
    assert any(f.rule == "names" and "Tom Gimlet" in f.words for f in found)
    s.answer("anything_else", "Anything else?", "There is a cook, Tom Gimlet.")
    assert "names" not in _kinds(de.check_outline(_beats(b1={"who": ["David Balfour",
                                                                    "Tom Gimlet"]}), brief, s))
    # The ending is not reached.
    found = de.check_outline(_beats(b2={"title": "The doctor's talk", "happens": "Riach talks of "
                                        "the weather.", "end": "Riach goes up on deck"},
                                    b3={"outcome": "The crew sing.", "happens": "They sing."}),
                             brief, s)
    assert "ending" in _kinds(found)
    # A ticked beat of an earlier chapter repeated.
    found = de.check_outline(_beats(b0={"title": "Uncle Ebenezer takes David to the Queensferry",
                                        "happens": "They walk to the Hawes Inn."}), brief, s)
    assert "repeats" in _kinds(found)
    # The words do not add up.
    assert "length" in _kinds(de.check_outline(_beats(b3={"words": 4000}), brief, s))


def test_a_failing_outline_goes_back_once_and_what_fails_is_a_note(tmp_path):
    p, ch, brief, store, s = _setup(tmp_path)
    _agreed_payoff(s)
    bad = {"beats": [{"title": b["text"], "happens": b["description"], "who": b["people"],
                      "where": b["place"], "work": ",".join(b["marks"]), "payoff": b["payoff"],
                      "words": b["words"]} for b in _beats(b1={"who": ["Tom Gimlet"]})]}
    llm = Fake(bad, bad)
    out = de.outline(llm, brief, s, tier="large")
    assert len(llm.prompts) == 2 and "WHAT FAILED LAST TIME" in llm.prompts[1]
    assert "Tom Gimlet is not in the project" in llm.prompts[1]
    assert "Note: Tom Gimlet is not in the project" in out.words()


def test_the_plan_beats_are_kept_or_the_drop_is_said(tmp_path):
    p, ch, brief, store, s = _setup(tmp_path)
    _agreed_payoff(s)
    two = {"beats": [{"title": "He wakes bound in the hold", "happens": "x", "work": "setup"},
                     {"title": "Riach tells him", "happens": "y", "payoff": True}]}
    out = de.outline(Fake(two), brief, s)
    assert any(f.rule == "kept" and "Moved to the forecastle" in f.words for f in out.findings)


def test_plain_changes_in_words(tmp_path):
    beats = _beats()
    swapped = de.apply_change(beats, "swap 2 and 3")
    assert [b["text"] for b in swapped][1:3] == ["Bound for the Carolinas", "Mr. Riach tends him"]
    cut = de.apply_change(beats, "cut the forecastle")
    assert len(cut) == 3 and all("forecastle" not in b["text"] for b in cut)
    assert len(de.apply_change(beats, "cut 1")) == 3
    assert de.apply_change(beats, "she should lose the argument") is None


def test_use_this_outline_replaces_the_beats_with_one_undo(tmp_path):
    from src.ai import chat_reach, plan_changes
    p, ch, brief, store, s = _setup(tmp_path)
    beats = _beats()[:2] + [de.beat_from({"title": "A new beat", "happens": "z"})]
    data = de.plan_data(beats)
    assert plan_changes.overwrites(ch.planning, data) == 2
    before = [(e.id, e.text) for e in ch.planning.events]
    change = chat_reach.update_chapter_plan(ch, data)
    assert [e.text for e in ch.planning.events] == [
        "He wakes bound in the hold", "Mr. Riach tends him", "A new beat"]
    assert ch.planning.events[0].id == "b1"                       # kept its id
    change.undo()
    assert [(e.id, e.text) for e in ch.planning.events] == before


# ── Approval ──────────────────────────────────────────────────────────

def test_the_approval_says_what_the_session_holds(tmp_path):
    p, ch, brief, store, s = _setup(tmp_path)
    _agreed_payoff(s)
    beats = _beats()
    de.agree(s, beats)
    di.take(s, di.Idea("The lantern marks the hours", rests_on="the brig", serves="the payoff"))
    s.assumptions.append("the time: the next morning")
    s.issues.append({"key": "pov", "what": "no point of view set before", "how": "go on anyway"})
    from src.data import drafted_text
    ready = drafted_text.voice_ready(p)
    text = de.about_to_write(brief, s, models=[("Writing", "gemma-4")], local=True, tier="mid",
                             own=ready)
    for want in ("What I am about to write:", "Chapter 7", "through David Balfour's eyes",
                 "about 3,000 words", "The payoff: David goes from trusting", "(beat 3)",
                 "1. He wakes bound in the hold", "The lantern marks the hours",
                 "The voice: measured from", "What I am assuming: the time: the next morning",
                 "Issues you passed: no point of view set before", "Writing: gemma-4",
                 "minutes on this computer", "a new revision of the chapter",
                 "I'll choose each beat · Choose for me, I'll review after",
                 "Write it · Change something · Not yet"):
        assert want in text, want


def test_the_approval_is_asked_again_after_a_change(tmp_path):
    p, ch, brief, store, s = _setup(tmp_path)
    _agreed_payoff(s)
    de.agree(s, _beats())
    assert de.approval_wanted(s)
    s.approve("Write it")
    assert not de.approval_wanted(s) and s.may_draft()[0]
    de.agree(s, de.apply_change(_beats(), "swap 1 and 2"))
    assert de.approval_wanted(s) and not s.may_draft()[0]


def test_go_ahead_only_answers_the_approval(tmp_path):
    p, ch, brief, store, s = _setup(tmp_path)
    s.go_to("outline")
    assert not de.is_go_ahead("go ahead", s)
    s.stage = "approval"
    assert de.is_go_ahead("go ahead", s) and de.is_go_ahead("Write it", s)
    assert not de.is_go_ahead("don't do it", s)


def test_no_model_outline_from_the_answers(tmp_path):
    p, ch, brief, store, s = _setup(tmp_path)
    ch.planning.events = []
    _agreed_payoff(s)
    s.answer("what_happens", "What happens?", "David wakes at sea and learns where he is bound.")
    out = de.outline(None, brief, s)
    assert [b["text"] for b in out.beats] == ["The start", "The payoff", "Where it ends"]
    assert out.beats[1]["payoff"] and out.proposed


def test_prompts_and_rule_are_registered():
    from src.ai import house_rules, prompt_bank
    from src.ai import draft_prompts  # noqa: F401  (registers the jobs)
    assert "draft.ideas" in prompt_bank.jobs()
    assert "draft.outline" in prompt_bank.jobs()
    assert "An idea is an offer" in house_rules.with_rules("x", "ideas", "mid", None)
    assert "An idea is an offer" in house_rules.with_rules("x", "interview", "small", None)


def test_a_part_of_a_known_place_and_an_ending_after_the_payoff(tmp_path):
    """A.25: "the hold of the Covenant" is the brig; the ending may be
    reached at the payoff's beat with a beat after it."""
    p, ch, brief, store, s = _setup(tmp_path)
    _agreed_payoff(s)
    s.answer("length", "How long?", "about 3,000 words")
    found = de.check_outline(_beats(b0={"where": "the hold of the Covenant"},
                                    b3={"outcome": "David meets the crew"}), brief, s)
    assert "names" not in _kinds(found) and "ending" not in _kinds(found)
    found = de.check_outline(_beats(b1={"who": ["David Balfour", "Mrs. Riach"]}), brief, s)
    assert "names" in _kinds(found)
