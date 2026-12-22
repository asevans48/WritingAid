"""Work kept from one time to the next (piece SP.13; speed.md, *Work kept*).

The one way the app keeps what it works out from a project, so that text
that has not changed is not looked at again. Nothing here is ever written in
or beside a project, and nothing here is the only copy of anything: with the
folder emptied, the app does everything it did, only once more.

* **Where.** ``~/.creativeos/kept/<project key>/`` (:func:`root`, asked at
  the moment of use), the key a hash of the project's path, as Search by
  meaning keeps its vectors (``meaning.project_key``). A project not yet
  saved has no key: its work is kept in memory only.
* **Found by what it was made from.** ``get(project, kind, made_from)`` and
  ``put(project, kind, made_from, value)``. ``made_from`` is every input of
  the work, as strings; the code is added by the :class:`Kind` (a hash of the
  bytes of the source files that work it out, this one among them). The
  file's name is a hash of the kind, its code and ``made_from``, and the file
  says again what it was made from: anything that does not match is not
  there. Nothing is looked up by a file's time, a chapter's name or number.
* **Plain JSON only:** numbers, places, kinds, short words of the app's own.
  Anything else is refused (and raises in the tests).
* **In memory first;** the disk behind it only when the machine has room
  (``src/utils/room.py``) and the store is not turned off.
* **Never in the way.** ``later`` asks for ``put`` in a quiet turn, and not
  at all once its project has been let go. A file is written whole and
  swapped in; one small file for each thing kept, so nothing needs a lock.
* **Not understood is not there.** Missing, cut short, not JSON or of the
  wrong shape: removed, and answered as nothing kept. A readable file made
  from something else is left alone. No box is ever shown.
* **Within bounds.** :func:`tidy`, at most once in a run, in a quiet turn:
  past the budget the files longest unread go, and any not read for 60 days.
* **Off:** ``WRITINGAID_KEPT_WORK=off``, or ``"kept_work": "off"`` in
  ``~/.creativeos/config.json`` (read here, never written): memory only.

Every failure is "not kept", said once in a run on the console. No Qt is
loaded with this module; :func:`later` asks for a quiet turn through
``src/ui/soon.py`` only when an application is running.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import threading
import time
import weakref
from collections import OrderedDict
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

SRC = Path(__file__).resolve().parent.parent        # src/
FOLDER = "kept"
SWITCH = "WRITINGAID_KEPT_WORK"
SETTING = "kept_work"
UNREAD_DAYS = 60
READ_MARK_S = 24 * 3600        # a file is marked as read at most once a day
MEMORY_MOST = 2000             # a ceiling for each kind, whatever the machine

_guard = threading.RLock()
_said: set = set()
_config_off: Optional[bool] = None
_tidied = False
_memory: Dict[str, "OrderedDict[Tuple[str, str], Any]"] = {}
_let_go: Dict[str, int] = {}   # project key (or id) → times it was let go
written: List[str] = []        # for the tests: every file this run wrote


class NotPlain(TypeError):
    """A value that is not plain JSON was offered to the store."""


# ── Where ──────────────────────────────────────────────────────────────

def root() -> Path:
    """``~/.creativeos/kept``, ``HOME`` asked now (the tests' scratch home)."""
    return Path.home() / ".creativeos" / FOLDER


def project_key(project: Any) -> str:
    """As ``meaning.project_key``: a hash of the project's path, "" for a
    project not yet saved."""
    p = str(getattr(project, "project_path", "") or "")
    if not p:
        return ""
    try:
        p = str(Path(p).resolve())
    except Exception:
        pass
    return hashlib.sha1(p.encode("utf-8")).hexdigest()[:16]


def _memory_key(project: Any) -> str:
    """Memory is kept for unsaved projects too, by the object."""
    return project_key(project) or f"unsaved-{id(project)}"


# ── Kinds ──────────────────────────────────────────────────────────────

class Kind:
    """A kind of kept work and the source files (under ``src/``) that work it
    out. ``code()`` is a hash of their bytes, and of this module's, taken
    once in a run; ``None`` when one cannot be read (a packaged app): then
    nothing of this kind is kept on disk, only in memory."""

    def __init__(self, name: str, sources: Sequence[str]) -> None:
        self.name = name
        self.sources = tuple(sources)
        self._code: Optional[str] = None
        self._asked = False

    def code(self) -> Optional[str]:
        if not self._asked:
            self._asked = True
            self._code = _hash_files(self.sources)
        return self._code

    def __repr__(self) -> str:
        return f"Kind({self.name!r})"


def _hash_files(sources: Iterable[str]) -> Optional[str]:
    h = hashlib.sha1()
    for rel in (*sources, "data/kept_work.py"):
        path = Path(rel) if Path(rel).is_absolute() else SRC / rel
        try:
            data = path.read_bytes()
        except OSError:
            _say(f"the code of {rel} could not be read: kept in memory only")
            return None
        h.update(rel.encode("utf-8") + b"\0" + data + b"\0")
    return h.hexdigest()


def _made_from_hash(kind: Kind, made_from: Sequence[str]) -> str:
    text = json.dumps([kind.name, kind.code() or "", [str(m) for m in made_from]],
                      ensure_ascii=False)
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


# ── Off, and room ──────────────────────────────────────────────────────

def off() -> bool:
    """True when nothing is to be read from disk or written to it."""
    if os.environ.get(SWITCH, "").strip().lower() == "off":
        return True
    global _config_off
    if _config_off is None:
        _config_off = False
        try:
            path = Path.home() / ".creativeos" / "config.json"
            if path.exists():
                data = json.loads(path.read_text(encoding="utf-8"))
                _config_off = (isinstance(data, dict)
                               and str(data.get(SETTING, "")).strip().lower() == "off")
        except Exception:
            _config_off = False          # a config that cannot be read turns nothing off
    return _config_off


def _disk_in_use() -> bool:
    if off():
        return False
    from src.utils import room
    return room.disk_budget_mb(root()) > 0


def _path(project: Any, kind: Kind, made_from: Sequence[str]) -> Optional[Path]:
    pkey = project_key(project)
    if not pkey or kind.code() is None or not _disk_in_use():
        return None
    return root() / pkey / f"{_made_from_hash(kind, made_from)}.json"


# ── Plain JSON ─────────────────────────────────────────────────────────

def plain(value: Any) -> bool:
    """True when ``value`` is plain JSON: dictionaries with words for keys,
    lists, words, whole numbers, finite numbers, true, false, none."""
    if value is None or isinstance(value, (bool, str)):
        return True
    if isinstance(value, int):
        return True
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, (list, tuple)):
        return all(plain(v) for v in value)
    if isinstance(value, dict):
        return all(isinstance(k, str) and plain(v) for k, v in value.items())
    return False


