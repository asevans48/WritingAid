"""The character prompts, their parsers and the plain-tier scan (piece C.1).

One module for every prompt in ``docs/publishing/character_prompts.md``
(README decisions 21 and 22). C.1 builds prompts 1 to 4 (emotion,
personality, test an emotion, lines out of voice); each later piece (C.2,
C.3, C.4 to C.18) adds its own prompt to ``PROMPTS`` here and its parser
beside the others, so no prompt has a second copy anywhere.

What every prompt follows (the prompts file, *What every prompt follows*):

* **Line answers**, ``KEY: value`` inside ``CHARACTER:`` … ``END`` blocks;
  a parser reads the keys it knows, ignores the rest, and raises
  ``Unreadable`` ("the model's answer couldn't be read") when a required key
  is missing. The caller then shows the plain tier with that sentence.
* **Quotes are checked** (``find_quote``): a quote not in the passage is
  dropped and counted ("dropped: quote not in the text"); the paragraph is
  taken from where the quote was found, never from the model.
* **A fixed list of emotions** (``EMOTIONS``) and a table of synonyms
  (``emotion_of``); anything else is "other: <word>".
* **Strength 0 to 5**; the compact prompts ask for 0 to 3, scaled ×5/3.
* **Compact for local models** (``is_local_llm``): 4 cards not 8, notes of
  200 characters not 400, 6 sample lines not 12, the optional keys left out.
* **Reasoning models**: a thinking block is removed before parsing
  (``strip_thinking``).

No Qt. Nothing here calls a model, reads a store or writes anything: the
callers (``character_tests``) give it the project's material.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from src.ai import tests_words

# ── The list of emotions ───────────────────────────────────────────────

EMOTIONS = ("joy", "anger", "fear", "sadness", "surprise", "disgust", "calm",
            "tenderness", "contempt", "shame", "longing", "flat")
EMOTION_LIST = ", ".join(EMOTIONS)

# A word outside the list, mapped onto it (the prompts file gives the first
# seven; the rest are the same kind of plain synonym).
SYNONYMS = {
    "furious": "anger", "angry": "anger", "rage": "anger", "fury": "anger",
    "irritation": "anger", "irritated": "anger", "annoyed": "anger", "annoyance": "anger",
    "frustration": "anger", "frustrated": "anger", "resentment": "anger", "indignation": "anger",
    "scared": "fear", "afraid": "fear", "terror": "fear", "terrified": "fear", "dread": "fear",
    "anxiety": "fear", "anxious": "fear", "nervous": "fear", "nervousness": "fear",
    "panic": "fear", "worry": "fear", "worried": "fear", "alarm": "fear", "unease": "fear",
    "content": "calm", "contentment": "calm", "peace": "calm", "peaceful": "calm",
    "serene": "calm", "serenity": "calm", "relaxed": "calm", "composure": "calm",
    "composed": "calm", "resolve": "calm", "resolute": "calm", "determination": "calm",
    "grief": "sadness", "sorrow": "sadness", "sad": "sadness", "despair": "sadness",
    "melancholy": "sadness", "grieving": "sadness", "misery": "sadness", "regret": "sadness",
    "love": "tenderness", "affection": "tenderness", "fondness": "tenderness",
    "warmth": "tenderness", "compassion": "tenderness", "care": "tenderness",
    "guilt": "shame", "guilty": "shame", "embarrassment": "shame", "embarrassed": "shame",
    "humiliation": "shame", "remorse": "shame",
    "yearning": "longing", "desire": "longing", "nostalgia": "longing", "homesick": "longing",
    "homesickness": "longing", "loneliness": "longing", "lonely": "longing", "hope": "longing",
    "happy": "joy", "happiness": "joy", "delight": "joy", "elation": "joy", "glee": "joy",
    "relief": "joy", "excitement": "joy", "excited": "joy", "amusement": "joy",
    "pride": "joy", "triumph": "joy",
    "shock": "surprise", "astonishment": "surprise", "amazement": "surprise",
    "startled": "surprise", "disbelief": "surprise", "confusion": "surprise",
    "revulsion": "disgust", "disgusted": "disgust", "nausea": "disgust", "loathing": "disgust",
    "scorn": "contempt", "disdain": "contempt", "derision": "contempt", "smugness": "contempt",
    "numb": "flat", "numbness": "flat", "neutral": "flat", "none": "flat", "blank": "flat",
    "indifference": "flat", "detached": "flat", "detachment": "flat",
}

OTHER = "other: "


def emotion_of(word: str) -> str:
    """An answer read onto the list: the word itself, its synonym, or
    "other: <word>" (shown as given). "" for nothing."""
    w = re.sub(r"[^a-z\s-]", "", (word or "").strip().lower()).strip()
    if not w:
        return ""
    if w in EMOTIONS:
        return w
    if w in SYNONYMS:
        return SYNONYMS[w]
    first = w.split()[0] if w.split() else w
    if first in EMOTIONS:
        return first
    if first in SYNONYMS:
        return SYNONYMS[first]
    return OTHER + (word or "").strip()[:30]


# ── Settings, sizes and the registry of prompts ────────────────────────

READING_TEMPERATURE, VOICE_TEMPERATURE = 0.2, 0.8
READING_TOKENS, LINE_TOKENS = 700, 250
CARDS_FULL, CARDS_COMPACT = 8, 4
NOTES_FULL, NOTES_COMPACT = 400, 200
LINES_FULL, LINES_COMPACT = 12, 6
KNOWN_MAX = 10
QUOTE_WORDS = 15
COMPACT_SCALE = 5 / 3                       # 0-3 answers shown as 0-5

UNREADABLE = "the model's answer couldn't be read"
DROPPED = "dropped: quote not in the text"


class Unreadable(ValueError):
    """The model's answer lacks a required key: the caller shows the plain
    tier with this sentence."""

    def __init__(self, detail: str = ""):
        super().__init__(UNREADABLE + (f" ({detail})" if detail else ""))
        self.detail = detail


@dataclass(frozen=True)
class Prompt:
    """One prompt of the prompts file: its number there, what it is, and
    how it is asked. ``reading`` prompts are scored as notes (M.2)."""
    key: str
    number: int
    title: str
    piece: str
    temperature: float
    max_tokens: int
    reading: bool = True


# Later pieces add theirs here (C.2: "interview", 5; C.3: "arc", 6, "keep", 7; …).
PROMPTS: Dict[str, Prompt] = {
    "emotion": Prompt("emotion", 1, "Emotion", "C.1", READING_TEMPERATURE, READING_TOKENS),
    "personality": Prompt("personality", 2, "Personality", "C.1", READING_TEMPERATURE,
                          READING_TOKENS),
    "test": Prompt("test", 3, "Test an emotion", "C.1", VOICE_TEMPERATURE, LINE_TOKENS,
                   reading=False),
    "voice": Prompt("voice", 4, "Lines out of voice", "C.1", READING_TEMPERATURE,
                    READING_TOKENS),
    "interview": Prompt("interview", 5, "Interview", "C.2", VOICE_TEMPERATURE, LINE_TOKENS,
                        reading=False),
    # C.3: the Critique's Emotion report (a reading), and the lines prompt 7
    # adds to the Improve window's own Suggestions prompt (asked with that
    # prompt's own settings, so not a reading of its own).
    "arc": Prompt("arc", 6, "The emotional arc of a chapter", "C.3", READING_TEMPERATURE,
                  READING_TOKENS),
    "keep": Prompt("keep", 7, "Suggestions keep the emotion", "C.3", 0.7, 1800,
                   reading=False),
    # C.4: who says each line, with the names removed (a reading).
    "who": Prompt("who", 8, "Who said it?", "C.4", READING_TEMPERATURE, READING_TOKENS),
    # C.5: whose head each paragraph is in, and where it slips (a reading).
    "pov": Prompt("pov", 9, "Whose head?", "C.5", READING_TEMPERATURE, READING_TOKENS),
    # C.6: what a first reader understands from the page alone (a reading).
    "cold": Prompt("cold", 10, "Cold read", "C.6", READING_TEMPERATURE, READING_TOKENS),
    # C.7: what each speaker in an exchange wants, says and leaves unsaid (a reading).
    "wants": Prompt("wants", 11, "Wants and subtext", "C.7", READING_TEMPERATURE,
                    READING_TOKENS),
    # C.8: the passage's tone, blind to the planned one (a reading).
    "tone": Prompt("tone", 12, "Tone", "C.8", READING_TEMPERATURE, READING_TOKENS),
}


# ── Thinking blocks, quotes and lines ──────────────────────────────────

_THINK = (re.compile(r"\[THINK\].*?\[/THINK\]", re.S | re.I),
          re.compile(r"<think>.*?</think>", re.S | re.I),
          re.compile(r"<thinking>.*?</thinking>", re.S | re.I))
_THINK_CLOSE = re.compile(r"\[/THINK\]|</think>|</thinking>", re.I)
_THINK_OPEN = re.compile(r"\[THINK\]|<think>|<thinking>", re.I)


def strip_thinking(reply: str) -> str:
    """The answer without a reasoning model's thinking (``[THINK]…[/THINK]``,
    ``<think>…</think>``). A closing tag with no opening one (the template
    opened it) keeps what follows it; an opening one never closed (the
    answer ran out while thinking) leaves nothing to read."""
    text = reply or ""
    for rx in _THINK:
        text = rx.sub("", text)
    close = list(_THINK_CLOSE.finditer(text))
    if close:
        text = text[close[-1].end():]
    opened = _THINK_OPEN.search(text)
    if opened:
        text = text[:opened.start()]
    return text.strip()


_QUOTE_MARKS = "\"“”‘’'«»"
_WORD = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)?")


def _clean_quote(quote: str) -> str:
    q = (quote or "").strip()
    q = re.sub(r"\[\d+\]\s*$", "", q).strip()
    return q.strip(_QUOTE_MARKS + " .,;:").strip()


def find_quote(text: str, quote: str) -> Optional[Tuple[int, int]]:
    """(start, end) of ``quote`` in ``text``, ignoring quotation marks, case
    and spacing and allowing one small difference (one word changed, added
    or left out; or a word spelt a little differently, as
    ``fuzzy_match`` judges names). None when it is not there."""
    q = _clean_quote(quote)
    if len(q) < 3 or not text:
        return None
    at = text.find(q)
    if at >= 0:
        return at, at + len(q)
    lower = text.lower()
    at = lower.find(q.lower())
    if at >= 0:
        return at, at + len(q)
    words = [m.group(0).lower().replace("’", "'") for m in _WORD.finditer(q)]
    if not words:
        return None
    spans = [(m.start(), m.end(), m.group(0).lower().replace("’", "'"))
             for m in _WORD.finditer(text)]
    n = len(words)
    if n == 1:
        return None                           # a single word: only an exact match
    best = None
    for size in (n, n - 1, n + 1):
        if size < 2:
            continue
        for i in range(0, len(spans) - size + 1):
            window = [s[2] for s in spans[i:i + size]]
            if _one_difference(words, window):
                best = (spans[i][0], spans[i + size - 1][1])
                break
        if best:
            break
    return best


def _close_word(a: str, b: str) -> bool:
    if a == b:
        return True
    if min(len(a), len(b)) < 4:
        return False
    from src.utils.fuzzy_match import _similarity
    return _similarity(a, b) >= 0.75


def _one_difference(want: List[str], got: List[str]) -> bool:
    """At most one word differs: changed, added or left out."""
    if len(want) == len(got):
        diff = [i for i, (a, b) in enumerate(zip(want, got)) if a != b]
        if not diff:
            return True
        if len(diff) == 1:
            return True if len(want) >= 3 else _close_word(want[diff[0]], got[diff[0]])
        return False
    longer, shorter = (want, got) if len(want) > len(got) else (got, want)
    if len(longer) - len(shorter) != 1 or len(shorter) < 2:
        return False
    for i in range(len(longer)):
        if longer[:i] + longer[i + 1:] == shorter:
            return True
    return False


def _quote_and_paragraph(field: str) -> Tuple[str, Optional[int]]:
    """'"words" [3]' → ("words", 3); 'NONE' → ("", None)."""
    f = (field or "").strip()
    if not f or f.upper().startswith("NONE"):
        return "", None
    m = re.search(r"\[(\d+)\]\s*$", f)
    para = int(m.group(1)) if m else None
    if m:
        f = f[:m.start()].strip()
    return _clean_quote(f), para


def _fields(value: str) -> List[str]:
    return [p.strip().strip("*_ ").strip() for p in (value or "").split("|")]


def _strength(value: str, compact: bool) -> Optional[int]:
    m = re.search(r"(\d+(?:\.\d+)?)", value or "")
    if not m:
        return None
    n = float(m.group(1))
    top = 3 if compact else 5
    n = max(0.0, min(float(top), n))
    if compact:
        n *= COMPACT_SCALE
    return int(round(n))


_KEY_LINE = re.compile(r"^\s*[-*•]?\s*\**([A-Z][A-Z ']{1,24}?)\**\s*:\s*(.*)$")


def _key_lines(text: str) -> List[Tuple[str, str]]:
    """Each line's KEY and value ("TOLD OR SHOWN", "SHOWN"); other lines as
    ("", line)."""
    out = []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        m = _KEY_LINE.match(line)
        if m and m.group(1).strip().upper() == m.group(1).strip():
            out.append((m.group(1).strip().upper(), m.group(2).strip()))
        else:
            out.append(("", line))
    return out


def blocks(reply: str) -> List[List[Tuple[str, str]]]:
    """The ``CHARACTER:`` … ``END`` blocks of a reply, each as its key lines
    (a block cut off before its END is kept: cut at the last full line)."""
    out: List[List[Tuple[str, str]]] = []
    current: Optional[List[Tuple[str, str]]] = None
    for key, value in _key_lines(reply):
        if key == "CHARACTER":
            current = [(key, value)]
            out.append(current)
        elif key == "" and value.strip().upper().rstrip(".") == "END":
            current = None
        elif current is not None:
            current.append((key, value))
    return out


# ── The passage ────────────────────────────────────────────────────────

@dataclass
class Passage:
    """The words a test reads: the highlight, or the paragraph at the
    cursor. ``start`` is where they begin in the chapter's text."""
    text: str
    start: int = 0
    at_cursor: bool = False                     # nothing was highlighted
    title: str = ""                             # the chapter's title, for the card
    paragraphs: List[Tuple[int, str]] = field(default_factory=list)   # (offset in text, words)
    scene: int = 0                              # C.4: the scene at the cursor (1-based), or 0
    scenes: int = 0                             # how many scenes the chapter has
    exchange: bool = False                      # C.7: the exchange at the cursor

    def __post_init__(self):
        if not self.paragraphs:
            self.paragraphs = split_paragraphs(self.text)

    @property
    def end(self) -> int:
        return self.start + len(self.text)

    def numbered(self) -> str:
        return "\n".join(f"[{n}] {p}" for n, (_o, p) in enumerate(self.paragraphs, 1))

    def paragraph_at(self, offset: int) -> int:
        """The paragraph (1-based) holding ``offset`` (in the passage)."""
        n = 1
        for i, (o, _p) in enumerate(self.paragraphs, 1):
            if o <= offset:
                n = i
        return n

    def locate(self, quote: str) -> Optional[Tuple[int, int, int]]:
        """(start, end) in the passage and its paragraph, or None."""
        where = find_quote(self.text, quote)
        if where is None:
            return None
        return where[0], where[1], self.paragraph_at(where[0])

    def what(self) -> str:
        """"3 paragraphs", "the paragraph at the cursor", "scene 2" (C.4),
        "the exchange at the cursor" (C.7)."""
        if self.exchange:
            return "the exchange at the cursor"
        if self.scene:
            return f"scene {self.scene}" if self.scenes > 1 else "the scene at the cursor"
        if self.at_cursor:
            return "the paragraph at the cursor"
        n = len(self.paragraphs)
        return f"{n} paragraph{'s' if n != 1 else ''}"


def split_paragraphs(text: str) -> List[Tuple[int, str]]:
    """Non-empty paragraphs with their offsets; cues and speaker labels kept
    as they are (F.4)."""
    out, offset = [], 0
    for line in (text or "").split("\n"):
        stripped = line.strip()
        if stripped:
            out.append((offset + line.index(stripped[0]), stripped))
        offset += len(line) + 1
    return out


