"""The per-segment policy's offline side (piece T.4): scripts only.

**Never imported by the app** (a test checks): it reads the training
runs, estimates values without running anything, and holds the network
comparison (PyTorch, imported only inside :class:`IQL`).

* :class:`SegmentBehaviour`: how the exploring run moves the settings.
  The first segment's levels come from T.3's per-reply policy in half the
  episodes and a uniform draw over the 320 in the other half (the
  mixture's probability is what is logged); after it each setting holds
  with probability 0.6, else moves one level, up or down with equal
  chance where both exist (all 0.4 to the one way at an edge); a setting
  in its dwell holds (probability 1). The joint probability is logged.
* :func:`episodes_from` / :func:`transitions` (the logged steps as
  episodes and as ``seq.Transitions``), :func:`split_by_prompt`.
* :func:`fqe` (fitted-Q evaluation of any policy, linear, on the same
  features), :func:`pdwis` (per-decision weighted importance sampling),
  each with a bootstrap interval over prompts (:func:`evaluate`).
* :func:`additivity` (does a move's value add up over the four settings?
  The check T.3 asked for before leaning on an estimator that assumes it).
* :class:`IQL` (implicit Q-learning, Kostrikov, Nair and Levine 2021: two
  layers of 256, expectile 0.7), its losses (:func:`expectile_loss`,
  :func:`iql_losses`) and its policy, for the comparison.
"""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import numpy as np

from src.ai.sampling import features, knobs, seq

BEHAVIOUR = "explore-seq-v1"
RIDGE = 1.0                 # fitted-Q evaluation's ridge, on every feature (for stability)
DIVERGED = 1e4              # a weight beyond this: the evaluation ran away
HOLD_P = 0.6
FIRST_FROM_POLICY = 0.5
UNIFORM_P = 1.0 / 320.0


class SegmentBehaviour:
    """The exploring run's policy (the brief's step 1)."""

    name = BEHAVIOUR

    def __init__(self, first_policy: Any = None, hold: float = HOLD_P,
                 from_policy: float = FIRST_FROM_POLICY):
        self.first_policy = first_policy
        self.hold = float(hold)
        self.from_policy = float(from_policy) if first_policy is not None else 0.0

    # the first segment
    def first_choice(self, c: Optional[Sequence[float]]) -> Tuple[int, ...]:
        if self.first_policy is None or c is None:
            return knobs.TODAY_LEVELS
        return tuple(int(x) for x in self.first_policy.act(np.asarray(c, dtype=float)).levels)

    def first_probability(self, levels: Sequence[int], chosen: Sequence[int]) -> float:
        same = tuple(int(x) for x in levels) == tuple(int(x) for x in chosen)
        return self.from_policy * (1.0 if same else 0.0) + (1.0 - self.from_policy) * UNIFORM_P

    def first(self, rng: np.random.Generator, c: Optional[Sequence[float]]
              ) -> Tuple[Tuple[int, ...], float, str]:
        """(levels, logged probability, where from: "policy" | "uniform")."""
        chosen = self.first_choice(c)
        if self.from_policy > 0 and rng.random() < self.from_policy:
            lv, src = chosen, "policy"
        else:
            lv, src = tuple(int(rng.integers(n)) for n in knobs.SIZES), "uniform"
        return lv, self.first_probability(lv, chosen), src

    # every segment after it
    def setting_probs(self, level: int, size: int, dwell: bool) -> Dict[int, float]:
        opts = seq.setting_options(level, size, dwell)
        if opts == (0,):
            return {0: 1.0}
        ways = [o for o in opts if o != 0]
        return {0: self.hold, **{o: (1.0 - self.hold) / len(ways) for o in ways}}

    def move_probs(self, levels: Sequence[int], dwell: Sequence[bool]) -> np.ndarray:
        """(81,) the probability of each joint move (0 where impossible)."""
        p = np.ones(len(seq.MOVES))
        mv = np.asarray(seq.MOVES)
        for i in range(seq.N):
            probs = self.setting_probs(int(levels[i]), knobs.SIZES[i], bool(dwell[i]))
            col = np.array([probs.get(int(x), 0.0) for x in mv[:, i]])
            p *= col
        return p

    def move(self, rng: np.random.Generator, levels: Sequence[int], dwell: Sequence[bool]
             ) -> Tuple[Tuple[int, ...], float]:
        """(move, its joint probability)."""
        out, prob = [], 1.0
        for i in range(seq.N):
            probs = self.setting_probs(int(levels[i]), knobs.SIZES[i], bool(dwell[i]))
            keys = sorted(probs)
            u = rng.random()
            acc, pick = 0.0, keys[-1]
            for k in keys:
                acc += probs[k]
                if u < acc:
                    pick = k
                    break
            out.append(int(pick))
            prob *= probs[pick]
        return tuple(out), float(prob)


# ── the logged episodes ───────────────────────────────────────────────

