"""Saving never fails because one screen's box was already closed (2 Dec:
"Failed to save project: wrapped C/C++ object of type QLineEdit has been
deleted")."""

import os
from types import SimpleNamespace as NS

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


class _Screen:
    def __init__(self, value):
        self.value = value

    def get_data(self):
        return self.value


def _mw(app, world_box):
    from PyQt6.QtWidgets import QMainWindow
    project = NS(worldbuilding="old world", characters=["old"], story_planning="old plot",
                 manuscript="ms", generated_images=[], agent_contacts=[], prose_profile="pp",
                 iter_manuscripts=lambda: [(None, "ms")])

    class World:
        def get_data(self):
            return world_box.text()                     # a closed box: RuntimeError

    mw = QMainWindow()
    mw.current_project = project
    mw.worldbuilding_widget = World()
    mw.characters_widget = _Screen(["Mara Vell"])
    mw.story_planning_widget = _Screen("new plot")
    mw.manuscript_editor = NS(get_manuscript=lambda: "ms")
    mw.image_generator = _Screen(["img"])
    mw.agent_manager = _Screen(["agent"])
    mw.prose_profile_widget = _Screen("new pp")
    return mw, project


def test_a_closed_box_keeps_that_screens_last_state_and_the_rest_is_saved(app):
    from PyQt6 import sip
    from PyQt6.QtWidgets import QLineEdit
    from src.ui import save_guard
    box = QLineEdit("x")
    sip.delete(box)                                     # as Qt deletes a page's box
    mw, p = _mw(app, box)
    passed = save_guard.collect(mw)
    assert len(passed) == 1 and passed[0].startswith("World (")
    assert p.worldbuilding == "old world"               # kept, not cleared
    assert p.characters == ["Mara Vell"] and p.story_planning == "new plot"
    assert p.prose_profile == "new pp" and p.generated_images == ["img"]   # after it: still saved
    save_guard.say(mw)
    assert "Kept the last state of World" in mw.statusBar().currentMessage()


def test_any_other_error_still_stops_the_save(app):
    from src.ui import save_guard
    mw, p = _mw(app, None)

    class Broken:
        def get_data(self):
            raise ValueError("a real problem")
    mw.worldbuilding_widget = Broken()
    with pytest.raises(ValueError):
        save_guard.collect(mw)


def test_removing_a_character_lets_its_page_go(app, monkeypatch):
    from PyQt6.QtWidgets import QMessageBox
    from src.models.project import Character
    from src.ui.characters_widget import CharactersWidget
    monkeypatch.setattr(QMessageBox, "question",
                        staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
    w = CharactersWidget()
    w.load_data([Character(id="c1", name="Mara", character_type="protagonist"),
                 Character(id="c2", name="Ivo", character_type="supporting")])
    w.character_list.setCurrentRow(0)
    w.current_character_widget.name_edit.setText("Mara Vell")
    w.character_list.setCurrentRow(1)
    w._remove_character()
    assert w.current_character_widget is None
    assert [c.name for c in w.get_data()] == ["Mara Vell"]


def test_the_main_window_gathers_through_the_guard():
    from pathlib import Path
    src = (Path(__file__).resolve().parent.parent / "src/ui/main_window.py").read_text(
        encoding="utf-8")
    body = src.split("def _collect_project_data")[1].split("\n    def ")[0]
    assert "save_guard.collect(self)" in body and ".get_data()" not in body
