"""Prompt 17, Hook and opening (piece C.15; character_prompts.md, prompt 17):
the prompt, its parser and the figure of the scan that goes with it.

A prompt in its own module (rule 14; C.9's pattern): it registers into the
one registry, ``character_prompts.PROMPTS``, and ``character_prompts``
imports it at its end (``PROMPT_MODULES``). The words read (the highlight,
or the open chapter's opening) are chosen by ``hook_opening``; this module
only words the prompt and reads the answer. No Qt.

The pull is the Reader's pull scale (``chapter_digest.PULL_SCALE``: 1 a
reader may stop here, 3 fine, 5 can't stop), asked of these lines: no
second scale.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Optional

from src.ai import character_prompts as cp
from src.ai import tests_words

KEY = "hook"
cp.PROMPTS[KEY] = cp.Prompt(KEY, 17, "Hook and opening", "C.15",
                            cp.READING_TEMPERATURE, cp.READING_TOKENS)

HOOK_KINDS = ("QUESTION", "THREAT", "VOICE", "IMAGE", "ACTION")
ENDING_KINDS = ("QUESTION", "THREAT", "TURN", "IMAGE")
NONE = "NONE"
LOW_PULL = 2                     # a pull of 2 or less is a note (the Reader's pull's own bar)

HOOK_SYSTEM = ("You are a first-time reader deciding whether to go on. You say what in these "
               "lines catches you, what they promise, and where you wait for something to "
               "happen. You quote the lines. You never rewrite.")


def pull_scale() -> str:
    """The Reader's pull scale, as the book check words it."""
    from src.ai import chapter_digest
    return chapter_digest.PULL_SCALE


# ── The prompt ─────────────────────────────────────────────────────────

@tests_words.standard("hook", HOOK_SYSTEM)   # S.12
def hook_prompt(numbered: str, ending: bool = False, compact: bool = False):
    """(system, user) for prompt 17. ``numbered``: the lines, paragraphs
    numbered; ``ending``: the lines end the chapter, so the ENDING line is
    asked for; ``compact``: PROMISES left out (a local model)."""
    parts = ["THE LINES (paragraphs numbered):", numbered, "",
             "Answer in these lines, and nothing else:",
             "HOOK: \"<the exact words that catch you, under 20 words>\" [<paragraph>] | "
             + ", ".join(HOOK_KINDS[:-1]) + f" or {HOOK_KINDS[-1]}",
             "(or HOOK: NONE)"]
    if not compact:
        parts.append("PROMISES: <what kind of story or scene these lines promise, under 20 "
                     "words>")
    parts += [f"PULL: <1-5: how much you want the next paragraph ({pull_scale()})>",
              "WAITING: \"<exact words where you are waiting for something to happen>\" "
              "[<paragraph>] | <why, under 15 words>",
              "(or WAITING: NONE)"]
    if ending:
        parts += ["ENDING: \"<the exact last words that would make you start the next part>\" "
                  "| " + ", ".join(ENDING_KINDS) + f" or {NONE}"]
    parts.append("Quote only words that are in the lines.")
    return HOOK_SYSTEM, "\n".join(parts)


# ── Reading the answer ─────────────────────────────────────────────────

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


def _kind(field: str, kinds) -> str:
    word = re.sub(r"[^A-Z]", "", (field or "").upper().split()[0]) if (field or "").split() else ""
    return word if word in kinds or word == NONE else ""


def _pull(value: str) -> Optional[int]:
    m = re.search(r"\b([1-5])\b", value or "")
    return int(m.group(1)) if m else None


