"""How much room the machine has for kept work (piece SP.13).

Asked once in a run, never at start, and only by what keeps work from one
time to the next (``src/data/kept_work.py``) or builds something ahead:

* :func:`disk_budget_mb`: the megabytes kept work may take on the drive of
  a folder. Nothing (0) when that drive has under 2 GB free or the folder
  cannot be made or written; else 200 MB or two hundredths of the free
  space, whichever is smaller.
* :func:`chapters_in_memory`: how many chapters' kept work is held in
  memory. ``None`` (the open project's, all of them) on a machine with 8 GB
  or more; the open chapter and the four before it (5) on one with less.
* :func:`memory_gb`: the machine's memory, for anything else that has to
  be modest on a small machine.
* :func:`free_gb`: the memory free at this moment (SP.17: no editor is
  built ahead while it is short). Asked afresh each time.

``os.sysconf`` first; ``psutil`` only where that cannot say, and loaded
then. Every failure is an answer that keeps less. No Qt.
"""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path
from typing import Dict, Optional, Union

GB = 1024 ** 3
LEAST_FREE_GB = 2.0             # under this nothing is kept on disk
MOST_MB = 200                   # never more than this
SHARE = 0.02                    # nor more than this share of the free space
SMALL_MACHINE_GB = 8.0          # under this, memory holds a few chapters only
CHAPTERS_ON_A_SMALL_MACHINE = 5

_UNSET = object()
_disk: Dict[str, int] = {}
_memory: Optional[float] = None
_set: Dict[str, object] = {}


def disk_budget_mb(folder: Union[str, Path]) -> int:
    """The megabytes kept work may take in ``folder``'s drive (0: none)."""
    if "disk_mb" in _set:
        return int(_set["disk_mb"])                  # type: ignore[arg-type]
    key = str(folder)
    if key not in _disk:
        _disk[key] = _work_out_disk(Path(folder))
    return _disk[key]


def _work_out_disk(folder: Path) -> int:
    try:
        folder.mkdir(parents=True, exist_ok=True)
        if not os.access(folder, os.W_OK):
            return 0
        fd, probe = tempfile.mkstemp(dir=str(folder), prefix=".room-", suffix=".tmp")
        os.close(fd)
        os.unlink(probe)
        free = shutil.disk_usage(folder).free
    except Exception as e:
        print(f"[room] nothing will be kept on disk: {e}")
        return 0
    if free < LEAST_FREE_GB * GB:
        return 0
    return int(min(MOST_MB, free / (1024 ** 2) * SHARE))


def memory_gb() -> float:
    """The machine's memory in GB (0.0 when it cannot be told)."""
    global _memory
    if "memory_gb" in _set:
        return float(_set["memory_gb"])              # type: ignore[arg-type]
    if _memory is None:
        _memory = _work_out_memory()
    return _memory


def _work_out_memory() -> float:
    try:
        pages, size = os.sysconf("SC_PHYS_PAGES"), os.sysconf("SC_PAGE_SIZE")
        if pages > 0 and size > 0:
            return pages * size / GB
    except (AttributeError, ValueError, OSError):
        pass
    try:
        import psutil                                # only where sysconf cannot say
        return psutil.virtual_memory().total / GB
    except Exception:
        return 0.0


def free_gb() -> Optional[float]:
    """The memory free now, in GB, as the system would give it to the app
    (on Linux ``MemAvailable``; elsewhere ``psutil``, loaded the first time).
    ``None`` when it cannot be told."""
    if "free_gb" in _set:
        return _set["free_gb"]                       # type: ignore[return-value]
    try:
        with open("/proc/meminfo", encoding="ascii") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) * 1024 / GB
    except (OSError, ValueError, IndexError):
        pass
    try:
        import psutil                                # only where /proc cannot say
        return psutil.virtual_memory().available / GB
    except Exception:
        return None


def chapters_in_memory() -> Optional[int]:
    """``None``: no limit but the open project's; else a number of chapters."""
    if "chapters" in _set:
        return _set["chapters"]                      # type: ignore[return-value]
    gb = memory_gb()
    return None if gb >= SMALL_MACHINE_GB else CHAPTERS_ON_A_SMALL_MACHINE


def set_for_tests(*, disk_mb: object = _UNSET, chapters: object = _UNSET,
                  memory: object = _UNSET, free: object = _UNSET) -> None:
    """Say what the machine has, for the tests. ``reset`` forgets it."""
    if disk_mb is not _UNSET:
        _set["disk_mb"] = disk_mb
    if chapters is not _UNSET:
        _set["chapters"] = chapters
    if memory is not _UNSET:
        _set["memory_gb"] = memory
    if free is not _UNSET:
        _set["free_gb"] = free


def reset() -> None:
    """Everything worked out again at the next asking."""
    global _memory
    _set.clear()
    _disk.clear()
    _memory = None
