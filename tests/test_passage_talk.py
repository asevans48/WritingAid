"""A.59 (7 Dec, the writer): "same with our editing and revision work via
chat. we want an organic conversation centered around the revision which
is written when the models questions are answered."

Written before the code. Fake models only; the made-up faulted chapter 5
of tests/drafting_project.py, in a chapter editor on a stand-in window."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from test_passage_changes import (Fake, V, _follow, _last_question, _quiet, _select,  # noqa: E402,F401
                                  app, made, three)

from src.ai import passage_talk as pt, talk  # noqa: E402

PASSAGE = "I have never felt such pity for any one"


class Talker:
    """The Critique model: gives each step in turn, then says it is ready."""

    def __init__(self, steps):
        self.steps = list(steps)
        self.prompts = []
        self.model_name = "talker"

    def generate_text(self, prompt, system_prompt="", **kw):
        self.prompts.append(prompt)
        if self.steps:
            s = self.steps.pop(0)
            return s if isinstance(s, str) else json.dumps(s)
        return json.dumps(READY)


ASK = {"settled": "", "leave": "", "elsewhere": "", "ready": False,
       "critique": "The pity is told, not shown, and David's page makes him proud, not soft.",
       "question": "What should the reader feel for the boy here: pity, or unease?"}
ASK2 = dict(ASK, critique="", question="Does David say it aloud, or only think it?")
READY = {"settled": "unease, not pity; David only thinks it", "leave": "", "elsewhere": "",
         "ready": True, "question": ""}


@pytest.fixture
def talking(made, monkeypatch):
    from src.ui import passage_chat
    mw, ce, ch, p, llm = made
    talker = Talker([ASK])
    monkeypatch.setattr(passage_chat, "_talk_llm", lambda mw: talker)
    monkeypatch.setattr(passage_chat, "_tier", lambda llm: "mid")
    return mw, ce, ch, p, llm, talker


def _send(mw, app, words):
    mw._handle_chat_message(words, "chapter_focus")
    app.processEvents()


def _start(mw, app, ce, words="revise this, it drags"):
    _select(ce, PASSAGE)
    _send(mw, app, words)


def _page(mw):
    return mw.chat_widget.chat_history.toHtml()


# ── The talk first ──────────────────────────────────────────────────────

def test_revise_asks_first_and_writes_nothing_yet(talking, app):
    mw, ce, ch, p, llm, talker = talking
    before = ce.editor.toPlainText()
    _start(mw, app, ce)
    assert len(talker.prompts) == 1 and llm.prompts == []
    assert mw.sent == []
    assert any(s.startswith("The model's read: The pity is told") for s in mw.chat_widget.said)
    assert "pity, or unease?" in _page(mw)
    i, q = _last_question(mw)
    assert q["words"] == ["Write the versions", "Not now"]
    assert ce.editor.toPlainText() == before


def test_a_talk_then_versions_that_hold_what_was_settled(talking, app):
    mw, ce, ch, p, llm, talker = talking
    talker.steps = [ASK, READY]
    _start(mw, app, ce)
    _send(mw, app, "Unease. He is proud and the boy frightens him.")
    assert len(talker.prompts) == 2
    assert "The writer: Unease. He is proud" in talker.prompts[1]
    assert llm.prompts                                         # the versions (A.44's requests)
    sent = llm.prompts[0]
    assert "Settled in the talk: unease, not pity; David only thinks it" in sent
    assert "He is proud and the boy frightens him" in sent
    assert mw.sent == []


def test_just_do_it_at_the_first_question(talking, app):
    mw, ce, ch, p, llm, talker = talking
    _start(mw, app, ce)
    _send(mw, app, "just do it")
    assert len(talker.prompts) == 1 and llm.prompts
    from src.ui import passage_talk_ui
    assert passage_talk_ui.current(mw) is None


def test_write_the_versions_link(talking, app):
    mw, ce, ch, p, llm, talker = talking
    _start(mw, app, ce)
    _follow(mw, app, "Write the versions")
    assert llm.prompts


def test_just_revise_it_skips_the_talk(talking, app):
    mw, ce, ch, p, llm, talker = talking
    _start(mw, app, ce, "just revise this")
    assert talker.prompts == [] and llm.prompts


def test_rephrase_is_not_talked(talking, app):
    mw, ce, ch, p, llm, talker = talking
    _start(mw, app, ce, "rephrase this")
    assert talker.prompts == [] and llm.prompts


def test_suggestions_are_talked_first(talking, app):
    mw, ce, ch, p, llm, talker = talking
    _start(mw, app, ce, "suggest changes to this")
    assert len(talker.prompts) == 1 and llm.prompts == []
    assert "given suggestions" in talker.prompts[0]


def test_not_now_changes_nothing(talking, app):
    mw, ce, ch, p, llm, talker = talking
    before = ce.editor.toPlainText()
    _start(mw, app, ce)
    said = _follow(mw, app, "Not now")
    assert "unchanged" in said
    assert llm.prompts == [] and ce.editor.toPlainText() == before
    from src.ui import passage_talk_ui
    assert passage_talk_ui.current(mw) is None


def test_the_model_saying_leave_it_is_only_a_reading_and_the_writer_decides(talking, app):
    mw, ce, ch, p, llm, talker = talking
    leave = {"settled": "", "leave": "It already does its work: the pity is the point.",
             "elsewhere": "", "ready": True, "question": ""}
    talker.steps = [leave, READY]
    _start(mw, app, ce)
    assert any(s.startswith("The model's reading: this passage could be left as it is")
               for s in mw.chat_widget.said)
    assert llm.prompts == []                                   # not acted on
    assert "Shall I still revise" in _page(mw)
    _send(mw, app, "Yes, revise it: make it shorter and colder.")
    assert llm.prompts
    assert "make it shorter and colder" in llm.prompts[0]


def test_the_problem_elsewhere_is_said_and_asked(talking, app):
    mw, ce, ch, p, llm, talker = talking
    talker.steps = [dict(ASK, elsewhere="The paragraph before already says he pities him.")]
    _start(mw, app, ce)
    assert any(s.startswith("The model's reading: the problem may be elsewhere")
               for s in mw.chat_widget.said)
    assert llm.prompts == []


def test_an_answer_naming_another_paragraph_is_held_for_the_talk(talking, app):
    from src.ui import passage_hand
    mw, ce, ch, p, llm, talker = talking
    talker.steps = [ASK, ASK2]
    _start(mw, app, ce)
    label = passage_hand.current(mw).label
    _send(mw, app, "the problem is the paragraph before, where he first meets the boy")
    assert mw.sent == []
    assert passage_hand.current(mw).label == label             # not a new passage
    assert "where he first meets the boy" in talker.prompts[-1]
    assert llm.prompts == []


def test_the_talk_ends_by_tier(talking, app, monkeypatch):
    from src.ui import passage_chat
    mw, ce, ch, p, llm, talker = talking
    monkeypatch.setattr(passage_chat, "_tier", lambda llm: "small")
    talker.steps = [ASK, ASK2, ASK2, ASK2]
    _start(mw, app, ce)
    _send(mw, app, "Unease.")
    assert llm.prompts == []
    _send(mw, app, "He only thinks it.")
    assert len(talker.prompts) == 3 and llm.prompts             # small: two questions


def test_an_unreadable_step_writes_the_versions_as_before(talking, app):
    mw, ce, ch, p, llm, talker = talking
    talker.steps = ["I think the passage is fine."]
    _start(mw, app, ce)
    assert len(talker.prompts) == 1 and llm.prompts


def test_no_critique_model_no_talk(made, app, monkeypatch):
    from src.ui import passage_chat
    mw, ce, ch, p, llm = made
    monkeypatch.setattr(passage_chat, "_talk_llm", lambda mw: None)
    _start(mw, app, ce)
    assert llm.prompts


# ── What the talk knows, and the suggestion ─────────────────────────────

def test_the_surroundings_story_and_genre_reach_the_talk(talking, app, monkeypatch):
    from src.data import genre_cards
    monkeypatch.setattr(genre_cards, "for_task", lambda project, use, tier="large", mark=True,
                        **kw: "=== THE GENRE: Adventure ===\nWhat the reader came for: peril.")
    mw, ce, ch, p, llm, talker = talking
    _start(mw, app, ce)
    pr = talker.prompts[0]
    assert "JUST BEFORE THE PASSAGE" in pr and "JUST AFTER IT" in pr
    assert PASSAGE in pr
    assert "What the reader came for: peril." in pr
    assert "WHAT THE WRITER ASKED: revise this, it drags" in pr
    assert '"critique"' in pr


def test_a_suggestion_only_when_asked_and_use_it_writes_with_it(talking, app):
    mw, ce, ch, p, llm, talker = talking
    prop = {"settled": "", "leave": "", "elsewhere": "", "ready": False,
            "proposal": "Cut the pity to one cold line and let his hands show the rest.",
            "question": "Would that do?"}
    talker.steps = [ASK, prop]
    _start(mw, app, ce)
    assert '"proposal"' not in talker.prompts[0]
    _send(mw, app, "help me with this")
    assert '"proposal"' in talker.prompts[1]
    i, q = _last_question(mw)
    assert q["words"] == ["Use it", "Not this"]
    assert "The model suggests: Cut the pity" in _page(mw)
    _follow(mw, app, "Use it")
    assert llm.prompts
    assert "Make this change: Cut the pity to one cold line" in llm.prompts[0]


def test_not_this_asks_on(talking, app):
    mw, ce, ch, p, llm, talker = talking
    prop = {"settled": "", "leave": "", "elsewhere": "", "ready": False,
            "proposal": "Cut the pity to one cold line and let his hands show the rest.",
            "question": "Would that do?"}
    talker.steps = [ASK, prop, ASK2]
    _start(mw, app, ce)
    _send(mw, app, "any ideas?")
    _send(mw, app, "not this")
    assert len(talker.prompts) == 3 and "Not that change." in talker.prompts[2]
    assert llm.prompts == []


def test_private_details_never_reach_the_model(talking, app, monkeypatch):
    from src.ai import privacy
    monkeypatch.setattr(privacy, "terms", lambda project: ["pity"])
    mw, ce, ch, p, llm, talker = talking
    talker.steps = [ASK, ASK2]
    _start(mw, app, ce)
    _send(mw, app, "The pity should go; unease instead.")
    assert len(talker.prompts) == 2
    assert not any("pity" in x.lower() for x in talker.prompts)


def test_words_for_leaves_out_just_do_it():
    turns = [talk.Turn("model", "Why?"), talk.Turn("writer", "He is proud."),
             talk.Turn("writer", "just do it")]
    w = pt.words_for("revise this", "proud, not soft", turns)
    assert w.startswith("revise this") and "He is proud." in w and "just do it" not in w
