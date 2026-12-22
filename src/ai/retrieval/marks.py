"""The writer's word on what was found (piece X.5).

Tuning the search needs something to learn from. This module keeps it,
and tunes nothing (X.8 does).

* **The tick** (:func:`on`, :func:`set_on`): Settings ▸ Data Collection ▸
  *Tune what the app finds from my use*, off until ticked
  (``tune_found_from_use`` in the app's settings). :func:`on` is its only
  reader. With it off nothing here writes anything.
* **The log** (:func:`log`, :func:`read_log`, :func:`forget_log`): one JSON
  line a reply that searched, in the app's own data folder
  (``~/.creativeos/found_log.jsonl``)::

      {v, reply, when, task, tier, scope_kind, query: {names: n, terms: n},
       items: [{kind, rank, parts: {...}, tokens, neighbour}], marks: []}

  and one line for each mark or quiet signal, tied to the reply by its id
  and to an item only by its rank in that reply::

      {v, reply, when, mark | signal, rank, kind, weight}

  **No text, no names, no ids that name an item.** Nothing is logged for a
  project that keeps its ratings to itself (``ratings_privacy``) or is kept
  on the writer's own machines (``own_machines.kept``).
* **A project's marks** (:func:`project`, :func:`mark`,
  :func:`toggle_missing`): ``<project>.found.json`` beside the project,
  written through ``safe_store`` and **only when the writer marks
  something**::

      {v: 1, not_for: [{item, task}], should_find: [{item, names: [...], task}]}

  ``item`` is the index's id for the item (``kind:source id``). A project
  never marked has no such file. An unreadable file is set aside by
  ``safe_store.load`` (the writer is told once) and no marks are used until
  a new one is made. A project not yet saved keeps no marks.
* **Quiet signals** (weight :data:`WEAK`, never shown): the reply names a
  found item; the model searched the project itself during the reply; the
  writer searched the project within two minutes of the reply
  (:func:`searched`); the chat's own rating (:func:`rated`). T.1b's chat
  question is not built yet: it calls :func:`signal` when it is.

No Qt here.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

SETTING = "tune_found_from_use"
TICK = "Tune what the app finds from my use"
TIP = ("Keep a note, in this computer's own data folder, of which kinds of item each chat "
       "reply was given and what you said about them (Useful, Not for this, Something "
       "missing). No words of your project and no names are kept. Projects that keep their "
       "ratings to themselves, or are kept on your own machines, are never noted. Not for "
       "this and Something missing change what that project finds at once; what is learned "
       "from the note changes what is found only once you choose Tuned from my use below.")
FORGET = "Delete what was learned about finding…"
LOG_NAME = "found_log.jsonl"
SIDE = "found"                         # <project>.found.json
VERSION = 1
WEAK = 0.2
SOON = 120.0                           # seconds: "searched straight after the reply"

USEFUL, NOT_FOR, SHOULD_FIND = "useful", "not_for", "should_find"
#: The chat's search tools that search the project (the model "had to look itself").
SELF_SEARCH = frozenset({
    "search_project", "find_in_manuscript", "lookup_character", "lookup_subplot",
    "lookup_worldbuilding", "lookup_plot_event", "lookup_chapter", "lookup_tension",
    "lookup_theme",
})

_lock = threading.RLock()
_replies: Dict[str, "Reply"] = {}       # reply id -> reply (this session only)
_last: Dict[str, "Reply"] = {}          # project key -> its last reply
_KEEP = 50


# ── The tick ───────────────────────────────────────────────────────────

def _config():
    from src.config.creativeos_config import get_creativeos_config
    return get_creativeos_config()


def on() -> bool:
    """Whether the writer has ticked *Tune what the app finds from my use*."""
    try:
        return bool(_config().get(SETTING, False))
    except Exception:
        return False


def set_on(value: bool) -> None:
    _config().set(SETTING, bool(value))


# ── Who may be logged ──────────────────────────────────────────────────

def _private(project: Any) -> bool:
    """A project that keeps its ratings to itself or stays on the writer's
    own machines: never logged (its own marks still work)."""
    if project is None:
        return False
    try:
        from src.data import ratings_privacy
        if ratings_privacy.is_private(project):
            return True
    except Exception:
        pass
    try:
        from src.ai import own_machines
        if getattr(project, "project_path", "") and own_machines.kept(project):
            return True
    except Exception:
        pass
    return False


def may_log(project: Any) -> bool:
    return on() and not _private(project)


# ── The log ────────────────────────────────────────────────────────────

def log_path() -> Path:
    """The app's log of what was found (its own data folder, never a project's)."""
    return Path.home() / ".creativeos" / LOG_NAME


def log(record: Dict[str, Any]) -> bool:
    """Append one line to the log while the tick is on. Returns whether it
    was written. The caller has already left out private projects."""
    if not on() or not isinstance(record, dict):
        return False
    path = log_path()
    try:
        line = json.dumps(record, sort_keys=True, ensure_ascii=False)
        with _lock:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
                f.flush()
                os.fsync(f.fileno())
        return True
    except Exception as e:                       # noqa: BLE001
        print(f"[found marks] could not write the log: {e}")
        return False


def read_log() -> List[Dict[str, Any]]:
    """Every line of the log (for X.8). A line that cannot be read (a write
    cut short) is skipped; the file is never changed here."""
    path = log_path()
    out: List[Dict[str, Any]] = []
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return out
    for raw in text.splitlines():
        raw = raw.strip()
        if not raw:
            continue
        try:
            row = json.loads(raw)
        except ValueError:
            continue
        if isinstance(row, dict):
            out.append(row)
    return out


def forget_log() -> bool:
    """Delete the app's log (Settings ▸ *Delete what was learned…*, asked
    first by the screen). Never a project's marks. True when it is gone."""
    path = log_path()
    with _lock:
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        except OSError as e:
            print(f"[found marks] could not delete the log: {e}")
            return False
    return not path.exists()


