"""The model's tools for a passage (A.45, 5 Dec). No Qt.

Two lookups, read only, in group ``revision`` (documented with the
revision's tools, run in the lookup round, their results redacted there):

* ``passage_in_hand``: the passage the writer is working on (A.42), its
  label, the text just before and after it, and any kept critique note
  that touches it;
* ``find_passage``: ``{"quote": "…"}`` or ``{"about": "…"}`` → up to three
  places in the open chapter, by ``passage_ref``, with their first words.
  It never returns words that are not in the chapter. A place found here
  is not taken as the passage in hand: the writer's own message or yes
  does that.

The chat's worker runs on its own thread, so it never reads the editor:
``remember`` keeps what the window gave the message (the open chapter's
text and the passage in hand), set where the context is built
(``passage_hand.add_to``).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.ai import passage_ref as pr

TOOLS = ("passage_in_hand", "find_passage")
AROUND = 300                       # characters of the text before and after shown

_SEEN: Dict[str, Dict[str, Any]] = {}


def _key(project: Any) -> str:
    return str(getattr(project, "project_path", "") or id(project))


def remember(project: Any, chapter: Any, text: str, passage: Optional[Dict[str, Any]],
             label: str = "") -> None:
    """What this message's chat may read: the open chapter and the passage
    in hand (None when there is none). Called on the window's thread."""
    if project is None:
        return
    if chapter is None:
        _SEEN.pop(_key(project), None)
        return
    _SEEN[_key(project)] = {"chapter": chapter, "text": text or "",
                            "passage": dict(passage) if passage else None,
                            "title": getattr(chapter, "title", "") or "",
                            "label": label}


def forget(project: Any = None) -> None:
    if project is None:
        _SEEN.clear()
    else:
        _SEEN.pop(_key(project), None)


def _word(project: Any) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(project, "chapter")
    except Exception:                                       # noqa: BLE001
        return "chapter"


def _notes_on(project: Any, chapter: Any, text: str, start: int, end: int) -> List[str]:
    from src.ai import revise_notes as rn, revise_tools
    try:
        notes, _s = revise_tools.notes_for(project, chapter)
    except Exception:                                       # noqa: BLE001
        return []
    out = []
    for n in rn.order(notes):
        if n.state in ("refused", "left") or not n.quote:
            continue
        n = rn.Note.from_dict(n.to_dict())
        rn.locate(n, text)
        if n.located and n.start < end and n.end > start:
            line = f"- [{n.weight}] {n.problem}"
            if n.fix and n.fix != n.problem:
                line += f" (fix: {n.fix})"
            if n.by == "model":
                line += " (a model's reading)"
            out.append(line)
    return out


def handle_passage_in_hand(params: Dict[str, Any], project: Any, rag_search: Any = None) -> str:
    seen = _SEEN.get(_key(project)) if project is not None else None
    if not seen or not seen.get("passage"):
        return ("(passage_in_hand: no passage is in hand: the writer has not pointed at one. "
                "Use find_passage, or ask which passage they mean.)")
    p = seen["passage"]
    w = _word(project)
    lines = [f"THE PASSAGE IN HAND: {p.get('label', '')} of the {w} “{seen['title']}”:",
             p.get("text", "")]
    if p.get("before"):
        lines += ["", "JUST BEFORE IT (not part of it): …" + p["before"][-AROUND:]]
    if p.get("after"):
        lines += ["", "JUST AFTER IT (not part of it): " + p["after"][:AROUND] + "…"]
    start, end = int(p.get("start", -1)), int(p.get("end", -1))
    notes = _notes_on(project, seen["chapter"], seen["text"], start, end) if start >= 0 else []
    if notes:
        lines += ["", "KEPT CRITIQUE NOTES THAT TOUCH IT:"] + notes
    return "\n".join(lines)


def handle_find_passage(params: Dict[str, Any], project: Any, rag_search: Any = None) -> str:
    seen = _SEEN.get(_key(project)) if project is not None else None
    w = _word(project)
    if not seen or not seen.get("text"):
        return f"(find_passage: no {w} is open; the writer must open one first)"
    quote = str(params.get("quote") or "").strip()
    about = str(params.get("about") or params.get("query") or "").strip()
    if not quote and not about:
        return ('(find_passage: give {"quote": "exact words"} or {"about": "what happens '
                'there"})')
    text = seen["text"]
    message = f"“{quote}”" if quote else f"the part where {about}"
    ref = pr.resolve(message, text, project=project, chapter=seen["chapter"])
    places = [ref] if ref.found and ref.sure else list(ref.choices[:pr.CHOICES])
    places = [r for r in places if r.text and r.text in text]   # never words not in the text
    if not places:
        why = f" ({ref.why})" if ref.why else ""
        return f"(find_passage: no place in the {w} matches{why})"
    lines = [f"PLACES IN THE {w.upper()} “{seen['title']}”"
             + (" (one, sure):" if len(places) == 1 and ref.sure else
                f" ({len(places)}; not sure which: name the one you mean to the writer):")]
    for i, r in enumerate(places, 1):
        lines.append(f"{i}. {r.label}: “{r.first_words(12)}” ({r.words} words)")
    lines.append("A place found here is not the passage in hand until the writer says so.")
    return "\n".join(lines)


HANDLERS = {"passage_in_hand": handle_passage_in_hand, "find_passage": handle_find_passage}

_FULL = {
    "passage_in_hand": "the passage the writer is working on: its words, its label (a "
                       "paragraph, a scene, their selection), the text just before and after, "
                       "and any kept critique note that touches it. Reads only.",
    "find_passage": "finds a passage of the open chapter from {\"quote\": exact words} or "
                    "{\"about\": what happens there}: up to three places with their first "
                    "words. Reads only; a place found is not the passage in hand until the "
                    "writer says so.",
}


def _register() -> None:
    from src.ai import tool_registry
    from src.ai.tool_registry import Tool
    rows = [("passage_in_hand", {}, "the passage the writer is working on"),
            ("find_passage", {"quote": "exact words"}, "up to three places in the open "
                                                      "chapter")]
    for name, example, short in rows:
        tool_registry.register(Tool(name=name, example=example, short=short,
                                    handler=HANDLERS[name], reads_only=True, group="revision",
                                    full=_FULL[name]))


_register()
