"""LF.15: the tests keep one ``QApplication``, as the app does
(``tests/one_app.py``). Read, not run: a file that makes another, or ends the
one there is, is named here."""

import ast
import gc
import warnings
from pathlib import Path

from tests import one_app

TESTS = Path(__file__).resolve().parent
KINDS = {"QApplication", "QGuiApplication", "QCoreApplication"}
#: What a test calls the application by.
NAMES = {"app", "qapp", "_app", "_APP", "application"}


def _said(node):
    return node.attr if isinstance(node, ast.Attribute) else getattr(node, "id", "")


def _the_app(node):
    """``app``, or ``QApplication.instance()``."""
    if isinstance(node, ast.Call):
        return _said(node.func) == "instance" and _said(node.func.value) in KINDS
    return isinstance(node, ast.Name) and node.id in NAMES


def _faults(source):
    """The lines that make an application, or delete the one there is. (Code
    in a string is for a process of its own.)"""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        tree = ast.parse(source)
    found = []
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call):
            continue
        name = _said(n.func)
        if (name in KINDS
                or name == "delete" and any(_the_app(a) for a in n.args)
                or name in ("deleteLater", "shutdown") and _the_app(n.func.value)):
            found.append(n.lineno)
    return sorted(found)


def test_the_watch_finds_one():
    assert _faults("app = QApplication.instance() or QApplication([])") == [1]
    assert _faults("import x\nx.QtWidgets.QApplication(sys.argv)\nQCoreApplication([])") == [2, 3]
    assert _faults("sip.delete(app)\nqapp.deleteLater()\nQApplication.instance().shutdown()") == [1, 2, 3]
    assert _faults("app = QApplication.instance()\nCODE = 'app = QApplication([])'\nw.deleteLater()") == []


def test_no_test_makes_an_application_or_ends_it():
    """Take ``QApplication.instance()``: ``conftest.py`` made it before the
    first test. For code run outside pytest: ``one_app.one_app()``."""
    found = {p.relative_to(TESTS).as_posix(): lines for p in sorted(TESTS.rglob("*.py"))
             if not p.name.startswith("._") and (lines := _faults(p.read_text(encoding="utf-8")))}
    assert set(found) == {"one_app.py"}, found


def test_it_is_there_with_nobody_holding_it():
    from PyQt6 import sip
    from PyQt6.QtWidgets import QApplication
    gc.collect()
    app = QApplication.instance()
    assert app is one_app.one_app() and not sip.isdeleted(app)


def test_what_python_let_go_in_a_thread_is_deleted_at_the_end_of_the_file():
    """PyQt leaves such a thing to Qt, for later. So went the application the
    tests shared (24 Dec), under the test that came next; a window still may."""
    from threading import Thread
    from PyQt6.QtWidgets import QApplication, QMenu, QWidget
    one_app.finish_deleting()
    before = len(QApplication.allWidgets())
    window = QWidget()
    QMenu(window)
    held = [window]
    del window
    let_go = Thread(target=held.clear)
    let_go.start()
    let_go.join()
    assert len(QApplication.allWidgets()) == before + 2             # nobody's, and still there
    one_app.finish_deleting()
    assert len(QApplication.allWidgets()) == before
    assert QApplication.instance() is one_app.one_app()


def test_the_next_file_starts_with_a_plain_one():
    """What a file set on the application went with it before."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QColor, QCursor, QFont, QPalette
    app = one_app.one_app()
    one_app.as_made()
    was = one_app._look(app)
    app.setStyleSheet("QLabel { color: #123456; }")
    app.setFont(QFont(app.font().family(), app.font().pointSize() + 5))
    pal = QPalette(app.palette())
    pal.setColor(QPalette.ColorRole.Window, QColor("#123456"))
    app.setPalette(pal)
    app.setQuitOnLastWindowClosed(not was[3])
    app.setOverrideCursor(QCursor(Qt.CursorShape.WaitCursor))
    assert all(a != b for a, b in zip(one_app._look(app), was))
    one_app.as_made()
    assert one_app._look(app) == was and app.overrideCursor() is None
