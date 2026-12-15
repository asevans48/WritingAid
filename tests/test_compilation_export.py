"""F.14: export a compilation, or one novella on its own, and what the
title page calls it."""

import json
import os
import shutil
import sys
import zipfile
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace as NS

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.data import export_choices as ec
from src.data import readiness_state as rs
from src.export.manuscript_exporter import DOCUMENT_FORMATS, ManuscriptExporter
from src.models.project import Chapter, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))     # test_project_compat
NO_CONTACT = {}


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _no_contact(monkeypatch):
    """The title page's contact block comes from the app's settings: none here."""
    from src.data import writer_contact
    monkeypatch.setattr(writer_contact, "load", lambda: {})


def _project(tmp_path, novellas=True):
    p = WriterProject(name="Teller", manuscript=Manuscript(title="Teller County",
                                                           author="Ann Writer"))
    p.project_path = str(tmp_path / "teller.writerproj")
    p.manuscript.chapters = [
        Chapter(id="c1", number=1, title="", content="Rain *fell* & hard.\n\n***\n\nNext morning."),
        Chapter(id="c2", number=2, title="The Pier", content="She **ran**.\n\nIt was <cold>.")]
    if novellas:
        fall = p.create_subproject("The Fall")
        fall.manuscript.chapters = [
            Chapter(id="f1", number=1, title="", content=" ".join(["tide"] * 20_000)),
            Chapter(id="f2", number=2, title="Low Water", content="Gulls.")]
        bell = p.create_subproject("The Bell")
        bell.manuscript.chapters = [Chapter(id="b1", number=1, title="Harbour",
                                            content=" ".join(["bell"] * 5_000))]
    p._normalize_manuscript_roots()
    return p


def _texts(path):
    import docx
    return [x.text for x in docx.Document(str(path)).paragraphs]


def _styled(path):
    import docx
    return [(x.style.name, x.text) for x in docx.Document(str(path)).paragraphs]


def _readiness(p):
    path = rs.readiness_path(p)
    return path.read_bytes() if path.exists() else None


def _window(p, monkeypatch, out):
    from PyQt6.QtWidgets import QFileDialog, QWidget
    from src.ui import notify
    monkeypatch.setattr(QFileDialog, "getSaveFileName",
                        staticmethod(lambda *a, **k: (str(out), "")))
    monkeypatch.setattr(notify, "done", lambda *a, **k: None)
    win = QWidget()
    win.current_project = p
    win._collect_project_data = lambda: None
    return win


def _box(monkeypatch, set_up):
    """Answer the Export box: ``set_up(box)`` chooses, then Export…"""
    from src.ui import export_choice

    def fake_exec(box):
        set_up(box.choice_widget)
        box.accept()
        return box.result()
    monkeypatch.setattr(export_choice.ExportChoiceBox, "exec", fake_exec)


# ── A project from before F.14: exactly as before ──────────────────────

OLD_TXT = ("Teller County\nby Ann Writer\n\n\nChapter 1\n\nRain fell & hard.\n\n*\n\n"
           "Next morning.\n\n\nThe Pier\n\nShe ran.\n\nIt was <cold>.\n")
OLD_RTF = ("{\\rtf1\\ansi\\ansicpg1252\\deff0\n{\\fonttbl{\\f0\\froman Times New Roman;}}\n"
           "\\f0\\fs24\n\\qc\\b\\fs36 Teller County\\b0\\fs24\\par\n\\qc by Ann Writer\\par\n"
           "\\ql\\par\n\\b\\fs30 Chapter 1\\b0\\fs24\\par\nRain \\i fell\\i0  & hard.\\par\n"
           "***\\par\nNext morning.\\par\n\\par\n\\b\\fs30 The Pier\\b0\\fs24\\par\n"
           "She \\b ran\\b0 .\\par\nIt was <cold>.\\par\n\\par\n}")
OLD_ODT = ('<?xml version="1.0" encoding="UTF-8"?><office:document-content xmlns:office='
           '"urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:text="urn:oasis:names:tc:'
           'opendocument:xmlns:text:1.0" office:version="1.2"><office:body><office:text>'
           '<text:h text:outline-level="1">Teller County</text:h><text:p>by Ann Writer</text:p>'
           '<text:h text:outline-level="1">Chapter 1</text:h><text:p>Rain fell &amp; hard.'
           '</text:p><text:p>*</text:p><text:p>Next morning.</text:p><text:h text:outline-level'
           '="1">The Pier</text:h><text:p>She ran.</text:p><text:p>It was &lt;cold&gt;.</text:p>'
           '</office:text></office:body></office:document-content>')
