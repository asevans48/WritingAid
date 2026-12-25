"""LF.31: with no speech engine, the computer's own dictation; Google only
after asking. LF.33: the yes to Google shown in Settings, and taken back.

Stand-ins only: no sound, no microphone, and macOS's real dictation is never
asked for (``_never_the_real_one`` refuses it for every test here).
"""

import os
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))

from PyQt6.QtCore import Qt  # noqa: E402
from PyQt6.QtWidgets import QApplication, QComboBox, QFormLayout, QLineEdit, QMessageBox, QWidget  # noqa: E402

from src.services import own_speech, stt_service  # noqa: E402
from src.services.stt_service import STTEngine  # noqa: E402
from src.ui import computer_dictation  # noqa: E402
from test_chat_side_panel import _FakeWorker, _no_boxes, app, window  # noqa: E402,F401


class _Mac:
    """macOS's application, as far as this is concerned."""

    def __init__(self, answers=True, takes=True):
        self.answers, self.takes, self.asked = answers, takes, []

    def respondsToSelector_(self, _call):
        return self.answers

    def sendAction_to_from_(self, call, to, sender):
        assert to is None and sender is None
        self.asked.append(call)
        if isinstance(self.takes, Exception):
            raise self.takes
        return self.takes


@pytest.fixture(autouse=True)
def _never_the_real_one(monkeypatch):
    monkeypatch.setattr(own_speech, "_appkit", lambda: pytest.fail("the real AppKit was asked for"))


@pytest.fixture
def mac(monkeypatch):
    def give(app="one", platform="darwin", **how):
        app = _Mac(**how) if app == "one" else app
        monkeypatch.setattr(own_speech.sys, "platform", platform)
        monkeypatch.setattr(own_speech, "_appkit", lambda: SimpleNamespace(NSApp=lambda: app))
        return app
    yield give
    monkeypatch.undo()                                  # sys.platform is everybody's


def _raises(error):
    def f(*_a, **_k):
        raise error
    return f


# ── The computer's own ────────────────────────────────────────────────

def test_a_computer_that_has_it_is_asked_by_the_systems_own_calls(mac):
    app = mac()
    assert own_speech.has() is True and app.asked == []          # looking starts nothing
    assert own_speech.start() is True and own_speech.stop() is True
    assert app.asked == ["startDictation:", "stopDictation:"]


@pytest.mark.parametrize("how", (dict(platform="win32"), dict(platform="linux"), dict(app=None),
                                 dict(answers=False)), ids=str)
def test_a_computer_without_it_is_not_asked(mac, how):
    app = mac(**how)
    assert (own_speech.has(), own_speech.start(), own_speech.stop()) == (False, False, False)
    assert app is None or app.asked == []


@pytest.mark.parametrize("error", (ImportError("No module named AppKit"), RuntimeError("anything")), ids=repr)
def test_nothing_that_goes_wrong_gets_out(mac, monkeypatch, error):
    mac()
    monkeypatch.setattr(own_speech, "_appkit", _raises(error))
    assert (own_speech.has(), own_speech.start(), own_speech.stop()) == (False, False, False)


def test_a_refusal_an_error_and_another_thread_are_all_no(mac):
    mac(takes=False)
    assert own_speech.has() is True and own_speech.start() is False
    mac(takes=RuntimeError("refused"))
    assert own_speech.start() is False
    app, got = mac(), []
    t = threading.Thread(target=lambda: got.append(own_speech.start()))
    t.start()
    t.join(10)
    assert got == [False] and app.asked == []


@pytest.mark.parametrize("installed, has, engine", (
    (("faster_whisper", "whisper", "moonshine"), True, STTEngine.WHISPER_LOCAL),
    (("whisper",), True, STTEngine.WHISPER_LOCAL),
    (("moonshine",), True, STTEngine.MOONSHINE),
    ((), True, STTEngine.COMPUTER),
    ((), False, STTEngine.GOOGLE),
))
def test_what_auto_detect_comes_to(monkeypatch, installed, has, engine):
    import importlib.util
    monkeypatch.setattr(importlib.util, "find_spec", lambda name, *a: object() if name in installed else None)
    monkeypatch.setattr(own_speech, "has", lambda: has)
    assert stt_service._detect_best_engine() == engine
    assert stt_service.engine_for("auto") == stt_service.engine_for("not known") == engine
    assert stt_service.engine_for("computer") == (STTEngine.COMPUTER if has else engine)
    for chosen in ("whisper_local", "moonshine", "google"):
        assert stt_service.engine_for(chosen).value == chosen


