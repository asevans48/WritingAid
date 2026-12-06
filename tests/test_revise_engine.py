"""A.31 (4 Dec): the revision rules and the engine. Fake models, A.27's chapter."""

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402

from src.ai import revise_engine as re_, revise_notes as rn, revise_session as rs  # noqa: E402


def _k(s):
    return " ".join(s.split())


ORIGINALS = {_k(f["faulted"]): dp.original_paragraph(f) for f in dp.PLANTED}


def _passage_of(prompt):
    m = re.search(r"=== THE PASSAGE \(revise this\) ===\n(.*?)\n\n=== THE TEXT AFTER", prompt, re.S)
    return m.group(1) if m else ""


class Good:
    """Gives back Stevenson's paragraph for each faulted one."""

    def __init__(self, reply=None):
        self.prompts, self.systems, self.reply = [], [], reply

    def generate_text(self, prompt, system_prompt="", **kw):
        self.prompts.append(prompt)
        self.systems.append(system_prompt)
        if self.reply is not None:
            return self.reply(prompt) if callable(self.reply) else self.reply
        p = _passage_of(prompt)
        paras = re.split(r"\n\s*\n", p)
        return "\n\n".join(ORIGINALS.get(_k(x), x) for x in paras)


def _ready(tmp_path, kinds=None, llm=None, approve=True, **kw):
    p = dp.build(tmp_path, faulted=True)
    ch = p.manuscript.chapters[4]
    notes = rn.from_report(dp.critique_report(), dp.TITLES[4], ch.content)
    st = rs.Sessions(p.project_path)
    s = st.start(ch)
    s.set_notes(notes, rn.text_hash(ch.content))
    chosen = [n for n in notes if n.located and (kinds is None or any(
        k in n.quote for k in kinds))]
    s.set_plan([n.id for n in chosen])
    if approve:
        s.approve("Revise it")
    eng = re_.Engine(p, ch, s, llm=llm if llm is not None else Good(), tier="mid", **kw)
    return p, ch, s, st, eng, notes


def test_the_gate_refuses_with_no_plan_or_approval(tmp_path):
    p, ch, s, st, eng, notes = _ready(tmp_path, approve=False)
    rep = eng.run()
    assert rep.refused.startswith("I may not revise yet") and eng.requests == 0
    s.approve("yes")
    s.set_plan([])
    assert eng.run().refused


def test_passages_are_whole_paragraphs_and_touching_notes_share_one():
    text = "One para here.\n\nTwo para with the dog.\n\nThree para with the cat.\n\nFour."
    a = rn.locate(rn.Note(problem="x", quote="Two para with the dog", state="taken"), text)
    b = rn.locate(rn.Note(problem="y", quote="Three para with the cat", state="taken"), text)
    w = rn.Note(problem="the middle drags", state="taken", found="whole")
    plan = re_.plan([a, b, w], text)
    assert len(plan.passages) == 1
    ps = plan.passages[0]
    assert ps.text == "Two para with the dog.\n\nThree para with the cat."
    assert [n for n, _ in plan.left] == [w]
    assert "whole chapter" in plan.left[0][1]


def test_on_the_faulted_chapter_the_plan_is_eight_passages(tmp_path):
    p, ch, s, st, eng, notes = _ready(tmp_path)
    plan = re_.plan(s.note_list(), ch.content, taken=s.plan["notes"])
    # 8 planted + the misquoted one (paragraph 2): paragraphs 1, 2 and 3 touch and are one
    assert len(plan.passages) == 7
    assert len(plan.passages[0].notes) == 3
    for ps in plan.passages:
        assert ps.words <= re_.PASSAGE_WORDS
        assert ch.content[ps.start:ps.end] == ps.text


def test_a_good_revision_lands_as_a_new_draft_with_changes_pending(tmp_path):
    p, ch, s, st, eng, notes = _ready(tmp_path, kinds=["fourteen", "blows nearly",
                                                        "wave of dread"])
    rep = eng.run()
    assert len(rep.changed) == 3, rep.words()
    main_before = ch.content
    rev = re_.land(p, ch, rep, session=s, store=st, project_dir=tmp_path)
    assert rev is not None and ch.active_revision_number != rev.revision_number
    assert ch.content == main_before                      # the main draft untouched
    changes = s.change_list()
    assert len(changes) == 3 and all(c.state == "pending" for c in changes)
    assert all(c.notes for c in changes)
    assert s.drafts["revised"] == rev.revision_number and s.stage == "review"
    from src.data import drafted_text
    assert any(l.get("how") == "revision" for l in drafted_text.read(p).data.get("landings", []))
    assert rep.voice_before is not None and rep.voice_after is not None
    assert "Your voice: distance" in rep.words()


