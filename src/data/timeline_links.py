"""The project's timeline ties the subprojects together (piece J.8;
subprojects.md, *The project's timeline*).

World ▸ History & Timeline is the project's timeline
(``WorldBuilding.historical_events``). An event on it can be **connected**
to the subprojects it appears in, and to the plot events and subplots in
them. The connections are kept in ``<project>.subprojects.json`` under
``"timeline"`` (``subproject_store``; written only once a connection is
made), by the timeline event's id::

    "timeline": {
      "<historical event id>": [
        {"scope": "a1b2c3d4"},
        {"scope": "main", "event": "<plot event id>"},
        {"scope": "e5f6a7b8", "subplot": "<subplot id>"}
      ]
    }

A scope is a subproject's key (``"main"`` for the first). A connection to
a plot item is kept under the item's **owner**: a linked item (J.7) is
its owner's, and so is an item of a sharing subproject's plot (the
first's). Nothing is added inside ``worldbuilding``; nothing here writes
a plot or a timeline event.

A connection naming a subproject, a plot item or a timeline event that is
gone is **kept** in the file and not given out (``here`` is False), so it
comes back if what it names does.

``for_model(project, scope)`` gives a subproject's connected events for a
model's context (J.10), in date order. A ``HistoricalEvent`` holds no
private field; a key figure is given by name only (the rule of G.19).

Reading changes nothing and is safe in a background thread (the file is
read once per change on disk). No Qt.
"""

from __future__ import annotations

import copy
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from src.data import subproject_store as store

KEY = "timeline"
MAIN = "main"
WHOLE, EVENT, SUBPLOT = "subproject", "event", "subplot"
ITEM_KINDS = (EVENT, SUBPLOT)

_LOCK = threading.Lock()
_CACHE: Dict[str, Tuple[Tuple[int, int, int], Dict[str, Any]]] = {}


def _key(scope: Any) -> str:
    return MAIN if scope in (None, "", MAIN) else str(scope)


def _scope(key: str) -> Optional[str]:
    return None if key == MAIN else key


# ── One connection ─────────────────────────────────────────────────────

@dataclass(frozen=True)
class Conn:
    """One connection of a timeline event."""
    scope: str                       # a scope key ("main" for the first)
    kind: str                        # WHOLE, EVENT or SUBPLOT
    item: str = ""                   # the plot event's or subplot's id
    here: bool = True                # False: what it names is gone (kept, not drawn)

    def entry(self) -> Dict[str, str]:
        out = {"scope": self.scope}
        if self.kind in ITEM_KINDS:
            out[self.kind] = self.item
        return out

    def same(self, other: "Conn") -> bool:
        return (self.scope, self.kind, self.item) == (other.scope, other.kind, other.item)


def conn(scope: Any, event: Optional[str] = None, subplot: Optional[str] = None) -> Conn:
    if event:
        return Conn(_key(scope), EVENT, str(event))
    if subplot:
        return Conn(_key(scope), SUBPLOT, str(subplot))
    return Conn(_key(scope), WHOLE)


def _from_entry(entry: Any) -> Optional[Conn]:
    if not isinstance(entry, dict) or not isinstance(entry.get("scope"), str):
        return None
    for kind in ITEM_KINDS:
        if isinstance(entry.get(kind), str) and entry[kind]:
            return Conn(entry["scope"], kind, entry[kind])
    if any(k in entry for k in ITEM_KINDS):
        return None                  # an item key of a shape this version cannot read: kept
    return Conn(entry["scope"], WHOLE)


# ── The stored key ─────────────────────────────────────────────────────

def _stamp(path: Path) -> Optional[Tuple[int, int, int]]:
    try:
        st = path.stat()
    except OSError:
        return None
    return (st.st_mtime_ns, st.st_size, st.st_ino)


def _stored(project: Any) -> Dict[str, Any]:
    """``"timeline"`` as stored ({} when none). Shared: never changed."""
    if project is None or not store.can_keep(project):
        return {}
    path = store.path(project)
    stamp = _stamp(path)
    if stamp is None:
        return {}
    with _LOCK:
        hit = _CACHE.get(str(path))
        if hit is not None and hit[0] == stamp:
            return hit[1]
    data = store.load(project)
    raw = data.get(KEY) if isinstance(data.get(KEY), dict) else {}
    with _LOCK:
        _CACHE[str(path)] = (stamp, raw)
    return raw


