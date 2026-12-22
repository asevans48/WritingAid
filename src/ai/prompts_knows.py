"""Prompt 13, Who knows what, and what they assume (piece C.9;
character_prompts.md, prompt 13): the prompt, its parser and the figure of
the scan that goes with it.

**A prompt in its own module** (rule 14: ``character_prompts`` is near 3,000
lines and eight more prompts are coming). It registers into the one
registry, ``character_prompts.PROMPTS``, so there is still one list of
prompts and no second copy of the shared pieces: the cards, ``find_quote``,
``blocks`` and the line readers, ``Unreadable`` and the thinking blocks are
``character_prompts``' own, used from here. ``character_prompts`` imports
this module at its end (``PROMPT_MODULES``), so ``PROMPTS["knows"]`` is
there whichever module is imported first. C.11 to C.18 follow the same
pattern (``src/ai/prompts_<key>.py``, named in ``PROMPT_MODULES``).

The material (the facts up to this chapter, who was there, the writer's
notes) is gathered by ``who_knows``; this module only words the prompt and
reads the answer. No Qt.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ai import character_prompts as cp
from src.ai import tests_words

KEY = "knows"
cp.PROMPTS[KEY] = cp.Prompt(KEY, 13, "Who knows what", "C.9", cp.READING_TEMPERATURE,
                            cp.READING_TOKENS)

CARDS_FULL, CARDS_COMPACT = 6, 3              # the point of view first
FACTS_FULL, FACTS_COMPACT = 30, 12
NOTES_FULL, NOTES_COMPACT = 12, 6             # the writer's story-memory lines
EACH_FULL, EACH_COMPACT = 5, 3                # KNOWS, DOESN'T KNOW and ASSUMES, each
SCENE_WORDS = 600                             # compact: each scene cut to this many words
TRUE, FALSE, OPEN = "TRUE", "FALSE", "OPEN"
NO_ONE = "no one named"

KNOWS_SYSTEM = ("You are a careful fiction editor keeping track of what each character "
                "knows. You use only the facts you are given and the chapter in front of you. "
                "You quote the chapter. You say plainly when the chapter does not show whether "
                "someone knows something.")


# ── The prompt ─────────────────────────────────────────────────────────

def fact_line(fact: Dict[str, Any]) -> str:
    """"- Mara is the captain's daughter (chapter 2; there: Jonah, Tobin)"."""
    there = ", ".join(fact.get("there") or []) or NO_ONE
    return f"- {fact.get('text', '')} ({fact.get('label', '')}; there: {there})"


@tests_words.standard("knows", KNOWS_SYSTEM)   # S.12
def knows_prompt(cards_text: str, facts: Sequence[Dict[str, Any]], notes: Sequence[str],
                 scenes: Sequence[str], compact: bool = False,
                 earlier: str = "") -> Tuple[str, str]:
    """(system, user) for prompt 13. ``facts``: the facts already chosen and
    in reading order, each with ``text``, ``label`` and ``there``;
    ``notes``: the writer's story-memory lines; ``scenes``: each scene's
    text, in order (cut to 600 words each in the compact form); ``earlier``
    (L.5): ``character_prompts.earlier_reading``'s block, or ""."""
    each = EACH_COMPACT if compact else EACH_FULL
    parts = ["THE CHARACTERS (from the writer's notes):", cards_text, "",
             "WHAT HAS BEEN ESTABLISHED SO FAR (with the chapter, and who was there):"]
    parts += [fact_line(f) for f in facts] or ["(nothing recorded)"]
    parts += ["", "THE WRITER'S OWN NOTES ON WHO KNOWS WHAT:"]
    parts += [f"- {n}" for n in notes] or ["(none)"]
    parts += ["", "THE CHAPTER, BY SCENE:"]
    for n, body in enumerate(scenes, 1):
        body = cp._cut_words(body, SCENE_WORDS) if compact else " ".join((body or "").split())
        parts.append(f"[scene {n}] {body}")
    if earlier:                                   # L.5: a larger model's reading, compact only
        parts += ["", earlier]
    parts += ["", "For each character above who appears in the chapter, one block exactly like "
              "this, and nothing else:", "",
              "CHARACTER: <name exactly as listed>",
              "KNOWS: <a fact from the list, or one this chapter shows them learn> | \"<exact "
              "words from the chapter that show it>\" [<scene>] or FROM BEFORE",
              "DOESN'T KNOW: <a fact from the list they have not learnt> | <why: not there, or "
              "not told>",
              "ASSUMES: <what they believe, about the situation or about another character, "
              "under 15 words> | \"<exact words>\" [<scene>] | TRUE, FALSE or OPEN",
              "TOO SOON: \"<exact words>\" [<scene>] | <what they speak of or act on that they "
              "could not know yet, under 20 words>",
              "END",
              f"(KNOWS, DOESN'T KNOW and ASSUMES as many times as needed, up to {each} each; "
              "TOO SOON only where it happens; write TOO SOON: NONE if it never does)"]
    if not compact:
        parts += ["", "Then, for what the reader knows and a character does not, one line each, "
                  "or IRONY: NONE:",
                  "IRONY: <name> | <what the reader knows that they don't, under 20 words>"]
    parts.append("Quote only words that are in the chapter.")
    return KNOWS_SYSTEM, "\n".join(parts)


