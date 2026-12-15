"""The transition log every later stage learns from (piece T.1).

One JSON line a step, in the app's own data folder beside the ratings
(``~/.creativeos/sampling_log.jsonl``), never inside or beside a project;
a scratch file in tests (``tests/conftest.py``)::

    {"v": 1, "episode", "generation", "step", "when", "engine", "model",
     "task", "family", "obs_version", "obs", "gauges", "target", "applied",
     "propensity", "policy", "shielded", "reward", "reward_parts",
     "next_obs", "terminated", "truncated", "verdict", "human", "set",
     "version"}

**No text:** numbers, levels, and the names of tasks, models, engines and
policies only (:func:`write` refuses a line holding a string with a space
in it or longer than :data:`MAX_STRING`, and any key it does not know).

* :func:`ENABLED`: whether the log may be written at all: the writer's
  tick, *Tune the model's settings from my use* (``switches.tuning_on``,
  T.1b), off until ticked; a test may force it (``_FORCED``).
* :func:`may_log`: ``ENABLED`` and the project allows it: never for a
  project that keeps its ratings to itself (``ratings_privacy``) or is
  kept on the writer's own machines (``own_machines.kept``). A project
  whose switches cannot be read is not logged.
* :func:`write`, :func:`read`, :func:`join_human` (a later answer, its
  own line, tied by the generation's id), :func:`signal` (T.1b: what the
  writer did next, by name only, joined as ``signals``). Appended under a lock (a
  thread lock and, where the system has one, a file lock); a line that
  cannot be read is skipped and counted, never fatal. A folder that
  cannot be written loses the line, never the generation.

No Qt.
"""

from __future__ import annotations

import json
import math
import os
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

V = 1
LOG_NAME = "sampling_log.jsonl"
MAX_STRING = 80

#: Set by tests only: ``None`` means the writer's tick decides (T.1b).
_FORCED: Optional[bool] = None

STEP_KEYS = frozenset({
    "v", "episode", "generation", "step", "when", "engine", "model", "task", "family",
    "obs_version", "obs", "gauges", "target", "applied", "propensity", "policy", "shielded",
    "reward", "reward_parts", "next_obs", "terminated", "truncated", "verdict", "human",
    "set", "version", "today", "temperature",
    "controller",                         # T.5: shadow or on, why today, what it would have used
    "voice",                              # T.6: the voice's eight measures, the fit, the copied share
})
HUMAN_KEYS = frozenset({"v", "generation", "when", "human"})
SIGNAL_KEYS = frozenset({"v", "generation", "when", "signal"})

#: What the chat tells with no question (T.1b), logged by name only;
#: what each is worth is set later (T.2's ``RewardConfig``).
SIGNALS = frozenset({"asked_again", "go_on", "put_in", "said_shorter", "said_longer",
                     "said_again", "said_no"})

#: What an answer is worth (sampling_controller.md, *Feedback questions*
#: and *The reward*). Each keeps its name as a label.
WORTH: Dict[str, float] = {"good": 1.0, "flat": -0.5, "rambling": -0.5, "repeats": -0.5,
                           "off_point": -0.5, "chosen": 1.0, "accepted": 1.0,
                           "discarded": -0.5, "not_right": -0.5,
                           "like": 1.0, "unlike": -0.5}          # T.6: Did that sound like them?

_lock = threading.Lock()


def ENABLED() -> bool:                                       # noqa: N802 (the design's name)
    """The writer's tick, *Tune the model's settings from my use* (T.1b),
    unless a test has forced it."""
    if _FORCED is not None:
        return bool(_FORCED)
    from src.ai.sampling import switches
    return switches.tuning_on()


def log_path() -> Path:
    """The app's own data folder, beside the ratings; never a project's."""
    return Path.home() / ".creativeos" / LOG_NAME


