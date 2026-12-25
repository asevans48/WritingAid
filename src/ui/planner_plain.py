"""The Planner made plain (LF.7; docs/publishing/write_made_plain.md).

Write's side panel ▸ Planner ▸ Events, top to bottom:

* one line, **"What happens in this chapter, in order."**, and the list of
  events (the beat cards, ``planner_outline``);
* **"+ Add an event"**, the Planner's one coloured button; beside it the one
  button that makes the list for the writer: **"Outline from the text"** once
  the chapter has words, **"Suggest an outline"** until then; and
  **"More ▾"** with the rest (``ENTRIES``);
* **"The arc"**, a section: the picture, open while there are events.

At the Planner's foot, under all five tabs, is **"Ask about this plan"**, its
own conversation. It opens by itself when a button writes an answer or a line
of progress there (``show_ask``), so the answer is seen.

**More ▾ is filled as it opens.** Each entry presses the Planner's own button,
which is there but not drawn, so an entry does what the button did and cannot
be chosen when the button could not.

**With no model** "Outline from the text" makes an event of each part of the
text; the others say what they need. The host answers a request it has no
model for with a page about choosing one: ``answer`` takes that as no answer,
and ``why`` gives the words to show instead.

Which sections are open is not stored, and nothing here changes what is.
"""

from __future__ import annotations

from typing import Any, Callable, Optional

from PyQt6.QtCore import QEvent, QObject
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import (QFrame, QLabel, QPushButton, QScrollArea, QSizePolicy, QTabWidget,
                             QVBoxLayout, QWidget)

from src.models import project_kind
from src.ui import kind_words, notify, planner_empty, planner_fit, planner_outline, ui_kit
from src.ui.soon import soon
from src.ui.styles import T

LINE = "What happens in this chapter, in order."
FROM_TEXT, SUGGEST = "Outline from the text", "Suggest an outline"
MORE = "More"
MORE_TIP = "More: put the events in order, edit them as text, compare them with the chapter, or clear them."
IN_ORDER, COMPARE, CLEAR = "Put in order", "Compare with the chapter", "Clear all events…"
PAD = "4px 7px"         # the row's buttons: whole words, side by side, in a panel 300 px wide
THE_ARC, ASK = "The arc", "Ask about this plan"
NEEDS_A_MODEL = "This needs a model: choose one in Settings."
ALREADY = "The events are already in the order of the arc."
#: More ▾'s entries, by the button each presses (None: a line).
ENTRIES = ("reorder_events_btn", "mode_btn", "check_plan_btn", None, "clear_events_btn")
#: How the host's words begin when no model answered (``manuscript_editor``).
NO_MODEL = "No local model configured"
FAILED = (NO_MODEL, "Local model error:", "Model '")


def _quiet(work: Callable, *args: Any) -> None:
    try:
        work(*args)
    except Exception as e:                                 # noqa: BLE001 never escape a slot
        print(f"[planner] {e}")


# ── The sections ───────────────────────────────────────────────────────

class Section(ui_kit.CollapsibleSection):
    """The app's section, in a holder that lays it out itself (the shared one
    resizes its holder, which here is a whole tab)."""

    def __init__(self, title: str, key: str, is_open: bool, moved: Optional[Callable] = None):
        super().__init__(title, key)
        self.moved = moved
        self.set_open(is_open)

    def _show_body(self, is_open: bool) -> None:
        self.body.setVisible(is_open)
        self._label()
        self.updateGeometry()
        if self.moved is not None:
            self.moved(is_open)


# ── The Events tab ─────────────────────────────────────────────────────

def events_tab(planner: Any, arc: QWidget) -> QWidget:
    """The call line in ``ChapterPlannerWidget._init_ui``."""
    page = QWidget()
    column = QVBoxLayout(page)
    column.setSpacing(ui_kit.GAP)
    planner.events_line = line = kind_words.app_text(QLabel(LINE))
    line.setWordWrap(True)
    line.setStyleSheet(ui_kit.text_style("text-body-strong", 12))
    column.addWidget(line)
    column.addWidget(_rows(planner))
    planner_outline.install(planner, column, planner.events_scroll)
    column.addLayout(_buttons(planner, page))
    planner.arc_section = Section(THE_ARC, "arc", False)
    planner.arc_section.body_layout.addWidget(arc)
    planner._had_events = False
    column.addWidget(planner.arc_section)
    return page


