"""Keys in the system keychain (piece K.1).

Claude's, OpenAI's and Gemini's keys, the app-wide model server's key and
each task server's key (V.6's ``task_server_keys``) were kept in plain
text in the two settings files (``~/.creativeos/config.json`` and
``~/.writer_platform/ai_config.json``). They move to the system keychain,
through the same :class:`CredentialManager` the Hugging Face token uses
(service "WriterPlatform"; nothing else talks to the keychain).

**Reading.** Every key is read through :func:`key`: the keychain first,
the settings file second. Both settings objects fill their keys this way
when they load (:func:`fill`), so every caller that reads a key from
them gets it unchanged. Until the move has happened the keychain is not
looked at, so nothing changes for anyone who has not saved Settings since
the update.

**The move** (:func:`move`, called once the app's Settings has saved).
Every key found in the files is copied to the keychain and read back;
only when every one reads back correctly is the move marked done
(``keys_in_keychain`` in ``~/.creativeos/config.json``) and the files
saved again without the keys, each first copied beside itself
(``<name>.before-keychain-<date>.json``; rule 15). One failed read-back
leaves both files as they were and the keys in them; nothing is marked.

**From then on** a saved key goes to the keychain (:func:`for_file`, called
by both settings objects' save). The file keeps the setting with an empty
value, so an older version of the app finds no key and asks for it
again. With "Keep them in the file as well" (``keys_in_file_too``) the
file keeps the keys too. A key that does not read back from the keychain
stays in the file.

**No keychain** (some Linux desktops; or the real one refused while tests
run, ``credential_manager.real_keychain_refused``): the files are used as
before, and Settings says so.

Never prints, logs or returns a key's value anywhere but to its caller.
"""

from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from src.config.credential_manager import CredentialManager, keychain_available

# The settings that hold a key, and the name each has in the keychain
# (the cloud ones are CredentialManager's own names).
FIELDS: Dict[str, str] = {
    "claude_api_key": CredentialManager.CLAUDE_API_KEY,
    "chatgpt_api_key": CredentialManager.OPENAI_API_KEY,
    "gemini_api_key": CredentialManager.GEMINI_API_KEY,
    "server_api_key": "server_api_key",
}
TASK_KEYS = "task_server_keys"           # V.6: {address: key}
TASK_PREFIX = "task_server_key:"         # its keychain names, by address

MOVED = "keys_in_keychain"               # in ~/.creativeos/config.json
FILE_TOO = "keys_in_file_too"            # "Keep them in the file as well"
BACKUP_MARK = ".before-keychain-"


def _manager() -> CredentialManager:
    return CredentialManager()


def available() -> bool:
    """A keychain is here to hold keys."""
    return keychain_available()


