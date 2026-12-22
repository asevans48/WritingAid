"""X.11: the chat, the Plot assistant, the world and the characters, fitted
to the model the writer picked.

- the sweep: no entry is left in the baseline (the chat area was its last);
- on a roomy model each task sends what it sent before this piece
  (``tests/data/x11_requests_before.json``), except what changed on purpose
  (``CHANGED_ON_PURPOSE``);
- Write mode on an 8,192 model: the request fits, the instructions are
  whole, the reply is what is left and the chat says how much it can write;
- a message naming the twelfth character, with a project summary, carries
  that character's card;
- the open chapter's text is in the prompt once;
- Strengthen's found block is never over its room;
- the Plot assistant on a 16,384 model fits with a long chapter open;
- the parts behave (two word parts share the room; the planner keeps its
  roster's heading; a small model is given the actions when asked);
- ``OLD_WAY`` gives the requests as before; rule 11: a roomy model's stored
  readings carry no new line.

Invented text only; recording stand-in models only.
"""

from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from tests.fits.recorder import Recorder

ROOT = Path(__file__).resolve().parents[1]
BEFORE = ROOT / "tests" / "data" / "x11_requests_before.json"

#: What may change on a roomy model, and why (each a mended fault):
#: - the planner: the open chapter's prose whole (was cut to its opening);
#: - General chat: the cards of the people and places the message names,
#:   beside the project summary (B18);
#: - Write mode: the reply its words need (was a floor of 6,000 tokens; B8),
#:   and the research brief's reply its 600 words need (was 700 tokens);
#: - the reader pass and the personality snapshot: the chapter whole (was
#:   its first part, not said);
#: - the research brief: its reply as above.
CHANGED_ON_PURPOSE = {
    "chapter planner: chat": {"prompt"},
    "chat: general": {"system"},
    "chat: writer": {"max_tokens"},
    "companion: reader pass": {"prompt"},
    "personality snapshot": {"prompt"},
    "research brief": {"max_tokens"},
}


@pytest.fixture(scope="module")
def big():
    from tests.fits import big_project, env, tasks
    tmp = Path(tempfile.mkdtemp(prefix="fits_"))
    with env.isolated(tmp):
        b = big_project.build(tmp / "big")
        tasks.prepare(b)
        yield b


def _h(s):
    return hashlib.sha256((s or "").encode()).hexdigest()


def _run(big, name, case):
    from src.models import project_kind as pk
    from tests.fits import sweep, tasks
    pk.set_current(big.project)
    return sweep.run(tasks.TASKS[name], case, big)


# ── The sweep ────────────────────────────────────────────────────────

def test_no_chat_entry_is_left_in_the_baseline():
    from tests.fits import sweep, tasks
    base = sweep.load_baseline()
    left = sorted(n for n, cases in base.items()
                  if cases and n in tasks.TASKS and tasks.TASKS[n].area == "chat")
    assert left == []


def test_the_baseline_is_empty():
    """191 entries before this piece; none after (all of them pass)."""
    from tests.fits import sweep
    assert sum(len(v) for v in sweep.load_baseline().values()) == 0


# ── The same request on a roomy model ────────────────────────────────

def _before():
    data = json.loads(BEFORE.read_text())
    return {k: v for k, v in data.items() if not k.startswith("_")}


@pytest.mark.parametrize("key", sorted(_before()))
def test_a_roomy_model_is_sent_what_it_was_before(big, key, monkeypatch):
    from src.ai import prompt_mends          # S.23 and S.23b turned the batch on; the copies
    monkeypatch.setattr(prompt_mends, "OFF",  # were made before S.15 (round 297)
                        prompt_mends.OFF | prompt_mends.BATCH)
    name, case_key = key.split("|")
    c, o, t = case_key.split("/")
    _f, rec, _r = _run(big, name, (int(c), int(o), t))
    was = _before()[key]
    got = [[_h(s.prompt), _h(s.system), _h(json.dumps(s.history, sort_keys=True)), s.max_tokens]
           for s in rec.sent]
    assert len(got) == len(was)
    allowed = CHANGED_ON_PURPOSE.get(name, set())
    for i, (w, g) in enumerate(zip(was, got)):
        for j, what in enumerate(("prompt", "system", "history", "max_tokens")):
            if what not in allowed:
                assert w[j] == g[j], f"request {i + 1}: the {what} changed"


def test_what_changed_on_purpose_is_what_was_said(big):
    """Write mode's reply on a roomy model is its need, not 6,000; the
    research brief asks for what 600 words need."""
    _f, rec, _r = _run(big, "chat: writer", (131072, 8192, "large"))
    brief, prose = rec.sent[0], rec.sent[-1]
    assert brief.max_tokens > 700 and prose.max_tokens < 6000
    assert prose.max_tokens >= 3000                   # about 1,000 words


# ── Write mode on 8,192 ──────────────────────────────────────────────

