"""E.7: the harness's screens for the side panel's Preview tab.

* ``preview``: Write's side panel at Preview, as a Manuscript page (in
  ``screen_harness.PANELS``, so the tab is counted);
* ``preview_ebook``, ``preview_print``: the same in the other two looks;
* ``preview_empty``: the panel beside another screen with no part open.

The last three are drawn, not counted. The look is put in the harness's own
scratch settings, and taken out again. Nothing is written.
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

LOOKS = {"preview_ebook": "ebook", "preview_print": "print"}
SCREENS: Dict[str, Tuple[str, str]] = {
    "preview_ebook": ("panel", "Write side panel: Preview, shown as E-book (E.7)"),
    "preview_print": ("panel", "Write side panel: Preview, shown as Printed page (E.7)"),
    "preview_empty": ("page", "The side panel beside another screen at Preview, no part open (E.7)"),
}


def build(h: Any, name: str, project: Any):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from PyQt6.QtWidgets import QApplication
    from src.ui import chat_side, panel_away, preview_tab, ui_kit
    if name == "preview_empty":
        holder = chat_side.Holder()
        box = panel_away.Box(holder)
        box.name.setText(panel_away._say(panel_away.NONE_OPEN, project))
        holder.setCurrentWidget(holder.preview_page)
        h._show_full(box)
        return box, box
    key = preview_tab.LOOK_KEY + "novel"
    ui_kit._settings().setValue(key, LOOKS[name])
    try:
        ed = h._chapter_editor(project)
        ed._show_right_panel(ed.preview_tab)
        for _ in range(3):
            QApplication.processEvents()         # the page is made a moment after the tab is shown
        return ed, ed.preview_tab
    finally:
        ui_kit._settings().remove(key)
