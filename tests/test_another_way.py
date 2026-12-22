"""Round 241, T (k): *Show another way* (``src/ui/another_way.py``): the same
message answered once more with one setting one level away, and the writer
keeps one. Fake models only.
"""

from __future__ import annotations

import random
import time
from types import SimpleNamespace as NS

import pytest

pytest.importorskip("PyQt6")

from src.ai import asking
from src.ai.sampling import capture, controller, knobs, log, switches
from src.ui import another_way as aw
from src.ui import reply_feedback as rf

FIRST = " ".join(["The ferry came in late and Mara counted the casks on the quay twice."] * 5)
SECOND = " ".join(["Twice she counted the casks, and the ferry was still a lamp in the fog."] * 5)


class Fake:
    """A server's model: answers in turn, keeps what it was asked."""

    def __init__(self, *replies, provider="server"):
        self.replies, self.asked, self.sampling = list(replies), [], None
        self.provider, self.model, self.last_finish = NS(value=provider), "fast", "stop"
        self.server_url = ""

    def generate_text(self, **kw):
        self.asked.append(dict(kw, sampling=dict(self.sampling or {})))
        got = self.replies.pop(0)
        if isinstance(got, Exception):
            raise got
        return got


@pytest.fixture(scope="module")
def qapp():
    from PyQt6.QtWidgets import QApplication
    yield QApplication.instance() or QApplication([])


@pytest.fixture
def ticks():
    store = switches._config()
    store.set(switches.TUNING, True)
    store.set(switches.QUESTIONS, True)
    asking._reset_for_tests(6)
    yield
    controller._reset_for_tests()


def _first(llm, raw=FIRST, project=None, **more):
    """A chat worker that has just answered, as ``ChatWorker.run`` leaves it."""
    rec = capture.start("chat", project)
    choice = controller.settings_for("chat", llm=llm, context={"temperature": 0.7}, rec=rec)
    worker = NS(generation_id="", last_finish="stop", context={"_project": project},
                mode="general", plan=NS(tier="large", llm=llm), usage=None, lookup_log=None,
                isRunning=lambda: False)
    worker.generation_id = capture.end(rec, raw, llm=llm, temperature=0.7, max_tokens=900,
                                       prompt="How does it open?", choice=choice)
    asked = dict(llm=llm, system_prompt="Be brief.", history=[{"role": "user", "content": "Hi"}],
                 max_tokens=900, temperature=0.7, go_on=False, lookups=False, reading=False,
                 web=False)
    asked.update(more)
    aw.keep(worker, raw, choice=choice, **asked)
    return worker


def _chat(qapp, monkeypatch, llm, raw=FIRST, **more):
    from src.ui.chat_widget import ChatWidget
    monkeypatch.setattr(rf, "CHANCE", 1.0)
    chat = ChatWidget()
    worker = _first(llm, raw, **more)
    mw = NS(chat_widget=chat, _pending_mode="general", current_project=None, _chat_worker=worker,
            _chat_history=[{"role": "user", "content": "How does it open?"},
                           {"role": "assistant", "content": raw}],
            _chapters_for_links=lambda: [], _current_chapter_id=lambda: "")
    chat.add_message("You", "How does it open?")
    chat.add_message("Assistant", raw)
    rf.under(mw, raw, "How does it open?")
    for _ in range(3):
        qapp.processEvents()
    return mw, chat


def _wait(qapp, until):
    end = time.monotonic() + 10
    while not until() and time.monotonic() < end:
        qapp.processEvents()
        time.sleep(0.005)
    for _ in range(5):
        qapp.processEvents()
    assert until()


def _words(chat):
    return chat.chat_history.toPlainText()


def _ask(qapp, chat):
    rf.on_link(chat, "howwas:1:another")
    assert aw.WRITING in _words(chat)
    _wait(qapp, lambda: not aw._running and aw.WRITING not in _words(chat))


def _human():
    return {s["generation"]: (s.get("human") or {}).get("label") for s in log.read().steps}


def test_one_setting_one_level_away_and_the_temperature_only_online():
    for engine in ("box", "mlx", None):
        choice = controller.Choice(task="chat", engine=engine)
        seen = {aw.levels_near(choice, 0.7, random.Random(i))[0] for i in range(200)}
        for lv in seen:
            assert sum(abs(a - b) for a, b in zip(lv, knobs.TODAY_LEVELS)) == 1
        assert (len(seen) > 2) is (engine is not None)
        assert aw.levels_near(choice, 0.7)[1] == pytest.approx(1 / len(seen))
    assert aw.near(controller.Choice(task="chat", engine=None), 0.0) == []


def test_the_link_the_second_reply_and_keeping_it(qapp, ticks, monkeypatch):
    llm = Fake(SECOND)
    mw, chat = _chat(qapp, monkeypatch, llm)
    one = mw._chat_worker.generation_id
    assert one and aw.WRITING not in _words(chat) and rf.ANOTHER in _words(chat)
    _ask(qapp, chat)
    sent = llm.asked[0]                                     # the same request but for one setting
    assert sent["prompt"] == "How does it open?" and sent["system_prompt"] == "Be brief."
    assert sent["conversation_history"] == [{"role": "user", "content": "Hi"}]
    assert sent["max_tokens"] == 900
    assert (sent["temperature"] != 0.7) != bool(sent["sampling"])
    assert getattr(llm, "sampling", None) is None                             # put back after it
    words = _words(chat)
    assert FIRST in words and SECOND in words and rf.LEAD not in words
    assert aw.KEEP_THIS in words and aw.KEEP_FIRST in words
    assert mw._chat_history[-1]["content"] == FIRST         # until the writer chooses
    assert chat.last_assistant_message() == FIRST
    chat._on_chat_link_clicked(NS(toString=lambda: f"confirm:{len(chat._confirms) - 1}:0"))
    assert mw._chat_history[-1] == {"role": "assistant", "content": SECOND}
    assert len(mw._chat_history) == 2 and chat.last_assistant_message() == SECOND
    two = mw._chat_worker.generation_id
    assert two and two != one and _human() == {one: "discarded", two: "chosen"}
    assert FIRST in _words(chat)                            # nothing taken off the screen
    row = [s for s in log.read().steps if s["generation"] == two][0]
    assert row["applied"] != row["today"] and row["policy"] == "another"
    assert 0 < row["propensity"] < 1
    for secret in ("ferry", "casks", "brief"):              # numbers and names, never words
        assert secret not in log.log_path().read_text(encoding="utf-8")


