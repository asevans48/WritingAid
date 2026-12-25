"""The chapters' folders follow the chapters' order: all of them, or none (LF.11).

A chapter's folder is called for its number (``chapters/chapter_002``), so a
chapter moved, added or deleted means folders renamed. :func:`renumber` does
it whole or puts everything back (rule 15):

* **Nothing is deleted.** A folder no chapter names, standing where one must
  go, is renamed (``chapter_002_2``), as ``src/data/chapter_move.py`` does.
* **Only ``os.rename``.** ``shutil.move`` answers a refused rename by copying
  the folder and deleting the first one, which can stop half-way.
* **A refusal undoes the move.** Folders already moved go back. If the disk will
  not have that either, nothing more is tried, and each chapter names the place
  its folder is in, so a save writes what the disk has.
* **A folder belongs to one chapter,** settled before anything moves: one never
  saved has none, and takes nobody's.

LF.17: a deleted chapter's folder is moved to the project's ``_deleted`` folder
(:func:`put_aside`), as a dropped subproject's is to ``subprojects/_deleted``;
nothing reads chapters from there but ``deleted_store`` (LF.24), which keeps the
rest of the chapter beside its files and puts it back. And the project file says which folder is
whose, so a move stands only when the file could be saved after it:
:class:`Places` remembers where the folders were and puts them back.

Whether chapters have folders at all (a saved draft's have not) is
``own_files``'s to say. No Qt.
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple


DELETED_DIR = "_deleted"


class Refused(Exception):
    """The folders were not moved. ``back`` is False when the disk would not
    let those already moved be put back. ``unsaved``: they moved, the save after
    it failed, and ``back`` says whether they are where they were."""

    def __init__(self, why: str, back: bool = True, unsaved: bool = False):
        super().__init__(why)
        self.why, self.back, self.unsaved = why, back, unsaved


class _Way:
    """The renames made, so that they can be undone."""

    def __init__(self) -> None:
        self.done: List[Tuple[Path, Path]] = []

    def go(self, src: Path, dst: Path) -> None:
        if os.path.lexists(dst):
            raise FileExistsError(f"{dst.name} is already there")
        try:
            os.rename(src, dst)
        except OSError:
            if os.path.lexists(dst) and not os.path.lexists(src):
                self.done.append((src, dst))      # said no, and did it (a network drive)
            raise
        self.done.append((src, dst))

    def back(self) -> bool:
        """Undone, last first; False at the first the disk refuses, and no more tried."""
        while self.done:
            src, dst = self.done[-1]
            try:
                if os.path.lexists(src):
                    return False
                os.rename(dst, src)
            except OSError as e:
                print(f"[folders] could not put back {dst}: {e}")
                return False
            self.done.pop()
        return True

    def now(self, path: Path) -> Path:
        """Where the folder that was at ``path`` is."""
        for src, dst in self.done:
            path = dst if src == path else path
        return path


def _why(e: Exception, project_dir: Path) -> str:
    words = getattr(e, "strerror", None) or str(e) or type(e).__name__
    name = getattr(e, "filename", None)
    try:
        return f"{words} ({Path(name).relative_to(project_dir).as_posix()})" if name else words
    except (TypeError, ValueError):
        return words


def renumber(chapters: List[Any], project_dir: Any, taken: Iterable[str] = ()) -> None:
    """``chapters`` numbered in their order, and their folders with them.
    ``taken``: folders that other manuscripts' chapters name. Raises
    :class:`Refused`, with every number and every folder as it was."""
    from src.data.chapter_move import _repoint
    project_dir = Path(project_dir)
    _there(project_dir, chapters)
    plan = [(c, c.folder_path or "", f"{c._chapter_root()}/chapter_{i:03d}")
            for i, c in enumerate(chapters, 1)]
    _all_or_none(plan, project_dir, set(taken))
    for i, (c, old, new) in enumerate(plan, 1):
        c.number = i
        if old and old != new:
            _repoint(c, old, new)
        c.folder_path = new


def _there(project_dir: Path, chapters: List[Any]) -> None:
    if not project_dir.is_dir() and any(c.folder_path for c in chapters):
        raise Refused(f"The project's folder is not there ({project_dir})")


def _all_or_none(plan: List[Tuple[Any, str, str]], project_dir: Path, taken: set) -> None:
    """The folders of ``plan`` (chapter, the folder it names, the one it is to
    have) renamed, all or none; the chapters are then the caller's to point at
    them. Raises :class:`Refused`."""
    from src.data.chapter_move import _numbered, _repoint
    # Whose each folder on disk is: one never saved (no version) gives way.
    owner: Dict[str, Any] = {}
    for c, old, _new in sorted(plan, key=lambda x: not x[0].revisions):
        if old and old not in owner and (project_dir / old).is_dir():
            owner[old] = c
    moving = [(old, new) for c, old, new in plan if old != new and owner.get(old) is c]
    way = _Way()
    try:
        for _c, old, new in plan:
            spot = project_dir / new
            if old != new and new in taken:
                raise FileExistsError(f"{new} is another chapter's")
            if old != new and new not in owner and os.path.lexists(spot):
                way.go(spot, _numbered(spot))     # no chapter's: kept, under another name
        waiting = [(project_dir / old, project_dir / new) for old, new in moving]
        while waiting:
            step = next((s for s in waiting if not os.path.lexists(s[1])), None)
            if step is None:                      # they wait for each other: one steps aside
                src, dst = waiting.pop(0)
                aside = src.with_name(f"_tmp_relocate_{uuid.uuid4().hex[:8]}")
                way.go(src, aside)
                waiting.append((aside, dst))
            else:
                waiting.remove(step)
                way.go(*step)
    except Exception as e:                        # noqa: BLE001 - whatever stopped it, it goes back
        back = way.back()
        for old, c in owner.items():
            at = way.now(project_dir / old).relative_to(project_dir).as_posix()
            if at != old:
                _repoint(c, old, at)
        raise Refused(_why(e, project_dir), back) from e


def aside(chapter: Any, project_dir: Any, when: datetime) -> Path:
    """A free place in ``_deleted`` for ``chapter``, deleted at ``when``."""
    from src.data.chapter_move import _numbered
    root = chapter._chapter_root().split("/")             # a subproject's: its id goes first
    whose = f"{root[1]}_" if len(root) == 3 else ""
    place = Path(project_dir) / DELETED_DIR / f"{whose}chapter_{chapter.number:03d}_{when:%Y%m%d_%H%M%S}"
    return _numbered(place) if os.path.lexists(place) else place


def bring(chapter: Any, project_dir: Any, root: str) -> None:
    """The folder ``chapter`` names, which is in ``_deleted``, moved among those of
    ``root`` under a name none has; :func:`renumber` then gives it its own
    (LF.24). Raises :class:`Refused`, with it where it was."""
    from src.data.chapter_move import _numbered, _repoint
    project_dir, old = Path(project_dir), chapter.folder_path
    place = project_dir / root / f"chapter_{chapter.number:03d}"
    try:
        place.parent.mkdir(parents=True, exist_ok=True)
        if os.path.lexists(place):
            place = _numbered(place)
        _Way().go(project_dir / old, place)
    except OSError as e:
        raise Refused(_why(e, project_dir)) from e
    _repoint(chapter, old, place.relative_to(project_dir).as_posix())


def put_aside(chapters: List[Any], project_dir: Any, held: Iterable[str] = (),
              when: Optional[datetime] = None) -> List[str]:
    """The folders of ``chapters``, which are being deleted, moved into the
    project's ``_deleted`` folder: all of them, or none (:class:`Refused`). Each
    chapter then names its new place; the places are returned. One with no
    folder on disk has nothing to keep, and a folder in ``held`` (another
    chapter names it) stays."""
    from src.data.chapter_move import _repoint
    project_dir, held = Path(project_dir), set(held)
    _there(project_dir, chapters)
    room, way, named = project_dir / DELETED_DIR, _Way(), []
    made = not room.is_dir()
    when = when or datetime.now()
    try:
        for c in chapters:
            old = c.folder_path or ""
            if not old or old in held or not (project_dir / old).is_dir():
                continue
            room.mkdir(exist_ok=True)
            named.append((c, old))
            way.go(project_dir / old, aside(c, project_dir, when))
    except Exception as e:                        # noqa: BLE001 - whatever stopped it, it goes back
        back = way.back()
        for c, old in named:
            at = way.now(project_dir / old).relative_to(project_dir).as_posix()
            if at != old:
                _repoint(c, old, at)
        if made and back:
            try:
                room.rmdir()                      # only when it is empty
            except OSError:
                pass
        raise Refused(_why(e, project_dir), back) from e
    for c, old in named:
        _repoint(c, old, way.now(project_dir / old).relative_to(project_dir).as_posix())
    return [c.folder_path for c, _old in named]


class Places:
    """The chapters, their order and their folders before a move, for when the
    save after it fails."""

    def __init__(self, chapters: List[Any]) -> None:
        self.order = list(chapters)
        self.was = [(c, c.number, c.folder_path) for c in chapters]

    def moved(self) -> bool:
        return any((c.folder_path or "") != (was or "") for c, _n, was in self.was)

    def put_back(self, project_dir: Any, taken: Iterable[str] = ()) -> None:
        """Every folder where it was, or none moved (:class:`Refused`)."""
        from src.data.chapter_move import _repoint
        project_dir = Path(project_dir)
        _there(project_dir, self.order)
        used = {was for _c, _n, was in self.was if was} | set(taken)
        plan = []
        for c, n, was in self.was:
            old = c.folder_path or ""
            if not was and old and (project_dir / old).is_dir():
                # It had none, and the save that failed wrote its words in one.
                name = was = f"{c.folder_root}/chapter_{n:03d}"
                i = 2
                while was in used or (was != old and os.path.lexists(project_dir / was)):
                    was, i = f"{name}_{i}", i + 1
                used.add(was)
            plan.append((c, old, was or ""))
        _all_or_none([p for p in plan if p[2]], project_dir, set(taken))
        for (c, old, was), (_c, n, had) in zip(plan, self.was):
            c.number = n
            if old and was and old != was:
                _repoint(c, old, was)
            c.folder_path = was or had
            if not was:                           # still nothing on disk
                for r in c.revisions:
                    r.file_path = ""

    def undo_opening(self, project_dir: Any) -> None:
        """The project opened, :func:`settle` renamed folders, and the save after
        it failed: they go back to the names the project file has."""
        if not self.moved():
            return
        numbers = [c.number for c in self.order]
        try:
            self.put_back(project_dir)
        except Refused as e:
            print(f"  The folders keep the names they were given: {e.why}")
        for c, number in zip(self.order, numbers):
            c.number = number


def in_the_file(project_file: Any) -> Optional[Dict[str, str]]:
    """Each chapter's folder as the project file on disk has it, by the
    chapter's id; None when it cannot be read."""
    try:
        data = json.loads(Path(project_file).read_text(encoding="utf-8"))
        manuscripts = [data["manuscript"]] + [s["manuscript"] for s in data.get("subprojects") or []]
        return {c["id"]: c.get("folder_path") or "" for m in manuscripts for c in m["chapters"]}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def holds_files(folder: Path) -> bool:
    """Something is kept there (or it cannot be told): not a place for a new
    chapter. The system's own small files do not count."""
    try:
        return any(not (e.name.startswith("._") or e.name == ".DS_Store") for e in folder.iterdir())
    except FileNotFoundError:
        return False
    except OSError:
        return True


