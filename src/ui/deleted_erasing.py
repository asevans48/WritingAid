"""When what was deleted 14 days ago is erased (LF.26). What goes, and how, is
``src/models/deleted_erased.py``'s.

:func:`start` is called when the writer opens a project (at the app's start, or
File ▸ Open), not when a checkpoint is put back: what that brings back is not
erased at once. The work waits a few seconds, so that the opening is over, then
runs on a thread of its own (``background.run_background``). Before each thing it
looks whether the same project is still the open one, in the same place.

:func:`stop` ends it: another opening, the window closing, and before File ▸ Put
Back Deleted… or the checkpoints open, so that nothing goes while it is being put
back or copied. It waits for the one thing in hand. What was not done is done the
next time the project is opened. Nothing is said on screen: the questions, and the
window's rows, said it before.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from src.models import deleted_erased
from src.ui import background
from src.ui.soon import soon

AFTER_MS = 5000                                          # the opening first


class _Erasing:
    """One opening's."""

    def __init__(self, mw: Any) -> None:
        self.mw, self.project = mw, mw.current_project
        self.path = getattr(self.project, "project_path", None)
        self.stopped, self.task = False, None

    def may(self) -> bool:
        """The project is still the open one. Asked from the thread too: it only looks."""
        return (not self.stopped and bool(self.path) and self.mw.current_project is self.project
                and self.project.project_path == self.path)

    def go(self) -> None:
        if not self.may() or not deleted_erased.anything(Path(self.path).parent):
            return
        project = deleted_erased.seen(self.project)
        self.task = background.run_background(
            lambda: deleted_erased.run(project, datetime.now(), self.may), self.done, owner=self.mw, label="erasing")

    def done(self, gone: Any, error: str) -> None:
        if gone or error:
            print(f"[deleted] erased after {deleted_erased.KEEP_DAYS} days: {', '.join(gone or []) or error}")


def start(mw: Any) -> None:
    """The open project was just opened."""
    stop(mw)
    work = mw._erasing = _Erasing(mw)
    soon(background.safe(work.go, "erasing"), mw, ms=AFTER_MS)


def stop(mw: Any) -> None:
    """Nothing more is erased until a project is opened again."""
    work = getattr(mw, "_erasing", None)
    if work is None:
        return
    work.stopped = True
    if work.task is not None:
        work.task.wait()
