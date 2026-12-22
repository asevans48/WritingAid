"""The world's changes at each point of change (piece PC.7;
points_of_change.md, *(C) The world at each point*).

At a point of change, for a world element: a **note**, the **fields** that
change and their values from that point on, and whether the element
**appears** or is **gone** there. Kept in ``<project>.changes.json``
(``change_store``) under ``"world"``, by the point's id::

    "world": {
      "plot:main:ev12": [
        {"section": "places", "id": "pl7", "note": "The bridge is gone.",
         "fields": {"status": "ruined"}, "appears": false, "gone": false}
      ]
    }

**The record never writes into the world** (R5, danger 5). The World
screen's element is the base, the world **at the start** (question PC (b),
answered 20 Dec); ``as_of`` is the base with every change up to a point
applied, in story order, on a copy.

Only elements with an ``id`` are recorded (every top-level element of a
section). A change to an element that is deleted is kept and given out by
nothing; a field the element no longer has is kept and not applied; the
changes at a point whose event is deleted or which is unmarked are kept and
not given out (``change_points`` gives the points). Every key of an entry
this version does not know is kept.

Reading changes nothing and is safe in a background thread. No Qt.
"""

from __future__ import annotations

import copy
import enum
import typing
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from src.data import change_points as cp
from src.data import change_store as store

KEY = "world"
HERE, NOT_YET, GONE = "here", "not_yet", "gone"
TEXT, NUMBER, CHOICE, FLAG = "text", "number", "choice", "flag"
_NEVER = {"id", "created_at", "updated_at", "image_path", "planet_image_path",
          "map_image_path"}


# ── The sections and their fields ──────────────────────────────────────

def _item_class(annotation: Any) -> Any:
    args = typing.get_args(annotation)
    if typing.get_origin(annotation) in (list, List) and args:
        return args[0]
    return None


def sections() -> List[Tuple[str, str]]:
    """``(field name, word)`` of every list of elements with ids in
    ``WorldBuilding`` (``places``, ``factions``, …), in the model's order.
    An element is ``(section, id)``."""
    from src.models.project import WorldBuilding
    from src.ui.change_words import SECTION_WORDS
    out = []
    for name, info in WorldBuilding.model_fields.items():
        cls = _item_class(info.annotation)
        fields = getattr(cls, "model_fields", None)
        if fields and "id" in fields and "name" in fields:
            out.append((name, SECTION_WORDS.get(name, name.replace("_", " ").capitalize())))
    return out


def _section_class(section: str) -> Any:
    from src.models.project import WorldBuilding
    info = WorldBuilding.model_fields.get(section)
    return _item_class(info.annotation) if info is not None else None


@dataclass(frozen=True)
class Field:
    """A field a change may set."""
    name: str
    kind: str                             # TEXT, NUMBER, CHOICE or FLAG
    choices: Tuple[str, ...] = ()


def _plain(annotation: Any) -> Optional[Tuple[str, Tuple[str, ...]]]:
    """(kind, choices) for a plain field: text, a number, a choice, a flag;
    None for a list, a dict, a nested model."""
    origin = typing.get_origin(annotation)
    if origin is typing.Union or str(origin) == "types.UnionType":
        args = [a for a in typing.get_args(annotation) if a is not type(None)]
        return _plain(args[0]) if len(args) == 1 else None
    if origin is typing.Literal:
        return CHOICE, tuple(str(a) for a in typing.get_args(annotation))
    if annotation is bool:
        return FLAG, ()
    if annotation in (int, float):
        return NUMBER, ()
    if annotation is str:
        return TEXT, ()
    if isinstance(annotation, type) and issubclass(annotation, enum.Enum):
        return CHOICE, tuple(str(m.value) for m in annotation)
    return None


def fields_of(section: str) -> List[Field]:
    """The fields a change may set for an element of ``section``: its own
    plain fields (text, numbers, a choice, a flag), in the form's order;
    never its id, never a list or a nested part."""
    cls = _section_class(section)
    out: List[Field] = []
    for name, info in (getattr(cls, "model_fields", None) or {}).items():
        if name in _NEVER:
            continue
        got = _plain(info.annotation)
        if got is not None:
            out.append(Field(name, got[0], got[1]))
    return out


def _known(section: str) -> Dict[str, Field]:
    return {f.name: f for f in fields_of(section)}


def _json(value: Any) -> Any:
    if isinstance(value, enum.Enum):
        return value.value
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


# ── The elements ───────────────────────────────────────────────────────

def element(project: Any, section: str, eid: str) -> Any:
    """The World screen's element as the project holds it (the base), or
    None. Shared: never change it."""
    wb = getattr(project, "worldbuilding", None)
    for e in getattr(wb, section, None) or []:
        if str(getattr(e, "id", "")) == str(eid):
            return e
    return None


