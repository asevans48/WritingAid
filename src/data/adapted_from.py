"""Adapted from: links between parts of different manuscripts (piece G.2).

An episode made from chapters goes stale when the chapters change, and
nothing said so. A part (a chapter, episode, video, article) can be marked
**Adapted from** one or more parts of another manuscript in the same
project. The source part knows where it went ("Adapted as"), and when a
source's text has changed since the link was made or last reviewed, the
adaptation says so, quietly (``changed``).

**Stored** in ``<project>.kind.json`` (F.0 §4) under one key, by the
adaptation's chapter id, through ``runtime._update`` (every other key kept;
never written for a file from a newer app; nothing written until the first
link)::

    {"adapted_from": {"<adaptation id>": {"<source id>": {"print": "9f2c…",
                                                          "at": "2026-11-28T14:03"}}}}

* ``print`` is the fingerprint of the source's text when the link was made
  or last marked as reviewed (``chapter_backups.fingerprint``). No copy of
  the text is kept: **Show what changed** finds the app's own saved copy
  with that print (the chapter's ``backup_*.md`` copies and its drafts,
  ``saved_copy``), and the copies a link points at are never pruned
  (``chapter_backups.pin``).
* ``at`` is when (local time, to the minute).
* Keyed by chapter id, so a link follows a part that is renamed, reordered
  or moved to another manuscript. A move that gives a part a new id (an id
  clash) points its links at the new id (``follow_chapters``, called by
  ``chapter_move``). A link is dropped only when one of its parts is
  deleted, after asking (``forget_chapter``); it is kept beside the deleted
  part and comes back with it (LF.24: ``links_of``, ``put_links``).
* A part no longer in the project, an entry in a shape this version does
  not know, and a key in a newer app's shape are kept as they are, unread.

No Qt; no model.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, NamedTuple, Optional, Sequence, Tuple

from src.data import runtime
from src.models import chapter_backups as cb

KEY = "adapted_from"


class Link(NamedTuple):
    adaptation: str
    source: str
    print: str
    at: str


# ── Reading ────────────────────────────────────────────────────────────

def _part(project: Any) -> Dict[str, Any]:
    if project is None:
        return {}
    part = runtime.load(project).get(KEY)
    return part if isinstance(part, dict) else {}


def stored(project: Any) -> Dict[str, Any]:
    """The key as stored (a copy; {} when none): for the safety check."""
    return dict(_part(project))


def _chapter(project: Any, chapter_id: str) -> Tuple[Optional[str], Any]:
    try:
        return project.find_chapter_with_scope(chapter_id)
    except Exception:
        return None, None


def _links_in(project: Any, part: Dict[str, Any]) -> List[Link]:
    out = []
    for aid, sources in part.items():
        if not isinstance(sources, dict):
            continue
        for sid, e in sources.items():
            if isinstance(e, dict) and isinstance(e.get("print"), str):
                out.append(Link(str(aid), str(sid), e["print"], str(e.get("at") or "")))
    return out


def all_links(project: Any) -> List[Link]:
    """Every link whose two parts are both in the project (each one's print
    pinned, so its saved copy is kept)."""
    if project is None:
        return []
    part = _part(project)
    if not part:
        return []
    links = [l for l in _links_in(project, part)
             if _chapter(project, l.adaptation)[1] is not None
             and _chapter(project, l.source)[1] is not None]
    cb.pin(l.print for l in links)
    return links


def sources(project: Any, adaptation_id: str) -> List[Link]:
    """What a part is adapted from, in reading order."""
    links = [l for l in all_links(project) if l.adaptation == adaptation_id]
    return sorted(links, key=lambda l: _order(project, l.source))


def adaptations(project: Any, source_id: str) -> List[Link]:
    """Where a part went ("Adapted as"), in reading order."""
    links = [l for l in all_links(project) if l.source == source_id]
    return sorted(links, key=lambda l: _order(project, l.adaptation))


def _order(project: Any, chapter_id: str) -> int:
    try:
        for i, (_s, ch) in enumerate(project.all_chapters()):
            if ch.id == chapter_id:
                return i
    except Exception:
        pass
    return 1 << 30


def is_linked(project: Any, adaptation_id: str, source_id: str) -> bool:
    return any(l.source == source_id for l in sources(project, adaptation_id))


def text_of(project: Any, chapter_id: str) -> str:
    _scope, ch = _chapter(project, chapter_id)
    return (getattr(ch, "content", "") or "") if ch is not None else ""


def is_changed(project: Any, link: Link) -> bool:
    """The source's text is not the text the link was made (or last
    reviewed) against. An edit put back exactly is no change."""
    return cb.fingerprint(text_of(project, link.source)) != link.print


def changed(project: Any, adaptation_id: str) -> List[Link]:
    return [l for l in sources(project, adaptation_id) if is_changed(project, l)]


# ── Writing ────────────────────────────────────────────────────────────

def _now() -> str:
    return datetime.now().strftime("%Y-%m-%dT%H:%M")


def _change(project: Any, fn) -> bool:
    def change(data):
        part = data.get(KEY, {})
        if not isinstance(part, dict):
            return                               # a newer app's shape: not ours to overwrite
        part = {k: (dict(v) if isinstance(v, dict) else v) for k, v in part.items()}
        fn(part)
        part = {k: v for k, v in part.items() if not (isinstance(v, dict) and not v)}
        if part:
            data[KEY] = part
        else:
            data.pop(KEY, None)
    return runtime._update(project, change)


def can_link(project: Any, adaptation_id: str, source_id: str) -> bool:
    """Two parts of different manuscripts of a saved project."""
    if project is None or not adaptation_id or not source_id or adaptation_id == source_id:
        return False
    if not getattr(project, "project_path", ""):
        return False
    a_scope, a = _chapter(project, adaptation_id)
    s_scope, s = _chapter(project, source_id)
    return a is not None and s is not None and (a_scope or None) != (s_scope or None)


def link(project: Any, adaptation_id: str, source_id: str) -> bool:
    """Mark ``adaptation_id`` as adapted from ``source_id``, against the
    source's text as it is now. True when it is linked."""
    if not can_link(project, adaptation_id, source_id):
        return False
    if is_linked(project, adaptation_id, source_id):
        return True
    p = cb.fingerprint(text_of(project, source_id))

    def fn(part):
        entry = part.get(adaptation_id) if isinstance(part.get(adaptation_id), dict) else {}
        entry[source_id] = {"print": p, "at": _now()}
        part[adaptation_id] = entry
    _change(project, fn)
    cb.pin([p])
    return is_linked(project, adaptation_id, source_id)


