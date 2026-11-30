"""Readers' comments: reading the file and finding each note's place (G.17).

**What is read.**

* **A Word file** (``.docx``): every comment, with its author (the reader)
  and the words it is on, and every tracked change (an insertion or a
  deletion, also moved text), through ``docx_import.review_marks`` (the
  app's one Word reader). Formatting changes are not read.
* **A list of notes** (``.txt``, ``.md``, ``.csv``): one note a line (a
  bullet or a number in front is dropped; an indented line carries on the
  one before). In front of a note, "Chapter 3:" (or "Ch. 3", the
  manuscript's own word, "Episode 3", a roman number, or a chapter's
  title) names its chapter, and "p. 41" its page; a line of its own
  ("## Chapter 3") names the chapter for the notes under it. Quoted words
  ("…" or “…”) in a note are the words it is about. "From: Ana",
  "Reader: Ana" or "Notes from Ana" names the reader of the notes under it;
  otherwise the name typed in the preview. A CSV with a header row uses
  its columns (reader / name, chapter, page, quote / passage, note /
  comment); without one each row is read as a line.

**Finding the place** (``plan``), in the open manuscript only: a Word
comment or change is looked for by its words with the words around them
(30 to 40 letters each side, in its paragraph), first in every chapter,
then in the chapter its heading names ("Chapter 3", or a chapter's title,
as the app's own Word export writes them). Found in one chapter: placed
on its words. Found only by its heading: on its chapter. Otherwise it is
listed for the whole manuscript. A note in a list is placed on its quoted
words (in its chapter when it names one, else wherever they are, when
they are in one chapter only), else on its chapter, else (a page only) on
the chapter that page falls in, at about 250 words a page (marked so),
else for the whole manuscript. Matching ignores the Markdown marks the
editor keeps (``*``, ``#``), curly or straight quotes, dashes, spacing and
case.

**Tracked changes** become suggestions: the changes one reader made in one
sentence are one suggestion, the sentence as it is now and as it would
read (the chapter's own text with the reader's words put in or taken out,
so its italics stay). The import never changes the text; the fix card
puts a suggestion in only when the writer accepts it. A change whose
words are not in the chapter any more is kept as a note.

**Nothing twice:** each note's fingerprint is made from what the file says
(the reader, the words, the words around them), never from where it was
placed (``reader_notes``).

No model. Readers' names stay in the project. No Qt.
"""

from __future__ import annotations

import bisect
import csv
import hashlib
import io
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.data import reader_notes as rn

MAX_BYTES = 20 * 1024 * 1024
WORDS_A_PAGE = 250
FORMATS = ("docx", "txt", "md", "csv")
OPEN_FILTER = ("Readers' comments (*.docx *.txt *.md *.markdown *.csv);;Word (*.docx);;"
               "Text or Markdown (*.txt *.md *.markdown);;CSV (*.csv)")
SOMEONE = "A reader"
QUOTE_KEEP = 300
_CONTEXTS = ((40, 40), (24, 24), (12, 12))


class ReaderFileError(ValueError):
    """A file that cannot be read; the message is for the writer."""


# ── What the file says ─────────────────────────────────────────────────

@dataclass
class Found:
    kind: str                       # rn.COMMENT | rn.NOTE | rn.CHANGE (one Word mark)
    reader: str                     # as the file says ("" when it does not)
    text: str                       # the comment, the note, or the words put in / taken out
    when: str = ""
    start: int = -1                 # Word: where in the document's text
    end: int = -1
    change: str = ""                # Word change: "insert" | "delete"
    chapter_ref: str = ""           # a list: "3" or a chapter's title
    page: Optional[int] = None
    quote: str = ""                 # a list: the quoted words
    line: str = ""                  # a list: the line as written


@dataclass
class Source:
    fmt: str                        # "docx" | "txt" | "md" | "csv"
    name: str                       # the file's name
    sha: str
    found: List[Found] = field(default_factory=list)
    doc_text: str = ""              # Word: the document's own words
    headings: List[Tuple[int, str]] = field(default_factory=list)
    reader: str = ""                # a list: the reader its first lines name


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _fp(*parts: Any) -> str:
    return hashlib.sha1("\x1f".join(str(p) for p in parts).encode("utf-8")).hexdigest()[:16]


