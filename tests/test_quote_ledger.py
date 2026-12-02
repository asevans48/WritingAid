"""G.9: the quote ledger and the fact-check sheet.

Run:  QT_QPA_PLATFORM=offscreen venv/bin/python -m pytest -q tests/test_quote_ledger.py
"""

from __future__ import annotations

import csv
import io
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))

from src.data import people_timeline as pt
from src.data import quote_ledger as ql
from src.data import runtime
from src.data import source_links as sl
from src.data import sources_store as store
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject
from src.utils import quote_finder as qf

ONE = ("The council voted 5–2 on Tuesday to sell the reservoir.\n"
       "“We had no choice, none at all,” said Mayor Ana Ruiz.\n"
       "Councillor Dana Shaw was not convinced. \"Nobody has seen the audit, not one of us,\" "
       "Shaw said.\n"
       "In her letter to residents, Ruiz wrote:\n"
       "> The council has acted in good faith at every stage.\n"
       "The so-called “efficiency review” cost more than it saved.\n")
TWO = "“We had no real choice at all,” Ruiz said later.\nIt was a grey morning.\n"


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from PyQt6.QtWidgets import QFileDialog, QMessageBox
    monkeypatch.setattr(QMessageBox, "question",
                        staticmethod(lambda *a, **k: QMessageBox.StandardButton.Cancel))
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: ("", "")))
    from src.ui import notify
    for name in ("done", "empty", "notice"):
        monkeypatch.setattr(notify, name, lambda *a, **k: None)
    yield
    pk.set_current(None)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="journalism", texts=(ONE, TWO), true=False, people=True):
    p = WriterProject(name="Water Rights", manuscript=Manuscript(title="Water Rights"))
    p.project_path = str(tmp_path / f"{kind}.writerproj")
    for n, text in enumerate(texts, 1):
        ch = Chapter(id=f"c{n}", number=n, title=f"Reservoir {n}",
                     folder_root=p.manuscript.folder_root)
        ch.content = text
        ch.word_count = len(text.split())
        p.manuscript.chapters.append(ch)
    if people:
        p.characters = [Character(id="ar", name="Ana Ruiz", character_type="major"),
                        Character(id="ds", name="Dana Shaw", character_type="major")]
    pk.set_kind(p, kind)
    if true:
        pk.set_true_story(p, True)
    return p


def _link(p, words, source, chapter=0):
    ch = p.manuscript.chapters[chapter]
    return sl.make(ch, source, words, sl.line_of(ch.content, ch.content.index(words)))


# ── The finder ─────────────────────────────────────────────────────────

def test_curly_straight_single_and_block_quotations_are_found_with_their_speakers():
    found = qf.find(ONE)
    said = [(q.words, q.speaker, q.block) for q in found]
    assert said == [("We had no choice, none at all", "Mayor Ana Ruiz", False),
                    ("Nobody has seen the audit, not one of us", "Shaw", False),
                    ("The council has acted in good faith at every stage.", "Ruiz", True)]
    single = qf.find("‘We were told it was a temporary closure,’ said Rosa Lind.\nIt’s shut.")
    assert [(q.words, q.speaker) for q in single] == [
        ("We were told it was a temporary closure", "Rosa Lind")]


def test_a_split_quotation_a_run_on_one_and_a_pronoun_are_one_speakers():
    split = qf.find("“The water is safe to drink,” Ruiz said, “and it always has been.”")
    assert len(split) == 1 and split[0].speaker == "Ruiz" and "always has been" in split[0].words
    run_on = qf.find("Walt Hensley worked the gate.\n“I told them twice. Once in writing.\n"
                     "“Nobody wrote it down,” Hensley said.")
    assert len(run_on) == 1 and run_on[0].speaker == "Hensley"
    assert "Nobody wrote it down" in run_on[0].words and len(run_on[0].pieces) == 2
    back = qf.find("June Park runs the food bank.\n“Some of these families were donors,” she said.")
    assert back[0].speaker == "June Park" and back[0].written == "she"
    short = qf.find("The mayor paused.\n“No,” Ruiz said.")
    assert [(q.words, q.speaker) for q in short] == [("No", "Ruiz")]


def test_titles_scare_quotes_and_inch_marks_are_not_quotations():
    assert qf.find("The so-called “efficiency review” cost more than it saved.\n"
                   "I read it in “The Valley Ledger” last spring.\n"
                   "The pipe was cut to 6' 2\" lengths. James “Jimmy” Cole signed.") == []