def _forget(project: Any) -> None:
    try:
        with _LOCK:
            _CACHE.pop(str(store.path(project)), None)
    except Exception:
        pass


def stored(project: Any) -> Optional[Dict[str, Any]]:
    """The whole ``"timeline"`` key as stored (None when absent), for Undo."""
    data = store.load(project) if store.can_keep(project) else {}
    return copy.deepcopy(data[KEY]) if isinstance(data.get(KEY), dict) else None


def restore(project: Any, before: Optional[Dict[str, Any]]) -> bool:
    """Undo: put ``"timeline"`` back as it was (None: absent). Every other
    key is kept."""
    def fn(data):
        if before is None:
            data.pop(KEY, None)
        else:
            data[KEY] = copy.deepcopy(before)
    ok = store.change(project, fn)
    _forget(project)
    return ok


def can_connect(project: Any) -> bool:
    """A saved project keeps connections; an unsaved one keeps none."""
    return store.can_keep(project)


# ── What is here ───────────────────────────────────────────────────────

def _present(project: Any, key: str) -> bool:
    if key == MAIN:
        return True
    try:
        return project.get_subproject(key) is not None
    except Exception:
        return False


def scopes(project: Any) -> List[Optional[str]]:
    """Every subproject, in the project's order (None: the first)."""
    out: List[Optional[str]] = [None]
    for sp in getattr(project, "subprojects", None) or []:
        out.append(sp.id)
    return out


def own_plot(project: Any, scope: Any) -> Any:
    """The plot a scope owns: the first's, or its own; None for one that
    shares (its items are the first's)."""
    from src.data import plot_links
    key = _key(scope)
    if not plot_links.has_own_plot(project, key):
        return None
    from src.models import plot_reading
    return plot_reading.own_plot(project, _scope(key))


def items_of(plot: Any, kind: str) -> List[Any]:
    if plot is None:
        return []
    if kind == EVENT:
        return list(getattr(getattr(plot, "freytag_pyramid", None), "events", None) or [])
    return list(getattr(plot, "subplots", None) or [])


def _item_ids(project: Any, key: str, kind: str) -> Set[str]:
    return {str(getattr(x, "id", "")) for x in items_of(own_plot(project, key), kind)}


def owner(project: Any, scope: Any, kind: str, item_id: str) -> str:
    """The key of the scope that owns ``item_id``, seen from ``scope``'s
    plot: its own items are ``scope``'s (the first's when it shares); a
    linked item is its owner's (``plot_links.owner_of``)."""
    from src.data import plot_links
    key = plot_links._reading_key(project, scope)
    if item_id in _item_ids(project, key, kind):
        return key
    try:
        from src.models import plot_reading
        whole = plot_reading.plot_for(project, _scope(key))
        for x in items_of(whole, kind):
            if getattr(x, "id", None) == item_id:
                return plot_links.owner_of(x) or key
    except Exception as e:                       # a reader never breaks on a link
        print(f"[timeline links] owner: {e}")
    return key


def _here(project: Any, c: Conn, extra: Optional[Dict[str, Set[str]]] = None) -> bool:
    if not _present(project, c.scope):
        return False
    if c.kind == WHOLE:
        return True
    if extra and c.item in extra.get(f"{c.scope}/{c.kind}", ()):
        return True
    return c.item in _item_ids(project, c.scope, c.kind)


def _events_of(project: Any, events: Optional[Iterable[Any]]) -> List[Any]:
    if events is not None:
        return list(events)
    wb = getattr(project, "worldbuilding", None)
    return list(getattr(wb, "historical_events", None) or [])


# ── Reading ────────────────────────────────────────────────────────────

