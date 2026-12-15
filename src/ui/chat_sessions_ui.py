"""The chat's list of chats, its New, Delete and Compact, and the green
context figure (asked for 3 Dec; the data is in ``src/ai/chat_sessions.py``).

On the chat panel:

* the header shows the active chat's context in small green text,
  "12,345 / 200,000": the tokens the chat takes now (its last request and
  reply) over the model's whole context, as a ratio;
* a row under it: the chats (newest first; the active one shown), **New**,
  **Delete** and **Compact**. Delete asks in the chat first (rule 15).
  **Clear**, the older way in, now starts a new chat and keeps the old one
  in the list, so nothing is lost.

After each reply (:func:`after_reply`) the chat is saved beside the project
and, near three quarters of the model's context, compacted by itself; a chat
compacted three times, or still too big after compacting, continues in a new
chat that starts from its summary. The earlier chat stays in the list.

Compacting runs in the background with the General task's model (as the
chat's own compaction does); with no model the earliest messages are left
out of what the model is sent instead. The screen keeps every message.
"""

from __future__ import annotations

import html
from typing import Any, Dict, List, Optional

from src.ai import chat_sessions as cs

_TASK_OF_MODE = {"writer": "rephrase", "chapter_focus": "plot", "plot": "plot"}


# ── The panel's parts ─────────────────────────────────────────────────────

