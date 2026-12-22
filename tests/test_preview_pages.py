"""The preview's pages (E.6; docs/publishing/pieces/289-E.6-the-preview-what-
a-page-will-look-like.md): each look made from its export's own code, on
copies, with nothing private and nothing fetched. No screen and no model."""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import sys
import zipfile
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.export import preview_pages as pp
from src.export import standard_manuscript as sm
from src.export.manuscript_exporter import EPUB_CSS, ManuscriptExporter
from src.models import project_kind as pk
from src.models.project import Annotation, Chapter, Manuscript, WriterProject

ROOT = Path(__file__).resolve().parent.parent
BEFORE_J = ROOT / "tests" / "fixtures" / "before_phase_j"
KEYS = ["manuscript", "ebook", "print"]
CONTACT = {"name": "P Real", "address": "1 Road\nTown", "phone": "0161 555 0177", "email": "e@x"}
TEXTS = [
    "The *storm* broke & fell.\n\nShe **ran**.\n\n***\n\n# A Silver Tide\n\nAfter <it>.\n"
    "A second line.\n\n## Later\n\nDone.",
    "One line.\nTwo line.\n#\nThree *line*.", "", "***\n\nA break first.",
    "Crlf one.\r\n\r\nCrlf two.\r\n \r\nthree"]
TITLES = ["A Silver Tide", "", "Prologue", "Chapter 4", "Ends & <odd>"]


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def contact(monkeypatch):
    from src.data import writer_contact
    monkeypatch.setattr(writer_contact, "load", lambda config=None: dict(CONTACT))


def _book():
    ms = Manuscript(title="Silver & Tide", author="Perry Slaughter")
    ms.chapters = [Chapter(id=f"c{i}", number=i + 1, title=n, content=t)
                   for i, (n, t) in enumerate(zip(TITLES, TEXTS))]
    return ms


@pytest.fixture
def project():
    p = WriterProject(name="Invented")
    mine = _book()
    p.manuscript.title, p.manuscript.author = mine.title, mine.author
    p.manuscript.chapters = mine.chapters
    pk.set_current(p)
    yield p
    pk.set_current(None)


def _chapter(content, title="The Pier", **more):
    return Chapter(id="n1", number=1, title=title, content=content, **more)


def _with(project, chapter):
    project.manuscript.chapters = [chapter]
    return chapter


def _rules(page, css):
    """The style's one rule for ``css``, as {name: value}."""
    body = re.search(r"(?m)^" + re.escape(css) + r" \{([^}]*)\}", page.html).group(1)
    return {k.strip(): v.strip() for k, v in (x.split(":") for x in body.split(";") if ":" in x)}


def _body(page):
    return page.html.split("<body>", 1)[1].rsplit("</body>", 1)[0]


# ── Which looks ────────────────────────────────────────────────────────

def test_a_novels_three_looks_and_the_first_follows_the_route(tmp_path, project):
    from src.data import publishing_goal as pg
    looks = pp.looks(project, None)
    assert [x.key for x in looks] == KEYS
    assert [x.name for x in looks] == ["Manuscript page", "E-book", "Printed page"]
    assert [x.exact for x in looks] == [False, False, True]
    assert [x.export for x in looks] == ["publisher", "kindle", "print"]
    assert all(x.tip.startswith(x.name) for x in looks)
    assert pp.first_look(project, None) == "manuscript"                # no route stored
    path = tmp_path / "p.writerproj"
    project.save_project(str(path))
    pg.set_route(project, None, "self")
    assert pp.first_look(project, None) == "ebook"
    pg.set_route(project, None, "agent")
    assert pp.first_look(project, None) == "manuscript"


@pytest.mark.parametrize("kind", [k for k in pk.KINDS if k != "novel"])
def test_another_kind_keeps_the_printed_page_last(project, kind):
    pk.set_kind(project, kind)                                 # its own looks: test_preview_kinds
    assert [x.key for x in pp.looks(project, None)][-1] == "print"
    assert not {"manuscript", "ebook"} & {x.key for x in pp.looks(project, None)}
    assert pp.page(project, None, project.manuscript.chapters[0], "print").html


