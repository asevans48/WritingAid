"""The per-reply model's structured features (piece T.2b).

sampling_controller.md, *The per-reply model, exactly*. For a context
``c`` (numbers known before a reply starts) and an action (a level for
each of the four settings), ``φ(c, a) = [c, u(c, a)]``.

* :func:`context` ``(obs_or_task) -> c``: :data:`CONTEXT_NAMES`, 14
  numbers: a constant 1; the task family (one-hot, ``knobs.TASKS``, 6);
  the kind of writing (written, spoken, article: 3); the engine (1 for
  the box, 0 for this computer); the log of the length asked for and of
  the prompt's tokens, each centred and scaled; the version's place when
  several are asked for (0 to 1). It reads an observation (T.1's
  ``OBS_LAYOUT``, unscaled, as the environment and the log give it), a
  dict of gauges by name, or a task (anything with ``task``,
  ``max_tokens``, ``prompt``, ``kind``); a task's context equals the one
  read from the observation the environment starts its episode with.
* :func:`action_part` ``(c, levels) -> u``: coded against **today's
  level of each setting** (``knobs.TODAY_LEVELS``), which is left out, so
  ``u`` is all zeros for today's settings and a zero weight means "no
  different from today". :data:`ACTION_NAMES`, 369 numbers: each
  setting's level one-hot without today's (4 + 3 + 3 + 3 = 13); those
  crossed with the task family (78); those times the scaled length
  asked for (13); temperature's 4 crossed with each other setting's 3
  (36); **and those 36 crossed with the task family (216)**. The last
  block is not in the brief's table (which had about 140): without it
  the model's intervals were not honest on the fake engine (80% of
  held-out gains within two spreads, against the brief's 85% to 99%),
  because two task families wanted temperature and the penalty together
  in opposite ways; with it, 92.5%, and the actions chosen did better.
  See the T.2b Outcome. **And (version 2, T.3) each setting's level
  times the prompt's length (13):** on the box's chat replies the
  boosted trees beat the linear model beyond their interval, and the
  pair they used most that version 1 lacked was the repetition penalty
  with the prompt's length. See the T.3 Outcome.
* :func:`phi`, :data:`ALL` (the 320 actions' level tuples, in
  ``itertools.product`` order), :func:`action_matrix` (all 320 ``u`` at
  once), :data:`NAMES`, :data:`DIM`, :data:`CONTEXT_DIM`,
  :data:`FEATURES_VERSION`, :func:`prior` (``Λ``: 0.01 on the context,
  1.0 on the action part).

NumPy only (and T.1's ``knobs`` and ``telemetry``): the app may import
it. No Qt, no Gymnasium, no model call.
"""

from __future__ import annotations

import itertools
import math
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np

from src.ai.sampling import knobs, telemetry

#: Raise when the meaning or order of any feature changes; a policy kept
#: for another version is refused (``policy.Policy.load`` gives ``Fixed``).
FEATURES_VERSION = 2               # 2 (T.3): each level × the prompt's length

#: The log of the length asked for (tokens) is centred here and divided
#: by the scale; so is the log of the prompt's tokens. Held to ±3.
LENGTH_CENTRE = math.log(300.0)
LENGTH_SCALE = 1.0
PROMPT_CENTRE = math.log(60.0)
PROMPT_SCALE = 1.5
CLIP = 3.0

#: ``Λ``: the context may explain what it likes; the settings must earn
#: their weights.
PRIOR_CONTEXT = 0.01
PRIOR_ACTION = 1.0

TASKS: Tuple[str, ...] = knobs.TASKS
KINDS: Tuple[str, ...] = telemetry.KINDS
TODAY: Tuple[int, ...] = knobs.TODAY_LEVELS

CONTEXT_NAMES: Tuple[str, ...] = (
    "const", *(f"task={t}" for t in TASKS), *(f"kind={k}" for k in KINDS),
    "engine=box", "log_length", "log_prompt", "version",
)
CONTEXT_DIM = len(CONTEXT_NAMES)                       # 14
_TASK0 = 1                                             # where the task one-hot starts
_LEN = CONTEXT_NAMES.index("log_length")
_PROMPT = CONTEXT_NAMES.index("log_prompt")


def _short(name: str) -> str:
    return {"temperature": "temp", "top_p": "top_p", "min_p": "min_p",
            "repetition_penalty": "rep"}[name]


def _level_text(i: int, lv: int) -> str:
    name = knobs.NAMES[i]
    v = knobs.LEVELS[name][lv]
    return f"{_short(name)}{v:+.2f}" if name == "temperature" else f"{_short(name)}{v:.2f}"


#: Each setting's levels other than today's: (setting index, level).
MAIN: Tuple[Tuple[int, int], ...] = tuple(
    (i, lv) for i, n in enumerate(knobs.SIZES) for lv in range(n) if lv != TODAY[i])
