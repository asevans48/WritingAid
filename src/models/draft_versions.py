"""The versions in a draft of the manuscript: their words when it is made
(LF.22, :func:`read_in`), and where they go when it is dropped (LF.18).

A draft's chapters are copies (``WriterProject.create_draft_from_current``). A
copy gets a new id and no folder, and keeps the rest: among it ``created_at``,
the moment its chapter was made, to the millionth of a second. It is in every
project file, moving, renaming or rewriting a chapter leaves it alone, and a
chapter added in the draft has its own. So :func:`came_from` goes by it, and
never by the number, which was how a draft put in another order sent its
versions to the wrong chapters.

**Nothing is guessed.** Where the moment names no chapter, or could name two,
the versions go to none: :func:`drop` writes them as files in the project's
``_deleted`` folder, where a deleted chapter's go (LF.17), and does it first.
The whole draft is written there too, however it is dropped (``dropped_draft``,
LF.25), so that it can be put back. If the disk refuses, nothing is dropped
(``folder_moves.Refused``).

Nothing new is stored in the project file. No Qt.
"""

from __future__ import annotations

import os
import shutil
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, List, Optional, Tuple

from src.models import folder_moves


@dataclass
class Home:
    """A chapter of the draft, its versions, and the chapter they go to (None:
    it has none) with the manuscript that one is in."""
    chapter: Any
    versions: List[Any]
    to: Any = None
    scope: Optional[str] = None


def read_in(copy: Any, files_dir: Path) -> None:
    """``copy``, a chapter of the manuscript just copied for a new draft and
    still with its paths, is given each version's own words. They are in its
    file, and not in memory, once a project has been closed and opened. One
    that cannot be read stays empty: it is never given another's words."""
    for rev in copy.revisions:
        if rev.content or not rev.file_path:
            continue
        try:
            rev.content = copy.load_revision_content(files_dir, rev.revision_number) or ""
        except (OSError, ValueError) as e:            # a drive that has gone; not text
            print(f"[Drafts] Version {rev.revision_number} of '{copy.title}' could not be read: {e}")


def came_from(project: Any, draft: Any, chapter: Any) -> Tuple[Optional[str], Any]:
    """The chapter that ``chapter`` of ``draft`` is a copy of, with the
    manuscript it is in now; (None, None) when that cannot be told."""
    made = chapter.created_at
    if sum(c.created_at == made for c in draft.chapters) == 1:
        all_of_them = [(s, c) for s, c in project.all_chapters() if c.created_at == made]
        own = [x for x in all_of_them if x[0] == draft.subproject_id]
        found = own or all_of_them                # it may have been moved to another manuscript
        if len(found) == 1:
            return found[0]
    return None, None


def homes(project: Any, draft: Any) -> List[Home]:
    """Where each chapter's versions go, in the draft's order. One with no
    version and no words is left out: it has nothing to keep."""
    out = []
    for chapter in draft.chapters:
        versions = _versions(draft, chapter)
        if versions:
            scope, to = came_from(project, draft, chapter)
            out.append(Home(chapter, versions, to, scope))
    return out


def _versions(draft: Any, chapter: Any) -> List[Any]:
    """Its versions, and its words as they are now if none of them has them."""
    from src.models.project import ChapterRevision
    versions = list(chapter.revisions)
    if chapter.content and not any(r.content == chapter.content for r in versions):
        versions.append(ChapterRevision(
            revision_number=0,                    # it gets one where it goes
            content=chapter.content, html_content=chapter.html_content,
            notes=f"Current content of draft '{draft.name}' at time of deletion",
            word_count=chapter.word_count))
    return versions


def project_dir(project: Any) -> Optional[Path]:
    """The project's folder, None when it was never saved."""
    return Path(project.project_path).parent if project.project_path else None


@dataclass
class Dropped:
    """What was done, so that it can be undone when the save after it fails."""
    homes: List[Home] = field(default_factory=list)   # empty: the versions went with the draft
    folder: str = ""                                  # where the draft is kept, and those with no chapter
    _project: Any = None
    _drafts: List[Any] = field(default_factory=list)
    _was: List[Tuple[Any, List[Any], datetime]] = field(default_factory=list)
    _made_room: bool = False                          # ``_deleted`` was made for this
    _before: Optional[datetime] = None                # the project's last save

    def back(self) -> None:
        """The draft is in the project again, and each chapter has the versions
        it had. Their files stay where they are: the project file may say so. What
        was kept of the draft goes, unless the project file was saved without it."""
        from src.models import deleted_store, dropped_draft
        if self.folder and deleted_store.written(self._project, self._before) is False:
            dropped_draft.undo(project_dir(self._project) / self.folder, self._made_room)
        self._project.drafts = self._drafts
        for chapter, revisions, when in self._was:
            chapter.revisions, chapter.updated_at = revisions, when