def install(chat: Any, header_layout: Any, layout: Any) -> None:
    """The green figure in the header and the row of chats under it."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QSizePolicy
    from src.ui.ui_kit import PALETTE, plain
    chat._shown = []
    chat.usage_label = QLabel("")
    chat.usage_label.setObjectName("chatUsage")
    chat.usage_label.setStyleSheet(f"QLabel {{ background: transparent; color: {PALETTE['success']}; "
                                   "font-size: 10px; padding: 0 2px; }}")
    chat.usage_label.setToolTip(
        "This chat's context: the tokens it takes now (its last request and reply) over "
        "the model's whole context (Settings ▸ Models). Near three quarters the chat is "
        "compacted by itself.")
    header_layout.insertWidget(1, chat.usage_label)

    row = QHBoxLayout()
    row.setSpacing(4)
    chat.chats_combo = QComboBox()
    chat.chats_combo.setToolTip("Your chats with this project, newest first. Choose one to "
                                "go back to it.")
    chat.chats_combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
    chat.chats_combo.setMinimumContentsLength(8)
    chat.chats_combo.setSizeAdjustPolicy(
        QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    from src.ui.styles import T
    chat.chats_combo.setStyleSheet(
        f"QComboBox {{ padding: 2px 6px; font-size: 11px; border-radius: 4px; "
        f"border: 1px solid {PALETTE['border_strong']}; background-color: {T['field']}; }}"
        "QComboBox::drop-down { border: none; padding-right: 4px; }")
    chat.chats_combo.addItem("New chat", "")      # until the project's chats are read
    chat.usage_label.setText(cs.usage_words(0, _room_for_mode(chat)))
    chat.chats_combo.activated.connect(lambda i: _host_do(chat, switch_to,
                                                          chat.chats_combo.itemData(i)))
    row.addWidget(chat.chats_combo, 1)
    for attr, words, tip, fn in (
            ("new_chat_btn", "New", "New chat: start a conversation afresh. This one stays "
             "in the list.", new_chat),
            ("delete_chat_btn", "Delete", "Delete chat: remove this conversation from the "
             "list and its file. Asked in the chat first.", ask_delete),
            ("compact_btn", "Compact", "Compact chat: summarise the earlier messages for "
             "the model, to make room. The screen keeps every message.", compact_now)):
        b = QPushButton(words)
        b.setToolTip(tip)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        plain(b, 11, "2px 8px")
        b.clicked.connect(lambda _=False, f=fn: _host_do(chat, f))
        setattr(chat, attr, b)
        row.addWidget(b)
    from src.ui import look_over; look_over.install_link(chat, row)   # T.1c: Look over replies (n), hidden until one waits
    layout.addLayout(row)


def _host(chat: Any) -> Any:
    host = getattr(chat, "_sessions_host", None)
    if host is not None:
        return host
    w = chat.window() if hasattr(chat, "window") else None
    return w if w is not None and hasattr(w, "_chat_history") else None


def _host_do(chat: Any, fn, *args) -> None:
    mw = _host(chat)
    if mw is None:
        return
    try:
        fn(mw, *args)
    except Exception as e:                       # never let a slot raise (Qt aborts)
        print(f"[chats] {getattr(fn, '__name__', fn)}: {e}")


# ── The chats of the open project ─────────────────────────────────────────

def chats(mw: Any) -> cs.Chats:
    got = getattr(mw, "_chats", None)
    if got is None:
        project = getattr(mw, "current_project", None)
        got = mw._chats = cs.Chats(getattr(project, "project_path", "") or "")
        _live(mw)
    return got


def _live(mw: Any) -> Dict[str, Dict[str, Any]]:
    """This session's own copy of each chat's screen (its links still work)."""
    if not hasattr(mw, "_chat_live"):
        mw._chat_live = {}
    return mw._chat_live


def attach(mw: Any) -> None:
    """A project was opened: its chats, the last one shown."""
    chat = getattr(mw, "chat_widget", None)
    if chat is None:
        return
    chat._sessions_host = mw
    project = getattr(mw, "current_project", None)
    path = getattr(project, "project_path", "") or ""
    prev = getattr(mw, "_chats", None)
    if prev is not None:
        if path and prev.path == cs.path_for(path):
            refresh(mw)                          # the same project drawn again: as it is
            return
        keep_active(mw)                          # the project before: kept first
        save(mw)
    mw._chats = cs.Chats(path)
    mw._chat_live = {}
    show(mw, mw._chats.active)
    if mw._chats.unreadable:
        note(chat, f"Your saved chats could not be read ({mw._chats.unreadable}). They are "
                   "left as they are, and this session's chats are not saved.", keep=False)


def keep_active(mw: Any) -> cs.Chat:
    """The screen and the model's turns written into the active chat."""
    c = chats(mw).active
    chat = getattr(mw, "chat_widget", None)
    c.turns = list(getattr(mw, "_chat_history", []) or [])
    if chat is not None:
        c.shown = list(getattr(chat, "_shown", []) or [])
        try:
            _live(mw)[c.id] = {"html": chat.chat_history.toHtml(),
                               "conv": list(getattr(chat, "_current_conversation", []) or [])}
        except Exception:
            pass
    return c


def show(mw: Any, c: cs.Chat) -> None:
    """Put a chat on the screen and in the model's memory."""
    chat = getattr(mw, "chat_widget", None)
    mw._chat_history = list(c.turns)
    try:
        from src.ai import chat_fit
        chat_fit.forget("assistant")             # its kept summary was for the other chat
    except Exception:
        pass
    if chat is None:
        return
    chat.chat_history.clear()
    chat._current_conversation = []
    chat.rating_widget.setVisible(False)
    live = _live(mw).get(c.id)
    if live:
        chat.chat_history.setHtml(live["html"])
        chat._current_conversation = list(live["conv"])
    else:
        _redraw(chat, c)
    chat._shown = list(c.shown)
    if hasattr(chat, "add_event_btn"):
        chat.add_event_btn.setVisible(any(m.get("sender") != "You" and m.get("sender") != "note"
                                          for m in c.shown))
    refresh(mw)


#: The "while it thinks" lines the chat shows before a reply; not the chat's words.
PLACEHOLDERS = {"Thinking...", "Writing...", "Analyzing chapter..."}


def is_placeholder(sender: str, text: str) -> bool:
    return sender != "You" and (text or "").strip() in PLACEHOLDERS


