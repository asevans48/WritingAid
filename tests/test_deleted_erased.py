"""LF.26: what was deleted is erased 14 days after it was deleted, when the
project is opened, and nothing else ever is. A thing with its own readable
``deleted.json`` goes, and an old one, from before there were any (LF.34), from the
open project's two ``_deleted`` folders; in any doubt it is kept. It is said before:
in the questions, and in the window's rows.

Invented text, in ``tmp_path`` only. The clock is handed to what is tested: age
is what the record and the folder's name say, never the disk's times."""

from __future__ import annotations

import ast
import json
import os
import shutil
import sys
import threading
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PyQt6.QtWidgets import QLabel, QWidget  # noqa: E402

from src.models import deleted_store as store  # noqa: E402
from src.models import draft_versions, dropped_subproject, folder_moves  # noqa: E402
from src.models.project import WriterProject  # noqa: E402
from src.ui.kind_words import kids  # noqa: E402
from test_blank_version import app, fresh_session, no_languagetool, opened, said  # noqa: E402,F401
from test_deleted_put_back import _rows, _window, dropping  # noqa: E402,F401
from test_saved_draft_folders import _delete, _made, _open, yes  # noqa: E402,F401

NOW = datetime(2027, 1, 7, 12, 0, 0)
OLD, NEW = NOW - timedelta(days=14), NOW - timedelta(days=13, hours=23, minutes=59)
WHAT = ("chapter", "draft", "subproject")


def _erased():
    from src.models import deleted_erased
    return deleted_erased


def _ui():
    from src.ui import deleted_erasing
    return deleted_erasing


def _hash(root):
    """Every file under ``root``, with its bytes, and every folder and link."""
    out = {}
    for at, folders, files in os.walk(root):
        for name in folders + files:
            p = Path(at) / name
            out[p.relative_to(root).as_posix()] = (
                f"→ {os.readlink(p)}" if p.is_symlink() else "a folder" if p.is_dir() else p.read_bytes())
    return out


def _without(files, *folders):
    return {k: v for k, v in files.items() if not any(k == f or k.startswith(f + "/") for f in folders)}


def _thing(p, what, at, n=0):
    """One is deleted by the app's own code, at ``at``: its folder, from the project's."""
    home = Path(p.project_path).parent
    before = {d.folder for d in store.listing(p)}
    if what == "chapter":
        chapters = p.get_main_manuscript().chapters
        going = chapters[n]
        store.keep(p, chapters, [going], home)
        chapters.remove(going)
        folder_moves.renumber(chapters, home)
        p.save_project(p.project_path)
    elif what == "draft":
        draft_versions.drop(p, p.create_draft_from_current(f"Try {n}"), False)
        p.save_project(p.project_path)
    else:
        sub = p.create_subproject(f"Gone {n}")
        p.save_project(p.project_path)
        p.delete_subproject(sub.id, project_file=p.project_path)
    (new,) = [d.folder for d in store.listing(p) if d.folder not in before]
    return _aged(home, new, at)


def _aged(home, folder, at, record=True, name=True):
    """What the record and the folder's name say of when it was deleted."""
    old = home / folder
    if record:
        about = json.loads((old / store.RECORD).read_text(encoding="utf-8"))
        about["deleted_at"] = at.isoformat(timespec="seconds")
        (old / store.RECORD).write_text(json.dumps(about), encoding="utf-8")
    if not name:
        return folder
    new = old.with_name(f"{old.name[:old.name.rindex('_202')]}_{at:%Y%m%d_%H%M%S}")
    while new.exists():
        new = new.with_name(new.name + "_2")
    old.rename(new)
    return new.relative_to(home).as_posix()


def _run(p, now=NOW, go_on=lambda: True):
    erased = _erased()
    return erased.run(erased.seen(p), now, go_on)


def _d(name="_deleted/chapter_002_{}", at=OLD, stamp=None, what="chapter", **more):
    name = name.format((stamp or at or OLD).strftime("%Y%m%d_%H%M%S"))
    return store.Deleted(name, "The Pier", what=what, deleted_at=at, **{"record": {"format": 1}, **more})


# ── What is due ────────────────────────────────────────────────────────