def fingerprint(text: str) -> str:
    import hashlib
    return hashlib.sha1((text or "").encode("utf-8", "replace")).hexdigest()[:16]


# ── The shared pieces: cards, known by then, their lines ───────────────

ROLES = {"protagonist": "protagonist", "antagonist": "antagonist", "major": "major",
         "minor": "minor"}


def _clip(text: str, n: int) -> str:
    text = " ".join((text or "").split())
    if len(text) <= n:
        return text
    cut = text[:n - 1].rsplit(" ", 1)[0]
    return (cut or text[:n - 1]) + "…"


def card_text(character: Any, compact: bool = False) -> str:
    """The writer's notes on a character for a card: personality, the
    sheet's goals and the notes, trimmed (never the secret; F.7)."""
    bits = []
    personality = (getattr(character, "personality", "") or "").strip()
    if personality:
        bits.append(personality)
    traits = getattr(character, "personality_traits", None) or []
    if traits:
        bits.append("traits: " + ", ".join(str(t) for t in traits[:6]))
    for label, attr in (("wants", "want"), ("drives", "motivations"), ("fears", "fears"),
                        ("speaks", "speaking_style")):
        v = (getattr(character, attr, "") or "").strip()
        if v:
            bits.append(f"{label}: {v}")
    notes = (getattr(character, "notes", "") or "").strip()
    if notes:
        bits.append(notes)
    return _clip("; ".join(bits), NOTES_COMPACT if compact else NOTES_FULL)


def card(character: Any, compact: bool = False) -> str:
    """``- {name} ({role}): {notes}``"""
    role = ROLES.get((getattr(character, "character_type", "") or "").lower(), "character")
    notes = card_text(character, compact)
    return f"- {character.name} ({role}): {notes or '(no notes)'}"


def cards(characters: Sequence[Any], compact: bool = False) -> str:
    chosen = list(characters)[:CARDS_COMPACT if compact else CARDS_FULL]
    return "\n".join(card(c, compact) for c in chosen) or "(none named)"


def name_index(names: Iterable[str]) -> Dict[str, str]:
    """Variant (full name, first name, surname) → the character's name."""
    from src.ai.dialogue_speakers import _name_index
    return _name_index(names)


def named_in(text: str, characters: Sequence[Any]) -> List[Any]:
    """The characters named in ``text`` or speaking in it, in order of
    first appearance."""
    by_name = {c.name: c for c in characters if getattr(c, "name", "")}
    index = name_index(by_name)
    if not index:
        return []
    alts = "|".join(sorted((re.escape(v) for v in index), key=len, reverse=True))
    first: Dict[str, int] = {}
    for m in re.finditer(rf"\b({alts})\b", text or ""):
        name = index[m.group(1)]
        first.setdefault(name, m.start())
    from src.ai.dialogue_speakers import attribute_lines
    for line in attribute_lines(text or "", list(by_name)):
        if line.speaker and line.speaker not in first:
            first[line.speaker] = max(0, line.start)
    return [by_name[n] for n in sorted(first, key=first.get)]


def known_lines(facts: Sequence[Dict[str, Any]], names: Sequence[str]) -> str:
    """Up to ``KNOWN_MAX`` facts about the carded characters from earlier
    chapters ("Mara: lost her brother at sea (chapter 2)"), or the line
    ``(nothing recorded)``."""
    index = name_index(names)
    out = []
    for f in facts:
        subject = str(f.get("subject", "")).strip()
        who = index.get(subject) or next((index[w] for w in subject.split() if w in index), "")
        if not who:
            continue
        where = f.get("chapter") or ""
        out.append(f"{who}: {str(f.get('fact', '')).strip()}" + (f" ({where})" if where else ""))
        if len(out) >= KNOWN_MAX:
            break
    return "\n".join(out) or "(nothing recorded)"


def spread(lines: Sequence[str], n: int) -> List[str]:
    """``n`` lines spread evenly across ``lines`` (in book order)."""
    lines = [l for l in lines if (l or "").strip()]
    if len(lines) <= n:
        return list(lines)
    step = len(lines) / n
    return [lines[int(i * step)] for i in range(n)]


def lines_block(lines: Sequence[str]) -> str:
    return "\n".join(f'- "{l}"' for l in lines) or "(no lines yet)"


# ── 1. Emotion ─────────────────────────────────────────────────────────

EMOTION_SYSTEM = ("You are a careful fiction editor reading for what the characters feel. "
                  "You report only what the passage shows or tells, and you quote it. You "
                  "never invent events, and you never rewrite the writer's words.")


@tests_words.standard("emotion", EMOTION_SYSTEM)   # S.12
def emotion_prompt(cards_text: str, known: str, passage: str,
                   compact: bool = False) -> Tuple[str, str]:
    """(system, user) for prompt 1."""
    parts = ["THE CHARACTERS (from the writer's notes):", cards_text, ""]
    if not compact:
        parts += ["WHAT IS KNOWN BEFORE THIS PASSAGE:", known, ""]
    parts += ["THE PASSAGE (paragraphs numbered):", passage, "",
              "For each character above who appears in the passage, write one block",
              "exactly like this, and nothing else:", "",
              "CHARACTER: <name exactly as listed>",
              f"FELT: <one emotion from the list> | <strength 0-{3 if compact else 5}>"]
    if not compact:
        parts.append("ALSO: <a second emotion from the list, or NONE>")
    parts.append('SHOWN BY: "<their or the narrator\'s exact words, under 15 words>" '
                 '[<paragraph>]')
    if not compact:
        parts += ["SHIFT: <how it changes through the passage, under 15 words, or NONE>",
                  'HELD BACK: <an emotion the text suggests they hide, or NONE> | '
                  '"<exact words>" or NONE']
    parts += ["TOLD OR SHOWN: SHOWN, TOLD or BOTH", "END", "",
              f"The list: {EMOTION_LIST}.",
              "Quote only words that are in the passage. If you cannot see what a",
              "character feels, write FELT: flat | 0 and SHOWN BY: NONE. A character who",
              "speaks but is not listed gets a block under the name the passage uses."]
    return EMOTION_SYSTEM, "\n".join(parts)


def _match_name(name: str, names: Sequence[str]) -> str:
    name = (name or "").strip().strip("*_\"“” ")
    if not name:
        return ""
    if name in names:
        return name
    index = name_index(names)
    if name in index:
        return index[name]
    from src.utils.fuzzy_match import find_similar
    return find_similar(name, list(names), threshold=0.8) or name


def parse_emotion(reply: str, passage: Passage, names: Sequence[str],
                  compact: bool = False) -> Dict[str, Any]:
    """{"characters": [{name, emotion, strength, also, quote, start, end,
    paragraph, shift, held_back, held_quote, held_start, held_end, told}],
    "dropped": n, "not_read": [names]}. Raises ``Unreadable``."""
    text = strip_thinking(reply)
    found, dropped = [], 0
    for block in blocks(text):
        keys: Dict[str, str] = {}
        for k, v in block:
            if k and k not in keys:
                keys[k] = v
        name = _match_name(keys.get("CHARACTER", ""), names)
        if not name or "FELT" not in keys:
            continue
        felt = _fields(keys["FELT"])
        emotion = emotion_of(felt[0]) if felt and felt[0] else ""
        if not emotion:
            continue
        item: Dict[str, Any] = {"name": name, "emotion": emotion,
                                "strength": _strength(felt[1] if len(felt) > 1 else "", compact),
                                "also": "", "quote": "", "start": -1, "end": -1, "paragraph": 0,
                                "shift": "", "held_back": "", "held_quote": "",
                                "held_start": -1, "held_end": -1, "told": False}
        also = keys.get("ALSO", "")
        if also and not also.upper().startswith("NONE"):
            item["also"] = emotion_of(_fields(also)[0])
        quote, _para = _quote_and_paragraph(keys.get("SHOWN BY", ""))
        if quote:
            where = passage.locate(quote)
            if where is None:
                dropped += 1
            else:
                item.update(quote=passage.text[where[0]:where[1]], start=where[0],
                            end=where[1], paragraph=where[2])
        shift = keys.get("SHIFT", "")
        if shift and not shift.upper().startswith("NONE"):
            item["shift"] = _clip(shift, 120)
        held = _fields(keys.get("HELD BACK", ""))
        if held and held[0] and not held[0].upper().startswith("NONE"):
            hq, _p = _quote_and_paragraph(held[1] if len(held) > 1 else "")
            where = passage.locate(hq) if hq else None
            if hq and where is None:
                dropped += 1                    # the finding goes with its quote
            else:
                item["held_back"] = emotion_of(held[0])
                if where is not None:
                    item.update(held_quote=passage.text[where[0]:where[1]],
                                held_start=where[0], held_end=where[1])
        told = keys.get("TOLD OR SHOWN", "").upper()
        item["told"] = told.startswith("TOLD") or told.startswith("BOTH")
        item["told_word"] = "both" if told.startswith("BOTH") else (
            "told" if told.startswith("TOLD") else "shown" if told.startswith("SHOWN") else "")
        if not any(f["name"] == name for f in found):
            found.append(item)
    if not found:
        raise Unreadable("no CHARACTER block with FELT")
    read = {f["name"] for f in found}
    return {"characters": found, "dropped": dropped,
            "not_read": [n for n in names if n not in read]}


# ── 2. Personality ─────────────────────────────────────────────────────

PERSONALITY_SYSTEM = ("You are a careful fiction editor reading for character. You say what "
                      "the passage shows of each person's nature, and you quote it. You compare "
                      "it with the writer's own notes about them, not with what you would have "
                      "written.")


@tests_words.standard("personality", PERSONALITY_SYSTEM)   # S.12
def personality_prompt(cards_text: str, passage: str, compact: bool = False) -> Tuple[str, str]:
    """(system, user) for prompt 2."""
    traits = 2 if compact else 3
    parts = ["THE CHARACTERS (from the writer's notes):", cards_text, "",
             "THE PASSAGE (paragraphs numbered):", passage, "",
             "For each character above who appears in the passage, one block, nothing",
             "else:", "",
             "CHARACTER: <name exactly as listed>",
             f"TRAITS: <up to {'two' if compact else 'three'} traits this passage shows, one "
             "or two words each, comma separated>",
             '- <trait>: "<exact words, under 15 words>" [<paragraph>]']
    if traits > 2:
        parts.append('- <trait>: "<exact words>" [<paragraph>]')
    parts += ["FITS THE NOTES: YES, PARTLY or NO | <under 20 words: what in the notes it "
              "matches or goes against>",
              'OUT OF CHARACTER: "<exact words>" [<paragraph>] | <why, under 20 words>',
              "END", "",
              "Write OUT OF CHARACTER: NONE when nothing goes against the notes. Give a",
              "trait only with words from the passage that show it."]
    if compact:
        parts.append("Give each trait one quote.")
    return PERSONALITY_SYSTEM, "\n".join(parts)


def parse_personality(reply: str, passage: Passage, names: Sequence[str],
                      compact: bool = False) -> Dict[str, Any]:
    """{"characters": [{name, traits: [{trait, quote, start, end, paragraph}],
    fits, fits_why, out: {quote, start, end, paragraph, why} or None}],
    "dropped": n, "not_read": [...]}. Raises ``Unreadable``."""
    text = strip_thinking(reply)
    found, dropped = [], 0
    for block in blocks(text):
        name = _match_name(next((v for k, v in block if k == "CHARACTER"), ""), names)
        if not name:
            continue
        item: Dict[str, Any] = {"name": name, "traits": [], "fits": "", "fits_why": "",
                                "out": None}
        seen_key = False
        for k, v in block:
            if k == "TRAITS":
                seen_key = True
            elif k == "FITS THE NOTES":
                seen_key = True
                f = _fields(v)
                word = (f[0] if f else "").upper()
                item["fits"] = next((w for w in ("YES", "PARTLY", "NO") if word.startswith(w)), "")
                item["fits_why"] = _clip(f[1], 140) if len(f) > 1 else ""
            elif k == "OUT OF CHARACTER":
                seen_key = True
                f = _fields(v)
                quote, _p = _quote_and_paragraph(f[0] if f else "")
                if quote:
                    where = passage.locate(quote)
                    if where is None:
                        dropped += 1
                    else:
                        item["out"] = {"quote": passage.text[where[0]:where[1]],
                                       "start": where[0], "end": where[1],
                                       "paragraph": where[2],
                                       "why": _clip(f[1], 140) if len(f) > 1 else ""}
            elif k == "" or v.lstrip()[:1] in _QUOTE_MARKS:
                # "- brave: "words" [2]" (a trait in capitals reads as a key)
                if k:
                    trait, rest = k.lower(), v
                else:
                    m = re.match(r"^[-*•]?\s*([^:\"“]{1,40}?)\s*:\s*(.+)$", v)
                    if not m:
                        continue
                    trait, rest = m.group(1).strip(" -*•"), m.group(2)
                quote, _p = _quote_and_paragraph(rest)
                if not quote:
                    continue
                where = passage.locate(quote)
                if where is None:
                    dropped += 1                 # a trait whose quote is dropped is not shown
                    continue
                if len(item["traits"]) < (2 if compact else 3):
                    item["traits"].append({"trait": _clip(trait, 40),
                                           "quote": passage.text[where[0]:where[1]],
                                           "start": where[0], "end": where[1],
                                           "paragraph": where[2]})
        if seen_key and not any(f["name"] == name for f in found):
            found.append(item)
    if not found:
        raise Unreadable("no CHARACTER block with TRAITS or FITS THE NOTES")
    read = {f["name"] for f in found}
    return {"characters": found, "dropped": dropped,
            "not_read": [n for n in names if n not in read]}


# ── 3. Test an emotion: three lines in their voice ─────────────────────

#: S.12: in the prompt bank (``tests.character_test``), the name filled in here.
TEST_SYSTEM = ("You are writing three short lines AS {name}, a character in the writer's story, "
               "so the writer can hear whether you have their voice. You are not writing the "
               "story, and nothing you write goes into it. Keep their words, their sentence "
               "length and their habits from the lines you are shown. Never use words or turns "
               "of phrase they would not.")
tests_words.register("character_test", TEST_SYSTEM)


def test_system(name: str) -> str:
    from src.ai import prompt_bank
    return prompt_bank.get("tests.character_test", "mid").replace("{name}", name)


def situation_line(emotion: str = "", situation: str = "") -> str:
    situation = " ".join((situation or "").split())
    if situation:
        return situation[:300]
    return f"They feel {emotion_of(emotion) or emotion}."


def test_prompt(name: str, card_line: str, lines: Sequence[str], voice_reading: str,
                known: str, situation: str, compact: bool = False) -> Tuple[str, str]:
    """(system, user) for prompt 3."""
    parts = ["WHO THEY ARE (the writer's notes):", card_line, "",
             "HOW THEY SPEAK (their own lines from the book, exactly as written):",
             lines_block(lines), ""]
    if not compact:
        parts += ["HOW THEY SOUND (the app's reading, if made):",
                  voice_reading or "not read yet", "",
                  "WHAT THEY KNOW BY NOW:", known, ""]
    parts += [f"THE SITUATION: {situation}", "",
              'Write exactly three lines, each on its own line starting "LINE: ".',
              "Spoken words only: no actions, no narration, no quotation marks, each",
              "under 30 words. Then one line:",
              "WHY: <under 25 words: which of their habits you used>"]
    return tests_words.sent("character_test", test_system(name), "\n".join(parts), compact)


def parse_test(reply: str) -> Dict[str, Any]:
    """{"lines": [three lines], "why": str}. Raises ``Unreadable``."""
    text = strip_thinking(reply)
    lines, why = [], ""
    for k, v in _key_lines(text):
        if k == "LINE" and v:
            line = v.strip().strip(_QUOTE_MARKS).strip()
            line = re.sub(r"^\d+[.)]\s*", "", line).strip()
            if line and len(lines) < 3:
                lines.append(_clip(line, 240))
        elif k == "WHY" and not why:
            why = _clip(v, 200)
    if not lines:
        raise Unreadable("no LINE")
    return {"lines": lines, "why": why}