def _redraw(chat: Any, c: cs.Chat) -> None:
    """A chat from the file: its words, without the earlier session's links."""
    c.shown = [m for m in c.shown if not is_placeholder(m.get("sender", ""), m.get("text", ""))]
    for m in c.shown:
        if m.get("sender") == "note":
            note(chat, m.get("text", ""), keep=False)
        else:
            chat.add_message(m.get("sender") or "Assistant", m.get("text", ""))
    chat._current_conversation = [t for t in c.turns if t.get("role") in ("user", "assistant")]
    chat.rating_widget.setVisible(False)


def note(chat: Any, text: str, keep: bool = True) -> None:
    """A small grey line in the chat (kept with the chat unless ``keep`` is False)."""
    from src.ui.ui_kit import PALETTE
    try:
        chat.chat_history.append(f"<p style='color:{PALETTE['ink_faint']}; font-size:11px;'>"
                                 f"{html.escape(text)}</p>")
    except Exception as e:
        print(f"[chats] note: {e}")
        return
    if keep:
        if not hasattr(chat, "_shown"):
            chat._shown = []
        chat._shown.append({"sender": "note", "text": text})


def refresh(mw: Any) -> None:
    """The list and the green figure, from the chats."""
    chat = getattr(mw, "chat_widget", None)
    if chat is None or not hasattr(chat, "chats_combo"):
        return
    all_ = chats(mw)
    combo = chat.chats_combo
    combo.blockSignals(True)
    combo.clear()
    for c in all_.ordered():
        n = sum(1 for m in c.shown if m.get("sender") == "You")
        combo.addItem(c.label(), c.id)
        combo.setItemData(combo.count() - 1,
                          f"{c.label()}\nStarted {c.created}; last {c.updated}; "
                          f"{n} message{'s' if n != 1 else ''} from you",
                          3)                     # Qt.ItemDataRole.ToolTipRole
    i = combo.findData(all_.active_id)
    combo.setCurrentIndex(max(0, i))
    combo.blockSignals(False)
    c = all_.active
    room = c.room or _room_for_mode(chat)
    chat.usage_label.setText(cs.usage_words(c.used, room))
    from src.ui import look_over; look_over.update_link(mw)   # T.1c: the count waiting, only while tuning is on


def _room_for_mode(chat: Any) -> int:
    try:
        from src.ai import context_budget as cb
        mode = chat.get_current_mode() if hasattr(chat, "get_current_mode") else "general"
        from src.ai import chat_short                # X.13: the Worldbuilding model's, when set
        return cb.task_context(chat_short.chat_task(mode) if mode == "worldbuilding"
                               else _TASK_OF_MODE.get(mode, "general"))
    except Exception:
        return 0


def save(mw: Any) -> None:
    try:
        chats(mw).save()
    except Exception as e:                       # the chat goes on; the file is untouched
        print(f"[chats] not saved: {e}")


def saved(mw: Any, file_path: str) -> None:
    """The project was saved (perhaps under a new name): its chats too."""
    all_ = chats(mw)
    all_.moved_to(file_path)
    keep_active(mw)
    save(mw)


# ── New, switch, delete ───────────────────────────────────────────────────

def new_chat(mw: Any) -> cs.Chat:
    keep_active(mw)
    c = chats(mw).new()
    show(mw, c)
    save(mw)
    return c


def switch_to(mw: Any, chat_id: str) -> None:
    all_ = chats(mw)
    if not chat_id or chat_id == all_.active_id or all_.get(chat_id) is None:
        refresh(mw)
        return
    keep_active(mw)
    all_.active_id = chat_id
    show(mw, all_.active)
    save(mw)


def ask_delete(mw: Any) -> None:
    """Delete the active chat, after asking in the chat (rule 15)."""
    chat = getattr(mw, "chat_widget", None)
    c = keep_active(mw)
    if c.empty:
        if len(chats(mw).chats) > 1:
            delete(mw, c.id)
        return
    n = sum(1 for m in c.shown if m.get("sender") in ("You", "Assistant"))
    from src.ui import chat_confirm
    if not chat_confirm.can_ask(chat):
        return
    chat_confirm.offer(chat, "Delete this chat? It is removed from the list and from its file; "
                             "this cannot be undone.",
                       [f"“{c.label()}”, {n} message{'s' if n != 1 else ''}"],
                       lambda cid=c.id: delete(mw, cid),
                       lambda: "Kept.", yes="Delete", no="Keep it")


