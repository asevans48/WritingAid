"""Going on from a project only when its writing is kept (20 Dec).

Before another project opens, a new one is made, the window closes or the app
quits, the writer is asked Save, Discard or Cancel
(``MainWindow._confirm_unsaved_changes``). Save used to mean "go on", whether
or not anything had been saved: with the file box cancelled, or the save
failing, the work was dropped. Now:

* **nothing saved** (the file box or the "another project is in this folder"
  box cancelled, or the save failed and said so): stay here;
* **saved, but for a part** (a screen whose box had already closed, the plots
  or Studios file that could not be written, a draft open beside): the writer
  is told which and chooses; staying is the button already chosen;
* **saved:** go on.

Checkpoints are the other way the open project is replaced: one put back
takes the place of what is in the window, so what is in the window is saved
first, and the writer is told when it could not be.
"""

from __future__ import annotations

from typing import Any, List

STAY, GO_ON = "stay", "go on"


def saved(mw: Any) -> bool:
    """Save was chosen: True when the window may go on."""
    from src.ui import project_screens
    missed = project_screens.finish(mw)           # the drafts beside and the outline first
    if not mw._save_project():
        return False
    missed += not_kept(mw)
    return not missed or ask(
        mw, "The project was saved, but not all of it.",
        "Not kept as last typed: " + ", ".join(missed) + ".",
        "Go On Without Them") == GO_ON


def not_kept(mw: Any) -> List[str]:
    """What the save just made had to leave out. (A screen that never held the
    project, ``save_guard.UNFILLED``, was shut: nothing was typed there.)"""
    from src.ui import save_guard
    return list(save_guard.LAST) + list(
        getattr(getattr(mw, "current_project", None), "_side_not_written", None) or [])


def for_checkpoints(mw: Any) -> bool:
    """Before the checkpoints open: everything in the window is on disk, or
    the writer has said to go on without it."""
    from src.ui import deleted_erasing, project_screens
    deleted_erasing.stop(mw)                      # LF.26: nothing goes while a copy is made or put back
    missed = project_screens.finish(mw)
    try:
        mw._collect_project_data()
        mw.current_project.save_project(mw.current_project.project_path)
    except Exception as e:                        # noqa: BLE001
        print(f"[checkpoints] save before open failed: {e}")
        return ask(mw, "The project could not be saved first.",
                   f"{e}\n\nA checkpoint made now would not have your latest words, and one "
                   "put back would replace them.", "Open Checkpoints Anyway") == GO_ON
    missed += not_kept(mw)
    return not missed or ask(
        mw, "The project was saved, but not all of it.",
        "Not kept as last typed: " + ", ".join(missed) + ".\n\nA checkpoint put back now "
        "would replace them.", "Open Checkpoints Anyway") == GO_ON


def ask(mw: Any, text: str, more: str, go_on: str) -> str:
    """STAY, unless the writer presses the other button. With no one to ask,
    STAY."""
    from PyQt6.QtWidgets import QApplication, QMessageBox
    if QApplication.instance() is None:
        return STAY
    box = QMessageBox(mw)
    box.setIcon(QMessageBox.Icon.Warning)
    box.setWindowTitle("Not Everything Was Saved")
    box.setText(text)
    box.setInformativeText(more)
    stay = box.addButton("Stay Here", QMessageBox.ButtonRole.RejectRole)
    go = box.addButton(go_on, QMessageBox.ButtonRole.DestructiveRole)
    box.setDefaultButton(stay)
    box.setEscapeButton(stay)
    box.exec()
    return GO_ON if box.clickedButton() is go else STAY


def quit_app(mw: Any) -> bool:
    """The tray's Exit (S.25). It asked Save, Discard or Cancel itself and
    then called ``QApplication.quit()``, which in Qt 6 closes every window
    still shown, so the window's own ``closeEvent`` asked again; with the
    window hidden to the tray, ``closeEvent`` never ran at all (the Studio's
    last edit not flushed, a draft or a job not stopped). Now the window is
    closed first, shown or hidden: its ``closeEvent`` asks once and does
    everything a close does, and the app quits only when it closed. Cancel,
    or a save that kept nothing, leaves the app open as it was. No mark is
    kept between the two, so none can outlive a quit refused. True when the
    app was asked to quit."""
    if not _closed(mw):
        return False
    from PyQt6.QtWidgets import QApplication
    if QApplication.instance() is not None:
        QApplication.quit()                       # any other window shown is asked by its own close
    return True


def _closed(mw: Any) -> bool:
    """The window's own close (it asks, once, and does all a close does).
    Closed, it is no longer put away to the tray: nothing shows it again and
    a later quit leaves it be."""
    if not mw.close():
        return False
    mw._put_away = False
    return True


# ── A quit from outside the app (S.25b) ────────────────────────────────
#
# The Dock's Quit on a Mac, a logout or a shutdown reach Qt as the app being
# asked to end: a ``QEvent.Quit`` sent to the application (on a Mac through
# ``applicationShouldTerminate``; ignoring the event refuses the quit). Qt
# then closes only the windows shown, so a window hidden to the tray was never
# asked about saving and its close never ran. On Windows and Linux a session
# ending first sends ``commitDataRequest``, while the session manager can still
# let the app ask and cancel. Both now close the hidden window first, as the
# tray's Exit does; a window shown is left to Qt's own close (asked once).

def ask_on_outside_quit(mw: Any) -> Any:
    """One call line in ``MainWindow.__init__``: the watcher is the window's
    child, so it goes, and its filter with it, when the window goes."""
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance()
    if app is None:
        return None
    from src.ui.outside_quit import OutsideQuit
    return OutsideQuit(mw, app)


def on_outside_quit(mw: Any) -> bool:
    """The app is asked to end from outside. A window hidden to the tray is
    closed first (its close asks); False when it stayed open, so the quit is
    refused. A window shown, or closed already, is left to Qt."""
    if not getattr(mw, "_put_away", False) or mw.isVisible():
        return True
    return _closed(mw)


def on_session_end(mw: Any, manager: Any) -> None:
    """``commitDataRequest``: the computer is logging out or shutting down
    (Windows, Linux). When the session manager lets the app ask, the window,
    shown or hidden, is closed (asked once; the end's later quit then finds it
    closed) and the end is cancelled if the window stayed. When it may not
    ask, nothing is done: no dialog may hold it, and nothing is saved that the
    writer did not choose."""
    open_ = mw.isVisible() or getattr(mw, "_put_away", False)
    if not open_ or not getattr(mw, "current_project", None):
        return
    if not manager.allowsInteraction():
        return
    try:
        if not _closed(mw):
            manager.cancel()
    finally:
        manager.release()


def still_there(window: Any) -> bool:
    """The launcher's tile for a tool already open: its window comes to the
    front. One that is only hidden (the tray's Show/Hide) is shown again;
    before, another was made in its place and the writer's work in it was
    dropped. False for a window that was closed."""
    from PyQt6 import sip
    if sip.isdeleted(window):
        return False
    if not window.isVisible():
        if not getattr(window, "_put_away", False):
            return False
        window._put_away = False
        window.show()
    window.raise_()
    window.activateWindow()
    return True
