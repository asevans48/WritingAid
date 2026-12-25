"""Everything drawn can be seen (LF.8b on Write; every other screen, LF.14 in Light, LF.20 in Nocturne).

``measure(top)`` looks at every part drawn in a window and says what a writer
would have to squint at, by the figures the writer agreed (23 Dec 2026):

* **words** at 4.5 to 1 against what is behind them; a tick box's, a tab's, a
  field's grey words when it is empty, a rich label's each colour of its own;
* **words on a thing that cannot be used yet** at 3 to 1;
* **marks** that are not words (an arrow, a tick, a triangle, an icon, the
  edge of a field that has nothing else to show where it ends) at 3 to 1;
* no words smaller than the type scale's smallest size (``LEAST_PX``).

Colours are read from a picture of the window drawn at three times its size,
so a thin letter or a small arrow shows its full colour. The page the writer
types on is left out: its words are the writer's own.

``problems`` makes each one a failure of the harness, on **every screen in both
themes** (LF.8b, LF.14, LF.20). What is let through, and why, is in ``ALLOWED`` and
``SYSTEM_DRAWN``; no screen is let through whole, and nothing is on Write.
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Dict, Iterator, List, Optional, Tuple

import harness_theme
from harness_theme import _pixels, ratio

WORDS, MARKS, NOT_YET = 4.5, 3.0, 3.0
LEAST_PX = 10            # DESIGN.md, Typography: "Chips, small capitals, figures 10-11 px"
ZOOM = 3

# Write and its panel: looked at in both themes, with nothing let through.
SCREENS = ("write", "write_tree", "write_review", "write_insert", "write_draft", "write_tests",
           "write_left_off", "write_left_off_review", "write_left_off_insert",
           "write_left_off_draft", "feedback", "feedback_sources", "companion", "companion_goal",
           "companion_results", "planner", "planner_beats", "planner_filled", "planner_source",
           "planner_ask", "planner_about", "planner_todo", "planner_notes", "planner_subplots",
           "planner_answer", "planner_no_words", "preview", "chat_panel")

# What is let through on the other screens: (what it says, its class) and why.
ALLOWED: Dict[Tuple[str, str], str] = {
    ("↻", "QToolButton"): "Critique's Reload button has the system's own picture on it, blue arrows on "
                          "white (light blue in Nocturne); the measure cannot read the picture",
    ("edge of beatEditor", "QPlainTextEdit"): "Your beat has its mid-grey edge; the splitter lays the "
                                              "version beside it over the left one, where the measure looks",
}

# Marks the system draws in its own colours, which are not the scheme's (on a
# Mac the tick boxes are the Mac's). In Light only: Nocturne's sheet draws every
# one (``styles.NOCTURNE_PARTS``), so there they are held to their figure. On Write
# they are ours: ``seen.tick``. The boxes of a list's or a tree's rows ("row box",
# "row tick") are ours in both themes (``NOCTURNE_SEEN``; ``LIGHT_SEEN`` since LF.28),
# so none is let through.
SYSTEM_DRAWN: Dict[str, str] = {
    "box": "the empty square of a form's tick box, or the ring of a round choice, drawn by the "
           "computer's own style in Light",
}


def picture(top: Any) -> Any:
    """``top`` drawn at ``ZOOM`` times its size."""
    from PyQt6.QtGui import QPixmap
    pix = QPixmap(top.size() * ZOOM)
    pix.setDevicePixelRatio(ZOOM)
    pix.fill(top.palette().color(top.backgroundRole()))
    top.render(pix)
    return pix.toImage()


class _Shot:
    def __init__(self, top: Any):
        self.top, self.image = top, picture(top)

    def counts(self, rect: Any) -> Counter:
        from PyQt6.QtCore import QRect
        r = rect.intersected(self.top.rect())
        return _pixels(self.image, QRect(r.x() * ZOOM, r.y() * ZOOM, r.width() * ZOOM, r.height() * ZOOM))

    def drawn(self, rect: Any, behind: Optional[int] = None) -> Optional[Tuple[float, int, int]]:
        """(ratio, the colour that stands out most, what is behind it)."""
        counts = self.counts(rect)
        if not counts:
            return None
        if behind is None:
            behind = counts.most_common(1)[0][0]
        rest = sum(n for c, n in counts.items() if c != behind)
        floor = max(3, rest // 400)
        ink = max((c for c, n in counts.items() if c != behind and n >= floor),
                  key=lambda c: ratio(c, behind), default=None)
        return (1.0, behind, behind) if ink is None else (ratio(ink, behind), ink, behind)


def _int(colour: Any) -> int:
    return colour.rgb() & 0xFFFFFF


def _said(text: str) -> str:
    return " ".join(str(text).split())[:40]


def _is_word(text: str) -> bool:
    """It has a letter or a figure (one drawn as a symbol, such as ①, is a mark)."""
    return any(ch.isalnum() and ord(ch) < 0x2460 for ch in text)


def _own_colours(doc: Any, link: Any) -> Iterator[Tuple[str, Any, Any, float]]:
    """(words, colour, fill, px) of each run in a document that has a colour,
    a fill or a size of its own."""
    from PyQt6.QtCore import Qt
    block = doc.begin()
    while block.isValid():
        it = block.begin()
        while not it.atEnd():
            run = it.fragment()
            fmt, text = run.charFormat(), run.text()
            if text.strip() and any(ch.isalnum() for ch in text):
                ink = fmt.foreground().color() if fmt.foreground().style() != Qt.BrushStyle.NoBrush \
                    else (link if fmt.isAnchor() else None)
                fill = fmt.background().color() if fmt.background().style() != Qt.BrushStyle.NoBrush else None
                font = fmt.font()
                px = font.pixelSize() if font.pixelSize() > 0 else 0
                yield text, ink, fill, px
            it += 1
        block = block.next()


def _parts(w: Any) -> List[Tuple[str, str, Any, bool]]:
    """(kind, what it says, rect in ``w``, can be used) for what ``w`` draws.
    Kinds: "word", "mark", "tick" (inside a ticked box), "box" (its edge); a row's
    are "row tick" and "row box"."""
    from PyQt6.QtCore import QRect
    from PyQt6.QtWidgets import (QStyle, QStyleOptionButton, QStyleOptionComboBox,
                                 QStyleOptionGroupBox, QStyleOptionSpinBox, QStyleOptionToolButton)
    on, all_of = w.isEnabled(), w.rect()

    def named(text: str, rect: Any = None, usable: bool = on) -> List[Tuple[str, str, Any, bool]]:
        return [("word" if _is_word(text) else "mark", _said(text), rect or all_of, usable)] \
            if text.strip() else []

    if w.inherits("QTabBar"):
        # One mostly past the end of the row is scrolled away: only its margin is there (LF.20).
        return [p for i in range(w.count()) if w.isTabVisible(i)
                and 2 * w.tabRect(i).intersected(all_of).width() > w.tabRect(i).width()
                for p in named(w.tabText(i), w.tabRect(i), on and w.isTabEnabled(i))]
    if w.inherits("QMenu"):
        return [p for a in w.actions() if a.isVisible() and not a.isSeparator()
                for p in named(a.text().replace("&", ""), w.actionGeometry(a), a.isEnabled())]
    if w.inherits("QCheckBox") or w.inherits("QRadioButton"):
        option = QStyleOptionButton()
        w.initStyleOption(option)
        radio = w.inherits("QRadioButton")
        box = w.style().subElementRect(QStyle.SubElement.SE_RadioButtonIndicator if radio
                                       else QStyle.SubElement.SE_CheckBoxIndicator, option, w)
        out = [("tick" if w.isChecked() else "box", "tick box " + _said(w.text() or w.toolTip()), box, on)]
        rest = QRect(box.right() + 2, 0, max(0, w.width() - box.right() - 2), w.height())
        return out + (named(w.text(), rest) if w.text().strip() else [])
    if w.inherits("QToolButton"):
        out, rect = [], all_of
        if w.popupMode() == w.ToolButtonPopupMode.MenuButtonPopup:
            # Asked for only here: over many screens, asking it of every small
            # button ended the harness in a crash (LF.14).
            option = QStyleOptionToolButton()
            w.initStyleOption(option)
            arrow = w.style().subControlRect(QStyle.ComplexControl.CC_ToolButton, option,
                                             QStyle.SubControl.SC_ToolButtonMenu, w)
            out.append(("mark", f"arrow of {_said(w.text())}", arrow.adjusted(3, 3, -2, -3), on))
            rect = QRect(0, 0, arrow.left() - 1, w.height())
        if w.text().strip():
            return out + named(w.text(), rect)
        return out + ([("mark", "icon " + _said(w.toolTip()), rect, on)] if not w.icon().isNull() else [])
    if w.inherits("QAbstractButton"):
        if w.text().strip():
            return named(w.text())
        return [("mark", "icon " + _said(w.toolTip()), all_of, on)] if not w.icon().isNull() else []
    if w.inherits("QComboBox"):
        option = QStyleOptionComboBox()
        w.initStyleOption(option)
        arrow = w.style().subControlRect(QStyle.ComplexControl.CC_ComboBox, option,
                                         QStyle.SubControl.SC_ComboBoxArrow, w)
        out = [("mark", f"arrow of {_said(w.currentText())}", arrow.adjusted(0, 6, -3, -6), on)]
        return out + ([] if w.isEditable() else
                      named(w.currentText(), QRect(3, 3, arrow.left() - 3, w.height() - 6)))
    if w.inherits("QSpinBox"):
        option = QStyleOptionSpinBox()
        w.initStyleOption(option)
        return [("mark", f"{name} arrow of {w.text()}", w.style().subControlRect(
            QStyle.ComplexControl.CC_SpinBox, option, part, w), on) for name, part in (
                ("up", QStyle.SubControl.SC_SpinBoxUp), ("down", QStyle.SubControl.SC_SpinBoxDown))]
    if w.inherits("QLineEdit"):
        return named(w.text() or w.placeholderText(), all_of.adjusted(3, 3, -3, -3))
    if w.inherits("QTextEdit") or w.inherits("QPlainTextEdit"):
        if w.toPlainText().strip():
            return named(w.toPlainText(), w.viewport().geometry())
        return named(w.placeholderText(), w.viewport().geometry())
    if w.inherits("QTreeWidget") or w.inherits("QListWidget"):
        return _rows(w)
    if w.inherits("QGroupBox"):
        option = QStyleOptionGroupBox()
        w.initStyleOption(option)
        return named(w.title(), w.style().subControlRect(QStyle.ComplexControl.CC_GroupBox, option,
                                                         QStyle.SubControl.SC_GroupBoxLabel, w))
    if type(w).__name__ == "ChapterArcWidget":
        return named("Expo Rise Climax Fall End", QRect(0, w.height() - 18, w.width(), 18))
    if w.inherits("QLabel"):
        pic = w.pixmap()
        if pic is not None and not pic.isNull():
            return [("mark", "picture " + _said(w.toolTip()), all_of, on)]
        return named(_plain(w))
    return []


def _row_box(view: Any, item: Any, row: Any) -> Any:
    """("row box" or "row tick", where ``item``'s tick box is), or None: it has none (LF.20, LF.28)."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QStyle, QStyleOptionViewItem
    role = Qt.ItemDataRole.CheckStateRole
    state = item.data(0, role) if view.inherits("QTreeWidget") else item.data(role)
    if state is None:
        return None
    option = QStyleOptionViewItem()
    view.initViewItemOption(option)
    option.rect = row
    option.features |= QStyleOptionViewItem.ViewItemFeature.HasCheckIndicator
    return ("row box" if Qt.CheckState(state) == Qt.CheckState.Unchecked else "row tick",
            view.style().subElementRect(QStyle.SubElement.SE_ItemViewItemCheckIndicator, option, view))


def _rows(view: Any) -> List[Tuple[str, str, Any, bool]]:
    from PyQt6.QtCore import QPoint
    out, y, seen = [], 2, set()
    room, corner = view.viewport().rect(), view.viewport().pos()
    while y < room.height():
        item = view.itemAt(QPoint(room.width() // 2, y))
        y += 6
        if item is None or id(item) in seen:
            continue
        seen.add(id(item))
        box = view.visualItemRect(item)
        text = item.text(0) if view.inherits("QTreeWidget") else item.text()
        if text.strip() and room.contains(box):
            out.append(("word", _said(text), box.translated(corner), view.isEnabled()))
            tick = _row_box(view, item, box)
            if tick is not None:
                out.append((tick[0], "tick box " + _said(text), tick[1].translated(corner), view.isEnabled()))
    return out


def _plain(label: Any) -> str:
    import html
    import re
    from PyQt6.QtCore import Qt
    text = label.text()
    if label.textFormat() != Qt.TextFormat.PlainText and "<" in text:
        text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    return text


def _document(w: Any) -> Any:
    """The document of a rich label or a text box with words in it."""
    from PyQt6.QtCore import Qt
    if w.inherits("QTextEdit") or w.inherits("QPlainTextEdit"):
        return w.document() if w.toPlainText().strip() else None
    if w.inherits("QLabel") and w.textFormat() != Qt.TextFormat.PlainText and "<" in w.text():
        from PyQt6.QtGui import QTextDocument
        doc = QTextDocument()
        doc.setDefaultFont(w.font())
        doc.setHtml(w.text())
        return doc
    return None


def _is_a_field(w: Any) -> bool:
    """Something to type in or choose from; a box that only shows words is not."""
    if hasattr(w, "isReadOnly") and w.isReadOnly():
        return False
    return w.inherits("QLineEdit") and not w.parentWidget().inherits("QAbstractSpinBox") \
        or w.inherits("QTextEdit") or w.inherits("QPlainTextEdit") or w.inherits("QComboBox")


def _is_the_page(w: Any) -> bool:
    """The writer's own page, its margin, and Preview's picture of it."""
    from src.ui.enhanced_text_editor import EnhancedTextEditor
    while w is not None:
        if isinstance(w, EnhancedTextEditor):
            return True
        w = w.parentWidget()
    return False


def _same(a: Any, b: Any) -> bool:
    from PyQt6 import sip
    return sip.unwrapinstance(a) == sip.unwrapinstance(b)


def measure(top: Any) -> List[Dict[str, Any]]:
    """What in ``top`` is under its figure, or too small."""
    from PyQt6.QtCore import QPoint, QRect
    from PyQt6.QtGui import QPalette
    from PyQt6.QtWidgets import QWidget
    from src.ui.kind_words import kids
    shot, found = _Shot(top), []

    def say(what: str, words: str, value: float, need: float, ink: int, behind: int, w: Any) -> None:
        if value + 0.005 < need:
            found.append({"what": what, "words": words, "ratio": round(value, 2), "need": need,
                          "text": f"#{ink:06x}", "behind": f"#{behind:06x}", "widget": type(w).__name__,
                          "in": harness_theme.near(w)})

    for w in [top] + list(kids(top, QWidget)):
        if not _same(w.window(), top.window()):
            continue                                  # an open menu is a window of its own
        if not w.isVisible() or w.width() < 3 or w.height() < 3 or _is_the_page(w):
            continue
        origin = w.mapTo(top, QPoint(0, 0)) if w is not top else QPoint(0, 0)
        seen = w.visibleRegion().boundingRect()
        for kind, words, rect, usable in _parts(w):
            whole = QRect(rect).intersected(w.rect())
            if whole.width() < 3 or whole.height() < 3 or not seen.contains(whole):
                continue                              # scrolled away, or cut by the window
            there = whole.translated(origin)
            if kind in ("tick", "row tick"):
                got = shot.drawn(there.adjusted(3, 3, -3, -3))
            else:
                got = shot.drawn(there)
            if got is None:
                continue
            need = NOT_YET if not usable else WORDS if kind == "word" else MARKS
            if kind == "box" and not usable:
                continue
            say(kind, words, got[0], need, got[1], got[2], w)
            if kind != "word":
                continue
            px = w.fontInfo().pixelSize()
            doc = _document(w)
            if doc is None and px < LEAST_PX:
                found.append({"what": "size", "words": words, "ratio": px, "need": LEAST_PX,
                              "text": "", "behind": "", "widget": type(w).__name__,
                          "in": harness_theme.near(w)})
            if doc is not None:
                for text, ink, fill, size in _own_colours(doc, w.palette().color(QPalette.ColorRole.Link)):
                    under = _int(fill) if fill is not None else got[2]
                    if ink is not None and usable:
                        say("word", _said(text), ratio(_int(ink), under), WORDS, _int(ink), under, w)
                    if 0 < size < LEAST_PX:
                        found.append({"what": "size", "words": _said(text), "ratio": size,
                                      "need": LEAST_PX, "text": "", "behind": "", "widget": type(w).__name__,
                          "in": harness_theme.near(w)})
        if _is_a_field(w) and w.isEnabled() and seen.contains(w.rect()) \
                and min(origin.x(), origin.y()) > 3:
            _edge(shot, w, origin, say)
    return found


def _edge(shot: _Shot, w: Any, origin: Any, say: Any) -> None:
    """The edge of a field whose inside is the colour of what is round it."""
    from PyQt6.QtCore import QRect
    y = origin.y() + w.height() // 2
    out = shot.counts(QRect(origin.x() - 3, y - 1, 2, 3))
    inside = shot.counts(QRect(origin.x() + 3, y - 1, 2, 3))
    line = shot.counts(QRect(origin.x(), y - 1, 2, 3))
    if not (out and inside and line):
        return
    a, b = out.most_common(1)[0][0], inside.most_common(1)[0][0]
    if ratio(a, b) > 1.05:
        return                                        # its fill shows where it is
    best = max(line, key=lambda c: ratio(c, b))
    words = w.placeholderText() if hasattr(w, "placeholderText") else ""
    if ratio(best, b) > 1.1:                          # one with no edge at all is words on the page
        say("edge", "edge of " + _said(words or w.toolTip() or w.objectName()), ratio(best, b), MARKS, best, b, w)


def problems(results: Dict[str, Any]) -> List[str]:
    """A line for each thing that cannot be seen, on any screen looked at."""
    lines = []
    for tag, res in results.items():
        for name, info in (res.get("screens") or {}).items():
            for c in info.get("seen") or []:
                size = c["what"] == "size"
                lines.append(f"{tag} {name}: {c['what']} \"{c['words']}\" " + (
                    f"{c['ratio']} px — under {c['need']} px" if size else
                    f"{c['ratio']}:1 ({c['text']} on {c['behind']}) — under {c['need']}:1")
                    + f" [{c['widget']}]")
    return lines


def let_through(thing: Dict[str, Any]) -> bool:
    """A screen other than Write's may show this one: it is listed above, with why."""
    from src.ui import theme
    return thing["what"] in SYSTEM_DRAWN and not theme.is_nocturne() or (thing["words"], thing["widget"]) in ALLOWED


def look(name: str, top: Any) -> List[Dict[str, Any]]:
    """The harness's call for a screen, with the menu it has open."""
    menu = getattr(top, "harness_menu", None)
    found = measure(top) + (measure(menu) if menu is not None and menu.isVisible() else [])
    return found if name in SCREENS else [c for c in found if not let_through(c)]
