"""The search's index gets its turns once the project is on screen (SP.6).

``src/ai/retrieval/later.py`` builds it in steps and says who may read it;
here the window's own loop gives it a few thousandths of a second at a time, so
a key, a click or a redraw never waits longer than one. Two things come first:
the window being drawn with the project in it, and a chapter's page, while its
paragraphs are still being checked (``src/ui/first_check.py``).

On a thread it held the window up for longer (measured in SP.6: Python runs
one thread at a time).
"""

from __future__ import annotations

import inspect
from typing import Any

from src.ai.retrieval import later
from src.ui.soon import soon

SLICE_S = 0.008                 # as first_check's: well under a frame
AGAIN_MS = 15                   # how soon to look again while something else comes first


def start(window: Any, rag: Any) -> None:
    """``rag``, the open project's index, is built from now on."""
    project = window.current_project
    if not isinstance(inspect.getattr_static(type(window), "_rag_system", None), later.Door):
        rag.rebuild_index()                          # a stand-in for the window: no loop of its own
        from src.ai.retrieval import index
        index.adopt(project, rag)
        window._rag_system = rag
        return
    build = later.start(window, project, rag)
    soon(lambda: _turn(window, build), window)


def _page_first(window: Any) -> bool:
    from src.ui import first_check
    opened = getattr(getattr(window, "manuscript_editor", None), "current_chapter_editor", None)
    return first_check.waits(getattr(opened, "editor", None))


def _turn(window: Any, build: later.Build, drawn: bool = False) -> None:
    """``drawn``: the window was on screen a turn ago, so it is drawn by now."""
    try:
        first = not drawn or _page_first(window)
        if not first:
            build.turn(SLICE_S)
        wait = AGAIN_MS if first else 0
        drawn = drawn or window.isVisible()
    except Exception as e:                           # an exception escaping a slot aborts PyQt6
        print(f"[index] {e}")
        wait = AGAIN_MS
    if not build.over:
        soon(lambda: _turn(window, build, drawn), window, ms=wait)
    elif not build.failed and getattr(window, "current_project", None) is build.project:
        from src.ai.retrieval import kept_index     # SP.16: what it counted, kept
        kept_index.keep(build.project, build.rag)
