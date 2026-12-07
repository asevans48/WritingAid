"""Beats too long to write in one go, and how to split them (6 Dec, the
writer's request).

A beat is one point in the chapter's outline (an event in the Planner).
Written one beat at a time, a beat that holds several things that happen
asks one request for a long passage: the model cuts it short or hurries.
So before a chapter is written beat by beat, the long ones are found and
a split is offered.

* :func:`long_beats` — the beats that hold more than one moment: three or
  more sentences of what happens, a jump in time or place inside it ("On
  his way home", "that afternoon", "later"), more than
  :data:`MOST_WORDS` words of description, or more words planned than
  :data:`MOST_PLANNED`.
* :func:`split` — one beat as its parts, by plain rules: a new part at
  each jump in time or place and at a new thing happening; a sentence
  that only explains or continues stays with the part before it. At most
  :data:`MOST_PARTS` parts; never a part of a few words.
* :func:`split_plan` — the chapter's beats with the chosen ones split,
  in the shape ``update_chapter_plan`` takes (``replace_events``: one
  Undo, the stage and place on the arc kept in order by ``beat_arc``).

No Qt; no model.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence

MOST_WORDS = 70           # words of description one beat holds comfortably
MOST_PLANNED = 900        # words planned for one beat
MOST_SENTENCES = 3        # sentences of what happens, before a beat is long
MOST_PARTS = 4
FEWEST_WORDS = 6          # a part shorter than this joins the one before

#: A sentence that moves time or place: it starts a new part.
_JUMP = re.compile(
    r"(?i)^\s*(?:(?:on|in|at|by)\s+(?:his|her|their|the)\s+way\b|later\b|afterwards?\b|"
    r"after\s+(?:that|work|dinner|lunch|dark|school|a\s+while)\b|that\s+(?:morning|afternoon|"
    r"evening|night)\b|the\s+next\s+(?:day|morning|night|week)\b|(?:hours|days|weeks)\s+later\b|"
    r"meanwhile\b|back\s+(?:at|in|home)\b|when\s+(?:he|she|they)\s+(?:gets?|got|arrives?|"
    r"returns?)\b|(?:he|she|they|we|i)\s+(?:wakes?|woke)\b|(?:by|at)\s+(?:dawn|dusk|noon|"
    r"midnight|nightfall)\b|on\s+(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b)")
#: Inside a sentence: a jump after a comma ("…, and that night she…").
_JUMP_INSIDE = re.compile(r"(?i),\s+(?:and\s+)?(?:later|that\s+(?:night|evening|afternoon)|"
                          r"the\s+next\s+(?:day|morning))\b")
#: A sentence that explains or goes on with the one before (it stays with it).
_GOES_ON = re.compile(
    r"(?i)^\s*(?:he|she|they|it|his|her|their|its|this|that|these|those|there|but|and|so|"
    r"still|instead|actually|in\s+reality|unable|knowing|which|who|as\s+(?:he|she|they))\b")
#: A sentence of the writer's notes, not of what happens.
_NOTE = re.compile(r"(?i)^\s*(?:this\s+(?:creates|is|shows|sets|builds)|the\s+(?:goal|point|"
                   r"aim)\b|in\s+reality\b|note:|(?:is|are|was|does)\s+(?:she|he|they|it)\b.*\?$)")


def _s(x: Any) -> str:
    return " ".join(str(x if x is not None else "").split()).strip()


def _sentences(text: str) -> List[str]:
    parts = re.split(r"(?:(?<=[.!?…])|(?<=[.!?…][\"”’']))\s+", _s(text))
    return [p.strip() for p in parts if p.strip()]


def _what_happens(b: Dict[str, Any]) -> str:
    """The beat's description without the detail lines ("Who: …")."""
    desc = str(b.get("description") or b.get("happens") or "")
    lines = [ln for ln in desc.split("\n")
             if not re.match(r"^\s*(?:Who|Where|Senses|Left unsaid|Outcome|Turn):", ln)]
    return _s(" ".join(lines))


@dataclass
class Long:
    """One long beat: where it is, why, and the parts it would split into."""
    index: int
    title: str
    why: List[str] = field(default_factory=list)
    parts: List[Dict[str, Any]] = field(default_factory=list)

    def words(self) -> str:
        n = len(self.parts)
        return (f"Beat {self.index + 1}, “{self.title}”, " + " and ".join(self.why)
                + (f": it could be {n} beats." if n > 1 else "."))


