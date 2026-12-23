"""Tell the writer, once, when a stored file could not be read (piece 0.4).

``safe_store`` sets an unreadable file aside and raises one notice per file.
Notices can come from background threads, so they travel to the main window
through a Qt signal (queued across threads) and are shown there.
"""

from __future__ import annotations

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QMessageBox, QWidget

from src.data import safe_store


class _StoreNotice(QObject):
    notice = pyqtSignal(str)

    def gone(self, *_a) -> None:
        """The window is closing: stop sending it notices (a notice shown over a
        deleted window aborts Qt). Later notices wait, as before install."""
        global _bridge
        if _bridge is self:
            _bridge = None
            safe_store.set_notifier(None)


_bridge = None


def install(parent: QWidget) -> None:
    """Show safe_store's notices over ``parent`` (the main window)."""
    global _bridge
    bridge = _StoreNotice(parent)
    bridge.notice.connect(lambda message: _show(parent, message))
    _bridge = bridge                       # keep it alive with the window
    emit = bridge.notice.emit
    safe_store.set_notifier(emit)
    # A method of the bridge, never an inner function (round 299): one was
    # emptied when Python collected the window in a ring, and Qt then
    # called it as the window went (a segmentation fault).
    parent.destroyed.connect(bridge.gone)


def _show(parent: QWidget, message: str) -> None:
    try:
        from PyQt6 import sip
        from PyQt6.QtWidgets import QApplication
        if (QApplication.instance() is None   # no app left (shutting down): a box would abort
                or sip.isdeleted(parent)):   # closed meanwhile: nothing to show it over
            print(f"[store-notice] {message}")
            return
        box = QMessageBox(parent)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle("A saved file could not be read")
        box.setText(message)
        box.setInformativeText("Nothing was overwritten. The unreadable copy is still in "
                               "the folder if you want to recover it.")
        box.setStandardButtons(QMessageBox.StandardButton.Ok)
        box.open()                         # not modal-blocking
        bar = getattr(parent, "statusBar", None)
        if callable(bar):
            bar().showMessage(message, 15000)
    except Exception as e:                 # an exception escaping a slot aborts PyQt6
        print(f"[store-notice] {e}")


def focus_if_alive(widget) -> None:
    """Give ``widget`` the focus unless Qt has deleted it meanwhile (a
    focus call queued by ``open_chapter`` can land after a manuscript
    switch has rebuilt the editor; found by G.1's harness)."""
    from PyQt6 import sip
    from PyQt6.QtCore import Qt
    try:
        if widget is not None and not sip.isdeleted(widget):
            widget.setFocus(Qt.FocusReason.OtherFocusReason)
    except RuntimeError:
        pass
