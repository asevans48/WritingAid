"""G.10: right of reply and corrections.

Run:  QT_QPA_PLATFORM=offscreen venv/bin/python -m pytest -q tests/test_right_of_reply.py
"""

from __future__ import annotations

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

from src.ai import article_package as ap
from src.data import article_sources
from src.data import corrections as cr
from src.data import people_timeline as pt
from src.data import right_of_reply as rr
from src.data import runtime, safe_store
from src.data import series_status as ss
from src.data import sources_store
from src.data import submission_store as store
from src.export import article_export as ae
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

ONE = ("The council voted 5–2 on Tuesday to sell the reservoir.\n"
       "Councillor Dana Shaw accused the mayor of hiding the audit from residents.\n"
       "Mayor Ana Ruiz was accused of lying about the price by two former clerks.\n"
       "It was a grey morning.\n")
TWO = "Paul Vance embezzled the fund, the court heard.\nNothing else happened.\n"
C1 = "chapter:c1"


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
    import src.data.writer_contact as wc
    monkeypatch.setattr(wc, "load", lambda config=None: {"name": "Ann Writer", "phone": "",
                                                         "email": "", "address": ""})
    monkeypatch.setattr(rr, "today", lambda: "28 November 2026")
    monkeypatch.setattr(ap, "today", lambda: "28 November 2026")
    safe_store._reset_for_tests()
    yield
    pk.set_current(None)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="journalism", texts=(ONE, TWO), true=False):
    p = WriterProject(name="Water Rights", manuscript=Manuscript(title="Water Rights"))
    p.project_path = str(tmp_path / f"{kind}.writerproj")
    for n, text in enumerate(texts, 1):
        ch = Chapter(id=f"c{n}", number=n, title=f"Reservoir {n}",
                     folder_root=p.manuscript.folder_root)
        ch.content = text
        ch.word_count = len(text.split())
        p.manuscript.chapters.append(ch)
    p.characters = [Character(id="ar", name="Ana Ruiz", character_type="major"),
                    Character(id="ds", name="Dana Shaw", character_type="major")]
    pk.set_kind(p, kind)
    if true:
        pk.set_true_story(p, True)
    return p


def _kind_file(p):
    path = pk.kind_path(p)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


# ── Asked for comment: the stored list ─────────────────────────────────

def test_a_persons_requests_save_and_reopen_with_only_what_was_filled(tmp_path):
    p = _project(tmp_path)
    pt.set_person(p, "ds", role="Councillor")
    assert rr.requests(p, "ds") == []
    assert rr.add_request(p, "ds", how="email", about="the audit")
    assert rr.set_requests(p, "ds", rr.requests(p, "ds") + [
        {"on": "20 Nov 2026", "how": "  phone ", "answer": "replied", "replied_on": "21 Nov 2026",
         "say_so": True},
        {"on": "", "how": "", "about": "", "answer": "", "say_so": True}])     # empty: left out
    stored = _kind_file(p)["people"]["ds"]
    assert stored["role"] == "Councillor"                       # F.9's field kept
    assert stored["asked"] == [
        {"on": "28 November 2026", "how": "email", "about": "the audit"},
        {"on": "20 Nov 2026", "how": "phone", "answer": "replied", "replied_on": "21 Nov 2026",
         "say_so": True}]
    # F.9's own save keeps the list; nothing is written when nothing changed.
    pt.set_person(p, "ds", role="Councillor, ward 3")
    assert len(_kind_file(p)["people"]["ds"]["asked"]) == 2
    before = pk.kind_path(p).read_bytes()
    assert not rr.set_requests(p, "ds", rr.requests(p, "ds"))
    assert pk.kind_path(p).read_bytes() == before
    # Reopened from the file: the same list.
    q = WriterProject(name="Water Rights", manuscript=Manuscript(title="Water Rights"))
    q.project_path = p.project_path
    assert rr.requests(q, "ds")[1]["answer"] == "replied"
    # An empty list takes the key away, and the entry with its last field.
    assert rr.set_requests(p, "ds", [])
    assert "asked" not in _kind_file(p)["people"]["ds"]
    pt.set_person(p, "ds", role="")
    assert "people" not in _kind_file(p)
    assert rr.counts(p) == (0, 0)


