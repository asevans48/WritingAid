"""A chapter whose version in use has no file that can be read (LF.23b).

The file of a version can go from the project's folder (deleted in the Finder,
or not yet copied by a sync), or be there and not be readable. The chapter then
opens with the words of its newest other version, or empty. Until LF.23b nobody
was told, and the next save put those words in the missing version's place; a
file that could not be read kept the whole project from opening.

:func:`load` reads a chapter's words, and remembers in the chapter that they are
another's (:class:`StandIn`, in memory only: nothing new is stored). While the
page still says just those words:

* :func:`holds` keeps a save from writing anything for that version;
* :func:`as_it_was` leaves the project file's word counts as they were.

Once the writer has typed, the words are saved under the version's own number
when it has no file, as always. When there is a file under that number, one that
cannot be read or that came back meanwhile, it is let be, and they go in a new
version. A chapter of a saved draft has its words in the project file, and is no
part of this. ``src/ui/missing_version_ui.py`` tells the writer.

No Qt.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional, Tuple

_NUMBER = re.compile(r"revision_(\d+)\.md$")


@dataclass
class StandIn:
    """What a chapter shows in place of the words of its version in use."""
    number: int                 # the version in use
    unreadable: bool            # its file is there and cannot be read; False: there is none
    words: str                  # shown instead ("" when no other version has words)
    source: str                 # the name of the file they are from ("" when there is none)
    word_count: int             # the chapter's, as the project file has it
    highest: int                # the highest number a file in the folder has
    over: bool = False          # the version has its own words again

    @property
    def shown(self) -> Optional[int]:
        """The number of the version whose words are shown."""
        return _number(self.source)


def _number(name: str) -> Optional[int]:
    found = _NUMBER.search(name)
    return int(found.group(1)) if found else None


def _name(number: int) -> str:
    return f"revision_{number:03d}.md"


def _read(path: Path) -> Optional[str]:
    """None when there is no such file; an error when it cannot be read."""
    try:
        return path.read_text(encoding="utf-8")
    except (FileNotFoundError, NotADirectoryError):
        return None


def of(chapter: Any) -> Optional[StandIn]:
    """What ``chapter`` shows for its version in use, None when it has its own words."""
    it = getattr(chapter, "_stand_in", None)
    if (it is None or it.over or getattr(chapter, "_of_a_draft", False)
            or chapter.active_revision_number != it.number):
        return None
    return it


def _same(a: str, b: str) -> bool:
    """The page gives a few characters back as others: a space that does not
    break as a space, the ends of lines as one kind."""
    def plain(text: str) -> str:
        return re.sub("\r\n|[\r\u2028\u2029]", "\n", text or "").replace("\u00a0", " ")
    return plain(a) == plain(b)


def untouched(chapter: Any) -> bool:
    """It shows stand-in words, and nothing has been typed."""
    it = of(chapter)
    return it is not None and _same(chapter.content, it.words)


# ── Reading ────────────────────────────────────────────────────────────

def load(chapter: Any, project_dir: Path) -> bool:
    """The words of a chapter that has a folder: ``Chapter.load_content_from_file``."""
    rev, was = chapter._get_active_revision(), of(chapter)
    in_memory = "" if untouched(chapter) else chapter.content
    unreadable, tried = False, []
    if rev is not None:
        # The path may be old after a crash while a chapter moved: then the folder's.
        own = f"{chapter.folder_path}/{_name(rev.revision_number)}"
        tried = list(dict.fromkeys(p for p in (rev.file_path, own) if p))
        for place in tried:
            try:
                words = _read(project_dir / place)
            except (OSError, ValueError) as e:
                print(f"[missing version] {place} cannot be read: {e}")
                unreadable = True
                continue
            if words is not None:
                rev.file_path = place
                return _take(chapter, words, None)
        kept = next((w for w in (rev.content, in_memory) if (w or "").strip()), "")
        if kept:                                   # its own words, not yet in a file
            # Never over the file that cannot be read: words not a stand-in's are "typed".
            return _take(chapter, kept, unreadable and StandIn(
                rev.revision_number, True, "", "", chapter.word_count, _highest(chapter, project_dir)))
    words, source = _another(chapter, project_dir, rev, tried)
    if rev is None or (words and not source):      # no version yet; a flat file from before folders
        return bool(words) and _take(chapter, words, None)
    it = StandIn(rev.revision_number, unreadable, words, source,
                 was.word_count if was else chapter.word_count, _highest(chapter, project_dir))
    shown = shown_revision(chapter, it)
    if shown is not None:                          # so a copy saved elsewhere has them, as its own
        shown.content = words
    _take(chapter, words, it)
    return bool(words)


def _take(chapter: Any, words: str, it: Any) -> bool:
    chapter.content = words
    chapter.word_count = len(words.split())
    chapter._stand_in = it or None
    return True


def _another(chapter: Any, project_dir: Path, rev: Any, tried: list) -> Tuple[str, str]:
    """Another version's words, the newest that has any, and its file's name;
    those of a flat file have no name."""
    mine = _name(rev.revision_number) if rev is not None else ""
    for path in _files(chapter, project_dir):
        if path.name == mine:
            continue
        try:
            words = _read(path) or ""
        except (OSError, ValueError):
            continue
        if words.strip():
            return words, path.name
    for r in sorted(chapter.revisions, key=lambda r: r.revision_number, reverse=True):
        if r is not rev and (r.content or "").strip():
            return r.content, _name(r.revision_number)
    if chapter.file_path and chapter.file_path not in tried:
        try:
            return _read(project_dir / chapter.file_path) or "", ""
        except (OSError, ValueError):
            pass
    return "", ""


def _files(chapter: Any, project_dir: Path) -> list:
    try:
        return sorted((project_dir / chapter.folder_path).glob("revision_*.md"), reverse=True)
    except OSError:
        return []


def _highest(chapter: Any, project_dir: Path) -> int:
    return max([_number(f.name) or 0 for f in _files(chapter, project_dir)], default=0)


def shown_revision(chapter: Any, it: Optional[StandIn] = None) -> Any:
    """The version whose words are shown; None when no version has that file."""
    it = it or of(chapter)
    return next((r for r in chapter.revisions if it and r.revision_number == it.shown), None)


def words_of(chapter: Any, project_dir: Optional[Path], number: int) -> str:
    """A version's words, "" when they cannot be read."""
    rev = next((r for r in chapter.revisions if r.revision_number == number), None)
    try:
        return (chapter.load_revision_content(project_dir, number) if project_dir
                else rev and rev.content) or ""
    except (OSError, ValueError):
        return (rev and rev.content) or ""


