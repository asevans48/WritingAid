"""A video series with nothing written opens on the Studio (E.13, step 6).

The writer, 19 Dec: "for video projects and subprojects, can we open the
studio when clicking on a project if no writing exists?"

* **When** (:func:`wanted`): the kind is Video series and no part of it, nor a
  draft, has any text. A part with a title or a plan alone is nothing written;
  a text that should be there and could not be read is not "nothing".
* **On:** a click on its row that switches to it (:func:`clicked`), a click on
  the project's row while the project's own empty video series is the open one
  (:func:`project_clicked`), and opening a project whose open manuscript is one
  (:func:`loaded`).
* **Write is one click away:** the row of the subproject that is open shows
  Write, as ever. A second click that follows at once is a double click, not
  that choice.
* Leaving for a subproject with writing puts back the screen the Studio took
  the place of, if the Studio is still in front.

It shows a screen and nothing else: nothing is stored, and no Studio is made.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Optional

VIDEO = "video_series"
TIP = "Nothing is written yet, so it opens on the Studio. Click it again for Write."


def _unread(project: Any, chapter: Any) -> bool:
    """Text was stored for it and is not in memory: its file is missing."""
    if getattr(chapter, "word_count", 0):
        return True
    path = getattr(project, "project_path", None)
    if not path:
        return False
    folder = Path(path).parent
    files = [r.file_path for r in getattr(chapter, "revisions", None) or [] if r.file_path]
    files = files or [f for f in [getattr(chapter, "file_path", None)] if f]
    return any(not (folder / f).exists() for f in files)


def nothing_written(project: Any, scope: Optional[str]) -> bool:
    """Whether no part or draft of it has text. Any doubt is no."""
    try:
        manuscript = project.get_manuscript_for(scope)
        chapters = [c for m in (manuscript, *project.drafts_for_scope(scope)) for c in m.chapters]
        return not any((c.content or "").strip() or _unread(project, c) for c in chapters)
    except Exception as e:                         # noqa: BLE001
        print(f"[studio first] {e}")
        return False


def wanted(project: Any, scope: Optional[str]) -> bool:
    from src.models import project_kind as pk
    return project is not None and pk.kind_of(project, scope) == VIDEO \
        and nothing_written(project, scope)


def tip(project: Any, scope: Optional[str]) -> str:
    """The line its row's tooltip gains."""
    return f"\n\n{TIP}" if wanted(project, scope) else ""


# ── The clicks ─────────────────────────────────────────────────────────

def _window(tree: Any) -> Any:
    from src.ui import project_title
    return project_title.main_window_of(tree.me)


def clicked(tree: Any, scope: Optional[str], was_open: bool, empty: bool) -> bool:
    """A subproject's row was clicked and is open now. ``empty`` is
    :func:`wanted` from before the switch, which saves, and so writes an empty
    file where one could not be found. True when there is nothing more to do
    (Write is not to be shown)."""
    mw = _window(tree)
    if mw is None:
        return False
    if was_open:
        return _double(mw)
    if (tree._active() or None) != (scope or None):
        return False                               # the switch did not happen
    if empty:
        return _show(mw)
    _put_back(mw)
    return True


def added(manuscript_editor: Any) -> None:
    """A part was added while the Studio stood in Write's place: Write."""
    from src.ui import project_title, screen_groups
    mw = project_title.main_window_of(manuscript_editor)
    if getattr(mw, "_studio_first", None) is not None:
        screen_groups.show(mw, manuscript_editor)


def project_clicked(tree: Any) -> bool:
    mw = _window(tree)
    if mw is None or tree._active() is not None or not wanted(mw.current_project, None):
        return False
    return _show(mw)


def install(main_window: Any) -> None:
    """The one call line, where the rows are made (``screen_rows``)."""
    if not hasattr(main_window, "project_changed"):
        return                                     # a stand-in window (the harness)
    main_window.project_changed.connect(lambda: loaded(main_window))
    main_window.tab_widget.currentChanged.connect(lambda _i: moved(main_window))


def loaded(mw: Any) -> None:
    """A project was opened (``project_changed``)."""
    mw._studio_first = None
    project = getattr(mw, "current_project", None)
    if project is not None and wanted(project, project.active_subproject_id):
        _show(mw)


# ── The Studio in front ────────────────────────────────────────────────

def _show(mw: Any) -> bool:
    from src.ui import screen_groups
    studio = getattr(mw, "video_studio_widget", None)
    if studio is None:
        return False
    before = screen_groups.current_screen(mw)
    kept = getattr(mw, "_studio_first", None)
    screen_groups.show(mw, studio)
    if before is not studio:
        kept = (before, 0.0)
    mw._studio_first = (kept[0] if kept else None, time.monotonic())
    return True


def _double(mw: Any) -> bool:
    """The second half of the double click that switched to it."""
    from PyQt6.QtWidgets import QApplication
    kept = getattr(mw, "_studio_first", None)
    return bool(kept and time.monotonic() - kept[1] < QApplication.doubleClickInterval() / 1000)


def moved(mw: Any) -> None:
    """Another screen came to the front: there is nothing to put back. (The
    Studio's tab changing its place with the kind is not that; ``_show``
    notes its own move after it.)"""
    page, studio = mw.tab_widget.currentWidget(), getattr(mw, "video_studio_widget", None)
    if page is None or studio is None or not (page is studio or page.isAncestorOf(studio)):
        mw._studio_first = None


def _put_back(mw: Any) -> None:
    from src.ui import screen_groups
    kept, mw._studio_first = getattr(mw, "_studio_first", None), None
    if kept and kept[0] is not None and screen_groups.current_screen(mw) is mw.video_studio_widget:
        screen_groups.show(mw, kept[0])
