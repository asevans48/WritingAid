"""LF.11: moving chapters moves every folder or none, and no folder is deleted
to make room for another (rule 15). When the disk refuses, each chapter still
names the folder that holds its own files, the order goes back, and the writer
is told. A chapter never saved takes no other chapter's folder.

LF.17: a deleted chapter's folder is kept in the project's ``_deleted`` folder, or
the chapter is not deleted; and folders moved before a save that failed go back, so
the project file never names another chapter's folder.

Invented text, in ``tmp_path``. The disk's refusals are made here: a folder is
known by its inode, so it is the same one whatever it is called just then."""

from __future__ import annotations

import errno
import json
import os
import shutil
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.models.project import Chapter, WriterProject  # noqa: E402
from test_blank_version import app, fresh_session, no_languagetool, opened, said  # noqa: E402,F401
from test_saved_draft_folders import (  # noqa: E402,F401
    N, _add, _bulk, _delete, _down, _files, _insert, _made, _open, _row, _to_first, yes)

COPY = "backup_20260101_101010.md"
SAYS = "Permission denied"


class Disk:
    """The one call that moves a folder, refused when ``no(source)`` is true.
    ``moved`` holds what it did move, in order."""

    def __init__(self, monkeypatch):
        self.moved, self.refused, self.no = [], 0, lambda src: False
        for owner, name in ((os, "rename"), (shutil, "move")):
            monkeypatch.setattr(owner, name, self._asked(getattr(owner, name)))

    def _asked(self, real):
        def move(src, dst, *a, **k):
            if not Path(src).is_dir():                # a file of a save: not ours
                return real(src, dst, *a, **k)
            if self.no(Path(src)):
                self.refused += 1
                raise PermissionError(errno.EACCES, SAYS, str(src))
            self.moved.append((Path(src).name, Path(dst).name))
            return real(src, dst, *a, **k)
        return move

    def keeps(self, folder):
        """The disk will not move this one folder, wherever it is."""
        ino = os.stat(folder).st_ino
        self.no = lambda src: os.stat(src).st_ino == ino

    def goes_after(self, n):
        """The disk moves ``n`` folders, then none (the drive has gone)."""
        start = len(self.moved)
        self.no = lambda src: len(self.moved) - start >= n


@pytest.fixture
def disk(monkeypatch):
    return Disk(monkeypatch)


def _held(p, root):
    """Each chapter's own words, versions and copy, read from the folder it names."""
    for ch in p.manuscript.chapters:
        if ch.title == "My note":
            continue
        name = ch.title.replace("main ", "main")
        folder = root / ch.folder_path
        assert (folder / COPY).read_text() == f"{name}, a copy.", ch.title
        assert [ch.load_revision_content(root, n) for n in (1, 2)] == [
            f"{name}, first words.", f"{name}, second words."]
        assert all(r.file_path.startswith(ch.folder_path + "/") for r in ch.revisions)
    names = [c.folder_path for c in p.manuscript.chapters if c.folder_path]
    assert len(names) == len(set(names))


def _bytes(root, p=None):
    """What is in the files, whatever their folders are called; not the first
    files that a save makes for the chapter just added."""
    new = [f"{c.folder_path}/" for c in p.manuscript.chapters if c.title == "My note"] if p else []
    return sorted((Path(k).name, v) for k, v in _files(root).items() if not k.startswith(tuple(new)))


def _titles(chapters):
    return [c.title for c in chapters]


MOVES = pytest.mark.parametrize("do", (_down, _to_first, _insert), ids=lambda f: f.__name__.strip("_"))


# ── The disk will not move one folder ──────────────────────────────────

