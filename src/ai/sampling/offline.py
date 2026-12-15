"""Explored offline, judged without running anything (piece T.3).

**Imported by the scripts and their tests only, never by the app** (a
test checks): it may use scikit-learn, which the app does not.

* :class:`Uniform`: the behaviour policy. Each setting's level uniformly
  at random, so every one of the 320 actions has probability
  :data:`BEHAVIOUR_P` (1/320), logged with it.
* :func:`one_reply`: one reply at given settings, scored exactly as a
  one-step ``SamplingEnv`` episode scores it
  (the live A/B's way in, which also sends settings that are not on the
  grid, such as A.40's "sampling" way).
* :class:`Data` and :func:`data_from`: logged one-decision episodes as
  arrays (context, action, reward, the action's probability, the prompt
  it was asked on).
* The estimators, each checked against the textbook formula (Dudík,
  Langford and Li 2011, *Doubly robust policy evaluation and learning*;
  Precup, Sutton and Singh 2000 for the weighted form). For a target
  policy ``π`` and logged ``(c_i, a_i, r_i, p_i)``, ``w_i = π(a_i|c_i)/p_i``:

      IPS = (1/n) Σ w_i r_i
      WIS = Σ w_i r_i / Σ w_i
      DR  = (1/n) Σ [ Σ_a π(a|c_i) q̂(c_i, a) + w_i (r_i − q̂(c_i, a_i)) ]

  with ``q̂`` the reward model (the linear model's own prediction).
  **With 320 actions at 1/320 each those weights are 0 or 320**, and on a
  few hundred held-out episodes the intervals are too wide to tell any
  gain (on the fake engine, ±0.5 round a true +0.27). The behaviour
  policy picks each setting independently, so the **pseudo-inverse**
  estimator for combinatorial actions applies (Swaminathan et al. 2017,
  *Off-policy evaluation for slate recommendation*):
  ``Γ_i = Σ_j π_j(a_ij|c_i)/μ_j(a_ij) − (K − 1)`` (weights −3 to 14),
  unbiased when the reward adds up over the settings; and its doubly
  robust form ``DR-PI = (1/n) Σ [Σ_a π(a|c_i) q̂(c_i,a) + Γ_i (r_i − q̂(c_i,a_i))]``,
  unbiased when either the model is right or its residuals add up. The
  first gate reads DR-PI (:data:`GATE_ESTIMATE`); all five are reported.
  :func:`evaluate` gives each with a 95% bootstrap interval, resampling
  **prompts** (episodes on one prompt are not independent), and the
  difference from a reference policy (*today*) in the same resamples, so
  the difference's interval is paired.
* :func:`trees`: the comparison. Five boosted regressors
  (``HistGradientBoostingRegressor``) on bootstrap samples of the same
  inputs; their held-out error against the linear model's with a
  bootstrap interval; and the pairs of inputs they join that
  ``features`` lacks (from partial dependence: what is left of the two
  inputs' joint effect once each one's own effect is taken out).
* :func:`passes_offline` and :func:`passes_ab`: the two gates.

No Qt, no Gymnasium.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import numpy as np

from src.ai.sampling import features, knobs, telemetry
from src.ai.sampling.reward import RewardConfig

N_ACTIONS = len(features.ALL)                      # 320
BEHAVIOUR_P = 1.0 / N_ACTIONS
BEHAVIOUR = "explore-v1"
END_PARTS = ("verifier", "length_band", "finished", "hard_failure")


# ── the behaviour policy ──────────────────────────────────────────────

class Uniform:
    """Each setting's level uniformly at random: every action 1/320."""

    name = BEHAVIOUR

    def act(self, rng: np.random.Generator) -> Tuple[Tuple[int, ...], float]:
        levels = tuple(int(rng.integers(n)) for n in knobs.SIZES)
        return levels, BEHAVIOUR_P

    @staticmethod
    def probability(levels: Sequence[int]) -> float:
        knobs.check_levels(levels)
        return BEHAVIOUR_P


# ── one reply, scored as the environment scores it ────────────────────

