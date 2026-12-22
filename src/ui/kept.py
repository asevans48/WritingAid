"""What to do on a signal of a part Qt made itself, kept for as long as it is needed.

``tree.header()``, ``editor.document()``, ``list.model()``, a tab widget's
``tabBar()`` and a box's ``lineEdit()`` are Qt's own. Python does not keep the
object it hands back for them, and a lambda or an inner function connected to
one is kept through that object alone. If the object was last held by something
Python throws away in a ring, the function is emptied with it while Qt still
calls it, and the app ends at the next signal (a full run of the tests, 20 Dec:
a name's column changed width as the list was built). ``kept`` hangs the
function on the window part it is for, so it lives and goes with that::

    tree.header().sectionResized.connect(kept(tree, changed))

Not needed for a method (``self.fit``), nor for a part the app made.
"""

from __future__ import annotations

import inspect
from typing import Any, Callable, Dict

from PyQt6.QtCore import QObject

_GOING: Dict[int, QObject] = {}


class _Kept(QObject):
    def __init__(self, owner: QObject, work: Callable[..., Any]):
        super().__init__(owner)
        self._work = work
        try:                                       # a signal may say more than the function takes
            told = list(inspect.signature(work).parameters.values())
            many = any(p.kind is p.VAR_POSITIONAL for p in told)
            self._takes = None if many else sum(
                p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD) for p in told)
        except (TypeError, ValueError):
            self._takes = None

    def do(self, *said: Any) -> None:
        self._work(*said[:self._takes])


def kept(owner: QObject, work: Callable[..., Any]) -> Callable[..., None]:
    """``work``, to connect: it goes when ``owner`` does."""
    return _Kept(owner, work).do


def let_go(part: QObject) -> None:
    """``part.deleteLater()``, with Python's side of it whole until Qt has
    deleted it. Without this Python may empty the part first, and a timer of
    its own that still rings (a box opened before Qt gets to it) ends the app."""
    n = id(part)
    _GOING[n] = part
    part.destroyed.connect(lambda *_: _GOING.pop(n, None))
    part.deleteLater()
