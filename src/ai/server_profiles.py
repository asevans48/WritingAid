"""What the app knows about each server, and each model's setup on it (L.2).

Kept per address in the app's settings file (``~/.creativeos/config.json``)
under ``task_server_profiles``; never in a project, and never a key (the
key stays where K.1 keeps it). An older app ignores the setting. Nothing
is written until the writer presses Test, or changes a model's setup in
the A server… box; until then every server is asked as before.

The shape::

    {"http://10.0.0.50:4000/v1": {
        "route": "completions" | "tasks",
        "tasks": {...how /tasks is asked, box_route.find...},
        "context": 32768 | null,          # tokens, when the server reports it
        "one_at_a_time": true,
        "tested": "2026-11-30T21:40",
        "last_answered": "2026-11-30T21:41",
        "listed": ["critic", "coder", "fast"],
        "models": {"critic": {...MODEL_DEFAULTS...}}}}

No Qt here.
"""

from __future__ import annotations

import copy
import threading
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

SETTING = "task_server_profiles"

#: A model's setup, as larger_models.md's table starts it.
MODEL_DEFAULTS: Dict[str, Any] = {
    "thinking_off": False,      # Thinking can be turned off (found by Test)
    "always_off": False,        # … and is off for long reads too
    "thinks": None,             # Test saw thinking come back (True / False / unknown)
    "prompt_size": "auto",      # auto · compact · standard · large (L.3 reads it)
    "time_limit_min": 0,        # 0 = Automatic; else minutes, as typed
    "tries": 3,                 # the first and two more
    "waits": [5, 30],           # seconds between tries
    "grow": 1.5,                # the limit grows by this on a try after a time-out
    "write_tps": None,          # tokens a second written (Test)
    "read_tps": None,           # tokens a second read (Test)
    "context": 0,               # tokens: the writer's figure (L.7); 0 = as reported
    "context_found": 0,         # tokens: lowered after the server said "too long" (L.7)
}
PROMPT_SIZES = ("auto", "compact", "standard", "large")

_lock = threading.RLock()
_memory: Dict[str, Dict[str, Any]] = {}       # learned without a Test: not written
_answered: Dict[str, str] = {}                # address -> when it last answered
_last_written: Dict[str, float] = {}
ANSWERED_EVERY = 600.0                        # seconds between writes of "last answered"


def _address(url: str) -> str:
    from src.ai import model_server
    return model_server.normalize_url(url)


def _config():
    from src.config.creativeos_config import get_creativeos_config
    return get_creativeos_config()


def _all() -> Dict[str, Any]:
    try:
        got = _config().get(SETTING, {})
        return got if isinstance(got, dict) else {}
    except Exception:
        return {}


def has(url: str) -> bool:
    """True when this address has a stored profile (it has been tested, or
    its models set up)."""
    return _address(url) in _all()


def get(url: str) -> Dict[str, Any]:
    """The address's profile (a copy; {} when none), with what was learned
    since in memory laid over it."""
    at = _address(url)
    with _lock:
        out = copy.deepcopy(_all().get(at) or {})
        mem = _memory.get(at) or {}
    if not isinstance(out, dict):
        out = {}
    for k, v in mem.items():
        if k == "models":
            models = out.setdefault("models", {})
            for name, setup in v.items():
                models.setdefault(name, {}).update(setup)
        else:
            out[k] = v
    return out


def model(url: str, name: str) -> Dict[str, Any]:
    """A model's setup on this server: its stored values over the defaults.
    ``"set_up"`` says whether anything was stored for it."""
    prof = get(url)
    stored = (prof.get("models") or {}).get(name or "") or {}
    out = copy.deepcopy(MODEL_DEFAULTS)
    out.update({k: v for k, v in stored.items() if k in MODEL_DEFAULTS})
    out["set_up"] = bool(stored)
    return out


def save(url: str, profile: Dict[str, Any]) -> bool:
    """Write one address's profile (the writer pressed Test or changed a
    setup). Only ``task_server_profiles`` changes in the settings file."""
    at = _address(url)
    if not at:
        return False
    try:
        with _lock:
            cfg = _config()
            every = copy.deepcopy(_all())
            every[at] = _clean(profile)
            cfg.set(SETTING, every)
            _memory.pop(at, None)
        return True
    except Exception as e:
        print(f"[server profiles] not saved: {type(e).__name__}")
        return False


