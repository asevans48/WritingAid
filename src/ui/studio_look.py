"""Publish and Studio in Nocturne (piece N.10): Publishing, Visuals and the
Video Studio.

The mocks ``publish_agent_management_publishing``,
``studio_visuals_cover_art_generator`` and ``studio_video_studio``, built
to README decision 27 (labels allowed; no new feature, button or figure
tiles). Each function is one call line; in Light only ``fit_details``
acts (a fix: see it), the rest return at once.

* ``publishing_page(widget, header, group, route_row, kindle, bn)``:
  "PUBLISH / PUBLISHING" over the title; Agents & Publishers' list as
  cards; the two Publish to… buttons side by side at their own width.
* ``fit_details(group, route_row)``: the publishing route and "Your
  details for the title page" side by side only where both fit, the
  details under the route otherwise (in both themes: tiled at 600 px the
  details ran off the screen and Name and Pen name could not be read).
* ``visuals_page(widget, header, generator, gallery, gallery_layout,
  preview)``: "STUDIO / VISUALS" over the title; the settings at the left
  and the gallery at the right (the picture first, the list under it),
  side by side only where both fit.
* ``studio_bar(widget, root, row1, row2)``: the Video Studio's two rows of
  tools on one card; ``grid_pen()``: the board's grid as faint dots.
"""

from __future__ import annotations

from typing import Any, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QBoxLayout, QHBoxLayout, QSizePolicy, QWidget

from src.ui import theme
from src.ui.styles import T


def on() -> bool:
    return theme.is_nocturne()


# ── Publishing ───────────────────────────────────────────────────────────

LIST_CARDS = (
    "QListWidget {{ background: transparent; border: none; }}"
    "QListWidget::item {{ background: {card}; border: 1px solid {border};"
    " border-radius: {r}px; padding: 10px 10px; margin: 3px 0; color: {text}; }}"
    "QListWidget::item:hover {{ border-color: {strong}; }}"
    "QListWidget::item:selected {{ background: {tint}; border: 1px solid {primary};"
    " color: {text}; }}")


def list_cards(lst: Any) -> None:
    """A list's rows as cards, the chosen one tinted and edged in violet."""
    if not on():
        return
    lst.setStyleSheet(LIST_CARDS.format(card=T["card"], border=T["border"], r=T["radius-lg"],
                                        text=T["text"], strong=T["border-strong"],
                                        tint=T["primary-tint"], primary=T["primary"]))
    lst.setSpacing(2)


def fit_details(group: Any, route_row: Any) -> None:
    """The route and the title page's details side by side where both fit,
    stacked otherwise (both themes; a fix, not a look)."""
    try:
        from src.ui.revise_look import _columns
        _columns(group, route_row, [1, 1])
        keeper = getattr(group, "_columns_keeper", None)
        if keeper is not None:                   # side by side whenever both fit (as before)
            keeper.least = 0
            keeper.preferred = True              # each form at the width its fields read at
            keeper.fit()
    except Exception as e:
        print(f"[studio look] details: {e}")


def publishing_page(widget: Any, header: Any, group: Any, route_row: Any,
                    kindle: Any, bn: Any) -> None:
    fit_details(group, route_row)
    if not on():
        return
    try:
        from src.ui.revise_look import heading
        heading(header, None, crumb="Publish / Publishing")
        list_cards(getattr(widget, "agent_list", None))
        lay = group.layout()
        row = QHBoxLayout()
        row.setSpacing(10)
        for b in (kindle, bn):
            lay.removeWidget(b)
            b.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
    except Exception as e:                       # the screen stays as it was
        print(f"[studio look] publishing: {e}")


# ── Visuals ──────────────────────────────────────────────────────────────

def visuals_page(widget: Any, header: Any, generator: Any, gallery: Any,
                 gallery_layout: Any, preview: Any) -> None:
    if not on():
        return
    try:
        from src.ui.revise_look import _columns, heading
        heading(header, None, crumb="Project / Visuals")
        layout = generator.parentWidget().layout()
        at = layout.indexOf(generator)
        layout.removeWidget(generator)
        layout.removeWidget(gallery)
        row = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        row.setSpacing(16)
        row.addWidget(generator, 42, Qt.AlignmentFlag.AlignTop)
        row.addWidget(gallery, 58, Qt.AlignmentFlag.AlignTop)
        layout.insertLayout(max(0, at), row)
        # In the gallery the picture comes first, the list under it.
        if gallery_layout is not None and preview is not None:
            gallery_layout.setDirection(QBoxLayout.Direction.TopToBottom)
            gallery_layout.removeWidget(preview)
            gallery_layout.insertWidget(0, preview, 0, Qt.AlignmentFlag.AlignHCenter)
            from src.ui import visuals_gallery     # question 3 (f): a grid, the picture beside
            visuals_gallery.install(widget, gallery_layout, preview)
        _columns(generator.parentWidget(), row, [42, 58])
    except Exception as e:
        print(f"[studio look] visuals: {e}")


# ── The Video Studio ─────────────────────────────────────────────────────

def studio_bar(widget: Any, root: Any, row1: Any, row2: Any) -> None:
    """The two rows of tools on one card at the top, as the mock's bar."""
    if not on():
        return
    try:
        from src.ui.ui_kit import card
        bar = card()
        bar.layout().setContentsMargins(10, 8, 10, 8)
        bar.layout().setSpacing(6)
        for row in (row1, row2):
            root.removeItem(row)
            row.setParent(None)
            bar.layout().addLayout(row)
        root.insertWidget(0, bar)
        widget.tool_bar_card = bar
    except Exception as e:
        print(f"[studio look] studio bar: {e}")


def grid_pen() -> Optional[Any]:
    """The board's grid: faint dots in Nocturne; None in Light (as was)."""
    if not on():
        return None
    from PyQt6.QtGui import QColor, QPen
    pen = QPen(QColor(T["border"]), 1, Qt.PenStyle.DotLine)
    return pen
