"""Prompt 18, Pacing and tension (piece C.16; character_prompts.md, prompt 18):
the prompt and its parser.

A prompt in its own module (rule 14; C.9's pattern): it registers into the
one registry, ``character_prompts.PROMPTS``, and ``character_prompts``
imports it at its end (``PROMPT_MODULES``). The words read (the highlight,
or the scene at the cursor) are chosen by the Tests tab; the measures are
``passage_pace``'s; this module only words the prompt and reads the answer.
No Qt.

The tension is the tension curve's own scale (``scene_tension.SCALE``: 1
calm to 5 peak), asked of each paragraph: no second scale.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from src.ai import character_prompts as cp
from src.ai import tests_words

KEY = "pace"
cp.PROMPTS[KEY] = cp.Prompt(KEY, 18, "Pacing and tension", "C.16",
                            cp.READING_TEMPERATURE, cp.READING_TOKENS)

MOVES = ("RISES", "HOLDS", "EASES")
SHAPES = ("BUILDS", "FALLS", "FLAT", "WAVES", "SPIKES")
NONE = "NONE"
GROUP_OVER = 12                  # compact: a passage over this many paragraphs is read
GROUP = 3                        # in groups of three
LOWEST, HIGHEST = 1, 5           # the tension curve's scale

PACE_SYSTEM = ("You are a careful fiction editor reading for tension: how much is at stake "
               "for the reader in each paragraph, and whether it rises, holds or lets go. You "
               "quote the passage. You never rewrite.")


def scale() -> str:
    """The tension curve's scale, as 7.2 words it (one line per value)."""
    from src.ai import scene_tension
    return scene_tension.SCALE.rstrip("\n")


def scale_word(value: Any) -> str:
    """"high" for 4: the curve's own word for a value ("" when none)."""
    for line in scale().splitlines():
        head = line.split(":", 1)[0].split()
        if len(head) >= 2 and head[0] == str(value):
            return head[1]
    return ""


def low() -> int:
    """At or below this a paragraph is calm or low (F.6's ``LOW_TENSION``)."""
    from src.ai import hook_retention
    return hook_retention.LOW_TENSION


def grouped(paragraphs: int, compact: bool) -> bool:
    """The compact prompt reads a long passage in groups of three."""
    return bool(compact) and paragraphs > GROUP_OVER


# ── The prompt ─────────────────────────────────────────────────────────

@tests_words.standard("pace", PACE_SYSTEM)   # S.12
def pace_prompt(numbered: str, paragraphs: int, compact: bool = False):
    """(system, user) for prompt 18. ``numbered``: the passage, paragraphs
    numbered; ``paragraphs``: how many; ``compact``: a local model (a
    passage over 12 paragraphs read in groups of three)."""
    parts = ["THE PASSAGE (paragraphs numbered):", numbered, "",
             "The tension scale:", scale(), ""]
    if grouped(paragraphs, compact):
        parts += [f"First, one line for each group of {GROUP} paragraphs (1 to {GROUP}, "
                  f"{GROUP + 1} to {2 * GROUP}, and so on), giving the group's first paragraph:",
                  f"P: <first paragraph of the group> | <tension {LOWEST}-{HIGHEST}> | "
                  + ", ".join(MOVES[:-1]) + f" or {MOVES[-1]}"]
    else:
        parts += ["First, one line per paragraph:",
                  f"P: <number> | <tension {LOWEST}-{HIGHEST}> | "
                  + ", ".join(MOVES[:-1]) + f" or {MOVES[-1]}"]
    parts += ["Then:",
              "PEAK: <paragraph> | \"<exact words, under 15 words>\"",
              "LULL: <paragraph> | \"<exact words>\" | <what slows it, under 15 words>",
              "(one LULL line for each lull, or LULL: NONE)",
              "SHAPE: " + ", ".join(SHAPES[:-1]) + f" or {SHAPES[-1]}",
              "Quote only words that are in the passage."]
    return PACE_SYSTEM, "\n".join(parts)


# ── Reading the answer ─────────────────────────────────────────────────

_P_LINE = re.compile(r"^\W*P(?:ARA(?:GRAPH)?)?\s*[:.]?\s*(\d+)\s*(?:\||:|-|–)\s*(\d)\b"
                     r"[^|\n]*(?:\|\s*\**([A-Za-z]+))?", re.I)


