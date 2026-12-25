"""LF.24: a deleted chapter can be put back, with everything it had: its files,
its place, its Planner and its annotations. When it would take the place of
something new, the writer is asked; and a put back that fails changes nothing
(rule 15). LF.25: the same for a dropped subproject and a dropped draft, in the
same window (from "A dropped subproject and a dropped draft" on).

Invented text, in ``tmp_path``, through the real Write screen and the real
window; its questions are answered here and never shown. LF.26 has
``test_deleted_erased.py``."""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PyQt6.QtWidgets import QLabel, QMessageBox  # noqa: E402

from src.models.project import (  # noqa: E402
    Annotation, Chapter, ChapterFeedback, ChapterPlanning, ChapterTodo, FeedbackEntry,
    NoteEntry, NoteSubject, StoryEvent, SubplotNote, WriterProject)
from src.ui.kind_words import kids  # noqa: E402
from test_blank_version import app, fresh_session, no_languagetool, opened, said  # noqa: E402,F401
from test_folder_moves import Disk, Window, _full, disk  # noqa: E402,F401
from test_saved_draft_folders import _add, _bulk, _delete, _files, _made, _open, yes  # noqa: E402,F401

RECORD = "deleted.json"


# ── What the tests share ───────────────────────────────────────────────

def _filled(p):
    """Every chapter of the open manuscript with a Planner and annotations of its own."""
    for ch in p.manuscript.chapters:
        n = ch.id
        ch.planning = ChapterPlanning(
            outline=f"## Beat of {n}", description=f"What {n} is for.", tone="dark",
            events=[StoryEvent(id=f"e{n}", text=f"{n} reaches the pier", arc_position=70)],
            todos=[ChapterTodo(id=f"t{n}", text=f"Mend {n}", completed=True)],
            notes=[NoteSubject(id=f"s{n}", name="Weather", entries=[
                NoteEntry(id=f"n{n}", title="Storm", content=f"Rain over {n}.")])],
            subplot_notes=[SubplotNote(id=f"p{n}", title="The letter", content=f"Read in {n}.")],
            feedback=ChapterFeedback(entries=[FeedbackEntry(id=f"f{n}", content=f"Slow, in {n}.")]))
        ch.annotations = [Annotation(id=f"a{n}", line_number=1, content=f"Check the tide in {n}.")]
        ch.revisions[0].notes, ch.revisions[0].label = "The first go", f"First {n}"
    p.save_project(p.project_path)
    p.save_project(p.project_path)


def _project(tmp_path, where="main"):
    p, d = _made(tmp_path, where)
    _filled(p)
    return p, d


def _stored(p, opened_since=True):
    """Every manuscript's chapters and the drafts, as the project file has them.
    A page that is opened makes its to-dos again (``_get_planning_data``), with
    the time it did: that one field is not compared when one was."""
    data = json.loads(Path(p.project_path).read_text(encoding="utf-8"))
    found = ([data["manuscript"]["chapters"]] + [s["manuscript"]["chapters"] for s in data["subprojects"]]
             + [d["chapters"] for d in data["drafts"]])
    for todo in (t for chapters in found for c in chapters for t in c["planning"]["todos"] if opened_since):
        del todo["created_at"]
    return found


def _titles(chapters):
    return [c.title for c in chapters]


def _window(me):
    from src.ui.deleted_things import DeletedWindow
    return DeletedWindow(me)


def _rows(me):
    """What the window lists, one text for each row."""
    dlg = _window(me)
    rows = [dlg.rows.item(i).text() for i in range(dlg.rows.count())]
    dlg.deleteLater()
    return rows


def _back(me, words):
    """The row with ``words`` chosen and Put back pressed, as the writer does;
    the window's own words after it."""
    dlg = _window(me)
    row = next(i for i in range(dlg.rows.count()) if words in dlg.rows.item(i).text())
    dlg.rows.setCurrentRow(row)
    assert dlg.put_button.isEnabled()
    dlg.put_button.click()
    says = dlg.note.text()
    dlg.deleteLater()
    return says


@pytest.fixture
def answer(monkeypatch):
    """The question with three answers: the real box, its button pressed. Set
    ``to``; ``asked`` holds what each said."""
    class Answer:
        to, asked, buttons = "", [], []

    def exec_(box):
        Answer.asked.append(f"{box.text()}\n{box.informativeText()}")
        Answer.buttons = [b.text().replace("&", "") for b in box.buttons()]
        next(b for b in box.buttons() if b.text().replace("&", "") == Answer.to).click()
        return 0
    Answer.asked = []
    monkeypatch.setattr(QMessageBox, "exec", exec_)
    return Answer


# ── There and back ─────────────────────────────────────────────────────

@pytest.mark.parametrize("do", (_delete, _bulk), ids=("delete", "bulk"))
@pytest.mark.parametrize("where", ("main", "novella"))
def test_a_deleted_chapter_comes_back_as_it_was(where, do, opened, yes, tmp_path):  # noqa: F811
    p, _d = _project(tmp_path, where)
    me = _open(opened, p)
    p.save_project(p.project_path)
    page = do is _delete                              # it opens the one it deletes
    files, stored, name = _files(tmp_path), _stored(p, page), "main" if where == "main" else "side"
    do(me)
    gone = [f"{name} 2"] if do is _delete else [f"{name} 2", f"{name} 1"]    # the later one first
    assert _stored(p, page) != stored and len(_rows(me)) == len(gone)
    assert len(list((tmp_path / "_deleted").glob(f"*/{RECORD}"))) == len(gone)
    for title in gone:
        assert title in _back(me, title)
    assert not _rows(me)
    assert _files(tmp_path) == files and _stored(p, page) == stored      # every file, every field, every place
    assert _titles(me.manuscript.chapters) == [f"{name} {i}" for i in (1, 2, 3)]
    assert me.chapter_list.count() == 3
    # Opened again, it is the same.
    again = WriterProject.load_project(p.project_path)
    again.save_project(again.project_path)
    assert _files(tmp_path) == files and _stored(again, page) == stored


def test_one_typed_in_and_never_saved_comes_back(opened, yes, tmp_path):  # noqa: F811
    p, _d = _project(tmp_path)
    me = opened("novel", project=p).me                # nothing saves it here
    _add(me)
    new = me.manuscript.chapters[-1]
    me.open_chapter("main1")                          # its page, open, would write its own empty Planner
    new.planning.description = "Its plan."
    new.annotations = [Annotation(id="x", line_number=1, content="Its note.")]
    me.open_chapter(new.id)
    me.current_chapter_editor.editor.setPlainText("Typed, and never saved.")
    assert not new.folder_path
    me._remove_chapter()
    assert "kept" in yes[-1] and "put it back" in yes[-1]
    assert _titles(p.manuscript.chapters) == ["main 1", "main 2", "main 3"]
    _back(me, "My note")
    p.save_project(p.project_path)
    again = WriterProject.load_project(p.project_path).manuscript.chapters[3]
    assert (again.id, again.title, again.content) == (new.id, "My note", "Typed, and never saved.")
    assert again.planning.description == "Its plan." and again.annotations[0].content == "Its note."
    assert again.folder_path == "chapters/chapter_004" and not (tmp_path / again.folder_path / RECORD).exists()


