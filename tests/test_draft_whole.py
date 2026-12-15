"""A.38 (4 Dec): a chapter asked for in the chat is written whole, into the
chapter. Fake models only."""

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from test_draft_engine import Writer, _engine, _ready  # noqa: E402
from test_draft_chat import Host, Owner, _project  # noqa: E402

from src.ai import draft_engine as de, draft_intent as di, model_room as mr  # noqa: E402
from src.ui import draft_chat as dc, draft_replies as dr, reply_room  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


# ── The slip ─────────────────────────────────────────────────────────────

@pytest.mark.parametrize("message", ["draft chaoter 8", "write chpater 8", "draft chapetr 8 for me",
                                     "draft chapter 8", "outline the next chaptr"])
def test_a_slip_of_the_keys_is_still_a_request(message):
    assert di.detect(message) is not None


@pytest.mark.parametrize("message", ["draft charter 8 of the treaty", "draft charter 8",
                                     "how do I draft chaoter 8?", "draft chaoter 8 of the treaty"])
def test_what_a_slip_does_not_make_a_request(message):
    assert di.detect(message) is None


# ── The model's room ─────────────────────────────────────────────────────

class Small:
    """A fake with a 4,000-token window and a 600-token reply limit, which
    stops at the limit and says so."""
    context_tokens = 4000

    def __init__(self, cut_every=1, words=200, never_ends=False):
        self.calls, self.cut_every, self.words, self.never_ends = [], cut_every, words, never_ends
        self.last_finish = ""

    def generate_text(self, prompt, system_prompt="", max_tokens=0, conversation_history=None,
                      **kw):
        self.calls.append((prompt, system_prompt, max_tokens, conversation_history))
        # X.3: model_room now counts with context_budget, more carefully; the
        # beat request's own fitting is X.9's, so the window here is still
        # measured as it was (characters ÷ 4).
        old = lambda t: len(t or "") // mr.CHARS_PER_TOKEN + 1   # noqa: E731
        assert old(prompt) + old(system_prompt) + max_tokens <= self.context_tokens
        if conversation_history:
            if self.never_ends:
                self.last_finish = "length"
                return "and again the wind rose over the deck while he"
            self.last_finish = "stop"
            return "he said, and the door closed behind him."
        if "[[beat" in prompt or "Write beat" in prompt or "beat" in prompt.lower():
            self.last_finish = "length"
            return ("The ship rolled and the lamp swung. " * 20) + "He reached for the"
        self.last_finish = "stop"
        return "Done."


def test_fit_never_asks_for_more_than_fits_or_the_setting(monkeypatch):
    llm = Small()
    prompt = "x" * 8000                                  # about 2,000 tokens
    got = mr.fit(llm, prompt, "", want=6000)
    assert mr.tokens(prompt) + got <= llm.context_tokens
    assert mr.fit(llm, "short", "", want=6000, setting=500) == 500
    from src.ai import context_budget as cb
    monkeypatch.setattr(cb, "_output_cap", lambda llm: 300)
    assert mr.fit(llm, "short", "", want=6000) == 300


def test_cut_reads_the_finish_reason_first():
    assert mr.cut("It ended well.", "length")
    assert not mr.cut("And then he", "stop")
    assert mr.cut("And then he")                          # no reason given: the old look
    assert not mr.cut("And then he left.")
    assert not mr.cut("")


def test_a_cut_reply_is_carried_on_without_a_seam():
    llm = Small()
    text, rounds, still = mr.carry_on(llm, "p", "s", "The lamp swung. He reached for the",
                                      temperature=0.7, max_tokens=300, finish="length")
    assert rounds == 1 and not still
    assert text == "The lamp swung. He reached for the he said, and the door closed behind him."


