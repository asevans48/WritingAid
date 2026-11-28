"""The telling against the timeline (piece F.9, no model).

In a true story the Timeline holds what happened, each event with its date
(Story ▸ Plot ▸ Timeline). This module finds the sentences of a chapter
that tell an event differently:

* **a different date**: a sentence names a timeline event ("the dam
  failed") and gives it a date the timeline does not ("in 1963", when the
  timeline has 4 March 1962). A year agrees with a full date in that year
  ("in 1962"), a decade with a year in it ("in the 1960s").
* **the wrong order**: a sentence names two dated events and puts them in
  the order the timeline does not ("Two weeks after the audit came out,
  the council voted" when the vote came first).

What it leaves alone, on purpose: a date that says when something else
happened ("built in 1931", "since 1950", "before 1960": a date after
since, after, before, until, by or from is about another moment), a
sentence that names no event, an event with no date or a date the
sentence cannot be compared with ("in March" with no year, an event dated
by year only against "in May 1962"). A retelling may tell events in any
order across chapters; only a sentence that *states* an order is read.

An event is named when the sentence holds most of its title's words
(all of them for a title of one or two words; "The dam fails" is named by
"the dam failed", "the failure of the dam").

No Qt, no project: ``people_timeline`` gives the events and the Critique's
continuity check (``readiness_checks/story.py``) adds what is found.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

KIND = "timeline"

# Measured on benchmark/nonfiction/timeline.json (scripts/score_timeline.py,
# 28 Nov 2026): flags right of flags made, and the clean passages' rate per
# 1,000 words. Four in five and at most 3 per 1,000 is the target (decision
# 3); while it meets it, the check runs with the Critique's continuity check
# for every true story with dated events (``meets``).
# First run (before the two rules for another moment's date: a date after
# another verb, "built in 1931", and an event named as a point of reference,
# "three days after the dam failed, on March 7"): 9 of 12, 12.0 per 1,000.
# The eight "held-" passages were written after the rules: 3 of 3 right.
SCORES = {"right": 12, "flags": 12, "clean_per_1000": 0.0}


def meets() -> bool:
    return SCORES["right"] >= 0.8 * SCORES["flags"] and SCORES["clean_per_1000"] <= 3.0


# ── Dates ──────────────────────────────────────────────────────────────

MONTHS = {"january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
          "july": 7, "august": 8, "september": 9, "october": 10, "november": 11,
          "december": 12, "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7,
          "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12}
MONTH_NAMES = ("", "January", "February", "March", "April", "May", "June", "July",
               "August", "September", "October", "November", "December")
_MONTH = (r"(?:January|February|March|April|May|June|July|August|September|October|"
          r"November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept|Sep|Oct|Nov|Dec)")
_YEAR = r"(1[0-9]\d\d|20\d\d)"


@dataclass(frozen=True)
class When:
    """A date as precise as it was given: a year, a month of a year, a day;
    or a decade ("the 1960s": ``decade=1960``). A day and month with no
    year ("March 4") has ``year=None``."""
    year: Optional[int] = None
    month: Optional[int] = None
    day: Optional[int] = None
    decade: Optional[int] = None

    def label(self) -> str:
        if self.decade is not None and self.year is None:
            return f"the {self.decade}s"
        parts = []
        if self.day:
            parts.append(str(self.day))
        if self.month:
            parts.append(MONTH_NAMES[self.month])
        if self.year is not None:
            parts.append(str(self.year))
        return " ".join(parts)

    def sort_key(self) -> Tuple[int, int, int]:
        y = self.year if self.year is not None else (self.decade if self.decade is not None
                                                    else 99999)
        return (y, self.month or 0, self.day or 0)


def _when(y=None, m=None, d=None) -> Optional[When]:
    try:
        y = int(y) if y else None
        m = int(m) if m else None
        d = int(d) if d else None
    except (TypeError, ValueError):
        return None
    if m is not None and not 1 <= m <= 12:
        return None
    if d is not None and not 1 <= d <= 31:
        return None
    if d is not None and m is None:
        return None
    return When(y, m, d)


def _month(name: str) -> int:
    return MONTHS.get(name.lower().rstrip("."), 0)


def parse_date(text: str) -> Optional[When]:
    """The date the writer typed for an event: "1962-03-04", "1962-03",
    "1962", "4 March 1962", "March 4, 1962", "March 1962", "3/4/1962"
    (month first), "the 1960s"; "c." or "about" in front is allowed. None
    when it cannot be read (the event is then shown under "No date yet")."""
    t = " ".join((text or "").split()).strip().rstrip(".")
    t = re.sub(r"^(?:c\.|ca\.|circa|about|around)\s*", "", t, flags=re.I)
    if not t:
        return None
    m = re.fullmatch(r"(\d{4})(?:-(\d{1,2})(?:-(\d{1,2}))?)?", t)
    if m:
        return _when(*m.groups())
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", t)
    if m:
        return _when(m.group(3), m.group(1), m.group(2))
    m = re.fullmatch(r"(?:the\s+)?(\d{3})0s", t, flags=re.I)
    if m:
        return When(decade=int(m.group(1)) * 10)
    m = re.fullmatch(_MONTH + r"\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})", t, flags=re.I)
    if m:
        name = re.match(_MONTH, t, flags=re.I).group(0)
        return _when(m.group(2), _month(name), m.group(1))
    m = re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?(" + _MONTH[3:-1] + r")\.?,?\s+(\d{4})",
                     t, flags=re.I)
    if m:
        return _when(m.group(3), _month(m.group(2)), m.group(1))
    m = re.fullmatch("(" + _MONTH[3:-1] + r")\.?,?\s+(?:of\s+)?(\d{4})", t, flags=re.I)
    if m:
        return _when(m.group(2), _month(m.group(1)))
    return None


def agrees(event: When, told: When) -> bool:
    """``told`` (from the text) can be the same moment as ``event``."""
    if told.decade is not None and told.year is None:
        y = event.year if event.year is not None else event.decade
        return y is None or told.decade <= y < told.decade + 10
    if told.year is not None:
        if event.year is not None and event.year != told.year:
            return False
        if event.year is None and event.decade is not None and not (
                event.decade <= told.year < event.decade + 10):
            return False
    if told.month and event.month and told.month != event.month:
        return False
    if told.day and event.day and told.month == event.month and told.day != event.day:
        return False
    return True


def comparable(a: When, b: When) -> Optional[int]:
    """-1 when ``a`` is before ``b``, 1 when after, None when the dates
    cannot say (the same, or not precise enough)."""
    ya = a.year if a.year is not None else None
    yb = b.year if b.year is not None else None
    if ya is None or yb is None:
        return None
    if ya != yb:
        return -1 if ya < yb else 1
    if not a.month or not b.month:
        return None
    if a.month != b.month:
        return -1 if a.month < b.month else 1
    if not a.day or not b.day or a.day == b.day:
        return None
    return -1 if a.day < b.day else 1


# Dates in running text that say when something happened. A date after
# these words says when something *else* happened (or bounds it), so it is
# not read as the event's own date.
_RELATIVE = re.compile(r"\b(?:since|after|before|until|till|by|from|following|prior\s+to|"
                       r"between|than|through|to|and)\s+(?:the\s+)?(?:(?:early|late|mid)-?\s*)?$",
                       re.I)
_TEXT_DATES = (
    ("mdy", re.compile(r"\b(" + _MONTH[3:-1] + r")\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b"
                       r"(?:,?\s+" + _YEAR + r"\b)?")),
    ("dmy", re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?(" + _MONTH[3:-1] + r")\b\.?"
                       r"(?:,?\s+" + _YEAR + r"\b)?")),
    ("my", re.compile(r"\b(" + _MONTH[3:-1] + r")\.?,?\s+(?:of\s+)?" + _YEAR + r"\b")),
    ("iso", re.compile(r"\b(\d{4})-(\d{2})(?:-(\d{2}))?\b")),
    ("num", re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")),
    ("decade", re.compile(r"\bthe\s+(?:(?:early|late|mid)-?\s*)?(\d{3})0s\b", re.I)),
    ("year", re.compile(r"\b(?:in|on|during|of|early|late|mid-?|spring|summer|autumn|fall|"
                        r"winter)\s+(?:of\s+)?" + _YEAR + r"\b(?![-–/]\d|,\d|\s*%)", re.I)),
    ("adj", re.compile(r"\b[Tt]he\s+" + _YEAR + r"\s+(?=[a-z]+\b)(?![a-z]+s\b)")),
)


@dataclass
class Told:
    start: int
    end: int
    when: When
    text: str


def dates_in(sentence: str) -> List[Told]:
    """The dates in a sentence that say when something happened (relative
    ones left out), longest first where two overlap."""
    found: List[Told] = []
    for form, rx in _TEXT_DATES:
        for m in rx.finditer(sentence):
            g = m.groups()
            if form == "mdy":
                w = _when(g[2], _month(g[0]), g[1])
            elif form == "dmy":
                w = _when(g[2], _month(g[1]), g[0])
            elif form == "my":
                w = _when(g[1], _month(g[0]))
            elif form == "iso":
                w = _when(*g)
            elif form == "num":
                w = _when(g[2], g[0], g[1])
            elif form == "decade":
                w = When(decade=int(g[0]) * 10)
            else:
                w = _when(g[0])
            if w is None:
                continue
            s, e = m.span()
            if form == "year":
                inner = m.group(0)
                s = m.start() + inner.lower().rfind(g[0])
                e = s + 4
            elif form == "adj":
                s = m.start(1)
                e = m.end(1)
            if _RELATIVE.search(sentence[:m.start()]):
                continue
            found.append(Told(s, e, w, sentence[s:e]))
    found.sort(key=lambda t: (-(t.end - t.start), t.start))
    kept: List[Told] = []
    for t in found:
        if not any(k.start < t.end and t.start < k.end for k in kept):
            kept.append(t)
    return sorted(kept, key=lambda t: t.start)


# ── Events named in a sentence ─────────────────────────────────────────

_STOP = {"the", "a", "an", "of", "to", "in", "on", "at", "for", "and", "or", "by", "with",
         "from", "its", "his", "her", "their", "is", "are", "was", "were", "be", "as",
         "into", "over", "out", "up", "who", "what", "that", "this", "it", "s"}
_WORD = re.compile(r"[A-Za-z][A-Za-z'’-]*")


# Past tenses that do not share their verb's first letters ("the audit came
# out" names "The audit comes out").
_IRREGULAR = {"came": "come", "went": "go", "gone": "go", "fell": "fall", "fallen": "fall",
              "rose": "rise", "risen": "rise", "broke": "break", "broken": "break",
              "began": "begin", "begun": "begin", "won": "win", "lost": "lose",
              "held": "hold", "met": "meet", "took": "take", "taken": "take",
              "gave": "give", "given": "give", "left": "leave", "found": "find",
              "ran": "run", "shot": "shoot", "sold": "sell", "told": "tell",
              "struck": "strike", "wrote": "write", "written": "write", "burnt": "burn",
              "fought": "fight", "caught": "catch", "brought": "bring", "bought": "buy",
              "thought": "think", "sought": "seek", "built": "build", "sank": "sink",
              "sunk": "sink", "froze": "freeze", "frozen": "freeze", "flew": "fly",
              "shut": "shut", "quit": "quit", "drove": "drive", "driven": "drive",
              "chose": "choose", "chosen": "choose", "spoke": "speak", "spoken": "speak",
              "stood": "stand", "led": "lead", "paid": "pay", "said": "say", "died": "die"}


def _stem(word: str) -> str:
    w = word.lower().replace("’", "'")
    if w.endswith("'s"):
        w = w[:-2]
    w = _IRREGULAR.get(w, w)
    for suf in ("ing", "ed", "es", "s", "e"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[:-len(suf)]
    return w


def _same(a: str, b: str) -> bool:
    return len(a) >= 3 and len(b) >= 3 and (a.startswith(b) or b.startswith(a))


def title_keys(title: str) -> List[str]:
    keys = []
    for w in _WORD.findall(title or ""):
        if w.lower() in _STOP or len(w) < 3:
            continue
        s = _stem(w)
        if s not in keys:
            keys.append(s)
    return keys


@dataclass
class Event:
    """A dated timeline event, as the check reads it."""
    id: str
    title: str
    when: When
    keys: List[str] = field(default_factory=list)

    def __post_init__(self):
        if not self.keys:
            self.keys = title_keys(self.title)


def _need(n: int) -> int:
    return n if n <= 2 else math.ceil(2 * n / 3)


def mention(words: Sequence[Tuple[int, int, str]], event: Event) -> Optional[Tuple[int, int]]:
    """Where in the sentence the event is named (first to last of its title's
    words found), or None."""
    if not event.keys:
        return None
    spans = []
    for k in event.keys:
        hit = next(((s, e) for s, e, st in words if _same(st, k)), None)
        if hit is not None:
            spans.append(hit)
    if len(spans) < _need(len(event.keys)):
        return None
    return min(s for s, _ in spans), max(e for _, e in spans)


# ── The check ──────────────────────────────────────────────────────────

@dataclass
class Contradiction:
    start: int
    end: int
    what: str                 # "date" or "order"
    event_id: str
    quote: str
    message: str
    other_id: str = ""


# A stated order between two named events. ``A <word> B``: "later" means A
# came first; "earlier" means B came first.
_A_FIRST = re.compile(r"\b(?:before|prior\s+to|until|ahead\s+of|then|later|followed\s+by|"
                      r"went\s+on\s+to)\b", re.I)
_B_FIRST = re.compile(r"\b(?:after|following|since|earlier|preceded\s+by|in\s+the\s+wake\s+of|"
                      r"once)\b", re.I)
# At the start of the sentence, before both: "After A, B" (A first), "Before A, B" (B first).
_LEAD_A_FIRST = re.compile(r"^\W*(?:[\w'’-]+\s+){0,4}?(?:after|following|since|once|"
                           r"in\s+the\s+wake\s+of)\b", re.I)
_LEAD_B_FIRST = re.compile(r"^\W*(?:[\w'’-]+\s+){0,4}?(?:before|until|prior\s+to|ahead\s+of)\b",
                           re.I)
_HAS_SIGNAL = re.compile(r"\d|\b(?:before|after|following|since|until|prior|earlier|later|"
                         r"then|preceded|followed|once|ahead|wake|" + _MONTH[3:-1] + r")\b", re.I)


def _sentences(text: str) -> List[Tuple[int, int]]:
    from src.utils.claim_checks import sentences
    out, pos = [], 0
    for para in text.split("\n"):
        for s, e in sentences(para):
            out.append((pos + s, pos + e))
        pos += len(para) + 1
    return out


def _index(events: Sequence[Event]) -> Dict[str, List[Event]]:
    idx: Dict[str, List[Event]] = {}
    for ev in events:
        for k in ev.keys:
            idx.setdefault(k[:3], []).append(ev)
    return idx


def find(text: str, events: Iterable[Event]) -> List[Contradiction]:
    """Every sentence of ``text`` that tells a dated event differently from
    the timeline, in order (one flag per sentence)."""
    events = [e for e in events if e.when is not None and e.keys]
    if not text or not events:
        return []
    idx = _index(events)
    out: List[Contradiction] = []
    for s0, e0 in _sentences(text):
        sentence = text[s0:e0]
        if not _HAS_SIGNAL.search(sentence):
            continue
        words = [(m.start(), m.end(), _stem(m.group(0))) for m in _WORD.finditer(sentence)]
        candidates: List[Event] = []
        for _s, _e, st in words:
            for ev in idx.get(st[:3], ()):
                if ev not in candidates:
                    candidates.append(ev)
        named = []
        for ev in candidates:
            span = mention(words, ev)
            if span is not None:
                named.append((span, ev))
        if not named:
            continue
        found = _order(sentence, named) or _date(sentence, named, words)
        if found is not None:
            found.start += s0
            found.end += s0
            out.append(found)
    return out


_REFERENCE = re.compile(r"\b(?:after|before|since|until|following|once)\s+(?:[\w'’-]+\s+){0,2}$",
                        re.I)
_PAST = re.compile(r"([A-Za-z]+)\s+(?:in|on|during)\s+(?:the\s+)?(?:(?:early|late|mid)-?\s*)?$")


def _reference(sentence: str, span: Tuple[int, int], words) -> bool:
    """The event is named as a point of reference ("three days after the dam
    failed, on March 7 …"): the sentence's date is about something else."""
    last = [s for s, e, _st in words if span[0] <= s < span[1]]
    at = max(last) if last else span[0]
    return bool(_REFERENCE.search(sentence[:at]))


def _other_action(sentence: str, t: "Told", ev: Event) -> bool:
    """The date follows a verb that is not the event's ("built in 1931" for
    "The dam fails"): it says when something else was done."""
    m = _PAST.search(sentence[:t.start])
    if not m:
        return False
    w = m.group(1).lower()
    if not (w.endswith("ed") or w in _IRREGULAR):
        return False
    return not any(_same(_stem(w), k) for k in ev.keys)


def _date(sentence: str, named, words=()) -> Optional[Contradiction]:
    told = dates_in(sentence)
    if not told:
        return None
    refs = {ev.id for span, ev in named if _reference(sentence, span, words)}
    # Each date goes with the nearest named event.
    by_event: Dict[str, List[Told]] = {}
    for t in told:
        def dist(item):
            (s, e), _ev = item
            return 0 if s <= t.start < e else min(abs(t.start - e), abs(s - t.end))
        span, ev = min(named, key=dist)
        if dist((span, ev)) > 60 or ev.id in refs or _other_action(sentence, t, ev):
            continue
        by_event.setdefault(ev.id, []).append(t)
    for span, ev in named:
        dates = by_event.get(ev.id, [])
        if not dates or any(agrees(ev.when, t.when) for t in dates):
            continue
        if any(agrees(other.when, t.when) for t in dates for _sp, other in named
               if other.id != ev.id):
            continue
        t = dates[0]
        s, e = min(span[0], t.start), max(span[1], t.end)
        return Contradiction(s, e, "date", ev.id, sentence[s:e],
                             f"The timeline has “{ev.title}” on {ev.when.label()}; "
                             f"this says {t.text}. Which is right?")
    return None


def _order(sentence: str, named) -> Optional[Contradiction]:
    if len(named) < 2:
        return None
    named = sorted(named, key=lambda x: x[0][0])
    for i in range(len(named)):
        for j in range(i + 1, len(named)):
            (sa, ea), a = named[i]
            (sb, eb), b = named[j]
            if a.id == b.id or ea > sb:
                continue
            actual = comparable(a.when, b.when)
            if actual is None:
                continue
            between = sentence[ea:sb]
            claim = None
            ma, mb = _A_FIRST.search(between), _B_FIRST.search(between)
            if ma and not mb:
                claim = -1
            elif mb and not ma:
                claim = 1
            elif not ma and not mb:
                lead = sentence[:sa]
                if _LEAD_A_FIRST.search(lead + " "):
                    claim = -1
                elif _LEAD_B_FIRST.search(lead + " "):
                    claim = 1
            if claim is None or claim == actual:
                continue
            first, second = (a, b) if actual < 0 else (b, a)
            return Contradiction(sa, eb, "order", a.id, sentence[sa:eb],
                                 f"This puts “{a.title}” {'before' if claim < 0 else 'after'} "
                                 f"“{b.title}”; the timeline has “{first.title}” "
                                 f"({first.when.label()}) before “{second.title}” "
                                 f"({second.when.label()}). Which is right?", other_id=b.id)
    return None