# ── 🎤 ─────────────────────────────────────────────────────────────────

@pytest.fixture
def desk(window, monkeypatch):
    """The window with no speech engine installed. ``heard``: what the app's own
    microphone was opened with (nothing listens). ``own``: the computer's."""
    import src.ui.main_window as mw
    monkeypatch.setattr(mw, "ChatWorker", _FakeWorker)
    _FakeWorker.sent = []
    monkeypatch.setattr(stt_service, "_installed", lambda name: False)
    monkeypatch.setattr(stt_service, "_SR_AVAILABLE", True)
    monkeypatch.setattr(stt_service, "sr", SimpleNamespace(
        Recognizer=lambda: None, Microphone=lambda *a: pytest.fail("a microphone was opened")), raising=False)
    svc = stt_service.STTService()
    d = SimpleNamespace(win=window, svc=svc, heard=[], started=[], has=True, takes=True, said=[], saved=[])
    monkeypatch.setattr(svc, "start", lambda: d.heard.append(svc._engine))
    monkeypatch.setattr(stt_service, "_stt_instance", svc)
    monkeypatch.setattr(own_speech, "has", lambda: d.has)

    def start():
        d.started.append(QApplication.focusWidget())
        return d.takes
    monkeypatch.setattr(own_speech, "start", start)
    monkeypatch.setattr(window.ai_config, "save_settings", lambda s: d.saved.append(s) or True)
    monkeypatch.setattr(QMessageBox, "exec", lambda box: pytest.fail("a question was asked"))
    window.settings["stt_engine"] = "auto"
    window.activateWindow()
    QApplication.processEvents()
    window.statusBar().messageChanged.connect(lambda s: d.said.append(s) if s else None)
    yield d
    import atexit
    atexit.unregister(svc.shutdown)


def _answer(monkeypatch, words):
    """Click the button of that name. Returns the questions asked."""
    asked = []

    def click(box):
        asked.append((box.text(), box.defaultButton().text(), box.escapeButton().text()))
        next(b for b in box.buttons() if b.text().replace("&", "") == words).click()
    monkeypatch.setattr(QMessageBox, "exec", click)
    return asked


def _press(d):
    d.win.chat_widget.mic_button.click()
    QApplication.processEvents()


def _page(d):
    return d.win.manuscript_editor.current_chapter_editor.editor


def _select(page, start, end):
    c = page.textCursor()
    c.setPosition(start)
    c.setPosition(end, c.MoveMode.KeepAnchor)
    page.setTextCursor(c)


def _nothing_else(d):
    assert d.heard == [] and _FakeWorker.sent == [] and d.saved == []
    assert d.win.chat_widget.mic_button.toolTip() == "Voice input (Ctrl+Shift+V)"      # not "Listening..."


def test_with_a_chapter_open_the_keyboard_goes_there_and_nothing_moves(desk, monkeypatch):
    monkeypatch.setattr(threading, "Thread", lambda *a, **k: pytest.fail("a thread was started"))
    page = _page(desk)
    _select(page, 5, 11)
    desk.win.chat_widget.mic_button.setFocus()                    # no text box has the keyboard
    _press(desk)
    assert desk.started == [page]
    assert page.textCursor().selectedText() == "walked" and page.textCursor().anchor() == 5
    assert page.toPlainText() == "Mara walked the pier."
    (said,) = desk.said
    assert "dictation" in said and "where the cursor is" in said and "Esc" in said and _fits(desk, said)
    _nothing_else(desk)


def test_a_text_box_that_has_the_keyboard_keeps_it(desk):
    from src.ui import chat_side
    chat_side.show_chat(desk.win)
    box = desk.win.chat_widget.input_field
    box.setText("Half a question")
    box.setFocus()
    _press(desk)
    assert desk.started == [box] and box.text() == "Half a question"
    _nothing_else(desk)


def test_a_click_on_the_button_does_not_take_the_keyboard(desk):
    assert not desk.win.chat_widget.mic_button.focusPolicy() & Qt.FocusPolicy.ClickFocus.value


