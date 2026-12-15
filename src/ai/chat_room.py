"""The chat's room, tools and rules, sized to the model (piece A.2, 2 Dec).

The writer: "for larger models, we should allow the chat to have more
context. for instance, we have a configured local model with 200k context
tokens … make sure the appropriate tools are sent for a prompt … help the
ai models be as powerful as possible with task chunking, compacting, and
rules".

* **More context for a larger model** (:func:`scale`): the chat's fixed
  budgets (characters, plot, world, the open chapter, the chapter list)
  were set for a model with about :data:`BASE_ROOM` tokens of room. A
  model with more room (its context in Settings ▸ Models, L.9) has them
  multiplied by its room over that, up to :data:`MAX_SCALE`; a smaller
  or unknown one keeps them as they were (``chat_fit`` still shrinks a
  request that does not fit).
* **The right tools for the message** (:func:`tools_for`): the reading
  tools (``manuscript_tools``) and the rules go with a message about the
  manuscript as a whole, or always with a large model; the lookups as
  before, and now in general chat too when reading.
* **Chunking and compacting** (:func:`rounds`, :func:`part_chars`): a
  chapter is read in parts sized to the room; a reading run may take
  more rounds the larger the model; older rounds are compacted
  (``chat_fit``) as the reading grows, and the rules ask the model to
  keep its notes in its replies so they survive.
"""

from __future__ import annotations

import re
from typing import Any, Tuple

BASE_ROOM = 16_000        # tokens the chat's fixed budgets were set for (a 16K model: as before)
MAX_SCALE = 12.0          # never more than twelve times them
CHARS_PER_TOKEN = 4

LOOKUP_MODES = {"writer", "chapter_focus", "plot", "worldbuilding"}

# A message about the manuscript as a whole, or across chapters.
WHOLE = re.compile(
    r"\b(chapters|book|manuscript|draft|novel|novella|whole|entire|every|all the|across|"
    r"throughout|continuity|consisten\w*|timeline|arcs?|threads?|pacing|repeat\w*|"
    r"which chapter|where (?:does|did|do)|summari[sz]e|go through|read through|each chapter|"
    r"chapter \d+|ch ?\d+)\b", re.IGNORECASE)


def room_tokens(llm: Any, reply_tokens: int = 0) -> Tuple[int, bool]:
    """(tokens of prompt the model takes with this reply, known)."""
    try:
        from src.ai import context_budget as cb
        _ctx, _src, known = cb.context_of(llm)
        return cb.room(llm, reply_tokens), bool(known)
    except Exception:
        return 0, False


def scale(llm: Any, reply_tokens: int = 0) -> float:
    """How many times the fixed budgets this model's room holds (1.0 for a
    small or unknown model)."""
    room, known = room_tokens(llm, reply_tokens)
    if not known or room <= BASE_ROOM:
        return 1.0
    return min(MAX_SCALE, room / BASE_ROOM)


def grow(s: float, *budgets: int) -> Tuple[int, ...]:
    """Each budget times ``s`` (never smaller)."""
    s = max(0.4, float(s or 1.0))                # A.7: a small model's share may be under 1
    return tuple(int(b * s) for b in budgets)


def chars(base: int, s: float) -> int:
    return int(base * max(0.4, float(s or 1.0)))


def tools_for(message: str, mode: str, s: float) -> Tuple[bool, bool]:
    """(the lookups, the reading tools and rules) for this message."""
    whole = bool(WHOLE.search(message or ""))
    if mode == "writer":                         # writing prose: read only when asked to
        reading = whole
    else:
        reading = whole or s >= 2.0              # a large model always may
    lookups = mode in LOOKUP_MODES or reading
    return lookups, reading


def rounds(s: float, reading: bool) -> int:
    """How many rounds of tool calls before the answer: 2 as before; a
    reading run more, the larger the model (at most 12)."""
    if not reading:
        return 2
    return int(min(12, 4 + max(1.0, s)))


def part_chars(llm: Any, reply_tokens: int = 0) -> int:
    """One part of a chapter: about a third of the room, in characters."""
    room, known = room_tokens(llm, reply_tokens)
    if not known or room <= 0:
        room = BASE_ROOM
    return max(4_000, min(400_000, room * CHARS_PER_TOKEN // 3))


def reading_block(llm: Any, reply_tokens: int = 0) -> str:
    """The reading tools and the rules, with this model's figures."""
    room, known = room_tokens(llm, reply_tokens)
    words = (room * 3 // 4) if known and room else BASE_ROOM * 3 // 4
    part_words = part_chars(llm, reply_tokens) // 6
    from src.ai.chat_short import say            # X.13: the kind's words (never the tags' names)
    return say(None, _reading_block(words, part_words))


def _reading_block(words: int, part_words: int) -> str:
    return f"""=== READING TOOLS: the whole manuscript ===
<manuscript_map>{{}}</manuscript_map>
  → Every chapter in order: number, title, words, point of view, one line on it. Start here for any question about more than one chapter.
<read_chapter>{{"ref": "3", "part": 1}}</read_chapter>
  → The chapter's full text, one part at a time (about {part_words:,} words a part). A long chapter's part ends with the tag for the next part.
<find_in_manuscript>{{"query": "the brass key"}}</find_in_manuscript>
  → Every place those words appear, chapter by chapter, with the sentence around them. Use it for continuity, names and repeated details before reading whole chapters.

=== RULES FOR WORKING THROUGH A LONG MANUSCRIPT ===
1. You can hold about {words:,} words at once, this prompt included. Plan before you read: say in one line which chapters you need and in what order.
2. Read in chunks: a few chapters (or parts) a round, in order. Ask only for what the question needs; use find_in_manuscript to locate before you read.
3. After each chunk, write NOTES in your reply: the chapter number, what you found, and a short quote for anything you will rely on. Older rounds may be compacted into a summary to make room; your notes are what survives.
4. Never say you read a chapter you did not fetch. Cite chapters by number ("Ch 7") and quote briefly.
5. When you have enough, stop reading and answer. Say plainly which chapters you did not read, if any.
6. For a question about the whole book, give a short running summary of what you read, then the answer.
7. Do not repeat the manuscript back; the writer has it. Give findings, places and suggestions.
8. Use the tags exactly as shown, in your reply, with nothing else on their lines; the app runs them and sends the results back."""
