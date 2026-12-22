"""``<project>.interviews.json``: an interview brought in for a source (piece
Z.9; articles_and_papers.md, *Private stays private*, *What is stored*).

A journalist's quotes come from interviews. The writer attaches an
interview's transcript to a **source** of a true story, reads it, and picks
quotes from it. The transcript is private: it is not a part, it is **never
sent to a model and never exported**. No module under ``src/ai`` or
``src/export`` imports this one (a test searches for it); the project's
private values (``private_terms``) include the interview's turns, so a
turn pasted whole into what is sent is taken out as a source's notes are.

The file is made only when the writer brings an interview in. A project
that never does has none, and nothing else of the project changes. Named
the R.7 way (``state_files.own_path``), read and written through
``safe_store`` (a temporary file swapped in; an unreadable file is set aside
and the writer told, never treated as empty). A file stamped with a newer
``format_version`` is read and never written, and keys this version does not
know are kept, in the file and in each interview::

    {"format_version": 1,
     "interviews": {"<source id>": {
         "name": "ana-shaw-call", "format": "txt", "brought": "2026-12-21 10:04",
         "paras": [{"who": "ANA SHAW", "at": 62.0, "text": "We were told …"}],
         "picked": [{"id": "p3f9a…", "text": "We were told it was routine.",
                     "who": "ANA SHAW", "at": 62.0}]}}}

One interview to a source in this piece. A second bring-in takes the
first's place (the screen asks first) and keeps the picked quotes whose
words are still in the new one (:func:`kept_picks` says which go).

An unsaved project keeps its file in ``~/.creativeos/interviews_unsaved/``;
:func:`carry` takes it along at the first save, and copies it beside a
project saved under a new name (Save As); a file already there is never
written over. Checkpoints zip the project's folder, so they hold it.

No Qt, no model.
"""

from __future__ import annotations

import copy
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from src.data import safe_store

FORMAT_VERSION = 1
KIND = "interviews"
UNSAVED = "interviews_unsaved"
KEY = "interviews"
MAX_CHARS = 400_000
#: A turn this long or longer is one of the project's private values.
PRIVATE_WORDS = 8

NONE, OK, UNREADABLE, NEWER = "none", "ok", "unreadable", "newer"

_LOCK = threading.Lock()
_CACHE: Dict[str, Tuple[Tuple[int, int, int], Dict[str, Any]]] = {}
_UNREAD: set = set()


class TooLong(ValueError):
    """A transcript longer than :data:`MAX_CHARS`; the message is for the writer."""


# ── The file ───────────────────────────────────────────────────────────

def path(project: Any) -> Path:
    from src.data.state_files import own_path
    return own_path(project, KIND, UNSAVED)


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
    none). An unreadable file is set aside and :func:`state` says so."""
    if project is None:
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
        return int(data.get("format_version", FORMAT_VERSION)) > FORMAT_VERSION
    except (TypeError, ValueError):
        return True


def state(project: Any) -> str:
    """NONE (no file), OK, UNREADABLE (set aside: never "no interview") or
    NEWER (read, never written)."""
    if project is None:
        return NONE
    data = read(project)
    p = path(project)
    with _LOCK:
        unread = str(p) in _UNREAD
    if unread and (not p.exists() or safe_store.is_blocked(p)):
        return UNREADABLE
    if not p.exists():
        return NONE
    return NEWER if newer(data) else OK


def writable(project: Any) -> bool:
    return state(project) in (NONE, OK)


def change(project: Any, fn: Callable[[Dict[str, Any]], Any]) -> bool:
    """Read the whole file, let ``fn`` change it, write the whole back.
    False, and nothing written, for a newer app's file, one that could not
    be read, or when ``fn`` returns False. The file is made here."""
    if project is None or not writable(project):
        return False
    p = path(project)
    if safe_store.is_blocked(p):
        return False
    work = copy.deepcopy(read(project))
    if not isinstance(work.get(KEY), dict):
        work[KEY] = {}
    if fn(work) is False:
        return False
    out = {"format_version": work.get("format_version", FORMAT_VERSION),
           **{k: v for k, v in work.items() if k != "format_version"}}
    ok = safe_store.save(p, out)
    _forget(p)
    if ok:
        with _LOCK:
            _UNREAD.discard(str(p))
    return ok


# ── Reading ────────────────────────────────────────────────────────────

def all_of(project: Any) -> Dict[str, Dict[str, Any]]:
    got = read(project).get(KEY)
    return got if isinstance(got, dict) else {}


def get(project: Any, sid: str) -> Optional[Dict[str, Any]]:
    """The source's interview (a copy), or None."""
    e = all_of(project).get(sid or "")
    return copy.deepcopy(e) if isinstance(e, dict) else None


