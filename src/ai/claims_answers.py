""""Not a claim" and "Common knowledge" (piece F.8).

The writer's two answers to an unsourced-claim flag, remembered like "Not a
problem" (3.3, 4.1): in the project's readiness file, under ``"dismissed"``,
keyed by the flag's pattern (``claim:<the words>``, the key every style
flag has), so the words are not flagged again anywhere in the project,
after a restart, and the Critique's claims report lists them as answered.

The entry is a "not a problem" one (``"as": "not a problem"``), so
everything that already reads dismissals treats it as one: the editor
leaves it out, the editor's brief does not list it as intended, and
"take that back" works. The answer itself is one more key, ``"answer"``
("not a claim" or "common knowledge"), which an older app ignores.

No Qt.
"""

from __future__ import annotations

import time
from typing import Any, Dict

NOT_A_CLAIM = "not a claim"
COMMON_KNOWLEDGE = "common knowledge"
ANSWERS = (NOT_A_CLAIM, COMMON_KNOWLEDGE)
LABEL = "Unsourced claims"


def key_for(text: str) -> str:
    """The pattern key (the same as ``intentional.flag_key`` makes for the flag)."""
    return f"claim:{(text or '').strip().lower()[:80]}"


def answer(project: Any, text: str, which: str, chapter: str = "",
           reason: str = "") -> bool:
    """Remember ``which`` for the claim ``text`` in this project."""
    if project is None or which not in ANSWERS or not (text or "").strip():
        return False
    from src.ai import intentional
    return intentional.store(project, key_for(text), {
        "text": text[:200], "reason": (reason or "")[:300], "label": LABEL,
        "chapter": chapter, "at": time.strftime("%Y-%m-%d"),
        "as": intentional.NOT_A_PROBLEM, "answer": which})


def take_back(project: Any, text: str) -> bool:
    from src.ai import intentional
    return intentional.unmark(project, key_for(text))[0]


def answers(project: Any) -> Dict[str, str]:
    """{pattern key: answer} for the project's answered claims (a "Not a
    problem" given to a claim elsewhere, on the next-fix card, reads as
    "not a claim")."""
    if project is None:
        return {}
    try:
        from src.data import readiness_state as rs
        d = rs.load(project).get("dismissed")
    except Exception:
        return {}
    if not isinstance(d, dict):
        return {}
    out: Dict[str, str] = {}
    for k, v in d.items():
        if isinstance(k, str) and k.startswith("claim:") and isinstance(v, dict):
            a = v.get("answer")
            out[k] = a if a in ANSWERS else NOT_A_CLAIM
    return out
