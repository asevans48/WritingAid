"""Two tellings of one part, read against each other (piece G.12, no model).

A part marked **Adapted from** another (G.2: an episode from a chapter, an
article from an episode) tells the same events. Retelling them in other
words or another order is not a contradiction; a fact that differs is.
Without a model this reads four kinds of fact a reader can check:

* **a number** with what it counts ("three ships" there, "four ships" here);
* **a date** (a year, a month, a day of the week) and **a season**;
* **the time of day** (dawn, noon, dusk: night and dusk agree, morning and
  night do not);
* **a name** spelt differently ("Marra" here, "Mara" there): two names a
  letter or two apart, one of them not the other's record.

A value is compared only with one told in a sentence about the same thing:
the two sentences share two words that carry meaning, or a name and one
more. A sentence of the source that tells the same value clears it, so an
identical retelling, and one in other words with the same facts, raises
nothing. Places are read as names (a spelling); a place told differently in
other words ("at the pier" there, "on the beach" here) needs the model.

No Qt, no project: two texts in, the differences out.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

NUMBER, DATE, SEASON, TIME, NAME = "number", "date", "season", "time of day", "name"

_UNITS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
          "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
          "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
          "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
          "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100, "thousand": 1000,
          "dozen": 12}
_NUM_WORD = "|".join(sorted((w for w in _UNITS if w != "one"), key=len, reverse=True))
# A number and what it counts: "four ships", "40 feet", "twelve armed men".
_NUMBER = re.compile(r"\b(\d{1,6}|" + _NUM_WORD + r")\s+([a-z]+)(?:\s+([a-z]+))?\b", re.I)
_YEAR = re.compile(r"\b(1[0-9]\d\d|20\d\d)\b")
_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august",
           "september", "october", "november", "december")
_MONTH = re.compile(r"\b(January|February|March|April|June|July|August|September|October|"
                    r"November|December)\b|(?:\b(?:in|of|on|early|late|mid|that|last|next)\s+)"
                    r"(May)\b|\b(May)\s+\d")
_WEEKDAY = re.compile(r"\b(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)s?\b")
_SEASON = re.compile(r"\b(spring|summer|autumn|winter)\b|\b(?:the|that|this|last|next|in)\s+"
                     r"(fall)\b", re.I)
# Times of day, in groups that agree with each other.
_TIMES = {"dawn": "early", "daybreak": "early", "sunrise": "early", "morning": "early",
          "noon": "middle", "midday": "middle", "afternoon": "middle",
          "dusk": "late", "sunset": "late", "evening": "late", "nightfall": "late",
          "night": "late", "midnight": "late", "twilight": "late"}
_TIME = re.compile(r"\b(" + "|".join(_TIMES) + r")\b", re.I)
_NAME = re.compile(r"\b[A-Z][a-z]+(?:['’][a-z]+)?\b")

_STOP = set("""a an the and or but of to in on at by for with from as is was were be been are
it its he she they him her his their them this that these those not no so than then into
about over had has have did does do would could should will just only very what when where
which who whom while all any each some never always there here out up down off again said
says say one two said like get got went came come back still even before after time day
year years days nobody somebody someone anyone everyone nothing something""".split())
_NOT_UNITS = set("""of and or the a an to in on at by for with from as is was were times
more less than about other others later ago after before earlier each apiece again""".split())

_STEM_END = ("ing", "ed", "es", "s")
_PLURALS = {"men", "women", "children", "people", "feet", "geese", "mice", "teeth", "sheep",
            "fish", "deer"}


@dataclass
class Difference:
    """A fact told one way here and another in the source."""
    start: int                 # in the adaptation's text
    end: int
    quote: str                 # the words here ("four ships")
    other: str                 # the words there ("three ships")
    other_start: int           # in the source's text
    what: str                  # NUMBER, DATE, SEASON, TIME or NAME


def _stem(word: str) -> str:
    w = word.lower().strip("'’")
    if w.endswith(("'s", "’s")):
        w = w[:-2]
    for end in _STEM_END:
        if len(w) > len(end) + 3 and w.endswith(end):
            return w[:-len(end)]
    return w


def sentences(text: str) -> List[Tuple[int, int]]:
    """(start, end) of each sentence (a line break ends one too)."""
    out, start = [], 0
    for m in re.finditer(r"[.!?…]+[\"”’)]*\s+|\n+", text or ""):
        if text[start:m.start()].strip():
            out.append((start, m.end()))
        start = m.end()
    if (text or "")[start:].strip():
        out.append((start, len(text)))
    return out


@dataclass
class _Sentence:
    start: int
    end: int
    words: Set[str]            # stems that carry meaning
    names: Set[str]            # capitalised words inside the sentence
    values: List[Tuple[str, str, int, int, object]]   # (what, value, start, end, unit)


def _value_words() -> Set[str]:
    return set(_UNITS) | set(_MONTHS) | set(_TIMES) | {
        "spring", "summer", "autumn", "winter", "fall", "monday", "tuesday", "wednesday",
        "thursday", "friday", "saturday", "sunday"}


_VALUE_WORDS = _value_words()


def _read(text: str, start: int, end: int) -> _Sentence:
    s = text[start:end]
    words, names = set(), set()
    for m in re.finditer(r"[A-Za-z][A-Za-z'’-]*", s):
        w = m.group(0)
        low = w.lower()
        if low in _STOP or low in _VALUE_WORDS or len(low) < 3:
            continue
        if w.isupper() and len(w) > 1:
            continue                                   # a speaker's label, an acronym
        words.add(_stem(w))
        if w[0].isupper() and m.start() > 0 and s[:m.start()].strip():
            names.add(w.lower().rstrip("'’s") if w.endswith(("'s", "’s")) else w.lower())
    values: List[Tuple[str, str, int, int, object]] = []
    for m in _NUMBER.finditer(s):
        # What it counts: the next word, or the one after ("four armed men").
        units = frozenset(_stem(w) for w in (m.group(2), m.group(3) or "")
                          if w and len(w) >= 3 and w.lower() not in _NOT_UNITS
                          and w.lower() not in _VALUE_WORDS and w.lower() not in _STOP)
        if not units:
            continue
        raw = m.group(1).lower()
        if raw.isdigit() and len(raw) == 4 and 1000 <= int(raw) <= 2099:
            continue                                   # a year
        value = str(int(raw)) if raw.isdigit() else str(_UNITS.get(raw, raw))
        second = (m.group(3) or "").lower()
        plural = second.endswith("s") or second in _PLURALS
        end = m.end(3) if second and plural and _stem(second) in units else m.end(2)
        values.append((NUMBER, value, start + m.start(), start + end, units))
    for m in _YEAR.finditer(s):
        values.append((DATE, m.group(1), start + m.start(), start + m.end(), "year"))
    for m in _MONTH.finditer(s):
        g = next(x for x in m.groups() if x)
        at = m.start() + m.group(0).find(g)
        values.append((DATE, g.lower(), start + at, start + at + len(g), "month"))
    for m in _WEEKDAY.finditer(s):
        values.append((DATE, m.group(1).lower(), start + m.start(1), start + m.end(1),
                       "weekday"))
    for m in _SEASON.finditer(s):
        g = m.group(1) or m.group(2)
        at = m.start(1) if m.group(1) else m.start(2)
        value = "autumn" if g.lower() == "fall" else g.lower()
        values.append((SEASON, value, start + at, start + at + len(g), "season"))
    for m in _TIME.finditer(s):
        values.append((TIME, _TIMES[m.group(1).lower()], start + m.start(), start + m.end(),
                       "time"))
    return _Sentence(start, end, words, names, values)


def _same_unit(a: object, b: object) -> bool:
    if isinstance(a, frozenset) and isinstance(b, frozenset):
        return bool(a & b)
    return a == b


def _about_the_same(a: _Sentence, b: _Sentence) -> int:
    """How strongly two sentences are about the same thing (0: not)."""
    shared = a.words & b.words
    named = a.names & b.names
    if len(shared) >= 2 or (named and len(shared) >= 1 and shared - named):
        return len(shared) + len(named)
    return 0


def _edits(a: str, b: str) -> int:
    """Levenshtein distance (short words only)."""
    if abs(len(a) - len(b)) > 2:
        return 3
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _names_in(text: str) -> Dict[str, Tuple[List[Tuple[int, int]], bool]]:
    """Capitalised words: {word: (where, seen inside a sentence)}."""
    out: Dict[str, Tuple[List[Tuple[int, int]], bool]] = {}
    for s, e in sentences(text):
        chunk = text[s:e]
        lead = len(chunk) - len(chunk.lstrip(" \"“'‘([-—"))
        for m in _NAME.finditer(chunk):
            w = m.group(0)
            if w.endswith(("'s", "’s")):
                w = w[:-2]
            if len(w) < 4 or w.lower() in _STOP or w.lower() in _VALUE_WORDS:
                continue
            spots, inside = out.get(w, ([], False))
            spots.append((s + m.start(), s + m.start() + len(w)))
            out[w] = (spots, inside or m.start() > lead)
    return out


def _spellings(here: str, there: str, known: Sequence[str]) -> List[Difference]:
    known_set = {k.lower() for name in known for k in name.split() if len(k) >= 4}
    mine, theirs = _names_in(here), _names_in(there)
    out = []
    for name, (spots, inside) in mine.items():
        if name in theirs:
            continue
        low = name.lower()
        if not inside and low not in known_set and re.search(
                r"(?<![A-Za-z])" + re.escape(name[0].lower() + name[1:]) + r"(?![A-Za-z])",
                here + " " + there):
            continue                                     # an ordinary word opening a sentence
        best = None
        for other, (where, o_inside) in theirs.items():
            o = other.lower()
            if o[0] != low[0] or o == low:
                continue
            limit = 1 if min(len(o), len(low)) <= 5 else 2
            if _edits(low, o) > limit:
                continue
            if low in known_set and o in known_set:
                continue                                 # two names on record
            if low.rstrip("s") == o.rstrip("s"):
                continue                                 # a plural
            if not (inside or o_inside or o in known_set):
                continue                                 # neither reads as a name
            best = (other, where[0])
            break
        if best:
            s, e = spots[0]
            out.append(Difference(s, e, name, best[0], best[1][0], NAME))
    return out


def find(here: str, there: str, known: Sequence[str] = ()) -> List[Difference]:
    """The facts ``here`` (the adaptation) tells differently from ``there``
    (its source), each once, in the order they come here. ``known``: the
    project's names (characters, places), so two names on record are never
    read as one spelt two ways."""
    if not (here or "").strip() or not (there or "").strip():
        return []
    mine = [_read(here, s, e) for s, e in sentences(here)]
    theirs = [_read(there, s, e) for s, e in sentences(there)]
    out: List[Difference] = []
    seen: Set[Tuple[str, str, str]] = set()  # (what, unit, value)
    for a in mine:
        for what, value, vs, ve, unit in a.values:
            same_unit = [(b, v) for b in theirs for v in b.values
                         if v[0] == what and _same_unit(v[4], unit)]
            if not same_unit:
                continue
            related = [(b, v, _about_the_same(a, b)) for b, v in same_unit]
            related = [r for r in related if r[2]]
            if not related:
                continue
            if any(v[1] == value for _b, v, _n in related):
                continue                                 # told the same there
            if what != NUMBER and any(v[1] == value for _b, v in same_unit):
                continue                                 # the same date told elsewhere
            b, v, _n = max(related, key=lambda r: r[2])
            key = (what, str(sorted(unit)) if isinstance(unit, frozenset) else unit, value)
            if key in seen:
                continue
            seen.add(key)
            q_end = ve
            out.append(Difference(vs, q_end, here[vs:q_end], there[v[2]:v[3]], v[2], what))
    out += _spellings(here, there, known)
    out.sort(key=lambda d: d.start)
    return out


def describe(d: Difference) -> str:
    """"a number": the kind of fact, for the note."""
    return {NUMBER: "a number", DATE: "a date", SEASON: "the season", TIME: "the time of day",
            NAME: "a name's spelling"}.get(d.what, "a fact")


# How the check scored on the benchmark's cross-format cases
# (``benchmark/story/cross_cases.json``, ``scripts/measure_misses.py``):
# flags right, flags made, planted differences of the kinds it reads, of
# those found, and flags on the retellings with nothing changed.
# First run, 28 Nov 2026: every flag right; the one missed is a day of the
# week told in a sentence that shares only one word with the source's.
SCORES = {"right": 8, "flags": 8, "readable": 9, "found": 8, "control_flags": 0}


def known_names(project) -> List[str]:
    """The project's characters' and world's names (for ``find``)."""
    names: List[str] = []
    for c in getattr(project, "characters", None) or []:
        names.append(getattr(c, "name", "") or "")
    try:
        from src.ai.canon_index import collect_world_entities
        names += [e.name for e in collect_world_entities(getattr(project, "worldbuilding", None))]
    except Exception:
        pass
    return [n for n in names if n]


def iter_values(text: str) -> Iterable[Tuple[str, str]]:
    """(what, value) in ``text``: for tests and the benchmark's notes."""
    for s, e in sentences(text):
        for v in _read(text, s, e).values:
            yield v[0], v[1]