def one_reply(engine: Any, task: Any, settings: knobs.Settings, *,
              verifier: Optional[Callable[[Any, str, str], Any]] = None,
              reward: Optional[RewardConfig] = None, seed: int = 0) -> Dict[str, Any]:
    """Write one reply to ``task`` at ``settings`` (any values, on the grid
    or not) and score it exactly as a one-step ``SamplingEnv`` episode
    does: ``R_end``'s parts, the verdict and its parts, the gauges and the
    speed. Returns plain numbers and the text (invented: the caller keeps
    it beside its run or drops it)."""
    cfg = reward or RewardConfig()
    t0 = time.perf_counter()
    engine.start(task.request, seed=int(seed))
    try:
        seg = engine.write(settings, int(task.max_tokens))
    finally:
        try:
            engine.close()
        except Exception:                                         # noqa: BLE001
            pass
    took = time.perf_counter() - t0
    g = telemetry.Telemetry(task.task, max_tokens=task.max_tokens, prompt=task.prompt,
                            engine=getattr(engine, "gauge_engine", "box"), kind=task.kind)
    g.add(seg)
    finished = bool(seg.finished)
    finish = "stop" if finished else "length"
    if verifier is not None:
        verdict = verifier(task, g.text, finish)
    elif callable(getattr(engine, "verify", None)):
        verdict = engine.verify(task.request, g.text, finish)
    else:
        from src.ai.sampling import verify
        verdict = verify.verify(task.task, g.text, finish=finish)
    total, parts = cfg.end(verdict, length_ratio=g.tokens / max(1, task.length),
                           finished=finished)
    n = g.tokens
    tps = float((seg.timings or {}).get("tokens_per_s") or 0.0)
    return {"reward": float(total), "reward_parts": dict(parts),
            "verdict": verdict.as_dict(), "score": float(verdict.score),
            "hard_failure": bool(verdict.hard_failure), "tokens": int(n),
            "finished": finished, "seconds": round(took, 3), "tokens_per_s": tps,
            "surprisal": float(g.last().get("surp_mean", 0.0)), "text": g.text}


# ── logged episodes as arrays ─────────────────────────────────────────

@dataclass
class Data:
    """One row per one-decision episode."""
    c: np.ndarray                       # (n, CONTEXT_DIM)
    levels: np.ndarray                  # (n, 4)
    a: np.ndarray                       # (n,) the action's index in features.ALL
    r: np.ndarray                       # (n,) R_end
    p: np.ndarray                       # (n,) the logged probability of the action
    group: np.ndarray                   # (n,) the prompt each was asked on
    family: List[str] = field(default_factory=list)
    parts: List[Dict[str, float]] = field(default_factory=list)       # verdict parts
    score: np.ndarray = field(default_factory=lambda: np.zeros(0))  # verdict score V
    episode: List[str] = field(default_factory=list)

    def __len__(self) -> int:
        return int(self.r.size)

    def take(self, mask: np.ndarray) -> "Data":
        idx = np.flatnonzero(mask)
        return Data(self.c[idx], self.levels[idx], self.a[idx], self.r[idx], self.p[idx],
                    self.group[idx], [self.family[i] for i in idx],
                    [self.parts[i] for i in idx], self.score[idx],
                    [self.episode[i] for i in idx])

    @staticmethod
    def join(*parts: "Data") -> "Data":
        parts = tuple(d for d in parts if d is not None and len(d))
        if not parts:
            return empty()
        return Data(np.vstack([d.c for d in parts]), np.vstack([d.levels for d in parts]),
                    np.concatenate([d.a for d in parts]), np.concatenate([d.r for d in parts]),
                    np.concatenate([d.p for d in parts]),
                    np.concatenate([d.group for d in parts]),
                    sum((d.family for d in parts), []), sum((d.parts for d in parts), []),
                    np.concatenate([d.score for d in parts]),
                    sum((d.episode for d in parts), []))


def empty() -> Data:
    return Data(np.zeros((0, features.CONTEXT_DIM)), np.zeros((0, 4), dtype=int),
                np.zeros(0, dtype=int), np.zeros(0), np.zeros(0), np.zeros(0, dtype=object),
                [], [], np.zeros(0), [])