def _decode(raw: bytes, name: str) -> str:
    if b"\x00" in raw[:4096] and not raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        raise ReaderFileError(f"“{name}” does not look like a text file, so nothing was "
                              "brought in. Readers' comments come in a Word file (.docx) or a "
                              "list of notes (.txt, .md, .csv).")
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            return raw.decode("utf-16")
        except UnicodeDecodeError:
            pass
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def read_file(path: str, words: Sequence[str] = ()) -> Source:
    """What ``path`` holds, or ``ReaderFileError`` (nothing is brought in).
    ``words``: the manuscript's own words for a chapter ("episode")."""
    p = Path(path)
    try:
        size = p.stat().st_size
        raw = p.read_bytes() if size <= MAX_BYTES else b""
    except OSError as e:
        raise ReaderFileError(f"“{p.name}” could not be read ({e.strerror or e}).") from e
    if size > MAX_BYTES:
        raise ReaderFileError(f"“{p.name}” is too large ({size // (1024 * 1024)} MB), so "
                              "nothing was brought in.")
    ext = p.suffix.lower().lstrip(".")
    ext = "md" if ext == "markdown" else ext
    sha = _sha(raw)
    if ext == "docx":
        from src.export.docx_import import review_marks
        try:
            review = review_marks(str(p))
        except Exception as e:
            raise ReaderFileError(f"“{p.name}” could not be opened as a Word document, so "
                                  "nothing was brought in.") from e
        found = [Found(m.kind if m.kind == rn.COMMENT else rn.CHANGE, m.author, m.text,
                       m.when, m.start, m.end, "" if m.kind == rn.COMMENT else m.kind)
                 for m in review.marks if (m.text or "").strip() or m.kind != rn.COMMENT]
        src = Source("docx", p.name, sha, found, review.text, list(review.headings))
    else:
        text = _decode(raw, p.name)
        if ext == "csv":
            src = Source("csv", p.name, sha, *_from_csv(text, words))
        else:
            src = Source("md" if ext == "md" else "txt", p.name, sha, *_from_lines(
                text.splitlines(), words))
    if not src.found:
        raise ReaderFileError(f"No comments, tracked changes or notes were found in "
                              f"“{p.name}”, so nothing was brought in.")
    return src


# ── A list of notes ────────────────────────────────────────────────────

_ROMAN = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100, "d": 500, "m": 1000}
_BULLET = re.compile(r"^\s*(?:[-*•+]|\d{1,3}[.)])\s+")
_PAGE = re.compile(r"^\s*(?:pp?\.|pg\.?|page)\s*(\d{1,5})(?:\s*[-–]\s*\d{1,5})?\s*[:,.\-–—)]*\s*",
                   re.I)
_QUOTE = re.compile(r"“([^”]{4,400})”|\"([^\"]{4,400})\"")
_READER = re.compile(r"^\s*(?:#+\s*)?(?:(?:from|reader|by|reviewer|editor|beta reader)\s*:\s*"
                     r"|(?:notes|comments|feedback)\s+(?:from|by)\s+)(.+?)\s*:?\s*$", re.I)
_HEADING = re.compile(r"^\s*#+\s*")


def _roman(s: str) -> Optional[int]:
    s = s.lower()
    if not s or any(c not in _ROMAN for c in s):
        return None
    total = 0
    for i, c in enumerate(s):
        v = _ROMAN[c]
        total += -v if i + 1 < len(s) and _ROMAN[s[i + 1]] > v else v
    return total or None


def _ref_re(words: Sequence[str]) -> "re.Pattern":
    names = ["chapter", r"chap\.?", r"ch\.?", "episode", r"ep\.?", "part", r"pt\.?", "video",
             "section"] + [re.escape(w) for w in words if w and w.lower() not in (
                 "chapter", "episode", "part", "video", "section")]
    return re.compile(r"^\s*(?:" + "|".join(names) + r")\s*(\d{1,4}\b|[ivxlcdm]{1,7}"
                      r"(?=\s*[:,.\-–—)]|\s*$))\s*[:,.\-–—)]*\s*", re.I)


