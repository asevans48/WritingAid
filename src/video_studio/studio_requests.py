"""The Video Studio's requests, given phase X's budget (piece S.9).

The writer, 11 Dec: a request must leave room for what goes in and what
comes out, on whatever model a task is given. Phase X did that for the
writing, critique and chat requests; the Studio's (the director's AI fill,
a card's rewrite, its actions, one action enriched, a picture's or clip's
prompt, the chapter picker's two, the card's chat, the slide assistant and
the export's suggestion) asked for a fixed reply and sent what they had.

:func:`ask` sends one of them by the same budget (``request_budget``,
through ``chat_parts.fit_request``):

* **the reply first**, from what the task must produce; what was asked for
  before S.9 when that is more and fits;
* **the prompt's blocks by their headings** (:data:`DIRECTOR`, :data:`CHAT`,
  :data:`SLIDES`): the instructions and the format are never cut; the text
  read is cut last, its opening and close kept; the cast and the places
  before that; the plot and what was found first;
* **a request that fits is sent as before**, byte for byte;
* **what was shortened is said** (:func:`take_lines`), never silent.

A storyboard whose scenes do not fit one reply is asked for in rounds
(:func:`rounds`), never cut in the middle of its JSON. No Qt here.
"""

from __future__ import annotations

import threading
from typing import Any, List, Optional, Sequence, Tuple

from src.ai import chat_parts as cp
from src.ai import context_budget as cb
from src.ai import request_budget as rb

Head = cp.Head

#: The director's blocks (``ai_director``), by the line each starts with.
DIRECTOR: Tuple[Head, ...] = (
    Head("PLOT CONTEXT:", cb.WIDER, "start", "the plot"),
    Head("RAG CONTEXT", cb.WIDER, "start", "what was found in the project"),
    Head("CHAPTER CONTEXT (excerpt):", cb.WIDER, "start", "the text's opening"),
    Head("CHARACTERS", cb.KNOWN, "start", "the characters"),
    Head("SETTINGS", cb.KNOWN, "start", "the places"),
    Head("CHAPTER PROSE", cb.WORDS, "", "the text"),
    Head("PROSE (grounding", cb.WORDS, "", "the text"),
    Head("Prose passage:", cb.WORDS, "", "the passage"),
    Head("SOURCE DETAIL:", cb.WORDS, "", "the card's detail"),
    Head("Output schema (JSON):", cb.NEVER),
    Head("Return JSON only.", cb.NEVER),
    Head("Task:", cb.NEVER),
    Head("SCENE PROMPT", cb.NEVER),
    Head("Summarize as scene action.", cb.NEVER),
)

#: The card's chat (``conversation_panel``): its system prompt's lines.
CHAT: Tuple[Head, ...] = (
    Head("Source prose excerpt:", cb.WIDER, "start", "the source text"),
    Head("Setting details:", cb.KNOWN, "start", "the place's details"),
    Head("Character details:", cb.KNOWN, "start", "the characters' details"),
    Head("Additional instructions:", cb.NEVER),
    Head("Visual style:", cb.NEVER),
    Head("Characters in scene:", cb.NEVER),
    Head("RULES:", cb.NEVER),
)

#: The slide assistant's system prompt (``slide_agent``): the deck.
SLIDES: Tuple[Head, ...] = (
    Head("CURRENT DECK STATE:", cb.KNOWN, "ends", "the deck's list of slides"),
)

SCENE = 230                 #: one scene of a storyboard, in tokens (name, beat, prompt, names)
ACTION = 190                #: one action (name, action, names, places, scenery, quote)

_mine = threading.local()


def _say(lines: Sequence[str]) -> None:
    got = getattr(_mine, "lines", None)
    if got is None:
        got = _mine.lines = []
    got.extend(x for x in lines if x and x not in got)


def take_lines() -> List[str]:
    """What the last requests on this thread shortened, in words, taken
    once ([] when everything was sent)."""
    got = getattr(_mine, "lines", None) or []
    _mine.lines = []
    return list(got)


def tell(words: str = "") -> str:
    """``words`` with the lines after it, for a screen's status line."""
    return "  ".join(x for x in [words, *take_lines()] if x)


def _parts(text: str, table: Sequence[Head]) -> List[cb.Part]:
    return [cp.piece_part(f"b{i}", p, cp._head_of(p, table))
            for i, p in enumerate(cp.split_at(text, table))]


def ask(llm: Any, task: str, reply: rb.Reply, want: int, prompt: str,
        system: Optional[str] = None, temperature: float = 0.7,
        table: Sequence[Head] = DIRECTOR, system_table: Sequence[Head] = ()) -> str:
    """Send one request, fitted; the model's answer. Raises as
    ``generate_text`` does."""
    got = cp.fit_request(llm, task, reply, want, system=system, prompt=prompt,
                         prompt_parts=_parts(prompt, table) if table else None,
                         system_parts=_parts(system, system_table)
                         if system and system_table else None)
    _say(got.lines)
    return llm.generate_text(got.prompt, got.system or None, max_tokens=got.max_tokens,
                             temperature=temperature)