def data_from(steps: Iterable[Dict[str, Any]], groups: Mapping[str, str], *,
              b: float = 0.0) -> Data:
    """Logged steps (``log.read``'s rows; one step an episode) to
    :class:`Data`. ``groups`` maps an episode's id to the prompt it was
    asked on (the run keeps it beside the log); an episode with none is
    left out. ``b`` is taken off the verifier part (the baseline: the
    same for every action, so it moves no choice)."""
    rows: Dict[str, List[Dict[str, Any]]] = {}
    for s in steps:
        if isinstance(s, dict) and s.get("episode"):
            rows.setdefault(str(s["episode"]), []).append(s)
    C, L, A, R, P, G, F, PT, V, E = [], [], [], [], [], [], [], [], [], []
    for ep, rs in rows.items():
        rs.sort(key=lambda x: int(x.get("step") or 0))
        first, last = rs[0], rs[-1]
        g = groups.get(ep)
        if g is None or not (last.get("terminated") or last.get("truncated")):
            continue
        try:
            engine = first.get("engine") if first.get("engine") in ("box", "mlx") else None
            c = features.context(first["obs"], engine=engine)
            lv = knobs.check_levels(first.get("applied") or first.get("target"))
            p = float(first.get("propensity"))
        except (KeyError, TypeError, ValueError):
            continue
        parts = last.get("reward_parts") or {}
        r = float(sum(float(parts.get(k, 0.0) or 0.0) for k in END_PARTS)) - float(b)
        verdict = last.get("verdict") or {}
        C.append(c)
        L.append(lv)
        A.append(features.index_of(lv))
        R.append(r)
        P.append(p)
        G.append(str(g))
        F.append(str(first.get("task") or ""))
        PT.append(dict(verdict.get("parts") or {}))
        V.append(float(verdict.get("score") or 0.0))
        E.append(ep)
    if not C:
        return empty()
    return Data(np.vstack(C), np.asarray(L, dtype=int), np.asarray(A, dtype=int),
                np.asarray(R, dtype=float), np.asarray(P, dtype=float),
                np.asarray(G, dtype=object), F, PT, np.asarray(V, dtype=float), E)


# ── what a policy does, as probabilities ──────────────────────────────

def deterministic(actions: Sequence[int]) -> np.ndarray:
    """(n, 320) one-hot from each episode's chosen action index."""
    a = np.asarray(actions, dtype=int)
    out = np.zeros((a.size, N_ACTIONS))
    out[np.arange(a.size), a] = 1.0
    return out


def today_probs(n: int) -> np.ndarray:
    return deterministic([features.TODAY_INDEX] * int(n))


def policy_probs(pol: Any, C: np.ndarray) -> np.ndarray:
    """A policy with ``act(c)`` (``LinearPolicy``, ``Fixed``) taken as it
    would act without trying anything: one action per context."""
    return deterministic([features.index_of(pol.act(c).levels) for c in np.atleast_2d(C)])


#: A.40's "sampling" way: three versions at 0.9, 1.0 and 1.05, ``top_p``
#: 0.95, ``min_p`` 0.05 (``draft_way.WAYS["sampling"]``).
SAMPLING_TEMPS = (0.9, 1.0, 1.05)
SAMPLING_TOP_P = 0.95
SAMPLING_MIN_P = 0.05


def sampling_way_settings(k: int) -> knobs.Settings:
    """The exact settings of the "sampling" way's ``k``-th draw (its
    three temperatures in turn)."""
    return knobs.Settings(temperature=SAMPLING_TEMPS[int(k) % len(SAMPLING_TEMPS)],
                          top_p=SAMPLING_TOP_P, min_p=SAMPLING_MIN_P)


def nearest_level(temperature: float, base: float) -> int:
    """The grid's temperature level nearest ``temperature`` for a task
    whose own is ``base`` (ties go to the lower level)."""
    vals = [knobs.settings_of((i, 3, 0, 0), base).temperature
            for i in range(knobs.SIZES[0])]
    return int(np.argmin([abs(v - temperature) for v in vals]))


def sampling_way_probs(n: int, base: float) -> np.ndarray:
    """Offline, the "sampling" way is stood for by its nearest levels:
    each of its three temperatures a third of the time, ``top_p`` 0.95,
    ``min_p`` 0.05, no penalty."""
    row = np.zeros(N_ACTIONS)
    tp = knobs.LEVELS["top_p"].index(SAMPLING_TOP_P)
    mp = knobs.LEVELS["min_p"].index(SAMPLING_MIN_P)
    for t in SAMPLING_TEMPS:
        row[features.index_of((nearest_level(t, base), tp, mp, 0))] += 1.0 / len(SAMPLING_TEMPS)
    return np.tile(row, (int(n), 1))


