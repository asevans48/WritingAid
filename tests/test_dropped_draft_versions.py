"""LF.18: a dropped draft's versions go to the chapter each came from, and those
of a chapter that came from none are kept in the project's ``_deleted`` folder
(rule 15). Nothing is guessed, written over or lost, and nothing new is stored.

Invented text, in ``tmp_path``; the page and the window are the app's own."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PyQt6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QLabel  # noqa: E402

from src.models.project import Chapter, WriterProject  # noqa: E402
from src.ui.kind_words import kid, kids  # noqa: E402
from test_blank_version import app, fresh_session, no_languagetool, opened, said  # noqa: E402,F401
from test_saved_draft_folders import _files, _fill, _made, _open, _row, _to_first, yes  # noqa: E402,F401

NEW = "Typed in the draft.\n\n  *Voss*, née Ødegård 🙂  "


@pytest.fixture
def window(monkeypatch):
    """The window that asks: what it said, answered with ``window.keep``
    (None: Cancel)."""
    class Window:
        keep, words, box, can = True, "", "", True

    def answer(dlg):
        box = kid(dlg, QCheckBox)
        if Window.keep is not None:
            box.setChecked(Window.keep)
        Window.box = box.text()
        Window.words = "\n".join(label.text() for label in kids(dlg, QLabel) if not label.isHidden())
        Window.can = kid(dlg, QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).isEnabled()
        code = QDialog.DialogCode
        return code.Rejected if Window.keep is None else code.Accepted
    monkeypatch.setattr(QDialog, "exec", answer)
    return Window


def _held(chapter, home):
    """Each version's words, as the disk has them."""
    return [chapter.load_revision_content(home, r.revision_number) for r in chapter.revisions]


def _own(i):
    return [f"main{i}, first words.", f"main{i}, second words."]


def _drafts(i):
    return [f"main{i}, first words.", f"The draft's own words, {i}."]


def _kept(home):
    """What the ``_deleted`` folder holds of a dropped draft: path below its one
    folder -> text. The draft itself is there too, whole (LF.25): ``_whole``. A
    chapter deleted by itself has a folder of its own (LF.24)."""
    folders = list((home / "_deleted").glob("*draft_*"))
    if not folders:
        return {}
    (folder,) = folders
    return {f.relative_to(folder).as_posix(): f.read_text(encoding="utf-8")
            for f in folder.rglob("*") if f.is_file() and f.name != "deleted.json"}


def _whole(home):
    """The record of the one draft that was dropped, and the files that are not in its folder."""
    (record,) = (home / "_deleted").glob("*draft_*/deleted.json")
    folder = record.parent.relative_to(home).as_posix() + "/"
    return json.loads(record.read_text()), {k: v for k, v in _files(home).items() if not k.startswith(folder)}


def _versions(home):
    return [f for f in home.rglob("revision_*.md")]


def _stood(before, home):
    """No file that was there has gone or changed."""
    now = _files(home)
    assert {k: now.get(k) for k in before} == before


def _changed_draft(me):
    """Chapter 3 moved to the front, chapter 2 deleted, one added with words."""
    _to_first(me)
    _row(me, 2)
    me._remove_chapter()
    _row(me, 1)
    me._insert_chapter()
    assert [c.title for c in me.manuscript.chapters] == ["draft 3", "My note", "draft 1"]
    _row(me, 1)
    me.current_chapter_editor.editor.setPlainText(NEW)            # typed, and not saved


def test_each_version_goes_to_the_chapter_it_came_from(opened, yes, window, tmp_path):  # noqa: F811
    p, d = _made(tmp_path)
    me = _open(opened, p)
    me.switch_to_draft(d)
    _changed_draft(me)
    before, count = _files(tmp_path), len(_versions(tmp_path))
    me._drop_current_draft()
    again = WriterProject.load_project(p.project_path)
    assert p.drafts == [] == again.drafts and me._active_draft is None
    for project in (p, again):
        one, two, three = project.manuscript.chapters
        assert _held(one, tmp_path) == _own(1) + _drafts(1)
        assert _held(two, tmp_path) == _own(2)                    # its copy was deleted in the draft
        assert _held(three, tmp_path) == _own(3) + _drafts(3)
        assert [r.revision_number for r in one.revisions] == [1, 2, 3, 4]
        assert [c.content for c in (one, two, three)] == [f"main{i}, second words." for i in (1, 2, 3)]
    assert _kept(tmp_path) == {"chapter_002/revision_001.md": NEW}
    _stood(before, tmp_path)
    assert len(_versions(tmp_path)) == count + 5                  # two, two and one: none lost
    # The window said so first.
    known, unknown = "Chapter 1 “draft 3” → chapter 3 “main 3”", "Chapter 2 “My note”"
    assert known in window.words and "Chapter 3 “draft 1” → chapter 1 “main 1”" in window.words
    assert unknown in window.words and unknown + " →" not in window.words
    assert "“_deleted” folder" in window.words


