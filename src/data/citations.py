"""Citations and the reference list (piece Z.13).

A citation is a mark in the text, "(Shaw, 2025)", that belongs to a
reference. It is **the link that exists today** (``source_links``: an
attribution annotation holding the linked words, found again by them on
every save): a link is a citation when its words read as a mark for its own
reference (``is_citation``). No field is added to any model.

* ``mark_for(ref, refs)``: the mark the page shows, always author and year
  ("(Shaw, 2025)", with a, b from ``references.short_all``), whatever the
  style.
* ``mark_of(words, refs, ref_id=None)``: a piece of text read back as a
  mark: the reference it names, a locator the writer added ("p. 14",
  "pp. 3–5", "ch. 2"), and whether it is year-only ("(2025)" after "Shaw"
  in the sentence).
* ``loose(text, spans)``: text that looks like a mark and has no link over
  it (a reference deleted, a mark typed by hand or edited past reading).
  Listed, never dropped (danger 9).
* The paper's style, chosen once for the project: ``"citation_style"`` in
  ``<project>.kind.json``; APA 7 until chosen, and nothing is written until
  it is (``chosen``, ``choose``).
* ``render(project, scope, chapters, style)`` → ``Rendered``: each part's
  text with every citation written in the style (IEEE numbered by first
  appearance, a reference cited twice keeping its number) and the list of
  what was cited, under the style's heading. **It works on a copy:** the
  page's text, its annotations and "modified" are not touched.
  ``Citer`` does the same one part at a time, for an export that reads each
  part's text its own way (Export Article, Export Paper).

**What reaches an export** is only what may leave the computer: each
reference's public details (``references.public_details``) and its outside
name. How to reach it, the notes and what a ``.bib`` held (``extra``) never
do. Nothing here is sent to a model.

No Qt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from src.data import citation_styles as cs

STYLE_KEY = "citation_style"
LOCATOR = re.compile(r"^(?:pp?\.|page|pages|ch\.|chap\.|chapter|sec\.|section|para\.|fig\.|"
                     r"table|vol\.|line|lines|n\.|§)\s*\S.*$", re.I)
# Anything that looks like an author-year mark: "(Shaw, 2025)", "(Shaw & Okafor, 2024a,
# p. 3)", "(Ashford Water Board, n.d.)", "(2025)".
LOOKS = re.compile(r"\((?:[A-Z“\"*][^()\n]{0,120}?,\s*)?(?:1[5-9]\d\d|20\d\d|n\.d\.)(?:-?[a-z])?"
                   r"(?:,\s*[^()\n]{1,40})?\)")


# ── The paper's style ──────────────────────────────────────────────────

def chosen(project: Any) -> str:
    """The style kept for the project, or APA 7."""
    if project is None:
        return cs.DEFAULT
    try:
        from src.data import runtime
        got = runtime.load(project).get(STYLE_KEY)
    except Exception:
        return cs.DEFAULT
    return got if got in cs.STYLES else cs.DEFAULT


def stored(project: Any) -> Optional[str]:
    try:
        from src.data import runtime
        got = runtime.load(project).get(STYLE_KEY)
    except Exception:
        return None
    return got if isinstance(got, str) else None


def choose(project: Any, style: str) -> bool:
    """Keep ``style`` for the project. Nothing is written when it is already
    the one kept. A style this version does not know is refused."""
    if project is None or style not in cs.STYLES:
        return False
    if stored(project) == style:
        return True
    from src.data import runtime

    def change(data: Dict[str, Any]) -> None:
        data[STYLE_KEY] = style
    return bool(runtime._update(project, change))           # noqa: SLF001


# ── The references, as an export may see them ─────────────────────────

def references(project: Any) -> List[Dict[str, Any]]:
    """Every reference of the project: its id, kind, outside name and public
    details (never reach, notes or ``extra``)."""
    if project is None:
        return []
    from src.data import references as refs
    from src.data import sources_store as store
    out = []
    try:
        for s in store.sources(project):
            if not refs.is_reference(s):
                continue
            r = {"id": s["id"], "type": s.get("type"), "name": store.outside_name(s)}
            r.update(refs.public_details(s))
            out.append(r)
    except Exception as e:                       # an unreadable list: no references
        print(f"[citations] {e}")
    return out


def _shorts(refs: Sequence[Dict[str, Any]]) -> Dict[str, str]:
    from src.data import references as R
    return R.short_all(refs)


# ── A mark ─────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Mark:
    ref_id: Optional[str]
    locator: str = ""
    year_only: bool = False


def mark_for(ref: Dict[str, Any], refs: Sequence[Dict[str, Any]], locator: str = "") -> str:
    """"(Shaw, 2025)": the page's mark for ``ref``."""
    short = _shorts(list(refs) if any(r.get("id") == ref.get("id") for r in refs)
                    else list(refs) + [ref]).get(ref.get("id"), "")
    if not short:
        from src.data import references as R
        short = R.short(ref)
    return f"({short}{', ' + locator if locator else ''})"


