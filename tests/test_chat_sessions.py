"""Several chats per project, kept beside it; the context figure;
New, Delete (asked in the chat), Compact; compacting and continuing in a
new chat near the model's limit; the chat's questions asked in the chat
(asked for 3 Dec). Fakes only: no model is used."""

import json
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import chat_sessions as cs


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance()


def _settle(app):
    for _ in range(3):
        app.processEvents()


def _turns(n):
    out = []
    for i in range(n):
        out += [{"role": "user", "content": f"question {i}"},
                {"role": "assistant", "content": f"answer {i}"}]
    return out


# ── The file beside the project ──────────────────────────────────────────

def test_chats_are_kept_beside_the_project_and_only_once_used(tmp_path):
    proj = tmp_path / "Saltmarsh.writerproj"
    proj.write_text('{"name": "Saltmarsh"}', encoding="utf-8")
    before = proj.read_bytes()
    chats = cs.Chats(str(proj))
    assert len(chats.chats) == 1 and chats.active.empty
    assert chats.save() is False                     # nothing in it: no file
    assert not (tmp_path / "Saltmarsh.chats.json").exists()
    c = chats.active
    c.turns = _turns(1)
    c.shown = [{"sender": "You", "text": "question 0"}, {"sender": "Assistant", "text": "answer 0"}]
    chats.touch(c, "question 0")
    assert chats.save() is True
    assert proj.read_bytes() == before               # the project file is untouched
    again = cs.Chats(str(proj))
    assert again.active.title == "question 0" and again.active.turns == _turns(1)


def test_an_unreadable_chats_file_is_never_written_over(tmp_path):
    proj = tmp_path / "Saltmarsh.writerproj"
    bad = tmp_path / "Saltmarsh.chats.json"
    bad.write_text("{not json", encoding="utf-8")
    chats = cs.Chats(str(proj))
    assert chats.unreadable
    chats.active.turns = _turns(1)
    assert chats.save() is False
    assert bad.read_text(encoding="utf-8") == "{not json"


def test_new_reuses_an_empty_chat_and_delete_leaves_one(tmp_path):
    chats = cs.Chats(str(tmp_path / "P.writerproj"))
    first = chats.active
    assert chats.new() is first                     # no second empty chat
    first.turns = _turns(1)
    second = chats.new()
    assert second is not first and chats.active is second
    now = chats.delete(second.id)
    assert now is first
    last = chats.delete(first.id)
    assert last.empty and chats.chats == [last]


# ── The figure ──────────────────────────────────────────────────────────

def test_the_figure_is_a_ratio_never_a_percentage():
    assert cs.usage_words(12345, 200000) == "12,345 / 200,000"
    assert "%" not in cs.usage_words(150000, 200000)
    assert cs.usage_words(10, 0) == "10 / ?"


# ── Compacting ──────────────────────────────────────────────────────────

def test_compacting_summarises_the_earlier_messages_and_keeps_the_last():
    seen = []
    out, n, how = cs.compact(_turns(5), lambda p: seen.append(p) or "They agreed on Ilse.")
    assert how == "summarised" and n == 6
    assert out[0]["role"] == "system" and out[0]["content"].startswith(cs.SUMMARY_MARK)
    assert "They agreed on Ilse." in out[0]["content"]
    assert out[1:] == _turns(5)[-cs.KEEP_RECENT:]
    again, n2, _ = cs.compact(out + _turns(3), lambda p: seen.append(p) or "Later too.")
    assert n2 and "PRIOR SUMMARY" in seen[-1]       # the earlier summary is carried in


def test_with_no_model_the_earliest_are_left_out_and_short_chats_stay():
    out, n, how = cs.compact(_turns(5), None)
    assert how == "left out" and out == _turns(5)[-cs.KEEP_RECENT:] and n == 6
    assert cs.compact(_turns(2), None) == (_turns(2), 0, "")


def test_near_the_limit_it_compacts_and_then_continues_in_a_new_chat():
    c = cs.Chat(used=1000, room=10000)
    assert cs.after_reply(c) == ""
    c.used = 7600
    assert cs.after_reply(c) == "compact"
    c.compactions = cs.MAX_COMPACTIONS
    assert cs.after_reply(c) == "new"
    c.turns = [{"role": "assistant", "content": "x " * 4000}]
    assert cs.too_big_after(c)


