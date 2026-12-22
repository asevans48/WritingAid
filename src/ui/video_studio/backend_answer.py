"""When Studio says whether the chosen renderer is installed (SP.2).

With a real renderer chosen in Settings, finding out loads ``torch`` and
``diffusers``. Studio is built with the window, so every start paid for a
line nobody could see yet. While Studio is not showing the question waits,
and is asked when it is first shown: the same words, in the same place.
"""

from __future__ import annotations

from typing import Any

from src.video_studio.backends import installed


def put_off(studio: Any) -> bool:
    """True when ``studio``'s lines about its renderer are left until it is
    shown (``shown`` then writes them)."""
    studio._backend_answer_due = (not studio.isVisible()
                                  and installed.would_load(studio._current_backend))
    return studio._backend_answer_due


def shown(studio: Any) -> None:
    """Studio is on the screen: write the lines, if they were left."""
    if getattr(studio, "_backend_answer_due", False):
        try:
            studio._refresh_backend_info()
        except Exception as e:              # never out of a Qt event
            print(f"[studio] the renderer's state was not read: {e}")
