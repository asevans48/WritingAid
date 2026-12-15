"""The four settings, their grid, and the limiter (piece T.1).

* :class:`Settings`: temperature, ``top_p``, ``min_p`` and
  ``repetition_penalty``. :meth:`Settings.sampling` gives the fields to
  send beside the temperature, and leaves out every one at its unset
  value (``top_p`` 1.0, ``min_p`` 0, ``repetition_penalty`` 1.0), so
  *today*'s settings send nothing extra: the request is byte for byte the
  one the app sent before.
* :data:`LEVELS`: the grid for prose tasks. The temperature's levels are
  steps from the task's own temperature, held in ``[0.3, 1.3]``; level 2
  is the task's own temperature exactly.
* :data:`TASKS` (the six task families, the chat first), T.6's
  :data:`VOICE_TASKS` and :data:`ALL_TASKS`, and
  :func:`family` ("prose" or "exact": the controller is off for an exact
  task and its fixed settings stand).
* :func:`today` (the task's fixed settings as a point on the grid),
  :func:`settings_of` (levels to values).
* :class:`Limiter`: the first segment takes the target as asked; after
  it each setting moves at most one level a segment, and a setting that
  has just moved holds for the next (a dwell of one).

No Qt, no model call.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

NAMES: Tuple[str, ...] = ("temperature", "top_p", "min_p", "repetition_penalty")

#: The envelope for prose tasks (sampling_controller.md, *The action*).
LEVELS: Dict[str, Tuple[float, ...]] = {
    "temperature": (-0.30, -0.15, 0.00, +0.15, +0.30),   # from the task's own
    "top_p": (0.80, 0.90, 0.95, 1.00),
    "min_p": (0.00, 0.02, 0.05, 0.10),
    "repetition_penalty": (1.00, 1.05, 1.10, 1.18),
}
SIZES: Tuple[int, ...] = tuple(len(LEVELS[n]) for n in NAMES)      # (5, 4, 4, 4)
TEMPERATURE_RANGE = (0.3, 1.3)

#: Where an unset field leaves each setting; *today* is these, at the
#: task's own temperature.
UNSET = {"top_p": 1.0, "min_p": 0.0, "repetition_penalty": 1.0}
TODAY_LEVELS: Tuple[int, ...] = (2, 3, 0, 0)

#: The six task families, the chat's prose reply first (the writer, 11 Dec).
TASKS: Tuple[str, ...] = ("chat", "beat", "rephrase", "revise", "script", "article")

#: T.6: the two families that ask for a voice: ``spoken`` (spoken as a
#: character: the interview) and ``voiced`` (written in the writer's
#: voice). They are kept out of :data:`TASKS`, which is also the
#: observation's task one-hot (``telemetry.OBS_LAYOUT``) and the per-reply
#: features' (``features``, version 2): adding them there would make every
#: log line and shipped policy unreadable. Their own features are
#: ``voice_features`` (with the target voice's measures).
VOICE_TASKS: Tuple[str, ...] = ("spoken", "voiced")

#: Every prose family, the chat first (the controller, the per-model row
#: and the shadow report read this).
ALL_TASKS: Tuple[str, ...] = TASKS + VOICE_TASKS

#: A task not named here is of the exact family (a critique's reading,
#: anything parsed, a tool call, a yes or no): the controller is off.
FAMILY_OF: Dict[str, str] = {t: "prose" for t in ALL_TASKS}


def family(task: Any) -> str:
    return FAMILY_OF.get(task_name(task), "exact")


def task_name(task: Any) -> str:
    """A task given as its name or as an object with ``.task`` or ``.name``."""
    if isinstance(task, str):
        return task
    for attr in ("task", "name"):
        v = getattr(task, attr, None)
        if isinstance(v, str) and v:
            return v
    return ""


@dataclass(frozen=True)
class Settings:
    temperature: float
    top_p: float = 1.0
    min_p: float = 0.0
    repetition_penalty: float = 1.0

    def sampling(self) -> Dict[str, float]:
        """The fields to set in ``LLMClient.sampling``: only those that
        differ from an unset field's value."""
        out: Dict[str, float] = {}
        if self.top_p < 1.0:
            out["top_p"] = self.top_p
        if self.min_p > 0.0:
            out["min_p"] = self.min_p
        if self.repetition_penalty != 1.0:
            out["repetition_penalty"] = self.repetition_penalty
        return out

    def as_dict(self) -> Dict[str, float]:
        return {"temperature": self.temperature, "top_p": self.top_p, "min_p": self.min_p,
                "repetition_penalty": self.repetition_penalty}