@dataclass
class Episode:
    """One logged reply: its steps in order (log rows), the prompt it was
    for (``group``, for the bootstrap), and the context T.3's policy chose
    the first segment's levels in (``c3``)."""
    id: str
    group: str
    steps: List[Dict[str, Any]]
    c3: Optional[np.ndarray] = None

    @property
    def first(self) -> Tuple[int, ...]:
        return tuple(int(x) for x in self.steps[0]["applied"])

    @property
    def first_p(self) -> float:
        p = self.steps[0].get("propensity")
        return float(p) if p is not None else 1.0

    def applied(self, t: int) -> Tuple[int, ...]:
        return tuple(int(x) for x in self.steps[t]["applied"])

    def asked_move(self, t: int) -> Tuple[int, ...]:
        """What the acting policy asked at step ``t`` (t ≥ 1)."""
        return seq.move_of(self.steps[t]["target"], self.applied(t - 1))

    def applied_move(self, t: int) -> Tuple[int, ...]:
        return tuple(int(a) - int(b) for a, b in zip(self.applied(t), self.applied(t - 1)))

    @property
    def total(self) -> float:
        return float(sum(float(s.get("reward") or 0.0) for s in self.steps))


def episodes_from(steps: Iterable[Dict[str, Any]], groups: Mapping[str, str],
                  contexts: Optional[Mapping[str, np.ndarray]] = None) -> List[Episode]:
    """The finished episodes of a log (an episode cut part-way, and one
    whose steps do not run 0, 1, 2… without a gap, is dropped). ``groups``
    maps an episode's id to its prompt; ``contexts`` a prompt to ``c3``."""
    by: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for s in steps:
        by[str(s.get("episode"))].append(s)
    out: List[Episode] = []
    for eid, rows in by.items():
        rows.sort(key=lambda r: int(r.get("step", 0)))
        if [int(r.get("step", -1)) for r in rows] != list(range(len(rows))):
            continue
        if not (rows[-1].get("terminated") or rows[-1].get("truncated")):
            continue
        if any(r.get("terminated") or r.get("truncated") for r in rows[:-1]):
            continue
        g = groups.get(eid)
        if g is None:
            continue
        out.append(Episode(eid, g, rows, None if contexts is None else contexts.get(g)))
    out.sort(key=lambda e: e.id)
    return out


def transitions(eps: Sequence[Episode]) -> seq.Transitions:
    """Every step after the first, with the move that was applied."""
    O, M, R, NO, TE, TR, SH, EP = [], [], [], [], [], [], [], []
    for e in eps:
        for t in range(1, len(e.steps)):
            s = e.steps[t]
            O.append(s["obs"])
            M.append(seq.move_index(np.clip(e.applied_move(t), -1, 1)))
            R.append(float(s.get("reward") or 0.0))
            NO.append(s["next_obs"])
            TE.append(bool(s.get("terminated")))
            TR.append(bool(s.get("truncated")))
            SH.append(bool(s.get("shielded")))
            EP.append(e.id)
    d = len(seq.telemetry.OBS_LAYOUT)
    return seq.Transitions(np.asarray(O, dtype=float).reshape(-1, d), np.asarray(M, dtype=int),
                           np.asarray(R, dtype=float), np.asarray(NO, dtype=float).reshape(-1, d),
                           np.asarray(TE, dtype=bool), np.asarray(TR, dtype=bool),
                           np.asarray(SH, dtype=bool), np.asarray(EP, dtype=object))


def split_by_prompt(eps: Sequence[Episode], parts: Mapping[str, str]) -> Dict[str, List[Episode]]:
    """Episodes by the part their prompt is in (train, eval)."""
    out: Dict[str, List[Episode]] = defaultdict(list)
    for e in eps:
        out[parts.get(e.group, "train")].append(e)
    return dict(out)


# ── the arms compared ─────────────────────────────────────────────────

class Arm:
    """A per-segment way of writing: the first segment's levels (from the
    context ``c3``) and a step policy after it (``act(obs) -> seq.Step``)."""

    def __init__(self, name: str, first: Callable[[Optional[np.ndarray]], Tuple[int, ...]],
                 step: Any):
        self.name = name
        self._first = first
        self.step = step
        self._cache: Dict[bytes, int] = {}

    def first(self, c3: Optional[np.ndarray]) -> Tuple[int, ...]:
        return tuple(int(x) for x in self._first(c3))

    def move(self, obs: Sequence[float]) -> int:
        o = np.asarray(obs, dtype=float).ravel()
        key = o.tobytes()
        got = self._cache.get(key)
        if got is None:
            got = seq.move_index(self.step.act(o).move)
            self._cache[key] = got
        return got


def arms(first_policy: Any, step_policy: Any) -> Dict[str, Arm]:
    """The three the brief compares: the per-segment policy (T.3's first
    segment, then its moves), T.3's choice held for the reply, and today."""
    def t3(c: Optional[np.ndarray]) -> Tuple[int, ...]:
        if first_policy is None or c is None:
            return knobs.TODAY_LEVELS
        return tuple(first_policy.act(np.asarray(c, dtype=float)).levels)
    return {"policy": Arm("policy", t3, step_policy), "held": Arm("held", t3, seq.Hold()),
            "today": Arm("today", lambda c: knobs.TODAY_LEVELS, seq.Hold())}


# ── what the counts are, per step ─────────────────────────────────────

