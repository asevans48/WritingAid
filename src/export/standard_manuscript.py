"""Standard manuscript format for agent submissions (piece 9.2).

"Export Publisher Ready" writes this. It follows William Shunn's novel
manuscript format as his sample manuscript shows it
(https://www.shunn.net/format/novel/), with what the sample does not show
taken from the common standard; ``docs/publishing/export_checklist.md``
says which is which. An agent's or publisher's own guidelines override.

* **Title page**, no header: at the top left the writer's real name,
  address, phone and email (single-spaced; from ``writer_contact``, the
  manuscript's author when no name is set; empty fields left out), the
  title about halfway down with "A Novel by <byline>" under it (the pen
  name, else the name), and "about N words" near the bottom.
* **Every text page** has a header at the right: "Surname / Title / N",
  numbered from 1 on the first page of text.
* **Body:** Times New Roman 12 point, double-spaced, 1-inch margins, the
  first line of each paragraph indented half an inch, no extra space
  between paragraphs, left-aligned (not justified).
* **Each chapter starts on a new page,** its heading about a third of the
  way down, centered, in the body font: "Chapter N" and the chapter's
  title on the next line (when the title is not already "Chapter …",
  "Prologue", …).
* **Scene breaks** (a line of ``***``, ``* * *``, ``#`` …) become a centered
  "#".
* **Italics and bold** written in the editor (``*word*``, ``**word**``)
  come out as italics and bold, never as asterisks.

Reads the manuscript only; writes only the file it is given.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Iterable, Iterator, List, Optional, Tuple

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from src.utils.markdown_editor import get_line_style, inline_runs, is_scene_break, MarkdownStyle

FONT = "Times New Roman"
SIZE = Pt(12)
# The page's figures, named in E.6 so that the preview
# (``preview_pages``) is made from the same ones.
SPACING = 2.0                     # double spaced
INDENT = Inches(0.5)
MARGIN = Inches(1)
HEADER_SPACING = 1.0
SCENE_BREAK = "#"
CHAPTER_DROP = Inches(2.5)        # space above a chapter heading: about a third down
TITLE_DROP = Inches(3)
WORDS_DROP = Inches(3)
NAMED_STARTS = ("chapter", "prologue", "epilogue", "part ", "interlude", "afterword",
                "foreword", "preface", "introduction")


def approximate_words(n: int) -> str:
    """"about 80,000 words": to the nearest thousand from 10,000 words, to
    the nearest hundred below that."""
    step = 1000 if n >= 10_000 else 100
    rounded = max(step, int(round(n / step)) * step) if n else 0
    return f"about {rounded:,} words"


def surname(author: str) -> str:
    parts = [p for p in re.split(r"\s+", (author or "").strip()) if p]
    return parts[-1] if parts else ""


def _say(text: str) -> str:
    """The open project's words (F.1): "Chapter N" for a Novel, as before."""
    from src.models.project_kind import say
    return say(None, text)


def chapter_heading_lines(chapter: Any, index: int) -> List[str]:
    title = (getattr(chapter, "title", "") or "").strip()
    number = getattr(chapter, "number", None) or index
    if not title:
        return [_say(f"Chapter {number}")]
    if title.lower().startswith(NAMED_STARTS):
        return [title]
    return [_say(f"Chapter {number}"), title]


def header_text(author: str, title: str) -> str:
    """The running header, up to the page's number."""
    name = surname(author)
    return f"{name} / {title} / " if name else f"{title} / "


#: What a paragraph of a chapter is on the page (``body_parts``).
TEXT, CENTRED, OWN_TITLE = "text", "centred", "own title"


def body_parts(content: str, heading_lines: Iterable[str]) -> Iterator[Tuple[str, Any]]:
    """Each paragraph of a chapter, in order, as the page draws it: ``TEXT``
    with its runs (words, bold, italic), ``CENTRED`` with its words (a scene
    break, a heading), or ``OWN_TITLE``, the chapter's title again, which is
    not drawn."""
    from src.export.manuscript_exporter import _paragraphs
    skip = {h.strip().lower() for h in heading_lines}
    for para in _paragraphs(content):
        if is_scene_break(para):
            yield CENTRED, SCENE_BREAK
            continue
        style, text = get_line_style(para)
        if style == MarkdownStyle.NORMAL:
            yield TEXT, inline_runs(para)
        elif text.strip().lower() in skip:
            yield OWN_TITLE, ""
        else:
            yield CENTRED, text.strip()


def _set_font(style_or_run_font) -> None:
    style_or_run_font.name = FONT
    style_or_run_font.size = SIZE


def _style(doc) -> None:
    normal = doc.styles["Normal"]
    _set_font(normal.font)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    pf = normal.paragraph_format
    pf.line_spacing = SPACING
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.first_line_indent = INDENT
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    # Chapter headings keep the Heading 1 style (Word's navigation pane and
    # the app's own import use it), drawn in the body font.
    _heading_style(doc, "Heading 1")


def _heading_style(doc, name: str) -> None:
    """A heading style drawn in the body font, centered (Heading 1; in a
    compilation, F.14, also Heading 2 for the chapters under each part)."""
    h1 = doc.styles[name]
    _set_font(h1.font)
    h1.font.bold = False
    h1.font.italic = False
    h1.font.color.rgb = RGBColor(0, 0, 0)
    hpf = h1.paragraph_format
    hpf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hpf.first_line_indent = Inches(0)
    hpf.line_spacing = SPACING
    hpf.space_after = Pt(0)
    hpf.keep_with_next = True


