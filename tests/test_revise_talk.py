"""A.33 (4 Dec): going over the critique. Fake models and none."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402

from src.ai import revise_notes as rn, revise_session as rs, revise_talk as rt  # noqa: E402


def _talk(tier="mid", session=None, **kw):
    text = dp.faulted_chapter()
    notes = rn.from_report(dp.critique_report(), dp.TITLES[4], text)
    return rt.Talk(notes, session, tier=tier, text=text, **kw)


class Fake:
    def __init__(self, reply="This line says it plainly."):
        self.prompts, self.reply = [], reply

    def generate_text(self, prompt, system_prompt="", **kw):
        self.prompts.append(prompt)
        return self.reply


def test_major_notes_first_and_round_sizes_by_tier():
    for tier, n in (("small", 2), ("mid", 3), ("large", 5)):
        t = _talk(tier)
        r = t.next_round()
        assert len(r.notes) == n
        assert all(x.weight == "major" for x in r.notes[:min(n, 5)] if x is not None)
    t = _talk("large")
    first = t.next_round().notes
    assert [x.weight for x in first] == ["major"] * 5


def test_every_reply_form_is_read():
    t = _talk("mid")
    r = t.next_round()
    a, b, c = r.notes
    t.read("1 yes, 2 no, 3 but keep the lantern")
    assert a.state == "taken" and b.state == "refused"
    assert c.state == "taken" and c.words == "but keep the lantern"
    r = t.next_round()
    x = r.notes[0]
    t.read("leave 1 for me")
    assert x.state == "left"
    t2 = _talk("mid")
    t2.next_round()
    t2.read("do all the major ones")
    assert all(n.state == "taken" for n in t2.notes if n.weight == "major" and n.found != "lost")
    t3 = _talk("mid")
    t3.next_round()
    t3.read("skip the rest")
    assert t3.done() and all(n.state == "left" for n in t3.notes)


def test_leave_and_not_that_one():
    t = _talk("small")
    r = t.next_round()
    t.read("1 leave it for me, 2 not that one")
    assert r.notes[0].state == "left" and r.notes[1].state == "refused"


def test_a_refused_note_is_never_offered_again_nor_planned():
    t = _talk("small")
    r = t.next_round()
    refused = r.notes[0]
    t.read("1 no, 2 yes")
    seen = []
    while True:
        r = t.next_round()
        if r is None:
            break
        seen += [n.id for n in r.notes]
        t.read("yes" if len(r.notes) == 1 else " , ".join(f"{i} yes" for i in r.numbers))
    assert refused.id not in seen
    assert refused not in t.plan_notes()


def test_the_model_never_takes_a_note():
    llm = Fake(reply="Yes, take this note. It is taken.")
    t = _talk("mid")
    t.next_round(llm)
    assert all(n.state == "open" for n in t.notes)
    assert llm.prompts


def test_the_writers_way_outranks_the_proposal():
    t = _talk("small")
    r = t.next_round()
    t.read("1 cut the whole line instead, 2 yes")
    n = r.notes[0]
    assert n.state == "taken" and n.words == "cut the whole line instead"


def test_a_question_leaves_the_note_open_and_names_the_passage():
    t = _talk("small")
    r = t.next_round()
    ans = t.read("1 why is this a problem?")
    assert r.notes[0].state == "open"
    assert ans[0].reply.startswith("In the passage “")
    llm = Fake("Because the tense slips.")
    t2 = _talk("small")
    t2.next_round()
    a = t2.read("1 why?", llm)[0]
    assert "(the model's reading)" in a.reply and "In the passage" in a.reply


def test_a_lost_note_is_said_and_cannot_be_taken():
    t = _talk("large")
    while True:
        r = t.next_round()
        lost = [n for n in (r.notes if r else []) if n.found == "lost"]
        if lost or r is None:
            break
        t.read(", ".join(f"{i} leave it for me" for i in r.numbers))
    assert lost
    i = next(k for k, v in r.numbers.items() if v == lost[0].id)
    assert "cannot be acted on" in r.words
    t.read(f"{i} yes")
    assert lost[0].state == "open" and lost[0] not in t.plan_notes()


def test_the_writers_own_note_joins_the_list_located():
    t = _talk()
    t.next_round()
    t.read('also cut "and suddenly a wave of dread washed over me"')
    mine = t.notes[-1]
    assert mine.by == "writer" and mine.state == "taken" and mine.found == "exact"
    assert mine in t.plan_notes()


def test_go_on_ends_with_the_open_notes_left_open():
    t = _talk()
    t.next_round()
    t.read("go on")
    assert t.done() and all(n.state == "open" for n in t.notes)
    assert t.plan_notes() == []


def test_the_session_holds_every_answer_after_each_round(tmp_path):
    s = rs.Session(chapter_id="ch5")
    t = _talk("small", session=s)
    r = t.next_round()
    t.read("1 yes, 2 no")
    kept = {d["id"]: d["state"] for d in s.notes}
    assert kept[r.notes[0].id] == "taken" and kept[r.notes[1].id] == "refused"
    assert s.stage == "talk"


def test_with_no_model_the_notes_are_read_out_as_they_are():
    t = _talk()
    r = t.next_round(None)
    assert r.notes[0].problem in r.words


def test_a_private_term_never_reaches_the_model():
    text = dp.faulted_chapter()
    notes = rn.from_report(dp.critique_report(), dp.TITLES[4], text)
    notes[0].problem += " " + dp.PRIVATE
    llm = Fake()
    t = rt.Talk(notes, None, tier="mid", text=text, private=[dp.PRIVATE])
    t.next_round(llm)
    t.read("1 why?", llm)
    assert llm.prompts and all(dp.PRIVATE not in p for p in llm.prompts)
