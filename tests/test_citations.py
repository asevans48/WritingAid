"""Z.13: citations (``src/data/citations.py``), Insert ▾ ▸ Citation…
(``src/ui/citation_ui.py``), the paper's style, and Export Article for a
paper.

Written first; run in the test round (phase Z: built first, tested after).
Invented references; ``tmp_path``; no model."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from src.data import citations as cit  # noqa: E402
from src.data import references as refs  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.data import source_links as sl  # noqa: E402
from src.data import sources_store as store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import Chapter, Manuscript, WriterProject  # noqa: E402

TEXT = ("Levels fell 40 percent in three summers.\n"
        "The council met eleven times.\n")


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    yield
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="academic"):
    p = WriterProject(name="Reservoir Study", manuscript=Manuscript(title="Reservoir Study"))
    p.project_path = str(tmp_path / f"{kind}.writerproj")
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Introduction", content=TEXT)]
    p.save_project(p.project_path)
    pk.set_kind(p, kind)
    return p


def _ref(p, family, year, title, kind="article", **more):
    s = store.add(p, f"{family} {year}", kind=kind)
    refs.set_details(p, s["id"], authors=[{"family": family, "given": "A."}], year=year,
                     title=title, **more)
    return store.get(p, s["id"])


def _cite(p, ch, ref, at_end_of="three summers"):
    """Put a mark after ``at_end_of`` in the chapter's text and link it."""
    all_refs = cit.references(p)
    r = next(x for x in all_refs if x["id"] == ref["id"])
    mark = cit.mark_for(r, all_refs)
    i = ch.content.index(at_end_of) + len(at_end_of)
    ch.content = ch.content[:i] + " " + mark + ch.content[i:]
    return sl.make(ch, ref, mark, sl.line_of(ch.content, i))


# ── Marks ──────────────────────────────────────────────────────────────

def test_mark_for_and_mark_of_are_each_others_inverse(tmp_path):
    p = _project(tmp_path)
    a = _ref(p, "Shaw", "2025", "Levels")
    b = _ref(p, "Shaw", "2025", "Algae")
    rs = cit.references(p)
    ra = next(r for r in rs if r["id"] == a["id"])
    assert cit.mark_for(ra, rs) == "(Shaw, 2025b)"        # Algae is a, Levels b
    for words, want in [("(Shaw, 2025b)", cit.Mark(a["id"], "", False)),
                        ("(Shaw, 2025b, p. 14)", cit.Mark(a["id"], "p. 14", False)),
                        ("(Shaw, 2025b, pp. 3–5)", cit.Mark(a["id"], "pp. 3–5", False)),
                        ("(2025a)", cit.Mark(b["id"], "", True)),
                        ("(Shaw, 2025a, ch. 2)", cit.Mark(b["id"], "ch. 2", False))]:
        assert cit.mark_of(words, rs) == want
    assert cit.mark_of("(Shaw, 2025b, which I doubt)", rs) is None
    assert cit.mark_of("Shaw, 2025b", rs) is None


def test_a_mark_for_its_own_reference_keeps_reading_after_its_letter_moves(tmp_path):
    p = _project(tmp_path)
    a = _ref(p, "Shaw", "2025", "Levels")
    rs = cit.references(p)
    assert cit.mark_for(rs[0], rs) == "(Shaw, 2025)"
    _ref(p, "Shaw", "2025", "Algae")                        # Levels becomes 2025b
    rs = cit.references(p)
    assert cit.mark_of("(Shaw, 2025, p. 4)", rs, a["id"]) == cit.Mark(a["id"], "p. 4", False)


def test_loose_lists_text_that_looks_like_a_mark_with_no_link():
    text = "One (Shaw, 2025). Two (Okafor, 2023, p. 4). Three (in brackets). Four (2024)."
    found = [w for _s, _e, w in cit.loose(text, [(4, 17)])]
    assert found == ["(Okafor, 2023, p. 4)", "(2024)"]


# ── The style ──────────────────────────────────────────────────────────

def test_no_style_chosen_writes_nothing_and_reads_apa7(tmp_path):
    from src.data import runtime
    p = _project(tmp_path)
    before = runtime.load(p)
    assert cit.chosen(p) == "apa7" and runtime.load(p) == before
    assert cit.STYLE_KEY not in json.dumps(before)
    assert cit.choose(p, "ieee") and cit.chosen(p) == "ieee"
    assert not cit.choose(p, "harvard")


# ── Rendering ─────────────────────────────────────────────────────────

def test_render_writes_the_style_and_leaves_the_page_alone(tmp_path):
    p = _project(tmp_path)
    ch = p.manuscript.chapters[0]
    a = _ref(p, "Shaw", "2025", "Levels", container="J", volume="1", pages="1–9")
    _cite(p, ch, a)
    text, anns = ch.content, [(x.id, x.content, x.line_number) for x in ch.annotations]
    modified = getattr(ch, "modified", None)
    r = cit.render(p, None, [ch], "ieee")
    assert "[1]" in r.parts[0][1] and "(Shaw, 2025)" not in r.parts[0][1]
    assert r.heading == "References" and r.entries[0].startswith("[1] A. Shaw, “Levels,”")
    assert ch.content == text and [(x.id, x.content, x.line_number) for x in ch.annotations] == anns
    assert getattr(ch, "modified", None) == modified


