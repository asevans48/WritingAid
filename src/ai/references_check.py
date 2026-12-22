"""A paper's section drafted from its cards: the citations checked (piece
Z.15; articles_and_papers.md, *Never made up*).

The worst thing a model does in academic writing is cite a study that does
not exist. A section of a paper (Academic writing, a part with a form) is
drafted under one rule: **it cites only what the writer put in the
section's cards.** This module holds that rule's two halves, with no model:

* :func:`line`: the one sentence the drafter is told (:data:`SENTENCE`),
  when the mend ``"references"`` is on for where the model runs
  (``prompt_mends.beat_on``); it follows the form's line in the beat's
  system prompt (``prompt_mends.beat_system``).
* :func:`source`: what the cards cite, read before the draft: the
  references whose marks are in the cards (or the part's own text), and the
  numbers in square brackets there.
* :func:`found`: every piece of a draft that reads as a citation (an
  author-and-year mark, a year-only mark after a name, a number in square
  brackets) and matches no reference in the cards: :class:`Cited` rows,
  listed under **Not in your references**. :func:`as_notes` turns Z.5's
  rows into :class:`Noted` rows, listed under **Not in your notes** for a
  paper (``reporting_check.section`` and ``reporting_view`` say both).

"[citation needed]" is never listed here: it is the drafter doing as told,
and the claims check underlines it as it underlines TK. The check runs for
every model, with the mend on or off, and no setting turns it off. A model
can never add to the reference list: nothing here writes. No Qt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Set

from src.utils import not_in_reporting as nir

CITATION = "citation"
HEADING = "Not in your references"
NOTES_HEADING = "Not in your notes"
NOT_TRUE = ("Listed because no reference in this section's cards matches it. The app does "
            "not say whether the work exists.")

#: The one sentence the drafter is told (thirty-five words at most; Z.15 step 2).
SENTENCE = ("Cite only the marks given in the material, written as they are there; name no "
            "study, author or year that is not in the material; where support is missing "
            "write [citation needed].")
NEEDED = "[citation needed]"

_YEAR = r"(?:1[5-9]\d\d|20\d\d|n\.d\.)(?:-?[a-z])?"
#: "(Shaw, 2025)", "(Shaw & Okafor, 2024a, p. 3; Marr, 2023)", "(2025)".
_PAREN = re.compile(r"\((?=[^()\n]{0,240}?" + _YEAR + r")[^()\n]{1,240}\)")
#: "Shaw (2025)", "Shaw and Okafor (2024a)", "Shaw et al. (2025, p. 3)".
_NARRATIVE = re.compile(
    r"(?P<who>[A-Z][\w'’-]+(?:\s+(?:et\s+al\.|and|&)(?:\s+[A-Z][\w'’-]+)?)?)\s+"
    r"\((?P<inner>" + _YEAR + r"(?:,\s*[^()\n]{1,40})?)\)")
#: "[3]", "[1, 4]", "[2–5]".
_NUMBERED = re.compile(r"\[(\d{1,3}(?:\s*[,–-]\s*\d{1,3})*)\]")
_HAS_YEAR = re.compile(r"(?:^|[\s,(])" + _YEAR + r"(?:[,;)\s]|$)")


@dataclass
class Cited(nir.Missing):
    """A citation in a draft that matches no reference in the cards."""
    note: str = ""                 # "in your list, not in these cards"


@dataclass
class Noted(nir.Missing):
    """Z.5's row, for a paper: listed under Not in your notes."""


@dataclass
class Cards:
    """What a section's cards cite: reference ids, and bracket numbers."""
    refs: List[Dict[str, Any]] = field(default_factory=list)
    ids: Set[str] = field(default_factory=set)
    numbers: Set[str] = field(default_factory=set)


def applies(project: Any, chapter: Any) -> bool:
    """A section of a paper with a form: its drafts are checked for
    citations."""
    if project is None or chapter is None:
        return False
    try:
        from src.data import part_forms
        if part_forms.form_of(project, chapter) is None:
            return False
        return part_forms.kind_of_part(project, chapter) == "academic"
    except Exception:                                       # noqa: BLE001
        return False


def line(project: Any, chapter: Any, where: Optional[str] = None) -> str:
    """The sentence for the beat's system prompt ("" when it does not apply
    or the mend ``references`` is off where the model runs)."""
    from src.ai import prompt_mends as pm
    if not pm.beat_on("references", where) or not applies(project, chapter):
        return ""
    return SENTENCE


# ── Reading marks ─────────────────────────────────────────────────────

@dataclass
class Span:
    start: int
    end: int
    words: str                     # as written in the text
    marks: List[str]               # each one mark, "(Who, 2025, p. 3)"; [] for a number
    numbers: List[str] = field(default_factory=list)


def _numbers(inner: str) -> List[str]:
    out: List[str] = []
    for bit in re.split(r"\s*,\s*", inner):
        m = re.match(r"(\d+)\s*[–-]\s*(\d+)$", bit)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            out += [str(n) for n in range(a, b + 1)] if 0 < b - a < 50 else [m.group(1),
                                                                              m.group(2)]
        elif bit.strip().isdigit():
            out.append(bit.strip())
    return out


