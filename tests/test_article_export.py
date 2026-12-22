"""F.12: the Article export (one part, a whole series, a compilation) in
Markdown, HTML and Word, in Publisher Ready's place for an Editorial series
and Journalism; the Article package (standfirst, byline, date, pull
quotes) in the Publishing tab. No model is run: the standfirst's model
draft is tried only with a fake."""

import json
import os
import shutil
import sys
import threading
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))

from src.ai import article_package as ap
from src.ai import media_package as mp
from src.data import article_sources, safe_store
from src.data import source_links as sl
from src.data import sources_store
from src.data import submission_store as store
from src.export import article_export as ae
from src.export import compilation
from src.models import project_kind as pk
from src.models.project import Chapter, Manuscript, Subproject, WriterProject

TEXT = ("# Who owns the river\n\n"
        "The council quietly sold the rights in 2019, the records show.\n\n"
        "## The deal\n\n"
        "Maria said: “We were never told.” See [the audit](https://example.org/audit.pdf) "
        "and https://example.org/minutes.\n\n"
        "> The minutes say only that the item was taken as read.\n\n"
        "- The first sale was in March.\n"
        "- The second was in June.\n\n"
        "***\n\n"
        "Nobody on the council would say who *bought* them.")
PRIVATE = ("555 0134", "met her at the café", "Jo Secret", "who she fears")


@pytest.fixture(autouse=True)
def _no_real_settings(monkeypatch):
    import src.data.writer_contact as wc
    from src.ui import notify
    monkeypatch.setattr(notify, "_notify", lambda parent, title, text, kind, path: None)
    monkeypatch.setattr(wc, "load", lambda config=None: {"name": "Ann Writer", "phone": "",
                                                         "email": "", "address": ""})
    safe_store._reset_for_tests()
    yield
    pk.set_current(None)


@pytest.fixture
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="journalism"):
    path = tmp_path / "Water Rights.writerproj"
    p = WriterProject(name="Water Rights", manuscript=Manuscript(title="Water Rights"))
    p.project_path = str(path)
    pk.set_kind(p, kind)
    c1 = Chapter(id="c1", number=1, title="Who owns the river", content=TEXT,
                 folder_root=p.manuscript.folder_root)
    c1.planning.description = "How the valley's water rights were sold without a vote"
    c2 = Chapter(id="c2", number=2, title="The buyer",
                 content="## Who\n\nThe buyer was a company with no staff.",
                 folder_root=p.manuscript.folder_root)
    p.manuscript.chapters = [c1, c2]
    maria = sources_store.add(p, "Maria Ortiz", about="Clerk to the council",
                              date="12 Nov 2026", reach=PRIVATE[0], notes=PRIVATE[1])
    secret = sources_store.add(p, PRIVATE[2], about="A council employee", on_record=False,
                               reach="ring after six", notes=PRIVATE[3])
    audit = sources_store.add(p, "Council audit", kind="link",
                              reach="https://example.org/audit-2019.pdf")
    sl.make(c1, maria, "We were never told.", 5)
    sl.make(c1, audit, "quietly sold the rights", 3)
    sl.make(c2, secret, "a company with no staff", 3)
    sources_store.add(p, "Unused source")                     # not in the text: not listed
    return path, p


def _write(tmp_path, p, fmt, **k):
    out = tmp_path / f"article.{fmt}"
    k.setdefault("chapter", p.manuscript.chapters[0])
    assert ae.export(p, p.manuscript, str(out), fmt,
                     sources=article_sources.public_sources(p), **k)
    if fmt == "docx":
        from docx import Document
        doc = Document(str(out))
        return doc, "\n".join(par.text for par in doc.paragraphs)
    return None, out.read_text(encoding="utf-8")


# ── One part in each format ──────────────────────────────────────────────

