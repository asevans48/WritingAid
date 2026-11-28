"""F.7: the sources list of a true story, and text pointed at a source."""

import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.data import source_links as sl
from src.data import sources_store as store
from src.models import project_kind as pk
from src.models.project import Chapter, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))     # test_project_compat

TEXT = ("The council voted 5-2 on Tuesday to sell the reservoir.\n"
        "Nobody on the council had read the report.\n"
        "The clerk said the vote was rushed.\n")


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import companion_panel
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)
    from PyQt6.QtWidgets import QMessageBox                  # every box answers itself
    monkeypatch.setattr(QMessageBox, "question",
                        staticmethod(lambda *a, **k: QMessageBox.StandardButton.Cancel))


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="journalism"):
    p = WriterProject(name="Water Rights", manuscript=Manuscript(title="Water Rights"))
    p.project_path = str(tmp_path / "water.writerproj")
    for n in (1, 2):
        ch = Chapter(id=f"c{n}", number=n, title=f"Reservoir {n}",
                     folder_root=p.manuscript.folder_root)
        ch.content = TEXT
        p.manuscript.chapters.append(ch)
    pk.set_kind(p, kind)
    return p


def _editor(app, p):
    from src.ui.manuscript_editor import ManuscriptEditor
    pk.set_current(p)
    me = ManuscriptEditor()
    me.resize(1300, 800)
    me.set_project(p)
    me.load_manuscript(p.manuscript)
    me.open_chapter(p.manuscript.chapters[0].id)
    me.show()
    app.processEvents()
    return me


def _close(app, me):
    from PyQt6.QtCore import QEvent
    from src.ui import background
    me.close()
    me.deleteLater()
    background.wait_all(10000)
    app.processEvents()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


def _select(ce, words, after=0):
    from PyQt6.QtGui import QTextCursor
    text = ce.editor.toPlainText()
    i = text.index(words, after)
    cur = ce.editor.textCursor()
    cur.setPosition(i)
    cur.setPosition(i + len(words), QTextCursor.MoveMode.KeepAnchor)
    ce.editor.setTextCursor(cur)
    return cur


def _type_at(ce, at, words):
    from PyQt6.QtGui import QTextCursor
    cur = QTextCursor(ce.editor.document())
    cur.setPosition(at)
    cur.insertText(words)


# ── The store ─────────────────────────────────────────────────────────

def test_add_edit_and_remove_a_source_kept_beside_the_project(tmp_path):
    p = _project(tmp_path)
    path = store.path_for(p)
    assert path == tmp_path / "water.sources.json" and not path.exists()
    assert store.sources(p) == []                        # nothing written to say so
    assert not path.exists()
    s = store.add(p, "Maria Ortiz", "person", about="Clerk to the council",
                  reach="555 0134", notes="Only after six")
    assert path.exists() and store.get(p, s["id"])["about"] == "Clerk to the council"
    assert store.update(p, s["id"], date="12 Nov 2026", on_record=False, type="recording")
    got = store.get(p, s["id"])
    assert (got["date"], got["on_record"], got["type"]) == ("12 Nov 2026", False, "recording")
    assert not store.update(p, s["id"], date="12 Nov 2026")       # nothing changed
    assert not store.update(p, s["id"], type="pigeon")            # not a kind
    # Keys this version does not know are kept, in the file and in a source.
    data = json.loads(path.read_text())
    data["sources"][0]["phonetic"] = "ma-REE-a"
    data["later"] = {"x": 1}
    path.write_text(json.dumps(data))
    assert store.update(p, s["id"], notes="Call first")
    data = json.loads(path.read_text())
    assert data["later"] == {"x": 1} and data["sources"][0]["phonetic"] == "ma-REE-a"
    assert data["format_version"] == 1
    assert store.remove(p, s["id"]) and store.sources(p) == []


def test_a_newer_file_is_read_never_written_and_an_unreadable_one_is_set_aside(tmp_path):
    p = _project(tmp_path)
    path = store.path_for(p)
    path.write_text(json.dumps({"format_version": 9, "sources": [
        {"id": "s1", "name": "Ed", "type": "hologram"}]}))
    assert store.shown_name(store.sources(p)[0]) == "Ed"
    assert store.read_only(p) and store.add(p, "New") is None
    before = path.read_text()
    assert not store.update(p, "s1", name="Edward") and path.read_text() == before
    path.write_text("{ not json")
    assert store.sources(p) == []
    assert list(tmp_path.glob("water.sources.json.unreadable-*"))


