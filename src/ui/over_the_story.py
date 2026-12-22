"""Over the story: the change seen (piece PC.12; points_of_change.md, *(B)
Pictures that change*, *What the writer sees*).

What the writer wanted the variations for: "This way, we can visualize how
characters, worlds, and other elements change." A strip **Over the story**
on a character's page and on a world element's detail: a row of cards that
scrolls sideways, The start and then each point of change that has a
picture of the element or (for a world element) a change, in story order.
A card: the picture, the point's name, the picture's notes, and the changes
at that point in one or two lines; for a character, the personality arc
snapshot whose chapter is the point's part, as its emotional state. A click
on the picture opens it on Visuals; on the point's name, World ▸ Changes at
that point.

**Drawn only when there is something to show** (rule 13): with no picture
attached at a point and no change, nothing is added to the page.

**Light on any machine** (R1): the cards are made when the strip is shown;
a card's picture is asked for only when the card is painted, so only the
cards in view, and through ``quiet_pictures``: one picture read a turn, in a
quiet moment, at the size it is drawn (``scene_strip.thumb``), never whole.
Nothing is stored. Words: ``change_words``.
"""

from __future__ import annotations

import html
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional

from PyQt6 import sip
from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPainterPath
from PyQt6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QScrollArea, QSizePolicy, QVBoxLayout,
                             QWidget)

from src.data import change_points as cp
from src.data import picture_changes as pc
from src.ui import change_words as cw

CARD_W, PIC_W, PIC_H = 156, 140, 92
STRIP_NAME = "overTheStory"


def _c(token: str) -> str:
    from src.ui import theme
    return theme.color(token)


def _alive(w: Any) -> bool:
    try:
        return w is not None and not sip.isdeleted(w)
    except Exception:
        return False


# ── What the strip shows ───────────────────────────────────────────────

@dataclass
class Card:
    point: str                                    # the point's id (cp.START for The start)
    name: str                                     # the point's name
    image_id: str = ""                            # "" when the point has only a change
    notes: str = ""
    changes: List[str] = field(default_factory=list)
    arc: str = ""                                 # a character's emotional state at the part


def _points(project: Any) -> List[cp.Point]:
    out = [cp.START_POINT]
    seen = {cp.START}
    for _key, points in cp.all_in_order(project):
        for p in points:
            if p.id not in seen:
                seen.add(p.id)
                out.append(p)
    return out


def _short_change(name: str, entry: Dict[str, Any]) -> str:
    from src.ui import world_as_of
    line = world_as_of.change_line(name, entry)
    head = cw.CHANGED_AT.format(point=name, what="")
    return line[len(head):] if line.startswith(head) else line


def _arc_at(person: Any, part: str) -> str:
    if person is None or not part:
        return ""
    for snap in getattr(person, "personality_arc", None) or []:
        if getattr(snap, "chapter_id", "") == part and (getattr(snap, "emotional_state", "") or "").strip():
            return " ".join(snap.emotional_state.split())
    return ""


def cards_for(project: Any, kind: str, eid: str, section: Optional[str] = None,
              images: Optional[Iterable[Any]] = None) -> List[Card]:
    """The cards for a character (``kind="character"``) or a world element
    (``kind="world"``, with its section), in story order; none when it has
    no picture at a point and no change."""
    if project is None or not eid:
        return []
    from src.ui import change_points_ui as cpu
    imgs = list(images if images is not None else (getattr(project, "generated_images", None) or []))
    by_point: Dict[str, List[str]] = {}
    for iid in pc.showing(project, kind, eid, section, images=imgs):
        point = pc.point_of(project, iid)
        if point and pc.given(project, point):
            by_point.setdefault(point, []).append(iid)
    changes: Dict[str, List[Dict[str, Any]]] = {}
    if kind == pc.WORLD and section:
        from src.data import world_changes
        for p, entry in world_changes.changes_of(project, section, eid):
            changes.setdefault(p.id, []).append(entry)
    if not by_point and not changes:
        return []
    person = None
    if kind == pc.CHARACTER:
        person = next((c for c in getattr(project, "characters", None) or []
                       if str(getattr(c, "id", "")) == str(eid)), None)
    out: List[Card] = []
    for p in _points(project):
        pics, here = by_point.get(p.id, []), changes.get(p.id, [])
        if not pics and not here:
            continue
        name = cpu.point_text(p)
        lines = [_short_change(name, e) for e in here]
        arc = _arc_at(person, p.part)
        if not pics:
            out.append(Card(p.id, name, "", "", lines, arc))
            continue
        for n, iid in enumerate(pics):
            out.append(Card(p.id, name, iid, pc.notes_of(project, iid),
                            lines if n == 0 else [], arc if n == 0 else ""))
    return out


