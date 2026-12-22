"""Callbacks: what earlier parts said, and the promises still open (piece G.18).

A series is made over months, and its makers call back to what an earlier
part said ("as Walt told us in episode 3…"). While the writer is on a part,
the Companion's Details ▸ Where you left off ends with **Said before ▸**
(``src/ui/callbacks_ui.py``): the earlier parts that mention the same
people, places or topics as this one, each with its part, its publish date
and the sentence; and the promises made earlier ("in a later episode we'll
…") that no part since has returned to. For a video or an episode, the
package's Description (or Show notes) gains a **Mentioned** list of those
earlier parts with their links (F.13).

**Earlier, never later.** The earlier parts are the ones before this part
in its own manuscript, and every part of the books (seasons) before its
book when the books are in reading order (G.16, ``book_order.earlier``).
Where both this part and another have a publish date (F.13, G.15), the
date decides: a part dated after this one is never earlier, and a part of
another manuscript (a hybrid project's other format) is earlier only when
it is dated before this one. A later book is never read.

**What "the same" means (no model).** This part's subjects are:

* the characters it names (the full name, or a first or last name), and
  the world's places;
* the subjects the style sheet recorded (``story_ledger``: "Greywater",
  "the lighthouse") and the names in the writer's story memory;
* the names in the text (capitalised inside a sentence), and its topics:
  the words of six letters or more it says three times or more.

An earlier part mentions a subject when one of its sentences says it. A
name that is in every earlier part (a host, a show's regulars) says
nothing once there are three earlier parts, so it is left out.

**Promises.** Without a model, the plain phrases (``PROMISE_PHRASES``:
"next week", "in a later episode", "more on that later" …) are found in
the earlier parts of the same series; a promise is open until a part after
it (up to this one) says what it was about (its sentence and the one
before it: a name it says, or two of its distinctive words). With the
writer's model (the critique model, ``task_llm.build_critique_llm``, rule
2), the model reads the earlier parts and lists the promises still open;
each is the model's note (``model:promise|<model>``, scored from the
writer's Right · Not right, M.2), and only a promise whose words are in its
part is kept. C.18 (Setups and payoffs) uses the same phrases:
``promise_phrases()``.

Nothing is stored. No Qt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

NOTE = "promise"                    # M.2: the model's notes, ``model:promise|<model>``

# The plain phrases a speaker or writer uses to promise more later. One list,
# for this piece and for C.18 (``promise_phrases``). Lower case; a word
# between the slashes of an alternation is any one of them.
PROMISE_PHRASES: Tuple[str, ...] = (
    "next week", "next time", "next episode", "in the next episode",
    "in a later episode", "in a future episode", "in another episode",
    "in a later video", "in a future video", "in the next video",
    "in a later part", "in the next part", "in a later article", "in part two",
    "more on that later", "more on this later", "more on that soon",
    "more on that in", "more about that later",
    "we'll come back to", "we will come back to", "i'll come back to",
    "we'll get to", "we will get to", "i'll get to",
    "we'll return to", "we will return to", "i'll return to",
    "we'll talk about", "we'll hear more", "we'll find out",
    "we'll look at", "i'll tell you about", "i'll explain",
    "stay tuned", "coming up later", "later in the series", "later this season",
    "in a moment we'll", "but that's another story", "that's a story for another",
    "for another day", "another time",
)

MAX_SHOWN = 12                       # mentions in the list
MAX_PER_PART = 3
MAX_PARTS_MENTIONED = 5              # the package's Mentioned list
REGULARS_AFTER = 3                   # a name in every one of 3+ earlier parts: left out
TOPIC_LETTERS = 6
TOPIC_TIMES = 3

_STOP = set("""a an the and or but so to of in on at by for with from into onto over under
this that these those it its is are was were be been being he she they them his her their
our we you your i me my mine us not no yes do does did done have has had will would can
could should shall may might must just very really then than there here what when where
which who whom whose why how all any some each every more most much many such only own same
other about after before again also back down even ever first last like make made said says
say still well way upon while because through though off out up one two now know going get
got gonna yeah okay right think thing things something someone nothing everything anything
people little always never another around without against between nobody somebody
episode episodes video videos chapter chapters part parts season series week later story
tell talk come came look find hear return explain tuned moment time today tonight""".split())
_COMMON_CAPS = set("""I I'm I'll I've I'd The A An And But So Then When Where What Who Why How
Yes No Oh Okay Well Now Here There This That These Those It It's He She They We You My Our
Your His Her Their Mr Mrs Ms Dr Monday Tuesday Wednesday Thursday Friday Saturday Sunday
January February March April May June July August September October November December
God OK""".split())


def promise_phrases() -> Tuple[str, ...]:
    """The plain promise phrases (one list, shared with C.18)."""
    return PROMISE_PHRASES


def _phrase_rx(phrase: str) -> str:
    return r"\b" + r"\s+".join(re.escape(w).replace("'", "['’]") for w in phrase.split()) \
        + r"\b"


PROMISE_RE = re.compile("|".join(_phrase_rx(p) for p in
                                 sorted(PROMISE_PHRASES, key=len, reverse=True)), re.I)


# ── Parts ────────────────────────────────────────────────────────────────

@dataclass
class Part:
    scope: Optional[str]
    chapter: Any
    number: int                       # its place in its manuscript, from 1
    text: str                         # as heard / read (cues and labels left out)
    when: Optional[date] = None       # the publish date, where set
    when_text: str = ""               # "1 Dec 2026"
    label: str = ""                   # "Episode 3 “The Lighthouse”" (+ " (The Fall)")
    short: str = ""                   # "Episode 3" (+ " of The Fall")
    series: bool = True               # this manuscript or an earlier book (promises)
    rank: int = 0                     # oldest first, within the series

    @property
    def chapter_id(self) -> str:
        return getattr(self.chapter, "id", "")


@dataclass
class Mention:
    part: Part
    subject: str                      # "Walt", "the lighthouse"
    sentence: str
    start: int = 0                    # where the sentence starts in ``part.text``


@dataclass
class Promise:
    part: Part
    sentence: str
    phrase: str = ""                  # the plain phrase found ("" for the model's)
    about: str = ""                   # what was promised (the model's words, or the keys)
    start: int = 0
    returned_in: Optional[Part] = None
    model: str = ""                   # the model's note: its name


@dataclass
class SaidBefore:
    scope: Optional[str] = None
    chapter_id: str = ""
    parts: List[Part] = field(default_factory=list)          # every earlier part, nearest first
    mentions: List[Mention] = field(default_factory=list)
    promises: List[Promise] = field(default_factory=list)    # open ones
    returned: List[Promise] = field(default_factory=list)    # returned to since

    @property
    def empty(self) -> bool:
        return not (self.mentions or self.promises)

    def mentioned_parts(self) -> List[Part]:
        """The earlier parts mentioned, most subjects in common first."""
        count: Dict[str, int] = {}
        first: Dict[str, Part] = {}
        for m in self.mentions:
            count[m.part.chapter_id] = count.get(m.part.chapter_id, 0) + 1
            first.setdefault(m.part.chapter_id, m.part)
        return sorted(first.values(), key=lambda p: -count[p.chapter_id])


def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


def _text_of(project: Any, scope: Optional[str], ch: Any) -> str:
    from src.ai import adaptation
    from src.data import script_marks as sm
    from src.models import project_kind as pk
    raw = adaptation.text_of(project, ch)
    try:
        with pk.as_manuscript(project, scope):
            return sm.spoken_text(project, raw)
    except Exception:
        return raw


def heard(project: Any, scope: Optional[str], text: str) -> str:
    """The part's own text as heard (cues, headings and labels left out)."""
    from src.data import script_marks as sm
    from src.models import project_kind as pk
    try:
        with pk.as_manuscript(project, scope):
            return sm.spoken_text(project, text or "")
    except Exception:
        return text or ""


