"""Visuals' gallery in the Asset Library's layout (question 3 (f), answered
30 Nov: in Visuals, no new screen).

The gallery's list becomes a grid of picture cards (the picture, its name
and its kind), the chosen one edged in violet, at the left; the chosen
picture large at the right, with what the app knows about it (its kind,
when it was made, the character it was made for) above its prompt, and
Save Image As… at the foot. Rename and Delete stay under the grid and the
right-click menu is unchanged. Nothing is stored and no button is added.

Nocturne only, as the rest of N.10's Visuals (``studio_look.on``); Light
keeps its list. One call line in ``studio_look.visuals_page``.
"""

from __future__ import annotations

from typing import Any, Optional

from PyQt6.QtCore import QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QBoxLayout, QLabel, QListView, QStyle, QStyledItemDelegate

from src.ui import theme

CARD_W, CARD_H, PIC_H = 128, 150, 96

KINDS = {"cover_art": "Cover", "cover": "Cover", "character_portrait": "Portrait",
         "character": "Portrait", "scene_illustration": "Scene", "scene": "Scene",
         "location": "Place", "map": "Map", "imported": "From a file"}   # PC.10: a picture brought in


def _c(token: str) -> str:
    return theme.color(token)


def kind_word(image: Any) -> str:
    raw = (getattr(image, "image_type", "") or "").strip()
    return KINDS.get(raw, raw.replace("_", " ").capitalize() or "Picture")


def image_of(widget: Any, image_id: str) -> Optional[Any]:
    return next((im for im in getattr(widget, "images", None) or [] if im.id == image_id), None)


def facts(widget: Any, image: Any) -> str:
    """What the app knows about a picture, in one line (never its file's
    place on disk)."""
    bits = [kind_word(image)]
    made = getattr(image, "created_at", None)
    if made is not None:
        try:
            bits.append("made " + made.strftime("%-d %b %Y"))
        except Exception:
            pass
    aid = getattr(image, "associated_id", None)
    if aid:
        who = next((c for c in getattr(widget, "characters", None) or []
                    if getattr(c, "id", None) == aid), None)
        if who is not None and getattr(who, "name", ""):
            bits.append(f"for {who.name}")
    from src.ui import picture_variations; bits += picture_variations.facts_more(widget, image)   # PC.11
    return " · ".join(bits)


class GalleryCard(QStyledItemDelegate):
    """A picture card: the picture, the name, the kind chip."""
    def __init__(self, widget: Any, parent=None):
        super().__init__(parent)
        self.widget = widget

    def sizeHint(self, option, index):                       # noqa: N802 (Qt)
        return QSize(CARD_W, CARD_H)

    def paint(self, painter, option, index):                  # noqa: N802 (Qt)
        from src.ui.video_studio.scene_strip import _THUMBS, thumb
        from src.ui import picture_variations as pv          # PC.11: headings, variations smaller
        if pv.paint_heading(painter, option, index):
            return
        image = image_of(self.widget, index.data(Qt.ItemDataRole.UserRole))
        p = painter
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(option.rect).adjusted(3, 3, -3, -3)
        chosen = bool(option.state & QStyle.StateFlag.State_Selected)
        p.setPen(QPen(QColor(_c("primary") if chosen else _c("border")), 2 if chosen else 1))
        p.setBrush(QColor(_c("card")))
        p.drawRoundedRect(r, 8, 8)
        pic = pv.pic_rect(index, r, PIC_H)
        from src.ui import quiet_pictures                   # SP.12: read in a moment
        file, w, h = pv.file_of(self.widget, image), int(pic.width()), int(pic.height())
        key = f"{file}|{w}x{h}"
        pm = quiet_pictures.get(_THUMBS, key, file, lambda: thumb(file, w, h), self)
        p.save()
        path = QPainterPath()
        path.addRoundedRect(pic, 5, 5)
        p.setClipPath(path)
        if pm is not None:
            x = (pm.width() - pic.width()) / 2
            y = (pm.height() - pic.height()) / 2
            p.drawPixmap(pic.toRect(), pm, QRectF(x, y, pic.width(), pic.height()).toRect())
        else:
            p.fillRect(pic, QColor(_c("field")))
            p.setPen(QColor(_c("text-faint")))
            p.drawText(pic, int(Qt.AlignmentFlag.AlignCenter),
                       "" if quiet_pictures.coming(key) else "no picture")
        p.restore()
        name_font = QFont(option.font)
        name_font.setWeight(QFont.Weight.DemiBold)
        p.setFont(name_font)
        fm = QFontMetrics(name_font)
        name = fm.elidedText(index.data(Qt.ItemDataRole.DisplayRole) or "",
                             Qt.TextElideMode.ElideRight, int(r.width()) - 12)
        p.setPen(QColor(_c("text")))
        p.drawText(QRectF(r.left() + 6, pic.bottom() + 4, r.width() - 12, 18),
                   int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), name)
        if image is not None:
            from src.ui import fonts
            small = QFont(fonts.family("metric"))
            small.setPixelSize(max(9, fonts.px("metric") - 1))
            p.setFont(small)
            word = QFontMetrics(small).elidedText(pv.chip_word(index, kind_word(image)),
                                                  Qt.TextElideMode.ElideRight, int(r.width()) - 22)
            w = QFontMetrics(small).horizontalAdvance(word) + 10
            chip = QRectF(r.left() + 6, pic.bottom() + 24, w, 16)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(_c("primary-tint")))
            p.drawRoundedRect(chip, 4, 4)
            p.setPen(QColor(_c("primary-text")))
            p.drawText(chip, int(Qt.AlignmentFlag.AlignCenter), word)
        p.restore()


def install(widget: Any, gallery_layout: Any, preview: Any) -> None:
    """The grid at the left, the chosen picture at the right."""
    try:
        lst = widget.image_list
        lst.setViewMode(QListView.ViewMode.IconMode)
        lst.setFlow(QListView.Flow.LeftToRight)
        lst.setWrapping(True)
        lst.setResizeMode(QListView.ResizeMode.Adjust)
        lst.setMovement(QListView.Movement.Static)
        lst.setUniformItemSizes(True)
        lst.setGridSize(QSize(CARD_W + 6, CARD_H + 6))
        lst.setSpacing(0)
        lst.setItemDelegate(GalleryCard(widget, lst))
        lst.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        lst.setMinimumWidth(2 * (CARD_W + 6) + 24)      # two across at the least
        lst.setMinimumHeight(CARD_H + 12)
        widget.gallery_grid = lst
        # The picture at the right of the grid, with what the app knows.
        gallery_layout.setDirection(QBoxLayout.Direction.LeftToRight)
        gallery_layout.removeWidget(preview)
        gallery_layout.addWidget(preview, 0, Qt.AlignmentFlag.AlignTop)
        known = QLabel("")
        known.setObjectName("galleryFacts")
        known.setWordWrap(True)
        from src.ui import fonts
        fonts.give(known, "metric", f"color: {_c('text-soft')};")
        lay = preview.layout()
        lay.insertWidget(lay.indexOf(widget.prompt_display), known)
        widget.gallery_facts = known

        def chosen(current, _previous=None):
            image = image_of(widget, current.data(Qt.ItemDataRole.UserRole)) if current else None
            known.setText(facts(widget, image) if image is not None else "")
        lst.currentItemChanged.connect(chosen)
    except Exception as e:                       # the list stays as it was
        print(f"[visuals gallery] {e}")