# ── Going there ────────────────────────────────────────────────────────

def _main(widget: Any) -> Any:
    w = widget.window() if _alive(widget) else None
    if w is not None and hasattr(w, "image_generator"):
        return w
    from PyQt6.QtWidgets import QApplication
    for top in (QApplication.topLevelWidgets() if QApplication.instance() else []):
        if hasattr(top, "image_generator") and hasattr(top, "worldbuilding_widget"):
            return top
    return None


def open_picture(widget: Any, image_id: str) -> bool:
    """The picture chosen on Visuals, Visuals in front."""
    mw = _main(widget)
    gen = getattr(mw, "image_generator", None)
    if gen is None:
        return False
    from src.ui import picture_variations, screen_groups
    screen_groups.show(mw, gen)
    picture_variations.fill_list(gen, select=image_id)
    return True


def open_point(widget: Any, point: str) -> bool:
    """World ▸ Changes at ``point``."""
    mw = _main(widget)
    if mw is None:
        return False
    from src.ui import project_title
    if not project_title.go(mw, "changes"):
        return False
    page = getattr(getattr(mw, "worldbuilding_widget", None), "changes_widget", None)
    if page is None:
        return False
    page.fill()
    page.choose(point)
    page.draw_cards()
    return True


# ── The strip ──────────────────────────────────────────────────────────

class _Picture(QWidget):
    """A card's picture, asked for only when it is painted (in view)."""

    def __init__(self, path: str, image_id: str, parent: QWidget):
        super().__init__(parent)
        self.path, self.image_id = path, image_id
        self.setFixedSize(PIC_W, PIC_H)
        if image_id:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            self.setToolTip(cw.STRIP_PICTURE_TIP)

    def paintEvent(self, event):                  # noqa: N802 (Qt)
        from src.ui import quiet_pictures
        from src.ui.video_studio.scene_strip import _THUMBS, thumb
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect())
        clip = QPainterPath()
        clip.addRoundedRect(r, 5, 5)
        p.setClipPath(clip)
        pm = None
        if self.path:
            key = f"{self.path}|{PIC_W}x{PIC_H}"
            pm = quiet_pictures.get(_THUMBS, key, self.path,
                                    lambda: thumb(self.path, PIC_W, PIC_H), self)
        if pm is not None:
            x, y = (pm.width() - r.width()) / 2, (pm.height() - r.height()) / 2
            p.drawPixmap(r.toRect(), pm, QRectF(x, y, r.width(), r.height()).toRect())
        else:
            p.fillRect(r, QColor(_c("field")))
            p.setPen(QColor(_c("text-faint")))
            p.drawText(r, int(Qt.AlignmentFlag.AlignCenter),
                       "" if self.path else cw.STRIP_NO_PICTURE)
        p.end()

    def mouseReleaseEvent(self, event):           # noqa: N802 (Qt)
        if self.image_id and event.button() == Qt.MouseButton.LeftButton:
            try:
                open_picture(self, self.image_id)
            except Exception as e:                # never escape a slot
                print(f"[over the story] {e}")
        super().mouseReleaseEvent(event)


