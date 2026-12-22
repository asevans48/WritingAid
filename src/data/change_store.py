"""``<project>.changes.json``: what phase PC keeps beside a project (piece
PC.5; points_of_change.md, *Stored*).

Written only once the writer marks a point of change (PC.5), records a
change to the world at one (PC.7) or attaches a picture (PC.10); a project
that uses nothing of phase PC has no such file, and its project file is
never touched here. Named the R.7 way (``state_files.own_path``), read and
written with ``safe_store`` (a temporary file swapped in; an unreadable
file is set aside and the writer told, never treated as empty), stamped
``"version": 1``, and **every key this version does not know is kept**: a
change reads the whole file, changes the keys it owns and writes the whole
back (``change``). A file from a newer app (``"version"`` above 1) is read
and never written.

An unsaved project keeps its file in the scratch place ``own_path`` names
(``~/.creativeos/changes_unsaved/``); ``carry`` takes it along when the
project is first saved, and copies the file beside a project saved under a
new name (Save As). A file already at the new place is never written over.
Checkpoints zip the whole project folder, so they carry it as they are.

Keys: ``"points"`` and ``"unmarked"`` (PC.5, ``change_points``),
``"world"`` (PC.7), ``"pictures"`` (PC.10).

No Qt.
"""

from __future__ import annotations

import copy
import os
import shutil
import threading
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple

from src.data import safe_store

VERSION = 1
KIND = "changes"
UNSAVED = "changes_unsaved"

# What ``state`` says about the file.
NONE, OK, UNREADABLE, NEWER = "none", "ok", "unreadable", "newer"

_LOCK = threading.Lock()
_CACHE: Dict[str, Tuple[Tuple[int, int, int], Dict[str, Any]]] = {}
_UNREAD: set = set()        # files set aside this session: "could not be read", not "nothing"


def path(project: Any) -> Path:
    from src.data.state_files import own_path
    return own_path(project, KIND, UNSAVED)


def can_keep(project: Any) -> bool:
    return project is not None


def _stamp(p: Path) -> Optional[Tuple[int, int, int]]:
    try:
        st = p.stat()
    except OSError:
        return None
    return (st.st_mtime_ns, st.st_size, st.st_ino)


def _forget(p: Path) -> None:
    with _LOCK:
        _CACHE.pop(str(p), None)


def read(project: Any) -> Dict[str, Any]:
    """The file as stored, shared (never change it; ``{}`` when there is
    none). Read again only when the file changes on disk. An unreadable
    file is set aside, the writer told, and ``state`` says "unreadable"."""
    if not can_keep(project):
        return {}
    p = path(project)
    stamp = _stamp(p)
    if stamp is None:
        _forget(p)
        return {}
    with _LOCK:
        hit = _CACHE.get(str(p))
        if hit is not None and hit[0] == stamp:
            return hit[1]
    data = safe_store.load(p, None, expect=dict)
    if not isinstance(data, dict):
        if not p.exists() or safe_store.is_blocked(p):
            with _LOCK:
                _UNREAD.add(str(p))
        return {}
    with _LOCK:
        _UNREAD.discard(str(p))
        _CACHE[str(p)] = (stamp, data)
    return data


def load(project: Any) -> Dict[str, Any]:
    """A copy of the file as stored (for the project safety check)."""
    return copy.deepcopy(read(project))


def newer(data: Dict[str, Any]) -> bool:
    try:
        return int(data.get("version", VERSION)) > VERSION
    except (TypeError, ValueError):
        return True


def state(project: Any) -> str:
    """NONE (no file), OK, UNREADABLE (set aside this session: the record
    could not be read, never "nothing recorded") or NEWER (read, never
    written)."""
    if not can_keep(project):
        return NONE
    data = read(project)
    p = path(project)
    with _LOCK:
        unread = str(p) in _UNREAD
    if unread and not p.exists():
        return UNREADABLE
    if unread and safe_store.is_blocked(p):
        return UNREADABLE
    if not p.exists():
        return NONE
    return NEWER if newer(data) else OK


def change(project: Any, fn: Callable[[Dict[str, Any]], Any]) -> bool:
    """Read the whole file, let ``fn`` change it in place, write the whole
    back. False (and nothing written) for a newer app's file, a file that
    could not be set aside, or when ``fn`` returns False. The file is made
    here, at the first change."""
    if not can_keep(project):
        return False
    p = path(project)
    data = read(project)
    if newer(data):
        print("[change store] a newer app's file: read, not written")
        return False
    if safe_store.is_blocked(p):
        return False
    work = copy.deepcopy(data)
    if fn(work) is False:
        return False
    out = {"version": work.get("version", VERSION),
           **{k: v for k, v in work.items() if k != "version"}}
    ok = safe_store.save(p, out)
    _forget(p)
    if ok:
        with _LOCK:
            _UNREAD.discard(str(p))
    return ok


# ── Carried along ──────────────────────────────────────────────────────

def carry(project: Any, new_project_path: str) -> bool:
    """The project is about to be saved at ``new_project_path``: the file
    goes with it. From an unsaved project's scratch place it is moved; from
    a saved project (Save As) it is copied and the old one left. A file
    already at the new place is never written over. True when it was
    carried."""
    if project is None or not new_project_path:
        return False
    try:
        old = path(project)
        from types import SimpleNamespace
        new = path(SimpleNamespace(project_path=str(new_project_path),
                                   name=getattr(project, "name", "")))
        if old == new or not old.is_file():
            return False
        if new.exists():
            print(f"[change store] {new.name} is already there: left as it is")
            return False
        new.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(old, new)
        if not (getattr(project, "project_path", "") or ""):
            try:                                 # the scratch copy: moved, not left for another
                if new.read_bytes() == old.read_bytes():
                    os.unlink(old)
            except OSError:
                pass
            _forget(old)
        return True
    except Exception as e:                       # noqa: BLE001 — a save never fails here
        print(f"[change store] not carried: {e}")
        return False


def summary(data: Dict[str, Any]) -> str:
    """For the project safety check: counts only, no names or notes."""
    if not isinstance(data, dict):
        return ""
    out = []
    pts = data.get("points") if isinstance(data.get("points"), dict) else {}
    out.append(f"{len(pts)} point(s) of change")
    un = data.get("unmarked") if isinstance(data.get("unmarked"), dict) else {}
    if un:
        out.append(f"{len(un)} unmarked and kept")
    world = data.get("world") if isinstance(data.get("world"), dict) else {}
    if world:
        n = sum(len(v) for v in world.values() if isinstance(v, list))
        out.append(f"{n} change(s) to the world at {len(world)} point(s)")
    pics = data.get("pictures") if isinstance(data.get("pictures"), dict) else {}
    if pics:
        out.append(f"{len(pics)} picture(s) attached")
    out += [k for k in sorted(data) if k not in ("version", "points", "unmarked", "world",
                                                  "pictures")]
    return ", ".join(out)


def _reset_for_tests() -> None:
    with _LOCK:
        _CACHE.clear()
        _UNREAD.clear()
