"""Points of change: the defining events the writer marks (piece PC.5;
points_of_change.md, *The point of change*).

A point of change is **an event on one of the two timelines the app
already has**, marked: a plot event of a subproject (Plot ▸ Timeline) or a
world event (World ▸ History & Timeline). There is no list of points of
its own (R4): only the marks, kept in ``<project>.changes.json``
(``change_store``)::

    "points":   {"plot:main:ev12": {"part": "ch9"}, "world:he4": {}},
    "unmarked": {"plot:main:ev3": {"part": "ch2"}}

A point's id names what it marks: ``plot:<scope>:<event id>`` (the scope
key of the plot that owns the event: ``"main"`` for the first subproject,
else its id) or ``world:<event id>``. Unmarking moves the entry to
``"unmarked"``, so marking again brings back its part and anything later
pieces keep there. A point whose event is deleted stays in the file and is
given out by nothing but ``gone``. Every key of an entry this version
does not know is kept.

``in_order(project, scope)`` gives a subproject's points in story order:
**The start** first; then by act, the order inside the act (stage, then
``sort_order``, as the plot's Timeline draws them), then the part's place
when two share a slot; a world event at the plot event it is placed at
(J.8's ``timeline_links``); the points in an act the story no longer has
(S.6 (a)); then the world events not placed in the story yet, by date.

Reading changes nothing and is safe in a background thread. No Qt.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, replace
from typing import Any, Dict, List, Optional, Tuple

from src.data import change_store as store

MAIN = "main"
START = "start"
PLOT, WORLD = "plot", "world"
POINTS, UNMARKED = "points", "unmarked"
LOOSE = ""                  # all_in_order: world events placed in no subproject yet

# The groups of ``in_order``, in the order they come.
G_START, G_ACT, G_TAKEN_OUT, G_NOT_PLACED = "start", "act", "taken_out", "not_placed"

_STAGES = {"exposition": 0, "rising_action": 1, "climax": 2,
           "falling_action": 3, "resolution": 4}     # plot_timeline._stage_order


def _key(scope: Any) -> str:
    return MAIN if scope in (None, "", MAIN) else str(scope)


def _scope(key: str) -> Optional[str]:
    return None if key == MAIN else key


# ── Ids ────────────────────────────────────────────────────────────────

def plot_id(scope: Any, event_id: str) -> str:
    """The id of a plot event's point (``scope``: the plot's owner)."""
    return f"{PLOT}:{_key(scope)}:{event_id}"


def world_id(event_id: str) -> str:
    return f"{WORLD}:{event_id}"


def parse(point: str) -> Optional[Tuple[str, str, str]]:
    """(kind, scope key, event id); the scope key is "" for a world event;
    None for an id this version cannot read (kept, never given out)."""
    if not isinstance(point, str):
        return None
    if point == START:
        return (START, "", "")
    if point.startswith(PLOT + ":"):
        rest = point[len(PLOT) + 1:]
        key, sep, eid = rest.partition(":")
        return (PLOT, key, eid) if sep and key and eid else None
    if point.startswith(WORLD + ":"):
        eid = point[len(WORLD) + 1:]
        return (WORLD, "", eid) if eid else None
    return None


# ── One point ──────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Point:
    """A point of change as ``in_order`` gives it."""
    id: str
    kind: str                       # START, PLOT or WORLD
    scope: str = ""                 # the subproject it is listed under (a scope key)
    event: str = ""                 # the event's id
    title: str = ""                 # the event's title, or the world event's name
    group: str = G_ACT
    act: int = 0                    # a plot event's act; a placed world event's event's act
    part: str = ""                  # the part (chapter id) it is placed in, if any
    date: str = ""                  # a world event's date, as typed
    at: str = ""                    # a placed world event: the plot point's id it is at


START_POINT = Point(id=START, kind=START, group=G_START)


# ── The marks ──────────────────────────────────────────────────────────

def _book(data: Dict[str, Any], name: str) -> Dict[str, Any]:
    raw = data.get(name)
    return raw if isinstance(raw, dict) else {}


def marked(project: Any) -> Dict[str, Dict[str, Any]]:
    """Every marked point's entry, as stored (a copy), gone ones too."""
    return copy.deepcopy({k: (v if isinstance(v, dict) else {})
                          for k, v in _book(store.read(project), POINTS).items()})


def is_marked(project: Any, point: str) -> bool:
    return point in _book(store.read(project), POINTS)


