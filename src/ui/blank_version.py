"""New blank version on screen (LF.8c): one way through for the chapter's
right-click and the Earlier versions window.

:func:`new` takes the words from the page (what was typed and not saved
included), has them kept in the version in use (``src/models/blank_version``),
and only then empties the page.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from PyQt6.QtGui import QTextDocument
from PyQt6.QtWidgets import QMessageBox

from src.models.own_files import files_dir

TITLE = "New blank version"
KEPT = "The page starts empty. What is there now is kept: “Earlier versions…” brings it back."
NOT_MADE = ("The blank version was not made, because what is there now could not be saved "
            "first. Nothing was changed.")


def html_for(words: str, html: str) -> str:
    """``html`` when it says exactly ``words``, else "": a version's formatted
    copy can be older than its words, and would be shown instead of them."""
    if not html:
        return ""
    doc = QTextDocument()
    doc.setHtml(html)
    return html if doc.toPlainText() == words else ""


def page_of(near: Any, chapter: Any) -> Optional[Any]:
    """The open page that shows ``chapter``, looked for from ``near`` up."""
    while near is not None:
        for me in (near, getattr(near, "manuscript_editor", None)):
            ce = getattr(me, "current_chapter_editor", None)
            if ce is not None and getattr(getattr(ce, "chapter", None), "id", None) == chapter.id:
                return ce
        near = near.parent() if callable(getattr(near, "parent", None)) else None
    return None


def new(parent: Any, chapter: Any, project_dir: Optional[Path], notes: str,
        page: Optional[Any] = None) -> Optional[Any]:
    """The blank version, or None when it could not be made (the writer is
    told, and nothing was changed)."""
    try:
        html = ""
        if page is not None:
            before = chapter.content
            page.save_to_model()                       # the page's words, its links and its marks
            words = page.editor.toPlainText()
            html = html_for(words, page.editor.toHtml())
            chapter.content = words if words.strip() else before
        project = getattr(page, "project", None) or getattr(parent, "project", None)
        project_dir = files_dir(chapter, project_dir, project)
        if project_dir and not chapter.folder_path:
            chapter.save_content_to_file(project_dir)  # new since the last save: its first files now
        blank = chapter.create_blank_revision(project_dir=project_dir, notes=notes, html=html)
    except Exception as e:                             # noqa: BLE001 - a full disk, a drive away
        print(f"[blank version] {e}")
        QMessageBox.warning(parent, TITLE, NOT_MADE)
        return None
    if page is not None:
        from src.ui import revise_review
        revise_review.attach_editor(page)              # the version before's marks leave the page
        page.editor.setPlainText("")
    return blank