OLD_PUBLISHER = ["Ann Writer", "Teller County", "A Novel by Ann Writer", "about 100 words", "",
                 "Chapter 1", "Rain fell & hard.", "#", "Next morning.", "Chapter 2", "The Pier",
                 "She ran.", "It was <cold>."]


@pytest.mark.parametrize("novellas", [False, True])
def test_the_default_export_is_as_before(app, tmp_path, monkeypatch, novellas):
    """The writer's text, RTF and ODT as the code before F.14 wrote them
    (compared byte for byte by hand for every format, Word and EPUB too; see
    the Outcome), and Publisher Ready's title page "A Novel by …"."""
    p = _project(tmp_path, novellas)
    e = ManuscriptExporter(p.manuscript)
    for key, _label, ext in DOCUMENT_FORMATS:
        assert e.export_document(str(tmp_path / f"d.{ext}"), key)
    assert (tmp_path / "d.txt").read_text() == OLD_TXT
    assert (tmp_path / "d.rtf").read_text() == OLD_RTF
    assert zipfile.ZipFile(tmp_path / "d.odt").read("content.xml").decode() == OLD_ODT
    assert e.export_publisher_ready(str(tmp_path / "p.docx"), kind=ec.call_for(p, None))
    assert _texts(tmp_path / "p.docx") == OLD_PUBLISHER
    assert _readiness(p) is None                       # nothing stored


@pytest.mark.parametrize("fmt", ["publisher", "kindle", "barnes_noble", "docx"])
def test_the_export_menu_writes_what_it_wrote_before(app, tmp_path, monkeypatch, fmt):
    """Without novellas no box opens; with novellas the box starts on the
    open manuscript and Export… writes the same bytes as today's call."""
    from src.ui import export_choice
    from src.ui.main_window import MainWindow
    for novellas in (False, True):
        p = _project(tmp_path, novellas)
        out = tmp_path / f"{fmt}_{novellas}.out"
        win = _window(p, monkeypatch, out)
        opened = []
        if novellas:
            _box(monkeypatch, lambda w: opened.append(w))
        else:
            monkeypatch.setattr(export_choice.ExportChoiceBox, "exec",
                                lambda box: pytest.fail("no box without novellas"))
        MainWindow._export_manuscript(win, fmt)
        assert bool(opened) is novellas
        before = tmp_path / f"{fmt}_{novellas}.before"
        e = ManuscriptExporter(p.manuscript)
        {"publisher": lambda: e.export_publisher_ready(str(before), kind="Novel", project=p),
         "kindle": lambda: e.export_for_kindle(str(before)),
         "barnes_noble": lambda: e.export_for_barnes_noble(str(before)),
         "docx": lambda: e.export_to_docx(str(before))}[fmt]()
        if fmt == "docx" or fmt == "publisher":
            for name in ("word/document.xml", "word/styles.xml"):
                assert zipfile.ZipFile(out).read(name) == zipfile.ZipFile(before).read(name)
        else:
            a, b = zipfile.ZipFile(out), zipfile.ZipFile(before)
            assert sorted(a.namelist()) == sorted(b.namelist())
            # ebooklib stamps dcterms:modified to the second, so two exports
            # either side of a second differ there only (flaked once, 29 Nov).
            import re as _re
            stamp = _re.compile(rb'<meta property="dcterms:modified">[^<]*</meta>')
            for name in a.namelist():
                assert stamp.sub(b"", a.read(name)) == stamp.sub(b"", b.read(name)), name
        assert _readiness(p) is None                   # the defaults store nothing


