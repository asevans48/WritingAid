"""The work of a book-check job (8.1b), without Qt.

A job is the 2.3 whole-book check (``readiness.book_report``), unchanged,
with three things around it (design §5, 8.1a):

* **a watcher on the model** (:func:`watch`): every request passes through
  unchanged, but one that fails because the model **could not be reached**
  (nothing answers, a time-out, a dropped line, a busy server) or was
  **refused** (a key, a wrong address) is noted, and no further request is
  sent: the chapter in hand keeps its scan and the job stops before the
  next. Any other failure (a bad reply, a request too long for the model)
  is that chapter's alone, as in 2.3. A server's client is told it serves a
  job (``for_job``), so nothing stands in for it: the job waits for the
  server instead. On the on-device model the watcher waits a moment after
  each request, so the writer's own request goes first (design §6);
* **the job's own project** (:func:`run`): every request is sent with the
  job's project's "Keep this project on my own machines" tick
  (``own_machines.for_project``), and as background work
  (``task_server.background``), so the writer's questions go ahead of it;
* **the box's task numbers** kept in the job file
  (``job_store.HeldTasks``), so a restart fetches an answer the box is
  still working on instead of asking again.

Also here: :func:`probe` (is the server back?), keeping the Mac awake
while a job runs (:func:`start_awake`), and the line a dead or interrupted
job leaves in ``~/.creativeos/crash.log``.
"""

from __future__ import annotations

import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple

#: Seconds an on-device job waits after each request, so the writer goes first.
GIVE_WAY_S = 1.0

#: How a failure is read. "unreachable" and "busy" wait and try again;
#: "refused" waits for the writer (a key or an address will not mend
#: itself); "cancelled" is the writer cancelling a wait for the model.
UNREACHABLE = ("unreachable", "timeout", "dropped", "busy", "http")
REFUSED = ("key", "missing")

#: The keep-awake helper (macOS's own ``caffeinate``: the system stays
#: awake while this app's process lives and the helper runs; the screen
#: still sleeps). None turns it off (tests).
AWAKE_COMMAND: Optional[list] = (["caffeinate", "-i", "-w", "{pid}"]
                                 if sys.platform == "darwin" else None)
_popen = subprocess.Popen


# ── Reading a failure ────────────────────────────────────────────────

_UNREACHABLE_WORDS = ("couldn't reach", "could not reach", "connection refused",
                      "connection reset", "connection aborted", "timed out", "time-out",
                      "timeout", "didn't answer", "did not answer", "name or service not known",
                      "nodename nor servname", "network is unreachable", "connection error",
                      "failed to establish", "remote end closed", "temporarily unavailable",
                      "service unavailable", "bad gateway", "overloaded")
_REFUSED_WORDS = ("wants a key", "invalid api key", "invalid x-api-key", "unauthorized",
                  "authentication", "401", "403", "permission denied")


def read_failure(error: Any) -> str:
    """"unreachable", "refused", "busy_device", "cancelled" or "" (any other
    failure: that chapter's alone) for an exception or an "Error …" reply."""
    try:
        from src.ai.model_server import ServerError
        if isinstance(error, ServerError):
            if error.kind in UNREACHABLE:
                return "unreachable"
            if error.kind in REFUSED:
                return "refused"
            if error.kind == "cancelled":
                return "cancelled"
            return ""
    except Exception:
        pass
    if isinstance(error, (ConnectionError, TimeoutError)):
        return "unreachable"
    try:
        from src.ai import device_lock
        if isinstance(error, device_lock.ModelWaitCancelled):
            return "cancelled"
        if isinstance(error, device_lock.ModelBusyError):
            return "busy_device"
    except Exception:
        pass
    words = str(error or "").lower()
    if "cancelled: the model was busy" in words:
        return "cancelled"
    if "the model is busy" in words:
        return "busy_device"
    if any(w in words for w in _REFUSED_WORDS):
        return "refused"
    if any(w in words for w in _UNREACHABLE_WORDS):
        return "unreachable"
    return ""