# ── the reward model's predictions ────────────────────────────────────

def q_matrix(model: Any, C: np.ndarray) -> np.ndarray:
    """(n, 320): the verifier head's predicted reward of every action in
    each context (``φ(c, a)·w``)."""
    w = model.verifier.mean()
    k = features.CONTEXT_DIM
    out = np.empty((len(C), N_ACTIONS))
    for i, c in enumerate(np.atleast_2d(C)):
        out[i] = float(c @ w[:k]) + features.action_matrix(c) @ w[k:]
    return out


# ── the estimators ────────────────────────────────────────────────────

#: The behaviour policy's chance of each level of each setting (uniform).
SLOT_P = tuple(1.0 / n for n in knobs.SIZES)
_ALL = np.asarray(features.ALL)                         # (320, 4)


def marginals(probs: np.ndarray) -> List[np.ndarray]:
    """For each setting, the target policy's chance of each of its levels:
    (n, levels) per setting."""
    return [np.stack([probs[:, _ALL[:, j] == lv].sum(axis=1) for lv in range(n)], axis=1)
            for j, n in enumerate(knobs.SIZES)]


def pi_weights(d: Data, probs: np.ndarray) -> np.ndarray:
    """The pseudo-inverse weight of each logged episode (Swaminathan et al.
    2017, *Off-policy evaluation for slate recommendation*): for a
    behaviour policy that picks each of the ``K`` settings independently
    (here uniformly), ``Γ_i = Σ_j π_j(a_ij|c_i) / μ_j(a_ij) − (K − 1)``,
    with ``π_j`` the target's chance of that level of setting ``j``.
    Unbiased when the reward adds up over the settings; its weights run
    from −3 to 14, not 0 to 320."""
    marg = marginals(probs)
    n = len(d)
    g = np.zeros(n)
    for j, m in enumerate(marg):
        g += m[np.arange(n), d.levels[:, j]] / SLOT_P[j]
    return g - (len(knobs.SIZES) - 1)


def _terms(d: Data, probs: np.ndarray, q: Optional[np.ndarray]) -> Dict[str, np.ndarray]:
    n = len(d)
    pi_a = probs[np.arange(n), d.a]
    w = pi_a / d.p
    out = {"w": w, "wr": w * d.r}
    uniform = bool(n) and bool(np.allclose(d.p, BEHAVIOUR_P))
    if uniform:
        g = pi_weights(d, probs)
        out["gr"] = g * d.r
    if q is not None:
        dm = np.sum(probs * q, axis=1)
        resid = d.r - q[np.arange(n), d.a]
        out["dr"] = dm + w * resid
        out["dm"] = dm
        if uniform:
            out["drpi"] = dm + g * resid
    return out


def ips(d: Data, probs: np.ndarray) -> float:
    t = _terms(d, probs, None)
    return float(np.mean(t["wr"])) if len(d) else float("nan")


def wis(d: Data, probs: np.ndarray) -> float:
    t = _terms(d, probs, None)
    s = float(np.sum(t["w"]))
    return float(np.sum(t["wr"]) / s) if s > 0 else float("nan")


def dr(d: Data, probs: np.ndarray, q: np.ndarray) -> float:
    return float(np.mean(_terms(d, probs, q)["dr"])) if len(d) else float("nan")


def pi(d: Data, probs: np.ndarray) -> float:
    """The pseudo-inverse estimate (behaviour data only)."""
    t = _terms(d, probs, None)
    return float(np.mean(t["gr"])) if "gr" in t else float("nan")


def dr_pi(d: Data, probs: np.ndarray, q: np.ndarray) -> float:
    """Doubly robust with pseudo-inverse weights: the reward model's
    value of the target, corrected by the residuals weighted by ``Γ``.
    Unbiased when the model is right or its residuals add up over the
    settings."""
    t = _terms(d, probs, q)
    return float(np.mean(t["drpi"])) if "drpi" in t else float("nan")


ESTIMATORS = ("ips", "wis", "dr", "pi", "dr_pi")


def _group_index(groups: np.ndarray) -> Tuple[np.ndarray, int]:
    names, idx = np.unique(np.asarray(groups, dtype=str), return_inverse=True)
    return idx, len(names)


def _sums(idx: np.ndarray, k: int, x: np.ndarray) -> np.ndarray:
    return np.bincount(idx, weights=x, minlength=k)