@MOVES
@pytest.mark.parametrize("which", (1, 2, 3))
def test_a_refused_move_leaves_every_folder_as_it_was(which, do, opened, said, disk, tmp_path):  # noqa: F811
    p, _d = _made(tmp_path)
    me = _open(opened, p)
    if do is _to_first:                               # one step of it: 3 above 2
        def do(me):
            _row(me, 2)
            me._move_chapter_up()
    before, same, order = _files(tmp_path), _bytes(tmp_path), _titles(p.manuscript.chapters)
    disk.keeps(tmp_path / f"chapters/chapter_{which:03d}")
    do(me)
    assert _bytes(tmp_path, p) == same
    if not disk.refused:                              # that folder had not to move
        _held(p, tmp_path)
        return
    assert _files(tmp_path) == before                 # nothing moved, nothing removed
    assert _titles(me.manuscript.chapters) == order
    assert [me.chapter_list.item(r).text() for r in range(me.chapter_list.count())] == [
        f"{i}. {t}" for i, t in enumerate(order, 1)]
    assert [c.number for c in me.manuscript.chapters] == [1, 2, 3]
    _held(p, tmp_path)
    assert len(said) == 1 and SAYS in said[0] and "Nothing was deleted" in said[0]
    assert ("not added" if do is _insert else "not moved") in said[0]
    # Saved and opened again it is the same; and it moves once the disk allows it.
    p.save_project(p.project_path)
    again = WriterProject.load_project(p.project_path)
    assert _titles(again.manuscript.chapters) == order
    _held(again, tmp_path)
    disk.no = lambda src: False
    do(me)
    assert _titles(me.manuscript.chapters) != order and len(said) == 1
    _held(p, tmp_path)
    assert _bytes(tmp_path, p) == same


@pytest.mark.parametrize("do", (_delete, _bulk), ids=("delete", "bulk"))
def test_after_a_delete_the_others_keep_their_folders(do, opened, yes, disk, tmp_path):  # noqa: F811
    """The chapter asked for goes, as before; the ones after it cannot be renumbered."""
    p, _d = _made(tmp_path)
    me = _open(opened, p)
    last = {k: v for k, v in _files(tmp_path).items() if k.startswith("chapters/chapter_003/")}
    disk.keeps(tmp_path / "chapters/chapter_003")
    do(me)
    assert disk.refused
    left = me.manuscript.chapters
    assert left[-1].folder_path == "chapters/chapter_003" and left[-1].title == "main 3"
    assert {k: v for k, v in _files(tmp_path).items() if k.startswith("chapters/chapter_003/")} == last
    _held(p, tmp_path)
    assert SAYS in yes[-1] and "Nothing else was deleted" in yes[-1]
    # A new one at the end, whose number names that folder, does not take it.
    _add(me)
    new = me.manuscript.chapters[-1]
    new.content = "Words of the new one."
    if do is _bulk:                                   # its number is 2: number 3 comes next
        _add(me)
        me.manuscript.chapters[-1].content = "Words of the newest."
    p.save_project(p.project_path)
    assert {k: v for k, v in _files(tmp_path).items() if k.startswith("chapters/chapter_003/")
            and not k.endswith("plan.md")}.items() >= last.items()
    disk.no = lambda src: False                       # the disk allows it: opening puts it right
    again = WriterProject.load_project(p.project_path)
    assert _titles(again.manuscript.chapters) == _titles(me.manuscript.chapters)
    old = next(c for c in again.manuscript.chapters if c.title == "main 3")
    assert old.content == "main3, second words."
    assert (tmp_path / old.folder_path / COPY).read_text() == "main3, a copy."
    assert again.manuscript.chapters[-1].content.startswith("Words of the new")


# ── Nor put back what it had moved ─────────────────────────────────────

@pytest.mark.parametrize("after", range(6))
@MOVES
def test_when_it_cannot_be_put_back_nothing_more_is_done(do, after, opened, said, disk, tmp_path):  # noqa: F811
    p, _d = _made(tmp_path)
    me = _open(opened, p)
    before, order = _bytes(tmp_path), _titles(p.manuscript.chapters)
    disk.goes_after(after)
    do(me)
    assert _bytes(tmp_path, p) == before
    _held(p, tmp_path)
    if not disk.refused:
        return
    assert len(disk.moved) == after                   # not one more was moved
    # What is saved is what the disk has, and it opens with every chapter's own.
    p.save_project(p.project_path)
    stored = json.loads(Path(p.project_path).read_text())["manuscript"]["chapters"]
    for ch in stored:
        assert not ch["folder_path"] or (tmp_path / ch["folder_path"]).is_dir()
    disk.no = lambda src: False
    again = WriterProject.load_project(p.project_path)
    if do is not _to_first:                           # (two moves: the first may have been made)
        assert _titles(again.manuscript.chapters) == order
    _held(again, tmp_path)
    assert all(c.content == f"{c.title.replace(' ', '')}, second words."
               for c in again.manuscript.chapters)


