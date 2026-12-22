"""Z.17: the Preview's look Paper for an Academic part
(``preview_kinds._paper``; ``preview_pages`` is the way in), made from
``paper_export``'s own parts and ``to_html``.

Written first; run in the test round (phase Z: built first, tested after).
Invented text and references; ``tmp_path``; no model."""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import kind_samples  # noqa: E402
from src.ai import paper_package as pp  # noqa: E402
from src.data import citations as cit  # noqa: E402
from src.data import references as refs  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.data import source_links as sl  # noqa: E402
from src.data import sources_store  # noqa: E402
from src.data import submission_store as store  # noqa: E402
from src.export import preview_kinds as pk_looks  # noqa: E402
from src.export import preview_pages as pages  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import Chapter, Manuscript, WriterProject  # noqa: E402

MAIN = store.scope_key(None)
INTRO = "Levels fell in three summers.\n\n## Background\n\nThe council met eleven times.\n"
METHODS = "We read the weekly records.\n"
RESULTS = "The council acted late in each dry year.\n"
BEFORE = json.loads((ROOT / "tests" / "data" / "preview_looks_before_z17.json")
                    .read_text(encoding="utf-8"))["pages"]


@pytest.fixture(autouse=True)
def _fresh():
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)
    yield
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)


def _ref(p, family, year, title, **more):
    s = sources_store.add(p, f"{family} {year}", kind="article")
    refs.set_details(p, s["id"], authors=[{"family": family, "given": "A."}], year=year,
                     title=title, container="Water Journal")
    if more:
        sources_store.update(p, s["id"], **more)
    return sources_store.get(p, s["id"])