# ── 4. Lines out of voice ──────────────────────────────────────────────

VOICE_SYSTEM = ("You are a careful fiction editor listening for a character's voice. You "
                "compare lines with the character's own usual way of speaking, and you name "
                "the difference plainly. You never suggest new wording.")


@tests_words.standard("voice", VOICE_SYSTEM)   # S.12
def voice_prompt(name: str, usual: Sequence[str], to_check: Sequence[str]) -> Tuple[str, str]:
    """(system, user) for prompt 4 (the compact form differs only in how
    many usual lines it is given)."""
    numbered = "\n".join(f'[{n}] "{l}"' for n, l in enumerate(to_check, 1))
    parts = [f"{name.upper()}'S USUAL LINES (from elsewhere in the book):", lines_block(usual),
             "", "LINES TO CHECK (numbered, from the passage):", numbered, "",
             f"For each numbered line that does not sound like {name}, one line:",
             'OUT: <number> | <what is different, under 20 words> | like: "<one of their '
             'usual lines that shows the difference>"',
             "If every line sounds like them, write the one line: OUT: NONE"]
    return VOICE_SYSTEM, "\n".join(parts)


def parse_voice(reply: str, to_check: Sequence[str], usual: Sequence[str]) -> Dict[str, Any]:
    """{"out": [{number, line, why, like}], "none": bool, "dropped": n}.
    A number outside the list is dropped; a "like" line not among the usual
    lines is left out (counted). Raises ``Unreadable``."""
    text = strip_thinking(reply)
    out, dropped, none, seen_out = [], 0, False, False
    for k, v in _key_lines(text):
        if k != "OUT":
            continue
        seen_out = True
        if v.upper().startswith("NONE"):
            none = True
            continue
        f = _fields(v)
        m = re.match(r"\[?(\d+)\]?", f[0] if f else "")
        if not m:
            continue
        n = int(m.group(1))
        if not 1 <= n <= len(to_check) or any(o["number"] == n for o in out):
            dropped += 1
            continue
        like = ""
        if len(f) > 2:
            lq = re.sub(r"^like\s*:\s*", "", f[2], flags=re.I)
            lq = _clean_quote(lq)
            hit = next((u for u in usual if lq and find_quote(u, lq) is not None), "")
            if hit:
                like = hit                       # their own line, exactly as written
            elif lq:
                dropped += 1
        out.append({"number": n, "line": to_check[n - 1],
                    "why": _clip(f[1], 140) if len(f) > 1 else "", "like": like})
    if not seen_out:
        raise Unreadable("no OUT line")
    return {"out": out, "none": none and not out, "dropped": dropped}


# ── 5. The interview (C.2) ─────────────────────────────────────────────

KNOWN_INTERVIEW_FULL, KNOWN_INTERVIEW_COMPACT = 20, 10
OOC = "OOC:"

# The starting prompts (the prompts file's list). {other} and {part} are
# filled by ``starters``; a prompt whose blank can't be filled is left out.
STARTERS = ("What do you want most?",
            "What are you most afraid of?",
            "What do you think of {other}?",
            "Tell me what happened in {part}, as you saw it.",
            "What would you never do?",
            "What do you wish you had said?",
            "Tell me about where you grew up.")


def starters(other: str = "", part: str = "") -> List[str]:
    out = []
    for s in STARTERS:
        if "{other}" in s and not other:
            continue
        if "{part}" in s and not part:
            continue
        out.append(s.format(other=other, part=f"“{part}”" if part else ""))
    return out


def is_ooc(question: str) -> bool:
    """A question for the model, out of character ("OOC: why did you…")."""
    return (question or "").lstrip().upper().startswith(OOC)


def ooc_question(question: str) -> str:
    q = (question or "").lstrip()
    return q[len(OOC):].strip() if is_ooc(q) else q.strip()


def interview_known(facts: Sequence[Dict[str, Any]], name: str,
                    compact: bool = False) -> str:
    """What they know by now: the facts about them, or naming them, up to
    the chosen point (20, or 10 compact; the latest when there are more),
    one per line, or ``(nothing recorded)``."""
    limit = KNOWN_INTERVIEW_COMPACT if compact else KNOWN_INTERVIEW_FULL
    chosen = about_them(facts, name)[-limit:]
    out = []
    for f in chosen:
        where = f.get("chapter") or ""
        out.append(f"{str(f.get('subject', '')).strip()}: {str(f.get('fact', '')).strip()}"
                   + (f" ({where})" if where else ""))
    return "\n".join(out) or "(nothing recorded)"


def about_them(facts: Sequence[Dict[str, Any]], name: str) -> List[Dict[str, Any]]:
    """The facts whose subject is the character, or that name them."""
    index = name_index([name])
    if not index:
        return []
    alts = "|".join(sorted((re.escape(v) for v in index), key=len, reverse=True))
    rx = re.compile(rf"\b({alts})\b")
    out = []
    for f in facts:
        subject = str(f.get("subject", "")).strip()
        if (index.get(subject) or any(w in index for w in subject.split())
                or rx.search(str(f.get("fact", "")))):
            out.append(f)
    return out


def interview_system(name: str, point: str, card_line: str, lines: Sequence[str],
                     voice_reading: str, known: str) -> str:
    """Prompt 5's system part, in character."""
    return (f"You are {name}, a character in the writer's story, answering the writer's "
            f"questions in your own voice. Speak in the first person, as you speak in the "
            f"lines below. You know only what you know at the end of {point}: if asked about "
            f"anything later, or anything you could not know, answer as {name} would when "
            f"they do not know. Keep to the writer's notes about you; where they say nothing, "
            f"answer as {name} plausibly would and keep it small. Never narrate actions, and "
            f"never speak for other characters. Under 120 words unless asked for more.\n\n"
            f"WHO YOU ARE (the writer's notes): {card_line}\n"
            f"HOW YOU SPEAK:\n{lines_block(lines)}\n"
            f"HOW YOU SOUND (the app's reading, if made): {voice_reading or 'not read yet'}\n"
            f"WHAT YOU KNOW BY NOW:\n{known}")


def interview_ooc_system(name: str, point: str, card_line: str, lines: Sequence[str],
                         voice_reading: str, known: str) -> str:
    """Prompt 5, out of character (a question starting ``OOC:``): the same
    material, so the model can say which of it it used."""
    return ("Step out of the character. Answer as yourself, briefly: why you answered the "
            "last question as you did, and which of the writer's notes, lines or known "
            "facts you used, quoting them. Say plainly where you guessed.\n\n"
            f"YOU HAVE BEEN ANSWERING AS {name}, as they are at the end of {point}, from "
            f"this:\n"
            f"WHO THEY ARE (the writer's notes): {card_line}\n"
            f"HOW THEY SPEAK:\n{lines_block(lines)}\n"
            f"HOW THEY SOUND (the app's reading, if made): {voice_reading or 'not read yet'}\n"
            f"WHAT THEY KNOW BY NOW:\n{known}")


_SENTENCE_END = re.compile(r"[.!?…][\"”’')\]]*(?=\s|$)")


def parse_interview(reply: str, name: str = "") -> str:
    """The answer, without thinking, a "Name:" in front, wrapping quotes or
    an END; a sentence cut off by the length limit is cut back to the last
    full one. Raises ``Unreadable`` when nothing is left."""
    text = strip_thinking(reply)
    lines = []
    for line in text.splitlines():
        if line.strip().upper().rstrip(".") == "END":
            break
        lines.append(line)
    text = "\n".join(lines).strip()
    if name:
        for variant in sorted(name_index([name]), key=len, reverse=True):
            m = re.match(rf"^\**{re.escape(variant)}\**\s*:\s*", text)
            if m:
                text = text[m.end():]
                break
    text = re.sub(r"^\**(?:ANSWER|REPLY)\**\s*:\s*", "", text, flags=re.I).strip()
    if len(text) >= 2 and text[0] in "\"“" and text[-1] in "\"”" and text.count(text[0]) <= 2:
        text = text[1:-1].strip()
    elif text[:1] in ("\"", "“") and text.count("\"") + text.count("“") + text.count("”") == 1:
        text = text[1:].strip()                     # an opening quote never closed (cut off)
    if text and not _SENTENCE_END.search(text[-3:] + " "):
        ends = list(_SENTENCE_END.finditer(text))
        if ends:
            text = text[:ends[-1].end()].strip()
    if not text:
        raise Unreadable("no answer")
    return _clip(text, 1500) if len(text) > 1500 else text


# The fact check after each answer (the prompts file: no model). A name,
# place, date or number in a sentence of the answer that differs from the
# one in a stored fact or the sheet, where the sentence and the fact share
# a word, gives "this goes against: {fact}".
NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
                "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
                "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
                "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
                "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100}
MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august",
          "september", "october", "november", "december")
_DAYS = {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"}
_NOT_NAMES = {"i", "i'm", "i'd", "i'll", "i've", "god", "mr", "mrs", "ms", "dr", "ooc"}
_GENERIC = set("""years year time times people thing things always never still every about
would could should there their they them then than into only over your mine yours think know
knew really just like good much many more some when what with that this have been were from
said says tell told want wanted went come came make made last first after before because
where which while who whom whose here even also once again maybe perhaps nothing something
anything everything someone anyone everyone""".split())
_STOP_WORDS = set("""the a an and or but of to in on at by for with from as is was were be been
are it its this that these those not no so than then into about over his her him she he they
them their there here had has have did does do would could should will just only very what
when where which who whom while all any each some never always my me we our you""".split())
_TOKEN = re.compile(r"[A-Za-z][A-Za-z'’-]*|\d+(?:[.,]\d+)?")


def _tokens(text: str, skip: Iterable[str] = ()) -> Dict[str, set]:
    """{"number": {9, 12}, "month": {...}, "name": {...}, "words": {stems}}."""
    skip = {s.lower() for s in skip}
    out: Dict[str, set] = {"number": set(), "month": set(), "name": set(), "words": set()}
    sentence_start = True
    for m in _TOKEN.finditer(text or ""):
        tok = m.group(0).replace("’", "'")
        low = tok.lower()
        if low.endswith("'s"):
            low = low[:-2]
        low = low.strip("'-")
        if not low:
            continue
        before = (text or "")[max(0, m.start() - 3):m.start()]
        starts = sentence_start or bool(re.search(r"[.!?…:\"“]\s*$", before)) or m.start() == 0
        sentence_start = False
        if tok[0].isdigit():
            try:
                out["number"].add(float(tok.replace(",", "")))
            except ValueError:
                pass
            continue
        if low in NUMBER_WORDS:
            out["number"].add(float(NUMBER_WORDS[low]))
            continue
        if low in MONTHS and (tok[0].isupper() or low != "may"):
            out["month"].add(low)
            continue
        if low in skip or low in _NOT_NAMES or low in _DAYS:
            continue
        if tok[0].isupper() and not starts and low not in _STOP_WORDS:
            out["name"].add(low)
            continue
        if tok[0].isupper() and starts and low not in _STOP_WORDS and low not in _GENERIC:
            out.setdefault("lead", set()).add(low)   # a name only if the fact has it too
        if len(low) >= 4 and low not in _STOP_WORDS and low not in _GENERIC:
            out["words"].add(low[:5])
    return out


def _sentences_of(text: str) -> List[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?…])\s+|\n+", text or "") if s.strip()]


def fact_check(answer: str, facts: Sequence[Dict[str, Any]], name: str = "") -> List[Dict[str, Any]]:
    """The stored facts (and the sheet's) an answer goes against: each once,
    with the sentence and what differs. No model."""
    skip = list(name_index([name])) if name else []
    skip_words = {w.lower() for v in skip for w in v.split()}
    out: List[Dict[str, Any]] = []
    for fact in facts:
        body = str(fact.get("fact", "")).strip()
        if not body:
            continue
        f = _tokens(body, skip_words)
        if not (f["number"] or f["month"] or f["name"]):
            continue
        for sentence in _sentences_of(answer):
            s = _tokens(sentence, skip_words)
            if not (f["words"] & s["words"]):
                continue
            names_here = s["name"] | (s.get("lead", set()) & f["name"])
            differs = []
            for kind, mine, theirs in (("number", s["number"], f["number"]),
                                       ("date", s["month"], f["month"]),
                                       ("name", names_here, f["name"])):
                if mine and theirs and not (mine & theirs):
                    differs.append(kind)
            if differs:
                out.append({"subject": str(fact.get("subject", "")).strip(), "fact": body,
                            "chapter": fact.get("chapter") or "", "sentence": sentence,
                            "differs": differs})
                break
    return out


def against_line(hit: Dict[str, Any]) -> str:
    """"this goes against: Mara: was twelve when … (Low Tide)"."""
    where = hit.get("chapter") or ""
    subject = hit.get("subject") or ""
    return ("this goes against: " + (f"{subject}: " if subject else "") + hit.get("fact", "")
            + (f" ({where})" if where else ""))


# ── 6. The emotional arc of a chapter (C.3, the Critique) ──────────────

ARC_SYSTEM = ("You are a careful fiction editor reading a chapter for its emotional arc. You "
              "follow what the point-of-view character and the main characters feel, scene by "
              "scene, and you report only what the text shows or tells, quoting it.")
ARC_CARDS_FULL, ARC_CARDS_COMPACT = 6, 3     # the point of view first, then 5 (or 2) more
ARC_SCENE_WORDS = 600                        # compact: each scene cut to this many words
ARC_BEATS_COMPACT, ARC_ISSUES_COMPACT = 6, 3

JUMP, NO_REACTION, TOLD, FLAT, AGAINST = ("jump", "no reaction", "told", "flat",
                                          "against the notes")
ISSUE_KINDS = {"JUMP": JUMP, "NO REACTION": NO_REACTION, "TOLD": TOLD, "FLAT": FLAT,
               "AGAINST THE NOTES": AGAINST}
# What each issue means, in the prompts file's words (shown when the model
# gives no reason of its own).
ISSUE_WORDS = {JUMP: "the emotion changes with nothing in the text to cause it",
               NO_REACTION: "something happens to them that they never react to",
               TOLD: "the feeling is named, not shown",
               FLAT: "the same emotion at the same strength all chapter",
               AGAINST: "it goes against their notes"}


def arc_characters(characters: Sequence[Any], pov: str = "", compact: bool = False) -> List[Any]:
    """The cards for prompt 6: the point-of-view character first, then the
    others named in the chapter, up to 6 (3 compact)."""
    chosen = list(characters)
    pov = (pov or "").strip().lower()
    if pov:
        first = [c for c in chosen if getattr(c, "name", "").lower() == pov
                 or getattr(c, "name", "").lower().split()[:1] == pov.split()[:1]]
        chosen = first[:1] + [c for c in chosen if c not in first[:1]]
    return chosen[:ARC_CARDS_COMPACT if compact else ARC_CARDS_FULL]


def _cut_words(text: str, n: int) -> str:
    words = (text or "").split()
    if len(words) <= n:
        return " ".join((text or "").split())
    return " ".join(words[:n]) + " …"


