"""The search's index built after the project is on screen (SP.6).

Opening a project waited for the search's index, most of which is every
passage searched for every name. Nothing on screen needs the index; the first
thing that does is a search, a chat or a draft. So the project opens, and the
index is built straight after, a few thousandths of a second at a time
(``src/ui/index_turns.py`` gives it its turns).

**Nothing is answered from an index that is not finished.** Until it is, only
a :class:`Build` holds it. Whoever asks first finishes it, on their own
thread, and goes on:

* the main window's ``_rag_system`` is a :class:`Door`: reading it finishes
  the build, so no reader of it can forget;
* ``retrieval.index.for_project`` calls :func:`ready` first;
* two who ask at once get one build: the second waits for the first.

**It lands only where it belongs:** when it is done it becomes the window's
index and the project's (``index.adopt``), if that window still has that
project open and has not begun another build. Opening another subproject
starts the build again from its beginning, because the plot that is indexed
is the open one's. A change made meanwhile is kept as a change
(``index.touch``), so the next use brings the index up to date, as ever.

It is the index ``rebuild_index`` gives: the same steps in the same order
(``EnhancedRAGSystem.rebuild_steps``), and then the tables the first search
would have made (:func:`_tables`), so that it does not wait for them. Plain Python objects only. No Qt here.
"""

from __future__ import annotations

import threading
import time
import weakref
from typing import Any, Callable, Iterator, List, Optional

_guard = threading.RLock()
_waiting: "weakref.WeakSet[Build]" = weakref.WeakSet()   # a window that is gone takes its build along

BUILD = "_index_build"              # where a window keeps the one it waits for,
HAS = "_index_it_has"               # the one it has,
CLIENT = "_index_client"            # and the LLM client its indexes are made with


def _tables(rag: Any) -> Iterator[None]:
    """What the first search would make for itself: every word's weight, and
    the scoring's tables (SP.10, 6). Only while the stemmer is light: loading
    the whole library for it would hold the window up here. Whatever fails is
    left to the first search, as it always was."""
    try:
        yield from rag.search_engine.tfidf_index.idf_steps()
        from src.ai.retrieval import stemmer
        light = stemmer.alone() is not None
        yield
        if light:
            from src.ai.retrieval import rank
            yield
            yield from rank.ahead(rag)
    except Exception as e:
        print(f"[retrieval] the search's tables wait for the first search: {e}")


class Build:
    """One index being built, for ``project``, in steps."""

    def __init__(self, project: Any, rag: Any, landed: Callable[["Build"], None]) -> None:
        self.project, self.rag, self.landed = project, rag, landed
        self.changed = False            # the project was changed since it began
        self.scope_asked = False        # the window's filter was to be set meanwhile
        self.over = False               # landed, dropped or failed
        self.failed = False
        self.lock = threading.RLock()
        self._begin()
        with _guard:
            _waiting.add(self)

    def _begin(self) -> None:
        self._of = getattr(self.project, "active_subproject_id", None)
        self._steps = self._all_steps()

    def _all_steps(self) -> Iterator[None]:
        from src.ai.retrieval import kept_index      # SP.16: each passage's counts, if kept
        yield from kept_index.load_steps(self.rag, self.project)
        yield from self.rag.rebuild_steps()
        from src.ai.retrieval import meaning  # noqa: F401  (index.adopt's; loading it is a step of its own)
        yield
        yield from _tables(self.rag)

    def _step(self) -> None:
        if getattr(self.project, "active_subproject_id", None) != self._of:
            self._begin()
        try:
            next(self._steps)
        except StopIteration:
            self._end()
        except Exception as e:
            print(f"Failed to initialize RAG system: {e}")
            self.failed = True
            self._end()

    def _end(self) -> None:
        self.over = True
        try:
            self.landed(self)
        except Exception as e:
            print(f"Failed to initialize RAG system: {e}")
        with _guard:
            _waiting.discard(self)

    def turn(self, seconds: float) -> None:
        """As many steps as fit in ``seconds``, one at least; none while
        someone else is finishing it."""
        if self.over or not self.lock.acquire(blocking=False):
            return
        try:
            until = time.perf_counter() + seconds
            while not self.over:
                self._step()
                if time.perf_counter() >= until:
                    break
        finally:
            self.lock.release()

    def finish(self) -> None:
        """All that is left, now; or wait for whoever is doing it."""
        with self.lock:
            while not self.over:
                self._step()

    def drop(self) -> None:
        """Its project was closed. Whoever is in the middle of it stops."""
        self.over = True
        with _guard:
            _waiting.discard(self)


# ── Whoever needs the index ────────────────────────────────────────────

def _of(project: Any) -> List[Build]:
    if not _waiting:                                 # nearly always
        return []
    with _guard:
        return [b for b in list(_waiting) if b.project is project]


def ready(project: Any) -> None:
    """The index of ``project`` is finished, if one was being built."""
    for build in _of(project):
        build.finish()


def touched(project: Any) -> None:
    """``index.touch`` while it is being built."""
    for build in _of(project):
        build.changed = True


class Door:
    """The main window's ``_rag_system``: the finished index, or None."""

    def __get__(self, window: Any, owner: Any = None) -> Any:
        if window is None:
            return self
        kept = window.__dict__
        while (build := kept.get(BUILD)) is not None:
            build.finish()
            with _guard:
                if kept.get(BUILD) is build:         # it was dropped meanwhile
                    kept[BUILD] = None
        return kept.get(HAS)

    def __set__(self, window: Any, rag: Any) -> None:
        with _guard:
            build, window.__dict__[BUILD] = window.__dict__.get(BUILD), None
            window.__dict__[HAS] = rag
        if build is not None:
            build.drop()


# ── A window ───────────────────────────────────────────────────────────

def waiting(window: Any) -> Optional[Build]:
    """The build ``window`` waits for, if it does. Finishes nothing."""
    return getattr(window, "__dict__", {}).get(BUILD)


def client(window: Any) -> Any:
    """The LLM client the window's first index was made with: every
    project opened in it uses the same."""
    return getattr(window, "__dict__", {}).get(CLIENT)


def scope_later(window: Any) -> bool:
    """The window's filter (which manuscripts are searched) is to be set: True
    when its index is still being built, and then it is set when that lands."""
    build = waiting(window)
    if build is None:
        return False
    build.scope_asked = True
    return True


def _land(window: Any, build: Build) -> None:
    """The finished index becomes the window's and the project's."""
    from src.ai.retrieval import index
    if window is None:
        return
    kept = window.__dict__
    with _guard:
        if kept.get(BUILD) is not build:             # another project's was begun
            return
        if build.failed or getattr(window, "current_project", None) is not build.project:
            window._rag_initialized = False
            kept[BUILD] = None
            return
        index.adopt(build.project, build.rag)
        if build.changed:
            index.touch(build.project)
        kept[HAS], kept[BUILD] = build.rag, None
    if build.scope_asked:
        window._apply_rag_scope()


def let_go(window: Any) -> None:
    """Another project is being opened: the last one's index is not read for
    it, and is not finished if it was still being built."""
    window._rag_system = None                        # through the door


def start(window: Any, project: Any, rag: Any) -> Build:
    """Begin ``rag``, the index of ``project``, for ``window``."""
    of = weakref.ref(window)
    let_go(window)
    window.__dict__[CLIENT] = rag.llm_client
    build = Build(project, rag, lambda b: _land(of(), b))
    with _guard:
        window.__dict__[BUILD] = build
    return build
