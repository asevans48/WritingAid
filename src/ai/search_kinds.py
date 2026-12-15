"""The kinds of item the project's search index holds, and the words a
search may ask for them by (piece X.2, finding S1).

``EnhancedRAGSystem.rebuild_index`` gives every item one of the kinds in
:data:`INDEX`. A search names the kinds it wants; a name the index never
gives finds nothing, silently. Before X.2 the chat's search tool looked
under ``"chapter"`` (the index has three chapter kinds, never that one)
and under ``"worldbuilding"`` alone (only the free-text sections), so it
never found chapter text, factions, places or plot events; and the
chat's own list named ``"chapter"`` and ``"religion"``.

:func:`kinds_for` turns the categories a model or a screen asks for
into real kinds. ``tests/test_search_mends.py`` checks every list here
against what ``rebuild_index`` produces.

No Qt here.
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Tuple

CHARACTER: Tuple[str, ...] = ("character",)
#: A chapter's prose (in pieces), its key points (from story memory) and its plan.
CHAPTER: Tuple[str, ...] = ("chapter_content", "chapter_key_point", "chapter_planning")
#: Every world kind: the free-text sections and each kind of element.
WORLD: Tuple[str, ...] = (
    "worldbuilding", "place", "faction", "culture", "myth", "technology",
    "historical_event", "flora", "fauna", "star_system", "military", "economy",
    "political_system",
)
#: The plot: the main plot, its events, subplots, promises and themes.
PLOT: Tuple[str, ...] = ("plot", "plot_event", "subplot", "promise", "themes")
#: Real-world reference (the bundled encyclopedia): never story facts.
REFERENCE: Tuple[str, ...] = ("encyclopedia",)

#: The writer's own story material: every kind but the reference.
PROJECT: Tuple[str, ...] = CHARACTER + CHAPTER + WORLD + PLOT
#: Every kind the index gives.
INDEX: Tuple[str, ...] = PROJECT + REFERENCE

#: What a model or a screen may ask for, and the kinds it means.
CATEGORIES: Dict[str, Tuple[str, ...]] = {
    "character": CHARACTER, "characters": CHARACTER,
    "chapter": CHAPTER, "chapters": CHAPTER, "manuscript": CHAPTER,
    "worldbuilding": WORLD, "world": WORLD,
    "plot": PLOT,
    "subplot": ("subplot",), "subplots": ("subplot",),
    "place": ("place",), "places": ("place",),
    "faction": ("faction",), "factions": ("faction",),
    "culture": ("culture",), "cultures": ("culture",),
    "myth": ("myth",), "myths": ("myth",),
    "event": ("plot_event",), "events": ("plot_event",),
    "theme": ("themes",), "themes": ("themes",),
    "promise": ("promise",), "promises": ("promise",),
}


def kinds_for(categories: Iterable[str]) -> List[str]:
    """The index's kinds for ``categories`` (each a category above or a
    kind itself), in order, each once. A name that is neither is passed on
    as it is, so the search still says it found nothing."""
    out: List[str] = []
    for c in categories or ():
        key = str(c or "").strip().lower()
        if not key:
            continue
        for k in CATEGORIES.get(key, (key,)):
            if k not in out:
                out.append(k)
    return out
