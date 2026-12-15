"""One gate for every question about a reply's quality (piece T.1b).

The writer, 11 Dec: "We should avoid in our tuning and collection
attempts from inundating users with prompts regarding the quality of
output." So every question the app puts to the writer about a reply's
quality, of any kind, in any feature, first asks :func:`may_ask`. A
feature may not ask any other way. The main way of answering is in bulk
(T.1c's *Look over replies*), which the writer opens themselves.

The limits (constants below):

* one question a day **in all kinds together**;
* none in a session's first :data:`FIRST_REPLIES` replies;
* at least :data:`BETWEEN` replies between two;
* none for :data:`NOT_NOW_DAYS` days after **Not now**;
* after :data:`IGNORED_IN_A_ROW` in a row left unanswered or answered
  **Not now**, none for :data:`PAUSE_DAYS` days (Settings says "Paused
  until 12 January · Ask again"; :func:`ask_again` lifts it).

An unanswered question is no signal, never a bad mark: it only counts
towards the pause.

The state is a small file in the app's own data folder
(``~/.creativeos/asking.json``; a scratch file in tests), written only
once a question has been asked. No Qt, no model.
"""

from __future__ import annotations

import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

# ── the limits ─────────────────────────────────────────────────────────
PER_DAY_SECONDS = 24 * 60 * 60     # one question a day, in all kinds together
FIRST_REPLIES = 5                  # none in a session's first five replies
BETWEEN = 10                       # at least ten replies between two
NOT_NOW_DAYS = 7                   # quiet after Not now
IGNORED_IN_A_ROW = 3               # three left or Not now in a row ...
PAUSE_DAYS = 30                    # ... pause for thirty days

V = 1
FILE_NAME = "asking.json"
DAY = 24 * 60 * 60

_lock = threading.Lock()
_session_replies = 0               # replies seen since the app started


def state_path() -> Path:
    return Path.home() / ".creativeos" / FILE_NAME


def _empty() -> Dict[str, Any]:
    return {"v": V, "last_asked": 0.0, "replies_since": 0, "quiet_until": 0.0,
            "paused_until": 0.0, "streak": 0, "open": ""}


def _read() -> Dict[str, Any]:
    from src.data import safe_store
    data = safe_store.load(state_path(), None, expect=dict)
    out = _empty()
    if isinstance(data, dict):
        for k, v in out.items():
            got = data.get(k, v)
            if isinstance(v, (int, float)) and isinstance(got, (int, float)) \
                    and not isinstance(got, bool):
                out[k] = type(v)(got)
            elif isinstance(v, str) and isinstance(got, str):
                out[k] = got[:40]
    return out


def _write(st: Dict[str, Any]) -> bool:
    from src.data import safe_store
    return safe_store.save(state_path(), st)


def _now(now: Optional[float]) -> float:
    return time.time() if now is None else float(now)


def note_reply() -> None:
    """A chat reply landed. Counted for the session always (in memory); for
    the gap between two questions only once a question has been asked (no
    file is written before that)."""
    global _session_replies
    with _lock:
        _session_replies += 1
        if not state_path().exists():
            return
        st = _read()
        if st["last_asked"]:
            st["replies_since"] = int(st["replies_since"]) + 1
            _write(st)


def session_replies() -> int:
    return _session_replies


def why_not(kind: str = "reply", now: Optional[float] = None) -> str:
    """"" when a question may be asked now; otherwise why not, in words
    (for the tests and the console, never shown as a mark)."""
    t = _now(now)
    if _session_replies <= FIRST_REPLIES:
        return "early in the session"
    st = _read()
    if st["paused_until"] and t < st["paused_until"]:
        return "paused"
    if st["quiet_until"] and t < st["quiet_until"]:
        return "not now"
    if st["last_asked"]:
        if t - st["last_asked"] < PER_DAY_SECONDS:
            return "one a day"
        if int(st["replies_since"]) < BETWEEN:
            return "too few replies since the last"
    return ""


def may_ask(kind: str = "reply", now: Optional[float] = None) -> bool:
    """Whether a question about a reply's quality may be put now, of any
    ``kind``, in any feature. Asks nothing and changes nothing."""
    try:
        with _lock:
            return why_not(kind, now) == ""
    except Exception as e:                                   # noqa: BLE001
        print(f"[asking] {type(e).__name__}")
        return False