# ── Manuscript page ────────────────────────────────────────────────────

def test_the_manuscript_page_is_the_word_files_figures(project):
    page = pp.page(project, None, project.manuscript.chapters[0], "manuscript")
    p = _rules(page, "p")
    assert p == {"font-family": "'Times New Roman'", "font-size": "12px", "margin": "0px",
                 "line-height": "200%", "text-indent": "36px"}
    assert _rules(page, "p.drop")["margin-top"] == "180px"
    assert (page.paper.width, page.paper.height, page.paper.margin) == (612, 792, 72)
    assert page.header == "Slaughter / Silver & Tide / "
    body = _body(page)
    assert '<p class="drop">Chapter 1</p><p class="centred">A Silver Tide</p>' in body
    assert "<p>The <i>storm</i> broke &amp; fell.</p><p>She <b>ran</b>.</p>" in body
    assert '<p class="centred">#</p><p>After &lt;it&gt;.<br>A second line.</p>' in body  # its title, once
    assert CONTACT["phone"] not in page.html


def test_one_figure_changed_is_changed_in_both(project, tmp_path, monkeypatch):
    """Danger 13: the Word file and the page cannot drift."""
    from docx import Document
    from docx.shared import Inches, Pt
    for name, value in (("SIZE", Pt(14)), ("FONT", "Courier New"), ("SPACING", 1.5),
                        ("INDENT", Inches(0.25)), ("MARGIN", Inches(1.5)),
                        ("CHAPTER_DROP", Inches(2)), ("SCENE_BREAK", "~")):
        monkeypatch.setattr(sm, name, value)
    path = tmp_path / "b.docx"
    assert ManuscriptExporter(project.manuscript).export_publisher_ready(str(path), project=project)
    doc = Document(str(path))
    page = pp.page(project, None, project.manuscript.chapters[0], "manuscript")
    normal, p = doc.styles["Normal"], _rules(page, "p")
    assert p["font-size"] == f"{normal.font.size.pt:g}px" == "14px"
    assert p["font-family"] == f"'{normal.font.name}'" == "'Courier New'"
    assert p["line-height"] == f"{normal.paragraph_format.line_spacing * 100:g}%" == "150%"
    assert p["text-indent"] == f"{normal.paragraph_format.first_line_indent.pt:g}px" == "18px"
    section = doc.sections[-1]
    assert page.paper.margin == section.left_margin.pt == 108
    assert (page.paper.width, page.paper.height) == (section.page_width.pt, section.page_height.pt)
    assert page.paper.header == section.header_distance.pt
    heading = next(x for x in doc.paragraphs if x.text == "Chapter 1")
    assert _rules(page, "p.drop")["margin-top"] == f"{heading.paragraph_format.space_before.pt:g}px"
    assert "~" in [x.text for x in doc.paragraphs] and '<p class="centred">~</p>' in page.html
    assert section.header.paragraphs[0].text.strip() == page.header.strip()


def test_the_scenes_the_writer_marked_are_on_the_page(project, tmp_path):
    from src.data import scene_marks
    ch = _with(project, _chapter("One begins.\n\nTwo begins.\n\nThree begins."))
    project.save_project(str(tmp_path / "p.writerproj"))
    scene_marks.add(project, ch.id, ch.content, [1])
    page = pp.page(project, None, ch, "manuscript")
    assert '<p>One begins.</p><p class="centred">#</p><p>Two begins.</p>' in page.html
    assert "#" not in ch.content
    assert '"break"' not in _body(pp.page(project, None, ch, "ebook"))   # as the e-book


# ── E-book and Printed page ────────────────────────────────────────────

