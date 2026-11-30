"""G.16: series tools for novels (and every kind: seasons in order).

The books of a project in reading order (the tree's Order in the series…,
``book_order``, stored in kind.json only when set); what a later book
carries over (the Companion's From the earlier books, ``series_carry``, no
model); Previously, a recap of the earlier books in the package
(``series_recap``: the chapter summaries in order without a model, a page
of prose with one); and the Continuity check reading a later book against
the earlier books' facts (``canon_across`` widened only when an order is
set). With no order set nothing changes and nothing is stored. Fake models
only.
"""

import json
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import canon_across, series_carry, series_recap, story_ledger, story_read
from src.ai import readiness as rd
from src.data import book_order as bo
from src.data import readiness_state as rs
from src.data import submission_store as store
from src.models import chapter_backups as cb
from src.models import project_kind as pk
from src.models.project import (Chapter, CharacterTension, Character, Manuscript, StoryMemoryEntry,
                                Subplot, WriterProject)

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

STORM = "The storm came in off the sea. Tobias tied the boats down and went home.\n"
PIER = ("Mara stood on the pier. Her eyes were grey as slate. Three ships sailed out of "
        "Greywater at dawn, and she watched them go.\n")
REVEAL = "That night Tobias told her the truth. Mara was the captain's daughter all along.\n"
RETURN = ("A year later Mara came back to Greywater, her blue eyes on the harbour. The "
          "lighthouse was dark.\n")
ROAD = "Tobias met her on the road out of town and said nothing about the ships.\n"


class FakeLLM:
    model = "fake-reader"

    def __init__(self):
        self.prompts = []

    def generate_text(self, prompt, system="", **kw):
        self.prompts.append(prompt)
        if "Outline this chapter" in prompt:                     # the chapter digest
            return "SCENE | She | they wait | she decides to go | NONE\nREADER | 3 | fine | NONE"
        if 'Write "Previously"' in prompt:
            return ("Mara watched three ships leave Greywater at dawn, and on the night of the "
                    "storm Tobias told her what the town had kept from her: she was the "
                    "captain's daughter, and always had been. " * 3)
        if "Look for three kinds of problem" not in prompt:
            n = len(re.findall(r"^\d+\. \[", prompt, re.M))
            return "\n".join(f"{i + 1}. REAL — weak" for i in range(n)) or "NONE"
        if "CHAPTER (The Pier)" in prompt:
            return ('NONE\nFACT | Mara | grey eyes | "Her eyes were grey as slate"\n'
                    'FACT | Greywater | three ships sailed at dawn | '
                    '"Three ships sailed out of Greywater at dawn"\n')
        if "CHAPTER (The Reveal)" in prompt:
            return ('NONE\nFACT | Mara | is the captain\'s daughter | '
                    '"Mara was the captain\'s daughter"\n')
        if "CHAPTER (The Return)" in prompt and "FACTS FROM THE EARLIER BOOKS" in prompt:
            return ('CONTINUITY | "her blue eyes on the harbour" | "Her eyes were grey as slate" '
                    '| Her eyes were grey in the first book\n'
                    'FACT | Mara | came back a year later | "A year later Mara came back"\n')
        return "NONE"


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import companion_panel
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)
    from src.ui import series_carry_ui
    series_carry_ui._OPEN["open"] = False
    pk.set_current(None)
    yield
    pk.set_current(None)
    pk.forget()
    cb.unpin_all()


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, order=True, kind=None):
    """A saved Novel: book 1 "The Pier" (c1–c3), book 2 "Ash Road" (a1, a2)."""
    p = WriterProject(name="Night Shift", manuscript=Manuscript(title="The Pier"))
    p.project_path = str(tmp_path / "Night Shift.writerproj")
    if kind:
        pk.set_kind(p, kind)
    p.manuscript.chapters = [Chapter(id=f"c{n}", number=n, title=t, content=x)
                             for n, t, x in ((1, "The Storm", STORM), (2, "The Pier", PIER),
                                             (3, "The Reveal", REVEAL))]
    sp = p.create_subproject("Ash Road")
    sp.manuscript.chapters = [Chapter(id="a1", number=1, title="The Return", content=RETURN),
                              Chapter(id="a2", number=2, title="The Road", content=ROAD)]
    p.characters = [Character(id="m", name="Mara Venn", character_type="protagonist"),
                    Character(id="t", name="Tobias", character_type="major")]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    if order:
        assert bo.set_order(p, [None, sp.id])
    return p, sp.id


