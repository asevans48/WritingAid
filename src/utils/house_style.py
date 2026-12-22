"""House style: the everyday rules of AP or Chicago (piece Z.10;
articles_and_papers.md, *Journalism*).

A newsroom's house style is mostly mechanical: how a number, a date, a
title and a list are written. This is **the basics, not the stylebook**,
and says so on screen. Each rule is a pattern with a message and a fix; a
finding is a style flag of the kind ``"house_style"`` ("House style"), with
the fix as its suggestion, applied only when the writer takes it.

* :data:`STYLES`: ``"ap"`` and ``"chicago"``, each a tuple of :class:`Rule`.
* :func:`find`: a paragraph's findings for a style. **Never inside a
  quotation:** people speak as they speak (``quote_finder`` and any pair of
  quotation marks are blanked first).
* :func:`chosen` / :func:`choose`: the project's style, ``"house_style"`` in
  ``<project>.kind.json`` (``runtime``), written only when the writer
  chooses one; None takes the key away.
* :func:`offered`: every kind but a Novel.
* :func:`split` / :func:`issues`: the editor's call (``editor_flags``), as
  ``claim_flags`` does: the kind runs only when ticked, offered and a style
  is chosen, so with none chosen nothing is computed and nothing changes.

Rules left out, because a pattern cannot see them: the names of books and
films (AP: in quote marks; Chicago: in italics), and a title used alone.
Each rule was scored on the invented articles in ``benchmark/nonfiction/``
(:func:`score`); a rule that flags wrongly more than once in 1,000 words is
dropped (none was; see brief 308's Outcome).

No Qt, no model.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterable, List, Optional, Set, Tuple

KIND = "house_style"
LABEL = "House style"
KEY = "house_style"
NAMES = {"ap": "AP", "chicago": "Chicago"}
TIP = ("The everyday rules of the style: numbers, dates, titles, lists. Not the whole "
       "stylebook.")

_SMALL = ("zero one two three four five six seven eight nine ten eleven twelve thirteen "
          "fourteen fifteen sixteen seventeen eighteen nineteen").split()
_TENS = {2: "twenty", 3: "thirty", 4: "forty", 5: "fifty", 6: "sixty", 7: "seventy",
         8: "eighty", 9: "ninety"}
_WORD_VALUE = {w: i for i, w in enumerate(_SMALL)}
_WORD_VALUE.update({w: k * 10 for k, w in _TENS.items()})

MONTHS = ("January February March April May June July August September October November "
          "December").split()
_AP_SHORT = {"January": "Jan.", "February": "Feb.", "August": "Aug.", "September": "Sept.",
             "October": "Oct.", "November": "Nov.", "December": "Dec."}
_AP_LONG = {v[:-1]: k for k, v in _AP_SHORT.items()}
_ANY_SHORT = {"Jan": "January", "Feb": "February", "Mar": "March", "Apr": "April",
              "Aug": "August", "Sep": "September", "Sept": "September", "Oct": "October",
              "Nov": "November", "Dec": "December", "Jun": "June", "Jul": "July"}
_MONTH_RX = "|".join(MONTHS)

#: A figure before one of these is a measure, an age, a time or money: a
#: figure in both styles' everyday rules.
_UNITS = set("""percent per cent million billion trillion thousand years year months month
weeks week days day hours hour minutes minute seconds second feet foot inches inch miles mile
meters metres meter metre km kilometers kilometres pounds pound kilograms kilogram kg lb lbs
degrees degree points point votes vote cents cent dollars dollar euros euro a.m. p.m. am pm
mph gallons gallon acres acre tons ton liters litres percentages times milligrams milligram
micrograms microgram grams gram millilitres milliliters parts ppm decibels""".split())

_STATES = {"Ala.": "Alabama", "Ariz.": "Arizona", "Ark.": "Arkansas", "Calif.": "California",
           "Colo.": "Colorado", "Conn.": "Connecticut", "Fla.": "Florida", "Ga.": "Georgia",
           "Ill.": "Illinois", "Kan.": "Kansas", "Ky.": "Kentucky", "Md.": "Maryland",
           "Mass.": "Massachusetts", "Mich.": "Michigan", "Minn.": "Minnesota",
           "Mont.": "Montana", "Neb.": "Nebraska", "Nev.": "Nevada", "N.H.": "New Hampshire",
           "N.J.": "New Jersey", "N.M.": "New Mexico", "N.Y.": "New York",
           "N.C.": "North Carolina", "N.D.": "North Dakota", "Okla.": "Oklahoma",
           "Ore.": "Oregon", "R.I.": "Rhode Island", "S.C.": "South Carolina",
           "S.D.": "South Dakota", "Tenn.": "Tennessee", "Vt.": "Vermont", "Va.": "Virginia",
           "W.Va.": "West Virginia", "Wis.": "Wisconsin", "Wyo.": "Wyoming"}

_FORMAL_TITLES = ("mayor senator governor president councillor councilor commissioner "
                  "judge").split()
_TITLE_AFTER = ("Mayor Senator Governor President Councillor Councilor Commissioner Judge "
                "Director Chief Superintendent Chairman Chairwoman Chair Secretary Treasurer "
                "Professor Spokesman Spokeswoman Spokesperson Manager").split()
_LIST_STOPS = {"in", "on", "at", "by", "for", "after", "before", "since", "during", "from",
               "with", "to", "of", "when", "while", "if", "as", "then", "so", "but", "yet",
               "said", "says", "say", "told", "asked"}


def number_words(n: int) -> str:
    """0 to 100 in words ("forty-two", "one hundred")."""
    if n == 100:
        return "one hundred"
    if n < 20:
        return _SMALL[n]
    t, u = divmod(n, 10)
    return _TENS[t] + (f"-{_SMALL[u]}" if u else "")


def words_value(text: str) -> Optional[int]:
    """"forty-two" → 42 (None when it is not 0 to 99 in words)."""
    t = text.lower().replace(" ", "-")
    if t in _WORD_VALUE:
        return _WORD_VALUE[t]
    if "-" in t:
        a, _, b = t.partition("-")
        if a in _TENS.values() and b in _SMALL[1:10]:
            return _WORD_VALUE[a] + _WORD_VALUE[b]
    return None


@dataclass(frozen=True)
class Rule:
    name: str
    message: str
    find: Callable[[str], Iterable[Tuple[int, int, str]]]   # (start, end, fix) in the text


# ── Reading a paragraph ────────────────────────────────────────────────

def _masked(text: str) -> str:
    """``text`` with every quotation blanked (same length)."""
    out = list(text)

    def blank(s: int, e: int) -> None:
        for i in range(max(0, s), min(len(out), e)):
            if out[i] != "\n":
                out[i] = " "
    try:
        from src.utils import quote_finder as qf
        for q in qf.find(text):
            for s, e in (q.pieces or [(q.start, q.end)]):
                blank(s, e)
    except Exception:                                       # noqa: BLE001
        pass
    for m in re.finditer(r"“[^”\n]*”?|\"[^\"\n]*\"?", text):
        blank(m.start(), m.end())
    return "".join(out)


def _sentence_start(text: str, at: int) -> bool:
    before = text[:at].rstrip(" \t\"“‘(")
    return not before or before[-1] in ".!?:\n"


def _keep_case(original: str, fix: str) -> str:
    return fix[:1].upper() + fix[1:] if original[:1].isupper() else fix


# ── The rules' finders (each reads the masked text) ────────────────────

def _small_figures(text: str, top: int) -> Iterable[Tuple[int, int, str]]:
    """A figure from 1 (0 for Chicago) to ``top`` before a counted noun:
    in words in the style's everyday rule. A measure, an age, money, a
    percentage, a date, a time, a score and a name ("Route 9") are left."""
    for m in re.finditer(r"(?<![\w$£€.,:/–-])(\d{1,3})(?![\w%.,:/–-]|\s?%)\s+([a-z][a-z'-]*)",
                         text):
        n = int(m.group(1))
        noun = m.group(2)
        if n > top or (n == 0 and top < 100):
            continue
        if noun in _UNITS or noun.rstrip(".") in _UNITS or not noun.endswith("s") \
                or noun.endswith("ss") or noun in ("is", "was", "has", "as", "us", "its"):
            continue
        before = text[max(0, m.start() - 16):m.start()]
        if re.search(r"(?:[A-Z][a-z]*\.?|No\.|no\.|aged?|age|page|pages|section|"
                     r"chapter|room|route|number)\s+$", before):
            continue
        if re.search(r"(?:" + _MONTH_RX + r")\s+$", before):
            continue
        if top >= 100 and _big_figure_near(text, m.start()):
            continue                     # Chicago: "140 dogs for 100 kennels", alike
        yield m.start(1), m.end(1), number_words(n)


def _big_figure_near(text: str, at: int) -> bool:
    """A figure over 100 in the same sentence (Chicago keeps numbers of one
    kind alike in a sentence)."""
    s = max(text.rfind(c, 0, at) for c in ".!?\n") + 1
    e = min([i for i in (text.find(c, at) for c in ".!?\n") if i >= 0] or [len(text)])
    return any(int(n.replace(",", "")) > 100
               for n in re.findall(r"(?<![\w.])(\d[\d,]*)(?![\w.]\d)", text[s:e]))


def _ap_big_words(text: str) -> Iterable[Tuple[int, int, str]]:
    for m in re.finditer(r"\b(?:" + "|".join(_SMALL[10:] + list(_TENS.values())) +
                         r")(?:-(?:one|two|three|four|five|six|seven|eight|nine))?\b",
                         text, re.I):
        if _sentence_start(text, m.start()):
            continue
        v = words_value(m.group(0))
        if v is None or v < 10:
            continue
        yield m.start(), m.end(), str(v)


def _percent_word(text: str) -> Iterable[Tuple[int, int, str]]:
    for m in re.finditer(r"(\d[\d,]*(?:\.\d+)?)\s?(?:percent|per cent)\b", text):
        yield m.start(), m.end(), f"{m.group(1)}%"
    for m in re.finditer(r"\b(one|two|three|four|five|six|seven|eight|nine)\s(?:percent|"
                         r"per cent)\b", text, re.I):
        yield m.start(), m.end(), f"{_WORD_VALUE[m.group(1).lower()]}%"


def _percent_sign(text: str) -> Iterable[Tuple[int, int, str]]:
    for m in re.finditer(r"(\d[\d,]*(?:\.\d+)?)\s?%", text):
        yield m.start(), m.end(), f"{m.group(1)} percent"


def _list_items(text: str, comma: bool) -> Iterable[Tuple[int, int, str]]:
    """A simple list of three, with (``comma``) or without the comma before
    "and": the comma's place and the fix."""
    item = r"[A-Za-z][\w'’-]*(?: [a-z][\w'’-]*)?"
    rx = re.compile(r"(?<![\w,])(" + item + r"), (" + item + r")" +
                    (r", and " if comma else r" and ") + r"([A-Za-z][\w'’-]*)\b")
    for m in rx.finditer(text):
        first = m.group(1)
        before = text[:m.start()].rstrip()
        prev = re.search(r"([A-Za-z]+)$", before)
        if _sentence_start(text, m.start()) or (prev and prev.group(1).lower() in _LIST_STOPS):
            continue                                  # "In March, Shaw and Ruiz": not a list
        if first.split()[0].lower() in _LIST_STOPS or m.group(2).split()[0] in ("and", "or"):
            continue
        if comma:
            at = m.end(2)
            yield at, at + len(", and"), " and"
        else:
            at = m.end(2)
            yield at, at + len(" and"), ", and"


