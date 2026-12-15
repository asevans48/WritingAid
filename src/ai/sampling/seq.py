"""The per-segment policy (piece T.4): a linear fitted-Q and its policy.

sampling_controller.md, *Stage 2: learning offline* (the per-segment
part). After the first segment (whose levels are T.3's per-reply choice),
the policy looks at the gauges between segments and may move each of the
four settings **one level, down, hold or up**: 81 joint moves
(:data:`MOVES`), "hold" for all four being the reference
(:data:`HOLD_INDEX`). A move off the grid's edge, or of a setting that
moved in the segment before (the limiter's dwell), is impossible and is
masked (:func:`move_mask`).

* :func:`state_features` ``(obs) -> x``: the state part, read from one
  observation (T.1's ``OBS_LAYOUT``, unscaled, as the environment and the
  log give it): T.2b's context (14), the segment's gauges (repetition,
  surprisal, entropy, progress, early checks; scaled by the model's own
  scaler), each setting's current level (one-hot, 17) and whether it is
  in its dwell (4).
* :func:`move_part` ``(obs, scaler) -> U``: the move part for all 81 moves
  at once, all zeros for "hold": each setting's down and up (8); those
  crossed with the repetition, surprisal and progress gauges
  (:data:`CROSS`, 8 × 4); with the setting's current level (34); with the
  task family (48); and the temperature's move crossed with each other
  setting's (12). Built as T.2b's per-reply features are, with the move in
  place of the level (T.2b's note in the brief).
* :class:`LinearFQI`: ``Q(s, m) = [x(s), u(s, m), shielded] · w``, fitted
  by repeated ridge regression onto ``r + γ · max Q(s', m')``, the max
  over the moves **seen in the data for like states** (:class:`Support`:
  each setting's direction from its current level, per task family, seen
  at least ``n_min`` times), with no bootstrap past ``terminated`` and a
  bootstrap through ``truncated``; ``γ`` 0.97. The last regression's
  posterior (``A = Λ + ΦᵀΦ``, ``σ²`` its residuals) gives the spread, as
  T.2b's model does. Shielded steps are kept as transitions, with the
  move the shield applied and a flag of their own: their reward is not
  credited to a move the policy asked for.
* :class:`SegPolicy`: **move only if a move's value beats holding by more
  than ``κ`` spreads**; otherwise hold. ``act(obs) -> Step``.
  :func:`save` / :func:`load` (one ``.npz``; ``None`` for a missing,
  unreadable or other-version file, so the caller holds).

:data:`SEQ_VERSION` stamps the features (T.2b's ``FEATURES_VERSION`` is
the per-reply model's; this one is its own). NumPy only, no Qt, no
Gymnasium, no PyTorch: the app may import it (a test hides PyTorch and
times ``act`` under 2 ms).
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, NamedTuple, Optional, Sequence, Tuple

import numpy as np

from src.ai.sampling import features, knobs, telemetry

#: Raise when the meaning or order of any feature changes; a policy file
#: of another version is refused (:func:`load` gives ``None``).
SEQ_VERSION = 1

GAMMA = 0.97
KAPPA = 1.0
N_MIN = 20
ITERATIONS = 60
PRIOR_STATE = 0.01
PRIOR_MOVE = 1.0
SIGMA2_FLOOR = 0.01

N = len(knobs.NAMES)
#: The 81 joint moves, each a tuple of -1 (down), 0 (hold), +1 (up).
MOVES: Tuple[Tuple[int, ...], ...] = tuple(itertools.product((-1, 0, 1), repeat=N))
HOLD: Tuple[int, ...] = (0,) * N
HOLD_INDEX = MOVES.index(HOLD)
_MOVE_INDEX: Dict[Tuple[int, ...], int] = {m: k for k, m in enumerate(MOVES)}
_MV = np.asarray(MOVES, dtype=int)                                   # (81, 4)

#: The gauges each move is crossed with: repetition, surprisal, progress.
CROSS: Tuple[str, ...] = ("rep4", "avg_rep4", "surp_mean", "share_used")
#: The gauges in the state part (scaled by the model's scaler).
GAUGES: Tuple[str, ...] = (
    "rep4", "avg_rep4", "distinct2", "distinct3", "longest_repeat", "loop", "copied",
    "surp_mean", "avg_surp_mean", "surp_spread", "surp_certain", "surp_change",
    "ent_mean", "avg_ent_mean", "share_used", "segment_number", "length_ratio",
    "stock_per_100", "speed_ratio",
)
_IDX = telemetry.INDEX


def move_index(move: Sequence[int]) -> int:
    return _MOVE_INDEX[tuple(int(x) for x in move)]


def levels_of(obs: Sequence[float]) -> Tuple[int, ...]:
    """The levels applied in the segment the observation follows."""
    o = np.asarray(obs, dtype=float).ravel()
    return tuple(int(round(float(o[_IDX[f"level_{n}"]]) * max(1, knobs.SIZES[i] - 1)))
                 for i, n in enumerate(knobs.NAMES))


def dwelling(obs: Sequence[float]) -> Tuple[bool, ...]:
    """Which settings moved in the segment before (the limiter holds them)."""
    o = np.asarray(obs, dtype=float).ravel()
    return tuple(abs(float(o[_IDX[f"move_{n}"]])) > 0.5 for n in knobs.NAMES)


def setting_options(level: int, size: int, dwell: bool) -> Tuple[int, ...]:
    """The moves one setting may make: hold always; down and up where the
    grid has room and the setting is not in its dwell."""
    if dwell:
        return (0,)
    out = [0]
    if level > 0:
        out.insert(0, -1)
    if level < size - 1:
        out.append(1)
    return tuple(out)


def move_mask(levels: Sequence[int], dwell: Sequence[bool]) -> np.ndarray:
    """(81,) booleans: the joint moves possible from these levels."""
    lv = knobs.check_levels(levels)
    ok = np.ones(len(MOVES), dtype=bool)
    for i in range(N):
        opts = setting_options(lv[i], knobs.SIZES[i], bool(dwell[i]))
        ok &= np.isin(_MV[:, i], opts)
    return ok


def target_of(levels: Sequence[int], move: Sequence[int]) -> Tuple[int, ...]:
    """The levels after ``move`` (checked on the grid)."""
    return knobs.check_levels([int(a) + int(b) for a, b in zip(levels, move)])


def move_of(target: Sequence[int], levels: Sequence[int]) -> Tuple[int, ...]:
    """The move from ``levels`` towards ``target``, one level at most each."""
    return tuple(int(np.sign(int(t) - int(c))) for t, c in zip(target, levels))


# ── the features ──────────────────────────────────────────────────────

@dataclass
class Scaler:
    """Mean and spread of :data:`GAUGES` (fitted on the training data)."""
    mean: np.ndarray = field(default_factory=lambda: np.zeros(len(GAUGES)))
    spread: np.ndarray = field(default_factory=lambda: np.ones(len(GAUGES)))

    @classmethod
    def fit(cls, obs: np.ndarray) -> "Scaler":
        G = np.asarray(obs, dtype=float)[:, [_IDX[g] for g in GAUGES]]
        sd = G.std(axis=0)
        return cls(G.mean(axis=0), np.where(sd > 1e-9, sd, 1.0))

    def apply(self, obs: np.ndarray) -> np.ndarray:
        """(n, len(GAUGES)) scaled gauges, held in ±5."""
        O = np.atleast_2d(np.asarray(obs, dtype=float))
        G = O[:, [_IDX[g] for g in GAUGES]]
        return np.clip((G - self.mean) / self.spread, -5.0, 5.0)


_CROSS_IN_GAUGES = [GAUGES.index(g) for g in CROSS]
_LEVEL_DIM = sum(knobs.SIZES)                                        # 17
STATE_NAMES: Tuple[str, ...] = (
    *features.CONTEXT_NAMES, *GAUGES,
    *(f"{n}@{lv}" for i, n in enumerate(knobs.NAMES) for lv in range(knobs.SIZES[i])),
    *(f"dwell_{n}" for n in knobs.NAMES),
)
STATE_DIM = len(STATE_NAMES)

_DIRS = ("down", "up")
_ONE = [(i, d) for i in range(N) for d in (-1, 1)]                  # 8 (setting, direction)
MOVE_NAMES: Tuple[str, ...] = (
    *(f"{knobs.NAMES[i]}:{_DIRS[d > 0]}" for i, d in _ONE),
    *(f"{knobs.NAMES[i]}:{_DIRS[d > 0]}×{g}" for i, d in _ONE for g in CROSS),
    *(f"{knobs.NAMES[i]}:{_DIRS[d > 0]}@{lv}" for i, d in _ONE for lv in range(knobs.SIZES[i])),
    *(f"{knobs.NAMES[i]}:{_DIRS[d > 0]}×{t}" for i, d in _ONE for t in knobs.TASKS),
    *(f"temperature:{_DIRS[a > 0]}×{knobs.NAMES[j]}:{_DIRS[b > 0]}"
      for a in (-1, 1) for j in range(1, N) for b in (-1, 1)),
)
MOVE_DIM = len(MOVE_NAMES)
#: φ = [state, move, shielded]
NAMES: Tuple[str, ...] = STATE_NAMES + MOVE_NAMES + ("shielded",)
DIM = len(NAMES)

# one-hot of (setting, direction) for each of the 81 moves: (81, 8)
_E = np.stack([(_MV[:, i] == d).astype(float) for i, d in _ONE], axis=1)
_TEMP_PAIRS = [(a, j, b) for a in (-1, 1) for j in range(1, N) for b in (-1, 1)]
_P = np.stack([((_MV[:, 0] == a) & (_MV[:, j] == b)).astype(float) for a, j, b in _TEMP_PAIRS],
              axis=1)                                                # (81, 12)


def _context_rows(O: np.ndarray) -> np.ndarray:
    return np.vstack([features.context(o) for o in O])


def _levels_rows(O: np.ndarray) -> np.ndarray:
    """(n, 4) integer levels."""
    cols = [_IDX[f"level_{n}"] for n in knobs.NAMES]
    sizes = np.array([max(1, s - 1) for s in knobs.SIZES], dtype=float)
    return np.rint(O[:, cols] * sizes).astype(int)


def _dwell_rows(O: np.ndarray) -> np.ndarray:
    cols = [_IDX[f"move_{n}"] for n in knobs.NAMES]
    return (np.abs(O[:, cols]) > 0.5)


def state_features(obs: Any, scaler: Optional[Scaler] = None,
                   contexts: Optional[np.ndarray] = None) -> np.ndarray:
    """(n, STATE_DIM) for one observation or many."""
    O = np.atleast_2d(np.asarray(obs, dtype=float))
    sc = scaler or Scaler()
    C = contexts if contexts is not None else _context_rows(O)
    L = _levels_rows(O)
    onehot = np.zeros((len(O), _LEVEL_DIM))
    off = 0
    for i, s in enumerate(knobs.SIZES):
        onehot[np.arange(len(O)), off + np.clip(L[:, i], 0, s - 1)] = 1.0
        off += s
    return np.hstack([C, sc.apply(O), onehot, _dwell_rows(O).astype(float)])


def _parts(O: np.ndarray, scaler: Optional[Scaler], C: Optional[np.ndarray] = None
           ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(G, T, LV): the crossed gauges (n, 4), the task one-hot (n, 6) and
    the levels (n, 4) of many observations."""
    O = np.atleast_2d(np.asarray(O, dtype=float))
    sc = scaler or Scaler()
    C = _context_rows(O) if C is None else np.atleast_2d(np.asarray(C, dtype=float))
    return (sc.apply(O)[:, _CROSS_IN_GAUGES], C[:, 1:1 + len(knobs.TASKS)],
            np.clip(_levels_rows(O), 0, np.array(knobs.SIZES) - 1))