def evaluate(d: Data, policies: Mapping[str, np.ndarray], q: Optional[np.ndarray] = None, *,
             reference: str = "today", on_policy: Optional[Mapping[str, Data]] = None,
             n_boot: int = 2000, seed: int = 0, level: float = 0.95) -> Dict[str, Any]:
    """Each policy's value by IPS, WIS and DR (DR only with ``q``), each
    with a ``level`` bootstrap interval over prompts, and its difference
    from ``reference`` in the same resamples.

    ``on_policy`` (name → :class:`Data` of episodes run at that policy's
    own settings on the same prompts) adds a plain mean for that policy,
    resampled with the same prompts: for *today*, run at its own settings,
    it is the tighter figure, and it checks the estimators on real data."""
    if not len(d):
        return {"n": 0}
    names = list(policies)
    pooled = list(d.group) + sum((list(o.group) for o in (on_policy or {}).values()), [])
    gnames = np.unique(np.asarray(pooled, dtype=str))
    gpos = {g: i for i, g in enumerate(gnames)}
    k = len(gnames)
    idx = np.asarray([gpos[str(g)] for g in d.group])
    nper = _sums(idx, k, np.ones(len(d)))
    stats: Dict[str, Dict[str, np.ndarray]] = {}
    for name in names:
        t = _terms(d, policies[name], q)
        stats[name] = {key: _sums(idx, k, v) for key, v in t.items()}
    onp: Dict[str, Tuple[np.ndarray, np.ndarray]] = {}
    for name, od in (on_policy or {}).items():
        oi = np.asarray([gpos[str(g)] for g in od.group])
        onp[name] = (_sums(oi, k, od.r), _sums(oi, k, np.ones(len(od))))

    def values(weights: np.ndarray) -> Dict[str, Dict[str, float]]:
        n = float(weights @ nper)
        out: Dict[str, Dict[str, float]] = {}
        for name in names:
            s = stats[name]
            sw = float(weights @ s["w"])
            v = {"ips": float(weights @ s["wr"]) / n if n else float("nan"),
                 "wis": float(weights @ s["wr"]) / sw if sw > 0 else float("nan")}
            if "dr" in s:
                v["dr"] = float(weights @ s["dr"]) / n if n else float("nan")
                v["dm"] = float(weights @ s["dm"]) / n if n else float("nan")
            if "gr" in s:
                v["pi"] = float(weights @ s["gr"]) / n if n else float("nan")
            if "drpi" in s:
                v["dr_pi"] = float(weights @ s["drpi"]) / n if n else float("nan")
            out[name] = v
        for name, (sr, sn) in onp.items():
            m = float(weights @ sn)
            out.setdefault(name, {})["mean"] = float(weights @ sr) / m if m else float("nan")
        return out

    point = values(np.ones(k))
    rng = np.random.default_rng(seed)
    boots: List[Dict[str, Dict[str, float]]] = []
    for _ in range(int(n_boot)):
        wts = np.bincount(rng.integers(0, k, k), minlength=k).astype(float)
        boots.append(values(wts))
    lo_q, hi_q = (1 - level) / 2, 1 - (1 - level) / 2

    def interval(get: Callable[[Dict[str, Dict[str, float]]], float]) -> Tuple[float, float]:
        xs = np.asarray([get(b) for b in boots], dtype=float)
        xs = xs[np.isfinite(xs)]
        if not xs.size:
            return float("nan"), float("nan")
        return float(np.quantile(xs, lo_q)), float(np.quantile(xs, hi_q))

    result: Dict[str, Any] = {"n": len(d), "prompts": int(np.sum(nper > 0)),
                              "matched": {}, "values": {}, "differences": {}}
    for name in names:
        result["matched"][name] = int(np.sum(policies[name][np.arange(len(d)), d.a] > 0))
    for name, v in point.items():
        result["values"][name] = {}
        for est, x in v.items():
            lo, hi = interval(lambda b, name=name, est=est: b.get(name, {}).get(est, np.nan))
            result["values"][name][est] = {"value": x, "low": lo, "high": hi}
    if reference in point:
        for name in point:
            if name == reference:
                continue
            result["differences"][name] = {}
            for est in point[name]:
                ref_est = est
                if ref_est not in point[reference]:
                    continue
                diff = point[name][est] - point[reference][ref_est]
                lo, hi = interval(lambda b, name=name, est=est, r=ref_est:
                                  b.get(name, {}).get(est, np.nan)
                                  - b.get(reference, {}).get(r, np.nan))
                result["differences"][name][est] = {"value": diff, "low": lo, "high": hi}
            # against today run at its own settings, the tighter reference
            for est in ("dr", "dr_pi"):
                if "mean" in point[reference] and est in point[name]:
                    diff = point[name][est] - point[reference]["mean"]
                    lo, hi = interval(lambda b, name=name, est=est:
                                      b.get(name, {}).get(est, np.nan)
                                      - b.get(reference, {}).get("mean", np.nan))
                    result["differences"][name][f"{est}_vs_run"] = {
                        "value": diff, "low": lo, "high": hi}
    return result


