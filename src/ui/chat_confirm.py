"""The chat's questions, asked in the chat (asked for 3 Dec).

The writer: "The prompt shows a pop-up box when making changes. Lets have
the confirmation occur in the chat." Before, a change that is asked first
(a delete, a merge, an overwrite of more than one field, any change after
a web page was read: checklist A.5 (a)) opened a message box. Now the
question goes under the reply, with two links:

    The chat wants to:
    • merge character “M.” into “Mara” (the first is removed)
    Make the changes · Leave them

Nothing is made until a link is followed. Following one says what was
done; a second click says it has been answered already. A question left
unanswered changes nothing. The links belong to the session that made
them: a chat opened again from its file shows the words, not the links.
"""

from __future__ import annotations

import html
from typing import Any, Callable, Dict, List, Optional

SCHEME = "confirm:"


def _pending(chat: Any) -> List[Dict[str, Any]]:
    if not hasattr(chat, "_confirms"):
        chat._confirms = []
    return chat._confirms


def _gone(chat: Any) -> bool:
    from PyQt6 import sip
    return isinstance(chat, sip.simplewrapper) and sip.isdeleted(chat)


def can_ask(chat: Any) -> bool:
    """A chat on screen that can show the question (not in a test with no
    application, nor once the window has gone)."""
    try:
        from PyQt6.QtWidgets import QApplication
        return (QApplication.instance() is not None and chat is not None
                and hasattr(chat, "chat_history") and not _gone(chat))
    except Exception:
        return False


def question_html(i: int, lead: str, words: List[str], yes: str, no: str) -> str:
    from src.ui import seen
    from src.ui.ui_kit import PALETTE
    items = "".join(f"<li>{html.escape(w)}</li>" for w in words)
    link = (f"color:{seen.read('primary', 'surface_soft', 'card')}; text-decoration:none; font-weight:600;")
    quiet = f"color:{PALETTE['ink_soft']}; text-decoration:none;"
    return (f"<div><p>{html.escape(lead)}</p><ul>{items}</ul>"
            f"<p><a style='{link}' href='{SCHEME}{i}:yes'>{html.escape(yes)}</a>"
            f" &nbsp;·&nbsp; <a style='{quiet}' href='{SCHEME}{i}:no'>{html.escape(no)}</a></p>"
            "</div>")


def offer(chat: Any, lead: str, words: List[str], on_yes: Callable[[], str],
          on_no: Optional[Callable[[], str]] = None, yes: str = "Make the changes",
          no: str = "Leave them") -> int:
    """Put the question under the chat's latest reply; returns its number."""
    pending = _pending(chat)
    pending.append({"yes": on_yes, "no": on_no, "done": False, "words": list(words)})
    i = len(pending) - 1
    from PyQt6.QtCore import QTimer
    text = question_html(i, lead, words, yes, no)

    def put():                                   # after the reply it belongs to
        try:
            if _gone(chat):
                return
            chat.chat_history.append(text)
        except Exception as e:                   # never let a slot raise (Qt aborts)
            print(f"[chat confirm] question: {e}")
    QTimer.singleShot(0, put)
    return i


def choices_html(i: int, lead: str, labels: List[str]) -> str:
    from src.ui import seen
    from src.ui.ui_kit import PALETTE
    link = (f"color:{seen.read('primary', 'surface_soft', 'card')}; text-decoration:none; font-weight:600;")
    quiet = f"color:{PALETTE['ink_soft']}; text-decoration:none;"
    links = " &nbsp;·&nbsp; ".join(
        f"<a style='{link if k == 0 else quiet}' href='{SCHEME}{i}:{k}'>{html.escape(w)}</a>"
        for k, w in enumerate(labels))
    lead_html = "".join(f"<p>{html.escape(x)}</p>" for x in lead.split("\n\n") if x.strip())
    return f"<div>{lead_html}<p>{links}</p></div>"


def choices(chat: Any, lead: str, options: List[tuple], *, now: bool = False) -> int:
    """Links for more than two choices (A.24): ``options`` are (label,
    fn returning the words for the chat). The first is the main one. One
    may be followed, once, as with :func:`offer`."""
    pending = _pending(chat)
    pending.append({"options": [fn for _w, fn in options], "done": False,
                    "words": [w for w, _fn in options]})
    i = len(pending) - 1
    text = choices_html(i, lead, [w for w, _fn in options])

    def put():
        try:
            if _gone(chat):
                return
            chat.chat_history.append(text)
        except Exception as e:                   # never let a slot raise (Qt aborts)
            print(f"[chat confirm] choices: {e}")
    if now:
        put()
    else:
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(0, put)
    return i


def choose(chat: Any, i: int, k: int) -> str:
    """Follow choice ``k`` of question ``i``; returns the words for the chat."""
    pending = _pending(chat)
    if not (0 <= i < len(pending)) or "options" not in pending[i]:
        return "That question is from an earlier session; nothing was changed."
    q = pending[i]
    if q["done"]:
        return "That has been answered already."
    if not (0 <= k < len(q["options"])):
        return ""
    q["done"] = True
    try:
        return q["options"][k]() or ""
    except Exception as e:
        return f"That could not be done: {e}. Nothing else was changed."


def answer(chat: Any, i: int, yes: bool) -> str:
    """Follow one of the links; returns the words for the chat."""
    pending = _pending(chat)
    if not (0 <= i < len(pending)):
        return "That question is from an earlier session; nothing was changed."
    q = pending[i]
    if q["done"]:
        return "That has been answered already."
    q["done"] = True
    fn = q["yes"] if yes else q["no"]
    if fn is None:
        return "Left as it was: nothing was changed."
    try:
        return fn() or ""
    except Exception as e:
        return f"That could not be done: {e}. Nothing else was changed."


def on_link(chat: Any, href: str) -> bool:
    if not href.startswith(SCHEME):
        return False
    try:
        idx, what = href[len(SCHEME):].split(":", 1)
        if what.isdigit():                       # A.24: one of several choices
            words = choose(chat, int(idx), int(what))
        else:
            words = answer(chat, int(idx), what == "yes")
    except ValueError:
        return True
    if words:
        chat.add_message("Assistant", words)
    return True