DUE = {
    "14 days to the second": _d(),
    "a year": _d(at=NOW - timedelta(days=365)),
    "a draft": _d("_deleted/draft_{}", what="draft"),
    "a subproject's draft": _d("_deleted/a1b2c3d4_draft_{}", what="draft"),
    "a subproject": _d("subprojects/_deleted/a1b2c3d4_{}", what="subproject"),
    "a name that was taken": _d("_deleted/chapter_002_{}_2"),
    "both times past, and not the same": _d(at=NOW - timedelta(days=20), stamp=OLD),
    "no record": _d(record=None),
    "no record, a name that was taken": _d("_deleted/chapter_002_{}_2", record=None),
    "no record, a subproject's chapter": _d("_deleted/a1b2c3d4_chapter_002_{}", record=None),
    "no record, a subproject": _d("subprojects/_deleted/a1b2c3d4_{}", what="subproject", record=None),
    "versions only": _d("_deleted/draft_{}", what="versions", record=None),
    "versions only, of a subproject's draft": _d("_deleted/a1b2c3d4_draft_{}", what="versions", record=None),
}
KEPT = {
    "13 days and 23 hours": _d(at=NEW),
    "just now": _d(at=NOW),
    "a time to come": _d(at=NOW + timedelta(days=400)),
    "its name says later": _d(at=OLD, stamp=NEW),
    "its record says later": _d(at=NEW, stamp=OLD),
    "its name is of a time to come": _d(at=OLD, stamp=NOW + timedelta(days=1)),
    "no time": _d(at=None),
    "a time with a zone": _d(at=OLD.astimezone()),
    "a name with no stamp": _d("_deleted/chapter_002"),
    "a name the writer gave it": _d("_deleted/my old pier"),
    "a stamp that is no date": _d("_deleted/chapter_002_20261399_250000"),
    "no record, 13 days and 23 hours": _d(at=NEW, record=None),
    "no record, no stamp": _d("_deleted/chapter_002", record=None),
    "no record, a stamp that is no date": _d("_deleted/chapter_002_20261399_250000", record=None),
    "no record, a time to come": _d(at=NOW + timedelta(days=400), record=None),
    "no record, the project may use it": _d(record=None, held="used"),
    "no record, not surely the app's": _d(record=None, held="unsure"),
    "a record, and the project may use it": _d(held="used"),
    "no record, a name the app does not give a chapter": _d("_deleted/old_chapter_002_{}", record=None),
    "no record, a name the app does not give a draft": _d("_deleted/my_draft_{}", what="versions", record=None),
    "no record, a name the app does not give a subproject": _d("subprojects/_deleted/Backup_{}", what="subproject",
                                                              record=None),
    "no record, among the chapters": _d("chapters/chapter_002_{}", record=None),
    "no record, among the subprojects": _d("subprojects/a1b2c3d4_{}", what="subproject", record=None),
    "no record, not in its place": _d("_deleted/a1b2c3d4_{}", what="subproject", record=None),
    "no record, out of the project": _d("../_deleted/chapter_002_{}", record=None),
    "no record, a draft with nothing to tell it": _d("_deleted/draft_{}", what="draft", record=None),
    "versions only, with a record": _d("_deleted/draft_{}", what="versions"),
    "a record that cannot be read": _d(record=None, problem=store.UNREADABLE),
    "a problem, and a record": _d(problem=store.UNREADABLE),
    "a newer app's": _d(record=None, problem=store.NEWER),
    "a kind this app does not know": _d(what="character"),
    "among the chapters": _d("chapters/chapter_002_{}"),
    "among the subprojects": _d("subprojects/a1b2c3d4_{}", what="subproject"),
    "a subproject's, not in its place": _d("_deleted/a1b2c3d4_{}", what="subproject"),
    "a chapter's, not in its place": _d("subprojects/_deleted/chapter_002_{}"),
    "in a folder of a deleted one": _d("_deleted/chapter_001/chapter_002_{}"),
    "a checkpoint's": _d("_checkpoints/_deleted/chapter_002_{}"),
    "out of the project": _d("../_deleted/chapter_002_{}"),
    "up from it": _d("_deleted/../chapter_002_{}"),
    "from the disk's top": _d("/_deleted/chapter_002_{}"),
    "the folder itself": _d("_deleted"),
    "nothing": _d(""),
}


@pytest.mark.parametrize("why", DUE)
def test_due(why):
    assert _erased().due([DUE[why]], NOW) == [DUE[why]]


@pytest.mark.parametrize("why", KEPT)
def test_kept(why):
    assert _erased().due([KEPT[why]], NOW) == []


def test_the_number_is_in_one_place():
    erased = _erased()
    assert erased.KEEP_DAYS == 14
    src = Path(erased.__file__).resolve().parents[1]
    names = ("models/deleted_erased", "models/own_files", "ui/deleted_things", "ui/deleted_erasing",
             "ui/dropped_things", "ui/drop_draft", "ui/bulk_cut_chapters_dialog")
    for name in names:                                # every sentence takes it from there
        tree = ast.parse((src / f"{name}.py").read_text(encoding="utf-8"))
        about = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(
            n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and isinstance(n.body[0], ast.Expr)}
        assert not [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
                    and "14 days" in n.value and id(n) not in about], name


# ── The erasing ────────────────────────────────────────────────────────

@pytest.mark.parametrize("what", WHAT)
def test_only_the_one_that_is_due_goes(what, tmp_path):
    p, _d_ = _made(tmp_path)
    due, kept = _thing(p, what, OLD, 0), _thing(p, what, NEW, 1)
    others = [_thing(p, w, NEW, 2) for w in WHAT if w != what]
    (tmp_path / "_deleted/notes.txt").write_text("Mine.")
    (tmp_path / "_checkpoints/_deleted").mkdir(parents=True)
    shutil.copytree(tmp_path / due, tmp_path / "_checkpoints" / due)      # a checkpoint's copy
    (tmp_path / "_checkpoints/one.zip").write_bytes(b"PK")
    before = _hash(tmp_path)
    assert _run(p) == [due]
    assert _hash(tmp_path) == _without(before, due) and (tmp_path / kept).is_dir()
    assert [d.folder for d in store.listing(p) if d.folder in (due, kept, *others)] != []
    assert due not in [d.folder for d in store.listing(p)]
    assert _run(p) == [] and _hash(tmp_path) == _without(before, due)
    again = WriterProject.load_project(p.project_path)                    # and it opens as before
    assert [c.content for c in again.manuscript.chapters] == [c.content for c in p.manuscript.chapters]


