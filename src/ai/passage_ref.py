"""A.41 (5 Dec): the passage the writer means.

"Which piece of this chapter does the writer mean?" answered with a start
and an end in the chapter's text, by rules and with no model. In this
order (the design, brief 209):

1. words **quoted** in the message (12 characters or more), or "the
   sentence that starts …" / "the line about …";
2. a **place** said plainly: "this paragraph", "at the cursor", "this scene", "the
   opening", "the first / last paragraph", "the ending", "paragraph 3",
   "scene 2", "the first / last scene", "the dialogue here";
3. a **beat** of the chapter's plan by its title ("the beat The storm",
   "the storm beat"), found by its title's and text's words;
4. a **description** ("where Mara meets Tobin"): every run of one to
   three paragraphs inside each scene is scored by the names and the
   telling words it shares with the description;
5. the **selection** (three words or more), widened to whole sentences,
   when the message names nothing else;
6. the **passage in hand**, when the message names nothing;
7. "this" or "here" with a kind of work and nothing else: the paragraph
   at the cursor.

Nothing found is ``how == "none"``: the caller treats the message as it
does today, never as a passage. A place found twice, a description with
no clear best, or a passage over :data:`MOST_WORDS` words is not
``sure``: the caller asks, with up to three ``choices``. **It never
guesses silently.**

The description's :data:`LEAST_TERMS`, :data:`LEAST_SCORE` and
:data:`MARGIN` are first guesses; A.46 sets them from its measurement.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field, replace
from typing import Any, Iterable, List, Optional, Sequence, Tuple

#: The longest passage taken as sure (the largest size A.32 measured).
MOST_WORDS = 900
#: A selection shorter than this is not a passage by itself.
LEAST_SELECTION_WORDS = 3
#: A quote shorter than this (characters) is not looked for.
LEAST_QUOTE = 12
#: A description's best place needs this many of its words matched …
LEAST_TERMS = 2
#: … a score of at least this …
LEAST_SCORE = 3.0
#: … and to beat the next place (not overlapping it) by this much.
MARGIN = 1.35
#: How many places are offered when not sure.
CHOICES = 3

HOWS = ("selection", "quote", "place", "beat", "described", "in_hand", "none")


@dataclass
class Ref:
    start: int = 0
    end: int = 0
    text: str = ""
    how: str = "none"
    label: str = ""
    sure: bool = True
    choices: List["Ref"] = field(default_factory=list)
    why: str = ""
    widened: bool = False                 # a selection widened to whole sentences

    @property
    def found(self) -> bool:
        return self.how != "none"

    @property
    def words(self) -> int:
        return len(self.text.split())

    def first_words(self, n: int = 8) -> str:
        w = self.text.split()
        return " ".join(w[:n]) + ("…" if len(w) > n else "")


# ── Paragraphs and scenes ───────────────────────────────────────────────

def paragraphs(text: str) -> List[Tuple[int, int]]:
    from src.ai.revise_engine import paragraph_spans
    out = []
    for a, b in paragraph_spans(text or ""):
        while a < b and text[a].isspace():
            a += 1
        while b > a and text[b - 1].isspace():
            b -= 1
        if b > a:
            out.append((a, b))
    return out


def scenes(text: str) -> List[Tuple[int, int]]:
    from src.ai.reverse_outline import split_scenes
    out = []
    for a, b in split_scenes(text or ""):
        while a < b and text[a].isspace():
            a += 1
        while b > a and text[b - 1].isspace():
            b -= 1
        if b > a:
            out.append((a, b))
    return out or ([(0, len(text))] if (text or "").strip() else [])


def _index_at(spans: Sequence[Tuple[int, int]], pos: int) -> int:
    """The span holding ``pos``, or the one before it (a cursor in the
    blank line between two paragraphs belongs to the one above)."""
    at = -1
    for i, (a, b) in enumerate(spans):
        if a <= pos:
            at = i
        if a <= pos <= b:
            return i
    return max(0, at) if spans else -1


def _numbers(text: str, start: int, end: int) -> Tuple[int, int]:
    """The 1-based numbers of the first and last paragraphs a span touches."""
    ps = paragraphs(text)
    hit = [i + 1 for i, (a, b) in enumerate(ps) if a < end and b > start]
    return (hit[0], hit[-1]) if hit else (0, 0)


def _para_label(text: str, start: int, end: int) -> str:
    a, b = _numbers(text, start, end)
    if not a:
        return "the passage"
    return f"paragraph {a}" if a == b else f"paragraphs {a} to {b}"


def _make(text: str, start: int, end: int, how: str, label: str = "", **kw) -> Ref:
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    return Ref(start, end, text[start:end], how, label or _para_label(text, start, end), **kw)


def _ordinal(word: str) -> Optional[int]:
    word = word.lower().rstrip(".")
    table = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6,
             "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10}
    if word in table:
        return table[word]
    m = re.fullmatch(r"(\d+)(?:st|nd|rd|th)?", word)
    return int(m.group(1)) if m else None


# ── Long passages ───────────────────────────────────────────────────────

def _first_words(text: str, start: int, end: int, n: int = MOST_WORDS) -> Tuple[int, int]:
    """``start`` to the end of the last whole paragraph within ``n`` words
    (or the first paragraph, whatever its length)."""
    out = start
    count = 0
    for a, b in paragraphs(text):
        if b <= start or a >= end:
            continue
        w = len(text[max(a, start):min(b, end)].split())
        if count and count + w > n:
            break
        count += w
        out = min(b, end)
    return start, out


def _limit(text: str, ref: Ref) -> Ref:
    """A passage over :data:`MOST_WORDS` words is offered, not taken."""
    if ref.words <= MOST_WORDS or not ref.found:
        return ref
    a, b = _first_words(text, ref.start, ref.end)
    first = _make(text, a, b, ref.how, f"the first {len(text[a:b].split())} words of {ref.label}")
    return replace(ref, sure=False, choices=[first],
                   why=f"{ref.label} is {ref.words} words, more than the {MOST_WORDS} "
                       "worked on at once")


# ── 1. Quotes ───────────────────────────────────────────────────────────

_QUOTED = re.compile(r"“([^”]{%d,})”|\"([^\"]{%d,})\"|‘([^’]{%d,})’"
                     % (LEAST_QUOTE, LEAST_QUOTE, LEAST_QUOTE))
_STARTS = re.compile(r"\bthe (?:sentence|line|bit|paragraph|part) "
                     r"(?:that |which )?(?:starts|begins|starting|beginning|that goes|about)"
                     r"(?: with)?[:,]?\s+(.{%d,}?)\s*(?:[?.!]\s*$|$)" % LEAST_QUOTE,
                     re.I)


def quotes_in(message: str) -> List[str]:
    out = [next(g for g in m.groups() if g) for m in _QUOTED.finditer(message or "")]
    m = _STARTS.search(message or "")
    if m:
        out.append(m.group(1).strip(" “”\"'‘’"))
    return [q.strip() for q in out if len(q.strip()) >= LEAST_QUOTE]


def find_all(text: str, quote: str) -> List[Tuple[int, int]]:
    """Every place ``quote`` is in ``text``, forgiven as ``text_links.locate``
    forgives (quotes, spacing, case)."""
    from src.ai.text_links import locate
    out, pos = [], 0
    while pos < len(text):
        hit = locate(text[pos:], quote)
        if not hit:
            break
        a, b = pos + hit[0], pos + hit[1]
        out.append((a, b))
        pos = b
    return out


def _by_quote(text: str, message: str) -> Optional[Ref]:
    for q in quotes_in(message):
        hits = find_all(text, q)
        if not hits:
            continue
        refs = []
        for a, b in hits[:CHOICES]:
            a, b = _sentences(text, a, b)
            refs.append(_make(text, a, b, "quote"))
        if len(hits) == 1:
            return refs[0]
        return Ref(how="quote", sure=False, choices=refs,
                   label="the words you quoted",
                   why=f"the words you quoted are in {len(hits)} places")
    return None


def _said_exactly(message: str) -> List[str]:
    """The quotes the writer gave as exact words: in quotation marks, or
    "the line that starts with …". "The part about …" is a description
    when its words are not in the text (A.46: the warlock's mirror)."""
    m = _STARTS.search(message or "")
    if m and re.search(r"\babout\b", m.group(0), re.I):
        return [q for q in quotes_in(message) if q != m.group(1).strip(" “”\"'‘’").strip()]
    return quotes_in(message)


def quote_not_found(text: str, message: str) -> str:
    """The words of a quote in ``message`` that are not in ``text``."""
    for q in _said_exactly(message):
        if not find_all(text, q):
            return q
    return ""


# ── 2. Places ───────────────────────────────────────────────────────────

_THIS_PARA = re.compile(r"\b(?:this|the current|that) paragraph\b|\bat the cursor\b", re.I)
_THIS_SCENE = re.compile(r"\b(?:this|the current) scene\b", re.I)
_OPENING = re.compile(r"\b(?:the|my|its) (?:opening|beginning)\b|"
                      r"\bthe start of the (?:chapter|piece|episode|section)\b|"
                      r"\bhow (?:it|the chapter) (?:opens|begins|starts)\b", re.I)
_ENDING = re.compile(r"\bthe (?:ending|end of the (?:chapter|piece|episode|section)|"
                     r"closing (?:lines|paragraph)|last lines)\b|"
                     r"\bhow (?:it|the chapter) ends\b", re.I)
_NTH_PARA = re.compile(r"\b(?:the )?(first|second|third|fourth|fifth|sixth|seventh|eighth|"
                       r"ninth|tenth|last|final|\d+(?:st|nd|rd|th)) paragraph\b|"
                       r"\bparagraph (\d+)\b", re.I)
_NTH_SCENE = re.compile(r"\b(?:the )?(first|second|third|fourth|fifth|last|final|"
                        r"\d+(?:st|nd|rd|th)) scene\b|\bscene (\d+)\b", re.I)
_DIALOGUE = re.compile(r"\b(?:the|this) (?:dialogue|exchange|conversation)"
                       r"(?: here)?\b", re.I)


def _nth(spans, word: str, kind: str, text: str) -> Tuple[Optional[Tuple[int, int]], str, str]:
    if word.lower() in ("last", "final"):
        n = len(spans)
    else:
        n = _ordinal(word) or 0
    if not spans:
        return None, "", f"there is no {kind} here"
    if not 1 <= n <= len(spans):
        return None, "", (f"there {'is' if len(spans) == 1 else 'are'} only "
                          f"{len(spans)} {kind}{'' if len(spans) == 1 else 's'}")
    return spans[n - 1], f"{kind} {n}" if word.lower() not in ("last", "final") \
        else f"the last {kind} ({kind} {n})", ""


def _by_place(text: str, message: str, cursor: Optional[int],
              project: Any = None) -> Optional[Ref]:
    m = _NTH_PARA.search(message)
    if m:
        span, label, why = _nth(paragraphs(text), m.group(1) or m.group(2), "paragraph", text)
        if span is None:
            return Ref(how="none", why=why)
        return _make(text, span[0], span[1], "place", label)
    m = _NTH_SCENE.search(message)
    if m:
        sc = scenes(text)
        span, label, why = _nth(sc, m.group(1) or m.group(2), "scene", text)
        if span is None:
            return Ref(how="none", why=why)
        return _make(text, span[0], span[1], "place", label)
    if _OPENING.search(message):
        end = _opening_end(project, text)
        return _make(text, 0, end, "place", "the opening")
    if _ENDING.search(message):
        ps = paragraphs(text)
        if not ps:
            return Ref(how="none", why="there is no text yet")
        return _make(text, ps[-1][0], ps[-1][1], "place", "the ending")
    if _DIALOGUE.search(message) and cursor is not None:
        from src.ai.wants_subtext import exchange_in
        sc = scenes(text)
        i = _index_at(sc, cursor)
        lo, hi = sc[i] if i >= 0 else (0, len(text))
        hit = exchange_in(text, cursor, lo, hi)
        if hit:
            return _make(text, hit[0], hit[1], "place", "the dialogue here")
        return Ref(how="none", why="the cursor is not in dialogue")
    if _THIS_SCENE.search(message):
        if cursor is None:
            return Ref(how="none", why="there is no cursor in the text")
        sc = scenes(text)
        i = _index_at(sc, cursor)
        if i < 0:
            return Ref(how="none", why="there is no text yet")
        return _make(text, sc[i][0], sc[i][1], "place",
                     "this scene" if len(sc) == 1 else f"scene {i + 1}")
    if _THIS_PARA.search(message):
        return _at_cursor(text, cursor)
    return None


def _opening_end(project: Any, text: str) -> int:
    try:
        from src.ai.hook_opening import opening_of
        op = opening_of(project, text)
        end = getattr(op, "end", None)
        if isinstance(end, int) and end > 0:
            return end
    except Exception:                                       # noqa: BLE001
        pass
    a, b = _first_words(text, 0, len(text), 300)
    return b


def _at_cursor(text: str, cursor: Optional[int]) -> Ref:
    if cursor is None:
        return Ref(how="none", why="there is no cursor in the text")
    ps = paragraphs(text)
    i = _index_at(ps, cursor)
    if i < 0:
        return Ref(how="none", why="there is no text yet")
    a, b = ps[i]
    return _make(text, a, b, "place", f"paragraph {i + 1}")


# ── 3 and 4. Beats and descriptions ─────────────────────────────────────

_STOP = set("""a about above after again against all also am an and any are as at be because
been before being below between both but by can could did do does doing down during each
few for from further had has have having he her here hers herself him himself his how i if
in into is it its itself just me more most my myself no nor not now of off on once only or
other our ours out over own same she should so some such than that the their theirs them
then there these they this those through to too under until up very was we were what when
where which while who whom why will with would you your yours yourself one two three get
gets got go goes went make makes made let lets please bit part scene paragraph passage
section moment line lines chapter piece something thing things way much many""".split())

#: Words that say what to do, not where: never matched against the text.
_WORK = set("""rephrase reword revise rewrite rework tighten tighter shorten shorter cut trim
fix improve polish edit change smooth smoother simplify expand lengthen longer slower faster
clearer clear angrier sadder funnier stronger weaker work working suggest suggestion
suggestions critique thoughts think feel feels read reads sound sounds better worse less
more again try version versions another way say said write written""".split())

_CUE = re.compile(r"\b(?:where|when|the part|the bit|the scene|the paragraph|the passage|"
                  r"the section|the moment|the lines?|in which|during)\b", re.I)


def _stem(w: str) -> str:
    w = w.lower().strip("'’")
    for suf in ("ing", "ed", "es", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def _terms(words: str, project: Any = None) -> List[Tuple[str, bool]]:
    """(stem, is a name) for each word of a description that could be
    found in the text, the work words and short words left out."""
    names = _project_names(project)
    out, seen = [], set()
    for m in re.finditer(r"[A-Za-z][A-Za-z'’]+", words or ""):
        w = m.group(0)
        low = w.lower().strip("'’")
        if low in _STOP or low in _WORK or len(low) < 3:
            continue
        name = w[0].isupper() and m.start() > 0 or low in names
        st = _stem(low)
        if st not in seen:
            seen.add(st)
            out.append((st, bool(name)))
    return out


def _project_names(project: Any) -> set:
    out = set()
    for c in getattr(project, "characters", None) or []:
        for part in re.findall(r"[A-Za-z][A-Za-z'’]+", getattr(c, "name", "") or ""):
            if len(part) > 2 and part.lower() not in ("mr", "mrs", "miss", "captain", "dr"):
                out.add(part.lower())
    return out


def _para_stems(text: str, ps) -> List[set]:
    return [{_stem(w) for w in re.findall(r"[A-Za-z][A-Za-z'’]+", text[a:b])} for a, b in ps]


@dataclass
class _Scored:
    a: int
    b: int
    first: int                          # paragraph index
    last: int
    score: float
    matched: int


def score_places(text: str, words: str, project: Any = None) -> List[_Scored]:
    """Every run of one to three paragraphs inside each scene, scored by
    the description's words it holds: a name 3, another word by how rare
    it is in the chapter (a word in half the paragraphs or more counts
    nothing). Best first; ties go to the shorter."""
    terms = _terms(words, project)
    ps = paragraphs(text)
    if not terms or not ps:
        return []
    stems = _para_stems(text, ps)
    n = len(ps)
    weight = {}
    for st, name in terms:
        df = sum(1 for s in stems if st in s)
        if df == 0:
            continue
        if name:
            weight[st] = 3.0
        elif df / n < 0.5:
            weight[st] = 1.0 + math.log(n / df)
    if not weight:
        return []
    sc = scenes(text)
    out: List[_Scored] = []
    for lo, hi in sc:
        idx = [i for i, (a, b) in enumerate(ps) if a >= lo and b <= hi]
        for k, i in enumerate(idx):
            for size in (1, 2, 3):
                if k + size > len(idx):
                    break
                run = idx[k:k + size]
                have = set().union(*(stems[j] for j in run))
                hit = [st for st in weight if st in have]
                if not hit:
                    continue
                score = sum(weight[st] for st in hit) - 0.25 * (size - 1)
                out.append(_Scored(ps[run[0]][0], ps[run[-1]][1], run[0], run[-1],
                                   round(score, 3), len(hit)))
    out.sort(key=lambda s: (-s.score, s.last - s.first, s.a))
    return out


def _apart(chosen: List[_Scored], s: _Scored) -> bool:
    return all(s.last < c.first or s.first > c.last for c in chosen)


def _by_words(text: str, words: str, how: str, project: Any = None,
              label: str = "") -> Optional[Ref]:
    scored = score_places(text, words, project)
    if not scored:
        return None
    picks: List[_Scored] = []
    for s in scored:
        if _apart(picks, s):
            picks.append(s)
        if len(picks) == CHOICES:
            break
    best = picks[0]
    if best.matched < LEAST_TERMS:
        return Ref(how="none", why="nothing in the text matches that clearly")
    if best.score < LEAST_SCORE:
        refs = [_make(text, p.a, p.b, how) for p in picks]
        return Ref(how=how, sure=False, choices=refs, label=label or "the place you described",
                   why="nothing in the text matches that clearly")
    second = picks[1].score if len(picks) > 1 else 0.0
    if second and best.score < second * MARGIN:
        refs = [_make(text, p.a, p.b, how) for p in picks]
        return Ref(how=how, sure=False, choices=refs, label=label or "the place you described",
                   why="more than one place fits")
    return _make(text, best.a, best.b, how)


_BEAT = re.compile(r"\bthe beat\s+[“\"‘']?(?P<a>[^”\"’',.?!]{3,}?)[”\"’']?(?=[,.?!]|\s*$)|"
                   r"\bthe\s+(?P<b>[\w’' -]{3,40}?)\s+beat\b", re.I)


def _by_beat(text: str, message: str, chapter: Any, project: Any) -> Optional[Ref]:
    m = _BEAT.search(message or "")
    if not m or chapter is None:
        return None
    want = (m.group("a") or m.group("b") or "").strip()
    from src.ai.plan_changes import bare_beat
    key = bare_beat(want)[0].lower()
    events = list(getattr(getattr(chapter, "planning", None), "events", None) or [])
    ev = next((e for e in events if bare_beat(getattr(e, "text", ""))[0].lower() == key), None)
    if ev is None:
        ev = next((e for e in events if key and key in getattr(e, "text", "").lower()), None)
    if ev is None:
        return None
    words = f"{getattr(ev, 'text', '')} {getattr(ev, 'description', '')}"
    ref = _by_words(text, words, "beat", project, label=f"the beat {bare_beat(ev.text)[0]}")
    if ref is None:
        return Ref(how="none", why=f"the beat {bare_beat(ev.text)[0]} is not found in the text")
    return ref


def _described(message: str) -> str:
    """The words of a description in ``message`` (after "where", "the part
    where", …), or ""."""
    m = _CUE.search(message or "")
    if not m:
        return ""
    return message[m.start():]


# ── 5. Selections ───────────────────────────────────────────────────────

def _sentences(text: str, start: int, end: int) -> Tuple[int, int]:
    """Widened to the whole sentences ``start``..``end`` touches."""
    from src.ai.revise_notes import sentence_spans
    a, b = start, end
    for s, e in sentence_spans(text):
        if e > start and s < end:
            a, b = min(a, s), max(b, e)
    return a, b


def _by_selection(text: str, selection: Tuple[int, int]) -> Optional[Ref]:
    a, b = sorted(selection)
    a, b = max(0, a), min(len(text), b)
    if len(text[a:b].split()) < LEAST_SELECTION_WORDS:
        return None
    wa, wb = _sentences(text, a, b)
    ref = _make(text, wa, wb, "selection", "your selection")
    ref.widened = text[wa:wb].strip() != text[a:b].strip()
    return ref


# ── The question ────────────────────────────────────────────────────────

_THIS = re.compile(r"\b(?:this|here|it)\b", re.I)
_WORK_RX = re.compile(r"\b(?:rephrase|reword|revise|rewrite|rework|tighten|shorten|cut|trim|"
                      r"fix|improve|polish|edit|smooth|simplify|expand|make|change|"
                      r"suggest\w*|critique|thoughts?|what would you|is (?:this|it) working|"
                      r"another way|say it)\b", re.I)
_WHOLE = re.compile(r"\b(?:chapter|story|book|manuscript|novel|episode)\s*\d+\b|"
                    r"\b(?:the (?:next|whole|entire|previous|last) "
                    r"(?:chapter|story|book|manuscript|novel)|this chapter|the chapter)\b", re.I)


def about_a_piece(message: str, *, selection: bool = False, in_hand: bool = False) -> bool:
    """Whether ``message`` is about a piece of the chapter: it quotes, names
    a place or a beat, describes a place, or says "this" with a kind of
    work (with a selection or a passage in hand, any kind of work)."""
    m = message or ""
    if quotes_in(m):
        return True
    if any(rx.search(m) for rx in (_NTH_PARA, _NTH_SCENE, _OPENING, _ENDING, _DIALOGUE,
                                   _THIS_SCENE)):
        return True
    if re.search(r"\b(?:this|the current|that) paragraph\b|\bat the cursor\b", m, re.I):
        return True
    if _BEAT.search(m):
        return True
    whole = bool(_WHOLE.search(m)) and not re.search(r"\b(?:paragraph|passage|sentence|line)\b",
                                                     m, re.I)
    if _described(m) and _terms(_described(m)) and not whole:
        return True
    if (selection or in_hand) and _WORK_RX.search(m) and not whole:
        return True
    if _THIS.search(m) and _WORK_RX.search(m) and not whole:
        return True
    return False


def resolve(message: str, text: str, *, selection: Optional[Tuple[int, int]] = None,
            cursor: Optional[int] = None, in_hand: Optional[Ref] = None,
            project: Any = None, chapter: Any = None) -> Ref:
    """The piece of ``text`` that ``message`` means (see the module's
    order). ``selection`` is (start, end) in ``text``; ``cursor`` an
    offset; ``in_hand`` the passage already in hand, at its place now."""
    text = text or ""
    message = message or ""
    if not text.strip():
        return Ref(how="none", why="there is no text yet")
    sel = _by_selection(text, selection) if selection and selection[0] != selection[1] else None
    for step in ("quote", "place", "beat", "described"):
        if step == "quote":
            ref = _by_quote(text, message)
            if ref is None and _said_exactly(message):
                return Ref(how="none", why=f"“{quote_not_found(text, message)}” is not in the text")
        elif step == "place":
            ref = _by_place(text, message, cursor, project)
        elif step == "beat":
            ref = _by_beat(text, message, chapter, project)
        else:
            words = _described(message)
            whole = _WHOLE.search(message) and not re.search(
                r"\b(?:paragraph|passage|sentence|line)\b", message, re.I)
            ref = _by_words(text, words, "described", project) if words and not whole else None
            if ref is not None and not ref.found and (sel is not None or in_hand is not None):
                ref = None                      # a weak description gives way to what is held
        if ref is not None:
            return _limit(text, ref) if ref.found else ref
    if sel is not None:
        return _limit(text, sel)
    if in_hand is not None and in_hand.found:
        return replace(in_hand, how="in_hand")
    if _THIS.search(message) and _WORK_RX.search(message) and not _WHOLE.search(message):
        return _limit(text, _at_cursor(text, cursor))
    return Ref(how="none")


def at(text: str, start: int, end: int, how: str = "place") -> Ref:
    """A ``Ref`` for a span already known (a choice picked, a tool's find)."""
    return _make(text or "", start, end, how)


def reply_line(ref: Ref, chapter_title: str = "") -> str:
    """The first line of a reply about a passage (plain words; the screen
    makes the quoted words a link)."""
    where = f" of {chapter_title}" if chapter_title else ""
    extra = " (widened to whole sentences)" if ref.widened else ""
    return (f"Working on {ref.label}{where}, “{ref.first_words()}” "
            f"({ref.words} words){extra}")
