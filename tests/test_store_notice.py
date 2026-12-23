"""The "a saved file could not be read" notice never aborts Qt (27 Nov).

A notice is kept app-wide. Shown over a window that has closed, or with no
application left (shutting down), a message box aborts the whole process;
found when ``test_project_kind`` ran before ``test_readiness``."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
from PyQt6.QtWidgets import QApplication, QWidget

from src.data import safe_store
from src.ui import store_notice


@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _restore_notifier():
    yield
    safe_store.set_notifier(None)


def test_a_closed_window_stops_getting_notices(app):
    w = QWidget()
    store_notice.install(w)
    assert safe_store._notifier is not None
    w.deleteLater()
    del w
    for _ in range(3):
        app.processEvents()
    from PyQt6.QtCore import QCoreApplication, QEvent
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    assert safe_store._notifier is None           # later notices wait, as before install


def test_no_box_over_a_deleted_window_or_without_an_app(app, monkeypatch, capsys):
    from PyQt6 import sip
    w = QWidget()
    monkeypatch.setattr(sip, "isdeleted", lambda obj: True)
    store_notice._show(w, "x.json was set aside")
    assert "x.json was set aside" in capsys.readouterr().out
    monkeypatch.undo()
    monkeypatch.setattr(QApplication, "instance", staticmethod(lambda: None))
    store_notice._show(w, "y.json was set aside")
    assert "y.json was set aside" in capsys.readouterr().out


def test_a_queued_focus_on_a_deleted_editor_is_skipped(app):
    from PyQt6 import sip
    from PyQt6.QtWidgets import QTextEdit
    w = QTextEdit()
    sip.delete(w)
    store_notice.focus_if_alive(w)        # no RuntimeError
    store_notice.focus_if_alive(None)


_WINDOWS_IN_A_RING = """
import gc
from PyQt6.QtWidgets import QApplication, QMainWindow
app = QApplication([])
from src.ui import {name}
class Ring:
    pass
for _ in range(200):
    r = Ring(); w = QMainWindow(); w.r = r; r.w = w      # a ring, as a window makes
    {name}.install(w)
    del r, w
gc.collect()
print("whole")
"""


@pytest.mark.parametrize("name", ["store_notice", "model_notice", "server_notice"])
def test_a_window_thrown_away_in_a_ring_does_not_end_the_app(name):
    """Round 299: the window's ``destroyed`` went to an inner function, which
    Python could empty when it collected the window in a ring while Qt still
    called it. All three ended the process before the mend (a segmentation
    fault, "line ??? in gone"). Run apart, since the fault ends the process."""
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as home:
        env = dict(os.environ, HOME=home, QT_QPA_PLATFORM="offscreen", PYTHONPATH=str(root))
        out = subprocess.run([sys.executable, "-c", _WINDOWS_IN_A_RING.format(name=name)],
                             env=env, cwd=str(root), capture_output=True, text=True, timeout=120)
    assert out.returncode == 0 and out.stdout.strip().endswith("whole"), out.stderr[-1500:]


def test_the_closed_windows_bridge_lets_go_of_the_notices(app):
    """The method that replaced the inner function does what it did."""
    from PyQt6 import sip
    from src.ai import task_server
    from src.ui import model_notice, server_notice
    w = QWidget()
    store_notice.install(w)
    model_notice.install(w)
    assert store_notice._bridge is not None and model_notice._bridge is not None
    sip.delete(w)
    assert store_notice._bridge is None and safe_store._notifier is None
    assert model_notice._bridge is None and server_notice._bridge is None
    assert task_server._notifier is None and task_server._wait_notifier is None