def step_counts(e: Episode, t: int, cfg: Any = None) -> Dict[str, float]:
    s = e.steps[t]
    parts = s.get("reward_parts") or {}
    rev_cost = getattr(cfg, "reversal_cost", 0.05) or 0.05
    moved = 0.0 if t == 0 else float(sum(abs(x) for x in e.applied_move(t)))
    out = {"reward": float(s.get("reward") or 0.0), "moves": moved,
           "reversals": float(round(-float(parts.get("reversals", 0.0)) / rev_cost)),
           "shielded": 1.0 if s.get("shielded") else 0.0, "steps": 1.0}
    for k, v in parts.items():
        out[f"part:{k}"] = float(v)
    v = s.get("verdict")
    if isinstance(v, dict):
        out["score"] = float(v.get("score", 0.0))
        for k, x in (v.get("parts") or {}).items():
            out[f"check:{k}"] = float(x)
    return out


# ── importance weights ────────────────────────────────────────────────

def step_ratio(e: Episode, t: int, arm: Arm, behaviour: SegmentBehaviour) -> float:
    """π(a_t | s_t) / μ(a_t | s_t) for a deterministic arm. At step 0 the
    first segment's levels against the mixture's logged probability. At a
    shielded step the shield set the temperature and the penalty, so only
    the other two settings' choice counts."""
    if t == 0:
        return (1.0 if arm.first(e.c3) == e.first else 0.0) / max(e.first_p, 1e-12)
    s = e.steps[t]
    obs = np.asarray(s["obs"], dtype=float)
    lv, dw = seq.levels_of(obs), seq.dwelling(obs)
    asked = e.asked_move(t)
    want = seq.MOVES[arm.move(obs)]
    which = range(seq.N)
    if s.get("shielded"):
        which = [i for i in range(seq.N) if knobs.NAMES[i] not in ("temperature",
                                                                   "repetition_penalty")]
    num, den = 1.0, 1.0
    for i in which:
        probs = behaviour.setting_probs(lv[i], knobs.SIZES[i], dw[i])
        if want[i] != asked[i]:
            return 0.0
        den *= probs.get(int(asked[i]), 0.0)
    return num / den if den > 0 else 0.0


class PDWIS:
    """Per-decision weighted importance sampling: at each step the
    rewards are weighed by the cumulative ratio up to that step and
    normalised over the episodes; an ended episode carries its last
    weight with nothing more earned (an absorbing end). The ratios are
    worked out once per arm, so a bootstrap is only sums."""

    def __init__(self, eps: Sequence[Episode], behaviour: SegmentBehaviour, cfg: Any = None):
        self.eps = list(eps)
        self.behaviour = behaviour
        self.cfg = cfg
        self.T = max((len(e.steps) for e in self.eps), default=0)
        self.alive = np.zeros((len(self.eps), self.T), dtype=bool)
        for k, e in enumerate(self.eps):
            self.alive[k, :len(e.steps)] = True
        self._x: Dict[str, np.ndarray] = {}
        self._rho: Dict[str, np.ndarray] = {}

    def x(self, key: str) -> np.ndarray:
        if key not in self._x:
            X = np.zeros((len(self.eps), self.T))
            for k, e in enumerate(self.eps):
                for t in range(len(e.steps)):
                    X[k, t] = step_counts(e, t, self.cfg).get(key, 0.0)
            self._x[key] = X
        return self._x[key]

    def rho(self, arm: Arm) -> np.ndarray:
        if arm.name not in self._rho:
            R = np.ones((len(self.eps), self.T))
            for k, e in enumerate(self.eps):
                for t in range(len(e.steps)):
                    R[k, t] = step_ratio(e, t, arm, self.behaviour)
            R = np.cumprod(R, axis=1)
            for k, e in enumerate(self.eps):          # carried on past the end
                R[k, len(e.steps):] = R[k, len(e.steps) - 1]
            self._rho[arm.name] = R
        return self._rho[arm.name]

    def value(self, arm: Arm, key: str = "reward", weights: Optional[np.ndarray] = None,
              gamma: float = 1.0) -> float:
        if not self.eps:
            return float("nan")
        w = np.ones(len(self.eps)) if weights is None else np.asarray(weights, dtype=float)
        R = self.rho(arm) * w[:, None]
        num = (R * self.x(key) * self.alive).sum(axis=0)
        den = R.sum(axis=0)
        g = gamma ** np.arange(self.T)
        live = (self.alive * w[:, None]).sum(axis=0) > 0
        if np.any(live & (den <= 0)):
            return float("nan")           # no episode followed the arm this far: undefined
        ok = den > 0
        return float(np.sum(g[ok] * num[ok] / den[ok]))

    def ess(self, arm: Arm) -> float:
        """The effective number of episodes behind the estimate's last step."""
        r = self.rho(arm)[:, -1] if self.T else np.zeros(0)
        return float(r.sum() ** 2 / max(1e-12, (r ** 2).sum()))


def pdwis(eps: Sequence[Episode], arm: Arm, behaviour: SegmentBehaviour, *,
          weights: Optional[np.ndarray] = None, key: str = "reward", gamma: float = 1.0,
          cfg: Any = None) -> float:
    """:class:`PDWIS` for one arm and count."""
    return PDWIS(eps, behaviour, cfg).value(arm, key, weights, gamma)


