"""Prompt 20, Setups and payoffs (piece C.18; character_prompts.md, prompt 20):
the prompt, its parser and the figure of the scan that goes with it.

A prompt in its own module (rule 14; C.9's pattern): it registers into the
one registry, ``character_prompts.PROMPTS``, and ``character_prompts``
imports it at its end (``PROMPT_MODULES``). The words read (the highlight,
or the scene at the cursor) are chosen by the Tests tab; the earlier setups
are the book check's (``setups_payoffs.earlier_setups``: the chapter
digests' ``setups`` before this chapter, less those a later digest's
``payoffs`` answers), never a later chapter's; the scan and the looking
ahead are ``setups_payoffs``'s. This module only words the prompt and reads
the answer. No Qt.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Optional, Sequence

from src.ai import character_prompts as cp
from src.ai import tests_words

KEY = "setups"
cp.PROMPTS[KEY] = cp.Prompt(KEY, 20, "Setups and payoffs", "C.18",
                            cp.READING_TEMPERATURE, cp.READING_TOKENS)

TYPES = ("QUESTION", "THREAT", "PROMISE", "SECRET", "OBJECT")
FULLY, PARTLY = "FULLY", "PARTLY"
NONE = "NONE"
SETUPS_MAX, SETUPS_MAX_COMPACT = 6, 3          # SETUP lines read
EARLIER_MAX, EARLIER_MAX_COMPACT = 20, 8       # earlier setups given
QUOTE_WORDS = 15

SETUPS_SYSTEM = ("You are a careful fiction editor tracking what a story sets up and pays "
                 "off. A setup is something the text gives weight to that a reader will "
                 "expect to matter later: a question, a threat, a promise, a secret, an "
                 "object. A payoff answers an earlier setup. You quote the passage, and you "
                 "use only the earlier setups you are given.")


def earlier_max(compact: bool) -> int:
    return EARLIER_MAX_COMPACT if compact else EARLIER_MAX


# ── The prompt ─────────────────────────────────────────────────────────

def earlier_lines(earlier: Sequence[Dict[str, Any]]) -> str:
    """The numbered earlier setups: '[1] what (chapter 2) — "its words"' (the
    kind's word: "(episode 2)" in a Podcast)."""
    if not earlier:
        return "(none recorded)"
    out = []
    for n, s in enumerate(earlier, 1):
        words = cp._clip(s.get("quote", "") or "", 120)
        where = s.get("label") or f"chapter {s.get('number', '?')}"
        out.append(f"[{n}] {cp._clip(s.get('what', '') or '', 160)} ({where})"
                   + (f" — \"{words}\"" if words else ""))
    return "\n".join(out)


@tests_words.standard("setups", SETUPS_SYSTEM)   # S.12
def setups_prompt(earlier: Sequence[Dict[str, Any]], numbered: str, compact: bool = False):
    """(system, user) for prompt 20. ``earlier``: the earlier setups not yet
    paid off ({what, number, quote}), already cut to the limit; ``numbered``:
    the passage, paragraphs numbered; ``compact``: a local model (up to 3
    setups, 8 earlier ones)."""
    most = SETUPS_MAX_COMPACT if compact else SETUPS_MAX
    limit = earlier_max(compact)
    types = ", ".join(TYPES[:-1]) + f" or {TYPES[-1]}"
    from src.ai.chat_short import say as _kind      # X.13: the kind's words
    parts = [_kind(None, "SETUPS FROM EARLIER CHAPTERS (numbered; not yet paid off as far as "
                         "the book check has read):"),
             earlier_lines(list(earlier)[:limit]),
             "",
             "THE PASSAGE (paragraphs numbered):",
             numbered,
             "",
             f"For each thing this passage sets up, one line (up to {most}):",
             f"SETUP: \"<exact words, under {QUOTE_WORDS} words>\" [<paragraph>] | {types} | "
             f"<what a reader will expect, under {QUOTE_WORDS} words>",
             "For each earlier setup this passage pays off, one line:",
             f"PAYOFF: <setup number> | \"<exact words, under {QUOTE_WORDS} words>\" "
             f"[<paragraph>] | {FULLY} or {PARTLY}",
             "If there are none, write SETUP: NONE and PAYOFF: NONE.",
             "Quote only words that are in the passage."]
    return _kind(None, SETUPS_SYSTEM), "\n".join(parts)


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


def _type(value: str) -> str:
    w = (value or "").strip().strip("*_ ").upper()
    return next((t for t in TYPES if w.startswith(t)), "")


def _number(value: str) -> Optional[int]:
    m = re.match(r"^\W*(?:setup\s*)?#?\s*(\d{1,3})\b", value or "", re.I)
    return int(m.group(1)) if m else None


def _none(value: str) -> bool:
    return (value or "").strip().strip("*_\"' .").upper().startswith(NONE)


def parse_setups(reply: str, passage: cp.Passage, n_earlier: int,
                 compact: bool = False) -> Dict[str, Any]:
    """{"setups": [{quote, start, end, para, type, expect}], "payoffs":
    [{number, quote, start, end, para, how}], "setup_none", "payoff_none",
    "dropped": quotes not in the passage, "bad_number": PAYOFF lines with a
    number not in the list}. Offsets are in the passage. Raises
    ``Unreadable`` when no SETUP or PAYOFF line can be read."""
    body = cp.strip_thinking(reply or "").replace("’", "'")
    most = SETUPS_MAX_COMPACT if compact else SETUPS_MAX
    out: Dict[str, Any] = {"setups": [], "payoffs": [], "setup_none": False,
                           "payoff_none": False, "dropped": 0, "bad_number": 0}
    seen = False
    for key, value in cp._key_lines(body):
        key = key.strip("*_ ").upper()
        if key in ("SETUP", "SETUPS"):
            seen = True
            f = cp._fields(value)
            if not f or not f[0] or _none(f[0]):
                if not out["setups"]:
                    out["setup_none"] = True
                continue
            if len(out["setups"]) >= most:
                continue
            got = _place(passage, f[0])
            if got is None:
                continue
            if got[1] < 0:
                out["dropped"] += 1
                continue
            if any(s["start"] == got[1] for s in out["setups"]):
                continue
            out["setup_none"] = False
            out["setups"].append({"quote": got[0], "start": got[1], "end": got[2],
                                  "para": got[3], "type": _type(f[1]) if len(f) > 1 else "",
                                  "expect": cp._clip(f[2], 120) if len(f) > 2 else ""})
        elif key in ("PAYOFF", "PAYOFFS"):
            seen = True
            f = cp._fields(value)
            if not f or not f[0] or _none(f[0]):
                if not out["payoffs"]:
                    out["payoff_none"] = True
                continue
            number = _number(f[0])
            if number is None or not 1 <= number <= n_earlier:
                out["bad_number"] += 1
                continue
            if any(p["number"] == number for p in out["payoffs"]):
                continue
            got = _place(passage, f[1]) if len(f) > 1 else None
            if got is None or got[1] < 0:
                out["dropped"] += 1
                continue
            how = (f[2] if len(f) > 2 else "").strip().upper()
            out["payoff_none"] = False
            out["payoffs"].append({"number": number, "quote": got[0], "start": got[1],
                                   "end": got[2], "para": got[3],
                                   "how": PARTLY if how.startswith(PARTLY) else FULLY})
    if not seen:
        raise cp.Unreadable("no SETUP or PAYOFF line")
    return out


# ── The scan's figure (T6) ─────────────────────────────────────────────
# Measured on ``benchmark/characters/setups.json`` by
# ``scripts/score_character_tests.py --test setups``: short sample manuscripts
# written for it, the passage in each a middle chapter, the things in it that
# matter marked by hand: set up here and returned to later, a payoff of an
# earlier one, or a thread left hanging. For each part of the scan: the things
# it names (``named``) and how many of those are marked as that part's kind
# (``right``); ``together``: the marked things the parts shown find.
# G.19: a name that opens a sentence is read too (``callbacks.names_in``):
# 19 → 20 of 26 found; Returns here 12 of 15 → 13 of 17, Only here 3 of 15 →
# 3 of 17.
SETUPS_SCAN_SCORE = {"manuscripts": 8, "marked": 26, "together": 20,
                     "only": {"named": 17, "right": 3},
                     "returns": {"named": 17, "right": 13},
                     "later": {"named": 7, "right": 7}}
PARTS = ("only", "returns", "later")
PART_WORDS = {"only": "named only here", "returns": "met earlier", "later": "met again later"}
PART_MEANS = {"only": "loose", "returns": "payoff", "later": "setup"}
MEANS_WORDS = {"loose": "threads left hanging", "payoff": "payoffs", "setup": "setups returned to"}


def part_meets(part: str) -> bool:
    """A part of the scan is shown when two in five of the things it names
    on the marked samples are marked as that kind (T6)."""
    s = SETUPS_SCAN_SCORE.get(part) or {}
    return s.get("named", 0) > 0 and s.get("right", 0) >= cp.SHOW_AT * s["named"]


def scan_meets() -> bool:
    return any(part_meets(p) for p in PARTS)


def scan_figure() -> str:
    s = SETUPS_SCAN_SCORE
    if not s["marked"]:
        return "not yet measured on marked passages"
    bits = []
    for part in PARTS:
        p = s[part]
        bits.append(f"{PART_WORDS[part]}, {p['right']} of {p['named']} are "
                    f"{MEANS_WORDS[PART_MEANS[part]]}"
                    + ("" if part_meets(part) else " (not shown: below two in five)"))
    return (f"on {s['manuscripts']} marked samples: " + "; ".join(bits)
            + f"; together they find {s['together']} of the {s['marked']} marked setups, "
            "payoffs and loose threads")