def reasons(b: Dict[str, Any]) -> List[str]:
    """Why one beat is long (none when it is not)."""
    what = _what_happens(b)
    sents = [s for s in _sentences(what) if not _NOTE.match(s)]
    why: List[str] = []
    jumps = sum(1 for s in sents[1:] if _JUMP.match(s)) + sum(
        1 for s in sents if _JUMP_INSIDE.search(s))
    if jumps:
        why.append("moves in time or place" if jumps == 1 else
                   f"moves in time or place {jumps} times")
    if len(sents) > MOST_SENTENCES:
        why.append(f"holds {len(sents)} sentences of what happens")
    elif len(what.split()) > MOST_WORDS:
        why.append(f"runs to {len(what.split())} words")
    try:
        planned = int(str(b.get("words") or 0).replace(",", "").split()[0] or 0)
    except (ValueError, IndexError):
        planned = 0
    if planned > MOST_PLANNED:
        why.append(f"is planned at {planned:,} words")
    return why


def _title_of(sentence: str, most: int = 8) -> str:
    clause = re.split(r"[,;:—–]|\s-\s", sentence, maxsplit=1)[0].strip().rstrip(".!?")
    words = clause.split()
    return " ".join(words[:most]) + ("…" if len(words) > most else "")


def split(b: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The beat's parts by plain rules (the beat itself when it cannot be
    split). The first part keeps the beat's title; each part keeps the
    beat's people and place, and the last keeps its outcome."""
    what = _what_happens(b)
    sents = _sentences(what)
    groups: List[List[str]] = []
    for s in sents:
        if not groups:
            groups.append([s])
        elif _JUMP.match(s):
            groups.append([s])
        elif _NOTE.match(s) or _GOES_ON.match(s):
            groups[-1].append(s)
        else:
            groups.append([s])
    # a part of a few words joins the one before
    merged: List[List[str]] = []
    for g in groups:
        if merged and len(" ".join(g).split()) < FEWEST_WORDS:
            merged[-1].extend(g)
        else:
            merged.append(g)
    # at most MOST_PARTS: join the smallest neighbours, never across a jump
    while len(merged) > MOST_PARTS:
        sizes = [len(" ".join(a + b2).split()) + (1000 if _JUMP.match(b2[0]) else 0)
                 for a, b2 in zip(merged, merged[1:])]
        k = sizes.index(min(sizes))
        merged[k:k + 2] = [merged[k] + merged[k + 1]]
    if len(merged) < 2:
        return [dict(b)]
    title = _s(b.get("text") or b.get("title"))
    out = []
    for i, g in enumerate(merged):
        part = {"text": title if i == 0 else _title_of(g[0]), "description": " ".join(g)}
        for k in ("who", "where"):
            if _s(b.get(k)):
                part[k] = b[k]
        if i == len(merged) - 1 and _s(b.get("outcome")):
            part["outcome"] = b["outcome"]
        out.append(part)
    if out[0]["text"] == out[1]["text"]:
        out[1]["text"] = out[1]["text"] + " (2)"
    return out


def long_beats(beats: Sequence[Dict[str, Any]]) -> List[Long]:
    """The long beats, each with its reasons and its parts (only those
    that split into two or more)."""
    out = []
    for i, b in enumerate(beats):
        why = reasons(b)
        if not why:
            continue
        parts = split(b)
        if len(parts) < 2:
            continue
        out.append(Long(i, _s(b.get("text") or b.get("title")), why, parts))
    return out


def beats_of(chapter: Any) -> List[Dict[str, Any]]:
    """The chapter's plan as beats (text, description, stage, place on the
    arc), in order."""
    pl = getattr(chapter, "planning", None)
    events = sorted(getattr(pl, "events", None) or [], key=lambda e: getattr(e, "order", 0))
    return [{"id": e.id, "text": _s(e.text), "description": str(e.description or ""),
             "stage": getattr(e, "stage", "") or "", "completed": bool(e.completed)}
            for e in events]


def split_plan(chapter: Any, which: Optional[Sequence[int]] = None) -> Dict[str, Any]:
    """What ``update_chapter_plan`` is given to split the long beats
    (``which``: their indexes; all long ones when None). A beat that is not
    split keeps its title, so it keeps its event (id, tick)."""
    from src.ai import beat_arc
    beats = beats_of(chapter)
    longs = {lb.index: lb for lb in long_beats(beats)}
    picked = set(longs) if which is None else {i for i in which if i in longs}
    out: List[Dict[str, Any]] = []
    for i, b in enumerate(beats):
        if i in picked:
            for p in longs[i].parts:
                out.append(dict(p, stage=b.get("stage") or ""))
        else:
            out.append({"text": b["text"], "description": b["description"],
                        "stage": b.get("stage") or ""})
    return {"replace_events": beat_arc.shape(out)}
