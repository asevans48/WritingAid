"""The point-of-view scan (no model): thought and feeling verbs on a
character who is not the point of view.

Moved here from ``companion._pov_notes`` (piece C.5, rule 14) so the
Companion's "Head-hop?" note and Write ▸ Tests ▸ 🎬 Scene ▾ ▸ Whose head?
call the same rule. The Companion's notes are unchanged: it still reads one
finished paragraph at a time and words its note as before.

* ``thoughts`` finds, in a paragraph's narration (quoted speech left out),
  a character's name followed within two words by a verb of thought or
  feeling ("Jonah wondered", "Mara had always feared"); one per character.
* ``hops`` is the Companion's rule: those findings for everyone but the
  planned point of view, and nothing in a paragraph told in the first
  person ("I", "me", "my" in the narration: not this check).
* ``first_person`` says whether a paragraph's narration is in the first
  person, as ``hops`` decides it.

No Qt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, List, Sequence

QUOTE_RX = re.compile(r'"[^"\n]*"|“[^”\n]*”')
THOUGHT_VERBS = ("thought|wondered|felt|knew|realized|realised|hoped|feared|wished|decided|"
                 "remembered|suspected|worried|believed|longed|regretted")
_FIRST = re.compile(r"\b(I|me|my)\b")


@dataclass
class Thought:
    """A character's thought or feeling, as the narration gives it."""
    name: str                  # the character's name as on their page
    verb: str                  # "wondered"
    words: str                 # the words matched in the narration ("Jonah wondered")
    start: int = -1            # where they are in the paragraph (-1: not found as written)
    end: int = -1


def narration(text: str) -> str:
    """The paragraph with its quoted speech taken out."""
    return QUOTE_RX.sub(" ", text or "")


def name_rx(name: str) -> str:
    parts = [p for p in (name or "").split() if len(p) > 2]
    return "|".join(re.escape(p) for p in parts) or re.escape(name)


def first_person(para: str) -> bool:
    """The paragraph's narration says "I", "me" or "my"."""
    return bool(_FIRST.search(narration(para)))


def _same_person(name: str, pov: str) -> bool:
    return bool(pov) and (name.lower() in pov.lower() or pov.lower() in name.lower())


def thoughts(characters: Sequence[Any], para: str, skip: str = "") -> List[Thought]:
    """Each character (but ``skip``) whose thought or feeling the narration
    gives: the first time in the paragraph, in the order of the characters."""
    text = narration(para)
    out: List[Thought] = []
    for c in characters or []:
        name = getattr(c, "name", "") or ""
        if not name or _same_person(name, skip):
            continue
        m = re.search(rf"\b({name_rx(name)})\b(?:\s+\w+){{0,2}}?\s+({THOUGHT_VERBS})\b", text)
        if m:
            words = m.group(0)
            at = (para or "").find(words)
            out.append(Thought(name, m.group(2), words, at, at + len(words) if at >= 0 else -1))
    return out


def hops(characters: Sequence[Any], pov: str, para: str) -> List[Thought]:
    """Likely head-hops in one paragraph: a character other than the planned
    point of view ``pov`` thinks or feels in the narration. Nothing without
    a planned point of view, and nothing in the first person."""
    pov = (pov or "").strip()
    if not pov or first_person(para):
        return []
    return thoughts(characters, para, skip=pov)


def mentions(name: str, para: str) -> bool:
    """The narration (not the speech) names the character."""
    return bool(name) and bool(re.search(rf"\b({name_rx(name)})\b", narration(para)))