def test_what_was_deleted_before_this_is_erased_and_what_cannot_be_read_is_not(tmp_path):
    """With no record: a subproject dropped on 20 October, a draft's versions, a
    chapter: they go. Those whose record is spoiled, or a newer app's, never do."""
    p, _d_ = _made(tmp_path)
    at = datetime(2026, 10, 20, 9, 30)
    plain = [_thing(p, w, at, 0) for w in ("subproject", "chapter")]
    for folder in plain:
        (tmp_path / folder / store.RECORD).unlink()
    (tmp_path / "_deleted/draft_20261020_093000/chapter_001").mkdir(parents=True)
    (tmp_path / "_deleted/draft_20261020_093000/chapter_001/revision_001.md").write_text("Words.")
    for w in WHAT:
        (tmp_path / _thing(p, w, at, 0) / store.RECORD).write_text("{ half")
        newer = tmp_path / _thing(p, w, at, 0) / store.RECORD
        newer.write_text(json.dumps({**json.loads(newer.read_text()), "format": 2}))
    undated = tmp_path / _thing(p, "draft", at, 3) / store.RECORD
    undated.write_text(json.dumps({**json.loads(undated.read_text()), "deleted_at": "some day"}))
    before, old = _hash(tmp_path), [*plain, "_deleted/draft_20261020_093000"]
    assert len(store.listing(p)) == 10
    assert sorted(_run(p, datetime(2036, 1, 1))) == sorted(old)
    assert _hash(tmp_path) == _without(before, *old) and len(store.listing(p)) == 7
    assert _run(p, datetime(2036, 1, 1)) == [] and _hash(tmp_path) == _without(before, *old)


# ── The old ones (LF.34) ───────────────────────────────────────────────

OLD_WHAT = ("chapter", "a subproject's chapter", "draft", "a subproject's draft", "subproject")


def _old(p, what, at, n=0):
    """One as the older app left it at ``at``, with no ``deleted.json``: LF.17's
    chapter, LF.18's versions of a draft, and a subproject's own folder."""
    home, side = Path(p.project_path).parent, p.subprojects[0].id
    if what in ("chapter", "subproject"):
        folder = _thing(p, what, at, n)
        (home / folder / store.RECORD).unlink()
        return folder
    whose = f"{side}_" if what.startswith("a sub") else ""
    name = f"{whose}{'draft' if what.endswith('draft') else f'chapter_{n + 1:03d}'}_{at:%Y%m%d_%H%M%S}"
    room = home / "_deleted" / name
    for made in (room / "chapter_004", room / "chapter_005") if what.endswith("draft") else (room,):
        made.mkdir(parents=True)
        (made / "revision_001.md").write_text("First words.")
        (made / "revision_002.md").write_text("Second words.")
    if not what.endswith("draft"):
        (room / "plan.md").write_text("The outline.")
        (room / "backup_20260101_101010.md").write_text("A copy.")
    return f"_deleted/{name}"


@pytest.mark.parametrize("what", OLD_WHAT)
def test_an_old_one_goes_after_14_days_and_not_before(what, tmp_path):
    p, _d_ = _made(tmp_path)
    due, kept = _old(p, what, NOW - timedelta(days=15), 0), _old(p, what, NOW - timedelta(days=13), 1)
    (tmp_path / "_deleted").mkdir(exist_ok=True)
    (tmp_path / "_deleted/notes.txt").write_text("Mine.")
    (tmp_path / "_checkpoints").mkdir()
    shutil.copytree(tmp_path / due, tmp_path / "_checkpoints" / due)
    os.utime(tmp_path / due)                          # the disk's times say today
    os.utime(tmp_path / kept, (0, 0))                 # and long ago
    before = _hash(tmp_path)
    assert {due, kept} == {d.folder for d in store.listing(p) if d.record is None and not d.problem}
    assert _run(p) == [due]
    assert _hash(tmp_path) == _without(before, due)
    assert _run(p) == [] and _hash(tmp_path) == _without(before, due)


def _by_hand(p, home):
    """Folders the writer put there, and one renamed: no name of the app's, or not its shape."""
    at, side = "20261020_093000", home / "subprojects" / p.subprojects[0].id
    for name in (f"Backup_{at}", f"0a1b2c3d_{at}"):    # a copy of a live subproject: its file says another id
        shutil.copytree(side, home / "subprojects/_deleted" / name)
    (home / f"subprojects/_deleted/1a1b2c3d_{at}/pictures").mkdir(parents=True)
    (home / f"subprojects/_deleted/2a1b2c3d_{at}/chapters/chapter_001").mkdir(parents=True)     # nothing says whose
    (home / f"subprojects/_deleted/3a1b2c3d_{at}").mkdir()
    (home / f"subprojects/_deleted/3a1b2c3d_{at}/subproject.json").write_text("{ half")
    shutil.copytree(side / "chapters/chapter_001", home / f"_deleted/old chapter_001_{at}")
    shutil.copytree(side / "chapters/chapter_001", home / "_deleted/chapter_001")
    shutil.copytree(side / "chapters/chapter_001", home / f"_deleted/chapter_001_{at} copy")
    for name in (f"chapter_009_{at}", f"draft_{at}"):  # the app's name, and nothing it wrote
        (home / "_deleted" / name).mkdir()
        (home / "_deleted" / name / "mine.txt").write_text("Mine.")
    (home / "_deleted/loose.md").write_text("Mine.")
    (home / f"subprojects/_deleted/chapter_001_{at}.md").write_text("Mine.")