def _date_of(project: Any, scope: Optional[str], chapter_id: str) -> Tuple[Optional[date], str]:
    from src.data import series_status as ss
    from src.models import project_kind as pk
    try:
        with pk.as_manuscript(project, scope):
            typed = ss.publish_date(project, chapter_id)
    except Exception:
        typed = ""
    d = ss.parse_date(typed) if typed else None
    return d, (ss.short_date(typed) if d else "")


def _labels(project: Any, scope: Optional[str], ch: Any, number: int,
            other: bool) -> Tuple[str, str]:
    from src.models import project_kind as pk
    with pk.as_manuscript(project, scope):
        word = pk.word(project, "chapter", capital=True)
    title = _s(getattr(ch, "title", ""))
    where = ""
    if other:
        try:
            where = project.scope_label(scope) or ""
        except Exception:
            where = ""
    label = f"{word} {number}" + (f" “{title}”" if title else "") + (f" ({where})" if where
                                                                       else "")
    short = f"{word} {number}" + (f" of {where}" if where else "")
    return label, short


def is_novel(project: Any, scope: Optional[str]) -> bool:
    from src.models import project_kind as pk
    try:
        return pk.kind_of(project, scope) == pk.NOVEL
    except Exception:
        return True


def _earlier_books(project: Any, scope: Optional[str]) -> List[Optional[str]]:
    try:
        from src.data import book_order
        return book_order.earlier(project, scope)
    except Exception:
        return []