def suffixes(refs: Sequence[Dict[str, Any]]) -> Dict[str, str]:
    """{id: "a"} where the page's marks add a letter after the year (the
    same letters ``mark_for`` shows, so the export matches the page)."""
    out = {}
    for rid, s in _shorts(refs).items():
        m = re.search(r"(?:\d{4}|n\.d\.)([a-z])$", s)
        if m:
            out[rid] = m.group(1)
    return out


_INNER = re.compile(r"^(?:(?P<who>.+?),\s*)?(?P<year>\d{4}|n\.d\.)(?P<letter>[a-z]?)"
                    r"(?:,\s*(?P<loc>.+))?$")


def _split(short: str) -> Tuple[str, str, str]:
    """"Shaw & Okafor, 2025b" → ("Shaw & Okafor", "2025", "b")."""
    who, _, y = short.rpartition(", ")
    m = re.match(r"(\d{4}|n\.d\.)([a-z]?)$", y)
    return (who, m.group(1), m.group(2)) if m else (who, y, "")


def mark_of(words: str, refs: Sequence[Dict[str, Any]],
            ref_id: Optional[str] = None) -> Optional[Mark]:
    """``words`` read back as a mark, or None. With ``ref_id``, only a mark
    for that reference, and its letter (a, b) is not asked to match: a
    reference added since may have moved it."""
    w = " ".join((words or "").split())
    if not (w.startswith("(") and w.endswith(")")):
        return None
    m = _INNER.match(w[1:-1].strip())
    if not m:
        return None
    who, yr, letter, loc = m.group("who"), m.group("year"), m.group("letter"), (m.group("loc") or "")
    if loc and not LOCATOR.match(loc.strip()):
        return None
    shorts = _shorts(refs)
    hits = []
    for rid, sh in shorts.items():
        if ref_id is not None and rid != ref_id:
            continue
        s_who, s_year, s_letter = _split(sh)
        if s_year != yr or (who is not None and who.strip() != s_who):
            continue
        hits.append((rid, s_letter))
    if not hits:
        return None
    if len(hits) > 1:
        hits = [h for h in hits if h[1] == letter] or ([] if ref_id is None else hits)
        if len(hits) != 1:
            return None
    return Mark(hits[0][0], loc.strip(), who is None)


def is_citation(link: Any, refs: Sequence[Dict[str, Any]]) -> bool:
    """The link's words read as a mark for its own reference."""
    rid = getattr(link, "referenced_id", None)
    if not rid or not any(r.get("id") == rid for r in refs):
        return False
    return mark_of(getattr(link, "content", ""), refs, rid) is not None


def loose(text: str, spans: Iterable[Tuple[int, int]] = ()) -> List[Tuple[int, int, str]]:
    """Text that looks like a mark with no link over it: (start, end, words)."""
    taken = list(spans)
    out = []
    for m in LOOKS.finditer(text or ""):
        if any(s <= m.start() and m.end() <= e for s, e in taken):
            continue
        out.append((m.start(), m.end(), m.group(0)))
    return out


# ── Rendering ─────────────────────────────────────────────────────────

@dataclass
class Rendered:
    parts: List[Tuple[str, str]] = field(default_factory=list)   # (chapter id, text)
    heading: str = ""
    entries: List[str] = field(default_factory=list)
    cited: List[str] = field(default_factory=list)                # ids, first appearance
    loose: List[Tuple[str, str]] = field(default_factory=list)     # (chapter id, words)
    style: str = cs.DEFAULT