def _ap_dates(text: str) -> Iterable[Tuple[int, int, str]]:
    for m in re.finditer(r"\b(" + "|".join(_AP_SHORT) + r") (\d{1,2})(?!\d)", text):
        yield m.start(1), m.end(1), _AP_SHORT[m.group(1)]
    for m in re.finditer(r"\b(Jan|Feb|Aug|Sept|Oct|Nov|Dec)\.(?=,? (?:\d{4}\b|[a-z]))", text):
        yield m.start(), m.end(), _AP_LONG[m.group(1)]


def _chicago_dates(text: str) -> Iterable[Tuple[int, int, str]]:
    for m in re.finditer(r"\b(Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)\.(?= \d)", text):
        yield m.start(), m.end(), _ANY_SHORT[m.group(1)]
    for m in re.finditer(r"\b(" + _MONTH_RX + r") (\d{1,2}), (\d{4})(?= [a-z])", text):
        yield m.start(3), m.end(3), m.group(3) + ","


def _ordinal_dates(text: str) -> Iterable[Tuple[int, int, str]]:
    for m in re.finditer(r"\b(?:" + _MONTH_RX + r"|(?:Jan|Feb|Aug|Sept|Oct|Nov|Dec)\.)"
                         r" (\d{1,2})(st|nd|rd|th)\b", text):
        yield m.start(1), m.end(2), m.group(1)


