"""What was deleted from a project, kept whole, and put back (LF.24).

A deleted chapter's folder goes to the project's ``_deleted`` folder (LF.17). What
is only in the project file goes with it since LF.24: :func:`keep` writes one
file, ``deleted.json`` (``RECORD``), in the folder **before** the chapter leaves
the manuscript, whole or not at all. Nothing is added to the project file::

    {"format": 1, "what": "chapter", "deleted_at": "2026-12-24T17:20:15",
     "title": "The Pier", "number": 2, "words": 1240, "changed": "2026-12-20T…",
     "scope": null, "draft": null, "from": "",       whose it was: a subproject's id, a draft's
     "order": ["c1", "c2", "c3"],                    the chapters it stood among
     "adapted_from": {"to": {…}, "from": {…}},       only when it had such links
     "chapter": {…}}                                 as the project file held it

Words that are in no file are left in ``chapter`` (all of them, for a chapter of a
saved draft). A chapter with no folder gets one in ``_deleted``, its words in it.

:func:`listing` reads the ``_deleted`` folder; :func:`put_back` returns one:
:class:`folder_moves.Places` has every folder's place before it, the one in
``_deleted`` too, so a put back is one change that stands or is undone
whole. Nothing is erased here: what is replaced goes the way a deleted chapter goes.

The other values of ``what`` (LF.25): "draft" is ``dropped_draft``'s, beside
the chapters in ``_deleted``; "subproject" is ``dropped_subproject``'s, in
``subprojects/_deleted``. This module lists them, and has what the three share.
``deleted_erased`` erases it after 14 days (LF.26), with a record or, since LF.34, from
before there were any; never one that is ``held``. No Qt.
"""

from __future__ import annotations

import copy
import json
import os
import re
import shutil
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Set

from src.data import safe_store
from src.models import folder_moves, missing_version
from src.models.folder_moves import DELETED_DIR, Refused

RECORD = "deleted.json"
FORMAT = 1
CHAPTER, DRAFT, SUBPROJECT = "chapter", "draft", "subproject"
VERSIONS = "versions"                                # kept from a draft dropped before LF.25
USED, UNSURE = "used", "unsure"                      # why one is ``held``
REPLACE, KEEP_BOTH = "replace", "keep both"
UNREADABLE, NEWER = "unreadable", "newer"

#: ``chapter_002_20261224_172015``, a subproject's id before it, ``_2`` after it
#: when the name was taken.
_NAME = re.compile(r"^(?:(?P<whose>.+)_)?chapter_(?P<number>\d+)_(?P<when>\d{8}_\d{6})(?:_\d+)?$")
_VERSION = re.compile(r"^revision_(\d+)\.md$")


# ── Keeping ────────────────────────────────────────────────────────────

@dataclass
class Kept:
    """What :func:`keep` did, for when the save after it fails."""
    home: Path
    moved: List[Any] = field(default_factory=list)       # chapters whose own folder went
    made: List[Path] = field(default_factory=list)       # folders made for those with none
    room: bool = False                                   # ``_deleted`` was made for this

    def undo(self) -> None:
        """The chapters are in the manuscript again, their folders back: the
        records go, and the folders made here."""
        for c in self.moved:
            _unlink(self.home / c.folder_path / RECORD)
        for folder in self.made:                         # their words are in the chapters still
            shutil.rmtree(folder, ignore_errors=True)
        if self.room:
            try:
                (self.home / DELETED_DIR).rmdir()        # only when it is empty
            except OSError:
                pass


