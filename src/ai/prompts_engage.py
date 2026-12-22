"""Prompt 19, Reader engagement (piece C.17; character_prompts.md, prompt 19):
the prompt, its parser and the figure of the scan that goes with it.

A prompt in its own module (rule 14; C.9's pattern): it registers into the
one registry, ``character_prompts.PROMPTS``, and ``character_prompts``
imports it at its end (``PROMPT_MODULES``). The words read (the highlight,
or the scene at the cursor) are chosen by the Tests tab; the scan is
``reader_engagement``'s; this module only words the prompt and reads the
answer. No Qt.

The pull is the Reader's pull scale (``chapter_digest.PULL_SCALE``: 1 a
reader may stop here, 3 fine, 5 can't stop), asked of the passage's last
line: no second scale.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from src.ai import character_prompts as cp
from src.ai import tests_words

KEY = "engage"
cp.PROMPTS[KEY] = cp.Prompt(KEY, 19, "Reader engagement", "C.17",
                            cp.READING_TEMPERATURE, cp.READING_TOKENS)

MARKS = ("HELD", "DRIFTED", "SKIMMED")
NONE = "NONE"
LOST_MAX, LOST_MAX_COMPACT = 3, 1
GROUP_OVER = 12                  # compact: a passage over this many paragraphs is read
GROUP = 3                        # in groups of three (prompt 18's way)

ENGAGE_SYSTEM = ("You are an ordinary reader of this kind of story, reading for pleasure, not "
                 "an editor. Say honestly where you were held, where your attention drifted "
                 "and where you would skim. You are one reader. You quote the passage and you "
                 "never rewrite.")


def pull_scale() -> str:
    """The Reader's pull scale, as the book check words it."""
    from src.ai import chapter_digest
    return chapter_digest.PULL_SCALE


def grouped(paragraphs: int, compact: bool) -> bool:
    """The compact prompt reads a long passage in groups of three."""
    return bool(compact) and paragraphs > GROUP_OVER


# ── The prompt ─────────────────────────────────────────────────────────

@tests_words.standard("engage", ENGAGE_SYSTEM)   # S.12
def engage_prompt(numbered: str, paragraphs: int, compact: bool = False):
    """(system, user) for prompt 19. ``numbered``: the passage, paragraphs
    numbered; ``paragraphs``: how many; ``compact``: a local model (one LOST
    ME; a passage over 12 paragraphs read in groups of three)."""
    marks = ", ".join(MARKS[:-1]) + f" or {MARKS[-1]}"
    parts = ["THE PASSAGE (paragraphs numbered):", numbered, ""]
    if grouped(paragraphs, compact):
        parts += [f"First, one line for each group of {GROUP} paragraphs (1 to {GROUP}, "
                  f"{GROUP + 1} to {2 * GROUP}, and so on), giving the group's first paragraph:",
                  f"P: <first paragraph of the group> | {marks}"]
    else:
        parts += ["First, one line per paragraph:", f"P: <number> | {marks}"]
    lost = ("(one LOST ME line, or LOST ME: NONE)" if compact else
            f"(one LOST ME line for each, up to {LOST_MAX}, or LOST ME: NONE)")
    parts += ["Then:",
              "BEST: \"<the exact words that held you most, under 20 words>\" [<paragraph>] | "
              "<why, under 15 words>",
              "LOST ME: \"<exact words where you drifted>\" [<paragraph>] | <why, under 15 "
              "words>",
              lost,
              f"PULL: <1-5: how much you want to read on after the last line ({pull_scale()})>",
              "Quote only words that are in the passage."]
    return ENGAGE_SYSTEM, "\n".join(parts)


# ── Reading the answer ─────────────────────────────────────────────────

_P_LINE = re.compile(r"^\W*P(?:ARA(?:GRAPH)?)?\s*[:.]?\s*(\d+)\s*(?:\||:|-|–)\s*\**\s*"
                     r"(HELD|DRIFTED|DRIFT|SKIMMED|SKIM)\b", re.I)


def _place(passage: cp.Passage, field: str):
    """(quote, start, end, paragraph) of a '"words" [2]' field in the
    passage; None when no quote is given; ("", -1, -1, 0) when it is not
    there."""
    quote, para = cp._quote_and_paragraph(re.sub(r"\[\s*(?:paragraph|para|p)\.?\s*(\d+)\s*\]",
                                                 r"[\1]", field or "", flags=re.I))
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
        return "", -1, -1, 0
    return (passage.text[where[0]:where[1]], where[0], where[1],
            passage.paragraph_at(where[0]))


def _pull(value: str) -> Optional[int]:
    m = re.search(r"\b([1-5])\b", value or "")
    return int(m.group(1)) if m else None