def test_a_saved_drafts_chapter_comes_back_to_the_draft(opened, yes, tmp_path):  # noqa: F811
    """It has no folder of its own: its words are in the project file."""
    p, d = _project(tmp_path)
    d.chapters[1].planning.description = "The draft's own plan."
    p.save_project(p.project_path)
    me = _open(opened, p)
    me.switch_to_draft(d)
    me.chapter_list.setCurrentRow(1)                  # opening it counts its words
    p.save_project(p.project_path)
    files, stored = _files(tmp_path), _stored(p)
    _delete(me)
    (kept,) = (tmp_path / "_deleted").iterdir()
    assert "The draft's own words, 2." in (kept / "revision_002.md").read_text()
    (row,) = _rows(me)
    assert "draft 2" in row and "“Second try”" in row
    me.switch_to_main_manuscript()                    # the draft need not be open
    _back(me, "draft 2")
    assert _titles(me.manuscript.chapters) == ["main 1", "main 2", "main 3"]
    assert _files(tmp_path) == files and _stored(p) == stored
    assert not list((tmp_path / "_deleted").iterdir()) and not _rows(me)
    me.switch_to_draft(d)                             # and when it is open
    _delete(me)
    _back(me, "draft 2")
    assert _titles(me.manuscript.chapters) == ["draft 1", "draft 2", "draft 3"]
    assert _files(tmp_path) == files and _stored(p) == stored
    assert not d.chapters[1].delete_folder(tmp_path) and not d.chapters[1].folder_path


def test_it_goes_to_its_own_manuscript_whichever_is_open(opened, yes, tmp_path):  # noqa: F811
    p, _d = _project(tmp_path, "novella")
    me = _open(opened, p)
    files, stored = _files(tmp_path), _stored(p)
    _delete(me)
    me.switch_subproject(None)
    (row,) = _rows(me)
    assert "Side" in row
    _back(me, "side 2")
    assert _files(tmp_path) == files and _stored(p) == stored
    assert _titles(me.manuscript.chapters) == ["main 1", "main 2", "main 3"]


def test_its_adapted_from_links_come_back(opened, yes, tmp_path):  # noqa: F811
    from src.data import adapted_from as af
    p, _d = _project(tmp_path)
    assert af.link(p, "main2", "side1") and af.link(p, "side3", "main2") and af.link(p, "main1", "side2")
    links = af.stored(p)
    me = _open(opened, p)
    _delete(me)
    assert af.stored(p) != links
    _back(me, "main 2")
    assert af.stored(p) == links


def test_the_window_lists_the_newest_first_in_plain_words(opened, yes, tmp_path):  # noqa: F811
    from src.ui import deleted_things
    assert deleted_things.when(datetime(2026, 12, 24, 17, 20), datetime(2026, 12, 30)) == "Deleted 24 December, 5:20 pm"
    assert deleted_things.when(datetime(2025, 3, 1, 0, 5), datetime(2026, 1, 1)) == "Deleted 1 March 2025, 12:05 am"
    p, _d = _project(tmp_path)
    me = _open(opened, p)
    dlg = _window(me)
    assert dlg.rows.isHidden() and not dlg.empty.isHidden() and dlg.put_button.isHidden()
    dlg.deleteLater()
    _delete(me)
    room = tmp_path / "_deleted"
    (first,) = room.iterdir()
    record = json.loads((first / RECORD).read_text())
    record["deleted_at"] = "2026-01-02T03:04:05"
    (first / RECORD).write_text(json.dumps(record))
    _delete(me)
    rows = _rows(me)
    assert "main 3" in rows[0] and "main 2" in rows[1]
    assert "Main manuscript" in rows[1] and "3 words" in rows[1] and re.search(r"Deleted 2 January.*3:04 am", rows[1])


# ── Something new is in its place ──────────────────────────────────────

def _with_a_new_one(opened, p, same="title", me=None):
    """``main 2`` deleted, and a new chapter with its title (or its id) at the end."""
    me = me or _open(opened, p)
    _delete(me)
    new = Chapter(id="main2" if same == "id" else "new", number=3,
                  title="Another" if same == "id" else "main 2", content="Newer words.")
    me.manuscript.chapters.append(new)
    me._rebuild_chapter_list()
    p.save_project(p.project_path)
    p.save_project(p.project_path)
    return me


@pytest.mark.parametrize("same", ("title", "id"))
def test_replace_puts_the_present_one_in_deleted(same, opened, yes, answer, tmp_path):  # noqa: F811
    p, _d = _project(tmp_path)
    own = {c.id: c.model_dump(mode="json") for c in p.manuscript.chapters}["main2"]
    me = _with_a_new_one(opened, p, same)
    title = "Another" if same == "id" else "main 2"
    me.open_chapter(p.manuscript.chapters[2].id)      # on the page when it is replaced
    answer.to = "Replace"
    _back(me, "main 2")
    assert sorted(answer.buttons) == ["Cancel", "Keep Both", "Replace"] and f"“{title}”" in answer.asked[0]
    assert _titles(me.manuscript.chapters) == ["main 1", "main 3", "main 2"]     # it takes its place
    back = p.manuscript.chapters[2]
    assert back.id == "main2" and back.content == "main2, second words."
    planning = back.planning.model_dump(mode="json")
    planning["todos"][0]["created_at"] = own["planning"]["todos"][0]["created_at"]      # see _stored
    assert planning == own["planning"]
    assert me.current_chapter_editor.chapter is back
    # Nothing was erased, and what was replaced can be put back in turn.
    (row,) = _rows(me)
    assert title in row and "2 words" in row
    _back(me, title)
    if same == "id":                                  # only the id was the same: Replace again
        assert [c.content for c in p.manuscript.chapters][2] == "Newer words."
    assert p.manuscript.chapters[2].content == "Newer words."
    assert "main 2" in _rows(me)[0]


@pytest.mark.parametrize("same", ("title", "id"))
def test_keep_both_adds_the_date_it_was_last_changed(same, opened, yes, answer, tmp_path):  # noqa: F811
    p, _d = _project(tmp_path)
    changed = datetime(2026, 12, 20, 10, 0).timestamp()
    for f in (tmp_path / "chapters/chapter_002").iterdir():
        os.utime(f, (changed - 9e6, changed - 9e6))
    os.utime(tmp_path / "chapters/chapter_002/revision_002.md", (changed, changed))
    me = _with_a_new_one(opened, p, same)
    before = _files(tmp_path)
    answer.to = "Keep Both"
    _back(me, "main 2")
    assert "“main 2 (20 Dec 2026)”" in answer.asked[0]
    new = "Another" if same == "id" else "main 2"
    assert _titles(me.manuscript.chapters) == ["main 1", "main 2 (20 Dec 2026)", "main 3", new]
    ids = [c.id for c in me.manuscript.chapters]
    assert len(set(ids)) == 4 and (ids[1] == "main2") is (same == "title")
    assert [c.content for c in me.manuscript.chapters][1::2] == ["main2, second words.", "Newer words."]
    assert p.manuscript.chapters[1].planning.description == "What main2 is for."
    now = _files(tmp_path)
    assert sorted(v for k, v in now.items()) == sorted(v for k, v in before.items() if not k.endswith(RECORD))
    assert not _rows(me)