def _is_error_reply(text: Any) -> bool:
    return isinstance(text, str) and text.lstrip().startswith(("Error generating text:",
                                                                "Error:"))


# ── The watcher ──────────────────────────────────────────────────────

class GoneError(RuntimeError):
    """Raised in place of a request once the model is known to be gone."""


class Watch:
    """What the watcher saw: ``gone`` is "", "unreachable", "refused",
    "busy_device" or "cancelled"; ``error`` the first such failure, word for
    word (never a key: the clients never put one in a message)."""

    def __init__(self, llm: Any):
        self.llm = llm
        self.gone = ""
        self.error = ""
        self.requests = 0
        self.device = False
        self._lock = threading.Lock()

    def note(self, kind: str, words: str) -> None:
        with self._lock:
            if kind and not self.gone:
                self.gone, self.error = kind, str(words or "")[:400]


def watch(llm: Any, *, held: Any = None, give_way: Optional[float] = None,
          stop: Optional[Callable[[], bool]] = None) -> Watch:
    """Watch ``llm`` for one job. The model object itself is kept (so every
    check that asks what it is, its name, its size, still reads right); only
    its ``generate_text`` is wrapped, on this instance. ``stop()`` true
    (Pause, quitting, another project): no further request is sent, so only
    the request in hand finishes; its chapter keeps what was judged and the
    rest is asked next time."""
    w = Watch(llm)
    if llm is None:
        return w
    try:
        from src.ai.task_server import TaskServerClient
        if isinstance(llm, TaskServerClient):
            llm.for_job = True                 # waits for the server; nothing stands in
            llm.tasks_held = held
    except Exception:
        pass
    try:
        from src.ai import model_profile
        w.device = bool(model_profile.on_device(llm))
    except Exception:
        w.device = False
    pause = GIVE_WAY_S if give_way is None else give_way
    inner = getattr(llm, "_job_inner", None) or llm.generate_text   # never a watch of a watch

    def generate_text(*args, **kwargs):
        if w.gone:
            raise GoneError(w.error or "The model could not be reached.")
        if stop is not None and stop():
            raise GoneError("The job was paused.")
        w.requests += 1
        try:
            reply = inner(*args, **kwargs)
        except Exception as e:
            w.note(read_failure(e), str(e))
            raise
        finally:
            if w.device and pause > 0:
                time.sleep(pause)               # the writer's request goes first
        failure = getattr(llm, "last_failure", None)
        if isinstance(failure, tuple) and len(failure) == 2:
            kind, words = failure
            w.note({"key": "refused", "missing": "refused", "cancelled": "cancelled"}.get(
                kind, "unreachable" if kind in UNREACHABLE else ""), words)
        elif _is_error_reply(reply):
            w.note(read_failure(reply), reply.split(":", 1)[-1].strip())
        return reply

    try:
        if getattr(llm, "_job_inner", None) is None:
            llm._job_own = "generate_text" in getattr(llm, "__dict__", {})
        llm._job_inner = inner
        llm.generate_text = generate_text
    except Exception as e:                      # a model that can't be wrapped: unwatched
        print(f"[book check job] model not watched: {e}")
    return w


def unwatch(llm: Any) -> None:
    """The model as it was (a model kept between uses is shared)."""
    if llm is None or getattr(llm, "_job_inner", None) is None:
        return
    try:
        if getattr(llm, "_job_own", False):
            llm.generate_text = llm._job_inner      # its own, put back
        else:
            del llm.generate_text                   # the class's again
        del llm._job_inner
        del llm._job_own
    except Exception:
        pass
    try:
        from src.ai.task_server import TaskServerClient
        if isinstance(llm, TaskServerClient):
            llm.for_job, llm.tasks_held = False, None
    except Exception:
        pass


