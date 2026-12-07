"""Long drafting work off the window's thread (piece A.24, 4 Dec).

One worker at a time per window for the drafting flow; what it returns is
checked before it lands (the window may have closed: rule 15);
:func:`stop_all` asks every flow to stop after the request in hand and
waits for the workers when the window closes, so none is left running.
:func:`on_ui` runs a call on the window's thread (the beat window is
opened from the engine's worker).
"""

from __future__ import annotations

import threading
from typing import Any, Callable

from PyQt6.QtCore import QObject, QThread, pyqtSignal


class _Worker(QThread):
    landed = pyqtSignal(object)

    def __init__(self, fn: Callable[[], Any]):
        super().__init__()
        self.fn = fn

    def run(self) -> None:
        try:
            result = self.fn()
        except Exception as e:                              # noqa: BLE001
            print(f"[draft worker] {e}")
            result = None
        self.landed.emit(result)


class _Bridge(QObject):
    call = pyqtSignal(object)

    def __init__(self):
        super().__init__()
        self.call.connect(lambda fn: fn())


def _gone(obj: Any) -> bool:
    try:
        from PyQt6 import sip
        return isinstance(obj, sip.simplewrapper) and sip.isdeleted(obj)
    except Exception:
        return False


def _bridge(mw: Any) -> _Bridge:
    b = getattr(mw, "_draft_bridge", None)
    if b is None:
        b = _Bridge()
        mw._draft_bridge = b
    return b


def run(mw: Any, fn: Callable[[], Any], done: Callable[[Any], None]) -> None:
    """``fn`` on a worker; ``done(result)`` on the window's thread, unless the
    window has gone."""
    _bridge(mw)                                     # made on the window's thread
    workers = getattr(mw, "_draft_workers", None)
    if workers is None:
        workers = mw._draft_workers = []
    w = _Worker(fn)
    workers.append(w)

    def landed(result: Any) -> None:
        if w in workers:
            workers.remove(w)
        if _gone(mw) or getattr(mw, "_draft_closing", False):
            return
        try:
            done(result)
        except Exception as e:                          # noqa: BLE001  (never raise in a slot)
            print(f"[draft worker] landing: {e}")
    w.landed.connect(landed)
    w.start()


def on_ui(mw: Any, fn: Callable[[], None]) -> None:
    if threading.current_thread() is threading.main_thread():
        fn()
    else:
        _bridge(mw).call.emit(fn)


def stop_all(mw: Any) -> None:
    """The window is closing: every flow stops after its request; no worker
    is left running."""
    mw._draft_closing = True
    for flow in (getattr(mw, "_draft_flows", None) or {}).values():
        flow.stopping = True
    for writing in (getattr(mw, "_beat_runs", None) or {}).values():     # 6 Dec: beat by beat
        writing.stopping = True
    for w in list(getattr(mw, "_draft_workers", None) or []):
        w.wait(10000)