def _rows(planner: Any) -> QScrollArea:
    """The Planner's own rows, its record of the events (D.17: not drawn)."""
    planner.events_scroll = scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    planner.events_container = QWidget()
    planner.events_list_layout = QVBoxLayout(planner.events_container)
    planner.events_list_layout.setSpacing(2)
    scroll.setWidget(planner.events_container)
    return scroll


def _buttons(planner: Any, page: QWidget) -> planner_fit.Row:
    row = planner_fit.Row()
    row.setSpacing(4)

    def button(words: str, tip: str, work: Callable) -> QPushButton:
        btn = ui_kit.plain(QPushButton(words, page), 11, PAD)
        btn.setToolTip(tip)
        btn.clicked.connect(lambda _checked=False: _quiet(work))
        return btn

    planner.add_event_btn = add = ui_kit.main_button(planner_empty.ADD, page, pad=PAD, size=11)
    add.setStyleSheet(add.styleSheet() + f"QPushButton {{ background: {T[planner_empty.FILL]}; }}"
                      f"QPushButton:hover {{ background: {T[planner_empty.FILL_OVER]}; }}")
    add.clicked.connect(lambda _checked=False: _quiet(planner_outline.add_clicked, planner))
    planner.outline_from_text_btn = button(
        FROM_TEXT,
        "Make the list from the chapter's text: each event is something you have written, from start "
        "to finish (or from the passage you have selected). With no model, each part of the text is "
        "an event.\nIf there is a list already, it asks before replacing it.",
        lambda: planner._populate_outline_from_text())
    ui_kit.short_label(planner.outline_from_text_btn, "From the text")
    planner.generate_events_btn = button(
        SUGGEST,
        "A model proposes the events, from this chapter's description and the project's plot and "
        "characters.\nIf there is a list already, it asks before replacing it.",
        lambda: suggest(planner))
    ui_kit.short_label(planner.generate_events_btn, "Suggest")
    from src.ui.write_line import menu_button
    planner.plan_more_btn = more = menu_button(page, MORE, MORE_TIP)
    more.setObjectName("plannerMore")
    ui_kit.plain(more, 11, PAD)
    more.menu().aboutToShow.connect(lambda: _quiet(fill, planner))
    for w in (add, planner.outline_from_text_btn, planner.generate_events_btn, more):
        row.addWidget(w)

    # More ▾'s: pressed from there, never drawn. The fourth, ``mode_btn``, is the list's own.
    planner.reorder_events_btn = button(
        IN_ORDER, "Put the events in the order of their places on the arc.", lambda: put_in_order(planner))
    planner.check_plan_btn = button(
        COMPARE, "Which of these events are in the chapter's text, and which are missing. It needs a "
        "model; the answer shows in “Ask about this plan”.", lambda: planner._check_plan_consistency())
    planner.clear_events_btn = button(
        CLEAR, "Take every event out of this chapter's plan. It asks first. The chapter's text is not "
        "changed.", lambda: planner._on_clear_events_clicked())
    for w in (planner.reorder_events_btn, planner.check_plan_btn, planner.clear_events_btn):
        w.hide()
    return row


def fill(planner: Any) -> None:
    """More ▾, as it opens."""
    menu = planner.plan_more_btn.menu()
    menu.clear()
    events = len(planner._event_widgets)
    least = {"reorder_events_btn": 2, "clear_events_btn": 1}
    for name in ENTRIES:
        if name is None:
            menu.addSeparator()
            continue
        btn = getattr(planner, name, None) or getattr(planner.outline_panel, name)
        act = menu.addAction(btn.text())
        act.setProperty("standsFor", btn)
        act.setToolTip(project_kind.say(None, btn.toolTip()))
        act.setEnabled(btn.isEnabled() and events >= least.get(name, 0))
        act.triggered.connect(lambda _checked=False, b=btn: b.click())