@tests_words.standard("arc", ARC_SYSTEM)   # S.12
def arc_prompt(cards_text: str, known: str, scenes: Sequence[str],
               compact: bool = False) -> Tuple[str, str]:
    """(system, user) for prompt 6. ``scenes``: each scene's text, in the
    scene outline's order (cut to 600 words each in the compact form)."""
    top = 3 if compact else 5
    parts = ["THE CHARACTERS (from the writer's notes):", cards_text, ""]
    if not compact:
        parts += ["WHAT HAPPENED BEFORE THIS CHAPTER:", known, ""]
    parts.append("THE CHAPTER, BY SCENE (scenes numbered as the scene outline has them):")
    for n, body in enumerate(scenes, 1):
        body = _cut_words(body, ARC_SCENE_WORDS) if compact else " ".join((body or "").split())
        parts.append(f"[scene {n}] {body}")
    parts += ["", "First, one line per scene and character who matters in it:",
              f'BEAT: <scene> | <name> | <one emotion from the list> | <strength 0-{top}> | '
              '"<exact words, under 15 words>"', "",
              "Then any of these that you find, one line each, or the line ISSUES: NONE:",
              'ISSUE: JUMP | <name> | <scene> | "<exact words>" | <the emotion changes with '
              'nothing in the text to cause it, under 20 words>',
              'ISSUE: NO REACTION | <name> | <scene> | "<exact words of the event>" | <what '
              'happens to them that they never react to>',
              'ISSUE: TOLD | <name> | <scene> | "<exact words>" | <the feeling is named, not '
              'shown>',
              "ISSUE: FLAT | <name> | - | NONE | <the same emotion at the same strength all "
              "chapter>",
              'ISSUE: AGAINST THE NOTES | <name> | <scene> | "<exact words>" | <what in their '
              'notes it goes against>', "",
              f"The list: {EMOTION_LIST}.",
              "Quote only words that are in the chapter."]
    if compact:
        parts.append(f"At most {ARC_BEATS_COMPACT} BEAT lines and {ARC_ISSUES_COMPACT} ISSUE "
                     "lines.")
    return ARC_SYSTEM, "\n".join(parts)


def _scene_number(value: str, count: int) -> Optional[int]:
    m = re.search(r"(\d+)", value or "")
    if not m:
        return None
    n = int(m.group(1))
    return n if 1 <= n <= count else None


def _locate_in(text: str, scenes: Sequence[Tuple[int, int]], scene: Optional[int],
               quote: str) -> Optional[Tuple[int, int]]:
    """Where a quote is: in its scene first, then anywhere in the chapter."""
    if scene is not None and 1 <= scene <= len(scenes):
        a, b = scenes[scene - 1]
        where = find_quote(text[a:b], quote)
        if where is not None:
            return a + where[0], a + where[1]
    return find_quote(text, quote)


def parse_arc(reply: str, text: str, scenes: Sequence[Tuple[int, int]], names: Sequence[str],
              compact: bool = False) -> Dict[str, Any]:
    """{"beats": [{scene, name, emotion, strength, quote, start, end}],
    "issues": [{kind, name, scene, quote, start, end, why}], "dropped": n,
    "none": bool}. Offsets are in the chapter. A beat whose quote is not in
    the chapter keeps its emotion without the quote; an issue whose quote
    is not there is dropped; both are counted. Raises ``Unreadable``."""
    body = strip_thinking(reply)
    beats: List[Dict[str, Any]] = []
    issues: List[Dict[str, Any]] = []
    dropped, none, seen = 0, False, set()
    count = len(scenes)
    for key, value in _key_lines(body):
        if key == "ISSUES" and value.upper().startswith("NONE"):
            none = True
            continue
        f = _fields(value)
        if key == "BEAT":
            if len(f) < 3:
                continue
            scene = _scene_number(f[0], count)
            name = _match_name(f[1], names)
            emotion = emotion_of(f[2])
            if scene is None or not name or not emotion or (scene, name) in seen:
                continue
            if compact and len(beats) >= ARC_BEATS_COMPACT:
                continue
            seen.add((scene, name))
            beat = {"scene": scene, "name": name, "emotion": emotion,
                    "strength": _strength(f[3] if len(f) > 3 else "", compact),
                    "quote": "", "start": -1, "end": -1}
            quote, _p = _quote_and_paragraph(f[4] if len(f) > 4 else "")
            if quote:
                where = _locate_in(text, scenes, scene, quote)
                if where is None:
                    dropped += 1
                else:
                    beat.update(quote=text[where[0]:where[1]], start=where[0], end=where[1])
            beats.append(beat)
        elif key == "ISSUE":
            kind = ISSUE_KINDS.get(re.sub(r"\s+", " ", (f[0] if f else "").upper()).strip())
            if kind is None or len(f) < 2:
                continue
            if compact and len(issues) >= ARC_ISSUES_COMPACT:
                continue
            name = _match_name(f[1], names)
            scene = _scene_number(f[2] if len(f) > 2 else "", count)
            quote, _p = _quote_and_paragraph(f[3] if len(f) > 3 else "")
            item = {"kind": kind, "name": name, "scene": scene, "quote": "", "start": -1,
                    "end": -1, "why": _clip(f[4], 160) if len(f) > 4 and f[4] else ""}
            if quote:
                where = _locate_in(text, scenes, scene, quote)
                if where is None:
                    dropped += 1                 # the finding goes with its quote
                    continue
                item.update(quote=text[where[0]:where[1]], start=where[0], end=where[1])
            elif kind != FLAT:
                dropped += 1                     # an issue needs its words
                continue
            if not name:
                continue
            issues.append(item)
    if not beats:
        raise Unreadable("no BEAT line")
    return {"beats": beats, "issues": issues, "dropped": dropped, "none": none and not issues}


def scan_arc(text: str, scenes: Sequence[Tuple[int, int]],
             names: Sequence[str]) -> Dict[str, Any]:
    """The plain tier for prompt 6: C.1's emotion scan on each scene. Beats
    have no strength (T5); a feeling the narration names is a "told" note
    (a scan's note, never an issue). Offsets are in the chapter."""
    beats: List[Dict[str, Any]] = []
    told: List[Dict[str, Any]] = []
    for n, (a, b) in enumerate(scenes, 1):
        part = text[a:b]
        for r in scan_emotion(part, names):
            if not r.emotion:
                continue
            hit = next((h for h in r.hits if h.emotion == r.emotion), None)
            beat = {"scene": n, "name": r.name, "emotion": r.emotion, "strength": None,
                    "words": r.words()[:4], "quote": "", "start": -1, "end": -1}
            if hit is not None:
                s, e = _sentence_around(part, hit.start)
                beat.update(quote=part[s:e].strip(), start=a + s, end=a + e)
            beats.append(beat)
            for h in r.hits:
                if h.told and not any(t["name"] == r.name and t["scene"] == n for t in told):
                    s, e = _sentence_around(part, h.start)
                    told.append({"name": r.name, "scene": n, "emotion": h.emotion,
                                 "word": h.word, "quote": part[s:e].strip(),
                                 "start": a + s, "end": a + e})
    return {"beats": beats, "told": told}


def _sentence_around(text: str, at: int) -> Tuple[int, int]:
    """The sentence holding offset ``at`` (trimmed)."""
    for s, e in _sentences(text):
        if s <= at < e:
            while s < e and text[s].isspace():
                s += 1
            return s, e
    return max(0, at), min(len(text), at + 1)


def arc_line(beats: Sequence[Dict[str, Any]]) -> str:
    """"fear 4 → anger 3 → calm": the emotions in order, a repeat folded."""
    out: List[str] = []
    for b in beats:
        word = b.get("emotion", "")
        if b.get("strength") is not None:
            word += f" {b['strength']}"
        if not out or out[-1] != word:
            out.append(word)
    return " → ".join(out)


# ── 7. Suggestions keep the emotion (C.3, the Improve window) ──────────

KEEP_HEAD = ("WHAT THE CHARACTERS FEEL HERE (the app's reading; keep it unless a\n"
             "suggestion is about it):")
SHOW_FEELING = "show the feeling"            # the new kind of suggestion (its angle)


def _felt(item: Dict[str, Any]) -> str:
    strength = item.get("strength")
    return f"{item.get('emotion', '')}" + (f" {strength}/5" if strength is not None else "")


def keep_block(items: Sequence[Dict[str, Any]]) -> str:
    """The reading as prompt 7 adds it before the Suggestions' instructions
    ("" when there is nothing to keep)."""
    lines = []
    for it in items:
        if not it.get("name") or not it.get("emotion"):
            continue
        quote = it.get("quote") or ""
        lines.append(f"- {it['name']}: {_felt(it)}"
                     + (f', shown by "{quote}"' if quote else "")
                     + ("; told, not shown" if it.get("told") else ""))
    return (KEEP_HEAD + "\n" + "\n".join(lines)) if lines else ""


def keep_rule(items: Sequence[Dict[str, Any]]) -> str:
    """Prompt 7's rule, with the first character's emotion as the example."""
    first = next((it for it in items if it.get("name") and it.get("emotion")), None)
    if first is None:
        return ""
    return ("Keep each character's emotion and its strength. If a suggestion would\n"
            "change what a character feels, or how strongly, say so in its REASON, in\n"
            f"those words: \"changes {first['name']}'s {first['emotion']}\".")


def show_feeling(items: Sequence[Dict[str, Any]]) -> Optional[Dict[str, str]]:
    """Where the reading says told: the one Show the feeling suggestion
    ({name, emotion, how, why}), or None."""
    it = next((i for i in items if i.get("told") and i.get("name") and i.get("emotion")
               and not str(i.get("emotion")).startswith(OTHER) and i["emotion"] != "flat"),
              None)
    if it is None:
        return None
    name, emotion = it["name"], it["emotion"]
    return {"name": name, "emotion": emotion,
            "how": (f"{name}'s {emotion} is named in the passage; show it instead, through "
                    "what they do, say or notice, keeping everything else"),
            "why": f"{name}'s {emotion} is named, not shown."}


# ── Without a model: the emotion scan ──────────────────────────────────

# A few dozen feeling words per emotion (the prompts file, *Without a
# model*). Inflections are listed, not stemmed, so the scan says exactly
# which word it saw.
FEELING_WORDS: Dict[str, Tuple[str, ...]] = {
    "joy": ("happy", "happier", "happiness", "joy", "joyful", "glad", "gladness", "delight",
            "delighted", "laughed", "laughing", "laugh", "laughter", "grin", "grinned",
            "grinning", "beamed", "beaming", "smiled", "smiling", "cheered", "elated",
            "thrilled", "overjoyed", "relief", "relieved", "giddy", "glee", "gleeful",
            "excited", "excitement", "rejoiced", "whooped", "proud", "pride", "triumph"),
    "anger": ("angry", "anger", "angrily", "furious", "fury", "rage", "raged", "enraged",
              "livid", "seethed", "seething", "fumed", "fuming", "snapped", "snarled",
              "shouted", "yelled", "slammed", "glared", "glaring", "scowled", "scowling",
              "clenched", "irritated", "irritation", "annoyed", "annoyance", "resentment",
              "resented", "bitter", "bitterly", "outraged", "indignant", "cross", "temper",
              "hissed", "growled"),
    "fear": ("afraid", "fear", "feared", "fearful", "frightened", "scared", "terrified",
             "terror", "dread", "dreaded", "panic", "panicked", "trembled", "trembling",
             "shaking", "shook", "shivered", "flinched", "nervous", "nervously", "anxious",
             "anxiety", "worried", "worry", "uneasy", "unease", "alarmed", "alarm", "horror",
             "horrified", "cowered", "froze", "heart pounding", "held her breath",
             "held his breath", "pale", "paled"),
    "sadness": ("sad", "sadly", "sadness", "sorrow", "sorrowful", "grief", "grieved",
                "grieving", "wept", "weeping", "cried", "crying", "tears", "tearful", "sobbed",
                "sobbing", "mourned", "mourning", "miserable", "misery", "unhappy", "heartbroken",
                "despair", "forlorn", "gloomy", "melancholy", "sighed", "aching", "ache",
                "hollow", "empty", "bereft", "downcast", "dejected"),
    "surprise": ("surprised", "surprise", "astonished", "astonishment", "amazed", "amazement",
                 "startled", "stunned", "shocked", "shock", "gasped", "gasp", "stared",
                 "staring", "blinked", "speechless", "dumbfounded", "taken aback",
                 "couldn't believe", "could not believe", "jumped", "dropped", "unexpected",
                 "suddenly"),
    "disgust": ("disgust", "disgusted", "disgusting", "revolted", "revulsion", "repulsed",
                "nauseous", "nausea", "sick", "sickened", "gagged", "retched", "spat",
                "grimaced", "grimace", "wrinkled", "foul", "vile", "rotten", "stench", "recoiled",
                "loathing", "loathed"),
    "calm": ("calm", "calmly", "calmness", "steady", "steadily", "still", "stillness",
             "quiet", "quietly", "serene", "serenely", "peaceful", "peace", "relaxed",
             "unhurried", "evenly", "even", "composed", "composure", "patient", "patiently",
             "slowly", "unruffled", "at ease", "settled", "content", "contented"),
    "tenderness": ("tender", "tenderly", "tenderness", "gently", "gentle", "softly", "soft",
                   "fond", "fondly", "fondness", "loving", "lovingly", "love", "loved",
                   "affection", "affectionate", "caressed", "stroked", "tucked", "hugged",
                   "embraced", "held her", "held him", "kissed", "cherished", "warmly", "warmth",
                   "darling", "dear", "sweetheart", "comforted", "soothed"),
    "contempt": ("contempt", "contemptuous", "scorn", "scornful", "scornfully", "sneered",
                 "sneer", "sneering", "disdain", "disdainful", "smirked", "smirk", "mocked",
                 "mocking", "derision", "derisive", "sniffed", "thinly", "coldly", "rolled her eyes",
                 "rolled his eyes", "beneath", "pathetic", "fool", "idiot", "can't spell",
                 "superior", "condescending"),
    "shame": ("ashamed", "shame", "shameful", "embarrassed", "embarrassment", "humiliated",
              "humiliation", "guilt", "guilty", "blushed", "blushing", "flushed", "mortified",
              "sheepish", "sheepishly", "sorry", "apologised", "apologized", "remorse",
              "couldn't look", "could not look", "looked away", "lowered her eyes",
              "lowered his eyes", "hung her head", "hung his head"),
    "longing": ("longing", "longed", "long for", "yearning", "yearned", "yearn", "missed",
                "miss", "missing", "wished", "wish", "wistful", "wistfully", "homesick",
                "lonely", "loneliness", "ached for", "pined", "pining", "craved", "dreamed",
                "hoped", "hope", "nostalgia", "nostalgic", "if only", "never sent"),
}
FEELING_WORDS["flat"] = ()

# A feeling named, not shown: "she felt afraid", "he was furious", "anger
# rose in her".
_NAMED = re.compile(
    r"\b(?:felt|feel|feels|feeling|was|were|is|am|are|grew|became|seemed|looked|got)\s+"
    r"(?:so\s+|very\s+|suddenly\s+|quite\s+|a\s+(?:quiet|deep|sudden|strange|cold|hot)\s+|"
    r"a\s+|an\s+|terribly\s+|deeply\s+)?(\w+)", re.I)
_RISING = re.compile(r"\b(\w+)\s+(?:rose|welled|surged|flooded|filled|swelled|gripped|"
                     r"seized|settled|washed)\b", re.I)

# Dialogue's own marks (the scan names them; T5: a scan only says what it
# can know).
_EXCLAIM = re.compile(r"!")
_BROKEN = re.compile(r"(?:—|--|\.\.\.|…)\s*(?:[\"”]|$)")
_SENTENCE = re.compile(r"[^.!?…\n]+(?:[.!?…]+[\"”’']?|$)")

_ALL_WORDS: List[Tuple[str, str]] = sorted(
    ((w, e) for e, words in FEELING_WORDS.items() for w in words),
    key=lambda pair: -len(pair[0]))


@dataclass
class ScanHit:
    word: str
    emotion: str
    start: int                                  # in the passage
    end: int
    told: bool = False


@dataclass
class ScanReading:
    """One character's line from the scan: the likeliest emotion and the
    words that suggest it (no strength: T5)."""
    name: str
    emotion: str = ""                           # "" when no feeling word was found
    hits: List[ScanHit] = field(default_factory=list)
    told: bool = False
    exclaims: int = 0
    questions: int = 0
    broken: int = 0
    lines: int = 0

    def words(self) -> List[str]:
        out = []
        for h in self.hits:
            if h.emotion == self.emotion and h.word not in out:
                out.append(h.word)
        return out

    def marks(self) -> str:
        bits = []
        for n, one, many in ((self.exclaims, "exclamation", "exclamations"),
                             (self.questions, "question", "questions"),
                             (self.broken, "broken-off line", "broken-off lines")):
            if n:
                bits.append(f"{n} {one if n == 1 else many}")
        return ", ".join(bits)


def _sentences(text: str) -> List[Tuple[int, int]]:
    return [(m.start(), m.end()) for m in _SENTENCE.finditer(text or "") if m.group(0).strip()]