def test_write_mode_on_8192_fits_and_says_how_much_it_writes(big):
    """As X.11 left it: with the full Write prompt (X.13's short one off) the
    reply is what the prompt leaves, and the chat says how much it writes."""
    from src.ai import context_budget as cb, prompt_mends
    from tests.fits import tasks
    case = (8192, 8192, "small")
    was = set(prompt_mends.OFF)
    prompt_mends.OFF = was | {"chat_short"}
    try:
        fails, rec, res = _run(big, "chat: writer", case)
    finally:
        prompt_mends.OFF = was
    assert fails == [] and not rec.refused
    prose = rec.sent[-1]
    used = cb.count_messages(rec, prose.prompt, prose.system, prose.history)
    assert used + prose.max_tokens <= 8192                 # fits, reply included
    assert used + prose.max_tokens >= 8192 - 8192 // cb.HOLD_BACK - 64   # the reply is what is left
    sent = "\n".join(x.text() for x in rec.sent)         # the brief's request, then the prose's
    for mark in tasks.TASKS["chat: writer"].marks_for(case):
        assert mark in sent                                # the instructions whole
    assert prose.system.startswith("You are a skilled creative writer")
    assert "words at a time" in str(res)


def test_write_mode_on_8192_with_the_short_prompt_writes_its_words(big):
    """X.13: a small model's short Write prompt leaves the room for the words
    asked (about 1,000, 3,000 tokens and more), so the reply is not held."""
    from src.ai import context_budget as cb
    fails, rec, res = _run(big, "chat: writer", (8192, 8192, "small"))
    assert fails == [] and not rec.refused
    prose = rec.sent[-1]
    used = cb.count_messages(rec, prose.prompt, prose.system, prose.history)
    assert used + prose.max_tokens <= 8192
    assert prose.max_tokens >= 3000
    assert prose.system.startswith("You write the chapter's prose one beat per reply")
    assert "words at a time" not in str(res)


# ── The twelfth character, with a summary (B18) ──────────────────────

def _cast(n=12):
    chars = [NS(id=f"c{i}", name=f"Person{chr(65 + i)}ova", character_type="minor",
                personality=f"Quiet keeper of lamp {i}.", personality_traits=[],
                speaking_style="", motivations="", fears="", emotional_baseline="",
                personality_arc=[]) for i in range(n)]
    wb = NS(factions=[NS(id="f1", name="The Salt Guild", description="Owns the quay.")],
            places=[NS(id="p1", name="Weir House", description="A house on the weir.")])
    return NS(characters=chars, worldbuilding=wb)


def test_the_twelfth_character_named_carries_its_card():
    from src.ai import chat_parts
    project = _cast()
    twelfth = project.characters[11]
    ctx = {"characters": "SUMMARY: a town of lamp keepers.", "worldbuilding": "SUMMARY"}
    chat_parts.with_named(ctx, project, f"What does {twelfth.name} want at the Weir House?",
                          False)
    assert f"- {twelfth.name} (minor): Quiet keeper of lamp 11." in ctx["characters"]
    assert ctx["characters"].endswith("SUMMARY: a town of lamp keepers.")
    assert "Weir House: A house on the weir." in ctx["worldbuilding"]
    assert project.characters[0].name not in ctx["characters"]      # only those named


def test_a_message_naming_no_one_changes_nothing():
    from src.ai import chat_parts
    ctx = {"characters": "SUMMARY", "worldbuilding": "SUMMARY"}
    chat_parts.with_named(ctx, _cast(), "How is the pacing?", True)
    assert ctx == {"characters": "SUMMARY", "worldbuilding": "SUMMARY"}


# ── The open chapter, once ───────────────────────────────────────────

def test_the_open_chapter_is_in_the_prompt_once(big):
    _f, rec, _r = _run(big, "chat: chapter_focus", (1000000, 8192, "large"))
    text = rec.sent[-1].text()
    head = "=== CURRENT CHAPTER CONTENT"
    assert text.count(head) == 1
    body = text.split(head, 1)[1].split("\n", 1)[1]
    line = next(x for x in body.splitlines() if len(x) > 60)
    assert text.count(line) == 1


# ── Strengthen's found block ─────────────────────────────────────────

@pytest.mark.parametrize("context", [4096, 131072])
def test_strengthens_found_block_is_within_its_room(big, context):
    from src.ai import context_budget as cb, retrieval
    from src.ai.retrieval import sites
    llm = Recorder(context, 2048, "small" if context < 8192 else "large")
    room = sites.room_for("strengthen", llm)
    assert room is not None and room > 0
    place = big.project.worldbuilding.places[0]
    q = retrieval.build("strengthen", kind="place", name=place.name)
    found = retrieval.find(big.project, "strengthen", q, room_tokens=room,
                           have=retrieval.Have.of(item_ids=[f"place:{place.id}"]))
    assert cb.count(llm, found.text(headings=False)) <= room


def test_room_for_is_the_rows_figure_when_nothing_is_known():
    from src.ai.retrieval import sites
    assert sites.room_for("strengthen", None) is None


# ── The Plot assistant on 16,384 ─────────────────────────────────────