def _reader_name(line: str) -> str:
    m = _READER.match(line)
    if not m:
        return ""
    name = m.group(1).strip().strip("*_").strip()
    return name if 0 < len(name) <= 40 and len(name.split()) <= 4 else ""


def _note(line: str, reader: str, chapter: str, ref: "re.Pattern") -> Found:
    text, page = line.strip(), None
    for _ in range(2):                           # "Ch. 3, p. 41:" in either order
        m = ref.match(text)
        if m:
            n = m.group(1)
            chapter = n if n.isdigit() else str(_roman(n) or n)
            text = text[m.end():]
        m = _PAGE.match(text)
        if m:
            page = int(m.group(1))
            text = text[m.end():]
    q = _QUOTE.search(text)
    quote = (q.group(1) or q.group(2) or "").strip() if q else ""
    return Found(rn.NOTE, reader, text.strip() or line.strip(), chapter_ref=chapter, page=page,
                 quote=quote, line=line.strip())


def _from_lines(lines: Sequence[str], words: Sequence[str]) -> tuple:
    ref = _ref_re(words)
    found: List[Found] = []
    reader, chapter, first_reader = "", "", ""
    last: Optional[Found] = None
    for raw in lines:
        if not raw.strip():
            last = None
            continue
        if last is not None and raw[:1] in (" ", "\t") and not _BULLET.match(raw):
            last.text += " " + raw.strip()      # carries on the note before
            last.line += " " + raw.strip()
            q = _QUOTE.search(last.text)
            if q and not last.quote:
                last.quote = (q.group(1) or q.group(2) or "").strip()
            continue
        line = _BULLET.sub("", raw, count=1).rstrip()
        name = _reader_name(line)
        if name:
            reader, chapter, last = name, "", None
            first_reader = first_reader or name
            continue
        bare = _HEADING.sub("", line).strip().rstrip(":").strip()
        m = ref.match(bare)
        if m and not bare[m.end():].strip():     # "## Chapter 3" on its own
            n = m.group(1)
            chapter = n if n.isdigit() else str(_roman(n) or n)
            last = None
            continue
        if _HEADING.match(line):                 # another heading: a chapter's title, maybe
            chapter, last = bare, None
            continue
        last = _note(line, reader, chapter, ref)
        if last.text.strip():
            found.append(last)
    return found, "", [], first_reader


_COLUMNS = {
    "reader": ("reader", "name", "from", "author", "by", "reviewer", "who"),
    "chapter": ("chapter", "ch", "ch.", "chap", "episode", "part", "section", "video"),
    "page": ("page", "p", "p.", "pg", "pages"),
    "quote": ("quote", "passage", "words", "excerpt", "selection", "text", "line"),
    "note": ("note", "notes", "comment", "comments", "feedback", "remark", "remarks"),
}


def _from_csv(text: str, words: Sequence[str]) -> tuple:
    try:
        rows = [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]
    except csv.Error as e:
        raise ReaderFileError(f"This CSV file could not be read ({e}), so nothing was "
                              "brought in.") from e
    if not rows:
        return [], "", [], ""
    head = [c.strip().lower() for c in rows[0]]
    cols = {key: next((i for i, h in enumerate(head) if h in names), None)
            for key, names in _COLUMNS.items()}
    if cols["note"] is None and cols["quote"] is None:
        lines = [": ".join(c.strip() for c in r if c.strip()) for r in rows]
        return _from_lines(lines, words)
    ref = _ref_re(words)
    found = []
    for r in rows[1:]:
        def cell(key: str) -> str:
            i = cols[key]
            return r[i].strip() if i is not None and i < len(r) else ""
        note_text = cell("note") or cell("quote")
        if not note_text:
            continue
        chapter = cell("chapter")
        m = ref.match(chapter + " ") if chapter else None
        if m:
            n = m.group(1)
            chapter = n if n.isdigit() else str(_roman(n) or n)
        page_s = re.sub(r"\D", "", cell("page"))[:5]
        f = Found(rn.NOTE, cell("reader"), note_text, chapter_ref=chapter,
                  page=int(page_s) if page_s else None,
                  quote=cell("quote") if cols["note"] is not None else "",
                  line=" · ".join(c.strip() for c in r if c.strip()))
        if not f.quote:
            q = _QUOTE.search(note_text)
            f.quote = (q.group(1) or q.group(2) or "").strip() if q else ""
        found.append(f)
    return found, "", [], ""