def test_a_main_chapter_moved_since_is_still_the_one(opened, yes, window, tmp_path):  # noqa: F811
    p, d = _made(tmp_path)
    me = _open(opened, p)
    _to_first(me)                                                 # main: 3, 1, 2
    me.switch_to_draft(d)
    before = len(_versions(tmp_path))
    me._drop_current_draft()
    again = WriterProject.load_project(p.project_path)
    assert [c.title for c in again.manuscript.chapters] == ["main 3", "main 1", "main 2"]
    for c in again.manuscript.chapters:
        i = int(c.title[-1])
        assert _held(c, tmp_path) == _own(i) + _drafts(i)
    assert len(_versions(tmp_path)) == before + 6 and _kept(tmp_path) == {}


def test_a_main_chapter_deleted_since_nothing_is_guessed(opened, yes, window, tmp_path):  # noqa: F811
    """By number, chapter 1's went to chapter 2 and chapter 3's were lost."""
    p, d = _made(tmp_path)
    p.manuscript.chapters[0].delete_folder(tmp_path)
    del p.manuscript.chapters[0]
    p.save_project(p.project_path)
    p = WriterProject.load_project(p.project_path)
    (gone,) = (tmp_path / "_deleted").iterdir()
    me = _open(opened, p)
    me.switch_to_draft(p.drafts[0])
    before = _files(tmp_path)
    me._drop_current_draft()
    two, three = WriterProject.load_project(p.project_path).manuscript.chapters
    assert _held(two, tmp_path) == _own(2) + _drafts(2)
    assert _held(three, tmp_path) == _own(3) + _drafts(3)
    (kept,) = [f for f in (tmp_path / "_deleted").iterdir() if f != gone]
    assert [f.read_text() for f in sorted(kept.rglob("*.md"))] == _drafts(1)
    assert "Chapter 1 “draft 1”\n" in window.words + "\n"
    _stood(before, tmp_path)


def _nothing_shared(p):
    for c in p.drafts[0].chapters:
        c.created_at = c.created_at.replace(year=1999)


def _all_the_same(p):
    for c in p.manuscript.chapters + p.drafts[0].chapters:
        c.created_at = p.created_at


def _two_of_one(p):
    """Two in the draft say they came from the one chapter."""
    p.drafts[0].chapters[1].created_at = p.drafts[0].chapters[0].created_at


@pytest.mark.parametrize("make, homeless", ((_nothing_shared, (1, 2, 3)), (_all_the_same, (1, 2, 3)),
                                            (_two_of_one, (1, 2))), ids=lambda x: getattr(x, "__name__", ""))
def test_what_cannot_be_told_is_not_guessed(make, homeless, opened, yes, window, tmp_path):  # noqa: F811
    p, d = _made(tmp_path)
    make(p)
    me = _open(opened, p)
    me.switch_to_draft(d)
    me._drop_current_draft()
    for i, c in enumerate(WriterProject.load_project(p.project_path).manuscript.chapters, 1):
        assert _held(c, tmp_path) == _own(i) + ([] if i in homeless else _drafts(i))
    assert _kept(tmp_path) == {f"chapter_{i:03d}/revision_{n:03d}.md": words
                               for i in homeless for n, words in enumerate(_drafts(i), 1)}
    for i in homeless:
        assert f"Chapter {i} “draft {i}”" in window.words


def test_a_draft_of_a_draft_and_a_chapter_moved_to_a_novella(opened, yes, window, tmp_path):  # noqa: F811
    from src.data.chapter_move import move_chapters
    p, d = _made(tmp_path)
    second = p.create_draft_from_current("Third try", source=d)
    side = p.subprojects[0]
    move_chapters(p, [(None, "main2")], side.id, 0, project_file=p.project_path)
    me = _open(opened, p)
    me.switch_to_draft(second)
    me._drop_current_draft()
    again = WriterProject.load_project(p.project_path)
    moved = next(c for _s, c in again.all_chapters() if c.title == "main 2")
    assert _held(moved, tmp_path) == _own(2) + _drafts(2)
    assert [x.name for x in again.drafts] == ["Second try"]
    assert "chapter 1 “main 2” in “Side”" in window.words


