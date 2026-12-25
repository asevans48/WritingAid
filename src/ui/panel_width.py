"""The side panel's width when it opens (S.27).

The writer, 23 Dec: "lets start with 20% of the screen on the right. the
placement is perfect. we are just going over the size when it starts."

* The panel (Preview · Planner · Feedback · Chat) opens at ``SHARE`` of the
  window's width, never under its own minimum (300 px), so nothing in it is
  cut off. The page beside it gets the rest of Write's splitter.
* A width the writer drags it to is kept on the window for the session: the
  panel reopens at it, in every chapter, until the app is closed.
* LF.13: it is also kept between starts, in the app's own settings (with the
  windows' places, ``ui_kit._settings``), never in a project. Kept as a share
  of the window, so a smaller window looks the same. It is never under the
  panel's minimum, nor so wide that the page has less than ``PAGE``. Nothing
  is written until the divider is dragged; a figure that makes no sense is
  as if there were none.
* Asked to show a tab while it is already open, the panel keeps the width it
  has (before S.27 every call put it back to 40 %).

``ChapterEditor`` (over 3,000 lines, rule 14) has call lines only.
"""

from __future__ import annotations

from typing import Any, List, Optional

from PyQt6.QtCore import QTimer

SHARE = 0.20        # of the window's width
PAGE = 470          # px: the page's room at 1024 px with the list open, S.27's least
KEY = "write_panel/share"   # LF.13, in the settings: the dragged width over the window's
PAUSE = 300         # ms without a move, and the drag is over
KEEPER = "_panel_width_keeper"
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
    """The width the writer dragged it to this session, else the one from an
    earlier start of the app, else ``start``."""
    kept = getattr(_window(ce), ATTR, 0) or 0
    if kept > 0:
        return max(least(ce), kept)
    share = remembered()
    if share is None:
        return start(ce)
    return max(least(ce), min(round(_window(ce).width() * share), _room(ce) - PAGE))


def _room(ce: Any) -> int:
    """Page and panel together. A chapter just made is not laid out yet
    (S.27b), so what holds it is asked; Write not drawn yet: three quarters
    of the window, which is what the list leaves."""
    holder = ce.parentWidget() or ce
    return holder.width() if holder.isVisible() else round(_window(ce).width() * 0.75)


def _settings() -> Any:
    from src.ui import ui_kit
    return ui_kit._settings()


def remembered() -> Optional[float]:
    """The share of the window kept from an earlier start, or None."""
    try:
        share = float(_settings().value(KEY))
        return share if 0 < share < 1 else None
    except Exception:                            # none, or not a figure
        return None


class _Keeper(QTimer):
    """Writes the dragged width once the divider has come to rest."""

    def __init__(self, window: Any):
        super().__init__(window)                 # it goes when the window does
        self.setSingleShot(True)
        self.setInterval(PAUSE)
        self.timeout.connect(self.keep)

    def keep(self) -> None:
        try:
            window = self.parent()
            width = getattr(window, ATTR, 0) or 0
            if 0 < width < window.width():
                _settings().setValue(KEY, round(width / window.width(), 5))
        except Exception as e:                   # never in the writer's way
            print(f"[panel width] not remembered: {e}")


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
        window = _window(ce)
        keeper = getattr(window, KEEPER, None)
        if not ce.right_panel.isHidden() and len(got) > 1 and got[1] > 0:
            setattr(window, ATTR, got[1])
            if keeper is None:
                keeper = _Keeper(window)
                setattr(window, KEEPER, keeper)
            keeper.start()
        elif keeper is not None:
            keeper.stop()                        # dragged shut on the way: not a width
    except Exception:
        pass