def of_event(project: Any, event_id: str, extra: Optional[Dict[str, Set[str]]] = None,
             kept: bool = False) -> List[Conn]:
    """The timeline event's connections, as stored, each with ``here``.
    Only those whose subproject and item are here, unless ``kept``.
    ``extra``: ids to count as here ({"<scope>/<kind>": {ids}}: the Plot
    screen's items not yet read back into the plot)."""
    out: List[Conn] = []
    raw = _stored(project).get(str(event_id))
    if not isinstance(raw, list):
        return out
    for entry in raw:
        c = _from_entry(entry)
        if c is None:
            continue
        h = _here(project, c, extra)
        if h or kept:
            out.append(Conn(c.scope, c.kind, c.item, h))
    return out


def has_any(project: Any) -> bool:
    return bool(_stored(project))


def scopes_of(project: Any, event_id: str,
              extra: Optional[Dict[str, Set[str]]] = None) -> List[Optional[str]]:
    """The subprojects a timeline event appears in (here), in the project's
    order."""
    keys = {c.scope for c in of_event(project, event_id, extra)}
    return [s for s in scopes(project) if _key(s) in keys]


def for_scope(project: Any, scope: Any, events: Optional[Iterable[Any]] = None,
              extra: Optional[Dict[str, Set[str]]] = None) -> List[Any]:
    """The timeline events ``scope`` appears in (the whole subproject, or a
    plot event or subplot it owns), in the timeline's order. ``events``:
    the timeline's events (default: the project's)."""
    if not _stored(project):
        return []
    key = _key(scope)
    return [ev for ev in _events_of(project, events)
            if any(c.scope == key for c in of_event(project, getattr(ev, "id", ""), extra))]


def for_plot_item(project: Any, scope: Any, item_id: str, kind: str = EVENT,
                  events: Optional[Iterable[Any]] = None,
                  extra: Optional[Dict[str, Set[str]]] = None) -> List[Any]:
    """The timeline events a plot event (or subplot) is connected to, in
    the timeline's order. ``scope``: where it is seen (a linked item is
    looked up under its owner)."""
    if not _stored(project) or not item_id:
        return []
    want = Conn(owner(project, scope, kind, item_id), kind, str(item_id))
    return [ev for ev in _events_of(project, events)
            if any(c.same(want) for c in of_event(project, getattr(ev, "id", ""), extra))]


# ── Changing ───────────────────────────────────────────────────────────

def change_event(project: Any, event_id: str, add: Iterable[Conn] = (),
                 remove: Iterable[Conn] = ()) -> bool:
    """Add and take away connections of one timeline event in one write.
    An empty list takes the event's key away, and an empty ``"timeline"``
    goes too. Every entry this does not name (a gone one, an unknown shape)
    is kept. False when nothing changed or the project cannot keep it."""
    if not can_connect(project) or not event_id:
        return False
    add, remove = list(add), list(remove)
    eid = str(event_id)

    def fn(data):
        book = data.get(KEY)
        if book is None:
            book = {}
        if not isinstance(book, dict):
            return False
        raw = book.get(eid)
        if raw is None:
            raw = []
        if not isinstance(raw, list):
            return False
        changed = False
        for c in remove:
            kept = [e for e in raw if not ((_from_entry(e) is not None) and _from_entry(e).same(c))]
            if len(kept) != len(raw):
                raw[:] = kept
                changed = True
        for c in add:
            if not any(_from_entry(e) is not None and _from_entry(e).same(c) for e in raw):
                raw.append(c.entry())
                changed = True
        if not changed:
            return False
        if raw:
            book[eid] = raw
        else:
            book.pop(eid, None)
        if book:
            data[KEY] = book
        else:
            data.pop(KEY, None)
    ok = store.change(project, fn)
    _forget(project)
    return ok


def _normal(project: Any, scope: Any, event: Optional[str], subplot: Optional[str]) -> Conn:
    if event:
        return Conn(owner(project, scope, EVENT, str(event)), EVENT, str(event))
    if subplot:
        return Conn(owner(project, scope, SUBPLOT, str(subplot)), SUBPLOT, str(subplot))
    return Conn(_key(scope), WHOLE)


def connect(project: Any, event_id: str, scope: Any, event: Optional[str] = None,
            subplot: Optional[str] = None) -> bool:
    """Connect a timeline event to a subproject (no item), or to one of the
    plot events or subplots seen in its plot (kept under the item's owner)."""
    return change_event(project, event_id, add=[_normal(project, scope, event, subplot)])


