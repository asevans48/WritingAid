"""Manuscript export functionality for various formats.

Chapter text is stored as the editor writes it: Markdown (``*italic*``,
``**bold**``, ``# heading`` lines). Every format here turns that into the
format's own italics, bold and headings, or plain text, never asterisks
(piece 9.2). Standard manuscript format: ``standard_manuscript``.
"""

import html
import uuid
import zipfile
from typing import Any, List, Optional, Tuple
from xml.sax.saxutils import escape as _xml_escape

from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from ebooklib import epub

from src.export.compilation import is_part, parts_of
from src.models.project import Chapter, Manuscript
from src.utils.markdown_editor import (MarkdownStyle, get_line_style, inline_runs,
                                       is_scene_break, strip_markdown)


def _say(text: str) -> str:
    """The open project's words (F.1): "Chapter" for a Novel, as before."""
    from src.models.project_kind import say
    return say(None, text)


def _byline(call: str, author: str = "") -> str:
    """ "A Novella by …" on a compilation's title and part pages (F.14)."""
    from src.data.export_choices import byline
    return byline(call, author)


def _add_runs(paragraph, text: str) -> None:
    """A Word paragraph's runs from the editor's Markdown."""
    for chunk, bold, italic in inline_runs(text):
        run = paragraph.add_run(chunk)
        if bold:
            run.bold = True
        if italic:
            run.italic = True


def _html_runs(text: str) -> str:
    """The editor's Markdown as escaped XHTML with <em> and <strong>."""
    out = []
    for chunk, bold, italic in inline_runs(text):
        piece = html.escape(chunk, quote=False)
        if italic:
            piece = f"<em>{piece}</em>"
        if bold:
            piece = f"<strong>{piece}</strong>"
        out.append(piece)
    return "".join(out)


# A centred paragraph style for ODT's scene breaks (7.4, "Mark scene breaks" only).
_ODT_CENTRE_NS = (' xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0"'
                  ' xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:'
                  'xsl-fo-compatible:1.0"')
_ODT_CENTRE_STYLE = ('<office:automatic-styles><style:style style:name="SceneBreak" '
                     'style:family="paragraph"><style:paragraph-properties '
                     'fo:text-align="center"/></style:style></office:automatic-styles>')

# Office / document formats offered to the writer, in menu order.
# (key, label, extension). ``key`` is what ``export_document`` accepts.
DOCUMENT_FORMATS = [
    ("docx", "Word Document (.docx)", "docx"),
    ("rtf", "Rich Text (.rtf)", "rtf"),
    ("txt", "Plain Text (.txt)", "txt"),
    ("odt", "OpenDocument Text (.odt)", "odt"),
    ("ods", "OpenDocument Spreadsheet (.ods)", "ods"),
]


def _paragraphs(content: str) -> List[str]:
    """Split a chapter's plain-text content into paragraphs (blank-
    line separated), dropping empties. Falls back to line-splitting
    when the writer used single newlines."""
    text = (content or "").replace("\r\n", "\n").replace("\r", "\n")
    if not text.strip():
        return []
    blocks = [b.strip() for b in text.split("\n\n")]
    paras = [b for b in blocks if b]
    if len(paras) <= 1 and "\n" in text:
        # Single-newline prose — treat each non-empty line as a para.
        paras = [ln.strip() for ln in text.split("\n") if ln.strip()]
    return paras or [text.strip()]


#: The e-book's style sheet (lifted out of ``export_for_kindle`` in E.6: the
#: preview draws with the same one).
EPUB_CSS = ("p { text-indent: 1.5em; margin: 0; }\n"
            "p.first, p.break { text-indent: 0; }\n"
            "p.break { text-align: center; margin: 1em 0; }\n"
            "h1, h2 { text-align: center; }\n")


