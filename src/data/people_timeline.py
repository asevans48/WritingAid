"""Real people and the timeline of a true story (piece F.9).

In a true story (Journalism, Editorial series, or a project ticked "A true
story": ``project_kind.true_story``) the characters are real people and
the plot's events are what happened. Story ▸ Characters reads **People**
and Story ▸ Plot's events read **Timeline**: the same screens, with what a
real person and a dated event need.

**Where it is stored** (F.0 §4): ``<project>.kind.json`` beside the project
file (``project_kind.kind_path``, the file F.3 and F.10 also use), keyed by
character id and plot event id, **never** as fields on ``Character`` or
``PlotEvent`` (which would change every Novel file)::

    {"format_version": 1,
     "people": {"<character id>": {"role": "Council clerk",
                                   "on_record": "Spoke at the 3 May meeting",
                                   "source": "s1a2b3…", "say_as": "SHEE-vawn"}},
     "events": {"<event id>": {"date": "1962-03-04",
                               "chapters": ["<chapter id>", …],
                               "sources": ["s1a2b3…", …]}}}

* Only what the writer filled in is written; an empty field, and an entry
  left with nothing, is removed. The file is created only when the first
  thing is stored (``runtime._update``), written only through
  ``safe_store``; a newer version's file is read, never written.
* A source is kept as its **id** from ``<project>.sources.json`` (F.7),
  never a copy of its details: how to reach it and the notes are private
  and stay there. A deleted source leaves its id: shown as "(source
  deleted)".
* Nothing here reaches a model or an export: no prompt or export reads
  this module (a test greps ``src/ai`` and ``src/export``).
* A project that is not a true story never reads or writes any of this,
  and its Characters and Plot are as before. What was stored stays when
  the tick or the kind changes, and comes back with it (F.0 §5).

No Qt.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from src.data import runtime
from src.models import project_kind as pk
from src.utils import timeline_checks as tc

PEOPLE, EVENTS = "people", "events"
PERSON_TEXT = ("role", "on_record", "source", "say_as")
EVENT_TEXT = ("date",)
EVENT_LISTS = ("chapters", "sources")
DELETED_SOURCE = "(source deleted)"


def applies(project: Any) -> bool:
    """People and the Timeline are shown: a true story."""
    return project is not None and pk.true_story(project)


# ── Reading ────────────────────────────────────────────────────────────

def _part(project: Any, key: str) -> Dict[str, Dict[str, Any]]:
    data = runtime.load(project) if project is not None else {}
    part = data.get(key)
    return part if isinstance(part, dict) else {}


def person(project: Any, cid: str) -> Dict[str, str]:
    """A real person's fields ("" where none)."""
    entry = _part(project, PEOPLE).get(str(cid)) or {}
    if not isinstance(entry, dict):
        entry = {}
    return {k: str(entry.get(k) or "") for k in PERSON_TEXT}


def event(project: Any, eid: str) -> Dict[str, Any]:
    """An event's date (as typed), the chapters that tell it and its sources."""
    entry = _part(project, EVENTS).get(str(eid)) or {}
    if not isinstance(entry, dict):
        entry = {}
    out: Dict[str, Any] = {"date": str(entry.get("date") or "")}
    for k in EVENT_LISTS:
        v = entry.get(k)
        out[k] = [str(i) for i in v if isinstance(i, str)] if isinstance(v, list) else []
    return out


def when(project: Any, eid: str) -> Optional[tc.When]:
    return tc.parse_date(event(project, eid)["date"])


# ── Writing ────────────────────────────────────────────────────────────

def _set(project: Any, key: str, item_id: str, fields: Dict[str, Any],
         texts: Sequence[str], lists: Sequence[str] = ()) -> bool:
    if project is None or not item_id:
        return False

    def change(data):
        part = data.get(key)
        if not isinstance(part, dict):
            part = {}
        entry = dict(part.get(item_id) or {}) if isinstance(part.get(item_id), dict) else {}
        for k, v in fields.items():
            if k in texts:
                v = (v or "").strip() if isinstance(v, str) else ""
                if v:
                    entry[k] = v
                else:
                    entry.pop(k, None)
            elif k in lists:
                v = [str(i) for i in (v or []) if i]
                v = list(dict.fromkeys(v))
                if v:
                    entry[k] = v
                else:
                    entry.pop(k, None)
        if entry:
            part[item_id] = entry
        else:
            part.pop(item_id, None)
        if part:
            data[key] = part
        else:
            data.pop(key, None)
    return runtime._update(project, change)


def set_person(project: Any, cid: str, **fields: str) -> bool:
    """Store a real person's fields (``role``, ``on_record``, ``source``,
    ``say_as``); only those given change. Written only if something did."""
    return _set(project, PEOPLE, str(cid), fields, PERSON_TEXT)


def set_event(project: Any, eid: str, **fields: Any) -> bool:
    """Store an event's ``date`` (as typed), ``chapters`` and ``sources``."""
    return _set(project, EVENTS, str(eid), fields, EVENT_TEXT, EVENT_LISTS)