def test_ieee_numbers_follow_first_appearance_and_a_second_cite_keeps_its_number(tmp_path):
    p = _project(tmp_path)
    ch = p.manuscript.chapters[0]
    a = _ref(p, "Zed", "2020", "Last by name")
    b = _ref(p, "Abe", "2021", "First by name")
    _cite(p, ch, a, "three summers")
    _cite(p, ch, b, "eleven times")
    ch.content += "Again (Zed, 2020).\n"
    sl.make(ch, a, "(Zed, 2020)", 3)
    r = cit.render(p, None, [ch], "ieee")
    assert r.parts[0][1].count("[1]") == 2 and "[2]" in r.parts[0][1]
    assert r.entries[0].startswith("[1] A. Zed") and r.entries[1].startswith("[2] A. Abe")
    apa = cit.render(p, None, [ch], "apa7")
    assert apa.entries[0].startswith("Abe") and apa.entries[1].startswith("Zed")


def test_a_reference_deleted_leaves_its_marks_loose_and_counted(tmp_path):
    p = _project(tmp_path)
    ch = p.manuscript.chapters[0]
    a = _ref(p, "Shaw", "2025", "Levels")
    _cite(p, ch, a)
    sl.unlink_all(p, a["id"])
    store.remove(p, a["id"])
    r = cit.render(p, None, [ch])
    assert r.loose == [("c1", "(Shaw, 2025)")] and "(Shaw, 2025)" in r.parts[0][1]
    assert cit.loose_words(len(r.loose)).startswith("1 mark in the text has no reference")


def test_a_mark_edited_past_reading_is_left_and_listed(tmp_path):
    p = _project(tmp_path)
    ch = p.manuscript.chapters[0]
    a = _ref(p, "Shaw", "2025", "Levels")
    link = _cite(p, ch, a)
    ch.content = ch.content.replace("(Shaw, 2025)", "(Shaw, 2025, as I recall)")
    at = ch.content.index("(Shaw")                 # typed in the page: the link follows the words
    sl.settle(p, ch, ch.content, {link.id: (at, at + len("(Shaw, 2025, as I recall)"))}, force=True)
    r = cit.render(p, None, [ch])
    assert "(Shaw, 2025, as I recall)" in r.parts[0][1] and r.loose
    assert any(x.id == link.id for x in ch.annotations)


def test_a_locator_typed_into_a_mark_keeps_the_link_through_a_save_and_a_reopen(tmp_path):
    p = _project(tmp_path)
    ch = p.manuscript.chapters[0]
    a = _ref(p, "Shaw", "2025", "Levels")
    link = _cite(p, ch, a)
    ch.content = ch.content.replace("(Shaw, 2025)", "(Shaw, 2025, p. 14)")
    at = ch.content.index("(Shaw")
    sl.settle(p, ch, ch.content, {link.id: (at, at + len("(Shaw, 2025, p. 14)"))}, force=True)
    p.save_project(p.project_path)
    again = WriterProject.load_project(p.project_path)
    ch2 = again.manuscript.chapters[0]
    rs = cit.references(again)
    kept = [x for x in sl.links_in(ch2) if cit.is_citation(x, rs)]
    assert len(kept) == 1 and kept[0].content == "(Shaw, 2025, p. 14)"
    assert "(Shaw, 2025, p. 14)" in cit.render(again, None, [ch2], "apa7").parts[0][1]


def test_a_sentence_with_a_citation_is_not_an_uncited_claim(tmp_path):
    from src.utils import claim_flags as cf
    p = _project(tmp_path)
    ch = p.manuscript.chapters[0]
    para = ch.content.splitlines()[0]
    assert cf.claims_in(p, para, [])                     # "40 percent"
    _cite(p, ch, _ref(p, "Shaw", "2025", "Levels"))
    para = ch.content.splitlines()[0]
    assert cf.claims_in(p, para, cf.stored_links(p, ch)) == []


# ── Export Article ─────────────────────────────────────────────────────

def test_export_article_writes_a_papers_marks_and_list_in_its_style(tmp_path):
    from src.data import article_sources
    from src.export import article_export as ae
    p = _project(tmp_path)
    ch = p.manuscript.chapters[0]
    a = _ref(p, "Shaw", "2025", "Levels", container="J", volume="1", pages="1–9")
    _cite(p, ch, a)
    cit.choose(p, "mla9")
    art = ae.build(p, p.manuscript, None, None, article_sources.public_sources(p))
    md = ae.to_markdown(art)
    assert "(Shaw)" in md and "## Works Cited" in md and "## Sources" not in md
    assert "Shaw, A. “Levels.” *J*, vol. 1, 2025, pp. 1–9." in md