def _settle(app):
    from src.ui import background
    for _ in range(6):
        background.wait_all(10000)
        app.processEvents()


def _kind_json(p):
    path = pk.kind_path(p)
    return json.loads(path.read_text()) if path.exists() else None


# ── The order ─────────────────────────────────────────────────────────

def test_with_no_order_nothing_changes_and_nothing_is_stored(app, tmp_path, monkeypatch):
    from src.ui import submission_package_view as spv
    monkeypatch.setattr(spv, "ai_available", lambda: False)
    p, book2 = _project(tmp_path, order=False)
    assert bo.order(p) == [] and not bo.is_set(p) and bo.earlier(p, book2) == []
    assert not canon_across.applies(p)
    assert series_carry.carried(p, book2).empty and series_carry.carried(p, book2).books == []
    assert not series_recap.offered(p, book2)
    llm = FakeLLM()
    rd.book_report(p, llm=llm)
    rd.book_report(p, scope=book2, llm=llm)
    read = [x for x in llm.prompts if "Look for three kinds of problem" in x]
    assert read and all("EARLIER BOOKS" not in x and "OTHER FORMATS" not in x for x in read)
    ch = p.get_subproject(book2).manuscript.chapters[0]
    assert canon_across.key(p, book2, ch, ch.content) == ""
    ledger = story_ledger.for_book(rd.Book(p, book2))
    assert ledger.shown_key(ch, ch.content) == ledger.shown_hash(ch, ch.content)
    data = json.dumps(rs.load(p))
    assert '"notes"' not in data and '"other"' not in data
    # The package, the Companion and the export's compilation: as before.
    from src.data import export_choices as ec
    assert ec.compilation(p, [None, book2])["order"] == [None, book2]
    from src.ui.submission_package_view import PackageView
    view = PackageView()
    view.set_project(p)
    _settle(app)
    view.scope_pick.setCurrentIndex(view.scope_pick.findData(book2))
    _settle(app)
    assert "previously" not in view.docs()
    assert view.doc_pick.findData("previously") < 0
    assert not pk.kind_path(p).exists()                 # nothing stored anywhere


def test_the_order_is_stored_only_when_saved_and_cleared_cleanly(tmp_path):
    p, book2 = _project(tmp_path, order=False)
    assert not pk.kind_path(p).exists()
    from src.data import runtime
    assert runtime.set_pace(p, 170)                     # another key, to be kept
    assert bo.set_order(p, [book2, None])
    assert _kind_json(p)["book_order"] == [book2, "main"]
    assert _kind_json(p)["pace"] == 170
    assert bo.order(p) == [book2, None] and bo.earlier(p, None) == [book2]
    assert bo.position(p, None) == 2 and bo.later(p, book2) == [None]
    assert bo.label(p, book2) == "“Ash Road” (book 1)"
    bo.set_order(p, None)
    assert "book_order" not in _kind_json(p) and _kind_json(p)["pace"] == 170
    assert bo.set_order(p, [None]) is True and "book_order" not in _kind_json(p)   # one: none
    # A gone novella in the stored order is kept, not read; one left: no order.
    assert bo.set_order(p, [None, book2])
    p.subprojects = []
    assert bo.order(p) == [] and bo.stored(p) == ["main", book2]


def test_an_unsaved_project_keeps_no_order(tmp_path):
    p = WriterProject(name="X", manuscript=Manuscript(title="X"))
    p.create_subproject("Two")
    assert bo.offered(p) and not bo.saved(p)
    assert bo.set_order(p, [None, p.subprojects[0].id]) is False and bo.order(p) == []


def _editor(app, p):
    from src.ui.manuscript_editor import ManuscriptEditor
    w = ManuscriptEditor()
    w.set_project(p)
    w.load_manuscript(p.manuscript)
    w.open_chapter(p.manuscript.chapters[0].id)
    w.resize(1440, 900)
    w.show()
    app.processEvents()
    w.manuscript_tree.rebuild()
    return w


def _labels(menu):
    return [a.text() for a in menu.actions() if not a.isSeparator()]