def test_a_drive_that_has_gone_moves_no_chapter(opened, said, tmp_path):  # noqa: F811
    """Its folders are not seen, so the chapters used to be given each other's names
    in memory; with the drive back, a save wrote one's words over another's."""
    home = tmp_path / "drive"
    home.mkdir()
    p, _d = _made(home)
    me = opened("novel", project=p).me                # no save: it would make the folders anew
    before = _files(home)
    home.rename(tmp_path / "away")
    _down(me)
    (tmp_path / "away").rename(home)
    assert _files(home) == before and _titles(p.manuscript.chapters) == ["main 1", "main 2", "main 3"]
    _held(p, home)
    assert len(said) == 1 and "not there" in said[0]
    p.save_project(p.project_path)
    _held(WriterProject.load_project(p.project_path), home)


def test_dragging_several_places_is_one_move(opened, said, disk, tmp_path):  # noqa: F811
    p, _d = _made(tmp_path)
    me = _open(opened, p)
    reorder = me.manuscript_tree.reorder
    before = _files(tmp_path)
    disk.keeps(tmp_path / "chapters/chapter_001")     # only the last step of three-to-first needs it
    reorder(["main3"], None, 0)
    assert _files(tmp_path) == before and len(said) == 1
    assert _titles(me.manuscript.chapters) == ["main 1", "main 2", "main 3"]
    disk.no = lambda src: False
    reorder(["main3"], None, 0)
    assert _titles(me.manuscript.chapters) == ["main 3", "main 1", "main 2"]
    _held(p, tmp_path)


# ── A chapter that was never saved ─────────────────────────────────────

def test_one_never_saved_takes_no_neighbours_folder(opened, said, tmp_path):  # noqa: F811
    """Inserted, then moved past every neighbour with no save between."""
    p, _d = _made(tmp_path)
    me = opened("novel", project=p).me                # nothing saves it here
    before = _bytes(tmp_path)
    _insert(me)
    new = me.manuscript.chapters[1]
    for step in (me._move_chapter_up, *[me._move_chapter_down] * 3, *[me._move_chapter_up] * 3):
        step()
        _held(p, tmp_path)
        assert _bytes(tmp_path) == before
        assert not (tmp_path / new.folder_path).exists()
    new.content = "Its first words."
    p.save_project(p.project_path)
    again = WriterProject.load_project(p.project_path)
    _held(again, tmp_path)
    assert again.manuscript.chapters[0].content == "Its first words."


# ── A folder no chapter uses is in the way ─────────────────────────────

@pytest.mark.parametrize("do", (_insert, _delete), ids=("insert", "delete"))
def test_a_folder_in_the_way_is_kept(do, opened, yes, tmp_path):  # noqa: F811
    """Or, in the folder of the chapter deleted, a file the app did not put there (LF.17)."""
    p, _d = _made(tmp_path)
    me = _open(opened, p)
    if do is _insert:
        stray = tmp_path / "chapters/chapter_004"     # left there by something else
        stray.mkdir()
    else:
        stray = tmp_path / "chapters/chapter_002"
    (stray / "found.txt").write_text("Somebody's words.")
    do(me)
    kept = [f for f in tmp_path.rglob("found.txt")]
    assert [f.read_text() for f in kept] == ["Somebody's words."]
    if do is _insert:
        assert kept[0].parent.name == f"{stray.name}_2"
    else:
        assert kept[0].parent.parent == tmp_path / "_deleted"
    _held(p, tmp_path)


# ── A move the disk allows, and the project file ───────────────────────