def settle(chapter: Any, project_dir: Path) -> bool:
    """As a project opens: a chapter whose folder is not called for its number
    has it renamed, when that place is free. While its own folder is there and
    cannot be, it keeps naming that one: the other is another chapter's.
    True when its paths changed."""
    from src.data.chapter_move import _repoint
    old, new = chapter.folder_path, chapter._folder_name()
    if not old or old == new:
        return False
    if (project_dir / old).exists():
        try:
            _Way().go(project_dir / old, project_dir / new)
        except OSError as e:
            print(f"  {old} is kept under that name: {e}")
            return False
        print(f"  Reconciling chapter folder: {old} → {new}")
    _repoint(chapter, old, new)
    return True


def own_places(project: Any, project_dir: Path) -> None:
    """Before a save: a new chapter whose number names a folder that another
    chapter still has (it could not be renamed), or one with files in it that
    no chapter names (LF.17), gets a place of its own."""
    chapters = [c for _scope, c in project.all_chapters()]
    held = {c.folder_path for c in chapters if c.folder_path}
    for c in chapters:
        if c.folder_path or not (c.revisions or c.content):    # nothing to write yet
            continue
        name = place = c._folder_name()
        n = 2
        while place in held or holds_files(project_dir / place):
            place, n = f"{name}_{n}", n + 1
        if place != name:
            c.folder_path = place
        held.add(place)