def test_what_the_app_did_not_put_there_is_never_erased(tmp_path):
    p, _d_ = _made(tmp_path)
    _by_hand(p, tmp_path)
    before = _hash(tmp_path)
    assert _run(p, datetime(2036, 1, 1)) == []
    assert _hash(tmp_path) == before


@pytest.mark.parametrize("record", (True, False), ids=("new", "old"))
@pytest.mark.parametrize("names", ("folder_path", "file_path", "a version"))
@pytest.mark.parametrize("whose", ("the manuscript", "a subproject", "a draft"))
@pytest.mark.parametrize("what", ("chapter", "subproject"))
def test_one_that_holds_what_a_chapter_names_is_not_erased(what, whose, names, record, tmp_path):
    """The folder itself, or anything in it, by whatever capitals."""
    from src.ui import deleted_things
    p, d = _made(tmp_path)
    folder = _thing(p, what, OLD)
    if not record:
        (tmp_path / folder / store.RECORD).unlink()
    c = {"the manuscript": p.manuscript, "a subproject": p.subprojects[0].manuscript, "a draft": d}[whose].chapters[0]
    inside = f"{folder}/chapters/chapter_001" if what == "subproject" else folder
    if names == "folder_path":
        c.folder_path = inside
    elif names == "file_path":
        c.file_path = f"{inside}/revision_001.md".replace("_deleted", "_Deleted")
    else:
        c.revisions[0].file_path = str(tmp_path / inside / "revision_001.md")
    before = _hash(tmp_path)
    assert _run(p) == [] and _hash(tmp_path) == before
    for row in store.listing(p):                      # and the window does not say that it will be
        assert deleted_things.left(row, NOW) == deleted_things.IN_USE
        assert deleted_things.about(p, row).count(folder) == 1 and "remove" not in deleted_things.about(p, row)


@pytest.mark.parametrize("there", (True, False), ids=("its folder too", "no folder of its own"))
def test_an_old_subproject_that_is_in_the_project_still_is_not_erased(there, tmp_path):
    """The older app copied the folder and left it, or could not save: the project names it."""
    p, _d_ = _made(tmp_path)
    side = p.subprojects[0].id
    aside = tmp_path / f"subprojects/_deleted/{side}_20261020_014504"
    shutil.copytree(tmp_path / "subprojects" / side, aside)
    if not there:
        shutil.rmtree(tmp_path / "subprojects" / side)
    before = _hash(tmp_path)
    assert [d.folder for d in store.listing(p)] == [aside.relative_to(tmp_path).as_posix()]
    assert _run(p) == [] and _hash(tmp_path) == before
    p.subprojects.clear()                             # and it is that which keeps it
    p.drafts.clear()
    assert _run(p) == [aside.relative_to(tmp_path).as_posix()]


@pytest.mark.parametrize("what", OLD_WHAT)
@pytest.mark.parametrize("comes", ("a record", "a spoiled one", "a link", "a folder"))
def test_a_record_that_comes_meanwhile_keeps_an_old_one(comes, what, monkeypatch, tmp_path):
    p, _d_ = _made(tmp_path)
    folder, real = tmp_path / _old(p, what, OLD), _erased().due
    before = _hash(tmp_path)

    def due(*a):
        found, record = real(*a), folder / store.RECORD
        if comes == "a link":
            record.symlink_to(tmp_path / "nowhere")
        elif comes == "a folder":
            record.mkdir()
        else:
            record.write_text('{"format": 1}' if comes == "a record" else "{ half")
        return found
    monkeypatch.setattr(_erased(), "due", due)
    assert _run(p) == []
    record = (folder / store.RECORD).relative_to(tmp_path).as_posix()
    assert record in _hash(tmp_path) and _without(_hash(tmp_path), record) == before


@pytest.mark.parametrize("what", OLD_WHAT)
def test_what_a_failure_leaves_of_an_old_one_goes_the_next_time(what, monkeypatch, tmp_path):
    """What the list knows it by goes last: the versions, or the subproject's own file."""
    p, _d_ = _made(tmp_path)
    folder, real = _old(p, what, OLD), os.unlink
    last = "subproject.json" if what == "subproject" else "revision_"
    for place in {f.parent for f in (tmp_path / folder).rglob("*") if f.name.startswith(last)}:
        for name in ("a.txt", "z.txt"):
            (place / name).write_text("Beside it.")
    before = _hash(tmp_path)

    def unlink(path, *a, **k):
        if Path(path).name.startswith(last) and folder in str(path):
            raise PermissionError(13, "Permission denied", str(path))
        return real(path, *a, **k)
    monkeypatch.setattr(os, "unlink", unlink)
    assert _run(p) == []
    left = _hash(tmp_path)
    beside = [f for f in left if f.endswith(("/a.txt", "/z.txt"))]     # one of a draft's two chapters was not come to
    assert len(beside) == (2 if what.endswith("draft") else 0) and _without(left, folder) == _without(before, folder)
    assert [d.folder for d in store.listing(p)] == [folder]
    monkeypatch.setattr(os, "unlink", real)
    assert _run(p) == [folder] and _hash(tmp_path) == _without(before, folder)


