"""Typed answers to the drafting chat's links (piece A.38, 4 Dec).

The writer found the drafting chat telling them to follow a link instead
of reading what they typed. A session shows its choices as links; before
A.38 a typed message matched them only at some stages, and anything else
got a bracketed line pointing at the links while the general chat
answered as well.

* :class:`Recording` stands between the flow and its host: it remembers
  the last set of links and makes each set followable once, whether
  clicked or typed.
* :func:`match` — the link a typed message means: its label, its first
  word, its number ("2"), yes or no for a pair, and "go on" (or any
  go-ahead) for the first, main link.
* :func:`restate` — the choices said again, in words, for a message that
  matches none.
"""

from __future__ import annotations

import re
from typing import Any, Callable, List, Optional, Tuple

Option = Tuple[str, Callable[[], str]]

_YES = re.compile(r"(?i)^\s*(?:y|yes|yeah|yep|sure|ok(?:ay)?|please|do\s+it|go\s+ahead)\s*[.!]?\s*$")
_NO = re.compile(r"(?i)^\s*(?:n|no|nope|not\s+now|no\s+thanks?|leave\s+it|skip(?:\s+it)?)\s*[.!]?\s*$")
_GO_ON = re.compile(r"(?i)^\s*(?:go\s+on|carry\s+on|continue|next|go)\s*[.!]?\s*$")


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9' ]+", " ", (text or "").lower().replace("’", "'")).strip()


class Recording:
    """The flow's host, with its links remembered and followed once."""

    def __init__(self, host: Any):
        object.__setattr__(self, "_host", host)
        object.__setattr__(self, "last", [])          # the open set's options
        object.__setattr__(self, "last_lead", "")

    def __getattr__(self, name: str) -> Any:
        return getattr(self._host, name)

    def __setattr__(self, name: str, value: Any) -> None:
        if name in ("last", "last_lead"):
            object.__setattr__(self, name, value)
        else:
            setattr(self._host, name, value)

    def links(self, lead: str, options: List[Option]) -> None:
        done = {"yes": False}
        group: List[Option] = []

        def once(fn: Callable[[], str]) -> Callable[[], str]:
            def run() -> str:
                if done["yes"]:
                    return ""
                done["yes"] = True
                if self.last is group:
                    object.__setattr__(self, "last", [])
                return fn()
            return run
        group.extend((w, once(fn)) for w, fn in options)
        object.__setattr__(self, "last", group)
        object.__setattr__(self, "last_lead", lead or self.last_lead)
        self._host.links(lead, group)


def match(text: str, options: List[Option]) -> Optional[Option]:
    """The option ``text`` names, or None."""
    if not options:
        return None
    t = _norm(text)
    if not t:
        return None
    labels = [(_norm(w), (w, fn)) for w, fn in options]
    for lab, opt in labels:
        if t == lab or t == lab.rstrip(". "):
            return opt
    if t.isdigit() and 1 <= int(t) <= len(options):
        return options[int(t) - 1]
    if _GO_ON.match(text):
        return options[0]
    if len(options) == 2 and _YES.match(text):
        return options[0]
    if len(options) == 2 and _NO.match(text):
        return options[1]
    starts = [opt for lab, opt in labels if lab.startswith(t) and len(t) >= 3]
    if len(starts) == 1:
        return starts[0]
    firsts = [opt for lab, opt in labels if lab.split()[:1] == t.split()[:1] and len(t.split()) <= 3]
    if len(firsts) == 1 and len(t) >= 3:
        return firsts[0]
    return None


def restate(label: str, options: List[Option]) -> str:
    """The choices said again in words."""
    if not options:
        return (f"We are working on {label}. Say “go on” to carry on, or “stop” to end the "
                "session.")
    words = [f"**{w}**" for w, _fn in options]
    said = words[0] if len(words) == 1 else ", ".join(words[:-1]) + " or " + words[-1]
    return (f"For {label} I am waiting on this: {said}. You can type any of them, or "
            "“stop”.")