# ── fitted-Q evaluation ───────────────────────────────────────────────

def _immediate(obs: np.ndarray, moves: np.ndarray) -> np.ndarray:
    """Two exact counts of a move from a state: the levels it moves, and
    the settings it turns back (against the move just made). FQE's own
    columns, so the value of holding need not soak up a move's costs."""
    mv = np.asarray(seq.MOVES)[np.asarray(moves, dtype=int)]
    last = np.asarray(obs, dtype=float)[:, [seq._IDX[f"move_{n}"] for n in knobs.NAMES]]
    back = ((mv * np.sign(last)) < 0).sum(axis=1)
    return np.stack([np.abs(mv).sum(axis=1), back], axis=1).astype(float)


class FQE:
    """The value of an arm, by fitted-Q evaluation on ``seq``'s features:
    ``Q(s, m) ← r + γ · Q(s', π(s'))`` over the steps after the first, then
    the first segment's value as a function of its levels (T.2b's
    per-reply features) fitted onto ``r_0 + V(s_1)``. ``γ`` 1 by default:
    the episode's return as the live A/B measures it; the end of the text
    (stopped or cut) ends it."""

    def __init__(self, eps: Sequence[Episode], *, gamma: float = 1.0, key: str = "reward",
                 cfg: Any = None, scaler: Optional[seq.Scaler] = None, iterations: int = 300,
                 tol: float = 1e-6, ridge: float = RIDGE):
        self.eps = list(eps)
        self.ridge = float(ridge)
        self.gamma, self.key, self.cfg = float(gamma), key, cfg
        self.iterations, self.tol = int(iterations), float(tol)
        self.data = transitions(self.eps)
        self.scaler = scaler or (seq.Scaler.fit(self.data.obs) if len(self.data) else seq.Scaler())
        d = self.data
        C = seq._context_rows(d.obs) if len(d) else np.zeros((0, features.CONTEXT_DIM))
        NC = seq._context_rows(d.next_obs) if len(d) else C
        self._X = seq.state_features(d.obs, self.scaler, C) if len(d) else np.zeros((0, seq.STATE_DIM))
        self._NX = seq.state_features(d.next_obs, self.scaler, NC) if len(d) else self._X
        self._parts = seq._parts(d.obs, self.scaler, C) if len(d) else None
        self._nparts = seq._parts(d.next_obs, self.scaler, NC) if len(d) else None
        self.Phi = np.hstack([self._X, seq._u(*self._parts, d.move),
                              d.shielded.astype(float)[:, None],
                              _immediate(d.obs, d.move)]) if len(d) else \
            np.zeros((0, seq.DIM + 2))
        self.ep_of = {e.id: k for k, e in enumerate(self.eps)}
        self.row_ep = np.array([self.ep_of[x] for x in d.episode], dtype=int)
        self.done = (d.terminated | d.truncated) if len(d) else np.zeros(0, dtype=bool)
        self.y_key = np.array([step_counts(e, t, cfg).get(key, 0.0) for e in self.eps
                               for t in range(1, len(e.steps))], dtype=float)
        # the first step: T.2b's features of (context, levels), its value and s_1
        self.C0 = np.vstack([features.context(e.steps[0]["obs"]) for e in self.eps]) \
            if self.eps else np.zeros((0, features.CONTEXT_DIM))
        self.F0 = np.vstack([features.phi(c, e.first) for c, e in zip(self.C0, self.eps)]) \
            if self.eps else np.zeros((0, features.DIM))
        self.r0 = np.array([step_counts(e, 0, cfg).get(key, 0.0) for e in self.eps], dtype=float)
        self.done0 = np.array([bool(e.steps[0].get("terminated") or e.steps[0].get("truncated"))
                               for e in self.eps])
        self.first_row = {}                       # episode → its step-1 row
        for r, k in enumerate(self.row_ep):
            self.first_row.setdefault(int(k), r)

    def _next_phi(self, arm: Arm) -> np.ndarray:
        d = self.data
        moves = np.array([arm.move(o) for o in d.next_obs], dtype=int)
        return np.hstack([self._NX, seq._u(*self._nparts, moves), np.zeros((len(d), 1)),
                          _immediate(d.next_obs, moves)])

    def _phi_s1(self, arm: Arm) -> np.ndarray:
        d = self.data
        moves = np.array([arm.move(o) for o in d.obs], dtype=int)
        return np.hstack([self._X, seq._u(*self._parts, moves), np.zeros((len(d), 1)),
                          _immediate(d.obs, moves)])

    def value(self, arm: Arm, weights: Optional[np.ndarray] = None,
              cache: Optional[Dict[str, Any]] = None) -> float:
        """The arm's mean return over the episodes (weighted by ``weights``,
        one number an episode: a bootstrap's counts)."""
        if not self.eps:
            return float("nan")
        ew = np.ones(len(self.eps)) if weights is None else np.asarray(weights, dtype=float)
        cache = {} if cache is None else cache
        if "next" not in cache:
            cache["next"] = self._next_phi(arm) if len(self.data) else None
            cache["s1"] = self._phi_s1(arm) if len(self.data) else None
        q_s1 = np.zeros(len(self.eps))
        if len(self.data):
            rw = ew[self.row_ep]
            Phi, NPhi = self.Phi, cache["next"]
            A = (Phi * rw[:, None]).T @ Phi + self.ridge * np.eye(Phi.shape[1])
            w = np.zeros(Phi.shape[1])
            converged = False
            for _ in range(self.iterations):
                y = self.y_key + self.gamma * (~self.done) * (NPhi @ w)
                w_new = np.linalg.solve(A, (Phi * rw[:, None]).T @ y)
                delta = float(np.max(np.abs(w_new - w)))
                w = w_new
                if not np.all(np.isfinite(w)) or np.max(np.abs(w)) > DIVERGED:
                    return float("nan")          # fitted-Q evaluation ran away on this sample
                if delta < self.tol:
                    converged = True
                    break
            if not converged:
                return float("nan")
            S1 = cache["s1"]
            for k, r in self.first_row.items():
                q_s1[k] = float(S1[r] @ w)
        y0 = self.r0 + self.gamma * (~self.done0) * q_s1
        A0 = (self.F0 * ew[:, None]).T @ self.F0 + self.ridge * np.eye(features.DIM)
        w0 = np.linalg.solve(A0, (self.F0 * ew[:, None]).T @ y0)
        firsts = np.vstack([features.phi(c, arm.first(e.c3)) for c, e in zip(self.C0, self.eps)])
        return float(np.sum(ew * (firsts @ w0)) / np.sum(ew))