def _streak(st: Dict[str, Any], t: float) -> None:
    st["streak"] = int(st["streak"]) + 1
    if st["streak"] >= IGNORED_IN_A_ROW:
        st["paused_until"] = t + PAUSE_DAYS * DAY
        st["streak"] = 0


def asked(kind: str = "reply", now: Optional[float] = None) -> None:
    """A question was put to the writer. One still open from before was
    left unanswered."""
    t = _now(now)
    with _lock:
        st = _read()
        if st["open"]:
            _streak(st, t)
        st["last_asked"] = t
        st["replies_since"] = 0
        st["open"] = str(kind)[:40] or "reply"
        _write(st)


def answered(kind: str = "reply", now: Optional[float] = None) -> None:
    with _lock:
        st = _read()
        st["streak"] = 0
        st["open"] = ""
        _write(st)


def not_now(kind: str = "reply", now: Optional[float] = None) -> None:
    """**Not now**: nothing more for seven days; it counts towards the pause."""
    t = _now(now)
    with _lock:
        st = _read()
        st["quiet_until"] = t + NOT_NOW_DAYS * DAY
        st["open"] = ""
        _streak(st, t)
        _write(st)


def left(kind: str = "reply", now: Optional[float] = None) -> None:
    """The question went by unanswered (the next message was sent): no
    signal, but it counts towards the pause."""
    t = _now(now)
    with _lock:
        st = _read()
        if not st["open"]:
            return
        st["open"] = ""
        _streak(st, t)
        _write(st)


def paused_until(now: Optional[float] = None) -> Optional[float]:
    t = _now(now)
    try:
        st = _read() if state_path().exists() else _empty()
    except Exception:                                        # noqa: BLE001
        return None
    return st["paused_until"] if st["paused_until"] and t < st["paused_until"] else None


def paused_words(now: Optional[float] = None) -> str:
    """"Paused until 12 January", or "" when not paused."""
    until = paused_until(now)
    if until is None:
        return ""
    d = datetime.fromtimestamp(until)
    return f"Paused until {d.day} {d.strftime('%B')}"


def ask_again(now: Optional[float] = None) -> None:
    """**Ask again**: the pause and Not now's quiet are lifted."""
    with _lock:
        if not state_path().exists():
            return
        st = _read()
        st["paused_until"] = 0.0
        st["quiet_until"] = 0.0
        st["streak"] = 0
        _write(st)


def _reset_for_tests(session_replies: int = 0) -> None:
    global _session_replies
    _session_replies = session_replies


# ═══════════════════════════════════════════════════════════════════════
# Asked seldom, answered together: the waiting list (piece T.1c)
# ═══════════════════════════════════════════════════════════════════════
#
# While *Tune the model's settings from my use* is on, a reply that could
# teach something is noted quietly: **where the app already keeps it**
# (the project's path, the chat's id and the turn, and a short check that
# it is still the same reply), its kind, the episode it belongs to, how
# much an answer would teach (``worth``) and when. **No text, no title,
# no name**: :func:`offer` refuses a value with a space in it. The writer
# looks over a handful together, when they choose (``src/ui/look_over.py``,
# opened from a link in the chat). The list is kept in the app's own data
# folder (``~/.creativeos/asking_waiting.json``; a scratch file in tests),
# written only once a reply is noted.

import hashlib
import math
import os
from dataclasses import dataclass, field
from typing import Callable, List, Sequence, Tuple

WAITING_NAME = "asking_waiting.json"
MOST_WAITING = 40                  # at most forty wait
KEEP_DAYS = 30                     # anything older falls off
LEAST_WORDS = 40                   # a reply under forty words is never noted
PER_TASK = 3                       # no more than three of one kind of task in a pick ...
TODAY_SHARE = 10                   # ... and one in ten written with today's own settings
WORTH_TRYING = 1.0                 # a reply written with a setting being tried
WORTH_TODAY = 0.3                  # any other (until T.5 gives the policy's ``unsure``)
ALL_FINE_SHARE = 0.5               # These were all fine: half the worth of one answer
WHERE = "looked_over"              # kept beside an answer given in the box

_ID_KEYS = ("chat", "turn", "check")   # where a chat reply is kept


def waiting_path() -> Path:
    """Beside the question's state (and so a scratch file in every test)."""
    return state_path().with_name(WAITING_NAME)


# ── the kinds ──────────────────────────────────────────────────────────

class _Mark:
    def __init__(self, name: str):
        self.name = name

    def __repr__(self) -> str:                               # pragma: no cover
        return self.name


