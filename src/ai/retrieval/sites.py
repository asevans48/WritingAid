"""The main window's and the critique's searches, through the one way in
(piece X.4).

``main_window.py`` is over 3,000 lines (rule 14), so each of its searches
is moved here and called by one line there, which falls back to the old
way when ``retrieval.OLD_WAY`` is True. ``w`` is the main window (or the
test stand that borrows its methods): these read its index
(``_rag_system``), its project, its earlier turns and its open chapter,
and nothing else.

* :func:`chat_found`: the chat's found context (``rag_context``);
* :func:`chat_reference`: the chat's reference (``reference_context``);
* :func:`chat_plot`: the Plot chat's four searches, now one;
* :func:`planner`: the chapter planner's four searches, now one;
* :func:`lookup`: the chat's search tool (``context['_rag_search']``);
* :func:`beat`: the long-form writer's search for a beat;
* :func:`critique`: the critique reports' search.

The last search of the chat is kept on the window (``_last_found``) for
X.5.

No Qt here.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Optional

from src.ai.retrieval import gather, tasks
from src.ai.retrieval.gather import Have
from src.ai.retrieval.query import build


def _ready(w: Any) -> Any:
    if not getattr(w, "_rag_initialized", False) or not getattr(w, "_rag_system", None):
        return None
    try:
        w._ensure_rag_fresh()
    except Exception:
        pass
    return w._rag_system


def _open_chapter(w: Any) -> Any:
    try:
        return w.manuscript_editor.current_chapter_editor.chapter
    except Exception:
        return None


def _held(w: Any) -> Have:
    """The open chapter, which the chat's prompt holds."""
    ch = _open_chapter(w)
    return Have.of(chapter_ids=[getattr(ch, "id", "")] if ch is not None else [])


def _scope(rag: Any) -> Any:
    return getattr(rag, "chapter_scope_filter", None)


def _chat_scope(w: Any, rag: Any) -> Any:
    """J.10: the chat's scope: the open subproject's, and what it *Reads
    from* (``subproject_context.chat_search`` keeps those on the window);
    the window's filter as it is when it reads nothing (or reads all)."""
    base = _scope(rag)
    extra = getattr(w, "_chat_reads", None)
    if base is None or not extra:
        return base
    return set(base) | set(extra)


def _turns(w: Any) -> list:
    return list(getattr(w, "_chat_history", None) or [])


def _keep(w: Any, f: Any) -> None:
    try:
        w._last_found = f
    except Exception:
        pass


def chat_found(w: Any, message: str, max_tokens: int, expand_neighbors: bool = False,
               hops: int = 1) -> str:
    rag = _ready(w)
    if rag is None or not message:
        return ""
    project = w.current_project
    q = build("chat", message=message, turns=_turns(w), project=project, rag=rag)
    f = gather.find(project, "chat", q, max_tokens, None, _held(w), _chat_scope(w, rag), None,
                    neighbours=expand_neighbors, hops=hops, rag=rag)
    _keep(w, f)
    return f.text()


def chat_reference(w: Any, message: str, max_tokens: int) -> str:
    rag = _ready(w)
    if rag is None or not message:
        return ""
    project = w.current_project
    q = build("chat_reference", message=message, turns=_turns(w), project=project, rag=rag)
    f = gather.find(project, "chat_reference", q, tasks.chars_as_tokens(max_tokens * 4), None,
                    None, _scope(rag), None, rag=rag)
    return f.text()


def _grouped(w: Any, task: str, message: str, scale: Callable[[int], int],
             context: Dict[str, Any], held: Optional[Have] = None, chat: bool = False) -> Any:
    rag = _ready(w)
    if rag is None or not message:
        return None
    project = w.current_project
    row = tasks.row(task)
    chars = row.notes["chars"]
    room = tasks.chars_as_tokens(sum(scale(c) for c in chars.values()))
    q = build(task, message=message, turns=_turns(w), project=project, rag=rag)
    f = gather.find(project, task, q, room, None, held,
                    _chat_scope(w, rag) if chat else _scope(rag), None, rag=rag)
    for g in row.groups:
        text = f.text(group=g.key)
        if text:
            context[g.key] = text
    return f


def join_found(w: Any, context: Dict[str, Any], f: Any) -> None:
    """X.11 (X.5 (f)): the Plot chat's own search joins the reply's record
    of what was found, so its items can be marked too: added after the
    chat's own, each once. Nothing is sent differently."""
    if not f or not getattr(f, "items", None):
        return
    have = context.get("_found")
    if have is None:
        context["_found"] = f
        _keep(w, f)
        return
    seen = set(have.ids)
    for it in f.items:
        if it.id not in seen:
            have.items.append(it)
            seen.add(it.id)