#: The estimate the first gate reads, in order of preference.
GATE_ESTIMATE = ("dr_pi", "dr")


def passes_offline(result: Mapping[str, Any], name: str = "policy",
                   estimate: Optional[str] = None) -> bool:
    """The first gate: the lower end of the 95% interval of the policy's
    value less *today*'s is above 0, by the doubly robust estimate with
    pseudo-inverse weights (plain doubly robust when the data is not the
    uniform behaviour's). *Today* is today's own estimate from the same
    episodes, so the difference is paired. (Against *today* run at its own
    settings, ``…_vs_run``, is reported beside it: those runs are other
    replies, so the pairing is by prompt only.)"""
    diffs = (result.get("differences") or {}).get(name) or {}
    for est in ((estimate,) if estimate else GATE_ESTIMATE):
        got = diffs.get(est)
        if got:
            return math.isfinite(got["low"]) and got["low"] > 0.0
    return False


# ── the live A/B's verdict ────────────────────────────────────────────

def paired(a: Mapping[str, Sequence[float]], b: Mapping[str, Sequence[float]], *,
           n_boot: int = 2000, seed: int = 0, level: float = 0.95) -> Dict[str, float]:
    """``a`` and ``b``: prompt → the values of its draws in each arm. The
    mean difference (per prompt, then over prompts) with a bootstrap
    interval over prompts."""
    keys = [k for k in a if k in b and len(a[k]) and len(b[k])]
    if not keys:
        return {"value": float("nan"), "low": float("nan"), "high": float("nan"), "prompts": 0}
    d = np.asarray([float(np.mean(a[k])) - float(np.mean(b[k])) for k in keys])
    rng = np.random.default_rng(seed)
    bs = np.asarray([d[rng.integers(0, d.size, d.size)].mean() for _ in range(int(n_boot))])
    lo, hi = np.quantile(bs, [(1 - level) / 2, 1 - (1 - level) / 2])
    return {"value": float(d.mean()), "low": float(lo), "high": float(hi), "prompts": len(keys)}


def passes_ab(diffs: Mapping[str, Mapping[str, float]], *,
              higher_better: Optional[Mapping[str, bool]] = None) -> Tuple[bool, List[str],
                                                                            List[str]]:
    """The live gate: no part worse beyond noise (the interval wholly on
    the wrong side of 0) and at least one better beyond it. ``diffs`` is
    part → :func:`paired`'s result (policy less the other arm); a part
    where lower is better is named in ``higher_better`` as False.
    Returns (passed, the parts better, the parts worse)."""
    better, worse = [], []
    for part, d in diffs.items():
        if not d or not math.isfinite(float(d.get("low", float("nan")))):
            continue
        up = True if higher_better is None else bool(higher_better.get(part, True))
        lo, hi = float(d["low"]), float(d["high"])
        if (lo > 0 and up) or (hi < 0 and not up):
            better.append(part)
        elif (hi < 0 and up) or (lo > 0 and not up):
            worse.append(part)
    return (not worse and bool(better)), better, worse


# ── the tree comparison ───────────────────────────────────────────────

#: The inputs the trees see: the context and the four levels as numbers.
INPUT_NAMES: Tuple[str, ...] = features.CONTEXT_NAMES + tuple(knobs.NAMES)
_LEVEL_COL = {n: features.CONTEXT_DIM + i for i, n in enumerate(knobs.NAMES)}


def inputs(d: Data) -> np.ndarray:
    return np.hstack([d.c, d.levels.astype(float)])