# ── Reading the answer ─────────────────────────────────────────────────

_DOESNT = re.compile(r"^(?:DOESN'?T|DOES NOT|DON'?T|DO NOT)\s+KNOW$")


def _norm_key(key: str) -> str:
    key = re.sub(r"\s+", " ", (key or "").replace("’", "'")).strip()
    if _DOESNT.match(key):
        return "DOESN'T KNOW"
    if key in ("TOO SOON", "TOOSOON"):
        return "TOO SOON"
    return key


def _content(text: str) -> set:
    from src.ai import spoiler_guard
    return set(spoiler_guard._content(text))


def match_fact(value: str, facts: Sequence[Dict[str, Any]]) -> Optional[int]:
    """The list fact a model's words name: the one sharing the most content
    words with them (at least half of theirs, and two unless they have only
    one or two), or one ``spoiler_guard.states`` says they state. None when
    none does."""
    from src.ai import spoiler_guard
    want = _content(value)
    if not want:
        return None
    best, best_score = None, 0.0
    for i, f in enumerate(facts):
        have = _content(f"{f.get('subject', '')} {f.get('fact', '')} {f.get('text', '')}")
        shared = len(want & have)
        need = 1 if len(want) <= 2 else 2
        score = shared / len(want)
        if shared >= need and score >= 0.5 and score > best_score:
            best, best_score = i, score
    if best is None:
        for i, f in enumerate(facts):
            if spoiler_guard.states(f, want):
                return i
    return best


_SCENE_TAG = re.compile(r"\[\s*scene\s*(\d+)\s*\]", re.I)
_OTHER_TAG = re.compile(r"\[\s*(?:chapter|ch\.?|part|episode)\s*[^\]]*\]", re.I)
_BEFORE = re.compile(r"\bFROM\s+BEFORE\b", re.I)


def _field(value: str) -> Tuple[str, bool]:
    """A quote field as the parser reads it: "[scene 2]" read as "[2]", a
    chapter tag ("[chapter 1]") and FROM BEFORE taken off; (field, from
    before). Cydonia writes "[scene 1]" and "[chapter 1] FROM BEFORE"."""
    before = bool(_BEFORE.search(value or ""))
    v = _BEFORE.sub("", value or "")
    v = _OTHER_TAG.sub("", _SCENE_TAG.sub(r"[\1]", v))
    return v.strip(), before


def _located(text: str, scenes: Sequence[Tuple[int, int]], field: str):
    """(quote, start, end, scene) of a '"words" [2]' field, or None when it
    gives no quote; ("", -1, -1, 0) when the quote is not in the chapter."""
    quote, scene = cp._quote_and_paragraph(_field(field)[0])
    if not quote:
        return None
    where = cp._locate_in(text, scenes, scene, quote)
    if where is None:
        return "", -1, -1, 0
    at = next((n for n, (a, b) in enumerate(scenes, 1) if a <= where[0] < b), 0)
    return text[where[0]:where[1]], where[0], where[1], at


def _truth(value: str) -> str:
    v = (value or "").strip().upper()
    for word in (TRUE, FALSE, OPEN):
        if v.startswith(word):
            return word
    return OPEN if v.startswith("UNSURE") or v.startswith("UNKNOWN") else ""


def _about(belief: str, name: str, names: Sequence[str]) -> str:
    """The other listed character an assumption is about, or ""."""
    index = cp.name_index([n for n in names if n != name])
    for m in re.finditer(r"[A-Z][\w'’-]+(?:\s+[A-Z][\w'’-]+)?", belief or ""):
        for w in (m.group(0), m.group(0).split()[0]):
            if w in index:
                return index[w]
    return ""


