"""A home folder for each test process (LF.29).

The test command gives one scratch home (``HOME=$(mktemp -d)``) to all the
processes of a run, and a test that looked at ``~/.creativeos`` before and
after found what another process had written in between (LF.21).
``tests/conftest.py`` calls :func:`take` before anything of the app is
imported: a new folder inside the home that was given, with a mark in it, and
``HOME`` set to it, which every process a test starts inherits. The tests of
one process share its home, one after another."""

from __future__ import annotations

import os
import pwd
import tempfile
from pathlib import Path
from typing import Dict, List

#: The start of the mark's name; the process's id follows it.
MARK = "test-process-"
_KEPT: Dict[str, Path] = {}


def _inside(given: Path) -> str:
    """Where the new home goes: in the one given, but never in the user's own
    (pytest started with no scratch home): then in the temporary folder."""
    try:
        real = Path(pwd.getpwuid(os.getuid()).pw_dir)
    except KeyError:                    # a user with no entry: nothing to keep out of
        return str(given)
    return tempfile.gettempdir() if given.resolve() == real.resolve() else str(given)


def take() -> Path:
    """This process's home: made the first time, the same one after that."""
    if "home" not in _KEPT:
        home = Path(tempfile.mkdtemp(prefix="home-", dir=_inside(Path.home())))
        (home / f"{MARK}{os.getpid()}").touch()
        os.environ["HOME"] = str(home)
        _KEPT["home"] = home
    return _KEPT["home"]


def marks(home: Path) -> List[int]:
    """The processes that took ``home`` for theirs."""
    return sorted(int(p.name[len(MARK):]) for p in home.glob(f"{MARK}*"))