GONE = _Mark("GONE")               # the reply is no longer where it was: dropped
UNKNOWN = _Mark("UNKNOWN")         # cannot tell now (a file unreadable): kept, not shown


@dataclass
class Text:
    """A reply's words, read from where the app keeps them, held only while
    the box is open. ``name`` fills a kind's ``{name}`` (T.6: whose voice
    the answer was in), "" when the kind has none."""
    asked: str
    reply: str
    name: str = ""


@dataclass
class Kind:
    """One kind of reply the box can show. A later piece adds a kind with
    :func:`register` without touching the box (T.6: the interview)."""
    name: str
    question: str                                  # the words before the answers
    answers: Tuple[Tuple[str, str, float], ...]    # (key, label, worth)
    read: Callable[[Dict[str, Any], Any], Any]     # (entry, source) -> Text | GONE | UNKNOWN
    all_fine: str = "good"                         # what These were all fine marks
    tips: Dict[str, str] = field(default_factory=dict)

    def worth(self, key: str) -> Optional[float]:
        for k, _label, w in self.answers:
            if k == key:
                return float(w)
        return None

    def label(self, key: str) -> str:
        for k, label, _w in self.answers:
            if k == key:
                return label
        return key


KINDS: Dict[str, Kind] = {}


def register(kind: Kind) -> None:
    KINDS[kind.name] = kind


def kinds() -> Dict[str, Kind]:
    """The registry: each kind's question, answers and their worth, and how
    to read its text."""
    return dict(KINDS)


def check_of(text: str) -> str:
    """A short check that a reply is still the one noted (not its words)."""
    return hashlib.sha1((text or "").encode("utf-8")).hexdigest()[:12]


def _read_chat(entry: Dict[str, Any], source: Any = None) -> Any:
    """A chat reply from ``<project>.chats.json`` (or the open project's
    chats, ``source``, a ``chat_sessions.Chats``): what was asked (the
    writer's message before it) and the reply. ``GONE`` when its chat was
    deleted or the reply is not there any more."""
    from src.ai import chat_sessions as cs
    chats = source
    if chats is None:
        path = cs.path_for(str(entry.get("project") or ""))
        if path is None or not path.exists():
            return GONE
        chats = cs.Chats(str(entry.get("project") or ""))
    if getattr(chats, "unreadable", ""):
        return UNKNOWN                                       # rule 15: unreadable is not empty
    c = chats.get(str(entry.get("chat") or ""))
    if c is None:
        return GONE
    shown = list(getattr(c, "shown", None) or [])
    turn = int(entry.get("turn", -1) or 0)
    want = str(entry.get("check") or "")
    order = ([turn] if 0 <= turn < len(shown) else []) + [i for i in range(len(shown)) if i != turn]
    for i in order:
        m = shown[i]
        if m.get("sender") in ("You", "note") or check_of(m.get("text", "")) != want:
            continue
        asked = next((shown[j].get("text", "") for j in range(i - 1, -1, -1)
                      if shown[j].get("sender") == "You"), "")
        return Text(asked=str(asked or ""), reply=str(m.get("text", "") or ""))
    if turn >= len(shown):
        return UNKNOWN                                       # not yet kept with its chat
    return GONE


register(Kind(
    name="chat",
    question="How was this reply?",
    answers=(("good", "Good", 1.0), ("flat", "Flat", -0.5), ("rambling", "Rambling", -0.5),
             ("repeats", "Repeats itself", -0.5), ("off_point", "Off the point", -0.5)),
    read=_read_chat,
))


def _read_interview(entry: Dict[str, Any], source: Any = None) -> Any:
    """T.6: an interview answer from the project's kept interviews
    (``character_interview.stored``): the question, the answer and whose
    voice it was in. ``GONE`` when the interview was deleted or the
    answer is not there any more; ``UNKNOWN`` when the file cannot be
    read now (rule 15: unreadable is not empty)."""
    import json
    from types import SimpleNamespace
    from src.ai import character_interview as ci
    from src.data import readiness_state as rs
    path = str(entry.get("project") or "")
    if not path:
        return GONE
    proj = SimpleNamespace(project_path=path)
    try:
        f = rs.read_path(proj)
        if f.exists():
            json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return UNKNOWN
    kept = ci.stored(proj, str(entry.get("character") or ""))
    iv = next((i for i in kept if i.get("id") == entry.get("interview")), None)
    if iv is None:
        return GONE
    turns = [t for t in iv.get("turns") or [] if isinstance(t, dict)]
    want = str(entry.get("check") or "")
    turn = int(entry.get("turn", -1) or 0)
    order = ([turn] if 0 <= turn < len(turns) else []) + [i for i in range(len(turns))
                                                          if i != turn]
    for i in order:
        t = turns[i]
        if t.get("answer") and not t.get("ooc") and check_of(t.get("answer", "")) == want:
            return Text(asked=str(t.get("question") or ""), reply=str(t.get("answer") or ""),
                        name=str(iv.get("name") or ""))
    return GONE