def _later_books(project: Any, scope: Optional[str]) -> List[Optional[str]]:
    try:
        from src.data import book_order
        return book_order.later(project, scope)
    except Exception:
        return []


def offered(project: Any, scope: Optional[str], chapter: Any) -> bool:
    """Whether Said before is offered on this part: any part before it in
    its manuscript (or an earlier book); a Novel's only in a later book of
    a series, where From the earlier books already shows (G.16)."""
    if project is None or chapter is None:
        return False
    if is_novel(project, scope):
        return bool(_earlier_books(project, scope))
    try:
        ms = project.get_manuscript_for(scope)
        ids = [c.id for c in getattr(ms, "chapters", None) or []]
    except Exception:
        ids = []
    cid = getattr(chapter, "id", "")
    if cid in ids and ids.index(cid) > 0:
        return True
    if _earlier_books(project, scope):
        return True
    when, _t = _date_of(project, scope, cid)
    return when is not None and _others_dated(project, scope)


def _others_dated(project: Any, scope: Optional[str]) -> bool:
    try:
        from src.data import series_status as ss
        for s, ms in project.iter_manuscripts():
            s = s or None
            if s == scope:
                continue
            for ch in getattr(ms, "chapters", None) or []:
                if _date_of(project, s, ch.id)[0] is not None:
                    return True
    except Exception:
        pass
    return False


def earlier_parts(project: Any, scope: Optional[str], chapter: Any) -> List[Part]:
    """Every part before this one (nearest first): earlier in its own
    manuscript, every part of an earlier book, and another manuscript's
    parts dated before this one. Where both are dated, the date decides."""
    if project is None or chapter is None:
        return []
    cid = getattr(chapter, "id", "")
    mine, _t = _date_of(project, scope, cid)
    books = _earlier_books(project, scope)
    later = set(_later_books(project, scope))
    series: List[Part] = []

    def add(s: Optional[str], ch: Any, number: int, into: List[Part], other: bool,
            in_series: bool) -> None:
        when, when_text = _date_of(project, s, ch.id)
        if mine is not None and when is not None and when > mine:
            return                                     # dated after this part
        label, short = _labels(project, s, ch, number, other)
        into.append(Part(s, ch, number, _text_of(project, s, ch), when, when_text, label,
                         short, in_series))

    for s in books:                                    # the earlier books, in order
        ms = project.get_manuscript_for(s)
        for i, ch in enumerate(getattr(ms, "chapters", None) or [], 1):
            add(s, ch, i, series, True, True)
    if not is_novel(project, scope) or books:
        ms = project.get_manuscript_for(scope)
        for i, ch in enumerate(getattr(ms, "chapters", None) or [], 1):
            if ch.id == cid:
                break
            add(scope, ch, i, series, False, True)
    for i, p in enumerate(series):
        p.rank = i
    others: List[Part] = []
    if mine is not None:                               # another format, dated before
        try:
            manuscripts = [s or None for s, _m in project.iter_manuscripts()]
        except Exception:
            manuscripts = []
        for s in manuscripts:
            if s == scope or s in books or s in later:
                continue
            ms = project.get_manuscript_for(s)
            for i, ch in enumerate(getattr(ms, "chapters", None) or [], 1):
                when, _w = _date_of(project, s, ch.id)
                if when is not None and when < mine:
                    add(s, ch, i, others, True, False)
        others.sort(key=lambda p: p.when, reverse=True)
    return list(reversed(series)) + others


