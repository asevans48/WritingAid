"""A blank version of a chapter, and the words that were there kept (LF.8c).

``Chapter.create_blank_revision`` calls :func:`start`. In this order (rule 15):

1. the words of the page (``chapter.content``) go into the version in use, in
   memory and, for a chapter with a folder, in its file, which is read back;
2. the blank version is made after it, with an empty file;
3. only then is the page emptied.

If 1 or 2 cannot be done the error is raised, and the chapter is as it was.
Until LF.8c the "blank" version was a copy of the page, and the version before
it held the words of the last save, without what was typed since.

Nothing new is stored: a version is a ``ChapterRevision`` as before. Its
``label`` says that it began blank, and ``parent_revision_number`` which
version holds the words that were there.

No Qt.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from src.models.own_files import files_dir

LABEL = "Blank version"
BEFORE = "Before the blank version"


def start(chapter: Any, project_dir: Optional[Path] = None, notes: str = "", html: str = "") -> Any:
    """The blank version, now the one in use. ``html``: a formatted copy that
    says the page's words, when there is one."""
    was = (list(chapter.revisions), chapter.active_revision_number, chapter.html_content)
    try:
        kept = _keep(chapter, project_dir, html)
        blank = chapter.add_revision(notes=notes, content="", html_content="",
                                     project_dir=project_dir)
    except Exception:
        chapter.revisions, chapter.active_revision_number, chapter.html_content = was
        raise
    blank.label, blank.parent_revision_number = LABEL, kept.revision_number
    chapter.content = chapter.html_content = ""
    chapter.word_count = 0
    return blank


def _in_use(chapter: Any) -> Any:
    return next((r for r in chapter.revisions
                 if r.revision_number == chapter.active_revision_number), None)


def _keep(chapter: Any, project_dir: Optional[Path], html: str) -> Any:
    """The page's words in the version in use; that version."""
    from src.models import missing_version
    project_dir = files_dir(chapter, project_dir)
    if project_dir and missing_version.holds(chapter, project_dir):    # LF.23b: they are kept already
        return missing_version.shown_revision(chapter) or _in_use(chapter)
    words, rev = chapter.content or "", _in_use(chapter)
    if rev is not None and not words.strip():
        held = (chapter.load_revision_content(project_dir, rev.revision_number)
                if project_dir else rev.content) or rev.content
        if held.strip():                  # an empty page never empties a version with words
            rev.content = held
            return rev
    if rev is None:                       # no version yet: one for these words
        rev = chapter.add_revision(notes=BEFORE, content=words, html_content=html,
                                   project_dir=project_dir)
    elif project_dir:
        chapter.html_content = html
        chapter.save_active_revision_to_file(project_dir)
    else:                                 # its file, if it is to have one, is written at the save
        rev.content, rev.html_content, rev.word_count = words, html, len(words.split())
    if project_dir:
        on_disk = (Path(project_dir) / rev.file_path).read_text(encoding="utf-8")
        if _lines(on_disk) != _lines(words):
            raise OSError(f"{rev.file_path} does not hold the words of the page")
    return rev


def _lines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def still_blank(chapter: Any) -> bool:
    """The version in use began blank, and nothing has been saved in it."""
    rev = _in_use(chapter)
    return rev is not None and rev.label == LABEL and not rev.content


def words_before(chapter: Any, project_dir: Optional[Path] = None) -> str:
    """The words of the version a blank one was made after; "" when the
    version in use did not begin blank."""
    rev = _in_use(chapter)
    if rev is None or rev.label != LABEL or rev.parent_revision_number is None:
        return ""
    n = rev.parent_revision_number
    if project_dir:
        return chapter.load_revision_content(Path(project_dir), n) or ""
    return next((r.content for r in chapter.revisions if r.revision_number == n), "")
