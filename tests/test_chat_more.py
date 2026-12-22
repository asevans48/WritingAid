"""The chat's head: three buttons and More ▾ (E.5;
docs/publishing/pieces/288-E.5-the-chats-head-three-buttons-and-more.md).
What each button does is proved where it always was (test_chat_sessions.py,
test_companion.py, test_reply_feedback.py); here, that each is reached from
the menu, as it is at that moment. No model."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

#: name on the chat -> its entry's words
ENTRY = {"new_chat_btn": "New chat", "clear_btn": "Clear", "delete_chat_btn": "Delete",
         "compact_btn": "Compact", "add_event_btn": "+ Arc event", "remember_btn": "📌 Remember",
         "preview_btn": "👁 Preview what is sent", "input_grow_btn": "Taller",
         "input_shrink_btn": "Shorter", "input_size_reset_btn": "Reset"}


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture
def chat(app):
    from src.ui.chat_widget import ChatWidget
    w = ChatWidget()
    w.resize(420, 700)
    w.show()
    w.add_message("You", "How many boats?")
    w.add_message("Assistant", "Count them twice.")
    w._current_conversation = [{"role": "user", "content": "How many boats?"},
                               {"role": "assistant", "content": "Count them twice."}]
    w.rating_widget.hide()
    app.processEvents()
    yield w
    w.hide()
    w.deleteLater()
    app.processEvents()


def _open(chat):
    """The menu as it opens: {words: action}, Prompt height's entries too."""
    menu = chat.more_btn.menu()
    menu.aboutToShow.emit()
    acts = [a for a in menu.actions() if not a.isSeparator()]
    acts += [a for sub in acts if sub.menu() is not None for a in sub.menu().actions()]
    assert len({a.text() for a in acts}) == len(acts)
    return {a.text(): a for a in acts}


def _in_view(chat):
    from PyQt6.QtWidgets import QPushButton, QToolButton
    return [b.text() for b in chat.findChildren((QPushButton, QToolButton)) if b.isVisible()]


def test_three_buttons_are_in_view(chat):
    assert sorted(_in_view(chat)) == sorted(["More ▾", "Send", "🎤"])
    for part in (chat.chats_combo, chat.mode_combo, chat.usage_label, chat.input_field,
                 chat.chat_history):
        assert part.isVisible()
    from PyQt6.QtWidgets import QLabel
    assert not [x.text() for x in chat.findChildren(QLabel)
                if x.isVisible() and "Prompt height" in x.text()]


def test_each_button_put_away_has_one_entry_that_clicks_it(app, chat):
    from PyQt6 import sip
    for name in ENTRY:                               # what each does is another file's test
        getattr(chat, name).clicked.disconnect()
    clicked = []
    for name in ENTRY:
        getattr(chat, name).clicked.connect(lambda _=False, n=name: clicked.append(n))
    entries = _open(chat)
    assert list(entries)[:8] == [*list(ENTRY.values())[:7], "Prompt height · " +
                                 chat.input_size_label.text()]
    for name, text in ENTRY.items():
        btn = getattr(chat, name)
        act = entries[text]
        assert sip.unwrapinstance(act.property("standsFor")) == sip.unwrapinstance(btn)
        assert act.toolTip() == btn.toolTip() and act.toolTip()
        btn.setEnabled(True)
        act.trigger() if act.isEnabled() else btn.click()
    assert clicked == list(ENTRY)


def test_the_menu_says_what_the_buttons_say_when_it_opens(chat):
    """Danger 6: off, renamed, or hidden by a mode."""
    from src.ui import chat_sessions_ui  # noqa: F401  (who does the renaming)
    _open(chat)
    chat.compact_btn.setEnabled(False)               # as chat_sessions_ui.compact_now
    chat.compact_btn.setText("Compacting…")
    now = _open(chat)
    assert "Compact" not in now and not now["Compacting…"].isEnabled()
    chat.compact_btn.setEnabled(True)
    chat.compact_btn.setText("Compact")
    assert _open(chat)["Compact"].isEnabled()
    chat.set_mode("interview")                       # nothing of it reaches story memory
    assert not {"📌 Remember", "+ Arc event"} & set(_open(chat))
    chat.set_mode("general")
    assert {"📌 Remember", "+ Arc event"} <= set(_open(chat))
    chat.add_event_btn.setVisible(False)             # a chat with no reply yet
    assert "+ Arc event" not in _open(chat)
    assert sorted(_in_view(chat)) == sorted(["More ▾", "Send", "🎤"])   # none came back


