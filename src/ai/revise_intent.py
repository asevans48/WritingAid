"""A message asking to revise a chapter from its critique (A.34, 4 Dec).

Read: "revise chapter 7 from the critique", "go over the critique with
me", "fix what the critique found in this chapter", "apply the critique",
"go over the critique of chapter 3", "use the critique to revise this".
Not: "critique this chapter" (the existing critique), a question ("how
do I revise from a critique?"), "revise" alone (Write mode keeps its own
flow; the chat's general model answers it otherwise).
"""

from __future__ import annotations

import re
from typing import Any, Dict, Optional

_UNIT = r"(?:chapter|chaper|chpater|section|episode|part|story)"
_NUM = r"(?:\d{1,3}|this|the open|the current|the next|the last)"
_REF = rf"(?:{_UNIT}\s+{_NUM}|{_NUM}\s+{_UNIT}|it|this)"

_ASKS = [
    re.compile(rf"\brevise\s+(?:{_REF}\s+)?(?:from|using|with|by)\s+(?:the|its|my|this)\s+critique\b",
               re.I),
    re.compile(rf"\bgo\s+(?:over|through)\s+(?:the|its|my|this)\s+critique\b(?:\s+(?:of|for)\s+{_REF})?",
               re.I),
    re.compile(r"\b(?:fix|mend|address|act on)\s+what\s+the\s+critique\s+(?:found|said|says)\b", re.I),
    re.compile(r"\bapply\s+(?:the|its|my|this)\s+critique\b", re.I),
    re.compile(r"\buse\s+(?:the|its|my|this)\s+critique\s+to\s+revise\b", re.I),
    re.compile(r"\bdo\s+what\s+the\s+critique\s+(?:said|says|suggests)\b", re.I),
]
_QUESTION = re.compile(r"^\s*(?:how|what|why|when|where|can i|should i|is it|do i|does)\b|"
                       r"\?\s*$", re.I)


def detect(message: str) -> Optional[Dict[str, Any]]:
    """``{"chapter": <number or "this">}`` when the message asks for a
    revision from the critique; None otherwise."""
    t = (message or "").strip()
    if not t or _QUESTION.search(t):
        return None
    for rx in _ASKS:
        m = rx.search(t)
        if not m:
            continue
        num = re.search(rf"\b{_UNIT}\s+(\d{{1,3}})\b|\b(\d{{1,3}})(?:st|nd|rd|th)?\s+{_UNIT}\b", t,
                        re.I)
        if num:
            return {"chapter": int(num.group(1) or num.group(2))}
        return {"chapter": "this"}
    return None


def chapter_for(project: Any, ref: Any, open_chapter: Any = None) -> Any:
    """The chapter a reference names, in the manuscript that is open."""
    if ref in (None, "", "this"):
        return open_chapter
    from src.ai import draft_intent
    return draft_intent.chapter_for(project, ref, open_chapter)
