"""The strip's ruler and lanes (piece N.15, its second session).

Drawn in line with the strip's cards, in the same scrolling row:

* **the ruler** above the cards: the running time at which each scene
  starts (from the scenes' lengths, as the strip's total counts them);
* **the audio lane** under the cards: each scene's narration or voiceover
  as a bar of its length against the scene's (the whole card when the
  scene has no length of its own); click opens the scene's editor, where
  narration and voiceover are edited;
* **the beat lane**: each scene's actions' names as small chips, in
  order; click chooses the scene.

Nothing is stored and nothing is new to the project: the lanes read the
scenes the strip shows.
"""

from __future__ import annotations

from typing import Any, Callable, List, Optional

from PyQt6.QtCore import QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
from PyQt6.QtWidgets import QSizePolicy, QWidget

from src.ui import theme
from src.ui.seen import word_ink

RULER_H, AUDIO_H, BEAT_H = 16, 16, 20


def _c(token: str) -> str:
    return theme.color(token)


def take_seconds(take: Any) -> float:
    """A voiceover take's played length (its trim, else its source)."""
    in_p = float(getattr(take, "in_point", 0) or 0)
    out_p = float(getattr(take, "out_point", 0) or 0)
    if out_p > in_p:
        return out_p - in_p
    return max(0.0, float(getattr(take, "source_duration_seconds", 0) or 0) - in_p)


def sound_seconds(scene: Any) -> float:
    """How long the scene's sound runs: its narration, or the end of its
    latest voiceover take, whichever is longer (0 when unknown)."""
    narr = getattr(scene, "narration", None)
    best = float(getattr(narr, "duration_seconds", 0) or 0) if narr is not None else 0.0
    for t in getattr(scene, "voiceover_segments", None) or []:
        if getattr(t, "muted", False):
            continue
        best = max(best, float(getattr(t, "start_at", 0) or 0) + take_seconds(t))
    return best


def has_sound(scene: Any) -> bool:
    narr = getattr(scene, "narration", None)
    if narr is not None and (getattr(narr, "text", "") or getattr(narr, "audio_path", "")):
        return True
    return bool(getattr(scene, "voiceover_segments", None))


def sound_words(scene: Any) -> str:
    from src.ui.video_studio.scene_strip import clock
    takes = [t for t in getattr(scene, "voiceover_segments", None) or []]
    narr = getattr(scene, "narration", None)
    parts = []
    if narr is not None and (getattr(narr, "text", "") or getattr(narr, "audio_path", "")):
        parts.append("narration")
    if takes:
        parts.append(f"{len(takes)} take{'s' if len(takes) != 1 else ''}")
    secs = sound_seconds(scene)
    return " · ".join(parts) + (f" · {clock(secs)}" if secs else "")


def beats(scene: Any) -> List[str]:
    acts = sorted(getattr(scene, "actions", None) or [], key=lambda a: getattr(a, "order", 0))
    return [(a.name or "").strip() for a in acts if (a.name or "").strip()]


def starts(scenes: List[Any]) -> List[float]:
    from src.ui.video_studio.scene_strip import seconds
    out, t = [], 0.0
    for s in scenes:
        out.append(t)
        t += seconds(s)
    return out


class _Lane(QWidget):
    """A row drawn in line with the cards. ``cards()`` gives the cards'
    (scene, x, width) in the row, which has the same left edge."""
    def __init__(self, height: int, cards: Callable[[], List[tuple]], parent=None):
        super().__init__(parent)
        self.cards = cards
        self.setFixedHeight(height)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def _at(self, x: float) -> Optional[Any]:
        for scene, left, width in self.cards():
            if left <= x <= left + width:
                return scene
        return None

    def _small(self) -> QFont:
        from src.ui import fonts
        f = QFont(fonts.family("metric"))
        f.setPixelSize(max(9, fonts.px("metric") - 1))
        return f


