"""G.17: readers' comments (a Word file's comments and tracked changes, or a
list of notes) brought in for every kind, without changing the text.

The reading is ``src/data/reader_import.py`` (through ``docx_import``),
the store ``src/data/reader_notes.py``, the screens ``src/ui/readers_ui.py``.
Projects are built in ``tmp_path``; no model runs; LanguageTool is never
started; every box is answered by the test.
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
sys.path.insert(0, str(Path(__file__).parent))     # test_project_compat

import docx                                        # noqa: E402
from docx.oxml import OxmlElement                  # noqa: E402
from docx.oxml.ns import qn                        # noqa: E402

from src.data import reader_import as ri           # noqa: E402
from src.data import reader_notes as rn            # noqa: E402
from src.data import safe_store                    # noqa: E402
from src.models import project_kind as pk          # noqa: E402
from src.models.project import Chapter, Manuscript, WriterProject   # noqa: E402

ONE = ("Rain fell on the *old* pier all night. Mara watched the boats come in.\n\n"
       "It was very, very cold on the water.")
TWO = ("Tobin burned the letter in the stove. Nobody saw him do it.\n\n"
       "The gulls came back at dawn.")


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import companion_panel
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)
    from src.ui import readers_ui
    monkeypatch.setattr(readers_ui, "tell", lambda parent, text: pytest.fail(text))
    monkeypatch.setattr(readers_ui, "ask", lambda *a: pytest.fail("an unanswered question"))
    safe_store._reset_for_tests()
    pk.set_current(None)
    yield
    pk.set_current(None)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance()


def _project(tmp_path, kind="novel", save=True):
    p = WriterProject(name="Saga", manuscript=Manuscript(title="The Pier"))
    p.project_path = str(tmp_path / "Saga.writerproj")
    for n, t, body in ((1, "The Storm", ONE), (2, "The Letter", TWO)):
        ch = Chapter(id=f"c{n}", number=n, title=t, folder_root=p.manuscript.folder_root)
        ch.content = body
        p.manuscript.chapters.append(ch)
    if kind != "novel":
        pk.set_kind(p, kind)
    if save:
        p._normalize_manuscript_roots()
        p.save_project(p.project_path)
    return p


# ── A Word file made here, with comments and tracked changes ───────────

def _change(par, kind, text, author, before=None):
    el = OxmlElement("w:ins" if kind == "insert" else "w:del")
    el.set(qn("w:id"), str(abs(hash((kind, text))) % 9000 + 100))
    el.set(qn("w:author"), author)
    el.set(qn("w:date"), "2026-11-20T10:00:00Z")
    r = OxmlElement("w:r")
    t = OxmlElement("w:t" if kind == "insert" else "w:delText")
    t.text = text
    t.set(qn("xml:space"), "preserve")
    r.append(t)
    el.append(r)
    if before is not None:
        before._r.addprevious(el)
    else:
        par._p.append(el)


def _word_file(tmp_path, name="Saga - Ana.docx"):
    """The two chapters as the app's export writes them (a heading each),
    with Ana's and Ben's comments and Ana's tracked changes."""
    d = docx.Document()
    d.add_heading("Chapter 1", level=1)
    p = d.add_paragraph()
    p.add_run("Rain fell on the ")
    old = p.add_run("pier all night. ")
    _change(p, "delete", "old ", "Ana Ruiz", before=old)
    watched = p.add_run("Mara watched the boats come in.")
    d.add_comment(watched, text="Lovely image. Keep it.", author="Ana Ruiz", initials="AR")
    d.add_paragraph()
    p = d.add_paragraph()
    cold = p.add_run("It was very, very cold on the water.")
    d.add_comment(cold, text="Two verys?", author="Ben Ode", initials="BO")
    d.add_heading("Chapter 2", level=1)
    p = d.add_paragraph()
    p.add_run("Tobin burned the letter in the ")
    _change(p, "delete", "stove", "Ana Ruiz")
    _change(p, "insert", "fire", "Ana Ruiz")
    p.add_run(". ")
    nobody = p.add_run("Nobody saw him do it.")
    _change(p, "insert", " Not even Mara.", "Ana Ruiz")
    d.add_comment(nobody, text="Who is watching here?", author="Ana Ruiz", initials="AR")
    d.add_paragraph()
    p = d.add_paragraph()
    gone = p.add_run("A line the writer has since cut from the book.")
    d.add_comment(gone, text="This drags.", author="Ben Ode", initials="BO")
    path = tmp_path / name
    d.save(str(path))
    return str(path)