def test_the_export_leaves_out_every_private_detail(tmp_path):
    p = _project(tmp_path)
    store.add(p, "Maria Ortiz", "person", about="Clerk", date="12 Nov", reach="555 0134",
              notes="lives on Elm St")
    store.add(p, "Deep Throat", "person", about="A council employee", reach="the garage",
              notes="never name", on_record=False)
    store.add(p, "Audit 2025", "link", reach="https://example.org/audit.pdf")
    store.add(p, "Tip line", "link", reach="https://example.org/secret", on_record=False)
    text = store.public_list(p, "Water Rights")
    for private in ("555 0134", "Elm St", "Deep Throat", "garage", "never name", "secret"):
        assert private not in text
    assert "Maria Ortiz (person), Clerk, 12 Nov" in text
    assert "Unnamed source (person), A council employee" in text
    assert "https://example.org/audit.pdf" in text            # a web link is the citation
    assert all(set(store.public(s)) <= {"name", "type", "about", "date", "address"}
               for s in store.sources(p))


def test_no_model_code_reads_the_sources():
    root = Path(__file__).resolve().parent.parent / "src"
    readers = [f for f in (root / "ai").rglob("*.py")
               if "sources_store" in f.read_text(encoding="utf-8")]
    readers += [f for f in (root / "export").rglob("*.py")
                if "sources_store" in f.read_text(encoding="utf-8")]
    assert readers == []


# ── Links ─────────────────────────────────────────────────────────────

def test_link_follows_edits_and_goes_quietly_when_its_words_are_deleted(app, tmp_path):
    from src.ui import source_links_ui as ui
    p = _project(tmp_path)
    s = store.add(p, "Maria Ortiz")
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        _select(ce, "voted 5-2")
        link = ui.link(ce, s["id"])
        ch = p.manuscript.chapters[0]
        assert link in ch.annotations and sl.is_link(link)
        assert (link.content, link.line_number, link.referenced_name) == ("voted 5-2", 1,
                                                                          "Maria Ortiz")
        assert link.annotation_type == "attribution" and link.referenced_type == "source"
        # Typing above it and inside it: the link follows its words.
        _type_at(ce, 0, "Updated Wednesday.\n")
        text = ce.editor.toPlainText()
        _type_at(ce, text.index("5-2"), "narrowly ")
        ce.save_to_model()
        assert (link.content, link.line_number) == ("voted narrowly 5-2", 2)
        assert [u[2].id for u in sl.uses(p, s["id"])] == [link.id]
        # A cut and paste elsewhere: found again by its words.
        text = ce.editor.toPlainText()
        cur = _select(ce, "voted narrowly 5-2")
        cur.removeSelectedText()
        _type_at(ce, len(ce.editor.toPlainText()), "They voted narrowly 5-2.")
        ce.save_to_model()
        assert link in ch.annotations and link.line_number == 5
        # Deleted: the link goes quietly; the source stays.
        cur = _select(ce, "voted narrowly 5-2")
        cur.removeSelectedText()
        ce.save_to_model()
        assert sl.links_in(ch) == [] and store.get(p, s["id"]) is not None
    finally:
        _close(app, me)


def test_link_and_unlink_from_the_right_click(app, tmp_path):
    from src.ui import source_links_ui as ui, write_menu
    p = _project(tmp_path)
    a = store.add(p, "Maria Ortiz")
    store.add(p, "Audit 2025", "document")
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        _select(ce, "the vote was rushed")
        rect = ce.editor.cursorRect()
        menu = write_menu.build(ce, rect.center())
        sub = next(x.menu() for x in menu.actions() if x.text() == ui.MENU)
        texts = [x.text() for x in sub.actions()]
        assert texts[0] == ui.POINT_AT and "  Maria Ortiz" in texts and ui.NEW in texts
        next(x for x in sub.actions() if x.text() == "  Maria Ortiz").trigger()
        ch = p.manuscript.chapters[0]
        (link,) = sl.links_in(ch)
        assert link.content == "the vote was rushed" and link.referenced_id == a["id"]
        # On the linked words with nothing highlighted: Open and Unlink.
        cur = ce.editor.textCursor()
        cur.setPosition(ce.editor.toPlainText().index("rushed"))
        ce.editor.setTextCursor(cur)
        menu = write_menu.build(ce, ce.editor.cursorRect().center())
        sub = next(x.menu() for x in menu.actions() if x.text() == ui.MENU)
        texts = [x.text() for x in sub.actions()]
        assert texts == ["Open “Maria Ortiz”", "Unlink “Maria Ortiz”"]
        text_before = ce.editor.toPlainText()
        sub.actions()[1].trigger()
        assert sl.links_in(ch) == [] and ce.editor.toPlainText() == text_before
        # Nowhere near a link and nothing highlighted: no entry at all.
        cur.setPosition(0)
        ce.editor.setTextCursor(cur)
        menu = write_menu.build(ce, ce.editor.cursorRect().center())
        assert ui.MENU not in [x.text() for x in menu.actions()]
        # ＋ New source… once its box is answered.
        _select(ce, "Nobody on the council")
        link = ui.new_source_and_link(ce, "Councillor Shaw", "person")
        assert link.referenced_name == "Councillor Shaw"
        assert [s["name"] for s in store.sources(p)][-1] == "Councillor Shaw"
    finally:
        _close(app, me)


