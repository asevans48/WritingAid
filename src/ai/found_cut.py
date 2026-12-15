"""Found context cut at the edges of what was found (piece X.2, findings
S3 and S4).

What the search finds is a list of items (a character's card, a piece of
a chapter, an article). Before X.2 it was cut by a count of characters
taken as tokens, mid-item and mid-sentence, and the gathering stopped at
the first item that did not fit, so one long item at the top returned
nothing.

* :func:`gather`: items into a room of tokens, counted by
  ``context_budget.count`` (the model's own tokenizer when it is loaded,
  the careful estimate otherwise). An item that does not fit is trimmed
  to whole sentences from its start, or skipped when too little of it
  would be left; the gathering goes on to the next item either way.
* :func:`keep_whole`: found context already written out (the chat's
  ``  - [kind] name: …`` lines, or the ``[KIND: name]`` blocks joined by
  ``---``) cut to a room of tokens at an item's edge.
* :func:`within_chars`: one item's text cut to whole sentences within a
  number of characters (a per-item ceiling that is in characters).

The chat fetches its found context by a figure in tokens (1,500 times
the model's share) and then kept its first 1,500 *characters*, about a
quarter of what it fetched, cut mid-item. Since X.2 the chat's figure is
read as tokens, as the fetch reads it, and the cut is :func:`keep_whole`.

No Qt here.
"""

from __future__ import annotations

import re
from typing import Any, Callable, List, Optional, Sequence, Tuple

#: An item trimmed to less than this many tokens is left out instead.
MIN_TRIMMED = 40

# A sentence: up to and including its closing mark (and any quote or
# bracket after it) where a space or the end follows; or a line.
_SENTENCE = re.compile(r'.*?(?:[.!?…]+["\'”’)\]]*(?=\s|$)|\n|$)', re.S)
# Where one written-out item starts: a chat line ("  - [kind] …"), or its
# closing "  …N more matches" line.
_LINE_ITEM = re.compile(r"\n(?=  - \[|  …)")
_BLOCKS = "\n---\n"


def count(text: str, llm: Any = None) -> int:
    from src.ai import context_budget
    return context_budget.count(llm, text)


def sentences(text: str) -> List[str]:
    """``text`` in sentences, each with the space after it, so that
    joining them gives ``text`` back."""
    out: List[str] = []
    pos = 0
    n = len(text or "")
    while pos < n:
        m = _SENTENCE.match(text, pos)
        end = m.end() if m and m.end() > pos else n
        while end < n and text[end] in " \t":      # the space after it goes with it
            end += 1
        out.append(text[pos:end])
        pos = end
    return out


def _within(text: str, fits: Callable[[str], bool]) -> str:
    """The longest run of whole sentences from the start of ``text`` that
    ``fits``; "" when not even the first does."""
    kept = ""
    for s in sentences(text):
        if not fits(kept + s):
            break
        kept += s
    return kept.rstrip()


def within_tokens(text: str, tokens: int, llm: Any = None) -> str:
    """``text`` cut to whole sentences within ``tokens``."""
    if count(text, llm) <= tokens:
        return text
    return _within(text, lambda t: count(t, llm) <= tokens)


def within_chars(text: str, chars: int) -> str:
    """``text`` cut to whole sentences within ``chars`` characters. When
    even its first sentence is longer, it is cut at a word with " …"
    after it (as before X.2), so the item is not lost."""
    text = text or ""
    if len(text) <= chars:
        return text
    kept = _within(text, lambda t: len(t.rstrip()) <= chars)
    if kept:
        return kept
    head = text[:chars]
    space = head.rfind(" ")
    return (head[:space] if space > chars // 2 else head).rstrip() + " …"


def gather(items: Sequence[Tuple[str, str, str]], room: int, llm: Any = None,
           joiner: str = "\n---\n") -> Tuple[List[str], int]:
    """(the blocks kept, the tokens they take) for ``items``, each
    ``(head, body, tail)`` written out as ``head + body + tail``, in a
    room of ``room`` tokens. An item too long for what is left keeps its
    head and tail and whole sentences of its body from the start, within
    half of what is left (so the items after it still come), if at least
    :data:`MIN_TRIMMED` tokens of it are kept; otherwise it is skipped.
    Either way the next item is tried."""
    kept: List[str] = []
    used = 0
    join_cost = count(joiner, llm) if joiner.strip() else 0
    for head, body, tail in items:
        left = room - used - (join_cost if kept else 0)
        if left < MIN_TRIMMED:
            break
        block = head + body + tail
        cost = count(block, llm)
        if cost > left:
            frame = count(head + tail, llm)
            if left - frame < MIN_TRIMMED:
                continue
            # Half of what is left at most, so the items after it still come.
            short = within_tokens(body, max(MIN_TRIMMED, left // 2 - frame), llm)
            if count(short, llm) < MIN_TRIMMED:
                continue
            block = head + short + tail
            cost = count(block, llm)
            if cost > left:
                continue
        kept.append(block)
        used += cost + (join_cost if len(kept) > 1 else 0)
    return kept, used


def items(text: str) -> Tuple[str, List[str], str]:
    """(what comes before the first item, the items, the joiner) of
    found context written out."""
    if _BLOCKS in text:
        parts = text.split(_BLOCKS)
        first = parts[0]
        head = ""
        if first.startswith("RELEVANT CONTEXT:"):
            nl = first.find("\n\n")
            if nl >= 0:
                head, parts[0] = first[:nl + 2], first[nl + 2:]
        return head, parts, _BLOCKS
    return "", _LINE_ITEM.split(text), "\n"


def keep_whole(text: str, tokens: int, llm: Optional[Any] = None) -> str:
    """Found context ``text`` within ``tokens``, cut at an item's edge: whole
    items while they fit; one that does not is trimmed to whole sentences
    (or left out) and the next is tried. The text unchanged when it fits."""
    if not text or count(text, llm) <= tokens:
        return text or ""
    head, parts, joiner = items(text)
    room = tokens - count(head, llm)
    split = []
    for p in parts:
        nl = p.find(": ") if p.startswith("  - [") else p.find("\n")
        cut = nl + (2 if p.startswith("  - [") else 1) if nl >= 0 else 0
        split.append((p[:cut], p[cut:], ""))
    kept, _ = gather(split, room, llm, joiner=joiner)
    return (head + joiner.join(kept)) if kept else ""