register(Kind(
    name="interview",
    question="Did that sound like {name}?",
    answers=(("like", "Like them", 1.0), ("unlike", "Not like them", -0.5)),
    read=_read_interview,
    all_fine="like",
    tips={"like": "Like them: the answer sounded like this character.",
          "unlike": "Not like them: the answer did not sound like this character."},
))


# ── the list ───────────────────────────────────────────────────────────

def _project_key(project: Any) -> str:
    path = project if isinstance(project, str) else getattr(project, "project_path", "")
    if not path:
        return ""
    try:
        return os.path.abspath(str(path))
    except Exception:                                        # noqa: BLE001
        return str(path)


def _plain_id(value: Any) -> bool:
    """An id, a number or a short word: never text (no space, short)."""
    if isinstance(value, bool) or value is None:
        return True
    if isinstance(value, (int, float)):
        return isinstance(value, int) or math.isfinite(value)
    return isinstance(value, str) and len(value) <= 40 and not any(c.isspace() for c in value)


def _load() -> List[Dict[str, Any]]:
    from src.data import safe_store
    data = safe_store.load(waiting_path(), None, expect=dict)
    rows = data.get("waiting") if isinstance(data, dict) else None
    return [r for r in (rows or []) if isinstance(r, dict) and r.get("id")]


def _save(rows: List[Dict[str, Any]]) -> bool:
    from src.data import safe_store
    return safe_store.save(waiting_path(), {"v": V, "waiting": rows})


def _trim(rows: List[Dict[str, Any]], t: float) -> List[Dict[str, Any]]:
    rows = [r for r in rows if t - float(r.get("when", 0) or 0) <= KEEP_DAYS * DAY]
    if len(rows) > MOST_WAITING:                 # the least teaching (then the oldest) fall off
        rows.sort(key=lambda r: (float(r.get("worth", 0) or 0), float(r.get("when", 0) or 0)),
                  reverse=True)
        rows = rows[:MOST_WAITING]
    return rows


def offer(kind: str, episode: str, project: Any, where: Dict[str, Any], *, words: int = 0,
          own_answers: bool = False, worth: Optional[float] = None, today: bool = True,
          task: str = "", found: str = "", now: Optional[float] = None) -> bool:
    """Note a reply that could teach something. Never noted: with *Tune the
    model's settings from my use* off; in a project that keeps its ratings
    to itself (or is kept on the writer's own machines), whose replies have
    no episode; a reply under :data:`LEAST_WORDS` words; a reply that
    carries its own answers. ``where`` holds ids only (never text)."""
    try:
        from src.ai.sampling import log, switches
        if not switches.tuning_on() or kind not in KINDS:
            return False
        if not episode or not _plain_id(episode) or own_answers or words < LEAST_WORDS:
            return False
        if not log.may_log(project if not isinstance(project, str) else None):
            return False
        key = _project_key(project)
        if not key:
            return False
        if not all(_plain_id(where.get(k)) for k in where) or not all(
                _plain_id(v) for v in (task, found)):
            return False
        t = _now(now)
        w = float(worth if worth is not None else (WORTH_TODAY if today else WORTH_TRYING))
        row = {"id": episode, "kind": kind, "project": key, "task": task or kind,
               "worth": round(w, 4), "today": bool(today), "when": round(t, 3)}
        if found:
            row["found"] = found
        row.update({k: where[k] for k in where if k not in row})
        with _lock:
            rows = [r for r in _load() if r.get("id") != episode]
            rows.append(row)
            return _save(_trim(rows, t))
    except Exception as e:                                   # noqa: BLE001
        print(f"[asking] could not note a reply: {type(e).__name__}")
        return False


def _read_entry(entry: Dict[str, Any], source: Any = None) -> Any:
    kind = KINDS.get(str(entry.get("kind") or ""))
    if kind is None:
        return UNKNOWN
    try:
        return kind.read(entry, source)
    except Exception as e:                                   # noqa: BLE001
        print(f"[asking] could not read a waiting reply: {type(e).__name__}")
        return UNKNOWN


