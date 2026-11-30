"""One on-device model at a time on this computer (piece M.1).

Two programs driving the graphics processor with the on-device (MLX) model
at once crashed the app (decision 12). This is the guard: a file lock shared
by the app, the measurement scripts and anything else that loads the model
through ``mlx_utils.load_mlx_model``.

* **Held** by a process from the moment it loads the on-device model until
  it has none loaded, or until it ends, however it ends (the system frees
  an ``flock`` when the process goes, so a killed holder never blocks
  anyone).
* **Where:** ``/tmp/writingaid-<user id>/on-device-model.lock`` (the
  system's temporary folder, per user; never the project or the settings
  folders). ``WRITINGAID_MODEL_LOCK_DIR`` moves it (the tests use their own
  temporary folder).
* **Waiting:** a script waits and prints once who holds the lock; with
  ``--no-wait`` (``configure(no_wait=True)``) it stops with a clear message
  instead. In the app a model action waits off the main thread and the
  status bar says so, with Cancel (``src/ui/model_wait_notice.py``); on the
  main thread it never waits (the window must not freeze): the action
  fails with the busy message.
* **Giving way:** a holder that has been idle for ``IDLE_UNLOAD_S`` while
  another process waits unloads its model and lets go; it loads again on
  the next use.
* A model on a server or in the cloud never comes here: only the
  on-device loader takes the lock.

No Qt here. Without ``fcntl`` (not macOS or Linux) there is nothing to
guard against (no MLX) and the lock is a no-op.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Callable, Dict, Optional

try:
    import fcntl
except ImportError:                       # pragma: no cover - not macOS/Linux
    fcntl = None

LOCK_NAME = "on-device-model.lock"
ENV_DIR = "WRITINGAID_MODEL_LOCK_DIR"
#: Idle this long while another process waits: unload and let go.
IDLE_UNLOAD_S = 60.0
#: How often a waiter tries again, and the holder looks for waiters.
POLL_S = 0.5
WATCH_S = 5.0
NO_WAIT_EXIT = 3


class ModelBusyError(RuntimeError):
    """Another process holds the on-device model and this one won't wait."""


class ModelWaitCancelled(RuntimeError):
    """The writer cancelled a wait for the on-device model."""


_state = threading.RLock()        # guards everything below
_acquiring = threading.Lock()     # one thread of this process takes the file lock
_fd: Optional[int] = None         # the open, locked file while held
_role = {"kind": "script", "name": ""}
_no_wait = False
_last_used = 0.0
_cancel_gen = 0
_cancelled_at = -1e9
#: A wait that starts this soon after Cancel is cancelled too (a fallback
#: model in the same action must not start a second wait).
CANCEL_GRACE_S = 3.0
_waiters = 0
_notifier: Optional[Callable[[str, Optional[Dict]], None]] = None
_release_cb: Optional[Callable[[bool], bool]] = None
_watcher: Optional[threading.Thread] = None
_watch_stop = threading.Event()


# ── where, and who ──────────────────────────────────────────────────

def lock_dir() -> Path:
    override = os.environ.get(ENV_DIR, "").strip()
    if override:
        return Path(override)
    base = Path("/tmp") if Path("/tmp").is_dir() else Path(tempfile.gettempdir())
    uid = os.getuid() if hasattr(os, "getuid") else os.environ.get("USERNAME", "user")
    return base / f"writingaid-{uid}"


def lock_path() -> Path:
    return lock_dir() / LOCK_NAME


def set_role(kind: str, name: str = "") -> None:
    """``"app"`` for the app's window; scripts are ``"script"`` (default)."""
    _role["kind"], _role["name"] = kind, name


def configure(*, no_wait: Optional[bool] = None) -> None:
    global _no_wait
    if no_wait is not None:
        _no_wait = bool(no_wait)


