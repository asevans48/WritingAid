"""The chat's More ▾ (E.5; docs/publishing/simple_layout.md, *One panel*).

In view the chat has its chats' chooser, Help with, the box, **Send**, 🎤 and one
**More ▾**. Its other buttons are built as they always were and stay alive
under their names on the ``ChatWidget``; ``dress`` puts them in a box that is
never drawn (``chat.more_kept``), so code that shows, hides, renames or turns
one off works unchanged, and what it asked for can still be read from the
button itself. More ▾ is read from them each time it opens
(``write_line._button_entry``): an entry has its button's tooltip and is on
when the button is; choosing it clicks the button. A button the chat has
hidden (📌 Remember in an interview) has no entry.

If the menu cannot be made, nothing is put away and the buttons are drawn as
before E.5.
"""

from __future__ import annotations

from typing import Any, List, Optional

from src.ui import layout_words as words

#: LF.8: the line that says how much room is used (``chat_head``).
ROOM = "room"
#: Put away with no entry: "Clear" did what "New chat" does (LF.8). What it
#: calls, ``ChatWidget._clear_conversation``, works as before.
NO_ENTRY = ("clear_btn",)
#: The entries, in order; None is a line. Prompt height's three are ``HEIGHT``.
ENTRIES = ("new_chat_btn", "delete_chat_btn", "compact_btn", ROOM, None,
           "add_event_btn", "remember_btn", "preview_btn", None)
HEIGHT = ("input_grow_btn", "input_shrink_btn", "input_size_reset_btn")


def _buttons() -> List[str]:
    return [name for name in ENTRIES if name not in (None, ROOM)] + list(NO_ENTRY) + list(HEIGHT)


def dress(chat: Any) -> Optional[Any]:
    """``ChatWidget``'s call line, after it is built. The More ▾ button, or
    None when the chat stays as it was."""
    from PyQt6.QtWidgets import QHBoxLayout, QWidget
    from src.ui import write_line
    more = None
    try:
        more = write_line.menu_button(chat.header_frame, words.MORE, words.CHAT_MORE_TIP)
        more.setObjectName("chatMore")
        more.menu().aboutToShow.connect(lambda: write_line._quiet(fill, chat))
        chat.more_height = more.menu().addMenu(words.PROMPT_HEIGHT)
        chat.more_height.setToolTipsVisible(True)
        chat.more_btn = more
        fill(chat)
        kept = [getattr(chat, name) for name in _buttons()]
        row = _row_of(chat.content_widget.layout(), chat.input_size_label)
        kept += [w for w in write_line._widgets(row)
                 if write_line._addr(w) not in {write_line._addr(b) for b in kept}]
    except Exception as e:                         # noqa: BLE001 the buttons stay in view
        print(f"[chat more] not available: {e}")
        chat.more_btn = None
        if more is not None:
            more.hide()
            more.deleteLater()
        return None
    chat.more_kept = box = QWidget(chat)           # hidden itself: each button's own "shown" is kept
    box.hide()
    lay = QHBoxLayout(box)
    for w in kept:
        lay.addWidget(w)                           # out of its row, and still the chat's
    chat.header_frame.layout().addWidget(more)
    return more


def _row_of(layout: Any, widget: Any) -> Any:
    """The layout inside ``layout`` that holds ``widget`` (Prompt height's row)."""
    if layout.indexOf(widget) >= 0:
        return layout
    for i in range(layout.count()):
        inner = layout.itemAt(i).layout()
        found = _row_of(inner, widget) if inner is not None else None
        if found is not None:
            return found
    return None


def _add(menu: Any, chat: Any, name: str) -> None:
    from src.ui import write_line
    btn = getattr(chat, name)
    if write_line._gone(btn) or write_line._put_away(btn):
        return
    act = write_line._button_entry(None, menu, btn)
    act.setText(words.CHAT_MORE.get(btn.text(), btn.text()))
    act.setData("line")                            # its words are the kind's already (kind_words)


def fill(chat: Any) -> None:
    """More ▾ as the chat's buttons are now."""
    from src.ui import chat_head
    menu, height = chat.more_btn.menu(), chat.more_height
    menu.clear()
    for name in ENTRIES:
        if name is None:
            menu.addSeparator()
        elif name == ROOM:
            chat_head.add_room(menu, chat)
        else:
            _add(menu, chat, name)
    height.clear()
    for name in HEIGHT:
        _add(height, chat, name)
    act = menu.addMenu(height)
    act.setText(f"{words.PROMPT_HEIGHT} · {chat.input_size_label.text()}")
    act.setData("line")