def keep(project: Any, order: List[Any], going: List[Any], home: Any, held: Iterable[str] = (), *,
         scope: Optional[str] = None, draft: Any = None) -> Kept:
    """The chapters ``going``, of a manuscript or a ``draft`` whose chapters are
    ``order``, kept whole in ``_deleted``: all of them, or none, with nothing
    changed (:class:`Refused`). ``held``: folders that other chapters name. The
    caller takes them out of the manuscript and saves."""
    home, held, now = Path(home), set(held), datetime.now()
    if not home.is_dir():
        raise Refused(f"The project's folder is not there ({home})")
    kept = Kept(home, room=not (home / DELETED_DIR).is_dir())
    own = [c for c in going if draft is None and c.folder_path and c.folder_path not in held
           and (home / c.folder_path).is_dir()]
    try:
        write_typed(own, home)
        for c in going:
            about = {"format": FORMAT, "what": CHAPTER, "deleted_at": now.isoformat(timespec="seconds"),
                     "title": c.title, "number": next(i for i, x in enumerate(order, 1) if x is c),
                     "scope": scope, "draft": draft.id if draft is not None else None,
                     "from": _name_of(project, scope, draft), "order": [x.id for x in order]}
            links = _links(project, c.id) if draft is None else {}
            if links:
                about["adapted_from"] = links
            if any(c is x for x in own):
                folder = home / c.folder_path
                kept.moved.append(c)
                about.update(changed=_iso(_changed(folder) or now), chapter=_as_filed(c, home))
            else:
                folder = folder_moves.aside(c, home, now)
                kept.made.append(folder)
                about.update(_given_a_folder(c, folder, home, draft, now))
            about["words"] = len((c.content or "").split())
            safe_store.write_text(folder / RECORD, json.dumps(about, indent=1, ensure_ascii=False))
        folder_moves.put_aside(own, home, held, now)
    except Exception as e:                               # noqa: BLE001 - whatever stopped it, they stay
        if isinstance(e, Refused) and not e.back:
            kept.moved = []                              # some are in ``_deleted`` still, with their records
        kept.undo()
        if isinstance(e, Refused):
            raise
        raise Refused(folder_moves._why(e, home)) from e
    return kept


def write_typed(chapters: List[Any], home: Path) -> None:
    """What was typed since the last save goes in the folder that is kept."""
    for c in chapters:
        if not (c.content and c.folder_path and (home / c.folder_path).is_dir()):
            continue
        try:
            if missing_version.of(c) or c.load_revision_content(home, c.active_revision_number) != c.content:
                c.save_content_to_file(home)
        except (OSError, ValueError) as e:
            raise Refused(getattr(e, "strerror", None) or str(e)) from e


def _as_filed(c: Any, home: Path) -> Dict[str, Any]:
    """The chapter as the project file holds it: its words are in its files. A
    version's words that are in no file stay in."""
    data = c.model_dump(mode="json")
    data["content"] = data["html_content"] = ""
    if missing_version.untouched(c):                     # LF.23b: the count is of its own words
        data["word_count"] = missing_version.of(c).word_count
    for rev in data["revisions"]:
        path = home / c.folder_path / f"revision_{rev['revision_number']:03d}.md"
        rev["html_content"] = ""
        if not rev["content"] or _read(path) is not None:
            rev["content"] = ""
    return data


def _given_a_folder(c: Any, folder: Path, home: Path, draft: Any, now: datetime) -> Dict[str, Any]:
    """One with no folder of its own: its words are written in ``folder``, as a
    save writes them. A saved draft's is recorded as it is, words and all."""
    mine = copy.deepcopy(c)
    mine._of_a_draft = False
    for rev in mine.revisions:
        if rev.file_path and not rev.content and draft is None:
            try:
                rev.content = c.load_revision_content(home, rev.revision_number) or ""
            except (OSError, ValueError):
                pass                                     # that file is another's too, and stays
    mine.folder_path, mine.file_path = folder.relative_to(home).as_posix(), None
    mine.save_content_to_file(home)
    if draft is None:
        return {"changed": _iso(now), "chapter": _as_filed(mine, home)}
    times = [c.updated_at, *(r.timestamp for r in c.revisions)]
    return {"changed": _iso(max(t.replace(tzinfo=None) for t in times)), "chapter": c.model_dump(mode="json")}


def _changed(folder: Path) -> Optional[datetime]:
    """The newest change among the chapter's own files."""
    times = []
    try:
        for f in folder.iterdir():
            if _VERSION.match(f.name) or f.name == "plan.md":
                times.append(f.stat().st_mtime)
    except OSError:
        pass
    return datetime.fromtimestamp(max(times)) if times else None


def _iso(when: datetime) -> str:
    return when.isoformat(timespec="seconds")


def _read(path: Path) -> Optional[str]:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, ValueError):
        return None


