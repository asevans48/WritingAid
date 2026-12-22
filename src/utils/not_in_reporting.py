"""What a text states that is not in the reporting (piece Z.4;
articles_and_papers.md, *Never made up*).

The rule phase Z is built round: a model never makes up a fact or a quote.
This module is the half of it that needs no model. It reads any text (a
draft, an abstract) and lists every **figure, date, name and quotation** in
it that is not in the **reporting**: the part's outline cards and the
part's own text as it stands (``reporting``). Z.5 runs it on a draft before
the writer takes it; Z.14 on an abstract.

* ``items(text)``: every figure, date, name and quotation, with its kind,
  words and place. Figures and dates by ``claim_checks``' own patterns;
  quotations by ``quote_finder``; a name is a run of capitalised words that
  is not a sentence's first word alone, a month or a day. **TK** (a
  journalist's "to come") and anything in square brackets is never an item.
  A figure, date or name inside a quotation belongs to the quotation.
* ``missing(text, reporting, known=())``: the items not in the reporting.
  A figure is compared by value ("40 percent", "40%", "forty per cent" are
  one; "$40 million" and "$40m" are one); a date by day, month and year as
  far as each is given; a name by its whole and by its last word (a card's
  "Ana Shaw" covers "Shaw" and "Ms Shaw"); **a quotation word for word**,
  ignoring only the kind of quote mark and the final comma or full stop. A
  quotation close to one in the reporting (most of its words, in order) is
  ``changed`` and carries the reporting's words; any other is ``new``.

The check is always shown (no setting turns it off) and it is not a
model's opinion. It never says a claim is true, only that it is not in the
reporting. It may list a thing the cards hold in other words; ``SCORES``
says how often.

No Qt, no model. Nothing here reads the sources file, People or the
Timeline: the reporting is what the writer put in the cards.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any, Iterable, List, Optional, Sequence, Set, Tuple

from src.utils import claim_checks as cc
from src.utils import quote_finder as qf

FIGURE, DATE, NAME, QUOTE = "figure", "date", "name", "quote"
NEW, CHANGED = "new", "changed"
HEADING = "Not in your reporting"
NOT_TRUE = ("Listed because it is not in your cards. The app does not say whether it is "
            "true, and it may list something your cards say in other words.")

#: Measured on benchmark/nonfiction/reporting.json (scripts/score_reporting.py),
#: twelve invented pieces with what was planted marked: the planted items found,
#: of those planted, and the items listed wrongly per 500 words of text. The
#: target (Z.4): nine in ten found, at most one listed wrongly per 500 words.
#: Scored 20 Dec 2026 (Z.4): 55 of 55 found, none listed wrongly in 1,098 words.
#: The twelve were written by the same hand that tuned the check, so the figure
#: is kind. Four pieces written afterwards ("held_out"), scored before any
#: change: 13 of 15 found, 2 listed wrongly in 322 words (3.1 per 500; one was
#: a quotation with a comma put in, which the rule lists as changed). After
#: the three mends they found: 16 of 16, none wrong.
SCORES = {"found": 55, "planted": 55, "wrong": 0, "words": 1098, "wrong_per_500": 0.0,
          "held_out_before": {"found": 13, "planted": 15, "wrong": 2, "words": 322}}


def meets() -> bool:
    return (SCORES["planted"] > 0 and SCORES["found"] >= 0.9 * SCORES["planted"]
            and SCORES["wrong_per_500"] <= 1.0)


@dataclass
class Item:
    kind: str                    # figure, date, name, quote
    words: str
    start: int
    end: int


@dataclass
class Missing:
    item: Item
    how: str = NEW               # new, or changed (a quotation close to the reporting's)
    theirs: str = ""             # the reporting's words, for a changed quotation


# ── The reporting ──────────────────────────────────────────────────────

def reporting(project: Any, chapter: Any, text: Optional[str] = None) -> str:
    """The text a draft may draw its facts from: the part's outline cards
    (titles and text as saved: a grey placeholder is never saved, so never
    here) and the part's own text as it stands (``text``, else the
    chapter's). Nothing from the sources file, People or the Timeline."""
    parts: List[str] = []
    planning = getattr(chapter, "planning", None)
    outline = getattr(planning, "outline", "") or "" if planning is not None else ""
    if outline.strip():
        parts.append(outline)
    for ev in (getattr(planning, "events", None) or []) if planning is not None else []:
        # Z.5: a card's text as well as its title (a plan held as events only,
        # with no outline written yet, kept only the titles before)
        for t in (getattr(ev, "text", "") or "", getattr(ev, "description", "") or ""):
            if t.strip() and t not in outline and t not in parts:
                parts.append(t)
    own = text if text is not None else (getattr(chapter, "content", "") or "")
    if own.strip():
        parts.append(own)
    return "\n\n".join(parts)