def test_keeping_the_first(qapp, ticks, monkeypatch):
    mw, chat = _chat(qapp, monkeypatch, Fake(SECOND))
    one = mw._chat_worker.generation_id
    _ask(qapp, chat)
    two = chat._another["second"].generation_id
    i = len(chat._confirms) - 1
    chat._on_chat_link_clicked(NS(toString=lambda: f"confirm:{i}:1"))
    assert mw._chat_history[-1]["content"] == FIRST and mw._chat_worker.generation_id == one
    assert _human() == {one: "chosen", two: "discarded"}


def test_not_chosen_the_first_stands_and_nothing_is_logged(qapp, ticks, monkeypatch):
    mw, chat = _chat(qapp, monkeypatch, Fake(SECOND))
    _ask(qapp, chat)
    i = len(chat._confirms) - 1
    rf.at_send(mw, "And then?", "general")
    mw._chat_history += [{"role": "user", "content": "And then?"}]
    chat._on_chat_link_clicked(NS(toString=lambda: f"confirm:{i}:0"))     # too late
    assert aw.TOO_LATE in _words(chat)
    assert mw._chat_history[1]["content"] == FIRST
    assert set(_human().values()) == {None}


def test_the_chat_moved_on_while_it_was_written(qapp, ticks, monkeypatch):
    mw, chat = _chat(qapp, monkeypatch, Fake(SECOND))
    rf.on_link(chat, "howwas:1:another")
    mw.current_project = object()                           # another project opened
    _wait(qapp, lambda: not aw._running)
    assert SECOND not in _words(chat) and mw._chat_history[-1]["content"] == FIRST


@pytest.mark.parametrize("bad", ["", "Error generating text: no answer", RuntimeError("down")])
def test_a_second_reply_that_does_not_come_leaves_the_first(qapp, ticks, monkeypatch, bad):
    mw, chat = _chat(qapp, monkeypatch, Fake(bad))
    first = mw._chat_worker
    _ask(qapp, chat)
    assert "the first reply stands" in _words(chat) and aw.KEEP_THIS not in _words(chat)
    assert mw._chat_history[-1]["content"] == FIRST and mw._chat_worker is first


def test_a_change_to_the_project_is_never_made_or_offered_twice(qapp, ticks, monkeypatch):
    tag = "<create_character><name>Odo</name></create_character>"
    mw, chat = _chat(qapp, monkeypatch, Fake(f"{SECOND}\n{tag}"))
    _ask(qapp, chat)
    assert SECOND in _words(chat) and "Odo" not in _words(chat)
    for kw in (dict(raw=f"{FIRST}\n{tag}"), dict(raw=FIRST, web=True)):
        raw = kw.pop("raw")
        worker = _first(Fake(), raw, **kw)
        assert aw.offered(NS(_chat_worker=worker), FIRST, "How?") is None


def test_with_the_ticks_off_nothing_is_kept():
    worker = _first(Fake())
    assert worker.generation_id == "" and worker.asked_with is None


def test_a_reply_that_is_being_written_is_waited_for(qapp, ticks, monkeypatch):
    mw, chat = _chat(qapp, monkeypatch, Fake(SECOND))
    mw._chat_worker.isRunning = lambda: True
    rf.on_link(chat, "howwas:1:another")
    assert aw.BUSY in _words(chat) and not aw._running
    assert rf.ANOTHER in _words(chat)                       # the question is still there


def test_a_reply_with_lookups_is_asked_with_them_again(qapp, ticks, monkeypatch):
    from src.ai import project_lookup
    got = {}

    def lookups(**kw):
        got.update(kw)
        return SECOND, [{"calls": []}]
    monkeypatch.setattr(project_lookup, "run_with_lookups", lookups)
    mw, chat = _chat(qapp, monkeypatch, Fake(), lookups=True)
    _ask(qapp, chat)
    assert got["prompt"] == "How does it open?" and got["max_lookup_rounds"] == 2
    assert SECOND in _words(chat)


def test_the_learner_takes_the_pair_and_the_monitor_does_not(ticks, monkeypatch):
    from src.ai.sampling import monitor
    seen = []
    monkeypatch.setattr(monitor, "record", lambda entry, full: seen.append(full["mode"]))
    monkeypatch.setattr(controller, "_load_gated", lambda run: object())
    monkeypatch.setattr(controller, "_baseline", lambda *a: None)
    for mode in ("another", "on"):
        controller.learn({"kind": "episode", "generation": mode, "r": 0.1, "v": 0.5,
                          "task": "chat", "engine": "box", "model": "fast", "run": "r",
                          "mode": mode, "c": [0.0], "levels": [2, 3, 0, 0]})
    assert seen == ["on"]