def test_a_move_the_disk_allows_ends_with_the_same_folders(opened, said, disk, tmp_path):  # noqa: F811
    p, _d = _made(tmp_path)
    me = _open(opened, p)
    was = {n: {k.rsplit("/", 1)[1]: v for k, v in _files(tmp_path).items()
               if k.startswith(f"chapters/chapter_{n:03d}/")} for n in (1, 2, 3)}
    _to_first(me)
    now = {n: {k.rsplit("/", 1)[1]: v for k, v in _files(tmp_path).items()
               if k.startswith(f"chapters/chapter_{n:03d}/")} for n in (1, 2, 3)}
    assert now == {1: was[3], 2: was[1], 3: was[2]} and not said
    assert {f.name for f in (tmp_path / "chapters").iterdir()} == {
        "chapter_001", "chapter_002", "chapter_003"}


def test_a_chapter_named_for_another_place_keeps_its_own_folder_when_opened(tmp_path):
    """What a refused move can leave: number 1's folder is not chapter_001, and
    chapter_001 is another's. Opening gave the first the other's folder."""
    p, _d = _made(tmp_path)
    path = Path(p.project_path)
    root = tmp_path / "chapters"
    (root / "chapter_001").rename(root / "_tmp_relocate_x")
    (root / "chapter_002").rename(root / "chapter_001")
    text = path.read_text().replace('"chapters/chapter_001', '"chapters/_tmp_relocate_x') \
        .replace('"chapters/chapter_002', '"chapters/chapter_001')      # not the novella's
    path.write_text(text)
    before = _bytes(tmp_path)
    again = WriterProject.load_project(str(path))
    _held(again, tmp_path)
    assert _titles(again.manuscript.chapters) == ["main 1", "main 2", "main 3"]
    assert _bytes(tmp_path) == before


# ── The parts alone ────────────────────────────────────────────────────

def test_one_chapter_moved_by_itself_deletes_nothing(tmp_path):
    """``Chapter``'s own two steps, whoever calls them: chapter 2 still has its
    folder when chapter 1 comes to take the name."""
    p, _d = _made(tmp_path)
    before = _bytes(tmp_path)
    first = p.manuscript.chapters[0]
    assert first.relocate_to_number(2, tmp_path)
    first.finalize_relocation(tmp_path)
    assert _bytes(tmp_path) == before
    _held(p, tmp_path)


def test_a_folder_of_another_manuscript_is_not_taken(tmp_path):
    from src.models import folder_moves
    p, _d = _made(tmp_path)
    before, chapters = _files(tmp_path), p.manuscript.chapters
    with pytest.raises(folder_moves.Refused) as e:
        folder_moves.renumber([chapters[1], chapters[0], chapters[2]], tmp_path,
                              taken=["chapters/chapter_002"])
    assert e.value.back and _files(tmp_path) == before
    assert [c.number for c in chapters] == [1, 2, 3]
    _held(p, tmp_path)


def test_the_writer_is_told_in_the_kinds_words(opened, said, disk, tmp_path):  # noqa: F811
    p, _d = _made(tmp_path)
    me = _open(opened, p, "podcast")
    disk.keeps(tmp_path / "chapters/chapter_002")
    _down(me)
    text, why = said[0].split("The disk said: ")
    assert "The episodes were not moved" in text and "chapter" not in text.lower()
    assert SAYS in why


# ── A deleted chapter is kept (LF.17) ──────────────────────────────────

def _kept(root):
    """What is in each folder of ``_deleted``: its name, and its files with their bytes."""
    room = root / "_deleted"
    return {d.name: _inside(d) for d in sorted(room.iterdir())} if room.is_dir() else {}


def _inside(folder):
    return {f.relative_to(folder).as_posix(): f.read_bytes() for f in folder.rglob("*") if f.is_file()}


