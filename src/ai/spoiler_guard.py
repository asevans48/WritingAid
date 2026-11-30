"""The spoiler guard (piece G.12).

In a hybrid project (G.1) the parts of different manuscripts come out on
their own dates (F.13's Publish date; an article's is its package's). A
fact first told in a part that comes out **later**, stated in a part of
another manuscript that comes out **earlier**, gives it away. The guard
notes it on the earlier part:

    Gives away “Mara is the captain's daughter” (“The Reveal” (Night
    Shift), out 3 March 2026) on 12 January 2026.

* **The facts** are the style sheet's (``story_ledger``): what the model
  recorded each part establishes, with the words that establish it, as the
  writer kept, reworded or removed them. The guard itself uses no model: a
  part *states* a fact when one of its sentences holds the fact's subject
  and most of its words, or most of the words that establish it.
* **First told** in its own manuscript: the earliest dated part of that
  manuscript that states it. Within one manuscript the order is its own
  (a chapter may foreshadow a later one); only a part of another
  manuscript, dated before that, is noted.
* **Dates are needed.** With fewer than two manuscripts with dated parts,
  or no date on the part shown, the guard says what it needs and does
  nothing. The facts come from the model's story read: with none recorded
  yet it says so.
* **Answers:** Meant, Fix, or Not a spoiler. Meant and Not a spoiler are
  remembered (``intentional.store``, the store Not a problem uses) so the
  note does not come back; every answer is counted (M.2: Fix and Meant as
  right, Not a spoiler as not right) under ``across:spoiler``.

Notes, never counted against readiness. No Qt.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import date
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

CHECK = "across:spoiler"
KEY = "spoiler"
_VERBS = set("""is was are were has had have can cannot can't could will would never always
owns owned knows knew loves loved hates hated lives lived died dies works worked fears
feared wants wanted keeps kept leaves left plans planned""".split())


@dataclass
class Spoiler:
    chapter_id: str            # the earlier part, where the note is shown
    start: int
    end: int
    quote: str                 # the sentence here that states it
    fact: Dict[str, Any]       # the style sheet's fact (its part: ``chapter_id``)
    told_in: str               # the part of its manuscript that first tells it
    told_on: date
    here_on: date
    message: str

    @property
    def key(self) -> str:
        return (f"{KEY}:{self.chapter_id}:{self.fact.get('chapter_id', '')}:"
                f"{str(self.fact.get('quote', ''))[:40].lower()}")


# ── Words ─────────────────────────────────────────────────────────────

def _content(text: str) -> List[str]:
    from src.utils import pair_checks as pc
    out = []
    for w in re.findall(r"[A-Za-z][A-Za-z'’-]*", text or ""):
        low = w.lower()
        if len(low) < 3 or low in pc._STOP:
            continue
        out.append(pc._stem(w))
    return out


def fact_words(fact: Dict[str, Any]) -> Tuple[Set[str], Set[str], Set[str]]:
    """(the subject's words, the fact's, the words that establish it)."""
    return (set(_content(str(fact.get("subject", "")))),
            set(_content(str(fact.get("fact", "")))),
            set(_content(str(fact.get("quote", "")))))


def _need(n: int) -> int:
    return n if n <= 2 else math.ceil(2 * n / 3)


def states(fact: Dict[str, Any], sentence_words: Set[str]) -> bool:
    """Does a sentence (its content words) state the fact?"""
    subject, said, quote = fact_words(fact)
    said -= subject
    if subject and subject <= sentence_words and said \
            and len(said & sentence_words) >= _need(len(said)):
        return True
    return len(quote) >= 4 and len(quote & sentence_words) >= math.ceil(0.75 * len(quote))


def _sentences(text: str) -> List[Tuple[int, int, Set[str]]]:
    from src.utils import pair_checks as pc
    return [(s, e, set(_content(text[s:e]))) for s, e in pc.sentences(text or "")]


def stating(fact: Dict[str, Any], text: str,
            read: Optional[List[Tuple[int, int, Set[str]]]] = None) -> Optional[Tuple[int, int]]:
    """Where ``text`` states the fact (its first sentence that does), or None."""
    for s, e, words in (read if read is not None else _sentences(text)):
        if states(fact, words):
            return s, e
    return None


def fact_text(fact: Dict[str, Any]) -> str:
    """"Mara is the captain's daughter" (or "Mara: grey eyes")."""
    subject = str(fact.get("subject", "")).strip()
    said = str(fact.get("fact", "")).strip().rstrip(".")
    first = said.split(" ", 1)[0].lower() if said else ""
    if not subject or said.lower().startswith(subject.lower()):
        return said or subject
    return f"{subject} {said}" if first in _VERBS else f"{subject}: {said}"


# ── Dates ─────────────────────────────────────────────────────────────

def dates(project: Any) -> Dict[str, Tuple[Optional[str], date]]:
    """{chapter id: (its manuscript's scope, its publish date)} for every
    dated part (F.13's dates, read as G.15's calendar reads them)."""
    from src.data import release_calendar as rc
    return {r.chapter_id: (r.scope, r.when) for r in rc.rows(project) if r.when is not None}


def needs(project: Any) -> str:
    """What the guard needs before it can say anything ("" when it has it).
    Only for a hybrid project (else ""; G.16: not for a series of one kind)."""
    from src.ai import canon_across
    if not canon_across.hybrid(project):
        return ""
    dated = dates(project)
    if len({scope for scope, _d in dated.values()}) < 2:
        from src.models import project_kind as pk
        many = pk.word(project, "manuscript", plural=True).lower()
        return ("The spoiler guard needs publish dates: set them on the series page "
                f"(Publish date) for the parts of at least two of the project's {many}, "
                "and it notes a part that gives away what another tells later.")
    return ""


def long(d: date) -> str:
    from src.data import series_status as ss
    return ss.long_date(d)


# ── The guard ─────────────────────────────────────────────────────────

def notes_for(project: Any, chapter_id: str, text: Optional[str] = None) -> List[Spoiler]:
    """The facts this part gives away before their own manuscript tells
    them. ``text``: the part's live text (else as stored)."""
    from src.ai import canon_across
    if not chapter_id or not canon_across.hybrid(project) or needs(project):
        return []
    dated = dates(project)
    here = dated.get(chapter_id)
    if here is None:
        return []
    scope, on = here
    try:
        _s, ch = project.find_chapter_with_scope(chapter_id)
    except Exception:
        ch = None
    if ch is None:
        return []
    body = (ch.content or "") if text is None else text
    spoken = canon_across._spoken(project, scope, body)
    read = _sentences(spoken)
    from src.ai import story_ledger
    out: List[Spoiler] = []
    seen: Set[str] = set()
    texts: Dict[str, List[Tuple[int, int, Set[str]]]] = {}
    for fact in canon_across.other_facts(project, scope, every=True):
        if story_ledger.is_timeline(fact):
            continue
        where = stating(fact, body, read)
        if where is None:
            continue
        first = _first_told(project, fact, dated, texts)
        if first is None or first[1] <= on:
            continue
        told_in, told_on = first
        s, e = where
        s += len(spoken[s:e]) - len(spoken[s:e].lstrip())    # a speaker's label left out
        quote = body[s:e].strip()
        spoiler = Spoiler(chapter_id, s, s + len(body[s:e].rstrip()), quote, fact, told_in,
                          told_on, on,
                          f"Gives away “{fact_text(fact)}” "
                          f"({canon_across.part_name(project, told_in)}, out {long(told_on)}) "
                          f"on {long(on)}.")
        if spoiler.key in seen:
            continue
        seen.add(spoiler.key)
        out.append(spoiler)
    return out


def _read_part(project: Any, chapter_id: str,
               texts: Dict[str, List[Tuple[int, int, Set[str]]]]):
    if chapter_id not in texts:
        from src.ai import canon_across
        try:
            scope, ch = project.find_chapter_with_scope(chapter_id)
        except Exception:
            scope, ch = None, None
        body = (getattr(ch, "content", "") or "") if ch is not None else ""
        texts[chapter_id] = _sentences(canon_across._spoken(project, scope, body))
    return texts[chapter_id]


def _first_told(project: Any, fact: Dict[str, Any], dated: Dict[str, Tuple[Any, date]],
                texts) -> Optional[Tuple[str, date]]:
    """The earliest dated part of the fact's own manuscript that states it."""
    scope = fact.get("scope")
    best: Optional[Tuple[str, date]] = None
    for cid, (s, d) in dated.items():
        if s != scope or (best is not None and d >= best[1]):
            continue
        if cid == fact.get("chapter_id") or stating(fact, "", _read_part(project, cid, texts)):
            best = (cid, d)
    return best