# ── The work ─────────────────────────────────────────────────────────

def run(project: Any, scope: Optional[str], *, make_llm: Callable[[], Any],
        texts: Optional[Dict[str, str]] = None, base: Any = None,
        stop: Callable[[], bool] = lambda: False,
        progress: Optional[Callable[[int, int, str], None]] = None,
        partial: Optional[Callable[[Any], None]] = None,
        land: Optional[Callable[[str, Dict[str, Any]], bool]] = None,
        held: Any = None, on_model: Optional[Callable[[Any], None]] = None,
        give_way: Optional[float] = None) -> Tuple[Any, Watch]:
    """The book check for one manuscript as a job: (the report, the watch).
    Runs on the job's thread; touches no widget."""
    from src.ai import own_machines, readiness as rd, task_server
    with own_machines.for_project(project), task_server.background():
        try:
            llm = make_llm()
        except Exception as e:
            print(f"[book check job] model unavailable: {e}")
            llm = None
        w = watch(llm, held=held, give_way=give_way, stop=stop)
        if on_model is not None:
            on_model(llm)
        scanner = rd.Scanner(project, base)
        try:
            report = rd.book_report(project, scope, texts=texts, scanner=scanner,
                                    use_cache=True, progress=progress,
                                    stop=lambda: bool(stop() or w.gone), llm=llm,
                                    partial=partial if llm is not None else None, land=land)
        finally:
            unwatch(llm)
        report.no_model = llm is None
    return report, w


def model_address(llm: Any) -> str:
    """A server model's address (no key), else ""."""
    try:
        from src.ai.task_server import TaskServerClient
        if isinstance(llm, TaskServerClient):
            return llm.server_url or ""
    except Exception:
        pass
    if str(getattr(getattr(llm, "provider", None), "value", "") or "") == "server":
        return getattr(llm, "server_url", "") or ""
    return ""


def probe(address: str) -> str:
    """Is the server at ``address`` answering? "up", "down" or "refused".
    A ten-second question with no model work (its list of models, or the
    box's description of itself). No address (an online model, this
    computer): "up", and the next request is the try."""
    if not address:
        return "up"
    from src.ai import model_server, task_server
    key = task_server.key_for(address)
    got = "down"
    try:
        model_server.list_models(address, key, timeout=10)
        got = "up"
    except model_server.ServerError as e:
        if e.kind == "key":
            got = "refused"
        elif e.kind == "missing":
            try:
                from src.ai import box_route
                got = "up" if box_route.find(address, key, timeout=10) else "down"
            except model_server.ServerError as e2:
                got = "refused" if e2.kind == "key" else "down"
    except Exception:
        got = "down"
    if got == "up":                     # no longer skipped as "off a few minutes ago"
        for at in {address, task_server.address(address)}:
            task_server._mark_up(at)
    return got


# ── Keeping the Mac awake (design §5, the writer's answer 3) ─────────

def start_awake() -> Any:
    """Start the keep-awake helper; a handle for :func:`stop_awake`, or None."""
    if not AWAKE_COMMAND:
        return None
    import os
    cmd = [c.replace("{pid}", str(os.getpid())) for c in AWAKE_COMMAND]
    try:
        return _popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                      stderr=subprocess.DEVNULL)
    except Exception as e:
        print(f"[book check job] the Mac is not kept awake: {e}")
        return None


def stop_awake(handle: Any) -> None:
    if handle is None:
        return
    try:
        handle.terminate()
    except Exception:
        pass


# ── The crash log (0.5) ──────────────────────────────────────────────

def crash_log_path() -> Path:
    return Path.home() / ".creativeos" / "crash.log"


def log_crash(line: str) -> None:
    """One dated line in ``~/.creativeos/crash.log``."""
    try:
        p = crash_log_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} {line}\n")
    except Exception as e:
        print(f"[book check job] crash log not written: {e}")