def test_the_box_not_ticked_they_go_with_the_draft(opened, yes, window, said, tmp_path):  # noqa: F811
    p, d = _made(tmp_path)
    me = _open(opened, p)
    me.switch_to_draft(d)
    window.keep, before, was = False, _files(tmp_path), d.model_dump(mode="json")
    me._drop_current_draft()
    kept, files = _whole(tmp_path)
    assert p.drafts == [] and files == before and kept["whole"]["chapters"] == was["chapters"]
    assert "→" not in window.words and "go with the draft" in window.words
    assert "with it" in said[-1]


def test_cancel_changes_nothing(opened, yes, window, tmp_path):  # noqa: F811
    p, d = _made(tmp_path)
    me = _open(opened, p)
    me.switch_to_draft(d)
    window.keep, before = None, _files(tmp_path)
    me._drop_current_draft()
    assert p.drafts == [d] and me._active_draft is d and _files(tmp_path) == before


@pytest.mark.parametrize("where", ("main", "novella"))
def test_a_draft_never_reordered_is_dropped_as_before(where, tmp_path):
    """Every version, its number, its label and its note are what they were."""
    p, d = _made(tmp_path, where)
    d.chapters[0].content = "Typed since its last version."
    assert p.delete_draft(d.id, preserve_chapter_revisions=True) and p.drafts == []
    name = "main" if where == "main" else "side"
    one = p.manuscript.chapters[0]
    assert [(r.revision_number, r.content, r.label, r.notes, r.is_original) for r in one.revisions[2:]] == [
        (3, f"{name}1, first words.", "from 'Second try'",
         f"{d.chapters[0].revisions[0].notes}\n[merged from draft 'Second try' (rev 1)]", False),
        (4, "The draft's own words, 1.", "from 'Second try'",
         "Second\n[merged from draft 'Second try' (rev 2)]", False),
        (5, "Typed since its last version.", "from 'Second try'",
         "Current content of draft 'Second try' at time of deletion\n"
         "[merged from draft 'Second try' (rev 0)]", False)]
    assert [len(c.revisions) for c in p.manuscript.chapters] == [5, 4, 4]
    assert one.active_revision_number == 2 and _kept(tmp_path) == {} and _whole(tmp_path)[0]["went_home"] == 3


def test_a_name_taken_on_the_disk_gets_the_next(opened, yes, window, tmp_path):  # noqa: F811
    """A file no version names, at the next number: it stood, and the draft's
    words were never written."""
    p, d = _made(tmp_path)
    stray = tmp_path / p.manuscript.chapters[0].folder_path / "revision_003.md"
    stray.write_text("Nobody's words.")
    me = _open(opened, p)
    me.switch_to_draft(d)
    me._drop_current_draft()
    one = WriterProject.load_project(p.project_path).manuscript.chapters[0]
    assert stray.read_text() == "Nobody's words."
    assert [r.revision_number for r in one.revisions] == [1, 2, 4, 5]
    assert _held(one, tmp_path) == _own(1) + _drafts(1)


def test_the_disk_refuses_the_kept_ones_and_nothing_is_dropped(opened, yes, window, tmp_path,  # noqa: F811
                                                               monkeypatch):
    from src.data import safe_store
    p, d = _made(tmp_path)
    me = _open(opened, p)
    me.switch_to_draft(d)
    _changed_draft(me)
    me.get_manuscript()
    p.save_project(p.project_path)
    before, revs = _files(tmp_path), [len(c.revisions) for c in p.manuscript.chapters]
    real = safe_store.write_text

    def refuse(path, *a, **k):
        if "_deleted" in str(path):
            raise OSError(28, "No space left on device")
        return real(path, *a, **k)
    monkeypatch.setattr(safe_store, "write_text", refuse)
    me._drop_current_draft()
    assert p.drafts == [d] and me._active_draft is d
    assert [c.title for c in d.chapters] == ["draft 3", "My note", "draft 1"]
    assert d.chapters[1].content == NEW
    assert [len(c.revisions) for c in p.manuscript.chapters] == revs
    assert _files(tmp_path) == before and _kept(tmp_path) == {}       # only what was deleted before is there
    assert "was not dropped" in yes[-1] and "No space left" in yes[-1]


