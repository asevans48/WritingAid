"""Z.11b: "Source" reads "Reference" for Academic writing, on a named list
of texts (``src/ui/source_words.py``), and nowhere for the five other kinds.

Written first; run in the test round (phase Z: built first, tested after).
Invented text; ``tmp_path``; no model."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from src.data import safe_store  # noqa: E402
from src.data import source_links as sl  # noqa: E402
from src.data import sources_store as store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import Chapter, Manuscript, WriterProject  # noqa: E402
from src.ui import source_words as sw  # noqa: E402

OTHERS = ("novel", "video_series", "podcast", "editorial_series", "journalism")
TEXT = ("Every invented claim in the reservoir study needs a source.")


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from PyQt6.QtWidgets import QMessageBox
    monkeypatch.setattr(QMessageBox, "question",
                        staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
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
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Part 1",
                                     content="Levels fell 40 percent in 2024, the records show.")]
    pk.set_kind(p, kind)
    return p


# ── The function ───────────────────────────────────────────────────────

def _all_texts():
    """Every text ``say`` is called on (the constants and the literal texts
    in the places it is called), gathered from the source files."""
    out = set()
    for rel in sw.PLACES:
        src = (ROOT / rel).read_text(encoding="utf-8")
        for m in re.finditer(r"\"((?:[^\"\\\n]|\\.)*[Ss]ource[^\"\\\n]*)\"", src):
            out.add(m.group(1))
    from src.ui import claims_ui, source_links_ui, sources_view
    out |= {sources_view.FILTER, sources_view.NEW, sources_view.DELETE, source_links_ui.MENU,
            source_links_ui.NEW, source_links_ui.WHAT, claims_ui.LINK, "Unsourced claims",
            "Unsourced claim", TEXT}
    return sorted(t for t in out if t)


@pytest.mark.parametrize("kind", OTHERS)
def test_every_text_comes_back_unchanged_for_the_five_other_kinds(tmp_path, kind):
    p = _project(tmp_path, kind)
    assert not sw.changes(p)
    for text in _all_texts():
        assert sw.say(p, text) == text, text


@pytest.mark.parametrize("text, want", [
    ("Sources", "References"),
    ("＋ New source", "＋ New reference"),
    ("＋ New source…", "＋ New reference…"),
    ("Delete source…", "Delete reference…"),
    ("🔗 Source", "🔗 Cite"),
    ("Link a source…", "Add a citation…"),
    ("Unsourced claims", "Uncited claims"),
    ("Unsourced claim", "Uncited claim"),
    ("No sources yet. ＋ New source adds one.", "No references yet. ＋ New reference adds one."),
    ("Choose a source to see its details", "Choose a reference to see its details"),
    ("SOURCES", "REFERENCES"),
    ("No source attached to this figure.", "No reference attached to this figure."),
])
def test_a_paper_reads_reference(tmp_path, text, want):
    assert sw.say(_project(tmp_path), text) == want


def test_a_renamed_word_is_used_with_its_article(tmp_path):
    p = _project(tmp_path)
    pk.set_word(p, "source", "Item", "Items")
    assert sw.say(p, "Choose a source to see it.") == "Choose an item to see it."
    assert sw.say(p, "Sources") == "Items"


def test_the_word_is_not_one_of_the_words_say_swaps_everywhere(tmp_path):
    assert "source" not in pk.SWAPPED
    assert pk.say(_project(tmp_path), "A source of water") == "A source of water"


def test_the_kind_sweep_finds_source_left_on_a_papers_screen(tmp_path):
    p = _project(tmp_path)
    pat = sw.word_pattern(p)
    assert pat is not None and pat.search("＋ New source") and pat.search("Unsourced claims")
    assert not pat.search("＋ New reference") and sw.word_pattern(_project(tmp_path, "journalism")) is None


# ── The screens ────────────────────────────────────────────────────────

def _tab(app, p):
    from src.ui.attributions_tab import AttributionsTab
    pk.set_current(p)
    tab = AttributionsTab()
    tab.resize(1200, 760)
    tab.set_manuscript(p.manuscript)
    tab.show()
    app.processEvents()
    return tab


def _screen_texts(tab):
    from PyQt6.QtWidgets import QAbstractButton, QLabel
    from src.ui import kind_words
    out = [tab.filter_combo.itemText(i) for i in range(tab.filter_combo.count())]
    out += [tab.tree.headerItem().text(i) for i in range(tab.tree.columnCount())]
    out += [tab.stats_label.text(), tab.preview_group.title(),
            tab.preview_content.placeholderText()]
    out += [w.text() for w in kind_words.kids(tab, QLabel)]
    out += [w.text() for w in kind_words.kids(tab, QAbstractButton)]
    part = tab.sources_part
    if part is not None:
        out += [a.text() for a in part.more_btn.menu().actions()]
        out += [part.new_btn.toolTip(), part.delete_act.toolTip()]
    return [t for t in out if t]


def test_the_attributions_screen_reads_references_for_a_paper(app, tmp_path):
    p = _project(tmp_path)
    store.add(p, "Ashford Water Board annual report", kind="document")
    tab = _tab(app, p)
    try:
        assert tab.filter_combo.currentText() == "References"
        assert tab._filter_is_sources()
        assert tab.sources_part.new_btn.text() == "＋ New reference"
        pat = sw.word_pattern(p)
        left = [t for t in _screen_texts(tab)
                if pat.search(re.sub(r"“[^”]*”", "", t)) and "Ashford" not in t]
        assert left == []
    finally:
        tab.close()
        tab.deleteLater()


@pytest.mark.parametrize("kind", ("journalism", "editorial_series"))
def test_the_attributions_screen_is_as_before_for_a_true_story(app, tmp_path, kind):
    from src.ui import sources_view
    p = _project(tmp_path, kind)
    tab = _tab(app, p)
    try:
        assert tab.filter_combo.currentText() == sources_view.FILTER
        assert tab.sources_part.new_btn.text() == sources_view.NEW
        assert tab.tree.headerItem().text(0) == "Source / where used"
    finally:
        tab.close()
        tab.deleteLater()


def test_the_filter_follows_the_kind_when_it_changes(app, tmp_path):
    p = _project(tmp_path, "journalism")
    tab = _tab(app, p)
    try:
        assert tab.filter_combo.currentText() == "Sources"
        pk.set_kind(p, "academic")
        tab._update_display()
        assert tab.filter_combo.currentText() == "References" and tab._filter_is_sources()
        pk.set_kind(p, "journalism")
        tab._update_display()
        assert tab.filter_combo.currentText() == "Sources"
    finally:
        tab.close()
        tab.deleteLater()


def test_the_right_click_reads_cite_for_a_paper_and_source_for_an_article(app, tmp_path):
    from PyQt6.QtWidgets import QMenu
    from src.ui import source_links_ui
    from src.ui.manuscript_editor import ChapterEditor
    for kind, head, new in (("academic", "🔗 Cite", "＋ New reference…"),
                            ("journalism", source_links_ui.MENU, source_links_ui.NEW)):
        (tmp_path / kind).mkdir()
        p = _project(tmp_path / kind, kind)
        pk.set_current(p)
        ce = ChapterEditor(p.manuscript.chapters[0], project=p)
        try:
            cur = ce.editor.textCursor()
            cur.setPosition(0)
            cur.setPosition(6, cur.MoveMode.KeepAnchor)
            ce.editor.setTextCursor(cur)
            menu = QMenu()
            sub = source_links_ui.add_to_menu(ce, menu)
            assert sub is not None and sub.title() == head
            assert new in [a.text() for a in sub.actions()]
            menu.deleteLater()
        finally:
            ce.close()
            ce.deleteLater()


def test_the_style_checks_menu_says_uncited_claims_for_a_paper(tmp_path):
    from src.utils.style_checks import KINDS
    assert sw.say(_project(tmp_path), KINDS["claim"][0]) == "Uncited claims"
    assert sw.say(_project(tmp_path, "journalism"), KINDS["claim"][0]) == "Unsourced claims"


def test_a_link_still_works_in_a_paper(tmp_path):
    p = _project(tmp_path)
    s = store.add(p, "Ashford Water Board annual report", kind="document")
    link = sl.make(p.manuscript.chapters[0], s, "Levels fell 40 percent", 1)
    assert link.referenced_id == s["id"] and sl.uses(p, s["id"])
