"""LF.27: what voice input hears reaches the window, and nothing of the writer's
is lost or written over by it.

The app's own service (``STTService``) and its real second thread, with a
stand-in for the microphone, the recogniser and the model. No sound, no
microphone and no speech model: loading one fails the test.
"""

import ast
import os
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))

from PyQt6 import sip  # noqa: E402
from PyQt6.QtGui import QCloseEvent  # noqa: E402
from PyQt6.QtWidgets import QMainWindow  # noqa: E402

from src.services import stt_service  # noqa: E402
from test_chat_side_panel import _FakeWorker, _no_boxes, app, window  # noqa: E402,F401

SRC = Path(__file__).resolve().parent.parent / "src"
OFF = "Voice input (Ctrl+Shift+V)"


class _Room:
    """What is said in it, for the stand-ins below."""

    def __init__(self):
        self.said = threading.Event()        # the speaker has finished
        self.open = threading.Event()        # the microphone listens
        self.words, self.fault, self.mic_fault = "", None, None


@pytest.fixture
def room(monkeypatch):
    r = _Room()

    class Stream:
        def read(self, _size):
            r.said.wait(0.01)                # a sound card gives a piece every so often
            return b"\0\0"

        def close(self):
            pass

    class Microphone:
        def __init__(self):
            if r.mic_fault:
                raise r.mic_fault

        def __enter__(self):
            self.stream = Stream()
            return self

        def __exit__(self, *_):
            self.stream.close()
            self.stream = None

    class Recognizer:
        def adjust_for_ambient_noise(self, source, duration):
            source.stream.read(1024)

        def listen(self, source, timeout, phrase_time_limit):
            r.open.set()
            while not r.said.is_set():
                source.stream.read(1024)
            return SimpleNamespace(words=r.words)

    sr = SimpleNamespace(Microphone=Microphone, Recognizer=Recognizer,
                         WaitTimeoutError=type("WaitTimeoutError", (Exception,), {}),
                         UnknownValueError=type("UnknownValueError", (Exception,), {}),
                         RequestError=type("RequestError", (Exception,), {}))
    monkeypatch.setattr(stt_service, "sr", sr, raising=False)
    monkeypatch.setattr(stt_service, "_SR_AVAILABLE", True)
    monkeypatch.setattr(stt_service, "_detect_best_engine", lambda: stt_service.STTEngine.GOOGLE)
    for loads in ("_ensure_whisper_model", "_ensure_moonshine_model"):
        monkeypatch.setattr(stt_service.STTService, loads, lambda self: pytest.fail("a speech model was loaded"))
    svc = stt_service.STTService()
    started = []

    def transcribe(audio):
        if r.fault:
            raise r.fault
        return audio.words
    monkeypatch.setattr(svc, "_transcribe_google", transcribe)
    monkeypatch.setattr(stt_service, "_stt_instance", svc)
    r.svc, r.sr, r.threads = svc, sr, started
    yield r
    svc.stop()
    r.said.set()
    for t in started:
        t.join(10)
        assert not t.is_alive()
    import atexit
    atexit.unregister(svc.shutdown)


def _listen(r, win):
    from src.ui.main_window import MainWindow
    win.settings["stt_engine"] = "google"        # the writer's choice: Auto-detect asks before Google (LF.31)
    MainWindow._toggle_voice_input(win)
    if r.svc._thread not in r.threads:
        r.threads.append(r.svc._thread)
    return r.svc._thread


def _heard(app, r, words=""):
    """The speaker ends; the thread has told all it had to; then our turns."""
    r.words = words or r.words
    r.said.set()
    r.svc._thread.join(10)
    assert not r.svc._thread.is_alive()
    for _ in range(5):
        app.processEvents()


def _say(app, r, win, words):
    r.said.clear()
    _listen(r, win)
    _heard(app, r, words)


@pytest.fixture
def chat(window, monkeypatch):
    import src.ui.main_window as mw
    monkeypatch.setattr(mw, "ChatWorker", _FakeWorker)
    _FakeWorker.sent = []
    window.chat_widget.set_mode("general")
    return window.chat_widget


def _page(window):
    return window.manuscript_editor.current_chapter_editor.editor