def _times(text: str) -> Iterable[Tuple[int, int, str]]:
    for m in re.finditer(r"\b(\d{1,2}(?::\d\d)?)\s?(AM|PM|A\.M\.|P\.M\.|am|pm)(?![\w.])",
                         text):
        yield m.start(2), m.end(2), "a.m." if m.group(2)[0] in "Aa" else "p.m."


def _dollars(text: str) -> Iterable[Tuple[int, int, str]]:
    for m in re.finditer(r"(?<![$\w])(\d[\d,]*(?:\.\d+)?)(?:\s(million|billion|trillion))?"
                         r"\sdollars\b", text):
        yield m.start(), m.end(), f"${m.group(1)}" + (f" {m.group(2)}" if m.group(2) else "")


def _title_after(text: str) -> Iterable[Tuple[int, int, str]]:
    for m in re.finditer(r"\b[A-Z][a-z]+ [A-Z][a-z'’-]+, (" + "|".join(_TITLE_AFTER) +
                         r")\b(?! of the United)", text):
        yield m.start(1), m.end(1), m.group(1).lower()


def _title_before(text: str) -> Iterable[Tuple[int, int, str]]:
    for m in re.finditer(r"\b((?:(?:deputy|acting|vice|assistant) )?(?:" +
                         "|".join(_FORMAL_TITLES) + r")) (?=[A-Z][a-z]+ [A-Z][a-z]+\b)", text):
        if re.search(r"\b(?:a|an|the)\s+$", text[max(0, m.start() - 5):m.start()], re.I) \
                or text[max(0, m.start() - 2):m.start()] == ", ":
            continue                     # "a mayor", "the mayor, Ana Ruiz": not a title
        yield m.start(1), m.end(1), m.group(1).title()