def _mark(word: str) -> str:
    w = (word or "").upper()
    return "drifted" if w.startswith("DRIFT") else "skimmed" if w.startswith("SKIM") else "held"


def parse_engage(reply: str, passage: cp.Passage, compact: bool = False) -> Dict[str, Any]:
    """{"marks": ["held" | "drifted" | "skimmed" | None per paragraph],
    "best": {quote, start, end, para, why} or None, "lost": [{quote, start,
    end, para, why}], "lost_none": bool, "pull": 1-5 or None, "grouped":
    bool, "dropped": n (quotes not in the passage)}. Offsets are in the
    passage. Raises ``Unreadable`` when no ``P`` line can be read."""
    body = cp.strip_thinking(reply or "").replace("’", "'")
    n = len(passage.paragraphs)
    by_group = grouped(n, compact)
    marks: List[Optional[str]] = [None] * n
    out: Dict[str, Any] = {"marks": marks, "best": None, "lost": [], "lost_none": False,
                           "pull": None, "grouped": by_group, "dropped": 0}
    seen = False
    for raw in body.splitlines():
        m = _P_LINE.match(raw.strip())
        if not m:
            continue
        first, mark = int(m.group(1)), _mark(m.group(2))
        span = range(first, min(n, first + GROUP - 1) + 1) if by_group else range(first, first + 1)
        for p in span:
            if 1 <= p <= n and marks[p - 1] is None:
                marks[p - 1] = mark
                seen = True
    if not seen:
        raise cp.Unreadable("no P line with HELD, DRIFTED or SKIMMED")
    most = LOST_MAX_COMPACT if compact else LOST_MAX
    for key, value in cp._key_lines(body):
        key = key.strip("*_ ")
        f = cp._fields(value)
        if key == "BEST" and out["best"] is None:
            got = _place(passage, f[0] if f else "")
            if got is None:
                continue
            if got[1] < 0:
                out["dropped"] += 1
                continue
            out["best"] = {"quote": got[0], "start": got[1], "end": got[2], "para": got[3],
                           "why": cp._clip(f[1], 120) if len(f) > 1 else ""}
        elif key in ("LOST ME", "LOST") and not out["lost_none"]:
            if not f or not f[0] or f[0].upper().startswith(NONE):
                if not out["lost"]:
                    out["lost_none"] = True
                continue
            if len(out["lost"]) >= most:
                continue
            got = _place(passage, f[0])
            if got is None:
                continue
            if got[1] < 0:
                out["dropped"] += 1
                continue
            if any(l["start"] == got[1] for l in out["lost"]):
                continue
            out["lost"].append({"quote": got[0], "start": got[1], "end": got[2],
                                "para": got[3], "why": cp._clip(f[1], 120) if len(f) > 1 else ""})
        elif key == "PULL" and out["pull"] is None:
            out["pull"] = _pull(value)
    return out


# ── The scan's figure (T6) ─────────────────────────────────────────────
# Measured on ``benchmark/characters/engage.json`` by
# ``scripts/score_character_tests.py --test engage``: 16 short passages
# written for it, 49 paragraphs, 9 marked as where a reader drifts. For each
# part of the scan: the paragraphs it names (``named``) and how many of those
# are marked drifts (``right``); ``together``: the marked drifts the parts
# shown find between them.
ENGAGE_SCAN_SCORE = {"passages": 16, "paragraphs": 49, "marked": 9, "together": 4,
                     "long": {"named": 2, "right": 1},
                     "back": {"named": 2, "right": 2},
                     "described": {"named": 2, "right": 1}}
PARTS = ("long", "back", "described")
PART_WORDS = {"long": "long paragraphs with no dialogue or action",
              "back": "runs of sentences that look back",
              "described": "stretches the Overly descriptive scan nominates"}


def part_meets(part: str) -> bool:
    """A part of the scan is shown when two in five of the paragraphs it
    names on the marked passages are where a reader drifts (T6)."""
    s = ENGAGE_SCAN_SCORE.get(part) or {}
    return s.get("named", 0) > 0 and s.get("right", 0) >= cp.SHOW_AT * s["named"]


def scan_meets() -> bool:
    return any(part_meets(p) for p in PARTS)


def scan_figure() -> str:
    s = ENGAGE_SCAN_SCORE
    if not s["marked"]:
        return "not yet measured on marked passages"
    bits = []
    for part in PARTS:
        p = s[part]
        bits.append(f"{PART_WORDS[part]}, {p['right']} of {p['named']} named"
                    + ("" if part_meets(part) else " (not shown: below two in five)"))
    return (f"on {s['paragraphs']} marked paragraphs, where a reader drifts: "
            + "; ".join(bits) + f"; together they find {s['together']} of the {s['marked']} "
            "marked drifts")