def test_the_linked_words_are_drawn_quietly(app, tmp_path):
    from src.ui import source_links_ui as ui
    p = _project(tmp_path)
    s = store.add(p, "Maria Ortiz")
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        _select(ce, "voted 5-2")
        ui.link(ce, s["id"])
        app.processEvents()
        block = ce.editor.document().firstBlock()
        fmts = block.layout().formats()
        at = TEXT.index("voted")
        assert any(f.start <= at < f.start + f.length
                   and f.format.underlineStyle() != f.format.underlineStyle().NoUnderline
                   for f in fmts)
    finally:
        _close(app, me)


def test_save_and_reopen_keeps_the_sources_and_the_links(app, tmp_path):
    from src.ui import source_links_ui as ui
    p = _project(tmp_path)
    # The private details are words no timestamp holds ("555" alone once
    # matched a save time's microseconds, 53.545558: F.15).
    s = store.add(p, "Maria Ortiz", reach="555 0134 ext", notes="secret")
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        _select(ce, "voted 5-2")
        ui.link(ce, s["id"])
        ce.save_to_model()
    finally:
        _close(app, me)
    p.save_project(p.project_path)
    data = json.loads(Path(p.project_path).read_text())
    assert "secret" not in json.dumps(data) and "555 0134 ext" not in json.dumps(data)
    q = WriterProject.load_project(p.project_path)
    assert store.get(q, s["id"])["notes"] == "secret"
    (link,) = sl.links_in(q.manuscript.chapters[0])
    assert link.content == "voted 5-2" and link.referenced_id == s["id"]
    # An older app sees an ordinary attribution with the words and the name.
    old = WriterProject.model_validate(data)
    ann = old.manuscript.chapters[0].annotations
    assert ann[0].annotation_type == "attribution" and ann[0].referenced_name == "Maria Ortiz"
    # Opened again: the link finds its words.
    me = _editor(app, q)
    try:
        ce = me.current_chapter_editor
        assert list(ui.anchors(ce)) == [link.id]
    finally:
        _close(app, me)


def test_off_the_record_the_name_stays_out_of_the_project_file(tmp_path):
    p = _project(tmp_path)
    s = store.add(p, "Deep Throat", on_record=False)
    ch = p.manuscript.chapters[0]
    link = sl.make(ch, s, "voted 5-2", 1)
    assert link.referenced_name == store.UNNAMED
    store.update(p, s["id"], on_record=True)
    assert sl.rename(p, store.get(p, s["id"])) == 1 and link.referenced_name == "Deep Throat"


# ── The Attributions screen ───────────────────────────────────────────

def _tab(app, p):
    from src.ui.attributions_tab import AttributionsTab
    pk.set_current(p)
    tab = AttributionsTab()
    tab.resize(1200, 760)
    tab.set_manuscript(p.manuscript)
    tab.show()
    app.processEvents()
    return tab


