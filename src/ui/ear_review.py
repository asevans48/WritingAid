"""Listening first (piece F.5): for a Video series or a Podcast, the
Companion's next-fix card offers Read Aloud and Listen and mark before it
offers to find the next fixes, since a script is reviewed by ear.

Two links on the card's first line, no button (rule 13): **🔊 Read it
aloud** (the Write toolbar's Read Aloud, from the start of the chapter, or
the highlight) and **👂 Listen and mark** (6.1; marked sentences become
notes as today, 6.2). A Novel, an Editorial series and Journalism see the
card as before.
"""

from __future__ import annotations

from typing import Any

LEAD = ("Listen first: <a href='ear-read'>🔊 Read it aloud</a> · "
        "<a href='ear-listen'>👂 Listen and mark</a>. Then: ")


def offered(project: Any) -> bool:
    """Listening is the main review: the spoken kinds (those with cues and
    speakers, F.4)."""
    from src.data import script_marks
    return script_marks.applies(project)


def offer(queue: Any) -> None:
    """Put the two links first on the card while it waits (a chapter just
    opened)."""
    project = getattr(queue.cc, "project", None)
    if not offered(project):
        return
    status = queue.card.status
    if "ear-read" not in status.text():
        status.setText(LEAD + status.text())


def on_link(queue: Any, href: str) -> None:
    ce = getattr(queue.cc, "ce", None)
    if ce is None:
        return
    if href == "ear-read":
        speak = getattr(ce, "_tts_speak_chapter", None)
        if callable(speak):
            speak()
    elif href == "ear-listen":
        from src.ui import listen_mark
        listen_mark.start(ce)
