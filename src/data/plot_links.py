"""Linked plots (piece J.7; subprojects.md, *Linked plots*).

A subproject with a plot of its own can **bring in** another subproject's
plot: all of it, or the events, subplots and promises the writer ticks.
A link is a reference, kept in ``<project>.subprojects.json`` under
``"plot_links"`` (``subproject_store``; written only once a link is
made)::

    "plot_links": {
      "a1b2c3d4": [
        {"from": "main", "all": true},
        {"from": "e5f6a7b8", "events": ["ev1"], "subplots": ["sp1"], "promises": ["pr1"]}
      ]
    }

Keys are scopes (``"main"`` for the first subproject). Nothing is copied:
what is linked is read from the owner's plot each time it is asked for
(``linked``), so it is always current, and nothing here ever writes to a
plot. A link brings the owner's **own** items only, never what the owner
links from a third (no chains, so no circles). An id the owner no longer
has is not given out and is counted (``gone``); its entry is kept. A link
from an owner that has been dropped is kept and reported as not here.

``with_linked(project, scope)`` is the one answer to "this subproject's
whole plot": its own items, then the linked ones, each a copy marked with
its owner (``owner_of``); with ``marked=True`` a linked item's title ends
"(from The Storm)", as a model is shown it. With no links it is the
subproject's own plot object, unchanged, so nothing differs for a project
that links nothing.

Reading changes nothing and is safe in a background thread (the file is
read once per change on disk). No Qt.
"""

from __future__ import annotations

import copy
import json
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from src.data import subproject_store as store

KEY = "plot_links"
MAIN = "main"
KINDS = ("events", "subplots", "promises")

_LOCK = threading.Lock()
_CACHE: Dict[str, Tuple[Tuple[int, int, int], Dict[str, Any]]] = {}


def _key(scope: Any) -> str:
    return MAIN if scope in (None, "", MAIN) else str(scope)


def _scope(key: str) -> Optional[str]:
    return None if key == MAIN else key


# ── Who may link what ──────────────────────────────────────────────────

def _present(project: Any, key: str) -> bool:
    if key == MAIN:
        return True
    try:
        return project.get_subproject(key) is not None
    except Exception:
        return False


def _state(project: Any, key: str) -> str:
    from src.models import subproject_plots as plots
    try:
        return plots.state(project, _scope(key))
    except Exception:
        return plots.FIRST if key == MAIN else plots.SHARES


def has_own_plot(project: Any, scope: Any) -> bool:
    """The first subproject, or one with a plot of its own."""
    from src.models import subproject_plots as plots
    key = _key(scope)
    return _present(project, key) and _state(project, key) in (plots.FIRST, plots.OWN)


def several(project: Any) -> bool:
    return bool(project is not None and getattr(project, "subprojects", None))


_NO_OWNER = object()


def why_not(project: Any, scope: Any, owner: Any = _NO_OWNER) -> str:
    """"" when ``scope`` may bring in (from ``owner``, if given), else why
    not: ``"one"`` (one subproject), ``"unsaved"``, ``"shares"`` (its plot
    is the first one's), ``"self"``, ``"owner"`` (the owner has no plot of
    its own, or is not in the project)."""
    if not several(project):
        return "one"
    if not store.can_keep(project):
        return "unsaved"
    if not has_own_plot(project, scope):
        return "shares"
    if owner is not _NO_OWNER:
        if _key(owner) == _key(scope):
            return "self"
        if not has_own_plot(project, owner):
            return "owner"
    return ""


def owners(project: Any, scope: Any) -> List[Optional[str]]:
    """The subprojects ``scope`` may bring a plot in from, in the project's
    order (None: the first): every other one with a plot of its own."""
    if project is None:
        return []
    out: List[Optional[str]] = []
    for key in [MAIN] + [sp.id for sp in getattr(project, "subprojects", []) or []]:
        if key != _key(scope) and has_own_plot(project, key):
            out.append(_scope(key))
    return out


