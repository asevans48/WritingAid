"""How long work in the background may keep the window waiting (SP.10).

Python runs one thread at a time. A thread that works without stopping (a
check of the whole book) keeps its turn for ``sys.getswitchinterval()``, 5 ms
unless told otherwise. The window gives its own turn up hundreds of times
while it draws, and waited up to that long to get it back each time: so a
hundred small waits made one pause of a fifth of a second, though nothing the
window did was slow.

``begin`` makes the turn a tenth as long, for the whole process. The work
itself is the same and takes as long. ``main.py`` calls it as the application
is made; ``scripts/measure_speed.py`` and the tests do the same, so what they
see is what the app does.

It does not help with one call that never gives its turn up (a large file
taken apart by ``json``, a long search by one pattern): the window still waits
for the end of that.
"""

from __future__ import annotations

import sys

TURN_S = 0.0005


def begin() -> None:
    """Short turns from here on, for every thread."""
    sys.setswitchinterval(TURN_S)
