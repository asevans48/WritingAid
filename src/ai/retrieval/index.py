"""One index for the open project (piece X.4, finding S8).

Before X.4 six screens built a whole new index each time they were
opened or clicked (World word, Strengthen, Analyze and enrich, passage
critique, Rephrase, the editor's two search windows), each a full
``rebuild_index`` of the project. Here there is one per project:

* :func:`for_project`: the project's index, built the first time and
  kept while the project is open; brought up to date first when it was
  marked changed;
* :func:`touch`: mark it changed (the main window calls it wherever it
  marks its own index stale); the next use refreshes it;
* :func:`adopt`: the main window's own index becomes the project's, so
  the chat and the screens share one;
* while the main window's is still being built (``later``, SP.6),
  :func:`for_project` finishes it and :func:`touch` is remembered;
* :func:`forget`: drop it (a project closed or replaced);
* :func:`lock`: held while a search runs, so a refresh on another
  thread never changes the index under it.

A refresh indexes without clearing (``EnhancedRAGSystem.refresh_index``:
unchanged items are skipped, items no longer in the project removed).
Timed on X.2's invented project (489 items, 12 Dec, three runs, each
with the first search after it): a full rebuild 0.22 to 0.28 s; a
refresh with one chapter changed 0.22 s; a refresh with nothing changed
0.004 s (the knowledge graph's co-occurrence scoring, most of a
rebuild's time, is skipped when no item changed). The refresh is kept.
Safe to call from a worker thread.

No Qt here.
"""

from __future__ import annotations

import threading
from typing import Any, Dict, List, Optional

from src.ai.retrieval import later

#: Projects kept at most; the oldest is let go past this.
KEEP = 4


class _Entry:
    __slots__ = ("project", "rag", "changed", "lock")

    def __init__(self, project: Any, rag: Any):
        self.project = project
        self.rag = rag
        self.changed = False
        self.lock = threading.RLock()


_entries: Dict[int, _Entry] = {}
_order: List[int] = []
_guard = threading.RLock()


def _new(project: Any) -> Any:
    from src.ai.enhanced_rag import EnhancedRAGSystem
    rag = EnhancedRAGSystem(project=project)
    rag.rebuild_index()
    return rag


def _entry(project: Any) -> Optional[_Entry]:
    e = _entries.get(id(project))
    return e if e is not None and e.project is project else None


def _keep(key: int, entry: _Entry) -> None:
    _entries[key] = entry
    if key in _order:
        _order.remove(key)
    _order.append(key)
    while len(_order) > KEEP:
        _entries.pop(_order.pop(0), None)


def for_project(project: Any) -> Any:
    """The project's one index (an ``EnhancedRAGSystem``), up to date."""
    if project is None:
        return None
    later.ready(project)                             # SP.6: never one half built
    with _guard:
        e = _entry(project)
        if e is None:
            e = _Entry(project, None)
            _keep(id(project), e)
    with e.lock:
        if e.rag is None:
            e.rag = _new(project)
            e.changed = False
        elif e.changed:
            e.changed = False
            try:
                e.rag.project = project
                e.rag.refresh_index()
            except Exception as err:
                print(f"[retrieval] refresh failed, rebuilding: {err}")
                e.rag.rebuild_index()
        return e.rag


class Unscoped:
    """The project's index as a screen of its own had it: every search
    reads every manuscript (the main window's filter to the manuscript in
    focus is its own, for its chat), and runs under the index's lock.
    Anything else is the index's own."""

    _SEARCHES = ("search", "search_with_neighbors", "find_similar", "get_context_for_ai")

    def __init__(self, project: Any, rag: Any):
        self._project = project
        self._rag = rag

    def __getattr__(self, name: str) -> Any:
        target = getattr(self._rag, name)
        if name not in self._SEARCHES:
            return target

        def call(*a: Any, **k: Any) -> Any:
            with lock(self._project), self._rag.scoped_to(None):
                return target(*a, **k)
        return call


def for_screen(project: Any) -> Any:
    """The project's one index for a screen that built its own before
    X.4 (no manuscript filter), or None."""
    rag = for_project(project)
    return Unscoped(project, rag) if rag is not None else None


def adopt(project: Any, rag: Any) -> None:
    """``rag`` (the main window's index, just built) becomes the
    project's. Any other project that held it is let go."""
    if project is None or rag is None:
        return
    with _guard:
        for key in [k for k, e in _entries.items() if e.rag is rag and e.project is not project]:
            _entries.pop(key, None)
            if key in _order:
                _order.remove(key)
        e = _entry(project)
        if e is None:
            e = _Entry(project, rag)
            _keep(id(project), e)
        else:
            e.rag = rag
        e.changed = False
    from src.ai.retrieval import meaning          # X.7: embedded in the background, when chosen
    if meaning.on():
        meaning.start(rag, project)


def touch(project: Any) -> None:
    """Mark the project's index changed: the next use refreshes it."""
    later.touched(project)                           # SP.6: while it is being built
    with _guard:
        e = _entry(project)
        if e is not None:
            e.changed = True


def forget(project: Any) -> None:
    with _guard:
        key = id(project)
        if _entry(project) is not None:
            _entries.pop(key, None)
            if key in _order:
                _order.remove(key)


def refresh(project: Any, rag: Any) -> None:
    """``rag`` brought up to date (``refresh_index``) under the project's
    lock, so a screen's search on another thread never reads it half
    done (the main window's lazy refresh)."""
    with lock(project):
        rag.refresh_index()
    from src.ai.retrieval import kept_index         # SP.16: what changed, kept in a quiet turn
    kept_index.keep(project, rag)
    with _guard:
        e = _entry(project)
        if e is not None and e.rag is rag:
            e.changed = False


def lock(project: Any) -> Any:
    """The lock a search holds on the project's index (a no-op lock when
    the project has none)."""
    with _guard:
        e = _entry(project)
    return e.lock if e is not None else threading.RLock()


def held() -> int:
    """How many projects' indexes are kept (for the tests)."""
    with _guard:
        return len(_entries)
