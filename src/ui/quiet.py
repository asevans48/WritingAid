"""Fewer standing words (piece E.9; docs/publishing/simple_layout.md, *Fewer
standing words*): a sentence that is always on screen moves to the tooltip of
the thing it explains. The labels are still built where they were.

* ``hint(me)``: "Right-click chapter for more options" heads the list's
  tooltip.
* ``status(ce, bottom)``: the status line is one quiet text, "67 words ·
  84,210 in all" (``StatusLine``), made of what the "Words:" and "Total:"
  labels say, so a timed kind has its minutes. With text selected, its count.
  A click opens the reading figures and the grammar line, and a click closes
  them (``KEY``, in the app's settings). ``count`` and ``total`` are the call
  lines that keep it current.
* ``plan(ce)``: the Planner's note shows while the part's plan is empty; it is
  the Planner tab's tooltip always.
* ``mode(chat)``: the two lines under the chat's Mode are its tooltip. The
  Interview's second line stays in view: it says whose words the answers are.

The daily target's link is ``write_frame.GoalFoot``'s. If one of these cannot
be set up, what it would have put away stays in view.
"""

from __future__ import annotations

import re
from typing import Any

from PyQt6.QtCore import Qt

from src.ui import fonts, layout_words as words, theme
from src.ui.ui_kit import ElidedLabel, text_style

KEY = "layout/status_open"
_WORDS = re.compile(r"^\s*Words:\s*([\d,]+)(.*)$", re.S)
_TOTAL = re.compile(r"^\s*Total:\s*([\d,]+)(?: words)?(.*)$", re.S)


def _gone(obj: Any) -> bool:
    if obj is None:
        return True
    try:
        from PyQt6 import sip
        return sip.isdeleted(obj)
    except Exception:
        return True


# ── The list's hint ────────────────────────────────────────────────────

def hint(me: Any) -> None:
    """``ManuscriptEditor``'s call line, once the list is built, and the
    tree's as it is made again: the words follow the kind."""
    try:
        label, tree = getattr(me, "hint_label", None), getattr(me, "manuscript_tree", None)
        if label is None or tree is None:        # still being built
            return
        if tree.property("ownTip") is None:
            tree.setProperty("ownTip", tree.toolTip())
        from src.models import project_kind as pk
        said = pk.say(getattr(me, "project", None), words.LIST_HINT)
        tree.setToolTip(f"{said}\n{tree.property('ownTip')}")
        label.setVisible(False)
    except Exception as e:                       # the line stays
        print(f"[quiet] hint: {e}")


# ── The status line ────────────────────────────────────────────────────

class TextControl(ElidedLabel):
    """Text that is a control: a click, Return or Space does ``work``. Cut
    short, its tooltip has the whole of it first."""

    def __init__(self, name: str, work: Any, text: str = ""):
        super().__init__(text, least_chars=18, text_in_tip=True)
        self.work = work
        self.setObjectName(name)
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setProperty("kind_words_skip", True)
        look = (f"color: {theme.color('text')}; {fonts.css('metric')}" if theme.is_nocturne()
                else text_style("ink_soft", 11))
        self.setStyleSheet(f"QLabel {{ {look} border: 1px solid transparent; border-radius: 3px;"
                           f" padding: 1px 3px; }} QLabel:hover {{ text-decoration: underline; }}"
                           f" QLabel:focus {{ border-color: {theme.color('primary')}; }}")

    def mouseReleaseEvent(self, event) -> None:                 # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.work()
        event.accept()

    def keyPressEvent(self, event) -> None:                     # noqa: N802
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.work()
        else:
            super().keyPressEvent(event)


class StatusLine(TextControl):
    """The counts; a press opens and closes the reading figures."""

    def __init__(self, ce: Any):
        super().__init__("statusLine", lambda: toggle(ce))
        self.ce = ce


def is_open() -> bool:
    from src.ui import ui_kit
    return str(ui_kit._settings().value(KEY) or "") == "1"


def status(ce: Any, bottom: Any) -> None:
    """The call line where the chapter editor's bottom row is taken over
    (``write_ribbon``): ``bottom`` is that row."""
    try:
        line = StatusLine(ce)
        bottom.insertWidget(bottom.indexOf(ce.word_count_label), line)
        ce.word_count_label.setVisible(False)
        # What is said by the line, or opened by it, is within reach there.
        for label in (ce.word_count_label, ce.readability_label, ce.grammar_status_label):
            label.setProperty("openedBy", line)
        ce.status_line = line
        ce.editor.selectionChanged.connect(lambda: _selected(ce))
        _open(ce)
        count(ce)
    except Exception as e:                       # the line as it was
        ce.status_line = None
        for label in (ce.word_count_label, ce.readability_label, ce.grammar_status_label):
            label.setVisible(True)
        print(f"[quiet] status line: {e}")