def _group_weights(eps: Sequence[Episode], rng: np.random.Generator) -> np.ndarray:
    groups = sorted({e.group for e in eps})
    pick = rng.integers(len(groups), size=len(groups))
    count = defaultdict(int)
    for p in pick:
        count[groups[int(p)]] += 1
    return np.array([count.get(e.group, 0) for e in eps], dtype=float)


def evaluate(eps: Sequence[Episode], arms_: Mapping[str, Arm], behaviour: SegmentBehaviour, *,
             n_boot: int = 200, seed: int = 0, cfg: Any = None,
             keys: Sequence[str] = ("reward", "shielded", "moves", "reversals", "steps"),
             against: Sequence[str] = ("held", "today")) -> Dict[str, Any]:
    """FQE and PDWIS for each arm and each count, with 95% bootstrap
    intervals over prompts, and the policy less each arm in the same
    resamples."""
    rng = np.random.default_rng(seed)
    boots = [_group_weights(eps, rng) for _ in range(int(n_boot))]
    pd: Any = None
    out: Dict[str, Any] = {"episodes": len(eps), "prompts": len({e.group for e in eps}),
                           "steps": int(sum(len(e.steps) for e in eps)), "fqe": {}, "pdwis": {}}
    for est in ("fqe", "pdwis"):
        for key in keys:
            if est == "fqe":
                f = FQE(eps, key=key, cfg=cfg)
                caches = {a: {} for a in arms_}
                get = lambda arm, w, f=f, caches=caches: f.value(arms_[arm], w, caches[arm])
            else:
                pd = PDWIS(eps, behaviour, cfg) if key == keys[0] else pd
                get = lambda arm, w, key=key, pd=pd: pd.value(arms_[arm], key, w)
            point = {a: get(a, None) for a in arms_}
            samples = {a: np.array([get(a, w) for w in boots]) for a in arms_}
            if key in ("moves", "reversals") and "shielded" in out[est]:
                # an arm that holds moves only by the shield (two levels up), never back
                sh = out[est]["shielded"]
                for a, arm in arms_.items():
                    if isinstance(arm.step, seq.Hold):
                        k2 = 2.0 if key == "moves" else 0.0
                        point[a] = k2 * sh["_point"][a]
                        samples[a] = k2 * sh["_samples"][a]
            if key in ("moves", "reversals", "shielded", "steps"):   # counts are never below nought
                point = {a: (max(v, 0.0) if np.isfinite(v) else v) for a, v in point.items()}
                samples = {a: np.where(np.isnan(v), v, np.maximum(v, 0.0)) for a, v in samples.items()}
            if key == "reversals" and "moves" in out[est]:
                # every reversal is a move: the fitted counts may leak past that, the bound may not
                mv = out[est]["moves"]
                for a in arms_:
                    point[a] = min(point[a], mv["_point"][a]) if np.isfinite(point[a]) else point[a]
                    samples[a] = np.fmin(samples[a], mv["_samples"][a])
            row: Dict[str, Any] = {}
            for a in arms_:
                lo, hi = np.nanpercentile(samples[a], [2.5, 97.5]) if n_boot else (np.nan, np.nan)
                row[a] = {"value": point[a], "low": float(lo), "high": float(hi)}
            if "policy" in arms_:
                for o in against:
                    if o in arms_:
                        dd = samples["policy"] - samples[o]
                        lo, hi = np.nanpercentile(dd, [2.5, 97.5]) if n_boot else (np.nan, np.nan)
                        row[f"policy-{o}"] = {"value": point["policy"] - point[o],
                                              "low": float(lo), "high": float(hi)}
            if key in ("shielded", "moves"):
                row["_point"], row["_samples"] = point, samples
            out[est][key] = row
    for est in ("fqe", "pdwis"):
        for k in ("shielded", "moves"):
            if k in out[est]:
                out[est][k].pop("_point", None)
                out[est][k].pop("_samples", None)
    return out