@pytest.mark.parametrize("link", ("the thing", "_deleted", "subprojects", "subprojects/_deleted"))
def test_an_old_one_is_not_reached_through_a_link(link, tmp_path):
    root, out = tmp_path / "project", tmp_path / "elsewhere"
    root.mkdir()
    out.mkdir()
    p, _d_ = _made(root)
    what = "subproject" if link.startswith("sub") else "chapter"
    folder = root / _old(p, what, OLD)
    moved = folder if link == "the thing" else root / link
    moved.rename(out / "there")
    moved.symlink_to(out / "there")
    before = _hash(tmp_path)
    assert _run(p) == [] and _hash(tmp_path) == before
    d = store.Deleted(folder.relative_to(root).as_posix(), "x", what=what, deleted_at=OLD)
    assert _erased().erase(root, d) is False and _hash(tmp_path) == before


def test_an_old_one_can_be_put_back_until_then(tmp_path):
    p, _d_ = _made(tmp_path)
    folder = _old(p, "subproject", NOW - timedelta(days=13))
    (d,) = store.listing(p)
    dropped_subproject.put_back(p, d, lambda: p.save_project(p.project_path) and None)
    assert [s.name for s in p.subprojects] == ["Side", "Gone 0"] and not (tmp_path / folder).exists()
    before = _hash(tmp_path)
    assert _run(p, datetime(2036, 1, 1)) == [] and _hash(tmp_path) == before


def test_one_a_stopped_put_back_left_is_not_erased(tmp_path):
    p, _d_ = _made(tmp_path)
    chapter, sub = tmp_path / _thing(p, "chapter", OLD), tmp_path / _thing(p, "subproject", OLD)
    chapter.rename(tmp_path / "chapters" / chapter.name)
    sub.rename(tmp_path / "subprojects" / sub.name)
    before = _hash(tmp_path)
    assert len(store.listing(p)) == 2 and _run(p) == []
    assert _hash(tmp_path) == before


@pytest.mark.parametrize("whose", ("the manuscript", "a draft"))
def test_one_that_a_chapter_still_names_is_not_erased(whose, tmp_path):
    p, d = _made(tmp_path)
    folder = _thing(p, "chapter", OLD)
    (p.manuscript.chapters if whose == "the manuscript" else d.chapters)[0].folder_path = folder
    assert _run(p) == [] and (tmp_path / folder / store.RECORD).is_file()


# ── Links ──────────────────────────────────────────────────────────────

def test_a_link_in_it_goes_and_what_it_points_at_stays(tmp_path):
    root, out = tmp_path / "project", tmp_path / "elsewhere"
    root.mkdir()
    (out / "in").mkdir(parents=True)
    (out / "in/words.md").write_text("Not the project's.")
    p, _d_ = _made(root)
    folder = root / _thing(p, "subproject", OLD)
    (folder / "chapters").mkdir(exist_ok=True)
    for link, to in (("a", out), ("words.md", out / "in/words.md"), ("chapters/in", out / "in"), ("none", out / "x")):
        (folder / link).symlink_to(to)
    before = _hash(out)
    assert len(_run(p)) == 1 and not folder.exists()
    assert _hash(out) == before


@pytest.mark.parametrize("link", ("the thing", "_deleted", "subprojects", "subprojects/_deleted", "the record"))
def test_nothing_is_reached_through_a_link(link, tmp_path):
    root, out = tmp_path / "project", tmp_path / "elsewhere"
    root.mkdir()
    out.mkdir()
    p, _d_ = _made(root)
    what = "subproject" if link.startswith("sub") else "chapter"
    folder = root / _thing(p, what, OLD)
    moved = {"the thing": folder, "the record": folder / store.RECORD}.get(link, root / link)
    moved.rename(out / "there")
    moved.symlink_to(out / "there")
    before = _hash(tmp_path)
    assert _run(p) == [] and _hash(tmp_path) == before
    d = _d_of(folder.relative_to(root).as_posix(), what)          # and if the list had given it
    assert _erased().erase(root, d) is False and _hash(tmp_path) == before


def _d_of(folder, what):
    return store.Deleted(folder, "x", what=what, deleted_at=OLD, record={"format": 1})


def test_a_project_reached_by_a_link_is_the_project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    p, _d_ = _made(root)
    folder = _thing(p, "chapter", OLD)
    (tmp_path / "way").symlink_to(root)
    p.project_path = str(tmp_path / "way/Saga.writerproj")
    assert _run(p) == [folder] and not (root / folder).exists()


# ── A failure ──────────────────────────────────────────────────────────

def test_what_a_failure_leaves_stays_listed_and_goes_the_next_time(monkeypatch, tmp_path):
    p, _d_ = _made(tmp_path)
    stuck, other = _thing(p, "chapter", OLD - timedelta(days=1), 0), _thing(p, "chapter", OLD, 1)
    before, real = _hash(tmp_path), os.unlink

    def unlink(path, *a, **k):
        if stuck in str(path) and str(path).endswith("revision_002.md"):
            raise PermissionError(13, "Permission denied", str(path))
        return real(path, *a, **k)
    monkeypatch.setattr(os, "unlink", unlink)
    assert _run(p) == [other]                         # the other is not held up by it
    left = _hash(tmp_path)
    assert left.items() <= _without(before, other).items() and f"{stuck}/revision_002.md" in left
    assert _without(left, stuck) == _without(before, stuck, other)
    (d,) = store.listing(p)                           # its record goes last, so it is known
    assert d.folder == stuck and d.record and not d.problem
    monkeypatch.setattr(os, "unlink", real)
    assert _run(p) == [stuck] and store.listing(p) == []
    assert _hash(tmp_path) == _without(before, stuck, other)