# ── Matching against the manuscript ────────────────────────────────────

_SUB = {"‘": "'", "’": "'", "‚": "'", "‛": "'", "′": "'", "“": '"', "”": '"', "„": '"',
        "″": '"', "—": "-", "–": "-", "‐": "-", "‑": "-", " ": " ", "…": "..."}


def norm(text: str) -> Tuple[str, List[int]]:
    """``text`` for matching, and the index in ``text`` of each of its letters."""
    out: List[str] = []
    idx: List[int] = []
    space = True
    for i, ch in enumerate(text or ""):
        if ch in "*#":
            continue
        rep = _SUB.get(ch, ch)
        if rep.isspace():
            if not space:
                out.append(" ")
                idx.append(i)
            space = True
            continue
        for c in rep:
            low = c.lower()
            out.append(low if len(low) == 1 else c)
            idx.append(i)
        space = False
    return "".join(out), idx


def _raw_span(idx: List[int], text_len: int, a: int, b: int) -> Tuple[int, int]:
    start = idx[a] if a < len(idx) else text_len
    end = idx[b - 1] + 1 if b > a and b - 1 < len(idx) else start
    return start, end


@dataclass
class _Chapter:
    id: str
    position: int                   # 1, 2, … in the manuscript
    number: int
    title: str
    text: str
    n: str = ""
    idx: List[int] = field(default_factory=list)
    words_before: int = 0


class Book:
    """The open manuscript's chapters, ready for matching."""

    def __init__(self, chapters: Sequence[Any], texts: Optional[Dict[str, str]] = None):
        self.chapters: List[_Chapter] = []
        words = 0
        for pos, ch in enumerate(chapters, 1):
            cid = getattr(ch, "id", "") or ""
            text = (texts or {}).get(cid)
            if text is None:
                text = getattr(ch, "content", "") or ""
            c = _Chapter(cid, pos, int(getattr(ch, "number", 0) or 0),
                         getattr(ch, "title", "") or "", text)
            c.n, c.idx = norm(text)
            c.words_before = words
            words += len(text.split())
            self.chapters.append(c)
        self.by_id = {c.id: c for c in self.chapters}

    def by_ref(self, ref: str) -> Optional[_Chapter]:
        ref = (ref or "").strip()
        if not ref:
            return None
        if ref.isdigit():
            n = int(ref)
            return next((c for c in self.chapters if c.number == n), None) or (
                self.chapters[n - 1] if 0 < n <= len(self.chapters) else None)
        want = norm(ref)[0].strip(" .:-")
        if len(want) < 2:
            return None
        hits = [c for c in self.chapters if norm(c.title)[0].strip() == want]
        if not hits:
            hits = [c for c in self.chapters if len(norm(c.title)[0].strip()) >= 3
                    and want.endswith(norm(c.title)[0].strip())]
        return hits[0] if len(hits) == 1 else None

    def by_heading(self, heading: str, ref: "re.Pattern") -> Optional[_Chapter]:
        m = ref.match(heading)
        if m:
            n = m.group(1)
            found = self.by_ref(n if n.isdigit() else str(_roman(n) or ""))
            rest = heading[m.end():].strip()
            if found is not None or not rest:
                return found
            heading = rest
        return self.by_ref(heading)

    def by_page(self, page: int) -> Optional[_Chapter]:
        at = max(0, page - 1) * WORDS_A_PAGE
        hit = None
        for c in self.chapters:
            if c.words_before <= at:
                hit = c
        return hit

    def find(self, probe: str, only: Optional[_Chapter] = None) -> List[Tuple[_Chapter, int]]:
        """(chapter, place in its matching text) for each chapter holding
        ``probe`` (already matched form)."""
        if not probe.strip():
            return []
        out = []
        for c in ([only] if only is not None else self.chapters):
            at = c.n.find(probe)
            if at >= 0:
                out.append((c, at))
        return out