def spans(text: str) -> List[Span]:
    """Every piece of ``text`` that reads as a citation, in order."""
    text = text or ""
    out: List[Span] = []
    taken: List[tuple] = []
    for m in _NARRATIVE.finditer(text):
        who = " ".join(m.group("who").split())
        out.append(Span(m.start(), m.end(), m.group(0), [f"({who}, {m.group('inner')})"]))
        taken.append(m.span())
    for m in _PAREN.finditer(text):
        if any(s <= m.start() < e for s, e in taken):
            continue
        inner = m.group(0)[1:-1]
        marks = [f"({p.strip()})" for p in inner.split(";") if _HAS_YEAR.search(p.strip())]
        if marks:
            out.append(Span(m.start(), m.end(), m.group(0), marks))
            taken.append(m.span())
    for m in _NUMBERED.finditer(text):
        if any(s <= m.start() < e for s, e in taken):
            continue
        out.append(Span(m.start(), m.end(), m.group(0), [], _numbers(m.group(1))))
    return sorted(out, key=lambda s: s.start)


def _references(project: Any) -> List[Dict[str, Any]]:
    from src.data import citations
    return citations.references(project)


def read_cards(text: str, refs: Sequence[Dict[str, Any]]) -> Cards:
    """What ``text`` (the cards) cites."""
    from src.data import citations
    got = Cards(list(refs))
    for sp in spans(text):
        got.numbers.update(sp.numbers)
        for mark in sp.marks:
            m = citations.mark_of(mark, refs)
            if m is not None:
                got.ids.add(m.ref_id)
    return got


def source(project: Any, chapter: Any, text: Optional[str] = None) -> Optional[Cards]:
    """What the section's cards (and its own text) cite, read now, before
    the draft; None when its drafts are not checked for citations."""
    if not applies(project, chapter):
        return None
    try:
        report = nir.reporting(project, chapter, text)
        return read_cards(report, _references(project))
    except Exception as e:                                  # noqa: BLE001
        print(f"[references check] {e}")
        return None


def found(draft: str, cards: Optional[Cards]) -> List[Cited]:
    """The citations in ``draft`` that match no reference in the cards, each
    once, in order. [] when ``cards`` is None."""
    if cards is None or not (draft or "").strip():
        return []
    from src.data import citations
    out: List[Cited] = []
    seen: Set[str] = set()

    def add(words: str, start: int, end: int, note: str) -> None:
        key = " ".join(words.split()).lower()
        if key in seen:
            return
        seen.add(key)
        out.append(Cited(nir.Item(CITATION, " ".join(words.split()), start, end), note=note))

    for sp in spans(draft):
        if sp.numbers:
            if not all(n in cards.numbers for n in sp.numbers):
                add(sp.words, sp.start, sp.end, "")
            continue
        for mark in sp.marks:
            m = citations.mark_of(mark, cards.refs)
            if m is not None and m.ref_id in cards.ids:
                continue
            words = sp.words if len(sp.marks) == 1 else mark
            add(words, sp.start, sp.end,
                "in your list, not in these cards" if m is not None else "")
    return out


def blank(text: str) -> str:
    """``text`` with every citation blanked (the same length), so that the
    notes' check does not list a cited author or year a second time."""
    out = list(text or "")
    for sp in spans(text):
        out[sp.start:sp.end] = " " * (sp.end - sp.start)
    return "".join(out)


def as_notes(rows: Sequence[nir.Missing]) -> List[Noted]:
    return [Noted(m.item, m.how, m.theirs) for m in rows]


def needed(draft: str) -> int:
    """How many "[citation needed]" the draft holds."""
    return len(re.findall(re.escape(NEEDED), draft or "", re.I))


# ── Taking a draft ─────────────────────────────────────────────────────

def link_marks(chapter: Any, text: str, cards: Optional[Cards],
               offset: int = 0) -> Dict[str, int]:
    """In ``text`` (the taken draft, at ``offset`` in the chapter's
    content), link each mark that matches exactly one reference of the
    cards to it (``source_links.make``). A mark that matches none stays
    plain text (Z.13 lists it as loose). **Never adds a source.** Returns
    {"linked": n, "plain": n}."""
    out = {"linked": 0, "plain": 0}
    if cards is None or chapter is None:
        return out
    from src.data import citations
    from src.data import source_links as sl
    by_id = {r["id"]: r for r in cards.refs}
    content = getattr(chapter, "content", "") or ""
    for sp in spans(text):
        if sp.numbers or len(sp.marks) != 1:
            out["plain"] += 1
            continue
        m = citations.mark_of(sp.marks[0], cards.refs)
        if m is None or m.ref_id not in cards.ids or m.ref_id not in by_id:
            out["plain"] += 1
            continue
        at = offset + sp.start
        if content[at:at + len(sp.words)] != sp.words:
            out["plain"] += 1
            continue
        if sl.make(chapter, by_id[m.ref_id], sp.words, sl.line_of(content, at)) is None:
            out["plain"] += 1
            continue
        out["linked"] += 1
    return out


def cards_only(project: Any, chapter: Any) -> Optional[Cards]:
    """What the section's outline cards cite (not its text: a taken draft's
    own marks are never taken for the cards')."""
    return source(project, chapter, text="")


def link_taken(project: Any, chapter: Any, text: str) -> Dict[str, int]:
    """A draft just put into ``chapter.content`` (a chapter not open in the
    editor): its marks linked as :func:`link_marks` says."""
    try:
        cards = cards_only(project, chapter)
        body = (text or "").strip()
        content = getattr(chapter, "content", "") or ""
        at = content.rfind(body) if body else -1
        if cards is None or at < 0:
            return {"linked": 0, "plain": 0}
        return link_marks(chapter, body, cards, at)
    except Exception as e:                                  # a draft is never lost to this
        print(f"[references check] {e}")
        return {"linked": 0, "plain": 0}