_LEVEL_OFF = []                          # where each (setting, direction)'s level block starts
_off = 0
for _i, _d in _ONE:
    _LEVEL_OFF.append(_off)
    _off += knobs.SIZES[_i]
_LEVEL_BLOCK = _off                      # 34


def _u(G: np.ndarray, T: np.ndarray, LV: np.ndarray, M: np.ndarray) -> np.ndarray:
    """(n, MOVE_DIM): ``u`` of move ``M[r]`` in the state of row ``r``."""
    n = len(M)
    E = _E[M]                                                        # (n, 8)
    lev = np.zeros((n, _LEVEL_BLOCK))
    rows = np.arange(n)
    for k, (i, _d) in enumerate(_ONE):
        lev[rows, _LEVEL_OFF[k] + LV[:, i]] = E[:, k]
    return np.hstack([E, (E[:, :, None] * G[:, None, :]).reshape(n, -1), lev,
                      (E[:, :, None] * T[:, None, :]).reshape(n, -1), _P[M]])


def _q_moves(G: np.ndarray, T: np.ndarray, LV: np.ndarray, wm: np.ndarray) -> np.ndarray:
    """(n, 81): ``u(s, m) · wm`` for every state and move at once."""
    k8 = len(_ONE)
    w1 = wm[:k8]
    o = k8
    Wc = wm[o:o + k8 * len(CROSS)].reshape(k8, len(CROSS))
    o += k8 * len(CROSS)
    Wl = wm[o:o + _LEVEL_BLOCK]
    o += _LEVEL_BLOCK
    Wt = wm[o:o + k8 * len(knobs.TASKS)].reshape(k8, len(knobs.TASKS))
    o += k8 * len(knobs.TASKS)
    wp = wm[o:o + _P.shape[1]]
    a = w1[None, :] + G @ Wc.T + T @ Wt.T                            # (n, 8)
    for k, (i, _d) in enumerate(_ONE):
        a[:, k] += Wl[_LEVEL_OFF[k] + LV[:, i]]
    return a @ _E.T + (_P @ wp)[None, :]