def test_a_reply_that_never_ends_is_cut_back_to_a_whole_sentence():
    llm = Small(never_ends=True)
    text, rounds, still = mr.carry_on(llm, "p", "s", "The lamp swung. He reached for the",
                                      temperature=0.7, max_tokens=300, finish="length")
    assert rounds == mr.MOST_ROUNDS and still
    assert text.endswith(".") and "wind rose" not in text.split(".")[-1]


def test_every_beat_request_fits_and_cut_beats_are_carried_on(tmp_path):
    p, ch, store, s = _ready(tmp_path)
    llm = Small()
    rep = _engine(p, ch, store, s, llm).run()
    assert len(rep.done) == 3
    for d in rep.done:
        assert d.text.rstrip()[-1] in ".!?”’\""             # none kept mid-sentence
    assert rep.continued >= 3
    assert "carried on from where it stopped" in rep.words()


def test_an_unfinished_chapter_is_never_called_done(tmp_path):
    p, ch, store, s = _ready(tmp_path)
    rep = _engine(p, ch, store, s, Writer(fail_at=3)).run()
    words = rep.words()
    assert "Not finished: beat 3 not written yet." in words


# ── Typed answers ────────────────────────────────────────────────────────

def test_a_typed_label_number_or_go_on_follows_the_link():
    hits = []
    opts = [("Fix it first", lambda: hits.append(1) or "a"),
            ("Not a problem", lambda: hits.append(2) or "b"),
            ("Go on anyway", lambda: hits.append(3) or "c")]
    assert dr.match("not a problem", opts)[0] == "Not a problem"
    assert dr.match("Go on anyway.", opts)[0] == "Go on anyway"
    assert dr.match("2", opts)[0] == "Not a problem"
    assert dr.match("go on", opts)[0] == "Fix it first"     # the main link
    assert dr.match("fix", opts)[0] == "Fix it first"
    assert dr.match("tell me about the cult", opts) is None
    pair = [("Yes", lambda: "y"), ("No", lambda: "n")]
    assert dr.match("yes please", pair)[0] == "Yes" and dr.match("yes", pair)[0] == "Yes"
    assert dr.match("nope", pair)[0] == "No"


def test_a_link_is_followed_once_typed_or_clicked():
    shown = []

    class H:
        def links(self, lead, opts):
            shown.append(opts)
    rec = dr.Recording(H())
    n = []
    rec.links("Lead", [("Start", lambda: n.append(1) or "started")])
    assert rec.last[0][1]() == "started"
    assert shown[0][0][1]() == "" and n == [1]             # the click after the typing does nothing
    assert rec.last == []


def test_a_typed_answer_works_at_every_stage_and_the_general_chat_is_not_called(tmp_path):
    from test_draft_chat import _answer_until_done
    p, ch = _project(tmp_path)
    owner, host = Owner(), Host(p)
    assert dc.route_host(owner, host, "draft chapter 7 with me")
    assert dc.route_host(owner, host, "start")              # typed, not clicked
    assert any("What I know for chapter 7" in s for s in host.said)
    while "Go on anyway" in host.labels() and not dc._flows(owner)[host.chat_id].awaiting:
        assert dc.route_host(owner, host, "go on anyway")
    _answer_until_done(owner, host)
    for label in ("Keep it", "Not now"):
        if label in [w for w, _f in host.offered[-1][1]]:
            assert dc.route_host(owner, host, label.lower())
    assert [w for w, _f in host.offered[-1][1]] == ["Yes", "No"]      # ideas: Yes · No
    said = len(host.said)
    assert dc.route_host(owner, host, "tell me a joke") is True     # taken: no second answer
    assert "I am waiting on this: **Yes** or **No**" in host.said[said]
    assert dc.route_host(owner, host, "what colour are his eyes?") is False   # a side question
    assert dc.route_host(owner, host, "no")
    assert "Use this outline" in host.labels()
    assert dc.route_host(owner, host, "use this outline")
    assert [e.text for e in ch.planning.events]