def test_cancel_changes_nothing(opened, yes, answer, tmp_path):  # noqa: F811
    p, _d = _project(tmp_path)
    me = _with_a_new_one(opened, p)
    before, stored, rows = _files(tmp_path), _stored(p), _rows(me)
    answer.to = "Cancel"
    _back(me, "main 2")
    assert len(answer.asked) == 1
    assert _files(tmp_path) == before and _stored(p) == stored and _rows(me) == rows


def test_replace_in_a_saved_draft(opened, yes, answer, tmp_path):  # noqa: F811
    p, d = _project(tmp_path)
    me = _open(opened, p)
    me.switch_to_draft(d)
    _delete(me)
    me.manuscript.chapters[0].title = "draft 2"
    main = {k: v for k, v in _files(tmp_path).items() if not k.startswith("_deleted")}
    answer.to = "Replace"
    _back(me, "draft 2")
    assert [c.content for c in d.chapters] == ["The draft's own words, 2.", "The draft's own words, 3."]
    (row,) = _rows(me)
    assert "draft 2" in row
    _back(me, "draft 2")
    assert [c.content for c in d.chapters] == ["The draft's own words, 1.", "The draft's own words, 3."]
    assert {k: v for k, v in _files(tmp_path).items() if not k.startswith("_deleted")} == main


# ── When it cannot be ──────────────────────────────────────────────────

@pytest.mark.parametrize("to, same", (("", ""), ("Replace", "title"), ("Replace", "id"), ("Keep Both", "title")))
def test_a_put_back_that_cannot_be_saved_is_undone(to, same, opened, yes, answer, monkeypatch, tmp_path):  # noqa: F811
    p, _d = _project(tmp_path)
    me = opened("novel", project=p).me
    window = Window(me, p)                            # held: Qt keeps no hold of it
    if to:
        _with_a_new_one(opened, p, same, me=me)
    else:
        _delete(me)
    me.open_chapter(p.manuscript.chapters[-1].id)
    p.save_project(p.project_path)
    before, stored, rows, order = _files(tmp_path), _stored(p), _rows(me), list(p.manuscript.chapters)
    page = me.current_chapter_editor.chapter.id
    room = _full(monkeypatch, window.current_project)
    answer.to = to
    _back(me, "main 2")
    assert _files(tmp_path) == before and _stored(p) == stored and _rows(me) == rows
    assert len(p.manuscript.chapters) == len(order) and all(
        a is b for a, b in zip(p.manuscript.chapters, order))
    assert [c.number for c in order] == list(range(1, len(order) + 1))
    assert me.chapter_list.count() == len(order) and me.current_chapter_editor.chapter.id == page
    assert "No space left" in yes[-1] and "not put back" in yes[-1]
    room()                                            # and with room it can be
    _back(me, "main 2")
    assert "main2, second words." in [c.content for c in p.manuscript.chapters]
    again = WriterProject.load_project(p.project_path)
    assert {c.title: c.content for c in again.manuscript.chapters} == {
        c.title: c.content for c in p.manuscript.chapters}


@pytest.mark.parametrize("to", ("", "Replace"))
@pytest.mark.parametrize("after", range(6))
def test_when_the_disk_stops_part_way_no_folder_is_lost(after, to, opened, yes, answer, disk, tmp_path):  # noqa: F811
    """The disk moves ``after`` folders and then none, not even back."""
    p, _d = _project(tmp_path)
    if to:
        me = _with_a_new_one(opened, p)
    else:
        me = _open(opened, p)
        _delete(me)
    def held():
        return sorted((Path(k).name, v) for k, v in _files(tmp_path).items() if not k.endswith(RECORD))
    same = held()
    disk.goes_after(after)
    answer.to = to
    told = len(yes)
    _back(me, "main 2")
    assert held() == same
    # Every chapter names the folder that has its own words, and nothing is in no list.
    p.save_project(p.project_path)
    for ch in p.manuscript.chapters:
        assert (tmp_path / ch.folder_path / f"revision_{ch.active_revision_number:03d}.md").read_text() == ch.content
    assert "main2, second words." in [c.content for c in p.manuscript.chapters] or any(
        "main 2" in row and "3 words" in row for row in _rows(me))
    folders = {f.parent for f in tmp_path.rglob("revision_*.md") if "subprojects" not in f.parts}
    assert len(folders) == len(p.manuscript.chapters) + len(_rows(me))
    if disk.refused:
        assert len(yes) == told + 1 and "Permission denied" in yes[-1]
    disk.no = lambda src: False
    again = WriterProject.load_project(p.project_path)
    assert {c.id: c.content for c in again.manuscript.chapters} == {
        c.id: c.content for c in p.manuscript.chapters}


@pytest.mark.parametrize("what", ("own", "never saved", "a draft's"))
def test_a_record_that_cannot_be_written_refuses_the_delete(what, opened, yes, monkeypatch, tmp_path):  # noqa: F811
    from src.data import safe_store
    p, d = _project(tmp_path)
    me = _open(opened, p) if what != "never saved" else opened("novel", project=p).me
    if what == "a draft's":
        me.switch_to_draft(d)
    elif what == "never saved":
        me.manuscript.chapters.insert(1, Chapter(id="new", number=2, title="New", content="Its words."))
        me._rebuild_chapter_list()
    before, order = _files(tmp_path), list(me.manuscript.chapters)
    real = safe_store.write_text

    def write(path, *a, **k):
        if Path(path).name == RECORD:
            raise OSError(28, "No space left on device")
        return real(path, *a, **k)
    monkeypatch.setattr(safe_store, "write_text", write)
    _delete(me)
    assert _files(tmp_path) == before and not (tmp_path / "_deleted").exists()
    assert all(a is b for a, b in zip(me.manuscript.chapters, order)) and len(me.manuscript.chapters) == len(order)
    assert "No space left" in yes[-1] and "still in it" in yes[-1]


def test_its_subproject_is_gone(opened, yes, tmp_path):  # noqa: F811
    p, _d = _project(tmp_path, "novella")
    side = p.active_subproject_id
    me = _open(opened, p)
    _delete(me)
    me.switch_subproject(None)
    p.delete_subproject(side, project_file=p.project_path)
    dlg = _window(me)
    rows = [dlg.rows.item(i).text() for i in range(dlg.rows.count())]
    assert len(rows) == 2 and sorted(r.split("\n")[0] for r in rows) == ["Side", "side 2"]      # LF.25: it is there too
    dlg.rows.setCurrentRow([r.startswith("side 2") for r in rows].index(True))
    assert not dlg.put_button.isEnabled() and "“Side”" in dlg.note.text() and "not in the project" in dlg.note.text()
    dlg.deleteLater()


def test_a_record_that_cannot_be_read_is_not_an_empty_one(opened, yes, tmp_path):  # noqa: F811
    p, _d = _project(tmp_path)
    me = _open(opened, p)
    _delete(me)
    (kept,) = (tmp_path / "_deleted").iterdir()
    (kept / RECORD).write_text("{ half")
    before = _files(tmp_path)
    dlg = _window(me)
    dlg.rows.setCurrentRow(0)
    assert not dlg.put_button.isEnabled() and "cannot be read" in dlg.note.text() and kept.name in dlg.note.text()
    dlg.deleteLater()
    assert _files(tmp_path) == before