def passes_offline(result: Mapping[str, Any], *, reversal_limit: float = 0.3,
                   estimator: str = "fqe") -> Dict[str, Any]:
    """The brief's offline gate: the interval's lower end above T.3's
    per-reply policy held; reversals at most 0.3 an episode; the shield no
    more often than under today."""
    est = result[estimator]
    d = est["reward"].get("policy-held", {})
    rev = est["reversals"]["policy"]["value"]
    sh_p = est["shielded"]["policy"]["value"]
    sh_t = est["shielded"]["today"]["value"]
    beats = bool(d) and d.get("low", -1) > 0
    out = {"beats_held": beats, "reversals_ok": rev <= reversal_limit,
           "shield_ok": sh_p <= sh_t + 1e-9, "reward_vs_held": d, "reversals": rev,
           "shield_policy": sh_p, "shield_today": sh_t}
    out["passed"] = bool(out["beats_held"] and out["reversals_ok"] and out["shield_ok"])
    return out


# ── does a move's value add up over the settings? ─────────────────────

_PAIRS = [(i, j, a, b) for i in range(seq.N) for j in range(i + 1, seq.N) for a in (-1, 1)
          for b in (-1, 1)]


def _pair_part(moves: np.ndarray) -> np.ndarray:
    mv = np.asarray(seq.MOVES)[moves]
    return np.stack([((mv[:, i] == a) & (mv[:, j] == b)).astype(float) for i, j, a, b in _PAIRS],
                    axis=1)


def additivity(train: seq.Transitions, test: seq.Transitions, *, n_boot: int = 500,
               seed: int = 0) -> Dict[str, Any]:
    """One step's reward from the state and the move, as ``seq``'s
    features have it (additive over the settings but for temperature's
    pairs), against the same with every pair of settings' moves crossed
    (24 more). Held-out squared error of each and the difference with an
    interval over episodes: an interval above 0 says the moves do not add
    up and an estimator that assumes they do runs off."""
    sc = seq.Scaler.fit(train.obs)

    def design(d: seq.Transitions, pairs: bool) -> np.ndarray:
        C = seq._context_rows(d.obs)
        base = np.hstack([seq.state_features(d.obs, sc, C), seq._u(*seq._parts(d.obs, sc, C),
                                                                       d.move),
                          d.shielded.astype(float)[:, None]])
        return np.hstack([base, _pair_part(d.move)]) if pairs else base

    out: Dict[str, Any] = {}
    errs = {}
    for name, pairs in (("additive", False), ("pairs", True)):
        X, Z = design(train, pairs), design(test, pairs)
        lam = np.concatenate([seq.prior(), np.ones(len(_PAIRS))]) if pairs else seq.prior()
        w = np.linalg.solve(X.T @ X + np.diag(lam), X.T @ train.reward)
        errs[name] = (test.reward - Z @ w) ** 2
        out[name] = float(np.mean(errs[name]))
    diff = errs["additive"] - errs["pairs"]
    eps_ids = np.asarray(test.episode)
    uniq = np.unique(eps_ids)
    idx = {u: np.where(eps_ids == u)[0] for u in uniq}
    rng = np.random.default_rng(seed)
    bs = []
    for _ in range(int(n_boot)):
        pick = rng.choice(uniq, size=len(uniq))
        rows = np.concatenate([idx[p] for p in pick])
        bs.append(float(np.mean(diff[rows])))
    lo, hi = np.percentile(bs, [2.5, 97.5])
    out["additive-pairs"] = {"value": float(np.mean(diff)), "low": float(lo), "high": float(hi)}
    out["adds_up"] = bool(lo <= 0)
    return out


# ── the network comparison: implicit Q-learning ───────────────────────

def expectile_loss(u: Any, tau: float) -> Any:
    """``L_2^τ(u) = |τ − 1(u < 0)| · u²`` (Kostrikov et al. 2021, §4.1),
    for a NumPy array or a torch tensor (mean taken by the caller)."""
    try:
        import torch
        if isinstance(u, torch.Tensor):
            return torch.abs(tau - (u < 0).float()) * u ** 2
    except ImportError:                                           # pragma: no cover
        pass
    u = np.asarray(u, dtype=float)
    return np.abs(tau - (u < 0).astype(float)) * u ** 2


