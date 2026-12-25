"""The job runner: long reads that belong to the app, not to a screen (8.1b).

"Check the book with the model…" becomes a **job** (design: 8.1a, README
decision 17). The runner is made once by the main window
(:func:`install`); the scorecard and one status-bar line listen to it.

* **One job at a time**, inside the app (never a second program, so never
  a second copy of the on-device model); later ones wait their turn.
* **Pause** stops after the request in hand and keeps every chapter judged;
  **Resume** carries on from the next; **Cancel** ends it, keeping them.
* **Quitting** (or opening another project) leaves the job unfinished with a
  "closed" stamp; opening the project again carries it on by itself two
  minutes later. A job found running with no stamp was interrupted (the
  app did not close normally): one line goes in ``crash.log`` and it
  carries on the same way.
* **The model server going away** part-way pauses the job (``waiting``)
  with a plain message; every 5 minutes the server is asked for its list
  of models, and the job carries on by itself when it answers; after 12
  hours it stays paused. A refused key or a wrong address is not retried.
* **The writer's text is never touched**: a job writes the readiness file
  (results, as 2.3 did) and its job file only. A chapter's result lands
  only if its project is still the one open and the words read are still
  the chapter's words (rule 15); otherwise the chapter stays to judge.
* **Keeping the Mac awake** while a job runs (the screen still sleeps).

The work itself is ``book_check_job.run`` (no Qt); the job file is
``job_store``. Kinds are one line each in :data:`KINDS`.
"""

from __future__ import annotations

import threading
import time
import weakref
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from PyQt6.QtCore import QObject, Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import QLabel

from src.data import job_store

#: The wait after a project opens before an unfinished job carries on.
RESUME_DELAY_MS = 120_000
#: How often a job waiting for the server asks whether it is back.
RETRY_MS = 5 * 60 * 1000
#: How long it keeps asking before it stays paused.
GIVE_UP_S = 12 * 3600
#: How often the open chapter's words are read (on the GUI thread) while a
#: job runs, so a late result can be checked against them.
LIVE_MS = 2000

PAUSED_BY_YOU = "You paused it"
APP_CLOSED = "The app was closed"
OTHER_PROJECT = "You opened another project"
CANCELLED = "You cancelled it"
DIED = "The book check stopped with an error. Chapters already judged are kept."

#: kind → what it is called (one line per kind).
KINDS: Dict[str, str] = {job_store.KIND_BOOK: "Book check",
                         job_store.KIND_TESTS: "Read for the tests in Feedback",    # L.5
                         job_store.KIND_READER: "Reader's eye",             # P.7
                         job_store.KIND_RELATION: "How they see each other"}  # C.10
#: "The … for <name> stopped with an error", for each kind but the book check.
_THE = {job_store.KIND_TESTS: "The read for the tests in Feedback",
        job_store.KIND_READER: "The reader's eye read",
        job_store.KIND_RELATION: "The read of how they see each other"}   # C.10


def _say(project: Any, text: str) -> str:
    try:
        from src.models import project_kind
        return project_kind.say(project, text)
    except Exception:
        return text


def _the(job: Dict[str, Any]) -> str:
    """"The book check" (as before), or "The read for the tests in Feedback" (L.5)."""
    return _THE.get(job.get("kind"), "The book check")


def _clock(iso: str) -> str:
    try:
        return datetime.fromisoformat(iso).strftime("%H:%M")
    except (TypeError, ValueError):
        return ""


