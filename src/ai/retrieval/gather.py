"""The one way in to the search: :func:`find` (piece X.4).

``find(project, task, query, room_tokens, llm, have, scope, upto)``
searches the project's one index (:mod:`.index`) for ``task``'s row
(:mod:`.tasks`) and keeps right_context.md's promises:

* **the room, not a literal:** what is found is sized by
  ``room_tokens``, counted by ``context_budget.count`` (the model's own
  counter when ``llm`` is given);
* **an item too long for what is left is trimmed** to whole sentences
  around its matching words (its first sentence kept, so it still says
  what it is), and the gathering goes on to the next;
* **nothing already in the prompt** (``have``: the open chapter, the
  cards the task lists itself, text it holds) and **never the thing
  asked about as its own evidence**;
* **the right part of the project:** ``scope`` (the manuscripts that may
  be read; None for all) and, for a task whose row forbids it, nothing
  later in the story than ``upto`` (a chapter's id);
* **the kinds filtered before the top is taken**, so a task's people are
  not lost behind chapter text (X.2's finding 7); the order is
  :mod:`.rank`'s (X.6) when ``rank.ON``, today's TF-IDF otherwise, and
  every item carries the parts of both scores (``Item.parts``); when the
  writer has chosen a model for finding by meaning (X.7, :mod:`.meaning`)
  that order is fused with the meaning order;
* **private details out** (``privacy.redact``) before anything leaves;
* **labelled by what it is** (:meth:`Found.text`).

:func:`provider` wraps it as the ``(query, kinds, hops=1) -> str``
callable the long-form writer, the critique and the chat's search tool
take.

No Qt here.
"""

from __future__ import annotations

import re
import threading
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, FrozenSet, Iterable, List, Optional, Sequence, Tuple

from src.ai.retrieval import found as fd
from src.ai.retrieval import tasks as tk
from src.ai.retrieval.query import Query, as_query, build

MIN_TRIMMED = 40          #: an item trimmed below this many tokens is left out instead
LIBRARY_LEAST = 200       #: the library is asked only when this much room is left
LIBRARY_CHARS = 1500      #: an article's snippet, whole sentences (as since X.2)
HEAD = "RELEVANT CONTEXT:\n\n"   #: what blocks are sent under (``Found.text``)

#: The last search on each thread, for X.5 (the chat's worker reads its own).
_last = threading.local()


@dataclass(frozen=True)
class Have:
    """What the prompt already holds: whole chapters by id, items by id
    (``kind:source id``), and text."""
    chapter_ids: FrozenSet[str] = frozenset()
    item_ids: FrozenSet[str] = frozenset()
    text: str = ""

    @staticmethod
    def of(chapter_ids: Iterable[str] = (), item_ids: Iterable[str] = (), text: str = "") -> "Have":
        return Have(frozenset(c for c in chapter_ids if c), frozenset(i for i in item_ids if i),
                    text or "")


def _fold(text: str) -> str:
    return " ".join((text or "").split()).lower()


def _count(text: str, llm: Any) -> int:
    from src.ai import context_budget
    return context_budget.count(llm, text)


def _body(content: str) -> str:
    """An item's text without its first line when that line only says
    where it is from ("From Ch. 3: … (excerpt):")."""
    first, _, rest = (content or "").partition("\n")
    return rest if rest.strip() and first.rstrip().endswith(":") else content


# ── trimming around the matching words ────────────────────────────────

def _matches(sentence: str, words: Sequence[str]) -> bool:
    low = sentence.lower()
    for w in words:
        w = (w or "").lower().strip()
        if w and re.search(r"(?<![a-z0-9])" + re.escape(w), low):
            return True
    return False


def around(text: str, words: Sequence[str], fits: Callable[[str], bool]) -> str:
    """``text`` cut to whole sentences that ``fits``: the sentences around
    the first one holding any of ``words``, after the text's first
    sentence (which says what the item is) and " … ". From the start, as
    ``found_cut`` cuts, when the first match is near the start or there
    is none. "" when not even one sentence fits."""
    from src.ai import found_cut
    if fits(text):
        return text
    sents = found_cut.sentences(text)
    hit = next((i for i, s in enumerate(sents) if _matches(s, words)), -1)
    start_cut = found_cut._within(text, fits)
    if hit <= 0 or (start_cut and _matches(start_cut, words)):
        return start_cut
    lead = sents[0].rstrip() + " … "
    if not fits(lead + sents[hit].rstrip()):
        lead = ""
        if not fits(sents[hit].rstrip()):
            return start_cut
    lo = hi = hit
    kept = sents[hit]
    grew = True
    while grew:
        grew = False
        if hi + 1 < len(sents) and fits(lead + (kept + sents[hi + 1]).rstrip()):
            hi += 1
            kept = kept + sents[hi]
            grew = True
        if lo - 1 > 0 and fits(lead + (sents[lo - 1] + kept).rstrip()):
            lo -= 1
            kept = sents[lo] + kept
            grew = True
    if lead and lo == 1:
        lead = sents[0]                      # nothing between: no " … "
    return (lead + kept).rstrip()


