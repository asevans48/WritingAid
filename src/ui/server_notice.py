"""The status-bar line while a question waits on a server, and the box
that asks for a server's key (L.2).

- **Waiting.** One question at a time goes to a server (L8). When a
  question has waited 5 seconds (on another question, between tries, or
  on a task the box is working on), the main window's status bar says so
  with **Cancel**, as M.1's line does for the on-device model: "The
  server is answering another question. This will start when it ends."
  Cancel stops the app waiting (``task_server.cancel_waits``); nothing is
  sent to the server and no task on the box is dropped.
- **A key.** A task whose server refuses its key (or has none) opens the
  A server… box once, headed "The server at 10.0.0.50 wants a key", from
  the main thread and only while the window is up.

Both arrive from background threads, so they travel through queued Qt
signals. Installed by ``model_notice.install`` (the main window's V.6
call line); nothing is added to the window until it is needed.
"""

from __future__ import annotations

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

_bridge = None


class _Bridge(QObject):
    wait = pyqtSignal(str, str)
    key = pyqtSignal(str)

    def gone(self, *_a) -> None:
        """The window is closing: stop sending it waits and key questions."""
        global _bridge
        from src.ai import task_server
        if _bridge is self:
            _bridge = None
            task_server.set_wait_notifier(None)
            task_server.set_key_asker(None)


def install(parent: QWidget) -> None:
    global _bridge
    from src.ai import task_server
    bridge = _Bridge(parent)
    bridge.wait.connect(lambda ev, message: _show(parent, ev, message))
    bridge.key.connect(lambda at: _ask_key(parent, at))
    _bridge = bridge
    task_server.set_wait_notifier(bridge.wait.emit)
    task_server.set_key_asker(bridge.key.emit)
    # A method of the bridge, never an inner function (round 299): one was
    # emptied when Python collected the window in a ring, and Qt then
    # called it as the window went (a segmentation fault).
    parent.destroyed.connect(bridge.gone)


def _alive(parent: QWidget) -> bool:
    try:
        from PyQt6 import sip
        from PyQt6.QtWidgets import QApplication
        return QApplication.instance() is not None and not sip.isdeleted(parent)
    except Exception:
        return False


def _line(parent: QWidget):
    line = getattr(parent, "_server_wait_line", None)
    if line is not None:
        return line
    from src.ai import task_server
    line = QWidget(parent)
    row = QHBoxLayout(line)
    row.setContentsMargins(0, 0, 0, 0)
    label = QLabel(line)
    label.setWordWrap(True)
    cancel = QPushButton("Cancel", line)
    cancel.setToolTip("Cancel: stop waiting for the server (nothing more is sent; a task "
                      "the box is working on is kept there)")
    cancel.clicked.connect(lambda: task_server.cancel_waits())
    row.addWidget(label, 1)
    row.addWidget(cancel)
    line.label = label
    parent.statusBar().addPermanentWidget(line, 1)
    parent._server_wait_line = line
    return line


def _show(parent: QWidget, event: str, message: str) -> None:
    try:
        if not _alive(parent) or not callable(getattr(parent, "statusBar", None)):
            print(f"[server wait] {message or event}")
            return
        from PyQt6 import sip
        if event == "waiting":
            line = _line(parent)
            line.label.setText(message)
            line.show()
        else:
            line = getattr(parent, "_server_wait_line", None)
            if line is not None and not sip.isdeleted(line):
                line.hide()
    except Exception as e:                 # an exception escaping a slot aborts PyQt6
        print(f"[server wait] {type(e).__name__}")


def _ask_key(parent: QWidget, address: str) -> None:
    """Open the A server… box for the key, once, while the window is up."""
    try:
        if not _alive(parent) or not parent.isVisible():
            print("[task server] a server wants a key: Settings ▸ Task Routing ▸ "
                  "A server…")
            return
        from PyQt6 import sip
        open_box = getattr(parent, "_server_key_box", None)
        if open_box is not None and not sip.isdeleted(open_box) and open_box.isVisible():
            return
        from src.ui.task_server_dialog import ask_for_key
        parent._server_key_box = ask_for_key(address, parent)
    except Exception as e:
        print(f"[task server] key box not opened: {type(e).__name__}")