def _lines(text: Optional[str]) -> Optional[str]:
    return text if text is None else text.replace("\r\n", "\n").replace("\r", "\n")


def _unlink(path: Path) -> bool:
    try:
        path.unlink(missing_ok=True)
        return True
    except OSError as e:
        print(f"[deleted] {path} is left there: {e}")
        return False


def _rmdir(path: Path) -> None:
    try:
        path.rmdir()                                     # only when it is empty
    except OSError:
        pass


def _name_of(project: Any, scope: Optional[str], draft: Any) -> str:
    """The draft's or the subproject's name; "" for the main manuscript."""
    if draft is not None:
        return draft.name
    sub = project.get_subproject(scope) if scope else None
    return sub.name if sub else ""


def _links(project: Any, chapter_id: str) -> Dict[str, Any]:
    from src.data import adapted_from
    try:
        return adapted_from.links_of(project, chapter_id)
    except Exception as e:                               # noqa: BLE001 - never in the way of a delete
        print(f"[deleted] its Adapted from links were not read: {e}")
        return {}


# ── What is there ──────────────────────────────────────────────────────

@dataclass
class Deleted:
    """One thing that was deleted: a row of the window."""
    folder: str                                          # in the project's folder
    title: str
    what: str = CHAPTER
    number: int = 1                                      # its place, from 1
    scope: Optional[str] = None
    draft: Optional[str] = None
    name: str = ""                                       # the draft's or the subproject's, as it was
    words: int = 0
    deleted_at: Optional[datetime] = None                # None: it cannot be told
    changed: Optional[datetime] = None
    record: Optional[Dict[str, Any]] = None              # None: from before LF.24, or a problem
    problem: str = ""                                    # its record is UNREADABLE, or a NEWER app's
    begins: str = ""                                     # its first words, when it has no title
    chapters: int = 0                                    # a draft's, a subproject's: how many it has
    drafts: int = 0                                      # a subproject's
    went_home: int = 0                                   # a draft's chapters whose versions went to the manuscript's
    kind: str = ""                                       # a subproject's, as its record has it
    held: str = ""                                       # never erased: the project may use what is in it
                                                         # (USED), or it is not surely the app's (UNSURE)


def listing(project: Any) -> List[Deleted]:
    """Everything deleted from the project, the newest first."""
    from src.models import dropped_draft, dropped_subproject
    home = _home(project)
    if home is None:
        return []
    used = {c.folder_path for _s, c in project.all_chapters() if c.folder_path}
    folders = _folders(home / DELETED_DIR)
    # A put back that was stopped before its save (the app ended) left it there.
    for _scope, ms in project.iter_manuscripts():
        folders += [f for f in _folders(home / ms.folder_root) if (f / RECORD).is_file()]
    folders = [f for f in folders if f.relative_to(home).as_posix() not in used]
    found = [_one(project, f, home) or dropped_draft.row(f, home) for f in folders]
    found = [d for d in found + dropped_subproject.rows(project, home) if d is not None]
    names = _names(project, home)
    for d in found:
        folder = _real(home / d.folder)
        if any(n == folder or n.startswith(folder + os.sep) for n in names):
            d.held = USED
    return sorted(found,
                  key=lambda d: (d.deleted_at or datetime.min, d.number), reverse=True)


def _names(project: Any, home: Path) -> Set[str]:
    """Every file and folder that a chapter names, a saved draft's too."""
    chapters = [c for _s, c in project.all_chapters()]
    chapters += [c for x in getattr(project, "drafts", None) or [] for c in x.chapters]
    return {_real(home / p.replace("\\", "/")) for c in chapters
            for p in (c.folder_path, c.file_path, *(r.file_path for r in c.revisions)) if p}


def _real(path: Path) -> str:
    """To compare: a disk may not tell capitals apart, so two that differ in them are one."""
    return os.path.normpath(path).casefold()


def _home(project: Any) -> Optional[Path]:
    path = getattr(project, "project_path", None)
    return Path(path).parent if path else None


def _folders(room: Path) -> List[Path]:
    try:
        return sorted(f for f in room.iterdir() if f.is_dir() and not f.is_symlink())
    except OSError:
        return []