#: Pairs of inputs whose joint effect ``features`` already holds (crossed
#: terms): temperature with each other setting, any setting with the
#: length asked for, with the prompt's length (version 2) or with the task
#: family.
def _in_features(a: str, b: str) -> bool:
    pair = {a, b}
    settings = set(knobs.NAMES)
    if len(pair & settings) == 2:
        return "temperature" in pair
    if len(pair & settings) == 1:
        other = (pair - settings).pop()
        return other in ("log_length", "log_prompt") or other.startswith("task=")
    return True


#: The candidate pairs: every two settings, and each setting with each
#: context number that varies within a family (the prompt's length, the
#: length asked for, the version).
CANDIDATE_CONTEXT = ("log_length", "log_prompt", "version")


def candidate_pairs() -> List[Tuple[str, str]]:
    out: List[Tuple[str, str]] = []
    names = list(knobs.NAMES)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            out.append((a, b))
    for a in names:
        for b in CANDIDATE_CONTEXT:
            out.append((a, b))
    return out


def _grid(X: np.ndarray, col: int) -> np.ndarray:
    name = INPUT_NAMES[col]
    if name in knobs.NAMES:
        return np.arange(knobs.SIZES[knobs.NAMES.index(name)], dtype=float)
    vals = np.unique(X[:, col])
    if vals.size <= 5:
        return vals
    return np.unique(np.quantile(X[:, col], [0.1, 0.3, 0.5, 0.7, 0.9]))


def interaction_size(predict: Callable[[np.ndarray], np.ndarray], X: np.ndarray,
                     a: int, b: int) -> float:
    """How much two inputs act together, in the reward's own units: the
    spread, over the grid of the two, of their joint partial dependence
    less each one's own (Friedman and Popescu 2008's H, unnormalised)."""
    ga, gb = _grid(X, a), _grid(X, b)
    if ga.size < 2 or gb.size < 2:
        return 0.0
    pd = np.zeros((ga.size, gb.size))
    for i, va in enumerate(ga):
        for j, vb in enumerate(gb):
            Z = X.copy()
            Z[:, a] = va
            Z[:, b] = vb
            pd[i, j] = float(np.mean(predict(Z)))
    pd -= pd.mean()
    rest = pd - pd.mean(axis=1, keepdims=True) - pd.mean(axis=0, keepdims=True)
    return float(np.sqrt(np.mean(rest ** 2)))