def test_one_part_in_markdown(tmp_path):
    _, p = _project(tmp_path)
    _, md = _write(tmp_path, p, "md")
    lines = md.splitlines()
    assert lines[0] == "# Who owns the river"                     # the headline, once
    assert md.count("Who owns the river") == 1
    assert "*How the valley's water rights were sold without a vote.*" in md   # standfirst
    assert f"By Ann Writer · {ap.today()}" in md                  # byline and date
    assert "## The deal" in md                                    # subheads under it
    assert "[the audit](https://example.org/audit.pdf)" in md     # the writer's link
    assert "https://example.org/minutes" in md
    assert "[quietly sold the rights](https://example.org/audit-2019.pdf)" in md  # a source's
    assert "> The minutes say only that the item was taken as read." in md
    assert "“We were never told.”" in md
    assert "- The first sale was in March.\n- The second was in June." in md
    assert "* * *" in md and "*bought*" in md
    assert md.rstrip().endswith("## Sources\n\n1. Council audit (link): "
                                "https://example.org/audit-2019.pdf\n2. Maria Ortiz (person), "
                                "Clerk to the council, 12 Nov 2026")       # in order of use
    assert "Unused source" not in md and "The buyer" not in md


def test_one_part_in_html(tmp_path):
    _, p = _project(tmp_path)
    _, h = _write(tmp_path, p, "html")
    assert h.startswith("<!DOCTYPE html>") and '<meta charset="utf-8">' in h
    assert "<h1>Who owns the river</h1>" in h and "<h2>The deal</h2>" in h
    assert '<p class="standfirst">How the valley' in h
    assert f'<p class="byline">By Ann Writer · {ap.today()}</p>' in h
    assert '<a href="https://example.org/audit.pdf">the audit</a>' in h
    assert '<a href="https://example.org/minutes">https://example.org/minutes</a>' in h
    assert '<a href="https://example.org/audit-2019.pdf">quietly sold the rights</a>' in h
    assert "<blockquote><p>The minutes say only" in h
    assert "<ul>\n<li>The first sale was in March.</li>" in h and "<hr>" in h
    assert "<em>bought</em>" in h and "*" not in h.split("<article>")[1]
    assert '<ol class="sources">' in h and "Maria Ortiz (person)" in h


def test_one_part_in_word(tmp_path):
    _, p = _project(tmp_path)
    doc, text = _write(tmp_path, p, "docx")
    paras = doc.paragraphs
    assert paras[0].text == "Who owns the river" and paras[0].style.name == "Heading 1"
    assert paras[1].style.name == "Subtitle" and paras[1].text.startswith("How the valley")
    assert paras[2].text == f"By Ann Writer · {ap.today()}"
    styles = {par.text: par.style.name for par in paras}
    assert styles["The deal"] == "Heading 2"
    assert styles["The minutes say only that the item was taken as read."] == "Quote"
    assert styles["The first sale was in March."] == "List Bullet"
    assert "See the audit and https://example.org/minutes." in text
    links = [r.target_ref for r in doc.part.rels.values() if "hyperlink" in r.reltype]
    assert "https://example.org/audit.pdf" in links and \
        "https://example.org/audit-2019.pdf" in links
    # No manuscript formatting: no title page, no double spacing, no page break.
    assert not any(par.paragraph_format.line_spacing == 2 for par in paras)
    xml = doc.element.xml
    assert 'w:type="page"' not in xml and "*" not in text.replace("* * *", "")
    assert not doc.sections[0].header.paragraphs[0].text


# ── Privacy (F.7, F.8, F.9) ──────────────────────────────────────────────

@pytest.mark.parametrize("fmt", ["md", "html", "docx"])
def test_private_details_never_reach_the_article(tmp_path, fmt):
    _, p = _project(tmp_path)
    # A true story's notes (F.9) in kind.json: never read by the export.
    kp = pk.kind_path(p)
    data = json.loads(kp.read_text()) if kp.exists() else {"format_version": 1}
    data["people_timeline"] = {"people": {"x": {"role": "who she fears"}}}
    kp.write_text(json.dumps(data), encoding="utf-8")
    _, text = _write(tmp_path, p, fmt, chapter=None)              # the whole series
    for secret in PRIVATE + ("ring after six",):
        assert secret not in text, secret
    assert "Unnamed source (person), A council employee" in text    # off the record
    assert set().union(*(set(v) for v in article_sources.public_sources(p).values())) <= \
        {"name", "type", "about", "date", "address", "line"}