def test_prompt_height_works_from_the_menu(chat):
    rows = chat.input_field.visible_rows()
    _open(chat)["Taller"].trigger()
    taller = chat.input_field.visible_rows()
    assert taller > rows
    assert f"Prompt height · {taller} lines" in _open(chat)
    _open(chat)["Shorter"].trigger()
    assert chat.input_field.visible_rows() == rows
    _open(chat)["Taller"].trigger()
    _open(chat)["Reset"].trigger()
    from src.ui.chat_widget import _INPUT_ROWS_DEFAULT
    assert chat.input_field.visible_rows() == _INPUT_ROWS_DEFAULT


def test_a_conversation_works_from_the_box_and_send(app, chat):
    from PyQt6.QtWidgets import QPushButton
    sent, kept = [], []
    chat.message_sent.connect(lambda *a: (sent.append(a), chat.add_message("Assistant", "Two.")))
    chat.remember_requested.connect(kept.append)
    chat.input_field.setText("And the pier?")
    next(b for b in chat.findChildren(QPushButton) if b.text() == "Send").click()
    assert sent == [("And the pier?", "general", "")]
    assert "Two." in chat.chat_history.toPlainText() and chat.input_field.text() == ""
    _open(chat)["📌 Remember"].trigger()
    assert len(kept) == 1


@pytest.mark.parametrize("look", ["light", "nocturne"])
@pytest.mark.parametrize("width,scale", [(420, 1.0), (292, 1.0), (292, 1.5)])
def test_the_head_fits(app, look, width, scale):
    """No button narrower than its words, in a process of its own with the
    app's sheet on, as the harness draws it."""
    import json
    import subprocess
    import tempfile
    code = f"""
import json
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QApplication
app = QApplication([])
from src.ui import styles, chat_side
from src.ui.chat_widget import ChatWidget
font = QFont(app.font()); font.setPointSizeF(font.pointSizeF() * {scale}); app.setFont(font)
app.setStyleSheet(styles.get_modern_style())
chat = ChatWidget()
fit = chat_side._HeadFit(chat)
chat.resize({width}, 600)
chat.show()
app.processEvents()
more, head = chat.more_btn, chat.header_frame
m = more.menu(); m.aboutToShow.emit()
print(json.dumps([more.width() - more.fontMetrics().horizontalAdvance(more.text()),
                  head.width() - more.geometry().right(), chat.width(),
                  chat.remember_btn.text(), [a.text() for a in m.actions()]]))
"""
    with tempfile.TemporaryDirectory() as home:
        env = dict(os.environ, HOME=home, QT_QPA_PLATFORM="offscreen", WRITINGAID_THEME=look,
                   PYTHONPATH=str(ROOT))
        out = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True,
                             cwd=str(ROOT), timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    spare, right, got, remember, entries = json.loads(out.stdout.strip().splitlines()[-1])
    assert spare >= 4 and right >= 0 and got == width
    assert remember == "📌 Remember" and "📌 Remember" in entries      # never the short words


def test_if_the_menu_cannot_be_made_the_buttons_stay(app, monkeypatch):
    from src.ui import chat_more
    from src.ui.chat_widget import ChatWidget

    def no(*_a):
        raise RuntimeError("no menu")
    monkeypatch.setattr(chat_more, "fill", no)
    w = ChatWidget()
    w.show()
    app.processEvents()
    shown = _in_view(w)
    assert {"Clear", "New", "Delete", "Compact", "📌 Remember", "👁 Preview", "Send"} <= set(shown)
    assert "More ▾" not in shown
    w.hide()
    w.deleteLater()


def test_the_lines_of_the_list_are_in_the_menu(app, chat):
    """The ten lines of layout_capabilities.json marked E.5, and the counts."""
    import json
    import layout_capabilities as lc
    import screen_harness as sh
    lines = [x for x in json.loads(lc.LINES.read_text(encoding="utf-8"))["lines"]
             if x["piece"] == "E.5"]
    assert {x["find"]["attr"] for x in lines} == set(ENTRY)
    assert all(x["test"] for x in lines)
    base = json.loads(sh.BASELINE.read_text(encoding="utf-8"))["screens"]["assistant"]
    fresh = type(chat)()
    got = sh.count_widget(fresh)
    assert {k: got[k] for k in base} == base
    assert base["buttons"] == 3
    fresh.deleteLater()