def part_of(project: Any, point: str) -> Optional[str]:
    """The part a marked point is placed in, or None."""
    entry = _book(store.read(project), POINTS).get(point)
    part = entry.get("part") if isinstance(entry, dict) else None
    return part if isinstance(part, str) and part else None


def mark(project: Any, point: str, part: Optional[str] = None) -> bool:
    """Mark ``point``. One unmarked before comes back with its part and
    everything else it held; ``part`` (a chapter id), when given, places it
    in that part. False when nothing changed or it could not be written."""
    if parse(point) is None or point == START:
        return False

    def fn(data):
        points = data.get(POINTS, {})
        unmarked = data.get(UNMARKED, {})
        if not isinstance(points, dict) or not isinstance(unmarked, dict):
            return False                         # a shape this version cannot read: kept
        entry = points.get(point)
        if entry is None:
            entry = unmarked.pop(point, None)
            entry = dict(entry) if isinstance(entry, dict) else {}
        elif not isinstance(entry, dict):
            return False
        elif not part or entry.get("part") == part:
            return False                         # marked already, nothing new
        if part:
            entry["part"] = part
        points[point] = entry
        data[POINTS] = points
        if unmarked:
            data[UNMARKED] = unmarked
        else:
            data.pop(UNMARKED, None)
    return store.change(project, fn)


def unmark(project: Any, point: str) -> bool:
    """Unmark ``point``: its entry is kept under ``"unmarked"``, unshown."""
    def fn(data):
        points = data.get(POINTS)
        if not isinstance(points, dict) or point not in points:
            return False
        unmarked = data.get(UNMARKED, {})
        if not isinstance(unmarked, dict):
            return False
        entry = points.pop(point)
        unmarked[point] = entry if isinstance(entry, dict) else {}
        data[UNMARKED] = unmarked
        if points:
            data[POINTS] = points
        else:
            data.pop(POINTS, None)
    return store.change(project, fn)


def place_in_part(project: Any, point: str, chapter_id: Optional[str]) -> bool:
    """Place a marked point in a part (``None``: in no part)."""
    def fn(data):
        points = data.get(POINTS)
        entry = points.get(point) if isinstance(points, dict) else None
        if not isinstance(entry, dict):
            return False
        if chapter_id:
            if entry.get("part") == chapter_id:
                return False
            entry["part"] = chapter_id
        elif "part" in entry:
            entry.pop("part")
        else:
            return False
    return store.change(project, fn)


# ── What is here ───────────────────────────────────────────────────────

def _scopes(project: Any) -> List[Optional[str]]:
    out: List[Optional[str]] = [None]
    for sp in getattr(project, "subprojects", None) or []:
        out.append(sp.id)
    return out


def _world_events(project: Any) -> List[Any]:
    wb = getattr(project, "worldbuilding", None)
    return list(getattr(wb, "historical_events", None) or [])


def _plot_events(project: Any, scope: Any) -> Tuple[List[Tuple[str, Any]], int]:
    """(owner key, event) of every event the scope's whole plot shows (its
    own and what it links, J.7), and its number of acts."""
    from src.data import plot_links
    from src.models import plot_reading
    try:
        plot = plot_reading.plot_for(project, _scope(_key(scope)))
    except Exception as e:                       # a reader never breaks on a plot
        print(f"[change points] plot not read: {e}")
        return [], 1
    fp = getattr(plot, "freytag_pyramid", None)
    if fp is None:
        return [], 1
    try:
        reading = plot_links._reading_key(project, _scope(_key(scope)))
    except Exception:
        reading = _key(scope)
    out = [(plot_links.owner_of(ev) or reading, ev) for ev in (getattr(fp, "events", None) or [])]
    try:
        acts = max(1, int(getattr(fp, "num_acts", 1) or 1))
    except (TypeError, ValueError):
        acts = 1
    return out, acts


def _own(project: Any, scope: Any) -> bool:
    from src.data import plot_links
    try:
        return plot_links.has_own_plot(project, _scope(_key(scope)))
    except Exception:
        return _key(scope) == MAIN


def _parts(project: Any, scope: Any) -> Dict[str, int]:
    try:
        ms = project.get_manuscript_for(_scope(_key(scope)))
    except Exception:
        ms = None
    return {str(ch.id): i for i, ch in enumerate(getattr(ms, "chapters", None) or [])}


def _date_key(ev: Any, index: int) -> Tuple:
    from src.utils.timeline_checks import parse_date
    when = parse_date(getattr(ev, "date", "") or "")
    stamp = getattr(ev, "timestamp", None)
    return (when is None, when.sort_key() if when else (0, 0, 0),
            stamp is None, stamp or 0, index)


