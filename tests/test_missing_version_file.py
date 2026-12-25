"""LF.23b: a chapter whose version in use has lost its file says so, and nothing
is saved in that version's place until the writer types or chooses one (rule 15).
Invented text, in ``tmp_path``; the page, the window and Earlier versions are the
app's own."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PyQt6.QtWidgets import QInputDialog, QMessageBox  # noqa: E402

from src.models import project_kind as pk  # noqa: E402
from src.models.project import Chapter, Manuscript, WriterProject  # noqa: E402
from src.ui.revision_dialog import RevisionDialog  # noqa: E402
from test_left_off_feedback import (  # noqa: E402,F401
    _done, _editor, _settle, app, fresh_session, no_languagetool)
from test_read_cache import main_window  # noqa: E402,F401  (a window on a scratch home)

#: A blank line, a tab, a space that does not break and an end of spaces: the page gives some back changed.
WORDS = ("The first way in.\n\nMara waited.", "The second way,\u00a0with\ta lamp — née Ødegård.  \n",
         "The third way in, by the pier, and the longest of them all.")
NEXT = "Another part."
BAD = b"\xff\xfe\x00 not words"


def _gone(path):
    path.unlink()


def _unreadable(path):
    path.write_bytes(BAD)


HARMS = pytest.mark.parametrize("harm", (_gone, _unreadable))


def _made(tmp_path, where="main", words=WORDS, kind="novel"):
    """A project saved and opened twice, so that a save changes nothing. Its
    first chapter has a version for each of ``words``; the last is in use."""
    path = str(tmp_path / "Saga.writerproj")
    p = WriterProject(name="Saga", manuscript=Manuscript(title="Main Manuscript"), project_kind=kind)
    if where == "novella":
        p.manuscript.chapters = [Chapter(id="m1", number=1, title="Other", content="Main words.")]
        p.save_project(path)
        p.activate_subproject(p.create_subproject("Side").id)
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="The Pier", content=words[0]),
                             Chapter(id="c2", number=2, title="The Storm", content=NEXT)]
    p.save_project(path)
    one = p.manuscript.chapters[0]
    for text in words[1:]:
        one.content = text
        one.add_revision(project_dir=tmp_path)
    p.save_project(path)
    return p


@pytest.fixture
def told(monkeypatch):
    """What each box said, and the answers to those that ask."""
    out = []

    def shown(box):
        out.append(f"{box.windowTitle()}\n{box.text()}\n{box.informativeText()}")
    monkeypatch.setattr(QMessageBox, "open", shown)
    for name in ("information", "warning", "critical"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(lambda *a, **k: out.append(a[2])))
    monkeypatch.setattr(QMessageBox, "question",
                        staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
    monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("My note", True)))
    return out


@pytest.fixture
def write(app, tmp_path, told):  # noqa: F811
    """The Write screen with the project just opened from its file, at the first chapter."""
    windows = []

    def make(where="main"):
        p = WriterProject.load_project(str(tmp_path / "Saga.writerproj"))
        if where == "novella":
            p.activate_subproject(p.subprojects[0].id)
        pk.set_current(p)
        me = _editor(app, p, session=False)
        me.open_chapter("c1")
        _settle(app)
        windows.append(me)
        return me
    yield make
    for w in windows:
        _done(app, w)
    pk.set_current(None)


def _left_by_write(tmp_path, write, where="main", words=WORDS):
    """A project saved by the Write screen, so that what Write itself puts in the project file is
    there; its first chapter's version in use, as a file."""
    _made(tmp_path, where, words)
    me = write(where)
    _save(me)
    return tmp_path / me.manuscript.chapters[0].revisions[-1].file_path


def _harmed(tmp_path, harm=_gone, where="main", words=WORDS, kind="novel"):
    """The project with the file of its first chapter's version in use harmed:
    that file."""
    p = _made(tmp_path, where, words, kind)
    path = tmp_path / p.manuscript.chapters[0].revisions[-1].file_path
    harm(path)
    return path


def _words(tmp_path):
    """Every file with the writer's words, and the project's own files as they are but for the
    moment of the save."""
    out = {f.relative_to(tmp_path).as_posix(): f.read_bytes() for f in tmp_path.rglob("*.md")}
    for f in [*tmp_path.glob("*.writerproj"), *tmp_path.rglob("subproject.json")]:
        text = f.read_text(encoding="utf-8")
        out[f.name] = re.sub(r'(?m)^  "updated_at": ".*",?$', "", text)
    return out


def _files(folder):
    """What is in a chapter's folder, without the copies a save makes of what it writes over."""
    return {f.name: f.read_bytes() for f in folder.iterdir() if not f.name.startswith("backup_")}


def _page(me):
    return me.current_chapter_editor.editor.toPlainText()