def _strict() -> bool:
    return "PYTEST_CURRENT_TEST" in os.environ


# ── Memory ─────────────────────────────────────────────────────────────

def _remember(kind: Kind, mkey: str, mf: str, value: Any) -> None:
    from src.utils import room
    with _guard:
        held = _memory.setdefault(kind.name, OrderedDict())
        held[(mkey, mf)] = value
        held.move_to_end((mkey, mf))
        most = room.chapters_in_memory()
        most = MEMORY_MOST if most is None else min(int(most), MEMORY_MOST)
        while len(held) > max(1, most):
            held.popitem(last=False)


def _recall(kind: Kind, mkey: str, mf: str) -> Any:
    with _guard:
        held = _memory.get(kind.name)
        if held is None or (mkey, mf) not in held:
            return None
        held.move_to_end((mkey, mf))
        return held[(mkey, mf)]


# ── Get and put ────────────────────────────────────────────────────────

def get(project: Any, kind: Kind, made_from: Sequence[str]) -> Any:
    """What was kept for ``kind`` made from ``made_from``, for reading only;
    ``None`` when nothing is."""
    from src.data.read_cache import read_only
    try:
        mf = _made_from_hash(kind, made_from)
        mkey = _memory_key(project)
        found = _recall(kind, mkey, mf)
        if found is not None:
            return found
        path = _path(project, kind, made_from)
        if path is None:
            return None
        value = _read(path, kind, mf)
        if value is None:
            return None
        value = read_only(value)
        _remember(kind, mkey, mf, value)
        return value
    except Exception as e:
        _say(f"something kept could not be read: {e}")
        return None


def _read(path: Path, kind: Kind, mf: str) -> Any:
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except OSError as e:
        _say(f"a kept file could not be read: {e}")
        return None
    try:
        data = json.loads(text)
        if not (isinstance(data, dict) and "kind" in data and "made_from" in data
                and "value" in data):
            raise ValueError("not a kept file")
    except (ValueError, TypeError):
        _remove(path)                    # damaged: not there, and gone
        return None
    if data["kind"] != kind.name or data["made_from"] != mf:
        return None                      # made from something else: left alone
    _mark_read(path)
    return data["value"]


def _mark_read(path: Path) -> None:
    try:
        if time.time() - path.stat().st_mtime > READ_MARK_S:
            os.utime(path, None)
    except OSError:
        pass


def _remove(path: Path) -> None:
    try:
        path.unlink()
    except OSError:
        pass


