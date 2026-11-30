"""Guards for the whole test run (piece S.2), installed by ``conftest.py``.

1. **No real model.** Every way this computer loads model weights (MLX's
   ``mlx_lm`` / ``mlx_vlm`` / ``mlx_audio``, Hugging Face's
   ``transformers`` / ``diffusers`` / ``peft``, which the trained-model
   loader and every other loader in the app go through) raises
   :class:`RealModelInTest` under pytest. The libraries are patched as
   they are imported (an import hook), so nothing heavy is imported to
   install the guard. A test that hands in a fake (a fake module in
   ``sys.modules``, or a monkeypatched loader) never reaches the guard.
   L.6 found a test that loaded ``gemma-4-12b-it-4bit`` (53 s) by mistake.

2. **No LanguageTool server outlives its test process.** Each Java server
   a test process starts (through ``language_tool_python``, which both the
   proofing engine and the chapter analysis use) is recorded by its process
   id and start time, and watched by a small process of its own that stops
   it when the test process is gone, however it ended (killed, aborted, a
   crashed worker). At the end of the run the servers this run recorded and
   that are still running are stopped. Only those: a process whose id was
   reused (its start time differs) or whose parent is the writer's
   ``main.py`` is never touched.
"""

from __future__ import annotations

import importlib.abc
import importlib.util
import os
import subprocess
import sys
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Tuple


# ── Import hook ──────────────────────────────────────────────────────

_PATCHES: Dict[str, List[Callable[[Any], None]]] = {}
_busy = threading.local()


class _PatchingLoader(importlib.abc.Loader):
    """The module's own loader, then the guard's patches."""

    def __init__(self, real, name: str):
        self._real, self._name = real, name

    def create_module(self, spec):
        return self._real.create_module(spec)

    def exec_module(self, module):
        self._real.exec_module(module)
        _apply(self._name, module)

    def __getattr__(self, attr):
        return getattr(self._real, attr)