@pytest.mark.parametrize("why", ("none is open", "another screen is in front", "it cannot be typed in"))
def test_with_no_chapter_to_type_in_it_is_chats_box(desk, monkeypatch, why):
    if why == "none is open":
        monkeypatch.setattr(desk.win.manuscript_editor, "current_chapter_editor", None)
    elif why == "it cannot be typed in":
        _page(desk).setReadOnly(True)
    else:
        from src.ui import screen_groups
        screen_groups.show(desk.win, desk.win.characters_widget)
        QApplication.processEvents()
        assert not _page(desk).isVisible()
    desk.win.setFocus()
    _press(desk)
    assert desk.started == [desk.win.chat_widget.input_field]
    _nothing_else(desk)


def test_a_box_that_only_shows_words_is_passed_over(desk):
    line = QLineEdit(desk.win)
    line.setReadOnly(True)
    line.show()
    line.setFocus()
    _press(desk)
    assert desk.started == [_page(desk)]


@pytest.mark.parametrize("installed, engine", (("whisper", "whisper_local"), ("moonshine", "moonshine")))
def test_an_engine_that_is_installed_is_used_as_before(desk, monkeypatch, installed, engine):
    monkeypatch.setattr(stt_service, "_installed", lambda name: name == installed)
    _press(desk)
    assert desk.started == [] and [e.value for e in desk.heard] == [engine]


# ── Refused, and Google ────────────────────────────────────────────────

def _fits(desk, said):
    bar = desk.win.statusBar()
    bar.ensurePolished()
    return bar.fontMetrics().horizontalAdvance(said) < 1024 - 40


def test_dictation_that_does_not_start_is_said_once_then_google_is_asked_about(desk, monkeypatch):
    desk.takes = False
    asked = _answer(monkeypatch, "Cancel")
    _press(desk)
    (said,) = desk.said
    assert "did not start" in said and "System Settings ▸ Keyboard ▸ Dictation" in said and _fits(desk, said)
    assert len(asked) == 1 and "did not start" in asked[0][0] and "sent to Google" in asked[0][0]
    _nothing_else(desk)


def test_cancel_listens_to_nothing_and_is_asked_again(desk, monkeypatch):
    desk.has = False
    asked = _answer(monkeypatch, "Cancel")
    _press(desk)
    _press(desk)
    assert len(asked) == 2 and desk.started == [] and computer_dictation.AGREED not in desk.win.settings
    text, default, escape = asked[0]
    assert "No speech engine" in text and "sent to Google" in text and default == escape == "Cancel"
    _nothing_else(desk)


def test_use_google_is_remembered_and_not_asked_again(desk, monkeypatch):
    desk.has = False
    asked = _answer(monkeypatch, "Use Google")
    kept = dict(desk.win.ai_config.settings)
    _press(desk)
    assert desk.saved == [{computer_dictation.AGREED: True}]
    _press(desk)
    desk.win.settings = {"stt_engine": "auto"}                    # what Settings' Save leaves
    monkeypatch.setattr(desk.win.ai_config, "settings", {**kept, **desk.saved[0]})
    _press(desk)
    assert len(asked) == 1 and len(desk.saved) == 1 and desk.heard == [STTEngine.GOOGLE] * 3


def test_after_a_yes_a_refusal_goes_to_google_and_says_so(desk):
    desk.takes = False
    desk.win.settings[computer_dictation.AGREED] = True
    _press(desk)
    assert desk.heard == [STTEngine.GOOGLE] and "Google" in desk.said[0] and _fits(desk, desk.said[0])


def test_the_computers_own_chosen_in_settings_never_becomes_google_unasked(desk, monkeypatch):
    desk.takes = False
    desk.win.settings.update({"stt_engine": "computer", computer_dictation.AGREED: True})
    asked = _answer(monkeypatch, "Use Google")
    _press(desk)
    _press(desk)
    assert len(asked) == 2 and desk.heard == [STTEngine.GOOGLE] * 2 and desk.saved == []


def test_google_chosen_in_settings_is_never_asked_about(desk):
    desk.win.settings["stt_engine"] = "google"
    _press(desk)
    assert desk.heard == [STTEngine.GOOGLE] and desk.started == [] and desk.saved == []