def test_one_whose_version_file_was_gone_comes_back_saying_so(opened, yes, tmp_path):  # noqa: F811
    """LF.23b's state is the same after it: the words shown are another version's, and none are written."""
    from src.models import missing_version
    p, _d = _project(tmp_path)
    (tmp_path / "chapters/chapter_002/revision_002.md").unlink()
    p = WriterProject.load_project(p.project_path)
    me = _open(opened, p)
    files, stored = _files(tmp_path), _stored(p)
    _delete(me)
    _back(me, "main 2")
    ch = p.manuscript.chapters[1]
    assert missing_version.untouched(ch) and ch.content == "main2, first words."
    assert _files(tmp_path) == files and _stored(p) == stored


# ── Deleted before LF.24 ───────────────────────────────────────────────

@pytest.mark.parametrize("where", ("main", "novella"))
def test_a_folder_from_before_comes_back_with_its_words(where, opened, yes, tmp_path):  # noqa: F811
    p, _d = _project(tmp_path, where)
    me = _open(opened, p)
    root = p.manuscript.folder_root
    versions = {f.name: f.read_bytes() for f in (tmp_path / root / "chapter_002").iterdir()}
    _delete(me)
    (kept,) = (tmp_path / "_deleted").iterdir()
    (kept / RECORD).unlink()                          # as LF.17 left it
    dlg = _window(me)
    (row,) = [dlg.rows.item(i).text() for i in range(dlg.rows.count())]
    assert "Chapter 2" in row and "3 words" in row and "second words" in row and "Deleted" in row
    dlg.rows.setCurrentRow(0)
    assert "Planner" in dlg.note.text() and "annotations" in dlg.note.text() and "not kept" in dlg.note.text()
    dlg.deleteLater()
    _back(me, "Chapter 2")
    ch = p.manuscript.chapters[1]
    assert ch.title == "Chapter 2" and ch.folder_path == f"{root}/chapter_002" and not ch.annotations
    assert {f.name: f.read_bytes() for f in (tmp_path / ch.folder_path).iterdir()} == versions
    who = "main2" if where == "main" else "side2"
    assert [ch.load_revision_content(tmp_path, n) for n in (1, 2)] == [f"{who}, first words.", f"{who}, second words."]
    assert ch.planning.outline == f"## Beat of {who}" and not _rows(me)   # plan.md was in the folder


def test_only_what_the_app_deleted_is_listed(opened, yes, tmp_path):  # noqa: F811
    p, _d = _project(tmp_path)
    me = _open(opened, p)
    room = tmp_path / "_deleted"
    for name in ("draft_two/chapter_001", "my own things", "chapter_two"):
        (room / name).mkdir(parents=True)
        (room / name / "revision_001.md").write_text("Words.")
    (room / "notes.txt").write_text("Mine.")
    assert not _rows(me)


# ── What is said ───────────────────────────────────────────────────────

def test_the_questions_say_where_to_put_it_back_from(opened, yes, tmp_path):  # noqa: F811
    from src.ui.bulk_cut_chapters_dialog import BulkCutChaptersDialog
    p, d = _project(tmp_path)
    me = _open(opened, p)
    _delete(me)
    me.switch_to_draft(d)
    _delete(me)
    for text in yes[-2:]:
        assert "put it back from File ▸ Put Back Deleted…" in text and "cannot put" not in text
        assert "Planner" in text and "annotations" in text
    for chapters in (p.manuscript.chapters, d.chapters):
        dlg = BulkCutChaptersDialog(chapters, project_dir=tmp_path, project_name="Saga", project=p)
        words = " ".join(label.text() for label in kids(dlg, QLabel)) + dlg._delete_only_btn.toolTip()
        assert words.count("File ▸ Put Back Deleted…") == 2 and "cannot put" not in words
        dlg._select_all()
        dlg._on_delete_only()
        assert "put them back from File ▸ Put Back Deleted…" in yes[-1]
        dlg.deleteLater()


def test_a_project_never_saved_keeps_nothing_and_says_so(opened, yes, tmp_path):  # noqa: F811
    p, _d = _made(tmp_path)
    p.project_path = None
    for ch in p.manuscript.chapters:
        ch.folder_path = ""
    me = opened("novel", project=p).me
    _delete(me)
    assert "cannot be put back" in yes[0] and "Put Back Deleted" not in yes[0]
    assert len(me.manuscript.chapters) == 2


def test_the_window_speaks_the_kinds_words_and_fits(opened, yes, answer, tmp_path):  # noqa: F811
    p, _d = _project(tmp_path)
    me = _open(opened, p, "podcast")
    _delete(me)
    me.manuscript.chapters[0].title = "main 2"
    dlg = _window(me)
    dlg.rows.setCurrentRow(0)
    said_ = [label.text() for label in kids(dlg, QLabel)] + [dlg.windowTitle(), dlg.rows.item(0).text()]
    answer.to = "Cancel"
    dlg.put_button.click()
    words = " ".join(said_ + answer.asked)
    assert "episode" in words.lower() and "chapter" not in words.lower() and "novella" not in words.lower()
    hint = dlg.minimumSizeHint()
    assert hint.width() <= 680 and hint.height() <= 400          # 1024 × 600 at 150%
    dlg.deleteLater()


def test_the_file_menu_opens_it(monkeypatch, tmp_path, app):  # noqa: F811
    from types import SimpleNamespace
    from PyQt6.QtGui import QAction
    from PyQt6.QtWidgets import QMenu
    from src.ui import deleted_things
    menu, opened_, told = QMenu(), [], []
    menu.addAction(QAction("Project &Checkpoints...", menu))
    mw = SimpleNamespace(current_project=None, manuscript_editor="the Write screen")
    deleted_things.add_to_file_menu(mw, menu)
    entry = menu.actions()[-1]
    assert entry.text() == "Put Back Deleted…" and entry.toolTip()
    monkeypatch.setattr(deleted_things, "tell", lambda _p, text: told.append(text))
    monkeypatch.setattr(deleted_things, "run_window", lambda me, parent: opened_.append(me))
    entry.trigger()
    assert not opened_ and "Save the project first" in told[0]
    mw.current_project = WriterProject(name="Saga", project_path=str(tmp_path / "Saga.writerproj"))
    entry.trigger()
    assert opened_ == ["the Write screen"]


# ── What reads a project ───────────────────────────────────────────────

def test_a_project_with_deleted_chapters_opens_saves_and_is_safe(opened, yes, tmp_path):  # noqa: F811
    """``scripts/check_project_safety.py``, and the folder's records are in no chapter's way."""
    import importlib.util
    script = Path(__file__).resolve().parent.parent / "scripts" / "check_project_safety.py"
    spec = importlib.util.spec_from_file_location("safety_for_deleted", script)
    safety = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(safety)
    p, d = _project(tmp_path)
    me = _open(opened, p)
    _delete(me)
    me.switch_to_draft(d)
    _delete(me)
    p.save_project(p.project_path)
    before = _files(tmp_path)
    assert safety.check(Path(p.project_path)) is True
    assert _files(tmp_path) == before and len(_rows(me)) == 2