def test_the_save_fails_and_the_draft_is_there(opened, yes, window, tmp_path, monkeypatch):  # noqa: F811
    p, d = _made(tmp_path)
    me = opened(project=p).me                                     # with no save but the drop's own
    me.switch_to_draft(d)
    before = [_held(c, tmp_path) for c in p.manuscript.chapters]
    real = os.replace

    def refuse(src, dst, *a, **k):
        if str(dst).endswith(".writerproj"):
            raise OSError(28, "No space left on device")
        return real(src, dst, *a, **k)
    monkeypatch.setattr(os, "replace", refuse)
    me._drop_current_draft()
    monkeypatch.setattr(os, "replace", real)
    assert p.drafts == [d] and me._active_draft is d
    assert [_held(c, tmp_path) for c in p.manuscript.chapters] == before
    assert "was not dropped" in yes[-1] and "No space left" in yes[-1]
    assert len(WriterProject.load_project(p.project_path).drafts) == 1
    # Asked again when the disk will have it, every version is there once.
    me._drop_current_draft()
    for i, c in enumerate(WriterProject.load_project(p.project_path).manuscript.chapters, 1):
        assert _held(c, tmp_path) == _own(i) + _drafts(i)


def test_a_project_never_saved_has_nowhere_to_keep_them(opened, yes, window, tmp_path):  # noqa: F811
    p, d = _made(tmp_path)
    _nothing_shared(p)
    me = opened(project=p).me
    p.project_path = None
    me.switch_to_draft(d)
    me._drop_current_draft()
    assert p.drafts == [d] and not window.can and "Save the project" in window.words
    window.keep = False
    me._drop_current_draft()
    assert window.can and p.drafts == []


def test_its_words_follow_the_kind(opened, yes, window, said, tmp_path):  # noqa: F811
    p, d = _made(tmp_path)
    me = _open(opened, p, "podcast")
    me.switch_to_draft(d)
    _changed_draft(me)
    me._drop_current_draft()
    assert "Episode 1 “draft 3” → episode 3 “main 3”" in window.words
    for text in (window.words, window.box, said[-1]):
        assert "chapter" not in text.lower() and "episode" in text.lower()


def test_a_long_draft_fits_a_small_window(app, tmp_path):  # noqa: F811
    """1024 x 600 at 150% leaves 682 x 400: the list scrolls, the buttons stay."""
    from src.ui.drop_draft import DropDraftDialog
    p, d = _made(tmp_path)
    d.chapters += [Chapter(id=f"n{i}", number=i, title="The Night the Harbour Lanterns Burned " * 3, content="Hm.")
                   for i in range(4, 60)]
    dlg = DropDraftDialog(p, d)
    dlg.resize(560, 390)
    dlg.show()
    app.processEvents()
    ok = dlg._ok
    assert dlg.width() <= 682 and dlg.height() <= 400
    assert dlg.rect().contains(ok.mapTo(dlg, ok.rect().bottomRight()))
    assert dlg._area.verticalScrollBar().maximum() > 0 and "Chapter 59 “" in dlg.where.text()
    dlg.deleteLater()


def test_titles_are_shown_as_typed(opened, yes, window, tmp_path):  # noqa: F811
    p, d = _made(tmp_path)
    p.manuscript.chapters[0].title = "{x} <b>Chapter</b> & %s"
    d.name, d.chapters[0].title = "A <i>try</i> {y}", "One {0}"
    me = _open(opened, p, "podcast")
    me.switch_to_draft(d)
    me._drop_current_draft()
    assert "Episode 1 “One {0}” → episode 1 “{x} <b>Chapter</b> & %s”" in window.words
    assert "A <i>try</i> {y}" in window.words


def test_a_draft_from_before_is_stored_as_it_was(tmp_path):
    """What a copy shares was always stored: nothing new is, and the file of a
    project with a draft is the same after it is opened and saved."""
    p, _d = _made(tmp_path)
    path = Path(p.project_path)

    def stored():
        data = json.loads(path.read_text(encoding="utf-8"))
        data.pop("updated_at")
        return data
    before = stored()
    chapters, copies = before["manuscript"]["chapters"], before["drafts"][0]["chapters"]
    assert [c["created_at"] for c in copies] == [c["created_at"] for c in chapters]
    assert not {c["id"] for c in copies} & {c["id"] for c in chapters}
    assert set(copies[0]) == set(Chapter.model_fields)
    WriterProject.load_project(str(path)).save_project(str(path))
    assert stored() == before


