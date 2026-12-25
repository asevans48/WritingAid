"""What was deleted is erased 14 days after (LF.26). The one place where the app
erases without asking at that moment: the writer asked for it, and is told when
the thing is deleted. It cannot be taken back, so this is narrow, and **in any
doubt a thing is kept**.

* :func:`due` decides, from what ``deleted_store.listing`` gives and the time it is
  handed. A thing with its own readable ``deleted.json`` goes; and since LF.34 (the
  writer: "delete the old things in _deleted") an **old** one, from before LF.24 and
  LF.25, that has none: only by a name just as the app gave it (:data:`OLD`). One whose
  ``deleted.json`` is there and cannot be read, or is a newer app's, is kept.
* One the project may still use (``Deleted.held``) is kept.
* The time is the record's ``deleted_at`` and the stamp in the folder's name, the
  later of the two; if either cannot be read, it is kept. An old one has the stamp
  only. Never the disk's times: a copied project has new ones.
* :func:`erase` takes one folder, directly inside ``<project>/_deleted`` or
  ``<project>/subprojects/_deleted``, with no link on the way to it, looked at again
  at that moment. A link inside it goes; what the link points at stays. The record
  goes last (an old one's versions, or its ``subproject.json``), so what a failure
  leaves is still listed and still due the next time.

:func:`run` is made for a thread: it reads the project only through :func:`seen`,
taken before. When it runs, and what stops it, is ``src/ui/deleted_erasing.py``'s.
No Qt.
"""

from __future__ import annotations

import os
import re
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable, List, Optional

from src.models import deleted_store as store
from src.models.folder_moves import DELETED_DIR
from src.models.whole_folder import rmtree as _rmtree

KEEP_DAYS = 14

#: Where each kind of thing is, in the project's folder. Nothing is erased anywhere else.
ROOMS = {store.CHAPTER: DELETED_DIR, store.DRAFT: DELETED_DIR, store.SUBPROJECT: f"subprojects/{DELETED_DIR}",
         store.VERSIONS: DELETED_DIR}

#: The app's stamp at the end of the folder's name; ``_2`` after it when the name was taken.
_STAMP = re.compile(r"_(\d{8}_\d{6})(?:_\d+)?$")

#: The whole name of an old thing, with no record to say what it is: just as the app
#: named it, a subproject's id being eight of 0-9 and a-f.
_WHEN = r"_[0-9]{8}_[0-9]{6}(?:_[0-9]+)?"
OLD = {store.CHAPTER: re.compile(rf"(?:[0-9a-f]{{8}}_)?chapter_[0-9]{{3,}}{_WHEN}"),
       store.VERSIONS: re.compile(rf"(?:[0-9a-f]{{8}}_)?draft{_WHEN}"),
       store.SUBPROJECT: re.compile(rf"[0-9a-f]{{8}}{_WHEN}")}


# ── What is due ────────────────────────────────────────────────────────

def counts_from(d: store.Deleted) -> Optional[datetime]:
    """The moment its days are counted from. None: it is never erased."""
    if d.problem or d.held or d.deleted_at is None or d.deleted_at.tzinfo is not None:
        return None
    room, _, name = d.folder.rpartition("/")
    if d.what == store.VERSIONS and d.record is not None:
        return None                                      # those have none
    if d.record is None and (d.what not in OLD or not OLD[d.what].fullmatch(name)):
        return None
    stamp = _STAMP.search(name)
    if d.what not in ROOMS or room != ROOMS[d.what] or stamp is None:
        return None
    named = store._time(stamp[1], "%Y%m%d_%H%M%S")
    return None if named is None else max(named, d.deleted_at)


def ends(d: store.Deleted) -> Optional[datetime]:
    """The moment it may be erased from. None: never."""
    at = counts_from(d)
    return None if at is None else at + timedelta(days=KEEP_DAYS)


def due(things: List[store.Deleted], now: datetime) -> List[store.Deleted]:
    """Those of ``things`` that were deleted 14 whole days or more before ``now``."""
    return [d for d in things if (end := ends(d)) is not None and end <= now]