# ── Finding the items ──────────────────────────────────────────────────

_TK = re.compile(r"\bTK\b|\[[^\]\n]*\]")
_BEAT_MARK = re.compile(r"(?im)^\s*#{1,6}\s*\[[ xX]?\]\s*beat\s+\d+\s*[:\-—]?")
_NUMW = (r"(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|"
         r"thirty|forty|fifty|a\s+hundred|a\s+thousand)")
_RATIO = re.compile(r"\b" + _NUMW + r"\s+(?:in|out\s+of)\s+(?:every\s+)?" + _NUMW + r"\b", re.I)
_BARE = re.compile(r"(?<![\w.,$£€¥])\d[\d,]*(?:\.\d+)?(?![\w%])")
_MONTHS = {m: i for i, m in enumerate(
    ("january february march april may june july august september october november "
     "december").split(), 1)}
_MONTH_SHORT = {k[:3]: v for k, v in _MONTHS.items()}
_MONTH_SHORT["sept"] = 9
_DAYS = {"Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"}
_CAP = r"[A-Z][\w'’-]*"
_NAME_RUN = re.compile(_CAP + r"(?:\s+(?:of|de|van|von|del|da|the|and)\s+" + _CAP
                       + r"|\s+(?:[A-Z]\.\s+)?" + _CAP + r")*")
_TITLE = re.compile(r"^" + cc._TITLES + r"$")
_LEAD = {"The", "This", "That", "These", "Those", "It", "In", "On", "At", "By", "For", "But",
         "And", "When", "After", "Before", "A", "An", "If", "As", "Our", "Their", "His", "Her",
         "Its", "My", "We", "I", "He", "She", "They", "So", "Yet", "Or", "Nor", "Of", "To",
         "With", "From", "Under", "Over", "Since", "Until", "While", "Last", "Next", "Each",
         "Every", "Some", "Most", "Many", "All", "No", "Not", "One", "Two", "Three", "Why",
         "What", "Who", "How", "Where", "There", "Here", "Now", "Then", "Still", "Even",
         "Only", "Also", "Today", "Yesterday", "Tomorrow", "Beat", "Lede", "Kicker",
         "Background", "Nut", "Mr", "Mrs", "Ms", "Dr",
         # Z.5 (d), 21 Dec: words that open a sentence and were read as a name's
         # first word ("Neither Pell", "During Monday's")
         "Neither", "Either", "Both", "During", "Despite", "Although", "Though", "Because",
         "Unlike", "Like", "Among", "Against", "Without", "Within", "About", "Across",
         "Through", "Throughout", "Once", "Several", "Few", "Such", "According", "Asked",
         "Meanwhile", "However", "Instead", "Later", "Earlier", "Already", "Unless",
         "Whether", "Upon", "Between", "Behind", "Beyond", "Inside", "Outside", "Around",
         "Following", "Including", "Asking", "Speaking", "Should", "Would", "Could",
         "Did", "Does", "Do", "Is", "Was", "Are", "Were", "Has", "Have", "Had"}