# ── Subjects ─────────────────────────────────────────────────────────────

def _sentences(text: str) -> List[Tuple[int, str]]:
    out = []
    for m in re.finditer(r"[^.!?…\n]+(?:[.!?…]+[\"”’)]*|\n|$)", text or ""):
        s = m.group(0).strip()
        if len(s) > 2:
            out.append((m.start() + (len(m.group(0)) - len(m.group(0).lstrip())), s))
    return out


def _alias_rx(alias: str) -> "re.Pattern[str]":
    words = [re.escape(w) for w in alias.split()]
    return re.compile(r"(?<![\w’'])" + r"\s+".join(words) + r"(?:['’]s)?(?![\w])", re.I)


def _says(text: str, aliases: Iterable[str]) -> bool:
    return any(_alias_rx(a).search(text or "") for a in aliases if a)


_OPENER_RX = re.compile(r"(?:^|(?<=[.!?…]\s)|(?<=[.!?…][\"”’']\s)|(?<=\n))"
                        r"[\"“]?([A-Z][a-z’']+(?: [A-Z][a-z’']+)*)(?=[\s,;:.!?’'”])", re.M)


def _names_in(text: str) -> List[str]:
    """Names capitalised inside a sentence ("the Harbour Light", "Walt"),
    and (G.19) a name that opens a sentence ("Calder took the stand") when
    the text never has it in small letters, so "Rain fell" and "Then she
    …" are not names."""
    text = text or ""
    out: Dict[str, int] = {}
    for m in re.finditer(r"(?<=[a-z,;:] )([A-Z][a-z’']+(?: [A-Z][a-z’']+)*)", text):
        w = m.group(1).replace("’", "'")
        w = re.sub(r"'s$", "", w)
        if w in _COMMON_CAPS or w.lower() in _STOP or len(w) < 3:
            continue
        out[w] = out.get(w, 0) + 1
    lower = None
    for m in _OPENER_RX.finditer(text):
        w = re.sub(r"'s$", "", m.group(1).replace("’", "'"))
        if w in out or w in _COMMON_CAPS or len(w) < 3:
            continue
        first = w.split()[0]
        if first.lower() in _STOP or first in _COMMON_CAPS or first.lower().endswith(("ly", "ing")):
            continue
        if lower is None:
            lower = set(re.findall(r"\b[a-z][a-z’']+", text))
        if first.lower() in lower:
            continue
        out[w] = out.get(w, 0) + 1
    return list(out)


def _topics(text: str) -> List[str]:
    counts: Dict[str, int] = {}
    for w in re.findall(r"[a-z][a-z’'-]+", text or ""):
        low = w.replace("’", "'").strip("'-")
        if len(low) < TOPIC_LETTERS or low in _STOP:
            continue
        counts[low] = counts.get(low, 0) + 1
    return [w for w, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
            if n >= TOPIC_TIMES][:8]


def subjects(project: Any, scope: Optional[str], text: str) -> List[Tuple[str, List[str]]]:
    """[(subject, its aliases)] this part says: people, places, the style
    sheet's subjects and story memory's names, the names and topics in it."""
    found: List[Tuple[str, List[str]]] = []
    seen: set = set()

    def offer(subject: str, aliases: Sequence[str]) -> None:
        subject = _s(subject)
        aliases = [a for a in dict.fromkeys(_s(a) for a in aliases) if len(a) > 2]
        key = subject.lower()
        if not subject or key in seen or not aliases:
            return
        hit = [a for a in aliases if _says(text, [a])]
        if not hit:
            return
        seen.add(key)
        seen.update(a.lower() for a in aliases)
        found.append((subject, aliases))

    for c in getattr(project, "characters", None) or []:
        full = _s(getattr(c, "name", ""))
        if not full:
            continue
        parts = [w for w in re.findall(r"[A-Z][A-Za-z'’-]+", full)
                 if len(w) > 2 and w not in _COMMON_CAPS]
        offer(full, [full] + parts)
    try:
        for place in getattr(getattr(project, "worldbuilding", None), "places", None) or []:
            offer(getattr(place, "name", ""), [getattr(place, "name", "")])
    except Exception:
        pass
    for subject in _ledger_subjects(project, scope):
        bare = re.sub(r"^(?:the|a|an)\s+", "", subject, flags=re.I)
        offer(subject, [subject, bare] if len(bare) >= 4 else [subject])
    try:
        from src.ai import story_memory
        for e in story_memory.entries(project):
            for n in _names_in(" " + e.text):
                offer(n, [n])
    except Exception:
        pass
    for n in _names_in(text):
        offer(n, [n])
    for t in _topics(text):
        if t not in seen:
            offer(t, [t])
    return found