def test_the_ebook_page_is_what_the_epub_holds(project, tmp_path):
    path = tmp_path / "b.epub"
    assert ManuscriptExporter(project.manuscript).export_for_kindle(str(path))
    with zipfile.ZipFile(path) as z:
        css = z.read("EPUB/style/book.css").decode()
        for i, ch in enumerate(project.manuscript.chapters, 1):
            page = pp.page(project, None, ch, "ebook")
            body = z.read(f"EPUB/chapter_{i:03d}.xhtml").decode()
            held = body.split("<body>", 1)[1].rsplit("</body>", 1)[0]
            assert "".join(held.split()) == "".join(_body(page).split()), ch.title
            assert css == EPUB_CSS and css in page.html
            assert page.paper is None and page.header is None


def test_the_printed_page_is_the_document_the_printer_is_given(project):
    from src.ui import print_manuscript as pm
    for ch in project.manuscript.chapters:
        assert pp.page(project, None, ch, "print").html == pm.single_chapter_html(ch)


def test_the_printed_pages_break_where_the_printers_do(app, project, tmp_path):
    """Printed to a file as ``_print_html_with_dialog`` prints it."""
    from PyQt6.QtCore import QMarginsF, QSizeF
    from PyQt6.QtGui import QPageLayout, QPageSize, QTextDocument
    from PyQt6.QtPdf import QPdfDocument
    from PyQt6.QtPrintSupport import QPrinter
    from src.ui import print_manuscript as pm
    ch = _with(project, _chapter("\n\n".join(["She counted the boats again, slowly. " * 9] * 40)))
    page = pp.page(project, None, ch, "print")
    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    printer.setOutputFileName(str(tmp_path / "p.pdf"))
    m = pm.MARGIN_MM
    printer.setPageLayout(QPageLayout(
        QPageSize(QPageSize.PageSizeId.Letter), QPageLayout.Orientation.Portrait,
        QMarginsF(m, m, m, m), QPageLayout.Unit.Millimeter))
    doc = QTextDocument()
    doc.setHtml(page.html)
    doc.print(printer)
    pdf = QPdfDocument(None)
    pdf.load(str(tmp_path / "p.pdf"))
    k = page.per_point(app.primaryScreen().logicalDotsPerInchY())
    mine = QTextDocument()
    mine.setHtml(page.html)
    mine.setDocumentMargin(page.paper.margin * k)
    mine.setPageSize(QSizeF(page.paper.width * k, page.paper.height * k))
    assert mine.pageCount() == pdf.pageCount() > 5
    assert page.paper.numbered and pdf.getAllText(0).text().strip().endswith("1")
    pdf.close()


def test_the_lifts_changed_no_export(tmp_path):
    """Every file inside the Word file and the EPUB, as before E.6, for a
    manuscript and for a compilation."""
    from src.export.compilation import Compilation, PartPage
    ms = _book()
    parts = [PartPage("Book A", "Novella", 10), PartPage("Book B", "Novella", 10)]
    chs = ms.chapters
    comp = Compilation("All", ms.author, "Collection", parts,
                       [parts[0], *chs[:2], parts[1], *chs[2:]], 20)
    got = {}
    for tag, m in (("ms", ms), ("comp", comp)):
        sm.write(m, str(tmp_path / "a.docx"), contact=CONTACT_BEFORE)
        assert ManuscriptExporter(m).export_for_kindle(str(tmp_path / "a.epub"))
        for f in ("a.docx", "a.epub"):
            with zipfile.ZipFile(tmp_path / f) as z:
                for n in z.namelist():
                    data = re.sub(rb'<meta property="dcterms:modified">[^<]*', b"", z.read(n))
                    got[f"{tag}/{f}/{n}"] = hashlib.sha256(data).hexdigest()
    before = json.loads((ROOT / "tests/data/before_e6_exports.json").read_text())["files"]
    assert len(before) > 20
    assert {k: got.get(k) for k in before} == before


CONTACT_BEFORE = {"name": "P Real", "address": "1 Road\nTown", "phone": "1", "email": "e"}