def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file()
            and "backup_" not in str(f) and "companion_state" not in str(f)
            and not f.name.endswith((".docx", ".txt", ".md", ".csv"))}


def test_the_word_reader_finds_every_comment_and_change():
    from src.export.docx_import import review_marks
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        review = review_marks(_word_file(Path(d)))
    comments = [m for m in review.marks if m.kind == "comment"]
    assert [(m.author, m.text) for m in comments] == [
        ("Ana Ruiz", "Lovely image. Keep it."), ("Ben Ode", "Two verys?"),
        ("Ana Ruiz", "Who is watching here?"), ("Ben Ode", "This drags.")]
    assert review.text[comments[0].start:comments[0].end] == "Mara watched the boats come in."
    changes = [(m.kind, m.text) for m in review.marks if m.kind != "comment"]
    assert changes == [("delete", "old "), ("delete", "stove"), ("insert", "fire"),
                       ("insert", " Not even Mara.")]
    assert "the old pier" in review.text and "Not even" not in review.text   # as sent
    assert [h for _a, h in review.headings] == ["Chapter 1", "Chapter 2"]


def test_every_comment_arrives_once_on_its_words_and_the_text_is_unchanged(tmp_path):
    p = _project(tmp_path)
    before = _files(tmp_path)
    src = ri.read_file(_word_file(tmp_path))
    plan = ri.plan(p, None, src)
    by = {(n["reader"], n["text"]): (c, n) for c, n in plan.notes if n["kind"] == rn.COMMENT}
    assert len(by) == 4
    c, n = by[("Ana Ruiz", "Lovely image. Keep it.")]
    assert c == "c1" and n["place"] == "words" and n["quote"] == "Mara watched the boats come in."
    assert ONE[n["offset"]:n["offset"] + len(n["quote"])] == n["quote"]
    c, n = by[("Ben Ode", "Two verys?")]
    assert c == "c1" and n["quote"] == "It was very, very cold on the water."
    c, n = by[("Ana Ruiz", "Who is watching here?")]
    assert c == "c2" and n["quote"] == "Nobody saw him do it."
    c, n = by[("Ben Ode", "This drags.")]
    assert c == "c2" and n["place"] == "chapter"          # its words are gone; its heading stays
    assert plan.count("words") == 6 and plan.count("chapter") == 1
    # The tracked changes: one suggestion a sentence, the chapter's own text kept.
    changes = {n["before"]: n for _c, n in plan.notes if n["kind"] == rn.CHANGE}
    assert changes["Rain fell on the *old* pier all night."]["after"] == \
        "Rain fell on the pier all night."
    assert changes["Tobin burned the letter in the stove."]["after"] == \
        "Tobin burned the letter in the fire."
    assert changes["Tobin burned the letter in the stove."]["text"] == "“stove” → “fire”"
    assert changes["Nobody saw him do it."]["after"] == "Nobody saw him do it. Not even Mara."
    assert plan.count("changes") == 4 and plan.count("suggestions") == 3
    assert ri.bring_in(p, None, plan) == 7
    kept = rn.read(p)
    assert [n["text"] for n in rn.notes_for(kept, None, "c1") if n["kind"] == rn.COMMENT] == \
        ["Lovely image. Keep it.", "Two verys?"]
    # The manuscript's files are byte for byte as they were; the project too.
    after = _files(tmp_path)
    assert {k: v for k, v in after.items() if not k.endswith(".readers.json")} == before
    assert [c.content for c in p.manuscript.chapters] == [ONE, TWO]
    assert b"Ana Ruiz" not in Path(p.project_path).read_bytes()     # names stay beside it