def _who_said(text: str, names: Sequence[str]) -> List[Tuple[int, int, str]]:
    from src.ai.dialogue_speakers import attribute_lines
    out = []
    for line in attribute_lines(text, list(names)):
        if line.speaker and line.start >= 0:
            out.append((line.start, line.start + len(line.quote) + 2, line.speaker))
    return out


def scan_emotion(text: str, names: Sequence[str]) -> List[ScanReading]:
    """The plain tier for Emotion: for each character named or speaking in
    ``text``, the feeling words near their name (a sentence that names them,
    and the sentences after it until someone else is named), the feelings
    the narration names ("she felt…": told), and the dialogue's marks."""
    index = name_index(names)
    if not index:
        return []
    alts = "|".join(sorted((re.escape(v) for v in index), key=len, reverse=True))
    rx_name = re.compile(rf"\b({alts})\b")
    readings: Dict[str, ScanReading] = {}
    order: List[str] = []
    spoken = _who_said(text, names)

    def reading(name: str) -> ScanReading:
        if name not in readings:
            readings[name] = ScanReading(name)
            order.append(name)
        return readings[name]

    last = ""
    paragraph_start = 0
    for s, e in _sentences(text):
        if "\n" in text[paragraph_start:s]:
            paragraph_start = text.rfind("\n", 0, s) + 1
        sentence = text[s:e]
        prose = re.sub(r"[\"“][^\"”]*[\"”]", lambda m: " " * len(m.group(0)), sentence)
        named = [index[m.group(1)] for m in rx_name.finditer(prose)]
        speaker = next((who for a, b, who in spoken if a <= s < b or s <= a < e), "")
        if speaker and not named:
            who = speaker
        elif named:
            who = named[0] if len(set(named)) == 1 else ""
            if who == "" and speaker in named:
                who = speaker
            if len(set(named)) > 1 and not who:
                who = named[0]
        else:
            who = last
        for n in named:
            reading(n)
        if speaker:
            reading(speaker)
        if not who:
            continue
        last = who
        r = reading(who)
        lower = sentence.lower()
        taken: List[Tuple[int, int]] = []
        for word, emotion in _ALL_WORDS:
            for m in re.finditer(rf"(?<![\w']){re.escape(word)}(?![\w'])", lower):
                if any(a < m.end() and m.start() < b for a, b in taken):
                    continue
                taken.append((m.start(), m.end()))
                told = _is_named(lower, m.start(), word)
                r.hits.append(ScanHit(sentence[m.start():m.end()], emotion, s + m.start(),
                                      s + m.end(), told))
    for a, b, who in spoken:
        r = reading(who)
        line = text[a:b]
        r.lines += 1
        r.exclaims += len(_EXCLAIM.findall(line))
        r.questions += line.count("?")
        r.broken += 1 if _BROKEN.search(line) else 0
    out = []
    for name in order:
        r = readings[name]
        r.emotion = _likeliest(r)
        r.told = any(h.told and h.emotion == r.emotion for h in r.hits)
        out.append(r)
    return out


def _is_named(lower: str, at: int, word: str) -> bool:
    for m in _NAMED.finditer(lower):
        if m.start(1) == at:
            return True
    for m in _RISING.finditer(lower):
        if m.start(1) == at and word in ("anger", "fear", "joy", "grief", "sorrow", "shame",
                                         "dread", "panic", "happiness", "relief", "longing",
                                         "guilt", "rage", "fury", "tenderness", "love",
                                         "sadness", "calm", "disgust", "contempt"):
            return True
    return False


_WEAK = {"still", "quiet", "quietly", "slowly", "even", "evenly", "soft", "softly", "dear",
         "stared", "staring", "dropped", "jumped", "suddenly", "beneath", "empty", "hollow",
         "miss", "wish", "hope", "hoped", "dreamed", "settled", "content", "pale", "sick",
         "sorry", "cross", "shook", "froze", "fool", "superior", "love", "loved"}


def _likeliest(r: ScanReading) -> str:
    if not r.hits:
        if r.broken >= 2:
            return "fear"
        if r.exclaims >= 2:
            return "anger"
        return ""
    score: Dict[str, float] = {}
    first: Dict[str, int] = {}
    for h in r.hits:
        w = 0.5 if h.word.lower() in _WEAK else 1.0
        if h.told:
            w += 1.0
        score[h.emotion] = score.get(h.emotion, 0) + w
        first.setdefault(h.emotion, h.start)
    return max(score, key=lambda e: (score[e], -first[e]))


# How the scan did on the marked passages (``scripts/score_emotion.py``,
# ``benchmark/characters/emotion.json``): the emotion right (the marked one or
# the second), of the characters marked. Its tooltip says it (T6); below two
# in five it would not be shown as a result.
SCAN_SCORE = {"right": 20, "marked": 34}
SHOW_AT = 0.4                                   # two in five (T6)


def scan_meets() -> bool:
    return SCAN_SCORE["marked"] > 0 and SCAN_SCORE["right"] >= SHOW_AT * SCAN_SCORE["marked"]


def scan_figure() -> str:
    return (f"the scan names the right emotion for {SCAN_SCORE['right']} of "
            f"{SCAN_SCORE['marked']} characters on the marked passages")


# ── Without a model: lines furthest from their usual measures ──────────

def voice_outliers(lines: Sequence[str], profile: Any, others: Dict[str, Any],
                   limit: int = 3) -> List[Tuple[str, str]]:
    """The lines furthest from a speaker's usual measures (P.8's:
    ``dialogue_craft``), with what differs: [(line, why)]. Only for a
    speaker measured on enough lines; a line of under four words is too
    short to judge."""
    from src.ai import dialogue_craft as dc
    if profile is None or not getattr(profile, "measured", False):
        return []
    scored = []
    mine = profile.features()
    for line in lines:
        n_words = len(dc._words(line))
        if n_words < 4:
            continue
        probe = dc._measure(profile.name, [line])
        f = probe.features()
        distance = sum((a - b) ** 2 for a, b in zip(f, mine)) ** 0.5
        note = dc.line_fit(line, profile.name, dict(others, **{profile.name: profile}))
        why = []
        usual = profile.words_per_line
        if probe.words_per_line >= 2 * max(1.0, usual) and probe.words_per_line - usual >= 6:
            why.append(f"{probe.words_per_line:.0f} words; they usually speak in about "
                       f"{usual:.0f}")
        elif usual >= 2 * max(1.0, probe.words_per_line) and usual - probe.words_per_line >= 6:
            why.append(f"{probe.words_per_line:.0f} words; they usually speak in about "
                       f"{usual:.0f}")
        # A short line may have no room for a contraction: judged from 8 words.
        if n_words >= 8 and probe.contractions_per_100 == 0 and profile.contractions_per_100 >= 4:
            why.append("no contractions, where they use them freely")
        elif probe.contractions_per_100 >= 8 and profile.contractions_per_100 < 1:
            why.append("contractions, where they rarely use one")
        if probe.formal_per_100 >= 5 and profile.formal_per_100 < 1:
            why.append("formal words, where they speak plainly")
        if note:
            why.append(note.split(" sounds ", 1)[-1].replace("more like", "sounds more like"))
        if not why:
            continue
        scored.append((distance + len(why), line, "; ".join(why)))
    scored.sort(key=lambda t: -t[0])
    return [(line, why) for _d, line, why in scored[:limit]]


# ── 8. Who said it? (C.4) ──────────────────────────────────────────────
#
# Only the spoken words are sent: the app finds each line's speaker from its
# tag or beat (``dialogue_speakers.attribute_lines``: the answer key) and
# removes the tags, the beats and the narration. The usual lines come from
# elsewhere in the open manuscript, never from the passage. The tally and the
# figure below take any list of (tagged, chosen) rows, so C.12 (whose
# narration?) can use them for narrators and passages.

WHO_SPEAKERS_FULL, WHO_SPEAKERS_COMPACT = 4, 3
WHO_LINES_FULL, WHO_LINES_COMPACT = 20, 12
WHO_USUAL_FULL, WHO_USUAL_COMPACT = 6, 4
UNSURE = "UNSURE"
ALIKE_AT = 3                                    # mistaken for each other in 3 lines or more
ALIKE_DISTANCE = 0.05                           # the scan: two profiles measuring the same

WHO_SYSTEM = ("You are a careful reader listening to how characters speak. You are given each "
              "speaker's usual lines and then some lines with the names removed. You say who "
              "you think says each one, from the way it is said. When you cannot tell, you say "
              "so.")


@tests_words.standard("who", WHO_SYSTEM)   # S.12
def who_prompt(speakers: Sequence[Tuple[str, Sequence[str]]], lines: Sequence[str],
               compact: bool = False) -> Tuple[str, str]:
    """(system, user) for prompt 8. ``speakers``: [(name, their usual lines)],
    at most 4 (3 compact) with 6 lines each (4 compact); ``lines``: the spoken
    words only, at most 20 (12 compact). The reason is full only."""
    n_speakers = WHO_SPEAKERS_COMPACT if compact else WHO_SPEAKERS_FULL
    n_usual = WHO_USUAL_COMPACT if compact else WHO_USUAL_FULL
    n_lines = WHO_LINES_COMPACT if compact else WHO_LINES_FULL
    parts = ["THE SPEAKERS AND THEIR USUAL LINES (from elsewhere in the book):"]
    for name, usual in list(speakers)[:n_speakers]:
        parts.append(f"- {name}:")
        parts += [f'  "{l}"' for l in list(usual)[:n_usual]]
    parts += ["", "LINES WITH THE NAMES REMOVED (numbered):"]
    parts += [f'[{n}] "{l}"' for n, l in enumerate(list(lines)[:n_lines], 1)]
    parts += ["", "For each numbered line, one line exactly like this, and nothing else:"]
    if compact:
        parts.append("LINE: <number> | <name exactly as listed, or UNSURE>")
    else:
        parts.append("LINE: <number> | <name exactly as listed, or UNSURE> | <under 12 words: "
                     "what in the wording made you choose>")
    return WHO_SYSTEM, "\n".join(parts)


def parse_who(reply: str, count: int, names: Sequence[str],
              compact: bool = False) -> Dict[str, Any]:
    """{"picks": {number: name or UNSURE}, "why": {number: reason},
    "unknown": n, "dropped": n}. A name not among ``names`` is dropped and
    counted (``unknown``); a number outside the list, or one answered twice,
    is dropped (``dropped``). Raises ``Unreadable`` when there is no LINE."""
    text = strip_thinking(reply)
    picks: Dict[int, str] = {}
    why: Dict[int, str] = {}
    unknown = dropped = 0
    seen = False
    for k, v in _key_lines(text):
        if k != "LINE":
            continue
        seen = True
        f = _fields(v)
        m = re.match(r"\[?(\d+)\]?", f[0] if f else "")
        if not m or len(f) < 2:
            dropped += 1
            continue
        n = int(m.group(1))
        if not 1 <= n <= count or n in picks:
            dropped += 1
            continue
        said = f[1].strip().strip("*_\"“”.").strip()
        if said.upper() in (UNSURE, "UNSURE.", "UNKNOWN", "?", "CAN'T TELL", "NOT SURE"):
            picks[n] = UNSURE
        else:
            name = _match_name(said, names)
            if name not in names:
                unknown += 1
                continue
            picks[n] = name
        if not compact and len(f) > 2 and f[2]:
            why[n] = _clip(f[2], 90)
    if not seen:
        raise Unreadable("no LINE")
    return {"picks": picks, "why": why, "unknown": unknown, "dropped": dropped}


def _distance(a: Sequence[float], b: Sequence[float]) -> float:
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def scan_who(lines: Sequence[str], profiles: Dict[str, Any]) -> List[str]:
    """The scan (no model): each line given to the nearest speech profile by
    its measures alone (``SpeechProfile.features``: sentence length,
    contractions, questions, formal words). "" where two are equally near
    (the scan can't tell). ``profiles``: name → a measured profile, built
    from the speakers' lines elsewhere (never these lines)."""
    from src.ai import dialogue_craft as dc
    measured = {n: p.features() for n, p in profiles.items() if getattr(p, "measured", False)}
    out = []
    for line in lines:
        if len(measured) < 2:
            out.append("")
            continue
        probe = dc._measure("", [line]).features()
        ranked = sorted((_distance(probe, f), n) for n, f in measured.items())
        out.append("" if abs(ranked[0][0] - ranked[1][0]) < 1e-9 else ranked[0][1])
    return out


def measure_alike(profiles: Dict[str, Any]) -> List[Tuple[str, str]]:
    """Pairs of measured speakers whose usual lines measure the same (the
    scan cannot tell them apart, whatever the lines)."""
    names = [n for n, p in profiles.items() if getattr(p, "measured", False)]
    out = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if _distance(profiles[a].features(), profiles[b].features()) < ALIKE_DISTANCE:
                out.append((a, b))
    return out