def test_the_export_code_never_reads_the_sources_list_itself():
    src = Path(ae.__file__).read_text(encoding="utf-8") + Path(ap.__file__).read_text(
        encoding="utf-8")
    assert "sources_store" not in src and "claims_report" not in src
    assert "kind_path" not in src and "people_timeline" not in src


# ── A whole series, a compilation ────────────────────────────────────────

@pytest.mark.parametrize("fmt", ["md", "html", "docx"])
def test_a_whole_series_in_each_format(tmp_path, fmt):
    _, p = _project(tmp_path, "editorial_series")
    store.set_text(p, store.chapter_scope("c2"), ap.STANDFIRST, "Who bought the water.")
    store.set_text(p, "main", ap.STANDFIRST, "A series on the valley's water.")
    _, text = _write(tmp_path, p, fmt, chapter=None)
    for want in ("Water Rights", "A series on the valley's water.", "Who owns the river",
                 "The deal", "The buyer", "Who bought the water.", "Who",
                 "The buyer was a company with no staff.", "Sources",
                 f"By Ann Writer · {ap.today()}"):
        assert want in text, want
    assert text.count(f"By Ann Writer · {ap.today()}") == 1        # once, at the top
    if fmt == "md":
        assert text.startswith("# Water Rights") and "\n## Who owns the river" in text
        assert "\n### The deal" in text and "\n### Who" in text
    if fmt == "html":
        assert "<h1>Water Rights</h1>" in text and "<h2>The buyer</h2>" in text


def test_a_compilation_has_each_series(tmp_path):
    _, p = _project(tmp_path)
    sub = Subproject(id="s2", name="Second series", manuscript=Manuscript(title="Second series"))
    sub.manuscript.chapters = [Chapter(id="s2c1", number=1, title="Return",
                                       content="Back at the river.")]
    p.subprojects.append(sub)
    comp = compilation.build(p, ["s2", None], "Everything", "Collection", {})
    out = tmp_path / "all.md"
    assert ae.export(p, comp, str(out), "md", sources=article_sources.public_sources(p))
    md = out.read_text(encoding="utf-8")
    assert md.startswith("# Everything")
    assert md.index("## Second series") < md.index("### Return") < md.index("## Water Rights") \
        < md.index("### Who owns the river") < md.index("#### The deal")
    assert md.count("By Ann Writer") == 1                          # a novella's falls back


def test_an_empty_choice_writes_nothing(tmp_path):
    _, p = _project(tmp_path)
    out = tmp_path / "none.md"
    assert not ae.export(p, Manuscript(title="Empty"), str(out), "md")
    assert not out.exists()
    assert not ae.export(p, p.manuscript, str(out), "pdf", chapter=p.manuscript.chapters[0])


# ── The Article package's documents ──────────────────────────────────────

def test_pull_quotes_go_after_their_paragraph_and_prompts_are_left_out(tmp_path):
    _, p = _project(tmp_path)
    scope = store.chapter_scope("c1")
    store.set_text(p, scope, ap.PULL, "“Nobody on the council would say who bought them.”\n"
                                      "We were never told.\nA line the text doesn't hold")
    store.set_text(p, scope, ap.STANDFIRST, "[A sentence or two under the headline]")
    _, md = _write(tmp_path, p, "md")
    assert "> **We were never told.**" in md
    assert md.index("Maria said:") < md.index("> **We were never told.**") < \
        md.index("> The minutes")
    assert md.index("who *bought* them.") < md.index("> **Nobody on the council")
    assert "> **A line the text doesn't hold**" in md               # placed between paragraphs
    assert "[A sentence" not in md and "*How the valley" not in md  # the writer's own, a prompt
    assert p.manuscript.chapters[0].content == TEXT                 # the text unchanged
    _, h = _write(tmp_path, p, "html")
    assert '<aside class="pull-quote"><p>We were never told.</p></aside>' in h
    doc, _t = _write(tmp_path, p, "docx")
    assert any(par.style.name == "Intense Quote" and par.text == "We were never told."
               for par in doc.paragraphs)