def _paper(tmp_path):
    """Three sections; Shaw 2025 cited in Methods; the package filled in."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    p = WriterProject(name="Reservoir Study", manuscript=Manuscript(title="Reservoir Study"))
    p.project_path = str(tmp_path / "academic.writerproj")
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Introduction", content=INTRO),
                             Chapter(id="c2", number=2, title="Methods", content=METHODS),
                             Chapter(id="c3", number=3, title="Results", content=RESULTS)]
    p.save_project(p.project_path)
    pk.set_kind(p, "academic")
    cited = _ref(p, "Shaw", "2025", "Reservoir levels")
    ch = p.manuscript.chapters[1]
    rs = cit.references(p)
    mark = cit.mark_for(next(r for r in rs if r["id"] == cited["id"]), rs)
    ch.content = ch.content.rstrip() + " As before " + mark + ".\n"
    sl.make(ch, cited, mark, sl.line_of(ch.content, ch.content.index(mark)))
    store.set_text(p, MAIN, pp.TITLE, "Water and Votes")
    store.set_text(p, MAIN, pp.AUTHORS, "Ann Writer, Ashford University")
    store.set_text(p, MAIN, pp.ABSTRACT, "[Length: 150 to 250 words]\n\nWe studied levels.")
    store.set_text(p, MAIN, pp.KEYWORDS, "reservoirs, drought, councils, water")
    p.save_project(p.project_path)
    return p


def _text(page) -> str:
    body = re.sub(r"<head>.*?</head>", "", page.html, flags=re.S)
    return " ".join(re.sub(r"<[^>]+>", " ", body).replace("&amp;", "&").split())


def _page(p, cid):
    ch = next(c for c in p.manuscript.chapters if c.id == cid)
    return pages.page(p, None, ch, pk_looks.PAPER)


# ── Offered, and first ─────────────────────────────────────────────────

@pytest.mark.parametrize("kind", kind_samples.KINDS)
def test_paper_is_offered_for_an_academic_part_only_and_first(tmp_path, kind):
    p = kind_samples.build(kind, tmp_path / kind)
    keys = [look.key for look in pages.looks(p, None)]
    assert (pk_looks.PAPER in keys) == (kind == "academic")
    if kind == "academic":
        assert keys == [pk_looks.PAPER, pk_looks.ARTICLE, pages.PRINT]   # one more entry
        assert pages.first_look(p, None) == pk_looks.PAPER
        look = pages.LOOKS[pk_looks.PAPER]
        assert look.export == "publisher" and "Word" in look.tip and look.name == "Paper"


# ── What each section's page holds ────────────────────────────────────

def test_the_first_holds_the_front_the_last_the_references_a_middle_neither(tmp_path):
    p = _paper(tmp_path)
    first, middle, last = (_text(_page(p, c)) for c in ("c1", "c2", "c3"))
    for words in ("Water and Votes", "Ann Writer, Ashford University", "Abstract",
                  "We studied levels.", "Keywords: reservoirs, drought, councils, water"):
        assert words in first, words
        assert words not in middle and words not in last, words
    assert "References" in last and "Shaw, A. (2025). Reservoir levels." in last
    assert "References" not in first and "References" not in middle
    assert "(Shaw, 2025)" in middle                     # the mark, in APA 7
    page = _page(p, "c1")
    assert page.paper.width == 612 and page.paper.margin == 72 and page.header is None
    assert page.html.count("page-break-before: always") == 1      # the sections start a page
    assert _page(p, "c3").html.count("page-break-before: always") == 1   # the references
    assert len(page.anchors) == len(INTRO.split("\n"))


def test_the_style_changed_the_marks_and_list_follow_the_text_does_not(tmp_path):
    p = _paper(tmp_path)
    before = [c.content for c in p.manuscript.chapters]
    assert cit.choose(p, "ieee")
    middle, last = _text(_page(p, "c2")), _text(_page(p, "c3"))
    assert "[1]" in middle and "(Shaw, 2025)" not in middle
    assert "[1] A. Shaw" in last and "References" in last
    assert [c.content for c in p.manuscript.chapters] == before
    assert "(Shaw, 2025)" in p.manuscript.chapters[1].content     # the page still reads author and year


def test_making_the_page_leaves_the_project_as_it_was(tmp_path):
    p = _paper(tmp_path)
    folder = Path(p.project_path).parent
    files = {f.name: f.read_bytes() for f in folder.iterdir() if f.is_file()}
    was = getattr(p, "modified", None), getattr(p, "is_modified", None)
    for cid in ("c1", "c2", "c3"):
        _page(p, cid)
    assert {f.name: f.read_bytes() for f in folder.iterdir() if f.is_file()} == files
    assert (getattr(p, "modified", None), getattr(p, "is_modified", None)) == was


def test_nothing_private_is_drawn(tmp_path):
    p = _paper(tmp_path)
    shaw = next(s for s in sources_store.sources(p) if s["name"] == "Shaw 2025")
    sources_store.update(p, shaw["id"], notes="PLANTED-NOTE about the board",
                         reach="planted.reach@example.invalid")
    hidden = sources_store.add(p, "PLANTED-OFF-RECORD Ms Vale", kind="person", on_record=False)
    ch = p.manuscript.chapters[0]
    ch.content += "\nThe engineer said the gauge was wrong.\n"
    i = ch.content.index("the gauge was wrong")
    sl.make(ch, hidden, "the gauge was wrong", sl.line_of(ch.content, i))
    refs.set_details(p, shaw["id"], extra="PLANTED-EXTRA note")
    for cid in ("c1", "c2", "c3"):
        html = _page(p, cid).html
        for planted in ("PLANTED-NOTE", "planted.reach", "PLANTED-OFF-RECORD", "Vale",
                        "PLANTED-EXTRA"):
            assert planted not in html, (cid, planted)


# ── The other kinds' looks, as before ──────────────────────────────────

def test_the_other_kinds_looks_are_what_they_were(tmp_path, monkeypatch):
    """An article not yet dated is dated the day it is shown (``article_package.
    today``): the pages were recorded on 21 December 2026, so that is the day here.
    Failed from 22 Dec on before (the full suite before the merge)."""
    from src.ai import article_package as ap
    monkeypatch.setattr(ap, "today", lambda: "21 December 2026")
    seen = 0
    for kind in ("novel", "video_series", "podcast", "editorial_series", "journalism"):
        pk.forget()
        p = kind_samples.build(kind, tmp_path / kind)
        for look in pages.looks(p, None):
            for ch in p.manuscript.chapters:
                page = pages.page(p, None, ch, look.key)
                was = BEFORE[f"{kind}|{look.key}|{ch.id}"]
                assert hashlib.sha256(page.html.encode()).hexdigest() == was["html"], \
                    (kind, look.key, ch.id)
                assert page.anchors == was["anchors"] and page.header == was["header"]
                seen += 1
    assert seen == len(BEFORE)


def test_the_article_look_of_a_paper_is_still_the_articles(tmp_path):
    """A part with a form and one without, in the Article look."""
    from src.data import part_forms
    p = _paper(tmp_path)
    part_forms.set_form(p, "c1", "introduction")
    with_form = pages.page(p, None, p.manuscript.chapters[0], pk_looks.ARTICLE)
    without = pages.page(p, None, p.manuscript.chapters[2], pk_looks.ARTICLE)
    for page in (with_form, without):
        assert page.paper is None and "page-break-before" not in page.html


def test_the_preview_fits_at_420_and_1024_by_600_and_150_percent(tmp_path):
    """The page is laid out at the panel's least width and the window's least
    size: nothing wider than the sheet (both themes: the sheet's own ground)."""
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])      # kept: an app let go ends the run
    from PyQt6.QtGui import QTextDocument
    p = _paper(tmp_path)
    for cid in ("c1", "c3"):
        page = _page(p, cid)
        for width in (420, 1024 * 0.4, 1024 * 0.4 / 1.5):
            doc = QTextDocument()
            doc.setHtml(page.html)
            doc.setTextWidth(width)
            assert doc.idealWidth() <= width + 1, (cid, width)