def tally(rows: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """How a reading did on its scored rows (each {"tagged", "chosen",
    "scored"}; "chosen" "" or UNSURE counts as wrong): right, scored, unsure,
    who was mistaken for whom, and the pairs mistaken for each other in
    ``ALIKE_AT`` rows or more."""
    right = scored = unsure = 0
    mistaken: Dict[str, Dict[str, int]] = {}
    for r in rows:
        if not r.get("scored"):
            continue
        scored += 1
        tagged, chosen = r.get("tagged", ""), r.get("chosen", "")
        if chosen == tagged:
            right += 1
        elif not chosen or chosen == UNSURE:
            unsure += 1
        else:
            mistaken.setdefault(tagged, {}).setdefault(chosen, 0)
            mistaken[tagged][chosen] += 1
    pairs: Dict[Tuple[str, str], int] = {}
    for a, row in mistaken.items():
        for b, n in row.items():
            key = tuple(sorted((a, b)))
            pairs[key] = pairs.get(key, 0) + n
    alike = [[a, b, n] for (a, b), n in sorted(pairs.items(), key=lambda kv: -kv[1])
             if n >= ALIKE_AT]
    return {"right": right, "scored": scored, "unsure": unsure, "mistaken": mistaken,
            "alike": alike}


def chance_words(scored: int, choices: int) -> str:
    """"chance is 4 in 12" (one in the number of speakers)."""
    if scored <= 0 or choices <= 0:
        return ""
    c = scored / choices
    n = int(round(c))
    return f"chance is {'about ' if abs(c - n) > 0.05 else ''}{n} in {scored}"


def times(n: int) -> str:
    return "once" if n == 1 else "twice" if n == 2 else f"{n} times"


# How the scan did on the tagged dialogue of the benchmark
# (``scripts/score_character_tests.py --test who``,
# ``benchmark/characters/who.json``): lines given to their tagged speaker by
# the measures alone, of the lines scored, and what chance would give. Its
# tooltip says it (T6); below two in five it would not be shown as a result.
WHO_SCAN_SCORE = {"right": 163, "lines": 331, "chance": 158.33}


def who_scan_meets() -> bool:
    s = WHO_SCAN_SCORE
    return s["lines"] > 0 and s["right"] >= SHOW_AT * s["lines"]


def who_scan_figure() -> str:
    s = WHO_SCAN_SCORE
    if not s["lines"]:
        return "not yet measured on marked passages"
    return (f"by the measures alone the scan names the tagged speaker for {s['right']} of "
            f"{s['lines']} lines in published novels; chance is {round(s['chance'])}")


# ── 9. Whose head? (C.5) ───────────────────────────────────────────────
#
# Each paragraph's point of view (PARA lines) and where the narration
# enters the head of someone other than that paragraph's point of view
# (SLIP lines), quoted. The scan (no model) is ``pov_scan``'s rule, moved
# from the Companion; ``whose_head`` runs both and lays out the strip.

NARRATOR, NO_ONE = "NARRATOR", "NONE"
POV_PARAS_FULL, POV_PARAS_COMPACT = 40, 24     # paragraphs sent; the rest are counted
POV_NAMES = 8

POV_SYSTEM = ("You are a careful fiction editor reading for point of view. For each paragraph "
              "you say whose thoughts and feelings the narration gives us from the inside, and "
              "you quote where the narration enters the head of someone other than the "
              "point-of-view character. You never rewrite.")


@tests_words.standard("pov", POV_SYSTEM)   # S.12
def pov_prompt(names: Sequence[str], planned: str, numbered: str,
               compact: bool = False) -> Tuple[str, str]:
    """(system, user) for prompt 9. ``names``: the characters' names only;
    ``planned``: the chapter plan's point of view, or "not set";
    ``numbered``: the passage's paragraphs, numbered. Compact: the same,
    with the reason left out of SLIP."""
    who = ", ".join(list(names)[:POV_NAMES]) or "(none named)"
    slip = ('SLIP: <paragraph> | <whose head it enters> | "<exact words, under 15 words>"'
            if compact else
            'SLIP: <paragraph> | <whose head it enters> | "<exact words, under 15 words>" | '
            '<under 15 words: what it tells us that the point-of-view character could not '
            'know>')
    user = "\n".join([
        f"THE CHARACTERS: {who}",
        f"THE POINT OF VIEW, AS THE WRITER PLANNED IT: {planned or 'not set'}",
        "",
        "THE PASSAGE (paragraphs numbered):",
        numbered,
        "",
        "First, one line per paragraph:",
        "PARA: <number> | <whose head we are in: a name, NARRATOR for an outside or "
        "all-knowing narrator, or NONE when the paragraph gives no one's inner life>",
        "",
        "Then, for each place where the narration tells us the thoughts, feelings",
        "or knowledge of someone other than the point of view of that paragraph,",
        "one line:",
        slip,
        "If there are none, write: SLIP: NONE"])
    return POV_SYSTEM, user


def _head(value: str, names: Sequence[str]) -> str:
    """A PARA line's head: a character's name, NARRATOR or NONE."""
    v = (value or "").strip().strip("*_\"“”.").strip()
    low = v.lower()
    if not v:
        return ""
    if low in ("narrator", "the narrator", "omniscient", "all-knowing", "all knowing",
               "outside", "omniscient narrator") or low.startswith("narrator"):
        return NARRATOR
    if low in ("none", "no one", "nobody", "n/a", "-", "—"):
        return NO_ONE
    return _clip(_match_name(v, names), 40)


def parse_pov(reply: str, passage: Passage, names: Sequence[str], compact: bool = False,
              count: int = 0) -> Dict[str, Any]:
    """{"paras": {number: head}, "slips": [{para, who, quote, start, end,
    why}], "dropped": n}. A SLIP whose quote is not in the passage is
    dropped and counted; its paragraph is where the quote was found, not
    the model's number. ``count``: the paragraphs sent (a PARA outside
    them, or answered twice, is ignored). Raises ``Unreadable`` when there
    is no PARA line."""
    text = strip_thinking(reply)
    count = count or len(passage.paragraphs)
    paras: Dict[int, str] = {}
    slips: List[Dict[str, Any]] = []
    dropped = 0
    seen = False
    for k, v in _key_lines(text):
        if k == "PARA":
            f = _fields(v)
            m = re.match(r"\[?(\d+)\]?", f[0] if f else "")
            if not m or len(f) < 2:
                continue
            seen = True
            n = int(m.group(1))
            if 1 <= n <= count and n not in paras:
                head = _head(f[1], names)
                if head:
                    paras[n] = head
        elif k == "SLIP":
            f = _fields(v)
            if not f or f[0].strip().upper().rstrip(".") in ("NONE", ""):
                continue
            if len(f) < 3:
                continue
            quote = _clean_quote(f[2])
            where = passage.locate(quote) if quote else None
            if where is None:
                dropped += 1
                continue
            a, b, para = where
            who = _head(f[1], names)
            slips.append({"para": para, "who": who if who not in (NARRATOR, NO_ONE) else "",
                          "quote": passage.text[a:b], "start": a, "end": b,
                          "why": "" if compact or len(f) < 4 else _clip(f[3], 120)})
    if not seen:
        raise Unreadable("no PARA")
    return {"paras": paras, "slips": slips, "dropped": dropped}


# How the scan did on ``benchmark/characters/pov.json``
# (``scripts/score_character_tests.py --test pov``): planted slips found by
# the thought-verb rule, of the slips planted, and the false slips it gave on
# the 20 passages. Its tooltip says it (T6); below two in five it would not
# be shown as a result.
POV_SCAN_SCORE = {"found": 7, "planted": 13, "false": 2, "passages": 20}


def pov_scan_meets() -> bool:
    s = POV_SCAN_SCORE
    return s["planted"] > 0 and s["found"] >= SHOW_AT * s["planted"]


def pov_scan_figure() -> str:
    s = POV_SCAN_SCORE
    if not s["planted"]:
        return "not yet measured on marked passages"
    return (f"the scan finds {s['found']} of {s['planted']} slips planted in "
            f"{s['passages']} marked passages, with {s['false']} false slip"
            f"{'s' if s['false'] != 1 else ''}")


# ── 10. Cold read (C.6) ────────────────────────────────────────────────
#
# The model is given nothing but the passage: no cards, no known facts, no
# title. It answers as a first reader: who, where, when, what happened,
# what next, what was unclear, and what pulls it on. ``cold_read`` sets the
# answers beside the writer's own material and runs the scan.

COLD_PARAS_FULL, COLD_PARAS_COMPACT = 40, 24   # paragraphs sent; the rest are counted
COLD_UNCLEAR_COMPACT = 3
COLD_WHO_MAX = 8

COLD_SYSTEM = ("You are reading this passage for the first time, with no idea of the story "
               "around it. Say plainly what you understood and where you got lost. Do not "
               "guess beyond the page: where the page doesn't say, write UNSURE.")


@tests_words.standard("cold", COLD_SYSTEM)   # S.12
def cold_prompt(numbered: str, compact: bool = False) -> Tuple[str, str]:
    """(system, user) for prompt 10: the numbered paragraphs and nothing
    else. Compact: WHEN and READ ON left out, at most three UNCLEAR lines."""
    lines = ["THE PASSAGE (paragraphs numbered):",
             numbered,
             "",
             "Answer in these lines, and nothing else:",
             "WHO: <a name as the passage gives it> | <who you take them to be, under 15 words>",
             "(one WHO line for each person in the passage)",
             'WHERE: <where this happens, under 12 words, or UNSURE> | "<the words that told '
             'you>" or NONE']
    if not compact:
        lines.append('WHEN: <when, under 12 words, or UNSURE> | "<the words that told you>" '
                     'or NONE')
    lines += ["WHAT HAPPENED: <under 30 words>",
              "NEXT: <what you expect to happen next, under 20 words>",
              'UNCLEAR: <paragraph> | "<exact words, under 15 words>" | <what you could not '
              'follow, under 20 words>',
              ("(at most three UNCLEAR lines, or UNCLEAR: NONE)" if compact
               else "(one UNCLEAR line for each, or UNCLEAR: NONE)")]
    if not compact:
        lines.append("READ ON: <the question that would make you keep reading, under 20 "
                     "words, or NONE>")
    return COLD_SYSTEM, "\n".join(lines)


def _unsure(value: str) -> bool:
    v = (value or "").strip().strip("*_.\"“” ").lower()
    return v in ("", "unsure", "unknown", "not sure", "can't tell", "cannot tell", "unclear",
                 "none", "n/a", "?")


def _said(value: str, passage: Passage) -> Dict[str, Any]:
    """A WHERE or WHEN line: {"answer", "unsure", "quote", "start", "end",
    "dropped"} (a quote not in the passage is dropped; the answer stays)."""
    f = _fields(value)
    answer = _clip(f[0] if f else "", 100)
    out = {"answer": "" if _unsure(answer) else answer, "unsure": _unsure(answer),
           "quote": "", "start": -1, "end": -1, "dropped": 0}
    quote = _clean_quote(f[1]) if len(f) > 1 else ""
    if quote and quote.upper() != "NONE":
        where = passage.locate(quote)
        if where is None:
            out["dropped"] = 1
        else:
            out.update(quote=passage.text[where[0]:where[1]], start=where[0], end=where[1])
    return out


def parse_cold(reply: str, passage: Passage, names: Sequence[str] = (),
               compact: bool = False, count: int = 0) -> Dict[str, Any]:
    """{"who": [{name, as_, card}], "where": {…}, "when": {…} or None,
    "happened", "next", "unclear": [{para, quote, start, end, what}],
    "read_on", "dropped"}. ``names``: the writer's characters, so a WHO
    name is matched to its card ("" when it has none). An UNCLEAR whose
    quote is not in the passage is dropped and counted; its paragraph is
    where the quote was found. ``count``: the paragraphs sent. Raises
    ``Unreadable`` when none of WHERE, WHAT HAPPENED and NEXT is there."""
    text = strip_thinking(reply)
    count = count or len(passage.paragraphs)
    who: List[Dict[str, Any]] = []
    unclear: List[Dict[str, Any]] = []
    where = when = None
    happened = nxt = read_on = ""
    seen = set()
    dropped = 0
    names = list(names)
    for k, v in _key_lines(text):
        if k == "WHO":
            f = _fields(v)
            name = _clip((f[0] if f else "").strip("*_\"“” "), 40)
            if not name or name.upper() == "NONE" or len(who) >= COLD_WHO_MAX:
                continue
            if any(w["name"].lower() == name.lower() for w in who):
                continue
            card = ""
            if names:
                matched = _match_name(name, names)
                card = matched if matched in names else ""
            who.append({"name": name, "as_": _clip(f[1], 120) if len(f) > 1 else "",
                        "card": card})
        elif k == "WHERE" and where is None:
            where = _said(v, passage)
            dropped += where.pop("dropped")
            seen.add(k)
        elif k == "WHEN" and when is None and not compact:
            when = _said(v, passage)
            dropped += when.pop("dropped")
        elif k == "WHAT HAPPENED" and not happened:
            happened = _clip(v.strip("*_ "), 300)
            if happened:
                seen.add(k)
        elif k == "NEXT" and not nxt:
            nxt = "" if _unsure(v) else _clip(v.strip("*_ "), 200)
            seen.add(k)
        elif k == "READ ON" and not read_on and not compact:
            read_on = "" if _unsure(v) else _clip(v.strip("*_ "), 200)
        elif k == "UNCLEAR":
            f = _fields(v)
            if not f or f[0].strip().upper().rstrip(".") in ("NONE", ""):
                continue
            if compact and len(unclear) >= COLD_UNCLEAR_COMPACT:
                continue
            quote = _clean_quote(f[1]) if len(f) > 1 else ""
            located = passage.locate(quote) if quote else None
            if located is None:
                dropped += 1
                continue
            a, b, para = located
            if para > count or any(u["start"] == a for u in unclear):
                continue
            unclear.append({"para": para, "quote": passage.text[a:b], "start": a, "end": b,
                            "what": _clip(f[2], 140) if len(f) > 2 else ""})
    if not seen:
        raise Unreadable("no WHERE, WHAT HAPPENED or NEXT")
    return {"who": who, "where": where, "when": when, "happened": happened, "next": nxt,
            "unclear": unclear, "read_on": read_on, "dropped": dropped}


# How each part of the scan did on ``benchmark/characters/cold.json``
# (``scripts/score_character_tests.py --test cold``): planted confusions of
# each kind found, of those planted, and the false flags it gave on the
# marked passages. A part below two in five is not shown (T6).
COLD_SCANS = ("name", "pronoun", "opening")
COLD_SCAN_SCORE = {"passages": 18,
                   "name": {"found": 5, "planted": 6, "false": 0},
                   "pronoun": {"found": 6, "planted": 6, "false": 2},
                   "opening": {"found": 5, "planted": 6, "false": 0}}
COLD_SCAN_WORDS = {"name": "unintroduced names", "pronoun": "unclear pronouns",
                   "opening": "openings with no place or time"}


def cold_scan_meets(part: str) -> bool:
    s = COLD_SCAN_SCORE.get(part) or {}
    return s.get("planted", 0) > 0 and s.get("found", 0) >= SHOW_AT * s["planted"]


def cold_scan_figure() -> str:
    """"the scan finds 5 of 6 unintroduced names, … planted in 18 marked
    passages, with 3 false flags"; a part not shown is said."""
    s = COLD_SCAN_SCORE
    if not any(s[p]["planted"] for p in COLD_SCANS):
        return "not yet measured on marked passages"
    bits, off = [], []
    for p in COLD_SCANS:
        part = s[p]
        if not part["planted"]:
            continue
        said = f"{part['found']} of {part['planted']} {COLD_SCAN_WORDS[p]}"
        (bits if cold_scan_meets(p) else off).append(said)
    false = sum(s[p]["false"] for p in COLD_SCANS if cold_scan_meets(p))
    out = ""
    if bits:
        out = (f"the scan finds {', '.join(bits)} planted in {s['passages']} marked passages, "
               f"with {false} false flag{'s' if false != 1 else ''}")
    if off:
        out += ("; " if out else "") + "not shown (below two in five): " + ", ".join(off)
    return out


# ── 11. Wants and subtext (C.7) ────────────────────────────────────────
#
# For each speaker in an exchange, what they want, what they say, what they
# leave unsaid (quoted), their tactic and whether they get it; then the
# moment the balance shifts. The cards put the sheet's goals first (its
# Want and Motivations fields); never the secret (F.7). ``wants_subtext``
# lays out the plain tier (the goals and the exchange's measures) and runs
# this prompt.

TACTICS = ("ASK", "PRESS", "DEFLECT", "CONCEDE", "TEASE", "THREATEN", "PLEAD", "HIDE", "NONE")
TACTIC_SYNONYMS = {"asks": "ASK", "asking": "ASK", "question": "ASK", "questions": "ASK",
                   "presses": "PRESS", "pressing": "PRESS", "push": "PRESS", "pushes": "PRESS",
                   "insist": "PRESS", "insists": "PRESS", "demand": "PRESS", "demands": "PRESS",
                   "deflects": "DEFLECT", "deflecting": "DEFLECT", "evade": "DEFLECT",
                   "evades": "DEFLECT", "dodge": "DEFLECT", "dodges": "DEFLECT",
                   "avoid": "DEFLECT", "avoids": "DEFLECT", "concedes": "CONCEDE",
                   "yield": "CONCEDE", "yields": "CONCEDE", "gives in": "CONCEDE",
                   "teases": "TEASE", "teasing": "TEASE", "mock": "TEASE", "mocks": "TEASE",
                   "threatens": "THREATEN", "threat": "THREATEN", "warn": "THREATEN",
                   "warns": "THREATEN", "pleads": "PLEAD", "beg": "PLEAD", "begs": "PLEAD",
                   "plea": "PLEAD", "hides": "HIDE", "conceal": "HIDE", "conceals": "HIDE",
                   "lie": "HIDE", "lies": "HIDE", "none": "NONE"}
GETS = ("YES", "NO", "PARTLY", "UNCLEAR")
WANTS_PARAS_FULL, WANTS_PARAS_COMPACT = 40, 24   # paragraphs sent; the rest are counted

WANTS_SYSTEM = ("You are a careful fiction editor reading an exchange for what each speaker is "
                "after. You separate what they want from what they say, and you quote where "
                "the gap shows. You never invent events, and you never rewrite the writer's "
                "words.")


def goals_text(character: Any) -> str:
    """The sheet's goals: its Want, then its Motivations ("" when neither)."""
    bits = []
    for label, attr in (("wants", "want"), ("drives", "motivations")):
        v = (getattr(character, attr, "") or "").strip()
        if v:
            bits.append(f"{label}: {v}")
    return "; ".join(bits)


def wants_card(character: Any, compact: bool = False) -> str:
    """``- {name} ({role}): {goals first, then the notes}``; compact: the
    name, role and goals only. Never the secret (F.7)."""
    role = ROLES.get((getattr(character, "character_type", "") or "").lower(), "character")
    goals = goals_text(character)
    if compact:
        body = _clip(goals, NOTES_COMPACT) or "(no goals in the notes)"
    else:
        rest = card_text(character)
        for label, attr in (("wants", "want"), ("drives", "motivations")):
            v = (getattr(character, attr, "") or "").strip()
            if v:                                   # said once, first
                rest = rest.replace(f"{label}: {v}; ", "").replace(f"; {label}: {v}", "") \
                    .replace(f"{label}: {v}", "")
        rest = rest.strip("; ")
        body = _clip("; ".join(b for b in (goals or "(no goals in the notes)", rest) if b),
                     NOTES_FULL)
    return f"- {character.name} ({role}): {body}"


@tests_words.standard("wants", WANTS_SYSTEM)   # S.12
def wants_prompt(characters: Sequence[Any], numbered: str,
                 compact: bool = False) -> Tuple[str, str]:
    """(system, user) for prompt 11. Compact: the cards cut to name, role
    and goals; UNSAID's quote and TURN left out."""
    chosen = list(characters)[:CARDS_COMPACT if compact else CARDS_FULL]
    cards_text = "\n".join(wants_card(c, compact) for c in chosen) or "(none named)"
    unsaid = ("UNSAID: <what they leave unsaid, under 15 words, or NONE>" if compact else
              'UNSAID: <what they leave unsaid, under 15 words, or NONE> | "<exact words where '
              'the gap shows>" [<paragraph>] or NONE')
    lines = [
        "THE SPEAKERS (from the writer's notes; their goals where the notes give them):",
        cards_text,
        "",
        "THE EXCHANGE (paragraphs numbered):",
        numbered,
        "",
        "For each speaker above who speaks in the exchange, one block exactly",
        "like this, and nothing else:",
        "",
        "CHARACTER: <name exactly as listed>",
        "WANTS: <what they want from this exchange, under 15 words>",
        "SAYS: <what they ask for or claim out loud, under 15 words>",
        unsaid,
        "TACTIC: <one of " + ", ".join(TACTICS) + ">",
        "GETS IT: YES, NO, PARTLY or UNCLEAR",
        "END"]
    if not compact:
        lines += ["",
                  "Then one line for the moment the balance shifts, or TURN: NONE:",
                  'TURN: <paragraph> | "<exact words>" | <who gains or loses ground, under 15 '
                  'words>']
    return WANTS_SYSTEM, "\n".join(lines)


def tactic_of(value: str) -> str:
    """One of ``TACTICS``, or "other: <word>" for an answer outside the list."""
    v = (value or "").strip().strip("*_.\"“” ").lower()
    if not v:
        return "NONE"
    if v.upper() in TACTICS:
        return v.upper()
    if v in TACTIC_SYNONYMS:
        return TACTIC_SYNONYMS[v]
    first = v.split()[0].strip(",;")
    if first.upper() in TACTICS:
        return first.upper()
    if first in TACTIC_SYNONYMS:
        return TACTIC_SYNONYMS[first]
    return OTHER + _clip(v, 30)


def _gets(value: str) -> str:
    v = (value or "").strip().strip("*_.\"“” ").upper()
    for g in GETS:
        if v.startswith(g):
            return g
    if v.startswith("PART"):
        return "PARTLY"
    return "UNCLEAR"


def _plain_value(value: str, n: int = 120) -> str:
    v = _clip((value or "").strip().strip("*_ ").strip(), n)
    return "" if v.upper().rstrip(".") in ("NONE", "N/A", "") else v


def parse_wants(reply: str, passage: Passage, names: Sequence[str], compact: bool = False,
                count: int = 0) -> Dict[str, Any]:
    """{"speakers": [{name, wants, says, unsaid, quote, start, end, para,
    tactic, gets}], "turn": {para, quote, start, end, who} or None,
    "dropped", "unknown"}. A block for a name not listed is left out and
    counted (``unknown``); an UNSAID whose quote is not in the passage is
    dropped whole and counted, as a TURN's is; a quote's paragraph is
    where it was found. Raises ``Unreadable`` when no block has WANTS."""
    text = strip_thinking(reply)
    count = count or len(passage.paragraphs)
    names = list(names)
    speakers: List[Dict[str, Any]] = []
    dropped = unknown = 0
    for block in blocks(text):
        got = {k: v for k, v in reversed(block)}             # the first of each key wins
        name = _match_name(got.get("CHARACTER", ""), names)
        if not name or name not in names:
            unknown += 1
            continue
        if any(s["name"] == name for s in speakers):
            continue
        wants = _plain_value(got.get("WANTS", ""))
        if not wants:
            continue
        item = {"name": name, "wants": wants, "says": _plain_value(got.get("SAYS", "")),
                "unsaid": "", "quote": "", "start": -1, "end": -1, "para": 0,
                "tactic": tactic_of(got.get("TACTIC", "")), "gets": _gets(got.get("GETS IT", ""))}
        f = _fields(got.get("UNSAID", ""))
        unsaid = _plain_value(f[0] if f else "")
        if unsaid:
            quote, _para = _quote_and_paragraph(f[1]) if len(f) > 1 and not compact else ("", None)
            if quote:
                where = passage.locate(quote)
                if where is None or where[2] > count:
                    dropped += 1
                    unsaid = ""
                else:
                    a, b, para = where
                    item.update(quote=passage.text[a:b], start=a, end=b, para=para)
            item["unsaid"] = unsaid
        speakers.append(item)
    if not speakers:
        raise Unreadable("no CHARACTER block with WANTS")
    turn = None
    if not compact:
        for k, v in _key_lines(text):
            if k != "TURN":
                continue
            f = _fields(v)
            if not f or f[0].strip().upper().rstrip(".") in ("NONE", ""):
                break
            quote = _clean_quote(f[1]) if len(f) > 1 else ""
            where = passage.locate(quote) if quote and quote.upper() != "NONE" else None
            if where is None or where[2] > count:
                dropped += 1
                break
            a, b, para = where
            turn = {"para": para, "quote": passage.text[a:b], "start": a, "end": b,
                    "who": _clip(f[2], 120) if len(f) > 2 else ""}
            break
    return {"speakers": speakers, "turn": turn, "dropped": dropped, "unknown": unknown}


_TALK_WORDS = set("""going doing look looking well yeah okay sure right fine back down away
those these other every thing yes tonight today tomorrow really please sorry thanks thank
than then them very much does done gets getting
""".split())


def _stem(word: str) -> str:
    for suffix in ("ing", "ed", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            word = word[:-len(suffix)]
            break
    return word[:5]


def distinctive(text: str) -> set:
    """A text's distinctive words: stems of words of four letters or more
    that are not common words or contractions (C.7: does a reply take up
    the line before; does WANTS share a word with the goal)."""
    out = set()
    for m in _TOKEN.finditer(text or ""):
        tok = m.group(0).replace("’", "'").lower()
        if tok.endswith("'s"):
            tok = tok[:-2]
        tok = tok.strip("'-")
        if "'" in tok or len(tok) < 4 or tok[0].isdigit():
            continue
        if tok in _STOP_WORDS or tok in _GENERIC or tok in _TALK_WORDS:
            continue
        out.add(_stem(tok))
    return out


def shares_words(a: str, b: str) -> bool:
    """The two share a distinctive word."""
    return bool(distinctive(a) & distinctive(b))


# ── 12. Tone of a passage (C.8) ────────────────────────────────────────
#
# Tone is the passage's, not a character's (the writer, 28 Nov: "tone is
# more about a passage and emotion is about character emotional state"):
# the mood the narration's words, rhythm and images put a reader in. The
# model is not told the planned tone, so its reading is blind; ``passage_tone``
# sets the two side by side afterwards, and runs the scan.

TONES = ("tense", "ominous", "eerie", "bleak", "melancholy", "wistful", "calm", "warm",
         "tender", "playful", "wry", "comic", "urgent", "triumphant", "hopeful", "detached")
TONE_LIST = ", ".join(TONES)
# A word outside the list, mapped onto it (the prompts file gives the first
# ten; the rest are the same kind of plain synonym, so a chapter plan's free
# text reads onto the list too).
TONE_SYNONYMS = {
    "dark": "bleak", "brooding": "ominous", "creepy": "eerie", "funny": "comic",
    "sardonic": "wry", "cosy": "warm", "cozy": "warm", "sad": "melancholy",
    "nostalgic": "wistful", "suspenseful": "tense", "clinical": "detached",
    "foreboding": "ominous", "menacing": "ominous", "threatening": "ominous",
    "sinister": "ominous", "gloomy": "bleak", "grim": "bleak", "desolate": "bleak",
    "hopeless": "bleak", "bitter": "bleak", "spooky": "eerie", "uncanny": "eerie",
    "haunting": "eerie", "haunted": "eerie", "unsettling": "eerie", "strange": "eerie",
    "anxious": "tense", "nervous": "tense", "taut": "tense", "suspense": "tense",
    "thrilling": "tense", "uneasy": "tense", "mournful": "melancholy", "sombre": "melancholy",
    "somber": "melancholy", "sorrowful": "melancholy", "grieving": "melancholy",
    "elegiac": "melancholy", "longing": "wistful", "bittersweet": "wistful",
    "reflective": "wistful", "peaceful": "calm", "serene": "calm", "quiet": "calm",
    "tranquil": "calm", "gentle": "calm", "contemplative": "calm", "heartwarming": "warm",
    "friendly": "warm", "homely": "warm", "intimate": "tender", "loving": "tender",
    "romantic": "tender", "sweet": "tender", "lighthearted": "playful",
    "light-hearted": "playful", "light": "playful", "whimsical": "playful", "fun": "playful",
    "cheerful": "playful", "ironic": "wry", "dry": "wry", "sarcastic": "wry",
    "humorous": "comic", "farcical": "comic", "absurd": "comic", "slapstick": "comic",
    "frantic": "urgent", "breathless": "urgent", "pressing": "urgent", "hurried": "urgent",
    "victorious": "triumphant", "exultant": "triumphant", "jubilant": "triumphant",
    "uplifting": "hopeful", "optimistic": "hopeful", "hope": "hopeful",
    "cold": "detached", "matter-of-fact": "detached", "neutral": "detached",
    "distant": "detached", "flat": "detached", "tension": "tense", "dread": "ominous",
    "horror": "eerie", "sorrow": "melancholy", "grief": "melancholy", "nostalgia": "wistful",
    "warmth": "warm", "tenderness": "tender", "humour": "comic", "humor": "comic",
    "urgency": "urgent", "triumph": "triumphant",
}
# Tones close enough to count as alike (the prompts file's families).
TONE_FAMILIES = (frozenset({"tense", "ominous", "eerie"}),
                 frozenset({"melancholy", "wistful", "bleak"}),
                 frozenset({"warm", "tender"}),
                 frozenset({"playful", "wry", "comic"}))
TONE_HOW = ("WORDS", "RHYTHM", "IMAGE")
TONE_SET_BY_MAX, TONE_SHIFT_COMPACT = 3, 2
TONE_PARAS_FULL, TONE_PARAS_COMPACT = 40, 24   # paragraphs sent; the rest are counted

TONE_SYSTEM = ("You are a careful fiction editor reading for tone: the mood the passage puts "
               "a reader in through its words, rhythm and images. You are not reading what "
               "the characters feel. You quote what sets the tone, and you never rewrite.")


def tone_of(word: str) -> str:
    """An answer read onto the list of tones: the tone itself, its synonym,
    or "other: <word>". "" for nothing."""
    w = re.sub(r"[^a-z\s-]", "", (word or "").strip().lower()).strip()
    if not w or w in ("none", "n/a"):
        return ""
    if w in TONES:
        return w
    if w in TONE_SYNONYMS:
        return TONE_SYNONYMS[w]
    for part in w.split():
        part = part.strip("-")
        if part in TONES:
            return part
        if part in TONE_SYNONYMS:
            return TONE_SYNONYMS[part]
    return OTHER + (word or "").strip()[:30]


def plan_tones(plan: str) -> List[str]:
    """A chapter plan's free-text Tone read onto the list: "dark and
    brooding" → ["bleak", "ominous"]. A phrase with no known word is kept as
    "other: <phrase>"; [] for an empty field."""
    text = (plan or "").strip()
    if not text:
        return []
    out: List[str] = []
    for piece in re.split(r",|;|/|\band\b|\bbut\b|\bwith\b|\bthen\b|\bturning\b|\bto\b|&|\+",
                          text, flags=re.I):
        piece = piece.strip(" .-")
        if not piece:
            continue
        got = tone_of(piece)
        if got.startswith(OTHER):
            words = [tone_of(w) for w in piece.split()]
            known = [t for t in words if t and not t.startswith(OTHER)]
            got = known[0] if known else got
        if got and got not in out:
            out.append(got)
    known = [t for t in out if not t.startswith(OTHER)]
    return known or ([OTHER + text[:40]] if out else [])


def family_of(tone: str) -> frozenset:
    return next((f for f in TONE_FAMILIES if tone in f), frozenset({tone}))


def alike(a: str, b: str) -> bool:
    """The same tone or one of its family (two "other" words only when they
    are the same word)."""
    if not a or not b:
        return False
    return a == b or b in family_of(a)


@tests_words.standard("tone", TONE_SYSTEM)   # S.12
def tone_prompt(numbered: str, compact: bool = False) -> Tuple[str, str]:
    """(system, user) for prompt 12: the numbered paragraphs only (never the
    planned tone). Compact: ALSO left out, one SET BY line, at most two
    SHIFT lines and one AGAINST, strength 0-3."""
    top = "0-3" if compact else "0-5"
    lines = ["THE PASSAGE (paragraphs numbered):",
             numbered,
             "",
             "Answer in these lines, and nothing else:",
             f"TONE: <one tone from the list> | <strength {top}>"]
    if not compact:
        lines.append("ALSO: <a second tone from the list, or NONE>")
    lines += ['SET BY: "<exact words, under 15 words>" [<paragraph>] | WORDS, RHYTHM or IMAGE',
              "(one SET BY line)" if compact else "(up to three SET BY lines)",
              'SHIFT: <paragraph> | <tone before> -> <tone after> | "<exact words where it '
              'turns>"',
              ("(at most two SHIFT lines, or SHIFT: NONE)" if compact
               else "(one SHIFT line for each turn, or SHIFT: NONE)"),
              'AGAINST: "<exact words>" [<paragraph>] | <how this pulls against the tone, '
              'under 15 words>',
              ("(one AGAINST line, or AGAINST: NONE)" if compact
               else "(one AGAINST line for each, or AGAINST: NONE)"),
              "",
              f"The list: {TONE_LIST}."]
    return TONE_SYSTEM, "\n".join(lines)


def _tone_how(value: str) -> str:
    v = (value or "").strip().strip("*_.\"“” ").upper()
    for h in TONE_HOW:
        if v.startswith(h):
            return h
    if v.startswith("IMAGES") or v.startswith("IMAGERY"):
        return "IMAGE"
    if v.startswith("WORD"):
        return "WORDS"
    return ""


def _turn(value: str) -> Tuple[str, str]:
    """"ominous -> calm" → ("ominous", "calm")."""
    parts = re.split(r"\s*(?:->|→|=>|—>|\bto\b)\s*", (value or "").strip(), maxsplit=1)
    before = tone_of(parts[0]) if parts else ""
    after = tone_of(parts[1]) if len(parts) > 1 else ""
    return before, after


def parse_tone(reply: str, passage: Passage, compact: bool = False,
               count: int = 0) -> Dict[str, Any]:
    """{"tone", "strength", "also", "set_by": [{quote, start, end, para, how}],
    "shifts": [{para, before, after, quote, start, end}], "against": [{quote,
    start, end, para, why}], "dropped"}. A line whose quote is not in the
    passage is dropped whole and counted; its paragraph is where the quote
    was found. Compact strength is scaled ×5/3. Raises ``Unreadable`` when
    there is no TONE."""
    text = strip_thinking(reply)
    count = count or len(passage.paragraphs)
    tone, strength, also = "", None, ""
    set_by: List[Dict[str, Any]] = []
    shifts: List[Dict[str, Any]] = []
    against: List[Dict[str, Any]] = []
    dropped = 0

    def place(quote: str) -> Optional[Tuple[int, int, int]]:
        where = passage.locate(quote) if quote and quote.upper() != "NONE" else None
        return where if where is not None and where[2] <= count else None

    for k, v in _key_lines(text):
        f = _fields(v)
        none = not f or f[0].strip().upper().rstrip(".") in ("NONE", "")
        if k == "TONE" and not tone:
            tone = tone_of(f[0] if f else "")
            strength = _strength(f[1], compact) if len(f) > 1 else None
        elif k == "ALSO" and not also and not compact and not none:
            got = tone_of(f[0])
            also = "" if got == tone else got
        elif k == "SET BY" and not none:
            if len(set_by) >= (1 if compact else TONE_SET_BY_MAX):
                continue
            quote, _p = _quote_and_paragraph(f[0])
            where = place(quote)
            if where is None:
                dropped += 1
                continue
            a, b, para = where
            if any(s["start"] == a for s in set_by):
                continue
            set_by.append({"quote": passage.text[a:b], "start": a, "end": b, "para": para,
                           "how": _tone_how(f[1]) if len(f) > 1 else ""})
        elif k == "SHIFT" and not none:
            if compact and len(shifts) >= TONE_SHIFT_COMPACT:
                continue
            before, after = _turn(f[1]) if len(f) > 1 else ("", "")
            quote = _clean_quote(f[2]) if len(f) > 2 else ""
            where = place(quote)
            if where is None:
                dropped += 1
                continue
            a, b, para = where
            if any(s["start"] == a for s in shifts):
                continue
            shifts.append({"para": para, "before": before, "after": after,
                           "quote": passage.text[a:b], "start": a, "end": b})
        elif k == "AGAINST" and not none:
            if compact and against:
                continue
            quote, _p = _quote_and_paragraph(f[0])
            where = place(quote)
            if where is None:
                dropped += 1
                continue
            a, b, para = where
            against.append({"quote": passage.text[a:b], "start": a, "end": b, "para": para,
                            "why": _clip(f[1], 120) if len(f) > 1 else ""})
    if not tone:
        raise Unreadable("no TONE")
    shifts.sort(key=lambda s: s["start"])
    return {"tone": tone, "strength": strength, "also": also, "set_by": set_by,
            "shifts": shifts, "against": against, "dropped": dropped}


def tone_strip(tone: str, shifts: Sequence[Dict[str, Any]], paragraphs: int) -> List[str]:
    """Each paragraph's tone through the passage, from the turns: before the
    first turn the first one's "before" (or the passage's tone), then each
    turn's "after" from its paragraph on."""
    out: List[str] = []
    ordered = sorted(shifts, key=lambda s: s.get("para", 0))
    now = (ordered[0].get("before") if ordered else "") or tone
    i = 0
    for n in range(1, paragraphs + 1):
        while i < len(ordered) and int(ordered[i].get("para", 0) or 0) <= n:
            now = ordered[i].get("after") or now
            i += 1
        out.append(now)
    return out


# ── Without a model: the tone scan ─────────────────────────────────────

# A few dozen words per tone, counted in the narration only (dialogue left
# out). As C.1's feeling words, inflections are listed, not stemmed, so the
# scan says exactly which word it saw. A word in two lists counts for the
# first (the order of ``TONES``).
TONE_WORDS: Dict[str, Tuple[str, ...]] = {
    "tense": ("tense", "tension", "taut", "tight", "tightened", "waited", "waiting", "held his "
              "breath", "held her breath", "holding", "listened", "listening", "nerves", "gripped",
              "clenched", "crept", "creeping", "creak", "creaked", "footsteps", "behind him",
              "behind her", "watched", "watching", "click", "clicked", "ticking", "ticked",
              "sweat", "sweating", "careful", "carefully", "inch", "inched", "flinched",
              "pounding", "throat", "edge"),
    "ominous": ("ominous", "shadow", "shadows", "loomed", "looming", "gathering", "gathered",
                "thunder", "storm", "warning", "omen", "crows", "ravens", "chill", "wrong",
                "heavy", "heavier", "clouds", "bruised", "blood", "too quiet", "something "
                "waited", "dark", "darkness", "darker", "black", "blackened", "distant",
                "low", "dread", "would not come back", "never came back", "last time",
                "rumbled", "sky"),
    "eerie": ("eerie", "strange", "uncanny", "whisper", "whispered", "whispering", "ghost",
              "ghostly", "mist", "fog", "echo", "echoed", "echoes", "faint", "flicker",
              "flickered", "glimmer", "motionless", "unmoving", "no one", "nobody",
              "abandoned", "moonlight", "figure", "shape", "pale", "hollow", "silent",
              "silence", "vanished", "dolls", "empty corridor", "empty rooms"),
    "bleak": ("bleak", "grey", "gray", "ash", "ashes", "barren", "bare", "dead", "dying", "rot",
              "rotting", "ruin", "ruined", "ruins", "rubble", "rust", "rusted", "frozen",
              "wasteland", "nothing left", "endless", "empty", "hunger", "hungry", "filth",
              "mud", "sleet", "drizzle", "concrete", "stained", "broken", "hopeless",
              "futile", "cold", "nothing", "boarded"),
    "melancholy": ("melancholy", "sad", "sadness", "sorrow", "grief", "grieved", "mourning",
                   "mourned", "loss", "lost", "gone", "tears", "wept", "weeping", "sighed",
                   "alone", "lonely", "rain", "ache", "ached", "aching", "never again",
                   "grave", "funeral", "absence", "missing", "empty chair", "his coat",
                   "her coat", "still hung"),
    "wistful": ("wistful", "remembered", "remember", "memory", "memories", "once", "used to",
                "long ago", "summers", "summer", "childhood", "photographs", "photograph",
                "faded", "longing", "longed", "missed", "wished", "if only", "back then",
                "those days", "nostalgia", "years ago", "younger", "golden", "the way it was",
                "had been", "would have"),
    "calm": ("calm", "calmly", "quiet", "quietly", "still", "stillness", "gentle", "gently",
             "slow", "slowly", "peace", "peaceful", "rest", "rested", "resting", "settled",
             "ease", "easy", "drifted", "drifting", "lapped", "lapping", "hummed", "humming",
             "unhurried", "steady", "serene", "smooth", "sleepy", "breeze", "idle", "lazy",
             "lazily", "afternoon"),
    "warm": ("warm", "warmth", "glow", "glowed", "glowing", "fire", "hearth", "kitchen",
             "bread", "tea", "together", "friends", "family", "welcome", "welcomed", "home",
             "cosy", "cozy", "snug", "blanket", "candle", "candles", "supper", "baking",
             "smiled", "laughter", "soup", "table"),
    "tender": ("tender", "tenderly", "kissed", "kiss", "touched", "touch", "stroked", "cradled",
               "love", "loved", "darling", "sweetheart", "softly", "soft", "fingers",
               "hand in hand", "her hand", "his hand", "cheek", "forehead", "embrace",
               "embraced", "held her", "held him", "tucked", "lullaby", "whole hand",
               "careful hands", "close"),
    "playful": ("playful", "giggled", "giggle", "giggling", "teased", "teasing", "tease",
                "winked", "wink", "grinned", "grin", "grinning", "skipped", "danced",
                "bounced", "splashed", "tickled", "silly", "game", "games", "mischief",
                "mischievous", "chased", "prank", "joke", "joked", "cheeky", "twirled",
                "laughed", "laughing", "puppy", "kite"),
    "wry": ("wry", "wryly", "of course", "naturally", "apparently", "supposedly", "so-called",
            "as usual", "needless to say", "predictably", "inevitably", "at least", "for once",
            "ironic", "irony", "dryly", "hardly", "not exactly", "as if", "the usual",
            "which was nice", "which was something", "in theory", "allegedly", "somehow"),
    "comic": ("ridiculous", "absurd", "tripped", "toppled", "fell over", "splat", "chaos",
              "flailed", "flailing", "squawked", "honked", "yelped", "sneezed", "knocked over",
              "custard", "trousers", "ladder", "goose", "geese", "wobbled", "hiccup",
              "hiccupped", "clown", "farce", "hilarious", "sprawled", "in a heap", "landed in",
              "pie", "bucket", "soaked", "upside down"),
    "urgent": ("urgent", "ran", "run", "running", "raced", "racing", "rushed", "rush", "hurry",
               "hurried", "sprinted", "dashed", "fast", "faster", "quick", "quickly", "seconds",
               "too late", "no time", "grabbed", "shoved", "scrambled", "burst", "slammed",
               "shouted", "alarm", "siren", "sirens", "emergency", "deadline", "countdown",
               "now", "minutes"),
    "triumphant": ("triumph", "triumphant", "victory", "won", "win", "winning", "cheered",
                   "cheering", "cheers", "roared", "crowd", "raised", "banner", "flags",
                   "trophy", "champion", "conquered", "at last", "finally", "glory", "glorious",
                   "proud", "pride", "summit", "crowned", "applause", "medal", "medals", "fist",
                   "top", "made it"),
    "hopeful": ("hope", "hoped", "hopeful", "dawn", "sunrise", "spring", "new", "begin",
                "beginning", "again", "tomorrow", "maybe", "possible", "chance", "seed",
                "seeds", "green", "shoots", "bud", "buds", "promise", "future", "rebuild",
                "healing", "first light", "light", "morning", "open", "opened", "first"),
    "detached": ("noted", "recorded", "observed", "measured", "the subject", "the body",
                 "approximately", "units", "data", "procedure", "routine", "report", "filed",
                 "logged", "registered", "clinical", "forms", "number", "numbers", "percent",
                 "metres", "meters", "kilograms", "hours", "systematic", "catalogued",
                 "processed", "the deceased", "item", "items"),
}

_TONE_INDEX: List[Tuple[str, str]] = []
_seen_tone_words: set = set()
for _t in TONES:
    for _w in TONE_WORDS[_t]:
        if _w not in _seen_tone_words:
            _seen_tone_words.add(_w)
            _TONE_INDEX.append((_w, _t))
_TONE_INDEX.sort(key=lambda pair: -len(pair[0]))
del _t, _w, _seen_tone_words

# Words that are tone words only weakly (half a point): common, or often
# meant otherwise.
_TONE_WEAK = {"low", "heavy", "dark", "black", "distant", "sky", "close", "soft", "touch",
              "touched", "now", "new", "first", "open", "opened", "light", "morning", "again",
              "top", "once", "had been", "would have", "home", "table", "tea", "still",
              "quiet", "slow", "slowly", "edge", "throat", "careful", "carefully", "figure",
              "shape", "hollow", "nothing", "cold", "gone", "lost", "rain", "fire", "run",
              "ran", "raised", "summer", "afternoon", "item", "items", "number", "numbers",
              "hours", "minutes", "game", "watched", "watching", "faint", "pale", "empty",
              "broken", "family", "together", "maybe", "chance", "begin", "at least",
              "somehow", "naturally", "hardly", "as if", "finally", "pie", "bucket",
              "laughed", "laughing", "smiled", "fast", "quick", "quickly"}
SHORT_WORDS = 8                                 # a sentence under this many words is short
SHORT_RUN = 3                                   # short sentences in a row that count as a run


@dataclass
class ToneHit:
    word: str
    tone: str
    start: int                                  # in the passage
    end: int


def narration_spans(text: str) -> str:
    """``text`` with its dialogue blanked to spaces (offsets kept), so the
    scan counts the narration only."""
    return re.sub(r"\"[^\"\n]*\"|“[^”\n]*”", lambda m: " " * len(m.group(0)), text or "")


def tone_hits(text: str) -> List[ToneHit]:
    """Every tone word in the narration of ``text``, in order (the longest
    word wins where two overlap)."""
    prose = narration_spans(text).lower()
    taken: List[Tuple[int, int]] = []
    hits: List[ToneHit] = []
    for word, tone in _TONE_INDEX:
        for m in re.finditer(rf"(?<![\w']){re.escape(word)}(?![\w'])", prose):
            if any(a < m.end() and m.start() < b for a, b in taken):
                continue
            taken.append((m.start(), m.end()))
            hits.append(ToneHit(text[m.start():m.end()], tone, m.start(), m.end()))
    hits.sort(key=lambda h: h.start)
    return hits


def scan_tone(text: str, rhythm: Optional[Dict[str, Any]] = None) -> Tuple[str, List[ToneHit]]:
    """(the likeliest tone, the words that suggest it) from the narration's
    tone words and, for tense and urgent, its rhythm (``rhythm``: the
    figures from ``passage_tone.rhythm``). ("", []) when nothing suggests a
    tone. No strength (T5)."""
    hits = tone_hits(text)
    score: Dict[str, float] = {}
    first: Dict[str, int] = {}
    for h in hits:
        score[h.tone] = score.get(h.tone, 0.0) + (0.5 if h.word.lower() in _TONE_WEAK else 1.0)
        first.setdefault(h.tone, h.start)
    r = rhythm or {}
    if r.get("sentences", 0) >= 3:
        quick = r.get("longest_run", 0) >= SHORT_RUN or (r.get("mean", 99) < SHORT_WORDS)
        if quick:
            lead = "urgent" if score.get("urgent", 0) > score.get("tense", 0) else "tense"
            score[lead] = score.get(lead, 0.0) + 1.5
            first.setdefault(lead, len(text))
        broken = r.get("dashes", 0) + r.get("ellipses", 0)
        if broken and broken * 4 >= r.get("sentences", 1):
            score["tense"] = score.get("tense", 0.0) + 1.0
            first.setdefault("tense", len(text))
    if not score:
        return "", []
    best = max(score, key=lambda t: (score[t], -first[t]))
    if score[best] < 1.5:
        return "", []
    return best, [h for h in hits if h.tone == best]


# How the scan did on ``benchmark/characters/tone.json``
# (``scripts/score_character_tests.py --test tone``): the tone right (the
# marked tone, its second, or the marked tone's family) of the passages
# marked. Below two in five it is not shown (T6): the card falls back to the
# plan and the rhythm figures.
TONE_SCAN_SCORE = {"right": 22, "marked": 25}


def tone_scan_meets() -> bool:
    s = TONE_SCAN_SCORE
    return s["marked"] > 0 and s["right"] >= SHOW_AT * s["marked"]


def tone_scan_figure() -> str:
    s = TONE_SCAN_SCORE
    if not s["marked"]:
        return "not yet measured on marked passages"
    said = (f"the scan names the right tone (or one of its family) for {s['right']} of "
            f"{s['marked']} marked passages")
    return said if tone_scan_meets() else said + "; not shown (below two in five)"


# ── From an earlier reading (L.5) ──────────────────────────────────────

#: The compact prompts given a larger model's reading of the chapter in
#: place of what they cut (prompt keys). Kept only where measured at least
#: as good on the benchmark with Gemma 4 (``character_tests_scores.md``,
#: 30 Nov: Who knows what 14 → 11 of 25 known facts with it, Check against
#: the facts 20 → 17 of 20 found; so none for now). Built for "knows" and
#: "facts" (``MEASURED``); add a key here to turn it on.
MEASURED = frozenset({"knows", "facts"})
EARLIER_FOR: frozenset = frozenset()
EARLIER_HEAD = "FROM AN EARLIER READING"


def earlier_reading(project: Any, chapter: Any, text: str, key: str = "") -> str:
    """L.5: the block a compact prompt is given in place of the part of the
    chapter it cuts: the chapter's outline and the facts it establishes, as
    a larger model found them reading the whole chapter, headed "From an
    earlier reading". Only when that reading is current for ``text``, was
    made by a model larger than compact, and read the whole chapter (L.7);
    "" otherwise, and for a ``key`` (the prompt) not in :data:`EARLIER_FOR`. Nothing
    private: it is made from the chapter's own words."""
    if key not in EARLIER_FOR:
        return ""
    try:
        from src.ai import read_for_tests
        return read_for_tests.earlier_block(project, chapter, text)
    except Exception as e:
        print(f"[tests] no earlier reading: {e}")
        return ""


# C.9 on (rule 14): a prompt in its own module registers into ``PROMPTS``.
PROMPT_MODULES = ("prompts_knows", "prompts_senses", "prompts_facts",   # C.9, C.11, C.14
                  "prompts_narration", "prompts_hook",                  # C.12, C.15
                  "prompts_pace", "prompts_engage",                     # C.16, C.17
                  "prompts_relation",                                   # C.10
                  "prompts_setups")                                     # C.18
for _name in PROMPT_MODULES:
    __import__(f"src.ai.{_name}")
