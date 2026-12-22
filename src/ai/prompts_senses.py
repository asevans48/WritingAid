"""Prompt 21, Senses: which are meant (piece C.11; character_prompts.md,
prompt 21): the prompt, its parser and the figure of the scan that goes
with it.

A prompt in its own module (rule 14; C.9's pattern): it registers into the
one registry, ``character_prompts.PROMPTS``, and ``character_prompts``
imports it at its end (``PROMPT_MODULES``). The scan finds the sense words
(``senses``, with P.2b's lists); the model only sorts them (rule 4): for
each sentence, with the word in capitals, a real sense or a figure of
speech. One call, the sentences only: no notes, no title, no names. No Qt.
"""

from __future__ import annotations

import re
from typing import Dict, Sequence, Tuple

from src.ai import character_prompts as cp
from src.ai import tests_words

KEY = "senses"
cp.PROMPTS[KEY] = cp.Prompt(KEY, 21, "Senses", "C.11", cp.READING_TEMPERATURE,
                            cp.READING_TOKENS)

PHRASES_FULL, PHRASES_COMPACT = 40, 20
ANSWERS = ("SIGHT", "SOUND", "SMELL", "TASTE", "TOUCH", "FIGURE")

SENSES_SYSTEM = ("You sort words for a fiction editor. For each numbered phrase, say whether it "
                 "describes something a character really sees, hears, smells, tastes or "
                 "touches in the scene, or is a figure of speech.")


@tests_words.standard("senses", SENSES_SYSTEM)   # S.12
def senses_prompt(phrases: Sequence[str]) -> Tuple[str, str]:
    """(system, user) for prompt 21: each phrase is a sentence with its sense
    word in capitals (``senses.phrases``)."""
    lines = [f"[{n}] \"{p}\"" for n, p in enumerate(phrases, 1)]
    lines += ["", "One line each, and nothing else:",
              "<number> | SIGHT, SOUND, SMELL, TASTE, TOUCH or FIGURE"]
    return SENSES_SYSTEM, "\n".join(lines)


_LINE = re.compile(r"^\W*\[?\s*(\d+)[\s|:.)\]\-–—*]*"
                   r"(SIGHT|SOUND|SMELL|TASTE|TOUCH|FIGURE|HEARING|HEAR|SEE|SEEING|VISION|"
                   r"SMELLING|TASTING|TOUCHING|FEEL|FEELING|FIGURATIVE|METAPHOR)\b", re.I)
_SAME = {"HEARING": "SOUND", "HEAR": "SOUND", "SEE": "SIGHT", "SEEING": "SIGHT",
         "VISION": "SIGHT", "SMELLING": "SMELL", "TASTING": "TASTE", "TOUCHING": "TOUCH",
         "FEEL": "TOUCH", "FEELING": "TOUCH", "FIGURATIVE": "FIGURE", "METAPHOR": "FIGURE"}


def parse_senses(reply: str, count: int) -> Dict[int, str]:
    """{phrase index (0-based): "sight" … "touch" or "figure"} from the
    model's lines; a number outside 1..count is ignored. Raises
    ``cp.Unreadable`` when no line can be read."""
    out: Dict[int, str] = {}
    for line in cp.strip_thinking(reply or "").splitlines():
        m = _LINE.match(line.strip())
        if not m:
            continue
        n = int(m.group(1))
        if not 1 <= n <= count or (n - 1) in out:
            continue
        word = m.group(2).upper()
        out[n - 1] = _SAME.get(word, word).lower()
    if count and not out:
        raise cp.Unreadable(cp.UNREADABLE)
    return out


# ── The scan's figure (T6) ─────────────────────────────────────────────
# Measured on benchmark/characters/senses.json by
# ``scripts/score_character_tests.py --test senses``: of the words the scan
# counts, how many are the sense it says (not a figure of speech, not
# another meaning of the word).

SENSES_SCAN_SCORE = {"right": 73, "counted": 87, "found": 73, "marked": 80, "passages": 15}


def senses_scan_meets() -> bool:
    s = SENSES_SCAN_SCORE
    return s["counted"] > 0 and s["right"] >= cp.SHOW_AT * s["counted"]


def senses_scan_figure() -> str:
    s = SENSES_SCAN_SCORE
    if not s["counted"]:
        return "not yet measured on marked passages"
    said = (f"of the words the scan counts in {s['passages']} marked passages, {s['right']} of "
            f"{s['counted']} are the sense it says; it finds {s['found']} of the {s['marked']} "
            "sense words marked")
    return said if senses_scan_meets() else said + "; not shown (below two in five)"
