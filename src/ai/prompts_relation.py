"""Prompt 14, Relationships across the book (piece C.10;
character_prompts.md, prompt 14): the prompt and its parser.

One request a chapter, for one pair of characters, in a chapter where both
appear: how each sees the other there (trust, warmth and tension, 0 to 5,
each with the chapter's own words), what changes between them in this
chapter, and anything in it that goes against the writer's notes on either.
The chapter's Who knows what lines (C.9's ASSUMES about the other, where a
reading is kept) are given, so the model does not have to guess what each
believes. Nothing from another chapter is sent: the turning points across
the book are found by joining the chapters' readings (``relations``), so a
changed chapter is read again alone.

Registered into the one registry (``character_prompts.PROMPTS["relation"]``)
through ``character_prompts.PROMPT_MODULES``, as C.9's prompt 13 is. The
material (the cards, the chapter's cut, the Assumes lines) is gathered by
``relations``; this module words the prompt and reads the answer. No Qt.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ai import character_prompts as cp
from src.ai import tests_words

KEY = "relation"
#: 600 tokens: two blocks of five lines, a turn and up to three notes.
REPLY_TOKENS = 600
cp.PROMPTS[KEY] = cp.Prompt(KEY, 14, "Relationships across the book", "C.10",
                            cp.READING_TEMPERATURE, REPLY_TOKENS)

MEASURES = ("trust", "warmth", "tension")
AGAINST_FULL, AGAINST_COMPACT = 3, 2
NOT_SHOWN = "-"

RELATION_SYSTEM = ("You are a careful fiction editor reading how two characters see each "
                   "other in one chapter. You use only the chapter in front of you and the "
                   "writer's notes. You quote the chapter exactly. You say plainly when the "
                   "chapter does not show something.")


# ── The prompt ─────────────────────────────────────────────────────────

def assumes_line(row: Dict[str, Any]) -> str:
    """"- Mara assumes, about Jonah: he blames her (false: the reader knows
    otherwise)"."""
    truth = {"TRUE": "true", "FALSE": "false: the reader knows otherwise",
             "OPEN": "not settled yet"}.get(str(row.get("truth", "")).upper(), "")
    return (f"- {row.get('who', '')} assumes, about {row.get('about', '')}: "
            f"{row.get('belief', '')}" + (f" ({truth})" if truth else ""))


@tests_words.standard("relation", RELATION_SYSTEM)   # S.12
def relation_prompt(cards_text: str, a: str, b: str, chapter_label: str, chapter: str,
                    assumes: Sequence[Dict[str, Any]], compact: bool = False
                    ) -> Tuple[str, str]:
    """(system, user) for prompt 14. ``cards_text``: the two cards
    (``character_prompts.cards``, never a secret); ``chapter``: the chapter's
    words as they are to be read (whole, or cut to fit); ``assumes``: the
    chapter's C.9 Assumes lines about the other, each {who, about, belief,
    truth}."""
    top = 3 if compact else 5
    against = AGAINST_COMPACT if compact else AGAINST_FULL
    parts = ["THE TWO CHARACTERS (from the writer's notes):", cards_text, "",
             "WHAT EACH ASSUMES ABOUT THE OTHER IN THIS CHAPTER (from an earlier reading):"]
    parts += [assumes_line(r) for r in assumes] or ["(not read)"]
    parts += ["", f"THE CHAPTER ({chapter_label}):", chapter.strip(), "",
              f"For {a} and for {b}, one block exactly like this, saying how they see the "
              "other one in this chapter, and nothing else:", "",
              "CHARACTER: <name exactly as listed>",
              f"TRUST: <0 to {top}, or {NOT_SHOWN} if the chapter doesn't show it> | "
              "\"<exact words from the chapter that show it>\"",
              f"WARMTH: <0 to {top}, or {NOT_SHOWN}> | \"<exact words>\"",
              f"TENSION: <0 to {top}, or {NOT_SHOWN}> | \"<exact words>\""]
    if not compact:
        parts.append("IN SHORT: <how they see the other here, under 20 words>")
    parts += ["END", "",
              "Then one line on whether how they see each other changes within this "
              "chapter, or TURN: NONE if it stays as it was:",
              "TURN: <what changes, under 20 words> | \"<exact words where it changes>\"",
              "",
              f"Then, up to {against} lines, where one of them acts against what the "
              "writer's notes above say about them (not a change the story itself has "
              "caused), or AGAINST: NONE:",
              "AGAINST: <name> | <what goes against the notes, under 20 words> | \"<exact "
              "words>\""]
    if compact:
        parts += ["", f"0 means none at all and {top} means very strong."]
    return RELATION_SYSTEM, "\n".join(parts)


