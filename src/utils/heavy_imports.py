"""Loading a big library while the app is open (SP.2).

``torch`` and ``transformers`` used to be loaded while the window was being
built. Now the first thing that needs one loads it, often a background
worker, and loading them makes about a million objects. Python's collector
would run in the middle of that, on the worker's thread, and could free Qt
objects there, which crashes the app (why the editor collects before it
starts a worker; speed.md, danger 6). So the collector waits while the
library is read.
"""

from __future__ import annotations

import contextlib
import gc
import importlib
import sys
import threading
from typing import Iterator

_lock = threading.Lock()
_loading = 0
_was_on = False


@contextlib.contextmanager
def collector_waits() -> Iterator[None]:
    """No collection until the last of the threads in here has left."""
    global _loading, _was_on
    with _lock:
        if _loading == 0:
            _was_on = gc.isenabled()
            gc.disable()
        _loading += 1
    try:
        yield
    finally:
        with _lock:
            _loading -= 1
            if _loading == 0 and _was_on:
                gc.enable()


def load_quietly(*names: str) -> None:
    """Read each library now (``"transformers:AutoTokenizer"`` for a part it
    reads only when asked). Nothing is said when one will not load: the
    caller's own import, straight after, says what it always has."""
    for name in names:
        module, _, part = name.partition(":")
        loaded = sys.modules.get(module)
        if loaded is not None and not part:
            continue
        with collector_waits():
            try:
                loaded = importlib.import_module(module)
                if part:
                    getattr(loaded, part)
            except Exception:
                pass