def move_part(obs: Sequence[float], scaler: Optional[Scaler] = None,
              context: Optional[np.ndarray] = None) -> np.ndarray:
    """(81, MOVE_DIM): ``u`` for every move from one observation; the
    "hold" row is all zeros."""
    o = np.asarray(obs, dtype=float).ravel()
    C = None if context is None else np.asarray(context, dtype=float)[None, :]
    G, T, LV = _parts(o[None, :], scaler, C)
    k = len(MOVES)
    return _u(np.repeat(G, k, 0), np.repeat(T, k, 0), np.repeat(LV, k, 0), np.arange(k))


def prior() -> np.ndarray:
    """``Λ``: the state may explain what it likes; a move must earn its
    weight (T.2b's prior, with the shield's flag as a state feature)."""
    return np.concatenate([np.full(STATE_DIM, PRIOR_STATE), np.full(MOVE_DIM, PRIOR_MOVE),
                           [PRIOR_STATE]])


# ── the data's support ────────────────────────────────────────────────

class Support:
    """How often each setting moved each way from each level, per task
    family, in the data (unshielded steps only). A direction is allowed
    for like states when it was seen at least ``n_min`` times."""

    def __init__(self, n_min: int = N_MIN):
        self.n_min = int(n_min)
        self.counts = np.zeros((len(knobs.TASKS), N, max(knobs.SIZES), 3), dtype=np.int64)

    def add(self, family: np.ndarray, levels: np.ndarray, moves: np.ndarray) -> "Support":
        for f, lv, mv in zip(family, levels, moves):
            if f < 0:
                continue
            for i in range(N):
                self.counts[int(f), i, int(lv[i]), int(mv[i]) + 1] += 1
        return self

    def mask(self, family: int, levels: Sequence[int], dwell: Sequence[bool]) -> np.ndarray:
        ok = move_mask(levels, dwell)
        if family < 0:
            return ok & (np.arange(len(MOVES)) == HOLD_INDEX)
        for i in range(N):
            for d in (-1, 1):
                if self.counts[family, i, int(levels[i]), d + 1] < self.n_min:
                    ok &= _MV[:, i] != d
        return ok