# ── Stored ─────────────────────────────────────────────────────────────

def _book(data: Dict[str, Any]) -> Dict[str, Any]:
    raw = data.get(KEY)
    return raw if isinstance(raw, dict) else {}


def _same(entry: Any, section: str, eid: str) -> bool:
    return isinstance(entry, dict) and entry.get("section") == section \
        and str(entry.get("id")) == str(eid)


def record(project: Any, point: str, section: str, eid: str, note: str = "",
           fields: Optional[Dict[str, Any]] = None, appears: bool = False,
           gone: bool = False) -> bool:
    """Record what changes for one element at one point: it replaces what
    was recorded for that element there (a field this version does not
    know, and any other key of the entry, kept). Only the element's own
    plain fields are taken. False (nothing written) for The start, an empty
    change, or a file that cannot be written."""
    if point == cp.START or cp.parse(point) is None or not section or not eid:
        return False
    known = _known(section)
    given = {k: _json(v) for k, v in (fields or {}).items() if k in known}
    note = (note or "").strip()
    if not note and not given and not appears and not gone:
        return False

    def fn(data):
        book = data.get(KEY, {})
        if not isinstance(book, dict):
            return False
        entries = book.get(point, [])
        if not isinstance(entries, list):
            return False
        old = next((e for e in entries if _same(e, section, eid)), None)
        entry = copy.deepcopy(old) if old is not None else {}
        kept = {k: v for k, v in (entry.get("fields") or {}).items()
                if k not in known} if isinstance(entry.get("fields"), dict) else {}
        entry.update({"section": section, "id": str(eid), "note": note,
                      "fields": {**kept, **given}, "appears": bool(appears),
                      "gone": bool(gone)})
        if old is not None:
            entries[entries.index(old)] = entry
        else:
            entries.append(entry)
        book[point] = entries
        data[KEY] = book
    return store.change(project, fn)


def remove(project: Any, point: str, section: str, eid: str) -> bool:
    """Take away what was recorded for one element at one point (the screen
    asks first). Nothing else is changed."""
    def fn(data):
        book = data.get(KEY)
        entries = book.get(point) if isinstance(book, dict) else None
        if not isinstance(entries, list):
            return False
        kept = [e for e in entries if not _same(e, section, eid)]
        if len(kept) == len(entries):
            return False
        if kept:
            book[point] = kept
        else:
            book.pop(point)
        if not book:
            data.pop(KEY, None)
    return store.change(project, fn)


def change_of(project: Any, point: str, section: str, eid: str) -> Optional[Dict[str, Any]]:
    """What is recorded for the element at the point, as stored (a copy),
    or None."""
    for e in _book(store.read(project)).get(point) or []:
        if _same(e, section, eid):
            return copy.deepcopy(e)
    return None


def _given(project: Any) -> Dict[str, cp.Point]:
    """Every point given out (marked, its event here), by id."""
    out: Dict[str, cp.Point] = {}
    for _key, points in cp.all_in_order(project):
        for p in points:
            out.setdefault(p.id, p)
    return out


def at(project: Any, point: str) -> List[Dict[str, Any]]:
    """The changes recorded at a point (copies), in the order they were
    recorded; none for a point not given out, and none for an element no
    longer in the world."""
    raw = _book(store.read(project)).get(point)
    if not isinstance(raw, list) or point not in _given(project):
        return []
    return [copy.deepcopy(e) for e in raw if isinstance(e, dict)
            and element(project, str(e.get("section", "")), str(e.get("id", ""))) is not None]


# ── As of a point ──────────────────────────────────────────────────────

@dataclass
class AsOf:
    """An element as of a point."""
    status: str                                   # HERE, NOT_YET or GONE
    element: Any                                  # a copy; None when not here (but at The start)
    changes: List[Tuple[cp.Point, Dict[str, Any]]] = field(default_factory=list)


def _apply(base: Any, values: Dict[str, Any], section: str) -> Any:
    """A copy of ``base`` with each value set that its form still has and
    that it takes; one it no longer has, or cannot take, is left."""
    known = _known(section)
    cls = type(base)
    now = base.model_copy(deep=True)
    for name, value in values.items():
        if name not in known:
            continue
        try:
            data = now.model_dump()
            data[name] = value
            now = cls.model_validate(data)
        except Exception:                        # the value no longer fits: left as it was
            continue
    return now


def changes_of(project: Any, section: str, eid: str) -> List[Tuple[cp.Point, Dict[str, Any]]]:
    """Every change to one element, in story order (subprojects in Order in
    the series, then each one's points), each with its point; none for an
    element no longer in the world."""
    if element(project, section, eid) is None:
        return []
    book = _book(store.read(project))
    if not book:
        return []
    out: List[Tuple[cp.Point, Dict[str, Any]]] = []
    seen = set()
    for _key, points in cp.all_in_order(project):
        for p in points:
            if p.id in seen:
                continue
            seen.add(p.id)
            for e in book.get(p.id) or []:
                if _same(e, section, eid):
                    out.append((p, copy.deepcopy(e)))
    return out