def test_every_document_is_filled_in_and_reading_writes_nothing(tmp_path):
    _, p = _project(tmp_path)
    assert mp.docs(p) == ap.DOCS and mp.name(p) == "Article package"
    for scope in ("chapter:c1", "main"):
        for doc in mp.docs(p):
            assert mp.template(doc, p, scope).strip(), doc
            assert "Headline:" in mp.notes(doc, p, scope)
    assert mp.template(ap.BYLINE, p, "chapter:c1") == "By Ann Writer"
    assert mp.template(ap.DATE, p, "chapter:c1") == ap.today()
    assert mp.template(ap.STANDFIRST, p, "chapter:c2").startswith("[")   # no summary: a prompt
    assert [mp.drafts_with_model(d) for d in ap.DOCS] == [True, False, False, False]
    _write(tmp_path, p, "md")
    assert not store.path_for(p).exists()                            # nothing stored by an export


def test_the_byline_follows_the_pen_name_and_the_date_the_day_until_changed(tmp_path):
    _, p = _project(tmp_path)
    scope = store.chapter_scope("c1")
    store.put_draft(p, scope, ap.DATE, "1 January 2020", "template")       # filled in long ago
    store.put_draft(p, scope, ap.BYLINE, "By Old Name", "template")
    assert ap.value(p, scope, ap.DATE) == ap.today()
    assert ap.value(p, scope, ap.BYLINE) == "By Ann Writer"
    store.set_text(p, scope, ap.DATE, "Sunday 30 November 2026")            # the writer's own
    store.set_text(p, scope, ap.BYLINE, "By Ann Writer and Bo Lee")
    assert ap.value(p, scope, ap.DATE) == "Sunday 30 November 2026"
    assert ap.value(p, scope, ap.BYLINE) == "By Ann Writer and Bo Lee"
    store.set_text(p, scope, ap.BYLINE, "By [Your name]")
    assert ap.value(p, scope, ap.BYLINE) == ""


class _Fake:
    model = "fake-model"

    def __init__(self, reply):
        self.reply, self.prompts = reply, []

    def generate_text(self, prompt, system=None, max_tokens=0, temperature=0.0):
        self.prompts.append((prompt, system))
        return self.reply


def test_the_standfirst_with_a_fake_model(tmp_path):
    _, p = _project(tmp_path)
    llm = _Fake("How a council sold a valley's water without a vote, and who gained from it.")
    out = mp.draft(llm, ap.STANDFIRST, p, "chapter:c1")
    assert out["text"].startswith("How a council sold") and out["model"] == "fake-model"
    prompt, system = llm.prompts[0]
    assert "Who owns the river" in prompt and "never invent" in system
    for secret in PRIVATE:
        assert secret not in prompt
    for doc in (ap.BYLINE, ap.DATE, ap.PULL):
        with pytest.raises(RuntimeError):
            mp.draft(llm, doc, p, "chapter:c1")
    with pytest.raises(RuntimeError):
        mp.draft(_Fake("Too short."), ap.STANDFIRST, p, "chapter:c1")
    assert len(llm.prompts) == 1


def _settle(app):
    from src.ui import background
    for _ in range(6):
        background.wait_all(10000)
        app.processEvents()


