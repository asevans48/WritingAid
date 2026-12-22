"""What a page will look like: the preview's pages, with no screen (piece E.6;
docs/publishing/simple_layout.md, *The preview*). E.7 draws them.

``looks(project, scope)`` says which looks a subproject has, ``first_look``
the one shown until the writer chooses, and ``page(project, scope, chapter,
look)`` gives one chapter in a look: HTML for a ``QTextDocument``, the paper,
the running header and where each line of the chapter is on the page.

Each look is made by the code that makes the export, so the two cannot drift:

* **Manuscript page**: ``standard_manuscript``'s own figures,
  ``chapter_heading_lines``, ``body_parts`` and ``header_text``, with the
  scenes the writer marked (Export ▸ Publisher Ready).
* **E-book**: ``manuscript_exporter.epub_chapter`` and ``EPUB_CSS`` (Export
  for Kindle).
* **Printed page**: ``print_manuscript.single_chapter_html`` (File ▸ Print).

The other kinds' looks are in ``preview_kinds`` (E.8).

It reads only: it works on a copy of the chapter, writes nothing and marks
nothing changed. What an export leaves out (notes, annotations, plans, the
writer's address, sources, readers) is not here either, because nothing here
reads it. The HTML names no file and no address to fetch. No widget is made.

**Units.** In Manuscript page and E-book 1 px is a point of the paper. Printed
page keeps the printer's own sizes, in points, so its document's units depend
on the screen: ``Page.per_point(dpi)`` is how many make one point.
"""

from __future__ import annotations

import copy
import html
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from src.export import manuscript_exporter as me
from src.export import standard_manuscript as sm
from src.ui import layout_words as words

MANUSCRIPT, EBOOK, PRINT = "manuscript", "ebook", "print"
LETTER = (612.0, 792.0)           # points; the standard manuscript's paper and the printer's
MM = 72 / 25.4
#: An e-reader chooses its own font: these stand for it.
EBOOK_FONT, EBOOK_SIZE = "Georgia, 'Times New Roman', serif", 16


@dataclass(frozen=True)
class Look:
    key: str
    name: str
    exact: bool                   # the very document the printer is given
    tip: str                      # what it stands for, and how close it is
    export: str                   # "publisher" and "kindle": ``_export_manuscript``'s; "print"; "columns"


@dataclass(frozen=True)
class Paper:
    """A sheet, in points."""
    width: float
    height: float
    margin: float                 # the same at each side
    header: float = 0             # from the sheet's top to the running header
    numbered: bool = False        # the page's number at the bottom right, as Qt prints it


@dataclass(frozen=True)
class Page:
    html: str
    paper: Optional[Paper]        # None: no pages, one column
    header: Optional[str]         # at the top right of each page; its number follows
    #: For each line of the chapter's text (a block of the editor), the number
    #: of the block of the page it is in. A line that is not drawn (blank, or
    #: the title again) has the last one before it.
    anchors: List[int] = field(default_factory=list)
    in_points: bool = False       # its sizes are in pt (see *Units*)
    #: The sheet's own ground and ink (E.8: the teleprompter); none, the paper's.
    ground: Optional[str] = None
    ink: Optional[str] = None
    #: Takes long to lay out: made again only once the writer has stopped for
    #: longer (``preview_live.IDLE_MS``; E.11).
    slow: bool = False

    def per_point(self, dpi: float) -> float:
        return dpi / 72 if self.in_points else 1.0


LOOKS: Dict[str, Look] = {look.key: look for look in (
    Look(MANUSCRIPT, words.LOOK_MANUSCRIPT, False, words.LOOK_MANUSCRIPT_TIP, "publisher"),
    Look(EBOOK, words.LOOK_EBOOK, False, words.LOOK_EBOOK_TIP, "kindle"),
    Look(PRINT, words.LOOK_PRINT, True, words.LOOK_PRINT_TIP, "print"),
)}
#: A kind's looks, in order. A kind not named here has Printed page.
FOR_KIND: Dict[str, Tuple[str, ...]] = {"novel": (MANUSCRIPT, EBOOK, PRINT)}
#: The look shown first for a publishing route.
FOR_ROUTE = {"agent": MANUSCRIPT, "self": EBOOK}


