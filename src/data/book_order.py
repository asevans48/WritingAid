"""The books of a series in reading order (piece G.16).

A project can hold a main manuscript and novella-level manuscripts. When
they are the books of one series (or the seasons of one show), the writer
puts them in reading order: the tree's manuscript right-click ▸ **Order in
the series…** (``src/ui/book_order_ui.py``). The order then gives
"earlier": the Companion's **From the earlier books** (``series_carry``),
the package's **Previously** (``series_recap``) and the Continuity check's
book-to-book reading (``canon_across``).

**Stored only when set**, in ``<project>.kind.json`` (the file G.1's
manuscript kinds live in), through ``runtime._update`` (a safe write; a
newer app's file is never written)::

    {"book_order": ["main", "3fa2c1d0", "77b0e9a1"]}

``"main"`` is the main manuscript, the others are novellas' ids. A
manuscript not in the list is not part of the series. Fewer than two
manuscripts still in the project means no order. Clearing the order
removes the key (and nothing else). With no order set every function here
answers "nothing", reads one ``stat`` and writes nothing, so a project from
before the piece is unchanged.

No Qt.
"""

from __future__ import annotations

from typing import Any, List, Optional

KEY = "book_order"
MAIN = "main"


def _key(scope: Optional[str]) -> str:
    return scope or MAIN


def _scope(key: str) -> Optional[str]:
    return None if key == MAIN else key


def saved(project: Any) -> bool:
    return project is not None and bool(getattr(project, "project_path", "") or "")


def _present(project: Any) -> List[Optional[str]]:
    try:
        return [s or None for s, _ms in project.iter_manuscripts()]
    except Exception:
        return []


def stored(project: Any) -> List[str]:
    """The list as stored (keys of gone novellas included; [] when none or
    a newer app's shape)."""
    if not saved(project):
        return []
    try:
        from src.data import runtime
        raw = runtime.load(project).get(KEY)
    except Exception as e:                       # a file problem: no order
        print(f"[book order] not read: {e}")
        return []
    if not isinstance(raw, list):
        return []
    return [k for k in raw if isinstance(k, str) and k]


def order(project: Any) -> List[Optional[str]]:
    """The series' manuscripts in reading order (None: the main one); []
    when no order is set or fewer than two of its manuscripts are left."""
    have = set(_present(project))
    out: List[Optional[str]] = []
    for k in stored(project):
        s = _scope(k)
        if s in have and s not in out:
            out.append(s)
    return out if len(out) >= 2 else []


def is_set(project: Any) -> bool:
    return bool(order(project))


def position(project: Any, scope: Optional[str]) -> Optional[int]:
    """1 for the first book, …; None when ``scope`` is not in the series."""
    o = order(project)
    return o.index(scope or None) + 1 if (scope or None) in o else None


def earlier(project: Any, scope: Optional[str]) -> List[Optional[str]]:
    """The books before ``scope`` in reading order ([] for the first, for a
    manuscript not in the series, and with no order)."""
    o = order(project)
    scope = scope or None
    return o[:o.index(scope)] if scope in o else []


def later(project: Any, scope: Optional[str]) -> List[Optional[str]]:
    o = order(project)
    scope = scope or None
    return o[o.index(scope) + 1:] if scope in o else []


def offered(project: Any) -> bool:
    """Order in the series… is offered in a project of two or more
    manuscripts."""
    return project is not None and hasattr(project, "subprojects") \
        and len(_present(project)) >= 2


def set_order(project: Any, scopes: Optional[List[Optional[str]]]) -> bool:
    """Store the reading order (None: the main manuscript). Fewer than two,
    or None, clears it (the key goes). Other keys are kept. False when it
    could not be saved (an unsaved project, a newer app's file)."""
    if not saved(project):
        return False
    have = set(_present(project))
    keys: List[str] = []
    for s in scopes or []:
        s = s or None
        if s in have and _key(s) not in keys:
            keys.append(_key(s))
    if len(keys) < 2:
        keys = []
    from src.data import runtime

    def change(data):
        if keys:
            data[KEY] = list(keys)
        else:
            data.pop(KEY, None)
    runtime._update(project, change)
    return [_key(s) for s in order(project)] == keys


def word(project: Any, scope: Any = None, plural: bool = False) -> str:
    """What one book of the series is called, in the manuscript's own kind:
    "book" for a Novel, the kind's word for a manuscript otherwise
    ("season", "series")."""
    from src.models import project_kind as pk
    try:
        with pk.as_manuscript(project, scope):
            kind = pk.kind_of(project)
            if kind == pk.NOVEL:
                return "books" if plural else "book"
            return pk.word(project, "manuscript", plural=plural).lower()
    except Exception:
        return "books" if plural else "book"


def label(project: Any, scope: Optional[str]) -> str:
    """"“Ash Road” (book 2)": a manuscript by its name and place."""
    n = position(project, scope)
    try:
        name = project.scope_label(scope)
    except Exception:
        name = ""
    return f"“{name}” ({word(project, scope)} {n})" if n else f"“{name}”"