@pytest.mark.parametrize("version, way", (((3, 10), "onerror"), ((3, 11, 9), "onerror"), ((3, 12), "onexc"),
                                          ((3, 14, 1), "onexc")))
def test_each_python_is_asked_in_its_own_way(version, way, monkeypatch, tmp_path):
    """One file has gone by the time it is erased: it is passed over. One that will not go: that is raised."""
    ways, tree, unlink = [], shutil.rmtree, os.unlink

    def rmtree(path, **how):
        ways.extend(how)
        tree(path, **how)

    def gone(path, *a, **k):
        unlink(path, *a, **k)
        if "gone" in str(path):
            raise FileNotFoundError(2, "No such file or directory", str(path))

    def stuck(path, *a, **k):
        raise PermissionError(13, "Permission denied", str(path))
    monkeypatch.setattr(shutil, "rmtree", rmtree)
    for name in ("one", "two"):
        (tmp_path / name / "in").mkdir(parents=True)
        for f in ("a.md", "gone.md", "in/gone.md", "in/z.md"):
            (tmp_path / name / f).write_text("Words.")
    monkeypatch.setattr(os, "unlink", gone)
    _erased()._rmtree(str(tmp_path / "one"), version)
    assert not (tmp_path / "one").exists()
    monkeypatch.setattr(os, "unlink", stuck)
    with pytest.raises(PermissionError):
        _erased()._rmtree(str(tmp_path / "two"), version)
    assert (tmp_path / "two/in/z.md").is_file() and ways == [way, way]


@pytest.mark.parametrize("where", ("_rmtree", "_place"))
def test_an_error_nobody_thought_of_ends_there(where, monkeypatch, tmp_path):
    p, _d_ = _made(tmp_path)
    stuck = _thing(p, "subproject", OLD)
    (tmp_path / stuck / "chapters").mkdir(exist_ok=True)

    def wrong(*_a):
        raise TypeError("an unexpected keyword")
    monkeypatch.setattr(_erased(), where, wrong)
    assert _run(p) == []
    (d,) = store.listing(p)
    assert d.folder == stuck and d.record and not d.problem


def test_a_file_that_comes_meanwhile_is_not_erased(monkeypatch, tmp_path):
    p, _d_ = _made(tmp_path)
    folder, real = tmp_path / _thing(p, "chapter", OLD), os.unlink

    def unlink(path, *a, **k):
        real(path, *a, **k)
        if str(path).endswith(store.RECORD):
            (folder / "mine.md").write_text("Put here just now.")
    monkeypatch.setattr(os, "unlink", unlink)
    assert _run(p) == []
    assert (folder / "mine.md").read_text() == "Put here just now."


def test_stopped_between_two_the_second_stays(tmp_path):
    p, _d_ = _made(tmp_path)
    folders = [_thing(p, "chapter", OLD - timedelta(days=n), 0) for n in (0, 1)]
    turns = iter((True, False))
    (gone,) = _run(p, go_on=lambda: next(turns))
    (left,) = [f for f in folders if f != gone]
    assert (tmp_path / left / store.RECORD).is_file() and not (tmp_path / gone).exists()


# ── When it is done ────────────────────────────────────────────────────

class Main(QWidget):
    """What the erasing asks of the main window."""

    def __init__(self, project):
        super().__init__()
        self.current_project = project


@pytest.fixture
def window(app, monkeypatch, tmp_path):  # noqa: F811
    """A project with one that is due by the real clock, just opened."""
    p, _d_ = _made(tmp_path)
    folder = _thing(p, "chapter", datetime(2026, 11, 1))
    monkeypatch.setattr(_ui(), "AFTER_MS", 0)
    mw = Main(p)
    yield SimpleNamespace(mw=mw, p=p, folder=tmp_path / folder)
    _ui().stop(mw)
    mw.deleteLater()


def _turns(app, mw):  # noqa: F811
    """Its timer rings, and what it started is waited for."""
    for _ in range(3):
        app.processEvents()
        task = getattr(getattr(mw, "_erasing", None), "task", None)
        if task is not None:
            task.wait()


def test_it_is_put_off_and_done_away_from_the_windows_thread(window, app, monkeypatch, said):  # noqa: F811
    erased, where = _erased(), []
    real = erased.run
    monkeypatch.setattr(erased, "run", lambda *a: where.append(threading.current_thread()) or real(*a))
    _ui().start(window.mw)
    assert window.folder.is_dir() and not where       # the opening is not held up
    _turns(app, window.mw)
    assert not window.folder.exists()
    assert where and where[0] is not threading.main_thread()
    assert said == []                                 # nothing pops up


@pytest.mark.parametrize("then", ("another project", "closed", "opened again", "saved in another place", "stopped"))
def test_nothing_is_erased_once_the_project_is_not_the_open_one(then, window, app, tmp_path):  # noqa: F811
    mw, ui = window.mw, _ui()
    before = _hash(tmp_path)
    ui.start(mw)
    if then == "another project":
        mw.current_project = WriterProject(name="Other")
    elif then == "closed":
        mw.current_project = None
    elif then == "opened again":                      # what a checkpoint put back does: it is not an opening
        mw.current_project = WriterProject.load_project(window.p.project_path)
    elif then == "saved in another place":
        window.p.project_path = str(tmp_path / "elsewhere/Saga.writerproj")
    else:
        ui.stop(mw)
    _turns(app, mw)
    assert _hash(tmp_path) == before


