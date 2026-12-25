"""Four shared parts for the design pass (piece N.3).

Built here and used by the screen pieces (N.5 onwards); no screen uses them
yet. Each draws with today's look for its job in Light and with DESIGN.md's
in Nocturne:

* ``Segmented`` / ``segmented(options)``: a choice of two to four views of
  the same thing ("This chapter · Whole book · Reports"). Light: today's
  small tab row (a ``QTabBar``). Nocturne: a canvas well with the chosen
  segment raised to a card. Arrow keys move the choice either way.
* ``stat_tile(label, figure, note)``: a card holding one figure.
* ``ScreenHeading`` / ``screen_heading(title, description, actions)``: a
  screen's title with its actions at the right (the main button last).
  The line under the title shows when the window is 900 px tall or more;
  below that it is the title's tooltip.
* ``progress_line(done, of)``: a thin bar and its figure ("1,420 / 2,000").

Words are the caller's and are never changed here. Nothing here holds a
colour value: every colour is a token (``src/ui/theme.py``).
"""

from __future__ import annotations

from typing import Iterable, List, Optional, Sequence

from PyQt6.QtCore import QEvent, QObject, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QButtonGroup, QFrame, QHBoxLayout, QLabel, QProgressBar, QPushButton, QSizePolicy,
    QTabBar, QVBoxLayout, QWidget,
)

from src.ui import fonts, theme
from src.ui.styles import COLORS, T
from src.ui.ui_kit import GAP, PANEL_MARGIN, card
from src.ui.seen import word_ink

TALL_ENOUGH = 900          # the line under a screen's title shows from this height


# ── A segmented choice ───────────────────────────────────────────────────

class Segmented(QWidget):
    """A choice of two to four views. ``changed(index)`` when the writer
    picks another; ``currentIndex()`` and ``setCurrentIndex(i)`` as a tab
    bar has them."""
    changed = pyqtSignal(int)

    def __init__(self, options: Sequence[str], current: int = 0,
                 parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.options: List[str] = list(options)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        self._bar: Optional[QTabBar] = None
        self._group: Optional[QButtonGroup] = None
        if not theme.is_nocturne():
            bar = QTabBar(self)                      # today's small tab row
            bar.setDrawBase(False)
            bar.setExpanding(False)
            for text in self.options:
                bar.addTab(text)
            bar.setCurrentIndex(max(0, min(current, len(self.options) - 1)))
            bar.currentChanged.connect(self.changed.emit)
            row.addWidget(bar)
            row.addStretch()
            self._bar = bar
            return
        self.setObjectName("segmented")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(
            f"QWidget#segmented {{ background: {T['canvas']}; border: 1px solid {T['border-subtle']};"
            f" border-radius: {T['radius-md']}px; }}"
            f"QWidget#segmented QPushButton {{ background: transparent; border: 1px solid transparent;"
            f" border-radius: {T['radius-sm']}px; color: {T['ink_soft']}; padding: 3px 10px;"
            f" min-height: 0; font-size: {fonts.px('inner-tab')}px; font-weight: 500; }}"
            f"QWidget#segmented QPushButton:hover {{ color: {T['text']}; }}"
            f"QWidget#segmented QPushButton:checked {{ background: {T['card']}; color: {T['text']};"
            f" border-color: {T['border']}; }}")
        row.setContentsMargins(2, 2, 2, 2)
        group = QButtonGroup(self)
        group.setExclusive(True)
        for i, text in enumerate(self.options):
            btn = QPushButton(text, self)
            btn.setCheckable(True)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)          # the whole control takes focus
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            group.addButton(btn, i)
            row.addWidget(btn)
        group.button(max(0, min(current, len(self.options) - 1))).setChecked(True)
        group.idClicked.connect(self.changed.emit)
        self._group = group

    def currentIndex(self) -> int:                               # noqa: N802
        if self._bar is not None:
            return self._bar.currentIndex()
        return self._group.checkedId() if self._group is not None else -1

    def setCurrentIndex(self, index: int) -> None:               # noqa: N802
        if not 0 <= index < len(self.options) or index == self.currentIndex():
            return
        if self._bar is not None:
            self._bar.setCurrentIndex(index)                     # emits changed
            return
        self._group.button(index).setChecked(True)
        self.changed.emit(index)

    def currentText(self) -> str:                                # noqa: N802
        i = self.currentIndex()
        return self.options[i] if 0 <= i < len(self.options) else ""

    def keyPressEvent(self, event) -> None:                      # noqa: N802
        step = {Qt.Key.Key_Left: -1, Qt.Key.Key_Up: -1,
                Qt.Key.Key_Right: 1, Qt.Key.Key_Down: 1}.get(event.key())
        if step is None:
            super().keyPressEvent(event)
            return
        self.setCurrentIndex(max(0, min(self.currentIndex() + step, len(self.options) - 1)))