def test_the_service_never_sends_to_google_in_the_computers_place(monkeypatch):
    """Should it ever be asked to listen for it, it says so instead."""
    from contextlib import nullcontext
    svc = stt_service.STTService()
    kinds = {n: type(n, (Exception,), {}) for n in ("WaitTimeoutError", "UnknownValueError", "RequestError")}
    monkeypatch.setattr(stt_service, "sr", SimpleNamespace(
        Microphone=lambda: nullcontext(SimpleNamespace(stream=None)), **kinds), raising=False)
    svc._recognizer = SimpleNamespace(adjust_for_ambient_noise=lambda *a, **k: None, listen=lambda *a, **k: None)
    monkeypatch.setattr(svc, "_transcribe_google", lambda a: pytest.fail("sent to Google"))
    told = []
    svc.on_error = told.append
    svc.set_engine(STTEngine.COMPUTER)
    svc._listen(threading.Event(), None)
    assert len(told) == 1 and "own dictation" in told[0]
    import atexit
    atexit.unregister(svc.shutdown)


# ── Settings ───────────────────────────────────────────────────────────

def test_the_line_in_settings_is_there_only_where_the_computer_has_it(app, monkeypatch):
    for has in (True, False):
        monkeypatch.setattr(own_speech, "has", lambda: has)
        box = QComboBox()
        computer_dictation.add_line(box)
        assert [box.itemData(i) for i in range(box.count())] == (["computer"] if has else [])
        assert not has or "computer's own" in box.itemText(0)


def test_a_stored_choice_this_computer_has_not_is_auto_detect_and_stays_stored(desk, monkeypatch):
    desk.has = False
    desk.win.settings["stt_engine"] = "computer"
    asked = _answer(monkeypatch, "Cancel")
    _press(desk)
    assert len(asked) == 1 and desk.started == [] and desk.saved == []
    assert desk.win.settings["stt_engine"] == "computer"


# ── The yes to Google, in Settings (LF.33) ─────────────────────────────

AGREED = computer_dictation.AGREED


class _Page:
    """Settings, as far as this is concerned: "Engine:" and the box under it.
    ``then``: what the writer does before Save, or Cancel."""

    def __init__(self, settings, config=None, then=lambda page: None, save=True):
        self.settings, self._then, self._save = dict(settings), then, save
        if config is not None:
            self.ai_config = config
        self.holder = QWidget()
        form = QFormLayout(self.holder)
        self.engine = QComboBox()
        for name in ("auto", "whisper_local", "moonshine", "computer", "google"):
            self.engine.addItem(name, name)
        self.engine.setCurrentIndex(self.engine.findData(settings.get("stt_engine", "auto")))
        form.addRow("Engine:", self.engine)
        self.switch = computer_dictation.GoogleSwitch(form, self.engine, self)
        self.check = self.switch.check

    def exec(self):
        self._then(self)
        return self._save

    def get_settings(self):                                       # made afresh, as Settings makes it
        return {"stt_engine": self.engine.currentData(), **self.switch.values()}


@pytest.fixture
def settings(desk, monkeypatch):
    """Open Settings by the app's own way in, and Save or Cancel. Nothing is on disk."""
    import src.ui.main_window as mw
    from src.config import shared_settings
    config = desk.win.ai_config
    monkeypatch.setattr(config, "settings", {k: v for k, v in config.settings.items() if k != AGREED})
    monkeypatch.setattr(config, "save_settings", lambda s: (config.settings.update(s), desk.saved.append(dict(s)))[1] is None)
    monkeypatch.setattr(shared_settings, "fresh", dict)
    desk.has, seen = False, []

    def open_(then=lambda page: None, save=True):
        monkeypatch.setattr(mw, "SettingsDialog",
                            lambda settings, _parent: seen.append(_Page(settings, then=then, save=save)) or seen[-1])
        desk.win._show_settings()
        return seen[-1]
    return open_


@pytest.mark.parametrize("window, app_, ticked", (
    ({}, {}, False), ({AGREED: True}, {}, True), ({}, {AGREED: True}, True),
    ({}, {AGREED: False}, False), ({AGREED: True}, {AGREED: False}, False)), ids=str)
def test_the_box_is_ticked_as_the_question_would_find_it(app, window, app_, ticked):
    config = SimpleNamespace(settings=dict(app_))
    page = _Page(window, config)
    assert page.check.isChecked() is ticked
    assert computer_dictation.agreed(SimpleNamespace(settings=window, ai_config=config)) is ticked
    assert page.switch.values() == {} and page.settings == window and config.settings == app_    # showing it writes nothing
    said = page.check.text()
    assert "Auto-detect may use Google" in said and "sent to Google" in said and page.check.toolTip()
    page.check.click()
    assert page.switch.values() == {AGREED: not ticked}


