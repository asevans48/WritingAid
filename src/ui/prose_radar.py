"""Prose Profile's "This chapter" as a radar and meters (piece N.14).

Both are drawn from the chapter snapshot's rows (``prose_snapshot.Row``:
a label, its value and target as words, and "on target / above /
below"), with no model. A row's figures are read from its words
("12.4 words", "10–18 words", "60 or more"); a row with no target is not
drawn.

* ``read(row)`` → ``Measure(label, value, low, high, verdict, words)``
  or None.
* ``Radar``: one spoke per measure; the target band as a ring at 60% of
  the radius; the chapter's shape over it (its point at 60% when exactly
  on the band's middle, nearer the edge when above, the centre when
  below). Not a score: its tooltip says what it shows.
* ``Meters``: one line per measure: the name, a thin bar in the verdict's
  colour, and "figure · target …" in the figures face.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any, List, Optional

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import QSizePolicy, QWidget

from src.ui import theme

_NUM = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


@dataclass
class Measure:
    label: str
    value: float
    low: Optional[float]
    high: Optional[float]
    verdict: str
    words: str            # "12.4 words · target 10–18 words"

    def reach(self) -> float:
        """Where the figure sits, 0 to 1: the band's middle is 0.6."""
        v, lo, hi = self.value, self.low, self.high
        if lo is not None and hi is not None and hi > lo:
            mid, half = (lo + hi) / 2, (hi - lo) / 2
            r = 0.6 + 0.22 * (v - mid) / half
        elif lo is not None and lo > 0:              # "x or more"
            r = 0.6 * v / lo
        elif hi is not None and hi > 0:              # "x or less"
            r = 0.6 * v / hi
        else:
            return 0.6
        return max(0.08, min(1.0, r))


def _nums(text: str) -> List[float]:
    out = []
    for m in _NUM.findall(text or ""):
        try:
            out.append(float(m.replace(",", "")))
        except ValueError:
            pass
    return out


def read(row: Any) -> Optional[Measure]:
    target = (getattr(row, "target", "") or "").strip()
    if not target:
        return None
    vals, tnums = _nums(getattr(row, "value", "")), _nums(target)
    if not vals or not tnums:
        return None
    low = high = None
    t = target.lower()
    if len(tnums) >= 2:
        low, high = tnums[0], tnums[1]
    elif "more" in t or "at least" in t or "over" in t:
        low = tnums[0]
    elif "less" in t or "under" in t or "at most" in t:
        high = tnums[0]
    else:
        low = high = tnums[0]
        low, high = tnums[0] * 0.9, tnums[0] * 1.1
    words = f"{row.value} · target {target}"
    return Measure(row.label, vals[0], low, high, getattr(row, "verdict", "") or "", words)


def measures(snapshot: Any) -> List[Measure]:
    rows = getattr(snapshot, "rows", None) or []
    return [m for m in (read(r) for r in rows) if m is not None]


def verdict_colour(verdict: str) -> str:
    return theme.color({"on target": "score-ready", "above": "score-needs-work",
                        "below": "score-needs-work"}.get(verdict, "text-faint"))