def segmented(options: Sequence[str], current: int = 0,
              parent: Optional[QWidget] = None) -> Segmented:
    return Segmented(options, current, parent)


# ── A figure in a tile ───────────────────────────────────────────────────

def stat_tile(label: str, figure: str, note: str = "",
              parent: Optional[QWidget] = None) -> QFrame:
    """A card holding one figure: the label in small capitals, the figure,
    one line under it. ``tile.figure`` and ``tile.note`` are the labels."""
    tile = card(parent)
    lay = tile.layout()
    head = QLabel(label)
    fonts.give(head, "eyebrow", f"color: {COLORS['ink_soft']};")
    value = QLabel(figure)
    figure_role = "metric" if theme.is_nocturne() else "subheading"
    fonts.give(value, figure_role, f"color: {COLORS['text_dark']};")
    value.setStyleSheet(value.styleSheet().replace(f"font-size: {fonts.px(figure_role)}px",
                                                   f"font-size: {fonts.px('subheading')}px"))
    lay.addWidget(head)
    lay.addWidget(value)
    under = QLabel(note)
    under.setWordWrap(True)
    fonts.give(under, "hint", f"color: {COLORS['ink_soft']};")
    under.setVisible(bool(note))
    lay.addWidget(under)
    tile.label, tile.figure, tile.note = head, value, under
    return tile


# ── A screen's heading ───────────────────────────────────────────────────

class _WatchHeight(QObject):
    """Tells the heading when its window changes height."""

    def __init__(self, heading: "ScreenHeading"):
        super().__init__(heading)
        self.heading = heading

    def eventFilter(self, obj, event) -> bool:                   # noqa: N802
        if event.type() in (QEvent.Type.Resize, QEvent.Type.Show):
            self.heading.fit_to(obj.height())
        return False


class ScreenHeading(QWidget):
    """The title at the left, the actions at the right (main button last),
    the line under the title when the window is tall enough."""

    def __init__(self, title: str, description: str = "",
                 actions: Iterable[QWidget] = (), parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.description_text = description
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, PANEL_MARGIN)
        outer.setSpacing(2)
        top = QHBoxLayout()
        top.setSpacing(GAP)
        self.title = QLabel(title)
        self.title.setProperty("heading", True)          # the app-wide style's title
        self.title.setFont(fonts.font("screen-title"))
        self.title.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        top.addWidget(self.title)
        top.addStretch()
        self.actions = list(actions)
        for widget in self.actions:
            top.addWidget(widget)
        outer.addLayout(top)
        self.description = QLabel(description)
        self.description.setWordWrap(True)
        fonts.give(self.description, "body", f"color: {COLORS['ink_soft']};")
        self.description.setVisible(bool(description))
        outer.addWidget(self.description)
        self._watch: Optional[_WatchHeight] = None

    def showEvent(self, event) -> None:                          # noqa: N802
        super().showEvent(event)
        window = self.window()
        if self._watch is None and window is not None and window is not self:
            self._watch = _WatchHeight(self)
            window.installEventFilter(self._watch)
        self.fit_to(window.height() if window is not None else self.height())

    def fit_to(self, window_height: int) -> None:
        """Show the line under the title from 900 px tall; below that it is
        the title's tooltip, so nothing is lost."""
        if not self.description_text:
            return
        tall = window_height >= TALL_ENOUGH
        self.description.setVisible(tall)
        self.title.setToolTip("" if tall else self.description_text)


def screen_heading(title: str, description: str = "", actions: Iterable[QWidget] = (),
                   parent: Optional[QWidget] = None) -> ScreenHeading:
    return ScreenHeading(title, description, actions, parent)


# ── Progress ─────────────────────────────────────────────────────────────

def progress_line(done: int, of: int, parent: Optional[QWidget] = None) -> QWidget:
    """A thin bar and its figure beside it. ``line.bar`` and ``line.figure``."""
    line = QWidget(parent)
    row = QHBoxLayout(line)
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(GAP + 2)
    bar = QProgressBar(line)
    bar.setRange(0, max(of, 1))
    bar.setValue(max(0, min(done, max(of, 1))))
    bar.setTextVisible(False)
    if theme.is_nocturne():
        bar.setFixedHeight(4)                                    # a line, not a box of text
    figure = QLabel(f"{done:,} / {of:,}")
    fonts.give(figure, "metric", f"color: {word_ink('text_secondary')};")
    row.addWidget(bar, 1)
    row.addWidget(figure)
    line.bar, line.figure = bar, figure
    return line