def test_the_state_beside_an_allegation_and_the_sentence_offered():
    assert rr.state_words([]) == "not asked"
    year = datetime.now().year
    rows = [{"on": f"12 Nov {year}", "answer": "", "say_so": True},
            {"on": "not a date", "answer": "declined"}]
    assert rr.state_words(rows) == "asked 12 Nov, no reply"        # the dated one is latest
    assert rr.offered_sentence("Dana Shaw", rows) == \
        "Dana Shaw did not reply to a request for comment."
    rows.append({"on": f"14 Nov {year}", "answer": "declined", "say_so": True})
    assert rr.state_words(rows) == "asked 14 Nov, declined"
    assert rr.offered_sentence("Dana Shaw", rows) == "Dana Shaw declined to comment."
    rows.append({"on": f"16 Nov {year}", "answer": "replied", "replied_on": f"17 Nov {year}"})
    assert rr.state_words(rows) == "asked 16 Nov, replied 17 Nov"
    assert rr.offered_sentence("Dana Shaw", rows) == ""             # a reply is quoted by you
    assert rr.state_words([{"on": "12 Nov 2020"}]) == "asked 12 Nov 2020, no reply"
    assert rr.offered_sentence("Dana Shaw", [{"on": "12 Nov"}]) == ""   # not ticked
    assert rr.in_text("Dana Shaw declined to comment.", "Then: dana shaw  declined to comment!")


# ── The Right of reply view ────────────────────────────────────────────

def test_each_allegation_against_a_named_person_with_not_asked_first(tmp_path):
    p = _project(tmp_path)
    year = datetime.now().year
    rr.set_requests(p, "ds", [{"on": f"12 Nov {year}", "how": "email"}])
    items = rr.allegations(p)
    assert [(a.chapter, a.named, a.person) for a in items] == [
        ("Article 1: Reservoir 1", "Councillor Dana Shaw", "Dana Shaw"),
        ("Article 1: Reservoir 1", "Mayor Ana Ruiz", "Ana Ruiz"),
        ("Article 2: Reservoir 2", "Paul Vance", "")]
    first, rest = rr.ordered(items)
    assert [a.named for a in first] == ["Mayor Ana Ruiz", "Paul Vance"]
    assert [(a.named, a.state) for a in rest] == [("Councillor Dana Shaw",
                                                   "asked 12 Nov, no reply")]
    # An allegation answered "Not a claim" is not listed.
    from src.ai import claims_answers
    claims_answers.answer(p, items[2].passage, "not a claim")
    assert [a.named for a in rr.allegations(p)] == ["Councillor Dana Shaw", "Mayor Ana Ruiz"]


@pytest.mark.parametrize("kind,true,listed", [("journalism", False, True),
                                              ("editorial_series", False, True),
                                              ("podcast", True, True), ("podcast", False, False),
                                              ("novel", False, False)])
def test_only_a_true_story_lists_allegations(tmp_path, kind, true, listed):
    p = _project(tmp_path, kind, true=true)
    assert bool(rr.allegations(p)) == listed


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


class _MW:
    """A main window with Write's manuscript editor: a real chapter editor."""

    def __init__(self, p, app):
        self.p, self.app = p, app
        self.manuscript_editor = self
        self.current_chapter_editor = None
        self.opened = []

    def open_chapter(self, cid):
        from src.ui.manuscript_editor import ChapterEditor
        ch = next(c for c in self.p.manuscript.chapters if c.id == cid)
        self.opened.append(cid)
        self.current_chapter_editor = ChapterEditor(ch, project=self.p)