def test_a_version_that_changes_an_untouched_sentence_loses():
    old = "He sat. The sea was grey. A gull cried. She left the room."
    kept = re_.untouched_kept(old, "He sat. The sea was grey. A gull cried. She went out.",
                              [(len("He sat. The sea was grey. A gull cried. "), len(old))])
    changed = re_.untouched_kept(old, "He sat down. The sea was grey. A gull cried. She went.",
                                 [(len("He sat. The sea was grey. A gull cried. "), len(old))])
    assert kept == 1.0 and changed < 1.0
    a, b = re_.Version("a", untouched=kept), re_.Version("b", untouched=changed)
    assert min([b, a], key=lambda v: v.rank()) is a


def test_a_version_that_shifts_tense_is_rejected(tmp_path):
    present = (lambda prompt: _passage_of(prompt).replace("blew", "blows").replace(" was ", " is "))
    p, ch, s, st, eng, notes = _ready(tmp_path, kinds=["fourteen"], llm=Good())
    passage = re_.plan(s.note_list(), ch.content, taken=s.plan["notes"]).passages[0]
    # plainly present (two verbs changed in a short paragraph is too little to judge)
    bad = ("I have never known such pity as I feel now for that half-witted creature; it "
           "comes over me that the brig is little better than a hell upon the seas, and I am "
           "sick at heart, and I see it plain, and it is so.")
    v = eng.check(passage, bad)
    assert v.fixes, [str(f) for f in v.findings]


def test_cannot_leaves_the_passage_and_says_so(tmp_path):
    p, ch, s, st, eng, notes = _ready(tmp_path, kinds=["fourteen"],
                                      llm=Good(reply='{"cannot": "no age is known"}'))
    rep = eng.run()
    assert rep.changed == [] and rep.text == ch.content
    assert "no age is known" in rep.words()


def test_when_every_version_fails_the_passage_is_left(tmp_path):
    p, ch, s, st, eng, notes = _ready(tmp_path, kinds=["fourteen"],
                                      llm=Good(reply="Completely different words about a horse "
                                                     "named Bess who ran away."))
    rep = eng.run()
    assert rep.changed == [] and rep.text == ch.content
    assert "Left as it was" in rep.words()
    assert eng.requests == 3       # two versions the same, so no third (A.46 b), and one mend


def test_notes_the_app_can_measure_are_checked_as_met():
    n = rn.Note(problem="'Great' is used six times in one paragraph.", quote="a great man")
    old = "a great man. great. great. great. great. great."
    assert re_.note_met(n, old, "a fine man. great.")[0] is True
    assert re_.note_met(n, old, old)[0] is False
    stock = rn.Note(problem="A stock phrase.", quote="a wave of dread washed over me")
    assert re_.note_met(stock, "x", "He stood and thought.")[0] is True
    assert re_.note_met(stock, "x", "and a wave of dread washed over me")[0] is False
    assert re_.note_met(rn.Note(problem="It drags."), "x", "y")[0] is None


def test_the_writers_own_line_survives(tmp_path):
    line = "One thing with another, I made up my mind."
    p, ch, s, st, eng, notes = _ready(tmp_path, kinds=["wave of dread"], own_lines=[line])
    passage = re_.plan(s.note_list(), ch.content, taken=s.plan["notes"]).passages[0]
    assert line in passage.text.replace("\n", " ")
    v = eng.check(passage, passage.text.replace("One thing with another, I made up my mind.",
                                                "So I decided."))
    assert any(f.kind == "own_line" for f in v.fixes)
    assert line in eng.request(passage)


def test_a_private_term_never_reaches_a_request(tmp_path):
    p, ch, s, st, eng, notes = _ready(tmp_path, kinds=["fourteen"])
    from src.data import sources_store
    sources_store.add(p, "Harbour records", "person", reach=dp.PRIVATE, notes="x",
                      on_record=False)
    ch.content = ch.content.replace("I have never felt such pity",
                                    dp.PRIVATE + ". I have never felt such pity")
    eng2 = re_.Engine(p, ch, s, llm=Good(), tier="mid")
    eng2.text = ch.content
    s.set_notes(rn.from_report(dp.critique_report(), dp.TITLES[4], ch.content))
    s.set_plan([n.id for n in s.note_list() if "fourteen" in n.quote])
    s.approve("go")
    eng2.run()
    assert eng2.prompts and all(dp.PRIVATE not in x for x in eng2.prompts)