def waiting(project: Any, now: Optional[float] = None, source: Any = None,
            check: bool = True) -> List[Dict[str, Any]]:
    """The open project's waiting replies. With ``check``, a reply that is
    no longer where it was is dropped without a word, and anything older
    than thirty days falls off."""
    key = _project_key(project)
    if not key:
        return []
    t = _now(now)
    try:
        with _lock:
            if not waiting_path().exists():
                return []
            rows = _load()
            kept = _trim(rows, t)
            mine = [r for r in kept if r.get("project") == key]
            if check:
                gone = {r["id"] for r in mine if _read_entry(r, source) is GONE}
                if gone:
                    kept = [r for r in kept if r["id"] not in gone]
                    mine = [r for r in mine if r["id"] not in gone]
            if len(kept) != len(rows):
                _save(kept)
            return mine
    except Exception as e:                                   # noqa: BLE001
        print(f"[asking] waiting: {type(e).__name__}")
        return []


def count(project: Any, source: Any = None, now: Optional[float] = None) -> int:
    return len(waiting(project, now, source))


def pick(project: Any, n: int = 10, exclude: Sequence[str] = (), source: Any = None,
         now: Optional[float] = None) -> List[Dict[str, Any]]:
    """Which to show: the open project's only; the most teaching first; no
    more than :data:`PER_TASK` of one kind of task while others wait; one
    in :data:`TODAY_SHARE` written with today's own settings, so answers
    have something to be compared with."""
    skip = set(exclude)
    rows = [r for r in waiting(project, now, source) if r["id"] not in skip]
    rows.sort(key=lambda r: (-float(r.get("worth", 0) or 0), -float(r.get("when", 0) or 0)))
    chosen: List[Dict[str, Any]] = []
    per: Dict[str, int] = {}
    for r in rows:
        if len(chosen) >= n:
            break
        task = str(r.get("task") or r.get("kind") or "")
        if per.get(task, 0) < PER_TASK:
            chosen.append(r)
            per[task] = per.get(task, 0) + 1
    for r in rows:                               # one kind alone waits: the rest of it
        if len(chosen) >= n:
            break
        if r not in chosen:
            chosen.append(r)
    need = math.ceil(len(chosen) / TODAY_SHARE) if chosen else 0
    have = sum(1 for r in chosen if r.get("today"))
    spare = [r for r in rows if r.get("today") and r not in chosen]
    while have < need and spare:
        out = next((r for r in reversed(chosen) if not r.get("today")), None)
        if out is None:
            break
        chosen[chosen.index(out)] = spare.pop(0)
        have += 1
    chosen.sort(key=lambda r: (-float(r.get("worth", 0) or 0), -float(r.get("when", 0) or 0)))
    return chosen


def read(entry: Dict[str, Any], source: Any = None) -> Any:
    """The entry's words (:class:`Text`), or ``GONE`` / ``UNKNOWN``."""
    return _read_entry(entry, source)


def done(ids: Sequence[str]) -> None:
    """**Done**: every row shown leaves the list, answered or not."""
    gone = set(ids)
    if not gone:
        return
    with _lock:
        if not waiting_path().exists():
            return
        rows = _load()
        kept = [r for r in rows if r.get("id") not in gone]
        if len(kept) != len(rows):
            _save(kept)


def drop(ids: Sequence[str]) -> None:
    done(ids)


def answer_record(kind: str, key: str, *, all_fine: bool = False) -> Optional[Dict[str, Any]]:
    """The answer joined to the episode (``log.join_human``): its label, its
    worth (half for *These were all fine*) and :data:`WHERE` beside it."""
    k = KINDS.get(kind)
    worth = k.worth(key) if k is not None else None
    if worth is None:
        return None
    rec: Dict[str, Any] = {"label": key, "worth": worth * (ALL_FINE_SHARE if all_fine else 1.0),
                           "where": WHERE}
    if all_fine:
        rec["all_fine"] = True
    return rec


def forget_waiting() -> bool:
    """*Delete what was learned…* (T.1b) empties the waiting list too."""
    with _lock:
        try:
            waiting_path().unlink()
        except FileNotFoundError:
            pass
        except OSError as e:
            print(f"[asking] could not empty the waiting list: {type(e).__name__}")
            return False
    return not waiting_path().exists()
