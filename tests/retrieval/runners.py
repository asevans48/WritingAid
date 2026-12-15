"""Each task's search, made the way the app makes it today (piece X.2).

A runner takes a case and returns the item ids the task delivered, in the
order they stand in what it delivered: the found context as the task's
prompt would hold it, not the search's own list. So a cut that drops an
item, or a gathering that stops early, shows in the score.

How an item is recognised in delivered text: by its signature, the
first 80 characters of its indexed text (spaces folded). Every way the
app delivers found context today keeps an item's start (a cut keeps the
start, and whole sentences from the start since X.2), so an item
delivered at all is found at the place it stands.

The searches are the app's own code:

* ``chat``: ``MainWindow._build_chat_context`` (borrowed through X.1's
  ``tests/fits/chat_stand``) and ``ChatWorker._build_context_prompt``,
  in General mode with chapter 12 open; the block read is RELEVANT
  PROJECT ELEMENTS;
* ``lookup``: ``project_lookup._handle_search_project`` with the chat's
  own ``_rag_search`` (``_rag_top_chunks_per_type``, 6 items, 2,500
  characters);
* ``rephrase``: ``get_context_for_ai`` with the passage and 200
  characters each side, 1,000 tokens (``rephrase_dialog``);
* ``world_word``: the same with the word, 1,500 tokens
  (``world_word_dialog``);
* ``beat``: the long-form writer's provider (``_rag_top_chunks_per_type``
  over its six kinds, neighbours followed, as ``main_window`` builds it);
* ``strengthen``: ``get_context_for_ai("<type> <name>", 600)``
  (``strengthen_element``);
* ``library``: ``KnowledgeStore.search(question, max_results=5)``.

The screens build their own index (``rag_screen``, no manuscript
filter); the chat and its tools share the window's (``rag_window``,
held to the main manuscript as the window holds it).

Since X.4 every task but the library searches through the one way in
(``src/ai/retrieval``), as its call site now does: the ``_new_*``
runners make the call the site makes (the query built for the task,
``have`` the passage's or beat's own chapter, ``upto`` it, the element's
own card held for Strengthen), on the window's index, which every screen
now shares. The chat runs the window's own code, which now calls
``retrieval.find``; its items are read from the ``Found`` the chat keeps,
as far as they reached its prompt, and a one-word message has its turn
before it in the chat. With ``retrieval.OLD_WAY`` True every runner
searches the way before X.4 (the figures of X.2's row exactly).
"""

from __future__ import annotations

import contextlib
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

SIG_CHARS = 80
CHAT_CHAPTER = 12
BEAT_KINDS = ["character", "subplot", "place", "faction", "culture", "encyclopedia"]


def _fold(text: str) -> str:
    return " ".join((text or "").split())


def item_id(chunk: Any) -> str:
    return f"{chunk.source_type}:{chunk.source_id}"