def _act(ev: Any) -> int:
    try:
        return max(1, int(getattr(ev, "act", 1) or 1))
    except (TypeError, ValueError):
        return 1


def in_order(project: Any, scope: Any = None, loose: bool = True) -> List[Point]:
    """``scope``'s points in story order, The start first (see the module).
    ``loose``: with the world events placed in no subproject at all (under
    "not placed yet"); ``all_in_order`` lists those once, on their own."""
    if project is None:
        return [START_POINT]
    key = _key(scope)
    points = _book(store.read(project), POINTS)
    out: List[Point] = [START_POINT]
    if not points:
        return out
    parts = _parts(project, key)
    events, acts = _plot_events(project, key)
    slots: Dict[Tuple[str, str], Tuple] = {}     # (owner, event id) → its sort key
    placed: List[Tuple[Tuple, Point]] = []
    for i, (owner, ev) in enumerate(events):
        pid = plot_id(owner, ev.id)
        entry = points.get(pid)
        part = entry.get("part") if isinstance(entry, dict) else None
        part = part if isinstance(part, str) else ""
        act = _act(ev)
        slot = (act, _STAGES.get(getattr(ev, "stage", ""), 1), getattr(ev, "sort_order", 0) or 0,
                parts.get(part, len(parts)) if part else len(parts) + 1, i)
        slots[(owner, str(ev.id))] = slot
        if pid not in points:
            continue
        placed.append(((slot, 0), Point(id=pid, kind=PLOT, scope=key, event=str(ev.id),
                                        title=getattr(ev, "title", "") or "",
                                        group=G_ACT if act <= acts else G_TAKEN_OUT,
                                        act=act, part=part)))
    not_placed: List[Tuple[Tuple, Point]] = []
    from src.data import timeline_links
    for i, ev in enumerate(_world_events(project)):
        wid = world_id(getattr(ev, "id", ""))
        if not getattr(ev, "id", "") or wid not in points:
            continue
        conns = timeline_links.of_event(project, ev.id)
        at = next(((c.scope, c.item) for c in conns
                   if c.kind == timeline_links.EVENT and (c.scope, c.item) in slots), None)
        base = dict(id=wid, kind=WORLD, scope=key, event=str(ev.id),
                    title=getattr(ev, "name", "") or "", date=getattr(ev, "date", "") or "")
        if at is not None:
            slot = slots[at]
            group = G_ACT if slot[0] <= acts else G_TAKEN_OUT
            placed.append(((slot, 1, i), Point(group=group, act=slot[0],
                                               at=plot_id(at[0], at[1]), **base)))
        elif any(c.scope == key for c in conns) or (loose and not conns):
            not_placed.append((_date_key(ev, i), Point(group=G_NOT_PLACED, **base)))
    placed.sort(key=lambda p: p[0])
    out += [p for _k, p in placed if p.group == G_ACT]
    out += [p for _k, p in placed if p.group == G_TAKEN_OUT]
    not_placed.sort(key=lambda p: p[0])
    out += [p for _k, p in not_placed]
    return out


def all_in_order(project: Any) -> List[Tuple[str, List[Point]]]:
    """Every subproject's own points (The start left out), as
    ``(scope key, points)``: in **Order in the series** when it is set, else
    in the list's order; a subproject that shares another's plot is not
    listed apart (its points are its owner's). Last, under ``LOOSE``, the
    world events placed in no subproject yet. Empty lists are left out."""
    if project is None:
        return []
    order: List[Optional[str]] = []
    try:
        from src.data import book_order
        order = list(book_order.order(project))
    except Exception:
        order = []
    scopes = order + [s for s in _scopes(project) if s not in order]
    out: List[Tuple[str, List[Point]]] = []
    for s in scopes:
        key = _key(s)
        if not _own(project, key):
            continue
        pts = [p for p in in_order(project, key, loose=False)[1:]
               if parse(p.at or p.id)[1] == key or (p.kind == WORLD and not p.at)]
        if pts:
            out.append((key, pts))
    loose = [p for p in in_order(project, MAIN, loose=True)[1:]
             if p.kind == WORLD and p.group == G_NOT_PLACED and not _connected(project, p.event)]
    if loose:
        out.append((LOOSE, [replace(p, scope=LOOSE) for p in loose]))
    return out


def _connected(project: Any, event_id: str) -> bool:
    from src.data import timeline_links
    return bool(timeline_links.of_event(project, event_id))


