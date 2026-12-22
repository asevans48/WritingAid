"""Saving never fails because one screen's editor was already closed (2 Dec).

The writer: "after editing a character and removing another, seeing:
Failed to save project: wrapped C/C++ object of type QLineEdit has been
deleted".

Saving gathers each screen's data into the project. Before, they were
gathered in one go: one screen whose editor Qt had already deleted
stopped the whole save, and every screen after it in the list (the plot,
the manuscript, the Prose Profile) was not gathered either.

:func:`collect` gathers each screen on its own. A screen that cannot be
read because one of its boxes is gone keeps what the project already
holds for it (the last state that screen wrote; nothing is cleared), the
others are gathered as before, and the save goes on. Which screen and
which line are said in the status bar and the console, so the cause can
be found (:data:`LAST`).

A screen that does not hold the open project (it could not be filled, or the
project is still opening) is not read at all (SP.12, ``project_screens``): the
project keeps its own data (:data:`UNFILLED`).
"""

from __future__ import annotations

import traceback
from typing import Any, Callable, List, Tuple

LAST: List[str] = []          # the screens passed over in the last save
UNFILLED: List[str] = []      # those that did not hold the open project (SP.12)


def _deleted(e: BaseException) -> bool:
    return isinstance(e, RuntimeError) and "has been deleted" in str(e)


def _where(e: BaseException) -> str:
    """"characters_widget.py:870" for the line that raised."""
    frames = traceback.extract_tb(e.__traceback__)
    for f in reversed(frames):
        if "/src/" in f.filename.replace("\\", "/"):
            return f"{f.filename.replace(chr(92), '/').rsplit('/', 1)[-1]}:{f.lineno}"
    return frames[-1].name if frames else "?"


def _manuscript(mw: Any) -> None:
    """get_manuscript() also flushes the open chapter into its model. Only
    adopt the returned object if it is the active manuscript or a brand-new
    one, never another novella's."""
    p = mw.current_project
    editor_ms = mw.manuscript_editor.get_manuscript()
    if editor_ms is not None and editor_ms is not p.manuscript:
        known = [ms for _, ms in p.iter_manuscripts()]
        if any(editor_ms is ms for ms in known):
            print("[subprojects] Editor holds a different manuscript than "
                  "the active one; not adopting it.")
        else:
            p.manuscript = editor_ms


def _plot(mw: Any) -> None:
    from src.ui import subproject_plot_ui
    subproject_plot_ui.collect(mw)


def _world(mw: Any) -> None:
    """J.14 (question J.13 (d)): the World screen does not show the older
    text sections, the custom sections or a star outside a system; what the
    project holds of them is kept, never emptied by a gather."""
    from src.data import project_add_world
    p = mw.current_project
    p.worldbuilding = project_add_world.keep_unshown(mw.worldbuilding_widget.get_data(),
                                                     p.worldbuilding)


def parts(mw: Any) -> List[Tuple[str, Callable[[], None]]]:
    p = mw.current_project
    return [
        ("World", lambda: _world(mw)),
        ("Characters", lambda: setattr(p, "characters", mw.characters_widget.get_data())),
        ("Plot", lambda: _plot(mw)),             # J.6: only into the plot it shows
        ("the manuscript", lambda: _manuscript(mw)),
        ("Visuals", lambda: setattr(p, "generated_images", mw.image_generator.get_data())),
        ("Publishing", lambda: setattr(p, "agent_contacts", mw.agent_manager.get_data())),
        ("Prose Profile", lambda: setattr(p, "prose_profile", mw.prose_profile_widget.get_data())),
    ]


def collect(mw: Any) -> List[str]:
    """Each screen's data into the project; returns the screens passed over
    (their last state kept). Any other error stops the save as before."""
    LAST.clear()
    UNFILLED.clear()
    if not getattr(mw, "current_project", None):
        return []
    from src.ui import project_screens
    for name, gather in parts(mw):
        if not project_screens.filled(mw, name):
            UNFILLED.append(name)
            continue
        try:
            gather()
        except RuntimeError as e:
            if not _deleted(e):
                raise
            where = _where(e)
            LAST.append(f"{name} ({where})")
            print(f"[save] {name}: a box was already closed ({e}) at {where}; "
                  f"its last state is kept")
    return list(LAST) + list(UNFILLED)


def say(mw: Any) -> None:
    """After the save: which screens kept their last state, if any."""
    if not LAST and not UNFILLED:
        return
    kept = []
    if LAST:
        kept.append("Kept the last state of " + ", ".join(LAST)
                    + ": a box there had already closed.")
    if UNFILLED:
        kept.append(", ".join(UNFILLED) + " could not be shown: the project keeps what it had.")
    try:
        mw.statusBar().showMessage("Saved. " + " ".join(kept), 10000)
    except Exception:
        pass
