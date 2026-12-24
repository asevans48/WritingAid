"""Write's size box, with room on its right (S.26b).

The writer, 23 December: "the font size picker needs better spacing on the
right". The box's up and down arrows were drawn flush against its right edge.
Here they sit a few pixels inside it, with a little room between the number
and the arrows, and the box is as wide as its widest number ("72") needs, so
no number is ever cut off (U.3a). Only this box: the app's other number boxes
keep their look.
"""

from __future__ import annotations

from PyQt6.QtCore import QSize
from PyQt6.QtWidgets import QSizePolicy, QSpinBox

from src.ui.styles import _UI

LEFT = 6        # px before the number
ROOM = 4        # px between the number and the arrows
BUTTON = 16     # px, the width of each arrow's button
INSET = 3       # px between the arrows and the box's right edge
EDGE = 2        # px, the box's border at its widest (the focus ring)
SLACK = 4       # px the line edit keeps for its cursor and frame
HALF = 15       # px, each arrow's button high
# The number's area ends this far left of the arrows' buttons (Qt takes the
# buttons' width off the area itself); with the 1 px border it leaves ROOM.
PAD_RIGHT = INSET + ROOM - 1


def sheet() -> str:
    """The box's own sheet: the arrows inset from the right edge, drawn from
    the same folder as the choosers' arrow, so both themes show them."""
    return (
        f"QSpinBox {{ padding: 4px {PAD_RIGHT}px 4px {LEFT}px; }}\n"
        "QSpinBox::up-button, QSpinBox::down-button {"
        f" subcontrol-origin: border; width: {BUTTON}px; height: {HALF}px;"
        f" right: {INSET}px; border: none; border-radius: 3px; background: transparent; }}\n"
        "QSpinBox::up-button { subcontrol-position: top right; top: 4px; }\n"
        "QSpinBox::down-button { subcontrol-position: bottom right; bottom: 4px; }\n"
        "QSpinBox::up-button:hover, QSpinBox::down-button:hover {"
        " background: rgba(148, 163, 184, 0.25); }\n"
        f"QSpinBox::up-arrow {{ image: url({_UI}/arrow-up.svg); width: 10px; height: 10px; }}\n"
        f"QSpinBox::down-arrow {{ image: url({_UI}/arrow-down.svg); width: 10px; height: 10px; }}\n"
    )


class SizeBox(QSpinBox):
    """A number box as wide as its widest number, with its arrows inset."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(sheet())
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def _widest(self) -> int:
        self.ensurePolished()
        fm = self.fontMetrics()
        low, high = self.minimum(), self.maximum()
        values = range(low, high + 1) if high - low <= 200 else (low, high)
        texts = (self.textFromValue(v) for v in values)
        return max(fm.horizontalAdvance(self.prefix() + t + self.suffix()) for t in texts)

    def wide(self) -> int:
        """The width that shows the widest number whole, arrows inset."""
        return 2 * EDGE + LEFT + self._widest() + SLACK + PAD_RIGHT + BUTTON

    def sizeHint(self) -> QSize:                   # noqa: N802
        return QSize(self.wide(), super().sizeHint().height())

    def minimumSizeHint(self) -> QSize:            # noqa: N802
        return QSize(self.wide(), super().minimumSizeHint().height())
