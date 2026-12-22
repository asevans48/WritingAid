"""One check for one visit to Revise (SP.10, 5; the writer, 20 December:
"revise can run its check once per visit").

Two askings arrived each time Revise was shown: one as it appears
(``ScorecardWidget.showEvent``), one as the window tells it which project is
open (``set_project``). Each started a check of the book on a thread of its
own; the first was told to stop, and both went on for a while, taking turns
with the window.

Now each asking only says that a check is wanted (:func:`ask`), and one check
is made when the window has done all it was doing (:func:`_run`, the next turn
of its loop). So it is made **last**: the project, the manuscript and the words
are read as it starts, with every letter typed and every change made until
then in them.

**A check already running** is stopped and begun again, as before, because
something may have changed since it read it. Nothing it did is lost: the
chapters it has finished are stored, and the new check waits until that is
done (:func:`after`), so it finds them there and does not do them twice.
"""

from __future__ import annotations

from typing import Any

from src.ui.soon import soon

WAIT_MS = 20_000          # a check that does not end: go on beside it, as it always was


def ask(sc: Any) -> None:
    """The scorecard wants a check for this visit."""
    if not sc._visit_asked:
        sc._visit_asked = True
        soon(lambda: _run(sc), sc)


def _run(sc: Any) -> None:
    if not sc._visit_asked:                        # a check was begun by hand meanwhile
        return
    try:
        sc.refresh()                               # reads the project and the words now
    except Exception as e:                         # an exception escaping a slot aborts PyQt6
        sc._visit_asked = False
        print(f"[scorecard] {e}")


def after(stopped: Any) -> None:
    """On the new check's own thread: wait for the one that was stopped to
    store the chapters it has finished. (It ends with the chapter in hand.)"""
    if stopped is None:
        return
    try:
        stopped.wait(WAIT_MS)
    except (AttributeError, RuntimeError, TypeError):      # a stand-in, or already deleted
        pass