class JobQueue(QObject):
    """See the module docstring."""

    changed = pyqtSignal()                 # a job's state changed
    data = pyqtSignal(object)              # progress tuples and reports so far
    finished = pyqtSignal(object)          # a job ended by itself (its report, or None)

    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)
        self.project: Any = None
        self.scorecard: Any = None
        self._window = None                # a weak reference: the runner never keeps a window alive
        self._task = None
        self._job_id: Optional[str] = None
        self._ending: List[Any] = []       # stopped tasks still finishing their request
        self._awake = None
        self._soon = False                 # carrying on after the wait that follows opening
        self._quit = False                 # the app is closing: nothing more starts
        self._carry: set = set()           # jobs that carry on once the wait is over
        self._live: Dict[str, str] = {}
        self._live_lock = threading.Lock()
        self._live_timer = QTimer(self)
        self._live_timer.setInterval(LIVE_MS)
        self._live_timer.timeout.connect(self._read_live)
        self._resume_timer = QTimer(self)
        self._resume_timer.setSingleShot(True)
        self._resume_timer.timeout.connect(self._carry_on)
        self._retry_timer = QTimer(self)
        self._retry_timer.setInterval(RETRY_MS)
        self._retry_timer.timeout.connect(self._retry)
        self._probe = None
        self._progress: Dict[str, tuple] = {}
        self._said_model: Dict[str, str] = {}

    # ── wiring ──

    @property
    def window(self) -> Any:
        return self._window() if self._window is not None else None

    @window.setter
    def window(self, window: Any) -> None:
        self._window = weakref.ref(window) if window is not None else None

    def follow_window(self) -> None:
        """The window's project changed (``project_changed``)."""
        window = self.window
        if window is not None:
            self.set_project(getattr(window, "current_project", None))

    def attach_scorecard(self, scorecard: Any) -> None:
        self.scorecard = scorecard
        scorecard.jobs = self
        self.changed.connect(scorecard.show_job)
        self.data.connect(scorecard._partial)
        self.finished.connect(scorecard.job_finished)

    def _notice(self, text: str) -> None:
        print(f"[jobs] {text}")
        if self.window is None:
            return
        try:
            from src.ui import notify
            notify.notice(self.window, "Book check", text)
        except Exception as e:
            print(f"[jobs] notice not shown: {e}")

    # ── the project ──

    def set_project(self, project: Any) -> None:
        """A project was opened (or the window's project changed)."""
        if project is self.project:
            return
        self._leave(OTHER_PROJECT)
        self.project = project
        self._progress.clear()
        if project is not None:
            self._opened()
        self.changed.emit()

    def _leave(self, why: str) -> None:
        """The project stops being the open one (or the app quits): every
        unfinished job keeps its state, stamped closed, to carry on later.
        A job not yet carried on since the project opened is left as it is
        (opening and closing a project changes nothing)."""
        self._resume_timer.stop()
        self._retry_timer.stop()
        self._soon = False
        project = self.project
        untouched, self._carry = set(self._carry), set()
        if project is None:
            return
        try:
            for j in job_store.open_jobs(project):
                if j["id"] in untouched:
                    continue
                if j.get("state") in ("running", "queued", "waiting"):
                    job_store.update(project, j["id"], closed=job_store.now(),
                                     why=why if j.get("state") != "waiting" else j.get("why"))
        except Exception as e:
            print(f"[jobs] not stamped: {e}")
        self._stop_task()

    def _opened(self) -> None:
        """Unfinished jobs carry on by themselves after a wait (nothing is
        written until they do)."""
        project = self.project
        try:
            if not job_store.writable(project):
                return
            carry = False
            for j in job_store.open_jobs(project):
                if j.get("state") not in ("running", "queued", "waiting"):
                    continue
                if j.get("state") == "running" and not j.get("closed"):
                    name = project.scope_label(j.get("scope")) if hasattr(
                        project, "scope_label") else "the manuscript"
                    from src.ai import book_check_job
                    what = _the(j)
                    book_check_job.log_crash(_say(project, (
                        f"{what} for {name} was interrupted at chapter "
                        f"{int(j.get('done') or 0) + 1} of {int(j.get('total') or 0)} (the app "
                        "did not close normally).")))
                self._carry.add(j["id"])
                carry = True
            if carry:
                self._soon = True
                self._resume_timer.start(RESUME_DELAY_MS)
        except Exception as e:
            print(f"[jobs] not carried on: {e}")

    def _carry_on(self) -> None:
        self._soon = False
        for jid in sorted(self._carry):
            j = job_store.find(self.project, jid) if self.project is not None else None
            if j is not None and j.get("state") in ("running", "queued", "waiting"):
                job_store.update(self.project, jid, state="queued", closed=None)
        self._carry = set()
        self._next()
        self.changed.emit()

    def closing(self) -> None:
        """The app is quitting: pause, stamped "The app was closed"."""
        self._quit = True
        self._leave(APP_CLOSED)
        self.changed.emit()

    # ── asking about jobs ──

    def jobs(self) -> List[Dict[str, Any]]:
        if self.project is None:
            return []
        try:
            return job_store.jobs(self.project)
        except Exception:
            return []

    def job_for(self, scope: Optional[str], kind: Optional[str] = None,
                pair: Optional[List[str]] = None) -> Optional[Dict[str, Any]]:
        """The scope's unfinished job (the running one first, else the one
        whose turn comes first: L.5's read for the Tests tab waits behind the
        book check it follows), else its last finished one not yet looked at,
        else None. ``kind``: that kind's only."""
        mine = [j for j in self.jobs() if (j.get("scope") or None) == (scope or None)
                and (kind is None or j.get("kind", job_store.KIND_BOOK) == kind)
                and (pair is None or sorted(j.get("pair") or []) == sorted(pair))]  # C.10
        running = self.running_id()
        for j in mine:
            if j.get("state") in job_store.OPEN and j.get("id") == running:
                return j
        for j in mine:
            if j.get("state") in job_store.OPEN:
                return j
        for j in reversed(mine):
            if j.get("state") in ("done", "failed") and not j.get("seen"):
                return j
        return None

    def has_open(self) -> bool:
        return any(j.get("state") in job_store.OPEN for j in self.jobs())

    def running_id(self) -> Optional[str]:
        return self._job_id if self._task is not None else None

    def is_running(self, scope: Optional[str]) -> bool:
        j = self.job_for(scope)
        return bool(j and j.get("id") == self.running_id())

    def soon(self) -> bool:
        return self._soon

    def figures(self, job: Dict[str, Any]):
        """(done, total) for the progress line."""
        got = self._progress.get(job.get("id"))
        if got:
            return got[0], got[1]
        return int(job.get("done") or 0), int(job.get("total") or 0)

    # ── starting, pausing, resuming, cancelling ──

    def start(self, scope: Optional[str], quiet: bool = False, model: str = "",
              kind: str = job_store.KIND_BOOK, pair: Optional[List[str]] = None) -> bool:
        """A book check for ``scope`` (``kind``: L.5's read for the Tests tab):
        a paused one is resumed, a running one left as it is, else a new job
        waits its turn. ``quiet``: the background option's (skipped while any
        job is unfinished)."""
        project = self.project
        if project is None:
            return False
        try:
            if not job_store.writable(project):
                return False
            if quiet and self.has_open():
                return False
            j = self.job_for(scope, kind, pair if kind == job_store.KIND_RELATION else None)
            if j is not None and j.get("state") in job_store.OPEN:
                if j.get("state") in ("paused", "waiting"):
                    self.resume(j["id"])
                return True
            texts = self.scorecard._live()[0] if self.scorecard is not None else {}
            if kind == job_store.KIND_TESTS:
                from src.ai import read_for_tests
                todo, total = read_for_tests.work(project, scope, texts)
            elif kind == job_store.KIND_READER:                    # P.7
                from src.ai import reader_eye
                todo, total = reader_eye.work(project, scope, texts)
            elif kind == job_store.KIND_RELATION:                  # C.10: one pair
                from src.ai import relations
                todo, total = relations.work(project, scope, pair or [], texts)
            else:
                from src.ai import readiness as rd
                todo, total = rd.model_work(project, scope, texts)
            job = {"id": job_store.new_id(kind, scope),
                   "kind": kind, "scope": scope, "state": "queued", "why": "",
                   "model": model, "done": 0, "total": total, "todo": todo, "current": "",
                   "quiet": bool(quiet)}
            if kind == job_store.KIND_RELATION:
                job["pair"] = sorted(pair or [])
            if not job_store.add(project, job):
                return False
        except Exception as e:
            print(f"[jobs] not started: {e}")
            return False
        self._next()
        self.changed.emit()
        return True

    def pause(self, job_id: Optional[str] = None, why: str = PAUSED_BY_YOU) -> None:
        j = self._pick(job_id)
        if j is None:
            return
        if j["id"] == self.running_id():
            self._stop_task()
        job_store.update(self.project, j["id"], state="paused", why=why)
        self._after_change()

    def resume(self, job_id: Optional[str] = None) -> None:
        j = self._pick(job_id)
        if j is None or j.get("state") not in ("paused", "waiting"):
            return
        job_store.update(self.project, j["id"], state="queued", why="", gone_since=None,
                         closed=None)
        if self._soon:                            # Resume now: the others carry on too
            self._resume_timer.stop()
            self._carry_on()
            return
        self._after_change()

    def cancel(self, job_id: Optional[str] = None) -> None:
        j = self._pick(job_id)
        if j is None:
            return
        if j["id"] == self.running_id():
            self._stop_task()
        job_store.update(self.project, j["id"], state="cancelled", why=CANCELLED,
                         finished=job_store.now(), tasks={})
        self._after_change()

    def seen(self) -> None:
        """The writer looked: a finished job's line goes."""
        for j in self.jobs():
            if j.get("state") in ("done", "failed") and not j.get("seen"):
                job_store.update(self.project, j["id"], seen=True)
        self.changed.emit()

    def _pick(self, job_id: Optional[str]) -> Optional[Dict[str, Any]]:
        if self.project is None:
            return None
        if job_id:
            return job_store.find(self.project, job_id)
        scope = self.scorecard.scope() if self.scorecard is not None else None
        j = self.job_for(scope)
        return j if j is not None and j.get("state") in job_store.OPEN else None

    def _after_change(self) -> None:
        if not any(j.get("state") == "waiting" for j in self.jobs()):
            self._retry_timer.stop()
        self._next()
        self.changed.emit()

    # ── running ──

    def _stop_task(self) -> None:
        task = self._task
        self._task = None
        self._job_id = None
        self._live_timer.stop()
        self._awake_off()
        if task is None:
            return
        task.stop()                               # stops after the request in hand
        try:
            from src.ui.background import _thread_finished
            if task.isRunning():
                self._ending.append(task)
                _thread_finished(task).connect(lambda t=task: self._task_ended(t))
        except Exception:
            pass

    def _task_ended(self, task) -> None:
        if task in self._ending:
            self._ending.remove(task)
        self._next()
        self.changed.emit()

    def _next(self) -> None:
        if self._task is not None or self._soon or self.project is None or self._quit:
            return
        if any(t.isRunning() for t in self._ending):
            return                                # the stopped one finishes its request first
        ready = [j for j in self.jobs() if j.get("state") in ("queued", "running")
                 and not j.get("closed")]
        if not ready:
            self._awake_off()
            return
        self._run(ready[0])

    def _run(self, job: Dict[str, Any]) -> None:
        from src.ai import book_check_job as bcj
        from src.ui.background import run_background
        project, scope, jid = self.project, job.get("scope") or None, job["id"]
        sc = self.scorecard
        texts, base = (sc.live_inputs() if sc is not None else ({}, None))
        maker = getattr(sc, "llm_maker", None)
        make = maker() if maker is not None else (getattr(sc, "llm_factory", None)
                                                  or (lambda: None))
        model = ""
        if sc is not None and getattr(sc, "model_where", None) is not None:
            try:
                model = sc.model_where()[1] or ""
            except Exception:
                model = ""
        if model and job.get("model") and model != job.get("model"):
            self._said_model[jid] = model         # "Carrying on with <model>", once
        tests = job.get("kind") == job_store.KIND_TESTS            # L.5
        reader = job.get("kind") == job_store.KIND_READER          # P.7
        relation = job.get("kind") == job_store.KIND_RELATION      # C.10
        pair = list(job.get("pair") or [])
        try:
            if tests:
                from src.ai import read_for_tests
                todo = read_for_tests.work(project, scope, texts, model)[0]
            elif reader:
                from src.ai import reader_eye
                todo = reader_eye.work(project, scope, texts)[0]
            elif relation:
                from src.ai import relations
                todo = relations.work(project, scope, pair, texts)[0]
            else:
                from src.ai import readiness as rd
                todo = rd.model_work(project, scope, texts)[0]
        except Exception:
            todo = int(job.get("todo") or 0)
        if sc is not None:
            sc._run_todo = todo
        job_store.update(project, jid, state="running", why="", closed=None,
                         model=model or job.get("model") or "")
        with self._live_lock:
            self._live = dict(texts)
        self._live_timer.start()
        self._job_id = jid
        self._awake_on()
        held = job_store.HeldTasks(project, jid)

        def work(task):
            timing = {"last": None, "slow": 0, "slow_time": 0.0}

            def progress(done, total, title):
                now = time.monotonic()
                if timing["last"] is not None:
                    took = now - timing["last"]
                    if took > 1.0:
                        timing["slow"] += 1
                        timing["slow_time"] += took
                timing["last"] = now
                job_store.update(project, jid, done=done, total=total, current=title or "")
                task.send(("progress", done, total, title, timing["slow"], timing["slow_time"],
                           jid))

            def on_model(llm):
                job_store.update(project, jid, address=bcj.model_address(llm) or None)

            land = lambda cid, fields: self._lands(project, scope, cid, fields)   # noqa: E731
            if tests:                             # L.5: the Tests tab's readings
                from src.ai import read_for_tests
                return read_for_tests.run(project, scope, make_llm=make, texts=texts,
                                          stop=lambda: task.stopping, progress=progress,
                                          land=land, held=held, on_model=on_model)
            if reader:                            # P.7: the reader's eye, chapter by chapter
                from src.ai import reader_eye
                return reader_eye.run(project, scope, make_llm=make, texts=texts,
                                      stop=lambda: task.stopping, progress=progress,
                                      land=land, held=held, on_model=on_model)
            if relation:                          # C.10: how two characters see each other
                from src.ai import relations
                return relations.run(project, scope, pair, make_llm=make, texts=texts,
                                     stop=lambda: task.stopping, progress=progress,
                                     land=land, held=held, on_model=on_model)
            return bcj.run(project, scope, make_llm=make, texts=texts, base=base,
                           stop=lambda: task.stopping, progress=progress, partial=task.send,
                           land=lambda cid, fields: self._lands(project, scope, cid, fields),
                           held=held, on_model=on_model)

        self._task = run_background(work, lambda r, e: self._ended(project, jid, r, e),
                                    on_data=lambda v: self._on_data(jid, v), owner=self,
                                    label="tests read job" if tests else
                                    "reader read job" if reader else
                                    "relation read job" if relation else "book check job")
        self.changed.emit()

    def _on_data(self, jid: str, value: Any) -> None:
        if isinstance(value, tuple) and value and value[0] == "progress":
            self._progress[jid] = (value[1], value[2], value[3])
            self.data.emit(value[:6])
            self.changed.emit()
            return
        self.data.emit(value)

    def _read_live(self) -> None:
        sc = self.scorecard
        if sc is None:
            return
        try:
            texts = sc._live()[0]
        except Exception:
            return
        with self._live_lock:
            self._live = dict(texts)

    def _lands(self, project: Any, scope: Optional[str], chapter_id: str,
               fields: Dict[str, Any]) -> bool:
        """Rule 15, asked on the job's thread before a chapter's results are
        stored: its project is still the open one, and the words it read
        are still the chapter's words."""
        if project is not self.project:
            return False
        from src.ai import readiness as rd
        with self._live_lock:
            text = self._live.get(chapter_id)
        if text is None:
            try:
                ms = rd._manuscript(project, scope)
                ch = next((c for c in (getattr(ms, "chapters", None) or [])
                           if getattr(c, "id", None) == chapter_id), None)
            except Exception:
                ch = None
            if ch is None:
                return False
            text = ch.content or ""
        return rd.text_hash(text.replace("\r\n", "\n")) == fields.get("text_hash")

    def _ended(self, project: Any, jid: str, result: Any, error: str) -> None:
        """The job's thread ended by itself (not paused or stopped)."""
        if self._job_id == jid:
            self._task = None
            self._job_id = None
            self._live_timer.stop()
        if project is not self.project:
            return
        report = None
        job = job_store.find(project, jid) or {}
        where = self._where(job)
        what = KINDS.get(job.get("kind"), "Book check")
        tests = job.get("kind") == job_store.KIND_TESTS            # L.5
        reader = job.get("kind") == job_store.KIND_READER          # P.7
        relation = job.get("kind") == job_store.KIND_RELATION      # C.10
        if error or result is None:
            job_store.update(project, jid, state="failed", why=DIED, error=error or "no result",
                             finished=job_store.now())
            from src.ai import book_check_job as bcj
            name = self._name(job)
            bcj.log_crash(_say(project, f"{_the(job)} for {name} stopped with an error "
                                        f"at chapter {where}: {error or 'no result'}"))
            self._notice(_say(project, DIED))
        else:
            report, w = result
            done = int(job.get("done") or 0)
            if w.gone in ("unreachable", "busy_device"):
                job_store.update(project, jid, state="waiting", error=w.error,
                                 why=_say(project, f"The model server stopped answering at "
                                                   f"chapter {where}"),
                                 gone_since=job.get("gone_since") or job_store.now())
                self._retry_timer.start()
                self._notice(_say(project, f"{what} waiting: the model server stopped "
                                           f"answering at chapter {where} (“{w.error}”). "
                                           f"{done} chapters are kept. Trying again every "
                                           f"{RETRY_MS // 60000} minutes."))
            elif w.gone == "refused":
                job_store.update(project, jid, state="paused", error=w.error,
                                 why="The server wants a key" if "key" in w.error.lower()
                                 or "401" in w.error or "403" in w.error
                                 else "The server refused the question")
                self._notice(_say(project, f"{what} paused at chapter {where}: "
                                           f"{w.error} Press Resume once it is put right."))
            elif w.gone == "cancelled":
                job_store.update(project, jid, state="paused",
                                 why="You cancelled the wait for the model")
            elif not getattr(report, "complete", True):
                job_store.update(project, jid, state="paused", why=PAUSED_BY_YOU)
            else:
                total = len(getattr(report, "chapters", []) or [])
                job_store.update(project, jid, state="done", why="", finished=job_store.now(),
                                 done=total, total=total, tasks={}, gone_since=None)
                if getattr(report, "no_model", False):
                    self._notice("No model is set up, so nothing was read for the tests in Feedback."
                                 if tests else "No model is set up, so nothing was read with "
                                 "a reader's eye." if reader else
                                 "No model is set up, so nothing was read of how they see "
                                 "each other." if relation else
                                 "No model is set up, so this was a scan.")
                elif tests:
                    n = len(getattr(report, "read", []) or [])
                    kept = int(getattr(report, "skipped", 0) or 0)
                    self._notice(_say(project, f"Read for the tests in Feedback: {n} chapter"
                                               f"{'s' if n != 1 else ''} read"
                                               + (f"; {kept} unchanged since the last read."
                                                  if kept else ".")))
                elif reader:                      # P.7
                    n = len(getattr(report, "read", []) or [])
                    kept = int(getattr(report, "skipped", 0) or 0)
                    bad = int(getattr(report, "failed", 0) or 0)
                    self._notice(_say(project, f"Reader's eye: {n} chapter"
                                               f"{'s' if n != 1 else ''} read"
                                               + (f"; {kept} already read as they are."
                                                  if kept else ".")
                                               + (f" {bad} could not be read (the model's "
                                                  f"answer could not be used); they are "
                                                  f"read next time." if bad else "")))
                elif relation:                    # C.10
                    n = len(getattr(report, "read", []) or [])
                    kept = int(getattr(report, "skipped", 0) or 0)
                    bad = int(getattr(report, "failed", 0) or 0)
                    who = " and ".join(job.get("pair") or []) or "the two"
                    self._notice(_say(project, f"How {who} see each other: {n} chapter"
                                               f"{'s' if n != 1 else ''} read"
                                               + (f"; {kept} already read as they are."
                                                  if kept else ".")
                                               + (f" {bad} could not be read (the model's "
                                                  f"answer could not be used); they are "
                                                  f"read next time." if bad else "")))
                elif not job.get("quiet"):
                    self._notice(_say(project, f"Book check done: {total} chapters judged."))
        self._awake_off()
        self.finished.emit(None if tests or reader or relation else report)   # L.5, P.7, C.10
        self._next()
        self.changed.emit()

    def _name(self, job: Dict[str, Any]) -> str:
        try:
            return self.project.scope_label(job.get("scope") or None)
        except Exception:
            return "the manuscript"

    def _where(self, job: Dict[str, Any]) -> str:
        got = self._progress.get(job.get("id"))
        done, total = (got[0], got[1]) if got else (int(job.get("done") or 0),
                                                     int(job.get("total") or 0))
        return f"{min(done + 1, total) if total else done + 1} of {total}"

    # ── waiting for the server ──

    def _retry(self) -> None:
        waiting = [j for j in self.jobs() if j.get("state") == "waiting"]
        if not waiting:
            self._retry_timer.stop()
            return
        if self._probe is not None:
            return
        j = waiting[0]
        try:
            since = datetime.fromisoformat(str(j.get("gone_since")))
            gone_for = (datetime.now() - since).total_seconds()
        except (TypeError, ValueError):
            gone_for = 0.0
        if gone_for >= GIVE_UP_S:
            job_store.update(self.project, j["id"], state="paused",
                             why=f"Paused: the model server has not answered since "
                                 f"{_clock(str(j.get('gone_since')))}")
            self._after_change()
            return
        from src.ai import book_check_job as bcj
        from src.ui.background import run_background
        address, project, jid = j.get("address") or "", self.project, j["id"]

        def done(result, _error):
            self._probe = None
            if project is not self.project:
                return
            now = job_store.find(project, jid) or {}
            if now.get("state") != "waiting":
                return
            if result == "up":
                self._notice(_say(project, f"The model server is back; carrying on at chapter "
                                           f"{int(now.get('done') or 0) + 1}."))
                self.resume(jid)
            elif result == "refused":
                job_store.update(project, jid, state="paused", why="The server wants a key")
                self._after_change()
        self._probe = run_background(lambda: bcj.probe(address), done, owner=self,
                                     label="book check probe")

    # ── keeping the Mac awake ──

    def _awake_on(self) -> None:
        if self._awake is None:
            from src.ai import book_check_job as bcj
            self._awake = bcj.start_awake()

    def _awake_off(self) -> None:
        if self._awake is not None:
            from src.ai import book_check_job as bcj
            bcj.stop_awake(self._awake)
            self._awake = None

    # ── words ──

    def model_note(self, job_id: str) -> str:
        """"Carrying on with <model>" once, when the model changed."""
        name = self._said_model.pop(job_id, "")
        return f"Carrying on with {name}." if name else ""

    def line(self):
        """(text, tooltip) of the status-bar line, or ("", "") for none."""
        project = self.project
        jobs = self.jobs()
        if project is None or not jobs:
            return "", ""
        rank = {"running": 0, "queued": 1, "waiting": 2, "paused": 3, "failed": 4, "done": 5}
        shown = [j for j in jobs if j.get("state") in job_store.OPEN
                 or (j.get("state") in ("done", "failed") and not j.get("seen"))]
        if not shown:
            return "", ""
        running = self.running_id()
        j = sorted(shown, key=lambda x: (0 if x.get("id") == running else 1,
                                         rank.get(x.get("state"), 9)))[0]
        what = KINDS.get(j.get("kind"), "Book check")
        done, total = self.figures(j)
        place = f"{min(done + 1, total) if total else done} of {total}" if total else ""
        state = j.get("state")
        if j.get("id") == running:
            text = f"📖 {what} · {place}" if place else f"📖 {what}"
        elif state in ("queued", "running"):
            mins = max(1, round(RESUME_DELAY_MS / 60000))
            text = (f"📖 {what} carries on in {mins} minute{'s' if mins != 1 else ''}"
                    + (f" · {place}" if place else "")) if self._soon else \
                f"📖 {what} · waits its turn"
        elif state == "waiting":
            text = f"⚠ {what} waiting for the model server"
        elif state == "paused":
            text = f"⏸ {what} paused" + (f" · {place}" if place else "")
        elif state == "failed":
            text = f"⚠ {what} stopped with an error · see the scorecard"
        else:
            text = f"✓ {what} done · see the scorecard"
        tip = self._name(j)
        why = j.get("why") or ""
        if why:
            tip += f": {why}"
        if j.get("error") and state in ("waiting", "paused", "failed"):
            tip += f" (“{j['error']}”)"
        tip += ". Click to see the scorecard."
        return _say(project, text), _say(project, tip)