# ── The erasing ────────────────────────────────────────────────────────

def seen(project: Any) -> Any:
    """What ``deleted_store.listing`` asks of a project, as it is now: the project
    itself is the window's thread's. A saved draft's chapters are among them, so
    that nothing a chapter names is taken for deleted."""
    def named(c: Any) -> Any:
        return SimpleNamespace(folder_path=c.folder_path, file_path=c.file_path,
                               revisions=[SimpleNamespace(file_path=r.file_path) for r in c.revisions])
    chapters = [(scope, named(c)) for scope, c in project.all_chapters()]
    chapters += [(d.subproject_id, named(c)) for d in project.drafts for c in d.chapters]
    roots = [(scope, SimpleNamespace(folder_root=ms.folder_root)) for scope, ms in project.iter_manuscripts()]
    return SimpleNamespace(
        project_path=str(project.project_path), subprojects=[SimpleNamespace(id=s.id) for s in project.subprojects],
        all_chapters=lambda: chapters, iter_manuscripts=lambda: roots)


def anything(project_dir: Any) -> bool:
    """There is a ``_deleted`` folder to look in."""
    return any((Path(project_dir) / room).is_dir() for room in set(ROOMS.values()))


def run(project: Any, now: datetime, go_on: Callable[[], bool]) -> List[str]:
    """Everything that is due erased, one thing after another while ``go_on()``:
    the folders that went. ``project`` is what :func:`seen` gave."""
    home = Path(project.project_path).parent
    return [d.folder for d in due(store.listing(project), now) if go_on() and erase(home, d)]


def _place(home: Path, d: store.Deleted) -> Optional[Path]:
    """Its folder, by its real path, when it is where such a thing is; else None."""
    room, _, name = d.folder.rpartition("/")
    if ROOMS.get(d.what) != room or name in ("", ".", ".."):
        return None
    try:
        folder = home.resolve(strict=True) / room / name
        record = folder / store.RECORD
        there = folder.resolve(strict=True) == folder and folder.is_dir()
        if d.record is None:                             # an old one: there is none, whatever it is
            return folder if there and not d.problem and not os.path.lexists(record) else None
        return folder if there and record.is_file() and not record.is_symlink() else None
    except (OSError, RuntimeError):
        return None


def _tells(d: store.Deleted, e: Any) -> int:
    """What the list knows the folder by goes last, so that what a failure leaves is
    still in it: the record; for an old one, a subproject's own file, or versions."""
    from src.models.project import SUBPROJECT_SIDECAR
    if d.record is not None:
        return int(e.name == store.RECORD)
    if d.what == store.SUBPROJECT:
        return int(e.name == SUBPROJECT_SIDECAR)
    return 2 if store._VERSION.match(e.name) else int(e.is_dir(follow_symlinks=False))


def _empty(folder: Any, d: store.Deleted) -> None:
    with os.scandir(folder) as found:
        entries = sorted(found, key=lambda e: _tells(d, e))
    for e in entries:
        if not e.is_dir(follow_symlinks=False):
            _unlink(e.path)
        elif d.what == store.VERSIONS:                   # a chapter's: its versions last too
            _empty(e.path, d)
            os.rmdir(e.path)
        else:
            _rmtree(e.path)


def erase(home: Path, d: store.Deleted) -> bool:
    """The folder of ``d`` erased. False when it was not, or not all of it: what is
    left is still in the list."""
    folder = None
    try:
        folder = _place(home, d)
        if folder is None:
            return False
        _empty(folder, d)
        os.rmdir(folder)                                 # only when it is empty
        return True
    except Exception as e:                               # noqa: BLE001 - whatever stopped it, it stops here
        print(f"[deleted] {folder or d.folder} is not all erased; the next opening tries again: {e}")
        return False


def _unlink(path: str) -> None:
    try:
        os.unlink(path)
    except FileNotFoundError:                            # macOS takes a file's "._" companion with it
        pass