def trees(train: Data, test: Data, linear_test: np.ndarray, *, n: int = 5, seed: int = 0,
          n_boot: int = 2000, min_size: Optional[float] = None, sample: int = 400
          ) -> Dict[str, Any]:
    """The comparison (offline only; the trees are never kept).

    ``n`` boosted regressors on bootstrap samples of ``train``, on the
    context and the four levels; their mean predicts ``test``.
    ``better`` is true when the linear model's squared error less the
    trees' is above 0 at the low end of its interval (resampling the test
    prompts). Every candidate pair's :func:`interaction_size` is reported;
    ``found`` lists the pairs ``features`` lacks whose size is at least
    ``min_size`` (by default a tenth of the test reward's spread, and not
    under 0.01), and only when the trees are better."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    rng = np.random.default_rng(seed)
    Xtr, Xte = inputs(train), inputs(test)
    models = []
    for k in range(int(n)):
        pick = rng.integers(0, len(train), len(train))
        m = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_leaf_nodes=15,
                                          min_samples_leaf=20, l2_regularization=1.0,
                                          random_state=int(seed) + k)
        m.fit(Xtr[pick], train.r[pick])
        models.append(m)

    def predict(Z: np.ndarray) -> np.ndarray:
        return np.mean([m.predict(Z) for m in models], axis=0)

    tree_te = predict(Xte)
    err_lin = (test.r - np.asarray(linear_test, dtype=float)) ** 2
    err_tree = (test.r - tree_te) ** 2
    gap = err_lin - err_tree
    idx, k = _group_index(test.group)
    gsum, gn = _sums(idx, k, gap), _sums(idx, k, np.ones(len(test)))
    bs = []
    for _ in range(int(n_boot)):
        wts = np.bincount(rng.integers(0, k, k), minlength=k).astype(float)
        bs.append(float(wts @ gsum) / max(1.0, float(wts @ gn)))
    lo, hi = np.quantile(bs, [0.025, 0.975])
    better = bool(lo > 0)
    sub = Xte if len(Xte) <= sample else Xte[rng.choice(len(Xte), sample, replace=False)]
    sizes = {}
    for a, b in candidate_pairs():
        ia = _LEVEL_COL[a]
        ib = _LEVEL_COL[b] if b in _LEVEL_COL else features.CONTEXT_NAMES.index(b)
        sizes[f"{a}×{b}"] = interaction_size(predict, sub, ia, ib)
    floor = max(0.01, 0.1 * float(np.std(test.r))) if min_size is None else float(min_size)
    found = sorted(((name, s) for name, s in sizes.items()
                    if s >= floor and not _in_features(*name.split("×"))),
                   key=lambda x: -x[1]) if better else []
    return {"mse_linear": float(err_lin.mean()), "mse_trees": float(err_tree.mean()),
            "gap": float(gap.mean()), "gap_low": float(lo), "gap_high": float(hi),
            "better": better, "sizes": sizes, "floor": floor,
            "found": [name for name, _ in found], "n_train": len(train), "n_test": len(test)}


# ── reports ───────────────────────────────────────────────────────────

def shaping_share(steps: Iterable[Dict[str, Any]]) -> Dict[str, float]:
    """The share of the reward's spread that is shaping and costs (every
    part not at the end) against the whole, over episodes."""
    tot: Dict[str, float] = {}
    shape: Dict[str, float] = {}
    for s in steps:
        ep = str(s.get("episode") or "")
        parts = s.get("reward_parts") or {}
        tot[ep] = tot.get(ep, 0.0) + float(s.get("reward") or 0.0)
        shape[ep] = shape.get(ep, 0.0) + sum(float(v or 0.0) for k, v in parts.items()
                                             if k not in END_PARTS)
    if len(tot) < 2:
        return {"share": 0.0, "sd_total": 0.0, "sd_shaping": 0.0, "episodes": len(tot)}
    t = np.asarray(list(tot.values()))
    sh = np.asarray([shape[k] for k in tot])
    sd_t, sd_s = float(np.std(t)), float(np.std(sh))
    return {"share": sd_s / sd_t if sd_t > 0 else 0.0, "sd_total": sd_t, "sd_shaping": sd_s,
            "episodes": len(tot)}


def level_table(d: Data) -> Dict[str, Dict[str, Dict[str, float]]]:
    """For each setting and level: how often it was tried, the mean
    reward, and the mean of each verifier part (main effects, raw)."""
    out: Dict[str, Dict[str, Dict[str, float]]] = {}
    part_names = sorted({k for p in d.parts for k in p})
    for i, name in enumerate(knobs.NAMES):
        out[name] = {}
        for lv, val in enumerate(knobs.LEVELS[name]):
            m = d.levels[:, i] == lv
            row: Dict[str, float] = {"n": int(m.sum())}
            if m.any():
                row["reward"] = float(d.r[m].mean())
                row["score"] = float(d.score[m].mean())
                for pn in part_names:
                    xs = [d.parts[j].get(pn) for j in np.flatnonzero(m)
                          if isinstance(d.parts[j].get(pn), (int, float))]
                    if xs:
                        row[pn] = float(np.mean(xs))
            out[name][f"{val:+.2f}" if name == "temperature" else f"{val:.2f}"] = row
    return out


def coverage(levels: np.ndarray) -> Dict[str, List[int]]:
    """How often each level of each setting was tried."""
    lv = np.atleast_2d(np.asarray(levels, dtype=int))
    return {name: [int(np.sum(lv[:, i] == k)) for k in range(n)] if lv.size else [0] * n
            for i, (name, n) in enumerate(zip(knobs.NAMES, knobs.SIZES))}


__all__ = ["Uniform", "BEHAVIOUR_P", "BEHAVIOUR", "one_reply", "Data", "data_from", "empty",
           "deterministic", "today_probs", "policy_probs", "pi", "dr_pi", "pi_weights", "marginals", "sampling_way_settings",
           "sampling_way_probs", "nearest_level", "q_matrix", "ips", "wis", "dr", "evaluate",
           "passes_offline", "paired", "passes_ab", "trees", "interaction_size",
           "candidate_pairs", "shaping_share", "level_table", "coverage", "INPUT_NAMES"]
