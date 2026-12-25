"""The computer's own speech to text (LF.31): macOS Dictation.

The app hears nothing here. It asks macOS to start its Dictation, as the
system's own Edit ▸ Start Dictation does; macOS listens, and writes the words
where the cursor is. No Qt in this file.

Each function answers False, and never raises, when the computer has no such
thing or anything goes wrong. ``startDictation:`` is not in Apple's written
interface, so it is asked for before every use.

**Never use the ``Speech`` framework (``SFSpeechRecognizer``) here.** macOS ends
a program that asks for its permission without the wording for it in its
bundle, and Python's has none: the app would close with the writer's words in it.

Another computer's own goes in as one more function beside :func:`_mac`.
"""

from __future__ import annotations

import sys
import threading
from typing import Any

START, STOP = "startDictation:", "stopDictation:"


def _appkit() -> Any:
    """macOS's own module. A test hands in a stand-in here."""
    import AppKit
    return AppKit


def _mac(call: str) -> Any:
    """The running application, when it answers ``call``. Else None."""
    if sys.platform != "darwin":
        return None
    app = _appkit().NSApp()                  # None when none is running: never make one
    return app if app is not None and app.respondsToSelector_(call) else None


def _ask(call: str) -> bool:
    """On the window's thread only: AppKit is not to be called from another."""
    try:
        if threading.current_thread() is not threading.main_thread():
            return False
        app = _mac(call)
        return app is not None and bool(app.sendAction_to_from_(call, None, None))
    except Exception as e:                   # noqa: BLE001 - the app goes on without it
        print(f"[own speech] {call} {type(e).__name__}: {e}")
        return False


def has() -> bool:
    """The computer has dictation that the app can start."""
    try:
        return _mac(START) is not None
    except Exception:                        # noqa: BLE001 - no AppKit, or not as expected
        return False


def start() -> bool:
    """Ask for it. True: macOS took the request, which is all that can be known."""
    return _ask(START)


def stop() -> bool:
    return _ask(STOP)
