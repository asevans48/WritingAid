"""Story in Nocturne (piece N.9): Plot, Characters and World.

The mocks ``story_plot_freytag_s_pyramid``, ``story_characters_codex`` and
``story_worldbuilding_factions``, built to README decision 27 (labels
allowed: a screen's own buttons may move within it, a breadcrumb made of
the app's names, empty-state cards; no new feature, button or figure
tiles). Every function does nothing in Light: Light is today's app.

* ``plot_page(story_planning, header, explanation)``: "Subproject / Plot" over
  the title; the Main Plot Summary and Freytag's Pyramid sections as
  cards; Plot's six inner tabs as a row of pills on a card.
* ``act_colour(i)``: an act's colour (violet, emerald, rose, amber, cyan,
  as the mock's acts), for the chart and the timeline.
* ``act_header(name, count, i)``, ``card_sheet()``, ``add_sheet()``,
  ``columns(width)``: the timeline's act headings ("● ACT I" with its
  count in the figures face), its event cards, the dashed add card, and
  two cards across on a wide screen.
* ``characters_page(widget, list_label)``: "Project" over a screen title
  made of the list's own label; ``RoleDelegate``: each name with its role
  (the character's type) under it in the figures face.
* ``world_page(widget, title, subtitle, strengthen)``: "Project / World"
  over the title, its line under it, Strengthen World at the right.

Nothing here is stored; no word changes but the breadcrumbs. (The
breadcrumbs name the line of tabs a screen is on since decision 37: Plot
the subproject's, Characters and World the project's.)
"""

from __future__ import annotations

from typing import Any, List, Optional

from PyQt6.QtCore import QRect, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter
from PyQt6.QtWidgets import QStyle, QStyledItemDelegate, QWidget

from src.ui import theme
from src.ui.styles import T
from src.ui.kind_words import kids
from src.ui.seen import word_ink

ACT_TOKENS = ("primary", "score-ready", "score-problem", "score-needs-work", "info")


def on() -> bool:
    return theme.is_nocturne()


def act_colour(i: int) -> str:
    return theme.color(ACT_TOKENS[i % len(ACT_TOKENS)])


# ── Plot ─────────────────────────────────────────────────────────────────

def _section_card(section: Any) -> None:
    """A Plot ``CollapsibleSection`` as one card: its header a row on the
    card (the title in the group-title style), its body under it."""
    from src.ui import fonts
    section.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    section.setObjectName("storyCard")
    section.setStyleSheet(
        f"QWidget#storyCard {{ background: {T['card']}; border: 1px solid {T['border']};"
        f" border-radius: {T['radius-lg']}px; }}")
    header = section.toggle_btn.parentWidget()
    if header is not None:
        header.setStyleSheet("QFrame { background: transparent; border: none; padding: 4px; }")
    section.toggle_btn.setStyleSheet(
        f"QToolButton {{ border: none; background: transparent; color: {T['ink_soft']}; }}")
    fonts.give(section.title_label, "group-title", f"color: {T['text']}; background: transparent;")
    lay = section.content_layout
    lay.setContentsMargins(14, 4, 14, 12)


def plot_tabs(tabs: Any) -> None:
    """Plot's inner tabs as a row of pills on a card, as the mock."""
    from src.ui import fonts
    bar = tabs.tabBar()
    bar.setDrawBase(False)
    bar.setStyleSheet(
        f"QTabBar {{ background: {T['card']}; border: 1px solid {T['border']};"
        f" border-radius: {T['radius-lg']}px; padding: 4px; }}"
        f"QTabBar::tab {{ background: transparent; border: none; color: {T['ink_soft']};"
        f" padding: 6px 14px; margin: 2px; border-radius: {T['radius-md']}px;"
        f" {fonts.css('body')} }}"
        f"QTabBar::tab:hover {{ color: {T['text']}; }}"
        f"QTabBar::tab:selected {{ background: {T['primary-tint']}; color: {T['text']};"
        f" border: 1px solid {T['primary_border']}; }}")


def plot_page(story_planning: Any, header: Any, explanation: Any) -> None:
    if not on():
        return
    try:
        from src.ui.revise_look import heading
        heading(header, explanation, crumb="Subproject / Plot")   # decision 37
        from src.ui.plot.plot_manager import CollapsibleSection
        sections = [getattr(story_planning, "_main_plot_section", None)]
        pm = getattr(story_planning, "plot_manager", None)
        if pm is not None:
            sections += kids(pm, CollapsibleSection)
            tabs = getattr(pm, "_ai_tabs_widget", None)
            if tabs is not None:
                plot_tabs(tabs)
        for s in sections:
            if s is not None:
                _section_card(s)
        layout = story_planning.layout()
        layout.setContentsMargins(12, 0, 12, 0)
        layout.setSpacing(10)
    except Exception as e:                       # the page stays as it was
        print(f"[story look] plot: {e}")


# ── The timeline of events ───────────────────────────────────────────────

def act_header(name: str, count: int, i: int) -> Optional[QWidget]:
    """"● ACT I" in its colour's dot, the count after it in the figures
    face (the same words, "2 events"); None in Light."""
    if not on():
        return None
    from PyQt6.QtWidgets import QHBoxLayout, QLabel
    from src.ui import fonts
    w = QWidget()
    w.setObjectName("actHeader")
    w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    w.setStyleSheet(f"QWidget#actHeader {{ background: {T['card']};"
                    f" border: 1px solid {T['border']}; border-radius: {T['radius-lg']}px; }}")
    row = QHBoxLayout(w)
    row.setContentsMargins(12, 8, 12, 8)
    row.setSpacing(8)
    dot = QLabel("●")
    dot.setStyleSheet(f"color: {act_colour(i)}; background: transparent;")
    row.addWidget(dot)
    title = QLabel(name.upper())
    fonts.give(title, "group-title", f"color: {T['text']}; background: transparent;")
    row.addWidget(title)
    count_label = QLabel(f"·  {count} event{'s' if count != 1 else ''}")
    fonts.give(count_label, "metric", f"color: {T['ink_soft']}; background: transparent;")
    row.addWidget(count_label)
    row.addStretch()
    w.title_label, w.count_label = title, count_label
    return w


