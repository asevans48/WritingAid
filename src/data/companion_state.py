"""What the writing companion remembers between sessions.

Per chapter: when you last worked on it, how many words it had when you
opened and when you left, and where you stopped. Per day: words written.
Plus margin notes you dismissed (so they stay dismissed). Stored next to
the project file and named after it (``<project>.companion_state.json``,
piece R.7), or under ``~/.creativeos/companion/`` for unsaved projects.
Until a project has its own file, the folder's old shared
``companion_state.json`` is read, and never written again
(``state_files``).
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict

from src.data import read_cache, safe_store


LEGACY_NAME = "companion_state.json"     # shared by the folder, before R.7


def state_path(project: Any) -> Path:
    """Where this project's companion file is written."""
    from src.data import state_files
    return state_files.own_path(project, "companion_state", "companion")


def load(project: Any) -> Dict[str, Any]:
    """The whole file as the caller's own, to change and save."""
    return _ask(project, read_cache.own, dict)


def view(project: Any) -> Dict[str, Any]:
    """The same **for reading only**: the copy every reader shares, read
    again only when the file changes (``read_cache``, SP.3)."""
    return _ask(project, read_cache.get, read_cache.ReadOnlyDict)


def _ask(project: Any, how: Any, empty: Any) -> Dict[str, Any]:
    # Missing → {}. Unreadable → set aside and the writer told, then {}
    # (never saved over: see safe_store). The folder's old shared file is
    # read until the project has its own, and never changed (R.7).
    try:
        from src.data import state_files
        own = state_path(project)
        legacy = state_files.legacy_path(project, LEGACY_NAME)
        path = state_files.read_path(own, legacy)
        if state_files.is_legacy(path, legacy):
            return how(path, lambda: state_files.read_legacy(path, {}, expect=dict))
        return how(path, lambda: safe_store.load(path, {}, expect=dict))
    except Exception as e:
        print(f"[companion] could not load state: {e}")
        return empty()


def save(project: Any, data: Dict[str, Any]) -> None:
    try:
        path = state_path(project)
        try:
            saved = safe_store.save(path, data, indent=1)
        finally:
            read_cache.drop(path)
        if not saved:
            print("[companion] could not save state")
    except Exception as e:
        print(f"[companion] could not save state: {e}")


def chapter_state(data: Dict[str, Any], chapter_id: str) -> Dict[str, Any]:
    return data.setdefault("chapters", {}).setdefault(chapter_id or "?", {})


def record_session(project: Any, chapter_id: str, words_at_open: int, words_now: int,
                   stopped_at: str) -> None:
    """Called when the writer leaves a chapter (or saves)."""
    data = load(project)
    ch = chapter_state(data, chapter_id)
    ch["last_session"] = datetime.now().isoformat(timespec="minutes")
    ch["words_at_open"] = words_at_open
    ch["words_at_close"] = words_now
    ch["stopped_at"] = (stopped_at or "")[:240]
    today = date.today().isoformat()
    # Count each session's growth once (a session can be recorded several times).
    session_key = f"{chapter_id}@{ch.get('opened_at', '')}"
    sessions = data.setdefault("sessions", {})
    sessions[session_key] = {"date": today, "added": max(0, words_now - words_at_open)}
    if len(sessions) > 400:
        for k in sorted(sessions, key=lambda k: sessions[k]["date"])[:100]:
            del sessions[k]
    save(project, data)


def mark_opened(project: Any, chapter_id: str) -> Dict[str, Any]:
    """Note the chapter was opened; returns its state from before."""
    data = load(project)
    before = dict(chapter_state(data, chapter_id))
    chapter_state(data, chapter_id)["opened_at"] = datetime.now().isoformat(timespec="seconds")
    save(project, data)
    return before


def words_today(project: Any) -> int:
    today = date.today().isoformat()
    return sum(s.get("added", 0) for s in view(project).get("sessions", {}).values()
               if s.get("date") == today)


def dismissed(project: Any) -> set:
    return set(view(project).get("dismissed", []))


def dismiss(project: Any, key: str) -> None:
    data = load(project)
    keys = data.setdefault("dismissed", [])
    if key not in keys:
        keys.append(key)
        del keys[:-2000]
    save(project, data)


# Companion sections the writer collapsed (or opened), by key.
DEFAULT_COLLAPSED = {"memory", "style_sheet",       # whole-book sections start closed
                     "overdescribed"}              # on trial beside the queue (3.2)


def collapsed_sections(project: Any) -> set:
    ui = view(project).get("ui", {}) if project is not None else {}
    if "collapsed" not in ui:
        return set(DEFAULT_COLLAPSED)
    return set(ui.get("collapsed") or [])


ALL_TOUCHED = "*"


def touched_sections(project: Any) -> set:
    """Sections the writer opened or closed by hand (D.7). A file from
    before D.7 that already holds section states counts every section as
    set by hand ({"*"}), so nothing the writer chose ever moves."""
    ui = view(project).get("ui", {}) if project is not None else {}
    if "touched" in ui:
        return set(ui.get("touched") or [])
    return {ALL_TOUCHED} if "collapsed" in ui else set()


def set_section_collapsed(project: Any, key: str, collapsed: bool) -> None:
    if project is None:
        return
    data = load(project)
    ui = data.setdefault("ui", {})
    if "touched" not in ui:
        ui["touched"] = [ALL_TOUCHED] if "collapsed" in ui else []
    keys = set(ui.get("collapsed", DEFAULT_COLLAPSED))
    (keys.add if collapsed else keys.discard)(key)
    ui["collapsed"] = sorted(keys)
    if key not in ui["touched"]:
        ui["touched"] = sorted(set(ui["touched"]) | {key})
    save(project, data)