@pytest.mark.parametrize("where", ("main", "novella"))
def test_a_deleted_chapters_folder_is_kept_whole(where, opened, yes, tmp_path):  # noqa: F811
    """Twice the second chapter, in the same second: neither is written over."""
    p, _d = _made(tmp_path, where)
    me = _open(opened, p)
    root = tmp_path / p.manuscript.folder_root
    (root / "chapter_002/letters").mkdir()
    (root / "chapter_002/letters/one.txt").write_text("Put there by hand.")
    second, third = _inside(root / "chapter_002"), _inside(root / "chapter_003")
    assert len(second) >= 4                           # two versions, a saved copy, the letter

    def files():                                      # and one more in each: LF.24's record
        return [{k: v for k, v in f.items() if k != "deleted.json"}
                for f in _kept(tmp_path).values() if "deleted.json" in f]
    _delete(me)
    assert files() == [second]
    assert _inside(root / "chapter_002") == third and not (root / "chapter_003").exists()
    _delete(me)
    kept = _kept(tmp_path)
    assert len(kept) == 2 and len(files()) == 2 and second in files() and third in files()
    whose = f"{p.active_subproject_id}_" if where == "novella" else ""
    assert all(name.startswith(f"{whose}chapter_002_") for name in kept)
    # Nothing reads them as chapters, and opening and saving leave them alone.
    again = WriterProject.load_project(p.project_path)
    assert _titles(again.manuscript.chapters) == [f"{'main' if where == 'main' else 'side'} 1"]
    assert len(again.subprojects) == 1 and len(again.all_chapters()) == 4
    again.save_project(again.project_path)
    assert _kept(tmp_path) == kept


def test_what_was_typed_last_is_in_the_folder_that_is_kept(opened, yes, tmp_path):  # noqa: F811
    p, _d = _made(tmp_path)
    me = _open(opened, p)
    me.open_chapter("main2")
    me.current_chapter_editor.editor.setPlainText("Typed since the last save.")
    _delete(me)
    (kept,) = _kept(tmp_path).values()
    assert kept["revision_002.md"] == b"Typed since the last save."
    assert kept["revision_001.md"] == b"main2, first words."


@pytest.mark.parametrize("do", (_delete, _bulk), ids=("delete", "bulk"))
def test_a_delete_the_disk_refuses_deletes_nothing(do, opened, yes, disk, tmp_path):  # noqa: F811
    p, _d = _made(tmp_path)
    me = _open(opened, p)
    before = _files(tmp_path)
    disk.keeps(tmp_path / "chapters/chapter_002")     # the second of the two that _bulk cuts
    if do is _bulk:
        assert me._delete_chapters_by_ids(["main1", "main2"]) == 0
    else:
        do(me)
    assert disk.refused and _files(tmp_path) == before and not (tmp_path / "_deleted").exists()
    assert _titles(me.manuscript.chapters) == ["main 1", "main 2", "main 3"]
    assert me.chapter_list.count() == 3
    _held(p, tmp_path)
    assert SAYS in yes[-1] and "still in it" in yes[-1] and "Nothing was deleted" in yes[-1]
    # One added at the end after it writes in no folder that was there.
    _add(me)
    me.manuscript.chapters[-1].content = "Words of the new one."
    p.save_project(p.project_path)
    assert _files(tmp_path).items() >= before.items()
    again = WriterProject.load_project(p.project_path)
    _held(again, tmp_path)
    assert again.manuscript.chapters[-1].content == "Words of the new one."


@pytest.mark.parametrize("way", ("save", "blank version"))
def test_a_new_chapter_does_not_write_in_a_folder_left_behind(way, opened, said, tmp_path):  # noqa: F811
    """What an older delete the disk refused has left: number 4's folder, with words in it."""
    p, _d = _made(tmp_path)
    left = tmp_path / "chapters/chapter_004"
    left.mkdir()
    (left / "revision_001.md").write_text("Somebody's words.")
    me = opened("novel", project=p).me
    _add(me)
    new = me.manuscript.chapters[-1]
    new.content = "Words of the new one."
    if way == "blank version":
        from src.models import blank_version, own_files
        blank_version.start(new, own_files.files_dir(new, tmp_path, p), "Blank", "")
    p.save_project(p.project_path)
    assert _inside(left) == {"revision_001.md": b"Somebody's words."}
    again = WriterProject.load_project(p.project_path).manuscript.chapters[-1]
    assert again.folder_path == "chapters/chapter_004_2"
    assert again.load_revision_content(tmp_path, 1) == "Words of the new one."