def _family_rows(C: np.ndarray) -> np.ndarray:
    hot = np.atleast_2d(C)[:, 1:1 + len(knobs.TASKS)]
    return np.where(hot.max(axis=1) >= 0.5, np.argmax(hot, axis=1), -1)


def family_index(obs: Sequence[float]) -> int:
    t = features.task_of(features.context(obs))
    return knobs.TASKS.index(t) if t in knobs.TASKS else -1


# ── the transitions ───────────────────────────────────────────────────

@dataclass
class Transitions:
    """The steps after the first of each episode (the first segment's
    levels are T.3's choice, not a move). Arrays of one row a step."""
    obs: np.ndarray                    # (n, OBS_DIM) the state the move was chosen in
    move: np.ndarray                   # (n,) index into MOVES (what was applied)
    reward: np.ndarray                 # (n,)
    next_obs: np.ndarray               # (n, OBS_DIM)
    terminated: np.ndarray             # (n,) bool
    truncated: np.ndarray              # (n,) bool
    shielded: np.ndarray               # (n,) bool
    episode: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=object))

    def __len__(self) -> int:
        return int(len(self.reward))

    def take(self, rows: np.ndarray) -> "Transitions":
        return Transitions(self.obs[rows], self.move[rows], self.reward[rows],
                           self.next_obs[rows], self.terminated[rows], self.truncated[rows],
                           self.shielded[rows],
                           self.episode[rows] if len(self.episode) else self.episode)