def _margins(section) -> None:
    for side in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
        setattr(section, side, MARGIN)


def _plain(doc, text: str = "", align=None, indent: bool = False, before=None):
    p = doc.add_paragraph()
    if text:
        p.add_run(text)
    pf = p.paragraph_format
    if align is not None:
        pf.alignment = align
    if not indent:
        pf.first_line_indent = Inches(0)
    if before is not None:
        pf.space_before = before
    return p


def _page_field(run) -> None:
    """A PAGE field: the page number, filled in by the word processor."""
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    code = OxmlElement("w:instrText")
    code.set(qn("xml:space"), "preserve")
    code.text = " PAGE "
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for el in (begin, code, end):
        run._r.append(el)


def _number_from_one(section) -> None:
    sect = section._sectPr
    for old in sect.findall(qn("w:pgNumType")):
        sect.remove(old)
    pg = OxmlElement("w:pgNumType")
    pg.set(qn("w:start"), "1")
    sect.append(pg)


def _body(doc, content: str, heading_lines: Iterable[str]) -> None:
    for what, said in body_parts(content, heading_lines):
        if what == CENTRED:
            _plain(doc, said, align=WD_ALIGN_PARAGRAPH.CENTER)
        if what != TEXT:
            continue
        p = doc.add_paragraph()
        for chunk, bold, italic in said:
            run = p.add_run(chunk)
            if bold:
                run.bold = True
            if italic:
                run.italic = True


def write(manuscript: Any, output_path: str, kind: str = "Novel",
          contact: Optional[Dict[str, str]] = None) -> bool:
    """Write ``manuscript`` (a ``Manuscript``) in standard manuscript format.
    ``contact`` is the writer's details (``writer_contact.load()`` when not
    given)."""
    from src.data import writer_contact
    if contact is None:
        contact = writer_contact.load()
    from src.export.compilation import is_part, parts_of
    from src.data.export_choices import byline
    parts = parts_of(manuscript)                  # F.14: a compilation
    doc = Document()
    _style(doc)
    if parts:
        _heading_style(doc, "Heading 2")
    title = (getattr(manuscript, "title", "") or "Untitled").strip()
    author = writer_contact.byline(getattr(manuscript, "author", "") or "", contact)
    block = writer_contact.contact_block(getattr(manuscript, "author", "") or "", contact)
    chapters = list(getattr(manuscript, "chapters", None) or [])
    # Counted from the text (the stored total can be out of date).
    from src.utils.markdown_editor import strip_markdown
    words = sum(len(strip_markdown(getattr(c, "content", "") or "").split()) for c in chapters) \
        or int(getattr(manuscript, "total_word_count", 0) or 0)

    # Title page (its own section: no header, not numbered).
    first = doc.sections[0]
    _margins(first)
    for line in block:
        p = _plain(doc, line)
        if len(block) > 1:                    # Shunn's contact block is single-spaced
            p.paragraph_format.line_spacing = 1.0
    # The title stays about halfway down however long the block is.
    drop = TITLE_DROP if len(block) <= 1 else max(Inches(1), TITLE_DROP - Pt(12) * (len(block) - 1))
    _plain(doc, title, align=WD_ALIGN_PARAGRAPH.CENTER, before=drop)
    if author:                                    # "A Novel by …", or the writer's word (F.14)
        _plain(doc, byline(kind, author), align=WD_ALIGN_PARAGRAPH.CENTER)
    _plain(doc, approximate_words(words), align=WD_ALIGN_PARAGRAPH.CENTER, before=WORDS_DROP)
    if parts:                                     # one table of contents
        _plain(doc, "Contents", align=WD_ALIGN_PARAGRAPH.CENTER).paragraph_format \
            .page_break_before = True
        for part in parts:
            _plain(doc, f"{part.title}, {approximate_words(part.words)}")

    # The text: a new section with the running header, numbered from 1.
    text = doc.add_section(WD_SECTION.NEW_PAGE)
    _margins(text)
    _number_from_one(text)
    header = text.header
    header.is_linked_to_previous = False
    hp = header.paragraphs[0] if header.paragraphs else header.add_paragraph()
    hp.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hp.paragraph_format.first_line_indent = Inches(0)
    hp.paragraph_format.line_spacing = HEADER_SPACING
    hp.add_run(header_text(author, title))
    _page_field(hp.add_run())

    within = 0                                    # a compilation numbers per part
    for i, chapter in enumerate(chapters, 1):
        if is_part(chapter):                      # its part page: title, word, length
            h = doc.add_paragraph(chapter.title, style="Heading 1")
            h.paragraph_format.space_before = CHAPTER_DROP
            h.paragraph_format.page_break_before = i > 1
            _plain(doc, byline(chapter.call), align=WD_ALIGN_PARAGRAPH.CENTER)
            _plain(doc, approximate_words(chapter.words), align=WD_ALIGN_PARAGRAPH.CENTER)
            within = 0
            continue
        within += 1
        lines = chapter_heading_lines(chapter, within if parts else i)
        for n, line in enumerate(lines):
            h = doc.add_paragraph(line, style="Heading 2" if parts else "Heading 1")
            if n == 0:
                h.paragraph_format.space_before = CHAPTER_DROP
                h.paragraph_format.page_break_before = i > 1
        _body(doc, getattr(chapter, "content", "") or "", lines)
    doc.save(output_path)
    return True