def _private(project: Any) -> bool:
    if project is None:
        return False
    try:
        from src.data import ratings_privacy
        if ratings_privacy.is_private(project):
            return True
        from src.ai import own_machines
        if getattr(project, "project_path", "") and own_machines.kept(project):
            return True
    except Exception:                                        # noqa: BLE001
        return True                                          # unreadable: not logged
    return False


def may_log(project: Any = None) -> bool:
    return ENABLED() and not _private(project)


def new_id() -> str:
    return uuid.uuid4().hex[:16]


# ── no text ────────────────────────────────────────────────────────────

def _clean(value: Any, where: str) -> Any:
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, (int,)):
        return value
    if isinstance(value, float):
        return round(value, 6) if math.isfinite(value) else None
    if isinstance(value, str):
        if len(value) > MAX_STRING or any(c.isspace() for c in value):
            raise ValueError(f"text is never logged ({where})")
        return value
    if isinstance(value, dict):
        return {str(k)[:MAX_STRING]: _clean(v, f"{where}.{k}") for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(v, where) for v in value]
    try:                                                     # numpy numbers and arrays
        import numpy as np
        if isinstance(value, np.ndarray):
            return [_clean(float(v), where) for v in value.ravel().tolist()]
        if isinstance(value, np.generic):
            return _clean(value.item(), where)
    except Exception:                                        # noqa: BLE001
        pass
    raise ValueError(f"{type(value).__name__} is not logged ({where})")


def _append(record: Dict[str, Any], path: Optional[Path] = None) -> bool:
    path = Path(path) if path is not None else log_path()
    try:
        line = json.dumps(record, sort_keys=True, ensure_ascii=False)
        with _lock:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "a", encoding="utf-8") as f:
                try:
                    import fcntl
                    fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                except Exception:                            # noqa: BLE001
                    pass
                f.write(line + "\n")
                f.flush()
                os.fsync(f.fileno())
        return True
    except Exception as e:                                   # noqa: BLE001
        print(f"[sampling log] could not write the log: {type(e).__name__}")
        return False


def write(transition: Dict[str, Any], project: Any = None, *,
          path: Optional[Path] = None) -> bool:
    """Append one step. Returns whether it was written: never while
    :func:`ENABLED` is false or for a project that may not be logged, and
    never a line holding text (refused, said once in the console).

    ``path`` (T.2) is a script's own file of invented runs: it is written
    whatever the writer's tick says, never for a private project, and the
    no-text rule holds there too. The app's own log is never given here."""
    if not isinstance(transition, dict):
        return False
    own = path is not None and Path(path).resolve() != log_path().resolve()
    if own:
        if _private(project):
            return False
    elif not may_log(project):
        return False
    unknown = set(transition) - STEP_KEYS
    if unknown:
        print(f"[sampling log] refused a line with unknown fields: {sorted(unknown)}")
        return False
    try:
        record = _clean(dict(transition), "step")
    except ValueError as e:
        print(f"[sampling log] refused a line: {e}")
        return False
    record["v"] = V
    record.setdefault("when", round(time.time(), 3))
    record.setdefault("human", None)
    return _append(record, Path(path) if own else None)


def join_human(generation_id: str, answer: Any, project: Any = None) -> bool:
    """The writer's later answer to a logged generation: a name from
    :data:`WORTH` (kept as its label) or ``{"label", "worth"}``. Its own
    line; :func:`read` joins it to the generation's steps."""
    if not may_log(project) or not isinstance(generation_id, str) or not generation_id:
        return False
    if isinstance(answer, str):
        if answer not in WORTH:
            return False
        human = {"label": answer, "worth": WORTH[answer]}
    elif isinstance(answer, dict):
        label = str(answer.get("label") or "")
        worth = answer.get("worth", WORTH.get(label))
        if not isinstance(worth, (int, float)) or not math.isfinite(float(worth)):
            return False
        human = {"label": label, "worth": float(worth)}
        if "rewrote" in answer and isinstance(answer["rewrote"], (int, float)):
            human["rewrote"] = float(answer["rewrote"])
        if isinstance(answer.get("where"), str) and answer["where"]:   # T.1c: "looked_over"
            human["where"] = answer["where"]
        if answer.get("all_fine") is True:                 # T.1c: These were all fine
            human["all_fine"] = True
    else:
        return False
    try:
        record = _clean({"generation": generation_id, "human": human}, "human")
    except ValueError as e:
        print(f"[sampling log] refused an answer: {e}")
        return False
    record["v"] = V
    record["when"] = round(time.time(), 3)
    ok = _append(record)
    if ok:                                                   # T.5: to the app's learner, once
        try:
            from src.ai.sampling import controller
            controller.heard(generation_id, human)
        except Exception:                                    # noqa: BLE001
            pass
    return ok


