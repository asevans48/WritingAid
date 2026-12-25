"""``tests/conftest.py`` closes the windows a test let go of: left open, they
made the full suite three times slower (19 Dec)."""

import pytest
from PyQt6 import sip
from PyQt6.QtWidgets import QApplication, QComboBox, QVBoxLayout, QWidget

from tests.conftest import _close_windows


@pytest.fixture(scope="module")
def app():
    return QApplication.instance()


def test_a_window_let_go_is_deleted_and_another_is_not(app):
    gone, stays = QWidget(), QWidget()
    inside = QWidget(gone)
    gone.deleteLater()
    app.processEvents()
    assert not sip.isdeleted(gone)               # why it has to be done by hand
    _close_windows(every=False)
    assert sip.isdeleted(gone) and sip.isdeleted(inside)
    assert not sip.isdeleted(stays)
    _close_windows(every=True)                   # at the end of the file
    assert sip.isdeleted(stays)


def test_a_lists_popup_goes_with_its_window(app):
    """Qt's own windows give no word that they have gone: asking one whose
    window was just deleted stopped the run."""
    windows = []
    for _ in range(20):
        w = QWidget()
        box = QComboBox()
        box.addItems(["one", "two"])
        QVBoxLayout(w).addWidget(box)
        w.show()
        box.showPopup()
        box.hidePopup()
        w.deleteLater()
        windows.append(w)
    app.processEvents()
    _close_windows(every=False)
    assert all(sip.isdeleted(w) for w in windows)


def test_an_error_in_a_timer_is_told_and_the_run_goes_on(app, raised_in_qt):
    import time
    from PyQt6.QtCore import QTimer
    QTimer.singleShot(0, lambda: 1 / 0)
    end = time.monotonic() + 5
    while not raised_in_qt and time.monotonic() < end:
        app.processEvents()
    assert len(raised_in_qt) == 1 and "ZeroDivisionError" in raised_in_qt[0]


def test_no_test_loads_conftest_a_second_time():
    """``import conftest`` is another copy beside pytest's ``tests.conftest``:
    its hook took the place of the one above, and every later error inside Qt
    in that process went untold (20 Dec). ``from tests import conftest``. (A
    script run in a process of its own may.)"""
    import ast
    from pathlib import Path
    twice = []
    for p in sorted(Path(__file__).parent.glob("*.py")):
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            names = ([a.name for a in n.names] if isinstance(n, ast.Import)
                     else [n.module] if isinstance(n, ast.ImportFrom) and not n.level else [])
            if "conftest" in names:
                twice.append(f"{p.name}:{n.lineno}")
    assert twice == []


def test_a_label_qt_made_and_deleted_is_not_taken_for_what_came_after_it(app):
    """Where Qt deletes a label of its own, the next widget it makes may stand
    at the same address, and is then handed back as that old label. Asked for
    its words it reads another thing's memory: opening a project ended a whole
    worker so (20 Dec, ``people_ui.apply_list``)."""
    from types import SimpleNamespace
    from PyQt6.QtWidgets import QLabel, QListWidget, QScrollArea
    from src.ui import people_ui
    from src.ui.kind_words import kids

    class Screen(QWidget):
        pass
    screen = Screen()
    heading, lists = QLabel("Characters", screen), [QListWidget(screen) for _ in range(3)]
    screen.details_scroll = QScrollArea(screen)
    screen._project = SimpleNamespace()
    old = [sip.wrapinstance(sip.unwrapinstance(x.viewport()), QLabel) for x in lists]
    found = type(screen)._plain_find_children(screen, QLabel)           # the tests' own takes care
    assert len(found) == 4 and sum(w.inherits("QLabel") for w in found) == 1    # the trap
    assert kids(screen, QLabel) == [heading]
    people_ui.apply_list(screen)
    assert all(w.property(people_ui._ORIGINAL) is None for w in old)
    assert heading.property(people_ui._ORIGINAL) == "Characters"
    sip.delete(screen)