def _shows(me, words):
    return _page(me) == words.replace("\u00a0", " ")


def _type(me, words):
    c = me.current_chapter_editor.editor.textCursor()
    c.movePosition(c.MoveOperation.End)
    c.insertText(words)


def _save(me):
    me.current_chapter_editor.save_to_model()
    me.project.save_project(me.project.project_path)


def _go(app, me, cid):  # noqa: F811
    me.open_chapter(cid)
    _settle(app)


# ── The writer is told ─────────────────────────────────────────────────

@HARMS
@pytest.mark.parametrize("where", ("main", "novella"))
def test_it_is_said_when_the_chapter_opens(harm, where, write, told, tmp_path, app):  # noqa: F811
    path = _harmed(tmp_path, harm, where)
    me = write(where)
    assert _shows(me, WORDS[1])
    assert len(told) == 1
    for part in ("Version #3", "Version #2", "The Pier", path.relative_to(tmp_path).as_posix(),
                 "Earlier versions", "is missing" if harm is _gone else "cannot be read"):
        assert part in told[0]
    # Once for each opening, and not for a chapter whose files are there.
    _go(app, me, "c2")
    assert len(told) == 1
    _go(app, me, "c1")
    assert len(told) == 2 and told[1] == told[0]


def test_it_is_said_in_the_kinds_words(write, told, tmp_path):
    path = _harmed(tmp_path, kind="podcast")
    write()
    said = told[0].replace(path.relative_to(tmp_path).as_posix(), "")
    assert "episode" in said.lower() and "chapter" not in said.lower()


@HARMS
def test_no_other_version_has_words(harm, write, told, tmp_path, app):  # noqa: F811
    harm(_left_by_write(tmp_path, write, words=("", "The only words.")))
    before = _words(tmp_path)
    me = write()
    assert _page(me) == "" and len(told) == 1 and "the page is empty" in told[0]
    _save(me)
    me.memory_manager.cache.put("c1", "Words the list kept.")       # never put on the page as if they were its own
    _go(app, me, "c2")
    _go(app, me, "c1")
    _save(me)
    assert _page(me) == "" and _words(tmp_path) == before


# ── Nothing is saved while it is untouched ─────────────────────────────

@HARMS
@pytest.mark.parametrize("where", ("main", "novella"))
def test_no_way_of_saving_writes_it(harm, where, write, tmp_path, app):  # noqa: F811
    harm(_left_by_write(tmp_path, write, where))
    before = _words(tmp_path)
    me = write(where)
    for _ in range(2):
        _save(me)
        _go(app, me, "c2")
        me.project.save_project(me.project.project_path)
        _go(app, me, "c1")
    assert _words(tmp_path) == before


@HARMS
def test_nor_do_the_windows_own_saves(harm, main_window, told, tmp_path, app, monkeypatch):  # noqa: F811
    from src.ui import leaving
    win = main_window
    _made(tmp_path)

    def show():
        win.current_project = WriterProject.load_project(str(tmp_path / "Saga.writerproj"))
        win._load_project_into_ui()
        assert win.manuscript_editor.open_chapter("c1")
        _settle(app)
    show()
    assert win._save_project()
    harm(tmp_path / win.current_project.manuscript.chapters[0].revisions[-1].file_path)
    before = _words(tmp_path)
    told.clear()
    show()
    assert len([t for t in told if "Version #3" in t]) == 1 and _shows(win.manuscript_editor, WORDS[1])
    monkeypatch.setattr(leaving, "ask", lambda *a, **k: leaving.GO_ON)
    assert win._save_project()                                      # Save
    win._auto_save_project()                                        # by itself
    _go(app, win.manuscript_editor, "c2")                           # going to another chapter
    _go(app, win.manuscript_editor, "c1")
    assert leaving.saved(win)                                       # Save, on closing
    assert _words(tmp_path) == before


@HARMS
def test_a_copy_saved_elsewhere_has_the_words_shown(harm, write, tmp_path):
    """Save As writes the versions in memory: the ones on the page go under their own number."""
    _harmed(tmp_path, harm)
    me = write()
    other = tmp_path / "copy"
    other.mkdir()
    me.current_chapter_editor.save_to_model()
    me.project.save_project(str(other / "Saga.writerproj"))
    kept = {f.name: f.read_text(encoding="utf-8") for f in (other / "chapters/chapter_001").iterdir()}
    assert kept == {"revision_002.md": WORDS[1]}
    again = WriterProject.load_project(str(other / "Saga.writerproj"))
    assert again.manuscript.chapters[0].content == WORDS[1]


# ── Then the writer types, or chooses ──────────────────────────────────