def looks(project: Any, scope: Optional[str]) -> List[Look]:
    """The looks of the subproject ``scope`` (None: the main manuscript)."""
    from src.models import project_kind as pk
    return [LOOKS[key] for key in FOR_KIND.get(pk.kind_of(project, scope), (PRINT,))]


def first_look(project: Any, scope: Optional[str]) -> str:
    """The key of the look shown until the writer chooses one."""
    from src.data import publishing_goal as pg
    keys = [look.key for look in looks(project, scope)]
    want = FOR_ROUTE.get(pg.route_for(project, scope))
    return want if want in keys else keys[0]


def page(project: Any, scope: Optional[str], chapter: Any, look: str) -> Page:
    """``chapter`` of the subproject ``scope`` as ``look`` draws it. The
    chapter may be a copy with newer text: it is known by its id."""
    from src.models import project_kind as pk
    ms = project.get_manuscript_for(scope)
    with pk.as_manuscript(project, scope):
        return MAKERS[look](project, scope, ms, _index(ms, chapter), copy.copy(chapter))


def _index(ms: Any, chapter: Any) -> int:
    """Its place in the manuscript, from 1, as the exports count."""
    chapters = list(getattr(ms, "chapters", None) or [])
    for i, ch in enumerate(chapters, 1):
        if ch is chapter:
            return i
    for i, ch in enumerate(chapters, 1):
        if ch.id == getattr(chapter, "id", None):
            return i
    return int(getattr(chapter, "number", 0) or 1)


def _document(css: str, body: str) -> str:
    return f"<html><head><style>\n{css}</style></head><body>{body}</body></html>"


# ── Where each line is ─────────────────────────────────────────────────