# ── LF.22: a new draft's copies hold each version's own words ──────────

WORDS = ("One: the pier.\n\n  née Ødegård 🙂  \n", "Two: the pier, \tagain.\n", "Three: no pier.")


def _reopened(tmp_path, where="main", words=WORDS):
    """A project closed and opened again: the words of a version are in its file
    and not in memory. Chapter 1 has a version for each of ``words``."""
    p = WriterProject(name="Saga")
    _fill(p.manuscript, "main")
    _fill(p.create_subproject("Side").manuscript, "side")
    path = str(tmp_path / "Saga.writerproj")
    p.save_project(path)
    for ms in (p.manuscript, p.subprojects[0].manuscript):
        one = ms.chapters[0]
        one.content = one.revisions[0].content = words[0]
        (tmp_path / one.revisions[0].file_path).write_text(words[0], encoding="utf-8")
        for text in words[1:]:
            one.content = text
            one.add_revision(project_dir=tmp_path)
    p.save_project(path)
    p = WriterProject.load_project(path)
    if where == "novella":
        p.activate_subproject(p.subprojects[0].id)
    assert [r.content for r in p.manuscript.chapters[0].revisions] == [""] * len(words)
    return p


def _in_memory(chapter):
    return [r.content for r in chapter.revisions]


@pytest.mark.parametrize("where", ("main", "novella"))
def test_a_new_draft_after_reopening_holds_each_versions_own_words(where, tmp_path):
    """And so does a draft made from that draft, after another reopening."""
    p = _reopened(tmp_path, where)
    one, before = p.manuscript.chapters[0], _files(tmp_path)
    was = [(r.revision_number, r.file_path) for r in one.revisions]
    d = p.create_draft_from_current("Try")
    assert _in_memory(d.chapters[0]) == list(WORDS) and d.chapters[0].content == WORDS[-1]
    assert not any(r.file_path for c in d.chapters for r in c.revisions)
    assert [(r.revision_number, r.file_path) for r in one.revisions] == was
    p.save_project(p.project_path)
    p = WriterProject.load_project(p.project_path)
    second = p.create_draft_from_current("Another", source=p.drafts[0])
    assert _in_memory(p.drafts[0].chapters[0]) == _in_memory(second.chapters[0]) == list(WORDS)
    assert second.subproject_id == d.subproject_id == (p.subprojects[0].id if where == "novella" else None)
    assert _files(tmp_path) == before


def _gone(path):
    path.unlink()


def _unreadable(path):
    path.write_bytes(b"\xff\xfe\x00 not words")


@pytest.mark.parametrize("number", (1, 2))
@pytest.mark.parametrize("harm", (_gone, _unreadable), ids=lambda f: f.__name__.strip("_"))
def test_a_version_that_cannot_be_read_gets_no_others_words(harm, number, tmp_path):
    p = _reopened(tmp_path)
    harm(tmp_path / p.manuscript.chapters[0].revisions[number - 1].file_path)
    before = _files(tmp_path)
    d = p.create_draft_from_current("Try")
    held = ["" if i == number else words for i, words in enumerate(WORDS, 1)]
    assert _in_memory(d.chapters[0]) == held
    p.save_project(p.project_path)
    assert _files(tmp_path) == before                             # not written over, nor made again
    assert _in_memory(WriterProject.load_project(p.project_path).drafts[0].chapters[0]) == held


def test_the_file_of_the_version_in_use_is_gone(tmp_path):
    """Its copy is empty too; the page's words are the copy's page, not its version."""
    p = _reopened(tmp_path)
    one = p.manuscript.chapters[0]
    _gone(tmp_path / one.revisions[2].file_path)
    before = _files(tmp_path)
    copy = p.create_draft_from_current("Try").chapters[0]
    assert _in_memory(copy) == [*WORDS[:2], ""] and copy.content == one.content == WORDS[2]
    assert _files(tmp_path) == before


@pytest.mark.parametrize("reopened", (True, False))
def test_a_blank_version_is_blank_in_a_new_draft(reopened, tmp_path):
    """An empty file is not one that is missing: its version has no words."""
    p = _reopened(tmp_path, words=(WORDS[0], "", WORDS[2]))
    if not reopened:                                              # and in a draft's own chapter
        p.create_draft_from_current("Try")
    source = None if reopened else p.drafts[0]
    if source:
        source.chapters[0].revisions[1].content = ""
    assert _in_memory(p.create_draft_from_current("New", source=source).chapters[0]) == [WORDS[0], "", WORDS[2]]