# ── The stored links ───────────────────────────────────────────────────

def _stamp(path: Path) -> Optional[Tuple[int, int, int]]:
    try:
        st = path.stat()
    except OSError:
        return None
    return (st.st_mtime_ns, st.st_size, st.st_ino)


def _stored(project: Any) -> Dict[str, Any]:
    """``"plot_links"`` as stored ({} when none). Shared: never changed."""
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


def _entries(raw: Any) -> List[Dict[str, Any]]:
    return [e for e in raw if isinstance(e, dict) and isinstance(e.get("from"), str)] \
        if isinstance(raw, list) else []


def _ids(entry: Dict[str, Any], kind: str) -> List[str]:
    raw = entry.get(kind)
    return [str(i) for i in raw if isinstance(i, str)] if isinstance(raw, list) else []


def _reading_key(project: Any, scope: Any) -> str:
    """Whose links a scope's plot shows: a sharing subproject shows the
    first's plot, so the first's links."""
    from src.models import subproject_plots as plots
    key = _key(scope)
    if key != MAIN and _state(project, key) == plots.SHARES:
        return MAIN
    return key


def links(project: Any, scope: Any) -> List[Dict[str, Any]]:
    """``scope``'s link entries as stored (copies), in order."""
    return copy.deepcopy(_entries(_stored(project).get(_key(scope))))


def stored(project: Any) -> Optional[Dict[str, Any]]:
    """The whole ``"plot_links"`` key as stored (None when absent), for Undo."""
    data = store.load(project) if store.can_keep(project) else {}
    return copy.deepcopy(data[KEY]) if isinstance(data.get(KEY), dict) else None


def restore(project: Any, before: Optional[Dict[str, Any]]) -> bool:
    """Undo: put ``"plot_links"`` back as it was (None: absent). Every other
    key is kept."""
    def fn(data):
        if before is None:
            data.pop(KEY, None)
        else:
            data[KEY] = copy.deepcopy(before)
    ok = store.change(project, fn)
    _forget(project)
    return ok


def _change(project: Any, scope: Any, fn) -> bool:
    """Change ``scope``'s list of entries in place (``fn(list)``); an empty
    list takes its key away, and an empty ``"plot_links"`` goes too."""
    key = _key(scope)

    def outer(data):
        book = data.get(KEY)
        if book is None:
            book = {}
        if not isinstance(book, dict):
            return False
        raw = book.get(key)
        if raw is None:
            raw = []
        if not isinstance(raw, list):
            return False
        if fn(raw) is False:
            return False
        if raw:
            book[key] = raw
        else:
            book.pop(key, None)
        if book:
            data[KEY] = book
        else:
            data.pop(KEY, None)
    ok = store.change(project, outer)
    _forget(project)
    return ok


def _find(raw: List[Any], owner_key: str) -> Optional[Dict[str, Any]]:
    return next((e for e in raw if isinstance(e, dict) and e.get("from") == owner_key), None)


def link_all(project: Any, scope: Any, owner: Any) -> bool:
    """Bring in the whole of ``owner``'s plot. Refused (False) for a
    sharing subproject, itself, an owner with no plot of its own, an unsaved
    project or a project with one subproject."""
    if why_not(project, scope, owner):
        return False
    okey = _key(owner)

    def fn(raw):
        entry = _find(raw, okey)
        if entry is None:
            raw.append({"from": okey, "all": True})
            return True
        for kind in KINDS:
            entry.pop(kind, None)
        entry["all"] = True
    return _change(project, scope, fn)


