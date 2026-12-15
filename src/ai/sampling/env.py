"""The sampling environment (piece T.2): a Gymnasium ``Env``.

**The only module that imports Gymnasium, and nothing the app imports
may import it** (a test hides Gymnasium and imports the app's modules).
Gymnasium is a development dependency, in ``requirements-dev.txt``.

* :class:`SamplingEnv`: one episode is one generated text; one step is
  one segment of it (sampling_controller.md, *The environment*). The
  action is a target level for each of the four settings
  (``MultiDiscrete(knobs.SIZES)``); the limiter decides what is applied;
  the shield may raise the temperature and the repetition penalty one
  level; what was applied is what goes in the observation, the reward and
  ``info["applied"]``. The observation is ``telemetry.OBS_LAYOUT`` as a
  ``Box(-5, 5, (OBS_DIM,), float32)``. ``terminated`` is the model
  stopping by itself; ``truncated`` the length running out (never both).
  A one-step episode when the engine cannot change settings within a
  reply or ``segment_tokens`` is ``None``.
* :class:`LoggingWrapper`: writes each transition through ``log.py``
  with the acting policy's name and the action's probability (passed by
  :meth:`LoggingWrapper.set_propensity` or ``step(action, propensity=…)``).
* :class:`Task` and :class:`TaskSource`: invented tasks with their
  requests, lengths and families.

No Qt.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from src.ai.sampling import knobs, log, reward as rw, telemetry
from src.ai.sampling.reward import MoveHistory, RewardConfig, Shield


# ── the tasks ─────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Task:
    """One invented request. ``length`` is the length asked for (tokens);
    ``max_tokens`` where the reply is cut. ``theme`` is for the fake
    engine. ``temperature`` is the task's own (``knobs.TASK_TEMPERATURE``
    when ``None``)."""
    id: str
    task: str = "chat"
    prompt: str = ""
    length: int = 120
    max_tokens: int = 240
    theme: str = ""
    kind: str = "written"
    temperature: Optional[float] = None
    system: str = ""

    @property
    def family(self) -> str:
        return knobs.family(self.task)

    @property
    def today(self) -> knobs.Point:
        return knobs.today(self.task, temperature=self.temperature)

    @property
    def request(self) -> Dict[str, Any]:
        msgs = ([{"role": "system", "content": self.system}] if self.system else []) + \
            [{"role": "user", "content": self.prompt}]
        return {"messages": msgs, "prompt": self.prompt, "theme": self.theme,
                "length": self.length, "task": self.task}


#: Invented requests (no line from any project), the chat first.
_INVENTED: Tuple[Tuple[str, str, str, int], ...] = (
    ("chat", "sea", "Tell me what a harbour sounds like at dawn, in a short paragraph.", 100),
    ("chat", "forest", "Describe a walk through an old pine wood after rain.", 90),
    ("chat", "city", "What does a tram stop feel like on a wet evening?", 110),
    ("beat", "sea", "Write the beat where the ferry is late and the gulls gather.", 140),
    ("beat", "forest", "Write the beat where the owl is heard before it is seen.", 120),
    ("beat", "city", "Write the beat where the street lamps come on one by one.", 130),
    ("rephrase", "sea", "Say again, more plainly: the tide went out and took the rope.", 70),
    ("rephrase", "forest", "Say again, more plainly: moss grew over every root.", 60),
    ("rephrase", "city", "Say again, more plainly: the bell rang over the crowd.", 70),
)


@dataclass
class TaskSource:
    tasks: List[Task] = field(default_factory=list)

    @classmethod
    def invented(cls, themes: Optional[Sequence[str]] = None,
                 families: Optional[Sequence[str]] = None) -> "TaskSource":
        out = []
        for i, (t, theme, prompt, length) in enumerate(_INVENTED):
            if themes and theme not in themes:
                continue
            if families and t not in families:
                continue
            out.append(Task(id=f"{t}-{theme}-{i}", task=t, prompt=prompt, length=length,
                            max_tokens=2 * length, theme=theme))
        return cls(out)

    def __len__(self) -> int:
        return len(self.tasks)

    def get(self, task_id: str) -> Task:
        for t in self.tasks:
            if t.id == task_id:
                return t
        raise KeyError(task_id)

    def sample(self, rng: np.random.Generator) -> Task:
        if not self.tasks:
            raise ValueError("no tasks to choose from")
        return self.tasks[int(rng.integers(len(self.tasks)))]


# ── the environment ───────────────────────────────────────────────────

class SamplingEnv(gym.Env):
    """One episode is one generated text; one step is one segment of it."""

    metadata = {"render_modes": []}

    def __init__(self, engine: Any, tasks: Optional[TaskSource] = None, *,
                 segment_tokens: Optional[int] = 48, family: str = "prose",
                 reward: Optional[RewardConfig] = None, scaler: Any = None,
                 verifier: Any = None, usual_speed: float = 0.0):
        super().__init__()
        if family != "prose":
            raise ValueError("the controller is off for the exact family: nothing to tune")
        self.engine = engine
        self.tasks = tasks if tasks is not None else TaskSource.invented()
        self.segment_tokens = segment_tokens if getattr(engine, "per_segment", False) else None
        self.reward = reward or RewardConfig()
        self.scaler = scaler
        self.verifier = verifier
        self.usual_speed = float(usual_speed or getattr(engine, "tokens_per_s", 0.0) or 0.0)
        self.observation_space = spaces.Box(-5.0, 5.0, (telemetry.OBS_DIM,), np.float32)
        self.action_space = spaces.MultiDiscrete(list(knobs.SIZES))
        self.limiter = knobs.Limiter()
        self.shield = Shield(self.reward)
        self.history = MoveHistory(self.reward.reversal_window)
        self.task: Optional[Task] = None
        self.gauges: Optional[telemetry.Telemetry] = None
        self.applied: Tuple[int, ...] = knobs.TODAY_LEVELS
        self.version: Tuple[int, int] = (1, 1)
        self._done = True

    # ── reset ──

    def reset(self, *, seed: Optional[int] = None, options: Optional[Dict[str, Any]] = None):
        super().reset(seed=seed)                              # seeds self.np_random
        opts = options or {}
        task = opts.get("task")
        if isinstance(task, str):
            task = self.tasks.get(task)
        if task is None:
            task = self.tasks.sample(self.np_random)
        self.task = task
        engine_seed = opts.get("engine_seed")
        if engine_seed is None:
            engine_seed = int(self.np_random.integers(2 ** 31))
        self.version = tuple(opts.get("version") or (1, 1))  # type: ignore[assignment]
        self.engine.start(task.request, seed=int(engine_seed))
        self.gauges = telemetry.Telemetry(
            task.task, max_tokens=task.max_tokens, prompt=task.prompt,
            engine=getattr(self.engine, "gauge_engine", "box"), kind=task.kind,
            version=self.version, usual_speed=self.usual_speed)
        today = task.today.levels
        self.gauges.applied = today
        self.applied = today
        self.limiter.reset(today)
        self.shield.reset()
        self.history.reset()
        self._done = False
        return self._obs(), {"task": task.id, "today": list(today), "engine_seed": int(engine_seed)}

    def _obs(self) -> np.ndarray:
        return self.gauges.obs(self.scaler)

    def _segment_budget(self) -> int:
        left = max(0, self.task.max_tokens - self.gauges.tokens)
        return left if self.segment_tokens is None else min(int(self.segment_tokens), left)

    def _verify(self, text: str, finish: str) -> Any:
        if self.verifier is not None:
            return self.verifier(self.task, text, finish)
        own = getattr(self.engine, "verify", None)
        if callable(own):
            return own(self.task.request, text, finish)
        from src.ai.sampling import verify
        return verify.verify(self.task.task, text, finish=finish)

    # ── step ──

    def step(self, action: Any):
        if self._done or self.task is None:
            raise RuntimeError("reset the environment before stepping")
        target = knobs.check_levels(np.asarray(action, dtype=np.int64).ravel().tolist())
        before = self.limiter.current
        first = self.gauges.segments == 0
        applied, moves = self.limiter.apply(target, first=first)
        shielded = self.shield.due(self.gauges)
        if shielded:
            up = self.shield.recover(before)
            applied = tuple(up[i] if i in (Shield.TEMPERATURE, Shield.PENALTY) else applied[i]
                            for i in range(len(knobs.NAMES)))
            moves = self.limiter.override(applied)
        reversals = self.history.add(moves)
        seg = self.engine.write(knobs.settings_of(applied, self.task.today.base_temperature),
                                self._segment_budget())
        phi_before = self.reward.potential(self.gauges)
        tokens_before = self.gauges.tokens
        self.gauges.add(seg, applied=applied, moves=moves, dwell=self.limiter.dwell)
        n = self.gauges.tokens - tokens_before
        terminated = bool(seg.finished)
        truncated = (not terminated) and (
            self.gauges.tokens >= self.task.max_tokens or seg.finish_reason == "length"
            or self.segment_tokens is None or n == 0)
        done = terminated or truncated
        verdict = self._verify(self.gauges.text, "stop" if terminated else "length") \
            if done else None
        last = self.gauges.last()
        unbroken = done and self.shield.fired > 0 and (
            float(last.get("rep4", 0.0)) > self.reward.shield_rep_limit or self.shield.stuck > 0)
        timings = seg.timings
        if self.reward.latency_prompt and self.gauges.segments > 1 and timings:
            # T.4 (the box): each carry-on reads its prompt again, less what the cache saves
            timings = dict(timings, predicted_ms=float(timings.get("predicted_ms") or 0.0)
                           + float(timings.get("prompt_ms") or 0.0))
        r, parts = self.reward.step(
            phi_before, self.gauges, moves, shielded, verdict, done, reversals=reversals,
            seconds_over=rw.seconds_over(timings, n, self.usual_speed,
                                         self.reward.latency_allowance),
            length_ratio=self.gauges.tokens / max(1, self.task.length), unbroken_loop=unbroken)
        self.applied = applied
        self._done = done
        info = {"task": self.task.id, "segment": self.gauges.segments - 1,
                "applied": list(applied), "target": list(target), "moves": list(moves),
                "reversals": int(reversals), "shielded": bool(shielded),
                "reward_parts": dict(parts), "gauges": last,
                "verdict": verdict.as_dict() if verdict is not None else None,
                "finish_reason": str(seg.finish_reason)}
        return self._obs(), float(r), terminated, bool(truncated), info

    @property
    def text(self) -> str:
        return self.gauges.text if self.gauges is not None else ""

    def close(self) -> None:
        try:
            self.engine.close()
        except Exception:                                     # noqa: BLE001
            pass


# ── the logging wrapper ───────────────────────────────────────────────

class LoggingWrapper(gym.Wrapper):
    """Writes each transition through ``log.write``: to ``path`` (a
    script's own file of invented runs) or, with no path, the app's log
    (only while the writer's tick allows it)."""

    def __init__(self, env: SamplingEnv, *, policy: str = "unknown", model: str = "",
                 project: Any = None, path: Optional[Path] = None,
                 set_id: Optional[str] = None):
        super().__init__(env)
        self.policy = policy
        self.model = model or getattr(env.unwrapped.engine, "model", "") or \
            getattr(env.unwrapped.engine, "name", "")
        self.project = project
        self.path = path
        self.set_id = set_id
        self.written = 0
        self.episode = ""
        self.generation = ""
        self._step = 0
        self._obs: Any = None
        self._propensity: Optional[float] = None

    def set_propensity(self, p: Optional[float], policy: Optional[str] = None) -> None:
        """The probability the acting policy gave the next action."""
        self._propensity = None if p is None else float(p)
        if policy:
            self.policy = policy

    def reset(self, **kwargs: Any):
        obs, info = self.env.reset(**kwargs)
        self.episode, self.generation = log.new_id(), log.new_id()
        self._step = 0
        self._obs = obs
        return obs, info

    def step(self, action: Any, propensity: Optional[float] = None):
        p = self._propensity if propensity is None else float(propensity)
        self._propensity = None
        obs, r, terminated, truncated, info = self.env.step(action)
        env = self.env.unwrapped
        task = env.task
        record = {
            "episode": self.episode, "generation": self.generation, "step": self._step,
            "engine": getattr(env.engine, "name", "unknown"), "model": self.model,
            "task": task.task, "family": task.family,
            "obs_version": telemetry.OBS_VERSION, "obs": self._obs,
            "gauges": info.get("gauges"), "target": info["target"], "applied": info["applied"],
            "propensity": p, "policy": self.policy, "shielded": info["shielded"],
            "reward": float(r), "reward_parts": info["reward_parts"], "next_obs": obs,
            "terminated": bool(terminated), "truncated": bool(truncated),
            "verdict": info.get("verdict"), "set": self.set_id,
            "version": int(env.version[0]), "today": list(task.today.levels),
            "temperature": float(task.today.base_temperature),
        }
        if log.write(record, self.project, path=self.path):
            self.written += 1
        self._step += 1
        self._obs = obs
        return obs, r, terminated, truncated, info
