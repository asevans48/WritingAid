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
ENTRY = {"new_chat_btn": "New chat", "delete_chat_btn": "Delete",
         "compact_btn": "Compact", "add_event_btn": "+ Arc event", "remember_btn": "📌 Remember",
         "preview_btn": "👁 Preview what is sent", "input_grow_btn": "Taller",
         "input_shrink_btn": "Shorter", "input_size_reset_btn": "Reset"}


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance()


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
    for part in (chat.chats_combo, chat.mode_combo, chat.input_field, chat.chat_history):
        assert part.isVisible()
    assert not chat.usage_label.isVisible()          # LF.8: a short chat has no count in view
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
    names = list(ENTRY.values())
    room = next(a for a in entries if a.startswith("Room used: "))        # LF.8
    assert list(entries)[:8] == [*names[:3], room, *names[3:6], "Prompt height · " +
                                 chat.input_size_label.text()]
    assert "Clear" not in entries
    for name, text in ENTRY.items():
        btn = getattr(chat, name)
        act = entries[text]
        assert sip.unwrapinstance(act.property("standsFor")) == sip.unwrapinstance(btn)
        assert act.toolTip() == btn.toolTip() and act.toolTip()
        btn.setEnabled(True)
        act.trigger() if act.isEnabled() else btn.click()
    assert clicked == list(ENTRY)


def test_new_chat_is_the_way_to_start_again(chat):
    """LF.8: Clear did what New chat does, so it has no entry; what it called
    works as before, and code that asks for its button finds it."""
    from PyQt6.QtWidgets import QPushButton
    assert "New chat" in _open(chat) and "Clear" not in _open(chat)
    assert isinstance(chat.clear_btn, QPushButton) and not chat.clear_btn.isVisible()
    chat._clear_conversation()                       # with no window: the words go from the screen
    assert "Count them twice." not in chat.chat_history.toPlainText()


def test_the_room_is_a_line_of_more(chat):
    """LF.8: right each time the menu opens, there to read and not to choose."""
    from types import SimpleNamespace as NS
    from PyQt6 import sip
    from src.ai import chat_sessions as cs
    from src.ui import layout_words as words
    c = cs.Chat(used=0, room=200000, turns=[{"role": "user", "content": "How many boats?"}])
    chat._sessions_host = NS(_chats=NS(chats=[c], active=c), _chat_history=[])
    act = _open(chat)["Room used: 0 / 200,000"]
    assert not act.isEnabled() and act.defaultWidget().text() == act.text()
    assert act.toolTip() == words.CHAT_ROOM_TIP
    assert sip.unwrapinstance(act.property("standsFor")) == sip.unwrapinstance(chat.usage_label)
    label = act.defaultWidget()
    c.used = 12345
    assert "Room used: 12,345 / 200,000" in _open(chat)
    assert not sip.isdeleted(label)                  # filled again, the same line: none is deleted
    assert not any("tokens" in f"{a.text()} {a.toolTip()}" for a in _open(chat).values())


def test_find_anything_leaves_the_figure_out(chat):
    from src.ui import find_anything
    out = []
    find_anything._walk(chat.more_btn.menu(), (), out, None, None)
    names = [e.name for e in out]
    assert "New chat" in names and not any("Room used" in n for n in names)


def test_help_with_shows_the_new_words_and_keeps_each_mode(chat):
    """LF.8: only what is shown changed; what a mode is called in the code, a
    chat and a message sent is as it was."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QLabel
    from src.ui.chat_widget import CHAT_MODE_INFO, ChatMode
    assert any(x.text() == "Help with:" for x in chat.findChildren(QLabel))
    combo, sent = chat.mode_combo, []
    now = {"Anything": ("general", "General Assistant"), "This chapter": ("chapter_focus", "Chapter Focus"),
           "The plot": ("plot", "Discuss Plot"), "Drafting": ("writer", "Writer Mode"),
           "The world": ("worldbuilding", "Worldbuilding"), "An interview": ("interview", "Interview")}
    assert {combo.itemText(i) for i in range(combo.count())} == set(now)
    assert [m.value for m in ChatMode] == [v for v, _old in now.values()]
    for name, (value, old) in now.items():
        combo.setCurrentIndex(combo.findText(name))
        assert chat.get_current_mode() == value and chat._current_mode == ChatMode(value)
        assert combo.toolTip().split("\n")[0] == f"Was “{old}”"
        assert combo.itemData(combo.currentIndex(), Qt.ItemDataRole.ToolTipRole) == combo.toolTip()
        assert CHAT_MODE_INFO[ChatMode(value)]["was"] == old
    chat.set_mode("general")
    chat.message_sent.connect(lambda *a: sent.append(a))
    chat.set_mode("writer")                          # as Planner's ✨ and Write a draft do
    assert combo.currentText() == "Drafting"
    chat.set_mode("chapter_focus")
    chat.input_field.setText("Is it slow?")
    chat._send_message()
    assert sent[-1][1] == "chapter_focus"


def test_this_chapter_is_the_kinds_word(app, chat):
    from src.models import project_kind as pk
    from src.models.project import WriterProject
    from src.ui import kind_words
    p = WriterProject(name="Pier", project_kind="podcast")
    try:
        pk.set_current(p)
        kind_words.relabel(chat)
        i = chat.mode_combo.findData("chapter_focus")
        assert chat.mode_combo.itemText(i) == "This episode"
        chat.set_mode("chapter_focus")
        assert chat.mode_combo.currentText() == "This episode"
        assert chat.get_current_mode() == "chapter_focus"
        assert chat.mode_combo.toolTip().startswith("Was “Chapter Focus”")
    finally:
        pk.set_current(None)
        kind_words.relabel(chat)
    assert chat.mode_combo.itemText(chat.mode_combo.findData("chapter_focus")) == "This chapter"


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
    app's sheet on, as the harness draws it; then with the chat nearly full
    (LF.8), whose warning shortens and is never cut."""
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
first = more.width() - more.fontMetrics().horizontalAdvance(more.text())
room = chat.usage_label
quiet = room.isVisible()
room.show_room(150000, 200000)
app.processEvents()
warn = [quiet, room.text(), room.width() - room.fontMetrics().horizontalAdvance(room.text()),
        room.isVisible(), more.geometry().left() - room.geometry().right(), first]
print(json.dumps([warn, more.width() - more.fontMetrics().horizontalAdvance(more.text()),
                  head.width() - more.geometry().right(), chat.width(),
                  chat.remember_btn.text(), [a.text() for a in m.actions()]]))
"""
    with tempfile.TemporaryDirectory() as home:
        env = dict(os.environ, HOME=home, QT_QPA_PLATFORM="offscreen", WRITINGAID_THEME=look,
                   PYTHONPATH=str(ROOT))
        out = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True,
                             cwd=str(ROOT), timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    warn, spare, right, got, remember, entries = json.loads(out.stdout.strip().splitlines()[-1])
    quiet, said, room, shown, apart, first = warn
    assert not quiet and shown and room >= 0 and apart >= 0 and first >= 4
    assert said in ({"Nearly full: 150,000 / 200,000"} if width == 420 else
                    {"Nearly full: 150,000 / 200,000", "Nearly full"})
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
    """The nine lines of layout_capabilities.json marked E.5 (Clear's is LF.8's
    now, with the count's), and the counts."""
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