def test_no_sentence_says_link_above_or_a_stage_code_name():
    bad = re.compile(r"link above|\(The session for|at the \{stage\}|waits for your answers above")
    for f in ("src/ui/draft_chat.py", "src/ai/draft_engine.py", "src/ai/draft_blocks.py",
              "src/ai/draft_interview.py", "src/ai/draft_ideas.py", "src/ai/draft_carry.py",
              "src/ai/draft_habits.py", "src/ui/draft_replies.py"):
        assert not bad.search((ROOT / f).read_text(encoding="utf-8")), f


# ── Into the chapter ─────────────────────────────────────────────────────

def test_the_finished_draft_goes_in_at_once_when_the_chapter_is_open_and_empty(tmp_path):
    p, ch = _project(tmp_path)
    ch.content = ""

    class Open(Host):
        def open_and_empty(self, chapter):
            return chapter is ch and not (chapter.content or "").strip()
    owner, host = Owner(), Open(p, open_chapter=ch)
    _to_the_draft(owner, host)
    assert ch.content.strip()
    assert "Put it in the chapter" not in host.labels()[-3:]


def _to_the_draft(owner, host):
    from test_draft_chat import _answer_until_done
    assert dc.route_host(owner, host, "draft chapter 7 with me")
    if "New draft" in host.labels():               # A.61: a draft there is asked about first
        host.click("New draft")
        host.click("Start a new draft")
    host.click("Start")
    while "Go on anyway" in host.labels() and not dc._flows(owner)[host.chat_id].awaiting:
        host.click("Go on anyway")
    _answer_until_done(owner, host)
    for label in ("Keep it",):
        if label in host.labels():
            host.click(label)
    if "Save to the project" in host.labels():
        host.click("Not now")
    host.click("No")
    if "Leave them" in host.labels():
        host.click("Leave them")
    host.click("Use this outline")
    host.click("Choose for me, I'll review after")
    host.click("Write it")


def test_a_chapter_with_text_is_asked_first(tmp_path):
    p, ch = _project(tmp_path)
    ch.content = "Words already there."
    owner, host = Owner(), Host(p, open_chapter=ch)
    _to_the_draft(owner, host)
    assert ch.content == "Words already there."
    assert "Put it in the chapter" in host.labels()


# ── A general reply ──────────────────────────────────────────────────────

PROSE = "\n\n".join(["The park office smelled like burnt coffee and old carpet cleaner, a sweet "
                     "chemical smell that never quite covered the damp, and the light buzzed."] * 4)


def test_a_story_passage_in_a_reply_is_seen_and_a_list_is_not():
    assert reply_room.prose_of(PROSE)
    assert not reply_room.prose_of("- one point\n- two points\n- three points")
    assert not reply_room.prose_of("A short answer about the cult.")


def test_write_mode_is_unchanged():
    class MW:
        _pending_mode = "writer"
    reply_room.under(MW(), PROSE, "write")                 # nothing offered, nothing raised


def test_a_drafted_beat_is_asked_with_thinking_off_where_the_setup_allows():
    """A.38 (4 Dec): the box spent 6,825 of 8,000 tokens thinking and cut
    the prose; a prose request is asked with thinking off where Test found
    it can be turned off. Other requests are as before."""
    from src.ai import task_server as ts
    off = {"thinking_off": True}
    assert ts.thinking_off_for(off, 8000, prose=True)
    assert not ts.thinking_off_for(off, 8000)
    assert not ts.thinking_off_for({"thinking_off": False}, 8000, prose=True)


def test_settings_reach_the_client_past_a_counter():
    from src.ai import model_room

    class Client:
        def generate_text(self, *a, **k):
            return "x"

    class Counter:
        def __init__(self, llm):
            self.llm = llm

        def generate_text(self, *a, **k):
            return self.llm.generate_text(*a, **k)

    c = Client()
    with model_room.writing_prose(Counter(c)):
        assert c.prose is True
    assert not hasattr(c, "prose")
    c.last_finish = "length"
    assert model_room.finish_of(Counter(c)) == "length"