def test_the_same_file_twice_adds_nothing_and_writes_nothing(tmp_path):
    p = _project(tmp_path)
    path = _word_file(tmp_path)
    assert ri.bring_in(p, None, ri.plan(p, None, ri.read_file(path))) == 7
    stored = rn.path_for(p).read_bytes()
    again = ri.plan(p, None, ri.read_file(path))
    assert again.notes == [] and again.repeated == 7 and again.before is not None
    assert ri.bring_in(p, None, again) == 0
    assert rn.path_for(p).read_bytes() == stored
    # A copy saved again with one comment more adds only that one.
    d = docx.Document(path)
    d.add_comment(d.paragraphs[1].runs[0], text="And the sky?", author="Ana Ruiz")
    d.save(str(tmp_path / "copy.docx"))
    more = ri.plan(p, None, ri.read_file(str(tmp_path / "copy.docx")))
    assert [n["text"] for _c, n in more.notes] == ["And the sky?"] and more.repeated == 7


def test_a_list_of_notes_by_chapter_page_and_quoted_words(tmp_path):
    p = _project(tmp_path)
    path = tmp_path / "notes.md"
    path.write_text("# Notes from Ana\n\n"
                    "- Chapter 2: “burned the letter” — why burn it?\n"
                    "- Ch. 1, p. 1: the opening is slow\n"
                    "  and the rain is overdone.\n"
                    "- \"The gulls came back\" feels tacked on\n"
                    "- p. 900: the ending\n"
                    "- The title could be stronger\n"
                    "## Chapter 1\n"
                    "- very, very: cut one\n", encoding="utf-8")
    src = ri.read_file(str(path))
    assert src.reader == "Ana"
    plan = ri.plan(p, None, src, reader="ignored when the file names one")
    notes = [(c, n["place"], n["text"], n["reader"]) for c, n in plan.notes]
    assert ("c2", "words", "“burned the letter” — why burn it?", "Ana") in notes
    assert ("c1", "chapter", "the opening is slow and the rain is overdone.", "Ana") in notes
    assert ("c2", "words", "\"The gulls came back\" feels tacked on", "Ana") in notes
    assert (None, "", "The title could be stronger", "Ana") in notes
    assert ("c1", "chapter", "very, very: cut one", "Ana") in notes
    assert any(c == "c2" and place == "page" for c, place, text, _r in notes
               if text == "the ending")                 # past the end: the last chapter
    placed = next(n for c, n in plan.notes if n["text"].startswith("“burned"))
    assert TWO[placed["offset"]:].startswith("burned the letter")


def test_a_csv_with_a_header_and_the_name_typed_in_the_preview(tmp_path):
    p = _project(tmp_path, "podcast")
    path = tmp_path / "notes.csv"
    path.write_text("Episode,Quote,Comment\n2,Nobody saw him do it,Who saw?\n"
                    "Episode 1,,Too long\n,,General note\n", encoding="utf-8")
    plan = ri.plan(p, None, ri.read_file(str(path)), reader="Cal")
    assert [(c, n["place"], n["reader"]) for c, n in plan.notes] == [
        ("c1", "chapter", "Cal"), ("c2", "words", "Cal"), (None, "", "Cal")]
    lines = tmp_path / "plain.txt"
    lines.write_text("Episode 2: slow middle\nFrom: Dee\nEp 9: nothing\n", encoding="utf-8")
    src = ri.read_file(str(lines), ["episode"])
    assert src.reader == "Dee"                    # the preview's name starts as the first named
    plan = ri.plan(p, None, src, reader="Cal")
    assert [(c, n["reader"], n["text"]) for c, n in plan.notes] == [
        ("c2", "Cal", "slow middle"), (None, "Dee", "Ep 9: nothing")]


@pytest.mark.parametrize("body, words", [
    (b"\x00\x01binary\x00", "does not look like a text file"),
    (b"", "No comments, tracked changes or notes"),
])
def test_files_that_cannot_be_read_are_refused(tmp_path, body, words):
    path = tmp_path / "x.txt"
    path.write_bytes(body)
    with pytest.raises(ri.ReaderFileError) as e:
        ri.read_file(str(path))
    assert words in str(e.value)
    (tmp_path / "x.docx").write_bytes(b"not a zip")
    with pytest.raises(ri.ReaderFileError) as e:
        ri.read_file(str(tmp_path / "x.docx"))
    assert "could not be opened as a Word document" in str(e.value)