def epub_chapter(chapter: Any, i: int) -> Tuple[str, List[str]]:
    """Chapter ``i`` of an e-book: its heading, and its body as a list, the
    heading's ``<h1>`` and then one piece for each paragraph of the text in
    order ("" for the chapter's own title, written again and left out). The
    file's body is the pieces joined."""
    heading = (chapter.title or "").strip() or _say(f"Chapter {i}")
    body = [f'<h1>{html.escape(heading, quote=False)}</h1>']
    first = True
    for para in _paragraphs(chapter.content or ""):
        if is_scene_break(para):
            body.append('<p class="break">* * *</p>')
            first = True
            continue
        kind, text = get_line_style(para)
        if kind != MarkdownStyle.NORMAL:
            own = text.strip().lower() == heading.lower()
            body.append("" if own else f'<h2>{html.escape(text.strip(), quote=False)}</h2>')
            first = True
            continue
        cls = ' class="first"' if first else ''
        body.append(f'<p{cls}>{_html_runs(para)}</p>')
        first = False
    return heading, body


CENTRED, TEXT = "centred", "text"


def document_heading(chapter: Any, i: int) -> str:
    """Chapter ``i``'s heading in a Word document."""
    return chapter.title or _say(f"Chapter {i}")


def document_parts(content: str, centre_breaks: bool = False) -> List[Tuple[str, str]]:
    """A chapter's text as the Word document has it (lifted out of
    ``_write_docx`` in E.8: the preview's Script and Transcript are made of
    the same): ``CENTRED``, a heading's words or, with ``centre_breaks``, a
    scene break; ``TEXT``, a paragraph with its Markdown."""
    out = []
    for para in _paragraphs(content):
        style, text = get_line_style(para)
        if centre_breaks and is_scene_break(para):
            out.append((CENTRED, para.strip()))
        elif style != MarkdownStyle.NORMAL:
            out.append((CENTRED, text.strip()))
        else:
            out.append((TEXT, para))
    return out


