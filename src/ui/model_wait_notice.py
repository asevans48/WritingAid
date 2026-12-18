"""The status-bar line while a model action waits for the on-device model (M.1).

When a measurement script (or another copy of the app) holds the on-device
model, an action that needs it waits in its background thread
(``device_lock.acquire``). The window says so where model progress already
shows, its status bar: "The model is busy with a measurement. This will
start when it ends." with **Cancel**. The line goes when the wait ends. The
notices come from background threads, so they travel through a queued Qt
signal. Nothing is added to the window until a wait happens.
"""

from __future__ import annotations

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

_bridge = None


class _Bridge(QObject):
    event = pyqtSignal(str, object)


def install(parent: QWidget) -> None:
    """Mark this process as the app and show its waits in ``parent``'s
    status bar."""
    global _bridge
    from src.ai import device_lock
    device_lock.set_role("app", "the app")
    bridge = _Bridge(parent)
    bridge.event.connect(lambda ev, holder: _show(parent, ev, holder))
    _bridge = bridge
    device_lock.set_notifier(_notify)


def _notify(event: str, holder) -> None:
    """Pass a wait to the window, or, once its window is gone, let go.

    J.14: this used to let go from the window's ``destroyed`` signal. A
    window freed by Python's collector (a test's window left in a
    reference cycle) emits it while its wrapper is half taken apart, and
    PyQt handing the dying window to the slot is the likeliest cause of the
    worker crash of A.53 (e), whose last frame was that slot. Checking here
    needs no slot on the dying window."""
    global _bridge
    from PyQt6 import sip
    from src.ai import device_lock
    bridge = _bridge
    if bridge is None or sip.isdeleted(bridge):
        _bridge = None
        device_lock.set_notifier(None)
        device_lock._say(event, holder)          # said on the console, as with no window
        return
    bridge.event.emit(event, holder)


def _line(parent: QWidget):
    line = getattr(parent, "_model_wait_line", None)
    if line is not None:
        return line
    from src.ai import device_lock
    line = QWidget(parent)
    row = QHBoxLayout(line)
    row.setContentsMargins(0, 0, 0, 0)
    label = QLabel(line)
    label.setWordWrap(True)
    cancel = QPushButton("Cancel", line)
    cancel.setToolTip("Cancel: stop waiting for the model (the action does not run)")
    cancel.clicked.connect(lambda: device_lock.cancel_waits())
    row.addWidget(label, 1)
    row.addWidget(cancel)
    line.label = label
    parent.statusBar().addPermanentWidget(line, 1)
    parent._model_wait_line = line
    return line


def _show(parent: QWidget, event: str, holder) -> None:
    try:
        from PyQt6 import sip
        from PyQt6.QtWidgets import QApplication
        from src.ai import device_lock
        if QApplication.instance() is None or sip.isdeleted(parent) \
                or not callable(getattr(parent, "statusBar", None)):
            print(f"[model lock] {event}")
            return
        if event == "waiting":
            line = _line(parent)
            line.label.setText(device_lock.busy_message(holder or {}))
            line.show()
        else:
            line = getattr(parent, "_model_wait_line", None)
            if line is not None and not sip.isdeleted(line):
                line.hide()
    except Exception as e:                 # an exception escaping a slot aborts PyQt6
        print(f"[model lock] {e}")
