"""A folder and all in it removed, on every Python the app runs on (LF.26, LF.27).

``onexc`` is new in Python 3.12; before it, ``onerror`` is told the same. What has
gone already is passed over (macOS takes a file's "._" companion with it on a
drive it did not format); any other error is raised. No Qt.
"""

from __future__ import annotations

import shutil
import sys
from typing import Any


def rmtree(path: Any, version: Any = sys.version_info) -> None:
    if version >= (3, 12):
        shutil.rmtree(path, onexc=_unless_gone)
    else:
        shutil.rmtree(path, onerror=lambda do, at, info: _unless_gone(do, at, info[1]))


def _unless_gone(_do: Any, _path: Any, e: BaseException) -> None:
    if not isinstance(e, FileNotFoundError):
        raise e