def test_an_unreadable_store_is_set_aside_not_saved_over(tmp_path):
    p = _project(tmp_path)
    rn.path_for(p).write_text("{ not json", encoding="utf-8")
    assert rn.read(p) == {}                               # reading for the screen: nothing
    assert rn.path_for(p).read_text(encoding="utf-8") == "{ not json"
    plan = ri.plan(p, None, ri.read_file(_word_file(tmp_path)))
    assert ri.bring_in(p, None, plan) == 7
    aside = list(tmp_path.glob("Saga.readers.json.unreadable-*"))
    assert aside and aside[0].read_text(encoding="utf-8") == "{ not json"


def test_a_newer_apps_store_is_read_never_written(tmp_path):
    p = _project(tmp_path)
    rn.path_for(p).write_text(json.dumps({"format_version": 9, "manuscripts": {}}))
    plan = ri.plan(p, None, ri.read_file(_word_file(tmp_path)))
    assert ri.bring_in(p, None, plan) is None
    assert json.loads(rn.path_for(p).read_text())["format_version"] == 9


# ── On screen ──────────────────────────────────────────────────────────

def _editor(app, p, cid="c1"):
    from src.ui.manuscript_editor import ManuscriptEditor
    me = ManuscriptEditor()
    me.resize(1300, 800)
    me.set_project(p)
    me.load_manuscript(p.manuscript)
    me.open_chapter(cid)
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


def _frozen(monkeypatch):
    import src.models.project as model

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)


def _run(monkeypatch, answer=True, check=None):
    from src.ui import readers_ui as ui
    seen = []

    def run(dlg):
        seen.append(dlg)
        if check:
            check(dlg)
        return answer
    monkeypatch.setattr(ui, "run_dialog", run)
    return seen


def test_cancel_changes_nothing_byte_for_byte(app, tmp_path, monkeypatch):
    from src.ui import readers_ui as ui
    _frozen(monkeypatch)
    p = _project(tmp_path)
    path = _word_file(tmp_path)
    me = _editor(app, p)
    try:
        p.save_project(p.project_path)                    # one open-and-save first
        before = _files(tmp_path)

        def check(dlg):
            text = dlg.made.text()
            assert "Ana Ruiz (5)" in text and "Ben Ode (2)" in text
            assert "6 placed on their words · 1 on their chapter only" in text
            assert "4 tracked changes: 3 suggestions for the fix card" in text
            assert not dlg.reader.isVisible()             # a Word file names its readers
            assert dlg.ok_btn.isEnabled()
            assert "Chapter 1 “The Storm” · Ana Ruiz" in dlg.preview.toPlainText()
        seen = _run(monkeypatch, False, check)
        ce = me.current_chapter_editor
        assert ui.start(me, p, None, ce, path) is None and seen
        p.save_project(p.project_path)
        assert _files(tmp_path) == before
        assert not rn.path_for(p).exists()
        assert ce.editor.toPlainText() == ONE
    finally:
        _close(app, me)


