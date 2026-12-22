"""Export Paper (piece Z.14): an Academic paper in **Markdown, HTML and
Word**, in the place Export Article has for an article
(``script_export.FOR_KIND["academic"]``).

What it writes, in order: the title, the authors (one a line), the
abstract, the keywords (the Paper package's documents, ``paper_package``,
with what is still a [bracketed] prompt left out), each section under its
heading, the acknowledgements, and the reference list in the paper's
citation style (Z.13's ``citations.Citer``, through
``article_export.reference_list``). The sections' text is made by
``article_export``'s own functions (``with_source_links``, ``body``),
called, not copied; the marks are rewritten in the style on a copy.

**Numbered headings** (off unless asked): "1 Introduction", "1.1 …" for
the sections and the headings inside them; the abstract, acknowledgements
and references are never numbered.

**The Word file** is a manuscript page made from ``standard_manuscript``'s
own figures (font, size, double spacing, margins, the paragraph indent),
read when the file is written: the title, authors, abstract and keywords on
a first page, the sections from the next, and the references on a page of
their own with a hanging indent.

**Privacy.** As the Article export: this module never reads the sources
file; the caller hands it ``article_sources.public_sources``. It reads the
package's own documents and the chapters, and changes neither.

No Qt.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from src.export import article_export as ae
from src.export.article_export import Block

FORMATS = ae.FORMATS
ABSTRACT = "Abstract"
KEYWORDS = "Keywords"
ACKS = "Acknowledgements"


@dataclass
class Paper:
    """The paper in four runs of blocks, so that the Word file can start a
    page before the sections and before the references."""
    title: str
    front: List[Block] = field(default_factory=list)       # authors, abstract, keywords
    sections: List[Block] = field(default_factory=list)
    back: List[Block] = field(default_factory=list)        # acknowledgements
    references: List[Block] = field(default_factory=list)
    parts: int = 0
    titled: bool = True            # Z.17: the Preview's page of a later section has no title

    def blocks(self) -> List[Block]:
        return (([Block("h", self.title, 1)] if self.titled else []) + self.front
                + self.sections + self.back + self.references)

    def article(self) -> ae.Article:
        return ae.Article(self.title, self.blocks(), self.parts)


def title_of(project: Any, manuscript: Any, scope: Optional[str]) -> str:
    """The title the paper is exported under: the Paper package's, else the
    paper's name, else the project's."""
    from src.ai import paper_package as pp
    title = pp.value(project, _package_scope(project, scope), pp.TITLE) or \
        (getattr(manuscript, "title", "") or "").strip() or getattr(project, "name", "") or \
        "Untitled"
    return " ".join(title.split())


def _package_scope(project: Any, scope: Optional[str]) -> str:
    from src.data import submission_store as store
    return store.scope_key(scope)


def front_matter(project: Any, scope: Optional[str]) -> List[Block]:
    """The authors, the abstract under its heading, the keywords."""
    from src.ai import paper_package as pp
    at = _package_scope(project, scope)
    out = [Block("byline", a) for a in pp.authors(project, at)]
    paras = [p for p in pp.abstract(project, at).split("\n\n") if p.strip()]
    if paras:
        out.append(Block("h", ABSTRACT, 2))
        out += [Block("p", " ".join(p.split())) for p in paras]
    words = pp.keywords(project, at)
    if words:
        out.append(Block("p", f"*{KEYWORDS}:* " + ", ".join(words)))
    return out


def back_matter(project: Any, scope: Optional[str]) -> List[Block]:
    from src.ai import paper_package as pp
    text = pp.value(project, _package_scope(project, scope), pp.ACKS)
    paras = [" ".join(p.split()) for p in text.split("\n") if p.strip()]
    return ([Block("h", ACKS, 2)] + [Block("p", p) for p in paras]) if paras else []


def number_headings(blocks: List[Block], top: int = 2) -> List[Block]:
    """Copies of ``blocks`` with "1", "1.1", "1.1.1" before each heading at
    level ``top`` and under."""
    counts: List[int] = []
    out = []
    for b in blocks:
        if b.kind != "h" or b.level < top:
            out.append(b)
            continue
        depth = b.level - top
        counts = counts[:depth + 1]
        while len(counts) < depth + 1:
            counts.append(0)
        counts[depth] += 1
        label = ".".join(str(n) for n in counts)
        out.append(Block("h", f"{label} {b.text}", b.level))
    return out


def section_blocks(project: Any, ch: Any, number: int, sources: Dict[str, Dict[str, str]],
                   used: List[str], citer: Any) -> List[Block]:
    """One section: its heading and its text (marks in the style, links on
    the words of a source with a web address), on a copy."""
    from src.ai import media_package as mp
    title = mp.chapter_title(project, ch, number)
    text = mp.chapter_text(project, ch)
    if citer is not None:
        text = citer.text(ch, text)
    text = ae.with_source_links(text, ch, sources, used)
    return [Block("h", title, 2)] + ae.body(text, title, 2)


def _citer(project: Any) -> Any:
    try:
        from src.data import citations
        return citations.Citer(project)
    except Exception as e:                                  # an export never fails here
        print(f"[paper] citations: {e}")
        return None


def build(project: Any, manuscript: Any, scope: Optional[str] = None, chapter: Any = None,
          sources: Optional[Dict[str, Dict[str, str]]] = None,
          numbered: bool = False) -> Paper:
    """The paper (``manuscript``, its ``scope``), or one section of it
    (``chapter``) with the paper's front matter and its references."""
    from src.export.compilation import is_part
    sources = sources or {}
    used: List[str] = []
    citer = _citer(project)
    paper = Paper(title_of(project, manuscript, scope))
    paper.front = front_matter(project, scope)
    chapters = [c for c in (getattr(manuscript, "chapters", None) or []) if not is_part(c)]
    if chapter is not None:
        chapters = [c for c in chapters if c.id == chapter.id] or [chapter]
        number = next((i for i, c in enumerate(getattr(manuscript, "chapters", None) or [], 1)
                       if c.id == chapter.id), 1)
        numbers = [number]
    else:
        numbers = list(range(1, len(chapters) + 1))
    for n, ch in zip(numbers, chapters):
        paper.sections += section_blocks(project, ch, n, sources, used, citer)
        paper.parts += 1
    if numbered:
        paper.sections = number_headings(paper.sections)
    paper.back = back_matter(project, scope)
    if citer is not None:
        paper.references = ae.reference_list(citer, used)
    return paper