def test_the_request_holds_the_rules_by_tier_and_the_chapters_own_words_first(tmp_path):
    from src.ai import revise_prompts
    small = revise_prompts.system("revise.passage", "small", None, task="revise")
    large = revise_prompts.system("revise.passage", "large", None, task="revise")
    assert "Mend what the notes name" in small and "punctuation included" not in small
    assert "punctuation included" in large and "reads on from" in large
    p, ch, s, st, eng, notes = _ready(tmp_path, kinds=["fourteen"])
    passage = re_.plan(s.note_list(), ch.content, taken=s.plan["notes"]).passages[0]
    req = eng.request(passage)
    assert req.index("THIS CHAPTER IN THE WRITER'S OWN WORDS") < req.index("THE MANUSCRIPT'S VOICE")
    assert "do not change; write so the passage reads on from it" in req
    assert passage.text.strip() not in req.split("THE PASSAGE (revise this)")[0]


# ── Flow ──────────────────────────────────────────────────────────────

def _around(text, para):
    paras = re.split(r"\n\s*\n", text)
    return ("\n\n".join(paras[:para]), paras[para], "\n\n".join(paras[para + 1:]))


def test_the_flow_checks_are_quiet_on_stevensons_paragraphs_in_place():
    text = dp.chapter_text(5)
    for i in range(1, 40):
        before, p, after = _around(text, i)
        assert re_.flow(before, p, after, p) == []


def test_the_summary_seam_he_with_no_one_before_it():
    text = dp.faulted_chapter()
    f = next(x for x in dp.PLANTED if x["kind"] == "summary")
    before, old, after = _around(text, f["paragraph"])
    careless = "Bidding my uncle sit where he was, I went to open it. It was cold out."
    kinds = {x.kind for x in re_.flow(before, careless, after, old)}
    assert "pronoun" in kinds
    good = dp.original_paragraph(f)
    assert "pronoun" not in {x.kind for x in re_.flow(before, good, after, old)}


def test_a_but_whose_partner_was_cut():
    text = dp.faulted_chapter()
    f = next(x for x in dp.PLANTED if x["kind"] == "restates")
    before, old, after = _around(text, f["paragraph"])
    careless = old[old.index("But I was young"):]
    assert "connective" in {x.kind for x in re_.flow(before, careless, after, old)}
    good = dp.original_paragraph(f)
    assert "connective" not in {x.kind for x in re_.flow(before, good, after, old)}


def test_a_thing_referred_to_after_its_sentence_went():
    before = "He came home late."
    old = "He set the lantern on the step. Then he went in."
    after = "The lantern guttered and went out."
    new = "Then he went in."
    assert "dangling" in {x.kind for x in re_.flow(before, new, after, old)}


def test_a_restated_join_and_an_echo():
    before = "The rain had stopped by morning, and the road was dry and hard underfoot."
    old = "He walked to the village."
    new = ("The rain had stopped by morning and the road was dry and hard under his feet. "
           "He walked to the village.")
    assert "restated" in {x.kind for x in re_.flow(before, new, "", old)}
    old2 = "He walked on."
    new2 = "Presently he walked on."
    after2 = "Presently the inn came in sight."
    assert "echo" in {x.kind for x in re_.flow("", new2, after2, old2)}


def test_a_jump_in_rhythm_is_a_note_and_time_must_carry():
    before = "He ran. She ran. They ran."
    old = "He stopped. She waited."
    new = ("He stopped, and for a long while he stood in the road looking back the way they "
           "had come, as though the whole of his past were following.")
    f = re_.flow(before, new, "They went on.", old, spread=3.0)
    rhythm = [x for x in f if x.kind == "rhythm"]
    assert rhythm and rhythm[0].weight == "note"
    old_t = "They walked until evening."
    new_t = "They walked until morning."
    after_t = "In the evening they made camp."
    assert "time" in {x.kind for x in re_.flow("", new_t, after_t, old_t)}


def test_of_two_versions_the_one_with_no_flow_finding_wins():
    a = re_.Version("a", findings=[re_.Finding("echo", "x", "note")])
    b = re_.Version("b")
    assert min([a, b], key=lambda v: v.rank()) is b


def test_a_join_still_failing_after_the_whole_is_named(tmp_path):
    f = next(x for x in dp.PLANTED if x["kind"] == "summary")

    def careless(prompt):
        if "THE TWO SENTENCES" in prompt:
            return "It was cold. Nobody was there."
        return "Bidding my uncle sit where he was, I went to open it. It was cold out."

    llm = Good(reply=careless)
    p, ch, s, st, eng, notes = _ready(tmp_path, kinds=["Ransome by name"], llm=llm)
    # let the pronoun finding through the passage checks, to reach the joins
    eng.check = lambda passage, new: re_.Version(new)
    rep = eng.run()
    assert len(rep.changed) == 1
    assert sum(1 for x in llm.prompts if "THE TWO SENTENCES" in x) == 1
    assert "reads abruptly" in rep.words()