def test_every_look_through_a_windows_parts_is_kinds():
    """E.11 (c), round 244: of any kind, not labels alone."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "src"
    assert [p.name for p in sorted(root.rglob("*.py"))
            if not p.name.startswith("._") and p.name != "kind_words.py"
            and ".findChildren(" in p.read_text(encoding="utf-8")] == []


def test_kids_by_name_and_the_first_of_them(app):
    from PyQt6.QtWidgets import QFrame, QTextBrowser, QVBoxLayout
    from src.ui.kind_words import kid, kids
    from src.ui.ui_kit import FlowLayout

    class Card(QFrame):
        pass
    screen = QWidget()
    lay = QVBoxLayout(screen)
    card, other = Card(screen), QFrame(screen)
    card.setObjectName("card")
    flow = FlowLayout()
    lay.addLayout(flow)
    assert kids(screen, QFrame, "card") == [card] and kids(screen, Card) == [card]
    assert set(kids(screen, QFrame)) == {card, other}
    assert kids(screen, FlowLayout) == [flow]             # one of the app's own kinds
    assert kid(screen, Card) is card and kid(screen, QTextBrowser) is None
    sip.delete(screen)


# ── src/ui/soon.py ────────────────────────────────────────────────────

def test_soon_does_it_unless_what_it_needs_has_gone(app):
    from PyQt6.QtTest import QTest
    from src.ui.soon import soon
    done, here, gone = [], QWidget(), QWidget()
    soon(lambda: done.append("here"), here)
    soon(lambda: done.append("gone"), here, gone)
    soon(lambda: done.append("plain"), "not a widget", None)
    sip.delete(gone)
    QTest.qWait(20)
    assert done == ["here", "plain"]


def test_no_new_timer_touches_a_window_without_looking():
    """``QTimer.singleShot(n, lambda: …)`` on something of a window's is
    ``soon(…)`` instead. These look for themselves."""
    import re
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "src" / "ui"
    found = {p.relative_to(root).as_posix() for p in root.rglob("*.py")
             if p.name != "soon.py" and re.search(r"QTimer\.singleShot\([^,]+, lambda", p.read_text(encoding="utf-8"))}
    assert found == {"answer_scores_ui.py", "beside_window.py", "chat_side.py", "fix_all.py",
                     "manuscript_editor.py", "passage_changes.py", "release_calendar_ui.py",
                     "review_cards.py", "source_links_ui.py", "timeline_links_ui.py",
                     "video_studio/bring_in_ui.py", "window_start.py"}


def test_no_timer_is_given_a_signals_emit():
    """PyQt keeps no hold on the window whose signal it is: with the window
    gone, the timer reads freed memory and the app ends (LF.15; the writer's
    own app, as it was closed, 23 Dec)."""
    import re
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "src"
    assert [p.name for p in sorted(root.rglob("*.py")) if not p.name.startswith("._")
            and re.search(r"singleShot\([^)]*\.emit\)", p.read_text(encoding="utf-8"))] == []


def test_a_reading_that_starts_or_stops_as_its_editor_goes(app, monkeypatch):
    """The reading's word (closing the window stops it) reaches an editor that
    is there, and is let be for one that has gone. This ended the process."""
    from src.ui.enhanced_text_editor import EnhancedTextEditor
    monkeypatch.setattr(EnhancedTextEditor, "_init_tts", lambda self: None)
    told = []
    for gone in (False, True):
        ed = EnhancedTextEditor()
        ed.tts_started.connect(lambda: told.append("started"))
        ed.tts_stopped.connect(lambda: told.append("stopped"))
        ed._on_tts_start()
        ed._on_tts_end()
        if gone:
            sip.delete(ed)
        for _ in range(5):
            app.processEvents()
        assert told == ["started", "stopped"]
        if not gone:
            sip.delete(ed)


# ── What the voice says from its own thread (LF.19) ───────────────────

@pytest.fixture
def voice(monkeypatch):
    """Read aloud with an online voice that is not there: the real service and
    its real thread, with no sound and nothing asked of the network."""
    import sys
    from types import SimpleNamespace
    from src.services import tts_service
    from src.ui.enhanced_text_editor import EnhancedTextEditor
    svc = tts_service.TTSService()
    svc.set_engine(tts_service.TTSEngine.EDGE)
    asked = []

    class Communicate:
        fault = "no answer from the voice"
        waits = None

        def __init__(self, text, _voice):
            asked.append(text)

        async def save(self, path):
            if self.waits is not None:
                assert self.waits.wait(10)
            if self.fault:
                raise RuntimeError(self.fault)

    svc.fake, svc.asked, svc.played = Communicate, asked, []
    monkeypatch.setitem(sys.modules, "edge_tts", SimpleNamespace(Communicate=Communicate))
    monkeypatch.setattr(svc, "_play_pausable", lambda path, *a: svc.played.append(path))
    monkeypatch.setattr(tts_service, "_tts_service", svc)
    monkeypatch.setattr(EnhancedTextEditor, "_apply_tts_settings", lambda self: None)
    yield svc
    svc.stop()


def _reader(told, name=""):
    from src.ui.enhanced_text_editor import EnhancedTextEditor
    ed = EnhancedTextEditor()
    ed.tts_started.connect(lambda: told.append(name + "started"))
    ed.tts_stopped.connect(lambda: told.append(name + "stopped"))
    ed.tts_error.connect(lambda words: told.append(name + words))
    ed.tts_progress.connect(lambda words: told.append(name + words))
    return ed


def _said(app, svc, thread=None):
    """Its thread has ended, so all it had to say is on its way; then our turns."""
    thread = thread or svc._speech_thread
    thread.join(10)
    assert not thread.is_alive()
    for _ in range(10):
        app.processEvents()


def test_a_voice_that_fails_in_its_own_thread_is_heard_of(app, voice):
    """The reading just stopped: a timer started in the voice's thread never rang."""
    told = []
    ed = _reader(told)
    ed.speak_text("The pier was dark.")
    _said(app, voice)
    assert told == ["started", "no answer from the voice", "stopped"]
    sip.delete(ed)