class Ruler(_Lane):
    """The running time at which each scene starts."""
    def __init__(self, cards, parent=None):
        super().__init__(RULER_H, cards, parent)

    def paintEvent(self, event):                              # noqa: N802 (Qt)
        from src.ui.video_studio.scene_strip import clock
        cards = self.cards()
        if not cards:
            return
        p = QPainter(self)
        p.setFont(self._small())
        line = QColor(_c("border"))
        p.setPen(QPen(line, 1))
        y = self.height() - 1
        last = cards[-1]
        p.drawLine(int(cards[0][1]), y, int(last[1] + last[2]), y)
        p.setPen(QColor(_c("ink_soft")))
        for (scene, left, width), at in zip(cards, starts([c[0] for c in cards])):
            p.setPen(QPen(line, 1))
            p.drawLine(int(left), y - 5, int(left), y)
            p.setPen(QColor(_c("ink_soft")))
            p.drawText(QRectF(left + 3, 0, width - 6, y - 1),
                       int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                       clock(at))
        p.end()


class AudioLane(_Lane):
    """Each scene's sound as a bar of its length; click opens the editor."""
    clicked = pyqtSignal(str)

    def __init__(self, cards, parent=None):
        super().__init__(AUDIO_H, cards, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Sound: each scene's narration and voiceover takes, as long as "
                        "they run. Click to edit them in the scene's editor.")

    def paintEvent(self, event):                              # noqa: N802 (Qt)
        from src.ui.video_studio.scene_strip import seconds
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        f = self._small()
        p.setFont(f)
        fm = QFontMetrics(f)
        h = self.height()
        for scene, left, width in self.cards():
            box = QRectF(left, 2, width, h - 4)
            if not has_sound(scene):
                p.setPen(QPen(QColor(_c("border")), 1, Qt.PenStyle.DotLine))
                p.drawLine(int(box.left()), int(box.center().y()),
                           int(box.right()), int(box.center().y()))
                continue
            secs, length = sound_seconds(scene), seconds(scene)
            share = min(1.0, secs / length) if (secs and length) else 1.0
            bar = QRectF(box.left(), box.top(), max(6.0, box.width() * share), box.height())
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(_c("primary-tint")))
            p.drawRoundedRect(bar, 3, 3)
            p.setPen(QColor(word_ink("primary-text")))
            words = fm.elidedText(sound_words(scene), Qt.TextElideMode.ElideRight,
                                  int(box.width()) - 6)
            p.drawText(box.adjusted(4, 0, -2, 0),
                       int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), words)
        p.end()

    def mousePressEvent(self, e):                             # noqa: N802 (Qt)
        scene = self._at(e.position().x())
        if scene is not None and e.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(scene.id)


class BeatLane(_Lane):
    """Each scene's actions' names as small chips; click chooses it."""
    clicked = pyqtSignal(str)

    def __init__(self, cards, parent=None):
        super().__init__(BEAT_H, cards, parent)
        self.setToolTip("Beats: each scene's actions, in order (edit them in the "
                        "scene's editor).")

    def paintEvent(self, event):                              # noqa: N802 (Qt)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        f = self._small()
        p.setFont(f)
        fm = QFontMetrics(f)
        h = self.height()
        for scene, left, width in self.cards():
            names = beats(scene)
            x, right = left, left + width
            for i, name in enumerate(names):
                rest = len(names) - i
                more = f"+{rest}"
                w = fm.horizontalAdvance(name) + 10
                room = right - x
                if w > room - (fm.horizontalAdvance(more) + 12 if rest > 1 else 0):
                    if i == 0:                       # one chip, cut to fit
                        name = fm.elidedText(name, Qt.TextElideMode.ElideRight,
                                             int(room) - 10)
                        w = room
                    else:
                        p.setPen(QColor(_c("ink_soft")))
                        p.drawText(QRectF(x, 0, room, h),
                                   int(Qt.AlignmentFlag.AlignLeft
                                       | Qt.AlignmentFlag.AlignVCenter), more)
                        break
                chip = QRectF(x, 2, w, h - 4)
                p.setPen(QPen(QColor(_c("border")), 1))
                p.setBrush(QColor(_c("field")))
                p.drawRoundedRect(chip, 4, 4)
                p.setPen(QColor(_c("text-body")))
                p.drawText(chip, int(Qt.AlignmentFlag.AlignCenter), name)
                x += w + 4
                if x >= right:
                    break
        p.end()

    def mousePressEvent(self, e):                             # noqa: N802 (Qt)
        scene = self._at(e.position().x())
        if scene is not None and e.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(scene.id)