def put(project: Any, kind: Kind, made_from: Sequence[str], value: Any) -> bool:
    """Keep ``value``: in memory at once, and on disk when it is in use.
    True when it was kept on disk too."""
    if not plain(value):
        if _strict():
            raise NotPlain(f"{kind.name}: only plain JSON is kept")
        _say(f"{kind.name}: not plain JSON, not kept")
        return False
    from src.data.read_cache import read_only
    try:
        mf = _made_from_hash(kind, made_from)
        _remember(kind, _memory_key(project), mf, read_only(json.loads(json.dumps(value))))
        path = _path(project, kind, made_from)
        if path is None:
            return False
        text = json.dumps({"kind": kind.name, "made_from": mf, "value": value},
                          ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        from src.data import safe_store
        safe_store.write_text(path, text)
        written.append(str(path))
        del written[:-200]
        return True
    except Exception as e:
        _say(f"something could not be kept: {e}")
        return False


def later(project: Any, kind: Kind, made_from: Sequence[str],
          make: Callable[[], Any], alive: Optional[Callable[[], bool]] = None) -> None:
    """``put(project, kind, made_from, make())`` in a quiet turn, unless the
    project has been let go by then, or ``alive()`` says its owner has gone
    (a chapter's editor). ``make`` runs in that turn too, and may say
    ``None``: nothing to keep (what is kept is the same already)."""
    mkey = _memory_key(project)
    with _guard:
        turn = _let_go.get(mkey, 0)
    ref = _ref(project)

    def run() -> None:
        try:
            now = ref()
            with _guard:
                gone = _let_go.get(mkey, 0) != turn
            if now is None or gone or (alive is not None and not alive()):
                return
            value = make()
            if value is None:
                return
            put(now, kind, made_from, value)
            _tidy_soon()
        except Exception as e:
            _say(f"something could not be kept: {e}")
    _quiet_turn(run)


def _ref(project: Any) -> Callable[[], Any]:
    try:
        return weakref.ref(project)
    except TypeError:
        return lambda: project


def _quiet_turn(work: Callable[[], None]) -> None:
    """In a quiet turn of the app's events; at once when no application is
    running (a script, with no events to be in the way of)."""
    try:
        from PyQt6.QtCore import QCoreApplication
        if QCoreApplication.instance() is not None:
            from src.ui.soon import soon
            if threading.current_thread() is threading.main_thread():
                soon(work)
                return
            from src.ui import main_turn             # a search's thread: handed to the window's
            if main_turn.post(lambda: soon(work)):
                return
            return                                   # the app is going: nothing is kept
    except Exception as e:
        _say(f"no quiet turn could be asked for: {e}")
        return
    work()


# ── Letting go ─────────────────────────────────────────────────────────

def let_go(project: Any) -> None:
    """``project`` was closed or replaced: its kept work leaves memory, and
    what was still to be kept for it is not."""
    mkey = _memory_key(project)
    with _guard:
        _let_go[mkey] = _let_go.get(mkey, 0) + 1
        for held in _memory.values():
            for k in [k for k in held if k[0] == mkey]:
                del held[k]


def only(project: Any) -> None:
    """``project`` is the one open: every other project's kept work leaves
    memory, and what was still to be kept for one is not."""
    mine = _memory_key(project) if project is not None else None
    with _guard:
        others = {k[0] for held in _memory.values() for k in held if k[0] != mine}
    for mkey in others:
        with _guard:
            _let_go[mkey] = _let_go.get(mkey, 0) + 1
            for held in _memory.values():
                for k in [k for k in held if k[0] == mkey]:
                    del held[k]


def forget(project: Any = None) -> None:
    """Delete what was kept: one project's, or all of it. Memory too."""
    import shutil
    if project is None:
        with _guard:
            _memory.clear()
        shutil.rmtree(root(), ignore_errors=True)
        return
    let_go(project)
    pkey = project_key(project)
    if pkey:
        shutil.rmtree(root() / pkey, ignore_errors=True)


# ── Within bounds ──────────────────────────────────────────────────────

def _tidy_soon() -> None:
    global _tidied
    with _guard:
        if _tidied:
            return
        _tidied = True
    _quiet_turn(tidy)


def tidy(now: Optional[float] = None) -> int:
    """The folder measured; past its budget the files longest unread go, and
    any not read for 60 days. Only ``*.json`` files of the store, and its own
    temporary files a day old. Returns how many went."""
    from src.utils import room
    base = root()
    if not base.is_dir():
        return 0
    now = time.time() if now is None else now
    budget = 0 if off() else room.disk_budget_mb(base) * 1024 * 1024
    files: List[Tuple[float, int, Path]] = []
    gone = 0
    try:
        for folder in base.iterdir():
            if not folder.is_dir():
                continue
            for f in folder.iterdir():
                try:
                    st = f.stat()
                except OSError:
                    continue
                if f.suffix == ".tmp" and f.name.startswith("."):
                    if now - st.st_mtime > READ_MARK_S:
                        _remove(f)
                        gone += 1
                    continue
                if f.suffix != ".json":
                    continue
                if now - st.st_mtime > UNREAD_DAYS * 24 * 3600:
                    _remove(f)
                    gone += 1
                    continue
                files.append((st.st_mtime, st.st_size, f))
    except OSError as e:
        _say(f"the kept folder could not be measured: {e}")
        return gone
    total = sum(size for _t, size, _f in files)
    for _t, size, f in sorted(files):
        if total <= budget:
            break
        _remove(f)
        total -= size
        gone += 1
    return gone


# ── Saying it once ─────────────────────────────────────────────────────

def _say(words: str) -> None:
    with _guard:
        if words in _said:
            return
        _said.add(words)
    print(f"[kept work] {words}")


def reset_for_tests() -> None:
    """Memory, the setting read and what was said, all forgotten."""
    global _config_off, _tidied
    with _guard:
        _memory.clear()
        _let_go.clear()
        _said.clear()
        written.clear()
        _config_off = None
        _tidied = False
