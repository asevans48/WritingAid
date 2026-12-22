"""The Video Studio's strip: the scenes as short cards (piece N.15).

Across the foot of the Studio view, in story order (the board's hops,
else the order scenes were made: ``VideoStudio._topological_or_creation_
order``), each scene a short card, the writer's "soundbyte" cards: its
name, its mode, a picture of its favourite still (or a film mark for a
clip), its length and its status. Click chooses it; double-click opens
the scene editor; right-click is the board card's own menu; a card can be
dragged to another place, which puts the scenes in that order (the hops
rewired into one line, asking first when they branch). A dashed "+" card
at the end adds a scene. Above the cards, the running time; under them,
the sound and the beats (``scene_lanes``, N.15's second session).
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from PyQt6.QtCore import QMimeData, QPoint, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QDrag, QFont, QFontMetrics, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (
    QHBoxLayout, QLabel, QScrollArea, QSizePolicy, QVBoxLayout, QWidget,
)

from src.ui import theme

MIME = "application/x-writingaid-scene"
CARD_W, CARD_H = 168, 118
IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp")


def _c(token: str) -> str:
    return theme.color(token)


def ordered(studio: Any, chapter_id: str = "") -> List[Any]:
    """The scenes in story order, only the chapter's when one is chosen."""
    if studio is None:
        return []
    try:
        ids = studio._topological_or_creation_order()
    except Exception:
        ids = [s.id for s in studio.scenes]
    out = []
    for sid in ids:
        s = studio.get_scene(sid)
        if s is not None and (not chapter_id or (getattr(s, "chapter_id", "") or "") == chapter_id):
            out.append(s)
    return out


def seconds(scene: Any) -> float:
    for c in getattr(scene, "clips", None) or []:
        if c.id == getattr(scene, "favorite_clip_id", None) and c.duration_seconds:
            return float(c.duration_seconds)
    if getattr(scene, "target_duration_seconds", None):
        return float(scene.target_duration_seconds)
    narr = getattr(scene, "narration", None)
    if narr is not None and getattr(narr, "duration_seconds", 0):
        return float(narr.duration_seconds)
    return float(getattr(scene, "image_display_seconds", 0) or 0)


def clock(total: float) -> str:
    total = int(round(total))
    return f"{total // 60}:{total % 60:02d}"


def favourite(scene: Any) -> Optional[Any]:
    clips = getattr(scene, "clips", None) or []
    fav = getattr(scene, "favorite_clip_id", None)
    for c in clips:
        if c.id == fav:
            return c
    return clips[-1] if clips else None


def still_path(scene: Any) -> str:
    """A picture for the card: the favourite clip if it is an image, else
    the newest image of the scene's actions ("" when there is none)."""
    c = favourite(scene)
    if c is not None and (c.file_path or "").lower().endswith(IMAGE_SUFFIXES):
        return c.file_path
    for a in getattr(scene, "actions", None) or []:
        for im in reversed(getattr(a, "images", None) or []):
            if im.file_path and not im.is_placeholder:
                return im.file_path
    return ""


_THUMBS: Dict[str, QPixmap] = {}


def thumb(path: str, w: int, h: int) -> Optional[QPixmap]:
    """A small picture, cached; None for a missing or unreadable file (the
    stored path is left alone)."""
    if not path:
        return None
    key = f"{path}|{w}x{h}"
    if key in _THUMBS:
        return _THUMBS[key]
    from pathlib import Path
    if not Path(path).exists():
        return None
    from PyQt6.QtGui import QImageReader
    reader = QImageReader(path)
    size = reader.size()
    if size.isValid():
        size.scale(w, h, Qt.AspectRatioMode.KeepAspectRatioByExpanding)
        reader.setScaledSize(size)
    img = reader.read()
    if img.isNull():
        return None
    pm = QPixmap.fromImage(img)
    _THUMBS[key] = pm
    return pm


def _end_tip(widget: Any, fn: Any, scene: Any) -> None:
    """End the card's tooltip with ``fn(scene)`` (B.7's "Copied from The
    Storm"); unchanged when it says nothing."""
    if fn is None:
        return
    try:
        line = fn(scene) or ""
    except Exception:                                         # noqa: BLE001
        line = ""
    if line:
        widget.setToolTip(f"{widget.toolTip()}\n\n{line}".strip())


