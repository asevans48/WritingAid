"""The "a saved file could not be read" notice never aborts Qt (27 Nov).

A notice is kept app-wide. Shown over a window that has closed, or with no
application left (shutting down), a message box aborts the whole process;
found when ``test_project_kind`` ran before ``test_readiness``."""

from __future__ import annotations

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