def signal(generation_id: str, name: str, project: Any = None) -> bool:
    """A weak signal on a logged generation (T.1b), by name only: one of
    :data:`SIGNALS`. Its own line; :func:`read` joins it as ``signals``."""
    if not may_log(project) or not isinstance(generation_id, str) or not generation_id:
        return False
    if name not in SIGNALS:
        return False
    try:
        record = _clean({"generation": generation_id, "signal": name}, "signal")
    except ValueError as e:
        print(f"[sampling log] refused a signal: {e}")
        return False
    record["v"] = V
    record["when"] = round(time.time(), 3)
    ok = _append(record)
    if ok:                                                   # T.5: to the app's learner, once
        try:
            from src.ai.sampling import controller
            controller.heard(generation_id, signal=name)
        except Exception:                                    # noqa: BLE001
            pass
    return ok


@dataclass
class LogRead:
    steps: List[Dict[str, Any]] = field(default_factory=list)
    skipped: int = 0                  # lines that could not be read
    answers: int = 0                  # human answers joined

    def __iter__(self):
        return iter(self.steps)

    def __len__(self) -> int:
        return len(self.steps)


def read(task: Optional[str] = None, model: Optional[str] = None,
         engine: Optional[str] = None, path: Optional[Path] = None) -> LogRead:
    """Every step (of a task, model or engine when named), each with the
    latest human answer to its generation joined in. The file is never
    changed here."""
    out = LogRead()
    try:
        text = (path or log_path()).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return out
    answers: Dict[str, Any] = {}
    signals: Dict[str, List[str]] = {}
    for raw in text.splitlines():
        raw = raw.strip()
        if not raw:
            continue
        try:
            row = json.loads(raw)
        except ValueError:
            out.skipped += 1
            continue
        if not isinstance(row, dict) or row.get("v") != V:
            out.skipped += 1
            continue
        if set(row) <= HUMAN_KEYS and "human" in row and "step" not in row:
            if isinstance(row.get("generation"), str):
                answers[row["generation"]] = row.get("human")
            continue
        if set(row) <= SIGNAL_KEYS and "signal" in row and "step" not in row:   # T.1b
            if isinstance(row.get("generation"), str) and row.get("signal") in SIGNALS:
                got = signals.setdefault(row["generation"], [])
                if row["signal"] not in got:
                    got.append(row["signal"])
            continue
        if task is not None and row.get("task") != task:
            continue
        if model is not None and row.get("model") != model:
            continue
        if engine is not None and row.get("engine") != engine:
            continue
        out.steps.append(row)
    for row in out.steps:
        got = answers.get(row.get("generation"))
        if got is not None:
            row["human"] = got
            out.answers += 1
        if row.get("generation") in signals:
            row["signals"] = list(signals[row["generation"]])
    return out


def forget() -> bool:
    """Delete the log (T.1b's *Delete what was learned…*, asked first by
    the screen). True when it is gone."""
    path = log_path()
    with _lock:
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        except OSError as e:
            print(f"[sampling log] could not delete the log: {type(e).__name__}")
            return False
    return not path.exists()