@pytest.mark.parametrize("kind", ("novel", "podcast"))
def test_the_question_says_the_folder_is_kept(kind, opened, yes, tmp_path):  # noqa: F811
    p, _d = _made(tmp_path)
    _delete(_open(opened, p, kind))
    assert "Chapter 2: 'main 2'" in yes[0] if kind == "novel" else "Episode 2: 'main 2'" in yes[0]
    assert "“_deleted” folder" in yes[0] and "kept" in yes[0] and "its 2 versions" in yes[0]
    assert "permanently" not in yes[0] and "annotations" in yes[0]
    assert kind == "novel" or "chapter" not in yes[0].lower()


# ── The save after a move fails (LF.17) ────────────────────────────────

class Window:
    """What ``MainWindow``'s own autosave asks of its window."""

    def __init__(self, me, p):
        self.manuscript_editor, self.current_project, self._loading_project = me, p, False
        me.chapter_switched.connect(self.save)

    def save(self):
        from src.ui.main_window import MainWindow
        MainWindow._auto_save_project(self)

    def _collect_project_data(self):
        self.manuscript_editor.get_manuscript()

    def setWindowTitle(self, _text):
        pass


def _full(monkeypatch, p):
    """The disk will not write the project file; what it did write stays."""
    real = os.replace

    def replace(src, dst, *a, **k):
        if str(dst) == str(p.project_path):
            raise OSError(errno.ENOSPC, "No space left on device")
        return real(src, dst, *a, **k)
    monkeypatch.setattr(os, "replace", replace)
    return lambda: monkeypatch.setattr(os, "replace", real)


def _up(me):
    _row(me, 2)
    me._move_chapter_up()


CHANGES = pytest.mark.parametrize("do", (_down, _up, _insert, _delete, _bulk), ids=lambda f: f.__name__.strip("_"))


@CHANGES
def test_a_change_that_cannot_be_saved_is_undone(do, opened, yes, monkeypatch, tmp_path):  # noqa: F811
    p, _d = _made(tmp_path)
    me = opened("novel", project=p).me
    me.open_chapter("main2")                          # its page closes when it is deleted
    window = Window(me, p)                            # held: Qt keeps no hold of it
    p.save_project(p.project_path)
    before = _files(tmp_path)
    room = _full(monkeypatch, window.current_project)
    if do is _bulk:
        assert me._delete_chapters_by_ids(["main1", "main2"]) == 0
    else:
        do(me)
    assert _files(tmp_path) == before
    assert _titles(me.manuscript.chapters) == ["main 1", "main 2", "main 3"]
    assert [me.chapter_list.item(r).text() for r in range(me.chapter_list.count())] == [
        "1. main 1", "2. main 2", "3. main 3"]
    assert me.current_chapter_editor.chapter.id == {_down: "main1", _up: "main3"}.get(do, "main2")   # the one chosen
    _held(p, tmp_path)
    assert "No space left" in yes[-1] and "could not be saved" in yes[-1] and "undone" in yes[-1]
    # Closed with nothing saved, and opened: every chapter's words are under its own title.
    again = WriterProject.load_project(p.project_path)
    assert {c.title: c.content for c in again.manuscript.chapters} == {
        f"main {i}": f"main{i}, second words." for i in (1, 2, 3)}
    _held(again, tmp_path)
    # With room again the same change is made, and saved.
    room()
    told = len(yes)
    do(me)
    assert len(yes) == told + (do is _delete)         # its question, and nothing else
    again = WriterProject.load_project(p.project_path)
    assert _titles(again.manuscript.chapters) == _titles(me.manuscript.chapters) != ["main 1", "main 2", "main 3"]
    assert all(c.content == f"{c.title.replace(' ', '')}, second words."
               for c in again.manuscript.chapters if c.title != "My note")


