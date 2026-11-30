"""Readers' comments, kept per project (piece G.17).

What beta readers and editors sent back (a Word file's comments and
tracked changes, or a list of notes), brought in with **Import readers'
comments…**. The Feedback tab shows them under **Readers**; a tracked
change is a suggestion the writer accepts or declines on the fix card.
The manuscript's text is never changed by bringing them in.

**The file.** ``<project>.readers.json`` beside the project file (R.7's
naming, ``state_files.own_path``), written only once something is brought
in: a project that never imports has no such file. It is its own file, not
a part of the project file, because readers' names are private (they reach
no model and no export) and a nested field would be dropped by an older
app. Layout, the readiness file's, so a moved chapter's notes go with it
through ``chapter_move.move_entries``::

    {"format_version": 1,
     "imports": [{"id", "file", "sha", "when", "added"}],
     "manuscripts": {"main" | <novella id>: {
         "notes": [<note>, ...],                       # not placed: the whole manuscript
         "chapters": {<chapter id>: {"notes": [<note>, ...]}}}}}

    <note> = {"id", "fp", "import", "reader", "kind": "comment" | "note" | "change",
              "text", "quote", "offset", "place": "words" | "chapter" | "page" | "",
              "page", "when", "dismissed",
              # a change: "before", "after", "state": "" | "accepted" | "declined"}

* **Nothing twice.** Each note carries a fingerprint (``fp``) of what the
  file said (never of where it was placed); a note whose fingerprint is
  already kept for the manuscript is not added again, so the same file
  brought in twice adds nothing the second time (and writes nothing).
* **Dismissed, not deleted.** Dismissing a note (or every note of one
  reader) marks it; it stays in the file and can be brought back.
* **Safe.** Written through ``safe_store`` (a temporary file swapped in);
  an unreadable file is set aside and the writer told, never saved over;
  one from a newer version of the app (``format_version``) is read-only.
  Every change is load → change → save under one lock. Reading for the
  screen (``read``) never sets anything aside or writes.
* **Never sent anywhere.** Only the Feedback tab, the fix card, a chapter
  move and the safety check read it.

No Qt.
"""

from __future__ import annotations

import json
import threading
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from src.data import safe_store

FORMAT_VERSION = 1
KIND = "readers"               # <project>.readers.json
MAIN = "main"
COMMENT, NOTE, CHANGE = "comment", "note", "change"
ACCEPTED, DECLINED = "accepted", "declined"
_lock = threading.RLock()


def path_for(project: Any) -> Path:
    from src.data import state_files
    return state_files.own_path(project, KIND, KIND)


def scope_key(scope: Optional[str]) -> str:
    return scope or MAIN


def load(project: Any) -> Dict[str, Any]:
    """The whole file, or an empty one (missing → empty, quietly;
    unreadable → set aside, the writer told, then empty)."""
    data = safe_store.load(path_for(project), {}, expect=dict) or {}
    data.setdefault("format_version", FORMAT_VERSION)
    if not isinstance(data.get("manuscripts"), dict):
        data["manuscripts"] = {}
    if not isinstance(data.get("imports"), list):
        data["imports"] = []
    return data


def is_read_only(data: Dict[str, Any]) -> bool:
    try:
        return int(data.get("format_version", FORMAT_VERSION)) > FORMAT_VERSION
    except (TypeError, ValueError):
        return True


def save(project: Any, data: Dict[str, Any]) -> bool:
    if is_read_only(data):
        print("[readers] the file is from a newer version; not saving")
        return False
    return safe_store.save(path_for(project), data, indent=1)


def read(project: Any) -> Dict[str, Any]:
    """The file as it is, read directly ({} when missing or unreadable)."""
    try:
        path = path_for(project)
        if project is None or not path.is_file():
            return {}
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _part(data: Dict[str, Any], scope: Optional[str]) -> Dict[str, Any]:
    ms = data.get("manuscripts")
    part = ms.get(scope_key(scope)) if isinstance(ms, dict) else None
    return part if isinstance(part, dict) else {}


def _list(holder: Any, key: str = "notes") -> List[Dict[str, Any]]:
    value = holder.get(key) if isinstance(holder, dict) else None
    return [n for n in value if isinstance(n, dict)] if isinstance(value, list) else []


def every_note(data: Dict[str, Any], scope: Optional[str]) -> List[Tuple[Optional[str], Dict]]:
    """(chapter id or None, note) for every note of the manuscript."""
    part = _part(data, scope)
    out = [(None, n) for n in _list(part)]
    chapters = part.get("chapters") if isinstance(part.get("chapters"), dict) else {}
    for cid, entry in chapters.items():
        out.extend((cid, n) for n in _list(entry))
    return out


def notes_for(data: Dict[str, Any], scope: Optional[str], chapter_id: str) -> List[Dict]:
    chapters = _part(data, scope).get("chapters")
    return _list(chapters.get(chapter_id)) if isinstance(chapters, dict) else []


