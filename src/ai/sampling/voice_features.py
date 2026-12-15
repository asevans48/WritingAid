"""The per-reply features for the two families that ask for a voice (piece T.6).

sampling_controller.md, *Voice as a goal*. The families are
``knobs.VOICE_TASKS``: ``spoken`` (spoken as a character: the interview)
and ``voiced`` (written in the writer's voice). They have a features set
of their own, beside ``features`` (version 2, the six families T.3
learned on), so that the shipped policies and every log line stay
readable: ``features.TASKS`` is also the observation's task one-hot, and
adding a family there would change both.

* :func:`context` ``(task, measures=…) -> c``: :data:`CONTEXT_NAMES`, 19
  numbers: a constant 1; the family (spoken, voiced); the kind of writing
  (3); the engine (1 for the box); the log of the length asked for and of
  the prompt, each centred and scaled exactly as ``features`` does; the
  version's place; **the target voice's eight measures**
  (``voice_fit.MEASURES``, each centred and scaled by :data:`SCALE`, held
  to ±3; all zero when the task has no voice) and a flag that a voice was
  given.
* :func:`action_part` ``(c, levels) -> u``: coded against today's levels
  as ``features`` does, so ``u`` is zero for today's settings:
  each setting's level one-hot without today's (13); those × the family
  (26); those × the length (13); those × the prompt's length (13);
  temperature's levels × each other setting's (36) and those × the family
  (72); **and the 13 levels × three of the voice's measures** (words a
  line, their spread, word rarity: :data:`CROSSED`): 39 numbers, so the
  model can learn "for a clipped voice, tighter". 212 in all.
* :func:`phi`, :func:`action_matrix`, :func:`prior`, :func:`task_of`,
  and the names ``Model`` reads (``ALL``, ``TODAY_INDEX``, ``index_of``,
  ``neighbours``, ``describe``), the same as ``features``'.
* :func:`context_of_row`: a logged line's context (its observation and its
  ``voice`` field), for a learner reading the log after a restart.

NumPy only (and ``features``, ``knobs``): the app may import it. No Qt,
no Gymnasium, no model call.
"""

from __future__ import annotations

import math
from typing import Any, Dict, Mapping, Optional, Sequence, Tuple

import numpy as np

from src.ai.sampling import features, knobs

#: Raise when the meaning or order of any feature here changes.
FEATURES_VERSION = 1
#: Kept in a policy file so ``policy.Policy.load`` knows which set it is.
SET = "voice"

TASKS: Tuple[str, ...] = knobs.VOICE_TASKS
KINDS: Tuple[str, ...] = features.KINDS
TODAY: Tuple[int, ...] = features.TODAY

#: The eight measures, as ``voice_fit.MEASURES`` orders them, with a
#: centre and a scale for each (about the middle and the spread of the
#: invented cast's and writers' voices; held to ±3 after).
MEASURES: Tuple[str, ...] = ("words_per_line", "contractions_per_100", "question_pct",
                             "exclaim_pct", "formal_per_100", "profanity_per_100",
                             "words_per_line_spread", "rare_words_pct")
CENTRE: Tuple[float, ...] = (10.0, 4.0, 10.0, 8.0, 1.0, 0.3, 3.0, 10.0)
SCALE: Tuple[float, ...] = (8.0, 6.0, 25.0, 20.0, 2.5, 1.0, 3.0, 5.0)
CLIP = 3.0
#: The three crossed with the settings' levels (the brief: words a line,
#: their spread, word rarity).
CROSSED: Tuple[str, ...] = ("words_per_line", "words_per_line_spread", "rare_words_pct")

