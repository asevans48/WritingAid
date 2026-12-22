"""SP.6: a project opens before the search's index is built, and nothing is
ever answered from one that is not finished.

The code before built it while the project was opened: ``as_before`` puts that
back, and what is asked straight after opening is held to it. The work is
counted; nothing here asserts a time."""

from __future__ import annotations

import math
import os
import re
import shutil
import sys
import threading
import time
import types
from pathlib import Path
from typing import Any, Dict, List

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
for folder in (ROOT / "scripts", ROOT / "tests"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

import j10_prompts  # noqa: E402
from src.ai.enhanced_rag import EnhancedRAGSystem  # noqa: E402
from src.ai.knowledge_graph import KnowledgeGraph  # noqa: E402
from src.ai.retrieval import index, later, sites  # noqa: E402
from src.models.project import WriterProject  # noqa: E402
from src.ui import index_turns  # noqa: E402
from test_read_cache import main_window  # noqa: E402,F401  (a window on a scratch home)

ASKED = "What does the keeper know about the storm on the pier?"


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    """Each turn one step, so that a build is really met half done; an error in
    a turn fails the test; and whatever is searched must be finished."""
    monkeypatch.setattr(index_turns, "SLICE_S", 0.0)
    said: List[str] = []
    monkeypatch.setattr(index_turns, "print", lambda *a: said.append(str(a)), raising=False)
    unfinished: List[str] = []
    for name in ("search", "search_with_neighbors", "find_similar", "get_context_for_ai"):
        real = getattr(EnhancedRAGSystem, name)

        def looked(self, *a, _real=real, _name=name, **k):
            if not self._indexed:
                unfinished.append(_name)
            return _real(self, *a, **k)
        monkeypatch.setattr(EnhancedRAGSystem, name, looked)
    yield
    assert said == [] and unfinished == []


@pytest.fixture
def builds(monkeypatch) -> List[Any]:
    """Every time an index was begun from nothing."""
    begun: List[Any] = []
    real = EnhancedRAGSystem.rebuild_steps

    def steps(self):
        begun.append(self)
        yield from real(self)
    monkeypatch.setattr(EnhancedRAGSystem, "rebuild_steps", steps)
    return begun


def open_(win: Any, folder: Path, name: str = "hybrid") -> WriterProject:
    """A copy of a saved project opened in ``win``, no event let run since."""
    dest = folder / name
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(j10_prompts.BEFORE / name, dest)
    win.current_project = WriterProject.load_project(str(next(dest.glob("*.writerproj"))))
    win._load_project_into_ui()
    return win.current_project


def as_before(win: Any, rag: Any) -> None:
    """The index built while the project was opened (``_init_rag_system`` before SP.6)."""
    rag.rebuild_index()
    index.adopt(win.current_project, rag)
    win._rag_system = rag


def let_run(app: Any, win: Any, most: int = 20000) -> None:
    for _ in range(most):
        app.processEvents()
        if later.waiting(win) is None:
            return
        time.sleep(0.0005)                           # the first turn waits for the window to be drawn
    raise AssertionError("the index was never finished")


def some_turns(app: Any, win: Any) -> later.Build:
    """Half way: some of it is in, and it is not finished."""
    build, counted = later.waiting(win), []
    real = build.turn
    build.turn = lambda seconds: (counted.append(1), real(seconds))
    while len(counted) < 25:
        app.processEvents()
    assert later.waiting(win) is build and not build.rag._indexed
    assert build.rag.search_engine.tfidf_index.documents
    return build


def contents(rag: Any) -> Dict[str, Any]:
    """Everything in an index. (An item with no id of its own is given a new
    one each time.)"""
    graph = rag.knowledge_graph
    return {
        "documents": [(d.source_type, d.source_name, d.source_id if d.id.endswith(d.source_id)
                       and d.source_id else "", d.content, d.metadata)
                      for d in rag.search_engine.tfidf_index.documents.values()],
        "nodes": list(graph.graph.nodes(data=True)),
        "edges": list(graph.graph.edges(keys=True, data=True)),
        "names": dict(graph._name_index),
        "scopes": dict(rag._chapter_scope_by_id),
    }


# ── Opened first, built after ──────────────────────────────────────────

def test_the_index_is_not_built_while_the_project_opens_and_once_after(
        app, main_window, builds, tmp_path, monkeypatch):
    asked = []
    real = later.Build.finish
    monkeypatch.setattr(later.Build, "finish", lambda self: (asked.append(1), real(self))[1])
    p = open_(main_window, tmp_path)
    assert builds == [] and later.waiting(main_window) is not None
    assert not main_window._rag_dirty and main_window._rag_initialized
    let_run(app, main_window)
    assert len(builds) == 1
    assert asked == []                    # nothing in opening a project needs it at once
    assert main_window._rag_system is builds[0] and builds[0]._indexed
    assert index.for_project(p) is builds[0]          # the screens share it
    for _ in range(20):
        app.processEvents()
    assert len(builds) == 1


def test_every_project_opened_gets_its_own_in_the_same_window(app, main_window, builds, tmp_path):
    first = open_(main_window, tmp_path, "novel_plain")
    let_run(app, main_window)
    one = main_window._rag_system
    second = open_(main_window, tmp_path, "hybrid")
    let_run(app, main_window)
    two = main_window._rag_system
    assert one is not two and one.project is first and two.project is second
    assert two.llm_client is one.llm_client
    assert len(builds) == 2


# ── Asked at once ──────────────────────────────────────────────────────

def _chat(win: Any) -> Any:
    return j10_prompts.prompts(win)


def _search(win: Any) -> Any:
    return [(r.source_type, r.source_name, r.content, r.relevance_score)
            for r in win._rag_system.search(ASKED, top_k=10)]


def _found(win: Any) -> Any:
    return win._get_rag_context(ASKED, expand_neighbors=True, hops=2)


def _draft(win: Any) -> Any:
    ask = sites.beat(win, win.current_project.manuscript.chapters[-1])
    return ask(ASKED, ["character", "subplot", "place", "chapter"])


def _critique(win: Any) -> Any:
    return sites.critique(win)(ASKED, ["character", "chapter"], hops=2)


def _a_screens(win: Any) -> Any:
    return [(r.source_type, r.content) for r in
            index.for_screen(win.current_project).search(ASKED, top_k=10)]


def _connections(win: Any) -> Any:
    p = win.current_project
    out: List[str] = []
    for c in p.characters:
        out.append(win._graph_edges_inline("character", c.id, include_incoming=True))
        win._append_graph_connections(out, "character", c.id, c.name)
    return out


ASKERS = {"the chat": _chat, "the index itself": _search, "the chat's search": _found,
          "a draft": _draft, "a critique": _critique, "a screen": _a_screens,
          "an element's connections": _connections}


@pytest.mark.parametrize("name, who", [
    (name, who) for name in ("hybrid", "novel_novellas") for who in ASKERS
    if (name, who) != ("novel_novellas", "an element's connections")])   # it has no people
def test_asked_at_once_it_gets_what_it_got(app, main_window, tmp_path, monkeypatch, name, who):
    with monkeypatch.context() as m:
        m.setattr(index_turns, "start", as_before)
        open_(main_window, tmp_path, name)
        wanted = ASKERS[who](main_window)
    assert wanted
    open_(main_window, tmp_path, name)
    assert later.waiting(main_window) is not None
    assert ASKERS[who](main_window) == wanted                     # not a step taken before it
    assert later.waiting(main_window) is None
    open_(main_window, tmp_path, name)
    some_turns(app, main_window)
    assert ASKERS[who](main_window) == wanted                     # half done


def test_two_who_ask_at_once_get_one_build(app, main_window, builds, tmp_path, monkeypatch):
    p = open_(main_window, tmp_path)
    some_turns(app, main_window)
    counted = []
    plain = later.Build._step
    half, go = threading.Event(), threading.Event()

    def step(self):
        counted.append(threading.current_thread().name)
        if len(counted) == 5:                        # the first is in the middle of it
            half.set()
            go.wait(10)
        plain(self)
    monkeypatch.setattr(later.Build, "_step", step)
    got: Dict[str, Any] = {}
    first = threading.Thread(target=lambda: got.update(a=index.for_project(p)), name="a")
    second = threading.Thread(target=lambda: got.update(b=main_window._rag_system), name="b")
    first.start()
    assert half.wait(10)
    second.start()
    for _ in range(5):
        app.processEvents()                          # the window goes on meanwhile
    assert got == {} and later.waiting(main_window) is not None
    go.set()
    first.join(20)
    second.join(20)
    assert got["a"] is got["b"] is main_window._rag_system
    assert len(builds) == 1 and set(counted) == {"a"}


# ── The same index ─────────────────────────────────────────────────────

def _score_before(self, documents) -> None:
    """``KnowledgeGraph.score_cooccurrences`` as it was before SP.6."""
    names: Dict[str, List[Any]] = {}
    for node, data in self.graph.nodes(data=True):
        name = (data.get("name") or "").strip()
        if name and len(name) >= self._COOCCUR_MIN_NAME_LEN:
            names.setdefault(name.lower(), []).append(node)
    pattern = re.compile(r"\b(" + "|".join(
        re.escape(n) for n in sorted(names, key=len, reverse=True)) + r")\b", re.IGNORECASE)
    each: Dict[Any, int] = {}
    pairs: Dict[frozenset, int] = {}
    for doc in documents:
        there = {n for m in pattern.finditer(doc.content or "") for n in names[m.group(1).lower()]}
        for n in there:
            each[n] = each.get(n, 0) + 1
        there = list(there)
        for i, a in enumerate(there):
            for b in there[i + 1:]:
                pairs[frozenset((a, b))] = pairs.get(frozenset((a, b)), 0) + 1
    for u, v, _key, data in self.graph.edges(keys=True, data=True):
        co = pairs.get(frozenset((u, v)), 0)
        score = co / math.sqrt(each[u] * each[v]) if co else 0.0
        data.update(cooccur_count=co, cooccur_score=round(score, 3) if co else 0.0,
                    cooccur_tier=self._tier_for(co, score) if co else "")


@pytest.mark.parametrize("name", ["novel_plain", "hybrid", "novel_novellas", "large"])
def test_the_index_built_later_is_the_one_a_rebuild_gives(app, main_window, tmp_path, monkeypatch,
                                                          name):
    if name == "large":                              # 30 people, a full world, no screens
        from tests.retrieval import project

        class Window:
            _rag_system = later.Door()
        win = Window()
        win.current_project = p = project.build(tmp_path / "big").project
        build = later.start(win, p, EnhancedRAGSystem(project=p))
        while not build.over:
            build.turn(0.0)
        index.forget(p)
    else:
        win, p = main_window, open_(main_window, tmp_path, name)
        let_run(app, win)
    got = contents(win._rag_system)
    whole = EnhancedRAGSystem(project=p)
    whole.rebuild_index()
    assert got == contents(whole)
    before = EnhancedRAGSystem(project=p)
    monkeypatch.setattr(KnowledgeGraph, "cooccurrence_steps",
                        lambda self, docs: iter([_score_before(self, docs)]))
    before.rebuild_index()
    assert got == contents(before)
    assert got["documents"]
    if name == "large":
        assert any(d["cooccur_tier"] for _u, _v, _k, d in got["edges"])


# ── It lands only where it belongs ─────────────────────────────────────

def test_another_project_opened_while_it_is_built(app, main_window, builds, tmp_path):
    old = open_(main_window, tmp_path, "novel_plain")
    left = some_turns(app, main_window)
    new = open_(main_window, tmp_path, "hybrid")
    assert left.over
    let_run(app, main_window)
    for _ in range(50):
        app.processEvents()
    assert main_window._rag_system.project is new and main_window._rag_system is not left.rag
    assert index._entry(old) is None and index.for_project(new) is main_window._rag_system
    assert not left.rag._indexed                     # nothing more was done for it
    assert len(builds) == 2


def test_asked_for_the_old_project_while_the_new_one_opens(app, main_window, tmp_path, monkeypatch):
    """Someone's thread is finishing the old project's index when another
    project is opened: it stops, and that asker gets an index of its own."""
    old = open_(main_window, tmp_path, "novel_plain")
    some_turns(app, main_window)
    plain, taken = later.Build._step, []
    half, go = threading.Event(), threading.Event()

    def step(self):
        taken.append(self)
        if len(taken) == 3 and not go.is_set():
            half.set()
            go.wait(10)
        plain(self)
    monkeypatch.setattr(later.Build, "_step", step)
    got: List[Any] = []
    asker = threading.Thread(target=lambda: got.append(index.for_project(old)))
    asker.start()
    assert half.wait(10)
    new = open_(main_window, tmp_path, "hybrid")
    go.set()
    asker.join(20)
    let_run(app, main_window)
    assert got[0].project is old and got[0]._indexed
    assert main_window._rag_system.project is new
    index.forget(old)


def test_another_subproject_opened_while_it_is_built(app, main_window, builds, tmp_path):
    p = open_(main_window, tmp_path, "hybrid")
    build = some_turns(app, main_window)
    main_window.manuscript_editor.switch_subproject(p.subprojects[0].id)
    assert later.waiting(main_window) is build       # the switch did not wait for it
    let_run(app, main_window)
    assert len(builds) == 2                          # begun again: the plot is the open one's
    rag = main_window._rag_system
    assert rag.chapter_scope_filter == {p.subprojects[0].id}      # what the switch asked for
    if main_window._rag_dirty:
        main_window._ensure_rag_fresh()
    whole = EnhancedRAGSystem(project=p)
    whole.rebuild_index()
    assert contents(rag) == contents(whole)


def test_the_window_closed_while_it_is_built(app, main_window, tmp_path, monkeypatch):
    from PyQt6 import sip
    from PyQt6.QtCore import QEvent
    from src.ui import background
    from src.ui.main_window import MainWindow
    win = MainWindow()
    monkeypatch.setattr(win.window_manager, "close_all_secondary_windows", lambda: None)   # other tests'
    p = open_(win, tmp_path)
    build = later.waiting(win)
    until = time.perf_counter() + 0.2
    while time.perf_counter() < until:
        app.processEvents()
    assert not build.rag.search_engine.tfidf_index.documents      # not before it is on screen
    win.show()
    some_turns(app, win)
    running = set(background._RUNNING)
    win.close()
    win.deleteLater()
    app.sendPostedEvents(win, QEvent.Type.DeferredDelete.value)
    assert sip.isdeleted(win)
    for _ in range(50):
        app.processEvents()
    assert not build.rag._indexed                    # no turn was taken without its window
    assert set(background._RUNNING) <= running       # and no worker was ever made
    assert index.for_project(p)._indexed
    index.forget(p)


def test_an_index_that_cannot_be_built_is_not_used(app, main_window, tmp_path, monkeypatch):
    def broken(self):
        yield
        raise RuntimeError("no")
    with monkeypatch.context() as m:
        m.setattr(EnhancedRAGSystem, "rebuild_steps", broken)
        p = open_(main_window, tmp_path)
        let_run(app, main_window)
    assert main_window._rag_system is None and not main_window._rag_initialized
    assert main_window._get_rag_context(ASKED) == ""
    assert index.for_project(p)._indexed
    index.forget(p)


# ── Changed while it is built ──────────────────────────────────────────

@pytest.mark.parametrize("turns", [False, True])
def test_a_chapter_changed_while_it_is_built_is_found(app, main_window, builds, tmp_path, turns):
    p = open_(main_window, tmp_path)
    if turns:
        some_turns(app, main_window)
    assert later.waiting(main_window) is not None
    p.manuscript.chapters[0].content += "\n\nA zebra mussel clung to the ferry's hull."
    main_window._on_content_changed()
    let_run(app, main_window)
    assert index._entry(p).changed and main_window._rag_dirty     # the next use brings it up to date
    assert "zebra mussel" in main_window._get_rag_context("zebra mussel")
    assert any("zebra mussel" in r.content
               for r in index.for_screen(p).search("zebra mussel", top_k=5))
    assert len(builds) == 1                          # up to date by a refresh, as ever


def test_the_page_comes_before_the_index(app, main_window, tmp_path, monkeypatch):
    from src.ui import first_check
    open_(main_window, tmp_path)
    build = later.waiting(main_window)
    taken = []
    real = later.Build.turn
    monkeypatch.setattr(later.Build, "turn", lambda self, s: (taken.append(1), real(self, s))[1])
    with monkeypatch.context() as m:
        m.setattr(first_check, "waits", lambda editor: True)
        index_turns._turn(main_window, build, drawn=True)
        assert taken == []
    index_turns._turn(main_window, build)            # nor before the window is drawn
    assert taken == []
    index_turns._turn(main_window, build, drawn=True)
    assert taken == [1]

    class Check:
        active, _later = False, []
    editor = types.SimpleNamespace(first_check=Check())
    assert not first_check.waits(editor) and not first_check.waits(None)
    editor.first_check.active = True
    assert first_check.waits(editor)
    let_run(app, main_window)


# ── Nobody goes round it ───────────────────────────────────────────────

def test_every_reader_goes_through_the_door():
    from src.ui.main_window import MainWindow
    assert isinstance(vars(MainWindow)["_rag_system"], later.Door)
    round_it = []
    for path in sorted((ROOT / "src").rglob("*.py")):
        rel = str(path.relative_to(ROOT))
        text = path.read_text(encoding="utf-8")
        if re.search(r"_index_build|_index_it_has|\.rebuild_steps\(", text):
            round_it.append(rel)
    assert round_it == ["src/ai/enhanced_rag.py", "src/ai/retrieval/later.py"]
    assert "PyQt6" not in (ROOT / "src/ai/retrieval/later.py").read_text(encoding="utf-8")