# ── Reading the answer ─────────────────────────────────────────────────

def _score(value: str, compact: bool) -> Optional[int]:
    v = (value or "").strip()
    if not v or v.startswith(NOT_SHOWN) or v.upper().startswith(("NONE", "N/A", "NOT")):
        return None
    return cp._strength(v, compact)


def _quote(text: str, field: str) -> Tuple[str, int, int, bool]:
    """(quote as it stands in the chapter, start, end, given) for a quote
    field; given but not found: ("", -1, -1, True)."""
    quote, _para = cp._quote_and_paragraph(field)
    if not quote or quote.strip("-–— ") == "" or quote.upper() in ("N/A", "NOT SHOWN"):
        return "", -1, -1, False
    where = cp.find_quote(text, quote)
    if where is None:
        return "", -1, -1, True
    return text[where[0]:where[1]], where[0], where[1], True


def _name(value: str, names: Sequence[str]) -> str:
    got = cp._match_name(value, names)
    return got if got in names else ""


def parse_relation(reply: str, text: str, a: str, b: str,
                   compact: bool = False) -> Dict[str, Any]:
    """{"sees": {a: {"of": b, "trust": {score, quote, start, end}, "warmth":
    …, "tension": …, "short"}, b: {…}}, "turn": {what, quote, start, end} or
    None, "against": [{name, what, quote, start, end}], "dropped": n}.
    Offsets are in ``text`` (the whole chapter). A quote not in the chapter
    is dropped and counted: a measure keeps its score without it; a turn or
    a note against the writer's notes goes with it. Raises ``Unreadable``
    when neither character's block has a score."""
    names = [a, b]
    body = cp.strip_thinking(reply or "").replace("’", "'")
    sees: Dict[str, Dict[str, Any]] = {}
    dropped = 0
    for block in cp.blocks(body):
        who = _name(block[0][1], names)
        if not who or who in sees:
            continue
        other = b if who == a else a
        entry: Dict[str, Any] = {"of": other, "short": ""}
        for key, value in block[1:]:
            k = key.lower()
            if k in MEASURES and k not in entry:
                fields = cp._fields(value)
                score = _score(fields[0] if fields else "", compact)
                quote, start, end, given = _quote(text, "|".join(fields[1:])) \
                    if len(fields) > 1 else ("", -1, -1, False)
                if given and not quote:
                    dropped += 1
                entry[k] = {"score": score, "quote": quote, "start": start, "end": end}
            elif key == "IN SHORT":
                entry["short"] = cp._clip(value, 200)
        if any(entry.get(m, {}).get("score") is not None for m in MEASURES):
            for m in MEASURES:
                entry.setdefault(m, {"score": None, "quote": "", "start": -1, "end": -1})
            sees[who] = entry
    if not sees:
        raise cp.Unreadable("no TRUST, WARMTH or TENSION for either character")
    turn = None
    against: List[Dict[str, Any]] = []
    top = AGAINST_COMPACT if compact else AGAINST_FULL
    for key, value in cp._key_lines(body):
        if key == "TURN" and turn is None:
            fields = cp._fields(value)
            what = fields[0] if fields else ""
            if not what or what.upper().startswith("NONE"):
                continue
            quote, start, end, given = _quote(text, "|".join(fields[1:])) \
                if len(fields) > 1 else ("", -1, -1, False)
            if given and not quote:
                dropped += 1
                continue
            turn = {"what": cp._clip(what, 200), "quote": quote, "start": start, "end": end}
        elif key == "AGAINST" and len(against) < top:
            fields = cp._fields(value)
            if not fields or fields[0].upper().startswith("NONE"):
                continue
            who = _name(fields[0], names)
            what = fields[1] if len(fields) > 1 else ""
            if not who or not what:
                continue
            quote, start, end, given = _quote(text, "|".join(fields[2:])) \
                if len(fields) > 2 else ("", -1, -1, False)
            if given and not quote:
                dropped += 1
                continue
            against.append({"name": who, "what": cp._clip(what, 200), "quote": quote,
                            "start": start, "end": end})
    return {"sees": sees, "turn": turn, "against": against, "dropped": dropped}

