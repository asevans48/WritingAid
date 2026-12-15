"""A query made for the task (piece X.4, finding S5).

Before X.4 the query was the raw message ("proceed", or a whole pasted
passage), the passage with 200 characters each side, or a chapter's
first 800 words. Here :func:`build` makes one:

* **the names** in the message or passage, by ``canon_index``'s other
  names ("Iso" is Isolde Annear): each one found is added by its full
  name, so the card that carries the full name is found;
* **a long passage** (over :data:`LONG` words) is reduced to its names
  and its :data:`TERMS` most distinctive words, by the index's own word
  weights, never sent whole;
* **a short message** (fewer than :data:`FEW` distinctive words: "Yes.",
  "proceed", "More.") borrows the subject of the turn before, reduced
  the same way;
* **an element** (Strengthen, Analyze and enrich) is its type and name,
  as before.

The query's ``text`` is what the search scores; ``names`` and ``terms``
are kept for trimming an item around its matching words and for X.5's
record (never stored as text).

No Qt here.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

LONG = 40           #: a passage longer than this many words is reduced
TERMS = 12          #: distinctive words kept from a long passage
FEW = 3             #: a message with fewer distinctive words borrows the turn before
NAMES = 8           #: names kept at most
AROUND_TERMS = 4    #: distinctive words kept from the text around a selection
BORROW_NAMES = 2    #: names borrowed from the turn before
BORROW_TERMS = 4    #: distinctive words borrowed from the turn before


@dataclass(frozen=True)
class Query:
    text: str
    names: Tuple[str, ...] = ()
    terms: Tuple[str, ...] = ()

    def __str__(self) -> str:
        return self.text


def _tokenize(text: str) -> List[str]:
    from src.ai.semantic_search import TFIDFIndex
    return TFIDFIndex._tokenize(None, text or "")      # it reads nothing of self


def _weights(rag: Any) -> Dict[str, float]:
    """The index's word weights (inverse document frequency), or {}."""
    try:
        idx = rag.search_engine.tfidf_index
        idx._rebuild_idf()
        return dict(idx.idf_cache)
    except Exception:
        return {}


def _name_table(project: Any) -> Dict[str, List[str]]:
    """Each named thing's full name → the names it goes by."""
    out: Dict[str, List[str]] = {}
    if project is None:
        return out
    try:
        from src.ai import canon_index as ci
        out.update(ci.character_name_variants(getattr(project, "characters", None) or []))
        ents = ci.collect_world_entities(getattr(project, "worldbuilding", None))
        for name, variants in ci.world_name_variants(ents).items():
            out.setdefault(name, variants)
    except Exception:
        pass
    for name, variants in out.items():      # "the Key Guild" in a sentence is The Key Guild
        for v in list(variants):
            if v.startswith("The ") and len(v) > 8 and v[4:] not in variants:
                variants.append(v[4:])
    return out


def names_in(text: str, project: Any) -> List[str]:
    """The full names of the things ``text`` names, by any of their names,
    most mentioned first."""
    if not text or project is None:
        return []
    try:
        from src.ai import canon_index as ci
        found = ci.find_mentions(text, _name_table(project))
    except Exception:
        return []
    return [n for n, _v in sorted(found.items(), key=lambda kv: -kv[1]["count"])][:NAMES]


def distinctive(text: str, weights: Dict[str, float], n: int,
                skip: Iterable[str] = ()) -> List[str]:
    """The ``n`` words of ``text`` that weigh most (count × weight), each
    once, in that order; words the index never saw are left out when the
    index has weights."""
    skip_set = {w.lower() for w in skip}
    counts: Dict[str, int] = {}
    for t in _tokenize(text):
        if t in skip_set:
            continue
        counts[t] = counts.get(t, 0) + 1
    if weights:
        scored = [(c * weights[t], t) for t, c in counts.items() if t in weights]
    else:
        scored = [(float(c), t) for t, c in counts.items()]
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [t for _s, t in scored[:n]]


def _reduce(text: str, project: Any, weights: Dict[str, float], n: int) -> Tuple[List[str], List[str]]:
    names = names_in(text, project)
    name_words = {w for nm in names for w in _tokenize(nm)}
    return names, distinctive(text, weights, n, skip=name_words)