def test_the_publishing_tab_shows_the_article_package(tmp_path, app, monkeypatch):
    from src.ui import submission_package_view as spv
    from src.ui.agent_manager_widget import AgentManagerWidget
    monkeypatch.setattr(spv, "ai_available", lambda: False)
    _, p = _project(tmp_path, "editorial_series")
    w = AgentManagerWidget()
    w.load_data(p.agent_contacts)
    w.set_project(p)
    w.resize(1024, 600)
    w.show()
    try:
        assert w.agent_list.item(0).text() == "📦 Article package"
        w.agent_list.setCurrentRow(0)
        _settle(app)
        view = w.package_view
        assert view.title_label.text() == "Article package"
        assert [view.doc_pick.itemText(i) for i in range(view.doc_pick.count())] == \
            ["Headline", "Standfirst", "Byline", "Date", "Pull quotes",
             "Pitch"]                                                       # G.11, Z.8
        assert view.scope == "chapter:c1" and view.part_pick.isVisibleTo(w)
        view.doc_pick.setCurrentIndex(view.doc_pick.findData(ap.STANDFIRST))   # G.11
        _settle(app)
        assert view.editor.toPlainText().startswith("How the valley")
        assert view.draft_btn.text() == "✍ Fill in from the text"
        assert "Headline: “Who owns the river”" in view.status.text()
        view.doc_pick.setCurrentIndex(view.doc_pick.findData(ap.BYLINE))
        _settle(app)
        assert view.editor.toPlainText() == "By Ann Writer"
        view.editor.setPlainText("By Ann Writer, Valley correspondent")
        view.flush()
        assert ap.value(p, "chapter:c1", ap.BYLINE) == "By Ann Writer, Valley correspondent"
        view.hide()
        view.show()
        _settle(app)
        assert view.editor.toPlainText() == "By Ann Writer, Valley correspondent"  # never refilled
        assert "has changed since" not in view.status.text()
    finally:
        w.close()


# ── The Export menu ──────────────────────────────────────────────────────

def _menu():
    from PyQt6.QtGui import QAction
    from PyQt6.QtWidgets import QMenu
    menu = QMenu()
    act = QAction("Export &Publisher Ready", menu)
    menu.addAction(act)
    return menu, act


@pytest.mark.parametrize("kind", ["editorial_series", "journalism"])
def test_the_article_takes_publisher_readys_place(tmp_path, app, kind):
    from src.ui import script_export_ui as seu
    _, p = _project(tmp_path, kind)
    menu, act = _menu()
    seu.relabel(act, p)
    assert act.text() == "Export &Article" and len(menu.actions()) == 1
    assert seu.takes(p, "publisher") and not seu.takes(p, "kindle")
    pk.set_kind(p, "novel")
    seu.relabel(act, p)
    assert act.text() == "Export &Publisher Ready" and not seu.takes(p, "publisher")


class _Main:
    def __init__(self, project, chapter_id=""):
        self.current_project = project
        self._cid = chapter_id

    def _collect_project_data(self):
        pass

    def _current_chapter_id(self):
        return self._cid


def test_the_box_offers_the_open_part_first(tmp_path, app):
    from src.ui import article_export_ui as aeu
    from src.ui.export_choice import PART, ExportChoiceBox
    _, p = _project(tmp_path)
    box = ExportChoiceBox(p, "Article", show_call=False,
                          part=aeu.open_chapter(_Main(p, "c2"), p))
    w = box.choice_widget
    try:
        assert w.what() == PART and w.part_radio.isChecked()
        assert not w.one_radio.isVisibleTo(box) and not w.all_radio.isVisibleTo(box)
        assert not w.call_combo.isVisibleTo(box)
        c = w.choice()
        assert c.chapter.id == "c2" and c.title == "The buyer"
        w.open_radio.setChecked(True)
        assert w.choice().chapter is None and w.choice().manuscript is p.manuscript
    finally:
        box.close()
    box = ExportChoiceBox(p, "Article", show_call=False, part=None)    # no part open
    try:
        assert not box.choice_widget.part_radio.isEnabled()
        assert box.choice_widget.what() == "open"
    finally:
        box.close()
    # With a second series: another one, or a compilation, as F.14 offers.
    p.subprojects.append(Subproject(id="s2", name="Two", manuscript=Manuscript(title="Two")))
    box = ExportChoiceBox(p, "Article", show_call=False, part=p.manuscript.chapters[0])
    try:
        w = box.choice_widget
        assert w.one_radio.isVisibleTo(box) and w.all_radio.isVisibleTo(box)
        w.all_radio.setChecked(True)
        assert not w.call_combo.isVisibleTo(box)
    finally:
        box.close()


