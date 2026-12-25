"""Work handed from another thread to the window's own (SP.16).

A search can finish the index on a worker thread, and what it counted is then
to be kept in a quiet turn of the window's loop (``kept_work.later``). A timer
cannot be started from a thread with no loop of its own, so the work is sent
by a signal to an object that lives on the window's thread, which Qt queues.

``post(work)`` from any thread: ``work`` runs on the window's thread, soon.
False when no application is running (then nothing is run).

``in_turn(work)`` is the same, but never at once: asked for from the window's own
thread too, it waits its turn, so what several threads ask for runs in the
order it was asked for (LF.19: a voice that starts, fails and ends).
"""

from __future__ import annotations

import threading
from typing import Any, Callable, Optional

from PyQt6 import sip
from PyQt6.QtCore import QCoreApplication, QObject, Qt, pyqtSignal, pyqtSlot

_lock = threading.Lock()
_poster: Optional["_Poster"] = None
_for_app: Optional[int] = None


class _Poster(QObject):
    go = pyqtSignal(object)
    turn = pyqtSignal(object)

    def __init__(self) -> None:
        super().__init__()
        self.go.connect(self._run)
        self.turn.connect(self._run, Qt.ConnectionType.QueuedConnection)

    @pyqtSlot(object)
    def _run(self, work: Callable[[], Any]) -> None:
        try:
            work()
        except Exception as e:                       # an exception escaping a slot aborts PyQt6
            print(f"[main turn] {e}")


def _the_poster() -> Optional[_Poster]:
    global _poster, _for_app
    app = QCoreApplication.instance()
    if app is None or sip.isdeleted(app):
        return None
    with _lock:
        if _poster is None or sip.isdeleted(_poster) or _for_app != id(app):
            poster = _Poster()
            if threading.current_thread() is not threading.main_thread():
                poster.moveToThread(app.thread())
            _poster, _for_app = poster, id(app)
        return _poster


def post(work: Callable[[], Any]) -> bool:
    poster = _the_poster()
    if poster is None:
        return False
    poster.go.emit(work)
    return True


def in_turn(work: Callable[[], Any]) -> bool:
    poster = _the_poster()
    if poster is None:
        return False
    poster.turn.emit(work)
    return True