def _ledger_subjects(project: Any, scope: Optional[str]) -> List[str]:
    """The style sheet's subjects (no timeline), from the readiness file
    through ``story_ledger`` (nothing is read again or sent)."""
    out: List[str] = []
    try:
        from src.ai import story_ledger
        from src.data import readiness_state as rs
        if not getattr(project, "project_path", ""):
            return []
        stored = rs.load(project).get(story_ledger.KEY, {})
        if not isinstance(stored, dict):
            return []
        for per_ms in stored.values():
            if not isinstance(per_ms, dict):
                continue
            for entry in per_ms.values():
                for f in (entry or {}).get("facts", []) if isinstance(entry, dict) else []:
                    if isinstance(f, dict) and f.get("subject") and not f.get("removed") \
                            and not story_ledger.is_timeline(f):
                        out.append(_s(f["subject"]))
    except Exception:
        return []
    return list(dict.fromkeys(out))


# ── Said before ──────────────────────────────────────────────────────────

def said_before(project: Any, scope: Optional[str], chapter: Any, text: str) -> SaidBefore:
    """What the earlier parts said about this part's subjects, and the
    promises still open (no model)."""
    out = SaidBefore(scope=scope, chapter_id=getattr(chapter, "id", ""))
    if not offered(project, scope, chapter):
        return out
    parts = earlier_parts(project, scope, chapter)
    out.parts = parts
    if not parts:
        return out
    now = heard(project, scope, text)
    subs = subjects(project, scope, now)
    if len(parts) >= REGULARS_AFTER:                       # the regulars say nothing
        subs = [(s, a) for s, a in subs if not all(_says(p.text, a) for p in parts)]
    per_part: Dict[str, int] = {}
    for p in parts:
        sentences = _sentences(p.text)
        for subject, aliases in subs:
            if len(out.mentions) >= MAX_SHOWN or per_part.get(p.chapter_id, 0) >= MAX_PER_PART:
                break
            rxs = [_alias_rx(a) for a in aliases]
            hit = next(((at, s) for at, s in sentences if any(r.search(s) for r in rxs)), None)
            if hit is not None:
                out.mentions.append(Mention(p, subject, hit[1], hit[0]))
                per_part[p.chapter_id] = per_part.get(p.chapter_id, 0) + 1
    out.promises, out.returned = plain_promises(project, parts, now)
    return out


_STOP_KEYS: set = set()


def _keys(text: str) -> set:
    from src.ai import plan_match
    if not _STOP_KEYS:
        _STOP_KEYS.update(plan_match._key(w) for w in _STOP)
    return {k for k in plan_match._keys(text) if k not in _STOP_KEYS}


def _about(sentence: str, before: str, known: Sequence[str] = ()
           ) -> Tuple[List[str], set, List[str]]:
    """(names, distinctive word keys, those words) of what a promise is
    about: its own sentence's, else the sentence before's ("More on that
    later.")."""
    for words in (sentence, before):
        words = PROMISE_RE.sub(" ", words or "")
        names = [n for n in _names_in(" " + words) if n not in _COMMON_CAPS]
        names += [n for n in known if n not in names and _says(words, [n])]
        keys = _keys(words)
        if names or keys:
            shown = [w for w in dict.fromkeys(re.findall(r"[A-Za-z][A-Za-z’'-]{3,}", words))
                     if w.lower() not in _STOP and w not in _COMMON_CAPS]
            return names, keys, shown
    return [], set(), []


def _returns(text: str, names: List[str], keys: set) -> bool:
    if names and _says(text, names):
        return True
    if not keys:
        return False
    theirs = _keys(text)
    need = min(2, len(keys))
    return len(keys & theirs) >= need


