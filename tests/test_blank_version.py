"""LF.8c: "New blank version" is blank, and the words that were there are in
the version before it, in memory and on disk (rule 15). Invented text, in
``tmp_path``; the page and both ways in are the app's own."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PyQt6.QtWidgets import QInputDialog, QMessageBox  # noqa: E402

from src.data import safe_store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import Chapter, WriterProject  # noqa: E402
from src.ui.revision_dialog import RevisionDialog  # noqa: E402
from test_left_off_feedback import (  # noqa: E402,F401
    TEXT, _done, _editor, _project, _settle, app, fresh_session, no_languagetool)

#: Typed and not saved: marks, two spaces, a tab, a blank line, accents, a dash and an end of spaces.
TYPED = "*Voss*  said:\t“Not **yet**” — née Ødegård 🙂\n\n# The pier\n    indented, and an end  "
WAYS = ("menu", "window")


@pytest.fixture
def said(monkeypatch):
    out = []
    monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("My note", True)))
    for name in ("information", "warning", "critical"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(lambda *a, **k: out.append(a[2])))
    monkeypatch.setattr(QMessageBox, "question",
                        staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
    return out


@pytest.fixture
def opened(app, tmp_path, said):  # noqa: F811
    windows = []

    def make(kind="novel", saved=True, project=None):
        p = project or _project(tmp_path)
        p.project_kind = kind
        if not saved:
            p.project_path = None
        pk.set_current(p)
        windows.append(_editor(app, p, session=False))
        return SimpleNamespace(me=windows[-1], ce=windows[-1].current_chapter_editor, p=p,
                               ch=p.manuscript.chapters[0], dir=tmp_path)
    yield make
    for w in windows:
        _done(app, w)
    pk.set_current(None)


def _type(ce, words):
    c = ce.editor.textCursor()
    c.movePosition(c.MoveOperation.End)
    c.insertText(words)


def _window(monkeypatch, o, press):
    """The Earlier versions window, opened as the writer opens it."""
    monkeypatch.setattr(RevisionDialog, "exec", lambda self: press(self))
    o.me._view_revisions_from_context()


def _new_blank(way, monkeypatch, o):
    if way == "menu":
        o.me._new_revision_from_context()
    else:
        _window(monkeypatch, o, lambda dlg: dlg._create_blank_revision())


def _go_back(monkeypatch, o, number):
    def press(dlg):
        for row in range(dlg.revision_list.count()):
            if dlg.revision_list.item(row).data(256) == number:
                dlg.revision_list.setCurrentRow(row)
        dlg._restore_selected()
    _window(monkeypatch, o, press)


def _file(o, rev):
    return (o.dir / rev.file_path).read_text(encoding="utf-8")


def _rev(ch, number):
    found = [r for r in ch.revisions if r.revision_number == number]
    assert len(found) == 1, [r.revision_number for r in ch.revisions]
    return found[0]


# ── The words that were there, first ───────────────────────────────────

@pytest.mark.parametrize("way", WAYS)
def test_the_version_before_holds_the_words_on_disk_typed_ones_included(way, opened, monkeypatch):
    o = opened()
    before = o.ch.active_revision_number
    _type(o.ce, TYPED)
    words = o.ce.editor.toPlainText()
    assert words == TEXT + TYPED and _file(o, _rev(o.ch, before)) == TEXT      # not saved yet
    _new_blank(way, monkeypatch, o)
    kept = _rev(o.ch, before)
    assert kept.content == words and _file(o, kept) == words
    # …and still, once the project is saved and opened again.
    o.me.current_chapter_editor.save_to_model()
    o.p.save_project(o.p.project_path)
    again = WriterProject.load_project(o.p.project_path).manuscript.chapters[0]
    assert again.load_revision_content(o.dir, before) == words


@pytest.mark.parametrize("way", WAYS)
def test_a_blank_version_has_no_words(way, opened, monkeypatch, app):  # noqa: F811
    o = opened()
    before = o.ch.active_revision_number
    _type(o.ce, TYPED)
    _new_blank(way, monkeypatch, o)
    _settle(app)
    blank = _rev(o.ch, o.ch.active_revision_number)
    assert blank.revision_number > before and blank.notes == "My note"
    assert (blank.content, blank.html_content, blank.word_count) == ("", "", 0)
    assert (o.dir / blank.file_path).read_bytes() == b""
    assert (o.ch.content, o.ch.html_content, o.ch.word_count) == ("", "", 0)
    assert o.ce.editor.toPlainText() == ""
    # Saved, and opened again: still blank, and the words typed next are its own.
    o.ce.save_to_model()
    o.p.save_project(o.p.project_path)
    assert (o.dir / blank.file_path).read_bytes() == b""
    assert WriterProject.load_project(o.p.project_path).manuscript.chapters[0].content == ""
    _type(o.ce, "A new start.")
    o.ce.save_to_model()
    o.p.save_project(o.p.project_path)
    assert _file(o, blank) == "A new start." and _file(o, _rev(o.ch, before)) == TEXT + TYPED


@pytest.mark.parametrize("way", WAYS)
def test_going_back_gives_the_words_back(way, opened, monkeypatch):
    o = opened()
    before = o.ch.active_revision_number
    _type(o.ce, TYPED)
    words = o.ce.editor.toPlainText()
    _new_blank(way, monkeypatch, o)
    _type(o.ce, "Another way in.")
    _go_back(monkeypatch, o, before)
    assert o.ch.active_revision_number == before
    assert o.ce.editor.toPlainText() == words == o.ch.content
    o.ce.save_to_model()
    o.p.save_project(o.p.project_path)
    assert _file(o, _rev(o.ch, before)) == words
    assert "Another way in." in [r.content for r in o.ch.revisions]


def test_going_back_gives_what_was_typed_after_the_version_was_made(opened, monkeypatch, said):
    """A version keeps a formatted copy too; one older than the words is not used."""
    o = opened()
    o.ce._save_revision()                                   # the page, with its formatted copy
    number = o.ch.active_revision_number
    _type(o.ce, " Later words.")
    o.ce.save_to_model()
    o.p.save_project(o.p.project_path)
    o.me._new_revision_from_context()
    _go_back(monkeypatch, o, number)
    _type(o.ce, " And later.")
    o.ce.save_to_model()
    o.p.save_project(o.p.project_path)
    _go_back(monkeypatch, o, next(r.revision_number for r in o.ch.revisions if not r.content))
    assert o.ce.editor.toPlainText() == ""
    _go_back(monkeypatch, o, number)
    assert o.ce.editor.toPlainText() == TEXT + " Later words. And later."


@pytest.mark.parametrize("way", WAYS)
def test_a_part_that_is_not_open(way, opened, monkeypatch):
    o = opened()
    other = o.p.manuscript.chapters[1]
    o.me.chapter_list.blockSignals(True)
    o.me.chapter_list.setCurrentRow(1)                      # chosen for its menu, not opened
    o.me.chapter_list.blockSignals(False)
    other.content = TEXT + "In memory only."
    _new_blank(way, monkeypatch, o)
    assert o.ce.editor.toPlainText() == TEXT == o.ch.content                # the open one is let be
    assert other.content == "" and _file(o, _rev(other, 1)) == TEXT + "In memory only."
    o.me.open_chapter("m1")
    o.me.chapter_list.setCurrentRow(0)
    o.me.open_chapter("m2")
    assert o.me.current_chapter_editor.chapter is other
    assert o.me.current_chapter_editor.editor.toPlainText() == ""


def test_it_stays_blank_when_the_writer_leaves_it_and_comes_back(opened):
    """The list keeps a copy of each part's words, for a part found empty."""
    o = opened()
    o.me._new_revision_from_context()
    o.me.memory_manager.cache.put("m1", TEXT)
    o.me.open_chapter("m2")
    o.me.memory_manager.cache.put("m1", TEXT)
    o.me.open_chapter("m1")
    assert o.me.current_chapter_editor.editor.toPlainText() == "" and o.ch.content == ""