def link_items(project: Any, scope: Any, owner: Any, events: Iterable[str] = (),
               subplots: Iterable[str] = (), promises: Iterable[str] = ()) -> bool:
    """Bring in the chosen parts of ``owner``'s plot (they replace what was
    chosen from it before; an all-link becomes these parts). Nothing chosen:
    the link from ``owner`` goes."""
    if why_not(project, scope, owner):
        return False
    okey = _key(owner)
    chosen = {"events": list(dict.fromkeys(events or ())),
              "subplots": list(dict.fromkeys(subplots or ())),
              "promises": list(dict.fromkeys(promises or ()))}
    if not any(chosen.values()):
        return unlink(project, scope, owner)

    def fn(raw):
        entry = _find(raw, okey)
        if entry is None:
            entry = {"from": okey}
            raw.append(entry)
        entry.pop("all", None)
        for kind in KINDS:
            if chosen[kind]:
                entry[kind] = chosen[kind]
            else:
                entry.pop(kind, None)
    return _change(project, scope, fn)


def unlink(project: Any, scope: Any, owner: Any, events: Optional[Iterable[str]] = None,
           subplots: Optional[Iterable[str]] = None,
           promises: Optional[Iterable[str]] = None) -> bool:
    """Remove a link; nothing is deleted from any plot. With no ids, the
    whole link from ``owner``; with ids, those items from a chosen-parts
    link (an all-link is taken away whole). True if anything changed."""
    okey = _key(owner)
    some = {k: set(v) for k, v in (("events", events), ("subplots", subplots),
                                   ("promises", promises)) if v is not None}

    def fn(raw):
        entry = _find(raw, okey)
        if entry is None:
            return False
        if not some or entry.get("all") is True:
            raw[:] = [e for e in raw if e is not entry]
            return True
        changed = False
        for kind, ids in some.items():
            have = entry.get(kind)
            if not isinstance(have, list):
                continue
            kept = [i for i in have if i not in ids]
            if len(kept) != len(have):
                changed = True
                if kept:
                    entry[kind] = kept
                else:
                    entry.pop(kind, None)
        if not changed:
            return False
        if not any(_ids(entry, k) for k in KINDS):
            raw[:] = [e for e in raw if e is not entry]
    return _change(project, scope, fn)


# ── Read live ──────────────────────────────────────────────────────────

@dataclass
class Linked:
    """One link, read from its owner now."""
    owner: Optional[str]                 # the owner's scope (None: the first)
    all: bool
    here: bool                           # False: the owner has been dropped
    events: List[Any] = field(default_factory=list)
    subplots: List[Any] = field(default_factory=list)
    promises: List[Any] = field(default_factory=list)
    gone: Dict[str, List[str]] = field(default_factory=dict)   # ids no longer in the owner

    def count(self) -> int:
        return len(self.events) + len(self.subplots) + len(self.promises)

    def gone_count(self) -> int:
        return sum(len(v) for v in self.gone.values())


def _owner_plot(project: Any, key: str) -> Any:
    """The owner's own plot, as it is now (never with its own links)."""
    from src.models import plot_reading
    return plot_reading.own_plot(project, _scope(key))


def _items(plot: Any, kind: str) -> List[Any]:
    if kind == "events":
        return list(getattr(getattr(plot, "freytag_pyramid", None), "events", None) or [])
    return list(getattr(plot, kind, None) or [])


def linked(project: Any, scope: Any) -> List[Linked]:
    """For each of ``scope``'s links, the owner's own items it names (all
    of them for an all-link), read from the owner's plot now. Copies: the
    owner's plot is never handed out."""
    out: List[Linked] = []
    if project is None:
        return out
    key = _reading_key(project, scope)
    entries = _entries(_stored(project).get(key))
    if not entries:
        return out
    mine = _owner_plot(project, key)
    for entry in entries:
        okey = entry["from"]
        whole = entry.get("all") is True
        if okey == key:                           # never itself
            continue
        if not _present(project, okey):           # dropped: kept, shown as not here
            out.append(Linked(owner=_scope(okey), all=whole, here=False))
            continue
        plot = _owner_plot(project, okey)
        item = Linked(owner=_scope(okey), all=whole, here=True)
        if plot is None or plot is mine:          # set to share the borrower's own plot
            out.append(item)
            continue
        for kind in KINDS:
            have = _items(plot, kind)
            if whole:
                chosen = have
            else:
                by_id = {getattr(x, "id", None): x for x in have}
                want = _ids(entry, kind)
                chosen = [by_id[i] for i in want if i in by_id]
                missing = [i for i in want if i not in by_id]
                if missing:
                    item.gone[kind] = missing
            setattr(item, kind, [x.model_copy(deep=True) for x in chosen])
        out.append(item)
    return out