def parse_knows(reply: str, text: str, scenes: Sequence[Tuple[int, int]],
                names: Sequence[str], facts: Sequence[Dict[str, Any]],
                compact: bool = False) -> Dict[str, Any]:
    """{"characters": [{name, knows: [{fact, fi, quote, start, end, scene,
    before}], doesnt: [{fact, fi, why}], assumes: [{belief, quote, start, end,
    scene, truth, about, fi}], too_soon: [{quote, start, end, scene, what}],
    too_soon_none}], "irony": [{name, what}], "dropped": n (quotes not in
    the chapter), "unmatched": n (no list fact and no quote), "not_read":
    [names]}. Offsets are in the chapter. A KNOWS whose fact is not in the
    list and has no quote from the chapter is dropped and counted, as is a
    DOESN'T KNOW with no list fact and any quote not in the chapter. Raises
    ``Unreadable``."""
    body = cp.strip_thinking(reply).replace("’", "'") if reply else ""
    each = EACH_COMPACT if compact else EACH_FULL
    found: List[Dict[str, Any]] = []
    dropped = unmatched = 0
    for block in cp.blocks(body):
        lines = [(_norm_key(k), v) for k, v in block]
        name = cp._match_name(lines[0][1] if lines else "", names)
        if name not in names or any(c["name"] == name for c in found):
            continue
        person: Dict[str, Any] = {"name": name, "knows": [], "doesnt": [], "assumes": [],
                                  "too_soon": [], "too_soon_none": False}
        for key, value in lines[1:]:
            f = cp._fields(value)
            head = f[0] if f else ""
            if key == "KNOWS" and head and not head.upper().startswith("NONE"):
                if len(person["knows"]) >= each:
                    continue
                fi = match_fact(head, facts)
                rest, before = _field(f[1] if len(f) > 1 else "")
                got = _located(text, scenes, rest)
                if before and got is not None and got[1] < 0:
                    got = None                   # from before: words from an earlier chapter
                item = {"fact": cp._clip(head, 160), "fi": -1 if fi is None else fi, "quote": "",
                        "start": -1, "end": -1, "scene": 0, "before": before}
                if got is not None and got[1] >= 0:
                    item.update(quote=got[0], start=got[1], end=got[2], scene=got[3])
                elif got is not None:
                    dropped += 1                 # a quote not in the text
                    if fi is None:
                        continue
                elif fi is None:
                    unmatched += 1               # no list fact and no quote
                    continue
                person["knows"].append(item)
            elif key == "DOESN'T KNOW" and head and not head.upper().startswith("NONE"):
                if len(person["doesnt"]) >= each:
                    continue
                fi = match_fact(head, facts)
                if fi is None:
                    unmatched += 1               # not a fact from the list
                    continue
                person["doesnt"].append({"fact": cp._clip(head, 160), "fi": fi,
                                         "why": cp._clip(f[1], 120) if len(f) > 1 else ""})
            elif key == "ASSUMES" and head and not head.upper().startswith("NONE"):
                if len(person["assumes"]) >= each:
                    continue
                got = _located(text, scenes, f[1]) if len(f) > 1 else None
                if got is not None and got[1] < 0:
                    dropped += 1                 # the finding goes with its quote
                    continue
                truth = _truth(f[2] if len(f) > 2 else "")
                fi = match_fact(head, facts) if truth == FALSE else None
                item = {"belief": cp._clip(head, 120), "quote": "", "start": -1, "end": -1,
                        "scene": 0, "truth": truth, "about": _about(head, name, names),
                        "fi": -1 if fi is None else fi}
                if got is not None:
                    item.update(quote=got[0], start=got[1], end=got[2], scene=got[3])
                person["assumes"].append(item)
            elif key == "TOO SOON":
                if not value or value.strip().upper().startswith("NONE"):
                    person["too_soon_none"] = True
                    continue
                got = _located(text, scenes, f[0] if f else "")
                if got is None or got[1] < 0:
                    dropped += 1                 # a too-soon note needs its words
                    continue
                person["too_soon"].append({"quote": got[0], "start": got[1], "end": got[2],
                                           "scene": got[3],
                                           "what": cp._clip(f[1], 160) if len(f) > 1 else ""})
        found.append(person)
    if not found:
        raise cp.Unreadable("no CHARACTER block")
    irony: List[Dict[str, str]] = []
    if not compact:
        for key, value in cp._key_lines(body):
            if key != "IRONY" or not value or value.strip().upper().startswith("NONE"):
                continue
            f = cp._fields(value)
            who = cp._match_name(f[0], names) if f else ""
            what = f[1] if len(f) > 1 else ""
            if who in names and what:
                irony.append({"name": who, "what": cp._clip(what, 160)})
    read = {c["name"] for c in found}
    return {"characters": found, "irony": irony, "dropped": dropped, "unmatched": unmatched,
            "not_read": [n for n in names if n not in read]}


# ── The scan's figure (T6) ─────────────────────────────────────────────

# ``scripts/score_character_tests.py --test knows`` on
# ``benchmark/characters/knows/``: planted "too soon" lines the scan's
# "Speaks of it" finds, and the notes it gives where none was planted.
KNOWS_SCAN_SCORE = {"found": 3, "planted": 6, "false": 0, "projects": 3}


def knows_scan_meets() -> bool:
    """Speaks of it is shown only at two in five or better (T6)."""
    s = KNOWS_SCAN_SCORE
    return s["planted"] > 0 and s["found"] / s["planted"] >= cp.SHOW_AT


def knows_scan_figure() -> str:
    s = KNOWS_SCAN_SCORE
    words = (f"the scan finds {s['found']} of {s['planted']} planted lines that speak of "
             f"something too soon, with {s['false']} false, in {s['projects']} sample projects")
    return words if knows_scan_meets() else words + "; not shown (below two in five)"