def _state_names(text: str) -> Iterable[Tuple[int, int, str]]:
    keys = sorted(_STATES, key=len, reverse=True)
    for m in re.finditer(r"(?<![\w.])(" + "|".join(re.escape(k) for k in keys) + r")(?!\w)",
                         text):
        prev = text[max(0, m.start() - 2):m.start()]
        if prev != ", ":                                    # a dateline's or address's
            continue
        yield m.start(), m.end(), _STATES[m.group(1)]


def _us_noun(text: str) -> Iterable[Tuple[int, int, str]]:
    for m in re.finditer(r"\bthe U\.S\.(?=\s*(?:[,;:!?)]|$)|\.\s|\s+(?:and|or|but|is|was|"
                         r"has|had|will|would|said|says|in|to|for|from|on|at|by|with|"
                         r"since|after|before)\b)", text):
        yield m.start() + 4, m.end(), "United States"
    for m in re.finditer(r"(?<=\bthe )US\b|\bUS(?= [a-z]{3,})", text):
        yield m.start(), m.end(), "U.S."


def _ward(text: str) -> Iterable[Tuple[int, int, str]]:
    for m in re.finditer(r"\b(toward|afterward|backward|upward|downward)s\b", text, re.I):
        yield m.start(), m.end(), _keep_case(m.group(0), m.group(1).lower())


def _ages(text: str) -> Iterable[Tuple[int, int, str]]:
    small = "one|two|three|four|five|six|seven|eight|nine"
    for m in re.finditer(r"\b(" + small + r")(?=[- ]years?[- ]old\b)", text, re.I):
        yield m.start(), m.end(), str(_WORD_VALUE[m.group(1).lower()])
    for m in re.finditer(r"\baged (" + small + r")\b", text, re.I):
        yield m.start(1), m.end(1), str(_WORD_VALUE[m.group(1).lower()])


def _dashes(text: str) -> Iterable[Tuple[int, int, str]]:
    for m in re.finditer(r"(?<=[\w.,;:!?’”)]) (?:—|–|--) (?=\S)", text):
        yield m.start(), m.end(), "—"


def _ellipsis(text: str) -> Iterable[Tuple[int, int, str]]:
    for m in re.finditer(r"…|(?<![.\s])\.\.\.(?!\.)|(?<=\s)\.\.\.(?!\.)", text):
        yield m.start(), m.end(), ". . ."