# ── where an item is in the story ─────────────────────────────────────

def _positions(project: Any) -> Dict[str, Tuple[str, int]]:
    """chapter id → (its manuscript, its place there)."""
    out: Dict[str, Tuple[str, int]] = {}
    try:
        if hasattr(project, "all_chapters"):
            pairs = [(scope or "", ch) for scope, ch in project.all_chapters()]
        else:
            pairs = [("", ch) for ch in getattr(getattr(project, "manuscript", None), "chapters", None) or []]
    except Exception:
        return out
    counters: Dict[str, int] = {}
    for scope, ch in pairs:
        n = counters.get(scope, 0)
        counters[scope] = n + 1
        cid = getattr(ch, "id", "")
        if cid:
            out[cid] = (scope, n)
    return out


def chapter_of(project: Any, text: str) -> str:
    """The id of the chapter ``text`` comes from ("" when none holds it)."""
    probe = " ".join((text or "").split()[:60])
    if len(probe) < 40 or project is None:
        return ""
    try:
        pairs = project.all_chapters() if hasattr(project, "all_chapters") else \
            [("", c) for c in project.manuscript.chapters]
    except Exception:
        return ""
    for _scope, ch in pairs:
        content = " ".join((getattr(ch, "content", "") or "").split())
        if probe in content:
            return getattr(ch, "id", "") or ""
    return ""


# ── the search ────────────────────────────────────────────────────────

def _item_id(r: Any) -> str:
    return f"{r.source_type}:{r.source_id}"


def _left(found: fd.Found, why: str) -> None:
    found.left_out[why] = found.left_out.get(why, 0) + 1


def _excluded(r: Any, have: Optional[Have], upto_at: Optional[Tuple[str, int]],
              pos: Dict[str, Tuple[str, int]], held: str) -> str:
    meta = r.metadata or {}
    cid = meta.get("chapter_id") or ""
    if have is not None:
        if cid and cid in have.chapter_ids:
            return "already in the prompt"
        if _item_id(r) in have.item_ids:
            return "already in the prompt"
        if held:
            body = _fold(_body(r.content))[:150]
            if len(body) >= 40 and body in held:
                return "already in the prompt"
    if upto_at is not None and cid and cid in pos:
        scope, n = pos[cid]
        if scope == upto_at[0] and n > upto_at[1]:
            return "later in the story"
    return ""


def _old_pool(rag: Any, text: str, kinds: Sequence[str]) -> List[Any]:
    from src.ai.semantic_search import SearchMethod
    size = max(50, len(rag.search_engine.tfidf_index.documents))
    return rag.search(text, SearchMethod.HYBRID, top_k=size, source_types=list(kinds))


def _pool(rag: Any, q: Query, kinds: Sequence[str], task: str = "",
          at: Optional[Tuple[str, int]] = None,
          pos: Optional[Dict[str, Tuple[str, int]]] = None) -> Tuple[List[Any], Dict[str, Dict[str, float]]]:
    """Every item of ``kinds`` that matches, best first (the kinds are
    filtered before any top is taken), and X.6's parts of each item's
    score by item id. With ``rank.ON`` the order is X.6's; otherwise it
    is today's and the parts are only recorded."""
    from src.ai.retrieval import rank
    try:
        scored = rank.score(rag, task, q, kinds, at, pos)
    except Exception as e:
        print(f"[retrieval] scoring failed, today's order kept: {e}")
        scored = []
    parts = {s.item_id: dict(s.parts, score=s.score) for s in scored}
    if rank.ON and scored:
        return _by_meaning(rag, q, kinds, _results(rag, scored), parts), parts
    old = _old_pool(rag, q.text, kinds)
    for r in old:                         # today's score, kept as the part ``words``
        parts.setdefault(_item_id(r), {k: 0.0 for k in rank.PART_KEYS + ("score",)})
        parts[_item_id(r)]["words"] = float(r.relevance_score or 0.0)
    return _by_meaning(rag, q, kinds, old, parts), parts