#: Z.5 (d): "I'm", "I've", "It's", "We're": a contraction of a word that is
#: never a name's start is never a name.
_CONTRACTED = re.compile(r"^([A-Z][a-z]*)['’](?:m|ve|d|ll|re|s)$")


def _lead(word: str, at_start: bool = False, text: str = "") -> bool:
    """``word`` opens a sentence or a phrase and is not a name's first word:
    one of :data:`_LEAD`, a contraction of one ("I've"), or (Z.5 (d)) a word
    at a sentence's start that ``text`` also holds in small letters
    ("Neither Pell" where the text says "neither")."""
    w = word.rstrip(".,;:")
    if w in _LEAD:
        return True
    m = _CONTRACTED.match(w)
    if m and m.group(1) in _LEAD:
        return True
    if at_start and text and len(w) > 2 and w[0].isupper() and w[1:].islower():
        return re.search(r"(?<![\w'’])" + re.escape(w.lower()) + r"(?![\w'’])", text) is not None
    return False


def _day_or_month(word: str) -> bool:
    """"Monday", "Monday's", "March" (Z.5 (d): a possessive day too)."""
    w = re.sub(r"['’]s$", "", word.rstrip(".,;:"))
    return w in _DAYS or w.lower() in _MONTHS


def _blank(text: str, spans: Iterable[Tuple[int, int]]) -> str:
    out = list(text)
    for s, e in spans:
        for i in range(max(0, s), min(len(out), e)):
            if out[i] != "\n":
                out[i] = " "
    return "".join(out)


def _sentence_starts(text: str) -> Set[int]:
    starts = {s for s, _e in cc.sentences(text)}
    for m in re.finditer(r"(?m)^[\s>#*\-–—•]*", text):       # each line's first word too
        starts.add(m.end())
    for m in re.finditer(r"[“\"‘(]\s*", text):                # a quotation's first word
        starts.add(m.end())
    return starts


def _merge(found: List[Item]) -> List[Item]:
    """Overlapping matches as the first and longest of them."""
    found.sort(key=lambda i: (i.start, -(i.end - i.start)))
    out: List[Item] = []
    for it in found:
        if out and it.start < out[-1].end:
            continue
        out.append(it)
    return out


def _names(plain: str, taken: List[Tuple[int, int]], said: str = "") -> List[Item]:
    starts = _sentence_starts(said or plain)       # read with the quotations in, which end sentences
    low = plain                                    # Z.5 (d): a word also written in small letters
    out: List[Item] = []
    for m in _NAME_RUN.finditer(plain):
        toks = [(t.start() + m.start(), t.end() + m.start(), t.group(0))
                for t in re.finditer(r"\S+", m.group(0))]
        while toks and (_lead(toks[0][2], toks[0][0] in starts, low)
                        or _day_or_month(toks[0][2]) or toks[0][2].lower() in
                        ("of", "de", "van", "von", "del", "da", "the", "and")):
            toks = toks[1:]
        while toks and (_day_or_month(toks[-1][2])
                        or toks[-1][2].lower() in ("of", "de", "van", "von", "del", "da",
                                                   "the", "and")):
            toks = toks[:-1]
        if not toks:
            continue
        s, e = toks[0][0], toks[-1][1]
        if len(toks) == 1:
            w = toks[0][2]
            if s in starts or _TITLE.match(w) or len(w) < 2 or (w.isupper() and len(w) < 3):
                continue
        if all(_TITLE.match(t[2]) for t in toks):
            continue
        if any(a <= s < b or s <= a < e for a, b in taken):
            continue
        out.append(Item(NAME, plain[s:e], s, e))
    return out


