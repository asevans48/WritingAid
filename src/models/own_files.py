"""Whose files a chapter's versions go in (LF.8d; the rule is LF.8c's).

A chapter of a saved draft of the manuscript has no files: its words are in
the project file, and the folder its number names is the main chapter's. So
nothing that keeps a version may give it a folder, or write in one it was given.
A chapter of the manuscript that was never saved has no folder either, and is to
have one. They are told apart by what they belong to. :func:`files_dir` is asked
by the blank version, Chat's drafting and Chat's rewriting.

LF.8e: nor may adding, moving or deleting a chapter of a saved draft touch a
folder. :func:`let_go`, :func:`renumbered` and :func:`delete_question` are asked
by the Write screen, and ``Chapter`` itself refuses (``_of_a_draft``).

No Qt.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional

from src.models.deleted_erased import KEEP_DAYS

NOT_KEPT = "What is there now could not be saved as a version first. Nothing was changed."


#: The one way back (LF.24): the File menu's entry, named wherever deleting is asked about.
WAY_BACK = "File ▸ Put Back Deleted…"
#: How long it is kept (LF.26): said when it is deleted, since nothing asks when it is erased.
FOR_DAYS = f"kept for {KEEP_DAYS} days, then erased"
PUT_BACK = f"It is {FOR_DAYS}. Until then you can put it back from {WAY_BACK}"
PUT_THEM_BACK = f"They are {FOR_DAYS}. Until then you can put them back from {WAY_BACK}"
NEVER_SAVED = "The project has not been saved yet, so it cannot be put back."
NOT_TOUCHED = "The manuscript's own chapters and their versions are not touched."


class NotKept(Exception):
    """The words that were there could not be kept, so nothing was changed."""

    def __init__(self, why: Any = ""):
        super().__init__(NOT_KEPT)
        if why:
            print(f"[words kept] {why}")


def files_dir(chapter: Any, project_dir: Any, project: Any = None) -> Optional[Path]:
    """``project_dir`` when ``chapter``'s versions are written as files, else
    None: they are kept in memory, and go in the project file at the save.
    Without a ``project`` to ask, a chapter with no folder has no files."""
    if not project_dir:
        return None
    mine = _in_the_project(project, chapter)
    if mine is None:
        return Path(project_dir) if chapter.folder_path else None
    if not mine:
        _let_go(chapter)
        return None
    if not chapter.folder_path:
        project._normalize_manuscript_roots()          # a novella's new one: not the main folder
        name = chapter._folder_name()
        if any(c is not chapter and c.folder_path == name for _s, c in project.all_chapters()):
            return None                                # another's until the save sorts them out
        from src.models.folder_moves import holds_files
        if holds_files(Path(project_dir) / name):      # LF.17: no chapter's, and kept: the same
            return None
    return Path(project_dir)


def _in_the_project(project: Any, chapter: Any) -> Optional[bool]:
    """A part of the manuscript or of a novella; False for one of a saved
    draft; None when there is no project that can say."""
    try:
        own = [c for _scope, c in project.all_chapters()]
        drafted = [c for d in project.drafts for c in d.chapters]
    except AttributeError:
        return None
    if any(c is chapter for c in own):
        return True
    return not any(c is chapter for c in drafted) and any(c.id == chapter.id for c in own)


def _let_go(chapter: Any) -> None:
    """The folder it was given is the main chapter's. Its versions' words are
    held in memory and in the project file; only the paths go."""
    if chapter.folder_path or chapter.file_path:
        chapter.folder_path, chapter.file_path = "", None
        for rev in chapter.revisions:
            rev.file_path = ""


def let_go(project: Any, chapters: List[Any]) -> bool:
    """Whether these are a saved draft's chapters. They then have no folder to
    move or delete, and one given by the older code is let go of; nothing on
    disk is touched."""
    if not chapters or any(_in_the_project(project, c) is not False for c in chapters):
        return False
    for chapter in chapters:
        _let_go(chapter)
    return True


def renumbered(project: Any, chapters: List[Any]) -> bool:
    """A saved draft's chapters numbered in their order, in memory only. False,
    and nothing done, for the manuscript's own: their folders move too."""
    if not let_go(project, chapters):
        return False
    for i, chapter in enumerate(chapters, 1):
        chapter.number = i
    return True


def draft_name(project: Any, chapters: List[Any]) -> str:
    """The saved draft these are in ("" when they are the manuscript's own)."""
    if not let_go(project, chapters):
        return ""
    return next((d.name for d in project.drafts
                 if any(c is mine for c in d.chapters for mine in chapters)), "")


def delete_question(project: Any, chapters: List[Any], chapter: Any) -> str:
    """What to ask before ``chapter`` of a saved draft (``chapters``) goes; ""
    for one of the manuscript's own, whose question says its folder goes."""
    if not let_go(project, chapters):
        return ""
    from src.models.project_kind import say
    n = len(chapter.revisions)
    has = f"Its words, its {n} version{'s' if n != 1 else ''}" if n else "Its words"
    goes = (f"{has}, its Planner and its annotations go with it. {PUT_BACK} " if getattr(project, "project_path", None)
            else f"{has} go with it. {NEVER_SAVED} ")
    name = draft_name(project, chapters)
    return say(project, "Delete Chapter {number}: “{title}” from the draft{name}?\n\n" + goes
               + NOT_TOUCHED).format(
                   number=chapter.number, title=chapter.title, name=f" “{name}”" if name else "")


def goes_to(chapters: List[Any], project_dir: Any) -> str:
    """What becomes of the manuscript's own ``chapters`` when they are deleted
    (LF.17): said before the writer is asked. The words are a chapter's; the
    caller puts them in the kind's (``project_kind.say``)."""
    from src.models.folder_moves import DELETED_DIR
    if not project_dir:                              # never saved: there is nowhere to keep it
        return "The words go with it: nothing of it is on disk yet. " + NEVER_SAVED
    on_disk = [c for c in chapters if c.folder_path and (Path(project_dir) / c.folder_path).is_dir()]
    where = f"the “{DELETED_DIR}” folder inside the project's folder"
    if len(chapters) == 1 and on_disk:
        n = len(chapters[0].revisions)
        return (f"It leaves the manuscript. Its folder, with its {n} version{'s' if n != 1 else ''} and its saved "
                f"copies, is moved to {where}, with its Planner and its annotations.\n\n{PUT_BACK}")
    if len(chapters) == 1:
        return (f"It leaves the manuscript. Its words, its Planner and its annotations are put in {where}."
                f"\n\n{PUT_BACK}")
    return (f"They leave the manuscript. The folder of each, with its versions and its saved copies, is moved to "
            f"{where}, with its Planner and its annotations. {PUT_THEM_BACK}")


def undoing(chapter: Any):
    """A call that puts the chapter's versions back as they are now."""
    revisions, active, folder = (list(chapter.revisions), chapter.active_revision_number,
                                 chapter.folder_path)

    def back() -> None:
        chapter.revisions, chapter.active_revision_number = revisions, active
        chapter.folder_path = folder
    return back