def _by_meaning(rag: Any, q: Query, kinds: Sequence[str], order: List[Any],
                parts: Dict[str, Dict[str, float]]) -> List[Any]:
    """X.7: the word order fused with the meaning order when the writer has
    chosen a model for it and its index is ready; else ``order`` as it is.
    Off: only the setting is read."""
    from src.ai.retrieval import meaning
    if not meaning.on():
        return order
    try:
        return meaning.join(rag, q.text, kinds, order, parts)
    except Exception as e:
        print(f"[retrieval] finding by meaning failed, the word order kept: {e}")
        return order


def _words(rag: Any, text: str) -> Callable[[Any], float]:
    """Today's TF-IDF score of one result for ``text`` (the part
    ``words``), without searching the whole index again."""
    try:
        tf_idx = rag.search_engine.tfidf_index
        tf_idx._rebuild_idf()
        toks = tf_idx._tokenize(text)
        tf = tf_idx._compute_tf(toks)
        qv = {t: v * tf_idx.idf_cache.get(t, 0) for t, v in tf.items()}
    except Exception:
        return lambda r: 0.0

    def one(r: Any) -> float:
        chunk = tf_idx.documents.get(f"{r.source_type}_{r.source_id}")
        if chunk is None or not chunk.tfidf_vector:
            return 0.0
        s = tf_idx._cosine_similarity(qv, chunk.tfidf_vector)
        return s if s > 0.01 else 0.0
    return one


def _results(rag: Any, scored: Sequence[Any]) -> List[Any]:
    """X.6's scored items as the index's results, in that order."""
    from src.ai.enhanced_rag import ContextResult
    docs = rag.search_engine.tfidf_index.documents
    out = []
    for s in scored:
        c = docs.get(s.cid)
        if c is None:
            continue
        out.append(ContextResult(content=c.content, source_type=c.source_type,
                                 source_name=c.source_name, relevance_score=s.score,
                                 matched_terms=[], match_type="rank", metadata=c.metadata,
                                 source_id=c.source_id))
    return out


def _parts(r: Any, all_parts: Dict[str, Dict[str, float]],
           words: Callable[[Any], float]) -> Dict[str, float]:
    """An item's parts: ``words``, today's TF-IDF score (X.4's one part;
    for a neighbour, its score through the graph), then X.6's
    (``rank.PART_KEYS`` and ``score``), whichever order is in use."""
    from src.ai.retrieval import rank
    got = dict(all_parts.get(_item_id(r)) or {k: 0.0 for k in rank.PART_KEYS + ("score",)})
    if r.match_type == "graph_neighbor" and not rank.ON:
        w = float(r.relevance_score or 0.0)
    elif "words" in got:
        w = got["words"]
    else:
        w = words(r)
    got.pop("words", None)
    return {"words": float(w), **got}


def _neighbours(rag: Any, q: Query, top: int, hops: int, task: str = "",
                at: Optional[Tuple[str, int]] = None,
                pos: Optional[Dict[str, Tuple[str, int]]] = None) -> List[Any]:
    """The knowledge graph's neighbours of the first ``top`` items. With
    ``rank.ON`` the seeds and the neighbours' scores are X.6's, and a
    neighbour passes at ``rank.NEIGHBOUR_MIN`` (the same share of them
    passes as passed today's 0.05 on the test set)."""
    from src.ai.retrieval import rank
    from src.ai.semantic_search import SearchMethod
    kw: Dict[str, Any] = {}
    if rank.ON:
        def searcher(query: Any = "", method: Any = None, top_k: int = 10,
                     source_types: Optional[Sequence[str]] = None) -> List[Any]:
            return _results(rag, rank.score(rag, task, q, source_types, at, pos)[:top_k])
        kw = {"searcher": searcher, "min_neighbor_score": rank.NEIGHBOUR_MIN}
    full = rag.search_with_neighbors(query=q.text, top_k=top, method=SearchMethod.HYBRID,
                                     max_neighbors_per_seed=2, hops=hops, **kw)
    return [r for r in full if r.match_type == "graph_neighbor"]