def _known_names(project: Any) -> List[str]:
    out: List[str] = []
    for c in getattr(project, "characters", None) or []:
        full = _s(getattr(c, "name", ""))
        if full:
            out.append(full)
            out += [w for w in re.findall(r"[A-Z][A-Za-z'’-]+", full)
                    if len(w) > 2 and w not in _COMMON_CAPS]
    try:
        for place in getattr(getattr(project, "worldbuilding", None), "places", None) or []:
            if _s(getattr(place, "name", "")):
                out.append(_s(place.name))
    except Exception:
        pass
    return list(dict.fromkeys(out))


def plain_promises(project: Any, parts: List[Part], now: str
                   ) -> Tuple[List[Promise], List[Promise]]:
    """(open, returned to) promise phrases in the series' earlier parts."""
    series = sorted((p for p in parts if p.series), key=lambda p: p.rank)
    known = _known_names(project)
    open_, back = [], []
    for i, p in enumerate(series):
        sentences = _sentences(p.text)
        for j, (at, sentence) in enumerate(sentences):
            m = PROMISE_RE.search(sentence)
            if not m:
                continue
            before = sentences[j - 1][1] if j else ""
            names, keys, shown = _about(sentence, before, known)
            promise = Promise(p, sentence, m.group(0).lower(),
                              ", ".join(names) or ", ".join(shown[:4]), at)
            after = series[i + 1:]
            hit = None
            if names or keys:
                hit = next((q for q in after if _returns(q.text, names, keys)), None)
                if hit is None and _returns(now, names, keys):
                    hit = Part(None, None, 0, "", label="this one", short="this one")
            promise.returned_in = hit
            (back if hit is not None else open_).append(promise)
    open_.reverse()                                        # the nearest first
    return open_, back


# C.18 (Setups and payoffs) reads a passage with the same rules: public names
# for the scans above, no second copy.
sentences = _sentences
names_in = _names_in
says = _says
alias_rx = _alias_rx
distinctive_keys = _keys
about = _about
returns = _returns
known_names = _known_names
labels = _labels
date_of = _date_of
earlier_books = _earlier_books
later_books = _later_books
text_of = _text_of


def callback_mark(m: Mention) -> str:
    """"[callback: Episode 3, the lighthouse]" for the writer to word."""
    return f"[callback: {m.part.short}, {m.subject}]"


def insertion(text: str, at: int, mark: str) -> Tuple[int, int, str]:
    """(start, end, replacement) that puts ``mark`` at ``at`` in ``text``
    without replacing anything: a letter either side is taken into the span
    and put back with a space, so the reminder never runs into a word."""
    at = max(0, min(at, len(text)))
    start, end = at, at
    left, right = "", ""
    if at > 0 and not text[at - 1].isspace():
        start, left = at - 1, text[at - 1] + " "
    if at < len(text) and text[at].isalnum():
        end, right = at + 1, " " + text[at]
    return start, end, f"{left}{mark}{right}"


# ── For the package (F.11): Mentioned ───────────────────────────────────

def mentioned(project: Any, scope: Optional[str], chapter: Any, text: str) -> List[str]:
    """"Episode 3 “The Lighthouse”: https://…" for each earlier part this one
    mentions (its link from the series page, else a [bracketed] prompt)."""
    if project is None or chapter is None:
        return []
    try:
        said = said_before(project, scope, chapter, text)
    except Exception as e:
        print(f"[callbacks] {e}")
        return []
    from src.data import series_status as ss
    out = []
    for p in said.mentioned_parts()[:MAX_PARTS_MENTIONED]:
        link = ""
        try:
            link = ss.link(project, p.chapter_id)
        except Exception:
            pass
        out.append(f"- {p.label}: {link or '[link]'}")
    return out


def mentioned_block(project: Any, scope: Optional[str], chapter: Any, text: str) -> str:
    lines = mentioned(project, scope, chapter, text)
    return ("Mentioned\n" + "\n".join(lines)) if lines else ""


# ── With the writer's model ─────────────────────────────────────────────

from src.ai.prompt_standard import register as _register   # S.17: in the bank, where written

SYSTEM = _register("reading.promises", (
    "You help the maker of a series keep the promises made to the audience. You only "
    "report promises whose exact words are in the text you are given. You never "
    "invent."))
MAX_TOKENS = 500
_PART_CHARS, _PART_CHARS_LOCAL = 5000, 1800
_MAX_PARTS, _MAX_PARTS_LOCAL = 8, 4