def test_the_app_ended_between_the_folder_and_the_save(opened, yes, tmp_path):  # noqa: F811
    """Its folder is among the manuscript's, and the project file does not name it: it is still listed."""
    from src.models import folder_moves
    p, _d = _project(tmp_path)
    me = _open(opened, p)
    _delete(me)
    (kept,) = (tmp_path / "_deleted").iterdir()
    gone = Chapter(id="x", number=2, title="x", folder_path=f"_deleted/{kept.name}")
    folder_moves.bring(gone, tmp_path, "chapters")
    p = WriterProject.load_project(p.project_path)
    me = _open(opened, p)
    assert _titles(p.manuscript.chapters) == ["main 1", "main 3"]
    (row,) = _rows(me)
    assert "main 2" in row
    _back(me, "main 2")
    assert [c.content for c in p.manuscript.chapters] == [f"main{i}, second words." for i in (1, 2, 3)]
    assert not _rows(me)


# ── A dropped subproject and a dropped draft (LF.25) ───────────────────

def _plain(value):
    """What the app writes afresh at each save, or as a page opens, left out."""
    if isinstance(value, dict):
        out = {k: _plain(v) for k, v in value.items()}
        for todo in out.get("todos") or []:
            todo.pop("created_at", None)
        return out
    return [_plain(v) for v in value] if isinstance(value, list) else value


def _everything(p):
    """Every file of the project's folder; the project file and a subproject's
    own copy of its part as what they hold."""
    out = {}
    for f in Path(p.project_path).parent.rglob("*"):
        if not f.is_file() or f.name in ("companion_state.json", "writing_habit.json"):
            continue
        name = f.relative_to(Path(p.project_path).parent).as_posix()
        if f.suffix == ".writerproj" or f.name == "subproject.json":
            out[name] = _plain(json.loads(f.read_text(encoding="utf-8")))
            out[name].pop("updated_at", None)
        else:
            out[name] = f.read_bytes()
    return out


def _differ(a, b, at=""):
    """Where two of them differ, by name."""
    if isinstance(a, bytes) and isinstance(b, bytes) and at.endswith(".json") and a != b:
        a, b = json.loads(a), json.loads(b)
    if isinstance(a, dict) and isinstance(b, dict):
        return [x for k in sorted({*a, *b}, key=str) for x in _differ(a.get(k), b.get(k), f"{at}/{k}")]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [x for i, (c, d) in enumerate(zip(a, b)) for x in _differ(c, d, f"{at}/{i}")]
    return [] if a == b else [f"{at}: {str(a)[:200]} != {str(b)[:200]}"]


def _but_deleted(files):
    return {k: v for k, v in files.items() if "_deleted" not in Path(k).parts}


@pytest.fixture
def dropping(monkeypatch, yes):  # noqa: F811
    """The windows that ask before a draft or a subproject is dropped, answered:
    ``keep`` is Drop Draft's box, ``erase`` the subproject's; ``said`` their words."""
    from PyQt6.QtWidgets import QCheckBox, QDialog

    class Dropping:
        keep, erase, said = True, False, []

    def answer_(dlg):
        box = next(iter(kids(dlg, QCheckBox)))
        box.setChecked(Dropping.keep if "Draft" in dlg.windowTitle() else Dropping.erase)
        Dropping.said.append("\n".join(label.text() for label in kids(dlg, QLabel) if not label.isHidden()))
        return QDialog.DialogCode.Accepted
    Dropping.said = []
    monkeypatch.setattr(QDialog, "exec", answer_)
    # "Turn the main manuscript into a novella?", when the last one went.
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **k: QMessageBox.StandardButton.No))
    return Dropping


def _universe(tmp_path):
    """A subproject with a draft, a plot, a Studio, a kind and links of its own,
    and another one after it; the main manuscript open."""
    from src.data import adapted_from as af
    from src.models import project_kind as pk
    from src.models import subproject_studios as studios
    from src.models.project import PlotEvent
    from src.video_studio.models import Scene
    p, d = _project(tmp_path, "novella")
    side = p.subprojects[0]
    side.description = "Letters from the lighthouse."
    p.story_planning.freytag_pyramid.events.append(PlotEvent(id="ev", title="The lamp fails"))
    p.video_studio.add_scene(Scene(id="scene_side1", name="Tied", chapter_id="side1"))
    p.video_studio.add_scene(Scene(id="scene_loose", name="Tied to none"))
    p.create_subproject("Far")
    p.activate_subproject(None)
    p.create_draft_from_current("Main try")
    p.save_project(p.project_path)
    p.save_project(p.project_path)
    assert pk.set_manuscript_kind(p, side.id, "podcast")
    assert af.link(p, "side1", "main1") and af.link(p, "main2", "side3") and af.link(p, "side2", "main1")
    assert len(studios.of(p, side.id).scenes) == 2
    return p, d, side


def _drop_side(me, sid=None):
    me._delete_subproject(sid or me.project.subprojects[0].id)


def _drop_draft(me, draft):
    from src.ui import drop_draft
    return drop_draft.ask_and_drop(me, draft)


@pytest.mark.parametrize("state", ("open", "not open", "opened again since"))
def test_a_dropped_subproject_comes_back_as_it_was(state, opened, dropping, tmp_path):  # noqa: F811
    from src.data import adapted_from as af
    from src.models import subproject_studios as studios
    p, d, side = _universe(tmp_path)
    if state == "open":
        p.activate_subproject(side.id)
    me = _open(opened, p)
    if state == "open":                               # both have been looked at, and their words counted
        me.switch_subproject(None)
        me.switch_subproject(side.id)
    p.save_project(p.project_path)
    before, links, whole = _everything(p), af.stored(p), d.model_dump(mode="json")
    if state == "open":                               # the drop leaves it for the main manuscript
        before["Saga.writerproj"]["active_subproject_id"] = None
    _drop_side(me)
    assert "put it back from File ▸ Put Back Deleted…" in dropping.said[0]
    assert [s.name for s in p.subprojects] == ["Far"] and [x.name for x in p.drafts] == ["Main try"]
    assert af.stored(p) != links
    if state == "opened again since":
        p = WriterProject.load_project(p.project_path)
        me = _open(opened, p)
        p.save_project(p.project_path)
    (row,) = _rows(me)
    assert row.startswith("Side\n") and "3 episodes" in row and "1 draft" in row and "9 words" in row
    assert "Podcast" in row and "Deleted" in row
    assert "Side" in _back(me, "Side") and not _rows(me)
    assert _differ(_everything(p), before) == [] and af.stored(p) == links
    assert [s.name for s in p.subprojects] == ["Side", "Far"]
    back = p.subprojects[0]
    assert [c.content for c in back.manuscript.chapters] == [f"side{i}, second words." for i in (1, 2, 3)]
    (mine,) = p.drafts_for_scope(back.id)
    assert mine.model_dump(mode="json") == whole
    assert sorted(c.id for c in studios.of(p, back.id).scenes) == ["scene_loose", "scene_side1"]
    again = WriterProject.load_project(p.project_path)
    again.save_project(again.project_path)
    assert _differ(_everything(p), before) == []