def test_an_old_project_round_trips_with_an_export(app, tmp_path, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 27, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        chapters = sorted(d.glob("chapters/*/*.md"))
        texts = {f: f.read_bytes() for f in chapters}
        p = WriterProject.load_project(str(path))
        p.save_project(str(path))
        first = path.read_bytes()
        p = WriterProject.load_project(str(path))
        from src.ui.main_window import MainWindow
        MainWindow._export_manuscript(_window(p, monkeypatch, tmp_path / "o.docx"), "publisher")
        assert (tmp_path / "o.docx").exists()
        p.save_project(str(path))
        assert path.read_bytes() == first
        assert {f: f.read_bytes() for f in chapters} == texts
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ── One novella on its own, with each word ────────────────────────────

@pytest.mark.parametrize("call", list(ec.CALLS) + ["Anthology"])
def test_one_novella_on_its_own_with_each_word(app, tmp_path, monkeypatch, call):
    from src.ui.main_window import MainWindow
    p = _project(tmp_path)
    fall = p.subprojects[0]
    before = [(c.title, c.content) for c in fall.manuscript.chapters]

    def choose(w):
        w.one_radio.setChecked(True)
        w.one_combo.setCurrentIndex(w.one_combo.findData(fall.id))
        w.call_combo.setCurrentText(call)
    _box(monkeypatch, choose)
    out = tmp_path / "fall.docx"
    MainWindow._export_manuscript(_window(p, monkeypatch, out), "publisher")
    texts = _texts(out)
    head = "An" if call == "Anthology" else "A"
    assert texts[1] == "The Fall" and texts[2] == f"{head} {call} by Ann Writer"
    assert texts[3] == "about 20,000 words"           # the novella's own count
    assert "Rain fell & hard." not in texts            # only the novella
    assert texts[5:7] == ["Chapter 1", " ".join(["tide"] * 20_000)]
    # Remembered for the novella only (a Novella call is today's default: not stored).
    assert ec.call_for(p, fall.id) == call and ec.call_for(p, None) == "Novel"
    entry = json.loads(_readiness(p))["manuscripts"].get(fall.id, {}) if _readiness(p) else {}
    assert entry.get("call") == (None if call == "Novella" else call)
    assert [(c.title, c.content) for c in fall.manuscript.chapters] == before
    assert p.manuscript is p.get_main_manuscript()      # the open manuscript is unchanged


def test_the_word_is_remembered_and_back_to_the_default_removes_it(app, tmp_path):
    p = _project(tmp_path)
    assert ec.set_call(p, None, "Short Story")
    data = json.loads(_readiness(p))
    assert data["manuscripts"]["main"] == {"call": "Short Story"}
    assert not ec.set_call(p, None, "Short Story")     # unchanged: not written again
    ec.set_call(p, None, "Novel")                       # today's default
    assert "call" not in json.loads(_readiness(p))["manuscripts"]["main"]
    assert ec.call_for(p, None) == "Novel"


def test_the_box_suggests_a_word_from_the_length(app, tmp_path):
    from src.ui.export_choice import ExportChoice
    p = _project(tmp_path)
    assert [ec.suggest(p, n) for n in (900, 9_000, 20_000, 60_000)] == [
        "Short Story", "Story", "Novella", "Novel"]
    w = ExportChoice(p)
    w.one_radio.setChecked(True)
    w.one_combo.setCurrentIndex(w.one_combo.findData(p.subprojects[1].id))   # 5,000 words
    assert "5,000 words" in w.hint.text() and "usually called a Short Story" in w.hint.text()
    w.call_combo.setCurrentText("Short Story")
    assert "usually" not in w.hint.text() and "“A Short Story by …”" in w.hint.text()


def test_cancel_exports_and_stores_nothing(app, tmp_path, monkeypatch):
    from src.ui import export_choice
    from src.ui.main_window import MainWindow
    p = _project(tmp_path)

    def cancel(box):
        box.choice_widget.all_radio.setChecked(True)
        box.reject()
        return 0
    monkeypatch.setattr(export_choice.ExportChoiceBox, "exec", cancel)
    out = tmp_path / "never.docx"
    MainWindow._export_manuscript(_window(p, monkeypatch, out), "publisher")
    assert not out.exists() and _readiness(p) is None


# ── The whole project as a compilation ─────────────────────────────────

def _compile(monkeypatch, p):
    """Bell first, then the main manuscript; The Fall left out."""
    def choose(w):
        w.all_radio.setChecked(True)
        order = w.order()
        w.list.setCurrentRow(order.index(p.subprojects[1].id))
        w._move(-1)
        w._move(-1)                                    # The Bell to the top
        for i in range(w.list.count()):
            if w.list.item(i).data(Qt.ItemDataRole.UserRole) == p.subprojects[0].id:
                w.list.item(i).setCheckState(Qt.CheckState.Unchecked)
        w.title_edit.setText("Harbour Stories")
    _box(monkeypatch, choose)


def test_a_compilation_in_a_changed_order_publisher_ready(app, tmp_path, monkeypatch):
    from src.ui.main_window import MainWindow
    p = _project(tmp_path)
    before = [(c.id, c.title, c.content) for _s, c in p.all_chapters()]
    _compile(monkeypatch, p)
    out = tmp_path / "all.docx"
    MainWindow._export_manuscript(_window(p, monkeypatch, out), "publisher")
    s = _styled(out)
    texts = [t for _st, t in s]
    assert texts[:4] == ["Ann Writer", "Harbour Stories", "A Collection by Ann Writer",
                         "about 5,000 words"]
    contents = texts.index("Contents")
    assert texts[contents + 1:contents + 3] == ["The Bell, about 5,000 words",
                                                "Teller County, about 100 words"]
    parts = [t for st, t in s if st == "Heading 1"]
    assert parts == ["The Bell", "Teller County"]       # the changed order, The Fall left out
    bell = texts.index("The Bell", contents + 3)
    assert texts[bell + 1:bell + 3] == ["A Novella", "about 5,000 words"]   # its title page
    main = texts.index("Teller County", bell)
    assert texts[main + 1:main + 3] == ["A Novel", "about 100 words"]
    chapters = [t for st, t in s if st == "Heading 2"]
    assert chapters == ["Chapter 1", "Harbour",                 # numbered within each part
                        "Chapter 1", "Chapter 2", "The Pier"]
    assert "tide" not in " ".join(texts)
    # The header names the compilation.
    import docx
    header = docx.Document(str(out)).sections[1].header.paragraphs[0].text
    assert header.startswith("Writer / Harbour Stories / ")
    # Remembered for next time; nothing in any chapter changed.
    saved = ec.compilation(p, [s for s, _m in p.iter_manuscripts()])
    assert saved["order"][0] == p.subprojects[1].id and p.subprojects[0].id not in saved["ticked"]
    assert saved["title"] == "Harbour Stories" and saved["call"] == "Collection"
    assert [(c.id, c.title, c.content) for _s, c in p.all_chapters()] == before


def test_a_compilation_as_an_epub_has_one_table_of_contents(app, tmp_path, monkeypatch):
    from ebooklib import epub
    from src.ui.main_window import MainWindow
    p = _project(tmp_path)
    _compile(monkeypatch, p)
    out = tmp_path / "all.epub"
    MainWindow._export_manuscript(_window(p, monkeypatch, out), "kindle")
    book = epub.read_epub(str(out))
    assert book.get_metadata("DC", "title")[0][0] == "Harbour Stories"
    toc = book.toc
    assert [sec.title for sec, _chs in toc] == ["The Bell", "Teller County"]
    assert [[c.title for c in chs] for _sec, chs in toc] == [["Harbour"],
                                                            ["Chapter 1", "The Pier"]]
    spine = [book.get_item_with_id(i).file_name for i, _l in book.spine if i != "nav"]
    assert spine == ["part_001.xhtml", "chapter_001.xhtml", "part_002.xhtml",
                     "chapter_002.xhtml", "chapter_003.xhtml"]
    part = book.get_item_with_href("part_001.xhtml").get_content().decode()
    assert "The Bell" in part and "A Novella" in part
    nav = zipfile.ZipFile(out).read("EPUB/nav.xhtml").decode()
    assert nav.count("<nav") >= 1 and "The Bell" in nav


@pytest.mark.parametrize("key,ext", [(k, e) for k, _l, e in DOCUMENT_FORMATS])
def test_a_compilation_in_every_document_format(app, tmp_path, monkeypatch, key, ext):
    """File ▸ Export Chapter / Book: the same choice inside its box."""
    from src.ui import export_document_dialog as edd
    from src.ui.main_window import MainWindow
    p = _project(tmp_path)

    def fake_exec(dlg):
        dlg._book_radio.setChecked(True)
        dlg._format.setCurrentIndex(next(i for i in range(dlg._format.count())
                                         if dlg._format.itemData(i)[0] == key))
        w = dlg.choice_widget
        w.all_radio.setChecked(True)
        w.list.setCurrentRow(w.order().index(p.subprojects[0].id))
        w._move(-1)                                    # The Fall before the main manuscript
        dlg.accept()
        return dlg.result()
    monkeypatch.setattr(edd.ExportDocumentDialog, "exec", fake_exec)
    out = tmp_path / f"all.{ext}"
    win = _window(p, monkeypatch, out)
    win.manuscript_editor = NS(get_current_chapter=lambda: p.manuscript.chapters[0])
    MainWindow._export_document(win)
    if ext == "docx":
        text = "\n".join(_texts(out))
    elif ext in ("odt", "ods"):
        text = zipfile.ZipFile(out).read("content.xml").decode()
    else:
        text = out.read_text()
    low = text.lower()
    start = low.index("a novella")                     # The Fall's part page, after the contents
    assert low.rindex("the fall", 0, start) > low.find("contents")
    order = [low.index(x, start) for x in ("low water", "teller county", "the pier",
                                           "the bell", "harbour")]
    assert order == sorted(order)
    assert "A Novella" in text and "A Novel" in text
    if ext != "ods":
        assert "A Collection by Ann Writer" in text and "Contents" in text


def test_a_document_export_of_the_open_manuscript_is_unchanged_with_novellas(
        app, tmp_path, monkeypatch):
    from src.ui import export_document_dialog as edd
    from src.ui.main_window import MainWindow
    p = _project(tmp_path)

    def fake_exec(dlg):
        assert dlg.choice_widget is not None and dlg.choice_widget.what() == "open"
        dlg._book_radio.setChecked(True)
        dlg._format.setCurrentIndex(next(i for i in range(dlg._format.count())
                                         if dlg._format.itemData(i)[0] == "txt"))
        dlg.accept()
        return dlg.result()
    monkeypatch.setattr(edd.ExportDocumentDialog, "exec", fake_exec)
    out = tmp_path / "open.txt"
    win = _window(p, monkeypatch, out)
    win.manuscript_editor = NS(get_current_chapter=lambda: p.manuscript.chapters[0])
    MainWindow._export_document(win)
    assert out.read_text() == OLD_TXT
    assert _readiness(p) is None
    assert edd.ExportDocumentDialog(True, project=_project(tmp_path, False)).choice_widget is None


def test_an_empty_choice_is_not_exported(app, tmp_path):
    from src.ui.export_choice import ExportChoiceBox
    p = _project(tmp_path)
    p.subprojects[1].manuscript.chapters = []
    box = ExportChoiceBox(p, "Kindle")
    w = box.choice_widget
    w.one_radio.setChecked(True)
    w.one_combo.setCurrentIndex(w.one_combo.findData(p.subprojects[1].id))
    box.accept()
    assert box.result() == 0 and "No chapters" in w.hint.text()


# ── The Publishing tab and other kinds ────────────────────────────────

def test_the_publishing_tab_sets_the_word(app, tmp_path):
    from src.ui.publishing_route import CallEdit, RouteForm
    p = _project(tmp_path)
    form = RouteForm()
    form.set_project(p)
    edits = form.findChildren(CallEdit)
    assert [e.text() for e in edits] == ["Novel", "Novella", "Novella"]
    assert _readiness(p) is None                       # showing it writes nothing
    edits[2].setText("Short Story")
    edits[2].editingFinished.emit()
    assert ec.call_for(p, p.subprojects[1].id) == "Short Story"
    assert ec.call_for(p, p.subprojects[0].id) == "Novella"
    # The rows the form holds now, read from its own grid. Not an app-wide
    # flush of deferred deletes and findChildren: that flush also deleted
    # widgets earlier tests on the worker had left, and the collector then
    # freed one of them a second time (5 Dec: a segmentation fault on this
    # line in three full runs, never alone; conftest's D.19 note).
    blocks = [form._grid.itemAt(i).widget() for i in range(form._grid.count())]
    notes = [lab.text() for b in blocks if b is not None for lab in b.findChildren(QLabel)
             if "5,000 words" in lab.text()]
    assert len(blocks) == 3
    assert notes and all("usually called" not in n for n in notes)


def test_a_podcast_offers_its_own_words(app, tmp_path):
    from src.models import project_kind as pk
    from src.ui.export_choice import ExportChoice
    p = _project(tmp_path)
    pk.set_kind(p, "podcast")
    assert ec.options(p) == ["Season", "Show", "Collection"]
    assert ec.suggest(p, 20_000) == ""
    w = ExportChoice(p)
    assert w.open_radio.text() == "The open season"
    w.all_radio.setChecked(True)
    assert w.call() == "Show"
    assert ec.call_for(p, None) == "Novel"             # the title page as F.1 left it
    comp = w.choice().manuscript
    # J.2 (11 Dec): a podcast's subprojects are called by their kind, not "Novella"
    assert [part.call for part in comp.parts] == ["Novel", "Podcast", "Podcast"]
    pk.set_kind(p, "novel")
    assert ec.options(p) == list(ec.CALLS)