def test_no_style_chosen_the_export_uses_apa7(tmp_path):
    from src.data import article_sources
    from src.export import article_export as ae
    p = _project(tmp_path)
    ch = p.manuscript.chapters[0]
    _cite(p, ch, _ref(p, "Shaw", "2025", "Levels"))
    md = ae.to_markdown(ae.build(p, p.manuscript, None, None, article_sources.public_sources(p)))
    assert "(Shaw, 2025)" in md and "## References" in md and "Shaw, A. (2025). Levels." in md


def test_a_journalism_exports_sources_list_is_as_it_was(tmp_path):
    from src.data import article_sources
    from src.export import article_export as ae
    p = _project(tmp_path, "journalism")
    ch = p.manuscript.chapters[0]
    s = store.add(p, "Maria Ortiz", about="Clerk")
    sl.make(ch, s, "eleven times", 2)
    md = ae.to_markdown(ae.build(p, p.manuscript, None, None, article_sources.public_sources(p)))
    assert "## Sources" in md and "1. Maria Ortiz (person), Clerk" in md
    assert ae._citer(p, None, None) is None


def test_nothing_private_reaches_the_export(tmp_path):
    from src.data import article_sources
    from src.export import article_export as ae
    p = _project(tmp_path)
    ch = p.manuscript.chapters[0]
    s = store.add(p, "Shaw", kind="article", reach="PLANTED-REACH", notes="PLANTED-NOTES")
    refs.set_details(p, s["id"], authors=[{"family": "Shaw"}], year="2025", title="Levels",
                     extra={"annote": "PLANTED-ANNOTE"})
    _cite(p, ch, store.get(p, s["id"]))
    md = ae.to_markdown(ae.build(p, p.manuscript, None, None, article_sources.public_sources(p)))
    assert "PLANTED" not in md


# ── On screen ──────────────────────────────────────────────────────────

def _editor(app, p):
    from src.ui.manuscript_editor import ChapterEditor
    pk.set_current(p)
    ce = ChapterEditor(p.manuscript.chapters[0], project=p)
    ce.resize(1000, 560)
    ce.show()
    app.processEvents()
    return ce


def test_citation_puts_the_mark_in_links_it_and_is_one_undo(app, tmp_path):
    from src.ui import citation_ui
    p = _project(tmp_path)
    a = _ref(p, "Shaw", "2025", "Levels")
    ce = _editor(app, p)
    try:
        cur = ce.editor.textCursor()
        cur.setPosition(ce.editor.toPlainText().index("summers") + len("summers"))
        ce.editor.setTextCursor(cur)
        link = citation_ui.ask(ce, pick=lambda rs: a["id"])
        text = ce.editor.toPlainText()
        assert "three summers (Shaw, 2025)." in text
        assert link is not None and link.referenced_id == a["id"] and link.content == "(Shaw, 2025)"
        ce.editor.undo()
        assert "(Shaw, 2025)" not in ce.editor.toPlainText()
    finally:
        ce.close()
        ce.deleteLater()


def test_with_a_highlight_the_mark_goes_after_it(app, tmp_path):
    from PyQt6.QtGui import QTextCursor
    from src.ui import citation_ui
    p = _project(tmp_path)
    a = _ref(p, "Shaw", "2025", "Levels")
    ce = _editor(app, p)
    try:
        text = ce.editor.toPlainText()
        cur = ce.editor.textCursor()
        cur.setPosition(text.index("Levels"))
        cur.setPosition(text.index("summers") + len("summers"), QTextCursor.MoveMode.KeepAnchor)
        citation_ui.insert(ce, a["id"], cur)
        assert "three summers (Shaw, 2025)." in ce.editor.toPlainText()
    finally:
        ce.close()
        ce.deleteLater()


@pytest.mark.parametrize("kind, shown", [("academic", True), ("journalism", False),
                                         ("novel", False)])
def test_the_button_is_on_the_insert_page_for_a_paper_only(app, tmp_path, kind, shown):
    p = _project(tmp_path, kind)
    ce = _editor(app, p)
    try:
        btn = getattr(ce, "citation_btn", None)
        assert btn is not None
        assert (not btn.isHidden()) == shown
    finally:
        ce.close()
        ce.deleteLater()


def test_the_box_and_the_chooser_fit(app, tmp_path):
    from src.ui import citation_ui
    from src.ui.project_kind_row import KindRow
    p = _project(tmp_path)
    _ref(p, "Shaw", "2025", "Levels")
    box = citation_ui.CitationBox(None, cit.references(p))
    row = KindRow()
    try:
        row.set_project(p)
        assert box.width() <= 683 and box.height() <= 400
        assert row.style_box.isVisibleTo(row) and row.style_box.sizeHint().width() <= 683
        assert "footnotes" in row.style_box.toolTip()
    finally:
        box.deleteLater()
        row.deleteLater()


def test_the_chooser_is_not_on_a_novels_kind_row(app, tmp_path):
    from src.ui.project_kind_row import KindRow
    p = _project(tmp_path, "novel")
    row = KindRow()
    try:
        row.set_project(p)
        assert not row.style_box.isVisibleTo(row)
    finally:
        row.deleteLater()