def unplaced(data: Dict[str, Any], scope: Optional[str]) -> List[Dict]:
    return _list(_part(data, scope))


def fingerprints(data: Dict[str, Any], scope: Optional[str]) -> set:
    return {str(n.get("fp") or "") for _c, n in every_note(data, scope)} - {""}


def readers(data: Dict[str, Any], scope: Optional[str],
            shown_only: bool = True) -> Dict[str, int]:
    """Each reader's name and how many notes (not dismissed, with
    ``shown_only``), in the order first brought in."""
    out: Dict[str, int] = {}
    for _c, n in every_note(data, scope):
        if shown_only and n.get("dismissed"):
            continue
        name = str(n.get("reader") or "")
        out[name] = out.get(name, 0) + 1
    return out


def has_any(project: Any, scope: Optional[str]) -> bool:
    return bool(every_note(read(project), scope))


# ── Writing ──────────────────────────────────────────────────────────

def _holder(data: Dict[str, Any], scope: Optional[str],
            chapter_id: Optional[str]) -> List[Any]:
    ms = data["manuscripts"]
    part = ms.setdefault(scope_key(scope), {})
    if not isinstance(part, dict):
        part = ms[scope_key(scope)] = {}
    if chapter_id is None:
        holder = part
    else:
        chapters = part.setdefault("chapters", {})
        if not isinstance(chapters, dict):
            chapters = part["chapters"] = {}
        holder = chapters.setdefault(chapter_id, {})
        if not isinstance(holder, dict):
            holder = chapters[chapter_id] = {}
    notes = holder.setdefault("notes", [])
    if not isinstance(notes, list):
        notes = holder["notes"] = []
    return notes


def add(project: Any, scope: Optional[str], placed: Iterable[Tuple[Optional[str], Dict]],
        file_name: str = "", sha: str = "", when: str = "") -> Optional[int]:
    """Keep the notes (chapter id or None, note) not already kept; how many
    were added, or None when the file could not be written. Nothing new:
    nothing is written."""
    if project is None or not getattr(project, "project_path", ""):
        return None
    with _lock:
        data = load(project)
        if is_read_only(data):
            return None
        seen = fingerprints(data, scope)
        import_id = uuid.uuid4().hex[:10]
        added = 0
        for cid, note in placed:
            fp = str(note.get("fp") or "")
            if fp and fp in seen:
                continue
            seen.add(fp)
            rec = dict(note)
            rec.setdefault("id", uuid.uuid4().hex[:12])
            rec["import"] = import_id
            rec.setdefault("dismissed", False)
            if rec.get("kind") == CHANGE:
                rec.setdefault("state", "")
            _holder(data, scope, cid).append(rec)
            added += 1
        if not added:
            return 0
        data["imports"].append({"id": import_id, "file": file_name, "sha": sha,
                                "when": when, "added": added,
                                "manuscript": scope_key(scope)})
        return added if save(project, data) else None


def imported_before(project: Any, sha: str) -> Optional[Dict[str, Any]]:
    """The earlier import of a file with these bytes, if any."""
    for rec in _list(read(project), "imports"):
        if sha and rec.get("sha") == sha:
            return rec
    return None


def _change(project: Any, scope: Optional[str], pick: Callable[[Optional[str], Dict], bool],
            fn: Callable[[Dict], bool]) -> List[str]:
    """Apply ``fn`` to each picked note; the ids changed (saved), [] else."""
    with _lock:
        data = load(project)
        if is_read_only(data):
            return []
        changed = [n["id"] for c, n in every_note(data, scope)
                   if pick(c, n) and fn(n) and n.get("id")]
        if changed and save(project, data):
            return changed
        return []


def dismiss(project: Any, scope: Optional[str], ids: Iterable[str],
            dismissed: bool = True) -> List[str]:
    want = set(ids)

    def fn(n):
        if bool(n.get("dismissed")) == dismissed:
            return False
        n["dismissed"] = dismissed
        return True
    return _change(project, scope, lambda _c, n: n.get("id") in want, fn)


def dismiss_reader(project: Any, scope: Optional[str], reader: str) -> List[str]:
    """Every shown note of one reader in the manuscript, dismissed."""
    ids = [n.get("id") for _c, n in every_note(read(project), scope)
           if str(n.get("reader") or "") == reader and not n.get("dismissed")]
    return dismiss(project, scope, ids)


def set_state(project: Any, scope: Optional[str], note_id: str, state: str) -> bool:
    """A suggested change: ``accepted``, ``declined`` or back to "" (to
    decide). True when saved."""

    def fn(n):
        if n.get("kind") != CHANGE or n.get("state", "") == state:
            return False
        n["state"] = state
        return True
    return bool(_change(project, scope, lambda _c, n: n.get("id") == note_id, fn))
