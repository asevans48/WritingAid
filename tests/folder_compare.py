"""A project's folder before and after an action (J.14; shared with B.11).

``snapshot(folder)`` gives every file under the folder with a hash of its
bytes; ``diff(before, after)`` names what was added, removed and changed.
A file whose only change is a save's own time stamp can be left out of
"changed" with ``unstamped=True`` (the project file's ``updated_at`` and
its summary's ``last_updated``, which every save writes).
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Dict, List, NamedTuple

_STAMPS = (re.compile(rb'"updated_at": "[^"]*"'), re.compile(rb'"last_updated": "[^"]*"'))


def _bytes(p: Path, unstamped: bool) -> bytes:
    data = p.read_bytes()
    if unstamped:
        for rx in _STAMPS:
            data = rx.sub(b'""', data)
    return data


def snapshot(folder, unstamped: bool = False) -> Dict[str, str]:
    """{relative path: sha1 of its bytes} for every file under ``folder``."""
    folder = Path(folder)
    return {str(p.relative_to(folder)): hashlib.sha1(_bytes(p, unstamped)).hexdigest()
            for p in sorted(folder.rglob("*")) if p.is_file()}


class Diff(NamedTuple):
    added: List[str]
    removed: List[str]
    changed: List[str]

    def touched(self) -> List[str]:
        return sorted(self.added + self.removed + self.changed)


def diff(before: Dict[str, str], after: Dict[str, str]) -> Diff:
    return Diff(sorted(set(after) - set(before)),
                sorted(set(before) - set(after)),
                sorted(k for k in set(before) & set(after) if before[k] != after[k]))