def gone(project: Any, scope: Any) -> int:
    """How many linked items their owners no longer have."""
    return sum(link.gone_count() for link in linked(project, scope))


def has_links(project: Any, scope: Any) -> bool:
    return bool(project is not None and _entries(_stored(project).get(_reading_key(project, scope))))


def owner_of(item: Any) -> Optional[str]:
    """A linked item's owner (a scope key, ``"main"`` for the first), or
    None for the subproject's own."""
    return getattr(item, "_linked_from", None)


def _mark(item: Any, owner_key: str) -> Any:
    try:
        object.__setattr__(item, "_linked_from", owner_key)
    except Exception:
        pass
    return item


def name_of(project: Any, scope: Any) -> str:
    """A subproject's name, a dropped one's from its archived folder."""
    key = _key(scope)
    try:
        if key == MAIN or project.get_subproject(key) is not None:
            return project.scope_label(_scope(key))
    except Exception:
        pass
    pp = getattr(project, "project_path", "") or ""
    if pp:
        for side in sorted((Path(pp).parent / "subprojects" / "_deleted").glob(f"{key}*/subproject.json")):
            try:
                name = (json.loads(side.read_text(encoding="utf-8")).get("subproject") or {}).get("name")
                if isinstance(name, str) and name.strip():
                    return name.strip()
            except Exception:
                continue
    return "A subproject"


def with_linked(project: Any, scope: Any, base: Any = None, marked: bool = False) -> Any:
    """``scope``'s whole plot: its own items, then each link's, as a copy
    whose linked items are marked with their owner (``owner_of``). With
    ``marked`` a linked item's title ends " (from The Storm)". With no
    links: ``base`` (default: ``scope``'s own plot), the object itself."""
    if base is None:
        from src.models import plot_reading
        base = plot_reading.own_plot(project, scope)
    if base is None or project is None:
        return base
    try:
        found = [link for link in linked(project, scope) if link.here and link.count()]
    except Exception as e:                       # a reader never breaks on a link
        print(f"[plot links] {e}")
        return base
    if not found:
        return base
    whole = base.model_copy(deep=True)
    for link in found:
        okey = _key(link.owner)
        tail = f" (from {name_of(project, link.owner)})" if marked else ""
        for ev in link.events:
            if tail:
                ev.title = f"{ev.title}{tail}"
            whole.freytag_pyramid.events.append(_mark(ev, okey))
        for sp in link.subplots:
            if tail:
                sp.title = f"{sp.title}{tail}"
            whole.subplots.append(_mark(sp, okey))
        for pr in link.promises:
            if tail:
                pr.title = f"{pr.title}{tail}"
            whole.promises.append(_mark(pr, okey))
    return whole


# ── Who brings in from whom (dropping an owner) ────────────────────────

def borrowers(project: Any, owner: Any) -> List[Tuple[Optional[str], int]]:
    """(scope, how many items it brings in now) for every subproject that
    links from ``owner``."""
    okey = _key(owner)
    out: List[Tuple[Optional[str], int]] = []
    for key, raw in _stored(project).items():
        if key == okey or not _present(project, key):
            continue
        if any(e["from"] == okey for e in _entries(raw)):
            n = sum(link.count() for link in linked(project, _scope(key))
                    if _key(link.owner) == okey)
            out.append((_scope(key), n))
    return out


def summary(data: Dict[str, Any]) -> str:
    """For the safety check: counts only, no names."""
    book = data.get(KEY) if isinstance(data, dict) else None
    if not isinstance(book, dict):
        return ""
    n = sum(len(_entries(v)) for v in book.values())
    return f"{n} plot link(s) in {len(book)} subproject(s)"