def to_markdown(paper: Paper) -> str:
    return ae.to_markdown(paper.article())


def to_html(paper: Paper) -> str:
    return ae.to_html(paper.article())


# ── Word: a manuscript page ─────────────────────────────────────────────

def _page_break(doc: Any) -> None:
    from docx.enum.text import WD_BREAK
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def _heading(doc: Any, text: str, level: int) -> Any:
    """A heading in the body's font: the title and the top headings
    centred and bold, deeper ones at the left, bold."""
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Inches
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.first_line_indent = Inches(0)
    pf.keep_with_next = True
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER if level <= 2 else WD_ALIGN_PARAGRAPH.LEFT
    before = len(p.runs)
    ae._docx_runs(p, text)
    for run in p.runs[before:]:
        run.bold = True
    return p


def _para(doc: Any, b: Block, indent: bool = True) -> Any:
    from docx.shared import Inches
    p = doc.add_paragraph()
    if not indent:
        p.paragraph_format.first_line_indent = Inches(0)
    ae._docx_runs(p, b.text)
    return p


def _blocks(doc: Any, blocks: List[Block], first_indent: bool = True) -> None:
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Inches
    from src.export import standard_manuscript as sm
    for b in blocks:
        if b.kind == "h":
            _heading(doc, b.text, b.level)
            continue
        if b.kind == "byline":
            p = _para(doc, b, indent=False)
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif b.kind == "quote":
            p = _para(doc, b, indent=False)
            p.paragraph_format.left_indent = sm.INDENT
        elif b.kind == "break":
            p = doc.add_paragraph(sm.SCENE_BREAK)
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Inches(0)
        elif b.kind in ("li", "source"):
            p = _para(doc, Block("p", ("• " if not b.ordered else "") + b.text), indent=False)
            p.paragraph_format.left_indent = sm.INDENT
        else:
            _para(doc, b, indent=first_indent)


def _references(doc: Any, blocks: List[Block]) -> None:
    """The list under its heading, each entry with a hanging indent."""
    from docx.shared import Inches
    from src.export import standard_manuscript as sm
    for b in blocks:
        if b.kind == "h":
            _heading(doc, b.text, b.level)
            continue
        p = _para(doc, b, indent=False)
        p.paragraph_format.left_indent = sm.INDENT
        p.paragraph_format.first_line_indent = -sm.INDENT if sm.INDENT else Inches(0)


def write_docx(paper: Paper, path: str) -> None:
    from docx import Document
    from src.export import standard_manuscript as sm
    doc = Document()
    doc.core_properties.title = ae.plain(paper.title)
    sm._style(doc)                                    # the font, size, spacing and indent
    for section in doc.sections:
        sm._margins(section)
    _heading(doc, paper.title, 1)
    _blocks(doc, paper.front, first_indent=False)
    if paper.sections or paper.back:
        _page_break(doc)
        _blocks(doc, paper.sections)
        _blocks(doc, paper.back)
    if paper.references:
        _page_break(doc)
        _references(doc, paper.references)
    doc.save(path)


def export(project: Any, manuscript: Any, path: str, fmt: str, scope: Optional[str] = None,
           chapter: Any = None, sources: Optional[Dict[str, Dict[str, str]]] = None,
           numbered: bool = False) -> bool:
    """Write the paper to ``path`` as ``fmt`` ("md", "html", "docx"). False
    when there is nothing to write."""
    fmt = (fmt or "").lower()
    if fmt not in FORMATS:
        return False
    paper = build(project, manuscript, scope, chapter, sources, numbered)
    if not paper.parts:
        return False
    if fmt == "docx":
        write_docx(paper, path)
    else:
        text = to_markdown(paper) if fmt == "md" else to_html(paper)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return True
