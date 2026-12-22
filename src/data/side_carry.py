"""A file beside a project taken along when the project is saved somewhere
new (piece Z.9): the interviews (``interviews.carry``) and the sources list
(``sources_store.carry``), as ``change_store.carry`` takes the points of
change (PC.5).

* Save As: the file is **copied** beside the new project file; the old one
  is left where it is.
* An unsaved project's first save: its scratch file (``~/.creativeos/…``)
  is **moved** beside the project.
* A file already at the new place is **never written over**.

No Qt.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Callable, Optional


def carry_file(old: Path, new: Path, saved: bool,
               forget: Optional[Callable[[Path], None]] = None) -> bool:
    """Copy ``old`` to ``new`` (never over a file there); a scratch file of an
    unsaved project (``saved`` False) is then removed. True when carried."""
    if old == new or not old.is_file():
        return False
    if new.exists():
        print(f"[side file] {new.name} is already there: left as it is")
        return False
    new.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(old, new)
    if not saved:
        try:
            if new.read_bytes() == old.read_bytes():
                os.unlink(old)
        except OSError:
            pass
        if forget is not None:
            forget(old)
    return True


def new_place(project_path: str, name: str, kind: str, unsaved: str) -> Path:
    """Where the ``kind`` file of a project saved at ``project_path`` goes."""
    from types import SimpleNamespace
    from src.data.state_files import own_path
    return own_path(SimpleNamespace(project_path=str(project_path), name=name), kind, unsaved)
