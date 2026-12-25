"""What the reading voice says, brought to the window (LF.19).

The voice (``src/services/tts_service.py``) works in a thread of its own and
tells the editor when it starts, gets on, fails and ends. The editor used to
pass that on with a timer; a timer started in a thread with no loop of its
own never rings, so a voice that failed was never heard of.

* ``tell(editor, signal, *words)``: from any thread, the editor's signal is
  given on the window's thread, in the order things were said. An editor that
  has gone gets nothing.
* ``speak(editor, text)`` and ``made(editor)``: the voice speaks to the editor
  that reads. It spoke to the editor made last, which is mostly the one built
  ahead for the next chapter (SP.17), that nobody sees.
* ``show_failed(page, words)`` and ``show_progress(page, words)``: what the
  writer sees.
"""

from __future__ import annotations

from typing import Any

from PyQt6 import sip
from PyQt6.QtWidgets import QApplication, QMessageBox

from src.ui import main_turn

TITLE = "Read aloud"
#: The voices by the names Settings has for them.
VOICES = {"system": "System TTS", "edge": "Edge TTS", "vibevoice": "VibeVoice",
          "chatterbox": "Chatterbox Turbo", "kokoro": "Kokoro"}
FAILED = "Read aloud has stopped, because the voice failed ({voice})."
SAID = "What went wrong: {words}"
NO_REASON = "it gave no reason."
ONLINE = "This voice needs the internet: check that you are connected."
WHAT_TO_DO = ("To hear it, choose another voice in Settings ▸ Voice & Audio, then click "
              "Read aloud again.")
MOST = 400                                  # letters of the voice's own words shown
PAUSE = "⏸ Pause"


# ── From the voice's thread to the window's ────────────────────────────

def tell(editor: Any, signal: str, *words: str) -> None:
    def give() -> None:
        if not sip.isdeleted(editor):
            getattr(editor, signal).emit(*words)
    main_turn.in_turn(give)


# ── To whom the voice speaks ───────────────────────────────────────────

def _listen(editor: Any) -> None:
    editor._tts_service.set_callbacks(on_start=editor._on_tts_start, on_end=editor._on_tts_end,
                                      on_error=editor._on_tts_error,
                                      on_progress=editor._on_tts_progress)


def made(editor: Any) -> None:
    """A new editor (or a window of its) may be spoken to, unless a reading is
    going on: that is another's, or Listen and mark's, which hears of a
    failure only."""
    s = editor._tts_service
    marking = s._on_error is not None and s._on_start is None
    if not s.is_speaking and not marking:
        _listen(editor)


def speak(editor: Any, text: str) -> None:
    _listen(editor)
    editor._tts_service.speak(text)


# ── What the writer sees ───────────────────────────────────────────────

def failed_words(words: str, voice: str = "") -> str:
    said = str(words or "").strip()
    if len(said) > MOST:                    # a program's whole report: its end says why
        said = "…" + said[-MOST:].split("\n", 1)[-1].strip()
    parts = [FAILED.format(voice=VOICES.get(voice, voice)) if voice else
             FAILED.replace(" ({voice})", ""),
             SAID.format(words=said or NO_REASON)]
    if voice == "edge":
        parts.append(ONLINE)
    return "\n\n".join(parts + [WHAT_TO_DO])


def show_failed(page: Any, words: str) -> None:
    print(f"[Read aloud] the voice failed: {words}")
    if QApplication.instance() is None or sip.isdeleted(page):
        return
    engine = getattr(getattr(page.editor, "_tts_service", None), "_current_engine", None)
    QMessageBox.warning(page, TITLE, failed_words(words, getattr(engine, "value", "")))


def show_progress(page: Any, words: str) -> None:
    """On the button, in a word or two: the line above the page has no room for
    the voice's own sentence. Once it plays the button says Pause, and stays so
    while the next paragraph is made ready."""
    if words.startswith("Playing"):
        page._voice_played = True
    if getattr(page, "_voice_played", False):
        page.tts_speak_btn.setText(PAUSE)
    elif words.startswith("Downloading"):
        page.tts_speak_btn.setText("⏸ Downloading…")
    else:
        page.tts_speak_btn.setText("⏸ Getting ready…")
