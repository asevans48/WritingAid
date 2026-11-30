"""A Word document as the editor's text (piece 9.2).

The editor stores a chapter as Markdown: ``*italic*``, ``**bold**`` and
``# heading`` lines. Importing used to put Word's italics and headings into
the editor as display formatting only, so they were lost when the chapter
was saved. Here they become Markdown, which the editor shows formatted and
saves as written.

* Word's "Title" style → ``# ``; "Heading 1" → ``## `` … (the editor's own
  mapping, ``markdown_editor.HEADING_PREFIXES``).
* Italic and bold runs → ``*…*``, ``**…**``, ``***…***``.
* One line per Word paragraph; an empty paragraph stays an empty line.

Font names, sizes and colours are not kept: the editor's text has no place
for them (it never had, once saved).

No Qt. Reads the file only.
"""

from __future__ import annotations

from typing import List

from docx import Document

from src.utils.markdown_editor import HEADING_PREFIXES, MarkdownStyle, runs_to_markdown

_HEADINGS = {
    "Title": HEADING_PREFIXES[MarkdownStyle.TITLE],
    "Heading 1": HEADING_PREFIXES[MarkdownStyle.HEADING_1],
    "Heading 2": HEADING_PREFIXES[MarkdownStyle.HEADING_2],
    "Heading 3": HEADING_PREFIXES[MarkdownStyle.HEADING_3],
    "Heading 4": HEADING_PREFIXES[MarkdownStyle.HEADING_4],
}


def paragraph_markdown(para) -> str:
    style = para.style.name if para.style is not None else ""
    prefix = _HEADINGS.get(style)
    if prefix is not None:
        return prefix + para.text.strip() if para.text.strip() else ""
    runs = [(r.text, bool(r.bold), bool(r.italic)) for r in para.runs]
    return runs_to_markdown(runs)


def docx_to_markdown(file_path: str) -> str:
    doc = Document(file_path)
    lines: List[str] = [paragraph_markdown(p) for p in doc.paragraphs]
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines)


# ── Readers' comments and tracked changes (piece G.17) ─────────────────
#
# A beta reader or an editor sends the Word file back with comments and
# tracked changes. ``review_marks`` reads both, with where each sits in
# the document's own words (its text as the writer sent it: deleted words
# in, inserted words out), so ``src/data/reader_import.py`` can find the
# place in the manuscript. The same reader as above (python-docx); the
# file is only read.

from dataclasses import dataclass, field as _field

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


@dataclass
class WordMark:
    kind: str                 # "comment" | "insert" | "delete"
    author: str
    text: str                 # the comment, or the words inserted or deleted
    start: int                # in ``WordReview.text``
    end: int                  # == start for an insertion
    when: str = ""


@dataclass
class WordReview:
    text: str                                         # paragraphs joined by "\n"
    marks: List[WordMark] = _field(default_factory=list)
    headings: List[tuple] = _field(default_factory=list)   # (offset, heading words)


def _attr(el, name: str) -> str:
    return el.get(_W + name) or ""


def review_marks(file_path: str) -> WordReview:
    """The comments and tracked changes in a Word file. Raises what
    python-docx raises for a file that is not one."""
    doc = Document(file_path)
    notes = {}
    try:
        for c in doc.comments:
            when = c.timestamp.isoformat(timespec="seconds") if c.timestamp else ""
            notes[str(c.comment_id)] = ((c.author or "").strip(), (c.text or "").strip(), when)
    except Exception:                            # no comments part, or one python-docx can't read
        notes = {}
    out: List[str] = []
    pos = [0]
    marks: List[WordMark] = []
    headings: List[tuple] = []
    opened = {}
    ranges = {}

    def add(text: str, change=None) -> None:
        if not text:
            return
        if change is not None and change[0] == "insert":
            last = marks[-1] if marks else None
            if last is not None and last.kind == "insert" and last.start == pos[0] \
                    and last.author == change[1]:
                last.text += text
            else:
                marks.append(WordMark("insert", change[1], text, pos[0], pos[0], change[2]))
            return
        start = pos[0]
        out.append(text)
        pos[0] += len(text)
        if change is not None:                   # a deletion: the words stay in the text
            last = marks[-1] if marks else None
            if last is not None and last.kind == "delete" and last.end == start \
                    and last.author == change[1]:
                last.end = pos[0]
                last.text += text
            else:
                marks.append(WordMark("delete", change[1], text, start, pos[0], change[2]))

    def walk(el, change=None) -> None:
        tag = el.tag
        if tag in (_W + "pPr", _W + "rPr", _W + "instrText", _W + "delInstrText"):
            return
        if tag in (_W + "ins", _W + "moveTo"):
            change = ("insert", _attr(el, "author").strip(), _attr(el, "date"))
        elif tag in (_W + "del", _W + "moveFrom"):
            change = ("delete", _attr(el, "author").strip(), _attr(el, "date"))
        elif tag in (_W + "t", _W + "delText"):
            add(el.text or "", change)
            return
        elif tag in (_W + "tab",):
            add("\t", change)
            return
        elif tag in (_W + "br", _W + "cr"):
            add(" ", change)
            return
        elif tag == _W + "commentRangeStart":
            opened[_attr(el, "id")] = pos[0]
            return
        elif tag == _W + "commentRangeEnd":
            cid = _attr(el, "id")
            ranges[cid] = (opened.pop(cid, pos[0]), pos[0])
            return
        elif tag == _W + "commentReference":
            cid = _attr(el, "id")
            ranges.setdefault(cid, (pos[0], pos[0]))
            return
        if tag == _W + "p":
            style = el.find(f"{_W}pPr/{_W}pStyle")
            name = _attr(style, "val") if style is not None else ""
            at, first = pos[0], len(out)
            for child in el:
                walk(child, change)
            if name.lower().startswith(("heading", "title")):
                headings.append((at, "".join(out[first:]).strip()))
            add("\n")
            return
        for child in el:
            walk(child, change)

    walk(doc.element.body)
    text = "".join(out)
    for cid, (s, e) in ranges.items():
        author, words, when = notes.get(cid, ("", "", ""))
        if words:
            marks.append(WordMark("comment", author, words, s, max(s, e), when))
    for cid, (author, words, when) in notes.items():   # a comment with no place in the text
        if cid not in ranges and words:
            marks.append(WordMark("comment", author, words, -1, -1, when))
    marks.sort(key=lambda m: (m.start, m.kind != "comment"))
    return WordReview(text.rstrip("\n"), marks, headings)