def set_notifier(fn: Optional[Callable[[str, Optional[Dict]], None]]) -> None:
    """``fn("waiting", holder)`` when this process starts waiting and
    ``fn("done", None)`` when it stops. Without one, waits are printed."""
    global _notifier
    _notifier = fn


def set_release_callback(fn: Optional[Callable[[bool], bool]]) -> None:
    """``fn(unload)``: with ``unload`` True, unload what can be unloaded
    without waiting; then, when nothing on-device is loaded, call
    ``release()`` and return True."""
    global _release_cb
    _release_cb = fn


def _me() -> Dict:
    name = _role["name"] or Path(sys.argv[0] or "python").name
    return {"pid": os.getpid(), "kind": _role["kind"], "name": name,
            "since": time.strftime("%Y-%m-%d %H:%M:%S")}


def read_holder(path: Optional[Path] = None) -> Dict:
    """What the lock file says about its holder ({} if unreadable)."""
    try:
        data = json.loads((path or lock_path()).read_text(encoding="utf-8") or "{}")
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def describe(holder: Dict) -> str:
    pid = holder.get("pid")
    if holder.get("kind") == "app":
        return f"the app (process {pid})"
    if holder.get("name"):
        return f"another script, {holder['name']} (process {pid})"
    return f"another program (process {pid})" if pid else "another program"


def busy_message(holder: Dict) -> str:
    """The app's words while it waits."""
    if holder.get("kind") == "app":
        return "The model is busy in another copy of the app. This will start when it ends."
    return "The model is busy with a measurement. This will start when it ends."


# ── holding ─────────────────────────────────────────────────────────

def held() -> bool:
    with _state:
        return _fd is not None


def touch() -> None:
    """The model was just used (keeps an idle unload away)."""
    global _last_used
    _last_used = time.monotonic()


def idle_seconds() -> float:
    return time.monotonic() - _last_used


