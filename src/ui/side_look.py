"""The side panel and the Improve window in Nocturne (piece N.7).

DESIGN.md, *Components* (segmented control, chat, Improve window) and the
Companion in the mock ``write_unified_manuscript_chapter_navigator``. Each
function is one file's call line, and does nothing in Light: Light is
today's app.

* ``segment_bar(bar)``: the Companion's "This chapter · Whole book ·
  Reports" row drawn as a segmented control. The same ``QTabBar``,
  restyled, its parts sharing the panel's width: the same three choices, order, tooltips, keys and remembered
  view, and the same count of inner tabs (three).
* ``chat_block(is_user, inner)``: a chat message as a block across the
  history, the writer's on ``primary-tint``, the assistant's on ``card``.
  Qt's rich text draws a span's background as a highlight behind the
  letters, and has no rounded corners in text, so a block is a one-cell
  table.
* ``diff_styles()``: the removed and added words' styles, on the
  ``diff-removed`` and ``diff-added`` washes.
* ``note_card(label)``: a Feedback note as a card.

Nothing here is stored, and no word on screen changes.
"""

from __future__ import annotations

from typing import Any, Optional, Tuple

from src.ui import theme
from src.ui.styles import T


def segment_bar(bar: Any) -> None:
    """The Companion's view row as a segmented control (Nocturne)."""
    if not theme.is_nocturne():
        return
    try:
        from src.ui import fonts
        bar.setExpanding(True)                    # equal parts across the panel, as the mock
        bar.setStyleSheet(
            f"QTabBar {{ background: {T['canvas']}; border: 1px solid {T['border-subtle']};"
            f" border-radius: {T['radius-md']}px; padding: 2px;"
            # The bar's own size, as its tabs': Qt measures a name with it (``tab_names``).
            # Without it "Reports (5)" was cut at both ends at 300 px (LF.13).
            f" font-size: {fonts.px('inner-tab')}px; font-weight: 500; }}"
            f"QTabBar::tab {{ background: transparent; border: 1px solid transparent;"
            f" border-radius: {T['radius-sm']}px; color: {T['text-soft']}; padding: 3px 4px;"
            f" margin: 0; font-size: {fonts.px('inner-tab')}px; font-weight: 500; }}"
            f"QTabBar::tab:hover {{ color: {T['text']}; }}"
            f"QTabBar::tab:selected {{ background: {T['card']}; color: {T['text']};"
            f" border-color: {T['border']}; }}"
            f"QTabBar::tab:disabled {{ color: {T['text-faint']}; }}")
    except Exception as e:                        # the row stays a row of tabs
        print(f"[side look] {e}")


def chat_block(is_user: bool, inner: str) -> Optional[str]:
    """One message's HTML in Nocturne; ``None`` in Light (today's bubble)."""
    if not theme.is_nocturne():
        return None
    if is_user:
        fill, edge, left, right = T["primary-tint"], T["primary_border"], 40, 0
    else:
        fill, edge, left, right = T["card"], T["border"], 0, 40
    return (f'<table width="100%" cellspacing="0" cellpadding="10" '
            f'style="margin: 6px {right}px 6px {left}px; border: 1px solid {edge};" '
            f'bgcolor="{fill}"><tr><td style="color: {T["text"]};">{inner}</td></tr></table>')


def diff_styles() -> Tuple[Optional[str], Optional[str]]:
    """(removed, added) inline styles in Nocturne; (None, None) in Light,
    where each caller keeps its own."""
    if not theme.is_nocturne():
        return None, None
    return (f"color:{T['error-words']};background-color:{T['diff-removed']};"
            "text-decoration:line-through",
            f"color:{T['ok-words']};background-color:{T['diff-added']};font-weight:600")


def note_card(label: Any) -> None:
    """A Feedback note as a card (Nocturne)."""
    if not theme.is_nocturne():
        return
    label.setStyleSheet(
        f"QLabel {{ background: {T['card']}; border: 1px solid {T['border']};"
        f" border-radius: {T['radius-md']}px; padding: 8px 10px; font-size: 11px; }}")
