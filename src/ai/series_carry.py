"""Carried over from the earlier books (piece G.16).

When the writer opens a chapter of a later book of a series (the books put
in reading order, ``book_order``), the Companion's Details (Where you left
off) offers **From the earlier books**: what the next book starts from.
Read from what the app already holds, **no model**:

* **People:** for each character the earlier books' style sheets recorded
  facts about (``story_ledger``, the writer's rewordings and removals as
  they are), where they were last seen (the last part that names them),
  the latest facts about them, and how they changed in the model's stored
  reverse outline (``chapter_digest``, only when one was already made: no
  request is sent).
* **Open threads:** the plot's subplots still active, its tensions not
  resolved, and each chapter subplot note whose last status in the earlier
  books is not resolved.
* **Fixed so far:** the story memory (the writer's decisions, pinned
  first), then the earlier books' other facts (places, things, the
  timeline), the latest for each subject.

Each line says where it comes from (the part by its title and its
manuscript). Nothing is stored. A manuscript with no earlier books (no
order set, the first book, one not in the series) gets an empty ``Carry``.

No Qt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

MAX_FACTS_PER_PERSON = 3
MAX_CHANGES_PER_PERSON = 2
MAX_FIXED = 24
MAX_TIMELINE = 6
MAX_MEMORY = 12


@dataclass
class Line:
    text: str
    where: str = ""              # "“The Pier” (Night Shift)"
    chapter_id: str = ""
    scope: Optional[str] = None
    quote: str = ""


@dataclass
class Carry:
    books: List[Optional[str]] = field(default_factory=list)      # the earlier books, in order
    people: List[Tuple[str, List[Line]]] = field(default_factory=list)
    threads: List[Line] = field(default_factory=list)
    fixed: List[Line] = field(default_factory=list)

    @property
    def empty(self) -> bool:
        return not (self.people or self.threads or self.fixed)


def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


def _first_sentence(text: str, cap: int = 160) -> str:
    t = _s(text)
    m = re.match(r"(.+?[.!?])(\s|$)", t)
    t = m.group(1) if m else t
    return t if len(t) <= cap else t[:cap - 1].rstrip() + "…"


def scope_of(project: Any, chapter: Any) -> Optional[str]:
    try:
        scope, _ch = project.find_chapter_with_scope(getattr(chapter, "id", ""))
        return scope or None
    except Exception:
        return None


def earlier(project: Any, scope: Optional[str]) -> List[Optional[str]]:
    try:
        from src.data import book_order
        return book_order.earlier(project, scope)
    except Exception:
        return []


def _texts(project: Any, scope: Optional[str]) -> Dict[str, str]:
    from src.ai import adaptation
    ms = project.get_manuscript_for(scope)
    return {ch.id: adaptation.text_of(project, ch) for ch in getattr(ms, "chapters", None) or []}


def _names(c: Any) -> List[str]:
    full = _s(getattr(c, "name", ""))
    out = [full.lower()] if full else []
    out += [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z'’-]+", full) if len(w) > 2]
    return list(dict.fromkeys(out))


def _mentions(text: str, names: List[str]) -> bool:
    low = (text or "").lower()
    return any(re.search(r"(?<!\w)" + re.escape(n) + r"(?!\w)", low) for n in names if n)


def carried(project: Any, scope: Optional[str]) -> Carry:
    """What ``scope``'s book carries over from the books before it."""
    books = earlier(project, scope)
    out = Carry(books=books)
    if not books:
        return out
    from src.ai import canon_across, chapter_digest, story_ledger
    facts: List[Dict[str, Any]] = []                     # every earlier fact, in story order
    order: List[Tuple[Optional[str], Any, str]] = []      # (scope, chapter, text) in order
    changes: List[Tuple[Optional[str], Any, Dict[str, Any]]] = []
    for s in books:
        try:
            texts = _texts(project, s)
            ledger = story_ledger.for_project(project, s, texts)
            for ch in ledger.chapters:
                order.append((s, ch, texts.get(ch.id, "")))
                for f in ledger.facts_of(ch):
                    facts.append(dict(f, scope=s))
            digests = chapter_digest.Digests(project, s, ledger.chapters, ledger.texts)
            for ch, d in digests.current():
                for c in d.get("changes", []) or []:
                    if isinstance(c, dict) and c.get("who") and c.get("how"):
                        changes.append((s, ch, c))
        except Exception as e:                           # one book unreadable: the others
            print(f"[series] could not read {s!r}: {e}")

    def where(cid: str) -> str:
        return canon_across.part_name(project, cid)

    # People
    taken = set()
    for c in getattr(project, "characters", None) or []:
        names = _names(c)
        if not names:
            continue
        lines: List[Line] = []
        last = next(((s, ch) for s, ch, t in reversed(order) if _mentions(t, names)), None)
        if last is not None:
            lines.append(Line(f"Last seen in {where(last[1].id)}", where(last[1].id),
                              last[1].id, last[0]))
        about = [i for i, f in enumerate(facts)
                 if _s(f.get("subject")).lower() in names and not story_ledger.is_timeline(f)]
        taken.update(about)
        for i in about[-MAX_FACTS_PER_PERSON:]:
            f = facts[i]
            lines.append(Line(_s(f.get("fact")), where(f["chapter_id"]), f["chapter_id"],
                              f.get("scope"), _s(f.get("quote"))))
        mine = [x for x in changes if _s(x[2].get("who")).lower() in names]
        for s, ch, ch_change in mine[-MAX_CHANGES_PER_PERSON:]:
            lines.append(Line(f"Changed: {_s(ch_change.get('how'))} (the model's outline)",
                              where(ch.id), ch.id, s))
        if lines:
            out.people.append((_s(c.name), lines))

    # Open threads
    sp = getattr(project, "story_planning", None)
    for x in getattr(sp, "subplots", None) or []:
        if _s(getattr(x, "status", "active")).lower() == "active" and _s(getattr(x, "title", "")):
            desc = _first_sentence(getattr(x, "description", ""))
            out.threads.append(Line(f"Subplot “{_s(x.title)}”" + (f": {desc}" if desc else "")
                                    + " (still active in Plot)"))
    for t in getattr(sp, "tensions", None) or []:
        state = _s(getattr(t, "current_state", "")).lower()
        if state != "resolved" and _s(getattr(t, "title", "")):
            stakes = _first_sentence(getattr(t, "stakes", "") or getattr(t, "description", ""))
            out.threads.append(Line(f"Tension “{_s(t.title)}”" + (f": {stakes}" if stakes else "")
                                    + f" ({state or 'open'})"))
    notes: Dict[str, Tuple[str, Any, Optional[str], str, str]] = {}
    for s, ch, _t in order:
        for n in getattr(getattr(ch, "planning", None), "subplot_notes", None) or []:
            title = _s(getattr(n, "title", ""))
            if title:
                notes[title.lower()] = (title, ch, s, _s(getattr(n, "status", "active")).lower(),
                                        _first_sentence(getattr(n, "content", "")))
    known = {_s(getattr(x, "title", "")).lower() for x in getattr(sp, "subplots", None) or []}
    for key, (title, ch, s, status, content) in notes.items():
        if status != "resolved" and key not in known:
            out.threads.append(Line(f"“{title}”" + (f": {content}" if content else "")
                                    + f" ({status or 'active'} when last noted)",
                                    where(ch.id), ch.id, s))

    # Fixed so far
    try:
        from src.ai import story_memory
        active = sorted(story_memory.entries(project), key=lambda e: not e.pinned)
        for e in active[:MAX_MEMORY]:
            out.fixed.append(Line(_s(e.text), "story memory"))
    except Exception:
        pass
    latest: Dict[str, int] = {}
    timeline: List[int] = []
    for i, f in enumerate(facts):
        if i in taken:
            continue
        if story_ledger.is_timeline(f):
            timeline.append(i)
        else:
            latest[_s(f.get("subject")).lower()] = i
    for i in sorted(latest.values())[-MAX_FIXED:] + timeline[-MAX_TIMELINE:]:
        f = facts[i]
        out.fixed.append(Line(f"{_s(f.get('subject'))}: {_s(f.get('fact'))}",
                              where(f["chapter_id"]), f["chapter_id"], f.get("scope"),
                              _s(f.get("quote"))))
    return out


def summary(carry: Carry) -> str:
    """"3 people · 2 open threads · 9 facts" for the closed line."""
    bits = []
    if carry.people:
        bits.append(f"{len(carry.people)} {'person' if len(carry.people) == 1 else 'people'}")
    if carry.threads:
        bits.append(f"{len(carry.threads)} open thread{'s' if len(carry.threads) != 1 else ''}")
    if carry.fixed:
        bits.append(f"{len(carry.fixed)} fact{'s' if len(carry.fixed) != 1 else ''}")
    return " · ".join(bits)