# ── On the chat panel ───────────────────────────────────────────────────

class _Host:
    """The window's part the chats use."""

    def __init__(self, path):
        from src.ui.chat_widget import ChatWidget
        from types import SimpleNamespace as NS
        self._chat_history = []
        self.current_project = NS(project_path=str(path))
        self.chat_widget = ChatWidget()
        self.status = []

    def statusBar(self):
        from types import SimpleNamespace as NS
        return NS(showMessage=lambda text, *_a: self.status.append(text))


def _say(host, you, ai):
    host.chat_widget.add_message("You", you)
    host.chat_widget.add_message("Assistant", ai)
    host._chat_history += [{"role": "user", "content": you}, {"role": "assistant", "content": ai}]


def test_the_panel_has_the_chats_new_delete_compact_and_the_figure(app, tmp_path):
    from src.ui import chat_sessions_ui as ui
    h = _Host(tmp_path / "P.writerproj")
    ui.attach(h)
    chat = h.chat_widget
    assert [chat.new_chat_btn.text(), chat.delete_chat_btn.text(), chat.compact_btn.text()] == [
        "New", "Delete", "Compact"]
    for b in (chat.new_chat_btn, chat.delete_chat_btn, chat.compact_btn):
        assert b.toolTip().split(":")[0] in ("New chat", "Delete chat", "Compact chat")
    assert chat.usage_label.isHidden()               # LF.8: More ▾ has it, till nearly full
    assert " / " in chat.usage_label.text() and "%" not in chat.usage_label.text()
    ui.saved(h, str(tmp_path / "P.writerproj"))      # rule 11: no chat, no new file
    assert not (tmp_path / "P.chats.json").exists()


def test_new_switch_and_clear_keep_every_chat(app, tmp_path):
    from src.ui import chat_sessions_ui as ui
    h = _Host(tmp_path / "P.writerproj")
    ui.attach(h)
    _say(h, "Who keeps the light?", "Nell Darrow.")
    ui.after_reply(h, "Nell Darrow.")
    first = h._chats.active_id
    ui.new_chat(h)
    assert h._chat_history == [] and "Nell Darrow" not in h.chat_widget.chat_history.toPlainText()
    _say(h, "And the inspector?", "Ambrose Penhale.")
    ui.after_reply(h, "Ambrose Penhale.")
    assert h.chat_widget.chats_combo.count() == 2
    ui.switch_to(h, first)
    assert "Nell Darrow" in h.chat_widget.chat_history.toPlainText()
    assert h._chat_history[0]["content"] == "Who keeps the light?"
    h.chat_widget._clear_conversation()             # the older way in: a new chat, the old kept
    assert len([c for c in h._chats.chats if not c.empty]) == 2
    data = json.loads((tmp_path / "P.chats.json").read_text(encoding="utf-8"))
    assert {c["title"] for c in data["chats"]} == {"Who keeps the light?", "And the inspector?"}


def test_a_chat_opened_again_from_its_file_shows_its_words(app, tmp_path):
    from src.ui import chat_sessions_ui as ui
    h = _Host(tmp_path / "P.writerproj")
    ui.attach(h)
    _say(h, "Who keeps the light?", "Nell Darrow.")
    ui.after_reply(h, "Nell Darrow.")
    h2 = _Host(tmp_path / "P.writerproj")
    ui.attach(h2)
    assert "Nell Darrow" in h2.chat_widget.chat_history.toPlainText()
    assert h2._chat_history[-1]["content"] == "Nell Darrow."


