"""Z.14: Export Paper (``src/export/paper_export.py``,
``src/ui/paper_export_ui.py``) and its place in the Export menu.

Written first; run in the test round (phase Z: built first, tested after).
Invented text and references; ``tmp_path``; no model."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from src.ai import paper_package as pp  # noqa: E402
from src.data import article_sources  # noqa: E402
from src.data import citations as cit  # noqa: E402
from src.data import references as refs  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.data import source_links as sl  # noqa: E402
from src.data import sources_store  # noqa: E402
from src.data import submission_store as store  # noqa: E402
from src.export import paper_export as pe  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import Chapter, Manuscript, WriterProject  # noqa: E402

INTRO = "Levels fell 40 percent in three summers.\n\n## Background\n\nThe council met.\n"
METHODS = "We read the weekly records.\n"
MAIN = store.scope_key(None)


@pytest.fixture(autouse=True)
def _fresh():
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)
    yield
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _ref(p, family, year, title):
    s = sources_store.add(p, f"{family} {year}", kind="article")
    refs.set_details(p, s["id"], authors=[{"family": family, "given": "A."}], year=year,
                     title=title, container="Water Journal")
    return sources_store.get(p, s["id"])


def _project(tmp_path, kind="academic"):
    p = WriterProject(name="Reservoir Study", manuscript=Manuscript(title="Reservoir Study"))
    p.project_path = str(tmp_path / f"{kind}.writerproj")
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Introduction", content=INTRO),
                             Chapter(id="c2", number=2, title="Methods", content=METHODS)]
    p.save_project(p.project_path)
    pk.set_kind(p, kind)
    return p


def _paper(tmp_path):
    """A paper with its package filled in, one reference cited and one not."""
    p = _project(tmp_path)
    cited = _ref(p, "Shaw", "2025", "Levels")
    _ref(p, "Marr", "2024", "Never cited")
    ch = p.manuscript.chapters[0]
    rs = cit.references(p)
    mark = cit.mark_for(next(r for r in rs if r["id"] == cited["id"]), rs)
    i = ch.content.index("three summers") + len("three summers")
    ch.content = ch.content[:i] + " " + mark + ch.content[i:]
    sl.make(ch, cited, mark, sl.line_of(ch.content, i))
    store.set_text(p, MAIN, pp.TITLE, "Water and Votes")
    store.set_text(p, MAIN, pp.AUTHORS, "Ann Writer, Ashford University")
    store.set_text(p, MAIN, pp.ABSTRACT, "[Length: 150 to 250 words]\n\nWe studied levels.")
    store.set_text(p, MAIN, pp.KEYWORDS, "reservoirs, drought, councils, water")
    store.set_text(p, MAIN, pp.ACKS, "Thanks to the water board.")
    return p


def _write(tmp_path, p, fmt, **k):
    path = tmp_path / f"out.{fmt}"
    assert pe.export(p, p.manuscript, str(path), fmt,
                     sources=article_sources.public_sources(p), **k)
    if fmt == "docx":
        from docx import Document
        return "\n".join(par.text for par in Document(str(path)).paragraphs)
    return path.read_text(encoding="utf-8")


# ── What it holds ───────────────────────────────────────────────────────

@pytest.mark.parametrize("fmt", ["md", "html", "docx"])
def test_each_format_holds_the_paper_in_order(tmp_path, fmt):
    p = _paper(tmp_path)
    out = _write(tmp_path, p, fmt)
    order = ["Water and Votes", "Ann Writer, Ashford University", "Abstract",
             "We studied levels.", "reservoirs, drought, councils, water", "Introduction",
             "(Shaw, 2025)", "Background", "Methods", "Acknowledgements",
             "Thanks to the water board.", "References", "Shaw, A. (2025)."]
    at = [out.find(w) for w in order]
    assert -1 not in at, [w for w, a in zip(order, at) if a < 0]
    assert at == sorted(at)
    assert "Never cited" not in out                           # an uncited reference
    assert "Length:" not in out                                # the length line is a prompt


@pytest.mark.parametrize("style, heading, mark", [
    ("apa7", "References", "(Shaw, 2025)"), ("mla9", "Works Cited", "(Shaw)"),
    ("ieee", "References", "[1]")])
def test_the_list_is_in_the_chosen_style_under_its_heading(tmp_path, style, heading, mark):
    p = _paper(tmp_path)
    assert cit.choose(p, style)
    out = _write(tmp_path, p, "md")
    assert f"## {heading}" in out and mark in out


def test_numbered_headings_on_and_off(tmp_path):
    p = _paper(tmp_path)
    off = _write(tmp_path, p, "md")
    on = _write(tmp_path, p, "md", numbered=True)
    assert "## Introduction" in off and "## 1 Introduction" not in off
    assert "## 1 Introduction" in on and "### 1.1 Background" in on and "## 2 Methods" in on
    assert "## Abstract" in on and "## References" in on       # never numbered
    assert "## Acknowledgements" in on


def test_one_section_keeps_the_papers_front_and_its_references(tmp_path):
    p = _paper(tmp_path)
    paper = pe.build(p, p.manuscript, None, p.manuscript.chapters[1],
                     article_sources.public_sources(p))
    text = pe.to_markdown(paper)
    assert paper.parts == 1 and "Methods" in text and "Introduction" not in text
    assert "Water and Votes" in text and "Abstract" in text


def test_an_empty_paper_writes_nothing(tmp_path):
    p = _project(tmp_path)
    p.manuscript.chapters = []
    path = tmp_path / "none.md"
    assert not pe.export(p, p.manuscript, str(path), "md")
    assert not path.exists()


# ── The Word file ───────────────────────────────────────────────────────

def _docx(tmp_path, p):
    from docx import Document
    path = tmp_path / "paper.docx"
    assert pe.export(p, p.manuscript, str(path), "docx",
                     sources=article_sources.public_sources(p))
    return Document(str(path))


def test_the_word_file_is_a_manuscript_page(tmp_path):
    from src.export import standard_manuscript as sm
    doc = _docx(tmp_path, _paper(tmp_path))
    normal = doc.styles["Normal"]
    assert normal.font.name == sm.FONT and normal.font.size == sm.SIZE
    assert normal.paragraph_format.line_spacing == sm.SPACING
    assert all(s.left_margin == sm.MARGIN and s.top_margin == sm.MARGIN for s in doc.sections)
    breaks = [i for i, par in enumerate(doc.paragraphs) if 'w:type="page"' in par._p.xml]
    texts = [par.text for par in doc.paragraphs]
    assert len(breaks) == 2
    assert texts.index("Abstract") < breaks[0] < texts.index("Introduction")
    assert breaks[1] < texts.index("References")
    entry = next(par for par in doc.paragraphs if par.text.startswith("Shaw, A."))
    assert entry.paragraph_format.left_indent == sm.INDENT
    assert entry.paragraph_format.first_line_indent == -sm.INDENT


def test_the_word_file_follows_standard_manuscripts_figures(tmp_path, monkeypatch):
    from docx.shared import Inches, Pt
    from src.export import standard_manuscript as sm
    monkeypatch.setattr(sm, "FONT", "Courier New")
    monkeypatch.setattr(sm, "SIZE", Pt(11))
    monkeypatch.setattr(sm, "SPACING", 1.5)
    monkeypatch.setattr(sm, "MARGIN", Inches(1.25))
    doc = _docx(tmp_path, _paper(tmp_path))
    normal = doc.styles["Normal"]
    assert normal.font.name == "Courier New" and normal.font.size == Pt(11)
    assert normal.paragraph_format.line_spacing == 1.5
    assert doc.sections[0].left_margin == Inches(1.25)


# ── Private, and nothing changed ───────────────────────────────────────

@pytest.mark.parametrize("fmt", ["md", "html", "docx"])
def test_private_fields_and_an_interview_are_in_no_format(tmp_path, fmt):
    p = _paper(tmp_path)
    s = sources_store.add(p, "Jo Marsh", reach="555-0199 PRIVATE-REACH", notes="PRIVATE-NOTE",
                          on_record=False)
    ch = p.manuscript.chapters[0]
    sl.make(ch, s, "The council met", sl.line_of(ch.content, ch.content.index("The council")))
    r = _ref(p, "Okafor", "2023", "Report")
    refs.set_details(p, r["id"], extra={"note": "PRIVATE-EXTRA", "file": "/Users/x/a.pdf"})
    from src.data import interviews
    assert interviews.bring_in(p, s["id"], {"name": "jo", "format": "txt", "paras": [
        {"who": "JO", "at": 0.0, "text": "PRIVATE-INTERVIEW words"}], "picked": []})
    out = _write(tmp_path, p, fmt)
    for secret in ("PRIVATE-REACH", "555-0199", "PRIVATE-NOTE", "PRIVATE-EXTRA", "a.pdf",
                   "PRIVATE-INTERVIEW", "Jo Marsh"):
        assert secret not in out


def test_the_export_code_never_reads_the_sources_file_itself():
    for path in ("src/export/paper_export.py", "src/ai/paper_package.py"):
        assert "sources_store" not in (ROOT / path).read_text(encoding="utf-8")


def test_the_export_changes_nothing_in_the_project(tmp_path):
    p = _paper(tmp_path)
    files = {x.name: x.read_bytes() for x in tmp_path.iterdir() if x.is_file()}
    stamps = [(c.id, c.content, getattr(c, "modified", None)) for c in p.manuscript.chapters]
    for fmt in ("md", "html", "docx"):
        _write(tmp_path, p, fmt)
    after = {x.name: x.read_bytes() for x in tmp_path.iterdir()
             if x.is_file() and not x.name.startswith("out.")}
    assert after == files
    assert [(c.id, c.content, getattr(c, "modified", None))
            for c in p.manuscript.chapters] == stamps


# ── The menu and the box ───────────────────────────────────────────────

def _menu():
    from PyQt6.QtGui import QAction
    from PyQt6.QtWidgets import QMenu
    menu = QMenu()
    act = QAction("Export &Publisher Ready", menu)
    menu.addAction(act)
    return menu, act


def test_the_paper_takes_publisher_readys_place(tmp_path, app):
    from src.export import script_export as se
    from src.ui import script_export_ui as seu
    p = _project(tmp_path)
    menu, act = _menu()
    seu.relabel(act, p)
    assert act.text() == "Export &Paper" and len(menu.actions()) == 1
    assert se.entry(p) == se.PAPER and seu.takes(p, "publisher")
    pk.set_kind(p, "journalism")
    seu.relabel(act, p)
    assert act.text() == "Export &Article"                    # an article's, untouched
    pk.set_kind(p, "novel")
    seu.relabel(act, p)
    assert act.text() == "Export &Publisher Ready"


def _Main(project, chapter_id=""):
    """A plain widget standing in for the window (the box is a dialog over it)."""
    from PyQt6.QtWidgets import QWidget

    class Main(QWidget):
        def _collect_project_data(self):
            pass

        def _current_chapter_id(self):
            return self._cid
    w = Main()
    w.current_project, w._cid = project, chapter_id
    return w


def test_the_box_has_the_papers_words_and_the_tick(tmp_path, app):
    from src.ui import paper_export_ui as peu
    from src.ui.export_choice import PART
    p = _project(tmp_path)
    main = _Main(p, "c2")                          # kept: the box is its child
    box = peu.make_box(main, p)
    try:
        w = box.choice_widget
        assert w.what() == PART and w.part_radio.text() == "The open section"
        assert w.open_radio.text() == "The open paper"
        assert not w.all_radio.isVisibleTo(box) and not w.comp.isVisibleTo(box)
        assert box.number_box.text() == peu.NUMBER and not box.number_box.isChecked()
        box.resize(box.sizeHint())
        assert box.width() <= 1024 and box.height() <= 600
    finally:
        box.close()


def test_the_main_windows_export_writes_the_paper(tmp_path, app, monkeypatch):
    from src.ui import notify
    from src.ui import script_export_ui as seu
    from src.ui.export_choice import Choice
    monkeypatch.setattr(notify, "done", lambda *a, **k: None)
    p = _paper(tmp_path)
    path = tmp_path / "paper.md"
    choice = Choice(p.manuscript, "", "Water and Votes", None)
    from src.ui import paper_export_ui as peu
    assert peu.export(_Main(p), str(path), "md", choice=choice, numbered=True)
    assert "## 1 Introduction" in path.read_text(encoding="utf-8")
    assert seu.label(p) == "Paper"


def test_a_journalism_article_exports_as_before(tmp_path, app, monkeypatch):
    """Export Article on the Journalism sample writes what ``article_export``
    alone writes: nothing of Z.14 is in its way."""
    import kind_samples
    from src.export import article_export as ae
    from src.export import script_export as se
    from src.ui import article_export_ui as aeu
    from src.ui import notify
    from src.ui.export_choice import Choice
    monkeypatch.setattr(notify, "done", lambda *a, **k: None)
    p = kind_samples.build("journalism", tmp_path / "j")
    assert se.entry(p) == se.ARTICLE
    direct = tmp_path / "direct.md"
    assert ae.export(p, p.manuscript, str(direct), "md",
                     sources=article_sources.public_sources(p))
    routed = tmp_path / "routed.md"
    assert aeu.export(_Main(p), str(routed), "md",
                      choice=Choice(p.manuscript, "", p.manuscript.title, None))
    assert routed.read_bytes() == direct.read_bytes()