def test_the_main_windows_publisher_ready_writes_the_article(tmp_path, app, monkeypatch):
    from PyQt6.QtWidgets import QFileDialog, QWidget
    from src.ui import article_export_ui as aeu
    from src.ui import notify
    from src.ui.export_choice import Choice
    from src.ui.main_window import MainWindow
    out = tmp_path / "Who owns the river.html"
    monkeypatch.setattr(QFileDialog, "getSaveFileName",
                        staticmethod(lambda *a, **k: (str(out), "Web page (*.html)")))
    monkeypatch.setattr(notify, "done", lambda *a, **k: None)
    _, p = _project(tmp_path)
    monkeypatch.setattr(aeu, "choose", lambda mw, project: Choice(
        project.manuscript, "", "Who owns the river", None, chapter=project.manuscript.chapters[0]))
    win = QWidget()
    win.current_project = p
    win._collect_project_data = lambda: None
    MainWindow._export_manuscript(win, "publisher")
    h = out.read_text(encoding="utf-8")
    assert "<h1>Who owns the river</h1>" in h and PRIVATE[0] not in h
    # A Novel: Publisher Ready, as before.
    called = []
    from src.export.manuscript_exporter import ManuscriptExporter
    monkeypatch.setattr(ManuscriptExporter, "export_publisher_ready",
                        lambda self, path, **k: called.append(k.get("kind")) or True)
    monkeypatch.setattr(ManuscriptExporter, "get_manuscript_statistics",
                        lambda self: {"total_chapters": 2, "total_words": 1, "estimated_pages": 1})
    pk.set_kind(p, "novel")
    MainWindow._export_manuscript(win, "publisher")
    assert called == ["Novel"]


def test_a_file_named_by_the_extension_is_never_replaced_without_asking(tmp_path, app,
                                                                       monkeypatch):
    from PyQt6.QtWidgets import QFileDialog, QMessageBox
    from src.ui import article_export_ui as aeu
    from src.ui.export_choice import Choice
    _, p = _project(tmp_path)
    existing = tmp_path / "Mine.md"
    existing.write_text("my own file", encoding="utf-8")
    monkeypatch.setattr(QFileDialog, "getSaveFileName",
                        staticmethod(lambda *a, **k: (str(tmp_path / "Mine"), "Markdown (*.md)")))
    asked = []
    monkeypatch.setattr(QMessageBox, "question",
                        staticmethod(lambda *a, **k: asked.append(a[2]) or
                                     QMessageBox.StandardButton.Cancel))
    choice = Choice(p.manuscript, "", "x", None, chapter=p.manuscript.chapters[0])
    assert not aeu.export(_Main(p), choice=choice)
    assert asked and existing.read_text(encoding="utf-8") == "my own file"


# ── Rule 11: a Novel from before ─────────────────────────────────────────

def test_a_novel_from_before_exports_and_saves_as_before(app, monkeypatch, tmp_path):
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    from src.ui.export_choice import ExportChoice

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        p = WriterProject.load_project(str(path))
        p.save_project(str(path))
        first = path.read_bytes()
        p = WriterProject.load_project(str(path))
        assert mp.docs(p) == () and mp.name(p) == "Submission package"
        menu, act = _menu()
        from src.ui import script_export_ui as seu
        seu.relabel(act, p)
        assert act.text() == "Export &Publisher Ready" and not seu.takes(p, "publisher")
        p.subprojects.append(Subproject(id="s2", name="Two", manuscript=Manuscript(title="Two")))
        w = ExportChoice(p)                                     # F.14's box: no part offered
        assert w.part_radio is None and w.what() == "open"
        assert not w.call_combo.isHidden()                      # Call it, as before
        p.subprojects.clear()
        p.save_project(str(path))
        assert path.read_bytes() == first
        assert not store.path_for(p).exists()
    finally:
        shutil.rmtree(d, ignore_errors=True)
