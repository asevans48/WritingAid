"""The side panel's width when it opens (S.27).

The writer, 23 Dec: "lets start with 20% of the screen on the right. the
placement is perfect. we are just going over the size when it starts."

* The panel (Preview · Planner · Feedback · Chat) opens at ``SHARE`` of the
  window's width, never under its own minimum (300 px), so nothing in it is
  cut off. The page beside it gets the rest of Write's splitter.
* A width the writer drags it to is kept on the window for the session: the
  panel reopens at it, in every chapter, until the app is closed. Nothing is
  stored (no setting, no file).
* Asked to show a tab while it is already open, the panel keeps the width it
  has (before S.27 every call put it back to 40 %).

``ChapterEditor`` (over 3,000 lines, rule 14) has call lines only.
"""

from __future__ import annotations

from typing import Any, List

SHARE = 0.20        # of the window's width
ATTR = "_panel_dragged"   # on the window: the width the writer dragged the panel to


def _window(ce: Any) -> Any:
    try:
        return ce.window()
    except Exception:
        return ce


def least(ce: Any) -> int:
    """The panel's own minimum: below it its contents would be cut off."""
    rp = ce.right_panel
    return rp.minimumWidth() or rp.minimumSizeHint().width()


def start(ce: Any) -> int:
    """The panel's width when nothing has been dragged: 20 % of the window,
    or its minimum where that is more."""
    return max(least(ce), round(_window(ce).width() * SHARE))


def wanted(ce: Any) -> int:
    """The width the writer dragged it to this session, else ``start``."""
    kept = getattr(_window(ce), ATTR, 0) or 0
    return max(least(ce), kept) if kept > 0 else start(ce)


def sizes(ce: Any) -> List[int]:
    """[page, panel] for Write's splitter as the panel opens."""
    splitter = ce.main_splitter
    width = splitter.width() or sum(splitter.sizes()) or _window(ce).width()
    total = width - splitter.handleWidth()   # the divider shows once the panel does
    panel = wanted(ce)
    return [max(1, total - panel), panel]


def is_open(ce: Any) -> bool:
    """Open and given room: asked again, it keeps the width it has."""
    try:
        got = ce.main_splitter.sizes()
        return not ce.right_panel.isHidden() and len(got) > 1 and got[1] > 0
    except Exception:
        return False


def frame(ce: Any) -> None:
    """``chapter_parts._frame``'s call line (S.27b): when Write's splitter is
    resized (the editor laid out after a chapter change, the window resized)
    the room goes to the page, and the panel keeps its width in px. Before,
    the splitter shared it out in proportion, so a panel opened before its
    editor was laid out grew to half the window."""
    ce.main_splitter.setStretchFactor(0, 1)
    ce.main_splitter.setStretchFactor(1, 0)


def place(ce: Any, was_open: bool) -> None:
    """``_show_right_panel``'s call line: the opening width, unless the panel
    was open already."""
    if not was_open:
        ce.main_splitter.setSizes(sizes(ce))


def dragged(ce: Any) -> None:
    """The divider was dragged: the panel's width is the writer's."""
    try:
        got = ce.main_splitter.sizes()
        if not ce.right_panel.isHidden() and len(got) > 1 and got[1] > 0:
            setattr(_window(ce), ATTR, got[1])
    except Exception:
        pass