def _cursor(editor, start, end=None):
    c = editor.textCursor()
    c.setPosition(start)
    if end is not None:
        c.setPosition(end, c.MoveMode.KeepAnchor)
    editor.setTextCursor(c)


# ── What was heard reaches the window ──────────────────────────────────

def test_write_puts_the_words_in_the_open_chapter_at_the_cursor(app, window, chat, room):
    page = _page(window)
    _cursor(page, len("Mara walked "))
    _listen(room, window)
    app.processEvents()
    assert chat.mic_button.toolTip() == "Listening... click to cancel"
    _heard(app, room, "Write the pier was empty")
    assert page.toPlainText() == "Mara walked the pier was emptythe pier."
    assert chat.mic_button.toolTip() == OFF and _FakeWorker.sent == []
    page.undo()
    assert page.toPlainText() == "Mara walked the pier."


def test_other_words_go_to_chat_and_are_sent_at_once(app, window, chat, room):
    _say(app, room, window, "how many boats are there")
    assert _FakeWorker.sent == ["how many boats are there"] and chat.input_field.text() == ""
    said = chat.chat_history.toPlainText()
    assert "how many boats are there" in said and "count the boats twice" in said
    assert _page(window).toPlainText() == "Mara walked the pier." and chat.mic_button.toolTip() == OFF


class _Window(QMainWindow):
    """A window that writes down what it is told."""

    def __init__(self, told):
        super().__init__()
        self.settings, self.told = {}, told

    def _update_mic_state(self, active):
        self.told.append("listening" if active else "ended")

    def _handle_voice_result(self, text):
        self.told.append(text)

    def _on_voice_error(self, msg):
        self.told.append(msg)


def test_what_the_thread_tells_arrives_in_order(app, room):
    """Two listenings, both over before the window has its turn."""
    told = []
    win = _Window(told)
    for words in ("one", "two"):
        room.said.clear()
        _listen(room, win)
        room.words = words
        room.said.set()
        room.svc._thread.join(10)
    for _ in range(5):
        app.processEvents()
    assert told == ["listening", "ended", "one", "listening", "ended", "two"]
    sip.delete(win)


FAULTS = {
    "no words": (lambda sr: sr.WaitTimeoutError(), "speak again"),
    "not made out": (lambda sr: sr.UnknownValueError(), "say it again"),
    "no answer": (lambda sr: sr.RequestError("recognition connection failed"), "internet"),
    "no engine": (lambda sr: RuntimeError("No Whisper library installed. Run:\n  pip install faster-whisper"),
                  "Settings ▸ Voice & Audio"),
    "anything else": (lambda sr: RuntimeError("tensor of 3 by 4"), "Settings ▸ Voice & Audio"),
}


@pytest.mark.parametrize("fault, what_to_do", FAULTS.values(), ids=list(FAULTS))
def test_an_error_is_shown_once_with_what_to_do(app, window, chat, room, fault, what_to_do):
    shown = []
    window.statusBar().messageChanged.connect(shown.append)
    room.fault = fault(room.sr)
    _say(app, room, window, "never made out")
    (said,) = [s for s in shown if s]
    assert said.startswith("Voice: ") and what_to_do in said and "\n" not in said
    assert not any(x in said for x in ("pip", "tensor", "recognition"))
    assert chat.mic_button.toolTip() == OFF and not room.svc.is_listening()
    window.statusBar().ensurePolished()
    assert window.statusBar().fontMetrics().horizontalAdvance(said) < 1024 - 40


def test_a_microphone_that_cannot_be_opened_is_heard_of(app, window, chat, room):
    room.mic_fault = OSError("[Errno -9996] Invalid input device")
    _say(app, room, window, "")
    assert "microphone" in window.statusBar().currentMessage() and "9996" not in window.statusBar().currentMessage()
    assert chat.mic_button.toolTip() == OFF


# ── The window goes; the listening ends ────────────────────────────────

def test_nothing_lands_on_a_window_that_has_gone(app, room):
    told = []
    win = _Window(told)
    _listen(room, win)
    app.processEvents()
    sip.delete(win)
    _heard(app, room, "one")
    assert told == ["listening"]


