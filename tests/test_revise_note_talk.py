"""A.58 (7 Dec, the writer): "we want an organic conversation centered
around the revision which is written when the models questions are
answered. the questions can be critical and force an event revision or
make the user think more deeply about what they are doing."

Written before the code. Fake models only; the made-up faulted chapter 5
of tests/drafting_project.py and its critique (eleven notes, five major,
the pistol's lost)."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402
from test_revise_chat import Owner, Stand, click, _say  # noqa: E402

from src.ai import beat_context as bx, revise_note_talk as rnt, revise_notes as rn  # noqa: E402
from src.ai import revise_session as rs, talk  # noqa: E402


@pytest.fixture(autouse=True)
def _fresh():
    rs.forget_stores()
    yield
    rs.forget_stores()


class Scripted:
    """The Critique model: gives each step in turn, then asks a plain
    question; records every prompt."""

    def __init__(self, steps):
        self.steps = list(steps)
        self.prompts, self.systems = [], []

    def generate_text(self, prompt, system_prompt="", **kw):
        self.prompts.append(prompt)
        self.systems.append(system_prompt)
        if self.steps:
            s = self.steps.pop(0)
            return s if isinstance(s, str) else json.dumps(s)
        return json.dumps(ASK)


ASK = {"state": "open", "settled": "", "ready": False,
       "question": "What is the boy's arrival meant to do to David?"}
CRIT = dict(ASK, critique="The note holds: the arrival is summary, and the boy's page "
                          "makes him a liar worth showing.")
TAKEN = {"state": "taken", "settled": "show him on the step; he lies at once", "ready": True,
         "question": ""}
REFUSED = {"state": "refused", "settled": "", "ready": True, "question": ""}
PUSH = dict(REFUSED, push_back="Told in summary, the boy never gets to lie to David's face, "
                               "and the lie is what the next chapter turns on. Still no?")
LEFT = {"state": "left", "settled": "", "ready": True, "question": ""}
RESHAPED = {"state": "reshaped", "fix": "Give the boy one line of his own at the door, and "
                                        "keep the rest in summary.", "settled": "",
            "ready": True, "question": ""}


def _start(tmp_path, steps, tier="mid", **kw):
    p = dp.build(tmp_path, faulted=True)
    ch = p.manuscript.chapters[4]
    host = Stand(p, ch, report=dp.critique_report(), **kw)
    if kw.get("critic", True):
        host._critic = Scripted(steps)
    host.tier = lambda llm: tier
    owner = Owner()
    _say(owner, host, "go over the critique with me")
    click(host, "Start")
    if kw.get("critic", True):
        click(host, "Run it")
    flow = owner._revise_flows["c1"]
    return p, ch, host, owner, flow


def _first(flow):
    return rn.order(flow.talk.notes)[0]


def _talk_prompts(host):
    return [x for x in host._critic.prompts if "THE NOTE (" in x]


# ── One note at a time ───────────────────────────────────────────────────

def test_one_note_at_a_time_major_first_with_one_question(tmp_path):
    p, ch, host, owner, flow = _start(tmp_path, [CRIT])
    assert flow.note_talk is not None and not flow.rounds
    assert flow.talk.current is not None and len(flow.talk.current.notes) == 1
    assert any(s.startswith("Note 1 of") and "(major)" in s and "summary" in s
               for s in host.said)
    assert ASK["question"] in host.said[-2:]       # (the click's own words come after)
    assert any(s.startswith("The model's read: The note holds") for s in host.said)
    assert flow.awaiting == "talk"
    assert not any("Answer each by its number" in s for s in host.said)     # not a round


def test_a_note_talked_through_to_taken_keeps_the_writers_words(tmp_path):
    p, ch, host, owner, flow = _start(tmp_path, [ASK, TAKEN])
    n = _first(flow)
    _say(owner, host, "He should feel like a threat: show him on the step, lying.")
    assert n.state == "taken"
    assert "show him on the step, lying" in n.words
    assert "settled in the talk: show him on the step; he lies at once" in n.words
    assert any(s.startswith("Taken") for s in host.said)
    assert any("Note 2 of" in s for s in host.said)                         # on to the next
    saved = flow.session.note_list()
    assert next(x for x in saved if x.id == n.id).state == "taken"         # in the session


def test_reshaped_makes_the_writers_version_the_proposal(tmp_path):
    p, ch, host, owner, flow = _start(tmp_path, [ASK, RESHAPED])
    n = _first(flow)
    _say(owner, host, "I'd rather give him one line at the door and keep the summary.")
    assert n.state == "taken"
    assert n.fix == RESHAPED["fix"]
    assert "one line at the door" in n.words


def test_left_and_a_short_refusal_of_a_minor_note_need_no_model(tmp_path):
    p, ch, host, owner, flow = _start(tmp_path, [ASK])
    n = _first(flow)
    before = len(host._critic.prompts)
    _say(owner, host, "leave it for me")
    assert n.state == "left"
    while flow.note_talk.note is not None and flow.note_talk.note.weight == "major":
        _say(owner, host, "next")
    minor = flow.note_talk.note
    assert minor is not None and minor.weight == "minor"
    asked = len(host._critic.prompts)
    _say(owner, host, "not this one")
    assert minor.state == "refused"
    assert len(host._critic.prompts) == asked + 1          # only the next note's first step
    assert len(host._critic.prompts) > before


def test_next_leaves_the_note_open(tmp_path):
    p, ch, host, owner, flow = _start(tmp_path, [ASK])
    n = _first(flow)
    _say(owner, host, "next")
    assert n.state == "open"
    assert flow.note_talk.note is not n


def test_push_back_once_on_a_major_refusal_then_the_answer_stands(tmp_path):
    p, ch, host, owner, flow = _start(tmp_path, [ASK, PUSH, PUSH])
    n = _first(flow)
    _say(owner, host, "No, I want the arrival quick; it is not the point of the chapter.")
    assert n.state == "open"
    assert host.said[-1] == PUSH["push_back"]
    _say(owner, host, "No. Still quick.")
    assert n.state == "refused"
    third = _talk_prompts(host)[2]
    assert '"push_back"' not in third                     # not asked for again
    assert host.said.count(PUSH["push_back"]) == 1


def test_a_short_no_on_a_major_note_goes_to_the_editor_who_may_push_back(tmp_path):
    p, ch, host, owner, flow = _start(tmp_path, [ASK, PUSH, REFUSED])
    n = _first(flow)
    _say(owner, host, "no")
    assert host.said[-1] == PUSH["push_back"] and n.state == "open"
    _say(owner, host, "no")
    assert n.state == "refused"


def test_do_all_the_major_ones_mid_talk(tmp_path):
    p, ch, host, owner, flow = _start(tmp_path, [ASK])
    _say(owner, host, "do all the major ones")
    majors = [x for x in flow.talk.notes if x.weight == "major" and x.found != "lost"]
    assert majors and all(x.state == "taken" for x in majors)
    assert flow.note_talk.note is not None and flow.note_talk.note.weight == "minor"


def test_go_on_ends_the_talk_and_the_open_notes_stay_open(tmp_path):
    p, ch, host, owner, flow = _start(tmp_path, [ASK, TAKEN])
    _say(owner, host, "Show him on the step.")
    _say(owner, host, "go on")
    assert any("What I am about to change" in s for s in host.said)
    assert flow.awaiting == "approval"
    assert sum(1 for x in flow.talk.notes if x.state == "taken") == 1


def test_a_note_of_the_writers_own(tmp_path):
    p, ch, host, owner, flow = _start(tmp_path, [ASK])
    n = _first(flow)
    count = len(flow.talk.notes)
    _say(owner, host, "also, the dream in the middle should go")
    assert len(flow.talk.notes) == count + 1
    own = flow.talk.notes[-1]
    assert own.by == "writer" and own.state == "taken" and "dream" in own.problem
    assert flow.note_talk.note is n and flow.awaiting == "talk"           # the talk goes on
    assert any(s.startswith("Added your note") for s in host.said)


@pytest.mark.parametrize("tier,most", [("small", 2), ("mid", 4)])
def test_the_talk_ends_by_tier_and_leaves_the_note_open(tmp_path, tier, most):
    p, ch, host, owner, flow = _start(tmp_path, [], tier=tier)        # always asks
    n = _first(flow)
    for i in range(most):
        _say(owner, host, f"I am thinking about it, reason {i}.")
    assert n.state == "open"
    assert flow.note_talk.note is not n
    assert talk.MOST[tier] == most
    assert len([x for x in _talk_prompts(host) if n.problem[:40] in x]) == most + 1


def test_the_editors_own_version_on_request_use_it(tmp_path):
    prop = {"state": "open", "ready": False, "settled": "",
            "proposal": "Put the boy on the doorstep with a lie ready; cut the summary of "
                        "his cheer to one line.",
            "question": "Would that do?"}
    p, ch, host, owner, flow = _start(tmp_path, [ASK, prop])
    n = _first(flow)
    _say(owner, host, "help me with this one")
    assert "proposal" in _talk_prompts(host)[-1]
    lead, opts = host.offered[-1]
    assert "(the model's)" in lead and [o for o, _ in opts] == ["Use it", "Not this"]
    click(host, "Use it")
    assert n.state == "taken" and n.fix.startswith("Put the boy on the doorstep")


def test_the_editors_own_version_not_this_asks_on(tmp_path):
    prop = {"state": "open", "ready": False, "settled": "",
            "proposal": "Put the boy on the doorstep with a lie ready, and cut the rest.",
            "question": "Would that do?"}
    p, ch, host, owner, flow = _start(tmp_path, [ASK, prop, ASK])
    n = _first(flow)
    fix = n.fix
    _say(owner, host, "any ideas?")
    _say(owner, host, "not this")
    assert n.fix == fix and n.state == "open"
    assert "Not that version." in _talk_prompts(host)[-1]
    assert flow.awaiting == "talk"


def test_no_suggestion_unless_asked():
    n = rn.Note(problem="The arrival is told in summary.", fix="Show it.", weight="major")
    pr = rnt.prompt_for(n, "passage", 0, 3, "", [talk.Turn("model", "Why?"),
                                                 talk.Turn("writer", "Because it drags.")],
                        most=4)
    assert '"proposal"' not in pr and '"critique"' not in pr


# ── The fallback ─────────────────────────────────────────────────────────

def test_an_unreadable_first_step_falls_back_to_the_rounds(tmp_path):
    p, ch, host, owner, flow = _start(tmp_path, ["I think this note is right."])
    assert flow.rounds
    assert any("Answer each by its number" in s for s in host.said)
    assert len(flow.talk.current.notes) > 1


def test_an_unreadable_step_mid_talk_reads_the_reply_by_the_rules_then_rounds(tmp_path):
    p, ch, host, owner, flow = _start(tmp_path, [ASK, "sorry, no JSON here"])
    n = _first(flow)
    _say(owner, host, "yes, but keep the lantern in it")
    assert n.state == "taken" and "keep the lantern" in n.words
    assert flow.rounds and any("Answer each by its number" in s for s in host.said)


def test_no_model_gives_the_rounds(tmp_path):
    p, ch, host, owner, flow = _start(tmp_path, [], critic=False)
    assert flow.rounds and flow.note_talk is None


# ── What reaches the model and the revision ──────────────────────────────

def test_the_story_people_world_and_genre_reach_each_notes_talk(tmp_path, monkeypatch):
    from src.data import genre_cards
    monkeypatch.setattr(genre_cards, "for_task", lambda project, use, tier="large", mark=True,
                        **kw: "=== THE GENRE: Adventure ===\nWhat the reader came for: peril.")
    p, ch, host, owner, flow = _start(tmp_path, [ASK])
    pr = _talk_prompts(host)[0]
    from src.ai.draft_brief import brief_for
    story = bx.for_revision(p, ch, brief=brief_for(p, ch), tier="mid")
    assert story and story.split("\n", 1)[0] in pr              # the brief's first part
    assert "What the reader came for: peril." in pr
    assert "THE PASSAGE:" in pr and "critique" in pr


def test_private_details_never_reach_the_model(tmp_path, monkeypatch):
    from src.ai import privacy
    monkeypatch.setattr(privacy, "terms", lambda project: ["cabin-boy"])
    p, ch, host, owner, flow = _start(tmp_path, [ASK, ASK])
    _say(owner, host, "The cabin-boy should lie at once.")
    assert _talk_prompts(host)
    assert not any("cabin-boy" in x for x in host._critic.prompts)


def test_the_revision_request_holds_what_was_settled(tmp_path):
    p, ch, host, owner, flow = _start(tmp_path, [ASK, TAKEN])
    _say(owner, host, "He should feel like a threat: show him on the step, lying.")
    _say(owner, host, "go on")
    click(host, "Revise it")
    sent = "\n".join(host._writer.prompts)
    assert "The writer says: He should feel like a threat" in sent
    assert "settled in the talk: show him on the step; he lies at once" in sent


def test_the_session_keeps_no_new_fields_and_an_old_one_saves_unchanged(tmp_path):
    p, ch, host, owner, flow = _start(tmp_path, [ASK, TAKEN])
    _say(owner, host, "Show him on the step.")
    path = rs.path_for(p.project_path)
    data = json.loads(path.read_text())
    keys = set(rn.Note.__dataclass_fields__)
    for s in data.get("sessions", data if isinstance(data, list) else []):
        for nd in (s.get("notes") or []):
            assert set(nd) <= keys
    before = path.read_bytes()
    rs.forget_stores()
    again = rs.Sessions(p.project_path)
    again.save()
    assert path.read_bytes() == before