def test_the_project_goes_while_it_is_being_done(window, app, monkeypatch):  # noqa: F811
    """The list was read; then another project is the open one."""
    erased, mw = _erased(), window.mw
    real = erased.due

    def due(*a):
        found = real(*a)
        mw.current_project = None
        return found
    monkeypatch.setattr(erased, "due", due)
    _ui().start(mw)
    _turns(app, mw)
    assert window.folder.is_dir()


def test_another_opening_stops_the_one_before(window, app, tmp_path):  # noqa: F811
    mw, ui = window.mw, _ui()
    ui.start(mw)
    first = mw._erasing
    ui.start(mw)
    assert first.stopped and mw._erasing is not first
    _turns(app, mw)
    assert first.task is None and not window.folder.exists()


def test_a_project_with_nothing_deleted_starts_nothing_and_is_unchanged(app, monkeypatch, tmp_path):  # noqa: F811
    p, _d_ = _made(tmp_path)
    p = WriterProject.load_project(p.project_path)
    p.save_project(p.project_path)
    before = _hash(tmp_path)
    monkeypatch.setattr(_ui(), "AFTER_MS", 0)
    mw = Main(p)
    _ui().start(mw)
    _turns(app, mw)
    assert mw._erasing.task is None and _run(p) == []
    assert _hash(tmp_path) == before and not list(tmp_path.rglob("_deleted"))
    mw.current_project = WriterProject(name="Never saved")
    _ui().start(mw)
    _turns(app, mw)
    mw.deleteLater()


def test_the_two_openings_start_it_and_closing_ends_it(monkeypatch, tmp_path):
    from unittest.mock import MagicMock
    from PyQt6.QtWidgets import QFileDialog
    from src.ui.main_window import MainWindow
    p, _d_ = _made(tmp_path)
    started, stopped = [], []
    monkeypatch.setattr(_ui(), "start", lambda mw: started.append(mw.current_project.name))
    monkeypatch.setattr(_ui(), "stop", lambda mw: stopped.append(mw))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (p.project_path, "")))
    mw = MagicMock()
    mw.ai_config.get_last_project_path.return_value = p.project_path
    MainWindow._startup_load_project(mw)
    assert started == ["Saga"]
    MainWindow._open_project(mw)
    assert started == ["Saga"] * 2
    MainWindow._after_checkpoint_restore(mw)          # what a checkpoint brings back is not erased at once
    assert started == ["Saga"] * 2 and not stopped
    MainWindow.closeEvent(mw, MagicMock())
    assert stopped == [mw]


def test_it_is_over_before_the_window_or_the_checkpoints_open(window, app, monkeypatch, tmp_path):  # noqa: F811
    """What is listed there is there, and nothing goes while it is being put back."""
    from src.ui import deleted_things, leaving
    mw, ui, seen = window.mw, _ui(), []
    mw.manuscript_editor = "the Write screen"
    before = _hash(tmp_path)
    monkeypatch.setattr(deleted_things, "run_window", lambda *_a: seen.append(mw._erasing.stopped))
    ui.start(mw)
    deleted_things.open_from(mw)
    mw._collect_project_data = lambda: seen.append(mw._erasing.stopped)
    ui.start(mw)
    leaving.for_checkpoints(mw)
    assert seen == [True, True]
    _turns(app, mw)
    assert _without(_hash(tmp_path), "Saga.writerproj") == _without(before, "Saga.writerproj")


# ── What the writer reads ──────────────────────────────────────────────

@pytest.mark.parametrize("now, words", (
    (datetime(2026, 12, 24, 17, 21), "erased in 14 days"), (datetime(2026, 12, 29, 9, 0), "erased in 9 days"),
    (datetime(2027, 1, 5, 23, 59), "erased in 2 days"), (datetime(2027, 1, 6, 0, 1), "erased tomorrow"),
    (datetime(2027, 1, 7, 8, 0), "erased today"),
    (datetime(2027, 1, 7, 17, 20), "erased the next time the project is opened"),
    (datetime(2027, 3, 1), "erased the next time the project is opened")))
def test_the_days_left(now, words):
    from src.ui import deleted_things
    at = datetime(2026, 12, 24, 17, 20)
    assert deleted_things.left(_d(at=at), now) == words
    assert deleted_things.left(_d(at=at - timedelta(days=3), stamp=at), now) == words       # the later counts
    assert deleted_things.left(_d(at=at, record=None), now) == words                        # an old one too
    assert deleted_things.left(_d("_deleted/chapter_002", at=at, record=None), now) == "kept until you remove it"