def test_delete_asks_in_the_chat_first(app, tmp_path):
    from src.ui import chat_confirm, chat_sessions_ui as ui
    h = _Host(tmp_path / "P.writerproj")
    ui.attach(h)
    _say(h, "Who keeps the light?", "Nell Darrow.")
    ui.after_reply(h, "Nell Darrow.")
    ui.ask_delete(h)
    _settle(app)
    assert not h._chats.active.empty                 # nothing gone yet
    html = h.chat_widget.chat_history.toHtml()
    assert "Delete this chat?" in h.chat_widget.chat_history.toPlainText()
    i = len(h.chat_widget._confirms) - 1
    assert chat_confirm.on_link(h.chat_widget, f"{chat_confirm.SCHEME}{i}:yes")
    assert len(h._chats.chats) == 1 and h._chats.active.empty
    assert h.status and "Deleted the chat" in h.status[-1]
    assert "confirm:" in html


def test_the_figure_follows_the_reply_and_near_the_limit_it_compacts(app, tmp_path, monkeypatch):
    from types import SimpleNamespace as NS
    from src.ui import chat_sessions_ui as ui
    h = _Host(tmp_path / "P.writerproj")
    ui.attach(h)
    monkeypatch.setattr(ui, "_summariser", lambda: (lambda prompt: "Nell keeps the light."))
    for i in range(4):
        _say(h, f"question {i}", f"answer {i}")
    h._chat_worker = NS(usage=(8000, 10000))
    ui.after_reply(h, "answer 3")
    assert h.chat_widget.usage_label.text().endswith("/ 10,000")
    w = getattr(h, "_compacting", None)
    assert w is not None                             # it began by itself
    w.wait(5000)
    _settle(app)
    c = h._chats.active
    assert c.compactions == 1 and c.turns[0]["content"].startswith(cs.SUMMARY_MARK)
    assert h._chat_history == c.turns
    assert "Compacted:" in h.chat_widget.chat_history.toPlainText()
    assert "question 0" in h.chat_widget.chat_history.toPlainText()   # the screen keeps all


def test_compact_button_on_a_short_chat_says_so(app, tmp_path):
    from src.ui import chat_sessions_ui as ui
    h = _Host(tmp_path / "P.writerproj")
    ui.attach(h)
    _say(h, "Hello", "Hello.")
    ui.compact_now(h)
    assert getattr(h, "_compacting", None) is None
    assert "Nothing to compact yet" in h.chat_widget.chat_history.toPlainText()


def test_a_full_chat_continues_in_a_new_one_from_its_summary(app, tmp_path):
    from src.ui import chat_sessions_ui as ui
    h = _Host(tmp_path / "P.writerproj")
    ui.attach(h)
    _say(h, "Who keeps the light?", "Nell Darrow.")
    old = ui.keep_active(h)
    old.turns = [{"role": "system", "content": f"{cs.SUMMARY_MARK} of earlier messages]\nNell."}] + old.turns
    old.used, old.room = 9000, 10000
    new = ui.continue_in_new(h, old)
    assert h._chats.active is new and new.continued_from == old.id
    assert new.turns == cs.summary_of(old.turns) and new.title.endswith("(continued)")
    assert "Continued from" in h.chat_widget.chat_history.toPlainText()
    assert len(h._chats.chats) == 2


# ── The chat's changes, asked in the chat ───────────────────────────────

def test_a_big_change_is_asked_in_the_chat_and_made_on_yes(app, monkeypatch):
    from src.ui import chat_confirm, reply_changes
    from tests.chat_stand import project, stand
    p = project()
    s = stand(p)
    monkeypatch.setattr(chat_confirm, "can_ask", lambda chat: True)
    made = []
    s._parse_and_create_elements = lambda text: (text, [("merge", "M.")] if "<merge" in text else [])
    s._apply_chat_actions = lambda acts: (made.extend(acts) or [f"did {a[0]}" for a in acts], [])
    s._refresh_project_widgets = lambda: None
    reply = ('Merging them.\n<merge_elements>{"element_type": "character", "target_name": '
             '"Mara", "source_name": "M."}</merge_elements>')
    shown, created, notes, _d = reply_changes.apply(s, reply, [])
    assert "<merge_elements>" not in shown and created == []
    assert any("waiting for your answer" in n for n in notes)
    _settle(app)
    q = s.chat_widget.links[-1]
    assert "merge character “M.” into “Mara”" in q and "Make the changes" in q
    yes = q.split("href='")[1].split("'")[0]
    assert chat_confirm.on_link(s.chat_widget, yes)
    assert s.chat_widget.said[-1].startswith("Done.")