class Citer:
    """Writes a paper's citations in a style, one part after another, on
    copies of their texts; then the list."""

    def __init__(self, project: Any, style: Optional[str] = None,
                 refs: Optional[List[Dict[str, Any]]] = None):
        self.style = style if style in cs.STYLES else chosen(project)
        self.refs = refs if refs is not None else references(project)
        self.by_id = {r["id"]: r for r in self.refs}
        self.cited: List[str] = []
        self.loose: List[Tuple[str, str]] = []
        self.numbers: Dict[str, int] = {}
        self._suffix = suffixes(self.refs) if self.style in ("apa7", "chicago_ad") else {}

    def number(self, rid: str) -> int:
        if rid not in self.numbers:
            self.numbers[rid] = len(self.numbers) + 1
        return self.numbers[rid]

    def styled(self, mark: Mark) -> str:
        ref = self.by_id[mark.ref_id]
        return cs.in_text(self.style, [ref], locator=mark.locator, year_only=mark.year_only,
                          number=self.number(mark.ref_id) if self.style in cs.NUMBERED else None,
                          suffix=[self._suffix.get(mark.ref_id, "")])

    def text(self, chapter: Any, text: str) -> str:
        """``text`` (the part's, a copy) with its citations in the style."""
        from src.data import source_links as sl
        found = []
        for a in sl.links_in(chapter):
            rid = getattr(a, "referenced_id", None)
            where = sl.find(text, a.content, a.line_number)
            if where is None:
                continue
            mark = mark_of(text[where[0]:where[1]], self.refs, rid) if rid in self.by_id else None
            if mark is None:
                continue
            found.append((where[0], where[1], mark))
        found.sort(key=lambda x: x[0])
        for _s, _e, mark in found:                 # numbers and order by first appearance
            if mark.ref_id not in self.cited:
                self.cited.append(mark.ref_id)
            if self.style in cs.NUMBERED:
                self.number(mark.ref_id)
        cid = str(getattr(chapter, "id", "") or "")
        for s, e, words in loose(text, [(f[0], f[1]) for f in found]):
            self.loose.append((cid, words))
        for s, e, mark in sorted(found, key=lambda x: -x[0]):
            new = self.styled(mark)
            if not new and s > 0 and text[s - 1] == " ":
                s -= 1                              # MLA's empty mark takes its space with it
            text = text[:s] + new + text[e:]
        return text

    def listing(self, also: Iterable[str] = ()) -> Tuple[str, List[str]]:
        """The list: what was cited (and ``also``, other references linked in
        the text), in the style's order."""
        ids = list(self.cited) + [i for i in also if i not in self.cited and i in self.by_id]
        if self.style in cs.NUMBERED:
            ids = sorted(ids, key=lambda i: self.numbers.get(i, 10 ** 6))
        return cs.listing(self.style, [self.by_id[i] for i in ids if i in self.by_id],
                          suffix=self._suffix)


def render(project: Any, scope: Optional[str], chapters: Sequence[Any],
           style: Optional[str] = None) -> Rendered:
    """Each part's text with its citations in ``style`` (the project's when
    None), and the reference list of what was cited. On copies: nothing of
    the project is changed."""
    citer = Citer(project, style)
    out = Rendered(style=citer.style)
    for ch in chapters:
        out.parts.append((str(getattr(ch, "id", "")),
                          citer.text(ch, str(getattr(ch, "content", "") or ""))))
    out.heading, out.entries = citer.listing()
    out.cited, out.loose = list(citer.cited), list(citer.loose)
    return out


def loose_words(n: int) -> str:
    """The export's line about marks with no reference ("" for none)."""
    if not n:
        return ""
    if n == 1:
        return "1 mark in the text has no reference and was left as written."
    return f"{n} marks in the text have no reference and were left as written."


__all__ = ["STYLE_KEY", "chosen", "choose", "references", "Mark", "mark_for", "mark_of",
           "is_citation", "loose", "Rendered", "Citer", "render", "loose_words"]