def test_a_chapter_typed_in_a_subproject_and_not_saved_comes_back(opened, dropping, tmp_path):  # noqa: F811
    """Not the open one, so nothing else saves it first."""
    p, _d, side = _universe(tmp_path)
    me = _open(opened, p)
    side.manuscript.chapters[0].content = "Typed since the save."
    side.manuscript.chapters.append(Chapter(id="new", number=4, title="New", content="Never saved."))
    _drop_side(me)
    _back(me, "Side")
    again = WriterProject.load_project(p.project_path).subprojects[0].manuscript.chapters
    assert [c.content for c in again] == ["Typed since the save.", "side2, second words.", "side3, second words.",
                                          "Never saved."]


@pytest.mark.parametrize("keep", (True, False), ids=("ticked", "clear"))
@pytest.mark.parametrize("where", ("main", "novella"))
@pytest.mark.parametrize("since", (False, True), ids=("", "opened again since"))
def test_a_dropped_draft_comes_back_as_it_was(where, keep, since, opened, dropping, tmp_path):  # noqa: F811
    p, d = _project(tmp_path, where)
    d.chapters[2].created_at = d.chapters[2].created_at.replace(year=1999)      # it came from no chapter
    d.chapters[0].planning.description, d.chapters[0].content = "The draft's plan.", "Typed since its version."
    p.create_draft_from_current("Last")
    p.save_project(p.project_path)
    me = _open(opened, p)
    p.save_project(p.project_path)
    before, whole = _everything(p), d.model_dump(mode="json")
    dropping.keep = keep
    assert _drop_draft(me, d)
    assert "put it back from File ▸ Put Back Deleted…" in dropping.said[0] and "cannot be brought back" not in dropping.said[0]
    after = _everything(p)
    if since:
        p = WriterProject.load_project(p.project_path)
        me = _open(opened, p)
    (row,) = _rows(me)
    assert row.startswith("Second try\n") and "3 chapters" in row and "Deleted" in row
    assert ("“Side”" if where == "novella" else "main manuscript") in row
    dlg = _window(me)
    dlg.rows.setCurrentRow(0)
    assert ("stay" in dlg.note.text()) is keep       # its versions, in the chapters they went to
    dlg.deleteLater()
    assert "Second try" in _back(me, "Second try") and not _rows(me)
    assert [x.name for x in p.drafts] == ["Second try", "Last"]
    assert p.drafts[0].model_dump(mode="json") == whole
    now = _everything(p)
    if keep:                                          # nothing is taken from a chapter
        name = "Saga.writerproj"
        assert {k: v for k, v in now.items() if isinstance(v, bytes)} == {
            k: v for k, v in _but_deleted(after).items() if isinstance(v, bytes)}
        assert now[name]["manuscript"] == after[name]["manuscript"]
        assert now[name]["subprojects"] == after[name]["subprojects"] and now[name]["drafts"] == before[name]["drafts"]
        assert [len(c.revisions) for c in p.manuscript.chapters] == [5, 4, 2]
    else:
        assert now == before


def _kind_of_thing(what, opened, p, d):  # noqa: F811
    """Dropped by the app, and what a new one of the same name or id is made from."""
    me = _open(opened, p)
    if what == "draft":
        assert _drop_draft(me, d)
    else:
        _drop_side(me)
    return me


def _new_one(p, what, same, old):
    """Something new of the same name (or the same id), with words of its own."""
    name = "Another" if same == "id" else old.name
    if what == "draft":
        new = p.create_draft_from_current(name)
        for ch in new.chapters:
            ch.content = f"Newer, {ch.number}."
    else:
        new = p.create_subproject(name)
        if same == "id":
            new.id = old.id
        new.manuscript.chapters = [Chapter(id="n1", number=1, title="Newest", content="Newer words.",
                                           folder_root=new.chapters_root)]
    if same == "id":
        new.id = old.id
    p.save_project(p.project_path)
    p.save_project(p.project_path)
    return new


def _words(p, what, thing):
    chapters = thing.chapters if what == "draft" else thing.manuscript.chapters
    return [c.content for c in chapters]


THINGS = pytest.mark.parametrize("what", ("draft", "subproject"))
SAME = pytest.mark.parametrize("same", ("name", "id"))


@SAME
@THINGS
def test_replace_drops_the_present_one_which_can_come_back(what, same, opened, dropping, answer, tmp_path):  # noqa: F811
    p, d = _project(tmp_path, "main" if what == "draft" else "novella")
    p.activate_subproject(None)
    dropping.keep = False
    old = d if what == "draft" else p.subprojects[0]
    name, words = old.name, _words(p, what, old)
    me = _kind_of_thing(what, opened, p, d)
    new = _new_one(p, what, same, old)
    newer = _words(p, what, new)
    if what == "draft":                               # open on Write when it is replaced
        me.switch_to_draft(new)
    else:
        me._refresh_subproject_tabs()
        me.switch_subproject(new.id)
    held = p.drafts if what == "draft" else p.subprojects
    answer.to = "Replace"
    _back(me, name)
    assert sorted(answer.buttons) == ["Cancel", "Keep Both", "Replace"] and f"“{new.name}”" in answer.asked[0]
    held = p.drafts if what == "draft" else p.subprojects
    assert [x.name for x in held if x.name in (name, new.name)] == [name]
    back = next(x for x in held if x.name == name)
    assert back.id == old.id and _words(p, what, back) == words
    if what == "draft":
        assert me._active_draft is back
    else:
        assert p.active_subproject_id == back.id and [c.title for c in me.manuscript.chapters] == ["side 1", "side 2", "side 3"]
    (row,) = _rows(me)                                # nothing was erased: the one replaced is in the list
    assert row.startswith(new.name + "\n")
    again = WriterProject.load_project(p.project_path)
    held = again.drafts if what == "draft" else again.subprojects
    assert _words(again, what, next(x for x in held if x.name == name)) == words
    _back(me, new.name)                               # Replace again
    held = p.drafts if what == "draft" else p.subprojects
    assert _words(p, what, next(x for x in held if x.name == new.name)) == newer


@SAME
@THINGS
def test_keep_both_adds_the_date_to_its_name(what, same, opened, dropping, answer, tmp_path):  # noqa: F811
    p, d = _project(tmp_path, "main" if what == "draft" else "novella")
    p.activate_subproject(None)
    day = datetime(2026, 12, 20, 10, 0)
    old = d if what == "draft" else p.subprojects[0]
    for ch in d.chapters:
        ch.updated_at = day.replace(day=3 + ch.number)
        for rev in ch.revisions:
            rev.timestamp = day.replace(day=1)
    d.chapters[1].revisions[1].timestamp = day
    p.save_project(p.project_path)
    if what == "subproject":
        for f in (tmp_path / "subprojects").rglob("*.md"):
            os.utime(f, (day.timestamp() - 9e6,) * 2)
        os.utime(tmp_path / "subprojects" / old.id / "chapters/chapter_002/revision_002.md", (day.timestamp(),) * 2)
    name, words, dropping.keep = old.name, _words(p, what, old), False
    me = _kind_of_thing(what, opened, p, d)
    if what == "subproject":                          # its kind is kept by its id
        from src.models import project_kind as pk
        assert pk.set_manuscript_kind(p, old.id, "podcast")
    new = _new_one(p, what, same, old)
    newer = _words(p, what, new)
    answer.to = "Keep Both"
    _back(me, name)
    dated_name = f"{name} (20 Dec 2026)"
    assert f"“{dated_name}”" in answer.asked[0]
    for project in (p, WriterProject.load_project(p.project_path)):
        held = project.drafts if what == "draft" else project.subprojects
        assert sorted(x.name for x in held) == sorted([new.name, dated_name])
        assert len({x.id for x in held}) == 2
        by_name = {x.name: _words(project, what, x) for x in held}
        if what == "subproject":
            assert pk.kind_of(project, next(x.id for x in held if x.name == dated_name)) == "podcast"
        assert by_name == {new.name: newer, dated_name: words}
        chapters = [c.id for x in held for c in (x.chapters if what == "draft" else x.manuscript.chapters)]
        assert len(set(chapters)) == len(chapters)
    assert not _rows(me)