@dataclass
class Placed:
    chapter: Optional[_Chapter]
    start: int = -1                 # in the chapter's own text
    end: int = -1

    @property
    def on_words(self) -> bool:
        return self.chapter is not None and self.start >= 0


def _locate_doc(book: Book, dn: str, didx: List[int], doc: str, s: int, e: int,
                heading: Optional[_Chapter]) -> Placed:
    """Where the document's ``doc[s:e]`` is in the manuscript."""
    if s < 0:
        return Placed(heading)
    ps = doc.rfind("\n", 0, s) + 1
    pe = doc.find("\n", max(s, e - 1) if e > s else s)
    pe = len(doc) if pe < 0 else pe
    ns, ne = bisect.bisect_left(didx, s), bisect.bisect_left(didx, e)
    chosen = None
    for before, after in _CONTEXTS:
        ncs = bisect.bisect_left(didx, max(ps, s - before))
        nce = bisect.bisect_left(didx, min(pe, max(e, s) + after))
        probe = dn[ncs:nce]
        if len(probe.strip()) < 8:
            continue
        hits = book.find(probe)
        if not hits:
            continue
        if heading is not None and any(c is heading for c, _ in hits):
            hits = [(c, at) for c, at in hits if c is heading]
        if len(hits) == 1:
            c, at = hits[0]
            a, b = at + (ns - ncs), at + (ne - ncs)
            start, end = _raw_span(c.idx, len(c.text), a, b)
            chosen = Placed(c, start, end)
            break
    if chosen is None and ne - ns >= 12:          # long words: on their own
        hits = book.find(dn[ns:ne].strip(), heading) or book.find(dn[ns:ne].strip())
        if len(hits) == 1:
            c, at = hits[0]
            start, end = _raw_span(c.idx, len(c.text), at, at + len(dn[ns:ne].strip()))
            chosen = Placed(c, start, end)
    return chosen or Placed(heading)


def _heading_at(book: Book, src: Source, ref: "re.Pattern") -> List[Tuple[int, Optional[_Chapter]]]:
    return [(at, book.by_heading(words, ref)) for at, words in src.headings]


def _heading_for(headings: List[Tuple[int, Optional[_Chapter]]], s: int) -> Optional[_Chapter]:
    hit = None
    for at, c in headings:
        if at <= max(s, 0):
            hit = c
    return hit


def _context(doc: str, s: int, e: int, n: int = 40) -> str:
    if s < 0:
        return ""
    return " ".join(doc[max(0, s - n):max(s, e) + n].split())


# ── The plan: what will be brought in ──────────────────────────────────

@dataclass
class Plan:
    source: Source
    notes: List[Tuple[Optional[str], Dict[str, Any]]] = field(default_factory=list)  # new ones
    repeated: int = 0               # already brought in (left out)
    before: Optional[Dict[str, Any]] = None          # an earlier import of these bytes

    def count(self, what: str) -> int:
        """"words", "chapter", "page", "unplaced", "changes", "suggestions"."""
        if what == "changes":
            return sum(len(n.get("_marks") or [1]) for _c, n in self.notes
                       if n["kind"] == rn.CHANGE)
        if what == "suggestions":
            return sum(1 for _c, n in self.notes if n["kind"] == rn.CHANGE and n.get("before"))
        if what == "unplaced":
            return sum(1 for c, _n in self.notes if c is None)
        return sum(1 for c, n in self.notes if c is not None and n.get("place") == what)

    def readers(self) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for _c, n in self.notes:
            out[n["reader"]] = out.get(n["reader"], 0) + 1
        return out

    def kept(self) -> List[Tuple[Optional[str], Dict[str, Any]]]:
        """The notes as they are stored (without the plan's own fields)."""
        return [(c, {k: v for k, v in n.items() if not k.startswith("_")}) for c, n in self.notes]


def _short(text: str, n: int = QUOTE_KEEP) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[:n - 1] + "…"