class ManuscriptExporter:
    """Export manuscripts to various publishing formats."""

    def __init__(self, manuscript: Manuscript):
        """Initialize exporter with manuscript."""
        self.manuscript = manuscript

    # ------------------------------------------------------------------
    # Multi-format document export (Word / RTF / TXT / ODT / ODS)
    # ------------------------------------------------------------------
    def export_document(
        self,
        output_path: str,
        fmt: str,
        chapters: Optional[List[Chapter]] = None,
        title_page: bool = True,
        centre_breaks: bool = False,
    ) -> bool:
        """Export ``chapters`` (default: the whole manuscript) to
        ``output_path`` in ``fmt`` — one of ``docx``, ``rtf``,
        ``txt``, ``odt``, ``ods``. ``title_page`` adds the book title +
        author heading (used for whole-book exports, skipped for a
        single chapter). ``centre_breaks`` (the export dialog's "Mark
        scene breaks", 7.4) centres each scene-break line, as a standard
        manuscript does; off, the output is as before. Returns True on
        success.

        Dependency-free: DOCX reuses python-docx (already a project
        dep); RTF, TXT, ODT and ODS are written directly, so no
        pandoc / LibreOffice / odfpy install is required."""
        chapters = (self.manuscript.chapters
                    if chapters is None else chapters)
        fmt = (fmt or "").lower()
        writers = {
            "docx": self._write_docx,
            "rtf": self._write_rtf,
            "txt": self._write_txt,
            "odt": self._write_odt,
            "ods": self._write_ods,
        }
        writer = writers.get(fmt)
        if writer is None:
            print(f"[export] unknown document format: {fmt}")
            return False
        self._centre_breaks = bool(centre_breaks)
        try:
            return writer(output_path, chapters, title_page)
        except Exception as e:
            print(f"[export] {fmt} export failed: {e}")
            return False

    def _centre(self) -> bool:
        return bool(getattr(self, "_centre_breaks", False))

    def _centred(self, para: str) -> bool:
        """A scene-break line, centred (only with "Mark scene breaks", 7.4)."""
        return self._centre() and is_scene_break(para)

    def _write_docx(
        self, output_path: str, chapters: List[Chapter],
        title_page: bool,
    ) -> bool:
        doc = Document()
        style = doc.styles['Normal']
        style.font.name = 'Times New Roman'
        style.font.size = Pt(12)
        parts = parts_of(self.manuscript)          # F.14: a compilation
        if title_page:
            title = doc.add_heading(self.manuscript.title, 0)
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if parts:
                doc.add_paragraph(_byline(self.manuscript.call, self.manuscript.author)
                                  ).alignment = WD_ALIGN_PARAGRAPH.CENTER
            elif self.manuscript.author:
                author = doc.add_paragraph(
                    f"by {self.manuscript.author}")
                author.alignment = WD_ALIGN_PARAGRAPH.CENTER
            doc.add_page_break()
            if parts:
                doc.add_paragraph().add_run("Contents").bold = True
                for part in parts:
                    doc.add_paragraph(part.title)
                doc.add_page_break()
        for i, chapter in enumerate(chapters):
            if is_part(chapter):
                doc.add_heading(chapter.title, 1).alignment = WD_ALIGN_PARAGRAPH.CENTER
                doc.add_paragraph(_byline(chapter.call)).alignment = WD_ALIGN_PARAGRAPH.CENTER
                if i < len(chapters) - 1:
                    doc.add_page_break()
                continue
            doc.add_heading(document_heading(chapter, i + 1), 2 if parts else 1)
            for what, text in document_parts(chapter.content, self._centre()):
                para = doc.add_paragraph()
                if what == CENTRED:
                    para.add_run(text)
                    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                else:
                    _add_runs(para, text)
            if i < len(chapters) - 1:
                doc.add_page_break()
        doc.save(output_path)
        return True

    def _write_txt(
        self, output_path: str, chapters: List[Chapter],
        title_page: bool,
    ) -> bool:
        lines: List[str] = []
        parts = parts_of(self.manuscript)          # F.14: a compilation
        if title_page:
            lines.append(self.manuscript.title or "Untitled")
            if parts:
                lines.append(_byline(self.manuscript.call, self.manuscript.author))
            elif self.manuscript.author:
                lines.append(f"by {self.manuscript.author}")
            lines.append("")
            lines.append("")
            if parts:
                lines += ["Contents", ""] + [p.title for p in parts] + ["", ""]
        for i, chapter in enumerate(chapters):
            if is_part(chapter):
                lines += [chapter.title.upper(), _byline(chapter.call), "", ""]
                continue
            lines.append(chapter.title or _say(f"Chapter {i + 1}"))
            lines.append("")
            for para in _paragraphs(chapter.content):
                lines.append(strip_markdown(para))
                lines.append("")
            lines.append("")
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines).rstrip() + "\n")
        return True

    def _write_rtf(
        self, output_path: str, chapters: List[Chapter],
        title_page: bool,
    ) -> bool:
        def esc(s: str) -> str:
            out = []
            for ch in (s or ""):
                o = ord(ch)
                if ch in "\\{}":
                    out.append("\\" + ch)
                elif o > 127:
                    # RTF signed 16-bit unicode escape + ASCII fallback.
                    out.append(
                        f"\\u{o if o < 32768 else o - 65536}?")
                else:
                    out.append(ch)
            return "".join(out)

        parts = [
            r"{\rtf1\ansi\ansicpg1252\deff0",
            r"{\fonttbl{\f0\froman Times New Roman;}}",
            r"\f0\fs24",
        ]
        compiled = parts_of(self.manuscript)       # F.14: a compilation
        if title_page:
            parts.append(
                r"\qc\b\fs36 " + esc(self.manuscript.title or "")
                + r"\b0\fs24\par")
            if compiled:
                parts.append(r"\qc " + esc(_byline(self.manuscript.call,
                                                    self.manuscript.author)) + r"\par")
            elif self.manuscript.author:
                parts.append(
                    r"\qc by " + esc(self.manuscript.author) + r"\par")
            parts.append(r"\ql\par")
            if compiled:
                parts.append(r"\page\b Contents\b0\par")
                parts += [esc(p.title) + r"\par" for p in compiled]
        for i, chapter in enumerate(chapters):
            if is_part(chapter):
                parts.append(r"\page\qc\b\fs36 " + esc(chapter.title) + r"\b0\fs24\par"
                             + r"\qc " + esc(_byline(chapter.call)) + r"\par\ql\page")
                continue
            parts.append(
                r"\b\fs30 "
                + esc(chapter.title or _say(f"Chapter {i + 1}"))
                + r"\b0\fs24\par")
            for para in _paragraphs(chapter.content):
                style, text = get_line_style(para)
                if self._centred(para):
                    parts.append(r"\qc " + esc(para.strip()) + r"\par\ql")
                    continue
                if style != MarkdownStyle.NORMAL:
                    parts.append(r"\qc " + esc(text.strip()) + r"\par\ql")
                    continue
                runs = []
                for chunk, bold, italic in inline_runs(para):
                    on = (r"\b " if bold else "") + (r"\i " if italic else "")
                    off = (r"\b0 " if bold else "") + (r"\i0 " if italic else "")
                    runs.append(on + esc(chunk) + off)
                parts.append("".join(runs) + r"\par")
            parts.append(r"\par")
        parts.append("}")
        with open(output_path, "w", encoding="ascii",
                   errors="ignore") as f:
            f.write("\n".join(parts))
        return True

    def _write_odt(
        self, output_path: str, chapters: List[Chapter],
        title_page: bool,
    ) -> bool:
        body: List[str] = []
        parts = parts_of(self.manuscript)          # F.14: a compilation
        if title_page:
            body.append(
                '<text:h text:outline-level="1">'
                + _xml_escape(self.manuscript.title or "")
                + '</text:h>')
            if parts:
                body.append('<text:p>' + _xml_escape(
                    _byline(self.manuscript.call, self.manuscript.author)) + '</text:p>')
            elif self.manuscript.author:
                body.append(
                    '<text:p>by '
                    + _xml_escape(self.manuscript.author)
                    + '</text:p>')
            if parts:
                body.append('<text:p>Contents</text:p>')
                body += ['<text:p>' + _xml_escape(p.title) + '</text:p>' for p in parts]
        for i, chapter in enumerate(chapters):
            if is_part(chapter):
                body.append('<text:h text:outline-level="1">' + _xml_escape(chapter.title)
                            + '</text:h><text:p>' + _xml_escape(_byline(chapter.call))
                            + '</text:p>')
                continue
            body.append(
                f'<text:h text:outline-level="{2 if parts else 1}">'
                + _xml_escape(chapter.title or _say(f"Chapter {i + 1}"))
                + '</text:h>')
            for para in _paragraphs(chapter.content):
                if self._centred(para):
                    body.append('<text:p text:style-name="SceneBreak">'
                                + _xml_escape(para.strip()) + '</text:p>')
                    continue
                body.append(
                    '<text:p>' + _xml_escape(strip_markdown(para)) + '</text:p>')
        content = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<office:document-content '
            'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:'
            'office:1.0" '
            'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:'
            'text:1.0"' + (_ODT_CENTRE_NS if self._centre() else '')
            + ' office:version="1.2">'
            + (_ODT_CENTRE_STYLE if self._centre() else '')
            + '<office:body><office:text>'
            + "".join(body) +
            '</office:text></office:body></office:document-content>')
        self._write_odf_zip(
            output_path,
            "application/vnd.oasis.opendocument.text", content)
        return True

    def _write_ods(
        self, output_path: str, chapters: List[Chapter],
        title_page: bool,
    ) -> bool:
        def cell(value: str, numeric: bool = False) -> str:
            if numeric:
                return (
                    '<table:table-cell office:value-type="float" '
                    f'office:value="{value}"><text:p>{value}'
                    '</text:p></table:table-cell>')
            return (
                '<table:table-cell office:value-type="string">'
                '<text:p>' + _xml_escape(value)
                + '</text:p></table:table-cell>')

        def row(cells: List[str]) -> str:
            return ('<table:table-row>' + "".join(cells)
                    + '</table:table-row>')

        rows = [row([cell(_say("Chapter")), cell("Words"),
                     cell("Content")])]
        for i, ch in enumerate(chapters):
            if is_part(ch):                      # F.14: where a manuscript starts
                rows.append(row([cell(ch.title), cell(str(ch.words), numeric=True),
                                 cell(_byline(ch.call))]))
                continue
            text = "\n\n".join(strip_markdown(p) for p in _paragraphs(ch.content))
            words = str(len((ch.content or "").split()) - sum(   # 7.4: a "#" is not a word
                1 for p in _paragraphs(ch.content) if self._centred(p)))
            rows.append(row([
                cell(ch.title or _say(f"Chapter {i + 1}")),
                cell(words, numeric=True),
                cell(text)]))
        content = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<office:document-content '
            'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:'
            'office:1.0" '
            'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:'
            'table:1.0" '
            'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:'
            'text:1.0" office:version="1.2">'
            '<office:body><office:spreadsheet>'
            '<table:table table:name="Manuscript">'
            + "".join(rows) +
            '</table:table>'
            '</office:spreadsheet></office:body>'
            '</office:document-content>')
        self._write_odf_zip(
            output_path,
            "application/vnd.oasis.opendocument.spreadsheet",
            content)
        return True

    @staticmethod
    def _write_odf_zip(
        output_path: str, mimetype: str, content_xml: str,
    ) -> None:
        """Write a minimal but valid OpenDocument package: the
        ``mimetype`` entry MUST be first and stored uncompressed, then
        the manifest and content."""
        manifest = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<manifest:manifest '
            'xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:'
            'manifest:1.0" manifest:version="1.2">'
            f'<manifest:file-entry manifest:full-path="/" '
            f'manifest:media-type="{mimetype}"/>'
            '<manifest:file-entry manifest:full-path="content.xml" '
            'manifest:media-type="text/xml"/>'
            '</manifest:manifest>')
        with zipfile.ZipFile(
                output_path, "w", zipfile.ZIP_DEFLATED) as z:
            # mimetype first, STORED (uncompressed), no compression.
            zi = zipfile.ZipInfo("mimetype")
            zi.compress_type = zipfile.ZIP_STORED
            z.writestr(zi, mimetype)
            z.writestr("META-INF/manifest.xml", manifest)
            z.writestr("content.xml", content_xml)

    def export_to_docx(self, output_path: str) -> bool:
        """Export the whole manuscript as a Word document. Thin
        wrapper over the shared ``export_document`` writer so the
        existing callers (Export menu) keep working."""
        return self.export_document(output_path, "docx")

    def export_for_kindle(self, output_path: str) -> bool:
        """
        Export manuscript for Kindle Direct Publishing (EPUB format).

        KDP accepts EPUB, MOBI, and Word formats. EPUB is recommended.
        Every chapter's text is escaped XHTML with real italics and bold;
        scene breaks are a centered "* * *"; each chapter has its own file
        and a table-of-contents entry; the book's identifier is stable
        for the same title and author (9.2).
        """
        try:
            book = epub.EpubBook()
            title = self.manuscript.title or "Untitled"
            author = self.manuscript.author or ""
            book.set_identifier(
                "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL,
                                             f"writingaid:{title}:{author}")))
            book.set_title(title)
            book.set_language('en')
            if author:
                book.add_author(author)
            style = epub.EpubItem(
                uid="style", file_name="style/book.css", media_type="text/css",
                content=EPUB_CSS)
            book.add_item(style)

            epub_chapters = []
            parts = parts_of(self.manuscript)       # F.14: a compilation
            spine_items, toc, i = [], [], 0
            for chapter in self.manuscript.chapters:
                if is_part(chapter):
                    page = epub.EpubHtml(title=chapter.title, lang='en',
                                         file_name=f'part_{len(toc) + 1:03d}.xhtml')
                    page.add_item(style)
                    page.content = (f'<h1>{html.escape(chapter.title, quote=False)}</h1>'
                                    f'<p class="break">'
                                    f'{html.escape(_byline(chapter.call), quote=False)}</p>')
                    book.add_item(page)
                    spine_items.append(page)
                    toc.append((page, []))
                    continue
                i += 1
                heading, body = epub_chapter(chapter, i)
                c = epub.EpubHtml(title=heading, file_name=f'chapter_{i:03d}.xhtml', lang='en')
                c.add_item(style)
                c.content = "".join(body)
                book.add_item(c)
                epub_chapters.append(c)
                spine_items.append(c)
                if toc:
                    toc[-1][1].append(c)

            # One table of contents: a compilation's lists each part's chapters.
            book.toc = tuple((epub.Section(pg.title, href=pg.file_name), tuple(chs)) if chs
                             else pg for pg, chs in toc) if parts else tuple(epub_chapters)
            book.add_item(epub.EpubNcx())
            book.add_item(epub.EpubNav())
            book.spine = ['nav'] + (spine_items if parts else epub_chapters)
            epub.write_epub(output_path, book)
            return True

        except Exception as e:
            print(f"Error exporting for Kindle: {e}")
            return False

    def export_for_barnes_noble(self, output_path: str) -> bool:
        """
        Export manuscript for Barnes & Noble Press (EPUB format).

        Barnes & Noble Press requires EPUB format.
        Similar to Kindle but with B&N-specific requirements.
        """
        # B&N Press uses standard EPUB format
        return self.export_for_kindle(output_path)

    def export_publisher_ready(self, output_path: str, kind: str = "Novel",
                               project: Any = None) -> bool:
        """
        Export manuscript in standard manuscript format (DOCX) for agent
        submissions: see ``standard_manuscript`` (9.2). Title page with an
        approximate word count, a running header "Surname / Title / N",
        12pt Times New Roman, double-spaced, 1-inch margins, half-inch
        indents, each chapter on a new page, "#" scene breaks, real
        italics.

        With ``project`` (D.13b, 7.4's answer), the scenes the writer
        marked always get the centred "#" too, in the exported copy only;
        a chapter without markers is written exactly as before.
        """
        try:
            from src.export import standard_manuscript
            return standard_manuscript.write(self._with_scene_marks(project), output_path,
                                             kind=kind)
        except Exception as e:
            print(f"Error exporting publisher-ready manuscript: {e}")
            return False

    def _with_scene_marks(self, project: Any) -> Any:
        """The manuscript, or a copy whose chapters carry a "#" at each
        marked scene (7.4's markers). Nothing is changed in the project."""
        if project is None:
            return self.manuscript
        try:
            from src.data import scene_marks
            if not scene_marks.any_marks(project):
                return self.manuscript
            chapters = list(self.manuscript.chapters)
            marked = scene_marks.with_breaks(project, chapters)
            if all(a is b for a, b in zip(marked, chapters)):
                return self.manuscript
            try:
                return self.manuscript.model_copy(update={"chapters": marked})
            except Exception:
                import copy
                dup = copy.copy(self.manuscript)
                dup.chapters = marked
                return dup
        except Exception as e:                       # the export goes ahead unmarked
            print(f"[export] scene breaks not marked: {e}")
            return self.manuscript

    def export_outline_to_docx(self, output_path: str, include_notes: bool = True,
                               include_todos: bool = True) -> bool:
        """Export chapter plans/outlines as a Word document.

        This exports the chapter PLANS (not content) as a book outline.
        Useful for planning, sharing with editors, or keeping as reference.

        Args:
            output_path: Path to save the document
            include_notes: Whether to include chapter notes
            include_todos: Whether to include chapter todos

        Returns:
            True if successful, False otherwise
        """
        try:
            doc = Document()

            # Set up document styles
            style = doc.styles['Normal']
            font = style.font
            font.name = 'Times New Roman'
            font.size = Pt(12)

            # Title page
            title = doc.add_heading(f"{self.manuscript.title} - Book Outline", 0)
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER

            if self.manuscript.author:
                author = doc.add_paragraph(f"by {self.manuscript.author}")
                author.alignment = WD_ALIGN_PARAGRAPH.CENTER

            # Add outline summary
            doc.add_paragraph()
            summary = doc.add_paragraph()
            summary.add_run("Outline Summary").bold = True
            doc.add_paragraph(_say(f"Total Chapters: {len(self.manuscript.chapters)}"))

            # Count chapters with plans (check both legacy and new planning)
            chapters_with_plans = sum(
                1 for ch in self.manuscript.chapters
                if (ch.planning.outline and ch.planning.outline.strip()) or (ch.plan and ch.plan.strip())
            )
            doc.add_paragraph(_say(f"Chapters with Plans: {chapters_with_plans}"))

            # Count total todos
            total_todos = sum(len(ch.planning.todos) for ch in self.manuscript.chapters)
            completed_todos = sum(
                sum(1 for todo in ch.planning.todos if todo.completed)
                for ch in self.manuscript.chapters
            )
            if total_todos > 0:
                doc.add_paragraph(f"Writing Tasks: {completed_todos}/{total_todos} completed")

            doc.add_page_break()

            # Table of Contents style overview
            toc_heading = doc.add_heading(_say("Chapter Overview"), 1)

            for i, chapter in enumerate(self.manuscript.chapters, 1):
                # Check both planning.outline and legacy plan field
                outline = chapter.planning.outline or chapter.plan
                has_plan = "✓" if (outline and outline.strip()) else "○"
                word_count = chapter.word_count or 0
                status = f"({word_count} words)" if word_count > 0 else "(not started)"
                doc.add_paragraph(f"{has_plan} " + _say(f"Chapter {i}: ") + f"{chapter.title} {status}")

            doc.add_page_break()

            # Detailed chapter plans
            doc.add_heading(_say("Detailed Chapter Plans"), 1)

            for chapter in self.manuscript.chapters:
                # Chapter heading
                chapter_heading = doc.add_heading(_say(f"Chapter {chapter.number}: ") + chapter.title, 2)

                # Chapter metadata
                meta = doc.add_paragraph()
                meta.add_run(f"Word Count: ").bold = True
                meta.add_run(f"{chapter.word_count or 0} words")

                # Description (new field)
                if chapter.planning.description and chapter.planning.description.strip():
                    doc.add_paragraph()
                    desc_label = doc.add_paragraph()
                    desc_label.add_run("Description:").bold = True

                    desc_paragraphs = chapter.planning.description.strip().split('\n')
                    for para in desc_paragraphs:
                        if para.strip():
                            p = doc.add_paragraph(para.strip())
                            p.paragraph_format.left_indent = Inches(0.25)

                # Chapter outline/plan (check planning.outline first, then legacy plan)
                outline = chapter.planning.outline or chapter.plan
                doc.add_paragraph()
                plan_label = doc.add_paragraph()
                plan_label.add_run(_say("Chapter Outline:")).bold = True

                if outline and outline.strip():
                    # Split plan into paragraphs for better formatting
                    plan_paragraphs = outline.strip().split('\n')
                    for para in plan_paragraphs:
                        if para.strip():
                            p = doc.add_paragraph(para.strip())
                            p.paragraph_format.left_indent = Inches(0.25)
                else:
                    no_plan = doc.add_paragraph("(No outline written yet)")
                    no_plan.italic = True
                    no_plan.paragraph_format.left_indent = Inches(0.25)

                # Todos (new field)
                if include_todos and chapter.planning.todos:
                    doc.add_paragraph()
                    todos_label = doc.add_paragraph()
                    todos_label.add_run("Writing Tasks:").bold = True

                    for todo in chapter.planning.todos:
                        check = "☑" if todo.completed else "☐"
                        priority_marker = ""
                        if todo.priority == "high":
                            priority_marker = " [HIGH]"
                        elif todo.priority == "low":
                            priority_marker = " [low]"

                        p = doc.add_paragraph(f"{check} {todo.text}{priority_marker}")
                        p.paragraph_format.left_indent = Inches(0.25)

                # Chapter notes (check planning.notes first, then legacy notes)
                notes = chapter.planning.notes_as_text or chapter.notes
                if include_notes and notes and notes.strip():
                    doc.add_paragraph()
                    notes_label = doc.add_paragraph()
                    notes_label.add_run("Notes:").bold = True

                    notes_paragraphs = notes.strip().split('\n')
                    for para in notes_paragraphs:
                        if para.strip():
                            p = doc.add_paragraph(para.strip())
                            p.paragraph_format.left_indent = Inches(0.25)

                # Add separator between chapters
                doc.add_paragraph()
                doc.add_paragraph("─" * 50)
                doc.add_paragraph()

            # Save document
            doc.save(output_path)
            return True

        except Exception as e:
            print(f"Error exporting outline to DOCX: {e}")
            return False

    def get_manuscript_statistics(self) -> dict:
        """Get manuscript statistics for submission purposes."""
        chapters = [c for c in self.manuscript.chapters if not is_part(c)]   # F.14
        total_words = sum(chapter.word_count for chapter in chapters)
        total_chapters = len(chapters)

        # Estimate pages (250 words per page is standard)
        estimated_pages = total_words / 250

        return {
            'total_words': total_words,
            'total_chapters': total_chapters,
            'estimated_pages': int(estimated_pages),
            'title': self.manuscript.title,
            'author': self.manuscript.author
        }
