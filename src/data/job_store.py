"""The job file: which long reads are unfinished, and how each stands (8.1b).

One small file per project, beside the project file, named the R.7 way:
``Teller County.writerproj`` → ``Teller County.jobs.json`` (a project not
yet saved: ``~/.creativeos/jobs/<name>.json``). **Never the project file.**

It says *that* a job is unfinished and *how it stands* (state, the plain
reason, the progress figures, the model's name). It holds no results: a
book check's results go to the readiness file exactly as before, which is
the one record of which chapters are judged (design §3, 8.1a). It may hold
the box's task numbers a job is waiting on (``tasks``), so a restart
fetches them instead of asking again.

Safe, as every store is (rules 11 and 15):

* written only through ``safe_store`` (a temporary file swapped in);
* missing or empty: no job, and nothing is written until a job is made;
* unreadable: set aside under a new name and the writer told
  (``safe_store``), never saved over;
* stamped with a newer ``format_version``: read, never written;
* an older version of the app never reads it.

No Qt. Every write takes one lock, so a job's thread and the window can
both write.
"""

from __future__ import annotations

import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.data import safe_store

FORMAT_VERSION = 1
KEEP = 20                       # entries kept; the oldest finished ones go first
KIND_BOOK = "book_check"
KIND_TESTS = "tests_read"          # L.5: read the book for the Tests tab
KIND_READER = "reader_read"        # P.7: read the book with a reader's eye
KIND_RELATION = "relation_read"    # C.10: how two characters see each other
OPEN = ("running", "queued", "paused", "waiting")     # unfinished
FINISHED = ("done", "cancelled", "failed")

_lock = threading.RLock()


def path(project: Any) -> Path:
    from src.data import state_files
    return state_files.own_path(project, "jobs", "jobs")


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def load(project: Any) -> Dict[str, Any]:
    """The whole file. Missing or empty: no jobs. Unreadable: set aside, the
    writer told, no jobs."""
    p = path(project)
    try:
        empty = p.exists() and p.stat().st_size == 0
    except OSError:
        empty = False
    data = {} if empty else safe_store.load(p, {}, expect=dict)
    data.setdefault("format_version", FORMAT_VERSION)
    if not isinstance(data.get("jobs"), list):
        data["jobs"] = []
    data["jobs"] = [j for j in data["jobs"] if isinstance(j, dict) and j.get("id")]
    return data


def is_read_only(data: Dict[str, Any]) -> bool:
    """Made by a newer version of the app: read it, never write it."""
    try:
        return int(data.get("format_version", FORMAT_VERSION)) > FORMAT_VERSION
    except (TypeError, ValueError):
        return True


def writable(project: Any) -> bool:
    return not is_read_only(load(project))


def _trim(jobs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    extra = len(jobs) - KEEP
    if extra <= 0:
        return jobs
    out = []
    for j in jobs:                               # oldest first
        if extra > 0 and j.get("state") in FINISHED:
            extra -= 1
            continue
        out.append(j)
    return out


def save(project: Any, data: Dict[str, Any]) -> bool:
    if is_read_only(data):
        print("[jobs] the job file is from a newer version of the app; not saving")
        return False
    data = dict(data, format_version=FORMAT_VERSION, jobs=_trim(list(data.get("jobs") or [])))
    return safe_store.save(path(project), data, indent=1)


def jobs(project: Any) -> List[Dict[str, Any]]:
    """Every job, oldest first (copies)."""
    return [dict(j) for j in load(project)["jobs"]]


def open_jobs(project: Any) -> List[Dict[str, Any]]:
    return [j for j in jobs(project) if j.get("state") in OPEN]


def find(project: Any, job_id: str) -> Optional[Dict[str, Any]]:
    return next((j for j in jobs(project) if j.get("id") == job_id), None)


def new_id(kind: str, scope: Optional[str]) -> str:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return f"{kind}-{scope or 'main'}-{stamp}-{int(time.time() * 1000) % 1000:03d}"


def add(project: Any, job: Dict[str, Any]) -> bool:
    with _lock:
        data = load(project)
        if is_read_only(data):
            return False
        job = dict(job)
        job.setdefault("started", now())
        job.setdefault("updated", job["started"])
        data["jobs"].append(job)
        return save(project, data)


def update(project: Any, job_id: str, **fields: Any) -> Optional[Dict[str, Any]]:
    """Change one job's fields (``None`` removes a field); the job as saved,
    or None when it is not there or could not be saved."""
    with _lock:
        data = load(project)
        if is_read_only(data):
            return None
        for j in data["jobs"]:
            if j.get("id") == job_id:
                for k, v in fields.items():
                    if v is None:
                        j.pop(k, None)
                    else:
                        j[k] = v
                j["updated"] = now()
                return dict(j) if save(project, data) else None
    return None


# ── The box's task numbers (L.2's /tasks route) ──────────────────────

class HeldTasks:
    """The box's task numbers one job waits on, kept in its entry
    (``tasks``: {mark: {"number", "at", "model", "sent"}}), so a restart
    fetches the answer instead of asking again (``task_server`` asks it).
    ``mark`` is a fingerprint of the question: the same chapter's same
    question finds its number again."""

    def __init__(self, project: Any, job_id: str):
        self.project, self.job_id = project, job_id

    @staticmethod
    def key(at: str, model: str, prompt: str, system: str = "") -> str:
        import hashlib
        return hashlib.sha1("\x1f".join((at, model or "", system or "", prompt)).encode(
            "utf-8", "replace")).hexdigest()[:16]

    def _all(self) -> Dict[str, Any]:
        job = find(self.project, self.job_id) or {}
        held = job.get("tasks")
        return dict(held) if isinstance(held, dict) else {}

    def get(self, mark: str):
        """(number, seconds since it was sent), or ("", 0.0)."""
        got = self._all().get(mark)
        if not isinstance(got, dict) or not got.get("number"):
            return "", 0.0
        try:
            sent = datetime.fromisoformat(str(got.get("sent")))
            elapsed = max(0.0, (datetime.now() - sent).total_seconds())
        except (TypeError, ValueError):
            elapsed = 0.0
        return str(got["number"]), elapsed

    def put(self, mark: str, number: str, at: str, model: str) -> None:
        with _lock:
            held = self._all()
            held[mark] = {"number": str(number), "at": at, "model": model or "", "sent": now()}
            update(self.project, self.job_id, tasks=held)

    def drop(self, mark: str) -> None:
        with _lock:
            held = self._all()
            if mark in held:
                held.pop(mark)
                update(self.project, self.job_id, tasks=held)

    def numbers(self) -> List[str]:
        return [str(v.get("number")) for v in self._all().values() if isinstance(v, dict)]