def disconnect(project: Any, event_id: str, scope: Any, event: Optional[str] = None,
               subplot: Optional[str] = None) -> bool:
    """Take a connection away; nothing else is changed."""
    return change_event(project, event_id, remove=[_normal(project, scope, event, subplot)])


# ── Counting (deleting a timeline event) ───────────────────────────────

def counts(project: Any, event_id: str,
           extra: Optional[Dict[str, Set[str]]] = None) -> Dict[str, int]:
    """How many plot events, subplots and subprojects a timeline event is
    connected to (here)."""
    found = of_event(project, event_id, extra)
    return {"events": sum(1 for c in found if c.kind == EVENT),
            "subplots": sum(1 for c in found if c.kind == SUBPLOT),
            "subprojects": len({c.scope for c in found})}


# ── For a model (J.10) ─────────────────────────────────────────────────

def _date_order(events: List[Any]) -> List[Any]:
    indexed = list(enumerate(events))
    indexed.sort(key=lambda p: (getattr(p[1], "timestamp", None) is None,
                                getattr(p[1], "timestamp", None) or 0, p[0]))
    return [ev for _i, ev in indexed]


def _reading(project: Any, scope: Any) -> Set[Tuple[str, str, str]]:
    """(owner key, kind, id) of every item in the plot ``scope`` reads: its
    own (the first's when it shares) and what it links."""
    from src.data import plot_links
    from src.models import plot_reading
    key = plot_links._reading_key(project, scope)
    out: Set[Tuple[str, str, str]] = set()
    try:
        whole = plot_reading.plot_for(project, _scope(_key(scope)))
    except Exception as e:
        print(f"[timeline links] reading: {e}")
        return out
    for kind in ITEM_KINDS:
        for x in items_of(whole, kind):
            out.add((plot_links.owner_of(x) or key, kind, str(getattr(x, "id", ""))))
    return out


def for_model(project: Any, scope: Any, events: Optional[Iterable[Any]] = None
              ) -> List[Dict[str, Any]]:
    """The timeline events connected to ``scope`` (the subproject itself, or
    an item in the plot it reads, linked ones included), in date order
    (``timestamp``, then the order of the list). Each: name, date,
    description, consequences, location and key figures (names only),
    and the titles of the plot items it is connected to there."""
    if project is None or not _stored(project):
        return []
    key = _key(scope)
    reading = _reading(project, scope)
    titles: Dict[Tuple[str, str, str], str] = {}
    try:
        from src.models import plot_reading
        whole = plot_reading.plot_for(project, _scope(key))
        from src.data import plot_links
        rkey = plot_links._reading_key(project, scope)
        for kind in ITEM_KINDS:
            for x in items_of(whole, kind):
                titles[(plot_links.owner_of(x) or rkey, kind, str(x.id))] = \
                    getattr(x, "title", "") or ""
    except Exception:
        pass
    out: List[Dict[str, Any]] = []
    for ev in _date_order(_events_of(project, events)):
        found = of_event(project, getattr(ev, "id", ""))
        mine = [c for c in found if c.scope == key and c.kind == WHOLE] + \
               [c for c in found if c.kind in ITEM_KINDS and (c.scope, c.kind, c.item) in reading]
        if not mine:
            continue
        items = [titles.get((c.scope, c.kind, c.item), "") for c in mine if c.kind in ITEM_KINDS]
        out.append({
            "name": getattr(ev, "name", "") or "",
            "date": getattr(ev, "date", "") or "",
            "description": getattr(ev, "description", "") or "",
            "consequences": getattr(ev, "consequences", "") or "",
            "location": getattr(ev, "location", None) or "",
            "key_figures": [str(n) for n in (getattr(ev, "key_figures", None) or [])],
            "plot_items": [t for t in items if t],
        })
    return out


def summary(data: Dict[str, Any]) -> str:
    """For the safety check: counts only, no names."""
    book = data.get(KEY) if isinstance(data, dict) else None
    if not isinstance(book, dict):
        return ""
    n = sum(len(v) for v in book.values() if isinstance(v, list))
    return f"{n} timeline connection(s) on {len(book)} event(s)"