def test_a_reading_of_many_paragraphs_fails_once(app, voice):
    """Each paragraph would have failed, each with a box; the rest is not tried."""
    told = []
    ed = _reader(told)
    voice.set_paragraph_pause_ms(1)
    ed.speak_text("One.\n\nTwo.\n\nThree.")
    _said(app, voice)
    assert told == ["started", "no answer from the voice", "stopped"] and voice.asked == ["One."]
    sip.delete(ed)


def test_a_paragraph_with_no_words_is_a_silence_not_a_failure(app, voice):
    voice.fake.fault = ""
    voice.set_paragraph_pause_ms(1)
    voice.speak("One.\n\n* * *\n\nTwo.")
    _said(app, voice)
    assert voice.asked == ["One.", "Two."] and len(voice.played) == 2


def test_a_voice_that_ends_is_heard_of_once_and_in_order(app, voice):
    """A second reading begun before the window had its turn: its start comes
    after the first one's end, or the button would say nothing is read."""
    told = []
    ed = _reader(told)
    voice.fake.fault = ""
    for text in ("One.", "Two."):
        ed.speak_text(text)
        voice._speech_thread.join(10)
    _said(app, voice)
    assert told == ["started", "Playing audio...", "stopped"] * 2
    sip.delete(ed)


def test_an_editor_let_go_while_the_voice_runs_hears_nothing(app, voice):
    import threading
    told = []
    voice.fake.waits = threading.Event()
    ed = _reader(told)
    ed.speak_text("The pier was dark.")
    thread = voice._speech_thread
    for _ in range(5):
        app.processEvents()
    sip.delete(ed)
    voice.fake.waits.set()
    _said(app, voice, thread)
    assert told == ["started"]


def test_a_reading_the_writer_stopped_has_not_failed(app, voice):
    import threading
    told = []
    voice.fake.waits = threading.Event()
    ed = _reader(told)
    ed.speak_text("The pier was dark.")
    thread = voice._speech_thread
    ed.stop_speaking()                                   # let go of, still being made
    voice.fake.waits.set()
    _said(app, voice, thread)
    assert told[0] == "started" and set(told[1:]) == {"stopped"}
    sip.delete(ed)


def test_the_voice_speaks_to_the_editor_that_reads(app, voice):
    """Not to the one made last: the next chapter's, built ahead and not seen."""
    import threading
    told = []
    voice.fake.waits = threading.Event()
    reads, before = _reader(told, "reads "), _reader(told, "before ")
    reads.speak_text("The pier was dark.")
    after = _reader(told, "after ")                      # built while it reads
    voice.fake.waits.set()
    _said(app, voice)
    assert told == ["reads started", "reads no answer from the voice", "reads stopped"]
    assert voice._on_end.__self__ is reads
    for ed in (reads, before, after):
        sip.delete(ed)


def test_the_words_for_a_voice_that_failed():
    from src.ui import voice_says as vs
    assert vs.failed_words("No sound.", "kokoro") == (
        "Read aloud has stopped, because the voice failed (Kokoro).\n\n"
        "What went wrong: No sound.\n\n"
        "To hear it, choose another voice in Settings ▸ Voice & Audio, then click Read aloud again.")
    assert "needs the internet" in vs.failed_words("no host", "edge")
    assert "it gave no reason" in vs.failed_words("", "system")
    long = vs.failed_words("line\n" * 500 + "RuntimeError: out of room", "vibevoice")
    assert "out of room" in long and len(long) < 700
