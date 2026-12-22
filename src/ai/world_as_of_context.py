"""The world as of the part, for a model (piece PC.13; points_of_change.md,
*Models*; right_context.md).

When a project has a world record (PC.7) and a model works on a part, a
world element the search gives it (``retrieval.gather``, the one way in) is
sent **as of the last point of change placed at or before that part**: its
text as the index holds it (the World screen's entry, the world at the
start), and under it one line for each change up to that point, "As of The
fire: Status, ruined; Description, ash" ("Not yet in the story here" /
"Gone from the story here" when it appears later or is gone). So a draft of
chapter 12 knows the bridge fell in chapter 9.

* **Nothing longer than it needs:** the element, plus one short line a
  change; the request's budget decides as today (nothing added to
  ``fits_baseline.json``).
* **No record, no change:** an element with no change up to the point, a
  project with no ``"world"`` in its changes file, a task that is off, and a
  request that names no part are sent exactly as before, byte for byte.
* **Private stays private:** the lines hold the element's own fields and
  the record's note (the writer's words about their world, not a private
  field); the search takes the project's private values out of the whole
  item after, as for every item.
* **On only where answers are no worse** (``ON``), as measured in PC.13's
  Outcome (``scripts/measure_world_as_of.py``).

Reading changes nothing and is safe in a background thread. No Qt.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Tuple

#: The search's tasks that send an element as of the part. Set by PC.13's
#: measurement (its Outcome has the figures): a task is on only where the
#: answers were no worse with it on every model measured.
ON: Dict[str, bool] = {
    # PC.13, 21 Dec: no worse with the lines on the box (fast), Gemma 4 and
    # Qwen 2.5 7B, two rounds each (docs/publishing/tier_runs/2026-12-21-world-as-of-*.json).
    "chat": True, "beat": True, "critique": True,
    # S.20 (21 Dec, PC.13 (a)): the world check, with the switch
    # ``world_check_as_of`` in ``prompt_mends``. S.23 (21 Dec): on; right
    # verdicts of 4, without and with: the box (fast) 0, 0, 0 and 2, 2, 2,
    # Gemma 4 0, 0 and 4, 4 (tier_runs/2026-12-21-world-as-of-*-s23.json).
    "world_check": True,
}

#: The search's kinds of item (``source_type``) → the world's sections.
SECTION_OF_KIND: Dict[str, str] = {
    "faction": "factions", "place": "places", "technology": "technologies",
    "culture": "cultures", "historical_event": "historical_events", "flora": "flora",
    "fauna": "fauna", "myth": "myths", "star_system": "star_systems", "military": "armies",
    "economy": "economies", "political_system": "political_systems",
    "magic_system": "magic_systems",
}

AS_OF = "As of {point}: {what}"
NOT_YET = "Not yet in the story here."
GONE = "Gone from the story here."
_NOTE_MAX = 160


def _book(project: Any) -> Dict[str, Any]:
    from src.data import change_store
    raw = change_store.read(project).get("world")
    return raw if isinstance(raw, dict) else {}


def _value(v: Any) -> str:
    if hasattr(v, "value"):
        v = v.value
    if isinstance(v, bool):
        return "yes" if v else "no"
    text = " ".join(str(v).split()) if v not in (None, "") else "(empty)"
    return text if len(text) <= _NOTE_MAX else text[:_NOTE_MAX - 1] + "…"


def _point_name(p: Any) -> str:
    title = (getattr(p, "title", "") or "").strip() or "a point of change"
    return title


def change_text(entry: Dict[str, Any]) -> str:
    """"Status, ruined; Description, ash" (the note when no field changes)."""
    parts = [f"{str(k).replace('_', ' ').strip().capitalize()}, {_value(v)}"
             for k, v in (entry.get("fields") or {}).items()]
    if entry.get("appears"):
        parts.append("appears here")
    if entry.get("gone"):
        parts.append("gone from here")
    note = " ".join(str(entry.get("note") or "").split())
    if note:
        parts.append(note if len(note) <= _NOTE_MAX else note[:_NOTE_MAX - 1] + "…")
    return "; ".join(parts)


def point_for_part(project: Any, chapter_id: str) -> Tuple[str, Any]:
    """The last point of change placed at or before the part (its id), and
    the part's subproject; ``("start", scope)`` when there is none."""
    from src.data import change_points as cp
    if project is None or not chapter_id:
        return cp.START, None
    try:
        scope, ch = project.find_chapter_with_scope(chapter_id)
    except Exception:
        scope, ch = None, None
    if ch is None:
        return cp.START, None
    key = cp._key(scope)                                        # noqa: SLF001
    where = cp._parts(project, key)                             # noqa: SLF001
    at = where.get(str(chapter_id))
    if at is None:
        return cp.START, scope
    last = cp.START
    for p in cp.in_order(project, key, loose=False)[1:]:
        part = p.part
        if not part and p.at:                                   # a world event at a plot event
            part = next((q.part for q in cp.in_order(project, key, loose=False)
                         if q.id == p.at), "")
        if part and part in where and where[part] <= at:
            last = p.id
    return last, scope