def lost(chapter: Any, number: int, project_dir: Optional[Path]) -> bool:
    """That version cannot be gone back to: its file cannot be read, or it had
    words and has no file."""
    rev = next((r for r in chapter.revisions if r.revision_number == number), None)
    if rev is None or not project_dir or not rev.file_path:
        return False
    try:
        return (_read(Path(project_dir) / rev.file_path) is None
                and not rev.content and rev.word_count > 0)
    except (OSError, ValueError):
        return True


# ── Saving ─────────────────────────────────────────────────────────────

def holds(chapter: Any, project_dir: Path) -> bool:
    """Asked before the version in use is written: whether to write nothing. When
    its number has a file that must not be written over, the version in use is
    a new one after this."""
    it = of(chapter)
    if it is None:
        return False
    folder = Path(project_dir) / chapter.folder_path
    if untouched(chapter) and (not it.words or shown_revision(chapter) is not None
                               or (folder / it.source).is_file()):
        return True                                # the words shown are kept as what they are
    if os.path.lexists(folder / _name(it.number)):
        _new_version(chapter, it, folder)
    return False


def _new_version(chapter: Any, it: StandIn, folder: Path) -> None:
    from src.models.project import ChapterRevision
    number = chapter._next_revision_number()
    while os.path.lexists(folder / _name(number)):
        number += 1
    chapter.revisions.append(ChapterRevision(
        revision_number=number, file_path=f"{chapter.folder_path}/{_name(number)}",
        parent_revision_number=it.shown,
        notes=f"Typed while Version #{it.number} could not be read"))
    chapter.active_revision_number = number


def over(chapter: Any) -> None:
    """The version in use has its own words: they were just written, or read."""
    it = of(chapter)
    if it is not None:
        it.over = True


def next_number(chapter: Any, number: int) -> int:
    """``number``, or the next that no file in the folder had when the chapter
    was read: with one file gone, others may be there that no version names."""
    it = getattr(chapter, "_stand_in", None)
    if it is None or getattr(chapter, "_of_a_draft", False):
        return number
    return max(number, it.highest + 1)


def as_it_was(project: Any, project_dict: dict) -> None:
    """The word counts of the chapters held back, in what is about to be written
    as the project file, are those it had."""
    dicts = [project_dict.get("manuscript", {})] + [
        sp.get("manuscript", {}) for sp in project_dict.get("subprojects", [])]
    for (_scope, manuscript), stored in zip(project.iter_manuscripts(), dicts):
        rows = stored.get("chapters", [])
        held = [(row, of(c)) for c, row in zip(manuscript.chapters, rows) if untouched(c)]
        if not held:
            continue
        counted = stored.get("total_word_count") == sum(row["word_count"] for row in rows)
        for row, it in held:
            row["word_count"] = it.word_count
        if counted:
            stored["total_word_count"] = sum(row["word_count"] for row in rows)