# ── Private, and from outside ──────────────────────────────────────────

PLANTED = ["PLANTED annotation", "PLANTED plan", "PLANTED notes", "PLANTED outline",
           "PLANTED secret", "PLANTED reach", "Thaddeus Wrenfold", "PLANTED comment",
           "PLANTED draft", "0161 555 0177", "1 Road"]


@pytest.mark.parametrize("look", KEYS)
def test_nothing_private_is_on_a_page(project, tmp_path, look):
    """Danger 12, as X.14's test plants them."""
    from src.data import reader_notes, sources_store
    from src.models.project import Character
    ch = _with(project, _chapter("Mara ran to the pier.", plan="PLANTED plan", notes="PLANTED notes"))
    ch.annotations = [Annotation(id="a1", line_number=1, content="PLANTED annotation")]
    ch.planning.outline, ch.planning.description = "PLANTED outline", "PLANTED outline"
    ch.add_revision(notes="PLANTED comment", content="PLANTED draft")
    project.characters.append(Character(id="p1", name="Mara", character_type="major", secret="PLANTED secret",
                                        notes="PLANTED notes"))
    project.save_project(str(tmp_path / "p.writerproj"))
    sources_store.add(project, "Harbour clerk", "person", reach="PLANTED reach", on_record=False)
    reader_notes.save(project, {"format_version": 1, "imports": [], "manuscripts": {"main": {
        "notes": [{"id": "r1", "fp": "x", "import": "", "reader": "Thaddeus Wrenfold",
                   "kind": "comment", "text": "PLANTED comment", "quote": "", "offset": 0,
                   "place": "", "page": "", "when": "", "dismissed": False}]}}})
    pk.set_true_story(project, True)
    page = pp.page(project, None, ch, look)
    said = page.html + (page.header or "")
    assert "Mara ran to the pier." in said
    assert [x for x in PLANTED if x in said] == []


RICH = ('<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.0//EN" "http://www.w3.org/TR/x.dtd"><html><head>'
        '<style type="text/css">@import url("http://x/y.css"); p { color: #111; background: url(http://x/b.png); }'
        '</style><link rel="stylesheet" href="http://x/z.css"></head><body><p>Look at '
        '<a href="http://x/page">the boats</a> and <img src="file:///Users/me/secret.png" /> again.</p>'
        '<p>He typed src= in a letter.</p><script src="http://x/s.js"></script></body></html>')


@pytest.mark.parametrize("look", KEYS)
def test_no_page_fetches_anything(app, project, look):
    # Print uses the kept HTML only while it says what the text says (19 Dec).
    said = ("Look at the boats and again.\n\nHe typed src= in a letter." if look == "print"
            else "Look at the boats <img src='http://x/i.png'> again.")
    ch = _with(project, _chapter(said, html_content=RICH))
    got = pp.page(project, None, ch, look).html
    if look == "print":
        for word in ("http", "file:", "url(", "@import", "<link", "<script", "<img", "href"):
            assert word not in got, word
        assert "He typed src= in a letter." in got and "[picture]" in got and "the boats" in got
    else:
        assert not re.search(r"<[^>]*(?:src|href)\s*=", got) and "&lt;img" in got
    plain = pp.page(project, None, _chapter("Mara ran."), look).html
    assert not any(word in plain for word in ("http", "file:", "src="))


# ── It only reads ──────────────────────────────────────────────────────

@pytest.mark.parametrize("name", ["hybrid", "novel_novellas", "novel_plain"])
def test_making_a_page_changes_nothing(tmp_path, name):
    import shutil
    shutil.copytree(BEFORE_J / name, tmp_path / name)
    path = next((tmp_path / name).glob("*.writerproj"))
    p = WriterProject.load_project(str(path))
    pk.set_current(p)

    def files():
        return {f: f.read_bytes() for f in (tmp_path / name).rglob("*") if f.is_file()}
    try:
        before, model, opened = files(), p.model_dump_json(), p.active_subproject_id
        made = 0
        for scope, ms in p.iter_manuscripts():
            for look in pp.looks(p, scope):
                for ch in ms.chapters:
                    assert pp.page(p, scope, ch, look.key).html
                    made += 1
        assert made
        assert files() == before and p.model_dump_json() == model
        assert p.active_subproject_id == opened
    finally:
        pk.set_current(None)


