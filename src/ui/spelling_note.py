"""The Critique's one-time line about a book's British spelling (P.5).

Shown in the scorecard's note line (no new button or dialog) for a book
that existed before P.5, spells the British way and still has British
forms marked as misspellings. Two links answer it, for this book only;
either answer is stored and the line is not shown again (it is shown only
on the day it is first said in any case). See ``src.utils.spelling_auto``.
"""

from __future__ import annotations

import html as _html
from typing import Any, Dict, Optional

PREFIX = "spelling:"


def note_html(note: Optional[Dict[str, Any]]) -> str:
    if not note:
        return ""
    words = ", ".join(_html.escape(w) for w in note.get("words") or [])
    return (f"This book spells the British way ({words} …), and those words are marked "
            f"as misspellings. <a href='{PREFIX}british'>Accept British spellings in this "
            f"book</a> · <a href='{PREFIX}american'>Keep marking them</a>")


def on_link(widget: Any, href: str) -> bool:
    """Handle a link from ``note_html``; True if it was one. ``widget``:
    the scorecard (``project``, ``_live()``, ``refresh()``)."""
    if not href.startswith(PREFIX):
        return False
    from src.utils import spelling_auto
    variety = href[len(PREFIX):]
    if not spelling_auto.choose(getattr(widget, "project", None), variety):
        return True
    try:
        _texts, hl = widget._live()
        if hl is not None:
            hl.rehighlight()                      # the open chapter, at once
    except Exception as e:
        print(f"[spelling] editor not refreshed: {e}")
    widget.refresh(force=True)
    return True