def chat_plot(w: Any, message: str, scale: Callable[[int], int], context: Dict[str, Any]) -> None:
    """The Plot chat's four searches (characters, the world, subplots,
    passages) as one, each into its own key of ``context``."""
    f = _grouped(w, "chat_plot", message, scale, context, _held(w), chat=True)
    from src.ai import chat_parts
    if not chat_parts.OLD_WAY:
        join_found(w, context, f)


def planner(mw: Any, question: str, context: Dict[str, Any]) -> None:
    """The chapter planner's four searches as one (its "theme" and
    "tension" named kinds nothing carries: themes are "themes", and
    tensions are not indexed)."""
    _grouped(mw, "planner", question, lambda c: c, context)


def lookup(w: Any) -> Callable[..., str]:
    """The chat's search tool's search: ``(query, kinds) -> str``."""
    rag = getattr(w, "_rag_system", None)
    return gather.provider(w.current_project, "lookup", rag=rag, scope=_chat_scope(w, rag))


def beat(w: Any, chapter: Any) -> Callable[..., str]:
    """The long-form writer's search for its beats in ``chapter``: never
    the chapter itself (being written), nothing later in the story."""
    rag = getattr(w, "_rag_system", None)
    cid = getattr(chapter, "id", "") if chapter is not None else ""
    return gather.provider(w.current_project, "beat", rag=rag, scope=_scope(rag),
                           have=Have.of(chapter_ids=[cid]), upto=cid or None)


def critique(mw: Any, scope: Optional[str] = None) -> Callable[..., str]:
    """The critique reports' search. The query is the chapter's first
    words, so that chapter is found from it, held, and nothing later than
    it is read. The reports' "chapter" means the chapters' kinds."""
    def search(q: str, source_types, hops: int = 1) -> str:
        rag = _ready(mw)
        project = getattr(mw, "current_project", None)
        if rag is None or project is None or not q or not source_types:
            return ""
        scopes = {scope} if scope is not None else _scope(rag)
        return gather.provider(project, "critique", rag=rag, scope=scopes,
                               chapter_from_query=True)(q, source_types, hops=hops)
    return search


_ENRICH_KINDS = {"characters": "character", "factions": "faction", "places": "place",
                 "cultures": "culture", "technologies": "technology", "myths": "myth",
                 "magic_systems": "magic_system", "flora": "flora", "fauna": "fauna"}


def enrich_found(project: Any, category: str, element: Any) -> str:
    """Analyze and enrich's reference for one element: the query it had
    ("<kind> <name>"), never the element's own card; its room from the
    budget of the Worldbuilding model (X.11)."""
    kind = _ENRICH_KINDS.get(category, category.rstrip("s"))
    name = getattr(element, "name", "") or ""
    q = build("enrich", kind=category.rstrip("s"), name=name)
    own = f"{kind}:{getattr(element, 'id', '')}"
    return gather.find(project, "enrich", q, room_tokens=room_for("enrich", None, "worldbuilding"),
                       have=Have.of(item_ids=[own])).text(headings=False)


def room_for(task: str, llm: Any = None, model_task: str = "") -> Optional[int]:
    """X.11: the room for what ``task`` finds, from the budget of ``llm``
    (or of ``model_task``'s model, read from Settings without building it);
    None (the row's figure) when neither's context is known."""
    try:
        from src.ai import context_budget as cb
        from src.ai.retrieval import tasks as _tasks
        if llm is None and model_task:
            llm = cb.task_model_room(model_task)
        return _tasks.room(task, llm) if llm is not None else None
    except Exception:
        return None


def _room(task: str, dialog: Any) -> Optional[int]:
    """X.9: the room for what is found, from the budget of the model the
    window's request goes to (the row's figure when it is not known)."""
    try:
        from src.ai import rephrase_fit
        from src.ai.retrieval import tasks as _tasks
        llm = rephrase_fit.model_of(getattr(dialog, "agent", None))
        return _tasks.room(task, llm) if llm is not None else None
    except Exception:
        return None


def rephrase_found(dialog: Any) -> str:
    """The Rephrase window's world context: the passage reduced to its
    names and distinctive words with the rest of its sentence, never its
    own chapter, nothing later in the story. What went in is noted in
    ``dialog._rag_seen_keys``, so a refinement does not send it again."""
    try:
        project = dialog.project
        rag = dialog._get_rag()
        q = build("rephrase", selection=dialog.original_text,
                  around=(dialog.surrounding_before or "", dialog.surrounding_after or ""),
                  project=project)
        ch = getattr(dialog, "chapter", None)
        cid = getattr(ch, "id", "") if ch is not None else ""
        f = gather.find(project, "rephrase", q, room_tokens=_room("rephrase", dialog),
                        have=Have.of(chapter_ids=[cid]), upto=cid or None)
        try:
            for r in rag.search(q.text, top_k=30):
                if f"{r.source_type}:{r.source_id}" in f.ids:
                    dialog._rag_seen_keys.add(dialog._rag_key(r))
        except Exception:
            pass
        return f.text()
    except Exception:
        return ""