def _last_turn(turns: Sequence[Any]) -> str:
    for t in reversed(list(turns or ())):
        text = t.get("content", "") if isinstance(t, dict) else str(t or "")
        if text and text.strip():
            return text
    return ""


def _join(*parts: Iterable[str]) -> str:
    """The parts, each once; a part given with a leading space is a
    deliberate repeat and kept."""
    out: List[str] = []
    for part in parts:
        for p in part:
            repeat = (p or "").startswith(" ")
            p = (p or "").strip()
            if p and (repeat or p not in out):
                out.append(p)
    return " ".join(out)


def build(task: str, message: str = "", selection: str = "", around: Any = "",
          turns: Sequence[Any] = (), project: Any = None, rag: Any = None,
          kind: str = "", name: str = "") -> Query:
    """The query for ``task``.

    ``message``: what the writer typed (the chat) or the task's own text
    (a beat's line); ``selection``: the words being worked on (a passage,
    a word); ``around``: the text either side of them, as one string or
    as ``(before, after)`` (then only the rest of the selection's own
    sentence is read: :func:`own_sentence`); ``turns``: the
    chat's earlier turns; ``kind`` and ``name``: an element being
    strengthened. ``rag`` gives the index's word weights (the project's
    own index when not given)."""
    if name:
        text = f"{kind} {name}".strip()
        return Query(text=text, names=(name,), terms=tuple(_tokenize(kind)))
    if rag is None and project is not None:
        try:
            from src.ai.retrieval import index
            rag = index.for_project(project)
        except Exception:
            rag = None
    weights = _weights(rag) if rag is not None else {}

    subject = " ".join(p for p in (message, selection) if p and p.strip())
    words = len(subject.split())
    if words > LONG:
        names, terms = _reduce(subject, project, weights, TERMS)
        text_parts: List[List[str]] = [names, terms]
    else:
        names = names_in(subject, project)
        terms = distinctive(subject, weights, TERMS)
        # The words as written, and the full name of anything named only
        # by another name ("Iso" for Isolde Annear; not "Tamsin", which
        # is part of her name and would count twice).
        said = set(_tokenize(subject))
        text_parts = [[subject], [n for n in names if not said & set(_tokenize(n))]]

    if isinstance(around, (tuple, list)):
        around = own_sentence(*(list(around) + ["", ""])[:2])
    if around and around.strip():
        a_names, a_terms = _reduce(around, project, weights, AROUND_TERMS)
        names = names + [n for n in a_names if n not in names]
        text_parts += [a_names, a_terms]
        terms = terms + [t for t in a_terms if t not in terms]

    if len(distinctive(subject, weights, FEW)) < FEW and turns:
        before = _last_turn(turns)
        if before:
            # The subject of the turn before: its first names and its most
            # distinctive words, few enough that the message's own words
            # still lead (they are counted twice).
            b_names, b_terms = _reduce(before, project, weights, BORROW_TERMS)
            b_names = b_names[:BORROW_NAMES]
            names = names + [n for n in b_names if n not in names]
            terms = terms + [t for t in b_terms if t not in terms]
            text_parts += [b_names, b_terms]
            if subject.strip():
                text_parts.append([" " + subject.strip()])

    text = _join(*text_parts)
    return Query(text=text or subject, names=tuple(names[:NAMES]), terms=tuple(terms))


_END = re.compile(r"[.!?…][\"'”’)\]]*\s+")


def own_sentence(before: str, after: str) -> str:
    """The rest of the sentence the selection stands in: from the last
    sentence end in ``before`` to the first in ``after``. The text around
    a word is mostly other matters; its own sentence is what it is about."""
    before = before or ""
    after = after or ""
    ends = list(_END.finditer(before))
    head = before[ends[-1].end():] if ends else before[-200:]
    m = _END.search(after)
    tail = after[:m.end()] if m else after[:200]
    return " ".join((head + " " + tail).split())


def as_query(query: Any, task: str, project: Any = None, rag: Any = None) -> Query:
    """``query`` as a :class:`Query` (a plain string is built for ``task``)."""
    if isinstance(query, Query):
        return query
    return build(task, message=str(query or ""), project=project, rag=rag)


_WORD = re.compile(r"[A-Za-z0-9]+")


def words(text: str) -> int:
    return len(_WORD.findall(text or ""))
