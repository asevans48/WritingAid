"""The writer is told when a chapter opens without the words of its version in
use (LF.23b; what is known, and what is kept from being saved, is in
``src/models/missing_version.py``).

:func:`tell` is asked each time Write opens a chapter. It shows a message box,
the way Write says that a chapter's folder could not be moved or that a voice
failed; nothing waits for it. :func:`refused` is asked by Earlier versions
before it goes back to a version.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QMessageBox

from src.models import missing_version
from src.models.project_kind import say
from src.ui.soon import soon

TITLE = "This Chapter's Version File"
GONE = "The file of Version #{number}, the version of “{title}” in use, is missing."
UNREADABLE = "The file of Version #{number}, the version of “{title}” in use, is there but cannot be read."
SHOWN = " The page shows the words of Version #{shown} instead."
SHOWN_FILE = " The page shows the words of the file {source} instead."
EMPTY = " No other version has words, so the page is empty."
WHERE = "It should be here, in the project's folder:\n{place}"
BACK = ("To get its own words back, put {file} there, then open another chapter and come back "
        "to this one, or open the project again.")
OR = "Or choose a version in “Earlier versions…”, or just go on typing: "
AS_ITSELF = "what you type is then saved as Version #{number}."
AS_NEW = "what you type is then saved as a new version, and that file is left as it is."
UNTIL = "Until you do, nothing is saved for this version."

NOT_BACK = ("The file of Version #{number} {how}, so there are no words to go back to. "
            "Nothing was changed.\n\nIt should be here, in the project's folder:\n{place}")


def words(project: Any, chapter: Any) -> Optional[tuple]:
    """What is said, and the more under it; None when there is nothing to say."""
    it = missing_version.of(chapter)
    if it is None or not missing_version.untouched(chapter):
        return None
    shown = EMPTY if not it.words else SHOWN if missing_version.shown_revision(chapter) else SHOWN_FILE
    more = [WHERE,
            BACK.replace("{file}", "a good copy of the file" if it.unreadable else "the file"),
            OR + (AS_NEW if it.unreadable else AS_ITSELF) + " " + UNTIL]
    # The kind's words first: a title and a path are said as they are.
    return tuple(say(project, text).format(
        number=it.number, title=chapter.title, shown=it.shown, source=it.source,
        place=f"{chapter.folder_path}/revision_{it.number:03d}.md")
        for text in ((UNREADABLE if it.unreadable else GONE) + shown, "\n\n".join(more)))


def tell(me: Any) -> None:
    """The call line in Write, once a chapter is on the page."""
    page = getattr(me, "current_chapter_editor", None)
    if page is None or words(me.project, page.chapter) is None:
        return

    def show() -> None:                            # the page first; not if it has gone by then
        said = words(me.project, page.chapter)
        if said is None or QApplication.instance() is None:
            return
        box = QMessageBox(page)
        box.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle(say(me.project, TITLE))
        box.setText(said[0])
        box.setInformativeText(said[1])
        box.setStandardButtons(QMessageBox.StandardButton.Ok)
        box.open()                                 # nothing waits for it
    soon(show, page)


def refused(parent: Any, chapter: Any, number: int, project_dir: Optional[Path]) -> bool:
    """Whether that version cannot be gone back to; the writer is told."""
    if not missing_version.lost(chapter, number, project_dir):
        return False
    rev = next(r for r in chapter.revisions if r.revision_number == number)
    there = (Path(project_dir) / rev.file_path).exists()
    QMessageBox.information(parent, "Version not there", NOT_BACK.format(
        number=number, place=rev.file_path, how="cannot be read" if there else "is missing"))
    return True
