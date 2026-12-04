"""Whether a short message means "go ahead" (piece A.11, 4 Dec).

Before A.11 Write mode matched about twenty phrases anywhere in a
message, so "don't do it" matched "do it", "not approved" matched
"approved", and "wait, that's not good to go" went ahead. This reads the
same phrases as whole words and says no when the message negates them.

Used by ``_looks_like_proceed_signal`` and ``_is_simple_approval`` in the
main window, and by the drafting chat (A.24). No Qt.
"""

from __future__ import annotations

import re

MAX_CHARS = 60          # longer than this is a message, not a signal

GO = (
    "proceed", "go ahead", "looks good", "ok proceed", "ok go", "go for it",
    "ship it", "write it", "do it", "let's go", "lets go", "sounds good",
    "approved", "looks fine", "you have enough", "you have what you need",
    "yes proceed", "fine, proceed", "no further questions", "no more questions",
    "good to go",
)
APPROVE = (
    "yes", "yep", "yeah", "y", "ok", "okay", "sure", "correct", "right", "agreed",
    "looks good", "sounds good", "looks right", "that's right", "thats right",
    "go ahead", "approved", "fine", "good", "perfect", "great", "start there",
)

_NEG = re.compile(r"\b(don'?t|do not|doesn'?t|does not|didn'?t|not|never|no(?!\s+(?:further|more)\b)|"
                  r"nope|wait|hold on|hang on|stop|isn'?t|aren'?t|won'?t|can'?t|cannot|"
                  r"hold off|not yet|before you)\b", re.I)


def _norm(text: str) -> str:
    s = (text or "").strip().lower()
    s = s.replace("’", "'")
    return re.sub(r"\s+", " ", s)


def _has(s: str, phrase: str) -> bool:
    return re.search(r"(?<![\w'])" + re.escape(phrase) + r"(?![\w'])", s) is not None


def negated(text: str) -> bool:
    return _NEG.search(_norm(text)) is not None


def is_go_ahead(text: str) -> bool:
    """True for "proceed", "looks good, go ahead"; False for "don't do it",
    "not approved", "wait", or a long message."""
    s = _norm(text)
    if not s or len(s) > MAX_CHARS:
        return False
    if not any(_has(s, p) for p in GO):
        return False
    return not negated(s)


def is_approval(text: str) -> bool:
    """A short yes ("yes", "ok, looks good", "sure!"), not negated."""
    s = _norm(text).strip(" .!")
    if not s or len(s) > MAX_CHARS:
        return False
    if negated(s):
        return False
    first = re.split(r"[\s,.!;:]+", s)
    if s in APPROVE or (first and first[0] in APPROVE and len(first) <= 6):
        return True
    return any(_has(s, p) for p in APPROVE if " " in p)