@THINGS
def test_cancel_leaves_both_as_they_are(what, opened, dropping, answer, tmp_path):  # noqa: F811
    p, d = _project(tmp_path, "main" if what == "draft" else "novella")
    p.activate_subproject(None)
    old = d if what == "draft" else p.subprojects[0]
    me = _kind_of_thing(what, opened, p, d)
    _new_one(p, what, "name", old)
    before, rows = _everything(p), _rows(me)
    answer.to = "Cancel"
    _back(me, old.name)
    assert len(answer.asked) == 1 and _everything(p) == before and _rows(me) == rows


@pytest.mark.parametrize("to, same", (("", ""), ("Replace", "name"), ("Replace", "id"), ("Keep Both", "name"),
                                      ("Keep Both", "id")))
@THINGS
def test_one_that_cannot_be_saved_is_still_deleted(what, to, same, opened, dropping, yes, answer,  # noqa: F811
                                                   monkeypatch, tmp_path):
    p, d = _project(tmp_path, "main" if what == "draft" else "novella")
    p.activate_subproject(None)
    p.save_project(p.project_path)
    old = d if what == "draft" else p.subprojects[0]
    words = _words(p, what, old)
    me = opened("novel", project=p).me
    window = Window(me, p)
    if what == "draft":
        assert _drop_draft(me, d)
    else:
        _drop_side(me)
    if to:
        new = _new_one(p, what, same, old)
        if what == "draft":
            me.switch_to_draft(new)
        else:
            me.switch_subproject(new.id)
    p.save_project(p.project_path)
    before, rows = _everything(p), _rows(me)
    subs, drafts, active = list(p.subprojects), list(p.drafts), me._active_draft
    room = _full(monkeypatch, window.current_project)
    answer.to = to
    _back(me, old.name)
    assert _everything(p) == before and _rows(me) == rows
    assert len(p.subprojects) == len(subs) and all(a is b for a, b in zip(p.subprojects, subs))
    assert len(p.drafts) == len(drafts) and all(a is b for a, b in zip(p.drafts, drafts))
    assert me._active_draft is active and p.active_subproject_id == (new.id if to and what == "subproject" else None)
    assert "No space left" in yes[-1] and "not put back" in yes[-1]
    room()                                            # and with room it can be
    _back(me, old.name)
    again = WriterProject.load_project(p.project_path)
    held = again.drafts if what == "draft" else again.subprojects
    assert words in [_words(again, what, x) for x in held]


@pytest.mark.parametrize("to, same", (("", ""), ("Replace", "id"), ("Replace", "name")))
@pytest.mark.parametrize("after", range(4))
def test_the_disk_stops_part_way_and_no_subproject_is_lost(after, to, same, opened, dropping, yes, answer,  # noqa: F811
                                                           disk, tmp_path):
    p, _d = _project(tmp_path, "novella")
    p.activate_subproject(None)
    old = p.subprojects[0]
    me = _open(opened, p)
    _drop_side(me)
    if to:
        _new_one(p, "subproject", same, old)

    def held():
        return sorted((f.name, f.read_bytes()) for f in (tmp_path / "subprojects").rglob("*.md"))
    same_words = held()
    disk.goes_after(after)
    answer.to = to
    _back(me, "Side")
    assert held() == same_words
    disk.no = lambda src: False
    p.save_project(p.project_path)
    again = WriterProject.load_project(p.project_path)
    me = _open(opened, again)
    found = [c.content for s in again.subprojects for c in s.manuscript.chapters]
    side = [f"side{i}, second words." for i in (1, 2, 3)]
    assert found.count(side[0]) + sum(r.startswith("Side\n") and "9 words" in r for r in _rows(me)) == 1
    if to:
        assert found.count("Newer words.") + sum("2 words" in r for r in _rows(me)) == 1
    for sub in again.subprojects:                     # each has its own words
        assert [c.content for c in sub.manuscript.chapters] in (side, ["Newer words."])


@THINGS
def test_a_record_that_cannot_be_written_refuses_the_drop(what, opened, dropping, yes, monkeypatch, tmp_path):  # noqa: F811
    from src.data import safe_store
    p, d = _project(tmp_path, "main" if what == "draft" else "novella")
    me = _open(opened, p)
    if what == "subproject":
        me.switch_subproject(None)
    p.save_project(p.project_path)
    dropping.keep = False
    told = []
    monkeypatch.setattr(QMessageBox, "critical", staticmethod(lambda *a, **k: told.append(a[2])))
    before, drafts, subs = _everything(p), list(p.drafts), list(p.subprojects)
    real = safe_store.write_text

    def write(path, *a, **k):
        if Path(path).name == RECORD:
            raise OSError(28, "No space left on device")
        return real(path, *a, **k)
    monkeypatch.setattr(safe_store, "write_text", write)
    if what == "draft":
        assert not _drop_draft(me, d)
    else:
        _drop_side(me)
    assert p.drafts == drafts and p.subprojects == subs and _differ(_everything(p), before) == []
    assert not list(tmp_path.rglob("_deleted")) and "No space left" in (yes + told)[-1]


@THINGS
def test_a_drop_that_cannot_be_saved_leaves_nothing_in_the_list(what, opened, dropping, monkeypatch, tmp_path):  # noqa: F811
    p, d, _side = _universe(tmp_path)
    me = opened("novel", project=p).me
    p.save_project(p.project_path)
    monkeypatch.setattr(QMessageBox, "critical", staticmethod(lambda *a, **k: None))
    subs, drafts = list(p.subprojects), list(p.drafts)
    dropping.keep, before = False, _everything(p)
    room = _full(monkeypatch, p)
    if what == "draft":
        assert not _drop_draft(me, d)
    else:
        _drop_side(me)
    room()
    assert p.drafts == drafts and p.subprojects == subs
    assert _differ(_everything(p), before) == [] and not _rows(me) and not list(tmp_path.rglob(RECORD))
    p.save_project(p.project_path)                    # and what the project holds is what it held
    assert _differ(_everything(p), before) == []


def test_versions_kept_before_this_are_listed_as_what_they_are(opened, yes, tmp_path):  # noqa: F811
    p, _d = _project(tmp_path)
    me = _open(opened, p)
    place = tmp_path / "_deleted/draft_20261220_101500"
    for n in (2, 4):
        (place / f"chapter_{n:03d}").mkdir(parents=True)
        (place / f"chapter_{n:03d}/revision_001.md").write_text("Five words of a draft.")
    before = _files(tmp_path)
    dlg = _window(me)
    (row,) = [dlg.rows.item(i).text() for i in range(dlg.rows.count())]
    assert row.startswith("Versions kept from a dropped draft\n") and "2 chapters" in row
    assert "Deleted 20 December" in row and "10:15 am" in row
    dlg.rows.setCurrentRow(0)
    assert not dlg.put_button.isEnabled()
    assert "_deleted/draft_20261220_101500" in dlg.note.text() and "no draft to put back" in dlg.note.text()
    dlg.deleteLater()
    assert _files(tmp_path) == before


