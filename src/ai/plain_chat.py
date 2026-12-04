"""The chat with no model: answers from the project itself (piece A.8).

Rule 1: every feature works with no model. Before A.8 the chat said "No
API key configured …" (or "AI features are disabled") and nothing else.
Now, with no model, or with AI switched off, :func:`answer` looks at the
message and answers from the project, without guessing:

| The message | The answer |
|---|---|
| a chapter by number ("chapter 3", "Ch 3") | that chapter's synopsis, plan, opening and close |
| a character, place, faction … named in it | that element's full entry |
| "find", "search", "where" with a phrase (quoted, or after the word) | every place the phrase appears in the manuscript |
| "chapters", "outline", "map", "the book" | the manuscript map |
| anything else | what the chat can do without a model, and how to set one up |

The tools are the chat's own lookups (``project_lookup``,
``manuscript_tools``), so private values are taken out as there (A.5).
Every answer begins with one line saying it comes from the project, not
a model. No Qt here.
"""

from __future__ import annotations

import re
from typing import Any, List, Optional

LEAD = "No model is answering ({why}), so this comes from the project itself:"
HELP = """Without a model I can still:
- show a chapter: "chapter 3"
- show a character, place or faction by name: "Mara", "the Salt Court"
- find a phrase in the manuscript: find "the brass key", or where is the lighthouse mentioned
- list the chapters: "chapters" or "outline"

To get answers from a model, choose one in Settings ▸ Models (a model on this computer works with no internet)."""

_FIND = re.compile(r"\b(?:find|search(?: for)?|where (?:is|are|does|do|did)|mentions? of)\b\s*"
                   r"(?:[\"“'‘](?P<q>[^\"”'’]{2,80})[\"”'’]|(?P<rest>[^?.!]{2,80}))", re.I)
_CHAPTER = re.compile(r"\b(?:ch(?:apter)?\.?)\s*(\d{1,3})\b", re.I)
_MAP = re.compile(r"\b(chapters|outline|map|the book|table of contents|contents)\b", re.I)


def _names(project: Any) -> List[tuple]:
    """(name, lookup tool, params) for every named element, longest first."""
    out = []
    for c in getattr(project, "characters", None) or []:
        if getattr(c, "name", ""):
            out.append((c.name, "lookup_character", {"name": c.name}))
    wb = getattr(project, "worldbuilding", None)
    for field, cat in (("places", "places"), ("factions", "factions"), ("cultures", "cultures"),
                       ("myths", "myths"), ("technologies", "technologies"),
                       ("flora", "flora"), ("fauna", "fauna"),
                       ("historical_events", "historical_events")):
        for it in getattr(wb, field, None) or []:
            name = getattr(it, "name", "") or ""
            if name:
                out.append((name, "lookup_worldbuilding", {"category": cat, "query": name}))
    return sorted(out, key=lambda x: len(x[0]), reverse=True)


def _run(tool: str, params: dict, project: Any) -> str:
    from src.ai import project_lookup
    got = project_lookup.dispatch_lookups([{"tool": tool, "params": params}], project)
    return got[0]["result"] if got else ""


def _clean_query(q: str) -> str:
    q = re.sub(r"^(?:the (?:phrase|word|words)\s+)", "", q.strip(), flags=re.I)
    q = re.sub(r"\s+(?:mentioned|appear|appears|in the (?:book|manuscript|story))\s*$", "", q,
               flags=re.I)
    return q.strip(" \"'“”‘’")


def answer(message: str, project: Any, why: str = "none is set up") -> str:
    """The chat's reply with no model (never raises)."""
    lead = LEAD.format(why=why)
    try:
        if project is None:
            return f"{lead}\n\nNo project is open.\n\n{HELP}"
        text = message or ""
        m = _FIND.search(text)
        if m:
            q = _clean_query(m.group("q") or m.group("rest") or "")
            if len(q) >= 2:
                return f"{lead}\n\n{_run('find_in_manuscript', {'query': q}, project)}"
        m = _CHAPTER.search(text)
        if m:
            return f"{lead}\n\n{_run('lookup_chapter', {'ref': m.group(1)}, project)}"
        low = text.lower()
        for name, tool, params in _names(project):
            if len(name) >= 3 and re.search(rf"(?<!\w){re.escape(name.lower())}(?!\w)", low):
                return f"{lead}\n\n{_run(tool, params, project)}"
        if _MAP.search(text):
            return f"{lead}\n\n{_run('manuscript_map', {}, project)}"
        return f"{lead}\n\n{HELP}"
    except Exception as e:
        return f"{lead}\n\nThat could not be read from the project ({type(e).__name__}).\n\n{HELP}"


def why_none(ai_off: bool) -> str:
    return "AI is switched off in Settings" if ai_off else "none is set up"


def register() -> None:
    """The chat's plain result in the adapter (A.4's ``register_plain``)."""
    from src.ai import adapter
    adapter.register_plain("general", answer)
    adapter.register_plain("plot", answer)
    adapter.register_plain("worldbuilding", answer)


register()
