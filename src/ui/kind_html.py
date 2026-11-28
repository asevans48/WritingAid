"""The kind's words in a long text that quotes the writer (piece F.15).

A long HTML text (the Critique's finding list, its scene outline) mixes the
app's words with the writer's own: a flagged word, the sentence around it,
a planned event. ``project_kind.say`` already leaves alone names, quotation
marks and tags; the writer's other pieces are marked where they are put in
(``mine``) and ``words`` swaps every other word for the kind's, then takes
the marks away.

For a Novel with no renamed words ``words`` gives back the text as it was
built, without the marks (rule 11). The marks are two characters a writer
never types; one typed anyway is kept as its HTML entity, which shows the
same.
"""

from __future__ import annotations

import re
from typing import Any, List

OPEN, CLOSE = "⟦", "⟧"            # ⟦ ⟧
_MARKED = re.compile(OPEN + "(.*?)" + CLOSE, re.S)
_TOKEN = re.compile(OPEN + r"(\d+)" + CLOSE)


def mine(escaped: str) -> str:
    """Mark a piece of the writer's text (already HTML-escaped)."""
    text = str(escaped or "").replace(OPEN, "&#10214;").replace(CLOSE, "&#10215;")
    return f"{OPEN}{text}{CLOSE}" if text else ""


def plain(html: str) -> str:
    """The text without the marks (what a Novel shows)."""
    return _MARKED.sub(lambda m: m.group(1), html or "")


def words(html: str, project: Any = None) -> str:
    """``html`` with the kind's words, the writer's marked pieces kept as
    they are, and the marks taken away."""
    if not html or OPEN not in html and CLOSE not in html:
        return _say(project, html)
    kept: List[str] = []

    def keep(m: re.Match) -> str:
        kept.append(m.group(1))
        return f"{OPEN}{len(kept) - 1}{CLOSE}"
    work = _say(project, _MARKED.sub(keep, html))
    return _TOKEN.sub(lambda m: kept[int(m.group(1))], work)


_PIECE = 6000                               # ``say`` leaves a text over 12,000 characters alone


def _say(project: Any, text: str) -> str:
    try:
        from src.models import project_kind as pk
        if pk.unchanged(project if project is not None else pk.current()):
            return text
        if len(text) <= _PIECE:
            return pk.say(project, text)
        out, start = [], 0                  # a long page: piece by piece, cut after a tag
        while start < len(text):
            end = text.find(">", start + _PIECE)
            end = len(text) if end < 0 else end + 1
            out.append(pk.say(project, text[start:end]))
            start = end
        return "".join(out)
    except Exception:
        return text