def has_log() -> bool:
    return log_path().exists()


# ── One reply's record ─────────────────────────────────────────────────

@dataclass
class Reply:
    """A reply that searched, as this session keeps it (never stored with
    its items: what a reply was given is not kept after the app closes)."""
    id: str
    task: str
    project: Any
    found: Any
    when: float
    tier: str = ""
    marks: Dict[str, str] = field(default_factory=dict)     # item key -> USEFUL / NOT_FOR
    missing: List[str] = field(default_factory=list)        # item ids marked should_find
    searched_after: bool = False


def _neighbour(item: Any) -> str:
    if getattr(item, "why", "match") == "match":
        return ""
    via = str(getattr(item, "via", "") or "")
    m = re.search(r"(\d+) hops\b", via)
    return f"hop{m.group(1)}" if m else "hop1"


def _tokens(text: str) -> int:
    try:
        from src.ai import context_budget
        return int(context_budget.count(None, text or ""))
    except Exception:
        return len(text or "") // 4


def _scope_kind(project: Any) -> str:
    try:
        from src.models import project_kind
        return str(project_kind.kind_of(project) or "")
    except Exception:
        return ""


def reply_line(found: Any, reply_id: str, *, tier: str = "", scope_kind: str = "",
               when: Optional[float] = None) -> Dict[str, Any]:
    """The log's line for one reply: what kinds were given, where, and the
    numbers behind each score. No text, no names, no ids."""
    items = []
    for it in list(getattr(found, "items", None) or []):
        row = {
            "kind": str(it.kind),
            "rank": int(it.rank),
            "parts": {k: round(float(v), 6) for k, v in (it.parts or {}).items()
                      if isinstance(v, (int, float))},
            "tokens": _tokens(getattr(it, "text", "")),
            "neighbour": _neighbour(it),
        }
        # X.8, only where it says something: its place as built when tuning
        # moved it, its learned correction ("would have" while as built),
        # and an item put first at the writer's word.
        built = int(getattr(it, "built", 0) or 0)
        if built and built != row["rank"]:
            row["built"] = built
        tune_ = float(getattr(it, "tune", 0.0) or 0.0)
        if tune_:
            row["would"] = round(tune_, 6)
        if getattr(it, "pinned", False):
            row["word"] = "first"
        items.append(row)
    line = {
        "v": VERSION,
        "reply": reply_id,
        "when": round(float(when if when is not None else time.time()), 3),
        "task": str(getattr(found, "task", "") or ""),
        "tier": str(tier or ""),
        "scope_kind": str(scope_kind or ""),
        "query": {"names": len(getattr(found, "query_names", None) or ()),
                  "terms": int(getattr(found, "query_terms", 0) or 0)},
        "items": items,
        "marks": [],
    }
    tuning = getattr(found, "tuning", None)
    if isinstance(tuning, dict) and tuning:
        line["tuning"] = dict(tuning)                 # X.8: levels 2 and 3, applied or not
    return line