# ── The main window ──────────────────────────────────────────────────

class _Line(QLabel):
    """The status-bar line: words only, a click shows the scorecard."""

    def __init__(self, runner: JobQueue, window: Any):
        super().__init__(window)
        self.runner, self._window = runner, weakref.ref(window)
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setVisible(False)
        runner.changed.connect(self.refresh)

    def refresh(self) -> None:
        try:
            from PyQt6 import sip
            if sip.isdeleted(self):
                return
        except Exception:
            pass
        text, tip = self.runner.line()
        self.setText(text)
        self.setToolTip(tip)
        self.setVisible(bool(text))

    def mousePressEvent(self, event):
        try:
            from src.ui import screen_groups
            window = self._window()
            if window is not None:
                screen_groups.show(window, window.grader_widget)
        except Exception as e:
            print(f"[jobs] scorecard not shown: {e}")
        self.runner.seen()
        super().mousePressEvent(event)


def install(window: Any) -> Optional[JobQueue]:
    """Make the runner once for the main window: the scorecard listens to
    it, the status bar shows its line, and it follows the window's project.
    The window's ``closeEvent`` calls :func:`closing`."""
    try:
        runner = JobQueue(window)
        runner.window = window
        runner.attach_scorecard(window.grader_widget.scorecard)
        line = _Line(runner, window)
        window.statusBar().addPermanentWidget(line)
        window._job_line = line
        window.job_queue = runner
        window.project_changed.connect(runner.follow_window)
        return runner
    except Exception as e:
        print(f"[jobs] not installed: {e}")
        return None


def closing(window: Any) -> None:
    runner = getattr(window, "job_queue", None)
    if runner is not None:
        try:
            runner.closing()
        except Exception as e:
            print(f"[jobs] not stamped on quit: {e}")