def test_readers_in_the_feedback_tab_and_suggestions_on_the_fix_card(app, tmp_path,
                                                                     monkeypatch):
    from src.ui import readers_ui as ui
    p = _project(tmp_path)
    path = _word_file(tmp_path)
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        view = ce.readers_view
        ce._show_right_panel(ce.feedback_widget)
        app.processEvents()
        assert not view.section.isVisible() and not view.import_link.isVisible()   # nothing yet
        add = ce.feedback_one_way.readers.add_btn                # LF.5: importing is in Add ▾
        add.menu().aboutToShow.emit()
        assert add.isVisible() and any(a.text() == "Import readers' comments…" and a.isEnabled()
                                       for a in add.menu().actions())
        _run(monkeypatch)
        monkeypatch.setattr("src.ui.notify.done", lambda *a, **k: None)
        assert ui.start(me, p, None, ce, path) == 7
        app.processEvents()
        assert view.section.isVisible()
        assert "(3)" in view.section.header.text()        # this chapter: 2 comments, 1 change
        assert [n["reader"] for n in view.shown] == ["Ana Ruiz", "Ana Ruiz", "Ben Ode"]
        assert view.filter.isVisible() and view.filter.count() == 3
        assert "1 suggested change here" in view.actions.text()
        # Go to selects the words the comment is on.
        i = next(i for i, n in enumerate(view.shown) if n["text"] == "Lovely image. Keep it.")
        view._link(f"go:{i}")
        assert ce.editor.textCursor().selectedText() == "Mara watched the boats come in."
        # A reader's notes only.
        view.filter.setCurrentIndex(view.filter.findData("Ben Ode"))
        assert [n["text"] for n in view.shown] == ["Two verys?"]
        assert "Dismiss Ben Ode's notes…" in view.actions.text()
        # Dismiss them together: asked first; Cancel keeps them.
        asked = []
        monkeypatch.setattr(ui, "ask", lambda parent, title, text: asked.append(text) or False)
        view._link("dismiss-reader")
        assert asked and "Dismiss Ben Ode's 2 notes" in asked[0]
        assert all(not n.get("dismissed") for _c, n in rn.every_note(rn.read(p), None))
        monkeypatch.setattr(ui, "ask", lambda parent, title, text: True)
        view._link("dismiss-reader")
        gone = [n for _c, n in rn.every_note(rn.read(p), None) if n.get("dismissed")]
        assert {n["reader"] for n in gone} == {"Ben Ode"} and len(gone) == 2
        assert [n["reader"] for n in view.shown] == ["Ana Ruiz", "Ana Ruiz"]
        view._link("undo")
        assert not any(n.get("dismissed") for _c, n in rn.every_note(rn.read(p), None))
        # The suggestion on the fix card: the text changes only on Accept.
        assert ui.go_through(ce) == 1
        queue = ce.companion.queue
        card = queue.card
        assert card.fix is not None and card.fix.sentence == "Rain fell on the *old* pier all night."
        assert card.dismiss_btn.text() == "Decline"
        assert card.option_text() == "Rain fell on the pier all night."
        assert "Suggested by Ana Ruiz" in card.what.text()
        assert not card.more_btn.isVisible()             # Suggestions would ask a model
        assert ce.editor.toPlainText() == ONE
        card._accept()
        assert ce.editor.toPlainText() == ONE.replace("the *old* pier", "the pier")
        accepted = [n for n in rn.notes_for(rn.read(p), None, "c1") if n["kind"] == rn.CHANGE]
        assert accepted[0]["state"] == rn.ACCEPTED
        from src.data import check_outcomes as co
        assert "reader" not in co.counts(p)               # not a check: nothing counted
        ce.editor.undo()                                  # one undo step puts it back
        assert ce.editor.toPlainText() == ONE
        # Bring back, then Decline: remembered; the text stays.
        view.refresh()
        i = next(i for i, n in enumerate(view.shown) if n["kind"] == rn.CHANGE)
        view._link(f"back:{i}")
        assert ui.go_through(ce) == 1
        queue.dismiss()
        assert ce.editor.toPlainText() == ONE
        assert any(n.get("state") == rn.DECLINED for n in rn.notes_for(rn.read(p), None, "c1"))
        assert "Declined" in card.status.text()
        assert ui.go_through(ce) == 0                     # nothing left to decide here
    finally:
        _close(app, me)


def test_the_card_is_as_before_for_anything_else(app, tmp_path):
    p = _project(tmp_path)
    ri.bring_in(p, None, ri.plan(p, None, ri.read_file(_word_file(tmp_path))))
    me = _editor(app, p)
    try:
        ce = me.current_chapter_editor
        from src.ui import readers_ui as ui
        assert ui.go_through(ce) == 1
        card = ce.companion.queue.card
        tip = card.dismiss_btn.toolTip()
        assert card.dismiss_btn.text() == "Decline" and not card.more_btn.isVisible()
        ce.companion.queue.show_items("Spelling", [__import__("src.ai.readiness", fromlist=["x"])
                                                    .Item(start=0, end=4, text="Rain",
                                                          reason="A test.", kind="style")])
        assert card.dismiss_btn.text() == "Not a problem" and card.more_btn.isVisible()
        assert card.dismiss_btn.toolTip() != tip and "Not a problem" in \
            card.dismiss_btn.toolTip()
    finally:
        _close(app, me)