class Strip(QFrame):
    """Over the story: a title and a row of cards that scrolls sideways."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName(STRIP_NAME)
        self.cards: List[Card] = []
        self.files: Dict[str, str] = {}
        self._made = True
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 4, 0, 4)
        lay.setSpacing(6)
        title = QLabel(cw.OVER_THE_STORY)
        title.setToolTip(cw.STRIP_TIP)
        from src.ui import fonts
        fonts.give(title, "eyebrow", f"color: {_c('text-soft')};")
        lay.addWidget(title)
        self.scroll = QScrollArea()
        self.scroll.setObjectName("overTheStoryScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.row_widget = QWidget()
        self.row = QHBoxLayout(self.row_widget)
        self.row.setContentsMargins(0, 0, 0, 0)
        self.row.setSpacing(8)
        self.row.addStretch(1)
        self.scroll.setWidget(self.row_widget)
        self.scroll.setFixedHeight(PIC_H + 118)
        self.scroll.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        lay.addWidget(self.scroll)
        self.setVisible(False)

    def set_cards(self, cards: List[Card], files: Dict[str, str]) -> None:
        """Show ``cards`` (made now if the strip is shown, else when it is),
        or hide the strip when there are none."""
        self.cards, self.files = list(cards), dict(files)
        self._made = False
        self._clear()
        self.setVisible(bool(self.cards))
        if self.isVisible():
            self._make()

    def showEvent(self, event):                   # noqa: N802 (Qt)
        super().showEvent(event)
        if not self._made:
            self._make()

    def _clear(self) -> None:
        while self.row.count() > 1:
            item = self.row.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()

    def _make(self) -> None:
        self._made = True
        self._clear()
        for n, card in enumerate(self.cards):
            self.row.insertWidget(n, self._card(card))
        # Sized now, before the next paint: else that paint squeezes every card
        # into the strip's width and asks for every picture (danger 14).
        self.row.activate()

    def _card(self, card: Card) -> QWidget:
        from src.ui import fonts
        box = QFrame()
        box.setObjectName("overTheStoryCard")
        box.setFixedWidth(CARD_W)
        box.setStyleSheet(f"QFrame#overTheStoryCard {{ background: {_c('card')};"
                          f" border: 1px solid {_c('border')}; border-radius: 8px; }}")
        lay = QVBoxLayout(box)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(3)
        lay.addWidget(_Picture(self.files.get(card.image_id, ""), card.image_id, box))
        name = QLabel()
        name.setObjectName("overTheStoryPoint")
        name.setTextFormat(Qt.TextFormat.RichText)
        name.setWordWrap(True)
        if card.point != cp.START:
            name.setText(f"<a href='{html.escape(card.point, quote=True)}' "
                         f"style='color:{_c('link-ink')}; text-decoration:none'>"
                         f"{html.escape(card.name)}</a>")
            name.setToolTip(cw.STRIP_POINT_TIP)
            name.linkActivated.connect(lambda href: _safe(open_point, name, href))
        else:
            name.setText(html.escape(card.name))
            name.setToolTip(cw.START_TIP)
        fonts.give(name, "group-title")
        lay.addWidget(name)
        for text, role in ((card.notes, "hint"), ("; ".join(card.changes), "hint"),
                           (cw.STRIP_ARC.format(state=card.arc) if card.arc else "", "hint")):
            if not text:
                continue
            label = QLabel(text)
            label.setWordWrap(True)
            label.setMaximumHeight(34)                # one or two lines
            label.setToolTip(text)
            fonts.give(label, role, f"color: {_c('text-soft')};")
            lay.addWidget(label)
        lay.addStretch(1)
        return box


def _safe(fn, *args):
    try:
        return fn(*args)
    except Exception as e:                        # never escape a slot (rule 7)
        print(f"[over the story] {getattr(fn, '__name__', 'slot')}: {e}")
        return None


def _files(project: Any, cards: List[Card]) -> Dict[str, str]:
    by_id = {getattr(im, "id", ""): im for im in getattr(project, "generated_images", None) or []}
    out: Dict[str, str] = {}
    for c in cards:
        if c.image_id and c.image_id in by_id:
            got = pc.resolve(project, by_id[c.image_id])
            out[c.image_id] = str(got) if got is not None else ""
    return out


def fill(strip: Any, project: Any, kind: str, eid: str, section: Optional[str] = None) -> int:
    """Fill ``strip`` for one element; returns how many cards."""
    if not _alive(strip):
        return 0
    cards = cards_for(project, kind, eid, section) if project is not None and eid else []
    strip.set_cards(cards, _files(project, cards))
    return len(cards)


# ── Call lines ─────────────────────────────────────────────────────────

def install_character(page: Any, layout: Any) -> Optional[Strip]:
    """The strip on a character's page, after the personality arc (a call
    line in ``CharacterWidget._init_ui``)."""
    try:
        strip = Strip()
        layout.addWidget(strip)
        page.over_the_story = strip
        person = getattr(page, "character", None)
        fill(strip, getattr(page, "_project", None), pc.CHARACTER,
             str(getattr(person, "id", "") or ""))
        return strip
    except Exception as e:                        # the page stays as it was
        print(f"[over the story] {e}")
        return None


def install_detail(detail: Any) -> Optional[Strip]:
    """The strip on a world element's detail, under its body (a call line in
    ``world_page.dress_builder``, after PC.9's As of ▾). It follows the
    element shown; As of ▾'s own drawing is left as it is."""
    from src.ui import world_as_of
    section = world_as_of.SECTION_OF.get(type(getattr(detail, "builder", None)).__name__, "")
    if detail is None or not section:
        return None
    try:
        strip = Strip()
        lay = detail.layout()
        lay.insertWidget(lay.indexOf(detail.body) + 1, strip)
        detail.over_the_story = strip
        inner = detail.show_element

        def show_element(e: Any) -> None:
            inner(e)
            from src.ui import timeline_links_ui as tlu
            project = tlu.project_of(detail.builder)
            _safe(fill, strip, project, pc.WORLD, str(getattr(e, "id", "") or "") if e else "",
                  section)
        detail.show_element = show_element
        return strip
    except Exception as e:                        # the detail stays as it was
        print(f"[over the story] {e}")
        return None
