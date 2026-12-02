"""D.8, last session: the harness counts the coloured buttons a screen
shows, however the screen coloured them, and the timeline's colours come
from the theme (the colour guard itself is in test_hand_colours.py)."""

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_a_coloured_button_is_counted_and_a_plain_one_is_not(app):
    import harness_main_buttons as hm
    from PyQt6.QtWidgets import QHBoxLayout, QPushButton, QWidget
    from src.ui import ui_kit
    top = QWidget()
    row = QHBoxLayout(top)
    main = ui_kit.main_button("Generate")
    plain = ui_kit.plain(QPushButton("Cancel"))
    hidden = ui_kit.main_button("Elsewhere")
    for b in (main, plain, hidden):
        row.addWidget(b)
    hidden.hide()
    top.resize(400, 60)
    top.show()
    app.processEvents()
    assert hm.measure(top) == ["Generate"]
    top.close()


def test_two_coloured_buttons_are_a_problem_unless_allowed():
    import harness_main_buttons as hm
    results = {"1440x900": {"screens": {"a": {"main_buttons": ["Save", "Send"]},
                                        "b": {"main_buttons": ["Save"]}}}}
    assert len(hm.problems(results)) == 1 and "a:" in hm.problems(results)[0]
    hm.ALLOWED["a"] = "a reason"
    try:
        assert hm.problems(results) == [] and "allowed" in hm.summary(results)[0]
    finally:
        del hm.ALLOWED["a"]
