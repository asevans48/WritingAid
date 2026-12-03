"""How a tool window first appears (2 Dec).

The writer: "on mac, we should resize the window to fit the screen but not
to maximize it. there is a glitch on mac where the screen goes blank.
start in windowed mode at the largest, non-maximum size for the screen
the app is on."

:func:`show_windowed` is the one call. On macOS it:

* takes the screen the app is on (the launcher's, else the one under the
  pointer, else the main one);
* clears any maximized or full-screen state (never zoomed);
* places the window, frame and all, inside that screen's free area (less
  the menu bar and the Dock), :data:`INSET` points in from each edge, so
  it is as large as it can be without being the zoomed size;
* shows it, then checks once more when the frame is known and shrinks it
  if the frame reaches past the screen.

Elsewhere it only shows the window, as before.
"""

from __future__ import annotations

import sys
from typing import Any, Optional

from PyQt6.QtCore import QRect, Qt, QTimer
from PyQt6.QtGui import QCursor, QGuiApplication

INSET = 8            # points between the window's frame and the screen's edge
TITLE_BAR = 28       # macOS's title bar, until the real frame is known


def screen_for(near: Any = None) -> Any:
    """The screen the app is on."""
    try:
        if near is not None and near.isVisible() and near.screen() is not None:
            return near.screen()
    except Exception:
        pass
    try:
        here = QGuiApplication.screenAt(QCursor.pos())
        if here is not None:
            return here
    except Exception:
        pass
    return QGuiApplication.primaryScreen()


def windowed_rect(avail: QRect, title_bar: int = TITLE_BAR, inset: int = INSET) -> QRect:
    """The window's inside (what ``setGeometry`` takes) for a screen whose
    free area is ``avail``: the whole frame ``inset`` points inside it."""
    return QRect(avail.x() + inset, avail.y() + inset + title_bar,
                 max(1, avail.width() - 2 * inset),
                 max(1, avail.height() - 2 * inset - title_bar))


def _fit(window: Any, avail: QRect) -> None:
    """Once shown, the real frame: shrink the window if it reaches past
    the screen's free area (never grow it)."""
    try:
        from PyQt6 import sip
        if sip.isdeleted(window) or not window.isVisible():
            return
        if window.windowState() & (Qt.WindowState.WindowMaximized
                                   | Qt.WindowState.WindowFullScreen):
            window.setWindowState(Qt.WindowState.WindowNoState)
        frame, inner = window.frameGeometry(), window.geometry()
        title = max(0, inner.top() - frame.top())
        if frame.top() < avail.top() or frame.bottom() > avail.bottom() or \
                frame.left() < avail.left() or frame.right() > avail.right():
            window.setGeometry(windowed_rect(avail, title))
    except Exception as e:                       # never stop a window opening
        print(f"[window start] {type(e).__name__}")


def show_windowed(window: Any, near: Any = None, platform: Optional[str] = None) -> None:
    """Show ``window`` as the writer asked: on macOS, windowed at the
    largest size the screen holds without being maximized."""
    platform = platform or sys.platform
    if platform != "darwin":
        window.show()
        return
    try:
        screen = screen_for(near)
        avail = screen.availableGeometry()
        window.setWindowState(Qt.WindowState.WindowNoState)
        rect = windowed_rect(avail)
        low = window.minimumSize()
        if rect.width() < low.width() or rect.height() < low.height():
            window.setMinimumSize(min(low.width(), rect.width()), min(low.height(), rect.height()))
        window.setGeometry(rect)
        window.show()
        QTimer.singleShot(0, lambda: _fit(window, avail))
    except Exception as e:
        print(f"[window start] {type(e).__name__}")
        window.show()