class _Finder(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name not in _PATCHES:
            return None
        seen = getattr(_busy, "names", None)
        if seen is None:
            seen = _busy.names = set()
        if name in seen:
            return None
        seen.add(name)
        try:
            spec = None
            for finder in sys.meta_path:
                if finder is _FINDER or not hasattr(finder, "find_spec"):
                    continue
                spec = finder.find_spec(name, path, target)
                if spec is not None:
                    break
        finally:
            seen.discard(name)
        if spec is None or spec.loader is None or not hasattr(spec.loader, "exec_module"):
            return spec
        spec.loader = _PatchingLoader(spec.loader, name)
        return spec


_FINDER = _Finder()


def _apply(name: str, module: Any) -> None:
    for patch in _PATCHES.get(name, []):
        try:
            patch(module)
        except Exception as e:          # a library that changed shape: say so, carry on
            print(f"[run guards] could not guard {name}: {type(e).__name__}: {e}")


def _when_imported(name: str, patch: Callable[[Any], None]) -> None:
    _PATCHES.setdefault(name, []).append(patch)
    if _FINDER not in sys.meta_path:
        sys.meta_path.insert(0, _FINDER)
    if name in sys.modules:
        _apply_one(sys.modules[name], patch, name)


def _apply_one(module, patch, name):
    try:
        patch(module)
    except Exception as e:
        print(f"[run guards] could not guard {name}: {type(e).__name__}: {e}")


# ── 1. No real model ─────────────────────────────────────────────────

class RealModelInTest(RuntimeError):
    """A test reached a real model loader."""


#: What tests tried to load since the last :func:`take_attempts`.
attempts: List[str] = []
_attempts_lock = threading.Lock()


def _first_name(args, kwargs) -> str:
    for a in list(args) + list(kwargs.values()):
        if isinstance(a, (str, os.PathLike)):
            return str(a)
    return ""


def _refuse(what: str) -> Callable[..., Any]:
    def guard(*args, **kwargs):
        name = _first_name(args, kwargs)
        message = (f"A test tried to load a real model on this computer with {what}"
                   + (f" ({name})" if name else "") + ". Tests never load real weights: "
                   "hand the test a fake model (a fake client, a fake loader, or a fake "
                   "module in sys.modules).")
        with _attempts_lock:
            attempts.append(message)
        raise RealModelInTest(message)
    guard._writingaid_refuses = what          # type: ignore[attr-defined]
    return guard


def _function(attr: str, what: str) -> Callable[[Any], None]:
    def patch(module):
        if hasattr(module, attr):
            setattr(module, attr, _refuse(what))
    return patch


def _class_method(cls_name: str, what: str) -> Callable[[Any], None]:
    def patch(module):
        cls = getattr(module, cls_name, None)
        if cls is not None and hasattr(cls, "from_pretrained"):
            refuse = _refuse(what)
            cls.from_pretrained = classmethod(lambda c, *a, **k: refuse(*a, **k))
    return patch


#: Every loader of weights, by the module that defines it.
MODEL_LOADERS: Tuple[Tuple[str, Callable[[Any], None]], ...] = (
    ("mlx_lm.utils", _function("load", "mlx_lm.load")),
    ("mlx_lm.utils", _function("load_model", "mlx_lm.load_model")),
    ("mlx_lm", _function("load", "mlx_lm.load")),
    ("mlx_vlm.utils", _function("load", "mlx_vlm.load")),
    ("mlx_vlm.utils", _function("load_model", "mlx_vlm.load_model")),
    ("mlx_vlm", _function("load", "mlx_vlm.load")),
    ("mlx_audio.tts.utils", _function("load_model", "mlx_audio's load_model")),
    ("transformers.modeling_utils",
     _class_method("PreTrainedModel", "transformers' from_pretrained")),
    ("transformers.models.auto.auto_factory",
     _class_method("_BaseAutoModelClass", "transformers' AutoModel.from_pretrained")),
    ("transformers.pipelines", _function("pipeline", "transformers.pipeline")),
    ("diffusers.pipelines.pipeline_utils",
     _class_method("DiffusionPipeline", "diffusers' from_pretrained")),
    ("diffusers.models.modeling_utils",
     _class_method("ModelMixin", "diffusers' from_pretrained")),
    ("peft.peft_model", _class_method("PeftModel", "peft's from_pretrained")),
)


def install_model_guard() -> None:
    if getattr(install_model_guard, "_done", False):
        return
    install_model_guard._done = True        # type: ignore[attr-defined]
    for module, patch in MODEL_LOADERS:
        _when_imported(module, patch)


def take_attempts() -> List[str]:
    with _attempts_lock:
        got = list(attempts)
        attempts.clear()
    return got


# ── 2. No LanguageTool server left behind ────────────────────────────

RUN_FILE_ENV = "WRITINGAID_LT_RUN_FILE"
owns_run_file = ""          #: set in the process that made the run file
#: Servers this process started: (pid, start time).
recorded: List[Tuple[int, float]] = []
_watchers: List[subprocess.Popen] = []

#: The watcher: stops the server once the process that started it is gone
#: (it is then no longer this watcher's parent), and ends by itself when the
#: server stops first. Never a process whose start time differs (its id was
#: reused) or whose parent is the writer's main.py.
WATCHER = r"""
import os, sys, time
import psutil
parent, pid, made = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3])
def ours():
    try:
        p = psutil.Process(pid)
        return p if abs(p.create_time() - made) < 0.5 and p.is_running() \
            and p.status() != psutil.STATUS_ZOMBIE else None
    except psutil.Error:
        return None
while True:
    if ours() is None:
        sys.exit(0)
    if os.getppid() != parent:
        break
    time.sleep(0.5)
p = ours()
if p is None:
    sys.exit(0)
try:
    up = p.parent()
    if up is not None and any(os.path.basename(a) == "main.py" for a in up.cmdline()):
        sys.exit(0)
except psutil.Error:
    pass
try:
    kids = p.children(recursive=True)
    p.terminate()
    gone, alive = psutil.wait_procs([p] + kids, timeout=5)
    for q in alive:
        q.kill()
except psutil.Error:
    pass
"""


def _start_time(pid: int) -> Optional[float]:
    try:
        import psutil
        return psutil.Process(pid).create_time()
    except Exception:
        return None


def watch_languagetool(pid: int) -> None:
    """Record a LanguageTool server this process started, and watch it."""
    if any(p == pid for p, _ in recorded):
        return
    made = _start_time(pid)
    if made is None:
        return
    recorded.append((pid, made))
    run_file = os.environ.get(RUN_FILE_ENV)
    if run_file:
        try:
            with open(run_file, "a", encoding="utf-8") as f:
                f.write(f"{pid} {made!r}\n")
        except OSError:
            pass
    try:
        _watchers.append(subprocess.Popen(
            [sys.executable, "-c", WATCHER, str(os.getpid()), str(pid), repr(made)],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=True, close_fds=True))
    except OSError as e:
        print(f"[run guards] LanguageTool server {pid} not watched: {e}")


def _watched_start(real: Callable[..., Any]) -> Callable[..., Any]:
    def _start_local_server(self, *args, **kwargs):
        try:
            return real(self, *args, **kwargs)
        finally:
            server = getattr(self, "_server", None)
            pid = getattr(server, "pid", None)
            if isinstance(pid, int):
                watch_languagetool(pid)
    _start_local_server._writingaid_watched = True   # type: ignore[attr-defined]
    return _start_local_server


def _patch_language_tool(module) -> None:
    cls = getattr(module, "LanguageTool", None)
    real = getattr(cls, "_start_local_server", None)
    if real is None or getattr(real, "_writingaid_watched", False):
        return
    cls._start_local_server = _watched_start(real)


def install_languagetool_guard() -> None:
    if getattr(install_languagetool_guard, "_done", False):
        return
    install_languagetool_guard._done = True    # type: ignore[attr-defined]
    _when_imported("language_tool_python.server", _patch_language_tool)


def read_run_file(path: str) -> List[Tuple[int, float]]:
    out: List[Tuple[int, float]] = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                parts = line.split()
                if len(parts) == 2:
                    try:
                        out.append((int(parts[0]), float(parts[1])))
                    except ValueError:
                        pass
    except OSError:
        pass
    return out


def _under_main(proc) -> bool:
    try:
        up = proc.parent()
        return up is not None and any(os.path.basename(a) == "main.py" for a in up.cmdline())
    except Exception:
        return False


def sweep(records: List[Tuple[int, float]], wait: float = 5.0) -> List[int]:
    """Stop the recorded servers still running (the same process: the same
    start time), never one whose parent is the writer's main.py. Returns
    the ids stopped."""
    try:
        import psutil
    except Exception:
        return []
    stopping = []
    for pid, made in records:
        try:
            p = psutil.Process(pid)
            if abs(p.create_time() - made) >= 0.5 or _under_main(p):
                continue
            if p.status() == psutil.STATUS_ZOMBIE:
                continue
            kids = p.children(recursive=True)
            p.terminate()
            stopping.extend([p] + kids)
        except psutil.Error:
            continue
    if not stopping:
        return []
    _gone, alive = psutil.wait_procs(stopping, timeout=wait)
    for q in alive:
        try:
            q.kill()
        except psutil.Error:
            pass
    return [p.pid for p in stopping]


def finish_watchers() -> None:
    """Reap the watchers that have ended (no zombies left behind)."""
    for w in list(_watchers):
        if w.poll() is not None:
            _watchers.remove(w)


def wait_gone(pid: int, made: float, timeout: float) -> bool:
    """True once the process (that start time) is gone, within ``timeout``."""
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        got = _start_time(pid)
        if got is None or abs(got - made) >= 0.5:
            return True
        try:
            import psutil
            if psutil.Process(pid).status() == psutil.STATUS_ZOMBIE:
                return True
        except Exception:
            return True
        time.sleep(0.1)
    return False
