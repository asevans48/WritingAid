"""A tool window opens windowed on a Mac, at the largest size the screen
holds, never maximized (2 Dec: "there is a glitch on mac where the screen
goes blank")."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _window(min_w=800, min_h=600):
    from PyQt6.QtWidgets import QLabel, QMainWindow
    w = QMainWindow()
    w.setCentralWidget(QLabel("Write"))
    w.setMinimumSize(min_w, min_h)
    return w


def test_on_a_mac_it_fills_the_screen_without_being_maximized(app):
    from PyQt6.QtCore import Qt
    from src.ui import window_start as ws
    w = _window()
    w.setWindowState(Qt.WindowState.WindowMaximized)            # as if it asked to be
    try:
        ws.show_windowed(w, platform="darwin")
        app.processEvents()
        avail = ws.screen_for().availableGeometry()
        assert w.isVisible()
        assert not (w.windowState() & (Qt.WindowState.WindowMaximized
                                       | Qt.WindowState.WindowFullScreen))
        assert w.geometry() == ws.windowed_rect(avail)
        assert avail.contains(w.frameGeometry())                 # the whole frame on screen
        assert w.width() < avail.width() and w.height() < avail.height()   # not the zoomed size
        assert w.width() >= avail.width() - 2 * ws.INSET - 1     # but as large as it can be
    finally:
        w.close()


def test_a_minimum_larger_than_the_screen_gives_way(app):
    from src.ui import window_start as ws
    w = _window(10_000, 10_000)
    try:
        ws.show_windowed(w, platform="darwin")
        app.processEvents()
        avail = ws.screen_for().availableGeometry()
        assert w.width() <= avail.width() and w.height() <= avail.height()
    finally:
        w.close()


def test_elsewhere_it_only_shows_the_window(app):
    from src.ui import window_start as ws
    w = _window()
    w.resize(900, 650)
    try:
        ws.show_windowed(w, platform="linux")
        app.processEvents()
        assert w.isVisible() and (w.width(), w.height()) == (900, 650)
    finally:
        w.close()


def test_it_opens_on_the_launchers_screen(app):
    from PyQt6.QtWidgets import QWidget
    from src.ui import window_start as ws
    launcher = QWidget()
    launcher.show()
    try:
        assert ws.screen_for(launcher) is launcher.screen()
        hidden = QWidget()
        assert ws.screen_for(hidden) is not None                 # the pointer's, else the main one
    finally:
        launcher.close()


def test_main_opens_each_tool_window_this_way():
    from pathlib import Path
    src = (Path(__file__).resolve().parent.parent / "main.py").read_text(encoding="utf-8")
    assert src.count("show_windowed(") == 4                     # --writer, Write, Training, Hub