def test_the_trees_right_click_offers_order_in_the_series(app, tmp_path, monkeypatch):
    from src.ui import book_order_ui
    p, book2 = _project(tmp_path, order=False)
    w = _editor(app, p)
    menu, actions = w.manuscript_tree.manuscript_menu(book2)
    labels = _labels(menu)
    at = labels.index(book_order_ui.ENTRY)                 # after Kind ▸ (and ▶ Add a video…)
    assert at > labels.index("Kind") and labels[labels.index("Kind") + 1] != "Rename…"
    entry = next(a for a in menu.actions() if a.text() == book_order_ui.ENTRY)
    assert entry.isEnabled() and entry not in actions      # the old entries, one for one
    assert "reading order" in entry.toolTip()
    opened = []
    monkeypatch.setattr(book_order_ui, "open_box", lambda tree: opened.append(tree))
    entry.trigger()
    app.processEvents()
    assert opened == [w.manuscript_tree]
    assert not pk.kind_path(p).exists()                    # the menu stores nothing
    # One manuscript: not offered.
    q = WriterProject(name="Solo", manuscript=Manuscript(title="Solo"))
    q.manuscript.chapters = [Chapter(id="s1", number=1, title="One", content="Hi.")]
    q.project_path = str(tmp_path / "solo.writerproj")
    q.save_project(q.project_path)
    w2 = _editor(app, q)
    assert book_order_ui.ENTRY not in _labels(w2.manuscript_tree.manuscript_menu(None)[0])


def test_the_box_orders_ticks_saves_and_clears(app, tmp_path):
    from src.ui import book_order_ui as ui
    from PyQt6.QtCore import Qt
    p, book2 = _project(tmp_path, order=False)
    box = ui.BookOrderBox(p)
    assert [box.list.item(i).text() for i in range(box.list.count())] == ["The Pier", "Ash Road"]
    assert box.chosen() == [None, book2] and box.clear_btn is None
    box.list.setCurrentRow(1)
    box.move(-1)
    assert box.chosen() == [book2, None]
    box.list.item(1).setCheckState(Qt.CheckState.Unchecked)
    box.accept()                                         # one ticked: refused, says why
    assert "at least two books" in box.hint.text() and not pk.kind_path(p).exists()
    box.list.item(1).setCheckState(Qt.CheckState.Checked)
    box.accept()
    assert bo.order(p) == [book2, None]
    assert ui.said(p) == "Series order saved: Ash Road → The Pier."
    again = ui.BookOrderBox(p)
    assert again.chosen() == [book2, None] and again.clear_btn is not None
    again.clear()
    assert bo.order(p) == [] and "book_order" not in _kind_json(p)
    assert ui.said(p, True).startswith("No series order")


def test_the_box_starts_from_a_compilations_order(tmp_path):
    from src.data import export_choices as ec
    from src.ui import book_order_ui as ui
    p, book2 = _project(tmp_path, order=False)
    ec.remember_compilation(p, [book2, None], [book2, None], "Both", "Collection")
    assert ui.start_order(p) == [book2, None]


def test_a_compilation_follows_the_book_order_until_it_has_its_own(tmp_path):
    from src.data import export_choices as ec
    p, book2 = _project(tmp_path, order=False)
    bo.set_order(p, [book2, None])
    assert ec.compilation(p, [None, book2])["order"] == [book2, None]
    ec.remember_compilation(p, [None, book2], [None, book2], "", "")
    assert ec.compilation(p, [None, book2])["order"] == [None, book2]


# ── Book-to-book continuity ───────────────────────────────────────────

def test_a_later_book_is_read_against_the_earlier_books_facts(app, tmp_path):
    p, book2 = _project(tmp_path)
    assert canon_across.applies(p) and canon_across.series(p) and not canon_across.hybrid(p)
    llm = FakeLLM()
    rd.book_report(p, llm=llm)                          # book 1: its facts recorded
    report = rd.book_report(p, scope=book2, llm=llm)
    reads = [x for x in llm.prompts if "CHAPTER (The Return)" in x]
    assert reads and "FACTS FROM THE EARLIER BOOKS" in reads[-1]
    assert "OTHER FORMATS" not in reads[-1]
    first = next(c for c in report.chapters if c.chapter_id == "a1")
    cont = first.results["continuity"]
    assert cont.count == 0 and len(cont.notes) == 1     # a note, never counted
    note = cont.notes[0]
    assert note.other["chapter"] == "c2" and note.other["model"] == "fake-reader"
    assert "from the earlier books" in cont.message
    # The earlier book is never read against a later one.
    llm2 = FakeLLM()
    rd.book_report(p, llm=llm2)
    ch = p.manuscript.chapters[1]
    assert canon_across.facts_for(p, None, ch, ch.content) == []
    assert canon_across.key(p, None, ch, ch.content) == ""
    # On screen: Across the books, with Open and Right · Not right.
    from src.ui.readiness_issues import ChapterIssues
    view = ChapterIssues()
    view.outline_project = lambda: p
    view.resize(900, 700)
    view.show_chapter(first, text=RETURN)
    html = view.toPlainText()
    assert "Across the books" in html and "earlier books' facts" in html
    assert "Across formats" not in html and "Not right" in html
    assert "Open “The Pier” (The Pier)" in html
    # The spoiler guard stays a hybrid project's (dates needed there only).
    from src.ai import spoiler_guard
    assert spoiler_guard.needs(p) == "" and spoiler_guard.notes_for(p, "a1") == []