def _possessive_s(text: str) -> Iterable[Tuple[int, int, str]]:
    for m in re.finditer(r"\b([A-Z][a-z]*[^s\W]s)['’](?=\s)", text):
        before = text[max(0, m.start() - 4):m.start()]
        if before.lower().endswith("the "):
            continue                     # "the Smiths'": a family's plural
        if _sentence_start(text, m.start()) and not re.search(
                r"(?<![.!?\n] )(?<!^)\b" + re.escape(m.group(1)) + r"\b", text[m.end():]):
            continue                     # "Nurses' union": a plural, unless a name again
        yield m.start(), m.end(), f"{m.group(1)}’s"


def _chicago_numbers(text: str) -> Iterable[Tuple[int, int, str]]:
    yield from _small_figures(text, 100)


def _ap_numbers(text: str) -> Iterable[Tuple[int, int, str]]:
    yield from _small_figures(text, 9)


# ── The styles ─────────────────────────────────────────────────────────

STYLES: Dict[str, Tuple[Rule, ...]] = {
    "ap": (
        Rule("ap_one_to_nine", "AP: one to nine in words (10 and up in figures).",
             _ap_numbers),
        Rule("ap_ten_and_up", "AP: 10 and up in figures (words only to start a sentence).",
             _ap_big_words),
        Rule("ap_percent", "AP: a figure and the % sign.", _percent_word),
        Rule("ap_no_serial_comma", "AP: no comma before “and” in a simple list.",
             lambda t: _list_items(t, True)),
        Rule("ap_month_with_date", "AP: with a date, Jan., Feb., Aug., Sept., Oct., Nov., "
             "Dec.; a month alone or with a year only, in full.", _ap_dates),
        Rule("ap_no_ordinal_date", "AP: no “st”, “nd”, “rd”, “th” on a date.", _ordinal_dates),
        Rule("ap_am_pm", "AP: “a.m.” and “p.m.”.", _times),
        Rule("ap_dollars", "AP: “$5 million”, not “5 million dollars”.", _dollars),
        Rule("ap_title_after_name", "AP: a title after a name, set off by commas, is in "
             "small letters.", _title_after),
        Rule("ap_title_before_name", "AP: a formal title just before a name takes a "
             "capital.", _title_before),
        Rule("ap_state_names", "AP: a state's name spelled out in the text.", _state_names),
        Rule("ap_us", "AP: “U.S.” with points, and only as an adjective; the noun is "
             "“United States”.", _us_noun),
        Rule("ap_ward", "AP: “toward”, “afterward”, with no “s”.", _ward),
        Rule("ap_ages", "AP: ages in figures.", _ages),
    ),
    "chicago": (
        Rule("chicago_serial_comma", "Chicago: a comma before “and” in a list of three or "
             "more.", lambda t: _list_items(t, False)),
        Rule("chicago_zero_to_hundred", "Chicago: zero to one hundred in words.",
             _chicago_numbers),
        Rule("chicago_percent", "Chicago: “percent” in words after a figure.", _percent_sign),
        Rule("chicago_dash", "Chicago: no spaces round a dash.", _dashes),
        Rule("chicago_ellipsis", "Chicago: an ellipsis is three spaced dots.", _ellipsis),
        Rule("chicago_months", "Chicago: months in full in the text.", _chicago_dates),
        Rule("chicago_no_ordinal_date", "Chicago: no “st”, “nd”, “rd”, “th” on a date.",
             _ordinal_dates),
        Rule("chicago_am_pm", "Chicago: “a.m.” and “p.m.”.", _times),
        Rule("chicago_dollars", "Chicago: “$5 million”, not “5 million dollars”.", _dollars),
        Rule("chicago_possessive", "Chicago: a name ending in s takes ’s (“Jones’s”).",
             _possessive_s),
        Rule("chicago_ward", "Chicago: “toward”, “afterward”, with no “s”.", _ward),
    ),
}

#: Rules dropped for flagging wrongly more than once in 1,000 words on the
#: benchmark's articles (step 2): none.
DROPPED: Set[str] = set()


# ── Finding ────────────────────────────────────────────────────────────

@dataclass
class Found:
    rule: str
    start: int
    end: int
    text: str
    message: str
    fix: str


