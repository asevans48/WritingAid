"""What the side panel cuts off at its right (LF.3).

``problems(top, focus)`` looks at the panel's tab the harness has drawn (and
``cut_off(tab)`` at any one widget in it): a part whose right edge is past
what holds it, words wider than their label or button, and anything that has
to be scrolled sideways, but for Preview's page (LF.8b). The harness's own check named only a scroll area
that cannot scroll sideways; one that showed a sideways bar passed, which is
how the Planner came to be cut off at 300 px. Used by ``screen_harness`` for
each screen drawn in Write's panel, and by ``tests/test_panel_width.py``.
"""

from __future__ import annotations

from typing import Any, List

PAGE = "previewSheet"  # LF.8b: Preview's page keeps its words' size, and may be wider than the panel
SLACK = 1            # px: a border drawn over the edge is not a cut


def _named(w: Any) -> str:
    text = getattr(w, "text", None) or getattr(w, "title", None) or getattr(w, "currentText", None)
    try:
        words = " ".join(str(text() if callable(text) else "").split())[:28]
    except Exception:
        words = ""
    return f"{type(w).__name__} “{words or w.objectName()}”"


def _past(w: Any, tab: Any) -> int:
    """How many px of ``w`` are to the right of whatever holds it, up to
    ``tab`` (0: none)."""
    from PyQt6.QtCore import QPoint
    most, holder = 0, w.parentWidget()
    while holder is not None:
        right = w.mapTo(holder, QPoint(w.width(), 0)).x()
        most = max(most, right - holder.width())
        if holder is tab:
            break
        holder = holder.parentWidget()
    return most if most > SLACK else 0


def _words_room(bar: Any, i: int) -> int:
    """The px a tab has for its name, inside the room its style keeps round
    it (LF.13: "This chapter" was cut at both ends in a tab wide enough)."""
    from PyQt6.QtWidgets import QStyle, QStyleOptionTab
    opt = QStyleOptionTab()
    opt.initFrom(bar)
    opt.rect, opt.text, opt.shape = bar.tabRect(i), bar.tabText(i), bar.shape()
    return bar.style().subElementRect(QStyle.SubElement.SE_TabBarTabText, opt, bar).width()


def cut_off(tab: Any) -> List[str]:
    """Each part of ``tab`` that is cut off at the right, or that has to be
    scrolled sideways to be seen. Empty: everything fits."""
    from PyQt6.QtWidgets import (QAbstractButton, QAbstractScrollArea, QCheckBox, QLabel,
                                 QScrollArea, QTabBar, QToolButton, QWidget)
    from src.ui.kind_words import kids
    from src.ui.ui_kit import ElidedLabel
    found: List[str] = []
    for area in kids(tab, QAbstractScrollArea):
        if not area.isVisibleTo(tab):
            continue
        more = area.horizontalScrollBar().maximum()
        if isinstance(area, QScrollArea) and area.widget() is not None:
            more = max(more, area.widget().width() - area.viewport().width())
            if more > SLACK:
                found.append(f"{_named(area)} holds {more}px more than it can show")
        elif more > SLACK and area.horizontalScrollBar().isVisibleTo(tab) \
                and area.objectName() != PAGE:
            found.append(f"{_named(area)} scrolls sideways")
    for bar in kids(tab, QTabBar):
        if not bar.isVisibleTo(tab):
            continue
        if any(b.isVisibleTo(tab) for b in kids(bar, QToolButton)):
            found.append(f"tabs “{bar.tabText(0)}…” do not fit: arrows scroll them")
        for i in range(bar.count()):
            need, room = bar.fontMetrics().horizontalAdvance(bar.tabText(i)), _words_room(bar, i)
            if bar.isTabVisible(i) and (bar.tabRect(i).width() < need + 8 or room < need):
                found.append(f"tab “{bar.tabText(i)}” has {room}px for its name, which needs {need}px")
    for w in kids(tab, QWidget):
        if not w.isVisibleTo(tab) or w.width() <= 0 or w.height() <= 0:
            continue
        past = _past(w, tab)
        if past:
            if not _past(w.parentWidget(), tab):              # the part, not all that is in it
                found.append(f"{_named(w)} is {past}px past the edge")
            continue
        words = isinstance(w, QLabel) and not w.wordWrap() and not isinstance(w, ElidedLabel) \
            and bool(w.text()) or isinstance(w, QAbstractButton) and not isinstance(w, QCheckBox) \
            and bool(w.text())
        need = w.minimumSizeHint().width() if words else 0
        if need > w.width() + 2:
            found.append(f"{_named(w)} is {w.width()}px, its words need {need}px")
    return found


def problems(top: Any, focus: Any) -> List[str]:
    """The harness's line for the tab open in Write's panel (none for a
    screen that is not in the panel)."""
    panel = getattr(top, "right_panel", None)
    try:
        if panel is None or not panel.isVisibleTo(top) or not (
                panel is focus or panel.isAncestorOf(focus)):
            return []
        found = cut_off(panel.currentWidget())
    except Exception as e:
        return [f"the panel's fit could not be looked at: {e}"]
    if not found:
        return []
    return [f"the side panel cuts off {len(found)} part(s) at the right: " + "; ".join(found[:6])
            + (" …" if len(found) > 6 else "")]