def test_the_style_sheet_lists_the_earlier_books_facts(tmp_path):
    p, book2 = _project(tmp_path)
    rd.book_report(p, llm=FakeLLM())
    facts = canon_across.other_facts(p, book2)
    assert facts and all(f["earlier"] and f["scope"] is None for f in facts)
    assert canon_across.against_words(p, book2) == "the earlier books"
    assert canon_across.other_facts(p, None) == []


# ── Carried over ──────────────────────────────────────────────────────

def _plant(p, book2):
    """Book 1's style sheet, a subplot, a tension, a note and story memory."""
    llm = FakeLLM()
    rd.book_report(p, llm=llm)
    p.story_planning.subplots = [Subplot(id="s", title="The lighthouse", description="Who "
                                         "keeps the light dark?"),
                                 Subplot(id="d", title="Done", description="x",
                                         status="resolved")]
    p.story_planning.tensions = [CharacterTension(id="t", title="Mara and Tobias",
                                                  stakes="Trust between them.",
                                                  current_state="unresolved")]
    p.story_memory.append(StoryMemoryEntry(text="Tobias never lies to Mara.", pinned=True))
    p.manuscript.chapters[2].planning.subplot_notes = []
    from src.models.project import SubplotNote
    p.manuscript.chapters[1].planning.subplot_notes = [
        SubplotNote(title="The ships", content="Three left; none came back.")]


def test_from_the_earlier_books_carries_people_threads_and_facts(tmp_path):
    p, book2 = _project(tmp_path)
    _plant(p, book2)
    c = series_carry.carried(p, book2)
    assert c.books == [None]
    people = dict(c.people)
    mara = [l.text for l in people["Mara Venn"]]
    assert mara[0] == "Last seen in “The Reveal” (The Pier)"
    assert "grey eyes" in mara and "is the captain's daughter" in mara
    assert "Tobias" in people
    threads = [l.text for l in c.threads]
    assert any("The lighthouse" in t for t in threads) and not any("Done" in t for t in threads)
    assert any("Mara and Tobias" in t for t in threads)
    assert any("The ships" in t for t in threads)
    fixed = [l.text for l in c.fixed]
    assert fixed[0] == "Tobias never lies to Mara."
    assert "Greywater: three ships sailed at dawn" in fixed
    assert series_carry.summary(c) == (f"2 people · 3 open threads · {len(c.fixed)} facts")
    assert series_carry.carried(p, None).empty                     # the first book


def test_the_companion_shows_from_the_earlier_books_in_a_later_book(app, tmp_path):
    from src.ui import series_carry_ui
    from src.ui.manuscript_editor import ChapterEditor
    p, book2 = _project(tmp_path)
    _plant(p, book2)
    ch = p.get_subproject(book2).manuscript.chapters[0]
    p.activate_subproject(book2)
    ed = ChapterEditor(ch, project=p)
    ed.resize(1000, 600)
    ed.show()
    app.processEvents()
    panel = ed.companion.panel
    label = panel.series_carry_label
    assert not label.isHidden() and "From the earlier books ▸" in label.text()
    sections = len(panel.sections)
    series_carry_ui._on_link(panel, series_carry_ui.LINK)
    text = label.text()
    assert "Where each person was left" in text and "Open threads" in text
    assert "Fixed so far" in text and "“The Pier” (book 1)" in text
    assert len(panel.sections) == sections                         # no new section
    # The first book's chapter: nothing.
    first = ChapterEditor(p.get_main_manuscript().chapters[0], project=p)
    assert first.companion.panel.series_carry_label.isHidden()


def test_no_line_in_the_companion_without_an_order(app, tmp_path):
    from src.ui.manuscript_editor import ChapterEditor
    p, book2 = _project(tmp_path, order=False)
    ed = ChapterEditor(p.get_subproject(book2).manuscript.chapters[0], project=p)
    assert ed.companion.panel.series_carry_label.isHidden()
    assert ed.companion.panel.series_carry_label.text() == ""


