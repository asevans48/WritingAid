"""Work handed from another thread to the window's own (SP.16).

A search can finish the index on a worker thread, and what it counted is then
to be kept in a quiet turn of the window's loop (``kept_work.later``). A timer
cannot be started from a thread with no loop of its own, so the work is sent
by a signal to an object that lives on the window's thread, which Qt queues.

``post(work)`` from any thread: ``work`` runs on the window's thread, soon.
False when no application is running (then nothing is run).
"""

from __future__ import annotations

import threading
from typing import Any, Callable, Optional

from PyQt6 import sip
from PyQt6.QtCore import QCoreApplication, QObject, pyqtSignal, pyqtSlot

_lock = threading.Lock()
_poster: Optional["_Poster"] = None
_for_app: Optional[int] = None


class _Poster(QObject):
    go = pyqtSignal(object)

    def __init__(self) -> None:
        super().__init__()
        self.go.connect(self._run)

    @pyqtSlot(object)
    def _run(self, work: Callable[[], Any]) -> None:
        try:
            work()
        except Exception as e:                       # an exception escaping a slot aborts PyQt6
            print(f"[main turn] {e}")


def post(work: Callable[[], Any]) -> bool:
    global _poster, _for_app
    app = QCoreApplication.instance()
    if app is None or sip.isdeleted(app):
        return False
    with _lock:
        if _poster is None or sip.isdeleted(_poster) or _for_app != id(app):
            poster = _Poster()
            if threading.current_thread() is not threading.main_thread():
                poster.moveToThread(app.thread())
            _poster, _for_app = poster, id(app)
        poster = _poster
    poster.go.emit(work)
    return True
