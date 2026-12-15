"""``<project>.subprojects.json``: what phase J keeps beside a project
(piece J.4; subprojects.md, *Stored*).

Written only once the writer makes a group; a project that uses none of
phase J has no such file, and its project file is never touched here.
Named the R.7 way (``state_files.own_path``), read and written with
``safe_store`` (a temporary file swapped in; an unreadable file is set
aside and the writer told, never treated as empty), stamped
``"version": 1``, and **every key this version does not know is kept**: a
change reads the whole file, changes the keys it owns and writes the whole
back (``change``). A file from a newer app (``"version"`` above 1) is
read and never written. An unsaved project keeps none.

J.4 owns ``"groups"``::

    {"version": 1,
     "groups": [{"id": "g3f1", "name": "Night Shift", "members": ["main", "e5f6a7b8"]}]}

Members are scope keys, as every side file uses (``"main"`` for the first
subproject, a subproject's id for the others). A subproject is in one
group at most. A member naming a subproject that is gone is kept in the
file and not given out. Later pieces add ``"plot_links"`` (J.7),
``"timeline"`` (J.8), ``"reads"`` (J.10) and ``"added"`` (J.12).

No Qt.
"""

from __future__ import annotations

import copy
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from src.data import safe_store

VERSION = 1
MAIN = "main"


def _key(scope: Optional[str]) -> str:
    return scope or MAIN


def _scope(key: str) -> Optional[str]:
    return None if key == MAIN else key


def can_keep(project: Any) -> bool:
    """A saved project keeps the file beside it; an unsaved one keeps none."""
    return project is not None and bool(getattr(project, "project_path", "") or "")


def path(project: Any) -> Path:
    from src.data.state_files import own_path
    return own_path(project, "subprojects", "subprojects_unsaved")


def load(project: Any) -> Dict[str, Any]:
    """The file as stored ({} when there is none, or for an unsaved
    project). An unreadable file is set aside and the writer told."""
    if not can_keep(project):
        return {}
    data = safe_store.load(path(project), {}, expect=dict)
    return data if isinstance(data, dict) else {}


def newer(data: Dict[str, Any]) -> bool:
    try:
        return int(data.get("version", VERSION)) > VERSION
    except (TypeError, ValueError):
        return True


def save(project: Any, data: Dict[str, Any]) -> bool:
    if not can_keep(project) or newer(data):
        return False
    out = dict(data)
    out.setdefault("version", VERSION)
    return safe_store.save(path(project), out)


def change(project: Any, fn: Callable[[Dict[str, Any]], Any]) -> bool:
    """Read the whole file, let ``fn`` change it in place, write the whole
    back. False (and nothing written) for an unsaved project, a newer app's
    file, or when ``fn`` returns False."""
    if not can_keep(project):
        return False
    data = load(project)
    if newer(data):
        print("[subproject store] a newer app's file: read, not written")
        return False
    work = copy.deepcopy(data)
    if fn(work) is False:
        return False
    return save(project, work)


# ── Groups ─────────────────────────────────────────────────────────────

def _present(project: Any) -> set:
    try:
        return {_key(s) for s, _ms in project.iter_manuscripts()}
    except Exception:
        return {MAIN}


def _groups(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    raw = data.get("groups")
    return [g for g in raw if isinstance(g, dict) and isinstance(g.get("id"), str)] \
        if isinstance(raw, list) else []


def groups(project: Any) -> List[Dict[str, Any]]:
    """The groups as stored, in order (a copy; members as stored)."""
    return copy.deepcopy(_groups(load(project)))


def members(project: Any, group_id: str) -> List[Optional[str]]:
    """The group's subprojects still in the project, as scopes (None: the
    first subproject)."""
    have = _present(project)
    for g in _groups(load(project)):
        if g["id"] == group_id:
            raw = g.get("members") if isinstance(g.get("members"), list) else []
            return [_scope(k) for k in raw if isinstance(k, str) and k in have]
    return []


def group_of(project: Any, scope: Optional[str]) -> Optional[str]:
    """The id of the group ``scope`` is in, or None."""
    key = _key(scope)
    for g in _groups(load(project)):
        if key in (g.get("members") or []):
            return g["id"]
    return None


def _new_id(data: Dict[str, Any]) -> str:
    taken = {g["id"] for g in _groups(data)}
    while True:
        gid = "g" + uuid.uuid4().hex[:6]
        if gid not in taken:
            return gid


def new_group(project: Any, name: str) -> Optional[str]:
    """Make a group named ``name`` (refused when empty); its id, or None."""
    name = (name or "").strip()
    if not name:
        return None
    made: List[str] = []

    def fn(data):
        gid = _new_id(data)
        data.setdefault("groups", [])
        if not isinstance(data["groups"], list):
            return False
        data["groups"].append({"id": gid, "name": name, "members": []})
        made.append(gid)
    return made[0] if change(project, fn) and made else None


def rename_group(project: Any, group_id: str, name: str) -> bool:
    name = (name or "").strip()
    if not name:
        return False

    def fn(data):
        for g in _groups(data):
            if g["id"] == group_id:
                g["name"] = name
                return True
        return False
    return change(project, fn)


def remove_group(project: Any, group_id: str) -> bool:
    """Take the group away; its members stay, ungrouped."""
    def fn(data):
        raw = data.get("groups")
        if not isinstance(raw, list):
            return False
        kept = [g for g in raw if not (isinstance(g, dict) and g.get("id") == group_id)]
        if len(kept) == len(raw):
            return False
        data["groups"] = kept
    return change(project, fn)


def put(project: Any, scope: Optional[str], group_id: Optional[str]) -> bool:
    """Put ``scope`` in group ``group_id`` (None: in no group). It leaves
    any group it was in."""
    key = _key(scope)

    def fn(data):
        found = group_id is None
        for g in _groups(data):
            raw = g.get("members")
            if not isinstance(raw, list):
                raw = g["members"] = []
            if key in raw and g["id"] != group_id:
                raw[:] = [k for k in raw if k != key]
            if g["id"] == group_id:
                found = True
                if key not in raw:
                    raw.append(key)
        return found
    return change(project, fn)


def restore_groups(project: Any, before: Optional[List[Dict[str, Any]]]) -> bool:
    """Undo: put the ``"groups"`` key back as it was (None: as it was
    absent). Every other key is kept."""
    def fn(data):
        if before is None:
            data.pop("groups", None)
        else:
            data["groups"] = copy.deepcopy(before)
    return change(project, fn)


def stored_groups(project: Any) -> Optional[List[Dict[str, Any]]]:
    """The ``"groups"`` key as stored (None when absent), for Undo."""
    data = load(project)
    return copy.deepcopy(data["groups"]) if isinstance(data.get("groups"), list) else None