def items(text: str) -> List[Item]:
    """Every figure, date, name and quotation in ``text``, in order."""
    text = text or ""
    if not text.strip():
        return []
    masked = _blank(text, [(m.start(), m.end()) for m in _TK.finditer(text)])
    quotes = [q for q in qf.find(masked) if q.words.strip()]
    out: List[Item] = [Item(QUOTE, q.words.strip(), q.start, q.end) for q in quotes]
    for m in cc.QUOTE_RE.finditer(masked):          # a short quotation the finder leaves out
        if not any(q.start <= m.start() < q.end for q in quotes) and m.group(1).strip():
            out.append(Item(QUOTE, m.group(1).strip(), m.start(), m.end()))
            quotes.append(SimpleNamespace(start=m.start(), end=m.end()))
    plain = _blank(masked, [(q.start, q.end) for q in quotes])
    not_fig = [(m.start(), m.end()) for m in cc._NOT_FIGURE.finditer(plain)]
    dates: List[Item] = []
    for rx in cc.DATE_RES:
        for m in rx.finditer(plain):
            dates.append(Item(DATE, m.group(0).strip(), m.start(), m.end()))
    dates = _merge(dates)
    taken = [(d.start, d.end) for d in dates]
    figs: List[Item] = []
    for rx in cc.FIGURE_RES:
        for m in rx.finditer(plain):
            s, e = m.start(), m.end()
            if any(a <= s < b for a, b in not_fig) or any(a <= s < b or s <= a < e
                                                         for a, b in taken):
                continue
            if _value(m.group(0)) is None:
                continue
            figs.append(Item(FIGURE, m.group(0).strip(), s, e))
    for m in _RATIO.finditer(plain):                # "one in five"
        if not any(a <= m.start() < b for a, b in taken):
            figs.append(Item(FIGURE, m.group(0), m.start(), m.end()))
    for m in _BARE.finditer(plain):                 # any other number is a figure too
        s, e = m.start(), m.end()
        if any(a <= s < b for a, b in not_fig) or any(a <= s < b or s <= a < e
                                                     for a, b in taken):
            continue
        if any(f.start <= s < f.end for f in figs):
            continue
        figs.append(Item(FIGURE, m.group(0).rstrip(","), s, e))
    figs = _merge(figs)
    taken += [(f.start, f.end) for f in figs]
    names = _names(plain, taken, masked)
    out += dates + figs + names
    out.sort(key=lambda i: i.start)
    return out


# ── Figures by value ───────────────────────────────────────────────────

_UNITS = {"thousand": 1e3, "k": 1e3, "million": 1e6, "m": 1e6, "billion": 1e9, "bn": 1e9,
          "trillion": 1e12}
_SMALL = {w: i for i, w in enumerate(
    ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
     "fifteen sixteen seventeen eighteen nineteen").split())}
_TENS_W = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
           "eighty": 80, "ninety": 90}
_BIG_W = {"hundred": 100, "thousand": 1e3, "million": 1e6, "billion": 1e9, "trillion": 1e12}


def _spelled(words: List[str]) -> Optional[float]:
    total, cur, any_ = 0.0, 0.0, False
    for w in words:
        w = w.lower()
        parts = w.split("-")
        if all(p in _SMALL or p in _TENS_W for p in parts):
            cur += sum(_SMALL.get(p, 0) + _TENS_W.get(p, 0) for p in parts)
            any_ = True
        elif w in ("a", "an") and not any_:
            cur = 1
        elif w.rstrip("s") in _BIG_W:
            mult = _BIG_W[w.rstrip("s")]
            cur = (cur or 1) * mult
            if mult >= 1000:
                total += cur
                cur = 0
            any_ = True
        elif any_:
            break
    return total + cur if any_ else None