# ── What the screens show ──────────────────────────────────────────────

def source_label(project: Any, sid: str) -> str:
    """A source's name on the writer's own screen; "(source deleted)" when
    the id is no longer in the sources list."""
    if not sid:
        return ""
    try:
        from src.data import sources_store as store
        s = store.get(project, sid)
    except Exception:
        s = None
    if s is None:
        return DELETED_SOURCE
    from src.data import sources_store as store
    return store.shown_name(s)


def _chapters(project: Any) -> List[Tuple[Optional[str], Any, Any]]:
    out = []
    try:
        for scope, ms in project.iter_manuscripts():
            for ch in ms.chapters:
                out.append((scope, ms, ch))
    except Exception:
        pass
    return out


def chapter_choices(project: Any) -> List[Tuple[str, str]]:
    """(chapter id, "Chapter 3 · The Pier") for every chapter of every
    manuscript, in the kind's words; a novella's chapters say which."""
    rows = _chapters(project)
    several = len({id(ms) for _s, ms, _c in rows}) > 1
    out = []
    for scope, ms, ch in rows:
        n = int(getattr(ch, "number", 0) or 0)
        head = pk.say(project, f"Chapter {n}") if n else pk.say(project, "Chapter")
        title = (getattr(ch, "title", "") or "").strip()
        label = f"{head} · {title}" if title and title != head else head
        if several and scope is not None:
            label += f" ({getattr(ms, 'title', '') or ''})".replace(" ()", "")
        out.append((ch.id, label))
    return out


def chapter_label(project: Any, chid: str) -> str:
    return dict(chapter_choices(project)).get(chid, pk.say(project, "(chapter deleted)"))


def ordered(project: Any, events: Iterable[Any]) -> Tuple[List[Tuple[tc.When, Any]], List[Any]]:
    """The events in date order (ties kept in their plan order), and those
    with no date that can be read."""
    dated, undated = [], []
    for i, ev in enumerate(events):
        w = when(project, getattr(ev, "id", ""))
        if w is None:
            undated.append(ev)
        else:
            dated.append((w, i, ev))
    dated.sort(key=lambda t: (t[0].sort_key(), t[1]))
    return [(w, ev) for w, _i, ev in dated], undated


def _plot_events(project: Any) -> List[Any]:
    try:
        from src.models import plot_reading               # J.6: the manuscript worked on
        return list(plot_reading.plot_here(project).freytag_pyramid.events or [])
    except Exception:
        return []


def dated_events(project: Any) -> List[tc.Event]:
    """The timeline's dated events, as the date check reads them; empty for
    a project that is not a true story."""
    if not applies(project):
        return []
    out = []
    for ev in _plot_events(project):
        w = when(project, ev.id)
        if w is not None and (ev.title or "").strip():
            out.append(tc.Event(ev.id, ev.title, w))
    return out


def fingerprint(project: Any) -> str:
    """Part of the continuity check's cache key: "" unless a true story has
    dated events (so a Novel's keys are as before)."""
    events = dated_events(project)
    if not events or not tc.meets():
        return ""
    raw = json.dumps([[e.id, e.title, e.when.label()] for e in events])
    return "timeline:" + hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def told_differently(project: Any) -> Dict[str, List[Dict[str, str]]]:
    """For the Timeline's cards: event id → each place a chapter tells it
    differently ({"chapter", "quote", "message"}). Empty unless the check
    applies and meets its target."""
    events = dated_events(project)
    if not events or not tc.meets():
        return {}
    from src.data import script_marks
    out: Dict[str, List[Dict[str, str]]] = {}
    for _scope, _ms, ch in _chapters(project):
        text = script_marks.mask(project, (getattr(ch, "content", "") or "").replace("\r\n", "\n"))
        for c in tc.find(text, events):
            row = {"chapter": ch.id, "quote": c.quote, "message": c.message}
            out.setdefault(c.event_id, []).append(row)
            if c.other_id:
                out.setdefault(c.other_id, []).append(row)
    return out


def people_names(project: Any) -> List[str]:
    """The People's names (a true story's characters), for the claims check
    (F.8): a one-word name from People counts as a named person."""
    if not applies(project):
        return []
    return [c.name for c in (getattr(project, "characters", None) or [])
            if (getattr(c, "name", "") or "").strip()]


# ── Chapters that move (D.10) ──────────────────────────────────────────

def follow_chapters(project: Any, renamed: Sequence[Tuple[str, str]]) -> Optional[bool]:
    """After a chapter move gave a chapter a new id: each event that lists
    the old id lists the new one. None when nothing needed changing; else
    whether the file was saved."""
    ids = dict(renamed or [])
    if not ids:
        return None
    events = _part(project, EVENTS)
    if not any(i in ids for e in events.values() if isinstance(e, dict)
               for i in (e.get("chapters") or [])):
        return None

    def change(data):
        for e in (data.get(EVENTS) or {}).values():
            if isinstance(e, dict) and isinstance(e.get("chapters"), list):
                e["chapters"] = [ids.get(i, i) for i in e["chapters"]]
    return runtime._update(project, change)
