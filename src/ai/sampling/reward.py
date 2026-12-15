"""The reward, and the shield (piece T.2).

Everything is scaled to about [-1, 1]. The verifier at the end is the
point; the rest only steers (sampling_controller.md, *The reward*).

* :class:`RewardConfig`: every weight and limit of the design, in one
  frozen dataclass. :meth:`RewardConfig.for_task` fills ``b`` (today's
  mean verifier score) and the surprisal band from T.1's baseline file.
* :meth:`RewardConfig.potential` ``Φ(s)`` (repetition over what the task
  allows, surprisal outside the band, copying over what the task allows;
  0 before anything is written and at the end), :meth:`RewardConfig.step`
  (the reward of one segment and its named parts: the shaping
  ``γ·Φ(s') − Φ(s)``, the move, reversal, shield and latency costs, and at
  the last segment :meth:`RewardConfig.end`), :meth:`RewardConfig.human`
  and :meth:`RewardConfig.signals_worth` (the writer's later word),
  :meth:`RewardConfig.set_term` (versions scored as a set),
  :meth:`RewardConfig.episode_return` (a logged episode with its answer
  joined).
* :class:`MoveHistory`: counts reversals (a setting that turns back
  within ``reversal_window`` segments).
* :class:`Shield`: :meth:`Shield.due` and :meth:`Shield.recover`. Part of
  the environment in training and in the app alike, so what is learned
  with it is what runs with it.

The shaping is a potential, so it cannot be farmed: over an episode its
discounted sum is ``−Φ(start)``, which is 0 (nothing is written at the
start). Being inside the band earns nothing; only being outside costs.

NumPy-free, no Qt; the app may import it (T.5).
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from src.ai.sampling import knobs

#: What each weak signal (T.1b, ``log.SIGNALS``) is worth: far less than
#: an answer (Good +1, a complaint −0.5). Section 3 asks the writer.
SIGNAL_WORTH: Dict[str, float] = {
    "put_in": 0.5, "go_on": 0.2,
    "asked_again": -0.3, "said_again": -0.3, "said_no": -0.3,
    "said_shorter": -0.2, "said_longer": -0.2,
}


@dataclass(frozen=True)
class RewardConfig:
    # at the end of the episode
    verifier: float = 1.0                       # · (V − b)
    b: float = 0.0                              # today's mean V for the task and model
    length_band_weight: float = 0.2             # · in the length band
    length_band: Tuple[float, float] = (0.6, 1.5)   # share of the length asked for
    finished_weight: float = 0.1                # · finished by itself
    hard_failure: float = 1.0                   # − empty, an unbroken loop, private, unreadable
    # the potential Φ (shaping)
    rep_weight: float = 0.3
    rep_allowed: float = 0.15                   # τ_rep: 4-gram repetition the task allows
    surprisal_weight: float = 0.2
    band: Optional[Tuple[float, float]] = None  # mean surprisal, 10th–90th pct; None: off
    copy_weight: float = 0.1
    copy_allowed: float = 0.2                   # τ_copy
    gamma: float = 0.97
    # costs at every segment
    move_cost: float = 0.02                     # each level a setting moves
    reversal_cost: float = 0.05                 # a setting turning back
    reversal_window: int = 2                    # … within this many segments
    shield_cost: float = 0.10
    latency_cost: float = 0.05                  # each second slower than allowed
    latency_allowance: float = 0.25             # slower than the usual speed by this share is free
    latency_prompt: bool = False                # T.4 (the box): a carry-on's prompt time counts too
    # the shield
    shield: bool = True
    shield_rep_limit: float = 0.5               # 4-gram repetition, a hard limit …
    shield_rep_segments: int = 2                # … for this many segments in a row
    # the writer's later word
    human_weight: float = 1.0                   # · the answer's worth as written
    looked_over_weight: float = 1.0             # an answer from Look over replies (T.1c)
    signals: Mapping[str, float] = field(default_factory=lambda: dict(SIGNAL_WORTH))
    # T.6: the voice asked for, as one part of V (``voice_goal``), for the
    # two families that ask for one; flat inside the voice's own band
    voice_weight: float = 1.0                   # the voice part's weight beside each other part
    voice_short_share: float = 0.5              # an answer under forty words counts at half
    # versions of one thing, as a set
    set_weight: float = 1.0
    twin_charge: float = 0.5                    # · share of versions that are twins
    opening_charge: float = 0.1                 # · share that open the same way

    # ── built from T.1's baseline ──

    @classmethod
    def for_task(cls, task: str, engine: str, model: str,
                 data: Optional[Dict[str, Any]] = None, **kw: Any) -> "RewardConfig":
        """``b`` and the band from ``baseline.for_task``; the defaults (b 0,
        no band) when there is none yet."""
        cfg = cls(**kw)
        try:
            from src.ai.sampling import baseline
            got = baseline.for_task(task, engine, model, data)
        except Exception:                                    # noqa: BLE001
            got = None
        if not got:
            return cfg
        upd: Dict[str, Any] = {}
        if isinstance(got.get("b"), (int, float)):
            upd["b"] = float(got["b"])
        band = got.get("band")
        if isinstance(band, (list, tuple)) and len(band) == 2 and all(
                isinstance(x, (int, float)) for x in band):
            upd["band"] = (float(band[0]), float(band[1]))
        return replace(cfg, **upd)

    # ── the potential ──

    def potential_parts(self, gauges: Any) -> Dict[str, float]:
        """The three terms of ``Φ`` (each ≤ 0), from a ``Telemetry``."""
        if not getattr(gauges, "segments", 0):
            return {"rep": 0.0, "surprisal": 0.0, "copy": 0.0}
        g = gauges.last()
        rep = max(0.0, float(g.get("rep4", 0.0)) - self.rep_allowed)
        copy = max(0.0, float(g.get("copied", 0.0)) - self.copy_allowed)
        outside = 0.0
        if self.band is not None and g.get("has_logprobs"):
            s = float(gauges.average("surp_mean"))
            lo, hi = self.band
            outside = (lo - s) if s < lo else (s - hi) if s > hi else 0.0
        return {"rep": -self.rep_weight * rep, "surprisal": -self.surprisal_weight * outside,
                "copy": -self.copy_weight * copy}

    def potential(self, gauges: Any) -> float:
        return sum(self.potential_parts(gauges).values())

    # ── the end ──

    def end(self, verdict: Any, *, length_ratio: float, finished: bool,
            unbroken_loop: bool = False, b: Optional[float] = None
            ) -> Tuple[float, Dict[str, float]]:
        """``R_end`` and its parts. ``verdict`` has ``score`` and
        ``hard_failure``; ``length_ratio`` is the tokens written against
        the length asked for."""
        v = float(getattr(verdict, "score", 0.0) or 0.0)
        hard = bool(getattr(verdict, "hard_failure", False)) or bool(unbroken_loop)
        lo, hi = self.length_band
        parts = {
            "verifier": self.verifier * (v - (self.b if b is None else float(b))),
            "length_band": self.length_band_weight * (1.0 if finished and lo <= length_ratio <= hi
                                                      else 0.0),
            "finished": self.finished_weight * (1.0 if finished else 0.0),
            "hard_failure": -self.hard_failure * (1.0 if hard else 0.0),
        }
        return sum(parts.values()), parts

    # ── one segment ──

    def step(self, phi_before: float, gauges: Any, moves: Sequence[int], shielded: bool,
             verdict: Any, done: bool, *, reversals: int = 0, seconds_over: float = 0.0,
             length_ratio: float = 0.0, unbroken_loop: bool = False,
             b: Optional[float] = None) -> Tuple[float, Dict[str, float]]:
        """The reward of one segment and its named parts. ``phi_before`` is
        ``Φ`` before the segment was added to ``gauges``; ``Φ(end)`` is 0."""
        phi_after = 0.0 if done else self.potential(gauges)
        parts: Dict[str, float] = {
            "potential": self.gamma * phi_after - float(phi_before),
            "moves": -self.move_cost * float(sum(abs(int(m)) for m in moves)),
            "reversals": -self.reversal_cost * float(reversals),
            "shield": -self.shield_cost * (1.0 if shielded else 0.0),
            "latency": -self.latency_cost * max(0.0, float(seconds_over)),
        }
        if done:
            _, end_parts = self.end(verdict, length_ratio=length_ratio,
                                    finished=bool(getattr(gauges, "finished", False)),
                                    unbroken_loop=unbroken_loop, b=b)
            parts.update(end_parts)
        return sum(parts.values()), parts

    # ── the writer ──

    def human(self, answer: Any) -> float:
        """An answer joined by ``log.join_human``: its worth as written
        (Good +1, a complaint −0.5, *These were all fine* +0.5), less the
        share rewritten, weighed by where it was given."""
        if not isinstance(answer, dict):
            return 0.0
        worth = answer.get("worth")
        if not isinstance(worth, (int, float)):
            return 0.0
        w = float(worth) - float(answer.get("rewrote") or 0.0)
        if answer.get("where") == "looked_over":
            w *= self.looked_over_weight
        return self.human_weight * w

    def signals_worth(self, names: Iterable[str]) -> float:
        return sum(float(self.signals.get(n, 0.0)) for n in dict.fromkeys(names or ()))

    # ── versions as a set ──

    def set_term(self, verdicts: Sequence[Any], set_verdict: Any = None
                 ) -> Tuple[List[float], Dict[str, float]]:
        """Each version's share of the set term: the best version's ``V``,
        less a charge for twins and same openings (``verify.verify_set``'s
        parts), split evenly. A policy that gives every version the same
        settings pays for it."""
        n = len(verdicts)
        if n == 0:
            return [], {"best": 0.0, "twins": 0.0, "openings": 0.0}
        best = max(float(getattr(v, "score", 0.0) or 0.0) for v in verdicts)
        sp = getattr(set_verdict, "parts", None) or {}
        twins = 1.0 - float(sp.get("twins", 1.0))
        openings = 1.0 - float(sp.get("openings", 1.0))
        parts = {"best": best, "twins": -self.twin_charge * twins,
                 "openings": -self.opening_charge * openings}
        total = self.set_weight * sum(parts.values())
        return [total / n] * n, parts

    # ── a logged episode ──

    def episode_return(self, steps: Sequence[Dict[str, Any]]) -> Dict[str, float]:
        """A logged episode's return: its steps' rewards (discounted), and
        the answer and the signals joined to it (``log.read``)."""
        env_r = sum((self.gamma ** i) * float(s.get("reward") or 0.0)
                    for i, s in enumerate(sorted(steps, key=lambda s: s.get("step", 0))))
        human = next((s.get("human") for s in steps if s.get("human")), None)
        signals: List[str] = []
        for s in steps:
            signals += list(s.get("signals") or [])
        h, sig = self.human(human), self.signals_worth(signals)
        return {"steps": env_r, "human": h, "signals": sig, "total": env_r + h + sig}


def seconds_over(timings: Optional[Dict[str, float]], tokens: int, usual_tps: float,
                 allowance: float) -> float:
    """Seconds slower than the usual speed allows (0 when unknown)."""
    t = timings or {}
    took = float(t.get("predicted_ms") or 0.0) / 1000.0
    if not usual_tps or not tokens or took <= 0:
        return 0.0
    return max(0.0, took - (tokens / float(usual_tps)) * (1.0 + float(allowance)))


class MoveHistory:
    """Counts reversals: a setting that moves the opposite way to its last
    move, within ``window`` segments of it."""

    def __init__(self, window: int = 2):
        self.window = int(window)
        self.reset()

    def reset(self) -> None:
        self.t = 0
        self._last: List[Optional[Tuple[int, int]]] = [None] * len(knobs.NAMES)

    def add(self, moves: Sequence[int]) -> int:
        n = 0
        for i, m in enumerate(moves):
            m = int(m)
            if not m:
                continue
            last = self._last[i]
            if last is not None and last[1] == -m and self.t - last[0] <= self.window:
                n += 1
            self._last[i] = (self.t, m)
        self.t += 1
        return n


class Shield:
    """Against the text collapsing: when the loop flag has just gone up, or
    the 4-gram repetition is over the hard limit for
    ``shield_rep_segments`` segments in a row, the next segment is written
    with ``temperature`` and ``repetition_penalty`` one level higher than
    they were, whatever the policy asked."""

    TEMPERATURE, PENALTY = knobs.NAMES.index("temperature"), \
        knobs.NAMES.index("repetition_penalty")

    def __init__(self, cfg: Optional[RewardConfig] = None):
        self.cfg = cfg or RewardConfig()
        self.reset()

    def reset(self) -> None:
        self._seen = 0
        self._over = 0
        self._loop_before = 0.0
        self._due = False
        self.fired = 0
        self.stuck = 0               # due, but both settings were already at the top

    def due(self, gauges: Any) -> bool:
        """Whether the shield acts on the next segment (read once a segment;
        asking twice gives the same answer)."""
        segs = int(getattr(gauges, "segments", 0) or 0)
        if not self.cfg.shield or segs == 0:
            return False
        if segs != self._seen:
            g = gauges.last()
            loop = float(g.get("loop", 0.0))
            rose = loop >= 1.0 and self._loop_before < 1.0
            self._loop_before = loop
            self._over = self._over + 1 if float(g.get("rep4", 0.0)) > self.cfg.shield_rep_limit \
                else 0
            self._seen = segs
            self._due = rose or self._over >= self.cfg.shield_rep_segments
        return self._due

    def can_recover(self, levels: Sequence[int]) -> bool:
        lv = knobs.check_levels(levels)
        return (lv[self.TEMPERATURE] < knobs.SIZES[self.TEMPERATURE] - 1
                or lv[self.PENALTY] < knobs.SIZES[self.PENALTY] - 1)

    def recover(self, levels: Sequence[int]) -> Tuple[int, ...]:
        """``levels`` (what was applied before this segment) with the two
        settings one level up, held at the top of the grid."""
        lv = list(knobs.check_levels(levels))
        if not self.can_recover(lv):
            self.stuck += 1
        for i in (self.TEMPERATURE, self.PENALTY):
            lv[i] = min(lv[i] + 1, knobs.SIZES[i] - 1)
        self.fired += 1
        self._over = 0               # give the raised settings a chance before acting again
        return tuple(lv)