# ── When something is in the way ───────────────────────────────────────

@pytest.mark.parametrize("way", WAYS)
@pytest.mark.parametrize("nth", (1, 2))
def test_a_disk_that_cannot_be_written_changes_nothing(way, nth, opened, monkeypatch, said):
    """The first write is the words that were there, the second the blank file."""
    o = opened()
    _type(o.ce, TYPED)
    words, before, real, calls = o.ce.editor.toPlainText(), o.ch.active_revision_number, \
        safe_store.write_text, []

    def full(path, *a, **k):
        if Path(path).name.startswith("revision_"):
            calls.append(path)
        if len(calls) == nth:
            raise OSError("the disk is full")
        return real(path, *a, **k)
    monkeypatch.setattr(safe_store, "write_text", full)
    _new_blank(way, monkeypatch, o)
    monkeypatch.setattr(safe_store, "write_text", real)
    assert len(calls) == nth and any("Nothing was changed" in s for s in said)
    assert o.ce.editor.toPlainText() == words == o.ch.content
    assert o.ch.active_revision_number == before and len(o.ch.revisions) == 1
    o.ce.save_to_model()
    o.p.save_project(o.p.project_path)
    assert _file(o, _rev(o.ch, before)) == words


@pytest.mark.parametrize("way", WAYS)
def test_a_project_never_saved_keeps_the_words_and_writes_them_at_its_first_save(
        way, app, opened, tmp_path, monkeypatch):  # noqa: F811
    from src.models.project import Manuscript
    p = WriterProject(name="Saga", manuscript=Manuscript(title="Main"))
    p.manuscript.chapters = [Chapter(id="m1", number=1, title="One", content=TEXT)]
    o = opened(saved=False, project=p)
    _type(o.ce, TYPED)
    words = o.ce.editor.toPlainText()
    _new_blank(way, monkeypatch, o)
    assert [r.content for r in o.ch.revisions] == [words, ""] and o.ce.editor.toPlainText() == ""
    o.ce.save_to_model()
    p.save_project(str(tmp_path / "Saga.writerproj"))
    assert [_file(o, r) for r in o.ch.revisions] == [words, ""]


