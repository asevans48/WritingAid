"""What each task that searches may find, and how much (piece X.4).

One row per task. **Today's values go in unchanged**: the kinds, how many
of each, the per-item cut, neighbours and hops, and the figure each call
site used are the ones it had before X.4 (the line it came from is
named). What X.4 adds:

* ``later``: whether text later in the story than the task's own place
  may be read (finding S10). A task working on one part of the story
  (a passage, a beat, a chapter's critique) may not; the chat, its
  search tool and the world's own screens may;
* ``library``: whether the reference library (the downloaded articles)
  is added after the project's items, into room that is left;
* ``share``: the floor and ceiling of found context's share of a
  request's room, when the task's budget is known (X.3). The amount is
  today's figure, never below the floor's share of the room and never
  above the ceiling's: the window decides how much (X5).

The kinds come from :mod:`src.ai.search_kinds`.

No Qt here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Tuple

from src.ai import search_kinds as sk


@dataclass(frozen=True)
class Group:
    """One search within a task: these kinds, at most ``top`` of them."""
    kinds: Tuple[str, ...]
    top: int
    item_chars: int = 0            #: each item cut to whole sentences within this (0: no cut)
    neighbours: bool = False
    hops: int = 1
    key: str = ""                  #: where the chat puts it (``rag_focused_characters``…)


@dataclass(frozen=True)
class Row:
    task: str
    groups: Tuple[Group, ...]
    room: int                      #: today's figure, in tokens
    style: str = "blocks"          #: "blocks" ([KIND: name] blocks) or "lines" (the chat's lines)
    library: bool = False
    later: bool = True
    share: Tuple[float, float] = (0.0, 0.25)
    reply_tokens: int = 1000       #: the reply the task asks for, to size its room
    budget: str = "general"        #: the task's setting, for ``request_budget.plan``
    came_from: str = ""
    notes: Dict[str, Any] = field(default_factory=dict)


def chars_as_tokens(chars: int) -> int:
    """A figure in characters (as most call sites sized found context
    before X.4) as tokens by the careful estimate, so the room holds what
    the old figure held (about 0.35 tokens a character on X.3's sample;
    characters ÷ 4 held less)."""
    from src.ai import context_budget, request_budget
    rate = context_budget.count(None, request_budget.SAMPLE) / max(1, len(request_budget.SAMPLE))
    return int(chars * rate + 0.5)


_ALL = sk.INDEX
_CHAT_WORLD = ("worldbuilding", "place", "faction", "culture", "technology",
               "historical_event", "flora", "fauna", "myth", "star_system",
               "military", "economy", "political_system")

ROWS: Dict[str, Row] = {r.task: r for r in (
    # The chat's found context (main_window._get_rag_context): the
    # project's kinds, 8, 600 characters each, figure × 4 characters.
    Row("chat", (Group(sk.PROJECT, 8, 600),), room=1500, style="lines",
        came_from="main_window._get_rag_context, 1,500 tokens (General), 1,000 other modes"),
    # The chat's reference (main_window._get_reference_rag_context).
    Row("chat_reference", (Group(sk.REFERENCE, 5, 500),), room=chars_as_tokens(4000),
        style="lines",
        came_from="main_window._get_reference_rag_context, 1,000 tokens × 4 characters"),
    # The Plot chat's four searches, now one (main_window, 'rag_focused_*').
    Row("chat_plot", (
        Group(sk.CHARACTER, 8, 500, True, 2, "rag_focused_characters"),
        Group(_CHAT_WORLD, 8, 500, True, 2, "rag_focused_worldbuilding"),
        Group(("subplot",), 5, 400, True, 2, "rag_focused_subplots"),
        Group(("chapter_content", "chapter_key_point"), 5, 600, False, 1,
              "rag_focused_chapters"),
    ), room=chars_as_tokens(3000 + 3500 + 2000 + 3000), style="lines",
        notes={"chars": {"rag_focused_characters": 3000, "rag_focused_worldbuilding": 3500,
                         "rag_focused_subplots": 2000, "rag_focused_chapters": 3000}},
        came_from="main_window._build_chat_context, Plot mode's four searches"),
    # The chapter planner's chat (manuscript_editor._get_planner_context).
    Row("planner", (
        Group(sk.CHARACTER, 6, 400, key="rag_focused_characters"),
        Group(_CHAT_WORLD, 6, 400, key="rag_focused_worldbuilding"),
        Group(("subplot",), 4, 400, key="rag_focused_subplots"),
        Group(("themes", "promise", "plot", "plot_event"), 6, 300,
              key="rag_focused_plot_scaffold"),
    ), room=chars_as_tokens(2400 + 2800 + 1600 + 1800), style="lines",
        notes={"chars": {"rag_focused_characters": 2400, "rag_focused_worldbuilding": 2800,
                         "rag_focused_subplots": 1600, "rag_focused_plot_scaffold": 1800}},
        came_from="manuscript_editor._get_planner_context (\"theme\" and \"tension\" "
                  "named kinds nothing carries; dropped)"),
    # The chat's search tool (main_window context['_rag_search']).
    Row("lookup", (Group(sk.PROJECT, 6, 600),), room=chars_as_tokens(2500), style="lines",
        came_from="main_window._build_chat_context, '_rag_search'"),
    # The long-form writer's beat (main_window rag_provider).
    Row("beat", (Group(("character", "subplot", "place", "faction", "culture",
                        "encyclopedia"), 6, 600, True, 1),), room=chars_as_tokens(2500), style="lines",
        later=False, budget="writing", reply_tokens=2000,
        came_from="main_window long-form rag_provider; long_form_writer_agent._build_focused_context"),
    # The critique reports (grader_widget._make_rag_provider); the kinds
    # are each report's, given by the call.
    Row("critique", (Group(sk.PROJECT, 6, 600, True, 1),), room=chars_as_tokens(2500), style="lines",
        later=False, budget="critique", reply_tokens=1720,
        came_from="grader_widget._make_rag_provider; chapter_analysis_agent._gather_rag"),
    # Rephrase's world context (rephrase_dialog._get_rag_worldbuilding).
    Row("rephrase", (Group(_ALL, 10),), room=1000, library=True, later=False,
        budget="writing", reply_tokens=800,
        came_from="rephrase_dialog._get_rag_worldbuilding, get_context_for_ai 1,000 tokens"),
    # World word (world_word_dialog._get_rag_worldbuilding).
    Row("world_word", (Group(_ALL, 10),), room=1500, library=True, later=False,
        budget="writing", reply_tokens=800,
        came_from="world_word_dialog._get_rag_worldbuilding, get_context_for_ai 1,500 tokens"),
    # Strengthen (worldbuilding/strengthen_element.py).
    Row("strengthen", (Group(_ALL, 10),), room=600, library=True,
        came_from="strengthen_element, get_context_for_ai(\"<type> <name>\", 600)"),
    # Analyze and enrich (comprehensive_worldbuilding_widget).
    Row("enrich", (Group(_ALL, 10),), room=600, library=True,
        came_from="comprehensive_worldbuilding_widget, get_context_for_ai(\"<kind> <name>\", 600)"),
    # Passage critique's project search (passage_critique_dialog).
    Row("passage_critique", (Group(_ALL, 10),), room=500, library=True, later=False,
        budget="critique", reply_tokens=1800,
        came_from="passage_critique_dialog._project_search, get_context_for_ai 500 tokens"),
    # The Video Studio's director (video_studio/ai_director._gather_rag_context).
    Row("director", (Group(_ALL, 10, 0, True, 1),), room=1500, library=True,
        came_from="ai_director._gather_rag_context, get_context_for_ai 1,500 tokens, neighbours"),
)}


def row(task: str) -> Row:
    if task not in ROWS:
        raise KeyError(f"no search row for task {task!r}")
    return ROWS[task]


def room(task: str, llm: Any = None, figure: Optional[int] = None) -> int:
    """Tokens of found context for ``task``: today's figure (or
    ``figure``, the call's own), held between the row's floor and ceiling
    share of the request's room when the model's context is known."""
    r = row(task)
    amount = int(figure if figure is not None else r.room)
    if llm is None:
        return amount
    try:
        from src.ai import context_budget, request_budget
        _ctx, _source, known = context_budget.context_of(llm)
        if not known:
            return amount
        whole = request_budget.plan(llm, r.budget, request_budget.Reply(tokens=r.reply_tokens)).room
    except Exception:
        return amount
    low, high = r.share
    return max(0, min(max(amount, int(whole * low)), int(whole * high)))