def test_a_scripts_cues_are_not_quotations_and_a_label_names_the_speaker():
    from types import SimpleNamespace
    from src.data import script_marks
    p = SimpleNamespace(project_kind="podcast", true_story=True, characters=[])
    text = ("[NOTE: \"check this against the logbook, please\"]\n"
            "MARIA: “Caller reports noise at the dam, three a.m.”")
    found = qf.find(text, lambda t: script_marks.mask(p, t))
    assert [(q.words, q.speaker) for q in found] == [
        ("Caller reports noise at the dam, three a.m.", "Maria")]


def test_the_score_matches_the_scorer_and_meets_four_in_five():
    import score_claims
    res = score_claims.score_quotes()
    assert {"right": res["right"], "found": res["found"], "speaker_right": res["speaker_right"],
            "marked": res["marked"]} == qf.SCORES
    assert res["meets"] == qf.meets() is True
    assert "Quote finder" in score_claims.quotes_table(res)


# ── Only for a true story ──────────────────────────────────────────────

@pytest.mark.parametrize("kind, true, listed", [
    ("novel", False, False), ("podcast", False, False), ("video_series", False, False),
    ("journalism", False, True), ("editorial_series", False, True), ("podcast", True, True),
    ("novel", True, True)])
def test_dialogue_in_a_story_that_is_not_true_is_never_listed(tmp_path, kind, true, listed):
    p = _project(tmp_path, kind, true=true)
    assert bool(ql.entries(p)) == listed
    assert bool(ql.sheet_rows(p)) == listed
    assert bool(ql.quotes_in(p, ONE)) == listed


# ── The ledger ─────────────────────────────────────────────────────────

def test_each_quotation_with_its_person_source_date_and_record_and_the_first_ones(tmp_path):
    p = _project(tmp_path)
    ortiz = store.add(p, "Maria Ortiz", about="Clerk", date="12 Nov 2026")
    _link(p, "said Mayor Ana Ruiz", ortiz)
    secret = store.add(p, "Deep Throat")
    store.update(p, secret["id"], on_record=False)
    pt.set_person(p, "ds", source=secret["id"])
    items = ql.entries(p)
    by = {e.words[:12]: e for e in items}
    ruiz = by["We had no ch"]
    assert (ruiz.person, ruiz.source, ruiz.date, ruiz.on_record, ruiz.problem) == (
        "Ana Ruiz", "Maria Ortiz", "12 Nov 2026", True, "")
    shaw = by["Nobody has s"]
    assert (shaw.person, shaw.source, shaw.on_record, shaw.problem) == (
        "Dana Shaw", "Deep Throat", False, ql.OFF_RECORD)       # from her People page
    block = by["The council "]
    assert block.block and block.person == "Ana Ruiz" and block.problem == ql.NO_SOURCE
    first, rest = ql.ordered(items)
    assert [e.words[:6] for e in first] == ["Nobody", "The co", "We had"]
    assert [e.words[:6] for e in rest] == ["We had"]
    assert [e.chapter for e in first][-1] == "Article 2: Reservoir 2"
    # The same quotation in other words.
    assert ruiz.also == ["also in Article 2, worded differently"]
    assert first[-1].also == ["also in Article 1, worded differently"]
    assert all(e.state == ql.UNCHECKED for e in items)


def test_an_anonymous_quote_from_an_off_the_record_source_is_not_a_problem(tmp_path):
    p = _project(tmp_path, texts=("“The audit was rewritten twice before it came out,” "
                                  "a council employee said.\n",))
    secret = store.add(p, "Deep Throat")
    store.update(p, secret["id"], on_record=False)
    _link(p, "a council employee said", store.get(p, secret["id"]))
    (e,) = ql.entries(p)
    assert e.speaker == "a council employee" and e.on_record is False and e.problem == ""


def test_the_state_is_stored_only_when_set_and_unchecked_takes_it_away(tmp_path):
    p = _project(tmp_path)
    items = ql.entries(p)
    ql.sheet_rows(p)
    assert not pk.kind_path(p).exists()                        # nothing stored by looking
    assert ql.set_state(p, items[0].key, ql.CHECKED)
    assert runtime.load(p)["quote_states"] == {items[0].key: "checked"}
    assert ql.entries(p)[0].state == ql.CHECKED
    # Unknown keys of the file are kept; approved; then unchecked takes it out.
    ql.set_state(p, items[1].key, ql.APPROVED)
    assert ql.states(p) == {items[0].key: "checked", items[1].key: "approved"}
    ql.set_state(p, items[0].key, ql.UNCHECKED)
    ql.set_state(p, items[1].key, ql.UNCHECKED)
    assert "quote_states" not in runtime.load(p)
    assert not ql.set_state(p, items[0].key, "accurate")       # no such state