def test_the_window_says_the_days_left_and_what_is_kept(opened, yes, tmp_path):  # noqa: F811
    p, _d_ = _made(tmp_path)
    me = _open(opened, p)
    for i, w in enumerate(WHAT):
        _thing(p, w, datetime.now() - timedelta(days=i + 1), 0)
    october = _thing(p, "subproject", datetime(2026, 10, 20, 9, 30), 4)
    (tmp_path / october / store.RECORD).unlink()
    spoiled = _thing(p, "chapter", datetime(2026, 10, 19, 9, 30), 0)
    (tmp_path / spoiled / store.RECORD).write_text("{ half")
    dlg = _window(me)
    rows = [dlg.rows.item(i).text() for i in range(dlg.rows.count())]
    assert [r.split(" · ")[-1] for r in rows] == [
        "erased in 13 days", "erased in 12 days", "erased in 11 days", "erased the next time the project is opened",
        "kept until you remove it"]
    assert all("Deleted " in r for r in rows)
    assert "14 days" in dlg.head.text() and "erased" in dlg.head.text()
    dlg.rows.setCurrentRow(0)
    assert "until you remove" not in dlg.note.text()
    dlg.rows.setCurrentRow(3)
    assert "until you remove" not in dlg.note.text() and "remove its folder" not in dlg.note.text()
    assert october not in dlg.note.text() and dlg.put_button.isEnabled()
    dlg.rows.setCurrentRow(4)
    assert "remove its folder yourself" in dlg.note.text() and dlg.note.text().count(spoiled) == 1
    for row in range(5):
        dlg.rows.setCurrentRow(row)
        hint = dlg.minimumSizeHint()
        assert hint.width() <= 680 and hint.height() <= 400       # 1024 × 600 at 150%
    dlg.deleteLater()


def test_the_words_follow_the_kind(opened, yes, tmp_path):  # noqa: F811
    p, _d_ = _made(tmp_path)
    for w in WHAT:
        (tmp_path / _thing(p, w, datetime(2026, 10, 20), 0) / store.RECORD).unlink()
    (tmp_path / "_deleted/draft_20261020_093000/chapter_001").mkdir(parents=True)
    (tmp_path / "_deleted/draft_20261020_093000/chapter_001/revision_001.md").write_text("Words.")
    dlg = _window(_open(opened, p, "podcast"))
    assert dlg.rows.count() == 3
    words = dlg.head.text()
    for i in range(3):
        dlg.rows.setCurrentRow(i)
        words += dlg.rows.item(i).text() + dlg.note.text().split("\n")[0]
        assert dlg.rows.item(i).text().endswith("erased the next time the project is opened")
        assert "remove its folder" not in dlg.note.text()
    assert "episode" in words and "chapter" not in words.lower() and "novella" not in words.lower()
    dlg.deleteLater()


SAYS = "kept for 14 days, then erased"


def test_every_question_says_it(opened, yes, dropping, monkeypatch, tmp_path):  # noqa: F811
    from PyQt6.QtWidgets import QMessageBox
    from src.models import own_files
    from src.ui import drop_draft
    from src.ui.bulk_cut_chapters_dialog import BulkCutChaptersDialog
    p, d = _made(tmp_path)
    me = _open(opened, p)
    _delete(me)                                       # a chapter of the manuscript
    me.switch_to_draft(d)
    _delete(me)                                       # one of a saved draft
    for text in yes[-2:]:
        assert SAYS in text and "Until then you can put it back from File ▸ Put Back Deleted…" in text
        assert "kept there" not in text
    for chapters in (p.manuscript.chapters, d.chapters):
        dlg = BulkCutChaptersDialog(chapters, project_dir=tmp_path, project_name="Saga", project=p)
        intro = " ".join(label.text() for label in kids(dlg, QLabel))
        dlg._select_all()
        dlg._on_delete_only()
        for text in (intro, dlg._delete_only_btn.toolTip(), yes[-1]):
            assert text.count(SAYS) == 1 and "Until then you can put them back" in text and "kept there" not in text
        dlg.deleteLater()
    me.switch_to_main_manuscript()
    after = []
    monkeypatch.setattr(QMessageBox, "information", staticmethod(lambda *a, **k: after.append(a[2])))
    assert drop_draft.ask_and_drop(me, d)
    me._delete_subproject(p.subprojects[0].id)
    assert len(dropping.said) == 2
    for text in dropping.said + after:
        assert SAYS in text and "Until then you can put it back" in text and "kept there" not in text
    # New chapters, that are in no file yet, and several at once.
    new = SimpleNamespace(folder_path="", revisions=[])
    assert own_files.goes_to([new], tmp_path).count(SAYS) == own_files.goes_to([new, new], tmp_path).count(SAYS) == 1



def test_a_project_never_saved_is_told_no_days(tmp_path):
    from src.models import own_files
    from src.ui import dropped_things
    p = WriterProject(name="New")
    for text in (own_files.goes_to([SimpleNamespace(folder_path="")], None), dropped_things.drop_words(p)):
        assert "days" not in text and "cannot be put back" in text


# ── What is left of it ─────────────────────────────────────────────────

def test_a_link_to_an_erased_subproject_has_a_plain_name(tmp_path):
    from src.data import plot_links
    p, _d_ = _made(tmp_path)
    folder = _thing(p, "subproject", OLD, 7)
    sid = dropped_subproject._NAME.match(Path(folder).name)["id"]
    assert plot_links.name_of(p, sid) == "Gone 7"
    assert _run(p) == [folder]
    assert plot_links.name_of(p, sid) == "A subproject"


def test_the_project_is_safe_before_and_after(tmp_path):
    import importlib.util
    script = Path(__file__).resolve().parent.parent / "scripts" / "check_project_safety.py"
    spec = importlib.util.spec_from_file_location("safety_for_erased", script)
    safety = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(safety)
    p, _d_ = _made(tmp_path)
    for w in WHAT:
        _thing(p, w, OLD, 0)
        _thing(p, w, NEW, 1)
    assert safety.check(Path(p.project_path)) is True
    assert len(_run(p)) == 3 and len(store.listing(p)) == 3
    before = _hash(tmp_path)
    assert safety.check(Path(p.project_path)) is True
    assert _hash(tmp_path) == before
