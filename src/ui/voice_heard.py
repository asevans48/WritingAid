"""What voice input hears, brought to the window (LF.27).

The microphone in Chat (Ctrl+Shift+V) listens in a thread of its own
(``src/services/stt_service.py``). What it heard, an error and the end of
listening were handed over with a timer started in that thread, where a timer
never rings, so nothing you said was ever written. They cross with
``main_turn.in_turn`` now, in the order they happened (as ``voice_says`` does
for Read aloud); a window that has gone, or is closing, gets nothing.

:func:`land` is what the app was always meant to do: words that begin "write"
go in the open chapter where the cursor is; all others are sent in Chat.
Speech is misheard, and comes a while after it was said, so where that would
lose or write over the writer's own words it stops: selected words stay, and
the rest is put in Chat's box and **not sent** (:func:`_keep`). Nothing heard is
thrown away.

With no speech engine the computer's own dictation is used, and Google only after
asking (LF.31, ``computer_dictation``): then the words never pass through here.
"""

from __future__ import annotations

from typing import Any, Callable, Optional, Tuple

from PyQt6 import sip
from PyQt6.QtWidgets import QMessageBox

from src.services import stt_service
from src.ui import computer_dictation, main_turn

TITLE = "Voice Input"
ERROR_MS = 12000                     # a sentence with what to do takes longer to read than "saved"
SETTINGS = "Settings ▸ Voice & Audio"

#: What the service's own words begin with or hold, and what the writer is told.
ERRORS = (
    ("own dictation did not start, so Google",
     "the computer's dictation did not start, so Google's online service listens, as you agreed."),
    ("own dictation did not start",
     "the computer's dictation did not start. It is turned on in System Settings ▸ Keyboard ▸ Dictation."),
    ("No speech detected", "no words were heard. Click 🎤 and speak again."),
    ("Could not understand", "the words could not be made out. Click 🎤 and say it again."),
    ("Speech recognition service error",
     f"the online speech engine did not answer. Check the internet, or choose another in {SETTINGS}."),
    ("not installed", f"the speech engine is not installed. Choose another in {SETTINGS}."),
    ("No Whisper library", f"the speech engine is not installed. Choose another in {SETTINGS}."),
)
FAILED = f"the microphone or the speech engine failed. Check the microphone, or choose another engine in {SETTINGS}."


# ── Listening ──────────────────────────────────────────────────────────

def toggle(mw: Any) -> None:
    """The 🎤 button and Ctrl+Shift+V: listen, or stop listening."""
    stt = stt_service.get_stt_service()
    if stt.is_listening():
        stt.stop()
        return
    engines = stt_service.STTEngine
    chosen = mw.settings.get("stt_engine", "auto")
    engine, why = stt_service.engine_for(chosen), "No speech engine is installed on this computer."
    remember = True
    if engine == engines.COMPUTER:
        stt.set_engine(engine)
        if computer_dictation.listen(mw):
            _say(mw, computer_dictation.STARTED, ERROR_MS)
            return
        remember = chosen != engines.COMPUTER.value      # that choice was not Google, whatever was said before
        to_google = remember and computer_dictation.agreed(mw)
        show_error(mw, "own dictation did not start" + (", so Google" if to_google else ""))
        engine, why = engines.GOOGLE, "The computer's own dictation did not start."
    if not stt.is_available():
        QMessageBox.warning(mw, TITLE, "Speech recognition not available.\n"
                                       "Install with: pip install SpeechRecognition pyaudio")
        return
    if (engine == engines.GOOGLE and chosen != engines.GOOGLE.value      # not the writer's choice: ask
            and not computer_dictation.may_use_google(mw, why, remember)):
        return
    stt.set_engine(engine)
    stt.set_whisper_model_size(mw.settings.get("stt_model_size", "base"))

    mw._voice_meant, mw._voice_closed = _place(mw), False
    stt.on_result = lambda text: _tell(mw, lambda: mw._handle_voice_result(text))
    stt.on_error = lambda msg: _tell(mw, lambda: mw._on_voice_error(msg))
    stt.on_listening = lambda active: _tell(mw, lambda: mw._update_mic_state(active))
    stt.start()


