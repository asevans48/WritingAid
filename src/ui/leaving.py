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
    from src.ui import project_screens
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