# ── the fitted Q ──────────────────────────────────────────────────────

class LinearFQI:
    """Linear fitted-Q iteration (the brief's step 3)."""

    def __init__(self, gamma: float = GAMMA, iterations: int = ITERATIONS,
                 n_min: int = N_MIN, tol: float = 1e-5):
        self.gamma = float(gamma)
        self.iterations = int(iterations)
        self.n_min = int(n_min)
        self.tol = float(tol)
        self.scaler = Scaler()
        self.support = Support(n_min)
        self.w = np.zeros(DIM)
        self.Ainv = np.diag(1.0 / prior())
        self.sigma2 = 0.25
        self.n = 0
        self.iterations_run = 0

    def _prepare(self, data: Transitions) -> Dict[str, Any]:
        C, NC = _context_rows(data.obs), _context_rows(data.next_obs)
        X = state_features(data.obs, self.scaler, C)
        NX = state_features(data.next_obs, self.scaler, NC)
        G, T, LV = _parts(data.obs, self.scaler, C)
        NG, NT, NLV = _parts(data.next_obs, self.scaler, NC)
        nfam = _family_rows(NC)
        masks = np.stack([self.support.mask(int(f), l, d) for f, l, d in
                          zip(nfam, NLV, _dwell_rows(data.next_obs))]) if len(data) else \
            np.zeros((0, len(MOVES)), dtype=bool)
        Phi = np.hstack([X, _u(G, T, LV, np.asarray(data.move, dtype=int)),
                         np.asarray(data.shielded, dtype=float)[:, None]])
        return {"C": C, "X": X, "NX": NX, "next": (NG, NT, NLV), "masks": masks, "Phi": Phi,
                "fam": _family_rows(C), "LV": LV}

    def _next_values(self, NX: np.ndarray, nxt: Tuple[np.ndarray, ...], masks: np.ndarray
                     ) -> np.ndarray:
        """max over the allowed moves of Q(s', m') (unshielded)."""
        ws, wm = self.w[:STATE_DIM], self.w[STATE_DIM:STATE_DIM + MOVE_DIM]
        q = np.where(masks, _q_moves(*nxt, wm), -np.inf)
        best = np.max(q, axis=1)
        return NX @ ws + np.where(np.isfinite(best), best, 0.0)

    def fit(self, data: Transitions, *, verbose: bool = False) -> "LinearFQI":
        n = len(data)
        self.n = n
        if n == 0:
            return self
        self.scaler = Scaler.fit(data.obs)
        C = _context_rows(data.obs)
        keep = ~np.asarray(data.shielded, dtype=bool)
        self.support = Support(self.n_min).add(_family_rows(C)[keep],
                                               _levels_rows(data.obs)[keep],
                                               _MV[np.asarray(data.move, dtype=int)][keep])
        pre = self._prepare(data)
        Phi = pre["Phi"]
        A = Phi.T @ Phi + np.diag(prior())
        A = 0.5 * (A + A.T)
        L = np.linalg.cholesky(A)
        Linv = np.linalg.inv(L)
        Ainv = Linv.T @ Linv
        boot = ~np.asarray(data.terminated, dtype=bool)     # through truncated, not terminated
        self.w = np.zeros(DIM)
        y = np.asarray(data.reward, dtype=float)
        for it in range(self.iterations):
            y = data.reward + self.gamma * boot * self._next_values(pre["NX"], pre["next"],
                                                                     pre["masks"])
            w = Ainv @ (Phi.T @ y)
            delta = float(np.max(np.abs(w - self.w)))
            self.w = w
            self.iterations_run = it + 1
            if verbose:
                print(f"  fitted-Q iteration {it + 1}: largest change {delta:.2e}", flush=True)
            if delta < self.tol:
                break
        resid = y - Phi @ self.w
        self.sigma2 = max(SIGMA2_FLOOR, float(np.mean(resid ** 2)))
        self.Ainv = Ainv
        return self

    def targets(self, data: Transitions) -> np.ndarray:
        """``r + γ · max Q(s', m')`` under the current weights (none past
        ``terminated``; through ``truncated``): one pass, for the
        hand-worked test."""
        pre = self._prepare(data)
        return data.reward + self.gamma * (~np.asarray(data.terminated, dtype=bool)) * \
            self._next_values(pre["NX"], pre["next"], pre["masks"])

    def q(self, obs: Sequence[float]) -> np.ndarray:
        """Q(s, m) for all 81 moves (unshielded)."""
        o = np.asarray(obs, dtype=float).ravel()
        c = features.context(o)
        x = state_features(o, self.scaler, c[None, :])[0]
        return x @ self.w[:STATE_DIM] + move_part(o, self.scaler, c) @ \
            self.w[STATE_DIM:STATE_DIM + MOVE_DIM]


