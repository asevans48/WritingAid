"""6 Dec, the writer's request: near the model's limit, compaction is
offered by a pop-up before the chat compacts itself."""

from types import SimpleNamespace as NS

import pytest

from tests.test_chat_sessions import _Host, _say


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _used(h, used, room=200_000):
    h._chat_worker = NS(usage=(used, room))


def test_the_pop_up_comes_once_between_three_fifths_and_three_quarters(app, tmp_path,
                                                                        monkeypatch):
    from src.ui import chat_sessions_ui as ui
    asked = []
    monkeypatch.setattr(ui, "ASK", lambda mw, c: asked.append((c.used, c.room)))
    h = _Host(tmp_path / "P.writerproj")
    ui.attach(h)
    _say(h, "Who keeps the light?", "Nell Darrow.")
    _used(h, 100_000)
    ui.after_reply(h, "")
    assert asked == []                                     # half: nothing
    _used(h, 125_000)
    ui.after_reply(h, "")
    assert len(asked) == 1 and asked[0][1] == 200_000
    _used(h, 130_000)
    ui.after_reply(h, "")
    assert len(asked) == 1                                 # once
    h._chats.active.compactions += 1                       # after a compaction it may ask again
    ui.after_reply(h, "")
    assert len(asked) == 2


def test_at_three_quarters_it_still_compacts_by_itself(app, tmp_path, monkeypatch):
    from src.ui import chat_sessions_ui as ui
    asked, compacted = [], []
    monkeypatch.setattr(ui, "ASK", lambda mw, c: asked.append(c))
    monkeypatch.setattr(ui, "compact_now", lambda mw, auto=False: compacted.append(auto))
    h = _Host(tmp_path / "P.writerproj")
    ui.attach(h)
    _say(h, "Who keeps the light?", "Nell Darrow.")
    _used(h, 160_000)
    ui.after_reply(h, "")
    assert compacted == [True] and asked == []


def test_the_pop_up_offers_compact_now_and_not_now(app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QMessageBox
    from src.ui import chat_sessions_ui as ui
    from src.ai import chat_sessions as cs
    compacted = []
    monkeypatch.setattr(ui, "compact_now", lambda mw, auto=False: compacted.append(auto))
    from PyQt6.QtWidgets import QWidget
    mw = QWidget()
    try:
        ui._ask_box(mw, cs.Chat(title="t", used=125_000, room=200_000))
        box = next(w for w in mw.findChildren(QMessageBox))
        words = [b.text() for b in box.buttons()]
        assert set(words) == {"Compact now", "Not now"}
        assert "125,000 / 200,000" in box.text()
        assert not box.isModal() or box.windowModality().name != "ApplicationModal"
        now = next(b for b in box.buttons() if b.text() == "Compact now")
        now.click()
        assert compacted == [False]
    finally:
        for b in mw.findChildren(QMessageBox):
            b.close()
        mw.deleteLater()
