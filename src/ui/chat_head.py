"""How much of the model's room a chat takes, and where it is said (LF.8;
docs/publishing/write_made_plain.md, *Chat's head*).

The count, "12,345 / 200,000", is a model's measure, so it is not in Chat's
head any more: More ▾ has it as a line that cannot be chosen (``add_room``),
as it is at that moment. The head shows it only when the chat is nearly full
(``chat_sessions.nearly_full``, the share at which the chat says so itself):
"Nearly full: 150,000 / 200,000", or "Nearly full" where the panel is narrow.

``chat.usage_label`` is the head's label, as before; its words are kept up to
date while it is not drawn. Shown only: nothing is stored.
"""

from __future__ import annotations

from typing import Any, Tuple

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtWidgets import QLabel, QSizePolicy, QWidgetAction

from src.ai import chat_sessions as cs
from src.ui import fonts, layout_words as words
from src.ui.ui_kit import PALETTE


class RoomLabel(QLabel):
    """The head's warning. It shortens before anything beside it is cut: its
    size hint is the full words, its least size the short ones."""

    def __init__(self, parent: Any = None):
        super().__init__(parent)
        self._full = self._short = ""
        self.setObjectName("chatUsage")
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.setStyleSheet(f"QLabel {{ background: transparent; color: {PALETTE['warning_ink']}; "
                           f"font-size: {fonts.px('button-small')}px; font-weight: 600; padding: 0 2px; }}")
        self.hide()

    def show_room(self, used: int, room: int) -> None:
        figures = cs.usage_words(used, room)
        near = cs.nearly_full(used, room)
        self._full = words.CHAT_NEARLY_FULL.format(figures=figures) if near else figures
        self._short = words.CHAT_NEARLY_FULL_SHORT if near else figures
        self.setToolTip(f"{self._full}\n\n{words.CHAT_ROOM_TIP}")
        self.updateGeometry()
        self._choose()
        self.setVisible(near)

    def full_text(self) -> str:
        return self._full

    def _width_of(self, text: str) -> int:
        self.ensurePolished()
        return self.fontMetrics().horizontalAdvance(text) + 10

    def sizeHint(self) -> QSize:                             # noqa: N802 (Qt)
        return QSize(self._width_of(self._full), super().sizeHint().height())

    def minimumSizeHint(self) -> QSize:                      # noqa: N802 (Qt)
        return QSize(self._width_of(self._short), super().minimumSizeHint().height())

    def _choose(self) -> None:
        drawn_narrow = self.isVisible() and self.width() < self._width_of(self._full)
        want = self._short if drawn_narrow else self._full
        if self.text() != want:
            self.setText(want)

    def resizeEvent(self, event) -> None:                    # noqa: N802 (Qt)
        super().resizeEvent(event)
        self._choose()

    def showEvent(self, event) -> None:                      # noqa: N802 (Qt)
        super().showEvent(event)
        self._choose()


def room_of(chat: Any) -> Tuple[int, int]:
    """(taken now, the model's whole room) for the chat on screen. A project's
    chats are asked only once they have been read: this reads nothing."""
    from src.ui import chat_sessions_ui as ui
    all_ = getattr(ui._host(chat), "_chats", None)
    c = all_.active if all_ is not None and all_.chats else None
    return (c.used if c is not None else 0), ((c.room if c is not None else 0) or ui._room_for_mode(chat))


def add_room(menu: Any, chat: Any) -> Any:
    """More ▾'s "Room used: …": a line to read, in the menu's own ink (a greyed
    entry is too pale to read in Light). One line, the chat's own
    (``chat.more_room``), so that filling the menu again deletes no label."""
    act = getattr(chat, "more_room", None)
    if act is None:
        label = QLabel()
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setToolTip(words.CHAT_ROOM_TIP)
        label.setStyleSheet(f"QLabel {{ background: transparent; color: {PALETTE['ink_soft']}; "
                            f"font-size: {fonts.px('hint')}px; padding: 6px 9px; }}")
        chat.more_room = act = QWidgetAction(chat)
        act.setDefaultWidget(label)
        act.setToolTip(words.CHAT_ROOM_TIP)
        act.setEnabled(False)
        act.setProperty("standsFor", chat.usage_label)
        act.setProperty(words.A_FIGURE, True)
        act.setData("line")                                  # as the chat's other entries (``chat_more``)
    text = words.CHAT_ROOM.format(figures=cs.usage_words(*room_of(chat)))
    act.setText(text)
    act.defaultWidget().setText(text)
    menu.addAction(act)
    return act