def unlink(project: Any, adaptation_id: str, source_id: str) -> bool:
    """Take the link away (the two parts are untouched). True when gone."""
    if not is_linked(project, adaptation_id, source_id):
        return True

    def fn(part):
        entry = part.get(adaptation_id)
        if isinstance(entry, dict):
            entry.pop(source_id, None)
    _change(project, fn)
    return not is_linked(project, adaptation_id, source_id)


def mark_reviewed(project: Any, adaptation_id: str,
                  source_ids: Optional[Iterable[str]] = None) -> bool:
    """The adaptation is up to date with its sources' text as it is now
    (``source_ids``: only these). True when something was marked."""
    todo = [l for l in changed(project, adaptation_id)
            if source_ids is None or l.source in set(source_ids)]
    if not todo:
        return False
    prints = {l.source: cb.fingerprint(text_of(project, l.source)) for l in todo}
    at = _now()

    def fn(part):
        entry = part.get(adaptation_id)
        for sid, p in prints.items():
            if isinstance(entry, dict) and isinstance(entry.get(sid), dict):
                entry[sid] = {**entry[sid], "print": p, "at": at}
    done = _change(project, fn)
    cb.pin(prints.values())
    return bool(done)


def involved(project: Any, chapter_id: str) -> Tuple[List[Link], List[Link]]:
    """(what it is adapted from, where it went): asked about before the
    part is deleted."""
    return sources(project, chapter_id), adaptations(project, chapter_id)