def read_record(folder: Path, d: Deleted) -> Optional[Dict[str, Any]]:
    """The record in ``folder``. None when there is none, or ``d.problem`` says why not."""
    if not os.path.lexists(folder / RECORD):
        return None
    try:
        record = json.loads((folder / RECORD).read_text(encoding="utf-8"))
        if int(record["format"]) <= FORMAT:
            return record
        d.problem = NEWER
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"[deleted] {folder / RECORD} cannot be read: {e}")
        d.problem = UNREADABLE
    return None


def fill(d: Deleted, record: Dict[str, Any]) -> None:
    """What every kind's record has."""
    d.title, d.number, d.words = str(record["title"]), int(record["number"]), int(record["words"])
    d.changed = datetime.fromisoformat(record["changed"])
    d.deleted_at = datetime.fromisoformat(record["deleted_at"])


def _one(project: Any, folder: Path, home: Path) -> Optional[Deleted]:
    name = _NAME.match(folder.name)
    d = Deleted(folder.relative_to(home).as_posix(), "")
    if name:                                             # what its folder can tell
        d.number, d.scope = max(1, int(name["number"])), name["whose"]
        d.deleted_at = _time(name["when"], "%Y%m%d_%H%M%S")
    record = read_record(folder, d)
    if record is not None:
        try:
            if record["what"] != CHAPTER:
                return None
            fill(d, record)
            d.scope, d.draft, d.name = record["scope"], record["draft"], record["from"]
            record["chapter"]["id"], record["order"]        # all of it is there
            d.record = record
            return d
        except (ValueError, KeyError, TypeError) as e:
            print(f"[deleted] {folder / RECORD} cannot be read: {e}")
            d.problem = UNREADABLE
    elif d.problem and not name:
        return None                                      # another kind's, by its folder's name
    elif not d.problem and (not name or not _versions(folder)):
        return None                                      # nothing the app deleted as a chapter
    text = _read(folder / f"revision_{max(_versions(folder), default=0):03d}.md") or ""
    d.words, d.begins, d.changed = len(text.split()), " ".join(text.split()[:8]), _changed(folder)
    from src.models import project_kind as pk
    with pk.as_manuscript(project, d.scope):
        d.title = pk.say(project, f"Chapter {d.number}")
    return d


def _time(text: str, form: str) -> Optional[datetime]:
    try:
        return datetime.strptime(text, form)
    except ValueError:
        return None


def _versions(folder: Path) -> List[int]:
    try:
        return sorted(int(m.group(1)) for m in map(_VERSION.match, os.listdir(folder)) if m)
    except OSError:
        return []


def home_of(project: Any, d: Deleted) -> Any:
    """The manuscript or the draft it came from, None when that has gone; the
    project, for a subproject."""
    if d.what == SUBPROJECT:
        return project
    if d.draft:
        return project.get_draft(d.draft)
    return project.get_manuscript_for(d.scope or None)


# ── Putting back ───────────────────────────────────────────────────────

def in_the_way(d: Deleted, chapters: List[Any]) -> Any:
    """The chapter it would take the place of: one with its id, or its title."""
    mine = d.record["chapter"]["id"] if d.record else None
    title = " ".join(d.title.split()).casefold()
    return next((c for c in chapters if mine and c.id == mine), None) or next(
        (c for c in chapters if title and " ".join(c.title.split()).casefold() == title), None)


def alike(a: str, b: str) -> bool:
    """The same name, but for its capitals and its spaces."""
    a, b = (" ".join(x.split()).casefold() for x in (a, b))
    return bool(a) and a == b


def dated(d: Deleted, chapters: List[Any]) -> str:
    return dated_title(d, {c.title for c in chapters})


def dated_title(d: Deleted, taken: Set[str]) -> str:
    """Its title with the date it was last changed, one not in ``taken``."""
    day = d.changed or d.deleted_at or datetime.now()
    when = f"{day.day} {day:%b %Y}"
    title, n = f"{d.title} ({when})", 2
    while title in taken:
        title, n = f"{d.title} ({when}, {n})", n + 1
    return title