def test_the_while_it_thinks_line_is_not_kept_with_the_chat(app, tmp_path):
    # 3 Dec: the writer's chats file held "Thinking..." as a message
    from src.ui import chat_sessions_ui as ui
    h = _Host(tmp_path / "P.writerproj")
    ui.attach(h)
    h.chat_widget.add_message("You", "Who keeps the light?")
    h.chat_widget.add_message("Assistant", "Thinking...")
    h.chat_widget.add_message("Assistant", "Nell Darrow.")
    assert [m["text"] for m in h.chat_widget._shown] == ["Who keeps the light?", "Nell Darrow."]
    old = cs.Chat(shown=[{"sender": "You", "text": "Hi"}, {"sender": "Assistant", "text": "Thinking..."},
                         {"sender": "Assistant", "text": "Hello."}], turns=_turns(1))
    h._chats.chats.append(old)
    ui.switch_to(h, old.id)
    assert "Thinking..." not in h.chat_widget.chat_history.toPlainText()


def test_a_follow_up_is_told_to_build_on_the_conversation():
    # 3 Dec: "update her page" used only the new detail, though the review was in the chat
    from src.ai import house_rules, model_tier
    for tier in (model_tier.SMALL, model_tier.LARGE):
        block = house_rules.block("chat", tier)
        assert "earlier replies" in block
    assert "earlier replies" in house_rules.block("writer", model_tier.LARGE)
    assert "earlier replies" not in house_rules.block("critique", model_tier.LARGE)


# ── LF.8: the head is quiet until the chat is nearly full ───────────────

def test_the_head_says_nearly_full_when_the_chat_would_and_not_before(app, tmp_path):
    from src.ui import chat_sessions_ui as ui
    assert not cs.nearly_full(0, 0) and not cs.nearly_full(7499, 10000)
    assert cs.nearly_full(7500, 10000)
    h = _Host(tmp_path / "P.writerproj")
    ui.attach(h)
    label = h.chat_widget.usage_label
    c = h._chats.active
    for used, shown in ((0, False), (7499, False), (7500, True), (900, False)):
        c.used, c.room = used, 10000
        ui.refresh(h)
        assert label.isHidden() is not shown
        assert label.full_text().endswith(cs.usage_words(used, 10000))
        assert bool(cs.after_reply(c)) is shown          # the same moment, one figure
    c.used = 8000
    ui.refresh(h)
    assert label.full_text() == "Nearly full: 8,000 / 10,000"


def test_an_untitled_chat_says_so_and_its_stored_title_is_untouched(app, tmp_path):
    from src.ui import chat_sessions_ui as ui
    assert h_first(app, tmp_path) == "Untitled chat"
    path = tmp_path / "Q.writerproj"
    kept = {"version": 1, "active": "a", "chats": [
        {"id": "a", "title": "", "turns": _turns(1), "shown": [{"sender": "You", "text": "question 0"}]},
        {"id": "b", "title": "New chat", "turns": _turns(1), "shown": [{"sender": "You", "text": "x"}]}]}
    file = tmp_path / "Q.chats.json"
    file.write_text(json.dumps(kept), encoding="utf-8")
    before = file.read_bytes()
    h = _Host(path)
    ui.attach(h)
    combo = h.chat_widget.chats_combo
    assert {combo.itemText(i) for i in range(combo.count())} == {"Untitled chat", "New chat"}
    assert file.read_bytes() == before                   # opening writes nothing
    h._chats.save()
    data = json.loads(file.read_text(encoding="utf-8"))
    assert {c["id"]: c["title"] for c in data["chats"]} == {"a": "", "b": "New chat"}


def h_first(app, tmp_path):
    """What a project with no chat yet shows in the chooser."""
    from src.ui import chat_sessions_ui as ui
    h = _Host(tmp_path / "P.writerproj")
    shown = h.chat_widget.chats_combo.currentText()
    ui.attach(h)
    assert h.chat_widget.chats_combo.currentText() == shown
    return shown
