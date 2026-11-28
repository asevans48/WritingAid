"""The final sweep's record (piece 9.1): what each sweep changed.

The final sweep walks the book chapter by chapter and every change goes
through the editor (rule 15). This file only *lists* those changes, chapter
by chapter, so the writer can see afterwards what the sweep did, go to each
place, and put one back.

**The file.** ``<project>.final_sweep.json`` beside the project file and its
readiness file (``~/.creativeos/final_sweep/`` for a project not yet
saved), like the other state files (R.7)::

    {"format_version": 1,
     "manuscripts": {"main" | <novella id>: {"sweeps": [
         {"id", "started", "ended",
          "changes": [{"chapter_id", "chapter", "check", "label", "how",
                       "old", "new", "before", "after", "lead", "at",
                       "when", "put_back"}]}]}}}

``old`` / ``new``: the exact words taken out and put in; ``before`` /
``after``: the text round the place before and after the change (``after``
starts ``lead`` characters before ``new``; ``at`` is where ``new`` was put
in the chapter), so the place can be found again.

* **Added to, never rewritten.** A change is appended as it is made;
  ``put_back`` is the only field changed later. The newest ``CAP`` (20)
  sweeps per manuscript are kept.
* **Safe.** Written through ``safe_store``; an unreadable file is set aside
  and the writer told, never saved over; one from a newer version of the
  app is read-only. No file means no sweep yet.
* **Never the chapter.** Nothing here reads or writes a chapter file.

No Qt.
"""

from __future__ import annotations

import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.data import safe_store

FORMAT_VERSION = 1
KIND = "final_sweep"           # <project>.final_sweep.json
MAIN = "main"
CAP = 20                       # sweeps kept per manuscript
_lock = threading.RLock()


def path_for(project: Any) -> Path:
    from src.data import state_files
    return state_files.own_path(project, KIND, KIND)


def scope_key(scope: Optional[str]) -> str:
    return scope or MAIN


def _now() -> str:
    return time.strftime("%Y-%m-%d %H:%M")


def load(project: Any) -> Dict[str, Any]:
    data = safe_store.load(path_for(project), {}, expect=dict) or {}
    data.setdefault("format_version", FORMAT_VERSION)
    if not isinstance(data.get("manuscripts"), dict):
        data["manuscripts"] = {}
    return data


def is_read_only(data: Dict[str, Any]) -> bool:
    try:
        return int(data.get("format_version", FORMAT_VERSION)) > FORMAT_VERSION
    except (TypeError, ValueError):
        return True


def _save(project: Any, data: Dict[str, Any]) -> bool:
    if is_read_only(data):
        print("[final sweep] the record is from a newer version; not saving")
        return False
    return safe_store.save(path_for(project), data, indent=1)


def _sweeps(data: Dict[str, Any], scope: Optional[str]) -> List[Any]:
    m = data["manuscripts"].setdefault(scope_key(scope), {})
    if not isinstance(m, dict):
        m = data["manuscripts"][scope_key(scope)] = {}
    sweeps = m.setdefault("sweeps", [])
    if not isinstance(sweeps, list):
        sweeps = m["sweeps"] = []
    return sweeps


def _find(data: Dict[str, Any], scope: Optional[str], sweep_id: str) -> Optional[Dict[str, Any]]:
    return next((s for s in _sweeps(data, scope)
                 if isinstance(s, dict) and s.get("id") == sweep_id), None)


def start(project: Any, scope: Optional[str]) -> str:
    """A new sweep; its id ("" when it could not be written: the sweep still
    runs, its record is then kept for the session only)."""
    sweep_id = uuid.uuid4().hex[:12]
    with _lock:
        data = load(project)
        if is_read_only(data):
            return ""
        sweeps = _sweeps(data, scope)
        sweeps.append({"id": sweep_id, "started": _now(), "ended": "", "changes": []})
        del sweeps[:-CAP]
        return sweep_id if _save(project, data) else ""


def add_change(project: Any, scope: Optional[str], sweep_id: str,
               change: Dict[str, Any]) -> bool:
    if not sweep_id:
        return False
    with _lock:
        data = load(project)
        sweep = _find(data, scope, sweep_id)
        if sweep is None:
            return False
        changes = sweep.setdefault("changes", [])
        if not isinstance(changes, list):
            changes = sweep["changes"] = []
        changes.append(dict(change, when=change.get("when") or _now()))
        return _save(project, data)


def end(project: Any, scope: Optional[str], sweep_id: str) -> bool:
    if not sweep_id:
        return False
    with _lock:
        data = load(project)
        sweep = _find(data, scope, sweep_id)
        if sweep is None or sweep.get("ended"):
            return False
        sweep["ended"] = _now()
        return _save(project, data)


def mark_put_back(project: Any, scope: Optional[str], sweep_id: str, index: int) -> bool:
    with _lock:
        data = load(project)
        sweep = _find(data, scope, sweep_id)
        changes = (sweep or {}).get("changes")
        if not isinstance(changes, list) or not (0 <= index < len(changes)):
            return False
        if isinstance(changes[index], dict):
            changes[index]["put_back"] = _now()
        return _save(project, data)


def last(project: Any, scope: Optional[str]) -> Optional[Dict[str, Any]]:
    """The newest sweep of this manuscript, read directly (reading never
    sets a damaged file aside or writes anything); None when there is none."""
    import json
    try:
        path = path_for(project)
        if not path.is_file():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        ms = (data.get("manuscripts") or {}).get(scope_key(scope)) or {}
        sweeps = ms.get("sweeps") if isinstance(ms, dict) else None
        found = [s for s in sweeps if isinstance(s, dict)] if isinstance(sweeps, list) else []
        if not found:
            return None
        sweep = dict(found[-1])
        sweep["changes"] = [c for c in (sweep.get("changes") or []) if isinstance(c, dict)]
        return sweep
    except Exception:
        return None