def state_as_of(project: Any, section: str, eid: str, point: str,
                scope: Any = None) -> AsOf:
    """The element as of ``point``: the base with every change at the
    points up to it (``change_points.up_to``) applied in order, on a copy.
    "Not yet" before the point where it appears; "gone" after one where it
    is gone. At The start the base itself, untouched (as a copy), "not yet"
    when it appears at a later point."""
    base = element(project, section, eid)
    if base is None:
        return AsOf(GONE, None)
    book = _book(store.read(project))
    mine = {pid: e for pid, entries in book.items() if isinstance(entries, list)
            for e in entries if _same(e, section, eid)}
    given = _given(project) if mine else {}
    appears_later = any(bool(e.get("appears")) for pid, e in mine.items() if pid in given)
    if point == cp.START or not mine:
        status = NOT_YET if appears_later and point == cp.START else HERE
        return AsOf(status, base.model_copy(deep=True))
    applied: List[Tuple[cp.Point, Dict[str, Any]]] = []
    now = base.model_copy(deep=True)
    status = HERE
    appeared = False
    for p in cp.up_to(project, point, scope):
        e = mine.get(p.id)
        if e is None:
            continue
        applied.append((p, copy.deepcopy(e)))
        values = e.get("fields") if isinstance(e.get("fields"), dict) else {}
        now = _apply(now, values, section)
        if e.get("appears"):
            appeared, status = True, HERE
        if e.get("gone"):
            status = GONE
    if appears_later and not appeared:
        status = NOT_YET
    return AsOf(status, now if status == HERE else None, applied)


def as_of(project: Any, section: str, eid: str, point: str, scope: Any = None) -> Any:
    """A copy of the element as of ``point``, or None when it is not yet
    there or gone (``state_as_of`` says which). ``as_of(…, "start")`` is
    the base, untouched."""
    return state_as_of(project, section, eid, point, scope).element


# ── Add a project as a subproject (J.12) ───────────────────────────────

def carry_added(target: Any, source_data: Dict[str, Any], rename_point,
                element_ids: Dict[str, str]) -> Optional[List[Tuple[str, str, str]]]:
    """The other project's changes, at its points renamed into the open
    project (``rename_point``), for the elements that were added
    (``element_ids``: ``"<section>:<old id>"`` → the new id). Returns the
    ``(point, section, id)`` written, [] when nothing was brought, None when
    the file could not be written."""
    raw = source_data.get(KEY) if isinstance(source_data, dict) else None
    brought: Dict[str, List[Dict[str, Any]]] = {}
    for pid, entries in (raw.items() if isinstance(raw, dict) else ()):
        new_pid = rename_point(pid)
        if not new_pid or not isinstance(entries, list):
            continue
        for e in entries:
            if not isinstance(e, dict):
                continue
            new_id = element_ids.get(f"{e.get('section')}:{e.get('id')}")
            if new_id:
                ne = copy.deepcopy(e)
                ne["id"] = new_id
                brought.setdefault(new_pid, []).append(ne)
    if not brought:
        return []
    written: List[Tuple[str, str, str]] = []

    def fn(data):
        book = data.get(KEY, {})
        if not isinstance(book, dict):
            return False
        for pid, entries in brought.items():
            have = book.get(pid, [])
            if not isinstance(have, list):
                continue
            for e in entries:
                if not any(_same(h, e["section"], e["id"]) for h in have):
                    have.append(e)
                    written.append((pid, e["section"], e["id"]))
            if have:
                book[pid] = have
        if not written:
            return False
        data[KEY] = book
    if not store.change(target, fn):
        return [] if not written else None
    return written


def take_out_added(target: Any, made: List[Tuple[str, str, str]]) -> bool:
    """Undo of an add: take out the changes it brought, nothing else."""
    if not made:
        return False
    drop = {(p, s, i) for p, s, i in made}

    def fn(data):
        book = data.get(KEY)
        if not isinstance(book, dict):
            return False
        changed = False
        for pid in list(book):
            entries = book[pid]
            if not isinstance(entries, list):
                continue
            kept = [e for e in entries if not (isinstance(e, dict) and
                                               (pid, e.get("section"), e.get("id")) in drop)]
            if len(kept) != len(entries):
                changed = True
                if kept:
                    book[pid] = kept
                else:
                    book.pop(pid)
        if not book:
            data.pop(KEY, None)
        return changed or False
    return store.change(target, fn)
