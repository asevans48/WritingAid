"""One canon across formats (piece G.12).

In a project whose manuscripts tell one story in more than one form (a
novel, its podcast, its video series: G.1's hybrid project), the episode and
the chapter must agree. Two readings do it:

* **The model's story read sees the other formats' facts.** Each chapter of
  one manuscript is already read against the facts recorded from its own
  earlier chapters (the style sheet, ``story_ledger``). In a hybrid project
  it is also shown the facts recorded in the project's *other* manuscripts:
  every fact of a part it is **Adapted from** (or adapted as, G.2), and the
  facts about the people and things it mentions. Each fact is labelled with
  the part and manuscript it came from, so a contradiction the model finds
  says where ("In “The Pier” (Night Shift): …"). Those findings are the
  model's **notes** (``CheckResult.notes``): shown under Continuity with both
  places to go to, never counted against readiness (decision 3: a model's
  judgement is a note until scored at four in five, M.2,
  ``model:contradiction|<model>``).
* **A part and its source, read against each other without a model**
  (``pair_notes``): a number, a date, a season, the time of day or a name
  told differently (``src/utils/pair_checks.py``). Also notes.

A project of one manuscript, or of several of one kind with no Adapted
from links, is read exactly as before: nothing is added to a prompt, and
``key`` is "" so every cache key is the same.

**A series in reading order (G.16).** Once the writer puts the books in
order (``book_order``), a later book's parts are read against the earlier
books' facts the same way (and, in a hybrid project, no book against a
later one). With no order set nothing here changes.

No Qt.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

MAX_OTHER = 20               # facts from other manuscripts shown for one chapter
MAX_OTHER_COMPACT = 8        # on-device models
NOTE = "contradiction"       # the model's note, as M.2 scores it
PAIR_CHECK = "across:pair"   # the no-model comparison of a part and its source
KEY_MODEL = "across"         # the key prefix of the model's notes
KEY_PAIR = "pair"            # … of the no-model comparison's


def _hash(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8", "replace")).hexdigest()[:16]


# ── Does it apply ──────────────────────────────────────────────────────

def _manuscripts(project: Any) -> List[Tuple[Optional[str], Any]]:
    try:
        return [(s or None, ms) for s, ms in project.iter_manuscripts()
                if getattr(ms, "chapters", None)]
    except Exception:
        return []


def links(project: Any) -> List[Any]:
    try:
        from src.data import adapted_from as af
        return af.all_links(project)
    except Exception:
        return []


def hybrid(project: Any) -> bool:
    """A saved project with two or more manuscripts that have parts, whose
    kinds differ (G.1) or which have an Adapted from link (G.2). (What
    ``applies`` was before G.16; the spoiler guard reads only this.)"""
    if project is None or not getattr(project, "project_path", None):
        return False
    if len(_manuscripts(project)) < 2:
        return False
    try:
        from src.models import project_kind as pk
        if pk.mixed(project):
            return True
    except Exception:
        pass
    return bool(links(project))


def series(project: Any) -> bool:
    """G.16: the writer has put the books in reading order (the tree's
    Order in the series…), and two of them have parts."""
    if project is None or not getattr(project, "project_path", None):
        return False
    try:
        from src.data import book_order
        o = book_order.order(project)
    except Exception:
        return False
    if not o:
        return False
    have = {s for s, _ms in _manuscripts(project)}
    return sum(1 for s in o if s in have) >= 2


def applies(project: Any) -> bool:
    """One canon is read: a hybrid project (G.12), or a series in reading
    order (G.16, where a book is read against the earlier books' facts).
    With neither, nothing is added to any prompt or key."""
    return hybrid(project) or series(project)


def others(project: Any, scope: Optional[str]) -> List[Optional[str]]:
    """Whose facts ``scope``'s parts are read against: in a hybrid project
    every other manuscript (but a later book of the series, once an order
    is set); in a series of one kind, the earlier books only."""
    scope = scope or None
    ms = [s for s, _m in _manuscripts(project) if s != scope]
    try:
        from src.data import book_order
        later = set(book_order.later(project, scope))
        earlier = book_order.earlier(project, scope)
    except Exception:
        later, earlier = set(), []
    if hybrid(project):
        return [s for s in ms if s not in later]
    return [s for s in earlier if s in ms]


def earlier_only(project: Any, scope: Optional[str]) -> bool:
    """Every manuscript ``scope`` is read against is an earlier book (a
    series, not other formats): the words on screen and in the prompt say
    "the earlier books"."""
    try:
        from src.data import book_order
        earlier = set(book_order.earlier(project, scope))
    except Exception:
        return False
    found = others(project, scope)
    return bool(found) and all(s in earlier for s in found)


def against_words(project: Any, scope: Optional[str]) -> str:
    """"the project's other formats", or (G.16) "the earlier books" in the
    manuscript's own word ("the earlier seasons")."""
    if earlier_only(project, scope):
        from src.data import book_order
        return f"the earlier {book_order.word(project, scope, plural=True)}"
    return "the project's other formats"


# ── Names, in each manuscript's own words ─────────────────────────────

def part_name(project: Any, chapter_id: str) -> str:
    """"“The Pier” (Night Shift)": a part of another manuscript by its title
    (its own kind's word and number, "Chapter 2 of Night Shift", only when
    it has none), so a podcast's screen shows no novel word."""
    try:
        scope, ch = project.find_chapter_with_scope(chapter_id)
    except Exception:
        scope, ch = None, None
    if ch is None:
        return ""
    try:
        where = project.scope_label(scope) or ""
    except Exception:
        where = ""
    title = getattr(ch, "title", "") or ""
    if title:
        return f"“{title}” ({where})" if where else f"“{title}”"
    from src.models import project_kind as pk
    with pk.as_manuscript(project, scope):
        word = pk.word(project, "chapter", capital=True)
    number = getattr(ch, "number", 0) or 0
    return f"{word}{f' {number}' if number else ''} of {where}"


def this_word(project: Any, scope: Optional[str]) -> str:
    """"episode": the word for a part of ``scope``'s manuscript."""
    from src.models import project_kind as pk
    with pk.as_manuscript(project, scope):
        return pk.word(project, "chapter")


# ── The other manuscripts' facts ───────────────────────────────────────

def other_facts(project: Any, scope: Optional[str],
                every: bool = False) -> List[Dict[str, Any]]:
    """Every fact recorded in the project's other manuscripts (the writer's
    removals left out), each labelled with its part and manuscript. Only
    those ``others`` names (G.16: a series' earlier books), unless
    ``every`` (the spoiler guard, which looks for what is told later)."""
    from src.ai import story_ledger
    out: List[Dict[str, Any]] = []
    try:
        from src.data import book_order
        earlier = set(book_order.earlier(project, scope))
    except Exception:
        earlier = set()
    wanted = None if every else set(others(project, scope))
    for s, _ms in _manuscripts(project):
        if s == (scope or None) or (wanted is not None and s not in wanted):
            continue
        try:
            ledger = story_ledger.for_project(project, s)
            facts = ledger.all_facts()
        except Exception as e:
            print(f"[canon] could not read the facts of {s!r}: {e}")
            continue
        try:
            manuscript = project.scope_label(s) or ""
        except Exception:
            manuscript = ""
        for f in facts:
            out.append(dict(f, chapter=part_name(project, f["chapter_id"]) or f.get("chapter", ""),
                            scope=s, manuscript=manuscript, other=True,
                            **({"earlier": True} if s in earlier else {})))
    return out


def _pair_ids(project: Any, chapter_id: str) -> List[str]:
    out = []
    for l in links(project):
        if l.adaptation == chapter_id:
            out.append(l.source)
        elif l.source == chapter_id:
            out.append(l.adaptation)
    return out


def facts_for(project: Any, scope: Optional[str], chapter: Any, text: str,
              compact: bool = False) -> List[Dict[str, Any]]:
    """The other formats' facts this chapter is read against: every fact of
    the parts it is adapted from or as, then those about someone or
    something it mentions (most mentioned first); [] when this doesn't
    apply."""
    if not applies(project):
        return []
    facts = other_facts(project, scope)
    if not facts:
        return []
    from src.ai import story_ledger
    pair = set(_pair_ids(project, getattr(chapter, "id", "")))
    lower = (text or "").lower()
    cap = MAX_OTHER_COMPACT if compact else MAX_OTHER
    chosen = [i for i, f in enumerate(facts) if f.get("chapter_id") in pair][:cap]
    counts: Dict[str, int] = {}
    scored = []
    for i, f in enumerate(facts):
        if i in chosen or story_ledger.is_timeline(f):
            continue
        subject = str(f.get("subject", "")).strip().lower()
        if subject not in counts:
            counts[subject] = len(re.findall(r"(?<!\w)" + re.escape(subject) + r"(?!\w)",
                                             lower)) if subject else 0
        if counts[subject]:
            scored.append((-counts[subject], i))
    scored.sort()
    chosen += [i for _n, i in scored[:max(0, cap - len(chosen))]]
    return [facts[i] for i in sorted(chosen)]


def key(project: Any, scope: Optional[str], chapter: Any, text: str) -> str:
    """Part of the story checks' cache key: the other formats' facts this
    chapter is read against ("" when none, so a project of one manuscript
    keeps its keys)."""
    try:
        facts = facts_for(project, scope, chapter, text)
    except Exception as e:
        print(f"[canon] {e}")
        return ""
    if not facts:
        return ""
    from src.ai.story_ledger import line
    return "|across:" + _hash("\n".join(line(f) for f in facts))


# ── The model's findings become notes ──────────────────────────────────

def as_note(item: Any, finding: Dict[str, Any], model: str) -> Any:
    """The story read's finding against another format's fact, as a note."""
    other = finding.get("other") or {}
    item.key = f"{KEY_MODEL}:{(item.text or '')[:60].lower()}"
    item.verdict = ""
    item.other = {"chapter": str(other.get("chapter_id", "")),
                  "scope": other.get("scope"), "quote": str(finding.get("earlier", ""))[:240],
                  "model": model or ""}
    return item


# ── A part and its source, without a model ─────────────────────────────

@dataclass
class PairNote:
    chapter_id: str            # the adaptation (where the note is shown)
    source_id: str
    start: int
    end: int
    quote: str
    other: str                 # the words in the source
    other_start: int
    what: str
    message: str

    @property
    def key(self) -> str:
        return f"{KEY_PAIR}:{self.source_id}:{self.what}:{self.quote.lower()[:40]}"


def _spoken(project: Any, scope: Optional[str], text: str) -> str:
    """The text the comparison reads: a script's cues, labels and headings
    blanked (same length, so offsets still point at the same words)."""
    from src.data import script_marks
    from src.models import project_kind as pk
    with pk.as_manuscript(project, scope):
        return script_marks.mask(project, text)


def pair_notes(project: Any, chapter_id: str, text: Optional[str] = None) -> List[PairNote]:
    """What this part tells differently from each part it is adapted from.
    ``text``: the part's live text (else as stored)."""
    if not applies(project):
        return []
    from src.data import adapted_from as af
    from src.utils import pair_checks as pc
    try:
        scope, ch = project.find_chapter_with_scope(chapter_id)
    except Exception:
        return []
    if ch is None:
        return []
    here_text = (ch.content or "") if text is None else text
    here = _spoken(project, scope, here_text)
    known = pc.known_names(project)
    word = this_word(project, scope)
    out: List[PairNote] = []
    for l in links(project):
        if l.adaptation != chapter_id:
            continue
        s_scope, _src = project.find_chapter_with_scope(l.source)
        there_text = af.text_of(project, l.source)
        there = _spoken(project, s_scope, there_text)
        name = part_name(project, l.source)
        for d in pc.find(here, there, known):
            quote = here_text[d.start:d.end]
            other = there_text[d.other_start:d.other_start + len(d.other)]
            out.append(PairNote(chapter_id, l.source, d.start, d.end, quote, other,
                                d.other_start, d.what,
                                f"{name} says “{other}”; this {word} says “{quote}” "
                                f"({pc.describe(d)}). Which is right?"))
    return out