def parse_hook(reply: str, passage: cp.Passage, ending: bool = False,
               compact: bool = False) -> Dict[str, Any]:
    """{"hook": {quote, start, end, para, kind} or None, "hook_none": bool,
    "promises": str, "pull": 1-5, "waiting": {quote, start, end, para, why}
    or None, "waiting_none": bool, "ending": {quote, start, end, kind} or
    None (only when asked for), "ending_none": bool, "dropped": n (quotes not
    in the lines)}. Offsets are in the passage. Raises ``Unreadable`` when
    there is no HOOK line or no pull from 1 to 5."""
    body = cp.strip_thinking(reply or "").replace("’", "'")
    out: Dict[str, Any] = {"hook": None, "hook_none": False, "promises": "", "pull": None,
                           "waiting": None, "waiting_none": False, "ending": None,
                           "ending_none": False, "dropped": 0}
    seen_hook = False
    for key, value in cp._key_lines(body):
        key = key.strip("*_ ")
        value = value.strip()
        f = cp._fields(value)
        if key == "HOOK" and not seen_hook:
            seen_hook = True
            kind = _kind(f[1], HOOK_KINDS) if len(f) > 1 else ""
            if not f[0] or f[0].upper().startswith(NONE) or kind == NONE:
                out["hook_none"] = True
                continue
            got = _place(passage, f[0])
            if got is None or got[1] < 0:
                if got is not None:
                    out["dropped"] += 1              # the hook goes with its words
                continue
            out["hook"] = {"quote": got[0], "start": got[1], "end": got[2], "para": got[3],
                           "kind": kind.lower()}
        elif key == "PROMISES" and not compact and not out["promises"]:
            if value and not value.upper().startswith(NONE):
                out["promises"] = cp._clip(value.strip('"“”'), 160)
        elif key == "PULL" and out["pull"] is None:
            out["pull"] = _pull(value)
        elif key == "WAITING" and out["waiting"] is None and not out["waiting_none"]:
            if not f[0] or f[0].upper().startswith(NONE):
                out["waiting_none"] = True
                continue
            got = _place(passage, f[0])
            if got is None or got[1] < 0:
                if got is not None:
                    out["dropped"] += 1
                continue
            out["waiting"] = {"quote": got[0], "start": got[1], "end": got[2], "para": got[3],
                              "why": cp._clip(f[1], 120) if len(f) > 1 else ""}
        elif key == "ENDING" and ending and out["ending"] is None and not out["ending_none"]:
            kind = _kind(f[1], ENDING_KINDS) if len(f) > 1 else ""
            if not f[0] or f[0].upper().startswith(NONE) or kind == NONE:
                out["ending_none"] = True
                continue
            got = _place(passage, f[0])
            if got is None or got[1] < 0:
                if got is not None:
                    out["dropped"] += 1
                continue
            out["ending"] = {"quote": got[0], "start": got[1], "end": got[2],
                             "kind": kind.lower()}
    if not seen_hook:
        raise cp.Unreadable("no HOOK line")
    if out["pull"] is None:
        raise cp.Unreadable("no PULL from 1 to 5")
    return out


# ── The scan's figure (T6) ─────────────────────────────────────────────
# Measured on ``benchmark/characters/hook.json`` by
# ``scripts/score_character_tests.py --test hook``: the Opening pages' own
# scans on short openings written for it. ``first``: the first thing that
# happens placed at the marked sentence; ``back``: the marked sentences that
# look back before it, found, and those found where none was marked.
HOOK_SCAN_SCORE = {"first": 8, "openings": 16, "back": 12, "marked": 18, "false": 4}


def first_meets() -> bool:
    s = HOOK_SCAN_SCORE
    return s["openings"] > 0 and s["first"] >= cp.SHOW_AT * s["openings"]


def back_meets() -> bool:
    s = HOOK_SCAN_SCORE
    return s["marked"] > 0 and s["back"] >= cp.SHOW_AT * s["marked"]


def scan_figure() -> str:
    s = HOOK_SCAN_SCORE
    if not s["openings"]:
        return "not yet measured on marked openings"
    said = (f"it places the first thing that happens right in {s['first']} of {s['openings']} "
            f"marked openings, and finds {s['back']} of {s['marked']} sentences that look "
            f"back, with {s['false']} false")
    if not (first_meets() and back_meets()):
        said += "; a part below two in five is not shown"
    return said
