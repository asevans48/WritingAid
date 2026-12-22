"""Prompt 16, Check against the facts (piece C.14; character_prompts.md,
prompt 16): the prompt, its parser and the figures of the two scans that go
with it.

A prompt in its own module (rule 14; C.9's pattern): it registers into the
one registry, ``character_prompts.PROMPTS``, and ``character_prompts``
imports it at its end (``PROMPT_MODULES``). The material (the facts from the
chapters before this one, the character pages of the people named here) is
gathered by ``facts_check``; this module only words the prompt and reads the
answer. No Qt.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Sequence, Tuple

from src.ai import character_prompts as cp
from src.ai import tests_words

KEY = "facts"
cp.PROMPTS[KEY] = cp.Prompt(KEY, 16, "Check against the facts", "C.14",
                            cp.READING_TEMPERATURE, cp.READING_TOKENS)

FACTS_FULL, FACTS_COMPACT = 30, 12
NEW_MAX = 5
PAGE = "their page"

FACTS_SYSTEM = ("You are a careful copyeditor checking a passage against the story's style "
                "sheet. You report only where the passage says something different from a fact "
                "you are given, quoting both. A fact the passage does not touch is not a "
                "problem. You never rewrite.")


# ── The prompt ─────────────────────────────────────────────────────────

def fact_line(n: int, fact: Dict[str, Any]) -> str:
    """"[1] Mara: grey eyes (chapter 2) — "her eyes were grey"" or, from a
    page, "[2] Mara: Green eyes, red hair. (their page)"."""
    subject = str(fact.get("subject", "")).strip()
    said = str(fact.get("fact", "")).strip()
    if subject and not said.lower().startswith(subject.lower()):
        head = f"[{n}] {subject}: {said}"
    else:
        head = f"[{n}] {said}"
    if fact.get("page"):
        return f"{head} ({PAGE})"
    quote = " ".join(str(fact.get("quote", "")).split())
    where = fact.get("label") or ""
    return head + (f" ({where})" if where else "") + (f" — \"{quote}\"" if quote else "")


@tests_words.standard("facts", FACTS_SYSTEM)   # S.12
def facts_prompt(facts: Sequence[Dict[str, Any]], numbered: str,
                 compact: bool = False, earlier: str = "") -> Tuple[str, str]:
    """(system, user) for prompt 16. ``facts``: already chosen, in the order
    they are numbered; ``numbered``: the passage, paragraphs numbered."""
    parts = ["THE FACTS SO FAR (numbered; from the chapters before this passage and the "
             "character sheets):"]
    parts += [fact_line(n, f) for n, f in enumerate(facts, 1)] or ["(nothing recorded)"]
    if earlier:                                   # L.5: a larger model's reading, compact only
        parts += ["", earlier]
    parts += ["", "THE PASSAGE (paragraphs numbered):", numbered, "",
              "For each place where the passage goes against a fact, one line:",
              "AGAINST: <fact number> | \"<exact words from the passage, under 15 words>\" "
              "[<paragraph>] | <what differs, under 15 words>"]
    if not compact:
        parts += [f"Then, for anything new the passage establishes that a later chapter must "
                  f"keep to, one line each (up to {NEW_MAX}):",
                  "NEW: <subject> | <fact, under 15 words> | \"<exact words>\" [<paragraph>]"]
    parts += ["If nothing goes against the facts, write: AGAINST: NONE",
              "Quote only words that are in the passage."]
    return FACTS_SYSTEM, "\n".join(parts)


# ── Reading the answer ─────────────────────────────────────────────────

_NUMBER = re.compile(r"^\s*\[?\s*#?\s*(\d+)\s*\]?")


def _number(field: str) -> int:
    m = _NUMBER.match(field or "")
    return int(m.group(1)) if m else 0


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
        got = cp.find_quote(passage.text, quote)
        where = got
    if where is None:
        return "", -1, -1, 0
    return (passage.text[where[0]:where[1]], where[0], where[1],
            passage.paragraph_at(where[0]))


def parse_facts(reply: str, passage: cp.Passage, count: int,
                compact: bool = False) -> Dict[str, Any]:
    """{"against": [{fn (0-based in the facts sent), quote, start, end, para,
    what}], "new": [{subject, fact, quote, start, end, para}], "none": bool,
    "dropped": n (quotes not in the passage), "unmatched": n (a fact number
    not in the list)}. Offsets are in the passage. Raises ``Unreadable``
    when there is no AGAINST line at all."""
    body = cp.strip_thinking(reply or "").replace("’", "'")
    against: List[Dict[str, Any]] = []
    new: List[Dict[str, Any]] = []
    none = seen = False
    dropped = unmatched = 0
    for key, value in cp._key_lines(body):
        key = key.strip("*_ ")
        if key == "AGAINST":
            seen = True
            if not value.strip() or value.strip().strip("*_ ").upper().startswith("NONE"):
                none = True
                continue
            f = cp._fields(value)
            n = _number(f[0]) if f else 0
            if not 1 <= n <= count:
                unmatched += 1                       # not one of the facts listed
                continue
            got = _place(passage, f[1]) if len(f) > 1 else None
            if got is None or got[1] < 0:
                dropped += 1                         # the note goes with its words
                continue
            if any(a["fn"] == n - 1 and a["start"] == got[1] for a in against):
                continue
            against.append({"fn": n - 1, "quote": got[0], "start": got[1], "end": got[2],
                            "para": got[3], "what": cp._clip(f[2], 160) if len(f) > 2 else ""})
        elif key == "NEW" and not compact:
            if len(new) >= NEW_MAX:
                continue
            f = cp._fields(value)
            if len(f) < 2 or not f[0] or f[0].upper().startswith("NONE"):
                continue
            got = _place(passage, f[2]) if len(f) > 2 else None
            if got is not None and got[1] < 0:
                dropped += 1
                continue
            item = {"subject": cp._clip(f[0], 60), "fact": cp._clip(f[1], 160), "quote": "",
                    "start": -1, "end": -1, "para": 0}
            if got is not None:
                item.update(quote=got[0], start=got[1], end=got[2], para=got[3])
            new.append(item)
    if not seen:
        raise cp.Unreadable("no AGAINST line")
    return {"against": against, "new": new, "none": none and not against, "dropped": dropped,
            "unmatched": unmatched}


# ── The scans' figures (T6) ────────────────────────────────────────────
# Measured on ``benchmark/characters/facts.json`` by
# ``scripts/score_character_tests.py --test facts``.

# Touches a fact: of the planted places where a passage goes against an
# earlier fact, how many sentences the scan sets beside that fact.
TOUCH_SCAN_SCORE = {"found": 6, "planted": 12, "touches": 17, "passages": 29}
# Differs from their page: planted colours and numbers that differ from a
# Physical description, found; and notes where none was planted.
PAGE_SCAN_SCORE = {"found": 7, "planted": 8, "false": 2, "passages": 29}


def touch_scan_meets() -> bool:
    s = TOUCH_SCAN_SCORE
    return s["planted"] > 0 and s["found"] >= cp.SHOW_AT * s["planted"]


def page_scan_meets() -> bool:
    s = PAGE_SCAN_SCORE
    return s["planted"] > 0 and s["found"] >= cp.SHOW_AT * s["planted"]


def touch_scan_figure() -> str:
    s = TOUCH_SCAN_SCORE
    said = (f"it sets {s['found']} of {s['planted']} planted contradictions beside their fact "
            f"in {s['passages']} marked passages")
    return said if touch_scan_meets() else said + "; not shown (below two in five)"


def page_scan_figure() -> str:
    s = PAGE_SCAN_SCORE
    said = (f"it finds {s['found']} of {s['planted']} planted colours and numbers that differ "
            f"from a page, with {s['false']} false, in {s['passages']} marked passages")
    return said if page_scan_meets() else said + "; not shown (below two in five)"