def for_part(project: Any, scope: Any, chapter_id: str) -> Dict[Tuple[str, str], List[str]]:
    """Every world element with a change up to the part's point, by
    ``(section, id)``: the lines to send under its text. Empty when the
    project has no world record or the part has no point before it. The
    part's own subproject decides the order (``scope`` is the search's, kept
    for the call's shape)."""
    if project is None or not chapter_id or not _book(project):
        return {}
    from src.data import change_points as cp
    from src.data import world_changes as wc
    point, part_scope = point_for_part(project, chapter_id)
    if point == cp.START:
        return {}
    out: Dict[Tuple[str, str], List[str]] = {}
    seen = set()
    for entries in _book(project).values():
        for e in entries if isinstance(entries, list) else []:
            if not isinstance(e, dict):
                continue
            key = (str(e.get("section", "")), str(e.get("id", "")))
            if key in seen or not all(key):
                continue
            seen.add(key)
            state = wc.state_as_of(project, key[0], key[1], point, part_scope)
            lines = [AS_OF.format(point=_point_name(p), what=change_text(entry))
                     for p, entry in state.changes if change_text(entry)]
            if state.status == wc.NOT_YET:
                lines.append(NOT_YET)
            elif state.status == wc.GONE:
                lines.append(GONE)
            if lines:
                out[key] = lines
    return out


def lines_for(project: Any, task: str, part: Optional[str],
              scope: Any = None, sections: bool = False) -> Dict[Tuple[str, str], List[str]]:
    """For the search: ``{(kind, id): lines}`` for ``task`` working on
    ``part``; empty (and nothing read) when the task is off or no part is
    named. ``sections``: keyed ``(section, id)`` as the world holds them, for
    a task that reads the world itself (S.20: the world check)."""
    if not ON.get(task) or not part or project is None:
        return {}
    try:
        by_section = for_part(project, scope, part)
    except Exception as e:                        # the search goes on as before
        print(f"[world as of] {e}")
        return {}
    if sections:
        return by_section
    kinds = {v: k for k, v in SECTION_OF_KIND.items()}
    return {(kinds[s], eid): lines for (s, eid), lines in by_section.items() if s in kinds}


def part_of(upto: Optional[str], held_chapters: Iterable[str] = ()) -> Optional[str]:
    """The part a request works on: ``upto``, else the one chapter it holds
    (the chat's open chapter)."""
    if upto:
        return upto
    held = [c for c in held_chapters if c]
    return held[0] if len(held) == 1 else None


def extend(text: str, lines: Optional[List[str]]) -> str:
    return text if not lines else text.rstrip() + "\n" + "\n".join(lines)


def within(lines: List[str], chars: int) -> List[str]:
    """The latest of ``lines`` that fit in ``chars`` (the last line, the
    element as it now is, is kept first; a line longer than the room is
    cut)."""
    out: List[str] = []
    used = 0
    for line in reversed(lines or []):
        size = len(line) + 1
        if used + size > chars:
            if not out and chars > 1:
                out.append(line[:chars - 2].rstrip() + "…")
            break
        out.append(line)
        used += size
    return list(reversed(out))