def find(text: str, style: str) -> List[Found]:
    """A paragraph's findings for ``style`` (none for an unknown style), in
    order, never inside a quotation, one finding to a place."""
    rules = [r for r in STYLES.get(style or "", ()) if r.name not in DROPPED]
    if not rules or not (text or "").strip():
        return []
    plain = _masked(text)
    out: List[Found] = []
    taken: List[Tuple[int, int]] = []
    for r in rules:
        for s, e, fix in r.find(plain):
            if any(a < max(e, s + 1) and s < b for a, b in taken):
                continue
            if text[s:e] == fix:
                continue
            taken.append((s, max(e, s + 1)))
            out.append(Found(r.name, s, e, text[s:e], r.message, fix))
    return sorted(out, key=lambda f: (f.start, f.end))


def apply(text: str, found: Found) -> str:
    """``text`` with one finding's fix: exactly the flagged words replaced."""
    return text[:found.start] + found.fix + text[found.end:]


# ── The project's style ────────────────────────────────────────────────

def offered(project: Any) -> bool:
    """Every kind but a Novel (Z (m))."""
    if project is None:
        return False
    try:
        from src.models import project_kind as pk
        return pk.kind_of(project) != "novel"
    except Exception:                                       # noqa: BLE001
        return False


def chosen(project: Any) -> str:
    """"ap", "chicago" or "" (none chosen, or not offered)."""
    if not offered(project):
        return ""
    try:
        from src.data import runtime
        got = runtime.load(project).get(KEY)
    except Exception:                                       # noqa: BLE001
        return ""
    return got if got in STYLES else ""


def choose(project: Any, style: Optional[str]) -> bool:
    """Keep ``style`` ("ap", "chicago"), or take the key away (None, "").
    Nothing is written when nothing changes."""
    if project is None or (style and style not in STYLES):
        return False
    from src.data import runtime
    have = runtime.load(project).get(KEY)
    if (style or None) == (have or None):
        return True

    def change(data: Dict[str, Any]) -> None:
        if style:
            data[KEY] = style
        else:
            data.pop(KEY, None)
    return bool(runtime._update(project, change))           # noqa: SLF001


# ── The editor's call ──────────────────────────────────────────────────

def split(rules: Any, kinds: Iterable[str]) -> Tuple[Set[str], str]:
    """(the other ticked kinds, the style to run here or "")."""
    kinds = set(kinds)
    if KIND not in kinds:
        return kinds, ""
    kinds.discard(KIND)
    return kinds, chosen(getattr(rules, "project", None))


def issues(rules: Any, text: str, style: str) -> List[Any]:
    """The style flags for one paragraph."""
    from src.utils.style_checks import StyleIssue
    cache = getattr(rules, "_style_cache", None)
    key = (KIND, style, text)
    found = cache.get(key) if cache is not None else None
    if found is None:
        found = find(text, style)
        if cache is not None:
            if len(cache) > 4000:
                cache.clear()
            cache[key] = found
    return [StyleIssue(KIND, f.start, f.end, f.text, f.message + " (the basics, not the "
                       "stylebook)", suggestions=[f.fix]) for f in found]


# ── Scored on invented articles (step 2) ───────────────────────────────

def benchmark_texts() -> List[str]:
    """The invented articles of ``benchmark/nonfiction/`` (no real article)."""
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[2] / "benchmark" / "nonfiction"
    out: List[str] = []
    for name in ("claims", "quotes", "timeline"):
        try:
            data = json.loads((root / f"{name}.json").read_text(encoding="utf-8"))
            out += [p["text"] for p in data.get("passages", []) if p.get("text")]
        except Exception:                                   # noqa: BLE001
            pass
    try:
        data = json.loads((root / "reporting.json").read_text(encoding="utf-8"))
        out += [p["text"] for p in data.get("pieces", []) if p.get("text")]
    except Exception:                                       # noqa: BLE001
        pass
    return out


def score(texts: Optional[List[str]] = None) -> Dict[str, Any]:
    """{"words": n, "rules": {rule: [the flagged words in context, …]}} for
    both styles on ``texts`` (the benchmark's by default)."""
    texts = benchmark_texts() if texts is None else texts
    words = sum(len(t.split()) for t in texts)
    rules: Dict[str, List[str]] = {r.name: [] for rs in STYLES.values() for r in rs}
    for style in STYLES:
        for t in texts:
            for para in t.split("\n"):
                for f in find(para, style):
                    rules[f.rule].append(para[max(0, f.start - 30):f.end + 30])
    return {"words": words, "rules": rules}