def put_back(project: Any, d: Deleted, into: Any, save: Callable[[], Any], answer: str = "") -> Any:
    """``d`` in ``into`` (its manuscript, its draft, or the page that shows the
    draft) again: the chapter. ``answer``: REPLACE or KEEP_BOTH, when one is
    :func:`in_the_way`. ``save`` saves the project and returns why it could not
    ("" or None: it did).

    :class:`Refused` when it could not be. ``back``: all is as it was, and it is
    still in ``_deleted``. Not ``back``: the disk would not let the folders go
    back, so ``into`` has the chapters whose folders are among its own."""
    home = _home(project)
    order, there = list(into.chapters), in_the_way(d, into.chapters)
    if there is not None and answer not in (REPLACE, KEEP_BOTH):
        raise ValueError("one is in the way, and nothing was answered")
    new = _chapter(d, home, into)
    if there is not None and answer == KEEP_BOTH:
        new.title = dated(d, order)
        if any(c.id == new.id for c in order):           # what is kept by its id is the present one's
            new.id = str(uuid.uuid4())
        there = None
    now = [c for c in order if c is not there]
    now.insert(order.index(there) if there is not None else _place(d, now), new)
    if d.draft:
        _in_a_draft(project, d, into, order, now, there, home, save)
    else:
        _in_a_manuscript(project, d, into, order, now, new, there, home, save)
    _settled(project, d, new, there, home)
    return new


def _chapter(d: Deleted, home: Path, into: Any) -> Any:
    from src.data.chapter_move import _repoint
    from src.models.project import Chapter, ChapterRevision
    try:
        if d.record:
            new = Chapter(**copy.deepcopy(d.record["chapter"]))
            if d.draft:
                new._of_a_draft = True
                return new
            _repoint(new, new.folder_path or "", d.folder)
        else:
            new = Chapter(id=str(uuid.uuid4()), number=d.number, title=d.title, folder_path=d.folder)
            for n in _versions(home / d.folder):
                path = home / d.folder / f"revision_{n:03d}.md"
                new.revisions.append(ChapterRevision(
                    revision_number=n, file_path=f"{d.folder}/{path.name}", timestamp=datetime.fromtimestamp(
                        path.stat().st_mtime), word_count=len((_read(path) or "").split())))
                new.active_revision_number = n
            new.load_plan_from_file(home)                # its outline is a file of its own
        new.folder_root = into.folder_root
        new.load_content_from_file(home)
        return new
    except (OSError, ValueError, TypeError) as e:
        raise Refused(folder_moves._why(e, home)) from e


def _place(d: Deleted, chapters: List[Any]) -> int:
    """Beside the chapters it stood among: after the nearest one before it that
    is still there, or before the nearest one after it."""
    ids = d.record["order"] if d.record else []
    return place("", ids, d.number, [c.id for c in chapters])


def place(own: str, ids: List[str], number: int, now: List[str]) -> int:
    """Where among ``now`` the one goes that was ``number`` (from 1) of ``ids``;
    ``own``: its id, when its number is not known to be right."""
    at = {i: n for n, i in enumerate(now)}
    mine = ids.index(own) if own in ids else number - 1
    for i in reversed(ids[:mine]):
        if i in at:
            return at[i] + 1
    for i in ids[mine + 1:]:
        if i in at:
            return at[i]
    return min(mine, len(now))


def written(project: Any, before: datetime) -> Optional[bool]:
    """A save that failed may have failed after the project file was written.
    Whether it was: a save gives the project a new ``updated_at`` (it was
    ``before``) and the file has it. None: the file cannot be read."""
    try:
        data = json.loads(Path(project.project_path).read_text(encoding="utf-8"))
        return project.updated_at != before and datetime.fromisoformat(data["updated_at"]) == project.updated_at
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _in_a_draft(project: Any, d: Deleted, into: Any, order: List[Any], now: List[Any], there: Any,
                home: Path, save: Callable[[], Any]) -> None:
    """A saved draft's chapters have no folders: only the project file changes."""
    draft = project.get_draft(d.draft)
    kept = keep(project, order, [there], home, scope=draft.subproject_id, draft=draft) if there else None
    into.chapters = now
    numbers, before = [c.number for c in order], project.updated_at
    _number(now)
    why = save()
    if why and written(project, before) is not True:
        into.chapters = order
        for c, n in zip(order, numbers):
            c.number = n
        if kept:
            kept.undo()
        raise Refused(str(why), unsaved=True)