def test_typed_words_are_saved_as_the_missing_version(write, told, tmp_path, app):  # noqa: F811
    path = _harmed(tmp_path)
    before = _words(tmp_path)
    me = write()
    _save(me)
    _type(me, " And on.")
    _save(me)
    after = _words(tmp_path)
    assert path.read_text(encoding="utf-8") == _page(me) and _page(me).endswith(" And on.")
    assert {k: v for k, v in after.items() if k in before and k.endswith(".md")} == {
        k: v for k, v in before.items() if k.endswith(".md")}
    one = me.project.manuscript.chapters[0]
    assert (one.active_revision_number, len(one.revisions)) == (3, 3)
    # From here it is a chapter like another: what it said at first can be typed again and is saved.
    me.current_chapter_editor.editor.setPlainText(WORDS[1])
    _save(me)
    assert path.read_text(encoding="utf-8") == _page(me)
    told.clear()
    _go(app, me, "c2")
    _go(app, me, "c1")
    assert told == []


@pytest.mark.parametrize("harm, came_back", ((_unreadable, None), (_gone, WORDS[2])))
def test_typed_words_never_go_over_a_file_that_is_there(harm, came_back, write, tmp_path):
    """One that cannot be read, or that came back while the page was open."""
    path = _harmed(tmp_path, harm)
    stray = path.with_name("revision_004.md")
    me = write()
    if came_back:
        path.write_text(came_back, encoding="utf-8")
    stray.write_text("   ", encoding="utf-8")                       # a file no version names
    there = {f: f.read_bytes() for f in path.parent.iterdir()}
    _type(me, " And on.")
    _save(me)
    _type(me, " And on.")
    _save(me)
    one = WriterProject.load_project(me.project.project_path).manuscript.chapters[0]
    assert [r.revision_number for r in one.revisions] == [1, 2, 3, 5]
    assert one.active_revision_number == 5 and one.content == _page(me)
    assert _page(me).endswith(" And on. And on.")
    assert {f: f.read_bytes() for f in there} == there
    if came_back:
        assert one.load_revision_content(tmp_path, 3) == came_back


def _versions(monkeypatch, me, press):
    monkeypatch.setattr(RevisionDialog, "exec", lambda self: press(self))
    me._view_revisions_from_context()


def _choose(dlg, number):
    for row in range(dlg.revision_list.count()):
        if dlg.revision_list.item(row).data(256) == number:
            dlg.revision_list.setCurrentRow(row)


@HARMS
def test_a_version_chosen_in_earlier_versions(harm, write, tmp_path, monkeypatch):
    path = _harmed(tmp_path, harm)
    there = {f: f.read_bytes() for f in path.parent.iterdir()}
    me = write()

    def press(dlg):
        _choose(dlg, 3)                                             # its row: empty beside, and no error
        assert dlg.left_pane.toPlainText() == ""
        _choose(dlg, 1)
        dlg._restore_selected()
    _versions(monkeypatch, me, press)
    assert _shows(me, WORDS[0])
    _type(me, " And on.")
    _save(me)
    one = me.project.manuscript.chapters[0]
    assert one.active_revision_number == 1
    assert (tmp_path / one.revisions[0].file_path).read_text(encoding="utf-8") == _page(me)
    if harm is _gone:
        assert not path.exists()
    assert {f: f.read_bytes() for f in there if f.name != "revision_001.md"} == {
        f: b for f, b in there.items() if f.name != "revision_001.md"}


@HARMS
@pytest.mark.parametrize("press", ("_restore_selected", "_promote_selected"))
def test_one_that_cannot_be_read_cannot_be_gone_back_to(harm, press, write, told, tmp_path, monkeypatch):
    """The page was emptied, and the next save made that the version's words."""
    _harmed(tmp_path, harm)
    me = write()

    def first(dlg):
        _choose(dlg, 1)
        dlg._restore_selected()
    _versions(monkeypatch, me, first)
    _save(me)
    before = _words(tmp_path)
    told.clear()

    def then(dlg):
        _choose(dlg, 3)
        getattr(dlg, press)()
    _versions(monkeypatch, me, then)
    assert len(told) == 1 and "Version #3" in told[0] and "Nothing was changed" in told[0]
    _save(me)
    assert _shows(me, WORDS[0]) and _words(tmp_path) == before


@HARMS
def test_a_new_blank_version(harm, write, told, tmp_path, app):  # noqa: F811
    """The words on the page are kept in the version they are from."""
    path = _harmed(tmp_path, harm)
    there = _files(path.parent)
    me = write()
    told.clear()
    me._new_revision_from_context()
    _type(me, "A new start.")
    _save(me)
    one = me.project.manuscript.chapters[0]
    assert told == [] or "could not" not in told[0]
    assert (one.active_revision_number, one.revisions[-1].parent_revision_number) == (4, 2)
    now = _files(path.parent)
    assert now.pop("revision_004.md") == b"A new start." and now == there