def test_the_attributions_screen_holds_the_sources_list(app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QMessageBox
    from src.ui import sources_view
    p = _project(tmp_path)
    tab = _tab(app, p)
    try:
        assert tab.filter_combo.currentText() == sources_view.FILTER
        assert tab.sources_part is not None and tab.sources_part.new_btn.isVisible()
        tab.new_source()
        page = tab.sources_part.page
        sid = tab.selected_source()
        assert sid and page.sid == sid and page.isVisible()
        page.name_edit.setText("Maria Ortiz")
        page.name_edit.editingFinished.emit()
        page.about_edit.setText("Clerk")
        page.about_edit.editingFinished.emit()
        page.notes_edit.setPlainText("Only after six")
        page.flush()
        page.record_box.setChecked(False)
        got = store.get(p, sid)
        assert (got["name"], got["about"], got["notes"], got["on_record"]) == (
            "Maria Ortiz", "Clerk", "Only after six", False)
        assert "off the record" in tab.tree.topLevelItem(0).text(2)
        # Every place it is used, on its page and under it in the list.
        ch = p.manuscript.chapters[1]
        link = sl.make(ch, got, "voted 5-2", 1)
        tab.refresh_sources(keep=sid)
        assert tab.tree.topLevelItem(0).childCount() == 1
        assert "Reservoir 2" in page.used.text() and f"use:c2:{link.id}" in page.used.text()
        # Copy and export: no private details.
        out = tmp_path / "list.md"
        assert tab.export_sources(str(out))
        assert "Only after six" not in out.read_text() and "Unnamed source" in out.read_text()
        # Delete asks first: Cancel keeps it; Yes removes it and its links, not the text.
        assert not tab.delete_source() and store.get(p, sid) is not None
        monkeypatch.setattr(QMessageBox, "question",
                            staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
        assert tab.delete_source()
        assert store.get(p, sid) is None and sl.links_in(ch) == [] and ch.content == TEXT
        # show_source from Write.
        s2 = store.add(p, "Audit")
        assert tab.show_source(s2["id"]) and page.sid == s2["id"]
    finally:
        tab.close()
        tab.deleteLater()


def test_the_delete_question_is_the_shared_one(app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QMessageBox
    from src.ui import ui_kit
    asked = []
    monkeypatch.setattr(QMessageBox, "question", staticmethod(
        lambda parent, title, text, *a, **k: asked.append((title, text))
        or QMessageBox.StandardButton.Cancel))
    p = _project(tmp_path)
    s = store.add(p, "Maria Ortiz")
    sl.make(p.manuscript.chapters[0], s, "voted 5-2", 1)
    tab = _tab(app, p)
    try:
        tab.refresh_sources(keep=s["id"])
        assert not tab.delete_source()
        title, text = asked[0]
        assert title == "Delete source?" and "“Maria Ortiz”" in text
        assert "linked in 1 place" in text and text.endswith(ui_kit.CANT_UNDO)
    finally:
        tab.close()
        tab.deleteLater()


@pytest.mark.parametrize("kind,ticked,shown", [
    ("journalism", False, True), ("editorial_series", False, True),
    ("podcast", True, True), ("video_series", True, True), ("podcast", False, False),
    ("novel", False, False)])
def test_which_projects_have_sources(app, tmp_path, kind, ticked, shown):
    from src.ui import sources_view
    p = _project(tmp_path, kind)
    if ticked:
        pk.set_true_story(p, True)
    tab = _tab(app, p)
    try:
        assert (tab.filter_combo.findText(sources_view.FILTER) >= 0) is shown
        assert (tab.sources_part is not None) is shown
    finally:
        tab.close()
        tab.deleteLater()


# ── A Novel is unchanged ─────────────────────────────────────────────

class _Frozen(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 27, 9, 0, 0)


def test_a_novel_has_no_sources_file_and_saves_byte_for_byte(app, tmp_path, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    from src.ui import write_menu
    monkeypatch.setattr(model, "datetime", _Frozen)
    d, path = _v1_project_dir()
    try:
        p = WriterProject.load_project(str(path))
        p.save_project(str(path))                    # the format upgrade, as before
        p = WriterProject.load_project(str(path))
        _close(app, _editor(app, p))                 # opened once as before (its word count)
        p.save_project(str(path))
        first = path.read_bytes()
        chapters = sorted(Path(path).parent.glob("chapters/*/*.md"))
        texts = {f: f.read_bytes() for f in chapters}
        p = WriterProject.load_project(str(path))
        me = _editor(app, p)
        try:
            ce = me.current_chapter_editor
            text = ce.editor.toPlainText()
            if text.strip():
                cur = ce.editor.textCursor()
                cur.setPosition(0)
                cur.setPosition(min(8, len(text)), cur.MoveMode.KeepAnchor)
                ce.editor.setTextCursor(cur)
            menu = write_menu.build(ce, ce.editor.cursorRect().center())
            assert "🔗 Source" not in [a.text() for a in menu.actions()]
            from src.ui import source_links_ui as ui
            assert ui.anchors(ce) == {}
            assert ui.settle(ce) == {"kept": 0, "moved": 0, "dropped": 0}
        finally:
            _close(app, me)
        tab = _tab(app, p)
        try:
            assert tab.sources_part is None and tab.filter_combo.count() == 4
            assert tab.jump_button.text() == "Jump to Chapter"
        finally:
            tab.close()
            tab.deleteLater()
        p.save_project(str(path))
        assert path.read_bytes() == first
        assert {f: f.read_bytes() for f in chapters} == texts
        assert not store.path_for(p).exists()
        assert not list(Path(path).parent.glob("*.sources.json"))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_a_kind_change_away_keeps_the_links_and_the_sources(app, tmp_path):
    from src.ui import source_links_ui as ui
    p = _project(tmp_path)
    s = store.add(p, "Maria Ortiz")
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        _select(ce, "voted 5-2")
        link = ui.link(ce, s["id"])
        _type_at(ce, 0, "New first line.\n")
        pk.set_kind(p, "novel")
        ui.redraw(me)
        assert ui.anchors(ce) == {} and link.line_number == 2      # its place kept
        ce.save_to_model()
        assert link in p.manuscript.chapters[0].annotations
        pk.set_kind(p, "journalism")
        ui.redraw(me)
        assert list(ui.anchors(ce)) == [link.id]
        assert store.get(p, s["id"]) is not None
    finally:
        _close(app, me)
