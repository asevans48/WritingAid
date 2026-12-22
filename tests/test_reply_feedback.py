"""The switch, and feedback questions in the chat (piece T.1b).

``sampling.switches`` (the two ticks), ``asking`` (the one gate for every
question about a reply's quality), ``reply_feedback`` (the line under a
chat reply, the weak signals) and ``tuning_settings`` (the Settings rows).

Invented text only; no model. ``conftest`` keeps the ticks in a throwaway
store (off), the sampling log and the question's state in temporary files,
and starts each test as a fresh session.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from src.ai import asking
from src.ai.sampling import capture, log, switches

ROOT = Path(__file__).resolve().parents[1]
DAY = 24 * 60 * 60

PLANTED = "The lighthouse keeper hid the brass key under the third step of the tower"
PROSE = (PLANTED + ". Nobody in the village knew, and the gulls kept the secret better than "
         "the harbourmaster ever could. When the storm came in from the west she climbed "
         "the stairs with a lantern and found the door already open, the key gone, and wet "
         "footprints leading down towards the rocks below the cliff.")


@pytest.fixture(scope="module")
def qapp():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


def _store():
    return switches._config()


def _on(tuning=True, questions=True):
    _store().set(switches.TUNING, tuning)
    _store().set(switches.QUESTIONS, questions)


def _project(folder: Path):
    from src.models.project import Chapter, Manuscript, WriterProject
    p = WriterProject(name="Invented", manuscript=Manuscript(title="Invented"))
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="One",
                                     content="Rain on the quay. Wenna counted lanterns.")]
    folder.mkdir(parents=True, exist_ok=True)
    p.save_project(str(folder / "Invented.writerproj"))
    return p


def _step(gen):
    return {"episode": "e-" + gen, "generation": gen, "step": 0, "engine": "box",
            "model": "fast", "task": "chat", "family": "prose", "obs": [0.1], "target": [2, 3, 0, 0],
            "applied": [2, 3, 0, 0], "propensity": 1.0, "policy": "today", "temperature": 0.7}


def _mw(qapp, project=None, gen="g1"):
    from src.ui.chat_widget import ChatWidget
    chat = ChatWidget()
    chat.resize(420, 560)
    return NS(chat_widget=chat, _pending_mode="general", current_project=project,
              _chat_worker=NS(generation_id=gen, last_finish="stop"))


def _flush(qapp):
    for _ in range(3):
        qapp.processEvents()


def _session(n=6):
    asking._reset_for_tests(n)


# ── 1. the ticks ──────────────────────────────────────────────────────

def test_both_ticks_are_off_by_default_and_nothing_is_logged_or_asked(qapp, tmp_path):
    assert switches.tuning_on() is False and switches.questions_on() is False
    assert log.ENABLED() is False
    assert capture.start("chat") is None                    # the request is today's, byte for byte
    assert capture.request_extra(0.7) == {}
    assert log.write(_step("g1")) is False and not log.log_path().exists()
    _session()
    mw = _mw(qapp)
    from src.ui import reply_feedback as rf
    assert rf.due(PROSE, generation_id="g1") is False
    rf.under(mw, PROSE, "Where is the key?")
    _flush(qapp)
    assert "How was this reply?" not in mw.chat_widget.chat_history.toPlainText()
    assert not asking.state_path().exists() and not log.log_path().exists()


def test_the_log_follows_the_tuning_tick_and_questions_need_it(qapp):
    _store().set(switches.QUESTIONS, True)
    assert switches.questions_on() is False                 # greyed: tuning is off
    _store().set(switches.TUNING, True)
    assert log.ENABLED() is True and switches.questions_on() is True
    assert capture.start("chat") is not None
    capture.stop()
    _store().set(switches.TUNING, False)
    assert log.ENABLED() is False and capture.start("chat") is None


def _settings_host(qapp):
    from PyQt6.QtWidgets import QFormLayout, QWidget
    from src.ui import tuning_settings
    host = QWidget()
    form = QFormLayout(host)
    dlg = NS(config={})
    tuning_settings.add(dlg, form)
    dlg.host = host
    return dlg


def test_the_settings_rows_off_greyed_and_written_only_when_changed(qapp):
    from src.ui import tuning_settings
    dlg = _settings_host(qapp)
    assert dlg.tune_sampling_cb.text() == "Tune the model's settings from my use"
    assert dlg.reply_questions_cb.text() == "Ask me about replies in the chat"
    assert dlg.forget_sampling_btn.text() == "Delete what was learned about settings…"
    assert not dlg.tune_sampling_cb.isChecked() and not dlg.reply_questions_cb.isChecked()
    assert not dlg.reply_questions_cb.isEnabled()
    for w in (dlg.tune_sampling_cb, dlg.reply_questions_cb, dlg.forget_sampling_btn):
        assert w.toolTip().startswith(w.text())             # the full words head the tooltip
    updates = {}
    tuning_settings.save(dlg, updates)
    assert updates == {}                                    # an untouched file gains no key
    dlg.tune_sampling_cb.setChecked(True)
    assert dlg.reply_questions_cb.isEnabled()
    dlg.reply_questions_cb.setChecked(True)
    tuning_settings.save(dlg, updates)
    assert updates == {switches.TUNING: True, switches.QUESTIONS: True}


def test_delete_what_was_learned_asks_first_and_removes_only_what_was_learned(qapp, monkeypatch):
    from src.ui import tuning_settings
    _on()
    assert log.write(_step("g1"))
    folder = log.log_path().parent
    from src.ai.sampling import baseline
    baseline.path().write_text("{}", encoding="utf-8")
    (folder / "sampling_policy.json").write_text("{}", encoding="utf-8")
    other = folder / "keep_me.json"
    other.write_text("{}", encoding="utf-8")
    asking.asked("reply")
    dlg = _settings_host(qapp)
    asked = []
    monkeypatch.setattr(tuning_settings, "ask", lambda parent: (asked.append(1), False)[1])
    dlg.forget_sampling_btn.click()
    assert asked == [1] and log.log_path().exists()
    monkeypatch.setattr(tuning_settings, "ask", lambda parent: (asked.append(2), True)[1])
    dlg.forget_sampling_btn.click()
    assert asked == [1, 2]
    assert not log.log_path().exists() and not baseline.path().exists()
    assert not (folder / "sampling_policy.json").exists()
    assert other.exists() and asking.state_path().exists()  # nothing else
    assert dlg.forget_sampling_note.text() == "Deleted."
    dlg.forget_sampling_btn.click()
    assert asked == [1, 2] and dlg.forget_sampling_note.text() == "Nothing has been learned yet."


def test_paused_shows_in_settings_and_ask_again_lifts_it(qapp):
    _on()
    _session()
    import time
    t = time.time()
    for k in range(3):
        asking.asked("reply", now=t + k)
        asking.not_now("reply", now=t + k)
    dlg = _settings_host(qapp)
    assert asking.paused_until() is not None
    assert dlg.reply_paused_line.text().startswith("Paused until ")
    assert "Ask again" in dlg.reply_paused_line.text()
    from src.ui import tuning_settings
    tuning_settings.ask_again(dlg)
    assert asking.paused_until() is None and dlg.reply_paused_line.text() == ""


# ── 2. the limits, through asking.may_ask ─────────────────────────────

def test_none_in_a_sessions_first_five_replies():
    t = 2_000_000_000.0
    asking._reset_for_tests(0)
    for _ in range(asking.FIRST_REPLIES):
        asking.note_reply()
        assert not asking.may_ask("reply", now=t)
    asking.note_reply()
    assert asking.may_ask("reply", now=t)
    assert not asking.state_path().exists()                 # nothing written before a question


def test_one_a_day_in_all_kinds_together_and_ten_replies_between():
    t = 2_000_000_000.0
    _session()
    asking.asked("reply", now=t)
    asking.answered("reply", now=t)
    for _ in range(20):
        asking.note_reply()
    assert not asking.may_ask("reply", now=t + DAY - 60)
    assert not asking.may_ask("interview", now=t + DAY - 60)  # any kind: one in all
    assert asking.may_ask("interview", now=t + DAY + 1)
    asking.asked("interview", now=t + DAY + 1)
    asking.answered("interview")
    for _ in range(asking.BETWEEN - 1):
        asking.note_reply()
    assert asking.why_not("reply", now=t + 3 * DAY) == "too few replies since the last"
    asking.note_reply()
    assert asking.may_ask("reply", now=t + 3 * DAY)


def test_not_now_is_seven_days_and_three_ignored_pause_thirty():
    t = 2_000_000_000.0
    _session()
    asking.asked("reply", now=t)
    asking.not_now("reply", now=t)
    for _ in range(asking.BETWEEN):
        asking.note_reply()
    assert asking.why_not("reply", now=t + 6 * DAY) == "not now"
    assert asking.may_ask("reply", now=t + 7 * DAY + 1)
    # two more left unanswered in a row: thirty days' pause
    asking.asked("reply", now=t + 8 * DAY)
    asking.left("reply", now=t + 8 * DAY)
    for _ in range(asking.BETWEEN):
        asking.note_reply()
    asking.asked("reply", now=t + 10 * DAY)
    asking.left("reply", now=t + 10 * DAY)
    for _ in range(asking.BETWEEN):
        asking.note_reply()
    assert asking.why_not("reply", now=t + 20 * DAY) == "paused"
    assert asking.paused_words(now=t + 20 * DAY).startswith("Paused until ")
    assert asking.may_ask("reply", now=t + 40 * DAY + 1)
    asking.ask_again()
    assert asking.may_ask("reply", now=t + 20 * DAY)


def test_an_answer_ends_the_run_of_ignored_questions():
    t = 2_000_000_000.0
    _session()
    asking.asked("reply", now=t)
    asking.left("reply", now=t)
    asking.asked("reply", now=t + 2 * DAY)
    asking.answered("reply")
    asking.asked("reply", now=t + 4 * DAY)
    asking.left("reply", now=t + 4 * DAY)
    assert asking.paused_until(now=t + 5 * DAY) is None


def test_an_unreadable_state_file_is_set_aside_not_asked_over():
    asking.state_path().parent.mkdir(parents=True, exist_ok=True)
    asking.state_path().write_text("{not json", encoding="utf-8")
    _session()
    assert asking.may_ask("reply") in (True, False)          # never raises
    kept = list(asking.state_path().parent.glob("asking.json.unreadable-*"))
    assert kept and kept[0].read_text(encoding="utf-8") == "{not json"


def test_due_needs_forty_words_of_prose_and_no_answers_of_its_own():
    from src.ui import reply_feedback as rf
    _on()
    _session()
    always = NS(random=lambda: 0.0)
    assert rf.due(PROSE, generation_id="g1", rng=always)
    assert not rf.due(PROSE, generation_id="", rng=always)               # nothing logged
    short = " ".join(PROSE.split()[:39])
    assert not rf.due(short, generation_id="g1", rng=always)
    assert not rf.due(PROSE, generation_id="g1", own_answers=True, rng=always)
    assert not rf.due(PROSE + " Shall I go on?", generation_id="g1", rng=always)
    listy = "\n".join(f"- point {k} " + "word " * 10 for k in range(6))
    assert not rf.due(listy, generation_id="g1", rng=always)
    assert not rf.due(PROSE, generation_id="g1", mode="writer", rng=always)
    assert not rf.due(PROSE, generation_id="g1", rng=NS(random=lambda: 0.9))   # at random
    _session(3)
    assert not rf.due(PROSE, generation_id="g1", rng=always)            # early in the session


# ── 3. the line under a reply ─────────────────────────────────────────

def _asked_under(qapp, monkeypatch, project=None, gen="g1"):
    from src.ui import reply_feedback as rf
    monkeypatch.setattr(rf, "CHANCE", 1.0)
    _on()
    _session()
    log.write(_step(gen), project)
    mw = _mw(qapp, project, gen)
    mw.chat_widget.add_message("You", "Where is the key?")
    mw.chat_widget.add_message("Assistant", PROSE)
    rf.under(mw, PROSE, "Where is the key?")
    _flush(qapp)
    return mw


def test_the_question_goes_under_the_reply_as_links_with_tooltips(qapp, monkeypatch):
    from src.ui import reply_feedback as rf
    mw = _asked_under(qapp, monkeypatch)
    import re
    text = re.sub(r"\s+", " ", mw.chat_widget.chat_history.toPlainText())
    assert "How was this reply? Good · Flat · Rambling · Repeats itself · Off the point" in text
    assert text.rstrip().endswith("Not now")
    html_ = mw.chat_widget.chat_history.toHtml()
    for key, label, tip in rf.ANSWERS:
        assert f"howwas:1:{key}" in html_ and tip.startswith(label)
    assert "howwas:1:not_now" in html_ and "Show another way" not in text   # nothing to ask again with
    # the tooltip is on the link itself
    from PyQt6.QtGui import QTextCursor
    doc = mw.chat_widget.chat_history.document()
    pos = doc.toPlainText().rindex("Flat") + 1
    c = QTextCursor(doc)
    c.setPosition(pos)
    assert c.charFormat().toolTip() == rf.ANSWERS[1][2]
    assert asking.state_path().exists()                     # counted as asked


@pytest.mark.parametrize("key,worth", [("good", 1.0), ("flat", -0.5), ("rambling", -0.5),
                                       ("repeats", -0.5), ("off_point", -0.5)])
def test_each_answer_is_joined_to_its_episode_with_its_worth_and_label(qapp, monkeypatch, key,
                                                                       worth):
    from src.ui import reply_feedback as rf
    mw = _asked_under(qapp, monkeypatch)
    assert rf.on_link(mw.chat_widget, f"howwas:1:{key}")
    text = mw.chat_widget.chat_history.toPlainText()
    assert "Thanks: noted." in text and "How was this reply?" not in text
    rows = log.read()
    assert rows.steps[0]["human"] == {"label": key, "worth": worth}
    rf.on_link(mw.chat_widget, "howwas:1:good")             # one click answers
    raw = log.log_path().read_text(encoding="utf-8")
    assert raw.count('"human": {') == 1
    rf.at_send(mw, "Thank you.")                            # fades with the next message
    assert "Thanks: noted." not in mw.chat_widget.chat_history.toPlainText()


def test_no_answer_leaves_no_mark_and_not_now_quiets_a_week(qapp, monkeypatch):
    from src.ui import reply_feedback as rf
    mw = _asked_under(qapp, monkeypatch)
    rf.at_send(mw, "And then what happened?")
    assert "How was this reply?" not in mw.chat_widget.chat_history.toPlainText()
    assert log.read().steps[0]["human"] is None and log.read().answers == 0
    mw2 = _asked_under(qapp, monkeypatch, gen="g2")
    asking._reset_for_tests(6)
    st = json.loads(asking.state_path().read_text())
    st["last_asked"] = 1.0                                  # long ago
    asking.state_path().write_text(json.dumps(st))
    mw2.chat_widget._feedback_q = None
    rf.show(mw2.chat_widget, "g2")
    _flush(qapp)
    rf.on_link(mw2.chat_widget, f"howwas:{mw2.chat_widget._feedback_n}:not_now")
    assert asking.why_not("reply") == "not now"
    assert all(r["human"] is None for r in log.read().steps)


def test_never_under_a_reply_with_its_own_answers(qapp, monkeypatch):
    from src.ui import chat_confirm
    from src.ui import reply_feedback as rf
    monkeypatch.setattr(rf, "CHANCE", 1.0)
    _on()
    _session()
    mw = _mw(qapp)
    chat_confirm.choices(mw.chat_widget, "This reply was cut off at the model's limit.",
                         [("Go on", lambda: "")])
    rf.under(mw, PROSE, "Where is the key?")
    _flush(qapp)
    assert "How was this reply?" not in mw.chat_widget.chat_history.toPlainText()
    # Put it in… is not an answer of its own
    chat_confirm.choices(mw.chat_widget, "", [("Put it in chapter 1…", lambda: "")])
    rf.under(mw, PROSE, "Where is the key?")
    _flush(qapp)
    assert "How was this reply?" in mw.chat_widget.chat_history.toPlainText()


def test_the_search_hears_good_and_off_the_point(qapp, monkeypatch):
    from src.ui import reply_feedback as rf
    got = []
    from src.ai.retrieval import marks
    monkeypatch.setattr(marks, "last_reply", lambda p: "reply-1")
    monkeypatch.setattr(marks, "signal", lambda r, what, *a, **k: got.append((r, what)))
    mw = _asked_under(qapp, monkeypatch)
    rf.on_link(mw.chat_widget, "howwas:1:off_point")
    assert got == [("reply-1", "question:off_the_point")]


# ── 4. what the chat tells with no question ───────────────────────────

def test_weak_signals_by_rule():
    from src.ui import reply_feedback as rf
    from src.ui import reply_room
    assert rf.weak_signal("Where IS  the key?", "where is the key") == "asked_again"
    assert rf.weak_signal("Shorter, please.", "x") == "said_shorter"
    assert rf.weak_signal("again", "x") == "said_again"
    assert rf.weak_signal("No.", "x") == "said_no"
    assert rf.weak_signal("No, I meant the other lighthouse keeper on the island", "x") == ""
    assert rf.weak_signal(reply_room.GO_ON, "x") == ""          # Go on is logged where pressed


def test_each_weak_signal_is_logged_once_and_only_with_tuning_on(qapp, monkeypatch):
    from src.ui import reply_feedback as rf
    mw = _asked_under(qapp, monkeypatch)
    rf.at_send(mw, "Where is the key?")
    rf.at_send(mw, "where is the key")
    rf.at_send(mw, "shorter")
    rf.signal(mw, "go_on", "g1")
    rf.signal(mw, "go_on", "g1")
    rf.signal(mw, "put_in", "g1")
    row = log.read().steps[0]
    assert row["signals"] == ["asked_again", "said_shorter", "go_on", "put_in"]
    assert row["human"] is None                              # a signal is not an answer
    raw = log.log_path().read_text(encoding="utf-8")
    assert raw.count('"signal": "go_on"') == 1
    _store().set(switches.TUNING, False)
    rf.signal(mw, "put_in", "g2")
    rf.at_send(mw, "no")
    assert log.log_path().read_text(encoding="utf-8") == raw


def test_go_on_and_put_it_in_signal_from_the_reply_room(qapp, monkeypatch):
    from src.ui import reply_room
    _on()
    log.write(_step("g7"))
    mw = _mw(qapp, gen="g7")
    mw._handle_chat_message = lambda m, mode: None
    reply_room._go_on(mw, "general", "g7")
    assert log.read().steps[0]["signals"] == ["go_on"]


def test_no_line_of_the_log_holds_the_replys_text(qapp, monkeypatch, tmp_path):
    from src.ui import reply_feedback as rf
    proj = _project(tmp_path / "p")
    mw = _asked_under(qapp, monkeypatch, project=proj)
    rf.on_link(mw.chat_widget, "howwas:1:rambling")
    rf.at_send(mw, "Where is the key?")
    raw = log.log_path().read_text(encoding="utf-8")
    for w in ("lighthouse", "brass", "Where", "How was", "Rambling", "Thanks"):
        assert w not in raw
    assert PLANTED not in raw
    st = asking.state_path().read_text(encoding="utf-8")
    assert "lighthouse" not in st and "Where" not in st


def test_a_private_project_is_never_logged_or_asked(qapp, monkeypatch, tmp_path):
    from src.data import ratings_privacy
    proj = _project(tmp_path / "p")
    assert ratings_privacy.set_private(proj.project_path, True)
    from src.ui import reply_feedback as rf
    monkeypatch.setattr(rf, "CHANCE", 1.0)
    _on()
    _session()
    mw = _mw(qapp, proj, gen="")                            # ChatWorker logged nothing
    rf.under(mw, PROSE, "Where is the key?")
    _flush(qapp)
    assert "How was this reply?" not in mw.chat_widget.chat_history.toPlainText()
    assert not log.log_path().exists()


def test_a_novel_projects_file_is_unchanged_byte_for_byte(qapp, monkeypatch, tmp_path):
    from src.ui import reply_feedback as rf
    proj = _project(tmp_path / "p")
    before = Path(proj.project_path).read_bytes()
    side = sorted(p.name for p in Path(proj.project_path).parent.iterdir())
    mw = _asked_under(qapp, monkeypatch, project=proj)
    rf.on_link(mw.chat_widget, "howwas:1:good")
    rf.at_send(mw, "again")
    assert Path(proj.project_path).read_bytes() == before   # never written
    from src.models.project import WriterProject
    again = WriterProject.load_project(proj.project_path)
    assert again.manuscript.chapters[0].content == proj.manuscript.chapters[0].content
    assert sorted(p.name for p in Path(proj.project_path).parent.iterdir()) == side


def test_the_chat_panels_buttons_are_as_they_were(qapp, monkeypatch):
    from PyQt6.QtWidgets import QAbstractButton

    def visible_buttons(chat):
        return sorted(b.text() for b in chat.findChildren(QAbstractButton) if b.isVisibleTo(chat))

    from src.ui.chat_widget import ChatWidget
    plain = ChatWidget()
    plain.add_message("You", "Where is the key?")
    plain.add_message("Assistant", PROSE)
    mw = _asked_under(qapp, monkeypatch)
    assert visible_buttons(mw.chat_widget) == visible_buttons(plain)


def test_no_new_module_imports_gymnasium():
    for name in ("src/ai/asking.py", "src/ai/sampling/switches.py", "src/ui/reply_feedback.py",
                 "src/ui/tuning_settings.py"):
        assert "gymnasium" not in (ROOT / name).read_text(encoding="utf-8")


# ── 5. fits ───────────────────────────────────────────────────────────

WRAP = """
import json
from PyQt6.QtWidgets import QApplication
app = QApplication([])
from src.ui import fonts, theme
fonts.apply(app)
theme.apply_palette(app)
from src.ui.styles import get_modern_style
app.setStyleSheet(get_modern_style())
from src.ui.chat_widget import ChatWidget
from src.ui import reply_feedback as rf
out = []
for width in (280, 360):
    chat = ChatWidget()
    chat.resize(width, 520)
    chat.show()
    chat.add_message("You", "Where is the key?")
    chat.add_message("Assistant", "The keeper hid it under the third step of the tower.")
    chat.chat_history.append(rf.question_html(1))
    for _ in range(5):
        app.processEvents()
    view = chat.chat_history
    doc = view.document()
    block = doc.lastBlock()
    lines = block.layout().lineCount()
    out.append([width, view.horizontalScrollBar().maximum(), lines,
                view.viewport().width(), int(doc.idealWidth())])