def _close(window, monkeypatch):
    # (The list of windows is one for the process: other tests' are not ours to close.)
    monkeypatch.setattr(window.window_manager, "get_secondary_windows", lambda: [])
    window.closeEvent(QCloseEvent())


def test_closing_the_window_ends_the_listening(app, window, chat, room, monkeypatch):
    thread = _listen(room, window)
    assert room.open.wait(10)
    _close(window, monkeypatch)
    assert not thread.is_alive() and not room.svc.is_listening()        # nobody had spoken


def test_words_on_their_way_as_the_window_closes_are_not_sent(app, window, chat, room, monkeypatch):
    _listen(room, window)
    room.words = "how many boats are there"
    room.said.set()
    room.svc._thread.join(10)                                         # told, and waiting its turn
    _close(window, monkeypatch)
    for _ in range(5):
        app.processEvents()
    assert _FakeWorker.sent == []


def test_what_was_cancelled_stays_cancelled_when_it_listens_again(app, room):
    """The second listening cleared the first one's stop: both then heard."""
    told = []
    win = _Window(told)
    first = _listen(room, win)
    _listen(room, win)                                                # the button again: cancelled
    second = _listen(room, win)
    assert second is not first
    _heard(app, room, "once")
    first.join(10)
    for _ in range(5):
        app.processEvents()
    assert told == ["listening", "ended", "listening", "ended", "once"]
    sip.delete(win)


# ── Nothing of the writer's is lost or written over ────────────────────

def test_words_that_are_selected_stay(app, window, chat, room):
    page = _page(window)
    _cursor(page, 5, 11)                                              # "walked"
    _say(app, room, window, "write slowly")
    assert page.toPlainText() == "Mara walkedslowly the pier."


def _held(window, chat, words, said):
    assert chat.input_field.text() == words and _FakeWorker.sent == []
    assert said in window.statusBar().currentMessage() and "not sent" in window.statusBar().currentMessage()


def test_another_chapter_opened_meanwhile_is_not_written_in(app, window, chat, room):
    room.said.clear()
    _listen(room, window)
    window.manuscript_editor.open_chapter("c2")
    app.processEvents()
    _heard(app, room, "Write the pier was empty")
    assert _page(window).toPlainText() == "Two."
    _held(window, chat, "the pier was empty", "another chapter")


def test_with_no_chapter_open_the_words_are_kept_in_chats_box(app, window, chat, room, monkeypatch):
    monkeypatch.setattr(window.manuscript_editor, "current_chapter_editor", None)
    _say(app, room, window, "write the pier was empty")
    _held(window, chat, "the pier was empty", "no chapter")


def test_what_is_typed_in_chat_stays_and_nothing_is_sent(app, window, chat, room):
    chat.input_field.setText("Half a question about")
    _say(app, room, window, "the boats")
    _held(window, chat, "Half a question about\nthe boats", "Chat")


@pytest.mark.parametrize("words", ("Change the climax to the boats all burn.",
                                   "Change chapter 1's summary to Mara leaves."))
def test_words_that_would_change_the_outline_wait_to_be_sent(app, window, chat, room, words):
    """Chat does these at once and has no Undo for them; misheard, they would
    take the place of the writer's own."""
    plot = window.current_project.story_planning
    before = plot.model_dump()
    _say(app, room, window, words)
    _held(window, chat, words, "Chat")
    assert plot.model_dump() == before


@pytest.mark.parametrize("how, sent", (("replace_chapter", False), ("replace_selection", False),
                                       ("insert_at_cursor", True)))
def test_in_write_mode_a_reply_that_replaces_words_is_not_asked_for(app, window, chat, room, monkeypatch, how, sent):
    chat.set_mode("writer")
    monkeypatch.setattr(chat, "get_insert_mode", lambda: how)
    asked = []
    chat.message_sent.disconnect()
    chat.message_sent.connect(lambda *a: asked.append(a))
    _say(app, room, window, "the storm comes in")
    assert asked == ([("the storm comes in", "writer", how)] if sent else [])
    assert chat.input_field.text() == ("" if sent else "the storm comes in")


def test_an_interview_with_nobody_chosen_keeps_the_words(app, window, chat, room):
    chat.set_mode("interview")
    _say(app, room, window, "where were you that night")
    _held(window, chat, "where were you that night", "Chat")