def _pinned(rag: Any, plan: Any, q: Query, kinds: Sequence[str], pool: List[Any],
            scope: Any) -> Tuple[List[Any], List[str]]:
    """X.8, level 1: the items the writer picked as missing for this task,
    whose recorded names are in the query, put first in ``pool`` (taken
    from the index when the search did not reach them). Held to the
    group's kinds and the manuscripts that may be read; what the prompt
    already holds is still held out after."""
    want = [i for i in plan.first(q.names) if i.split(":", 1)[0] in set(kinds)]
    if not want:
        return pool, []
    by_id = {_item_id(r): r for r in pool}
    docs = rag.search_engine.tfidf_index.documents
    scopes = getattr(getattr(rag, "_scope_override", None), "scopes",
                     getattr(rag, "chapter_scope_filter", None))
    first: List[Any] = []
    for item_id in want:
        r = by_id.get(item_id)
        if r is None:
            kind, _, sid = item_id.partition(":")
            c = docs.get(f"{kind}_{sid}")
            if c is None:
                continue
            if scopes is not None and not rag._in_scope(c.metadata, scopes):
                continue
            from src.ai.enhanced_rag import ContextResult
            r = ContextResult(content=c.content, source_type=c.source_type,
                              source_name=c.source_name, relevance_score=0.0, matched_terms=[],
                              match_type="your_word", metadata=c.metadata, source_id=c.source_id)
        first.append(r)
    ids = {_item_id(r) for r in first}
    return first + [r for r in pool if _item_id(r) not in ids], sorted(ids)


def _related(rag: Any, r: Any, style: str) -> str:
    kg = getattr(rag, "knowledge_graph", None)
    if kg is None or not getattr(r, "source_id", ""):
        return ""
    try:
        if style == "lines":
            return kg.format_relations_line(r.source_type, r.source_id, max_edges=8)
        return rag._format_relations_line(r.source_type, r.source_id)
    except Exception:
        return ""


def _library(query: Query, found: fd.Found, left: int, llm: Any, private: List[str]) -> List[fd.Item]:
    try:
        from src.config.ai_config import get_ai_config
        if not get_ai_config().get_settings().get("enable_knowledge_base", True):
            return []
        from src.knowledge.knowledge_store import get_knowledge_store
        store = get_knowledge_store()
        if store.get_article_count() == 0:
            return []
        articles = store.search(query.text, max_results=5)
    except Exception:
        return []
    from src.ai import found_cut, privacy
    out = []
    for a in articles or []:
        text = privacy.redact(found_cut.within_chars(a.content or "", LIBRARY_CHARS), private)
        out.append(fd.Item(id=f"library:{a.title}", kind="library",
                           name=privacy.redact(a.title, private), text=text,
                           source=str(getattr(a, "source", "") or "wikipedia")))
    return out