class Bench:
    """The test project, its two indexes and the library, built once."""

    def __init__(self, folder: Path):
        from src.ai.enhanced_rag import EnhancedRAGSystem
        from tests.retrieval import library, project
        folder = Path(folder)
        self.big = project.build(folder / "project")
        self.store = library.store(folder / "library")
        self.rag_screen = EnhancedRAGSystem(project=self.big.project)
        self.rag_screen.rebuild_index()
        self.rag_window = EnhancedRAGSystem(project=self.big.project)
        self.rag_window.rebuild_index()
        self.big._rag_system = self.rag_window
        docs = self.rag_screen.search_engine.tfidf_index.documents.values()
        self.sigs: List[Tuple[str, str]] = []
        for d in docs:
            sig = _fold(d.content)[:SIG_CHARS]
            if sig:
                self.sigs.append((sig, item_id(d)))
        self.scenes = self._scenes(list(docs))

    def _scenes(self, docs: List[Any]) -> Dict[str, str]:
        from tests.retrieval.project import SCENES
        out = {}
        for cid, text in SCENES.items():
            want = _fold(text)[:60]
            for d in docs:
                if (d.source_type == "chapter_content"
                        and (d.metadata or {}).get("chapter_id") == cid
                        and want in _fold(d.content)):
                    out[f"scene:{cid}"] = item_id(d)
                    break
        return out

    def resolve(self, ids) -> Tuple[str, ...]:
        return tuple(self.scenes.get(i, i) for i in ids)

    def delivered(self, text: str) -> List[str]:
        """The items in ``text``, in the order they stand there."""
        from tests.retrieval.library import ARTICLES, item_id as lib_id
        norm = _fold(text)
        hits = []
        for sig, iid in self.sigs:
            pos = norm.find(sig)
            if pos >= 0:
                hits.append((pos, iid))
        for title, _cat, _text in ARTICLES:
            pos = norm.find(f": {title}]")
            if pos >= 0:
                hits.append((pos, lib_id(title)))
        hits.sort()
        out: List[str] = []
        for _pos, iid in hits:
            if iid not in out:
                out.append(iid)
        return out

    @contextlib.contextmanager
    def library_on(self) -> Iterator[None]:
        from src.knowledge import knowledge_store as ks
        from tests.fits.tasks import patched
        with patched((ks, "_store", self.store)):
            yield

    # ── the tasks ──────────────────────────────────────────────────────

    def run(self, case: Any) -> List[str]:
        """The case run the app's way: through ``retrieval.find`` since
        X.4, or the way before it when ``retrieval.OLD_WAY`` is True."""
        from src.ai import retrieval
        old = retrieval.OLD_WAY or case.task in ("chat", "library")
        with self.library_on():
            if case.task == "chat":
                return self._chat(case)
            return getattr(self, ("_" if old else "_new_") + case.task)(case)

    # ── through the one way in (X.4) ───────────────────────────────────

    def _shared(self) -> Any:
        """The window's index, the one every screen shares since X.4."""
        from src.ai.retrieval import index
        index.adopt(self.big.project, self.rag_window)
        return self.rag_window

    def _chapter_id(self, case: Any) -> str:
        return case.chapter

    def _new_lookup(self, case: Any) -> List[str]:
        from src.ai import project_lookup, retrieval
        rag = self._shared()
        search = retrieval.provider(self.big.project, "lookup", rag=rag,
                                    scope=rag.chapter_scope_filter)
        params: Dict[str, Any] = {"query": case.query}
        if case.categories:
            params["categories"] = list(case.categories)
        out = project_lookup._handle_search_project(params, self.big.project, search)
        return self.delivered(out)

    def _passage_found(self, case: Any, task: str) -> Any:
        from src.ai import retrieval
        before, words, after = self._around(case)
        rag = self._shared()
        q = retrieval.build(task, selection=words, around=(before, after),
                            project=self.big.project, rag=rag)
        cid = self._chapter_id(case)
        return retrieval.find(self.big.project, task, q,
                              have=retrieval.Have.of(chapter_ids=[cid]), upto=cid, rag=rag)

    def _new_rephrase(self, case: Any) -> List[str]:
        return self._passage_found(case, "rephrase").ids

    def _new_world_word(self, case: Any) -> List[str]:
        return self._passage_found(case, "world_word").ids

    def _new_beat(self, case: Any) -> List[str]:
        from src.ai import retrieval
        parts = [case.query, case.passage, *case.focal, *case.places, *case.subplots]
        query = " ".join(p for p in parts if p)[:1200]
        rag = self._shared()
        search = retrieval.provider(self.big.project, "beat", rag=rag,
                                    have=retrieval.Have.of(chapter_ids=[case.chapter]),
                                    upto=case.chapter, scope=rag.chapter_scope_filter)
        return self.delivered(search(query, list(BEAT_KINDS), hops=1) or "")

    def _new_strengthen(self, case: Any) -> List[str]:
        from src.ai import retrieval
        own = self._own_id(case)
        rag = self._shared()
        q = retrieval.build("strengthen", kind=case.kind, name=case.query,
                            project=self.big.project, rag=rag)
        f = retrieval.find(self.big.project, "strengthen", q,
                           have=retrieval.Have.of(item_ids=[own]), rag=rag)
        return f.ids

    def _own_id(self, case: Any) -> str:
        wb = self.big.project.worldbuilding
        lists = {"faction": wb.factions, "place": wb.places, "myth": wb.myths,
                 "historical_event": getattr(wb, "historical_events", [])}
        for el in lists.get(case.kind, []):
            if el.name == case.query:
                return f"{case.kind}:{el.id}"
        return ""

    def _chat(self, case: Any) -> List[str]:
        from src.ui.main_window import ChatWorker
        from tests.fits import chat_stand
        chat = self.big.chat
        if case.turn:                      # the turn before a one-word message
            self.big.chat = chat + [{"role": "assistant", "content": case.turn}]
        try:
            ctx = chat_stand.context(self.big, self.big.chapter(CHAT_CHAPTER), "general",
                                     case.query)
        finally:
            self.big.chat = chat
        found = ctx.get("rag_context") or ""
        if not found:
            return []
        prompt = ChatWorker(case.query, ctx, "general")._build_context_prompt()
        start = prompt.find("RELEVANT PROJECT ELEMENTS")
        if start < 0:
            return []
        block = prompt[start:start + len(found) + 600]
        end = block.find("REAL-WORLD REFERENCE")
        block = block[:end] if end > 0 else block
        kept = ctx.get("_found")
        if kept is not None:               # since X.4: the items found, as far as they reached the prompt
            sent = _fold(block)
            return [i.id for i in kept.items if _fold(i.text)[:60] in sent]
        return self.delivered(block)

    def _window(self) -> Any:
        from tests.fits import chat_stand
        return chat_stand.stand(self.big, self.big.chapter(CHAT_CHAPTER))

    def _lookup(self, case: Any) -> List[str]:
        from src.ai import project_lookup
        s = self._window()

        def rag_search(q, st):           # main_window's context['_rag_search']
            return s._rag_top_chunks_per_type(query=q, source_types=st, top_k=6,
                                              max_chars_per_chunk=600, max_total_chars=2500)
        params: Dict[str, Any] = {"query": case.query}
        if case.categories:
            params["categories"] = list(case.categories)
        out = project_lookup._handle_search_project(params, self.big.project, rag_search)
        return self.delivered(out)

    def _around(self, case: Any) -> Tuple[str, str, str]:
        """(before, the words, after) for a passage or a word in its chapter."""
        from tests.retrieval.project import SCENES
        content = self.big.chapter(int(case.chapter[1:])).content
        words = case.word or case.passage or SCENES[case.chapter]
        if case.word:
            at = content.find(SCENES[case.chapter]) + SCENES[case.chapter].find(case.word)
        else:
            at = content.find(words)
        return content[:at], words, content[at + len(words):]

    def _rephrase(self, case: Any) -> List[str]:
        from src.ai.semantic_search import SearchMethod
        before, words, after = self._around(case)
        query = before[-200:] + " " + words + " " + after[:200]
        text = self.rag_screen.get_context_for_ai(query=query, max_tokens=1000,
                                                  method=SearchMethod.HYBRID)
        return self.delivered(text)

    def _world_word(self, case: Any) -> List[str]:
        from src.ai.semantic_search import SearchMethod
        before, words, after = self._around(case)
        query = before[-200:] + " " + words + " " + after[:200]
        text = self.rag_screen.get_context_for_ai(query=query, max_tokens=1500,
                                                  method=SearchMethod.HYBRID)
        return self.delivered(text)

    def _beat(self, case: Any) -> List[str]:
        parts = [case.query, case.passage, *case.focal, *case.places, *case.subplots]
        query = " ".join(p for p in parts if p)[:1200]
        s = self._window()
        text = s._rag_top_chunks_per_type(query=query, source_types=list(BEAT_KINDS),
                                          top_k=6, max_chars_per_chunk=600,
                                          max_total_chars=2500, expand_neighbors=True, hops=1)
        return self.delivered(text or "")

    def _strengthen(self, case: Any) -> List[str]:
        from src.ai.semantic_search import SearchMethod
        text = self.rag_screen.get_context_for_ai(f"{case.kind} {case.query}", max_tokens=600,
                                                  method=SearchMethod.HYBRID)
        return self.delivered(text)

    def _library(self, case: Any) -> List[str]:
        from tests.retrieval.library import item_id as lib_id
        return [lib_id(a.title) for a in self.store.search(case.query, max_results=5)]


def measure(folder: Path, cases: Optional[List[Any]] = None) -> Any:
    """Every case run and scored: a :class:`tests.retrieval.score.Report`."""
    from dataclasses import replace
    from tests.retrieval import cases as cs, score
    bench = Bench(folder)
    report = score.Report()
    for case in cases if cases is not None else cs.CASES:
        resolved = replace(case, right=bench.resolve(case.right), also=bench.resolve(case.also),
                           never=bench.resolve(case.never))
        report.rows.append(score.one(resolved, bench.run(case)))
    return report