@HARMS
def test_the_ais_draft_made_main(harm, write, tmp_path):
    from src.ai import revise_draft
    path = _harmed(tmp_path, harm)
    there = _files(path.parent)
    me = write()
    one = me.project.manuscript.chapters[0]
    one.add_revision(content="The AI's words.", project_dir=tmp_path)
    number, one.active_revision_number = one.active_revision_number, 3
    assert revise_draft.make_main(one, number, _page(me), tmp_path) == 3
    me.project.save_project(me.project.project_path)
    now = _files(path.parent)
    assert now.pop("revision_004.md") == b"The AI's words." and now == there


@HARMS
def test_the_chapter_can_still_be_deleted(harm, write, tmp_path):
    path = _harmed(tmp_path, harm)
    there = {f.name: f.read_bytes() for f in path.parent.iterdir()}
    me = write()
    from src.ui import chapter_order
    chapter_order._write_typed(me.manuscript.chapters, tmp_path)
    assert {f.name: f.read_bytes() for f in path.parent.iterdir()} == there


def test_a_file_no_version_names_is_not_written_over(write, told, tmp_path):
    """The project file can be older than the folder: its words are shown, and a
    version saved then gets a number no file has."""
    path = _harmed(tmp_path)
    stray = path.with_name("revision_005.md")
    stray.write_text("Newer words.", encoding="utf-8")
    me = write()
    assert _page(me) == "Newer words." and "the file revision_005.md" in told[0]
    me.current_chapter_editor._save_revision()
    _type(me, " And on.")
    _save(me)
    one = me.project.manuscript.chapters[0]
    assert [r.revision_number for r in one.revisions] == [1, 2, 3, 6] and one.active_revision_number == 6
    assert stray.read_text(encoding="utf-8") == "Newer words." and not path.exists()
    assert path.with_name("revision_006.md").read_text(encoding="utf-8") == "Newer words. And on."


@pytest.mark.skipif(not hasattr(os, "geteuid") or os.geteuid() == 0, reason="needs a file its owner cannot read")
def test_a_file_that_is_locked(tmp_path):
    path = _harmed(tmp_path, lambda f: f.chmod(0))
    p = WriterProject.load_project(str(tmp_path / "Saga.writerproj"))
    one = p.manuscript.chapters[0]
    assert one.content == WORDS[1]
    one.content += "And on."
    p.save_project(p.project_path)
    path.chmod(0o600)
    assert path.read_text(encoding="utf-8") == WORDS[2]
    assert path.with_name("revision_004.md").read_text(encoding="utf-8") == WORDS[1] + "And on."


# ── The file comes back ────────────────────────────────────────────────

@HARMS
def test_the_file_put_back_and_the_chapter_opened_again(harm, write, told, tmp_path, app):  # noqa: F811
    path = _harmed(tmp_path, harm)
    me = write()
    _go(app, me, "c2")
    told.clear()
    path.write_text(WORDS[2], encoding="utf-8")
    _save(me)
    assert path.read_text(encoding="utf-8") == WORDS[2]
    _go(app, me, "c1")
    assert _shows(me, WORDS[2]) and told == []
    _type(me, " And on.")
    _save(me)
    one = me.project.manuscript.chapters[0]
    assert (one.active_revision_number, len(one.revisions)) == (3, 3)
    assert path.read_text(encoding="utf-8") == _page(me)


# ── A draft, and a chapter whose files are all there ───────────────────

def test_a_saved_draft_says_nothing(write, told, tmp_path, app):  # noqa: F811
    """Its words are in the project file."""
    _harmed(tmp_path)
    me = write()
    d = me.project.create_draft_from_current("Try")
    told.clear()
    me.switch_to_draft(d)
    _settle(app)
    assert told == [] and _shows(me, WORDS[1])
    _type(me, " And on.")
    me.current_chapter_editor.save_to_model()
    assert d.chapters[0].content == _page(me)


def test_a_chapter_with_its_files_is_as_before(write, told, tmp_path, app):  # noqa: F811
    _made(tmp_path)
    me = write()
    _save(me)
    text = (tmp_path / "Saga.writerproj").read_text(encoding="utf-8")
    before = _words(tmp_path)
    assert "stand_in" not in text and set(json.loads(text)["manuscript"]["chapters"][0]) == set(
        Chapter.model_fields)
    _go(app, me, "c2")
    _go(app, me, "c1")
    _save(me)
    assert told == [] and _words(tmp_path) == before
    _type(me, " And on.")
    _save(me)
    one = me.project.manuscript.chapters[0]
    assert (tmp_path / one.revisions[2].file_path).read_text(encoding="utf-8") == WORDS[2] + " And on."
    assert (one.active_revision_number, len(one.revisions)) == (3, 3)