# ── the policy ────────────────────────────────────────────────────────

class Step(NamedTuple):
    move: Tuple[int, ...]
    target: Tuple[int, ...]             # the levels to ask the limiter for
    gain: float                         # Q(move) − Q(hold)
    spread: float
    why: str = ""                       # "hold" | "move" | "edge" (nothing allowed)


class SegPolicy:
    """Move only if a move beats holding by more than ``κ`` spreads."""

    name = "seq-fqi"

    def __init__(self, w: np.ndarray, Ainv: np.ndarray, sigma2: float, scaler: Scaler,
                 support: Support, *, kappa: float = KAPPA, margin: float = 0.0, run: str = ""):
        self.w = np.asarray(w, dtype=float)
        self.wm = self.w[STATE_DIM:STATE_DIM + MOVE_DIM]
        Am = np.asarray(Ainv, dtype=float)[STATE_DIM:STATE_DIM + MOVE_DIM,
                                          STATE_DIM:STATE_DIM + MOVE_DIM]
        self.Ainv = np.asarray(Ainv, dtype=float)
        self._Am = 0.5 * (Am + Am.T)
        self.sigma = math.sqrt(max(SIGMA2_FLOOR, float(sigma2)))
        self.scaler = scaler
        self.support = support
        self.kappa = float(kappa)
        self.margin = float(margin)
        self.run = run

    @classmethod
    def from_fqi(cls, fqi: LinearFQI, **kw: Any) -> "SegPolicy":
        return cls(fqi.w, fqi.Ainv, fqi.sigma2, fqi.scaler, fqi.support, **kw)

    def gains(self, obs: Sequence[float]) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """(gain, spread, allowed) for all 81 moves."""
        o = np.asarray(obs, dtype=float).ravel()
        c = features.context(o)
        U = move_part(o, self.scaler, c)
        gain = U @ self.wm
        spread = self.sigma * np.sqrt(np.maximum(((U @ self._Am) * U).sum(axis=1), 0.0))
        t = features.task_of(c)
        fam = knobs.TASKS.index(t) if t in knobs.TASKS else -1
        allowed = self.support.mask(fam, levels_of(o), dwelling(o))
        return gain, spread, allowed

    def act(self, obs: Sequence[float], kappa: Optional[float] = None) -> Step:
        o = np.asarray(obs, dtype=float).ravel()
        lv = levels_of(o)
        gain, spread, allowed = self.gains(o)
        k = self.kappa if kappa is None else float(kappa)
        score = np.where(allowed, gain - k * spread, -np.inf)
        score[HOLD_INDEX] = -np.inf
        best = int(np.argmax(score))
        if not np.isfinite(score[best]) or score[best] <= self.margin:
            return Step(HOLD, lv, 0.0, 0.0, "hold")
        mv = MOVES[best]
        return Step(mv, target_of(lv, mv), float(gain[best]), float(spread[best]), "move")

    def probs(self, obs: Sequence[float]) -> np.ndarray:
        """(81,) the deterministic policy as probabilities."""
        p = np.zeros(len(MOVES))
        p[move_index(self.act(obs).move)] = 1.0
        return p