CONTEXT_NAMES: Tuple[str, ...] = (
    "const", *(f"task={t}" for t in TASKS), *(f"kind={k}" for k in KINDS),
    "engine=box", "log_length", "log_prompt", "version",
    *(f"voice:{m}" for m in MEASURES), "has_voice",
)
CONTEXT_DIM = len(CONTEXT_NAMES)                        # 19
_TASK0 = 1
_LEN = CONTEXT_NAMES.index("log_length")
_PROMPT = CONTEXT_NAMES.index("log_prompt")
_VOICE0 = CONTEXT_NAMES.index(f"voice:{MEASURES[0]}")
_CROSS = [CONTEXT_NAMES.index(f"voice:{m}") for m in CROSSED]

MAIN_NAMES = features.MAIN_NAMES
PAIR_NAMES = features.PAIR_NAMES
MAIN_DIM = features.MAIN_DIM
PAIR_DIM = features.PAIR_DIM
ACTION_NAMES: Tuple[str, ...] = (
    *MAIN_NAMES,
    *(f"{m}×{t}" for t in TASKS for m in MAIN_NAMES),
    *(f"{m}×length" for m in MAIN_NAMES),
    *(f"{m}×prompt" for m in MAIN_NAMES),
    *PAIR_NAMES,
    *(f"{p}×{t}" for t in TASKS for p in PAIR_NAMES),
    *(f"{m}×{v}" for v in CROSSED for m in MAIN_NAMES),
)
ACTION_DIM = len(ACTION_NAMES)                          # 212
NAMES: Tuple[str, ...] = CONTEXT_NAMES + ACTION_NAMES
DIM = len(NAMES)                                        # 231

ALL = features.ALL
TODAY_INDEX = features.TODAY_INDEX
index_of = features.index_of
neighbours = features.neighbours
describe = features.describe
_M = features._M
_P = features._P

PRIOR_CONTEXT = features.PRIOR_CONTEXT
PRIOR_ACTION = features.PRIOR_ACTION


# ── the context ───────────────────────────────────────────────────────

def scaled(measures: Any) -> Optional[np.ndarray]:
    """The eight measures (a dict by name, or a list in order) scaled and
    held to ±3; None when there are none."""
    if measures is None:
        return None
    if isinstance(measures, Mapping):
        if not measures:
            return None
        vals = [measures.get(m) for m in MEASURES]
    else:
        vals = list(measures)
        if len(vals) != len(MEASURES):
            return None
    out = np.zeros(len(MEASURES))
    for i, v in enumerate(vals):
        try:
            x = float(v)
        except (TypeError, ValueError):
            x = CENTRE[i]
        if not math.isfinite(x):
            x = CENTRE[i]
        out[i] = min(CLIP, max(-CLIP, (x - CENTRE[i]) / SCALE[i]))
    return out


def _put_voice(c: np.ndarray, task: str, measures: Any) -> np.ndarray:
    for j, t in enumerate(TASKS):
        c[_TASK0 + j] = 1.0 if t == task else 0.0
    v = scaled(measures)
    if v is not None:
        c[_VOICE0:_VOICE0 + len(MEASURES)] = v
        c[CONTEXT_NAMES.index("has_voice")] = 1.0
    return c


def _base(base_c: np.ndarray) -> np.ndarray:
    """``features``' context (any family) to this set's, without the voice."""
    c = np.zeros(CONTEXT_DIM)
    c[0] = 1.0
    for name in ("engine=box", "log_length", "log_prompt", "version",
                 *(f"kind={k}" for k in KINDS)):
        c[CONTEXT_NAMES.index(name)] = float(base_c[features.CONTEXT_NAMES.index(name)])
    return c


def context(task: Any, *, measures: Any = None, engine: Optional[str] = None,
            max_tokens: int = 0, prompt: str = "", kind: str = "spoken",
            version: Tuple[int, int] = (1, 1)) -> np.ndarray:
    """``c`` for a request of ``task`` (spoken or voiced) for a voice with
    ``measures`` (``voice_fit.as_dict`` or a list of eight; None: no
    voice). The length and the prompt are read as ``features`` reads them."""
    name = knobs.task_name(task)
    base = features.context({"task": "chat", "max_tokens": int(max_tokens or 0),
                             "prompt": str(prompt or ""), "kind": str(kind or "spoken"),
                             "version": tuple(version or (1, 1))}, engine=engine or "mlx")
    return _put_voice(_base(base), name, measures)


