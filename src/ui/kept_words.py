"""Wrapped words, their height worked out once (piece SP.7; the Feedback
tab's cards from SP.9, when it moved here from ``src/ui/plot``).

Each time Plot is shown it is given two widths, one after the other (the
chapters list takes its place beside it). For each, Qt asks every wrapped
label how tall it is, many times over, the ones on the inner tabs out of
sight too. With 80 cards that was most of the wait that was left once no
card was built. ``KeptWords`` is a ``QLabel`` that remembers its answer for
each width, and looks and behaves as a ``QLabel`` in every other way.

**When it forgets.** Whatever is not known to leave the height alone clears
it: every event but the few in ``_HARMLESS`` (so a new font, a style sheet,
the theme, the margins, another screen), and every call in ``_CHANGES``.
"""

from __future__ import annotations

from typing import Any, Dict

from PyQt6.QtCore import QEvent
from PyQt6.QtWidgets import QLabel

KEEP = 8            # widths remembered: the few a window goes between
_E = QEvent.Type
_HARMLESS = (_E.Move, _E.Resize, _E.Show, _E.ShowToParent, _E.UpdateLater, _E.Hide,
             _E.HideToParent, _E.Paint, _E.UpdateRequest,
             _E.PolishRequest)          # only asks for the look: a Polish that changes it is told too
_CHANGES = ("setText", "setNum", "clear", "setPixmap", "setTextFormat", "setWordWrap", "setMargin",
            "setIndent", "setMinimumSize", "setMinimumHeight", "setMinimumWidth", "setFixedSize",
            "setFixedHeight", "setFixedWidth", "setFrameStyle", "setLineWidth")


class KeptWords(QLabel):
    """A wrapped label that works its height out once for each width."""

    def __init__(self, text: str = "", parent: Any = None):
        self._heights: Dict[int, int] = {}
        super().__init__(text, parent)
        self.setWordWrap(True)

    def event(self, event: QEvent) -> bool:
        if event.type() not in _HARMLESS:
            self._heights.clear()
        return super().event(event)

    def heightForWidth(self, width: int) -> int:           # noqa: N802 (Qt)
        height = self._heights.get(width)
        if height is None:
            height = super().heightForWidth(width)
            if len(self._heights) >= KEEP:
                self._heights.clear()
            self._heights[width] = height
        return height


def _forgetting(name: str) -> Any:
    real = getattr(QLabel, name)

    def call(self: KeptWords, *args: Any) -> Any:
        self._heights.clear()
        return real(self, *args)
    call.__name__ = name
    return call


for _name in _CHANGES:
    setattr(KeptWords, _name, _forgetting(_name))
