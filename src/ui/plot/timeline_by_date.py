"""The Timeline: a true story's events in date order (piece F.9).

Story ▸ Plot ▸ Timeline shows what happened, in the order it happened:
each event's card with its date, the chapters that tell it and its
sources, and, when a chapter tells it differently (a date or an order;
``timeline_checks``), one line saying where. Events with no date yet are
listed after, under **No date yet**. Edit and Delete stay on every card.

The order the story *tells* them in is still there: **By act** (a link
beside **By date**) shows today's view, grouped by act with ↑ ↓ to
reorder; the pyramid above is the telling's shape either way. The choice
is remembered on this computer (a setting, ``timeline/order``).

**A project that is not a true story gets none of this:** ``render``
returns False and the list is drawn exactly as before, with no line
added to any card.
"""

from __future__ import annotations

from typing import Any, Dict, List

from PyQt6.QtCore import QSettings, Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout

from src.data import people_timeline as pt
from src.models import project_kind as pk
from src.ui.ui_kit import PALETTE
from src.ui.seen import word_ink
from src.ui.kind_words import kids

ORDER_KEY = "timeline/order"
BY_DATE, BY_ACT = "date", "act"


def _settings() -> QSettings:
    return QSettings("WritingAid", "Timeline")


def order() -> str:
    try:
        v = _settings().value(ORDER_KEY, BY_DATE)
    except Exception:
        v = BY_DATE
    return v if v in (BY_DATE, BY_ACT) else BY_DATE


def set_order(value: str) -> None:
    try:
        _settings().setValue(ORDER_KEY, value if value in (BY_DATE, BY_ACT) else BY_DATE)
    except Exception:
        pass


def applies() -> bool:
    return pt.applies(pk.current())


def _small(text: str, tone: str = "ink_soft") -> QLabel:
    lab = QLabel(text)
    lab.setWordWrap(True)
    lab.setTextFormat(Qt.TextFormat.PlainText)
    lab.setStyleSheet(f"color: {word_ink(tone)}; font-size: 11px;")
    return lab


def order_row(widget: Any) -> QHBoxLayout:
    """"Order: By date · By act", the one shown in bold, the other a link."""
    row = QHBoxLayout()
    now = order()

    def part(value: str, text: str) -> str:
        return f"<b>{text}</b>" if value == now else f"<a href='{value}'>{text}</a>"
    lab = QLabel(f"Order: {part(BY_DATE, 'By date')} · {part(BY_ACT, 'By act')}")
    lab.setObjectName("timelineOrder")
    lab.setToolTip("By date: what happened, in order. By act: how your story tells it.")
    lab.linkActivated.connect(lambda v: (set_order(v), widget._render()))
    row.addWidget(lab)
    row.addStretch()
    return row


def decorate(card: Any, project: Any, event: Any, warnings: Dict[str, List[Dict[str, str]]],
             when=None) -> None:
    """Add the date, the chapters and sources, and any "told differently"
    line under a card's title (a true story only)."""
    body = None
    outer = card.layout()
    for i in range(outer.count()):
        item = outer.itemAt(i)
        if isinstance(item.layout(), QVBoxLayout):
            body = item.layout()
    if body is None:
        return
    stored = pt.event(project, event.id)
    when = when if when is not None else pt.when(project, event.id)
    at = 1
    if when is not None:
        date = QLabel(f"📅 {when.label()}")
        date.setObjectName("timelineDate")
        date.setStyleSheet(f"color: {PALETTE['ink']}; font-size: 12px; font-weight: 600;")
        body.insertWidget(at, date)
        at += 1
    elif stored["date"]:
        body.insertWidget(at, _small(f"📅 “{stored['date']}” is not read as a date yet "
                                     "(Edit: try 1962-03-04).", "warning"))
        at += 1
    parts = []
    if stored["chapters"]:
        parts.append(pk.say(project, "Told in: ")
                     + ", ".join(pt.chapter_label(project, c) for c in stored["chapters"]))
    if stored["sources"]:
        from src.ui import source_words                # Z.11b: a paper's word
        parts.append(source_words.say(project, "Sources: ") + ", ".join(pt.source_label(project, s)
                                             for s in stored["sources"]))
    if parts:
        line = _small(" · ".join(parts))
        line.setObjectName("timelineLinks")
        body.insertWidget(at, line)
        at += 1
    for w in warnings.get(event.id, [])[:3]:
        quote = w["quote"] if len(w["quote"]) <= 80 else w["quote"][:79] + "…"
        lab = _small(f"⚠ {pt.chapter_label(project, w['chapter'])}: “{quote}”. {w['message']}",
                     "warning")
        lab.setObjectName("timelineWarning")
        body.insertWidget(at, lab)
        at += 1


def render(widget: Any) -> bool:
    """Draw ``widget`` (a ``PlotTimelineWidget``) for a true story; False
    for any other project (drawn as before)."""
    project = pk.current()
    if not pt.applies(project):
        return False
    try:
        warnings = pt.told_differently(project)
    except Exception as e:
        print(f"[timeline] check: {e}")
        warnings = {}
    widget._content_layout.addLayout(order_row(widget))
    if order() == BY_ACT or not widget._events:
        widget._timeline_extra = (project, warnings)
        return False                                   # drawn by act, cards decorated
    from src.ui.plot.plot_timeline import _EventCard
    dated, undated = pt.ordered(project, widget._events)

    def header(text: str, count: int) -> None:
        row = QHBoxLayout()
        h = QLabel(f"━━ {text} ━━")
        f = QFont()
        f.setBold(True)
        f.setPointSize(13)
        h.setFont(f)
        row.addWidget(h)
        row.addWidget(_small(f"{count} event{'s' if count != 1 else ''}", "ink_soft"))
        row.addStretch()
        widget._content_layout.addLayout(row)

    def card(ev, n, when=None):
        c = _EventCard(event=ev, index_in_act=n, can_move_up=False, can_move_down=False,
                       parent=widget._content)
        _hide_moves(c)
        c.edit_requested.connect(widget.edit_event_requested.emit)
        c.delete_requested.connect(widget.delete_event_requested.emit)
        c.selected.connect(widget._on_card_selected)
        decorate(c, project, ev, warnings, when)
        widget._content_layout.addWidget(c)

    header("What happened, by date", len(dated))
    if not dated:
        widget._content_layout.addWidget(_small(
            "No event has a date yet. Edit an event and give it a date: the Timeline "
            "puts them in the order they happened.", "ink_soft"))
    for n, (w, ev) in enumerate(dated, 1):
        card(ev, n, w)
    if undated:
        header("No date yet", len(undated))
        for n, ev in enumerate(undated, 1):
            card(ev, n)
    widget._content_layout.addStretch()
    return True


def _hide_moves(card: Any) -> None:
    """↑ ↓ reorder within an act: in date order the date decides, so they
    are hidden here (By act still has them)."""
    from PyQt6.QtWidgets import QPushButton
    for b in kids(card, QPushButton):
        if b.text() in ("↑", "↓"):
            b.setVisible(False)
