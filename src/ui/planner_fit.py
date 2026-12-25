"""The Planner fits Write's side panel at its narrowest, 300 px (LF.3).

Since S.27 the panel opens at 300 px on most screens, and the Planner needed
about 340: its rows were as wide as their buttons and fields side by side, and
the rest of it was laid out as wide as its widest row. Now:

* ``Row`` stands in for a ``QHBoxLayout``: what does not fit goes onto the
  next line, a field with the label that names it. With room it reads as
  before.
* ``install(planner)``: the frames give their side padding to what they hold,
  the Notes' small buttons keep their width, and a field that is not being
  typed in shows the start of its words.
* ``BeatRows``: a beat's title goes under its number, tick and arrows when
  the card is too narrow to show it beside them.

Nothing is moved to another tab, renamed or stored.
"""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import QEvent, QObject, Qt
from PyQt6.QtWidgets import QComboBox, QGroupBox, QHBoxLayout, QLineEdit, QSpacerItem, QVBoxLayout, QWidget

from src.ui.ui_kit import FlowLayout

FIELD = 110           # px: a field narrower than this goes onto a line of its own
FRAME = 150           # the same for a frame with a field in it
SIDE = 4              # the room left at each side of a tab, and in a frame
ROUND = 28            # a field's own padding and border, both sides
BESIDE = 340          # a beat card narrower than this has its title on a line of its own


class Row(FlowLayout):
    """A ``FlowLayout`` that takes a row's lines as they were written for a
    ``QHBoxLayout``: its fields share the room, and what came after a stretch
    stays at the right while the row is one line."""

    def addWidget(self, widget, stretch: int = 0, alignment=None) -> None:   # noqa: N802
        if isinstance(widget, (QLineEdit, QComboBox, QGroupBox)):
            widget.setMinimumWidth(FRAME if isinstance(widget, QGroupBox) else FIELD)
            stretch = stretch or 1
        super().addWidget(widget, stretch, alignment)

    def addStretch(self, stretch: int = 0) -> None:                          # noqa: N802
        self._rest = QSpacerItem(0, 0)                    # left out where a line starts or ends
        self.addItem(self._rest)

    def _lines(self, width: int):
        lines = super()._lines(width)
        for line in lines:
            for entry in line:
                if entry[0] is getattr(self, "_rest", None):
                    entry[1] += max(0, width - sum(e[1] for e in line) - self.spacing() * (len(line) - 1))
        return lines


class _FromTheStart(QObject):
    """A field shows the start of its words but while it is typed in; words
    too long for it are whole in its tooltip."""

    def __init__(self, edit: QLineEdit):
        super().__init__(edit)
        self.edit, self.tip = edit, edit.toolTip()
        edit.textChanged.connect(self.look)
        edit.installEventFilter(self)
        self.look()

    def look(self, *_args: Any) -> None:
        if not self.edit.hasFocus():
            self.edit.setCursorPosition(0)
        self._say()

    def _say(self) -> None:
        words = self.edit.text()
        cut = self.edit.fontMetrics().horizontalAdvance(words) > self.edit.width() - ROUND
        self.edit.setToolTip("\n\n".join(t for t in (words if cut else "", self.tip) if t))

    def eventFilter(self, obj, event) -> bool:                               # noqa: N802
        if event.type() == QEvent.Type.FocusOut and getattr(self, "edit", None) is not None:
            self.edit.setCursorPosition(0)
        elif event.type() == QEvent.Type.Resize and getattr(self, "edit", None) is not None:
            self._say()
        return False


def from_the_start(edit: QLineEdit) -> None:
    _FromTheStart(edit)


def _frame(group: QGroupBox) -> None:
    """A frame's side padding (16 px in the app's sheet, twice) goes to what
    is in it."""
    group.setStyleSheet((group.styleSheet() or "")
                        + f" QGroupBox {{ padding-left: {SIDE}px; padding-right: {SIDE}px; }}")
    _sides(group)


def _sides(holder: QWidget) -> None:
    m = holder.layout().contentsMargins()
    holder.layout().setContentsMargins(min(m.left(), SIDE), m.top(), min(m.right(), SIDE), m.bottom())


def install(planner: Any) -> None:
    """The call line at the end of ``ChapterPlannerWidget._init_ui``."""
    from src.ui.kind_words import kids
    tabs = planner.tab_widget
    # Five names in 280 px, beside a scroll bar too: less room round each, and
    # never two arrows over the last one. Measured as they are drawn (D.13c).
    from src.ui import tab_names
    tabs.setStyleSheet((tabs.styleSheet() or "") + " QTabBar::tab { padding: 4px; margin-right: 0; }")
    tab_names.whole(tabs, 11)
    # Qt shortens a name as if each tab had its own style's padding (24 px), so
    # with less it would cut names that fit.
    tabs.tabBar().setElideMode(Qt.TextElideMode.ElideNone)
    planner.todo_list_layout.setContentsMargins(0, 0, 0, 0)
    for i in range(tabs.count()):
        _sides(tabs.widget(i))
    for group in kids(tabs, QGroupBox):
        _frame(group)
    # ``compact_button`` lets a button go to nothing, and in this row it did:
    # the three were drawn 2 px wide.
    for button in (planner.add_subject_btn, planner.rename_subject_btn, planner.remove_subject_btn):
        button.setStyleSheet(button.styleSheet() + " min-width: 22px; max-width: 22px;")
    for name in ("pov_edit", "timeline_edit", "characters_edit", "locations_edit", "themes_edit",
                 "tone_edit", "voice_edit", "style_edit", "pacing_edit"):
        from_the_start(getattr(planner, name))


class BeatRows:
    """A beat card's title: beside its buttons, or under them. ``fit`` is
    asked each time the card is given a width."""

    def __init__(self, card: Any, top: QHBoxLayout, rows: QVBoxLayout):
        self.card, self.top, self.rows = card, top, rows
        self.at = top.indexOf(card.title_input)
        self.under, self.spacing = False, top.spacing()
        self.gap = QWidget(card)                 # keeps the buttons at the right
        self.gap.setFixedHeight(1)
        self.gap.hide()
        top.insertWidget(self.at, self.gap, 1)

    def fit(self) -> None:
        under = self.card.width() < BESIDE
        if under == self.under:
            return
        self.under = under
        title = self.card.title_input
        if under:
            self.top.removeWidget(title)
            self.rows.insertWidget(1, title)
        else:
            self.rows.removeWidget(title)
            self.top.insertWidget(self.at, title, 1)
        self.gap.setVisible(under)
        self.top.setSpacing(2 if under else self.spacing)      # the buttons have their own padding