def _tell(mw: Any, work: Callable[[], None]) -> None:
    """From any thread: ``work`` on the window's, in its turn."""
    def give() -> None:
        if not sip.isdeleted(mw) and not getattr(mw, "_voice_closed", False):
            work()
    main_turn.in_turn(give)


def closing(mw: Any) -> None:
    """The window closes: listening ends, its thread with it, and what is on
    its way is let be."""
    mw._voice_closed = True
    try:
        stt_service.get_stt_service().shutdown()
    except Exception as e:                               # noqa: BLE001 - the window closes whatever happens
        print(f"[voice input] not stopped: {e}")


# ── What the writer sees ───────────────────────────────────────────────

def _say(mw: Any, words: str, ms: int = 3000) -> None:
    mw.statusBar().showMessage(f"Voice: {words}", ms)


def error_words(msg: str) -> str:
    return next((said for part, said in ERRORS if part in msg), FAILED)


def show_error(mw: Any, msg: str) -> None:
    print(f"[voice input] {msg}")                        # the service's own words, for whoever mends it
    _say(mw, error_words(str(msg or "")), ERROR_MS)


# ── Where the words go ─────────────────────────────────────────────────

def _editor(mw: Any) -> Any:
    return getattr(getattr(mw, "manuscript_editor", None), "current_chapter_editor", None)


def _place(mw: Any) -> Tuple[Any, Any]:
    """The open chapter, and which version of it."""
    chapter = getattr(_editor(mw), "chapter", None)
    return chapter, getattr(chapter, "active_revision_number", None)


def land(mw: Any, text: str) -> None:
    """What was heard, put where it goes."""
    words = text.strip()
    if words.lower().startswith("write "):
        _write(mw, words[6:].strip())
    else:
        _send(mw, words)


def _write(mw: Any, words: str) -> None:
    from src.models import project_kind
    unit = project_kind.word(getattr(mw, "current_project", None), "chapter")
    ce = _editor(mw)
    if ce is None:
        _keep(mw, words, f"no {unit} is open")
        return
    now, meant = _place(mw), getattr(mw, "_voice_meant", None)
    if meant is not None and (now[0] is not meant[0] or now[1] != meant[1]):
        _keep(mw, words, f"another {unit} or version was opened")
        return
    cursor = ce.editor.textCursor()
    if cursor.hasSelection():                            # after what is selected, not in its place
        cursor.setPosition(cursor.selectionEnd())
    cursor.insertText(words)
    ce.editor.setTextCursor(cursor)
    _say(mw, "text inserted")


def _send(mw: Any, words: str) -> None:
    chat = mw.chat_widget
    why = _why_not_sent(mw, chat, words)
    if why:
        _keep(mw, words, why)
        return
    from src.ui import chat_side; chat_side.show_chat(mw)   # D.18
    chat.input_field.setText(words)
    chat._send_message()


def _why_not_sent(mw: Any, chat: Any, words: str) -> Optional[str]:
    """Why sending would lose or write over the writer's words. None: it is sent."""
    from src.ui import interview_chat
    if chat.input_field.text().strip():
        return "something is typed in Chat already"
    if interview_chat.is_on(chat):
        return None if interview_chat.can_ask(chat) else "the interview in Chat cannot take a question now"
    if chat.get_current_mode() == "writer":              # the reply goes in the chapter by itself
        replaces = chat.get_insert_mode() in ("replace_selection", "replace_chapter")
        return "the reply in Chat would replace text" if replaces else None
    from src.ai import chat_actions
    from src.ui import story_so_far_ui
    intent = chat_actions.detect_intent(words) or {}
    if intent.get("kind") == "story_outline" or story_so_far_ui.changes_a_summary(words):
        return "Chat would replace what is written"      # at once, with no Undo
    return None


def _keep(mw: Any, words: str, why: str) -> None:
    """In Chat's box after what is typed there, not sent: the writer looks first."""
    from src.ui import chat_side; chat_side.show_chat(mw)
    box = mw.chat_widget.input_field
    cursor = box.textCursor()
    cursor.movePosition(cursor.MoveOperation.End)
    cursor.insertText(("\n" if box.text().strip() else "") + words)
    box.setTextCursor(cursor)
    _say(mw, f"{why}, so your words are in Chat's box, not sent.", ERROR_MS)