def forget_chapter(project: Any, chapter_id: str) -> Optional[bool]:
    """A part was deleted (after asking): its links, at either end, go.
    The other parts are untouched. None when it had none."""
    part = _part(project)
    if chapter_id not in part and not any(
            isinstance(v, dict) and chapter_id in v for v in part.values()):
        return None

    def fn(p):
        p.pop(chapter_id, None)
        for v in p.values():
            if isinstance(v, dict):
                v.pop(chapter_id, None)
    return _change(project, fn)


def links_of(project: Any, chapter_id: str) -> Dict[str, Any]:
    """A part's links as stored, at either end, to be kept beside it when it is
    deleted (LF.24); {} when it has none."""
    part = _part(project)
    mine = {"to": part.get(chapter_id) if isinstance(part.get(chapter_id), dict) else {},
            "from": {a: v[chapter_id] for a, v in part.items() if isinstance(v, dict) and chapter_id in v}}
    return {k: v for k, v in mine.items() if v}


def put_links(project: Any, chapter_id: str, kept: Dict[str, Any]) -> bool:
    """What :func:`links_of` gave, put back for ``chapter_id``: those whose other
    part is in the project, never over one that is there."""
    def here(other):
        return _chapter(project, other)[1] is not None

    def fn(p):
        for source, e in (kept.get("to") or {}).items():
            if here(source):
                p.setdefault(chapter_id, {}).setdefault(source, e)
        for adaptation, e in (kept.get("from") or {}).items():
            if here(adaptation):
                p.setdefault(adaptation, {}).setdefault(chapter_id, e)
    return _change(project, fn)


def follow_chapters(project: Any, renamed: Sequence[Tuple[str, str]]) -> Optional[bool]:
    """After a chapter move gave a chapter a new id: its links, at either
    end, use the new id (never over an entry already there). None when
    nothing needed changing; else whether the file was saved."""
    ids = {old: new for old, new in (renamed or []) if old != new}
    part = _part(project)
    if not ids or not part:
        return None
    if not any(a in ids or (isinstance(v, dict) and any(s in ids for s in v))
               for a, v in part.items()):
        return None

    def fn(p):
        for old, new in ids.items():
            if old in p and new not in p:
                p[new] = p.pop(old)
        for v in p.values():
            if isinstance(v, dict):
                for old, new in ids.items():
                    if old in v and new not in v:
                        v[new] = v.pop(old)
    return _change(project, fn)


# ── The saved copy, for Show what changed ─────────────────────────────

def saved_copy(project: Any, link: Link) -> Optional[Tuple[str, str]]:
    """(how to name it, its text): the app's own copy of the source's text
    as it was when the link was made or last reviewed: one of its saved
    copies (``backup_*.md``), else one of its drafts. None when none is
    kept any more."""
    _scope, ch = _chapter(project, link.source)
    if ch is None or not getattr(project, "project_path", ""):
        return None
    folder = getattr(ch, "folder_path", "") or ""
    if not folder:
        return None
    base = Path(project.project_path).parent / folder
    try:
        backups = ch._list_backups(Path(project.project_path).parent)
    except Exception:
        backups = []
    for dt, path in backups:
        text = _read(path)
        if text is not None and cb.fingerprint(text) == link.print:
            return f"Saved copy of {cb.label(dt).replace('  ', ' ')}", text
    for path in sorted(base.glob("revision_*.md"), reverse=True):
        text = _read(path)
        if text is not None and cb.fingerprint(text) == link.print:
            number = path.stem.split("_")[-1].lstrip("0") or "0"
            return f"Version #{number}", text
    return None


def _read(path: Path) -> Optional[str]:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def when(link: Link) -> str:
    """"28 Nov" (or "28 Nov 2025" in another year) for a link's time."""
    try:
        d = datetime.strptime(link.at[:16], "%Y-%m-%dT%H:%M")
    except ValueError:
        return ""
    same = d.year == datetime.now().year
    return f"{d.day} {d.strftime('%b')}" + ("" if same else f" {d.year}")
