"""The watcher for a quit from outside the app (S.25b; ``leaving.py`` says
what each way asks). A child of the main window: it goes with the window, and
Qt drops a deleted filter from the application's list; ``let_go`` removes it
sooner, when the window is destroyed."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import QEvent, QObject


class OutsideQuit(QObject):
    def __init__(self, mw: Any, app: Any):
        super().__init__(mw)
        self._mw, self._app, self._asking = mw, app, False
        app.installEventFilter(self)
        app.commitDataRequest.connect(self.session_ends)
        mw.destroyed.connect(self.let_go)

    def let_go(self, *_a) -> None:
        from PyQt6 import sip
        app = self._app
        if app is None or sip.isdeleted(app):
            return
        self._app = None
        app.removeEventFilter(self)
        try:
            app.commitDataRequest.disconnect(self.session_ends)
        except (TypeError, RuntimeError):
            pass

    def _window(self) -> Any:
        from PyQt6 import sip
        mw = self._mw
        return None if mw is None or sip.isdeleted(mw) else mw

    def eventFilter(self, obj, event):  # noqa: N802 (Qt's name)
        if event.type() != QEvent.Type.Quit or self._app is None:
            return False
        from PyQt6 import sip
        if sip.unwrapinstance(obj) != sip.unwrapinstance(self._app):
            return False
        mw = self._window()
        if mw is None:
            return False
        if self._asking:                          # a second quit while the first is being asked
            event.ignore()
            return True
        self._asking = True
        try:
            from src.ui import leaving
            kept = leaving.on_outside_quit(mw)
        except Exception as e:                    # noqa: BLE001: never escape the event loop
            print(f"[quit] {e}")
            kept = False
        finally:
            self._asking = False
        if kept:
            return False                          # Qt goes on: the windows shown are asked by their close
        event.ignore()                            # refused: the app stays as it was
        return True

    def session_ends(self, manager) -> None:
        mw = self._window()
        if mw is None or self._asking:
            return
        self._asking = True
        try:
            from src.ui import leaving
            leaving.on_session_end(mw, manager)
        except Exception as e:                    # noqa: BLE001
            print(f"[session end] {e}")
        finally:
            self._asking = False