@pytest.mark.parametrize("way", WAYS)
def test_a_part_added_since_the_last_save_has_its_words_on_disk(way, opened, monkeypatch):
    o = opened()
    new = Chapter(id="m3", number=3, title="New")
    o.p.manuscript.chapters.append(new)
    o.me.load_manuscript(o.p.manuscript)
    o.me.open_chapter("m3")
    page = o.me.current_chapter_editor
    assert page.chapter is new and not new.folder_path and not new.revisions
    _type(page, "Only on the page.")
    _new_blank(way, monkeypatch, o)
    assert [r.content for r in new.revisions] == ["Only on the page.", ""]
    assert [_file(o, r) for r in new.revisions] == ["Only on the page.", ""]
    assert new.revisions[1].parent_revision_number == 1 and page.editor.toPlainText() == ""


def test_a_part_of_a_draft_of_the_manuscript_never_writes_the_manuscripts_files(tmp_path):
    """Such a part has no folder; the name it would take is the manuscript's own."""
    from src.ui import blank_version
    p = _project(tmp_path)
    draft = p.create_draft_from_current("Second")
    files = {f: f.read_bytes() for f in (tmp_path / "chapters").rglob("*.md")}
    ch = draft.chapters[0]
    ch.content = "The draft's own words."
    assert blank_version.new(SimpleNamespace(project=p), ch, tmp_path, "x") is not None
    assert [r.content for r in ch.revisions][-2:] == ["The draft's own words.", ""]
    assert not ch.folder_path and ch.content == ""
    assert {f: f.read_bytes() for f in (tmp_path / "chapters").rglob("*.md")} == files
    p.save_project(p.project_path)
    again = WriterProject.load_project(p.project_path).drafts[0].chapters[0]
    assert [r.content for r in again.revisions][-2:] == ["The draft's own words.", ""]


def test_a_part_with_no_version_yet_gets_one_for_its_words():
    ch = Chapter(id="n", number=7, title="New", content="Only on the page.")
    blank = ch.create_blank_revision()
    assert [r.content for r in ch.revisions] == ["Only on the page.", ""]
    assert blank.parent_revision_number == 1 and ch.active_revision_number == 2


def test_a_page_found_empty_does_not_empty_the_version_before(tmp_path):
    """Words not read in (a drive away, a slow one) are not "no words"."""
    ch = Chapter(id="n", number=1, title="New", content=TEXT)
    ch.save_content_to_file(tmp_path)
    ch.content = ch.revisions[0].content = ""
    ch.create_blank_revision(project_dir=tmp_path)
    assert ch.revisions[0].content == TEXT
    assert (tmp_path / ch.revisions[0].file_path).read_text() == TEXT


def test_a_new_version_never_takes_the_number_of_one_that_is_kept(tmp_path):
    """After one in the middle was deleted, the count is the last one's number."""
    for make in (lambda c: c.create_blank_revision(project_dir=tmp_path),
                 lambda c: c.add_revision(notes="saved", project_dir=tmp_path)):
        ch = Chapter(id="n", number=1, title="New", content="one")
        ch.save_content_to_file(tmp_path)
        for words in ("two", "three"):
            ch.content = words
            ch.add_revision(project_dir=tmp_path)
        ch.revisions = [r for r in ch.revisions if r.revision_number != 2]
        ch.save_content_to_file(tmp_path)
        ch.content = "three, and more"
        ch.save_content_to_file(tmp_path)
        make(ch)
        assert [r.revision_number for r in ch.revisions] == [1, 3, 4]
        assert (tmp_path / ch.revisions[1].file_path).read_text() == "three, and more"


# ── What the others get is as it was ───────────────────────────────────