class SceneChip(QWidget):
    clicked = pyqtSignal(str)
    doubleClicked = pyqtSignal(str)
    menuRequested = pyqtSignal(str, QPoint)

    def __init__(self, scene: Any, parent=None):
        super().__init__(parent)
        self.scene_id = scene.id
        self.scene = scene
        self.chosen = False
        self.setFixedSize(CARD_W, CARD_H)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setToolTip(f"{scene.name or '(unnamed)'}\n{scene.description or ''}".strip()
                        + "\n\nClick to choose · double-click to edit · drag to reorder · "
                          "right-click for everything else")
        self._press: Optional[QPoint] = None

    def paintEvent(self, event):                              # noqa: N802 (Qt)
        from src.ui import fonts
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.setPen(self.edge_pen())
        p.setBrush(QColor(_c("card")))
        p.drawRoundedRect(r, 8, 8)
        pic = QRectF(8, 8, CARD_W - 16, 52)
        from src.ui import quiet_pictures                   # SP.12: read in a moment; the mark till then
        still, w, h = still_path(self.scene), int(pic.width()), int(pic.height())
        pm = quiet_pictures.get(_THUMBS, f"{still}|{w}x{h}", still, lambda: thumb(still, w, h), self)
        p.save()
        from PyQt6.QtGui import QPainterPath
        clip = QPainterPath()
        clip.addRoundedRect(pic, 5, 5)
        p.setClipPath(clip)
        if pm is not None:
            x = (pm.width() - pic.width()) / 2
            y = (pm.height() - pic.height()) / 2
            p.drawPixmap(pic.toRect(), pm, QRectF(x, y, pic.width(), pic.height()).toRect())
        else:
            p.fillRect(pic, QColor(_c("field")))
            p.setPen(QColor(_c("text-faint")))
            mark = "🎬" if favourite(self.scene) is not None else "—"
            p.drawText(pic, int(Qt.AlignmentFlag.AlignCenter), mark)
        p.restore()
        name_font = QFont(self.font())
        name_font.setWeight(QFont.Weight.DemiBold)
        p.setFont(name_font)
        p.setPen(QColor(_c("text")))
        fm = QFontMetrics(name_font)
        name = fm.elidedText(self.scene.name or "(unnamed)", Qt.TextElideMode.ElideRight,
                             CARD_W - 16)
        p.drawText(QRectF(8, 64, CARD_W - 16, 18),
                   int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), name)
        mono = QFont(fonts.family("metric"))
        mono.setPixelSize(fonts.px("metric"))
        p.setFont(mono)
        mode = "slides" if (getattr(self.scene, "mode", "") or "") in ("slideshow", "slides") \
            else "video"
        p.setPen(QColor(_c("text-soft")))
        n_clips = len(getattr(self.scene, "clips", None) or [])
        status = f"{mode} · {n_clips} clip{'s' if n_clips != 1 else ''}"
        p.drawText(QRectF(8, 84, CARD_W - 60, 14),
                   int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), status)
        secs = seconds(self.scene)
        p.drawText(QRectF(CARD_W - 60, 84, 52, 14),
                   int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
                   clock(secs) if secs else "")
        fav = favourite(self.scene)
        if fav is not None and fav.file_path:
            from pathlib import Path
            if not Path(fav.file_path).exists() and not fav.is_placeholder:
                p.setPen(QColor(_c("warn-words")))
                p.drawText(QRectF(8, 98, CARD_W - 16, 14),
                           int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                           "file missing")
        p.end()

    def edge_pen(self) -> QPen:
        """The card's edge (a linked card's is dashed, B.8)."""
        edge = _c("primary") if self.chosen else _c("border")
        return QPen(QColor(edge), 2 if self.chosen else 1)

    def mousePressEvent(self, e):                             # noqa: N802 (Qt)
        if e.button() == Qt.MouseButton.LeftButton:
            self._press = e.position().toPoint()
            self.clicked.emit(self.scene_id)
        elif e.button() == Qt.MouseButton.RightButton:
            self.clicked.emit(self.scene_id)
            self.menuRequested.emit(self.scene_id, e.globalPosition().toPoint())

    def mouseMoveEvent(self, e):                              # noqa: N802 (Qt)
        if self._press is None or not (e.buttons() & Qt.MouseButton.LeftButton):
            return
        if (e.position().toPoint() - self._press).manhattanLength() < 12:
            return
        drag = QDrag(self)
        data = QMimeData()
        data.setData(MIME, self.scene_id.encode("utf-8"))
        drag.setMimeData(data)
        drag.setPixmap(self.grab().scaledToWidth(CARD_W // 2))
        self._press = None
        drag.exec(Qt.DropAction.MoveAction)

    def mouseDoubleClickEvent(self, e):                       # noqa: N802 (Qt)
        self.doubleClicked.emit(self.scene_id)

    def keyPressEvent(self, e):                               # noqa: N802 (Qt)
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.doubleClicked.emit(self.scene_id)
        else:
            super().keyPressEvent(e)


class AddChip(QWidget):
    clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(84, CARD_H)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Add a scene (as ➕ Add)")

    def paintEvent(self, event):                              # noqa: N802 (Qt)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(_c("border-strong")), 1, Qt.PenStyle.DashLine))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 8, 8)
        p.setPen(QColor(_c("text-soft")))
        f = QFont(self.font())
        f.setPixelSize(22)
        p.setFont(f)
        p.drawText(self.rect(), int(Qt.AlignmentFlag.AlignCenter), "+")
        p.end()

    def mousePressEvent(self, e):                             # noqa: N802 (Qt)
        if e.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()


class _Row(QWidget):
    """The row of cards; takes a dropped card and reports where."""
    dropped = pyqtSignal(str, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.lay = QHBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.lay.setSpacing(10)

    def dragEnterEvent(self, e):                              # noqa: N802 (Qt)
        if e.mimeData().hasFormat(MIME):
            e.acceptProposedAction()

    def dragMoveEvent(self, e):                               # noqa: N802 (Qt)
        if e.mimeData().hasFormat(MIME):
            e.acceptProposedAction()

    def dropEvent(self, e):                                   # noqa: N802 (Qt)
        sid = bytes(e.mimeData().data(MIME)).decode("utf-8")
        x = e.position().x()
        index = 0
        for i in range(self.lay.count()):
            w = self.lay.itemAt(i).widget()
            if isinstance(w, SceneChip) and w.geometry().center().x() < x:
                index += 1
        self.dropped.emit(sid, index)
        e.acceptProposedAction()


class SceneStrip(QWidget):
    """The strip. ``choose(scene_id)``, ``refresh(studio, chapter_id)``;
    signals for what the cards ask."""
    chosen = pyqtSignal(str)
    editRequested = pyqtSignal(str)
    menuRequested = pyqtSignal(str, QPoint)
    addRequested = pyqtSignal()
    reorderRequested = pyqtSignal(list)       # scene ids in the new order

    def __init__(self, parent=None):
        super().__init__(parent)
        self.chosen_id = ""
        self.scenes: List[Any] = []
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(4)
        head = QHBoxLayout()
        self.title = QLabel("Scenes")
        self.title.setProperty("subheading", True)
        head.addWidget(self.title)
        head.addStretch(1)
        self.total = QLabel("")
        from src.ui import fonts
        fonts.give(self.total, "metric", f"color: {_c('text-soft')};")
        head.addWidget(self.total)
        outer.addLayout(head)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        from src.ui.video_studio import scene_lanes as sl
        self.row = _Row()
        self.row.dropped.connect(self._dropped)
        self.ruler = sl.Ruler(self._cards)
        self.audio = sl.AudioLane(self._cards)
        self.audio.clicked.connect(self.editRequested.emit)
        self.beats = sl.BeatLane(self._cards)
        self.beats.clicked.connect(self.choose)
        body = QWidget()
        col = QVBoxLayout(body)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(3)
        col.addWidget(self.ruler)
        col.addWidget(self.row)
        col.addWidget(self.audio)
        col.addWidget(self.beats)
        col.addStretch(1)
        self.row.setFixedHeight(CARD_H)
        # The cards' height at the least, as before the lanes (1024 × 600 fits);
        # the ruler and lanes too where there is room, else they scroll.
        self.scroll.setMinimumHeight(CARD_H + 18)
        self.scroll.setMaximumHeight(CARD_H + 18 + sl.RULER_H + sl.AUDIO_H + sl.BEAT_H + 9)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.setWidget(body)
        outer.addWidget(self.scroll)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)

    def refresh(self, studio: Any, chapter_id: str = "") -> None:
        self.linked = {}                                         # B.8: id → (owner, card)
        lay = self.row.lay
        while lay.count():
            w = lay.takeAt(0).widget()
            if w is not None:
                w.hide()
                w.deleteLater()
        self.scenes = ordered(studio, chapter_id)
        total = 0.0
        for s in self.scenes:
            chip = SceneChip(s)
            _end_tip(chip, getattr(self, "card_tip", None), s)   # B.7: "Copied from …"
            chip.chosen = s.id == self.chosen_id
            chip.clicked.connect(self.choose)
            chip.doubleClicked.connect(self.editRequested.emit)
            chip.menuRequested.connect(self.menuRequested.emit)
            lay.addWidget(chip)
            total += seconds(s)
        add = AddChip()
        add.clicked.connect(self.addRequested.emit)
        lay.addWidget(add)
        groups = getattr(self, "linked_groups", None)            # B.8: "From The Storm"
        if groups is not None:
            groups(self, lay)
        lay.addStretch(1)
        n = len(self.scenes)
        self.total.setText(f"{n} scene{'s' if n != 1 else ''} · {clock(total)}")
        if self.chosen_id and not any(s.id == self.chosen_id for s in self.scenes) \
                and self.chosen_id not in (getattr(self, "linked", None) or {}):
            self.chosen_id = ""
        self._lanes()

    def _cards(self) -> list:
        """Each card's scene and place in the row: (scene, x, width)."""
        out = []
        for i in range(self.row.lay.count()):
            w = self.row.lay.itemAt(i).widget()
            if isinstance(w, SceneChip) and not w.isHidden() and not getattr(w, "linked", False):
                out.append((w.scene, float(w.x()), float(w.width())))
        return out

    def _lanes(self) -> None:
        for lane in (self.ruler, self.audio, self.beats):
            lane.update()

    def choose(self, scene_id: str) -> None:
        self.chosen_id = scene_id
        for i in range(self.row.lay.count()):
            w = self.row.lay.itemAt(i).widget()
            if isinstance(w, SceneChip):
                w.chosen = w.scene_id == scene_id
                w.update()
                if w.chosen:
                    self.scroll.ensureWidgetVisible(w)
        self.chosen.emit(scene_id)

    def _dropped(self, scene_id: str, index: int) -> None:
        ids = [s.id for s in self.scenes]
        if scene_id not in ids:
            return
        old = ids.index(scene_id)
        ids.pop(old)
        if index > old:
            index -= 1
        ids.insert(max(0, min(index, len(ids))), scene_id)
        if ids != [s.id for s in self.scenes]:
            self.reorderRequested.emit(ids)


def branches(studio: Any, ids: List[str]) -> bool:
    """The board's hops among these scenes are not one line (a scene with
    two ways out or two ways in)."""
    outs: Dict[str, int] = {}
    ins: Dict[str, int] = {}
    keep = set(ids)
    for h in getattr(studio, "hops", None) or []:
        if h.from_scene_id in keep and h.to_scene_id in keep:
            outs[h.from_scene_id] = outs.get(h.from_scene_id, 0) + 1
            ins[h.to_scene_id] = ins.get(h.to_scene_id, 0) + 1
    return any(v > 1 for v in outs.values()) or any(v > 1 for v in ins.values())


def put_in_order(studio: Any, ids: List[str]) -> None:
    """Make the board read in this order: the hops among these scenes
    become one line, and their cards are laid in that order on the grid
    (other scenes and their hops are left as they are)."""
    keep = set(ids)
    studio.hops = [h for h in studio.hops
                   if not (h.from_scene_id in keep and h.to_scene_id in keep)]
    for a, b in zip(ids, ids[1:]):
        studio.add_hop(a, b)
    cols = max(1, studio.grid_cols)
    cells = sorted(((s.grid_row, s.grid_col) for s in studio.scenes if s.id in keep))
    for sid, (row, col) in zip(ids, cells):
        s = studio.get_scene(sid)
        if s is not None:
            s.grid_row, s.grid_col = row, col