def context_of_row(row: Mapping[str, Any]) -> np.ndarray:
    """A logged line's context: its observation (kind, engine, lengths)
    and its ``voice`` field's measures."""
    engine = row.get("engine") if row.get("engine") in ("box", "mlx") else None
    base = features.context(row["obs"], engine=engine)
    voice = row.get("voice") if isinstance(row.get("voice"), Mapping) else {}
    return _put_voice(_base(base), str(row.get("task") or ""), voice.get("measures"))


def task_of(c: Sequence[float]) -> Optional[str]:
    c = np.asarray(c, dtype=float)
    hot = c[_TASK0:_TASK0 + len(TASKS)]
    if hot.max(initial=0.0) < 0.5:
        return None
    return TASKS[int(np.argmax(hot))]


# ── the action part ───────────────────────────────────────────────────

def action_part(c: Sequence[float], levels: Sequence[int]) -> np.ndarray:
    """``u`` for one action: all zeros for today's settings."""
    c = np.asarray(c, dtype=float)
    m = features._main_onehot(levels)
    task = c[_TASK0:_TASK0 + len(TASKS)]
    pair = (m[features._TEMP][:, None] * m[features._OTHER][None, :]).ravel()
    voice = c[_CROSS]
    return np.concatenate([m, np.outer(task, m).ravel(), m * c[_LEN], m * c[_PROMPT], pair,
                           np.outer(task, pair).ravel(), np.outer(voice, m).ravel()])


def action_matrix(c: Sequence[float]) -> np.ndarray:
    """All 320 ``u`` at once, in :data:`ALL`'s order: (320, 212)."""
    c = np.asarray(c, dtype=float)
    n = len(ALL)
    task = c[_TASK0:_TASK0 + len(TASKS)]
    cross = (_M[:, None, :] * task[None, :, None]).reshape(n, len(TASKS) * MAIN_DIM)
    pair_cross = (_P[:, None, :] * task[None, :, None]).reshape(n, len(TASKS) * PAIR_DIM)
    voice = c[_CROSS]
    vcross = (_M[:, None, :] * voice[None, :, None]).reshape(n, len(CROSSED) * MAIN_DIM)
    return np.hstack([_M, cross, _M * c[_LEN], _M * c[_PROMPT], _P, pair_cross, vcross])


def phi(c: Sequence[float], levels: Sequence[int]) -> np.ndarray:
    c = np.asarray(c, dtype=float)
    return np.concatenate([c, action_part(c, levels)])


def prior() -> np.ndarray:
    return np.concatenate([np.full(CONTEXT_DIM, PRIOR_CONTEXT), np.full(ACTION_DIM, PRIOR_ACTION)])


def standard_context(task: str, measures: Any = None, engine: str = "box") -> np.ndarray:
    """A usual request of ``task`` for the report (the interview's 250
    tokens; a voiced beat's 1,400)."""
    if task == "spoken":
        return context(task, measures=measures, engine=engine, max_tokens=250,
                       prompt="What do you want most?", kind="spoken")
    return context(task, measures=measures, engine=engine, max_tokens=1400,
                   prompt=" ".join(["word"] * 900), kind="written")


__all__ = ["FEATURES_VERSION", "SET", "CONTEXT_NAMES", "ACTION_NAMES", "NAMES", "CONTEXT_DIM",
           "ACTION_DIM", "DIM", "ALL", "TODAY", "TODAY_INDEX", "context", "context_of_row",
           "action_part", "action_matrix", "phi", "prior", "task_of", "index_of",
           "neighbours", "describe", "scaled", "MEASURES", "CROSSED"]