def build_prompt(parts: List[Part], now: str, what: str, local: bool = False,
                 cap: Optional[int] = -1) -> str:
    """The earlier parts (oldest first) and this one; one line per open promise.
    ``cap``: the characters of each part (-1: the old 5,000 or 1,800; None:
    whole, X.10, fitted to the model by ``promises_fit``)."""
    if cap == -1:
        cap = _PART_CHARS_LOCAL if local else _PART_CHARS
    chosen = sorted(parts, key=lambda p: p.rank)[-(_MAX_PARTS_LOCAL if local else _MAX_PARTS):]
    blocks = [f"PART {i} ({p.short}):\n{p.text[:cap]}" for i, p in enumerate(chosen, 1)]
    return ("Below are the earlier " + what + " of a series, oldest first, then the one being "
            "written now.\n\n" + "\n\n".join(blocks)
            + f"\n\nNOW (the one being written):\n{(now or '')[:cap]}\n\n"
            "List each promise made to the audience in an earlier part (\"in a later episode "
            "we'll…\", \"we'll come back to the lighthouse\", a question the host says will be "
            "answered) that NO later part, up to and including NOW, has returned to. One line "
            "each:\nPROMISE | <part number> | \"<the exact words from that part>\" | <what "
            "was promised, in a few words>\nIf every promise was kept, or there are none, "
            "answer NONE.")


def parse_reply(reply: str, parts: List[Part], local: bool = False) -> List[Promise]:
    chosen = sorted(parts, key=lambda p: p.rank)[-(_MAX_PARTS_LOCAL if local else _MAX_PARTS):]
    out: List[Promise] = []
    for line in (reply or "").splitlines():
        bits = [b.strip() for b in line.strip().lstrip("-*• ").split("|")]
        if len(bits) < 4 or bits[0].upper() != "PROMISE":
            continue
        try:
            n = int(re.sub(r"\D", "", bits[1]) or 0)
        except ValueError:
            continue
        if not 1 <= n <= len(chosen):
            continue
        part = chosen[n - 1]
        quote = bits[2].strip().strip("\"“”'")
        at = _find(part.text, quote)
        if at is None or len(quote) < 8:
            continue                                     # not in the part: dropped
        sentence = next((s for a, s in _sentences(part.text) if a <= at < a + len(s) + 1),
                        quote)
        out.append(Promise(part, sentence, "", _s(bits[3])[:160], at))
    return out


def _find(text: str, quote: str) -> Optional[int]:
    norm = lambda t: re.sub(r"\s+", " ", t.replace("’", "'").replace("“", '"')
                            .replace("”", '"')).lower()
    t, q = norm(text), norm(quote)
    i = t.find(q)
    return i if i >= 0 and q else None


def ask_model(llm: Any, project: Any, said: SaidBefore, now: str) -> List[Promise]:
    """Worker-thread work: the model's open promises (raises when it fails).
    Only the parts' own text is sent."""
    from src.ai import submission_package as sp
    from src.data import answer_scores
    from src.models import project_kind as pk
    series = [p for p in said.parts if p.series]
    if llm is None:
        raise RuntimeError("no model is set up")
    if not series:
        return []
    local = sp._is_local(llm)
    with pk.as_manuscript(project, said.scope):
        what = pk.word(project, "chapter", plural=True)
    from src.ai import reading_kind as rk          # S.17: from the bank, the house rules once
    system = rk.system("reading.promises", SYSTEM, llm, project, rk.LINES)
    from src.ai import promises_fit                # X.10 (B5): each part's opening and close
    if promises_fit.OLD_WAY:
        prompt, chosen, read, tokens = build_prompt(series, now, what, local), series, "", \
            MAX_TOKENS
    else:
        prompt, chosen, read, tokens = promises_fit.fit(llm, series, now, what, local,
                                                        system=system)
    from src.ai import check_room
    reply = sp.generate(llm, prompt, tokens, system=system)
    name = answer_scores.model_name(llm) or "model"
    found = parse_reply(reply, chosen, local)
    if not found and "NONE" not in reply.upper():
        raise RuntimeError(check_room.with_line("the model's reply could not be read",
                                                check_room.read_line(read)))
    for p in found:
        p.model = name
    return promises_fit.Found(found, read=check_room.read_line(read))