def _in_a_manuscript(project: Any, d: Deleted, into: Any, order: List[Any], now: List[Any], new: Any,
                     there: Any, home: Path, save: Callable[[], Any]) -> None:
    others = [c.folder_path for _s, ms in project.iter_manuscripts() if ms is not into
              for c in ms.chapters if c.folder_path]
    was, kept = folder_moves.Places([*order, new]), None
    try:
        if there is not None:
            held = [c.folder_path for c in order if c is not there and c.folder_path]
            kept = keep(project, order, [there], home, held + others, scope=d.scope)
        folder_moves.bring(new, home, into.folder_root)
        folder_moves.renumber(now, home, others)
    except Refused as e:
        _undo(d, into, order, now, new, there, was, kept, home, others, Refused(e.why), save)
    into.chapters, before = now, project.updated_at
    why = save()
    if why and (saved := written(project, before)) is not True:
        unsaved = Refused(str(why), unsaved=True)
        if saved is None:                                # the file cannot be read: nothing is renamed by guess
            unsaved.back = False
            raise unsaved
        _undo(d, into, order, now, new, there, was, kept, home, others, unsaved, save)


def _undo(d: Deleted, into: Any, order: List[Any], now: List[Any], new: Any, there: Any, was: Any,
          kept: Optional[Kept], home: Path, others: List[str], refused: Refused, save: Callable[[], Any]) -> None:
    """Every folder where it was, and ``refused`` raised. If the disk will not
    have that, the manuscript has the chapters whose folders are among its own:
    one whose folder is in ``_deleted`` is in the window's list."""
    try:
        was.put_back(home, others)
        into.chapters = order
        if kept:
            kept.undo()
    except Refused:
        refused.back = False
        out = [c for c in (new, there) if c is not None and (c.folder_path or "").startswith(DELETED_DIR + "/")]
        if there is not None and not any(c is there for c in out):
            now = [*now, there]                          # it did not go
            for folder in kept.made if kept else ():
                shutil.rmtree(folder, ignore_errors=True)
        into.chapters = [c for c in now if not any(c is x for x in out)]
        _number(into.chapters)
        if not refused.unsaved:
            save()                                       # the project file: where each folder is now
    raise refused


def _number(chapters: List[Any]) -> None:
    for i, c in enumerate(chapters, 1):
        c.number = i


def _settled(project: Any, d: Deleted, new: Any, there: Any, home: Path) -> None:
    """It is in the project file: its record has done its work."""
    if d.draft:
        _let_go_of_the_copy(d, home)
        return
    _unlink(home / new.folder_path / RECORD)
    from src.data import adapted_from
    try:
        if there is not None:
            adapted_from.forget_chapter(project, there.id)
        if d.record and d.record.get("adapted_from"):
            adapted_from.put_links(project, new.id, d.record["adapted_from"])
    except Exception as e:                               # noqa: BLE001 - the chapter is back; its links are not
        print(f"[deleted] its Adapted from links were not put back: {e}")


def _let_go_of_the_copy(d: Deleted, home: Path) -> None:
    """A saved draft's chapter is whole in the project file again. The folder made
    for it goes, less anything in it that is not just what is in the project."""
    folder, held = home / d.folder, {}
    for rev in d.record["chapter"]["revisions"] or [{"revision_number": 1}]:
        n = rev["revision_number"]
        active = n == d.record["chapter"]["active_revision_number"] or "content" not in rev
        held[f"revision_{n:03d}.md"] = d.record["chapter"]["content"] if active else rev["content"]
    held["plan.md"] = (d.record["chapter"]["planning"]["outline"] or "").strip() or d.record["chapter"]["plan"]
    if not _unlink(folder / RECORD):
        return
    for name, words in held.items():
        if _lines(_read(folder / name)) == _lines(words):
            _unlink(folder / name)
    try:
        folder.rmdir()                                   # only when it is empty
    except OSError:
        pass