def _lines(text: str) -> List[str]:
    return (text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")


def _anchors(text: str, paragraphs: Sequence[str], blocks: Sequence[int], before: int) -> List[int]:
    """``blocks[n]``: the block ``paragraphs[n]`` is in. Each paragraph covers
    its own lines, from the next that is not blank; ``before`` is the block
    for what comes ahead of the first."""
    lines, out, at = _lines(text), [], before
    n, left = 0, 0
    for line in lines:
        if left == 0 and line.strip() and n < len(paragraphs):
            at, left = blocks[n], paragraphs[n].count("\n") + 1
            n += 1
        out.append(at)
        left = max(0, left - 1)
    return out


def _from_marked(text: str, marked: str, anchors: List[int]) -> List[int]:
    """The anchors of ``text`` from those of ``marked``, the same lines with a
    "#" put in at each marked scene."""
    if marked == text:
        return anchors
    new, out, i = _lines(marked), [], 0
    for line in _lines(text):
        j = i
        while j < len(new) and new[j] != line:
            j += 1
        if j < len(new):
            i = j + 1
        out.append(anchors[min(j, len(new) - 1)])
    return out


def _numbered(pieces: Sequence[str], before: int) -> List[int]:
    """The block each piece is in: one each, none for an empty one."""
    out, at = [], before
    for piece in pieces:
        at += 1 if piece else 0
        out.append(at)
    return out


# ── The looks ──────────────────────────────────────────────────────────

def _manuscript(project: Any, scope: Optional[str], ms: Any, index: int, chapter: Any) -> Page:
    from src.data import scene_marks, writer_contact
    text = getattr(chapter, "content", "") or ""
    try:                                           # as ``export_publisher_ready``: unmarked if it fails
        marked = scene_marks.with_breaks(project, [chapter], scope)[0].content or ""
    except Exception as e:                         # noqa: BLE001
        print(f"[preview] scene breaks not marked: {e}")
        marked = text
    heading = sm.chapter_heading_lines(chapter, index)
    pieces = []
    for what, said in sm.body_parts(marked, heading):
        if what == sm.TEXT:
            pieces.append("<p>" + "".join(_run(*run) for run in said) + "</p>")
        else:
            pieces.append("" if what == sm.OWN_TITLE
                          else f'<p class="centred">{html.escape(said, quote=False)}</p>')
    # Qt gives a document's first block no space above it, so the drop is
    # below a line of its own, a point high.
    top = ['<p class="top">&nbsp;</p>']
    head = [f'<p class="{"drop" if n == 0 else "centred"}">{html.escape(line, quote=False)}</p>'
            for n, line in enumerate(heading)]
    at = len(top) + len(head) - 1
    css = (f"p {{ font-family: '{sm.FONT}'; font-size: {sm.SIZE.pt:g}px; margin: 0px; "
           f"line-height: {sm.SPACING * 100:g}%; text-indent: {sm.INDENT.pt:g}px; }}\n"
           "p.centred, p.drop { text-indent: 0px; text-align: center; }\n"
           f"p.drop {{ margin-top: {sm.CHAPTER_DROP.pt:g}px; }}\n"
           "p.top { font-size: 1px; line-height: 100%; text-indent: 0px; }\n")
    author = writer_contact.byline(getattr(ms, "author", "") or "", writer_contact.load())
    title = (getattr(ms, "title", "") or "Untitled").strip()
    anchors = _anchors(marked, me._paragraphs(marked), _numbered(pieces, at), at)
    return Page(_document(css, "".join(top + head + pieces)),
                Paper(*LETTER, margin=sm.MARGIN.pt, header=36), sm.header_text(author, title),
                _from_marked(text, marked, anchors))


def _run(chunk: str, bold: bool, italic: bool) -> str:
    piece = html.escape(chunk, quote=False).replace("\n", "<br>")
    piece = f"<i>{piece}</i>" if italic else piece
    return f"<b>{piece}</b>" if bold else piece


def _ebook(_project: Any, _scope: Optional[str], _ms: Any, index: int, chapter: Any) -> Page:
    text = getattr(chapter, "content", "") or ""
    _heading, body = me.epub_chapter(chapter, index)
    css = f"body {{ font-family: {EBOOK_FONT}; font-size: {EBOOK_SIZE}px; }}\n"
    return Page(_document(css + me.EPUB_CSS + _in_px(me.EPUB_CSS, EBOOK_SIZE), "".join(body)),
                None, None, _anchors(text, me._paragraphs(text), _numbered(body[1:], 0), 0))


def _in_px(css: str, size: int) -> str:
    """The same rules for Qt, which reads an indent in px only."""
    css = re.sub(r"([\d.]+)em\b", lambda m: f"{float(m.group(1)) * size:g}px", css)
    return re.sub(r"text-indent: 0;", "text-indent: 0px;", css)


def _print(_project: Any, _scope: Optional[str], _ms: Any, _index: int, chapter: Any) -> Page:
    from src.ui import print_manuscript as pm
    text = getattr(chapter, "content", "") or ""
    lines = _lines(text)
    kept = (getattr(chapter, "html_content", "") or "").strip()
    if kept and pm._same_words(kept, text):                  # printed while it says the same
        anchors = [n + 1 for n in range(len(lines))]         # the editor's own blocks
    else:
        paras = pm.plain_paragraphs(text.strip())
        anchors = _anchors(text, paras, list(range(1, len(paras) + 1)), 0)
    margin = (pm.MARGIN_MM + pm.QT_MARGIN_MM) * MM
    return Page(_nothing_fetched(pm.single_chapter_html(chapter)),
                Paper(*LETTER, margin=margin, numbered=True), None, anchors, in_points=True)


_TAG = re.compile(r"<[^<>]*>")
_FETCHES = re.compile(r"""\s(?:src|href|background|longdesc)\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)""", re.I)
_URL = re.compile(r"@import[^;]*;?|url\([^)]*\)", re.I)


def _nothing_fetched(text: str) -> str:
    """A chapter kept as rich text can hold a picture or a link: neither is
    loaded here. Words the writer typed are never touched, only tags."""
    def tag(m: "re.Match[str]") -> str:
        t = m.group(0)
        if re.match(r"<\s*img\b", t, re.I):
            return "[picture]"
        if re.match(r"<\s*(?:!doctype|/?\s*(?:link|script|iframe|object|embed|base|meta)\b)", t, re.I):
            return ""
        return _URL.sub("", _FETCHES.sub("", t))
    text = re.sub(r"(<style\b[^>]*>)(.*?)(</style>)",
                  lambda m: m.group(1) + _URL.sub("", m.group(2)) + m.group(3), text,
                  flags=re.I | re.S)
    return _TAG.sub(tag, text)


MAKERS: Dict[str, Callable[..., Page]] = {MANUSCRIPT: _manuscript, EBOOK: _ebook, PRINT: _print}

from src.export import preview_kinds  # noqa: E402  (the other kinds' looks, made of the parts above)
preview_kinds.add_to(LOOKS, FOR_KIND, MAKERS, Look, PRINT)