def _value(words: str) -> Optional[Tuple[str, Any]]:
    """("pct" | "money" | "vote" | "n", value) for a figure's words."""
    t = (words or "").replace("−", "-")
    low = t.lower()
    vote = re.search(r"\b(\d{1,3})\s?(?:[–—-]|to)\s?(\d{1,3})\b", t)
    if vote and re.search(r"\b(?:vot|margin|won|lost|beat|defeat|pass|fail|approv|reject)", low):
        return "vote", (int(vote.group(1)), int(vote.group(2)))
    ratio = _RATIO.fullmatch(t.strip())
    if ratio:
        a, b = re.split(r"\s+(?:in|out\s+of)\s+(?:every\s+)?", t.strip().lower())
        va = _spelled(a.split()) if not a.isdigit() else float(a)
        vb = _spelled(b.split()) if not b.isdigit() else float(b)
        if va and vb:
            return "pct", round(100.0 * va / vb, 1)
    unit = "pct" if re.search(r"%|percent|per\s?cent", low) else (
        "money" if re.search(r"[$£€¥]|dollars|pounds|euros|yen", low) else "n")
    m = re.search(r"\d[\d,]*(?:\.\d+)?", t)
    if m:
        try:
            v = float(m.group(0).replace(",", ""))
        except ValueError:
            return None
        rest = low[m.end():].lstrip()
        sm = re.match(r"(thousand|million|billion|trillion|bn|m|k)\b", rest)
        if sm:
            v *= _UNITS[sm.group(1)]
        return unit, v
    v = _spelled(re.findall(r"[A-Za-z]+(?:-[A-Za-z]+)?", t))
    if v is None:
        return None
    return unit, v


def _figure_in(v: Tuple[str, Any], have: Sequence[Tuple[str, Any]]) -> bool:
    for unit, value in have:
        if v[0] == "vote" or unit == "vote":
            if v[0] == unit and v[1] == value:
                return True
            continue
        if value == v[1] and (unit == v[0] or "n" in (unit, v[0])):
            return True
    return False


# ── Dates by parts ─────────────────────────────────────────────────────

def _date_parts(words: str) -> Tuple[Optional[int], Optional[int], Optional[int]]:
    """(day, month, year), each None when not given."""
    t = words.lower()
    year = re.search(r"\b(1[6-9]\d\d|20\d\d)\b", t)
    y = int(year.group(1)) if year else None
    mo = None
    for w in re.findall(r"[a-z]+", t):
        if w in _MONTHS:
            mo = _MONTHS[w]
            break
        if w[:4] == "sept" or w[:3] in _MONTH_SHORT:
            mo = _MONTH_SHORT.get(w[:4], _MONTH_SHORT.get(w[:3]))
            break
    slash = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b", t)
    if slash:
        return int(slash.group(2)), int(slash.group(1)), int(slash.group(3)) % 100 + 2000 \
            if len(slash.group(3)) == 2 else int(slash.group(3))
    stripped = re.sub(r"\b(1[6-9]\d\d|20\d\d)\b", " ", t)
    day = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\b", stripped)
    d = int(day.group(1)) if day and 1 <= int(day.group(1)) <= 31 else None
    return d, mo, y


def _date_in(parts, have: Sequence[Tuple[Optional[int], ...]], years: Set[int]) -> bool:
    """A date of the text is in the reporting when a date there gives every
    part this one gives, the same (a year the reporting gives anywhere will
    do for a date there that has none)."""
    d, m, y = parts
    if d is None and m is None:
        return y is not None and y in years
    for hd, hm, hy in have:
        if d is not None and hd != d:
            continue
        if m is not None and hm != m:
            continue
        if y is not None and hy is not None and hy != y:
            continue
        if y is not None and hy is None and y not in years:
            continue
        return True
    return False


# ── Names ──────────────────────────────────────────────────────────────

def _word(w: str) -> str:
    """A word as names are compared: lower case, no possessive, no stops."""
    w = w.lower().strip("'’-.,;:")
    return re.sub(r"['’]s$", "", w)


def _titled(name: str) -> bool:
    """"Ms Shaw", "Commissioner Shaw": a title and one name."""
    words = name.split()
    return len(words) == 2 and bool(_TITLE.match(words[0]))


def _name_words(name: str) -> List[str]:
    return [_word(w) for w in name.split()
            if not _TITLE.match(w) and w.lower() not in ("of", "de", "van", "von", "del", "da",
                                                         "the", "and")]