def _describe(marks: List[Found]) -> str:
    """"“old” → “new”; cut “very”; add “then”"."""
    parts: List[str] = []
    marks = sorted(marks, key=lambda m: (m.start, m.change != "delete"))
    i = 0
    while i < len(marks):
        m = marks[i]
        nxt = marks[i + 1] if i + 1 < len(marks) else None
        if m.change == "delete" and nxt is not None and nxt.change == "insert" \
                and nxt.start == m.end:
            parts.append(f"“{_short(m.text.strip(), 60)}” → “{_short(nxt.text.strip(), 60)}”")
            i += 2
            continue
        parts.append(("cut" if m.change == "delete" else "add")
                     + f" “{_short(m.text.strip(), 60)}”")
        i += 1
    return "; ".join(parts)


def _delete_span(text: str, s: int, e: int) -> Tuple[int, int]:
    """The words a deletion takes out, without the spaces and Markdown
    marks at its ends; with the marks round them when it takes out all an
    emphasis holds ("*old*")."""
    while s < e and text[s] in " \t\n*":
        s += 1
    while e > s and text[e - 1] in " \t\n*":
        e -= 1
    while s > 0 and e < len(text) and text[s - 1] == "*" and text[e] == "*":
        s, e = s - 1, e + 1
    return s, e


def _tidy(after: str, before: str) -> str:
    if "  " not in before:
        after = re.sub(r"[ \t]{2,}", " ", after)
    for gap in (" ,", " .", " ;", " :", " !", " ?"):
        if gap not in before:
            after = after.replace(gap, gap.strip())
    if not re.search(r"\S\s+\*+(?:\s|$)", before):    # "*very *" → "*very*"
        after = re.sub(r"(\S)\s+(\*+)(?=\s|$)", r"\1\2", after)
    return after.strip() if before == before.strip() else after