def test_the_plot_assistant_fits_16384_with_a_long_chapter(big):
    from src.ai import context_budget as cb
    fails, rec, res = _run(big, "plot tab: discuss", (16384, 2048, "mid"))
    assert fails == [] and not rec.refused
    s = rec.sent[-1]
    assert cb.count_messages(rec, s.prompt, s.system, s.history) <= cb.room(rec, s.max_tokens)
    assert "--- full text of currently open chapter ---" in s.text()


# ── The parts ────────────────────────────────────────────────────────

def test_two_word_parts_share_the_room():
    from src.ai import context_budget as cb
    a = cb.Part("section", "=== SECTION FOCUS ===\n" + "The tide turned. " * 400, cb.WORDS)
    b = cb.Part("chapter", "=== CURRENT CHAPTER ===\n" + "Rain on the quay. " * 900, cb.WORDS)
    fixed = cb.Part("frame", "Answer the question. " * 50, cb.NEVER)
    out = cb.fit([fixed, a, b], 2000, None, joiner="")
    assert out.fits
    assert "The tide turned." in out.text and "Rain on the quay." in out.text


def test_the_planner_keeps_its_rosters_heading():
    from src.ai import chat_parts
    roster = "MAIN CHARACTERS (full roster):\n" + "\n".join(
        f"- Keeper {i}: tends lamp {i} on the long quay every night." * 3 for i in range(80))
    prose = "Chapter prose (the actual text):\n" + "The lamp guttered. " * 3000
    llm = Recorder(4096, 2048, "small")
    got = chat_parts.fit_planner(["PLOT OUTLINE:\nA storm comes.", roster, prose],
                                 "What should happen next?", llm)
    assert "MAIN CHARACTERS (full roster):" in got
    assert len(got) < len(roster) + len(prose)


def test_a_small_model_is_given_the_actions_when_asked():
    from src.ai import chat_parts
    assert chat_parts.actions_wanted("general", "large", "How is the pacing?")
    assert not chat_parts.actions_wanted("general", "small", "How is the pacing?")
    assert chat_parts.actions_wanted("general", "small", "Please rename the Salt Guild.")
    assert not chat_parts.actions_wanted("writer", "large", "Rename the guild.")


def test_a_large_tier_on_a_small_window_is_held_to_shorter_instructions():
    from src.ai import chat_fit, chat_parts
    chat_fit.take_lines("assistant")
    assert chat_parts.tier_held(Recorder(131072, 8192, "large"), "large", "general",
                                {}, "Hello") == "large"
    held = chat_parts.tier_held(Recorder(4096, 2048, "large"), "large", "general", {}, "Hello")
    assert held in ("mid", "small")
    assert any("shorter ones" in x for x in chat_fit.take_lines("assistant"))


def test_a_short_reply_keeps_its_old_figure_when_it_fits():
    from src.ai import chat_parts
    roomy = Recorder(131072, 8192, "large")
    assert chat_parts.held_reply(roomy, chat_parts.WORLD_WORD_REPLY, 1500, "word", "sys") == 1500
    tight = Recorder(2048, 2048, "small")
    got = chat_parts.held_reply(tight, chat_parts.WORLD_WORD_REPLY, 1500, "word " * 700, "sys")
    assert got < 1500


# ── The old way ──────────────────────────────────────────────────────

def test_old_way_gives_the_requests_as_before(monkeypatch):
    from src.ai import chat_parts
    monkeypatch.setattr(chat_parts, "OLD_WAY", True)
    tight = Recorder(2048, 2048, "small")
    assert chat_parts.held_reply(tight, chat_parts.ARC_REPLY, 500, "x " * 1500) == 500
    assert chat_parts.actions_wanted("general", "small", "How is the pacing?")
    assert chat_parts.tier_held(Recorder(4096, 2048, "large"), "large", "general", {}, "Hi") \
        == "large"
    assert chat_parts.found_room("general", 1500) == 1500
    ctx = {"characters": "SUMMARY"}
    chat_parts.with_named(ctx, _cast(), "What does PersonLova want?", False)
    assert ctx == {"characters": "SUMMARY"}


# ── Rule 11: nothing new is stored on a roomy model ──────────────────

def test_a_roomy_model_stores_no_new_line(big):
    from src.ai import character_fit, research_fit
    assert character_fit.with_read("A steady woman.", "") == "A steady woman."
    assert research_fit.with_line("The brief.", "") == "The brief."
    _f, _rec, res = _run(big, "personality snapshot", (1000000, 8192, "large"))
    assert "(read" not in str(res) and "Task Routing" not in str(res)


# ── Plot mode's own search joins the record (X.5 (f)) ────────────────

def test_plot_modes_search_joins_the_reply_record():
    from src.ai.retrieval import found as fd, sites
    a = fd.Found("chat", items=[NS(id="character:1"), NS(id="place:2")])
    b = fd.Found("chat_plot", items=[NS(id="place:2"), NS(id="subplot:3")])
    ctx = {"_found": a}
    sites.join_found(NS(), ctx, b)
    assert ctx["_found"] is a and a.ids == ["character:1", "place:2", "subplot:3"]
    w = NS()
    ctx = {}
    sites.join_found(w, ctx, b)
    assert ctx["_found"] is b and w._last_found is b
    sites.join_found(w, {}, None)                          # nothing found: nothing done
