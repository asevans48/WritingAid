"""A stored file read once, and kept until it changes (piece SP.3).

The results of the checks (``<project>.readiness.json``) run to a few
megabytes and were read from disk and taken apart by every caller that
wanted one thing from them: six times for a chapter opened. Here the file is
taken apart once for each time it changes. Two ways to ask:

* ``get(path, read)``: what ``read()`` gave, **for reading only**. Everybody
  gets the same object, so it is made of ``ReadOnlyDict`` and
  ``ReadOnlyList``: real dictionaries and lists, as quick to read, that
  raise ``ReadOnlyError`` when anything is put in, taken out or changed.
* ``own(path, read)``: a copy of the caller's own, to change and save.

**When the kept copy is used.**

* ``get``: while the file's time, size and identity are what they were when
  it was read. A file written in the last few seconds is compared byte for
  byte too, because some drives keep time only to two seconds.
* ``own``: the file is read from disk every time and its bytes compared with
  those the copy was made from. What somebody is about to change and save
  over the file is never made from a guess.
* ``kept(path)`` is ``get`` for a caller that has its own way of reading.
* ``drop(path)`` is called after this process writes the file.

A missing file is remembered as missing in the same way. A file that could
not be read is never remembered: the next caller asks ``read`` again, as
before (``safe_store``: it is set aside, the writer is told once).

``read()`` must return what ``json`` gives (dictionaries, lists, text,
numbers, true, false, none) and nobody else may hold it. Safe from any
thread: the lock is held only while the kept copies are looked up, never
while a file is read. No Qt.
"""

from __future__ import annotations

import marshal
import os
import threading
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any, Callable, Dict, List, NoReturn, Optional, Tuple

from src.data import safe_store

MAX_FILES = 6                    # a handful: the open projects' files
SETTLED_NS = 3_000_000_000       # older than this, the file's time can be trusted

Stamp = Optional[Tuple[int, int, int, int]]      # None: no such file

# Every refused change, for the tests: callers often catch any error, so a
# reader that writes to what it was given would otherwise go unseen.
refused: List[str] = []


# ── Read only ──────────────────────────────────────────────────────────

class ReadOnlyError(TypeError):
    """Something tried to change the shared copy of a stored file."""


def _refuse(self: Any, *_a: Any, **_k: Any) -> NoReturn:
    words = "this is the shared copy of a stored file, for reading only"
    refused.append(words)
    del refused[:-20]
    print(f"[read_cache] a change was refused: {words}")
    raise ReadOnlyError(words)


class ReadOnlyDict(dict):
    """A dictionary nobody can change. ``dict(it)`` and ``copy`` give one
    that can be, whose own parts still cannot; ``own_copy`` one that can be
    changed all the way down."""
    __slots__ = ()
    __setitem__ = __delitem__ = __ior__ = _refuse          # type: ignore[assignment]
    clear = pop = popitem = setdefault = update = _refuse  # type: ignore[assignment]

    def __deepcopy__(self, memo: Any) -> Dict[Any, Any]:
        return own_copy(self)

    def __reduce_ex__(self, _protocol: Any) -> Any:
        return dict, (own_copy(self),)


class ReadOnlyList(list):
    __slots__ = ()
    __setitem__ = __delitem__ = __iadd__ = __imul__ = _refuse        # type: ignore[assignment]
    append = clear = extend = insert = pop = remove = reverse = sort = _refuse  # type: ignore

    def __deepcopy__(self, memo: Any) -> List[Any]:
        return own_copy(self)

    def __reduce_ex__(self, _protocol: Any) -> Any:
        return list, (own_copy(self),)


def read_only(value: Any) -> Any:
    """``value`` (from JSON) as one nobody can change, all the way down."""
    if isinstance(value, dict):
        return ReadOnlyDict({k: read_only(v) if isinstance(v, (dict, list)) else v
                             for k, v in value.items()})
    if isinstance(value, list):
        return ReadOnlyList([read_only(v) if isinstance(v, (dict, list)) else v
                             for v in value])
    return value


def own_copy(value: Any) -> Any:
    """A copy of ``value`` (from JSON), the caller's to change all the way
    down. For a part of the file; ``own`` is quicker for the whole."""
    if isinstance(value, dict):
        return {k: own_copy(v) if isinstance(v, (dict, list)) else v for k, v in value.items()}
    if isinstance(value, list):
        return [own_copy(v) if isinstance(v, (dict, list)) else v for v in value]
    return value


# ── The kept copies ────────────────────────────────────────────────────