def test_save_a_version_still_copies_the_page(opened, monkeypatch, said):
    o = opened()
    _type(o.ce, TYPED)
    words = o.ce.editor.toPlainText()
    o.ce._save_revision()
    _window(monkeypatch, o, lambda dlg: dlg._snapshot_current())
    assert [r.content for r in o.ch.revisions] == [TEXT, words, words]
    assert [_file(o, r) for r in o.ch.revisions[1:]] == [words, words]
    assert o.ce.editor.toPlainText() == words


def test_what_add_revision_is_not_given_it_takes_from_the_part(tmp_path):
    ch = Chapter(id="n", number=1, title="New", content="Page", html_content="<p>Page</p>")
    got = [ch.add_revision(), ch.add_revision(content="Other"), ch.add_revision(content="", html_content="")]
    assert [(r.content, r.html_content) for r in got] == [
        ("Page", "<p>Page</p>"), ("Other", "<p>Page</p>"), ("", "")]
    assert ch.content == "Page"


def test_a_rewrite_from_chat_keeps_the_page_until_its_words_come(tmp_path):
    from src.ui.main_window import MainWindow
    ch = Chapter(id="n", number=1, title="New", content=TEXT)
    ch.save_content_to_file(tmp_path)
    me = SimpleNamespace(current_project=SimpleNamespace(project_path=str(tmp_path / "x.writerproj")),
                         statusBar=lambda: SimpleNamespace(showMessage=lambda *a: None))
    assert MainWindow._snapshot_chapter_as_draft(me, ch) is True
    assert [r.content for r in ch.revisions] == [TEXT] * 3 and ch.content == TEXT
    assert ch.active_revision_number == 3 and ch.revisions[2].notes.startswith("AI rewrite")


def test_a_project_from_before_with_an_empty_version_is_unchanged(tmp_path):
    p = _project(tmp_path)
    ch = p.manuscript.chapters[0]
    ch.add_revision(notes="was blank", project_dir=tmp_path)
    ch.revisions[1].content = ""                            # as an empty version is stored
    safe_store.write_text(tmp_path / ch.revisions[1].file_path, "")
    ch.active_revision_number = 1
    p.save_project(p.project_path)
    p = WriterProject.load_project(p.project_path)          # opening it counts its words
    p.save_project(p.project_path)

    def stored():
        data = json.loads(Path(p.project_path).read_text(encoding="utf-8"))
        data.pop("updated_at")
        return data, {f.relative_to(tmp_path).as_posix(): f.read_bytes()
                      for f in sorted((tmp_path / "chapters").rglob("*.md"))}
    before = stored()
    assert before[1]["chapters/chapter_001/revision_002.md"] == b""
    for _ in range(2):
        again = WriterProject.load_project(p.project_path)
        c = again.manuscript.chapters[0]
        assert [r.revision_number for r in c.revisions] == [1, 2] and c.content == TEXT
        assert c.load_revision_content(tmp_path, 2) == ""
        again.save_project(p.project_path)
        assert stored() == before
    # The one in use may be the empty one, too.
    assert c.set_active_revision(2, tmp_path) and c.content == ""
    again.save_project(p.project_path)
    assert WriterProject.load_project(p.project_path).manuscript.chapters[0].content == ""


def test_links_to_sources_come_back_with_the_words(opened, monkeypatch):
    """A true story: a link whose words are in the version before is kept."""
    from src.data import source_links as sl
    o = opened(kind="journalism")
    assert sl.applies(o.p)
    sl.make(o.ch, {"id": "s1", "name": "A source", "on_record": True}, TEXT[:20], 1)
    o.me._new_revision_from_context()
    _type(o.ce, "Another way in.")
    o.ce.save_to_model()
    o.p.save_project(o.p.project_path)
    assert [a.content for a in sl.links_in(o.ch)] == [TEXT[:20]]
    assert sl.use_counts(o.p) == {}                         # not counted: its words are not on the page
    _go_back(monkeypatch, o, 1)
    o.ce.save_to_model()
    assert sl.use_counts(o.p) == {"s1": 1}
    # In a version that did not begin blank, a link goes with its words, as before.
    o.ce.editor.setPlainText("Nothing of it.")
    o.ce.save_to_model()
    assert sl.links_in(o.ch) == []


def test_the_window_that_shows_what_changed_clears_the_page_too(opened, monkeypatch):
    from src.ui import adapted_from_ui
    o = opened()
    _type(o.ce, TYPED)
    words = o.ce.editor.toPlainText()
    monkeypatch.setattr(RevisionDialog, "exec", lambda dlg: dlg._create_blank_revision())
    adapted_from_ui.open_compare(o.me, o.ch, o.dir, "A saved copy", "Old.")
    assert o.ce.editor.toPlainText() == "" and _file(o, _rev(o.ch, 1)) == words