def iql_losses(q1: Any, q2: Any, q_target_min: Any, v: Any, v_next: Any, logp: Any,
               r: Any, terminated: Any, *, gamma: float, tau: float, beta: float,
               clip: float = 100.0) -> Dict[str, Any]:
    """The three losses of IQL for one batch (NumPy arrays or torch tensors,
    one entry a transition):

    * Eq. (5): ``L_V = E[L_2^τ(Q_θ̂(s, a) − V_ψ(s))]``, with ``Q_θ̂`` the
      minimum of the two target networks (clipped double Q, appendix B);
    * Eq. (6): ``L_Q = E[(r + γ·V_ψ(s') − Q_θ(s, a))²]`` for each of the
      two networks, with no bootstrap past ``terminated``;
    * Eq. (7): the paper writes ``E[exp(β(Q_θ̂(s, a) − V_ψ(s))) · log
      π_φ(a | s)]`` as the quantity to maximise; minimised here as its
      negative, the exponentiated advantage clipped at 100 (appendix B).
    ``v`` in the Q and policy losses is held fixed (no gradient)."""
    try:
        import torch
        is_t = isinstance(v, torch.Tensor)
    except ImportError:                                           # pragma: no cover
        is_t = False
    if is_t:
        import torch
        target = r + gamma * (1.0 - terminated) * v_next.detach()
        lv = expectile_loss(q_target_min.detach() - v, tau).mean()
        lq = ((target - q1) ** 2).mean() + ((target - q2) ** 2).mean()
        wexp = torch.clamp(torch.exp(beta * (q_target_min.detach() - v.detach())), max=clip)
        lpi = -(wexp * logp).mean()
        return {"v": lv, "q": lq, "pi": lpi}
    q1, q2, qt, v, vn, lp, r, te = (np.asarray(x, dtype=float) for x in
                                    (q1, q2, q_target_min, v, v_next, logp, r, terminated))
    target = r + gamma * (1.0 - te) * vn
    lv = float(np.mean(expectile_loss(qt - v, tau)))
    lq = float(np.mean((target - q1) ** 2) + np.mean((target - q2) ** 2))
    lpi = float(-np.mean(np.minimum(np.exp(beta * (qt - v)), clip) * lp))
    return {"v": lv, "q": lq, "pi": lpi}


class IQL:
    """Implicit Q-learning on the moves (81 discrete actions): two Q
    networks and their targets (Polyak α 0.005), a value network and a
    policy, each two layers of 256 (ReLU); Adam at 3e-4; ``τ`` 0.7,
    ``β`` 3.0 (the paper's values for locomotion); ``γ`` 0.97. Input:
    ``seq.state_features`` and the shield's flag. PyTorch is imported
    here only."""

    def __init__(self, *, seed: int = 0, gamma: float = seq.GAMMA, tau: float = 0.7,
                 beta: float = 3.0, alpha: float = 0.005, lr: float = 3e-4, hidden: int = 256,
                 steps: int = 20000, batch: int = 256):
        self.seed, self.gamma, self.tau, self.beta = int(seed), float(gamma), float(tau), float(beta)
        self.alpha, self.lr, self.hidden = float(alpha), float(lr), int(hidden)
        self.steps, self.batch = int(steps), int(batch)
        self.scaler = seq.Scaler()
        self.support = seq.Support()
        self.nets: Dict[str, Any] = {}
        self.history: List[Dict[str, float]] = []

    def _mlp(self, d_in: int, d_out: int) -> Any:
        import torch.nn as nn
        return nn.Sequential(nn.Linear(d_in, self.hidden), nn.ReLU(),
                             nn.Linear(self.hidden, self.hidden), nn.ReLU(),
                             nn.Linear(self.hidden, d_out))

    def _x(self, obs: np.ndarray, shielded: Optional[np.ndarray] = None) -> np.ndarray:
        X = seq.state_features(obs, self.scaler)
        sh = np.zeros((len(X), 1)) if shielded is None else np.asarray(shielded, float)[:, None]
        return np.hstack([X, sh]).astype(np.float32)

    def fit(self, data: seq.Transitions) -> "IQL":
        import copy
        import torch
        torch.manual_seed(self.seed)
        rng = np.random.default_rng(self.seed)
        self.scaler = seq.Scaler.fit(data.obs)
        C = seq._context_rows(data.obs)
        keep = ~data.shielded
        self.support = seq.Support().add(seq._family_rows(C)[keep], seq._levels_rows(data.obs)[keep],
                                         np.asarray(seq.MOVES)[data.move][keep])
        X = torch.tensor(self._x(data.obs, data.shielded))
        NX = torch.tensor(self._x(data.next_obs))
        A = torch.tensor(data.move, dtype=torch.long)
        R = torch.tensor(data.reward, dtype=torch.float32)
        TE = torch.tensor(data.terminated.astype(np.float32))
        d = X.shape[1]
        q1, q2, v, pi = (self._mlp(d, len(seq.MOVES)), self._mlp(d, len(seq.MOVES)),
                         self._mlp(d, 1), self._mlp(d, len(seq.MOVES)))
        t1, t2 = copy.deepcopy(q1), copy.deepcopy(q2)
        for p in list(t1.parameters()) + list(t2.parameters()):
            p.requires_grad_(False)
        opt_q = torch.optim.Adam(list(q1.parameters()) + list(q2.parameters()), lr=self.lr)
        opt_v = torch.optim.Adam(v.parameters(), lr=self.lr)
        opt_pi = torch.optim.Adam(pi.parameters(), lr=self.lr)
        n = len(R)
        for step in range(self.steps):
            b = torch.tensor(rng.integers(n, size=min(self.batch, n)))
            x, nx, a, r, te = X[b], NX[b], A[b], R[b], TE[b]
            with torch.no_grad():
                qt = torch.minimum(t1(x), t2(x)).gather(1, a[:, None]).squeeze(1)
            vv = v(x).squeeze(1)
            vn = v(nx).squeeze(1)
            logp = torch.log_softmax(pi(x), dim=1).gather(1, a[:, None]).squeeze(1)
            L = iql_losses(q1(x).gather(1, a[:, None]).squeeze(1),
                           q2(x).gather(1, a[:, None]).squeeze(1), qt, vv, vn, logp, r, te,
                           gamma=self.gamma, tau=self.tau, beta=self.beta)
            opt_v.zero_grad()
            L["v"].backward()
            opt_v.step()
            opt_q.zero_grad()
            L["q"].backward()
            opt_q.step()
            opt_pi.zero_grad()
            L["pi"].backward()
            opt_pi.step()
            with torch.no_grad():
                for net, tgt in ((q1, t1), (q2, t2)):
                    for p, tp in zip(net.parameters(), tgt.parameters()):
                        tp.mul_(1 - self.alpha).add_(self.alpha * p)
            if step % 1000 == 0 or step == self.steps - 1:
                self.history.append({k: float(x.item()) for k, x in L.items()})
        self.nets = {"q1": q1, "q2": q2, "v": v, "pi": pi}
        return self

    def act(self, obs: Sequence[float], kappa: Optional[float] = None) -> seq.Step:
        """The policy's most likely allowed move."""
        import torch
        o = np.asarray(obs, dtype=float).ravel()
        lv = seq.levels_of(o)
        with torch.no_grad():
            logits = self.nets["pi"](torch.tensor(self._x(o[None, :]))).numpy()[0]
        fam = seq.family_index(o)
        mask = self.support.mask(fam, lv, seq.dwelling(o))
        logits = np.where(mask, logits, -np.inf)
        k = int(np.argmax(logits))
        mv = seq.MOVES[k]
        return seq.Step(mv, seq.target_of(lv, mv), 0.0, 0.0, "hold" if k == seq.HOLD_INDEX
                        else "move")


