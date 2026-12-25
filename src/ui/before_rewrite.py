"""The words of the page kept before Chat writes over them (LF.8d).

"Write the whole chapter" and "Replace chapter" save what is there as a
version, "Pre-rewrite draft", and then clear the page. :func:`keep` takes the
words from the page, where they may be newer than the last save, and says
whether they are safe; when they are not, nothing is changed and the caller
does not go on.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from src.models.own_files import NOT_KEPT, NotKept, files_dir, undoing

NOT_STARTED = f"The rewrite was not started. {NOT_KEPT}"
PUT_AFTER = ("What you typed meanwhile could not be saved as a version, so it is still on the "
             "page, and the new words go after it.")
SAVED = "Saved what was there: a version, “Pre-rewrite draft”"


def take_page(mw: Any, page: Any, chapter: Any) -> None:
    """The page's words into its chapter; :class:`NotKept` when they are not
    there afterwards, or the page is not one of the open project's."""
    from src.ui import project_screens
    if not project_screens.filled(mw, project_screens.WRITE):
        raise NotKept("the page does not hold the open project")
    try:
        words = page.editor.toPlainText()
        if (chapter.content or "") != words:
            page.save_to_model()
    except Exception as e:                                  # noqa: BLE001
        raise NotKept(e) from e
    if (chapter.content or "") != words:
        raise NotKept("the page's words did not reach the chapter")


def _current(mw: Any) -> Any:
    return getattr(getattr(mw, "manuscript_editor", None), "current_chapter_editor", None)


def keep(mw: Any, chapter: Any) -> bool:
    """What is there as "Pre-rewrite draft", then a version for the new words
    (a copy: the page has its words until the first new ones come). False when
    it could not be done, and the versions are as they were."""
    back = undoing(chapter)
    try:
        page, html = _current(mw), None
        if page is not None and getattr(page, "chapter", None) is chapter:
            take_page(mw, page, chapter)
            from src.ui.blank_version import html_for
            html = html_for(chapter.content, page.editor.toHtml())
        project = mw.current_project
        path = getattr(project, "project_path", "") or ""
        folder: Optional[Path] = files_dir(chapter, Path(path).parent if path else None, project)
        back = undoing(chapter)
        if folder and not chapter.folder_path:
            chapter.ensure_folder(folder)                   # never saved: its files now
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        chapter.add_revision(notes=f"Pre-rewrite draft ({stamp}) — autosaved before AI rewrite",
                             html_content=html, project_dir=folder)
        chapter.add_revision(notes=f"AI rewrite ({stamp})", html_content=html, project_dir=folder)
    except Exception as e:                                  # noqa: BLE001 - a full disk, a drive away
        back()
        print(f"[before rewrite] {e}")
        return False
    mw.statusBar().showMessage(SAVED, 4000)
    return True


def kept_since(mw: Any, state: dict) -> bool:
    """As the first new words come: what was typed while the model was
    planning is kept as well. False (and said) when it cannot be."""
    page = state["chapter_editor"]
    if page is not _current(mw):                            # the writer went on to another
        return True
    words = page.editor.toPlainText()
    if not words.strip() or words == state["existing_for_planner"]:
        return True
    if keep(mw, page.chapter):
        return True
    mw.chat_widget.add_message("Assistant", PUT_AFTER)
    return False