def delete(mw: Any, chat_id: str) -> str:
    all_ = chats(mw)
    gone = all_.get(chat_id)
    if gone is None:
        return "That chat has gone already."
    if chat_id == all_.active_id:
        keep_active(mw)
    _live(mw).pop(chat_id, None)
    now = all_.delete(chat_id)
    show(mw, now)
    save(mw)
    try:
        mw.statusBar().showMessage(f"Deleted the chat “{gone.label()}”.", 5000)
    except Exception:
        pass
    return ""                                    # the screen now shows another chat


# ── After a reply: the figure, saving, compacting ─────────────────────────

def after_reply(mw: Any, response: str = "") -> None:
    """Called once a reply is on screen."""
    chat = getattr(mw, "chat_widget", None)
    if chat is None or not hasattr(chat, "usage_label"):
        return
    all_ = chats(mw)
    c = keep_active(mw)
    first = next((m.get("text", "") for m in c.shown if m.get("sender") == "You"), "")
    all_.touch(c, first)
    worker = getattr(mw, "_chat_worker", None)
    usage = getattr(worker, "usage", None)
    if usage and usage[1]:
        from src.ai import context_budget as cb
        c.used = usage[0] + cb.estimate(response or "")
        c.room = usage[1]
    refresh(mw)
    save(mw)
    need = cs.after_reply(c)
    if need == "compact":
        note(chat, f"This chat is near the model's limit ({cs.usage_words(c.used, c.room)}), "
                   "so its earlier messages are being summarised for the model.")
        compact_now(mw, auto=True)
    elif need == "new":
        continue_in_new(mw, c)
    elif cs.wants_asking(c):                                 # 6 Dec: offered first, by pop-up
        asked = getattr(mw, "_compact_asked", None)
        if asked is None:
            asked = mw._compact_asked = set()
        if (c.id, c.compactions) not in asked:
            asked.add((c.id, c.compactions))
            ASK(mw, c)