def has(project: Any, sid: str) -> bool:
    return isinstance(all_of(project).get(sid or ""), dict)


def has_any(project: Any) -> bool:
    return bool(all_of(project))


def paras(entry: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    got = (entry or {}).get("paras")
    return [p for p in got if isinstance(p, dict)] if isinstance(got, list) else []


def picks(entry: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    got = (entry or {}).get("picked")
    return [p for p in got if isinstance(p, dict) and p.get("text")] \
        if isinstance(got, list) else []


def words(entry: Optional[Dict[str, Any]]) -> int:
    return sum(len(str(p.get("text") or "").split()) for p in paras(entry))


def minutes(entry: Optional[Dict[str, Any]]) -> Optional[int]:
    """The last time in the interview, in whole minutes (None: no times)."""
    times = [p.get("at") for p in paras(entry) if isinstance(p.get("at"), (int, float))]
    end = (entry or {}).get("end")
    if isinstance(end, (int, float)):
        times.append(end)
    return int(round(max(times) / 60.0)) if times else None


def describe(entry: Optional[Dict[str, Any]]) -> str:
    """"3,100 words, 42 minutes" (no minutes when the file had no times)."""
    n = words(entry)
    m = minutes(entry)
    out = f"{n:,} word{'s' if n != 1 else ''}"
    if m:
        out += f", {m} minute{'s' if m != 1 else ''}"
    return out


def speakers(entry: Optional[Dict[str, Any]]) -> List[Tuple[str, int, int]]:
    """(who, turns, words) in order of first appearance."""
    out: Dict[str, List[int]] = {}
    for p in paras(entry):
        who = str(p.get("who") or "") or "(no name)"
        got = out.setdefault(who, [0, 0])
        got[0] += 1
        got[1] += len(str(p.get("text") or "").split())
    return [(k, v[0], v[1]) for k, v in out.items()]


# ── Bringing one in ────────────────────────────────────────────────────

def now() -> str:
    return time.strftime("%Y-%m-%d %H:%M")


def from_transcript(t: Any) -> Dict[str, Any]:
    """An interview from ``transcript_import.Transcript`` (the podcast's own
    reader): each turn with who said it (the label carried to the turn's
    next paragraphs) and when. Raises :class:`TooLong` over
    :data:`MAX_CHARS`."""
    out: List[Dict[str, Any]] = []
    who = ""
    total = 0
    for p in getattr(t, "paras", None) or []:
        if getattr(p, "heading", False):
            continue
        if getattr(p, "label", ""):
            who = str(p.label).strip()
        text = " ".join(str(getattr(p, "text", "") or "").split())
        if not text:
            continue
        total += len(text)
        start = getattr(p, "start", None)
        out.append({"who": who, "at": float(start) if isinstance(start, (int, float)) else None,
                    "text": text})
    if total > MAX_CHARS:
        raise TooLong(f"“{getattr(t, 'name', '') or 'This file'}” holds {total:,} characters; "
                      f"an interview of {MAX_CHARS:,} at most is brought in, so nothing was.")
    entry: Dict[str, Any] = {"name": getattr(t, "name", "") or "", "format":
                             getattr(t, "format", "") or "", "brought": now(), "paras": out,
                             "picked": []}
    end = getattr(t, "end", None)
    if isinstance(end, (int, float)):
        entry["end"] = float(end)
    return entry


def _flat(entry: Optional[Dict[str, Any]]) -> str:
    from src.utils import quote_finder as qf
    return " " + " ".join(qf.normal(str(p.get("text") or "")) for p in paras(entry)) + " "


def holds(entry: Optional[Dict[str, Any]], text: str) -> bool:
    """``text`` is in the interview word for word (marks and spaces aside)."""
    from src.utils import quote_finder as qf
    want = qf.normal(text)
    return bool(want) and f" {want} " in _flat(entry)


def kept_picks(old: Optional[Dict[str, Any]], new: Dict[str, Any]
               ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """(the picks of ``old`` whose words are in ``new``, the ones that are
    not): what a second bring-in keeps and what it lists before it goes."""
    kept, gone = [], []
    flat = _flat(new)
    from src.utils import quote_finder as qf
    for p in picks(old):
        want = qf.normal(str(p.get("text") or ""))
        (kept if want and f" {want} " in flat else gone).append(copy.deepcopy(p))
    return kept, gone


def bring_in(project: Any, sid: str, entry: Dict[str, Any]) -> bool:
    """Keep ``entry`` as the source's interview, in the place of one already
    there (its picks still in the new words kept; the caller asked first)."""
    if not sid:
        return False

    def fn(data: Dict[str, Any]) -> None:
        old = data[KEY].get(sid) if isinstance(data[KEY].get(sid), dict) else None
        new = copy.deepcopy(entry)
        kept, _gone = kept_picks(old, new)
        new["picked"] = kept + [p for p in picks(new) if p not in kept]
        if old:                                   # keys this version does not know: kept
            for k, v in old.items():
                if k not in new and k not in ("paras", "picked"):
                    new[k] = v
        data[KEY][sid] = new
    return change(project, fn)


def pick(project: Any, sid: str, text: str, who: str = "",
         at: Optional[float] = None) -> Optional[Dict[str, Any]]:
    """Keep ``text`` as a quote picked from the source's interview; the pick,
    or None (no interview, the words not in it, or not saved). The same
    words picked twice are kept once."""
    text = " ".join((text or "").split()).strip()
    entry = get(project, sid)
    if not text or entry is None or not holds(entry, text):
        return None
    from src.utils import quote_finder as qf
    for p in picks(entry):
        if qf.normal(str(p.get("text") or "")) == qf.normal(text):
            return p
    made = {"id": "p" + uuid.uuid4().hex[:12], "text": text, "who": who or "",
            "at": float(at) if isinstance(at, (int, float)) else None}

    def fn(data: Dict[str, Any]) -> Any:
        e = data[KEY].get(sid)
        if not isinstance(e, dict):
            return False
        if not isinstance(e.get("picked"), list):
            e["picked"] = []
        e["picked"].append(made)
    return made if change(project, fn) else None


def unpick(project: Any, sid: str, pick_id: str) -> bool:
    def fn(data: Dict[str, Any]) -> Any:
        e = data[KEY].get(sid)
        if not isinstance(e, dict) or not isinstance(e.get("picked"), list):
            return False
        before = len(e["picked"])
        e["picked"] = [p for p in e["picked"]
                       if not (isinstance(p, dict) and p.get("id") == pick_id)]
        return None if len(e["picked"]) < before else False
    return change(project, fn)


def forget_source(project: Any, sid: str) -> bool:
    """The source was deleted (after the writer was asked, and told it had
    an interview): its interview goes with it."""
    if not has(project, sid):
        return False

    def fn(data: Dict[str, Any]) -> None:
        data[KEY].pop(sid, None)
    return change(project, fn)


def matching(project: Any, words_: str) -> List[str]:
    """The sources whose picked quotes are ``words_`` word for word (the
    quote ledger's "matches the interview")."""
    from src.utils import quote_finder as qf
    want = qf.normal(words_)
    if not want:
        return []
    return [sid for sid, e in all_of(project).items() if isinstance(e, dict)
            and any(qf.normal(str(p.get("text") or "")) == want for p in picks(e))]


def private_values(project: Any) -> List[str]:
    """Every turn of every interview of :data:`PRIVATE_WORDS` words or more,
    except the picked quotes' own words (the writer chose to use those):
    ``private_terms`` takes them out of what is sent, as a source's notes."""
    from src.utils import quote_finder as qf
    out: List[str] = []
    for e in all_of(project).values():
        if not isinstance(e, dict):
            continue
        chosen = {qf.normal(str(p.get("text") or "")) for p in picks(e)}
        for p in paras(e):
            text = " ".join(str(p.get("text") or "").split())
            if len(text.split()) >= PRIVATE_WORDS and qf.normal(text) not in chosen:
                out.append(text)
    return out


# ── Carried along ──────────────────────────────────────────────────────

def carry(project: Any, new_project_path: str) -> bool:
    """The project is about to be saved at ``new_project_path``: the file
    goes with it (moved from an unsaved project's scratch place, copied on
    Save As). A file already at the new place is never written over."""
    if project is None or not new_project_path:
        return False
    try:
        from src.data import side_carry
        new = side_carry.new_place(new_project_path, getattr(project, "name", ""), KIND,
                                   UNSAVED)
        return side_carry.carry_file(path(project), new,
                                     saved=bool(getattr(project, "project_path", "") or ""),
                                     forget=_forget)
    except Exception as e:                       # noqa: BLE001 — a save never fails here
        print(f"[interviews] not carried: {e}")
        return False


def summary(data: Dict[str, Any]) -> str:
    """For the project safety check: counts only, never a word of an
    interview or a source's name."""
    if not isinstance(data, dict):
        return ""
    items = data.get(KEY) if isinstance(data.get(KEY), dict) else {}
    n_paras = sum(len(paras(e)) for e in items.values() if isinstance(e, dict))
    n_picks = sum(len(picks(e)) for e in items.values() if isinstance(e, dict))
    out = [f"{len(items)} interview(s), {n_paras} turn(s), {n_picks} quote(s) picked"]
    out += [k for k in sorted(data) if k not in ("format_version", KEY)]
    return ", ".join(out)


def _reset_for_tests() -> None:
    with _LOCK:
        _CACHE.clear()
        _UNREAD.clear()