MAIN_DIM = len(MAIN)                                   # 13
_TEMP = [k for k, (i, _lv) in enumerate(MAIN) if i == 0]          # 4
_OTHER = [k for k, (i, _lv) in enumerate(MAIN) if i != 0]         # 9
PAIR_DIM = len(_TEMP) * len(_OTHER)                    # 36

MAIN_NAMES: Tuple[str, ...] = tuple(_level_text(i, lv) for i, lv in MAIN)
PAIR_NAMES: Tuple[str, ...] = tuple(f"{MAIN_NAMES[a]}×{MAIN_NAMES[b]}" for a in _TEMP
                                    for b in _OTHER)
ACTION_NAMES: Tuple[str, ...] = (
    *MAIN_NAMES,
    *(f"{m}×{t}" for t in TASKS for m in MAIN_NAMES),
    *(f"{m}×length" for m in MAIN_NAMES),
    *PAIR_NAMES,
    *(f"{p}×{t}" for t in TASKS for p in PAIR_NAMES),
    *(f"{m}×prompt" for m in MAIN_NAMES),
)
ACTION_DIM = len(ACTION_NAMES)                         # 369
NAMES: Tuple[str, ...] = CONTEXT_NAMES + ACTION_NAMES
DIM = len(NAMES)                                       # 383

#: The 320 actions, each a tuple of four levels.
ALL: Tuple[Tuple[int, ...], ...] = tuple(itertools.product(*[range(n) for n in knobs.SIZES]))
TODAY_INDEX = ALL.index(TODAY)
_ACTION_INDEX: Dict[Tuple[int, ...], int] = {a: k for k, a in enumerate(ALL)}


def index_of(levels: Sequence[int]) -> int:
    return _ACTION_INDEX[knobs.check_levels(levels)]


def _main_onehot(levels: Sequence[int]) -> np.ndarray:
    lv = knobs.check_levels(levels)
    m = np.zeros(MAIN_DIM)
    for k, (i, level) in enumerate(MAIN):
        if lv[i] == level:
            m[k] = 1.0
    return m


#: Precomputed for :func:`action_matrix`: the main one-hots and the
#: temperature pairs of all 320 actions.
_M = np.vstack([_main_onehot(a) for a in ALL])                    # (320, 13)
_P = (_M[:, _TEMP][:, :, None] * _M[:, _OTHER][:, None, :]).reshape(len(ALL), PAIR_DIM)


# ── the context ───────────────────────────────────────────────────────

def _clip(x: float) -> float:
    return float(min(CLIP, max(-CLIP, x)))


def _from_values(v: Mapping[str, float], engine: Optional[str] = None) -> np.ndarray:
    c = np.zeros(CONTEXT_DIM)
    c[0] = 1.0
    for j, t in enumerate(TASKS):
        c[_TASK0 + j] = 1.0 if float(v.get(f"task_{t}", 0.0)) > 0.5 else 0.0
    for j, k in enumerate(KINDS):
        c[_TASK0 + len(TASKS) + j] = 1.0 if float(v.get(f"kind_{k}", 0.0)) > 0.5 else 0.0
    box = float(v.get("engine_box", 0.0)) > 0.5 if engine is None else engine == "box"
    c[CONTEXT_NAMES.index("engine=box")] = 1.0 if box else 0.0
    # the gauges keep log1p(n) / 10 (telemetry.Telemetry.values)
    max_tokens = math.expm1(10.0 * float(v.get("log_max_tokens", 0.0)))
    prompt_tokens = math.expm1(10.0 * float(v.get("log_prompt_tokens", 0.0)))
    c[_LEN] = _clip((math.log1p(max(0.0, max_tokens)) - LENGTH_CENTRE) / LENGTH_SCALE)
    c[CONTEXT_NAMES.index("log_prompt")] = _clip(
        (math.log1p(max(0.0, prompt_tokens)) - PROMPT_CENTRE) / PROMPT_SCALE)
    c[CONTEXT_NAMES.index("version")] = float(min(1.0, max(0.0, float(v.get("version_index",
                                                                             0.0)))))
    return c