print(json.dumps(out))
"""


@pytest.mark.parametrize("theme_name", ["light", "nocturne"])
@pytest.mark.parametrize("scale", ["1", "1.5"])
def test_the_line_wraps_in_a_narrow_chat_in_both_themes(theme_name, scale, tmp_path):
    env = dict(os.environ, WRITINGAID_THEME=theme_name, WRITINGAID_SCALE="compact",
               QT_QPA_PLATFORM="offscreen", QT_SCALE_FACTOR=scale, HOME=str(tmp_path))
    out = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.')\n" + WRAP],
                         cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    got = json.loads(out.stdout.strip().splitlines()[-1])
    for width, hmax, lines, viewport, ideal in got:
        assert hmax == 0, (width, got)                      # nothing runs off to the side
        assert lines >= 2, (width, got)                     # the line wraps
        assert ideal <= viewport + 1, (width, got)


def test_the_settings_rows_fit_at_1024_by_600_and_150_percent(qapp):
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import QApplication
    for scale in (1.0, 1.5):
        app_font = QApplication.font()
        if scale != 1.0:
            big = QFont(app_font)
            big.setPointSizeF(app_font.pointSizeF() * scale)
            QApplication.setFont(big)
        try:
            dlg = _settings_host(qapp)
            dlg.host.resize(int((1024 - 120) / scale), 300)
            dlg.host.show()
            qapp.processEvents()
            for w in (dlg.tune_sampling_cb, dlg.reply_questions_cb, dlg.forget_sampling_btn):
                right = w.mapTo(dlg.host, w.rect().topRight()).x()
                assert right <= dlg.host.width(), (scale, w.text(), right, dlg.host.width())
            dlg.host.close()
        finally:
            QApplication.setFont(app_font)
