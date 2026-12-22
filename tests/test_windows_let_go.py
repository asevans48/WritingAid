"""``tests/conftest.py`` closes the windows a test let go of: left open, they
made the full suite three times slower (19 Dec)."""

import pytest
from PyQt6 import sip
from PyQt6.QtWidgets import QApplication, QComboBox, QVBoxLayout, QWidget

from tests.conftest import _close_windows


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def test_a_window_let_go_is_deleted_and_another_is_not(app):
    gone, stays = QWidget(), QWidget()
    inside = QWidget(gone)
    gone.deleteLater()
    app.processEvents()
    assert not sip.isdeleted(gone)               # why it has to be done by hand
    _close_windows(every=False)
    assert sip.isdeleted(gone) and sip.isdeleted(inside)
    assert not sip.isdeleted(stays)
    _close_windows(every=True)                   # at the end of the file
    assert sip.isdeleted(stays)


def test_a_lists_popup_goes_with_its_window(app):
    """Qt's own windows give no word that they have gone: asking one whose
    window was just deleted stopped the run."""
    windows = []
    for _ in range(20):
        w = QWidget()
        box = QComboBox()
        box.addItems(["one", "two"])
        QVBoxLayout(w).addWidget(box)
        w.show()
        box.showPopup()
        box.hidePopup()
        w.deleteLater()
        windows.append(w)
    app.processEvents()
    _close_windows(every=False)
    assert all(sip.isdeleted(w) for w in windows)


def test_an_error_in_a_timer_is_told_and_the_run_goes_on(app, raised_in_qt):
    import time
    from PyQt6.QtCore import QTimer
    QTimer.singleShot(0, lambda: 1 / 0)
    end = time.monotonic() + 5
    while not raised_in_qt and time.monotonic() < end:
        app.processEvents()
    assert len(raised_in_qt) == 1 and "ZeroDivisionError" in raised_in_qt[0]


def test_no_test_loads_conftest_a_second_time():
    """``import conftest`` is another copy beside pytest's ``tests.conftest``:
    its hook took the place of the one above, and every later error inside Qt
    in that process went untold (20 Dec). ``from tests import conftest``. (A
    script run in a process of its own may.)"""
    import ast
    from pathlib import Path
    twice = []
    for p in sorted(Path(__file__).parent.glob("*.py")):
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            names = ([a.name for a in n.names] if isinstance(n, ast.Import)
                     else [n.module] if isinstance(n, ast.ImportFrom) and not n.level else [])
            if "conftest" in names:
                twice.append(f"{p.name}:{n.lineno}")
    assert twice == []


def test_a_label_qt_made_and_deleted_is_not_taken_for_what_came_after_it(app):
    """Where Qt deletes a label of its own, the next widget it makes may stand
    at the same address, and is then handed back as that old label. Asked for
    its words it reads another thing's memory: opening a project ended a whole
    worker so (20 Dec, ``people_ui.apply_list``)."""
    from types import SimpleNamespace
    from PyQt6.QtWidgets import QLabel, QListWidget, QScrollArea
    from src.ui import people_ui
    from src.ui.kind_words import kids

    class Screen(QWidget):
        pass
    screen = Screen()
    heading, lists = QLabel("Characters", screen), [QListWidget(screen) for _ in range(3)]
    screen.details_scroll = QScrollArea(screen)
    screen._project = SimpleNamespace()
    old = [sip.wrapinstance(sip.unwrapinstance(x.viewport()), QLabel) for x in lists]
    found = type(screen)._plain_find_children(screen, QLabel)           # the tests' own takes care
    assert len(found) == 4 and sum(w.inherits("QLabel") for w in found) == 1    # the trap
    assert kids(screen, QLabel) == [heading]
    people_ui.apply_list(screen)
    assert all(w.property(people_ui._ORIGINAL) is None for w in old)
    assert heading.property(people_ui._ORIGINAL) == "Characters"
    sip.delete(screen)


def test_every_look_through_a_windows_parts_is_kinds():
    """E.11 (c), round 244: of any kind, not labels alone."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "src"
    assert [p.name for p in sorted(root.rglob("*.py"))
            if not p.name.startswith("._") and p.name != "kind_words.py"
            and ".findChildren(" in p.read_text(encoding="utf-8")] == []


def test_kids_by_name_and_the_first_of_them(app):
    from PyQt6.QtWidgets import QFrame, QTextBrowser, QVBoxLayout
    from src.ui.kind_words import kid, kids
    from src.ui.ui_kit import FlowLayout

    class Card(QFrame):
        pass
    screen = QWidget()
    lay = QVBoxLayout(screen)
    card, other = Card(screen), QFrame(screen)
    card.setObjectName("card")
    flow = FlowLayout()
    lay.addLayout(flow)
    assert kids(screen, QFrame, "card") == [card] and kids(screen, Card) == [card]
    assert set(kids(screen, QFrame)) == {card, other}
    assert kids(screen, FlowLayout) == [flow]             # one of the app's own kinds
    assert kid(screen, Card) is card and kid(screen, QTextBrowser) is None
    sip.delete(screen)


# ── src/ui/soon.py ────────────────────────────────────────────────────

def test_soon_does_it_unless_what_it_needs_has_gone(app):
    from PyQt6.QtTest import QTest
    from src.ui.soon import soon
    done, here, gone = [], QWidget(), QWidget()
    soon(lambda: done.append("here"), here)
    soon(lambda: done.append("gone"), here, gone)
    soon(lambda: done.append("plain"), "not a widget", None)
    sip.delete(gone)
    QTest.qWait(20)
    assert done == ["here", "plain"]


def test_no_new_timer_touches_a_window_without_looking():
    """``QTimer.singleShot(n, lambda: …)`` on something of a window's is
    ``soon(…)`` instead. These look for themselves."""
    import re
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "src" / "ui"
    found = {p.relative_to(root).as_posix() for p in root.rglob("*.py")
             if p.name != "soon.py" and re.search(r"QTimer\.singleShot\([^,]+, lambda", p.read_text(encoding="utf-8"))}
    assert found == {"answer_scores_ui.py", "beside_window.py", "chat_side.py", "fix_all.py",
                     "manuscript_editor.py", "passage_changes.py", "release_calendar_ui.py",
                     "review_cards.py", "source_links_ui.py", "timeline_links_ui.py",
                     "video_studio/bring_in_ui.py", "window_start.py"}