def rounds(llm: Any, task: str, items: int, each: int, own: int = 60) -> List[int]:
    """How many of ``items`` (``each`` tokens, ``own`` for the format) to ask
    for in each request: all in one when the model's reply holds them."""
    items = max(1, int(items))
    budget = rb.plan(llm, task, rb.Reply(per_item=each, items=items, format=own))
    if budget.enough:
        return [items]
    a_round = max(1, int((budget.reply_tokens / rb.MARGIN - own) // each))
    out = []
    while items > 0:
        out.append(min(a_round, items))
        items -= out[-1]
    return out


def shares(words: Sequence[str], counts: Sequence[int]) -> List[str]:
    """The text in as many parts as there are rounds, each by its share of
    the scenes asked for; every word is in one of them."""
    total, n = max(1, sum(counts)), len(words)
    out, at, done = [], 0, 0
    for c in counts:
        done += c
        end = n if done >= total else n * done // total
        out.append(" ".join(words[at:end]))
        at = end
    return out


def prose_head(words: int) -> str:
    """The text's heading: as it always was for a text of up to 2,500
    words; a longer one is sent whole now, and says so."""
    return "CHAPTER PROSE (first 2500 words):" if words <= 2500 else \
        f"CHAPTER PROSE (all {words:,} words):"


def grounding(prose: str) -> str:
    return " ".join((prose or "").split())


# ── A chat's earlier turns ───────────────────────────────────────────

def folded(llm: Any, task: str, reply: rb.Reply, system: str, turns: Sequence[str],
           last: str) -> str:
    """The card's chat as one prompt: the earlier turns, then ``last``; the
    oldest left out (and said) when they do not all fit. The panel keeps
    them all."""
    turns = list(turns)
    whole = len(turns)
    room = rb.plan(llm, task, reply).room
    # the card's details may be shortened too: the turns keep a quarter
    left = max(room - cb.count_messages(llm, "", system, None),
               int(room * cp.TURNS_SHARE))

    def text() -> str:
        return "".join(turns) + f"\n\nUser: {last}" if turns else last
    while turns and cb.count(llm, text()) > left:
        turns.pop(0)
    if len(turns) < whole:
        n = whole - len(turns)
        _say([f"The {n} earliest message{'s' if n > 1 else ''} left out, to fit the model. "
              "They are still here."])
    return text()


def slide_prompt(llm: Any, prompt: str, system: str) -> str:
    """The slide assistant's prompt, its earlier turns left out from the
    oldest when they do not fit."""
    at = prompt.rfind("\nUser: ")
    if at <= 0 or not prompt.startswith(("User: ", "Assistant: ")):
        return prompt
    earlier, last = prompt[:at], prompt[at + 1:]
    room = rb.plan(llm, "slide assistant", SLIDE_REPLY).room
    left = room - cb.count_messages(llm, last, system, None) - 24
    if cb.count(llm, earlier) <= left:
        return prompt
    short = cb.keep_within(earlier, left, llm, "end")[0] if left > 60 else ""
    _say(["The earliest messages were left out, to fit the model. They are still here."])
    return f"{short}\n{last}" if short else last


SLIDE_REPLY = rb.Reply(tokens=600)        #: a sentence and a handful of tool calls
CHAT_REPLY = rb.Reply(words=260, format=60)


# ── The chapter picker: the passage found anywhere in a long text ─────

def find_passage(llm: Any, build: Any, prose: str, system: str) -> str:
    """The model's answer to ``build(prose)``: the whole text in one request
    when it fits; a longer one read in pieces, in order, until a passage
    that stands in it is found ("" when none is). Before S.9 the middle of
    a long text was never read."""
    reply = rb.Reply(words=350)
    budget = rb.plan(llm, "studio passage", reply)
    if cb.count_messages(llm, build(prose), system, None) <= budget.room:
        return ask(llm, "studio passage", reply, 800, build(prose), system, 0.0) or ""
    room = budget.room - cb.count_messages(llm, build(""), system, None) - 16
    flat = " ".join(prose.split())
    got = ""
    parts = cb.pieces(prose, max(300, room), llm)
    for piece in parts:
        raw = ask(llm, "studio passage", reply, 800, build(piece), system, 0.0) or ""
        bare = " ".join(raw.strip().strip("`\"").split())
        if bare and not bare.upper().startswith("NONE") and bare[:60] in flat:
            _say([f"The text was read in {len(parts)} pieces."])
            return raw
        got = got or ("" if bare.upper().startswith("NONE") else raw)
    _say([f"The text was read in {len(parts)} pieces."])
    return got or "NONE"
