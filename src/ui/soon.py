"""Something to do in a moment, if what it touches is still there.

``QTimer.singleShot(0, lambda: box.setFocus())`` runs after the event in
hand. If the window has closed by then, ``box`` is gone, and an error in a
timer stops the whole app (PyQt aborts). ``soon`` looks first.
"""

from __future__ import annotations

from typing import Any, Callable

from PyQt6 import sip
from PyQt6.QtCore import QTimer


def soon(work: Callable[[], Any], *needs: Any, ms: int = 0) -> None:
    """Call ``work`` after ``ms``, unless one of ``needs`` was deleted."""
    def run() -> None:
        if not any(isinstance(n, sip.simplewrapper) and sip.isdeleted(n) for n in needs):
            work()
    QTimer.singleShot(ms, run)
