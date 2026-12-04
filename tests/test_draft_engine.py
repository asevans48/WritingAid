"""A.23 (4 Dec): the engine that writes the agreed outline. Fake models only."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402

from src.ai import draft_engine as de  # noqa: E402
from src.ai import draft_session as ds  # noqa: E402
from src.ai.draft_brief import brief_for  # noqa: E402


def _paras(n=12):
    text = dp.other_writer()           # not the writer's: their passages are in the voice brief
    ps = [p.strip() for p in re.split(r"\n\s*\n", text) if len(p.split()) > 40]
    return ps[:n]


class Writer:
    """A fake Writing model: a beat request gets prose, marked when asked;
    a revision gets ``revised`` (or the passage back)."""

    def __init__(self, *, revised=None, fail_at=None, drop=(), short=()):
        self.ps = _paras(30)
        self.i = 0
        self.prompts, self.systems = [], []
        self.revised = revised
        self.fail_at = fail_at
        self.drop, self.short = set(drop), set(short)
        self.beat_requests = 0

    def _prose(self, words=250):
        out = []
        while sum(len(p.split()) for p in out) < words:
            out.append(self.ps[self.i % len(self.ps)])
            self.i += 1
        return "\n\n".join(out)

    def generate_text(self, prompt, system_prompt="", **kw):
        self.prompts.append(prompt)
        self.systems.append(system_prompt)
        if "You revise one passage" in system_prompt or "You mend one passage" in system_prompt:
            if self.revised is not None:
                return self.revised
            return prompt.split("THE PASSAGE:\n", 1)[-1]
        if "Rewrite this one sentence" in prompt:
            return "x"
        self.beat_requests += 1
        marks = [int(n) for n in re.findall(r"\[\[beat (\d+)\]\]", prompt)]
        if marks:
            out = []
            for n in marks:
                if n in self.drop:
                    continue
                out.append(f"[[beat {n}]]\n" + (" ".join(self._prose(30).split()[:30]) if n in self.short
                                               else self._prose(250)))
            return "\n\n".join(out)
        m = re.search(r"Write beat (\d+) now", prompt)
        if m and self.fail_at is not None and int(m.group(1)) == self.fail_at:
            raise RuntimeError("the model failed")
        return self._prose(250)


def _beats():
    return [
        {"id": "b1", "text": "He wakes bound in the hold", "description": "Dark and pain.",
         "people": ["David Balfour"], "place": "The brig Covenant", "time": "night",
         "marks": ["setup"], "words": 250, "payoff": False, "outcome": "",
         "leaves": "the pain in his head"},
        {"id": "b2", "text": "Mr. Riach tends him", "description": "Riach dresses his head.",
         "people": ["David Balfour", "Mr. Riach"], "place": "The brig Covenant",
         "time": "night", "marks": ["complicates"], "words": 250, "payoff": False,
         "outcome": "", "end": "Mr. Riach leaves him"},
        {"id": "b3", "text": "Bound for the Carolinas", "description": "Riach tells him.",
         "people": ["David Balfour"], "place": "The brig Covenant", "time": "night",
         "marks": ["delivers"], "words": 250, "payoff": True, "outcome": ""},
    ]


def _ready(tmp_path, **faults):
    p = dp.build(tmp_path, **faults)
    ch = p.manuscript.chapters[6]
    store = ds.Sessions(p.project_path)
    s = store.start(p, ch)
    s.agree_payoff(dp.PAYOFFS["good"])
    s.agree_outline(_beats())
    s.approve("Write it")
    return p, ch, store, s


def _engine(p, ch, store, s, llm, **kw):
    kw.setdefault("versions", 1)
    kw.setdefault("tier", "mid")
    kw.setdefault("keep", store.save)
    return de.Engine(p, ch, s, llm=llm, **kw)


def test_no_outline_payoff_or_approval_no_draft(tmp_path):
    p = dp.build(tmp_path)
    ch = p.manuscript.chapters[6]
    s = ds.Sessions(p.project_path).start(p, ch)
    llm = Writer()
    rep = de.Engine(p, ch, s, llm=llm, versions=1).run()
    assert rep.refused.startswith("I may not draft yet") and not llm.prompts
    assert rep.words() == rep.refused


def test_the_running_record_after_each_beat(tmp_path):
    p, ch, store, s = _ready(tmp_path)
    seen = []
    eng = _engine(p, ch, store, s, Writer(),
                  keep=lambda: seen.append(dict(s.running)) or store.save())
    rep = eng.run()
    assert len(rep.done) == 3 and [r["done"] for r in seen[:3]] == [1, 2, 3]
    assert "Mr. Riach" in seen[1]["gone"]                     # he left at the end of beat 2
    assert seen[0]["setups"][0]["due"] == 2 and seen[2]["setups"][0]["paid"]
    assert s.stage == "review"
    back = ds.Sessions(p.project_path).for_chapter(ch.id)
    assert back.running["done"] == 3 and len(back.drafts) == 3


def test_so_far_checks_catch_their_faults(tmp_path):
    p, ch, store, s = _ready(tmp_path)
    eng = _engine(p, ch, store, s, Writer())
    eng.running.after(0, eng.beats, "David lay in the dark of the hold.", eng.names)
    eng.running.after(1, eng.beats, "Mr. Riach dressed his head and went away.", eng.names)
    # Someone who left is back.
    found = eng.check(2, "Mr. Riach came in at once and sat by him. " * 3)
    assert any(f.kind == "start_state" for f in found)
    # A setup due here and not paid.
    found = eng.check(2, "David slept, and the ship rolled on through the night. " * 3)
    assert any(f.kind == "setup_due" for f in found)
    # Running ahead of the payoff.
    eng2 = _engine(p, ch, store, s, Writer())
    eng2.beats[2]["outcome"] = "David learns the brig is bound for the Carolinas"
    found = eng2.check(0, "Then he learns the brig is bound for the Carolinas, and David "
                          "knows it.")
    assert any(f.kind == "runs_ahead" for f in found)


def test_a_failing_beat_is_revised_at_most_twice_and_the_best_kept(tmp_path):
    p, ch, store, s = _ready(tmp_path)
    worse = "It was suddenly a wave of dread. " * 40 + "And then"
    llm = Writer(revised=worse)
    eng = _engine(p, ch, store, s, llm)
    vs = eng.write_piece([0])[0]
    v = vs[0]
    revisions = sum(1 for sy in llm.systems if "You revise one passage" in sy)
    assert 1 <= revisions <= de.MAX_REVISIONS
    assert v.text != worse and worse in v.failed            # the worse try is kept aside


def test_finished_beats_are_kept_after_a_failure(tmp_path):
    p, ch, store, s = _ready(tmp_path)
    rep = _engine(p, ch, store, s, Writer(fail_at=3)).run()
    assert len(rep.done) == 2 and "gave nothing for beat 3" in rep.words()
    back = ds.Sessions(p.project_path).for_chapter(ch.id)
    assert [d["beat"] for d in back.drafts] == [0, 1] and back.running["done"] == 2
    # A new run goes on from beat 3 and keeps the first two.
    llm = Writer()
    rep2 = de.Engine(p, ch, back, llm=llm, versions=1).run()
    assert [d.index for d in rep2.done] == [0, 1, 2]
    assert llm.beat_requests == 1


def test_the_read_is_skipped_and_said_with_no_book_model(tmp_path):
    p, ch, store, s = _ready(tmp_path)
    rep = _engine(p, ch, store, s, Writer()).run()
    assert "continuity read was skipped" in rep.words()
    assert "This is a draft for you to revise." in rep.words()


def test_the_draft_lands_as_a_new_revision(tmp_path):
    p, ch, store, s = _ready(tmp_path)
    ch.content = "The writer's own start."
    undo = de.land(p, ch, "The drafted chapter.", project_dir=tmp_path)
    assert ch.content == "The drafted chapter."
    assert ch.revisions[-2].content == "The writer's own start."
    assert ch.revisions[-1].content == "The drafted chapter."
    from src.data import drafted_text
    assert drafted_text.read(p).data["landings"]
    undo()
    assert ch.content == "The writer's own start." and not ch.revisions


def test_an_empty_chapter_takes_the_text(tmp_path):
    p, ch, store, s = _ready(tmp_path)
    de.land(p, ch, "Fresh.")
    assert ch.content == "Fresh." and not ch.revisions


def test_carrying_back_makes_nothing_until_asked_and_undoes_in_one(tmp_path):
    from src.ai import draft_carry
    p, ch, store, s = _ready(tmp_path)
    s.outline["beats"][1]["marks"] = ["thread:Who was the elder brother?"]
    rep = _engine(p, ch, store, s, Writer()).run()
    before = (ch.planning.model_dump(), len(p.characters), len(p.story_memory))
    lines = draft_carry.offer(p, ch, s, rep, brief=brief_for(p, ch))
    assert (ch.planning.model_dump(), len(p.characters), len(p.story_memory)) == before
    keys = [l.key for l in lines]
    assert "threads" in keys
    text = draft_carry.words(lines)
    assert "Make the changes · Not now" in text
    made = draft_carry.make(p, ch, lines, text=rep.text)
    assert ch.planning.subplot_notes and made.done
    made.undo()
    assert ch.planning.model_dump() == before[0]


def test_a_private_term_never_reaches_a_request(tmp_path):
    p, ch, store, s = _ready(tmp_path, private_term=True)
    s.answer("anything_else", "Anything else?", "Check the Harbour records for the brig.")
    llm = Writer()
    _engine(p, ch, store, s, llm).run()
    assert llm.prompts and not any("Harbour records" in x for x in llm.prompts)


def test_a_scene_is_split_at_its_marks_and_each_beat_checked(tmp_path):
    p, ch, store, s = _ready(tmp_path)
    llm = Writer()
    eng = _engine(p, ch, store, s, llm, tier="large", piece="scene")
    assert eng.piece == "scene"
    rep = eng.run()
    assert llm.beat_requests == 1                       # one request for the three beats
    assert len(rep.done) == 3 and all(d.text for d in rep.done)
    assert "[[beat" not in rep.text


def test_a_short_piece_is_finished_beat_by_beat(tmp_path):
    p, ch, store, s = _ready(tmp_path)
    llm = Writer(drop={2}, short={3})
    rep = _engine(p, ch, store, s, llm, tier="large", piece="scene").run()
    assert llm.beat_requests == 3                       # the scene, then beats 2 and 3 alone
    assert len(rep.done) == 3


def test_versions_follow_the_same_beat_and_the_next_holds_only_the_accepted(tmp_path):
    p, ch, store, s = _ready(tmp_path)
    picked = []

    def choose(k, versions):
        assert len(versions) == 2
        picked.append(versions[1].text)
        return versions[1].text, "chosen"
    llm = Writer()
    eng = _engine(p, ch, store, s, llm, versions=2, choose=choose)
    eng.run()
    beat1 = [x for x in llm.prompts if "Write beat 1 now" in x]
    assert len(beat1) == 2
    assert all("BEAT 1: He wakes bound in the hold" in x for x in beat1)
    beat2 = [x for x in llm.prompts if "Write beat 2 now" in x][0]
    first = picked[0].split()
    assert " ".join(first[-20:]) in beat2
    other = [v for v in s.drafts[0]["versions"] if v != picked[0]][0]
    assert " ".join(other.split()[-20:]) not in beat2


def test_the_writers_own_lines_go_in_word_for_word(tmp_path):
    p, ch, store, s = _ready(tmp_path)
    s.lines = {"b2": ["“Ye'll be the better of a dram,” said Riach."]}
    llm = Writer()
    _engine(p, ch, store, s, llm).run()
    beat2 = [x for x in llm.prompts if "Write beat 2 now" in x][0]
    assert "“Ye'll be the better of a dram,” said Riach." in beat2


def test_house_rules_for_the_beat():
    from src.ai import draft_prompts, house_rules  # noqa: F401
    text = house_rules.with_rules("x", "long_form", "mid", None)
    assert "Write this beat and stop where the outline ends it" in text
    assert "Keep every fact, place, time and object" in text


# ── Habits ────────────────────────────────────────────────────────────

def test_a_habit_seen_four_times_is_not_offered_and_five_is(tmp_path):
    from src.ai import draft_habits as dh
    p = dp.build(tmp_path)
    orig = ("He began to walk to the door. The night was cold and long.\n\n"
            "She began to speak at last. The wind rose over the hill.")
    acc = ("He walked to the door. The night was cold and long.\n\n"
           "She spoke at last. The wind rose over the hill.")
    for n in range(4):
        dh.record(p, "ch7", f"beat {n}", orig, acc)
    assert not dh.to_offer(p)
    dh.record(p, "ch7", "beat 5", orig, acc)
    offered = dh.to_offer(p)
    assert "replaced:began to" in [h.key for h in offered]
    assert "you replaced “began to” 10 times" in dh.offer_words(offered)
    assert "Keep as rules · Show me · Not rules" in dh.offer_words(offered)
    assert dh.as_rules(p) == []                          # not a rule until kept
    dh.keep(p, [h for h in offered if h.key == "replaced:began to"])
    assert dh.as_rules(p) == ["Do not write “began to”."]
    assert "replaced:began to" not in [h.key for h in dh.to_offer(p)]
    assert dh.drop(p, "began to") and dh.as_rules(p) == []


def test_not_rules_is_remembered(tmp_path):
    from src.ai import draft_habits as dh
    p = dp.build(tmp_path)
    for n in range(5):
        dh.record(p, "ch7", f"b{n}", "One. Two three four five six.\n\nSeven eight. Nine ten "
                  "eleven twelve.", "One.\n\nSeven eight.")
    offered = dh.to_offer(p)
    assert offered
    dh.said_no(p, offered)
    assert not dh.to_offer(p) and dh.as_rules(p) == []


def test_split_marked():
    got = de.split_marked("[[beat 2]]\nA.\n\n[[beat 3]]\nB.", [2, 3])
    assert got == {2: "A.", 3: "B."}
    assert de.split_marked("Just prose.", [4]) == {4: "Just prose."}
    assert de.split_marked("[[beat 2]]\nA.", [2, 3]) == {2: "A.", 3: ""}


def test_a_beat_at_a_time_on_every_tier_as_a19_measured(tmp_path):
    p, ch, store, s = _ready(tmp_path)
    for tier in ("small", "mid", "large", "frontier"):
        assert _engine(p, ch, store, s, Writer(), tier=tier).piece == "beat", tier


def test_the_voice_alone_never_asks_for_a_revision(tmp_path):
    """A.19: rewriting toward the voice moved beats away from it."""
    p, ch, store, s = _ready(tmp_path)
    llm = Writer(revised="x " * 300)
    eng = _engine(p, ch, store, s, llm)
    from src.ai import draft_checks
    voice_only = de.Version("Some prose.", [draft_checks.Finding("voice", "fix", "",
                                                                 "Bring it to the voice.")], 3.0)
    assert eng.revise(0, voice_only) is voice_only
    assert not any("You revise one passage" in sy for sy in llm.systems)


def test_a_long_abstract_outcome_is_a_note_not_a_fix():
    """A.25: matching words cannot judge "David gains a little trust …"."""
    from src.ai import draft_checks as dc
    long = ("David gains a little comfort and a little trust in Mr. Riach, and learns enough "
            "to ask the question that will bring the truth")
    short = "David knows he was sold and is bound for the Carolinas"
    assert dc._weight_for(long) == dc.NOTE and dc._weight_for(short) == dc.FIX
    found = dc.check("The sea ran grey. Nobody spoke.",
                     beat=dc.Beat(title="x", description="", outcome=long))
    assert all(f.weight == dc.NOTE for f in found if f.kind in ("beat_outcome", "end_state"))


def test_a_report_does_not_list_the_voice_as_failing():
    from src.ai import draft_checks as dc
    rep = de.Report(beats=1, done=[de.Done(0, "x", "Text.", "app", [], [
        dc.Finding("voice", dc.FIX, "", "Bring it to the writer's voice.")])])
    assert "Every beat passed the checks." in rep.words()