@dataclass(frozen=True)
class Point:
    """*Today* for one task and model: its levels and the temperature the
    temperature's levels step from."""
    levels: Tuple[int, ...]
    base_temperature: float

    @property
    def settings(self) -> Settings:
        return settings_of(self.levels, self.base_temperature)


def check_levels(levels: Sequence[int]) -> Tuple[int, ...]:
    out = tuple(int(x) for x in levels)
    if len(out) != len(NAMES) or any(not 0 <= x < n for x, n in zip(out, SIZES)):
        raise ValueError(f"levels {levels!r} are not on the grid {SIZES}")
    return out


def settings_of(levels: Sequence[int], base_temperature: float = 0.7) -> Settings:
    """The values for ``levels``. Level 2 of the temperature is the base
    exactly (never clamped: *today* must be the request the app sends);
    the other levels are held in :data:`TEMPERATURE_RANGE`."""
    lv = check_levels(levels)
    base = float(base_temperature)
    step = LEVELS["temperature"][lv[0]]
    temp = base if step == 0 else min(max(base + step, TEMPERATURE_RANGE[0]),
                                      TEMPERATURE_RANGE[1])
    return Settings(temperature=round(temp, 4), top_p=LEVELS["top_p"][lv[1]],
                    min_p=LEVELS["min_p"][lv[2]],
                    repetition_penalty=LEVELS["repetition_penalty"][lv[3]])


def today(task: Any, model: str = "", temperature: Optional[float] = None) -> Point:
    """The task's fixed settings as a point on the grid: its own
    temperature (``temperature``, or :data:`TASK_TEMPERATURE`'s) and the
    other three where an unset field leaves them. ``model`` is kept for
    when a model's fixed settings differ; today none do."""
    base = TASK_TEMPERATURE.get(task_name(task), 0.7) if temperature is None else temperature
    return Point(TODAY_LEVELS, float(base))


#: Each task's own temperature where it is fixed in code (the chat's comes
#: from Settings, default 0.7; the passage's rephrase sends 0.6).
TASK_TEMPERATURE: Dict[str, float] = {"chat": 0.7, "beat": 0.7, "rephrase": 0.6,
                                      "revise": 0.6, "script": 0.7, "article": 0.7,
                                      "spoken": 0.8, "voiced": 0.7}   # T.6: the interview's 0.8


class Limiter:
    """What is applied, given what was asked (sampling_controller.md,
    *Against oscillation*)."""

    def __init__(self, start: Sequence[int] = TODAY_LEVELS):
        self._start = check_levels(start)
        self.reset()

    def reset(self, start: Optional[Sequence[int]] = None) -> None:
        if start is not None:
            self._start = check_levels(start)
        self.current: Tuple[int, ...] = self._start
        self.moved_last: Tuple[bool, ...] = (False,) * len(NAMES)
        self.dwell: Tuple[int, ...] = (0,) * len(NAMES)
        self.segments = 0

    def apply(self, target: Sequence[int], first: Optional[bool] = None
              ) -> Tuple[Tuple[int, ...], Tuple[int, ...]]:
        """``(applied, moves)``. ``first`` defaults to "no segment yet":
        the target is applied as asked and no move is counted (nothing
        has been written). After that each setting steps at most one
        level towards its target, unless it moved in the segment before."""
        want = check_levels(target)
        first = self.segments == 0 if first is None else first
        self._before = (self.current, self.dwell)
        if first:
            applied = want
            moves: Tuple[int, ...] = (0,) * len(NAMES)
            moved = (False,) * len(NAMES)
        else:
            out: List[int] = []
            mv: List[int] = []
            for cur, tgt, held in zip(self.current, want, self.moved_last):
                step = 0 if held else (1 if tgt > cur else -1 if tgt < cur else 0)
                out.append(cur + step)
                mv.append(step)
            applied, moves = tuple(out), tuple(mv)
            moved = tuple(m != 0 for m in moves)
        self.dwell = tuple(0 if m else d + 1 for m, d in zip(moved, self.dwell))
        self.current, self.moved_last = applied, moved
        self.segments += 1
        return applied, moves

    def override(self, applied: Sequence[int]) -> Tuple[int, ...]:
        """Replace what :meth:`apply` just applied (T.2: the shield raised
        two settings itself). The moves are counted again from the levels
        before this segment, and so are the dwells; returns the moves."""
        lv = check_levels(applied)
        before, dwell = getattr(self, "_before", (self.current, self.dwell))
        moves = tuple(a - b for a, b in zip(lv, before))
        moved = tuple(m != 0 for m in moves)
        self.dwell = tuple(0 if m else d + 1 for m, d in zip(moved, dwell))
        self.current, self.moved_last = lv, moved
        return moves
