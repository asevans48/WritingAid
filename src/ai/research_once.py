"""Write mode's research pass, once per beat (piece A.11, 4 Dec).

Before A.11 the ResearchAgent made a model request on every Write mode
turn, with the writer's message as "the writing request", so "proceed"
and "looks good" each cost a request and a brief about nothing.

The main window puts a cache and a key (the chapter and the beat) in the
worker's context; the worker asks :func:`wanted` before researching,
uses :func:`cached` when the beat has a brief already, and :func:`keep`
stores a new one. No Qt.
"""

from __future__ import annotations

from typing import Any, Dict


def _key(ctx: Dict[str, Any]):
    return ctx.get("_research_key")


def cached(ctx: Dict[str, Any]) -> str:
    cache = ctx.get("_research_cache")
    key = _key(ctx)
    if not isinstance(cache, dict) or key is None:
        return ""
    return cache.get(key, "") or ""


def wanted(ctx: Dict[str, Any], message: str) -> bool:
    """Whether to make a new brief: not when this beat has one, and not
    for a bare "go ahead" or "yes"."""
    from src.ai import go_ahead
    if cached(ctx):
        return False
    if go_ahead.is_go_ahead(message) or go_ahead.is_approval(message):
        return False
    return bool((message or "").strip())


def keep(ctx: Dict[str, Any], brief: str) -> None:
    cache = ctx.get("_research_cache")
    key = _key(ctx)
    if isinstance(cache, dict) and key is not None and brief:
        cache[key] = brief