def _fit(found: fd.Found, items: List[fd.Item], room: int, llm: Any, words: Sequence[str]) -> None:
    """``items`` into what is left of ``room``, each whole or trimmed
    around its matching words; the gathering goes on past one that does
    not fit."""
    joiner = "\n" if found.style == "lines" else "\n---\n"
    join_cost = _count(joiner, llm) if joiner.strip() else 0
    for it in items:
        left = room - found.used - (join_cost if found.items else 0)
        if left < MIN_TRIMMED:
            _left(found, "no room left")
            continue
        block = found._block(it, True)
        head = _count(HEAD, llm) if found.style == "blocks" and not found.items else 0
        left -= head
        cost = _count(block, llm)
        if cost > left:
            full = it.text
            it.text = ""
            frame = _count(found._block(it, True), llm)
            target = max(MIN_TRIMMED, left // 2 - frame)      # half, so the items after it still come
            short = around(full, words, lambda t: _count(t, llm) <= target)
            if not short or _count(short, llm) < MIN_TRIMMED:
                it.text = full
                _left(found, "too long for what was left")
                continue
            it.text, it.trimmed = short, True
            cost = _count(found._block(it, True), llm)
            if cost > left:
                it.text = full
                _left(found, "too long for what was left")
                continue
        found.items.append(it)
        found.used += head + cost + (join_cost if len(found.items) > 1 else 0)


def find(project: Any, task: str, query: Any, room_tokens: Optional[int] = None, llm: Any = None,
         have: Optional[Have] = None, scope: Any = None, upto: Optional[str] = None, *,
         kinds: Optional[Sequence[str]] = None, neighbours: Optional[bool] = None,
         hops: Optional[int] = None, rag: Any = None) -> fd.Found:
    """What ``task`` finds for ``query`` in ``project``, within
    ``room_tokens`` (the row's figure when None). ``kinds``,
    ``neighbours`` and ``hops`` override the row's (one group) where the
    call has its own, as the critique's reports do. ``scope``: the
    manuscripts that may be read (a set of scope ids; None for all).
    Never raises: on any failure, nothing is found."""
    row = tk.row(task)
    out = fd.Found(task=task, style=row.style, project=project, later=row.later or not upto)
    try:
        return _find(project, row, query, room_tokens, llm, have, scope, upto, kinds,
                     neighbours, hops, rag, out)
    except Exception as e:
        print(f"[retrieval] {task}: search failed: {e}")
        return out
    finally:
        _last.found = out


def _find(project, row, query, room_tokens, llm, have, scope, upto, kinds, neighbours, hops,
          rag, out: fd.Found) -> fd.Found:
    from src.ai import privacy, search_kinds
    from src.ai.retrieval import index
    if rag is None:
        rag = index.for_project(project)
    if rag is None:
        return out
    q = as_query(query, row.task, project, rag)
    out.query_names, out.query_terms = list(q.names), len(q.terms)   # X.5
    if not q.text.strip():
        return out
    room = int(room_tokens if room_tokens is not None else row.room)
    from src.ai.retrieval import tune
    plan = None if tune.BYPASS else tune.plan(project, row.task)     # X.8
    if plan is not None:
        room = plan.room(room, row.task, llm)
        out.tuning = plan.record()
    out.room = room
    groups = list(row.groups)
    if kinds is not None or neighbours is not None or hops is not None:
        g = groups[0]
        groups = [tk.Group(tuple(search_kinds.kinds_for(kinds)) if kinds is not None else g.kinds,
                           g.top, g.item_chars,
                           g.neighbours if neighbours is None else bool(neighbours),
                           g.hops if hops is None else int(hops), g.key)]
    pos = _positions(project) if (upto and not row.later) else {}
    upto_at = pos.get(upto) if upto else None
    held = _fold(have.text) if have is not None and have.text else ""
    private = privacy.terms(project)
    words = list(q.names) + list(q.terms)
    from src.ai import world_as_of_context as wac         # PC.13: the world as of the part
    asof = wac.lines_for(project, row.task, wac.part_of(
        upto, have.chapter_ids if have is not None else ()), scope)

    picked: List[fd.Item] = []
    seen: set = set()
    all_parts: Dict[str, Dict[str, float]] = {}
    words_of = _words(rag, q.text)

    def item_of(r: Any, g: Any) -> fd.Item:
        text = (r.content or "").strip()
        extra = asof.get((r.source_type, str(r.source_id or ""))) if asof else None
        limit = g.item_chars
        if extra and limit:                     # PC.13: the as-of lines fit in the item's room
            extra = wac.within(extra, limit // 2)
            limit = max(limit - len(wac.extend("", extra)), limit // 2)
        if limit:
            from src.ai import found_cut
            if len(text) > limit:
                text = around(text, words, lambda t: len(t) <= limit) or \
                    found_cut.within_chars(text, limit)
        text = wac.extend(text, extra) if extra else text
        via = ""
        if r.match_type == "graph_neighbor":
            try:
                via = rag._format_promoted_via_label(r.metadata or {})
            except Exception:
                via = ""
        return fd.Item(
            id=_item_id(r), kind=r.source_type,
            name=privacy.redact(r.source_name or "", private),
            text=privacy.redact(text, private), score=float(r.relevance_score or 0.0),
            parts=_parts(r, all_parts, words_of),
            why="match" if r.match_type != "graph_neighbor" else "neighbour",
            via=privacy.redact(via, private),
            related=privacy.redact(_related(rag, r, row.style), private),
            group=g.key)

    with index.lock(project), rag.scoped_to(set(scope) if scope is not None else None):
        for g in groups:
            primary: List[Any] = []
            spare: List[Any] = []                 # X.8: below the top, for a correction to lift
            pool, parts = _pool(rag, q, g.kinds, row.task, upto_at, pos)
            all_parts.update(parts)
            pins: List[str] = []
            if plan is not None:                  # X.8, level 1: put first at the writer's word
                pool, pins = _pinned(rag, plan, q, g.kinds, pool, scope)
            window = plan.window(g.top) if plan is not None else g.top
            for r in pool:
                if len(primary) + len(spare) >= window:
                    break
                full = len(primary) >= g.top
                why = _excluded(r, have, upto_at, pos, held)
                if why:
                    if not full:
                        _left(out, why)
                    continue
                if _item_id(r) in seen or not (r.content or "").strip():
                    continue
                if plan is not None and _item_id(r) in plan.not_for:   # X.8, level 1: left out
                    if not full:
                        _left(out, "not for this, at your word")
                        out.at_your_word.append({"item": _item_id(r), "kind": r.source_type,
                                                 "name": privacy.redact(r.source_name or "",
                                                                        private),
                                                 "what": "left out"})
                    continue
                (spare if full else primary).append(r)
            extra = []
            follow = plan.neighbours(g.neighbours) if plan is not None else g.neighbours
            if follow:
                hops_ = g.hops if g.neighbours else 1
                for r in _neighbours(rag, q, g.top, hops_, row.task, upto_at, pos):
                    if _item_id(r) in seen or any(_item_id(p) == _item_id(r) for p in primary + spare):
                        continue
                    why = _excluded(r, have, upto_at, pos, held)
                    if why:
                        _left(out, why)
                        continue
                    if plan is not None and _item_id(r) in plan.not_for:
                        _left(out, "not for this, at your word")
                        continue
                    extra.append(r)
            mains = [item_of(r, g) for r in primary + spare]
            for n, it in enumerate(mains, 1):
                it.built = n
                if it.id in pins:
                    it.pinned = True
                    out.at_your_word.append({"item": it.id, "kind": it.kind, "name": it.name,
                                             "what": "first"})
            nbrs = [item_of(r, g) for r in extra]
            for n, it in enumerate(nbrs, len(primary) + 1):
                it.built = n
            if plan is not None:                  # X.8, level 2: corrections (or "would have")
                mains = tune.order(plan, mains, g.top)
                nbrs = tune.order(plan, nbrs, len(nbrs))
            for it in mains + nbrs:
                seen.add(it.id)
                picked.append(it)
    shares = (row.notes or {}).get("chars") or {}
    if shares and len(groups) > 1:
        # Each group within its own part of the room, as each had its own
        # figure before X.4 (the Plot chat's four searches, the planner's).
        whole = sum(shares.get(g.key, 0) for g in groups) or 1
        for g in groups:
            part = fd.Found(task=out.task, style=out.style, project=project, later=out.later)
            _fit(part, [i for i in picked if i.group == g.key],
                 int(room * shares.get(g.key, 0) / whole), llm, words)
            out.items.extend(part.items)
            out.used += part.used
            for k, v in part.left_out.items():
                out.left_out[k] = out.left_out.get(k, 0) + v
    else:
        _fit(out, picked, room, llm, words)
    if row.library and room - out.used > LIBRARY_LEAST:
        _fit(out, _library(q, out, room - out.used, llm, private), room, llm, words)
    for n, it in enumerate(out.items, 1):
        it.rank = n
    return out


def last() -> Optional[fd.Found]:
    """The last search made on this thread (X.5 shows and records it)."""
    return getattr(_last, "found", None)


def provider(project: Any, task: str, *, rag: Any = None, have: Optional[Have] = None,
             upto: Optional[str] = None, scope: Any = None, llm: Any = None,
             room_tokens: Optional[int] = None, chapter_from_query: bool = False,
             neighbours: Optional[bool] = None, turns: Sequence[Any] = ()) -> Callable[..., str]:
    """``(query, kinds, hops=1) -> str`` over :func:`find`, for code that
    takes a search callable (the long-form writer, the critique, the
    chat's search tool). With ``chapter_from_query`` the query is text of
    a chapter (the critique's first 800 words): that chapter is taken as
    held, and nothing later than it is read."""
    def search(q: str, source_types: Sequence[str], hops: int = 1,
               room_tokens: Optional[int] = room_tokens) -> str:
        """X.9: ``room_tokens`` may be given by the caller, from its budget."""
        h, u = have, upto
        if chapter_from_query:
            cid = chapter_of(project, q)
            if cid:
                h = Have.of(chapter_ids=set((have.chapter_ids if have else ())) | {cid},
                            item_ids=(have.item_ids if have else ()),
                            text=(have.text if have else ""))
                u = u or cid
        query = build(task, message=q, turns=turns, project=project, rag=rag)
        f = find(project, task, query, room_tokens if room_tokens is not None else tk.room(task, llm),
                 llm, h, scope, u, kinds=list(source_types or ()), hops=hops,
                 neighbours=neighbours, rag=rag)
        return f.text()
    return search
