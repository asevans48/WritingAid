"""A.57 (7 Dec, the writer): "the idea is to get to an organic conversation
before the beat is written … centered around the revision which is written
when the models questions are answered. the questions can be critical and
force an event revision or make the user think more deeply about what
they are doing."

Written before the code. Fake models only; the made-up project of
tests/drafting_project.py (chapter 7, four beats)."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402
from test_draft_chat import Host  # noqa: E402
from test_draft_engine import Writer  # noqa: E402

from src.ai import beat_talk as bt, talk  # noqa: E402
from src.ui import beat_draft_ui as bu, draft_chat as dc  # noqa: E402

TITLES = ["He wakes bound in the hold", "Mr. Riach tends him", "Bound for the Carolinas",
          "Moved to the forecastle"]


class Owner:
    pass


class Editor:
    """A Plot model that talks: each conversation prompt gets the next of
    ``steps`` (dicts), the last repeated."""

    def __init__(self, steps):
        self.steps, self.prompts, self.i = list(steps), [], 0

    def generate_text(self, prompt, system_prompt="", **kw):
        if "THE CONVERSATION SO FAR" not in prompt:
            return ""
        self.prompts.append(prompt)
        s = self.steps[min(self.i, len(self.steps) - 1)]
        self.i += 1
        return json.dumps(s)


ASK1 = {"change": "none", "settled": "", "ready": False,
        "question": "Riach tends him, but what does David want from him in this beat?"}
ASK2 = {"change": "none", "settled": "David wants to know where he is.", "ready": False,
        "question": "Then why does Riach answer at once? Would it be stronger if he refused?"}
READY = {"change": "none", "settled": "David wants to know where he is; Riach refuses, then "
                                      "relents for brandy.", "ready": True, "question": ""}


def _start(tmp_path, steps, tier="mid"):
    p = dp.build(tmp_path)
    ch = p.manuscript.chapters[6]
    w = Writer()
    host = Host(p, open_chapter=ch, writer=w)
    host.plot = Editor(steps)
    host.tier = lambda llm: tier
    owner = Owner()
    assert dc.route_host(owner, host, "write the chapter")
    host.click(host.offered[-1][1][0][0])                       # the recommended length
    return owner, host, p, ch, w


def _beat_prompts(w):
    return [pr for pr in w.prompts if "<- WRITE THIS" in pr]


def _titles(ch):
    return [e.text for e in sorted(ch.planning.events, key=lambda e: e.order)]


# ── A conversation, then the beat ────────────────────────────────────────

def test_the_editor_asks_one_question_at_a_time_and_writes_when_it_has_enough(tmp_path):
    owner, host, p, ch, w = _start(tmp_path, [ASK1, ASK2, READY, ASK1])
    lead = host.offered[-1][0]
    assert lead.startswith("Beat 1 of 4: “He wakes bound in the hold”")
    assert "what does David want from him" in lead
    assert [x for x, _f in host.offered[-1][1]] == ["Write it", "Write the rest without asking"]
    assert dc.route_host(owner, host, "To know where he is and who did this to him.")
    assert not _beat_prompts(w)                                  # not yet: another question
    assert "Would it be stronger if he refused?" in host.offered[-1][0]
    assert dc.route_host(owner, host, "Yes, he refuses until David offers him brandy.")
    pr = _beat_prompts(w)[0]                                     # now it is written
    assert "THE WRITER'S ANSWERS FOR THIS BEAT" in pr
    assert "Riach refuses, then relents for brandy" in pr        # what was settled
    assert "who did this to him" in pr and "offers him brandy" in pr   # the writer's words
    assert any(s.startswith("Writing beat 1:") for s in host.said)
    assert host.offered[-1][0].startswith("Beat 2 of 4:")        # the next beat's talk


def test_each_turn_is_given_the_whole_conversation(tmp_path):
    owner, host, p, ch, w = _start(tmp_path, [ASK1, ASK2, READY])
    dc.route_host(owner, host, "To know where he is.")
    second = host.plot.prompts[1]
    assert "what does David want from him" in second             # its own question
    assert "To know where he is." in second                      # the writer's reply
    assert "THE CHAPTER'S BEATS" in second and "He wakes bound in the hold" in second


def test_the_editor_is_told_to_be_critical():
    prompt = bt.prompt_for({"text": "A meeting", "description": "They meet."}, 0, 3,
                           "", [], most=4)
    low = prompt.lower()
    assert "earn" in low and "one question" in low and "never write the prose" in low
    assert "flatter" in low


@pytest.mark.parametrize("tier, most", [("small", 2), ("mid", 4), ("large", 6)])
def test_the_talk_ends_after_the_tiers_questions(tmp_path, tier, most):
    owner, host, p, ch, w = _start(tmp_path, [ASK1], tier=tier)
    for i in range(most + 2):
        if _beat_prompts(w):
            break
        dc.route_host(owner, host, f"Reply {i}.")
    assert len(_beat_prompts(w)) == 1
    asked = sum("<- WRITE THIS" not in x for x in host.plot.prompts[:most + 1])
    assert talk.MOST[tier] == most and asked <= most + 1


def test_write_it_typed_writes_with_what_is_settled_so_far(tmp_path):
    owner, host, p, ch, w = _start(tmp_path, [ASK1, ASK2, ASK2])
    dc.route_host(owner, host, "To know where he is.")
    assert dc.route_host(owner, host, "write it")
    pr = _beat_prompts(w)[0]
    assert "David wants to know where he is." in pr and "To know where he is." in pr


def test_the_link_write_it_mid_talk_writes_too(tmp_path):
    owner, host, p, ch, w = _start(tmp_path, [ASK1, ASK2])
    dc.route_host(owner, host, "To know where he is.")
    host.click("Write it")
    assert "To know where he is." in _beat_prompts(w)[0]


def test_write_the_rest_without_asking_mid_talk(tmp_path):
    owner, host, p, ch, w = _start(tmp_path, [ASK1, ASK2])
    dc.route_host(owner, host, "To know where he is.")
    host.click("Write the rest without asking")
    assert len(_beat_prompts(w)) == 4


# ── A question that forces the event to change ───────────────────────────

def test_a_reply_that_changes_the_event_goes_in_the_plan_and_the_talk_goes_on(tmp_path):
    change = {"change": "minor", "title": "He wakes bound in the hold",
              "description": "He wakes bound in the hold and counts the rats to stay calm.",
              "settled": "He counts the rats.", "ready": False,
              "question": "What does he hear first, before the rats?"}
    owner, host, p, ch, w = _start(tmp_path, [ASK1, change, READY])
    dc.route_host(owner, host, "He counts the rats to keep calm; that should be in the plan.")
    ev = sorted(ch.planning.events, key=lambda e: e.order)[0]
    assert "counts the rats" in ev.description
    assert any("Beat 1's plan now reads" in s for s in host.said)
    assert not _beat_prompts(w)
    assert "What does he hear first" in host.offered[-1][0]


def test_a_critical_question_that_ends_in_a_new_event(tmp_path):
    ask = {"change": "none", "settled": "", "ready": False,
           "question": "Nothing changes for David in this beat. Does it earn its place, or "
                       "should something happen to him here?"}
    major = {"change": "major", "title": "He tries the hatch",
             "description": "He works his hands free and tries the hatch; it is bolted, and "
                            "someone laughs above.",
             "settled": "He acts: he tries the hatch.", "ready": True, "question": ""}
    owner, host, p, ch, w = _start(tmp_path, [ask, major])
    dc.route_host(owner, host, "You're right, he should try the hatch and fail.")
    assert _titles(ch)[0] == "He tries the hatch"
    labels = [x for x, _f in host.offered[-1][1]]
    if labels and labels[0].startswith("Make it about "):
        host.click(labels[1])
    assert "He tries the hatch" in _beat_prompts(w)[0]


def test_a_critical_question_that_ends_in_a_deletion_asks_first(tmp_path):
    ask = {"change": "none", "settled": "", "ready": False,
           "question": "Beat 3 tells him what beat 2 already showed. Is it needed?"}
    delete = {"change": "delete", "settled": "", "ready": False, "question": ""}
    owner, host, p, ch, w = _start(tmp_path, [READY, READY, ask, delete])
    # beats 1 and 2: the editor has what it needs at once, and they are written
    assert len(_beat_prompts(w)) == 2
    assert host.offered[-1][0].startswith("Beat 3 of 4")
    dc.route_host(owner, host, "No, cut it.")
    assert [x for x, _f in host.offered[-1][1]] == list(bu.LINKS_DELETE)
    host.click("Delete it")
    assert _titles(ch) == TITLES[:2] + TITLES[3:]


# ── When the talk cannot be had, A.55's questions ────────────────────────

def test_a_talk_reply_that_cannot_be_read_falls_back_to_the_questions(tmp_path):
    owner, host, p, ch, w = _start(tmp_path, [{"nonsense": True}])
    lead = host.offered[-1][0]
    assert lead.startswith("Beat 1 of 4:") and lead.count("?") >= 1
    dc.route_host(owner, host, "He is proud.")
    assert "He is proud." in _beat_prompts(w)[0]                 # one answer, then written


@pytest.mark.parametrize("raw, ok", [
    (json.dumps(ASK1), True), (json.dumps(READY), True), ("no json at all", False),
    (json.dumps({"questions": ["a?"]}), False),
    (json.dumps({"change": "none", "ready": False, "question": ""}), True)])
def test_a_step_is_read_or_not(raw, ok):
    class M:
        def generate_text(self, *a, **k):
            return raw
    s = bt.step(M(), {"text": "A", "description": "B"}, 0, 2, "", [], most=4)
    assert (s is not None) is ok
    if s is not None and not s.question:
        assert s.ready                                           # nothing to ask: ready


def test_private_words_never_reach_the_talk():
    m = Editor([ASK1])
    bt.step(m, {"text": "The ledger", "description": "Ada reads Mr. Hale's ledger."}, 0, 3,
            "", [talk.Turn("writer", "Mr. Hale is away.")], most=4, private=["Mr. Hale"])
    assert m.prompts and all("Mr. Hale" not in pr for pr in m.prompts)


def test_a_novel_that_never_talks_saves_unchanged(tmp_path):
    p = dp.build(tmp_path)
    before = p.model_dump_json(exclude={"updated_at"})
    h = Host(p, open_chapter=p.manuscript.chapters[6])
    dc.route_host(Owner(), h, "write the chapter")
    h.click("Not now")
    assert p.model_dump_json(exclude={"updated_at"}) == before


@pytest.mark.parametrize("text, only", [
    ("That's enough, write it.", True), ("ok, go ahead", True), ("write it", True),
    ("Riach should write it down in his log and hide it.", False),
    ("He is ready to fight, and that's all he thinks of; the hatch must break.", False)])
def test_a_reply_that_only_says_to_write(text, only):
    assert bt.only_write(text) is only


def test_a_reply_that_only_says_to_write_is_never_read_as_a_change(tmp_path):
    repeat = {"change": "major", "title": "Something else", "description": "Another event.",
              "settled": "", "ready": True, "question": ""}
    owner, host, p, ch, w = _start(tmp_path, [ASK1, repeat])
    assert dc.route_host(owner, host, "That's enough, write it.")
    assert _titles(ch) == TITLES                                 # no change read
    assert "He wakes bound in the hold" in _beat_prompts(w)[0]


def test_the_last_beat_note_is_not_beside_the_plan():
    pr = bt.prompt_for({"text": "End", "description": "He sleeps."}, 2, 3, "", [], most=4)
    assert "THE PLAN FOR IT:\nHe sleeps.\n\n(This is the chapter's last beat" in pr
