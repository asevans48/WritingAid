"""Drafting's requests fitted to the model (piece X.9).

Small helpers for ``draft_engine`` and ``beat_draft``: what a beat's reply
must be (:func:`beat_reply`), the outline cut to the beats around the one
being written (:func:`outline_around`), and the parts a chapter written
beat by beat adds, ranked (:func:`extra_parts`). The outline asked in
rounds of beats is :func:`outline_rounds`.

No Qt here.
"""

from __future__ import annotations

from typing import Any, List, Sequence

from src.ai import context_budget as cb
from src.ai import request_budget as rb

AROUND = 2                 #: beats either side of the one written, when the outline is cut
#: Tokens one beat of an outline takes in its JSON (title, what happens, who,
#: where, when, its work, words, what it leaves: eleven fields; measured on
#: the invented outlines of the sweep at about 120 words a beat).
PER_BEAT = 160
OUTLINE_FORMAT = 40        #: the JSON's own brackets and keys around the beats
LEAST_BEATS = 3            #: an outline asked in rounds asks at least this many a round


def beat_reply(want: int) -> rb.Reply:
    """A beat's reply: before X.9 ``max(900, words × 3)`` tokens, kept as
    the need."""
    return rb.Reply(tokens=int(want))


def outline_around(marked: Sequence[str], group: Sequence[int], around: int = AROUND) -> str:
    """THE OUTLINE with only the beats around ``group`` (its outline form,
    rank 4's shorter text): the beats ``around`` either side, the others
    named by a line that says how many were left out."""
    if not marked or not group:
        return "THE OUTLINE:\n" + "\n".join(marked)
    lo = max(0, min(group) - around)
    hi = min(len(marked), max(group) + around + 1)
    if lo == 0 and hi == len(marked):
        return "THE OUTLINE:\n" + "\n".join(marked)
    lines: List[str] = []
    if lo > 0:
        lines.append(f"(beats 1 to {lo} come before, not shown)" if lo > 1
                     else "(beat 1 comes before, not shown)")
    lines += list(marked[lo:hi])
    if hi < len(marked):
        lines.append(f"(beats {hi + 1} to {len(marked)} come after, not shown)"
                     if hi + 1 < len(marked) else f"(beat {hi + 1} comes after, not shown)")
    return "THE OUTLINE:\n" + "\n".join(lines)


_EXTRA = (("THE WORLD, AS THIS BEAT NAMES IT", cb.KNOWN, "the world this beat names"),
          ("THE WRITER'S ANSWERS FOR THIS BEAT", cb.NEVER, "the writer's answers"),
          ("HOW THIS BEAT BEGINS AND ENDS", cb.NEVER, "how the beat begins and ends"),
          ("From other subprojects of this project", cb.WIDER,
           "what the other subprojects hold"))                                  # J.11


def extra_parts(blocks: Sequence[str]) -> List[cb.Part]:
    """``beat_draft``'s added blocks as ranked parts: the world what the app
    knows (its entries, the first kept); the writer's answers and how the
    beat begins and ends never cut; the passages the writer keeps word for
    word as items, the first kept (one left out is put in at the beat's
    end by ``beat_draft.put_keeps``, never lost)."""
    from src.ai.beat_draft import KEEP_HEAD
    out: List[cb.Part] = []
    for block in blocks:
        first = block.split("\n", 1)[0]
        if block.startswith(KEEP_HEAD):
            items = block.split("\n\n")
            out.append(cb.Part("kept passages", block, cb.KNOWN, "the passages you keep "
                               "(put in at the beat's end instead)", items=items,
                               joiner="\n\n"))
            continue
        for head, rank, label in _EXTRA:
            if first.startswith(head):
                part = cb.Part(head.lower(), block, rank, label)
                if rank == cb.KNOWN:
                    part.head = first + "\n"
                    part.items = block.split("\n")[1:]
                out.append(part)
                break
        else:
            out.append(cb.Part(f"added {len(out) + 1}", block, cb.KNOWN, "a part added",
                               keep="start"))
    return out


# ── The outline, in rounds when one reply is not enough ─────────────────

def outline_reply(beats: int) -> rb.Reply:
    """What an outline of ``beats`` beats takes (B14: 2,400 tokens before
    X.9, for up to twenty beats of eleven fields)."""
    return rb.Reply(per_item=PER_BEAT, items=max(1, int(beats)), format=OUTLINE_FORMAT)


def beats_wanted(plan: Sequence[Any], words: int) -> int:
    """How many beats the outline asks for: the plan's (the model may add
    beats between them), or one for each about 400 words of the length
    wanted; at least 3, at most 20 unless the plan has more."""
    by_length = max(3, min(20, int(words or 3000) // 400))
    return max(len(plan or ()), by_length)


def rounds_of(llm: Any, beats: int) -> List[range]:
    """The beats asked for in each round (a range of 0-based indices): one
    round when one reply holds them all, else as many beats a round as
    the model's reply holds."""
    budget = rb.plan(llm, "draft: outline", outline_reply(beats))
    if budget.enough or beats <= LEAST_BEATS:
        return [range(0, beats)]
    each = max(LEAST_BEATS, (budget.reply_tokens - OUTLINE_FORMAT) * 10 // 11 // PER_BEAT)
    return [range(i, min(beats, i + each)) for i in range(0, beats, each)]


CUT_OUTLINE = ("The model's reply stopped before the outline was finished, so what it gave "
               "is not used as a whole outline. A model with a longer reply for Writing, in "
               "Settings ▸ Task Routing, gives the whole outline.")
SHORT_OUTLINE = ("The model gave no beats for part of the outline, so it holds only the beats "
                 "before that.")


def json_cut(raw: str, finish: str = "", max_tokens: int = 0) -> bool:
    """True when a JSON reply was cut at the model's limit: the server's
    word when it gives one; else it does not close (its last mark is not
    ``}`` or ``]``, a code fence aside) and it is near ``max_tokens``."""
    text = (raw or "").strip()
    if not text:
        return False
    if finish:
        return finish == "length"
    if text.endswith("```"):
        text = text[:-3].rstrip()
    if text.endswith(("}", "]")):
        return False
    from src.ai import model_room
    return not max_tokens or len(text) // model_room.CHARS_PER_TOKEN + 1 >= 0.8 * max_tokens


def round_part(r: range, total: int, before: Sequence[dict]) -> cb.Part:
    """The line that asks one round of an outline for its beats only."""
    lines = [f"THIS REPLY: write only beats {r.start + 1} to {r.stop} of the {total} "
             f"(the rest are asked for in another reply). Number them from {r.start + 1}."]
    if before:
        lines.append("THE BEATS ALREADY WRITTEN (go on from them; do not repeat them):")
        lines += [f"{i}. {b.get('text', '')}: {b.get('description', '')}"
                  for i, b in enumerate(before, 1)]
    return cb.Part("this round", "\n".join(lines))


# ── Ideas and the interview ─────────────────────────────────────────────

PER_IDEA = 130             #: tokens: one idea's JSON (its kind, text, what it rests on, serves, adds)
PER_QUESTION = 150         #: tokens: one question worded, why, and up to three choices


def ideas_reply(n: int) -> rb.Reply:
    return rb.Reply(per_item=PER_IDEA, items=max(1, int(n)), format=30)


def interview_reply(n: int) -> rb.Reply:
    return rb.Reply(per_item=PER_QUESTION, items=max(1, int(n)), format=30)