class Hold:
    """Hold every setting (T.3's per-reply choice kept for the reply)."""

    name = "hold"
    run = ""

    def act(self, obs: Sequence[float], kappa: Optional[float] = None) -> Step:
        lv = levels_of(obs)
        return Step(HOLD, lv, 0.0, 0.0, "hold")


# ── keeping it ────────────────────────────────────────────────────────

def save(policy: SegPolicy, path: Any, run: str = "", extra: Optional[Mapping[str, Any]] = None
         ) -> bool:
    """One ``.npz``, written beside and swapped in."""
    path = Path(path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        arrays = {"seq_version": np.array([SEQ_VERSION]),
                  "obs_version": np.array([telemetry.OBS_VERSION]),
                  "features_version": np.array([features.FEATURES_VERSION]),
                  "w": policy.w, "Ainv": policy.Ainv, "sigma2": np.array([policy.sigma ** 2]),
                  "scaler_mean": policy.scaler.mean, "scaler_spread": policy.scaler.spread,
                  "support": policy.support.counts, "n_min": np.array([policy.support.n_min]),
                  "kappa": np.array([policy.kappa]), "margin": np.array([policy.margin]),
                  "run": np.array([run or policy.run])}
        for k, v in (extra or {}).items():
            arrays[k] = np.asarray(v)
        tmp = path.with_name(path.name + ".tmp.npz")
        np.savez(tmp, **arrays)
        tmp.replace(path)
        return True
    except Exception:                                        # noqa: BLE001
        return False


def load(path: Any) -> Optional[SegPolicy]:
    """The policy kept at ``path``, or ``None`` (missing, unreadable, or of
    another :data:`SEQ_VERSION`, ``OBS_VERSION`` or features version)."""
    try:
        with np.load(Path(path), allow_pickle=False) as z:
            if int(z["seq_version"][0]) != SEQ_VERSION or \
                    int(z["obs_version"][0]) != telemetry.OBS_VERSION or \
                    int(z["features_version"][0]) != features.FEATURES_VERSION:
                return None
            w = np.asarray(z["w"], dtype=float)
            Ainv = np.asarray(z["Ainv"], dtype=float)
            if w.shape != (DIM,) or Ainv.shape != (DIM, DIM):
                return None
            sup = Support(int(z["n_min"][0]))
            counts = np.asarray(z["support"], dtype=np.int64)
            if counts.shape != sup.counts.shape:
                return None
            sup.counts = counts
            sc = Scaler(np.asarray(z["scaler_mean"], dtype=float),
                        np.asarray(z["scaler_spread"], dtype=float))
            if sc.mean.shape != (len(GAUGES),):
                return None
            return SegPolicy(w, Ainv, float(z["sigma2"][0]), sc, sup,
                             kappa=float(z["kappa"][0]), margin=float(z["margin"][0]),
                             run=str(z["run"][0]))
    except Exception:                                        # noqa: BLE001
        return None


__all__ = ["SEQ_VERSION", "MOVES", "HOLD", "HOLD_INDEX", "move_mask", "move_index",
           "target_of", "move_of", "levels_of", "dwelling", "setting_options",
           "state_features", "move_part", "Scaler", "Support", "Transitions", "LinearFQI",
           "SegPolicy", "Hold", "Step", "save", "load", "prior", "GAMMA", "KAPPA"]