def test_the_claims_tab_shows_right_of_reply_and_inserts_the_offered_sentence(app, tmp_path,
                                                                              monkeypatch):
    from src.ai import claims_report
    from src.ui import analysis_menu
    from src.ui import right_of_reply_ui as ui
    p = _project(tmp_path)
    rr.set_requests(p, "ds", [{"on": "12 Nov 2026", "how": "MARK-HOW", "say_so": True}])
    g = _critique(app, p)
    mw = _MW(p, app)
    monkeypatch.setattr(analysis_menu, "_chapter_editor", lambda grader: mw.current_chapter_editor)
    try:
        browser = g._report_tabs[claims_report.KIND][0]
        assert "Right of reply" in browser.toPlainText()             # the view line
        _click(g, "analysis:claims-reply:x")
        page = browser.toPlainText()
        assert "View: Claims · Quotes · Right of reply" in page
        assert "A note, not a flag" in page
        assert "Not asked (2)" in page and "Asked (1)" in page
        assert page.index("Not asked (2)") < page.index("Mayor Ana Ruiz was accused") \
            < page.index("Asked (1)") < page.index("Councillor Dana Shaw accused")
        assert "Against: Dana Shaw (People)" in page
        assert "Paul Vance, not on People" in page
        assert "For the article: “Dana Shaw did not reply to a request for comment.”" in page
        assert "MARK-HOW" not in browser.toHtml()                      # how: never shown here
        assert "3 allegations: 2 not asked, 1 asked." in page
        n = next(i for i, a in enumerate(g._reply_items) if a.person == "Dana Shaw")
        assert not mw.opened
        assert ui.insert(g, str(n), main_window=mw)
        assert mw.opened == ["c1"]                                     # opened in Write first
        ce = mw.current_chapter_editor
        assert ("Councillor Dana Shaw accused the mayor of hiding the audit from residents. "
                "Dana Shaw did not reply to a request for comment.\n"
                "Mayor Ana Ruiz") in ce.editor.toPlainText()
        page = browser.toPlainText()
        assert "In the article: “Dana Shaw did not reply" in page and "For the article" \
            not in page
        assert not ui.insert(g, str(n), main_window=mw)                # not offered twice
        ce.editor.document().undo()                                    # one edit: Ctrl+Z
        assert "did not reply" not in ce.editor.toPlainText()
        assert ce.editor.toPlainText() == ONE
        # A sentence changed since it was shown is not touched.
        ui.show(g)
        ce.editor.setPlainText(ONE.replace("hiding the audit", "hiding it"))
        before = ce.editor.toPlainText()
        assert not ui.insert(g, str(n), main_window=mw)
        assert ce.editor.toPlainText() == before
        _click(g, "analysis:claims-claims:x")
        assert "Still open" in browser.toPlainText()
    finally:
        g.close()


# ── Asked for comment on the person's page ─────────────────────────────

def _chars(app, p):
    from src.ui.characters_widget import CharactersWidget
    pk.set_current(p)
    w = CharactersWidget()
    w.set_project(p)
    w.load_data(p.characters)
    w.resize(1100, 800)
    w.show()
    w.character_list.setCurrentRow(1)                     # Dana Shaw
    app.processEvents()
    return w