def test_words_typed_since_the_last_save_are_the_pages(tmp_path):
    p = _reopened(tmp_path)
    p.manuscript.chapters[0].content = NEW
    copy = p.create_draft_from_current("Try").chapters[0]
    assert copy.content == NEW and _in_memory(copy) == list(WORDS)


def test_a_draft_given_a_main_folder_by_the_older_code_reads_none_of_its_files(tmp_path):
    """LF.8e: the path it was given is the main chapter's."""
    p = _reopened(tmp_path)
    d = p.create_draft_from_current("Try")
    main, copy = p.manuscript.chapters[0], d.chapters[0]
    copy.folder_path = main.folder_path
    for rev, own in zip(copy.revisions, main.revisions):
        rev.file_path, rev.content = own.file_path, ""
    assert _in_memory(p.create_draft_from_current("New", source=d).chapters[0]) == ["", "", ""]


def test_dropping_such_a_draft_gives_each_version_once(opened, yes, window, tmp_path):  # noqa: F811
    p = _reopened(tmp_path)
    p.create_draft_from_current("Try")
    p.save_project(p.project_path)
    p = WriterProject.load_project(p.project_path)
    before = _files(tmp_path)
    me = _open(opened, p)
    me.switch_to_draft(p.drafts[0])
    me._drop_current_draft()
    again = WriterProject.load_project(p.project_path)
    one = again.manuscript.chapters[0]
    assert again.drafts == [] and _held(one, tmp_path) == [*WORDS, *WORDS]
    assert one.content == WORDS[-1] and one.active_revision_number == 3
    _stood(before, tmp_path)


# ── LF.23: File ▸ Drafts ▸ Manage Drafts… asks and does the same ───────

STATES = ("open", "main", "another")              # what Write has when the draft is deleted


class _Managed:
    """The main window's way in, with the app's Write screen: ``delete`` picks
    ``draft`` in the list and answers the window that asks as ``window`` does."""

    def __init__(self, me, p, monkeypatch):
        from PyQt6.QtWidgets import QInputDialog, QMainWindow, QMessageBox
        self.questions, self.windows, self.listed, self._patch = [], [], [], monkeypatch
        self.win = QMainWindow()
        self.win.current_project, self.win.manuscript_editor = p, me
        self.win._on_draft_saved = lambda: p.save_project(p.project_path)
        self._input, self._p = QInputDialog, p
        monkeypatch.setattr(QMessageBox, "question", staticmethod(
            lambda *a, **k: self.questions.append(a[2]) or QMessageBox.StandardButton.Yes))
        answer = QDialog.exec
        monkeypatch.setattr(QDialog, "exec", lambda dlg: self.windows.append(type(dlg).__name__) or answer(dlg))

    def delete(self, draft):
        from src.ui.main_window import MainWindow

        def pick(box):
            from PyQt6.QtWidgets import QComboBox
            self.listed = box.comboBoxItems()
            kid(box, QComboBox).setCurrentIndex(next(i for i, d in enumerate(self._p.drafts) if d is draft))
            return QDialog.DialogCode.Accepted
        self._patch.setattr(self._input, "exec", pick)
        MainWindow._manage_drafts(self.win)


@pytest.fixture
def managed(opened, yes, window, monkeypatch, app):  # noqa: F811
    made = []

    def make(me, p):
        made.append(_Managed(me, p, monkeypatch))
        return made[-1]
    yield make
    for m in made:
        for beside in getattr(m.win, "_draft_windows", []):
            beside.panel._set_dirty(False)
            beside.close()
        m.win.deleteLater()
    app.processEvents()


def _shown(me, p, state):
    """Write as ``state`` says, from the changed draft; what is on its page."""
    if state == "main":
        me.switch_to_main_manuscript()
    elif state == "another":
        me.switch_to_draft(next(d for d in p.drafts if d.name == "Another"))
    if state != "open":
        me.current_chapter_editor.editor.setPlainText("Typed on Write, and not saved.")
    return me._active_draft, me.current_chapter_editor, me.current_chapter_editor.editor.toPlainText()