def test_readers_names_reach_no_model(app, tmp_path, monkeypatch):
    from src.ui import readers_ui as ui
    p = _project(tmp_path)
    me = _editor(app, p, "c2")
    try:
        ce = me.current_chapter_editor
        _run(monkeypatch)
        monkeypatch.setattr("src.ui.notify.done", lambda *a, **k: None)
        ui.start(me, p, None, ce, _word_file(tmp_path))
        # The card does not ask a model for rewrites of a reader's suggestion.
        from src.ui import companion_panel
        monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: True)
        from src.ai import companion
        monkeypatch.setattr(companion, "suggest_fix_options",
                            lambda *a, **k: pytest.fail("a model was asked"))
        assert ui.go_through(ce) == 2
        ce.companion.queue.skip()
        # "Which of these have I dealt with?" reads the writer's own entries only.
        prompts = []
        fw = ce.feedback_widget
        fw.set_ai_handler(lambda prompt, _m: prompts.append(prompt) or "ok")
        fw._add_feedback_entry()
        fw._entry_widgets[0]["editor"].setPlainText("My own note on pacing.")
        fw._run_analysis()
        import time
        for _ in range(50):
            app.processEvents()
            if prompts:
                break
            time.sleep(0.02)
        assert prompts and "My own note on pacing." in prompts[0]
        assert "Ana Ruiz" not in prompts[0] and "Ben Ode" not in prompts[0]
    finally:
        _close(app, me)
    # Only these read the readers' file: nothing that builds a prompt or an export.
    root = Path(__file__).resolve().parent.parent
    users = sorted(str(f.relative_to(root)) for f in (root / "src").rglob("*.py")
                   if "reader_notes" in f.read_text(encoding="utf-8")
                   or "readers_ui" in f.read_text(encoding="utf-8"))
    # A.5: src/data/private_terms.py lists the readers' names only so
    # src/ai/privacy.py can take them OUT of what is sent. SP.17:
    # src/ui/spare_editor.py asks readers_ui._closed() only, whether the
    # readers' section is shut (a setting), so a spare is built to match.
    assert users == ["src/data/chapter_move.py", "src/data/private_terms.py",
                     "src/data/reader_import.py",
                     "src/ui/feedback_sources.py",
                     "src/ui/main_window.py", "src/ui/next_fixes.py", "src/ui/readers_ui.py",
                     "src/ui/spare_editor.py"]
    spare = (root / "src/ui/spare_editor.py").read_text(encoding="utf-8")
    assert "reader_notes" not in spare and re.findall(r"readers_ui\.\w+", spare) == [
        "readers_ui._closed"]


def test_the_file_menu_entry(app):
    from PyQt6.QtWidgets import QMainWindow, QMenu
    from src.ui import readers_ui as ui
    mw = QMainWindow()
    menu = QMenu(mw)
    act = ui.add_to_file_menu(mw, menu)
    assert menu.actions() == [act] and act.text() == ui.ENTRY
    mw.current_project = None
    act.trigger()                                         # no project: nothing happens
    mw.deleteLater()


def test_an_unsaved_project_is_told_to_save_first(app, tmp_path, monkeypatch):
    from src.ui import readers_ui as ui
    p = _project(tmp_path, save=False)
    p.project_path = ""
    said = []
    monkeypatch.setattr(ui, "tell", lambda parent, text: said.append(text))
    assert ui.start(None, p, None, None, _word_file(tmp_path)) is None
    assert said == [ui.UNSAVED]


