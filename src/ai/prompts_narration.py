"""Prompt 15, Whose narration? (piece C.12; character_prompts.md, prompt 15):
the prompt, its parser and the figure of the scan that goes with it.

A prompt in its own module (rule 14; C.9's pattern): it registers into the
one registry, ``character_prompts.PROMPTS``, and ``character_prompts``
imports it at its end (``PROMPT_MODULES``). The app (``whose_narration``)
sends passages of narration with the dialogue removed and the narrators'
names replaced by ``[N]``, and two samples of each narrator's telling from
their other chapters (one compact); never a passage's own chapter among its
narrator's samples, never a note or a secret. No Qt.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Sequence, Tuple

from src.ai import character_prompts as cp
from src.ai import tests_words

KEY = "narration"
cp.PROMPTS[KEY] = cp.Prompt(KEY, 15, "Whose narration?", "C.12", cp.READING_TEMPERATURE,
                            cp.READING_TOKENS)

NARRATORS_FULL, NARRATORS_COMPACT = 4, 3
PASSAGES_FULL, PASSAGES_COMPACT = 8, 5
SAMPLES_FULL, SAMPLES_COMPACT = 2, 1
SAMPLE_WORDS_FULL, SAMPLE_WORDS_COMPACT = 120, 80
PASSAGE_WORDS = 120
HIDDEN = "[N]"

NARRATION_SYSTEM = ("You are a careful reader listening to how a story is told. You are shown "
                    "how each narrator usually tells it, and then some passages with the names "
                    "removed. You say whose telling each one is, from the way it is told, not "
                    "from what happens.")


@tests_words.standard("narration", NARRATION_SYSTEM)   # S.12
def narration_prompt(narrators: Sequence[Tuple[str, Sequence[str]]], passages: Sequence[str],
                     compact: bool = False) -> Tuple[str, str]:
    """(system, user) for prompt 15. ``narrators``: [(name, samples of their
    telling from their other chapters)], at most 4 (3 compact) with two
    samples each (one compact); ``passages``: narration with the names
    removed, at most 8 (5 compact). The reason is full only."""
    n_narr = NARRATORS_COMPACT if compact else NARRATORS_FULL
    n_samples = SAMPLES_COMPACT if compact else SAMPLES_FULL
    n_pass = PASSAGES_COMPACT if compact else PASSAGES_FULL
    parts = ["THE NARRATORS AND HOW THEY TELL IT (narration from their other chapters):"]
    for name, samples in list(narrators)[:n_narr]:
        for s in list(samples)[:n_samples]:
            parts.append(f'- {name}: "{s}"')
    parts += ["", "PASSAGES WITH THE NAMES REMOVED (numbered):"]
    parts += [f"[{n}] {p}" for n, p in enumerate(list(passages)[:n_pass], 1)]
    parts += ["", "For each numbered passage, one line, and nothing else:"]
    if compact:
        parts.append("PASSAGE: <number> | <narrator's name exactly as listed, or UNSURE>")
    else:
        parts.append("PASSAGE: <number> | <narrator's name exactly as listed, or UNSURE> | "
                     "<under 12 words: what in the telling made you choose>")
    return NARRATION_SYSTEM, "\n".join(parts)


_UNSURE = (cp.UNSURE, "UNSURE.", "UNKNOWN", "?", "CAN'T TELL", "CANNOT TELL", "NOT SURE")


def parse_narration(reply: str, count: int, names: Sequence[str],
                    compact: bool = False) -> Dict[str, Any]:
    """{"picks": {number: name or UNSURE}, "why": {number: reason},
    "unknown": n, "dropped": n}, as prompt 8's parser: a name not among
    ``names`` is dropped and counted (``unknown``); a number outside the
    list, or answered twice, is dropped (``dropped``). Raises
    ``cp.Unreadable`` when there is no PASSAGE line."""
    text = cp.strip_thinking(reply or "")
    picks: Dict[int, str] = {}
    why: Dict[int, str] = {}
    unknown = dropped = 0
    seen = False
    for k, v in cp._key_lines(text):
        if k not in ("PASSAGE", "LINE"):
            continue
        seen = True
        f = cp._fields(v)
        m = re.match(r"\[?(\d+)\]?", f[0] if f else "")
        if not m or len(f) < 2:
            dropped += 1
            continue
        n = int(m.group(1))
        if not 1 <= n <= count or n in picks:
            dropped += 1
            continue
        said = f[1].strip().strip("*_\"“”.").strip()
        if said.upper() in _UNSURE:
            picks[n] = cp.UNSURE
        else:
            name = cp._match_name(said, names)
            if name not in names:
                unknown += 1
                continue
            picks[n] = name
        if not compact and len(f) > 2 and f[2]:
            why[n] = cp._clip(f[2], 90)
    if not seen:
        raise cp.Unreadable("no PASSAGE")
    return {"picks": picks, "why": why, "unknown": unknown, "dropped": dropped}


# ── The scan's figure (T6) ─────────────────────────────────────────────
# Measured on benchmark/characters/narration.json by
# ``scripts/score_character_tests.py --test narration``: passages given to
# their chapter's narrator by the measured telling alone (``voice_fingerprint``),
# of the passages scored, and what chance would give.

NARRATION_SCAN_SCORE = {"right": 20, "passages": 48, "chance": 16.8, "books": 2}


def narration_scan_meets() -> bool:
    s = NARRATION_SCAN_SCORE
    return s["passages"] > 0 and s["right"] >= cp.SHOW_AT * s["passages"]


def narration_scan_figure() -> str:
    s = NARRATION_SCAN_SCORE
    if not s["passages"]:
        return "not yet measured on marked passages"
    said = (f"by the measured telling alone the scan names the chapter's narrator for "
            f"{s['right']} of {s['passages']} passages in published novels told by more than "
            f"one narrator; chance is {round(s['chance'])}")
    return said if narration_scan_meets() else said + "; not shown (below two in five)"
