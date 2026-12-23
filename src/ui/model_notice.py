"""A quiet status message when a task's own server doesn't answer (V.6).

``task_server`` tells once per server that another model stood in. The
notice can come from a background thread, so it travels to the main
window through a Qt signal (queued across threads) and is shown in its
status bar for a while: no box, nothing to click.
"""

from __future__ import annotations

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QWidget

SHOW_MS = 20000


class _Bridge(QObject):
    notice = pyqtSignal(str)

    def gone(self, *_a) -> None:
        """The window is closing: stop sending it notices (they go to the
        console only, as before install)."""
        global _bridge
        from src.ai import task_server
        if _bridge is self:
            _bridge = None
            task_server.set_notifier(None)


_bridge = None


def install(parent: QWidget) -> None:
    """Show ``task_server``'s notices in ``parent``'s status bar."""
    global _bridge
    from src.ai import task_server
    bridge = _Bridge(parent)
    bridge.notice.connect(lambda message: _show(parent, message))
    _bridge = bridge
    task_server.set_notifier(bridge.notice.emit)
    # A method of the bridge, never an inner function (round 299): one was
    # emptied when Python collected the window in a ring, and Qt then
    # called it as the window went (a segmentation fault).
    parent.destroyed.connect(bridge.gone)
    from src.ui import server_notice           # L.2: waits with Cancel; a server's key
    server_notice.install(parent)


def _show(parent: QWidget, message: str) -> None:
    try:
        from PyQt6 import sip
        from PyQt6.QtWidgets import QApplication
        if QApplication.instance() is None or sip.isdeleted(parent):
            print(f"[model notice] {message}")
            return
        bar = getattr(parent, "statusBar", None)
        if callable(bar):
            bar().showMessage(message, SHOW_MS)
        else:
            print(f"[model notice] {message}")
    except Exception as e:                 # an exception escaping a slot aborts PyQt6
        print(f"[model notice] {e}")