@pytest.mark.parametrize("state", STATES)
def test_manage_drafts_keeps_each_version(state, opened, managed, window, tmp_path):  # noqa: F811
    p, d = _made(tmp_path)
    other = p.create_draft_from_current("Another")
    me = _open(opened, p)
    me.switch_to_draft(d)
    _changed_draft(me)
    was = _shown(me, p, state)
    before, count = _files(tmp_path), len(_versions(tmp_path))
    m = managed(me, p)
    m.delete(d)
    assert m.windows == ["DropDraftDialog"] and m.questions == []
    assert window.box == "Keep the versions of its chapters"
    assert "Chapter 1 “draft 3” → chapter 3 “main 3”" in window.words
    again = WriterProject.load_project(p.project_path)
    assert p.drafts == [other] and [x.name for x in again.drafts] == ["Another"]
    one, two, three = again.manuscript.chapters
    assert _held(one, tmp_path) == _own(1) + _drafts(1) and _held(two, tmp_path) == _own(2)
    assert _held(three, tmp_path) == _own(3) + _drafts(3)
    assert _kept(tmp_path) == {"chapter_002/revision_001.md": NEW}
    _stood(before, tmp_path)
    assert len(_versions(tmp_path)) == count + 5                  # two, two and one: none lost
    if state == "open":
        assert me._active_draft is None and me.manuscript is p.manuscript
    else:                                                         # Write is as it was
        assert (me._active_draft, me.current_chapter_editor,
                me.current_chapter_editor.editor.toPlainText()) == was


@pytest.mark.parametrize("state", STATES[:2])
def test_manage_drafts_the_box_not_ticked(state, opened, managed, window, said, tmp_path):  # noqa: F811
    p, d = _made(tmp_path)
    me = _open(opened, p)
    me.switch_to_draft(d)
    _shown(me, p, state)
    window.keep, before = False, _files(tmp_path)
    managed(me, p).delete(d)
    kept, files = _whole(tmp_path)
    assert p.drafts == [] == WriterProject.load_project(p.project_path).drafts
    assert files == before and me._active_draft is None and len(kept["whole"]["chapters"]) == 3
    assert "→" not in window.words and "go with the draft" in window.words and "with it" in said[-1]


@pytest.mark.parametrize("state", STATES[:2])
def test_manage_drafts_cancel_changes_nothing(state, opened, managed, window, tmp_path):  # noqa: F811
    p, d = _made(tmp_path)
    me = _open(opened, p)
    me.switch_to_draft(d)
    was = _shown(me, p, state)
    window.keep, before = None, _files(tmp_path)
    managed(me, p).delete(d)
    assert p.drafts == [d] and _files(tmp_path) == before
    assert (me._active_draft, me.current_chapter_editor, me.current_chapter_editor.editor.toPlainText()) == was


@pytest.mark.parametrize("state", STATES[:2])
@pytest.mark.parametrize("what", ("the save", "the kept ones"))
def test_manage_drafts_refused_drops_nothing(what, state, opened, managed, yes, window, tmp_path,  # noqa: F811
                                             monkeypatch):
    from src.data import safe_store
    p, d = _made(tmp_path)
    _two_of_one(p)                                                # chapters 1 and 2 have no home
    p.save_project(p.project_path)
    me = opened(project=p).me                                     # with no save but the drop's own
    me.switch_to_draft(d)
    active, _ce, words = _shown(me, p, state)
    before, revs = _files(tmp_path), [len(c.revisions) for c in p.manuscript.chapters]
    place, name = (os, "replace") if what == "the save" else (safe_store, "write_text")
    real = getattr(place, name)

    def refuse(*a, **k):
        if what == "the save" and str(a[1]).endswith(".writerproj") or what != "the save" and "_deleted" in str(a[0]):
            raise OSError(28, "No space left on device")
        return real(*a, **k)
    monkeypatch.setattr(place, name, refuse)
    m = managed(me, p)
    m.delete(d)
    monkeypatch.setattr(place, name, real)
    assert p.drafts == [d] and me._active_draft is active
    assert me.current_chapter_editor.editor.toPlainText() == words
    assert [len(c.revisions) for c in p.manuscript.chapters] == revs
    assert "was not dropped" in yes[-1] and "No space left" in yes[-1]
    _stood(before, tmp_path)
    if what == "the kept ones":
        assert _files(tmp_path) == before
    assert len(WriterProject.load_project(p.project_path).drafts) == 1


