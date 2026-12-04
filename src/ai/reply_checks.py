"""Two house rules checked in code after the reply (piece A.7, 3 Dec).

The rules are asked of every model (``house_rules``); these two are also
checked, and said under the reply as a note (decision 3: a check of a
model's work is a note, not a flag):

* **The do-not-write list** (Prose Profile ▸ Do not write): a word or
  short phrase on it that the reply uses, and how often
  (``prose_extras.broken``, as the Prose Profile's own notes count it).
* **Chapters not read:** in a reading run (the model used the reading
  tools, A.2), a chapter the reply cites ("Ch 7", "chapter 7") whose text
  it never fetched.

No Qt here.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Set

CITED = re.compile(r"\b(?:ch(?:apter)?\.?)\s*(\d{1,3})\b", re.IGNORECASE)


def _fetched(log: Optional[List[Dict[str, Any]]]) -> Optional[Set[int]]:
    """Chapter numbers whose text a reading run fetched; None when the run
    did not read."""
    read: Set[int] = set()
    reading = False
    for r in log or []:
        for c in r.get("calls") or []:
            tool = c.get("tool")
            if tool in ("manuscript_map", "read_chapter", "find_in_manuscript"):
                reading = True
            if tool == "read_chapter":
                m = re.search(r"\d+", str((c.get("params") or {}).get("ref", "")))
                if m:
                    read.add(int(m.group(0)))
    return read if reading else None


def notes(project: Any, reply: str, log: Optional[List[Dict[str, Any]]] = None) -> List[str]:
    out: List[str] = []
    try:
        from src.data import prose_extras
        hits = prose_extras.broken(getattr(project, "prose_profile", None), reply or "")
    except Exception:
        hits = []
    if hits:
        words = ", ".join(f"“{w}” ({n})" for w, n in hits[:8])
        out.append(f"Note: the reply uses {words}, on your do-not-write list.")
    read = _fetched(log)
    if read is not None:
        cited = sorted({int(n) for n in CITED.findall(reply or "")})
        unread = [n for n in cited if n not in read]
        if unread:
            chs = ", ".join(f"Ch {n}" for n in unread[:8])
            out.append(f"Note: the reply cites {chs}, which it did not read in full this time.")
    return out


def under(reply: str, project: Any, log: Optional[List[Dict[str, Any]]] = None) -> str:
    """``reply`` with the notes under it."""
    got = notes(project, reply, log)
    return f"{(reply or '').rstrip()}\n\n" + "\n".join(got) if got else reply