def test_a_subproject_dropped_before_this_comes_back_without_its_drafts(opened, dropping, tmp_path):  # noqa: F811
    p, _d, side = _universe(tmp_path)
    me = _open(opened, p)
    before = _everything(p)
    _drop_side(me)
    (kept,) = (tmp_path / "subprojects/_deleted").iterdir()
    (kept / RECORD).unlink()                          # as the app left it before
    p = WriterProject.load_project(p.project_path)
    me = _open(opened, p)
    dlg = _window(me)
    dlg.rows.setCurrentRow(0)
    assert dlg.rows.item(0).text().startswith("Side\n") and "3 episodes" in dlg.rows.item(0).text()
    assert "draft" in dlg.note.text() and "not kept" in dlg.note.text()
    dlg.deleteLater()
    _back(me, "Side")
    now = _everything(p)
    assert _but_deleted(now).keys() == before.keys()
    far, side_ = now["Saga.writerproj"]["subprojects"]           # last: where it stood was not kept
    assert _differ([side_, far], before["Saga.writerproj"]["subprojects"]) == []
    assert {k: v for k, v in now.items() if k.endswith((".md", ".plots.json", ".studios.json"))} == {
        k: v for k, v in before.items() if k.endswith((".md", ".plots.json", ".studios.json"))}


def test_what_was_deleted_from_it_waits_for_it(opened, dropping, yes, tmp_path):  # noqa: F811
    """A chapter and a draft deleted from a subproject that was then dropped."""
    p, d = _project(tmp_path, "novella")
    me = _open(opened, p)
    _delete(me)
    assert _drop_draft(me, d)
    _drop_side(me)
    dlg = _window(me)
    assert dlg.rows.count() == 3
    for i in range(3):
        dlg.rows.setCurrentRow(i)
        waits = not dlg.rows.item(i).text().startswith("Side\n")
        assert dlg.put_button.isEnabled() is not waits
        assert not waits or "“Side”" in dlg.note.text() and "not in the project" in dlg.note.text()
    dlg.deleteLater()
    _back(me, "Side\n")
    _back(me, "side 2")
    _back(me, "Second try")
    assert _titles(p.subprojects[0].manuscript.chapters) == ["side 1", "side 2", "side 3"]
    assert [x.name for x in p.drafts_for_scope(p.subprojects[0].id)] == ["Second try"] and not _rows(me)


def test_the_app_ended_part_way_and_nothing_of_it_is_lost(opened, dropping, tmp_path):  # noqa: F811
    """The folder is among the subprojects', the project file does not name it: it is not half put
    back by the next opening (its drafts would be lost), and it is in the list."""
    p, d, side = _universe(tmp_path)
    me = _open(opened, p)
    whole = d.model_dump(mode="json")
    _drop_side(me)
    (kept,) = (tmp_path / "subprojects/_deleted").iterdir()
    kept.rename(tmp_path / "subprojects" / side.id)
    p = WriterProject.load_project(p.project_path)
    assert [s.name for s in p.subprojects] == ["Far"]
    me = _open(opened, p)
    assert _rows(me)[0].startswith("Side\n")
    _back(me, "Side")
    assert p.drafts_for_scope(side.id)[0].model_dump(mode="json") == whole and not _rows(me)
    assert not list(tmp_path.rglob(RECORD))


def test_a_project_with_each_kind_deleted_is_safe_and_one_without_is_unchanged(opened, dropping, tmp_path):  # noqa: F811
    import importlib.util
    script = Path(__file__).resolve().parent.parent / "scripts" / "check_project_safety.py"
    spec = importlib.util.spec_from_file_location("safety_for_dropped", script)
    safety = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(safety)
    p, _d, _side = _universe(tmp_path)
    before = _everything(p)
    p = WriterProject.load_project(p.project_path)
    p.save_project(p.project_path)
    assert _everything(p) == before and not list(tmp_path.rglob("_deleted")) and not list(tmp_path.rglob(RECORD))
    me = _open(opened, p)
    _delete(me)
    assert _drop_draft(me, next(x for x in p.drafts if x.name == "Main try"))
    _drop_side(me)
    p.save_project(p.project_path)
    before = _everything(p)
    assert safety.check(Path(p.project_path)) is True
    assert _everything(p) == before and len(_rows(me)) == 3


def test_a_dropped_one_whose_record_cannot_be_read_is_listed_and_left(opened, dropping, tmp_path):  # noqa: F811
    p, d = _project(tmp_path, "novella")
    p.create_draft_from_current("Last")
    me = _open(opened, p)
    assert _drop_draft(me, d)
    _drop_side(me)
    records = list(tmp_path.rglob(RECORD))
    assert len(records) == 2
    for record in records:
        record.write_text("{ half")
    before = _files(tmp_path)
    dlg = _window(me)
    assert dlg.rows.count() == 2
    for i in range(2):
        dlg.rows.setCurrentRow(i)
        assert not dlg.put_button.isEnabled() and "cannot be read" in dlg.note.text() and "_deleted/" in dlg.note.text()
    dlg.deleteLater()
    assert _files(tmp_path) == before


def test_the_dropped_ones_speak_the_kinds_words(opened, dropping, answer, tmp_path):  # noqa: F811
    p, d = _project(tmp_path, "novella")
    main = p.create_draft_from_current("Mine", source=p.get_main_manuscript())
    me = _open(opened, p, "podcast")
    assert _drop_draft(me, main)
    me.switch_subproject(None)
    _drop_side(me)
    p.create_subproject("Side")
    p.create_draft_from_current("Mine")
    dlg = _window(me)
    texts, answer.to = [], "Cancel"
    for i in range(dlg.rows.count()):
        dlg.rows.setCurrentRow(i)
        texts += [dlg.rows.item(i).text(), dlg.note.text(), dlg.head.text()]
        dlg.put_button.click()
    assert len(answer.asked) == 2
    words = " ".join(texts + answer.asked)
    assert "episode" in words.lower() and not re.search("chapter|novella", words.lower())
    hint = dlg.minimumSizeHint()
    assert hint.width() <= 680 and hint.height() <= 400          # 1024 × 600 at 150%
    dlg.deleteLater()


def test_the_window_that_drops_a_subproject_fits_a_small_screen(opened, monkeypatch, tmp_path):  # noqa: F811
    from PyQt6.QtWidgets import QDialog
    p, _d, side = _universe(tmp_path)
    me, sizes = _open(opened, p), []

    def draw(dlg):
        dlg.show()
        sizes.append((dlg.width(), dlg.height()))
        return QDialog.DialogCode.Rejected
    monkeypatch.setattr(QDialog, "exec", draw)
    side.name = "The Lighthouse Keeper's Daughter and the Long Winter"
    me._delete_subproject(side.id)
    assert sizes and sizes[0][0] <= 640 and sizes[0][1] <= 560
    assert side in p.subprojects