# ── Previously ────────────────────────────────────────────────────────

def test_previously_without_a_model_holds_every_chapter_of_the_earlier_book_in_order(tmp_path):
    p, book2 = _project(tmp_path)
    p.manuscript.chapters[1].planning.description = "Mara watches the ships leave"
    text = series_recap.template(p, book2)
    assert text.startswith("Previously\n\n“The Pier” (book 1)")
    at = [text.index(f"Chapter {n} “{t}”") for n, t in
          ((1, "The Storm"), (2, "The Pier"), (3, "The Reveal"))]
    assert at == sorted(at)
    assert "Chapter 2 “The Pier”: Mara watches the ships leave." in text
    assert "Chapter 1 “The Storm”: 1 scene: “The storm came in off the sea." in text
    assert series_recap.HINT in text                       # chapters shown by their scenes
    assert "Ash Road" not in text                          # only the earlier books
    # The model's stored outline is used when there is one (no request).
    rd.book_report(p, llm=FakeLLM())
    from src.ai import chapter_digest
    digests = chapter_digest.for_project(p, None)
    digests.ensure(FakeLLM(), p.manuscript.chapters[2], REVEAL)
    assert "Chapter 3 “The Reveal”: they wait. (from the model's outline)" in \
        series_recap.template(p, book2)


def test_previously_is_offered_in_the_package_for_a_later_book_only(app, tmp_path,
                                                                  monkeypatch):
    from src.ui import submission_package_view as spv
    from src.ui.submission_package_view import PackageView
    monkeypatch.setattr(spv, "ai_available", lambda: False)
    p, book2 = _project(tmp_path)
    view = PackageView()
    view.set_project(p)
    _settle(app)
    assert "previously" not in view.docs()                 # book 1
    view.scope_pick.setCurrentIndex(view.scope_pick.findData(book2))
    _settle(app)
    assert view.docs()[-1] == "previously"
    view.show_document("previously")
    _settle(app)
    assert view.doc_pick.currentText() == "Previously"
    assert view.editor.toPlainText().startswith("Previously\n\n“The Pier” (book 1)")
    entry = store.document(p, book2, "previously")
    assert entry["source"] == "template" and "Chapter 3 “The Reveal”" in entry["text"]
    assert "filled in from the earlier books' chapter summaries" in view.status.text()
    view.scope_pick.setCurrentIndex(view.scope_pick.findData(None))
    _settle(app)
    assert view.doc_pick.findData("previously") < 0 and view.kind != "previously"


def test_previously_with_a_fake_model_is_marked_kept_and_versioned(app, tmp_path, monkeypatch):
    from src.ai import word_suggest
    from src.ui import submission_package_view as spv
    p, book2 = _project(tmp_path)
    llm = FakeLLM()
    monkeypatch.setattr(word_suggest, "get_llm", lambda *a, **k: llm)
    monkeypatch.setattr(spv, "ai_available", lambda: False)
    view = spv.PackageView()
    view.set_project(p)
    _settle(app)
    view.scope_pick.setCurrentIndex(view.scope_pick.findData(book2))
    _settle(app)
    view.show_document("previously")                       # filled in from the story
    _settle(app)
    template = view.editor.toPlainText()
    result = spv.model_draft("previously", p, book2, [])
    asked = [x for x in llm.prompts if 'Write "Previously"' in x][-1]
    assert "Chapter 3 “The Reveal”" in asked and "voice" in asked.lower()
    assert result["text"].startswith("Previously\n\nMara watched three ships")
    assert result["voice"].startswith("A draft by the model")
    view.land(p, book2, "previously", result, "model")
    entry = store.document(p, book2, "previously")
    assert entry["source"] == "model" and entry["model"] == "fake-reader"
    assert [v["text"] for v in entry["versions"]] == [template]      # the template kept
    assert "drafted by fake-reader" in view.status.text()
    assert "A draft by the model" in view.status.text()
    assert "Earlier versions" in view.status.text()
    # A second draft keeps the first; restoring brings it back.
    view.land(p, book2, "previously", dict(result, text=result["text"] + " Again."), "model")
    entry = store.document(p, book2, "previously")
    assert len(entry["versions"]) == 2
    assert store.restore(p, book2, "previously", 1) == result["text"]
    # Nothing in the project file or a chapter.
    assert "Previously" not in Path(p.project_path).read_text()
    # A failing or empty model changes nothing.
    class Mute:
        model = "mute"

        def generate_text(self, *a, **k):
            return "Too short."
    with pytest.raises(RuntimeError):
        series_recap.draft(Mute(), p, book2)
    with pytest.raises(RuntimeError):
        series_recap.draft(llm, p, None)                   # the first book: nothing to recap


