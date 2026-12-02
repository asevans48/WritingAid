"""Settings and the remaining windows in Nocturne (piece N.11).

The mock ``settings_configuration_modal``: the pages down the left as a
quiet list, the chosen one tinted with a violet edge (it was a solid
violet bar), no box around the list. And the launcher's title in the
screen-title style. Each function is one call line and does nothing in
Light.
"""

from __future__ import annotations

from typing import Any

from src.ui import theme
from src.ui.styles import T


def on() -> bool:
    return theme.is_nocturne()


def page_list(lst: Any) -> None:
    """Settings' list of pages as the mock: no frame, rows with room, the
    chosen page on the violet tint with a violet edge at its left."""
    if not on():
        return
    from src.ui import fonts
    lst.setStyleSheet(
        f"QListWidget {{ border: none; background: transparent; outline: 0; padding: 2px; }}"
        f" QListWidget::item {{ padding: 9px 12px; border-radius: {T['radius-md']}px;"
        f" color: {T['text-soft']}; border-left: 3px solid transparent; }}"
        f" QListWidget::item:hover {{ background: {T['card']}; color: {T['text']}; }}"
        f" QListWidget::item:selected {{ background: {T['primary-tint']}; color: {T['text']};"
        f" border-left: 3px solid {T['primary']}; }}")


def launcher_title(title: Any, subtitle: Any) -> None:
    """The launcher's "CreativeOS" in the screen-title style, its line in
    the soft text colour."""
    if not on():
        return
    from src.ui import fonts
    fonts.give(title, "screen-title", f"color: {T['text']};")
    fonts.give(subtitle, "body", f"color: {T['text-soft']}; padding-left: 10px;")