class Radar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.items: List[Measure] = []
        self.setMinimumSize(220, 200)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setToolTip("Each spoke is one measure of the chapter. The ring is the target for "
                        "your genre; the chapter's shape is inside it where a figure is below "
                        "the target, outside it where it is above. A picture of the figures "
                        "below, not a score.")

    def set_measures(self, items: List[Measure]) -> None:
        self.items = list(items)
        self.setVisible(len(self.items) >= 3)          # a shape needs three spokes
        self.update()

    def sizeHint(self) -> QSize:                              # noqa: N802 (Qt)
        return QSize(280, 240)

    def paintEvent(self, event):                              # noqa: N802 (Qt)
        n = len(self.items)
        if n < 3:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        small = QFont(self.font())
        small.setPixelSize(10)
        p.setFont(small)
        fm = QFontMetrics(small)
        cx, cy = w / 2, h / 2 + 4
        radius = max(30.0, min(w / 2 - 70, h / 2 - fm.height() - 8))

        def at(i: int, r: float) -> QPointF:
            a = -math.pi / 2 + 2 * math.pi * i / n
            return QPointF(cx + math.cos(a) * radius * r, cy + math.sin(a) * radius * r)

        grid = QColor(theme.color("border"))
        p.setPen(QPen(grid, 1))
        for ring in (0.3, 1.0):
            p.drawPolygon(QPolygonF([at(i, ring) for i in range(n)]))
        for i in range(n):
            p.drawLine(QPointF(cx, cy), at(i, 1.0))
        band = QColor(theme.color("score-ready"))
        p.setPen(QPen(band, 1, Qt.PenStyle.DashLine))
        p.drawPolygon(QPolygonF([at(i, 0.6) for i in range(n)]))
        shape = QColor(theme.color("primary"))
        fill = QColor(shape)
        fill.setAlpha(60)
        p.setPen(QPen(shape, 2))
        p.setBrush(fill)
        p.drawPolygon(QPolygonF([at(i, m.reach()) for i, m in enumerate(self.items)]))
        p.setBrush(Qt.BrushStyle.NoBrush)
        for i, m in enumerate(self.items):
            pt = at(i, m.reach())
            p.setPen(QPen(QColor(theme.color("canvas")), 1))
            p.setBrush(QColor(verdict_colour(m.verdict)))
            p.drawEllipse(pt, 3.5, 3.5)
            lab = at(i, 1.0)
            text = fm.elidedText(m.label, Qt.TextElideMode.ElideRight, 110)
            tw = fm.horizontalAdvance(text)
            x = lab.x() - tw / 2 + (math.copysign(tw / 2 + 6, lab.x() - cx)
                                     if abs(lab.x() - cx) > 4 else 0)
            y = lab.y() + (-6 if lab.y() < cy - 4 else (fm.ascent() + 6 if lab.y() > cy + 4
                                                         else fm.ascent() / 2))
            x = max(2.0, min(w - tw - 2.0, x))
            p.setPen(QColor(theme.color("text-soft")))
            p.drawText(QPointF(x, y), text)
        p.end()


class Meters(QWidget):
    ROW = 34

    def __init__(self, parent=None):
        super().__init__(parent)
        self.items: List[Measure] = []
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_measures(self, items: List[Measure]) -> None:
        self.items = list(items)
        self.setFixedHeight(max(0, self.ROW * len(self.items)))
        self.update()

    def sizeHint(self) -> QSize:                              # noqa: N802 (Qt)
        return QSize(300, self.ROW * max(1, len(self.items)))

    def paintEvent(self, event):                              # noqa: N802 (Qt)
        if not self.items:
            return
        from src.ui import fonts
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        name_font = QFont(self.font())
        name_font.setWeight(QFont.Weight.DemiBold)
        mono = QFont(fonts.family("metric"))
        mono.setPixelSize(fonts.px("metric"))
        w = self.width()
        for i, m in enumerate(self.items):
            top = i * self.ROW
            colour = QColor(verdict_colour(m.verdict))
            p.setFont(name_font)
            p.setPen(QColor(theme.color("text")))
            p.drawText(QRectF(0, top, w * 0.45, 16), int(Qt.AlignmentFlag.AlignLeft
                                                         | Qt.AlignmentFlag.AlignVCenter), m.label)
            p.setFont(mono)
            p.setPen(colour)
            words = QFontMetrics(mono).elidedText(m.words, Qt.TextElideMode.ElideLeft,
                                                  int(w * 0.55))
            p.drawText(QRectF(w * 0.45, top, w * 0.55, 16),
                       int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter), words)
            bar = QRectF(0, top + 20, w, 5)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(theme.color("border")))
            p.drawRoundedRect(bar, 2.5, 2.5)
            p.setBrush(colour)
            p.drawRoundedRect(QRectF(0, top + 20, w * m.reach(), 5), 2.5, 2.5)
            mark = QColor(theme.color("text-soft"))
            p.setBrush(mark)
            p.drawRect(QRectF(w * 0.6 - 1, top + 18, 2, 9))      # the target's middle
        p.end()
