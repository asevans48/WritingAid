"""Voice input with no speech engine (LF.31): the computer's own dictation, and
the question before Google.

``voice_heard.toggle`` (🎤, Ctrl+Shift+V) calls these. With the computer's own
the app opens no microphone, starts no thread and sends nothing to a model: it
puts the keyboard where words can go and asks the computer
(``src/services/own_speech.py``), which types what it hears at the cursor.

The yes to Google (LF.33) is given in the question or by the tick box in
Settings ▸ Voice & Audio. Both read it with :func:`agreed` and write what
:func:`answer` returns, so they cannot disagree.
"""

from __future__ import annotations

from typing import Any, Dict

from PyQt6 import sip
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QCheckBox, QMessageBox

from src.config.ai_config import get_ai_config
from src.services import own_speech
from src.services.stt_service import STTEngine
from src.ui import seen

AGREED = "stt_google_agreed"         # in the app's settings, written only by the question's yes or a change of the box

LINE = "The computer's own dictation (macOS, not the app's)"
NOTE = ("Auto-detect tries Whisper, then Moonshine, then the computer's own dictation if it has one, "
        "and asks you before it uses Google, unless the box under \"Engine:\" is ticked; whether the computer's "
        "dictation stays on the machine is the computer's to decide (macOS: System Settings ▸ Keyboard ▸ Dictation).")
STARTED = ("the computer's dictation was asked to start. What you say goes where the cursor is. "
           "Esc ends it.")
MAY = ("Auto-detect may use Google when nothing else here can listen.\n"      # a tick box does not wrap
       "What you say is then sent to Google's online service.")
MAY_TIP = ("Ticked: Auto-detect uses Google without asking you. Not ticked: it asks first, and a yes ticks this box. "
           "With the computer's own dictation chosen above, the app always asks.")
MAY_OFF = "Google is chosen above, under \"Engine:\", so it is used without asking. This box is for the other choices."


# ── Settings ▸ Voice & Audio ───────────────────────────────────────────

def add_line(box: Any) -> None:
    """One more line in "Engine:", on a computer that has it."""
    if own_speech.has():
        box.addItem(LINE, STTEngine.COMPUTER.value)


class GoogleSwitch:
    """The tick box under "Engine:": the yes given to Google, shown and taken back
    (LF.33). ``who`` is the Settings window; its Save stores ``values()``."""

    def __init__(self, form: Any, engine: Any, who: Any):
        self.engine, self._was = engine, agreed(who)
        self.check = QCheckBox(MAY)
        self.check.setStyleSheet(seen.form_tick())
        self.check.setChecked(self._was)
        form.addRow("", self.check)
        engine.currentIndexChanged.connect(self._follow)
        self._follow()

    def _follow(self, _index: int = 0) -> None:
        """With Google chosen as the engine the box means nothing."""
        google = self.engine.currentData() == STTEngine.GOOGLE.value
        self.check.setEnabled(not google)
        self.check.setToolTip(MAY_OFF if google else MAY_TIP)

    def values(self) -> Dict[str, bool]:
        """Nothing when it was not changed: the settings are not given a key for it."""
        ticked = self.check.isChecked()
        return {} if ticked == self._was else answer(ticked)


# ── The computer's own ────────────────────────────────────────────────

def _takes_words(widget: Any) -> bool:
    if widget is None or sip.isdeleted(widget) or not (widget.isVisible() and widget.isEnabled()):
        return False
    if widget.inherits("QComboBox"):
        return bool(widget.property("editable"))
    return (any(widget.inherits(k) for k in ("QTextEdit", "QPlainTextEdit", "QLineEdit"))
            and not widget.property("readOnly"))


def place_keyboard(mw: Any) -> None:
    """Where the writer left it, if words can go there. Else the open chapter,
    when it is in sight, with its cursor and selection as they were. Else Chat's box."""
    if _takes_words(QApplication.focusWidget()):
        return
    ce = getattr(getattr(mw, "manuscript_editor", None), "current_chapter_editor", None)
    box = getattr(ce, "editor", None)
    if not _takes_words(box):
        from src.ui import chat_side; chat_side.show_chat(mw)
        box = mw.chat_widget.input_field
    box.window().activateWindow()
    box.setFocus(Qt.FocusReason.OtherFocusReason)


def listen(mw: Any) -> bool:
    """False: the computer did not take the request."""
    place_keyboard(mw)
    return own_speech.start()


# ── Before Google ──────────────────────────────────────────────────────

def agreed(who: Any) -> bool:
    """The writer said yes, and has not taken it back. ``who``: the window, or
    Settings. The app's own copy of its settings says; ``who.settings`` only
    where that has no answer (Settings' Save makes the window's afresh, and
    leaves this key out when it was not changed)."""
    config = getattr(who, "ai_config", None) or get_ai_config()
    return bool(config.settings.get(AGREED, who.settings.get(AGREED)))


def answer(yes: bool) -> Dict[str, bool]:
    """The yes, or its taking back, as it is stored."""
    return {AGREED: bool(yes)}


def may_use_google(mw: Any, why: str, remember: bool = True) -> bool:
    """Ask, unless the writer said yes before. ``remember`` False: ask every time."""
    if remember and agreed(mw):
        return True
    box = QMessageBox(mw)
    box.setIcon(QMessageBox.Icon.Question)
    box.setWindowTitle("Voice Input")
    box.setText(f"{why}\n\nGoogle's online service can write down what you say instead. "
                "What you say is sent to Google.")
    box.setInformativeText("If you use it, you are not asked again. You can take that back, or choose another "
                           "engine, in Settings ▸ Voice & Audio." if remember
                           else "Other engines are in Settings ▸ Voice & Audio.")
    use = box.addButton("Use Google", QMessageBox.ButtonRole.AcceptRole)
    cancel = box.addButton(QMessageBox.StandardButton.Cancel)
    box.setDefaultButton(cancel)
    box.setEscapeButton(cancel)
    box.exec()
    if QApplication.instance() is None or sip.isdeleted(mw) or sip.isdeleted(box):
        return False
    yes = box.clickedButton() is not None and sip.unwrapinstance(box.clickedButton()) == sip.unwrapinstance(use)
    box.deleteLater()
    if yes and remember:
        mw.settings.update(answer(True))
        if getattr(mw, "ai_config", None) is not None:
            mw.ai_config.save_settings(answer(True))
    return yes
