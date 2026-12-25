"""LF.8e: nothing done to the chapters of a saved draft of the manuscript
touches a file that was on disk (rule 15); one deleted is written in a folder of
its own in ``_deleted`` (LF.24). The main manuscript's and a novella's own
chapters move and delete their own folders, as before.

Invented text, in ``tmp_path``; the page is the app's own, its questions are
answered here and never shown."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PyQt6.QtWidgets import QMessageBox  # noqa: E402

from src.models.project import Chapter, WriterProject  # noqa: E402
from test_blank_version import app, fresh_session, no_languagetool, opened, said  # noqa: E402,F401

N = 3


def _files(root):
    """Every file under the project's folder, with its bytes; not the project
    file (and a novella's copy of its part of it), which a save writes, nor the
    diaries of what was opened when."""
    written = ("Saga.writerproj", "subproject.json", "companion_state.json", "writing_habit.json")
    return {f.relative_to(root).as_posix(): f.read_bytes()
            for f in Path(root).rglob("*") if f.is_file() and f.name not in written}


def _fill(ms, scope):
    for i in range(1, N + 1):
        ms.chapters.append(Chapter(id=f"{scope}{i}", number=i, title=f"{scope} {i}",
                                   content=f"{scope}{i}, first words.",
                                   folder_root=ms.folder_root))


def _made(tmp_path, where="main"):
    """Main chapters and a novella's, each with two versions and a saved copy,
    and a saved draft of one of the two, with words of its own."""
    p = WriterProject(name="Saga")
    _fill(p.manuscript, "main")
    side = p.create_subproject("Side")
    _fill(side.manuscript, "side")
    path = str(tmp_path / "Saga.writerproj")
    p.save_project(path)
    for _s, ch in p.all_chapters():
        ch.content, ch.word_count = f"{ch.id}, second words.", 3
        ch.add_revision("Second", project_dir=tmp_path)
        (tmp_path / ch.folder_path / "backup_20260101_101010.md").write_text(f"{ch.id}, a copy.")
    if where == "novella":
        p.activate_subproject(side.id)
    d = p.create_draft_from_current("Second try")
    for ch in d.chapters:
        ch.title, ch.content = f"draft {ch.number}", f"The draft's own words, {ch.number}."
        ch.revisions[-1].content = ch.content
    p.save_project(path)
    p.save_project(path)                              # the saved copies settle
    return p, d


@pytest.fixture
def yes(monkeypatch, said):  # noqa: F811
    """Every question is answered Yes; what each said."""
    asked = []

    def answer(_parent, _title, text, *_a, **_k):
        asked.append(text)
        return QMessageBox.StandardButton.Yes
    monkeypatch.setattr(QMessageBox, "warning", staticmethod(answer))
    return asked


def _open(opened, p, kind="novel"):  # noqa: F811
    """The Write screen, saving when the window does: after each change."""
    me = opened(kind, project=p).me
    me.chapter_switched.connect(lambda: (me.get_manuscript(), p.save_project(p.project_path)))
    return me


def _row(me, row):
    me.chapter_list.setCurrentRow(row)


def _delete(me):
    _row(me, 1)
    me._remove_chapter()


def _bulk(me):
    assert me._delete_chapters_by_ids([c.id for c in me.manuscript.chapters[:2]]) == 2


def _to_first(me):
    for row in (2, 1):
        _row(me, row)
        me._move_chapter_up()


def _down(me):
    _row(me, 0)
    me._move_chapter_down()


def _insert(me):                                      # titled "My note", by ``said``
    _row(me, 1)
    me._insert_chapter()


def _add(me):
    me._add_chapter()


def _all(me):
    for do in (_insert, _to_first, _delete):
        do(me)


#: What is done, and the chapters' titles after it ("x" stands for draft, main or side).
DONE = {_delete: ["x 1", "x 3"], _bulk: ["x 3"], _to_first: ["x 3", "x 1", "x 2"],
        _down: ["x 2", "x 1", "x 3"], _insert: ["x 1", "My note", "x 2", "x 3"],
        _add: ["x 1", "x 2", "x 3", "My note"], _all: ["x 2", "My note", "x 3"]}
ways = pytest.mark.parametrize("do", list(DONE), ids=lambda f: f.__name__.strip("_"))


def _gone(root, do):
    """Every file but those LF.24 wrote for the draft's chapters that were
    deleted: each in a folder of its own, with its record and its words."""
    gone = {_delete: [2], _bulk: [1, 2], _all: [1]}.get(do, [])
    kept = sorted((root / "_deleted").iterdir()) if gone else []
    words = {json.loads((f / "deleted.json").read_text())["title"]: (f / "revision_002.md").read_text() for f in kept}
    assert words == {f"draft {n}": f"The draft's own words, {n}." for n in gone} and len(kept) == len(gone)
    return {k: v for k, v in _files(root).items() if not gone or not k.startswith("_deleted/")}


def _titles(do, name):
    return [t.replace("x", name) for t in DONE[do]]


# ── A saved draft ──────────────────────────────────────────────────────

@ways
@pytest.mark.parametrize("where", ("main", "novella"))
def test_a_saved_drafts_chapters_change_and_no_file_does(where, do, opened, yes, tmp_path):  # noqa: F811
    p, d = _made(tmp_path, where)
    me = _open(opened, p)
    me.switch_to_draft(d)
    words = {c.title: c.content for c in d.chapters} | {"My note": ""}
    before = _files(tmp_path)
    do(me)
    assert _gone(tmp_path, do) == before
    # The draft changed as asked, in memory and once saved and opened again.
    me.get_manuscript()
    p.save_project(p.project_path)
    again = WriterProject.load_project(p.project_path)
    for chapters in (d.chapters, again.drafts[0].chapters):
        assert [c.title for c in chapters] == _titles(do, "draft")
        assert [c.number for c in chapters] == list(range(1, len(chapters) + 1))
        assert [c.content for c in chapters] == [words[c.title] for c in chapters]
        assert _no_paths(chapters)
    # The manuscript's chapters, their versions and their saved copies are as they were.
    assert _gone(tmp_path, do) == before
    me.switch_to_main_manuscript()
    for project in (p, again):
        assert len(project.all_chapters()) == 2 * N
        for _s, ch in project.all_chapters():
            assert ch.content == f"{ch.id}, second words."
            assert [ch.load_revision_content(tmp_path, n) for n in (1, 2)] == [
                f"{ch.id}, first words.", f"{ch.id}, second words."]
            assert ch.get_backup_timestamps(tmp_path)


def _no_paths(chapters):
    return not any([c.folder_path or c.file_path or [r for r in c.revisions if r.file_path]
                    for c in chapters])


def _stained(p, d):
    """As the older code left them: each with the main chapter's folder."""
    for ch in d.chapters:
        ch.folder_path = f"chapters/chapter_{ch.number:03d}"
        ch.file_path = f"{ch.folder_path}/revision_002.md"
        for r in ch.revisions:
            r.file_path = f"{ch.folder_path}/revision_{r.revision_number:03d}.md"
    p.save_project(p.project_path)
    return WriterProject.load_project(p.project_path)


@ways
def test_one_given_a_main_folder_before_changes_no_file(do, opened, yes, tmp_path):  # noqa: F811
    p = _stained(*_made(tmp_path))
    me = _open(opened, p)
    me.switch_to_draft(p.drafts[0])
    before = _files(tmp_path)
    do(me)
    assert _gone(tmp_path, do) == before and _no_paths(me.manuscript.chapters)


def test_it_lets_go_of_the_path_only_when_the_draft_is_opened(opened, tmp_path):  # noqa: F811
    p = _stained(*_made(tmp_path))
    d = p.drafts[0]
    assert d.chapters[0].folder_path == p.manuscript.chapters[0].folder_path
    me = _open(opened, p)
    before, own = _files(tmp_path), [(c.content, [r.content for r in c.revisions]) for c in d.chapters]
    me.switch_to_draft(d)
    assert _no_paths(d.chapters) and _files(tmp_path) == before
    assert [(c.content, [r.content for r in c.revisions]) for c in d.chapters] == own


def test_deleting_its_earlier_version_leaves_the_main_ones_file(opened, yes, tmp_path, monkeypatch):  # noqa: F811
    """Its versions named the main chapter's files, and one deleted took the file."""
    from src.ui.revision_dialog import RevisionDialog
    p = _stained(*_made(tmp_path))
    me = _open(opened, p)
    me.switch_to_draft(p.drafts[0])
    before = _files(tmp_path)

    def press(dlg):
        for row in range(dlg.revision_list.count()):
            if dlg.revision_list.item(row).data(256) == 1:
                dlg.revision_list.setCurrentRow(row)
        dlg._delete_selected()
    monkeypatch.setattr(RevisionDialog, "exec", press)
    me._view_revisions_from_context()
    assert [r.revision_number for r in me.manuscript.chapters[0].revisions] == [2]
    assert _files(tmp_path) == before


@pytest.mark.parametrize("kind", ("novel", "podcast"))
def test_the_question_says_what_is_true(kind, opened, yes, tmp_path):  # noqa: F811
    p, d = _made(tmp_path)
    me = _open(opened, p, kind)
    me.switch_to_draft(d)
    _delete(me)
    word, Word = ("chapter", "Chapter") if kind == "novel" else ("episode", "Episode")
    text = yes[-1]
    assert f"{Word} 2: “draft 2”" in text and "the draft “Second try”" in text
    assert "2 versions" in text and "not touched" in text
    assert "put it back from File ▸ Put Back Deleted…" in text and "cannot be undone" not in text      # LF.24
    assert "folder" not in text and "disk" not in text
    assert kind == "novel" or word in text and "chapter" not in text.lower()


def test_cutting_several_says_so_too(opened, yes, tmp_path):  # noqa: F811
    from PyQt6.QtWidgets import QLabel
    from src.ui.bulk_cut_chapters_dialog import BulkCutChaptersDialog
    from src.ui.kind_words import kids
    p, d = _made(tmp_path)

    def says(chapters):
        dlg = BulkCutChaptersDialog(chapters, project_dir=tmp_path, project_name="Saga", project=p)
        words = " ".join(label.text() for label in kids(dlg, QLabel))
        dlg.deleteLater()
        return words
    own = says(p.manuscript.chapters)                 # LF.17: moved and kept, not deleted
    assert "“_deleted” folder" in own and "kept" in own and "from disk" not in own
    text = says(d.chapters)
    assert "from disk" not in text and "_deleted" not in text and "Second try" in text and "not touched" in text


# ── In the model, whoever calls ────────────────────────────────────────

def test_a_drafts_chapter_can_neither_delete_nor_move_a_folder(tmp_path):
    p = _stained(*_made(tmp_path))
    before = _files(tmp_path)
    for ch in p.drafts[0].chapters:
        assert ch.delete_folder(tmp_path) is False
        ch.relocate_to_number(ch.number + 1, tmp_path)
    for ch in p.drafts[0].chapters:
        ch.finalize_relocation(tmp_path)
    assert _files(tmp_path) == before
    assert [c.number for c in p.drafts[0].chapters] == [2, 3, 4]


# ── The manuscript's own chapters, as before ───────────────────────────

@ways
@pytest.mark.parametrize("where", ("main", "novella"))
def test_the_manuscripts_own_chapters_move_and_delete_their_folders(where, do, opened, yes, tmp_path):  # noqa: F811
    p, _d = _made(tmp_path, where)
    me = _open(opened, p)
    name = "main" if where == "main" else "side"
    before, before_root = _files(tmp_path), p.manuscript.folder_root
    do(me)
    me.get_manuscript()
    p.save_project(p.project_path)
    again = WriterProject.load_project(p.project_path)
    chapters = again.manuscript.chapters
    assert [c.title for c in chapters] == _titles(do, name)
    for i, ch in enumerate(chapters, 1):
        if ch.title != "My note":                     # one with no words yet may have no folder
            assert ch.folder_path == f"{again.manuscript.folder_root}/chapter_{i:03d}"
            old = ch.title.replace(" ", "")
            assert (tmp_path / ch.folder_path / "backup_20260101_101010.md").read_text() == f"{old}, a copy."
            assert [ch.load_revision_content(tmp_path, n) for n in (1, 2)] == [
                f"{old}, first words.", f"{old}, second words."]
    folders = {f.name for f in (tmp_path / again.manuscript.folder_root).iterdir()}
    assert folders == {Path(ch.folder_path).name for ch in chapters if ch.folder_path}
    # and nothing of the other one's
    other = "subprojects/" if where == "main" else "chapters/"
    assert {k: v for k, v in _files(tmp_path).items() if k.startswith(other) and "chapter_" in k} \
        == {k: v for k, v in before.items() if k.startswith(other) and "chapter_" in k}
    if do is _delete:
        assert "Its folder, with its 2 versions" in yes[-1] and "“_deleted” folder" in yes[-1]
        (kept,) = (tmp_path / "_deleted").iterdir()       # LF.17: moved there, not erased
        gone = f"{before_root}/chapter_002/"
        assert (kept / "deleted.json").is_file()          # LF.24: and what was only in the project file
        assert {f.name: f.read_bytes() for f in kept.iterdir() if f.name != "deleted.json"} == {
            k[len(gone):]: v for k, v in before.items() if k.startswith(gone)}


# ── Nothing stored is new (rule 11) ────────────────────────────────────

@pytest.mark.parametrize("given", (False, True))
def test_a_project_from_before_opens_and_saves_unchanged(given, tmp_path):
    p, d = _made(tmp_path)
    p = _stained(p, d) if given else p
    path = Path(p.project_path)

    def stored():
        data = json.loads(path.read_text(encoding="utf-8"))
        data.pop("updated_at")
        return data
    before, files = stored(), _files(tmp_path)
    WriterProject.load_project(str(path)).save_project(str(path))
    assert stored() == before and _files(tmp_path) == files