def test_stopping_keeps_the_passages_done_and_lands_nothing(tmp_path):
    calls = {"n": 0}

    def stop():
        calls["n"] += 1
        return calls["n"] > 2

    p, ch, s, st, eng, notes = _ready(tmp_path, should_stop=stop)
    rep = eng.run()
    assert rep.stopped and 0 < len(rep.done) < 9
    assert ch.active_revision_number == 1 and len(ch.revisions) <= 1
    assert "stopped when you asked" in rep.words()


def test_a_whole_chapter_note_is_left_for_the_writer(tmp_path):
    p, ch, s, st, eng, notes = _ready(tmp_path)
    whole = next(n for n in notes if n.found == "whole")
    s.set_plan(list(s.plan["notes"]) + [whole.id])
    s.approve("go")
    plan = re_.plan(s.note_list(), ch.content, taken=s.plan["notes"])
    assert any(n.id == whole.id for n, _ in plan.left)
    assert "Left for you" in re_.about_to_change(plan, ch.content)


def test_a_note_about_the_whole_paragraph_lets_every_sentence_change(tmp_path):
    """A.32 (4 Dec): the tags note asks for every tag; changing them all is
    not 'touching what no note named'."""
    p, ch, s, st, eng, notes = _ready(tmp_path, kinds=["he asked plaintively"])
    passage = re_.plan(s.note_list(), ch.content, taken=s.plan["notes"]).passages[0]
    f = next(x for x in dp.PLANTED if x["kind"] == "dialogue_tags")
    v = eng.check(passage, passage.text.replace(f["faulted"], dp.original_paragraph(f)))
    assert not [x for x in v.findings if x.kind == "untouched"], [str(x) for x in v.findings]
    n = passage.notes[0]
    ps, pe = re_.touched_span(n, passage)
    assert pe - ps > len(n.quote)
    plain = rn.Note(problem="One word is wrong.", quote=n.quote, start=n.start, end=n.end,
                    found="exact")
    assert re_.touched_span(plain, passage) == (n.start - passage.start, n.end - passage.start)


def test_a_hard_wrapped_chapter_unwrapped_by_the_model_is_not_a_voice_change(tmp_path):
    """5 Dec: the voice measure ends a sentence at every line break, so a
    hard-wrapped chapter whose passages came back unwrapped read as moved
    away from its writer. The warning measures both sides flat."""
    from src.ai import draft_voice as dv

    def unwrapped(prompt):
        paras = re.split(r"\n\s*\n", _passage_of(prompt))
        return "\n\n".join(" ".join(ORIGINALS.get(_k(x), x).split()) for x in paras)

    p, ch, s, st, eng, notes = _ready(tmp_path, llm=Good(unwrapped))
    assert "\nwintry" in ch.content or re.search(r"[^\n]\n[^\n]", ch.content)  # hard-wrapped
    rep = eng.run()
    assert rep.changed
    assert "away from your voice" not in rep.words()
    assert rep.voice_after.distance <= rep.voice_before.distance + 0.25
    own = eng.own().text
    text = ch.content
    flat_all = re.sub(r"(?<!\n)\n(?!\n)", " ", text)
    assert dv.measure(re_.flat(text), re_.flat(own)).distance == pytest.approx(
        dv.measure(re_.flat(flat_all), re_.flat(own)).distance)


def test_two_versions_the_same_end_the_asking(tmp_path):
    """A.46 (b), agreed 5 Dec: when two requests give the same words, a
    third is not sent; different words still get all three."""
    from src.ai import revise_engine as re_
    v = lambda t: re_.Version(t)
    assert re_.Engine._twice([v("a b"), v("a\nb")])
    assert not re_.Engine._twice([v("a b"), v("a c")])
    assert re_.Engine._twice([v("a b"), v("a c"), v("a  b")])
    assert not re_.Engine._twice([v("a b")])


def test_different_versions_still_get_three_requests(tmp_path):
    replies = iter(["Version one of the passage.", "Version two of the passage.",
                    "Version three of the passage.", "a mend"])

    class Varied(Good):
        def generate_text(self, *a, **k):
            return next(replies, "")
    p, ch, s, st, eng, notes = _ready(tmp_path, kinds=["fourteen"], llm=Varied())
    eng.run()
    assert eng.requests >= 3
