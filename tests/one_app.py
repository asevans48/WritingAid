"""The one ``QApplication`` of a test process (LF.15).

The app makes its application once and keeps it for as long as it runs. The
tests made one for each file, or for each test, and let it go again: over a
hundred in a run, and a window made in the wrong moment then found none and
ended the worker (24 Dec, three times). ``tests/conftest.py`` asks for it
before the first test, and nothing lets it go. A test that wants it says
``QApplication.instance()``; ``tests/test_one_app.py`` refuses another."""

from __future__ import annotations

from typing import Any, Dict

_KEPT: Dict[str, Any] = {}


def one_app() -> Any:
    """The application: made the first time, the same one after that."""
    if "app" not in _KEPT:
        from PyQt6.QtWidgets import QApplication
        app = _KEPT["app"] = QApplication.instance() or QApplication([])
        _KEPT["as made"] = _look(app)
    return _KEPT["app"]


def _look(app: Any) -> tuple:
    return app.styleSheet(), app.font(), app.palette(), app.quitOnLastWindowClosed()


def finish_deleting() -> None:
    """What was asked to go later goes now, as in the app's own loop. Some
    windows are only Qt's by then (their Python side went in a thread, or
    before them); they went with the application before, and one file left
    ten thousand widgets to those after it."""
    from PyQt6.QtCore import QEvent
    if "app" in _KEPT:
        _KEPT["app"].sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


def as_made() -> None:
    """The look a file gave it is taken off, as it went with the application
    before: the next file starts with a plain one."""
    if "app" not in _KEPT:
        return
    app, (sheet, font, palette, quits) = _KEPT["app"], _KEPT["as made"]
    if app.styleSheet() != sheet:
        app.setStyleSheet(sheet)
    if app.font() != font:
        app.setFont(font)
    if app.palette() != palette:
        app.setPalette(palette)
    app.setQuitOnLastWindowClosed(quits)
    while app.overrideCursor() is not None:
        app.restoreOverrideCursor()