def card_sheet() -> Optional[str]:
    if not on():
        return None
    return ("QFrame#plotEventCard {"
            f" background-color: {T['card']}; border: 1px solid {T['border']};"
            f" border-radius: {T['radius-lg']}px; }}"
            "QFrame#plotEventCard:hover {"
            f" border-color: {T['primary_border']}; }}")


def add_sheet() -> Optional[str]:
    if not on():
        return None
    return (f"QPushButton {{ color: {T['ink_soft']}; border: 1px dashed {T['border-strong']};"
            f" background-color: transparent; padding: 18px 10px;"
            f" border-radius: {T['radius-lg']}px; }}"
            f"QPushButton:hover {{ color: {T['text']}; border-color: {T['primary']};"
            f" background-color: {T['primary-tint']}; }}")


def columns(width: int) -> int:
    """Event cards across: two on a wide screen (the mock), else one."""
    return 2 if on() and width >= 900 else 1


def stage_chip(label: Any, colour: str) -> None:
    """A stage's chip as Nocturne's chip: its colour's words on a 12% fill."""
    if not on():
        return
    from src.ui import fonts
    fill = theme.tint(colour, 0.16)
    label.setStyleSheet(
        f"background-color: {fill}; color: {_readable(colour, fill)};"
        f" border: 1px solid {theme.tint(colour, 0.45)}; padding: 2px 8px;"
        f" border-radius: {T['radius-sm']}px; {fonts.css('chip')}")


def _readable(colour: str, on: str = "card") -> str:
    from src.ui.revise_look import readable
    return readable(colour, on)


# ── Characters ───────────────────────────────────────────────────────────

class RoleDelegate(QStyledItemDelegate):
    """A list row: the name, and under it the role in the figures face."""

    def __init__(self, role_of, parent=None):
        super().__init__(parent)
        self.role_of = role_of

    def sizeHint(self, option, index):                       # noqa: N802 (Qt)
        from src.ui import fonts
        base = super().sizeHint(option, index)
        small = QFontMetrics(_mono())
        return QSize(base.width(), max(base.height(), option.fontMetrics.height()
                                       + small.height() + 18))

    def paint(self, painter, option, index):                  # noqa: N802 (Qt)
        role = ""
        try:
            role = self.role_of(index.data(Qt.ItemDataRole.UserRole)) or ""
        except Exception:
            role = ""
        if not role:
            return super().paint(painter, option, index)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        r = option.rect.adjusted(4, 2, -4, -2)
        if selected:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(word_ink("primary-fill", "on-primary")))
            painter.drawRoundedRect(r, T["radius-md"], T["radius-md"])
        elif option.state & QStyle.StateFlag.State_MouseOver:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(T["card"]))
            painter.drawRoundedRect(r, T["radius-md"], T["radius-md"])
        fm = option.fontMetrics
        small = _mono()
        sfm = QFontMetrics(small)
        x = r.left() + 12
        top = r.top() + (r.height() - fm.height() - sfm.height() - 2) // 2
        painter.setFont(option.font)
        painter.setPen(QColor(T["on-primary"] if selected else T["text"]))
        name = fm.elidedText(index.data(Qt.ItemDataRole.DisplayRole) or "",
                             Qt.TextElideMode.ElideRight, r.width() - 20)
        painter.drawText(QRect(x, top, r.width() - 20, fm.height()),
                         int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), name)
        painter.setFont(small)
        painter.setPen(QColor(T["on-primary"] if selected else word_ink("text-faint")))
        painter.drawText(QRect(x, top + fm.height() + 2, r.width() - 20, sfm.height()),
                         int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), role)
        painter.restore()


def _mono() -> QFont:
    from src.ui import fonts
    f = QFont(fonts.family("metric"))
    f.setPixelSize(fonts.px("metric"))
    f.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 104)
    return f


def characters_page(widget: Any, list_label: Any) -> None:
    if not on():
        return
    try:
        from src.ui.revise_look import heading
        heading(list_label, None, crumb="Project")   # its line of tabs (decision 37)

        def role_of(char_id):
            for c in getattr(widget, "characters", []) or []:
                if getattr(c, "id", None) == char_id:
                    return (getattr(c, "character_type", "") or "").capitalize()
            return ""
        lst = widget.character_list
        lst.setItemDelegate(RoleDelegate(role_of, lst))
        lst.setMouseTracking(True)
    except Exception as e:
        print(f"[story look] characters: {e}")


# ── World ────────────────────────────────────────────────────────────────

def world_page(widget: Any, title: Any, subtitle: Any, strengthen: Any) -> None:
    if not on():
        return
    try:
        from src.ui.revise_look import heading
        heading(title, subtitle, crumb="Project / World", actions=[strengthen])
        stack = getattr(widget, "stack", None)
        if stack is not None:                    # the sections off the window's edge
            stack.setContentsMargins(16, 4, 16, 12)
        combo = getattr(widget, "section_combo", None)
        if combo is not None:                    # a choice, not a bar across the screen
            combo.setMaximumWidth(360)
    except Exception as e:
        print(f"[story look] world: {e}")