def plan(project: Any, scope: Optional[str], src: Source,
         texts: Optional[Dict[str, str]] = None, reader: str = "",
         when: str = "") -> Plan:
    """What bringing ``src`` into the manuscript ``scope`` would add.
    ``texts``: chapter id → its text where newer than the project's (the
    open chapter); ``reader``: the name for notes whose file names none."""
    from src.ai.passage_critique import expand_to_sentences
    from src.models import project_kind as pk
    manuscript = project.get_manuscript_for(scope) if project is not None else None
    book = Book(list(getattr(manuscript, "chapters", None) or []), texts)
    with pk.as_manuscript(project, scope):
        ref = _ref_re([pk.word(project, "chapter")])
    default = (reader or "").strip() or src.reader or SOMEONE
    when = when or datetime.now().isoformat(timespec="seconds")
    data = rn.read(project)
    seen = rn.fingerprints(data, scope)
    out = Plan(src, before=rn.imported_before(project, src.sha))
    notes: List[Tuple[Optional[str], Dict[str, Any]]] = []

    def keep(cid: Optional[str], note: Dict[str, Any]) -> None:
        if note["fp"] in seen:
            out.repeated += 1
            return
        seen.add(note["fp"])
        notes.append((cid, note))

    if src.fmt == "docx":
        doc = src.doc_text
        dn, didx = norm(doc)
        heads = _heading_at(book, src, ref)
        groups: Dict[tuple, List[Tuple[Found, Placed]]] = {}
        loose: List[Tuple[Found, Placed]] = []
        for f in src.found:
            heading = _heading_for(heads, f.start)
            where = _locate_doc(book, dn, didx, doc, f.start, f.end, heading)
            name = (f.reader or "").strip() or default
            if f.kind == rn.COMMENT:
                fp = _fp("comment", f.reader, f.text, doc[f.start:f.end] if f.start >= 0 else "",
                         _context(doc, f.start, f.end))
                quote = (where.chapter.text[where.start:where.end] if where.on_words
                         else doc[f.start:f.end] if f.start >= 0 else "")
                keep(where.chapter.id if where.chapter else None, {
                    "kind": rn.COMMENT, "reader": name, "text": f.text.strip(),
                    "quote": _short(quote), "offset": where.start if where.on_words else -1,
                    "place": "words" if where.on_words else ("chapter" if where.chapter else ""),
                    "when": f.when or when, "fp": fp})
                continue
            ok = where.on_words and (f.change == "insert" or norm(
                where.chapter.text[where.start:where.end])[0].strip() == norm(f.text)[0].strip())
            if not ok:
                loose.append((f, where))
                continue
            text = where.chapter.text
            if f.change == "insert":              # the sentence it follows, at a sentence's end
                at = where.start
                tail = at > 0 and (at >= len(text) or text[at] in " \n\t")
                ss, se = expand_to_sentences(text, at - 1, at) if tail else \
                    expand_to_sentences(text, at, at + 1)
                ss, se = min(ss, at), max(se, at)
            else:
                where.start, where.end = _delete_span(text, where.start, where.end)
                ss, se = expand_to_sentences(text, where.start, where.end)
            groups.setdefault((name, where.chapter.id, ss, se), []).append((f, where))
        for (name, cid, ss, se), members in groups.items():
            c = book.by_id[cid]
            before = c.text[ss:se]
            after = before
            for f, where in sorted(members, key=lambda m: (m[1].start, m[0].change == "insert"),
                                   reverse=True):
                a, b = where.start - ss, where.end - ss
                after = (after[:a] + f.text + after[a:]) if f.change == "insert" \
                    else (after[:a] + after[b:])
            after = _tidy(after, before)
            marks = [f for f, _w in members]
            fp = _fp("change", *sorted(_fp(f.change, f.reader, f.text,
                                           _context(doc, f.start, f.end)) for f in marks))
            keep(cid, {"kind": rn.CHANGE, "reader": name, "text": _describe(marks),
                       "quote": _short(before), "before": before, "after": after,
                       "offset": ss, "place": "words", "when": marks[0].when or when,
                       "fp": fp, "_marks": marks})
        for f, where in loose:                    # its words are not in the text now
            name = (f.reader or "").strip() or default
            fp = _fp("change", _fp(f.change, f.reader, f.text, _context(doc, f.start, f.end)))
            keep(where.chapter.id if where.chapter else None, {
                "kind": rn.CHANGE, "reader": name, "text": _describe([f]),
                "quote": _short(_context(doc, f.start, f.end)), "before": "", "after": "",
                "offset": -1, "place": "chapter" if where.chapter else "",
                "when": f.when or when, "fp": fp})
    else:
        for f in src.found:
            name = (f.reader or "").strip() or default
            chapter = book.by_heading(f.chapter_ref, ref) if f.chapter_ref else None
            place, start, end = "", -1, -1
            if f.quote:
                q = norm(f.quote)[0].strip()
                hits = book.find(q, chapter) if len(q) >= 4 else []
                if not hits and chapter is None:
                    hits = []
                if len(hits) == 1:
                    chapter, at = hits[0]
                    start, end = _raw_span(chapter.idx, len(chapter.text), at, at + len(q))
                    place = "words"
            if not place and chapter is not None:
                place = "chapter"
            if not place and f.page:
                chapter = book.by_page(f.page)
                place = "page" if chapter is not None else ""
            fp = _fp("note", f.reader, f.chapter_ref, f.page or "", " ".join(f.line.split()))
            said = f.text.strip() if chapter is not None or not f.chapter_ref \
                else " ".join(f.line.split())     # a chapter not in this manuscript: as written
            keep(chapter.id if chapter is not None and place else None, {
                "kind": rn.NOTE, "reader": name, "text": said,
                "quote": _short(chapter.text[start:end] if place == "words" else f.quote),
                "offset": start, "place": place, "page": f.page, "when": when, "fp": fp})
    order = {c.id: n for n, c in enumerate(book.chapters)}
    notes.sort(key=lambda cn: (order.get(cn[0], len(order)) if cn[0] else len(order) + 1,
                               cn[1].get("offset", -1)))
    out.notes = notes
    return out


def bring_in(project: Any, scope: Optional[str], p: Plan) -> Optional[int]:
    """Keep the plan's new notes; how many, or None when not written."""
    return rn.add(project, scope, p.kept(), p.source.name, p.source.sha,
                  datetime.now().isoformat(timespec="seconds"))