def test_a_subproject_that_is_not_open_is_read_in_its_own_kind(tmp_path):
    """As ``as_manuscript`` answers for it, and the open one stays open."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import kind_samples
    p = kind_samples.build_hybrid(tmp_path / "hybrid")
    pk.set_current(p)
    try:
        kinds = {scope: pk.kind_of(p, scope) for scope, _ms in p.iter_manuscripts()}
        assert len(set(kinds.values())) > 1
        opened = pk.kind_of(p)
        for scope, ms in p.iter_manuscripts():
            assert ([x.key for x in pp.looks(p, scope)] == KEYS) == (kinds[scope] == "novel")
            ch = copy.copy(ms.chapters[0])
            ch.title = ""
            page = pp.page(p, scope, ch, "manuscript")       # the heading's word is its kind's
            with pk.as_manuscript(p, scope):
                assert f">{pk.say(None, f'Chapter {ch.number}')}</p>" in page.html
            assert page.header.endswith(f"{ms.title} / ")
            assert pk.kind_of(p) == opened
    finally:
        pk.set_current(None)


# ── Any part ───────────────────────────────────────────────────────────

ODD = {"empty": "", "blank": "\n \n\n", "only its heading": "# The Pier", "a break first": "***\n\nThen.",
       "windows lines": "One.\r\n\r\nTwo.\r\n", "single lines": "One.\nTwo.\n\n",
       "verse": "One,\ntwo,\nthree.\n\n\n\nFour.", "long": "\n\n".join(["Word " * 100] * 100)}


@pytest.mark.parametrize("look", KEYS)
@pytest.mark.parametrize("name", list(ODD))
def test_any_part_gives_a_page_and_each_line_its_place(app, project, look, name):
    from PyQt6.QtGui import QTextDocument
    text = ODD[name]
    page = pp.page(project, None, _with(project, _chapter(text)), look)
    doc = QTextDocument()
    doc.setHtml(page.html)
    lines = text.replace("\r\n", "\n").split("\n")
    assert len(page.anchors) == len(lines)
    assert page.anchors == sorted(page.anchors)
    for line, block in zip(lines, page.anchors):
        assert doc.findBlockByNumber(block).isValid()
        words = line.strip().lstrip("#").strip()
        if words and words != "***" and not line.startswith("#"):
            assert words in doc.findBlockByNumber(block).text().replace("\u2028", "\n"), line


def test_a_line_keeps_its_place_past_a_marked_scene(app, project, tmp_path):
    from PyQt6.QtGui import QTextDocument
    from src.data import scene_marks
    ch = _with(project, _chapter("One begins.\n\nTwo begins.\n\nThree begins."))
    project.save_project(str(tmp_path / "p.writerproj"))
    scene_marks.add(project, ch.id, ch.content, [1])
    page = pp.page(project, None, ch, "manuscript")
    doc = QTextDocument()
    doc.setHtml(page.html)
    assert [doc.findBlockByNumber(page.anchors[i]).text() for i in (0, 2, 4)] == [
        "One begins.", "Two begins.", "Three begins."]


def test_newer_text_on_a_copy_is_what_is_drawn(project):
    """E.7b passes a copy with what the editor holds."""
    ch = project.manuscript.chapters[1]
    live = copy.copy(ch)
    live.content = "Typed just now."
    for look in ("manuscript", "ebook"):
        page = pp.page(project, None, live, look)
        assert "Typed just now." in page.html and ">Chapter 2<" in page.html
    assert ch.content == TEXTS[1]