def forget(url: str) -> bool:
    at = _address(url)
    with _lock:
        every = copy.deepcopy(_all())
        if at not in every:
            return True
        every.pop(at)
        try:
            _config().set(SETTING, every)
            return True
        except Exception:
            return False


def _clean(profile: Dict[str, Any]) -> Dict[str, Any]:
    out = {k: v for k, v in (profile or {}).items() if k != "models"}
    models = {}
    for name, setup in ((profile or {}).get("models") or {}).items():
        if not name:
            continue
        models[str(name)] = {k: v for k, v in (setup or {}).items() if k in MODEL_DEFAULTS}
    out["models"] = models
    out.setdefault("one_at_a_time", True)
    return out


def learn(url: str, **values: Any) -> None:
    """Something learned while asking (the route an untested address speaks,
    say). Kept in the stored profile when there is one, else in memory
    only: nothing is written for an address never tested."""
    at = _address(url)
    if not at:
        return
    if has(at):
        prof = get(at)
        prof.update(values)
        save(at, prof)
    else:
        with _lock:
            _memory.setdefault(at, {}).update(values)


def learn_model(url: str, name: str, **values: Any) -> None:
    """A model's setting learned while asking (a server that rejects the
    thinking switch): in its stored setup when there is one, else in
    memory."""
    at = _address(url)
    if not at:
        return
    values = {k: v for k, v in values.items() if k in MODEL_DEFAULTS}
    if has(at):
        prof = get(at)
        prof.setdefault("models", {}).setdefault(name or "", {}).update(values)
        save(at, prof)
    else:
        with _lock:
            _memory.setdefault(at, {}).setdefault("models", {}) \
                .setdefault(name or "", {}).update(values)


def reset_memory(answered_too: bool = False) -> None:
    """Forget what was learned without a Test (Settings saved; the box's
    OK). ``answered_too`` (tests) forgets when each server last answered."""
    with _lock:
        _memory.clear()
        if answered_too:
            _answered.clear()
            _last_written.clear()


# ── When it last answered ────────────────────────────────────────────

def _stamp(when: Optional[float] = None) -> str:
    return datetime.fromtimestamp(when if when is not None else time.time()) \
        .strftime("%Y-%m-%dT%H:%M")


def answered(url: str) -> None:
    """The server answered now. Kept in memory; written into its profile
    (when it has one) at most every ten minutes."""
    at = _address(url)
    now = _stamp()
    with _lock:
        _answered[at] = now
        due = time.monotonic() - _last_written.get(at, -1e9) >= ANSWERED_EVERY
        if due:
            _last_written[at] = time.monotonic()
    if due and has(at):
        prof = get(at)
        prof["last_answered"] = now
        save(at, prof)


def last_answered(url: str) -> str:
    """"last answered 28 Nov, 21:40", or "has not answered yet"."""
    at = _address(url)
    with _lock:
        when = _answered.get(at)
    when = when or (_all().get(at) or {}).get("last_answered") or ""
    if not when:
        return "has not answered yet"
    try:
        d = datetime.strptime(when, "%Y-%m-%dT%H:%M")
        return f"last answered {d.day} {d.strftime('%b')}, {d.strftime('%H:%M')}"
    except ValueError:
        return "has not answered yet"


# ── For the box ──────────────────────────────────────────────────────

def models_of(url: str) -> List[str]:
    prof = get(url)
    names = list(prof.get("listed") or [])
    for name in (prof.get("models") or {}):
        if name and name not in names:
            names.append(name)
    return names


def on_same_host(url: str, route: str) -> List[str]:
    """Other addresses on the same machine whose profile speaks ``route``
    (a /tasks address's completions neighbour, found by Test)."""
    from urllib.parse import urlsplit
    at = _address(url)
    host = urlsplit(at).hostname
    out = []
    for other, prof in _all().items():
        if other == at or not isinstance(prof, dict):
            continue
        if urlsplit(other).hostname == host and prof.get("route") == route:
            out.append(other)
    return out