def _project_key(project: Any) -> str:
    pp = str(getattr(project, "project_path", "") or "")
    return pp or f"id:{id(project)}"


def new_reply(project: Any, found: Any, *, tier: str = "", response: str = "",
              lookup_log: Any = None, when: Optional[float] = None) -> Optional[Reply]:
    """A reply that searched has landed: keep it for the Preview, log its
    line (tick on, not a private project) and its quiet signals. None when
    the reply did not search."""
    if found is None:
        return None
    when = float(when if when is not None else time.time())
    reply = Reply(id=uuid.uuid4().hex[:16], task=str(getattr(found, "task", "") or "chat"),
                  project=project, found=found, when=when, tier=str(tier or ""))
    with _lock:
        _replies[reply.id] = reply
        while len(_replies) > _KEEP:
            _replies.pop(next(iter(_replies)))
        _last[_project_key(project)] = reply
    if may_log(project):
        log(reply_line(found, reply.id, tier=reply.tier, scope_kind=_scope_kind(project),
                       when=when))
        for it in named_items(project, found, response):
            signal(reply, "named", it)
        if searched_itself(lookup_log):
            signal(reply, "searched_itself")
    return reply


def reply(reply_id: str) -> Optional[Reply]:
    with _lock:
        return _replies.get(reply_id or "")


def last_reply(project: Any) -> Optional[Reply]:
    with _lock:
        return _last.get(_project_key(project))


def _line(reply_: Reply, what: str, key: str, item: Any = None, kind: str = "",
          weight: float = 1.0, **extra: Any) -> Dict[str, Any]:
    row: Dict[str, Any] = {"v": VERSION, "reply": reply_.id,
                           "when": round(time.time(), 3), key: what,
                           "rank": int(getattr(item, "rank", 0) or 0) if item is not None else 0,
                           "kind": str(getattr(item, "kind", "") or kind or ""),
                           "weight": weight}
    row.update(extra)
    return row


def signal(reply_: Optional[Reply], what: str, item: Any = None, kind: str = "",
           **extra: Any) -> bool:
    """A quiet signal (weight :data:`WEAK`), logged, never shown."""
    if reply_ is None or not may_log(reply_.project):
        return False
    return log(_line(reply_, what, "signal", item, kind, WEAK, **extra))


def named_items(project: Any, found: Any, response: str) -> List[Any]:
    """The found items the reply names, by ``canon_index``'s names (a
    character's other names too). Text from a chapter has no name to say."""
    if not response:
        return []
    from src.ai import canon_index, search_kinds as sk
    named = []
    chars = {(getattr(c, "name", "") or "").strip().lower(): c
             for c in (getattr(project, "characters", None) or [])}
    for it in list(getattr(found, "items", None) or []):
        if it.kind in sk.CHAPTER or it.kind in sk.REFERENCE or it.kind == "library":
            continue
        name = (it.name or "").strip()
        if not name:
            continue
        variants = canon_index._name_variants(name)
        c = chars.get(name.lower())
        if c is not None:
            try:
                variants += [a for a in canon_index.character_aliases(c) if a]
            except Exception:
                pass
        try:
            if canon_index._mention_regex(variants).search(response):
                named.append(it)
        except re.error:
            continue
    return named


def searched_itself(lookup_log: Any) -> bool:
    """The model used its own search of the project during the reply."""
    for r in list(lookup_log or []):
        calls = r.get("calls") if isinstance(r, dict) else None
        for c in list(calls or ([r] if isinstance(r, dict) and r.get("tool") else [])):
            if isinstance(c, dict) and c.get("tool") in SELF_SEARCH:
                return True
    return False


def searched(project: Any, now: Optional[float] = None) -> bool:
    """The writer searched the project: a quiet signal on the last reply
    when it came within two minutes of it (once a reply)."""
    r = last_reply(project)
    now = float(now if now is not None else time.time())
    if r is None or r.searched_after or now - r.when > SOON or now < r.when:
        return False
    r.searched_after = True
    return signal(r, "searched_after")


def rated(reply_id: str, rating: str) -> bool:
    """The chat's own rating of a reply, as a quiet signal on what it was given."""
    return signal(reply(reply_id), f"rating:{rating}")


# ── A project's marks: <project>.found.json ────────────────────────────