# ── running on an environment (scripts and tests) ─────────────────────

def run_episode(env: Any, *, first: Tuple[int, ...], first_p: float = 1.0,
                mover: Callable[[np.ndarray, Tuple[int, ...], Tuple[bool, ...]],
                                Tuple[Tuple[int, ...], float]],
                task: Any = None, engine_seed: Optional[int] = None, seed: Optional[int] = None
                ) -> Dict[str, Any]:
    """One episode on a ``SamplingEnv`` (or its ``LoggingWrapper``): the
    first segment at ``first``, then ``mover(obs, levels, dwell) -> (move,
    probability)`` between segments. Returns the totals and counts."""
    inner = env.unwrapped
    opts: Dict[str, Any] = {}
    if task is not None:
        opts["task"] = task
    if engine_seed is not None:
        opts["engine_seed"] = int(engine_seed)
    obs, _ = env.reset(seed=seed, options=opts)
    kw = {"propensity": first_p} if hasattr(env, "set_propensity") else {}
    obs, r, term, trunc, info = env.step(np.asarray(first), **kw)
    total, moves, revs, shield, n = float(r), 0, int(info.get("reversals", 0)), \
        int(bool(info.get("shielded"))), 1
    parts: Dict[str, float] = defaultdict(float)
    for k, v in (info.get("reward_parts") or {}).items():
        parts[k] += float(v)
    while not (term or trunc):
        lv = tuple(inner.limiter.current)
        dw = tuple(inner.limiter.moved_last)
        mv, p = mover(np.asarray(obs, dtype=float), lv, dw)
        kw = {"propensity": p} if hasattr(env, "set_propensity") else {}
        obs, r, term, trunc, info = env.step(np.asarray(seq.target_of(lv, mv)), **kw)
        total += float(r)
        moves += int(sum(abs(x) for x in info.get("moves", [])))
        revs += int(info.get("reversals", 0))
        shield += int(bool(info.get("shielded")))
        for k, v in (info.get("reward_parts") or {}).items():
            parts[k] += float(v)
        n += 1
    v = info.get("verdict") or {}
    return {"return": total, "moves": moves, "reversals": revs, "shielded": shield,
            "steps": n, "score": float(v.get("score", 0.0)) if isinstance(v, dict) else 0.0,
            "parts": dict(parts), "verdict": v, "text": getattr(inner, "text", "")}


def arm_mover(arm: Arm) -> Callable[..., Tuple[Tuple[int, ...], float]]:
    def mover(obs: np.ndarray, lv: Tuple[int, ...], dw: Tuple[bool, ...]):
        return seq.MOVES[arm.move(obs)], 1.0
    return mover


def behaviour_mover(behaviour: SegmentBehaviour, rng: np.random.Generator
                    ) -> Callable[..., Tuple[Tuple[int, ...], float]]:
    def mover(obs: np.ndarray, lv: Tuple[int, ...], dw: Tuple[bool, ...]):
        return behaviour.move(rng, lv, dw)
    return mover