def _try_lock(path: Path) -> Optional[int]:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(str(path), os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        return None
    return fd


def _take(fd: int) -> None:
    global _fd
    try:
        os.ftruncate(fd, 0)
        os.write(fd, json.dumps(_me()).encode("utf-8"))
    except OSError:
        pass
    with _state:
        _fd = fd
    touch()
    _start_watcher()


def _on_gui_thread() -> bool:
    if threading.current_thread() is not threading.main_thread():
        return False
    qtw = sys.modules.get("PyQt6.QtWidgets")
    try:
        return qtw is not None and qtw.QApplication.instance() is not None
    except Exception:
        return False


def acquire() -> None:
    """Hold the lock for this process, waiting if another process has it.

    Raises ``ModelBusyError`` (``--no-wait``, or on the app's main thread)
    or ``ModelWaitCancelled`` (Cancel pressed while waiting)."""
    if fcntl is None or held():
        touch()
        return
    gen = _cancel_gen
    while not _acquiring.acquire(timeout=POLL_S):     # another thread is waiting
        if _cancel_gen != gen:
            raise ModelWaitCancelled("Cancelled: the model was busy.")
    try:
        if held():
            touch()
            return
        path = lock_path()
        fd = _try_lock(path)
        if fd is not None:
            _take(fd)
            return
        holder = read_holder(path)
        if time.monotonic() - _cancelled_at < CANCEL_GRACE_S:
            raise ModelWaitCancelled("Cancelled: the model was busy.")
        if _no_wait:
            raise ModelBusyError(
                f"The on-device model is in use by {describe(holder)}. Not waiting "
                f"(--no-wait): run again when it has finished.")
        if _role["kind"] == "app" and _on_gui_thread():
            raise ModelBusyError(busy_message(holder).replace(
                "This will start when it ends.", "Try again when it ends."))
        _wait(path, holder, gen)
    finally:
        _acquiring.release()


def _wait(path: Path, holder: Dict, gen: int) -> None:
    global _waiters
    marker = path.parent / f"waiting-{os.getpid()}.json"
    try:
        marker.write_text(json.dumps(_me()), encoding="utf-8")
    except OSError:
        pass
    with _state:
        _waiters += 1
        first = _waiters == 1
    if first:
        _say("waiting", holder)
    try:
        while True:
            if _cancel_gen != gen:
                raise ModelWaitCancelled("Cancelled: the model was busy.")
            time.sleep(POLL_S)
            fd = _try_lock(path)
            if fd is not None:
                _take(fd)
                return
    finally:
        try:
            marker.unlink()
        except OSError:
            pass
        with _state:
            _waiters -= 1
            last = _waiters == 0
        if last:
            _say("done", None)


def _say(event: str, holder: Optional[Dict]) -> None:
    fn = _notifier
    if fn is not None:
        try:
            fn(event, holder)
        except Exception as e:
            print(f"[model lock] {e}")
        return
    if event == "waiting":
        print(f"The on-device model is in use by {describe(holder or {})}. "
              f"Waiting for it to finish (one model at a time; --no-wait stops instead)...",
              flush=True)
    else:
        print("The on-device model is free: carrying on.", flush=True)


def waiting() -> bool:
    with _state:
        return _waiters > 0


def cancel_waits() -> None:
    """Stop every wait in this process (each raises ModelWaitCancelled)."""
    global _cancel_gen, _cancelled_at
    _cancel_gen += 1
    _cancelled_at = time.monotonic()


def release() -> None:
    """Let go (nothing loaded any more, or the process is ending)."""
    global _fd
    with _state:
        fd, _fd = _fd, None
    if fd is None:
        return
    _watch_stop.set()
    try:
        os.ftruncate(fd, 0)
    except OSError:
        pass
    try:
        fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def others_waiting() -> bool:
    """Another live process has said it is waiting for the lock."""
    try:
        markers = list(lock_dir().glob("waiting-*.json"))
    except OSError:
        return False
    for m in markers:
        try:
            pid = int(m.stem.split("-", 1)[1])
        except ValueError:
            continue
        if pid == os.getpid():
            continue
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            try:
                m.unlink()                 # a waiter that was killed
            except OSError:
                pass
            continue
        except OSError:
            pass                           # alive, someone else's: count it
        return True
    return False


def check_idle() -> bool:
    """One look by the holder: let go when nothing is loaded, or (idle for
    ``IDLE_UNLOAD_S`` while another process waits) unload and let go.
    True when the lock was released. The release callback does both, and
    calls ``release()`` itself while it holds the in-process model locks, so
    no load can start in between."""
    cb = _release_cb
    if not held() or cb is None:
        return False
    unload = idle_seconds() >= IDLE_UNLOAD_S and others_waiting()
    try:
        return bool(cb(unload))
    except Exception as e:
        print(f"[model lock] {e}")
        return False


def _start_watcher() -> None:
    global _watcher
    if _watcher is not None and _watcher.is_alive():
        return
    _watch_stop.clear()

    def watch() -> None:
        while not _watch_stop.wait(WATCH_S):
            try:
                if check_idle():
                    return
            except Exception as e:
                print(f"[model lock] {e}")
    _watcher = threading.Thread(target=watch, name="model-lock-watch", daemon=True)
    _watcher.start()


def free_or_busy_message(path: Optional[Path] = None) -> str:
    """For ``--no-wait`` before a script starts: "" when nobody else holds
    the lock, else the message to stop with."""
    if fcntl is None or held():
        return ""
    path = path or lock_path()
    fd = _try_lock(path)
    if fd is not None:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)
        return ""
    return (f"The on-device model is in use by {describe(read_holder(path))}. "
            f"Not waiting (--no-wait): run again when it has finished.")


def script_setup(no_wait: bool) -> Optional[str]:
    """What a measurement script calls before it builds its model: with
    ``no_wait`` the message to stop with when the model is busy, else
    None (a busy model is then waited for, with one line printed)."""
    configure(no_wait=no_wait)
    if no_wait:
        return free_or_busy_message() or None
    return None
