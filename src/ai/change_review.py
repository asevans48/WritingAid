"""The list of changes the chat made, shown in the chat (2 Dec).

The writer: "ensure that, when changes are made, a list review of changes
shows up in the chat."

:func:`review` turns what one reply did into one list under the reply:

    Changes made (3):
    • Created character: Mara Vell
    • Updated faction: the Salt Court
    • World ▸ Encyclopedia: “Lighthouse keepers” added under History
    Not changed:
    • No chapter is open. Nothing was changed.

* the characters and world elements the reply created or updated (before,
  these showed only for five seconds in the status bar);
* every action's own words (the story outline, a plot event, the Planner,
  the Prose Profile, a scene, the Encyclopedia);
* apart from them, what was asked for but not done.

Nothing is listed when the reply changed nothing and asked for nothing.
"""

from __future__ import annotations

import re
from typing import Iterable, List, Sequence, Tuple

UNCHANGED = re.compile(r"nothing was changed|nothing to change|i can't|no chapter is open|"
                       r"not found|could not|couldn't|was not changed|: no, kept|you said no", re.IGNORECASE)


def _kind(kind: str) -> Tuple[str, str]:
    """("Created"/"Updated", the kind in words)."""
    kind = (kind or "element").strip()
    if kind.endswith("_updated"):
        return "Updated", kind[: -len("_updated")].replace("_", " ")
    return "Created", kind.replace("_", " ")


def items(created: Iterable[Tuple[str, str]] = (), notes: Sequence[str] = ()
          ) -> Tuple[List[str], List[str]]:
    """(what changed, what was asked for but not changed)."""
    changed: List[str] = []
    for kind, name in created or ():
        verb, what = _kind(str(kind))
        changed.append(f"{verb} {what}: {name}")
    skipped: List[str] = []
    for note in notes or ():
        note = str(note or "").strip()
        if not note:
            continue
        (skipped if UNCHANGED.search(note) else changed).append(note)
    return changed, skipped


def review(created: Iterable[Tuple[str, str]] = (), notes: Sequence[str] = ()) -> str:
    """The list to put under the reply ("" when there is nothing to list)."""
    changed, skipped = items(created, notes)
    if not changed and not skipped:
        return ""
    lines = [f"Changes made ({len(changed)}):" if changed else "No changes made."]
    lines += [f"• {c}" for c in changed]
    if skipped:
        lines.append("Not changed:")
        lines += [f"• {s}" for s in skipped]
    return "\n".join(lines)


def under(reply: str, created: Iterable[Tuple[str, str]] = (), notes: Sequence[str] = ()) -> str:
    """``reply`` with the list under it."""
    block = review(created, notes)
    return f"{(reply or '').rstrip()}\n\n{block}".strip() if block else (reply or "")