# ── The fact-check sheet ───────────────────────────────────────────────

MARKERS = {"reach": "MARK-REACH-555", "notes": "MARK-SOURCE-NOTES", "off": "MARK-OFF-NAME",
           "role": "MARK-ROLE", "on_record": "MARK-ONREC", "say_as": "MARK-SAYAS",
           "person_notes": "MARK-PERSON-NOTES", "secret": "MARK-SECRET",
           # G.10: People ▸ Asked for comment (how they were reached, about what, when)
           "asked_how": "MARK-ASKED-HOW", "asked_about": "MARK-ASKED-ABOUT",
           "asked_on": "MARK-ASKED-ON", "replied_on": "MARK-REPLIED-ON"}


def _planted(tmp_path):
    p = _project(tmp_path)
    ortiz = store.add(p, "Maria Ortiz", about="Clerk", date="12 Nov 2026",
                      reach=MARKERS["reach"], notes=MARKERS["notes"])
    _link(p, "said Mayor Ana Ruiz", ortiz)
    off = store.add(p, MARKERS["off"], reach="x " + MARKERS["reach"])
    store.update(p, off["id"], on_record=False)
    pt.set_person(p, "ds", source=off["id"], role=MARKERS["role"],
                  on_record=MARKERS["on_record"], say_as=MARKERS["say_as"])
    for c in p.characters:
        c.notes, c.secret = MARKERS["person_notes"], MARKERS["secret"]
    from src.data import right_of_reply as rr                    # G.10
    rr.set_requests(p, "ds", [{"on": MARKERS["asked_on"], "how": MARKERS["asked_how"],
                               "about": MARKERS["asked_about"], "say_so": True}])
    rr.set_requests(p, "ar", [{"on": "1 Dec 2026", "how": MARKERS["asked_how"],
                               "answer": "replied", "replied_on": MARKERS["replied_on"]}])
    return p


def test_the_sheet_lists_every_claim_and_quote_in_order(tmp_path):
    p = _planted(tmp_path)
    rows = ql.sheet_rows(p)
    assert [(r["Part"], r["Type"]) for r in rows] == [
        ("Article 1: Reservoir 1", "Claim"), ("Article 1: Reservoir 1", "Quote"),
        ("Article 1: Reservoir 1", "Quote"), ("Article 1: Reservoir 1", "Quote"),
        ("Article 2: Reservoir 2", "Quote")]
    claim, ruiz, shaw, block, again = rows
    assert claim["Sentence"].startswith("The council voted 5–2") and claim["State"] == "Still open"
    assert claim["What"] == "A figure" and claim["Source"] == "none"
    assert ruiz["Source"] == "Maria Ortiz (person), Clerk, 12 Nov 2026"
    assert ruiz["Said by"] == "Mayor Ana Ruiz" and ruiz["State"] == "Unchecked"
    assert shaw["Source"] == "Unnamed source (person)"           # her People page's, public
    assert block["Sentence"].startswith("> The council") and block["Source"] == "none"
    assert "worded differently" in again["What"]


def test_csv_and_word_parse_back_and_no_private_field_reaches_any_format(tmp_path):
    from docx import Document
    from src.export import fact_check_export as fx
    p = _planted(tmp_path)
    rows = ql.sheet_rows(p)
    out = tmp_path / "out"
    out.mkdir()
    for fmt in fx.FORMATS:
        assert fx.export(rows, str(out / f"sheet.{fmt}"), fmt, p.name)
    back = list(csv.DictReader(io.StringIO((out / "sheet.csv").read_text(encoding="utf-8-sig"))))
    assert back == [{c: r[c] for c in fx.COLUMNS} for r in rows]
    doc = Document(str(out / "sheet.docx"))
    table = doc.tables[0]
    assert [c.text for c in table.rows[0].cells] == list(fx.COLUMNS)
    assert [[c.text for c in row.cells] for row in table.rows[1:]] == [
        [r[c] for c in fx.COLUMNS] for r in rows]
    page = (out / "sheet.html").read_text(encoding="utf-8")
    assert "<table>" in page and "Fact-check sheet: Water Rights" in page
    word_text = "\n".join([para.text for para in doc.paragraphs]
                          + [c.text for row in table.rows for c in row.cells])
    for text in ((out / "sheet.csv").read_text(encoding="utf-8-sig"), page, word_text):
        for marker in MARKERS.values():
            assert marker not in text, marker
    assert not fx.export(rows, str(out / "sheet.pdf"), "pdf")