def drop(project: Any, draft: Any, keep: bool) -> Dropped:
    """``draft`` leaves the project; with ``keep`` its versions stay. Raises
    ``folder_moves.Refused``, with nothing changed, when the draft, or the
    versions that have no chapter to go to, could not be written. In a project
    never saved there is no folder: the draft goes, and is kept nowhere."""
    done, home = Dropped(_project=project, _drafts=project.drafts, _before=project.updated_at), project_dir(project)
    done._made_room = home is not None and not (home / folder_moves.DELETED_DIR).is_dir()
    done.homes = homes(project, draft) if keep else []
    done.folder = _keep([h for h in done.homes if h.to is None], home, project, draft,
                        sum(h.to is not None for h in done.homes))
    if keep:
        for h in done.homes:
            if h.to is not None:
                done._was.append((h.to, h.to.revisions, h.to.updated_at))
                _give(h, home, draft.name)
    project.drafts = [d for d in project.drafts if d is not draft]
    return done


def _give(h: Home, home: Optional[Path], name: str) -> None:
    """The versions, after those the chapter has; the save writes their files."""
    to = h.to
    folder = home / to.folder_path if home and to.folder_path else None
    given = list(to.revisions)
    number = to._next_revision_number()
    for rev in h.versions:
        # A file no version names would stand, and the save not write these words.
        while folder and os.path.lexists(folder / f"revision_{number:03d}.md"):
            number += 1
        new = deepcopy(rev)
        new.revision_number, new.file_path, new.is_original = number, "", False
        where = f"[merged from draft '{name}' (rev {rev.revision_number})]"
        new.notes = f"{new.notes}\n{where}" if new.notes else where
        new.label = new.label or f"from '{name}'"
        given.append(new)
        number += 1
    to.revisions, to.updated_at = given, datetime.now()


def _keep(homeless: List[Home], home: Optional[Path], project: Any, draft: Any, went_home: int) -> str:
    """Written in one folder of the project's ``_deleted``: the whole draft
    (LF.25), and the versions, a folder for each chapter by its number in the
    draft, read back; that folder's place."""
    if home is None:
        if not homeless:
            return ""
        raise folder_moves.Refused("The project has not been saved yet, so it has no folder")
    from src.data import safe_store
    from src.data.chapter_move import _numbered
    from src.models import dropped_draft
    room, now = home / folder_moves.DELETED_DIR, datetime.now()
    whose = f"{draft.subproject_id}_" if draft.subproject_id else ""     # as a deleted chapter's
    place = room / f"{whose}draft_{now:%Y%m%d_%H%M%S}"
    made, mine = not room.is_dir(), False
    try:
        if not home.is_dir():
            raise FileNotFoundError(f"The project's folder is not there ({home})")
        room.mkdir(exist_ok=True)
        if os.path.lexists(place):
            place = _numbered(place)
        place.mkdir()
        mine = True
        dropped_draft.keep(project, draft, place, went_home, now)
        for h in homeless:
            folder, number = place / f"chapter_{h.chapter.number:03d}", 1
            if os.path.lexists(folder):
                folder = _numbered(folder)
            for rev in h.versions:
                number = max(number, rev.revision_number)
                while os.path.lexists(folder / f"revision_{number:03d}.md"):
                    number += 1
                path = folder / f"revision_{number:03d}.md"
                safe_store.write_text(path, rev.content)
                if _lines(path.read_text(encoding="utf-8")) != _lines(rev.content):
                    raise OSError(f"{path.name} does not hold the words it was given")
                number += 1
    except Exception as e:                        # noqa: BLE001 - whatever stopped it, the draft stays
        if mine:                                  # only what was just made here; the draft has the words
            shutil.rmtree(place, ignore_errors=True)
        if made:
            try:
                room.rmdir()                      # only when it is empty
            except OSError:
                pass
        raise folder_moves.Refused(folder_moves._why(e, home)) from e
    return place.relative_to(home).as_posix()


def _lines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")