@pytest.mark.parametrize("do", (_down, _delete), ids=("down", "delete"))
def test_when_it_cannot_be_undone_the_writer_is_told_not_to_close(do, opened, yes, disk, monkeypatch, tmp_path):  # noqa: F811
    """Saving failed, and the folders will not go back: the window has the change, and says so."""
    p, _d = _made(tmp_path)
    me = opened("novel", project=p).me
    window = Window(me, p)                            # held: Qt keeps no hold of it
    p.save_project(p.project_path)
    same = _bytes(tmp_path)
    room = _full(monkeypatch, p)
    disk.goes_after(3 if do is _down else 2)          # as many as the change needs, and no more
    do(me)
    assert disk.refused == 1 and "Do not close" in yes[-1] and "No space left" in yes[-1]
    after = _bytes(tmp_path)
    if do is not _down:                               # LF.24: what it had is in the folder that is kept
        (record,) = [x for x in after if x[0] == "deleted.json"]
        after.remove(record)
    assert after == same
    _held(p, tmp_path)
    room()
    disk.no = lambda src: False
    p.save_project(p.project_path)                    # what the message asks for
    again = WriterProject.load_project(p.project_path)
    _held(again, tmp_path)
    assert _titles(again.manuscript.chapters) == (
        ["main 2", "main 1", "main 3"] if do is _down else ["main 1", "main 3"])


def test_a_save_that_failed_after_the_file_was_written_keeps_the_change(opened, said, monkeypatch, tmp_path):  # noqa: F811
    """The project file has the new order: folders put back then would be the fault itself."""
    from src.data import change_store
    p, _d = _made(tmp_path)
    me = opened("novel", project=p).me
    window = Window(me, p)                            # held: Qt keeps no hold of it

    def carry(*_a, **_k):
        raise OSError(errno.EIO, "Input/output error")
    monkeypatch.setattr(change_store, "carry", carry)
    _down(me)
    monkeypatch.undo()
    again = WriterProject.load_project(p.project_path)
    assert _titles(again.manuscript.chapters) == ["main 2", "main 1", "main 3"] == _titles(me.manuscript.chapters)
    _held(again, tmp_path)


def test_a_folder_renamed_on_opening_goes_back_when_the_save_fails(monkeypatch, tmp_path):
    """Opening renames a folder for its chapter's number, then saves. When that
    failed, the next open found no folder and a save wrote nothing over the words."""
    p, _d = _made(tmp_path)
    path = Path(p.project_path)
    (tmp_path / "chapters/chapter_003").rename(tmp_path / "chapters/chapter_003_2")
    path.write_text(path.read_text().replace('"chapters/chapter_003', '"chapters/chapter_003_2'))
    before = _files(tmp_path)
    room = _full(monkeypatch, p)
    first = WriterProject.load_project(str(path))
    assert _files(tmp_path) == before
    _held(first, tmp_path)
    room()
    for _ in range(2):
        again = WriterProject.load_project(str(path))
        again.save_project(str(path))
        assert again.manuscript.chapters[2].content == "main3, second words."
        _held(again, tmp_path)


def test_a_folder_already_renamed_for_its_number_is_read(tmp_path):
    """The app ended between the two: the file still has the old name. The chapter
    opened empty, and the save wrote that over its words."""
    p, _d = _made(tmp_path)
    path = Path(p.project_path)
    path.write_text(path.read_text().replace('"chapters/chapter_003', '"chapters/chapter_003_2'))
    for _ in range(2):
        again = WriterProject.load_project(str(path))
        assert again.manuscript.chapters[2].content == "main3, second words."
        again.save_project(str(path))
        _held(again, tmp_path)


# ── What reads a project does not read _deleted (LF.17) ────────────────

def test_nothing_takes_what_was_deleted_for_a_chapter(opened, yes, tmp_path):  # noqa: F811
    import contextlib
    import io
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import check_project_safety
    p, _d = _made(tmp_path)
    me = _open(opened, p)
    _delete(me)
    kept, path = _kept(tmp_path), Path(p.project_path)
    assert len(kept) == 1

    def stored():
        data = json.loads(path.read_text(encoding="utf-8"))
        data.pop("updated_at")
        return data
    was, files = stored(), _files(tmp_path)
    WriterProject.load_project(str(path)).save_project(str(path))
    assert stored() == was and _files(tmp_path) == files and "_deleted" not in path.read_text()
    assert "main 2" not in _titles(me.manuscript.chapters)
    assert not any("main2" in t for t in p.chapter_texts().values())      # what search and export read
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        safe = check_project_safety.check(path, screens=False)
    assert safe, out.getvalue()
    assert _kept(tmp_path) == kept