def test_the_sheet_and_ledger_are_kept_from_model_and_export_code():
    for folder in ("src/ai", "src/export"):
        for f in (ROOT / folder).rglob("*.py"):
            text = f.read_text(encoding="utf-8")
            assert "quote_ledger" not in text, f
    exporter = (ROOT / "src/export/fact_check_export.py").read_text(encoding="utf-8")
    for name in ("sources_store", "people_timeline", "kind.json", "runtime", "claims_report"):
        assert name not in exporter


# ── On screen ──────────────────────────────────────────────────────────

def _critique(app, p):
    from src.ai import claims_report
    from src.ai.chapter_analysis_agent import CritiqueOrchestrator
    from src.ai.critique_parts import run_in_parts
    from src.ui.grader_widget import GraderWidget
    pk.set_current(p)
    g = GraderWidget()
    g.set_project(p)
    ch = p.manuscript.chapters[0]
    report = run_in_parts(CritiqueOrchestrator(primary_llm=None, project=p),
                          [{"title": ch.title, "text": ch.content, "index": 0, "id": ch.id}],
                          [claims_report.KIND], "default", "")
    g._on_critique_finished(report)
    app.processEvents()
    return g


def _click(g, url):
    from PyQt6.QtCore import QUrl
    g._handle_link_click(QUrl(url))


def test_the_claims_tab_shows_quotes_sets_a_state_and_goes_back(app, tmp_path):
    from src.ai import claims_report
    p = _project(tmp_path)
    _link(p, "said Mayor Ana Ruiz", store.add(p, "Maria Ortiz", date="12 Nov 2026"))
    g = _critique(app, p)
    try:
        browser = g._report_tabs[claims_report.KIND][0]
        assert "View: <b>Claims</b>" in browser.toHtml() or "View: " in browser.toPlainText()
        assert "Still open" in browser.toPlainText()
        _click(g, "analysis:claims-quotes:x")
        page = browser.toPlainText()
        assert "never says whether a quote is accurate" in page
        assert "Look at these first (3)" in page and "The rest, in order (1)" in page
        assert "No source linked." in page and "Names someone whose source" not in page
        assert "Said by: Ana Ruiz (People)" in page and "Maria Ortiz, on the record" in page \
            or "Maria Ortiz (Person), on the record, 12 Nov 2026" in page
        assert "Also in Article 2, worded differently." in page
        assert "wa-goto:c1?q=" in browser.toHtml()
        assert "4 quotations: 4 unchecked, 0 checked, 0 approved." in page
        assert not pk.kind_path(p).exists()
        items = g._quote_entries
        n = next(i for i, e in enumerate(items) if e.person == "Ana Ruiz" and e.source)
        _click(g, f"analysis:claims-qstate:approved:{n}")
        assert ql.states(p) == {items[n].key: "approved"}
        assert "3 unchecked, 0 checked, 1 approved" in browser.toPlainText()
        _click(g, "analysis:claims-claims:x")
        assert "Still open" in browser.toPlainText() and "Look at these first" not in \
            browser.toPlainText()
    finally:
        g.close()


def test_the_open_chapters_unsaved_words_are_read(app, tmp_path, monkeypatch):
    from src.ui import quote_ledger_ui as ui

    class Editor:
        def toPlainText(self):
            return "“Every word of this was typed a moment ago,” Shaw said."

    class CE:
        chapter = None
        editor = Editor()
    p = _project(tmp_path)
    CE.chapter = p.manuscript.chapters[1]
    from src.ui import analysis_menu
    monkeypatch.setattr(analysis_menu, "_chapter_editor", lambda g: CE())
    texts = ui.live_texts(object())
    assert texts == {"c2": CE.editor.toPlainText()}
    words = [e.words for e in ql.entries(p, texts)]
    assert "Every word of this was typed a moment ago" in words
    assert "We had no real choice at all" not in words