# ── The same fault, refused ────────────────────────────────────────────

_TIMERS = {"soon", "singleShot", "QTimer"}


def _name(node):
    return getattr(node, "attr", getattr(node, "id", ""))


def _timers_in_threads(source):
    """Lines where a timer is started in a function given to a ``Thread``, or to
    a voice's service as its callback, or in one of the same file that it calls."""
    tree = ast.parse(source)
    functions = {}
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.setdefault(n.name, []).append(n)
    todo = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and _name(n.func) == "Thread":
            todo += [k.value for k in n.keywords if k.arg == "target"]
        elif isinstance(n, ast.Call) and _name(n.func) == "set_callbacks":
            todo += [k.value for k in n.keywords]
        elif isinstance(n, ast.Assign) and any(
                isinstance(t, ast.Attribute) and t.attr in ("on_result", "on_error", "on_listening")
                for t in n.targets):
            todo.append(n.value)
    seen, found = set(), []
    while todo:
        n = todo.pop()
        bodies = [n] if isinstance(n, (ast.Lambda, ast.FunctionDef, ast.AsyncFunctionDef)) else functions.get(_name(n), [])
        for body in bodies:
            if id(body) in seen:
                continue
            seen.add(id(body))
            for call in (c for c in ast.walk(body) if isinstance(c, ast.Call)):
                if _name(call.func) in _TIMERS:
                    found.append(call.lineno)
                elif isinstance(call.func, ast.Name) or _name(getattr(call.func, "value", None)) == "self":
                    todo.append(call.func)
    return sorted(set(found))


def test_no_timer_is_started_in_a_thread_of_the_apps():
    """It never rings (LF.19, LF.27): ``main_turn.in_turn`` instead."""
    found = {p.relative_to(SRC).as_posix(): lines for p in sorted(SRC.rglob("*.py")) if not p.name.startswith("._")
             and (lines := _timers_in_threads(p.read_text(encoding="utf-8")))}
    assert found == {}


@pytest.mark.parametrize("source, lines", (
    ("def go(self):\n def work():\n  soon(self.done, self)\n Thread(target=work).start()", [3]),
    ("class A:\n def go(self): threading.Thread(target=self.run)\n def run(self): self.end()\n"
     " def end(self): QTimer.singleShot(0, print)", [4]),
    ("def go(stt):\n stt.on_result = lambda t: soon(lambda: say(t))", [2]),
    ("def go(self):\n def landed(): QTimer.singleShot(9, landed)\n Thread(target=work)\n landed()", []),
))
def test_the_refusal_sees_the_fault_and_only_that(source, lines):
    assert _timers_in_threads(source) == lines


# ── Erasing a dropped subproject's folder on an older Python ───────────

@pytest.mark.parametrize("version, way", (((3, 10), "onerror"), ((3, 11, 9), "onerror"), ((3, 12), "onexc"),
                                          ((3, 14, 1), "onexc")))
def test_a_folder_is_removed_on_each_python(version, way, monkeypatch, tmp_path, capsys):
    """``onexc`` is new in 3.12: on 3.10 and 3.11 the call raised."""
    import shutil
    from src.models.project import _remove_tree
    ways, tree, unlink = [], shutil.rmtree, os.unlink

    def rmtree(path, **how):
        ways.extend(how)
        tree(path, **how)

    def gone(path, *a, **k):
        unlink(path, *a, **k)
        raise FileNotFoundError(2, "No such file or directory", str(path))

    def stuck(path, *a, **k):
        raise PermissionError(13, "Permission denied", str(path))
    monkeypatch.setattr(shutil, "rmtree", rmtree)
    for name in ("one", "two"):
        (tmp_path / name / "in").mkdir(parents=True)
        (tmp_path / name / "in" / "a.md").write_text("Words.")
    monkeypatch.setattr(os, "unlink", gone)
    assert _remove_tree(tmp_path / "one", version) is True and not (tmp_path / "one").exists()
    monkeypatch.setattr(os, "unlink", stuck)
    assert _remove_tree(tmp_path / "two", version) is False
    assert (tmp_path / "two/in/a.md").is_file() and ways == [way] * 3        # it tries twice
    assert "could not fully remove" in capsys.readouterr().out
