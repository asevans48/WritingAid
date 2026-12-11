"""**✍ Write a draft** on Write's ribbon, next to 🔍 Analyze ▾ (A.61, 8 Dec).

The writer: "lets add a draft button to the write module which would do
the same thing as the chat. it should actually open the chat if it is not
open, and start the conversation to write the draft."

A click opens the side panel at Chat (``chat_side.show_chat``), puts the
request in the chat as the writer's ("Write a draft of chapter 7"), and
hands it to the drafting chat as if typed (``draft_chat.ask_for_draft``):
beat by beat when the plan has beats, A.24's talk when it has none, and
A.61's question first when the chapter has a draft already. It sits right
after 🔍 Analyze ▾ on the Review tab (the writer, 8 Dec: "the buttons place
should be next to the analyze button"), plain (one coloured button a
screen), with its words (no icon-only buttons). The call line is in ``write_ribbon._build``.
"""

from __future__ import annotations

from typing import Any

from src.ui.draft_choice import BUTTON, BUTTON_SHORT

TIP = ("Write a draft: opens the chat and writes a draft of this one with you, beat by beat "
       "from its plan. With a draft already there, it asks first whether to revise it, redo "
       "it (keeping the pieces you choose) or write a new one.")


def install(ce: Any, ribbon: Any) -> Any:
    """The button on ``ribbon``, right after 🔍 Analyze ▾."""
    from PyQt6.QtWidgets import QToolButton
    from PyQt6.QtCore import Qt
    from src.ui import write_ribbon as wr
    from src.ui.ui_kit import plain, short_label
    btn = QToolButton()
    btn.setText(BUTTON)
    btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
    btn.setToolTip(TIP)
    btn.setAccessibleName("Write a draft")
    btn.setAccessibleDescription(TIP)
    btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    plain(btn, 12, "3px 9px")
    short_label(btn, BUTTON_SHORT)
    btn.clicked.connect(lambda _=False, c=ce: start(c))
    analyze = getattr(ce, "analyze_btn", None)
    row = ribbon.rows[wr.REVIEW]
    at = row.indexOf(analyze) if analyze is not None else -1
    row.insertWidget(at + 1 if at >= 0 else row.count(), btn)   # right after Analyze ▾
    ce.write_draft_btn = btn
    return btn


def _window(ce: Any) -> Any:
    try:
        w = ce.window()
    except Exception:                                       # noqa: BLE001
        return None
    return w if hasattr(w, "_chat_worker") or hasattr(w, "current_project") else None


def start(ce: Any) -> bool:
    """Open the chat and ask it for a draft of ``ce``'s chapter."""
    from src.ui import chat_side, draft_chat
    mw = _window(ce)
    chapter = getattr(ce, "chapter", None)
    if mw is None or chapter is None:
        return False
    chat = chat_side.show_chat(ce)
    if chat is None:
        return False
    worker = getattr(mw, "_chat_worker", None)
    if worker is not None and worker.isRunning():
        chat.add_message("Assistant", "Please wait, I'm still thinking...")
        return False
    word, number = "chapter", getattr(chapter, "number", "")
    try:
        from src.models import project_kind as pk
        word = pk.word(getattr(mw, "current_project", None), "chapter")
    except Exception:                                       # noqa: BLE001
        pass
    chat.add_message("You", f"Write a draft of {word} {number}".strip() + ".")
    return draft_chat.ask_for_draft(mw, chapter)