def _ask_box(mw: Any, c: cs.Chat) -> None:
    """The pop-up: **Compact now · Not now**. Not modal, so the chat goes
    on; at three quarters the chat still compacts by itself."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QApplication, QMessageBox
    if QApplication.instance() is None:
        return
    try:
        from PyQt6 import sip
        if sip.isdeleted(mw):
            return
    except Exception:                                       # noqa: BLE001
        return
    box = QMessageBox(mw)
    box.setWindowTitle("This chat is getting long")
    box.setText(f"This chat now takes {cs.usage_words(c.used, c.room)} of the model's room. "
                "Compact it now?")
    box.setInformativeText("Its earlier messages are summarised for the model; every message "
                           "stays on screen. At three quarters it is compacted by itself.")
    now = box.addButton("Compact now", QMessageBox.ButtonRole.AcceptRole)
    box.addButton("Not now", QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(now)

    def chosen(button: Any) -> None:
        if button is now:
            compact_now(mw)
    box.buttonClicked.connect(chosen)
    box.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
    box.open()


#: The pop-up (a test gives its own).
ASK = _ask_box


def continue_in_new(mw: Any, old: cs.Chat) -> cs.Chat:
    keep_active(mw)
    all_ = chats(mw)
    start = cs.summary_of(old.turns)
    title = f"{old.label()} (continued)"
    c = cs.Chat(title=title, turns=start, continued_from=old.id)
    all_.chats.append(c)
    all_.active_id = c.id
    fixed = max(0, old.used - cs.tokens_of(old.turns))
    c.room, c.used = old.room, fixed + cs.tokens_of(start)
    show(mw, c)
    note(mw.chat_widget, f"Continued from “{old.label()}”, which was near the model's limit. "
                         "This chat starts from its summary; the earlier one is in the list.")
    save(mw)
    return c


def _summariser():
    from src.ai import task_model, default_models
    client = task_model.for_task("general", default_models.standard)
    if client is None:
        return None

    def ask(prompt: str) -> str:
        from src.ai import compact_fit   # X.11: in rounds when one request would not fit
        return compact_fit.summarise(client, prompt,
                                     "You summarise conversations. Be concise and specific. "
                                     "Use names and details.",
                                     500, temperature=0.2, task_type="chat_compaction")
    return ask


def compact_now(mw: Any, auto: bool = False) -> None:
    """Compact the active chat in the background."""
    chat = getattr(mw, "chat_widget", None)
    c = keep_active(mw)
    if len([t for t in c.turns if t.get("role") in ("user", "assistant")]) <= cs.KEEP_RECENT:
        if chat is not None and not auto:
            note(chat, "Nothing to compact yet: this chat is short.", keep=False)
        return
    if getattr(mw, "_compacting", None) is not None:
        return
    from PyQt6.QtCore import QThread, pyqtSignal

    class _Compact(QThread):
        done = pyqtSignal(object, int, str)

        def __init__(self, turns):
            super().__init__()
            self.turns = turns

        def run(self):
            try:
                summarise = _summariser()
            except Exception as e:
                print(f"[chats] no summariser: {e}")
                summarise = None
            out, n, how = cs.compact(self.turns, summarise)
            self.done.emit(out, n, how)

    turns = list(c.turns)
    w = _Compact(turns)
    mw._compacting = w
    if chat is not None and hasattr(chat, "compact_btn"):
        chat.compact_btn.setEnabled(False)
        chat.compact_btn.setText("Compacting…")
    w.done.connect(lambda out, n, how, cid=c.id, before=turns:
                   _compacted(mw, cid, before, out, n, how))
    w.finished.connect(w.deleteLater)
    w.start()


def _compacted(mw: Any, chat_id: str, before: List[Dict[str, Any]],
               out: List[Dict[str, Any]], n: int, how: str) -> None:
    mw._compacting = None
    from PyQt6 import sip
    chat = getattr(mw, "chat_widget", None)
    if chat is None or sip.isdeleted(chat):
        return                                   # the window has gone (rule 15: nothing lands)
    try:
        chat.compact_btn.setEnabled(True)
        chat.compact_btn.setText("Compact")
    except Exception:
        pass
    all_ = chats(mw)
    c = all_.get(chat_id)
    if c is None:
        return                                   # deleted meanwhile
    active = chat_id == all_.active_id
    if active:
        keep_active(mw)
    if not n:
        if active:
            note(chat, "Nothing to compact: the earlier messages are already summarised.",
                 keep=False)
        return
    if c.turns[:len(before)] != before:          # changed meanwhile (cleared, shortened): leave it
        return
    added = c.turns[len(before):]                # messages that came while it ran
    fixed = max(0, c.used - cs.tokens_of(before))
    c.turns = list(out) + list(added)
    c.compactions += 1
    if c.room:
        c.used = fixed + cs.tokens_of(c.turns)
    if active:
        mw._chat_history = list(c.turns)
        how_words = ("summarised for the model" if how == "summarised"
                     else "left out of what the model is sent (no model to summarise them)")
        note(chat, f"Compacted: {n} earlier messages are {how_words}; they are still shown "
                   f"here. Now {cs.usage_words(c.used, c.room or _room_for_mode(chat))}.")
        keep_active(mw)
    refresh(mw)
    save(mw)
    if active and cs.too_big_after(c):
        continue_in_new(mw, c)


def stop(mw: Any) -> None:
    """The window is closing: wait for a compaction still running."""
    w = getattr(mw, "_compacting", None)
    if w is not None:
        try:
            w.wait(5000)
        except Exception:
            pass