def _flags(flags: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if flags is not None:
        return flags
    try:
        from src.config.creativeos_config import get_creativeos_config
        return get_creativeos_config().settings
    except Exception:
        return {}


def in_use(flags: Optional[Dict[str, Any]] = None) -> bool:
    """The keys have moved and the keychain is here."""
    return bool(_flags(flags).get(MOVED)) and available()


def file_too(flags: Optional[Dict[str, Any]] = None) -> bool:
    return bool(_flags(flags).get(FILE_TOO))


def _entries(settings: Dict[str, Any]) -> List[Tuple[Tuple[str, str], str, str]]:
    """``((field, address), keychain name, value)`` for every key setting
    present in ``settings`` (address "" for the four single keys)."""
    out = []
    for field, name in FIELDS.items():
        if field in settings:
            out.append(((field, ""), name, str(settings.get(field) or "")))
    tasks = settings.get(TASK_KEYS)
    if isinstance(tasks, dict):
        for at, value in tasks.items():
            out.append(((TASK_KEYS, str(at)), TASK_PREFIX + str(at), str(value or "")))
    return out


def _read(name: str) -> Optional[str]:
    try:
        return _manager().get_credential(name)
    except Exception:
        return None


def key(name: str, file_value: str = "", flags: Optional[Dict[str, Any]] = None) -> str:
    """The one way a key is read: the keychain first (once the keys have
    moved), the settings file's value second."""
    if in_use(flags):
        found = _read(name)
        if found:
            return found
    return file_value or ""


def _set(settings: Dict[str, Any], where: Tuple[str, str], value: str) -> None:
    field, at = where
    if at:
        settings[TASK_KEYS][at] = value
    else:
        settings[field] = value


def fill(settings: Dict[str, Any], flags: Optional[Dict[str, Any]] = None,
         seen: Optional[Dict[Tuple[str, str], Tuple[str, bool]]] = None) -> Dict[str, Any]:
    """Put each key into ``settings`` (in memory) through :func:`key`.
    ``seen`` records what was filled and whether the keychain holds it, so
    a later save knows which keys the writer changed."""
    use = in_use(flags)
    if isinstance(settings.get(TASK_KEYS), dict):
        settings[TASK_KEYS] = dict(settings[TASK_KEYS])
    for where, name, value in _entries(settings):
        found = _read(name) if use else None
        if found:
            _set(settings, where, found)
        if seen is not None:
            seen[where] = (found or value, bool(found))
    return settings


def _on_disk(path: Path) -> Dict[str, Any]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _backup(path: Path) -> Optional[Path]:
    """Copy the file beside itself before a key leaves it; never over an
    earlier copy."""
    path = Path(path)
    if not path.is_file():
        return None
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    target = path.with_name(f"{path.stem}{BACKUP_MARK}{stamp}{path.suffix}")
    n = 2
    while target.exists():
        target = path.with_name(f"{path.stem}{BACKUP_MARK}{stamp}-{n}{path.suffix}")
        n += 1
    shutil.copy2(path, target)
    return target


def _store(name: str, value: str) -> bool:
    """Into the keychain and read back; True only when it reads back the same."""
    m = _manager()
    if not value:
        return bool(m.delete_credential(name))
    if not m.store_credential(name, value):
        return False
    return _read(name) == value


def for_file(settings: Dict[str, Any], path: Path, flags: Optional[Dict[str, Any]] = None,
             seen: Optional[Dict[Tuple[str, str], Tuple[str, bool]]] = None) -> Dict[str, Any]:
    """What to write to the settings file at ``path``: ``settings`` as they
    are until the keys have moved; after, a key the writer changed goes to
    the keychain first, and every key the keychain holds is written empty
    (or kept, with "Keep them in the file as well"). The file is copied
    beside itself before a key it holds is left out."""
    if not in_use(flags):
        return settings
    seen = seen if seen is not None else {}
    out = dict(settings)
    if isinstance(out.get(TASK_KEYS), dict):
        out[TASK_KEYS] = dict(out[TASK_KEYS])
    keep = file_too(flags)
    disk = _on_disk(path)
    # A task server forgotten here is forgotten in the keychain too.
    disk_tasks = disk.get(TASK_KEYS) if isinstance(disk.get(TASK_KEYS), dict) else {}
    now_tasks = out.get(TASK_KEYS) if isinstance(out.get(TASK_KEYS), dict) else {}
    for at in disk_tasks:
        if at not in now_tasks:
            _manager().delete_credential(TASK_PREFIX + str(at))
            seen.pop((TASK_KEYS, str(at)), None)
    leaving = False
    for where, name, value in _entries(out):
        was, held = seen.get(where, (None, False))
        if value != was or (value and not held):
            held = _store(name, value) and bool(value)
            if value and not held:
                _manager().delete_credential(name)     # the file's value is read, not a stale one
                print("[keys] A key did not read back from the keychain; "
                      "it stays in the settings file.")
            seen[where] = (value, held)
        if value and held and not keep:
            _set(out, where, "")
            field, at = where
            on_disk = (disk_tasks.get(at) if at else disk.get(field)) or ""
            if on_disk:
                leaving = True
    if leaving:
        try:
            _backup(path)
        except Exception as e:
            print(f"[keys] The settings file could not be copied first ({type(e).__name__}); "
                  "its keys stay in it.")
            return settings
    return out


def move(configs: Iterable[Any], flags_owner: Any) -> str:
    """Copy every key in ``configs`` (settings objects with ``settings``,
    ``_keys_seen`` and a save method) to the keychain, read each back, and
    only then mark the move done and save the files without them.

    Returns "moved", "already" (moved before), "none" (no keychain here)
    or "failed" (a key did not read back: the files are left as they were).
    ``flags_owner`` is the CreativeOS settings object (it holds the marks).
    """
    flags = flags_owner.settings
    if not available():
        return "none"
    if flags.get(MOVED):
        return "already"
    configs = list(configs)
    wanted: Dict[str, str] = {}
    for cfg in configs:                      # the last config's key wins (Settings' own)
        for _where, name, value in _entries(cfg.settings):
            if value:
                wanted[name] = value
    before = {name: _read(name) for name in wanted}
    stored = []
    ok = True
    for name, value in wanted.items():
        if _store(name, value):
            stored.append(name)
        else:
            ok = False
            break
    if not ok:
        for name in stored + [n for n in wanted if n not in stored]:
            if before.get(name) is None:
                _manager().delete_credential(name)    # leave the keychain as it was
            elif _read(name) != before[name]:
                _manager().store_credential(name, before[name])
        print("[keys] The keychain did not give a key back; the keys stay in the settings files.")
        return "failed"
    flags[MOVED] = True
    for cfg in configs:                      # each now reads the keychain's key
        seen: Dict[Tuple[str, str], Tuple[str, bool]] = {}
        try:
            cfg._keys_seen = seen
        except Exception:
            pass
        fill(cfg.settings, flags, seen)
    for cfg in configs:
        _save(cfg)
    if flags_owner not in configs:
        _save(flags_owner)
    return "moved"


def _save(cfg: Any) -> None:
    if hasattr(cfg, "save_settings"):
        cfg.save_settings({})
    elif hasattr(cfg, "save"):
        cfg.save()


def set_file_too(flags_owner: Any, keep: bool) -> bool:
    """Record "Keep them in the file as well"; True when it changed."""
    keep = bool(keep)
    if bool(flags_owner.settings.get(FILE_TOO)) == keep:
        return False
    flags_owner.settings[FILE_TOO] = keep
    return True


def status(flags: Optional[Dict[str, Any]] = None) -> str:
    """"moved", "ready" (a keychain here, keys not moved yet) or "none"."""
    if not available():
        return "none"
    return "moved" if _flags(flags).get(MOVED) else "ready"


def keys_in(data: Dict[str, Any]) -> int:
    """How many keys a settings file's data holds (a count only; for the
    safety check)."""
    return sum(1 for _w, _n, value in _entries(data) if value)