def look(planner: Any) -> None:
    """The line's words, and which of the two outlining buttons is there."""
    if getattr(planner, "events_line", None) is None:
        return                                             # still being built
    planner.events_line.setText(project_kind.say(getattr(planner, "_outline_project", None), LINE))
    words = planner_empty.has_words(planner)
    for btn, on in ((planner.outline_from_text_btn, words), (planner.generate_events_btn, not words)):
        if btn.isHidden() == on:
            btn.setVisible(on)
    empty = planner_empty.shown(planner)
    if empty is not None:
        empty.look()


def arc_follows(planner: Any) -> None:
    """"The arc" opens with the first event and shuts with the last; between
    them it is as the writer left it."""
    has = bool(planner._event_widgets)
    if has != planner._had_events:
        planner._had_events = has
        planner.arc_section.set_open(has)


class _OnShow(QObject):
    """Looks again when the Planner is shown, and when the window is come back
    to (from Settings, say)."""

    def __init__(self, planner: Any):
        super().__init__(planner)
        planner.installEventFilter(self)

    def eventFilter(self, obj, event) -> bool:             # noqa: N802 (Qt)
        if event.type() in (QEvent.Type.Show, QEvent.Type.WindowActivate):
            _quiet(look, obj)
        return False


def own_heights(tabs: QTabWidget) -> None:
    """Only the tab in front says how high the Planner has to be. About needs
    more than a small window has, and the other four were scrolled for it."""
    def fit(front: int) -> None:
        for i in range(tabs.count()):
            page = tabs.widget(i)
            policy = page.sizePolicy()
            policy.setVerticalPolicy(QSizePolicy.Policy.Preferred if i == front
                                     else QSizePolicy.Policy.Ignored)
            page.setSizePolicy(policy)
        tabs.updateGeometry()
    tabs.currentChanged.connect(lambda i: _quiet(fit, i))
    fit(tabs.currentIndex())


# ── What the buttons do, where the Planner had no words for it ─────────

def suggest(planner: Any) -> None:
    if planner._ai_handler is not None and not planner_empty.model_set(planner):
        planner._append_to_chat("system", f"“{SUGGEST}” needs a model: choose one in Settings.")
        return                                             # nothing was asked, nothing erased
    planner._generate_events()


def put_in_order(planner: Any) -> None:
    before = [w.event_id for w in planner._event_widgets]
    planner._reorder_events_by_arc()
    if before == [w.event_id for w in planner._event_widgets]:
        notify.empty(planner, IN_ORDER, ALREADY)


# ── Ask about this plan ────────────────────────────────────────────────

def ask_section(planner: Any) -> Section:
    """The conversation's section, shut (the call in ``_init_ui``)."""
    def moved(is_open: bool) -> None:
        planner._ai_expanded = is_open
    planner.ai_panel = Section(ASK, "ask", False, moved)
    planner.ai_panel.setObjectName("ai_panel")
    planner.ai_toggle_btn = planner.ai_panel.header
    planner._plain_watch = _OnShow(planner)
    return planner.ai_panel


def show_ask(planner: Any, start: int) -> None:
    """An answer, or a line of progress, has been written there from ``start``
    on: the section opens, with the first of it in view."""
    if not planner._ai_expanded:
        planner.ai_panel.set_open(True)
    view = planner.chat_history

    def to_it() -> None:
        at = QTextCursor(view.document())
        at.setPosition(min(start, view.document().characterCount() - 1))
        bar = view.verticalScrollBar()
        bar.setValue(bar.value() + view.cursorRect(at).top())
    to_it()
    soon(to_it, planner, view)                             # it has its size at Qt's next turn


def answer(reply: Any, *, whole: bool = False) -> str:
    """A request's reply, "" when it is the host's page about choosing a model
    (``whole``: or its words for a model that failed)."""
    words = reply or ""
    return "" if words.lstrip().startswith(FAILED if whole else NO_MODEL) else words


def why(planner: Any, words: str) -> str:
    """What to say when nothing came back: that it needs a model, or ``words``."""
    try:
        return words if planner_empty.model_set(planner) else NEEDS_A_MODEL
    except Exception:                                      # noqa: BLE001
        return words