def path(project: Any) -> Optional[Path]:
    """Where this project's marks are kept, or None (a project not yet saved)."""
    if not str(getattr(project, "project_path", "") or ""):
        return None
    from src.data import state_files
    return state_files.own_path(project, SIDE, SIDE)


def _empty() -> Dict[str, Any]:
    return {"v": VERSION, "not_for": [], "should_find": []}


def project(project_: Any) -> Dict[str, Any]:
    """The project's marks (for X.8): ``{v, not_for, should_find}``. Missing:
    none. Unreadable: set aside by ``safe_store`` (the writer is told once),
    and none."""
    p = path(project_)
    if p is None or not p.exists():
        return _empty()
    from src.data import safe_store
    data = safe_store.load(p, _empty(), expect=dict)
    out = dict(data)
    for k in ("not_for", "should_find"):
        rows = data.get(k)
        out[k] = [r for r in rows if isinstance(r, dict) and r.get("item")] \
            if isinstance(rows, list) else []
    out.setdefault("v", VERSION)
    return out


def _save(project_: Any, data: Dict[str, Any]) -> bool:
    p = path(project_)
    if p is None:
        return False
    from src.data import safe_store
    with _lock:
        return bool(safe_store.save(p, data))


def not_for(project_: Any, item_id: str, task: str) -> bool:
    """Whether the writer has said this item is not for this task here."""
    return any(r.get("item") == item_id and r.get("task") == task
               for r in project(project_).get("not_for", []))


def _set_not_for(project_: Any, item_id: str, task: str, value: bool) -> bool:
    if path(project_) is None:
        return False
    with _lock:
        data = project(project_)
        rows = [r for r in data["not_for"]
                if not (r.get("item") == item_id and r.get("task") == task)]
        if value:
            rows.append({"item": item_id, "task": task})
        if rows == data["not_for"] and path(project_).exists():
            return True
        data["not_for"] = rows
        return _save(project_, data)


def state(reply_: Reply, item: Any) -> str:
    """The mark shown beside an item: USEFUL, NOT_FOR or ""."""
    got = reply_.marks.get(item.key, "")
    if got:
        return got
    try:
        if not_for(reply_.project, item.id, reply_.task):
            reply_.marks[item.key] = NOT_FOR
            return NOT_FOR
    except Exception:
        pass
    return ""


def mark(reply_: Reply, item: Any, what: str) -> str:
    """The writer clicked *Useful* or *Not for this* beside ``item``. A
    second click on the same takes it back. Returns the mark now shown.
    Nothing happens with the tick off."""
    if not on() or reply_ is None or what not in (USEFUL, NOT_FOR):
        return ""
    before = state(reply_, item)
    after = "" if before == what else what
    if after:
        reply_.marks[item.key] = after
    else:
        reply_.marks.pop(item.key, None)
    if before == NOT_FOR or after == NOT_FOR:
        _set_not_for(reply_.project, item.id, reply_.task, after == NOT_FOR)
    if may_log(reply_.project):
        if before:
            log(_line(reply_, before, "mark", item, taken_back=True))
        if after:
            log(_line(reply_, after, "mark", item))
    return after


def toggle_missing(reply_: Reply, item_id: str, kind: str = "") -> bool:
    """The writer picked an item that should have been found (or picked it
    again: taken back). Returns whether it is marked now."""
    if not on() or reply_ is None or not item_id:
        return False
    names = list(getattr(reply_.found, "query_names", None) or [])
    now = item_id not in reply_.missing
    if now:
        reply_.missing.append(item_id)
    else:
        reply_.missing.remove(item_id)
    if path(reply_.project) is not None:
        with _lock:
            data = project(reply_.project)
            rows = [r for r in data["should_find"]
                    if not (r.get("item") == item_id and r.get("task") == reply_.task)]
            if now:
                rows.append({"item": item_id, "names": names, "task": reply_.task})
            data["should_find"] = rows
            _save(reply_.project, data)
    if may_log(reply_.project):
        log(_line(reply_, SHOULD_FIND, "mark", None, kind, **({} if now else
                                                               {"taken_back": True})))
    return now


def _reset_for_tests() -> None:
    with _lock:
        _replies.clear()
        _last.clear()


__all__ = ["on", "set_on", "log", "read_log", "forget_log", "new_reply", "reply",
           "last_reply", "signal", "searched", "rated", "project", "mark",
           "toggle_missing", "state", "not_for", "path", "log_path", "Reply"]

