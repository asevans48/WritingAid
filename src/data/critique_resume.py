"""Finished reports of a critique that hasn't completed, so it can resume.

A critique runs report by report. Each report a model writes is kept here as
soon as it is done. If the writer stops the run, or the app closes, the next
run with the same chapter text, report, model and settings reuses it instead
of asking the model again. When a run completes, the file is emptied: a
fresh run always gets fresh reports.

Stored beside the project and named after it
(``<project>.critique_resume.json``, round 242), or under
``~/.creativeos/critique_resume/`` for a project not yet saved. Written
through ``safe_store``; an unreadable file is set aside, never saved over.

The folder's old shared ``critique_resume.json`` is only read: a part in it
is used when its key is the one asked for (the key is made from the chapter's
own words, so another project's is never taken). When this project's run
completes, its own file notes :data:`LET_GO` and the old one is not looked
in again for it; a second project there can still finish its run.
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from pathlib import Path
from typing import Any, Dict, Optional

from src.data import safe_store

FORMAT_VERSION = 1
MAX_PARTS = 400                 # oldest dropped beyond this
LEGACY_NAME = "critique_resume.json"     # shared by the folder, before round 242
LET_GO = "old_shared_file_let_go"
_lock = threading.RLock()


def resume_path(project: Any) -> Path:
    """Where this project's finished parts are written."""
    from src.data import state_files
    return state_files.own_path(project, "critique_resume", "critique_resume")


def _old_parts(project: Any, own: Dict[str, Any]) -> Dict[str, Any]:
    """The old shared file's parts, until this project has let go of it."""
    from src.data import critique_files, state_files
    if own.get(LET_GO):
        return {}
    old = critique_files.old_path(project, LEGACY_NAME)
    if old is None or old == resume_path(project):
        return {}
    data = state_files.read_legacy(old, {}, expect=dict)
    parts = data.get("parts")
    if not isinstance(parts, dict) or int(data.get("format_version", FORMAT_VERSION)) > FORMAT_VERSION:
        return {}
    return parts


def part_key(**fields: Any) -> str:
    """A key over everything that shapes a report: chapter text, report,
    model, genre, writing context, manuscript context, voice."""
    blob = json.dumps(fields, sort_keys=True, default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _load(project: Any) -> Dict[str, Any]:
    data = safe_store.load(resume_path(project), {}, expect=dict)
    if not isinstance(data.get("parts"), dict):
        data["parts"] = {}
    data.setdefault("format_version", FORMAT_VERSION)
    return data


def get(project: Any, key: str) -> Optional[Dict[str, Any]]:
    if project is None:
        return None
    try:
        own = _load(project)
        entry = own["parts"].get(key)
        if entry is None:
            entry = _old_parts(project, own).get(key)
    except Exception as e:
        print(f"[critique-resume] {e}")
        return None
    return entry if isinstance(entry, dict) and isinstance(entry.get("section"), dict) else None


def put(project: Any, key: str, section: Dict[str, Any], entities=()) -> None:
    if project is None:
        return
    with _lock:
        try:
            data = _load(project)
            if int(data.get("format_version", FORMAT_VERSION)) > FORMAT_VERSION:
                return                      # a newer app's file: leave it be
            data["parts"][key] = {"section": section, "entities": [list(e) for e in entities],
                                  "saved_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
            if len(data["parts"]) > MAX_PARTS:
                oldest = sorted(data["parts"], key=lambda k: data["parts"][k].get("saved_at", ""))
                for k in oldest[:len(data["parts"]) - MAX_PARTS]:
                    del data["parts"][k]
            safe_store.save(resume_path(project), data, indent=None)
        except Exception as e:
            print(f"[critique-resume] could not keep the report: {e}")


def clear(project: Any) -> None:
    """A run completed: nothing to resume."""
    if project is None:
        return
    with _lock:
        try:
            data = _load(project)
            if int(data.get("format_version", FORMAT_VERSION)) > FORMAT_VERSION:
                return
            old = bool(_old_parts(project, data))
            if data["parts"] or old:
                data["parts"] = {}
                if old:
                    data[LET_GO] = True
                safe_store.save(resume_path(project), data, indent=None)
        except Exception as e:
            print(f"[critique-resume] {e}")


def count(project: Any) -> int:
    """Parts kept for this project. The old shared file's count only when it
    can be no other project's."""
    try:
        if project is None:
            return 0
        from src.data import critique_files
        own = _load(project)
        keys = set(own["parts"])
        if critique_files.sole(project):
            keys |= set(_old_parts(project, own))
        return len(keys)
    except Exception:
        return 0