def test_a_yes_is_shown_and_unticking_it_is_asked_about_again(desk, settings, monkeypatch):
    asked = _answer(monkeypatch, "Use Google")
    _press(desk)
    assert len(asked) == 1 and desk.saved == [{AGREED: True}]
    page = settings()                                             # saved with the box as it was
    assert page.check.isChecked() and AGREED not in desk.saved[-1]
    _press(desk)
    assert len(asked) == 1 and settings().check.isChecked()       # still a yes
    settings(lambda page: page.check.click())
    assert desk.saved[-1][AGREED] is False
    asked = _answer(monkeypatch, "Cancel")
    heard = len(desk.heard)
    _press(desk)
    assert len(asked) == 1 and len(desk.heard) == heard and not settings().check.isChecked()


def test_ticked_and_saved_is_a_yes_and_nothing_is_asked(desk, settings):
    settings(lambda page: page.check.click())
    assert desk.saved == [{"stt_engine": "auto", AGREED: True}]
    _press(desk)                                                  # a question would fail the test
    assert desk.heard == [STTEngine.GOOGLE] and settings().check.isChecked()


def test_cancel_in_settings_changes_nothing(desk, settings, monkeypatch):
    settings(lambda page: page.check.click(), save=False)
    assert desk.saved == [] and AGREED not in desk.win.settings and AGREED not in desk.win.ai_config.settings
    asked = _answer(monkeypatch, "Cancel")
    _press(desk)
    assert len(asked) == 1 and desk.heard == []


def test_settings_saved_with_the_box_untouched_gains_no_key(desk, settings):
    settings()
    assert desk.saved == [{"stt_engine": "auto"}] and AGREED not in desk.win.ai_config.settings


def test_with_google_chosen_as_the_engine_the_box_is_off_and_says_why(app):
    page = _Page({"stt_engine": "google"}, SimpleNamespace(settings={AGREED: True}))
    assert not page.check.isEnabled() and "Google is chosen above" in page.check.toolTip()
    for name in ("auto", "whisper_local", "moonshine", "computer"):
        page.engine.setCurrentIndex(page.engine.findData(name))
        assert page.check.isEnabled() and "chosen above, under" not in page.check.toolTip()
    page.engine.setCurrentIndex(page.engine.findData("google"))
    assert not page.check.isEnabled() and page.check.isChecked() and page.switch.values() == {}


@pytest.mark.parametrize("has", (True, False))
def test_what_is_installed_names_the_computers_own_only_where_it_has_it(monkeypatch, has):
    monkeypatch.setattr(own_speech, "has", lambda: has)
    engines = stt_service.STTService.get_available_engines()
    own = [(name, there) for name, engine, there in engines if engine == STTEngine.COMPUTER]
    assert own == ([("The computer's own dictation", True)] if has else [])
    assert [e.value for _n, e, _t in engines if e != STTEngine.COMPUTER] == ["whisper_local", "moonshine", "google"]


def test_the_box_is_on_the_real_page_under_engine_and_in_its_save(app, monkeypatch):
    """The page built on a stand-in, never a whole SettingsDialog."""
    import inspect
    from src.ui.settings_dialog import SettingsDialog

    class Host:
        settings = {"stt_engine": "google"}
        ai_config = SimpleNamespace(settings={AGREED: True})

        def __getattr__(self, name):
            if name.startswith("_"):
                return lambda *a, **k: None
            raise AttributeError(name)
    monkeypatch.setattr(own_speech, "has", lambda: False)
    host = Host()
    page = SettingsDialog._create_tts_tab(host)
    box, form = host.google_switch.check, host.stt_engine_combo.parentWidget().layout()
    forms = [form.itemAt(i).layout() for i in range(form.count()) if form.itemAt(i).layout() is not None]
    (rows,) = [f for f in forms if f.indexOf(host.stt_engine_combo) >= 0]
    assert rows.getWidgetPosition(box)[0] == rows.getWidgetPosition(host.stt_engine_combo)[0] + 1
    assert box.isChecked() and not box.isEnabled()                # the engine stored is read first
    assert "**self.google_switch.values()" in inspect.getsource(SettingsDialog.get_settings)
    page.deleteLater()