def context(obs_or_task: Any, *, engine: Optional[str] = None,
            version: Tuple[int, int] = (1, 1)) -> np.ndarray:
    """``c`` (:data:`CONTEXT_NAMES`) for an observation, a dict of gauges
    by ``OBS_LAYOUT`` name, or a task. ``engine`` ("box" or "mlx")
    overrides what the observation says, and names a task's engine (this
    computer when not given, as the fake engine reports); ``version`` is a
    task's (which, of how many)."""
    x = obs_or_task
    if isinstance(x, Mapping):
        if "log_max_tokens" in x or any(str(k).startswith("task_") for k in x):
            return _from_values(x, engine)
        if isinstance(x.get("obs"), (list, tuple, np.ndarray)):      # a log row
            return context(x["obs"], engine=engine)
        x = _TaskLike(x)
    if isinstance(x, (list, tuple, np.ndarray)):
        arr = np.asarray(x, dtype=float).ravel()
        if arr.size != telemetry.OBS_DIM:
            raise ValueError(f"an observation has {telemetry.OBS_DIM} numbers, not {arr.size}")
        return _from_values({n: float(arr[i]) for i, n in enumerate(telemetry.OBS_LAYOUT)},
                            engine)
    # a task: read through the same gauges the environment starts with
    g = telemetry.Telemetry(
        knobs.task_name(x) or "chat", max_tokens=int(getattr(x, "max_tokens", 0) or 0),
        prompt=str(getattr(x, "prompt", "") or ""), kind=str(getattr(x, "kind", "written")
                                                              or "written"),
        engine=engine or "mlx", version=tuple(getattr(x, "version", None) or version))
    return _from_values(g.values(), engine or "mlx")


class _TaskLike:
    def __init__(self, d: Mapping[str, Any]):
        self.task = str(d.get("task") or "chat")
        self.max_tokens = int(d.get("max_tokens") or d.get("length") or 0)
        self.prompt = str(d.get("prompt") or "")
        self.kind = str(d.get("kind") or "written")
        self.version = tuple(d.get("version") or (1, 1))


def task_of(c: Sequence[float]) -> Optional[str]:
    """The task family a context is for, or None (none, or not a prose task)."""
    c = np.asarray(c, dtype=float)
    hot = c[_TASK0:_TASK0 + len(TASKS)]
    if hot.max(initial=0.0) < 0.5:
        return None
    return TASKS[int(np.argmax(hot))]


# ── the action part ───────────────────────────────────────────────────

def action_part(c: Sequence[float], levels: Sequence[int]) -> np.ndarray:
    """``u`` for one action: all zeros for today's settings."""
    c = np.asarray(c, dtype=float)
    m = _main_onehot(levels)
    task = c[_TASK0:_TASK0 + len(TASKS)]
    pair = (m[_TEMP][:, None] * m[_OTHER][None, :]).ravel()
    return np.concatenate([m, np.outer(task, m).ravel(), m * c[_LEN], pair,
                           np.outer(task, pair).ravel(), m * c[_PROMPT]])


def action_matrix(c: Sequence[float]) -> np.ndarray:
    """All 320 ``u`` at once, in :data:`ALL`'s order: (320, 369)."""
    c = np.asarray(c, dtype=float)
    task = c[_TASK0:_TASK0 + len(TASKS)]
    cross = (_M[:, None, :] * task[None, :, None]).reshape(len(ALL), len(TASKS) * MAIN_DIM)
    pair_cross = (_P[:, None, :] * task[None, :, None]).reshape(len(ALL), len(TASKS) * PAIR_DIM)
    return np.hstack([_M, cross, _M * c[_LEN], _P, pair_cross, _M * c[_PROMPT]])


def phi(c: Sequence[float], levels: Sequence[int]) -> np.ndarray:
    """``[c, u]``, :data:`DIM` numbers."""
    c = np.asarray(c, dtype=float)
    return np.concatenate([c, action_part(c, levels)])


def prior() -> np.ndarray:
    """``Λ``'s diagonal: :data:`PRIOR_CONTEXT` on the context,
    :data:`PRIOR_ACTION` on the action part."""
    return np.concatenate([np.full(CONTEXT_DIM, PRIOR_CONTEXT), np.full(ACTION_DIM, PRIOR_ACTION)])


def neighbours(levels: Sequence[int]) -> List[Tuple[int, ...]]:
    """The actions one level away in one setting, on the grid."""
    lv = knobs.check_levels(levels)
    out: List[Tuple[int, ...]] = []
    for i, n in enumerate(knobs.SIZES):
        for step in (-1, 1):
            x = lv[i] + step
            if 0 <= x < n:
                out.append(lv[:i] + (x,) + lv[i + 1:])
    return out


def describe(levels: Sequence[int]) -> str:
    """The four levels in words, for reports: "today" when they are."""
    lv = knobs.check_levels(levels)
    if lv == TODAY:
        return "today"
    return ", ".join(_level_text(i, x) for i, x in enumerate(lv) if x != TODAY[i])


__all__ = ["FEATURES_VERSION", "CONTEXT_NAMES", "ACTION_NAMES", "NAMES", "CONTEXT_DIM",
           "ACTION_DIM", "DIM", "ALL", "TODAY", "TODAY_INDEX", "context", "action_part",
           "action_matrix", "phi", "prior", "neighbours", "describe", "task_of", "index_of"]