def _open(ce: Any) -> None:
    on = is_open()
    for label in (ce.readability_label, ce.grammar_status_label):
        label.setVisible(on)
    ce.status_line.setToolTip(words.STATUS_HIDE if on else words.STATUS_SHOW)
    ce.status_line.setAccessibleDescription(words.STATUS_HIDE if on else words.STATUS_SHOW)


def toggle(ce: Any) -> None:
    try:
        from src.ui import ui_kit
        ui_kit._settings().setValue(KEY, "" if is_open() else "1")
        _open(ce)
    except Exception as e:                       # never escape Qt's call
        print(f"[quiet] status line: {e}")


def _selected(ce: Any) -> None:
    try:
        now = ce.editor.textCursor().hasSelection()
        if now or getattr(ce.status_line, "chosen", False):
            count(ce)
        ce.status_line.chosen = now
    except (RuntimeError, AttributeError):       # going, with its editor
        pass


def count(ce: Any) -> None:
    """The line said again, from what the two labels say."""
    line = getattr(ce, "status_line", None)
    if _gone(line):
        return
    try:
        cursor = ce.editor.textCursor()
        if cursor.hasSelection():
            n = len(cursor.selectedText().split())
            part = words.STATUS_CHOSEN.format(n=f"{n:,}", words="word" if n == 1 else "words")
        else:
            said = ce.word_count_label.text()
            m = _WORDS.match(said)
            n = int(m.group(1).replace(",", "")) if m else 0
            part = f"{n:,} word{'' if n == 1 else 's'}{m.group(2)}" if m else said
        said = getattr(ce, "_total_said", "")
        m = _TOTAL.match(said)
        all_of_it = words.STATUS_ALL.format(n=m.group(1), more=m.group(2)) if m else said
        text = " · ".join(x for x in (part, all_of_it) if x)
        line.setText(text)
        line.setAccessibleName(text)
    except Exception as e:                       # a label never breaks typing
        print(f"[quiet] count: {e}")


def total(me: Any) -> None:
    """"Total:" has been said again: the open part's line has it. The label
    itself shows in the top row only, with no part open."""
    ce = getattr(me, "_ribbon_host", None)
    if _gone(ce) or _gone(getattr(ce, "status_line", None)):
        return
    ce._total_said = me.total_word_count_label.text()
    me.total_word_count_label.setProperty("openedBy", ce.status_line)
    me.total_word_count_label.setVisible(False)
    count(ce)


# ── The Planner's note ─────────────────────────────────────────────────

def _something(value: Any) -> bool:
    if isinstance(value, dict):
        return any(_something(v) for k, v in value.items() if k not in ("id", "name", "status"))
    if isinstance(value, (list, tuple)):
        return any(_something(v) for v in value)
    return isinstance(value, str) and bool(value.strip())


def plan_is_empty(planner: Any) -> bool:
    """Nothing the writer, or a model, put in the plan. A notes' subject with
    nothing under it is nothing yet; an event or a task is something."""
    data = planner.get_planning_data()
    if data.get("events") or data.get("todos"):
        return False
    return not any(_something(v) for v in data.values())


def plan(ce: Any) -> None:
    """``ChapterEditor``'s call line, once the Planner's tab is there."""
    try:
        planner, tabs = ce.planner_widget, ce.right_panel
        note = planner.info_label
        tabs.setTabToolTip(tabs.indexOf(planner), note.text())

        def look() -> None:
            if not _gone(note) and note.isHidden() == plan_is_empty(planner):
                note.setVisible(note.isHidden())
        planner.plan_changed.connect(look)
        planner.note_again = look                # ``set_planning_data`` says nothing itself
        look()
    except Exception as e:                       # the note stays
        print(f"[quiet] planner: {e}")


# ── The chat's mode ────────────────────────────────────────────────────

def mode(chat: Any) -> None:
    """``ChatWidget``'s call line, as it is built and at each change of mode."""
    try:
        from src.ui.chat_widget import CHAT_MODE_INFO, ChatMode
        from src.ui.layout_words import WAS
        say = _say()
        info = CHAT_MODE_INFO[chat._current_mode]
        def tip(of: dict) -> str:                # LF.8: the name it had is at its head
            was = WAS.format(name=of["was"])
            return say(f"{was}\n{of['subtitle']}\n{of['description']}")
        chat.mode_combo.setToolTip(tip(info))
        for i in range(chat.mode_combo.count()):
            each = CHAT_MODE_INFO[ChatMode(chat.mode_combo.itemData(i))]
            chat.mode_combo.setItemData(i, tip(each), Qt.ItemDataRole.ToolTipRole)
        chat.subtitle.setVisible(False)
        chat.mode_description.setVisible(chat._current_mode == ChatMode.INTERVIEW)
    except Exception as e:                       # the lines stay
        print(f"[quiet] chat mode: {e}")


def _say():
    from src.models import project_kind as pk
    return lambda text: pk.say(None, text)