# ── Quotations word for word ───────────────────────────────────────────

_STRAIGHT = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-"})


def _exact(words: str) -> str:
    t = " ".join((words or "").translate(_STRAIGHT).split())
    t = t.strip().strip('"').strip()
    return t.rstrip(",.").strip()


def _close(a: str, b: str) -> bool:
    """Most of ``a``'s words are in ``b``, in order (a quotation reworded)."""
    wa, wb = qf.normal(a).split(), qf.normal(b).split()
    if len(wa) < 3 or not wb:
        return False
    i = hits = 0
    for w in wa:
        try:
            j = wb.index(w, i)
        except ValueError:
            continue
        hits += 1
        i = j + 1
    return hits >= 0.6 * len(wa) or qf.worded_differently(a, b)


# ── What is not in the reporting ───────────────────────────────────────

def missing(text: str, report: str, known: Sequence[str] = ()) -> List[Missing]:
    """The items of ``text`` that are not in ``report``. ``known``: names the
    caller vouches for (none by default)."""
    report = _BEAT_MARK.sub(" ", report or "")       # a card's "## [ ] Beat 3:" is not a figure
    have = items(report)
    figs = [v for v in (_value(i.words) for i in have if i.kind == FIGURE) if v is not None]
    for m in re.finditer(r"\b\d[\d,]*(?:\.\d+)?\b", report):        # a bare number in a card
        try:
            figs.append(("n", float(m.group(0).replace(",", ""))))
        except ValueError:
            pass
    dates = [_date_parts(i.words) for i in have if i.kind == DATE]
    years = {int(y) for y in re.findall(r"\b(1[6-9]\d\d|20\d\d)\b", report)}
    report_words = {_word(w) for w in re.findall(r"[\w'’.-]+", report)}
    report_low = " ".join(report.lower().split())
    known_words = {w for k in known or () for w in _name_words(k)}
    quotes = [i.words for i in have if i.kind == QUOTE]
    flat = _exact(report)
    out: List[Missing] = []
    for it in items(text):
        if it.kind == FIGURE:
            v = _value(it.words)
            if v is None or _figure_in(v, figs):
                continue
            if it.words.lower() in report_low:
                continue
            out.append(Missing(it))
        elif it.kind == DATE:
            if _date_in(_date_parts(it.words), dates, years) or it.words.lower() in report_low:
                continue
            out.append(Missing(it))
        elif it.kind == NAME:
            words = _name_words(it.words)
            if not words or " ".join(it.words.lower().split()) in report_low:
                continue
            if all(w in known_words for w in words):
                continue
            plain_words = [w for w in words if w]
            if len(plain_words) == 1 or _titled(it.words):
                if plain_words[-1] in report_words:    # "Shaw", "Ms Shaw": the card's Ana Shaw
                    continue
            elif all(w in report_words for w in plain_words):
                continue                               # "Lisa Brandt" is not the card's Tomas
            out.append(Missing(it))
        else:
            mine = _exact(it.words)
            if mine and mine in flat:
                continue
            near = next((q for q in quotes if _close(it.words, q)), "")
            if not near:
                near = _near_in(it.words, report)
            out.append(Missing(it, CHANGED if near else NEW, near))
    return out


def _near_in(words: str, report: str) -> str:
    """A sentence of the reporting the quotation is close to ("")."""
    for s, e in cc.sentences(report):
        sent = report[s:e]
        if _close(words, sent):
            return sent.strip()
    return ""


def describe(m: Missing) -> str:
    """One line for the list: "A figure: “$4.5 million”", "A quotation, changed: …"."""
    what = {FIGURE: "A figure", DATE: "A date", NAME: "A name", QUOTE: "A quotation"}[m.item.kind]
    if m.item.kind == QUOTE and m.how == CHANGED:
        return f"{what}, changed: “{m.item.words}”. Your cards: “{m.theirs}”"
    return f"{what}: “{m.item.words}”"