def scope_of(project: Any, point: str) -> str:
    """The subproject a point belongs to: a plot event's owner; a world
    event's first placing (at a plot event, else in a subproject); else the
    first subproject."""
    got = parse(point)
    if got is None or got[0] == START:
        return MAIN
    if got[0] == PLOT:
        return got[1]
    from src.data import timeline_links
    conns = timeline_links.of_event(project, got[2])
    for c in conns:
        if c.kind == timeline_links.EVENT:
            return c.scope
    return conns[0].scope if conns else MAIN


def up_to(project: Any, point: str, scope: Any = None) -> List[Point]:
    """The points at or before ``point`` in its subproject's order (or in
    ``scope``'s), The start first. Only The start for The start, or for a
    point that is not given out (unmarked, its event gone)."""
    if point == START:
        return [START_POINT]
    key = _key(scope) if scope is not None else scope_of(project, point)
    pts = in_order(project, key)
    for i, p in enumerate(pts):
        if p.id == point:
            return pts[:i + 1]
    return [START_POINT]


def gone(project: Any) -> List[str]:
    """The marked points whose event (or subproject) is no longer here:
    kept in the file and given out by nothing else, for the sweep."""
    from src.data import timeline_links
    world = {str(getattr(ev, "id", "")) for ev in _world_events(project)}
    have = {_key(s) for s in _scopes(project)}
    out: List[str] = []
    for pid in _book(store.read(project), POINTS):
        got = parse(pid)
        if got is None:
            continue
        if got[0] == WORLD:
            if got[2] not in world:
                out.append(pid)
        elif got[1] not in have or got[2] not in timeline_links._item_ids(   # noqa: SLF001
                project, got[1], timeline_links.EVENT):
            out.append(pid)
    return out


# ── Add a project as a subproject (J.12) ───────────────────────────────

def renamer(scope_map: Dict[str, str], plot_maps: Dict[str, Dict[str, str]],
            world_ids: Dict[str, str]):
    """``rename(point id)`` → the point's id in the open project after an
    add, or None when what it marks was not brought."""
    def rename(pid: str) -> Optional[str]:
        got = parse(pid)
        if got is None or got[0] == START:
            return None
        if got[0] == PLOT:
            if got[1] not in scope_map:
                return None
            m = plot_maps.get(got[1], plot_maps.get(MAIN, {}))
            return plot_id(scope_map[got[1]], m.get(got[2], got[2]))
        return world_id(world_ids[got[2]]) if got[2] in world_ids else None
    return rename


def carry_added(target: Any, source_data: Dict[str, Any], scope_map: Dict[str, str],
                plot_maps: Dict[str, Dict[str, str]], chapter_ids: Dict[str, str],
                world_ids: Dict[str, str]) -> Optional[List[str]]:
    """The other project's marks, renamed into the open project: a plot
    point to the new subproject and the event's new id, its part to the
    part's new id; a world point only when its event was added. Returns the
    ids written ([] when there was nothing to bring), None when the file
    could not be written."""
    rename = renamer(scope_map, plot_maps, world_ids)

    def fix(entry: Any) -> Dict[str, Any]:
        e = copy.deepcopy(entry) if isinstance(entry, dict) else {}
        if isinstance(e.get("part"), str) and e["part"]:
            if e["part"] in chapter_ids:
                e["part"] = chapter_ids[e["part"]]
            else:
                e.pop("part")
        return e

    brought: Dict[str, Dict[str, Dict[str, Any]]] = {}
    for book in (POINTS, UNMARKED):
        raw = source_data.get(book) if isinstance(source_data, dict) else None
        for pid, entry in (raw.items() if isinstance(raw, dict) else ()):
            new = rename(pid)
            if new:
                brought.setdefault(book, {})[new] = fix(entry)
    if not brought:
        return []
    written: List[str] = []

    def fn(data):
        for book, entries in brought.items():
            have = data.get(book, {})
            if not isinstance(have, dict):
                return False
            for pid, entry in entries.items():
                if pid not in have and pid not in _book(data, POINTS):
                    have[pid] = entry
                    written.append(pid)
            if have:
                data[book] = have
        if not written:
            return False
    if not store.change(target, fn):
        return [] if not written else None
    return written


def take_out_added(target: Any, ids: List[str]) -> bool:
    """Undo of an add: take out the marks it brought, nothing else."""
    if not ids:
        return False
    drop = set(ids)

    def fn(data):
        changed = False
        for book in (POINTS, UNMARKED):
            have = data.get(book)
            if isinstance(have, dict):
                for pid in [k for k in have if k in drop]:
                    have.pop(pid)
                    changed = True
                if not have:
                    data.pop(book, None)
        return changed or False
    return store.change(target, fn)