def test_the_export_box_offers_the_sheet_and_writes_it(app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QFileDialog
    from src.ui import claims_report_ui as ui
    p = _planted(tmp_path)
    g = _critique(app, p)
    seen = []
    target = tmp_path / "sheets" / "Water Rights fact-check"
    target.parent.mkdir()

    def box(*a, **k):
        seen.append(a)
        return str(target), ui.SHEET_TYPES[2][0]                 # CSV, no extension typed
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(box))
    try:
        _click(g, "analysis:claims-quotes:x")
        _click(g, "analysis:claims-sheet:x")
        filters, chosen = seen[0][3], seen[0][4]
        assert filters.split(";;") == ["Markdown (*.md)", "Text (*.txt)",
                                       "Fact-check sheet, Word (*.docx)",
                                       "Fact-check sheet, web page (*.html)",
                                       "Fact-check sheet, CSV (*.csv)"]
        assert chosen == "Fact-check sheet, Word (*.docx)"
        written = target.with_suffix(".csv")
        rows = list(csv.DictReader(io.StringIO(written.read_text(encoding="utf-8-sig"))))
        assert len(rows) == 5 and rows[0]["Type"] == "Claim"
        # The claims list's Markdown is as before.
        md = tmp_path / "sheets" / "list.md"
        assert ui.export(g, str(md)) == str(md)
        assert md.read_text(encoding="utf-8").startswith("# Claims: Water Rights")
        # An extension added to an existing file's name asks first (Cancel keeps it).
        before = written.read_bytes()
        assert ui.export(g) == "" and written.read_bytes() == before
    finally:
        g.close()


# ── A project from before is unchanged ─────────────────────────────────

def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file()
            and "backup_" not in str(f) and "companion_state" not in str(f)
            and "critique" not in f.name}


@pytest.mark.parametrize("kind", ["journalism", "editorial_series", "podcast", "video_series",
                                  "novel"])
def test_a_project_of_each_kind_that_never_set_a_state_is_unchanged(app, tmp_path, kind,
                                                                    monkeypatch):
    import src.models.project as model
    from src.ui import quote_ledger_ui as ui

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    folder = tmp_path / "proj"
    folder.mkdir()
    p = _project(folder, kind)
    p.save_project(p.project_path)
    path = p.project_path

    def round_trip():
        q = WriterProject.load_project(path)
        g = _critique(app, q)
        try:
            _click(g, "analysis:claims-quotes:x")
            assert bool(getattr(g, "_quote_entries", None)) == (kind in ("journalism",
                                                                          "editorial_series"))
            ql.sheet_rows(q)
        finally:
            g.close()
        q.save_project(path)
        pk.set_current(None)
    round_trip()
    before = _files(folder)
    round_trip()
    assert _files(folder) == before
    kind_file = next((v for k, v in before.items() if k.endswith(".kind.json")), b"{}")
    assert b"quote_states" not in kind_file


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    from src.ui.grader_widget import GraderWidget

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        def round_trip():
            q = WriterProject.load_project(str(path))
            pk.set_current(q)
            g = GraderWidget()
            g.set_project(q)
            from src.ai import claims_report
            assert claims_report.KIND not in g.report_checkboxes
            g.close()
            assert ql.entries(q) == [] and ql.sheet_rows(q) == []
            q.save_project(str(path))
            return q
        round_trip()
        first = path.read_bytes()
        chapters = {f: f.read_bytes() for f in d.rglob("*.md")}
        q = round_trip()
        assert path.read_bytes() == first
        assert {f: f.read_bytes() for f in d.rglob("*.md")} == chapters
        assert not pk.kind_path(q).exists()
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_the_safety_check_counts_the_quote_states(tmp_path):
    import check_project_safety as cps
    p = _project(tmp_path)
    p.save_project(p.project_path)
    assert cps._quote_line(p) == ""
    items = ql.entries(p)
    ql.set_state(p, items[0].key, ql.CHECKED)
    ql.set_state(p, items[1].key, ql.APPROVED)
    assert cps._quote_line(p) == \
        "quote states: 2 set (1 checked, 1 approved)"


def test_another_projects_open_chapter_is_not_read(app, tmp_path):
    """A main window of another project, left open, has its own chapter
    "c1" open in Write: its words are not this project's (found 1 Dec: a
    window left by an earlier test on the same worker made the Quotes view
    count 31 quotations from another book)."""
    from types import SimpleNamespace
    from PyQt6.QtWidgets import QPlainTextEdit, QWidget
    from src.ui import quote_ledger_ui
    mine = _project(tmp_path)
    other = _project(tmp_path / "other")
    stray = QWidget()                                  # a top-level window, as the app's
    grader = QWidget(stray)                            # found through its parent, first
    grader.project = mine
    text = QPlainTextEdit('"I don\'t know where it\'s gone," she said.')
    stray.grader_widget = object()
    stray.manuscript_editor = SimpleNamespace(current_chapter_editor=SimpleNamespace(
        chapter=other.manuscript.chapters[0], project=other, editor=text))
    try:
        assert quote_ledger_ui.live_texts(grader) == {}
        stray.manuscript_editor.current_chapter_editor.project = mine
        assert quote_ledger_ui.live_texts(grader) == {"c1": text.toPlainText()}
    finally:
        stray.deleteLater()
        text.deleteLater()
        app.processEvents()