def test_the_persons_page_keeps_a_list_of_requests(app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QMessageBox
    p = _project(tmp_path)
    w = _chars(app, p)
    try:
        part = w.current_character_widget.person_part.asked
        assert part.none_label.isVisible() and not part.rows
        assert not pk.kind_path(p).exists()                       # nothing stored by looking
        row = part.add()
        assert rr.requests(p, "ds")[0]["on"] == "28 November 2026"
        row.how_edit.setText("email to her office")
        row.how_edit.editingFinished.emit()
        row.about_edit.setText("the audit")
        row.about_edit.editingFinished.emit()
        assert row.replied_edit.isHidden()
        row.answer_combo.setCurrentIndex(row.answer_combo.findData(rr.REPLIED))
        row.answer_combo.activated.emit(row.answer_combo.currentIndex())
        assert not row.replied_edit.isHidden() and not row.say_so.isEnabled()
        row.answer_combo.setCurrentIndex(row.answer_combo.findData(rr.DECLINED))
        row.answer_combo.activated.emit(row.answer_combo.currentIndex())
        row.say_so.setChecked(True)
        assert rr.requests(p, "ds") == [{"on": "28 November 2026", "how": "email to her office",
                                         "about": "the audit", "answer": "declined",
                                         "replied_on": "", "say_so": True}]
        assert "Dana Shaw" in row.say_so.toolTip()
        # Remove asks first: Cancel keeps it, Yes takes it away.
        assert not part.remove(row) and len(rr.requests(p, "ds")) == 1
        monkeypatch.setattr(QMessageBox, "question",
                            staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
        assert part.remove(row)
        assert rr.requests(p, "ds") == [] and part.none_label.isVisibleTo(part)
    finally:
        w.close()
    # Reopened: the list comes back as stored.
    rr.set_requests(p, "ds", [{"on": "1 Dec 2026", "how": "phone", "answer": "replied",
                               "replied_on": "2 Dec 2026"}])
    w = _chars(app, p)
    try:
        part = w.current_character_widget.person_part.asked
        assert [r.values()["replied_on"] for r in part.rows] == ["2 Dec 2026"]
    finally:
        w.close()


# ── Corrections ────────────────────────────────────────────────────────

CORR = ("2 December 2026\n"
        "What was wrong: The article said the council voted 6–1\n"
        "What it says now: The council voted 5–2.\n\n"
        "28 November 2026\n"
        "What was wrong: It gave the mayor's name as Ana Ruis.\n"
        "What it says now: Her name is Ana Ruiz.\n\n"
        "30 November 2026\n"
        "What was wrong: [what the article said]\n"
        "What it says now: [what it says now]")


def test_corrections_are_read_newest_first_and_the_template_is_none():
    assert cr.parse(cr.template("28 November 2026")) == []
    items = cr.newest_first(cr.parse(CORR))
    assert [c.date for c in items] == ["2 December 2026", "28 November 2026"]
    assert cr.line(items[0]) == ("**2 December 2026.** What was wrong: The article said the "
                                 "council voted 6–1. What it says now: The council voted 5–2.")
    assert cr.parse("Today\nWrong: x\nNow: y\nand more")[0].now == "y and more"
    undated = cr.newest_first(cr.parse("Wrong: a\nNow: b\n\n1 Dec 2026\nWrong: c\nNow: d"))
    assert [c.wrong for c in undated] == ["c", "a"]


def _article(tmp_path, kind="journalism"):
    p = _project(tmp_path, kind, texts=("The council voted 5–2.\n\nIt was a grey morning.",
                                        "The buyer was a company with no staff."))
    return p


def _export(tmp_path, p, fmt, name, **k):
    out = tmp_path / f"{name}.{fmt}"
    k.setdefault("chapter", p.manuscript.chapters[0])
    assert ae.export(p, p.manuscript, str(out), fmt,
                     sources=article_sources.public_sources(p), **k)
    if fmt == "docx":
        from docx import Document
        return "\n".join(par.text for par in Document(str(out)).paragraphs), out
    return out.read_text(encoding="utf-8"), out


@pytest.mark.parametrize("fmt", ["md", "html", "docx"])
def test_export_article_prints_the_corrections_at_the_end_newest_first(tmp_path, fmt):
    p = _article(tmp_path)
    store.set_text(p, C1, cr.DOC, CORR)
    text, _ = _export(tmp_path, p, fmt, "one")
    assert "Corrections" in text
    assert text.index("grey morning") < text.index("Corrections") \
        < text.index("voted 6–1") < text.index("Ana Ruis.")
    assert "30 November 2026" not in text and "[what" not in text
    if fmt == "md":
        assert "## Corrections\n\n**2 December 2026.** What was wrong:" in text
    if fmt == "html":
        assert '<h2>Corrections</h2>\n<p class="correction"><strong>2 December 2026.</strong>' \
            in text
    # A whole series: under the part that has them, a level down.
    text, _ = _export(tmp_path, p, fmt, "series", chapter=None)
    assert text.index("Reservoir 1") < text.index("Corrections") < text.index("Reservoir 2")
    if fmt == "md":
        assert "### Corrections" in text


@pytest.mark.parametrize("fmt", ["md", "html", "docx"])
def test_an_article_with_no_corrections_exports_byte_for_byte_as_before(tmp_path, fmt,
                                                                       monkeypatch):
    p = _article(tmp_path)
    ss.set_status(p, "c1", ss.PUBLISHED)
    before = {}
    for k in ({}, {"chapter": None}):
        with monkeypatch.context() as m:
            m.setattr(ae, "_corrections", lambda *a: [])              # the export before G.10
            before[str(k)] = ae.build(p, p.manuscript, chapter=k.get(
                "chapter", p.manuscript.chapters[0]))
    if fmt != "docx":
        first, path = _export(tmp_path, p, fmt, "plain")
        store.set_text(p, C1, cr.DOC, cr.template("28 November 2026"))   # opened, not used
        again, _ = _export(tmp_path, p, fmt, "template")
        assert first == again and "Corrections" not in first
        old = (ae.to_markdown if fmt == "md" else ae.to_html)(before["{}"])
        assert first == old
    for k in ({}, {"chapter": None}):
        now = ae.build(p, p.manuscript, chapter=k.get("chapter", p.manuscript.chapters[0]))
        assert now == before[str(k)]


def test_the_package_offers_corrections_only_for_a_published_part(tmp_path, app, monkeypatch):
    from src.ui import submission_package_view as spv
    from src.ui.agent_manager_widget import AgentManagerWidget
    monkeypatch.setattr(spv, "ai_available", lambda: False)
    p = _article(tmp_path, "editorial_series")
    w = AgentManagerWidget()
    w.load_data(p.agent_contacts)
    w.set_project(p)
    w.resize(1024, 600)
    w.show()

    def docs(view):
        return [view.doc_pick.itemText(i) for i in range(view.doc_pick.count())]
    try:
        w.agent_list.setCurrentRow(0)
        _settle(app)
        view = w.package_view
        assert view.scope == C1
        assert docs(view) == ["Headline", "Standfirst", "Byline", "Date",     # G.11
                              "Pull quotes", "Pitch"]                     # Z.8: Pitch
        assert store.text(p, C1, cr.DOC) == ""
        ss.set_status(p, "c1", ss.PUBLISHED)
        view.show_document(view.kind)
        assert docs(view) == ["Headline", "Standfirst", "Byline", "Date", "Pull quotes",
                              "Pitch", "Corrections"]                     # G.11: Headline; Z.8
        view.doc_pick.setCurrentIndex(view.doc_pick.findData(cr.DOC))
        _settle(app)
        assert view.editor.toPlainText() == cr.template("28 November 2026")
        assert view.draft_btn.text() == "＋ Add a correction"
        assert "The app never changes the text itself" in view.status.text()
        view.editor.setPlainText("1 Dec 2026\nWhat was wrong: six votes\nWhat it says now: five")
        view.flush()
        view.draft_btn.click()                                         # one more, at the end
        _settle(app)
        text = view.editor.toPlainText()
        assert text.startswith("1 Dec 2026\nWhat was wrong: six votes")
        assert text.endswith("\n\n" + cr.template("28 November 2026"))
        assert view.editor.textCursor().selectedText() == cr.PROMPTS[0]
        assert store.text(p, C1, cr.DOC) == text
        assert len(cr.for_part(p, "c1")) == 1
        # Another part, not published: no Corrections; back, and they are there.
        view.part_pick.setCurrentIndex(view.part_pick.findData("chapter:c2"))
        _settle(app)
        assert "Corrections" not in docs(view) and view.kind != cr.DOC
        # Once written, they stay offered even if the status goes back.
        ss.set_status(p, "c1", "")
        view.part_pick.setCurrentIndex(view.part_pick.findData(C1))
        _settle(app)
        assert "Corrections" in docs(view)
    finally:
        w.close()


def _settle(app):
    from src.ui import background
    for _ in range(6):
        background.wait_all(10000)
        app.processEvents()


def test_the_series_page_marks_a_corrected_part(tmp_path, app):
    from src.ui import series_columns
    p = _article(tmp_path)
    ss.set_status(p, "c1", ss.PUBLISHED)
    store.set_text(p, C1, cr.DOC, CORR)

    class SC:
        project = p
    cells = series_columns._part_cells(SC(), None, p.manuscript.chapters[0], {}, {})
    assert cells[0].text() == "Published · ✎ 2"
    assert "✎ 2 corrections (2 December 2026, 28 November 2026)" in cells[0].toolTip()
    cells = series_columns._part_cells(SC(), None, p.manuscript.chapters[1], {}, {})
    assert "✎" not in cells[0].text() and "✎" not in cells[0].toolTip()


# ── Private details ────────────────────────────────────────────────────

MARKS = ("MARK-HOW-555", "MARK-ABOUT", "MARK-ON-DATE", "MARK-REPLIED")


def _planted(tmp_path):
    p = _article(tmp_path)
    p.manuscript.chapters[0].content = ONE
    rr.set_requests(p, "ds", [{"on": MARKS[2], "how": MARKS[0], "about": MARKS[1],
                               "say_so": True},
                              {"on": "1 Dec 2026", "how": MARKS[0], "answer": "replied",
                               "replied_on": MARKS[3]}])
    store.set_text(p, C1, cr.DOC, CORR)
    return p


@pytest.mark.parametrize("fmt", ["md", "html", "docx"])
def test_how_a_person_was_reached_never_reaches_an_export(tmp_path, fmt):
    p = _planted(tmp_path)
    for k in ({}, {"chapter": None}):
        text, _ = _export(tmp_path, p, fmt, "private", **k)
        for m in MARKS:
            assert m not in text, m
        assert "did not reply" not in text                         # never put in for you
    from src.data import quote_ledger as ql
    assert not any(m in json.dumps(ql.sheet_rows(p)) for m in MARKS)


def test_how_a_person_was_reached_never_reaches_a_model(tmp_path):
    from src.ai import claims_report

    class Fake:
        prompts = []

        def generate_text(self, prompt, system="", **k):
            self.prompts.append(prompt + system)
            return "NONE"
    p = _planted(tmp_path)
    fake = Fake()
    ch = p.manuscript.chapters[0]
    pieces = claims_report.plain_pieces(p, ch.content)
    claims_report.ask_model(fake, [x[2] for x in pieces])
    assert fake.prompts and not any(m in s for s in fake.prompts for m in MARKS)


def test_no_model_or_export_code_reads_the_right_of_reply_store():
    for folder in ("src/ai", "src/export"):
        for f in (ROOT / folder).rglob("*.py"):
            text = f.read_text(encoding="utf-8")
            for name in ("right_of_reply", "asked_for_comment"):
                assert name not in text, (f, name)


# ── A project from before is unchanged ─────────────────────────────────

def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file()
            and "backup_" not in str(f) and "companion_state" not in str(f)
            and "critique" not in f.name}


class _Frozen(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 28, 9, 0, 0)


@pytest.mark.parametrize("kind,true", [("journalism", False), ("editorial_series", False),
                                       ("podcast", True), ("video_series", True),
                                       ("novel", False)])
def test_a_project_of_each_kind_that_never_used_it_is_unchanged(app, tmp_path, kind, true,
                                                                 monkeypatch):
    import src.models.project as model
    monkeypatch.setattr(model, "datetime", _Frozen)
    folder = tmp_path / "proj"
    folder.mkdir()
    p = _project(folder, kind, true=true)
    p.save_project(p.project_path)
    path = p.project_path

    def round_trip():
        q = WriterProject.load_project(path)
        g = _critique(app, q)
        try:
            _click(g, "analysis:claims-reply:x")
            rr.allegations(q)
        finally:
            g.close()
        w = _chars(app, q)                       # shown (get_data restamps characters)
        w.close()
        if ap.applies(q):
            _export(tmp_path, q, "md", "kind")
        q.save_project(path)
        pk.set_current(None)
    round_trip()
    before = _files(folder)
    round_trip()
    after = _files(folder)
    if after != before:
        import difflib
        for k in before:
            if before[k] != after.get(k):
                print("\n".join(difflib.unified_diff(before[k].decode().splitlines(),
                                                     after[k].decode().splitlines(), lineterm="")))
    assert after == before
    for name, data in before.items():
        assert b'"asked"' not in data and cr.DOC.encode() not in data, name


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    monkeypatch.setattr(model, "datetime", _Frozen)
    d, path = _v1_project_dir()
    try:
        def round_trip():
            q = WriterProject.load_project(str(path))
            g = _critique(app, q) if q.manuscript.chapters else None
            if g is not None:
                g.close()
            w = _chars(app, q)
            assert getattr(w.current_character_widget, "person_part", None) is None
            w.close()
            assert rr.allegations(q) == [] and cr.for_part(q, q.manuscript.chapters[0].id) == []
            q.save_project(str(path))
            pk.set_current(None)
            return q
        round_trip()
        first = path.read_bytes()
        chapters = {f: f.read_bytes() for f in d.rglob("*.md")}
        q = round_trip()
        assert path.read_bytes() == first
        assert {f: f.read_bytes() for f in d.rglob("*.md")} == chapters
        assert not pk.kind_path(q).exists() and not store.path_for(q).exists()
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_the_safety_check_counts_requests_and_corrections(tmp_path):
    import check_project_safety as cps
    p = _article(tmp_path)
    p.save_project(p.project_path)
    assert cps._reply_line(p) == ""
    rr.set_requests(p, "ds", [{"on": "1 Dec", "how": "email"}, {"on": "2 Dec"}])
    rr.set_requests(p, "ar", [{"on": "3 Dec"}])
    store.set_text(p, C1, cr.DOC, CORR)
    assert cps._reply_line(p) == ("right of reply: 3 requests for comment for 2 people; "
                                  "corrections: 2 in 1 part")
