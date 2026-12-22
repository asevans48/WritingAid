"""S.20 (21 Dec): the world check told the world as of the part (PC.13 (a);
``docs/publishing/pieces/371-…``, ``points_of_change.md``).

The chat, drafts and the critique are told each world element as it is at
the part they work on (``world_as_of_context``, PC.13). The world check was
not: it sent the World screen as it is, so a check of chapter 3 could call a
change made in chapter 9 a contradiction. Here each element the check asks
about is given the same "As of <point>: what changed" lines, for the last
point of change placed at or before the part being checked:

* **only with both on**: the switch ``world_check_as_of`` in
  ``prompt_mends`` (in ``OFF`` until S.23 measures it) and the task
  ``"world_check"`` in ``world_as_of_context.ON`` (``False`` until then);
* **one part**: a check of one part (the open chapter) has a point; a check
  of the whole work has none, and is sent as before;
* **nothing read, nothing changed** when there is no record or no point
  before the part: the request is byte for byte today's. The changes file and
  the project are only read;
* **inside the element's own room**: the lines take at most half of the room
  its summary has (``canon_index``'s 350 characters), the latest kept first,
  and the summary is cut to the rest, so no element is sent longer than its
  room allows (nothing added to ``fits_baseline.json``);
* **private stays private**: the project's private values are taken out of
  the whole element as sent, the lines with it, as the search does (PC.13 (b));
* **the screen is untouched**: the finding keeps the World screen's record
  (``item["record"]``); only what is sent (``item["sent_record"]``) has the
  lines.

No Qt here.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Tuple

SWITCH = "world_check_as_of"
TASK = "world_check"
#: An element's summary's own room (``canon_index._summarize``'s ``max_chars``).
ROOM = 350

Key = Tuple[str, str]                           # (the check's category, the name in lower case)


def on() -> bool:
    from src.ai import prompt_mends
    from src.ai import world_as_of_context as wac
    return prompt_mends.on(SWITCH) and bool(wac.ON.get(TASK))


def part(chapters: Iterable[Any]) -> Optional[str]:
    """The part being checked: the one chapter, else None (the whole work)."""
    from src.ai import world_as_of_context as wac
    return wac.part_of(None, [str(getattr(c, "id", "") or "") for c in chapters or []])


def _keys(project: Any) -> Dict[Tuple[str, str], Key]:
    """``(section, id)`` → the check's ``(category, name)`` for every top-level
    world element with an id."""
    from src.ai import canon_index as ci
    from src.data import world_changes as wc
    wb = getattr(project, "worldbuilding", None)
    sections = {s for s, _w in wc.sections()}
    out: Dict[Tuple[str, str], Key] = {}
    for field, category in ci._WORLD_CATEGORIES.items():          # noqa: SLF001
        if field not in sections:
            continue
        for obj in getattr(wb, field, None) or []:
            name, eid = ci._entity_name(obj), str(getattr(obj, "id", "") or "")  # noqa: SLF001
            if name and eid:
                out.setdefault((field, eid), (category, name.lower()))
    return out


def lines(project: Any, chapters: Iterable[Any]) -> Dict[Key, List[str]]:
    """``{(category, name): "As of …" lines}`` for the part checked; empty,
    and nothing read, unless both are on and one part is checked."""
    if project is None or not on():
        return {}
    at = part(chapters)
    if not at:
        return {}
    from src.ai import world_as_of_context as wac
    by_section = wac.lines_for(project, TASK, at, sections=True)
    if not by_section:
        return {}
    keys = _keys(project)
    return {keys[k]: v for k, v in by_section.items() if k in keys and v}


def give(project: Any, item: Dict[str, Any], entity: Any, asof: Dict[Key, List[str]]) -> None:
    """``item["sent_record"]``: the element as of the part, in its own room,
    with the project's private values taken out; nothing when it has no
    change up to the part."""
    if getattr(entity, "parent", ""):
        return
    got = asof.get((getattr(entity, "category", ""), (entity.name or "").lower()))
    if not got:
        return
    from src.ai import privacy
    from src.ai import world_as_of_context as wac
    extra = wac.within(got, ROOM // 2)
    if not extra:
        return
    limit = max(ROOM - len(wac.extend("", extra)), ROOM // 2)
    summary = entity.summary or ""
    if len(summary) > limit:
        summary = summary[:limit - 1].rstrip() + "…"
    sent = wac.extend(f"{entity.label}\n{summary}", extra)
    item["sent_record"] = privacy.redact(sent, privacy.terms(project))