class _Kept:
    __slots__ = ("stamp", "raw", "packed", "shared", "settled")

    def __init__(self, stamp: Stamp, raw: Optional[bytes], packed: bytes) -> None:
        self.stamp = stamp
        self.raw = raw                   # the file's bytes; None: there is no file
        self.packed = packed             # what ``read`` gave, ready to be copied
        self.shared: Any = None          # the same, read only; made when first asked for
        self.settled = _is_settled(stamp)


_lock = threading.Lock()
_kept: "OrderedDict[str, _Kept]" = OrderedDict()
_drops: Dict[str, int] = {}              # times each file was dropped
_written = [0]                           # every drop, of any file (SP.20)


def get(path: Any, read: Callable[[], Any]) -> Any:
    """What ``read()`` gives for the file at ``path``, for reading only."""
    found = kept(path)
    if found is not None:
        return found
    data, made = _read(_key(path), path, read)
    shared = read_only(data)
    if made is not None:
        made.shared = shared
    return shared


def kept(path: Any) -> Any:
    """The shared copy if there is one of the file as it is now, else None
    (nothing is taken apart for it)."""
    key = _key(path)
    entry = _find(key)
    if entry is None or safe_store.is_blocked(path):
        return None
    if not (entry.settled and entry.stamp == _stamp(key)):
        entry = _checked(key, entry)
    return None if entry is None else _shared(entry)


def own(path: Any, read: Callable[[], Any]) -> Any:
    """What ``read()`` gives for the file at ``path`` as it is now, the
    caller's own."""
    key = _key(path)
    kept = _find(key)
    if kept is not None and not safe_store.is_blocked(path):
        kept = _checked(key, kept)
        if kept is not None:
            return marshal.loads(kept.packed)
    return _read(key, path, read)[0]


def drop(path: Any) -> None:
    """Forget the file: this process has just written it."""
    key = _key(path)
    with _lock:
        _kept.pop(key, None)
        _drops[key] = _drops.get(key, 0) + 1
        _written[0] += 1


def forget_all() -> None:
    with _lock:
        for key in _kept:
            _drops[key] = _drops.get(key, 0) + 1
        _kept.clear()
        _written[0] += 1


def written() -> int:
    """Goes up each time this process writes a file it keeps (``drop``) or
    forgets them all: for an answer made from one, held for a moment
    (``spelling_auto.one_check``, SP.20)."""
    return _written[0]


# ── Inside ─────────────────────────────────────────────────────────────

def _key(path: Any) -> str:
    return os.path.abspath(path)


def _stamp(path: str) -> Stamp:
    try:
        st = os.stat(path)
    except OSError:
        return None
    return st.st_mtime_ns, st.st_size, st.st_ino, st.st_ctime_ns


def _is_settled(stamp: Stamp) -> bool:
    """Whether the file was last written long enough ago that one more write
    would be sure to change its time. No file: there is no time to mistake."""
    return stamp is None or time.time_ns() - stamp[0] > SETTLED_NS


def _find(key: str) -> Optional[_Kept]:
    with _lock:
        kept = _kept.get(key)
        if kept is not None:
            _kept.move_to_end(key)
        return kept


def _bytes(key: str) -> Tuple[bool, Optional[bytes]]:
    """(could it be read, the bytes; None when there is no file)."""
    try:
        return True, Path(key).read_bytes()
    except FileNotFoundError:
        return True, None
    except OSError:
        return False, None


def _checked(key: str, kept: _Kept) -> Optional[_Kept]:
    """``kept`` when the file's bytes are still those it was made from."""
    stamp = _stamp(key)
    could, raw = _bytes(key)
    if not could or raw != kept.raw or _stamp(key) != stamp:
        return None
    kept.stamp, kept.settled = stamp, _is_settled(stamp)
    return kept


def _read(key: str, path: Any, read: Callable[[], Any]) -> Tuple[Any, Optional[_Kept]]:
    """``read()``, kept only when the file was the same before and after."""
    with _lock:
        drops = _drops.get(key, 0)
    stamp, before = _stamp(key), _bytes(key)
    data = read()
    if (not before[0] or _bytes(key) != before or _stamp(key) != stamp
            or safe_store.is_blocked(path)):
        return data, None
    try:
        kept = _Kept(stamp, before[1], marshal.dumps(data))
    except ValueError:                           # not what JSON gives: not kept
        return data, None
    with _lock:
        if _drops.get(key, 0) != drops:          # written meanwhile by this process
            return data, None
        _kept[key] = kept
        _kept.move_to_end(key)
        while len(_kept) > MAX_FILES:
            _kept.popitem(last=False)
    return data, kept


def _shared(kept: _Kept) -> Any:
    if kept.shared is None:                      # two threads at once: the same twice
        kept.shared = read_only(marshal.loads(kept.packed))
    return kept.shared