def _value(n: int) -> int:
    """A tension on the curve's scale (a 0 is read as 1, calm)."""
    return max(LOWEST, min(HIGHEST, int(n)))


def _place(passage: cp.Passage, para: Optional[int], quote: str):
    """(quote, start, end, paragraph) in the passage, or None when the words
    are not there. The paragraph given is tried first."""
    quote = cp._clean_quote(quote or "")
    if not quote:
        return None
    where = None
    if para is not None and 1 <= para <= len(passage.paragraphs):
        off, words = passage.paragraphs[para - 1]
        got = cp.find_quote(words, quote)
        if got is not None:
            where = (off + got[0], off + got[1])
    if where is None:
        where = cp.find_quote(passage.text, quote)
    if where is None:
        return None
    return (passage.text[where[0]:where[1]], where[0], where[1],
            passage.paragraph_at(where[0]))


def _para_and_quote(fields: List[str]):
    """'4 | "words"' (or '"words" [4]') → (4, "words")."""
    para = None
    quote = ""
    for f in fields:
        m = re.fullmatch(r"\[?\s*(?:paragraph|para|p)?\.?\s*(\d+)\s*\]?", f or "", re.I)
        if m and para is None:
            para = int(m.group(1))
            continue
        if not quote and f and f.upper() != NONE:
            q, p = cp._quote_and_paragraph(f)
            quote = q
            if para is None and p is not None:
                para = p
    return para, quote


def parse_pace(reply: str, passage: cp.Passage, compact: bool = False) -> Dict[str, Any]:
    """{"tension": [1-5 or None per paragraph], "moves": [str per paragraph],
    "peak": {quote, start, end, para} or None, "lulls": [{quote, start, end,
    para, why}], "lull_none": bool, "shape": "builds" … or "", "grouped":
    bool, "dropped": n (quotes not in the passage)}. Offsets are in the
    passage. Raises ``Unreadable`` when no ``P`` line can be read."""
    body = cp.strip_thinking(reply or "").replace("’", "'")
    n = len(passage.paragraphs)
    by_group = grouped(n, compact)
    tension: List[Optional[int]] = [None] * n
    moves = [""] * n
    out: Dict[str, Any] = {"tension": tension, "moves": moves, "peak": None, "lulls": [],
                           "lull_none": False, "shape": "", "grouped": by_group, "dropped": 0}
    seen = False
    for raw in body.splitlines():
        m = _P_LINE.match(raw.strip())
        if not m:
            continue
        first, value = int(m.group(1)), _value(int(m.group(2)))
        move = (m.group(3) or "").upper()
        span = range(first, min(n, first + GROUP - 1) + 1) if by_group else range(first, first + 1)
        for p in span:
            if 1 <= p <= n and tension[p - 1] is None:
                tension[p - 1] = value
                moves[p - 1] = move.lower() if move in MOVES else ""
                seen = True
    if not seen:
        raise cp.Unreadable("no P line with a tension")
    for key, value in cp._key_lines(body):
        key = key.strip("*_ ")
        f = cp._fields(value)
        if key == "PEAK" and out["peak"] is None:
            para, quote = _para_and_quote(f)
            if not quote:
                continue
            got = _place(passage, para, quote)
            if got is None:
                out["dropped"] += 1
                continue
            out["peak"] = {"quote": got[0], "start": got[1], "end": got[2], "para": got[3]}
        elif key == "LULL" and not out["lull_none"]:
            if not f or not f[0] or f[0].upper().startswith(NONE):
                if not out["lulls"]:
                    out["lull_none"] = True
                continue
            para, quote = _para_and_quote(f[:2])
            if not quote:
                continue
            got = _place(passage, para, quote)
            if got is None:
                out["dropped"] += 1
                continue
            why = cp._clip(f[2], 120) if len(f) > 2 else ""
            if any(l["start"] == got[1] for l in out["lulls"]):
                continue
            out["lulls"].append({"quote": got[0], "start": got[1], "end": got[2],
                                 "para": got[3], "why": why})
        elif key == "SHAPE" and not out["shape"]:
            word = re.sub(r"[^A-Z]", "", (value.split() or [""])[0].upper())
            if word in SHAPES:
                out["shape"] = word.lower()
    return out


def flat_and_low(got: Dict[str, Any]) -> bool:
    """FLAT, and every paragraph read is calm or low: the model's note."""
    values = [v for v in got.get("tension") or [] if v is not None]
    return got.get("shape") == "flat" and bool(values) and max(values) <= low()