def test_a_moved_chapter_takes_its_notes(tmp_path):
    from src.data.chapter_move import move_entries
    p = _project(tmp_path)
    ri.bring_in(p, None, ri.plan(p, None, ri.read_file(_word_file(tmp_path))))
    data = rn.load(p)
    assert move_entries(data, [("main", "c2", "nov1", "c2")])
    assert rn.notes_for(data, "nov1", "c2") and not rn.notes_for(data, None, "c2")
    assert data["imports"]                                # untouched


def test_the_safety_check_counts_without_names(tmp_path):
    import importlib.util
    root = Path(__file__).resolve().parent.parent
    spec = importlib.util.spec_from_file_location("cps", root / "scripts" /
                                                  "check_project_safety.py")
    cps = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cps)
    p = _project(tmp_path)
    ri.bring_in(p, None, ri.plan(p, None, ri.read_file(_word_file(tmp_path))))
    lines, problems = cps.check_side_files(p, {}, {}, Path(p.project_path).parent)
    line = next(x for x in lines if x.startswith("readers.json"))
    assert line == ("readers.json: 1 import(s); 7 note(s) from 2 reader(s) (3 suggested "
                    "change(s), 0 accepted, 0 declined)")
    assert not problems and "Ana" not in " ".join(lines)


# ── Rule 11: nothing changes until it is used ──────────────────────────

@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_a_project_of_each_kind_is_unchanged_byte_for_byte(app, tmp_path, kind, monkeypatch):
    _frozen(monkeypatch)
    p = _project(tmp_path, kind)
    path = p.project_path

    def round_trip():
        q = WriterProject.load_project(path)
        pk.set_current(q)
        me = _editor(app, q)
        ce = me.current_chapter_editor
        ce._show_right_panel(ce.feedback_widget)
        app.processEvents()
        ce.readers_view.refresh()
        assert not ce.readers_view.section.isVisible()
        _close(app, me)
        q.save_project(path)
        pk.set_current(None)
    round_trip()
    before = _files(tmp_path)
    round_trip()
    assert _files(tmp_path) == before
    assert not any(k.endswith(".readers.json") for k in before)


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    _frozen(monkeypatch)
    d, path = _v1_project_dir()
    try:
        def round_trip():
            q = WriterProject.load_project(str(path))
            pk.set_current(q)
            me = _editor(app, q, q.manuscript.chapters[0].id)
            ce = me.current_chapter_editor
            ce._show_right_panel(ce.feedback_widget)
            app.processEvents()
            _close(app, me)
            q.save_project(str(path))
            return q
        round_trip()
        first = path.read_bytes()
        chapters = {f: f.read_bytes() for f in d.rglob("*.md")}
        q = round_trip()
        assert path.read_bytes() == first
        assert {f: f.read_bytes() for f in d.rglob("*.md")} == chapters
        assert not rn.path_for(q).exists()
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_chapter_words_romans_and_lines_that_only_look_like_them(tmp_path):
    p = _project(tmp_path, "video_series")
    path = tmp_path / "n.txt"
    path.write_text("Ep. 2: who is Tobin?\nChapter II: slow\nPart did not land for me.\n"
                    "Video 1 - “very, very cold” is a lot\n", encoding="utf-8")
    plan = ri.plan(p, None, ri.read_file(str(path), ["video"]), reader="Eve")
    got = [(c, n["place"], n["text"]) for c, n in plan.notes]
    assert ("c2", "chapter", "who is Tobin?") in got
    assert ("c2", "chapter", "slow") in got
    assert (None, "", "Part did not land for me.") in got
    assert ("c1", "words", "“very, very cold” is a lot") in got


def test_a_novellas_comments_are_kept_for_that_manuscript(tmp_path):
    p = _project(tmp_path, save=False)
    sp = p.create_subproject("Ash Road")
    sp.manuscript.chapters = [Chapter(id="n1", number=1, title="Low Tide",
                                      content="Tobin burned the letter in the stove. "
                                              "Nobody saw him do it.")]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    plan = ri.plan(p, sp.id, ri.read_file(_word_file(tmp_path)))
    assert {c for c, _n in plan.notes} == {"n1", None}
    assert ri.bring_in(p, sp.id, plan) == len(plan.notes)
    data = rn.read(p)
    assert rn.notes_for(data, sp.id, "n1") and not rn.every_note(data, None)