def test_previously_exports_on_its_own(app, tmp_path):
    from src.ai import submission_package as sp
    p, book2 = _project(tmp_path)
    out = tmp_path / "prev.txt"
    assert sp.export(p, book2, {"previously": series_recap.template(p, book2)}, str(out), "txt")
    assert "Chapter 1 “The Storm”" in out.read_text()


def test_seasons_in_order_use_the_kinds_words(tmp_path):
    p, book2 = _project(tmp_path, kind="podcast")
    pk.set_current(p)
    assert bo.word(p, book2, plural=True) == "seasons"
    assert bo.label(p, None) == "“The Pier” (season 1)"
    text = series_recap.template(p, book2)
    assert "Episode 1 “The Storm”" in text and "Chapter" not in text
    rd.book_report(p, llm=FakeLLM())
    assert canon_across.against_words(p, book2) == "the earlier seasons"


# ── Backwards compatible (rule 11) ────────────────────────────────────

def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file()}


class Frozen(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 28, 9, 0, 0)


def test_a_novel_with_novellas_and_no_order_opens_reads_and_saves_byte_for_byte(
        app, tmp_path, monkeypatch):
    import src.models.project as model
    from src.ui.manuscript_editor import ChapterEditor
    monkeypatch.setattr(model, "datetime", Frozen)
    p, book2 = _project(tmp_path, order=False)
    folder = tmp_path

    def round_trip():
        q = WriterProject.load_project(p.project_path)
        pk.set_current(q)
        for scope in (None, book2):
            rd.book_report(q, scope=scope)
        ed = ChapterEditor(q.get_subproject(book2).manuscript.chapters[0], project=q)
        assert ed.companion.panel.series_carry_label.isHidden()
        q.save_project(p.project_path)
        pk.set_current(None)

    def files():
        return {k: v for k, v in _files(folder).items()
                if "backup_" not in k and "companion_state" not in k and "readiness" not in k}
    round_trip()
    before = files()
    round_trip()
    assert files() == before
    assert not pk.kind_path(p).exists()


@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_a_project_of_each_kind_opens_reads_and_saves_unchanged(app, tmp_path, kind,
                                                                 monkeypatch):
    import src.models.project as model
    from kind_samples import build
    monkeypatch.setattr(model, "datetime", Frozen)
    folder = tmp_path / kind
    path = build(kind, folder).project_path

    def round_trip():
        q = WriterProject.load_project(path)
        pk.set_current(q)
        assert not bo.is_set(q) and not canon_across.series(q)
        rd.book_report(q)
        q.save_project(path)
        pk.set_current(None)

    def files():
        return {k: v for k, v in _files(folder).items()
                if "backup_" not in k and "companion_state" not in k and "readiness" not in k}
    round_trip()
    before = files()
    round_trip()
    assert files() == before


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        def round_trip():
            q = WriterProject.load_project(str(path))
            rd.book_report(q)
            assert series_carry.carried(q, None).empty
            q.save_project(str(path))
            return q
        round_trip()
        first = path.read_bytes()
        q = round_trip()
        assert path.read_bytes() == first
        assert not pk.kind_path(q).exists()
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_a_hybrid_project_reads_as_before_with_no_order(tmp_path):
    p, book2 = _project(tmp_path, order=False)
    assert pk.set_manuscript_kind(p, book2, "podcast")
    assert canon_across.hybrid(p) and canon_across.applies(p)
    assert canon_across.others(p, None) == [book2] and canon_across.others(p, book2) == [None]
    assert canon_across.against_words(p, book2) == "the project's other formats"
    # With an order, no book is read against a later one.
    bo.set_order(p, [None, book2])
    assert canon_across.others(p, None) == [] and canon_across.others(p, book2) == [None]


def test_the_safety_check_reports_the_order(tmp_path):
    import check_project_safety as cps
    p, book2 = _project(tmp_path, order=False)
    assert cps._series_line(p) == ""
    bo.set_order(p, [None, book2])
    assert cps._series_line(p) == "book order: The Pier → Ash Road (2 in the series)"