@pytest.mark.parametrize("refused", (False, True))
def test_what_is_typed_in_the_drafts_own_window_is_kept(refused, opened, managed, yes, window,  # noqa: F811
                                                       tmp_path, monkeypatch):
    """Open Draft in New Window: words typed there and not saved are the
    draft's too, and the window does not stay on a draft that has gone."""
    from src.ui.draft_editor_window import DraftEditorWindow
    p, d = _made(tmp_path)
    me = _open(opened, p)
    m = managed(me, p)
    beside = DraftEditorWindow(p, initial_draft_id=d.id)
    m.win._draft_windows = [beside]
    page = beside.panel
    page.chapter_list.setCurrentRow(0)
    page.editor.setPlainText("Typed beside, and not saved.")
    assert page.is_dirty() and d.chapters[0].content == "The draft's own words, 1."
    if refused:
        monkeypatch.setattr(p, "project_path", str(tmp_path / "gone" / "Saga.writerproj"))
        _nothing_shared(p)
    m.delete(d)
    if refused:
        assert p.drafts == [d] and page._current_source is d and page.is_dirty()
        assert page.editor.toPlainText() == "Typed beside, and not saved."
        return
    one = WriterProject.load_project(p.project_path).manuscript.chapters[0]
    assert _held(one, tmp_path) == _own(1) + _drafts(1) + ["Typed beside, and not saved."]
    assert page._current_source is p.manuscript and not page.is_dirty()


def test_typed_in_both_the_windows_words_do_not_go_over_writes(opened, managed, yes, window, tmp_path):  # noqa: F811
    """The same chapter of the draft open on Write and in a window of its own."""
    from src.ui.draft_editor_window import DraftEditorWindow
    p, d = _made(tmp_path)
    me = _open(opened, p)
    me.switch_to_draft(d)
    m = managed(me, p)
    beside = DraftEditorWindow(p, initial_draft_id=d.id)
    m.win._draft_windows = [beside]
    beside.panel.chapter_list.setCurrentRow(0)
    beside.panel.editor.setPlainText("Typed beside, and not saved.")
    me.current_chapter_editor.editor.setPlainText("Typed on Write, and not saved.")
    m.delete(d)
    one = WriterProject.load_project(p.project_path).manuscript.chapters[0]
    assert _held(one, tmp_path)[-1] == "Typed on Write, and not saved."
    assert beside.panel.editor.toPlainText() == "Typed beside, and not saved." and beside.panel.is_dirty()


def test_one_window_asks_and_one_place_drops():
    """No second question for deleting a draft: every way in is ``ask_and_drop``."""
    src = Path(__file__).resolve().parents[1] / "src"
    text = {f.relative_to(src).as_posix(): f.read_text(encoding="utf-8") for f in src.rglob("*.py")}
    assert [f for f, t in text.items() if "class DropDraftDialog" in t] == ["ui/drop_draft.py"]
    assert [f for f, t in text.items() if "Delete draft '" in t or "Delete Draft?" in t] == []
    assert [f for f, t in text.items() if ".delete_draft(" in t] == []
    assert sorted(f for f, t in text.items() if "ask_and_drop(" in t) == [
        "ui/drop_draft.py", "ui/main_window.py", "ui/manuscript_editor.py"]


def test_two_like_drafts_can_be_told_apart_and_the_second_is_dropped(opened, managed, window, tmp_path):  # noqa: F811
    """LF.23 (a), built in LF.25: found by its row, never by its words."""
    p, d = _made(tmp_path)
    like = p.create_draft_from_current("Second try")
    side = p.subprojects[0]
    his = p.create_draft_from_current("Second try", source=side.manuscript)
    other = p.create_draft_from_current("Another")
    d.created_at = d.created_at.replace(year=2025, month=3, day=1, hour=17, minute=20)
    like.created_at = d.created_at.replace(day=2)
    twin = p.create_draft_from_current("Second try")
    twin.created_at = like.created_at                             # even that is the same
    p.save_project(p.project_path)
    m = managed(_open(opened, p), p)
    m.delete(like)
    assert m.listed[:5] == [
        "Second try (3 chapters), made 1 March 2025, 5:20 pm", "Second try (3 chapters), made 2 March 2025, 5:20 pm",
        "Second try (3 chapters), of “Side”", "Another (3 chapters)",
        "Second try (3 chapters), made 2 March 2025, 5:20 pm (2)"]
    assert [x.id for x in p.drafts] == [d.id, his.id, other.id, twin.id]
    m.delete(twin)
    assert [x.id for x in p.drafts] == [d.id, his.id, other.id]
    assert [x.id for x in WriterProject.load_project(p.project_path).drafts] == [d.id, his.id, other.id]
